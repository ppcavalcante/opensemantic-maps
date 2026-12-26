"""
tools/oracle/python/resolve.py and oracle.py against the pinned mypy (T11, T13,
T14, T15, T31, T46; python-surface-gaps T51).

Run by `make oracle-test` with the .venv-oracle Python. Under `make unit` (the
repo's .venv, no mypy) every test here is skipped; `make oracle-test` sets
ORACLE_REQUIRED=1, and then a missing mypy is an error, never a skip.
"""
import importlib.metadata, json, os, pathlib, re, subprocess, sys, tempfile, unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[2]
REQ = ROOT / "tools/oracle/python/requirements.txt"
ORACLE = ROOT / "tools/oracle/python/oracle.py"
FIXTURES = ROOT / "tests/python/oracle"
sys.path.insert(0, str(ROOT / "tools/oracle/python"))

try:
    import mypy  # noqa: F401
    HAVE_MYPY = True
except ImportError:
    HAVE_MYPY = False
    if os.environ.get("ORACLE_REQUIRED"):
        raise
if HAVE_MYPY:
    from mypy.modulefinder import BuildSource
    import resolve
needs_mypy = unittest.skipUnless(HAVE_MYPY, "needs the .venv-oracle mypy (make oracle-venv)")


def norm(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def pinned():
    """requirements.txt -> {name: (version, {sha256})}"""
    reqs, cur = {}, None
    for line in REQ.read_text().splitlines():
        line = line.split("#", 1)[0].strip().rstrip("\\").strip()
        if (m := re.match(r"^([A-Za-z0-9][A-Za-z0-9._-]*)==(\S+)", line)):
            cur = norm(m[1]); reqs[cur] = (m[2], set())
        for h in re.findall(r"--hash=sha256:([0-9a-f]{64})", line):
            reqs[cur][1].add(h)
    return reqs


@needs_mypy
class Pins(unittest.TestCase):
    """T11 (C17, TM8): the resolver refuses any mypy or typeshed but the pinned ones."""

    def test_pins_accept_the_installed_mypy(self):
        self.assertIsNone(resolve.check_pins())

    def test_pins_refuse_another_typeshed(self):
        with mock.patch.object(resolve, "TYPESHED_SHA256", "0" * 64):
            with self.assertRaises(resolve.PinError) as e:
                resolve.check_pins()
        self.assertEqual(str(e.exception), "typeshed digest")

    def test_pins_cover_the_mypy_extensions_stub(self):
        """mypy reads typeshed/stubs/mypy-extensions as a core module (_Confined
        allows it), so an edit there must fail the digest as one in stdlib does"""
        import shutil
        with tempfile.TemporaryDirectory() as tmp:
            copy = pathlib.Path(tmp, "typeshed")
            for tree in ("stdlib", "stubs/mypy-extensions"):
                shutil.copytree(pathlib.Path(resolve.TYPESHED, tree), copy / tree)
            with mock.patch.object(resolve, "TYPESHED", str(copy)):
                resolve.check_pins()                           # an identical copy passes
                stub = copy / "stubs/mypy-extensions/mypy_extensions.pyi"
                stub.write_text(stub.read_text() + "\ndef planted() -> None: ...\n")
                with self.assertRaises(resolve.PinError) as e:
                    resolve.check_pins()
        self.assertEqual(str(e.exception), "typeshed digest")

    def test_pins_refuse_another_mypy(self):
        with mock.patch.object(resolve, "MYPY_VERSION", "2.3.0"):
            with self.assertRaises(resolve.PinError) as e:
                resolve.check_pins()
        self.assertEqual(str(e.exception), "mypy version")


@needs_mypy
class BuildOptions(unittest.TestCase):
    """T13 (C13, C39): build() sets its own Options; none of them comes from outside."""

    def test_options_invariants_hold_with_mypypath_set(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = pathlib.Path(tmp, "one.py")
            src.write_text("import os\nos.getcwd()\n")
            canary = pathlib.Path(tmp, "canary")
            canary.mkdir()
            with mock.patch.dict(os.environ, {"MYPYPATH": str(canary)}):
                r1 = resolve.build([BuildSource(str(src), "one")], "win32", (3, 14))
                r2 = resolve.build([BuildSource(str(src), "one")], "linux", (3, 14))
        o = r1.manager.options
        self.assertEqual(o.follow_imports, "skip")
        self.assertIs(o.follow_imports_for_stubs, False)
        self.assertEqual(o.plugins, [])
        self.assertIsNone(o.python_executable)
        self.assertIs(o.install_types, False)
        self.assertIsNone(o.custom_typeshed_dir)
        self.assertEqual(o.mypy_path, [])
        self.assertIs(o.incremental, False)
        self.assertIsNone(o.config_file)
        self.assertEqual(o.num_workers, 0)
        self.assertEqual(o.report_dirs, {})
        self.assertIs(o.preserve_asts, True)
        self.assertIs(o.export_types, True)
        self.assertIs(o.check_untyped_defs, True)
        self.assertEqual((o.platform, o.python_version), ("win32", (3, 14)))
        self.assertEqual(r1.manager.search_paths.mypy_path, ())
        self.assertEqual(r1.manager.search_paths.package_path, ())
        tmpdir = os.path.realpath(tempfile.gettempdir())
        c1, c2 = r1.manager.options.cache_dir, r2.manager.options.cache_dir
        self.assertTrue(os.path.realpath(c1).startswith(tmpdir + os.sep), c1)
        self.assertNotEqual(c1, c2)                 # fresh per build
        self.assertFalse(os.path.exists(c1))        # and removed after it
        self.assertIn("one", r1.files)


@needs_mypy
class PublicSpellingsFirst(unittest.TestCase):
    """T51 (python-surface-gaps C13): a private definition a public module
    re-exports keeps that public id; `_`-named spellings come second"""

    def test_public_reexport_wins(self):
        sys.path.insert(0, str(ROOT / "build"))
        import surface_python
        versions = surface_python.read_versions()
        live = sorted(m for m, e in surface_python.stub_modules(versions).items()
                      if versions[e][0] <= (3, 14) and (versions[e][1] is None or versions[e][1] >= (3, 14)))
        res = resolve.build([BuildSource(None, "__t51__", "".join(f"import {m}\n" for m in live))], "linux", (3, 14))
        r = resolve.Resolver(res.files)
        self.assertEqual(r.site_id("_sqlite3.connect"), "sqlite3.connect")


def run_oracle(root, files, platform, cwd=None, eol="\n", raw=None):
    """oracle.py through its CLI -> (exit code, stdout lines, stderr); `raw` bytes
    replace the list file's content"""
    with tempfile.NamedTemporaryFile("wb", suffix=".files") as lst:
        lst.write(raw if raw is not None else "".join(f + eol for f in files).encode())
        lst.flush()
        r = subprocess.run([sys.executable, str(ORACLE), "--root", str(root), "--files", lst.name,
                            "--platform", platform], capture_output=True, text=True, cwd=cwd)
    return r.returncode, r.stdout.splitlines(), r.stderr


def tree(base, files):
    """write {relative path: text} under base; a text starting with '->' makes a symlink"""
    for rel, text in files.items():
        f = pathlib.Path(base, rel)
        f.parent.mkdir(parents=True, exist_ok=True)
        if text.startswith("->"):
            f.symlink_to(text[2:])
        else:
            f.write_text(text)
    return pathlib.Path(base)


APP = "import json\nimport evil\n\nevil.f()\njson.loads('1')\n"


@needs_mypy
class SiteIds(unittest.TestCase):
    """T14 (C18, C43): sites come out under their public stdlib id, per platform."""

    def test_site_ids_normalised_linux(self):
        code, lines, err = run_oracle(FIXTURES / "basic", ["app.py"], "linux")
        self.assertEqual(code, 0, err)
        for want in ("posixpath.join\tcall\tapp.py\t8",
                     "builtins.open\tcall\tapp.py\t9",
                     "io.TextIOBase.read\tcall\tapp.py\t9",
                     "sqlite3.connect\tcall\tapp.py\t12",
                     "sqlite3.Connection.execute\tcall\tapp.py\t12",
                     "#file\t-\tapp.py\t1"):
            self.assertIn(want, lines)
        self.assertFalse([l for l in lines if l.startswith(("_", "ntpath."))], lines)

    def test_forms(self):
        """call, write (assign/del/starred/with-as/subscript store), ref (a read of a
        variable or attribute), value (a function used without a call)"""
        code, lines, err = run_oracle(FIXTURES / "basic", ["app.py"], "linux")
        self.assertEqual(code, 0, err)
        for want in ("sys.argv\twrite\tapp.py\t33",          # sys.argv = ["x"]
                     "sys.argv\tref\tapp.py\t34",            # x = sys.argv
                     "os.system\tvalue\tapp.py\t35",         # f = os.system
                     "os.environ\twrite\tapp.py\t36",        # os.environ["A"] = "b"
                     "sys.argv\twrite\tapp.py\t37",          # del sys.argv
                     "sys.argv\twrite\tapp.py\t38",          # (*sys.argv,) = []
                     "sys.stdout\twrite\tapp.py\t39",        # with open("f") as sys.stdout
                     "typing.IO.write\tcall\tapp.py\t41",    # sys.stderr.write("x")
                     "functools.cache\tcall\tapp.py\t44",    # @functools.cache
                     "sys.argv\twrite\tapp.py\t47",          # sys.argv += ["x"]
                     "sys.argv\twrite\tapp.py\t48"):         # for sys.argv in [[]]:
            self.assertIn(want, lines)
        for unwanted in ("sys.argv\tref\tapp.py\t33", "os.system\tref\tapp.py\t35",
                         "os.environ\tref\tapp.py\t36"):
            self.assertNotIn(unwanted, lines)
        # sys.stderr is `TextIO | MaybeNone` (Any): it resolved, so no Any count (C4)
        self.assertNotIn("#count\tany\tapp.py\t41", lines)

    def test_site_ids_normalised_win32(self):
        code, lines, err = run_oracle(FIXTURES / "basic", ["app.py"], "win32")
        self.assertEqual(code, 0, err)
        self.assertIn("ntpath.join\tcall\tapp.py\t8", lines)
        self.assertNotIn("posixpath.join\tcall\tapp.py\t8", lines)


@needs_mypy
class Confinement(unittest.TestCase):
    """TM7, TM9 (C39): mypy reads nothing outside the corpus and the pinned stdlib."""

    def test_unlisted_stub_symlinked_outside_root_is_not_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            outside = tree(tmp, {"outside/evil.pyi": "OUTSIDE_MARKER = 1\ndef f(:\n"})
            corpus = tree(tmp, {"corpus/app.py": APP, "corpus/evil.pyi": f"->{outside}/outside/evil.pyi"})
            code, lines, err = run_oracle(corpus / "corpus", ["app.py"], "linux")
        self.assertEqual(code, 0, err)
        self.assertNotIn("Traceback", err)
        self.assertNotIn("OUTSIDE_MARKER", err + "\n".join(lines))
        self.assertIn("#count\tany\tapp.py\t4", lines)       # evil.f(): evil is missing, so Any
        self.assertIn("json.loads\tcall\tapp.py\t5", lines)

    def test_stub_in_working_directory_does_not_replace_stdlib(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = tree(tmp, {"cwd/json.pyi": "def loads(s: str) -> int: ...\n", "corpus/app.py": APP})
            code, lines, err = run_oracle(base / "corpus", ["app.py"], "linux", cwd=base / "cwd")
        self.assertEqual(code, 0, err)
        self.assertIn("json.loads\tcall\tapp.py\t5", lines)

    def test_two_routes_through_a_symlink_do_not_widen_confinement(self):
        """each entry's real path is under --root, but their shared TEXTUAL prefix
        `up` resolves to the corpus's parent: confinement must follow the real paths"""
        with tempfile.TemporaryDirectory() as tmp:
            base = pathlib.Path(os.path.realpath(tmp))
            tree(base, {"outside/evilmod.pyi": "OUTSIDE_MARKER = 1\ndef f(:\n",
                        "corpus/x.py": "import evilmod\nimport os\nevilmod.f()\nos.getcwd()\n",
                        "corpus/y.py": "import os\nos.getpid()\n"})
            tree(base, {"corpus/up": f"->{base}", "corpus2": f"->{base}/corpus",
                        "corpus/evilmod.pyi": f"->{base}/outside/evilmod.pyi"})
            code, lines, err = run_oracle(base / "corpus", ["up/corpus/x.py", "up/corpus2/y.py"], "linux")
        self.assertEqual(code, 0, err)
        self.assertNotIn("evilmod", err)
        self.assertNotIn("OUTSIDE_MARKER", err + "\n".join(lines))
        self.assertIn("#count\tany\tup/corpus/x.py\t3", lines)     # evilmod.f(): missing, so Any
        self.assertIn("os.getcwd\tcall\tup/corpus/x.py\t4", lines)  # paths stay as listed
        self.assertIn("os.getpid\tcall\tup/corpus2/y.py\t2", lines)

    def test_unlisted_malformed_stub_in_root_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            corpus = tree(tmp, {"app.py": APP, "evil.pyi": "def f(:\n"})
            code, lines, err = run_oracle(corpus, ["app.py"], "linux")
        self.assertEqual(code, 1, err)
        self.assertEqual(lines, [])
        self.assertEqual(len(err.strip().splitlines()), 1, err)
        self.assertTrue(err.startswith("oracle: "), err)
        self.assertIn("evil.pyi", err)


@needs_mypy
class FilesList(unittest.TestCase):
    """The --files contract: every entry a regular file under --root, or exit 2."""

    def test_missing_entry_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            corpus = tree(tmp, {"app.py": "import os\nos.getcwd()\n"})
            code, lines, err = run_oracle(corpus, ["app.py", "nope.py"], "linux")
        self.assertEqual(code, 2, err)
        self.assertIn("nope.py", err)
        self.assertNotIn("Traceback", err)

    def test_listed_symlink_out_of_root_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = tree(tmp, {"outside/x.py": "import os\nos.getcwd()\n", "corpus/app.py": "x = 1\n"})
            tree(tmp, {"corpus/link.py": f"->{base}/outside/x.py"})
            code, lines, err = run_oracle(base / "corpus", ["app.py", "link.py"], "linux")
        self.assertEqual(code, 2, err)
        self.assertIn("link.py", err)
        self.assertEqual(lines, [])

    def test_dotdot_through_symlink_exits_2(self):
        """realpath resolves `up` before `..`, mypy's abspath applies `..` to the text:
        the two disagree, so a non-normal entry is refused outright"""
        with tempfile.TemporaryDirectory() as tmp:
            # realpath: corpus/a/b/../../outside_secret.py = corpus/outside_secret.py (benign);
            # abspath, what mypy gets: corpus/up/../../outside_secret.py = <tmp>/outside_secret.py
            base = tree(tmp, {"outside_secret.py": "import os\nos.getcwd()\n",
                              "corpus/app.py": "x = 1\n", "corpus/outside_secret.py": "x = 1\n",
                              "corpus/a/b/in.py": "y = 2\n"})
            tree(tmp, {"corpus/up": f"->{base}/corpus/a/b"})
            code, lines, err = run_oracle(base / "corpus", ["app.py", "up/../../outside_secret.py"], "linux")
        self.assertEqual(code, 2, err)
        self.assertIn("up/../../outside_secret.py", err)
        self.assertEqual(lines, [])

    def test_absolute_entry_exits_2(self):
        app = str(FIXTURES / "basic/app.py")
        code, lines, err = run_oracle(FIXTURES / "basic", [app], "linux")
        self.assertEqual(code, 2, err)
        self.assertIn(app, err)
        self.assertEqual(lines, [])

    def test_no_file_checked_exits_2(self):
        code, lines, err = run_oracle(FIXTURES / "unchecked", ["syntax_error.py"], "linux")
        self.assertEqual(code, 2, err)
        self.assertIn("no file", err)

    def test_same_module_name_each_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            corpus = tree(tmp, {"a/conftest.py": "import os\nos.getcwd()\n",
                                "b/conftest.py": "import os\n\nos.getpid()\n"})
            code, lines, err = run_oracle(corpus, ["a/conftest.py", "b/conftest.py"], "linux")
        self.assertEqual(code, 0, err)
        for want in ("#file\t-\ta/conftest.py\t1", "#file\t-\tb/conftest.py\t1",
                     "os.getcwd\tcall\ta/conftest.py\t2", "os.getpid\tcall\tb/conftest.py\t3"):
            self.assertIn(want, lines)
        self.assertFalse([l for l in lines if l.startswith("#count")], lines)

    def test_nul_in_entry_exits_2(self):
        code, lines, err = run_oracle(FIXTURES / "basic", None, "linux", raw=b"app.py\x00\n")
        self.assertEqual(code, 2, err)
        self.assertEqual(len(err.strip().splitlines()), 1, err)
        self.assertIn("'app.py\\x00'", err)
        self.assertEqual(lines, [])

    def test_non_utf8_list_exits_2(self):
        code, lines, err = run_oracle(FIXTURES / "basic", None, "linux", raw=b"app.py\n\xff\xfe.py\n")
        self.assertEqual(code, 2, err)
        self.assertEqual(len(err.strip().splitlines()), 1, err)
        self.assertIn("UTF-8", err)
        self.assertEqual(lines, [])

    def test_crlf_list_is_read(self):
        code, lines, err = run_oracle(FIXTURES / "basic", ["app.py"], "linux", eol="\r\n")
        self.assertEqual(code, 0, err)
        self.assertIn("#file\t-\tapp.py\t1", lines)


@needs_mypy
class Counted(unittest.TestCase):
    """T15 (C19): what mypy cannot resolve is counted apart, never a site."""

    def test_any_and_unchecked_counted(self):
        code, lines, err = run_oracle(FIXTURES / "unchecked", ["requests_any.py", "syntax_error.py"], "linux")
        self.assertEqual(code, 0, err)
        self.assertIn("#count\tany\trequests_any.py\t5", lines)       # requests.get(u).json()
        self.assertIn("#count\tunchecked\tsyntax_error.py\t5", lines)  # def broken(:
        self.assertEqual([l for l in lines if l.endswith("\trequests_any.py\t5") and not l.startswith("#")], [])
        self.assertEqual([l for l in lines if "\tsyntax_error.py\t" in l and not l.startswith("#count")], [])
        # the rest of the corpus is still analysed
        self.assertIn("#file\t-\trequests_any.py\t1", lines)
        self.assertIn("os.getcwd\tcall\trequests_any.py\t4", lines)


@needs_mypy
class PinnedInstall(unittest.TestCase):
    """T31 (TM12): every distribution the oracle env holds is hash-pinned."""

    def test_install_report_every_distribution_hashed(self):
        reqs = pinned()
        with tempfile.TemporaryDirectory() as tmp:
            report = pathlib.Path(tmp) / "report.json"
            r = subprocess.run(
                [sys.executable, "-m", "pip", "install", "--dry-run", "--ignore-installed", "--quiet",
                 "--report", str(report), "--require-hashes", "--no-build-isolation",
                 "--no-binary", "mypy", "-r", str(REQ)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            items = json.loads(report.read_text())["install"]
        self.assertTrue(items, "pip reported nothing to install")
        names = set()
        for it in items:
            name, version = norm(it["metadata"]["name"]), it["metadata"]["version"]
            sha = it["download_info"]["archive_info"]["hashes"]["sha256"]
            names.add(name)
            self.assertIn(name, reqs, f"{name} {version} is not pinned")
            self.assertEqual(reqs[name][0], version, name)
            self.assertIn(sha, reqs[name][1], f"{name} {version}: {sha} not in requirements.txt")
        # the build dependencies --no-build-isolation relies on
        self.assertLessEqual({"setuptools", "wheel"}, names)

    def test_installed_distributions_pinned(self):
        reqs = pinned()
        for d in importlib.metadata.distributions():
            name = norm(d.metadata["Name"])
            if name == "pip":                # ensurepip's copy, from the host interpreter
                continue
            self.assertIn(name, reqs, f"{name} {d.version} installed but not pinned")
            self.assertEqual(reqs[name][0], d.version, name)


SURFACE_FILE = ROOT / "coverage/python-api-surface.txt"


def surface_classes(text):
    """surface text -> {class id: ([bases in listed order], [platforms], removed?)}"""
    out = {}
    for line in text.splitlines():
        if line.startswith("#"):
            continue
        sid, kind, _, _, detail = line.split("\t")
        if kind != "class":
            continue
        f = dict(x.split("=", 1) for x in detail.split(";")) if detail != "-" else {}
        out[sid] = (f["bases"].split(",") if f.get("bases") else [], f["platforms"].split(","), "removed" in f)
    return out


@needs_mypy
class BasesInDeclarationOrder(unittest.TestCase):
    """T46 (C75; python-surface-gaps C15, C10): `bases=` lists a class's public
    bases in declaration order, in the surface the builder writes (every build
    merged) and in the committed one. The expected order of a class comes from
    the builds its details come from: its 3.14 builds, else those of the newest
    version that has it. Each build keeps only its classes' orders, never its
    Resolver (18 builds)."""

    @classmethod
    def setUpClass(cls):
        import io as _io
        from contextlib import redirect_stderr, redirect_stdout
        from mypy.lookup import lookup_fully_qualified
        from mypy.nodes import TypeAlias as _Alias, TypeInfo as _Info
        sys.path.insert(0, str(ROOT / "build"))
        import surface_python
        builds, last = [], {}                     # [(platform, version, {class id: bases})]
        built = set()                             # every id some build produced as an item
        real_build, real_resolver = resolve.build, resolve.Resolver

        def build(sources, platform, version):
            last["pv"] = (platform, tuple(version))
            return real_build(sources, platform, version)

        def expected(r, info):
            """mypy's TypeInfo.bases in order: builtins.object left out, a base
            with no public id replaced in place by its own bases (the same rule,
            recursively), a repeat dropped after its first occurrence"""
            got = []
            for b in info.bases:
                pid = r._public_id(b.type.fullname)
                for x in ([pid] if pid else expected(r, b.type)):
                    if x != "builtins.object" and x not in got:
                        got.append(x)
            return got

        class Recording(real_resolver):
            def items(self, public):
                found = list(super().items(public))
                built.update(it.id for it in found)
                orders = {}
                for it in found:
                    if it.kind != "class":
                        continue
                    st = lookup_fully_qualified(it.id, self.modules)
                    node = st.node if st else None
                    if isinstance(node, _Alias):
                        node = resolve._aliased_class(node)
                    if isinstance(node, _Info):
                        orders[it.id] = tuple(expected(self, node))
                builds.append((*last["pv"], orders))
                return iter(found)

        out, err = _io.StringIO(), _io.StringIO()
        with mock.patch.object(resolve, "build", build), mock.patch.object(resolve, "Resolver", Recording), \
                redirect_stdout(out), redirect_stderr(err):
            code = surface_python.main(["--previous", str(SURFACE_FILE)])
        assert code == 0, err.getvalue()[-2000:]
        assert len(builds) == 18, len(builds)
        cls.fresh = surface_classes(out.getvalue())

        # C18(3): a folded id is a spelling of its survivor (an alias that some
        # build produced as an item), and so is every reference to it or its members
        fold = {}
        for line in out.getvalue().splitlines():
            if not line.startswith("#"):
                sid, _, _, _, detail = line.split("\t")
                f = dict(x.split("=", 1) for x in detail.split(";")) if detail != "-" else {}
                fold.update({a: sid for a in f.get("aliases", "").split(",") if a in built})

        def rename(ref):
            parts = ref.split(".")
            for k in range(len(parts), 0, -1):
                if (pre := ".".join(parts[:k])) in fold:
                    return fold[pre] + ref[len(pre):]
            return ref

        cls.want, cls.unchecked = {}, []
        for sid in sorted(cls.fresh):
            have = {v for _, v, orders in builds if sid in orders}
            dv = (3, 14) if (3, 14) in have else max(have, default=None)
            orders = {tuple(dict.fromkeys(b for b in map(rename, orders[sid]) if b != sid))
                      for _, v, orders in builds if v == dv and sid in orders}
            if orders:
                cls.want[sid] = orders
            else:
                cls.unchecked.append(sid)

    def test_every_surface_class_lists_its_bases_in_declaration_order(self):
        mismatch = {sid: (self.fresh[sid][0], sorted(w)) for sid, w in self.want.items()
                    if len(w) != 1 or tuple(self.fresh[sid][0]) not in w}
        print(f"\nT46: {len(self.want)} surface classes checked against mypy, {len(mismatch)} mismatches, "
              f"{len(self.unchecked)} not found in any build: {self.unchecked}", file=sys.stderr)
        self.assertEqual(mismatch, {})
        self.assertEqual(self.unchecked, [])
        self.assertEqual(self.fresh["http.server.ThreadingHTTPServer"][0],
                         ["socketserver.ThreadingMixIn", "http.server.HTTPServer"])

    def test_committed_surface_matches(self):
        committed = surface_classes(SURFACE_FILE.read_text())
        self.assertEqual({s: c[0] for s, c in committed.items()}, {s: c[0] for s, c in self.fresh.items()})


if __name__ == "__main__":
    unittest.main()
