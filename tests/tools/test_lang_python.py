"""
build/lang/python.py: name_hits (T8), and the rule shapes `matching` emits,
run on the pinned engine over the hand fixtures in tests/python/shapes/
(T35, T36, T39, T40, T41, T42, T44, T45).

The entries here are synthetic: they are built from the committed surface,
not read from maps/python.yaml, so these checks do not move with the map's
labels. A fixture line that must be matched ends with `# MATCH <tag>`, one
that must not with `# NO-MATCH <tag>`; <tag> names the rule under test.
"""
import contextlib, io, json, pathlib, re, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
try:
    import yaml  # noqa: F401
except ImportError:
    # build/ needs PyYAML; .venv-oracle (make oracle-test) has none and must not
    # get it (C41). make unit runs these with the repo's .venv.
    raise unittest.SkipTest("needs PyYAML: runs under make unit (.venv)")
sys.path.insert(0, str(ROOT / "build"))
import common  # noqa: E402
from lang import python as lp  # noqa: E402

SHAPES = ROOT / "tests/python/shapes"
SURFACE = common.load_surface("coverage/python-api-surface.txt")
IDX = lp.Index(SURFACE)


def item(api, role, via=lp.VIA, facet="x"):
    """one generate.py work item: (rule id, sym, labels, via)"""
    return (f"r-{api}", SURFACE[api], {"role": role, "facet": facet}, tuple(via))


def hits(items, line, file_imports, write=False):
    by = lp.by_name(items)
    return lp.name_hits(by, set(), set(file_imports), [(line, set(), False)], line, IDX, write)


def engine():
    """the pinned engine, resolved as tools/*.sh resolve it"""
    p = subprocess.run(["bash", "-c", f'. "{ROOT}/tools/_common.sh" && resolve_engine'],
                       capture_output=True, text=True)
    if p.returncode != 0 or not p.stdout:
        raise RuntimeError(f"no engine: {p.stderr.strip()}")
    return p.stdout


EXPECT = re.compile(r"# ((?:(?:NO-)?MATCH \S+\s*)+)$")


def expected(fixture):
    """{(tag, line): True for MATCH, False for NO-MATCH} from a shapes fixture"""
    out = {}
    for n, text in enumerate((SHAPES / fixture).read_text().splitlines(), 1):
        m = EXPECT.search(text)
        if m:
            for want, tag in re.findall(r"(NO-MATCH|MATCH) (\S+)", m.group(1)):
                out[(tag, n)] = want == "MATCH"
    return out


def scan(rules, fixture):
    """rules: {tag: matching body} -> {(tag, start line)} the engine reports on the fixture"""
    doc = {"rules": [{"id": tag, "languages": ["python"], "severity": "INFO", "message": tag, **body}
                     for tag, body in rules.items()]}
    with tempfile.TemporaryDirectory() as tmp:
        cfg = pathlib.Path(tmp) / "rules.yaml"
        cfg.write_text(json.dumps(doc))              # JSON is YAML
        p = subprocess.run([engine(), "scan", "--json", "--config", str(cfg), str(SHAPES / fixture)],
                           capture_output=True, text=True)
    if p.returncode not in (0, 1):
        raise RuntimeError(f"engine exit {p.returncode}: {p.stderr[-2000:]}")
    out = json.loads(p.stdout)
    if out.get("errors"):
        raise RuntimeError(f"engine errors: {out['errors'][:3]}")
    return {(r["check_id"].rsplit(".", 1)[-1], r["start"]["line"]) for r in out["results"]}


def rule(api, role, via=lp.VIA):
    return lp.matching(SURFACE[api], {"role": role, "facet": "x"}, IDX, tuple(via))


class ShapeCase(unittest.TestCase):
    def check(self, rules, fixture):
        """for every tag in rules: each MATCH line of the fixture is reported, and no other line"""
        want = {k: w for k, w in expected(fixture).items() if k[0] in rules}
        self.assertEqual({t for t, _ in want}, set(rules), f"{fixture}: a rule with no MATCH/NO-MATCH line")
        got = scan(rules, fixture)
        wrong = sorted(f"{fixture}:{n} {tag}: expected {'MATCH' if w else 'NO-MATCH'}"
                       for (tag, n), w in want.items() if w != ((tag, n) in got))
        extra = sorted(f"{fixture}:{n} {tag}: unexpected match" for tag, n in got - set(want)
                       if tag in rules)
        self.assertEqual(wrong + extra, [])


