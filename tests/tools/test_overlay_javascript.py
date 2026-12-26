"""
build/overlay_javascript.py, the per-target JS/TS overlay (js-map slice 11:
C111 (3), (7)(a), (7)(c), (7)(f), (7)(g), (8)(a)-(d), D21; 04 Test plan T93,
T93b, T93c, T93d, T94, T95, T95b, T95d).

Each test copies a fixture corpus from tests/javascript/overlay/ into a scratch
root under scan-results/, runs the builder as its callers do (a child process,
stdout captured), and scans the root with the overlay through tools/scan.sh
with SCAN_FILES, the invocation and target form feasibility and regress use.
The `#fact` lines are hand-written TSVs copied from the oracle's output on the
same sources (T90, T91), except T93c, which runs the oracle for its sites. The
engine and oracle tests skip when the engine, the pinned node or the tool
package is absent; JS_REQUIRED=1 (make js-test) makes their absence an error.
"""
import hashlib, json, os, pathlib, re, shutil, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
try:
    import yaml
except ImportError:
    raise unittest.SkipTest("needs PyYAML: runs under make unit (.venv)")

BUILDER = ROOT / "build/overlay_javascript.py"
SURFACE = "coverage/javascript-api-surface.txt"
FIX = ROOT / "tests/javascript/overlay"
SCRATCH = ROOT / "scan-results" / "test-overlay-javascript"
# globalThis.NodeJS.WriteStream's owner chain as the oracle prints it (T90,
# tests/javascript/oracle/facts/src/a.ts at slice 10)
WRITESTREAM = ("globalThis.NodeJS.WriteStream,tty.WriteStream,net.Socket,stream.Duplex,stream.Stream,"
               "stream.Readable,stream.Writable,events.EventEmitter,globalThis.NodeJS.EventEmitter")


def engine():
    """the pinned engine, as tools/_common.sh resolves it, or None"""
    r = subprocess.run(["bash", "-c", "source tools/_common.sh; resolve_engine"], cwd=ROOT,
                       capture_output=True, text=True)
    path = r.stdout.strip()
    return path if r.returncode == 0 and os.access(path, os.X_OK) else None


ENGINE = engine()
if ENGINE is None and os.environ.get("JS_REQUIRED"):
    raise RuntimeError("JS_REQUIRED=1 and the pinned engine is absent")
needs_engine = unittest.skipUnless(ENGINE, "needs the pinned engine")

from tests.tools.test_jsmap import HAVE_NODE, HAVE_TOOL, oracle as run_oracle  # noqa: E402
needs_js = unittest.skipUnless(HAVE_NODE and HAVE_TOOL, "needs the pinned node and make js-tool")


def scratch_root(fixture=None, flat=False):
    """a fresh directory under scan-results/ (its name is unique, so scan.sh's
    `scan-results/<name>.json` is too), holding a copy of `fixture`'s src/, or
    with `flat` of src/'s contents (the root-level files of T93b)"""
    SCRATCH.mkdir(parents=True, exist_ok=True)
    d = pathlib.Path(tempfile.mkdtemp(prefix="ov", dir=SCRATCH))
    if fixture is not None:
        shutil.copytree(FIX / fixture / "src", d if flat else d / "src", dirs_exist_ok=True)
    return d


def tearDownModule():
    shutil.rmtree(SCRATCH, ignore_errors=True)


def write_map(d, rows):
    """a JS map under d: one entry per (api, role, facet[, extra yaml])"""
    m = pathlib.Path(d) / "map.yaml"
    lines = []
    for row in rows:
        api, role, facet, extra = (tuple(row) + ("",))[:4]
        lines.append(f"  - {{api: '{api}', role: {role}, facet: {facet}{extra}}}\n")
    m.write_text(f"lang: javascript\nsurface: {SURFACE}\nentries:\n" + "".join(lines))
    return m


def build(root, tsv, entries="surface", built_ins=None, surface=SURFACE):
    """the builder as a caller runs it -> CompletedProcess (text)"""
    args = [sys.executable, str(BUILDER), "--root", str(root), "--surface", str(surface),
            "--entries", str(entries)]
    if built_ins is not None:
        args += ["--built-ins", str(built_ins)]
    return subprocess.run(args + [str(tsv)], cwd=ROOT, capture_output=True, text=True, timeout=600)


