"""
tools/feed.py (T24): the Python branches — module scope, the Python test flag,
and paths with a tab, CR or LF refused and counted. java-map T44 pins the Go
branches before the Java change; T31 is the Java branch (C44, C47).
"""
import collections, hashlib, json, os, pathlib, subprocess, sys, tempfile, unicodedata, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
FEED = ROOT / "tools/feed.py"


def result(path, line, enclosing=None):
    extra = {"message": "m", "severity": "INFO", "lines": "os.system(x)", "fingerprint": "fp",
             "metadata": {"role": "sink", "facet": "process-exec", "api": "os.system"}}
    if enclosing:
        extra["enclosing_context"] = [enclosing]
    return {"check_id": "rules.python.poi-sink-process-exec", "path": path,
            "start": {"line": line}, "end": {"line": line}, "extra": extra}


def feed(results, root="corpus/p", anchors=None):
    """(records, stats) for a scan whose results are `results`, rooted at `root`;
    `anchors`, if given, is the text of the --anchors file"""
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump({"results": results, "errors": [], "paths": {"scanned": []}}, f)
    extra = []
    if anchors is not None:
        with tempfile.NamedTemporaryFile("w", suffix=".tsv", delete=False, encoding="utf-8", newline="") as t:
            t.write(anchors)
        extra = ["--anchors", t.name]
    try:
        r = subprocess.run([sys.executable, str(FEED), f.name, "--root", root, *extra],
                           capture_output=True, text=True, timeout=60)
    finally:
        pathlib.Path(f.name).unlink()
        if extra:
            pathlib.Path(extra[1]).unlink()
    if r.returncode:
        raise AssertionError(r.stderr)
    return [json.loads(l) for l in r.stdout.splitlines()], json.loads(r.stderr)


class Python(unittest.TestCase):
    """T24"""

    def test_module_level_match_is_anchored_to_the_module(self):
        (rec,), _ = feed([result("corpus/p/pkg/mod.py", 7)])
        self.assertEqual((rec["where"]["scope"], rec["where"]["function"], rec["where"]["function_line"]),
                         ("module", "<module>", 1))
        self.assertEqual(rec["where"]["file"], "pkg/mod.py")

    def test_python_test_files_are_flagged(self):
        fn = {"name": "f", "kind": "function", "start": {"line": 1}}
        paths = {"tests/x.py": True, "pkg/testing/x.py": True, "pkg/test_x.py": True,
                 "pkg/x_test.py": True, "conftest.py": True, "pkg/conftest.py": True,
                 "pkg/x.py": False, "pkg/testsuite.py": False, "pkg/contest.py": False,
                 "pkg/tests.py": False, "latest/x.py": False}
        recs, _ = feed([result(f"corpus/p/{p}", 2, fn) for p in paths])
        self.assertEqual({r["where"]["file"]: r["where"]["test"] for r in recs}, paths)

    def test_paths_with_tab_cr_or_lf_are_refused_and_counted(self):
        bad = ["a\tb.py", "a\rb.py", "a\nb.py", "x\ty.go"]
        recs, stats = feed([result(f"corpus/p/{p}", 1) for p in bad + ["ok.py"]])
        self.assertEqual([r["where"]["file"] for r in recs], ["ok.py"])
        self.assertEqual((stats["refused_path"], stats["emitted"]), (4, 1))

    def test_go_scan_has_no_refused_path_stat(self):
        _, stats = feed([result("corpus/p/main.go", 1)])
        self.assertNotIn("refused_path", stats)



GO_SRC = """\
package main

import (
\t"net/http"
\t"os/exec"
)

var h = withUser(func(w http.ResponseWriter, r *http.Request) {
\t_ = exec.Command(r.URL.Query().Get("c")).Run()
})

var (
\tother = 1
\tg     = wrap(func() {
\t\t_ = exec.Command("x").Run()
\t})
)
"""


def go_result(path, line, lines="exec.Command(x)", enclosing=None, binds=None):
    r = result(path, line, enclosing)
    r["check_id"] = "rules.go.poi-sink-process-exec"
    r["extra"]["lines"] = lines
    r["extra"]["metadata"]["api"] = "os/exec.Command"
    if binds:
        r["extra"]["metavars"] = binds
    return r


class GoPinned(unittest.TestCase):
    """T44: the Go branches as they are before the Java change (impact-3b §1-2)"""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(subprocess.run, ["rm", "-rf", str(self.tmp)])
        (self.tmp / "main.go").write_text(GO_SRC)

    def where(self, rec):
        w = rec["where"]
        return w["file"], w["function"], w["function_line"], w["scope"], w["test"]

    def test_T44_go_test_files_and_testdata_are_flagged_and_nothing_else(self):
        fn = {"name": "f", "kind": "function", "start": {"line": 1}}
        paths = {"pkg/x_test.go": True, "testdata/x.go": True, "pkg/testdata/x.go": True,
                 "pkg/x.go": False, "src/test/x.go": False, "pkg/tests/x.go": False,
                 "pkg/testing/x.go": False, "pkg/test_x.go": False, "pkg/mytestdata/x.go": False}
        recs, _ = feed([go_result(f"corpus/p/{p}", 2, enclosing=fn) for p in paths])
        self.assertEqual({r["where"]["file"]: r["where"]["test"] for r in recs}, paths)

    def test_T44_go_anchors_enclosing_dollar_f_package_var_and_package(self):
        root = str(self.tmp)
        go = f"{root}/main.go"
        fn = {"name": "handle", "kind": "function", "start": {"line": 3}}
        recs, _ = feed([
            go_result(go, 9, enclosing=fn),                                      # engine context
            go_result(go, 4, lines="func serve(w http.ResponseWriter) {",
                      binds={"$F": {"abstract_content": "serve"}}),              # a declaration
            go_result(go, 9),                                                    # var h = f(func ...)
            go_result(go, 15),                                                   # inside var ( ... )
            go_result(go, 4, lines='"net/http"'),                                # top level
        ], root=root)
        self.assertEqual([self.where(r) for r in recs], [
            ("main.go", "handle", 3, "function", False),
            ("main.go", "serve", 4, "function", False),
            ("main.go", "h", 8, "package-var", False),
            ("main.go", "g", 14, "package-var", False),
            ("main.go", None, None, "package", False),
        ])

    def test_T44_go_stats_hold_no_java_counters(self):
        go = f"{self.tmp}/main.go"
        _, stats = feed([go_result(go, 9), go_result(go, 4, lines='"net/http"')], root=str(self.tmp))
        self.assertEqual(stats, {"total": 2, "unlabelled": 2, "emitted": 2})
        for k in ("unicode_escape_files", "invisible_names", "bidi_lines"):
            self.assertNotIn(k, stats)



COMPOSE = ROOT / "tools/compose.py"
BIDI = [chr(c) for c in (*range(0x202A, 0x202F), *range(0x2066, 0x206A))]
CONTROLS = [chr(c) for c in (*range(0x00, 0x20), *range(0x7F, 0xA0)) if chr(c) != "\n"]


def java_result(path, line, api, role, facet, enclosing=(), lines="x"):
    r = result(path, line)
    r["check_id"] = f"rules.java.poi-java-{role}-{facet}"
    r["extra"]["lines"] = lines
    r["extra"]["metadata"] = {"role": role, "facet": facet, "api": api}
    if enclosing:
        r["extra"]["enclosing_context"] = list(enclosing)
    return r


def ctx(kind, name, line):
    return {"kind": kind, "name": name, "start": {"line": line}}


def engine_feed(root, rels):
    """(records, stats): the pinned engine with rules/java over `rels` under
    `root`, flags as tools/scan.sh, then feed"""
    og = subprocess.run(["bash", "-c", f"source '{ROOT}/tools/_common.sh'; resolve_engine"],
                        capture_output=True, text=True, check=True).stdout
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        out = f.name
    try:
        subprocess.run([og, "scan", "--config", str(ROOT / "rules/java"), "--taint-interfile",
                        "--taint-interfile-depth=-1", "--taint-intrafile", "--dataflow-traces",
                        "--output-enclosing-context", "--timeout", "0", "--json", "--quiet", "--output", out,
                        *[str(root / r) for r in rels]], check=True, capture_output=True, timeout=300)
        r = subprocess.run([sys.executable, str(FEED), out, "--root", str(root)],
                           capture_output=True, text=True, timeout=60)
    finally:
        pathlib.Path(out).unlink()
    if r.returncode:
        raise AssertionError(r.stderr)
    return [json.loads(l) for l in r.stdout.splitlines()], json.loads(r.stderr)


