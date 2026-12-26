#!/usr/bin/env python3
"""
The Java dependency jars of a corpus: the only place a jar is trusted (java-map C19).

    javadeps.py check-lock LOCK     exit 0 when every line is well formed, its host
                                    allowed and the lock not empty; exit 2 naming the
                                    first bad line by its number only (C43, C61 (1))
    javadeps.py fetch LOCK DIR      download each line's jar over https from its host
                                    into DIR; exit 1 on the first jar that fails a check,
                                    leaving no partial file
    javadeps.py verify LOCK DIR     exit 0 and the classpath on stdout (absolute real
                                    paths in lock order, joined with `:`) when DIR holds
                                    exactly the lock's jars with their SHA-256; exit 1
                                    with nothing on stdout otherwise (C46)
    javadeps.py digest DIR          one SHA-256 over the sorted relative paths, file
                                    types (lstat) and contents under DIR, recursively

A lock line is `<group>\\t<artifact>\\t<version>\\t<classifier or ->\\t<host>\\t<sha256>`.
Each coordinate segment matches [A-Za-z0-9._-]+, is not `.` or `..` and holds no
`__`; a group's dot-separated parts are non-empty. The jar file name is derived
from the coordinates, `<group>__<artifact>__<version>[__<classifier>].jar`, never
read from the lock, and no two derived names may collide case-insensitively (C46).
"""
import argparse, collections, hashlib, http.client, os, pathlib, re, ssl, stat, sys, tempfile, urllib.parse, zipfile

ALLOWED = ("https://repo1.maven.org/maven2/", "https://repo.jenkins-ci.org/public/")

SEGMENT = re.compile(r"[A-Za-z0-9._-]+")
SHA256 = re.compile(r"[0-9a-f]{64}")

MAX_BODY = 64 << 20            # a jar body over this is refused (C46)
MAX_SHA1 = 1024                # the host's .sha1 file
MAX_MANIFEST = 1 << 20
TIMEOUT = 120                  # seconds per connection read

Entry = collections.namedtuple("Entry", "group artifact version classifier host sha256")


class LockError(Exception):
    pass


class FetchError(Exception):
    pass


def _segment(s):
    return bool(SEGMENT.fullmatch(s)) and s not in (".", "..") and "__" not in s


def jar_name(e):
    """the file name of e's jar, derived from its coordinates"""
    parts = [e.group, e.artifact, e.version] + ([e.classifier] if e.classifier else [])
    return "__".join(parts) + ".jar"


def parse_lock(path, hosts=ALLOWED):
    """LOCK -> [Entry]; LockError naming the first bad line by number, or an empty lock"""
    with open(path, "rb") as f:
        data = f.read()
    if not data:
        raise LockError(f"{path}: empty lock")
    lines = data.split(b"\n")
    if lines[-1]:
        raise LockError(f"{path}: line {len(lines)}: no final newline")
    out, names = [], set()
    for n, raw in enumerate(lines[:-1], 1):
        bad = LockError(f"{path}: line {n}: bad lock line")
        try:
            fields = raw.decode("ascii").split("\t")
        except UnicodeDecodeError:
            raise bad from None
        if len(fields) != 6:
            raise bad
        group, artifact, version, classifier, host, sha = fields
        if not (_segment(group) and all(group.split(".")) and _segment(artifact)
                and _segment(version) and (classifier == "-" or _segment(classifier))
                and host in hosts and SHA256.fullmatch(sha)):
            raise bad
        e = Entry(group, artifact, version, "" if classifier == "-" else classifier, host, sha)
        key = jar_name(e).lower()
        if key in names:
            raise LockError(f"{path}: line {n}: derived jar name collides with an earlier line")
        names.add(key)
        out.append(e)
    return out


def url(e):
    """the jar's URL on its host: Maven repository layout"""
    name = f"{e.artifact}-{e.version}" + (f"-{e.classifier}" if e.classifier else "") + ".jar"
    return f"{e.host}{e.group.replace('.', '/')}/{e.artifact}/{e.version}/{name}"


