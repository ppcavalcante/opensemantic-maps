#!/usr/bin/env python3
"""
The C# reference packs and the corpora's locked packages (csharp-map 03 `tools/csdeps.py`; C19,
C39, C82, C84 (2), C94 (4), C97, C98, C100, C101, C105, C116 (8)). Run with `python3 -I`. No
package code runs: a package is read as a zip, and its DLLs reach our tool only as metadata (C41).

    csdeps.py check-lock LOCK PROJECTS
        exit 0 when every LOCK line is `<id> <version> <sha512> <project>,... <compile path>...`
        in C38's id and version grammar, each project a root-relative `.csproj` path in C84's
        grammar that the projects TSV PROJECTS (deps/<c>.projects, the one the lock was made
        from) lists, each compile path under `lib/<tfm>/` or `ref/<tfm>/`, ending `.dll`, with
        no `.`, `..` or empty segment, and each package of a project's own and its closure's
        items locked for it; else exit 1 naming the line. No SDK, no network
    csdeps.py fetch LOCK DEST
        a DEST that verifies against LOCK is kept; else each package's .nupkg is fetched from
        nuget.org's flat container (lower-cased id and version, no redirect, no credential),
        compared with its line's sha512, refused when its nuspec names a DotnetTool or
        MSBuildSdk package type (C39), and only its line's compile paths extracted, into a
        staging tree beside DEST that replaces DEST only when every line passes (exit 0); else
        exit 1, DEST as it was
    csdeps.py verify LOCK DEST
        exit 0 printing `<basename of DEST>: <n> packages verified` (C116 (8)) when DEST holds
        exactly LOCK's packages, each .nupkg's sha512 its line's, each manifest exactly its
        line's compile paths with the sha256 of the .nupkg's own entry, and every extracted
        file its manifest line; else exit 1 naming why
    csdeps.py digest DEST
        one sha256 over DEST's tree (phpdeps.digest), for a witness to compare

    csdeps.py packs pin LOCK DEST --signers SIGNERS [--dotnet D]
        the pin step, run by hand at pin time (C101). Per SIGNERS line, in its order: fetch the
        .nupkg (C39), compare its sha512 with the line's (C105 (1)), extract it, compute its
        manifest's sha256, run `launch.py verify-pack` for the author, then the repository, on
        a `signed` line (none on a `hash-only` line, C100), and check an 11.0.0 pack's nuspec
        `repository` against its `vmr` line (C97). Only when all 16 pass are DEST (the
        fetched tree) and LOCK (through LOCK.tmp) replaced. Exit 2: SIGNERS outside its
        grammar, a pack listed twice, a missing or 17th pack, or `vmr` lines other than one per
        11.0.0 pack. Exit 1: a failed fetch, sha512, extraction, signer run, a `hash-only` line
        outside C100's four, or a nuspec mismatch, naming the pack. LOCK is unchanged on either.
    csdeps.py packs fetch LOCK DEST
        fetch and extract LOCK's 16 packs into a staging tree beside DEST, each checked against
        its lock line, and put it at DEST only when all 16 pass (exit 0); else exit 1, DEST as
        it was
    csdeps.py packs verify LOCK DEST
        exit 0 when DEST holds exactly LOCK's 16 packs, each .nupkg's sha512 and manifest's
        sha256 LOCK's, and every extracted file its manifest line; else exit 1 naming why (C82)

SIGNERS (pack-signers.txt, C101, C105), one space between fields, `#` lines and blank lines
ignored:
    signed <id> <version> <author sha256> <repository sha256> <sha512>
    hash-only <id> <version> symantec-timestamp-distrusted <sha512>
    vmr <id> <version> https://github.com/dotnet/dotnet <commit> aspnetcore <commit>
fingerprints 64 upper-case hex, commits 40 lower-case hex, the sha512 base64 as nuget.org's
flat container serves the file. LOCK (packs.lock, C82): exactly the 16 lines
`<id> <version> <sha512> <manifest sha256>`, in C19's order.

A corpus DEST holds, per package, `<id lower>/<version lower>/`: the `.nupkg` (read-only),
`manifest` and `pack/`, which keeps only the lock line's compile paths, each checked as below.

DEST holds, per pack, `<id lower>/<version>/`: the verified `<id lower>.<version>.nupkg`
(read-only), `manifest` (`<path>\\t<sha256>` per extracted file, sorted) and `pack/`, which
keeps only `ref/<release>/*.dll`, `data/FrameworkList.xml` and `data/PackageOverrides.txt`
(C39). Every entry of the .nupkg is checked before anything is written: no `..`, empty or `.`
segment, absolute path, backslash or unprintable name; no symlink, device or other special
mode; no encrypted entry or other compression than stored or deflated; no two names equal
after NFC and case-folding; the per-entry, total and ratio caps. A kept DLL without CLI
metadata is refused.
"""
import argparse, base64, collections, hashlib, http.client, os, re, shutil, ssl, stat, subprocess, sys, tempfile, \
    time, unicodedata, zipfile, zlib
from xml.parsers import expat

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import phpdeps  # noqa: E402  (the hardened https getter's watchdog and connection, php-map C78 (1))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCH = os.path.join(ROOT, "tools", "oracle", "csharp", "launch.py")
DOTNET = "/usr/local/share/dotnet/dotnet"           # C74's DOTNET_BIN
NUGET = "https://api.nuget.org/v3-flatcontainer/"
NETCORE, ASPNET = "Microsoft.NETCore.App.Ref", "Microsoft.AspNetCore.App.Ref"
# C19: the release of each pinned version, and the 16 packs in their order
RELEASE = {"3.1.0": "netcoreapp3.1", "3.1.10": "netcoreapp3.1", "5.0.0": "net5.0", "6.0.36": "net6.0",
           "7.0.20": "net7.0", "8.0.34": "net8.0", "9.0.23": "net9.0", "10.0.15": "net10.0", "11.0.0": "net11.0"}
