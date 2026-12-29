"""
The Makefile's PHP wiring (php-map 03 `Makefile`, Test plan P72, P74; C29, C35, C37, C51, C73,
C87, C94, C114, C118).

P72 runs `make -n` with the repository Makefile from a temporary directory that holds a Go, a
Java, a JavaScript and a PHP map (`lang: php`) and a rules directory for each, so the selectors
are read against a PHP map without one being committed there; the printed recipes are read,
never run, but for the recipe's own scan-dirs function, which runs in bash from the repository
root. P74 runs `make regress-php` for real on fixture corpora: the corpus, its corpus.yaml, its
lock and deps tree, and the scratch directory are the test's; PHP_MAPS stays the committed seed
map, and the oracle is the pinned one, or a stub passed as PHP_ORACLE (C94).
"""
import json, os, pathlib, re, shlex, shutil, subprocess, sys, tempfile, time, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
# the nested make must not join an outer make's jobserver or inherit its flags
MAKE_ENV = {k: v for k, v in os.environ.items() if k not in ("MAKEFLAGS", "MFLAGS", "MAKELEVEL")}
RULE_DIRS = ("go", "python", "java", "javascript", "javascript-ext-express", "php", "csharp")


def dry_run(target, cwd, *overrides):
    """`make -n <target>` with the repository Makefile, cwd `cwd` -> stdout"""
    p = subprocess.run(["make", "-n", "-C", str(cwd), "-f", str(ROOT / "Makefile"), target, *overrides],
                       env=MAKE_ENV, capture_output=True, text=True, timeout=120)
    if p.returncode != 0:
        raise AssertionError(f"make -n {target} exited {p.returncode}: {p.stderr}")
    return p.stdout


