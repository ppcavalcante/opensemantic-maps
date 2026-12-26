#!/usr/bin/env python3
"""
The JavaScript/TypeScript dependencies of a corpus: the only installer of corpus
packages (js-map C22, C26). No package manager runs; no package code runs.

    jsdeps.py check-lock LOCK     exit 0 when every line is well formed and the lock
                                  not empty; exit 2 naming the first bad line by its
                                  number only (C26, C39, C51)
    jsdeps.py fetch LOCK DIR      download each line's tarball over https from the
                                  registry, check its sha512, extract it into
                                  DIR/node_modules/<name>/ and write DIR/.manifest;
                                  DIR is replaced only when every line succeeded
                                  (exit 0), else left as it was (exit 1). A DIR
                                  that already verifies against LOCK is kept as is
    jsdeps.py verify LOCK DIR     exit 0 when DIR holds exactly the lock's packages,
                                  every file as DIR/.manifest records it (C71), and
                                  the manifest records LOCK's lines' integrity;
                                  exit 1 naming why not
    jsdeps.py digest DIR          one SHA-256 over the paths, file types and contents
                                  under DIR (the regress before/after trap)

A lock line is `<name>\\t<version>\\t<url>\\t<integrity>`: the name as the
registry spells it (`^(@scope/)?name$`, lower-case but for pre-2017 names such as
JSONStream), the version strict semver, the URL exactly
`https://registry.npmjs.org/<name>/-/<basename>-<version>.tgz` (derived, C51),
the integrity `sha512-<base64 of 64 bytes>`. Each name once, case-insensitively; @types/node,
typescript and the tool package's own names, its alias names included, are refused
(C24, C39, express-map C59: the oracle binds them to the pinned tool root), and so is
every name of the pinned Express typing closure, PINNED_CLOSURE (express-map C14).
A final newline is required.
"""
import argparse, base64, collections, hashlib, http.client, json, os, re, shutil, ssl, stat, sys, tarfile, tempfile, unicodedata, urllib.parse

REGISTRY = "https://registry.npmjs.org/"

# lower-case, but a name from before the registry's 2017 rule may hold upper-case letters
# (JSONStream, which verdaccio's proxy needs; slice-3.md deviation 1): names are
# compared case-insensitively, so two never share one directory on a
# case-insensitive file system
NAME = re.compile(r"(@[a-z0-9][a-z0-9._-]*/)?[A-Za-z0-9][A-Za-z0-9._-]*")
_NUM = r"(?:0|[1-9][0-9]*)"
_PRE = r"(?:0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*)"
SEMVER = re.compile(rf"{_NUM}\.{_NUM}\.{_NUM}(?:-{_PRE}(?:\.{_PRE})*)?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?")
INTEGRITY = re.compile(r"sha512-[A-Za-z0-9+/]{86}==")
# the oracle resolves these from the tool root only (C24, C39); the tool package's names,
# and every dependency key of its package.json, the alias names included (express-map C59)
TOOL_PACKAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "oracle", "javascript", "package.json")


def _tool_package_names(path=TOOL_PACKAGE):
    with open(path, encoding="utf-8") as f:
        return frozenset(json.load(f)["dependencies"])


TOOL_NAMES = frozenset({"@types/node", "typescript", "jsmap-tool", "types-node-22", "types-node-24"}) | _tool_package_names()
# the pinned Express typing closure (express-map C14, C40): the oracle loads it from the
# tool package's aliases only, so no corpus lock holds one of these names (make-lock.py
# drops them, C48); kept apart from TOOL_NAMES, which make-lock.py refuses
PINNED_CLOSURE = frozenset({"@types/express", "@types/express-serve-static-core", "@types/serve-static",
                            "@types/send", "@types/qs", "@types/range-parser", "@types/body-parser",
                            "@types/connect", "@types/mime", "@types/http-errors"})

Entry = collections.namedtuple("Entry", "name version url integrity")


class LockError(Exception):
    pass


class FetchError(Exception):
    pass


def tarball_url(name, version, registry=REGISTRY):
    """the registry URL of name@version's tarball, derived, never read (C51)"""
    return f"{registry}{name}/-/{name.rsplit('/', 1)[-1]}-{version}.tgz"


