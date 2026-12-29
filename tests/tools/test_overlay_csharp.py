"""
build/overlay_csharp.py, the per-corpus C# overlay (csharp-map 03 `build/overlay_csharp.py`;
C31, C44, C57, C71, C78, C81 (3), C88; Test plan S46b, S53-S56, S89b).

Each test writes a small corpus and its run directory (`run/shadows/`, a manifest and its
shadows, as the oracle lays them out) into a scratch directory under scan-results/, writes an
oracle TSV in the oracle's own shape (#dotnet, #shadows, #file and #fact lines), runs the builder
as `regress-csharp` does (a child process, `python3 -I`), and, for the engine half, scans the
corpus's `.cs` files and the shadows (listed relative to the root, with `..`, C88) with the
overlay through tools/scan.sh and SCAN_FILES, then feed with --shadows. The engine tests need the
pinned engine; CSHARP_REQUIRED=1 (make csharp-test) makes its absence an error.
"""
import contextlib, hashlib, io, json, os, pathlib, shutil, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
try:
    import yaml
except ImportError:
    raise unittest.SkipTest("needs PyYAML: runs under make unit (.venv)")

PY = str(ROOT / ".venv/bin/python") if (ROOT / ".venv/bin/python").exists() else sys.executable
BUILDER = ROOT / "build/overlay_csharp.py"
FEED = ROOT / "tools/feed.py"
SURFACE = "coverage/csharp-api-surface.txt"
# per run: tearDownModule removes it, and a concurrent run has its own
SCRATCH = ROOT / "scan-results" / "csharp-map" / f"test-overlay-csharp-{os.getpid()}"
DOTNET = "#dotnet\td09a3724cf62e2d6f56180c6fd97ae88a6585cd174ab5590d80acca72778771a\t11.0.101\t0"
DB = "System.Data.Common.DbCommand"
REQUIRED = bool(os.environ.get("CSHARP_REQUIRED"))


def engine():
    """the pinned engine, as tools/_common.sh resolves it, or None"""
    r = subprocess.run(["bash", "-c", "source tools/_common.sh; resolve_engine"], cwd=ROOT,
                       capture_output=True, text=True)
    path = r.stdout.strip()
    return path if r.returncode == 0 and os.access(path, os.X_OK) else None


ENGINE = engine()


def needs_engine(test):
    if ENGINE is None:
        if REQUIRED:
            test.fail("CSHARP_REQUIRED=1 and the test needs the pinned engine")
        test.skipTest("needs the pinned engine")


# probe-2's a.cs (evidence/probe-2/01-overlay-recv): C71's receiver forms, lines 8-16 hit, 17-19 not
PROBE2 = (ROOT / "docs/plans/csharp-map/evidence/probe-2/01-overlay-recv/a.cs").read_text()
# a view and its shadow, as Razor.cs writes them: the view's code at the shadow's own lines (C29)
VIEW = "@model M\n@{\n    Model.Cmd.ExecuteReader();\n}\n"
SHADOW = ("public class Views_Home_Index : Microsoft.AspNetCore.Mvc.Razor.RazorPage<M> { "
          "public override async System.Threading.Tasks.Task ExecuteAsync() {\n\n"
          "    Model.Cmd.ExecuteReader();\n} }\n")
MANIFEST = (f"view\t0.cs\tViews/Home/Index.cshtml\t4\nspan\t0.cs\t1\t1\t1\t{len(SHADOW.split(chr(10))[0]) + 1}\theader\n"
            f"span\t0.cs\t3\t1\t3\t{len(SHADOW.split(chr(10))[2]) + 1}\tcode\n")
ENTRIES = [(f"{DB}.ExecuteReader", "sink", "sql"), (f"{DB}.CommandText", "sink", "sql")]


