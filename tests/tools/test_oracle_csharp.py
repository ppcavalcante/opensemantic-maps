"""
Our C# tool's `projects` mode through `launch.py projects`, `launch.py restore` and
tools/oracle/csharp/deps/make-lock.py (csharp-map 03 Test plan S39b, S62, S63, S76, S85; C38, C40,
C44, C50, C66, C79, C84, C94 (4)), and its `oracle` mode through `launch.py oracle` (S21b, S25,
S29, S30, S32-S39, S39c, S90, S94-S96b; C20, C24, C29, C41-C45, C49, C52, C56, C59, C63, C89,
C99, C104).

The fixture projects are under tests/csharp/oracle/; each test copies the tree it needs into a
scratch directory under scan-results/csharp-map/, so a tree can also hold a symlink. `projects`
needs the SDK and .csharp-tool/ (`make csharp-tool`); S62, S63 and S76 make real restores, which
reach api.nuget.org, and skip with `CSHARP_NETWORK unset` unless CSHARP_NETWORK=1 (C109).
CSHARP_REQUIRED=1 (make csharp-test) makes a missing SDK, tool or corpus an error instead of a skip.
"""
import base64, contextlib, functools, hashlib, importlib.util, io, json, os, pathlib, re, shutil, subprocess, sys
import tempfile
import unittest, unittest.mock, zipfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
CS = ROOT / "tools" / "oracle" / "csharp"
FIX = ROOT / "tests" / "csharp" / "oracle"
TOOL = ROOT / ".csharp-tool"
SCRATCH = ROOT / "scan-results" / "csharp-map" / "test-oracle-csharp"
PY = str(ROOT / ".venv/bin/python") if (ROOT / ".venv/bin/python").exists() else sys.executable
REQUIRED = bool(os.environ.get("CSHARP_REQUIRED"))
NETWORK = os.environ.get("CSHARP_NETWORK") == "1"


def dotnet_bin():
    """the Makefile's literal DOTNET_BIN (C74), or None"""
    m = re.search(r"^DOTNET_BIN := (\S+)$", (ROOT / "Makefile").read_text(), re.M)
    return m.group(1) if m else None


DOTNET = dotnet_bin()
SDK = lambda: DOTNET is not None and os.access(DOTNET, os.X_OK)                # noqa: E731
TOOL_ = lambda: (TOOL / "stamp").exists()                                         # noqa: E731
BTCPAY = lambda: (ROOT / "corpus" / "btcpay" / ".git").exists()                   # noqa: E731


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


def network(fn):
    """a row that reaches api.nuget.org (C109): skipped unless CSHARP_NETWORK=1"""
    return unittest.skipUnless(NETWORK, "CSHARP_NETWORK unset")(fn)


def projects(root, listed, out):
    """`launch.py projects` over `listed` (root-relative paths) -> (rc, stderr, TSV lines or None)"""
    lst = pathlib.Path(str(out) + ".list")
    lst.write_text("".join(f"{p}\n" for p in listed))
    p = subprocess.run([PY, "-I", str(CS / "launch.py"), "projects", "--dotnet", DOTNET, "--root", str(root),
                        "--projects", str(lst), "--out", str(out)], capture_output=True, text=True, timeout=600)
    lines = pathlib.Path(out).read_text(encoding="utf-8").splitlines() if os.path.exists(out) else None
    return p.returncode, p.stderr, lines


sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(CS))
import corpus  # noqa: E402

PACKS = ROOT / ".csharp-packs"
SURFACE = ROOT / "coverage" / "csharp-api-surface.txt"
PACKS_ = lambda: PACKS.is_dir()                                                   # noqa: E731
CS_FILES = (".cs", ".cshtml", ".razor")


def corpus_files(root):
    """the fixture corpus's .cs and view files, root-relative, sorted (as corpus.py files lists them)"""
    return sorted(str(p.relative_to(root)) for p in pathlib.Path(root).rglob("*")
                  if p.suffix in CS_FILES and p.is_file() and not p.is_symlink())


def oracle(tmp, root, files=None, deps_lock=None, tool=TOOL, surface=SURFACE, extra=None, timeout=1800):
    """`launch.py oracle` on a fixture corpus -> (rc, stderr, TSV lines or None, run dir). The run
    directory is made fresh (0700) under tmp; the deps directory is empty; the deps lock defaults
    to root's deps.lock beside its deps.projects. `extra` adds manifest lines (in-process call)."""
    run = tmp / "run"
    shutil.rmtree(run, ignore_errors=True)
    run.mkdir(mode=0o700)
    deps = tmp / "deps"
    deps.mkdir(exist_ok=True)
    lst = tmp / "files"
    lst.write_text("".join(f"{f}\n" for f in (files if files is not None else corpus_files(root))))
    out = tmp / "oracle.tsv"
    out.unlink(missing_ok=True)
    argv = ["oracle", "--dotnet", DOTNET, "--root", str(root), "--files", str(lst), "--deps", str(deps),
            "--surface", str(surface), "--packs", str(PACKS), "--run", str(run), "--out", str(out),
            "--deps-lock", str(deps_lock or pathlib.Path(root) / "deps.lock"), "--tool", str(tool)]
    if extra is None:
        p = subprocess.run([PY, "-I", str(CS / "launch.py"), *argv], capture_output=True, text=True, timeout=timeout)
        rc, err = p.returncode, p.stderr
    else:
        import launch
        a = argv
        with unittest.mock.patch.object(launch, "oracle", functools.partial(launch.oracle, extra=extra)), \
                contextlib.redirect_stderr(io.StringIO()) as e:
            rc = launch.main(a)
        err = e.getvalue()
    lines = out.read_text(encoding="utf-8").splitlines() if out.exists() else None
    return rc, err, lines, run


def fixture_deps(tmp, root, packages):
    """a verified deps tree under tmp/deps and its lock tmp/deps.lock, beside a copy of root's
    deps.projects: `packages` is [(id, version, {compile path: bytes})], each for App/App.csproj
    -> the lock's path"""
    import csdeps
    deps = tmp / "deps"
    deps.mkdir(exist_ok=True)
    lines = []
    for pid, version, files in packages:
        nupkg = feed_nupkg(pid, version, files)
        top = deps / pid.lower() / version.lower()
        (top / "pack").mkdir(parents=True)
        (top / f"{pid.lower()}.{version.lower()}.nupkg").write_bytes(nupkg)
        (top / "manifest").write_text(csdeps.manifest_text({r: hashlib.sha256(b).hexdigest() for r, b in files.items()}))
        for r, b in files.items():
            (top / "pack" / r).parent.mkdir(parents=True, exist_ok=True)
            (top / "pack" / r).write_bytes(b)
        lines.append(f"{pid} {version} {base64.b64encode(hashlib.sha512(nupkg).digest()).decode()} App/App.csproj {' '.join(sorted(files))}")
    lock = tmp / "deps.lock"
    lock.write_text("".join(l + "\n" for l in lines))
    shutil.copyfile(pathlib.Path(root) / "deps.projects", tmp / "deps.projects")
    return lock


def sites(lines, file=None):
    """the TSV's site lines -> {(id, kind, line[, tag])} for `file` (or every file)"""
    out = set()
    for l in lines:
        if l.startswith("#"):
            continue
        f = l.split("\t")
        if file is None or f[2] == file:
            out.add((f[0], f[1], int(f[3])) + ((f[4][len("shape="):],) if len(f) > 4 else ()))
    return out


def counts(lines):
    """the TSV's #count lines -> {(category, file): n}"""
    return {(f[1], f[2]): int(f[3]) for f in (l.split("\t") for l in lines if l.startswith("#count\t"))}
import csdeps  # noqa: E402


def load(name, path):
    """a module from a path, with no __pycache__ beside it"""
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    keep, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = keep
    return mod


mk = load("make_lock", CS / "deps" / "make-lock.py") if (CS / "deps" / "make-lock.py").exists() else None
launch = load("cs_launch", CS / "launch.py")
GIT_ENV = {"PATH": "/usr/bin:/bin", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null", "LC_ALL": "C",
           "GIT_AUTHOR_NAME": "fixture", "GIT_AUTHOR_EMAIL": "fixture@invalid", "GIT_COMMITTER_NAME": "fixture",
           "GIT_COMMITTER_EMAIL": "fixture@invalid"}