class Java(unittest.TestCase):
    """T31 (C44, C47): the Java test flag, the <type> anchor, and the escape,
    invisible-name and bidi counters"""

    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(subprocess.run, ["rm", "-rf", str(self.tmp)])

    def src(self, rel, text):
        (self.tmp / rel).parent.mkdir(parents=True, exist_ok=True)
        (self.tmp / rel).write_text(text)
        return str(self.tmp / rel)

    def compose(self, recs):
        poi = self.tmp / "poi.jsonl"
        poi.write_text("".join(json.dumps(r) + "\n" for r in recs))
        return subprocess.run([sys.executable, str(COMPOSE), str(poi), "source-sink"],
                               capture_output=True, text=True, timeout=60)

    def test_T31_java_test_files_are_flagged_by_a_src_test_segment(self):
        fn = ctx("function", "m", 1)
        paths = {"src/test/java/p/XTest.java": True, "core/src/test/java/p/X.java": True,
                 "src/main/java/p/X.java": False, "src/main/java/test/X.java": False,
                 "src/testing/X.java": False, "tests/X.java": False, "testdata/X.java": False,
                 "p/X_test.java": False}
        recs, _ = feed([java_result(f"corpus/p/{p}", 2, "a.B", "sink", "x", [fn]) for p in paths])
        self.assertEqual({r["where"]["file"]: r["where"]["test"] for r in recs}, paths)

    def test_T31_code_outside_a_method_is_anchored_to_its_type_and_composes(self):
        path = self.src("p/X.java", "package p;\nclass X {}\n")
        x, inner = ctx("class", "X", 3), ctx("class", "Inner", 8)
        recs, _ = feed([
            # a field initialiser and a static {} block: the class is the innermost context
            java_result(path, 4, "java.lang.System.getenv", "source", "env", [x]),
            java_result(path, 6, "java.lang.Runtime.exec", "sink", "process-exec", [x]),
            java_result(path, 9, "java.lang.System.getenv", "source", "env", [inner, x]),
            java_result(path, 11, "java.lang.Runtime.exec", "sink", "process-exec",
                        [ctx("function", "m", 11), x]),
            java_result(path, 1, "java.lang.Runtime.exec", "sink", "process-exec"),   # no context
        ], root=str(self.tmp))
        self.assertEqual([(r["where"]["function"], r["where"]["function_line"], r["where"]["scope"])
                          for r in recs],
                         [("X.<type>", 3, "type"), ("X.<type>", 3, "type"), ("X.Inner.<type>", 8, "type"),
                          ("m", 11, "function"), ("<type>", 1, "type")])
        c = self.compose(recs)
        self.assertEqual(c.returncode, 0, c.stderr)
        self.assertEqual([l for l in c.stdout.splitlines() if not l.startswith(" ")], ["p/X.java:3 X.<type>"])

    def test_T31_every_jls_unicode_escape_counts_its_file_once_point_or_not(self):
        # D.java: the escapes hide its only sink from the engine (no point); E.java:
        # an even backslash run is no escape; F.java: three backslashes are one; A.java
        # has a point and no escape
        files = {"p/A.java": 'class A {\n  String s = System.getProperty("x");\n}\n',
                 "p/D.java": 'class D {\n  void m(String c) throws Exception {\n'
                             '    String s = "\\u0022 + Runtime.getRuntime().exec(c) + \\u0022";\n  }\n}\n',
                 "p/E.java": 'class E {\n  String s = "\\\\u0041";\n}\n',
                 "p/F.java": 'class F {\n  // \\\\\\u000a int x;\n}\n'}
        for rel, text in files.items():
            self.src(rel, text)
        recs, stats = engine_feed(self.tmp, list(files))
        self.assertEqual([(r["where"]["file"], r["labels"]["api"]) for r in recs],
                         [("p/A.java", "java.lang.System.getProperty")])
        self.assertEqual(stats["unicode_escape_files"], 2)
        self.assertNotIn("unreadable_java", stats)

    def test_T31_an_unreadable_scanned_java_file_is_counted_never_clean(self):
        gone = str(self.tmp / "p/Gone.java")
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump({"results": [], "errors": [], "paths": {"scanned": [gone, str(self.tmp / "p/x.go")]}}, f)
        try:
            r = subprocess.run([sys.executable, str(FEED), f.name, "--root", str(self.tmp)],
                               capture_output=True, text=True, timeout=60)
        finally:
            pathlib.Path(f.name).unlink()
        self.assertEqual(r.returncode, 0, r.stderr)
        stats = json.loads(r.stderr)
        self.assertEqual(stats.get("unreadable_java"), 1)
        self.assertNotIn("unicode_escape_files", stats)

    def test_T31_invisible_characters_in_names_are_escaped_and_counted(self):
        path = self.src("p/X.java", "class X {}\n")
        name = "run\u202eeval"
        recs, stats = feed([
            java_result(path, 5, "java.lang.System.getenv", "source", "env", [ctx("function", name, 4)]),
            java_result(path, 6, "java.lang.Runtime.exec", "sink", "process-exec", [ctx("function", name, 4)],
                        lines="exec(\u2066c)"),
            java_result(path, 9, "java.lang.Runtime.exec", "sink", "process-exec",
                        [ctx("class", "Y\x1b\u200b", 8)]),
        ], root=str(self.tmp))
        self.assertEqual([r["where"]["function"] for r in recs],
                         ["run\\u202eeval", "run\\u202eeval", "Y\\u001b\\u200b.<type>"])
        self.assertEqual((stats["invisible_names"], stats["bidi_lines"]), (3, 1))
        c = self.compose(recs)
        self.assertEqual(c.returncode, 0, c.stderr)
        self.assertIn("p/X.java:4 run\\u202eeval", c.stdout)
        for ch in BIDI + CONTROLS:
            self.assertNotIn(ch, c.stdout)

    def test_T31_a_format_character_the_engine_cut_from_a_name_is_counted(self):
        # the engine names the first method `audit` and the second `run`: it stops
        # at the format character, so only the declaration line shows it
        self.src("p/Q.java", "package p;\nclass Q {\n    void audit\u202eLog() throws Exception {\n"
                             "        Runtime.getRuntime().exec(\"a\");\n    }\n    @Deprecated\n"
                             "    void run\u2066X() throws Exception {\n        Runtime.getRuntime().exec(\"b\");\n    }\n"
                             "    void plain() throws Exception {\n        Runtime.getRuntime().exec(\"c\");\n    }\n"
                             # an annotation naming the cut name before the declaration
                             "    @SuppressWarnings(\"audit\")\n    void audit\u202eMore() throws Exception {\n"
                             "        Runtime.getRuntime().exec(\"d\");\n    }\n"
                             # an annotation calling the cut name before the declaration
                             "    @Foo(audit())\n    void audit\u202eFoo() throws Exception {\n"
                             "        Runtime.getRuntime().exec(\"e\");\n    }\n}\n")
        recs, stats = engine_feed(self.tmp, ["p/Q.java"])
        self.assertEqual([r["where"]["function"] for r in recs], ["audit", "run", "plain", "audit", "audit"])
        self.assertEqual(stats.get("invisible_names"), 4)

    def test_T31_any_hidden_character_from_the_methods_first_line_to_the_hit_counts(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("feed_under_test", FEED)
        feed_mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(feed_mod)
        rle, zwsp = "\u202e", "\u200b"
        # (lines between `class Q {` and the declaration, the name's hidden character,
        # expected): the engine names the method `audit` and starts it at line 2
        table = {
            'annotation string "audit("': (['  @SuppressWarnings("audit(")'], rle, True),
            'annotation element "audit()"': (['  @Deprecated(since = "audit()")'], rle, True),
            "comment naming audit()": (["  // see audit() below"], rle, True),
            "annotation calling audit()": (["  @Foo(audit())"], rle, True),
            'annotation string "audit(x)"': (['  @Named("audit(x)")'], rle, True),
            "annotation calling auditSetup()": (["  @Before(auditSetup())"], rle, True),
            "annotation split over two lines": (["  @Foo(", "   audit())"], rle, True),
            "U+200B in place of U+202E": (["  @Foo(audit())"], zwsp, True),
            "no hidden character": (["  @Foo(audit())"], "", False),
        }
        for what, (before, ch, want) in table.items():
            with self.subTest(what):
                lines = ["class Q {", *before, f"  void audit{ch}Log() {{", "    x();", "  }", "}"]
                path = self.src(f"p/{abs(hash(what))}.java", "\n".join(lines) + "\n")
                hit = len(before) + 3                      # the x(); line
                self.assertIs(feed_mod.declaration_hides(path, "audit", 2, hit), want)
        # the adversarial tester's minimal check, verbatim
        path = self.src("p/Q2.java", "class Q {\n  @Foo(audit())\n  void audit\u202eLog() {\n    x();\n  }\n}\n")
        self.assertIs(feed_mod.declaration_hides(path, "audit", 2, 4), True)
        # whole files, (text, function_line, hit, expected): only LF ends a line, as
        # the engine numbers lines (a lone CR does not), and the hit line itself is checked
        raw = {
            "U+0085 in the name": ("class Q {\n  void audit\x85Log() {\n    x();\n  }\n}\n", 2, 3, True),
            "U+001E in the name": ("class Q {\n  void audit\x1eLog() {\n    x();\n  }\n}\n", 2, 3, True),
            "U+2028 in a comment, then a one-line method":
                ("class Q {\n  // x\u2028y\n  void audit\u202eLog() { x(); }\n}\n", 3, 3, True),
            "a one-line method (function_line is the hit)": ("class Q {\n  void audit\u202eLog() { x(); }\n}\n", 2, 2, True),
            "a clean CRLF file": ("class Q {\r\n  @Foo(audit())\r\n  void auditLog() {\r\n    x();\r\n  }\r\n}\r\n", 2, 4, False),
        }
        for what, (text, fline, hit, want) in raw.items():
            with self.subTest(what):
                path = self.tmp / f"p/raw{abs(hash(what))}.java"
                path.write_bytes(text.encode("utf-8"))
                self.assertIs(feed_mod.declaration_hides(str(path), "audit", fline, hit), want)

    def test_T31_feed_numbers_lines_as_the_engine_does(self):
        # the engine counts lines by LF only: a lone CR is no line end to it, so
        # feed must not split there either; a CR is no hidden character
        exec_ = 'Runtime.getRuntime().exec("a");'
        rows = {
            "LF file, a lone CR in a comment above a one-line method":
                ("class Q {\n  /* a\rb */\n  void audit\u202eLog() throws Exception { " + exec_ + " }\n}\n", 1),
            "CR-only file": ("class Q {\r  void audit\u202eLog() throws Exception {\r    " + exec_ + "\r  }\r}\r", 1),
            "clean CRLF file": ("class Q {\r\n  void auditLog() throws Exception {\r\n    " + exec_ + "\r\n  }\r\n}\r\n", None),
            "clean CR-only file": ("class Q {\r  void auditLog() throws Exception {\r    " + exec_ + "\r  }\r}\r", None),
        }
        for n, (what, (text, want)) in enumerate(rows.items()):
            with self.subTest(what):
                (self.tmp / f"p{n}").mkdir()
                (self.tmp / f"p{n}/Q.java").write_bytes(text.encode("utf-8"))
                recs, stats = engine_feed(self.tmp, [f"p{n}/Q.java"])
                self.assertEqual([r["where"]["function"] for r in recs], ["audit" if want else "auditLog"])
                self.assertEqual(stats.get("invisible_names"), want)

    def test_T31_go_and_python_names_are_not_escaped(self):
        name = "run\u202eeval"
        recs, stats = feed([result("corpus/p/a.py", 2, ctx("function", name, 1)),
                            go_result("corpus/p/a.go", 2, enclosing=ctx("function", name, 1))])
        self.assertEqual([r["where"]["function"] for r in recs], [name, name])
        self.assertNotIn("invisible_names", stats)


AFIX = ROOT / "tests/javascript/anchors"
# jsmap.js anchors on tests/javascript/anchors (test_jsmap T16 pins it)
ANCHORS = ("src/a.js\t3\t1\t3\t43\tfunction\tnamed\n"
           "src/a.js\t4\t15\t4\t46\tarrow\tarrow\n"
           "src/a.js\t5\t22\t5\t64\tarrow\t<anonymous>:5\n"
           "src/a.js\t6\t11\t6\t41\tmethod\tK.m\n"
           "src/a.js\t7\t18\t7\t54\tfunction-expression\tmodule.exports\n"
           "src/b.js\t2\t1\t4\t2\tfunction\touter\n"
           "src/b.js\t3\t24\t3\t63\tarrow\t<anonymous>:3\n"
           "src/b.js\t5\t15\t5\t42\tarrow\tK.f\n"
           "src/b.js\t6\t16\t6\t47\tfunction-expression\tk\n")


def js_engine_scan(rels):
    """the pinned engine, flags as tools/scan.sh, with tests/javascript/anchors/execsync.yaml
    over `rels` under tests/javascript/anchors -> the scan JSON"""
    og = subprocess.run(["bash", "-c", f"source '{ROOT}/tools/_common.sh'; resolve_engine"],
                        capture_output=True, text=True, check=True).stdout
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        out = f.name
    try:
        subprocess.run([og, "scan", "--config", str(AFIX / "execsync.yaml"), "--taint-interfile",
                        "--taint-interfile-depth=-1", "--taint-intrafile", "--dataflow-traces",
                        "--output-enclosing-context", "--timeout", "0", "--json", "--quiet", "--output", out,
                        *[str(AFIX / r) for r in rels]], check=True, capture_output=True, timeout=300)
        return json.loads(pathlib.Path(out).read_text())
    finally:
        pathlib.Path(out).unlink()


def where(rec, *keys):
    return tuple(rec["where"].get(k) for k in keys)


class JavaScript(unittest.TestCase):
    """js-map slice 4: T36, T37, T38, T39, T61a (C35, C47, C56, C71)"""

    def test_JS_T36_javascript_test_files_are_flagged(self):
        fn = {"name": "f", "kind": "function", "start": {"line": 1}}
        js = {"src/__tests__/a.js": True, "lib/a.spec.ts": True, "lib/a.test.mjs": True,
              "test/a.js": True, "pkg/tests/a.tsx": True, "lib/a.js": False, "lib/testing/a.ts": False,
              "lib/contest.js": False, "lib/test_a.js": False, "lib/a_test.js": False}
        recs, _ = feed([result(f"corpus/p/{p}", 2, fn) for p in js], anchors="")
        self.assertEqual({r["where"]["file"]: r["where"]["test"] for r in recs}, js)
        # the Go, Python and Java rules do not move
        others = {"pkg/a.spec.go": False, "pkg/a.test.py": False, "test/A.java": False,
                  "pkg/__tests__/a.py": False, "pkg/test/a.go": False}
        recs, _ = feed([result(f"corpus/p/{p}", 2, fn) for p in others])
        self.assertEqual({r["where"]["file"]: r["where"]["test"] for r in recs}, others)

    def test_JS_T37_the_anchor_lister_decides_every_javascript_anchor(self):
        scan = js_engine_scan(["src/a.js", "src/b.js"])
        recs, stats = feed(scan["results"], root=str(AFIX), anchors=ANCHORS)
        self.assertEqual([where(r, "file", "line", "function", "function_line", "function_column", "scope")
                          for r in recs], [
            ("src/a.js", 2, "<module>", 1, 1, "module"),
            ("src/a.js", 3, "named", 3, 1, "function"),
            ("src/a.js", 4, "arrow", 4, 15, "arrow"),
            ("src/a.js", 5, "<anonymous>:5", 5, 22, "arrow"),
            ("src/a.js", 6, "K.m", 6, 11, "method"),
            ("src/a.js", 7, "module.exports", 7, 18, "function-expression"),
            ("src/b.js", 3, "<anonymous>:3", 3, 24, "arrow"),     # the engine says `outer`
        ])
        self.assertEqual(stats["js_anchor_mismatch"], 1)
        self.assertNotIn("js_anchor_failure", stats)

    def test_JS_T37_a_file_the_lister_failed_on_or_never_listed_is_anchored_to_the_module(self):
        anchors = "src/x.js\t1\t1\t9\t2\tfunction\tf\n#count\tanchor-failure\tsrc/deep.js\t1\n"
        fn = {"name": "f", "kind": "function", "start": {"line": 1, "col": 1}}
        recs, stats = feed([result("corpus/p/src/deep.js", 4, fn), result("corpus/p/src/new.ts", 2)],
                           anchors=anchors)
        self.assertEqual([where(r, "function", "function_line", "function_column", "scope") for r in recs],
                         [("<module>", 1, 1, "module")] * 2)
        self.assertEqual((stats["js_anchor_failure"], stats["js_anchor_mismatch"]), (1, 1))

    def test_JS_T37_go_python_and_java_records_are_byte_identical(self):
        fn = {"name": "f", "kind": "function", "start": {"line": 1, "col": 1}}
        others = [result("corpus/p/a.py", 3, fn), result("corpus/p/b.py", 3),
                  go_result("corpus/p/c.go", 3, enclosing=fn),
                  java_result("corpus/p/D.java", 3, "a.B", "sink", "x", [fn])]
        js = result("corpus/p/e.js", 3, fn)
        before = subprocess.run([sys.executable, str(FEED), self.scan(others), "--root", "corpus/p"],
                                capture_output=True, text=True, timeout=60)
        after = subprocess.run([sys.executable, str(FEED), self.scan(others + [js]), "--root", "corpus/p",
                                "--anchors", self.tsv("e.js\t1\t1\t9\t2\tfunction\tf\n")],
                               capture_output=True, text=True, timeout=60)
        self.assertEqual((before.returncode, after.returncode), (0, 0), after.stderr)
        lines = after.stdout.splitlines()
        self.assertEqual(lines[:-1], before.stdout.splitlines())
        self.assertNotIn("function_column", before.stdout)
        self.assertEqual(json.loads(lines[-1])["where"]["function_column"], 1)
        self.assertEqual(json.loads(before.stderr), {"total": 4, "unlabelled": 4, "emitted": 4})

    def test_JS_T38_only_a_go_declaration_is_named_by_its_dollar_f(self):
        # a Python or Java point with no context that binds $F on a line starting
        # `func` is not a Go declaration: before slice 4 it was ('partial', 'function')
        py = result("corpus/p/a.py", 3)
        py["extra"]["lines"] = "functools.partial(os.system, x)()"
        py["extra"]["metavars"] = {"$F": {"abstract_content": "partial"}}
        java = java_result("corpus/p/D.java", 3, "a.B", "sink", "x", [])
        java["extra"]["lines"] = "funcs.run(x);"
        java["extra"]["metavars"] = {"$F": {"abstract_content": "run"}}
        go = go_result("corpus/p/c.go", 3)
        go["extra"]["lines"] = "func handler(w http.ResponseWriter, r *http.Request) {"
        go["extra"]["metavars"] = {"$F": {"abstract_content": "handler"}}
        recs, _ = feed([py, java, go])
        self.assertEqual([where(r, "function", "function_line", "scope") for r in recs],
                         [("<module>", 1, "module"), ("<type>", 1, "type"), ("handler", 3, "function")])

    def test_JS_T37_a_malformed_anchors_line_exits_2(self):
        for bad in ["src/a.js\t3\t1\t3\t43\tfunction\n",              # six fields
                    "src/a.js\t3\t1\t3\t43\tfunction\tf\tg\n",       # eight
                    "src/a.js\tx\t1\t3\t43\tfunction\tf\n",           # a non-integer position
                    "src/a.js\t3\t1\t3\t-4\tfunction\tf\n",
                    "src/a.js\t3\t0\t3\t43\tfunction\tf\n",           # 1-based
                    "src/a.js\t3\t1\t3\t4.5\tfunction\tf\n",
                    "src/a.js\t3\t1\t3\t43\tfunction\t\n",            # no name
                    "#count\tanchor-failure\tsrc/a.js\n",
                    "#count\tother\tsrc/a.js\t1\n"]:
            with self.subTest(bad=bad):
                r = subprocess.run([sys.executable, str(FEED), self.scan([result("corpus/p/src/a.js", 3)]),
                                    "--root", "corpus/p", "--anchors", self.tsv(bad)],
                                   capture_output=True, text=True, timeout=60)
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertEqual(r.stdout, "")
                self.assertIn("--anchors line 1", r.stderr)

    def test_JS_T37_javascript_points_without_anchors_exit_2(self):
        r = subprocess.run([sys.executable, str(FEED), self.scan([result("corpus/p/src/a.js", 3)]),
                            "--root", "corpus/p"], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertEqual(r.stdout, "")
        self.assertIn("--anchors", r.stderr)

    def test_JS_T38_a_javascript_declaration_binding_dollar_f_is_anchored_by_the_lister(self):
        rec = result("corpus/p/src/a.js", 3)
        rec["extra"]["lines"] = "function named() { cp.execSync('named'); }"
        rec["extra"]["metavars"] = {"$F": {"abstract_content": "notTheAnchor"}}
        rec["start"]["col"] = 20
        (r,), _ = feed([rec], anchors=ANCHORS)
        self.assertEqual(where(r, "function", "function_line", "function_column", "scope"),
                         ("named", 3, 1, "function"))

    def test_JS_T39_javascript_names_are_escaped_and_go_names_are_not(self):
        name = "run\u202eeval"
        fn = {"name": name, "kind": "function", "start": {"line": 1, "col": 1}}
        recs, stats = feed([result("corpus/p/a.js", 2, fn), go_result("corpus/p/a.go", 2, enclosing=fn)],
                           anchors=f"a.js\t1\t1\t9\t2\tfunction\t{name}\x1b\U000e0001\n")
        self.assertEqual([r["where"]["function"] for r in recs],
                         ["run\\u202eeval\\u001b\\udb40\\udc01", name])
        self.assertNotIn("invisible_names", stats)

    def test_JS_T61a_feed_escapes_by_extension_and_caps_names(self):
        # an engine name with a newline and U+202E and no span: <module> at 1:1, with
        # a column; a 300-character lister name: cut at 200 with the marker; a
        # lister-cut name (200 escapes and the marker) is kept as it is
        fn = {"name": "a\n\u202eb", "kind": "function", "start": {"line": 1, "col": 1}}
        long, cut = "y" * 300, "\\u202e" * 200 + "\\u2026"
        # 199 characters and an astral Cf (escaped or raw): 201 units, cut to 199, never
        # between the two halves of the pair; jsmap.js prints the same (T17)
        pair, raw = "a" * 199 + "\\udb40\\udc01", "a" * 199 + "\U000e0001"
        recs, _ = feed([result("corpus/p/a.ts", 2, fn), result("corpus/p/b.js", 2), result("corpus/p/c.js", 2),
                        result("corpus/p/d.js", 2), result("corpus/p/e.js", 2)],
                       anchors=f"b.js\t1\t1\t9\t2\tarrow\t{long}\nc.js\t1\t1\t9\t2\tarrow\t{cut}\n"
                               f"d.js\t1\t1\t9\t2\tarrow\t{pair}\ne.js\t1\t1\t9\t2\tarrow\t{raw}\n")
        self.assertEqual([where(r, "function", "function_line", "function_column") for r in recs],
                         [("<module>", 1, 1), ("y" * 200 + "\\u2026", 1, 1), (cut, 1, 1),
                          ("a" * 199 + "\\u2026", 1, 1), ("a" * 199 + "\\u2026", 1, 1)])
        for r in recs:
            self.assertFalse([ch for ch in r["where"]["function"]
                              if unicodedata.category(ch) in ("Cc", "Cf", "Cs", "Zl", "Zp")])

    def test_JS_T97b_an_overlay_record_outside_its_overlay_file_is_dropped_and_counted(self):
        # the `paths:` include matches by suffix (C111 (8)(d)): the engine reports
        # the rule's point in deep/a.ts too; only a.ts is the fact's file
        def overlay(path, line, **meta):
            r = result(path, line)
            r["extra"]["metadata"].update(api="child_process.exec", **meta)
            return r
        recs, stats = feed([overlay("corpus/p/a.ts", 2, overlay=True, overlay_file="a.ts"),
                            overlay("corpus/p/deep/a.ts", 2, overlay=True, overlay_file="a.ts"),
                            overlay("corpus/p/deep/a.ts", 3)],              # a map rule: never dropped
                           anchors="")
        self.assertEqual([(r["where"]["file"], r["labels"]["origin"]) for r in recs],
                         [("a.ts", "overlay"), ("deep/a.ts", "map")])
        self.assertEqual(stats["overlay_out_of_scope"], 1)
        self.assertEqual(stats["emitted"], 2)
        # no overlay record out of scope: no counter, as Go's runs print today
        _, stats = feed([overlay("corpus/p/a.ts", 2, overlay=True, overlay_file="a.ts")], anchors="")
        self.assertNotIn("overlay_out_of_scope", stats)

    def scan(self, results):
        d = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(subprocess.run, ["rm", "-rf", str(d)])
        (d / "scan.json").write_text(json.dumps({"results": results, "errors": [], "paths": {"scanned": []}}))
        return str(d / "scan.json")

    def tsv(self, text):
        d = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(subprocess.run, ["rm", "-rf", str(d)])
        (d / "anchors.tsv").write_bytes(text.encode("utf-8"))
        return str(d / "anchors.tsv")



def php_result(path, line, enclosing=(), api="standard.exec", role="sink", facet="process-exec"):
    r = result(path, line)
    r["check_id"] = f"rules.php.poi-php-{role}-{facet}--x"
    r["extra"]["lines"] = "exec($c);"
    r["extra"]["metadata"] = {"role": role, "facet": facet, "api": api}
    if enclosing:
        r["extra"]["enclosing_context"] = list(enclosing)
    return r


class Php(unittest.TestCase):
    """php-map slice 4: P62-P65, feed's PHP branch, gated on PHP_EXT (C27, C37, C38, C59;
    impact-2 H1, H2, H5)"""

    def test_PHP_P62_php_test_files_are_flagged_by_a_tests_segment_or_a_Test_name(self):
        fn = ctx("function", "f", 1)
        paths = {"tests/x.php": True, "test/a/x.php": True, "src/FooTest.php": True, "lib/tests/v.phtml": True,
                 "src/contest.php": False, "src/Testing.php": False, "src/testing/x.php": False,
                 "src/foo_test.php": False, "src/x.php": False, "testdata/x.php": False}
        recs, _ = feed([php_result(f"corpus/p/{p}", 2, [fn]) for p in paths])
        self.assertEqual({r["where"]["file"]: r["where"]["test"] for r in recs}, paths)
        # the Go, Python, Java and JS rules do not move: a PHP-looking name elsewhere
        others = {"tests/x.go": False, "pkg/FooTest.java": False, "src/test/FooTest.java": True,
                  "tests/x.py": True, "pkg/x_test.go": True}
        recs, _ = feed([result(f"corpus/p/{p}", 2, fn) for p in others])
        self.assertEqual({r["where"]["file"]: r["where"]["test"] for r in recs}, others)

    def scan(self, results, errors=()):
        d = pathlib.Path(tempfile.mkdtemp())
        self.addCleanup(subprocess.run, ["rm", "-rf", str(d)])
        (d / "scan.json").write_text(json.dumps({"results": results, "errors": list(errors), "paths": {"scanned": []}}))
        return str(d / "scan.json")

    def run_feed(self, results, errors=()):
        return subprocess.run([sys.executable, str(FEED), self.scan(results, errors), "--root", "corpus/p"],
                              capture_output=True, text=True, timeout=60)

    def test_PHP_P63_php_anchors_file_type_and_enclosing_function_and_pip_stays(self):
        # C27, C59: no context (top-level script, a template, a top-level closure) is <file> at
        # line 1; a class-level context (a constant or property initialiser) is K.<type> at the
        # class's line; a closure or arrow function is its enclosing function, as the engine says
        k = ctx("class", "K", 3)
        recs, _ = feed([php_result("corpus/p/index.php", 5),
                        php_result("corpus/p/view.phtml", 2, []),
                        php_result("corpus/p/K.php", 4, [k]),
                        php_result("corpus/p/K.php", 8, [ctx("function", "s", 7), k]),     # a closure in s
                        php_result("corpus/p/f.php", 3, [ctx("function", "fn1", 2)])])
        self.assertEqual([where(r, "file", "function", "function_line", "scope", "test") for r in recs], [
            ("index.php", "<file>", 1, "file", False), ("view.phtml", "<file>", 1, "file", False),
            ("K.php", "K.<type>", 3, "type", False), ("K.php", "s", 7, "function", False),
            ("f.php", "fn1", 2, "function", False)])
        for r in recs:
            self.assertNotIn("function_column", r["where"])
        # H1: pip's `LinkHash` record (a Python point whose innermost context is a class) and a
        # Go point with none are byte-identical with PHP records beside them
        link = result("corpus/p/src/pip/_internal/models/link.py", 102, ctx("class", "LinkHash", 88))
        go = go_result("corpus/p/main.go", 4, lines='"net/http"')
        before, after = self.run_feed([link, go]), self.run_feed([link, go, php_result("corpus/p/K.php", 4, [k])])
        self.assertEqual((before.returncode, after.returncode), (0, 0), after.stderr)
        self.assertEqual(after.stdout.splitlines()[:2], before.stdout.splitlines())
        self.assertEqual(where(json.loads(before.stdout.splitlines()[0]), "function", "function_line", "scope"),
                         ("LinkHash", 88, "class"))
        self.assertEqual(where(json.loads(before.stdout.splitlines()[1]), "function", "scope"), (None, "package"))


    def test_PHP_P64_engine_errors_on_php_files_are_counted_and_absent_at_zero(self):
        # C37, C59, H2: the engine's `errors` whose path ends in PHP_EXT, in the shape the engine
        # writes them (growthbook's scan.json: a PartialParsing `type` is a list)
        span = [{"path": "corpus/p/P.php", "start": {"line": 3, "col": 1, "offset": 0},
                 "end": {"line": 3, "col": 9, "offset": 8}}]
        partial = {"type": ["PartialParsing", span], "path": "corpus/p/P.php", "level": "warn", "code": 3}
        syntax_php = {"type": "Syntax error", "path": "corpus/p/v.phtml", "level": "warn", "code": 3}
        syntax_ts = {"type": "Syntax error", "path": "corpus/p/M.ts", "level": "warn", "code": 3}
        recs = [php_result("corpus/p/K.php", 4, [ctx("function", "f", 2)])]
        r = self.run_feed(recs, [partial, syntax_ts])
        self.assertEqual(r.returncode, 0, r.stderr)
        stats = json.loads(r.stderr)
        self.assertEqual((stats.get("engine_errors"), stats.get("partial_parse")), (1, 1), stats)
        stats = json.loads(self.run_feed(recs, [partial, syntax_php, syntax_ts]).stderr)
        self.assertEqual((stats.get("engine_errors"), stats.get("partial_parse")), (2, 1), stats)
        stats = json.loads(self.run_feed(recs, [syntax_ts]).stderr)
        self.assertEqual(stats, {"total": 1, "unlabelled": 1, "emitted": 1})       # no key at zero
        stats = json.loads(self.run_feed(recs, [syntax_php]).stderr)
        self.assertEqual((stats.get("engine_errors"), "partial_parse" in stats), (1, False), stats)


    def test_PHP_P65_php_names_are_escaped_and_an_engine_name_never_forges_an_anchor(self):
        # C38, C59: js_name's escaping and cap on PHP names; a name starting with `<` from the
        # engine has that `<` written as <, so only feed's own <file> and K.<type> start so
        name = "a‮b"
        recs, _ = feed([php_result("corpus/p/a.php", 2, [ctx("function", name, 1)]),
                        php_result("corpus/p/b.php", 2, [ctx("function", "<script>", 1)]),
                        php_result("corpus/p/c.php", 2, [ctx("function", "<file>", 1)]),
                        php_result("corpus/p/d.php", 2, [ctx("class", "<K ", 1)]),
                        php_result("corpus/p/e.php", 2, [ctx("function", "y" * 300, 1)]),
                        php_result("corpus/p/f.php", 2)])
        self.assertEqual([r["where"]["function"] for r in recs],
                         ["a\\u202eb", "\\u003cscript>", "\\u003cfile>", "\\u003cK\\u2028.<type>",
                          "y" * 200 + "\\u2026", "<file>"])
        for r in recs:
            self.assertTrue(r["where"]["function"].isascii(), r)
        # Go and Python names are byte-unchanged
        fn = ctx("function", name, 1)
        recs, _ = feed([go_result("corpus/p/a.go", 2, enclosing=fn), result("corpus/p/a.py", 2, ctx("function", "<x>", 1))])
        self.assertEqual([r["where"]["function"] for r in recs], [name, "<x>"])


def poi(file, line, fn, fline, role, facet, api, col=None, origin="map"):
    """one feed record; `col` given makes it a JS record (function_column)"""
    w = {"file": file, "line": line, "end_line": line, "function": fn, "function_line": fline}
    if col is not None:
        w["function_column"] = col
    w.update(scope="function", test=False)
    return {"where": w, "labels": {"role": role, "facet": facet, "api": api, "origin": origin}}


def compose(recs, *args):
    with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False, encoding="utf-8") as f:
        f.write("".join(json.dumps(r) + "\n" for r in recs))
    try:
        r = subprocess.run([sys.executable, str(COMPOSE), f.name, "source-sink", *args],
                           capture_output=True, text=True, timeout=60)
    finally:
        pathlib.Path(f.name).unlink()
    return r


GO_PAIR = [poi("main.go", 9, "handle", 3, "source", "http-request", "net/http.Request.URL"),
           poi("main.go", 10, "handle", 3, "sink", "process-exec", "os/exec.Command")]


class Compose(unittest.TestCase):
    """js-map slice 13: compose's key and output for JS records (C44, C56, T44,
    T61b) and the map-alone list (T97c, C111 (7)(e))"""

    def test_JS_T44_go_and_javascript_records_compose_together(self):
        js = [poi("lib/a.js", 5, "<anonymous>:5", 5, "source", "http-request", "http.IncomingMessage.headers", col=3),
              poi("lib/a.js", 5, "<anonymous>:5", 5, "sink", "process-exec", "child_process.exec", col=3),
              # another arrow on the same line: another function
              poi("lib/a.js", 5, "<anonymous>:5", 5, "source", "http-request", "http.IncomingMessage.headers", col=20),
              poi("lib/a.js", 6, "<anonymous>:5", 5, "sink", "process-exec", "child_process.exec", col=20)]
        go, both = compose(GO_PAIR), compose(GO_PAIR + js)
        self.assertEqual((go.returncode, both.returncode), (0, 0), both.stderr)
        heads = [l for l in both.stdout.splitlines() if not l.startswith(" ")]
        self.assertEqual(heads, ["lib/a.js:5:3 <anonymous>:5", "lib/a.js:5:20 <anonymous>:5", "main.go:3 handle"])
        self.assertTrue(both.stdout.endswith(go.stdout), both.stdout)       # Go's lines byte for byte
        j = [json.loads(l) for l in compose(GO_PAIR + js, "--json").stdout.splitlines()]
        self.assertEqual([x.get("function_column") for x in j], [3, 20, None])
        self.assertNotIn("function_column", j[2])

    def test_JS_T61b_compose_escapes_javascript_names_and_paths_by_extension(self):
        # C56: a JS record (by its extension) whose name holds a newline and U+202E,
        # with no span (<module> at 1:1, the column kept); a 300-character name is
        # cut at 200 with the marker; a Go record's name is never escaped
        def pair(file, fn, col):
            return [poi(file, 2, fn, 1, "source", "http-request", "http.IncomingMessage.headers", col=col),
                    poi(file, 3, fn, 1, "sink", "process-exec", "child_process.exec", col=col)]
        go = [dict(r, where=dict(r["where"], function="run\u202eeval")) for r in GO_PAIR]
        r = compose(pair("a.ts", "a\n\u202eb", 1) + pair("b\u2028\u202e.js", "y" * 300, 1) + go)
        self.assertEqual(r.returncode, 0, r.stderr)
        heads = [l for l in r.stdout.split("\n") if l and not l.startswith(" ")]
        self.assertEqual(heads, ["a.ts:1:1 a\\u000a\\u202eb", "b\\u2028\\u202e.js:1:1 " + "y" * 200 + "\\u2026",
                                 "main.go:3 run\u202eeval"])
        j = [json.loads(l) for l in compose(pair("a.ts", "a\n\u202eb", 1), "--json").stdout.splitlines()]
        self.assertEqual((j[0]["file"], j[0]["function"]), ("a.ts", "a\\u000a\\u202eb"))

    def test_JS_T97c_source_sink_map_only_drops_overlay_records_first(self):
        recs = [poi("a.ts", 2, "f", 1, "source", "http-request", "http.IncomingMessage.headers", col=1),
                poi("a.ts", 3, "f", 1, "sink", "process-exec", "child_process.exec", col=1, origin="overlay"),
                poi("a.ts", 12, "g", 11, "source", "http-request", "http.IncomingMessage.headers", col=1),
                poi("a.ts", 13, "g", 11, "sink", "process-exec", "child_process.exec", col=1)]
        alone, both = compose(recs, "--map-only"), compose(recs)
        self.assertEqual((alone.returncode, both.returncode), (0, 0), alone.stderr)
        self.assertEqual([l for l in alone.stdout.splitlines() if not l.startswith(" ")], ["a.ts:11:1 g"])
        self.assertTrue(alone.stderr.startswith("1 functions (source-sink; "), alone.stderr)
        self.assertTrue(both.stderr.startswith("2 functions (source-sink; "), both.stderr)
        j = [json.loads(l) for l in compose(recs, "--json").stdout.splitlines()]
        self.assertEqual([[p["origin"] for p in x["points"]] for x in j], [["map", "overlay"], ["map", "map"]])
        # a Go record without labels.origin (written before feed had it) is a map record
        old = [dict(r, labels={k: v for k, v in r["labels"].items() if k != "origin"}) for r in GO_PAIR]
        self.assertEqual(compose(old, "--map-only").stdout, compose(GO_PAIR).stdout)

    def test_EX_E49_source_sink_by_origin(self):
        # express-map C51, C66: one function per bucket; records carry `rule` (feed's field),
        # built here rather than in the shared poi() helper
        def rec(file, line, role, facet, api, rule=None, origin="map"):
            r = poi(file, line, file[4], 1, role, facet, api, col=1, origin=origin)
            return dict(r, rule=rule) if rule else r
        node_src = "poi-javascript-source-http-request--http-IncomingMessage-headers"
        node_sink = "poi-javascript-sink-process-exec--child__process-exec"
        ex_src = "poi-javascript-ext-express-source-http-request--express-Request-body"
        ex_sink = "poi-javascript-ext-express-sink-html-render--express-Response-send"
        recs = [rec("lib/a.ts", 2, "source", "http-request", "http.IncomingMessage.headers", node_src),   # Node only
                rec("lib/a.ts", 3, "sink", "process-exec", "child_process.exec", node_sink),
                rec("lib/b.ts", 2, "source", "http-request", "express.Request.body", ex_src),             # Express only
                rec("lib/b.ts", 3, "sink", "html-render", "express.Response.send", ex_sink),
                rec("lib/c.ts", 2, "source", "http-request", "express.Request.body", ex_src),             # mixed
                rec("lib/c.ts", 3, "sink", "process-exec", "child_process.exec", node_sink),
                rec("lib/d.ts", 2, "source", "http-request", "express.Request.body",                     # Express overlay
                    "overlay-" + ex_src + "--lib_sd-ts", origin="overlay"),
                rec("lib/d.ts", 3, "sink", "html-render", "express.Response.send",
                    "overlay-" + ex_sink + "--lib_sd-ts", origin="overlay"),
                rec("lib/e.ts", 2, "source", "http-request", "http.IncomingMessage.headers"),             # no rule
                rec("lib/e.ts", 3, "sink", "process-exec", "child_process.exec")]
        r = compose(recs, "--by-origin")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "by-origin javascript 1\nby-origin javascript-ext-express 2\n"
                                   "by-origin mixed 1\nby-origin other 1\nby-origin total 5\n")
        r = compose(recs, "--by-origin", "--map-only")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "by-origin javascript 1\nby-origin javascript-ext-express 1\n"
                                   "by-origin mixed 1\nby-origin other 1\nby-origin total 4\n")
        # never a line the Makefile parses as the stderr function count
        self.assertNotRegex(r.stdout, r"(?m)^\d+ functions \(source-sink; ")
        # not with --json
        self.assertEqual(compose(recs, "--by-origin", "--json").returncode, 2)
        # without the flag, stdout and stderr as the list printed before slice 4
        lines = {"a": ("http-request    http.IncomingMessage.headers", "process-exec    child_process.exec"),
                 "b": ("http-request    express.Request.body", "html-render     express.Response.send"),
                 "c": ("http-request    express.Request.body", "process-exec    child_process.exec"),
                 "d": ("http-request    express.Request.body", "html-render     express.Response.send"),
                 "e": ("http-request    http.IncomingMessage.headers", "process-exec    child_process.exec")}
        listing = lambda fns: "".join(f"lib/{f}.ts:1:1 {f}\n        2  source     {lines[f][0]}\n"   # noqa: E731
                                      f"        3  sink       {lines[f][1]}\n" for f in fns)
        r = compose(recs)
        self.assertEqual((r.returncode, r.stdout, r.stderr),
                         (0, listing("abcde"), "5 functions (source-sink; 5 functions with points)\n"))
        r = compose(recs, "--map-only")
        self.assertEqual((r.returncode, r.stdout, r.stderr),
                         (0, listing("abce"), "4 functions (source-sink; 4 functions with points)\n"))


    def test_PHP_P66_compose_names_php_origins_and_escapes_php_paths(self):
        # C29, C38: `poi-php-` records count under php in --by-origin; a .php or .phtml path is
        # escaped as a JS/TS one, a PHP name as feed wrote it (its <file> anchor kept); Go's
        # lines byte for byte (E49 and T61b above pin the JS ones)
        def rec(file, line, role, facet, api, rule, origin="map", fn="f"):
            return dict(poi(file, line, fn, 1, role, facet, api, origin=origin), rule=rule)
        src, sink = "poi-php-source-http-request--superglobals-_D__GET", "poi-php-sink-process-exec--standard-exec"
        recs = [rec("a.php", 2, "source", "http-request", "superglobals.$_GET", src),
                rec("a.php", 3, "sink", "process-exec", "standard.exec", sink),
                rec("b.php", 2, "source", "http-request", "superglobals.$_GET", "overlay-" + src + "--b-php", "overlay"),
                rec("b.php", 3, "sink", "process-exec", "standard.exec", "overlay-" + sink + "--b-php", "overlay")]
        r = compose(recs, "--by-origin")
        self.assertEqual((r.returncode, r.stdout), (0, "by-origin php 2\nby-origin mixed 0\nby-origin other 0\n"
                                                       "by-origin total 2\n"), r.stderr)
        bad = [dict(x, where=dict(x["where"], file="v‮ .phtml", function="<file>")) for x in recs[:2]]
        named = [dict(x, where=dict(x["where"], file="w\x1b.php", function="g\\u202e")) for x in recs[:2]]
        r = compose(bad + named + GO_PAIR)
        self.assertEqual(r.returncode, 0, r.stderr)
        heads = [l for l in r.stdout.split("\n") if l and not l.startswith(" ")]
        self.assertEqual(heads, ["main.go:3 handle", "v\\u202e\\u2028.phtml:1 <file>", "w\\u001b.php:1 g\\u202e"])
        self.assertTrue(r.stdout.isascii(), r.stdout)
        self.assertTrue(r.stdout.startswith(compose(GO_PAIR).stdout), r.stdout)     # Go's lines byte for byte
        j = [json.loads(l) for l in compose(bad, "--json").stdout.splitlines()]
        self.assertEqual((j[0]["file"], j[0]["function"]), ("v\\u202e\\u2028.phtml", "<file>"))
        self.assertNotIn("function_column", j[0])
        # a .inc path is not PHP_EXT: printed as it is, as any non-JS, non-PHP path
        inc = [dict(x, where=dict(x["where"], file="x‮.inc")) for x in recs[:2]]
        self.assertIn("x‮.inc:1 f", compose(inc).stdout)


