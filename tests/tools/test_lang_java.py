"""
build/lang/java.py, the Java side of the generator (java-map T23, T25).

T25 reads the committed surface; T23 generates the seed map into a scratch tree
and runs the pinned engine's rule test harness over it, as tools/test-rules.sh
does. The engine tests skip when the engine is absent; JAVA_REQUIRED=1 (make
java-test) makes its absence an error.
"""
import os, pathlib, re, shutil, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
try:
    import yaml  # noqa: F401
except ImportError:
    raise unittest.SkipTest("needs PyYAML: runs under make unit (.venv)")
sys.path.insert(0, str(ROOT / "build"))
from common import excluded_by, load_map, load_surface, surface_header  # noqa: E402
from lang import java  # noqa: E402
import generate  # noqa: E402

SURFACE = "coverage/java-api-surface.txt"
SEED = ROOT / "maps" / "java.yaml"
KINDS = ("class", "interface", "enum", "record", "annotation", "method", "field", "enum-constant")
_IDX = {}


def engine():
    """the pinned engine, as tools/_common.sh resolves it, or None"""
    r = subprocess.run(["bash", "-c", "source tools/_common.sh; resolve_engine"], cwd=ROOT,
                       capture_output=True, text=True)
    path = r.stdout.strip()
    return path if r.returncode == 0 and os.access(path, os.X_OK) else None


ENGINE = engine()
if ENGINE is None and os.environ.get("JAVA_REQUIRED"):
    raise RuntimeError("JAVA_REQUIRED=1 and the pinned engine is absent")
needs_engine = unittest.skipUnless(ENGINE, "needs the pinned engine")


def rule_tests(map_path, out):
    """generate `map_path` into `out`, then run the engine's test harness on every
    (rule file, fixture file) pair as tools/test-rules.sh does ->
    (passed fixture files, [failure text], rule ids with no `ruleid:` line)"""
    stem = generate.build(map_path, out)
    passed, failed, ids, positives = 0, [], set(), set()
    for rule in sorted((out / "rules" / stem).glob("*.yaml")):
        ids |= set(re.findall(r"^- id: (\S+)", rule.read_text(), re.M))
        for fx in sorted((out / "tests" / stem / "generated" / rule.stem).iterdir()):
            text = fx.read_text()
            for m in re.finditer(r"ruleid: (.*)", text):
                positives |= {x.strip() for x in m.group(1).split(",")}
            p = subprocess.run([ENGINE, "scan", "--test", "--config", str(rule), str(fx)],
                               capture_output=True, text=True)
            if "All tests passed" in p.stdout + p.stderr:
                passed += 1
            else:
                failed.append(f"{fx.name}: {p.stdout[-1500:]}{p.stderr[-500:]}")
    return passed, failed, sorted(ids - positives)


def index():
    if not _IDX:
        _IDX["i"] = java.Index(load_surface(SURFACE))
    return _IDX["i"]