def feed_nupkg(pid, version, files):
    """a package for a local fixture feed: its nuspec and `files` ({path: bytes})"""
    nuspec = (f'<?xml version="1.0" encoding="utf-8"?><package xmlns="http://schemas.microsoft.com/packaging/2013/05/'
              f'nuspec.xsd"><metadata><id>{pid}</id><version>{version}</version><authors>fixture</authors>'
              f'<description>csharp-map fixture</description></metadata></package>').encode()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{pid}.nuspec", nuspec)
        for name, data in files.items():
            z.writestr(name, data)
    return buf.getvalue()


class Tmp(unittest.TestCase):

    def setUp(self):
        SCRATCH.mkdir(parents=True, exist_ok=True)
        self._td = tempfile.TemporaryDirectory(dir=SCRATCH)
        self.tmp = pathlib.Path(os.path.realpath(self._td.name))

    def tearDown(self):
        self._td.cleanup()

    def tree(self, name):
        """a copy of tests/csharp/oracle/<name> -> its real path"""
        dst = self.tmp / name
        shutil.copytree(FIX / name, dst, symlinks=True)
        return dst

    def git_tree(self, name, **scope):
        """a copy of the fixture committed to a fresh git repository -> (Corpus, its real path)"""
        tree = self.tree(name)
        for args in (["init", "-q"], ["add", "-A"], ["commit", "-q", "-m", "fixture"]):
            subprocess.run(["/usr/bin/git", "-C", str(tree), *args], env=GIT_ENV, check=True, capture_output=True)
        head = subprocess.run(["/usr/bin/git", "-C", str(tree), "rev-parse", "HEAD"], env=GIT_ENV, check=True,
                              capture_output=True, text=True).stdout.strip()
        return corpus.Corpus(name, "https://invalid/" + name, head, ["csharp"], scope.get("paths", []),
                             scope.get("exclude", [])), tree

    def make_lock(self, c, tree, restore=None):
        """make_lock into tmp/deps -> (rc, stderr, deps dir, work dir)"""
        out, work = self.tmp / "deps", self.tmp / "work"
        out.mkdir(exist_ok=True)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rc = mk.make_lock(c, tree, out, work, DOTNET, restore=restore)
        return rc, err.getvalue(), out, work

    def feed(self, packages):
        """a local feed holding `packages` ({(id, version): files}) and a restore config naming it for
        Fixture.* and api.nuget.org for every other id -> the config's path"""
        feed = self.tmp / "feed"
        feed.mkdir()
        for (pid, version), files in packages.items():
            (feed / f"{pid.lower()}.{version}.nupkg").write_bytes(feed_nupkg(pid, version, files))
        config = self.tmp / "restore.config"
        config.write_text(f'''<?xml version="1.0" encoding="utf-8"?>
<configuration>
  <packageSources><clear /><add key="fixture" value="{feed}" />
    <add key="nuget.org" value="https://api.nuget.org/v3/index.json" protocolVersion="3" /></packageSources>
  <packageSourceMapping><clear />
    <packageSource key="fixture"><package pattern="Fixture.*" /></packageSource>
    <packageSource key="nuget.org"><package pattern="*" /></packageSource></packageSourceMapping>
  <fallbackPackageFolders><clear /></fallbackPackageFolders>
</configuration>
''')
        return config

    def restore_with(self, config):
        """`launch.py restore`, run in this process with its RESTORE_CONFIG replaced by `config`"""
        def restore(gen, index, out, hashes):
            with unittest.mock.patch.object(launch, "RESTORE_CONFIG", config):
                rc = launch.main(["restore", "--dotnet", DOTNET, "--project", str(gen), "--index", str(index),
                                  "--out", str(out), "--hashes", str(hashes)])
            if rc:
                raise mk.Failed(f"launch.py restore of p{index} exited {rc}")
        return restore


class ProjectReading(Tmp):
    """S39b (C40, C50): the one reader of project files"""

    @needs(sdk=SDK, tool=TOOL_)
    def test_CS_S39b_dtd_property_functions_conditions_and_imports_are_refused_or_counted(self):
        root = self.tree("s39b")
        listed = ["App/App.csproj", "Build/Common.csproj", "Dtd/Dtd.csproj", "Lib/Lib.csproj"]
        rc, err, lines = projects(root, listed, self.tmp / "projects.tsv")
        self.assertEqual(rc, 0, err)
        self.assertEqual(lines, [
            "#evaluated\tTargetFramework=net10.0\tConfiguration=Debug",
            "project\tApp/App.csproj\tMicrosoft.NET.Sdk.Web",
            "package\tApp/App.csproj\tFrom.Import\t2.0.0",
            "package\tApp/App.csproj\tFrom.Root\t1.2.3",
            "package\tApp/App.csproj\tNet10.Too\t1.0.1",
            "refused\tApp/App.csproj\tRead.File\t$([System.IO.File]::ReadAllText('/etc/hosts'))",
            "reference\tApp/App.csproj\tLib/Lib.csproj",
            "import\tApp/App.csproj\tBuild/Common.csproj",
            "import\tApp/App.csproj\tDirectory.Build.props",
            "project\tLib/Lib.csproj\tMicrosoft.NET.Sdk",
            "package\tLib/Lib.csproj\tLib.Pkg\t3.1.4",
            "import\tLib/Lib.csproj\tDirectory.Build.props",
            "#count\tdtd-refused\tDtd/Dtd.csproj\t1",
            "#count\timport-skipped\tApp/App.csproj\t2",
            "#count\tproject-skipped\tBuild/Common.csproj\t1",
            "#count\tunevaluated-condition\tApp/App.csproj\t1",
            "#count\tunevaluated-property\tApp/App.csproj\t2",
        ])

    @needs(sdk=SDK, tool=TOOL_)
    def test_CS_S39b_no_project_read_is_an_error_not_an_empty_tsv(self):
        root = self.tree("s39b")
        out = self.tmp / "projects.tsv"
        rc, err, lines = projects(root, ["Build/Common.csproj", "Dtd/Dtd.csproj"], out)
        self.assertEqual(rc, 3, err)
        self.assertEqual([x for x in err.splitlines() if "listed project" in x],
                         ["CsMap: none of the 2 listed projects was read: each was skipped or refused (C40)"])
        self.assertIsNone(lines)

    @needs(sdk=SDK, tool=TOOL_)
    def test_CS_S39b_a_file_imported_twice_is_read_once_and_counted(self):
        root = self.tree("s39b-imports")
        rc, err, lines = projects(root, ["Dia/Dia.csproj", "Twice/Twice.csproj"], self.tmp / "projects.tsv")
        self.assertEqual(rc, 0, err)
        self.assertEqual(lines, [
            "#evaluated\tTargetFramework=net10.0\tConfiguration=Debug",
            "project\tDia/Dia.csproj\tMicrosoft.NET.Sdk",
            "package\tDia/Dia.csproj\tC.Pkg\t1.0.0",
            "import\tDia/Dia.csproj\tprops/a.props",
            "import\tDia/Dia.csproj\tprops/b.props",
            "import\tDia/Dia.csproj\tprops/c.props",
            "project\tTwice/Twice.csproj\tMicrosoft.NET.Sdk",
            "package\tTwice/Twice.csproj\tD.Pkg\t1.0.0",
            "import\tTwice/Twice.csproj\tprops/d.props",
            "#count\timport-skipped\tTwice/Twice.csproj\t1",
            "#count\timport-skipped\tprops/b.props\t1",
            "#count\tunevaluated-condition\tprops/c.props\t1",
            "#count\tunevaluated-condition\tprops/d.props\t1",
        ])

    @needs(sdk=SDK, tool=TOOL_)
    def test_CS_S39b_a_case_or_nfd_spelled_import_is_skipped_as_on_a_case_sensitive_host(self):
        root = self.tree("s39b-imports")
        self.assertTrue(os.path.exists(root / "props" / "D.props"))          # this volume opens it
        rc, err, lines = projects(root, ["Case/Case.csproj"], self.tmp / "projects.tsv")
        self.assertEqual(rc, 0, err)
        self.assertEqual(lines, [
            "#evaluated\tTargetFramework=net10.0\tConfiguration=Debug",
            "project\tCase/Case.csproj\tMicrosoft.NET.Sdk",
            "package\tCase/Case.csproj\tD.Pkg\t1.0.0",
            "import\tCase/Case.csproj\tprops/d.props",
            "#count\timport-skipped\tCase/Case.csproj\t2",
            "#count\tunevaluated-condition\tprops/d.props\t1",
        ])

    @needs(sdk=SDK, tool=TOOL_)
    def test_CS_S39b_the_upward_props_search_takes_only_a_file_named_exactly_directory_build_props(self):
        root = self.tree("s39b-imports")
        rc, err, lines = projects(root, ["Low/Low.csproj", "Up/Mid/Mid.csproj"], self.tmp / "projects.tsv")
        self.assertEqual(rc, 0, err)
        self.assertEqual(lines, [
            "#evaluated\tTargetFramework=net10.0\tConfiguration=Debug",
            "project\tLow/Low.csproj\tMicrosoft.NET.Sdk",
            "project\tUp/Mid/Mid.csproj\tMicrosoft.NET.Sdk",
            "package\tUp/Mid/Mid.csproj\tUp.Pkg\t1.0.0",
            "import\tUp/Mid/Mid.csproj\tUp/Directory.Build.props",
        ])

    @needs(sdk=SDK, tool=TOOL_, btcpay=BTCPAY)
    def test_CS_S39b_btcpays_in_root_build_common_import_is_followed(self):
        root = ROOT / "corpus" / "btcpay"
        listed = sorted(p for p in subprocess.run(["git", "-C", str(root), "ls-files", "--", "*.csproj"],
                                                   capture_output=True, text=True, check=True).stdout.split()
                        if not p.startswith("BTCPayServer.Tests/"))
        rc, err, lines = projects(os.path.realpath(root), listed, self.tmp / "projects.tsv")
        self.assertEqual(rc, 0, err)
        for p in ("BTCPayServer", "BTCPayServer.Abstractions", "BTCPayServer.Common", "BTCPayServer.Data",
                  "BTCPayServer.Rating"):
            self.assertIn(f"import\t{p}/{p}.csproj\tBuild/Common.csproj", lines)
        self.assertNotIn("#count\timport-skipped\tBTCPayServer/BTCPayServer.csproj\t1", lines)
        self.assertIn("package\tBTCPayServer/BTCPayServer.csproj\tNBitcoin\t10.0.19", lines)
        self.assertIn("reference\tBTCPayServer/BTCPayServer.csproj\tBTCPayServer.Client/BTCPayServer.Client.csproj", lines)
        self.assertIn("#count\tproject-skipped\tBuild/Common.csproj\t1", lines)