MVC = "Microsoft.AspNetCore.Mvc"


def cs_rules(test, map_path):
    """(the pinned engine, the rules file) of the fixture map `map_path`, generated by the real
    generator into a scratch directory the test removes; a skip, or under CSHARP_REQUIRED=1 a
    failure, without the engine"""
    og = subprocess.run(["bash", "-c", f"source '{ROOT}/tools/_common.sh'; resolve_engine"],
                        capture_output=True, text=True).stdout.strip()
    if not og or not os.access(og, os.X_OK):
        if os.environ.get("CSHARP_REQUIRED"):
            test.fail("CSHARP_REQUIRED=1 and the test needs the pinned engine")
        test.skipTest("needs the pinned engine")
    import yaml
    sys.path.insert(0, str(ROOT / "build"))
    import generate
    d = pathlib.Path(tempfile.mkdtemp()).resolve()
    test.addCleanup(subprocess.run, ["rm", "-rf", str(d)])
    stem = generate.build(pathlib.Path(map_path), d / "repo")
    rules = d / "rules.yaml"
    rules.write_text(generate.dump_rules([r for f in sorted((d / "repo" / "rules" / stem).glob("*.yaml"))
                                          for r in yaml.safe_load(f.read_text())["rules"]]))
    return og, rules


def cs_engine_scan(test, map_path, targets, cwd):
    """the fixture map's rules (cs_rules) scanned by the pinned engine over `targets` with
    tools/scan.sh's flags (`--timeout 0` included) -> the scan JSON's path"""
    og, rules = cs_rules(test, map_path)
    out = rules.parent / "scan.json"
    subprocess.run([og, "scan", "--config", str(rules), "--taint-interfile", "--taint-interfile-depth=-1",
                    "--dataflow-traces", "--output-enclosing-context", "--timeout", "0", "--json", "--quiet",
                    "--output", str(out), *map(str, targets)], check=True, capture_output=True, timeout=900, cwd=cwd)
    return out


