"""
The Makefile's JS/TS wiring as the Go and Java recipes see it (js-map 03 Test
plan T47, C43, C91).

T47 runs `make -n` with the repository Makefile from a temporary directory that
holds a Go map, a Java map and a JS map (`lang: javascript`), and rules
directories for Go, Python, Java and JavaScript, so the selectors are checked
against a JS map and a `rules/javascript` without either being committed. The
printed recipes are read, never run.
"""
import base64, collections, fnmatch, json, os, pathlib, re, shlex, subprocess, sys, tempfile, time, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
# the nested make must not join an outer make's jobserver or inherit its flags
MAKE_ENV = {k: v for k, v in os.environ.items() if k not in ("MAKEFLAGS", "MFLAGS", "MAKELEVEL")}
RULE_DIRS = ("go", "go-ext-chi", "python", "java", "javascript", "javascript-ext-express", "php", "csharp")
JS_RULE_DIRS = ("javascript", "javascript-ext-express")
# php-map C111: the Go scan takes no PHP rules either (GO_RULES filters rules/php%)
PHP_RULE_DIRS = ("php",)
# csharp-map C74, S68: nor the C# ones (GO_RULES filters rules/csharp%)
CS_RULE_DIRS = ("csharp",)


def dry_run(target, cwd):
    """`make -n <target>` with the repository Makefile, cwd `cwd` -> stdout"""
    p = subprocess.run(["make", "-n", "-C", str(cwd), "-f", str(ROOT / "Makefile"), target],
                       env=MAKE_ENV, capture_output=True, text=True, timeout=120)
    if p.returncode != 0:
        raise AssertionError(f"make -n {target} exited {p.returncode}: {p.stderr}")
    return p.stdout


