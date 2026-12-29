"""
build/common.py on a module-split (Python) surface: T2, T3.
"""
import os, pathlib, re, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
try:
    import yaml  # noqa: F401
except ImportError:
    # build/ needs PyYAML; .venv-oracle (make oracle-test) has none and must not
    # get it (C41). make unit runs these with the repo's .venv.
    raise unittest.SkipTest("needs PyYAML: runs under make unit (.venv)")
sys.path.insert(0, str(ROOT / "build"))
import common  # noqa: E402

SPLIT = """\
# split: module
# package os os
# package os.path os.path
# package subprocess subprocess
os.getcwd\tfunction\tmypy2.3.1\t-\t-
os.path.join\tfunction\tmypy2.3.1\t-\t-
"""


def write(text):
    fd, path = tempfile.mkstemp(suffix=".txt")
    with os.fdopen(fd, "w") as f:
        f.write(text)
    return path


class ModuleSplit(unittest.TestCase):
    def setUp(self):
        self.path = write(SPLIT)
        self.addCleanup(os.unlink, self.path)

    def test_split_surface_assigns_each_id_its_longest_declared_module(self):
        s = common.load_surface(self.path)
        self.assertEqual((s["os.path.join"].pkg, s["os.path.join"].name), ("os.path", "join"))
        self.assertEqual((s["os.getcwd"].pkg, s["os.getcwd"].name), ("os", "getcwd"))
        self.assertNotIn("os.path", common.PKG_NAMES)      # split surfaces record no Go names
        self.assertEqual(common.split_api("os.path.join", frozenset({"os", "os.path"})),
                         ("os.path", "join"))

    def test_split_surface_refuses_an_id_with_no_declared_module(self):
        path = write(SPLIT + "shutil.rmtree\tfunction\tmypy2.3.1\t-\t-\n")
        self.addCleanup(os.unlink, path)
        with self.assertRaisesRegex(ValueError, rf"^{re.escape(path)}:7: no declared module for shutil\.rmtree$"):
            common.load_surface(path)

    def test_split_surface_refuses_a_module_declared_after_items(self):
        # os.path.join would split as ('os', 'path.join') before os.path is declared
        path = write("# split: module\n# package os os\n"
                     "os.path.join\tfunction\tmypy2.3.1\t-\t-\n# package os.path os.path\n")
        self.addCleanup(os.unlink, path)
        with self.assertRaisesRegex(ValueError, rf"^{re.escape(path)}:4: # package after items$"):
            common.load_surface(path)


class VersionsAndGlobs(unittest.TestCase):
    PACKAGES = frozenset({"os", "os.path", "subprocess"})

    def setUp(self):
        path = write(SPLIT)
        self.addCleanup(os.unlink, path)
        self.surface = common.load_surface(path)

    def test_mypy_versions_order_numerically(self):
        self.assertLess(common.vkey("mypy2.3.1"), common.vkey("mypy2.4.0"))
        self.assertLess(common.vkey("go1.2"), common.vkey("go1.25"))
        self.assertEqual(common.vkey("go1"), common.vkey("go1.0"))
        with self.assertRaisesRegex(ValueError, "bad version"):
            common.vkey("2.3.1")

    def test_T23_jdk_versions_order_numerically_and_only_among_themselves(self):
        self.assertLess(common.vkey("jdk9"), common.vkey("jdk27"))
        self.assertEqual(common.vkey("jdk27")[0], "jdk")
        for other in ("go1.27", "v27.0.0", "mypy27.0.0"):
            self.assertNotEqual(common.vkey(other)[0], "jdk")
        with self.assertRaisesRegex(ValueError, "bad version"):
            common.vkey("jdk27.1")
        sym = common.Sym("java.lang.Object.wait", "method", "jdk27", "-", "-", frozenset({"java.lang"}))
        ex = {"match": "java.lang.Object.*", "reason": "r" * 10, "as_of": "jdk27"}
        self.assertIs(common.excluded_by(sym, [ex], frozenset({"java.lang"})), ex)
        self.assertEqual(common.NAME_KINDS["java"], ("method", "field", "enum-constant"))

    def test_a_glob_never_compares_versions_of_different_formats(self):
        sym = common.Sym("os.getcwd", "function", "go1.2", "-", "-", self.PACKAGES)
        ex = {"match": "os.*", "reason": "r" * 10, "as_of": "mypy2.3.1"}
        with self.assertRaisesRegex(ValueError, r"^os\.getcwd: since go1\.2 and as_of mypy2\.3\.1 "
                                                r"are different version formats$"):
            common.excluded_by(sym, [ex], self.PACKAGES)

    def test_a_module_glob_covers_its_own_module_only(self):
        getcwd, join = self.surface["os.getcwd"], self.surface["os.path.join"]
        self.assertTrue(common.glob_covers("os.*", getcwd, self.PACKAGES))
        self.assertFalse(common.glob_covers("os.*", join, self.PACKAGES))
        self.assertTrue(common.glob_covers("os.path.*", join, self.PACKAGES))
        ex = [{"match": "os.*", "reason": "r" * 10, "as_of": "mypy2.3.1"}]
        self.assertIs(common.excluded_by(getcwd, ex, self.PACKAGES), ex[0])
        self.assertIsNone(common.excluded_by(join, ex, self.PACKAGES))
        self.assertEqual(common.pkg_of_pattern("os.path.join*", self.PACKAGES), "os.path")

    def test_a_glob_must_start_with_a_declared_module(self):
        for pat in ("os*", "*"):
            with self.assertRaisesRegex(ValueError, rf"^{re.escape(pat)}: glob must start with a declared module$"):
                common.glob_covers(pat, self.surface["os.getcwd"], self.PACKAGES)