def built(test, root, tsv, **kw):
    """build, require exit 0, write the overlay beside the root -> (path, rules)"""
    p = build(root, tsv, **kw)
    test.assertEqual(p.returncode, 0, p.stderr[-2000:])
    out = root.parent / f"{root.name}.overlay.yaml"
    out.write_text(p.stdout)
    return out, yaml.safe_load(p.stdout)["rules"]


def walk(node):
    """every dict inside a rule body, depth first"""
    if isinstance(node, dict):
        yield node
        for v in node.values():
            yield from walk(v)
    elif isinstance(node, list):
        for v in node:
            yield from walk(v)


def scan(root, overlay, files, with_scope=False):
    """tools/scan.sh over `files` (relative to root) under SCAN_FILES with the
    overlay -> sorted [(file, line, api)], with `with_scope` also the rule's
    overlay_file; an engine error fails"""
    listing = root.parent / f"{root.name}.files"
    listing.write_text("".join(f + "\n" for f in files))
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": os.environ.get("HOME", "/tmp"),
           "LANG": "C.UTF-8", "SCAN_FILES": str(listing)}
    if os.environ.get("OPENGREP_BIN"):
        env["OPENGREP_BIN"] = os.environ["OPENGREP_BIN"]
    res, err = ROOT / "scan-results" / f"{root.name}.json", ROOT / "scan-results" / f"{root.name}.err"
    try:
        p = subprocess.run(["bash", str(ROOT / "tools/scan.sh"), str(root), str(overlay)], cwd=ROOT, env=env,
                           capture_output=True, text=True, timeout=900)
        if p.returncode:
            raise AssertionError(f"scan.sh exit {p.returncode}: {p.stderr[-2000:]}")
        d = json.loads(res.read_text())
    finally:
        res.unlink(missing_ok=True)
        err.unlink(missing_ok=True)
    if d["errors"]:
        raise AssertionError(d["errors"])
    prefix = str(root) + "/"
    return sorted((r["path"][len(prefix):] if r["path"].startswith(prefix) else r["path"],
                   r["start"]["line"], r["extra"]["metadata"]["api"])
                  + ((r["extra"]["metadata"]["overlay_file"],) if with_scope else ()) for r in d["results"])


