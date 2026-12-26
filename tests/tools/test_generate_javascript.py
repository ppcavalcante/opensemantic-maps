"""
build/generate.py on JS/TS maps (js-map 03 Test plan T21, T21b, T22): the rule
languages (C3), engine-legal rule ids (C62) and fixtures per extension (C41).

The engine tests skip when the engine is absent; JS_REQUIRED=1 (make js-test)
makes its absence an error (test_lang_javascript raises on import).
"""
import pathlib, re, sys, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
try:
    import yaml
except ImportError:
    raise unittest.SkipTest("needs PyYAML: runs under make unit (.venv)")
sys.path.insert(0, str(ROOT / "build"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import generate  # noqa: E402
from test_lang_javascript import SURFACE, needs_engine, rule_tests, scratch_map, tmpdir  # noqa: E402


class Languages(unittest.TestCase):

    @needs_engine
    def test_JS_T21_a_javascript_rule_lists_typescript_and_javascript(self):
        with tmpdir() as d:
            d = pathlib.Path(d)
            passed, failed, untested = rule_tests(
                scratch_map(d, "jone", [("child_process.exec", "sink", "process-exec")]), d)
            rules = yaml.safe_load((d / "rules" / "jone" / "poi-sink.yaml").read_text())["rules"]
            fixtures = sorted(p.name for p in (d / "tests" / "jone" / "generated" / "poi-sink").iterdir())
        self.assertEqual([r["languages"] for r in rules], [["typescript", "javascript"]])
        self.assertEqual([r["id"] for r in rules], ["poi-javascript-sink-process-exec--child__process-exec"])
        self.assertEqual(fixtures, ["01.js", "01.ts"])
        self.assertEqual((passed, failed, untested), (2, [], []))

    def test_JS_T21_go_python_and_java_rules_keep_their_one_language_and_ids(self):
        for lang, api, rid in (("go", "net/http.Client.Do", "poi-go-sink-net-outbound--net_http-Client-Do"),
                               ("python", "os.path.join", "poi-python-sink-net-outbound--os-path-join"),
                               ("java", "java.io.File.delete", "poi-java-sink-net-outbound--java-io-File-delete")):
            self.assertEqual(generate.rule_id(lang, {"role": "sink", "facet": "net-outbound"}, api), rid)


class RuleIds(unittest.TestCase):
    """C62: the engine refuses an id holding `:`, `%` or `$`"""

    def test_JS_T21b_no_two_surface_ids_give_one_rule_id(self):
        from common import load_surface
        ids = list(load_surface(SURFACE))
        self.assertGreater(len(ids), 17000)
        lab = {"role": "source", "facet": "network"}
        rids = {}
        for api in ids:
            rid = generate.rule_id("javascript", lab, api)
            self.assertRegex(rid, r"^[A-Za-z0-9_-]+$", api)
            self.assertNotIn(rid, rids, (api, rids.get(rid)))
            rids[rid] = api
        # the encoding is injective on any text, not only on today's ids: each
        # character's code starts with a letter or digit, or is `_` + one code
        # letter, or `_x<hex>_`, so it can be read back
        for a, b in (("a_b", "a/b"), ("a-b", "a.b"), ("a__b", "a_sb"), ("a$b", "a_Db"), ("a%2Eb", "a.b"),
                     ("x:y", "x_cy"), ("é", "_xe9_")):
            self.assertNotEqual(generate.rule_id("javascript", lab, a), generate.rule_id("javascript", lab, b))

    def test_PHP_P3_the_encoder_lives_in_common_and_every_committed_javascript_id_is_unchanged(self):
        import common
        from lang import javascript
        self.assertIs(javascript.rule_id_part, common.rule_id_part)
        # property over the committed JS output (an independent record of the ids before
        # the move): each rule's id is rule_id over the api its message names
        msg = re.compile(r"^- id: (\S+)\n  message: '?([a-z-]+)/([a-z-]+): (.*?)'?$", re.M)
        seen = 0
        for stem, id_stem in (("javascript", None), ("javascript-ext-express", "javascript-ext-express")):
            for f in sorted((ROOT / "rules" / stem).glob("*.yaml")):
                text = f.read_text()
                found = msg.findall(text)
                self.assertEqual(len(found), text.count("\n- id: "), f)
                for rid, role, facet, api in found:
                    api = api.replace("''", "'")
                    self.assertEqual(generate.rule_id("javascript", {"role": role, "facet": facet}, api,
                                                      stem=id_stem), rid)
                    seen += 1
        self.assertGreater(seen, 1000)

    @needs_engine
    def test_JS_T21b_an_event_whose_key_holds_a_dot_and_a_colon_loads_and_passes(self):
        rows = [("inspector.Session.event:Debugger%2Epaused", "source", "ipc"),
                ("test.TestsStream.event:test%3Acomplete", "source", "ipc"),
                ("globalThis.Buffer.compare", "source", "ipc")]
        with tmpdir() as d:
            d = pathlib.Path(d)
            passed, failed, untested = rule_tests(scratch_map(d, "jkeys", rows), d)
            text = (d / "rules" / "jkeys" / "poi-source.yaml").read_text()
            fx = (d / "tests" / "jkeys" / "generated" / "poi-source" / "01.js").read_text()
        ids = re.findall(r"^- id: (\S+)", text, re.M)
        self.assertEqual(ids, ["poi-javascript-source-ipc--inspector-Session-event_cDebugger_p2Epaused",
                               "poi-javascript-source-ipc--test-TestsStream-event_ctest_p3Acomplete",
                               "poi-javascript-source-ipc--globalThis-Buffer-compare"])
        self.assertIn('.on("Debugger.paused", (_e) => {});', fx)
        self.assertIn('.on("test:complete", (_e) => {});', fx)
        self.assertEqual((failed, untested), ([], []))
        self.assertEqual(passed, 2)


class FixturesPerExtension(unittest.TestCase):
    """C41: every fixture is written as .js and .ts; a typed form is a positive
    in the .ts render only"""

    @needs_engine
    def test_JS_T22_a_typed_only_entry_is_ruleid_in_ts_and_ok_in_js(self):
        rid = "poi-javascript-source-network--http-IncomingMessage-headers"
        with tmpdir() as d:
            d = pathlib.Path(d)
            passed, failed, untested = rule_tests(scratch_map(
                d, "jtyped", [("http.IncomingMessage.headers", "source", "network", ", via: [typed]")]), d)
            fx = d / "tests" / "jtyped" / "generated" / "poi-source"
            names = sorted(p.name for p in fx.iterdir())
            js, ts = (fx / "01.js").read_text(), (fx / "01.ts").read_text()
        self.assertEqual(names, ["01.js", "01.ts"])
        # named through an import of http (code review finding 1), after the imports
        for i, t in enumerate(("ns_http.IncomingMessage", "def_http.IncomingMessage", "IncomingMessage",
                               "IncomingMessage_as_http")):
            self.assertIn(f"function _t1_{i}(_x: {t}, _v) {{\n  // ruleid: {rid}\n  const _r = _x.headers;", ts)
        self.assertLess(ts.index("import * as ns_http"), ts.index("function _t1_0("))
        # the same names with no import, above the imports: no point
        self.assertIn("function _u1_0(_x: IncomingMessage, _v) {\n  // ok: " + rid + "\n  const _r = _x.headers;", ts)
        self.assertIn("function _u1_1(_x: _o.IncomingMessage, _v) {\n  // ok: " + rid, ts)
        self.assertIn("function _t1_0(_x, _v) {\n  // ok: " + rid + "\n  const _r = _x.headers;", js)
        self.assertNotIn("_x: ", js)
        # no import-guarded `$X.headers` form under [typed]: the decoy's receiver is no point
        self.assertNotIn("_y.headers", js + ts)
        self.assertEqual((passed, failed, untested), (2, [], []))


EXPRESS_MAP = ROOT / "tests" / "tools" / "fixtures" / "express-map" / "generate" / "javascript-ext-express.yaml"
EXPRESS_SURFACE = "coverage/javascript-ext-express-api-surface.txt"
STEM = "javascript-ext-express"
# The words the JS forms write around surface names (build/lang/javascript.py's form text:
# the import and require spellings, the declarations a guard matches, `new`, `function`,
# the emitter methods), and the two guard modules of C37. Anything else in a rule's
# pattern text must be a part of a surface id (C17, TEX4).
FORM_WORDS = {"import", "from", "as", "require", "const", "let", "var", "new", "function",
              "on", "once", "addListener", "prependListener", "prependOnceListener"}
GUARD_MODULE_WORDS = {"express", "serve", "static", "core"}      # express, express-serve-static-core
# The metavariables build/lang/javascript.py writes into an Express rule (listed from
# the forms: guards, makers, handler and route calls, chains, the read restore,
# skip_literal's `$LA<n>`); any other `$`-initial token is no form text (TEX4)
METAVARIABLE = re.compile(r"\$(?:A\d+|H\d+|LA\d+|CM|F|GR|GV|GX|GY|I|M|ON|PA|PN|RC|RM|RT|RTY|S|TQ|TY|V|VY|X)"
                          r"(?![A-Za-z0-9_$])")
# The quotes the forms write: the module regex's optional quote `['"`]?` and a
# literal argument `"..."`; any other quote must enclose a quote-free name (an
# event key, a bracket access)
FIXED_QUOTES = re.compile("\\['\"`\\]\\?|\"\\.\\.\\.\"")


def rule_texts(node, key=None):
    """every string a rule's matching body holds (patterns, regexes), not its
    id, message, metadata or languages"""
    if isinstance(node, dict):
        for k, v in node.items():
            if k not in ("id", "message", "metadata", "languages", "severity"):
                yield from rule_texts(v, k)
    elif isinstance(node, list):
        for v in node:
            yield from rule_texts(v, key)
    elif isinstance(node, str):
        yield node


def surface_words(path):
    """each dotted part of each surface id, an event's key decoded (`event:data` -> data)"""
    from common import load_surface
    from lang.javascript import _decoded
    out = set()
    for sid in load_surface(path):
        for part in sid.split("."):
            out |= set(re.findall(r"[A-Za-z_$][A-Za-z0-9_$]*", _decoded(part[len("event:"):])
                                  if part.startswith("event:") else part))
    return out


def off_form_text(rules, surface):
    """[(rule id, token, text)]: the tokens of the rules' pattern text that are
    neither fixed form text nor a part of a surface id"""
    words = surface_words(surface) | FORM_WORDS | GUARD_MODULE_WORDS
    out = []
    for r in rules:
        for text in rule_texts(r):
            rest = re.sub(r"""(["'])([^"'`]*)\1""", r" \2 ", FIXED_QUOTES.sub(" ", METAVARIABLE.sub(" ", text)))
            if re.search(r"""["'`]""", rest):
                out.append((r["id"], "quote", text))
            # a lone `$` is a regex anchor, not a name; a `$`-initial token is not form text
            for tok in re.findall(r"[A-Za-z_$][A-Za-z0-9_$]*", rest):
                if tok != "$" and (tok.startswith("$") or tok not in words):
                    out.append((r["id"], tok, text))
    return out


HOSTILE_MAP = ROOT / "tests" / "tools" / "fixtures" / "express-map" / "generate" / "hostile" / "javascript-ext-express.yaml"


class ExpressRules(unittest.TestCase):
    """express-map C45, C17 (TEX4): the Express map's rules"""

    def test_EX_E24_ids_carry_the_stem_and_rule_text_is_form_text_or_surface_ids(self):
        with tmpdir() as d:
            d = pathlib.Path(d)
            stem = generate.build(EXPRESS_MAP, d)
            rules = [r for f in sorted((d / "rules" / stem).glob("*.yaml"))
                     for r in yaml.safe_load(f.read_text())["rules"]]
        self.assertEqual(stem, STEM)
        # 9 entries, one with two labels: the rules reload with that count
        self.assertEqual(len(rules), 10)
        ids = [r["id"] for r in rules]
        self.assertEqual([i for i in ids if not i.startswith("poi-javascript-ext-express-")], [])
        self.assertIn("poi-javascript-ext-express-source-http-request--express-Request-body", ids)
        node_ids = {i for f in (ROOT / "rules" / "javascript").glob("*.yaml")
                    for i in re.findall(r"^- id: (\S+)", f.read_text(), re.M)}
        self.assertGreater(len(node_ids), 1000)
        self.assertEqual(set(ids) & node_ids, set())
        self.assertEqual(off_form_text(rules, EXPRESS_SURFACE), [])

    @needs_engine
    def test_EX_E24_every_rule_has_a_positive_and_every_generated_fixture_passes(self):
        with tmpdir() as d:
            passed, failed, untested = rule_tests(EXPRESS_MAP, pathlib.Path(d))
        self.assertEqual(([f[:1500] for f in failed], untested), ([], []))
        self.assertGreater(passed, 0)

    def test_EX_E24_a_member_spelled_as_a_metavariable_or_holding_a_quote_fails_the_property(self):
        with tmpdir() as d:
            d = pathlib.Path(d)
            stem = generate.build(HOSTILE_MAP, d)
            rules = [r for f in sorted((d / "rules" / stem).glob("*.yaml"))
                     for r in yaml.safe_load(f.read_text())["rules"]]
        off = {rid for rid, _, _ in off_form_text(rules, "tests/tools/fixtures/express-map/generate/hostile/surface.txt")}
        self.assertEqual(off, {r["id"] for r in rules})
        self.assertEqual(len(off), 2)

    def test_EX_E24_no_two_express_surface_ids_give_one_rule_id(self):
        from common import load_surface
        lab = {"role": "source", "facet": "http-request"}
        rids = {}
        for api in load_surface(EXPRESS_SURFACE):
            rid = generate.rule_id("javascript", lab, api, stem=STEM)
            self.assertRegex(rid, r"^poi-javascript-ext-express-source-http-request--[A-Za-z0-9_-]+$", api)
            self.assertNotIn(rid, rids, (api, rids.get(rid)))
            rids[rid] = api
        self.assertEqual(len(rids), 394)
        # the stem keeps the JS encoding (C62), keyed on the language, not the stem
        self.assertEqual(generate.rule_id("javascript", lab, "express.Request.event:data", stem=STEM),
                         "poi-javascript-ext-express-source-http-request--express-Request-event_cdata")
        self.assertEqual(generate.rule_id("go", lab, "github.com/gorilla/mux.Vars"),
                         "poi-go-source-http-request--github-com_gorilla_mux-Vars")


COMMITTED_EXPRESS_MAP = ROOT / "maps" / "javascript-ext-express.yaml"


def tree(d):
    """{path relative to d: text} of every file under d"""
    return {str(p.relative_to(d)): p.read_text() for p in sorted(pathlib.Path(d).rglob("*")) if p.is_file()}


class ExpressMap(unittest.TestCase):
    """express-map slice 4: the committed Express map's generated outputs (C45, C77)"""

    def test_EX_E25_make_generate_writes_the_express_rules_and_fixtures_under_the_stem(self):
        doc = yaml.safe_load(COMMITTED_EXPRESS_MAP.read_text())
        roles = sorted({lab["role"] for e in doc["entries"] for lab in (e.get("roles") or [e])})
        self.assertGreater(len(roles), 1)
        with tmpdir() as d:
            d = pathlib.Path(d)
            stem = generate.build(COMMITTED_EXPRESS_MAP, d)
            rules, fixtures = tree(d / "rules" / stem), tree(d / "tests" / stem / "generated")
        self.assertEqual(stem, STEM)
        # one rule file per role, one generated fixture directory per role, each file of
        # which is what `make generate` committed, byte for byte
        self.assertEqual(sorted(rules), [f"poi-{r}.yaml" for r in roles])
        self.assertEqual(sorted({f.split("/")[0] for f in fixtures}), [f"poi-{r}" for r in roles])
        self.assertEqual(tree(ROOT / "rules" / STEM), rules)
        self.assertEqual(tree(ROOT / "tests" / STEM / "generated"), fixtures)
        ids = [i for t in rules.values() for i in re.findall(r"^- id: (\S+)", t, re.M)]
        self.assertEqual(len(ids), sum(len(e.get("roles") or [e]) for e in doc["entries"]))
        self.assertEqual([i for i in ids if not i.startswith("poi-javascript-ext-express-")], [])

    def test_EX_E29_coverage_counts_only_express_surface_ids(self):
        import json, subprocess
        from common import load_surface
        surface = load_surface(EXPRESS_SURFACE)
        r = subprocess.run([sys.executable, str(ROOT / "build/coverage.py"), str(COMMITTED_EXPRESS_MAP), "--check"],
                           cwd=ROOT / "build", capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        cov = json.loads((ROOT / "coverage" / f"{STEM}-coverage.json").read_text())
        s = cov["summary"]
        self.assertEqual(cov["surface"], EXPRESS_SURFACE)
        self.assertEqual(s["symbols"], len(surface))
        self.assertEqual(s["mapped"] + s["excluded"] + s["unreviewed"], len(surface))
        self.assertEqual(sum(n for k in cov["by_kind"].values() for n in k.values()), len(surface))
        self.assertEqual(list(cov["packages"]), ["express"])
        doc = yaml.safe_load(COMMITTED_EXPRESS_MAP.read_text())
        self.assertEqual(s["mapped"], len(doc["entries"]))
        # C93, C94: a glob exclusion covers several ids, so count the ids, from the map and
        # the surface alone, so that an over-reaching glob in coverage.py's excluded_by fails
        import fnmatch
        mapped = {e["api"] for e in doc["entries"]}
        excluded = [i for i in surface if i not in mapped and any(
            fnmatch.fnmatchcase(i, x["match"]) for x in doc.get("exclusions") or [])]
        self.assertEqual(s["excluded"], len(excluded))
        for state in ("mapped", "excluded", "unreviewed"):
            r = subprocess.run([sys.executable, str(ROOT / "build/coverage.py"), str(COMMITTED_EXPRESS_MAP),
                                "--list", state], cwd=ROOT / "build", capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)
            listed = [ln.split("\t")[0] for ln in r.stdout.splitlines()]
            self.assertEqual(len(listed), s[state], state)
            self.assertEqual([i for i in listed if i not in surface or not i.startswith("express")], [], state)


if __name__ == "__main__":
    unittest.main()