class PythonNameGroups(unittest.TestCase):
    """T8 (C43): `via: import` members sharing a module, a member name and a label
    form one name group; the first id is the one that keeps the name shape."""

    def test_same_named_import_members_of_one_module_form_one_group(self):
        path = write("# split: module\n# package sqlite3 sqlite3\n"
                     "sqlite3.Connection.execute\tmethod\tmypy2.3.1\t-\t-\n"
                     "sqlite3.Cursor.execute\tmethod\tmypy2.3.1\t-\t-\n"
                     "sqlite3.Cursor.fetchone\tmethod\tmypy2.3.1\t-\t-\n")
        self.addCleanup(os.unlink, path)
        surface = common.load_surface(path)
        via = ["ctor", "typed", "import"]
        doc = {"lang": "python", "entries": [
            {"api": "sqlite3.Cursor.execute", "role": "sink", "facet": "sql", "via": via},
            {"api": "sqlite3.Connection.execute", "role": "sink", "facet": "sql", "via": via},
            {"api": "sqlite3.Cursor.fetchone", "role": "source", "facet": "database", "via": via}]}
        self.assertEqual(common.name_groups(doc, surface), {
            ("sqlite3", "execute", "sink", "sql"): ["sqlite3.Connection.execute", "sqlite3.Cursor.execute"],
            ("sqlite3", "fetchone", "source", "database"): ["sqlite3.Cursor.fetchone"]})


class JavaScriptVersionsAndNames(unittest.TestCase):

    def test_JS_T26_node_versions_order_numerically_and_only_among_themselves(self):
        self.assertLess(common.vkey("node22"), common.vkey("node26"))
        self.assertLess(common.vkey("node9"), common.vkey("node22"))
        self.assertEqual(common.vkey("node24"), ("node", (24,)))
        with self.assertRaisesRegex(ValueError, "bad version"):
            common.vkey("node22.1")
        sym = common.Sym("fs.readFile", "function", "node22", "-", "-", frozenset({"fs"}))
        ex = {"match": "fs.*", "reason": "r" * 10, "as_of": "jdk27"}
        with self.assertRaisesRegex(ValueError, r"^fs\.readFile: since node22 and as_of jdk27 "
                                                r"are different version formats$"):
            common.excluded_by(sym, [ex], frozenset({"fs"}))
        ex = {"match": "fs.*", "reason": "r" * 10, "as_of": "node26"}
        self.assertIs(common.excluded_by(sym, [ex], frozenset({"fs"})), ex)

    def test_JS_T27_name_groups_on_a_javascript_map_with_an_import_entry(self):
        path = write("# split: module\n# package fs fs\n# package stream stream\n"
                     "fs.WriteStream.write\tmethod\tnode22\t-\tinherited\n"
                     "stream.Writable.write\tmethod\tnode22\t-\t-\n"
                     "stream.Readable.event:data\tevent\tnode22\t-\t-\n")
        self.addCleanup(os.unlink, path)
        surface = common.load_surface(path)
        doc = {"lang": "javascript", "entries": [
            {"api": "stream.Writable.write", "role": "sink", "facet": "file-write", "via": ["import"]},
            {"api": "fs.WriteStream.write", "role": "sink", "facet": "file-write", "via": ["typed"]},
            {"api": "stream.Readable.event:data", "role": "source", "facet": "network", "via": ["import"]}]}
        self.assertEqual(common.name_groups(doc, surface), {
            ("stream", "write", "sink", "file-write"): ["stream.Writable.write"],
            ("stream", "event:data", "source", "network"): ["stream.Readable.event:data"]})
        self.assertEqual(common.NAME_KINDS["javascript"], ("method", "property", "event"))


