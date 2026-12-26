"""
tools/oracle/python/oracle.py: the #count categories (C36 as amended by Q17),
super() sites, --receiver-forms (C47) and the Gate 3 lines T12, T15-T18, T21.

Run by `make oracle-test` with the .venv-oracle Python. Under `make unit` (no
mypy) every test here is skipped; ORACLE_REQUIRED=1 makes a missing mypy an error.
"""
import json, os, pathlib, shutil, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
ORACLE = ROOT / "tools/oracle/python/oracle.py"
FIXTURES = ROOT / "tests/python/oracle"
sys.path.insert(0, str(ROOT / "tools/oracle/python"))
sys.path.insert(0, str(ROOT / "tests/tools"))
from bindings_check import sidecar_problems, tree  # noqa: E402

try:
    import mypy  # noqa: F401
    HAVE_MYPY = True
except ImportError:
    HAVE_MYPY = False
    if os.environ.get("ORACLE_REQUIRED"):
        raise
needs_mypy = unittest.skipUnless(HAVE_MYPY, "needs the .venv-oracle mypy (make oracle-venv)")


def run(root, files, platform="linux", forms=None, env=None, cwd=None):
    """oracle.py through its CLI -> (exit code, stdout lines, stderr)"""
    with tempfile.NamedTemporaryFile("w", suffix=".files") as lst:
        lst.write("".join(f + "\n" for f in files))
        lst.flush()
        argv = [sys.executable, str(ORACLE), "--root", str(root), "--files", lst.name, "--platform", platform]
        if forms is not None:
            argv += ["--receiver-forms", str(forms)]
        r = subprocess.run(argv, capture_output=True, text=True, env=env, cwd=cwd)
    return r.returncode, r.stdout.splitlines(), r.stderr


@needs_mypy
class Counted(unittest.TestCase):
    """T15, extended (C36 as amended by Q17): every stdlib use that is not an
    item is exactly one #count line, never silence."""

    @classmethod
    def setUpClass(cls):
        cls.code, cls.lines, cls.err = run(FIXTURES / "anytype", ["app.py"])

    def at(self, line):
        return sorted(l for l in self.lines if l.endswith(f"\tapp.py\t{line}"))

    def test_dunder_is_counted(self):
        self.assertEqual(self.code, 0, self.err)
        self.assertEqual(self.at(11), ["#count\tdunder\tapp.py\t11", "builtins.print\tcall\tapp.py\t11"])

    def test_private_name_is_counted(self):
        """optparse.Option._long_opts: a private member is not an item"""
        self.assertEqual(self.code, 0, self.err)
        self.assertEqual(self.at(12), ["#count\tprivate-name\tapp.py\t12", "builtins.print\tcall\tapp.py\t12"])

    def test_admitted_private_module_name_is_a_site(self):
        """os._exit: a private module-level function is an item (python-surface-gaps
        C14), so its use is a site, not a count"""
        self.assertEqual(self.code, 0, self.err)
        self.assertEqual(self.at(13), ["os._exit\tcall\tapp.py\t13"])     # last: os._exit never returns

    def test_read_through_a_stub_getattr_is_any(self):
        """optparse.Values declares no cache_dir: the stub's __getattr__ types it"""
        self.assertEqual(self.code, 0, self.err)
        self.assertEqual(self.at(10), ["#count\tany\tapp.py\t10", "builtins.print\tcall\tapp.py\t10"])

    def test_not_in_surface_is_the_rest(self):
        """No fixture reaches it: after Q17 site_id returns NotInSurface only for a
        dunder, a name with a `_`-prefixed part (an unreachable private class's
        member included: `ctypes._NamedFuncPointer().restype` resolves to
        `_ctypes.CFuncPtr.restype`) or a non-identifier, so the classifier is
        tested directly."""
        import oracle
        self.assertEqual(oracle.category("builtins.object.__init__"), "dunder")
        self.assertEqual(oracle.category("builtins.__import__"), "dunder")
        self.assertEqual(oracle.category("urllib.parse._SplitResultBase._replace"), "private-name")
        self.assertEqual(oracle.category("_ctypes.CFuncPtr.restype"), "private-name")
        self.assertEqual(oracle.category("decimal.DecimalTuple.digits-redefinition"), "not-in-surface")
        self.assertEqual(oracle.category("json.loads"), "not-in-surface")