class Corpus:
    """a scratch corpus `root` beside its run directory `run/shadows/`, an oracle TSV and a map"""

    def __init__(self, files, facts, entries=ENTRIES, manifest=MANIFEST, shadows=None):
        SCRATCH.mkdir(parents=True, exist_ok=True)
        self.d = pathlib.Path(tempfile.mkdtemp(prefix="ov", dir=SCRATCH)).resolve()
        self.root = self.d / self.d.name               # tools/scan.sh names its output by the root's basename
        for rel, text in files.items():
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.root / rel).write_text(text)
        self.shadows = self.d / "run" / "shadows"
        self.shadows.mkdir(parents=True)
        for n, text in (shadows or {}).items():
            (self.shadows / n).write_text(text)
        self.manifest = self.shadows / "manifest.tsv"
        self.manifest.write_text(manifest)
        self.tsv = self.d / "oracle.tsv"
        self.write_tsv(facts, files)
        self.map = self.d / "map.yaml"
        self.map.write_text(f"lang: csharp\nsurface: {SURFACE}\nentries:\n" + "".join(
            f"  - {{api: '{a}', role: {r}, facet: {f}}}\n" for a, r, f in entries))
        self.out = self.d / "overlay.yaml"

    def write_tsv(self, facts, files, sha=None):
        sha = sha or hashlib.sha256(self.manifest.read_bytes()).hexdigest()
        self.tsv.write_text("".join(line + "\n" for line in [
            DOTNET, f"#shadows\t{sha}", *(f"#file\t-\t{f}\t1" for f in sorted(files)),
            *("\t".join(("#fact", *f)) for f in facts)]))

    def build(self, *extra):
        return subprocess.run([PY, "-I", str(BUILDER), "--tsv", str(self.tsv), "--root", str(self.root),
                               "--surface", SURFACE, "--map", str(self.map), "--shadows", str(self.manifest),
                               "--out", str(self.out), *extra], cwd=ROOT, capture_output=True, text=True, timeout=600)

    def scan(self, test, rules, extra=()):
        """tools/scan.sh over the root's `.cs` files, every shadow (relative to the root, with
        `..`, C88) and `extra` with `rules` -> the scan JSON's path, moved into the scratch directory"""
        listed = sorted(str(p.relative_to(self.root)) for p in self.root.rglob("*.cs"))
        listed += sorted(os.path.relpath(p, self.root) for p in self.shadows.glob("*.cs")) + list(extra)
        (self.d / "files").write_text("".join(f + "\n" for f in listed))
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": os.environ.get("HOME", "/tmp"),
               "LANG": "C.UTF-8", "SCAN_FILES": str(self.d / "files"), "OPENGREP_BIN": ENGINE}
        name = self.root.name
        res, err = ROOT / "scan-results" / f"{name}.json", ROOT / "scan-results" / f"{name}.err"
        try:
            p = subprocess.run(["bash", str(ROOT / "tools/scan.sh"), str(self.root), *map(str, rules)], cwd=ROOT,
                               env=env, capture_output=True, text=True, timeout=900)
            test.assertEqual(p.returncode, 0, p.stdout + p.stderr)
            out = self.d / "scan.json"
            res.rename(out)
        finally:
            res.unlink(missing_ok=True)
            err.unlink(missing_ok=True)
        return out

    def feed(self, scan):
        """feed with --shadows, run from the repository root as regress runs it -> (process, records)"""
        sha = hashlib.sha256(self.manifest.read_bytes()).hexdigest()
        p = subprocess.run([PY, "-I", str(FEED), str(scan), "--root", str(self.root), "--shadows", str(self.manifest),
                            "--shadows-sha256", sha], cwd=ROOT, capture_output=True, text=True, timeout=300)
        return p, [json.loads(line) for line in p.stdout.splitlines()]


def tearDownModule():
    shutil.rmtree(SCRATCH, ignore_errors=True)


def overlay_points(recs):
    return sorted((x["where"]["file"], x["where"]["line"], x["labels"]["api"]) for x in recs
                  if x["labels"].get("origin") == "overlay")