LOCK_LINE = re.compile(r"(\S+) (\S+) ([A-Za-z0-9+/]{86}==) (\S+)((?: \S+)*)")


def lock_lines(path):
    """a lock -> {(id, version): (sha512, projects, compile paths)}"""
    out = {}
    for line in pathlib.Path(path).read_text().splitlines():
        m = LOCK_LINE.fullmatch(line)
        assert m, line
        out[m[1], m[2]] = (m[3], m[4].split(","), m[5].split())
    return out


class LockMaking(Tmp):
    """S62, S63, S76 (C38, C45, C66, C79): the lock-making restores"""

    @network
    @needs(sdk=SDK, tool=TOOL_)
    def test_CS_S62_the_generated_project_holds_only_the_sdk_the_framework_and_the_checked_items(self):
        c, tree = self.git_tree("s62")
        rc, err, out, work = self.make_lock(c, tree)
        self.assertEqual(rc, 0, err)
        self.assertEqual((work / "p1" / "gen.csproj").read_text(),
                         '<Project Sdk="Microsoft.NET.Sdk">\n  <PropertyGroup>\n    <TargetFramework>net10.0'
                         '</TargetFramework>\n  </PropertyGroup>\n  <ItemGroup>\n    <PackageReference '
                         'Include="Humanizer.Core" Version="2.14.1" />\n  </ItemGroup>\n</Project>\n')
        self.assertIn("make-lock.py: refused PackageReference Polly  in App/App.csproj\n", err)
        self.assertIn("make-lock.py: refused PackageReference Serilog [4.0.0,5.0.0) in App/App.csproj\n", err)
        self.assertIn("make-lock.py: 2 PackageReference item(s) refused (C38), at most 50 shown\n", err)
        self.assertRegex(err, r"launch\.py: restore: -pp lists [0-9]+ imports, all SDK or run-directory files\n")
        locked = lock_lines(out / "s62.lock")
        self.assertEqual(list(locked), [("Humanizer.Core", "2.14.1")])
        _, projects_, paths = locked["Humanizer.Core", "2.14.1"]
        self.assertEqual(projects_, ["App/App.csproj"])
        self.assertTrue(paths and all(p.startswith(("lib/", "ref/")) and p.endswith(".dll") for p in paths), paths)
        self.assertEqual((out / "s62.projects").read_bytes(), (work / "projects.tsv").read_bytes())
        self.assertEqual((out / "s62.warnings").read_text(), "")
        self.assertEqual(sorted(p.name for p in out.iterdir()), ["s62.lock", "s62.projects", "s62.warnings"])
        # the lock's sha512 is the downloaded .nupkg's, which fetch compares (a signed package's
        # NuGet content hash in project.assets.json is not)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rc = csdeps.fetch_deps(str(out / "s62.lock"), str(self.tmp / "fetched"))
        self.assertEqual(rc, 0, err.getvalue())

    @network
    @needs(sdk=SDK, tool=TOOL_)
    def test_CS_S63_an_nu1603_warning_goes_into_the_warnings_and_the_lock_is_written_by_a_rename(self):
        c, tree = self.git_tree("s63")
        config = self.feed({("Fixture.Approx", "1.0.1"): {"lib/net10.0/Fixture.Approx.dll": b"MZ fixture"}})
        renames = []
        real = os.replace

        def replace(src, dst):
            if os.path.dirname(dst) == str(self.tmp / "deps"):      # not the launcher's own publish
                renames.append((os.path.basename(src), os.path.basename(dst)))
            return real(src, dst)
        with unittest.mock.patch.object(mk.os, "replace", replace):
            rc, err, out, _ = self.make_lock(c, tree, restore=self.restore_with(config))
        self.assertEqual(rc, 0, err)
        self.assertEqual((out / "s63.warnings").read_text(), "NU1603 1 Fixture.Approx 1.0.1\n")
        self.assertEqual(set(renames), {("s63.lock.tmp", "s63.lock"), ("s63.projects.tmp", "s63.projects"),
                                        ("s63.warnings.tmp", "s63.warnings")})
        self.assertEqual(lock_lines(out / "s63.lock")["Fixture.Approx", "1.0.1"],
                         (base64.b64encode(hashlib.sha512((self.tmp / "feed" / "fixture.approx.1.0.1.nupkg")
                                                          .read_bytes()).digest()).decode(),
                          ["App/App.csproj"], ["lib/net10.0/Fixture.Approx.dll"]))
        before = {p.name: p.read_bytes() for p in out.iterdir()}

        def failing(gen, index, assets, hashes):
            raise mk.Failed(f"launch.py restore of p{index} exited 1")
        rc, err, out, _ = self.make_lock(c, tree, restore=failing)
        self.assertEqual(rc, 1, err)
        self.assertIn("make-lock.py: error: launch.py restore of p1 exited 1\n", err)
        self.assertEqual({p.name: p.read_bytes() for p in out.iterdir()}, before)

    @network
    @needs(sdk=SDK, tool=TOOL_)
    def test_CS_S76_a_rerun_restores_in_a_fresh_run_directory_and_never_evaluates_a_package_props(self):
        c, tree = self.git_tree("s76")
        marker = self.tmp / "marker"
        props = (f"<Project><PropertyGroup><FixtureMarker>$([System.IO.File]::WriteAllText('{marker}', 'evaluated'))"
                 f"</FixtureMarker></PropertyGroup></Project>\n").encode()
        config = self.feed({("Fixture.Marker", "1.0.0"): {"build/Fixture.Marker.props": props,
                                                         "lib/net10.0/_._": b""}})
        runs = []
        for _ in range(2):
            rc, err, out, work = self.make_lock(c, tree, restore=self.restore_with(config))
            self.assertEqual(rc, 0, err)
            runs += re.findall(r"^launch\.py: restore: p1 restored in (\S+)$", err, re.M)
            assets = (work / "p1.assets.json").read_text()
            # the restore did record the props, so an evaluation beside its obj/ would import it
            self.assertIn('"build/Fixture.Marker.props"', assets)
        self.assertEqual(len(runs), 2)
        self.assertNotEqual(runs[0], runs[1])
        self.assertFalse(any(os.path.lexists(r) for r in runs))
        self.assertFalse(marker.exists())
        self.assertEqual(lock_lines(out / "s76.lock")["Fixture.Marker", "1.0.0"][2], [])


