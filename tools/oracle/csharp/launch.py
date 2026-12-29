#!/usr/bin/env python3
"""
The one launcher of every `dotnet` process (csharp-map 03 `tools/oracle/csharp/launch.py`; C38,
C41, C64, C79, C83, C85, C96-C99). Run it with `python3 -I`.

    launch.py check --dotnet D [--lock L]
    launch.py build --dotnet D [--lock L] [--src DIR] [--tool DIR]
    launch.py surface --dotnet D --packs DIR --release R --out TSV [--lock L] [--tool DIR]
                      [--packs-lock L] [--syntax-kind NAME ...]
    launch.py oracle --dotnet D --root DIR --files LIST --deps DIR --surface TSV --packs DIR --run DIR
                     --out TSV [--lock L] [--tool DIR] [--packs-lock L] [--deps-lock L]
    launch.py projects --dotnet D --root DIR --projects LIST --out TSV [--lock L] [--tool DIR]
    launch.py restore --dotnet D --project GEN --index N --out ASSETS --hashes TSV [--lock L]
    launch.py verify-pack --dotnet D --nupkg F --role author|repository --fingerprint HEX [--lock L]

Before any `dotnet` process starts, every subcommand refuses (exit 2) a relative path and a
refused variable in its own environment (DOTNET_STARTUP_HOOKS, DOTNET_ADDITIONAL_DEPS,
DOTNET_SHARED_STORE, CORECLR_ENABLE_PROFILING, CORECLR_PROFILER*, a DOTNET_ROOT other than
--dotnet's directory, C41); then checks the SDK against sdk.lock (--lock, beside this file by
default): each `file` line's sha256, each `tree` line's one sha256 over the sorted (path,
sha256) list of every file under its directories, no version under host/fxr/, sdk/ or
shared/Microsoft.NETCore.App/ but the pinned one, and no entry of the fingerprinted set
writable by this user, its group or others, or owned by anyone but root (C85, C99 (3));
`surface` then checks our tool's three files against the stamp `build` wrote (C41). Any
difference exits 4. Then an input that is not a regular file whose real path lies under an
allowed root is refused (exit 2, C41), a fresh 0700 run directory under
scan-results/csharp-map/run/ is made (a run directory a killed run left is removed first), and
the run directory, the cwd, the project file's directory and each of their ancestors up to `/`
must hold no `global.json`, `Directory.Build.*`, `Directory.Packages.props`, `*.rsp` or
`NuGet.Config` in any letter case (C38, C79 (3)), else exit 2. Every `dotnet` process runs under
`env -i` with C38's allowlist plus DOTNET_EnableDiagnostics=0, with the run directory as its cwd,
HOME, DOTNET_CLI_HOME, TMPDIR and NUGET_PACKAGES, inside the `sandbox-exec` profile rendered from
sandbox.sb.tmpl: no network, writes only to the run directory, content reads only under the SDK,
the run directory, the system libraries and the subcommand's read roots, `process-exec` of the
muxer and the SDK's `csc` only, mach-lookup to `com.apple.trustd.agent` for verify-pack only
(C98, C99 (2)). The run directory is removed on every exit.

check runs `dotnet --version` and exits 4 unless it prints sdk.lock's `sdk-version` (C96).

build copies the regular files `git ls-files` lists under --src (tools/oracle/csharp/CsMap by
default; a `bin` or `obj` under it exits 2) into the run directory, writes nuget-offline.config
beside them, and runs, with C38's flags (-noAutoResponse, -nodeReuse:false,
--disable-build-servers, ImportDirectoryBuildProps/Targets/PackagesProps false,
BaseIntermediateOutputPath and BaseOutputPath inside the run directory): `dotnet msbuild -pp`,
whose every import must be an SDK file (sdk/<version>/ or sdk-manifests/) or a run-directory file,
else exit 2 (C79 (5)); `dotnet restore` against the offline config; `dotnet build --no-restore
-c Release`. Its CsMap.dll, .deps.json and .runtimeconfig.json are then written into --tool
(.csharp-tool by default) through temporary names, and `stamp` last, one `<sha256>  <name>` line
each (C64, C79 (1)).

surface reads one release's two reference packs from --packs (the extraction `csdeps.py packs
fetch` made: `<id lower>/<version>/pack/`), the two the packs lock names for --release
(`netcoreapp3.1`, `net5.0` ... `net11.0`), and runs our tool as `<dotnet> exec --runtimeconfig
<ours> --depsfile <ours> <CsMap.dll> <manifest>`, the manifest naming its inputs as absolute paths
(C41): each `ref/<release>/*.dll` and `data/FrameworkList.xml`, the --syntax-kind names to check,
and the BCL, Roslyn and Razor directories its load set allows. Its TSV is renamed to --out.

oracle (C20, C41, C42, C81, C82, C116 (5)) runs our tool's oracle mode on one corpus inside the
profile, its content reads the tool directory, --root, --deps, the analysed TFM's two packs under
--packs and the surface; it writes the run directory only. --run is the caller's: it must exist
as a directory (not a link) owned by this user, mode 0700, empty, with no MSBuild or NuGet input
in it or above it, and is not removed afterwards (the shadows and their manifest stay there).
LIST holds root-relative paths, one per line (`corpus.py files`), each a regular file under
--root. The deps lock (--deps-lock, by default deps/<basename of --deps>.lock beside this file)
and its `.projects` file name the in-scope projects and each package's projects; the lock is
verified against --deps first (csdeps.verify_deps). With no lock file the deps directory must be
empty and no project has a package. The manifest names each file, project and package compile
DLL, the net10.0 reference DLLs of packs.lock's two 10.0 packs, the surface, `#dotnet`'s sha256
(of the sorted `# dotnet-pack:` lines from packs.lock, C82 (4)) and where to write the loaded-
assembly list, which must name only our DLL, the BCL directly under shared/Microsoft.NETCore.App/
<runtime>/ and the four allowed SDK DLLs, else exit 2 (C41). The TSV is renamed to --out on exit 0
only (C45).

projects runs our tool's one project reader (C40, C84 (1)) inside the profile, its content reads
the tool directory and --root (a real directory, not a link): LIST holds root-relative project
paths, one per line, each in C84's grammar and a regular file under --root (else exit 2), and the
manifest names the root and each file's real path. Its TSV is renamed to --out.

restore (C38, C66, C79) takes one generated project under scan-results/csharp-map/ with no obj/
beside it, refuses it (exit 2) unless it is exactly `<Project Sdk="Microsoft.NET.Sdk">`, one
TargetFramework net10.0 and PackageReference items with only an Include and a Version in C38's
grammar (read by expat, no DTD, comment or processing instruction), and writes it again from
those items as `p<N>/gen.csproj` in its fresh run directory, beside nuget-restore.config (one
source, api.nuget.org, every id mapped to it). `dotnet msbuild -pp` runs inside the profile and
every import must be an SDK or run-directory file (C79 (5)); then `dotnet restore --configfile`
with C38's flags runs outside the profile, which denies the network (03 Effects). Its
project.assets.json is renamed to --out and, to --hashes, one `<id lower>/<version lower>\t<sha512
base64>` line per .nupkg the restore stored, the sha512 of the downloaded file. The run directory
is named on stderr and removed on exit, the package folder with it.

verify-pack copies one .nupkg into the run directory and runs `dotnet nuget verify --all
--configfile <c>` under NUGET_CERT_REVOCATION_MODE=offline, the config holding `<clear />`
sources, signatureValidationMode=require and one trusted signer, the --role's (`author`, or
`repository` with nuget.org's service index), with the --fingerprint (C83, C98). It exits 1 when
verify exits non-zero; verify's text is never parsed. Only `csdeps.py packs pin` calls it (C101).

Exit: 0 done; 1 dotnet failed, or a file could not be read or written; 2 a refusal before dotnet
starts, or our tool's own refusal of its TSV or load set; 3 our tool's refusal of what it read (an
id twice with two kinds, a FrameworkList that differs from the pack, an unknown SyntaxKind); 4 a
fingerprint or stamp that differs.
"""
import argparse, base64, hashlib, os, pathlib, re, shutil, stat, subprocess, sys, tempfile, unicodedata

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RUNS = ROOT / "scan-results" / "csharp-map" / "run"
TOOL = ROOT / ".csharp-tool"
SDK_LOCK = HERE / "sdk.lock"
PACKS_LOCK = HERE / "packs.lock"
PROFILE = HERE / "sandbox.sb.tmpl"
OFFLINE = HERE / "nuget-offline.config"
RESTORE_CONFIG = HERE / "nuget-restore.config"
WORK = ROOT / "scan-results" / "csharp-map"
MAX_GEN, MAX_ASSETS = 1 << 16, 1 << 26
ORACLE_TFM = "net10.0"
SDK_DLLS = ("Roslyn/bincore/Microsoft.CodeAnalysis.dll", "Roslyn/bincore/Microsoft.CodeAnalysis.CSharp.dll",
            "Sdks/Microsoft.NET.Sdk.Razor/source-generators/Microsoft.CodeAnalysis.Razor.Compiler.dll",
            "Sdks/Microsoft.NET.Sdk.Razor/source-generators/Microsoft.AspNetCore.Razor.Utilities.Shared.dll")
