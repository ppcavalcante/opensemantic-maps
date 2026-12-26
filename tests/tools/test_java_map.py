"""
tools/oracle/java/JavaMap.java: surface mode (java-map T1-T6) and oracle mode
(T7-T14, T36b, T37, T40, T45) on the fixture corpora under tests/java/oracle/.

Every run goes through the pinned JDK at the Makefile's JAVA_HOME, with the
C41 environment (PATH=/usr/bin:/bin, HOME, TMPDIR, LANG=C.UTF-8 only) and an
empty scratch directory as the launcher class path. The tests skip when that
JDK is absent; JAVA_REQUIRED=1 (make java-test) makes its absence an error.
"""
import concurrent.futures, json, os, pathlib, re, shutil, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
try:
    import yaml  # noqa: F401
    HAVE_YAML = True
except ImportError:
    HAVE_YAML = False
# These tests import build/ or tools/ code that needs PyYAML; .venv-oracle (make oracle-test)
# has none and must not get it (C41). make unit runs them with the repo's .venv (release C74).
needs_yaml = unittest.skipUnless(HAVE_YAML, "needs PyYAML: runs under make unit (.venv)")
JAVAMAP = ROOT / "tools/oracle/java/JavaMap.java"
ADD_EXPORTS = "jdk.compiler/com.sun.tools.javac.code=ALL-UNNAMED"
JVM_FLAGS = ("-Xmx4g", "-Xss8m", "-XX:+ExitOnOutOfMemoryError")

sys.path.insert(0, str(ROOT / "tests/tools"))
from bindings_check import sidecar_problems, tree  # noqa: E402


def pinned_java_home():
    """the Makefile's `JAVA_HOME :=` value, or None"""
    m = re.search(r"^JAVA_HOME := (\S+)\s*$", (ROOT / "Makefile").read_text(), re.M)
    return pathlib.Path(m.group(1)) if m else None


JAVA_HOME = pinned_java_home()
HAVE_JDK = JAVA_HOME is not None and (JAVA_HOME / "bin" / "java").is_file()
if not HAVE_JDK and os.environ.get("JAVA_REQUIRED"):
    raise RuntimeError(f"JAVA_REQUIRED=1 and the pinned JDK is absent: {JAVA_HOME}")
needs_jdk = unittest.skipUnless(HAVE_JDK, "needs the pinned JDK at the Makefile's JAVA_HOME")


def scrubbed_env(**extra):
    """the C41 allowlist, plus `extra`"""
    env = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"}
    for k in ("HOME", "TMPDIR"):
        if k in os.environ:
            env[k] = os.environ[k]
    env.update(extra)
    return env


def run_javamap(*args, env=None, timeout=900):
    """JavaMap.java <args> as a C41 caller runs it -> CompletedProcess (text)"""
    with tempfile.TemporaryDirectory() as empty:
        return subprocess.run(
            [str(JAVA_HOME / "bin" / "java"), *JVM_FLAGS, "--class-path", empty,
             "--add-exports", ADD_EXPORTS, str(JAVAMAP), *args],
            env=env if env is not None else scrubbed_env(), cwd=empty,
            capture_output=True, text=True, timeout=timeout)


def parse(text):
    """surface-mode stdout -> (fingerprint fields, {package: module}, {id: row}),
    a row being (kind, package, module, {detail key: value, flag: True})"""
    lines = text.splitlines()
    fp = lines[0].split("\t")
    packages, rows = {}, {}
    for line in lines[1:]:
        f = line.split("\t")
        if f[0] == "#package":
            packages[f[1]] = f[2]
            continue
        sid, kind, pkg, mod, detail = f
        fields = {}
        if detail != "-":
            for d in detail.split(";"):
                k, eq, v = d.partition("=")
                fields[k] = v if eq else True
        rows[sid] = (kind, pkg, mod, fields)
    return fp, packages, rows


RELEASES = (8, 14, 25, 27)
_OUT = {}


def setUpModule():
    if not HAVE_JDK:
        return
    with concurrent.futures.ThreadPoolExecutor(len(RELEASES)) as ex:
        runs = dict(zip(RELEASES, ex.map(lambda n: run_javamap("surface", "--release", str(n)), RELEASES)))
    _OUT.update(runs)


def release(n):
    p = _OUT[n]
    if p.returncode != 0:
        raise AssertionError(f"surface --release {n} exited {p.returncode}: {p.stderr.strip()[-500:]}")
    return parse(p.stdout)