class Receivers(unittest.TestCase):
    """S53 (C71, C78, C88): the receiver forms on probe-2's a.cs, and a view's point kept after mapping"""

    def setUp(self):
        self.c = Corpus({"Repo.cs": PROBE2, "Views/Home/Index.cshtml": VIEW},
                        [("receiver", "Repo.cs", "cmd", DB), ("receiver", "Repo.cs", "this.cmd", DB),
                         ("receiver", "Repo.cs", "_db.Cmd", DB),
                         ("receiver", "Views/Home/Index.cshtml", "Model.Cmd", DB)],
                        shadows={"0.cs": SHADOW})
        self.addCleanup(shutil.rmtree, self.c.d, True)

    def test_CS_S53_receiver_facts_hit_lines_8_to_16_and_a_view_point_is_kept_after_mapping(self):
        p = self.c.build()
        self.assertEqual(p.returncode, 0, p.stderr)
        text = self.c.out.read_text()
        self.assertIn(f"# tsv-sha256: {hashlib.sha256(self.c.tsv.read_bytes()).hexdigest()}\n", text)
        rules = yaml.safe_load(text)["rules"]
        view = [r for r in rules if r["metadata"]["overlay_file"] == "Views/Home/Index.cshtml"]
        self.assertEqual({r["metadata"]["api"] for r in view}, {f"{DB}.ExecuteReader", f"{DB}.CommandText"})
        shadow = "/" + str((self.c.shadows / "0.cs").relative_to(self.c.d))      # after the `..` (C88)
        self.assertEqual({json.dumps(r["paths"]) for r in view}, {json.dumps({"include": [shadow]})})
        needs_engine(self)
        p, recs = self.c.feed(self.c.scan(self, [self.c.out]))
        self.assertEqual(p.returncode, 0, p.stderr)
        stats = json.loads(p.stderr.splitlines()[-1])
        self.assertNotIn("overlay_out_of_scope", stats)
        self.assertNotIn("shadow_engine_errors", stats)
        reader, text_ = f"{DB}.ExecuteReader", f"{DB}.CommandText"
        self.assertEqual(overlay_points(recs),
                         sorted([("Repo.cs", n, reader) for n in range(8, 15)] + [("Repo.cs", 15, text_),
                                ("Repo.cs", 16, text_), ("Views/Home/Index.cshtml", 3, reader)]))


class Refusals(unittest.TestCase):
    """S54-S56 (C44, C57, C81 (3), C88): fact names, paths, and what leaves no file"""

    def corpus(self, facts, files=None, **kw):
        c = Corpus(files or {"Repo.cs": PROBE2, "Views/Home/Index.cshtml": VIEW}, facts, shadows={"0.cs": SHADOW}, **kw)
        self.addCleanup(shutil.rmtree, c.d, True)
        return c

    def rules(self, c):
        p = c.build()
        self.assertEqual(p.returncode, 0, p.stderr)
        return p, yaml.safe_load(c.out.read_text())["rules"]

    def test_CS_S54_contextual_keywords_are_fact_names_and_the_rest_are_skipped_and_counted(self):
        names = {"value": True, "field": True, "this.value": True, "base.x": False, "@class": False,
                 "a.b.c.d.e.f.g.h.i": False, "a.b.c.d.e.f.g.h": True, "caf\u00e9": False, "cafe\u0301": False, "\u0438\u043c\u044f": False,
                 "x.this": False, "class": False, "__makeref": False, "x" * 257: False}
        c = self.corpus([("receiver", "Repo.cs", n, DB) for n in names])
        p, rules = self.rules(c)
        self.assertIn(f"fact-name-skipped {sum(1 for ok in names.values() if not ok)}", p.stderr)
        rx = {r["metadata"]["api"]: r for r in rules}[f"{DB}.ExecuteReader"]["patterns"][1]["metavariable-regex"]["regex"]
        import re
        self.assertEqual({n for n in names if re.fullmatch(rx, n)}, {n for n, ok in names.items() if ok})

    def test_CS_S55_a_file_outside_the_corpus_and_a_glob_are_refused_and_a_manifest_shadow_is_accepted(self):
        cases = {   # what: (the fact's file, its #file lines, the exit status, the error's text)
            "a file outside the corpus root and the run directory": ("../outside.cs", None, 2, "normalises outside"),
            "a glob character": ("Re*po.cs", ["Re*po.cs"], 1, "glob"),
            "a run-directory file not in the manifest": ("../run/shadows/9.cs", None, 2, "not in the manifest"),
            "a .cs file with no #file line": ("Other.cs", [], 1, "no #file line"),
            "a view with no shadow": ("Views/Home/Other.cshtml", ["Views/Home/Other.cshtml"], 1, "no shadow"),
        }
        for what, (file, listed, status, why) in cases.items():
            with self.subTest(what):
                c = self.corpus([("receiver", file, "cmd", DB)],
                                {"Repo.cs": PROBE2, "Other.cs": PROBE2, "Re*po.cs": PROBE2, "Views/Home/Index.cshtml": VIEW,
                                 "Views/Home/Other.cshtml": VIEW})
                (c.d / "outside.cs").write_text(PROBE2)
                (c.shadows / "9.cs").write_text(SHADOW)
                c.write_tsv([("receiver", file, "cmd", DB)], ["Repo.cs"] + (listed or []))
                p = c.build()
                self.assertEqual((p.returncode, c.out.exists()), (status, False), p.stderr)
                self.assertIn(why, p.stderr)
        with self.subTest("a shadow path in the manifest"):
            c = self.corpus([("receiver", "../run/shadows/0.cs", "Model.Cmd", DB)])
            p, rules = self.rules(c)
            self.assertEqual({(r["metadata"]["overlay_file"], r["paths"]["include"][0]) for r in rules},
                             {("Views/Home/Index.cshtml", "/run/shadows/0.cs")})
        with self.subTest("a manifest shadow that is a symlink (security review LOW 8)"):
            c = self.corpus([("receiver", "../run/shadows/0.cs", "Model.Cmd", DB)])
            (c.shadows / "0.cs").rename(c.shadows / "real")
            os.symlink("real", c.shadows / "0.cs")
            p = c.build()
            self.assertEqual((p.returncode, c.out.exists()), (2, False), p.stderr)
            self.assertIn("shadow 0.cs is not a regular file (C81)", p.stderr)
        with self.subTest("a manifest that is not the TSV's"):
            c = self.corpus([("receiver", "Repo.cs", "cmd", DB)])
            c.manifest.write_text(MANIFEST + "span\t0.cs\t4\t1\t4\t2\tcode\n")
            p = c.build()
            self.assertEqual((p.returncode, c.out.exists()), (2, False), p.stderr)
            self.assertIn("is not --shadows-sha256", p.stderr)

    def test_CS_S56_no_fact_for_any_entry_and_a_rendering_that_does_not_reload_write_no_file(self):
        c = self.corpus([("receiver", "Repo.cs", "cmd", "System.IO.Stream")])      # a type no entry is of
        p = c.build()
        self.assertEqual((p.returncode, c.out.exists()), (1, False), p.stderr)
        self.assertIn("no overlay rules", p.stderr)
        c = self.corpus([("receiver", "Repo.cs", "cmd", DB)])
        sys.path.insert(0, str(ROOT / "build"))
        import overlay_csharp
        real = overlay_csharp.dump_rules
        err = io.StringIO()
        try:      # the dumper loses a rule: the backstop after rendering refuses the file
            overlay_csharp.dump_rules = lambda rules: real(rules[1:])
            with contextlib.redirect_stderr(err):
                self.assertEqual(overlay_csharp.main(["--tsv", str(c.tsv), "--root", str(c.root), "--surface", SURFACE,
                                                      "--map", str(c.map), "--shadows", str(c.manifest),
                                                      "--out", str(c.out)]), 1)
        finally:
            overlay_csharp.dump_rules = real
        self.assertIn("overlay_csharp: error: the overlay reloads to 1 rules, not 2 (C44)", err.getvalue())
        self.assertFalse(c.out.exists())
        self.assertEqual(list(c.d.glob(".overlay-*")), [])