class Receivers(unittest.TestCase):

    def test_T25_receivers_skip_a_subtype_whose_lookup_meets_a_closer_entry(self):
        idx = index()
        got = idx.receivers("java.io.Writer", "write", {"java.io.Writer.write", "java.io.BufferedWriter.write"})
        self.assertEqual(got[0], "java.io.Writer")
        self.assertIn("java.io.FileWriter", got)
        self.assertIn("java.io.OutputStreamWriter", got)
        self.assertNotIn("java.io.BufferedWriter", got)
        got = idx.receivers("java.io.Writer", "write", {"java.io.Writer.write", "java.io.BufferedWriter.write",
                                                         "java.io.OutputStreamWriter.write"})
        self.assertNotIn("java.io.FileWriter", got)
        self.assertNotIn("java.io.OutputStreamWriter", got)
        self.assertNotIn("java.io.BufferedWriter", got)
        # a subtype that only declares the name (a surface id, no entry) is kept (C27(3))
        self.assertIn("java.io.PrintWriter", got)

    def test_T25_a_sub_interface_entry_is_closer_whatever_the_bases_order(self):
        # AbstractInterruptibleChannel lists Channel before InterruptibleChannel,
        # which extends Channel: lookup from FileChannel meets the sub-interface's
        # entry before the super-interface's, whatever the visit order
        idx = index()
        entries = {"java.nio.channels.Channel.close", "java.nio.channels.InterruptibleChannel.close"}
        got = idx.receivers("java.nio.channels.Channel", "close", entries)
        self.assertNotIn("java.nio.channels.FileChannel", got)
        self.assertNotIn("java.nio.channels.InterruptibleChannel", got)
        got = idx.receivers("java.nio.channels.InterruptibleChannel", "close", entries)
        self.assertIn("java.nio.channels.FileChannel", got)
        self.assertIn("java.nio.channels.spi.AbstractInterruptibleChannel", got)

    def test_T25_hierarchy_is_the_member_name_along_supertypes_and_subtypes(self):
        idx = index()
        self.assertEqual(idx.hierarchy("java.io.BufferedWriter.write"),
                         {"java.io.BufferedWriter.write", "java.io.Writer.write"})
        h = idx.hierarchy("java.io.Writer.write")
        self.assertTrue({"java.io.Writer.write", "java.io.BufferedWriter.write", "java.io.PrintWriter.write",
                         "java.io.OutputStreamWriter.write"} <= h, h)
        self.assertNotIn("java.io.OutputStream.write", h)


