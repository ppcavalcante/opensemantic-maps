"""
build/lang/php.py's forms (php-map 03 `build/lang/php.py` items 1-5; Test plan P21-P31,
P33, P33b, P78, P79): each form generated from a fixture map under
tests/tools/fixtures/php-map/ and run by the engine's rule test against its hand-written
fixture under tests/php/forms/ (lines from evidence/probe-2 and probe-6), and against the
fixtures the generator synthesized for the same map.

The engine tests need the pinned engine; PHP_REQUIRED=1 (make php-test) makes its
absence an error instead of a skip.
"""
import contextlib, json, os, pathlib, re, subprocess, sys, tempfile, time, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
try:
    import yaml
except ImportError:
    raise unittest.SkipTest("needs PyYAML: runs under make unit (.venv)")
sys.path.insert(0, str(ROOT / "build"))
import generate  # noqa: E402
from common import Sym, load_surface  # noqa: E402
from lang import php  # noqa: E402

MAPS = ROOT / "tests" / "tools" / "fixtures" / "php-map"
FORMS = ROOT / "tests" / "php" / "forms"
SCRATCH = ROOT / "scan-results" / "php-map" / "test-lang-php"


def engine():
    """the pinned engine, as tools/_common.sh resolves it, or None"""
    r = subprocess.run(["bash", "-c", "source tools/_common.sh; resolve_engine"], cwd=ROOT,
                       capture_output=True, text=True)
    path = r.stdout.strip()
    return path if r.returncode == 0 and os.access(path, os.X_OK) else None


ENGINE = engine()
if ENGINE is None and os.environ.get("PHP_REQUIRED"):
    raise RuntimeError("PHP_REQUIRED=1 and the pinned engine is absent")
needs_engine = unittest.skipUnless(ENGINE, "needs the pinned engine")


@contextlib.contextmanager
def forms(**values):
    """php.FORMS with `values` set, restored after; also a test decorator, so each test
    names the forms it checks rather than reading the committed default (C135)"""
    old = dict(php.FORMS)
    php.FORMS.update(values)
    try:
        yield
    finally:
        php.FORMS.clear()
        php.FORMS.update(old)


def generated(map_name, d):
    """generate the fixture map into `d` -> (one rule file holding every rule, [(role rule file, its
    synthesized fixture)])"""
    stem = generate.build(MAPS / map_name, d)
    rules, pairs = [], []
    for f in sorted((d / "rules" / stem).glob("poi-*.yaml")):
        rules += yaml.safe_load(f.read_text())["rules"]
        pairs += [(f, fx) for fx in sorted((d / "tests" / stem / "generated" / f.stem).iterdir())]
    every = d / "every.yaml"
    every.write_text(generate.dump_rules(rules))
    return every, pairs


def rule_test(config, fixture):
    """the engine's rule test of one config against one fixture -> (passed, output)"""
    p = subprocess.run([ENGINE, "scan", "--test", "--timeout", "0", "--config", str(config), str(fixture)],
                       capture_output=True, text=True, timeout=600)
    out = p.stdout + p.stderr
    return "All tests passed" in out, out[-3000:]


def scan(config, *targets, timeout=600):
    """the engine's JSON scan with the always-on flags -> the parsed JSON"""
    p = subprocess.run([ENGINE, "scan", "--json", "--timeout", "0", "--taint-interfile", "--taint-interfile-depth=-1",
                        "--dataflow-traces", "--output-enclosing-context", "--config", str(config),
                        *map(str, targets)], capture_output=True, text=True, timeout=timeout)
    return json.loads(p.stdout)


def scratch():
    SCRATCH.mkdir(parents=True, exist_ok=True)
    return tempfile.TemporaryDirectory(dir=SCRATCH)