class ExpressVersions(unittest.TestCase):
    """express-map 03 `build/common.py`, `schema/map.schema.json` (E16)"""

    def test_EX_E16_express_majors_order_and_validate_as_of(self):
        import json, jsonschema
        self.assertLess(common.vkey("express4"), common.vkey("express5"))
        self.assertEqual(common.vkey("express5"), ("express", (5,)))
        self.assertEqual(common.vkey("node22"), ("node", (22,)))
        sym = common.Sym("express.query", "function", "express4", "-", "removed=express5", frozenset({"express"}))
        with self.assertRaisesRegex(ValueError, "different version formats"):
            common.excluded_by(sym, [{"match": "express.*", "reason": "r" * 10, "as_of": "node26"}], frozenset({"express"}))
        schema = json.loads((ROOT / "schema/map.schema.json").read_text())
        doc = {"lang": "javascript", "surface": "coverage/javascript-ext-express-api-surface.txt",
               "entries": [{"api": "express.Request.body", "role": "source", "facet": "http-request"}],
               "exclusions": [{"match": "express.query", "as_of": "express5", "reason": "a reason for the test"}]}
        self.assertEqual([e.message for e in jsonschema.Draft202012Validator(schema).iter_errors(doc)], [])
        doc["exclusions"][0]["as_of"] = "expressive5"
        self.assertNotEqual([e.message for e in jsonschema.Draft202012Validator(schema).iter_errors(doc)], [])


class PhpVersionsAndNames(unittest.TestCase):
    """php-map 03 `build/common.py` (P1, P2)"""

    def test_PHP_P1_php_versions_order_numerically_and_only_among_themselves(self):
        self.assertLess(common.vkey("php7.4"), common.vkey("php8.6"))
        self.assertLess(common.vkey("php8.6"), common.vkey("php8.10"))
        self.assertEqual(common.vkey("php8.6"), ("php", (8, 6)))
        for bad in ("php8", "php8.6.1", "php", "php8.x", "php 8.6"):
            with self.assertRaisesRegex(ValueError, "bad version", msg=bad):
                common.vkey(bad)
        sym = common.Sym("standard.exec", "function", "node22", "-", "-", frozenset({"standard"}))
        ex = {"match": "standard.*", "reason": "r" * 10, "as_of": "php8.6"}
        with self.assertRaisesRegex(ValueError, r"^standard\.exec: since node22 and as_of php8\.6 "
                                                r"are different version formats$"):
            common.excluded_by(sym, [ex], frozenset({"standard"}))
        sym = common.Sym("standard.exec", "function", "php7.4", "-", "-", frozenset({"standard"}))
        self.assertIs(common.excluded_by(sym, [ex], frozenset({"standard"})), ex)

    def test_PHP_P2_name_kinds_for_php_are_method_and_property(self):
        self.assertEqual(common.NAME_KINDS["php"], ("method", "property"))


class ExpressCallback(unittest.TestCase):
    """express-map 03 `build/common.py` parse_callback / format_callback (C61 (c), C62; E27)"""

    def test_EX_E27_callback_parser_round_trips_every_committed_row_and_refuses_bad_text(self):
        A = ("2=express.Request,express.Response/3=express.Request,express.Response,express.NextFunction"
             "/4=-,express.Request,express.Response,express.NextFunction")
        runs = common.parse_callback(f"0+:{A}|1+:{A}")
        self.assertEqual([(r.first, r.rest, sorted(r.arities)) for r in runs], [(0, True, [2, 3, 4]), (1, True, [2, 3, 4])])
        self.assertEqual(runs[1].arities[4], ("-", "express.Request", "express.Response", "express.NextFunction"))
        p = common.parse_callback("1:5=express.Request,express.Response,express.NextFunction,-,-")
        self.assertEqual((p[0].first, p[0].rest, p[0].arities), (1, False, {5: ("express.Request", "express.Response",
                                                                               "express.NextFunction", "-", "-")}))
        for bad in ("", "1+:2=$X,express.Response", "1:6=-,-,-,-,-,-", "1:1=express.Request",
                    "1:2=express.Request,express.Response,express.NextFunction",      # a parameter past the arity
                    "1+:3=-,-,-/2=-,-", "1+:2=-,-|0+:2=-,-", "01:2=-,-", "1+:2=-,-;callable", "1+2=-,-",
                    "1+:2=express.Request,express.Response|"):
            with self.assertRaises(ValueError, msg=bad):
                common.parse_callback(bad)
        # property: every committed callback= row round-trips through the shared parser
        from lang.javascript import parse_detail
        text = (ROOT / "coverage/javascript-ext-express-api-surface.txt").read_text()
        seen = 0
        for line in text.splitlines():
            if line.startswith("#"):
                continue
            values, _ = parse_detail(line.split("\t")[4])
            if "callback" in values:
                raw = ",".join(values["callback"])
                self.assertEqual(common.format_callback(common.parse_callback(raw)), raw, line)
                seen += 1
        self.assertGreater(seen, 50)


