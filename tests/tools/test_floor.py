"""
tools/floor.py (T27, the fixture part, C58): the lint-suppression recall floor,
generalised from gosec_recall.py. With default flags it prints exactly what
gosec_recall.py printed on the Go fixture before the rename (expected.txt).
java-map T30: the `--spans`/`--keys` mode over the oracle's @SuppressFBWarnings
spans (C36, C45, C48, C51).
"""
import json, pathlib, shutil, subprocess, sys, tempfile, time, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
try:
    import yaml  # noqa: F401
    HAVE_YAML = True
except ImportError:
    HAVE_YAML = False
# These tests import build/ or tools/ code that needs PyYAML; .venv-oracle (make oracle-test)
# has none and must not get it (C41). make unit runs them with the repo's .venv (release C74).
needs_yaml = unittest.skipUnless(HAVE_YAML, "needs PyYAML: runs under make unit (.venv)")
FLOOR = ROOT / "tools/floor.py"
GO = ROOT / "tests/tools/fixtures/floor/go"


def floor(*args):
    return subprocess.run([sys.executable, str(FLOOR), *map(str, args)],
                          capture_output=True, text=True, timeout=60)


class GoDefaults(unittest.TestCase):
    """T27: the Go line is the one gosec_recall.py printed before the rename"""

    def test_default_flags_print_the_saved_gosec_recall_line(self):
        r = floor(GO, GO / "poi.jsonl")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, (GO / "expected.txt").read_text())


PY_FLAGS = ("--marker", "nosec", "--ext", ".py", "--comment", "#",
            "--same-line", "--label", "nosec-reviewed")


def point(f, line):
    return {"where": {"file": f, "line": line, "end_line": line, "test": False},
            "labels": {"api": "os.system", "role": "sink"}}


class Python(unittest.TestCase):
    """T27: `# nosec` counts on its own line only; --files and --allow-empty"""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(subprocess.run, ["rm", "-rf", str(self.tmp)])
        self.root = self.tmp / "corpus"
        self.root.mkdir()
        self.poi = self.tmp / "poi.jsonl"

    def write(self, rel, text, points=()):
        (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
        (self.root / rel).write_text(text)
        with open(self.poi, "a") as f:
            for ln in points:
                f.write(json.dumps(point(rel, ln)) + "\n")

    def test_python_counts_the_marker_line_only(self):
        # line 2: covered on its own line; line 3: a standalone `# nosec` is its own
        # line under --same-line, so the point on line 4 does not cover it
        self.write("a.py", "import os\nos.system(a)  # nosec\n# nosec\nos.system(b)\n", (2, 4))
        r = floor(self.root, self.poi, *PY_FLAGS)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "nosec-reviewed lines covered: 1/2 (50%)\n")

    def test_no_markers_is_zero_of_zero_only_with_allow_empty(self):
        self.write("a.py", "import os\nos.system(a)\n", (2,))
        r = floor(self.root, self.poi, *PY_FLAGS, "--allow-empty")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "nosec-reviewed lines covered: 0/0 (no markers in scope)\n")
        r = floor(self.root, self.poi, *PY_FLAGS)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(r.stdout, "")

    def test_files_searches_only_the_listed_files(self):
        self.write("a b.py", "import os\nos.system(a)  # nosec\n", (2,))
        self.write("out/c.py", "import os\nos.system(c)  # nosec\n")
        self.write("-r.py", "import os\nos.system(r)  # nosec\n")
        (self.tmp / "files").write_text("a b.py\n-r.py\n")
        r = floor(self.root, self.poi, *PY_FLAGS, "--files", self.tmp / "files", "--misses")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "nosec-reviewed lines covered: 1/2 (50%)\n"
                                   "  miss -r.py:2  os.system(r)  # nosec\n")

    def test_files_name_with_colons_is_kept_whole(self):
        self.write("x:7:y.py", "import os\nos.system(a)  # nosec\n", (2,))
        (self.tmp / "files").write_text("x:7:y.py\n")
        r = floor(self.root, self.poi, *PY_FLAGS, "--files", self.tmp / "files", "--misses")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "nosec-reviewed lines covered: 1/1 (100%)\n")



KEYS = "# a comment\nPATH_TRAVERSAL_IN\nCOMMAND_INJECTION\nURLCONNECTION_SSRF_FD\n"
SPANS = """\
#spans\t1
src/A.java\t5\t20\ttype\tPATH_TRAVERSAL_IN,EI_EXPOSE_REP\t0
src/A.java\t7\t10\tmember\tPATH_TRAVERSAL_IN\t0
src/A.java\t12\t14\tmember\tCOMMAND_INJECTION,URLCONNECTION_SSRF_FD\t1
src/A.java\t16\t17\tmember\t-\t1
src/B.java\t3\t3\tmember\tEI_EXPOSE_REP\t0
src/B.java\t5\t9\tmember\tCOMMAND_INJECTION\t0
src/C.java\t1\t30\ttype\tPATH_TRAVERSAL_IN,EI_EXPOSE_REP\t0
src/D.java\t4\t4\tmember\tCOMMAND_INJECTION\t0
"""