def parse_lock(path, registry=REGISTRY):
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
        if len(fields) != 4:
            raise bad
        name, version, link, integrity = fields
        if not (NAME.fullmatch(name) and SEMVER.fullmatch(version) and INTEGRITY.fullmatch(integrity)):
            raise bad
        if name in TOOL_NAMES:
            raise LockError(f"{path}: line {n}: {name}: a name the oracle takes from the tool root only")
        if name in PINNED_CLOSURE:
            raise LockError(f"{path}: line {n}: {name}: in the pinned Express typing closure (express-map C14)")
        if link != tarball_url(name, version, registry):
            raise LockError(f"{path}: line {n}: the URL is not the one derived from name and version")
        if name.lower() in names:
            raise LockError(f"{path}: line {n}: a name given twice (case-insensitively)")
        names.add(name.lower())
        out.append(Entry(name, version, link, integrity))
    return out


MAX_BODY = 64 << 20            # a tarball body over this is refused (C58)
TIMEOUT = 120                  # seconds per connection read


def _get(link, context, limit, out):
    """GET link over https into the binary file `out`, refusing any status but 200
    (so every redirect) and any body over `limit` bytes; -> sha512 digest bytes"""
    u = urllib.parse.urlsplit(link)
    if u.scheme != "https" or not u.hostname:
        raise FetchError("not an https URL")
    conn = http.client.HTTPSConnection(u.hostname, u.port, context=context, timeout=TIMEOUT)
    try:
        conn.request("GET", u.path, headers={"Accept-Encoding": "identity", "User-Agent": "jsdeps"})
        r = conn.getresponse()
        if r.status != 200:
            raise FetchError(f"HTTP {r.status} (redirects are refused)" if 300 <= r.status < 400
                             else f"HTTP {r.status}")
        # Content-Length framing only, as tools/javadeps.py: under any Transfer-Encoding
        # http.client's read(amt) can read far past amt (javadeps adversarial D1)
        length = r.getheader("Content-Length")
        if r.getheader("Transfer-Encoding") is not None or length is None:
            raise FetchError("the response is not framed by Content-Length alone")
        if not (length.isascii() and length.isdigit()):
            raise FetchError("bad Content-Length")
        if int(length) > limit:
            raise FetchError(f"body over {limit >> 20} MiB")
        h, n = hashlib.sha512(), 0
        while chunk := r.read(1 << 16):
            n += len(chunk)
            if n > limit:
                raise FetchError(f"body over {limit >> 20} MiB")
            h.update(chunk)
            out.write(chunk)
        return h.digest()
    except (OSError, http.client.HTTPException) as e:
        raise FetchError(f"download failed ({type(e).__name__})") from None
    finally:
        conn.close()


def _unprintable(text):
    """a C0/C1 control (tab and newline included), a format character (the bidi
    controls among them), a line or paragraph separator (C53), or a surrogate
    (tarfile's escape for a name that is not UTF-8)"""
    return any(unicodedata.category(c) in ("Cc", "Cf", "Cs", "Zl", "Zp") for c in text)


MAX_FILE = 32 << 20            # one extracted file over this is refused (C26)
MAX_TOTAL = 256 << 20          # a package's extracted files together
MAX_MEMBERS = 100000          # @mui/icons-material 7.3.11 holds 43,103


