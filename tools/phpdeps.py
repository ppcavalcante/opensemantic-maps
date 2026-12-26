#!/usr/bin/env python3
"""
The PHP dependencies of a corpus: the only installer of corpus packages (php-map C28, C34,
C35, C60, C78). No Composer, plugin or package script runs; no package code runs.

    phpdeps.py check-lock LOCK     exit 0 when every line is well formed and the lock not
                                   empty; exit 2 naming the first bad line by its number
    phpdeps.py fetch LOCK DIR      fetch each line's zipball from GitHub, check its sha256,
                                   extract it into DIR/pkgs/<vendor>/<package>/ and write
                                   DIR/.manifest; DIR is replaced only when every line
                                   succeeded (exit 0), else left as it was (exit 1). A DIR
                                   that already verifies against LOCK is kept as is
    phpdeps.py verify LOCK DIR     exit 0 when DIR holds exactly the lock's packages, every
                                   file as DIR/.manifest records it, and the manifest
                                   records LOCK's lines; exit 1 naming why not
    phpdeps.py digest DIR [--skip NAME]
                                   one SHA-256 over the paths, modes and bytes under DIR (the
                                   regress before/after trap); --skip leaves out a top-level
                                   entry, so `digest <corpus>/.git --skip objects` is C87's
                                   digest of a corpus's .git (C73 (3))

A lock line is `<name>\\t<version>\\t<url>\\t<sha256>` (C60): a Composer `vendor/package`
name, a version `^v?\\d+(\\.\\d+){0,3}(-[0-9A-Za-z.]+)?$`, the URL exactly
`https://api.github.com/repos/<owner>/<repo>/zipball/<40 hex>`, the sha256 of the zipball as
the review fetched it, 64 lower-case hex. Each name once, case-insensitively. C34's names
(phpstan/*, jetbrains/phpstorm-stubs, nikic/php-parser, ondrejmirtes/better-reflection,
roave/better-reflection) and phpstan/extension-installer are refused: the oracle takes them
from the pinned phar only. A final newline is required.

The lock is made once per pin, by hand, from the corpus's composer.lock `packages` and
reviewed (C35): composer.lock's `dist.shasum` is empty, so the sha256 is the review's.
"""
import argparse, collections, hashlib, http.client, os, re, shutil, socket, ssl, stat, sys, tempfile, threading, time, \
    unicodedata, urllib.parse, zipfile, zlib

API = "https://api.github.com/"
# the one host the API's 302 may name (C60); its port is the scheme's, so a Location naming any
# port (`:443` included) is refused (C78 (1))
CODELOAD = "https://codeload.github.com"

# Composer's package-name grammar (composer/composer's schema): lower-case vendor/package
NAME = re.compile(r"[a-z0-9](?:[_.-]?[a-z0-9]+)*/[a-z0-9](?:(?:[_.]|-{1,2})?[a-z0-9]+)*")
VERSION = re.compile(r"v?\d+(?:\.\d+){0,3}(?:-[0-9A-Za-z.]+)?")
SHA256 = re.compile(r"[0-9a-f]{64}")
# a GitHub owner and repository: no `.`/`..` repository (checked apart), no other characters
OWNER = r"[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})"
REPO = r"[A-Za-z0-9._-]{1,100}"
REF = r"[0-9a-f]{40}"
# C34: the oracle binds these to the pinned phar; phpstan/extension-installer would load them
REFUSED = re.compile(r"phpstan/.*|jetbrains/phpstorm-stubs|nikic/php-parser|ondrejmirtes/better-reflection"
                     r"|roave/better-reflection")

Entry = collections.namedtuple("Entry", "name version url sha256 owner repo ref")


class LockError(Exception):
    pass


class FetchError(Exception):
    pass


def url_re(api=API):
    return re.compile(re.escape(api) + rf"repos/({OWNER})/({REPO})/zipball/({REF})")