@needs_jdk
class Surface(unittest.TestCase):

    def test_T1_public_names_of_releases_8_and_27(self):
        _, _, r8 = release(8)
        _, _, r27 = release(27)
        self.assertEqual(r27["java.io.FileInputStream"],
                         ("class", "java.io", "java.base", {"bases": "java.io.InputStream"}))
        self.assertEqual(r8["java.io.FileInputStream"],
                         ("class", "java.io", "-", {"bases": "java.io.InputStream"}))
        for rows in (r8, r27):
            kind, pkg, _, fields = rows["java.lang.Runtime.exec"]
            self.assertEqual((kind, pkg, fields.get("returns")), ("method", "java.lang", "java.lang.Process"))
            kind, pkg, _, fields = rows["java.lang.System.out"]
            self.assertEqual((kind, pkg, fields.get("type"), fields.get("static")),
                             ("field", "java.lang", "java.io.PrintStream", True))
            self.assertNotIn("java.lang.Integer.MAX_VALUE", rows)
        self.assertEqual(r8["javax.xml.bind.JAXBContext"][0], "class")
        self.assertNotIn("javax.xml.bind.JAXBContext", r27)

    def test_T1_static_only_when_every_overload_is_static_else_static_mixed(self):
        _, _, r27 = release(27)

        def flags(i):
            return {k for k, v in r27[i][3].items() if v is True}
        # C66: Integer.toString() is an instance method, toString(int) static
        self.assertEqual(flags("java.lang.Integer.toString") & {"static", "static-mixed"}, {"static-mixed"})
        self.assertEqual(flags("java.lang.reflect.AccessibleObject.setAccessible") & {"static", "static-mixed"},
                         {"static-mixed"})
        self.assertEqual(flags("java.lang.System.getProperty") & {"static", "static-mixed"}, {"static"})
        self.assertEqual(flags("java.lang.System.in") & {"static", "static-mixed"}, {"static"})
        self.assertEqual(flags("java.lang.Runtime.exec") & {"static", "static-mixed"}, set())
        # a merged field+method row (C68): neither the field nor the method is static
        self.assertEqual(flags("java.io.ByteArrayInputStream.mark") & {"static", "static-mixed"}, set())

    def test_T2_members_of_a_non_public_class_are_listed_under_its_public_heirs(self):
        _, _, r27 = release(27)
        kind, pkg, _, fields = r27["java.lang.StringBuilder.length"]
        self.assertEqual((kind, pkg, fields.get("inherited"), fields.get("returns")),
                         ("method", "java.lang", True, "int"))
        self.assertTrue(r27["java.lang.StringBuffer.chars"][3].get("inherited"))
        self.assertEqual([i for i in r27 if i.startswith("java.lang.AbstractStringBuilder")], [])
        # a declared member is not flagged
        self.assertNotIn("inherited", r27["java.lang.StringBuilder.append"][3])

    def test_T3_canonical_ids_and_enum_constants(self):
        _, _, r27 = release(27)
        self.assertEqual(r27["java.lang.Thread.State"][:2], ("enum", "java.lang"))
        self.assertEqual(r27["java.lang.Thread.State.NEW"][:2], ("enum-constant", "java.lang"))
        self.assertEqual(r27["java.util.Map.Entry.getKey"][:2], ("method", "java.util"))
        self.assertEqual(r27["java.nio.file.StandardOpenOption.APPEND"][0], "enum-constant")
        for n in RELEASES:
            _, _, rows = release(n)
            self.assertEqual([i for i in rows if "$" in i], [], f"release {n}")

    def test_T4_admitted_modules(self):
        tools = {"jdk.compiler", "jdk.javadoc", "jdk.jshell", "jdk.jdi", "jdk.attach", "jdk.jconsole"}
        for n in (14, 27):
            _, packages, rows = release(n)
            self.assertEqual(sorted(p for p, m in packages.items() if m in tools), [], f"release {n}")
            self.assertEqual(sorted({r[2] for r in rows.values()} & tools), [], f"release {n}")
            for p in ("com.sun.source.tree", "com.sun.jdi", "jdk.jshell", "com.sun.jarsigner"):
                self.assertNotIn(p, packages, f"release {n}")
            self.assertEqual([i for i in rows if i.startswith("com.sun.jarsigner.")], [], f"release {n}")
            self.assertEqual(packages["jdk.security.jarsigner"], "jdk.jartool")
            self.assertEqual(packages["sun.misc"], "jdk.unsupported")
            self.assertEqual(packages["javax.smartcardio"], "java.smartcardio")
            self.assertIn("jdk.security.jarsigner.JarSigner", rows)

    def test_T5_preview_and_removal_flags(self):
        _, _, r14 = release(14)
        _, _, r25 = release(25)
        _, _, r27 = release(27)
        self.assertIs(r14["java.lang.String.formatted"][3].get("preview"), True)
        self.assertNotIn("preview", r27["java.lang.String.formatted"][3])
        self.assertIs(r25["java.lang.Thread.stop"][3].get("removal"), True)
        self.assertNotIn("removal", r25["java.lang.Thread.start"][3])


@needs_jdk
class Environment(unittest.TestCase):

    def test_T6_a_set_java_environment_variable_stops_the_program(self):
        with tempfile.TemporaryDirectory() as empty:
            cases = {"JAVA_TOOL_OPTIONS": "-Dx=1", "JDK_JAVA_OPTIONS": "-Dx=1", "_JAVA_OPTIONS": "-Dx=1",
                     "CLASSPATH": empty, "JDK_JAVAC_OPTIONS": "-nowarn"}
            args = [(var, val, mode) for var, val in cases.items()
                    for mode in (("surface", "--release", "27"), ("oracle",))]
            with concurrent.futures.ThreadPoolExecutor(4) as ex:
                runs = list(ex.map(lambda a: run_javamap(*a[2], env=scrubbed_env(**{a[0]: a[1]})), args))
        for (var, _, mode), p in zip(args, runs):
            with self.subTest(var=var, mode=mode[0]):
                self.assertEqual((p.returncode, p.stdout), (3, ""), p.stderr[-300:])


FIXTURES = ROOT / "tests/java/oracle"
SURFACE = ROOT / "coverage/java-api-surface.txt"


def jdk_line():
    """the `#jdk` line the oracle must print for the committed surface"""
    import sys
    sys.path.insert(0, str(ROOT / "build"))
    from lang.java import surface_fingerprint
    return f"#jdk\t{surface_fingerprint(SURFACE)}\t-\t0\n"