class JavaScript(unittest.TestCase):
    """js-map T46 (C46, C69): `--ext` repeats; Python and Java calls do not move"""
    setUp, write = Python.setUp, Python.write

    def test_JS_T46_ext_repeats_and_each_language_keeps_its_own(self):
        marker = "eslint-disable-line security/detect-child-process"
        self.write("lib/a.js", f"cp.exec(a) // {marker}\n", (1,))
        self.write("lib/b.ts", f"cp.exec(b) // {marker}\n")
        self.write("lib/c.py", f"os.system(c)  # {marker}\n", (1,))
        self.write("lib/d.go", f"exec.Command(d) // {marker}\n", (1,))
        (self.tmp / "files").write_text("lib/a.js\nlib/b.ts\nlib/c.py\nlib/d.go\n")
        js = ("--marker", marker, "--ext", ".js", "--ext", ".ts", "--same-line", "--label", "eslint-security")
        for files in ([], ["--files", self.tmp / "files"]):
            with self.subTest(files=bool(files)):
                r = floor(self.root, self.poi, *js, *files)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(r.stdout, "eslint-security lines covered: 1/2 (50%)\n")
                # one --ext is that extension alone
                r = floor(self.root, self.poi, "--marker", marker, "--ext", ".py", "--same-line", *files)
                self.assertEqual(r.stdout, "gosec-reviewed lines covered: 1/1 (100%)\n")
                # no --ext in grep mode: .go (C69)
                r = floor(self.root, self.poi, "--marker", marker, "--same-line", *files)
                self.assertEqual(r.stdout, "gosec-reviewed lines covered: 1/1 (100%)\n")