def parse_lock(path, api=API):
    """LOCK -> [Entry]; LockError naming the first bad line by number, or an empty lock"""
    with open(path, "rb") as f:
        data = f.read()
    if not data:
        raise LockError(f"{path}: empty lock")
    lines = data.split(b"\n")
    if lines[-1]:
        raise LockError(f"{path}: line {len(lines)}: no final newline")
    pattern = url_re(api)
    out, names = [], set()
    for n, raw in enumerate(lines[:-1], 1):
        bad = LockError(f"{path}: line {n}: bad lock line")
        try:
            fields = raw.decode("ascii").split("\t")
        except UnicodeDecodeError:
            raise bad from None
        if len(fields) != 4:
            raise bad
        name, version, link, sha = fields
        m = pattern.fullmatch(link)
        if not (NAME.fullmatch(name) and VERSION.fullmatch(version) and SHA256.fullmatch(sha) and m):
            raise bad
        owner, repo, ref = m.groups()
        if repo in (".", ".."):
            raise bad
        if REFUSED.fullmatch(name):
            raise LockError(f"{path}: line {n}: {name}: a name the oracle takes from the pinned phar only (C34)")
        if name.lower() in names:
            raise LockError(f"{path}: line {n}: a name given twice (case-insensitively)")
        names.add(name.lower())
        out.append(Entry(name, version, link, sha, owner, repo, ref))
    return out


MAX_BODY = 128 << 20           # a zipball body over this is refused, streamed (C35, C60)
TIMEOUT = 60                   # seconds per socket operation (C78 (1))
DEADLINE = 900                 # seconds for one package's two requests and its body, wall clock (C78 (1))
HEADERS = {"User-Agent": "phpdeps", "Accept-Encoding": "identity"}     # never a credential


def codeload_location(location, codeload=CODELOAD):
    """the API's Location -> the URL to GET; FetchError unless it is https on codeload's exact
    host and port (none in production), with no userinfo (C60, C78 (1): parsed by urlsplit)"""
    want = urllib.parse.urlsplit(codeload)
    try:
        u = urllib.parse.urlsplit(location)
        port = u.port
    except ValueError:
        raise FetchError("the API's redirect is not a URL") from None
    # netloc compared as written: urlsplit lower-cases `hostname`, and drops userinfo from it
    if (u.scheme != "https" or u.username is not None or u.password is not None or "@" in u.netloc
            or u.netloc != want.netloc or port != want.port or not u.path.startswith("/")
            or any(ord(c) < 33 or ord(c) > 126 for c in location)):
        raise FetchError(f"the API's redirect is not to {codeload}/ (C60, C78)")
    return location


class _Watchdog:
    """one package's wall-clock deadline (C78 (1)). A socket timeout bounds one socket operation
    only, and one header or chunk-size line is read over as many as the server likes; so when
    the deadline passes, a timer thread shuts the connection down (on a duplicate of its
    descriptor: shutdown acts on the connection, and the duplicate outlives the TLS wrap), and
    the blocked read ends with an error. A connection made after the deadline is shut at once.
    Name resolution is not bounded here; `make php-deps` runs fetch under tools/limit.py."""

    def __init__(self, seconds):
        self.fired, self.socks, self.lock = False, [], threading.Lock()
        self.timer = threading.Timer(max(seconds, 0), self._fire)
        self.timer.daemon = True
        self.timer.start()

    def _fire(self):
        with self.lock:
            self.fired = True
            socks = list(self.socks)
        for s in socks:
            _shut(s)

    def watch(self, sock):
        """a newly connected socket -> itself, its connection shut now if the deadline passed"""
        dup = socket.fromfd(sock.fileno(), sock.family, sock.type)
        with self.lock:
            self.socks.append(dup)
            fired = self.fired
        if fired:
            _shut(dup)
        return sock

    def close(self):
        self.timer.cancel()
        with self.lock:
            socks, self.socks = self.socks, []
        for s in socks:
            s.close()


def _shut(sock):
    try:
        sock.shutdown(socket.SHUT_RDWR)
    except OSError:
        pass                          # already closed or not connected


