"""
tools/recall.py (T25): the Python kinds and their forms (C69, C70), the `#count`
categories in the TOTAL suffix (C36, C63(5)), and the fail-closed exits.
java-map T27-T29: the Java branch (C32 forms, COUNTED_JAVA, not-in-surface,
C27(1) hierarchy groups), the `#jdk` fingerprint check (C42) and Java tags.
"""
import hashlib, json, os, pathlib, re, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
try:
    import yaml  # noqa: F401
    HAVE_YAML = True
except ImportError:
    HAVE_YAML = False
# These tests import build/ or tools/ code that needs PyYAML; .venv-oracle (make oracle-test)
# has none and must not get it (C41). make unit runs them with the repo's .venv (release C74).
needs_yaml = unittest.skipUnless(HAVE_YAML, "needs PyYAML: runs under make unit (.venv)")
RECALL = ROOT / "tools/recall.py"
# recall.py needs PyYAML: it runs with the repo's .venv Python, even when the
# suite runs under .venv-oracle (make oracle-test), which has none (C41).
PY = str(ROOT / ".venv/bin/python") if (ROOT / ".venv/bin/python").exists() else sys.executable

SURFACE = """\
# test surface
# split: module
# package http.server http.server
# package os os
# package sys sys
os.system\tfunction\tmypy2.3.1\t-\tplatforms=linux
os.popen_alias\talias\tmypy2.3.1\t-\tplatforms=linux;target=os.popen
os.environ\tvariable\tmypy2.3.1\t-\tplatforms=linux;type=os._Environ
sys.modules\tvariable\tmypy2.3.1\t-\tplatforms=linux;type=builtins.dict
http.server.BaseHTTPRequestHandler\tclass\tmypy2.3.1\t-\tplatforms=linux
http.server.BaseHTTPRequestHandler.rfile\tattribute\tmypy2.3.1\t-\tplatforms=linux;type=io.BufferedIOBase
http.server.BaseHTTPRequestHandler.wfile\tattribute\tmypy2.3.1\t-\tplatforms=linux;type=io.BufferedIOBase
"""

# (api, role): config and sink are the WRITE roles
ENTRIES = [("os.system", "sink"), ("os.popen_alias", "propagator"), ("os.environ", "source"),
           ("sys.modules", "sink"), ("http.server.BaseHTTPRequestHandler.rfile", "source"),
           ("http.server.BaseHTTPRequestHandler.wfile", "sink")]

CATEGORIES = ("any", "unchecked", "not-in-surface", "shadowed", "removed-module", "dunder",
              "private-name", "ambiguous", "refused-path")


