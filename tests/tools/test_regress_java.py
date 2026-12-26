"""
The Makefile's `regress-java` recipe (java-map T33-T35, T36c, T39) and
tools/test-rules.sh's outer limit (T39).

Each regress test builds a temporary committed Java corpus, a corpus.yaml, a
one-jar lock with its jar directory and a one-entry Java map, and runs `make
regress-java` against them through CORPUS_YAML, CORPUS_DIR, JAVA_CORPORA,
JAVA_MAPS, JAVA_DEPS and JAVA_LOCKS. The oracle is a stub `bin/java` under a
temporary JAVA_HOME, except in T36c, which runs the pinned JDK's JavaMap.java.
The scan uses the real engine and rules/java. The corpus name is unique per
test; its files under scan-results/ are removed afterwards.

Run by `make java-test`; T36c skips without the pinned JDK, and JAVA_REQUIRED=1
makes its absence an error (C37, C60).
"""
import hashlib, os, pathlib, shutil, subprocess, sys, tempfile, time, unittest, zipfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
try:
    import yaml  # noqa: F401
except ImportError:
    # build/ needs PyYAML; .venv-oracle (make oracle-test) has none and must not
    # get it (C41). make unit runs these with the repo's .venv (release C74).
    raise unittest.SkipTest("needs PyYAML: runs under make unit (.venv)")