class Oracle:
    """one `JavaMap.java oracle` run -> code, stdout, stderr, and the spans and
    shapes files (None when absent), with `.tmp` leftovers listed"""

    def __init__(self, root, files, classpath="", jars=None, surface=SURFACE, env=None, extra=()):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            lst = d / "files.txt"
            lst.write_text("".join(f + "\n" for f in files))
            jars_dir = jars if jars is not None else d / "jars"
            (d / "jars").mkdir()
            spans, shapes = d / "out.spans", d / "out.shapes"
            p = run_javamap("oracle", "--root", str(root), "--files", str(lst), "--classpath", classpath,
                            "--jars", str(jars_dir), "--surface", str(surface),
                            "--spans", str(spans), "--shapes", str(shapes), *extra, env=env)
            self.code, self.out, self.err = p.returncode, p.stdout, p.stderr
            self.spans = spans.read_text() if spans.exists() else None
            self.shapes = shapes.read_text() if shapes.exists() else None
            self.tmp = sorted(x.name for x in d.iterdir() if x.name.endswith(".tmp"))

    def lines(self):
        return self.out.splitlines()

    def sites(self):
        """the non-`#` lines"""
        return [l for l in self.lines() if not l.startswith("#")]


def expected(path, *extra):
    """a committed expected TSV plus `extra` lines, in the oracle's sorted order"""
    return "".join(sorted(path.read_text().splitlines(keepends=True) + list(extra)))


@needs_jdk
class OracleBindings(unittest.TestCase):

    def test_project_call_bindings_keep_utf8_spans_and_skip_synthetic_calls(self):
        files = {
            "src/p/Calls.java": (
                "package p;\nclass Calls {\n"
                "    String route(String input) {\n"
                '        String marker = "éλ😀";\n'
                "        return Support.choose(input);\n    }\n}\n"
            ),
            "src/p/Support.java": (
                "// UTF-8 before declaration: éλ😀\npackage p;\nclass Support {\n"
                "    static String choose(String input) {\n"
                '        String suffix = System.getProperty("fixture.suffix", "");\n'
                "        return input + suffix;\n    }\n}\n"
            ),
        }
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            root, bindings = d / "corpus", d / "bindings.json"
            for name, text in files.items():
                file = root / name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(text.encode("utf-8"))
            result = Oracle(root, sorted(files), extra=("--bindings", str(bindings)))
            self.assertEqual(result.code, 0, result.err)
            self.assertEqual(result.err, "")
            payload = json.loads(bindings.read_text())

        def source(span):
            return files[span["file"]].encode("utf-8")[span["start"]:span["end"]].decode("utf-8")

        self.assertEqual((payload["schemaVersion"], payload["language"]), (1, "java"))
        # There are two written calls; implicit constructor super() calls have no source.
        self.assertEqual(len(payload["frames"]), 2)
        project = next(frame for frame in payload["frames"] if frame["target"] is not None)
        self.assertEqual(project["dispatch"], "static-declaration")
        self.assertEqual(project["target"]["name"], "p.Support.choose")
        self.assertEqual(source(project["call"]), "Support.choose(input)")
        self.assertEqual(source(project["arguments"][0]["source"]), "input")
        self.assertEqual(source(project["target"]["parameters"][0]["source"]), "String input")
        self.assertEqual(source(project["target"]["source"]),
                         'static String choose(String input) {\n'
                         '        String suffix = System.getProperty("fixture.suffix", "");\n'
                         '        return input + suffix;\n    }')
        external = next(frame for frame in payload["frames"] if frame["target"] is None)
        self.assertEqual(source(external["call"]), 'System.getProperty("fixture.suffix", "")')


# One file with one call to a project method, one JDK call (a shapes row) and a
# @SuppressFBWarnings (a spans row); UTF-8 before the call.
BINDINGS_JAVA = ("package p;\n\nclass Calls {\n"
                 "    @interface SuppressFBWarnings { String[] value(); }\n\n"
                 "    // héllo: UTF-8 before the call\n"
                 '    @SuppressFBWarnings("DMI_HARDCODED_ABSOLUTE_FILENAME")\n'
                 '    static String greet(String name) { return "héllo " + name; }\n\n'
                 '    String route() { return greet(System.getProperty("k", "wörld")); }\n}\n')