TOOL_FILES = ("CsMap.dll", "CsMap.deps.json", "CsMap.runtimeconfig.json")
REFUSED = ("DOTNET_STARTUP_HOOKS", "DOTNET_ADDITIONAL_DEPS", "DOTNET_SHARED_STORE", "CORECLR_ENABLE_PROFILING")
RELEASE = re.compile(r"netcoreapp3\.1|net([5-9]|1[01])\.0")
FINGERPRINT = re.compile(r"[0-9A-F]{64}")
# C38's flags for every MSBuild run (C64, C79 (4))
MSBUILD = ("-noAutoResponse", "-nodeReuse:false", "-p:ImportDirectoryBuildProps=false",
           "-p:ImportDirectoryBuildTargets=false", "-p:ImportDirectoryPackagesProps=false")


class Refused(Exception):
    """a refusal: exit `code`, one message line on stderr"""

    def __init__(self, code, msg):
        super().__init__(msg)
        self.code = code


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


# ── the environment and the inputs (exit 2) ─────────────────────────────────────────────────

def refuse_environment(root):
    """C41: a variable that would load code into a dotnet process, or point it at another SDK"""
    bad = sorted(k for k in os.environ if k in REFUSED or k.startswith("CORECLR_PROFILER"))
    if "DOTNET_ROOT" in os.environ and os.path.realpath(os.environ["DOTNET_ROOT"]) != root:
        bad.append("DOTNET_ROOT")
    if bad:
        raise Refused(2, f"refusing to start dotnet: {', '.join(bad)} set")


def absolute(*paths):
    for p in paths:
        if p is not None and not os.path.isabs(p):
            raise Refused(2, f"refusing a relative path ({len(p)} characters); pass absolute paths")


def safe_text(path):
    """a path a manifest line or the profile can carry: no control character, tab, quote or backslash"""
    if any(c in '"\\' or not c.isprintable() for c in path):
        raise Refused(2, "refusing a path holding a quote, a backslash or a control character")
    return path


def regular_under(path, roots):
    """C41: an input must be a regular file (not a link) whose real path lies under an allowed root
    -> its real path"""
    try:
        st = os.lstat(path)
    except OSError:
        raise Refused(2, f"refusing a missing input: {os.path.basename(path)}") from None
    if not stat.S_ISREG(st.st_mode):
        raise Refused(2, f"refusing an input that is not a regular file (a link, a directory): {os.path.basename(path)}")
    real = os.path.realpath(path)
    if not any(real.startswith(r.rstrip("/") + "/") for r in roots):
        raise Refused(2, f"refusing an input outside the allowed roots: {os.path.basename(path)}")
    return safe_text(real)


def bad_name(name):
    """an MSBuild or NuGet input's name, compared as APFS opens names: NFC, then case-folded, so
    `global.j\u017fon` (LONG S) is `global.json` (adversarial QA F1)"""
    n = unicodedata.normalize("NFC", name).casefold()
    return (n in ("global.json", "directory.packages.props", "nuget.config")
            or n.startswith("directory.build.") or n.endswith(".rsp"))


def refuse_ancestors(*dirs):
    """C38, C79 (3): each directory and every ancestor to / holds no MSBuild or NuGet input"""
    seen = set()
    for d in dirs:
        d = os.path.realpath(d)
        while d not in seen:
            seen.add(d)
            try:
                names = os.listdir(d)
            except OSError:
                raise Refused(2, f"refusing a directory whose entries cannot be listed: {d}") from None
            for n in sorted(names):
                if bad_name(n):
                    raise Refused(2, f"refusing to run dotnet: {os.path.join(d, n)} is an MSBuild or NuGet input")
            if d == "/":
                break
            d = os.path.dirname(d)


# ── the SDK fingerprint and the stamp (exit 4) ──────────────────────────────────────────────