class Seed(unittest.TestCase):

    def test_T23_seed_map_holds_one_entry_per_kind(self):
        doc = load_map(SEED)
        surface = load_surface(doc["surface"])
        kinds = sorted(surface[e["api"]].kind for e in doc["entries"])
        # every kind but enum, whose type has no site (it is excluded; slice-5.md), so
        # every generator shape keeps running in `make check` as classification grows.
        # A record entry may be absent: slice 9 excluded the seed record
        # jdk.net.UnixDomainPrincipal (constructing one is not a read of the peer's
        # credentials), and the record forms keep running through the engine in
        # test_T23_constructor_forms_follow_the_kind's scratch map
        self.assertLessEqual(set(KINDS) - {"enum", "record"}, set(kinds))
        self.assertLessEqual(set(kinds), set(KINDS) - {"enum"})
        self.assertIn("java.nio.file.attribute.PosixFilePermission",
                      {x["match"] for x in doc["exclusions"]})
        # each of the eight seed ids (C57) stays decided: still an entry, or excluded
        # with a reason once its package's slice re-decides it — never silently
        # dropped back to unreviewed
        seed_ids = {
            "java.lang.Runtime.exec", "java.lang.System.getProperty", "java.io.FileInputStream",
            "javax.net.ssl.HostnameVerifier", "jdk.net.UnixDomainPrincipal", "java.lang.System.in",
            "java.nio.file.attribute.PosixFilePermission.OTHERS_WRITE", "javax.jws.WebMethod"}
        mapped = {e["api"] for e in doc["entries"]}
        packages = surface_header(doc["surface"])[1]
        for api in sorted(seed_ids):
            self.assertTrue(api in mapped or excluded_by(surface[api], doc.get("exclusions") or [], packages),
                            f"{api}: a seed id is neither mapped nor excluded")
        # the seed entries not yet re-decided by their package's slice (slices 8-18
        # drop the `seed` note) keep one label each
        seeds = [e for e in doc["entries"] if "seed" in e.get("note", "")]
        self.assertLessEqual({e["api"] for e in seeds}, seed_ids)
        for e in seeds:
            self.assertNotIn("roles", e, e["api"])            # one label each (C57)

    @needs_engine
    def test_T23_generated_seed_rules_pass_their_fixtures(self):
        with tempfile.TemporaryDirectory() as d:
            passed, failed, untested = rule_tests(SEED, pathlib.Path(d))
        self.assertEqual(failed, [])
        self.assertEqual(untested, [])
        self.assertGreater(passed, 0)

    @needs_engine
    def test_T23_constructor_forms_follow_the_kind(self):
        # C32's forms a kind can have in valid Java: a class all four; an interface
        # only the anonymous `new I() { … }`; a record (final) `new R(..)` and `R::new`
        scratch = ROOT / "scan-results" / "test-lang-java"
        scratch.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as d:
            d = pathlib.Path(d)
            m = d / "jctor.yaml"
            m.write_text("lang: java\nsurface: coverage/java-api-surface.txt\nentries:\n"
                         "  - {api: java.io.FileInputStream, role: sink, facet: file-read}\n"
                         "  - {api: javax.net.ssl.HostnameVerifier, role: config, facet: tls}\n"
                         "  - {api: jdk.net.UnixDomainPrincipal, role: source, facet: ipc}\n")
            passed, failed, untested = rule_tests(m, d)
            fx = "".join(f.read_text() for f in sorted((d / "tests" / "jctor" / "generated").rglob("*.java")))
        self.assertEqual((failed, untested), ([], []))
        self.assertEqual(passed, 3)
        for line in ("new FileInputStream();", "new FileInputStream() { };", "FileInputStream::new",
                     "extends FileInputStream {", "new HostnameVerifier() { };",
                     "new UnixDomainPrincipal();", "UnixDomainPrincipal::new"):
            self.assertIn(line, fx)
        for line in ("new HostnameVerifier();", "HostnameVerifier::new", "extends HostnameVerifier",
                     "new UnixDomainPrincipal() {", "extends UnixDomainPrincipal"):
            self.assertNotIn(line, fx)

    @needs_engine
    def test_T23_entry_based_receivers_on_the_writer_hierarchy(self):
        scratch = ROOT / "scan-results" / "test-lang-java"
        scratch.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as d:
            d = pathlib.Path(d)
            m = d / "jwriter.yaml"
            m.write_text("lang: java\nsurface: coverage/java-api-surface.txt\nentries:\n"
                         "  - {api: java.io.Writer.write, role: sink, facet: file-write}\n"
                         "  - {api: java.io.BufferedWriter.write, role: sink, facet: file-write}\n"
                         "  - {api: java.io.OutputStreamWriter.write, role: sink, facet: file-write}\n")
            passed, failed, untested = rule_tests(m, d)
            rules = (d / "rules" / "jwriter" / "poi-sink.yaml").read_text()
        self.assertEqual(failed, [])
        self.assertEqual(untested, [])
        self.assertGreater(passed, 0)
        writer = rules.split("- id: ")[[i for i, r in enumerate(rules.split("- id: "))
                                       if r.startswith("poi-java-sink-file-write--java-io-Writer-write")][0]]
        self.assertIn("(java.io.PrintWriter $X).write(...)", writer)
        for sub in ("BufferedWriter", "OutputStreamWriter", "FileWriter"):
            self.assertNotIn(f"(java.io.{sub} $X)", writer)

    @needs_engine
    def test_T23_static_mixed_merged_rows_and_other_member_shapes_pass_their_fixtures(self):
        # C66 (static-mixed), C68 (a merged field+method row), a JDK field holder,
        # an instance field in a write role, nested and java.lang enum constants,
        # a nested receiver, a catch-scope receiver, Object's name-only final method,
        # a type named with a leading `_` (the engine refuses some of its generic forms)
        scratch = ROOT / "scan-results" / "test-lang-java"
        scratch.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as d:
            d = pathlib.Path(d)
            m = d / "jwide.yaml"
            m.write_text("lang: java\nsurface: coverage/java-api-surface.txt\nentries:\n" + "".join(
                f"  - {{api: {api}, role: {role}, facet: {facet}}}\n" for api, role, facet in (
                    ("java.lang.Integer.toString", "propagator", "format"),
                    ("java.io.ByteArrayInputStream.mark", "sink", "file-read"),
                    ("java.io.PrintStream.println", "sink", "log-write"),
                    ("java.awt.Point.x", "sink", "file-write"),
                    ("java.lang.Thread.State.NEW", "config", "permission"),
                    ("java.util.concurrent.TimeUnit.SECONDS", "config", "permission"),
                    ("java.util.Map.Entry.getKey", "source", "network"),
                    ("java.net.URISyntaxException.getReason", "source", "network"),
                    ("java.lang.Object.getClass", "source", "network"),
                    ("java.lang.Class.getName", "source", "network"),
                    ("javax.management.remote.rmi._RMIConnectionImpl_Tie.getTarget", "source", "network"))))
            passed, failed, untested = rule_tests(m, d)
            rules = {r.stem: r.read_text() for r in (d / "rules" / "jwide").glob("*.yaml")}
        self.assertEqual(failed, [])
        self.assertEqual(untested, [])
        self.assertEqual(passed, 4)
        # C66: both the static call and a typed receiver
        self.assertIn("pattern: java.lang.Integer.toString(...)", rules["poi-propagator"])
        self.assertIn("pattern: (java.lang.Integer $X).toString(...)", rules["poi-propagator"])
        # C68: both the call and the field reference
        self.assertIn("pattern: (java.io.ByteArrayInputStream $X).mark(...)", rules["poi-sink"])
        self.assertIn("pattern: (java.io.ByteArrayInputStream $X).mark\n", rules["poi-sink"])