class Spans(unittest.TestCase):
    """T30"""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(subprocess.run, ["rm", "-rf", str(self.tmp)])
        (self.tmp / "keys.txt").write_text(KEYS)
        self.poi = self.tmp / "poi.jsonl"
        # A.java 8 lies in the member span 7-10 and the type span 5-20; A.java 30 in none;
        # B.java 5 is the member span's first line; C.java has no point; D.java 4 is
        # a one-line span (start equal to end)
        self.poi.write_text("".join(json.dumps(point(f, ln)) + "\n"
                                    for f, ln in (("src/A.java", 8), ("src/A.java", 30), ("src/B.java", 5),
                                                  ("src/D.java", 4))))

    def run_floor(self, spans=SPANS, *extra):
        if spans is not None:
            (self.tmp / "s.spans").write_text(spans)
        return floor(self.tmp, self.poi, "--spans", self.tmp / "s.spans", "--keys", self.tmp / "keys.txt", *extra)

    def test_T30_three_lines_member_type_and_unlisted(self):
        r = self.run_floor()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "fsb-reviewed lines covered: 3/4 (75%)\n"
                                   "fsb-reviewed types covered: 1/2 (50%)\n"
                                   "fsb spans with no listed key: 2\n")

    def test_T30_misses_print_listed_keys_only_and_no_source_text(self):
        (self.tmp / "src").mkdir()
        (self.tmp / "src/A.java").write_text("SECRET SOURCE TEXT\n" * 30)
        r = self.run_floor(SPANS, "--misses")
        self.assertEqual(r.returncode, 0, r.stderr)
        # C.java's span also names EI_EXPOSE_REP, which is not listed: only the listed key is printed
        self.assertEqual(r.stdout.splitlines()[3:], ["  miss src/A.java:12 COMMAND_INJECTION,URLCONNECTION_SSRF_FD",
                                                     "  miss src/C.java:1 PATH_TRAVERSAL_IN"])
        self.assertNotIn("EI_EXPOSE_REP", r.stdout)
        self.assertNotIn("SECRET", r.stdout)

    def test_T30_no_member_spans_print_zero_of_zero(self):
        r = self.run_floor("#spans\t1\nsrc/C.java\t1\t30\ttype\tPATH_TRAVERSAL_IN\t0\n")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "fsb-reviewed lines covered: 0/0 (no spans in scope)\n"
                                   "fsb-reviewed types covered: 0/1 (0%)\n"
                                   "fsb spans with no listed key: 0\n")

    def test_T30_no_listed_span_is_refused_unless_allow_empty(self):
        spans = "#spans\t1\nsrc/B.java\t3\t3\tmember\tEI_EXPOSE_REP\t0\n"
        r = self.run_floor(spans)
        self.assertEqual((r.returncode, r.stdout), (1, ""))
        r = self.run_floor(spans, "--allow-empty")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "fsb-reviewed lines covered: 0/0 (no spans in scope)\n"
                                   "fsb-reviewed types covered: 0/0 (no spans in scope)\n"
                                   "fsb spans with no listed key: 1\n")

    def test_T30_malformed_or_missing_spans_exit_2_with_no_floor_line(self):
        good = "src/A.java\t7\t10\tmember\tPATH_TRAVERSAL_IN\t0\n"
        bad = {"no header": good, "wrong header": "#spans\t2\n" + good,
               "five columns": "#spans\t1\nsrc/A.java\t7\t10\tmember\tPATH_TRAVERSAL_IN\n",
               "seven columns": "#spans\t1\n" + good.replace("\t0\n", "\t0\tx\n"),
               "forged key": "#spans\t1\nsrc/A.java\t7\t10\tmember\tPATH_TRAVERSAL_IN\x1b[0m\t0\n",
               "lowercase key": "#spans\t1\nsrc/A.java\t7\t10\tmember\tpath\t0\n",
               "bad level": "#spans\t1\nsrc/A.java\t7\t10\tfield\tPATH_TRAVERSAL_IN\t0\n",
               "start after end": "#spans\t1\nsrc/A.java\t10\t7\tmember\tPATH_TRAVERSAL_IN\t0\n",
               "non-ASCII digit": "#spans\t1\nsrc/A.java\t\u0667\t10\tmember\tPATH_TRAVERSAL_IN\t0\n",
               "bad other": "#spans\t1\nsrc/A.java\t7\t10\tmember\tPATH_TRAVERSAL_IN\t-1\n",
               "empty file": "",
               "line zero": "#spans\t1\nsrc/A.java\t0\t10\tmember\tPATH_TRAVERSAL_IN\t0\n",
               "unprintable file": "#spans\t1\nsrc/A\x1b[2J.java\t7\t10\tmember\tPATH_TRAVERSAL_IN\t0\n",
               "bidi in file": "#spans\t1\nsrc/A\u202e.java\t7\t10\tmember\tPATH_TRAVERSAL_IN\t0\n",
               "huge line number": f"#spans\t1\nsrc/A.java\t7\t{'9' * 5000}\tmember\tPATH_TRAVERSAL_IN\t0\n",
               "huge other": f"#spans\t1\nsrc/A.java\t7\t10\tmember\tPATH_TRAVERSAL_IN\t{'9' * 5000}\n"}
        for what, spans in bad.items():
            with self.subTest(what):
                r = self.run_floor(spans)
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertEqual(r.stdout, "")
                self.assertIn("s.spans", r.stderr)
                self.assertNotIn("Traceback", r.stderr)
        with self.subTest("missing"):
            (self.tmp / "s.spans").unlink()
            r = self.run_floor(None)
            self.assertEqual((r.returncode, r.stdout), (2, ""))

    def test_T30_one_declaration_is_one_span_whatever_its_line_repeats(self):
        # the same declaration twice, then with its keys in another order and another `other`
        spans = ("#spans\t1\n" + "src/A.java\t7\t10\tmember\tPATH_TRAVERSAL_IN,COMMAND_INJECTION\t0\n" * 2
                 + "src/A.java\t7\t10\tmember\tCOMMAND_INJECTION,PATH_TRAVERSAL_IN\t1\n"
                 + "src/A.java\t12\t14\tmember\tEI_EXPOSE_REP\t0\n" * 2)
        r = self.run_floor(spans)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "fsb-reviewed lines covered: 1/1 (100%)\n"
                                   "fsb-reviewed types covered: 0/0 (no spans in scope)\n"
                                   "fsb spans with no listed key: 1\n")

    def test_T30_an_empty_or_missing_keys_file_is_refused(self):
        for what, keys in {"empty": "", "comments only": "# none\n"}.items():
            (self.tmp / "keys.txt").write_text(keys)
            for extra in ((), ("--allow-empty",)):
                with self.subTest(what, extra=extra):
                    r = self.run_floor(SPANS, *extra)
                    self.assertEqual((r.returncode, r.stdout), (2, ""))
                    self.assertIn("keys.txt", r.stderr)
                    self.assertNotIn("Traceback", r.stderr)
        (self.tmp / "keys.txt").unlink()
        r = self.run_floor(SPANS, "--allow-empty")
        self.assertEqual((r.returncode, r.stdout), (2, ""))
        self.assertIn("error:", r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_T30_every_keys_line_must_be_a_key_or_a_comment(self):
        bad = {"bom": "\ufeffPATH_TRAVERSAL_IN\nCOMMAND_INJECTION\n", "indented comment": "PATH_TRAVERSAL_IN\n  # x\n",
               "lowercase": "PATH_TRAVERSAL_IN\ncommand_injection\n", "inline comment": "PATH_TRAVERSAL_IN # x\n",
               "two keys": "PATH_TRAVERSAL_IN COMMAND_INJECTION\n"}
        for what, keys in bad.items():
            with self.subTest(what):
                (self.tmp / "keys.txt").write_text(keys)
                r = self.run_floor(SPANS, "--allow-empty")
                self.assertEqual((r.returncode, r.stdout), (2, ""))
                self.assertIn("keys.txt: line ", r.stderr)
        with self.subTest("the committed keys file"):
            r = floor(self.tmp, self.poi, "--spans", self.tmp / "s.spans", "--keys",
                      ROOT / "tools/oracle/java/fsb-security-keys.txt")
            self.assertEqual(r.returncode, 0, r.stderr)

    def test_T30_spans_mode_excludes_the_marker_flags(self):
        (self.tmp / "files").write_text("src/A.java\n")
        for flag in (("--marker", "x"), ("--ext", ".java"), ("--comment", "//"), ("--next-line",), ("--same-line",),
                     ("--files", self.tmp / "files")):
            with self.subTest(flag[0]):
                r = self.run_floor(SPANS, *flag)
                self.assertEqual((r.returncode, r.stdout), (2, ""))



sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_java_map import FIXTURES, Oracle, needs_jdk  # noqa: E402

MULTI = """\
package p;

import edu.umd.cs.findbugs.annotations.SuppressFBWarnings;

class M {
    @SuppressFBWarnings("PATH_TRAVERSAL_IN") static String A = System.getProperty("a"), B = "b";
    @SuppressFBWarnings("COMMAND_INJECTION") void f() {} @SuppressFBWarnings("COMMAND_INJECTION") void g() {}
}
"""


@needs_jdk
class SpansFromTheOracle(unittest.TestCase):
    """T30: the real oracle writes one spans line per javac declaration node, so
    `static String A = .., B = ..` (one modifiers node) and two annotated methods
    on one line give identical lines; floor counts each declaration once"""

    def test_T30_identical_oracle_spans_lines_are_one_span(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d) / "c"
            shutil.copytree(FIXTURES / "spans/src/edu", root / "src/edu")
            (root / "src/p").mkdir(parents=True)
            (root / "src/p/M.java").write_text(MULTI)
            o = Oracle(root, ["src/edu/umd/cs/findbugs/annotations/SuppressFBWarnings.java", "src/p/M.java"])
            self.assertEqual(o.code, 0, o.err[-500:])
            lines = o.spans.splitlines()[1:]
            self.assertEqual(len(lines), 4, o.spans)
            self.assertEqual(len(set(lines)), 2, o.spans)              # the oracle repeats each line
            (pathlib.Path(d) / "s.spans").write_text(o.spans)
            (pathlib.Path(d) / "keys.txt").write_text(KEYS)
            (pathlib.Path(d) / "poi.jsonl").write_text(json.dumps(point("src/p/M.java", 6)) + "\n")
            r = floor(root, pathlib.Path(d) / "poi.jsonl", "--spans", pathlib.Path(d) / "s.spans",
                      "--keys", pathlib.Path(d) / "keys.txt")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "fsb-reviewed lines covered: 1/2 (50%)\n"
                                   "fsb-reviewed types covered: 0/0 (no spans in scope)\n"
                                   "fsb spans with no listed key: 0\n")