def _extract(tgz, dest):
    """extract the tarball file `tgz` into the new directory `dest`, stripping its one
    top-level directory, whatever its name (C65). Every member is checked before
    anything is written: no absolute path, no `..`, only regular files and
    directories (no link, device or fifo), one top-level directory, and the size
    caps. Files are written 0644 (no exec bit) and never over an existing path."""
    with tarfile.open(tgz, "r:gz") as t:
        tops, files, total = set(), [], 0
        for i, m in enumerate(t):
            if i >= MAX_MEMBERS:
                raise FetchError(f"more than {MAX_MEMBERS} members")
            if _unprintable(m.name):
                raise FetchError("a member name with a control, format (bidi), tab or non-UTF-8 character")
            if m.name.startswith("/"):
                raise FetchError("an absolute member path")
            parts = [p for p in m.name.split("/") if p not in ("", ".")]
            if ".." in parts:
                raise FetchError("a member path with ..")
            if ".bin" in parts:
                raise FetchError("a member path with a .bin directory")
            if m.issym() or m.islnk():
                raise FetchError("a link member")
            if not (m.isfile() or m.isdir()):
                raise FetchError("a member that is not a regular file or directory")
            if not parts:
                continue
            tops.add(parts[0])
            if len(parts) == 1:
                if m.isfile():
                    raise FetchError("a file beside the top-level directory")
                continue
            if m.isdir():
                continue                       # directories come from the files they hold
            if m.size > MAX_FILE:
                raise FetchError(f"a member over {MAX_FILE >> 20} MiB")
            total += m.size
            if total > MAX_TOTAL:
                raise FetchError(f"members over {MAX_TOTAL >> 20} MiB together")
            files.append((m, parts[1:]))
        if len(tops) != 1:
            raise FetchError(f"{len(tops)} top-level directories, not one")
        os.mkdir(dest)
        written = set()
        for m, parts in files:
            target = os.path.join(dest, *parts)
            src = t.extractfile(m)
            if tuple(parts) in written:
                # one path given twice (agent-base 7.1.4 holds package/./dist/index.js beside
                # package/dist/index.js): kept once when the bytes are the same, else refused
                with open(target, "rb") as f:
                    if f.read() != src.read(m.size + 1):
                        raise FetchError("a member path given twice with different bytes")
                continue
            written.add(tuple(parts))
            os.makedirs(os.path.dirname(target), exist_ok=True)
            fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
            with os.fdopen(fd, "wb") as out:
                left = m.size
                while left and (chunk := src.read(min(left, 1 << 16))):
                    out.write(chunk)
                    left -= len(chunk)
            if left:
                raise FetchError("a member shorter than its header")


MAX_PACKAGE_JSON = 4 << 20


def _check_identity(pkgdir, e):
    """FetchError unless pkgdir/package.json names e's name and version (C51)"""
    p = os.path.join(pkgdir, "package.json")
    try:
        if os.path.getsize(p) > MAX_PACKAGE_JSON:
            raise FetchError("package.json too large")
        with open(p, "rb") as f:
            doc = json.loads(f.read())
    except (OSError, ValueError):
        raise FetchError("no readable package.json") from None
    if not isinstance(doc, dict) or doc.get("name") != e.name or doc.get("version") != e.version:
        raise FetchError("the package.json name or version differs from the lock line")


def _write_manifest(dir, entries):
    """DIR/.manifest: one line `<path>\t<sha256>` per file under DIR/node_modules, and
    one line `lock\t<name>\t<version>\t<integrity>` per lock line fetched, so a lock
    that differs in an integrity alone no longer verifies (code review, finding 1)"""
    lines = [f"lock\t{e.name}\t{e.version}\t{e.integrity}\n" for e in entries]
    for top, dirs, files in os.walk(os.path.join(dir, "node_modules")):
        dirs.sort()
        for f in sorted(files):
            p = os.path.join(top, f)
            lines.append(f"{os.path.relpath(p, dir)}\t{_sha256(p)}\n")
    with open(os.path.join(dir, ".manifest"), "w", encoding="utf-8") as out:
        out.writelines(sorted(lines))


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 16):
            h.update(chunk)
    return h.hexdigest()