@needs_mypy
class FilesGuard(unittest.TestCase):
    """F6: the oracle's own --files guard refuses a name that is not printable
    (a tab would split a TSV row), as corpus.py does. A CR cannot reach it: the
    list is read with universal newlines, so `c\rd.py` is two entries."""

    def test_unprintable_entry_exits_2(self):
        for name in ("a\tb.py", "e\x1bf.py"):
            with self.subTest(name=repr(name)), tempfile.TemporaryDirectory() as tmp:
                pathlib.Path(tmp, name).write_text("import os\n\nos.environ.get('a')\n")
                code, lines, err = run(tmp, [name])
                self.assertEqual(code, 2, err)
                self.assertEqual(lines, [])
                self.assertIn("not a plain relative path", err)


@needs_mypy
class Super(unittest.TestCase):
    """probe-4: `super().x` is a site like any member (a SuperExpr, not a MemberExpr)."""

    def test_super_sites(self):
        code, lines, err = run(FIXTURES / "super", ["app.py"])
        self.assertEqual(code, 0, err)
        self.assertIn("#count\tdunder\tapp.py\t7", lines)                  # super().__init__()
        self.assertIn("logging.Formatter.format\tcall\tapp.py\t12", lines)  # super().format(record)


@needs_mypy
class AnnotatedOverride(unittest.TestCase):
    """A corpus class whose declaration of a stdlib member may not exist at
    runtime (a bare annotation, a TYPE_CHECKING-only def) before a stdlib class
    in the MRO: which one runs is unknowable statically, so the use is
    `#count ambiguous`: never an invented site, never silence."""

    def at(self, lines, line):
        return sorted(l for l in lines if l.endswith(f"\tapp.py\t{line}"))

    def test_bare_annotation_is_ambiguous(self):
        code, lines, err = run(FIXTURES / "annotated", ["app.py"])
        self.assertEqual(code, 0, err)
        self.assertEqual(self.at(lines, 6), ["#count\tambiguous\tapp.py\t6"])            # p: P
        self.assertIn("subprocess.Popen.communicate\tcall\tapp.py\t7", lines)          # q: subprocess.Popen

    def test_type_checking_only_method_is_ambiguous(self):
        code, lines, err = run(FIXTURES / "typecheck_only", ["app.py"])
        self.assertEqual(code, 0, err)
        self.assertEqual(self.at(lines, 7), ["#count\tambiguous\tapp.py\t7"])

    def test_stored_annotation_is_ambiguous_and_a_dataclass_field_is_the_corpus_member(self):
        """exP2: `self.communicate = mine` in __init__ (a write, line 7; a call, line 12)
        is ambiguous; a dataclass field is a real attribute: no site, no count"""
        code, lines, err = run(FIXTURES / "assigned", ["app.py"])
        self.assertEqual(code, 0, err)
        self.assertEqual(self.at(lines, 7), ["#count\tambiguous\tapp.py\t7"])
        self.assertEqual(self.at(lines, 12), ["#count\tambiguous\tapp.py\t12"])
        self.assertEqual(self.at(lines, 13), [])
        self.assertEqual([l for l in lines if l.startswith("subprocess.Popen.communicate")], [])

    def ambiguous_only(self, fixture, *want):
        code, lines, err = run(FIXTURES / fixture, ["app.py"])
        self.assertEqual(code, 0, err)
        for line in want:
            self.assertEqual(self.at(lines, line), [f"#count\tambiguous\tapp.py\t{line}"])
        self.assertEqual([l for l in lines if l.startswith("subprocess.Popen.communicate")], [])

    def test_type_checking_def_with_runtime_else_is_ambiguous(self):
        self.ambiguous_only("q1_type_checking_else", 10)        # exQ1

    def test_store_from_a_subclass_is_ambiguous(self):
        self.ambiguous_only("q2_subclass_store", 8, 10)         # exQ2: the write and the call

    def test_store_from_a_factory_is_ambiguous(self):
        self.ambiguous_only("q3_factory_store", 8, 10)          # exQ3

    def test_store_from_a_closure_is_ambiguous(self):
        self.ambiguous_only("q4_closure_store", 8, 11)          # exQ4

    def test_valueless_classvar_is_ambiguous(self):
        # exR1: `x: ClassVar[...]`, never set; also in a dataclass (a ClassVar is no field)
        self.ambiguous_only("r1_classvar", 7, 16)

    def test_dataclass_field_without_default_or_init_is_ambiguous(self):
        """exR2: `field(init=False)` with no default: dataclasses deletes the class
        attribute and __init__ never sets it (exP2's plain field, line 13, stays
        the corpus member: see above)"""
        self.ambiguous_only("r2_field_init_false", 7)

    def test_plain_override_is_the_corpus_method(self):
        """`def communicate` in the corpus class runs: no site, no count"""
        code, lines, err = run(FIXTURES / "override", ["app.py"])
        self.assertEqual(code, 0, err)
        self.assertEqual(self.at(lines, 11), [])