PACKS = tuple((i, v) for v in ("3.1.0", "5.0.0", "6.0.36", "7.0.20", "8.0.34", "9.0.23", "10.0.15", "11.0.0")
              for i in (NETCORE, ASPNET))
PACKS = tuple((i, "3.1.10" if (i, v) == (ASPNET, "3.1.0") else v) for i, v in PACKS)
HASH_ONLY = {(NETCORE, "3.1.0"), (NETCORE, "5.0.0"), (ASPNET, "3.1.10"), (ASPNET, "5.0.0")}     # C100
VMR = "https://github.com/dotnet/dotnet"

FP = r"[0-9A-F]{64}"
SHA512 = r"[A-Za-z0-9+/]{86}=="
COMMIT = r"[0-9a-f]{40}"
ID = r"Microsoft\.(?:NETCore|AspNetCore)\.App\.Ref"
VERSION = r"[0-9]+\.[0-9]+\.[0-9]+"
SIGNER_LINE = re.compile(rf"(signed) ({ID}) ({VERSION}) ({FP}) ({FP}) ({SHA512})"
                         rf"|(hash-only) ({ID}) ({VERSION}) symantec-timestamp-distrusted ({SHA512})"
                         rf"|(vmr) ({ID}) ({VERSION}) (https://\S+) ({COMMIT}) aspnetcore ({COMMIT})")
LOCK_LINE = re.compile(rf"({ID}) ({VERSION}) ({SHA512}) ([0-9a-f]{{64}})")

Signer = collections.namedtuple("Signer", "kind id version author repository sha512")
Vmr = collections.namedtuple("Vmr", "url commit aspnetcore")

MAX_BODY = 64 << 20            # one .nupkg (the largest pinned is 8.1 MB)
MAX_FILE = 32 << 20            # one entry, uncompressed (the largest is 7.7 MB)
MAX_TOTAL = 256 << 20          # a pack's entries together, uncompressed (the largest is 52 MB)
MAX_RATIO = 200                # an entry over RATIO_FLOOR that inflates more than this (the largest is 32)
RATIO_FLOOR = 1 << 20
MAX_MEMBERS = 20000
DEADLINE = 600                 # seconds for one pack's request and body, wall clock


class LockError(Exception):
    """a LOCK or SIGNERS outside its grammar (exit 2 for SIGNERS)"""


class FetchError(Exception):
    pass


def release_of(version):
    """a pinned version -> its release mark (C19); KeyError for any other"""
    return RELEASE[version]


def _lines(path):
    """the file's lines, `#` and blank lines left out -> [(number, text)]; LockError on a
    non-ASCII byte, a CR or no final newline"""
    with open(path, "rb") as f:
        data = f.read()
    try:
        text = data.decode("ascii")
    except UnicodeDecodeError:
        raise LockError(f"{path}: a byte outside ASCII") from None
    if "\r" in text or (text and not text.endswith("\n")):
        raise LockError(f"{path}: a CR, or no final newline")
    return [(n, s) for n, s in enumerate(text.split("\n")[:-1], 1) if s and not s.startswith("#")]


def _check_set(path, pairs):
    """each of C19's 16 (id, version) once, no other"""
    seen = set()
    for n, pair in pairs:
        if pair not in PACKS:
            raise LockError(f"{path}: line {n}: {pair[0]} {pair[1]} is not one of C19's 16 packs")
        if pair in seen:
            raise LockError(f"{path}: line {n}: {pair[0]} {pair[1]} listed twice")
        seen.add(pair)
    missing = [f"{i} {v}" for i, v in PACKS if (i, v) not in seen]
    if missing:
        raise LockError(f"{path}: no line for {', '.join(missing)}")


def parse_packs_lock(path):
    """LOCK -> [(id, version, sha512, manifest sha256)] in C19's order; LockError otherwise"""
    out = []
    for n, s in _lines(path):
        m = LOCK_LINE.fullmatch(s)
        if not m:
            raise LockError(f"{path}: line {n}: not `<id> <version> <sha512> <manifest sha256>`")
        out.append((n, m.groups()))
    _check_set(path, [(n, (g[0], g[1])) for n, g in out])
    order = {p: k for k, p in enumerate(PACKS)}
    return sorted((g for _, g in out), key=lambda g: order[(g[0], g[1])])


def parse_signers(path):
    """SIGNERS -> ([Signer] in the file's order, {(id, version): Vmr}); LockError (exit 2) for a
    line outside the grammar, a pack listed twice, a missing or 17th pack, or `vmr` lines other
    than exactly one per 11.0.0 pack (C101, C105 (2))"""
    signers, vmrs = [], {}
    for n, s in _lines(path):
        m = SIGNER_LINE.fullmatch(s)
        if not m:
            raise LockError(f"{path}: line {n}: outside pack-signers.txt's grammar")
        g = [x for x in m.groups() if x is not None]
        if g[0] == "vmr":
            if (g[1], g[2]) in vmrs:
                raise LockError(f"{path}: line {n}: a second vmr line for {g[1]} {g[2]}")
            vmrs[(g[1], g[2])] = (n, Vmr(*g[3:]))
        elif g[0] == "signed":
            signers.append((n, Signer("signed", g[1], g[2], g[3], g[4], g[5])))
        else:
            signers.append((n, Signer("hash-only", g[1], g[2], None, None, g[3])))
    _check_set(path, [(n, (x.id, x.version)) for n, x in signers])
    want = {(NETCORE, "11.0.0"), (ASPNET, "11.0.0")}
    if set(vmrs) != want:
        raise LockError(f"{path}: vmr lines for {sorted(f'{i} {v}' for i, v in vmrs) or 'none'}; exactly one for each "
                        "11.0.0 pack and none for another (C105 (2))")
    return [x for _, x in signers], {k: v for k, (_, v) in vmrs.items()}