def fetch(lock, dir, registry=REGISTRY, context=None):
    """-> 0 at once when DIR already verifies against LOCK; else fetch every package of
    LOCK into a staging tree beside DIR and replace DIR with it only when every line
    succeeded -> 0; else 1, DIR as it was"""
    try:
        entries = parse_lock(lock, registry)
    except (LockError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    try:
        verify(lock, dir, registry)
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
        nm = os.path.join(stage, "node_modules")
        os.mkdir(nm)
        for n, e in enumerate(entries, 1):
            tmp = None
            try:
                with tempfile.NamedTemporaryFile(dir=stage, prefix=".tgz-", delete=False) as out:
                    tmp = out.name
                    digest = _get(e.url, context, MAX_BODY, out)
                if "sha512-" + base64.b64encode(digest).decode() != e.integrity:
                    raise FetchError("sha512 differs from the lock")
                if "/" in e.name:
                    os.makedirs(os.path.join(nm, e.name.split("/")[0]), exist_ok=True)
                _extract(tmp, os.path.join(nm, e.name))
                _check_identity(os.path.join(nm, e.name), e)
            except (FetchError, OSError, tarfile.TarError) as x:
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
    """write stage's manifest and put stage at DIR, the old DIR moved aside and then
    removed -> 0; on an OSError, the old DIR put back where it was -> 1 (code review,
    finding 3: no traceback, no stranded tree)"""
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
        except OSError as e:               # DIR is the fetched tree; only the old copy is left
            print(f"warning: the old tree is left at {old}: {e}", file=sys.stderr)
    return 0


def _package_of(rel):
    """`node_modules/<name>/...` -> name (`@scope/name` for a scoped one), else None"""
    parts = rel.split("/")
    if len(parts) < 3 or parts[0] != "node_modules":
        return None
    if parts[1].startswith("@"):
        return "/".join(parts[1:3]) if len(parts) >= 4 else None
    return parts[1]


def verify(lock, dir, registry=REGISTRY):
    """None when DIR holds exactly LOCK's packages, every file under DIR/node_modules
    a regular file with no exec bit and the SHA-256 DIR/.manifest records, every
    package.json naming its lock line (C51, C71), and the manifest's `lock` lines
    LOCK's names, versions and integrities; FetchError naming why not"""
    entries = parse_lock(lock, registry)
    # lstat the named entry itself: `link/` and `link/.` would follow a symlinked DIR
    named = str(dir).rstrip("/")
    if os.path.basename(named) in ("", ".", "..") or not stat.S_ISDIR(os.lstat(named).st_mode):
        raise FetchError(f"{dir}: not a directory (a symlink, or a path ending in . or ..)")
    top = sorted(os.listdir(named))
    if top != [".manifest", "node_modules"]:
        raise FetchError(f"{dir}: holds {len(top)} entries, not exactly .manifest and node_modules")
    manifest, locked = {}, set()
    with open(os.path.join(named, ".manifest"), "rb") as f:
        for n, raw in enumerate(f.read().split(b"\n")[:-1], 1):
            fields = raw.decode("utf-8", "replace").split("\t")
            if len(fields) == 4 and fields[0] == "lock":
                locked.add(tuple(fields[1:]))
                continue
            if len(fields) != 2 or fields[0] in manifest or _package_of(fields[0]) is None:
                raise FetchError(f"{dir}/.manifest: line {n}: bad line")
            manifest[fields[0]] = fields[1]
    if not manifest:
        raise FetchError(f"{dir}/.manifest: empty")
    if locked != {(e.name, e.version, e.integrity) for e in entries}:
        raise FetchError(f"{dir}/.manifest: the lock lines fetched (name, version, integrity) differ from the lock's")
    ancestors = {os.path.dirname(r) for r in manifest}
    for r in list(ancestors):
        while r:
            r = os.path.dirname(r)
            ancestors.add(r)
    seen = set()
    for root, dirs, files in os.walk(os.path.join(named, "node_modules")):
        for name in dirs + files:
            p = os.path.join(root, name)
            rel = os.path.relpath(p, named)
            mode = os.lstat(p).st_mode
            if stat.S_ISDIR(mode) and rel in ancestors:
                continue
            if not stat.S_ISREG(mode) or rel not in manifest:
                raise FetchError(f"{dir}: a stray entry under node_modules")
            if mode & 0o111 or _sha256(p) != manifest[rel]:
                raise FetchError(f"{dir}: a file with an exec bit or changed since fetch")
            seen.add(rel)
    if seen != set(manifest):
        raise FetchError(f"{dir}: {len(set(manifest) - seen)} file(s) of the manifest missing")
    if {_package_of(r) for r in manifest} != {e.name for e in entries}:
        raise FetchError(f"{dir}: the packages differ from the lock's")
    for e in entries:
        _check_identity(os.path.join(named, "node_modules", e.name), e)


def digest(dir):
    """-> SHA-256 hex over every entry under DIR: relative path, the whole lstat mode
    (type and permission bits, so a chmod shows), and the bytes of a regular file or
    the target of a symlink; never follows a link"""
    h = hashlib.sha256()
    root = os.fsencode(dir)
    if not stat.S_ISDIR(os.lstat(root).st_mode):
        raise OSError(f"{dir}: not a directory")

    def unreadable(e):                 # os.walk skips a directory it cannot list unless told
        raise e

    entries = []
    for top, dirs, files in os.walk(root, onerror=unreadable, followlinks=False):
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
    sub.add_parser("digest").add_argument("dir")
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
            print(digest(a.dir))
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
