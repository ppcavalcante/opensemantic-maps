"""
docs/plans/js-map/evidence/feasibility-js.py, the js-map slice 6 measurement
(03 Test plan T15d, T50; 02 C20, C37, C38; 03 C64, C66, D17), round 2's
deciding ceiling (T80, T81, C99 (4)) and round 3's overlay (T96, T96b; C109,
C111 (4), (7), (8)).

Each test builds two small corpora as committed git repositories with their
own corpus.yaml, deps and paths directories under a scratch directory, and
runs the script on them through its command line, as the witness runs it on
pm2 and verdaccio. The expected numbers below were worked out by hand from the
fixture text and the oracle's sites on it (each listed beside the fixture),
not by the script's arithmetic. The tests skip when the pinned node, the tool
package or the engine is absent; JS_REQUIRED=1 (make js-test) makes their
absence an error.
"""
import functools, os, pathlib, re, shutil, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "docs/plans/js-map/evidence/feasibility-js.py"
SCRATCH = ROOT / "scan-results" / f"test-feasibility-javascript-{os.getpid()}"   # one per run: no run removes another's
PY = str(ROOT / ".venv/bin/python") if (ROOT / ".venv/bin/python").exists() else sys.executable
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_jsmap import HAVE_NODE, HAVE_TOOL, NODE  # noqa: E402
from test_lang_javascript import ENGINE  # noqa: E402

needs_all = unittest.skipUnless(HAVE_NODE and HAVE_TOOL and ENGINE,
                                "needs the pinned node, make js-tool and the pinned engine")