class T35OpenDecoys(ShapeCase):
    """T35 (C62(1)): the bare builtin `open` in its two-branch shape."""

    RULES = {"open": rule("builtins.open", "sink"), "read": rule("io.TextIOBase.read", "source", ("ctor",))}

    def test_open_matches_in_and_after_a_method_named_open_and_on_the_borg_lines(self):
        self.check(self.RULES, "open.py")

    def test_a_module_level_def_open_shadows_the_builtin(self):
        self.check(self.RULES, "open_shadow_def.py")

    def test_open_imported_from_another_module_is_not_the_builtin(self):
        self.check(self.RULES, "open_shadow_import.py")


class T36BuiltinsTypedAndLiteral(ShapeCase):
    """T36 (C62(2), C62(3)): a builtins owner typed by its short name, and the
    string-literal receiver; f-string, generic and union receivers are known misses."""

    def test_str_format_matches_short_name_annotations_and_literals_only(self):
        self.check({"typed": rule("builtins.str.format", "propagator", ("typed",))}, "builtins_str.py")


    def test_the_literal_branch_alone_matches_a_string_literal_receiver(self):
        # via [ctor] only: no typed branch, so the literal branch (C62(3)) is the only one
        self.check({"literal": rule("builtins.str.format", "propagator", ("ctor",))}, "builtins_str.py")


class C44MethodConstructorGuard(ShapeCase):
    """C44: a method-constructor branch `$R.n(...)` carries its module's import guard."""

    RULES = {"cursor": rule("sqlite3.Cursor.execute", "sink", ("ctor",))}

    def test_a_method_constructor_matches_in_a_file_importing_its_module(self):
        self.check(self.RULES, "method_ctor_guarded.py")

    def test_a_method_constructor_does_not_match_without_its_module_import(self):
        self.check(self.RULES, "method_ctor_unguarded.py")


class T39ModuleVariableAndClassObject(ShapeCase):
    """T39 (C62(4)): `M.v.m` for a module variable typed T, and `M.T.m` on the class object."""

    def test_module_variable_and_class_object_receivers_match_every_import_spelling(self):
        self.check({"get": rule("os._Environ.get", "source"), "home": rule("pathlib.Path.home", "source"),
                    "fromhex": rule("builtins.bytes.fromhex", "propagator")}, "receivers.py")


class T40VariableForms(ShapeCase):
    """T40 (C69): `variable`/`alias` is the bare `M.N` in every role."""

    RULES = {"rmtree": rule("shutil.rmtree", "sink"), "environ": rule("os.environ", "source")}

    def test_a_variable_matches_a_call_a_reference_and_an_assignment(self):
        self.check(self.RULES, "variable.py")

    def test_synth_writes_a_call_a_reference_and_an_assignment_per_spelling_in_a_write_role(self):
        sym = SURFACE["shutil.rmtree"]
        bodies, _ = lp.synth(sym, {"role": "sink"}, IDX, {sym.id: lp.VIA}, 1, lp.VIA, {"shutil"})
        positives = sorted(line for b in bodies for line, h, dec in b if h and sym.id in h and not dec)
        self.assertEqual(positives, ["_ = shutil.rmtree", "shutil.rmtree = None", "shutil.rmtree()"])
        bodies, _ = lp.synth(sym, {"role": "source"}, IDX, {sym.id: lp.VIA}, 1, lp.VIA, {"shutil"})
        positives = sorted(line for b in bodies for line, h, dec in b if h and sym.id in h and not dec)
        self.assertEqual(positives, ["_ = shutil.rmtree", "shutil.rmtree()"])

    def test_name_hits_applies_no_form_test_to_a_variable(self):
        items = [item("shutil.rmtree", "sink")]
        self.assertEqual(hits(items, "shutil.rmtree(p)", {"shutil"}, write=True), {"shutil.rmtree"})
        self.assertEqual(hits(items, "shutil.rmtree = v", {"shutil"}, write=True), {"shutil.rmtree"})
        self.assertEqual(hits(items, "_ = shutil.rmtree_x", {"shutil"}, write=True), set())


