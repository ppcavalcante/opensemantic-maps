"""
The Makefile's C# regress (csharp-map 03 `Makefile`, Test plan S69, S70a, S70b, S81, S82, S83c,
S87; C73, C81, C82, C86, C94 (3), C105, C113, C117; invariant `one-launcher`).

The dry-run rows read `make -n regress-csharp` with the repository Makefile, never run it. The
fixture rows run `make regress-csharp` for real on one fixture corpus: the corpus, its
corpus.yaml, its lock and dependency tree, the scratch directory and, where a case changes them,
a clone of the packs are the test's; CS_MAPS stays the committed seed map, and the oracle is a
stub passed as CSHARP_ORACLE on make's command line (C86). The stub writes a TSV in the oracle's
own shape and a shadow with its manifest into --run, as `launch.py oracle` does. The packs are
the verified `.csharp-packs/` (`make csharp-packs`); S70b fetches them from api.nuget.org into a
fresh directory and runs only under CSHARP_NETWORK=1. CSHARP_REQUIRED=1 (make csharp-test) makes
a missing engine or packs tree an error instead of a skip.
"""
import hashlib, json, os, pathlib, re, shutil, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "tools"))
import csdeps  # noqa: E402
from test_regress import errors, git  # noqa: E402

# the nested make must not join an outer make's jobserver or inherit its flags
MAKE_ENV = {k: v for k, v in os.environ.items() if k not in ("MAKEFLAGS", "MFLAGS", "MAKELEVEL")}
PY = str(ROOT / ".venv/bin/python")
PACKS = ROOT / ".csharp-packs"
SCRATCH = ROOT / "scan-results"
REQUIRED = bool(os.environ.get("CSHARP_REQUIRED"))
NETWORK = bool(os.environ.get("CSHARP_NETWORK"))
REAL_GIT = shutil.which("git")
SURFACE = ROOT / "coverage/csharp-api-surface.txt"
DOTNET_REF = re.search(r"^# dotnet-ref: ([0-9a-f]{64}) (\S+)$", SURFACE.read_text(), re.M)


def engine():
    r = subprocess.run(["bash", "-c", "source tools/_common.sh; resolve_engine"], cwd=ROOT, capture_output=True, text=True)
    path = r.stdout.strip()
    return path if r.returncode == 0 and os.access(path, os.X_OK) else None


ENGINE = engine()


def require(test, **what):
    missing = [n for n, ok in what.items() if not ok]
    if missing:
        if REQUIRED:
            test.fail("CSHARP_REQUIRED=1 and the test needs " + ", ".join(missing))
        test.skipTest("needs " + ", ".join(missing))


def dry_run(cwd=ROOT, *overrides, env=None):
    p = subprocess.run(["make", "-n", "-C", str(cwd), "-f", str(ROOT / "Makefile"), "regress-csharp", *overrides],
                       env=dict(MAKE_ENV, **(env or {})), capture_output=True, text=True, timeout=120)
    if p.returncode != 0:
        raise AssertionError(f"make -n regress-csharp exited {p.returncode}: {p.stderr}")
    return p.stdout


class DryRun(unittest.TestCase):
    """S81, S87 and `one-launcher`: the printed recipe"""

    def test_CS_S81_the_recipe_holds_exactly_one_trap(self):
        out = dry_run()
        self.assertEqual(len(re.findall(r"\btrap\b", out)), 1, out)
        self.assertIn("' EXIT; ", out)

    def test_CS_S87_the_oracle_comes_from_the_makefile_not_the_environment(self):
        out = dry_run(env={"CSHARP_ORACLE": "/bin/true"})
        self.assertIn("-I tools/oracle/csharp/launch.py oracle --dotnet ", out)
        self.assertNotIn("/bin/true", out)
        out = dry_run(ROOT, "CSHARP_ORACLE=stub")
        self.assertIn("stub oracle --dotnet ", out)
        self.assertNotIn("tools/oracle/csharp/launch.py oracle", out)

    def test_CS_INV_one_launcher_no_recipe_runs_dotnet_but_through_launch_py(self):
        # C41: the SDK's dotnet is named only as the `--dotnet` argument of launch.py (or of
        # surface_csharp.py, which passes it to launch.py), never run by a recipe
        dotnet = re.search(r"^DOTNET_BIN := (\S+)$", (ROOT / "Makefile").read_text(), re.M).group(1)
        for target in ("regress-csharp", "csharp-tool", "csharp-packs", "csharp-deps", "surface-csharp"):
            with self.subTest(target):
                p = subprocess.run(["make", "-n", "-B", "-C", str(ROOT), target], env=MAKE_ENV, capture_output=True,
                                   text=True, timeout=120)
                self.assertEqual(p.returncode, 0, p.stderr)
                for m in re.finditer(re.escape(dotnet), p.stdout):
                    before = p.stdout[max(0, m.start() - 10):m.start()]
                    self.assertRegex(before, r'--dotnet "?$', p.stdout[max(0, m.start() - 200):m.end() + 20])
                self.assertNotRegex(p.stdout, r"(^|[;&|]\s*)dotnet\s", p.stdout)