@needs_jdk
class OracleBindingOutputs(unittest.TestCase):
    """BIND-5 (release C38): standard output and the --spans and --shapes files are
    byte-identical with and without --bindings. BIND-6 (C54): a link planted at a side file's
    <path>.tmp is refused, the canary it aims at is unchanged, and nothing is left. Each lists
    what a run created"""

    def run_oracle(self, root, out, name, *extra):
        """one oracle run on root's src/p/Calls.java, its side files <out>/<name>.spans and .shapes,
        as a C41 caller runs it, bytes kept -> CompletedProcess"""
        lst = root.parent / "files.txt"
        lst.write_text("src/p/Calls.java\n")
        jars = root.parent / "jars"
        jars.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory() as empty:
            return subprocess.run(
                [str(JAVA_HOME / "bin" / "java"), *JVM_FLAGS, "--class-path", empty, "--add-exports", ADD_EXPORTS,
                 str(JAVAMAP), "oracle", "--root", str(root), "--files", str(lst), "--classpath", "",
                 "--jars", str(jars), "--surface", str(SURFACE),
                 "--spans", str(out / f"{name}.spans"), "--shapes", str(out / f"{name}.shapes"), *extra],
                env=scrubbed_env(), cwd=empty, capture_output=True, timeout=900)

    def fixture(self, d):
        root, out = d / "corpus", d / "out"
        (root / "src/p").mkdir(parents=True)
        out.mkdir()
        (root / "src/p/Calls.java").write_bytes(BINDINGS_JAVA.encode("utf-8"))
        return root, out

    def test_BIND_5_stdout_spans_and_shapes_unchanged_and_the_sidecar_binds_the_project_call(self):
        with tempfile.TemporaryDirectory() as d:
            root, out = self.fixture(pathlib.Path(d))
            before = tree(root)
            plain = self.run_oracle(root, out, "plain")
            self.assertEqual(plain.returncode, 0, plain.stderr)
            self.assertEqual((tree(root), tree(out)), (before, ["plain.shapes", "plain.spans"]))
            self.assertIn(b"java.lang.System.getProperty\tcall\tsrc/p/Calls.java\t10\n", plain.stdout)
            spans, shapes = (out / "plain.spans").read_bytes(), (out / "plain.shapes").read_bytes()
            self.assertIn(b"DMI_HARDCODED_ABSOLUTE_FILENAME", spans)
            self.assertIn(b"java.lang.System.getProperty", shapes)
            with_flag = self.run_oracle(root, out, "flag", "--bindings", str(out / "bindings.json"))
            self.assertEqual(with_flag.returncode, 0, with_flag.stderr)
            self.assertEqual(with_flag.stdout, plain.stdout)
            self.assertEqual(((out / "flag.spans").read_bytes(), (out / "flag.shapes").read_bytes()), (spans, shapes))
            self.assertEqual((tree(root), tree(out)), (before, ["bindings.json", "flag.shapes", "flag.spans",
                                                                "plain.shapes", "plain.spans"]))
            self.assertEqual(sidecar_problems(out / "bindings.json", "java", root), [])
            doc = json.loads((out / "bindings.json").read_text(encoding="utf-8"))
        text = BINDINGS_JAVA.encode("utf-8")

        def source(span):
            self.assertEqual(span["file"], "src/p/Calls.java")
            return text[span["start"]:span["end"]].decode("utf-8")

        bound = [f for f in doc["frames"] if f["dispatch"] == "static-declaration"]
        self.assertEqual(len(bound), 1, doc["frames"])
        self.assertEqual(bound[0]["target"]["name"], "p.Calls.greet")
        self.assertEqual(source(bound[0]["call"]), 'greet(System.getProperty("k", "wörld"))')
        self.assertEqual(source(bound[0]["arguments"][0]["source"]), 'System.getProperty("k", "wörld")')
        self.assertEqual(source(bound[0]["target"]["parameters"][0]["source"]), "String name")

    def test_BIND_6_a_link_at_a_side_files_tmp_is_refused_and_nothing_is_left(self):
        for side in ("bindings.json", "run.spans", "run.shapes"):
            with self.subTest(side=side), tempfile.TemporaryDirectory() as d:
                d = pathlib.Path(d)
                root, out = self.fixture(d)
                marker = "bindings-canary-" + os.urandom(8).hex()
                canary = d / "canary.txt"
                canary.write_text(marker + "\n")
                (out / f"{side}.tmp").symlink_to(canary)
                p = self.run_oracle(root, out, "run", "--bindings", str(out / "bindings.json"))
                self.assertEqual((p.returncode, p.stdout), (1, b""), p.stderr)
                self.assertEqual(canary.read_text(), marker + "\n")
                self.assertFalse(canary.is_symlink())
                self.assertEqual(tree(out), [])


@needs_jdk
class OracleSites(unittest.TestCase):

    @needs_yaml
    def test_T7_ids_and_forms_on_the_basic_fixture(self):
        o = Oracle(FIXTURES / "basic", ["src/p/T.java"])
        self.assertEqual(o.code, 0, o.err[-500:])
        self.assertEqual(o.out, expected(FIXTURES / "basic/expected.tsv", jdk_line()))
        self.assertEqual(o.err, "")
        # a #count row per use: two array lengths on one line are two rows
        a = Oracle(FIXTURES / "basic", ["src/p/Arr.java"])
        self.assertEqual(a.code, 0, a.err[-500:])
        self.assertEqual([l for l in a.lines() if l.startswith("#count")], ["#count\tarray-member\tsrc/p/Arr.java\t4"] * 2)

    def test_T8_a_member_of_a_non_public_class_takes_its_public_heir(self):
        o = Oracle(FIXTURES / "basic", ["src/p/Sb.java"])
        self.assertEqual(o.code, 0, o.err[-500:])
        self.assertEqual(o.sites(), ["java.lang.StringBuilder.length\tcall\tsrc/p/Sb.java\t5"])


ERRORS = ["src/q/Base.java", "src/q/Broken.java", "src/q/Child.java", "src/q/Excl.java", "src/q/Unres.java"]
JAVAC_TEXT = ("org.missing", "undefinedMethod", "doesnt", "cannot find", "compiler.", "error:", "Lib")


@needs_jdk
class OracleErrors(unittest.TestCase):

    @needs_yaml
    def test_T9_error_files_erroneous_supertypes_and_the_fixed_options(self):
        o = Oracle(FIXTURES / "errors", ERRORS)
        self.assertEqual(o.code, 0, o.err[-500:])
        self.assertEqual(o.out, expected(FIXTURES / "errors/expected.tsv", jdk_line()))
        for text in JAVAC_TEXT:
            self.assertNotIn(text, o.err)
        # past javac's default 100-error cap every error is still reported (C62): a
        # file whose only error leaves no erroneous tree (an @Override that overrides
        # nothing) is an error file, with no #file line and no site
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d, "corpus")
            shutil.copytree(FIXTURES / "errors", root)
            gen = [f"src/gen/G{i}.java" for i in range(100)]
            (root / "src/gen").mkdir()
            for i, g in enumerate(gen):
                (root / g).write_text(f"package gen;\nimport org.missing.M{i};\nclass G{i} {{}}\n")
            (root / "src/q/Ov.java").write_text(
                "package q;\n\nclass Ov {\n"
                "    @Override public String notAnOverride() { return System.getProperty(\"x\"); }\n}\n")
            o = Oracle(root, gen + ERRORS + ["src/q/Ov.java"])
        self.assertEqual(o.code, 0, o.err[-500:])
        self.assertEqual([l for l in o.lines() if "Ov.java" in l], ["#count\terror-file\tsrc/q/Ov.java\t4"])
        self.assertEqual(sum(1 for l in o.lines() if l.startswith("#count\terror-file\tsrc/gen/")), 100)
        self.assertEqual([l for l in o.lines() if "gen/" in l and not l.startswith("#count\terror-file")], [])
        self.assertEqual([l for l in o.lines() if "/q/" in l and "Ov.java" not in l],
                         [l for l in expected(FIXTURES / "errors/expected.tsv").splitlines()])
        for text in JAVAC_TEXT:
            self.assertNotIn(text, o.err)
        # the fixed option list (C16), observable without compiling
        cp = "/nonexistent/a.jar:/nonexistent/b.jar"
        p = run_javamap("oracle", "--print-options", "--classpath", cp)
        self.assertEqual(p.returncode, 0, p.stderr[-300:])
        opts = p.stdout.splitlines()
        self.assertEqual(opts[:4] + opts[5:6] + opts[7:], ["--release", "27", "-proc:none", "-processorpath", "-sourcepath",
                                                            "-implicit:none", "-encoding", "UTF-8",
                                                            "-Xmaxerrs", "2147483647", "-cp", cp])
        self.assertEqual(len(opts), 14)
        for empty in (opts[4], opts[6]):
            self.assertTrue(pathlib.Path(empty).is_absolute(), empty)


