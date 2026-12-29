"""
build/validate.py and schema/map.schema.json with a second language (T5).

`lang/python.py` arrives in slice 10; until then the test registers a stand-in
`lang.python` carrying only what validate reads, VIA_ENUM, with the values
03-program-design.md gives Python (`var` is invalid there, C33).
"""
import pathlib, sys, tempfile, types, unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[2]
try:
    import yaml  # noqa: F401
except ImportError:
    # build/ needs PyYAML; .venv-oracle (make oracle-test) has none and must not
    # get it (C41). make unit runs these with the repo's .venv.
    raise unittest.SkipTest("needs PyYAML: runs under make unit (.venv)")
sys.path.insert(0, str(ROOT / "build"))
import validate  # noqa: E402

SURFACE = """\
# split: module
# package os os
# package os.path os.path
# package subprocess subprocess
os.getcwd\tfunction\tmypy2.3.1\t-\t-
os.path.join\tfunction\tmypy2.3.1\t-\t-
subprocess.Popen.communicate\tmethod\tmypy2.3.1\t-\t-
subprocess.run\tfunction\tmypy2.3.1\t-\t-
"""

MAP = """\
lang: python
surface: {surface}
entries:
  - {{api: subprocess.Popen.communicate, role: source, facet: ipc, via: [{via}]}}
  - {{api: subprocess.run, role: sink, facet: process-exec}}
exclusions:
  - {{match: os.*, as_of: mypy2.3.1, kinds: [function], reason: process state is not data}}
  - {{match: os.path.join, as_of: mypy2.3.1, reason: pure string manipulation}}
"""

STAND_IN = types.ModuleType("lang.python")
STAND_IN.VIA_ENUM = ("typed", "ctor", "import")