# php-map slice 4: the phpcs mode (C20, C58), P70-P71
PHPCS_KEYS = """\
# test keys: <code>\t<surface id>[,<surface id>...]
WordPress.PHP.DiscouragedPHPFunctions.system_calls_exec\tstandard.exec
WordPress.PHP.DiscouragedPHPFunctions.system_calls_system\tstandard.system
Squiz.PHP.Eval\tlanguage.eval
Generic.PHP.BacktickOperator\tlanguage.backtick
WordPress.Security.EscapeOutput\tlanguage.echo,language.print
WordPress.Security.ValidatedSanitizedInput\tsuperglobals.$_GET,superglobals.$_POST
"""
PHPCS_A = """\
<?php
exec($a); // phpcs:ignore WordPress.PHP.DiscouragedPHPFunctions.system_calls_exec -- trailing
// phpcs:ignore Squiz.PHP.Eval.Discouraged -- reviewed
eval($b);
# phpcs:ignore Generic.PHP.BacktickOperator.Found
$x = `ls`;
$y = 1; /* phpcs:ignore Squiz.PHP.Eval */
eval($c);
/* phpcs:ignore Squiz.PHP.Eval */
eval($d);
/*
 * phpcs:ignore WordPress.Security.EscapeOutput.OutputNotEscaped
 */ echo $e;
#[Attr] // phpcs:ignore Squiz.PHP.Eval
eval($f2);
// phpcs:disable WordPress.PHP.DiscouragedPHPFunctions.system_calls_system
system($f);
// phpcs:enable
// phpcs:disable WordPress.Security.ValidatedSanitizedInput, WordPress.PHP.DiscouragedPHPFunctions.system_calls_exec
$g = 1;
// phpcs:enable WordPress.Security.ValidatedSanitizedInput
exec($h);
// phpcs:enable WordPress.PHP.DiscouragedPHPFunctions
// phpcs:ignore
exec($i);
exec($j); // phpcs:ignore WordPress.Files.FileName
exec($k); // @codingStandardsIgnoreLine
exec($l); // NOSONAR
// phpcs:disable Squiz.PHP.Eval
eval($m);
// phpcs:ignore Generic.PHP.BacktickOperator
"""
PHPCS_OUT = ("phpcs-reviewed ignore lines covered: 5/9 (56%)\n"
             "phpcs-reviewed disable blocks covered: 2/3 (67%)\n"
             "phpcs markers with no listed code: 4\n")