def _open(link, context, deadline, dog):
    """GET link over https -> (connection, socket, response), with every socket operation bounded
    by TIMEOUT and what is left of the deadline, and the connection watched by `dog`"""
    left = deadline - time.monotonic()
    if left <= 0 or dog.fired:
        raise FetchError("over the total deadline")
    u = urllib.parse.urlsplit(link)
    if u.scheme != "https" or not u.hostname:
        raise FetchError("not an https URL")
    conn = http.client.HTTPSConnection(u.hostname, u.port, context=context, timeout=min(TIMEOUT, left))
    # the TCP socket, watched before the TLS handshake (http.client's own connection hook)
    watched = []
    conn._create_connection = lambda *a, **k: watched.append(1) or dog.watch(socket.create_connection(*a, **k))
    conn.request("GET", u.path + (f"?{u.query}" if u.query else ""), headers=HEADERS)
    sock = conn.sock
    if not watched:                   # a Python without the hook: watch from the response on
        dog.watch(sock)
    return conn, sock, conn.getresponse()


def _get(link, context, limit, out, codeload=CODELOAD, seconds=DEADLINE):
    """GET a lock line's API URL, which must answer exactly one 302 to codeload, whose answer
    must be a 200 (chunked or not); the body, at most `limit` bytes, streamed into the binary
    file `out` within `seconds` in all -> sha256 hex"""
    deadline = time.monotonic() + seconds
    conn, dog = None, _Watchdog(seconds)
    try:
        conn, _, r = _open(link, context, deadline, dog)
        if r.status != 302:
            raise FetchError(f"HTTP {r.status} from the API, not its one redirect")
        location = codeload_location(r.getheader("Location") or "", codeload)
        conn.close()
        conn, sock, r = _open(location, context, deadline, dog)
        if r.status != 200:
            raise FetchError(f"HTTP {r.status} from codeload (a second redirect is refused)" if 300 <= r.status < 400
                             else f"HTTP {r.status} from codeload")
        length = r.getheader("Content-Length")
        if length is not None and r.getheader("Transfer-Encoding") is None:
            if not (length.isascii() and length.isdigit()):
                raise FetchError("bad Content-Length")
            if int(length) > limit:
                raise FetchError("body over the size cap")
        h, n = hashlib.sha256(), 0
        while True:
            left = deadline - time.monotonic()
            if left <= 0:
                raise FetchError("over the total deadline")
            sock.settimeout(min(TIMEOUT, left))
            chunk = r.read1(1 << 16)          # one socket read at most, so the deadline holds
            if not chunk:
                break
            n += len(chunk)
            if n > limit:
                raise FetchError("body over the size cap")
            h.update(chunk)
            out.write(chunk)
        if dog.fired:
            raise FetchError("over the total deadline")
        return h.hexdigest()
    except (OSError, http.client.HTTPException, ValueError) as e:
        if dog.fired:
            raise FetchError("over the total deadline") from None
        raise FetchError(f"download failed ({type(e).__name__})") from None
    except FetchError:
        if dog.fired:
            raise FetchError("over the total deadline") from None
        raise
    finally:
        dog.close()
        if conn is not None:
            conn.close()


def _unprintable(text):
    """a C0/C1 control (tab and newline included), a format character (the bidi controls among
    them), a line or paragraph separator, or a surrogate"""
    return any(unicodedata.category(c) in ("Cc", "Cf", "Cs", "Zl", "Zp") for c in text)


MAX_FILE = 32 << 20            # one extracted file over this is refused (C35)
MAX_TOTAL = 512 << 20          # a package's extracted files together
MAX_MEMBERS = 100000
MAX_RATIO = 200                # an entry over RATIO_FLOOR bytes that inflates more than this
RATIO_FLOOR = 1 << 20


