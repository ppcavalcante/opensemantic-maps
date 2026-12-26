#!/usr/bin/env python3
"""
The one launcher of every PHP run (php-map 03 `tools/oracle/php/launch.py`; C17, C32,
C66, C68, C73, C77). Run it with `python3 -I`.

    launch.py check --php P --phar F [--lock L]
    launch.py stubs --php P --phar F --out TSV [--lock L] [--seconds N]
    launch.py oracle --php P --phar F --root R --files LIST [--scan-dirs LIST] --surface S
                     --out TSV [--probe FILE] [--lock L] [--seconds N]

check compares, against phar.lock (--lock, beside this file by default; tests pass
another): the php binary's sha256, the sha256 of the phar and of `<phar>.asc`, then
(running php under `env -i … -n`) its version and its `php -n -m` list. No run
verifies a signature: that was done once, at pin time (C70, C77). Before any of that,
and before php ever starts, it refuses PHPRC, a non-empty PHP_INI_SCAN_DIR or an
XDEBUG_* variable in the environment, a relative path, and a `vendor/`,
`autoload.php`, `composer.json` or `turbo-ext/` in the phar's directory or its two
parents (C31, C32, C66).

stubs then runs the stub reader `stubs.php` in a per-run directory under
scan-results/php-map/run/ (C56): the reader is copied into `<run>/ext/` and php runs
with cwd `<run>/cwd`, `env -i` with only PATH, HOME, LANG and TMPDIR, and C66's `-d`
line as amended by C73, `open_basedir` = {phar, run} (C68, C73). Its TSV is copied to
`<out>.tmp` and renamed to `--out` on exit 0 (C37). Only stubs.php's own `stubs.php: `
lines reach stderr, never php's (C75). The run directory is removed on every exit.

oracle runs PHPStan with the oracle's extension on the files --files lists (root-relative,
as `corpus.py files` prints), jailed as stubs is, with open_basedir = {root, scan
directories, phar, run} and `sendmail_path=/usr/bin/false` (C125 (1)). Before php starts it
refuses a listed path or scan directory that leaves its root or holds a symbolic link, a
path the neon emitter cannot write (C31, C33, C57), exits 4 on a table whose `# sha256`
header differs or a surface bound to another phar or stubs commit (C79, C93), and only then
checks php and the phar. The run directory gets copies of bootstrap.php, src/, the five
tables, the surface and run.json under `<run>/ext/`, and the per-run neon from
phpstan.neon.tmpl; the extension reads only those and writes `<run>/out.tsv` (C94).
PHPStan's JSON is read by structure only for the TSV (C75): a parse-error file and each rule
or non-file error become `#count` lines, a `files` key not listed is exit 2, anything but one
JSON document exit 1. With --bindings, each message's text is also copied, verbatim, into the
sidecar's `compilerDiagnostics` (BINDINGS.md), never into the TSV or stderr. Each extension line is checked by kind, path and surface id, then the
`#phpstan` binding line and the sorted lines go to `<out>.tmp`, renamed to --out; with
--bindings the sidecar's `.tmp` is written too before either is renamed, so a refusal publishes
neither. --probe
(tests only) is copied to `<run>/ext/probe.php`, and its `<run>/probe.out` to `<out>.probe`.
A run directory a killed run left (its `owner` pid gone) is removed at the next start.

Exit: 0 checked (and, for stubs and oracle, the TSV written); 1 php failed or ran over
--seconds, its output could not be read, or a file could not be read or written (no
`.tmp` is left); 2 a refusal before php starts, the extension's
or stubs.php's own refusal, or extension output that breaks the TSV contract; 4 a pin or
input digest that differs (C79).
"""
import argparse, hashlib, json, os, pathlib, re, secrets, shutil, stat, subprocess, sys, tempfile, unicodedata

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RUNS = ROOT / "scan-results" / "php-map" / "run"
LIMIT = ROOT / "tools" / "limit.py"
NEAR_PHAR = ("vendor", "autoload.php", "composer.json", "turbo-ext")
# C66 as amended by C73: every php run's -d line; open_basedir is added per run
JAIL = ("allow_url_fopen=0", "allow_url_include=0", "phar.readonly=1", "memory_limit=4G",
        "auto_prepend_file=", "auto_append_file=", "display_errors=stderr", "ffi.enable=0", "enable_dl=0",
        "disable_functions=proc_open,popen,exec,shell_exec,system,passthru,pcntl_exec,pcntl_fork,"
        "dl,mail,mb_send_mail,putenv")