def _get(link, context, limit, out):
    """GET link over https into the binary file `out`, refusing any status but 200
    (so every redirect) and any body over `limit` bytes; -> (sha256, sha1) hex"""
    u = urllib.parse.urlsplit(link)
    if u.scheme != "https" or not u.hostname:
        raise FetchError("not an https URL")
    conn = http.client.HTTPSConnection(u.hostname, u.port, context=context, timeout=TIMEOUT)
    try:
        conn.request("GET", u.path, headers={"Accept-Encoding": "identity", "User-Agent": "javadeps"})
        r = conn.getresponse()
        if r.status != 200:
            raise FetchError(f"HTTP {r.status} (redirects are refused)" if 300 <= r.status < 400
                             else f"HTTP {r.status}")
        # Content-Length framing only: both hosts send it for every jar and .sha1 in
        # the locks (slice-3.md). Under any Transfer-Encoding, http.client's read(amt)
        # can read far past amt (a chunk size of -1 reads to EOF), so the cap would
        # not bound memory (adversarial D1).
        length = r.getheader("Content-Length")
        if r.getheader("Transfer-Encoding") is not None or length is None:
            raise FetchError("the response is not framed by Content-Length alone")
        if not (length.isascii() and length.isdigit()):      # str.isdigit() also takes '²'
            raise FetchError("bad Content-Length")
        if int(length) > limit:
            raise FetchError(f"body over {limit >> 20} MiB" if limit >= 1 << 20 else "body too large")
        h256, h1, n = hashlib.sha256(), hashlib.sha1(), 0
        while chunk := r.read(1 << 16):
            n += len(chunk)
            if n > limit:
                raise FetchError(f"body over {limit >> 20} MiB" if limit >= 1 << 20 else "body too large")
            h256.update(chunk)
            h1.update(chunk)
            out.write(chunk)
        return h256.hexdigest(), h1.hexdigest()
    except (OSError, http.client.HTTPException) as e:
        raise FetchError(f"download failed ({type(e).__name__})") from None
    finally:
        conn.close()


EOCD = b"PK\x05\x06"
EOCD_TAIL = 22 + 0xFFFF       # the record and the longest comment it can carry


def _one_eocd(jar):
    """FetchError unless the jar's last EOCD_TAIL bytes hold exactly one end-of-
    central-directory signature, and that record plus its comment ends exactly at
    EOF. Then zipfile and the JDK's JarFile start from the same record: a second
    record hidden in a comment, or a comment length that disagrees with the file,
    lets them read different entries (security F1)."""
    with open(jar, "rb") as f:
        size = f.seek(0, os.SEEK_END)
        f.seek(max(0, size - EOCD_TAIL))
        tail = f.read()
    n = tail.count(EOCD)
    if n == 0:
        raise FetchError("not a zip")
    if n > 1:
        raise FetchError(f"{n} end-of-central-directory signatures, not one")
    at = tail.rfind(EOCD)
    if len(tail) - at < 22 or at + 22 + int.from_bytes(tail[at + 20:at + 22], "little") != len(tail):
        raise FetchError("the end-of-central-directory record does not end the file")


def class_path(jar):
    """True when any manifest entry of the jar (name matched case-insensitively)
    has a Class-Path header (matched case-insensitively); FetchError if not a zip
    or if its end-of-central-directory record is ambiguous (_one_eocd)"""
    _one_eocd(jar)
    try:
        with zipfile.ZipFile(jar) as z:
            for info in z.infolist():
                if info.filename.lower() != "meta-inf/manifest.mf":
                    continue
                data = z.open(info).read(MAX_MANIFEST + 1)
                if len(data) > MAX_MANIFEST:
                    raise FetchError("manifest too large")
                data = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
                if re.search(rb"(?im)^[ \t]*class-path[ \t]*:", data):
                    return True
    except (zipfile.BadZipFile, zipfile.LargeZipFile, OSError, EOFError, RuntimeError, ValueError,
            NotImplementedError):
        raise FetchError("not a zip") from None
    return False


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 16):
            h.update(chunk)
    return h.hexdigest()