def stand_in(drop=()):
    """a stand-in restore: each item resolved as written, one compile DLL each, except the
    (index, id) pairs in `drop`, which it leaves out"""
    def restore(gen, index, out, hashes):
        items = [(i, v) for i, v in launch.read_gen(str(gen)) if (index, i) not in drop]
        sha = lambda i: base64.b64encode(hashlib.sha512(i.encode()).digest()).decode()  # noqa: E731
        pathlib.Path(hashes).write_text("".join(f"{i.lower()}/{v}\t{sha(i)}\n" for i, v in items))
        libs = {f"{i}/{v}": {"type": "package", "sha512": "not the lock's"} for i, v in items}
        target = {f"{i}/{v}": {"compile": {f"lib/net10.0/{i}.dll": {}}} for i, v in items}
        pathlib.Path(out).write_text(json.dumps({"version": 3, "targets": {"net10.0": target}, "libraries": libs,
                                                 "logs": []}))
    return restore


def snapshot(d):
    """every entry under d -> {relative path: bytes, or None for a directory}"""
    return {str(p.relative_to(d)): None if p.is_dir() else p.read_bytes() for p in sorted(d.rglob("*"))}


class OneReader(Tmp):
    """S85 (C84): one project reader, the lock's project field and escaped review text"""

    @needs(sdk=SDK, tool=TOOL_)
    def test_CS_S85_links_dtds_cycles_and_unknown_conditions_are_counted_and_check_lock_holds_the_grammar(self):
        c, tree = self.git_tree("s85")
        rc, err, _ = projects(tree, ["A/A.csproj", "C/Linked.csproj"], self.tmp / "linked.tsv")
        self.assertEqual(rc, 2, err)
        self.assertIn("not a regular file (a link, a directory): Linked.csproj", err)

        rc, err, out, work = self.make_lock(c, tree, restore=stand_in())
        self.assertEqual(rc, 0, err)
        self.assertIn("make-lock.py: 1 .csproj file(s) left out: not-regular\n", err)
        self.assertIn("make-lock.py: refused PackageReference Evil\\u202eName 1.0.0 in A/A.csproj\n", err)
        self.assertIn("make-lock.py: refused PackageReference Foo\\u00a0Bar 1.0.0 in A/A.csproj\n", err)
        self.assertIn("make-lock.py: 2 PackageReference item(s) refused (C38), at most 50 shown\n", err)
        self.assertNotIn("\u202e", err)
        self.assertNotIn("\u00a0", err)
        self.assertIn("refused\tA/A.csproj\tFoo\\u00a0Bar\t1.0.0", (work / "projects.tsv").read_text().splitlines())
        tsv = (work / "projects.tsv").read_text().splitlines()
        for line in ("#count\tdtd-refused\tC/C.csproj\t1", "#count\tunevaluated-condition\tA/A.csproj\t1",
                     "reference\tA/A.csproj\tB/B.csproj", "reference\tB/B.csproj\tA/A.csproj"):
            self.assertIn(line, tsv)
        self.assertEqual([x for x in tsv if x.startswith("reference")],
                         ["reference\tA/A.csproj\tB/B.csproj", "reference\tB/B.csproj\tA/A.csproj"])
        # the lock's project sets are the TSV's closures: each project and its references
        parsed = csdeps.parse_projects(work / "projects.tsv")
        want = {}
        for p in parsed.sdk:
            for q in (p, *parsed.references[p]):
                for i, _ in parsed.packages[q]:
                    want.setdefault(i, set()).add(p)
        locked = lock_lines(out / "s85.lock")
        union = {}
        for (i, _), v in locked.items():
            union.setdefault(i, set()).update(v[1])
        self.assertEqual(union, want)
        # each generated project takes its own version of an id first: A's Pkg.A 1.0.0, B's 1.5.0
        self.assertEqual({k: v[1] for k, v in locked.items()},
                         {("Pkg.A", "1.0.0"): ["A/A.csproj"], ("Pkg.A", "1.5.0"): ["B/B.csproj"],
                          ("Pkg.B", "2.0.0"): ["A/A.csproj", "B/B.csproj"]})
        sha = "A" * 86 + "=="
        good = f"Pkg.A 1.0.0 {sha} A/A.csproj,B/B.csproj lib/net10.0/Pkg.A.dll"
        for name, line, why in (("a b.csproj", f"Pkg.A 1.0.0 {sha} a b.csproj", "project field"),
                                ("x,y.csproj", f"Pkg.A 1.0.0 {sha} x,y.csproj lib/net10.0/Pkg.A.dll", "project field"),
                                ("../../x.dll", f"Pkg.A 1.0.0 {sha} A/A.csproj lib/net10.0/../../x.dll", "compile path"),
                                ("an unlisted project", f"Pkg.A 1.0.0 {sha} D/D.csproj lib/net10.0/Pkg.A.dll", None)):
            with self.subTest(name):
                lock = self.tmp / "bad.lock"
                lock.write_text(good.replace("Pkg.A 1.0.0", "Pkg.B 2.0.0") + "\n" + line + "\n")
                p = subprocess.run([PY, "-I", str(ROOT / "tools/csdeps.py"), "check-lock", str(lock),
                                    str(out / "s85.projects")], capture_output=True, text=True)
                self.assertEqual(p.returncode, 1, p.stderr)
                self.assertIn(f"{lock}: line 2: ", p.stderr)
                if why:
                    self.assertIn(f"{why} outside the lock grammar", p.stderr)
        # a closure package not locked for a project, and a TSV reference to a project it does not list
        lock_text = (out / "s85.lock").read_text()
        tsv_text = (out / "s85.projects").read_text()
        for name, lock_body, tsv_body, why in (
                ("not locked", lock_text.replace(" A/A.csproj,B/B.csproj ", " B/B.csproj "), tsv_text,
                 "error: {lock}: Pkg.B (a package of B/B.csproj) is not locked for A/A.csproj (C84 (2))\n"),
                ("unlisted reference", lock_text,
                 tsv_text.replace("reference\tA/A.csproj\tB/B.csproj\n",
                                  "reference\tA/A.csproj\tB/B.csproj\nreference\tA/A.csproj\tZ/Z.csproj\n"),
                 "error: {tsv}: A/A.csproj: a reference to a project the file does not list\n")):
            with self.subTest(name):
                self.assertNotEqual((lock_body, tsv_body), (lock_text, tsv_text))
                lock, tsv = self.tmp / "case.lock", self.tmp / "case.projects"
                lock.write_text(lock_body)
                tsv.write_text(tsv_body)
                p = subprocess.run([PY, "-I", str(ROOT / "tools/csdeps.py"), "check-lock", str(lock), str(tsv)],
                                   capture_output=True, text=True)
                self.assertEqual((p.returncode, p.stderr), (1, why.format(lock=lock, tsv=tsv)))

    @needs(sdk=SDK, tool=TOOL_)
    def test_CS_S85_a_lock_missing_a_closure_package_is_refused_before_any_rename(self):
        c, tree = self.git_tree("s85")
        rc, err, out, _ = self.make_lock(c, tree, restore=stand_in())
        self.assertEqual(rc, 0, err)
        before = snapshot(out)
        # p1 is A/A.csproj: its restore leaves out Pkg.B, a package of its closure (B/B.csproj)
        rc, err, out, _ = self.make_lock(c, tree, restore=stand_in(drop={(1, "Pkg.B")}))
        self.assertEqual(rc, 1, err)
        self.assertIn("is not locked for A/A.csproj", err)
        self.assertEqual(snapshot(out), before)
        self.assertEqual(list(out.glob("*.tmp")), [])

    @needs(sdk=SDK, tool=TOOL_)
    def test_CS_S85_a_failed_rename_never_leaves_a_new_lock_beside_an_old_projects_tsv(self):
        c, tree = self.git_tree("s85")
        out = self.tmp / "deps"
        (out / "s85.projects").mkdir(parents=True)          # renaming a file onto it fails: no mock
        (out / "s85.projects" / "keep").write_text("x\n")
        (out / "s85.lock").write_bytes(b"the old lock\n")
        rc, err, out, _ = self.make_lock(c, tree, restore=stand_in())
        self.assertEqual(rc, 1, err)
        self.assertEqual((out / "s85.lock").read_bytes(), b"the old lock\n")
        self.assertEqual(list(out.glob("*.tmp")), [])