class Selectors(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = pathlib.Path(cls.tmp.name)
        (d / "maps").mkdir()
        for lang in ("go", "java", "javascript", "php", "csharp"):
            (d / f"maps/{lang}.yaml").write_text(f"lang: {lang}\nentries: []\n")
        for r in RULE_DIRS:
            (d / "rules" / r).mkdir(parents=True)
        (d / "requirements.txt").write_text("")
        old = time.time() - 3600
        os.utime(d / "requirements.txt", (old, old))
        (d / ".venv/bin").mkdir(parents=True)
        (d / ".venv/bin/python").write_text("")
        cls.dir = d
        cls.out = dry_run("regress-php", d)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_PHP_P72_regress_php_runs_the_php_map_only_with_one_scan_and_no_probe(self):
        loops = re.findall(r"for m in ([^;]*); do", self.out)
        self.assertGreater(len(loops), 0, self.out)
        for lp in loops:
            self.assertEqual(lp.split(), ["maps/php.yaml"])
        scans = re.findall(r"tools/scan\.sh (.*?)\)", self.out)
        self.assertEqual(len(scans), 1, self.out)
        args = shlex.split(scans[0])
        self.assertEqual(args[1:-1], ["rules/php"])
        self.assertNotIn("scan-results/$c.overlay.yaml", scans[0])       # E43: never the Go overlay's place
        self.assertTrue(args[-1].endswith("/*.overlay.yaml"), args)
        self.assertEqual(self.out.count("tools/oracle/php/launch.py oracle"), 1, self.out)
        self.assertNotIn("--probe", self.out)                                # C94
        # C118: the two measured lines
        self.assertIn('echo "  oracle s: ', self.out)
        self.assertIn('echo "  scan s: ', self.out)

    def test_PHP_P72_regress_runs_regress_php_and_the_go_scan_takes_no_php_rules(self):
        out = dry_run("regress", self.dir)
        # csharp-map S68: regress-csharp's launcher is its own, so the PHP count names PHP's
        self.assertEqual(out.count("tools/oracle/php/launch.py oracle"), 1, out)
        scans = re.findall(r"tools/scan\.sh (.*?)\)", out)
        go = [s for s in scans if s.endswith(" scan-results/$c.overlay.yaml")]
        self.assertEqual(len(go), 1, scans)
        self.assertEqual([a for a in shlex.split(go[0]) if a.startswith("rules/php")], [])
        self.assertEqual(len([s for s in scans if " rules/php " in f" {s} "]), 1, scans)

    def test_CS_S68_regress_runs_regress_csharp_with_one_scan_of_its_rules_and_overlay_and_no_go_scan_takes_them(self):
        out = dry_run("regress", self.dir)
        self.assertEqual(out.count("tools/oracle/csharp/launch.py oracle"), 1, out)
        scans = re.findall(r"tools/scan\.sh (.*?)\)", out)
        cs = [s for s in scans if "rules/csharp" in shlex.split(s)]
        self.assertEqual(len(cs), 1, scans)
        self.assertEqual(shlex.split(cs[0]), ["corpus/$c", "rules/csharp", "$d/*.overlay.yaml"])
        go = [s for s in scans if s.endswith(" scan-results/$c.overlay.yaml")]
        self.assertEqual(len(go), 1, scans)
        self.assertEqual([a for a in shlex.split(go[0]) if a.startswith("rules/csharp")], [])
        # the C# scan's limit is scan_limit's, per corpus (express-map C91)
        self.assertRegex(out, r"--seconds \$\(scan_limit \$c\) -- tools/scan\.sh \"corpus/\$c\" rules/csharp ")

    def test_PHP_P72_each_corpus_gets_its_scan_dirs_list(self):
        # C114: the recipe's own definitions and scan_dirs function, run in bash from the root
        out = dry_run("regress-php", ROOT)
        defs = "".join(re.findall(r'(sd_[a-z0-9_]+="[^"]*"; )', out))
        fn = re.search(r"(scan_dirs\(\) \{.*?; \}; )", out, re.S)
        self.assertIsNotNone(fn, out)
        got = {}
        for c in ("freshrss", "cacti"):
            p = subprocess.run(["bash", "-c", f"set -euo pipefail; {defs}{fn.group(1)}scan_dirs {c}"],
                               cwd=ROOT, capture_output=True, text=True, timeout=60)
            self.assertEqual(p.returncode, 0, p.stderr)
            got[c] = p.stdout.splitlines()
        self.assertEqual(got["freshrss"], [f"{ROOT}/corpus/freshrss/lib/{x}"
                                           for x in ("marienfressinaud", "phpgt", "phpmailer", "simplepie")])
        self.assertEqual(got["cacti"], [f"{ROOT}/.php-deps/cacti/pkgs"])

    def test_PHP_C137_cactis_scan_gets_its_own_limit_and_freshrss_scan_seconds(self):
        def limits(*overrides):
            """{corpus: the --seconds the recipe's scan line gives it}, from the printed recipe run in bash"""
            out = dry_run("regress-php", ROOT, *overrides)
            scan = re.search(r"tools/limit\.py --mem-mb \d+ --seconds (\$\([^)]*\)|\S+) -- tools/scan\.sh", out)
            self.assertIsNotNone(scan, "no scan line")
            defs = "".join(re.findall(r'(?<![\w$])(SCAN_SECONDS_[A-Za-z0-9_]+="[^"]*"; )', out))
            fn = re.search(r"(scan_limit\(\) \{.*?\}; )", out, re.S)
            self.assertIsNotNone(fn, "no scan_limit")
            got = {}
            for c in ("freshrss", "cacti"):
                p = subprocess.run(["bash", "-c", f"set -euo pipefail; c={c}; {defs}{fn.group(1)}echo {scan.group(1)}"],
                                   capture_output=True, text=True, timeout=60)
                self.assertEqual(p.returncode, 0, p.stderr)
                got[c] = p.stdout.strip()
            return got

        self.assertEqual(limits(), {"freshrss": "1800", "cacti": "3600"})
        self.assertEqual(limits("SCAN_SECONDS=1234"), {"freshrss": "1234", "cacti": "3600"})
        self.assertEqual(limits("SCAN_SECONDS_cacti=99"), {"freshrss": "1800", "cacti": "99"})

    def test_PHP_P72_php_deps_visits_the_corpora_with_a_lock(self):
        out = dry_run("php-deps", ROOT)
        self.assertEqual(re.findall(r"for c in ([^;]*); do", out)[0].split(), ["freshrss", "cacti"])
        for step in ("check-lock", "fetch", "verify"):
            self.assertIn(f"tools/phpdeps.py {step} ", out)
        self.assertIn('packages verified"', out)
        # the whole fetch runs under tools/limit.py, which also bounds name resolution, the one
        # wait phpdeps's own per-package deadline does not cut (C78 (1))
        (f,) = [l for l in out.splitlines() if "tools/phpdeps.py fetch " in l]
        self.assertRegex(f, r"tools/limit\.py (--mem-mb \S+ )?--seconds [0-9]+ -- \S*python\S* -I tools/phpdeps\.py fetch ")



# ── P74: `make regress-php` on fixture corpora ──────────────────────────────────────────────
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "tools"))
import phpdeps  # noqa: E402
from test_lang_php import ENGINE  # noqa: E402
from test_regress import errors, git  # noqa: E402
from test_surface_php import needs_tool  # noqa: E402