def write_jar(path, manifest=None, manifest_name="META-INF/MANIFEST.MF"):
    """a jar (zip) holding one class-less entry and, when given, a manifest"""
    import zipfile
    path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(path, "w") as z:
        if manifest is not None:
            z.writestr(manifest_name, manifest)
        z.writestr("x/Empty.txt", "")
    return path


@needs_jdk
class OracleClasspath(unittest.TestCase):

    def test_T45_classpath_entries_are_refused_before_javac(self):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d).resolve()
            root = d / "corpus"
            shutil.copytree(FIXTURES / "basic", root)
            jars = d / "jars"
            ok = write_jar(jars / "ok.jar", "Manifest-Version: 1.0\r\n\r\n")
            outside = write_jar(d / "elsewhere/out.jar")
            in_root = write_jar(root / "lib/in.jar")
            cp_lower = write_jar(jars / "cp-lower.jar", "Manifest-Version: 1.0\r\nclass-path: ../evil/\r\n\r\n")
            cp_name = write_jar(jars / "cp-name.jar", "Manifest-Version: 1.0\r\nClass-Path: evil.jar\r\n\r\n",
                                manifest_name="meta-inf/manifest.mf")
            (jars / "dir.jar").mkdir()
            cases = {"outside --jars": (str(outside), jars, "1 is not under --jars"),
                     "under --root": (str(in_root), root / "lib", "1 is under --root"),
                     "manifest class-path": (f"{ok}:{cp_lower}", jars, "2 has a manifest Class-Path"),
                     "lowercase manifest name": (str(cp_name), jars, "1 has a manifest Class-Path"),
                     "relative": ("jars/ok.jar", jars, "1 is relative"),
                     "empty segment": (f"{ok}:", jars, "2 is relative"),
                     "not a regular file": (str(jars / "dir.jar"), jars, "1 is not a regular file")}
            clean = Oracle(root, ["src/p/Sb.java"], classpath=str(ok), jars=jars)
            self.assertEqual(clean.code, 0, clean.err[-300:])
            for name, (cp, jar_dir, why) in cases.items():
                with self.subTest(case=name):
                    o = Oracle(root, ["src/p/Sb.java"], classpath=cp, jars=jar_dir)
                    self.assertEqual((o.code, o.out), (1, ""), o.err[-300:])
                    self.assertEqual(o.err, f"JavaMap: classpath entry {why}\n")
                    self.assertEqual((o.spans, o.shapes, o.tmp), (None, None, []))


JAVA_ENV = ("JAVA_TOOL_OPTIONS", "JDK_JAVA_OPTIONS", "_JAVA_OPTIONS", "CLASSPATH", "JDK_JAVAC_OPTIONS")


def jdk_tool(*argv, cwd=None):
    """run a pinned-JDK tool (javac, jar) with no Java environment variable set"""
    env = {k: v for k, v in os.environ.items() if k not in JAVA_ENV}
    subprocess.run(argv, env=env, cwd=cwd, check=True, capture_output=True)


def build_jar(src_dir, jar, work, marker=None):
    """compile every .java under src_dir (with @MARKER@ replaced) and pack the
    classes, plus src_dir's META-INF, into `jar`"""
    src, cls = work / "src", work / "cls"
    src.mkdir(parents=True)
    cls.mkdir()
    for f in src_dir.glob("*.java"):
        text = f.read_text()
        (src / f.name).write_text(text.replace("@MARKER@", str(marker)) if marker else text)
    jdk_tool(str(JAVA_HOME / "bin/javac"), "-d", str(cls), *map(str, sorted(src.glob("*.java"))))
    if (src_dir / "META-INF").is_dir():
        shutil.copytree(src_dir / "META-INF", cls / "META-INF")
    jdk_tool(str(JAVA_HOME / "bin/jar"), "--create", "--file", str(jar), "-C", str(cls), ".")
    return jar