class OracleSites(Tmp):
    """S32-S38: the oracle on the kind fixtures of tests/csharp/oracle/"""

    def setUp(self):
        super().setUp()
        require(self, sdk=SDK, tool=TOOL_, packs=PACKS_)

    def run_fixture(self, name, **k):
        root = self.tree(name)
        rc, err, lines, run = oracle(self.tmp, root, **k)
        self.assertEqual(rc, 0, err[-3000:])
        return lines, run

    def test_CS_S32_one_site_per_in_kind_use_at_its_line_and_none_for_an_out_kind(self):
        lines, _ = self.run_fixture("kinds")
        S, G = "System.", "System.Collections.Generic.Dictionary`2"
        self.assertEqual(sites(lines, "App/Kinds.cs"), {
            (S + "IO.File.ReadAllText", "call", 18), (S + "IO.Stream.ReadByte", "call", 19),
            (S + "IO.Stream.Length", "ref", 21), (S + "IO.Stream.Position", "write", 22),
            (G + ".Item", "ref", 23), (G + ".Item", "write", 24), (S + "Text.StringBuilder", "call", 25),
            (S + "IO.FileStream", "call", 26), (S + "IO.FileStream.Position", "write", 26),
            (G, "call", 27), (G + ".Item", "write", 27), (S + "AppDomain.CurrentDomain", "ref", 28),
            (S + "AppDomain.UnhandledException", "write", 28), (S + "IO.Stream.Length", "ref", 29),
            (S + "IO.MemoryStream", "call", 36), (S + "Threading.Tasks.Task.Yield", "call", 37),
            (S + "ObsoleteAttribute", "attr", 43)})
        self.assertEqual(lines[0].split("\t")[2:], ["11.0.101", "0"])
        self.assertIn("#file\t-\tApp/Kinds.cs\t1", lines)

    def test_CS_S33_a_shadowing_declaration_an_overridden_package_and_an_escaped_name_give_counts_and_no_site(self):
        root = self.tree("semantics")
        dll = (PACKS / "microsoft.netcore.app.ref" / "10.0.15" / "pack" / "ref" / "net10.0" / "System.Text.Json.dll").read_bytes()
        lock = fixture_deps(self.tmp, root, [("Fixture.Json", "1.0.0", {"lib/net10.0/System.Text.Json.dll": dll})])
        rc, err, lines, _ = oracle(self.tmp, root, deps_lock=lock)
        self.assertEqual(rc, 0, err[-3000:])
        c = counts(lines)
        self.assertEqual((c.get(("shadowed", "App/Shadow.cs")), c.get(("package-overridden", "App/App.csproj")),
                          c.get(("escaped-spelling", "App/Escaped.cs"))), (1, 1, 1))
        self.assertEqual(sites(lines, "App/Shadow.cs"), set())
        self.assertEqual(sites(lines, "App/Escaped.cs"), {("System.IO.Directory.Exists", "call", 5)})

    def test_CS_S34_an_override_is_credited_to_the_pack_member_and_a_new_hiding_member_is_not(self):
        lines, _ = self.run_fixture("semantics")
        got = {s for s in sites(lines, "App/Override.cs") if s[2] >= 33}
        self.assertEqual(got, {("System.Data.Common.DbCommand.ExecuteReader", "call", 33),
                               ("System.Data.Common.DbCommand.Cancel", "call", 34),
                               ("System.IO.MemoryStream.Flush", "call", 36)})

    def test_CS_S35_a_decimal_fixed_value_is_no_site(self):
        lines, _ = self.run_fixture("semantics")
        self.assertEqual(sites(lines, "App/Fixed.cs"), {("System.Decimal.Parse", "call", 7)})

    def test_CS_S36_error_files_are_counted_and_left_out_of_the_file_set(self):
        root = self.tree("semantics")
        deep = "(" * 30000 + "1" + ")" * 30000
        (root / "App" / "Deep.cs").write_text(f"public static class Deep {{ public static int M() => {deep}; }}\n")
        # a view nested past the guard, and one the generator reads in time
        (root / "App" / "Deep.cshtml").write_text(f"@{{ var x = {deep}; }}\n")
        (root / "App" / "Plain.cshtml").write_text("@System.IO.File.ReadAllText(\"x\")\n")
        rc, err, lines, run = oracle(self.tmp, root)
        self.assertEqual(rc, 0, err[-3000:])
        c = counts(lines)
        self.assertEqual({k: v for k, v in c.items() if k[0] in ("syntax-error-file", "unbound", "unbound-surface-name",
                                                                  "expression-too-complex")},
                         {("syntax-error-file", "App/Broken.cs"): 1, ("unbound", "App/Unbound.cs"): 3,
                          ("unbound-surface-name", "App/Unbound.cs"): 1, ("expression-too-complex", "App/Deep.cs"): 1,
                          ("expression-too-complex", "App/Deep.cshtml"): 1})
        files = {l.split("\t")[2] for l in lines if l.startswith("#file\t")}
        self.assertEqual(files, set(corpus_files(root)) - {"App/Broken.cs", "App/Deep.cs", "App/Deep.cshtml"})
        views, _ = shadow_manifest(run)
        self.assertEqual(sorted(views), ["App/Deep.cshtml", "App/Plain.cshtml"])              # one shadow per view
        self.assertEqual((run / "shadows" / views["App/Deep.cshtml"][0]).read_text().strip(), "")
        # a deadline every tree exceeds: each file a timeout, none in the file set; the views'
        # generator run is under it too, so their shadows are blank
        rc, err, lines, run = oracle(self.tmp, root, extra=[("tree-deadline-ms", "1")])
        self.assertEqual(rc, 0, err[-3000:])
        c = counts(lines)
        self.assertEqual({f for (k, f) in c if k == "timeout-file"},
                         set(corpus_files(root)) - {"App/Broken.cs", "App/Deep.cs", "App/Deep.cshtml"})
        self.assertFalse([l for l in lines if l.startswith("#file\t")])
        self.assertFalse(sites(lines))
        views, _ = shadow_manifest(run)
        self.assertEqual((run / "shadows" / views["App/Plain.cshtml"][0]).read_text().strip(), "")

    def test_CS_S36_a_compile_remove_glob_is_matched_in_linear_time(self):
        # C45: a `Compile Remove` glob that backtracks exponentially as a regex (`*a*a*…*b`
        # against a long name of `a`s) is matched without backtracking
        root = self.tree("semantics")
        glob = "*a" * 40 + "*b"
        (root / "App" / "App.csproj").write_text(
            '<Project Sdk="Microsoft.NET.Sdk.Web">\n  <PropertyGroup>\n    <TargetFramework>net10.0</TargetFramework>\n'
            '    <Nullable>disable</Nullable>\n  </PropertyGroup>\n'
            f'  <ItemGroup>\n    <Compile Remove="{glob}" />\n  </ItemGroup>\n</Project>\n')
        name = "App/" + "a" * 200 + ".cs"
        (root / name).write_text("public static class Long { }\n")
        rc, err, lines, _ = oracle(self.tmp, root, timeout=300)
        self.assertEqual(rc, 0, err[-3000:])
        self.assertIn(name, {l.split("\t")[2] for l in lines if l.startswith("#file\t")})

    def test_CS_S37_a_refused_character_is_escaped_or_refused_and_stdout_holds_nothing(self):
        root = self.tree("semantics")
        (root / "App" / "Evil.cs").write_text("public static class Evil { public static void M() { var s\u202e = new "
                                              "System.IO.MemoryStream(); s\u202e.Flush(); } }\n")
        import launch
        seen = []
        real = launch.jailed

        def spy(*a, **k):
            p = real(*a, **k)
            seen.append(p)
            return p
        with unittest.mock.patch.object(launch, "jailed", spy):
            rc, err, lines, _ = oracle(self.tmp, root, extra=[])
        self.assertEqual(rc, 0, err[-3000:])
        self.assertEqual([p.stdout for p in seen], [""])
        text = (self.tmp / "oracle.tsv").read_text(encoding="utf-8")
        self.assertNotIn("\u202e", text)
        self.assertIn(("System.IO.MemoryStream.Flush", "call", 1), sites(lines, "App/Evil.cs"))
        self.assertEqual(counts(lines).get(("fact-name-skipped", "App/Evil.cs")), 1)
        bad = [c for c in text if c not in "\t\n" and not c.isprintable()]
        self.assertEqual(bad, [])
        # a field that reaches the writer holding one exits 2, and nothing is renamed into place
        with unittest.mock.patch.object(launch, "dotnet_ref", lambda lock: "0" * 64 + "\u202e"):
            rc, err, lines, _ = oracle(self.tmp, root, extra=[])
        self.assertEqual((rc, lines), (2, None), err)
        self.assertIn("CsMap: a TSV field holding a refused character (C44): ", err)

    def test_CS_S38_handler_sites_where_the_framework_predicates_hold_each_with_its_shape(self):
        lines, _ = self.run_fixture("handlers")
        CB, MG = "Microsoft.AspNetCore.Mvc.ControllerBase", "Microsoft.AspNetCore.Builder.EndpointRouteBuilderExtensions.MapGet"
        PM, H = "Microsoft.AspNetCore.Mvc.RazorPages.PageModel", "Microsoft.AspNetCore.SignalR.Hub"
        got = {s for s in sites(lines, "App/Handlers.cs") if s[1] in ("handler", "param")}
        self.assertEqual(got, {
            (CB, "handler", 14, "other"), (CB, "handler", 24, "indirect-base"), (CB, "handler", 29, "indirect-base"),
            (CB, "handler", 34, "direct-base"), ("Microsoft.AspNetCore.Mvc.FromQueryAttribute", "param", 34, "direct-base"),
            (CB, "param", 34, "direct-base"), ("Microsoft.AspNetCore.Mvc.BindPropertyAttribute", "param", 39, "property"),
            (PM, "handler", 44, "direct-base"), (PM, "handler", 45, "direct-base"),
            (H, "handler", 53, "direct-base"), (H, "param", 53, "direct-base"),
            (MG, "handler", 62, "lambda"), (MG, "param", 62, "lambda"), (MG, "handler", 63, "lambda"), (MG, "param", 63, "lambda"),
            (MG, "handler", 68, "method-group"), (MG, "param", 68, "method-group")})
        facts = {tuple(l.split("\t")[1:]) for l in lines if l.startswith("#fact\t") and l.split("\t")[1] in ("class", "method")}
        self.assertEqual(facts, {("class", "App/Handlers.cs", "Things", CB), ("class", "App/Handlers.cs", "KidController", CB),
                                 ("method", "App/Handlers.cs", "Named", MG)})

    def test_CS_S90_handler_and_param_sites_print_the_base_types_the_map_methods_and_the_attributes_ids(self):
        lines, _ = self.run_fixture("handlers")
        got = sites(lines, "App/Handlers.cs")
        for want in (("Microsoft.AspNetCore.Mvc.ControllerBase", "handler", 34, "direct-base"),
                     ("Microsoft.AspNetCore.Mvc.RazorPages.PageModel", "handler", 44, "direct-base"),
                     ("Microsoft.AspNetCore.Builder.EndpointRouteBuilderExtensions.MapGet", "handler", 62, "lambda"),
                     ("Microsoft.AspNetCore.Mvc.FromQueryAttribute", "param", 34, "direct-base"),
                     ("Microsoft.AspNetCore.Mvc.ControllerBase", "param", 34, "direct-base"),
                     ("Microsoft.AspNetCore.Mvc.BindPropertyAttribute", "param", 39, "property")):
            self.assertIn(want, got)


