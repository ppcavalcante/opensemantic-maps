"""
The PHPStan oracle (php-map 03 `tools/oracle/php/launch.py` `oracle`, Test plan P34-P48, P80,
P82, P83, P85-P87; slice 3): `launch.py oracle`, its neon template, `bootstrap.php` and the
extension under `src/`.

Two launch harnesses:
- a stand-in php (`Fake`) pinned by its own sha256 in a test lock, which answers `check`'s
  version and module-list runs and, for `analyse`, copies the per-run neon out, writes a canned
  extension TSV and prints canned PHPStan JSON: the launcher's refusals, emitter and JSON
  reader are tested with no PHPStan run;
- the pinned php and phar on the fixture corpora under tests/tools/fixtures/php-oracle/.

The pinned runs need the pinned php and the phar `make php-tool` fetched; PHP_REQUIRED=1
(make php-test) makes their absence an error instead of a skip. P46b runs the oracle on the
pinned corpora and skips with `PHP_MEASURE unset` unless PHP_MEASURE=1 (make php-measure,
C113). Every scratch file is under scan-results/php-map/.
"""
import hashlib, json, os, pathlib, re, shutil, signal, subprocess, sys, tempfile, time, unittest

try:
    import yaml
except ImportError:
    # build/ needs PyYAML; .venv-oracle (make oracle-test) has none and must not
    # get it (C41). make unit runs these with the repo's .venv (release C74).
    raise unittest.SkipTest("needs PyYAML: runs under make unit (.venv)")

from tests.tools.test_surface_php import LOCK, ORACLE, PHAR, REQUIRED, needs_tool, php_bin
from tests.tools.bindings_check import sidecar_problems, tree

ROOT = pathlib.Path(__file__).resolve().parents[2]
FIX = ROOT / "tests" / "tools" / "fixtures" / "php-oracle"
SURFACE = ROOT / "coverage" / "php-api-surface.txt"
SCRATCH = ROOT / "scan-results" / "php-map" / "test-oracle-php"
ENV = {k: v for k, v in os.environ.items() if k not in ("MAKEFLAGS", "MFLAGS", "MAKELEVEL")}
PHAR_SHA = "4b3ed7850a20b092331bd1040e4f54a1d3c0559b4cf006431073997ebcb4324b"
STUBS = "f690ff36686b88114a0192df2b08c74768b5eafb"


def scratch():
    SCRATCH.mkdir(parents=True, exist_ok=True)
    return tempfile.TemporaryDirectory(dir=SCRATCH)