class MakefileSelectors(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = pathlib.Path(cls.tmp.name)
        (d / "maps").mkdir()
        (d / "maps/go.yaml").write_text("lang: go\nentries: []\n")
        (d / "maps/java.yaml").write_text("lang: java\nentries: []\n")
        (d / "maps/javascript.yaml").write_text("lang: javascript\nentries: []\n")
        (d / "maps/php.yaml").write_text("lang: php\nentries: []\n")
        (d / "maps/csharp.yaml").write_text("lang: csharp\nentries: []\n")
        for r in RULE_DIRS:
            (d / "rules" / r).mkdir(parents=True)
        # the recipes' prerequisite $(PY): present and newer than requirements.txt
        (d / "requirements.txt").write_text("")
        old = time.time() - 3600
        os.utime(d / "requirements.txt", (old, old))
        (d / ".venv/bin").mkdir(parents=True)
        (d / ".venv/bin/python").write_text("")
        cls.dir = d

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_JS_T47_regress_java_runs_only_the_java_map(self):
        out = dry_run("regress-java", self.dir)
        loops = re.findall(r"for m in ([^;]*); do", out)
        self.assertEqual(len(loops), 1, out)
        self.assertEqual(loops[0].split(), ["maps/java.yaml"])

    def test_JS_T47_regress_go_scans_every_rules_directory_but_javascript(self):
        out = dry_run("regress-go", self.dir)
        scans = re.findall(r"tools/scan\.sh (.*?)\)", out)
        self.assertEqual(len(scans), 1, out)
        args = shlex.split(scans[0])
        # target, then the rule sets, then the overlay
        self.assertEqual(args[0], "corpus/$c")
        self.assertEqual(args[-1], "scan-results/$c.overlay.yaml")
        self.assertEqual(sorted(args[1:-1]), sorted(f"rules/{r}" for r in RULE_DIRS if r not in JS_RULE_DIRS + PHP_RULE_DIRS + CS_RULE_DIRS))

    def test_EX_E43_no_go_scan_takes_the_express_rules(self):
        out = dry_run("regress", self.dir)
        scans = re.findall(r"tools/scan\.sh (.*?)\)", out)
        # regress-go's scan: its rule sets, then the Go overlay
        go = [s for s in scans if s.endswith(" scan-results/$c.overlay.yaml")]
        self.assertEqual(len(go), 1, scans)
        args = shlex.split(go[0])
        self.assertIn("rules/go", args)
        self.assertEqual([a for a in args if a.startswith("rules/javascript")], [], args)
        self.assertEqual([a for a in args if a.startswith("rules/php")], [], args)     # php-map C111
        self.assertEqual([a for a in args if a.startswith("rules/csharp")], [], args)  # csharp-map S68
        # regress-php's one scan (php-map C111): the PHP rules and its corpus's own overlays only,
        # never the Go overlay or the JavaScript rules
        php = [s for s in scans if "rules/php" in shlex.split(s)]
        self.assertEqual(len(php), 1, scans)
        args = shlex.split(php[0])
        self.assertEqual(args[1:], ["rules/php", "$d/*.overlay.yaml"], args)

    def test_CS_S68_regress_csharp_scans_its_rules_and_its_corpus_overlay_once(self):
        out = dry_run("regress", self.dir)
        scans = re.findall(r"tools/scan\.sh (.*?)\)", out)
        cs = [s for s in scans if "rules/csharp" in shlex.split(s)]
        self.assertEqual(len(cs), 1, scans)
        self.assertEqual(shlex.split(cs[0])[1:], ["rules/csharp", "$d/*.overlay.yaml"])
        self.assertEqual([s for s in scans if "rules/csharp" in s and s is not cs[0]], [])

    def test_JS_T47_java_test_runs_every_java_module_and_no_js_module(self):
        out = dry_run("java-test", ROOT)
        lines = [line for line in out.splitlines() if "unittest" in line]
        self.assertEqual(len(lines), 2, out)
        tests = ROOT / "tests/tools"
        first = shlex.split(lines[0])
        if "discover" in first:      # a glob: the modules it would pick up today
            pattern = first[first.index("-p") + 1]
            modules = {p.stem for p in tests.glob("test_*.py") if fnmatch.fnmatch(p.name, pattern)}
        else:
            modules = {a.removeprefix("tests.tools.") for a in first if a.startswith("tests.tools.")}
        self.assertEqual({m for m in modules if "javascript" in m or m == "test_jsmap"}, set())
        java = {p.stem for p in tests.glob("test_*java*.py") if "javascript" not in p.name}
        self.assertEqual(modules, java)



class ExpressLists(unittest.TestCase):
    """express-map slice 4: the per-map corpus lists and the oracle's surfaces (C26, C50, C54, C58)"""

    @classmethod
    def setUpClass(cls):
        cls.out = dry_run("regress-javascript", ROOT)

    def lists(self):
        return {m.group(1): m.group(2).split() for m in re.finditer(r'lst_([a-z_]+)="([^"]*)"', self.out)}

    def express_corpora(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import corpus
        return [c.name for c in corpus.load(ROOT / "corpus.yaml") if corpus.express_major(c.name) is not None
                and "javascript" in c.langs]

    def test_EX_E44_per_map_lists_the_union_and_by_origin(self):
        ex = self.express_corpora()
        self.assertGreater(len(ex), 0)
        lists = self.lists()
        self.assertEqual(sorted(lists), ["javascript", "javascript_ext_express"])
        self.assertEqual(lists["javascript_ext_express"], ex)
        self.assertEqual(lists["javascript"], ["pm2"] + ex)
        # the corpus loop and js-deps visit the union
        union = lists["javascript"] + [c for c in ex if c not in lists["javascript"]]
        self.assertEqual(re.findall(r'for c in ([^;]*); do \\\s*echo "== \$c"', self.out)[0].split(), union)
        deps = dry_run("js-deps", ROOT)
        self.assertEqual(re.findall(r"for c in ([^;]*); do", deps)[0].split(), union)
        # each corpus's recipe calls compose's by-origin, map-alone and with the overlay
        loop = self.out[self.out.index('echo "== $c"'):]
        self.assertIn('tools/compose.py "$d/poi.jsonl" source-sink --map-only --by-origin', loop)
        self.assertIn('tools/compose.py "$d/poi.jsonl" source-sink --by-origin', loop)
        # a map with an empty list is skipped, loudly
        self.assertIn('echo "$n skipped (empty corpus list)"', self.out)

    def test_EX_E44b_growthbooks_scan_gets_its_own_limit_and_every_other_corpus_scan_seconds(self):
        def limits(*overrides):
            """{corpus: the --seconds the recipe's scan line gives it}, from the printed recipe run in bash"""
            out = subprocess.run(["make", "-n", "-C", str(ROOT), "regress-javascript", *overrides],
                                 env=MAKE_ENV, capture_output=True, text=True, timeout=120)
            self.assertEqual(out.returncode, 0, out.stderr)
            out = out.stdout
            scan = re.search(r"tools/limit\.py --mem-mb \d+ --seconds (\$\([^)]*\)|\S+) -- tools/scan\.sh", out)
            self.assertIsNotNone(scan, "no scan line")
            self.assertNotRegex(scan.group(1), r"^\d+$", "the scan limit is one number for every corpus")
            defs = "".join(re.findall(r'(?<![\w$])(SCAN_SECONDS_[A-Za-z0-9_]+="[^"]*"; )', out))
            fn = re.search(r"(scan_limit\(\) \{.*?\}; )", out, re.S)
            self.assertIsNotNone(fn, "no scan_limit")
            got = {}
            for c in ["pm2"] + self.express_corpora():
                p = subprocess.run(["bash", "-c", f"set -euo pipefail; c={c}; {defs}{fn.group(1)}echo {scan.group(1)}"],
                                   capture_output=True, text=True, timeout=60)
                self.assertEqual(p.returncode, 0, p.stderr)
                got[c] = p.stdout.strip()
            return got

        self.assertEqual(limits(), {"pm2": "1800", "verdaccio": "1800", "growthbook": "3600"})
        self.assertEqual(limits("SCAN_SECONDS=1234"), {"pm2": "1234", "verdaccio": "1234", "growthbook": "3600"})
        self.assertEqual(limits("SCAN_SECONDS_growthbook=99"), {"pm2": "1800", "verdaccio": "1800", "growthbook": "99"})

    def test_EX_E45_the_oracle_gets_both_surfaces_and_the_major_from_corpus_py(self):
        # the recipe's own text, run for each corpus with `jsmap` printing its arguments
        major = re.search(r"(rc=0; e=\$\(.*?esac;)", self.out, re.S).group(1)
        oracle = re.search(r'jsmap (oracle .*?) > "\$d/oracle\.tsv\.tmp"', self.out, re.S).group(1)
        for c in ["pm2"] + self.express_corpora():
            with self.subTest(c):
                p = subprocess.run(["bash", "-c", f'set -euo pipefail; unset NODE_OPTIONS; c={c}; d=/nonexistent; p=""; '
                                    f'jsmap() {{ printf "%s\\n" "$@"; }}; {major} jsmap {oracle}'.replace("\\\n", " ")],
                                   cwd=ROOT, capture_output=True, text=True, timeout=120)
                self.assertEqual(p.returncode, 0, p.stderr)
                args = p.stdout.splitlines()
                surfaces = [args[i + 1] for i, a in enumerate(args) if a == "--surface"]
                if c == "pm2":
                    self.assertEqual(surfaces, ["coverage/javascript-api-surface.txt"])
                    self.assertNotIn("--express", args)
                else:
                    self.assertEqual(surfaces, ["coverage/javascript-api-surface.txt",
                                                "coverage/javascript-ext-express-api-surface.txt"])
                    sys.path.insert(0, str(ROOT / "tools"))
                    import corpus
                    self.assertEqual(args[args.index("--express") + 1], str(corpus.express_major(c)))


# ── slice 13: `make regress-javascript` on a fixture corpus (T48, T14b, T15e,
# T60b, T65b). The oracle, the anchor lister, the overlay builder, the engine,
# feed, recall, floor and compose all run for real; only the corpus, its
# corpus.yaml, its one-package lock and verified deps tree, and the scratch
# directory are the test's. JS_MAPS stays the committed seed map.

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, str(ROOT / "tools"))
import jsdeps  # noqa: E402
from test_jsmap import HAVE_NODE, HAVE_TOOL  # noqa: E402
from test_lang_javascript import ENGINE  # noqa: E402
from test_regress import errors, git  # noqa: E402

needs_all = unittest.skipUnless(HAVE_NODE and HAVE_TOOL and ENGINE,
                                "needs the pinned node, make js-tool and the pinned engine")
SCRATCH = ROOT / "scan-results"
INTEGRITY = "sha512-" + base64.b64encode(b"\1" * 64).decode()
LOCK = f"ms\t2.1.3\thttps://registry.npmjs.org/ms/-/ms-2.1.3.tgz\t{INTEGRITY}\n"

# a request handler whose `req` only the checker types (the createServer
# callback): the map alone reaches child_process.exec; the overlay `req.headers`
SERVER_JS = """\
const http = require('http');
const cp = require('child_process');
http.createServer((req, res) => {
  cp.exec(req.headers['x-cmd']);
  res.end();
}).listen(8080);
"""

# T48's two ways. handler.ts imports no `http`, so the map's `headers` rule
# (guarded by an import of its module) cannot fire there; the oracle types `req`
# through types.ts and prints a receiver fact, so the overlay reaches it.
# Sites (worked from the text, slice-13.md "T48's derivation"): types.ts none
# (type positions only); handler.ts:4 `child_process.exec call` (1 wanted site)
# and `http.IncomingMessage.headers read` (2 wanted sites: the seed entry has two
# labels). Map: exec only -> 1/3; +overlay: 3/3. source-sink: the map has no
# source in `handle` -> 0; with the overlay, headers (http-request) and exec -> 1.
TYPES_TS = "import * as http from 'http';\nexport type Req = http.IncomingMessage;\n"
HANDLER_TS = """\
import type { Req } from './types';
import { exec } from 'child_process';
export function handle(req: Req): void {
  exec(`${req.headers['x-cmd']}`);
}
"""


@needs_all
class RegressJavaScript(unittest.TestCase):

    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.tmp = pathlib.Path(self._td.name).resolve()
        self.name = f"tjs-{self._testMethodName[8:20].replace('_', '-').lower()}-{os.getpid()}"
        self.cdir, self.deps, self.locks = self.tmp / "corpus", self.tmp / "deps", self.tmp / "locks"
        self.scratch = self.tmp / "scratch"
        for d in (self.cdir, self.locks):
            d.mkdir(parents=True)
        lock = self.locks / f"{self.name}.lock"
        lock.write_text(LOCK)
        pkg = self.deps / self.name / "node_modules/ms"
        pkg.mkdir(parents=True)
        (pkg / "package.json").write_text('{"name": "ms", "version": "2.1.3"}\n')
        jsdeps._write_manifest(str(self.deps / self.name), jsdeps.parse_lock(str(lock)))

    def tearDown(self):
        for p in SCRATCH.glob(self.name + ".*"):
            p.unlink()
        self._td.cleanup()

    def corpus(self, files):
        r = self.cdir / self.name
        for rel, text in files.items():
            (r / rel).parent.mkdir(parents=True, exist_ok=True)
            (r / rel).write_text(text)
        git(r, "init", "--quiet")
        git(r, "add", "-A")
        git(r, "commit", "--quiet", "-m", "pin")
        self.config = self.tmp / "corpus.yaml"
        self.config.write_text(f'corpora:\n  - name: "{self.name}"\n'
                               f'    repo: "https://example.invalid/{self.name}"\n'
                               f'    commit: "{git(r, "rev-parse", "HEAD")}"\n'
                               f'    langs: ["javascript"]\n')

    def make(self, *overrides, env=None):
        # express-map C50, E32: the fixture corpus is the Node map's only; the Express map's
        # list is empty, so it is skipped (loudly)
        argv = ["make", "-C", str(ROOT), "regress-javascript", f"CORPUS_YAML={self.config}",
                f"CORPUS_DIR={self.cdir}", f"JS_CORPORA={self.name}", f"JS_CORPORA_javascript={self.name}",
                "JS_CORPORA_javascript-ext-express=", f"JS_DEPS={self.deps}",
                f"JS_LOCKS={self.locks}", f"JS_SCRATCH={self.scratch}", *overrides]
        base = {k: v for k, v in MAKE_ENV.items() if k != "NODE_OPTIONS"}
        return subprocess.run(argv, env=dict(base, **(env or {})), capture_output=True, text=True, timeout=900)

    def test_JS_T48_regress_wiring_prints_both_recalls_framework_floor_and_source_sink(self):
        self.corpus({"lib/types.ts": TYPES_TS, "lib/handler.ts": HANDLER_TS})
        r = self.make()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(errors(r.stderr), [], r.stderr)
        out = r.stdout.splitlines()
        self.assertEqual(len([l for l in out if l.startswith("    map      TOTAL ")]), 1, r.stdout)
        self.assertEqual(len([l for l in out if l.startswith("    +overlay TOTAL ")]), 1, r.stdout)
        self.assertEqual(len([l for l in out if re.fullmatch(r"    framework \d+/\d+ \([0-9.]+%\)", l)]), 1, r.stdout)
        self.assertEqual(len([l for l in out if l.endswith("lines covered: 0/0 (no markers in scope)")]), 2, r.stdout)
        self.assertEqual(len([l for l in out if re.fullmatch(r"  source-sink map \d+", l)]), 1, r.stdout)
        self.assertEqual(len([l for l in out if re.fullmatch(r"  source-sink \+overlay \d+", l)]), 1, r.stdout)
        self.assertIn("  overlay out-of-scope: 0", out)
        # the values, not only the shape: the map alone and with the overlay differ
        (ta,) = [l for l in out if l.startswith("    map      TOTAL ")]
        (tb,) = [l for l in out if l.startswith("    +overlay TOTAL ")]
        self.assertTrue(ta.startswith("    map      TOTAL oracle sites 3, found 1 -> recall 33.3%; points 1, "
                                      "over-match 0 -> precision 100.0%;"), ta)
        self.assertTrue(tb.startswith("    +overlay TOTAL oracle sites 3, found 3 -> recall 100.0%; points 5, "
                                      "over-match 0 -> precision 100.0%;"), tb)
        self.assertIn("    framework 0/0 (0.0%)", out)
        self.assertIn("  source-sink map 0", out)
        self.assertIn("  source-sink +overlay 1", out)
        self.assertNotIn("lib/handler.ts:3:1 handle", out)         # the map's list is empty
        d = self.scratch / self.name
        # the +overlay list is JSON, so each point keeps its origin (security review MINOR)
        (fn,) = [json.loads(l) for l in (d / "source-sink-overlay.jsonl").read_text().splitlines()]
        self.assertEqual((fn["file"], fn["function"], fn["function_line"], fn["function_column"]),
                         ("lib/handler.ts", "handle", 3, 1))
        self.assertEqual(sorted((p["api"], p["origin"]) for p in fn["points"]),
                         [("child_process.exec", "map"), ("http.IncomingMessage.headers", "overlay")])
        self.assertEqual(sorted(p.name for p in d.iterdir() if p.name.endswith((".tsv", ".yaml", ".jsonl"))),
                         ["anchors.tsv", "javascript.overlay.yaml", "oracle.tsv", "poi.jsonl", "refused.tsv",
                          "source-sink-overlay.jsonl"])

    def test_EX_E32_an_empty_express_list_skips_the_express_map_loudly(self):
        self.corpus({"lib/types.ts": TYPES_TS, "lib/handler.ts": HANDLER_TS})
        r = self.make()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        out = r.stdout.splitlines()
        self.assertEqual([l for l in out if "skipped (" in l], ["javascript-ext-express skipped (empty corpus list)"])
        self.assertEqual([l for l in out if re.fullmatch(r"  \S+", l) and not l.startswith("  scan")],
                         ["  javascript"], r.stdout)
        self.assertEqual(len([l for l in out if l.startswith("    map      TOTAL ")]), 1, r.stdout)
        self.assertFalse((self.scratch / self.name / "javascript-ext-express.overlay.yaml").exists())
        # by origin: the one source-sink function is the Node map's, with its overlay
        self.assertIn("  by-origin map total 0", out)
        self.assertIn("  by-origin +overlay javascript 1", out)
        self.assertIn("  by-origin +overlay total 1", out)

    def test_JS_T48_a_deps_file_renamed_during_the_run_trips_the_digest_trap(self):
        self.corpus({"lib/server.js": SERVER_JS})
        pkg = self.deps / self.name / "node_modules/ms"
        engine = self.tmp / "opengrep"
        engine.write_text(f"#!/bin/sh\nmv '{pkg}/package.json' '{pkg}/renamed.json' 2>/dev/null\nexec '{ENGINE}' \"$@\"\n")
        engine.chmod(0o755)
        r = self.make(env={"OPENGREP_BIN": str(engine)})
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(errors(r.stderr)[-1:], [f"error: {self.deps} changed during regress-javascript"], r.stderr)


    def test_JS_T14b_an_oracle_over_its_limit_renames_nothing_and_prints_no_total(self):
        self.corpus({"lib/server.js": SERVER_JS})
        r = self.make("ORACLE_SECONDS=0.05")
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(errors(r.stderr)[-1:], [f"error: {self.name}: oracle failed"], r.stderr)
        self.assertNotIn("TOTAL", r.stdout)
        d = self.scratch / self.name
        self.assertEqual(sorted(p.name for p in d.iterdir() if "oracle" in p.name or "overlay" in p.name), [])

    def test_JS_T15e_a_node_options_preload_in_the_parent_never_runs(self):
        self.corpus({"lib/server.js": SERVER_JS})
        marker = self.tmp / "preload-ran"
        canary = self.tmp / "canary.js"
        canary.write_text(f"require('fs').writeFileSync({str(marker)!r}, 'x');\n")
        r = self.make(env={"NODE_OPTIONS": f"--require={canary}"})
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertFalse(marker.exists())
        self.assertEqual(len([l for l in r.stdout.splitlines() if l.startswith("    map      TOTAL ")]), 1, r.stdout)

    def test_JS_T60b_an_error_file_fails_the_run_with_no_total(self):
        self.corpus({"lib/server.js": SERVER_JS, "lib/broken.js": "function (\n"})
        r = self.make()
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(errors(r.stderr)[-1:], [f"error: {self.name}: error-file failed (1 files)"], r.stderr)
        self.assertNotIn("TOTAL", r.stdout)
        self.assertNotIn("source-sink", r.stdout)

    def test_JS_T65b_a_semantic_file_alone_never_fails_the_run(self):
        # a plain-JS file with only a semantic diagnostic (C64): counted, kept, not fatal
        self.corpus({"lib/server.js": SERVER_JS, "lib/sem.js": "const n = 1;\nn.notAMember();\n"})
        r = self.make()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        (t,) = [l for l in r.stdout.splitlines() if l.startswith("    map      TOTAL ")]
        self.assertIn(" error-file=0 semantic-file=2 ", t)


# ── express-map slice 6: `make feasibility-express` (E48; C27 (5), C38, C66, C78 (6)).
# Two fixture Express corpora go through the real `make regress-javascript`, whose
# outputs feasibility-express reuses; then the probe map (the committed
# docs/plans/express-map/evidence/probe-map.yaml) is generated, overlaid, scanned and
# scored on both. Corpus A is the C9 corpus: one file per path of the 65 C9 rows,
# each row's Node member used at its row's line on a parameter annotated with
# Express's own `Request`/`Response` (shape `typed`); the four rows verdaccio's
# overlay misses today (slice-6.md) are written as verdaccio writes them, `req.url = …`,
# which no source rule matches. Corpus B mixes the claimed shapes with an alias.
#
# Expected values, worked from the text:
# A: 53 Express site lines, all `typed` (url 16 reads + 4 writes, headers 12, method 4,
#    `req.on` 1 call + 1 event:data, end 9, setHeader 6) -> share 53/53. The probe maps
#    every C9 row's inherited row with the Node parent's labels, so its wanted sites are
#    the 65 label rows; read and call forms reach all but the 4 writes -> claimed
#    map-alone 61/65, +overlay 61/65; c9 overlay 61/65, claimed-map 61/65, 4 remaining.
# B: app.get (maker), res.status (inline-route), .json on it (chain), req.params
#    (inline-route), res.send (typed), req.body through `type Req = Request` (alias)
#    -> share 5/6; the probe maps all six, the map alone reaches the five claimed ones
#    -> 5/5; the overlay adds req.body -> 6/6.
C9_ROWS = ROOT / "docs/plans/express-map/evidence/c9-rows.tsv"
C9_WRITES = {("packages/middleware/src/middlewares/log.ts", 66),
             ("packages/middleware/src/middlewares/make-url-relative.ts", 38),
             ("packages/middleware/src/middlewares/web/render-web.ts", 38),
             ("packages/server/express/src/server.ts", 95)}
C9_USE = {"http.IncomingMessage.url": "void req.url;", "http.IncomingMessage.headers": "void req.headers;",
          "http.IncomingMessage.method": "void req.method;",
          "http.IncomingMessage.event:data": "req.on('data', () => undefined);",
          "http.ServerResponse.end": "res.end();", "http.ServerResponse.setHeader": "res.setHeader('a', 'b');"}
APP_B_TS = """\
import express from 'express';
import type { Request, Response } from 'express';
type Req = Request;
const app = express();
app.get('/a', (req, res) => {
  res.status(200).json(req.params);
});
export function h(req: Req, res: Response): void {
  res.send(req.body);
}
"""
EX_LOCK = (f"express\t5.1.0\thttps://registry.npmjs.org/express/-/express-5.1.0.tgz\t{INTEGRITY}\n"
           + LOCK)


def c9_files():
    """{path: TypeScript text} holding, at each C9 row's line, a use of its Node member"""
    lines = collections.defaultdict(dict)
    for row in C9_ROWS.read_text().splitlines():
        if row.startswith("#"):
            continue
        sid, _, _, f, ln = row.split("\t")
        use = "req.url = '/x';" if (f, int(ln)) in C9_WRITES else C9_USE[sid]
        mine = lines[f].setdefault(int(ln), [])
        if use not in mine:                     # two labels of one site are one use
            mine.append(use)
    out = {}
    for f, at in lines.items():
        body = ["import type { Request, Response } from 'express';",
                "export function h(req: Request, res: Response): void {"]
        body += [" ".join(at.get(n, [])) for n in range(3, max(at) + 1)]
        out[f] = "\n".join(body + ["}"]) + "\n"
    return out


@needs_all
class FeasibilityExpress(unittest.TestCase):

    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.tmp = pathlib.Path(self._td.name).resolve()
        self.name = f"tex-e48-{os.getpid()}"
        self.a, self.b = f"{self.name}-a", f"{self.name}-b"
        self.cdir, self.deps, self.locks = self.tmp / "corpus", self.tmp / "deps", self.tmp / "locks"
        for d in (self.cdir, self.locks):
            d.mkdir(parents=True)
        entries = []
        for c, files in ((self.a, c9_files()), (self.b, {"src/app.ts": APP_B_TS})):
            lock = self.locks / f"{c}.lock"
            lock.write_text(EX_LOCK)
            for pkg, ver in (("ms", "2.1.3"), ("express", "5.1.0")):
                p = self.deps / c / "node_modules" / pkg
                p.mkdir(parents=True)
                (p / "package.json").write_text(f'{{"name": "{pkg}", "version": "{ver}"}}\n')
            jsdeps._write_manifest(str(self.deps / c), jsdeps.parse_lock(str(lock)))
            r = self.cdir / c
            for rel, text in files.items():
                (r / rel).parent.mkdir(parents=True, exist_ok=True)
                (r / rel).write_text(text)
            git(r, "init", "--quiet")
            git(r, "add", "-A")
            git(r, "commit", "--quiet", "-m", "pin")
            entries.append(f'  - name: "{c}"\n    repo: "https://example.invalid/{c}"\n'
                           f'    commit: "{git(r, "rev-parse", "HEAD")}"\n    langs: ["javascript"]\n    express: 5\n')
        self.config = self.tmp / "corpus.yaml"
        self.config.write_text("corpora:\n" + "".join(entries))

    def tearDown(self):
        for p in SCRATCH.glob(self.name + "-*"):
            if p.is_file():
                p.unlink()
        self._td.cleanup()

    def make(self, target):
        # A is in both maps' lists and is the C9 corpus; B is the Express map's only
        argv = ["make", "-C", str(ROOT), target, f"CORPUS_YAML={self.config}", f"CORPUS_DIR={self.cdir}",
                f"JS_CORPORA={self.a} {self.b}", f"JS_CORPORA_javascript={self.a}",
                f"JS_CORPORA_javascript-ext-express={self.a} {self.b}", f"EX_C9_CORPUS={self.a}",
                f"JS_DEPS={self.deps}", f"JS_LOCKS={self.locks}", f"JS_SCRATCH={self.tmp / 'regress'}",
                f"EX_FEAS_SCRATCH={self.tmp / 'feasibility'}"]
        env = {k: v for k, v in MAKE_ENV.items() if k != "NODE_OPTIONS"}
        return subprocess.run(argv, env=env, capture_output=True, text=True, timeout=1800)

    def test_EX_E48_feasibility_prints_the_shares_the_probe_scores_and_the_c9_remaining_lines(self):
        r = self.make("regress-javascript")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        r = self.make("feasibility-express")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertEqual(errors(r.stderr), [], r.stderr)
        a, b = self.a, self.b
        self.assertEqual([l for l in r.stdout.splitlines() if l.startswith("feasibility ")], [
            f"feasibility {a} claimed-shape share 53/53 (100.0%)",
            f"feasibility {a} probe claimed map-alone 61/65 (93.8%)",
            f"feasibility {a} +overlay 61/65 (93.8%)",
            f"feasibility {b} claimed-shape share 5/6 (83.3%)",
            f"feasibility {b} probe claimed map-alone 5/5 (100.0%)",
            f"feasibility {b} +overlay 6/6 (100.0%)",
            "feasibility c9 overlay 61/65",
            "feasibility c9 claimed-map 61/65",
            "feasibility c9 remaining http.IncomingMessage.url packages/middleware/src/middlewares/log.ts:66 shape=typed",
            "feasibility c9 remaining http.IncomingMessage.url "
            "packages/middleware/src/middlewares/make-url-relative.ts:38 shape=typed",
            "feasibility c9 remaining http.IncomingMessage.url "
            "packages/middleware/src/middlewares/web/render-web.ts:38 shape=typed",
            "feasibility c9 remaining http.IncomingMessage.url packages/server/express/src/server.ts:95 shape=typed",
        ], r.stdout)


if __name__ == "__main__":
    unittest.main()