needs_engine = unittest.skipUnless(ENGINE, "needs the pinned engine")
SCRATCH = ROOT / "scan-results"
PHAR_SHA = "4b3ed7850a20b092331bd1040e4f54a1d3c0559b4cf006431073997ebcb4324b"
STUBS = "f690ff36686b88114a0192df2b08c74768b5eafb"
REAL_GIT = shutil.which("git")

# A connection made in one function and used in another: the oracle types `$db`, the map
# cannot (no type written or constructed in `run`). Sites, worked from the text: line 4
# `new PDO` (PDO.PDO, printed as a call), line 10 `$db->query` (PDO.PDO.query) and `$_GET`
# (superglobals.$_GET, a read). The seed map reaches `new PDO` (its class form) and `$_GET`
# -> 2/3; the oracle's receiver fact for `$db` gives the overlay `$db->query` -> 3/3.
# source-sink: `run` has a source alone with the map (0); with the overlay, `$_GET` and the
# query (1). `conn` has a sink and no source.
APP_PHP = """\
<?php
function conn(): PDO
{
    return new PDO('sqlite::memory:');
}

function run(): void
{
    $db = conn();
    $db->query($_GET['q']);
}
"""
# the oracle's TSV for APP_PHP, as a stub oracle writes it (the deps-lock cases)
APP_TSV = (f"#phpstan\t{PHAR_SHA}\t{STUBS}\t0\n#fact\treceiver\tsrc/app.php\t$db\tPDO.PDO\n#file\t-\tsrc/app.php\t1\n"
           "PDO.PDO\tcall\tsrc/app.php\t4\nPDO.PDO.query\tcall\tsrc/app.php\t10\nsuperglobals.$_GET\tref\tsrc/app.php\t10\n")
LOCK = ("doctrine/lexer\t3.0.1\thttps://api.github.com/repos/doctrine/lexer/zipball/"
        "31ad66abc0fc9e1a1f2d9bc6a42668d2fbbcd6dd\t" + "ab" * 32 + "\n")
# a stub PHP_ORACLE (C94): logs, copies its --scan-dirs list out, does what $STUB_DO says,
# writes $STUB_TSV to --out and exits 0
STUB = """\
import os, shutil, sys
a = sys.argv[1:]
log = os.environ["STUB_LOG"]
root = a[a.index("--root") + 1]
if "--scan-dirs" in a:
    shutil.copyfile(a[a.index("--scan-dirs") + 1], log + ".scan-dirs")
do = os.environ.get("STUB_DO", "")
if do:
    with open(os.path.join(root, ".git", do), "a") as f:
        f.write("\\n[core]\\n\\tfsmonitor = /tmp/x\\n" if do == "config" else "/tmp/elsewhere\\n")
with open(log, "a") as f:
    f.write("oracle wrote\\n")
shutil.copyfile(os.environ["STUB_TSV"], a[a.index("--out") + 1])
"""