@needs_mypy
class Shadowed(unittest.TestCase):
    """T16 (TM3): a corpus module with a stdlib module's name is counted, never a site."""

    def test_local_subprocess_is_shadowed(self):
        code, lines, err = run(FIXTURES / "shadow", ["app.py", "subprocess.py"])
        self.assertEqual(code, 0, err)
        self.assertIn("#count\tshadowed\tapp.py\t4", lines)
        self.assertEqual([l for l in lines if l.startswith("subprocess.")], [])

    def test_unlisted_local_subprocess_is_shadowed(self):
        """the shadowing file out of scope: mypy finds it before typeshed and skips
        it, so `subprocess` is Any; that Any site is `shadowed`, not `any`"""
        code, lines, err = run(FIXTURES / "shadow", ["app.py"])
        self.assertEqual(code, 0, err)
        self.assertIn("#count\tshadowed\tapp.py\t4", lines)
        self.assertNotIn("#count\tany\tapp.py\t4", lines)

    def test_symlink_into_typeshed_is_shadowed(self):
        """F1: a corpus `subprocess.pyi` linked to another typeshed stub has a real
        path under the pinned stdlib but is not subprocess's stub: shadowed,
        never a silent `any` and never a made-up id (`subprocess.split`)"""
        import resolve
        for target in ("_typeshed/__init__.pyi", "shlex.pyi"):
            with self.subTest(target=target), tempfile.TemporaryDirectory() as tmp:
                corpus = pathlib.Path(tmp, "corpus")
                shutil.copytree(FIXTURES / "typeshed_link", corpus)
                (corpus / "subprocess.pyi").symlink_to(pathlib.Path(resolve.STDLIB, target))
                code, lines, err = run(corpus, ["app.py"])
                self.assertEqual(code, 0, err)
                for line in (3, 4):
                    self.assertEqual([l for l in lines if l.endswith(f"\tapp.py\t{line}")],
                                     [f"#count\tshadowed\tapp.py\t{line}"])

    def test_stdlib_import_that_resolved_nowhere_is_not_shadowed(self):
        """F5: `import winreg` skipped on linux and a missing `email.nosuch` load
        nothing from the corpus, so an Any site stays `any`"""
        code, lines, err = run(FIXTURES / "unloaded", ["app.py"])
        self.assertEqual(code, 0, err)
        self.assertIn("#count\tany\tapp.py\t8", lines)
        self.assertEqual([l for l in lines if "shadowed" in l], [])


@needs_mypy
class RemovedModule(unittest.TestCase):
    """T17 (C25): an Any site in a file importing a module gone before 3.14."""

    def test_telnetlib_is_removed_module(self):
        code, lines, err = run(FIXTURES / "removed", ["app.py"])
        self.assertEqual(code, 0, err)
        self.assertIn("#count\tremoved-module\tapp.py\t4", lines)
        self.assertNotIn("#count\tany\tapp.py\t4", lines)


