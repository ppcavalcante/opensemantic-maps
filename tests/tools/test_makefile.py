"""The Make Python contract (plan `release`, C23, C40, C53, C65 (4)): which interpreter each
recipe runs, the hashed `requirements.txt`, the `$(PY)` rule's refusal and its rebuild.

MAKE-3 and MAKE-6's format are read from `Makefile`, `tools/test-rules.sh` and
`requirements.txt`; MAKE-1 and MAKE-7 run the repository Makefile in a temporary directory
with a stub interpreter that prints a version, so nothing is downloaded. Stdlib only."""
import os, pathlib, re, shutil, subprocess, tempfile, time, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
MAKEFILE = ROOT / "Makefile"
# the nested make must not join an outer make's jobserver or inherit its flags
MAKE_ENV = {k: v for k, v in os.environ.items() if k not in ("MAKEFLAGS", "MFLAGS", "MAKELEVEL", "PYTHON")}

# A bare interpreter run: a Python word that is not part of a path or a longer name, followed
# by an option or a script (`python3 tools/feed.py`, `python3 -m venv`), so not `rules/python`,
# `regress-python`, `lang: python'`, `$(PYTHON)` (case-sensitive) or `-m pip`.
BARE = re.compile(r"(?<![\w./$(-])python[0-9.]*\s+(?:-\w|[\w./$()-]*\.py\b)")
# an interpreter named by a path: only `.venv-oracle/bin/pip` is a recipe's (C40)
BIN = re.compile(r"[\w./-]*bin/(?:python|pip)[0-9.]*(?![\w.-])")
ALLOWED_BIN = {".venv-oracle/bin/pip"}
# the three definitions that name an interpreter themselves
DEFINITIONS = ("PYTHON  ?= python3", "PY      := .venv/bin/python", "ORACLE_PY  := .venv-oracle/bin/python")

ENTRY = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*==[A-Za-z0-9.+!_-]+")
HASH = re.compile(r"--hash=sha256:[0-9a-f]{64}")


def bare_interpreters(text):
    """[(line number, line)] of each non-comment Makefile line that runs an interpreter other
    than $(PY), $(PYTHON), $(ORACLE_PY) or .venv-oracle/bin/pip"""
    hits = []
    for n, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("#") or line in DEFINITIONS:
            continue
        if BARE.search(line) or set(BIN.findall(line)) - ALLOWED_BIN:
            hits.append((n, line))
    return hits


def requirement_problems(text):
    """what keeps `text` from being C53's requirements file: only `name==version` entries,
    each with at least one --hash=sha256: option, and no other option line"""
    problems, logical, entries = [], "", 0
    for raw in text.splitlines() + [""]:
        if raw.lstrip().startswith("#"):
            continue
        logical += raw.rstrip("\\").strip() + " "
        if raw.endswith("\\"):
            continue
        words, logical = logical.split(), ""
        if not words:
            continue
        if not ENTRY.fullmatch(words[0]):
            problems.append(f"not a name==version entry: {' '.join(words)[:80]}")
            continue
        entries += 1
        hashes = [w for w in words[1:] if HASH.fullmatch(w)]
        others = [w for w in words[1:] if not HASH.fullmatch(w)]
        if not hashes:
            problems.append(f"{words[0]}: no --hash=sha256: line")
        if others:
            problems.append(f"{words[0]}: not a --hash=sha256: option: {others[0]}")
    if not entries:
        problems.append("no entry")
    return problems


def recipe(text, target):
    """the recipe lines (tab-led, with their continuations) of the one `target:` rule that has
    a recipe; the others only add prerequisites"""
    found, out, inside = [], [], False
    for line in text.splitlines() + [""]:
        if inside and line.startswith("\t"):
            out.append(line[1:])
            continue
        if out:
            found.append(out)
        out, inside = [], line.split(":", 1)[0] == target and not line.startswith("\t")
    assert len(found) == 1, f"{len(found)} recipes for {target}"
    return found[0]


def stub_python(d, version):
    """an executable at d/py that prints `version` whatever its arguments (the probe's output)"""
    p = d / "py"
    p.write_text(f"#!/bin/sh\necho {version}\n")
    p.chmod(0o755)
    return p