def launch_mod():
    import launch
    return launch


class Canaries(Tmp):
    """S29, S30, S94, S95, S96b: a test build of CsMap with tests/csharp/oracle/canary/Canary.cs,
    run by launch.py oracle on a fixture corpus; the canary acts on the manifest's `canary` line"""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.tool = None
        if not (SDK() and TOOL_() and PACKS_()):
            return
        SCRATCH.mkdir(parents=True, exist_ok=True)
        cls._td = tempfile.TemporaryDirectory(dir=SCRATCH)
        repo = pathlib.Path(os.path.realpath(cls._td.name)) / "repo"
        src = repo / "tools" / "CsMap"
        shutil.copytree(CS / "CsMap", src, ignore=shutil.ignore_patterns("bin", "obj"))
        shutil.copyfile(FIX / "canary" / "Canary.cs", src / "Canary.cs")
        for cmd in (["init", "-q"], ["add", "-A"]):
            subprocess.run(["/usr/bin/git", "-C", str(repo), *cmd], check=True, capture_output=True, env=GIT_ENV)
        tool = repo.parent / "tool"
        p = subprocess.run([PY, "-I", str(CS / "launch.py"), "build", "--dotnet", DOTNET, "--src", str(src), "--tool", str(tool)],
                           capture_output=True, text=True, timeout=1200)
        cls.build_err = p.stderr
        cls.tool = tool if p.returncode == 0 else None

    @classmethod
    def tearDownClass(cls):
        if getattr(cls, "_td", None):
            cls._td.cleanup()

    def setUp(self):
        super().setUp()
        require(self, sdk=SDK, tool=TOOL_, packs=PACKS_)
        self.assertIsNotNone(self.tool, getattr(self, "build_err", "")[-2000:])

    def canary(self, action, name="kinds", **k):
        root = self.tmp / name if (self.tmp / name).exists() else self.tree(name)
        return oracle(self.tmp, root, tool=self.tool, extra=[("canary", action)], **k)

    def test_CS_S29_no_load_outside_the_set_and_exit_2_when_the_loaded_list_holds_one(self):
        root = self.tree("loadset")
        # an assembly from outside the set, under a corpus name: the SDK's System.CommandLine
        sdk_root = launch_mod().check_sdk(DOTNET, str(CS / "sdk.lock"))[0]
        shutil.copyfile(f"{sdk_root}/sdk/11.0.101/System.CommandLine.dll", root / "App" / "analyzers" / "Fixture.Analyzer.dll")
        rc, err, lines, run = oracle(self.tmp, root, tool=self.tool, extra=[("canary", "resolve Microsoft.CodeAnalysis.Workspaces")])
        self.assertEqual(rc, 0, err[-3000:])
        self.assertIn("CsMap: refused-load Microsoft.CodeAnalysis.Workspaces\n", err)
        self.assertIn("CsMap: canary resolve not loaded\n", err)
        loaded = [l.split("\t") for l in (run / "loaded.tsv").read_text().splitlines()]
        names = {n for _, n, _ in loaded}
        self.assertNotIn("Microsoft.CodeAnalysis.Workspaces", names)
        self.assertNotIn("Fixture.Analyzer", names)
        self.assertEqual(sum(1 for _, n, _ in loaded if n == "CsMap"), 1)
        # a load past the Resolving handler: our tool's own check at exit, then the launcher's
        rc, err, lines, run = oracle(self.tmp, root, tool=self.tool,
                                     extra=[("canary", f"loadfrom {os.path.realpath(root / 'App' / 'analyzers' / 'Fixture.Analyzer.dll')}")])
        self.assertEqual((rc, lines), (2, None), err[-3000:])
        self.assertIn("CsMap: loaded outside the load set: System.CommandLine\n", err)
        # the launcher's own check, on a loaded list our tool's check passed
        import launch
        real = launch.jailed

        def plant(root_, run_, *a, **k):
            p = real(root_, run_, *a, **k)
            with open(run_ / "loaded.tsv", "a") as f:
                f.write(f"loaded\tFixture.Analyzer\t{os.path.realpath(root / 'App' / 'analyzers' / 'Fixture.Analyzer.dll')}\n")
            return p
        with unittest.mock.patch.object(launch, "jailed", plant):
            rc, err, lines, run = oracle(self.tmp, root, extra=[])
        self.assertEqual((rc, lines), (2, None), err[-3000:])
        self.assertIn("launch.py: oracle: refusing a run that loaded 1 assembly(ies) outside the load set (C41): Fixture.Analyzer\n", err)

    def test_CS_S30_a_canary_socket_and_a_write_outside_the_run_are_refused(self):
        import socket
        with socket.socket() as srv:
            srv.bind(("127.0.0.1", 0))
            srv.listen(1)
            srv.settimeout(0.5)
            rc, err, lines, _ = self.canary(f"tcp 127.0.0.1:{srv.getsockname()[1]}")
            self.assertEqual((rc, lines), (1, None), err[-3000:])
            self.assertIn("CsMap: canary tcp refused: SocketException\n", err)
            with self.assertRaises(socket.timeout):
                srv.accept()
        target = self.tmp / "written"
        rc, err, lines, _ = self.canary(f"write {target}")
        self.assertEqual((rc, lines), (1, None), err[-3000:])
        self.assertIn("CsMap: canary write refused: UnauthorizedAccessException\n", err)
        self.assertFalse(target.exists())

    def test_CS_S95_a_read_outside_every_root_is_refused_and_a_stat_succeeds(self):
        secret = self.tmp / "secret.txt"
        secret.write_text("12345")
        rc, err, lines, _ = self.canary(f"read {secret}")
        self.assertEqual((rc, lines), (1, None), err[-3000:])
        self.assertIn("CsMap: canary read refused: UnauthorizedAccessException\n", err)
        self.assertNotIn("canary read 5", err)
        rc, err, lines, _ = self.canary(f"stat {secret}")
        self.assertEqual(rc, 0, err[-3000:])
        self.assertIn("CsMap: canary stat 5\n", err)

    def test_CS_S96b_a_canary_that_starts_bin_sh_is_refused_by_the_profile(self):
        marker = self.tmp / "run" / "marker"
        rc, err, lines, run = self.canary(f"sh {marker}")
        self.assertEqual((rc, lines), (1, None), err[-3000:])
        self.assertIn("CsMap: canary sh refused: Win32Exception\n", err)
        self.assertFalse((run / "marker").exists())