@needs_engine
class Receiver(unittest.TestCase):

    def test_JS_T93_a_receiver_fact_gives_one_rule_on_its_file_with_the_nearest_entry(self):
        # recv/src/a.ts lines 5-7: this.context.stderr.write(x), this.context.stdout.write(x),
        # this.context?.stderr.write(x); c.ts line 5 the stderr chain again, with no fact
        root = scratch_root("recv")
        files = ["src/a.ts", "src/b.ts", "src/c.ts"]
        tsv = FIX / "recv/facts.tsv"
        mdir = pathlib.Path(tempfile.mkdtemp(dir=SCRATCH))
        m = write_map(mdir, [("stream.Writable.write", "sink", "file-write"),
                             ("globalThis.NodeJS.WriteStream.write", "sink", "log-write")])
        out, rules = built(self, root, tsv, entries=m)
        self.assertEqual(len(rules), 1, [r["id"] for r in rules])
        r = rules[0]
        self.assertEqual((r["metadata"]["api"], r["metadata"]["role"], r["metadata"]["facet"]),
                         ("globalThis.NodeJS.WriteStream.write", "sink", "log-write"))
        self.assertIs(r["metadata"]["overlay"], True)
        self.assertEqual(r["metadata"]["overlay_file"], "src/a.ts")
        self.assertEqual(r["paths"], {"include": ["/src/a.ts"]})
        self.assertEqual(scan(root, out, files), [("src/a.ts", 5, "globalThis.NodeJS.WriteStream.write"),
                                                  ("src/a.ts", 7, "globalThis.NodeJS.WriteStream.write")])
        # the Writable entry alone: the same points, with its id
        m = write_map(mdir, [("stream.Writable.write", "sink", "file-write")])
        out, rules = built(self, root, tsv, entries=m)
        self.assertEqual([r["metadata"]["api"] for r in rules], ["stream.Writable.write"])
        self.assertEqual(scan(root, out, files), [("src/a.ts", 5, "stream.Writable.write"),
                                                  ("src/a.ts", 7, "stream.Writable.write")])
        # a typed-only entry gets no rule (D21): alone, or nearest on the chain
        for rows in ([("globalThis.NodeJS.WriteStream.write", "sink", "log-write", ", via: [typed]")],
                     [("globalThis.NodeJS.WriteStream.write", "sink", "log-write", ", via: [typed]"),
                      ("stream.Writable.write", "sink", "file-write")]):
            p = build(root, tsv, entries=write_map(mdir, rows))
            self.assertNotEqual(p.returncode, 0, p.stdout)
            self.assertEqual(p.stdout, "")

    def test_JS_T93d_the_overlay_writes_every_member_form_on_the_fact_names(self):
        # forms/src/a.ts: 4 sock.write(b), 5 a read of sock.remoteAddress, 6 its write,
        # 7 sock.on('data', f), 8 sock['remoteAddress'], 9 this.ctl?.signal, 10 sock?.write(b),
        # 11 hdrs[':authority'], 12 x.remoteAddress = sock.remoteAddress (x has no fact)
        root = scratch_root("forms")
        tsv = FIX / "forms/facts.tsv"
        mdir = pathlib.Path(tempfile.mkdtemp(dir=SCRATCH))
        rows = [("net.Socket.write", "sink", "net-outbound"), ("net.Socket.event:data", "source", "network"),
                ("globalThis.AbortController.signal", "source", "network"),
                ("http2.IncomingHttpHeaders.%3Aauthority", "source", "http-request")]
        # a sink is a WRITE role: its property form is every use, the assignment target included
        out, rules = built(self, root, tsv, entries=write_map(mdir, rows + [("net.Socket.remoteAddress", "sink", "net-outbound")]))
        regex = {r["metadata"]["api"]: [c["metavariable-regex"]["regex"] for c in walk(r) if "metavariable-regex" in c
                                        and c["metavariable-regex"]["metavariable"] == "$R"] for r in rules}
        sock, ctl, hdrs = r"^(sock)(?:\?\.)?$", r"^(this(?:\?\.|\.)ctl)(?:\?\.)?$", r"^(hdrs)(?:\?\.)?$"
        self.assertEqual({k: sorted(set(v)) for k, v in regex.items()},
                         {"net.Socket.write": [sock], "net.Socket.remoteAddress": [sock], "net.Socket.event:data": [sock],
                          "globalThis.AbortController.signal": [ctl], "http2.IncomingHttpHeaders.%3Aauthority": [hdrs]})
        self.assertEqual(scan(root, out, ["src/a.ts"]), [
            ("src/a.ts", 4, "net.Socket.write"), ("src/a.ts", 5, "net.Socket.remoteAddress"),
            ("src/a.ts", 6, "net.Socket.remoteAddress"), ("src/a.ts", 7, "net.Socket.event:data"),
            ("src/a.ts", 9, "globalThis.AbortController.signal"), ("src/a.ts", 10, "net.Socket.write"),
            ("src/a.ts", 11, "http2.IncomingHttpHeaders.%3Aauthority"), ("src/a.ts", 12, "net.Socket.remoteAddress")])
        # line 8: an identifier member in brackets is no `$R.remoteAddress` (measured), as
        # for the map's own rules. A source is a read: no point on line 6's assignment
        # target, and line 12's right-hand side is restored with the regex still on it
        out, _ = built(self, root, tsv, entries=write_map(mdir, rows + [("net.Socket.remoteAddress", "source", "network")]))
        got = scan(root, out, ["src/a.ts"])
        self.assertEqual([x for x in got if x[2] == "net.Socket.remoteAddress"],
                         [("src/a.ts", 5, "net.Socket.remoteAddress"), ("src/a.ts", 12, "net.Socket.remoteAddress")])

    def test_JS_T93_a_module_owner_fact_reaches_the_module_functions(self):
        # module/src/a.js (pm2 lib/God/ActionMethods.js:18's shape): `var p = path`, then
        # line 3 p.basename('x'); the oracle's fact for `p` names the module `path`, whose
        # `<owner>.<member>` row is the function path.basename
        root = scratch_root("module")
        out, rules = built(self, root, FIX / "module/facts.tsv")
        self.assertIn("path.basename", {r["metadata"]["api"] for r in rules})
        self.assertEqual(scan(root, out, ["src/a.js"]), [("src/a.js", 3, "path.basename")])

    @needs_js
    def test_JS_T93c_every_surface_id_gives_one_result_per_site_with_the_oracle_id(self):
        # once/src/a.ts: `pipe` a stream.PassThrough; line 7 pipe.on('data', f), line 8
        # pipe.once('end', g). The oracle gives stream.PassThrough.on/.once for the calls
        # and stream.Duplex.event:data/:end for the events (Duplex declares the `on`
        # overloads; PassThrough and Transform have no event rows)
        p = run_oracle(FIX / "once", surface=ROOT / SURFACE)
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        sites = sorted((r[2], int(r[3]), r[0]) for r in (x.split("\t") for x in p.stdout.splitlines())
                       if not r[0].startswith("#"))
        self.assertEqual(sites, [("src/a.ts", 7, "stream.Duplex.event:data"), ("src/a.ts", 7, "stream.PassThrough.on"),
                                 ("src/a.ts", 8, "stream.Duplex.event:end"), ("src/a.ts", 8, "stream.PassThrough.once")])
        root = scratch_root("once")
        tsv = root.parent / f"{root.name}.tsv"
        tsv.write_text(p.stdout)
        out, _ = built(self, root, tsv)
        self.assertEqual(scan(root, out, ["src/a.ts"]), sites)