@needs_jdk
class OracleCanaries(unittest.TestCase):

    def test_T10_no_processor_or_plugin_from_the_classpath_runs(self):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d).resolve()
            marker = d / "marker"
            markers = [pathlib.Path(f"{marker}.processor"), pathlib.Path(f"{marker}.plugin")]
            jars = d / "jars"
            jars.mkdir()
            jar = build_jar(FIXTURES / "tj1/canary", jars / "canary.jar", d / "build", marker)
            corpus = FIXTURES / "tj1/tree"
            # positive controls: an unguarded javac starts the auto-start plugin, and
            # with processing on (off by default since JDK 23) the processor too
            javac = str(JAVA_HOME / "bin/javac")
            jdk_tool(javac, "-cp", str(jar), "-d", str(d / "out1"), str(corpus / "src/X.java"))
            self.assertEqual([m.exists() for m in markers], [False, True])
            jdk_tool(javac, "-proc:full", "-cp", str(jar), "-d", str(d / "out2"), str(corpus / "src/X.java"))
            self.assertEqual([m.exists() for m in markers], [True, True])
            for m in markers:
                m.unlink()
            guarded = Oracle(corpus, ["src/X.java"], classpath=str(jar), jars=jars)
            self.assertEqual(guarded.code, 0, guarded.err[-500:])
            self.assertEqual([m.exists() for m in markers], [False, False])
            plain = Oracle(corpus, ["src/X.java"])
            self.assertEqual(plain.code, 0, plain.err[-500:])
            self.assertEqual(guarded.out, plain.out)
            self.assertIn("java.lang.System.getProperty\tcall\tsrc/X.java\t4", guarded.lines())

    def test_T11_a_corpus_or_jar_class_posing_as_the_jdk_is_no_jdk_element(self):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d).resolve()
            jars = d / "jars"
            jars.mkdir()
            # the jar holds java/util/Canary.java, a source, and a compiled
            # javax/annotation/CheckForNull.class
            classes = d / "classes"
            jdk_tool(str(JAVA_HOME / "bin/javac"), "-d", str(classes),
                     str(FIXTURES / "tj4/jarclasses/javax/annotation/CheckForNull.java"))
            jar = jars / "canary.jar"
            jdk_tool(str(JAVA_HOME / "bin/jar"), "--create", "--file", str(jar), "-C", str(FIXTURES / "tj4/jar"), ".",
                     "-C", str(classes), ".")
            files = ["com/sun/net/httpserver/HttpServer.java", "javax/annotation/Nonnull.java", "module-info.java",
                     "p/Clean.java", "p/UseCanary.java", "p/UseNonnull.java", "p/UseServer.java"]
            o = Oracle(FIXTURES / "tj4/tree", files, classpath=str(jar), jars=jars)
        self.assertEqual(o.code, 0, o.err[-500:])
        self.assertEqual([l for l in o.lines() if "module-info" in l], ["#count\tmodule-info\tmodule-info.java\t1"])
        self.assertEqual([l for l in o.sites() if "httpserver" in l or "anary" in l or "javax.annotation" in l], [])
        # the users of the JDK-like corpus and jar classes are clean files: their
        # sites would print if JDK origin were judged by package name
        for f in ("javax/annotation/Nonnull.java", "p/UseNonnull.java"):
            self.assertIn(f"#file\t-\t{f}\t1", o.lines())
        self.assertIn("java.io.File\tcall\tp/Clean.java\t5", o.sites())
        self.assertIn("java.io.File\tcall\tp/UseNonnull.java\t7", o.sites())


@needs_jdk
class OracleText(unittest.TestCase):

    @needs_yaml
    def test_T12_a_site_behind_a_unicode_escape_is_printed_and_counted(self):
        o = Oracle(FIXTURES / "tj7", ["src/E.java"])
        self.assertEqual(o.code, 0, o.err[-500:])
        self.assertEqual(o.out, expected(FIXTURES / "tj7/expected.tsv", jdk_line()))


    def test_T13_a_symlink_out_of_the_root_reaches_no_output(self):
        corpus = FIXTURES / "tj8/tree"
        self.assertTrue((corpus / "src/Link.java").is_symlink())
        leaks = ("Link", "Secret", "exec", "outside")
        # the oracle refuses any list entry that is not a regular file inside the root
        refused = {"symlink out of the root": "src/Link.java", "dot-dot": "../outside/Secret.java",
                   "absolute": str(FIXTURES / "tj8/outside/Secret.java"), "missing": "src/None.java",
                   "directory": "src", "not normalised": "src/./Ok.java", "not a .java file": "src/Ok.java.txt"}
        for name, entry in refused.items():
            with self.subTest(entry=name):
                o = Oracle(corpus, ["src/Ok.java", entry])
                self.assertEqual((o.code, o.out), (2, ""), o.err[-300:])
                self.assertEqual(o.err, "JavaMap: file list line 2 is not a regular .java file inside the root\n")
                self.assertEqual((o.spans, o.shapes, o.tmp), (None, None, []))
        # a name holding a line or paragraph separator or a format character (U+202E)
        # is refused even when the file exists, as corpus.py's isprintable() does
        with tempfile.TemporaryDirectory() as d:
            tree = pathlib.Path(d, "tree")
            shutil.copytree(corpus, tree, symlinks=True)
            for name, ch in (("line separator", "\u2028"), ("paragraph separator", "\u2029"), ("format", "\u202e")):
                rel = f"src/A{ch}B.java"
                (tree / rel).write_text("class X {}\n")
                with self.subTest(entry=name):
                    o = Oracle(tree, ["src/Ok.java", rel])
                    self.assertEqual((o.code, o.out), (2, ""), o.err[-300:])
                    self.assertEqual(o.err, "JavaMap: file list line 2 is not a regular .java file inside the root\n")
                (tree / rel).unlink()
        # corpus.py files refuses the link, counted and not named; the oracle run on its list names nothing of it
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d).resolve()
            genv = dict(os.environ, GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_NAME="t",
                        GIT_AUTHOR_EMAIL="t@example.invalid", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid")
            repo = d / "corpus/tj8"
            shutil.copytree(FIXTURES / "tj8/tree", repo, symlinks=True)
            for argv in (["init", "--quiet"], ["add", "-A"], ["commit", "--quiet", "-m", "pin"]):
                subprocess.run(["git", "-C", str(repo), *argv], env=genv, check=True, capture_output=True)
            head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], env=genv, check=True,
                                  capture_output=True, text=True).stdout.strip()
            (d / "corpus.yaml").write_text(f"corpora:\n  - name: tj8\n    repo: https://example.invalid/tj8\n"
                                           f"    commit: \"{head}\"\n    langs: [java]\n")
            py = ROOT / ".venv/bin/python"
            c = subprocess.run([str(py if py.exists() else "python3"), str(ROOT / "tools/corpus.py"),
                                "--config", str(d / "corpus.yaml"), "--corpus-dir", str(d / "corpus"),
                                "files", "tj8", "--refused", str(d / "refused.tsv")],
                               env=genv, capture_output=True, text=True)
            self.assertEqual((c.returncode, c.stdout), (0, "src/Ok.java\n"), c.stderr)
            self.assertEqual((d / "refused.tsv").read_text(), "#count\trefused-path\t-\t1\n")
            o = Oracle(repo, c.stdout.splitlines())
        self.assertEqual(o.code, 0, o.err[-300:])
        for leak in leaks:
            self.assertNotIn(leak, c.stderr + o.out + o.err + (o.spans or "") + (o.shapes or ""))
        self.assertIn("java.io.File\tcall\tsrc/Ok.java\t3", o.sites())


