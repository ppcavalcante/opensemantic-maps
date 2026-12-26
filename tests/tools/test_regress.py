"""
The Makefile's regress loops (slice 12): T21 (the merge case), T22 (the regress
cases (a)-(c)) and T33, per C57.

Each test builds a temporary clean git repo and corpus.yaml and runs `make
regress-python` (or `regress-go`) against them through CORPUS_YAML, CORPUS_DIR,
PY_CORPORA / GO_CORPORA and a one-entry PY_MAPS. The corpus name is unique per
test; its files under scan-results/ are removed afterwards, and nothing else
there is touched (scan-results/regress-before/ is the Go baseline).

Run by `make oracle-test` with the .venv-oracle Python; under `make unit` (no
mypy) every test here is skipped, and ORACLE_REQUIRED=1 makes a missing mypy an error.
"""
import os, pathlib, subprocess, tempfile, time, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRATCH = ROOT / "scan-results"

try:
    import mypy  # noqa: F401
    HAVE_MYPY = True
except ImportError:
    HAVE_MYPY = False
    if os.environ.get("ORACLE_REQUIRED"):
        raise
needs_mypy = unittest.skipUnless(HAVE_MYPY, "needs the .venv-oracle mypy (make oracle-venv)")

GIT_ENV = dict(os.environ, GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid")
# the nested make must not join an outer make's jobserver or inherit its flags
MAKE_ENV = {k: v for k, v in os.environ.items() if k not in ("MAKEFLAGS", "MFLAGS", "MAKELEVEL")}

ONE_ENTRY_MAP = """\
lang: python
surface: coverage/python-api-surface.txt
entries:
  - {api: os.getenv, role: source, facet: env}
exclusions: []
"""

# typed receivers of mapped owners, so the oracle prints #fact lines and the
# overlay step has rules to write (it refuses an empty overlay)
GO_MAIN = """\
package main

import (
\t"net/http"
\t"os/exec"
)

func handle(w http.ResponseWriter, r *http.Request) {
\tcmd := exec.Command(r.URL.Query().Get("c"))
\t_ = cmd.Run()
}

func main() { http.HandleFunc("/", handle) }
"""


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], env=GIT_ENV, check=True,
                          capture_output=True, text=True).stdout.strip()


def stub(path, body):
    path.write_text("#!/bin/sh\n" + body)
    path.chmod(0o755)
    return path


def errors(stderr):
    return [l for l in stderr.splitlines() if l.startswith("error:")]


def totals(stdout):
    return [l for l in stdout.splitlines() if "TOTAL" in l]