class Refused(Exception):
    """a refusal: exit `code`, message on stderr (identifiers and counts only)"""

    def __init__(self, code, msg):
        super().__init__(msg)
        self.code = code


def read_lock(path):
    """phar.lock -> {key: value}: `<key> <value>` lines, `#` comments"""
    out = {}
    for line in pathlib.Path(path).read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        key, _, value = line.partition(" ")
        out[key] = value
    return out


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def refuse_environment(paths, phar):
    """exit 2 before php starts (C32, C66)"""
    bad = [k for k in os.environ if k == "PHPRC" or k.startswith("XDEBUG_")]
    if os.environ.get("PHP_INI_SCAN_DIR"):
        bad.append("PHP_INI_SCAN_DIR")
    if bad:
        raise Refused(2, f"refusing to run php: {', '.join(sorted(bad))} set")
    for p in paths:
        if not os.path.isabs(p):
            raise Refused(2, f"refusing a relative path ({len(p)} characters); pass absolute paths")
    d = pathlib.Path(os.path.realpath(phar)).parent      # stubs() runs php on the real path
    for parent in (d, d.parent, d.parent.parent):
        near = [n for n in NEAR_PHAR if os.path.lexists(parent / n)]
        if near:
            raise Refused(2, f"refusing to run php: {', '.join(near)} beside the phar or in its two parents")


def env_php(php, *args):
    """php under `env -i` with only PATH -> stdout (C66)"""
    p = subprocess.run(["/usr/bin/env", "-i", f"PATH={pathlib.Path(php).parent}", "LANG=C", php, "-n", *args],
                       capture_output=True, text=True, timeout=60, cwd="/")
    if p.returncode != 0:
        raise Refused(4, f"php -n {args[0]} exited {p.returncode}")
    return p.stdout


def check(php, phar, lock):
    """compare php and the phar with phar.lock; Refused(4) on the first difference. Every
    sha256 is compared before php first runs (`-r`, then `-m`)"""
    pins = read_lock(lock)
    if sha256(php) != pins["php-sha256"]:
        raise Refused(4, f"php sha256 {sha256(php)} is not phar.lock's")
    for name, path, key in (("phpstan.phar", phar, "phar-sha256"), ("phpstan.phar.asc", phar + ".asc", "asc-sha256")):
        got = sha256(path)
        if got != pins[key]:
            raise Refused(4, f"{name} sha256 {got} is not phar.lock's")
    version = env_php(php, "-r", "echo PHP_VERSION;")
    if version != pins["php-version"]:
        raise Refused(4, f"php version {version!r} is not phar.lock's {pins['php-version']}")
    modules = ",".join(line for line in env_php(php, "-m").splitlines() if line)
    if modules != pins["php-modules"]:
        raise Refused(4, "php -n -m module list differs from phar.lock's")
    return pins


def refuse_colons(*paths):
    """open_basedir joins its paths with `:` (C73): Refused(2) when one of `paths`, or the run
    directories' root, holds one"""
    if any(":" in os.path.realpath(x) for x in (*paths, RUNS)):
        raise Refused(2, "refusing a root, scan directory, phar or run path holding a colon (open_basedir)")


def bounded(cmd, **kw):
    """run `cmd` (the inner limit.py --parent-watch) in its own session with its output captured.
    Its own session, so an outer limit.py's kill of our group leaves it to end php
    (--parent-watch); and so the terminal's Ctrl-C reaches us alone: on any exception here
    (KeyboardInterrupt included) it gets SIGTERM, on which it kills php's group, and is waited for
    (slice 3 fix round 2)"""
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True, **kw) as proc:
        try:
            out, err = proc.communicate()
        except BaseException:
            proc.terminate()
            try:
                proc.communicate(timeout=30)
            except BaseException:
                proc.kill()
            raise
    return subprocess.CompletedProcess(cmd, proc.returncode, out, err)