@needs_mypy
class PerPlatform(unittest.TestCase):
    """T18 (C24, C32): one run per platform, merged with `LC_ALL=C sort -u`."""

    def test_win32_only_site_appears_once(self):
        runs = {}
        for p in ("linux", "win32", "darwin"):
            code, lines, err = run(FIXTURES / "platform", ["app.py"], platform=p)
            self.assertEqual(code, 0, err)
            runs[p] = lines
        merged = subprocess.run(["sort", "-u"], input="".join(l + "\n" for p in runs for l in runs[p]),
                                capture_output=True, text=True, env={**os.environ, "LC_ALL": "C"}).stdout
        site = "winreg.OpenKey\tcall\tapp.py\t6"
        self.assertEqual([l for l in merged.splitlines() if l.startswith("winreg.OpenKey")], [site])
        self.assertEqual([p for p in runs if site in runs[p]], ["win32"])


@needs_mypy
class SymlinkedImport(unittest.TestCase):
    """T21, the oracle case (C39, TM7): an imported module that is a symlink out of
    the corpus adds no site and no path."""

    def test_symlinked_evil_py_adds_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            outside = pathlib.Path(tmp, "outside")
            outside.mkdir()
            # read, it would type evil.run and leave no Any count at app.py:5
            (outside / "evil.py").write_text("import os\n\nOUTSIDE_MARKER = 1\n\n\n"
                                             "def run() -> None:\n    os.system('id')\n")
            corpus = pathlib.Path(tmp, "corpus")
            shutil.copytree(FIXTURES / "symlink", corpus)
            (corpus / "evil.py").symlink_to(outside / "evil.py")
            code, lines, err = run(corpus, ["app.py"])
        self.assertEqual(code, 0, err)
        text = "\n".join(lines) + err
        self.assertNotIn("evil.py", text)
        self.assertNotIn("outside", text)
        self.assertNotIn("OUTSIDE_MARKER", text)
        self.assertEqual([l for l in lines if l.startswith("os.system")], [])
        self.assertEqual({l.split("\t")[2] for l in lines}, {"app.py"})
        self.assertIn("#count\tany\tapp.py\t5", lines)               # evil.run(): skipped, so Any
        self.assertIn("os.getcwd\tcall\tapp.py\t6", lines)



CONFIGS = ("mypy.ini", "pyproject.toml", "setup.cfg")