@needs_mypy
class Regress(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.tmp = pathlib.Path(self._td.name).resolve()
        self.cdir = self.tmp / "corpus"
        self.cdir.mkdir()
        self.name = f"t12-{self._testMethodName[5:14].replace('_', '-')}-{os.getpid()}"
        self.map = self.tmp / "one.yaml"
        self.map.write_text(ONE_ENTRY_MAP)

    def tearDown(self):
        for p in SCRATCH.glob(self.name + ".*"):
            p.unlink()
        self._td.cleanup()

    def corpus(self, files, links=(), lang="python"):
        """a committed repo at corpus/<name> and a corpus.yaml pinning it"""
        r = self.cdir / self.name
        r.mkdir()
        for rel, text in files.items():
            p = r / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)
        for rel, target in links:
            (r / rel).symlink_to(target)
        git(r, "init", "--quiet")
        git(r, "add", "-A")
        git(r, "commit", "--quiet", "-m", "pin")
        self.config = self.tmp / "corpus.yaml"
        self.config.write_text(f'corpora:\n  - name: "{self.name}"\n'
                               f'    repo: "https://example.invalid/{self.name}"\n'
                               f'    commit: "{git(r, "rev-parse", "HEAD")}"\n'
                               f'    langs: ["{lang}"]\n')
        return r

    def python_corpus(self):
        return self.corpus({"ok.py": "import os\nos.getenv('A')\n", "sub/readme.txt": "x\n",
                            "a\tb.py": "", "c\nd.py": ""},
                           links=[("etc.py", "/etc"), ("linkdir.py", "sub")])

    def make(self, target, *overrides, env=None):
        argv = ["make", "-C", str(ROOT), target, f"CORPUS_YAML={self.config}",
                f"CORPUS_DIR={self.cdir}", *overrides]
        if target == "regress-python":
            argv += [f"PY_CORPORA={self.name}", f"PY_MAPS={self.map}",
                     f"FREEZE={self.tmp}/freeze"]            # not the real scan-results/freeze.*
        return subprocess.run(argv, env=dict(MAKE_ENV, **(env or {})),
                              capture_output=True, text=True, timeout=600)

    def test_merge_counts_refused_paths_in_the_total(self):
        """T21: the four hostile names reach recall as refused-path=4, never as names"""
        self.python_corpus()
        r = self.make("regress-python")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        t = totals(r.stdout)
        self.assertEqual(len(t), 1, r.stdout)
        self.assertIn("; counted ", t[0])
        self.assertIn(" refused-path=4", t[0])
        merged = (SCRATCH / f"{self.name}.oracle.tsv").read_text()
        for leaked in ("a\tb", "c\nd", "etc.py", "linkdir"):
            self.assertNotIn(leaked, merged)

    def changing_pip(self):
        """an ORACLE_PIP whose output differs on every call; its argv goes to `calls`"""
        return stub(self.tmp / "pip", f'echo "$*" >> "{self.tmp}/calls"\n'
                                      f'echo "pkg==$(wc -l < "{self.tmp}/calls")"\n')

    def test_oracle_venv_that_changes_during_the_loop_fails_the_run(self):
        """T33: a `pip freeze --all` that differs after the loop fails regress-python last"""
        self.python_corpus()
        r = self.make("regress-python", f"ORACLE_PIP={self.changing_pip()}")
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(errors(r.stderr)[-1:], ["error: .venv-oracle changed during regress"], r.stderr)
        # --all: plain freeze leaves pip itself out of the snapshot
        self.assertEqual((self.tmp / "calls").read_text(), "freeze --all\nfreeze --all\n")

    def test_oracle_venv_is_compared_when_a_step_fails(self):
        """T33: a failing step still takes the second snapshot, so an install
        during a failed run is reported too, after the step's own error"""
        r0 = self.python_corpus()
        (r0 / "untracked.py").write_text("")             # verify: local changes
        r = self.make("regress-python", f"ORACLE_PIP={self.changing_pip()}")
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(errors(r.stderr), [f"error: {self.name}: verify failed",
                                            "error: .venv-oracle changed during regress"], r.stderr)
        self.assertEqual(totals(r.stdout), [], r.stdout)

    def test_go_scan_that_fails_stops_the_corpus(self):
        """T22 (a): a failing engine stops regress-go with no TOTAL for that corpus"""
        self.corpus({"go.mod": "module example.invalid/t\n\ngo 1.22\n",
                     "main.go": GO_MAIN},
                    lang="go")
        engine = stub(self.tmp / "opengrep", "exit 1\n")
        r = self.make("regress-go", f"GO_CORPORA={self.name}", env={"OPENGREP_BIN": str(engine)})
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(errors(r.stderr), [f"error: {self.name}: scan failed"], r.stderr)
        self.assertEqual(totals(r.stdout), [], r.stdout)

    def test_python_oracle_over_its_limit_stops_the_corpus(self):
        """T22 (b): ORACLE_SECONDS=1 times the oracle out (a one-file build takes
        about 2.5 s here), so the corpus stops with no TOTAL"""
        self.python_corpus()
        r = self.make("regress-python", "ORACLE_SECONDS=1")
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        # the limit fired: a build that finished under 1 s would fail here
        self.assertIn("timed out after 1s", r.stderr)
        self.assertEqual(errors(r.stderr), [f"error: {self.name}: oracle failed"], r.stderr)
        self.assertEqual(totals(r.stdout), [], r.stdout)

    def test_python_scan_over_its_limit_stops_the_corpus(self):
        """T22 (c): an engine that would succeed after 30 s is killed at SCAN_SECONDS=1"""
        self.python_corpus()
        started = self.tmp / "started"
        engine = stub(self.tmp / "opengrep", f"""\
python3 -c 'import time; print(time.time())' > "{started}"
sleep 30
while [ $# -gt 0 ]; do
  if [ "$1" = --output ]; then
    echo '{{"results":[],"errors":[],"paths":{{"scanned":[]}}}}' > "$2"
  fi
  shift
done
exit 0
""")
        r = self.make("regress-python", "SCAN_SECONDS=1", env={"OPENGREP_BIN": str(engine)})
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        # Under load the 1 s limit can fire before the stub writes `started`; the
        # limit still fired (asserted below), so only time the step when it did.
        if started.exists():
            scan_took = time.time() - float(started.read_text())   # engine start -> make exit
            self.assertLess(scan_took, 10, "the scan step was not stopped at SCAN_SECONDS")
        self.assertIn("tools/scan.sh: timed out after 1s", r.stderr)
        self.assertEqual(errors(r.stderr), [f"error: {self.name}: scan failed"], r.stderr)
        self.assertEqual(totals(r.stdout), [], r.stdout)
        self.assertFalse((SCRATCH / f"{self.name}.json").exists())


if __name__ == "__main__":
    unittest.main()
