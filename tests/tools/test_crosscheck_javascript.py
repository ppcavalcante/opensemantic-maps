"""
docs/plans/js-map/evidence/crosscheck-javascript.py (js-map T51, C6 (4),
C128 (6)): the names Opengrep's bundled JavaScript and TypeScript rules use,
resolved against the JS surface and map into the classes `classified`,
`ambiguous` and `absent`, on fixture rules directories.

Each test runs the script through its command line, as the witness runs it on
../opengrep/tests/semgrep-rules/{javascript,typescript}, with the committed
surface and a fixed scratch map (MAP_TEXT, written once per run), so the
expected states do not move with maps/javascript.yaml. Every expected id and
state below was read by hand from coverage/javascript-api-surface.txt and
MAP_TEXT, not computed the way the script computes it.

The script needs neither node nor the engine; JS_REQUIRED=1 changes nothing here.
"""
import pathlib, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "docs/plans/js-map/evidence/crosscheck-javascript.py"
PY = str(ROOT / ".venv/bin/python") if (ROOT / ".venv/bin/python").exists() else sys.executable
SURFACE = "coverage/javascript-api-surface.txt"

# mapped: child_process.exec, globalThis.eval; excluded: child_process.execSync
# (exact), every fs.* id at node26 (glob); everything else unreviewed
MAP_TEXT = """\
lang: javascript
surface: coverage/javascript-api-surface.txt
entries:
  - {api: child_process.exec, role: sink, facet: process-exec}
  - {api: globalThis.eval, role: sink, facet: code-eval}
exclusions:
  - {match: child_process.execSync, reason: test}
  - {match: fs.*, as_of: node26, reason: test}
"""
_MAP = {}


def setUpModule():
    _MAP["dir"] = tempfile.TemporaryDirectory()
    _MAP["path"] = pathlib.Path(_MAP["dir"].name) / "javascript.yaml"
    _MAP["path"].write_text(MAP_TEXT)


def tearDownModule():
    _MAP.pop("dir").cleanup()


def rule(body, langs="[javascript, typescript]", rid="r"):
    """one rule file's text: `body` is the rule's pattern keys, indented under the rule"""
    head = (f"rules:\n  - id: {rid}\n    languages: {langs}\n    severity: INFO\n"
            "    message: require('net').connect is never read from a message\n"
            "    metadata: {note: \"os.cpus\"}\n")
    return head + "".join(f"    {l}\n" for l in body.splitlines())


def run(*dirs_files, extra=()):
    """write each {relative path: text} tree under its own rules directory (named
    by the dict's `__dir__`, default `javascript`) and run the script on them"""
    with tempfile.TemporaryDirectory() as d:
        dirs = []
        for tree in dirs_files:
            tree = dict(tree)
            top = pathlib.Path(d) / tree.pop("__dir__", "javascript")
            for rel, text in tree.items():
                (top / rel).parent.mkdir(parents=True, exist_ok=True)
                (top / rel).write_text(text)
            dirs.append(str(top))
        return subprocess.run([PY, str(SCRIPT), "--map", str(_MAP["path"]), "--surface", SURFACE,
                               "--rules", *dirs, *extra], capture_output=True, text=True, cwd=ROOT, timeout=300)


def names(r):
    """the per-name lines: four tab-separated fields"""
    return [l for l in r.stdout.splitlines() if l.count("\t") == 3]