@needs_engine
class RegressPhp(unittest.TestCase):

    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.tmp = pathlib.Path(self._td.name).resolve()
        self.name = f"tph-{self._testMethodName[13:25].replace('_', '-').lower().strip('-')}-{os.getpid()}"
        self.cdir, self.deps, self.locks = self.tmp / "corpus", self.tmp / "deps", self.tmp / "locks"
        self.scratch = self.tmp / "scratch"
        for d in (self.cdir, self.locks, self.deps):
            d.mkdir(parents=True)
        self.log = self.tmp / "log"
        self.log.write_text("")
        bin_ = self.tmp / "bin"
        bin_.mkdir()
        (bin_ / "git").write_text(f"#!/bin/sh\necho \"git $*\" >> '{self.log}'\nexec '{REAL_GIT}' \"$@\"\n")
        (bin_ / "git").chmod(0o755)
        self.path = f"{bin_}:{os.environ['PATH']}"

    def tearDown(self):
        for p in SCRATCH.glob(self.name + ".*"):
            p.unlink()
        self._td.cleanup()

    def corpus(self, files, lock=False):
        r = self.cdir / self.name
        for rel, text in files.items():
            (r / rel).parent.mkdir(parents=True, exist_ok=True)
            (r / rel).write_text(text)
        git(r, "init", "--quiet")
        git(r, "add", "-A")
        git(r, "commit", "--quiet", "-m", "pin")
        self.config = self.tmp / "corpus.yaml"
        self.config.write_text(f'corpora:\n  - name: "{self.name}"\n'
                               f'    repo: "https://example.invalid/{self.name}"\n'
                               f'    commit: "{git(r, "rev-parse", "HEAD")}"\n'
                               f'    langs: ["php"]\n')
        if lock:
            lk = self.locks / f"{self.name}.lock"
            lk.write_text(LOCK)
            pkg = self.deps / self.name / "pkgs/doctrine/lexer/src"
            pkg.mkdir(parents=True)
            (pkg / "Lexer.php").write_text("<?php\nclass Lexer {}\n")
            phpdeps._write_manifest(str(self.deps / self.name), phpdeps.parse_lock(str(lk)))
        return r

    def stub(self, do=""):
        """the stub oracle as PHP_ORACLE, writing APP_TSV"""
        (self.tmp / "stub.py").write_text(STUB)
        (self.tmp / "app.tsv").write_text(APP_TSV)
        self.env = {"STUB_LOG": str(self.log), "STUB_TSV": str(self.tmp / "app.tsv"), "STUB_DO": do}
        return f"PHP_ORACLE={sys.executable} -I {self.tmp / 'stub.py'}"

    def make(self, *overrides, env=None):
        argv = ["make", "-C", str(ROOT), "regress-php", f"CORPUS_YAML={self.config}", f"CORPUS_DIR={self.cdir}",
                f"PHP_CORPORA={self.name}", f"PHP_DEPS={self.deps}", f"PHP_LOCKS={self.locks}",
                f"PHP_SCRATCH={self.scratch}", *overrides]
        e = dict(MAKE_ENV, PATH=self.path, **getattr(self, "env", {}), **(env or {}))
        return subprocess.run(argv, env=e, capture_output=True, text=True, timeout=900)

    @needs_tool
    def test_PHP_P74_regress_php_prints_both_totals_the_floor_timings_and_source_sink(self):
        self.corpus({"src/app.php": APP_PHP})
        r = self.make()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(errors(r.stderr), [], r.stderr)
        out = r.stdout.splitlines()
        self.assertEqual(out[0], f"== {self.name}")
        (ta,) = [l for l in out if l.startswith("    map      TOTAL ")]
        (tb,) = [l for l in out if l.startswith("    +overlay TOTAL ")]
        self.assertTrue(ta.startswith("    map      TOTAL oracle sites 3, found 2 -> recall 66.7%; points 2, "
                                      "over-match 0 -> precision 100.0%;"), ta)
        self.assertTrue(tb.startswith("    +overlay TOTAL oracle sites 3, found 3 -> recall 100.0%; points 3, "
                                      "over-match 0 -> precision 100.0%;"), tb)
        # no counted category is printed when every count is 0 (tools/recall.py), error-file included
        self.assertTrue(ta.endswith("; skipped literal 0; test-file sites 0"), ta)
        self.assertIn("phpcs-reviewed ignore lines covered: 0/0 (no markers in scope)", out)
        self.assertIn("phpcs-reviewed disable blocks covered: 0/0 (no blocks in scope)", out)
        self.assertEqual(len([l for l in out if re.fullmatch(r"  oracle s: [0-9.]+", l)]), 1, r.stdout)
        self.assertEqual(len([l for l in out if re.fullmatch(r"  scan s: [0-9.]+", l)]), 1, r.stdout)
        self.assertIn("  source-sink map 0", out)
        self.assertIn("  source-sink +overlay 1", out)
        d = self.scratch / self.name
        (fn,) = [json.loads(l) for l in (d / "source-sink-overlay.jsonl").read_text().splitlines()]
        self.assertEqual((fn["file"], fn["function"], fn["function_line"]), ("src/app.php", "run", 7))
        self.assertEqual(sorted((p["api"], p["origin"]) for p in fn["points"]),
                         [("PDO.PDO.query", "overlay"), ("superglobals.$_GET", "map")])
        self.assertEqual((d / "scan-dirs").read_text(), "")
        self.assertEqual(sorted(p.name for p in d.iterdir() if p.name.endswith((".tsv", ".yaml", ".jsonl", ".json"))),
                         ["feed.json", "oracle.tsv", "php.overlay.yaml", "poi.jsonl", "refused.tsv", "scan.json",
                          "source-sink-overlay.jsonl"])
        # the pinned oracle's own TSV is the one the stub-oracle cases replay
        self.assertEqual((d / "oracle.tsv").read_text(), APP_TSV)

    def test_PHP_P74_a_deps_file_changed_during_the_run_trips_the_digest_trap(self):
        self.corpus({"src/app.php": APP_PHP}, lock=True)
        engine = self.tmp / "opengrep"
        f = self.deps / self.name / "pkgs/doctrine/lexer/src/Lexer.php"
        engine.write_text(f"#!/bin/sh\necho '// x' >> '{f}'\nexec '{ENGINE}' \"$@\"\n")
        engine.chmod(0o755)
        r = self.make(self.stub(), env={"OPENGREP_BIN": str(engine)})
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(errors(r.stderr)[-1:], [f"error: {self.deps} changed during regress-php"], r.stderr)
        # the lock's deps tree was the oracle's one scan directory (C114)
        self.assertEqual(pathlib.Path(str(self.log) + ".scan-dirs").read_text(), f"{self.deps}/{self.name}/pkgs\n")

    def test_PHP_P74_a_deps_tree_that_fails_verify_stops_the_corpus_before_the_oracle(self):
        self.corpus({"src/app.php": APP_PHP}, lock=True)
        (self.deps / self.name / "pkgs/doctrine/lexer/src/Lexer.php").chmod(0o755)
        r = self.make(self.stub())
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(errors(r.stderr)[-1:], [f"error: {self.name}: deps failed"], r.stderr)
        self.assertNotIn("oracle wrote", self.log.read_text())

    @needs_tool
    def test_PHP_P74_an_oracle_over_its_limit_fails_the_corpus_with_no_total(self):
        self.corpus({"src/app.php": APP_PHP})
        r = self.make("ORACLE_SECONDS=0.05")
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(errors(r.stderr)[-1:], [f"error: {self.name}: oracle failed"], r.stderr)
        self.assertNotIn("TOTAL", r.stdout)
        self.assertEqual(sorted(p.name for p in (self.scratch / self.name).iterdir() if "oracle" in p.name), [])

    @needs_tool
    def test_PHP_P74_a_parse_error_file_fails_the_corpus_with_no_total(self):
        self.corpus({"src/app.php": APP_PHP, "src/broken.php": "<?php\nfunction (\n"})
        r = self.make()
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(errors(r.stderr)[-1:], [f"error: {self.name}: error-file failed (1 files)"], r.stderr)
        self.assertNotIn("TOTAL", r.stdout)
        self.assertNotIn("source-sink", r.stdout)

    @needs_tool
    def test_PHP_P74_phprc_in_the_parent_environment_is_refused_by_the_launcher(self):
        self.corpus({"src/app.php": APP_PHP})
        ini = self.tmp / "php.ini"
        ini.write_text("auto_prepend_file=/nonexistent\n")
        r = self.make(env={"PHPRC": str(ini)})
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertIn("launch.py oracle: refusing to run php: PHPRC set", r.stderr)
        self.assertEqual(errors(r.stderr)[-1:], [f"error: {self.name}: oracle failed"], r.stderr)
        self.assertNotIn("TOTAL", r.stdout)

    def test_PHP_P74_a_scan_over_its_limit_fails_the_corpus_and_leaves_no_scan_json(self):
        self.corpus({"src/app.php": APP_PHP})
        engine = self.tmp / "opengrep"
        engine.write_text("#!/bin/sh\nexec /bin/sleep 30\n")
        engine.chmod(0o755)
        r = self.make(self.stub(), "SCAN_SECONDS=1", env={"OPENGREP_BIN": str(engine)})
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(errors(r.stderr)[-1:], [f"error: {self.name}: scan failed"], r.stderr)
        self.assertFalse((self.scratch / self.name / "scan.json").exists())
        self.assertFalse((SCRATCH / f"{self.name}.json").exists())
        self.assertNotIn("TOTAL", r.stdout)

    def test_PHP_P74_a_git_write_during_the_oracle_fails_the_corpus_before_any_git(self):
        for do in ("config", "commondir"):
            with self.subTest(do):
                shutil.rmtree(self.cdir / self.name, ignore_errors=True)
                self.log.write_text("")
                self.corpus({"src/app.php": APP_PHP})
                r = self.make(self.stub(do))
                self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertEqual(errors(r.stderr)[-1:], [f"error: {self.name}: corpus changed during oracle"], r.stderr)
                self.assertNotIn("TOTAL", r.stdout)
                log = self.log.read_text().splitlines()
                self.assertIn("oracle wrote", log)
                after = log[log.index("oracle wrote") + 1:]
                self.assertTrue(any(l.startswith("git ") for l in log[:log.index("oracle wrote")]), log)
                self.assertEqual([l for l in after if l.startswith("git ")], [], log)
                self.assertFalse((self.scratch / self.name / "oracle.tsv").exists())

if __name__ == "__main__":
    unittest.main()
