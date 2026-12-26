"""
build/fmt_map.py on a Python map: entries and exclusions grouped by the
surface's declared modules (T4).
"""
import pathlib, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
FMT = ROOT / "build/fmt_map.py"
# fmt_map.py needs PyYAML: it runs with the repo's .venv Python, even when the
# suite runs under .venv-oracle (make oracle-test), which has none (C41).
PY = str(ROOT / ".venv/bin/python") if (ROOT / ".venv/bin/python").exists() else sys.executable

SURFACE = """\
# split: module
# package os os
# package os.path os.path
# package subprocess subprocess
os.getcwd\tfunction\tmypy2.3.1\t-\t-
os.getpid\tfunction\tmypy2.3.1\t-\t-
os.path.basename\tfunction\tmypy2.3.1\t-\t-
os.path.join\tfunction\tmypy2.3.1\t-\t-
subprocess.PIPE\tvariable\tmypy2.3.1\t-\t-
subprocess.Popen.communicate\tmethod\tmypy2.3.1\t-\t-
subprocess.run\tfunction\tmypy2.3.1\t-\t-
"""


def rule(pkg):
    return f"  # ── {pkg} " + "─" * (60 - len(pkg))


def canonical(surface):
    """The expected layout, written out by hand: modules sorted (os < os.path <
    subprocess), `os.path.join` under os.path — never under os."""
    return "\n".join([
        "# a Python map",
        "lang: python",
        f"surface: {surface}",
        "",
        "entries:",
        rule("os"),
        "  - {api: os.getcwd, role: source, facet: env}",
        rule("os.path"),
        "  - {api: os.path.join, role: propagator, facet: concat}",
        rule("subprocess"),
        "  - {api: subprocess.Popen.communicate, role: source, facet: ipc}",
        "  - {api: subprocess.run, role: sink, facet: process-exec}",
        "",
        "exclusions:",
        rule("os"),
        "  - {match: os.getpid, as_of: mypy2.3.1, reason: a process id is not data}",
        rule("os.path"),
        "  - {match: os.path.b*, as_of: mypy2.3.1, reason: pure string manipulation}",
        rule("subprocess"),
        "  - {match: subprocess.PIPE, as_of: mypy2.3.1, reason: a constant marker}",
    ]) + "\n"


class PythonLayout(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = pathlib.Path(tmp.name)
        self.surface = self.dir / "python-api-surface.txt"
        self.surface.write_text(SURFACE)

    def check(self, text):
        path = self.dir / "python.yaml"
        path.write_text(text)
        return subprocess.run([PY, str(FMT), "--check", str(path)],
                              capture_output=True, text=True)

    def test_python_map_is_grouped_by_declared_module(self):
        text = canonical(self.surface)
        r = self.check(text)
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = text.splitlines()
        j, o = lines.index(rule("os.path")), lines.index(rule("os"))
        # os.path's block moved above os's: same data, not canonical
        reordered = "\n".join(lines[:o] + lines[j:j + 2] + lines[o:j] + lines[j + 2:]) + "\n"
        self.assertNotEqual(reordered, text)
        r = self.check(reordered)
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("not canonical", r.stderr)


if __name__ == "__main__":
    unittest.main()