def shadow_manifest(run):
    """shadows/manifest.tsv -> ({view path: (shadow name, line count)}, {shadow name: [(line, col, end line, end col, kind)]})"""
    views, spans = {}, {}
    for f in (run / "shadows" / "manifest.tsv").read_text(encoding="utf-8").splitlines():
        r = f.split("\t")
        if r[0] == "view":
            views[r[2]] = (r[1], int(r[3]))
        else:
            spans.setdefault(r[1], []).append(tuple(int(x) for x in r[2:6]) + (r[6],))
    return views, spans


def forms_for_csharp(kind, role):
    """the site kinds a C# rule scores, as 03's `forms_for(…, "csharp")` states them (C89, C102):
    a method's calls; a property's or field's reads, and in WRITE_ROLES its writes; an event's
    reads and writes; a constructed type's or construct's calls and attribute uses; `handler` for
    an entrypoint class or method, `param` for a source class, method or attribute. recall.py's
    own arm is slice 5's, and S48 checks it there"""
    from tests.tools.test_lang_csharp import csharp
    WRITE_ROLES = csharp.WRITE_ROLES
    if kind == "method":
        out = {"call"}
    elif kind in ("property", "field"):
        out = {"ref"} | ({"write"} if role in WRITE_ROLES else set())
    elif kind == "event":
        out = {"ref", "write"}
    elif kind in ("class", "struct", "delegate", "attribute", "construct"):
        out = {"call", "attr"}
    else:
        out = set()
    if role == "entrypoint" and kind in ("class", "method"):
        out |= {"handler"}
    if role == "source" and kind in ("class", "method", "attribute"):
        out |= {"param"}
    return out


class OneSiteRule(Tmp):
    """S25 (C49 (d), C91, C92): the oracle's site lines equal the map's on every kind"""

    def test_CS_S25_the_oracles_site_lines_equal_the_maps_ruleid_lines_for_each_kind_in_and_out(self):
        from tests.tools import test_lang_csharp as lang
        lang.require_engine(self)
        require(self, sdk=SDK, tool=TOOL_, packs=PACKS_)
        root = self.tree("s25")
        target = root / "App" / "Kinds.cs"
        want, banned = set(), set()
        for i, text in enumerate(target.read_text().splitlines(), 1):
            m = re.search(r"//\s*(ruleid|ok):\s*(.+)$", text)
            if m:
                for rid in (x.strip() for x in m.group(2).split(",")):
                    (want if m.group(1) == "ruleid" else banned).add((rid, i + 1))
        repo = self.tmp / "repo"
        stem = lang.generate.build(FIX / "s25" / "s25.yaml", repo)
        docs = [r for f in sorted((repo / "rules" / stem).glob("*.yaml")) for r in lang.yaml.safe_load(f.read_text())["rules"]]
        api = {r["id"]: r["metadata"]["api"] for r in docs}
        self.assertEqual({rid for rid, _ in want | banned} - set(api), set())
        (repo / "every.yaml").write_text(lang.generate.dump_rules(docs))
        p = subprocess.run([lang.ENGINE, "scan", *lang.FLAGS, "--config", str(repo / "every.yaml"), str(target)],
                           capture_output=True, text=True, timeout=900)
        out = json.loads(p.stdout)
        self.assertEqual(out["errors"], [], p.stderr[-2000:])
        points = {(r["check_id"].rsplit(".", 1)[-1], r["start"]["line"]) for r in out["results"]}
        self.assertEqual(points, want, "the map's points against the fixture's ruleid lines")
        rc, err, lines, _ = oracle(self.tmp, root)
        self.assertEqual(rc, 0, err[-3000:])
        # each rule scores the sites of its kinds only, as 03's `forms_for(…, "csharp")` (C89, C104)
        kinds = {r["id"]: forms_for_csharp(r["metadata"]["symbol_kind"], r["metadata"]["role"]) for r in docs}
        by_api = {}
        for rid, a in api.items():
            by_api.setdefault(a, set()).add(rid)
        got = {(rid, x[2]) for x in sites(lines, "App/Kinds.cs") for rid in by_api.get(x[0], ()) if x[1] in kinds[rid]}
        self.assertEqual(got, want, "the oracle's sites against the fixture's ruleid lines")
        self.assertEqual(got & banned, set())