MVC = "Microsoft.AspNetCore.Mvc"
MAPGET = "Microsoft.AspNetCore.Builder.EndpointRouteBuilderExtensions.MapGet"
# an indirect-base controller (C25: its base written as a project class) and a method-group Map* handler
HANDLERS = {
    "Ctl.cs": """\
using Microsoft.AspNetCore.Mvc;
public class MyBase : ControllerBase { }
public class Derived : MyBase
{
    public string Get(string q)
    {
        return System.IO.File.ReadAllText(q);
    }
}
""",
    "Api.cs": """\
public static class Api
{
    public static void Register(Microsoft.AspNetCore.Routing.IEndpointRouteBuilder app)
    {
        app.MapGet("/x", Handler);
    }
    static string Handler(string name)
    {
        return System.IO.File.ReadAllText(name);
    }
}
"""}
HANDLER_MAP = f"""lang: csharp
surface: {SURFACE}
entries:
  - {{api: {MVC}.ControllerBase, roles: [{{role: entrypoint, facet: http-handler}}, {{role: source, facet: http-request}}]}}
  - {{api: {MAPGET}, roles: [{{role: entrypoint, facet: http-handler}}, {{role: source, facet: http-request}}]}}
  - {{api: System.IO.File.ReadAllText, role: sink, facet: file-read, args: [0]}}
"""