def fetch(lock, dir, hosts=ALLOWED, context=None):
    """download every jar of LOCK into DIR -> 0, or 1 at the first failure (no file left
    for that line). A regular file already in DIR under the jar's name, with the lock's
    SHA-256 and no Class-Path, is kept; anything else under that name is deleted first."""
    try:
        entries = parse_lock(lock, hosts)
    except (LockError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    context = context or ssl.create_default_context()
    d = pathlib.Path(dir)
    try:
        d.mkdir(parents=True, exist_ok=True)
        if not stat.S_ISDIR(os.lstat(d).st_mode):
            raise OSError(f"{d}: not a directory")
    except OSError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    for n, e in enumerate(entries, 1):
        dest = d / jar_name(e)
        try:
            if (stat.S_ISREG(os.lstat(dest).st_mode) and _sha256(dest) == e.sha256
                    and not class_path(dest)):
                continue                       # already fetched and still matching
        except (OSError, FetchError):
            pass
        try:                                   # anything else under the name goes first, so a
            os.unlink(dest)                    # failure below leaves nothing unchecked
        except FileNotFoundError:
            pass
        except OSError as x:
            print(f"error: {lock}: line {n}: {e.group}:{e.artifact}:{e.version}: {x}", file=sys.stderr)
            return 1
        fd, tmp = tempfile.mkstemp(dir=d, prefix=".fetch-", suffix=".tmp")
        try:
            with os.fdopen(fd, "wb") as out:
                sha256, sha1 = _get(url(e), context, MAX_BODY, out)
            if sha256 != e.sha256:
                raise FetchError("SHA-256 differs from the lock")
            with tempfile.TemporaryFile() as side:
                try:
                    _get(url(e) + ".sha1", context, MAX_SHA1, side)
                except FetchError as x:
                    raise FetchError(f"the host's .sha1: {x}") from None
                side.seek(0)
                published = side.read().split()
            if not published or published[0].decode("ascii", "replace").lower() != sha1:
                raise FetchError("SHA-1 differs from the host's .sha1")
            if class_path(tmp):
                raise FetchError("the manifest has a Class-Path")
            os.replace(tmp, dest)
        except (FetchError, OSError) as x:
            print(f"error: {lock}: line {n}: {e.group}:{e.artifact}:{e.version}: {x}", file=sys.stderr)
            return 1
        finally:
            pathlib.Path(tmp).unlink(missing_ok=True)      # gone already once renamed
    return 0


def verify(lock, dir):
    """-> the classpath string; FetchError naming why DIR does not match LOCK"""
    entries = parse_lock(lock)
    # lstat the named entry itself: `link/` and `link/.` would follow a symlinked DIR
    named = str(dir).rstrip("/")
    if os.path.basename(named) in ("", ".", "..") or not stat.S_ISDIR(os.lstat(named).st_mode):
        raise FetchError(f"{dir}: not a directory (a symlink, or a path ending in . or ..)")
    d = os.path.realpath(named)
    want = {jar_name(e): e for e in entries}
    stray = sorted(set(os.listdir(d)) - set(want))
    if stray:
        raise FetchError(f"{dir}: {len(stray)} file(s) not in the lock")
    paths = []
    for n, e in enumerate(entries, 1):
        p = os.path.join(d, jar_name(e))
        try:
            ok = stat.S_ISREG(os.lstat(p).st_mode) and _sha256(p) == e.sha256 and not class_path(p)
        except (OSError, FetchError):
            ok = False
        if not ok:
            raise FetchError(f"{lock}: line {n}: jar missing, not a regular file, changed or with a Class-Path")
        if os.pathsep in p:
            raise FetchError(f"{dir}: the jar directory's path holds {os.pathsep!r}")
        paths.append(p)
    return os.pathsep.join(paths)


def digest(dir):
    """-> SHA-256 hex over every entry under DIR: relative path, lstat type, and the
    bytes of a regular file or the target of a symlink; never follows a link"""
    h = hashlib.sha256()
    root = os.fsencode(dir)
    if not stat.S_ISDIR(os.lstat(root).st_mode):
        raise OSError(f"{dir}: not a directory")
    entries = []
    def unreadable(e):                 # os.walk skips a directory it cannot list unless told
        raise e

    for top, dirs, files in os.walk(root, onerror=unreadable, followlinks=False):
        for name in dirs + files:
            entries.append(os.path.relpath(os.path.join(top, name), root))
    for rel in sorted(entries):
        p = os.path.join(root, rel)
        mode = os.lstat(p).st_mode
        h.update(rel + b"\0" + b"%o" % stat.S_IFMT(mode) + b"\0")
        if stat.S_ISREG(mode):
            h.update(bytes.fromhex(_sha256(p)))
        elif stat.S_ISLNK(mode):
            h.update(hashlib.sha256(os.readlink(p)).digest())
        h.update(b"\n")
    return h.hexdigest()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check-lock").add_argument("lock")
    f = sub.add_parser("fetch")
    f.add_argument("lock")
    f.add_argument("dir")
    v = sub.add_parser("verify")
    v.add_argument("lock")
    v.add_argument("dir")
    sub.add_parser("digest").add_argument("dir")
    a = ap.parse_args(argv)
    if a.cmd == "digest":
        try:
            print(digest(a.dir))
        except OSError as e:
            print(f"error: {e}", file=sys.stderr)
            return 1
        return 0
    if a.cmd == "fetch":
        return fetch(a.lock, a.dir)
    if a.cmd == "verify":
        try:
            cp = verify(a.lock, a.dir)
        except (LockError, FetchError, OSError) as e:
            print(f"error: {e}", file=sys.stderr)
            return 1
        print(cp)
        return 0
    try:
        parse_lock(a.lock)
    except (LockError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