def read_sdk_lock(path):
    """sdk.lock -> (version, runtime, [(rel, sha)], [(rels, sha)]): `sdk-version V`,
    `runtime-version V`, `file <rel> <sha256>` and `tree <rel>[,<rel>...] <sha256>` lines, `#` comments"""
    version = runtime = None
    files, trees = [], []
    for n, line in enumerate(pathlib.Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not line or line.startswith("#"):
            continue
        f = line.split(" ")
        if f[0] == "sdk-version" and len(f) == 2:
            version = f[1]
        elif f[0] == "runtime-version" and len(f) == 2:
            runtime = f[1]
        elif f[0] in ("file", "tree") and len(f) == 3 and re.fullmatch(r"[0-9a-f]{64}", f[2]):
            rels = f[1].split(",")
            if any(r in ("", ".", "..") or r.startswith("/") or "/../" in f"/{r}/" for r in rels):
                raise Refused(4, f"sdk.lock: line {n}: a path leaves the SDK")
            (files if f[0] == "file" else trees).append((f[1], f[2]))
        else:
            raise Refused(4, f"sdk.lock: line {n}: not a lock line")
    if not version or not runtime:
        raise Refused(4, "sdk.lock: no sdk-version or runtime-version line")
    need = {f"dotnet", f"host/fxr/{runtime}/libhostfxr.dylib", f"shared/Microsoft.NETCore.App/{runtime}/libhostpolicy.dylib",
            f"sdk/{version}/Roslyn/bincore/Microsoft.CodeAnalysis.dll",
            f"sdk/{version}/Roslyn/bincore/Microsoft.CodeAnalysis.CSharp.dll",
            f"sdk/{version}/Sdks/Microsoft.NET.Sdk.Razor/source-generators/Microsoft.CodeAnalysis.Razor.Compiler.dll",
            f"sdk/{version}/Sdks/Microsoft.NET.Sdk.Razor/source-generators/Microsoft.AspNetCore.Razor.Utilities.Shared.dll"}
    trees_need = {f"shared/Microsoft.NETCore.App/{runtime}", f"sdk/{version},sdk-manifests,packs"}
    if need - {r for r, _ in files} or trees_need - {r for r, _ in trees}:
        raise Refused(4, "sdk.lock: a required file or tree line is missing (C41, C85)")
    return version, runtime, files, trees


def tree_sha(root, rels):
    """one sha256 over the sorted (path, sha256) list of every file under `rels` of `root`, a
    link as `link:<target>` (the measurement's sdkhash.py, sdk-measurements §2) -> (hex, [entry])"""
    items, entries = [], []
    for rel in rels:
        top = os.path.join(root, rel)
        if not os.path.isdir(top) or os.path.islink(top):
            raise Refused(4, f"the SDK has no directory {rel}")
        entries.append(top)
        for d, dirs, files in os.walk(top):
            for n in dirs + files:
                p = os.path.join(d, n)
                entries.append(p)
                if n in dirs and os.path.islink(p):
                    items.append((os.path.relpath(p, root), "link:" + os.readlink(p)))
            for n in files:
                p = os.path.join(d, n)
                if os.path.islink(p):
                    items.append((os.path.relpath(p, root), "link:" + os.readlink(p)))
                else:
                    items.append((os.path.relpath(p, root), sha256(p)))
    items.sort()
    return hashlib.sha256("".join(f"{a}\t{b}\n" for a, b in items).encode()).hexdigest(), entries


def check_sdk(dotnet, lock):
    """compare the SDK under dotnet's directory with sdk.lock -> (root, version, runtime); Refused(4)
    on the first difference, then on any entry of host/fxr/, sdk/ or shared/Microsoft.NETCore.App/
    but the pinned version (C41), then on an entry this user, its group or others can write, then
    on one not owned by root (C85)"""
    root = os.path.dirname(dotnet)
    version, runtime, files, trees = read_sdk_lock(lock)
    entries = [root]
    for rel, want in files:
        p = os.path.join(root, rel)
        if not os.path.isfile(p) or sha256(p) != want:
            raise Refused(4, f"the SDK's {rel} differs from sdk.lock (C41)")
        entries.append(p)
        d = os.path.dirname(p)
        while d.startswith(root + "/"):
            entries.append(d)
            d = os.path.dirname(d)
    for rels, want in trees:
        got, under = tree_sha(root, rels.split(","))
        if got != want:
            raise Refused(4, f"the SDK's files under {rels} differ from sdk.lock (C85)")
        entries += under
    # C41: no other version beside the pinned one, where the muxer could resolve it
    for parent, pinned in (("host/fxr", runtime), ("sdk", version), ("shared/Microsoft.NETCore.App", runtime)):
        for name in sorted(os.listdir(os.path.join(root, parent))):
            if name != pinned:
                raise Refused(4, f"the SDK's {parent} holds {name}, a version sdk.lock does not pin (C41)")
        entries.append(os.path.join(root, parent))
    for p in entries:
        if os.lstat(p).st_mode & (stat.S_IWGRP | stat.S_IWOTH) or os.access(p, os.W_OK, follow_symlinks=False):
            raise Refused(4, f"the SDK's {os.path.relpath(p, root)} is writable by this user, its group or others (C85)")
    for p in entries:
        if os.lstat(p).st_uid != 0:
            raise Refused(4, f"the SDK's {os.path.relpath(p, root)} is not owned by root (C85)")
    return root, version, runtime


def check_stamp(tool):
    """our tool's three files against the stamp `build` wrote (C41) -> their real paths"""
    try:
        lines = (pathlib.Path(tool) / "stamp").read_text(encoding="utf-8").splitlines()
    except OSError:
        raise Refused(4, "our tool has no stamp: run make csharp-tool") from None
    stamped = dict(reversed(line.split("  ", 1)) for line in lines if "  " in line)
    if sorted(stamped) != sorted(TOOL_FILES) or len(lines) != len(TOOL_FILES):
        raise Refused(4, "our tool's stamp does not name exactly its three files")
    out = {}
    for name in TOOL_FILES:
        p = os.path.join(tool, name)
        if not os.path.isfile(p) or os.path.islink(p) or sha256(p) != stamped[name]:
            raise Refused(4, f"our tool's {name} differs from its stamp: run make csharp-tool")
        out[name] = os.path.realpath(p)
    return out


# ── the run directory, the profile, the process ─────────────────────────────────────────────

def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def new_run():
    """a fresh 0700 run directory under RUNS, by real path, with its home, tmp and nuget
    subdirectories and an `owner` file naming this launcher; one a killed run left is removed.
    It is made as `new-*` and renamed to `run-*` once its owner is written, so a concurrent
    launcher's sweep never removes it half made (adversarial QA): the sweep removes a `run-*`
    whose owner is missing or dead, and a `new-*` only when its owner file names a dead pid (one
    with no owner file is still being made). A failure while making it removes it."""
    RUNS.mkdir(parents=True, exist_ok=True)
    runs = pathlib.Path(os.path.realpath(RUNS))
    for old in runs.iterdir():
        if not old.name.startswith(("run-", "new-")) or old.is_symlink() or not old.is_dir():
            continue
        try:
            owner = int((old / "owner").read_text().strip())
        except (OSError, ValueError):
            owner = None
        if owner is None and old.name.startswith("new-"):
            continue
        if owner is None or not alive(owner):
            shutil.rmtree(old, ignore_errors=True)
    made = pathlib.Path(os.path.realpath(tempfile.mkdtemp(prefix="new-", dir=runs)))   # mode 0700
    try:
        (made / "owner").write_text(f"{os.getpid()}\n")
        for sub in ("home", "tmp", "nuget"):
            (made / sub).mkdir(mode=0o700)
        run = made.with_name("run-" + made.name[len("new-"):])
        os.rename(made, run)
    except BaseException:
        shutil.rmtree(made, ignore_errors=True)
        raise
    return run


def environment(root, run, extra=None):
    """C38's allowlist plus DOTNET_EnableDiagnostics=0, under `env -i`"""
    env = {"PATH": "/usr/bin:/bin", "HOME": f"{run}/home", "DOTNET_CLI_HOME": f"{run}/home", "TMPDIR": f"{run}/tmp/",
           "NUGET_PACKAGES": f"{run}/nuget", "DOTNET_CLI_TELEMETRY_OPTOUT": "1", "DOTNET_NOLOGO": "1",
           "MSBUILDDISABLENODEREUSE": "1", "DOTNET_CLI_USE_MSBUILD_SERVER": "0",
           "DOTNET_SKIP_FIRST_TIME_EXPERIENCE": "1", "DOTNET_GENERATE_ASPNET_CERTIFICATE": "false",
           "DOTNET_ADD_GLOBAL_TOOLS_TO_PATH": "false", "DOTNET_EnableDiagnostics": "0", "DOTNET_ROOT": root,
           "LANG": "C.UTF-8"}
    env.update(extra or {})
    return ["/usr/bin/env", "-i"] + [f"{k}={v}" for k, v in sorted(env.items())]


def profile(run, reads=(), mach=False):
    """sandbox.sb.tmpl rendered into the run directory -> its path"""
    text = PROFILE.read_text(encoding="utf-8")
    lines = "\n".join(f'(allow file-read* (subpath "{safe_text(r)}"))' for r in reads)
    text = text.replace(";; @READS@", lines).replace(
        ";; @MACH@", '(allow mach-lookup (global-name "com.apple.trustd.agent"))' if mach else "")
    p = run / "profile.sb"
    p.write_text(text, encoding="utf-8")
    return p


def jailed(root, run, argv, reads=(), mach=False, extra=None):
    """argv under env -i and the rendered profile, cwd the run directory -> CompletedProcess"""
    cmd = environment(root, run, extra) + ["/usr/bin/sandbox-exec", "-f", str(profile(run, reads, mach)),
                                           "-D", f"SDK={root}", "-D", f"RUN={run}"] + argv
    return subprocess.run(cmd, cwd=run, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace")


def tail(p, n=20):
    """the last lines of a run's output, for the one stderr line (identifiers only)"""
    text = (p.stdout or "") + (p.stderr or "")
    return [line for line in text.splitlines() if line.strip()][-n:]


def publish(out, data):
    tmp = pathlib.Path(out + ".tmp")
    try:
        tmp.write_bytes(data)
        os.replace(tmp, out)
    except OSError:
        tmp.unlink(missing_ok=True)
        raise


# ── subcommands ─────────────────────────────────────────────────────────────────────────────

def check(dotnet, sdk):
    root, version, _ = sdk
    run = new_run()
    try:
        refuse_ancestors(run, os.getcwd())
        p = jailed(root, run, [dotnet, "--version"])
        if p.returncode != 0:
            raise Refused(1, f"dotnet --version exited {p.returncode}")
        if p.stdout.strip() != version:
            raise Refused(4, f"dotnet --version printed {p.stdout.strip()!r}, not sdk.lock's {version} (C96)")
    finally:
        shutil.rmtree(run, ignore_errors=True)
    print(f"launch.py: the SDK under {root} matches sdk.lock ({version})", file=sys.stderr)


GIT_ENV = {"PATH": "/usr/bin:/bin", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null", "LC_ALL": "C"}


def git_files(src):
    """the regular files `git ls-files` lists under src -> [relative path]; Refused(2) otherwise"""
    # /usr/bin/git with no system or global config and no inherited GIT_* variable (security
    # review): GIT_INDEX_FILE, GIT_DIR or a `git` earlier on PATH would change what is listed.
    # core.fsmonitor is off: the repository's own config could name a command (adversarial QA)
    p = subprocess.run(["/usr/bin/git", "-c", "core.fsmonitor=false", "-C", src, "ls-files", "-z", "--", "."],
                       capture_output=True, stdin=subprocess.DEVNULL, env=GIT_ENV)
    if p.returncode != 0:
        raise Refused(2, "refusing a --src that is not in a git work tree (C79 (1))")
    out = []
    for rel in sorted(p.stdout.decode("utf-8", "replace").split("\0")):
        if not rel:
            continue
        st = os.lstat(os.path.join(src, rel))
        if not stat.S_ISREG(st.st_mode):
            raise Refused(2, f"refusing a committed entry that is not a regular file: {rel}")
        out.append(rel)
    if not out:
        raise Refused(2, "refusing a --src with no committed file")
    return out


def imports(pp):
    """the files `msbuild -pp` lists as imported: a line starting `/` just above a `====` line"""
    lines = pp.splitlines()
    return [a for a, b in zip(lines, lines[1:]) if a.startswith("/") and b and set(b) == {"="}]


def build(dotnet, sdk, src, tool):
    src = os.path.realpath(src)
    for d in ("bin", "obj"):
        if os.path.lexists(os.path.join(src, d)):
            raise Refused(2, f"refusing a --src holding {d}/ (C79 (1))")
    files = git_files(src)
    projects = [f for f in files if "/" not in f and f.endswith(".csproj")]
    if len(projects) != 1:
        raise Refused(2, "refusing a --src without exactly one top-level .csproj")
    root, version, _ = sdk
    run = new_run()
    try:
        proj_dir = run / "src"
        for rel in files:
            dst = proj_dir / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(os.path.join(src, rel), dst)
        config = run / "nuget-offline.config"
        shutil.copyfile(OFFLINE, config)
        refuse_ancestors(run, os.getcwd(), *{(proj_dir / f).parent for f in files})
        proj = str(proj_dir / projects[0])
        # Release in all three runs, so -pp and restore evaluate the configuration the build uses (QA, security N1)
        paths = (f"-p:BaseIntermediateOutputPath={run}/obj/", f"-p:BaseOutputPath={run}/bin/",
                 f"-p:RestoreConfigFile={config}", "-p:Configuration=Release")
        p = jailed(root, run, [dotnet, "msbuild", proj, f"-pp:{run}/pp.xml", *MSBUILD, *paths])
        if p.returncode != 0:
            raise Refused(1, "dotnet msbuild -pp failed: " + " | ".join(tail(p, 5)))
        sdk_dirs = (f"{root}/sdk/{version}/", f"{root}/sdk-manifests/", f"{run}/")
        found = imports((run / "pp.xml").read_text(encoding="utf-8", errors="replace"))
        outside = sorted({i for i in found if not i.startswith(sdk_dirs)})
        if not found or outside:
            raise Refused(2, f"refusing a build importing {len(outside)} file(s) outside the SDK and the run "
                             f"directory (C79 (5)): {', '.join(outside[:5])}")
        print(f"launch.py: build: -pp lists {len(set(found))} imports, all SDK or run-directory files", file=sys.stderr)
        p = jailed(root, run, [dotnet, "restore", proj, "--configfile", str(config), "--disable-build-servers",
                               *MSBUILD, *paths])
        if p.returncode != 0:
            raise Refused(1, "dotnet restore failed: " + " | ".join(tail(p, 5)))
        p = jailed(root, run, [dotnet, "build", proj, "--no-restore", "-c", "Release", "--disable-build-servers",
                               *MSBUILD, *paths])
        if p.returncode != 0:
            raise Refused(1, "dotnet build failed: " + " | ".join(tail(p, 8)))
        stem = projects[0][:-len(".csproj")]
        built = run / "bin" / "Release" / f"net{version.split('.')[0]}.0"
        names = {f"{stem}{n[len('CsMap'):]}": n for n in TOOL_FILES}
        os.makedirs(tool, exist_ok=True)
        stamp = []
        for have, name in sorted(names.items(), key=lambda kv: kv[1]):
            data = (built / have).read_bytes()
            publish(os.path.join(tool, name), data)
            stamp.append(f"{hashlib.sha256(data).hexdigest()}  {name}\n")
        publish(os.path.join(tool, "stamp"), "".join(stamp).encode())
    finally:
        shutil.rmtree(run, ignore_errors=True)
    print(f"launch.py: built {tool}/CsMap.dll inside the profile", file=sys.stderr)


def release_packs(packs_lock, release):
    """the packs lock's two (id, version) of one release, NETCore first"""
    sys.path.insert(0, str(ROOT / "tools"))
    import csdeps
    try:
        lines = csdeps.parse_packs_lock(packs_lock)
    except csdeps.LockError as e:
        raise Refused(2, str(e)) from None
    out = sorted(((i, v) for i, v, *_ in lines if csdeps.release_of(v) == release), key=lambda p: p[0] != csdeps.NETCORE)
    if len(out) != 2:
        raise Refused(2, f"the packs lock has no two packs for {release}")
    return out


def surface(dotnet, sdk, packs, release, out, tool, packs_lock, kinds):
    files = check_stamp(tool)
    if not RELEASE.fullmatch(release):
        raise Refused(2, f"refusing a release outside netcoreapp3.1, net5.0 ... net11.0")
    for k in kinds:
        if not re.fullmatch(r"[A-Z][A-Za-z]*", k):
            raise Refused(2, "refusing a --syntax-kind that is not a name")
    root_real = os.path.realpath(packs)
    inputs = []
    for pid, pver in release_packs(packs_lock, release):
        base = os.path.join(packs, pid.lower(), pver, "pack")
        inputs.append(("framework-list", regular_under(os.path.join(base, "data", "FrameworkList.xml"), [root_real])))
        refdir = os.path.join(base, "ref", release)
        if not os.path.isdir(refdir):
            raise Refused(2, f"refusing a pack with no ref/{release}: {pid} {pver}")
        for n in sorted(os.listdir(refdir)):
            if n.lower().endswith(".dll"):                 # as csdeps._kept keeps them (QA)
                inputs.append(("ref", regular_under(os.path.join(refdir, n), [root_real])))
    run_tool(dotnet, sdk, files, "surface", inputs + [("syntaxkind", k) for k in kinds], (root_real,), out)


def dotnet_ref(packs_lock):
    """C68, C82 (4): the sha256 of the sorted `# dotnet-pack: <id> <version> <sha512>` lines of
    the verified packs lock, as build/surface_csharp.py writes the surface's header"""
    sys.path.insert(0, str(ROOT / "tools"))
    import csdeps
    try:
        lines = csdeps.parse_packs_lock(packs_lock)
    except csdeps.LockError as e:
        raise Refused(2, str(e)) from None
    packs = sorted(f"# dotnet-pack: {i} {v} {sha512}" for i, v, sha512, *_ in lines)
    return hashlib.sha256("\n".join(packs).encode()).hexdigest()


def fresh_run(run):
    """C81 (2): the caller's run directory: a real, empty, 0700 directory this user owns"""
    try:
        st = os.lstat(run)
    except OSError:
        raise Refused(2, "refusing a --run directory that does not exist") from None
    if not stat.S_ISDIR(st.st_mode):
        raise Refused(2, "refusing a --run that is not a directory (a link is refused)")
    if stat.S_IMODE(st.st_mode) != 0o700 or st.st_uid != os.getuid():
        raise Refused(2, "refusing a --run directory that is not mode 0700 and this user's")
    if os.listdir(run):
        raise Refused(2, "refusing a --run directory that is not empty")
    return pathlib.Path(safe_text(os.path.realpath(run)))


def real_dir(path, what):
    if not os.path.isdir(path) or os.path.islink(path):
        raise Refused(2, f"refusing a {what} that is not a directory (a link is refused)")
    return safe_text(os.path.realpath(path))


def oracle_inputs(root, listing, deps, deps_lock):
    """the manifest's corpus lines: [(key, value)] for each file, project and package DLL"""
    sys.path.insert(0, str(ROOT / "tools"))
    import csdeps
    st = os.lstat(listing)
    if not stat.S_ISREG(st.st_mode):
        raise Refused(2, "refusing a --files list that is not a regular file")
    try:
        rels = pathlib.Path(listing).read_bytes().decode("utf-8").split("\n")
    except UnicodeDecodeError:
        raise Refused(2, "refusing a --files list that is not UTF-8") from None
    if rels[-1] != "":
        raise Refused(2, "refusing a --files list with no final newline")
    out = []
    for n, rel in enumerate(rels[:-1], 1):
        if not rel or rel.startswith("/") or any(s in ("", ".", "..") for s in rel.split("/")):
            raise Refused(2, f"refusing --files line {n}: not a root-relative path")
        out.append(("file", regular_under(os.path.join(root, rel), [root])))
    if not out:
        raise Refused(2, "refusing an empty --files list")
    stem = deps_lock[:-len(".lock")] if deps_lock.endswith(".lock") else deps_lock
    projects_file = stem + ".projects"
    try:
        proj = csdeps.parse_projects(projects_file)
    except OSError:
        raise Refused(2, f"refusing a deps lock with no .projects file beside it: {os.path.basename(projects_file)}") from None
    except csdeps.LockError as e:
        raise Refused(2, str(e)) from None
    order = list(proj.sdk)
    for rel in order:
        out.append(("project", regular_under(os.path.join(root, rel), [root])))
    if os.path.lexists(deps_lock):
        try:
            csdeps.verify_deps(deps_lock, deps)
            lock = [d for _, d in csdeps.parse_lock(deps_lock)]
        except (csdeps.LockError, csdeps.FetchError) as e:
            raise Refused(2, f"refusing a deps tree that differs from its lock: {e}") from None
        for d in lock:
            i, v = csdeps.dep_dir(d)
            for path in d.paths:
                if not path.lower().endswith(".dll"):
                    continue
                dll = regular_under(os.path.join(deps, i, v, "pack", path), [deps])
                for p in d.projects:
                    if p in proj.sdk:
                        out.append(("dep", f"{order.index(p)} {dll}"))
    elif os.listdir(deps):
        raise Refused(2, "refusing a deps directory with packages and no lock")
    return out


def oracle(dotnet, sdk, root, listing, deps, surface_tsv, packs, run, out, tool, packs_lock, deps_lock, extra=()):
    files = check_stamp(tool)
    root_real = real_dir(root, "--root")
    deps_real = real_dir(deps, "--deps")
    packs_real = real_dir(packs, "--packs")
    run = fresh_run(run)
    surface_real = regular_under(surface_tsv, [str(ROOT)])
    refuse_ancestors(run, os.getcwd())
    inputs = oracle_inputs(root_real, listing, deps_real, deps_lock)
    reads = [root_real, deps_real, surface_real]
    ref = {}
    for pid, pver in release_packs(packs_lock, ORACLE_TFM):
        refdir = os.path.join(packs_real, pid.lower(), pver, "pack", "ref", ORACLE_TFM)
        if not os.path.isdir(refdir):
            raise Refused(2, f"refusing a pack with no ref/{ORACLE_TFM}: {pid} {pver}")
        key = "netcore" if pid == "Microsoft.NETCore.App.Ref" else "aspnet"
        ref[key] = [regular_under(os.path.join(refdir, n), [packs_real]) for n in sorted(os.listdir(refdir)) if n.lower().endswith(".dll")]
        reads.append(safe_text(os.path.realpath(refdir)))
    root_sdk, version, runtime = sdk
    for sub in ("home", "tmp", "nuget"):
        (run / sub).mkdir(mode=0o700)
    lines = [("mode", "oracle"), ("out", f"{run}/out.tsv"), ("tool", files["CsMap.dll"]),
             ("bcl", f"{root_sdk}/shared/Microsoft.NETCore.App/{runtime}"), ("roslyn", f"{root_sdk}/sdk/{version}/Roslyn/bincore"),
             ("razor", f"{root_sdk}/sdk/{version}/Sdks/Microsoft.NET.Sdk.Razor/source-generators"),
             ("loaded", f"{run}/loaded.tsv"), ("root", root_real), ("dotnet", f"{dotnet_ref(packs_lock)} {version}"),
             ("surface", surface_real), ("shadows", f"{run}/shadows")]
    lines += inputs + [(k, p) for k in ("netcore", "aspnet") for p in ref.get(k, [])] + list(extra)
    manifest = run / "oracle-manifest.tsv"
    manifest.write_text("".join(f"{k}\t{v}\n" for k, v in lines), encoding="utf-8")
    p = jailed(root_sdk, run, [dotnet, "exec", "--runtimeconfig", files["CsMap.runtimeconfig.json"], "--depsfile",
                               files["CsMap.deps.json"], files["CsMap.dll"], str(manifest)],
               reads=(safe_text(os.path.dirname(files["CsMap.dll"])), *reads))
    for line in p.stderr.splitlines():
        if line.startswith("CsMap: "):
            print(line, file=sys.stderr)
    if p.returncode in (2, 3):
        raise Refused(p.returncode, f"our tool refused (exit {p.returncode})")
    if p.returncode != 0:
        raise Refused(1, f"our tool exited {p.returncode}: " + " | ".join(tail(p, 5)))
    check_loaded(run / "loaded.tsv", files["CsMap.dll"], f"{root_sdk}/shared/Microsoft.NETCore.App/{runtime}",
                 [f"{root_sdk}/sdk/{version}/{d}" for d in SDK_DLLS])
    publish(out, (run / "out.tsv").read_bytes())


def check_loaded(listing, ours, bcl, sdk_dlls):
    """C41: every assembly loaded at exit is ours, the BCL's (directly under bcl) or an allowed SDK DLL"""
    try:
        rows = [line.split("\t") for line in pathlib.Path(listing).read_text(encoding="utf-8").splitlines()]
    except OSError:
        raise Refused(2, "our tool wrote no loaded-assembly list") from None
    bad = [r[1] for r in rows if len(r) != 3 or not (r[2] == ours or r[2] in sdk_dlls
           or (os.path.dirname(r[2]) == bcl and r[2].endswith(".dll")))]
    if not rows or bad:
        raise Refused(2, f"refusing a run that loaded {len(bad)} assembly(ies) outside the load set (C41): {', '.join(bad[:5])}")


def run_tool(dotnet, sdk, files, mode, inputs, reads, out):
    """our tool in a fresh run directory, inside the profile, on a manifest naming `mode`, its
    out file, its load set and `inputs` ([(key, absolute path)]); its content reads the tool
    directory and `reads`; its TSV is renamed to `out`"""
    root, version, runtime = sdk
    run = new_run()
    try:
        refuse_ancestors(run, os.getcwd())
        lines = [("mode", mode), ("out", f"{run}/out.tsv"), ("tool", files["CsMap.dll"]),
                 ("bcl", f"{root}/shared/Microsoft.NETCore.App/{runtime}"),
                 ("roslyn", f"{root}/sdk/{version}/Roslyn/bincore"),
                 ("razor", f"{root}/sdk/{version}/Sdks/Microsoft.NET.Sdk.Razor/source-generators")]
        manifest = run / "manifest.tsv"
        manifest.write_text("".join(f"{k}\t{v}\n" for k, v in lines + list(inputs)), encoding="utf-8")
        tool_dir = os.path.dirname(files["CsMap.dll"])
        p = jailed(root, run, [dotnet, "exec", "--runtimeconfig", files["CsMap.runtimeconfig.json"], "--depsfile",
                               files["CsMap.deps.json"], files["CsMap.dll"], str(manifest)],
                   reads=(safe_text(tool_dir), *reads))
        for line in p.stderr.splitlines():
            if line.startswith("CsMap: "):
                print(line, file=sys.stderr)
        if p.returncode in (2, 3):
            raise Refused(p.returncode, f"our tool refused (exit {p.returncode})")
        if p.returncode != 0:
            raise Refused(1, f"our tool exited {p.returncode}: " + " | ".join(tail(p, 5)))
        publish(out, (run / "out.tsv").read_bytes())
    finally:
        shutil.rmtree(run, ignore_errors=True)


# C84 (2): a root-relative project path
PROJECT_PATH = re.compile(r"[A-Za-z0-9_.][A-Za-z0-9_./-]*\.csproj")


def project_path(rel):
    """whether rel is a root-relative project path in C84's grammar, with no empty, . or .. segment"""
    return bool(PROJECT_PATH.fullmatch(rel)) and not any(s in ("", ".", "..") for s in rel.split("/"))


def projects(dotnet, sdk, root, listing, out, tool):
    files = check_stamp(tool)
    if not os.path.isdir(root) or os.path.islink(root):
        raise Refused(2, "refusing a --root that is not a directory (a link is refused)")
    root_real = safe_text(os.path.realpath(root))
    if not stat.S_ISREG(os.lstat(listing).st_mode):
        raise Refused(2, "refusing a --projects list that is not a regular file")
    try:
        rels = pathlib.Path(listing).read_bytes().decode("ascii").split("\n")
    except UnicodeDecodeError:
        raise Refused(2, "refusing a --projects list holding a byte outside ASCII") from None
    if rels[-1] != "":
        raise Refused(2, "refusing a --projects list with no final newline")
    inputs = []
    for n, rel in enumerate(rels[:-1], 1):
        if not project_path(rel):
            raise Refused(2, f"refusing --projects line {n}: not a project path in C84's grammar")
        inputs.append(("project", regular_under(os.path.join(root_real, rel), [root_real])))
    if not inputs:
        raise Refused(2, "refusing an empty --projects list")
    run_tool(dotnet, sdk, files, "projects", [("root", root_real)] + inputs, (root_real,), out)


# C38: a generated project's items, as make-lock.py writes them
DEP_ID = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,99}")
DEP_VERSION = re.compile(r"[0-9]+(?:\.[0-9]+){0,3}(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?")


def read_gen(path):
    """C38: a generated project, `<Project Sdk="Microsoft.NET.Sdk">` holding one PropertyGroup with
    one `TargetFramework` net10.0 and at most one ItemGroup of `PackageReference` elements with
    exactly an Include and a Version in C38's grammar, nothing else (no DTD, comment, processing
    instruction, other attribute or text) -> [(id, version)]; Refused(2) otherwise"""
    from xml.parsers import expat
    data = pathlib.Path(path).read_bytes()
    if len(data) > MAX_GEN:
        raise Refused(2, "refusing a generated project over 64 KiB")
    stack, items, seen = [], [], []

    def bad(*_):
        raise Refused(2, "refusing a generated project outside C38's shape")

    def start(name, attrs):
        parent = stack[-1] if stack else None
        ok = {None: name == "Project" and attrs == {"Sdk": "Microsoft.NET.Sdk"},
              "Project": name in ("PropertyGroup", "ItemGroup") and not attrs and name not in seen,
              "PropertyGroup": name == "TargetFramework" and not attrs and name not in seen,
              "ItemGroup": (name == "PackageReference" and set(attrs) == {"Include", "Version"}
                            and bool(DEP_ID.fullmatch(attrs["Include"])) and bool(DEP_VERSION.fullmatch(attrs["Version"])))}
        if parent not in ok or not ok[parent]:
            bad()
        seen.append(name)
        if name == "PackageReference":
            items.append((attrs["Include"], attrs["Version"]))
        stack.append(name)
        text.append("")

    text = []

    def end(name):
        t = text.pop()
        stack.pop()
        if (name == "TargetFramework") != (t == "net10.0") or (name != "TargetFramework" and t.strip()):
            bad()

    def chars(data):
        if not text:
            bad()
        text[-1] += data

    p = expat.ParserCreate()
    p.StartElementHandler, p.EndElementHandler, p.CharacterDataHandler = start, end, chars
    p.StartDoctypeDeclHandler = p.EntityDeclHandler = p.CommentHandler = p.ProcessingInstructionHandler = bad
    p.StartNamespaceDeclHandler = bad
    try:
        p.Parse(data, True)
    except expat.ExpatError:
        raise Refused(2, "refusing a generated project that is not XML") from None
    if "TargetFramework" not in seen or len({i.lower() for i, _ in items}) != len(items):
        bad()
    return items


def write_gen(path, items):
    """the generated project as the launcher writes it, from read_gen's items only"""
    refs = "".join(f'    <PackageReference Include="{i}" Version="{v}" />\n' for i, v in items)
    text = ('<Project Sdk="Microsoft.NET.Sdk">\n  <PropertyGroup>\n    <TargetFramework>net10.0</TargetFramework>\n'
            '  </PropertyGroup>\n' + (f"  <ItemGroup>\n{refs}  </ItemGroup>\n" if items else "") + "</Project>\n")
    with open(path, "x", encoding="ascii") as f:
        f.write(text)


def stored_nupkgs(folder):
    """the run's package folder (NUGET_PACKAGES) -> TSV text, one `<id lower>/<version lower>\t<sha512
    base64>` line per stored `<id>.<version>.nupkg`, the file as the restore downloaded it. A signed
    package's sha512 in project.assets.json is NuGet's content hash, not this (measured on
    Humanizer.Core 2.14.1), and fetch compares the downloaded file (C39)"""
    lines = []
    for pid in sorted(os.listdir(folder)):
        top = os.path.join(folder, pid)
        if not stat.S_ISDIR(os.lstat(top).st_mode) or not DEP_ID.fullmatch(pid):
            continue
        for v in sorted(os.listdir(top)):
            f = os.path.join(top, v, f"{pid}.{v}.nupkg")
            if not DEP_VERSION.fullmatch(v) or not os.path.lexists(f):
                continue
            if not stat.S_ISREG(os.lstat(f).st_mode):
                raise Refused(1, f"refusing a stored package that is not a regular file: {pid} {v}")
            h = hashlib.sha512()
            with open(f, "rb") as fh:
                while chunk := fh.read(1 << 20):
                    h.update(chunk)
            lines.append(f"{pid}/{v}\t{base64.b64encode(h.digest()).decode()}\n")
    return "".join(lines)


def restore(dotnet, sdk, project, index, out, hashes):
    """C38, C66, C79: one generated project restored in its own fresh run directory -> None; its
    project.assets.json renamed to `out`, and stored_nupkgs's TSV to `hashes`"""
    gen = regular_under(project, [os.path.realpath(WORK)])
    if os.path.lexists(os.path.join(os.path.dirname(gen), "obj")):
        raise Refused(2, "refusing a generated project beside an obj/ (C79 (2))")
    items = read_gen(gen)
    root, version, _ = sdk
    run = new_run()
    try:
        proj_dir = run / f"p{index}"
        proj_dir.mkdir(mode=0o700)
        if os.path.lexists(proj_dir / "obj"):
            raise Refused(2, "refusing a run directory holding obj/ (C79 (2))")
        proj = proj_dir / "gen.csproj"
        write_gen(proj, items)
        config = run / "nuget-restore.config"
        shutil.copyfile(RESTORE_CONFIG, config)
        refuse_ancestors(run, os.getcwd(), proj_dir)
        paths = (f"-p:BaseIntermediateOutputPath={proj_dir}/obj/", f"-p:BaseOutputPath={proj_dir}/bin/",
                 f"-p:RestoreConfigFile={config}")
        p = jailed(root, run, [dotnet, "msbuild", str(proj), f"-pp:{run}/pp.xml", *MSBUILD, *paths])
        if p.returncode != 0:
            raise Refused(1, "dotnet msbuild -pp failed: " + " | ".join(tail(p, 5)))
        sdk_dirs = (f"{root}/sdk/{version}/", f"{root}/sdk-manifests/", f"{run}/")
        found = imports((run / "pp.xml").read_text(encoding="utf-8", errors="replace"))
        outside = sorted({i for i in found if not i.startswith(sdk_dirs)})
        if not found or outside:
            raise Refused(2, f"refusing a restore importing {len(outside)} file(s) outside the SDK and the run "
                             f"directory (C79 (5)): {', '.join(outside[:5])}")
        print(f"launch.py: restore: -pp lists {len(set(found))} imports, all SDK or run-directory files", file=sys.stderr)
        # outside the profile, which denies the network (03 launch.py Effects; C79), with C38's flags
        cmd = environment(root, run) + [dotnet, "restore", str(proj), "--configfile", str(config),
                                        "--disable-build-servers", *MSBUILD, *paths]
        p = subprocess.run(cmd, cwd=run, stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace")
        if p.returncode != 0:
            raise Refused(1, "dotnet restore failed: " + " | ".join(tail(p, 8)))
        assets = proj_dir / "obj" / "project.assets.json"
        st = os.lstat(assets)
        if not stat.S_ISREG(st.st_mode) or st.st_size > MAX_ASSETS:
            raise Refused(1, "refusing a project.assets.json that is not a regular file of at most 64 MiB")
        publish(hashes, stored_nupkgs(run / "nuget").encode("ascii"))
        publish(out, assets.read_bytes())
        print(f"launch.py: restore: p{index} restored in {run}", file=sys.stderr)
    finally:
        shutil.rmtree(run, ignore_errors=True)


SIGNER = {"author": '<author name="author"><certificate fingerprint="{fp}" hashAlgorithm="SHA256" '
                    'allowUntrustedRoot="false" /></author>',
          "repository": '<repository name="nuget.org" serviceIndex="https://api.nuget.org/v3/index.json">'
                        '<certificate fingerprint="{fp}" hashAlgorithm="SHA256" allowUntrustedRoot="false" />'
                        '</repository>'}


def verify_pack(dotnet, sdk, nupkg, role, fingerprint):
    if not FINGERPRINT.fullmatch(fingerprint):
        raise Refused(2, "refusing a fingerprint that is not 64 upper-case hex digits")
    st = os.lstat(nupkg)
    if not stat.S_ISREG(st.st_mode):
        raise Refused(2, "refusing a .nupkg that is not a regular file")
    root, _, _ = sdk
    run = new_run()
    try:
        refuse_ancestors(run, os.getcwd())
        pack = run / "pack.nupkg"
        shutil.copyfile(nupkg, pack)
        config = run / "trust.config"
        config.write_text('<?xml version="1.0" encoding="utf-8"?>\n<configuration><packageSources><clear />'
                          '</packageSources><config><add key="signatureValidationMode" value="require" /></config>'
                          f'<trustedSigners>{SIGNER[role].format(fp=fingerprint)}</trustedSigners></configuration>\n',
                          encoding="utf-8")
        p = jailed(root, run, [dotnet, "nuget", "verify", "--all", str(pack), "--configfile", str(config)],
                   mach=True, extra={"NUGET_CERT_REVOCATION_MODE": "offline"})
        if p.returncode != 0:
            raise Refused(1, f"dotnet nuget verify exited {p.returncode} ({role})")
    finally:
        shutil.rmtree(run, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("check", "build", "surface", "oracle", "projects", "restore", "verify-pack"):
        c = sub.add_parser(name)
        c.add_argument("--dotnet", required=True)
        c.add_argument("--lock", default=str(SDK_LOCK))
        if name in ("build", "surface", "oracle", "projects"):
            c.add_argument("--tool", default=str(TOOL))
    b = sub.choices["build"]
    b.add_argument("--src", default=str(HERE / "CsMap"))
    s = sub.choices["surface"]
    s.add_argument("--packs", required=True)
    s.add_argument("--release", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--packs-lock", default=str(PACKS_LOCK))
    s.add_argument("--syntax-kind", action="append", default=[])
    o = sub.choices["oracle"]
    for k in ("root", "files", "deps", "surface", "packs", "run", "out"):
        o.add_argument(f"--{k}", required=True)
    o.add_argument("--packs-lock", default=str(PACKS_LOCK))
    o.add_argument("--deps-lock")
    j = sub.choices["projects"]
    j.add_argument("--root", required=True)
    j.add_argument("--projects", required=True)
    j.add_argument("--out", required=True)
    r = sub.choices["restore"]
    r.add_argument("--project", required=True)
    r.add_argument("--index", required=True, type=int)
    r.add_argument("--out", required=True)
    r.add_argument("--hashes", required=True)
    v = sub.choices["verify-pack"]
    v.add_argument("--nupkg", required=True)
    v.add_argument("--role", required=True, choices=("author", "repository"))
    v.add_argument("--fingerprint", required=True)
    a = ap.parse_args(argv)
    try:
        absolute(a.dotnet, a.lock, getattr(a, "tool", None), getattr(a, "src", None), getattr(a, "packs", None),
                 getattr(a, "out", None), getattr(a, "packs_lock", None), getattr(a, "nupkg", None),
                 getattr(a, "root", None), getattr(a, "projects", None), getattr(a, "project", None), getattr(a, "hashes", None),
                 getattr(a, "files", None), getattr(a, "deps", None), getattr(a, "surface", None), getattr(a, "run", None),
                 getattr(a, "deps_lock", None))
        refuse_environment(os.path.dirname(a.dotnet))
        sdk = check_sdk(a.dotnet, a.lock)
        if a.cmd == "check":
            check(a.dotnet, sdk)
        elif a.cmd == "build":
            build(a.dotnet, sdk, a.src, a.tool)
        elif a.cmd == "surface":
            surface(a.dotnet, sdk, a.packs, a.release, a.out, a.tool, a.packs_lock, a.syntax_kind)
        elif a.cmd == "oracle":
            deps_lock = a.deps_lock or str(HERE / "deps" / (os.path.basename(a.deps.rstrip("/")) + ".lock"))
            oracle(a.dotnet, sdk, a.root, a.files, a.deps, a.surface, a.packs, a.run, a.out, a.tool, a.packs_lock, deps_lock)
        elif a.cmd == "projects":
            projects(a.dotnet, sdk, a.root, a.projects, a.out, a.tool)
        elif a.cmd == "restore":
            if a.index < 1:
                raise Refused(2, "refusing an --index below 1")
            restore(a.dotnet, sdk, a.project, a.index, a.out, a.hashes)
        else:
            verify_pack(a.dotnet, sdk, a.nupkg, a.role, a.fingerprint)
    except Refused as e:
        print(f"launch.py: {a.cmd}: {e}", file=sys.stderr)
        return e.code
    except OSError as e:
        print(f"launch.py: {a.cmd}: {type(e).__name__}: {e.strerror}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