@needs_engine
class Call(unittest.TestCase):

    def test_JS_T94_a_call_fact_matches_its_callee_in_its_file_only(self):
        # call/src (T91's sources): a.ts line 2 `await unlinkPromise(p)`, with a call fact
        # (unlinkPromise re-exports fs/promises.unlink); c.ts line 3 the same call, no fact
        root = scratch_root("call")
        files = ["src/a.ts", "src/b.ts", "src/c.ts"]
        m = write_map(pathlib.Path(tempfile.mkdtemp(dir=SCRATCH)), [("fs/promises.unlink", "sink", "file-write")])
        for entries in ("surface", m):
            out, rules = built(self, root, FIX / "call/facts.tsv", entries=entries)
            self.assertEqual([(r["metadata"]["api"], r["metadata"]["overlay_file"]) for r in rules],
                             [("fs/promises.unlink", "src/a.ts")])
            self.assertEqual([c["metavariable-regex"] for c in walk(rules[0]) if "metavariable-regex" in c],
                             [{"metavariable": "$F", "regex": "^(unlinkPromise)$"}])
            self.assertEqual(scan(root, out, files), [("src/a.ts", 2, "fs/promises.unlink")])

    def test_JS_T94_a_call_fact_keeps_the_entry_skip_literal(self):
        # literal/src/a.ts (verdaccio packages/loaders/src/utils.ts's `requireModule`, a
        # call fact on globalThis.require): line 3 requireModule('lodash'), line 4
        # requireModule(name). The seed map's entry has skip_literal [0] (C94)
        root = scratch_root("literal")
        m = write_map(pathlib.Path(tempfile.mkdtemp(dir=SCRATCH)),
                      [("globalThis.require", "sink", "code-eval", ", skip_literal: [0]")])
        out, _ = built(self, root, FIX / "literal/facts.tsv", entries=m)
        self.assertEqual(scan(root, out, ["src/a.ts"]), [("src/a.ts", 4, "globalThis.require")])
        out, _ = built(self, root, FIX / "literal/facts.tsv")          # every surface id: no skip_literal
        self.assertEqual(scan(root, out, ["src/a.ts"]), [("src/a.ts", 3, "globalThis.require"),
                                                        ("src/a.ts", 4, "globalThis.require")])


def fact_tsv(d, lines, files=("src/a.ts",)):
    """a TSV under d: the given `#fact` lines (tab-joined tuples or raw text) and
    one `#file` line per file"""
    t = pathlib.Path(tempfile.mkstemp(suffix=".tsv", dir=d)[1])
    t.write_text("".join(("\t".join(x) if isinstance(x, tuple) else x) + "\n" for x in lines)
                 + "".join(f"#file\t-\t{f}\t1\n" for f in files))
    return t