def _extract(zpath, dest, ref):
    """extract the zipball `zpath` into the new directory `dest`, stripping its one top-level
    directory, which must end in ref[:7] (C35). Every entry is checked before anything is
    written: no absolute path, `..`, empty or `.` segment, backslash or unprintable name; no
    symlink, device or other special mode; no encrypted entry, and none compressed other than
    stored or deflated; no two paths equal after NFC and case-folding (a
    file and a directory included); the per-file, total and ratio caps. Files are written 0644
    with O_EXCL|O_NOFOLLOW, never over an existing path."""
    with zipfile.ZipFile(zpath) as z:
        infos = z.infolist()
        if len(infos) > MAX_MEMBERS:
            raise FetchError(f"more than {MAX_MEMBERS} entries")
        tops, files, total, keys, dirs = set(), [], 0, set(), set()
        for i in infos:
            name = i.filename
            if _unprintable(name):
                raise FetchError("an entry name with a control, format (bidi) or separator character")
            if "\\" in name:
                raise FetchError("an entry name with a backslash")
            if name.startswith("/"):
                raise FetchError("an absolute entry path")
            isdir = name.endswith("/")
            parts = name[:-1].split("/") if isdir else name.split("/")
            if ".." in parts:
                raise FetchError("an entry path with ..")
            if any(p in ("", ".") for p in parts):
                raise FetchError("an entry path with an empty or . segment")
            if i.flag_bits & 0x1:
                raise FetchError("an encrypted entry")
            if i.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED):
                raise FetchError("an entry with an unsupported compression method")
            kind = stat.S_IFMT(i.external_attr >> 16)
            if kind == stat.S_IFLNK:
                raise FetchError("a symlink entry")
            if kind not in (0, stat.S_IFREG, stat.S_IFDIR) or (kind == stat.S_IFDIR) != isdir and kind:
                raise FetchError("an entry that is not a regular file or directory")
            tops.add(parts[0])
            key = "/".join(unicodedata.normalize("NFC", p).casefold() for p in parts[1:])
            if isdir or len(parts) == 1:
                if len(parts) == 1 and not isdir:
                    raise FetchError("a file beside the top-level directory")
                if key:
                    dirs.add(key)
                continue
            if key in keys:
                raise FetchError("two entry paths equal after NFC and case-folding")
            keys.add(key)
            dirs.update(key.rsplit("/", k)[0] for k in range(1, key.count("/") + 1))
            if i.file_size > MAX_FILE:
                raise FetchError("an entry over the per-file cap")
            if i.file_size > RATIO_FLOOR and i.file_size > MAX_RATIO * max(i.compress_size, 1):
                raise FetchError("an entry over the compression-ratio cap")
            total += i.file_size
            if total > MAX_TOTAL:
                raise FetchError("entries over the total cap together")
            files.append((i, parts[1:]))
        if keys & dirs:
            raise FetchError("a file and a directory equal after NFC and case-folding")
        if len(tops) != 1:
            raise FetchError(f"{len(tops)} top-level directories, not one")
        if not tops.pop().endswith(ref[:7]):
            raise FetchError("the top-level directory does not end in the ref's first 7 characters")
        os.mkdir(dest)
        for i, parts in files:
            target = os.path.join(dest, *parts)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
            with os.fdopen(fd, "wb") as out, z.open(i) as src:
                os.fchmod(out.fileno(), 0o644)
                n = 0
                while chunk := src.read(1 << 16):
                    n += len(chunk)
                    if n > i.file_size:
                        raise FetchError("an entry longer than its header")
                    out.write(chunk)


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 16):
            h.update(chunk)
    return h.hexdigest()


def _write_manifest(dir, entries):
    """DIR/.manifest: one line `lock\\t<name>\\t<version>\\t<url>\\t<sha256>` per lock line
    fetched, and one line `<path>\\t<sha256>` per file under DIR/pkgs"""
    lines = [f"lock\t{e.name}\t{e.version}\t{e.url}\t{e.sha256}\n" for e in entries]
    for top, dirs, files in os.walk(os.path.join(dir, "pkgs")):
        dirs.sort()
        for f in sorted(files):
            p = os.path.join(top, f)
            lines.append(f"{os.path.relpath(p, dir)}\t{_sha256(p)}\n")
    with open(os.path.join(dir, ".manifest"), "w", encoding="utf-8") as out:
        out.writelines(sorted(lines))