@needs_mypy
class Canary(unittest.TestCase):
    """T12 (C13): mypy never reads a corpus's config, plugins, interpreter,
    cache or MYPYPATH. Each run is on a temp copy of tests/python/oracle/canary/,
    from inside it, and is compared with a run on a copy without the configs."""

    def copy(self, tmp, name, configs=True):
        d = pathlib.Path(tmp, name)
        shutil.copytree(FIXTURES / "canary", d)
        if not configs:
            for c in CONFIGS:
                (d / c).unlink()
        return d

    def check(self, edit=None, env=lambda tmp: {}):
        with tempfile.TemporaryDirectory() as tmp:
            bare = self.copy(tmp, "bare", configs=False)
            code0, want, err0 = run(bare, ["app.py"], cwd=bare)
            self.assertEqual(code0, 0, err0)
            d = self.copy(tmp, "corpus")
            if edit:
                edit(d, pathlib.Path(tmp))
            code, got, err = run(d, ["app.py"], cwd=d, env={**os.environ, **env(pathlib.Path(tmp))})
            markers = [str(m) for m in pathlib.Path(tmp).rglob("canary.marker")]
        self.assertEqual(code, 0, err)
        self.assertEqual(markers, [])
        self.assertEqual(got, want)
        self.assertIn("json.loads\tcall\tapp.py\t4", got)

    def test_plugins_in_every_config_are_not_loaded(self):
        self.check()

    def test_python_executable_in_config_is_not_run(self):
        def edit(d, _):
            (d / "mypy.ini").write_text("[mypy]\npython_executable = ./canary.sh\n")
            (d / "setup.cfg").write_text("[mypy]\npython_executable = ./canary.sh\n")
            (d / "pyproject.toml").write_text('[tool.mypy]\npython_executable = "./canary.sh"\n')
        self.check(edit)

    def test_seeded_mypy_cache_is_not_read(self):
        def edit(d, _):
            cache = d / ".mypy_cache" / "3.14"
            cache.mkdir(parents=True)
            (d / ".mypy_cache" / "CACHEDIR.TAG").write_text("Signature: 8a477f597d28d172789f06886806bc55\n")
            for mod in ("app", "json"):
                (cache / f"{mod}.meta.json").write_text('{"id": "%s", "path": "canary", "mtime": 0}' % mod)
                (cache / f"{mod}.data.json").write_text('{".class": "MypyFile", "_fullname": "%s", "names": {}}' % mod)
        self.check(edit)

    def test_build_keeps_its_own_cache(self):
        """F2, structural: the seeded-cache run above cannot go red on its own
        (mypy 2.3.1 rejects the seeded meta and keeps its cache in SQLite), so the
        build's options are checked: incremental off, cache_dir in the build's
        own temp dir, never the corpus's .mypy_cache"""
        import resolve
        from mypy.modulefinder import BuildSource
        with tempfile.TemporaryDirectory() as tmp:
            d = self.copy(tmp, "corpus")
            (d / ".mypy_cache").mkdir()
            res = resolve.build([BuildSource(str(d / "app.py"), "app", base_dir=str(d))], "linux", (3, 14))
            o = res.manager.options
            cache = pathlib.Path(os.path.realpath(o.cache_dir))
            self.assertIs(o.incremental, False)
            self.assertEqual(cache.parent.parent, pathlib.Path(os.path.realpath(tempfile.gettempdir())))
            self.assertTrue(cache.parent.name.startswith("oracle-mypy-"), cache)
            self.assertNotIn(pathlib.Path(os.path.realpath(d)), cache.parents)
            self.assertEqual(list((d / ".mypy_cache").iterdir()), [])

    def test_mypypath_is_ignored(self):
        """MYPYPATH naming a dir with a json.pyi: honoured, json.loads would be
        read from outside the stdlib (shadowed) and the TSV would differ"""
        def edit(d, tmp):
            canary = tmp / "canary-path"
            canary.mkdir()
            (canary / "json.pyi").write_text("def loads(s: str) -> int: ...\n")
            shutil.copy(d / "canary_plugin.py", canary / "canary_plugin.py")
        self.check(edit, env=lambda tmp: {"MYPYPATH": str(tmp / "canary-path")})