@needs_engine
class Hostile(unittest.TestCase):

    def assertRefused(self, p):
        self.assertEqual((p.returncode, p.stdout), (2, ""), p.stderr)

    def test_JS_T95_fact_text_never_becomes_pattern_text(self):
        # hostile/src/a.ts: line 3 `$a.write('1')`, line 4 `_a.write('2')`, with a receiver
        # fact for `$a`; x.ts: line 4 `$X('a')`, line 5 `$FN('b')`, line 6 `other('c')`,
        # with call facts for `$X` and `$FN` (idText decodes escapes, so a corpus can
        # print such names: slice 10 security review)
        root = scratch_root("hostile")
        m = write_map(pathlib.Path(tempfile.mkdtemp(dir=SCRATCH)),
                      [("globalThis.NodeJS.WriteStream.write", "sink", "log-write"), ("fs/promises.unlink", "sink", "file-write")])
        p = build(root, FIX / "hostile/facts.tsv", entries=m)
        self.assertEqual(p.returncode, 0, p.stderr)
        rules = yaml.safe_load(p.stdout)["rules"]
        self.assertEqual(len(rules), len(re.findall(r"^- id: ", p.stdout, re.M)))
        self.assertEqual(len(rules), 2)
        self.assertEqual({r["metadata"]["api"]: [c["metavariable-regex"] for c in walk(r) if "metavariable-regex" in c]
                          for r in rules},
                         {"globalThis.NodeJS.WriteStream.write": [{"metavariable": "$R", "regex": r"^(\$a)(?:\?\.)?$"}],
                          "fs/promises.unlink": [{"metavariable": "$F", "regex": r"^(\$FN|\$X)$"}]})
        self.assertFalse(any("$a" in c.get("pattern", "") or "$X" in c.get("pattern", "") for r in rules for c in walk(r)))
        out = root.parent / f"{root.name}.overlay.yaml"
        out.write_text(p.stdout)
        self.assertEqual(scan(root, out, ["src/a.ts", "src/x.ts"]), [
            ("src/a.ts", 3, "globalThis.NodeJS.WriteStream.write"),
            ("src/x.ts", 4, "fs/promises.unlink"), ("src/x.ts", 5, "fs/promises.unlink")])

        # refused, exit 2 and nothing written: a name that is no identifier chain, a
        # reserved segment, a line broken by a newline, a file outside the root
        (root.parent / f"{root.name}-x.ts").write_text("export {};\n")
        outside = str(root.parent / f"{root.name}-x.ts")
        chain = WRITESTREAM
        for lines, files in [
                ([("#fact", "receiver", "src/a.ts", "a|.*", chain)], ["src/a.ts"]),
                ([("#fact", "receiver", "src/a.ts", "a'b", chain)], ["src/a.ts"]),
                ([("#fact", "receiver", "src/a.ts", 'a"b', chain)], ["src/a.ts"]),
                ([f"#fact\treceiver\tsrc/a.ts\ta\nb\t{chain}"], ["src/a.ts"]),
                ([("#fact", "receiver", "src/a.ts", "a.class.b", chain)], ["src/a.ts"]),
                ([("#fact", "call", "src/x.ts", "a.b", "fs/promises.unlink")], ["src/x.ts"]),
                ([("#fact", "receiver", f"../{root.name}-x.ts", "w", chain)], [f"../{root.name}-x.ts"]),
                ([("#fact", "receiver", outside, "w", chain)], [outside])]:
            with self.subTest(lines=lines):
                self.assertRefused(build(root, fact_tsv(root.parent, lines, files), entries=m))

    def test_JS_T95_a_root_exclude_naming_a_component_of_the_root_path_is_refused(self):
        # C111 (8)(d): `/scan-results/` would exclude every file under this root, whose
        # absolute path holds scan-results/
        root = scratch_root()
        (root / "scan-results").mkdir()
        (root / "a.ts").write_text("declare const w: NodeJS.WriteStream;\nw.write('x');\nexport {};\n")
        m = write_map(pathlib.Path(tempfile.mkdtemp(dir=SCRATCH)), [("globalThis.NodeJS.WriteStream.write", "sink", "log-write")])
        tsv = fact_tsv(root.parent, [("#fact", "receiver", "a.ts", "w", WRITESTREAM)], ["a.ts"])
        self.assertRefused(build(root, tsv, entries=m))
        (root / "scan-results").rmdir()
        self.assertEqual(build(root, tsv, entries=m).returncode, 0)

    def test_JS_T95b_a_stale_or_mixed_tsv_is_refused_and_a_good_one_is_hashed(self):
        root = scratch_root("hostile")
        m = write_map(pathlib.Path(tempfile.mkdtemp(dir=SCRATCH)), [("globalThis.NodeJS.WriteStream.write", "sink", "log-write")])
        # a fact whose file the TSV lists no `#file` line for (an oracle from another run)
        self.assertRefused(build(root, fact_tsv(root.parent, [("#fact", "receiver", "src/a.ts", "$a", WRITESTREAM)],
                                                ["src/x.ts"]), entries=m))
        # an empty overlay: facts, none selecting an entry -> non-zero, nothing written
        p = build(root, fact_tsv(root.parent, [("#fact", "receiver", "src/a.ts", "$a", "globalThis.JSON")]), entries=m)
        self.assertNotEqual(p.returncode, 0)
        self.assertEqual(p.stdout, "")
        # a good overlay: its header records the TSV's sha256 (TJS29 (3); recall checks it, slice 13)
        tsv = FIX / "hostile/facts.tsv"
        p = build(root, tsv, entries=m)
        self.assertEqual(p.returncode, 0, p.stderr)
        head = p.stdout.split("\nrules:")[0].splitlines()
        self.assertIn(f"# tsv-sha256: {hashlib.sha256(tsv.read_bytes()).hexdigest()}", head)

    def test_JS_T95b_a_tsv_that_is_no_utf8_is_refused(self):
        # the oracle writes UTF-8; anything else is not its output: exit 2, no traceback
        root = scratch_root("hostile")
        tsv = fact_tsv(root.parent, [("#fact", "receiver", "src/a.ts", "$a", WRITESTREAM)])
        tsv.write_bytes(tsv.read_bytes() + b"#count\tx\t\xff\t1\n")
        p = build(root, tsv)
        self.assertRefused(p)
        self.assertNotIn("Traceback", p.stderr)

    def test_JS_T95b_a_repeated_fact_is_refused(self):
        # the oracle prints one `#fact` line per (kind, file, name); a second would
        # silently replace the first
        root = scratch_root("hostile")
        line = ("#fact", "receiver", "src/a.ts", "$a", WRITESTREAM)
        self.assertRefused(build(root, fact_tsv(root.parent, [line, line[:4] + ("globalThis.JSON",)])))

    def test_JS_T95d_the_builder_backstops_the_oracle(self):
        root = scratch_root("hostile")
        m = write_map(pathlib.Path(tempfile.mkdtemp(dir=SCRATCH)), [("globalThis.NodeJS.WriteStream.write", "sink", "log-write")])
        # pm2's oracle lines (backstop/pm2.tsv, copied from its slice 10 output) given
        # with another corpus's root: the file is not under it
        self.assertRefused(build(root, FIX / "backstop/pm2.tsv", entries="surface"))
        # a fact file that is a symlink to a regular file, or a directory
        (root / "src/link.ts").symlink_to(root / "src/a.ts")
        (root / "src/dir.ts").mkdir()
        for f in ("src/link.ts", "src/dir.ts"):
            with self.subTest(file=f):
                self.assertRefused(build(root, fact_tsv(root.parent, [("#fact", "receiver", f, "w", WRITESTREAM)], [f]),
                                         entries=m))
        # TJS30: at most 8 segments and 256 bytes, as the oracle prints
        for name, ok in (("a.b.c.d.e.f.g.h.i", False), ("b.c.d.e.f.g.h.i", True), ("k" * 257, False), ("k" * 256, True)):
            with self.subTest(name=name[:20], ok=ok):
                p = build(root, fact_tsv(root.parent, [("#fact", "receiver", "src/a.ts", name, WRITESTREAM)]), entries=m)
                self.assertEqual(p.returncode, 0 if ok else 2, p.stderr)
        # --built-ins: a listed id is no entry (C111 (8)(b), (e)); backstop/surface.txt holds
        # globalThis.JSON and its one member parse
        surface = FIX / "backstop/surface.txt"
        tsv = fact_tsv(root.parent, [("#fact", "receiver", "src/a.ts", "j", "globalThis.JSON")])
        _, rules = built(self, root, tsv, surface=surface)
        self.assertEqual([r["metadata"]["api"] for r in rules], ["globalThis.JSON.parse"])
        listed = root.parent / f"{root.name}.built-ins"
        listed.write_text("globalThis.JSON.parse\n")
        p = build(root, tsv, surface=surface, built_ins=listed)
        self.assertNotEqual(p.returncode, 0)
        self.assertNotEqual(p.returncode, 2, p.stderr)       # empty, not refused
        self.assertEqual(p.stdout, "")


