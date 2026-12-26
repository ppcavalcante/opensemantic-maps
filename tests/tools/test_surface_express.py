"""
build/surface_express.py (express-map 03 Test plan E14, E15, E15b, E15c).

E14, E15, E15b and E15c's merge, header and supplement checks replace the node
process boundary (`surface_express.run_node`) with the canned runs in
tests/javascript/oracle/express/surface-runs/ (see its README.md); their expected
surface is written out by hand from those files, C2, C28, C53 and C67. The
launcher check runs the real `run_node` with a stand-in node that would leave a
marker, so it needs neither the pinned node nor the tool package.
"""
import hashlib, io, os, pathlib, shutil, stat, sys, tempfile, unittest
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
import surface_express  # noqa: E402
from common import load_surface  # noqa: E402

CANNED = ROOT / "tests/javascript/oracle/express/surface-runs"
CALLBACK = "callback=1+:2=express.Request,express.Response/3=express.Request,express.Response,express.NextFunction"


def canned(overrides=None, calls=None):
    """a run_node stub: `--version` -> v26.7.0, `surface --express N` -> N.txt;
    `overrides` maps "4"/"5" to (exit code, stdout); `calls` collects every argv"""
    overrides = overrides or {}

    def run(node, *args):
        if calls is not None:
            calls.append(args)
        if args == ("--version",):
            return 0, "v26.7.0\n"
        key = args[args.index("--express") + 1]
        if key in overrides:
            return overrides[key]
        return 0, (CANNED / f"{key}.txt").read_text()
    return run


class Build:
    """the builder on the canned runs, writing <tmp>/surface.txt beside a copy of the base"""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = pathlib.Path(tmp.name)
        shutil.copy(CANNED / "base.txt", self.dir / "base.txt")
        shutil.copy(CANNED / "supplement.txt", self.dir / "supplement.txt")
        self.out = self.dir / "surface.txt"

    def build(self, stub=None, supplement=None):
        """-> (exit code, the output's text or None, stderr)"""
        argv = ["--tool", "tools/oracle/javascript", "--node", "/nonexistent/node", "--base", str(self.dir / "base.txt"),
                "--supplement", str(supplement or self.dir / "supplement.txt"), "--out", str(self.out)]
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(surface_express, "run_node", stub or canned()), redirect_stdout(out), redirect_stderr(err):
            code = surface_express.main(argv)
        return code, (self.out.read_text() if self.out.exists() else None), err.getvalue()


class Merge(Build, unittest.TestCase):

    def test_EX_E14_majors_merged_with_since_and_removed_and_rebuilt_byte_identical(self):
        code, text, err = self.build()
        self.assertEqual(code, 0, err)
        base_sha = hashlib.sha256((self.dir / "base.txt").read_bytes()).hexdigest()
        self.assertEqual(text, "".join(line + "\n" for line in [
            surface_express.TITLE,
            "# node-runtime: v26.7.0",
            "# typings: express4 " + "4" * 64,
            "# typings: express5 " + "5" * 64,
            f"# base: base.txt {base_sha}",
            "# split: module",
            "# package express express",
            "# symbol\tkind\tsince\tdeprecated\tdetail",
            "express.Application\tinterface\texpress4\t-\tbases=events.EventEmitter,express.IRouter;callable",
            "express.Application.del\tmethod\texpress4\t-\tremoved=express5;source=supplement",
            f"express.Application.get\tproperty\texpress4\t-\ttype=express.IRouterMatcher;{CALLBACK};callable",
            "express.Application.router\tproperty\texpress4\t-\ttype=express.Router;callable",
            "express.Handler\tinterface\texpress4\t-\tbases=express.RequestHandler",
            "express.ParamsFlatDictionary\tinterface\texpress5\t-\t-",
            "express.Request\tinterface\texpress4\t-\tbases=http.IncomingMessage",
            "express.Request.body\tproperty\texpress4\t-\t-",
            "express.Request.event:data\tevent\texpress4\t-\tinherited",
            "express.Request.host\tproperty\texpress4\texpress4\t-",
            "express.Request.param\tmethod\texpress4\texpress4\tremoved=express5",
            "express.Request.url\tproperty\texpress4\t-\tinherited",
            "express.Route\tclass\texpress4\t-\tsource=supplement",
            "express.bodyParser\tvariable\texpress4\t-\tremoved=express5;source=supplement",
            "express.logger\tvariable\texpress4\t-\tremoved=express5;source=supplement",
            "express.query\tfunction\texpress4\t-\tremoved=express5;returns=express.Handler",
        ]))
        # the two facts that differ between the majors are named on stderr
        self.assertIn("express.Application.router", err)
        self.assertIn("express.Request.host", err)
        # property: a rebuild, and a rebuild from runs listing their rows in another order, are byte-identical
        self.assertEqual(self.build()[1], text)
        shuffled = {}
        for n in ("4", "5"):
            head, *body = (CANNED / f"{n}.txt").read_text().splitlines(True)
            pkgs = [line for line in body if line.startswith("#package")]
            shuffled[n] = (0, head + "".join(pkgs) + "".join(reversed([x for x in body if x not in pkgs])))
        self.assertEqual(self.build(stub=canned(shuffled))[1], text)

    def test_EX_E14_a_kind_bases_or_callback_that_differs_between_majors_refuses(self):
        for old, new in (("express.Handler\tinterface\texpress\t", "express.Handler\tvariable\texpress\t"),
                         ("bases=http.IncomingMessage", "bases=http.ServerResponse"),
                         ("callback=1+:2=", "callback=0+:2=")):
            five = (CANNED / "5.txt").read_text()
            self.assertIn(old, five)
            self.out.write_text("unchanged\n")
            code, text, err = self.build(stub=canned({"5": (0, five.replace(old, new, 1))}))
            self.assertEqual((code, text), (3, "unchanged\n"), (old, err))

    def test_EX_E14_only_the_listed_ids_may_differ_and_only_as_listed(self):
        # C87: express.Application.router and express.Request.host, with their per-major facts
        self.assertEqual(surface_express.MERGED, {
            "express.Application.router": ("-", "type=express.Router;callable"),
            "express.Request.host": ("deprecated", "-")})
        five = (CANNED / "5.txt").read_text()
        for old, new in (("express.Request.body\tproperty\texpress\t-", "express.Request.body\tproperty\texpress\tcallable"),
                         ("express.Application.router\tproperty\texpress\ttype=express.Router;callable",
                          "express.Application.router\tproperty\texpress\ttype=express.Router"),
                         ("express.Request.host\tproperty\texpress\t-", "express.Request.host\tproperty\texpress\tdeprecated")):
            self.assertIn(old, five)
            self.out.write_text("unchanged\n")
            code, text, err = self.build(stub=canned({"5": (0, five.replace(old, new, 1))}))
            self.assertEqual((code, text), (3, "unchanged\n"), (new, err))