# ── the fixture corpus ───────────────────────────────────────────────────────────────────────
# A command made in one method and used in another: the oracle types `cmd`, the map cannot (it
# comes from a project method). Sites, worked from the text: line 9 `req.Query` (HttpRequest.Query,
# a ref) and line 10 `cmd.ExecuteReaderAsync()` (a call); the view's line 3 (a call on Model.Cmd).
# The seed map reaches `req.Query` through its typed parameter -> 1/3; the oracle's receiver facts
# for `cmd` and `Model.Cmd` give the overlay the two calls -> 3/3. source-sink: `Repo.Run` holds the
# source alone with the map (0); with the overlay, the source and the query (1).
APP_CS = """\
using Microsoft.AspNetCore.Http;
using System.Data.Common;
public class Repo
{
    DbCommand Make() { return null; }
    public async void Run(HttpRequest req)
    {
        var cmd = Make();
        cmd.CommandText = req.Query["q"];
        await cmd.ExecuteReaderAsync();
    }
}
"""
VIEW = "@model M\n@{\n    Model.Cmd.ExecuteReaderAsync();\n}\n"
SHADOW = ("public class Views_Home_Index : Microsoft.AspNetCore.Mvc.Razor.RazorPage<M> { "
          "public override async System.Threading.Tasks.Task ExecuteAsync() {\n\n"
          "    Model.Cmd.ExecuteReaderAsync();\n} }\n")
MANIFEST = (f"view\t0.cs\tViews/Home/Index.cshtml\t4\nspan\t0.cs\t1\t1\t1\t{len(SHADOW.splitlines()[0]) + 1}\theader\n"
            f"span\t0.cs\t3\t1\t3\t{len(SHADOW.splitlines()[2]) + 1}\tcode\n")
DB = "System.Data.Common.DbCommand"


def app_tsv(extra=""):
    sha = hashlib.sha256(MANIFEST.encode()).hexdigest()
    return (f"#dotnet\t{DOTNET_REF.group(1)}\t{DOTNET_REF.group(2)}\t0\n#shadows\t{sha}\n"
            "#file\t-\tApp/Repo.cs\t1\n#file\t-\tViews/Home/Index.cshtml\t1\n"
            f"Microsoft.AspNetCore.Http.HttpRequest.Query\tref\tApp/Repo.cs\t9\n{DB}.ExecuteReaderAsync\tcall\tApp/Repo.cs\t10\n"
            f"{DB}.ExecuteReaderAsync\tcall\tViews/Home/Index.cshtml\t3\n"
            f"#fact\treceiver\tApp/Repo.cs\tcmd\t{DB}\n#fact\treceiver\tViews/Home/Index.cshtml\tModel.Cmd\t{DB}\n" + extra)


