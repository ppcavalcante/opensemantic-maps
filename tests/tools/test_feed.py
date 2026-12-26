"""
tools/feed.py (T24): the Python branches — module scope, the Python test flag,
and paths with a tab, CR or LF refused and counted. java-map T44 pins the Go
branches before the Java change; T31 is the Java branch (C44, C47).
"""
import json, pathlib, subprocess, sys, tempfile, unicodedata, unittest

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


if __name__ == "__main__":
    unittest.main()