@needs_jdk
class OracleSideFiles(unittest.TestCase):

    def test_T14_spans_and_shapes_files(self):
        o = Oracle(FIXTURES / "spans", ["src/edu/umd/cs/findbugs/annotations/SuppressFBWarnings.java", "src/p/S.java"])
        self.assertEqual(o.code, 0, o.err[-500:])
        self.assertEqual(o.spans, (FIXTURES / "spans/expected.spans").read_text())
        for raw in ("\x1b", "\u202e", "\n\t", "TRAVERSAL\tIN", "lower_case", "TYPE_LEVEL", "[31m"):
            self.assertNotIn(raw, o.spans)
        self.assertEqual({len(l.split("\t")) for l in o.spans.splitlines()[1:]}, {6})
        self.assertEqual(o.tmp, [])
        shapes = o.shapes.splitlines()
        vocabulary = shapes[0].split("\t")[1].split(",")
        self.assertEqual(shapes[0].split("\t")[0], "#shapes")
        self.assertEqual(shapes[1:], ["java.io.File\tnew\tsrc/p/S.java\t9"])
        # every site of the basic fixture gets one class of the vocabulary
        b = Oracle(FIXTURES / "basic", ["src/p/T.java"])
        self.assertEqual(b.code, 0, b.err[-500:])
        self.assertEqual(b.shapes, (FIXTURES / "basic/expected.shapes").read_text())
        self.assertEqual(b.spans, "#spans\t1\n")                    # always created, even with no span
        self.assertEqual(len(b.shapes.splitlines()) - 1, len(b.sites()))
        self.assertTrue({l.split("\t")[1] for l in b.shapes.splitlines()[1:]} <= set(vocabulary))
        # C48: the side files are renamed into place only after stdout is written; a
        # stdout whose reader is gone (EPIPE) fails the run and leaves neither file
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            (d / "files.txt").write_text("src/p/T.java\n")
            (d / "jars").mkdir()
            p = subprocess.Popen([str(JAVA_HOME / "bin/java"), *JVM_FLAGS, "--class-path", str(d / "jars"),
                                  "--add-exports", ADD_EXPORTS, str(JAVAMAP), "oracle", "--root", str(FIXTURES / "basic"),
                                  "--files", str(d / "files.txt"), "--classpath", "", "--jars", str(d / "jars"),
                                  "--surface", str(SURFACE), "--spans", str(d / "o.spans"), "--shapes", str(d / "o.shapes")],
                                 env=scrubbed_env(), cwd=d, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            p.stdout.close()
            with p.stderr:
                err = p.stderr.read().decode()
            self.assertEqual(p.wait(timeout=900), 1, err[-300:])
            self.assertEqual(sorted(x.name for x in d.iterdir()), ["files.txt", "jars"])


    def test_T14_each_shape_fixture_line_gets_its_marked_class(self):
        # tests/java/oracle/shapes/ (slice 4, C40): every `// shape: <class> expect: hit`
        # line holds a site of <class>, no `expect: miss` line does, and the marked
        # classes are exactly the vocabulary of the #shapes line
        shapes_dir = FIXTURES / "shapes"
        files = sorted(str(p.relative_to(shapes_dir)) for p in shapes_dir.rglob("*.java"))
        o = Oracle(shapes_dir, files)
        self.assertEqual(o.code, 0, o.err[-500:])
        self.assertEqual([l for l in o.lines() if l.startswith("#count\terror-file")], [])
        rows = o.shapes.splitlines()
        vocabulary = rows[0].split("\t")[1].split(",")
        at = {}
        for l in rows[1:]:
            _, cls, f, n = l.split("\t")
            at.setdefault((f, int(n)), set()).add(cls)
        marked, wrong = set(), []
        for f in files:
            for n, line in enumerate((shapes_dir / f).read_text().splitlines(), 1):
                m = re.search(r"//\s*shape:\s*(\S+)\s+expect:\s*(hit|miss)\b", line)
                if not m:
                    continue
                marked.add(m[1])
                if (m[1] in at.get((f, n), set())) != (m[2] == "hit"):
                    wrong.append(f"{f}:{n} {m[1]} {m[2]} -> {sorted(at.get((f, n), set()))}")
        self.assertEqual(wrong, [])
        self.assertEqual(sorted(marked), sorted(vocabulary))


def oracle_caller(argv):
    """the oracle's C41 caller form, as 04-slices' witness runs it: `env -i` with
    the allowlist, then the pinned java with an empty launcher class path"""
    keep = [f"{k}={os.environ[k]}" for k in ("HOME", "TMPDIR") if k in os.environ]
    return ["env", "-i", "PATH=/usr/bin:/bin", *keep, "LANG=C.UTF-8", *argv]


@needs_jdk
class OracleScrub(unittest.TestCase):

    @needs_yaml
    def test_T36b_the_oracle_caller_keeps_the_callers_environment_from_the_jvm(self):
        import sys
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        from test_surface_java import AGENT, PROVIDER, TRIVIAL          # T36a's canaries
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d).resolve()
            markers = {"tool": d / "marker-tool", "jdk": d / "marker-jdk", "provider": d / "marker-provider"}
            src, agent_classes, cp, empty = d / "src", d / "agent", d / "cp", d / "empty"
            for q in (src, agent_classes, cp / "META-INF" / "services", empty, d / "jars"):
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
            clean = {k: v for k, v in os.environ.items() if k not in JAVA_ENV}
            canary = dict(clean, JAVA_TOOL_OPTIONS=f"-javaagent:{d / 'agent.jar'}={markers['tool']}",
                          JDK_JAVA_OPTIONS=f"-javaagent:{d / 'agent.jar'}={markers['jdk']}", CLASSPATH=str(cp))

            # positive control: an unscrubbed JVM in that environment fires all three canaries
            p = subprocess.run([str(JAVA_HOME / "bin/java"), "Trivial"], env=canary, cwd=d, capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr[-500:])
            self.assertEqual(sorted(k for k, m in markers.items() if m.exists()), ["jdk", "provider", "tool"])
            for m in markers.values():
                m.unlink()

            (d / "files.txt").write_text("src/p/T.java\n")
            outs = {}
            for name, env in (("canary", canary), ("clean", clean)):
                argv = oracle_caller([str(JAVA_HOME / "bin/java"), *JVM_FLAGS, "--class-path", str(empty),
                                      "--add-exports", ADD_EXPORTS, str(JAVAMAP), "oracle",
                                      "--root", str(FIXTURES / "basic"), "--files", str(d / "files.txt"),
                                      "--classpath", "", "--jars", str(d / "jars"), "--surface", str(SURFACE),
                                      "--spans", str(d / f"{name}.spans"), "--shapes", str(d / f"{name}.shapes")])
                outs[name] = subprocess.run(argv, env=env, cwd=d, capture_output=True, text=True, timeout=900)
            self.assertEqual([outs[n].returncode for n in ("canary", "clean")], [0, 0], outs["canary"].stderr[-500:])
            self.assertEqual(sorted(k for k, m in markers.items() if m.exists()), [])
            self.assertEqual(outs["canary"].stdout, outs["clean"].stdout)
            self.assertEqual(outs["canary"].stdout, expected(FIXTURES / "basic/expected.tsv", jdk_line()))
            for side in ("spans", "shapes"):
                self.assertEqual((d / f"canary.{side}").read_text(), (d / f"clean.{side}").read_text())
        self.assertEqual(sorted(q.name for q in (ROOT / "tools/oracle/java").rglob("*.java")), ["JavaMap.java"])