def cs_result(path, line, enclosing=(), binds=None, api="System.IO.File.ReadAllText", role="sink",
              facet="file-read", col=9, rule=None):
    """one engine result on a C# path, in the engine's shape (red-team-1 t2's out.json): `enclosing`
    innermost first, `binds` {metavariable: (text, line)}"""
    r = result(path, line)
    r["check_id"] = f"rules.csharp.{rule or f'poi-csharp-{role}-{facet}--x'}"
    r["start"]["col"] = col
    r["extra"]["lines"] = "x"
    r["extra"]["metadata"] = {"role": role, "facet": facet, "api": api}
    if enclosing:
        r["extra"]["enclosing_context"] = list(enclosing)
    if binds:
        r["extra"]["metavars"] = {k: {"abstract_content": t, "start": {"line": ln, "col": 1}}
                                  for k, (t, ln) in binds.items()}
    return r


def cctx(kind, name, line, col=1):
    return {"kind": kind, "name": name, "start": {"line": line, "col": col}}


class CSharp(unittest.TestCase):
    """csharp-map slice 5: feed's C# arm, gated on CS_EXT and the shadow manifest (C32, C42, C44,
    C45, C48, C70, C80, C88, C93)"""

    def test_CS_S40_csharp_test_projects_are_flagged_and_other_languages_keep_their_rules(self):
        paths = {"src/Foo.Tests/A.cs": True, "src/Foo.IntegrationTests/B.cs": True, "src/FooTests/C.cs": False,
                 "BTCPayServer.Tests/T.cs": True, "src/Jackett.Test/T.cs": True, "Views/Foo.Tests/x.cshtml": True,
                 "Pages/Bar.Test/y.razor": True, "testdata/x.cs": False, "src/x.Tests.cs": False, "a/Tests/b.cs": False}
        recs, _ = feed([cs_result(f"corpus/p/{p}", 2) for p in paths])
        self.assertEqual({r["where"]["file"]: r["where"]["test"] for r in recs}, paths)
        others = {"src/Foo.Tests/x.go": False, "src/Foo.Tests/x.py": False, "src/Foo.Tests/x.java": False,
                  "src/Foo.Tests/x.php": False, "testdata/x.go": True}
        recs, _ = feed([result(f"corpus/p/{p}", 2, ctx("function", "f", 1)) for p in others])
        self.assertEqual({r["where"]["file"]: r["where"]["test"] for r in recs}, others)

    def test_CS_S41_a_top_level_statement_and_a_top_level_lambda_anchor_to_top_level(self):
        # probe: the engine gives a top-level statement and a lambda in one no context at all
        recs, stats = feed([cs_result("corpus/p/Program.cs", 2), cs_result("corpus/p/Program.cs", 3, col=15)])
        self.assertEqual([where(r, "file", "function", "function_line", "scope") for r in recs],
                         [("Program.cs", "<top-level>", 1, "top-level")] * 2)
        self.assertNotIn("function_column", recs[0]["where"])
        self.assertEqual(stats, {"total": 2, "unlabelled": 2, "emitted": 2})

    def test_CS_S42_a_parameter_and_a_method_attribute_anchor_to_their_method_through_dollar_m(self):
        # red-team-1 t2 and t1: the engine's context is the class; $M names the method, its line
        # the name token's
        cls = [cctx("class", "Ctl", 5), cctx("class", "Outer", 1)]
        binds = {"$C": ("Ctl", 5), "$M": ("Get", 9), "$P": ("q", 10)}
        recs, _ = feed([cs_result("corpus/p/C.cs", 10, cls, binds, api="Microsoft.AspNetCore.Mvc.ControllerBase",
                                  role="source", facet="http-request"),
                        cs_result("corpus/p/C.cs", 7, cls, {"$C": ("Ctl", 5), "$M": ("Get", 9), "$A": ("Authorize", 7)},
                                  api="Microsoft.AspNetCore.Authorization.AuthorizeAttribute", role="guard",
                                  facet="authz")])
        self.assertEqual([where(r, "function", "function_line", "scope") for r in recs],
                         [("Outer.Ctl.Get", 9, "function")] * 2)

    def src(self, name, text):
        d = pathlib.Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(subprocess.run, ["rm", "-rf", str(d)])
        (d / name).write_text(text, encoding="utf-8")
        return d, str(d / name)

    def body(self, text, points, name="C.cs"):
        """(records, stats) for body points `points` [(line, [context])] in a file of `text`"""
        root, path = self.src(name, text)
        return feed([cs_result(path, ln, ctxs) for ln, ctxs in points], root=str(root))

    def test_CS_S43_a_body_point_anchors_at_its_methods_name_token_and_a_fallback_is_counted(self):
        # the contexts are the engine's (probe, slice 5): an attributed method starts at its
        # first attribute's name, an accessor at its keyword, an operator at its modifiers
        text = ("public class Ctl\n{\n    [HttpGet(\"a\")]\n    [Route(\"b\")]\n    [Authorize]\n"        # 1-5
                "    // the comment Get(\n    public IActionResult\n        Get(\n            int id)\n"      # 6-9
                "    { File.ReadAllText(\"x\"); return null; }\n"                                            # 10
                "    public string P\n    {\n        get { File.ReadAllText(\"p\"); return \"\"; }\n    }\n"  # 11-14
                "    public static Ctl operator +(Ctl a, Ctl b) { File.ReadAllText(\"o\"); return a; }\n"   # 15
                "    public Ctl() { File.ReadAllText(\"c\"); }\n"                                            # 16
                "    static Ctl()\n    { File.ReadAllText(\"s\"); }\n"                                         # 17-18
                "    public void Far()\n    {\n" + "        int a = 1;\n" * 70 + "    }\n}\n")              # 19-
        cls = cctx("class", "Ctl", 1)
        recs, stats = self.body(text, [(10, [cctx("function", "Get", 3, 6), cls]),
                                       (13, [cctx("function", "get_P", 13, 9), cls]),
                                       (15, [cctx("function", "+", 15, 5), cls]),
                                       (16, [cctx("function", "Ctl", 16, 5), cls]),
                                       (18, [cctx("function", "Ctl", 17, 5), cls])])
        self.assertEqual([where(r, "function", "function_line", "scope") for r in recs],
                         [("Ctl.Get", 8, "function"), ("Ctl.P", 11, "function"), ("Ctl.+", 15, "function"),
                          ("Ctl.Ctl", 16, "function"), ("Ctl.Ctl", 17, "function")])
        self.assertNotIn("csharp_name_line_fallback", stats)
        # a name the search does not reach within 64 lines: the engine's start line, counted
        recs, stats = self.body(text.replace("public void Far()", "public void\n" * 66 + "Far()"),
                                [(19 + 66 + 2, [cctx("function", "Far", 19, 5), cls])])
        self.assertEqual(where(recs[0], "function", "function_line"), ("Ctl.Far", 19))
        self.assertEqual(stats.get("csharp_name_line_fallback"), 1, stats)

    def test_CS_S77_text_before_a_methods_name_never_moves_its_body_points_key(self):
        # C80 (TCS10): each method's body point and its `$M` point (a method attribute, as the
        # engine binds it: probe, slice 5) give one key, whatever the text before the name holds
        methods = [  # (attribute lines, the name as declared, the engine's name)
            (['[Obsolete("Use Get(")]'], "Get", "Get"),
            (["[Authorize]", "/* Get(", "   Get( */"], "Get", "Get"),
            (['[Description("""', "    Get(", '    """)]'], "Get", "Get"),
            (["[Authorize]", "#if false", "    Get(", "#else", "    // live", "#endif"], "Get", "Get"),
            (["[Authorize]", "#if DEBUG", "#endif"], "@class", "@class"),
            (["[Authorize]", '[A($"x{Get("}")}")]', "[B('(')]"], "G\\u0065t", "G"),
            (['[A(@"Get(', '""x")]'], "Get", "Get"),
            (["[Authorize(", *["    Get(" for _ in range(68)], ")]"], "Get", "Get")]
        lines, points = ["public class Ctl", "{"], []
        for attrs, decl, engine_name in methods:
            first = len(lines) + 1
            lines += ["    " + a for a in attrs]
            lines.append(f"    public void {decl}()")
            m = len(lines)
            lines.append("    { File.ReadAllText(x); }")
            cls = [cctx("class", "Ctl", 1)]
            points.append((cs_result("", m + 1, [cctx("function", engine_name, first, 6), *cls]),
                           cs_result("", first, cls, {"$C": ("Ctl", 1), "$M": (engine_name, m)},
                                     api="Microsoft.AspNetCore.Authorization.AuthorizeAttribute", role="guard",
                                     facet="authz")))
        root, path = self.src("C.cs", "\n".join(lines + ["}"]) + "\n")
        for p in points:
            for r in p:
                r["path"] = path
        recs, stats = feed([r for p in points for r in p], root=str(root))
        keys = [where(r, "function", "function_line") for r in recs]
        pairs = list(zip(keys[0::2], keys[1::2]))
        for (attrs, decl, _), (body, m) in zip(methods[:-1], pairs[:-1]):
            with self.subTest(decl=decl, attrs=attrs[:2]):
                self.assertEqual(body, m)
        self.assertNotEqual(pairs[-1][0], pairs[-1][1])            # 70 attribute lines: past the reach
        self.assertEqual(stats.get("csharp_name_line_fallback"), 1, stats)
        # review round 1, item 1: a verbatim string whose body starts with `""` is no raw string
        # (Jackett's CleanseLogMessage.cs:30-45, `@"""C:\\Users…"`), so the code after it stays code
        for before in ('const string A = @"""";', 'const string B = $@"""a"" b";',
                       'static readonly Regex R = new Regex(@"""C:\\Users\\(?<s>[^\""]+?)(\\|$)");'):
            with self.subTest(before=before):
                text = ("public class Ctl\n{\n    " + before + "\n    [Authorize]\n    public void Get()\n"
                        "    { File.ReadAllText(x); }\n}\n")
                root, path = self.src("V.cs", text)
                cls = [cctx("class", "Ctl", 1)]
                recs, stats = feed([cs_result(path, 6, [cctx("function", "Get", 4, 6), *cls])], root=str(root))
                self.assertEqual(where(recs[0], "function", "function_line"), ("Ctl.Get", 5))
                self.assertNotIn("csharp_name_line_fallback", stats)

    def test_CS_S80_a_class_level_point_anchors_to_its_type_at_the_class_names_line(self):
        # C80, C93 (ii): a field initializer's context is its class (probe, slice 5: an attributed
        # class starts at its first attribute's name); `$C` with no `$M` is the type at `$C`'s line
        text = ("public class Outer\n{\n    [Serializable]\n    [Obsolete(\"class Ctl\")]\n"
                "    public sealed class Ctl : Base\n    {\n        static string F = File.ReadAllText(\"x\");\n"
                "    }\n}\npublic record R\u2028S(int X)\n{\n    string G = File.ReadAllText(\"y\");\n}\n")
        root, path = self.src("C.cs", text)
        recs, stats = feed([cs_result(path, 7, [cctx("class", "Ctl", 3, 6), cctx("class", "Outer", 1)]),
                            cs_result(path, 12, [cctx("class", "R\u2028S", 10)]),
                            cs_result(path, 5, (), {"$C": ("Ctl", 5)}, api="Microsoft.AspNetCore.Mvc.ApiControllerAttribute",
                                      role="guard", facet="authz")], root=str(root))
        self.assertEqual([where(r, "function", "function_line", "scope") for r in recs],
                         [("Outer.Ctl.<type>", 5, "class"), ("R\\u2028S.<type>", 10, "class"),
                          ("Ctl.<type>", 5, "class")])
        self.assertNotIn("csharp_name_line_fallback", stats)

    def shadow_tree(self, shadow, manifest):
        """a corpus root and a run directory beside it: run/shadows/0.cs holds `shadow`,
        run/shadows/manifest.tsv `manifest` -> (root, shadows dir, the manifest's sha256)"""
        d = pathlib.Path(tempfile.mkdtemp()).resolve()
        self.addCleanup(subprocess.run, ["rm", "-rf", str(d)])
        (d / "corpus" / "Views").mkdir(parents=True)
        (d / "corpus" / "Views" / "Index.cshtml").write_text("<p>@Model.X</p>\n")
        sh = d / "run" / "shadows"
        sh.mkdir(parents=True)
        (sh / "0.cs").write_text(shadow)
        (sh / "manifest.tsv").write_text(manifest)
        return d / "corpus", sh, hashlib.sha256(manifest.encode()).hexdigest()

    def run_cs(self, results, root, sh=None, sha=None, errors=()):
        f = pathlib.Path(tempfile.mkdtemp()) / "scan.json"
        self.addCleanup(subprocess.run, ["rm", "-rf", str(f.parent)])
        f.write_text(json.dumps({"results": results, "errors": list(errors), "paths": {"scanned": []}}))
        extra = ["--shadows", str(sh / "manifest.tsv"), "--shadows-sha256", sha] if sh else []
        return subprocess.run([sys.executable, str(FEED), str(f), "--root", str(root), *extra],
                              capture_output=True, text=True, timeout=60, cwd=str(root))

    def test_CS_S44_a_shadow_point_maps_to_its_view_inside_a_recorded_span_and_nowhere_else(self):
        # C42, C78, C81, C88: a scanned shadow's point maps to its view's path and line inside a
        # recorded span; outside one it is dropped and counted; a run-directory path the manifest
        # does not list, a path outside both roots and a manifest whose sha256 differs exit 2
        shadow = ("\n" * 3 + "public partial class Views_Index : RazorPage<dynamic> { public override async Task ExecuteAsync() {\n"
                  "            _ = Model.X;\n" + "\n" * 2 + "} }\n")
        manifest = ("view\t0.cs\tViews/Index.cshtml\t7\nspan\t0.cs\t4\t1\t4\t102\theader\n"
                    "span\t0.cs\t5\t17\t5\t24\tcode\n")
        root, sh, sha = self.shadow_tree(shadow, manifest)
        rel = os.path.relpath(sh / "0.cs", root)                         # as SCAN_FILES lists it, with ..
        fn = [cctx("function", "ExecuteAsync", 4, 56), cctx("class", "Views_Index", 4, 1)]
        inside = cs_result(f"{root}/{rel}", 5, fn, col=17)
        outside = cs_result(f"{root}/{rel}", 5, fn, col=13)
        ov = cs_result(f"{root}/{rel}", 5, fn, col=17, rule="overlay-poi-csharp-sink-file-read--x--Views_sIndex-cshtml")
        ov["extra"]["metadata"].update(overlay=True, overlay_file="Views/Index.cshtml", api="System.IO.File.OpenRead")
        cs = cs_result(f"{root}/Views/../A.cs", 1)
        errors = [{"type": "Syntax error", "path": f"{root}/{rel}", "level": "warn", "code": 3},
                  {"type": ["PartialParsing", []], "path": f"{root}/A.cs", "level": "warn", "code": 3}]
        r = self.run_cs([inside, outside, ov, cs], root, sh, sha, errors)
        self.assertEqual(r.returncode, 0, r.stderr)
        recs, stats = [json.loads(l) for l in r.stdout.splitlines()], json.loads(r.stderr)
        self.assertEqual([(where(x, "file", "line", "function", "function_line"), x["labels"]["origin"]) for x in recs],
                         [(("Views/Index.cshtml", 5, "Views_Index.ExecuteAsync", 4), "map"),
                          (("Views/Index.cshtml", 5, "Views_Index.ExecuteAsync", 4), "overlay"),
                          (("A.cs", 1, "<top-level>", 1), "map")])
        self.assertEqual((stats.get("shadow_unmapped"), stats.get("shadow_engine_errors"), stats.get("engine_errors"),
                          stats.get("partial_parse")), (1, 1, 1, 1), stats)
        (sh / "1.cs").write_text(shadow)
        for what, res, kw in (("no manifest entry", cs_result(str(sh / "1.cs"), 5, fn), {"sha": sha}),
                              ("outside both", cs_result(f"{root}/../x/B.cs", 1), {"sha": sha}),
                              ("another manifest", inside, {"sha": "0" * 64})):
            with self.subTest(what):
                r = self.run_cs([res], root, sh, **kw)
                self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
                self.assertEqual(r.stdout, "")
        r = self.run_cs([cs_result(f"{root}/../x/B.cs", 1)], root)               # no --shadows: outside the root
        self.assertEqual(r.returncode, 2, r.stderr)
        # review round 1, item 6: a point that starts in a span and ends past it is dropped and
        # counted; a manifest's view path is a normalised relative .cshtml or .razor path with no
        # character C44's writer refuses, or the manifest exits 2
        for end, kept in (({"line": 5, "col": 24}, 1), ({"line": 5, "col": 25}, 0), ({"line": 6, "col": 1}, 0)):
            with self.subTest(end=end):
                pt = cs_result(f"{root}/{rel}", 5, fn, col=17)
                pt["end"] = end
                r = self.run_cs([pt], root, sh, sha)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual((len(r.stdout.splitlines()), json.loads(r.stderr).get("shadow_unmapped", 0)),
                                 (kept, 1 - kept), r.stderr)
        for view in ("/Views/Index.cshtml", "Views/../../Index.cshtml", "../Index.cshtml", "./Views/Index.cshtml",
                     "Views//Index.cshtml", "Views/Index.cs", "Views/Index", "Views/In\u200bdex.cshtml",
                     "Views/In\u2028dex.cshtml", "Views/In\x7fdex.cshtml", "Views/In\u00a0dex.cshtml"):
            with self.subTest(view=view):
                m = manifest.replace("Views/Index.cshtml", view)
                (sh / "manifest.tsv").write_text(m)
                r = self.run_cs([inside], root, sh, hashlib.sha256(m.encode()).hexdigest())
                self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr)
        for view in ("Pages/Index.razor", "Views/Home Page.cshtml"):
            with self.subTest(view=view):
                m = manifest.replace("Views/Index.cshtml", view)
                (sh / "manifest.tsv").write_text(m)
                r = self.run_cs([inside], root, sh, hashlib.sha256(m.encode()).hexdigest())
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertEqual(json.loads(r.stdout)["where"]["file"], view)
        # the writer's real shape (Razor.cs: one span per painted run on each line): a point whose
        # end lies in a later line's code span is kept; one whose end lands in header text, past
        # every span, or in another view's span is dropped and counted (review round 1, recheck)
        ml = ("class V : RazorPage<dynamic> { public override async Task ExecuteAsync() {\n"
              "    var s = File.ReadAllText(\n        path); __o(1);\n} }\n")
        rows = ("view\t0.cs\tViews/Index.cshtml\t4\nspan\t0.cs\t1\t1\t1\t74\theader\n"
                "span\t0.cs\t2\t5\t2\t30\tcode\nspan\t0.cs\t3\t9\t3\t15\tcode\nspan\t0.cs\t3\t16\t3\t23\theader\n"
                "view\t1.cs\tViews/Other.cshtml\t4\nspan\t1.cs\t3\t1\t3\t50\tcode\n")
        (sh / "0.cs").write_text(ml)
        (sh / "manifest.tsv").write_text(rows)
        mfn = [cctx("function", "ExecuteAsync", 1, 32), cctx("class", "V", 1)]
        for end, kept in (({"line": 3, "col": 14}, 1), ({"line": 3, "col": 15}, 1), ({"line": 3, "col": 20}, 0),
                          ({"line": 3, "col": 40}, 0), ({"line": 4, "col": 2}, 0), ({"line": 5, "col": 1}, 0)):
            with self.subTest(two_lines=end):
                pt = cs_result(str(sh / "0.cs"), 2, mfn, col=13)
                pt["end"] = end
                r = self.run_cs([pt], root, sh, hashlib.sha256(rows.encode()).hexdigest())
                self.assertEqual(r.returncode, 0, r.stderr)
                stats = json.loads(r.stderr)
                self.assertEqual((len(r.stdout.splitlines()), stats.get("shadow_unmapped", 0)), (kept, 1 - kept), stats)

    def test_CS_S46_csharp_names_are_escaped_and_every_other_languages_records_and_stats_stay(self):
        # C44: a C# name holding U+2028, or starting with `<` (not feed's own anchor), is escaped
        # as php_name; Go, Python (pip's LinkHash), Java, JS and PHP records beside C# ones are
        # byte-identical, and their stats gain no key
        fn = ctx("function", "f", 1)
        others = [result("corpus/p/src/pip/_internal/models/link.py", 102, ctx("class", "LinkHash", 88)),
                  result("corpus/p/b.py", 3), go_result("corpus/p/c.go", 3, enclosing=fn),
                  go_result("corpus/p/main.go", 4, lines='"net/http"'),
                  java_result("corpus/p/D.java", 3, "a.B", "sink", "x", [fn]), result("corpus/p/e.js", 3, fn),
                  php_result("corpus/p/K.php", 4, [ctx("class", "K", 3)]), php_result("corpus/p/f.php", 3)]
        cls = [cctx("class", "A\u2028B", 1)]
        csharp = [cs_result("corpus/p/C.cs", 3, cls, {"$M": ("Get\u2028X", 3)}),
                  cs_result("corpus/p/C.cs", 4, cls, {"$M": ("<Main>$", 4)}),
                  cs_result("corpus/p/C.cs", 5, (), {"$C": ("<K>", 5)}),
                  cs_result("corpus/p/C.cs", 6)]
        tsv = pathlib.Path(tempfile.mkdtemp()) / "anchors.tsv"
        self.addCleanup(subprocess.run, ["rm", "-rf", str(tsv.parent)])
        tsv.write_text("e.js\t1\t1\t9\t2\tfunction\tf\n")

        def run(results):
            f = tsv.parent / "scan.json"
            f.write_text(json.dumps({"results": results, "errors": [], "paths": {"scanned": []}}))
            r = subprocess.run([sys.executable, str(FEED), str(f), "--root", "corpus/p", "--anchors", str(tsv)],
                               capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr)
            return r.stdout.splitlines(), json.loads(r.stderr)
        before, sb = run(others)
        after, sa = run(others[:4] + csharp[:2] + others[4:] + csharp[2:])
        self.assertEqual(after[:4] + after[6:10], before)
        self.assertEqual(sa, {k: v + (len(csharp) if k in ("total", "unlabelled", "emitted") else 0) for k, v in sb.items()})
        got = [json.loads(l)["where"]["function"] for l in after[4:6] + after[10:]]
        self.assertEqual(got, ["A\\u2028B.Get\\u2028X", "A\\u2028B.\\u003cMain>$", "\\u003cK>.<type>", "<top-level>"])
        for line in after:
            self.assertTrue(line.isascii() or "C.cs" not in line, line)

    def test_CS_S45_every_point_of_one_action_shares_one_key_through_the_real_engine(self):
        # C48, C93: the entrypoint, the [FromQuery] parameter, the method and the class
        # [Authorize], the body's File.ReadAllText and the local function's Process.Start
        fx = ROOT / "tests/tools/fixtures/csharp-map"
        out = cs_engine_scan(self, fx / "s45.yaml", [fx / "s45" / "Ctl.cs"], ROOT)
        r = subprocess.run([sys.executable, str(FEED), str(out), "--root", str(fx / "s45")],
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr)
        recs = [json.loads(l) for l in r.stdout.splitlines()]
        got = collections.defaultdict(set)
        for x in recs:
            got[where(x, "file", "function", "function_line")].add((x["labels"]["role"], x["where"]["line"]))
        self.assertEqual(dict(got), {
            ("Ctl.cs", "Ctl.Get", 13): {("entrypoint", 13), ("source", 13), ("guard", 7), ("guard", 10),
                                       ("sink", 15), ("sink", 16)},
            # the nested class guard's context is Outer (measured), not empty as C93 (iii) has it
            ("Ctl.cs", "Outer.Ctl.Get", 28): {("entrypoint", 28), ("source", 28), ("guard", 24), ("guard", 27),
                                             ("sink", 30), ("sink", 31)}})
        self.assertNotIn("csharp_name_line_fallback", json.loads(r.stderr))

    def test_CS_S51_compose_names_csharp_origins_escapes_csharp_paths_and_joins_join_only_records(self):
        # C32, C44, C49 (b): `poi-csharp-` records count under csharp in --by-origin, a .cs, .cshtml
        # or .razor path is escaped, a join-only read joins as any record; Go's lines byte for byte
        def rec(file, line, role, facet, api, rule, origin="map", fn="Ctl.Get", **labels):
            r = dict(poi(file, line, fn, 1, role, facet, api, origin=origin), rule=rule)
            r["labels"].update(labels)
            return r
        src = "poi-csharp-source-http-request--Microsoft-AspNetCore-Mvc-BindPropertyAttribute"
        sink = "poi-csharp-sink-file-read--System-IO-File-ReadAllText"
        recs = [rec("C.cs", 2, "source", "http-request", f"{MVC}.BindPropertyAttribute", src, join_only=True),
                rec("C.cs", 3, "sink", "file-read", "System.IO.File.ReadAllText", sink),
                rec("D.cs", 2, "source", "http-request", f"{MVC}.FromQueryAttribute",
                    "overlay-poi-csharp-source-http-request--x--D-cs", "overlay"),
                rec("D.cs", 3, "sink", "file-read", "System.IO.File.ReadAllText", "overlay-" + sink + "--D-cs", "overlay")]
        r = compose(recs, "--by-origin")
        self.assertEqual((r.returncode, r.stdout), (0, "by-origin csharp 2\nby-origin mixed 0\nby-origin other 0\n"
                                                       "by-origin total 2\n"), r.stderr)
        bad = [dict(x, where=dict(x["where"], file="Pages/v\u202e.razor")) for x in recs[:2]]
        view = [dict(x, where=dict(x["where"], file="Views/w\x1b.cshtml", function="V.\\u2028X")) for x in recs[:2]]
        cs = [dict(x, where=dict(x["where"], file="x\u2028.cs")) for x in recs[:2]]
        r = compose(bad + view + cs + GO_PAIR)
        self.assertEqual(r.returncode, 0, r.stderr)
        heads = [l for l in r.stdout.split("\n") if l and not l.startswith(" ")]
        self.assertEqual(heads, ["Pages/v\\u202e.razor:1 Ctl.Get", "Views/w\\u001b.cshtml:1 V.\\u2028X",
                                 "main.go:3 handle", "x\\u2028.cs:1 Ctl.Get"])
        self.assertTrue(r.stdout.isascii(), r.stdout)
        go = compose(GO_PAIR).stdout
        self.assertIn(go.rstrip("\n"), r.stdout)                                     # Go's lines byte for byte

    def test_CS_S73_one_csharp_extension_list(self):
        # impact-2: feed's CS_EXT, recall's and floor's copies and corpus.EXT["csharp"] are equal;
        # feed's bound-property ids are the generator's (C49 (b))
        import importlib.util

        def load(rel):
            spec = importlib.util.spec_from_file_location(f"s73_{pathlib.Path(rel).stem}", ROOT / rel)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            return mod
        feed_mod, recall, floor, corpus = (load(f"tools/{m}.py") for m in ("feed", "recall", "floor", "corpus"))
        self.assertEqual(feed_mod.CS_EXT, (".cs", ".cshtml", ".razor"))
        self.assertEqual({recall.CS_EXT, floor.CS_EXT, tuple(corpus.EXT["csharp"])}, {feed_mod.CS_EXT})
        self.assertEqual(recall.CS_VIEWS, feed_mod.CS_EXT[1:])
        sys.path.insert(0, str(ROOT / "build"))
        from lang import csharp
        self.assertEqual(feed_mod.CS_BOUND_PROPERTY, csharp.BOUND_PROPERTY)

    def test_CS_S79_a_view_point_anchors_at_its_shadows_recorded_header_and_never_at_the_views_html(self):
        # C80, C52: the name is searched in the shadow's text, where the view's HTML (here
        # `<p>Render(</p>` on line 4, between the function's start and its name) is blank, then
        # mapped through the manifest; a header the manifest does not record is dropped and counted
        view = ("@{ var a = 1; }\n@functions {\n    [Obsolete]\n<p>Render(</p>\n    string Render(int x)\n    {\n"
                "        return File.ReadAllText(\"r\");\n    }\n}\n")
        shadow = ("class V : RazorPage<dynamic> { public override async Task ExecuteAsync() { var a = 1; }\n"
                  "\n    [Obsolete]\n\n    string Render(int x)\n    {\n        return File.ReadAllText(\"r\");\n    }\n}\n")
        rows = ["view\t0.cs\tViews/V.cshtml\t9", "span\t0.cs\t1\t1\t1\t74\theader", "span\t0.cs\t1\t74\t1\t85\tcode",
                "span\t0.cs\t3\t5\t3\t15\tcode", "span\t0.cs\t5\t5\t5\t25\tcode", "span\t0.cs\t6\t5\t6\t6\tcode",
                "span\t0.cs\t7\t9\t7\t38\tcode", "span\t0.cs\t8\t5\t8\t6\tcode"]        # one per line, as Razor.cs writes
        root, sh, sha = self.shadow_tree(shadow, "".join(r + "\n" for r in rows))
        (root / "Views" / "V.cshtml").write_text(view)
        cls = cctx("class", "V", 1)
        render = cs_result(str(sh / "0.cs"), 7, [cctx("function", "Render", 3, 6), cls], col=16)
        body = cs_result(str(sh / "0.cs"), 1, [cctx("function", "ExecuteAsync", 1, 32), cls], col=76)
        r = self.run_cs([render, body], root, sh, sha)
        self.assertEqual(r.returncode, 0, r.stderr)
        recs, stats = [json.loads(l) for l in r.stdout.splitlines()], json.loads(r.stderr)
        self.assertEqual([where(x, "file", "line", "function", "function_line", "scope") for x in recs],
                         [("Views/V.cshtml", 7, "V.Render", 5, "function"),
                          ("Views/V.cshtml", 1, "V.ExecuteAsync", 1, "function")])
        self.assertNotIn("shadow_header_unmapped", stats)
        self.assertNotIn("csharp_name_line_fallback", stats)
        # the render method's header with no span: its point is dropped and counted
        rows[1] = "span\t0.cs\t1\t1\t1\t20\theader"
        manifest = sh / "manifest.tsv"
        manifest.write_text("".join(r + "\n" for r in rows))
        r = self.run_cs([render, body], root, sh, hashlib.sha256(manifest.read_bytes()).hexdigest())
        self.assertEqual(r.returncode, 0, r.stderr)
        recs, stats = [json.loads(l) for l in r.stdout.splitlines()], json.loads(r.stderr)
        self.assertEqual([where(x, "function") for x in recs], [("V.Render",)])
        self.assertEqual(stats.get("shadow_header_unmapped"), 1, stats)


if __name__ == "__main__":
    unittest.main()
