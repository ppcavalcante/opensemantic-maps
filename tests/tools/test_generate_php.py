"""
build/generate.py on PHP maps (php-map 03 Test plan P4, P4b, P5a, P5): engine-legal,
injective rule ids (C23, C50), the tracer rule (C107), and rules whose encoded ids load
in the engine (C23).

The engine test needs the pinned engine; PHP_REQUIRED=1 (make php-test) makes its
absence an error instead of a skip.
"""
import os, pathlib, re, subprocess, sys, tempfile, types, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
try:
    import yaml  # noqa: F401
except ImportError:
    raise unittest.SkipTest("needs PyYAML: runs under make unit (.venv)")
sys.path.insert(0, str(ROOT / "build"))
import generate  # noqa: E402
from common import load_surface  # noqa: E402

FIXTURES = ROOT / "tests" / "tools" / "fixtures" / "php-map"
SURFACE = "coverage/php-api-surface.txt"
FIXTURE_SURFACE = "tests/tools/fixtures/php-map/surface.txt"
SCRATCH = ROOT / "scan-results" / "php-map" / "test-generate-php"


def engine():
    """the pinned engine, as tools/_common.sh resolves it, or None"""
    r = subprocess.run(["bash", "-c", "source tools/_common.sh; resolve_engine"], cwd=ROOT,
                       capture_output=True, text=True)
    path = r.stdout.strip()
    return path if r.returncode == 0 and os.access(path, os.X_OK) else None


ENGINE = engine()
if ENGINE is None and os.environ.get("PHP_REQUIRED"):
    raise RuntimeError("PHP_REQUIRED=1 and the pinned engine is absent")
needs_engine = unittest.skipUnless(ENGINE, "needs the pinned engine")


class RuleIds(unittest.TestCase):

    def test_PHP_P4_php_ids_are_encoded_into_the_engine_alphabet_and_injective(self):
        surface = SURFACE if (ROOT / SURFACE).exists() else FIXTURE_SURFACE
        ids = list(load_surface(surface))
        lab = {"role": "sink", "facet": "process-exec"}
        rids = {}
        for api in ids:
            rid = generate.rule_id("php", lab, api)
            self.assertRegex(rid, r"^poi-php-[A-Za-z0-9_-]+$", api)
            self.assertNotIn(rid, rids, (api, rids.get(rid)))
            rids[rid] = api
        for a, b in (("a\\b", "a_x5c_b"), ("$_GET", "_D__GET"), ("php://x", "php_c_s_sx")):
            self.assertNotEqual(generate.rule_id("php", lab, a), generate.rule_id("php", lab, b), (a, b))
        self.assertEqual(generate.rule_id("php", lab, "standard.exec"), "poi-php-sink-process-exec--standard-exec")
        self.assertEqual(generate.rule_id("php", lab, "superglobals.$_GET"),
                         "poi-php-sink-process-exec--superglobals-_D__GET")
        # T21's Go, Python and Java ids are unchanged by the per-language hook
        for lang, api, rid in (("go", "net/http.Client.Do", "poi-go-sink-net-outbound--net_http-Client-Do"),
                               ("python", "os.path.join", "poi-python-sink-net-outbound--os-path-join"),
                               ("java", "java.io.File.delete", "poi-java-sink-net-outbound--java-io-File-delete")):
            self.assertEqual(generate.rule_id(lang, {"role": "sink", "facet": "net-outbound"}, api), rid)

    def test_PHP_P4b_an_id_outside_the_engine_alphabet_is_refused_naming_the_api(self):
        stub = types.ModuleType("lang.zzstub")
        stub.rule_id_part = lambda api: "a:b"
        sys.modules["lang.zzstub"] = stub
        self.addCleanup(sys.modules.pop, "lang.zzstub")
        with self.assertRaisesRegex(ValueError, r"^some\.api: rule id 'poi-zzstub-sink-sql--a:b' is outside"):
            generate.rule_id("zzstub", {"role": "sink", "facet": "sql"}, "some.api")


class Tracer(unittest.TestCase):

    @needs_engine
    def test_PHP_P5a_the_generated_standard_exec_rule_loads_in_the_engine_and_its_fixture_passes(self):
        SCRATCH.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=SCRATCH) as d:
            d = pathlib.Path(d)
            stem = generate.build(FIXTURES / "tracer.yaml", d)
            rules = sorted((d / "rules" / stem).glob("*.yaml"))
            fixtures = sorted((d / "tests" / stem / "generated" / "poi-sink").iterdir())
            self.assertEqual([r.name for r in rules], ["poi-sink.yaml"])
            self.assertEqual([f.suffix for f in fixtures], [".php"])
            text = rules[0].read_text()
            fx = fixtures[0].read_text()
            p = subprocess.run([ENGINE, "scan", "--test", "--timeout", "0", "--config", str(rules[0]),
                                str(fixtures[0])], capture_output=True, text=True, timeout=600)
        rid = "poi-php-sink-process-exec--standard-exec"
        self.assertEqual(re.findall(r"^- id: (\S+)", text, re.M), [rid])
        self.assertIn("languages:\n  - php\n", text)
        self.assertIn(f"// ruleid: {rid}\n", fx)          # a positive the harness checks
        self.assertIn(f"// ok: {rid}\n", fx)              # and a look-alike it must not match
        self.assertIn("All tests passed", p.stdout + p.stderr, p.stdout[-2000:] + p.stderr[-2000:])

    @needs_engine
    def test_PHP_P5_rules_with_encoded_ids_load_in_the_engine_and_their_fixtures_pass(self):
        SCRATCH.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=SCRATCH) as d:
            d = pathlib.Path(d)
            stem = generate.build(FIXTURES / "encoded-ids.yaml", d)
            ids, runs = [], []
            for rules in sorted((d / "rules" / stem).glob("poi-*.yaml")):
                text = rules.read_text()
                ids += re.findall(r"^- id: (\S+)", text, re.M)
                for fx in sorted((d / "tests" / stem / "generated" / rules.stem).iterdir()):
                    p = subprocess.run([ENGINE, "scan", "--test", "--timeout", "0", "--config", str(rules), str(fx)],
                                       capture_output=True, text=True, timeout=600)
                    runs.append((fx.name, fx.read_text(), p.stdout + p.stderr))
        want = [("random.Random\\Randomizer.getInt", "crypto", "rng"), ("stream.php://input", "source", "http-request"),
                ("superglobals.$_GET", "source", "http-request")]
        self.assertEqual(sorted(ids), sorted(generate.rule_id("php", {"role": r, "facet": f}, api) for api, r, f in want))
        self.assertTrue(runs)
        for name, fx, out in runs:
            self.assertIn("All tests passed", out, f"{name}:\n{fx}\n{out[-2000:]}")
        expected = {i for _, fx, _ in runs for i in re.findall(r"ruleid: ([^\s,]+)", fx)}
        self.assertEqual(expected, set(ids))


if __name__ == "__main__":
    unittest.main()