@needs_engine
class Scope(unittest.TestCase):

    def test_JS_T93b_a_rule_is_scoped_to_its_fact_file_and_a_glob_name_is_refused(self):
        # scope/src: the same `w.write('x')` (line 2) in a.ts, sub/a.ts, packages/x/b.ts,
        # deep/packages/x/b.ts and [id].ts; facts for root a.ts and packages/x/b.ts only
        root = scratch_root("scope", flat=True)
        files = ["a.ts", "sub/a.ts", "packages/x/b.ts", "deep/packages/x/b.ts", "[id].ts"]
        m = write_map(pathlib.Path(tempfile.mkdtemp(dir=SCRATCH)), [("globalThis.NodeJS.WriteStream.write", "sink", "log-write")])
        out, rules = built(self, root, FIX / "scope/facts.tsv", entries=m)
        self.assertEqual({r["metadata"]["overlay_file"]: r["paths"] for r in rules}, {
            "a.ts": {"include": ["/a.ts"], "exclude": ["/deep/", "/packages/", "/sub/"]},
            "packages/x/b.ts": {"include": ["/packages/x/b.ts"]}})
        # a point in root a.ts only; the engine also reports deep/packages/x/b.ts, as
        # `paths:` matches by suffix (C111 (8)(d)): overlay_file is what feasibility and
        # feed drop it by (T96b, T97b)
        api = "globalThis.NodeJS.WriteStream.write"
        self.assertEqual(scan(root, out, files, with_scope=True), [
            ("a.ts", 2, api, "a.ts"), ("deep/packages/x/b.ts", 2, api, "packages/x/b.ts"),
            ("packages/x/b.ts", 2, api, "packages/x/b.ts")])
        # a fact for `[id].ts`: a glob character in the path, refused with nothing written
        p = build(root, FIX / "scope/facts-glob.tsv", entries=m)
        self.assertEqual((p.returncode, p.stdout), (2, ""), p.stderr)


    def test_JS_T93b_a_backslash_in_a_fact_path_is_refused(self):
        # the engine's glob lexer reads `\\` as an escape (opengrep libs/glob/Lexer.mll:33), so
        # `/lib/x\\y.ts` would scope the rule to lib/xy.ts: refused like the other glob characters
        root = scratch_root()
        (root / "lib").mkdir()
        (root / "lib" / "x\\y.ts").write_text("declare const w: NodeJS.WriteStream;\nw.write('x');\nexport {};\n")
        m = write_map(pathlib.Path(tempfile.mkdtemp(dir=SCRATCH)), [("globalThis.NodeJS.WriteStream.write", "sink", "log-write")])
        tsv = fact_tsv(root.parent, [("#fact", "receiver", "lib/x\\y.ts", "w", WRITESTREAM)], ["lib/x\\y.ts"])
        p = build(root, tsv, entries=m)
        self.assertEqual((p.returncode, p.stdout), (2, ""), p.stderr)

    def test_JS_T93b_a_top_level_directory_name_holding_a_glob_character_is_refused(self):
        # a root-level file's excludes name every top-level directory: `/*/` or `/[c]orpus/`
        # would be a glob, and could exclude the file's own path, blanking the rule
        for name in ("*", "[c]orpus", "a\\b", "{x,y}"):
            with self.subTest(dir=name):
                root = scratch_root()
                m = write_map(pathlib.Path(tempfile.mkdtemp(dir=SCRATCH)),
                              [("globalThis.NodeJS.WriteStream.write", "sink", "log-write")])
                (root / name).mkdir()
                (root / "a.ts").write_text("declare const w: NodeJS.WriteStream;\nw.write('x');\nexport {};\n")
                tsv = fact_tsv(root.parent, [("#fact", "receiver", "a.ts", "w", WRITESTREAM)], ["a.ts"])
                p = build(root, tsv, entries=m)
                self.assertEqual((p.returncode, p.stdout), (2, ""), p.stderr)