@needs_mypy
class ReceiverForms(unittest.TestCase):
    """C47: --receiver-forms writes `<id> <form> <file> <line> <guarded|unguarded>`
    for every member site, to its file and never to stdout (feasibility only)."""

    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as tmp:
            out = pathlib.Path(tmp, "forms.tsv")
            files = ["app.py", "guards.py", "helper.py", "unguarded.py"]
            cls.code, cls.lines, cls.err = run(FIXTURES / "forms", files, forms=out)
            cls.plain = run(FIXTURES / "forms", files)[1]
            cls.text = out.read_text() if out.exists() else ""
        cls.rows = [l.split("\t") for l in cls.text.splitlines()]

    def form(self, sid, file, line):
        """-> the (form, guard) pairs written for one site"""
        return [tuple(r[1::3]) for r in self.rows if r[0] == sid and r[2] == file and r[3] == str(line)]

    def assertForm(self, sid, line, form, file="app.py"):
        self.assertEqual(self.code, 0, self.err)
        self.assertEqual([f for f, _ in self.form(sid, file, line)], [form], self.text)

    def test_module(self):
        self.assertForm("os._Environ.get", 16, "module")         # os.environ.get("A")
        self.assertForm("pathlib.Path.home", 17, "module")       # pathlib.Path.home()

    def test_stdout_is_unchanged_by_the_flag(self):
        self.assertEqual(self.code, 0, self.err)
        self.assertEqual(self.lines, self.plain)
        self.assertTrue(self.rows)

    def test_construct(self):
        self.assertForm("sqlite3.Connection.execute", 18, "construct")   # sqlite3.connect("db").execute(q)

    def test_return(self):
        self.assertForm("sqlite3.Connection.execute", 24, "return")      # get_conn().execute(q)

    def test_local_ctor(self):
        self.assertForm("sqlite3.Connection.execute", 20, "local-ctor")  # x = sqlite3.connect("db"); x.execute(q)
        self.assertForm("io.TextIOBase.read", 30, "local-ctor")          # with open("f") as f: f.read()

    def test_local_annotated(self):
        self.assertForm("sqlite3.Connection.execute", 22, "local-annotated")  # y: sqlite3.Connection = ...

    def test_parameter_annotated(self):
        self.assertForm("sqlite3.Connection.execute", 23, "parameter-annotated")  # def main(c: ...): c.execute(q)

    def test_parameter(self):
        """an unannotated parameter is Any, unless its type comes from context: a lambda's"""
        self.assertForm("sqlite3.Connection.execute", 27, "parameter")   # map(lambda k: k.execute(q), [c])

    def test_local_other(self):
        self.assertForm("sqlite3.Connection.execute", 26, "local-other")  # z = get_conn(); z.execute(q)

    def test_self(self):
        """the receiver's static type is a corpus class inheriting the stdlib member"""
        self.assertForm("socketserver.StreamRequestHandler.rfile", 12, "self")  # self.rfile in a handler

    def test_attribute(self):
        self.assertForm("io.BufferedIOBase.read", 12, "attribute")       # self.rfile.read(1)

    def test_any(self):
        """an Any receiver has no id: `-`, and it is never guarded"""
        self.assertEqual(self.form("-", "app.py", 28), [("any", "unguarded")])   # requests.get(q)

    def test_guarded_and_unguarded(self):
        """guarded: the file imports the owner's module or a public subclass's
        module, by prefix, anywhere in the file (C33)"""
        self.assertEqual(self.code, 0, self.err)
        conn = "sqlite3.Connection.execute"
        self.assertEqual(self.form(conn, "app.py", 24), [("return", "guarded")])            # imports sqlite3
        self.assertEqual(self.form(conn, "unguarded.py", 3), [("return", "unguarded")])     # only helper
        rfile = "socketserver.StreamRequestHandler.rfile"                # http.server's handler subclasses it
        self.assertEqual(self.form(rfile, "app.py", 12), [("self", "guarded")])
        for sid, line in (("sqlite3.Connection.execute", 8),    # import sqlite3, inside a function
                          ("logging.Logger.info", 11),          # import logging.handlers
                          ("zipfile.ZipFile.namelist", 12),     # from zipfile import ZipFile
                          ("shlex.shlex.get_token", 13)):       # import shlex as sh
            self.assertEqual(self.form(sid, "guards.py", line), [("construct", "guarded")], sid)
        self.assertEqual(self.form("io.TextIOBase.read", "app.py", 30), [("local-ctor", "unguarded")])