def pack_url(pid, version, base=NUGET):
    """C39: the flat container's URL, lower-cased"""
    i, v = pid.lower(), version.lower()
    return f"{base}{i}/{v}/{i}.{v}.nupkg"


def _get(url, context, out, seconds=DEADLINE):
    """GET url over https: a 200 with no redirect (C39, C101), at most MAX_BODY bytes, streamed
    into the binary file `out` within `seconds` in all; no credential, proxy or .netrc is read
    -> the body's sha512, base64"""
    deadline = time.monotonic() + seconds
    conn, dog = None, phpdeps._Watchdog(seconds)
    try:
        conn, sock, r = phpdeps._open(url, context, deadline, dog)
        if r.status != 200:
            raise FetchError(f"HTTP {r.status}" + (" (a redirect is refused, C39)" if 300 <= r.status < 400 else ""))
        length = r.getheader("Content-Length")
        if length is not None and r.getheader("Transfer-Encoding") is None:
            if not (length.isascii() and length.isdigit()):
                raise FetchError("bad Content-Length")
            if int(length) > MAX_BODY:
                raise FetchError("body over the size cap")
        h, n = hashlib.sha512(), 0
        while True:
            left = deadline - time.monotonic()
            if left <= 0:
                raise FetchError("over the total deadline")
            sock.settimeout(min(phpdeps.TIMEOUT, left))
            chunk = r.read1(1 << 16)
            if not chunk:
                break
            n += len(chunk)
            if n > MAX_BODY:
                raise FetchError("body over the size cap")
            h.update(chunk)
            out.write(chunk)
        if dog.fired:
            raise FetchError("over the total deadline")
        return base64.b64encode(h.digest()).decode()
    except phpdeps.FetchError as e:
        raise FetchError("over the total deadline" if dog.fired else str(e)) from None
    except (OSError, http.client.HTTPException, ValueError) as e:
        raise FetchError("over the total deadline" if dog.fired else f"download failed ({type(e).__name__})") from None
    finally:
        dog.close()
        if conn is not None:
            conn.close()


def _cli_metadata(data):
    """whether `data` is a PE image whose CLI header directory (entry 14) is set"""
    try:
        if data[:2] != b"MZ":
            return False
        pe = int.from_bytes(data[0x3C:0x40], "little")
        if data[pe:pe + 4] != b"PE\0\0":
            return False
        opt = pe + 24
        magic = int.from_bytes(data[opt:opt + 2], "little")
        dirs = opt + {0x10B: 96, 0x20B: 112}[magic]
        count = int.from_bytes(data[dirs - 4:dirs], "little")
        if count <= 14:
            return False
        rva, size = (int.from_bytes(data[dirs + 14 * 8 + k:dirs + 14 * 8 + k + 4], "little") for k in (0, 4))
        return rva != 0 and size >= 72
    except (KeyError, IndexError, ValueError):
        return False


def _kept(name, release):
    """the path under pack/ an entry is written to, or None (C39)"""
    parts = name.split("/")
    if len(parts) == 3 and parts[0] == "ref" and parts[1] == release and parts[2].lower().endswith(".dll"):
        return name
    if name in ("data/FrameworkList.xml", "data/PackageOverrides.txt"):
        return name
    return None


def extract(nupkg, dest, release):
    """a reference pack: check every entry of the .nupkg, then write the kept ones (C39) under
    the new directory `dest` at 0644 with O_EXCL|O_NOFOLLOW -> {relative path: sha256}"""
    def complete(kept):
        if not any(rel.startswith("ref/") for rel in kept):
            raise FetchError(f"no ref/{release}/*.dll")
        if "data/FrameworkList.xml" not in kept:
            raise FetchError("no data/FrameworkList.xml")
    return _extract(nupkg, dest, lambda name: _kept(name, release), complete)


def extract_listed(nupkg, dest, paths):
    """a corpus package: the same checks, then only the lock line's compile `paths` written (C39)"""
    want = set(paths)

    def complete(kept):
        missing = sorted(want - set(kept))
        if missing:
            raise FetchError(f"{len(missing)} listed compile path(s) not in the package, first {shown(missing[0])}")
    return _extract(nupkg, dest, lambda name: name if name in want else None, complete)