# express-map slice 4: the Express map's overlay over both surfaces (C39, C45, C67, C69).
# h.ts types `req` through a project alias of express's Request, so no map rule reaches
# it; the oracle's receiver fact names express.Request first, then the Node chain.
EX_SURFACE = "coverage/javascript-ext-express-api-surface.txt"
EX_SOURCE = """\
import type { Req } from './types';
export function handle(req: Req) {
  const b = req.body;
  const h = req.headers;
}
"""
EX_TSV = ("#file\t-\tsrc/h.ts\t1\n"
          "#fact\treceiver\tsrc/h.ts\treq\texpress.Request,http.IncomingMessage,stream.Readable,stream.Stream,"
          "events.EventEmitter,globalThis.NodeJS.EventEmitter\n")
# the Node overlay's ids on this TSV, as the builder wrote them before slice 4
NODE_IDS = ["overlay-poi-javascript-source-http-request--http-IncomingMessage-headers--src_sh-ts",
            "overlay-poi-javascript-source-network--http-IncomingMessage-headers--src_sh-ts"]
EX_IDS = ["overlay-poi-javascript-ext-express-source-http-request--express-Request-body--src_sh-ts",
          "overlay-poi-javascript-ext-express-source-http-request--express-Request-headers--src_sh-ts",
          "overlay-poi-javascript-ext-express-source-network--express-Request-headers--src_sh-ts"]