def fetch(lock, dir, api=API, codeload=CODELOAD, context=None, deadline=DEADLINE):
    """fetch every package of LOCK into a staging tree beside DIR and replace DIR with it only
    when every line succeeded -> 0; else 1, DIR as it was"""
    try:
        entries = parse_lock(lock, api)
    except (LockError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    try:
        verify(lock, dir, api)
        return 0                               # already fetched and still matching
    except (LockError, FetchError, OSError):
        pass
    context = context or ssl.create_default_context()
    dir = os.path.abspath(dir)
    parent = os.path.dirname(dir)
    try:
        os.makedirs(parent, exist_ok=True)
        stage = tempfile.mkdtemp(dir=parent, prefix=f".{os.path.basename(dir)}.fetch-")
    except OSError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    try:
        pkgs = os.path.join(stage, "pkgs")
        os.mkdir(pkgs)
        for n, e in enumerate(entries, 1):
            tmp = None
            try:
                with tempfile.NamedTemporaryFile(dir=stage, prefix=".zip-", delete=False) as out:
                    tmp = out.name
                    got = _get(e.url, context, MAX_BODY, out, codeload, deadline)
                if got != e.sha256:
                    raise FetchError("sha256 differs from the lock")
                vendor, package = e.name.split("/")
                os.makedirs(os.path.join(pkgs, vendor), exist_ok=True)
                _extract(tmp, os.path.join(pkgs, vendor, package), e.ref)
            except (FetchError, OSError, zipfile.BadZipFile, zlib.error, EOFError) as x:
                print(f"error: {lock}: line {n}: {e.name}@{e.version}: {x}", file=sys.stderr)
                return 1
            finally:
                if tmp and os.path.exists(tmp):
                    os.unlink(tmp)
        return _swap(stage, dir, entries, lock)
    finally:
        if os.path.lexists(stage):
            shutil.rmtree(stage, ignore_errors=True)


def _swap(stage, dir, entries, lock):
    """write stage's manifest and put stage at DIR, the old DIR moved aside and then removed
    -> 0; on an OSError, the old DIR put back where it was -> 1 (as tools/jsdeps.py)"""
    parent, old, aside = os.path.dirname(dir), None, None
    try:
        _write_manifest(stage, entries)
        if os.path.lexists(dir):
            old = tempfile.mkdtemp(dir=parent, prefix=f".{os.path.basename(dir)}.old-")
            os.rename(dir, os.path.join(old, "d"))
            aside = os.path.join(old, "d")
        os.rename(stage, dir)
    except OSError as e:
        print(f"error: {lock}: could not replace {dir} with the fetched tree: {e}", file=sys.stderr)
        if aside and not os.path.lexists(dir):
            try:
                os.rename(aside, dir)
                aside = None
            except OSError as e2:
                print(f"error: the old {dir} is left at {aside}: {e2}", file=sys.stderr)
        if old and not aside:
            shutil.rmtree(old, ignore_errors=True)
        return 1
    if old:
        try:
            shutil.rmtree(old)
        except OSError as e:
            print(f"warning: the old tree is left at {old}: {e}", file=sys.stderr)
    return 0


def _package_of(rel):
    """`pkgs/<vendor>/<package>/...` -> `vendor/package`, else None"""
    parts = rel.split("/")
    return "/".join(parts[1:3]) if len(parts) >= 4 and parts[0] == "pkgs" else None


def verify(lock, dir, api=API):
    """None when DIR holds exactly LOCK's packages, every file under DIR/pkgs a regular file
    with no exec bit and the SHA-256 DIR/.manifest records, and the manifest's `lock` lines
    LOCK's lines; FetchError naming why not"""
    entries = parse_lock(lock, api)
    named = str(dir).rstrip("/")
    if os.path.basename(named) in ("", ".", "..") or not stat.S_ISDIR(os.lstat(named).st_mode):
        raise FetchError(f"{dir}: not a directory (a symlink, or a path ending in . or ..)")
    top = sorted(os.listdir(named))
    if top != [".manifest", "pkgs"]:
        raise FetchError(f"{dir}: holds {len(top)} entries, not exactly .manifest and pkgs")
    if not stat.S_ISDIR(os.lstat(os.path.join(named, "pkgs")).st_mode):
        raise FetchError(f"{dir}/pkgs: not a directory (a symlink is refused)")
    if not stat.S_ISREG(os.lstat(os.path.join(named, ".manifest")).st_mode):
        raise FetchError(f"{dir}/.manifest: not a regular file (a symlink is refused)")
    manifest, locked = {}, set()
    with open(os.path.join(named, ".manifest"), "rb") as f:
        for n, raw in enumerate(f.read().split(b"\n")[:-1], 1):
            fields = raw.decode("utf-8", "replace").split("\t")
            if len(fields) == 5 and fields[0] == "lock":
                locked.add(tuple(fields[1:]))
                continue
            if len(fields) != 2 or fields[0] in manifest or _package_of(fields[0]) is None:
                raise FetchError(f"{dir}/.manifest: line {n}: bad line")
            manifest[fields[0]] = fields[1]
    if not manifest:
        raise FetchError(f"{dir}/.manifest: empty")
    if locked != {(e.name, e.version, e.url, e.sha256) for e in entries}:
        raise FetchError(f"{dir}/.manifest: the lock lines fetched differ from the lock's")
    ancestors = {os.path.dirname(r) for r in manifest}
    for r in list(ancestors):
        while r:
            r = os.path.dirname(r)
            ancestors.add(r)
    seen = set()
    for root, dirs, files in os.walk(os.path.join(named, "pkgs")):
        for name in dirs + files:
            p = os.path.join(root, name)
            rel = os.path.relpath(p, named)
            mode = os.lstat(p).st_mode
            if stat.S_ISDIR(mode) and rel in ancestors:
                continue
            if not stat.S_ISREG(mode) or rel not in manifest:
                raise FetchError(f"{dir}: a stray entry under pkgs")
            if mode & 0o111 or _sha256(p) != manifest[rel]:
                raise FetchError(f"{dir}: a file with an exec bit or changed since fetch")
            seen.add(rel)
    if seen != set(manifest):
        raise FetchError(f"{dir}: {len(set(manifest) - seen)} file(s) of the manifest missing")
    if {_package_of(r) for r in manifest} != {e.name for e in entries}:
        raise FetchError(f"{dir}: the packages differ from the lock's")


def digest(dir, skip=()):
    """-> SHA-256 hex over every entry under DIR but the top-level names in `skip`: relative
    path, the whole lstat mode (type and permission bits), and the bytes of a regular file or
    the target of a symlink; never follows a link (as tools/jsdeps.py)"""
    for s in skip:
        if s in ("", ".", "..") or "/" in s:
            raise OSError(f"--skip {s!r}: not one top-level name")
    h = hashlib.sha256()
    root = os.fsencode(dir)
    if not stat.S_ISDIR(os.lstat(root).st_mode):
        raise OSError(f"{dir}: not a directory")
    skipped = {os.fsencode(s) for s in skip}

    def unreadable(e):
        raise e

    entries = []
    for top, dirs, files in os.walk(root, onerror=unreadable, followlinks=False):
        if top == root:
            dirs[:] = [d for d in dirs if d not in skipped]
            files = [f for f in files if f not in skipped]
        for name in dirs + files:
            entries.append(os.path.relpath(os.path.join(top, name), root))
    for rel in sorted(entries):
        p = os.path.join(root, rel)
        mode = os.lstat(p).st_mode
        h.update(rel + b"\0" + b"%o" % mode + b"\0")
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
    for cmd in ("fetch", "verify"):
        c = sub.add_parser(cmd)
        c.add_argument("lock")
        c.add_argument("dir")
    d = sub.add_parser("digest")
    d.add_argument("dir")
    d.add_argument("--skip", action="append", default=[])
    a = ap.parse_args(argv)
    if a.cmd == "fetch":
        return fetch(a.lock, a.dir)
    if a.cmd == "verify":
        try:
            verify(a.lock, a.dir)
        except (LockError, FetchError, OSError) as e:
            print(f"error: {e}", file=sys.stderr)
            return 1
        return 0
    if a.cmd == "digest":
        try:
            print(digest(a.dir, a.skip))
        except OSError as e:
            print(f"error: {e}", file=sys.stderr)
            return 1
        return 0
    try:
        parse_lock(a.lock)
    except (LockError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
