"""
docs/plans/java-map/evidence/feasibility.py (java-map T43; C25, C40, C54, C64, C65).

Each case builds a shapes file, a fixture directory, a directory of per-class
engine JSON (C61 (3)), an oracle TSV and a surface in a temporary directory.
The fixture engine JSON is written by hand; the per-site cases run the pinned
engine on a two-file corpus whose oracle sites are written by hand.
"""
import json, os, pathlib, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]


def engine():
    """the pinned engine, as tools/_common.sh resolves it, or None"""
    r = subprocess.run(["bash", "-c", "source tools/_common.sh; resolve_engine"], cwd=ROOT, capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 and os.access(r.stdout.strip(), os.X_OK) else None


FEAS = ROOT / "docs/plans/java-map/evidence/feasibility.py"
PY = str(ROOT / ".venv/bin/python") if (ROOT / ".venv/bin/python").exists() else sys.executable

SURFACE = (
    "# Java API surface: test\n"
    "java.lang.Runtime\tclass\tjdk27\t-\tbases=java.lang.Object\n"
    "java.lang.Runtime.exec\tmethod\tjdk27\t-\treturns=java.lang.Process\n"
    "java.io.File\tclass\tjdk27\t-\tbases=java.lang.Object\n"
)

FIXTURE_A = (
    "class A {\n"
    "    void f() {\n"
    "        Runtime.getRuntime().exec(\"x\"); // shape: static-call expect: hit\n"
    "        other.exec(\"x\");                // shape: static-call expect: miss\n"
    "    }\n"
    "}\n"
)
FIXTURE_B = (
    "class B {\n"
    "    void f() {\n"
    "        new java.io.File(\"x\");    // shape: new expect: hit\n"
    "        new Other(\"x\");           // shape: new expect: miss\n"
    "    }\n"
    "}\n"
)


def result(line):
    return {"check_id": "r", "path": "x.java", "start": {"line": line, "col": 1, "offset": 0},
            "end": {"line": line, "col": 2, "offset": 1}, "extra": {"lines": ""}}


def fixture(*marks):
    """a fixture whose line n+3 carries marks[n], e.g. ("shape", "new", "hit")"""
    body = "".join(f"        x(); // {k}: {c} expect: {e}\n" for k, c, e in marks)
    return "class F {\n    void f() {\n" + body + "    }\n}\n"


# each case of the matrix: (fixture marks, engine result lines, engine errors, shapes-file sites)
MATRIX = {
    # matched; also holds a probe, which is no class
    "static-call": ([("shape", "static-call", "hit"), ("shape", "static-call", "miss"), ("probe", "p1", "hit")],
                    [3, 5], [], 2),
    # its hit line misses and no decoy hits: not matched
    "new": ([("shape", "new", "hit"), ("shape", "new", "miss")], [], [], 1),
    # matched; annotation uses are reported apart
    "annotation": ([("shape", "annotation", "hit")], [3], [], 4),
    # no hit line at all: not matched
    "chain-call": ([("shape", "chain-call", "miss")], [], [], 1),
    # every hit line hits, but the JSON holds an error-level error: not matched
    "anonymous-new": ([("shape", "anonymous-new", "hit")], [3], [{"level": "error", "type": "x"}], 1),
    # a warn does not disqualify: matched
    "ctor-chain": ([("shape", "ctor-chain", "hit")], [3], [{"level": "warn", "type": "PartialParsing"}], 1),
}


ENGINE = engine()
if ENGINE is None and os.environ.get("JAVA_REQUIRED"):
    raise RuntimeError("JAVA_REQUIRED=1 and the pinned engine is absent")

PER_SITE_SURFACE = (
    "# Java API surface: test\n"
    "# package java.lang java.base\n"
    "# package java.util java.base\n"
    "# package java.util.regex java.base\n"
    "java.lang.Object\tclass\tjdk27\t-\t-\n"
    "java.lang.Override\tannotation\tjdk27\t-\t-\n"
    "java.lang.Runtime\tclass\tjdk27\t-\tbases=java.lang.Object\n"
    "java.lang.Runtime.exec\tmethod\tjdk27\t-\treturns=java.lang.Process\n"
    "java.lang.Runtime.getRuntime\tmethod\tjdk27\t-\treturns=java.lang.Runtime;static\n"
    "java.lang.String\tclass\tjdk27\t-\tbases=java.lang.Object\n"
    "java.lang.String.isEmpty\tmethod\tjdk27\t-\treturns=boolean\n"
    "java.lang.String.length\tmethod\tjdk27\t-\treturns=int\n"
    "java.lang.String.trim\tmethod\tjdk27\t-\treturns=java.lang.String\n"
    "java.util.regex.Pattern\tclass\tjdk27\t-\tbases=java.lang.Object\n"
    "java.util.regex.Pattern.matcher\tmethod\tjdk27\t-\treturns=java.util.regex.Matcher\n"
)

PER_SITE_JAVA = """package q;

import java.util.List;
import java.util.regex.Pattern;

class A {
    static class Text { String trim() { return ""; } }

    @Override
    public String toString() { return ""; }

    void f(List<Pattern> ps, String s, Text t) throws Exception {
        for (Pattern p : ps) p.matcher(s);
        s.trim();
        t.trim();
        s.isEmpty();
        s.isEmpty();
        s.isEmpty();
        s.isEmpty();
        s.isEmpty();
        s.length();
        s.length();
        Runtime
            .getRuntime()
            .exec(s);
    }
}
"""
# B.java names a project `Pattern` with no import of java.util.regex.Pattern: only the
# import guard keeps the simple-name form `(Pattern $X).matcher(...)` off its line 4
PER_SITE_JAVA_B = """package q;
class B {
    static class Pattern { Object matcher(String s) { return s; } }
    void g(java.util.List<Pattern> ps) { for (Pattern p : ps) p.matcher(""); }
}
"""
# The hand-written oracle sites (shapes rows). Expected, worked by hand:
# - matcher@13: found by the import-guarded simple name; its pair is 1/1 (B:4 is guarded off)
# - trim@14 found; trim@15 (a project Text) has no result on its line, though trim's
#   rule has one on line 14 of the same file
# - trim@20: line 20 holds only this trim site, and only isEmpty's rule matches it
# - isEmpty@16-19: isEmpty's pair has 5 results, 4 on its sites: 80%, admitted
# - length@21: length's pair has 2 results, 1 on its site: 50%, dropped (found unfiltered)
# - exec@25: the oracle's name line of a chain whose result starts on line 23
# - Override@9: an annotation use
PER_SITE_SITES = [("java.util.regex.Pattern.matcher", "receiver-call", 13, "call"),
                  ("java.lang.String.trim", "receiver-call", 14, "call"),
                  ("java.lang.String.trim", "receiver-call", 15, "call"),
                  ("java.lang.String.trim", "receiver-call", 20, "call"),
                  ("java.lang.String.isEmpty", "receiver-call", 16, "call"),
                  ("java.lang.String.isEmpty", "receiver-call", 17, "call"),
                  ("java.lang.String.isEmpty", "receiver-call", 18, "call"),
                  ("java.lang.String.isEmpty", "receiver-call", 19, "call"),
                  ("java.lang.String.length", "receiver-call", 21, "call"),
                  ("java.lang.Runtime.exec", "chain-call", 25, "call"),
                  ("java.lang.Override", "annotation", 9, "ref")]

LOOKUP_SURFACE = (
    "# Java API surface: test\n"
    "# package java.lang java.base\n"
    "# package java.io java.base\n"
    "java.lang.Object\tclass\tjdk27\t-\t-\n"
    "java.lang.Object.toString\tmethod\tjdk27\t-\treturns=java.lang.String\n"
    "java.lang.String\tclass\tjdk27\t-\tbases=java.lang.Object\n"
    "java.lang.String.toString\tmethod\tjdk27\t-\treturns=java.lang.String\n"
    "java.io.Closeable\tinterface\tjdk27\t-\tbases=java.lang.AutoCloseable\n"
    "java.io.Closeable.close\tmethod\tjdk27\t-\treturns=void\n"
    "java.io.InputStream\tclass\tjdk27\t-\tbases=java.lang.Object,java.io.Closeable\n"
    "java.io.FileInputStream\tclass\tjdk27\t-\tbases=java.io.InputStream\n"
    "java.io.FileInputStream.close\tmethod\tjdk27\t-\treturns=void\n"
)
LOOKUP_JAVA = """package q;

import java.io.Closeable;
import java.io.FileInputStream;

class A {
    void f(Closeable c, FileInputStream in, Object o, String s) throws Exception {
        c.close();
        in.close();
        o.toString();
        s.toString();
    }
}
"""
LOOKUP_SITES = [("java.io.Closeable.close", "receiver-call", 8, "call"),
                ("java.io.FileInputStream.close", "receiver-call", 9, "call"),
                ("java.lang.Object.toString", "receiver-call", 10, "call"),
                ("java.lang.String.toString", "receiver-call", 11, "call")]


class Feasibility(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.tmp = pathlib.Path(self._td.name)

    def tearDown(self):
        self._td.cleanup()

    def write(self, rel, text):
        p = self.tmp / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
        return p

    def build(self, vocabulary="static-call,new", oracle_ids=("java.lang.Runtime.exec", "java.io.File")):
        """Two classes: static-call matched (its hit line hits, its decoy does not), new not
        matched (its decoy hits). remoting has 3 static-call sites and 1 new site."""
        self.write("fx/static-call.java", FIXTURE_A)
        self.write("fx/new.java", FIXTURE_B)
        self.write("engine/static-call.json", json.dumps({"results": [result(3)], "errors": []}))
        self.write("engine/new.json", json.dumps({"results": [result(3), result(4)], "errors": []}))
        shapes = self.write("remoting.shapes", f"#shapes\t{vocabulary}\n"
                            "java.lang.Runtime.exec\tstatic-call\ta.java\t1\n"
                            "java.lang.Runtime.exec\tstatic-call\ta.java\t2\n"
                            "java.lang.Runtime.exec\tstatic-call\ta.java\t3\n"
                            "java.io.File\tnew\ta.java\t4\n")
        oracle = self.write("remoting.tsv", "#jdk\tx\t-\t0\n" + "".join(
            f"{i}\tcall\ta.java\t{n}\n" for n, i in enumerate(oracle_ids, 1)))
        surface = self.write("surface.txt", SURFACE)
        return ["--shapes", shapes, "--fixtures", self.tmp / "fx", "--engine-json", self.tmp / "engine",
                "--oracle", oracle, "--surface", surface]

    def build_matrix(self, extra_fixture=None):
        """MATRIX's six classes; remoting has 10 sites, of which 7 are in matched classes
        (static-call 2, annotation 4, ctor-chain 1) and 4 are annotation uses"""
        rows = []
        for c, (marks, hits, errors, n) in MATRIX.items():
            self.write(f"fx/{c}.java", fixture(*marks))
            self.write(f"engine/{c}.json", json.dumps({"results": [result(h) for h in hits], "errors": errors}))
            rows += [f"java.lang.Runtime.exec\t{c}\ta.java\t{k}\n" for k in range(n)]
        if extra_fixture:
            self.write(f"fx/{extra_fixture[0]}.java", fixture(*extra_fixture[1]))
            self.write(f"engine/{extra_fixture[0]}.json", json.dumps({"results": [], "errors": []}))
        shapes = self.write("remoting.shapes", "#shapes\t" + ",".join(MATRIX) + "\n" + "".join(rows))
        oracle = self.write("remoting.tsv", "java.lang.Runtime.exec\tcall\ta.java\t1\n")
        surface = self.write("surface.txt", SURFACE)
        return ["--shapes", shapes, "--fixtures", self.tmp / "fx", "--engine-json", self.tmp / "engine",
                "--oracle", oracle, "--surface", surface]

    def build_per_site(self, files="A.java\nB.java\n", files_name="remoting.files", sites=PER_SITE_SITES,
                       surface=PER_SITE_SURFACE, java=(PER_SITE_JAVA, PER_SITE_JAVA_B)):
        rows, tsv = [], []
        for i, c, n, form in sites:
            self.write(f"fx/{c}.java", fixture(("shape", c, "hit")))
            self.write(f"engine/{c}.json", json.dumps({"results": [result(3)], "errors": []}))
            rows.append(f"{i}\t{c}\tA.java\t{n}\n")
            tsv.append(f"{i}\t{form}\tA.java\t{n}\n")
        vocab = ",".join(dict.fromkeys(c for _, c, _, _ in sites))
        shapes = self.write("remoting.shapes", f"#shapes\t{vocab}\n" + "".join(rows))
        oracle = self.write("remoting.tsv", "".join(tsv))
        surface = self.write("surface.txt", surface)
        self.write("corp/remoting/A.java", java[0])
        self.write("corp/remoting/B.java", java[1])
        self.write("corp/remoting/notes.txt", "not java\n")
        listing = self.write(files_name, files)
        return ["--shapes", shapes, "--fixtures", self.tmp / "fx", "--engine-json", self.tmp / "engine",
                "--oracle", oracle, "--surface", surface, "--per-site", "--files", listing,
                "--corpora", self.tmp / "corp", "--engine", ENGINE, "--scratch", self.tmp / "scratch"]

    def run_feas(self, args):
        return subprocess.run([PY, str(FEAS), *map(str, args)], capture_output=True, text=True)

    def test_T43_prints_shares_matched_classes_and_ceiling(self):
        r = self.run_feas(self.build())
        self.assertEqual(r.returncode, 0, r.stderr)
        out = r.stdout.splitlines()
        self.assertIn("matched classes: static-call", out)
        self.assertIn("unmatched classes: new", out)
        self.assertIn("== remoting", out)
        self.assertIn("  static-call\t3\t75.00%\tmatched", out)
        self.assertIn("  new\t1\t25.00%\tmiss", out)
        self.assertIn("ceiling: 75.00% (3/4)", out)
        self.assertIn("oracle ids outside the surface: 0", out)

    def test_T43_refuses_a_shapes_class_absent_from_the_fixtures(self):
        r = self.run_feas(self.build(vocabulary="static-call,new,chain-call"))
        self.assertEqual(r.returncode, 1)
        self.assertEqual(r.stdout, "")
        self.assertIn("class sets differ", r.stderr)
        self.assertIn("chain-call", r.stderr)
        with self.subTest("a fixture class absent from the shapes vocabulary"):
            r = self.run_feas(self.build_matrix(extra_fixture=("foo", [("shape", "foo", "hit")])))
            self.assertEqual((r.returncode, r.stdout), (1, ""))
            self.assertIn("class sets differ", r.stderr)
            self.assertIn("'foo'", r.stderr)

    def test_T43_matched_needs_every_hit_line_a_hit_line_and_no_error(self):
        r = self.run_feas(self.build_matrix())
        self.assertEqual(r.returncode, 0, r.stderr)
        out = r.stdout.splitlines()
        self.assertIn("matched classes: static-call,annotation,ctor-chain", out)
        self.assertIn("unmatched classes: new,chain-call,anonymous-new", out)
        self.assertIn("  new\t1\t10.00%\tmiss", out)
        self.assertIn("  chain-call\t1\t10.00%\tmiss", out)
        self.assertIn("  anonymous-new\t1\t10.00%\tmiss", out)
        self.assertIn("  ctor-chain\t1\t10.00%\tmatched", out)
        self.assertIn("annotation share: 40.00% (4/10)", out)
        self.assertIn("ceiling: 70.00% (7/10)", out)
        self.assertIn("ceiling without annotation: 50.00% (3/6)", out)

    def test_T43_refuses_shapes_and_oracle_files_of_different_corpora(self):
        args = self.build()
        other = self.write("stapler.tsv", (self.tmp / "remoting.tsv").read_text())
        args[args.index("--oracle") + 1] = other
        r = self.run_feas(args)
        self.assertEqual((r.returncode, r.stdout), (1, ""))
        self.assertIn("remoting", r.stderr)
        self.assertIn("stapler", r.stderr)

    @unittest.skipUnless(ENGINE, "needs the pinned engine")
    def test_T43_per_site_credits_a_site_only_through_its_ids_admitted_pairs(self):
        r = self.run_feas(self.build_per_site())
        self.assertEqual(r.returncode, 0, r.stderr)
        out = r.stdout.splitlines()
        self.assertIn("  per-site receiver-call\tadmitted 6/9\tunfiltered 7/9\tpairs dropped 1/4\twarnings 0", out)
        self.assertIn("  per-site chain-call\tadmitted 1/1\tunfiltered 1/1\tpairs dropped 0/1\twarnings 0", out)
        self.assertIn("  per-site annotation\tadmitted 1/1\tunfiltered 1/1\tpairs dropped 0/1\twarnings 0", out)
        self.assertIn("unfiltered realistic ceiling: 81.82% (9/11)", out)
        self.assertIn("unfiltered realistic ceiling without annotation: 80.00% (8/10)", out)
        self.assertIn("admitted ceiling: 72.73% (8/11)", out)
        self.assertIn("admitted ceiling without annotation: 70.00% (7/10)", out)
        for m in ("java.lang.String.trim receiver-call A.java:15", "java.lang.String.trim receiver-call A.java:20",
                  "java.lang.String.length receiver-call A.java:21"):
            self.assertIn(f"  missed: {m}", out)
        pairs = (self.tmp / "scratch" / "remoting.pairs.tsv").read_text().splitlines()
        self.assertIn("java.lang.String.isEmpty\ttyped\t4\t5\t80.00%\tadmitted", pairs)
        self.assertIn("java.lang.String.length\ttyped\t1\t2\t50.00%\tdropped", pairs)
        self.assertIn("java.util.regex.Pattern.matcher\ttyped\t1\t1\t100.00%\tadmitted", pairs)

    @unittest.skipUnless(ENGINE, "needs the pinned engine")
    def test_T43_per_site_typed_forms_skip_subtypes_that_declare_the_member(self):
        # Closeable.close's typed forms must not reach FileInputStream, which declares close
        # (that call is FileInputStream.close's site); Object.toString gets no name-only form,
        # since only Object's final methods do, and its typed forms skip String, which
        # declares toString. Each pair is then 1/1, where the subtype closure gave 1/2
        r = self.run_feas(self.build_per_site(sites=LOOKUP_SITES, surface=LOOKUP_SURFACE, java=(LOOKUP_JAVA, "package q;\nclass B {}\n")))
        self.assertEqual(r.returncode, 0, r.stderr)
        pairs = (self.tmp / "scratch" / "remoting.pairs.tsv").read_text().splitlines()
        self.assertIn("java.io.Closeable.close\ttyped\t1\t1\t100.00%\tadmitted", pairs)
        self.assertIn("java.lang.Object.toString\ttyped\t1\t1\t100.00%\tadmitted", pairs)
        self.assertFalse([l for l in pairs if l.startswith("java.lang.Object.toString\tobjname")])
        self.assertIn("admitted ceiling: 100.00% (4/4)", r.stdout.splitlines())

    @unittest.skipUnless(ENGINE, "needs the pinned engine")
    def test_T43_per_site_refuses_a_listed_file_the_engine_did_not_scan(self):
        r = self.run_feas(self.build_per_site(files="A.java\nB.java\nnotes.txt\n"))
        self.assertEqual((r.returncode, r.stdout), (1, ""))
        self.assertIn("scanned 2/3", r.stderr)

    def test_T43_per_site_refuses_a_files_list_of_another_corpus(self):
        args = self.build_per_site(files_name="stapler.files")
        args[args.index("--engine") + 1] = "/nonexistent"
        r = self.run_feas(args)
        self.assertEqual((r.returncode, r.stdout), (1, ""))
        self.assertIn("--files must name the corpora of --shapes", r.stderr)

    def test_T43_a_probe_is_reported_apart_and_is_no_class(self):
        r = self.run_feas(self.build_matrix(extra_fixture=("c22", [("probe", "p2", "hit")])))
        self.assertEqual(r.returncode, 0, r.stderr)
        out = r.stdout.splitlines()
        self.assertIn("  probe p1: matched (hit lines 1, miss lines 0)", out)
        self.assertIn("  probe p2: miss (hit lines 1, miss lines 0) wrong: c22.java:3 hit", out)
        self.assertIn("matched classes: static-call,annotation,ctor-chain", out)
        self.assertFalse([l for l in out if l.startswith("  p1\t") or l.startswith("  p2\t")])

    def test_T43_reports_an_oracle_id_outside_the_surface(self):
        r = self.run_feas(self.build(oracle_ids=("java.lang.Runtime.exec", "java.lang.Nope.f")))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("oracle ids outside the surface: 1", r.stdout.splitlines())
        self.assertIn("  outside: java.lang.Nope.f", r.stdout.splitlines())


if __name__ == "__main__":
    unittest.main()