class ExpressOverlay(unittest.TestCase):

    def setUp(self):
        self.root = scratch_root()
        (self.root / "src").mkdir()
        (self.root / "src/h.ts").write_text(EX_SOURCE)
        self.mdir = pathlib.Path(tempfile.mkdtemp(dir=SCRATCH))
        self.tsv = self.mdir / "oracle.tsv"
        self.tsv.write_text(EX_TSV)
        self.node_map = self.mdir / "map.yaml"
        self.node_map.write_text(f"lang: javascript\nsurface: {SURFACE}\nentries:\n"
                                 "  - {api: http.IncomingMessage.headers, roles: [{role: source, facet: http-request}, "
                                 "{role: source, facet: network}]}\n")
        # named for its stem, on the Express surface: its ids carry the stem (C45, C69)
        self.ex_map = self.mdir / "javascript-ext-express.yaml"
        self.ex_map.write_text(f"lang: javascript\nsurface: {EX_SURFACE}\nentries:\n"
                               "  - {api: express.Request.body, role: source, facet: http-request}\n"
                               "  - {api: express.Request.headers, roles: [{role: source, facet: http-request}, "
                               "{role: source, facet: network}]}\n")

    def ex_build(self, entries=None):
        p = subprocess.run([sys.executable, str(BUILDER), "--root", str(self.root), "--surface", EX_SURFACE,
                            "--base", SURFACE, "--entries", str(entries or self.ex_map), str(self.tsv)],
                           cwd=ROOT, capture_output=True, text=True, timeout=600)
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        return p.stdout, yaml.safe_load(p.stdout)["rules"]

    @needs_engine
    def test_EX_E38_the_express_overlay_takes_express_entries_over_both_surfaces(self):
        text, rules = self.ex_build()
        self.assertEqual(sorted((r["metadata"]["api"], r["metadata"]["facet"]) for r in rules),
                         [("express.Request.body", "http-request"), ("express.Request.headers", "http-request"),
                          ("express.Request.headers", "network")])
        out = self.root.parent / f"{self.root.name}.overlay.yaml"
        out.write_text(text)
        self.assertEqual(scan(self.root, out, ["src/h.ts"]),
                         [("src/h.ts", 3, "express.Request.body"), ("src/h.ts", 4, "express.Request.headers"),
                          ("src/h.ts", 4, "express.Request.headers")])
        # the Node overlay on the same TSV: its own entry only, as before
        _, nrules = built(self, self.root, self.tsv, entries=self.node_map)
        self.assertEqual([r["id"] for r in nrules], NODE_IDS)

    def test_EX_E38b_overlay_ids_carry_the_map_stem(self):
        _, rules = self.ex_build()
        self.assertEqual([r["id"] for r in rules], EX_IDS)
        _, nrules = built(self, self.root, self.tsv, entries=self.node_map)
        self.assertEqual([r["id"] for r in nrules], NODE_IDS)
        # the unlabelled surface-mode branch keeps `javascript`, on either surface
        _, srules = self.ex_build(entries="surface")
        self.assertEqual(sorted(r["id"] for r in srules if r["metadata"]["api"] in ("express.Request.body",
                                                                                     "express.Request.headers")),
                         ["overlay-poi-javascript--express-Request-body--src_sh-ts",
                          "overlay-poi-javascript--express-Request-headers--src_sh-ts"])
        self.assertTrue(all(r["id"].startswith("overlay-poi-javascript--") for r in srules))

    def test_EX_E39_the_positional_call_is_kept_and_base_selects_express_entries(self):
        sys.path.insert(0, str(ROOT / "build"))
        import overlay_javascript as ov
        # as feasibility-js.py calls it: five positional arguments
        first = ov.build(str(self.tsv), str(self.root), SURFACE, str(self.node_map), frozenset())
        cli = build(self.root, self.tsv, entries=self.node_map)
        self.assertEqual(cli.returncode, 0, cli.stderr)
        self.assertEqual(ov.render(first), cli.stdout)
        self.assertEqual([r["id"] for r in first.rules], NODE_IDS)
        second = ov.build(str(self.tsv), str(self.root), EX_SURFACE, str(self.ex_map), frozenset(), base=SURFACE)
        self.assertEqual([r["id"] for r in second.rules], EX_IDS)
        self.assertEqual({r["metadata"]["api"] for r in second.rules}, {"express.Request.body", "express.Request.headers"})


if __name__ == "__main__":
    unittest.main()