INTERPRETER = """#!/bin/sh
echo "$*" >> '{log}'
case "$1 $2" in
  "-I -c") echo {version} ;;
  "-I -m") case "$3" in
      venv) mkdir -p .venv/bin && ln -sf '{self}' .venv/bin/python &&
            printf 'home = /x\\nversion = {version}.0\\n' > .venv/pyvenv.cfg; exit {venv_rc} ;;
      pip) exit 0 ;;
    esac ;;
esac
"""


def interpreter(d, version, venv_rc=0):
    """a stub base interpreter at d/base/python<version>: its probe prints `version`; `-m venv`
    makes .venv as venv does (bin/python a link to it, and pyvenv.cfg) and exits venv_rc;
    `-m pip` exits 0. Each call's arguments are appended to d/calls."""
    p = d / "base" / f"python{version}"
    p.parent.mkdir(exist_ok=True)
    p.write_text(INTERPRETER.format(log=d / "calls", version=version, self=p, venv_rc=venv_rc))
    p.chmod(0o755)
    return p


def make(d, *args, cwd=None):
    """make with d's copy of the Makefile, run in d (or in cwd, through -f)"""
    return subprocess.run(["make", "-C", str(cwd or d), "-f", str(d / "Makefile"), *args], env=MAKE_ENV,
                          stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=120)


class Interpreters(unittest.TestCase):
    """MAKE-3: every recipe line's interpreter is $(PY), $(PYTHON), $(ORACLE_PY) or
    .venv-oracle/bin/pip, and test-rules.sh's line 29 takes the one make passes"""

    def test_MAKE_3_the_detector_flags_only_a_bare_interpreter(self):
        text = "\n".join([
            "\tpython3 tools/feed.py x > y",                         # 1: bare
            "\t  $(LIMIT) -- python3 tools/compose.py p source-sink",  # 2: bare after a wrapper
            "\tpython build/x.py",                                   # 3: bare, no version
            "\t/usr/bin/python3 -m venv .venv",                      # 4: a path's interpreter
            "\t.venv/bin/python build/x.py",                         # 5: $(PY) written out
            "\t$(PY) tools/feed.py && $(PYTHON) -I -m venv .venv",
            "\ttools/scan.sh corpus rules/python",
            "PY_MAPS := $(shell grep -l '^lang: python' $(MAPS))",
            "\t$(ORACLE_PY) tools/oracle/python/oracle.py",
            "\t.venv-oracle/bin/pip install -q --require-hashes -r r.txt",
            "\t$(PY) -I -m pip install -q -r requirements.txt",
            "regress-python: $(PY)",
            "# python3 in a comment",
            "PYTHON  ?= python3",
        ])
        self.assertEqual([n for n, _ in bare_interpreters(text)], [1, 2, 3, 4, 5])

    def test_MAKE_3_no_makefile_line_runs_a_bare_interpreter(self):
        hits = bare_interpreters(MAKEFILE.read_text())
        self.assertEqual(hits, [], "\n".join(f"Makefile:{n}: {l.strip()[:100]}" for n, l in hits))

    def test_MAKE_3_test_rules_sh_line_29_runs_the_PYTHON_make_passes(self):
        lines = (ROOT / "tools/test-rules.sh").read_text().splitlines()
        self.assertIn('"${PYTHON:-python3}" "$REPO/tools/limit.py"', lines[28])
        rest = [l for l in lines if BARE.search(l.replace("${PYTHON:-python3}", ""))
                and not l.lstrip().startswith("#")]
        self.assertEqual(rest, [])

    def test_MAKE_3_test_passes_the_venv_interpreter_to_test_rules_sh(self):
        text = MAKEFILE.read_text()
        self.assertIn("test: $(PY)", text.splitlines())
        self.assertEqual(recipe(text, "test"), ["PYTHON=$(abspath $(PY)) tools/test-rules.sh"])

    def test_MAKE_3_the_PY_recipe_installs_hashed_wheels_and_every_PYTHON_call_is_isolated(self):
        text = MAKEFILE.read_text()
        lines = text.splitlines()
        self.assertIn("PYTHON  ?= python3", lines)
        self.assertIn("export PYTHON", lines)
        body = recipe(text, "$(PY)")
        pip = [l for l in body if " -m pip " in l]
        self.assertEqual(len(pip), 1, body)
        self.assertIn("--require-hashes", pip[0])
        self.assertIn("--only-binary=:all:", pip[0])
        self.assertIn("-r requirements.txt", pip[0])
        venv = [l for l in body if " -m venv " in l]
        # a failed venv removes .venv, so a half-built one is never taken as current
        self.assertEqual(venv, ["$(PYTHON) -I -m venv --clear .venv || { rm -rf .venv; exit 1; }"])
        # C40: the refusal comes before the venv is made
        refusal = [i for i, l in enumerate(body) if "3.11–3.14" in l]
        self.assertTrue(refusal and refusal[0] < body.index(venv[0]), body)
        # C53: -I on every -m venv and -m pip call, and every pip install is one (oracle-venv's
        # too, as .venv-oracle's interpreter); C65 (4): the probe is $(PYTHON) -I -c
        code = [l for l in lines if not l.lstrip().startswith("#")]
        for l in code:
            if re.search(r" -m (venv|pip) ", l):
                self.assertRegex(l, r"(\$\(PYTHON\)|\$\(PY\)|\$\(ORACLE_PY\)) -I -m (venv|pip) ", l)
            if re.search(r"\bpip3?\S* install\b", l):
                self.assertRegex(l, r"(\$\(PY\)|\$\(ORACLE_PY\)) -I -m pip install ", l)
        self.assertEqual(len([l for l in recipe(text, "oracle-venv") if "$(ORACLE_PY) -I -m pip install " in l]), 2)
        # the interpreter is the shared base one, through the link: never touched (review, round 1)
        self.assertEqual([l for l in code if re.search(r"\btouch\b.*\$\(PY\)", l)], [])
        for l in lines:
            if not l.lstrip().startswith("#"):
                for m in re.finditer(r"\$\(PYTHON\)\s+(-\S+)", l):
                    self.assertEqual(m.group(1), "-I", l)
        self.assertTrue(any(l.startswith("PYTHON_MM") and "$(shell $(PYTHON) -I -c " in l for l in lines))

    def test_MAKE_3_the_header_says_the_first_check_downloads_from_PyPI(self):
        header = []
        for l in MAKEFILE.read_text().splitlines():
            if not l.startswith("#"):
                break
            header.append(l)
        first = " ".join(header[:4])
        self.assertNotIn("no network", " ".join(header))
        for want in ("PyPI", "docs/BUILD.md", "3.11–3.14"):
            self.assertIn(want, first)