def scan_ids(rule, path):
    """the rule ids the pinned engine reports for one file, sorted by line"""
    p = subprocess.run([ENGINE, "scan", "--config", str(rule), "--json", "--quiet", str(path)],
                       capture_output=True, text=True)
    import json
    res = json.loads(p.stdout)["results"]
    return sorted((r["start"]["line"], r["check_id"].rpartition(".")[2]) for r in res)


class Shadowing(unittest.TestCase):
    """java-map C86: a single-type import of another type with a java.lang type's
    simple name shadows the java.lang type, so the simple-name forms of the
    java.lang entry must not match there; its qualified forms stay unchanged."""

    def test_T49_a_java_lang_type_names_its_shadowing_imports_by_top_level_name(self):
        idx = index()
        self.assertEqual(java.shadows(idx, "java.lang.IO"), ["java.io.IO"])
        # N9: a nested java.lang type is shadowed through its top-level simple name
        self.assertEqual(java.shadows(idx, "java.lang.ScopedValue.Carrier"), ["jdk.incubator.concurrent.ScopedValue"])
        self.assertEqual(java.shadows(idx, "java.lang.Runtime"), [])
        self.assertEqual(java.shadows(idx, "java.io.IO"), [])          # not java.lang: never guarded

    @needs_engine
    def test_T49_an_import_of_java_io_IO_shadows_java_lang_IO(self):
        scratch = ROOT / "scan-results" / "test-lang-java"
        scratch.mkdir(parents=True, exist_ok=True)
        lang_id = "poi-java-source-ipc--java-lang-IO-readln"
        io_id = "poi-java-source-ipc--java-io-IO-readln"
        with tempfile.TemporaryDirectory(dir=scratch) as d:
            d = pathlib.Path(d)
            m = d / "jshadow.yaml"
            m.write_text("lang: java\nsurface: coverage/java-api-surface.txt\nentries:\n"
                         "  - {api: java.io.IO.readln, role: source, facet: ipc}\n"
                         "  - {api: java.lang.IO.readln, role: source, facet: ipc}\n")
            passed, failed, untested = rule_tests(m, d)
            rule = d / "rules" / "jshadow" / "poi-source.yaml"
            cases = {
                "import java.io.IO;": [(4, io_id)],                 # shadowed: only java.io.IO
                "": [(4, lang_id)],                                 # the implicit java.lang import
                "import java.lang.IO;": [(4, lang_id)],
                "import java.util.*;": [(4, lang_id)],              # an unrelated wildcard
            }
            got = {}
            for i, (imp, _) in enumerate(cases.items()):
                f = d / f"C{i}.java"
                f.write_text(f"package p;\n{imp}\nclass C{i} {{\n    void f() {{ IO.readln(); }}\n}}\n")
                got[imp] = scan_ids(rule, f)
            q = d / "Q.java"           # the qualified form is never shadowed
            q.write_text("package p;\nimport java.io.IO;\nclass Q {\n    void f() { java.lang.IO.readln(); }\n}\n")
            qualified = scan_ids(rule, q)
        self.assertEqual(got, cases)
        self.assertEqual(qualified, [(4, lang_id)])
        self.assertEqual((failed, untested), ([], []))
        self.assertGreater(passed, 0)


    @needs_engine
    def test_T49_scopes_typed_and_constructor_forms_are_shadowed_too(self):
        # the subclass scope (this-call), the typed receiver and the constructor
        # forms of a java.lang type, with java.awt.geom.Point2D.Double imported
        scratch = ROOT / "scan-results" / "test-lang-java"
        scratch.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as d:
            d = pathlib.Path(d)
            m = d / "jshadow2.yaml"
            m.write_text("lang: java\nsurface: coverage/java-api-surface.txt\nentries:\n"
                         "  - {api: java.lang.Double.doubleValue, role: propagator, facet: copy}\n"
                         "  - {api: java.lang.Double, role: propagator, facet: format}\n")
            passed, failed, untested = rule_tests(m, d)
            rule = d / "rules" / "jshadow2" / "poi-propagator.yaml"
            body = ("class S extends Double {\n    void g() { doubleValue(); }\n}\n"
                    "class T {\n    void f(Double x) { x.doubleValue(); new Double(1); }\n}\n")
            got = {}
            for imp in ("import java.awt.geom.Point2D.Double;", ""):
                f = d / f"F{len(got)}.java"
                f.write_text(f"package p;\n{imp}\n{body}")
                got[imp] = [cid.rpartition("--")[2] for _, cid in scan_ids(rule, f)]
        self.assertEqual((failed, untested), ([], []))
        self.assertEqual(got["import java.awt.geom.Point2D.Double;"], [])
        self.assertEqual(sorted(got[""]), ["java-lang-Double", "java-lang-Double-doubleValue",
                                           "java-lang-Double-doubleValue"])