def _extract(nupkg, dest, kept_of, complete):
    """check every entry of the .nupkg, then `complete(kept paths)`, then write each entry
    `kept_of(name)` names under the new directory `dest` -> {relative path: sha256}"""
    with zipfile.ZipFile(nupkg) as z:
        infos = z.infolist()
        if len(infos) > MAX_MEMBERS:
            raise FetchError(f"more than {MAX_MEMBERS} entries")
        keys, dirs, keep, total = set(), set(), [], 0
        for i in infos:
            name = i.filename
            if phpdeps._unprintable(name):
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
            key = "/".join(unicodedata.normalize("NFC", p).casefold() for p in parts)
            if isdir:
                dirs.add(key)
                continue
            if key in keys:
                raise FetchError("two entry names equal after NFC and case-folding")
            keys.add(key)
            dirs.update(key.rsplit("/", k)[0] for k in range(1, key.count("/") + 1))
            if i.file_size > MAX_FILE:
                raise FetchError("an entry over the per-entry cap")
            if i.file_size > RATIO_FLOOR and i.file_size > MAX_RATIO * max(i.compress_size, 1):
                raise FetchError("an entry over the compression-ratio cap")
            total += i.file_size
            if total > MAX_TOTAL:
                raise FetchError("entries over the total cap together")
            rel = kept_of(name)
            if rel:
                keep.append((i, rel))
        if keys & dirs:
            raise FetchError("a file and a directory equal after NFC and case-folding")
        complete([rel for _, rel in keep])
        os.mkdir(dest)
        out = {}
        for i, rel in keep:
            data = z.read(i)
            if len(data) != i.file_size:
                raise FetchError("an entry whose length differs from its header")
            if rel.lower().endswith(".dll") and not _cli_metadata(data):
                raise FetchError(f"{rel}: a DLL with no CLI metadata (C39)")
            target = os.path.join(dest, *rel.split("/"))
            os.makedirs(os.path.dirname(target), exist_ok=True)
            fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
            with os.fdopen(fd, "wb") as f:
                os.fchmod(f.fileno(), 0o644)
                f.write(data)
            out[rel] = hashlib.sha256(data).hexdigest()
        return out


def manifest_text(files):
    return "".join(f"{rel}\t{sha}\n" for rel, sha in sorted(files.items()))


def nuspec_repository(nupkg):
    """the nuspec's `repository` url and commit -> (url, commit); FetchError when the package
    holds no single top-level .nuspec, a DTD, or no repository element"""
    repos = _nuspec_elements(nupkg, "repository")
    if len(repos) != 1:
        raise FetchError(f"{len(repos)} repository elements in the .nuspec, not one")
    return repos[0].get("url", ""), repos[0].get("commit", "")


def nuspec_types(nupkg):
    """the nuspec's package type names, as written -> [name]; FetchError as nuspec_repository"""
    return [a.get("name", "") for a in _nuspec_elements(nupkg, "packageType")]


def _nuspec_elements(nupkg, local):
    """the attributes of each element named `local` (any namespace) of the package's one
    top-level .nuspec, read with expat, a DTD refused -> [{attribute: value}]"""
    with zipfile.ZipFile(nupkg) as z:
        names = [n for n in z.namelist() if "/" not in n and n.lower().endswith(".nuspec")]
        if len(names) != 1:
            raise FetchError(f"{len(names)} top-level .nuspec files, not one")
        info = z.getinfo(names[0])
        if info.file_size > 1 << 20:
            raise FetchError("a .nuspec over 1 MiB")
        data = z.read(info)
    # the DTD is refused by the parser itself, in whatever encoding the document declares
    # (adversarial QA F3): a byte search for `<!DOCTYPE` misses UTF-16
    repos = []

    def dtd(*_):
        raise FetchError("a .nuspec with a DTD")

    def start(name, attrs):
        if name.rsplit("}", 1)[-1] == local:
            repos.append(attrs)

    parser = expat.ParserCreate(namespace_separator="}")
    parser.StartDoctypeDeclHandler = dtd
    parser.EntityDeclHandler = dtd
    parser.StartElementHandler = start
    try:
        parser.Parse(data, True)
    except expat.ExpatError:
        raise FetchError("a .nuspec that is not XML") from None
    return repos


def verify_pack(nupkg, role, fingerprint, dotnet=DOTNET):
    """C98: `launch.py verify-pack` for one signer -> its exit status"""
    p = subprocess.run([sys.executable, "-I", LAUNCH, "verify-pack", "--dotnet", dotnet, "--nupkg", nupkg,
                        "--role", role, "--fingerprint", fingerprint], stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, errors="replace")
    for line in p.stderr.splitlines()[-3:]:
        print(f"  {line}", file=sys.stderr)
    return p.returncode


def _fetch_one(pid, version, want_sha512, stage, base, context):
    """fetch, compare and extract one pack into stage/<id lower>/<version>/ -> (nupkg path,
    manifest sha256); FetchError naming why"""
    d = os.path.join(stage, pid.lower(), version)
    os.makedirs(d)
    nupkg = os.path.join(d, f"{pid.lower()}.{version}.nupkg")
    with open(nupkg, "xb") as out:
        got = _get(pack_url(pid, version, base), context, out)
    if got != want_sha512:
        raise FetchError(f"sha512 {got} differs from the recorded {want_sha512}")
    os.chmod(nupkg, 0o444)
    try:
        files = extract(nupkg, os.path.join(d, "pack"), release_of(version))
    except UnicodeDecodeError:
        # zipfile decodes a name flagged UTF-8 when it opens the archive (review round 1)
        raise FetchError("an entry name that is not UTF-8 (C39)") from None
    except (zipfile.BadZipFile, zlib.error, EOFError, OSError) as e:
        raise FetchError(f"extraction failed ({type(e).__name__})") from None
    text = manifest_text(files)
    with open(os.path.join(d, "manifest"), "x", encoding="ascii") as f:
        f.write(text)
    return nupkg, hashlib.sha256(text.encode()).hexdigest()


def _stage(dest):
    dest = os.path.abspath(dest)
    parent = os.path.dirname(dest)
    os.makedirs(parent, exist_ok=True)
    return dest, tempfile.mkdtemp(dir=parent, prefix=f".{os.path.basename(dest)}.fetch-")