SCRATCH = ROOT / "scan-results"
sys.path.insert(0, str(ROOT / "build"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from lang.java import surface_fingerprint  # noqa: E402
from test_java_map import JAVA_HOME, needs_jdk  # noqa: E402
from test_regress import GIT_ENV, MAKE_ENV, errors, git, stub, totals  # noqa: E402

FP = surface_fingerprint("coverage/java-api-surface.txt")
JAVA_ENV = ("JAVA_TOOL_OPTIONS", "JDK_JAVA_OPTIONS", "_JAVA_OPTIONS", "CLASSPATH", "JDK_JAVAC_OPTIONS")

ONE_ENTRY_MAP = """\
lang: java
surface: coverage/java-api-surface.txt
entries:
  - {api: java.lang.System.getProperty, role: source, facet: env}
  - {api: java.lang.Runtime.exec, role: sink, facet: process-exec}
exclusions: []
"""

A_JAVA = """\
package p;

public class A {
    void run() throws Exception {
        String c = System.getProperty("cmd");
        Runtime.getRuntime().exec(c);
    }
}
"""

# the stub oracle: writes its side files as OUT.tmp then renames them, as
# JavaMap does (C48), and prints the sites of A_JAVA; `{extra}` is shell run
# before the sites are printed
STUB_ORACLE = """\
{pre}
while [ $# -gt 0 ]; do
  case "$1" in --spans) spans=$2; shift;; --shapes) shapes=$2; shift;; esac
  shift
done
{extra}
printf '#spans\\t1\\nsrc/main/java/p/A.java\\t4\\t7\\tmember\\tCOMMAND_INJECTION\\t0\\n' > "$spans.tmp" && mv "$spans.tmp" "$spans"
printf '#shapes\\tx\\n' > "$shapes.tmp" && mv "$shapes.tmp" "$shapes"
printf '#jdk\\t%s\\t-\\t0\\n' '{fp}'
printf '#file\\t-\\tsrc/main/java/p/A.java\\t1\\n'
printf 'java.lang.System.getProperty\\tcall\\tsrc/main/java/p/A.java\\t5\\n'
printf 'java.lang.Runtime.exec\\tcall\\tsrc/main/java/p/A.java\\t6\\n'
{after}
"""


def write_jar(path):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("META-INF/MANIFEST.MF", "Manifest-Version: 1.0\r\n\r\n")
        z.writestr("q/Dep.class", b"\xca\xfe\xba\xbe")


class RegressJava(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.tmp = pathlib.Path(self._td.name).resolve()
        self.name = f"tj-{self._testMethodName[5:16].replace('_', '-').lower()}-{os.getpid()}"
        self.cdir, self.deps, self.locks = self.tmp / "corpus", self.tmp / "deps", self.tmp / "locks"
        for d in (self.cdir, self.deps / self.name, self.locks):
            d.mkdir(parents=True)
        jar = self.deps / self.name / "g.x__a__1.jar"
        write_jar(jar)
        sha = hashlib.sha256(jar.read_bytes()).hexdigest()
        (self.locks / f"{self.name}.lock").write_text(f"g.x\ta\t1\t-\thttps://repo1.maven.org/maven2/\t{sha}\n")
        self.map = self.tmp / "one.yaml"
        self.map.write_text(ONE_ENTRY_MAP)
        r = self.cdir / self.name
        (r / "src/main/java/p").mkdir(parents=True)
        (r / "src/main/java/p/A.java").write_text(A_JAVA)
        (r / "src/test/java/p").mkdir(parents=True)
        (r / "src/test/java/p/ATest.java").write_text("package p;\nclass ATest {}\n")
        git(r, "init", "--quiet")
        git(r, "add", "-A")
        git(r, "commit", "--quiet", "-m", "pin")
        self.config = self.tmp / "corpus.yaml"
        self.config.write_text(f'corpora:\n  - name: "{self.name}"\n'
                               f'    repo: "https://example.invalid/{self.name}"\n'
                               f'    commit: "{git(r, "rev-parse", "HEAD")}"\n'
                               f'    langs: ["java"]\n    paths: [src/main/java/]\n')

    def tearDown(self):
        for p in SCRATCH.glob(self.name + ".*"):
            p.unlink()
        self._td.cleanup()

    def stub_jdk(self, extra="", after="", pre=""):
        """a JAVA_HOME whose bin/java is the stub oracle"""
        home = self.tmp / "jdk"
        (home / "bin").mkdir(parents=True, exist_ok=True)
        stub(home / "bin/java", STUB_ORACLE.format(pre=pre, extra=extra, after=after, fp=FP))
        return home

    def make(self, *overrides, java_home=None, env=None, maps=None):
        argv = ["make", "-C", str(ROOT), "regress-java", f"CORPUS_YAML={self.config}",
                f"CORPUS_DIR={self.cdir}", f"JAVA_CORPORA={self.name}",
                f"JAVA_MAPS={self.map if maps is None else maps}",
                f"JAVA_DEPS={self.deps}", f"JAVA_LOCKS={self.locks}",
                f"JAVA_HOME={java_home or self.stub_jdk()}", *overrides]
        return subprocess.run(argv, env=dict(MAKE_ENV, **(env or {})),
                              capture_output=True, text=True, timeout=900)

    def left(self, *suffixes):
        """this corpus's oracle outputs left under scan-results/"""
        return sorted(p.name for p in SCRATCH.glob(self.name + ".*")
                      if p.name.endswith(suffixes))

    def test_T33_one_total_per_map_with_floor_and_source_sink(self):
        r = self.make()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(errors(r.stderr), [], r.stderr)
        (t,) = totals(r.stdout)
        self.assertTrue(t.startswith("TOTAL oracle sites 2, found 2 -> recall 100.0%"), t)
        rows = [l.split()[:3] for l in r.stdout.splitlines() if l.startswith("java.lang.")]
        self.assertEqual(sorted(rows), [["java.lang.Runtime.exec", "sink", "1"],
                                        ["java.lang.System.getProperty", "source", "1"]])
        self.assertIn("fsb-reviewed lines covered: 1/1 (100%)\n", r.stdout)
        self.assertIn("fsb spans with no listed key: 0\n", r.stdout)
        self.assertIn("src/main/java/p/A.java:4 run\n", r.stdout)            # the source-sink function

    def test_T33_a_failing_step_names_itself_and_prints_no_total(self):
        cases = {"scan": ({"OPENGREP_BIN": str(stub(self.tmp / "opengrep", "exit 1\n"))}, None),
                 "classpath": ({}, lambda: (self.deps / self.name / "stray.jar").write_text("")),
                 "verify": ({}, lambda: (self.cdir / self.name / "untracked.java").write_text(""))}
        for step, (env, spoil) in cases.items():
            with self.subTest(step):
                if spoil:
                    spoil()
                r = self.make(env=env)
                self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
                # the failing tool may print its own error line first (javadeps verify does)
                self.assertEqual(errors(r.stderr)[-1:], [f"error: {self.name}: {step} failed"], r.stderr)
                self.assertEqual(totals(r.stdout), [], r.stdout)
                for p in (self.deps / self.name / "stray.jar", self.cdir / self.name / "untracked.java"):
                    p.unlink(missing_ok=True)

    def test_T33_a_jar_directory_changed_during_the_run_fails_it(self):
        home = self.stub_jdk(after=f": > '{self.deps}/planted'")
        r = self.make(java_home=home)
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(errors(r.stderr)[-1:], [f"error: {self.deps} changed during regress-java"], r.stderr)

    def test_T34_an_error_file_fails_the_run_before_the_floor(self):
        home = self.stub_jdk(after="printf '#count\\terror-file\\tsrc/main/java/p/B.java\\t1\\n'")
        r = self.make(java_home=home)
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(errors(r.stderr), [f"error: {self.name}: error-file failed (1 files javac could not compile)"],
                         r.stderr)
        self.assertNotIn("fsb-reviewed", r.stdout)

    def test_T35_no_java_map_is_refused(self):
        r = self.make(maps="")
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(errors(r.stderr), ["error: no Java map (JAVA_MAPS is empty)"], r.stderr)
        self.assertEqual(totals(r.stdout), [], r.stdout)

    def test_T35_no_java_corpus_is_refused(self):
        r = self.make("JAVA_CORPORA=")
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(errors(r.stderr), ["error: no Java corpus (JAVA_CORPORA is empty)"], r.stderr)
        self.assertEqual(totals(r.stdout), [], r.stdout)

    def test_T39_an_oracle_over_its_limit_leaves_no_side_file(self):
        # partial side files, then a hang: limit.py kills it at ORACLE_SECONDS
        home = self.stub_jdk(extra='printf "#spans\\t1\\n" > "$spans.tmp"; printf "#shapes\\n" > "$shapes.tmp"; sleep 30')
        for suffix in (".spans", ".shapes", ".oracle.tsv"):             # stale outputs of an earlier run
            (SCRATCH / f"{self.name}{suffix}").write_text("stale\n")
        started = time.time()
        r = self.make("ORACLE_SECONDS=1", java_home=home)
        self.assertLess(time.time() - started, 60)
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("timed out after 1s", r.stderr)
        self.assertEqual(errors(r.stderr), [f"error: {self.name}: oracle failed"], r.stderr)
        self.assertEqual(totals(r.stdout), [], r.stdout)
        self.assertEqual(self.left(".oracle.tsv", ".spans", ".shapes", ".tmp"), [])

    def test_T36c_the_oracle_gets_the_c41_environment_and_the_c21_jvm_flags(self):
        log = self.tmp / "log"
        log.mkdir()
        pre = (f'printf "%s\\n" "$@" > "{log}/argv"\n'
               f'env > "{log}/env"\n'
               'n=0; for a in "$@"; do [ "$n" = 1 ] && ls -A "$a" | wc -l | tr -d " " > "' + str(log) + '/cp-entries"; '
               '[ "$a" = --class-path ] && n=1 || n=0; done')
        r = self.make(java_home=self.stub_jdk(pre=pre), env={"JAVA_TOOL_OPTIONS": "-Dcanary=1", "CLASSPATH": "/nope"})
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        argv = (log / "argv").read_text().splitlines()
        self.assertEqual(argv[:4], ["-Xmx4g", "-Xss8m", "-XX:+ExitOnOutOfMemoryError", "--class-path"])
        self.assertTrue(pathlib.Path(argv[4]).is_absolute(), argv[4])
        self.assertEqual((log / "cp-entries").read_text(), "0\n")          # an empty directory
        self.assertEqual(argv[5:9], ["--add-exports", "jdk.compiler/com.sun.tools.javac.code=ALL-UNNAMED",
                                     "tools/oracle/java/JavaMap.java", "oracle"])
        opts = dict(zip(argv[9::2], argv[10::2]))
        jar = str((self.deps / self.name / "g.x__a__1.jar").resolve())
        self.assertEqual(opts, {"--root": f"{self.cdir}/{self.name}", "--files": f"scan-results/{self.name}.files",
                                "--classpath": jar, "--jars": f"{self.deps}/{self.name}",
                                "--surface": "coverage/java-api-surface.txt",
                                "--spans": f"scan-results/{self.name}.spans", "--shapes": f"scan-results/{self.name}.shapes"})
        env = dict(l.split("=", 1) for l in (log / "env").read_text().splitlines() if "=" in l)
        shell = {"PWD", "SHLVL", "_", "OLDPWD", "__CF_USER_TEXT_ENCODING"}   # set by sh, python or macOS
        self.assertEqual(set(env) - shell, {"PATH", "HOME", "TMPDIR", "LANG"})
        self.assertEqual((env["PATH"], env["LANG"]), ("/usr/bin:/bin", "C.UTF-8"))

    @needs_jdk
    def test_T36c_regress_java_keeps_the_callers_environment_from_the_jvm(self):
        from test_surface_java import AGENT, PROVIDER, TRIVIAL           # T36a's canaries
        from test_java_map import jdk_tool
        d = self.tmp / "canary"
        markers = {"tool": d / "marker-tool", "jdk": d / "marker-jdk", "provider": d / "marker-provider"}
        src, agent_classes, cp = d / "src", d / "agent", d / "cp"
        for q in (src, agent_classes, cp / "META-INF" / "services"):
            q.mkdir(parents=True)
        (src / "CanaryAgent.java").write_text(AGENT)
        (src / "CanaryProvider.java").write_text(PROVIDER % ('"' + str(markers["provider"]) + '"'))
        (src / "Trivial.java").write_text(TRIVIAL)
        (d / "manifest.txt").write_text("Premain-Class: CanaryAgent\n")
        (cp / "META-INF/services/java.nio.file.spi.FileSystemProvider").write_text("CanaryProvider\n")
        javac, jar = str(JAVA_HOME / "bin/javac"), str(JAVA_HOME / "bin/jar")
        jdk_tool(javac, "-d", str(agent_classes), str(src / "CanaryAgent.java"))
        jdk_tool(javac, "-d", str(cp), str(src / "CanaryProvider.java"), str(src / "Trivial.java"))
        jdk_tool(jar, "--create", "--file", str(d / "agent.jar"), "--manifest", str(d / "manifest.txt"),
                 "-C", str(agent_classes), ".")
        clean = {k: v for k, v in MAKE_ENV.items() if k not in JAVA_ENV}
        canary = dict(clean, JAVA_TOOL_OPTIONS=f"-javaagent:{d / 'agent.jar'}={markers['tool']}",
                      JDK_JAVA_OPTIONS=f"-javaagent:{d / 'agent.jar'}={markers['jdk']}", CLASSPATH=str(cp))

        # positive control: an unscrubbed JVM in that environment fires all three canaries
        p = subprocess.run([str(JAVA_HOME / "bin/java"), "Trivial"], env=canary, cwd=d, capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr[-500:])
        self.assertEqual(sorted(k for k, m in markers.items() if m.exists()), ["jdk", "provider", "tool"])
        for m in markers.values():
            m.unlink()

        outs, tsvs = {}, {}
        for run, env in (("canary", canary), ("clean", clean)):
            argv = ["make", "-C", str(ROOT), "regress-java", f"CORPUS_YAML={self.config}",
                    f"CORPUS_DIR={self.cdir}", f"JAVA_CORPORA={self.name}", f"JAVA_MAPS={self.map}",
                    f"JAVA_DEPS={self.deps}", f"JAVA_LOCKS={self.locks}"]
            outs[run] = subprocess.run(argv, env=env, capture_output=True, text=True, timeout=900)
            tsvs[run] = (SCRATCH / f"{self.name}.oracle.tsv").read_text()
        self.assertEqual([outs[n].returncode for n in ("canary", "clean")], [0, 0],
                         outs["canary"].stdout + outs["canary"].stderr)
        self.assertEqual(sorted(k for k, m in markers.items() if m.exists()), [])
        self.assertEqual(outs["canary"].stdout, outs["clean"].stdout)
        self.assertEqual(tsvs["canary"], tsvs["clean"])
        self.assertIn(f"#jdk\t{FP}\t-\t0\n", tsvs["clean"])
        self.assertIn("java.lang.System.getProperty\tcall\tsrc/main/java/p/A.java\t5\n", tsvs["clean"])
        self.assertEqual(len(totals(outs["clean"].stdout)), 1)
        self.assertEqual(sorted(q.name for q in (ROOT / "tools/oracle/java").rglob("*.java")), ["JavaMap.java"])


SLOW_ENGINE = """\
for a in "$@"; do printf '%s ' "$a"; done >> "{log}"; echo >> "{log}"
case " $* " in *" --test "*) sleep 30;; esac
"""


class RuleTests(unittest.TestCase):
    """T39 (C39, C48): test-rules.sh runs each `scan --test` with --timeout 0
    under limit.py --seconds RULE_TEST_SECONDS; a timeout is a FAIL"""

    def test_T39_a_hung_rule_test_is_a_timed_out_failure_with_timeout_0(self):
        with tempfile.TemporaryDirectory() as d:
            repo = pathlib.Path(d).resolve()
            (repo / "tools").mkdir()
            for f in ("test-rules.sh", "_common.sh", "limit.py"):
                shutil.copy2(ROOT / "tools" / f, repo / "tools" / f)
            (repo / "rules/go").mkdir(parents=True)
            (repo / "rules/go/poi-sink.yaml").write_text("rules:\n- id: r1\n  pattern: x()\n")
            (repo / "tests/go").mkdir(parents=True)
            (repo / "tests/go/poi-sink.go").write_text("// ruleid: r1\nx()\n")
            (repo / "tests/go/generated/poi-sink").mkdir(parents=True)
            (repo / "tests/go/generated/poi-sink/01.go").write_text("// ruleid: r1\nx()\n")
            log = repo / "argv.log"
            engine = stub(repo / "opengrep", SLOW_ENGINE.format(log=log))
            started = time.time()
            r = subprocess.run(["bash", str(repo / "tools/test-rules.sh")], capture_output=True, text=True,
                               env=dict(os.environ, OPENGREP_BIN=str(engine), RULE_TEST_SECONDS="1"),
                               timeout=120)
            took = time.time() - started
            self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
            self.assertLess(took, 2 * 1 + 15)
            fails = [l for l in r.stdout.splitlines() if l.startswith("  FAIL ")]
            self.assertEqual(fails, ["  FAIL go/poi-sink  generated/poi-sink/01.go timed out",
                                     "  FAIL go/poi-sink  poi-sink.go timed out"])
            self.assertIn("--- passed=0 failed=2 no-fixture=0 ---", r.stdout)
            calls = [l.split() for l in log.read_text().splitlines()]
            self.assertEqual(len(calls), 2)
            for argv in calls:
                self.assertEqual(argv[:4], ["scan", "--test", "--timeout", "0"])


    def test_C131_a_pass_is_decided_in_bash_and_a_fail_prints_the_engines_exit_code(self):
        # php-map C131: an engine pass is a pass whatever `grep` does, and a FAIL names rc=N.
        # The PATH `grep` exits 2 on `-q` (as a killed or failing grep would) and is GNU/BSD
        # grep otherwise, so only a pass check that pipes into `grep -q` turns into a FAIL
        real_grep = shutil.which("grep")
        for what, body, want, code in (
                ("a pass", 'echo "1/1: \u2713 All tests passed"; exit 0\n', ["  ok go/poi-sink  poi-sink.go"], 0),
                ("a failure", 'echo "0/1: 1 unit tests did not pass:"; exit 1\n',
                 ["  FAIL go/poi-sink  poi-sink.go", "      rc=1", "      0/1: 1 unit tests did not pass:"], 1)):
            with self.subTest(what), tempfile.TemporaryDirectory() as d:
                repo = pathlib.Path(d).resolve()
                (repo / "tools").mkdir()
                for f in ("test-rules.sh", "_common.sh", "limit.py"):
                    shutil.copy2(ROOT / "tools" / f, repo / "tools" / f)
                (repo / "rules/go").mkdir(parents=True)
                (repo / "rules/go/poi-sink.yaml").write_text("rules:\n- id: r1\n  pattern: x()\n")
                (repo / "tests/go").mkdir(parents=True)
                (repo / "tests/go/poi-sink.go").write_text("// ruleid: r1\nx()\n")
                (repo / "bin").mkdir()
                stub(repo / "bin/grep", f'for a in "$@"; do [ "$a" = -q ] && exit 2; done\nexec {real_grep} "$@"\n')
                engine = stub(repo / "opengrep", body)
                r = subprocess.run(["bash", str(repo / "tools/test-rules.sh")], capture_output=True, text=True,
                                   env=dict(os.environ, OPENGREP_BIN=str(engine), RULE_TEST_SECONDS="60",
                                            PATH=f"{repo / 'bin'}:{os.environ['PATH']}"), timeout=120)
                self.assertEqual(r.returncode, code, r.stdout + r.stderr)
                self.assertEqual(r.stdout.splitlines()[:-1], want, r.stdout)
                self.assertEqual(r.stdout.splitlines()[-1], f"--- passed={1 - code} failed={code} no-fixture=0 ---")


if __name__ == "__main__":
    unittest.main()
