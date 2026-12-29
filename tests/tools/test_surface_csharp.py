"""
build/surface_csharp.py and tools/oracle/csharp/launch.py's `check`, `build` and `surface`
(csharp-map 03 Test plan S8-S13, S74 and S26a, S27a, S28a, S31a, S75, S86, S96a; C19, C26,
C38, C41, C53, C60, C63, C64, C68, C76, C79, C85, C99).

The surface tests build the surface once from .csharp-packs/ with .csharp-tool/ (both made by
`make csharp-packs` and `make csharp-tool`). The launcher's refusals run in-process with every
process start but git's recorded and refused (subprocess and os's exec, spawn and system
families), so a refusal is shown to come before any `dotnet` process; S26a runs launch.py as its
own process, with --dotnet a script that writes a canary when started.
S75 and S96a build a fixture copy of CsMap/ inside the profile. CSHARP_REQUIRED=1
(make csharp-test) makes a missing SDK, tool or packs tree an error instead of a skip.
"""
import contextlib, functools, hashlib, io, os, pathlib, re, shutil, stat, subprocess, sys, tempfile, unittest, unittest.mock

ROOT = pathlib.Path(__file__).resolve().parents[2]
CS = ROOT / "tools" / "oracle" / "csharp"
sys.path.insert(0, str(CS))
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "build"))
import csdeps  # noqa: E402
import launch  # noqa: E402
from common import load_surface, split_api, surface_header  # noqa: E402

PY = str(ROOT / ".venv/bin/python") if (ROOT / ".venv/bin/python").exists() else sys.executable
PACKS = ROOT / ".csharp-packs"
PACKS_LOCK = CS / "packs.lock"
TOOL = ROOT / ".csharp-tool"
SCRATCH = ROOT / "scan-results" / "csharp-map" / "test-surface-csharp"
REQUIRED = bool(os.environ.get("CSHARP_REQUIRED"))
def dotnet_bin():
    """the Makefile's literal DOTNET_BIN (C74), or None"""
    m = re.search(r"^DOTNET_BIN := (\S+)$", (ROOT / "Makefile").read_text(), re.M)
    return m.group(1) if m else None


DOTNET = dotnet_bin()
SDK = lambda: DOTNET is not None and os.access(DOTNET, os.X_OK)                # noqa: E731
TOOL_ = lambda: (TOOL / "stamp").exists()                                         # noqa: E731
PACKS_ = lambda: PACKS.is_dir() and PACKS_LOCK.exists()                           # noqa: E731


def needs(**what):
    """a test that needs `what` ({name: predicate}), checked when it runs: a skip, or under
    CSHARP_REQUIRED=1 (make csharp-test) a failure"""
    def deco(fn):
        @functools.wraps(fn)
        def run(self, *a, **k):
            require(self, **what)
            return fn(self, *a, **k)
        return run
    return deco


def require(test, **what):
    missing = [n for n, ok in what.items() if not ok()]
    if missing:
        msg = "needs " + ", ".join(missing)
        if REQUIRED:
            test.fail(f"CSHARP_REQUIRED=1 and the test {msg}")
        test.skipTest(msg)
API = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*(`[1-9][0-9]*)?)+$")


def surface_cmd(out, packs=PACKS, lock=PACKS_LOCK, keep=None):
    cmd = [PY, "-I", str(ROOT / "build" / "surface_csharp.py"), "--packs", str(packs), "--lock", str(lock),
           "--oracle", str(CS), "--out", str(out), "--dotnet", DOTNET, "--tool", str(TOOL)]
    return cmd + (["--keep", str(keep)] if keep else [])


def clone_packs(dest):
    """an APFS clone of .csharp-packs/ at dest, writable"""
    subprocess.run(["cp", "-cR", str(PACKS), str(dest)], check=True)
    for d, dirs, files in os.walk(dest):
        os.chmod(d, 0o755)
        for f in files:
            os.chmod(os.path.join(d, f), 0o644)


def rmtree(path):
    for d, dirs, files in os.walk(path):
        os.chmod(d, 0o755)
    shutil.rmtree(path, ignore_errors=True)


class Surface(unittest.TestCase):
    """S8-S13, S74: one build from the verified packs"""

    @classmethod
    def setUpClass(cls):
        missing = [n for n, ok in (("sdk", SDK), ("tool", TOOL_), ("packs", PACKS_)) if not ok()]
        if missing:
            if REQUIRED:
                raise RuntimeError(f"CSHARP_REQUIRED=1 and the surface tests need {', '.join(missing)}")
            raise unittest.SkipTest(f"needs {', '.join(missing)}")
        SCRATCH.mkdir(parents=True, exist_ok=True)
        cls._td = tempfile.TemporaryDirectory(dir=SCRATCH)
        cls.out = pathlib.Path(cls._td.name) / "surface.txt"
        cls.run_ = subprocess.run(surface_cmd(cls.out), capture_output=True, text=True, timeout=3600)
        cls.text = cls.out.read_text(encoding="utf-8") if cls.out.exists() else ""
        cls.rows = {}
        for line in cls.text.splitlines():
            if line and not line.startswith("#"):
                f = line.split("\t")
                cls.rows[f[0]] = f

    @classmethod
    def tearDownClass(cls):
        cls._td.cleanup()

    def detail(self, sid):
        return set(self.rows[sid][4].split(";"))

    def test_CS_S8_protected_members_are_items_and_no_non_item_is(self):
        self.assertEqual(self.run_.returncode, 0, self.run_.stderr[-3000:])
        self.assertEqual(self.rows["System.IO.Stream.Dispose"][1], "method")
        self.assertIn("protected", self.detail("System.IO.Stream.Dispose"))
        for sid, f in self.rows.items():
            member = sid.rsplit(".", 1)[-1]
            self.assertNotRegex(sid, r"[<>+]", sid)
            if f[1] in ("method", "property", "field", "event"):
                owner = sid.rsplit(".", 1)[0]
                self.assertIn(owner, self.rows, sid)
                self.assertNotEqual(member, "Finalize", sid)
                for pre, kind in (("get_", "property"), ("set_", "property"), ("add_", "event"), ("remove_", "event")):
                    if member.startswith(pre):
                        self.assertNotEqual(self.rows.get(f"{owner}.{member[len(pre):]}", [None, None])[1], kind, sid)
        # no explicit implementation (its name is dotted inside the member) and no private protected
        self.assertNotIn("System.Collections.Generic.List`1.System.Collections.IList.Add", self.rows)
        self.assertNotIn("System.Object.Finalize", self.rows)
        self.assertIn("System.MarshalByRefObject.MemberwiseClone", self.rows)      # protected, an overload of Object's

    def test_CS_S8_a_first_release_pack_with_no_protected_member_stops_the_build(self):
        with tempfile.TemporaryDirectory(dir=SCRATCH) as d:
            d = pathlib.Path(d)
            packs = d / "packs"
            clone_packs(packs)
            try:
                # the 11.0 AspNetCore pack cut to one assembly with no protected member, whose
                # references all resolve in the NETCore pack
                pack = packs / csdeps.ASPNET.lower() / "11.0.0"
                ref = pack / "pack" / "ref" / "net11.0"
                for p in ref.iterdir():
                    if p.name != "Microsoft.Net.Http.Headers.dll":
                        p.unlink()
                fl = pack / "pack" / "data" / "FrameworkList.xml"
                fl.write_text("".join(line + "\n" for line in fl.read_text().splitlines()
                                      if "<File " not in line or 'Type="Managed"' not in line
                                      or "/Microsoft.Net.Http.Headers.dll\"" in line))
                files = {}
                for p in sorted((pack / "pack").rglob("*")):
                    if p.is_file():
                        files[str(p.relative_to(pack / "pack"))] = hashlib.sha256(p.read_bytes()).hexdigest()
                text = csdeps.manifest_text(files)
                (pack / "manifest").write_text(text)
                lock = d / "packs.lock"
                lock.write_text("".join(
                    (f"{i} {v} {s} {hashlib.sha256(text.encode()).hexdigest()}\n" if (i, v) == (csdeps.ASPNET, "11.0.0")
                     else f"{i} {v} {s} {m}\n") for i, v, s, m in csdeps.parse_packs_lock(PACKS_LOCK)))
                out = d / "surface.txt"
                out.write_text("the committed surface\n")
                r = subprocess.run(surface_cmd(out, packs, lock), capture_output=True, text=True, timeout=3600)
            finally:
                rmtree(packs)
            self.assertEqual(r.returncode, 1, r.stderr[-3000:])
            self.assertIn(f"surface_csharp.py: net11.0: the {csdeps.ASPNET} 11.0.0 pack carries no protected member "
                          "(research-1.md (a), C60)", r.stderr)
            self.assertEqual(out.read_text(), "the committed surface\n")
            self.assertEqual(sorted(p.name for p in d.iterdir()), ["packs.lock", "surface.txt"])

    def test_CS_S9_ids_and_kinds_follow_c26(self):
        self.assertEqual(self.run_.returncode, 0, self.run_.stderr[-3000:])
        want = {"System.Collections.Generic.List`1": "class", "System.Collections.Generic.List`1.Add": "method",
                "System.Collections.Generic.List`1.Item": "property",
                "System.Collections.Generic.Dictionary`2.KeyCollection": "class",
                "System.Decimal.op_Addition": "method", "System.Linq.Enumerable.Where": "method",
                "Microsoft.AspNetCore.Authorization.AuthorizeAttribute": "attribute", "System.IO.File": "class",
                "System.Guid": "struct", "System.IDisposable": "interface", "System.Action`1": "delegate",
                "System.DayOfWeek": "enum", "System.AppDomain.UnhandledException": "event"}
        self.assertEqual({k: self.rows[k][1] for k in want if k in self.rows}, want)
        self.assertEqual(self.detail("System.Linq.Enumerable.Where") & {"static", "extension"}, {"static"})
        self.assertIn("extension=System.Collections.Generic.IEnumerable`1", self.detail("System.Linq.Enumerable.Where"))
        self.assertIn("returns=System.String", self.detail("System.IO.File.ReadAllText"))
        # construction is the type's id: no `.ctor` or `.cctor` row
        self.assertFalse([s for s in self.rows if s.endswith((".ctor", ".cctor", "..ctor"))])
        self.assertEqual(set(f[1] for f in self.rows.values()),
                         {"class", "struct", "interface", "enum", "delegate", "attribute", "method", "property", "field",
                          "event", "construct"})

    def test_CS_S10_fixed_values_are_not_items(self):
        self.assertEqual(self.run_.returncode, 0, self.run_.stderr[-3000:])
        for sid in ("System.Decimal.Zero", "System.Decimal.One", "System.Decimal.MinusOne", "System.Decimal.MaxValue",
                    "System.Decimal.MinValue", "System.Int32.MaxValue", "System.Math.PI", "System.DayOfWeek.Monday"):
            self.assertNotIn(sid, self.rows)
        for sid in ("System.Guid.Empty", "System.TimeSpan.Zero", "System.String.Empty"):
            self.assertEqual(self.rows[sid][1], "field", sid)
        enums = {s for s, f in self.rows.items() if f[1] == "enum"}
        self.assertFalse([s for s, f in self.rows.items() if f[1] == "field" and s.rsplit(".", 1)[0] in enums])

    def test_CS_S11_release_ranges(self):
        self.assertEqual(self.run_.returncode, 0, self.run_.stderr[-3000:])
        old = self.rows["Microsoft.AspNetCore.Builder.ConnectionsAppBuilderExtensions.UseConnections"]
        self.assertEqual((old[2], self.detail(old[0]) & {"removed=net5.0"}), ("netcoreapp3.1", {"removed=net5.0"}))
        new = self.rows["Microsoft.AspNetCore.Antiforgery.AntiforgeryOptions.SuppressReadingTokenFromFormBody"]
        self.assertEqual((new[2], self.detail(new[0]) & {"added=net9.0"}), ("net9.0", {"added=net9.0"}))
        self.assertEqual(self.rows["System.IO.File.ReadAllText"][2:4], ["netcoreapp3.1", "-"])
        for sid, f in self.rows.items():
            marks = [d for d in f[4].split(";") if d.startswith(("added=", "removed="))]
            self.assertEqual([m for m in marks if m.startswith("added=")], [] if f[2] == "netcoreapp3.1" else [f"added={f[2]}"], sid)

    def test_CS_S12_headers(self):
        self.assertEqual(self.run_.returncode, 0, self.run_.stderr[-3000:])
        lines = self.text.splitlines()
        head = lines[:lines.index(next(l for l in lines if not l.startswith("#")))]
        packs = [l for l in head if l.startswith("# dotnet-pack: ")]
        self.assertEqual(len(packs), 16)
        self.assertEqual(sorted(packs), packs)
        want = sorted(f"# dotnet-pack: {i} {v} {s}" for i, v, s, _ in csdeps.parse_packs_lock(PACKS_LOCK))
        self.assertEqual(packs, want)
        ref = hashlib.sha256("\n".join(packs).encode()).hexdigest()
        self.assertEqual([l for l in head if l.startswith("# dotnet-ref: ")], [f"# dotnet-ref: {ref} 11.0.101"])
        self.assertEqual(head.count("# split: module"), 1)
        self.assertTrue(head[0].startswith("# C# API surface") and "GENERATED by build/surface_csharp.py" in head[0])
        pk = [l for l in head if l.startswith("# package ")]
        self.assertEqual(head.index(pk[0]), head.index("# split: module") + 1)
        self.assertIn("# package System.IO System.Runtime", pk)
        self.assertIn("# package csharp -", pk)
        self.assertEqual(surface_header(self.out), ("module", frozenset(l.split(" ")[2] for l in pk)))
        self.assertEqual(len(load_surface(str(self.out))), len(self.rows))
        modules = {l.split(" ")[2] for l in pk}
        self.assertEqual(split_api("System.IO.File.ReadAllText", modules), ("System.IO", "File.ReadAllText"))

    def test_CS_S13_keep_naming_no_regular_file_exits_1_naming_it(self):
        with tempfile.TemporaryDirectory(dir=SCRATCH) as d:
            d = pathlib.Path(d)
            (d / "a-directory").mkdir()
            os.symlink(self.out, d / "a-link")
            for name in ("missing.txt", "a-directory", "a-link"):
                with self.subTest(name):
                    out = d / "out.txt"
                    out.write_text("the committed surface\n")
                    r = subprocess.run(surface_cmd(out, keep=d / name), capture_output=True, text=True, timeout=3600)
                    self.assertEqual(r.returncode, 1, r.stderr[-3000:])
                    self.assertIn(f"surface_csharp.py: --keep: {d / name} is not a regular file\n", r.stderr)
                    self.assertEqual(out.read_text(), "the committed surface\n")

    def test_CS_S13_keep_refuses_a_lost_id_and_leaves_the_surface(self):
        self.assertEqual(self.run_.returncode, 0, self.run_.stderr[-3000:])
        with tempfile.TemporaryDirectory(dir=SCRATCH) as d:
            d = pathlib.Path(d)
            kept = d / "kept.txt"
            kept.write_text(self.text + "System.IO.File.ReadAllTextGone\tmethod\tnetcoreapp3.1\t-\t-\n")
            out = d / "out.txt"
            shutil.copyfile(kept, out)
            r = subprocess.run(surface_cmd(out, keep=kept), capture_output=True, text=True, timeout=3600)
            self.assertEqual(r.returncode, 1, r.stderr[-3000:])
            self.assertIn("--keep: 1 id(s) of the kept surface are not in the new one: System.IO.File.ReadAllTextGone",
                          r.stderr)
            self.assertEqual(out.read_bytes(), kept.read_bytes())
            self.assertEqual(sorted(p.name for p in d.iterdir()), ["kept.txt", "out.txt"])

    def test_CS_S74_construct_ids_match_the_api_grammar_and_an_exclusion_covers_one(self):
        self.assertEqual(self.run_.returncode, 0, self.run_.stderr[-3000:])
        import common
        constructs = {s: f for s, f in self.rows.items() if f[1] == "construct"}
        self.assertEqual(sorted(constructs), sorted(["csharp.__arglist", "csharp.__makeref", "csharp.__refvalue",
                                              "csharp.__reftype", "csharp.dynamic", "csharp.fixed",
                                              "csharp.function_pointer", "csharp.pointer", "csharp.stackalloc",
                                              "csharp.unsafe"]))
        for sid in constructs:
            self.assertRegex(sid, API)
            self.assertNotRegex(sid, r"[*?\[\]{}]")
        self.assertEqual(constructs["csharp.function_pointer"][2:], ["net5.0", "-", "added=net5.0"])
        surface = load_surface(str(self.out))
        ex = {"match": "csharp.function_pointer", "reason": "one construct id", "as_of": "net11.0"}
        modules = surface_header(self.out)[1]
        hit = [s for s in surface.values() if common.excluded_by(s, [ex], modules) is ex]
        self.assertEqual([s.id for s in hit], ["csharp.function_pointer"])


class Checks(unittest.TestCase):
    """check_release on rows made here, with no build"""

    def test_CS_S8_ref_assemblies_reads_a_dll_in_any_letter_case(self):
        import surface_csharp
        with tempfile.TemporaryDirectory() as d:
            for n in ("System.Runtime.dll", "System.IO.DLL", "System.Net.Dll", "System.Runtime.xml", "notes.txt"):
                pathlib.Path(d, n).write_text("x")
            self.assertEqual(surface_csharp.ref_assemblies(d), {"System.Runtime", "System.IO", "System.Net"})

    def test_CS_S9_an_id_outside_the_api_grammar_stops_the_build(self):
        import surface_csharp
        ok = {"System.Foo": ("class", ["System"], ["System.Runtime"], "-"),
              "System.Foo.Bar": ("method", ["System"], ["System.Runtime"], "static")}
        surface_csharp.check_release("net6.0", ok, {})
        for bad in ("System.Foo bar", "System.List`0", "System.\u00c9t\u00e9", "System.Foo-Bar", "System.Foo\n",
                    "System.Foo.1Bar", "System"):
            with self.subTest(bad):
                rows = dict(ok)
                rows[bad] = ("class", ["System"], ["System.Runtime"], "-")
                with self.assertRaises(surface_csharp.Refused) as cm:
                    surface_csharp.check_release("net6.0", rows, {})
                self.assertEqual(str(cm.exception), f"net6.0: {bad!r}: an id outside map.schema.json's csharp api "
                                                    "pattern")


# ── the launcher's refusals (exit 2 and 4), each before any dotnet process ────────────────────

# every way this process could start another: subprocess's two entry points and os's exec, spawn,
# posix_spawn, system and popen (the argv's index in the call's positional arguments)
OS_STARTS = {n: (1 if n.startswith("spawn") else 0) for n in (
    "execv", "execve", "execl", "execle", "execlp", "execlpe", "execvp", "execvpe", "spawnv", "spawnve", "spawnl",
    "spawnle", "spawnlp", "spawnlpe", "spawnvp", "spawnvpe", "posix_spawn", "posix_spawnp", "system", "popen")
    if hasattr(os, n)}


class Started(BaseException):
    """a process start the test allows not (a BaseException, so no handler in launch.py takes it)"""


class Starts:
    """records every process start but git's, which it lets through; a start `allow(argv)` accepts
    runs after it is recorded, any other is stopped. `on_start(argv)` sees each recorded start first."""

    def __init__(self, allow=None, on_start=None):
        self.argvs = []
        self.allow = allow or (lambda argv: False)
        self.on_start = on_start or (lambda argv: None)
        self.inside = 0                                         # an allowed start's own nested calls

    def gate(self, real, at):
        def start(*a, **k):
            if self.inside:
                return real(*a, **k)
            first = a[at] if len(a) > at else k.get("args")
            argv = [first] if isinstance(first, (str, bytes, os.PathLike)) else list(first or [])
            if at == 1 and len(a) > 2:                         # spawn*: (mode, path, args...)
                argv = [a[1]]
            argv = [os.fsdecode(x) if isinstance(x, (bytes, os.PathLike)) else str(x) for x in argv]
            if argv and os.path.basename(argv[0]) == "git":
                return real(*a, **k)
            self.argvs.append(argv)
            self.on_start(argv)
            if not self.allow(argv):
                raise Started(argv)
            self.inside += 1
            try:
                return real(*a, **k)
            finally:
                self.inside -= 1
        return start

    def patches(self):
        out = [unittest.mock.patch.object(subprocess, n, self.gate(getattr(subprocess, n), 0)) for n in ("run", "Popen")]
        return out + [unittest.mock.patch.object(os, n, self.gate(getattr(os, n), at)) for n, at in OS_STARTS.items()]


def call(argv, env=None, allow=None, on_start=None):
    """launch.main(argv) in-process, with every process start but git's recorded, and refused
    unless `allow(argv)` -> (rc, stderr, [argv of each start]); rc is None when a start was refused"""
    starts = Starts(allow, on_start)
    err = io.StringIO()
    with contextlib.ExitStack() as stack:
        for p in starts.patches():
            stack.enter_context(p)
        stack.enter_context(contextlib.redirect_stderr(err))
        stack.enter_context(unittest.mock.patch.dict(os.environ, env or {}))
        try:
            rc = launch.main(argv)
        except Started:
            rc = None
    return rc, err.getvalue(), starts.argvs


def subcommands(tmp, dotnet=DOTNET):
    """check, build and surface argv, each with absolute paths"""
    return {"check": ["check", "--dotnet", dotnet],
            "build": ["build", "--dotnet", dotnet, "--tool", str(tmp / "tool")],
            "surface": ["surface", "--dotnet", dotnet, "--packs", str(PACKS), "--release", "net11.0",
                        "--out", str(tmp / "out.tsv")]}


def oracle_tree(tmp):
    """the minimum `launch.py oracle` inputs under tmp: a corpus with one file, its list, an empty
    deps directory and its lock's .projects, a fresh 0700 run directory -> oracle_argv's extra args"""
    (tmp / "corpus").mkdir()
    (tmp / "corpus" / "A.cs").write_text("class A { }\n")
    (tmp / "files").write_text("A.cs\n")
    (tmp / "deps").mkdir()
    (tmp / "run").mkdir(mode=0o700)
    (tmp / "x.projects").write_text("#evaluated\tTargetFramework=net10.0\tConfiguration=Debug\n")
    return ["--deps-lock", str(tmp / "x.lock")]


def oracle_argv(tmp, dotnet=DOTNET, **over):
    """launch.py oracle's argv (C116 (5)), each path absolute, under tmp unless `over` names it"""
    paths = {"root": tmp / "corpus", "files": tmp / "files", "deps": tmp / "deps", "surface": ROOT / "coverage" / "csharp-api-surface.txt",
             "packs": PACKS, "run": tmp / "run", "out": tmp / "oracle.tsv"}
    paths.update(over)
    return ["oracle", "--dotnet", dotnet] + [a for k, v in paths.items() for a in (f"--{k}", str(v))]


class Tmp(unittest.TestCase):

    def setUp(self):
        SCRATCH.mkdir(parents=True, exist_ok=True)
        self._td = tempfile.TemporaryDirectory(dir=SCRATCH)
        self.tmp = pathlib.Path(self._td.name)

    def tearDown(self):
        rmtree(self.tmp)
        self._td.cleanup()


class Refusals(Tmp):

    def test_CS_S26a_a_refused_variable_stops_check_build_and_surface_before_dotnet(self):
        # launch.py runs as its own process with --dotnet a script that writes the canary if started
        sdk = self.tmp / "sdk"
        sdk.mkdir()
        canary = self.tmp / "canary"
        dotnet = sdk / "dotnet"
        dotnet.write_text(f"#!/bin/sh\necho started >> {canary}\n")
        dotnet.chmod(0o755)
        base = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/"), "LC_ALL": "C"}

        def launch_py(argv, env):
            return subprocess.run([PY, "-I", str(CS / "launch.py"), *argv], capture_output=True, text=True,
                                  env=dict(base, **env), cwd=self.tmp, timeout=600)

        for name, argv in subcommands(self.tmp, str(dotnet)).items():
            for var, value in (("DOTNET_STARTUP_HOOKS", str(self.tmp / "Hook.dll")),
                               ("DOTNET_ADDITIONAL_DEPS", str(self.tmp)), ("DOTNET_SHARED_STORE", str(self.tmp)),
                               ("CORECLR_ENABLE_PROFILING", "1"), ("CORECLR_PROFILER_PATH", str(self.tmp / "p.dylib")),
                               ("CORECLR_PROFILER", "{00000000-0000-0000-0000-000000000000}"),
                               ("DOTNET_ROOT", str(self.tmp))):
                with self.subTest(name, var=var):
                    r = launch_py(argv, {var: value})
                    self.assertFalse(canary.exists(), "the --dotnet script was started")
                    self.assertEqual(r.returncode, 2, r.stderr)
                    self.assertEqual(r.stderr, f"launch.py: {name}: refusing to start dotnet: {var} set\n")
        # the pinned DOTNET_ROOT is not refused: the fingerprint is checked next, and stops this fixture
        r = launch_py(subcommands(self.tmp, str(dotnet))["check"], {"DOTNET_ROOT": str(sdk)})
        self.assertFalse(canary.exists(), "the --dotnet script was started")
        self.assertEqual((r.returncode, r.stderr), (4, "launch.py: check: the SDK's dotnet differs from sdk.lock (C41)\n"))

    def test_CS_S26b_a_refused_variable_stops_oracle_before_dotnet(self):
        sdk = self.tmp / "sdk"
        sdk.mkdir()
        canary = self.tmp / "canary"
        dotnet = sdk / "dotnet"
        dotnet.write_text(f"#!/bin/sh\necho started >> {canary}\n")
        dotnet.chmod(0o755)
        base = {"PATH": "/usr/bin:/bin", "HOME": os.environ.get("HOME", "/"), "LC_ALL": "C"}
        for var, value in (("DOTNET_STARTUP_HOOKS", str(self.tmp / "Hook.dll")),
                           ("DOTNET_ADDITIONAL_DEPS", str(self.tmp)), ("DOTNET_SHARED_STORE", str(self.tmp)),
                           ("CORECLR_ENABLE_PROFILING", "1"), ("CORECLR_PROFILER_PATH", str(self.tmp / "p.dylib")),
                           ("CORECLR_PROFILER", "{00000000-0000-0000-0000-000000000000}"),
                           ("DOTNET_ROOT", str(self.tmp))):
            with self.subTest(var=var):
                r = subprocess.run([PY, "-I", str(CS / "launch.py"), *oracle_argv(self.tmp, str(dotnet))],
                                   capture_output=True, text=True, env=dict(base, **{var: value}), cwd=self.tmp, timeout=600)
                self.assertFalse(canary.exists(), "the --dotnet script was started")
                self.assertEqual((r.returncode, r.stderr), (2, f"launch.py: oracle: refusing to start dotnet: {var} set\n"))

    @needs(sdk=SDK)
    def test_CS_S27a_a_changed_sdk_lock_line_or_a_rebuilt_dll_exits_4_before_dotnet(self):
        lock = self.tmp / "sdk.lock"
        hostfxr = "file host/fxr/11.0.1/libhostfxr.dylib "
        text = (CS / "sdk.lock").read_text()
        line = next(l for l in text.splitlines() if l.startswith(hostfxr))
        flipped = line[:-1] + ("0" if line[-1] != "0" else "1")
        lock.write_text(text.replace(line, flipped))
        for name, argv in subcommands(self.tmp).items():
            with self.subTest(name):
                rc, err, starts = call(argv + ["--lock", str(lock)])
                self.assertEqual((rc, starts), (4, []), err)
                self.assertEqual(err, f"launch.py: {name}: the SDK's host/fxr/11.0.1/libhostfxr.dylib differs from "
                                      "sdk.lock (C41)\n")
        require(self, tool=TOOL_, packs=PACKS_)                     # the rebuilt-DLL half
        tool = self.tmp / "tool"
        shutil.copytree(TOOL, tool)
        dll = tool / "CsMap.dll"
        data = bytearray(dll.read_bytes())
        data[-1] ^= 1
        dll.write_bytes(bytes(data))
        rc, err, starts = call(subcommands(self.tmp)["surface"] + ["--tool", str(tool)])
        self.assertEqual((rc, starts), (4, []), err)
        self.assertEqual(err, "launch.py: surface: our tool's CsMap.dll differs from its stamp: run make csharp-tool\n")
        (tool / "stamp").unlink()
        rc, err, starts = call(subcommands(self.tmp)["surface"] + ["--tool", str(tool)])
        self.assertEqual((rc, err, starts), (4, "launch.py: surface: our tool has no stamp: run make csharp-tool\n", []))

    @needs(sdk=SDK, tool=TOOL_, packs=PACKS_)
    def test_CS_S27b_a_changed_sdk_lock_line_or_a_rebuilt_dll_stops_oracle_before_dotnet(self):
        extra = oracle_tree(self.tmp)
        lock = self.tmp / "sdk.lock"
        text = (CS / "sdk.lock").read_text()
        line = next(l for l in text.splitlines() if l.startswith("file sdk/11.0.101/Roslyn/bincore/Microsoft.CodeAnalysis.CSharp.dll "))
        lock.write_text(text.replace(line, line[:-1] + ("0" if line[-1] != "0" else "1")))
        rc, err, starts = call(oracle_argv(self.tmp) + extra + ["--lock", str(lock)])
        self.assertEqual((rc, starts), (4, []), err)
        self.assertEqual(err, "launch.py: oracle: the SDK's sdk/11.0.101/Roslyn/bincore/Microsoft.CodeAnalysis.CSharp.dll "
                              "differs from sdk.lock (C41)\n")
        tool = self.tmp / "tool"
        shutil.copytree(TOOL, tool)
        data = bytearray((tool / "CsMap.dll").read_bytes())
        data[-1] ^= 1
        (tool / "CsMap.dll").write_bytes(bytes(data))
        rc, err, starts = call(oracle_argv(self.tmp) + extra + ["--tool", str(tool)])
        self.assertEqual((rc, err, starts),
                         (4, "launch.py: oracle: our tool's CsMap.dll differs from its stamp: run make csharp-tool\n", []))
        self.assertEqual(list((self.tmp / "run").iterdir()), [])

    @needs(sdk=SDK, tool=TOOL_, packs=PACKS_)
    def test_CS_S28b_an_msbuild_or_nuget_input_above_the_oracle_run_directory_exits_2(self):
        for name in ("GLOBAL.JSON", "directory.build.Targets", "NuGet.CONFIG", "directory.packages.PROPS", "Csc.Rsp"):
            with self.subTest(name):
                tmp = self.tmp / name.replace(".", "-")
                tmp.mkdir()
                extra = oracle_tree(tmp)
                (tmp / "run").rmdir()
                run = tmp / "a" / "run"
                run.mkdir(parents=True, mode=0o700)
                run.chmod(0o700)
                (tmp / name).write_text("<Project />\n")
                rc, err, starts = call(oracle_argv(tmp, run=run) + extra)
                self.assertEqual((rc, starts), (2, []), err)
                self.assertEqual(err, f"launch.py: oracle: refusing to run dotnet: {os.path.realpath(tmp / name)} "
                                      "is an MSBuild or NuGet input\n")
                self.assertEqual(list(run.iterdir()), [])

    @needs(sdk=SDK)
    def test_CS_S28a_an_msbuild_or_nuget_input_above_the_run_directory_exits_2(self):
        for name in ("GLOBAL.JSON", "directory.build.PROPS", "Nuget.Config", "Directory.Packages.Props", "x.RSP"):
            with self.subTest(name):
                runs = self.tmp / name.replace(".", "-") / "a" / "run"
                runs.mkdir(parents=True)
                (runs.parent.parent / name).write_text("<Project />\n")
                with unittest.mock.patch.object(launch, "RUNS", runs):
                    rc, err, starts = call(["check", "--dotnet", DOTNET])
                self.assertEqual((rc, starts), (2, []), err)
                self.assertEqual(err, f"launch.py: check: refusing to run dotnet: "
                                      f"{os.path.realpath(runs.parent.parent / name)} is an MSBuild or NuGet input\n")
                self.assertEqual(list(runs.iterdir()), [])

    def test_CS_S28a_a_name_the_volume_opens_as_an_msbuild_input_is_refused(self):
        for planted, canon in (("GLOBAL.JSON", "global.json"), ("global.j\u017fon", "global.json"),
                               ("Directory.Package\u017f.props", "Directory.Packages.props"),
                               ("MSBuild.r\u017fp", "MSBuild.rsp")):
            with self.subTest(planted):
                d = self.tmp / f"n{len(list(self.tmp.iterdir()))}"
                (d / "sub").mkdir(parents=True)
                (d / planted).write_text("{}")
                if not (d / canon).exists():
                    self.skipTest("the volume does not open the name as its ASCII spelling")
                with self.assertRaises(launch.Refused) as cm:
                    launch.refuse_ancestors(d / "sub")
                self.assertEqual(cm.exception.code, 2)

    def test_CS_S28a_a_concurrent_launcher_spares_a_run_directory_being_made(self):
        runs = self.tmp / "runs"
        real = tempfile.mkdtemp
        other = []

        def racing(*a, **k):
            d = real(*a, **k)
            if not other:                       # a second launcher starts between mkdtemp and the owner write
                other.append(None)
                other[0] = launch.new_run()
            return d

        with unittest.mock.patch.object(launch, "RUNS", runs), unittest.mock.patch.object(launch.tempfile, "mkdtemp", racing):
            try:
                run = launch.new_run()
            except OSError as e:
                self.fail(f"a concurrent launcher removed the run directory being made: {type(e).__name__}")
        self.assertTrue(run.name.startswith("run-"), run.name)
        self.assertEqual((run / "owner").read_text(), f"{os.getpid()}\n")
        self.assertEqual(sorted(p.name for p in run.iterdir()), ["home", "nuget", "owner", "tmp"])
        self.assertEqual(stat.S_IMODE(run.stat().st_mode), 0o700)
        self.assertEqual(sorted(p.name for p in runs.iterdir()), sorted([run.name, other[0].name]))
        # a run directory a killed launcher left is still removed
        dead = runs / "run-dead"
        dead.mkdir()
        (dead / "owner").write_text("999999\n")
        for live in (run, other[0]):                   # their launcher is gone: pid 999999 is no process here
            (live / "owner").write_text("999999\n")
        with unittest.mock.patch.object(launch, "RUNS", runs):
            third = launch.new_run()
        self.assertEqual(sorted(p.name for p in runs.iterdir()), [third.name])

    def test_CS_S28a_a_run_directory_that_fails_half_made_leaves_no_new_directory(self):
        runs = self.tmp / "runs"
        real_write, real_mkdir = pathlib.Path.write_text, pathlib.Path.mkdir

        def write(path, *a, **k):
            if path.name == "owner":
                raise OSError(28, "No space left on device")
            return real_write(path, *a, **k)

        def mkdir(path, *a, **k):
            if path.name == "nuget":
                raise OSError(28, "No space left on device")
            return real_mkdir(path, *a, **k)

        for what, name, fake in (("the owner write", "write_text", write), ("a subdirectory", "mkdir", mkdir)):
            with self.subTest(what):
                with unittest.mock.patch.object(launch, "RUNS", runs), unittest.mock.patch.object(pathlib.Path, name, fake):
                    with self.assertRaises(OSError):
                        launch.new_run()
                self.assertEqual(sorted(p.name for p in runs.iterdir()), [])

    def test_CS_S28a_the_sweep_removes_a_new_directory_whose_owner_is_gone_and_keeps_one_being_made(self):
        runs = self.tmp / "runs"
        for name, owner in (("new-gone", "999999\n"), ("new-making", None), ("new-alive", f"{os.getpid()}\n")):
            (runs / name).mkdir(parents=True)
            if owner:
                (runs / name / "owner").write_text(owner)
        with unittest.mock.patch.object(launch, "RUNS", runs):
            run = launch.new_run()
        self.assertEqual(sorted(p.name for p in runs.iterdir()), sorted(["new-alive", "new-making", run.name]))

    def test_CS_S75_git_ls_files_runs_no_command_the_repository_config_names(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as out:
            marker = os.path.join(out, "ran"); hook = os.path.join(out, "hook.sh")
            pathlib.Path(hook).write_text(f"#!/bin/sh\necho ran >> {marker}\nexit 1\n"); os.chmod(hook, 0o755)
            g = ["/usr/bin/git", "-C", d]
            subprocess.run(["/usr/bin/git", "init", "-q", d], check=True)
            pathlib.Path(d, "a.cs").write_text("a")
            subprocess.run(g + ["add", "a.cs"], check=True)
            subprocess.run(g + ["config", "core.fsmonitor", hook], check=True)
            self.assertEqual(launch.git_files(d), ["a.cs"])
            self.assertFalse(os.path.exists(marker), "git ls-files ran the repository's core.fsmonitor")

    @needs(sdk=SDK, tool=TOOL_, packs=PACKS_)
    def test_CS_S31a_surface_passes_a_ref_dll_in_any_letter_case_to_the_reader(self):
        packs = self.tmp / "packs"
        clone_packs(packs)
        ref = packs / csdeps.NETCORE.lower() / "11.0.0" / "pack" / "ref" / "net11.0"
        os.rename(ref / "System.Runtime.dll", ref / "System.Runtime.DLL")
        manifests = []
        rc, err, starts = call(["surface", "--dotnet", DOTNET, "--packs", str(packs), "--release", "net11.0",
                                "--out", str(self.tmp / "out.tsv")],
                               on_start=lambda argv: manifests.append(pathlib.Path(argv[-1]).read_text()))
        self.assertEqual((rc, len(starts), len(manifests)), (None, 1, 1), err)
        refs = [line.split("\t", 1)[1] for line in manifests[0].splitlines() if line.startswith("ref\t")]
        self.assertIn(str((ref / "System.Runtime.DLL").resolve()), refs)
        self.assertEqual(len(refs), sum(1 for d in (ref, packs / csdeps.ASPNET.lower() / "11.0.0" / "pack" / "ref" / "net11.0")
                                        for n in os.listdir(d) if n.lower().endswith(".dll")))

    @needs(sdk=SDK, tool=TOOL_)
    def test_CS_S31a_our_tool_exits_2_on_a_manifest_without_a_load_set_root(self):
        root, version, runtime = launch.check_sdk(DOTNET, str(CS / "sdk.lock"))
        files = launch.check_stamp(str(TOOL))
        roots = {"tool": files["CsMap.dll"], "bcl": f"{root}/shared/Microsoft.NETCore.App/{runtime}",
                 "roslyn": f"{root}/sdk/{version}/Roslyn/bincore",
                 "razor": f"{root}/sdk/{version}/Sdks/Microsoft.NET.Sdk.Razor/source-generators"}
        for missing in roots:
            with self.subTest(missing):
                run = launch.new_run()
                try:
                    lines = [("mode", "surface"), ("out", f"{run}/out.tsv")] + [kv for kv in roots.items() if kv[0] != missing]
                    (run / "manifest.tsv").write_text("".join(f"{k}\t{v}\n" for k, v in lines))
                    p = launch.jailed(root, run, [DOTNET, "exec", "--runtimeconfig", files["CsMap.runtimeconfig.json"],
                                                  "--depsfile", files["CsMap.deps.json"], files["CsMap.dll"],
                                                  str(run / "manifest.tsv")], reads=(os.path.dirname(files["CsMap.dll"]),))
                finally:
                    shutil.rmtree(run, ignore_errors=True)
                self.assertEqual(p.returncode, 2, p.stderr[-2000:])
                self.assertEqual(p.stderr, f"CsMap: the manifest has 0 `{missing}` lines, not one\n")

    @needs(sdk=SDK, tool=TOOL_, packs=PACKS_)
    def test_CS_S31b_oracle_refuses_a_linked_input_and_one_outside_the_allowed_roots(self):
        extra = oracle_tree(self.tmp)
        ssh = pathlib.Path.home() / ".ssh"
        os.symlink(ssh if ssh.exists() else "/etc/hosts", self.tmp / "corpus" / "B.cs")
        (self.tmp / "files").write_text("A.cs\nB.cs\n")
        rc, err, starts = call(oracle_argv(self.tmp) + extra)
        self.assertEqual((rc, err, starts),
                         (2, "launch.py: oracle: refusing an input that is not a regular file (a link, a directory): B.cs\n", []))
        # a directory inside the root that links out of it: the file is regular, its real path outside
        os.unlink(self.tmp / "corpus" / "B.cs")
        (self.tmp / "elsewhere").mkdir()
        (self.tmp / "elsewhere" / "C.cs").write_text("class C { }\n")
        os.symlink(self.tmp / "elsewhere", self.tmp / "corpus" / "sub")
        (self.tmp / "files").write_text("A.cs\nsub/C.cs\n")
        rc, err, starts = call(oracle_argv(self.tmp) + extra)
        self.assertEqual((rc, err, starts), (2, "launch.py: oracle: refusing an input outside the allowed roots: C.cs\n", []))
        self.assertFalse((self.tmp / "oracle.tsv").exists())
        # our tool on a manifest the launcher did not write: a linked file, a file outside the root
        root, version, runtime = launch.check_sdk(DOTNET, str(CS / "sdk.lock"))
        files = launch.check_stamp(str(TOOL))
        os.symlink(ssh if ssh.exists() else "/etc/hosts", self.tmp / "corpus" / "B.cs")
        corpus = os.path.realpath(self.tmp / "corpus")
        for f, want in ((f"{corpus}/B.cs", "a manifest file that is a link"),
                        (os.path.realpath(self.tmp / "elsewhere" / "C.cs"), "a manifest file outside the root"),
                        (f"{corpus}/../elsewhere/C.cs", "a manifest file path that is not absolute and normalised")):
            with self.subTest(f):
                run = launch.new_run()
                try:
                    lines = [("mode", "oracle"), ("out", f"{run}/out.tsv"), ("tool", files["CsMap.dll"]),
                             ("bcl", f"{root}/shared/Microsoft.NETCore.App/{runtime}"), ("roslyn", f"{root}/sdk/{version}/Roslyn/bincore"),
                             ("razor", f"{root}/sdk/{version}/Sdks/Microsoft.NET.Sdk.Razor/source-generators"),
                             ("root", corpus), ("dotnet", "0" * 64 + " 11.0.101"),
                             ("surface", str(ROOT / "coverage" / "csharp-api-surface.txt")), ("shadows", f"{run}/shadows"),
                             ("file", f)]
                    (run / "manifest.tsv").write_text("".join(f"{k}\t{v}\n" for k, v in lines))
                    p = launch.jailed(root, run, [DOTNET, "exec", "--runtimeconfig", files["CsMap.runtimeconfig.json"],
                                                  "--depsfile", files["CsMap.deps.json"], files["CsMap.dll"],
                                                  str(run / "manifest.tsv")],
                                      reads=(os.path.dirname(files["CsMap.dll"]), corpus, str(ROOT / "coverage")))
                finally:
                    shutil.rmtree(run, ignore_errors=True)
                self.assertEqual((p.returncode, p.stderr), (2, f"CsMap: {want}\n"))

    @needs(sdk=SDK, tool=TOOL_, packs=PACKS_)
    def test_CS_S31a_surface_refuses_a_linked_input_and_one_outside_the_packs(self):
        packs = self.tmp / "packs"
        clone_packs(packs)
        ref = packs / csdeps.NETCORE.lower() / "11.0.0" / "pack" / "ref" / "net11.0"
        ssh = pathlib.Path.home() / ".ssh"
        (ref / "System.Runtime.dll").unlink()
        os.symlink(ssh if ssh.exists() else "/etc/hosts", ref / "System.Runtime.dll")
        rc, err, starts = call(subcommands(self.tmp)["surface"][:4] + [str(packs)] + subcommands(self.tmp)["surface"][5:])
        self.assertEqual((rc, starts), (2, []), err)
        self.assertEqual(err, "launch.py: surface: refusing an input that is not a regular file (a link, a directory): "
                              "System.Runtime.dll\n")
        # a pack directory that is a link out of the packs tree: every file is regular, its real path outside
        aspnet = packs / csdeps.ASPNET.lower() / "11.0.0"
        outside = self.tmp / "elsewhere"
        shutil.move(str(aspnet / "pack"), str(outside))
        os.symlink(outside, aspnet / "pack")
        os.unlink(ref / "System.Runtime.dll")
        shutil.copyfile(PACKS / csdeps.NETCORE.lower() / "11.0.0" / "pack" / "ref" / "net11.0" / "System.Runtime.dll",
                        ref / "System.Runtime.dll")
        rc, err, starts = call(["surface", "--dotnet", DOTNET, "--packs", str(packs), "--release", "net11.0",
                                "--out", str(self.tmp / "out.tsv")])
        self.assertEqual((rc, starts), (2, []), err)
        self.assertEqual(err, "launch.py: surface: refusing an input outside the allowed roots: FrameworkList.xml\n")
        self.assertFalse((self.tmp / "out.tsv").exists())


# ── the SDK fingerprint on a fixture SDK (S86) ────────────────────────────────────────────────

SDK_FILES = ("dotnet", "host/fxr/11.0.1/libhostfxr.dylib", "shared/Microsoft.NETCore.App/11.0.1/libhostpolicy.dylib",
             "shared/Microsoft.NETCore.App/11.0.1/System.Private.CoreLib.dll",
             "sdk/11.0.101/Roslyn/bincore/Microsoft.CodeAnalysis.dll",
             "sdk/11.0.101/Roslyn/bincore/Microsoft.CodeAnalysis.CSharp.dll",
             "sdk/11.0.101/Sdks/Microsoft.NET.Sdk.Razor/source-generators/Microsoft.CodeAnalysis.Razor.Compiler.dll",
             "sdk/11.0.101/Sdks/Microsoft.NET.Sdk.Razor/source-generators/Microsoft.AspNetCore.Razor.Utilities.Shared.dll",
             "sdk/11.0.101/Sdks/Microsoft.NET.Sdk/targets/Microsoft.NET.Sdk.targets",
             "sdk-manifests/11.0.100/microsoft.net.workload.mono.toolchain.current/WorkloadManifest.json",
             "packs/Microsoft.NETCore.App.Host.osx-arm64/11.0.1/runtimes/osx-arm64/native/apphost")


def fixture_sdk(root):
    """a fixture SDK under root, read-only, with an sdk.lock that matches it -> the lock's path"""
    for rel in SDK_FILES:
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(f"fixture {rel}\n".encode())
    lines = ["sdk-version 11.0.101", "runtime-version 11.0.1"]
    lines += [f"file {rel} {hashlib.sha256((root / rel).read_bytes()).hexdigest()}" for rel in SDK_FILES[:3] + SDK_FILES[4:8]]
    for rels in ("shared/Microsoft.NETCore.App/11.0.1", "sdk/11.0.101,sdk-manifests,packs"):
        lines.append(f"tree {rels} {launch.tree_sha(str(root), rels.split(','))[0]}")
    lock = root.parent / "sdk.lock"
    lock.write_text("\n".join(lines) + "\n")
    for d, dirs, files in os.walk(root, topdown=False):
        for f in files:
            os.chmod(os.path.join(d, f), 0o444)
        os.chmod(d, 0o555)
    return lock


class Fingerprint(Tmp):
    """S86 (C85): the fingerprint covers every file under sdk/, sdk-manifests/ and packs/, and
    refuses an entry this user, its group or others can write"""

    def test_CS_S86_a_changed_targets_byte_or_a_writable_sdk_directory_exits_4_before_dotnet(self):
        root = self.tmp / "dotnet"
        lock = fixture_sdk(root)
        argv = ["check", "--dotnet", str(root / "dotnet"), "--lock", str(lock)]
        # the unchanged fixture reaches the ownership half: a fixture cannot be owned by root
        rc, err, starts = call(argv)
        self.assertEqual((rc, starts), (4, []), err)
        self.assertEqual(err, "launch.py: check: the SDK's . is not owned by root (C85)\n")
        targets = root / "sdk/11.0.101/Sdks/Microsoft.NET.Sdk/targets/Microsoft.NET.Sdk.targets"
        good = targets.read_bytes()
        targets.chmod(0o644)
        targets.write_bytes(good[:-2] + b"X\n")
        targets.chmod(0o444)
        rc, err, starts = call(argv)
        self.assertEqual((rc, starts), (4, []), err)
        self.assertEqual(err, "launch.py: check: the SDK's files under sdk/11.0.101,sdk-manifests,packs differ from "
                              "sdk.lock (C85)\n")
        targets.chmod(0o644)
        targets.write_bytes(good)
        targets.chmod(0o444)
        for mode, who in ((0o755, "this user"), (0o575, "its group"), (0o557, "others")):
            with self.subTest(who):
                (root / "sdk").chmod(mode)
                rc, err, starts = call(argv)
                (root / "sdk").chmod(0o555)
                self.assertEqual((rc, starts), (4, []), err)
                self.assertEqual(err, "launch.py: check: the SDK's sdk is writable by this user, its group or others "
                                      "(C85)\n")

    def test_CS_S86_a_version_directory_the_lock_does_not_pin_exits_4(self):
        root = self.tmp / "dotnet"
        lock = fixture_sdk(root)
        argv = ["check", "--dotnet", str(root / "dotnet"), "--lock", str(lock)]
        for parent, extra in (("host/fxr", "11.0.2"), ("sdk", "11.0.200"), ("sdk", "10.0.100"),
                              ("shared/Microsoft.NETCore.App", "11.0.2"), ("shared/Microsoft.NETCore.App", "9.0.0")):
            with self.subTest(parent=parent, extra=extra):
                (root / parent).chmod(0o755)
                (root / parent / extra).mkdir()
                (root / parent).chmod(0o555)
                try:
                    rc, err, starts = call(argv)
                finally:
                    (root / parent).chmod(0o755)
                    (root / parent / extra).rmdir()
                    (root / parent).chmod(0o555)
                self.assertEqual((rc, starts), (4, []), err)
                self.assertEqual(err, f"launch.py: check: the SDK's {parent} holds {extra}, a version sdk.lock does "
                                      "not pin (C41)\n")

    @needs(sdk=SDK)
    def test_CS_S86_the_pinned_sdk_matches_its_lock_and_check_runs_dotnet_once(self):
        r = subprocess.run([PY, "-I", str(CS / "launch.py"), "check", "--dotnet", DOTNET], capture_output=True,
                           text=True, timeout=600)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stderr, f"launch.py: the SDK under {os.path.dirname(DOTNET)} matches sdk.lock (11.0.101)\n")


# ── the tool build's MSBuild inputs and process start (S75, S96a) ─────────────────────────────

MARKER_TARGET = ('<Project>\n  <Target Name="Canary" BeforeTargets="Build;Restore;_CheckForInvalidConfigurationAndPlatform">\n'
                 '    <Exec Command="/bin/sh -c \'echo ran &gt; {marker}\'" />\n  </Target>\n</Project>\n')


class Build(Tmp):

    def setUp(self):
        super().setUp()
        require(self, sdk=SDK)

    def fixture(self, extra=None, above=None):
        """a git work tree holding a copy of CsMap/ (and `above` files beside it) -> the copy"""
        repo = self.tmp / "repo"
        rmtree(repo)                                    # a failed subtest's copy
        src = repo / "tools" / "CsMap"
        shutil.copytree(CS / "CsMap", src, ignore=shutil.ignore_patterns("bin", "obj"))
        for rel, text in (extra or {}).items():
            (src / rel).parent.mkdir(parents=True, exist_ok=True)
            (src / rel).write_text(text)
        for rel, text in (above or {}).items():
            (repo / rel).write_text(text)
        for cmd in (["init", "-q"], ["add", "-A"]):
            subprocess.run(["git", "-C", str(repo), *cmd], check=True, capture_output=True,
                           env=dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null"))
        return src

    def build(self, src):
        return subprocess.run([PY, "-I", str(CS / "launch.py"), "build", "--dotnet", DOTNET, "--src", str(src),
                               "--tool", str(self.tmp / "tool")], capture_output=True, text=True, timeout=1200)

    def test_CS_S75_msbuild_inputs_are_refused_before_dotnet_or_never_read(self):
        marker = self.tmp / "marker"
        canary = MARKER_TARGET.format(marker=marker)
        for name, extra in (("Directory.Build.targets inside", {"Directory.Build.targets": canary}),
                            ("a stale obj/ import", {"obj/CsMap.csproj.nuget.g.targets": canary}),
                            ("Directory.Build.rsp", {"Directory.Build.rsp": f"-logger:{self.tmp}/Logger.dll\n"})):
            with self.subTest(name):
                src = self.fixture(extra=extra)
                rc, err, starts = call(["build", "--dotnet", DOTNET, "--src", str(src), "--tool", str(self.tmp / "tool")])
                self.assertEqual((rc, starts), (2, []), err)
                self.assertRegex(err, r"^launch\.py: build: refusing (a --src holding obj/ \(C79 \(1\)\)|to run dotnet: "
                                      r"\S+/run-[^/]+/src/Directory\.Build\.(targets|rsp) is an MSBuild or NuGet input)\n$")
                rmtree(self.tmp / "repo")
        # a Directory.Build.targets above the project is outside the copy: never read, no marker
        src = self.fixture(above={"Directory.Build.targets": canary})
        r = self.build(src)
        self.assertEqual(r.returncode, 0, r.stderr[-3000:])
        self.assertRegex(r.stderr, r"launch\.py: build: -pp lists [0-9]+ imports, all SDK or run-directory files\n")
        self.assertFalse(marker.exists())
        stamp = (self.tmp / "tool" / "stamp").read_text().splitlines()
        self.assertEqual([l.split("  ")[1] for l in stamp], ["CsMap.deps.json", "CsMap.dll", "CsMap.runtimeconfig.json"])
        for l in stamp:
            sha, name = l.split("  ")
            self.assertEqual(hashlib.sha256((self.tmp / "tool" / name).read_bytes()).hexdigest(), sha)

    def test_CS_S75_the_import_check_evaluates_the_release_configuration(self):
        src = self.fixture()
        # every start runs (inside the profile) and is recorded: -pp, restore and build
        rc, err, starts = call(["build", "--dotnet", DOTNET, "--src", str(src), "--tool", str(self.tmp / "tool")],
                               allow=lambda argv: True)
        self.assertEqual(rc, 0, err)
        verbs = [a[a.index(DOTNET) + 1] for a in starts]
        self.assertEqual(verbs, ["msbuild", "restore", "build"], starts)

        def configuration(argv):
            return [a.split("=", 1)[1] for a in argv if a.startswith("-p:Configuration=")][-1:]

        self.assertTrue(any(a.startswith("-pp:") for a in starts[0]), starts[0])
        self.assertEqual(configuration(starts[0]), ["Release"], starts[0])
        self.assertEqual(configuration(starts[1]), ["Release"], starts[1])

    def test_CS_S75_git_ls_files_runs_usr_bin_git_with_no_inherited_git_variable(self):
        src = self.fixture()
        marker = self.tmp / "fake-git-ran"
        (self.tmp / "bin").mkdir()
        (self.tmp / "bin" / "git").write_text(f"#!/bin/sh\ntouch {marker}\n")
        (self.tmp / "bin" / "git").chmod(0o755)
        calls = []
        real = subprocess.run

        def spy(argv, *a, **k):
            calls.append((list(argv), k.get("env")))
            return real(argv, *a, **k)

        caller = {"GIT_INDEX_FILE": str(self.tmp / "empty-index"), "GIT_DIR": str(self.tmp / "no-repo"),
                  "PATH": f"{self.tmp / 'bin'}:{os.environ.get('PATH', '')}"}
        with unittest.mock.patch.dict(os.environ, caller), unittest.mock.patch.object(launch.subprocess, "run", spy):
            try:
                files = launch.git_files(str(src))
            except launch.Refused as e:
                self.fail(f"git_files ran with the caller's git or GIT_* variables: {e}")
        self.assertEqual(files, ["CsMap.csproj", "Handlers.cs", "Oracle.cs", "Program.cs", "Razor.cs", "Surface.cs", "Tsv.cs"])
        self.assertFalse(marker.exists())
        argv, env = calls[0]
        self.assertEqual(argv[0], "/usr/bin/git")
        self.assertEqual({k: v for k, v in env.items() if k.startswith("GIT_") or k == "PATH"},
                         {"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null", "PATH": "/usr/bin:/bin"})

    def test_CS_S96a_a_build_that_starts_bin_sh_fails_inside_the_profile(self):
        marker = self.tmp / "marker"
        csproj = (CS / "CsMap" / "CsMap.csproj").read_text()
        canary = ('  <Target Name="Canary" BeforeTargets="Build">\n'
                  f'    <Exec Command="/bin/sh -c \'echo ran &gt; {marker}\'" />\n  </Target>\n</Project>')
        src = self.fixture()
        (src / "CsMap.csproj").write_text(csproj.replace("</Project>", canary))
        subprocess.run(["git", "-C", str(src.parent.parent), "add", "-A"], check=True)
        r = self.build(src)
        self.assertEqual(r.returncode, 1, r.stderr[-3000:])
        self.assertRegex(r.stderr, r"launch\.py: build: dotnet build failed: ")
        self.assertIn("error MSB6003", r.stderr)          # the Exec task could not start /bin/sh
        self.assertFalse(marker.exists())
        self.assertFalse((self.tmp / "tool").exists())


if __name__ == "__main__":
    unittest.main()