GIT_ENV = dict(os.environ, GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid")
GIT_ENV.pop("NODE_OPTIONS", None)

# a.js, the whole of corpus `feasibility-good` and a quarter of `feasibility-mixed`.
# Oracle sites: globalThis.require call 1; fs.readFileSync call 3;
# globalThis.JSON.parse call 4. Line 4's `JSON` only qualifies JSON.parse, a
# surface id: no site, one `#count qualifier-read` (C99 (2)(d), C101), in no
# denominator. Each site is reached by one precise rule form (the global
# `require(...)`, the CommonJS alias `$M.readFileSync(...)`, `JSON.parse(...)`),
# so all three are admitted; JSON.parse is a language built-in.
A_JS = "const fs = require('fs');\nfunction f(p) {\n  fs.readFileSync(p);\n  return JSON.parse(p);\n}\n"
# b.js. Sites: globalThis.require call 1; http.createServer call 3 (admitted,
# `$M.createServer(...)`); http.ServerResponse.end call 4, an inherited member
# whose declaring module (stream) is not imported. Its only results come from
# the import-guarded `$X.end(...)`, which also fires on the project object's
# four `o.end()`: 1 of 5 results on a site, 20% < 80%, so the pair is dropped
# and the site not credited.
B_JS = ("const http = require('http');\nconst o = { end() {} };\nhttp.createServer(h); function h("
        "/** @type {http.IncomingMessage} */ req, /** @type {http.ServerResponse} */ res) {\n"
        "  res.end();\n}\no.end();\no.end();\no.end();\no.end();\n")
# c.ts. Site: http.IncomingMessage.headers read 3, marked #framework (its
# receiver's type comes from the fakeexp package, C38). No file import gives a
# producer of IncomingMessage and nothing names its type: no result, a miss.
C_TS = "import { handler } from 'fakeexp';\nhandler((req, res) => {\n  const h = req.headers;\n});\n"
# d.js. Sites: globalThis.require call 1; fs.createWriteStream call 2 (admitted);
# fs.WriteStream.write call 2, inherited from stream.Writable with stream not
# imported, admitted through the ctor shape `fs.createWriteStream(...).write(...)`
# (1 of 1); its import form is not written (C122, C129).
# Line 3 is a semantic diagnostic under checkJs: d.js is the one semantic file.
D_JS = "const fs = require('fs');\nfs.createWriteStream('p').write('y');\n(1).foo;\n"
FAKEEXP = ('/// <reference types="node" />\nimport { IncomingMessage, ServerResponse } from "http";\n'
           "export interface Request extends IncomingMessage { params: any }\n"
           "export interface Response extends ServerResponse {}\n"
           "export function handler(cb: (req: Request, res: Response) => void): void;\n"
           "export interface Bag extends Array<string> {}\n"
           "export function bag(): Bag;\n")
# m.mjs, corpus `feasibility-deciding` (T80; C99 (4), C102). An ES module by its
# extension (the engine skips .mts). Sites, each with its status from the rule
# forms of build/lang/javascript.py:
#   7  globalThis.Error.captureStackTrace call: the global form `Error.captureStackTrace(...)`,
#      1 of 1 result on a site, admitted; @types/node declares it, so no built-in.
#      Its `Error` only qualifies it: no site, one `#count qualifier-read`, in no denominator
#   8  globalThis.ImportMeta.dirname read: the `import.meta` form, admitted; @types/node, no built-in
#   9  globalThis.Array.push call, #framework (Bag, its receiver's type, is fakeexp's):
#      no form reaches a call on bag()'s result, no result; a built-in
#   10 http.IncomingMessage.headers read, #framework, no result (as c.ts in T50)
#   11 globalThis.Error.message read (e is an Error by its JSDoc): the typed form needs a
#      TypeScript annotation and the receiver form an assert, repl, quic or test import:
#      no result; a built-in
M_MJS = ("import { handler, bag } from 'fakeexp';\n/**\n * @param {Error} e\n * @param {object} o\n */\n"
         "export function f(e, o) {\n  Error.captureStackTrace(o);\n  const d = import.meta.dirname;\n"
         "  bag().push('x');\n  handler((req, res) => { const h = req.headers; });\n  return e.message;\n}\n")
# e.js. Sites: globalThis.require call 1; fs.readFileSync call 2-5; all admitted (the
# global `require(...)` and the CommonJS alias `$M.readFileSync(...)`, every result on a site)
E_JS = "const fs = require('fs');\n" + "".join(f"fs.readFileSync('{c}');\n" for c in "abcd")


# Round 3 (C109, C111 (4), (7), (8)(e)): the overlay is built from the run's own
# `#fact` lines over every non-built-in surface id, and scanned with the map rules.
# An overlay result is credited to at most one unused oracle site of its id on a
# line it spans, in its rule's overlay_file; the expected numbers below count
# results and sites by hand from the fixture text.
#
# T96b, corpus `feasibility-overlay-scope`.
# src/x/b.js is B_JS with line 4 calling `res.end()` twice. Sites: globalThis.require
# call 1, http.createServer call 3 (both admitted by the map, as in T50),
# http.ServerResponse.end call 4, one site for the line. The map's import-guarded
# `$X.end(...)` gives one result for line 4 (deduplicated by line span) and four on
# `o.end()`: 1 of 5 on a site, 20% < 80%, dropped, so the map alone admits 2 of the 3
# deciding sites. The oracle's `res` fact (http.ServerResponse first) gives one
# overlay rule for `end` scoped to src/x/b.js: two results on line 4, one credited,
# the other a surplus with no site of another id on the line (`no site`).
X_B_JS = B_JS.replace("  res.end();\n", "  res.end(); res.end();\n")
# src/deep/src/x/b.js: a project object named `res`, so no fact and no site; its path
# ends in `src/x/b.js`, which the `paths:` include matches by suffix (C111 (8)(d)), so
# the src/x/b.js rule fires on line 2: one result outside its overlay_file, dropped
# and counted, never credited
DEEP_B_JS = "const res = { end() {} };\nres.end();\n"
OVERLAY_SCOPE = {"src/x/b.js": X_B_JS, "src/deep/src/x/b.js": DEEP_B_JS}

# T96, corpus `feasibility-bar-pass`: deciding ceiling with overlay 9/10, overlay
# precision 19/20.
#   b.js (B_JS): 3 deciding sites; the map admits require and createServer, and the
#     `res` fact's overlay result on line 4 is credited to http.ServerResponse.end
#     (T96b): 3 admitted, 1 overlay result, credited.
#   e.js: require and five `fs.readFileSync` calls, 6 deciding sites, all admitted
#     by the map (as T80's e.js); `fs` is a Node module binding, so no fact.
#   f.js: `mk().end()` on line 3, an http.ServerResponse.end site by mk's JSDoc type.
#     The JSDoc `import('http')` is a comment to the engine, so the import-guarded
#     `$X.end(...)` does not fire, no other form reaches it, and a call result has no
#     name for a fact: 1 deciding site, not admitted.
#   g.ts: lines 3-19, 17 `const hN = req.headers;`, each a #framework
#     http.IncomingMessage.headers read site (as c.ts in T50, out of the deciding set)
#     and one overlay result from the `req` fact, credited; line 20 reads it twice,
#     one site: one credited, one a surplus, with no other site on the line.
# Deciding: 3 + 6 + 1 = 10 sites, 9 admitted with the overlay (90.00%), 8 by the map
# alone (80.00%: the map-alone line stays printed, and no longer decides, C109).
# Overlay: 1 + 17 + 2 = 20 results, 19 credited (95.00%); uncredited no site 1,
# other id 0; one deciding site admitted only by the overlay (b.js line 4).
E5_JS = "const fs = require('fs');\n" + "".join(f"fs.readFileSync('{c}');\n" for c in "abcde")
F_JS = "/** @returns {import('http').ServerResponse} */\nfunction mk() { return null; }\nmk().end();\n"
G_PASS_TS = ("import { handler } from 'fakeexp';\nhandler((req, res) => {\n"
             + "".join(f"  const h{i} = req.headers;\n" for i in range(1, 18))
             + "  const d1 = req.headers && req.headers;\n});\n")
BAR_PASS = {"src/b.js": B_JS, "src/e.js": E5_JS, "src/f.js": F_JS, "src/g.ts": G_PASS_TS}
# T96, corpus `feasibility-bar-stop`: overlay precision 18/20.
#   b.js (B_JS): as above, 3 deciding sites admitted, 1 overlay result credited.
#   g.ts: line 2 imports readFileSync from fs (a Node module binding: no fact);
#     lines 4-18, 15 single `req.headers` reads, each credited; line 19 reads it
#     twice, one site: a surplus with no other site on the line (`no site`); line 20
#     reads it twice beside `readFileSync('p')`, an fs.readFileSync site the map's
#     named-import form admits: its surplus has a site of another id on its line
#     (`other id`).
# Deciding: 3 + 1 = 4, all admitted with the overlay (100.00%), 3 by the map alone
# (75.00%: b.js line 4 as in T96b). Overlay: 1 + 15 + 2 + 2 = 20 results,
# 1 + 15 + 1 + 1 = 18 credited (90.00% < 95.0%, STOP); no site 1, other id 1.
G_STOP_TS = ("import { handler } from 'fakeexp';\nimport { readFileSync } from 'fs';\nhandler((req, res) => {\n"
             + "".join(f"  const h{i} = req.headers;\n" for i in range(1, 16))
             + "  const d1 = req.headers && req.headers;\n"
             + "  const d2 = req.headers && req.headers && readFileSync('p');\n});\n")
BAR_STOP = {"src/b.js": B_JS, "src/g.ts": G_STOP_TS}

SURFACE = ROOT / "coverage/javascript-api-surface.txt"
# C102's five ids (T88): Array.push and Error.message are declared only in
# TypeScript's lib; @types/node 26.6.4 declares the other three
BUILTIN_ROWS = "".join(f"{i}\t{k}\tnode22\t-\t-\n" for i, k in [
    ("globalThis.Array.push", "method"), ("globalThis.Error.message", "property"),
    ("globalThis.ImportMeta.dirname", "property"), ("globalThis.ErrorConstructor.captureStackTrace", "method"),
    ("globalThis.Buffer.from", "method")])


# T50's literal lines (T92 asserts them again with an oracle that prints `#fact` lines)
T50_LINES = [
    # C99 (4): the deciding denominator leaves out a.js's JSON.parse (a built-in)
    # and c.ts's headers (#framework): good 2 of 2; mixed 8 sites, 7 admitted
    # (b.js's ServerResponse.end dropped), 87.50% < 90.0%, so STOP
    "feasibility-good deciding ceiling: 100.00% (2/2)",
    "feasibility-mixed deciding ceiling: 87.50% (7/8)",
    "shape defects: 0",
    "feasibility-good admitted ceiling: 100.00% (3/3)",
    "feasibility-good admitted ceiling without built-ins: 100.00% (2/2)",
    "feasibility-good outside-surface ids: 0",
    "feasibility-good framework share: 0.00% (0/3 sites; admitted 0)",
    "feasibility-good semantic-file share: 0.00% (0/1 files)",
    "feasibility-mixed admitted ceiling: 80.00% (8/10)",
    "feasibility-mixed admitted ceiling without built-ins: 77.78% (7/9)",
    "feasibility-mixed outside-surface ids: 0",
    "feasibility-mixed framework share: 10.00% (1/10 sites; admitted 0)",
    "feasibility-mixed semantic-file share: 25.00% (1/4 files)",
    # the two C37 forms, and the other site classes present
    "feasibility-mixed form framework: sites 1, admitted 0, ceiling 0.00%",
    "feasibility-mixed form inherited-unimported: sites 2, admitted 1, ceiling 50.00%",
    "feasibility-mixed form builtin: sites 1, admitted 1, ceiling 100.00%",
    "feasibility-mixed form global: sites 3, admitted 3, ceiling 100.00%",
    "feasibility-mixed form require: sites 3, admitted 3, ceiling 100.00%",
    # per rule form: the import-guarded member pair (b.js's ServerResponse.end), dropped,
    # and d.js's fs.WriteStream.write, admitted by the ctor shape (C122, C129)
    "feasibility-mixed shape import: pairs 1, admitted 0, results 5, on a site 1, sites credited 0",
    "feasibility-mixed shape ctor: pairs 1, admitted 1, results 1, on a site 1, sites credited 1",
    "feasibility-mixed shape ns: pairs 3, admitted 3, results 3, on a site 3, sites credited 3",
]


# Round 3 on T50's corpora (C109, C111 (4)). The verdict was STOP under C99 (4), on
# the map-alone 87.50%; C109 decides on the ceiling with overlay and the overlay's
# precision. feasibility-good (a.js): `fs` is a Node module binding and JSON a
# global, so the oracle prints no fact, the overlay has no rule and no result, and
# its precision is `n/a (0/0)`, which no wrong result fails. feasibility-mixed:
# b.js's `res` fact credits its result on line 4 to http.ServerResponse.end, the
# site the map drops; c.ts's `req` fact credits its result on line 3 to the
# #framework http.IncomingMessage.headers site (out of the deciding set, in the
# precision). Deciding with the overlay 8/8, precision 2/2: both clear, so GO
T50_ROUND3_LINES = [
    "feasibility-good deciding ceiling with overlay: 100.00% (2/2)",
    "feasibility-good overlay precision: n/a (0/0)",
    "feasibility-good overlay rules: 0",
    "feasibility-mixed deciding ceiling with overlay: 100.00% (8/8)",
    "feasibility-mixed overlay precision: 100.00% (2/2)",
    "feasibility-mixed overlay uncredited: no site 0, other id 0",
    "feasibility-mixed overlay out-of-scope: 0",
    "feasibility-mixed deciding sites admitted only by the overlay: 1",
]


def surface_file(base, rows):
    """the committed surface's header (its `# split: module` and `# package`
    lines) with `rows` as its only items"""
    head = [line for line in SURFACE.read_text().splitlines(keepends=True) if line.startswith("#")]
    f = base / "surface.txt"
    f.write_text("".join(head) + rows)
    return f


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], env=GIT_ENV, check=True,
                          capture_output=True, text=True).stdout.strip()


