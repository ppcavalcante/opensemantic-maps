"""
tools/scan.sh: the SCAN_FILES mode (T23, with the pinned engine) and the engine
argv in both modes (T43, with a stub engine).
"""
import json, os, pathlib, shutil, stat, subprocess, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]

STUB = """#!/usr/bin/env bash
printf '%s\\n' "$*" >> "$ARGV_LOG"
prev=""
for a in "$@"; do [ "$prev" = --output ] && out="$a"; prev="$a"; done
printf '{"results":[],"errors":[],"paths":{"scanned":[]}}' > "$out"
"""

TAINT = ("--taint-interfile --taint-interfile-depth=-1 --taint-intrafile "
         "--dataflow-traces --output-enclosing-context")


def tools_copy(tmp):
    """tools/scan.sh and tools/_common.sh under <tmp>/tools/, so REPO and
    scan-results/ are the temp dir (_common.sh L4, scan.sh L9)"""
    (tmp / "tools").mkdir()
    for f in ("scan.sh", "_common.sh"):
        shutil.copy2(ROOT / "tools" / f, tmp / "tools" / f)
    return tmp / "tools/scan.sh"


class EngineArgv(unittest.TestCase):
    """T43: --timeout 0 in SCAN_FILES mode only; without it, today's two calls"""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.scan = tools_copy(self.tmp)
        stub = self.tmp / "opengrep"
        stub.write_text(STUB)
        stub.chmod(stub.stat().st_mode | stat.S_IXUSR)
        self.log = self.tmp / "argv.log"
        (self.tmp / "target").mkdir()
        (self.tmp / "target/a.py").write_text("x = 1\n")
        self.env = {**os.environ, "OPENGREP_BIN": str(stub), "ARGV_LOG": str(self.log)}
        self.env.pop("SCAN_FILES", None)

    def run_scan(self, **env):
        r = subprocess.run(["bash", str(self.scan), str(self.tmp / "target"), "rules.yaml"],
                           env={**self.env, **env}, capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        return self.log.read_text().splitlines()

    def test_scan_files_mode_is_one_json_call_with_no_rule_timeout(self):
        (self.tmp / "files").write_text("a.py\n")
        (call,) = self.run_scan(SCAN_FILES=str(self.tmp / "files"))
        self.assertIn(" --timeout 0 ", f" {call} ")
        self.assertIn(" --json ", call)

    def test_default_mode_is_todays_json_and_sarif_calls(self):
        out, target = self.tmp / "scan-results/target", self.tmp / "target"
        self.assertEqual(self.run_scan(), [
            f"scan --config rules.yaml {TAINT} --json --quiet --output {out}.json {target}",
            f"scan --config rules.yaml {TAINT} --sarif --quiet --output {out}.sarif {target}"])


class PathFallback(unittest.TestCase):
    """ENG-3 (release C55): with OPENGREP_BIN unset and no sibling engine, resolve_engine
    takes the `opengrep` on PATH, prints its path on stdout as before, and says so on stderr
    in one `note:` line naming it, OPENGREP_BIN and docs/BUILD.md"""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        # REPO is <tmp>/repo, so engine.yaml's ../opengrep/bin/opengrep is <tmp>/opengrep/bin/opengrep: absent
        repo = self.tmp / "repo"
        (repo / "tools").mkdir(parents=True)
        shutil.copy2(ROOT / "tools/_common.sh", repo / "tools/_common.sh")
        shutil.copy2(ROOT / "engine.yaml", repo / "engine.yaml")
        self.assertFalse((self.tmp / "opengrep").exists())
        self.common = repo / "tools/_common.sh"
        bin_ = self.tmp / "bin"
        bin_.mkdir()
        self.stub = bin_ / "opengrep"
        self.stub.write_text("#!/bin/sh\nexit 0\n")
        self.stub.chmod(0o755)
        self.env = {k: v for k, v in os.environ.items() if k != "OPENGREP_BIN"}
        self.env["PATH"] = f"{bin_}:/usr/bin:/bin"

    def resolve(self, env):
        return subprocess.run(["bash", "-c", '. "$1" && resolve_engine', "bash", str(self.common)],
                              env=env, capture_output=True, text=True, timeout=60)

    def test_ENG_3_the_path_fallback_prints_a_note_naming_the_binary_OPENGREP_BIN_and_BUILD_md(self):
        r = self.resolve(self.env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, f"{self.stub}\n")
        lines = r.stderr.splitlines()
        self.assertEqual(len(lines), 1, r.stderr)
        self.assertTrue(lines[0].startswith("note: "), lines[0])
        for want in (str(self.stub), "OPENGREP_BIN", "docs/BUILD.md"):
            self.assertIn(want, lines[0])

    def test_ENG_3_with_OPENGREP_BIN_set_stderr_is_empty(self):
        r = self.resolve({**self.env, "OPENGREP_BIN": str(self.stub)})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((r.stdout, r.stderr), (str(self.stub), ""))


RULE = """rules:
  - id: call-foo
    languages: [python]
    severity: INFO
    message: foo
    pattern: foo(...)
"""


def engine():
    """the pinned engine, resolved as the tools resolve it (_common.sh)"""
    r = subprocess.run(["bash", "-c", '. tools/_common.sh && resolve_engine'], cwd=ROOT,
                       capture_output=True, text=True)
    if r.returncode or not r.stdout:
        raise AssertionError(f"no pinned engine: {r.stderr}")
    return r.stdout


class ScanFiles(unittest.TestCase):
    """T23: SCAN_FILES scans exactly the listed files, whatever their names and
    whatever the target's .semgrepignore says"""

    NAMES = ("a.py", "b.py", "c.py", "a b.py", "[x].py", "*.py", "-r.py", "tests/x.py")

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.scan = tools_copy(self.tmp)
        self.target = self.tmp / "target"
        self.target.mkdir()
        for n in self.NAMES:
            (self.target / n).parent.mkdir(exist_ok=True)
            (self.target / n).write_text("foo(1)\n")
        subprocess.run(["git", "init", "-q", str(self.target)], check=True)   # a corpus is a checkout
        (self.tmp / "rule.yaml").write_text(RULE)
        self.env = {**os.environ, "OPENGREP_BIN": engine()}

    def scanned(self, *names):
        (self.tmp / "files").write_text("".join(n + "\n" for n in names))
        r = subprocess.run(["bash", str(self.scan), str(self.target), str(self.tmp / "rule.yaml")],
                           env={**self.env, "SCAN_FILES": str(self.tmp / "files")},
                           capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse((self.tmp / "scan-results/target.sarif").exists())
        data = json.loads((self.tmp / "scan-results/target.json").read_text())
        return sorted(str(pathlib.Path(p).relative_to(self.target)) for p in data["paths"]["scanned"])

    def test_two_of_three_files(self):
        self.assertEqual(self.scanned("a.py", "c.py"), ["a.py", "c.py"])

    def test_hostile_names_are_scanned_exactly(self):
        for n in ("a b.py", "[x].py", "*.py", "-r.py"):
            with self.subTest(n):
                self.assertEqual(self.scanned(n), [n])

    def test_listed_file_under_tests_is_scanned(self):
        # the engine's default ignores skip a tests/ directory; a listed file is still read
        self.assertEqual(self.scanned("tests/x.py", "a.py"), ["a.py", "tests/x.py"])

    def test_semgrepignore_does_not_change_the_scope(self):
        want = self.scanned("a.py", "*.py", "-r.py")
        self.assertEqual(want, sorted(["a.py", "*.py", "-r.py"]))
        (self.target / ".semgrepignore").write_text("*.py\na.py\n")
        self.assertEqual(self.scanned("a.py", "*.py", "-r.py"), want)


if __name__ == "__main__":
    unittest.main()