def stubs(php, phar, out, seconds):
    """run stubs.php jailed in a fresh run directory; --out renamed into place on exit 0"""
    refuse_colons(phar)
    run = new_run()
    try:
        shutil.copy(HERE / "stubs.php", run / "ext" / "stubs.php")
        (run / "ext" / "src").mkdir()
        shutil.copy(HERE / "src" / "Tsv.php", run / "ext" / "src" / "Tsv.php")
        phar = os.path.realpath(phar)
        jail = [a for d in JAIL + (f"open_basedir={phar}:{run}", f"include_path={run}") for a in ("-d", d)]
        cmd = [sys.executable, "-I", str(LIMIT), "--parent-watch", "--seconds", str(seconds), "--",
               "/usr/bin/env", "-i", f"PATH={pathlib.Path(php).parent}", f"HOME={run / 'home'}", "LANG=C",
               f"TMPDIR={run / 'tmp'}", php, "-n", *jail, str(run / "ext" / "stubs.php"), phar, str(run / "out.tsv")]
        p = bounded(cmd, cwd=run / "cwd", text=True, errors="replace")
        for line in p.stderr.splitlines():
            if line.startswith("stubs.php: "):
                print(line, file=sys.stderr)
        if p.returncode == 2:
            raise Refused(2, "stubs.php refused (exit 2)")
        if p.returncode != 0:
            raise Refused(1, f"php exited {p.returncode}" + (" (over --seconds)" if p.returncode == 124 else ""))
        publish((out, (run / "out.tsv").read_bytes()))
    finally:
        shutil.rmtree(run, ignore_errors=True)


# C31, C47 (1): what NEON would read in a path (`%param%`, `@service`, quotes, escapes)
NEON_UNSAFE = set("%@'\"\\")


def emit(path):
    """one path for the per-run neon, single-quoted; Refused(2) on a path NEON would read as
    other than text, or that php would read as an option (C31)"""
    if (not os.path.isabs(path) or any(c in NEON_UNSAFE or not c.isprintable() for c in path)
            or any(part.startswith("-") for part in path.split("/"))):
        raise Refused(2, "refusing a path the neon emitter cannot write (a percent sign, an at sign, a quote, "
                         "a backslash, a control character or a leading dash)")
    return "'" + path + "'"


def read_files(listing, root):
    """--files (root-relative paths, one per line, as `corpus.py files` prints) -> sorted
    [rel]; Refused(2) on a listing that is not UTF-8, a path that is not normal (`./`, `//`, a
    trailing `/`), leaves the root or is not a regular file under it, and on two paths that differ
    only by case (slice 3 fix round 2) or Unicode normalisation (fix round 3): one file twice on
    APFS. On a case-sensitive file system this refuses a corpus holding `A.php` and `a.php`"""
    try:
        text = pathlib.Path(listing).read_text(encoding="utf-8", errors="strict")
    except UnicodeDecodeError:
        raise Refused(2, "refusing a --files listing that is not UTF-8") from None
    rels = [line for line in text.split("\n") if line]
    for rel in rels:
        emit(os.path.join(root, rel))
        if os.path.normpath(rel) != rel:
            raise Refused(2, f"refusing a --files entry that is not a normal path ({len(rels)} listed)")
        full = os.path.join(root, rel)
        if (os.path.isabs(rel) or ".." in rel.split("/") or os.path.realpath(full) != os.path.normpath(full)
                or not os.path.isfile(full)):
            raise Refused(2, f"refusing a --files entry that is not a regular file under --root ({len(rels)} listed)")
    if not rels or len(set(rels)) != len(rels):
        raise Refused(2, f"--files lists {len(rels)} paths, {len(set(rels))} distinct: none, or one twice")
    if len({unicodedata.normalize("NFC", rel).casefold() for rel in rels}) != len(rels):
        raise Refused(2, f"refusing --files entries that differ only by case or Unicode normalisation ({len(rels)} listed)")
    return sorted(rels)