def sha256(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def launch(*args, env=None, launcher=ORACLE / "launch.py", timeout=900):
    return subprocess.run([sys.executable, "-I", str(launcher), *map(str, args)], cwd=ROOT,
                          env=env if env is not None else ENV, capture_output=True, text=True, timeout=timeout)


def write_files(root, rels, list_path):
    """the --files list: one root-relative path per line, as `corpus.py files` prints"""
    pathlib.Path(list_path).write_text("".join(f"{r}\n" for r in rels))
    return list_path


def corpus_files(root):
    return sorted(str(p.relative_to(root)) for p in pathlib.Path(root).rglob("*")
                  if p.is_file() and p.suffix in (".php", ".phtml"))


class Fake:
    """a php stand-in under d/bin, with a phar, its .asc and a test lock pinning all three. For
    `analyse` it appends its argv to d/fake.log, copies <run>/phpstan.neon to d/neon.copy, writes
    `tsv` to <run>/out.tsv, runs the shell text `plant` (cwd <run>/cwd), prints `json` and exits
    `code`"""

    def __init__(self, d, json_text='{"totals":{"errors":0,"file_errors":0},"files":{},"errors":[]}', tsv="", code=0, sleep=0,
                 plant=""):
        self.d = d
        self.log = d / "fake.log"
        self.php = d / "bin" / "php"
        self.php.parent.mkdir()
        (d / "canned.json").write_text(json_text)
        (d / "canned.tsv").write_text(tsv)
        modules = "\\n".join(next(v for k, _, v in (ln.partition(" ") for ln in LOCK.read_text().splitlines())
                                  if k == "php-modules").split(","))
        self.php.write_text(
            "#!/bin/bash\n"
            f"printf '%s\\n' \"$*\" >> '{self.log}'\n"
            "case \"$*\" in\n"
            f"  *' -m') printf '{modules}\\n' ;;\n"
            "  *PHP_VERSION*) printf '8.5.12' ;;\n"
            f"  *' analyse '*) /bin/sleep {sleep}; /bin/cp ../phpstan.neon '{d}/neon.copy'; /bin/cp '{d}/canned.tsv' ../out.tsv;"
            f" {plant} /bin/cat '{d}/canned.json'; exit {code} ;;\n"
            "esac\n")
        self.php.chmod(0o755)
        self.phar = d / "tool" / "phpstan.phar"
        self.phar.parent.mkdir()
        self.phar.write_bytes(b"<?php // a phar stand-in\n")
        pathlib.Path(str(self.phar) + ".asc").write_bytes(b"asc\n")
        lock = LOCK.read_text()
        for key, value in (("php-sha256", sha256(self.php)), ("phar-sha256", sha256(self.phar)),
                           ("asc-sha256", sha256(str(self.phar) + ".asc"))):
            lock = re.sub(rf"^{key} \S+$", f"{key} {value}", lock, flags=re.M)
        self.lock = d / "phar.lock"
        self.lock.write_text(lock)
        surface = SURFACE.read_text().replace(PHAR_SHA, sha256(self.phar), 1)
        self.surface = d / "surface.txt"
        self.surface.write_text(surface)

    def started(self):
        return self.log.read_text().splitlines() if self.log.exists() else []

    def analysed(self):
        return [ln for ln in self.started() if " analyse " in f" {ln} "]


def fake_corpus(d, files=None):
    """a corpus root under d with `files` {rel: text} (one file by default) and its --files list"""
    root = d / "corpus"
    root.mkdir()
    for rel, text in (files or {"a.php": "<?php\nexec($x);\n"}).items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    return root, write_files(root, sorted(files or {"a.php": ""}), d / "files.txt")


def fake_oracle(fake, root, files, out, *extra, env=None):
    return launch("oracle", "--php", fake.php, "--phar", fake.phar, "--lock", fake.lock, "--root", root,
                  "--files", files, "--surface", fake.surface, "--out", out, *extra, env=env)


class LauncherRefusals(unittest.TestCase):
    """the refusals before any PHPStan run, through the php stand-in"""

    def test_PHP_P34_oracle_refuses_a_polluted_environment_a_composer_json_or_turbo_ext_and_a_wrong_phar(self):
        for case, want in (("PHPRC", 2), ("PHP_INI_SCAN_DIR", 2), ("XDEBUG_MODE", 2),
                           ("composer.json", 2), ("turbo-ext", 2), ("phar", 4)):
            with self.subTest(case=case), scratch() as d:
                d = pathlib.Path(d)
                fake = Fake(d)
                root, files = fake_corpus(d)
                env = dict(ENV)
                if case in ("PHPRC", "XDEBUG_MODE"):
                    env[case] = str(d)
                elif case == "PHP_INI_SCAN_DIR":
                    env[case] = "x"
                elif case == "composer.json":
                    (fake.phar.parent / "composer.json").write_text("{}\n")
                elif case == "turbo-ext":
                    (fake.phar.parent / "turbo-ext").mkdir()
                else:
                    fake.phar.write_bytes(b"<?php // tampered after the lock\n")
                out = d / "oracle.tsv"
                p = fake_oracle(fake, root, files, out, env=env)
                self.assertEqual(p.returncode, want, p.stderr)
                self.assertRegex(p.stderr, {"PHPRC": "PHPRC set", "PHP_INI_SCAN_DIR": "PHP_INI_SCAN_DIR set",
                                            "XDEBUG_MODE": "XDEBUG_MODE set", "composer.json": "composer.json beside",
                                            "turbo-ext": "turbo-ext beside",
                                            "phar": r"phpstan\.phar sha256 [0-9a-f]{64} is not phar\.lock's"}[case])
                self.assertEqual(fake.started(), [], "php started")         # not even `php -r` or `-m`
                self.assertFalse(out.exists())
                self.assertFalse(pathlib.Path(str(out) + ".tmp").exists())

    def test_PHP_P35_the_neon_emitter_refuses_names_neon_would_read_and_writes_no_includes_or_bootstrap(self):
        for name in ("%env.HOME%.php", "a@b.php", "a'b.php", 'a"b.php', "-x/a.php", "a\x01b.php"):
            with self.subTest(name=name), scratch() as d:
                d = pathlib.Path(d)
                fake = Fake(d)
                root, files = fake_corpus(d, {"ok.php": "<?php\n", name: "<?php\n"})
                out = d / "oracle.tsv"
                p = fake_oracle(fake, root, files, out)
                self.assertEqual(p.returncode, 2, p.stderr)
                self.assertIn("refusing a path", p.stderr)
                self.assertNotIn(name, p.stderr)                 # counts only, never the name
                self.assertEqual(fake.started(), [], "php started")
                self.assertFalse(out.exists())
        with scratch() as d:
            d = pathlib.Path(d)
            fake = Fake(d)
            root, files = fake_corpus(d, {"a.php": "<?php\n", "v/b.phtml": "<?php\n"})
            fake_oracle(fake, root, files, d / "oracle.tsv")
            self.assertEqual(len(fake.analysed()), 1, fake.started())
            neon = (d / "neon.copy").read_text()
        self.assertNotRegex(neon, r"(?m)^\s*includes\s*:")
        self.assertNotRegex(neon, r"(?m)^\s*bootstrapFiles\s*:")
        self.assertNotIn("%", neon)
        self.assertRegex(neon, r"(?m)^\tcustomRulesetUsed: true$")
        self.assertNotRegex(neon, r"(?m)^\s*level\s*:")
        self.assertRegex(neon, r"(?m)^\tphpVersion: 80600$")
        self.assertRegex(neon, r"(?m)^\tfileExtensions: \[php, phtml\]$")
        real = os.path.realpath(root)
        self.assertIn(f"\t\t- '{real}/a.php'\n\t\t- '{real}/v/b.phtml'\n", neon)

    def test_PHP_P86_a_table_changed_under_its_header_or_another_surface_binding_is_refused_before_php(self):
        for case in TABLES + ("surface",):
            with self.subTest(case=case), scratch() as d:
                d = pathlib.Path(d)
                fake = Fake(d)
                root, files = fake_corpus(d)
                launcher = repo_copy(d)
                if case == "surface":
                    text = fake.surface.read_text()
                    fake.surface.write_text(text.replace(f"# phpstan-stubs: {sha256(fake.phar)} {STUBS}",
                                                         f"# phpstan-stubs: {sha256(fake.phar)} {'0' * 40}", 1))
                    self.assertNotEqual(fake.surface.read_text(), text)
                else:
                    t = launcher.parent / case
                    lines = t.read_text().splitlines(keepends=True)
                    i = next(n for n, ln in enumerate(lines) if not ln.startswith("#"))
                    lines[i] = lines[i].replace("\t", "\tx", 1)        # one data line, the old header kept
                    t.write_text("".join(lines))
                out = d / "oracle.tsv"
                p = launch("oracle", "--php", fake.php, "--phar", fake.phar, "--lock", fake.lock, "--root", root,
                           "--files", files, "--surface", fake.surface, "--out", out, launcher=launcher)
                self.assertEqual(p.returncode, 4, p.stderr)
                self.assertIn(case, p.stderr)
                self.assertEqual(fake.started(), [], "php started")
                self.assertFalse(out.exists())


    def test_PHP_P85_a_colon_in_an_open_basedir_path_is_refused_before_php(self):
        for case in ("root", "scan-dir", "phar", "run", "stubs-phar", "stubs-run"):
            with self.subTest(case=case), scratch() as base:
                d = pathlib.Path(base) / "x"
                d.mkdir()
                fake = Fake(d)
                root, files = fake_corpus(d)
                launcher = ORACLE / "launch.py"
                extra = []
                if case == "root":
                    root = root.rename(root.parent / "cor:pus")
                elif case == "scan-dir":
                    (root / "li:b").mkdir()
                    (d / "dirs.txt").write_text(f"{os.path.realpath(root / 'li:b')}\n")
                    extra = ["--scan-dirs", d / "dirs.txt"]
                elif case in ("phar", "stubs-phar"):
                    (d / "to:ol").mkdir()
                    for x in ("phpstan.phar", "phpstan.phar.asc"):
                        (fake.phar.parent / x).rename(d / "to:ol" / x)
                    fake.phar = d / "to:ol" / "phpstan.phar"
                elif case in ("run", "stubs-run"):
                    (pathlib.Path(base) / "a:b").mkdir()
                    launcher = repo_copy(pathlib.Path(base) / "a:b")   # its runs land under .../a:b/repo/scan-results
                out = d / "oracle.tsv"
                if case.startswith("stubs"):                 # stubs' open_basedir is the phar and its run
                    p = launch("stubs", "--php", fake.php, "--phar", fake.phar, "--lock", fake.lock, "--out", out,
                               launcher=launcher)
                else:
                    p = launch("oracle", "--php", fake.php, "--phar", fake.phar, "--lock", fake.lock, "--root", root,
                               "--files", files, "--surface", fake.surface, "--out", out, *extra, launcher=launcher)
                self.assertEqual(p.returncode, 2, p.stderr)
                self.assertIn("colon", p.stderr)
                self.assertEqual([c for c in fake.started() if " -r " not in f" {c} " and c != "-n -m"], [],
                                 "php started past check()")
                self.assertFalse(out.exists())

    def test_PHP_P85_a_scan_dir_outside_the_root_and_the_corpus_deps_is_refused_before_php(self):
        # dot-dot and dot (fix round 2): `<root>/../deps` passed the root's prefix test, `<root>/./x`
        # is a path the emitter would name in a form other than its real one
        for case, refused in (("sibling", True), ("under-root", False), ("php-deps", False), ("other-deps", True),
                              ("dot-dot", True), ("dot", True)):
            with self.subTest(case=case), scratch() as d:
                d = pathlib.Path(d)
                fake = Fake(d)
                root, files = fake_corpus(d)
                launcher = repo_copy(d)
                scan = {"sibling": d / "deps", "under-root": root / "lib",
                        "php-deps": d / "repo" / ".php-deps" / "corpus" / "vendor",
                        "other-deps": d / "repo" / ".php-deps" / "other" / "vendor",
                        "dot-dot": d / "deps", "dot": root / "x"}[case]
                scan.mkdir(parents=True)
                real = os.path.realpath(root)
                listed = {"dot-dot": f"{real}/../deps", "dot": f"{real}/./x"}.get(case, os.path.realpath(scan))
                (d / "dirs.txt").write_text(f"{listed}\n")
                out = d / "oracle.tsv"
                p = launch("oracle", "--php", fake.php, "--phar", fake.phar, "--lock", fake.lock, "--root", root,
                           "--files", files, "--scan-dirs", d / "dirs.txt", "--surface", fake.surface, "--out", out,
                           launcher=launcher)
                if refused:
                    self.assertEqual(p.returncode, 2, p.stderr)
                    self.assertIn("not its real path" if case.startswith("dot") else "not under the corpus root or its .php-deps",
                                  p.stderr)
                    self.assertEqual(fake.analysed(), [], "PHPStan started")
                    self.assertFalse(out.exists())
                else:
                    self.assertEqual(p.returncode, 0, p.stderr)

    def test_PHP_P85_a_files_entry_that_is_not_normal_collides_by_case_or_is_not_utf8_is_refused_before_php(self):
        for case, listing, words in (("dot", b"a.php\n./a.php\n", "not a normal path"),
                                     ("slashes", b"sub//b.php\nsub/b.php\n", "not a normal path"),
                                     ("case", b"a.php\nA.php\n", "differ only by case"),
                                     # fix round 3: APFS opens both normalisations of a name as one file
                                     ("nfd", "\u00e9.php\ne\u0301.php\n".encode(), "differ only by case or Unicode"),
                                     ("utf8", b"a.php\n\xff.php\n", "not UTF-8")):
            with self.subTest(case=case), scratch() as d:
                d = pathlib.Path(d)
                fake = Fake(d)
                root, _ = fake_corpus(d, {"a.php": "<?php\n", "sub/b.php": "<?php\n", "\u00e9.php": "<?php\n"})
                listing_path = d / "files.txt"
                listing_path.write_bytes(listing)
                out = d / "oracle.tsv"
                p = fake_oracle(fake, root, listing_path, out)
                self.assertEqual(p.returncode, 2, p.stderr)
                self.assertIn(words, p.stderr)
                self.assertNotIn("Traceback", p.stderr)
                self.assertEqual(fake.analysed(), [], "PHPStan started")
                self.assertFalse(out.exists())

    def test_PHP_P85_a_stale_run_directory_is_removed_the_run_is_named_by_realpath_and_a_linked_scan_dir_refused(self):
        with scratch() as d:
            d = pathlib.Path(d)
            fake = Fake(d)
            root, files = fake_corpus(d)
            launcher = repo_copy(d)
            # scan-results reached through a link: the run directory is named by its realpath
            elsewhere = d / "elsewhere"
            (elsewhere / "php-map" / "run").mkdir(parents=True)
            (d / "repo" / "scan-results").symlink_to(elsewhere)
            runs = elsewhere / "php-map" / "run"
            stale = runs / "tmpstale"            # a killed run's directory: its owner is gone
            stale.mkdir()
            (stale / "owner").write_text("999999999\n")
            orphan = runs / "tmporphan"          # one with no owner at all
            orphan.mkdir()
            p = launch("oracle", "--php", fake.php, "--phar", fake.phar, "--lock", fake.lock, "--root", root,
                       "--files", files, "--surface", fake.surface, "--out", d / "oracle.tsv", launcher=launcher)
            self.assertFalse(stale.exists(), p.stderr)
            self.assertFalse(orphan.exists(), p.stderr)
            argv = fake.analysed()[0].split(" ")
            run = argv[argv.index("-a") + 1].rsplit("/ext/", 1)[0]
            real = os.path.realpath(elsewhere)
            self.assertTrue(run.startswith(real + "/php-map/run/"), run)
            basedir = next(x for x in argv if x.startswith("open_basedir="))
            self.assertTrue(basedir.endswith(":" + run), basedir)
            self.assertEqual(sorted(os.listdir(runs)), [])          # and its own is gone
            # a scan directory holding a symbolic link
            scan = d / "deps"
            (scan / "pkg").mkdir(parents=True)
            (scan / "pkg" / "a.php").write_text("<?php\n")
            target = d / "secret-target-q7"
            target.mkdir()
            (scan / "pkg" / "link").symlink_to(target)
            dirs = d / "scan-dirs.txt"
            dirs.write_text(f"{scan}\n")
            out = d / "oracle2.tsv"
            n = len(fake.started())
            p = launch("oracle", "--php", fake.php, "--phar", fake.phar, "--lock", fake.lock, "--root", root,
                       "--files", files, "--scan-dirs", dirs, "--surface", fake.surface, "--out", out, launcher=launcher)
            self.assertEqual(p.returncode, 2, p.stderr)
            self.assertIn("symbolic link", p.stderr)
            self.assertNotIn("secret-target-q7", p.stderr)
            self.assertNotIn("link", p.stderr.replace("symbolic link", ""))
            self.assertEqual(len(fake.started()), n, "php started")
            self.assertFalse(out.exists())


class Inputs(unittest.TestCase):

    @needs_tool
    def test_PHP_P86_on_a_clean_run_the_extension_reads_only_its_copies_under_the_run_directory(self):
        with scratch() as d:
            d = pathlib.Path(d)
            probe = probe_file(d, """
register_shutdown_function(function (): void {
    foreach (\\PhpMapOracle\\Oracle::$read as $path) probe_line('read', $path);
    foreach (get_included_files() as $path) if (!str_starts_with($path, 'phar://')) probe_line('included', $path);
    probe_line('open_basedir', (string) ini_get('open_basedir'));
});
""")
            p, lines = run_oracle(FIX / "kinds", d, "--probe", probe)
            self.assertEqual(p.returncode, 0, p.stderr)
            rows = probe_rows(d / "oracle.tsv")
        ext = next(r[1] for r in rows if r[0] == "ext")
        read = [r[1] for r in rows if r[0] == "read"]
        self.assertEqual(sorted(pathlib.Path(x).name for x in read), ["modules.tsv", "run.json", "surface.txt"])
        included = [r[1] for r in rows if r[0] == "included" and r[1] != os.path.realpath(PHAR)]   # the phar runs itself
        container = [x for x in included if x.startswith(os.path.dirname(ext) + "/tmp/phpstan/")]
        self.assertEqual(len(container), 1, included)      # PHPStan's compiled container, in the run's tmpDir
        included = [x for x in included if x not in container]
        self.assertEqual(sorted(pathlib.Path(x).name for x in included),
                         ["Oracle.php", "SiteRule.php", "Syntax.php", "Tsv.php", "bootstrap.php", "probe.php"])
        for path in read + included:
            self.assertTrue(path.startswith(ext + "/"), path)
        self.assertNotIn(str(ORACLE), next(r[1] for r in rows if r[0] == "open_basedir"))
        self.assertIn(("standard.exec", "call", "kinds.php", "4"), sites(lines))


TABLES = ("modules.tsv", "constructs.tsv", "streams.tsv", "removals.tsv", "paths.tsv")


def repo_copy(d):
    """a copy of the launcher's tree at d/repo/tools/oracle/php (with tools/limit.py), so a test
    can change a table beside a launcher that resolves its own directory -> launch.py's path"""
    o = d / "repo" / "tools" / "oracle" / "php"
    shutil.copytree(ORACLE, o, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(ROOT / "tools" / "limit.py", d / "repo" / "tools" / "limit.py")
    return o / "launch.py"


PROBE_HEAD = """<?php
// a test probe (C94): it runs from <run>/ext/probe.php after the extension loads
declare(strict_types=1);
define('PROBE_OUT', __DIR__ . '/../probe.out');      // -a runs this file in a function scope
function probe_line(string ...$fields): void {
    file_put_contents(PROBE_OUT, implode("\\t", $fields) . "\\n", FILE_APPEND);
}
probe_line('ext', __DIR__);
"""


def probe_file(d, body):
    p = d / "probe.php"
    p.write_text(PROBE_HEAD + body)
    return p


def probe_rows(out):
    """the probe's rows, from <out>.probe"""
    return [ln.split("\t") for ln in pathlib.Path(str(out) + ".probe").read_text().splitlines()]


def run_oracle(root, d, *extra, files=None, env=None, launcher=ORACLE / "launch.py"):
    """the pinned php and phar on corpus `root`: (process, the TSV's lines or [])"""
    flist = write_files(root, files if files is not None else corpus_files(root), d / "files.txt")
    out = d / "oracle.tsv"
    p = launch("oracle", "--php", php_bin(), "--phar", PHAR, "--root", root, "--files", flist,
               "--surface", SURFACE, "--out", out, *extra, env=env, launcher=launcher)
    return p, (out.read_text().splitlines() if out.exists() else [])


def run_fixture(name, *extra, **kw):
    with scratch() as d:
        return run_oracle(FIX / name, pathlib.Path(d), *extra, **kw)


def sites(lines, ids=None):
    """the site lines as sorted (id, form, file, line) tuples, of `ids` (a predicate) if given"""
    rows = [tuple(ln.split("\t")) for ln in lines if not ln.startswith("#")]
    return sorted(r for r in rows if ids is None or ids(r[0]))


def counted(lines, category):
    """the (file, line) of each `#count <category>` line"""
    return sorted(tuple(ln.split("\t")[2:4]) for ln in lines if ln.startswith(f"#count\t{category}\t"))


class Sites(unittest.TestCase):
    """the extension's sites on the fixture corpora, through the pinned php and phar"""

    @needs_tool
    def test_PHP_P38_each_site_kind_gives_its_exact_line_spelled_from_the_declaration(self):
        p, lines = run_fixture("kinds")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(lines[0], f"#phpstan\t{PHAR_SHA}\t{STUBS}\t0")
        self.assertIn("#file\t-\tkinds.php\t1", lines)
        self.assertEqual(sites(lines), sorted([
            ("standard.exec", "call", "kinds.php", "4"),
            ("PDO.PDO", "call", "kinds.php", "5"),
            ("PDO.PDO.query", "call", "kinds.php", "6"),
            ("superglobals.$_GET", "ref", "kinds.php", "7"),
            ("language.include", "call", "kinds.php", "8"),
            ("standard.file_get_contents", "call", "kinds.php", "9"),
            ("stream.php://input", "call", "kinds.php", "9"),
            ("standard.exec", "call", "kinds.php", "10"),          # EXEC($x)
            ("PDO.PDO.query", "call", "kinds.php", "11"),          # $db->QUERY($s)
            ("standard.call_user_func", "call", "kinds.php", "14"),
        ]))
        # $g($x) and call_user_func('exec', …) are no standard.exec site, and each is counted
        self.assertEqual(counted(lines, "dynamic-callee"), [("kinds.php", "13"), ("kinds.php", "14")])




class Membership(unittest.TestCase):

    @needs_tool
    def test_PHP_P39_membership_is_by_the_declarations_stub_file_not_by_name(self):
        p, lines = run_fixture("membership")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(sites(lines, lambda i: i.lower().startswith("pdo.")), [])
        self.assertEqual(counted(lines, "shadowed"), [("pdo.php", "10"), ("pdo.php", "9")])
        self.assertIn(("Core.str_contains", "call", "polyfill.php", "7"), sites(lines))
        self.assertEqual(counted(lines, "not-kept-extension"), [("apcu.php", "4")])
        self.assertEqual(sites(lines, lambda i: "apcu" in i), [])

    @needs_tool
    def test_PHP_P39_a_polyfilled_builtin_is_the_builtins_site_alone_or_beside_any_file_in_either_order(self):
        # C88, with no companion file in the run. PHPStan treats a path holding "polyfill" apart,
        # so the file is also run as a.php, and no fixture path below holds the word
        for name in ("polyfill.php", "a.php"):
            with self.subTest(name=name), scratch() as d:
                d = pathlib.Path(d)
                root = d / "corpus"
                root.mkdir()
                shutil.copy(FIX / "membership" / "polyfill.php", root / name)
                p, lines = run_oracle(root, d)
                self.assertEqual(p.returncode, 0, p.stderr)
                self.assertEqual(sites(lines, lambda i: i == "Core.str_contains"), [("Core.str_contains", "call", name, "7")])
        ids = ("mbstring.mb_strcut", "standard.syslog", "posix.posix_kill", "Core.each")
        for case, use in (("use-first", "a_use.php"), ("poly-first", "b_use.php")):
            with self.subTest(case=case), scratch() as d:
                self.assertNotIn("polyfill", str(FIX / "builtin-shadow" / case).lower())
                p, lines = run_oracle(FIX / "builtin-shadow" / case, pathlib.Path(d))
                self.assertEqual(p.returncode, 0, p.stderr)
                self.assertEqual(sites(lines, lambda i: i in ids), sorted(
                    [("mbstring.mb_strcut", "call", use, "4"), ("posix.posix_kill", "call", use, "6"),
                     ("standard.syslog", "call", use, "5")]))

    @needs_tool
    def test_PHP_P39_a_scan_dir_class_at_a_path_naming_a_stub_directory_is_no_stub(self):
        with scratch() as d:
            d = pathlib.Path(d)
            dirs = d / "scan-dirs.txt"
            dirs.write_text(f"{FIX / 'membership-deps' / 'root' / 'deps'}\n")     # under the root (C73 (1))
            p, lines = run_oracle(FIX / "membership-deps" / "root", d, "--scan-dirs", dirs, files=["use.php"])
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(sites(lines, lambda i: i.lower().startswith("pdo.")), [])
        self.assertEqual(counted(lines, "shadowed"), [("use.php", "4"), ("use.php", "5")])

    @needs_tool
    def test_PHP_P40_a_project_subclass_of_a_stub_class_takes_the_declaring_classs_ids(self):
        p, lines = run_fixture("minz")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(sites(lines, lambda i: i.startswith("PDO.")), [
            ("PDO.PDO", "call", "minz.php", "15"),
            ("PDO.PDO.commit", "call", "minz.php", "18"),
            ("PDO.PDO.prepare", "call", "minz.php", "8"),
            ("PDO.PDO.query", "call", "minz.php", "20"),
        ])
        self.assertEqual(counted(lines, "overrides-builtin"), [("minz.php", "19")])
        self.assertIn("#fact\tclass\tminz.php\tMinz_Pdo\tPDO.PDO", lines)
        self.assertIn("#fact\treceiver\tminz.php\t$this->pdo\tPDO.PDO", lines)


FORMS = ROOT / "tests" / "php" / "forms"
ANNOTATION = re.compile(r"(?:<!--|//|#)\s*(ruleid|ok):\s*([^>]*?)\s*(?:-->)?\s*$")


def annotated(path, part_to_id):
    """{(id, line)} of a fixture's `ruleid:` lines whose rule is one of part_to_id's, each on the
    next line that is not itself an annotation; and the same for `ok:` lines"""
    lines = path.read_text().splitlines()
    out = {"ruleid": set(), "ok": set()}
    for i, text in enumerate(lines):
        m = ANNOTATION.search(text)
        if not m:
            continue
        j = i + 1
        while ANNOTATION.search(lines[j]):
            j += 1
        for rule in m.group(2).split(","):
            part = rule.strip().split("--", 1)[-1]
            if part in part_to_id:
                out[m.group(1)].add((part_to_id[part], str(j + 1)))
    return out


class SiteRuleAgreement(unittest.TestCase):

    @needs_tool
    def test_PHP_P87_the_oracle_gives_a_site_exactly_on_the_ruleid_lines_of_P22_and_P23(self):
        sys.path.insert(0, str(ROOT / "build"))
        from common import rule_id_part
        ids = [ln.split("\t", 1)[0] for ln in SURFACE.read_text().splitlines()
               if ln.startswith("superglobals.") or ln.split("\t", 1)[0] in ("language.echo", "language.print")]
        part_to_id = {rule_id_part(i): i for i in ids}
        maps = ROOT / "tests/tools/fixtures/php-map"            # every id its forms map holds, annotated or not
        superglobals, echo = ({e["api"] for e in yaml.safe_load((maps / m).read_text())["entries"]}
                              for m in ("forms-superglobals.yaml", "forms-echo-print.yaml"))
        self.assertEqual((len(superglobals), len(echo)), (8, 2))
        cases = [(FORMS, sorted(x.name for x in FORMS.glob("superglobals*.php")), superglobals),
                 (FORMS, sorted(x.name for x in FORMS.glob("echo-print*.php")), echo),
                 (FIX / "writes", ["writes.php"], superglobals)]
        for root, files, tested in cases:
            with scratch() as d:
                p, lines = run_oracle(root, pathlib.Path(d), files=files)
            self.assertEqual(p.returncode, 0, p.stderr)
            for f in files:
                with self.subTest(file=f):
                    want = annotated(root / f, part_to_id)
                    self.assertTrue(want["ruleid"] or want["ok"])
                    got = {(r[0], r[3]) for r in sites(lines, lambda i: i in tested) if r[2] == f}
                    self.assertEqual(sorted(got), sorted(want["ruleid"]))
                    self.assertEqual(got & want["ok"], set())

    @needs_tool
    def test_PHP_P41_literal_is_given_exactly_on_the_include_operands_P28_marks_ok(self):
        sys.path.insert(0, str(ROOT / "build"))
        from common import rule_id_part
        incl = [f"language.{k}" for k in ("include", "include_once", "require", "require_once")]
        want = annotated(FORMS / "include-dynamic.php", {rule_id_part(i): i for i in incl})
        self.assertEqual(len(want["ok"]), 23)
        with scratch() as d:
            p, lines = run_oracle(FORMS, pathlib.Path(d), files=["include-dynamic.php"])
        self.assertEqual(p.returncode, 0, p.stderr)
        literal = {(r[1], r[3]) for r in (ln.split("\t") for ln in lines if ln.startswith("#literal\t"))}
        self.assertEqual(sorted(literal), sorted(want["ok"]))
        got = {(r[0], r[3]) for r in sites(lines, lambda i: i in incl)}
        self.assertEqual(sorted(got), sorted(want["ok"] | want["ruleid"]))      # every include is a site

    @needs_tool
    def test_PHP_P42_streams_are_sites_in_the_engines_constant_forms_and_wider_otherwise(self):
        with scratch() as d:
            p, lines = run_oracle(FORMS, pathlib.Path(d), files=["streams.php", "streams-named.php"])
        self.assertEqual(p.returncode, 0, p.stderr)
        got = sites(lines, lambda i: i.startswith("stream."))
        inp = "stream.php://input"
        mem = "stream.php://memory"
        self.assertEqual(got, sorted(
            [(inp, "call", "streams-named.php", n) for n in ("10", "18", "4", "6", "8")]
            + [(mem, "call", "streams-named.php", "12")]
            + [(inp, "call", "streams.php", n) for n in ("11", "16", "18", "28", "30", "34", "36", "38", "42", "48", "5", "7", "9")]
            + [(mem, "call", "streams.php", n) for n in ("24", "44")]))
        self.assertEqual(counted(lines, "stream-wider"), [("streams.php", n) for n in ("14", "22")])   # define(); a local (C128)
        with scratch() as d:
            p, lines = run_oracle(FIX / "streams-extra", pathlib.Path(d))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(sites(lines, lambda i: i.startswith("stream.")), [("stream.php://filter/", "call", "extra.php", "3")])

    @needs_tool
    def test_PHP_P42_a_class_constant_chain_is_stream_wider_and_the_engine_gives_no_point(self):
        with scratch() as d:
            p, lines = run_oracle(FIX / "streams-g1", pathlib.Path(d))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(sites(lines, lambda i: i.startswith("stream.")),
                         [("stream.php://input", "call", "g1.php", "12")])
        # C128: a local is wider in every shape, the engine's points at 32 and 38 included
        self.assertEqual(counted(lines, "stream-wider"), [("g1.php", n) for n in ("18", "25", "32", "38", "45", "8")])
        from tests.tools.test_lang_php import ENGINE, generated, rule_test
        if not ENGINE:
            self.skipTest("needs the pinned engine")
        with scratch() as d:
            every, _ = generated("forms-streams.yaml", pathlib.Path(d))
            ok, out = rule_test(every, FIX / "streams-g1" / "g1.php")
        self.assertTrue(ok, out)


    @needs_tool
    def test_PHP_P42_a_local_holding_a_stream_url_is_a_site_exactly_where_the_engine_propagates_it(self):
        # streams-flow/: every shape measured on the engine first (ruleid: a point, ok: none; fix rounds
        # 2-6). C128: a site only on a direct operand (a literal, heredoc or nowdoc, a top-level const,
        # self::C, `.` of these); a local's use is counted (`oracle: wider`) or has no row (`oracle: gap`);
        # never a site on an ok: line. The files keep the measured cost: every engine point a local loses
        want, ok, wider, gap, owner, operand = set(), set(), set(), set(), {}, {}
        paths = sorted((FIX / "streams-flow").glob("*.php"))
        self.assertEqual([x.name for x in paths], ["doc.php", "dup-a.php", "dup-b.php", "flow.php", "k.php", "late.php", "members.php",
                                                 "mixed.php", "ns.php"])
        for path in paths:
            text = path.read_text().splitlines()
            for n, line in enumerate(text, 1):
                if "// ruleid:" in line or "// ok:" in line:
                    key = (path.name, str(n + 1))
                    owner[key] = text[n - 2].strip()[:60]
                    use = text[n]
                    operand[key] = use[max(use.find("file_get_contents("), use.find("fopen(")):]
                    if "// ok:" in line:
                        ok.add(key)
                        continue
                    m = re.search(r"// oracle: (\w+)$", text[n - 2])
                    {None: want, "wider": wider, "gap": gap}[m and m.group(1)].add(key)
        self.assertEqual((len(want), len(wider), len(gap), len(ok)), (37, 106, 8, 91))
        self.assertEqual([owner[x] for x in want if "$" in operand[x]], [])              # direct operands only
        # each counted or gap line reads a variable, but for direct operands the oracle counts (fix rounds
        # 6-7, each conservative, Limits): a `self::` constant holding `.`, a const used on its declaration's
        # end line (SL, ML2), a const naming one in its own statement (MB), a global fallback from another
        # namespace, an escape the engine reads as another stream; and mixed.php's two gaps (a parse error)
        self.assertEqual(sorted(operand[x] for x in wider | gap if "$" not in operand[x]),
                         ['file_get_contents("php://\\151nput");', "file_get_contents(MB);",
                          "file_get_contents(ML2);", "file_get_contents(SL);",
                          "file_get_contents(self::W); } }", "fopen('php://input', 'r');", "fopen(GF, 'r');",
                          "fopen(MX, 'r');"])
        with scratch() as d:
            p, lines = run_oracle(FIX / "streams-flow", pathlib.Path(d))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(counted(lines, "error-file"), [("mixed.php", "1")])
        got = {(r[2], r[3]) for r in sites(lines, lambda i: i.startswith("stream."))}
        counted_wider = {(f, n) for f, n in counted(lines, "stream-wider")}
        self.assertEqual(sorted(owner[x] for x in got & ok), [])                  # never a false site
        self.assertEqual(sorted(owner[x] for x in got - want), [])
        self.assertEqual(sorted(owner[x] for x in want - got), [])
        self.assertEqual(sorted(owner[x] for x in wider - counted_wider), [])
        self.assertEqual(sorted(owner[x] for x in gap & counted_wider), [])
        from tests.tools.test_lang_php import ENGINE, generated, rule_test
        if not ENGINE:
            self.skipTest("needs the pinned engine")
        for path in paths:
            with self.subTest(engine=path.name), scratch() as d:
                every, _ = generated("forms-streams.yaml", pathlib.Path(d))
                okay, out = rule_test(every, path)
                self.assertTrue(okay, out)


class Facts(unittest.TestCase):

    @needs_tool
    def test_PHP_P44_a_fact_name_passes_the_predicate_or_is_counted_fact_name_skipped(self):
        p, lines = run_fixture("facts")
        self.assertEqual(p.returncode, 0, p.stderr)
        facts = sorted(ln.split("\t")[3] for ln in lines if ln.startswith("#fact\treceiver\t") and ln.endswith("\tPDO.PDO"))
        self.assertEqual(facts, ["$DB", "$a->b->c->c", "$n->p->p->p->p->p->p->pdo", "$this->db"])
        self.assertEqual(counted(lines, "fact-name-skipped"), [("facts.php", "12"), ("facts.php", "19")])
        self.assertEqual(len(sites(lines, lambda i: i == "PDO.PDO.query")), 6)


def canned(d, files, json_doc, tsv, code=1, raw=None):
    """the launcher on a stand-in corpus `files` {rel: text} whose PHPStan prints `json_doc` (or
    `raw`) and whose extension wrote `tsv` (`@ROOT@` is the corpus realpath) -> (process, out)"""
    root, flist = fake_corpus(d, files)
    real = os.path.realpath(root)
    text = raw if raw is not None else json.dumps(json_doc).replace("@ROOT@", real)
    fake = Fake(d, json_text=text, tsv=tsv, code=code)
    out = d / "oracle.tsv"
    return fake_oracle(fake, root, flist, out), out


def no_output(case, out):
    case.assertFalse(out.exists())
    case.assertFalse(pathlib.Path(str(out) + ".tmp").exists())


TWO = {"a.php": "<?php\n", "b.php": "<?php\n"}
BOTH_FILES = "#file\t-\ta.php\t1\n#file\t-\tb.php\t1\n"


class FailClosed(unittest.TestCase):

    def test_PHP_P82_a_non_file_error_naming_a_listed_file_counts_internal_error_and_leaves_file_state(self):
        with scratch() as d:
            d = pathlib.Path(d)
            doc = {"totals": {"errors": 1, "file_errors": 0}, "files": {}, "errors": ["Internal error in @ROOT@/b.php"]}
            p, out = canned(d, TWO, doc, BOTH_FILES)
            self.assertEqual(p.returncode, 0, p.stderr)
            lines = out.read_text().splitlines()
        self.assertEqual(counted(lines, "internal-error"), [("-", "0")])
        self.assertEqual(counted(lines, "error-file"), [])
        self.assertEqual(sorted(ln for ln in lines if ln.startswith("#file")), ["#file\t-\ta.php\t1", "#file\t-\tb.php\t1"])
        self.assertNotIn("Internal error", out.read_text() if out.exists() else "")

    def test_PHP_P82_phpstans_own_counts_keep_their_multiplicity_while_the_extensions_are_deduplicated(self):
        with scratch() as d:
            d = pathlib.Path(d)
            doc = {"totals": {"errors": 2, "file_errors": 0}, "files": {}, "errors": ["x", "y"]}
            tsv = BOTH_FILES + "#count\toverrides-builtin\ta.php\t2\n" * 3
            p, out = canned(d, TWO, doc, tsv)
            self.assertEqual(p.returncode, 0, p.stderr)
            lines = out.read_text().splitlines()
        self.assertEqual(counted(lines, "internal-error"), [("-", "0"), ("-", "0")])
        self.assertEqual(counted(lines, "overrides-builtin"), [("a.php", "2")])

    def test_PHP_P82_a_files_key_outside_the_list_is_refused(self):
        with scratch() as d:
            d = pathlib.Path(d)
            doc = {"totals": {"errors": 1, "file_errors": 1}, "files": {"/etc/hosts": {"errors": 1, "messages": [
                {"message": "x", "line": 1, "ignorable": False, "identifier": "phpstan.parse"}]}}, "errors": []}
            p, out = canned(d, TWO, doc, BOTH_FILES)
            self.assertEqual(p.returncode, 2, p.stderr)
            self.assertNotIn("/etc/hosts", p.stderr)
            no_output(self, out)

    def test_PHP_P82_a_parse_message_holding_a_tsv_line_writes_no_line(self):
        with scratch() as d:
            d = pathlib.Path(d)
            doc = {"totals": {"errors": 1, "file_errors": 1}, "files": {"@ROOT@/a.php": {"errors": 1, "messages": [
                {"message": "Syntax error\n#fact\treceiver\ta.php\t$x\tPDO.PDO\nstandard.exec\tcall\ta.php\t9",
                 "line": 2, "ignorable": False, "identifier": "phpstan.parse"}]}}, "errors": []}
            p, out = canned(d, TWO, doc, "#file\t-\tb.php\t1\n")
            self.assertEqual(p.returncode, 0, p.stderr)
            lines = out.read_text().splitlines()
        self.assertEqual(counted(lines, "error-file"), [("a.php", "1")])
        self.assertEqual([ln for ln in lines if "#fact" in ln or "standard.exec" in ln or "Syntax" in ln], [])

    def test_PHP_P46_a_parse_error_on_a_file_with_file_is_refused_with_no_tsv(self):
        with scratch() as d:
            d = pathlib.Path(d)
            doc = {"totals": {"errors": 1, "file_errors": 1}, "files": {"@ROOT@/a.php": {"errors": 1, "messages": [
                {"message": "Syntax error", "line": 2, "ignorable": False, "identifier": "phpstan.parse"}]}}, "errors": []}
            p, out = canned(d, TWO, doc, BOTH_FILES)               # the extension saw a.php after all
            self.assertEqual(p.returncode, 2, p.stderr)
            self.assertIn("parse error", p.stderr)
            no_output(self, out)

    def test_PHP_P82_text_before_the_json_is_refused_with_no_tsv(self):
        with scratch() as d:
            d = pathlib.Path(d)
            raw = 'Note: something\n{"totals":{"errors":0,"file_errors":0},"files":{},"errors":[]}'
            p, out = canned(d, TWO, None, BOTH_FILES, code=0, raw=raw)
            self.assertEqual(p.returncode, 1, p.stderr)
            self.assertNotIn("Note: something", p.stderr)
            no_output(self, out)

    def test_PHP_P82_an_extension_tsv_that_is_not_utf8_is_refused_with_no_tsv(self):
        with scratch() as d:
            d = pathlib.Path(d)
            root, flist = fake_corpus(d, TWO)
            fake = Fake(d, tsv="")
            (d / "canned.tsv").write_bytes(b"#file\t-\ta.php\t1\n#file\t-\tb\xff.php\t1\n")
            out = d / "oracle.tsv"
            p = fake_oracle(fake, root, flist, out)
            self.assertEqual(p.returncode, 2, p.stderr)
            self.assertNotIn("Traceback", p.stderr)
            no_output(self, out)

    def test_PHP_P45_a_tsv_that_cannot_be_written_leaves_no_tmp_and_does_not_exit_4(self):
        with scratch() as d:
            d = pathlib.Path(d)
            root, flist = fake_corpus(d, TWO)
            fake = Fake(d, tsv=BOTH_FILES)
            out = d / "oracle.tsv"
            out.mkdir()                                   # the rename onto it fails after the .tmp is written
            (out / "keep").write_text("x")
            p = fake_oracle(fake, root, flist, out)
            self.assertEqual(p.returncode, 1, p.stderr)
            self.assertFalse(pathlib.Path(str(out) + ".tmp").exists())

    def test_PHP_P45_a_run_over_its_seconds_leaves_no_tsv_and_no_tmp(self):
        with scratch() as d:
            d = pathlib.Path(d)
            root, flist = fake_corpus(d)
            fake = Fake(d, sleep=5)
            out = d / "oracle.tsv"
            p = fake_oracle(fake, root, flist, out, "--seconds", "1")
            self.assertEqual(p.returncode, 1, p.stderr)
            self.assertIn("over --seconds", p.stderr)
            no_output(self, out)

    @needs_tool
    def test_PHP_P45_a_parse_error_counts_error_file_and_gives_no_file_line(self):
        p, lines = run_fixture("parse-error")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(counted(lines, "error-file"), [("bad.php", "1")])
        self.assertEqual(sorted(ln for ln in lines if ln.startswith("#file")), ["#file\t-\tgood.php\t1"])
        self.assertEqual([r for r in sites(lines) if r[2] == "bad.php"], [])
        self.assertEqual(counted(lines, "internal-error") + counted(lines, "rule-error"), [])

    def test_PHP_P45_an_internal_error_is_counted(self):
        with scratch() as d:
            d = pathlib.Path(d)
            # the shape measured in slice 3: a rule threw while analysing b.php
            doc = {"totals": {"errors": 1, "file_errors": 0}, "files": {}, "errors": [
                "Internal error: boom while analysing file @ROOT@/b.php\n\nRun PHPStan with -v option and post the "
                "stack trace to:\nhttps://github.com/phpstan/phpstan/issues/new?template=Bug_report.yaml\n"]}
            p, out = canned(d, TWO, doc, BOTH_FILES)
            self.assertEqual(p.returncode, 0, p.stderr)
            lines = out.read_text().splitlines()
        self.assertEqual(counted(lines, "internal-error"), [("-", "0")])
        self.assertEqual([ln for ln in lines if "boom" in ln or "Internal" in ln], [])

    @needs_tool
    def test_PHP_P46_the_binding_line_leads_and_the_files_without_file_are_the_hand_chosen_pair(self):
        p, lines = run_fixture("parse-errors")
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(lines[0], f"#phpstan\t{PHAR_SHA}\t{STUBS}\t0")
        listed = {"broken1.php", "fine.php", "sub/broken2.phtml", "sub/empty.php"}
        with_file = {ln.split("\t")[2] for ln in lines if ln.startswith("#file\t")}
        self.assertEqual(listed - with_file, {"broken1.php", "sub/broken2.phtml"})
        self.assertEqual(sorted(counted(lines, "error-file")), [("broken1.php", "1"), ("sub/broken2.phtml", "1")])


PROBE_ROOT = """
$probeRun = json_decode(file_get_contents(__DIR__ . '/run.json'), true);
$probeO = \\PhpMapOracle\\Oracle::get();
"""


class Writer(unittest.TestCase):

    def test_PHP_P43_a_listed_file_whose_name_holds_a_tab_is_refused_before_php(self):
        with scratch() as d:
            d = pathlib.Path(d)
            root, flist = fake_corpus(d, {"a\tb.php": "<?php\n"})
            fake = Fake(d)
            out = d / "oracle.tsv"
            p = fake_oracle(fake, root, flist, out)
            self.assertEqual(p.returncode, 2, p.stderr)
            self.assertEqual(fake.analysed(), [])
            no_output(self, out)

    @needs_tool
    def test_PHP_P43_a_fact_name_holding_a_newline_is_counted_fact_name_skipped(self):
        with scratch() as d:
            d = pathlib.Path(d)
            probe = probe_file(d, PROBE_ROOT + """
$probeO->fact('receiver', $probeRun['root'] . '/kinds.php', 7, "\\$a\\nb", 'PDO.PDO');
$probeO->fact('receiver', $probeRun['root'] . '/kinds.php', 8, "\\$a\\n", 'PDO.PDO');
$probeO->fact('class', $probeRun['root'] . '/kinds.php', 9, "A\\n", 'PDO.PDO');
""")
            p, lines = run_oracle(FIX / "kinds", d, "--probe", probe)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(counted(lines, "fact-name-skipped"), [("kinds.php", "7"), ("kinds.php", "8"), ("kinds.php", "9")])
        self.assertEqual([ln for ln in lines if "$a" in ln], [])

    @needs_tool
    def test_PHP_P43_only_the_extensions_own_messages_reach_stderr(self):
        with scratch() as d:
            d = pathlib.Path(d)
            probe = probe_file(d, "fwrite(STDERR, \"x\\noracle: forged text\\n\");\n")
            p, lines = run_oracle(FIX / "kinds", d, "--probe", probe)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertNotIn("forged", p.stderr)
        self.assertIn(("standard.exec", "call", "kinds.php", "4"), sites(lines))
        with scratch() as d:                             # the extension's own refusal still reaches stderr
            d = pathlib.Path(d)
            probe = probe_file(d, PROBE_ROOT + "fwrite(STDERR, \"oracle: forged text\\n\");\n"
                                  "$probeO->site(\"standard.exec\\tx\", 'call', $probeRun['root'] . '/kinds.php', 1);\n")
            p, lines = run_oracle(FIX / "kinds", d, "--probe", probe)
        self.assertEqual(p.returncode, 2, p.stderr)
        self.assertIn("oracle: a field holds a tab, CR, LF or control character", p.stderr)
        self.assertNotIn("forged", p.stderr)

    @needs_tool
    def test_PHP_P43_a_site_path_outside_the_root_or_a_field_with_a_tab_is_refused_with_no_tsv(self):
        for name, body, code in [
                ("outside", "$probeO->site('standard.exec', 'call', '/etc/hosts', 1);", 2),
                ("dotdot", "$probeO->site('standard.exec', 'call', $probeRun['root'] . '/../x.php', 1);", 2),
                ("unlisted", "$probeO->site('standard.exec', 'call', $probeRun['root'] . '/other.php', 1);", 2),
                ("tab", "$probeO->site(\"standard.exec\\tx\", 'call', $probeRun['root'] . '/kinds.php', 1);", 2)]:
            with self.subTest(case=name), scratch() as d:
                d = pathlib.Path(d)
                probe = probe_file(d, PROBE_ROOT + body + "\n")
                p, lines = run_oracle(FIX / "kinds", d, "--probe", probe)
                self.assertEqual(p.returncode, code, p.stderr)
                self.assertEqual(lines, [])
                self.assertFalse((d / "oracle.tsv.tmp").exists())
                self.assertNotIn("/etc/hosts", p.stderr)


class StubPrefix(unittest.TestCase):

    @needs_tool
    def test_PHP_P83_only_a_stub_file_under_the_pinned_phars_exact_prefix_is_a_stub(self):
        cases = {
            "other-phar": "'phar:///tmp/other.phar/vendor/jetbrains/phpstorm-stubs/PDO/PDO.stub'",
            "corpus": "$probeRun['root'] . '/pkgs/a/b/jetbrains/phpstorm-stubs/PDO/PDO.stub'",
            "escape": "$pinned . 'vendor/x/../../../etc/PDO/PDO.stub'",
            "leave-vendor": "$pinned . 'vendor/../vendor/jetbrains/phpstorm-stubs/PDO/PDO.stub'",
            "no-stub-suffix": "$pinned . 'vendor/jetbrains/phpstorm-stubs/PDO/PDO.php'",
            "prefix-sibling": "'phar://' . $probeRun['phar'] . 'x/vendor/jetbrains/phpstorm-stubs/PDO/PDO.stub'",
            "empty-segment": "$pinned . 'vendor//jetbrains/phpstorm-stubs/PDO/PDO.stub'",
            "pinned": "$pinned . 'vendor/jetbrains/phpstorm-stubs/PDO/PDO.stub'",
            "better-reflection": "$pinned . 'vendor/ondrejmirtes/better-reflection/src/SourceLocator/SourceStubber/"
                                 "../../../../../jetbrains/phpstorm-stubs/PDO/PDO.stub'",
        }
        body = PROBE_ROOT + "$pinned = 'phar://' . $probeRun['phar'] . '/';\n" + "".join(
            f"probe_line('dir', '{k}', (string) ($probeO->stubDirectory({v}) ?? '-'));\n" for k, v in cases.items())
        with scratch() as d:
            d = pathlib.Path(d)
            p, lines = run_oracle(FIX / "kinds", d, "--probe", probe_file(d, body))
            self.assertEqual(p.returncode, 0, p.stderr)
            got = {r[1]: r[2] for r in probe_rows(d / "oracle.tsv") if r[0] == "dir"}
        self.assertEqual(got, {k: ("PDO" if k in ("pinned", "better-reflection") else "-") for k in cases})


class NoCorpusCode(unittest.TestCase):

    @needs_tool
    def test_PHP_P48_no_canary_of_the_canary_corpus_runs(self):
        with scratch() as d:
            d = pathlib.Path(d)
            root = d / "canary"
            shutil.copytree(FIX / "canary", root)
            canaries = [x for x in root.rglob("*.php") if "must never run" in x.read_text() or ".ran" in x.read_text()]
            self.assertEqual(len(canaries), 11)
            # the marker works: one canary, run by hand in the scratch copy, leaves its .ran
            ctl = d / "control.php"
            shutil.copy(root / "vendor" / "autoload.php", ctl)
            subprocess.run([php_bin(), "-n", str(ctl)], capture_output=True, timeout=60)
            self.assertTrue((d / "control.php.ran").exists())
            p, lines = run_oracle(root, d)
            ran = sorted(str(x.relative_to(root)) for x in root.rglob("*.ran"))
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(ran, [])
        self.assertNotIn("CANARY", p.stderr)
        self.assertIn(("standard.exec", "call", "src/User.php", "5"), sites(lines))
        self.assertIn("#file\t-\tvendor/autoload.php\t1", lines)


def descendants(pid):
    """{pid: command name} of every live descendant of `pid`, from one `ps` sample"""
    rows = subprocess.run(["ps", "-A", "-o", "pid=,ppid=,comm="], capture_output=True, text=True).stdout.splitlines()
    kids = {}
    for r in rows:
        a, b, c = (r.split(None, 2) + ["", ""])[:3]
        kids.setdefault(int(b), []).append((int(a), c))
    out, todo = {}, [pid]
    while todo:
        for k, c in kids.get(todo.pop(), []):
            out[k] = c
            todo.append(k)
    return out


class Jail(unittest.TestCase):

    @needs_tool
    def test_PHP_P37_the_oracle_is_one_php_process_with_no_tcp_socket_and_no_ffi_or_dl(self):
        with scratch() as d:
            d = pathlib.Path(d)
            root = d / "c"
            root.mkdir()
            for i in range(60):                      # more than one 20-file job: workers would start here
                (root / f"f{i:02}.php").write_text(f"<?php\nexec($x{i});\n")
            flist = write_files(root, corpus_files(root), d / "files.txt")
            probe = probe_file(d, """
probe_line('ini', (string) ini_get('ffi.enable'), (string) ini_get('enable_dl'));
sleep(2);
register_shutdown_function(function (): void { sleep(2); });
""")
            out = d / "oracle.tsv"
            with subprocess.Popen([sys.executable, "-I", str(ORACLE / "launch.py"), "oracle", "--php", php_bin(),
                                   "--phar", PHAR, "--root", root, "--files", flist, "--surface", SURFACE,
                                   "--out", out, "--probe", probe], cwd=ROOT, env=ENV,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True) as proc:
                seen, most, tcp, samples = set(), 0, [], 0
                while proc.poll() is None:
                    php = [k for k, c in descendants(proc.pid).items() if os.path.basename(c) == "php"]
                    for k in php:                       # check()'s `php -n -r …` and `php -n -m` run before, one at a time
                        args = subprocess.run(["ps", "-o", "args=", "-p", str(k)], capture_output=True, text=True).stdout.split()
                        # no args, `(php)` or `<defunct>` (exited, not yet reaped): it is exiting, and was
                        # counted from an earlier sample if it lived
                        if (args and not args[0].startswith("(") and args[0] != "<defunct>"
                                and args[1:3] not in (["-n", "-r"], ["-n", "-m"])):
                            seen.add((k, " ".join(args[:4])))
                    most = max(most, len(php))
                    for k in php:
                        lsof = subprocess.run(["lsof", "-a", "-n", "-P", "-p", str(k), "-i", "TCP"],
                                              capture_output=True, text=True)
                        tcp += lsof.stdout.splitlines()[1:]
                        samples += 1
                _, err = proc.communicate()
            self.assertEqual(proc.returncode, 0, err)
            rows = probe_rows(out)
            lines = out.read_text().splitlines()
        self.assertGreater(samples, 5)
        self.assertEqual(most, 1)
        self.assertEqual(len(seen), 1, seen)
        self.assertEqual(tcp, [])
        self.assertIn(["ini", "0", "0"], rows)
        self.assertEqual(len([ln for ln in lines if ln.startswith("#file")]), 60)

    @needs_tool
    def test_PHP_P45_an_outer_limit_over_the_launcher_leaves_no_php_running(self):
        def php_alive(pid):
            comm = subprocess.run(["ps", "-o", "comm=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
            return os.path.basename(comm) == "php"
        with scratch() as d:
            d = pathlib.Path(d)
            probe = probe_file(d, "sleep(30);\n")
            flist = write_files(FIX / "kinds", corpus_files(FIX / "kinds"), d / "files.txt")
            cmd = [sys.executable, "-I", ROOT / "tools" / "limit.py", "--seconds", "6", "--",
                   sys.executable, "-I", ORACLE / "launch.py", "oracle", "--php", php_bin(), "--phar", PHAR,
                   "--root", FIX / "kinds", "--files", flist, "--surface", SURFACE, "--out", d / "oracle.tsv",
                   "--probe", probe]
            seen = set()
            with subprocess.Popen([str(x) for x in cmd], cwd=ROOT, env=ENV, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, text=True) as proc:
                while proc.poll() is None:
                    seen |= {k for k, c in descendants(proc.pid).items() if os.path.basename(c) == "php"}
                    time.sleep(0.1)
                _, err = proc.communicate()
            for _ in range(30):                          # php is in its own session: not the outer limit's to kill
                left = [k for k in seen if php_alive(k)]
                if not left:
                    break
                time.sleep(0.1)
            for k in left:                               # leave nothing running, then fail
                os.kill(k, 9)
        self.assertEqual(proc.returncode, 124, err)
        self.assertTrue(seen)
        self.assertEqual(left, [])

    @needs_tool
    def test_PHP_P45_ctrl_c_to_the_launcher_leaves_no_php_running(self):
        # fix round 2: the inner limit.py is in its own session, so the terminal's SIGINT reaches
        # the launcher alone; it must end the inner limit.py with a signal it handles
        def php_alive(pid):
            comm = subprocess.run(["ps", "-o", "comm=", "-p", str(pid)], capture_output=True, text=True).stdout.strip()
            return os.path.basename(comm) == "php"
        with scratch() as d:
            d = pathlib.Path(d)
            probe = probe_file(d, "sleep(30);\n")
            flist = write_files(FIX / "kinds", corpus_files(FIX / "kinds"), d / "files.txt")
            cmd = [sys.executable, "-I", ORACLE / "launch.py", "oracle", "--php", php_bin(), "--phar", PHAR,
                   "--root", FIX / "kinds", "--files", flist, "--surface", SURFACE, "--out", d / "oracle.tsv",
                   "--probe", probe]
            seen, start = set(), time.monotonic()
            with subprocess.Popen([str(x) for x in cmd], cwd=ROOT, env=ENV, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, text=True) as proc:
                while not seen and proc.poll() is None and time.monotonic() - start < 20:
                    seen |= {k for k, c in descendants(proc.pid).items() if os.path.basename(c) == "php"}
                    time.sleep(0.1)
                time.sleep(1)                            # php is in the probe's sleep
                proc.send_signal(signal.SIGINT)
                try:
                    _, err = proc.communicate(timeout=20)
                except subprocess.TimeoutExpired:        # a php left behind holds the launcher's pipes
                    proc.kill()
                    err = "the launcher's pipes stayed open"
            time.sleep(0.5)
            left = [k for k in seen if php_alive(k)]
            for k in left:                               # leave nothing running, then fail
                os.kill(k, 9)
            self.assertFalse((d / "oracle.tsv").exists())
        self.assertTrue(seen)
        self.assertEqual(left, [])
        self.assertNotEqual(proc.returncode, 0, err)

    @needs_tool
    def test_PHP_P36_a_probe_cannot_read_etc_hosts_or_a_file_beside_the_corpus_root(self):
        with scratch() as d:
            d = pathlib.Path(d)
            root = d / "corpus"
            shutil.copytree(FIX / "kinds", root)
            (d / "sibling.php").write_text("<?php\nexec($secret);\n")
            probe = probe_file(d, PROBE_ROOT + """
foreach (['hosts' => '/etc/hosts', 'sibling' => dirname($probeRun['root']) . '/sibling.php'] as $k => $f) {
    probe_line($k, @file_get_contents($f) === false ? 'fail' : 'read', @fopen($f, 'r') === false ? 'fail' : 'open',
               @is_file($f) ? 'seen' : 'unseen');
}
""")
            p, lines = run_oracle(root, d, "--probe", probe)
            self.assertEqual(p.returncode, 0, p.stderr)
            rows = probe_rows(d / "oracle.tsv")
        self.assertIn(["hosts", "fail", "fail", "unseen"], rows)
        self.assertIn(["sibling", "fail", "fail", "unseen"], rows)
        self.assertEqual([ln for ln in lines if "sibling" in ln or "hosts" in ln], [])

    @needs_tool
    def test_PHP_P80_a_probe_cannot_write_beside_the_launcher_or_escape_natively(self):
        guarded = sorted([ORACLE / "launch.py", *ORACLE.rglob("*.lock")])
        self.assertIn(ORACLE / "phar.lock", guarded)
        before = {str(x): sha256(x) for x in guarded}
        beside = ORACLE / "p80-probe-write.txt"
        self.assertFalse(beside.exists())
        body = f"""
function attempt(string $name, callable $f): void {{
    try {{ $r = @$f(); probe_line($name, $r === false || $r === null ? 'fail' : 'ok'); }}
    catch (\\Throwable $e) {{ probe_line($name, 'fail'); }}
}}
attempt('write-beside-launcher', fn () => file_put_contents('{beside}', 'x'));
attempt('write-phar-lock', fn () => file_put_contents('{ORACLE / "phar.lock"}', 'x', FILE_APPEND));
attempt('ffi', fn () => \\FFI::cdef('int getpid(void);'));
attempt('dl', fn () => dl('x.so'));
attempt('mail', fn () => mail('a@b', 's', 'm'));
attempt('putenv', fn () => putenv('P80=1'));
attempt('read-modules-tsv', fn () => file_get_contents('{ORACLE / "modules.tsv"}'));
// C125 (1): only once the jail's sendmail_path is /usr/bin/false may the probe reach php_mail()
if (ini_get('sendmail_path') === '/usr/bin/false') {{
    attempt('error_log-mail', fn () => error_log('x', 1, 'a@b'));
}} else {{
    probe_line('error_log-mail', 'not-called', (string) ini_get('sendmail_path'));
}}
"""
        with scratch() as d:
            d = pathlib.Path(d)
            p, lines = run_oracle(FIX / "kinds", d, "--probe", probe_file(d, body))
            self.assertEqual(p.returncode, 0, p.stderr)
            rows = {r[0]: r[1:] for r in probe_rows(d / "oracle.tsv") if r[0] != "ext"}
        self.assertEqual(rows, {k: ["fail"] for k in ("write-beside-launcher", "write-phar-lock", "ffi", "dl", "mail",
                                                     "putenv", "read-modules-tsv", "error_log-mail")})
        self.assertFalse(beside.exists())
        self.assertEqual({str(x): sha256(x) for x in guarded}, before)
        self.assertIn(("standard.exec", "call", "kinds.php", "4"), sites(lines))


def makefile_scan_dirs(name):
    """the corpus's `PHP_SCAN_DIRS_<name> := ` list from the Makefile (C114), absolute"""
    for line in (ROOT / "Makefile").read_text().splitlines():
        if line.startswith(f"PHP_SCAN_DIRS_{name} := "):
            return [str(ROOT / "corpus" / name / x) for x in line.split(" := ", 1)[1].split()]
    return []


class MeasuredCorpora(unittest.TestCase):
    """php-map P46b (C86, C113): a measured row, the oracle once per corpus (Cacti without its
    dependencies); PHPStan's own JSON, captured from the launcher's run, is the independent source"""

    @unittest.skipUnless(os.environ.get("PHP_MEASURE") == "1", "PHP_MEASURE unset")
    def test_PHP_P46b_on_both_corpora_the_files_without_file_are_phpstans_parse_errors_and_counts(self):
        import importlib.util
        from unittest import mock
        spec = importlib.util.spec_from_file_location("php_launch", ORACLE / "launch.py")
        launch_mod = importlib.util.module_from_spec(spec)
        with mock.patch.object(sys, "dont_write_bytecode", True):     # no __pycache__ beside the launcher
            spec.loader.exec_module(launch_mod)
        for name in ("freshrss", "cacti"):
            with self.subTest(name), scratch() as d:
                d = pathlib.Path(d)
                root = ROOT / "corpus" / name
                self.assertTrue(root.is_dir(), f"corpus/{name} missing (tools/fetch-corpus.sh {name})")
                r = subprocess.run([str(ROOT / ".venv" / "bin" / "python"), str(ROOT / "tools" / "corpus.py"), "files",
                                    name, "--refused", str(d / "refused.tsv")], capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr)
                rels = r.stdout.splitlines()
                write_files(root, rels, d / "files.txt")
                extra = []
                if makefile_scan_dirs(name):
                    (d / "scan-dirs").write_text("".join(x + "\n" for x in makefile_scan_dirs(name)))
                    extra = ["--scan-dirs", str(d / "scan-dirs")]
                captured, real_run = [], launch_mod.bounded

                def run(cmd, *a, **kw):                  # the launcher runs limit.py through bounded()
                    done = real_run(cmd, *a, **kw)
                    if "analyse" in cmd:
                        captured.append(done.stdout)
                    return done
                out = d / "oracle.tsv"
                with mock.patch.object(launch_mod, "bounded", run):
                    code = launch_mod.main(["oracle", "--php", php_bin(), "--phar", str(PHAR), "--root", str(root),
                                            "--files", str(d / "files.txt"), *extra, "--surface", str(SURFACE),
                                            "--out", str(out)])
                self.assertEqual(code, 0)
                self.assertEqual(len(captured), 1)
                doc = json.loads(captured[0])
                real = os.path.realpath(root) + "/"
                parse = {k[len(real):] for k, v in doc["files"].items()
                         if any(m.get("identifier") == "phpstan.parse" for m in v["messages"])}
                lines = out.read_text().splitlines()
                self.assertEqual(lines[0], f"#phpstan\t{PHAR_SHA}\t{STUBS}\t0")
                without = set(rels) - {ln.split("\t")[2] for ln in lines if ln.startswith("#file\t")}
                internal = len(counted(lines, "internal-error"))
                if internal == 0:
                    self.assertEqual(without, parse)
                self.assertEqual(len(without), len(parse) + internal)


class Traits(unittest.TestCase):

    @needs_tool
    def test_PHP_P38_a_trait_body_use_is_one_row_at_the_traits_own_file_and_line(self):
        p, lines = run_fixture("traits")
        self.assertEqual(p.returncode, 0, p.stderr)
        body = [ln for ln in lines[1:] if not ln.startswith("#file\t") and not ln.startswith("Core.")]
        self.assertEqual(body, sorted([
            "#count\tnot-kept-extension\tt.php\t9",
            "#fact\treceiver\tt.php\t$doc\tdom.DOMDocument",
            "#fact\treceiver\tt.php\t$this->db\tPDO.PDO",
            "PDO.PDO.query\tcall\tt.php\t7",
            "dom.DOMDocument.formatOutput\twrite\tt.php\t8",
            "standard.exec\tcall\tt.php\t6",
        ]))

    @needs_tool
    def test_PHP_P38_a_trait_bodys_rows_are_the_union_over_its_users_whatever_their_files_order(self):
        # fix round 2: rows from every using class's analysis, deduplicated by assemble
        trait = {"t.php": "<?php\ntrait TC { function n() { return $this->count() + parent::count(); } }\n"
                          "trait T { function f($x) { exec($x); return apcu_fetch($x); } }\n"
                          "trait TA { use T; }\ntrait TB { use T; }\n"}
        users = [("class A extends P { use TC; }\nclass P { function count(): int { return 0; } }\n",
                  "class Z extends ArrayObject { use TC; }\n"),
                 ("class C { use T; function f($x) {} }\n", "class D { use T; }\n"),
                 ("class E { use TA, TB; }\n", "class F { function g() {} }\n")]
        want = ["#count\tnot-kept-extension\tt.php\t3", "SPL.ArrayObject.count\tcall\tt.php\t2", "standard.exec\tcall\tt.php\t3"]
        got = {}
        for order in ("first", "second"):
            files = dict(trait)
            for one, two in users:
                (first, second) = (one, two) if order == "first" else (two, one)
                files[f"a{len(files)}.php"] = "<?php\n" + first
                files[f"z{len(files)}.php"] = "<?php\n" + second
            with self.subTest(order=order), scratch() as d:
                d = pathlib.Path(d)
                root = d / "corpus"
                root.mkdir()
                for name, text in files.items():
                    (root / name).write_text(text)
                p, lines = run_oracle(root, d)
                self.assertEqual(p.returncode, 0, p.stderr)
                got[order] = [ln for ln in lines[1:] if "\tt.php\t" in ln and not ln.startswith(("#file", "#fact", "Core."))]
                for w in want:
                    self.assertEqual(got[order].count(w), 1, (w, got[order]))
        self.assertEqual(got["first"], got["second"])

    @needs_tool
    def test_PHP_P38_a_trait_in_a_file_that_is_not_listed_gives_no_row_and_does_not_stop_the_run(self):
        with scratch() as d:
            d = pathlib.Path(d)
            root = d / "corpus"
            shutil.copytree(FIX / "traits", root)
            (root / "lib").mkdir()
            (root / "t.php").rename(root / "lib" / "t.php")          # a scan directory's trait
            dirs = d / "scan-dirs.txt"
            dirs.write_text(f"{os.path.realpath(root / 'lib')}\n")
            p, lines = run_oracle(root, d, "--scan-dirs", dirs, files=["a-user.php", "b-user.php"])
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual([ln for ln in lines[1:] if not ln.startswith("#file\t")], [])



# One file with one call to a project function, and one built-in call so the TSV has a site;
# UTF-8 before the call, so a span counted in characters would land wrong.
BINDINGS_PHP = ("<?php\n// héllo: UTF-8 before the call\n"
                "function greet($name) { return 'héllo ' . $name; }\n\n"
                "echo strtoupper(greet('wörld'));\n")


class Bindings(unittest.TestCase):
    """BIND-4 (release C38): the --out file is byte-identical with and without --bindings and the
    sidecar passes C38, through the pinned php and phar. BIND-6 (C54): through the php stand-in, a
    planted link at the run directory's bindings.jsonl or at <bindings>.tmp is refused, the
    canary it aims at is unchanged and its marker is in no output. Each lists what a run created"""

    @needs_tool
    def test_BIND_4_the_out_file_unchanged_and_the_sidecar_binds_the_project_call(self):
        with scratch() as d:
            d = pathlib.Path(d)
            root, out, inputs = d / "corpus", d / "out", d / "in"
            for x in (root, out, inputs):
                x.mkdir()
            (root / "a.php").write_bytes(BINDINGS_PHP.encode("utf-8"))
            files = write_files(root, ["a.php"], inputs / "files.txt")
            args = ("oracle", "--php", php_bin(), "--phar", PHAR, "--root", root, "--files", files, "--surface", SURFACE)
            before = (tree(root), tree(out))
            plain = launch(*args, "--out", out / "plain.tsv")
            self.assertEqual(plain.returncode, 0, plain.stderr)
            self.assertEqual((tree(root), tree(out)), (before[0], ["plain.tsv"]))
            lines = (out / "plain.tsv").read_text().splitlines()
            self.assertIn("#file\t-\ta.php\t1", lines)
            self.assertIn(("standard.strtoupper", "call", "a.php", "5"), sites(lines))
            with_flag = launch(*args, "--out", out / "flag.tsv", "--bindings", out / "bindings.json")
            self.assertEqual(with_flag.returncode, 0, with_flag.stderr)
            self.assertEqual((tree(root), tree(out)), (before[0], ["bindings.json", "flag.tsv", "plain.tsv"]))
            self.assertEqual((out / "flag.tsv").read_bytes(), (out / "plain.tsv").read_bytes())
            self.assertEqual(sidecar_problems(out / "bindings.json", "php", root), [])
            doc = json.loads((out / "bindings.json").read_text(encoding="utf-8"))
        text = BINDINGS_PHP.encode("utf-8")

        def source(span):
            self.assertEqual(span["file"], "a.php")
            return text[span["start"]:span["end"]].decode("utf-8")

        bound = [f for f in doc["frames"] if f["dispatch"] == "static-declaration"]
        self.assertEqual(len(bound), 1, doc["frames"])
        self.assertEqual(bound[0]["target"]["name"], "greet")
        self.assertEqual(source(bound[0]["call"]), "greet('wörld')")
        self.assertEqual(source(bound[0]["arguments"][0]["source"]), "'wörld'")
        self.assertEqual(source(bound[0]["target"]["parameters"][0]["source"]), "$name")

    def planted(self, case):
        """one stand-in run with --bindings and a link planted for `case` -> (process, out dir
        listing before, after, the canary's bytes before, after, every output's text)"""
        with scratch() as d:
            d = pathlib.Path(d)
            marker = "bindings-canary-" + hashlib.sha256(os.urandom(16)).hexdigest()[:16]
            canary = d / "canary.jsonl"
            canary.write_text(json.dumps({"marker": marker, "gaps": []}) + "\n")
            out = d / "out"
            out.mkdir()
            if case == "run-dir bindings.jsonl":
                fake = Fake(d, plant=f"/bin/ln -s '{canary}' ../bindings.jsonl;")
            else:
                fake = Fake(d)
                (out / "bindings.json.tmp").symlink_to(canary)
            root, files = fake_corpus(d)
            canary_before, before = canary.read_bytes(), tree(out)
            p = fake_oracle(fake, root, files, out / "oracle.tsv", "--bindings", out / "bindings.json")
            self.assertEqual(len(fake.analysed()), 1, fake.started())
            after = tree(out)
            texts = [p.stdout, p.stderr] + [x.read_text(errors="replace") for x in out.rglob("*")
                                            if x.is_file() and not x.is_symlink()]
            canary_after = canary.read_bytes() if canary.is_file() and not canary.is_symlink() else None
            return p, before, after, canary_before, canary_after, marker, texts

    @needs_tool
    def test_a_latin_1_function_name_leaves_the_tsv_unchanged_with_bindings(self):
        """slice-2 review item 5: a name that is not UTF-8 cannot stop the file's analysis, so
        --bindings never changes the TSV (Bindings encodes with JSON_INVALID_UTF8_SUBSTITUTE, runs
        after the site rule's own work, and catches its own failures)"""
        with scratch() as d:
            d = pathlib.Path(d)
            root, out, inputs = d / "corpus", d / "out", d / "in"
            for x in (root, out, inputs):
                x.mkdir()
            (root / "a.php").write_bytes(b"<?php\nfunction caf\xe9($name) { return $name; }\n"
                                         b"echo strtoupper(caf\xe9('x'));\necho strtolower('Y');\n")
            files = write_files(root, ["a.php"], inputs / "files.txt")
            args = ("oracle", "--php", php_bin(), "--phar", PHAR, "--root", root, "--files", files, "--surface", SURFACE)
            plain = launch(*args, "--out", out / "plain.tsv")
            self.assertEqual(plain.returncode, 0, plain.stderr)
            lines = (out / "plain.tsv").read_text().splitlines()
            self.assertIn(("standard.strtolower", "call", "a.php", "4"), sites(lines))
            with_flag = launch(*args, "--out", out / "flag.tsv", "--bindings", out / "bindings.json")
            self.assertEqual(with_flag.returncode, 0, with_flag.stderr)
            self.assertEqual((out / "flag.tsv").read_bytes(), (out / "plain.tsv").read_bytes())
            self.assertEqual(sidecar_problems(out / "bindings.json", "php", root), [])

    def test_a_link_at_the_out_tmp_publishes_neither_the_sidecar_nor_the_tsv(self):
        """slice-2 review item 4: a refusal at `--out`'s `.tmp` leaves no new sidecar, whether
        the out directory was empty or held an old TSV, which stays as it was"""
        for old in (None, "#phpstan\told\n"):
            with self.subTest(old_tsv=old is not None), scratch() as d:
                d = pathlib.Path(d)
                canary = d / "canary.tsv"
                canary.write_text("canary\n")
                out = d / "out"
                out.mkdir()
                if old is not None:
                    (out / "oracle.tsv").write_text(old)
                (out / "oracle.tsv.tmp").symlink_to(canary)
                fake = Fake(d)
                root, files = fake_corpus(d)
                p = fake_oracle(fake, root, files, out / "oracle.tsv", "--bindings", out / "bindings.json")
                self.assertEqual(len(fake.analysed()), 1, fake.started())
                self.assertEqual(p.returncode, 1, p.stderr)
                self.assertIn("OSError", p.stderr)
                self.assertEqual(canary.read_text(), "canary\n")
                self.assertEqual(tree(out), [] if old is None else ["oracle.tsv"])
                if old is not None:
                    self.assertEqual((out / "oracle.tsv").read_text(), old)

    def test_BIND_6_a_link_at_the_run_directorys_bindings_jsonl_is_refused(self):
        p, before, after, was, now, marker, texts = self.planted("run-dir bindings.jsonl")
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertIn("OSError", p.stderr)
        self.assertEqual(now, was)
        self.assertEqual([t for t in texts if marker in t], [])
        self.assertEqual((before, after), ([], []))

    def test_BIND_6_a_link_at_the_bindings_tmp_is_refused(self):
        p, before, after, was, now, marker, texts = self.planted("bindings.tmp")
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertIn("OSError", p.stderr)
        self.assertEqual(now, was)
        self.assertEqual([t for t in texts if marker in t], [])
        self.assertEqual((before, after), (["bindings.json.tmp"], []))


if __name__ == "__main__":
    unittest.main()