class SecondLanguage(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = pathlib.Path(tmp.name)
        (self.dir / "surface.txt").write_text(SURFACE)
        patch = mock.patch.dict(sys.modules, {"lang.python": STAND_IN})
        patch.start()
        self.addCleanup(patch.stop)

    def run_map(self, via):
        path = self.dir / f"{via}.yaml"
        path.write_text(MAP.format(surface=self.dir / "surface.txt", via=via))
        return validate.validate(path)

    def test_python_map_validates_and_via_is_checked_per_language(self):
        self.assertEqual(self.run_map("ctor"), [])
        self.assertEqual(self.run_map("var"), ["entries[0]: via var not valid for python"])

    def test_python_constraints_reject_a_go_version(self):
        path = self.dir / "go-version.yaml"
        path.write_text(MAP.format(surface=self.dir / "surface.txt", via="ctor")
                        .replace("as_of: mypy2.3.1, kinds", "as_of: go1.2, kinds"))
        errs = validate.validate(path)
        self.assertEqual([e.split(":")[1].strip() for e in errs], ["exclusions/0/as_of"], errs)

    def test_go_constraints_reject_python_shapes(self):
        path = self.dir / "go.yaml"
        path.write_text("lang: go\nsurface: coverage/go-api-surface.txt\nentries:\n"
                        "  - {api: net/http.Client.do, role: sink, facet: net-outbound}\n"
                        "exclusions:\n"
                        "  - {match: os.Getpid, as_of: go1, kinds: [function], reason: a process id is not data}\n")
        errs = validate.validate(path)
        self.assertEqual([e.split(":")[1].strip() for e in errs],
                         ["entries/0/api (net/http.Client.do)", "exclusions/0/kinds/0"], errs)

    def test_every_go_map_still_validates(self):
        maps = [ROOT / "maps/go.yaml"] + sorted((ROOT / "maps").glob("go-ext-*.yaml"))
        self.assertGreater(len(maps), 1)
        for m in maps:
            self.assertEqual(validate.validate(m), [], m.name)


JAVA_SURFACE = """\
# split: module
# package java.io java.base
# package java.lang java.base
java.io.BufferedWriter\tclass\tjdk27\t-\tbases=java.io.Writer
java.io.BufferedWriter.write\tmethod\tjdk27\t-\treturns=void
java.io.Writer\tclass\tjdk27\t-\tbases=java.lang.Object
java.io.Writer.write\tmethod\tjdk27\t-\treturns=void
java.lang.Object\tclass\tjdk27\t-\t-
"""


class JavaOverrides(unittest.TestCase):
    """C27(2): an entry overriding a mapped parent carries its labels or says why not"""

    def run_map(self, extra):
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            (d / "surface.txt").write_text(JAVA_SURFACE)
            path = d / "java.yaml"
            path.write_text(f"lang: java\nsurface: {d / 'surface.txt'}\nentries:\n"
                            "  - {api: java.io.BufferedWriter.write, role: sink, facet: log-write" + extra + "}\n"
                            "  - {api: java.io.Writer.write, role: sink, facet: file-write}\n"
                            "exclusions:\n"
                            "  - {match: java.lang.Object, as_of: jdk27, reason: the root of every class}\n")
            return validate.validate(path)

    def test_T24_an_override_with_other_labels_needs_differs(self):
        errs = self.run_map("")
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("entries[0] java.io.BufferedWriter.write", errs[0])
        self.assertIn("java.io.Writer.write", errs[0])
        self.assertEqual(self.run_map(", differs: a buffered writer is assumed to wrap a log"), [])


class JavaOverrideParent(unittest.TestCase):
    """C27(2): the parent is the most specific mapped supertype, not the first
    one `bases=` happens to list"""

    def test_T24_the_parent_is_the_sub_interface_in_a_diamond(self):
        path = ROOT / "scan-results" / "test-validate-java.yaml"
        path.parent.mkdir(exist_ok=True)
        self.addCleanup(lambda: path.unlink(missing_ok=True))
        path.write_text(
            "lang: java\nsurface: coverage/java-api-surface.txt\nentries:\n"
            "  - {api: java.nio.channels.Channel.close, role: sink, facet: file-write}\n"
            "  - {api: java.nio.channels.InterruptibleChannel.close, role: sink, facet: process-exec, "
            "differs: interruptible close is labelled apart here}\n"
            "  - {api: java.nio.channels.spi.AbstractInterruptibleChannel.close, role: sink, facet: process-exec}\n")
        self.assertEqual(validate.validate(path), [])
        path.write_text(path.read_text().replace(
            "AbstractInterruptibleChannel.close, role: sink, facet: process-exec",
            "AbstractInterruptibleChannel.close, role: sink, facet: file-write"))
        errs = validate.validate(path)
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("overrides java.nio.channels.InterruptibleChannel.close", errs[0])


class JavaEnumType(unittest.TestCase):

    def test_T23_an_enum_type_entry_is_refused_it_has_no_site(self):
        path = ROOT / "scan-results" / "test-validate-java-enum.yaml"
        path.parent.mkdir(exist_ok=True)
        self.addCleanup(lambda: path.unlink(missing_ok=True))
        path.write_text("lang: java\nsurface: coverage/java-api-surface.txt\nentries:\n"
                        "  - {api: java.nio.file.attribute.PosixFilePermission, role: config, facet: permission}\n")
        errs = validate.validate(path)
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("entries[0] java.nio.file.attribute.PosixFilePermission: an enum type", errs[0])


JS_SURFACE = "coverage/javascript-api-surface.txt"


def js_map(name, entries, exclusions=""):
    """a JS map under scan-results/ (removed by the caller's cleanup) -> its path"""
    path = ROOT / "scan-results" / f"test-validate-js-{name}.yaml"
    path.parent.mkdir(exist_ok=True)
    path.write_text(f"lang: javascript\nsurface: {JS_SURFACE}\nentries:\n{entries}"
                    + (f"exclusions:\n{exclusions}" if exclusions else ""))
    return path


class JavaScriptSchema(unittest.TestCase):
    """the schema's javascript branch (js-map 03 `schema/map.schema.json`, C40)"""

    def check(self, name, entries, exclusions=""):
        path = js_map(name, entries, exclusions)
        self.addCleanup(lambda: path.unlink(missing_ok=True))
        return validate.validate(path)

    def test_JS_T28_ids_with_slash_dollar_colon_and_percent_are_valid_globs_only_in_exclusions(self):
        ok = ("  - {api: fs/promises.readFile, role: sink, facet: file-read}\n"
              "  - {api: http.IncomingMessage.event:data, role: source, facet: network}\n"
              "  - {api: inspector.Session.event:Debugger%2Epaused, role: source, facet: ipc}\n")
        self.assertEqual(self.check("ok", ok, "  - {match: fs.*, as_of: node26, reason: a glob over one module}\n"), [])

    def test_JS_T28_a_glob_or_bracket_in_an_api_and_a_jdk_as_of_are_invalid(self):
        for name, api in (("star", "fs.*"), ("bracket", "x[0]"), ("query", "fs.read?ile")):
            errs = self.check(name, f"  - {{api: '{api}', role: sink, facet: file-read}}\n")
            self.assertEqual([e.split(":")[1].strip() for e in errs], [f"entries/0/api ({api})"], errs)
        errs = self.check("jdk", "  - {api: fs.readFile, role: sink, facet: file-read}\n",
                          "  - {match: fs.*, as_of: jdk27, reason: a glob over one module}\n")
        self.assertEqual([e.split(":")[1].strip() for e in errs], ["exclusions/0/as_of"], errs)
        errs = self.check("kind", "  - {api: fs.readFile, role: sink, facet: file-read}\n",
                          "  - {match: fs.*, as_of: node26, kinds: [field], reason: a glob over one module}\n")
        self.assertEqual([e.split(":")[1].strip() for e in errs], ["exclusions/0/kinds/0"], errs)

    def test_JS_T28_every_committed_surface_id_fits_the_api_pattern(self):
        import json, re
        schema = json.loads((ROOT / "schema/map.schema.json").read_text())
        branch = next(b for b in schema["allOf"] if b["if"]["properties"]["lang"]["const"] == "javascript")
        rx = re.compile(branch["then"]["properties"]["entries"]["items"]["properties"]["api"]["pattern"])
        ids = [ln.split("\t", 1)[0] for ln in (ROOT / JS_SURFACE).read_text().splitlines()
               if ln and not ln.startswith("#")]
        self.assertGreater(len(ids), 17000)
        self.assertEqual([i for i in ids if not rx.search(i)], [])

    def test_JS_T28_every_existing_map_still_validates(self):
        maps = sorted(p for p in (ROOT / "maps").glob("*.yaml") if not p.name.startswith("javascript"))
        self.assertGreater(len(maps), 10)
        for m in maps:
            self.assertEqual(validate.validate(m), [], m.name)

    def test_JS_T29_differs_is_valid_on_javascript_and_still_invalid_on_go_and_python(self):
        errs = self.check("differs", "  - {api: fs.WriteStream.write, role: sink, facet: file-write, "
                                     "differs: a stated reason for the subclass}\n")
        self.assertEqual(errs, [])
        for lang, surface, api in (("go", "coverage/go-api-surface.txt", "os.WriteFile"),
                                   ("python", "coverage/python-api-surface.txt", "os.remove")):
            path = ROOT / "scan-results" / f"test-validate-js-differs-{lang}.yaml"
            self.addCleanup(lambda p=path: p.unlink(missing_ok=True))
            path.write_text(f"lang: {lang}\nsurface: {surface}\nentries:\n"
                            f"  - {{api: {api}, role: sink, facet: file-write, differs: a stated reason here}}\n")
            errs = validate.validate(path)
            self.assertEqual([e.split(":")[1].strip() for e in errs], [f"entries/0 ({api})"], (lang, errs))

    def test_JS_T29_skip_literal_is_valid_on_javascript_only(self):
        # C94 (code re-review finding 1): the literal exclusion is its own field
        errs = self.check("skip", "  - {api: globalThis.require, role: sink, facet: code-eval, skip_literal: [0]}\n")
        self.assertEqual(errs, [])
        for lang, surface, api in (("go", "coverage/go-api-surface.txt", "os.WriteFile"),
                                   ("python", "coverage/python-api-surface.txt", "os.remove"),
                                   ("java", "coverage/java-api-surface.txt", "java.io.File.delete")):
            path = ROOT / "scan-results" / f"test-validate-js-skip-{lang}.yaml"
            self.addCleanup(lambda p=path: p.unlink(missing_ok=True))
            path.write_text(f"lang: {lang}\nsurface: {surface}\nentries:\n"
                            f"  - {{api: {api}, role: sink, facet: file-write, skip_literal: [0]}}\n")
            errs = validate.validate(path)
            self.assertEqual([e.split(":")[1].strip() for e in errs], [f"entries/0 ({api})"], (lang, errs))


class JavaScriptInherited(unittest.TestCase):
    """C34 (2): an inherited subclass row carries its parent's labels, or says why not"""

    def check(self, name, entries, exclusions=""):
        path = js_map(name, entries, exclusions)
        self.addCleanup(lambda: path.unlink(missing_ok=True))
        return validate.validate(path)

    PARENT = "  - {api: stream.Writable.write, role: sink, facet: net-outbound}\n"

    def test_JS_T25_an_inherited_row_with_other_labels_needs_differs(self):
        errs = self.check("inh", "  - {api: fs.WriteStream.write, role: sink, facet: file-write}\n" + self.PARENT)
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("entries[0] fs.WriteStream.write", errs[0])
        self.assertIn("stream.Writable.write (sink/net-outbound)", errs[0])
        self.assertIn("(sink/file-write)", errs[0])
        self.assertEqual(self.check("inh-differs", "  - {api: fs.WriteStream.write, role: sink, facet: file-write, "
                                                   "differs: a file stream writes to a file}\n" + self.PARENT), [])
        self.assertEqual(self.check("inh-same", "  - {api: fs.WriteStream.write, role: sink, facet: net-outbound}\n"
                                                + self.PARENT), [])

    def test_JS_T25_an_inherited_row_excluded_under_a_mapped_parent_is_an_error(self):
        errs = self.check("inh-excl", self.PARENT,
                          "  - {match: fs.WriteStream.write, as_of: node26, reason: excluded for the test}\n")
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("fs.WriteStream.write", errs[0])
        self.assertIn("excluded", errs[0])
        self.assertIn("stream.Writable.write", errs[0])
        # unreviewed is not excluded: coverage reports it, validate does not
        self.assertEqual(self.check("inh-unrev", self.PARENT), [])


EX_FIX = ROOT / "tests/tools/fixtures/express-map"


class ExpressCrossSurface(unittest.TestCase):
    """express-map 03 `build/validate.py`: an Express map against its own surface and the
    Node surface (BASE_SURFACE) and map (C17-C19, C25, C67; E26, E26b, E27, E28)"""

    def variant(self, surface_edit=None, map_edit=None):
        """the fixture map and surface, edited, in a temporary directory -> validate's errors"""
        d = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(lambda: [p.unlink() for p in d.iterdir()] and None or d.rmdir())
        surface = (EX_FIX / "surface.txt").read_text()
        doc = (EX_FIX / "map.yaml").read_text().replace("tests/tools/fixtures/express-map/surface.txt", str(d / "surface.txt"))
        if surface_edit:
            surface = surface_edit(surface)
        if map_edit:
            doc = map_edit(doc)
        (d / "surface.txt").write_text(surface)
        (d / "map.yaml").write_text(doc)
        return validate.validate(d / "map.yaml")

    def test_EX_E26_cross_surface_bases_absent_cyclic_or_relabelled_are_refused(self):
        self.assertEqual(self.variant(), [])
        errs = self.variant(map_edit=lambda m: m.replace("{api: express.Request.url, role: source, facet: http-request}",
                                                         "{api: express.Request.url, role: source, facet: network}"))
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("express.Request.url", errs[0])
        self.assertIn("http.IncomingMessage.url", errs[0])
        errs = self.variant(surface_edit=lambda s: s.replace("bases=http.ServerResponse", "bases=http.NoSuchClass"))
        self.assertTrue(any("express.Response" in e and "http.NoSuchClass" in e for e in errs), errs)
        errs = self.variant(surface_edit=lambda s: s.replace("express.IRouter\tinterface\texpress4\t-\t-",
                                                             "express.IRouter\tinterface\texpress4\t-\tbases=express.Application"))
        self.assertTrue(any("cycle" in e and "express.Application" in e for e in errs), errs)

    def test_EX_E26b_parent_labels_come_from_the_node_map(self):
        node = {e["api"]: e for e in yaml.safe_load((ROOT / "maps/javascript.yaml").read_text())["entries"]}
        self.assertEqual((node["http.IncomingMessage.url"]["role"], node["http.IncomingMessage.url"]["facet"]),
                         ("source", "http-request"))
        self.assertEqual(self.variant(), [])
        relabel = lambda m: m.replace("{api: express.Response.end, role: sink, facet: html-render, args: [0]}",
                                      "{api: express.Response.end, role: sink, facet: file-write, args: [0]}")
        errs = self.variant(map_edit=relabel)
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("express.Response.end", errs[0])
        self.assertIn("http.ServerResponse.end (sink/html-render)", errs[0])
        self.assertEqual(self.variant(map_edit=lambda m: relabel(m).replace(
            "facet: file-write, args: [0]}", "facet: file-write, args: [0], differs: a stated reason for the test}")), [])

    def test_EX_E27_callback_rows_off_the_grammar_or_outside_both_surfaces_are_refused(self):
        self.assertEqual(self.variant(), [])                  # the fixture's arity-5 run with `-` types is valid
        good = "callback=1:5=express.Request,express.Response,express.NextFunction,-,-"
        for bad in ("callback=1+:2=$X,express.Response", "callback=1:6=-,-,-,-,-,-",
                    "callback=1:2=express.Request,express.Response,express.NextFunction",
                    "callback=1:5=express.Request,express.Nope,express.NextFunction,-,-"):
            errs = self.variant(surface_edit=lambda s, bad=bad: s.replace(good, bad))
            self.assertEqual(len(errs), 1, (bad, errs))
            self.assertIn("express.Application.param", errs[0])

    def test_EX_E28_an_express_surface_sharing_an_id_with_the_node_surface_is_refused(self):
        import subprocess
        shared = lambda s: s.replace("# package express express\n", "# package express express\n# package http http\n") \
            + "http.IncomingMessage\tclass\texpress4\t-\t-\n"
        errs = self.variant(surface_edit=shared)
        self.assertTrue(any("http.IncomingMessage" in e and "Node surface" in e for e in errs), errs)
        d = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(lambda: [p.unlink() for p in d.iterdir()] and None or d.rmdir())
        (d / "surface.txt").write_text(shared((EX_FIX / "surface.txt").read_text()))
        (d / "map.yaml").write_text((EX_FIX / "map.yaml").read_text().replace(
            "tests/tools/fixtures/express-map/surface.txt", str(d / "surface.txt")))
        p = subprocess.run([sys.executable, "build/validate.py", str(d / "map.yaml")], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(p.returncode, 1, p.stderr)


PHP_SURFACE = "coverage/php-api-surface.txt"
PHP_FIX = ROOT / "tests" / "tools" / "fixtures" / "php-map"


def php_map(test, name, entries, exclusions="", lang="php", surface=PHP_SURFACE):
    """a map under scan-results/, removed at the test's cleanup -> its path"""
    path = ROOT / "scan-results" / f"test-validate-php-{name}.yaml"
    path.parent.mkdir(exist_ok=True)
    test.addCleanup(lambda: path.unlink(missing_ok=True))
    path.write_text(f"lang: {lang}\nsurface: {surface}\nentries:\n{entries}"
                    + (f"exclusions:\n{exclusions}" if exclusions else ""))
    return path


def where(errs):
    """the schema error locations: 'schema: entries/0/api (x): …' -> 'entries/0/api (x)'"""
    return [e.split(":")[1].strip() for e in errs]


class PhpSchema(unittest.TestCase):
    """the schema's php branch (php-map 03 `schema/map.schema.json`; C29, C42, C55)"""

    def test_PHP_P6_the_php_branch_admits_every_surface_id_and_refuses_globs_other_versions_and_kinds(self):
        import json, re
        schema = json.loads((ROOT / "schema/map.schema.json").read_text())
        branch = next(b for b in schema["allOf"] if b["if"]["properties"]["lang"]["const"] == "php")
        rx = re.compile(branch["then"]["properties"]["entries"]["items"]["properties"]["api"]["pattern"])
        ids = [ln.split("\t", 1)[0] for ln in (ROOT / PHP_SURFACE).read_text().splitlines()
               if ln and not ln.startswith("#")]
        self.assertGreater(len(ids), 5000)
        self.assertEqual([i for i in ids if not rx.search(i)], [])
        for api in ("random.Random\\Randomizer.getInt", "superglobals.$_GET", "stream.php://input",
                    "stream.compress.zlib://", "stream.tlsv1.0://", "language.include"):
            self.assertTrue(rx.search(api), api)
        for api in ("standard.ex*c", "standard.ex?c", "standard.e[x]ec", "exec"):
            self.assertFalse(rx.search(api), api)
        ok = ("  - {api: standard.exec, role: sink, facet: process-exec}\n"
              "  - {api: language.include, role: sink, facet: code-eval, skip_literal: [0]}\n"
              "  - {api: SPL.SplFileObject.fgets, role: source, facet: file-read, "
              "differs: a stated reason for the subclass}\n")
        self.assertEqual(validate.validate(php_map(self, "ok", ok, "  - {match: standard.*, as_of: php8.6, "
                                                                     "kinds: [function], reason: a glob over one module}\n")), [])
        bad_api = "  - {api: 'standard.ex*c', role: sink, facet: process-exec}\n"
        self.assertEqual(where(validate.validate(php_map(self, "star", bad_api))), ["entries/0/api (standard.ex*c)"])
        one = "  - {api: standard.exec, role: sink, facet: process-exec}\n"
        for name, ex, at in (("node", "  - {match: standard.*, as_of: node22, reason: a glob over one module}\n",
                              "exclusions/0/as_of"),
                             ("short", "  - {match: standard.*, as_of: php8, reason: a glob over one module}\n",
                              "exclusions/0/as_of"),
                             ("field", "  - {match: standard.*, as_of: php8.6, kinds: [field], reason: a glob over one module}\n",
                              "exclusions/0/kinds/0")):
            self.assertEqual(where(validate.validate(php_map(self, name, one, ex))), [at], name)
        # skip_literal and differs stay refused where they were (go, python; skip_literal on java)
        for lang, surface, api, field in (("go", "coverage/go-api-surface.txt", "os.WriteFile", "differs: a stated reason here"),
                                          ("go", "coverage/go-api-surface.txt", "os.WriteFile", "skip_literal: [0]"),
                                          ("python", "coverage/python-api-surface.txt", "os.remove", "differs: a stated reason here"),
                                          ("python", "coverage/python-api-surface.txt", "os.remove", "skip_literal: [0]"),
                                          ("java", "coverage/java-api-surface.txt", "java.io.File.delete", "skip_literal: [0]")):
            path = php_map(self, f"{lang}-{field[:4]}", f"  - {{api: {api}, role: sink, facet: file-write, {field}}}\n",
                           lang=lang, surface=surface)
            self.assertEqual(where(validate.validate(path)), [f"entries/0 ({api})"], (lang, field))



def validate_cli(test, path):
    """build/validate.py on one map -> CompletedProcess"""
    import subprocess
    return subprocess.run([sys.executable, "build/validate.py", str(path)], cwd=ROOT, capture_output=True, text=True)


class PhpEntries(unittest.TestCase):
    """php.check_entries, reached by validate.py's language hook: C55's three refusals"""

    def test_PHP_P7_a_bases_target_absent_from_the_surface_or_a_bases_cycle_is_refused_naming_the_id(self):
        p = validate_cli(self, PHP_FIX / "p7-absent.yaml")
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertIn("SPL.SplFileObject: bases=SPL.NoSuchBase_q7 is not a surface id (C55 (1))", p.stderr)
        p = validate_cli(self, PHP_FIX / "p7-cycle.yaml")
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertIn("SPL.Cycle_a: its bases= chain is a cycle (C55 (1))", p.stderr)
        self.assertIn("SPL.Cycle_b: its bases= chain is a cycle (C55 (1))", p.stderr)
        self.assertEqual(validate_cli(self, PHP_FIX / "tracer.yaml").returncode, 0)

    def test_PHP_P8_a_redeclared_member_labelled_apart_from_its_mapped_parent_needs_differs(self):
        p = validate_cli(self, PHP_FIX / "p8-differs.yaml")
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertIn("entries[1] SPL.SplTempFileObject.fgets: overrides SPL.SplFileObject.fgets (source/file-read) "
                      "with other labels (source/ipc)", p.stderr)
        text = (PHP_FIX / "p8-differs.yaml").read_text()
        self.assertIn("facet: ipc}", text)
        path = php_map(self, "differs", text.split("entries:\n", 1)[1].replace(
            "facet: ipc}", "facet: ipc, differs: a temp file's lines are this process's own}"),
            surface="tests/tools/fixtures/php-map/spl-surface.txt")
        p = validate_cli(self, path)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        # the same labels need no reason
        path = php_map(self, "same", text.split("entries:\n", 1)[1].replace("facet: ipc}", "facet: file-read}"),
                       surface="tests/tools/fixtures/php-map/spl-surface.txt")
        self.assertEqual(validate_cli(self, path).returncode, 0)

    def test_PHP_P9_a_stream_name_outside_the_url_pattern_is_refused_and_one_inside_it_accepted(self):
        p = validate_cli(self, PHP_FIX / "p9-streams.yaml")
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        errs = [ln for ln in p.stderr.splitlines() if ln.strip()]
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("stream.PHP://x: the stream name PHP://x is outside "
                      "^[a-z][a-z0-9.+-]*://[A-Za-z0-9/._-]*$ (C36, C55 (3))", errs[0])
        self.assertNotIn("compress.zlib", p.stderr)


CS_SURFACE = "tests/tools/fixtures/csharp-map/surface.txt"


class CsharpSchema(unittest.TestCase):
    """the schema's csharp branch (csharp-map 03 `schema/map.schema.json`; C26, C69, C76)"""

    def test_CS_S3_the_csharp_branch_admits_arity_and_operator_ids_and_refuses_globs_versions_and_kinds(self):
        import json, re
        schema = json.loads((ROOT / "schema/map.schema.json").read_text())
        self.assertEqual(schema["allOf"][-1]["if"]["properties"]["lang"]["const"], "csharp")
        self.assertIn("csharp", schema["properties"]["lang"]["enum"])
        branch = schema["allOf"][-1]
        rx = re.compile(branch["then"]["properties"]["entries"]["items"]["properties"]["api"]["pattern"])
        for api in ("System.Collections.Generic.List`1.Add", "System.Decimal.op_Addition", "csharp.function_pointer",
                    "csharp.__arglist", "System.Collections.Generic.Dictionary`2.KeyCollection.Count"):
            self.assertTrue(rx.search(api), api)
        for api in ("System.*", "System.IO.File.Read?llText", "System.IO.[F]ile", "List<int>.Add", "System.List`0.Add",
                    "System.Func`1,2", "Outer+Inner.M", "File", "System.IO.File.", "System..File"):
            self.assertFalse(rx.search(api), api)
        ok = ("  - {api: 'System.Collections.Generic.List`1.Add', role: sink, facet: file-write, "
              "differs: a stated reason for the subclass}\n"
              "  - {api: System.Decimal.op_Addition, role: sink, facet: file-write}\n")
        excl = ("  - {match: System.IO.File.ReadAllText, as_of: netcoreapp3.1, kinds: [method], reason: one id by name}\n"
                "  - {match: csharp.function_pointer, as_of: net11.0, kinds: [construct], reason: one construct id}\n")
        path = php_map(self, "cs-ok", ok, excl, lang="csharp", surface=CS_SURFACE)
        self.assertEqual(validate.validate(path), [])
        for name, ents, ex, at in (
                ("cs-glob", "  - {api: 'System.*', role: sink, facet: file-write}\n", "", "entries/0/api (System.*)"),
                ("cs-generic", "  - {api: 'List<int>.Add', role: sink, facet: file-write}\n", "",
                 "entries/0/api (List<int>.Add)"),
                ("cs-skip", "  - {api: System.Decimal.op_Addition, role: sink, facet: file-write, skip_literal: [0]}\n", "",
                 "entries/0 (System.Decimal.op_Addition)"),
                ("cs-net12", ok, "  - {match: System.IO.*, as_of: net12, reason: a glob over one namespace}\n",
                 "exclusions/0/as_of"),
                ("cs-net5", ok, "  - {match: System.IO.*, as_of: net5, reason: a glob over one namespace}\n",
                 "exclusions/0/as_of"),
                ("cs-ctor", ok, "  - {match: System.IO.*, as_of: net11.0, kinds: [constructor], reason: a glob over one "
                                "namespace}\n", "exclusions/0/kinds/0")):
            path = php_map(self, name, ents, ex, lang="csharp", surface=CS_SURFACE)
            self.assertEqual(where(validate.validate(path)), [at], name)
        # every committed map is still valid
        for m in sorted((ROOT / "maps").glob("*.yaml")):
            self.assertEqual(validate.validate(m), [], m.name)


if __name__ == "__main__":
    unittest.main()