def publish(*outputs):
    """publish each (out, data): write every `data` to its `<out>.tmp`, then rename each to
    `out` (C37). A link at a `.tmp` is not followed (O_NOFOLLOW, release C54). On any failure
    every `.tmp` is removed, every output this call already renamed is unlinked, and the
    OSError raised (exit 1): a refusal publishes none of them (slice-2 review item 4)"""
    tmps = [pathlib.Path(out + ".tmp") for out, _ in outputs]
    done = []
    try:
        for tmp, (_, data) in zip(tmps, outputs):
            with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o666), "wb") as f:
                f.write(data)
        for tmp, (out, _) in zip(tmps, outputs):
            os.replace(tmp, out)
            done.append(out)
    except OSError:
        for tmp in tmps:
            tmp.unlink(missing_ok=True)
        for out in done:
            pathlib.Path(out).unlink(missing_ok=True)
        raise


def run_lines(path):
    """the lines of a JSON-lines file the extension wrote in the run directory, [] when it is
    absent; a link there is not followed (O_NOFOLLOW: OSError, exit 1; release C54)"""
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    except FileNotFoundError:
        return []
    with os.fdopen(fd, encoding="utf-8") as f:
        return f.read().splitlines()


def alive(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def new_run():
    """a fresh per-run directory under RUNS, by realpath (C56, C78 (3)), with its four 0700
    subdirectories and an `owner` file naming this launcher. A directory a killed run left (its
    owner gone, or no owner) is removed first; a live run's is kept"""
    RUNS.mkdir(parents=True, exist_ok=True)
    runs = pathlib.Path(os.path.realpath(RUNS))
    for old in runs.iterdir():
        try:
            owner = int((old / "owner").read_text().strip())
        except (OSError, ValueError):
            owner = None
        if old.is_dir() and not old.is_symlink() and (owner is None or not alive(owner)):
            shutil.rmtree(old, ignore_errors=True)
    run = pathlib.Path(os.path.realpath(tempfile.mkdtemp(dir=runs)))   # mode 0700
    (run / "owner").write_text(f"{os.getpid()}\n")
    for sub in ("ext", "home", "tmp", "cwd"):
        (run / sub).mkdir(mode=0o700)
    return run


def read_scan_dirs(listing, root):
    """--scan-dirs (absolute directories, one per line) -> [path], each its own realpath;
    Refused(2) on a relative path, a directory that is or holds a symbolic link (an os.lstat
    walk, C33, C78 (2)), a path that is not its own realpath (`.`, `..`, `//`: `<root>/../deps`
    passed the root's prefix test, slice 3 fix round 2), a path the emitter cannot write, or one
    not under the corpus root or `<repo>/.php-deps/<corpus>`, the corpus being the root's name
    (C73 (1)). The link and its target are never named"""
    places = (root, os.path.realpath(ROOT / ".php-deps" / os.path.basename(root)))
    out = []
    for line in pathlib.Path(listing).read_text(encoding="utf-8").split("\n"):
        if not line:
            continue
        emit(line)
        if os.path.islink(line) or not os.path.isdir(line):
            raise Refused(2, "refusing a --scan-dirs entry that is not a directory reached with no symbolic link")
        real = os.path.realpath(line)
        if real != line:
            raise Refused(2, "refusing a --scan-dirs entry that is not its real path (a link, `.`, `..` or `//` on the way)")
        for top, dirs, files in os.walk(real):
            for name in dirs + files:
                if stat.S_ISLNK(os.lstat(os.path.join(top, name)).st_mode):
                    raise Refused(2, "refusing a scan directory that holds a symbolic link")
        if not any(real == p or real.startswith(p + "/") for p in places):
            raise Refused(2, "refusing a scan directory not under the corpus root or its .php-deps directory")
        out.append(real)
    return out


def neon(run, files, scan_dirs):
    """the per-run neon from the committed template (C47 (1)), every path through emit()"""
    text = (HERE / "phpstan.neon.tmpl").read_text()
    scan = ("\tscanDirectories:\n" + "".join(f"\t\t- {emit(d)}\n" for d in scan_dirs)) if scan_dirs else ""
    text = (text.replace("@TMPDIR@", emit(str(run / "tmp" / "phpstan")))
            .replace("@PATHS@\n", "".join(f"\t\t- {emit(f)}\n" for f in files))
            .replace("@SCAN_DIRECTORIES@\n", scan))
    (run / "phpstan.neon").write_text(text)


TABLES = ("modules.tsv", "constructs.tsv", "streams.tsv", "removals.tsv", "paths.tsv")
# C53: the categories a `#count` line may carry, in recall's order
COUNTED_PHP = ("not-in-surface", "refused-path", "error-file", "internal-error", "rule-error", "shadowed",
               "runtime-reflection", "fact-name-skipped", "overrides-builtin", "stream-wider",
               "not-kept-extension", "removed-at-phpversion", "dynamic-callee")
PARSE_ERROR = "phpstan.parse"          # the identifier of a file PHPStan could not parse (slice 3, measured)
FORMS = ("call", "ref", "write")
FACTS = ("receiver", "class")
DIGITS = re.compile(r"[0-9]+")


def check_inputs(lock, surface):
    """Refused(4) before php starts (C79, C93): a table whose first line, `# sha256 <hex>`, is not
    the sha256 of the rest of it, or a surface whose `# phpstan-stubs:` binding is not phar.lock's
    phar sha256 and stubs commit"""
    for t in TABLES:
        head, _, rest = (HERE / t).read_bytes().partition(b"\n")
        if head != b"# sha256 " + hashlib.sha256(rest).hexdigest().encode():
            raise Refused(4, f"{t}: its contents differ from its # sha256 header")
    pins = read_lock(lock)
    want = f"# phpstan-stubs: {pins['phar-sha256']} {pins['stubs-commit']}"
    with open(surface, encoding="utf-8") as f:
        binding = [line.rstrip("\n") for line in f if line.startswith("# phpstan-stubs:")]
    if binding != [want]:
        raise Refused(4, "surface: its # phpstan-stubs: binding is not phar.lock's phar sha256 and stubs commit")


def surface_ids(path):
    """the surface's ids (C25: a site of no surface id is refused)"""
    return {line.split("\t", 1)[0] for line in pathlib.Path(path).read_text().splitlines()
            if line and not line.startswith("#")}


def phpstan_json(stdout, listed):
    """PHPStan's JSON, read by structure only (C75): -> (files with a parse error, `#count`
    rows for rule and internal errors). Refused(1) when stdout is not exactly one JSON document
    of PHPStan's shape; Refused(2) on a `files` key that is not a listed file. No message text
    is read here; with --bindings, oracle() copies it into the sidecar's `compilerDiagnostics`
    (BINDINGS.md), never into the TSV"""
    try:
        doc = json.loads(stdout.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise Refused(1, "PHPStan's stdout is not exactly one JSON document; no TSV")
    if not (isinstance(doc, dict) and isinstance(doc.get("totals"), dict) and isinstance(doc.get("files"), dict)
            and isinstance(doc.get("errors"), list)):
        raise Refused(1, "PHPStan's JSON lacks totals, files or errors; no TSV")
    parse, rows = set(), []
    for key, entry in doc["files"].items():
        if key not in listed:
            raise Refused(2, f"PHPStan's JSON names a file that is not listed ({len(doc['files'])} file keys)")
        messages = entry.get("messages") if isinstance(entry, dict) else None
        if not isinstance(messages, list):
            raise Refused(1, "PHPStan's JSON has a files entry with no messages list; no TSV")
        for m in messages:
            ident = m.get("identifier") if isinstance(m, dict) else None
            line = m.get("line") if isinstance(m, dict) else None
            line = str(line) if type(line) is int and line >= 0 else "0"
            if ident == PARSE_ERROR:
                parse.add(listed[key])
            else:
                rows.append(["#count", "rule-error", listed[key], line])
    # an exception in the analysis of a file (a rule's included) arrives here, as text naming the
    # file, and the file keeps its `#file` (slice 3, measured): counted, never read
    rows += [["#count", "internal-error", "-", "0"] for _ in doc["errors"]]
    return parse, rows


def extension_rows(path, rels, ids):
    """the extension's TSV, each line checked by its kind; Refused(2) on a malformed line, a path
    that is not a listed file under --root (C33), or a site of no surface id"""
    rows = []
    try:
        text = pathlib.Path(path).read_bytes().decode("utf-8", "strict")
    except UnicodeDecodeError:
        raise Refused(2, "the extension wrote a line that is not UTF-8")
    for line in text.split("\n"):
        if not line:
            continue
        f = line.split("\t")
        kind = f[0]
        ok = (len(f) == 4 and kind == "#file" and f[1] == "-" and f[3] == "1"
              or len(f) == 4 and kind == "#count" and f[1] in COUNTED_PHP and DIGITS.fullmatch(f[3])
              or len(f) == 5 and kind == "#literal" and f[1] in ids and DIGITS.fullmatch(f[3]) and f[4] == "0"
              or len(f) == 5 and kind == "#fact" and f[1] in FACTS and f[4] in ids
              or len(f) == 4 and not kind.startswith("#") and f[1] in FORMS and DIGITS.fullmatch(f[3]))
        if not ok:
            raise Refused(2, f"the extension wrote a malformed line ({len(f)} fields)")
        if not kind.startswith("#") and kind not in ids:
            raise Refused(2, "the extension wrote a site of no surface id")
        if f[2] not in rels and not (kind == "#count" and f[2] == "-"):
            raise Refused(2, "a TSV path outside --root, or not a listed file")
        rows.append(f)
    return rows


def assemble(header, rows):
    """the header, then every line sorted and deduplicated by its full key: sites, `#file`,
    `#literal` and `#count` rows (a trait body's come from each using class's analysis, and one
    use whose receiver is a union of classes gives one count per class), one `#fact` per (kind,
    file, name) with its ids joined. PHPStan's own `#count` rows (rule-error, internal-error) are
    kept with their multiplicity"""
    facts, plain, counts = {}, set(), []
    for f in rows:
        if f[0] == "#fact":
            facts.setdefault(tuple(f[:4]), set()).add(f[4])
        elif f[0] == "#count" and f[1] in ("rule-error", "internal-error"):
            counts.append("\t".join(f))
        else:
            plain.add("\t".join(f))
    plain |= {"\t".join(k + (",".join(sorted(v)),)) for k, v in facts.items()}
    return header + "\n" + "".join(line + "\n" for line in sorted([*plain, *counts]))


def oracle(a, pins, root, rels, scan_dirs):
    """run PHPStan with the extension on the listed files, jailed (C66 as amended by C73, C79,
    C92, C94, C125 (1)), and write the oracle TSV"""
    phar = os.path.realpath(a.phar)
    ids = surface_ids(a.surface)
    files = [os.path.join(root, r) for r in rels]
    run = new_run()
    try:
        ext = run / "ext"
        shutil.copy(HERE / "bootstrap.php", ext / "bootstrap.php")
        shutil.copytree(HERE / "src", ext / "src")
        for t in TABLES:
            shutil.copy(HERE / t, ext / t)
        shutil.copy(a.surface, ext / "surface.txt")
        nonce = secrets.token_hex(16)              # C75 (3): only lines with it are the extension's
        (ext / "run.json").write_text(json.dumps({"root": root, "phar": phar, "nonce": nonce, "files": rels, "bindings": bool(a.bindings)}))
        if a.probe:
            shutil.copy(a.probe, ext / "probe.php")
        neon(run, files, scan_dirs)
        jail = [x for d in JAIL + (f"open_basedir={':'.join([root, *scan_dirs, phar, str(run)])}",
                                   "phpstan.restarted=1", "sendmail_path=/usr/bin/false") for x in ("-d", d)]
        cmd = [sys.executable, "-I", str(LIMIT), "--parent-watch", "--seconds", str(a.seconds), "--",
               "/usr/bin/env", "-i", f"PATH={pathlib.Path(a.php).parent}", f"HOME={run / 'home'}", "LANG=C",
               f"TMPDIR={run / 'tmp'}", a.php, "-n", *jail, phar, "analyse", "-c", str(run / "phpstan.neon"),
               "--error-format=json", "--no-progress", "--no-interaction", "-a", str(ext / "bootstrap.php")]
        p = bounded(cmd, cwd=run / "cwd")
        if a.probe and (run / "probe.out").is_file():
            shutil.copyfile(run / "probe.out", a.out + ".probe")
        mine = f"oracle-{nonce}: "
        own = [line[len(mine):] for line in p.stderr.decode("utf-8", "replace").splitlines() if line.startswith(mine)]
        for line in own:
            print(f"oracle: {line}", file=sys.stderr)
        if p.returncode == 2 and own:
            raise Refused(2, "the extension refused (exit 2); no TSV")
        if p.returncode not in (0, 1):
            raise Refused(1, f"php exited {p.returncode}" + (" (over --seconds)" if p.returncode == 124 else "") + "; no TSV")
        parse, json_rows = phpstan_json(p.stdout, dict(zip(files, rels)))
        if not (run / "out.tsv").is_file():
            raise Refused(1, "the extension wrote no TSV; no TSV")
        rows = extension_rows(run / "out.tsv", set(rels), ids)
        seen = {f[2] for f in rows if f[0] == "#file"}
        if parse & seen:                           # C86: a parse error is a file the extension never saw
            raise Refused(2, f"{len(parse & seen)} files with a PHPStan parse error have a #file; no TSV")
        rows += [["#count", "error-file", r, "1"] for r in rels if r not in seen]
        header = f"#phpstan\t{pins['phar-sha256']}\t{pins['stubs-commit']}\t0"
        tsv = assemble(header, rows + json_rows).encode("utf-8")
        outputs = [(a.out, tsv)]
        if a.bindings:                             # published with --out: a refusal publishes neither
            frames = [json.loads(line) for line in run_lines(run / "bindings.jsonl")]
            # Rule/internal diagnostics can invalidate PHPStan's reflection decision.
            if json_rows:
                for frame in frames: frame['gaps'].append('compiler-diagnostics-present')
            diagnostics = [json.loads(line) for line in run_lines(run / "bindings-diagnostics.jsonl")]
            compiler_diagnostics = []
            data = json.loads(p.stdout.decode("utf-8"))
            listed = dict(zip(files, rels))
            for file, entry in data["files"].items():
                for message in entry["messages"]:
                    compiler_diagnostics.append({"file":listed[file],"line":message.get("line"),"kind":message.get("identifier"),"message":message.get("message", "")})
            compiler_diagnostics.extend({"file":None,"kind":"internal-error","message":message} for message in data["errors"])
            outputs.append((a.bindings, json.dumps({"schemaVersion":1,"language":"php","frames":frames,"diagnostics":diagnostics,"compilerDiagnostics":compiler_diagnostics}).encode()))
        publish(*outputs)
    finally:
        shutil.rmtree(run, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser(description="the PHP launcher (php-map 03)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c, s, o = sub.add_parser("check"), sub.add_parser("stubs"), sub.add_parser("oracle")
    for p in (c, s, o):
        p.add_argument("--php", required=True)
        p.add_argument("--phar", required=True)
        p.add_argument("--lock", default=str(HERE / "phar.lock"))
    for p in (s, o):
        p.add_argument("--out", required=True)
    s.add_argument("--seconds", type=float, default=600)
    o.add_argument("--root", required=True)
    o.add_argument("--files", required=True)
    o.add_argument("--scan-dirs")
    o.add_argument("--surface", required=True)
    o.add_argument("--probe")
    o.add_argument("--bindings", help="write versioned static declaration bindings to JSON")
    o.add_argument("--seconds", type=float, default=1800)
    a = ap.parse_args(argv)
    try:
        paths = [a.php, a.phar, a.lock] + ([a.out] if a.cmd != "check" else [])
        if a.cmd == "oracle":
            paths += [a.root, a.files, a.surface] + [x for x in (a.scan_dirs, a.probe, a.bindings) if x]
        refuse_environment(paths, a.phar)
        if a.cmd == "oracle":
            root = os.path.realpath(a.root)
            rels = read_files(a.files, root)
            scan_dirs = read_scan_dirs(a.scan_dirs, root) if a.scan_dirs else []
            refuse_colons(root, *scan_dirs, a.phar)
            check_inputs(a.lock, a.surface)
        pins = check(a.php, a.phar, a.lock)
        if a.cmd == "stubs":
            stubs(a.php, a.phar, a.out, a.seconds)
        elif a.cmd == "oracle":
            oracle(a, pins, root, rels, scan_dirs)
    except Refused as e:
        print(f"launch.py {a.cmd}: {e}", file=sys.stderr)
        return e.code
    except KeyError as e:                      # a pin phar.lock lacks
        print(f"launch.py {a.cmd}: {type(e).__name__}", file=sys.stderr)
        return 4
    except OSError as e:                       # an input or output that cannot be read or written
        print(f"launch.py {a.cmd}: {type(e).__name__}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