class Supplement(Build, unittest.TestCase):

    def test_EX_E15_a_supplement_hash_other_than_the_pinned_constant_refuses(self):
        self.assertEqual(surface_express.SOURCES, {
            "express@4.22.3/lib/express.js": "2f25585c03c3050779c8f5f00597f8653f4fb8a97448ef8ef8cb21e65ba4d15d",
            "express@4.22.3/lib/application.js": "5901b32f609ba349351bf7406dbdc0c4c57b77ce6f7215ea67ccca5ac2a28e88",
            "express@5.3.0/lib/express.js": "4f35e8273a5e78c35e778d14e4a8c80a81ca3e1fc8047dc87d2077b860404572"})
        sup = self.dir / "supplement.txt"
        text0 = (CANNED / "supplement.txt").read_text()
        for good, bad in (("2f25585c", "0f25585c"), ("5901b32f", "0901b32f"), ("4f35e827", "0f35e827")):
            sup.write_text(text0.replace(good, bad, 1))
            self.out.write_text("unchanged\n")
            code, text, err = self.build()
            self.assertEqual((code, text), (3, "unchanged\n"), (bad, err))
            self.assertIn("sha256", err)
        for key in surface_express.SOURCES:              # a source line missing
            sup.write_text("".join(x for x in text0.splitlines(True) if f"source {key} " not in x))
            self.assertEqual(self.build()[:2], (3, "unchanged\n"), key)
        # a row naming a source the file does not record, or none
        sup.write_text(text0 + "express.foo\tvariable\texpress@4.22.3/lib/router.js\n")
        self.assertEqual(self.build()[:2], (3, "unchanged\n"))

    def test_EX_E15b_a_supplement_id_off_the_grammar_or_a_typings_id_refuses(self):
        src = "\texpress@4.22.3/lib/express.js\n"
        for line in ("express.foo bar\n", "express.query\tfunction" + src, "express.Request.body\tproperty" + src,
                     "express\tvariable" + src, "http.x\tvariable" + src, "express.y\tbogus" + src,
                     "express.bodyParser\tvariable" + src, "express.y\tvariable\n"):
            sup = self.dir / "supplement.txt"
            sup.write_text((CANNED / "supplement.txt").read_text() + line)
            self.out.write_text("unchanged\n")
            code, text, err = self.build()
            self.assertEqual((code, text), (3, "unchanged\n"), (line, err))

    def test_EX_E15c_headers_and_supplement_rows(self):
        code, text, err = self.build()
        self.assertEqual(code, 0, err)
        head = [line for line in text.splitlines() if line.startswith("#")]
        base_head = [line for line in (CANNED / "base.txt").read_text().splitlines() if line.startswith("# node-runtime: ")]
        self.assertEqual([h for h in head if h.startswith("# node-runtime: ")], base_head)
        self.assertLess(head.index("# split: module"), head.index("# package express express"))
        s = load_surface(self.out)
        self.assertEqual((s["express.Request.body"].pkg, s["express.Request.body"].name), ("express", "Request.body"))
        sup = [i for i, sym in s.items() if "source=supplement" in sym.detail]
        self.assertEqual(sup, ["express.Application.del", "express.Route", "express.bodyParser", "express.logger"])
        self.assertEqual((s["express.Application.del"].since, s["express.Application.del"].detail),
                         ("express4", "removed=express5;source=supplement"))
        self.assertEqual((s["express.Route"].since, s["express.Route"].detail), ("express4", "source=supplement"))
        for i in sup:
            self.assertFalse({"bases", "callback", "returns", "type"} & {f.split("=")[0] for f in s[i].detail.split(";")}, i)

    def test_EX_E15c_the_launcher_refuses_node_options_before_running_node(self):
        node = self.dir / "node"
        marker = self.dir / "ran"
        node.write_text(f"#!/bin/sh\ntouch {marker}\necho v26.7.0\n")
        node.chmod(node.stat().st_mode | stat.S_IXUSR)
        argv = ["--tool", "tools/oracle/javascript", "--node", str(node), "--base", str(self.dir / "base.txt"),
                "--supplement", str(self.dir / "supplement.txt"), "--out", str(self.out)]
        for k, v in (("NODE_OPTIONS", "--no-warnings"), ("NODE_PATH", "/x"), ("npm_config_registry", "x")):
            with mock.patch.dict(os.environ, {k: v}), redirect_stderr(io.StringIO()) as err:
                code = surface_express.main(argv)
            self.assertEqual(code, 3, err.getvalue())
            self.assertIn(k, err.getvalue())
            self.assertFalse(marker.exists(), k)
            self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