class Requirements(unittest.TestCase):
    """MAKE-6's format (C23, C53): `name==version` entries, each hashed, and no option line"""

    def test_MAKE_6_requirements_txt_is_exact_hashed_pins_of_pyyaml_jsonschema_and_their_dependencies(self):
        text = (ROOT / "requirements.txt").read_text()
        self.assertEqual(requirement_problems(text), [])
        names = {re.split("==", l)[0] for l in text.splitlines() if ENTRY.match(l)}
        self.assertLessEqual({"pyyaml", "jsonschema", "attrs", "referencing", "rpds-py",
                              "jsonschema-specifications"}, names)

    def test_MAKE_6_an_entry_lacking_a_hash_fails(self):
        text = (ROOT / "requirements.txt").read_text()
        cut = re.sub(r"(attrs==[^ ]+) \\\n(    --hash=sha256:[0-9a-f]{64}( \\\n)?)+", r"\1\n", text)
        self.assertNotEqual(cut, text)
        (problem,) = requirement_problems(cut)
        self.assertRegex(problem, r"^attrs==\S+: no --hash=sha256: line$")

    def test_MAKE_6_an_extra_index_url_line_fails(self):
        text = "--extra-index-url https://example.invalid/simple\n" + (ROOT / "requirements.txt").read_text()
        self.assertEqual(len(requirement_problems(text)), 1, requirement_problems(text))
        self.assertIn("--extra-index-url", requirement_problems(text)[0])

    def test_MAKE_6_a_range_or_an_option_after_an_entry_fails(self):
        h = "--hash=sha256:" + "0" * 64
        self.assertIn("not a name==version entry: pyyaml>=6 --hash=sha256:000",
                      requirement_problems(f"pyyaml>=6 {h}\n")[0])
        self.assertEqual(requirement_problems(f"pyyaml==6.0.3 {h} --no-binary pyyaml\n"),
                         ["pyyaml==6.0.3: not a --hash=sha256: option: --no-binary"])
        self.assertEqual(requirement_problems("# only a comment\n"), ["no entry"])