# the stub CSHARP_ORACLE: logs its argv, does what $STUB_DO says, writes the shadow and its
# manifest into --run/shadows and $STUB_TSV to --out, and exits 0
STUB = """\
import os, pathlib, shutil, sys, time
a = sys.argv[1:]
arg = lambda k: a[a.index(k) + 1]
log = os.environ["STUB_LOG"]
with open(log, "a") as f:
    f.write("oracle " + " ".join(a) + "\\n")
do = os.environ.get("STUB_DO", "")
if do == "sleep":
    time.sleep(30)
elif do == "git":
    with open(os.path.join(arg("--root"), ".git", "config"), "a") as f:
        f.write("\\n[core]\\n\\tfsmonitor = /tmp/x\\n")
elif do.startswith("touch "):
    with open(do[6:], "a") as f:
        f.write("x")
s = pathlib.Path(arg("--run")) / "shadows"
s.mkdir()
if do == "symlink":
    (s / "real").write_text(os.environ["STUB_SHADOW"])
    os.symlink("real", s / "0.cs")
else:
    (s / "0.cs").write_text(os.environ["STUB_SHADOW"])
if do == "stray":
    (s / "9.cs").write_text(os.environ["STUB_SHADOW"])
(s / "manifest.tsv").write_text(os.environ["STUB_MANIFEST"])
with open(log, "a") as f:
    f.write("oracle wrote\\n")
shutil.copyfile(os.environ["STUB_TSV"], arg("--out"))
"""