class SubpackageTwins(unittest.TestCase):
    """java-map slice 15: the engine matches an import pattern by path prefix
    (ENGINE-NOTES §9), so the guard `import javax.management.DefaultLoaderRepository;`
    also holds in a file importing `javax.management.loading.DefaultLoaderRepository`
    (and `import javax.management.*;` in one importing `javax.management.loading.*`).
    A guarded simple-name form of a type must not match where the file imports its
    same-named twin from a subpackage."""

    def test_T50_a_type_names_its_same_named_types_in_subpackages(self):
        idx = index()
        self.assertEqual(java.twins(idx, "javax.management.DefaultLoaderRepository"),
                         ["javax.management.loading.DefaultLoaderRepository"])
        self.assertEqual(java.twins(idx, "javax.management.loading.DefaultLoaderRepository"), [])
        self.assertEqual(java.twins(idx, "java.security.Permission"), ["java.security.acl.Permission"])
        self.assertEqual(java.twins(idx, "java.io.File"), [])

    @needs_engine
    def test_T50_an_import_of_the_subpackage_twin_does_not_match_the_parent_type(self):
        scratch = ROOT / "scan-results" / "test-lang-java"
        scratch.mkdir(parents=True, exist_ok=True)
        top = "poi-java-sink-code-eval--javax-management-DefaultLoaderRepository-loadClass"
        sub = "poi-java-sink-code-eval--javax-management-loading-DefaultLoaderRepository-loadClass"
        with tempfile.TemporaryDirectory(dir=scratch) as d:
            d = pathlib.Path(d)
            m = d / "jtwin.yaml"
            m.write_text("lang: java\nsurface: coverage/java-api-surface.txt\nentries:\n"
                         "  - {api: javax.management.DefaultLoaderRepository.loadClass, role: sink, facet: code-eval}\n"
                         "  - {api: javax.management.loading.DefaultLoaderRepository.loadClass, role: sink, facet: code-eval}\n")
            passed, failed, untested = rule_tests(m, d)
            rule = d / "rules" / "jtwin" / "poi-sink.yaml"
            cases = {
                "import javax.management.loading.DefaultLoaderRepository;": [(4, sub)],
                "import javax.management.loading.*;": [(4, sub)],
                "import javax.management.DefaultLoaderRepository;": [(4, top)],
                "import javax.management.*;": [(4, top)],
            }
            got = {}
            for i, imp in enumerate(cases):
                f = d / f"C{i}.java"
                f.write_text(f"package p;\n{imp}\nclass C{i} {{\n    Object r = DefaultLoaderRepository::loadClass;\n}}\n")
                got[imp] = scan_ids(rule, f)
        self.assertEqual(got, cases)
        self.assertEqual((failed, untested), ([], []))
        self.assertGreater(passed, 0)

    def test_T50_a_type_names_the_types_it_is_a_subpackage_twin_of(self):
        idx = index()
        self.assertEqual(java.parent_twins(idx, "javax.management.loading.DefaultLoaderRepository"),
                         ["javax.management.DefaultLoaderRepository"])
        self.assertEqual(java.parent_twins(idx, "java.util.logging.Formatter"), ["java.util.Formatter"])
        self.assertEqual(java.parent_twins(idx, "java.util.Formatter"), [])
        self.assertEqual(java.parent_twins(idx, "java.lang.String"), [])

    @needs_engine
    def test_T50_a_single_type_import_wins_over_an_on_demand_import_of_the_twins_package(self):
        self.maxDiff = None
        # java-map slice 16 (slice-15.md Limits 12): in Java a single-type import
        # shadows a type an on-demand import would bring in, whichever package
        # is the subpackage. Reference forms (DefaultLoaderRepository) and typed
        # receiver forms (Formatter) both.
        scratch = ROOT / "scan-results" / "test-lang-java"
        scratch.mkdir(parents=True, exist_ok=True)
        top = "poi-java-sink-code-eval--javax-management-DefaultLoaderRepository-loadClass"
        sub = "poi-java-sink-code-eval--javax-management-loading-DefaultLoaderRepository-loadClass"
        util = "poi-java-propagator-format--java-util-Formatter-format"
        jul = "poi-java-propagator-format--java-util-logging-Formatter-format"
        with tempfile.TemporaryDirectory(dir=scratch) as d:
            d = pathlib.Path(d)
            m = d / "jtwin2.yaml"
            m.write_text("lang: java\nsurface: coverage/java-api-surface.txt\nentries:\n"
                         "  - {api: javax.management.DefaultLoaderRepository.loadClass, role: sink, facet: code-eval}\n"
                         "  - {api: javax.management.loading.DefaultLoaderRepository.loadClass, role: sink, facet: code-eval}\n"
                         "  - {api: java.util.Formatter.format, role: propagator, facet: format}\n"
                         "  - {api: java.util.logging.Formatter.format, role: propagator, facet: format}\n")
            passed, failed, untested = rule_tests(m, d)
            rules = [d / "rules" / "jtwin2" / f"poi-{r}.yaml" for r in ("sink", "propagator")]
            cases = {
                ("import javax.management.DefaultLoaderRepository;\nimport javax.management.loading.*;",
                 "Object r = DefaultLoaderRepository::loadClass;"): [(5, top)],
                ("import javax.management.loading.DefaultLoaderRepository;\nimport javax.management.*;",
                 "Object r = DefaultLoaderRepository::loadClass;"): [(5, sub)],
                ("import java.util.Formatter;\nimport java.util.logging.*;",
                 "void m(Formatter f) { f.format(\"x\"); }"): [(5, util)],
                ("import java.util.logging.Formatter;\nimport java.util.*;",
                 "void m(Formatter f) { f.format(null); }"): [(5, jul)],
                ("import java.util.Formatter;", "void m(Formatter f) { f.format(\"x\"); }"): [(4, util)],
                ("import java.util.logging.*;", "void m(Formatter f) { f.format(null); }"): [(4, jul)],
            }
            got = {}
            for i, (imp, body) in enumerate(cases):
                f = d / f"D{i}.java"
                f.write_text(f"package p;\n{imp}\nclass D{i} {{\n    {body}\n}}\n")
                got[(imp, body)] = sorted(x for r in rules for x in scan_ids(r, f))
        self.assertEqual(got, cases)
        self.assertEqual((failed, untested), ([], []))
        self.assertGreater(passed, 0)