class T41WriteRoleAttribute(ShapeCase):
    """T41 (C70): a WRITE-role attribute is the bare `$X.m`, matching reads and
    assignment targets; outside a WRITE role only reads match."""

    VIA = ("ctor", "typed")

    def test_write_role_attribute_matches_reads_and_assignments_and_other_roles_only_reads(self):
        self.check({"w": rule("subprocess.Popen.stdin", "sink", self.VIA),
                    "r": rule("subprocess.Popen.stdin", "source", self.VIA)}, "attribute.py")

    def test_write_role_rule_text_has_no_assignment_shape_and_no_read_guard(self):
        text = json.dumps(rule("subprocess.Popen.stdin", "sink", self.VIA))
        self.assertNotIn("= $V", text)
        self.assertNotIn("$GX", text)
        self.assertIn("$GX", json.dumps(rule("subprocess.Popen.stdin", "source", self.VIA)))


class T42BuiltinsNoImportBranch(ShapeCase):
    """T42 (C71, C72): a builtins-owned member has no `import builtins` guard, no
    builtins method constructor and no `member` name tuple, and is one rule body."""

    VIA = ("ctor", "typed", "import")

    def test_str_format_has_no_builtins_guard_or_method_constructor(self):
        body = rule("builtins.str.format", "propagator", self.VIA)
        self.assertIsInstance(body, dict)
        self.assertEqual(len(body), 1)                    # one pattern-either: one rule (C72)
        self.assertGreater(len(body["pattern-either"]), 2000)
        text = json.dumps(body)
        self.assertFalse("import builtins" in text, "an import builtins guard")
        for m in ("lower", "upper", "strip", "replace", "zfill"):   # builtins.str methods only
            self.assertFalse(f"$R.{m}(" in text, f"a builtins method constructor $R.{m}(...)")
        self.assertEqual([t for t in lp.by_name([item("builtins.str.format", "propagator", self.VIA)])
                          if t[0] == "member"], [])

    def test_str_format_still_matches_typed_and_literal_receivers(self):
        self.check({"full": rule("builtins.str.format", "propagator", self.VIA)}, "builtins_str.py")


def synthetic_index(classes):
    """{class id: [bases in order]} in a module `m` -> an Index over those classes"""
    surface = {c: common.Sym(c, "class", "mypy2.3.1", "-",
                             f"bases={','.join(bs)}" if bs else "-", {"m"}) for c, bs in classes.items()}
    return lp.Index(surface)


class T44OverrideAwareReceivers(ShapeCase):
    """T44 (C75): the receivers of T.m are T and each public subclass whose MRO
    (C3 over `bases=`) resolves m to T."""

    RULES = {"iobase": rule("io.IOBase.read", "source"),
             "textio": rule("io.TextIOBase.read", "source"),
             "mixin": rule("socketserver.ThreadingMixIn.process_request", "sink"),
             "baseserver": rule("socketserver.BaseServer.process_request", "sink")}

    def test_an_overridden_member_does_not_match_the_overriding_subclass(self):
        self.check(self.RULES, "override.py")

    def test_a_mixin_first_on_the_mro_takes_the_receiver_from_the_base(self):
        mixin = IDX.receivers("socketserver.ThreadingMixIn", "process_request")
        base = IDX.receivers("socketserver.BaseServer", "process_request")
        self.assertIn("http.server.ThreadingHTTPServer", mixin)
        self.assertNotIn("http.server.ThreadingHTTPServer", base)
        self.assertIn("http.server.HTTPServer", base)
        self.assertEqual(IDX.mro("http.server.ThreadingHTTPServer"),
                         ["http.server.ThreadingHTTPServer", "socketserver.ThreadingMixIn",
                          "http.server.HTTPServer", "socketserver.TCPServer", "socketserver.BaseServer"])

    def test_mro_is_c3_over_bases_for_a_diamond(self):
        idx = synthetic_index({"m.A": [], "m.B": ["m.A"], "m.C": ["m.A"], "m.D": ["m.B", "m.C"],
                               "m.E": ["m.D", "m.Missing"]})
        self.assertEqual(idx.mro("m.D"), ["m.D", "m.B", "m.C", "m.A"])
        # a class missing from the surface has no bases
        self.assertEqual(idx.mro("m.E"), ["m.E", "m.D", "m.B", "m.C", "m.A", "m.Missing"])
        self.assertEqual(idx.mro_fallbacks, [])

    def test_inconsistent_bases_fall_back_to_depth_first_keeping_last_and_are_reported(self):
        # class Z(X, Y) with Y(X): C3 has no consistent order
        idx = synthetic_index({"m.X": [], "m.Y": ["m.X"], "m.Z": ["m.X", "m.Y"]})
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            self.assertEqual(idx.mro("m.Z"), ["m.Z", "m.Y", "m.X"])
            idx.mro("m.Z")
        self.assertEqual(idx.mro_fallbacks, ["m.Z"])
        self.assertEqual(err.getvalue().splitlines(),                  # reported once
                         ["python.py: m.Z: bases= has no C3 order; MRO by depth-first fallback: m.Z,m.Y,m.X"])

    def test_no_surface_class_needs_the_fallback(self):
        classes = sorted(s for s, sym in SURFACE.items() if sym.kind == "class")
        for c in classes:
            IDX.mro(c)
        print(f"\nT44: {len(IDX.mro_fallbacks)} of {len(classes)} surface classes use the MRO fallback: "
              f"{IDX.mro_fallbacks}", file=sys.stderr)
        self.assertEqual(IDX.mro_fallbacks, [])

    def test_every_mapped_member_keeps_a_subset_of_its_old_receivers(self):
        doc = common.load_map(ROOT / "maps/python.yaml")
        members = [SURFACE[e["api"]] for e in doc["entries"] if SURFACE[e["api"]].kind in lp.MEMBER_KINDS]
        self.assertGreater(len(members), 100)
        wider = {}
        for sym in members:
            t = lp.owner_id(sym)
            recv = IDX.receivers(t, sym.member)
            if t not in recv or not set(recv) <= set(IDX.subclasses(t)):
                wider[sym.id] = sorted(set(recv) - set(IDX.subclasses(t)))
        self.assertEqual(wider, {})