class Recall(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(subprocess.run, ["rm", "-rf", str(self.tmp)])
        (self.tmp / "surface.txt").write_text(SURFACE)
        (self.tmp / "map.yaml").write_text(
            f"lang: python\nsurface: {self.tmp / 'surface.txt'}\nentries:\n" + "".join(
                f"  - {{api: {a}, role: {r}, facet: x}}\n" for a, r in ENTRIES))
        self.tsv, self.poi = [], []

    def site(self, api, form, line, point=True):
        self.tsv.append(f"{api}\t{form}\ta.py\t{line}")
        if point:
            role = dict(ENTRIES)[api]
            self.poi.append({"where": {"file": "a.py", "line": line, "end_line": line, "test": False},
                             "labels": {"api": api, "role": role, "origin": "map"}})

    def run_recall(self, map_path=None, tsv=None):
        t = self.tmp / "oracle.tsv"
        t.write_text(tsv if tsv is not None else "#file\t-\ta.py\t1\n" + "".join(l + "\n" for l in self.tsv))
        p = self.tmp / "poi.jsonl"
        p.write_text("".join(json.dumps(r) + "\n" for r in self.poi))
        return subprocess.run([PY, str(RECALL), str(map_path or self.tmp / "map.yaml"),
                               str(t), str(p)], capture_output=True, text=True, timeout=60)

    def total(self, r):
        self.assertEqual(r.returncode, 0, r.stderr)
        (line,) = [l for l in r.stdout.splitlines() if l.startswith("TOTAL")]
        return line

    def row(self, r, api):
        """(oracle, found, extra) of the table row for `api`"""
        self.assertEqual(r.returncode, 0, r.stderr)
        (row,) = [l.split() for l in r.stdout.splitlines() if l.split()[:1] == [api] and len(l.split()) == 7]
        return int(row[2]), int(row[3]), int(row[5])

    def every_form(self, api, first):
        """a call, a reference and an assignment of `api`, each with a point on it"""
        for i, form in enumerate(("call", "ref", "write")):
            self.site(api, form, first + i)

    def test_alias_scores_its_ref_and_call_sites(self):
        self.every_form("os.popen_alias", 10)
        # the write row is not a wanted site, so its point is an over-match
        self.assertEqual(self.row(self.run_recall(), "os.popen_alias"), (2, 2, 1))

    def test_write_role_variable_scores_ref_call_and_write(self):
        self.every_form("sys.modules", 10)
        self.assertEqual(self.row(self.run_recall(), "sys.modules"), (3, 3, 0))

    def test_non_write_variable_does_not_score_its_write_row(self):
        self.every_form("os.environ", 10)
        self.assertEqual(self.row(self.run_recall(), "os.environ"), (2, 2, 1))

    def test_write_role_attribute_scores_ref_and_write(self):
        api = "http.server.BaseHTTPRequestHandler.wfile"
        self.site(api, "ref", 10)
        self.site(api, "write", 11)
        self.assertEqual(self.row(self.run_recall(), api), (2, 2, 0))

    def test_non_write_attribute_scores_only_ref(self):
        api = "http.server.BaseHTTPRequestHandler.rfile"
        self.site(api, "ref", 10)
        self.site(api, "write", 11)
        self.assertEqual(self.row(self.run_recall(), api), (1, 1, 1))

    def test_function_value_is_counted_apart(self):
        self.site("os.system", "call", 10)
        self.site("os.system", "value", 11, point=False)      # f = os.system
        r = self.run_recall()
        self.assertEqual(self.row(r, "os.system"), (1, 1, 0))
        self.assertTrue(self.total(r).endswith("function values (invisible to patterns) 1"))

    def test_malformed_line_exits_2_without_total(self):
        bad = {"three fields": "os.system\tcall\ta.py",
               "line not an integer": "os.system\tcall\ta.py\tx",
               "blank": "",
               "unknown # kind": "#edge\t-\ta.py\t1",
               "unknown #count category": "#count\tweird\ta.py\t1",
               "tab in the path": "os.system\tcall\ta\tb.py\t3",
               "non-ASCII digit line": "#file\t-\tb.py\t\u0663",
               "non-ASCII digit site": "os.system\tcall\ta.py\t\u0663"}
        for what, line in bad.items():
            with self.subTest(what):
                r = self.run_recall(tsv=f"#file\t-\ta.py\t1\nos.system\tcall\ta.py\t5\n{line}\n")
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertNotIn("TOTAL", r.stdout)
                self.assertIn("oracle.tsv:3: malformed oracle line", r.stderr)

    def test_oracle_id_outside_the_surface_exits_3_without_total(self):
        self.site("os.system", "call", 10)
        self.tsv += ["os.not_an_item\tcall\ta.py\t11", "#count\tnot-in-surface\ta.py\t12",
                     "#count\tany\ta.py\t13"]
        r = self.run_recall()
        self.assertEqual(r.returncode, 3, r.stderr)
        self.assertNotIn("TOTAL", r.stdout)
        self.assertIn("counted any=1 unchecked=0 not-in-surface=2 shadowed=0 removed-module=0 "
                      "dunder=0 private-name=0 ambiguous=0 refused-path=0", r.stdout + r.stderr)

    def test_go_shaped_tsv_has_no_suffix(self):
        (self.tmp / "go.txt").write_text("# symbol\tkind\tsince\tdeprecated\tdetail\n"
                                         "os/exec.Command\tfunc\tgo1\t-\t(string, ...string) *Cmd\n")
        (self.tmp / "go.yaml").write_text(f"lang: go\nsurface: {self.tmp / 'go.txt'}\nentries:\n"
                                          "  - {api: os/exec.Command, role: sink, facet: process-exec}\n")
        self.poi.append({"where": {"file": "main.go", "line": 9, "end_line": 9, "test": False},
                         "labels": {"api": "os/exec.Command", "role": "sink", "origin": "map"}})
        r = self.run_recall(self.tmp / "go.yaml", tsv=(
            "#file\t-\tmain.go\t1\n#call\tmain.go:8\tmain.go\t9\n"
            "#fact\tvar\tpkg\tcmd\tos/exec.Cmd\nos/exec.Command\tcall\tmain.go\t9\n"
            "net/http.Get\tcall\tmain.go\t10\n"))
        self.assertEqual(self.total(r),
                         "TOTAL oracle sites 1, found 1 -> recall 100.0%; points 1, over-match 0 "
                         "-> precision 100.0%; function values (invisible to patterns) 0")

    def test_count_lines_append_every_category_to_total(self):
        self.site("os.system", "call", 10)
        for n, cat in enumerate(c for c in CATEGORIES if c != "not-in-surface"):
            for i in range(n + 1):
                self.tsv.append(f"#count\t{cat}\ta.py\t{100 + i}")
        self.assertTrue(self.total(self.run_recall()).endswith(
            "; counted any=1 unchecked=2 not-in-surface=0 shadowed=3 removed-module=4 dunder=5 "
            "private-name=6 ambiguous=7 refused-path=8"))



FP = "vendor=T;runtime=27;ct.sym=aa;modules=bb"
JAVA_SURFACE = f"""\
# Java API surface: test
# jdk-fingerprint: {FP}
# split: module
# package java.io java.base
# package java.lang java.base
# package java.nio.file.attribute java.base
# package javax.jws java.xml.ws
# symbol\tkind\tsince\tdeprecated\tdetail
java.lang.Object\tclass\tjdk27\t-\t-
java.io.Writer\tclass\tjdk27\t-\tbases=java.lang.Object
java.io.Writer.write\tmethod\tjdk27\t-\treturns=void
java.io.BufferedWriter\tclass\tjdk27\t-\tbases=java.io.Writer
java.io.BufferedWriter.write\tmethod\tjdk27\t-\treturns=void
java.io.StringWriter\tclass\tjdk27\t-\tbases=java.io.Writer
java.io.StringWriter.write\tmethod\tjdk27\t-\treturns=void
java.io.FileInputStream\tclass\tjdk27\t-\tbases=java.lang.Object
java.lang.Runtime.exec\tmethod\tjdk27\t-\treturns=java.lang.Process
java.lang.System.in\tfield\tjdk27\t-\ttype=java.io.InputStream;static
java.lang.System.out\tfield\tjdk27\t-\ttype=java.io.PrintStream;static
java.nio.file.attribute.PosixFilePermission.OTHERS_WRITE\tenum-constant\tjdk27\t-\tstatic
javax.jws.WebMethod\tannotation\tjdk27\t-\tremoved=11
"""

# (api, role, facet): config and sink are Java's WRITE roles
JAVA_ENTRIES = [("java.io.FileInputStream", "source", "file-read"), ("java.lang.Runtime.exec", "sink", "process-exec"),
                ("java.lang.System.in", "source", "ipc"), ("java.lang.System.out", "sink", "x"),
                ("java.nio.file.attribute.PosixFilePermission.OTHERS_WRITE", "config", "permission"),
                ("javax.jws.WebMethod", "entrypoint", "rpc"),
                ("java.io.Writer.write", "sink", "file-write"), ("java.io.BufferedWriter.write", "sink", "file-write"),
                ("java.io.StringWriter.write", "sink", "other")]

COUNTED_JAVA = ("not-in-surface", "refused-path", "error-file", "erroneous-supertype", "module-info",
                "unicode-escape", "excluded-module", "unresolved", "constant", "array-member")


class Java(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(subprocess.run, ["rm", "-rf", str(self.tmp)])
        (self.tmp / "surface.txt").write_text(JAVA_SURFACE)
        (self.tmp / "map.yaml").write_text(
            f"lang: java\nsurface: {self.tmp / 'surface.txt'}\nentries:\n" + "".join(
                f"  - {{api: {a}, role: {r}, facet: {f}}}\n" for a, r, f in JAVA_ENTRIES))
        self.tsv, self.poi = [], []
        self.jdk = f"#jdk\t{FP}\t-\t0"

    def site(self, api, form, line, point=None):
        """an oracle site; a point on it labelled `point` (default `api`; False: none)"""
        self.tsv.append(f"{api}\t{form}\tA.java\t{line}")
        if point is not False:
            self.point(point or api, line)

    def point(self, api, line):
        role = {a: r for a, r, _ in JAVA_ENTRIES}[api]
        self.poi.append({"where": {"file": "A.java", "line": line, "end_line": line, "test": False},
                         "labels": {"api": api, "role": role, "origin": "map"}})

    def run_recall(self, tsv=None, env=None):
        t = self.tmp / "oracle.tsv"
        t.write_text(tsv if tsv is not None else
                     "".join(l + "\n" for l in ["#file\t-\tA.java\t1", self.jdk, *self.tsv]))
        p = self.tmp / "poi.jsonl"
        p.write_text("".join(json.dumps(r) + "\n" for r in self.poi))
        return subprocess.run([PY, str(RECALL), str(self.tmp / "map.yaml"), str(t), str(p)],
                              capture_output=True, text=True, timeout=60, env=env)

    def row(self, r, api):
        self.assertEqual(r.returncode, 0, r.stderr)
        (row,) = [l.split() for l in r.stdout.splitlines() if l.split()[:1] == [api] and len(l.split()) == 7]
        return int(row[2]), int(row[3]), int(row[5])

    def every_form(self, api, first):
        for i, form in enumerate(("call", "ref", "write")):
            self.site(api, form, first + i)

    def test_T27_java_forms_per_kind(self):
        # (oracle, found, extra): a form that is not wanted leaves its point an over-match
        want = {"java.io.FileInputStream": (2, 2, 1),          # new T(..), T::new
                "java.lang.Runtime.exec": (2, 2, 1),           # a call, Runtime::exec
                "java.lang.System.in": (1, 1, 2),              # a read; a source does not want writes
                "java.lang.System.out": (2, 2, 1),             # a read and a write in a WRITE role
                "java.nio.file.attribute.PosixFilePermission.OTHERS_WRITE": (2, 2, 1),
                "javax.jws.WebMethod": (1, 1, 2)}              # @WebMethod is a ref
        for n, api in enumerate(want):
            self.every_form(api, 10 * n + 10)
        r = self.run_recall()
        self.assertEqual({api: self.row(r, api) for api in want}, want)

    def test_T27_counted_java_suffix(self):
        self.site("java.lang.Runtime.exec", "call", 10)
        for n, cat in enumerate(c for c in COUNTED_JAVA if c != "not-in-surface"):
            for i in range(n + 1):
                self.tsv.append(f"#count\t{cat}\tA.java\t{100 + i}")
        r = self.run_recall()
        self.assertEqual(r.returncode, 0, r.stderr)
        (total,) = [l for l in r.stdout.splitlines() if l.startswith("TOTAL")]
        self.assertTrue(total.endswith(
            "; counted not-in-surface=0 refused-path=1 error-file=2 erroneous-supertype=3 module-info=4 "
            "unicode-escape=5 excluded-module=6 unresolved=7 constant=8 array-member=9"), total)

    def test_T27_an_oracle_id_outside_the_surface_exits_3(self):
        self.site("java.lang.Runtime.exec", "call", 10)
        self.tsv.append("java.lang.Runtime.nope\tcall\tA.java\t11")
        r = self.run_recall()
        self.assertEqual(r.returncode, 3, r.stderr)
        self.assertNotIn("TOTAL", r.stdout)
        self.assertIn("1 uses resolve to ids not in", r.stderr)

    def test_T27_hierarchy_members_with_one_label_cover_each_other(self):
        # bw.write(s) is Writer.write to javac; the BufferedWriter rule's point covers it
        self.site("java.io.Writer.write", "call", 10, point="java.io.BufferedWriter.write")
        # bw.write(s, 0, n) is BufferedWriter.write; the Writer rule's point covers it
        self.site("java.io.BufferedWriter.write", "call", 11, point="java.io.Writer.write")
        # StringWriter.write has another label: its point covers nothing and is an over-match
        self.site("java.io.Writer.write", "call", 12, point="java.io.StringWriter.write")
        r = self.run_recall()
        self.assertEqual(self.row(r, "java.io.Writer.write"), (2, 1, 0))
        self.assertEqual(self.row(r, "java.io.BufferedWriter.write"), (1, 1, 0))
        self.assertEqual(self.row(r, "java.io.StringWriter.write"), (0, 0, 1))

    def test_T27_a_group_is_one_role_and_one_facet(self):
        # Writer.write has two sink facets; BufferedWriter.write shares only sql
        entries = (f"lang: java\nsurface: {self.tmp / 'surface.txt'}\nentries:\n"
                   "  - api: java.io.Writer.write\n    roles:\n"
                   "      - {role: sink, facet: file-write}\n      - {role: sink, facet: sql}\n"
                   "  - {api: java.io.BufferedWriter.write, role: sink, facet: sql, differs: 'test: one facet only'}\n")
        (self.tmp / "map.yaml").write_text(entries)
        self.site("java.io.Writer.write", "call", 10, point="java.io.BufferedWriter.write")
        r = self.run_recall()
        self.assertEqual(r.returncode, 0, r.stderr)
        rows = [l.split() for l in r.stdout.splitlines() if l.split()[:1] == ["java.io.Writer.write"] and len(l.split()) == 7]
        # (oracle, found) per row, in the order printed: worst recall first
        self.assertEqual(sorted((int(x[2]), int(x[3])) for x in rows), [(1, 0), (1, 1)])

    def test_T28_the_jdk_line_must_be_the_surfaces_fingerprint(self):
        self.site("java.lang.Runtime.exec", "call", 10)
        other = f"#jdk\t{FP.replace('aa', 'ab')}\t-\t0"
        bad = {"differs": [other], "missing": [], "twice": [self.jdk, self.jdk],
               "second differs": [self.jdk, other], "space in the value": [f"#jdk\t{FP} \t-\t0"], "no surface value": ["#jdk\t-\t-\t0"]}
        pinned = re.search(r"^JAVA_HOME := (\S+)", (ROOT / "Makefile").read_text(), re.M).group(1)
        java_homes = {"unset": None, "pinned": pinned, "wrong": "/nonexistent"}
        base = {k: v for k, v in os.environ.items() if k != "JAVA_HOME"}
        for home, value in java_homes.items():
            env = dict(base, **({"JAVA_HOME": value} if value else {}))
            for what, jdk in bad.items():
                with self.subTest(java_home=home, case=what):
                    r = self.run_recall("".join(l + "\n" for l in ["#file\t-\tA.java\t1", *jdk, *self.tsv]), env=env)
                    self.assertEqual(r.returncode, 4, r.stderr)
                    self.assertNotIn("TOTAL", r.stdout)
            with self.subTest(java_home=home, case="equal"):
                self.assertEqual(self.row(self.run_recall(env=env), "java.lang.Runtime.exec"), (1, 1, 0))

    def test_T28_a_carriage_return_is_refused_never_translated(self):
        self.site("java.lang.Runtime.exec", "call", 10)
        for what, body in {"crlf #jdk": f"#file\t-\tA.java\t1\n{self.jdk}\r\n{self.tsv[0]}\n",
                           "crlf site": f"#file\t-\tA.java\t1\n{self.jdk}\n{self.tsv[0]}\r\n",
                           "lone cr": f"#file\t-\tA.java\t1\r{self.jdk}\n{self.tsv[0]}\n",
                           "cr in a path": f"#file\t-\tA.java\t1\n{self.jdk}\n{self.tsv[0]}\n"
                                           "java.lang.Runtime.exec\tcall\tA\r.java\t10\n",
                           "cr in a #call line": f"#file\t-\tA.java\t1\n{self.jdk}\n#call\tA.java:1\r\tA.java\t2\n{self.tsv[0]}\n",
                           "cr in a #fact line": f"#file\t-\tA.java\t1\n{self.jdk}\n#fact\tx\r\n{self.tsv[0]}\n"}.items():
            with self.subTest(what):
                t = self.tmp / "oracle.tsv"
                t.write_bytes(body.encode())
                p = self.tmp / "poi.jsonl"
                p.write_text("")
                r = subprocess.run([PY, str(RECALL), str(self.tmp / "map.yaml"), str(t), str(p)],
                                   capture_output=True, text=True, timeout=60)
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertNotIn("TOTAL", r.stdout)
                self.assertIn("malformed oracle line", r.stderr)

    def test_T29_unknown_tags_and_foreign_categories_exit_2(self):
        bad = {"spans": "#spans\t1\t-\t0", "shapes": "#shapes\t-\tA.java\t1",
               "python category": "#count\tdunder\tA.java\t3", "go category": "#count\tany\tA.java\t3"}
        for what, line in bad.items():
            with self.subTest(what):
                self.tsv = [line]
                r = self.run_recall()
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertNotIn("TOTAL", r.stdout)
                self.assertIn("oracle.tsv:3: malformed oracle line", r.stderr)

    def test_T29_a_jdk_line_is_no_python_tag(self):
        r = Recall.run_recall(self.python(), tsv=f"#file\t-\ta.py\t1\n{self.jdk}\n")
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("oracle.tsv:2: malformed oracle line", r.stderr)

    def python(self):
        rec = Recall()
        rec.setUp()
        self.addCleanup(rec.doCleanups)
        return rec


# js-map slice 13: a small JS/TS surface with the real surface's two binding
# headers (C54); `bases=` gives fs.WriteStream its Node parent (C34 (1))
JS_SURFACE = """\
# test surface
# node-runtime: v26.7.0
# typings: 6.0.3/26.6.4
# split: module
# package child_process child_process
# package diagnostics_channel diagnostics_channel
# package fs fs
# package globalThis globalThis
# package http http
# package stream stream
# package url url
child_process.exec\tfunction\tnode22\t-\treturns=child_process.ChildProcess
diagnostics_channel.TracingChannel\tinterface\tnode22\t-\tconstructible
fs.WriteStream\tclass\tnode22\t-\tbases=stream.Writable
fs.WriteStream.write\tmethod\tnode22\t-\tinherited
globalThis.Buffer.from\tmethod\tnode22\t-\t-
globalThis.Function\tvariable\tnode22\t-\tcallable;constructible
globalThis.JSON.parse\tmethod\tnode22\t-\t-
globalThis.NodeJS.Process.env\tproperty\tnode22\t-\ttype=globalThis.NodeJS.ProcessEnv;aliases=process.env
globalThis.require\tvariable\tnode22\t-\tcallable
http.IncomingMessage\tclass\tnode22\t-\tbases=stream.Readable
http.IncomingMessage.event:data\tevent\tnode22\t-\t-
http.IncomingMessage.headers\tproperty\tnode22\t-\ttype=http.IncomingHttpHeaders
stream.Readable\tclass\tnode22\t-\t-
stream.Writable\tclass\tnode22\t-\t-
stream.Writable.write\tmethod\tnode22\t-\t-
url.URL\tvariable\tnode22\t-\tconstructible;global=URL
"""

# (api, role, facet)
JS_ENTRIES = [("child_process.exec", "sink", "process-exec"), ("fs.WriteStream.write", "sink", "file-write"),
              ("globalThis.Buffer.from", "propagator", "concat"), ("globalThis.Function", "sink", "code-eval"),
              ("globalThis.JSON.parse", "sink", "deserialize"), ("globalThis.require", "sink", "code-eval"),
              ("http.IncomingMessage.event:data", "source", "http-request"),
              ("http.IncomingMessage.headers", "source", "http-request"),
              ("stream.Writable.write", "sink", "file-write"), ("url.URL", "propagator", "concat")]
JS_HEAD = ["#node\tv26.7.0\t-\t0", "#typings\t6.0.3/26.6.4\t-\t0", "#file\t-\ta.ts\t1"]


def load_recall():
    """tools/recall.py as a module (its forms_for is the seam T40 and T68 name)"""
    import importlib.util
    spec = importlib.util.spec_from_file_location("recall_under_test", RECALL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class JavaScript(unittest.TestCase):
    """js-map slice 13: the `javascript` branch of recall.py (C34, C42, C54, C56,
    C68, C79, C93, C99 (2), C111 (5), (7)(b), (7)(f))"""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(subprocess.run, ["rm", "-rf", str(self.tmp)])
        (self.tmp / "surface.txt").write_text(JS_SURFACE)
        self.entries(JS_ENTRIES)
        self.head, self.tsv, self.poi = list(JS_HEAD), [], []

    def entries(self, entries):
        (self.tmp / "map.yaml").write_text(
            f"lang: javascript\nsurface: {self.tmp / 'surface.txt'}\nentries:\n" + "".join(
                f"  - {{api: '{a}', role: {r}, facet: {f}}}\n" for a, r, f in entries))
        self.labels = {a: (r, f) for a, r, f in entries}

    def site(self, api, form, line, point=None, file="a.ts"):
        """an oracle site; a point on it labelled `point` (default `api`; False: none)"""
        self.tsv.append(f"{api}\t{form}\t{file}\t{line}")
        if point is not False:
            self.point(point or api, line, file=file)

    def point(self, api, line, origin="map", file="a.ts"):
        role, facet = self.labels[api]
        self.poi.append({"where": {"file": file, "line": line, "end_line": line, "test": False},
                         "labels": {"api": api, "role": role, "facet": facet, "origin": origin}})

    def run_recall(self, *args, tsv=None):
        t = self.tmp / "oracle.tsv"
        t.write_text(tsv if tsv is not None else "".join(l + "\n" for l in [*self.head, *self.tsv]))
        p = self.tmp / "poi.jsonl"
        p.write_text("".join(json.dumps(r) + "\n" for r in self.poi))
        return subprocess.run([PY, str(RECALL), str(self.tmp / "map.yaml"), str(t), str(p), *args],
                              capture_output=True, text=True, timeout=60)

    def row(self, r, api):
        self.assertEqual(r.returncode, 0, r.stderr)
        (row,) = [l.split() for l in r.stdout.splitlines() if l.split()[:1] == [api] and len(l.split()) == 7]
        return int(row[2]), int(row[3]), int(row[5])

    def total(self, r):
        self.assertEqual(r.returncode, 0, r.stderr)
        (line,) = [l for l in r.stdout.splitlines() if l.startswith("TOTAL")]
        return line

    def syms(self):
        sys.path.insert(0, str(ROOT / "build"))
        from common import load_surface
        return load_surface(str(self.tmp / "surface.txt"))

    @needs_yaml
    def test_JS_T40_forms_per_javascript_kind_and_flag(self):
        rc, s = load_recall(), self.syms()
        want = {"child_process.exec": {"call"},                         # function
                "globalThis.JSON.parse": {"call"},                      # method
                "stream.Writable": {"new"},                             # class
                "http.IncomingMessage.headers": {"read", "write"},      # property
                "http.IncomingMessage.event:data": {"event"},           # event
                "diagnostics_channel.TracingChannel": {"new"},          # an interface: its flag only (C79)
                "globalThis.Function": {"read", "write", "call", "new"},
                "url.URL": {"read", "write", "new"}}
        for role in ("source", "sink"):
            self.assertEqual({a: rc.forms_for(s[a], role, "javascript") for a in want}, want)
        # Go, Python and Java keep their own branches
        self.assertEqual(rc.forms_for(s["child_process.exec"], "sink", "python"), {"call"})
        self.assertEqual(rc.forms_for(s["stream.Writable.write"], "sink", "java"), {"call", "ref"})

    @needs_yaml
    def test_JS_T68_c67_flags_in_forms(self):
        rc, s = load_recall(), self.syms()
        self.assertEqual(rc.forms_for(s["globalThis.require"], "sink", "javascript"), {"call", "read", "write"})
        self.assertEqual(rc.forms_for(s["globalThis.NodeJS.Process.env"], "source", "javascript"),
                         {"read", "write"})

    def test_JS_T58_node_and_typings_bind_the_oracle_to_the_surface(self):
        self.site("child_process.exec", "call", 10)
        node, typings = JS_HEAD[:2]
        bad = {"typings differs": [node, "#typings\t6.0.3/24.19.1\t-\t0"],
               "node differs": ["#node\tv24.0.0\t-\t0", typings],
               "no #node": [typings], "no #typings": [node], "none": [],
               "#node twice": [node, node, typings], "a space": [node, "#typings\t6.0.3/26.6.4 \t-\t0"]}
        for what, head in bad.items():
            with self.subTest(what):
                self.head = [*head, "#file\t-\ta.ts\t1"]
                r = self.run_recall()
                self.assertEqual(r.returncode, 4, r.stderr)
                self.assertNotIn("TOTAL", r.stdout)
        self.head = list(JS_HEAD)
        self.assertEqual(self.row(self.run_recall(), "child_process.exec"), (1, 1, 0))
        # structurally: recall.py runs no process, node included
        src = RECALL.read_text()
        self.assertNotRegex(src, r"\bimport\s[^\n]*\bsubprocess\b|\bfrom\s+subprocess\b")
        self.assertNotRegex(src, r"\bos\.(system|popen|exec\w*|spawn\w*)\b")

    def test_JS_T43_an_oracle_id_outside_the_javascript_surface_exits_3(self):
        self.site("child_process.exec", "call", 10)
        self.tsv.append("child_process.nope\tcall\ta.ts\t11")
        r = self.run_recall()
        self.assertEqual(r.returncode, 3, r.stderr)
        self.assertNotIn("TOTAL", r.stdout)
        self.assertIn("1 uses resolve to ids not in", r.stderr)

    def test_JS_T43_the_oracles_own_not_in_surface_count_is_a_count(self):
        # jsmap.js counts a pinned declaration its id rule cannot name; that is no
        # site, so no id outside the surface (feasibility's `outside-surface ids: 0`)
        self.site("child_process.exec", "call", 10)
        self.tsv += ["#count\tnot-in-surface\ta.ts\t12", "#count\tnot-in-surface\ta.ts\t13"]
        self.assertIn(" not-in-surface=2", self.total(self.run_recall()))

    def test_JS_T82_recall_accepts_the_c99_counts_as_no_site(self):
        self.site("child_process.exec", "call", 10)
        base = self.total(self.run_recall())
        self.tsv += ["#count\tqualifier-read\ta.ts\t10", "#count\tlib-reference\ta.ts\t1"]
        total = self.total(self.run_recall())
        self.assertIn(" lib-reference=1 qualifier-read=1", total)
        self.assertEqual(total.split("; counted")[0], base.split("; counted")[0])
        self.assertEqual(self.row(self.run_recall(), "child_process.exec"), (1, 1, 0))
        # a Go or Python category is no JS category
        for cat in ("any", "dunder", "erroneous-supertype"):
            with self.subTest(cat):
                self.tsv[-1] = f"#count\t{cat}\ta.ts\t1"
                r = self.run_recall()
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertIn("malformed oracle line", r.stderr)

    def test_JS_T82b_fact_name_skipped_and_fact_lines_are_no_site(self):
        self.site("child_process.exec", "call", 10)
        base = self.row(self.run_recall(), "child_process.exec")
        self.tsv += ["#count\tfact-name-skipped\ta.ts\t10",
                     "#fact\treceiver\ta.ts\tcp\tchild_process.ChildProcess",
                     "#fact\tcall\ta.ts\trun\tchild_process.exec"]
        r = self.run_recall()
        self.assertTrue(self.total(r).endswith(" fact-name-skipped=1"), self.total(r))
        self.assertEqual(self.row(r, "child_process.exec"), base)

    def test_JS_T41_framework_sites_missed_over_total_beside_the_total(self):
        self.site("http.IncomingMessage.headers", "read", 10)
        self.site("http.IncomingMessage.headers", "read", 11, point=False)
        self.site("http.IncomingMessage.headers", "read", 12, point=False)
        self.tsv += ["#framework\thttp.IncomingMessage.headers\ta.ts\t10",
                     "#framework\thttp.IncomingMessage.headers\ta.ts\t11"]
        r = self.run_recall()
        lines = r.stdout.splitlines()
        i = lines.index(self.total(r))
        self.assertEqual(lines[i + 1], "framework 1/2 (50.0%)")
        self.assertEqual(self.row(r, "http.IncomingMessage.headers"), (3, 1, 0))
        # no #framework line: 0/0, printed all the same
        self.tsv = self.tsv[:3]
        r = self.run_recall()
        self.assertIn("framework 0/0 (0.0%)", r.stdout.splitlines())

    def test_JS_T41_a_framework_line_is_no_python_tag(self):
        rec = Recall()
        rec.setUp()
        self.addCleanup(rec.doCleanups)
        r = rec.run_recall(tsv="#file\t-\ta.py\t1\n#framework\tos.system\ta.py\t2\n")
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("oracle.tsv:2: malformed oracle line", r.stderr)


    def test_JS_T73b_unresolved_specifiers_counted_beside_the_total(self):
        self.site("child_process.exec", "call", 10)
        self.tsv += ["#unresolved\tvite\ta.ts\t1", "#unresolved\ttsx/cjs\ta.ts\t2"]
        r = self.run_recall()
        self.assertIn("; unresolved 2", self.total(r))
        self.assertEqual(self.row(r, "child_process.exec"), (1, 1, 0))
        rec = Recall()
        rec.setUp()
        self.addCleanup(rec.doCleanups)
        r = rec.run_recall(tsv="#file\t-\ta.py\t1\n#unresolved\tvite\ta.py\t2\n")
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("oracle.tsv:2: malformed oracle line", r.stderr)


    def test_JS_T42_hierarchy_members_with_one_label_cover_each_other(self):
        # the oracle names the inherited row (C63); the point is on the Node parent
        self.site("fs.WriteStream.write", "call", 10, point="stream.Writable.write")
        self.site("stream.Writable.write", "call", 11, point="fs.WriteStream.write")
        r = self.run_recall()
        self.assertEqual(self.row(r, "fs.WriteStream.write"), (1, 1, 0))
        self.assertEqual(self.row(r, "stream.Writable.write"), (1, 1, 0))
        # another label: neither point covers the other's site; each is an over-match
        self.entries([e if e[0] != "stream.Writable.write" else (e[0], "sink", "network") for e in JS_ENTRIES])
        r = self.run_recall()
        self.assertEqual(self.row(r, "fs.WriteStream.write"), (1, 0, 1))
        self.assertEqual(self.row(r, "stream.Writable.write"), (1, 0, 1))


    def test_JS_T63b_signature_ids_are_counted_each_in_its_form(self):
        # the T63a fixture's sites (C61, C67 (2)): require('./x'), new Function('x'),
        # Function('x'), new URL(u) with no import, new (require('url').URL)(u),
        # Buffer.from(s), JSON.parse(s)
        for n, (api, form) in enumerate([("globalThis.require", "call"), ("globalThis.Function", "new"),
                                         ("globalThis.Function", "call"), ("url.URL", "new"), ("url.URL", "new"),
                                         ("globalThis.Buffer.from", "call"), ("globalThis.JSON.parse", "call")]):
            self.site(api, form, 10 + n)
        r = self.run_recall()
        self.assertEqual({a: self.row(r, a) for a in ("globalThis.require", "globalThis.Function", "url.URL",
                                                       "globalThis.Buffer.from", "globalThis.JSON.parse")},
                         {"globalThis.require": (1, 1, 0), "globalThis.Function": (2, 2, 0), "url.URL": (2, 2, 0),
                          "globalThis.Buffer.from": (1, 1, 0), "globalThis.JSON.parse": (1, 1, 0)})


    def overlay(self, sha=None):
        """an overlay file whose header names `sha`, by default the sha256 of the
        oracle TSV run_recall writes (build/overlay_javascript.py render())"""
        import hashlib
        text = "".join(l + "\n" for l in [*self.head, *self.tsv])
        sha = sha or hashlib.sha256(text.encode()).hexdigest()
        o = self.tmp / "overlay.yaml"
        o.write_text("# GENERATED by build/overlay_javascript.py from one target's oracle facts — per-target, "
                     f"not committed\n# tsv-sha256: {sha}\nrules: []\n")
        return str(o)

    def test_JS_T95c_recall_refuses_an_overlay_built_from_another_tsv(self):
        self.site("child_process.exec", "call", 10)
        self.assertEqual(self.row(self.run_recall("--overlay", self.overlay()), "child_process.exec"), (1, 1, 0))
        for what, path in {"another sha": self.overlay("0" * 64),
                           "no header": str(self.tmp / "bare.yaml")}.items():
            with self.subTest(what):
                (self.tmp / "bare.yaml").write_text("rules: []\n")
                for extra in ([], ["--map-only"]):
                    r = self.run_recall("--overlay", path, *extra)
                    self.assertEqual(r.returncode, 2, r.stderr)
                    self.assertNotIn("TOTAL", r.stdout)
                    self.assertIn("tsv-sha256", r.stderr)


    def test_JS_T95e_overlay_records_need_the_overlay(self):
        self.site("child_process.exec", "call", 10)
        self.assertEqual(self.row(self.run_recall(), "child_process.exec"), (1, 1, 0))   # map records only
        self.point("child_process.exec", 11, origin="overlay")
        for extra in ([], ["--map-only"]):
            with self.subTest(extra=extra):
                r = self.run_recall(*extra)
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertNotIn("TOTAL", r.stdout)
                self.assertIn("--overlay", r.stderr)
        self.assertEqual(self.row(self.run_recall("--overlay", self.overlay()), "child_process.exec"), (1, 1, 1))


    def test_JS_T97_recall_two_ways_map_alone_and_with_the_overlay(self):
        self.site("http.IncomingMessage.headers", "read", 10)                       # a map record
        self.site("http.IncomingMessage.headers", "read", 11, point=False)
        self.point("http.IncomingMessage.headers", 11, origin="overlay")            # reached only by the overlay
        self.tsv += ["#fact\treceiver\ta.ts\treq\thttp.IncomingMessage", "#count\tfact-name-skipped\ta.ts\t3"]
        o = self.overlay()
        alone, both = self.run_recall("--overlay", o, "--map-only"), self.run_recall("--overlay", o)
        self.assertEqual(self.row(alone, "http.IncomingMessage.headers"), (2, 1, 0))
        self.assertEqual(self.row(both, "http.IncomingMessage.headers"), (2, 2, 0))
        self.assertTrue(self.total(alone).startswith("TOTAL oracle sites 2, found 1 -> recall 50.0%; points 1,"))
        self.assertTrue(self.total(both).startswith("TOTAL oracle sites 2, found 2 -> recall 100.0%; points 2,"))
        self.assertIn("      miss  a.ts:11", alone.stdout.splitlines())          # not in the map line


    def test_JS_T98b_recall_leaves_skip_literal_sites_out(self):
        # C121, C127: the sites an entry's skip_literal gives no point (C94) are
        # out of the denominator and counted beside the TOTAL
        self.site("globalThis.require", "call", 10, point=False)              # require('fs')
        self.site("globalThis.require", "call", 11, point=False)              # require('./a')
        self.site("globalThis.require", "call", 12)                           # require(name)
        self.tsv += ["#literal\tglobalThis.require\ta.ts\t10\t0", "#literal\tglobalThis.require\ta.ts\t11\t0"]
        mp = self.tmp / "map.yaml"
        plain = mp.read_text()
        mp.write_text(plain.replace("{api: 'globalThis.require', role: sink, facet: code-eval}",
                                    "{api: 'globalThis.require', role: sink, facet: code-eval, skip_literal: [0]}"))
        r = self.run_recall()
        self.assertTrue(self.total(r).startswith("TOTAL oracle sites 1, found 1 -> "), self.total(r))
        self.assertIn("; skipped literal 2", self.total(r))
        self.assertEqual(self.row(r, "globalThis.require"), (1, 1, 0))
        # without skip_literal on the entry every site counts
        mp.write_text(plain)
        r = self.run_recall()
        self.assertTrue(self.total(r).startswith("TOTAL oracle sites 3, found 1 -> "), self.total(r))
        self.assertIn("; skipped literal 0", self.total(r))

    def test_JS_T98b_a_literal_mark_off_the_skip_positions_keeps_the_site(self):
        # C94 skips a call only when every skip_literal position is literal: a mark
        # on argument 1 alone leaves require(name, 'x') a site; a malformed mark exits 2
        self.site("globalThis.require", "call", 10, point=False)
        self.tsv.append("#literal\tglobalThis.require\ta.ts\t10\t1")
        mp = self.tmp / "map.yaml"
        mp.write_text(mp.read_text().replace("{api: 'globalThis.require', role: sink, facet: code-eval}",
                                             "{api: 'globalThis.require', role: sink, facet: code-eval, skip_literal: [0]}"))
        r = self.run_recall()
        self.assertIn("; skipped literal 0", self.total(r))
        self.assertEqual(self.row(r, "globalThis.require"), (1, 0, 0))
        for bad in ("#literal\tglobalThis.require\ta.ts\t10", "#literal\tglobalThis.require\ta.ts\t10\t0,x",
                    "#literal\tglobalThis.require\ta.ts\tx\t0"):
            with self.subTest(bad):
                self.tsv[-1] = bad
                r = self.run_recall()
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertIn("malformed oracle line", r.stderr)

    def skip_require(self):
        mp = self.tmp / "map.yaml"
        mp.write_text(mp.read_text().replace("{api: 'globalThis.require', role: sink, facet: code-eval}",
                                             "{api: 'globalThis.require', role: sink, facet: code-eval, skip_literal: [0]}"))

    def test_JS_T98b_a_point_on_a_skipped_literal_site_is_an_over_match(self):
        # rework 1 (code review MINOR): a skipped site is in no denominator, so a point
        # on it is no hit either; it counts as an over-match, not as nothing
        self.site("globalThis.require", "call", 10)                           # require('fs'), with a point
        self.site("globalThis.require", "call", 12)                           # require(name)
        self.tsv.append("#literal\tglobalThis.require\ta.ts\t10\t0")
        self.skip_require()
        r = self.run_recall()
        self.assertEqual(self.row(r, "globalThis.require"), (1, 1, 1))
        self.assertIn("      extra a.ts:10", r.stdout.splitlines())

    def test_JS_T98b_a_duplicate_or_unknown_literal_line_is_refused(self):
        # rework 1 (security hardening): one mark per (id, file, line), and its id a surface id
        self.site("globalThis.require", "call", 10, point=False)
        self.skip_require()
        for bad in (["#literal\tglobalThis.require\ta.ts\t10\t0", "#literal\tglobalThis.require\ta.ts\t10\t0"],
                    ["#literal\tglobalThis.nope\ta.ts\t10\t0"]):
            with self.subTest(bad):
                self.tsv = self.tsv[:1] + bad
                r = self.run_recall()
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertIn("#literal", r.stderr)
                self.assertNotIn("TOTAL", r.stdout)

    def test_JS_T61b_recall_miss_listings_escape_javascript_paths(self):
        # C56: recall escapes JS paths in its miss and over-match listings; the
        # oracle and feed refuse such paths first, this is the last line
        bad = "lib/a\u202e\u2028b\x1b.ts"
        self.site("child_process.exec", "call", 10, point=False, file=bad)
        self.site("child_process.exec", "call", 11, point=False)
        self.point("child_process.exec", 12, file=bad)
        self.head.append(f"#file\t-\t{bad}\t1")
        r = self.run_recall()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("      miss  lib/a\\u202e\\u2028b\\u001b.ts:10", r.stdout.splitlines())
        self.assertIn("      extra lib/a\\u202e\\u2028b\\u001b.ts:12", r.stdout.splitlines())
        self.assertIn("      miss  a.ts:11", r.stdout.splitlines())
        self.assertFalse([c for c in r.stdout if c in "\u202e\u2028\x1b"])



# express-map slice 1: a second JS map beside the Node one (C18, C41, C49). The
# Express surface's ids are its own; `# base:` names the Node surface beside it.
EX_DIGEST5 = "5" * 64
EX_SURFACE = f"""\
# express test surface
# node-runtime: v26.7.0
# typings: express4 {"4" * 64}
# typings: express5 {EX_DIGEST5}
# base: surface.txt {"0" * 64}
# split: module
# package express express
express.Request\tinterface\texpress4\t-\tbases=http.IncomingMessage
express.Request.body\tproperty\texpress4\t-\t-
express.Response\tinterface\texpress4\t-\t-
express.Response.json\tproperty\texpress4\t-\tcallable
express.Request.headers\tproperty\texpress4\t-\tinherited
express.IRouter\tinterface\texpress4\t-\t-
express.IRouter.get\tproperty\texpress4\t-\tcallback=1+:2=express.Request,express.Response;callable
express.Application\tinterface\texpress4\t-\t-
express.Application.listen\tmethod\texpress4\t-\t-
"""
EX_ENTRIES = [("express.Request.body", "source", "http-request"), ("express.Response.json", "sink", "http-response")]
EX_TYPINGS = f"#typings\texpress5 {EX_DIGEST5}\t-\t0"
SITES_LINE = re.compile(r"sites (\d+), inherited (\d+), other-map (\d+), outside (\d+)")


class ExpressRecall(unittest.TestCase):
    """express-map slice 1: recall.py per map (C18, C26, C41, C49)"""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(subprocess.run, ["rm", "-rf", str(self.tmp)])
        (self.tmp / "surface.txt").write_text(JS_SURFACE)
        (self.tmp / "express-surface.txt").write_text(EX_SURFACE)
        for name, surface, entries in (("javascript", "surface.txt", JS_ENTRIES),
                                       ("javascript-ext-express", "express-surface.txt", EX_ENTRIES)):
            (self.tmp / f"{name}.yaml").write_text(
                f"lang: javascript\nsurface: {self.tmp / surface}\nentries:\n" + "".join(
                    f"  - {{api: '{a}', role: {r}, facet: {f}}}\n" for a, r, f in entries))
        self.head = [*JS_HEAD[:2], EX_TYPINGS, JS_HEAD[2]]

    def run_recall(self, name, lines, poi=(), *args):
        t = self.tmp / "oracle.tsv"
        t.write_text("".join(l + "\n" for l in [*self.head, *lines]))
        (self.tmp / "poi.jsonl").write_text("".join(json.dumps(r) + "\n" for r in poi))
        return subprocess.run([PY, str(RECALL), str(self.tmp / f"{name}.yaml"), str(t), str(self.tmp / "poi.jsonl"),
                               *args], capture_output=True, text=True, timeout=60)

    def express_entries(self, entries):
        (self.tmp / "javascript-ext-express.yaml").write_text(
            f"lang: javascript\nsurface: {self.tmp / 'express-surface.txt'}\nentries:\n" + "".join(
                f"  - {{api: '{a}', role: {r}, facet: {f}}}\n" for a, r, f in entries))

    def total(self, r):
        self.assertEqual(r.returncode, 0, r.stderr)
        (line,) = [l for l in r.stdout.splitlines() if l.startswith("TOTAL")]
        return line

    def counts(self, r):
        self.assertEqual(r.returncode, 0, r.stderr)
        (m,) = [SITES_LINE.fullmatch(l) for l in r.stdout.splitlines() if SITES_LINE.fullmatch(l)]
        return tuple(int(x) for x in m.groups())

    def test_EX_E30_per_map_filter_and_counts_add_up(self):
        node = [f"child_process.exec\tcall\ta.ts\t{10 + i}" for i in range(3)]
        ex = [f"express.Request.body\tread\ta.ts\t{20 + i}\tshape=typed" for i in range(3)]
        # a Node-id site on an Express receiver carries the shape tag: an inherited site (C36, C41)
        inh = [f"http.IncomingMessage.headers\tread\ta.ts\t{30 + i}\tshape=typed" for i in range(3)]
        # property (counts add up), exhaustive over the fixture set: every mix of 1-3 Node,
        # 1-3 Express and 0-3 inherited sites
        for a in range(1, 4):
            for b in range(1, 4):
                for c in range(0, 4):
                    lines = node[:a] + ex[:b] + inh[:c]
                    total = a + b + c
                    with self.subTest(node=a, express=b, inherited=c):
                        n, k, m, o = self.counts(self.run_recall("javascript", lines))
                        self.assertEqual((n, k, m, o), (a + c, 0, b, 0))
                        self.assertEqual(n - k + m, total)
                        n, k, m, o = self.counts(self.run_recall("javascript-ext-express", lines))
                        self.assertEqual((n, k, m, o), (b + c, c, a + c, 0))
                        self.assertEqual(n - k + m, total)
        # an id in no surface is fatal for either map
        for name in ("javascript", "javascript-ext-express"):
            with self.subTest(name=name):
                r = self.run_recall(name, node[:1] + ex[:1] + ["express.Nope.x\tread\ta.ts\t40\tshape=typed"])
                self.assertEqual(r.returncode, 3, r.stderr)
                self.assertNotIn("TOTAL", r.stdout)

    def test_EX_E31_a_map_with_no_site_of_its_own_exits_3(self):
        r = self.run_recall("javascript-ext-express", ["child_process.exec\tcall\ta.ts\t10"])
        self.assertEqual(r.returncode, 3, r.stderr)
        self.assertNotIn("TOTAL", r.stdout)
        self.assertIn("0 sites", r.stderr)
        # one of its own suffices
        self.assertEqual(self.counts(self.run_recall("javascript-ext-express", [
            "child_process.exec\tcall\ta.ts\t10", "express.Request.body\tread\ta.ts\t11\tshape=typed"])), (1, 0, 1, 0))

    def test_EX_E36_typing_headers_are_checked_per_set(self):
        lines = ["child_process.exec\tcall\ta.ts\t10", "express.Request.body\tread\ta.ts\t11\tshape=typed"]
        self.assertEqual(self.run_recall("javascript-ext-express", lines).returncode, 0)
        bad = {"express5 differs": [*JS_HEAD[:2], f"#typings\texpress5 {'6' * 64}\t-\t0", JS_HEAD[2]],
               "express4's digest under express5": [*JS_HEAD[:2], f"#typings\texpress5 {'4' * 64}\t-\t0", JS_HEAD[2]],
               "no express typings": [*JS_HEAD[:2], JS_HEAD[2]],
               "express5 twice": [*JS_HEAD[:2], EX_TYPINGS, EX_TYPINGS, JS_HEAD[2]],
               "node typings differ": [JS_HEAD[0], "#typings\t6.0.3/24.19.1\t-\t0", EX_TYPINGS, JS_HEAD[2]]}
        for what, head in bad.items():
            with self.subTest(what):
                self.head = head
                r = self.run_recall("javascript-ext-express", lines)
                self.assertEqual(r.returncode, 4, r.stderr)
                self.assertNotIn("TOTAL", r.stdout)
        # the Node map checks only its own set: any express line is the other map's, one per set
        self.head = [*JS_HEAD[:2], f"#typings\texpress5 {'6' * 64}\t-\t0", JS_HEAD[2]]
        self.assertEqual(self.run_recall("javascript", lines).returncode, 0)
        self.head = [*JS_HEAD[:2], EX_TYPINGS, EX_TYPINGS, JS_HEAD[2]]
        self.assertEqual(self.run_recall("javascript", lines).returncode, 4)

    def test_EX_E37_the_other_maps_literal_and_count_lines(self):
        lines = ["globalThis.require\tcall\ta.ts\t10", "#literal\tglobalThis.require\ta.ts\t10\t0",
                 "url.URL\tnew\ta.ts\t11", "#literal\turl.URL\ta.ts\t11\t0",
                 "express.Response.json\tcall\ta.ts\t12\tshape=typed", "#literal\texpress.Response.json\ta.ts\t12\t0",
                 "#count\texpress-augment\troot\t3", "#count\texpress-augment\tdeps\t4",
                 "#count\texpress-not-in-surface\ta.ts\t5", "#count\tnot-in-surface\ta.ts\t6"]
        r = self.run_recall("javascript-ext-express", lines)
        self.assertEqual(self.counts(r), (1, 0, 2, 0))
        (ex_total,) = [l for l in r.stdout.splitlines() if l.startswith("TOTAL")]
        self.assertIn(" express-augment=2", ex_total)
        self.assertIn(" express-not-in-surface=1", ex_total)
        r = self.run_recall("javascript", lines)
        self.assertEqual(self.counts(r), (2, 0, 1, 0))
        (node_total,) = [l for l in r.stdout.splitlines() if l.startswith("TOTAL")]
        self.assertNotIn("express", node_total)
        self.assertTrue(node_total.endswith(" fact-name-skipped=0"), node_total)
        self.assertIn(" not-in-surface=1 ", node_total)
        # a #literal of an id in no surface stays refused
        r = self.run_recall("javascript", lines + ["#literal\texpress.Nope\ta.ts\t13\t0"])
        self.assertEqual(r.returncode, 2, r.stderr)


    # -- slice 4: cross-map credit (C19, C36), the claimed line and the tags (C30, C37, C56)

    def test_EX_E33_one_express_point_credits_one_node_site_on_the_express_line_only(self):
        self.express_entries(EX_ENTRIES + [("express.Request.headers", "source", "http-request")])
        lines = ["child_process.exec\tcall\ta.ts\t10", "express.Request.body\tread\ta.ts\t11\tshape=typed",
                 "http.IncomingMessage.headers\tread\ta.ts\t30\tshape=typed",
                 "http.IncomingMessage.headers\tread\ta.ts\t40\tshape=typed"]
        two = [ex_point("express.Request.headers", 30), ex_point("express.Request.headers", 30)]
        # two inherited-row points on one Node site credit it once: 1 of the 3 sites
        # (body, headers at 30 and 40), and neither point is an over-match
        self.assertTrue(self.total(self.run_recall("javascript-ext-express", lines, two)).startswith(
            "TOTAL oracle sites 3, found 1 -> recall 33.3%; points 2, over-match 0 -> precision 100.0%;"))
        # one point spanning both sites credits one of them
        span = [ex_point("express.Request.headers", 30, 40)]
        self.assertTrue(self.total(self.run_recall("javascript-ext-express", lines, span)).startswith(
            "TOTAL oracle sites 3, found 1 -> recall 33.3%; points 1, over-match 0 -> precision 100.0%;"))
        # the Node map's line is the same with or without the Express points
        node = [ex_point("http.IncomingMessage.headers", 40)]
        without, with_ = (self.run_recall("javascript", lines, node), self.run_recall("javascript", lines, node + two + span))
        self.assertEqual((with_.returncode, with_.stdout, with_.stderr), (0, without.stdout, without.stderr))
        self.assertIn("TOTAL oracle sites 3, found 1 -> recall 33.3%; points 1, over-match 0", without.stdout)

    def test_EX_E35_claimed_line_tag_counts_and_the_no_callback_row_count(self):
        self.express_entries(EX_ENTRIES + [("express.Request.headers", "source", "http-request")])
        clean = ["child_process.exec\tcall\ta.ts\t10",
                 "express.IRouter.get\tcall\ta.ts\t20\tshape=maker",          # the route call: a callback row
                 "express.Request.body\tread\ta.ts\t20\tshape=inline-route",
                 "express.Request.body\tread\ta.ts\t21\tshape=inline-route",
                 "express.Request.body\tread\ta.ts\t22\tshape=typed",
                 "express.Request.body\tread\ta.ts\t23\tshape=alias",
                 "http.IncomingMessage.headers\tread\ta.ts\t24\tshape=typed"]
        pts = [ex_point("express.Request.body", 20), ex_point("express.Request.body", 22),
               ex_point("express.Request.body", 23), ex_point("express.Request.headers", 24)]
        r = self.run_recall("javascript-ext-express", clean, pts, "--map-only")
        out = r.stdout.splitlines()
        # claimed: body at 20, 21, 22 and headers at 24 (alias at 23 is not); found 20, 22, 24
        self.assertIn("claimed map-alone 3/4 (75.0%)", out, r.stdout + r.stderr)
        self.assertIn("no-callback-row 0", out)
        self.assertIn("shapes inline-route=2 typed=2 chain=0 module=0 maker=1 alias=1 wrapper=0 destructured=0 "
                      "untyped-receiver=0 other=0", out)
        # without --map-only no claimed line (it is the map-alone score)
        self.assertNotIn("claimed", self.run_recall("javascript-ext-express", clean, pts).stdout)
        # property (tag counts sum to the Express site total), exhaustive over the closed set:
        # the varying site takes each tag in turn
        tags = ("inline-route", "typed", "chain", "module", "maker", "alias", "wrapper", "destructured",
                "untyped-receiver", "other")
        for tag in tags:
            with self.subTest(tag=tag):
                r = self.run_recall("javascript-ext-express", clean + [f"express.Request.body\tread\ta.ts\t25\tshape={tag}"])
                n = self.counts(r)[0]
                (shapes,) = [l for l in r.stdout.splitlines() if l.startswith("shapes ")]
                counts = dict(kv.split("=") for kv in shapes.split()[1:])
                self.assertEqual(list(counts), list(tags))
                self.assertEqual(sum(map(int, counts.values())), n)
                self.assertEqual(n, 7)
        # an unknown tag, or none on an Express site: exit 2, no TOTAL
        for bad in ("express.Request.body\tread\ta.ts\t25\tshape=bogus", "express.Request.body\tread\ta.ts\t25",
                    "http.IncomingMessage.headers\tread\ta.ts\t26\tshape=Typed"):
            with self.subTest(bad=bad):
                r = self.run_recall("javascript-ext-express", clean + [bad])
                self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                self.assertNotIn("TOTAL", r.stdout)
                self.assertIn("shape tag", r.stderr)
        # an inline-route site whose callable has no callback row: only `listen` precedes it in b.ts
        no_row = clean + ["#file\t-\tb.ts\t1", "express.Application.listen\tcall\tb.ts\t5\tshape=maker",
                          "express.Request.body\tread\tb.ts\t6\tshape=inline-route"]
        self.assertIn("no-callback-row 1", self.run_recall("javascript-ext-express", no_row).stdout.splitlines())


def ex_point(api, line, end=None, role="source", facet="http-request", origin="map"):
    return {"where": {"file": "a.ts", "line": line, "end_line": end or line, "test": False},
            "labels": {"api": api, "role": role, "facet": facet, "origin": origin}}


C9_EXTRACT = ROOT / "docs/plans/express-map/evidence/c9-extract.py"
C9_COUNTS = {"http.IncomingMessage.url": 20, "http.IncomingMessage.headers": 24, "http.IncomingMessage.method": 4,
             "http.IncomingMessage.event:data": 2, "http.ServerResponse.end": 9, "http.ServerResponse.setHeader": 6}


class C9Rows(unittest.TestCase):
    """express-map slice 1: the 65 C9 label rows (C65, C78 (4))"""

    def test_EX_E34a_the_c9_rows_are_extracted_and_a_changed_count_fails(self):
        rows = [l.split("\t") for l in (ROOT / "docs/plans/express-map/evidence/c9-rows.tsv").read_text().splitlines()
                if not l.startswith("#")]
        self.assertEqual(len(rows), 65)
        import collections
        self.assertEqual(dict(collections.Counter(r[0] for r in rows)), C9_COUNTS)
        # headers and event:data each carry two labels, 12+12 and 1+1 (C65)
        self.assertEqual(collections.Counter((r[0], r[1], r[2]) for r in rows
                                             if r[0] == "http.IncomingMessage.headers"),
                         {("http.IncomingMessage.headers", "source", "http-request"): 12,
                          ("http.IncomingMessage.headers", "source", "network"): 12})
        # the extraction on a TSV holding those sites gives those rows; one site fewer fails
        sites = sorted({(r[0], r[3], r[4]) for r in rows})
        self.assertEqual(len(sites), 52)
        with tempfile.TemporaryDirectory() as d:
            tsv = pathlib.Path(d) / "oracle.tsv"
            body = [f"#framework\t{i}\t{f}\t{ln}" for i, f, ln in sites] + ["#framework\tnet.Socket.write\tx.ts\t1"]
            tsv.write_text("\n".join(body) + "\n")
            r = subprocess.run([PY, str(C9_EXTRACT), str(tsv)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout, (ROOT / "docs/plans/express-map/evidence/c9-rows.tsv").read_text())
            for drop in ("http.IncomingMessage.url", "http.IncomingMessage.event:data"):
                with self.subTest(drop):
                    first = next(i for i, b in enumerate(body) if b.split("\t")[1] == drop)
                    tsv.write_text("\n".join(body[:first] + body[first + 1:]) + "\n")
                    r = subprocess.run([PY, str(C9_EXTRACT), str(tsv)], capture_output=True, text=True)
                    self.assertEqual((r.returncode, r.stdout), (1, ""), r.stderr)
                    self.assertIn(drop, r.stderr)

C9_ROWS = ROOT / "docs/plans/express-map/evidence/c9-rows.tsv"
C9_NODE_SURFACE = """\
# c9 node surface
# node-runtime: v26.7.0
# typings: 6.0.3/26.6.4
# split: module
# package http http
http.IncomingMessage\tclass\tnode22\t-\t-
http.IncomingMessage.event:data\tevent\tnode22\t-\t-
http.IncomingMessage.headers\tproperty\tnode22\t-\t-
http.IncomingMessage.method\tproperty\tnode22\t-\t-
http.IncomingMessage.url\tproperty\tnode22\t-\t-
http.ServerResponse\tclass\tnode22\t-\t-
http.ServerResponse.end\tmethod\tnode22\t-\t-
http.ServerResponse.setHeader\tmethod\tnode22\t-\t-
"""
C9_EX_SURFACE = f"""\
# c9 express surface
# node-runtime: v26.7.0
# typings: express5 {EX_DIGEST5}
# base: surface.txt {"0" * 64}
# split: module
# package express express
express.Request\tinterface\texpress4\t-\tbases=http.IncomingMessage
express.Request.event:data\tevent\texpress4\t-\tinherited
express.Request.headers\tproperty\texpress4\t-\tinherited
express.Request.method\tproperty\texpress4\t-\tinherited
express.Request.url\tproperty\texpress4\t-\tinherited
express.Response\tinterface\texpress4\t-\tbases=http.ServerResponse
express.Response.end\tmethod\texpress4\t-\tinherited
express.Response.setHeader\tmethod\texpress4\t-\tinherited
"""
C9_LABELS = {"url": [("source", "http-request")], "headers": [("source", "http-request"), ("source", "network")],
             "method": [("source", "http-request")], "event:data": [("source", "http-request"), ("source", "network")],
             "end": [("sink", "html-render")], "setHeader": [("config", "header")]}
# the site shapes of the fixture: claimed for url, method, end and setHeader (39 rows)
C9_TAGS = {"url": "typed", "headers": "alias", "method": "inline-route", "event:data": "alias", "end": "chain",
           "setHeader": "typed"}
C9_FORMS = {"url": "read", "headers": "read", "method": "read", "event:data": "event", "end": "call", "setHeader": "call"}


class C9Line(unittest.TestCase):
    """express-map slice 4: `recall.py --c9` (C9, C19, C32, C57, C65)"""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(subprocess.run, ["rm", "-rf", str(self.tmp)])
        (self.tmp / "surface.txt").write_text(C9_NODE_SURFACE)
        (self.tmp / "express-surface.txt").write_text(C9_EX_SURFACE)
        for name, surface, owners in (("javascript", "surface.txt", ("http.IncomingMessage", "http.ServerResponse")),
                                      ("javascript-ext-express", "express-surface.txt", ("express.Request", "express.Response"))):
            body = ""
            for m, labs in C9_LABELS.items():
                owner = owners[0] if m in ("url", "headers", "method", "event:data") else owners[1]
                body += f"  - {{api: '{owner}.{m}', roles: [" + ", ".join(
                    f"{{role: {r}, facet: {f}}}" for r, f in labs) + "]}\n"
            (self.tmp / f"{name}.yaml").write_text(f"lang: javascript\nsurface: {self.tmp / surface}\nentries:\n{body}")
        self.rows = [l.split("\t") for l in C9_ROWS.read_text().splitlines() if not l.startswith("#")]
        self.sites = sorted({(r[0], r[3], int(r[4])) for r in self.rows})

    def tsv(self, drop=()):
        head = ["#node\tv26.7.0\t-\t0", "#typings\t6.0.3/26.6.4\t-\t0", EX_TYPINGS]
        head += [f"#file\t-\t{f}\t1" for f in sorted({f for _, f, _ in self.sites})]
        body = []
        for sid, f, ln in self.sites:
            if (sid, f, ln) in drop:
                continue
            m = sid.split(".", 2)[2]
            body += [f"#framework\t{sid}\t{f}\t{ln}", f"{sid}\t{C9_FORMS[m]}\t{f}\t{ln}\tshape={C9_TAGS[m]}"]
        return "".join(l + "\n" for l in head + body)

    def points(self):
        """the Express map's points on every url and end row, the Node overlay's on every headers row"""
        out = []
        for sid, role, facet, f, ln in self.rows:
            m = sid.split(".", 2)[2]
            api, origin = {"url": ("express.Request.url", "map"), "end": ("express.Response.end", "map"),
                           "headers": ("http.IncomingMessage.headers", "overlay")}.get(m, (None, None))
            if api:
                out.append({"where": {"file": f, "line": int(ln), "end_line": int(ln), "test": False},
                            "labels": {"api": api, "role": role, "facet": facet, "origin": origin}})
        return out

    def run_recall(self, *args, rows=C9_ROWS, tsv=None, poi=None):
        t = self.tmp / "oracle.tsv"
        t.write_text(tsv if tsv is not None else self.tsv())
        ov = self.tmp / "overlay.yaml"
        ov.write_text(f"# overlay\n# tsv-sha256: {hashlib.sha256(t.read_bytes()).hexdigest()}\nrules: []\n")
        p = self.tmp / "poi.jsonl"
        p.write_text("".join(json.dumps(r) + "\n" for r in (self.points() if poi is None else poi)))
        return subprocess.run([PY, str(RECALL), str(self.tmp / "javascript-ext-express.yaml"), str(t), str(p),
                               "--overlay", str(ov), "--c9", str(rows), *args], capture_output=True, text=True, timeout=60)

    def test_EX_E34_the_c9_line_and_its_refusals(self):
        self.assertEqual(len(self.rows), 65)
        # with the overlay: url 20 and end 9 by the Express map (one to one), headers 24 by the
        # Node overlay; method, event:data and setHeader have no point
        r = self.run_recall()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("c9 overlay 53/65", r.stdout.splitlines())
        # the map alone: the claimed rows (url 20, method 4, end 9, setHeader 6), found 29
        r = self.run_recall("--map-only")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("c9 claimed-map 29/39", r.stdout.splitlines())
        self.assertNotIn("c9 overlay", r.stdout)
        # a point of another label credits no row
        wrong = [dict(p, labels=dict(p["labels"], facet="network")) for p in self.points() if "url" in p["labels"]["api"]]
        self.assertIn("c9 overlay 0/65", self.run_recall(poi=wrong).stdout.splitlines())
        # refusals, each exit 3 with no TOTAL: 64 rows; one row changed (the count kept); a row with no site
        lines = C9_ROWS.read_text().splitlines(keepends=True)
        short, edited = self.tmp / "c9-64.tsv", self.tmp / "c9-edited.tsv"
        short.write_text("".join(lines[:-1]))
        edited.write_text("".join(lines[:-1]) + lines[-1].rsplit("\t", 1)[0] + "\t99999\n")
        r0, f0, l0 = self.rows[0][0], self.rows[0][3], int(self.rows[0][4])
        for what, kw, want in (("64 rows", {"rows": short}, "64 rows"),
                               ("a changed hash", {"rows": edited}, "sha256"),
                               ("a row with no site", {"tsv": self.tsv(drop={(r0, f0, l0)})}, "matches no Node site")):
            with self.subTest(what):
                r = self.run_recall(**kw)
                self.assertEqual(r.returncode, 3, r.stdout + r.stderr)
                self.assertNotIn("TOTAL", r.stdout)
                self.assertIn(want, r.stderr)



# php-map slice 4: the `php` branch (C25, C42, C52-C54, C61; impact-2 H3, H4). The surface
# binding header is the oracle's `#phpstan` line (C52); kinds as coverage/php-api-surface.txt
PHP_PHAR, PHP_STUBS = "a" * 64, "b" * 40
PHP_SURFACE = f"""\
# php test surface
# phpstan-stubs: {PHP_PHAR} {PHP_STUBS}
# split: module
# package Core Core
# package PDO PDO
# package language language
# package mysqli mysqli
# package standard standard
# package stream stream
# package superglobals superglobals
Core.ArrayAccess\tinterface\tphp7.4\t-\t-
Core.Exception\tclass\tphp7.4\t-\tbases=Core.Throwable
Core.Exception.getMessage\tmethod\tphp7.4\t-\t-
Core.Throwable\tinterface\tphp7.4\t-\t-
Core.UnitEnum\tinterface\tphp8.1\t-\tadded=8.1
Core.Tr\ttrait\tphp7.4\t-\t-
Core.Suit\tenum\tphp8.1\t-\tadded=8.1;bases=Core.UnitEnum
PDO.PDO\tclass\tphp7.4\t-\t-
PDO.PDO.query\tmethod\tphp7.4\t-\treturns=PDO.PDOStatement
PDO.PDOStatement\tclass\tphp7.4\t-\t-
language.include\tconstruct\tphp7.4\t-\t-
mysqli.mysqli\tclass\tphp7.4\t-\t-
mysqli.mysqli.affected_rows\tproperty\tphp7.4\t-\t-
standard.exec\tfunction\tphp7.4\t-\t-
stream.php://input\tstream\tphp7.4\t-\t-
superglobals.$_GET\tvariable\tphp7.4\t-\t-
"""
PHP_ENTRIES = [("standard.exec", "sink", "process-exec"), ("PDO.PDO.query", "sink", "sql"),
               ("PDO.PDO", "sink", "sql"), ("superglobals.$_GET", "source", "http-request"),
               ("language.include", "sink", "code-eval"), ("stream.php://input", "source", "http-request"),
               ("mysqli.mysqli.affected_rows", "source", "database")]
PHP_HEAD = [f"#phpstan\t{PHP_PHAR}\t{PHP_STUBS}\t0", "#file\t-\ta.php\t1"]
COUNTED_PHP = ("not-in-surface", "refused-path", "error-file", "internal-error", "rule-error", "shadowed",
               "runtime-reflection", "fact-name-skipped", "overrides-builtin", "stream-wider",
               "not-kept-extension", "removed-at-phpversion", "dynamic-callee")


class Php(unittest.TestCase):
    """php-map slice 4: the `php` branch of recall.py, P55-P61, over a PHP map, surface and TSV"""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(subprocess.run, ["rm", "-rf", str(self.tmp)])
        (self.tmp / "surface.txt").write_text(PHP_SURFACE)
        self.entries(PHP_ENTRIES)
        self.head, self.tsv, self.poi = list(PHP_HEAD), [], []

    def entries(self, entries):
        (self.tmp / "map.yaml").write_text(
            f"lang: php\nsurface: {self.tmp / 'surface.txt'}\nentries:\n" + "".join(
                f"  - {{api: '{a}', role: {r}, facet: {f}}}\n" for a, r, f in entries))
        self.labels = {a: (r, f) for a, r, f in entries}

    def site(self, api, form, line, point=None, file="a.php"):
        """an oracle site; a point on it labelled `point` (default `api`; False: none)"""
        self.tsv.append(f"{api}\t{form}\t{file}\t{line}")
        if point is not False:
            self.point(point or api, line, file=file)

    def point(self, api, line, origin="map", file="a.php"):
        role, facet = self.labels[api]
        self.poi.append({"where": {"file": file, "line": line, "end_line": line, "test": False},
                         "labels": {"api": api, "role": role, "facet": facet, "origin": origin}})

    run_recall, row, total, syms = JavaScript.run_recall, JavaScript.row, JavaScript.total, JavaScript.syms
    overlay = JavaScript.overlay

    def test_PHP_P55_a_php_site_whose_id_is_in_no_surface_exits_3(self):
        self.site("standard.exec", "call", 10)
        self.assertEqual(self.row(self.run_recall(), "standard.exec"), (1, 1, 0))
        self.tsv.append("standard.nope\tcall\ta.php\t11")
        r = self.run_recall()
        self.assertEqual(r.returncode, 3, r.stderr)
        self.assertNotIn("TOTAL", r.stdout)
        self.assertIn("1 uses resolve to ids not in", r.stderr)


    def test_PHP_P56_the_phpstan_line_binds_the_oracle_to_the_surface(self):
        # C52: exactly one `#phpstan` line, equal byte for byte to the surface's
        # `# phpstan-stubs:` header; a carriage return is refused, never translated
        self.site("standard.exec", "call", 10)
        good = PHP_HEAD[0]
        bad = {"none": [], "two": [good, good], "phar differs": [good.replace("a" * 64, "c" * 64)],
               "stubs differ": [good.replace("b" * 40, "d" * 40)], "a space": [good.replace("\t0", " \t0")]}
        for what, head in bad.items():
            with self.subTest(what):
                self.head = [*head, "#file\t-\ta.php\t1"]
                r = self.run_recall()
                self.assertEqual(r.returncode, 4, r.stderr)
                self.assertNotIn("TOTAL", r.stdout)
                self.assertIn("#phpstan", r.stderr)
        with self.subTest("a CR"):
            r = self.run_recall(tsv="".join(l + "\n" for l in [good + "\r", "#file\t-\ta.php\t1", *self.tsv]))
            self.assertEqual(r.returncode, 2, r.stderr)
            self.assertIn("carriage return", r.stderr)
            self.assertNotIn("TOTAL", r.stdout)
        with self.subTest("a surface with no header"):
            (self.tmp / "surface.txt").write_text(PHP_SURFACE.replace(f"# phpstan-stubs: {PHP_PHAR} {PHP_STUBS}\n", ""))
            self.head = list(PHP_HEAD)
            self.assertEqual(self.run_recall().returncode, 4)
        (self.tmp / "surface.txt").write_text(PHP_SURFACE)
        self.head = list(PHP_HEAD)
        self.assertEqual(self.row(self.run_recall(), "standard.exec"), (1, 1, 0))


    def test_PHP_P57_every_php_count_is_in_the_total_suffix_in_order_and_foreign_ones_exit_2(self):
        # C53, C129: one `#count` row per (category, file, line), a line not a use; none is a
        # site, the oracle's own not-in-surface included (a declaration its id rule cannot name)
        self.site("standard.exec", "call", 10)
        self.tsv += [f"#count\t{c}\ta.php\t{20 + i}" for i, c in enumerate(COUNTED_PHP)]
        self.tsv += ["#count\tinternal-error\t-\t0", "#count\trule-error\ta.php\t7"]
        total = self.total(self.run_recall())
        want = " ".join(f"{c}={2 if c in ('internal-error', 'rule-error') else 1}" for c in COUNTED_PHP)
        self.assertTrue(total.endswith("; counted " + want), total)
        self.assertTrue(total.startswith("TOTAL oracle sites 1, found 1 -> recall 100.0%;"), total)
        # a JS category, and a Go/Python one, on PHP: refused
        for foreign in ("semantic-file", "any"):
            with self.subTest(foreign):
                r = self.run_recall(tsv="".join(l + "\n" for l in [*PHP_HEAD, f"#count\t{foreign}\ta.php\t3", *self.tsv]))
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertNotIn("TOTAL", r.stdout)
        # a PHP-only category on JavaScript: refused
        js = self.tmp / "js"
        js.mkdir()
        (js / "surface.txt").write_text(JS_SURFACE)
        (js / "map.yaml").write_text(f"lang: javascript\nsurface: {js / 'surface.txt'}\nentries:\n"
                                     "  - {api: 'child_process.exec', role: sink, facet: process-exec}\n")
        (js / "oracle.tsv").write_text("".join(l + "\n" for l in [*JS_HEAD, "child_process.exec\tcall\ta.ts\t10",
                                                                    "#count\tstream-wider\ta.ts\t11"]))
        (js / "poi.jsonl").write_text("")
        r = subprocess.run([PY, str(RECALL), str(js / "map.yaml"), str(js / "oracle.tsv"), str(js / "poi.jsonl")],
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn("malformed oracle line", r.stderr)


    @needs_yaml
    def test_PHP_P58_forms_per_php_kind_and_role(self):
        # C54: a call (`new` printed as call) for every kind but property and variable; a
        # property is read, and in config or sink also written; a superglobal is read only (C41)
        rc, s = load_recall(), self.syms()
        call = {"standard.exec": "function", "PDO.PDO": "class", "Core.ArrayAccess": "interface",
                "Core.Tr": "trait", "Core.Suit": "enum", "PDO.PDO.query": "method",
                "language.include": "construct", "stream.php://input": "stream"}
        for sid, kind in call.items():
            self.assertEqual(s[sid].kind, kind)
        for role in ("source", "sink", "config", "propagator"):
            with self.subTest(role):
                self.assertEqual({a: rc.forms_for(s[a], role, "php") for a in call}, {a: {"call"} for a in call})
                self.assertEqual(rc.forms_for(s["superglobals.$_GET"], role, "php"), {"ref"})
                self.assertEqual(rc.forms_for(s["mysqli.mysqli.affected_rows"], role, "php"),
                                 {"ref", "write"} if role in ("config", "sink") else {"ref"})
        # the same kinds keep their Python cascade without lang="php"
        self.assertEqual(rc.forms_for(s["superglobals.$_GET"], "sink"), {"ref", "call", "write"})


    def skip_include(self):
        mp = self.tmp / "map.yaml"
        mp.write_text(mp.read_text().replace("{api: 'language.include', role: sink, facet: code-eval}",
                                             "{api: 'language.include', role: sink, facet: code-eval, skip_literal: [0]}"))

    def test_PHP_P59_an_include_whose_operand_the_oracle_marks_literal_is_left_out(self):
        # C42, C61: `include __DIR__ . '/a.php'` (marked) gets no point by design, so it leaves
        # the denominator and is counted; a mark off position 0 keeps the site; a malformed,
        # duplicate or unknown mark exits 2
        self.site("language.include", "call", 10, point=False)            # include __DIR__ . '/x.php'
        self.site("language.include", "call", 11, point=False)            # mark on position 1: kept
        self.site("language.include", "call", 12)                         # include $p
        self.tsv += ["#literal\tlanguage.include\ta.php\t10\t0", "#literal\tlanguage.include\ta.php\t11\t1"]
        self.skip_include()
        r = self.run_recall()
        self.assertTrue(self.total(r).startswith("TOTAL oracle sites 2, found 1 -> "), self.total(r))
        self.assertIn("; skipped literal 1", self.total(r))
        self.assertNotIn("unresolved", self.total(r))                      # JavaScript's only
        self.assertEqual(self.row(r, "language.include"), (2, 1, 0))
        self.assertIn("      miss  a.php:11", r.stdout.splitlines())
        for bad in (["#literal\tlanguage.include\ta.php\t12\tx"], ["#literal\tlanguage.include\ta.php\t12"],
                    ["#literal\tlanguage.include\ta.php\t12\t0"] * 2, ["#literal\tlanguage.nope\ta.php\t12\t0"]):
            with self.subTest(bad):
                r = self.run_recall(tsv="".join(l + "\n" for l in [*PHP_HEAD, *self.tsv, *bad]))
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertNotIn("TOTAL", r.stdout)


    def test_PHP_P60_php_overlay_records_need_the_overlay_and_go_is_unchanged(self):
        # C54, H4: an `origin: overlay` record is scored only with --overlay on PHP; a Go
        # TSV scored with overlay records and no --overlay keeps its TOTAL (regress-go)
        self.site("PDO.PDO.query", "call", 10)
        self.assertEqual(self.row(self.run_recall(), "PDO.PDO.query"), (1, 1, 0))
        self.point("PDO.PDO.query", 11, origin="overlay")
        for extra in ([], ["--map-only"]):
            with self.subTest(extra=extra):
                r = self.run_recall(*extra)
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertNotIn("TOTAL", r.stdout)
                self.assertIn("--overlay", r.stderr)
        self.assertEqual(self.row(self.run_recall("--overlay", self.overlay()), "PDO.PDO.query"), (1, 1, 1))
        go = self.tmp / "go"
        go.mkdir()
        (go / "go.txt").write_text("# symbol\tkind\tsince\tdeprecated\tdetail\n"
                                   "os/exec.Command\tfunc\tgo1\t-\t(string, ...string) *Cmd\n")
        (go / "go.yaml").write_text(f"lang: go\nsurface: {go / 'go.txt'}\nentries:\n"
                                    "  - {api: os/exec.Command, role: sink, facet: process-exec}\n")
        (go / "oracle.tsv").write_text("#file\t-\tmain.go\t1\nos/exec.Command\tcall\tmain.go\t9\n"
                                       "os/exec.Command\tcall\tmain.go\t12\n")
        recs = [{"where": {"file": "main.go", "line": ln, "end_line": ln, "test": False},
                 "labels": {"api": "os/exec.Command", "role": "sink", "origin": o}} for ln, o in ((9, "map"), (12, "overlay"))]
        (go / "poi.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
        r = subprocess.run([PY, str(RECALL), str(go / "go.yaml"), str(go / "oracle.tsv"), str(go / "poi.jsonl")],
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("TOTAL oracle sites 2, found 2 -> recall 100.0%; points 2, over-match 0 -> precision 100.0%; "
                      "function values (invisible to patterns) 0\n", r.stdout)


    def test_PHP_C130_sites_in_php_test_files_are_left_out_as_their_points_are(self):
        # C130: recall drops a point feed flags `test`; its php branch drops the oracle's sites
        # in the files feed.is_test flags, so test files are excluded on both sides
        def record(file, line, test):
            return {"where": {"file": file, "line": line, "end_line": line, "test": test},
                    "labels": {"api": "standard.exec", "role": "sink", "facet": "process-exec", "origin": "map"}}
        self.head += ["#file\t-\ttests/x.php\t1"]
        self.tsv.append("standard.exec\tcall\ttests/x.php\t5")
        self.poi.append(record("tests/x.php", 5, True))
        # every site in a test file: nothing is measured, so the run is refused, with no TOTAL
        r = self.run_recall()
        self.assertEqual(r.returncode, 3, r.stdout)
        self.assertNotIn("TOTAL", r.stdout)
        self.assertIn("0 sites outside test files (1 in test files)", r.stderr)
        # beside a site elsewhere: left out, and counted in the TOTAL suffix
        self.head += ["#file\t-\tsrc/FooTest.php\t1", "#file\t-\tsrc/contest.php\t1"]
        self.tsv += ["standard.exec\tcall\tsrc/FooTest.php\t3", "standard.exec\tcall\tsrc/contest.php\t4"]
        self.site("standard.exec", "call", 10)
        r = self.run_recall()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.row(r, "standard.exec"), (2, 1, 0))
        self.assertTrue(self.total(r).startswith("TOTAL oracle sites 2, found 1 -> recall 50.0%;"), self.total(r))
        self.assertIn("; skipped literal 0; test-file sites 2", self.total(r))
        self.assertNotIn("tests/x.php", r.stdout)

    def test_PHP_R1S3_a_tsv_that_is_not_utf8_exits_2_at_its_line(self):
        # security round 1, Minor 3: the TSV is read as UTF-8 whatever the locale; a byte that is
        # not exits 2 naming file:line, never a traceback (Go's reading of the shared line too)
        self.site("standard.exec", "call", 10)
        t, p = self.tmp / "oracle.tsv", self.tmp / "poi.jsonl"
        p.write_text("".join(json.dumps(r) + "\n" for r in self.poi))
        go = self.tmp / "go"
        go.mkdir()
        (go / "go.txt").write_text("# symbol\tkind\tsince\tdeprecated\tdetail\n"
                                   "os/exec.Command\tfunc\tgo1\t-\t(string, ...string) *Cmd\n")
        (go / "go.yaml").write_text(f"lang: go\nsurface: {go / 'go.txt'}\nentries:\n"
                                    "  - {api: os/exec.Command, role: sink, facet: process-exec}\n")
        (go / "poi.jsonl").write_text("")
        runs = {"php": (self.tmp / "map.yaml", "".join(l + "\n" for l in [*self.head, *self.tsv]).encode()
                        + b"standard.exec\tcall\tb\xff.php\t3\n", len(self.head) + len(self.tsv) + 1),
                "go": (go / "go.yaml", b"#file\t-\tmain.go\t1\nos/exec.Command\tcall\tm\xe9.go\t9\n", 2)}
        for lang, (m, data, line) in runs.items():
            with self.subTest(lang):
                t.write_bytes(data)
                r = subprocess.run([PY, str(RECALL), str(m), str(t), str(p if lang == "php" else go / "poi.jsonl")],
                                   capture_output=True, text=True, timeout=60, env={**os.environ, "LC_ALL": "C"})
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertNotIn("Traceback", r.stderr)
                self.assertIn(f"{t}:{line}: not UTF-8", r.stderr)
                self.assertNotIn("TOTAL", r.stdout)

    def test_PHP_R2S2_the_php_branch_runs_under_python_isolated(self):
        # security round 2's note: under `python -I` the script's own directory is not on
        # sys.path; the php branch finds tools/feed.py as recall finds build/, from its own path
        self.site("standard.exec", "call", 10)
        t, p = self.tmp / "oracle.tsv", self.tmp / "poi.jsonl"
        t.write_text("".join(l + "\n" for l in [*self.head, *self.tsv]))
        p.write_text("".join(json.dumps(r) + "\n" for r in self.poi))
        r = subprocess.run([PY, "-I", str(RECALL), str(self.tmp / "map.yaml"), str(t), str(p)],
                           capture_output=True, text=True, timeout=60, cwd=self.tmp)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("TOTAL oracle sites 1, found 1 -> recall 100.0%;", r.stdout)

    @needs_yaml
    def test_PHP_P61_php_miss_paths_are_escaped_and_lang_php_is_imported_lazily(self):
        # C38, C54: a .php or .phtml path in the miss and over-match listings prints its Cc, Cf,
        # Cs, Zl and Zp characters as \uXXXX, as a JS path does; other paths are unchanged
        bad, tpl = "a‮.php", "t .phtml"
        self.site("standard.exec", "call", 10, point=False, file=bad)
        self.site("standard.exec", "call", 11, point=False, file=tpl)
        self.point("standard.exec", 12, file=bad)
        self.head += [f"#file\t-\t{bad}\t1", f"#file\t-\t{tpl}\t1"]
        r = self.run_recall()
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = r.stdout.splitlines()
        self.assertIn("      miss  a\\u202e.php:10", lines)
        self.assertIn("      miss  t\\u2028.phtml:11", lines)
        self.assertIn("      extra a\\u202e.php:12", lines)
        self.assertTrue(r.stdout.isascii(), r.stdout)
        rc = load_recall()
        self.assertEqual(rc.shown("x‮.inc"), "x‮.inc")                 # not a PHP_EXT path
        self.assertEqual(rc.shown("x‮.go"), "x‮.go")
        # H3: importing recall (Makefile `import recall`, feasibility-express) never needs
        # build/lang/php.py; a PHP run imports it inside its branch
        blocked = ("import sys; sys.modules['lang.php'] = None; sys.path.insert(0, 'tools'); import recall; "
                   "assert 'lang.php' not in sys.modules or sys.modules['lang.php'] is None; print('ok')")
        p = subprocess.run([PY, "-c", blocked], cwd=ROOT, capture_output=True, text=True, timeout=60)
        self.assertEqual((p.returncode, p.stdout), (0, "ok\n"), p.stderr)
        self.assertNotRegex(RECALL.read_text(), r"(?m)^(from lang\.php|import lang\.php|from lang import php)")


if __name__ == "__main__":
    unittest.main()