def pin(lock, dest, signers_path, base=NUGET, context=None, verify=verify_pack, dotnet=DOTNET):
    """the pin step (C101) -> exit status"""
    try:
        signers, vmrs = parse_signers(signers_path)
    except (LockError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    context = context or ssl.create_default_context()
    dest, stage = _stage(dest)
    try:
        lines = {}
        for s in signers:
            name = f"{s.id} {s.version}"
            try:
                if s.kind == "hash-only" and (s.id, s.version) not in HASH_ONLY:
                    raise FetchError("a hash-only line outside C100's four packs")
                nupkg, msha = _fetch_one(s.id, s.version, s.sha512, stage, base, context)
                if s.kind == "signed":
                    for role, fp in (("author", s.author), ("repository", s.repository)):
                        if verify(nupkg, role, fp, dotnet) != 0:
                            raise FetchError(f"the {role} signer run failed (C98)")
                if (s.id, s.version) in vmrs:
                    v = vmrs[(s.id, s.version)]
                    url, commit = nuspec_repository(nupkg)
                    if url != v.url or v.url != VMR:
                        raise FetchError(f"the nuspec repository url {url!r} is not {VMR} (C97)")
                    if commit != v.commit:
                        raise FetchError(f"the nuspec repository commit {commit!r} is not {v.commit} (C97)")
            except (FetchError, OSError) as e:
                print(f"error: {name}: {e}", file=sys.stderr)
                return 1
            lines[(s.id, s.version)] = f"{s.id} {s.version} {s.sha512} {msha}\n"
            print(f"{name}: pinned ({s.kind})", file=sys.stderr)
        rc = _swap(stage, dest)
        if rc:
            return rc
        tmp = lock + ".tmp"
        with open(tmp, "w", encoding="ascii") as f:
            f.writelines(lines[p] for p in PACKS)
        os.replace(tmp, lock)
        return 0
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def fetch(lock, dest, base=NUGET, context=None):
    """packs fetch -> exit status"""
    try:
        entries = parse_packs_lock(lock)
    except (LockError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    context = context or ssl.create_default_context()
    dest, stage = _stage(dest)
    try:
        for pid, version, sha512, msha in entries:
            try:
                _, got = _fetch_one(pid, version, sha512, stage, base, context)
                if got != msha:
                    raise FetchError("the extraction's manifest differs from the lock's (C82)")
            except (FetchError, OSError) as e:
                print(f"error: {pid} {version}: {e}", file=sys.stderr)
                return 1
        return _swap(stage, dest)
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def _swap(stage, dest):
    """put stage at dest, the old dest moved aside, then removed -> 0; 1 with dest as it was"""
    parent, aside = os.path.dirname(dest), None
    try:
        if os.path.lexists(dest):
            aside = tempfile.mkdtemp(dir=parent, prefix=f".{os.path.basename(dest)}.old-")
            os.rename(dest, os.path.join(aside, "d"))
        os.rename(stage, dest)
    except OSError as e:
        print(f"error: could not replace {dest}: {e.strerror}", file=sys.stderr)
        if aside and not os.path.lexists(dest):
            os.rename(os.path.join(aside, "d"), dest)
        return 1
    finally:
        if aside:
            _rmtree(aside)
    return 0


def _rmtree(path):
    """rmtree, read-only files and their directories included"""
    for d, dirs, files in os.walk(path):
        os.chmod(d, 0o755)
    shutil.rmtree(path, ignore_errors=True)


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(1 << 20):
            h.update(chunk)
    return h.hexdigest()


def verify(lock, dest):
    """None when DEST holds exactly LOCK's packs as fetched; FetchError naming why not (C82)"""
    entries = parse_packs_lock(lock)
    if not stat.S_ISDIR(os.lstat(dest).st_mode):
        raise FetchError(f"{dest}: not a directory (a symlink is refused)")
    want = {pid.lower(): set() for pid, *_ in entries}
    for pid, version, *_ in entries:
        want[pid.lower()].add(version)
    if sorted(os.listdir(dest)) != sorted(want):
        raise FetchError(f"{dest}: holds other entries than the lock's two pack ids")
    for pid, version, sha512, msha in entries:
        name = f"{pid} {version}"
        top = os.path.join(dest, pid.lower())
        if not stat.S_ISDIR(os.lstat(top).st_mode) or sorted(os.listdir(top)) != sorted(want[pid.lower()]):
            raise FetchError(f"{name}: {top} holds other entries than the lock's versions")
        d = os.path.join(top, version)
        nupkg = f"{pid.lower()}.{version}.nupkg"
        if not stat.S_ISDIR(os.lstat(d).st_mode) or sorted(os.listdir(d)) != sorted([nupkg, "manifest", "pack"]):
            raise FetchError(f"{name}: holds other entries than the .nupkg, manifest and pack/")
        for f in (nupkg, "manifest"):
            if not stat.S_ISREG(os.lstat(os.path.join(d, f)).st_mode):
                raise FetchError(f"{name}: {f} is not a regular file")
        h = hashlib.sha512()
        with open(os.path.join(d, nupkg), "rb") as f:
            while chunk := f.read(1 << 20):
                h.update(chunk)
        if base64.b64encode(h.digest()).decode() != sha512:
            raise FetchError(f"{name}: the .nupkg's sha512 differs from the lock's")
        if _sha256(os.path.join(d, "manifest")) != msha:
            raise FetchError(f"{name}: the manifest's sha256 differs from the lock's (C82)")
        manifest = {}
        with open(os.path.join(d, "manifest"), encoding="ascii", errors="replace") as f:
            for line in f.read().split("\n")[:-1]:
                rel, _, sha = line.partition("\t")
                manifest[rel] = sha
        seen = set()
        pack = os.path.join(d, "pack")
        if not stat.S_ISDIR(os.lstat(pack).st_mode):
            raise FetchError(f"{name}: pack/ is not a directory")
        for root, dirs, files in os.walk(pack):
            for n in dirs + files:
                p = os.path.join(root, n)
                mode = os.lstat(p).st_mode
                rel = os.path.relpath(p, pack)
                if stat.S_ISDIR(mode):
                    continue
                if not stat.S_ISREG(mode) or rel not in manifest:
                    raise FetchError(f"{name}: a stray entry under pack/")
                if mode & 0o111 or _sha256(p) != manifest[rel]:
                    raise FetchError(f"{name}: {rel} has an exec bit or changed since fetch")
                seen.add(rel)
        if seen != set(manifest):
            raise FetchError(f"{name}: {len(set(manifest) - seen)} file(s) of the manifest missing")


# ── the corpus half (C33, C38, C39, C50, C84, C94 (4), C116 (8)) ────────────────────────────

# C38's grammar of an id and an exact version, as the projects mode checks them
DEP_ID = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,99}")
DEP_VERSION = re.compile(r"[0-9]+(?:\.[0-9]+){0,3}(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?")
# C84 (2): a root-relative project path; and a compile path's frame and segments (C39)
PROJECT_PATH = re.compile(r"[A-Za-z0-9_.][A-Za-z0-9_./-]*\.csproj")
COMPILE_PATH = re.compile(r"(?:lib|ref)/[A-Za-z0-9.+-]+/(?:[A-Za-z0-9_.+-]+/)*[A-Za-z0-9_.+-]+\.[Dd][Ll][Ll]")
SDKS = ("Microsoft.NET.Sdk", "Microsoft.NET.Sdk.Web", "Microsoft.NET.Sdk.Razor", "Microsoft.NET.Sdk.Worker",
        "Microsoft.NET.Sdk.BlazorWebAssembly", "Microsoft.NET.Sdk.WindowsDesktop")
REFUSED_TYPES = ("dotnettool", "msbuildsdk")          # C39: never a corpus dependency
COUNT_NAME = re.compile(r"[a-z]+(?:-[a-z]+)*")

Dep = collections.namedtuple("Dep", "id version sha512 projects paths")
Projects = collections.namedtuple("Projects", "evaluated sdk packages refused references imports counts")


def project_path(rel):
    """C84 (2): a root-relative project path, with no empty, . or .. segment"""
    return bool(PROJECT_PATH.fullmatch(rel)) and not any(s in ("", ".", "..") for s in rel.split("/"))


def compile_path(rel):
    """C39: under lib/<tfm>/ or ref/<tfm>/, ending .dll, with no empty, . or .. segment (C84 (2))"""
    return bool(COMPILE_PATH.fullmatch(rel)) and not any(s in ("", ".", "..") for s in rel.split("/"))


def shown(text, cap=200):
    """corpus or registry text for a message or a review file: each control, format, separator or
    surrogate character as \\uXXXX (C44), at most `cap` characters"""
    out = "".join(c if c.isprintable() and unicodedata.category(c) not in ("Cf", "Zl", "Zp", "Cs")
                  else f"\\u{ord(c):04x}" for c in text)
    return out if len(out) <= cap else out[:cap] + "..."


def parse_lock(path):
    """a corpus lock -> [Dep] in its order; LockError naming the first bad line (C39, C84 (2)):
    `<id> <version> <sha512> <project>,... <compile path>...`, one space between fields, each
    (id, version) once case-insensitively, at least one line, a final newline"""
    out, seen = [], set()
    for n, line in _lines(path):
        f = line.split(" ")
        bad = lambda why: LockError(f"{path}: line {n}: {why} outside the lock grammar (C38, C39)")  # noqa: E731
        if len(f) < 4 or "" in f:
            raise bad("a line")
        if not DEP_ID.fullmatch(f[0]):
            raise bad("id")
        if not DEP_VERSION.fullmatch(f[1]):
            raise bad("version")
        if not re.fullmatch(SHA512, f[2]):
            raise bad("sha512")
        projects = f[3].split(",")
        if not all(project_path(p) for p in projects) or len(set(projects)) != len(projects):
            raise bad("project field")
        if not all(compile_path(p) for p in f[4:]) or len(set(f[4:])) != len(f[4:]):
            raise bad("compile path")
        key = (f[0].lower(), f[1].lower())
        if key in seen:
            raise LockError(f"{path}: line {n}: {f[0]} {f[1]} listed twice")
        seen.add(key)
        out.append((n, Dep(f[0], f[1], f[2], tuple(projects), tuple(f[4:]))))
    if not out:
        raise LockError(f"{path}: an empty lock")
    return out


def parse_projects(path):
    """the `projects` TSV our tool wrote (deps/<c>.projects, C84 (1), C94 (4)) -> Projects; LockError
    naming the first line outside its grammar. `sdk` maps each project path, in the file's order,
    to its SDK; `packages` and `references` map it to its own checked packages [(id, version)] and
    its closure [path]; `refused` holds (path, id, version) as escaped text"""
    with open(path, "rb") as f:
        data = f.read()
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        raise LockError(f"{path}: not UTF-8") from None
    if "\r" in text or not text.endswith("\n"):
        raise LockError(f"{path}: a CR, or no final newline")
    lines = text.split("\n")[:-1]
    m = re.fullmatch(r"#evaluated\tTargetFramework=(net10\.0)\tConfiguration=(Debug|Release)", lines[0] if lines else "")
    if not m:
        raise LockError(f"{path}: line 1: not the #evaluated line")
    sdk, packages, refused, references, imports, counts = {}, {}, [], {}, {}, []
    for n, line in enumerate(lines[1:], 2):
        f = line.split("\t")
        bad = LockError(f"{path}: line {n}: outside the projects grammar (C84)")
        if any(not c.isprintable() or unicodedata.category(c) in ("Cf", "Zl", "Zp", "Cs") for c in line.replace("\t", "")):
            raise bad
        if f[0] == "project" and len(f) == 3 and project_path(f[1]) and f[2] in SDKS and f[1] not in sdk:
            sdk[f[1]] = f[2]
            packages[f[1]], references[f[1]], imports[f[1]] = [], [], []
        elif f[0] == "#count" and len(f) == 4 and COUNT_NAME.fullmatch(f[1]) and f[3].isdigit() and f[3] != "0":
            counts.append((f[1], f[2], int(f[3])))
        elif len(f) < 3 or f[1] not in sdk or counts:
            raise bad
        elif f[0] == "package" and len(f) == 4 and DEP_ID.fullmatch(f[2]) and DEP_VERSION.fullmatch(f[3]):
            packages[f[1]].append((f[2], f[3]))
        elif f[0] == "refused" and len(f) == 4:
            refused.append((f[1], f[2], f[3]))
        elif f[0] == "reference" and len(f) == 3 and project_path(f[2]):
            references[f[1]].append(f[2])
        elif f[0] == "import" and len(f) == 3:
            imports[f[1]].append(f[2])
        else:
            raise bad
    for p, refs in references.items():
        if any(r not in sdk or r == p for r in refs):
            raise LockError(f"{path}: {p}: a reference to a project the file does not list")
    return Projects(m.groups(), sdk, packages, refused, references, imports, counts)


def check_lock(lock, projects):
    """None when every line of LOCK is in the grammar and agrees with the projects TSV PROJECTS
    (C84 (2), C94 (4)): each project a line names is a project of the TSV, and each package of a
    project's own and its closure's checked items is locked, by id, for that project; LockError
    naming the line or the project otherwise"""
    deps = parse_lock(lock)
    tsv = parse_projects(projects)
    for n, d in deps:
        for p in d.projects:
            if p not in tsv.sdk:
                raise LockError(f"{lock}: line {n}: a project the projects TSV does not list (C84 (2))")
    locked = collections.defaultdict(set)
    for _, d in deps:
        for p in d.projects:
            locked[p].add(d.id.lower())
    for p in tsv.sdk:
        for q in (p, *tsv.references[p]):
            for pid, _ in tsv.packages[q]:
                if pid.lower() not in locked[p]:
                    raise LockError(f"{lock}: {pid} (a package of {q}) is not locked for {p} (C84 (2))")
    return len(deps)


def dep_dir(d):
    """a package's directory under DEST: `<id lower>/<version lower>`"""
    return d.id.lower(), d.version.lower()


def _fetch_dep(d, stage, base, context):
    """fetch, compare and extract one corpus package into stage/<id lower>/<version lower>/;
    FetchError naming why (C39)"""
    i, v = dep_dir(d)
    top = os.path.join(stage, i, v)
    os.makedirs(top)
    nupkg = os.path.join(top, f"{i}.{v}.nupkg")
    with open(nupkg, "xb") as out:
        got = _get(pack_url(d.id, d.version, base), context, out)
    if got != d.sha512:
        raise FetchError(f"sha512 {got} differs from the lock's {d.sha512}")
    os.chmod(nupkg, 0o444)
    try:
        for t in nuspec_types(nupkg):
            name = t.strip()
            # NuGet compares a type's name case-insensitively, so a spelling outside ASCII (a dotless
            # i, a long s, a zero-width space) is refused rather than compared (review round 1)
            if not name.isascii():
                raise FetchError(f"a package type outside ASCII, {shown(t)!r} (C39)")
            if name.casefold() in REFUSED_TYPES:
                raise FetchError(f"a {name} package (C39)")
        files = extract_listed(nupkg, os.path.join(top, "pack"), d.paths)
    except UnicodeDecodeError:
        # zipfile decodes a name flagged UTF-8 when it opens the archive (review round 1)
        raise FetchError("an entry name that is not UTF-8 (C39)") from None
    except (zipfile.BadZipFile, zlib.error, EOFError, OSError) as e:
        raise FetchError(f"extraction failed ({type(e).__name__})") from None
    if not os.path.isdir(os.path.join(top, "pack")):
        os.mkdir(os.path.join(top, "pack"))
    with open(os.path.join(top, "manifest"), "x", encoding="ascii") as f:
        f.write(manifest_text(files))


def fetch_deps(lock, dest, base=NUGET, context=None):
    """fetch LOCK DEST -> exit status: a DEST that verifies against LOCK is kept; else each line's
    package is fetched into a staging tree beside DEST, which replaces DEST only when every line
    succeeded (exit 0); else exit 1, DEST as it was"""
    try:
        deps = [d for _, d in parse_lock(lock)]
    except (LockError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    if os.path.lexists(dest):
        try:
            verify_deps(lock, dest)
            print(f"{dest}: kept, it verifies against {lock}", file=sys.stderr)
            return 0
        except (LockError, FetchError, OSError):
            pass
    context = context or ssl.create_default_context()
    dest, stage = _stage(dest)
    try:
        for d in deps:
            try:
                _fetch_dep(d, stage, base, context)
            except (FetchError, OSError) as e:
                print(f"error: {d.id} {d.version}: {e}", file=sys.stderr)
                return 1
        return _swap(stage, dest)
    finally:
        _rmtree(stage)


def verify_deps(lock, dest):
    """the number of LOCK's packages when DEST holds exactly them as fetched: each .nupkg's
    sha512 the lock's, each manifest exactly the lock line's compile paths with the sha256 of the
    package's own entry, and each extracted file its manifest line; FetchError naming why not"""
    deps = [d for _, d in parse_lock(lock)]
    if not stat.S_ISDIR(os.lstat(dest).st_mode):
        raise FetchError(f"{dest}: not a directory (a symlink is refused)")
    want = collections.defaultdict(set)
    for d in deps:
        i, v = dep_dir(d)
        want[i].add(v)
    if sorted(os.listdir(dest)) != sorted(want):
        raise FetchError(f"{dest}: holds other entries than the lock's package ids")
    for i, versions in want.items():
        top = os.path.join(dest, i)
        if not stat.S_ISDIR(os.lstat(top).st_mode) or sorted(os.listdir(top)) != sorted(versions):
            raise FetchError(f"{shown(i)}: holds other entries than the lock's versions")
    for d in deps:
        name = f"{d.id} {d.version}"
        i, v = dep_dir(d)
        top = os.path.join(dest, i, v)
        nupkg = f"{i}.{v}.nupkg"
        if not stat.S_ISDIR(os.lstat(top).st_mode) or sorted(os.listdir(top)) != sorted([nupkg, "manifest", "pack"]):
            raise FetchError(f"{name}: holds other entries than the .nupkg, manifest and pack/")
        for f in (nupkg, "manifest"):
            if not stat.S_ISREG(os.lstat(os.path.join(top, f)).st_mode):
                raise FetchError(f"{name}: {f} is not a regular file")
        h = hashlib.sha512()
        with open(os.path.join(top, nupkg), "rb") as f:
            while chunk := f.read(1 << 20):
                h.update(chunk)
        if base64.b64encode(h.digest()).decode() != d.sha512:
            raise FetchError(f"{name}: the .nupkg's sha512 differs from the lock's")
        try:
            with zipfile.ZipFile(os.path.join(top, nupkg)) as z:
                expected = {rel: hashlib.sha256(z.read(rel)).hexdigest() for rel in d.paths}
        except (KeyError, zipfile.BadZipFile, zlib.error, EOFError, UnicodeDecodeError) as e:
            raise FetchError(f"{name}: the .nupkg lacks a listed compile path ({type(e).__name__})") from None
        with open(os.path.join(top, "manifest"), "rb") as f:
            if f.read() != manifest_text(expected).encode("ascii"):
                raise FetchError(f"{name}: the manifest differs from the lock line and its package")
        pack = os.path.join(top, "pack")
        if not stat.S_ISDIR(os.lstat(pack).st_mode):
            raise FetchError(f"{name}: pack/ is not a directory")
        seen = set()
        for root, dirs, files in os.walk(pack):
            for n in dirs + files:
                p = os.path.join(root, n)
                mode = os.lstat(p).st_mode
                rel = os.path.relpath(p, pack)
                if stat.S_ISDIR(mode):
                    continue
                if not stat.S_ISREG(mode) or rel not in expected:
                    raise FetchError(f"{name}: a stray entry under pack/")
                if mode & 0o111 or _sha256(p) != expected[rel]:
                    raise FetchError(f"{name}: {shown(rel)} has an exec bit or changed since fetch")
                seen.add(rel)
        if seen != set(expected):
            raise FetchError(f"{name}: {len(set(expected) - seen)} file(s) of the manifest missing")
    return len(deps)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check-lock")
    c.add_argument("lock")
    c.add_argument("projects")
    for cmd in ("fetch", "verify"):
        c = sub.add_parser(cmd)
        c.add_argument("lock")
        c.add_argument("dest")
    sub.add_parser("digest").add_argument("dest")
    packs = sub.add_parser("packs").add_subparsers(dest="step", required=True)
    for step in ("pin", "fetch", "verify"):
        p = packs.add_parser(step)
        p.add_argument("lock")
        p.add_argument("dest")
        if step == "pin":
            p.add_argument("--signers", required=True)
            p.add_argument("--dotnet", default=DOTNET)
    a = ap.parse_args(argv)
    try:
        if a.cmd == "check-lock":
            n = check_lock(a.lock, a.projects)
            print(f"{a.lock}: {n} lines checked against {a.projects}", file=sys.stderr)
            return 0
        if a.cmd == "fetch":
            return fetch_deps(a.lock, a.dest)
        if a.cmd == "verify":
            n = verify_deps(a.lock, a.dest)
            print(f"{os.path.basename(os.path.abspath(a.dest))}: {n} packages verified", file=sys.stderr)   # C116 (8)
            return 0
        if a.cmd == "digest":
            print(phpdeps.digest(a.dest))
            return 0
        if a.step == "pin":
            return pin(os.path.abspath(a.lock), a.dest, a.signers, dotnet=a.dotnet)
        if a.step == "fetch":
            return fetch(a.lock, a.dest)
        verify(a.lock, a.dest)
        print(f"{a.dest}: 16 packs verified", file=sys.stderr)
        return 0
    except (LockError, FetchError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