class T45MethodConstructorSelfAssignment(ShapeCase):
    """T45 (C76): a method-constructor assignment branch does not match inside the
    assignment that binds $X, and stays name-only (any $R)."""

    RULES = {"copy": rule("pathlib.Path.copy", "sink"),
             "replace": rule("pathlib.Path.replace", "sink"),
             "execute": rule("sqlite3.Cursor.execute", "sink")}

    def test_a_method_constructor_never_matches_its_own_assignment(self):
        self.check(self.RULES, "method_ctor_self.py")


class T8NameHits(unittest.TestCase):
    """T8 (C43, C59): the lines a name-matched or alias-sharing entry is annotated on."""

    def test_an_import_guard_is_met_through_a_subclass_module_of_the_whole_file(self):
        # C59 case 1: http.client.HTTPResponse subclasses io.BufferedIOBase, so a file
        # importing only http.client meets io.BufferedIOBase.read's guard; the
        # HTTPResponse entry has no `import` branch and is not a name hit
        items = [item("io.BufferedIOBase.read", "source", ("ctor", "typed", "import")),
                 item("http.client.HTTPResponse.read", "source")]
        self.assertEqual(hits(items, "x.read()", {"http.client"}), {"io.BufferedIOBase.read"})
        self.assertEqual(hits(items, "x.read()", {"json"}), set())

    def test_an_import_of_a_submodule_meets_its_parent_guard(self):
        # C59 case 2: the engine's prefix rule — `import logging.handlers` meets `logging`
        items = [item("logging.Logger.info", "sink", ("import",))]
        self.assertEqual(hits(items, "lg.info(m)", {"logging.handlers"}), {"logging.Logger.info"})
        self.assertEqual(hits(items, "lg.info(m)", {"loggingx"}), set())
        self.assertEqual(hits(items, "lg.info_x(m)", {"logging"}), set())

    def test_a_shared_alias_annotates_every_id_it_spells(self):
        items = [item("posixpath.join", "propagator"), item("ntpath.join", "propagator")]
        self.assertEqual(hits(items, "os.path.join(a)", {"os.path"}), {"posixpath.join", "ntpath.join"})
        self.assertEqual(hits(items, "posixpath.join(a)", {"posixpath"}), {"posixpath.join"})

    def test_a_function_reference_is_not_a_call(self):
        items = [item("subprocess.run", "sink")]
        self.assertEqual(hits(items, "f = subprocess.run", {"subprocess"}), set())
        self.assertEqual(hits(items, "subprocess.run(x)", {"subprocess"}), {"subprocess.run"})


if __name__ == "__main__":
    unittest.main()