def corpora(base, specs):
    """corpus.yaml, corpus/, deps/ and an empty paths/ under base for
    {name: {relpath: text}}; each corpus a committed git repo; every deps tree
    holds fakeexp"""
    lines = ["corpora:"]
    for name, files in specs.items():
        r = base / "corpus" / name
        r.mkdir(parents=True)
        git(r, "init", "--quiet")
        for rel, text in files.items():
            (r / rel).parent.mkdir(parents=True, exist_ok=True)
            (r / rel).write_text(text)
        git(r, "add", "-A")
        git(r, "commit", "--quiet", "-m", "pin")
        lines += [f"  - name: {name}", f"    repo: https://example.invalid/{name}",
                  f'    commit: "{git(r, "rev-parse", "HEAD")}"', "    langs: [javascript]",
                  "    paths: [src/]"]
        fx = base / "deps" / name / "node_modules" / "fakeexp"
        fx.mkdir(parents=True)
        (fx / "package.json").write_text('{"name":"fakeexp","version":"1.0.0","types":"index.d.ts"}\n')
        (fx / "index.d.ts").write_text(FAKEEXP)
    (base / "paths").mkdir()
    (base / "corpus.yaml").write_text("\n".join(lines) + "\n")


@functools.lru_cache(maxsize=None)
def whole_surface():
    """the committed surface without the ids whose last name is no identifier (it
    holds a `%`, or starts with a digit). Before C105 the engine refused the
    rules the generator wrote for 103 of them (slice-9.md Limits 1); since C105's
    bracket form it refuses none (T89), and the reduction stays only so that
    T15d, T50 and T80 keep the surface their literals were worked out on
    (slice-9.md deviation 3)"""
    SCRATCH.mkdir(parents=True, exist_ok=True)
    f = SCRATCH / "surface-identifiers-only.txt"
    f.write_text("".join(line for line in SURFACE.read_text().splitlines(keepends=True)
                         if line.startswith("#") or not re.search(r"\.(?:[^.\t]*%|[0-9])[^.\t]*\t", line)))
    return f


def run(specs, env, surface=None, timing=False):
    """the script on `specs` -> (CompletedProcess, scratch base). C144: the
    per-role rule-test timing is skipped unless `timing` (T50 and T92 only)"""
    SCRATCH.mkdir(parents=True, exist_ok=True)
    base = pathlib.Path(tempfile.mkdtemp(dir=SCRATCH))
    corpora(base, specs)
    p = subprocess.run([PY, str(SCRIPT), "--corpora", *specs, "--surface", str(surface or whole_surface()),
                        "--out", str(base / "out"), "--config", str(base / "corpus.yaml"),
                        "--corpus-dir", str(base / "corpus"), "--deps-dir", str(base / "deps"),
                        "--paths-dir", str(base / "paths")] + ([] if timing else ["--no-rule-test-timing"]),
                       cwd=ROOT, env=env, capture_output=True, text=True, timeout=3600)
    return p, base