class VenvRule(unittest.TestCase):
    """MAKE-1, MAKE-2's failure paths and MAKE-7 on a copy of the Makefile in a temporary
    directory, with stub interpreters"""

    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.addCleanup(self._td.cleanup)
        self.d = pathlib.Path(self._td.name).resolve() / "repo"
        (self.d / "maps").mkdir(parents=True)
        (self.d / "maps/go.yaml").write_text("lang: go\nentries: []\n")
        shutil.copy2(MAKEFILE, self.d / "Makefile")
        (self.d / "requirements.txt").write_text("")
        self.age(self.d / "requirements.txt", -3600)

    @staticmethod
    def age(path, seconds):
        """set path's mtime (not a link's target's) to now + seconds"""
        t = time.time() + seconds
        os.utime(path, (t, t), follow_symlinks=False)

    def calls(self):
        f = self.d / "calls"
        return f.read_text().splitlines() if f.exists() else []

    def built_venv(self, cfg):
        """a .venv whose bin/python and pyvenv.cfg (`cfg`, or none) are newer than requirements.txt"""
        (self.d / ".venv/bin").mkdir(parents=True)
        (self.d / ".venv/bin/python").write_text("")
        if cfg is not None:
            (self.d / ".venv/pyvenv.cfg").write_text(cfg)

    def build(self, version="3.13"):
        """`make venv` with a stub base interpreter, which must succeed -> that interpreter"""
        py = interpreter(self.d, version)
        self.age(py, -7200)
        r = make(self.d, f"PYTHON={py}", "venv")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue((self.d / ".venv/bin/python").is_symlink())
        (self.d / ".venv/keep").write_text("")
        return py

    def test_MAKE_1_a_python_outside_3_11_to_3_14_is_refused_before_any_venv(self):
        for version in ("3.9", "3.10", "3.15", ""):
            with self.subTest(version=version):
                py = stub_python(self.d, version)
                r = make(self.d, f"PYTHON={py}", "venv")
                self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertIn("3.11–3.14", r.stderr)
                self.assertIn(f"PYTHON={py}", r.stderr)
                self.assertNotIn("-m venv", r.stdout)
                self.assertFalse((self.d / ".venv").exists())

    def test_MAKE_1_a_refused_or_misspelt_PYTHON_keeps_a_good_venv(self):
        self.build("3.13")
        for py in (interpreter(self.d, "3.10"), "pyhton3"):
            with self.subTest(python=str(py)):
                r = make(self.d, f"PYTHON={py}", "venv")
                self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertIn("3.11–3.14", r.stderr)
                self.assertIn(f"PYTHON={py}", r.stderr)
                self.assertNotIn("rm -rf .venv", r.stdout)
                self.assertTrue((self.d / ".venv/keep").exists())

    def test_MAKE_7_a_build_touches_no_interpreter_and_a_second_make_does_nothing(self):
        py = interpreter(self.d, "3.13")
        self.age(py, -7200)
        before = py.stat().st_mtime_ns
        r = make(self.d, f"PYTHON={py}", "venv")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(py.stat().st_mtime_ns, before)
        self.assertEqual(before, os.stat(self.d / ".venv/bin/python").st_mtime_ns)   # the link's target
        self.assertEqual(len([c for c in self.calls() if c.startswith("-I -m venv")]), 1)
        r = make(self.d, f"PYTHON={py}", "venv")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len([c for c in self.calls() if c.startswith("-I -m venv")]), 1, r.stdout)
        self.assertEqual(py.stat().st_mtime_ns, before)

    def test_MAKE_7_a_changed_requirements_txt_rebuilds_whatever_the_interpreters_age(self):
        py = self.build("3.13")
        self.age(self.d / "requirements.txt", 10)
        self.age(py, 20)                     # another checkout's build, through its own link
        r = make(self.d, "-n", f"PYTHON={py}", "venv")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("rm -rf .venv", r.stdout.splitlines())
        self.assertIn(" -I -m venv --clear .venv", r.stdout)

    def test_MAKE_7_a_current_venv_is_not_rebuilt_for_an_old_interpreter(self):
        py = self.build("3.13")
        self.age(py, -86400)
        r = make(self.d, "-n", f"PYTHON={py}", "venv")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("-m venv", r.stdout)

    def test_MAKE_2_a_failed_venv_leaves_no_venv(self):
        r = make(self.d, f"PYTHON={interpreter(self.d, '3.13', venv_rc=1)}", "venv")
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual([c for c in self.calls() if c.startswith("-I -m venv")], ["-I -m venv --clear .venv"])
        self.assertFalse(os.path.lexists(self.d / ".venv"))

    def test_MAKE_2_a_symlinked_venv_is_refused_and_its_target_is_untouched(self):
        py = interpreter(self.d, "3.13")
        for cfg in ("home = /x\nversion = 3.13.0\n", None):        # fresh, or stale through the link
            with self.subTest(cfg=cfg):
                target = pathlib.Path(tempfile.mkdtemp(dir=self.d.parent))
                (target / "keep").write_text("")
                if cfg:
                    (target / "pyvenv.cfg").write_text(cfg)
                link = self.d / ".venv"
                if os.path.lexists(link):
                    link.unlink()
                link.symlink_to(target, target_is_directory=True)
                r = make(self.d, f"PYTHON={py}", "venv")
                self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertIn(".venv is a symlink", r.stderr)
                self.assertNotIn("rm -rf .venv", r.stdout)       # venv-rebuild stopped too
                self.assertTrue(link.is_symlink())
                self.assertEqual(sorted(p.name for p in target.iterdir()), ["keep"] + (["pyvenv.cfg"] if cfg else []))
                self.assertEqual(self.calls()[-1:], ["-I -c import sys; print(*sys.version_info[:2], sep=\".\")"])

    def test_MAKE_2_make_f_from_another_directory_never_touches_its_venv(self):
        other = self.d.parent / "other"
        (other / ".venv").mkdir(parents=True)
        (other / ".venv/keep").write_text("")
        r = make(self.d, f"PYTHON={interpreter(self.d, '3.13')}", "venv", cwd=other)
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn(str(self.d), r.stderr)
        self.assertNotIn("rm -rf .venv", r.stdout)
        self.assertTrue((other / ".venv/keep").exists())
        self.assertFalse(any(c.startswith("-I -m") for c in self.calls()))

    def test_MAKE_7_a_venv_built_by_another_version_is_removed_and_rebuilt(self):
        self.built_venv("home = /x\nversion = 3.13.5\nexecutable = /x/python3.13\n")
        r = make(self.d, "-n", f"PYTHON={stub_python(self.d, '3.12')}", "venv")
        self.assertEqual(r.returncode, 0, r.stderr)
        out = r.stdout.splitlines()
        self.assertIn("rm -rf .venv", out)
        self.assertTrue(any(" -I -m venv --clear .venv" in l for l in out), r.stdout)
        self.assertLess(out.index("rm -rf .venv"), [i for i, l in enumerate(out) if "-m venv" in l][0])

    def test_MAKE_7_a_venv_without_pyvenv_cfg_is_rebuilt(self):
        self.built_venv(None)
        r = make(self.d, "-n", f"PYTHON={stub_python(self.d, '3.14')}", "venv")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("rm -rf .venv", r.stdout.splitlines())

    def test_MAKE_7_a_venv_of_the_same_version_is_left_alone(self):
        # `version_info` (written by some tools beside `version`) is not read as the version
        self.built_venv("home = /x\nversion_info = 3.12.1.final.0\nversion = 3.13.5\n")
        r = make(self.d, "-n", f"PYTHON={stub_python(self.d, '3.13')}", "venv")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("rm -rf .venv", r.stdout)
        self.assertNotIn("-m venv", r.stdout)


if __name__ == "__main__":
    unittest.main()