class Handlers(unittest.TestCase):
    """S46b (C25, C31, C89): class and method facts give the handlers the map's forms cannot see"""

    def test_CS_S46b_an_indirect_base_controller_and_a_method_group_handler_anchor_with_the_map(self):
        c = Corpus(HANDLERS, [("class", "Ctl.cs", "Derived", f"{MVC}.ControllerBase"),
                              ("method", "Api.cs", "Handler", MAPGET)], manifest="")
        self.addCleanup(shutil.rmtree, c.d, True)
        c.map.write_text(HANDLER_MAP)
        p = c.build()
        self.assertEqual(p.returncode, 0, p.stderr)
        needs_engine(self)
        from tests.tools.test_feed import cs_rules
        _, rules = cs_rules(self, c.map)
        p, recs = c.feed(c.scan(self, [rules, c.out]))
        self.assertEqual(p.returncode, 0, p.stderr)
        got = sorted((x["where"]["file"], x["where"]["line"], x["labels"]["role"], x["labels"]["api"],
                      x["labels"]["origin"], x["where"]["function"], x["where"]["function_line"]) for x in recs)
        self.maxDiff = None
        self.assertEqual(got, [
            # the map's own extension form on the IEndpointRouteBuilder receiver: the registration (slice-6.md Limits)
            ("Api.cs", 5, "entrypoint", MAPGET, "map", "Api.Register", 3),
            ("Api.cs", 5, "source", MAPGET, "map", "Api.Register", 3),
            ("Api.cs", 7, "entrypoint", MAPGET, "overlay", "Api.Handler", 7),
            ("Api.cs", 7, "source", MAPGET, "overlay", "Api.Handler", 7),
            ("Api.cs", 9, "sink", "System.IO.File.ReadAllText", "map", "Api.Handler", 7),
            ("Ctl.cs", 5, "entrypoint", f"{MVC}.ControllerBase", "overlay", "Derived.Get", 5),
            ("Ctl.cs", 5, "source", f"{MVC}.ControllerBase", "overlay", "Derived.Get", 5),
            ("Ctl.cs", 7, "sink", "System.IO.File.ReadAllText", "map", "Derived.Get", 5)])


class Shadows(unittest.TestCase):
    """S89b (C42, C78, C88): the real tools/scan.sh, the shadows in a run directory beside the root"""

    def test_CS_S89b_map_and_overlay_points_on_a_shadow_map_to_the_view_and_a_path_outside_both_roots_exits_2(self):
        view = "@model M\n@{\n    Model.Cmd.ExecuteReader();\n    System.IO.File.ReadAllText(Model.P);\n}\n"
        shadow = SHADOW.replace("\n} }\n", "\n    System.IO.File.ReadAllText(Model.P);\n} }\n")
        lines = shadow.split("\n")
        manifest = (f"view\t0.cs\tViews/Home/Index.cshtml\t5\nspan\t0.cs\t1\t1\t1\t{len(lines[0]) + 1}\theader\n"
                    + "".join(f"span\t0.cs\t{n}\t1\t{n}\t{len(lines[n - 1]) + 1}\tcode\n" for n in (3, 4)))
        c = Corpus({"Views/Home/Index.cshtml": view, "Repo.cs": PROBE2},
                   [("receiver", "Views/Home/Index.cshtml", "Model.Cmd", DB)], manifest=manifest, shadows={"0.cs": shadow})
        self.addCleanup(shutil.rmtree, c.d, True)
        c.map.write_text(f"lang: csharp\nsurface: {SURFACE}\nentries:\n  - {{api: {DB}.ExecuteReader, role: sink, facet: sql}}\n"
                         "  - {api: System.IO.File.ReadAllText, role: sink, facet: file-read, args: [0]}\n")
        p = c.build()
        self.assertEqual(p.returncode, 0, p.stderr)
        needs_engine(self)
        from tests.tools.test_feed import cs_rules
        _, rules = cs_rules(self, c.map)
        scan = c.scan(self, [rules, c.out])
        self.assertIn(f"{c.root}/../run/shadows/0.cs", json.loads(scan.read_text())["paths"]["scanned"])
        p, recs = c.feed(scan)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(sorted((x["where"]["file"], x["where"]["line"], x["labels"]["origin"], x["where"]["function"])
                                for x in recs if x["where"]["file"].endswith(".cshtml")),
                         [("Views/Home/Index.cshtml", 3, "overlay", "Views_Home_Index.ExecuteAsync"),
                          ("Views/Home/Index.cshtml", 4, "map", "Views_Home_Index.ExecuteAsync")])
        (c.d / "other").mkdir()
        (c.d / "other" / "B.cs").write_text("public class B { public void F(string p) { System.IO.File.ReadAllText(p); } }\n")
        p, recs = c.feed(c.scan(self, [rules, c.out], ["../other/B.cs"]))
        self.assertEqual((p.returncode, recs), (2, []), p.stderr)
        self.assertIn("normalises outside the corpus root", p.stderr)


if __name__ == "__main__":
    unittest.main()