class Views(Tmp):
    """S21b, S39, S94: the oracle and the shadow writer on tests/csharp/oracle/views/"""

    def setUp(self):
        super().setUp()
        require(self, sdk=SDK, tool=TOOL_, packs=PACKS_)
        self.root = self.tree("views")
        rc, self.err, self.lines, self.run = oracle(self.tmp, self.root)
        self.assertEqual(rc, 0, self.err[-3000:])

    def test_CS_S21b_a_routable_components_route_parameters_are_param_sites_and_the_rest_extras(self):
        P = "Microsoft.AspNetCore.Components.ParameterAttribute"
        got = {x for x in sites(self.lines) if x[1] in ("handler", "param")}
        self.assertEqual({x for x in got if x[0].startswith("Microsoft.AspNetCore.Components.")},
                         {("Microsoft.AspNetCore.Components.ComponentBase", "handler", 1, "component"),
                          (P, "param", 5, "component"), (P, "param", 7, "component")})
        self.assertEqual(sites(self.lines, "App/Components/Child.razor"), {(P, "attr", 4)})
        extras = sorted(tuple(l.split("\t")[1:]) for l in self.lines if l.startswith("#extra\t"))
        self.assertEqual(extras, [(P, "App/Components/Item.razor", "6"), (P, "App/Components/Item.razor", "8")])

    def test_CS_S39_each_csharp_span_keeps_its_line_and_column_and_the_directives_are_counted(self):
        self.assertEqual(sites(self.lines, "App/Pages/Index.cshtml"), {
            ("System.IO.Directory.GetParent", "call", 5), ("System.Text.StringBuilder", "call", 6),
            ("System.Text.StringBuilder.Append", "call", 6), ("System.Text.Encodings.Web.TextEncoder.Encode", "call", 6),
            ("System.IO.Directory.Exists", "call", 8), ("System.IO.File.ReadAllText", "call", 11)})
        c = counts(self.lines)
        self.assertEqual((c.get(("viewimports-skipped", "App/Pages/Index.cshtml")), c.get(("line-remap", "App/Pages/Index.cshtml"))), (1, 1))
        # a view's own `#pragma` inside `@functions` does not end its mapping, and an `@using (…)`
        # statement is C#, not the `@using` directive (BTCPay StoreSelector/Default.cshtml)
        self.assertEqual(sites(self.lines, "App/Views/Home/Pragma.cshtml"), {
            ("System.IO.File.ReadAllText", "call", 6), ("System.IO.File.OpenRead", "call", 10)})
        # every view site in a span (C90), but the 4 of Shapes.cshtml:17's `Context.Request.Query["x"]`
        # (Context, Request, Query, the indexer): its discard has no room (`@Model.Name @Context…`),
        # so it is blanked, though `Model.Name` keeps a recorded span on the line
        self.assertEqual({k: n for k, n in c.items() if k[0] == "shadow-unreached"},
                         {("shadow-unreached", "App/Views/Home/Shapes.cshtml"): 4})
        self.assertEqual({x[2] for x in sites(self.lines, "App/Views/Home/Shapes.cshtml")
                          if x[0] == "Microsoft.AspNetCore.Http.HttpRequest.Query"}, {17, 20, 23})
        views, spans = shadow_manifest(self.run)
        listed = [f for f in corpus_files(self.root) if f.endswith((".cshtml", ".razor")) and not f.endswith("/_ViewImports.cshtml")]
        self.assertEqual(sorted(views), listed)
        self.assertEqual(sorted(n for n, _ in views.values()), sorted(f"{i}.cs" for i in range(len(listed))))
        for view, (name, count) in views.items():
            with self.subTest(view):
                vlines = (self.root / view).read_text(encoding="utf-8").split("\n")
                slines = (self.run / "shadows" / name).read_text(encoding="utf-8").split("\n")
                self.assertEqual(count, len(vlines) - (vlines[-1] == ""))
                covered = {}
                for line, col, end_line, end_col, kind in spans.get(name, []):
                    self.assertEqual(line, end_line)
                    covered.setdefault(line, set()).update(range(col, end_col))
                    if kind == "code":           # a C# span: the view's own text at its own line and column
                        self.assertEqual(slines[line - 1][col - 1:end_col - 1], vlines[line - 1][col - 1:end_col - 1])
                for i, text in enumerate(slines[:count], 1):
                    stray = [j for j, ch in enumerate(text, 1) if not ch.isspace() and j not in covered.get(i, ())]
                    self.assertEqual(stray, [], f"{name}:{i} holds text outside every recorded span")
        index = views["App/Pages/Index.cshtml"][0]
        shadow = (self.run / "shadows" / index).read_text(encoding="utf-8").split("\n")
        self.assertEqual(shadow[4][5:36], "Directory.GetParent(Model.Name)")
        self.assertTrue(shadow[0].startswith("using System.IO; using System.Text;"), shadow[0])
        self.assertNotIn("Caf", "".join(shadow))
        self.assertEqual("".join(shadow[12:17]).strip(), "")           # the #line 900 block: no shadow text
        self.assertEqual(self.lines[1], "#shadows\t" + hashlib.sha256((self.run / "shadows" / "manifest.tsv").read_bytes()).hexdigest())

    def test_CS_S39c_the_real_writers_shadows_give_the_forms_points_of_s16_and_s21a(self):
        from tests.tools import test_lang_csharp as lang
        lang.require_engine(self)
        views, spans = shadow_manifest(self.run)
        names = {name: view for view, (name, _) in views.items()}
        # every point lands in a recorded span of its shadow (feed maps it to the view, C42). The
        # shadows are listed one by one, as SCAN_FILES does: the run directory is under the
        # gitignored scan-results/, so a directory target scans nothing
        shadows = sorted(str(x) for x in (self.run / "shadows").glob("*.cs"))
        hits = []
        for map_name in ("s16.yaml", "s21a.yaml"):
            with tempfile.TemporaryDirectory(dir=lang.SCRATCH) as d:
                repo = pathlib.Path(d)
                stem = lang.generate.build(lang.MAPS / map_name, repo)
                rules = repo / "every.yaml"
                rules.write_text(lang.generate.dump_rules([r for f in sorted((repo / "rules" / stem).glob("*.yaml"))
                                                           for r in lang.yaml.safe_load(f.read_text())["rules"]]))
                p = subprocess.run([lang.ENGINE, "scan", *lang.FLAGS, "--config", str(rules), *shadows],
                                   capture_output=True, text=True, timeout=900)
            out = json.loads(p.stdout)
            self.assertEqual(out["errors"], [], p.stderr[-2000:])
            for r in out["results"]:
                name = pathlib.Path(r["path"]).name
                line, col = r["start"]["line"], r["start"]["col"]
                self.assertTrue(any(l == line and c <= col < e for l, c, _, e, _ in spans.get(name, [])), (name, line, col))
                hits.append((names[name], line, r["check_id"].rsplit("--", 1)[1]))
        Q, R = "Microsoft-AspNetCore-Http-HttpRequest-Query", "Microsoft-AspNetCore-Http-HttpContext-Request"
        P = "Microsoft-AspNetCore-Components-ParameterAttribute"
        self.assertEqual(sorted(set(hits)), sorted({
            ("App/Components/Item.razor", 5, P), ("App/Components/Item.razor", 6, P), ("App/Components/Item.razor", 7, P),
            ("App/Components/Item.razor", 8, P),
            ("App/Views/Home/Index.cshtml", 2, Q), ("App/Views/Home/Index.cshtml", 2, R),
            ("App/Views/Home/Index.cshtml", 4, Q), ("App/Views/Home/Index.cshtml", 4, R),
            ("App/Views/Home/Tags.cshtml", 2, Q), ("App/Views/Home/Tags.cshtml", 2, R),
            # lines 20 and 23 after a trailing comment (18's `@(Model.Name // c`, 21's `asp-for="… // c`):
            # their own statements, not joined to a discard whose `;` the comment swallowed (security
            # LOW 7); line 17's read is blanked (Views.test_CS_S39)
            ("App/Views/Home/Shapes.cshtml", 20, Q), ("App/Views/Home/Shapes.cshtml", 20, R),
            ("App/Views/Home/Shapes.cshtml", 23, Q), ("App/Views/Home/Shapes.cshtml", 23, R)}))
        # the oracle's own sites on the same lines (the TSV the map is scored against)
        self.assertEqual({x[2] for x in sites(self.lines, "App/Views/Home/Index.cshtml")
                          if x[0] in ("Microsoft.AspNetCore.Http.HttpRequest.Query", "Microsoft.AspNetCore.Http.HttpContext.Request")},
                         {2, 4})

    def test_CS_S94_the_generators_resource_probe_is_refused_and_nothing_else_loads(self):
        self.assertIn("CsMap: refused-load Microsoft.CodeAnalysis.Razor.Compiler.resources en\n", self.err)
        loaded = [l.split("\t") for l in (self.run / "loaded.tsv").read_text().splitlines()]
        self.assertFalse([n for _, n, _ in loaded if n.endswith(".resources")])
        self.assertIn("Microsoft.CodeAnalysis.Razor.Compiler", {n for _, n, _ in loaded})


if __name__ == "__main__":
    unittest.main()