"""
tools/oracle/go: the `--bindings` smoke test (release 03 Test plan BIND-0, BIND-1;
C38, C39), and the shared sidecar check of tests/tools/bindings_check.py.

Building the Go oracle fetches golang.org/x/tools from the Go module proxy, so
the oracle tests skip unless GO_REQUIRED=1 (make go-test), and under it a
missing `go` is an error; make check stays without the module download.
"""
import json, os, pathlib, shutil, subprocess, sys, tempfile, unittest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from bindings_check import sidecar_problems, tree  # noqa: E402

GO_REQUIRED = bool(os.environ.get("GO_REQUIRED"))
GO = shutil.which("go")
if GO_REQUIRED and GO is None:
    raise RuntimeError("GO_REQUIRED=1 and no `go` on PATH")
needs_go = unittest.skipUnless(GO_REQUIRED, "GO_REQUIRED unset: building the Go oracle fetches "
                                            "golang.org/x/tools (make go-test sets it)")

# One file with one call to a project function, and one stdlib call so the TSV has a site;
# UTF-8 before the call, so a span counted in characters would land wrong.
GO_MOD = "module example.com/bindingsmoke\n\ngo 1.21\n"
MAIN_GO = ('package main\n\nimport "strings"\n\n'
           '// héllo: UTF-8 before the call\n'
           'func greet(name string) string { return "héllo " + name }\n\n'
           'func main() { println(strings.ToUpper(greet("wörld"))) }\n')


@needs_go
class GoSidecar(unittest.TestCase):
    """BIND-1: standard output is byte-identical with and without --bindings, the
    sidecar passes C38, and a run creates the sidecar and nothing else"""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = pathlib.Path(cls.tmp.name)
        cls.oracle = d / "bin" / "oracle"
        assert GO is not None                 # needs_go: GO_REQUIRED and a go on PATH
        b = subprocess.run([GO, "build", "-C", str(ROOT / "tools/oracle/go"), "-o", str(cls.oracle), "."],
                           capture_output=True, text=True, timeout=1800)
        if b.returncode != 0:
            raise AssertionError(f"go build of the oracle failed: {b.stderr[-2000:]}")
        cls.root, cls.out = d / "root", d / "out"
        cls.root.mkdir()
        cls.out.mkdir()
        (cls.root / "go.mod").write_text(GO_MOD)
        (cls.root / "main.go").write_bytes(MAIN_GO.encode("utf-8"))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def oracle_run(self, *args):
        return subprocess.run([str(self.oracle), *args, "./..."], cwd=self.root,
                              capture_output=True, timeout=900)

    def test_BIND_1_stdout_unchanged_and_the_sidecar_binds_the_project_call(self):
        before = (tree(self.root), tree(self.out))
        plain = self.oracle_run()
        self.assertEqual(plain.returncode, 0, plain.stderr)
        self.assertIn(b"#file\t-\tmain.go\t1\n", plain.stdout)
        self.assertIn(b"strings.ToUpper\tcall\tmain.go\t8\n", plain.stdout)
        self.assertEqual((tree(self.root), tree(self.out)), before)
        sidecar = self.out / "bindings.json"
        with_flag = self.oracle_run("--bindings", str(sidecar))
        self.assertEqual(with_flag.returncode, 0, with_flag.stderr)
        self.assertEqual(with_flag.stdout, plain.stdout)
        self.assertEqual((tree(self.root), tree(self.out)), (before[0], ["bindings.json"]))
        self.assertEqual(sidecar_problems(sidecar, "go", self.root), [])
        doc = json.loads(sidecar.read_text(encoding="utf-8"))
        text = MAIN_GO.encode("utf-8")

        def source(span):
            self.assertEqual(span["file"], "main.go")
            return text[span["start"]:span["end"]].decode("utf-8")

        bound = [f for f in doc["frames"] if f["dispatch"] == "static-declaration"]
        self.assertEqual(len(bound), 1, doc["frames"])
        self.assertEqual(bound[0]["target"]["name"], "example.com/bindingsmoke.greet")
        self.assertEqual(source(bound[0]["call"]), 'greet("wörld")')
        self.assertEqual(source(bound[0]["arguments"][0]["source"]), '"wörld"')
        self.assertEqual(source(bound[0]["target"]["parameters"][0]["source"]), "name")


class Gate(unittest.TestCase):
    """BIND-0: the oracle tests skip, naming GO_REQUIRED, unless it is set; set, a
    missing `go` is an error. Each case runs this module's GoSidecar alone, in a child"""

    def child(self, env):
        return subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", str(HERE),
                               "-p", "test_oracle_go.py", "-k", "GoSidecar", "-v"],
                              cwd=ROOT, env=env, capture_output=True, text=True, timeout=300)

    def test_unset_GO_REQUIRED_skips_the_oracle_tests_naming_it(self):
        env = {k: v for k, v in os.environ.items() if k != "GO_REQUIRED"}
        p = self.child(env)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertRegex(p.stderr, r"\.\.\. skipped '[^'\n]*GO_REQUIRED[^'\n]*'")
        self.assertRegex(p.stderr, r"OK \(skipped=1\)")

    def test_GO_REQUIRED_with_no_go_on_PATH_is_an_error_naming_go(self):
        path = "/usr/bin:/bin"
        self.assertIsNone(shutil.which("go", path=path), "this check needs a PATH without go")
        env = {k: v for k, v in os.environ.items() if k != "PATH"}
        env.update(GO_REQUIRED="1", PATH=path)
        p = self.child(env)
        self.assertNotEqual(p.returncode, 0, p.stderr)
        self.assertIn("GO_REQUIRED=1 and no `go` on PATH", p.stderr)


class SidecarCheck(unittest.TestCase):
    """C38's check finds a broken sidecar: it is not vacuous"""

    def test_a_wrong_language_a_missing_field_and_a_span_past_the_end_are_each_named(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            (root / "a.go").write_bytes("é\n".encode())             # 3 bytes
            frame = {"backend": "b", "dispatch": "unresolved", "receiver": "unresolved",
                     "call": {"file": "a.go", "start": 0, "end": 4}, "arguments": [], "gaps": []}
            sidecar = root / "s.json"
            sidecar.write_text(json.dumps({"schemaVersion": 1, "language": "python", "frames": [frame]}))
            problems = sidecar_problems(sidecar, "go", root)
        self.assertEqual(len(problems), 3, problems)
        self.assertTrue(any("language" in p for p in problems), problems)
        self.assertTrue(any("target" in p for p in problems), problems)
        self.assertTrue(any("a.go" in p and "3" in p for p in problems), problems)

    def test_a_span_outside_the_root_and_a_sidecar_with_no_span_are_named(self):
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            frame = {"backend": "b", "dispatch": "unresolved", "receiver": "unresolved", "target": None,
                     "call": {"file": "../x.go", "start": 0, "end": 0}, "arguments": [], "gaps": []}
            sidecar = root / "s.json"
            sidecar.write_text(json.dumps({"schemaVersion": 1, "language": "go", "frames": [frame]}))
            problems = sidecar_problems(sidecar, "go", root)
            self.assertEqual(len(problems), 1, problems)
            self.assertIn("'../x.go'", problems[0])
            self.assertIn("not a file under the source root", problems[0])
            sidecar.write_text(json.dumps({"schemaVersion": 1, "language": "go", "frames": []}))
            problems = sidecar_problems(sidecar, "go", root)
            self.assertEqual(len(problems), 1, problems)
            self.assertIn("no span", problems[0])
