"""
build/generate.py on C# maps (csharp-map 03 Test plan S4, S14a; C27, C69, C109): rule ids in
the engine's alphabet and injective over the whole surface, and the slice 1 tracer rule
(`System.IO.File.ReadAllText`, form 1), which loads in the engine with 0 errors and passes its
fixture through tools/test-rules.sh.

The engine tests need the pinned engine; CSHARP_REQUIRED=1 (make csharp-test) makes its
absence, or the committed surface's, an error instead of a skip.
"""
import json, os, pathlib, re, shutil, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
try:
    import yaml  # noqa: F401
except ImportError:
    raise unittest.SkipTest("needs PyYAML: runs under make unit (.venv)")
sys.path.insert(0, str(ROOT / "build"))
import generate  # noqa: E402
from common import load_surface  # noqa: E402

FIXTURES = ROOT / "tests" / "tools" / "fixtures" / "csharp-map"
SURFACE = "coverage/csharp-api-surface.txt"
SCRATCH = ROOT / "scan-results" / "csharp-map" / "test-generate-csharp"
REQUIRED = bool(os.environ.get("CSHARP_REQUIRED"))


def engine():
    """the pinned engine, as tools/_common.sh resolves it, or None"""
    r = subprocess.run(["bash", "-c", "source tools/_common.sh; resolve_engine"], cwd=ROOT,
                       capture_output=True, text=True)
    path = r.stdout.strip()
    return path if r.returncode == 0 and os.access(path, os.X_OK) else None


ENGINE = engine()
LAB = {"role": "sink", "facet": "file-read"}


def require(test, **what):
    """`what` ({name: predicate}), checked when the test runs: a skip, or under CSHARP_REQUIRED=1
    (make csharp-test) a failure"""
    missing = [n for n, ok in what.items() if not ok()]
    if missing:
        msg = "needs " + ", ".join(missing)
        if REQUIRED:
            test.fail(f"CSHARP_REQUIRED=1 and the test {msg}")
        test.skipTest(msg)


HAVE_ENGINE = lambda: ENGINE is not None                                         # noqa: E731
HAVE_SURFACE = lambda: (ROOT / SURFACE).exists()                                 # noqa: E731
LAB = {"role": "sink", "facet": "file-read"}


class RuleIds(unittest.TestCase):

    def test_CS_S4_every_surface_id_gives_an_injective_rule_id_in_the_engine_alphabet(self):
        # ids differing only in a backtick, `<`, `+` or the backtick's own escape stay apart
        for group in (("A.List`1.Add", "A.List1.Add", "A.List<1.Add", "A.List+1.Add", "A.List_x60_1.Add"),
                      ("A.B_C", "A.B.C", "A.B__C")):
            got = [generate.rule_id("csharp", LAB, a) for a in group]
            self.assertEqual(len(set(got)), len(group), dict(zip(group, got)))
        self.assertEqual(generate.rule_id("csharp", LAB, "System.Collections.Generic.List`1.Add"),
                         "poi-csharp-sink-file-read--System-Collections-Generic-List_x60_1-Add")
        # Go, Python, Java and PHP ids are unchanged by the C# encoder
        for lang, api, rid in (("go", "net/http.Client.Do", "poi-go-sink-net-outbound--net_http-Client-Do"),
                               ("python", "os.path.join", "poi-python-sink-net-outbound--os-path-join"),
                               ("java", "java.io.File.delete", "poi-java-sink-net-outbound--java-io-File-delete"),
                               ("php", "standard.exec", "poi-php-sink-net-outbound--standard-exec")):
            self.assertEqual(generate.rule_id(lang, {"role": "sink", "facet": "net-outbound"}, api), rid)
        # every fixture name and every surface id: in the alphabet, and no two the same
        ids = [ln.split("\t", 1)[0] for ln in (FIXTURES / "surface.txt").read_text().splitlines()
               if ln and not ln.startswith("#")]
        require(self, surface=HAVE_SURFACE)
        surface = list(load_surface(SURFACE))
        self.assertGreater(len(surface), 40000)
        rids = {}
        for api in ids + surface:
            rid = generate.rule_id("csharp", LAB, api)
            self.assertRegex(rid, r"^[A-Za-z0-9._-]+$", api)
            self.assertTrue(rid.startswith("poi-csharp-sink-file-read--"), rid)
            self.assertEqual(rids.setdefault(rid, api), api, rid)


class Tracer(unittest.TestCase):

    def build(self, d):
        stem = generate.build(FIXTURES / "tracer.yaml", d)
        rules = sorted((d / "rules" / stem).glob("*.yaml"))
        fixtures = sorted((d / "tests" / stem / "generated" / "poi-sink").iterdir())
        return stem, rules, fixtures

    def test_CS_S4_the_tracer_rule_loads_in_the_engine_with_no_error(self):
        require(self, engine=HAVE_ENGINE)
        SCRATCH.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=SCRATCH) as d:
            _, rules, fixtures = self.build(pathlib.Path(d))
            p = subprocess.run([ENGINE, "scan", "--json", "--timeout", "0", "--config", str(rules[0]), str(fixtures[0])],
                               capture_output=True, text=True, timeout=600)
            out = json.loads(p.stdout)
            fx = fixtures[0].read_text()
        self.assertEqual(out["errors"], [], p.stderr[-2000:])
        want = [n for n, line in enumerate(fx.splitlines(), 1) if n > 1 and "ruleid:" in fx.splitlines()[n - 2]]
        self.assertEqual(sorted(r["start"]["line"] for r in out["results"]), want)
        self.assertEqual(len(want), 3)

    def test_CS_S14a_the_tracer_rule_passes_its_fixture_through_test_rules(self):
        require(self, engine=HAVE_ENGINE)
        SCRATCH.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=SCRATCH) as d:
            repo = pathlib.Path(d)
            stem, rules, fixtures = self.build(repo)
            (repo / "tools").mkdir()
            for f in ("test-rules.sh", "_common.sh", "limit.py"):
                shutil.copy2(ROOT / "tools" / f, repo / "tools" / f)
            text, fx = rules[0].read_text(), fixtures[0].read_text()
            r = subprocess.run(["bash", str(repo / "tools/test-rules.sh")], capture_output=True, text=True,
                               env=dict(os.environ, OPENGREP_BIN=ENGINE), timeout=900)
        rid = "poi-csharp-sink-file-read--System-IO-File-ReadAllText"
        self.assertEqual((stem, [p.name for p in rules], [p.name for p in fixtures]),
                         ("tracer", ["poi-sink.yaml"], ["01.cs"]))
        self.assertEqual(re.findall(r"^- id: (\S+)", text, re.M), [rid])
        self.assertIn("languages:\n  - csharp\n", text)
        for spelling in ("File.ReadAllText(...)", "System.IO.File.ReadAllText(...)",
                         "global::System.IO.File.ReadAllText(...)"):
            self.assertIn(f"  - pattern: {spelling}\n", text)
        for line in ("File.ReadAllText(p);", "System.IO.File.ReadAllText(p);", "global::System.IO.File.ReadAllText(p);"):
            self.assertIn(f"        // ruleid: {rid}\n        {line}\n", fx)
        self.assertEqual(fx.count(f"// ok: {rid}\n"), 2)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("  ok tracer/poi-sink  generated/poi-sink/01.cs\n", r.stdout)
        self.assertIn("--- passed=1 failed=0 no-fixture=0 ---", r.stdout)


if __name__ == "__main__":
    unittest.main()
