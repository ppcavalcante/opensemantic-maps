"""
docs/plans/java-map/evidence/crosscheck-java.py (java-map T41, C28): the
bundled Java rules' names, resolved against the Java surface into buckets, on a
fixture rules directory, with the committed surface and a fixed scratch map
(MAP_TEXT, written once per run), so the expected states do not move as the
classification slices decide ids in maps/java.yaml (java-map C86).
"""
import pathlib, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "docs/plans/java-map/evidence/crosscheck-java.py"
PY = str(ROOT / ".venv/bin/python") if (ROOT / ".venv/bin/python").exists() else sys.executable

RULES = """\
rules:
  - id: names
    languages: [java]
    severity: INFO
    message: new NotAName(...) is never read from a message
    metadata: {note: "javax.Nope.never"}
    patterns:
      - pattern-either:
          - pattern: java.lang.Runtime.getRuntime().exec(...)
          - pattern: new ProcessBuilder(...)
          - pattern: System.getProperty("x")
          - pattern: (List<$T> $L).add(...)
          - pattern: (HttpServletRequest $REQ).getParameter(...)
          - pattern: $F.setAttribute(XMLConstants.ACCESS_EXTERNAL_DTD, "")
          - pattern: $X.readObject(...)
  - id: not-java
    languages: [python]
    severity: INFO
    message: m
    pattern: new Ignored(...)
"""


# The map the expectations below are written against: the seed map's state for
# the names RULES uses. System.getProperty is mapped; java.lang.ProcessBuilder,
# Runtime and Runtime.getRuntime are neither mapped nor excluded (unreviewed).
MAP_TEXT = """\
lang: java
surface: coverage/java-api-surface.txt
entries:
  - {api: java.lang.System.getProperty, role: source, facet: env}
exclusions: []
"""
_MAP = {}


def setUpModule():
    _MAP["dir"] = tempfile.TemporaryDirectory()
    _MAP["path"] = pathlib.Path(_MAP["dir"].name) / "java.yaml"
    _MAP["path"].write_text(MAP_TEXT)


def tearDownModule():
    _MAP.pop("dir").cleanup()


def run(rules_dir, *extra):
    return subprocess.run([PY, str(SCRIPT), "--map", str(_MAP["path"]), "--surface", "coverage/java-api-surface.txt",
                           "--rules", str(rules_dir), *extra], capture_output=True, text=True, cwd=ROOT, timeout=300)