class Regress(unittest.TestCase):
    """`make regress-csharp` on a fixture corpus with a stub oracle"""

    def setUp(self):
        require(self, engine=ENGINE, packs=PACKS.is_dir())
        self._td = tempfile.TemporaryDirectory()
        self.tmp = pathlib.Path(self._td.name).resolve()
        self.name = f"tcs-{self._testMethodName[8:22].replace('_', '-').lower().strip('-')}-{os.getpid()}"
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
        self.packs = PACKS
        self.corpus()
        self.stub()

    def tearDown(self):
        for p in SCRATCH.glob(self.name + ".*"):
            p.unlink()
        for p in self.tmp.rglob("*"):
            if p.is_dir() and not p.is_symlink():
                p.chmod(0o700)
        self._td.cleanup()

    def corpus(self):
        r = self.cdir / self.name
        for rel, text in {"App/Repo.cs": APP_CS, "Views/Home/Index.cshtml": VIEW}.items():
            (r / rel).parent.mkdir(parents=True, exist_ok=True)
            (r / rel).write_text(text)
        git(r, "init", "--quiet")
        git(r, "add", "-A")
        git(r, "commit", "--quiet", "-m", "pin")
        self.config = self.tmp / "corpus.yaml"
        self.config.write_text(f'corpora:\n  - name: "{self.name}"\n    repo: "https://example.invalid/{self.name}"\n'
                               f'    commit: "{git(r, "rev-parse", "HEAD")}"\n    langs: ["csharp"]\n')
        # one locked package, laid out as csdeps.py fetch leaves it
        dll = b"MZ fixture"
        body = self.nupkg({"lib/net8.0/Fixture.Lib.dll": dll})
        import base64
        sha512 = base64.b64encode(hashlib.sha512(body).digest()).decode()
        (self.locks / f"{self.name}.lock").write_text(f"Fixture.Lib 1.0.0 {sha512} App/App.csproj lib/net8.0/Fixture.Lib.dll\n")
        top = self.deps / self.name / "fixture.lib" / "1.0.0"
        (top / "pack/lib/net8.0").mkdir(parents=True)
        (top / "fixture.lib.1.0.0.nupkg").write_bytes(body)
        (top / "pack/lib/net8.0/Fixture.Lib.dll").write_bytes(dll)
        (top / "manifest").write_text(csdeps.manifest_text({"lib/net8.0/Fixture.Lib.dll": hashlib.sha256(dll).hexdigest()}))
        self.dep_file = top / "pack/lib/net8.0/Fixture.Lib.dll"
        return r

    @staticmethod
    def nupkg(members):
        import io, zipfile
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            for n, data in members.items():
                z.writestr(n, data)
        return buf.getvalue()

    def stub(self, do="", tsv=None):
        (self.tmp / "stub.py").write_text(STUB)
        (self.tmp / "app.tsv").write_text(tsv if tsv is not None else app_tsv())
        self.env = {"STUB_LOG": str(self.log), "STUB_TSV": str(self.tmp / "app.tsv"), "STUB_DO": do,
                    "STUB_SHADOW": SHADOW, "STUB_MANIFEST": MANIFEST}

    def clone_packs(self):
        """a copy-on-write clone of the verified packs this test may change (APFS clonefile)"""
        self.packs = self.tmp / "packs"
        subprocess.run(["cp", "-cRp", str(PACKS), str(self.packs)], check=True)
        return self.packs

    def make(self, *overrides, env=None):
        argv = ["make", "-C", str(ROOT), "regress-csharp", f"CORPUS_YAML={self.config}", f"CORPUS_DIR={self.cdir}",
                f"CSHARP_CORPORA={self.name}", f"CSHARP_DEPS={self.deps}", f"CSHARP_LOCKS={self.locks}",
                f"CSHARP_SCRATCH={self.scratch}", f"CSHARP_PACKS={self.packs}",
                f"CSHARP_ORACLE={PY} -I {self.tmp / 'stub.py'}", *overrides]
        e = dict(MAKE_ENV, PATH=self.path, **self.env, **(env or {}))
        return subprocess.run(argv, env=e, capture_output=True, text=True, timeout=1800)

    def fake_engine(self, body):
        engine = self.tmp / "opengrep"
        engine.write_text("#!/bin/sh\n" + body)
        engine.chmod(0o755)
        return {"OPENGREP_BIN": str(engine)}

    def assertHappy(self, r):
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(errors(r.stderr), [], r.stderr)
        out = r.stdout.splitlines()
        self.assertEqual(out[0], f"== {self.name}")
        (ta,) = [l for l in out if l.startswith("    map      TOTAL ")]
        (tb,) = [l for l in out if l.startswith("    +overlay TOTAL ")]
        self.assertTrue(ta.startswith("    map      TOTAL oracle sites 3, found 1 -> recall 33.3%; points 1, "
                                      "over-match 0 -> precision 100.0%;"), ta)
        self.assertTrue(tb.startswith("    +overlay TOTAL oracle sites 3, found 3 -> recall 100.0%; points 3, "
                                      "over-match 0 -> precision 100.0%;"), tb)
        self.assertIn("    claimed map-alone 0/0 (0.0%)", out)
        for line in ("  engine errors: 0", "  shadow engine errors: 0", "  shadow-unreached: 0", "  csharp",
                     "  component-extra 0", "  source-sink map 0", "  source-sink +overlay 1"):
            self.assertIn(line, out)
        self.assertEqual(len([l for l in out if re.fullmatch(r"  (oracle|scan) s: [0-9.]+", l)]), 2, r.stdout)
        self.assertEqual(len([l for l in out if l.startswith("csharp-reviewed ")]), 2, r.stdout)       # the floor
        for line in ("  by-origin map total 0", "  by-origin +overlay csharp 1", "  by-origin +overlay total 1"):
            self.assertIn(line, out)
        d = self.scratch / self.name
        (fn,) = [json.loads(l) for l in (d / "source-sink-overlay.jsonl").read_text().splitlines()]
        self.assertEqual((fn["file"], fn["function"], fn["function_line"]), ("App/Repo.cs", "Repo.Run", 6))
        self.assertEqual(sorted((p["api"], p["origin"]) for p in fn["points"]),
                         [("Microsoft.AspNetCore.Http.HttpRequest.Query", "map"), (f"{DB}.ExecuteReaderAsync", "overlay")])
        self.assertEqual(sorted(p.name for p in d.iterdir()),
                         ["by-origin-map.err", "by-origin-overlay.err", "csharp.overlay.yaml", "feed.json", "files",
                          "oracle.tsv", "poi.jsonl", "recall-map.txt", "recall-overlay.txt", "refused.tsv", "scan-files",
                          "scan.json", "source-sink-map.err", "source-sink-map.txt", "source-sink-overlay.err",
                          "source-sink-overlay.jsonl"])                # the run directory removed on EXIT (C81)
        self.assertEqual((d / "scan-files").read_text(), f"App/Repo.cs\n../../scratch/{self.name}/run/shadows/0.cs\n")

    def assertFailed(self, r, line):
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(errors(r.stderr)[-1:], [line], r.stderr)
        self.assertNotIn("TOTAL", r.stdout)
        self.assertFalse((self.scratch / self.name / "run").exists())

    def test_CS_S70a_the_happy_path_prints_three_totals_the_floor_and_source_sink(self):
        self.assertHappy(self.make())
        log = self.log.read_text()
        self.assertIn(f"oracle --dotnet /usr/local/share/dotnet/dotnet --root {self.cdir / self.name} ", log)

    def test_CS_S69_deps_changed_during_the_run_fail_the_corpus_and_the_exit_digest(self):
        self.stub(do=f"touch {self.dep_file}")
        r = self.make()
        self.assertFailed(r, f"error: {self.deps} changed during regress-csharp")
        self.assertIn(f"error: {self.name}: deps changed during oracle", errors(r.stderr))

    def test_CS_S69_an_oracle_over_its_limit_fails_the_corpus_with_no_total(self):
        self.stub(do="sleep")
        r = self.make("ORACLE_SECONDS=1")
        self.assertFailed(r, f"error: {self.name}: oracle failed")
        self.assertRegex(r.stderr, r"(?m)^limit: \S+: timed out after 1s$")
        self.assertNotIn("oracle wrote", self.log.read_text())

    def test_CS_S69_a_syntax_error_file_fails_the_corpus_with_no_total(self):
        self.stub(tsv=app_tsv("#count\tsyntax-error-file\tApp/Repo.cs\t1\n"))
        self.assertFailed(self.make(), f"error: {self.name}: syntax-error-file failed (1 files)")

    def test_CS_S69_a_scan_over_its_limit_fails_the_corpus_and_leaves_no_scan_json(self):
        # the fake engine is slow but would succeed: it writes a valid, empty scan after 5 s, so
        # only the limit fails the corpus (review round 1, MAJOR 2)
        r = self.make("SCAN_SECONDS=1", env=self.fake_engine(
            'sleep 5; o=; p=; for a in "$@"; do [ "$p" = --output ] && o=$a; p=$a; done\n'
            'printf \'{"results": [], "errors": [], "paths": {"scanned": []}}\\n\' > "$o"\n'))
        self.assertFailed(r, f"error: {self.name}: scan failed")
        self.assertIn("limit: tools/scan.sh: timed out after 1s\n", r.stderr)
        self.assertFalse((self.scratch / self.name / "scan.json").exists())
        self.assertFalse((SCRATCH / f"{self.name}.json").exists())

    def test_CS_S69_a_git_write_during_the_oracle_fails_the_corpus_before_any_git(self):
        self.stub(do="git")
        r = self.make()
        self.assertFailed(r, f"error: {self.name}: corpus changed during oracle")
        log = self.log.read_text().splitlines()
        self.assertIn("oracle wrote", log)
        self.assertTrue(any(l.startswith("git ") for l in log[:log.index("oracle wrote")]), log)
        self.assertEqual([l for l in log[log.index("oracle wrote") + 1:] if l.startswith("git ")], [], log)

    def test_CS_S69_a_count_over_its_cap_fails_the_corpus_with_no_total(self):
        # C117: the cap of a corpus the Makefile names no cap for is 0
        self.stub(tsv=app_tsv("#count\tunbound\tApp/Repo.cs\t1\n"))
        self.assertFailed(self.make(), f"error: {self.name}: unbound 1 is over its cap 0 (C117)")
        self.stub(tsv=app_tsv("#count\tunbound\tApp/Repo.cs\t1\n"))
        self.assertHappy(self.make(f"CSHARP_UNBOUND_CAP_{self.name}=1"))

    def test_CS_S69_a_feed_name_line_fallback_fails_the_corpus_with_no_total(self):
        # C94 (3): the real engine's scan with every function context renamed, so feed finds no
        # name token for any body point's function and counts a fallback
        r = self.make(env=self.fake_engine(
            'o=; p=; for a in "$@"; do [ "$p" = --output ] && o=$a; p=$a; done\n'
            f"'{ENGINE}' \"$@\" || exit $?\n"
            "jq '.results |= map(.extra.enclosing_context |= map(if .kind == \"function\" then .name = \"Nope\" else . end))' "
            '"$o" > "$o.t" && mv "$o.t" "$o"\n'))
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertRegex(errors(r.stderr)[-1], rf"^error: {self.name}: feed's name-line fallback [1-9][0-9]* \(C80, C94 \(3\)\)$")
        self.assertNotIn("TOTAL", r.stdout)
        self.assertFalse((self.scratch / self.name / "run").exists())

    def test_CS_S69_a_packs_file_changed_after_the_first_digest_fails_the_run_after_the_totals(self):
        packs = self.clone_packs()
        stray = packs / "microsoft.netcore.app.ref" / "stray"
        self.stub(do=f"touch {stray}")
        r = self.make()
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(errors(r.stderr), [f"error: {packs} changed during regress-csharp"], r.stderr)
        self.assertEqual(len([l for l in r.stdout.splitlines() if " TOTAL " in l]), 2, r.stdout)
        self.assertFalse((self.scratch / self.name / "run").exists())

    def test_CS_S83c_a_changed_pack_dll_fails_packs_verify_and_the_run_before_the_oracle(self):
        packs = self.clone_packs()
        dll = next((packs / "microsoft.netcore.app.ref" / "11.0.0" / "pack").rglob("System.Runtime.dll"))
        data = bytearray(dll.read_bytes())
        data[-1] ^= 1
        dll.chmod(0o644)
        dll.write_bytes(bytes(data))
        dll.chmod(0o444)
        p = subprocess.run([PY, "-I", "tools/csdeps.py", "packs", "verify", "tools/oracle/csharp/packs.lock", str(packs)],
                           cwd=ROOT, capture_output=True, text=True, timeout=600)
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertIn("System.Runtime.dll has an exec bit or changed since fetch", p.stderr)
        r = self.make()
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(errors(r.stderr)[-1:], ["error: packs verify failed"], r.stderr)
        self.assertNotIn("oracle wrote", self.log.read_text())
        self.assertNotIn("TOTAL", r.stdout)

    def test_CS_S83c_a_pack_changed_after_the_first_verify_fails_the_corpus_before_its_oracle(self):
        # C82 (3): the per-corpus `packs verify`. The packs pass the verify before the loop; the
        # first git call inside it (corpus.py's pin check) changes a pack dll, so only the
        # corpus's own verify stands between that and the oracle
        packs = self.clone_packs()
        dll = next((packs / "microsoft.netcore.app.ref" / "11.0.0" / "pack").rglob("System.Runtime.dll"))
        mark = self.tmp / "corrupt-once"
        git_ = self.tmp / "bin" / "git"
        git_.write_text(f"#!/bin/sh\nif [ -e '{mark}' ]; then rm '{mark}'; chmod u+w '{dll}'; printf x >> '{dll}'; fi\n"
                        + git_.read_text().split("\n", 1)[1])
        mark.write_text("")
        r = self.make()
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse(mark.exists())
        self.assertEqual(errors(r.stderr)[-2:], [f"error: {self.name}: packs failed", f"error: {packs} changed during regress-csharp"],
                         r.stderr)
        self.assertNotIn("oracle", self.log.read_text())
        self.assertNotIn("TOTAL", r.stdout)
        self.assertFalse((self.scratch / self.name / "run").exists())

    def test_CS_S82_only_the_manifests_shadows_are_scanned_and_a_symlinked_one_is_refused(self):
        # security review LOW 8: a `.cs` file in the shadows' directory the manifest does not
        # list is not scanned; a listed shadow that is a symlink fails the corpus before the scan
        self.stub(do="stray")
        self.assertHappy(self.make())
        no_view_fact = "".join(l + "\n" for l in app_tsv().splitlines() if not l.startswith("#fact\treceiver\tViews/"))
        self.stub(do="symlink", tsv=no_view_fact)
        r = self.make()
        self.assertFailed(r, f"error: {self.name}: shadow listing failed")
        self.assertIn("shadow 0.cs is not a regular file (C81)", r.stderr)
        self.assertFalse((self.scratch / self.name / "scan.json").exists())

    def test_CS_S82_a_shadows_line_that_is_not_a_sha256_fails_the_corpus_before_the_overlay(self):
        # security review LOW 9: the #shadows value is checked before any command line holds it
        sha = hashlib.sha256(MANIFEST.encode()).hexdigest()
        for bad in (sha.upper(), sha[:-1], f"{sha} --map-only", "$(touch pwned)"):
            with self.subTest(bad):
                self.stub(tsv=app_tsv().replace(sha, bad))
                r = self.make()
                self.assertFailed(r, f"error: {self.name}: the TSV's #shadows line is not a sha256 (C81)")
                self.assertFalse((self.scratch / self.name / "csharp.overlay.yaml").exists())
                self.assertFalse((ROOT / "pwned").exists())

    def test_CS_S82_an_existing_run_directory_and_a_manifest_not_the_tsvs_are_refused(self):
        run = self.scratch / self.name / "run"
        run.mkdir(parents=True, mode=0o700)
        r = self.make()
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertEqual(errors(r.stderr)[-1:], [f"error: {self.name}: {run} exists or cannot be made (C81)"], r.stderr)
        self.assertNotIn("oracle", self.log.read_text())
        self.assertTrue(run.is_dir())                     # not this run's: left as it was
        run.rmdir()
        # a manifest edited after the oracle: its sha256 is no longer the TSV's #shadows line
        self.stub(tsv=app_tsv().replace(hashlib.sha256(MANIFEST.encode()).hexdigest(), "0" * 64))
        r = self.make()
        self.assertFailed(r, f"error: {self.name}: overlay failed")
        self.assertIn("is not --shadows-sha256", r.stderr)
        m = self.tmp / "manifest.tsv"
        m.write_text(MANIFEST + "span\t0.cs\t2\t1\t2\t2\tcode\n")
        p = subprocess.run([PY, "-I", "tools/feed.py", str(self.tmp / "none.json"), "--root", str(self.tmp),
                            "--shadows", str(m), "--shadows-sha256", hashlib.sha256(MANIFEST.encode()).hexdigest()],
                           cwd=ROOT, capture_output=True, text=True, timeout=120)
        self.assertEqual((p.returncode, p.stdout), (2, ""), p.stderr)
        self.assertIn("the manifest is not the oracle run's (C81)", p.stderr)

    def test_CS_S70b_with_the_packs_missing_one_fetch_runs_before_the_loop(self):
        if not NETWORK:
            self.skipTest("CSHARP_NETWORK unset")
        self.packs = self.tmp / "fresh-packs"
        r = self.make()
        self.assertHappy(r)
        self.assertTrue((self.packs / "microsoft.netcore.app.ref" / "11.0.0" / "manifest").is_file())
        p = subprocess.run([PY, "-I", "tools/csdeps.py", "packs", "verify", "tools/oracle/csharp/packs.lock", str(self.packs)],
                           cwd=ROOT, capture_output=True, text=True, timeout=600)
        self.assertEqual(p.returncode, 0, p.stderr)
        out = dry_run(ROOT, f"CSHARP_PACKS={self.packs}")
        self.assertEqual(out.count("tools/csdeps.py packs fetch "), 1, out)
        self.assertLess(out.index("tools/csdeps.py packs fetch "), out.index('echo "== $c"'), out)