@needs_mypy
class FString(unittest.TestCase):
    """T34 (C61): mypy 2.3.1 lowers an f-string to `"".join([...])` and each
    replacement field to `"{!r:{}}".format(value, spec)`. Those two synthesised
    members are no use of `str.join`/`str.format` and emit nothing; everything
    written inside the f-string, and a real `.join` beside it, is emitted."""

    @classmethod
    def setUpClass(cls):
        cls.code, cls.lines, cls.err = run(FIXTURES / "fstring", ["app.py"])

    def str_rows(self, *lines):
        return sorted(l for l in self.lines for n in lines
                      if l.startswith(("builtins.str.join\t", "builtins.str.format\t")) and l.endswith(f"\tapp.py\t{n}"))

    def test_fstring_with_conversion_has_no_join_or_format_row(self):
        self.assertEqual(self.code, 0, self.err)
        self.assertEqual(self.str_rows(7), [])                 # f"{a} {b!r}"

    def test_nested_format_spec_has_no_join_or_format_row(self):
        self.assertEqual(self.code, 0, self.err)
        self.assertEqual(self.str_rows(11), [])                # f"{x:>{w}}": the spec is an f-string too

    def test_multiline_fstring_has_no_join_or_format_row(self):
        self.assertEqual(self.code, 0, self.err)
        self.assertEqual(self.str_rows(15, 16, 17), [])        # f"""...""": a field on each line

    def test_member_inside_replacement_field_is_emitted(self):
        self.assertEqual(self.code, 0, self.err)
        self.assertIn("http.server.BaseHTTPRequestHandler.path\tref\tapp.py\t22", self.lines)   # f"a{self.path}b"

    def test_call_and_reference_inside_replacement_fields_are_emitted(self):
        self.assertEqual(self.code, 0, self.err)
        self.assertIn("os.getcwd\tcall\tapp.py\t26", self.lines)                # f"{os.getcwd()} {sys.argv}"
        self.assertIn("sys.argv\tref\tapp.py\t26", self.lines)

    def test_real_join_inside_replacement_field_is_emitted(self):
        self.assertEqual(self.code, 0, self.err)
        self.assertEqual(self.str_rows(30), ["builtins.str.join\tcall\tapp.py\t30"])   # f"a{sep.join(xs)}b"

    def test_real_join_beside_fstring_is_the_one_row(self):
        self.assertEqual(self.code, 0, self.err)
        self.assertEqual(self.str_rows(34), ["builtins.str.join\tcall\tapp.py\t34"])   # f"x{a}y", ", ".join(xs)


# One file with one call to a project function, and one stdlib call so the TSV has a site;
# UTF-8 before the call, so a span counted in characters would land wrong.
BINDINGS_APP = ('import os\n\n'
                '# héllo: UTF-8 before the call\n'
                'def greet(name):\n    return "héllo " + name\n\n'
                'print(greet(os.getcwd()))\n')


