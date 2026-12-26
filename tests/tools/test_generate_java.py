"""
build/generate.py on Java maps (java-map slice 7, C78): the fixture split
(T46), YAML-ambiguous member names (T47) and fixture lines that are sites of
another entry (T48).

The engine tests skip when the engine is absent; JAVA_REQUIRED=1 (make
java-test) makes its absence an error (test_lang_java raises on import).
"""
import pathlib, re, subprocess, sys, tempfile, unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[2]
try:
    import yaml
except ImportError:
    raise unittest.SkipTest("needs PyYAML: runs under make unit (.venv)")
sys.path.insert(0, str(ROOT / "build"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lang import java  # noqa: E402
import generate  # noqa: E402
from test_lang_java import ENGINE, needs_engine, rule_tests  # noqa: E402

SCRATCH = ROOT / "scan-results" / "test-generate-java"


def scratch_map(d, name, rows):
    """a map file under d with one entry per (api, role, facet)"""
    m = d / f"{name}.yaml"
    m.write_text("lang: java\nsurface: coverage/java-api-surface.txt\nentries:\n" + "".join(
        f"  - {{api: {api}, role: {role}, facet: {facet}}}\n" for api, role, facet in rows))
    return m


def tmpdir():
    SCRATCH.mkdir(parents=True, exist_ok=True)
    return tempfile.TemporaryDirectory(dir=SCRATCH)


# Static methods of java.nio.file.Files: no subtype, holder or producer, so no
# entry's fixture names another, and every one packs into any file.
FILES_STATICS = ("copy", "createDirectory", "createFile", "createTempFile", "delete", "move", "readAllBytes")


class FixtureSplit(unittest.TestCase):

    @needs_engine
    def test_T46_a_role_splits_into_fixture_files_of_at_most_the_cap(self):
        rows = [(f"java.nio.file.Files.{m}", "sink", "file-write") for m in FILES_STATICS]
        with tmpdir() as d, mock.patch.object(java, "FIXTURE_BUDGET", 1):
            d = pathlib.Path(d)
            passed, failed, untested = rule_tests(scratch_map(d, "jsplit", rows), d)
            files = sorted((d / "tests" / "jsplit" / "generated" / "poi-sink").iterdir())
            texts = [f.read_text() for f in files]
        self.assertEqual((failed, untested), ([], []))
        # budget 1 over any rule file: one entry per fixture file
        self.assertEqual(len(files), len(FILES_STATICS))
        self.assertEqual(passed, len(FILES_STATICS))
        per_file = [set(re.findall(r"// ruleid: (\S+)", t)) for t in texts]
        self.assertEqual([len(ids) for ids in per_file], [1] * len(FILES_STATICS))
        self.assertEqual(set().union(*per_file),
                         {f"poi-java-sink-file-write--java-nio-file-Files-{m}" for m in FILES_STATICS})

    def test_T46_the_cap_is_the_budget_over_the_role_files_lines(self):
        # the budget keeps (entries per file) x (rule-file lines) constant, so a
        # fixture file costs about the same whatever its role's size (slice-7.md).
        # Its value is tuned to the measured rule-test times (C92, slice-16.md), so
        # this checks the formula, never one budget's value or a floor under it.
        for budget in (java.FIXTURE_BUDGET, 1, 7):
            with mock.patch.object(java, "FIXTURE_BUDGET", budget):
                for n in (1, 2, 2000, 137383, 394011, budget - 1, budget, budget + 1, 10 * budget + 3):
                    if n < 1:
                        continue
                    self.assertEqual(java.fixture_items(n), max(1, budget // n), (budget, n))
                    self.assertGreaterEqual(java.fixture_items(n), 1, (budget, n))   # never 0
                # a role file longer than the budget: one entry per fixture file
                self.assertEqual(java.fixture_items(budget + 1), 1)

    def test_T46_go_and_python_define_no_split(self):
        from lang import go, python
        self.assertFalse(hasattr(go, "fixture_items"))
        self.assertFalse(hasattr(python, "fixture_items"))


def engine_accepts(rule_text, d):
    """does the engine load this rule file? (rc 7 and `Expected a string value`
    when a pattern scalar resolves to a number, boolean or null)"""
    r = d / "r.yaml"
    r.write_text(rule_text)
    fx = d / "A.java"
    fx.write_text("class A { void f() { Object a = x; } }\n")
    p = subprocess.run([ENGINE, "scan", "--config", str(r), str(fx)], capture_output=True, text=True)
    errs = [x for x in (p.stdout + p.stderr).splitlines() if "Invalid rule schema" in x]
    return p.returncode == 0 and not errs, "\n".join(errs) or p.stderr[-400:]


# Probed on the pinned engine (slice-7.md): written plain, each of these is
# refused as a pattern ("Expected a string value"); x, oN, _y, e1, _1e, _0b1 and
# True_ are read as strings.
ENGINE_NON_STRINGS = ("inf", "Inf", "INF", "nan", "NaN", "NAN", "infinity", "Infinity", "INFINITY",
                      "y", "Y", "n", "N", "yes", "YES", "No", "on", "OFF", "true", "TRUE", "null", "NULL",
                      "_1", "__1", "_1_000", "_1e5", "_0x1p3", "_inf", "in_f", "Inf_", "_nan_")
ENGINE_STRINGS = ("x", "oN", "_y", "e1", "_1e", "_0b1", "True_", "_null", "a", "ff", "cafe")


class AmbiguousNames(unittest.TestCase):

    @needs_engine
    def test_T47_every_scalar_the_engine_would_not_read_as_a_string_is_quoted(self):
        rules = [{"id": f"r{i}", "message": "m", "languages": ["java"], "severity": "INFO", "pattern": w}
                 for i, w in enumerate(ENGINE_NON_STRINGS + ENGINE_STRINGS)]
        text = generate.dump_rules(rules)
        with tmpdir() as d:
            ok, out = engine_accepts(text, pathlib.Path(d))
        self.assertTrue(ok, out)
        self.assertEqual([r["pattern"] for r in yaml.safe_load(text)["rules"]],
                         list(ENGINE_NON_STRINGS + ENGINE_STRINGS))

    def test_T47_names_read_as_strings_stay_plain(self):
        # Go's and Python's rule files do not move (T26): only the names the
        # engine misreads are quoted
        text = generate.dump_rules([{"pattern": w} for w in ENGINE_STRINGS])
        self.assertEqual(text.count("'"), 0, text)

    @needs_engine
    def test_T47_members_named_inf_nan_y_and_null_generate_rules_the_engine_accepts(self):
        rows = [("java.util.zip.InflaterInputStream.inf", "sink", "file-read"),
                ("jdk.incubator.vector.Float16.NaN", "config", "permission"),
                ("java.awt.Point.y", "sink", "file-write"),
                ("java.sql.JDBCType.NULL", "config", "permission")]
        with tmpdir() as d:
            d = pathlib.Path(d)
            passed, failed, untested = rule_tests(scratch_map(d, "jambig", rows), d)
            rules = "".join(r.read_text() for r in sorted((d / "rules" / "jambig").glob("*.yaml")))
        self.assertEqual((failed, untested), ([], []))
        self.assertEqual(passed, 2)
        for w in ("inf", "NaN", "y"):          # the inherited-field form: the bare name
            self.assertIn(f"- pattern: '{w}'\n", rules)


class CrossEntrySites(unittest.TestCase):

    @needs_engine
    def test_T48_a_holder_line_is_annotated_for_the_mapped_holder_field_too(self):
        # InputStream.read's holder form writes `System.in.read();`, a site of the
        # System.in entry too when both are in one role (red-team-5 finding 2)
        rows = [("java.lang.System.in", "source", "ipc"), ("java.io.InputStream.read", "source", "file-read")]
        with tmpdir() as d:
            d = pathlib.Path(d)
            passed, failed, untested = rule_tests(scratch_map(d, "jholder", rows), d)
            fx = "".join(f.read_text() for f in sorted((d / "tests" / "jholder" / "generated").rglob("*.java")))
        self.assertEqual((failed, untested), ([], []))
        lines = fx.splitlines()
        i = next(i for i, x in enumerate(lines) if x.strip() == "System.in.read();")
        self.assertEqual(set(lines[i - 1].split("ruleid: ")[1].split(", ")),
                         {"poi-java-source-ipc--java-lang-System-in",
                          "poi-java-source-file-read--java-io-InputStream-read"})

    @needs_engine
    def test_T48_an_interfaces_var_line_is_no_site_of_the_interface_entry(self):
        # `var v = new I();` is written for an interface I's instance method; the
        # entry for I matches only `new I() { ... }` (C32), so the line is not its site
        rows = [("java.io.Closeable", "sink", "file-write"), ("java.io.Closeable.close", "sink", "file-write")]
        with tmpdir() as d:
            d = pathlib.Path(d)
            passed, failed, untested = rule_tests(scratch_map(d, "jiface", rows), d)
        self.assertEqual((failed, untested), ([], []))
        self.assertGreater(passed, 0)

    @needs_engine
    def test_T48_an_entrys_fixture_never_imports_two_types_of_one_simple_name(self):
        # with every java.io subtype's write mapped, the first receiver left after
        # java.io.OutputStream is org.omg.CORBA.portable.OutputStream: importing
        # both makes `new OutputStream()` the CORBA type, no site of the class entry
        # (found by the slice 7 stress run)
        from common import load_surface
        surface = load_surface("coverage/java-api-surface.txt")
        idx = java.Index(surface)
        subs = [s for s in idx.subtypes("java.io.OutputStream") if s.startswith("java.io.") and f"{s}.write" in surface]
        rows = [("java.io.OutputStream", "sink", "file-write")] + [(f"{s}.write", "sink", "file-write") for s in subs]
        with tmpdir() as d:
            d = pathlib.Path(d)
            passed, failed, untested = rule_tests(scratch_map(d, "jqual", rows), d)
            imports = [re.findall(r"^import (\S+);", f.read_text(), re.M)
                       for f in (d / "tests" / "jqual" / "generated").rglob("*.java")]
        self.assertEqual((failed, untested), ([], []))
        for imp in imports:
            names = [x.rpartition(".")[2] for x in imp]
            self.assertEqual(len(names), len(set(names)), imp)


if __name__ == "__main__":
    unittest.main()