class RuleTests(unittest.TestCase):

    def forms_pass(self, map_name, *fixtures):
        """the map's rules pass the rule test on each hand-written fixture and on every synthesized
        one -> the rule file holding every rule's text"""
        with scratch() as d:
            every, pairs = generated(map_name, pathlib.Path(d))
            for fx in fixtures:
                ok, out = rule_test(every, FORMS / fx)
                self.assertTrue(ok, f"{fx}:\n{out}")
            self.assertTrue(pairs, map_name)
            for rules, fx in pairs:
                ok, out = rule_test(rules, fx)
                self.assertTrue(ok, f"{fx.name} (synthesized):\n{fx.read_text()}\n{out}")
            return every.read_text()

    @needs_engine
    @forms(function="regex", method="regex", guards=True)     # the forms these rows were written for (C135)
    def test_PHP_P21_a_function_matches_bare_qualified_and_any_case_but_no_dynamic_or_string_callee(self):
        text = self.forms_pass("forms-functions.yaml", "functions.php")
        self.assertIn("pattern: $F(...)", text)
        with forms(function="literal"):
            text = self.forms_pass("forms-functions.yaml", "functions.php")
        self.assertNotIn("$F(", text)
        self.assertIn("pattern: exec(...)", text)
        self.assertIn("pattern: \\exec(...)", text)


    @needs_engine
    @forms(function="literal", method="literal", guards=False)
    def test_PHP_C135_the_literal_form_writes_exit_die_and_clone_unqualified_only_and_the_engine_loads_them(self):
        # Core.die is refused since C139 (test_PHP_C139_generating_core_die_is_refused), and
        # Core.exit takes the $F form (test_PHP_C139_…), so neither is written as `\\name(...)`
        entries = [{"api": a, "role": "sink", "facet": "process-exec"} for a in ("Core.exit", "Core.clone", "standard.exec")]
        with scratch() as d:
            d = pathlib.Path(d)
            m = d / "keywords.yaml"
            m.write_text(yaml.safe_dump({"lang": "php", "surface": "coverage/php-api-surface.txt", "entries": entries}))
            stem = generate.build(m, d)
            rules, pairs = [], []
            for f in sorted((d / "rules" / stem).glob("poi-*.yaml")):
                rules += yaml.safe_load(f.read_text())["rules"]
                pairs += [(f, fx) for fx in sorted((d / "tests" / stem / "generated" / f.stem).iterdir())]
            text = generate.dump_rules(rules)
            self.assertIn("pattern: clone(...)", text)
            for name in ("exit", "die", "clone"):
                self.assertNotIn(f"\\{name}(", text, f"{name}: the engine refuses the qualified spelling (C135)")
            self.assertIn("pattern: \\exec(...)", text)      # every other name keeps both spellings
            every = d / "every.yaml"
            every.write_text(text)
            target = d / "t.php"
            target.write_text("<?php\nfunction f($x) {\n  exit(1);\n  $o = clone($x);\n  exec($x);\n}\n")
            out = scan(every, target)
            self.assertEqual(out["errors"], [], "the engine reloads every rule")
            got = {(r["check_id"].rsplit("--", 1)[-1], r["start"]["line"]) for r in out["results"]}
            self.assertLessEqual({("Core-exit", 3), ("Core-clone", 4), ("standard-exec", 5)}, got)
            self.assertTrue(pairs)
            for rf, fx in pairs:
                ok, out = rule_test(rf, fx)
                self.assertTrue(ok, f"{fx.name} (synthesized):\n{fx.read_text()}\n{out}")

    @needs_engine
    def test_PHP_C139_language_exit_and_core_exit_mark_die_in_a_file_that_never_says_exit(self):
        # PHP's `die` is `exit`, and the engine reads both as one construct. Its literal pattern
        # `exit(...)` skips a file that never holds the text `exit` (pinned with a hand rule), so
        # both entries are written as `$F(...)` + `(?i)^exit$` whatever FORMS says (C139)
        die_only = "<?php\nfunction f() {\n  die(1);\n}\nfunction g() {\n  die;\n}\nfunction h() {\n  print('x') or die();\n}\n"
        with scratch() as d:
            d = pathlib.Path(d)
            target = d / "t.php"
            target.write_text(die_only)
            hand = d / "hand.yaml"
            hand.write_text("rules:\n- id: literal-exit\n  languages: [php]\n  severity: INFO\n  message: m\n  pattern: exit(...)\n")
            self.assertEqual(scan(hand, target)["results"], [], "the literal pattern's trap")
            entries = [{"api": a, "role": "sink", "facet": "process-exec"} for a in ("language.exit", "Core.exit")]
            for fn in ("regex", "literal"):
                with self.subTest(function=fn), forms(function=fn):
                    sub = d / fn
                    sub.mkdir()
                    m = sub / "exit.yaml"
                    m.write_text(yaml.safe_dump({"lang": "php", "surface": "coverage/php-api-surface.txt", "entries": entries}))
                    stem = generate.build(m, sub)
                    rf = sub / "rules" / stem / "poi-sink.yaml"
                    text = rf.read_text()
                    self.assertNotIn("pattern: exit(...)", text)
                    self.assertEqual(text.count("regex: (?i)^exit$"), 2, text)
                    out = scan(rf, target)
                    self.assertEqual(out["errors"], [])
                    got = {(r["check_id"].rsplit("--", 1)[-1], r["start"]["line"]) for r in out["results"]}
                    self.assertEqual(got, {(i, n) for i in ("language-exit", "Core-exit") for n in (3, 6, 9)})
                    fxs = sorted((sub / "tests" / stem / "generated" / "poi-sink").iterdir())
                    self.assertTrue(fxs)
                    for fx in fxs:
                        ok, o = rule_test(rf, fx)
                        self.assertTrue(ok, f"{fx.name} (synthesized):\n{fx.read_text()}\n{o}")
                        self.assertIn("die(", fx.read_text())

    def test_PHP_C139_generating_core_die_is_refused(self):
        sym = load_surface("coverage/php-api-surface.txt")["Core.die"]
        idx = php.Index(load_surface("coverage/php-api-surface.txt"))
        for fn in ("regex", "literal"):
            with self.subTest(function=fn), forms(function=fn):
                with self.assertRaises(ValueError) as cm:
                    php.matching(sym, [("sink", "process-exec")], idx)
                self.assertIn("Core.die: the engine reads `die` as `exit`", str(cm.exception))
                self.assertIn("language.exit", str(cm.exception))

    @needs_engine
    @forms(function="regex", method="regex", guards=True)     # the forms these rows were written for (C135)
    def test_PHP_P22_a_superglobal_read_is_a_point_and_a_write_target_is_not(self):
        text = self.forms_pass("forms-superglobals.yaml", "superglobals.php", "superglobals-b.php", "superglobals-c.php")
        self.assertIn("focus-metavariable: $L", text)

    @needs_engine
    @forms(function="regex", method="regex", guards=True)     # the forms these rows were written for (C135)
    def test_PHP_P23_echo_and_print_are_sites_unless_every_operand_is_a_plain_string_literal(self):
        text = self.forms_pass("forms-echo-print.yaml", "echo-print.php", "echo-print-esc.php", "echo-print-tpl.php",
                               "echo-print-fn.php", "echo-print-folded.php", "echo-print-doc.php")
        self.assertEqual(text.count("constant_propagation: false"), 2)

    @needs_engine
    @forms(function="regex", method="regex", guards=True)     # the forms these rows were written for (C135)
    def test_PHP_P24_a_typed_receiver_matches_both_spellings_any_method_case_and_its_bases_subclasses(self):
        text = self.forms_pass("forms-typed.yaml", "typed.php", "catch-finally.php", "catch-alias.php")
        self.assertIn("- \\Pdo\\Mysql", text)              # the bases= closure, as metavariable-type types
        with forms(method="literal"):
            text = self.forms_pass("forms-typed.yaml", "typed-literal.php")
        self.assertNotIn("$M(", text)

    @needs_engine
    @forms(function="regex", method="regex", guards=True)     # the forms these rows were written for (C135)
    def test_PHP_C24_via_ctor_reaches_a_local_the_constructor_initialised_and_no_typed_parameter(self):
        text = self.forms_pass("forms-ctor.yaml", "ctor.php")
        self.assertIn("$S = new PDO(...);", text)
        self.assertNotIn("metavariable: $X", text)       # the typed branch's receiver

    @needs_engine
    @forms(function="regex", method="regex", guards=True)     # the forms these rows were written for (C135)
    def test_PHP_C24_a_qualified_class_name_matches_in_any_letter_case(self):
        self.forms_pass("forms-case.yaml", "qualified-case.php")

    @needs_engine
    @forms(function="regex", method="regex", guards=True)     # the forms these rows were written for (C135)
    def test_PHP_P25_static_calls_and_class_forms_match_both_spellings_and_subclass_declarations(self):
        self.forms_pass("forms-static-new.yaml", "static-new.php")

    @needs_engine
    @forms(function="regex", method="regex", guards=True)     # the forms these rows were written for (C135)
    def test_PHP_P26_a_typed_or_promoted_property_receiver_is_linked_by_its_name(self):
        text = self.forms_pass("forms-query.yaml", "typed-property.php", "typed-property-default.php")
        self.assertIn('str($P) == f"${$Q}"', text)

    @needs_engine
    @forms(function="regex", method="regex", guards=True)     # the forms these rows were written for (C135)
    def test_PHP_P27_parent_calls_in_a_direct_or_same_file_indirect_subclass_are_points(self):
        text = self.forms_pass("forms-query.yaml", "parent.php", "parent-indirect.php")
        self.assertIn("class $A extends PDO { ... }", text)

    @needs_engine
    @forms(function="regex", method="regex", guards=True)     # the forms these rows were written for (C135)
    def test_PHP_P28_an_include_with_skip_literal_is_a_point_only_on_a_dynamic_operand_and_each_construct_matches(self):
        self.forms_pass("forms-include-dynamic.yaml", "include-dynamic.php")
        self.forms_pass("forms-constructs.yaml", "constructs.php")
        surface = load_surface("coverage/php-api-surface.txt")
        idx = php.Index(surface)
        for api in ("standard.exec", "language.eval", "language.echo"):
            with self.subTest(api=api), self.assertRaisesRegex(ValueError, "skip_literal"):
                idx.bind_entries([{"api": api, "role": "sink", "facet": "code-eval", "skip_literal": [0]}])
        with self.assertRaisesRegex(ValueError, r"skip_literal \[1\]"):
            idx.bind_entries([{"api": "language.include", "role": "sink", "facet": "code-eval", "skip_literal": [1]}])

    @needs_engine
    @forms(function="regex", method="regex", guards=True)     # the forms these rows were written for (C135)
    def test_PHP_P29_a_stream_url_constant_at_a_path_argument_is_a_point_of_its_longest_row(self):
        text = self.forms_pass("forms-streams.yaml", "streams.php", "streams-named.php")
        self.assertIn("regex: (?i)^php://(?!input)", text)

    @needs_engine
    @forms(function="regex", method="regex", guards=True)     # the forms these rows were written for (C135)
    def test_PHP_P33_a_receiver_typed_as_a_subclass_that_inherits_the_member_is_a_point(self):
        surface = load_surface("coverage/php-api-surface.txt")
        idx = php.Index(surface)
        self.assertNotIn("SPL.SplTempFileObject.fread", surface)      # chosen so: not redeclared
        self.assertIn("SPL.SplTempFileObject", idx.subclasses("SPL.SplFileObject", "fread"))
        self.forms_pass("forms-subclasses.yaml", "subclasses.php")

    @needs_engine
    @forms(function="regex", method="regex", guards=True)     # the forms these rows were written for (C135)
    def test_PHP_P33b_a_subclass_that_redeclares_the_member_stops_the_branch(self):
        surface = load_surface("coverage/php-api-surface.txt")
        self.assertIn("SPL.SplTempFileObject.__construct", surface)
        self.assertNotIn("SPL.SplTempFileObject", php.Index(surface).subclasses("SPL.SplFileObject", "__construct"))
        self.forms_pass("forms-subclasses.yaml", "subclasses.php")
        fixture = php.Index(load_surface("tests/tools/fixtures/php-map/spl-surface.txt"))
        self.assertEqual(fixture.subclasses("SPL.SplFileObject", "FGETS"), ["SPL.SplFileObject"])
        self.forms_pass("forms-subclasses-redeclared.yaml", "subclasses-redeclared.php")

    @needs_engine
    @forms(function="regex", method="regex", guards=True)     # the forms these rows were written for (C135)
    def test_PHP_C124_a_merged_method_row_gets_the_property_form_as_well(self):
        rows = [ln.split("\t") for ln in (ROOT / "coverage/php-api-surface.txt").read_text().splitlines()
                if ln.startswith(("mysqli.mysqli.stat\t", "mysqli.mysqli.query\t"))]
        self.assertEqual({r[0]: "also=property" in r[4].split(";") for r in rows},
                         {"mysqli.mysqli.stat": True, "mysqli.mysqli.query": False})
        text = self.forms_pass("forms-merged.yaml", "merged.php")
        self.assertIn("pattern: $X->$N", text)

    @needs_engine
    @forms(function="regex", method="regex", guards=True)     # the forms these rows were written for (C135)
    def test_PHP_P78_file_text_cannot_hide_a_point(self):
        cases = sorted(FORMS.glob("guard-evasion-*.php"))
        self.assertEqual([f.stem[-1] for f in cases], list("abcdefghijklmn"))
        self.forms_pass("forms-guard.yaml", *(f.name for f in cases))
        with scratch() as d:
            every, _ = generated("forms-guard.yaml", pathlib.Path(d))
            out = scan(every, *cases)
        self.assertEqual(out["errors"], [])
        got = {(pathlib.Path(r["path"]).stem[-1], r["check_id"].rsplit(".", 1)[-1]) for r in out["results"]}
        pdo = "poi-php-sink-sql--PDO-PDO"
        self.assertEqual({c for c, rule in got if rule == pdo}, set("abcegijklmn"))

    @needs_engine
    @forms(function="regex", method="regex", guards=True)     # the forms these rows were written for (C135)
    def test_PHP_P30_no_namespace_pattern_and_the_guard_sits_only_on_unqualified_class_branches(self):
        word = re.compile(r"(?i)\bnamespace\b")
        for sym, body in every_body():
            for key, v in strings(body):
                if key == "pattern-not-regex":
                    self.assertEqual(sym.kind, "class", f"{sym.id}: a file-text guard off a class rule (C71)")
                elif word.search(v):
                    # surface text, re.escape'd: soap.SoapHeader's property `namespace` (C36)
                    self.assertEqual((key, sym.kind, sym.member), ("regex", "property", "namespace"), sym.id)
            if sym.kind == "class":
                guarded = [b["patterns"] for b in body["pattern-either"]
                           if any("pattern-not-regex" in c for c in b["patterns"])]
                self.assertEqual(len(guarded), 3, sym.id)
                for b in guarded:
                    text = json.dumps(b[:2])
                    self.assertNotIn("\\\\" + sym.name, text, f"{sym.id}: a guard on a qualified branch (C80)")
                    self.assertNotIn("(?i)^\\\\\\\\", text, sym.id)
        with forms(guards=False):
            self.assertFalse([sym.id for sym, body in every_body()
                              if any(k == "pattern-not-regex" for k, _ in strings(body))])
        good = php._guard("PDO")
        self.assertIn("(?!.*?\\buse\\b[^;]{0,4096}?\\bPDO\\b)", good)
        self.assertEqual(php.check_guard(good), good)
        for bad in (good.replace("\\A", "", 1), good.replace("{0,4096}?", "*?", 1), good.replace("\\s++", "\\s+", 1),
                    good.replace("\\s*+", "\\s*", 1), good.replace("\\buse\\b", "^\\s*+use\\b", 1)):
            self.assertNotEqual(bad, good)
            with self.assertRaises(ValueError, msg=bad):
                php.check_guard(bad)
        self.forms_pass("forms-guard.yaml", "namespace-block.php")
        with scratch() as d:
            every, _ = generated("forms-guard.yaml", pathlib.Path(d))
            out = scan(every, FORMS / "namespace-block.php")
        self.assertEqual(out["errors"], [])
        self.assertEqual([r["check_id"].rsplit(".", 1)[-1] for r in out["results"]],
                         ["poi-php-sink-process-exec--standard-exec"])

    @needs_engine
    @forms(function="regex", method="regex", guards=True)     # the forms these rows were written for (C135)
    def test_PHP_P79_the_guard_stays_fast_and_its_size_limit_over_reports(self):
        head, tail = "<?php namespace App;\n", "new PDO($d);\n"
        files = {"blank-2mb": (head + "\n" * 2_000_000 + tail, 1),
                 "use-comment": (head + "/*\n" + "use a,\n" * 50_000 + "*/\n" + tail, 1),
                 "string-1mb": (head + "$s = '" + "x" * 1_000_000 + "';\n" + tail, 1),
                 "blank-300kb": (head + "\n" * 300_000 + tail, 0)}
        with scratch() as d:
            d = pathlib.Path(d)
            every, _ = generated("forms-guard.yaml", d)
            for name, (text, want) in files.items():
                (d / f"{name}.php").write_text(text)
                t0 = time.monotonic()
                p = subprocess.run([sys.executable, str(ROOT / "tools/limit.py"), "--seconds", "120", "--", ENGINE,
                                    "scan", "--json", "--timeout", "0", "--taint-interfile", "--taint-interfile-depth=-1",
                                    "--dataflow-traces", "--output-enclosing-context", "--config", str(every),
                                    str(d / f"{name}.php")], capture_output=True, text=True)
                took = time.monotonic() - t0
                print(f"p79: {name} {took:.2f} s")
                self.assertEqual(p.returncode, 0, f"{name}: exit {p.returncode} after {took:.2f} s\n{p.stderr[-2000:]}")
                # 15x the slowest clean scan measured (2.12 s at load about 24): C72's quadratic `^\s*use\s[^;]*`
                # takes 101.6 s on blank-300kb, inside limit.py's 120 s (slice-2 fix round)
                self.assertLess(took, 30, f"{name}: {took:.2f} s")
                out = json.loads(p.stdout)
                self.assertEqual(out["errors"], [], name)
                pdo = [r for r in out["results"] if r["check_id"].endswith("poi-php-sink-sql--PDO-PDO")]
                self.assertEqual(len(pdo), want, name)

    @forms(function="regex", method="regex", guards=True)     # the forms these rows were written for (C135)
    def test_PHP_P31_surface_text_is_escaped_regex_text_or_a_grammar_checked_name(self):
        metavariables = {"$A", "$A0", "$B", "$C", "$D", "$E", "$F", "$G", "$H", "$I", "$I0", "$K", "$L", "$M", "$N", "$O", "$P",
                         "$Q", "$R", "$S", "$T", "$V", "$X", "$Z", "$this"}
        qname = re.compile(r"\\?[A-Za-z_][A-Za-z0-9_]*(?:\\[A-Za-z_][A-Za-z0-9_]*)*")
        n = 0
        for sym, body in every_body():
            n += 1
            for key, v in strings(body):
                if key in PATTERN_KEYS:
                    self.assertLessEqual(set(re.findall(r"\$[A-Za-z_][A-Za-z0-9_]*", v)), metavariables, sym.id)
                    self.assertNotIn("'", v, sym.id)
                    self.assertEqual(re.sub(r'"\.\.\."|"\$S"', "", v).count('"'), 0, sym.id)
                elif key == "types":
                    self.assertRegex(v, "^" + qname.pattern + "$", sym.id)
                elif key in ("regex", "pattern-not-regex"):
                    # PCRE's `\z` (end of subject) is `\Z` in Python's re before 3.14 (release slice 6, C23)
                    re.compile(v if sys.version_info >= (3, 14) else re.sub(r"(?<!\\)((?:\\\\)*)\\z", r"\1\\Z", v))
        self.assertGreater(n, 5000)
        for hostile in ("Foo$X", "A...B", "A'B"):
            rows = {"standard." + hostile: ("class", hostile),
                    f"standard.{hostile}.query": ("method", hostile + ".query"),
                    f"standard.{hostile}.conn": ("property", hostile + ".conn"),
                    "standard.f" + hostile: ("function", "f" + hostile)}
            surface = {}
            for sid, (kind, name) in rows.items():
                surface[sid] = Sym(sid, kind, "php7.4", "-", "-", {"standard"})
                surface[sid].name = name
            idx = php.Index(surface)
            for sid in list(rows)[:3]:
                with self.assertRaises(ValueError, msg=sid):
                    php.matching(surface[sid], LABEL, idx)
            fn = php.matching(surface["standard.f" + hostile], LABEL, idx)   # the name only as regex text
            self.assertEqual([v for k, v in strings(fn) if k == "regex"], [php._function_regex("f" + hostile)])
            self.assertNotIn(hostile, json.dumps([v for k, v in strings(fn) if k in PATTERN_KEYS]))
            with forms(function="literal"), self.assertRaises(ValueError):
                php.matching(surface["standard.f" + hostile], LABEL, idx)


LABEL = {"role": "sink", "facet": "sql"}
PATTERN_KEYS = ("pattern", "pattern-inside", "pattern-not", "pattern-not-inside")


def strings(node, key=None):
    """every (key, string) in a rule body, a list item taking its list's key"""
    if isinstance(node, dict):
        for k, v in node.items():
            yield from strings(v, k)
    elif isinstance(node, list):
        for v in node:
            yield from strings(v, key)
    elif isinstance(node, str):
        yield key, node


def every_body():
    """(sym, php.matching body) for every pinned surface item of a kind with a form; the
    include constructs bound with skip_literal [0], so the dynamic form is among them.
    Interface and enum rows have no designed form and are refused, and so is Core.die (C139)"""
    surface = load_surface("coverage/php-api-surface.txt")
    idx = php.Index(surface)
    idx.bind_entries([{"api": f"language.{k}", "skip_literal": [0]} for k in php.INCLUDES])
    for sym in surface.values():
        if sym.kind in ("interface", "trait", "enum") or sym.id == "Core.die":
            with unittest.TestCase().assertRaises(ValueError):
                php.matching(sym, LABEL, idx)
            continue
        yield sym, php.matching(sym, LABEL, idx)


if __name__ == "__main__":
    unittest.main()
