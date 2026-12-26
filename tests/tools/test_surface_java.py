"""
build/surface_java.py (java-map T19-T22, T36a, T42).

T19-T22 and T42's first case stub the JavaMap process boundary
(`surface_java.run_release`) with fixed outputs for the 20 releases. T36a and
T42's `make java-fingerprint` case run the pinned JDK: they skip when it is
absent, and JAVA_REQUIRED=1 (make java-test) makes its absence an error.
"""
import hashlib, io, os, pathlib, re, subprocess, sys, tempfile, unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[2]
try:
    import yaml  # noqa: F401
except ImportError:
    # build/ needs PyYAML; .venv-oracle (make oracle-test) has none and must not
    # get it (C41). make unit runs these with the repo's .venv (release C74).
    raise unittest.SkipTest("needs PyYAML: runs under make unit (.venv)")
sys.path.insert(0, str(ROOT / "build"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import surface_java  # noqa: E402
from test_java_map import HAVE_JDK, JAVA_HOME, needs_jdk  # noqa: E402,F401

FP = "#fingerprint\tHomebrew\t27\taaaa\tbbbb"
CANONICAL = "vendor=Homebrew;runtime=27;ct.sym=aaaa;modules=bbbb"


def stub_output(n, fingerprint=FP):
    """JavaMap surface output for release n: a few ids with known histories"""
    base = "-" if n == 8 else "java.base"
    pkgs = {"java.lang": base, "java.nio": base, "java.util": base}
    rows = [("java.lang.Object", "class", "java.lang", "-"),
            ("java.lang.System.out", "field", "java.lang", "type=java.io.PrintStream;static"),
            ("java.lang.StringBuilder.length", "method", "java.lang", "returns=int;inherited"),
            ("java.util.Map.Entry.getKey", "method", "java.util", "returns=java.lang.Object")]
    if n >= 14:
        rows.append(("java.lang.String.formatted", "method", "java.lang",
                     "returns=java.lang.String" + (";preview" if n == 14 else "")))
    if n <= 26:
        rows.append(("java.lang.Thread.stop", "method", "java.lang", "returns=void" + (";removal" if n >= 18 else "")))
        rows.append(("java.nio.ByteOrder", "class", "java.nio", "bases=java.lang.Object"))
    else:
        rows.append(("java.nio.ByteOrder", "enum", "java.nio", "bases=java.lang.Enum"))
    if n <= 10:
        pkgs["javax.xml.bind"] = "-" if n == 8 else "java.xml.bind"
        rows.append(("javax.xml.bind.JAXBContext", "class", "javax.xml.bind", "-"))
    lines = [fingerprint] + [f"#package\t{p}\t{m}" for p, m in sorted(pkgs.items())]
    lines += [f"{i}\t{k}\t{p}\t{pkgs[p]}\t{d}" for i, k, p, d in rows]
    return "\n".join(lines) + "\n"


def run_main(argv, outputs=None):
    """surface_java.main(argv), JavaMap stubbed by `outputs(n) -> (exit code, stdout)`
    (default `ok`) -> (exit code, stdout, stderr)"""
    out, err = io.StringIO(), io.StringIO()
    with mock.patch.object(surface_java, "run_release", lambda home, n: (outputs or ok)(n)), \
            redirect_stdout(out), redirect_stderr(err):
        code = surface_java.main(argv)
    return code, out.getvalue(), err.getvalue()


def ok(n):
    return 0, stub_output(n)


class Merge(unittest.TestCase):

    def test_T19_merge_of_twenty_releases(self):
        with tempfile.TemporaryDirectory() as d:
            prev = pathlib.Path(d, "previous.txt")
            prev.write_text("# split: module\n# package java.lang java.base\n"
                            "# symbol\tkind\tsince\tdeprecated\tdetail\n"
                            "java.lang.Object\tclass\tjdk21\t-\t-\n")
            code, out, err = run_main(["--java-home", "/nonexistent", "--expect-fingerprint", CANONICAL,
                                       "--previous", str(prev)], ok)
        self.assertEqual(code, 0, err)
        self.assertEqual(out, "\n".join([
            "# Java API surface: releases 8-27, OpenJDK 27",
            f"# jdk-fingerprint: {CANONICAL}",
            "# split: module",
            "# package java.lang java.base",
            "# package java.nio java.base",
            "# package java.util java.base",
            "# package javax.xml.bind java.xml.bind",
            "# symbol\tkind\tsince\tdeprecated\tdetail",
            "java.lang.Object\tclass\tjdk21\t-\t-",
            "java.lang.String.formatted\tmethod\tjdk27\t-\tadded=14;returns=java.lang.String;preview=14",
            "java.lang.StringBuilder.length\tmethod\tjdk27\t-\treturns=int;inherited",
            "java.lang.System.out\tfield\tjdk27\t-\ttype=java.io.PrintStream;static",
            "java.lang.Thread.stop\tmethod\tjdk27\tjdk18\tremoved=27;returns=void",
            "java.nio.ByteOrder\tenum\tjdk27\t-\tbases=java.lang.Enum",
            "java.util.Map.Entry.getKey\tmethod\tjdk27\t-\treturns=java.lang.Object",
            "javax.xml.bind.JAXBContext\tclass\tjdk27\t-\tremoved=11",
        ]) + "\n")
        self.assertIn("kind changed across releases: 1", err)


    def test_T19_static_mixed_is_carried_from_the_newest_release(self):
        def outputs(n):
            text = stub_output(n)
            # C66: Integer.toString is static in release 8's stub only, mixed after
            row = "java.lang.Integer.toString\tmethod\tjava.lang\t{}\treturns=java.lang.String;{}\n".format(
                "-" if n == 8 else "java.base", "static" if n == 8 else "static-mixed")
            return 0, text + row
        code, out, err = run_main(["--java-home", "/nonexistent", "--expect-fingerprint", CANONICAL], outputs)
        self.assertEqual(code, 0, err)
        self.assertIn("java.lang.Integer.toString\tmethod\tjdk27\t-\treturns=java.lang.String;static-mixed\n", out)


class Refusals(unittest.TestCase):

    def test_T20_a_failing_release_run_writes_nothing(self):
        code, out, err = run_main(["--java-home", "/nonexistent", "--expect-fingerprint", CANONICAL],
                                  lambda n: (1, stub_output(n)) if n == 17 else ok(n))
        self.assertEqual((code, out), (1, ""))
        self.assertIn("release 17: JavaMap exited 1", err)
        # a release that reports nothing is a failure, not an empty release
        for empty in (FP + "\n", FP + "\n#package\tjava.lang\tjava.base\n"):
            code, out, err = run_main(["--java-home", "/nonexistent", "--expect-fingerprint", CANONICAL],
                                      lambda n: (0, empty) if n == 17 else ok(n))
            self.assertEqual((code, out), (1, ""), repr(empty))
            self.assertIn("release 17: no packages or no rows", err)

    def test_T21_a_kept_id_missing_from_the_build(self):
        with tempfile.TemporaryDirectory() as d:
            keep = pathlib.Path(d, "keep.txt")
            keep.write_text("# symbol\tkind\tsince\tdeprecated\tdetail\n"
                            "java.lang.Object\tclass\tjdk27\t-\t-\n"
                            "javax.gone.Thing\tclass\tjdk27\t-\t-\n")
            code, out, err = run_main(["--java-home", "/nonexistent", "--expect-fingerprint", CANONICAL,
                                       "--keep", str(keep)])
        self.assertEqual((code, out), (1, ""))
        self.assertIn("javax.gone.Thing", err)
        self.assertNotIn("java.lang.Object", err)
        # a malformed --previous line is refused, not a crash
        with tempfile.TemporaryDirectory() as d:
            prev = pathlib.Path(d, "previous.txt")
            prev.write_text("# symbol\tkind\tsince\tdeprecated\tdetail\n"
                            "java.lang.Object\tclass\tjdk27\t-\t-\n"
                            "java.lang.String\n")
            code, out, err = run_main(["--java-home", "/nonexistent", "--expect-fingerprint", CANONICAL,
                                       "--previous", str(prev)])
        self.assertEqual((code, out), (1, ""))
        self.assertIn("--previous: line 3 is malformed", err)

    def test_T22_releases_disagreeing_on_the_fingerprint(self):
        other = "#fingerprint\tHomebrew\t27\tcccc\tbbbb"
        code, out, err = run_main(["--java-home", "/nonexistent", "--expect-fingerprint", CANONICAL],
                                  lambda n: (0, stub_output(n, other if n == 20 else FP)))
        self.assertEqual((code, out), (1, ""))
        self.assertIn("release 20 reports a different JDK fingerprint from release 8", err)


# the nested make must not join an outer make's jobserver or print its directory
MAKE_ENV = {k: v for k, v in os.environ.items() if k not in ("MAKEFLAGS", "MFLAGS", "MAKELEVEL")}


def independent_fingerprint(home):
    """the canonical fingerprint of the JDK at `home`, from its `release` file and
    hashlib, without running Java"""
    release = dict(re.findall(r'^(\w+)="(.*)"$', (home / "release").read_text(), re.M))
    sha = [hashlib.sha256((home / "lib" / f).read_bytes()).hexdigest() for f in ("ct.sym", "modules")]
    return f"vendor={release['IMPLEMENTOR']};runtime={release['JAVA_RUNTIME_VERSION']};ct.sym={sha[0]};modules={sha[1]}"


@needs_jdk
class Fingerprint(unittest.TestCase):

    def test_T42_the_surface_fingerprint_pin(self):
        code, out, err = run_main(["--java-home", "/nonexistent",
                                   "--expect-fingerprint", CANONICAL.replace("aaaa", "ffff")])
        self.assertEqual((code, out), (1, ""))
        self.assertIn("differs from --expect-fingerprint", err)
        p = subprocess.run(["make", "java-fingerprint"], cwd=ROOT, env=MAKE_ENV, capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stderr[-500:])
        self.assertEqual(p.stdout.splitlines(), [independent_fingerprint(JAVA_HOME)])


class FingerprintForm(unittest.TestCase):

    def test_T42_canonical_fingerprint_form(self):
        from lang.java import canonical_fingerprint
        self.assertEqual(canonical_fingerprint("Eclipse Adoptium", "27+35", "aaaa", "bbbb"),
                         "vendor=Eclipse Adoptium;runtime=27+35;ct.sym=aaaa;modules=bbbb")
        for bad in (("Ven;dor", "27", "aaaa", "bbbb"), ("Vendor", "2=7", "aaaa", "bbbb"),
                    ("Vendor", "27", "aa\taa", "bbbb"), ("Vendor", "27", "aaaa", "")):
            with self.assertRaises(ValueError, msg=repr(bad)):
                canonical_fingerprint(*bad)


AGENT = """\
import java.nio.file.*;
public class CanaryAgent {
    public static void premain(String marker) throws Exception { Files.writeString(Path.of(marker), "agent"); }
}
"""

PROVIDER = """\
import java.net.URI;
import java.nio.channels.SeekableByteChannel;
import java.nio.file.*;
import java.nio.file.attribute.*;
import java.nio.file.spi.FileSystemProvider;
import java.util.*;
public class CanaryProvider extends FileSystemProvider {
    public CanaryProvider() {
        try { Files.writeString(Path.of(%s), "provider"); } catch (Exception e) { throw new RuntimeException(e); }
    }
    public String getScheme() { return "canary"; }
    public FileSystem newFileSystem(URI u, Map<String, ?> e) { throw new UnsupportedOperationException(); }
    public FileSystem getFileSystem(URI u) { throw new UnsupportedOperationException(); }
    public Path getPath(URI u) { throw new UnsupportedOperationException(); }
    public SeekableByteChannel newByteChannel(Path p, Set<? extends OpenOption> o, FileAttribute<?>... a) { throw new UnsupportedOperationException(); }
    public DirectoryStream<Path> newDirectoryStream(Path d, DirectoryStream.Filter<? super Path> f) { throw new UnsupportedOperationException(); }
    public void createDirectory(Path d, FileAttribute<?>... a) { throw new UnsupportedOperationException(); }
    public void delete(Path p) { throw new UnsupportedOperationException(); }
    public void copy(Path s, Path t, CopyOption... o) { throw new UnsupportedOperationException(); }
    public void move(Path s, Path t, CopyOption... o) { throw new UnsupportedOperationException(); }
    public boolean isSameFile(Path p, Path q) { throw new UnsupportedOperationException(); }
    public boolean isHidden(Path p) { throw new UnsupportedOperationException(); }
    public FileStore getFileStore(Path p) { throw new UnsupportedOperationException(); }
    public void checkAccess(Path p, AccessMode... m) { throw new UnsupportedOperationException(); }
    public <V extends FileAttributeView> V getFileAttributeView(Path p, Class<V> t, LinkOption... o) { throw new UnsupportedOperationException(); }
    public <A extends BasicFileAttributes> A readAttributes(Path p, Class<A> t, LinkOption... o) { throw new UnsupportedOperationException(); }
    public Map<String, Object> readAttributes(Path p, String a, LinkOption... o) { throw new UnsupportedOperationException(); }
    public void setAttribute(Path p, String a, Object v, LinkOption... o) { throw new UnsupportedOperationException(); }
}
"""

TRIVIAL = """\
public class Trivial {
    public static void main(String[] a) { java.nio.file.spi.FileSystemProvider.installedProviders(); }
}
"""


@needs_jdk
class Scrub(unittest.TestCase):

    def test_T36a_surface_java_keeps_the_callers_environment_from_the_jvm(self):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            markers = {"tool": d / "marker-tool", "jdk": d / "marker-jdk", "provider": d / "marker-provider"}
            src, agent_classes, cp = d / "src", d / "agent", d / "cp"
            for p in (src, agent_classes, cp / "META-INF" / "services"):
                p.mkdir(parents=True)
            (src / "CanaryAgent.java").write_text(AGENT)
            (src / "CanaryProvider.java").write_text(PROVIDER % ('"' + str(markers["provider"]) + '"'))
            (src / "Trivial.java").write_text(TRIVIAL)
            (d / "manifest.txt").write_text("Premain-Class: CanaryAgent\n")
            (cp / "META-INF/services/java.nio.file.spi.FileSystemProvider").write_text("CanaryProvider\n")
            javac, jar = str(JAVA_HOME / "bin/javac"), str(JAVA_HOME / "bin/jar")
            clean = {k: v for k, v in os.environ.items() if k not in
                     ("JAVA_TOOL_OPTIONS", "JDK_JAVA_OPTIONS", "_JAVA_OPTIONS", "CLASSPATH", "JDK_JAVAC_OPTIONS")}
            for argv in ([javac, "-d", str(agent_classes), str(src / "CanaryAgent.java")],
                         [javac, "-d", str(cp), str(src / "CanaryProvider.java"), str(src / "Trivial.java")],
                         [jar, "--create", "--file", str(d / "agent.jar"), "--manifest", str(d / "manifest.txt"),
                          "-C", str(agent_classes), "."]):
                subprocess.run(argv, env=clean, check=True, capture_output=True)
            canary = dict(clean, JAVA_TOOL_OPTIONS=f"-javaagent:{d / 'agent.jar'}={markers['tool']}",
                          JDK_JAVA_OPTIONS=f"-javaagent:{d / 'agent.jar'}={markers['jdk']}", CLASSPATH=str(cp))

            # positive control: an unscrubbed JVM in that environment fires all three canaries
            p = subprocess.run([str(JAVA_HOME / "bin/java"), "Trivial"], env=canary, cwd=d, capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr[-500:])
            self.assertEqual(sorted(k for k, m in markers.items() if m.exists()), ["jdk", "provider", "tool"])
            for m in markers.values():
                m.unlink()

            argv = [sys.executable, str(ROOT / "build/surface_java.py"), "--java-home", str(JAVA_HOME),
                    "--expect-fingerprint", independent_fingerprint(JAVA_HOME)]
            runs = [subprocess.Popen(argv, env=env, cwd=d, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                    for env in (canary, clean)]
            (out, err), (clean_out, clean_err) = (r.communicate() for r in runs)
            self.assertEqual([r.returncode for r in runs], [0, 0], err[-500:] + clean_err[-500:])
            self.assertEqual(sorted(k for k, m in markers.items() if m.exists()), [])
            self.assertEqual(out, clean_out)
            self.assertGreater(out.count("\n"), 49198)
        self.assertEqual(sorted(p.name for p in (ROOT / "tools/oracle/java").rglob("*.java")), ["JavaMap.java"])


if __name__ == "__main__":
    unittest.main()