class CsharpVersionsAndNames(unittest.TestCase):
    """csharp-map 03 `build/common.py` (S1, S2; C69)"""

    def committed_versions(self):
        """every version string of the committed surfaces' since/deprecated columns and maps' as_of"""
        out = set()
        for s in sorted((ROOT / "coverage").glob("*-api-surface.txt")):
            for line in s.read_text().splitlines():
                if line and not line.startswith("#"):
                    f = line.split("\t")
                    out.update(v for v in f[2:4] if v != "-")
        for m in sorted((ROOT / "maps").glob("*.yaml")):
            out.update(ex["as_of"] for ex in (yaml.safe_load(m.read_text()).get("exclusions") or []))
        return out

    def test_CS_S1_net_versions_order_and_refuse_every_other_net_text(self):
        import json, subprocess, types
        self.assertLess(common.vkey("netcoreapp3.1"), common.vkey("net5.0"))
        self.assertLess(common.vkey("net5.0"), common.vkey("net10.0"))
        self.assertLess(common.vkey("net10.0"), common.vkey("net11.0"))
        self.assertEqual(common.vkey("netcoreapp3.1"), ("net", (3, 1)))
        self.assertEqual([common.vkey(f"net{n}.0") for n in range(5, 12)], [("net", (n, 0)) for n in range(5, 12)])
        bad = ("net5", "net5.0.1", "net5.1", "net4.8", "net12.0", "net0.0", "net05.0", "netcoreapp3.0", "netcoreapp3.1.0",
               "netcoreapp2.1", "netstandard2.0", "net10.0-windows", "net", "net11.0 ")
        for v in bad:
            with self.assertRaisesRegex(ValueError, "bad version", msg=v):
                common.vkey(v)
        # an exclusion's net as_of never compares with another format's since
        sym = common.Sym("System.IO.File.ReadAllText", "method", "node22", "-", "-", frozenset({"System.IO"}))
        ex = {"match": "System.IO.File.*", "reason": "r" * 10, "as_of": "net11.0"}
        with self.assertRaisesRegex(ValueError, r"^System\.IO\.File\.ReadAllText: since node22 and as_of net11\.0 "
                                                r"are different version formats$"):
            common.excluded_by(sym, [ex], frozenset({"System.IO"}))
        sym = common.Sym("System.IO.File.ReadAllText", "method", "netcoreapp3.1", "-", "-", frozenset({"System.IO"}))
        self.assertIs(common.excluded_by(sym, [ex], frozenset({"System.IO"})), ex)
        # every committed version string keeps the key the code at 8e7c833 gave it
        old = types.ModuleType("common_8e7c833")
        old.__file__ = str(ROOT / "build" / "common.py")
        src = subprocess.run(["git", "show", "8e7c833:build/common.py"], cwd=ROOT, capture_output=True, text=True,
                             check=True).stdout
        exec(compile(src, "common_8e7c833", "exec"), old.__dict__)
        committed = self.committed_versions()
        self.assertGreater(len(committed), 50)
        def key(f, v):
            try:
                return f(v)
            except ValueError as e:
                return str(e)
        for v in sorted(committed - {"netcoreapp3.1"} - {f"net{n}.0" for n in range(5, 12)}):
            self.assertEqual(key(common.vkey, v), key(old.vkey, v), v)
        # the schema's csharp as_of accepts exactly the strings vkey reads as `net`
        schema = json.loads((ROOT / "schema/map.schema.json").read_text())
        branch = next(b for b in schema["allOf"] if b["if"]["properties"]["lang"]["const"] == "csharp")
        rx = re.compile(branch["then"]["properties"]["exclusions"]["items"]["properties"]["as_of"]["pattern"])
        candidates = {f"net{a}.{b}" for a in range(0, 14) for b in range(0, 3)} | {
            f"netcoreapp{a}.{b}" for a in range(1, 6) for b in range(0, 3)} | set(bad) | committed
        for v in sorted(candidates):
            try:
                is_net = common.vkey(v)[0] == "net"
            except ValueError:
                is_net = False
            self.assertEqual(bool(rx.search(v)), is_net, v)

    def test_CS_S2_name_kinds_for_csharp_are_the_four_member_kinds(self):
        self.assertEqual(common.NAME_KINDS["csharp"], ("method", "property", "field", "event"))


if __name__ == "__main__":
    unittest.main()