class Phpcs(unittest.TestCase):
    """php-map slice 4: `--phpcs KEYS --files LIST` (C20, C58)"""
    write = Python.write

    def setUp(self):
        Python.setUp(self)
        (self.tmp / "keys.txt").write_text(PHPCS_KEYS)
        # a.php: the ignore forms, the blocks and the markers counted apart; b.phtml: a template's
        # trailing marker; c.inc: not PHP_EXT, so never read
        self.write("a.php", PHPCS_A, (2, 4, 8, 10, 13, 15, 17, 22))
        self.write("v/b.phtml", "<p><?php echo $x; // phpcs:ignore WordPress.Security.EscapeOutput ?></p>\n", (1,))
        self.write("c.inc", "<?php exec($n); // phpcs:ignore WordPress.PHP.DiscouragedPHPFunctions.system_calls_exec\n", (1,))
        (self.tmp / "files").write_text("a.php\nv/b.phtml\nc.inc\n")

    def run_floor(self, *extra, keys=None):
        return floor(self.root, self.poi, "--phpcs", keys or self.tmp / "keys.txt", "--files", self.tmp / "files", *extra)

    def test_PHP_P70_phpcs_ignore_lines_and_disable_blocks_with_their_counts(self):
        r = self.run_floor()
        self.assertEqual((r.returncode, r.stdout), (0, PHPCS_OUT), r.stderr)
        # --misses: file:line and the keys file's keys, never corpus text (C38)
        r = self.run_floor("--misses")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.splitlines()[3:], ["  miss a.php:5 Generic.PHP.BacktickOperator",
                                                     "  miss a.php:7 Squiz.PHP.Eval",
                                                     "  miss a.php:14 Squiz.PHP.Eval",
                                                     "  miss a.php:31 Generic.PHP.BacktickOperator",
                                                     "  miss a.php:29 Squiz.PHP.Eval"])
        for text in ("exec(", "eval(", "Discouraged", "Found", "trailing"):
            self.assertNotIn(text, r.stdout)
        # a non-UTF-8 byte and a marker on the last line with no newline: read, no crash
        self.write("a.php", PHPCS_A.replace("$g = 1;", "$g = '\xff';") + "// phpcs:ignore Squiz.PHP.Eval")
        (self.root / "a.php").write_bytes((self.root / "a.php").read_bytes().replace(b"\xc3\xbf", b"\xff"))
        r = self.run_floor()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.splitlines()[0], "phpcs-reviewed ignore lines covered: 5/10 (50%)")

    def test_PHP_P70_no_site_is_refused_unless_allow_empty(self):
        self.write("a.php", "<?php\nexec($a); // phpcs:ignore\n")
        (self.tmp / "files").write_text("a.php\nc.inc\n")
        r = self.run_floor()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("nothing measured", r.stderr)
        r = self.run_floor("--allow-empty")
        self.assertEqual((r.returncode, r.stdout), (0, "phpcs-reviewed ignore lines covered: 0/0 (no markers in scope)\n"
                                                       "phpcs-reviewed disable blocks covered: 0/0 (no blocks in scope)\n"
                                                       "phpcs markers with no listed code: 1\n"), r.stderr)

    def test_PHP_P70_an_at_sign_before_phpcs_is_the_same_marker(self):
        # code review Minor: `// @phpcs:ignore X` is read
        # as `phpcs:ignore X`, never dropped uncounted
        self.write("a.php", "<?php\n"
                            "exec($a); // @phpcs:ignore WordPress.PHP.DiscouragedPHPFunctions.system_calls_exec\n"
                            "/** @phpcs:disable Squiz.PHP.Eval */\n"
                            "eval($b);\n"
                            " * @PHPCS:enable\n"
                            "exec($c); # @phpcs:ignore\n", ())
        self.poi.write_text("")                            # setUp's points on a.php are not this file's
        self.write("a.php", (self.root / "a.php").read_text(), (2, 4))
        (self.tmp / "files").write_text("a.php\n")
        r = self.run_floor()
        self.assertEqual((r.returncode, r.stdout), (0, "phpcs-reviewed ignore lines covered: 1/1 (100%)\n"
                                                       "phpcs-reviewed disable blocks covered: 1/1 (100%)\n"
                                                       "phpcs markers with no listed code: 1\n"), r.stderr)

    def test_PHP_P70_an_enable_costs_only_the_codes_it_names(self):
        # security round 1, Minor 1: N open blocks and N enables of a code none of them names,
        # or one block naming N codes and N enables of one code each, must stay linear
        n, bound, deep = 20_000, 5, 50_000
        (self.tmp / "files").write_text("a.php\n")
        none = ("phpcs-reviewed ignore lines covered: 0/0 (no markers in scope)\n"
                "phpcs-reviewed disable blocks covered: 0/0 (no blocks in scope)\n"
                "phpcs markers with no listed code: 1\n")
        cases = {   # what: (text, point, the output after the ignore line, or the whole output)
            "N blocks, N enables of another code": (
                "<?php\n" + "// phpcs:disable Squiz.PHP.Eval\n" * n + "// phpcs:enable Zz\n" * n + "eval($x);\n",
                2 * n + 2, f"phpcs-reviewed disable blocks covered: {n}/{n} (100%)\n"),
            "one block of N codes, N enables of one each": (
                "<?php\n// phpcs:disable " + ",".join(f"Squiz.PHP.Eval.c{i}" for i in range(n)) + "\n"
                + "".join(f"// phpcs:enable Squiz.PHP.Eval.c{i}\n" for i in range(n)) + "eval($x);\n",
                n + 3, "phpcs-reviewed disable blocks covered: 0/1 (0%)\n"),
            # security round 2: one code of `deep` segments (100 KB) must not cost its square
            "one code of 50,000 segments": (
                "<?php\n// phpcs:disable Squiz.PHP.Eval" + ".a" * deep + "\neval($x);\n", 3, none),
        }
        for what, (text, point, blocks) in cases.items():
            with self.subTest(what):
                self.poi.write_text("")                    # setUp's points on a.php are not this file's
                self.write("a.php", text, (point,))
                t = time.monotonic()
                # floor.py runs under a wrapper whose RUSAGE_CHILDREN is floor.py's alone: its
                # peak RSS (bytes on macOS, KiB on Linux) is printed on the last stdout line; the
                # wrapper kills floor.py at the bound, so a red leaves no process behind
                wrap = ("import resource, subprocess, sys\n"
                        "try:\n    r = subprocess.run(sys.argv[2:], timeout=float(sys.argv[1]))\n"
                        "except subprocess.TimeoutExpired:\n    sys.exit(124)\n"
                        "m = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss\n"
                        "print(m if sys.platform == 'darwin' else m * 1024)\nsys.exit(r.returncode)\n")
                r = subprocess.run([sys.executable, "-c", wrap, str(bound), sys.executable, str(FLOOR), str(self.root),
                                    str(self.poi), "--phpcs", str(self.tmp / "keys.txt"), "--files",
                                    str(self.tmp / "files"), *(["--allow-empty"] if blocks is none else [])],
                                   capture_output=True, text=True, timeout=bound + 30)
                if r.returncode == 124:
                    self.fail(f"over {bound} s")
                out, rss = r.stdout.rsplit("\n", 2)[0] + "\n", int(r.stdout.rsplit("\n", 2)[1])
                self.assertEqual((r.returncode, out), (0, blocks if blocks is none else
                                                       "phpcs-reviewed ignore lines covered: 0/0 (no markers in scope)\n"
                                                       + blocks + "phpcs markers with no listed code: 0\n"), r.stderr)
                self.assertLess(time.monotonic() - t, bound)
                self.assertLess(rss, 200 * 2 ** 20, f"peak RSS {rss} bytes")

    def test_PHP_P70_a_code_over_8_segments_or_256_bytes_names_no_listed_code(self):
        # security round 2 (C36's bound on a fact name, applied to a code): a code of 9 segments
        # or over 256 bytes is counted with the markers that name no listed code, never indexed;
        # 8 segments and 256 bytes are a code like any other
        eight, nine = "Squiz.PHP.Eval" + ".a" * 5, "Squiz.PHP.Eval" + ".a" * 6
        long_ = "Squiz.PHP.Eval." + "a" * (256 - len("Squiz.PHP.Eval."))
        self.poi.write_text("")
        self.write("a.php", f"<?php\neval($a); // phpcs:ignore {eight}\neval($b); // phpcs:ignore {nine}\n"
                            f"eval($c); // phpcs:ignore {long_}\neval($d); // phpcs:ignore {long_}b\n"
                            f"eval($e); // phpcs:ignore {nine},Squiz.PHP.Eval.Discouraged\n", (2, 3, 4, 5, 6))
        (self.tmp / "files").write_text("a.php\n")
        r = self.run_floor()
        self.assertEqual((r.returncode, r.stdout), (0, "phpcs-reviewed ignore lines covered: 3/3 (100%)\n"
                                                       "phpcs-reviewed disable blocks covered: 0/0 (no blocks in scope)\n"
                                                       "phpcs markers with no listed code: 3\n"), r.stderr)

    def test_PHP_P70_a_bad_keys_file_and_mixed_modes_exit_2(self):
        bad = {"no tab": "Squiz.PHP.Eval language.eval\n", "no id": "Squiz.PHP.Eval\t\n",
               "an empty id": "Squiz.PHP.Eval\tlanguage.eval,\n", "a code with a space": "Squiz PHP\tlanguage.eval\n",
               "a code twice": "Squiz.PHP.Eval\tlanguage.eval\nSquiz.PHP.Eval\tlanguage.eval\n",
               "an indented comment": " # x\nSquiz.PHP.Eval\tlanguage.eval\n", "a BOM": "﻿Squiz.PHP.Eval\tlanguage.eval\n",
               "no key": "# only a comment\n"}
        for what, text in bad.items():
            with self.subTest(what):
                (self.tmp / "bad.txt").write_text(text)
                r = self.run_floor(keys=self.tmp / "bad.txt")
                self.assertEqual(r.returncode, 2, r.stdout)
                self.assertEqual(r.stdout, "")
        r = self.run_floor(keys=self.tmp / "missing.txt")
        self.assertEqual(r.returncode, 2, r.stdout)
        for extra in (["--spans", self.tmp / "s.spans"], ["--keys", self.tmp / "keys.txt"], ["--marker", "x"],
                      ["--ext", ".php"], ["--comment", "#"], ["--same-line"], ["--next-line"], ["--label", "x"]):
            with self.subTest(extra=extra):
                r = self.run_floor(*extra)
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertEqual(r.stdout, "")
        r = floor(self.root, self.poi, "--phpcs", self.tmp / "keys.txt")                  # no --files
        self.assertEqual((r.returncode, r.stdout), (2, ""))

    @needs_yaml
    def test_PHP_P70_the_committed_keys_are_well_formed_surface_ids(self):
        keys = ROOT / "tools/oracle/php/floor-keys.txt"
        sys.path.insert(0, str(ROOT / "build"))
        from common import load_surface
        surface = load_surface("coverage/php-api-surface.txt")
        codes = [l.split("\t") for l in keys.read_text().splitlines() if l and not l.startswith("#")]
        self.assertGreater(len(codes), 10)
        for code, ids in codes:
            for sid in ids.split(","):
                self.assertIn(sid, surface, code)
        r = floor(self.root, self.poi, "--phpcs", keys, "--files", self.tmp / "files")
        self.assertEqual(r.returncode, 0, r.stderr)


    def test_PHP_P71_the_go_python_grep_and_java_floors_print_as_before(self):
        # C58: the grep and span modes do not move; the outputs are those GoDefaults, Python,
        # T46 and T30 pin, run beside a PHP corpus
        r = floor(GO, GO / "poi.jsonl")
        self.assertEqual((r.returncode, r.stdout), (0, (GO / "expected.txt").read_text()), r.stderr)
        self.write("a.py", "import os\nos.system(a)  # nosec\n# nosec\nos.system(b)\n", (2, 4))
        r = floor(self.root, self.poi, *PY_FLAGS)
        self.assertEqual((r.returncode, r.stdout), (0, "nosec-reviewed lines covered: 1/2 (50%)\n"), r.stderr)
        (self.tmp / "s.spans").write_text(SPANS)
        (self.tmp / "fsb.txt").write_text(KEYS)
        for f, ln in (("src/A.java", 8), ("src/A.java", 30), ("src/B.java", 5), ("src/D.java", 4)):
            with open(self.poi, "a") as fh:
                fh.write(json.dumps(point(f, ln)) + "\n")
        r = floor(self.tmp, self.poi, "--spans", self.tmp / "s.spans", "--keys", self.tmp / "fsb.txt")
        self.assertEqual((r.returncode, r.stdout), (0, "fsb-reviewed lines covered: 3/4 (75%)\n"
                                                       "fsb-reviewed types covered: 1/2 (50%)\n"
                                                       "fsb spans with no listed key: 2\n"), r.stderr)