class Canary(unittest.TestCase):
    """S82's third case (C81 (2)): the oracle's profile refuses a write beside its run directory"""

    def test_CS_S82_the_s30_canary_cannot_write_the_corpus_scan_json(self):
        import test_oracle_csharp as toc
        require(self, sdk=toc.SDK(), tool=toc.TOOL_(), packs=toc.PACKS_())
        toc.SCRATCH.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=toc.SCRATCH) as td:
            base = pathlib.Path(os.path.realpath(td))
            repo = base / "repo"
            src = repo / "tools" / "CsMap"
            shutil.copytree(toc.CS / "CsMap", src, ignore=shutil.ignore_patterns("bin", "obj"))
            shutil.copyfile(toc.FIX / "canary" / "Canary.cs", src / "Canary.cs")
            for cmd in (["init", "-q"], ["add", "-A"]):
                subprocess.run(["/usr/bin/git", "-C", str(repo), *cmd], check=True, capture_output=True, env=toc.GIT_ENV)
            tool = base / "tool"
            p = subprocess.run([PY, "-I", str(toc.CS / "launch.py"), "build", "--dotnet", toc.DOTNET, "--src", str(src),
                                "--tool", str(tool)], capture_output=True, text=True, timeout=1200)
            self.assertEqual(p.returncode, 0, p.stderr[-2000:])
            corpus = base / "regress" / "c"               # regress/<c>/, the run directory inside it
            corpus.mkdir(parents=True)
            root = corpus / "kinds"
            shutil.copytree(toc.FIX / "kinds", root, symlinks=True)
            target = corpus / "scan.json"
            rc, err, lines, _ = toc.oracle(corpus, root, tool=tool, extra=[("canary", f"write {target}")])
            self.assertEqual((rc, lines), (1, None), err[-3000:])
            self.assertIn("CsMap: canary write refused: UnauthorizedAccessException\n", err)
            self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main()