class CrossCheck(unittest.TestCase):

    def test_T41_each_name_in_its_bucket_with_every_count(self):
        with tempfile.TemporaryDirectory() as d:
            (pathlib.Path(d) / "sub").mkdir()
            (pathlib.Path(d) / "sub/r.yaml").write_text(RULES)
            r = run(d)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.splitlines(), [
            "unique-jdk\t3", "ambiguous\t1", "absent\t1", "constant\t1", "member-only\t2",
            "unique-jdk\tProcessBuilder\tjava.lang.ProcessBuilder\tunreviewed",
            "unique-jdk\tSystem.getProperty\tjava.lang.System.getProperty\tmapped",
            "unique-jdk\tjava.lang.Runtime.getRuntime\tjava.lang.Runtime.getRuntime\tunreviewed",
            "ambiguous\tList\tjava.awt.List,java.util.List\t-",
            "absent\tHttpServletRequest\t-\t-",
            "constant\tXMLConstants.ACCESS_EXTERNAL_DTD\tjavax.xml.XMLConstants\t-",
            "member-only\treadObject\t-\t-",
            "member-only\tsetAttribute\t-\t-",
            "in-scope names the map cannot classify: 2",
        ])

    def test_T41_odd_rule_shapes_neither_crash_nor_vanish(self):
        odd = """\
rules:
  - id: scalar-language
    languages: java
    severity: INFO
    message: m
    pattern: new ProcessBuilder(...)
  - id: odd-type
    languages: [java]
    severity: INFO
    message: m
    patterns:
      - pattern: (Runtime $R).exec(...)
      - metavariable-type: "$R"
      - metavariable-type: [Runtime]
"""
        with tempfile.TemporaryDirectory() as d:
            (pathlib.Path(d) / "r.yaml").write_text(odd)
            r = run(d)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("unique-jdk\tProcessBuilder\tjava.lang.ProcessBuilder\tunreviewed", r.stdout.splitlines())
        self.assertIn("unique-jdk\tRuntime\tjava.lang.Runtime\tunreviewed", r.stdout.splitlines())

    def type_rule(self, mtype):
        return ("rules:\n  - id: t\n    languages: [java]\n    severity: INFO\n    message: m\n"
                "    patterns:\n      - pattern: $R.exec(...)\n      - metavariable-type:\n"
                f"          metavariable: $R\n          {mtype}\n")

    def names(self, text):
        with tempfile.TemporaryDirectory() as d:
            (pathlib.Path(d) / "r.yaml").write_text(text)
            r = run(d)
        self.assertEqual(r.returncode, 0, r.stderr)
        return [l for l in r.stdout.splitlines() if l.count("\t") == 3]

    def test_T41_a_scalar_types_is_one_name(self):
        self.assertEqual(self.names(self.type_rule("types: Runtime")),
                         ["unique-jdk\tRuntime\tjava.lang.Runtime\tunreviewed", "member-only\texec\t-\t-"])

    def test_T41_a_list_type_is_read_name_by_name(self):
        self.assertEqual(self.names(self.type_rule("type: [Runtime, java.lang.ProcessBuilder]")),
                         ["unique-jdk\tRuntime\tjava.lang.Runtime\tunreviewed",
                          "unique-jdk\tjava.lang.ProcessBuilder\tjava.lang.ProcessBuilder\tunreviewed",
                          "member-only\texec\t-\t-"])

    def test_T41_unreadable_rule_files_are_skipped_and_counted(self):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            (d / "r.yaml").write_text(RULES)
            (d / "dir.yaml").mkdir()
            (d / "gone.yaml").symlink_to(d / "nowhere.yaml")
            r = run(d)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("in-scope names the map cannot classify: 2", r.stdout)
        self.assertIn("skipped 2 rule files or rules that do not read", r.stderr)

    def test_T41_nesting_too_deep_is_a_clean_refusal(self):
        deep = "rules:\n  - id: d\n    languages: [java]\n    pattern-either: " + "[" * 3000 + "x" + "]" * 3000 + "\n"
        with tempfile.TemporaryDirectory() as d:
            (pathlib.Path(d) / "r.yaml").write_text(deep)
            r = run(d)
        self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr[-300:])
        self.assertIn("nesting too deep", r.stderr)
        self.assertNotIn("Traceback", r.stderr)

    def test_T41_a_languages_value_that_is_no_list_or_string_is_not_java(self):
        rules = RULES.replace("languages: [python]", "languages: 5")
        with tempfile.TemporaryDirectory() as d:
            (pathlib.Path(d) / "r.yaml").write_text(rules)
            r = run(d)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("in-scope names the map cannot classify: 2", r.stdout)
        self.assertNotIn("Ignored", r.stdout)
        self.assertIn("skipped 1 rule", r.stderr)

    def test_T41_a_rules_value_that_is_no_list_is_skipped_and_counted(self):
        with tempfile.TemporaryDirectory() as d:
            (pathlib.Path(d) / "r.yaml").write_text(RULES)
            (pathlib.Path(d) / "five.yaml").write_text("rules: 5\n")
            (pathlib.Path(d) / "map.yaml").write_text("rules: {id: x}\n")
            r = run(d)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("in-scope names the map cannot classify: 2", r.stdout)
        self.assertIn("skipped 2 rule files or rules that do not read", r.stderr)

    def test_T41_a_rules_directory_with_no_java_rule_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            r = run(d)
            self.assertEqual((r.returncode, r.stdout), (1, ""))
            self.assertIn("no Java rule", r.stderr)
            (pathlib.Path(d) / "p.yaml").write_text("rules:\n- id: x\n  languages: [python]\n  pattern: f()\n")
            r = run(d)
            self.assertEqual((r.returncode, r.stdout), (1, ""))

    def test_T41_a_map_or_surface_that_does_not_load_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            (pathlib.Path(d) / "r.yaml").write_text(RULES)
            for args in (("--map", "maps/nope.yaml"), ("--surface", "coverage/nope.txt")):
                with self.subTest(args[0]):
                    r = subprocess.run([PY, str(SCRIPT), "--map", str(_MAP["path"]), "--surface",
                                        "coverage/java-api-surface.txt", "--rules", d, *args],
                                       capture_output=True, text=True, cwd=ROOT, timeout=300)
                    self.assertEqual((r.returncode, r.stdout), (1, ""), r.stderr)


if __name__ == "__main__":
    unittest.main()