# csharp-map slice 5: `--csharp KEYS --files LIST` (C23, C44)
CS_KEYS = """\
# test keys
CA5359\tSystem.Net.ServicePointManager.ServerCertificateValidationCallback
CA5350\t-
CA2100\t-
CA5394\tSystem.Random
SCS0005\tSystem.Random
"""
CS_A = """\
using System.Diagnostics.CodeAnalysis;
class A
{
#pragma warning disable CA5359 // Do Not Disable Certificate Validation
    void F() { X(); }
#pragma warning restore CA5359 // Do Not Disable Certificate Validation
    void G() { Y(); }
    [SuppressMessage("Security", "CA5350:Do Not Use Weak Cryptographic Algorithms", Justification = "x")]
    void M()
    {
        Z("}");
    }
    [SuppressMessage("ReSharper", "InconsistentNaming")]
    void N() { }
#pragma warning disable CA1820
    void O() { }
#pragma warning restore
}
[System.Diagnostics.CodeAnalysis.SuppressMessageAttribute("Microsoft.Security", "CA2100")]
[Serializable]
class T
{
    int P { get; set; }
}
[assembly: SuppressMessage("Security", "CA5394")]
#pragma warning disable
#pragma warning disable CA1820, SCS0005 // x
class U { void V() { W(); } }
"""
CS_B = """\
@page "/x"
@code {
#pragma warning disable CA5394
    int R() => new System.Random().Next();
#pragma warning restore CA5394
}
"""
CS_OUT = ("csharp-reviewed pragma regions covered: 2/3 (67%)\n"
          "csharp-reviewed SuppressMessage spans covered: 1/2 (50%)\n"
          "csharp markers with no listed id: 4\n")