class NestedTwins(unittest.TestCase):
    """java-map slice 18 (C96): the engine reads a nested type's import as it reads
    a subpackage's, so the guard `import jdk.incubator.foreign.VaList;` also holds
    in a file importing `jdk.incubator.foreign.CLinker.VaList` (and
    `import jdk.incubator.foreign.*;` in one importing `...CLinker.*`), while the
    nested type's own guards hold only for its own imports. A guarded simple-name
    form of a type must not match where the file imports a same-named type nested
    in another type of its package, and the converse under an on-demand import."""

    def test_T51_a_type_names_its_same_named_nested_types_in_its_package(self):
        idx = index()
        self.assertEqual(java.nested_twins(idx, "jdk.incubator.foreign.VaList"),
                         ["jdk.incubator.foreign.CLinker.VaList"])
        self.assertEqual(java.nested_twins(idx, "jdk.incubator.foreign.CLinker.VaList"), [])
        self.assertEqual(java.nested_parents(idx, "jdk.incubator.foreign.CLinker.VaList"),
                         ["jdk.incubator.foreign.VaList"])
        self.assertEqual(java.nested_parents(idx, "jdk.incubator.foreign.VaList"), [])
        self.assertEqual(java.nested_twins(idx, "java.io.File"), [])
        self.assertEqual(java.nested_twins(idx, "java.lang.String"), [])

    @needs_engine
    def test_T51_an_import_of_the_nested_twin_does_not_match_the_top_level_type(self):
        self.maxDiff = None
        scratch = ROOT / "scan-results" / "test-lang-java"
        scratch.mkdir(parents=True, exist_ok=True)
        P = "jdk.incubator.foreign"
        top = "poi-java-sink-reflection--jdk-incubator-foreign-VaList-ofAddress"
        nested = "poi-java-sink-reflection--jdk-incubator-foreign-CLinker-VaList-ofAddress"
        with tempfile.TemporaryDirectory(dir=scratch) as d:
            d = pathlib.Path(d)
            m = d / "jnest.yaml"
            m.write_text("lang: java\nsurface: coverage/java-api-surface.txt\nentries:\n"
                         f"  - {{api: {P}.VaList.ofAddress, role: sink, facet: reflection}}\n"
                         f"  - {{api: {P}.CLinker.VaList.ofAddress, role: sink, facet: reflection}}\n")
            passed, failed, untested = rule_tests(m, d)
            rule = d / "rules" / "jnest" / "poi-sink.yaml"
            ref, call = "Object r = VaList::ofAddress;", "void m() { VaList.ofAddress(null); }"
            cases = {
                (f"import {P}.CLinker.VaList;", ref): [(4, nested)],
                (f"import {P}.CLinker.*;", ref): [(4, nested)],
                (f"import {P}.VaList;", ref): [(4, top)],
                (f"import {P}.*;", ref): [(4, top)],
                (f"import {P}.CLinker.VaList;\nimport {P}.*;", ref): [(5, nested)],
                (f"import {P}.VaList;\nimport {P}.CLinker.*;", ref): [(5, top)],
                (f"import {P}.CLinker.VaList;", call): [(4, nested)],
                (f"import {P}.VaList;", call): [(4, top)],
            }
            got = {}
            for i, (imp, body) in enumerate(cases):
                f = d / f"N{i}.java"
                f.write_text(f"package p;\n{imp}\nclass N{i} {{\n    {body}\n}}\n")
                got[(imp, body)] = scan_ids(rule, f)
        self.assertEqual(got, cases)
        self.assertEqual((failed, untested), ([], []))
        self.assertGreater(passed, 0)


if __name__ == "__main__":
    unittest.main()