@functools.lru_cache(maxsize=None)
def stop_run():
    env = dict(os.environ)
    env.pop("NODE_OPTIONS", None)
    return run({"feasibility-good": {"src/a.js": A_JS},
                "feasibility-mixed": {"src/a.js": A_JS, "src/b.js": B_JS, "src/c.ts": C_TS, "src/d.js": D_JS}}, env,
               timing=True)


@functools.lru_cache(maxsize=None)
def good_run():
    """C144: the a.js corpus with the parent's environment less NODE_OPTIONS,
    shared by the tests whose script inputs are these (T96c, the switch test)"""
    env = dict(os.environ)
    env.pop("NODE_OPTIONS", None)
    return run({"feasibility-good": {"src/a.js": A_JS}}, env)


def tearDownModule():
    shutil.rmtree(SCRATCH, ignore_errors=True)
    # tools/scan.sh writes scan-results/<corpus>.json and .err
    for name in ("feasibility-good", "feasibility-mixed", "feasibility-deciding", "feasibility-overlay-scope",
                 "feasibility-bar-pass", "feasibility-bar-stop"):
        for ext in ("json", "err"):
            (ROOT / "scan-results" / f"{name}.{ext}").unlink(missing_ok=True)


@needs_all
class Environment(unittest.TestCase):

    def test_JS_T15d_a_node_options_preload_in_the_parent_never_runs(self):
        SCRATCH.mkdir(parents=True, exist_ok=True)
        d = pathlib.Path(tempfile.mkdtemp(dir=SCRATCH))
        marker, canary = d / "marker", d / "canary.js"
        canary.write_text(f"require('fs').writeFileSync({str(marker)!r}, 'ran');\n")
        env = dict(os.environ, NODE_OPTIONS=f"--require={canary}")
        # the canary does run when node inherits the parent's environment
        subprocess.run([str(NODE), "-e", "0"], env=env, check=True, timeout=60)
        self.assertTrue(marker.exists())
        marker.unlink()
        p, _ = run({"feasibility-good": {"src/a.js": A_JS}}, env)
        self.assertEqual(p.returncode, 0, p.stderr[-3000:])
        self.assertIn("feasibility-good admitted ceiling: 100.00% (3/3)", p.stdout.splitlines())
        self.assertEqual(re.findall(r"^(?:GO|STOP)$", p.stdout, re.M), ["GO"])
        self.assertFalse(marker.exists(), "the NODE_OPTIONS preload ran in a child")


    def test_JS_T15f_built_ins_only_writes_the_list_and_the_preload_never_runs(self):
        SCRATCH.mkdir(parents=True, exist_ok=True)
        d = pathlib.Path(tempfile.mkdtemp(dir=SCRATCH))
        marker, canary = d / "marker", d / "canary.js"
        canary.write_text(f"require('fs').writeFileSync({str(marker)!r}, 'ran');\n")
        env = dict(os.environ, NODE_OPTIONS=f"--require={canary}")
        subprocess.run([str(NODE), "-e", "0"], env=env, check=True, timeout=60)
        self.assertTrue(marker.exists())
        marker.unlink()
        p = subprocess.run([PY, str(SCRIPT), "--built-ins-only", "--surface", str(surface_file(d, BUILTIN_ROWS)),
                            "--out", str(d / "out")], cwd=ROOT, env=env, capture_output=True, text=True, timeout=600)
        self.assertEqual(p.returncode, 0, p.stderr[-3000:])
        self.assertEqual(p.stdout, "built-in ids: 2\n")
        self.assertEqual((d / "out/built-in-ids.txt").read_text(), "globalThis.Array.push\nglobalThis.Error.message\n")
        self.assertFalse(marker.exists(), "the NODE_OPTIONS preload ran in a child")


@needs_all
class Measurement(unittest.TestCase):

    def test_JS_T50_ceilings_shares_and_the_verdict_on_two_small_corpora(self):
        p, _ = stop_run()
        self.assertEqual(p.returncode, 0, p.stderr[-3000:])
        out = p.stdout.splitlines()
        for line in T50_LINES:
            self.assertIn(line, out)
        # C99 (2)(e): the two new oracle counts are read and printed, in no denominator:
        # a.js line 4's JSON is the one qualifier read in each corpus; no file holds a lib reference
        for name in ("feasibility-good", "feasibility-mixed"):
            counted = [line for line in out if line.startswith(f"{name} oracle counts: ")]
            self.assertEqual(len(counted), 1, counted)
            self.assertTrue(counted[0].endswith(", lib-reference 0, qualifier-read 1"), counted)
        losses = [line for line in out if line.startswith("feasibility-mixed loss: ")]
        self.assertEqual(len(losses), 2, losses)
        self.assertTrue(any(line.startswith("feasibility-mixed loss: http.ServerResponse.end missed 1/1")
                            and "dropped 1" in line and "import 20.00%" in line and "src/b.js:4" in line
                            for line in losses), losses)
        self.assertTrue(any(line.startswith("feasibility-mixed loss: http.IncomingMessage.headers missed 1/1")
                            and "no result 1" in line and "src/c.ts:3" in line for line in losses), losses)
        # C66: the rule-test time of each role of the committed generated fixtures
        roles = sorted(re.findall(r"^rule-test (poi-[a-z]+): [0-9.]+ s, passed \d+, failed 0$", p.stdout, re.M))
        self.assertEqual(roles, sorted(f.stem for f in (ROOT / "rules/javascript").glob("poi-*.yaml")))   # C131: every committed role
        for line in T50_ROUND3_LINES:
            self.assertIn(line, out)
        self.assertEqual(re.findall(r"^(?:GO|STOP)$", p.stdout, re.M), ["GO"])

    def test_JS_T50_the_timing_switch_drops_every_rule_test_line_and_keeps_the_verdict(self):
        # C144: with the switch (every test's run but stop_run) the script prints no
        # per-role rule-test line, and a.js's verdict is still GO (T96c's lines);
        # T50 above checks that without it every committed role is timed
        p, _ = good_run()
        self.assertEqual(p.returncode, 0, p.stderr[-3000:])
        self.assertEqual(re.findall(r"^rule-test poi-.*$", p.stdout, re.M), [])
        self.assertIn("feasibility-good deciding ceiling with overlay: 100.00% (2/2)", p.stdout.splitlines())
        self.assertEqual(re.findall(r"^(?:GO|STOP)$", p.stdout, re.M), ["GO"])

    def test_JS_T50_a_skipped_timing_step_is_reported(self):
        # C144, security note: with the switch the report says the step was
        # skipped, so a missing timing step is visible, not silent
        p, _ = good_run()
        self.assertEqual(p.returncode, 0, p.stderr[-3000:])
        self.assertEqual(re.findall(r"^rule-test timing: .*$", p.stdout, re.M), ["rule-test timing: skipped (C144)"])

    def test_JS_T92_the_oracles_fact_lines_leave_the_measurement_unchanged(self):
        # C111 (2): the run's own oracle output now holds `#fact` lines: b.js line 4's
        # `res` (http.ServerResponse) and c.ts line 3's `req` (fakeexp's Request, an
        # http.IncomingMessage); the map-alone measurement ignores them and T50's lines do
        # not move. Since slice 12 the overlay reads them, and the verdict is C109's GO
        # (T50_ROUND3_LINES)
        p, base = stop_run()
        self.assertEqual(p.returncode, 0, p.stderr[-3000:])
        tsv = (base / "out/feasibility-mixed.oracle.tsv").read_text()
        self.assertIn("#fact\treceiver\tsrc/b.js\tres\thttp.ServerResponse,", tsv)
        self.assertIn("#fact\treceiver\tsrc/c.ts\treq\thttp.IncomingMessage,", tsv)
        out = p.stdout.splitlines()
        for line in T50_LINES:
            self.assertIn(line, out)
        self.assertEqual(re.findall(r"^(?:GO|STOP)$", p.stdout, re.M), ["GO"])