@needs_mypy
class Bindings(unittest.TestCase):
    """BIND-2 (release C38): standard output is byte-identical with and without
    --bindings, the sidecar passes C38, and a run creates the sidecar and nothing else"""

    def test_BIND_2_stdout_unchanged_and_the_sidecar_binds_the_project_call(self):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            root, out, inputs = d / "root", d / "out", d / "in"
            for x in (root, out, inputs):
                x.mkdir()
            (root / "app.py").write_bytes(BINDINGS_APP.encode("utf-8"))
            (inputs / "files").write_text("app.py\n")
            argv = [sys.executable, str(ORACLE), "--root", str(root), "--files", str(inputs / "files"),
                    "--platform", "linux"]
            before = (tree(root), tree(out))
            plain = subprocess.run(argv, capture_output=True, cwd=d)
            self.assertEqual(plain.returncode, 0, plain.stderr)
            self.assertIn(b"#file\t-\tapp.py\t1\n", plain.stdout)
            self.assertIn(b"os.getcwd\tcall\tapp.py\t7\n", plain.stdout)
            self.assertEqual((tree(root), tree(out)), before)
            sidecar = out / "bindings.json"
            with_flag = subprocess.run(argv + ["--bindings", str(sidecar)], capture_output=True, cwd=d)
            self.assertEqual(with_flag.returncode, 0, with_flag.stderr)
            self.assertEqual(with_flag.stdout, plain.stdout)
            self.assertEqual((tree(root), tree(out)), (before[0], ["bindings.json"]))
            self.assertEqual(sidecar_problems(sidecar, "python", root), [])
            doc = json.loads(sidecar.read_text(encoding="utf-8"))
        text = BINDINGS_APP.encode("utf-8")

        def source(span):
            self.assertEqual(span["file"], "app.py")
            return text[span["start"]:span["end"]].decode("utf-8")

        bound = [f for f in doc["frames"] if f["dispatch"] == "static-declaration"]
        self.assertEqual(len(bound), 1, doc["frames"])
        self.assertEqual(bound[0]["target"]["name"], "app.greet")
        self.assertEqual(source(bound[0]["call"]), "greet(os.getcwd())")
        self.assertEqual(source(bound[0]["arguments"][0]["source"]), "os.getcwd()")
        self.assertEqual(source(bound[0]["target"]["parameters"][0]["source"]), "name")

    # Files mypy reads that strict UTF-8 text does not (slice-2 review item 6): each name,
    # the file's bytes, its encoding, and the call the sidecar must bind
    ENCODED = {
        "pep263-latin-1": (b"# -*- coding: latin-1 -*-\nimport os\n\n\ndef greet(name):\n    return name\n\n\n"
                           b"print(greet('caf\xe9' + os.getcwd()))\n", "latin-1", "greet('caf\xe9' + os.getcwd())"),
        "utf-8-bom": (b"\xef\xbb\xbfimport os\n\n\ndef greet(name):\n    return name\n\n\n"
                      b"print(greet('w\xc3\xb6rld' + os.getcwd()))\n", "utf-8", "greet('w\u00f6rld' + os.getcwd())"),
        "bare-cr": (b"import os\r\r\rdef greet(name):\r    return name\r\r\rprint(greet('w\xc3\xb6rld' + os.getcwd()))\r",
                    "utf-8", "greet('w\u00f6rld' + os.getcwd())"),
    }

    def test_a_latin_1_a_bom_and_a_bare_cr_file_keep_the_tsv_and_bind_on_their_own_bytes(self):
        for name, (data, encoding, call) in self.ENCODED.items():
            with self.subTest(name), tempfile.TemporaryDirectory() as d:
                d = pathlib.Path(d)
                root, out, inputs = d / "root", d / "out", d / "in"
                for x in (root, out, inputs):
                    x.mkdir()
                (root / "app.py").write_bytes(data)
                (inputs / "files").write_text("app.py\n")
                argv = [sys.executable, str(ORACLE), "--root", str(root), "--files", str(inputs / "files"),
                        "--platform", "linux"]
                plain = subprocess.run(argv, capture_output=True, cwd=d)
                self.assertEqual(plain.returncode, 0, plain.stderr)
                self.assertIn(b"#file\t-\tapp.py\t1\n", plain.stdout)
                self.assertIn(b"os.getcwd\tcall\tapp.py\t", plain.stdout)
                sidecar = out / "bindings.json"
                with_flag = subprocess.run(argv + ["--bindings", str(sidecar)], capture_output=True, cwd=d)
                self.assertEqual(with_flag.returncode, 0, with_flag.stderr)
                self.assertEqual(with_flag.stdout, plain.stdout)
                self.assertEqual(sidecar_problems(sidecar, "python", root), [])
                doc = json.loads(sidecar.read_text(encoding="utf-8"))
                self.assertEqual(doc["diagnostics"], [])
                bound = [f for f in doc["frames"] if f["dispatch"] == "static-declaration"]
                self.assertEqual(len(bound), 1, doc["frames"])
                self.assertEqual(data[bound[0]["call"]["start"]:bound[0]["call"]["end"]].decode(encoding), call)
                parameter = bound[0]["target"]["parameters"][0]["source"]
                self.assertEqual(data[parameter["start"]:parameter["end"]], b"name")

    def test_a_run_refused_because_no_file_was_type_checked_writes_no_sidecar(self):
        """the exit-2 refusal comes before the sidecar: a refused run leaves no
        schema-valid `frames: []` file (slice-2 review item 3)"""
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            root, out, inputs = d / "root", d / "out", d / "in"
            for x in (root, out, inputs):
                x.mkdir()
            (root / "broken.py").write_text("def (:\n")      # a blocking error: unchecked
            (inputs / "files").write_text("broken.py\n")
            r = subprocess.run([sys.executable, str(ORACLE), "--root", str(root), "--files", str(inputs / "files"),
                                "--platform", "linux", "--bindings", str(out / "bindings.json")],
                               capture_output=True, cwd=d)
            self.assertEqual(r.returncode, 2, r.stderr)
            self.assertIn(b"no file was type-checked", r.stderr)
            self.assertEqual(r.stdout, b"")
            self.assertEqual(tree(out), [])


if __name__ == "__main__":
    unittest.main()