class CSharp(unittest.TestCase):
    """csharp-map slice 5: `--csharp KEYS --files LIST` (C23, C44)"""
    write = Python.write

    def setUp(self):
        Python.setUp(self)
        (self.tmp / "keys.txt").write_text(CS_KEYS)
        self.write("src/a.cs", CS_A, (5, 7, 11, 28))
        self.write("Pages/b.razor", CS_B)
        self.write("c.txt", "#pragma warning disable CA5359\n", (1,))
        (self.tmp / "files").write_text("src/a.cs\nPages/b.razor\nc.txt\n")

    def run_floor(self, *extra, keys=None):
        return floor(self.root, self.poi, "--csharp", keys or self.tmp / "keys.txt", "--files", self.tmp / "files", *extra)

    def test_CS_S66_pragma_regions_and_suppressmessage_spans_naming_a_key_are_the_floor(self):
        r = self.run_floor()
        self.assertEqual((r.returncode, r.stdout), (0, CS_OUT), r.stderr)
        r = self.run_floor("--misses")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.splitlines()[3:], ["  miss Pages/b.razor:3 CA5394", "  miss src/a.cs:19 CA2100"])
        for text in ("Random", "Certificate", "class", "Security"):
            self.assertNotIn(text, r.stdout)
        # a restore naming another id leaves a region open to the end of the file: a point on line
        # 6, past that restore, covers it (review round 1, item 3)
        self.write("Pages/b.razor", CS_B.replace("restore CA5394", "restore CA5359"), (6,))
        self.assertEqual(self.run_floor().stdout.splitlines()[0], "csharp-reviewed pragma regions covered: 3/3 (100%)")
        self.write("Pages/b.razor", CS_B)                               # restored by its own id: line 6 is past it
        self.assertEqual(self.run_floor().stdout.splitlines()[0], "csharp-reviewed pragma regions covered: 2/3 (67%)")
        # no marker naming a key: exit 1, or 0/0 with --allow-empty
        self.write("src/a.cs", "class A { void F() { X(); } } // #pragma warning disable CA5359\n")
        self.write("Pages/b.razor", "#pragma warning disable CA1820\n")
        r = self.run_floor()
        self.assertEqual(r.returncode, 1, r.stdout)
        self.assertIn("nothing measured", r.stderr)
        r = self.run_floor("--allow-empty")
        self.assertEqual((r.returncode, r.stdout), (0, "csharp-reviewed pragma regions covered: 0/0 (no regions in scope)\n"
                                                       "csharp-reviewed SuppressMessage spans covered: 0/0 (no spans in scope)\n"
                                                       "csharp markers with no listed id: 1\n"), r.stderr)

    def test_CS_S66b_every_attribute_in_a_list_is_read_and_only_live_pragmas_open_regions(self):
        # review round 1, item 8: SuppressMessage after another attribute in one `[...]` list is a
        # span; a `#pragma` inside a comment, a verbatim string or a `#if false` block is no region
        self.write("src/d.cs", "class D\n{\n    [Obsolete, SuppressMessage(\"Security\", \"CA5350\")]\n"
                               "    void F() { G(); }\n/*\n#pragma warning disable CA5359\n*/\n"
                               "    string S = @\"\n#pragma warning disable CA5359\n\";\n#if false\n"
                               "#pragma warning disable CA5359\n#endif\n"
                               "    [Obsolete(\"x\"), System.Diagnostics.CodeAnalysis.SuppressMessage(\"Security\", \"CA5394\")]\n"
                               "    void H() { G(); }\n}\n", (4, 15))
        (self.tmp / "files").write_text("src/d.cs\n")
        r = self.run_floor()
        self.assertEqual((r.returncode, r.stdout), (0, "csharp-reviewed pragma regions covered: 0/0 (no regions in scope)\n"
                                                       "csharp-reviewed SuppressMessage spans covered: 2/2 (100%)\n"
                                                       "csharp markers with no listed id: 0\n"), r.stderr)

    def test_CS_S66c_a_hostile_20k_line_file_is_read_in_under_5_s(self):
        # review round 1, item 7: an unmatched `(`, a run of escaped quotes, a `{` after each
        # attribute and 20k attribute lists before one declaration each finish in linear time
        sys.path.insert(0, str(ROOT / "tools"))
        import floor as fl
        lex = fl._feed().cs_tokens
        n, attr = 20000, '[SuppressMessage("Security", "CA5350")]'
        for name, text, spans in (("unmatched (", "[SuppressMessage(\n" * n, 0),
                                  ("escaped quotes", "[SuppressMessage(\n" + ('"' + '\\"' * 300 + "\n") * n
                                   + ")] class C {}\n", 0),
                                  ("a { per attribute", (attr + " class C { }\n") * n, n),
                                  ("one declaration", (attr + "\n") * n + "class C { }\n", n)):
            with self.subTest(name):
                t = time.monotonic()
                got = fl.csharp_sites(text, {"CA5350": ()}, lex)
                self.assertLess(time.monotonic() - t, 5.0)
                self.assertEqual(len(got[1]), spans)
                if name == "one declaration":
                    self.assertEqual({(s, e) for s, e, _ in got[1]}, {(k, n + 1) for k in range(1, n + 1)})

    def test_CS_S67_the_committed_keys_are_the_security_ids_and_the_modes_stay_apart(self):
        # C23: the 95 CA security ids (Learn's 94 and the SDK list's CA3005) and SCS0001-SCS0034
        # less SCS0014, SCS0020 and SCS0025 (evidence/research-4.md), each surface id in the surface
        ca = ([2100, 2109, 2119, 2153, 2300, 2301, 2302, 2305, 2310, 2311, 2312, 2315, 2321, 2322, 2326, 2327, 2328,
               2329, 2330, *range(2350, 2357), 2361, 2362, *range(3001, 3013), 3061, 3075, 3076, 3077, 3147, 5350, 5351,
               *range(5358, 5406)])
        want = {f"CA{n}" for n in ca} | {f"SCS{n:04d}" for n in range(1, 35) if n not in (14, 20, 25)}
        self.assertEqual((len({f"CA{n}" for n in ca}), len(want)), (95, 126))
        keys = ROOT / "tools/oracle/csharp/floor-keys.txt"
        rows = [l.split("\t") for l in keys.read_text().splitlines() if l and not l.startswith("#")]
        self.assertEqual(sorted(r[0] for r in rows), sorted(want))
        if HAVE_YAML:
            sys.path.insert(0, str(ROOT / "build"))
            from common import load_surface
            surface = load_surface("coverage/csharp-api-surface.txt")
            for code, ids in rows:
                for sid in ids.split(","):
                    self.assertTrue(sid == "-" and ids == "-" or sid in surface, (code, sid))
        r = floor(self.root, self.poi, "--csharp", keys, "--files", self.tmp / "files")
        self.assertEqual(r.returncode, 0, r.stderr)
        # --csharp is its own mode: each other mode's flag exits 2 with the guard's text
        for extra in (["--spans", self.tmp / "s.spans"], ["--keys", self.tmp / "keys.txt"], ["--marker", "x"],
                      ["--ext", ".cs"], ["--comment", "#"], ["--same-line"], ["--next-line"], ["--label", "x"],
                      ["--phpcs", self.tmp / "keys.txt"]):
            with self.subTest(extra=extra):
                r = self.run_floor(*extra)
                self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr)
                self.assertIn("--csharp excludes", r.stderr)
                self.assertNotIn("unrecognized arguments", r.stderr)
        r = floor(self.root, self.poi, "--phpcs", self.tmp / "keys.txt", "--files", self.tmp / "files",
                  "--csharp", self.tmp / "keys.txt")
        self.assertEqual(r.returncode, 2)
        r = floor(self.root, self.poi, "--csharp", self.tmp / "keys.txt")                  # no --files
        self.assertEqual((r.returncode, r.stdout), (2, ""))
        self.assertIn("--csharp needs --files", r.stderr)
        for bad in ("CA5359 x\n", "CA5359\t\n", "CA5359\t-,System.Random\n", "CA5359\t-\nCA5359\t-\n", "# x\n",
                    "Squiz.PHP.Eval\t-\n"):
            with self.subTest(bad=bad):
                (self.tmp / "bad.txt").write_text(bad)
                r = self.run_floor(keys=self.tmp / "bad.txt")
                self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr)
        # the Go, Python, Java and PHP floors print as before (Phpcs P71 pins the rest)
        r = floor(GO, GO / "poi.jsonl")
        self.assertEqual((r.returncode, r.stdout), (0, (GO / "expected.txt").read_text()), r.stderr)
        self.write("x.php", "<?php\neval($a); // phpcs:ignore Squiz.PHP.Eval\n", (2,))
        (self.tmp / "pfiles").write_text("x.php\n")
        (self.tmp / "pkeys.txt").write_text("Squiz.PHP.Eval\tlanguage.eval\n")
        r = floor(self.root, self.poi, "--phpcs", self.tmp / "pkeys.txt", "--files", self.tmp / "pfiles")
        self.assertEqual((r.returncode, r.stdout.splitlines()[0]), (0, "phpcs-reviewed ignore lines covered: 1/1 (100%)"))


if __name__ == "__main__":
    unittest.main()