@functools.lru_cache(maxsize=None)
def script_module():
    """the script as a module, for its oracle reader (the TSV seam)"""
    import importlib.util
    spec = importlib.util.spec_from_file_location("feasibility_js", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class OracleLines(unittest.TestCase):

    def test_JS_T92_a_fact_line_without_five_columns_is_refused(self):
        # slice 11's code review, carried: a `#fact` line is checked for its 5 columns
        # (`#fact\t<kind>\t<file>\t<name>\t<ids>`) before it is set aside
        mod = script_module()
        SCRATCH.mkdir(parents=True, exist_ok=True)
        d = pathlib.Path(tempfile.mkdtemp(dir=SCRATCH))
        head = "#file\t-\tsrc/b.js\t1\nhttp.ServerResponse.end\tcall\tsrc/b.js\t4\n"
        good = d / "good.tsv"
        good.write_text(head + "#fact\treceiver\tsrc/b.js\tres\thttp.ServerResponse,stream.Writable\n")
        self.assertEqual(mod.read_oracle("c", good).sites, [("http.ServerResponse.end", "call", "src/b.js", 4)])
        for bad in ("#fact\treceiver\tsrc/b.js\tres", "#fact\treceiver\tsrc/b.js\tres\thttp.ServerResponse\tx",
                    "#fact"):
            with self.subTest(bad):
                f = d / "bad.tsv"
                f.write_text(head + bad + "\n")
                with self.assertRaisesRegex(mod.Refused, "not a 5-column `#fact` line"):
                    mod.read_oracle("c", f)

    def test_JS_T98_a_literal_line_is_set_aside(self):
        # C128 (2): the oracle's `#literal\t<id>\t<file>\t<line>\t<i>[,<i>…]` is no site and
        # no count here (recall reads it); like `#fact`, its 5 columns are checked first
        mod = script_module()
        SCRATCH.mkdir(parents=True, exist_ok=True)
        d = pathlib.Path(tempfile.mkdtemp(dir=SCRATCH))
        head = "#file\t-\tsrc/b.js\t1\nhttp.ServerResponse.end\tcall\tsrc/b.js\t4\n"
        good = d / "good.tsv"
        good.write_text(head + "#literal\thttp.ServerResponse.end\tsrc/b.js\t4\t0,1\n")
        o = mod.read_oracle("c", good)
        self.assertEqual(o.sites, [("http.ServerResponse.end", "call", "src/b.js", 4)])
        self.assertEqual(sum(o.counts.values()), 0)
        for bad in ("#literal\thttp.ServerResponse.end\tsrc/b.js\t4", "#literal\tx\tsrc/b.js\t4\t0\t1"):
            with self.subTest(bad):
                f = d / "bad.tsv"
                f.write_text(head + bad + "\n")
                with self.assertRaisesRegex(mod.Refused, "not a 5-column `#literal` line"):
                    mod.read_oracle("c", f)


@needs_all
class Deciding(unittest.TestCase):

    def test_JS_T80_the_deciding_ceiling_leaves_out_built_ins_and_framework_sites(self):
        env = dict(os.environ)
        env.pop("NODE_OPTIONS", None)
        name = "feasibility-deciding"
        p, base = run({name: {"package.json": '{"name": "deciding"}\n', "src/m.mjs": M_MJS, "src/b.js": B_JS,
                              "src/e.js": E_JS}}, env)
        self.assertEqual(p.returncode, 0, p.stderr[-3000:])
        out = p.stdout.splitlines()
        mine = [line for line in out if line.startswith(name + " ")]
        # 13 sites: m.mjs 5, b.js 3 (T50: require and createServer admitted, ServerResponse.end
        # dropped), e.js 5 (admitted); 9 admitted. Built-in sites: Array.push and Error.message.
        # Framework sites: Array.push and IncomingMessage.headers. The deciding denominator is
        # 13 - 2 built-in - 1 framework not built-in = 10: captureStackTrace, dirname, b.js's 3,
        # e.js's 5; 9 admitted, so 90.00%, on the bar
        self.assertEqual(mine[0], f"{name} deciding ceiling: 90.00% (9/10)")
        for line in [f"{name} admitted ceiling: 69.23% (9/13)",
                     f"{name} admitted ceiling without built-ins: 81.82% (9/11)",
                     f"{name} outside-surface ids: 0",
                     f"{name} framework share: 15.38% (2/13 sites; admitted 0)",
                     f"{name} semantic-file share: 0.00% (0/3 files)"]:
            self.assertIn(line, mine)
        counted = [line for line in mine if line.startswith(f"{name} oracle counts: ")]
        self.assertEqual(len(counted), 1, counted)
        self.assertTrue(counted[0].endswith(", lib-reference 0, qualifier-read 1"), counted)
        listed = (base / "out/built-in-ids.txt").read_text().splitlines()
        self.assertIn("globalThis.Error.message", listed)
        self.assertIn("globalThis.Array.push", listed)
        self.assertNotIn("globalThis.ImportMeta.dirname", listed)
        self.assertNotIn("globalThis.Error.captureStackTrace", listed)
        tail = [line for line in out if re.match(r"^(built-in ids|shape defects): \d+$|^(GO|STOP)$", line)]
        # the committed surface's 2,053 built-in ids (slice-9.md) less the 6 that
        # whole_surface() leaves out (RegExp.$%26, $%27, $%2B, $%60,
        # RegExpExecArray.0, RegExpMatchArray.0)
        self.assertEqual(len(listed), 2047)
        self.assertEqual(tail, ["built-in ids: 2047", "shape defects: 0", "GO"])
        self.assertEqual(out[-1], "GO")


@functools.lru_cache(maxsize=None)
def overlay_scope_run():
    env = dict(os.environ)
    env.pop("NODE_OPTIONS", None)
    return run({"feasibility-overlay-scope": OVERLAY_SCOPE}, env)


@needs_all
class OverlayLeaks(unittest.TestCase):
    """T96b (TJS26, TJS27, TJS28): the overlay's results are dropped outside their
    file, credited one to one, and never enter the map-alone measurement"""
    name = "feasibility-overlay-scope"

    def lines(self):
        p, base = overlay_scope_run()
        self.assertEqual(p.returncode, 0, p.stderr[-3000:])
        return [line for line in p.stdout.splitlines() if line.startswith(self.name + " ")], base

    def test_JS_T96b_a_result_outside_its_overlay_file_is_dropped_and_counted(self):
        mine, _ = self.lines()
        self.assertIn(f"{self.name} overlay out-of-scope: 1", mine)
        self.assertEqual(len([line for line in mine if re.fullmatch(rf"{self.name} overlay rules: [1-9][0-9]*", line)]),
                         1, mine)
        self.assertEqual(len([line for line in mine if re.fullmatch(rf"{self.name} overlay scan s: [0-9.]+", line)]),
                         1, mine)

    def test_JS_T96b_two_results_on_one_line_with_one_site_credit_once(self):
        # src/x/b.js line 4: two in-scope results, one site; the deep result is not in
        # the denominator. The surplus has no site of another id on its line
        mine, _ = self.lines()
        self.assertIn(f"{self.name} overlay precision: 50.00% (1/2)", mine)
        self.assertIn(f"{self.name} overlay uncredited: no site 1, other id 0", mine)

    def test_JS_T96b_the_overlay_never_moves_the_map_alone_measurement(self):
        # TJS28: the overlay's credited result on line 4 admits the site the map's
        # dropped import pair misses, in the with-overlay ceiling only; the map-alone
        # lines, the pair table and the site table are the map's alone
        mine, base = self.lines()
        self.assertEqual(mine[0], f"{self.name} deciding ceiling: 66.67% (2/3)")
        self.assertIn(f"{self.name} admitted ceiling: 66.67% (2/3)", mine)
        self.assertIn(f"{self.name} deciding ceiling with overlay: 100.00% (3/3)", mine)
        self.assertIn(f"{self.name} deciding sites admitted only by the overlay: 1", mine)
        out = base / "out"
        self.assertIn("http.ServerResponse.end\timport\t1\t5\t20.00%\tdropped\n",
                      (out / f"{self.name}.pairs.tsv").read_text())
        self.assertIn("http.ServerResponse.end\tcall\tsrc/x/b.js\t4\tinherited-unimported\tdropped\t\n",
                      (out / f"{self.name}.sites.tsv").read_text())

    def test_JS_T96b_each_id_admitted_only_by_the_overlay_is_named_with_a_site(self):
        # C111 (7)(d): slice-12.md lists each such id with a line to read; the script
        # names them, and keeps each in-scope result's credit in <name>.overlay.tsv
        mine, base = self.lines()
        only = [line for line in mine if line.startswith(f"{self.name} overlay-only id: ")]
        self.assertEqual(only, [f"{self.name} overlay-only id: http.ServerResponse.end 1 e.g. src/x/b.js:4"])
        rows = (base / "out" / f"{self.name}.overlay.tsv").read_text().splitlines()
        self.assertEqual(sorted(r.split("\t")[:3] + r.split("\t")[6:] for r in rows),
                         [["http.ServerResponse.end", "src/x/b.js", "4", "credited", "-"],
                          ["http.ServerResponse.end", "src/x/b.js", "4", "no site", "-"]])


@needs_all
class RoundThreeBar(unittest.TestCase):
    """T96 (C109, C111 (4), (8)(e)): GO needs, on every corpus, the deciding ceiling
    with overlay >= 90.0% and overlay precision >= 95.0%"""

    def test_JS_T96_go_on_the_bars_with_the_map_alone_under_them(self):
        env = dict(os.environ)
        env.pop("NODE_OPTIONS", None)
        p, _ = run({"feasibility-bar-pass": BAR_PASS}, env)
        self.assertEqual(p.returncode, 0, p.stderr[-3000:])
        out = p.stdout.splitlines()
        name = "feasibility-bar-pass"
        for line in [f"{name} deciding ceiling: 80.00% (8/10)",
                     f"{name} deciding ceiling with overlay: 90.00% (9/10)",
                     f"{name} overlay precision: 95.00% (19/20)",
                     f"{name} overlay uncredited: no site 1, other id 0",
                     f"{name} overlay out-of-scope: 0",
                     f"{name} deciding sites admitted only by the overlay: 1",
                     f"{name} outside-surface ids: 0",
                     "shape defects: 0"]:
            self.assertIn(line, out)
        self.assertEqual(re.findall(r"^(?:GO|STOP)$", p.stdout, re.M), ["GO"])

    def test_JS_T96_stop_when_one_corpus_misses_the_precision_bar(self):
        env = dict(os.environ)
        env.pop("NODE_OPTIONS", None)
        p, _ = run({"feasibility-bar-pass": BAR_PASS, "feasibility-bar-stop": BAR_STOP}, env)
        self.assertEqual(p.returncode, 0, p.stderr[-3000:])
        out = p.stdout.splitlines()
        for line in ["feasibility-bar-pass deciding ceiling with overlay: 90.00% (9/10)",
                     "feasibility-bar-pass overlay precision: 95.00% (19/20)",
                     "feasibility-bar-pass overlay uncredited: no site 1, other id 0",
                     "feasibility-bar-stop deciding ceiling: 75.00% (3/4)",
                     "feasibility-bar-stop deciding ceiling with overlay: 100.00% (4/4)",
                     "feasibility-bar-stop overlay precision: 90.00% (18/20)",
                     "feasibility-bar-stop overlay uncredited: no site 1, other id 1",
                     "feasibility-bar-stop overlay out-of-scope: 0",
                     "feasibility-bar-stop outside-surface ids: 0",
                     "shape defects: 0"]:
            self.assertIn(line, out)
        self.assertEqual(re.findall(r"^(?:GO|STOP)$", p.stdout, re.M), ["STOP"])


# T81: a surface row whose generated rule the engine refuses: the method
# `globalThis.Zqx.%27%22` (its name `'"`, percent-encoded as C40 writes it) holds
# both quotes, so it has no bracket form (C105) and gives `Zqx.%27%22(...)`,
# which the engine cannot parse; no fixture site uses it
REFUSED_ROWS = "globalThis.Zqx\tvariable\tnode22\t-\t-\nglobalThis.Zqx.%27%22\tmethod\tnode22\t-\t-\n"
# a fake engine: it fails, naming no rule parse error, on every scan when `always`,
# else only on the corpus scans (tools/scan.sh passes --taint-interfile; the
# empty-target parse does not) and runs the pinned engine otherwise
FAKE_ENGINE = """#!/bin/bash
case "{mode} $*" in always*|*" --taint-interfile "*) echo "fatal: out of memory" >&2; exit 2;; esac
exec {engine} "$@"
"""


@needs_all
class ShapeDefects(unittest.TestCase):

    def test_JS_T81_a_refused_rule_no_site_uses_is_a_shape_defect(self):
        env = dict(os.environ)
        env.pop("NODE_OPTIONS", None)
        SCRATCH.mkdir(parents=True, exist_ok=True)
        d = pathlib.Path(tempfile.mkdtemp(dir=SCRATCH))
        surface = d / "surface.txt"
        surface.write_text(whole_surface().read_text() + REFUSED_ROWS)
        p, _ = run({"feasibility-good": {"src/a.js": A_JS}}, env, surface=surface)
        self.assertEqual(p.returncode, 0, p.stderr[-3000:])
        out = p.stdout.splitlines()
        # a.js: require and readFileSync admitted, JSON.parse a built-in: the corpus is on the
        # bar, so the STOP is the defect's
        self.assertIn("feasibility-good deciding ceiling: 100.00% (2/2)", out)
        self.assertIn("feasibility-good outside-surface ids: 0", out)
        self.assertIn("shape defects: 1", out)
        defects = [line for line in out if line.startswith("shape defect: ")]
        self.assertEqual(len(defects), 1, defects)
        self.assertTrue(defects[0].startswith("shape defect: globalThis.Zqx.%27%22: "), defects)
        self.assertIn("Rule parse error", defects[0])
        self.assertEqual(re.findall(r"^(?:GO|STOP)$", p.stdout, re.M), ["STOP"])

    def test_JS_T81_a_scan_child_failing_with_no_parse_error_exits_1(self):
        SCRATCH.mkdir(parents=True, exist_ok=True)
        for mode in ("corpus", "always"):
            with self.subTest(mode):
                d = pathlib.Path(tempfile.mkdtemp(dir=SCRATCH))
                fake = d / "opengrep"
                fake.write_text(FAKE_ENGINE.format(mode=mode, engine=ENGINE))
                fake.chmod(0o755)
                env = dict(os.environ, OPENGREP_BIN=str(fake))
                env.pop("NODE_OPTIONS", None)
                p, _ = run({"feasibility-good": {"src/a.js": A_JS}}, env)
                self.assertEqual(p.returncode, 1, p.stderr[-3000:])
                self.assertEqual(p.stdout, "")
                self.assertIn("fatal: out of memory", p.stderr)


# C120 (4): a fake engine that runs the pinned engine and injects one fault into the
# corpus scans (tools/scan.sh passes --taint-interfile; the empty-target parse does
# not). An overlay scan is one whose config is `<corpus>.overlay-<n>.json`.
#   error-map, error-overlay: the report gains an error at level `error`
#   no-results: the overlay scans report no result
#   refuse-one: the first overlay rule whose api is not in SKIP gets a pattern the
#     engine cannot parse (T81's `Zqx.%27%22(...)`); its api is written to MARK
#   refuse-all: every overlay rule gets it; the distinct apis are written to MARK
FAULT_ENGINE = '''#!{py}
import json, os, subprocess, sys
MODE, ENGINE, MARK, SKIP = {mode!r}, {engine!r}, {mark!r}, {skip!r}
args = sys.argv[1:]
corpus = "--taint-interfile" in args
cfgs = [i + 1 for i, a in enumerate(args) if a == "--config"]
overlay = corpus and any(".overlay-" in os.path.basename(args[i]) for i in cfgs)
if overlay and MODE.startswith("refuse"):
    apis = set(open(MARK).read().split()) if os.path.exists(MARK) else set()
    for i in cfgs:
        d = json.load(open(args[i]))
        for r in d["rules"]:
            if MODE == "refuse-all" or (not apis and r["metadata"]["api"] not in SKIP):
                for k in ("pattern", "patterns", "pattern-either", "pattern-regex"):
                    r.pop(k, None)
                r["pattern"] = "Zqx.%27%22(...)"
                apis.add(r["metadata"]["api"])
        args[i] += ".fault.json"
        json.dump(d, open(args[i], "w"))
    open(MARK, "w").write("".join(a + "\\n" for a in sorted(apis)))
rc = subprocess.run([ENGINE] + args).returncode
out = args[args.index("--output") + 1] if "--output" in args else None
if out and os.path.exists(out) and ((MODE == "error-map" and corpus and not overlay)
                                    or (MODE == "error-overlay" and overlay) or (MODE == "no-results" and overlay)):
    d = json.load(open(out))
    if MODE == "no-results":
        d["results"] = []
    else:
        d.setdefault("errors", []).append({{"type": "Fatal error", "level": "error", "message": "injected fault"}})
    json.dump(d, open(out, "w"))
sys.exit(rc)
'''


def fault_engine(mode, skip=()):
    """-> (an environment whose OPENGREP_BIN is the fake engine, its MARK file)"""
    SCRATCH.mkdir(parents=True, exist_ok=True)
    d = pathlib.Path(tempfile.mkdtemp(dir=SCRATCH))
    fake, mark = d / "opengrep", d / "mark"
    fake.write_text(FAULT_ENGINE.format(py=sys.executable, mode=mode, engine=ENGINE, mark=str(mark),
                                        skip=sorted(skip)))
    fake.chmod(0o755)
    env = dict(os.environ, OPENGREP_BIN=str(fake))
    env.pop("NODE_OPTIONS", None)
    return env, mark


@needs_all
class EngineFaults(unittest.TestCase):
    """C120 (4): engine errors, an overlay with rules and no result, refused overlay rules"""

    def test_JS_T96c_an_engine_error_in_a_corpus_scan_exits_1(self):
        # red-team-6 finding 1: an error at level `error` in the map's or the overlay's
        # scan is no measurement; T96b's corpus has both scans
        for mode in ("error-map", "error-overlay"):
            with self.subTest(mode):
                env, _ = fault_engine(mode)
                p, _ = run({"feasibility-overlay-scope": OVERLAY_SCOPE}, env)
                self.assertEqual(p.returncode, 1, p.stdout[-2000:] + p.stderr[-2000:])
                self.assertEqual(p.stdout, "")
                self.assertIn("injected fault", p.stderr)

    def test_JS_T96c_an_overlay_with_rules_and_no_result_fails_the_precision_bar(self):
        # red-team-6 finding 4. Corpus: a.js (require, readFileSync admitted; JSON.parse a
        # built-in), b.js (require, createServer admitted; ServerResponse.end dropped, T50)
        # and e.js (E5_JS: 6 admitted): deciding 11, the map admits 10, 90.91%. The `res`
        # fact gives b.js overlay rules, and the fake engine removes the overlay scans'
        # results: the ceiling with overlay stays 10/11, over the bar, and the precision
        # is 0/0 with rules, which fails it, so STOP
        env, _ = fault_engine("no-results")
        name = "feasibility-bar-pass"
        p, _ = run({name: {"src/a.js": A_JS, "src/b.js": B_JS, "src/e.js": E5_JS}}, env)
        self.assertEqual(p.returncode, 0, p.stderr[-3000:])
        out = p.stdout.splitlines()
        for line in [f"{name} deciding ceiling: 90.91% (10/11)",
                     f"{name} deciding ceiling with overlay: 90.91% (10/11)",
                     f"{name} overlay precision: n/a (0/0)",
                     f"{name} outside-surface ids: 0",
                     "shape defects: 0"]:
            self.assertIn(line, out)
        self.assertEqual(len([line for line in out if re.fullmatch(rf"{name} overlay rules: [1-9][0-9]*", line)]), 1)
        self.assertEqual(re.findall(r"^(?:GO|STOP)$", p.stdout, re.M), ["STOP"])

    def test_JS_T96c_an_overlay_with_no_rule_leaves_the_verdict_to_the_other_bars(self):
        # T15d's corpus: a.js has no fact (`fs` a Node module binding, JSON a global), so
        # the overlay has no rule and no result; its 0/0 does not fail the bar, and the
        # deciding ceiling (require and readFileSync admitted, 2/2) decides: GO
        p, _ = good_run()
        self.assertEqual(p.returncode, 0, p.stderr[-3000:])
        out = p.stdout.splitlines()
        for line in ["feasibility-good overlay rules: 0", "feasibility-good overlay precision: n/a (0/0)",
                     "feasibility-good deciding ceiling with overlay: 100.00% (2/2)", "shape defects: 0"]:
            self.assertIn(line, out)
        self.assertEqual(re.findall(r"^(?:GO|STOP)$", p.stdout, re.M), ["GO"])

    def test_JS_T96d_a_refused_overlay_rule_is_a_shape_defect(self):
        # code review MINOR 2. T96's pass corpus (GO as it stands) with one overlay rule
        # refused, not the rule of an id any result is credited to: the ceiling and the
        # precision do not move, the refused rule's id is the one shape defect, STOP
        env, mark = fault_engine("refuse-one", skip={"http.IncomingMessage.headers", "http.ServerResponse.end"})
        name = "feasibility-bar-pass"
        p, _ = run({name: BAR_PASS}, env)
        self.assertEqual(p.returncode, 0, p.stderr[-3000:])
        out = p.stdout.splitlines()
        refused = mark.read_text().split()
        self.assertEqual(len(refused), 1, refused)
        for line in [f"{name} deciding ceiling with overlay: 90.00% (9/10)", f"{name} overlay precision: 95.00% (19/20)",
                     "shape defects: 1"]:
            self.assertIn(line, out)
        defects = [line for line in out if line.startswith("shape defect: ")]
        self.assertEqual(len(defects), 1, defects)
        self.assertTrue(defects[0].startswith(f"shape defect: {refused[0]}: the engine refused its {name} overlay rule: "
                                              "Rule parse error"), defects)
        self.assertEqual(re.findall(r"^(?:GO|STOP)$", p.stdout, re.M), ["STOP"])

    def test_JS_T96d_every_overlay_rule_refused_is_a_stop_not_an_exit_1(self):
        # code review MINOR 1: with every overlay rule refused no overlay chunk is
        # scanned; each refused rule's id is a shape defect and the run ends in STOP
        env, mark = fault_engine("refuse-all")
        name = "feasibility-bar-pass"
        p, _ = run({name: BAR_PASS}, env)
        self.assertEqual(p.returncode, 0, p.stderr[-3000:])
        out = p.stdout.splitlines()
        refused = mark.read_text().split()
        self.assertGreater(len(refused), 1)
        self.assertIn(f"shape defects: {len(refused)}", out)
        defects = sorted(line.split(": ")[1] for line in out if line.startswith("shape defect: "))
        self.assertEqual(defects, sorted(refused))
        self.assertIn(f"{name} overlay precision: n/a (0/0)", out)
        self.assertEqual(re.findall(r"^(?:GO|STOP)$", p.stdout, re.M), ["STOP"])


if __name__ == "__main__":
    unittest.main()