class CrossCheck(unittest.TestCase):

    def ok(self, r):
        self.assertEqual(r.returncode, 0, r.stderr)
        return r

    def test_JS_T51_a_member_through_a_require_binding_is_classified(self):
        r = self.ok(run({"sub/cp.yaml": rule(
            "patterns:\n"
            "  - pattern-inside: |\n"
            "      $MOD = require('child_process')\n"
            "      ...\n"
            "  - pattern: $MOD.exec(...)\n")}))
        self.assertEqual(names(r), ["classified\tchild_process.exec\tjavascript/sub/cp.yaml\tmapped"])
        self.assertEqual(r.stdout.splitlines()[-1], "in-scope names the map cannot classify: 0")

    def test_JS_T51_each_state_shows_and_an_unreviewed_id_counts(self):
        # one binding over two modules (a pattern-either of imports) names each
        # module's member: fs.readFile and fs/promises.readFile; fs/promises has
        # no readFileSync, so that member names fs.readFileSync alone
        r = self.ok(run({"a.yaml": rule(
            "patterns:\n"
            "  - pattern-either:\n"
            "    - pattern-inside: import * as $X from 'child_process'\n"
            "    - pattern-inside: import $F from 'fs'\n"
            "    - pattern-inside: import $F from 'fs/promises'\n"
            "  - pattern-either:\n"
            "    - pattern: $X.fork(...)\n"
            "    - pattern: $X.execSync(...)\n"
            "    - pattern: $F.readFile(...)\n"
            "    - pattern: $F.readFileSync(...)\n"),
            "b.yaml": rule("pattern: |\n  $Y = require(\"child_process\")\n  ...\n  $Y.fork(...)\n")}))
        self.assertEqual(r.stdout.splitlines(), [
            "classified\t5", "ambiguous\t0", "absent\t0", "absent of a surface module\t0",
            "unread: members of an unbound receiver no module has\t0",
            "dropped: open members of an unbound receiver\t0",
            "dropped: members after a call result\t0",
            "classified\tchild_process.execSync\tjavascript/a.yaml\texcluded",
            "classified\tchild_process.fork\tjavascript/a.yaml,javascript/b.yaml\tunreviewed",
            "classified\tfs.readFile\tjavascript/a.yaml\texcluded",
            "classified\tfs.readFileSync\tjavascript/a.yaml\texcluded",
            "classified\tfs/promises.readFile\tjavascript/a.yaml\tunreviewed",
            "in-scope names the map cannot classify: 2",
        ])

    def test_JS_T51_global_names_resolve_through_their_spellings(self):
        # eval: globalThis.eval; Function: globalThis.Function; process.env: the
        # alias of globalThis.NodeJS.Process.env (the deeper reading wins over
        # the global `process` alone); Buffer.from: globalThis.Buffer.from; URL:
        # url.URL's global=URL. document and req are no surface name, and no
        # module has a member `redirect`.
        r = self.ok(run({"g.yaml": rule(
            "pattern-either:\n"
            "  - pattern: eval($X)\n"
            "  - pattern: new Function(...)\n"
            "  - pattern: process.env.SECRET\n"
            "  - pattern: Buffer.from($X)\n"
            "  - pattern: new URL($X)\n"
            "  - pattern: document.write($X)\n"
            "  - pattern: $RES.redirect(req.query)\n")}))
        self.assertEqual(names(r), [
            "classified\tglobalThis.Buffer.from\tjavascript/g.yaml\tunreviewed",
            "classified\tglobalThis.Function\tjavascript/g.yaml\tunreviewed",
            "classified\tglobalThis.NodeJS.Process.env\tjavascript/g.yaml\tunreviewed",
            "classified\tglobalThis.eval\tjavascript/g.yaml\tmapped",
            "classified\turl.URL\tjavascript/g.yaml\tunreviewed",
        ])
        self.assertEqual(r.stdout.splitlines()[-1], "in-scope names the map cannot classify: 4")

    def test_JS_T51_absent_names_say_whether_their_module_is_in_the_surface(self):
        # crypto.createCipher left Node before 22: no surface id, in the surface
        # module crypto, written both bound and literal; express and lodash are
        # no surface module; `node:` is the scheme of the same module and an
        # inline require is a binding of its own. An absent name is disposed of
        # by hand (crosscheck-names.md), so it does not count in the last line.
        r = self.ok(run({"x.yaml": rule(
            "patterns:\n"
            "  - pattern-either:\n"
            "    - pattern-inside: $C = require('crypto')\n"
            "    - pattern-inside: import express from 'express'\n"
            "    - pattern-inside: import {merge} from \"lodash\"\n"
            "  - pattern-either:\n"
            "    - pattern: $C.createCipher(...)\n"
            "    - pattern: crypto.createCipher(...)\n"
            "    - pattern: require('node:child_process').spawn($CMD)\n")}))
        self.assertEqual(r.stdout.splitlines(), [
            "classified\t1", "ambiguous\t0", "absent\t3", "absent of a surface module\t1",
            "unread: members of an unbound receiver no module has\t0",
            "dropped: open members of an unbound receiver\t0",
            "dropped: members after a call result\t0",
            "classified\tchild_process.spawn\tjavascript/x.yaml\tunreviewed",
            "absent\tcrypto.createCipher\tjavascript/x.yaml\tsurface module crypto",
            "absent\texpress\tjavascript/x.yaml\tno surface module",
            "absent\tlodash\tjavascript/x.yaml\tno surface module",
            "in-scope names the map cannot classify: 1",
        ])

    def test_JS_T51_named_imports_and_deep_chains_reach_their_module(self):
        # `import { exec as $E }` and `const { spawn } = require(...)` bind a
        # member; the import alone names it too (execFile is never called).
        # a member reached through a deep chain on the binding (`.readFileSync`
        # after any depth) is read at the first.
        r = self.ok(run({"n.yaml": rule(
            "pattern-either:\n"
            "  - pattern: |\n"
            "      import { exec as $E, execFile } from 'child_process'\n"
            "      ...\n"
            "      $E($CMD)\n"
            "  - pattern: |\n"
            "      const { spawn } = require('child_process')\n"
            "      ...\n"
            "      spawn($CMD)\n"
            "  - pattern: |\n"
            "      $FSM = require('fs')\n"
            "      ...\n"
            "      $FSM. ... .readFileSync($P)\n")}))
        self.assertEqual(names(r), [
            "classified\tchild_process.exec\tjavascript/n.yaml\tmapped",
            "classified\tchild_process.execFile\tjavascript/n.yaml\tunreviewed",
            "classified\tchild_process.spawn\tjavascript/n.yaml\tunreviewed",
            "classified\tfs.readFileSync\tjavascript/n.yaml\texcluded",
        ])

    def test_JS_T51_a_member_of_an_unbound_receiver_is_ambiguous(self):
        # $C, $X and $D are bound to no module: their members are read against
        # every module's own members (never globalThis's), as `$ANY.<member>`,
        # and ambiguous even with one candidate, since the receiver is open.
        # crypto.createHash is unreviewed, http.get and https.get too,
        # child_process.exec mapped. No module has a member `final`: unread.
        r = self.ok(run({"u.yaml": rule(
            "pattern-either:\n"
            "  - pattern: $C.createHash(\"md5\")\n"
            "  - pattern: $X.get($URL)\n"
            "  - pattern: $C.exec($CMD)\n"
            "  - pattern: $D.final()\n")}))
        self.assertEqual(r.stdout.splitlines(), [
            "classified\t0", "ambiguous\t3", "absent\t0", "absent of a surface module\t0",
            "unread: members of an unbound receiver no module has\t1",
            "dropped: open members of an unbound receiver\t0",
            "dropped: members after a call result\t0",
            "ambiguous\t$ANY.createHash\tjavascript/u.yaml\tcrypto.createHash=unreviewed",
            "ambiguous\t$ANY.exec\tjavascript/u.yaml\tchild_process.exec=mapped",
            "ambiguous\t$ANY.get\tjavascript/u.yaml\thttp.get=unreviewed,https.get=unreviewed",
            "in-scope names the map cannot classify: 2",
        ])

    def test_JS_T51_metavariable_names_take_their_regex_values(self):
        # a metavariable-regex that is a plain alternation gives the
        # metavariable its values: a member ($EXEC), a module ($IMPORT) or a
        # global ($DECODE). Any other regex ($F's) leaves the member open: the
        # name is every member of the module, `punycode.*`, its 6 ids being
        # decode, encode, toASCII, toUnicode, ucs2 and version.
        r = self.ok(run({"v.yaml": rule(
            "pattern-either:\n"
            "  - patterns:\n"
            "    - pattern: |\n"
            "        $MOD = require('child_process')\n"
            "        ...\n"
            "        $MOD.$EXEC($X)\n"
            "    - metavariable-regex:\n"
            "        metavariable: $EXEC\n"
            "        regex: ^(exec|execSync)$\n"
            "  - patterns:\n"
            "    - pattern-inside: $S = require('$IMPORT')\n"
            "    - metavariable-regex:\n"
            "        metavariable: $IMPORT\n"
            "        regex: ^(left-pad|is-odd)$\n"
            "  - patterns:\n"
            "    - pattern: $DECODE($X)\n"
            "    - metavariable-regex: {metavariable: $DECODE, regex: (unescape|decodeURIComponent)}\n"
            "  - patterns:\n"
            "    - pattern: |\n"
            "        import * as $P from 'punycode'\n"
            "        ...\n"
            "        $P.$F($X)\n"
            "    - metavariable-regex: {metavariable: $F, regex: '^[a-z]\\w*$'}\n")}))
        self.assertEqual(names(r), [
            "classified\tchild_process.exec\tjavascript/v.yaml\tmapped",
            "classified\tchild_process.execSync\tjavascript/v.yaml\texcluded",
            "classified\tglobalThis.decodeURIComponent\tjavascript/v.yaml\tunreviewed",
            "classified\tglobalThis.unescape\tjavascript/v.yaml\tunreviewed",
            "classified\tpunycode.*\tjavascript/v.yaml\t6 ids: mapped 0, excluded 0, unreviewed 6",
            "absent\tis-odd\tjavascript/v.yaml\tno surface module",
            "absent\tleft-pad\tjavascript/v.yaml\tno surface module",
        ])
        self.assertEqual(r.stdout.splitlines()[-1], "in-scope names the map cannot classify: 3")

    def test_JS_T51_unread_lists_each_unbound_member_no_module_has(self):
        # --unread lists the members the count line counts, three fields, so no
        # per-name filter takes them: `final` is no module's member, but 21
        # surface ids end in it (crypto.Cipher.final, …); `redirect` none.
        tree = {"u.yaml": rule("pattern-either:\n  - pattern: $D.final()\n  - pattern: $R.redirect($U)\n"),
                "w.yaml": rule("pattern: $D.final($X)\n")}
        plain = self.ok(run(tree))
        listed = self.ok(run(tree, extra=["--unread"]))
        self.assertNotIn("unread\t", plain.stdout)
        extra = [l for l in listed.stdout.splitlines() if l not in plain.stdout.splitlines()]
        self.assertEqual(extra, [
            "unread\tfinal (21 surface ids end in it)\tjavascript/u.yaml,javascript/w.yaml",
            "unread\tredirect (0 surface ids end in it)\tjavascript/u.yaml",
        ])

    def test_JS_T51_each_rules_directory_and_language_spelling_is_read(self):
        # two directories, each file shown under its directory's name; a
        # scalar `languages: ts` counts; a python rule is never read
        r = self.ok(run({"a.yaml": rule("pattern: eval($X)\n", langs="js")},
                        {"__dir__": "typescript", "b/c.yml": rule("pattern: eval($X)\n", langs="ts"),
                         "py.yaml": rule("pattern: new Function($X)\n", langs="[python]")}))
        self.assertEqual(names(r), ["classified\tglobalThis.eval\tjavascript/a.yaml,typescript/b/c.yml\tmapped"])

    def test_JS_T51_odd_rule_files_are_skipped_and_counted(self):
        # a directory and a broken link named *.yaml, a file that is no YAML, a
        # `rules` that is no list and a rule with no languages list
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d) / "javascript"
            d.mkdir()
            (d / "r.yaml").write_text(rule("pattern: eval($X)\n"))
            (d / "dir.yaml").mkdir()
            (d / "gone.yaml").symlink_to(d / "nowhere.yaml")
            (d / "bad.yaml").write_text("rules: [\n")
            (d / "scalar.yaml").write_text("rules: 5\n")
            (d / "nolang.yaml").write_text("rules:\n  - id: x\n    pattern: eval($X)\n  - 7\n")
            r = subprocess.run([PY, str(SCRIPT), "--map", str(_MAP["path"]), "--surface", SURFACE, "--rules", str(d)],
                               capture_output=True, text=True, cwd=ROOT, timeout=300)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(names(r), ["classified\tglobalThis.eval\tjavascript/r.yaml\tmapped"])
        self.assertIn("skipped 6 rule files or rules that do not read", r.stderr)

    def test_JS_T51_nothing_to_check_or_no_map_is_a_refusal(self):
        r = run({"py.yaml": rule("pattern: eval($X)\n", langs="[python]")})
        self.assertEqual((r.returncode, r.stdout), (1, ""), r.stderr)
        self.assertIn("no JavaScript or TypeScript rule", r.stderr)
        with tempfile.TemporaryDirectory() as d:
            (pathlib.Path(d) / "r.yaml").write_text(rule("pattern: eval($X)\n"))
            r = subprocess.run([PY, str(SCRIPT), "--map", str(pathlib.Path(d) / "none.yaml"), "--surface", SURFACE,
                                "--rules", d], capture_output=True, text=True, cwd=ROOT, timeout=300)
        self.assertEqual((r.returncode, r.stdout), (1, ""), r.stderr)
        self.assertIn("the map or surface does not load", r.stderr)

    def test_JS_T51_nesting_too_deep_is_a_clean_refusal(self):
        deep = ("rules:\n  - id: d\n    languages: [javascript]\n    pattern-either: "
                + "[" * 3000 + "x" + "]" * 3000 + "\n")
        r = run({"r.yaml": deep})
        self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr[-300:])
        self.assertIn("nesting too deep", r.stderr)

    def test_JS_T51_a_lowercase_dollar_name_is_a_literal_identifier(self):
        # a metavariable is `$` and capitals (`$X`, `$VM_1`); angular's
        # `$location` and `$injector` are JavaScript identifiers, named by no
        # module or global, so no receiver of theirs is unbound: only eval is read
        r = self.ok(run({"l.yaml": rule(
            "pattern-either:\n"
            "  - pattern: $location.hash()\n"
            "  - pattern: $injector.get('$scope')\n"
            "  - pattern: eval($X)\n")}))
        self.assertEqual(r.stdout.splitlines(), [
            "classified\t1", "ambiguous\t0", "absent\t0", "absent of a surface module\t0",
            "unread: members of an unbound receiver no module has\t0",
            "dropped: open members of an unbound receiver\t0",
            "dropped: members after a call result\t0",
            "classified\tglobalThis.eval\tjavascript/l.yaml\tmapped",
            "in-scope names the map cannot classify: 0",
        ])

    def test_JS_T51_an_open_member_of_an_unbound_receiver_is_counted(self):
        # $REQ and $RES are bound to no module, and $F and $G have no values:
        # nothing can be read, so each written form is counted once as dropped
        # ($REQ.$F twice is one)
        r = self.ok(run({"o.yaml": rule(
            "pattern-either:\n"
            "  - pattern: $REQ.$F(...)\n"
            "  - pattern: $REQ.$F($X)\n"
            "  - pattern: $RES.$G\n")}))
        self.assertIn("dropped: open members of an unbound receiver\t2", r.stdout.splitlines())
        self.assertEqual(names(r), [])

    def test_JS_T51_members_after_a_call_result_are_counted(self):
        # a member chain after a call's `)` has no name to start from: counted
        # once per written chain (`searchParams.get` and `then`)
        r = self.ok(run({"c.yaml": rule(
            "pattern-either:\n"
            "  - pattern: new URL($U).searchParams.get('x')\n"
            "  - pattern: $P(...).then($F)\n"
            "  - pattern: $Q(...) . then($F)\n")}))
        self.assertIn("dropped: members after a call result\t2", r.stdout.splitlines())

    def test_JS_T51_a_global_with_an_unknown_member_names_the_member_absent(self):
        # localStorage is globalThis.localStorage, but no spelling takes
        # `localStorage.setItem` past the root: the root stays classified and
        # the member is absent under globalThis. process.env.SECRET is taken
        # past the root (the alias process.env), so SECRET is no name.
        r = self.ok(run({"s.yaml": rule(
            "pattern-either:\n"
            "  - pattern: localStorage.setItem($K, $V)\n"
            "  - pattern: process.env.SECRET\n")}))
        self.assertEqual(names(r), [
            "classified\tglobalThis.NodeJS.Process.env\tjavascript/s.yaml\tunreviewed",
            "classified\tglobalThis.localStorage\tjavascript/s.yaml\tunreviewed",
            "absent\tglobalThis.localStorage.setItem\tjavascript/s.yaml\tsurface module globalThis",
        ])

    def test_JS_T51_rules_that_name_nothing_are_a_refusal(self):
        # the rules load, but no name is read and nothing is counted: a zero
        # from no work is no measurement
        r = run({"z.yaml": rule("pattern: foo($X)\n")})
        self.assertEqual((r.returncode, r.stdout), (1, ""), r.stderr)
        self.assertIn("no name read", r.stderr)

    def test_JS_T51_yaml_documents_that_hold_no_rules_are_skipped_and_counted(self):
        r = self.ok(run({"r.yaml": rule("pattern: eval($X)\n"), "empty.yaml": "",
                         "list.yaml": "- a\n- b\n", "norules.yaml": "foo: 1\n"}))
        self.assertEqual(names(r), ["classified\tglobalThis.eval\tjavascript/r.yaml\tmapped"])
        self.assertIn("skipped 3 rule files or rules that do not read", r.stderr)

    def expansion_rule(self, alternation):
        return rule("patterns:\n"
                    "  - pattern: |\n      $MOD = require('child_process')\n      ...\n      $MOD.$A.$B.$C($X)\n"
                    + "".join(f"  - metavariable-regex: {{metavariable: {mv}, regex: '^({alternation})$'}}\n"
                              for mv in ("$A", "$B", "$C")))

    def test_JS_T51_metavariable_expansion_is_deduplicated_and_capped(self):
        # 400 copies of one value per metavariable are one value each: one
        # reading, not 400**3 (`$MOD.exec.exec.exec`, read as far as a spelling
        # takes it: child_process.exec); 40 distinct values each are 64,000 readings,
        # over the cap: refused like a too-deep rule
        r = self.ok(run({"d.yaml": self.expansion_rule("|".join(["exec"] * 400))}))
        self.assertEqual(names(r), ["classified\tchild_process.exec\tjavascript/d.yaml\tmapped"])
        r = run({"d.yaml": self.expansion_rule("|".join(f"m{i}" for i in range(40)))})
        self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr[-300:])
        self.assertIn("too many readings", r.stderr)

    def test_JS_T51_a_yaml_alias_is_a_refusal(self):
        # safe_load shares an aliased node and the walk expands every use: a
        # few aliased lists grow exponentially, so any alias is refused
        laughs = ("a: &a [eval($X), eval($X)]\nb: &b [*a, *a]\nc: &c [*b, *b]\n"
                  "rules:\n  - id: l\n    languages: [javascript]\n    pattern-either: [*c, *c]\n")
        r = run({"r.yaml": rule("pattern: eval($X)\n"), "l.yaml": laughs})
        self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr[-300:])
        self.assertIn("YAML alias", r.stderr)

    def test_JS_T51_a_symlinked_rule_file_is_skipped_and_counted(self):
        # out.yaml is a link to a rule outside the rules directory, in.yaml a
        # link to one inside it: neither is read, each is counted
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            (d / "javascript").mkdir()
            (d / "javascript/r.yaml").write_text(rule("pattern: eval($X)\n"))
            (d / "outside.yaml").write_text(rule("pattern: new Function($X)\n"))
            (d / "javascript/out.yaml").symlink_to(d / "outside.yaml")
            (d / "javascript/in.yaml").symlink_to(d / "javascript/r.yaml")
            r = subprocess.run([PY, str(SCRIPT), "--map", str(_MAP["path"]), "--surface", SURFACE,
                                "--rules", str(d / "javascript")], capture_output=True, text=True, cwd=ROOT, timeout=300)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(names(r), ["classified\tglobalThis.eval\tjavascript/r.yaml\tmapped"])
        self.assertIn("skipped 2 rule files or rules that do not read", r.stderr)

    def test_JS_T51_a_null_rules_list_is_skipped_and_counted(self):
        # `rules: null` and a bare `rules:` hold no rule list: each is counted
        r = self.ok(run({"r.yaml": rule("pattern: eval($X)\n"), "null.yaml": "rules: null\n",
                         "bare.yaml": "rules:\n"}))
        self.assertEqual(names(r), ["classified\tglobalThis.eval\tjavascript/r.yaml\tmapped"])
        self.assertIn("skipped 2 rule files or rules that do not read (not YAML, no rules, no languages list, "
                      "or a link or path outside the rules root)", r.stderr)

    def test_JS_T51_the_cap_counts_the_receivers_values_and_modules(self):
        # members $A.$B give 10 x 10 = 100 readings, under the cap of 1000;
        # 20 receiver values ($R) or a binding over 20 modules ($IMPORT) make
        # it 2,000, over it: refused
        def mv(name, values):
            return f"  - metavariable-regex: {{metavariable: {name}, regex: '^({'|'.join(values)})$'}}\n"
        ten = [f"m{i}" for i in range(10)]
        twenty = [f"g{i}" for i in range(20)]
        receiver = rule("patterns:\n  - pattern: $R.$A.$B($X)\n" + mv("$R", twenty) + mv("$A", ten) + mv("$B", ten))
        modules = rule("patterns:\n  - pattern: |\n      $M = require('$IMPORT')\n      ...\n      $M.$A.$B($X)\n"
                       + mv("$IMPORT", twenty) + mv("$A", ten) + mv("$B", ten))
        for text in (receiver, modules):
            r = run({"c.yaml": text})
            self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr[-300:])
            self.assertIn("too many readings", r.stderr)


if __name__ == "__main__":
    unittest.main()