@needs_jdk
class OracleFingerprint(unittest.TestCase):

    @needs_yaml
    def test_T37_a_surface_of_another_jdk_is_refused(self):
        good = jdk_line().split("\t")[1]
        with tempfile.TemporaryDirectory() as d:
            cases = {"other": f"# jdk-fingerprint: {good.replace('ct.sym=', 'ct.sym=0')}\n",
                     "none": "# Java API surface\n# split: module\n"}
            for name, header in cases.items():
                surface = pathlib.Path(d, name + ".txt")
                surface.write_text(header + "# symbol\tkind\tsince\tdeprecated\tdetail\njava.lang.Object\tclass\tjdk27\t-\t-\n")
                with self.subTest(surface=name):
                    o = Oracle(FIXTURES / "basic", ["src/p/Sb.java"], surface=surface)
                    self.assertEqual((o.code, o.out), (4, ""), o.err[-300:])
                    self.assertEqual((o.spans, o.shapes, o.tmp), (None, None, []))



@needs_jdk
class OracleAndRecall(unittest.TestCase):

    @needs_yaml
    def test_T40_recall_accepts_the_real_oracles_jdk_line_for_the_committed_surface(self):
        import json, sys
        o = Oracle(FIXTURES / "basic", ["src/p/T.java", "src/p/Sb.java", "src/p/Arr.java"])
        self.assertEqual(o.code, 0, o.err[-500:])
        self.assertEqual([l for l in o.lines() if l.startswith("#jdk")], [jdk_line().rstrip("\n")])
        with tempfile.TemporaryDirectory() as d:
            tsv, poi = pathlib.Path(d, "o.tsv"), pathlib.Path(d, "poi.jsonl")
            tsv.write_text(o.out)
            # a point on T.java's first site, so recall scores a real row
            site = o.sites()[0].split("\t")
            poi.write_text(json.dumps({"where": {"file": site[2], "line": int(site[3]), "end_line": int(site[3]),
                                                 "test": False},
                                       "labels": {"api": site[0], "role": "source", "origin": "map"}}) + "\n")
            py = ROOT / ".venv/bin/python"
            r = subprocess.run([str(py if py.exists() else sys.executable), str(ROOT / "tools/recall.py"),
                                str(ROOT / "maps/java.yaml"), str(tsv), str(poi), "--map-only"],
                               capture_output=True, text=True, timeout=300, cwd=ROOT,
                               env={k: v for k, v in os.environ.items() if k != "JAVA_HOME"})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len([l for l in r.stdout.splitlines() if l.startswith("TOTAL ")]), 1)


if __name__ == "__main__":
    unittest.main()
