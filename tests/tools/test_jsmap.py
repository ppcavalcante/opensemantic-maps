"""
tools/oracle/javascript/jsmap.js: oracle mode (js-map 03 Test plan T7, T8, T9,
T11a, T13, T14a, T15a, T52, T59, T62, T63a, T65a) on the fixture corpora
under tests/javascript/oracle/.

Every run goes through the Makefile's pinned NODE_BIN node by absolute path,
with the C55 allowlisted environment (PATH, a scratch HOME, LANG only) and the
repository root as cwd (C74). The tests skip when the tool package
(`make js-tool`) or the pinned node is absent; JS_REQUIRED=1 (make js-test)
makes their absence an error.
"""
import json, os, pathlib, re, shutil, subprocess, sys, tempfile, unicodedata, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
try:
    import yaml  # noqa: F401
    HAVE_YAML = True
except ImportError:
    HAVE_YAML = False
# These tests import build/ or tools/ code that needs PyYAML; .venv-oracle (make oracle-test)
# has none and must not get it (C41). make unit runs them with the repo's .venv (release C74).
needs_yaml = unittest.skipUnless(HAVE_YAML, "needs PyYAML: runs under make unit (.venv)")
JSMAP = ROOT / "tools/oracle/javascript/jsmap.js"
TOOL = ROOT / "tools/oracle/javascript"
FIX = ROOT / "tests/javascript/oracle"
sys.path.insert(0, str(ROOT / "tests/tools"))
from bindings_check import sidecar_problems, tree as listing  # noqa: E402


def pinned_node_bin():
    """the Makefile's `NODE_BIN :=` value, or None"""
    m = re.search(r"^NODE_BIN := (\S+)\s*$", (ROOT / "Makefile").read_text(), re.M)
    return pathlib.Path(m.group(1)) if m else None


NODE_BIN = pinned_node_bin()
NODE = NODE_BIN / "node" if NODE_BIN else None
HAVE_NODE = NODE is not None and NODE.is_file()
HAVE_TOOL = (TOOL / "node_modules/typescript/package.json").is_file()
if os.environ.get("JS_REQUIRED") and not (HAVE_NODE and HAVE_TOOL):
    raise RuntimeError(f"JS_REQUIRED=1 and the pinned node ({NODE}) or the tool package "
                       f"({TOOL}/node_modules, make js-tool) is absent")
needs_js = unittest.skipUnless(HAVE_NODE and HAVE_TOOL, "needs the pinned node and make js-tool")


def scrubbed_env(home, **extra):
    """the C55 allowlist, plus `extra`; never the parent's environment"""
    env = {"PATH": f"{NODE_BIN}:/usr/bin:/bin", "HOME": home, "LANG": "C.UTF-8"}
    env.update(extra)
    return env


def run_jsmap(*args, extra_env=None, timeout=600, raw=False):
    """jsmap.js <args> as a C55 caller runs it -> CompletedProcess (text; bytes when `raw`,
    so a byte comparison sees what universal newlines would fold, such as `\r\n`)"""
    with tempfile.TemporaryDirectory() as home:
        return subprocess.run([str(NODE), str(JSMAP), *args],
                              env=scrubbed_env(home, **(extra_env or {})), cwd=ROOT,
                              capture_output=True, text=not raw, timeout=timeout)


_TMP = []


def scratch():
    """a temporary directory removed at tearDownModule"""
    d = tempfile.TemporaryDirectory()
    _TMP.append(d)
    return pathlib.Path(d.name)


def tearDownModule():
    for d in _TMP:
        d.cleanup()


def oracle_args(fixture, files=None, deps=None, surface=None, tool=TOOL, paths=None):
    """the oracle argv for a fixture directory; `files` defaults to every file
    under <fixture>/src, relative to the fixture, sorted; `deps` to
    <fixture>/deps, else an empty directory; `paths` a --paths file, if given"""
    fixture = pathlib.Path(fixture)
    if files is None:
        files = sorted(str(p.relative_to(fixture)) for p in (fixture / "src").rglob("*")
                       if p.is_file() or p.is_symlink())
    listing = scratch() / "files"
    listing.write_text("".join(f + "\n" for f in files))
    if deps is None:
        deps = fixture / "deps" if (fixture / "deps").is_dir() else scratch()
    return ["oracle", "--tool", str(tool), "--surface", str(surface or FIX / "basic/surface.txt"),
            "--root", str(fixture), "--files", str(listing), "--deps", str(deps)] + (
            ["--paths", str(paths)] if paths else [])


def oracle(fixture, extra_env=None, **kw):
    return run_jsmap(*oracle_args(fixture, **kw), extra_env=extra_env)


def rows(stdout):
    return [line.split("\t") for line in stdout.splitlines()]


def sites(stdout):
    """{(id, form, file, line)} of the site lines (an Express site's `shape=` column, express-map
    slice 2, left out)"""
    return {tuple(r[:4]) for r in rows(stdout) if not r[0].startswith("#")}


def counts(stdout, category):
    """[(file, line)] of the `#count <category>` lines, in order"""
    return [(r[2], r[3]) for r in rows(stdout) if r[0] == "#count" and r[1] == category]


@needs_js
class Oracle(unittest.TestCase):

    def assertOk(self, p):
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])

    def test_JS_T7_basic_fixture_equals_expected_tsv(self):
        p = oracle(FIX / "basic")
        self.assertOk(p)
        self.assertEqual(p.stdout, (FIX / "basic/expected.tsv").read_text())

    def test_JS_T7_named_sites_and_no_module_object_read(self):
        p = oracle(FIX / "basic")
        self.assertOk(p)
        s = sites(p.stdout)
        for site in [("fs.createWriteStream", "call", "src/b.js", "4"),
                     ("fs.WriteStream.write", "call", "src/b.js", "4"),        # C63
                     ("http.ServerResponse.write", "call", "src/a.ts", "5"),   # C63, through a dependency type
                     ("http.ServerResponse.end", "call", "src/b.js", "9"),
                     ("globalThis.require", "call", "src/b.js", "1"),
                     ("fs/promises.readFile", "call", "src/b.js", "7"),
                     ("http.IncomingMessage.event:end", "event", "src/b.js", "9")]:
            self.assertIn(site, s)
        # `fs` and `fs.promises` are module objects: no read site on b.js lines 4 and 7
        self.assertEqual({x for x in s if x[1] == "read" and x[2] == "src/b.js" and x[3] in ("4", "7")}, set())


    def test_JS_T8_event_key_from_the_signature_never_from_argument_text(self):
        # e.js: line 3 e.on('x\ty', f) on a plain EventEmitter, line 5 e.on(k, f) with k a string
        p = oracle(FIX / "events", files=["src/e.js"])
        self.assertOk(p)
        self.assertEqual([r for r in rows(p.stdout) if len(r) > 1 and r[1] == "event"], [])
        self.assertNotIn("event:", p.stdout)
        self.assertEqual(counts(p.stdout, "event-generic"), [("src/e.js", "3"), ("src/e.js", "5")])

    def test_JS_T8_internal_event_emitter_events_take_the_receivers_class(self):
        # net.Server and ChildProcess declare their events only as
        # `interface X extends InternalEventEmitter<XEventMap>` (net.d.ts:760, map key
        # "connection" at :619; child_process.d.ts:473, key "exit" at :14): the id is
        # the class that instantiates the map, never events.InternalEventEmitter (C32)
        p = oracle(FIX / "events", files=["src/internal.js"])
        self.assertOk(p)
        s = sites(p.stdout)
        for site in [("net.Server.event:connection", "event", "src/internal.js", "2"),
                     ("net.Server.on", "call", "src/internal.js", "2"),
                     ("child_process.ChildProcess.event:exit", "event", "src/internal.js", "4"),
                     ("child_process.ChildProcess.on", "call", "src/internal.js", "4")]:
            self.assertIn(site, s)
        self.assertNotIn("InternalEventEmitter", p.stdout)

    def test_JS_T8_a_string_bracket_subscription_is_a_member_call_and_an_event(self):
        # internal.js line 6: srv['on']('connection', f) on a net.Server
        p = oracle(FIX / "events", files=["src/internal.js"])
        self.assertOk(p)
        s = sites(p.stdout)
        self.assertIn(("net.Server.on", "call", "src/internal.js", "6"), s)
        self.assertIn(("net.Server.event:connection", "event", "src/internal.js", "6"), s)
        self.assertEqual(counts(p.stdout, "event-generic"), [("src/internal.js", "8")])

    def test_JS_T8_a_union_receiver_with_no_single_class_is_counted_not_named(self):
        # internal.js line 8: (c ? net.createServer() : cp.spawn('x')).on('close', f);
        # net.Server and ChildProcess each instantiate InternalEventEmitter, so no one
        # class declares this `on`: the call is not-in-surface, the event event-generic
        p = oracle(FIX / "events", files=["src/internal.js"])
        self.assertOk(p)
        self.assertEqual({x for x in sites(p.stdout) if x[3] == "8" and x[0].endswith((".on", ":close"))}, set())
        self.assertIn(("src/internal.js", "8"), counts(p.stdout, "not-in-surface"))
        self.assertIn(("src/internal.js", "8"), counts(p.stdout, "event-generic"))
        self.assertNotIn("InternalEventEmitter", p.stdout)

    def test_JS_T9_membership_by_real_path_not_by_name(self):
        # aug.d.ts (corpus) adds `exec(): void` to "node:child_process"; use.ts line 3
        # calls it, line 4 calls the pinned exec(command)
        p = oracle(FIX / "membership", files=["src/use.ts"])
        self.assertOk(p)
        execs = {x for x in sites(p.stdout) if x[0] == "child_process.exec"}
        self.assertEqual(execs, {("child_process.exec", "call", "src/use.ts", "4")})
        self.assertEqual(counts(p.stdout, "declare-module"), [("src/aug.d.ts", "1")])

    def test_JS_T11a_jail_probes_counted_nothing_outside_read(self):
        # a.js: line 2 control; line 3 relative path out of the root; line 4 a symlink
        # out; line 5 a package only in a node_modules above the root; tsconfig.json
        # with `types: []`, `noLib` and include "../**" is never read
        fixture = FIX / "jail/root"
        p = oracle(fixture, files=["src/a.js"])
        self.assertOk(p)
        s = sites(p.stdout)
        self.assertIn(("fs.readFileSync", "call", "src/a.js", "2"), s)
        self.assertEqual({x for x in s if x[0] == "fs.readFileSync"},
                         {("fs.readFileSync", "call", "src/a.js", "2")})   # none from outside content
        self.assertEqual(counts(p.stdout, "refused-path"), [("src/a.js", "3"), ("src/a.js", "4")])
        # no outside path and no diagnostic text on stdout: every file column is the
        # listed file or `-`, and no line names the outside targets
        self.assertEqual({r[2] for r in rows(p.stdout)}, {"src/a.js", "-"})
        # line 5's package, only in the node_modules above the root, is unresolved (C93:
        # its specifier, a.js's own text, is the one corpus word printed)
        self.assertEqual(tagged(p.stdout, "#unresolved"), [("evilpkg", "src/a.js", "5")])
        rest = "".join(l + "\n" for l in p.stdout.splitlines() if not l.startswith("#unresolved\t"))
        for word in ("outside", "evil", "Cannot", "TS"):
            self.assertNotIn(word, rest)

    def test_JS_T11a_content_request_outside_the_roots_exits_1(self):
        p = oracle(FIX / "jail-read")            # /// <reference path="/etc/hosts" />
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertEqual(p.stdout, "")
        self.assertIn("refused-read", p.stderr)

    def test_JS_T11a_stderr_paths_are_escaped(self):
        # a refused read names its path on stderr: an ESC (or any Cc/Cf/Zl/Zp
        # character) in a corpus-chosen name is escaped, never written raw
        base = scratch()
        (base / "outside").mkdir()
        (base / "outside/\x1b[31mRED.d.ts").write_text("export {};\n")
        (base / "root/src").mkdir(parents=True)
        (base / "root/src/a.ts").write_text('/// <reference path="../../outside/\x1b[31mRED.d.ts" />\nexport {};\n')
        p = oracle(base / "root", files=["src/a.ts"])
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertEqual(p.stdout, "")
        self.assertIn("refused-read", p.stderr)
        self.assertRegex(p.stderr, r"\A(?:jsmap: [\x20-\x7e]*\n)+\Z")
        self.assertIn("\\u001b[31mRED.d.ts", p.stderr)

    def test_JS_T11a_listed_path_resolving_outside_the_root_exits_1(self):
        p = oracle(FIX / "jail/root", files=["src/a.js", "src/link.js"])
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertEqual(p.stdout, "")
        self.assertRegex(p.stderr, r"^jsmap: .*src/link\.js")

    def test_JS_T11a_a_list_with_no_existing_file_is_refused(self):
        # a run that checks nothing must not report success, nor fail for another reason
        for files in ([], ["src/missing.js"]):
            with self.subTest(files=files):
                p = oracle(FIX / "basic", files=files)
                self.assertEqual(p.returncode, 1, p.stderr)
                self.assertEqual(p.stdout, "")
                self.assertEqual(p.stderr, "jsmap: --files lists no existing file\n")

    def test_JS_T11a_a_listed_file_given_twice_is_refused(self):
        # (a second spelling such as src/../src/a.ts is refused as not canonical, T11b;
        # a symlink inside the root is the other way to list one file twice)
        base = tree(scratch(), {"src/a.ts": "export {};\n"})
        (base / "src/b.ts").symlink_to("a.ts")
        for root, files in ((FIX / "basic", ["src/a.ts", "src/a.ts"]), (base, ["src/a.ts", "src/b.ts"])):
            with self.subTest(files=files):
                p = oracle(root, files=files)
                self.assertEqual(p.returncode, 1, p.stderr)
                self.assertEqual(p.stdout, "")
                self.assertRegex(p.stderr, r"^jsmap: .*src/a\.ts.*more than once")

    def test_JS_T13_unicode_escape_resolved_and_counted(self):
        p = oracle(FIX / "unicode")              # u.js line 2: eval(x)
        self.assertOk(p)
        self.assertIn(("globalThis.eval", "call", "src/u.js", "2"), sites(p.stdout))
        self.assertEqual(counts(p.stdout, "unicode-escape"), [("src/u.js", "2")])

    def test_JS_T14a_limit_kills_the_oracle_exit_124_and_no_stdout(self):
        # C29: killed by tools/limit.py, the oracle has printed nothing (it prints only
        # after the whole run succeeds). That no TSV is renamed is the regress
        # recipe's promise, checked by T14b in slice 7
        big = scratch()
        (big / "src").mkdir()
        (big / "src/big.js").write_text("const fs = require('fs');\n" + "fs.readFileSync('x');\n" * 60000)
        with tempfile.TemporaryDirectory() as home:
            p = subprocess.run([sys.executable, "tools/limit.py", "--seconds", "1", "--",
                                str(NODE), str(JSMAP), *oracle_args(big)],
                               env=scrubbed_env(home), cwd=ROOT, capture_output=True, text=True, timeout=120)
        self.assertEqual(p.returncode, 124, p.stderr)
        self.assertEqual(p.stdout, "")

    def test_JS_T15a_refuses_a_polluted_environment(self):
        # C55: every variable outside the allowlist PATH, HOME, LANG is refused; the
        # values are harmless ones node starts with (paths into a scratch directory)
        tmp = scratch()
        for k, v in [("npm_config_registry", "x"), ("NPM_CONFIG_CACHE", "/nonexistent"),
                     ("NODE_OPTIONS", "--no-warnings"), ("NODE_PATH", "/nonexistent"),
                     ("NODE_TLS_REJECT_UNAUTHORIZED", "0"), ("NODE_EXTRA_CA_CERTS", "/nonexistent"),
                     ("NODE_COMPILE_CACHE", str(tmp / "cc")), ("NODE_PRESERVE_SYMLINKS", "1"),
                     ("NODE_REDIRECT_WARNINGS", str(tmp / "w")), ("NODE_V8_COVERAGE", str(tmp / "cov")),
                     ("NODE_ICU_DATA", ""), ("OPENSSL_CONF", ""), ("NODE_DEBUG", "fs"),
                     ("NODE_DEBUG_NATIVE", ""), ("LC_ALL", "C"), ("TZ", "UTC"), ("JSMAP_ANYTHING", "1")]:
            with self.subTest(k):
                p = oracle(FIX / "basic", extra_env={k: v})
                self.assertEqual(p.returncode, 3, p.stderr)
                self.assertEqual(p.stdout, "")
                self.assertIn(k, p.stderr)

    def test_JS_T15a_test_helper_never_passes_the_parent_environment(self):
        marker = scratch() / "marker"
        canary = scratch() / "canary.js"
        canary.write_text(f"require('fs').writeFileSync({str(marker)!r}, 'ran');\n")
        old = os.environ.get("NODE_OPTIONS")
        os.environ["NODE_OPTIONS"] = f"--require={canary}"
        try:
            p = oracle(FIX / "basic")
        finally:
            if old is None:
                del os.environ["NODE_OPTIONS"]
            else:
                os.environ["NODE_OPTIONS"] = old
        self.assertOk(p)
        self.assertFalse(marker.exists())

    def fake_tool(self, ts_version, marker):
        """a tool root whose typescript/package.json says `ts_version` and whose
        typescript.js writes `marker` when loaded"""
        t = scratch() / "tool"
        lib = t / "node_modules/typescript/lib"
        lib.mkdir(parents=True)
        (t / "node_modules/typescript/package.json").write_text(f'{{"name": "typescript", "version": "{ts_version}"}}\n')
        (lib / "typescript.js").write_text(f"require('fs').writeFileSync({str(marker)!r}, 'loaded');\n"
                                           f"module.exports = {{version: {ts_version!r}}};\n")
        return t

    def test_JS_T52_decoy_typescript_above_the_tool_is_never_loaded(self):
        marker = scratch() / "marker"
        decoy = self.fake_tool("6.0.3", marker)                  # <decoy>/node_modules/typescript
        tool = decoy / "inner"                                   # a --tool with no node_modules
        tool.mkdir()
        p = oracle(FIX / "basic", tool=tool)
        self.assertEqual(p.returncode, 4, p.stderr)
        self.assertRegex(p.stderr, r"^jsmap: .*typescript")
        self.assertEqual(p.stdout, "")
        self.assertFalse(marker.exists())

    def test_JS_T52_wrong_typescript_version_exits_4_without_loading_it(self):
        marker = scratch() / "marker"
        p = oracle(FIX / "basic", tool=self.fake_tool("6.0.2", marker))
        self.assertEqual(p.returncode, 4, p.stderr)
        self.assertEqual(p.stdout, "")
        self.assertFalse(marker.exists())

    def test_JS_T52_requires_only_node_builtins_or_paths_under_the_tool(self):
        src = JSMAP.read_text()
        self.assertNotRegex(src, r"(?m)^\s*import\b")
        self.assertNotRegex(src, r"\bimport\s*\(")
        literal = re.findall(r"\brequire\(\s*(['\"`])(.*?)\1\s*\)", src)
        self.assertEqual({m for _, m in literal if not m.startswith("node:")}, set())
        dynamic = re.findall(r"\brequire\(\s*([^'\"`\s][^)]*)\)", src)
        self.assertEqual(len(dynamic), 1, dynamic)
        # the one computed require: TypeScript at a real path checked to lie under --tool
        self.assertRegex(dynamic[0], r"^path\.join\(under\('typescript'")

    def test_JS_T57_an_unprintable_path_is_fatal_never_printed(self):
        # a corpus file pulled in by an import (not in LIST) whose name holds a tab,
        # a newline, a C1 control or a bidi control would forge TSV lines through its
        # `declare global` count; such a name in LIST is refused the same way
        # also the Arabic letter mark, zero-width and directional marks, the line and
        # paragraph separators and the BOM (security re-review rr2)
        for name in ("e\tq\n#count\tforged\tx\t9\nz.ts", "a\u202eb.ts", "c\u0085d.ts",
                     "b\u200fq.ts", "c\u061cq.ts", "d\u2028#count_x.ts", "e\u200bq.ts",
                     "f\u200eq.ts", "g\u2029q.ts", "h\ufeffq.ts", "i\u200cq.ts", "j\u200dq.ts"):
            with self.subTest(name=name):
                root = scratch()
                (root / "src").mkdir()
                (root / "src" / name).write_text("export {};\ndeclare global { var zz: number }\n")
                (root / "src/a.ts").write_text(f"import {json.dumps('./' + name[:-3] + '.js')};\n")
                p = oracle(root, files=["src/a.ts"])
                self.assertEqual(p.returncode, 1, p.stderr)
                self.assertEqual(p.stdout, "")
                self.assertRegex(p.stderr, r"^jsmap: a path in the program holds a control or bidi character: [\x20-\x7e]*\n$")
                p = oracle(root, files=["src/" + name] if "\n" not in name else ["src/a.ts", "src/" + name])
                self.assertEqual(p.returncode, 1, p.stderr)
                self.assertEqual(p.stdout, "")

    def test_JS_T57_site_and_file_lines_name_only_listed_files(self):
        # C53: every <file> column of a site, #file, #framework or #unresolved line is a LIST line
        for fixture, files in [(FIX / "basic", ["src/a.ts", "src/b.js"]),
                               (FIX / "membership", ["src/use.ts", "src/nolib.ts", "src/glob.ts"]),
                               (FIX / "jail/root", ["src/a.js"])]:
            with self.subTest(fixture=fixture.name):
                p = oracle(fixture, files=files)
                self.assertOk(p)
                self.assertTrue({r[2] for r in rows(p.stdout) if not r[0].startswith("#")
                                 or r[0] in ("#file", "#framework", "#unresolved")} <= set(files))

    def test_JS_T52_js_tool_refuses_an_npm_other_than_the_pinned_one(self):
        # NODE_BIN/npm is a symlink to Homebrew's global npm, outside the pinned Cellar:
        # the recipe checks its version before npm ci runs (NPM_VERSION is overridden
        # here to a version that cannot match)
        stamp = TOOL / "node_modules/.package-lock.json"
        before = stamp.stat().st_mtime_ns
        with tempfile.TemporaryDirectory() as home:
            p = subprocess.run(["make", "js-tool", "NPM_VERSION=0.0.0"], cwd=ROOT, capture_output=True, text=True,
                               env={"PATH": "/usr/bin:/bin", "HOME": home}, timeout=300)
        self.assertNotEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("is not 0.0.0", p.stderr)
        self.assertEqual(stamp.stat().st_mtime_ns, before)        # npm ci never ran

    def test_JS_T59_two_typings_roots_exit_1(self):
        p = oracle(FIX / "tworoots")
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertEqual(p.stdout, "")
        self.assertIn("@types/node root", p.stderr)

    def test_JS_T59_no_lib_esnext_in_the_program_exits_1(self):
        t = scratch() / "tool"
        nm = t / "node_modules"
        for rel in ("@types/node", "undici-types"):
            shutil.copytree(TOOL / "node_modules" / rel, nm / rel)
        for rel in ("types-node-22", "types-node-24"):
            (nm / rel).mkdir(parents=True)
            shutil.copy(TOOL / "node_modules" / rel / "package.json", nm / rel)
        (nm / "typescript/lib").mkdir(parents=True)
        shutil.copy(TOOL / "node_modules/typescript/package.json", nm / "typescript")
        shutil.copy(TOOL / "node_modules/typescript/lib/typescript.js", nm / "typescript/lib")   # no lib.*.d.ts
        p = oracle(FIX / "basic", tool=t)
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertEqual(p.stdout, "")
        self.assertIn("lib.esnext.d.ts", p.stderr)

    def test_JS_T59_no_default_lib_and_declare_global_counted(self):
        # nolib.ts line 1: /// <reference no-default-lib="true"/>; glob.ts line 2: declare global
        p = oracle(FIX / "membership", files=["src/nolib.ts", "src/glob.ts"])
        self.assertOk(p)
        self.assertEqual(counts(p.stdout, "no-default-lib"), [("src/nolib.ts", "1")])
        self.assertEqual(counts(p.stdout, "declare-global"), [("src/glob.ts", "2")])
        self.assertIn(("globalThis.Math.max", "call", "src/nolib.ts", "2"), sites(p.stdout))   # the lib still loads

    def test_JS_T7_destructured_and_bracketed_properties_are_read_sites(self):
        # C36 (2): a property that is not a callee is a read (or write) site, however
        # it is reached. argv, env and exitCode are members of interface Process
        # (process.d.ts:819, :1128, :1205); readFileSync is a function, never a read
        p = oracle(FIX / "reads")
        self.assertOk(p)
        s = sites(p.stdout)
        for site in [("globalThis.NodeJS.Process.argv", "read", "src/r.js", "1"),   # const { argv } = process
                     ("globalThis.NodeJS.Process.env", "read", "src/r.js", "1"),    # const { env: environment } = process
                     ("globalThis.NodeJS.Process.env", "read", "src/r.js", "2"),    # process['env']
                     ("globalThis.NodeJS.Process.exitCode", "write", "src/r.js", "3")]:
            self.assertIn(site, s)
        self.assertEqual({x for x in s if x[3] == "4"}, {("globalThis.require", "call", "src/r.js", "4")})

    def test_JS_T7_assignment_and_for_of_destructuring_are_read_sites(self):
        # r.js line 6: ({ argv: a1, execPath } = process); line 7:
        # for (const { env } of [process]) {}. argv, execPath and env are members of
        # interface Process (process.d.ts:819, :871, :1128)
        p = oracle(FIX / "reads")
        self.assertOk(p)
        s = sites(p.stdout)
        for site in [("globalThis.NodeJS.Process.argv", "read", "src/r.js", "6"),
                     ("globalThis.NodeJS.Process.execPath", "read", "src/r.js", "6"),
                     ("globalThis.NodeJS.Process.env", "read", "src/r.js", "7")]:
            self.assertIn(site, s)

    def test_JS_T62_aliases_resolved_and_export_equals_elided(self):
        p = oracle(FIX / "aliases")
        self.assertOk(p)
        s = sites(p.stdout)
        for site in [("path.join", "call", "src/a.js", "2"),          # path.join(a)
                     ("path.join", "call", "src/a.js", "3"),          # path.posix.join(a)
                     ("fs/promises.readFile", "call", "src/a.js", "4"),
                     ("events.once", "call", "src/a.js", "7"),
                     ("stream.Readable", "new", "src/a.js", "8")]:
            self.assertIn(site, s)
        self.assertEqual({x for x in s if x[1] in ("read", "write")}, set())   # fs.promises, path.posix
        self.assertEqual({x for x in s if x[0].startswith(("path.path.", "events.EventEmitter.once", "stream.Stream."))}, set())
        self.assertEqual(counts(p.stdout, "not-in-surface"), [])

    def test_JS_T63a_signature_ids(self):
        p = oracle(FIX / "signatures")
        self.assertOk(p)
        s = sites(p.stdout)
        for site in [("globalThis.require", "call", "src/s.js", "1"),       # require('./x')
                     ("globalThis.Function", "new", "src/s.js", "2"),       # new Function('x')
                     ("globalThis.Function", "call", "src/s.js", "3"),      # Function('x')
                     ("url.URL", "new", "src/s.js", "5"),                   # new URL(u), no import
                     ("url.URL", "new", "src/s.js", "6"),                   # new (require('url').URL)(u)
                     ("globalThis.Buffer.from", "call", "src/s.js", "7"),
                     ("globalThis.JSON.parse", "call", "src/s.js", "8"),
                     # C61: the signature is RequireResolve's, the callee the `resolve` member of Require
                     ("globalThis.require.resolve", "call", "src/s.js", "9")]:
            self.assertIn(site, s)
        self.assertEqual({x for x in s if x[0].startswith(("globalThis.NodeJS.Require", "globalThis.FunctionConstructor",
                                                           "globalThis.BufferConstructor", "globalThis.URL"))}, set())

    def test_JS_T6_runtime_lists_each_builtin_modules_own_exports(self):
        p = run_jsmap("runtime", "--tool", str(TOOL))
        self.assertOk(p)
        lines = p.stdout.splitlines()
        self.assertEqual(lines, sorted(set(lines)))
        self.assertIn("fs\treadFileSync", lines)
        self.assertTrue(all(len(line.split("\t")) == 2 for line in lines))
        # the modules node lists itself, with a leading `node:` stripped (C59: on
        # v26.7.0 node:sea, node:sqlite, node:test and node:test/reporters carry it)
        with tempfile.TemporaryDirectory() as home:
            q = subprocess.run([str(NODE), "-p", "require('module').builtinModules.join('\\n')"],
                               env=scrubbed_env(home), capture_output=True, text=True, timeout=60)
        builtin = {m.removeprefix("node:") for m in q.stdout.split()}
        modules = {line.split("\t")[0] for line in lines}
        self.assertTrue(modules <= builtin, modules - builtin)
        self.assertTrue({"sea", "sqlite", "test", "test/reporters", "fs", "child_process"} <= modules)
        self.assertNotIn("node:", p.stdout)

    def test_JS_T6_runtime_refuses_node_options(self):
        # `--require=x` with no file x makes node itself exit 1 before jsmap.js runs,
        # so the preload is a file that exists and does nothing: the guard then sees it
        x = scratch() / "x.js"
        x.write_text("")
        p = run_jsmap("runtime", "--tool", str(TOOL), extra_env={"NODE_OPTIONS": f"--require={x}"})
        self.assertEqual(p.returncode, 3, p.stderr)
        self.assertEqual(p.stdout, "")

    def test_JS_T15b_surface_and_runtime_refuse_a_polluted_environment(self):
        for args in (["runtime", "--tool", str(TOOL)], ["surface", "--tool", str(TOOL), "--node", "26"]):
            for k, v in [("npm_config_registry", "x"), ("NODE_OPTIONS", "--no-warnings"),
                         ("NODE_PATH", "/nonexistent"), ("JSMAP_ANYTHING", "1")]:
                with self.subTest(mode=args[0], var=k):
                    p = run_jsmap(*args, extra_env={k: v})
                    self.assertEqual(p.returncode, 3, p.stderr)
                    self.assertEqual(p.stdout, "")
                    self.assertIn(k, p.stderr)

    def test_JS_T15b_surface_and_runtime_check_the_tool_pin(self):
        marker = scratch() / "marker"
        tool = self.fake_tool("6.0.2", marker)
        for args in (["runtime", "--tool", str(tool)], ["surface", "--tool", str(tool), "--node", "22"]):
            with self.subTest(mode=args[0]):
                p = run_jsmap(*args)
                self.assertEqual(p.returncode, 4, p.stderr)
                self.assertEqual(p.stdout, "")
                self.assertFalse(marker.exists())

    def test_JS_T65a_error_file_and_semantic_file(self):
        # bad.js: syntax error on line 3; sem.js: a semantic error on line 3, sites on 1-2
        p = oracle(FIX / "errors")
        self.assertOk(p)
        self.assertEqual(counts(p.stdout, "error-file"), [("src/bad.js", "3")])
        self.assertEqual(counts(p.stdout, "semantic-file"), [("src/sem.js", "3")])
        self.assertEqual([r for r in rows(p.stdout) if r[2] == "src/bad.js" and r[:2] != ["#count", "error-file"]], [])
        self.assertIn(["#file", "-", "src/sem.js", "1"], rows(p.stdout))
        self.assertIn(("fs.readFileSync", "call", "src/sem.js", "2"), sites(p.stdout))


def tree(base, files):
    """write {relative path: text} under base -> base"""
    for rel, text in files.items():
        p = base / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    return base


def tagged(stdout, tag):
    """[(field 2, file, line)] of the `<tag>` lines, in order"""
    return [tuple(r[1:]) for r in rows(stdout) if r[0] == tag]


@needs_js
class DepsOracle(unittest.TestCase):
    """the oracle over a corpus's dependencies (slice 3): --deps, --paths, #framework,
    #unresolved (C38, C42, C49, C53, C63, C93)"""

    def assertOk(self, p):
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])

    # basic/a.ts (deps/node_modules/fakeexp: `/// <reference types="node" />`, Request extends
    # http.IncomingMessage, Response extends http.ServerResponse): line 4 req.on('data'),
    # line 5 res.write('x'), line 6 req.headers, line 9 c.stdout.on('data') on a ChildProcess
    FRAMEWORK = {("http.IncomingMessage.on", "src/a.ts", "4"), ("http.IncomingMessage.event:data", "src/a.ts", "4"),
                 ("http.ServerResponse.write", "src/a.ts", "5"), ("http.IncomingMessage.headers", "src/a.ts", "6")}

    def test_JS_T10_one_typings_root_through_a_dependency_and_its_events_marked(self):
        p = oracle(FIX / "basic")
        self.assertOk(p)                           # exit 0: exactly the pinned @types/node root (C24)
        self.assertIn(("http.IncomingMessage.event:data", "event", "src/a.ts", "4"), sites(p.stdout))
        self.assertIn(("http.IncomingMessage.event:data", "src/a.ts", "4"), tagged(p.stdout, "#framework"))

    def test_JS_T12_a_node_member_through_a_framework_type_is_marked(self):
        p = oracle(FIX / "basic")
        self.assertOk(p)
        self.assertIn(("http.IncomingMessage.headers", "read", "src/a.ts", "6"), sites(p.stdout))
        self.assertEqual(set(tagged(p.stdout, "#framework")), self.FRAMEWORK)
        # every #framework line has its ordinary site line beside it
        for fid, file, line in tagged(p.stdout, "#framework"):
            self.assertTrue({x for x in sites(p.stdout) if (x[0], x[2], x[3]) == (fid, file, line)})

    def test_JS_T64_inherited_ids_through_a_framework_type_and_a_node_type(self):
        p = oracle(FIX / "basic")
        self.assertOk(p)
        s = sites(p.stdout)
        self.assertIn(("http.ServerResponse.write", "call", "src/a.ts", "5"), s)
        self.assertIn(("http.ServerResponse.write", "src/a.ts", "5"), tagged(p.stdout, "#framework"))
        self.assertIn(("fs.WriteStream.write", "call", "src/b.js", "4"), s)
        # a Node receiver is never framework: fs.createWriteStream(p), c.stdout, b.js's createServer callback
        self.assertEqual({x for x in tagged(p.stdout, "#framework") if x[1] == "src/b.js" or x[2] in ("9", "11")}, set())

    def deps_tree(self):
        """<base>/node_modules/sibling (a decoy where a repository's node_modules would be),
        <base>/corpus/node_modules/sibling (a decoy in the corpus's parent), the corpus
        <base>/corpus/c and its deps <base>/deps/node_modules/{user,sibling}: user imports
        its sibling, whose S extends stream.Readable; each decoy's S has no Node base"""
        decoy = "export interface S { decoy(): void }\nexport function read(): void;\n"
        return tree(scratch(), {
            "node_modules/sibling/package.json": '{"name":"sibling","version":"1.0.0","types":"index.d.ts"}',
            "node_modules/sibling/index.d.ts": decoy,
            "corpus/node_modules/sibling/package.json": '{"name":"sibling","version":"1.0.0","types":"index.d.ts"}',
            "corpus/node_modules/sibling/index.d.ts": decoy,
            "corpus/c/src/a.ts": "import { make } from 'user';\nimport { read } from 'sibling';\nmake().read();\nread();\n",
            "deps/node_modules/user/package.json": '{"name":"user","version":"1.0.0","types":"index.d.ts"}',
            "deps/node_modules/user/index.d.ts": "import { S } from 'sibling';\nexport function make(): S;\n",
            "deps/node_modules/sibling/package.json": '{"name":"sibling","version":"1.0.0","types":"index.d.ts"}',
            "deps/node_modules/sibling/index.d.ts": "/// <reference types=\"node\" />\nimport { Readable } from 'stream';\n"
                                                    "export interface S extends Readable {}\nexport function read(): void;\n",
        })

    def test_JS_T53_bare_specifiers_resolve_in_the_deps_only(self):
        base = self.deps_tree()
        p = oracle(base / "corpus/c", files=["src/a.ts"], deps=base / "deps",
                   surface=ROOT / "coverage/javascript-api-surface.txt")
        self.assertOk(p)
        # the sibling resolved inside the deps: S's read() is stream.Readable's, marked framework
        self.assertIn(("stream.Readable.read", "call", "src/a.ts", "3"), sites(p.stdout))
        self.assertIn(("stream.Readable.read", "src/a.ts", "3"), tagged(p.stdout, "#framework"))
        self.assertEqual(tagged(p.stdout, "#unresolved"), [])
        self.assertNotIn("decoy", p.stdout)
        self.assertEqual(counts(p.stdout, "refused-path"), [])
        with self.subTest("with no deps, nothing above the root is searched"):
            p = oracle(base / "corpus/c", files=["src/a.ts"], deps=scratch(),
                       surface=ROOT / "coverage/javascript-api-surface.txt")
            self.assertOk(p)
            self.assertEqual(tagged(p.stdout, "#unresolved"), [("sibling", "src/a.ts", "2"), ("user", "src/a.ts", "1")])
            self.assertEqual({x for x in sites(p.stdout) if x[0].startswith("stream.")}, set())

    def test_JS_T56_augmentations_from_dependency_typings_counted_never_sites(self):
        root = tree(scratch() / "c", {
            "src/a.ts": "import 'aug';\nimport { readFileSync } from 'fs';\nreadFileSync(1);\nreadFileSync('x');\n",
        })
        deps = tree(scratch() / "deps", {
            "node_modules/aug/package.json": '{"name":"aug","version":"1.0.0","types":"index.d.ts"}',
            "node_modules/aug/index.d.ts": "/// <reference path=\"./glob.d.ts\" />\n"
                                           "declare module \"fs\" {\n  function readFileSync(x: 1): void;\n}\nexport {};\n",
            "node_modules/aug/glob.d.ts": "declare global {\n  var augmented: number;\n}\nexport {};\n",
        })
        p = oracle(root, files=["src/a.ts"], deps=deps)
        self.assertOk(p)
        self.assertEqual({x for x in sites(p.stdout) if x[0] == "fs.readFileSync"},
                         {("fs.readFileSync", "call", "src/a.ts", "4")})        # line 3 is the augmentation's
        self.assertEqual(counts(p.stdout, "declare-module"), [("<deps>/node_modules/aug/index.d.ts", "2")])
        self.assertEqual(counts(p.stdout, "declare-global"), [("<deps>/node_modules/aug/glob.d.ts", "1")])

    def test_JS_T73a_unresolved_bare_specifiers_counted_and_paths_resolve_workspace_packages(self):
        root = tree(scratch() / "c", {
            "src/a.ts": "import '@fake/missing';\nimport { f } from '@ws/pkg';\nimport { readFileSync } from 'node:fs';\n"
                        "import { g } from './b';\nf(); g(); readFileSync('x');\n",
            "src/b.ts": "export function g() {}\n",
            "packages/pkg/src/index.ts": "import { readFileSync } from 'fs';\nexport function f() { return readFileSync('y'); }\n",
            "paths.json": json.dumps({"@ws/pkg": "packages/pkg/src/index.ts"}),
        })
        files = ["src/a.ts", "src/b.ts"]
        p = oracle(root, files=files)
        self.assertOk(p)
        self.assertEqual(tagged(p.stdout, "#unresolved"), [("@fake/missing", "src/a.ts", "1"), ("@ws/pkg", "src/a.ts", "2")])
        p = oracle(root, files=files, paths=root / "paths.json")
        self.assertOk(p)
        self.assertEqual(tagged(p.stdout, "#unresolved"), [("@fake/missing", "src/a.ts", "1")])
        # the mapped file is in the program: f() is typed from it, and its own sites are
        # not printed (not in LIST)
        self.assertNotIn("packages/pkg/src/index.ts", p.stdout)
        with self.subTest("a paths value outside --root, absent, or not a file is refused"):
            for value in ("../outside.ts", "packages/pkg/src/missing.ts", "packages/pkg/src", "/etc/hosts"):
                bad = scratch() / "paths.json"
                bad.write_text(json.dumps({"@ws/pkg": value}))
                q = oracle(root, files=files, paths=bad)
                self.assertEqual((q.returncode, q.stdout), (1, ""), q.stderr)
                self.assertRegex(q.stderr, r"^jsmap: --paths")
        for why, value in {"a .md file": "README.md", "a .json file": "paths.json",
                           "a declaration file": "packages/pkg/src/types.d.ts"}.items():
            with self.subTest(f"a paths value that is not a source file (C45): {why}"):
                (root / "README.md").write_text("# x\n")
                (root / "packages/pkg/src/types.d.ts").write_text("export {};\n")
                bad = scratch() / "paths.json"
                bad.write_text(json.dumps({"@ws/pkg": value}))
                q = oracle(root, files=files, paths=bad)
                self.assertEqual((q.returncode, q.stdout), (1, ""), q.stderr)
                self.assertRegex(q.stderr, r"^jsmap: --paths: @ws/pkg: not a source file")
        with self.subTest("a paths key that is no package name, or a file that is no JSON object"):
            for text in (json.dumps({"./x": "src/b.ts"}), json.dumps(["src/b.ts"]), "{"):
                bad = scratch() / "paths.json"
                bad.write_text(text)
                q = oracle(root, files=files, paths=bad)
                self.assertEqual((q.returncode, q.stdout), (1, ""), q.stderr)
        with self.subTest("an error file prints its error-file count alone (C64), no #unresolved"):
            r3 = tree(scratch() / "c", {"src/bad.ts": "import '@fake/missing';\nconst = ;\n"})
            q = oracle(r3, files=["src/bad.ts"])
            self.assertOk(q)
            self.assertEqual([r for r in rows(q.stdout) if r[2] == "src/bad.ts"], [["#count", "error-file", "src/bad.ts", "2"]])
        with self.subTest("an unprintable specifier is escaped, never printed raw"):
            r2 = tree(scratch() / "c", {"src/a.ts": "import 'x\u202ey';\nimport 'p\\tq';\n"})
            q = oracle(r2, files=["src/a.ts"])
            self.assertOk(q)
            self.assertEqual(tagged(q.stdout, "#unresolved"), [("p\\u0009q", "src/a.ts", "2"), ("x\\u202ey", "src/a.ts", "1")])


@needs_js
class Slice7Oracle(unittest.TestCase):
    """the oracle after slice 6's STOP (C99 (2)): the lib set, the `new` id and
    the qualifier reads (C101)"""

    def assertOk(self, p):
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])

    def test_JS_T74_a_lib_reference_outside_the_tool_adds_no_lib(self):
        # libref: deps/node_modules/domdep/index.d.ts line 1 and src/b.ts line 1 hold
        # `/// <reference lib="dom" />`; a.ts imports domdep and line 3 is `new URL(u)`
        # with no import, b.ts line 3 `readFileSync('x')`. With lib.dom in the program
        # the global URL is DOM's (globalThis.URL); without it, @types/node's url.URL
        fixture = FIX / "libref"
        p = oracle(fixture, surface=fixture / "surface.txt")
        self.assertOk(p)
        s = sites(p.stdout)
        self.assertEqual(s, {("url.URL", "new", "src/a.ts", "3"), ("fs.readFileSync", "call", "src/b.ts", "3")})
        self.assertEqual({x[0] for x in s} - set(surface_ids(fixture / "surface.txt")), set())
        self.assertIn(["#file", "-", "src/b.ts", "1"], rows(p.stdout))
        # the fixture's deps lie under its root, so the dependency is named relative to the root
        self.assertEqual(counts(p.stdout, "lib-reference"),
                         [("deps/node_modules/domdep/index.d.ts", "1"), ("src/b.ts", "1")])
        for category in ("error-file", "refused-read", "refused-path"):
            self.assertEqual(counts(p.stdout, category), [], category)

    def test_JS_T74b_the_lib_set_is_decided_by_real_path(self):
        with self.subTest("a path reference to the tool's lib.dom.d.ts exits 1"):
            # libpath/src/a.ts line 1: /// <reference path="…/typescript/lib/lib.dom.d.ts" />,
            # a file inside the jail (the tool) but outside the lib.esnext.d.ts closure
            p = oracle(FIX / "libpath")
            self.assertEqual(p.returncode, 1, p.stderr)
            self.assertEqual(p.stdout, "")
            self.assertIn("lib.dom.d.ts", p.stderr)
        with self.subTest("a corpus file named lib.esnext.d.ts declares no globalThis id"):
            # libname/src/a.ts: line 1 references ./lib.esnext.d.ts (`declare var Foo`),
            # line 2 Foo.bar(), line 3 JSON.parse('1') from the real lib
            p = oracle(FIX / "libname", files=["src/a.ts"])
            self.assertOk(p)
            s = sites(p.stdout)
            self.assertEqual({x for x in s if "Foo" in x[0] or x[3] == "2"}, set())
            self.assertIn(("globalThis.JSON.parse", "call", "src/a.ts", "3"), s)

    def test_JS_T75_a_new_site_names_the_class_constructed(self):
        # newid/src/n.ts: line 2 new PassThrough(…) (PassThrough declares no constructor:
        # the resolved signature is Transform's); line 4 new S() of `class S extends
        # PassThrough {}`; line 6 new T() of a subclass of S with its own constructor.
        # newid/src/d.ts line 2: new Command('x') of deps/node_modules/cmddep's
        # `export declare class Command extends EventEmitter` (from 'node:events')
        fixture = FIX / "newid"
        p = oracle(fixture, surface=fixture / "surface.txt")
        self.assertOk(p)
        self.assertEqual({x for x in sites(p.stdout) if x[1] == "new"},
                         {("stream.PassThrough", "new", "src/n.ts", line) for line in ("2", "4", "6")}
                         | {("events.EventEmitter", "new", "src/d.ts", "2")})
        self.assertNotIn("stream.Transform\tnew", p.stdout)    # (line 5's super() is a call, not in C99 (2)(c))
        self.assertEqual(counts(p.stdout, "not-in-surface"), [])
        # C38, C42: a dependency's class is a framework site; a corpus subclass is not
        self.assertEqual(tagged(p.stdout, "#framework"), [("events.EventEmitter", "src/d.ts", "2")])

    def test_JS_T76_a_bare_global_that_only_qualifies_a_surface_member_is_no_site(self):
        # qualifiers/src/q.ts: line 3 Buffer.from(x); line 4 const B = Buffer; line 5
        # process.argv.slice(2); line 7 c.stdout.on('data', …) after line 6's spawn('ls').
        # j.js line 2: JSON.notAMember(x), a member with no surface id
        fixture = FIX / "qualifiers"
        p = oracle(fixture, surface=fixture / "surface.txt")
        self.assertOk(p)
        s = sites(p.stdout)
        self.assertIn(("globalThis.Buffer.from", "call", "src/q.ts", "3"), s)
        self.assertNotIn(("globalThis.Buffer", "read", "src/q.ts", "3"), s)
        self.assertIn(("globalThis.Buffer", "read", "src/q.ts", "4"), s)          # a value, not a qualifier
        self.assertIn(("globalThis.NodeJS.Process.argv", "read", "src/q.ts", "5"), s)   # member reads keep
        self.assertIn(("child_process.ChildProcessWithoutNullStreams.stdout", "read", "src/q.ts", "7"), s)
        self.assertNotIn(("globalThis.process", "read", "src/q.ts", "5"), s)      # qualifies argv, a surface id
        self.assertIn(("globalThis.JSON", "read", "src/j.js", "2"), s)
        self.assertEqual(counts(p.stdout, "qualifier-read"), [("src/q.ts", "3"), ("src/q.ts", "5")])


SURFACE = ROOT / "coverage/javascript-api-surface.txt"
# NodeJS.WriteStream's owner chain, nearest first, read by hand from the pinned
# @types/node 26.6.4: process.d.ts:150 `interface WriteStream extends tty.WriteStream`,
# tty.d.ts:62 `class WriteStream extends net.Socket`, net.d.ts:92 `class Socket
# extends stream.Duplex`; each of the four has rows in the committed surface
WRITESTREAM_CHAIN = ["globalThis.NodeJS.WriteStream", "tty.WriteStream", "net.Socket", "stream.Duplex"]


def facts(stdout):
    """{(kind, file, name): [id, ...]} of the `#fact` lines; a name with two lines fails"""
    out = {}
    for r in rows(stdout):
        if r[0] == "#fact":
            key = tuple(r[1:4])
            assert key not in out, f"two #fact lines for {key}"
            out[key] = r[4].split(",")
    return out


@needs_js
class Facts(unittest.TestCase):
    """slice 10 (C107, C108, C111 (2), (7)(a)-(b), (8)(b)): the oracle's `#fact`
    lines on tests/javascript/oracle/facts/, read against the committed surface"""

    def assertOk(self, p):
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])

    def test_JS_T90_a_receiver_fact_names_the_chain_and_its_owners_never_a_line(self):
        # a.ts lines 5-6: this.context.stderr.write(…) twice, Ctx from b.ts; line 9 the
        # chain's text as a string. mixed.ts: the same chain once on Ctx (line 4) and
        # once on a project type (line 8). more.ts: line 3 `__x.write`; line 5 `s?.write`
        # with s a Socket | null; line 7 w only an argument; line 8 `sock.write` on a
        # Socket parameter, and line 9 a destructured `sock` typed number; line 10 `this.write`
        # in a net.Socket subclass (a bare `this` is neither an identifier nor a chain)
        p = oracle(FIX / "facts", files=["src/a.ts", "src/b.ts", "src/mixed.ts", "src/more.ts"], surface=SURFACE)
        self.assertOk(p)
        f = facts(p.stdout)
        chain = f.get(("receiver", "src/a.ts", "this.context.stderr"))
        self.assertIsNotNone(chain, f)
        self.assertEqual(chain[:4], WRITESTREAM_CHAIN)
        self.assertIn("stream.Writable", chain)
        for r in rows(p.stdout):
            if r[0] == "#fact":
                self.assertEqual(len(r), 5, r)
                self.assertFalse(any(re.fullmatch(r"[0-9]+", x) for x in r[1:]), r)   # never a line
        self.assertNotIn(("receiver", "src/mixed.ts", "this.context.stderr"), f)    # one use is a project type
        self.assertEqual(f.get(("receiver", "src/more.ts", "__x"), [])[:4], WRITESTREAM_CHAIN)   # idText, TJS24
        self.assertEqual(f.get(("receiver", "src/more.ts", "s"), [])[:2], ["net.Socket", "stream.Duplex"])
        self.assertNotIn(("receiver", "src/more.ts", "w"), f)        # never a receiver
        self.assertNotIn(("receiver", "src/more.ts", "sock"), f)     # the destructured binding is a use
        self.assertNotIn("this", {k[2] for k in f})
        self.assertEqual(counts(p.stdout, "fact-name-skipped"), [])   # no name, so nothing to count
        self.assertEqual({k[1] for k in f}, {"src/a.ts", "src/more.ts"})

    def test_JS_T90d_a_union_gives_its_common_owners_and_a_subclass_its_node_chain(self):
        # union.ts: line 8 s.write(b), s a net.Socket | tls.TLSSocket; line 10 d.on('data', f),
        # d a stream.Readable | fs.ReadStream; line 13 m.write(b), m a `class MySock extends
        # net.Socket {}`. The chains, read by hand from the pinned typings: net.d.ts:92 Socket
        # extends stream.Duplex; tls.d.ts:211 TLSSocket extends net.Socket; fs.d.ts:396
        # ReadStream extends stream.Readable; stream.d.ts:1115 `class Duplex extends Stream`
        # with :1222 `interface Duplex extends Readable, Writable`; stream.d.ts:7 `class Stream
        # extends EventEmitter`, :80 Readable and :772 Writable extend Stream; events.d.ts:56
        # `interface EventEmitter … extends NodeJS.EventEmitter`
        emitter = ["events.EventEmitter", "globalThis.NodeJS.EventEmitter"]
        socket = ["net.Socket", "stream.Duplex", "stream.Stream", "stream.Readable", "stream.Writable"] + emitter
        p = oracle(FIX / "facts", files=["src/union.ts"], surface=SURFACE)
        self.assertOk(p)
        f = facts(p.stdout)
        self.assertEqual(f.get(("receiver", "src/union.ts", "s")), socket)
        self.assertEqual(f.get(("receiver", "src/union.ts", "d")), ["stream.Readable", "stream.Stream"] + emitter)
        self.assertEqual(f.get(("receiver", "src/union.ts", "m")), socket)     # no project class in it

    def test_JS_T90b_a_name_the_chain_predicate_refuses_is_counted_never_printed(self):
        # skip.ts line 1: `const café = process.stdout; café.write('x')` (not ASCII);
        # line 3: a.b.c.d.e.f.g.h.i.write('y'), a 9-segment receiver typed NodeJS.WriteStream;
        # line 5: b.c.d.e.f.g.h.i.write('z'), 8 segments, the most the predicate passes
        p = oracle(FIX / "facts", files=["src/skip.ts"], surface=SURFACE)
        self.assertOk(p)
        names = {k[2] for k in facts(p.stdout)}
        self.assertNotIn("café", names)
        self.assertEqual({n for n in names if n.startswith("a.")}, set())
        self.assertIn("b.c.d.e.f.g.h.i", names)
        self.assertEqual(counts(p.stdout, "fact-name-skipped"), [("src/skip.ts", "1"), ("src/skip.ts", "3")])

    @needs_yaml
    def test_JS_T90c_the_fact_predicate_is_javascript_pys_and_node_heads_get_none(self):
        # pred.ts lines 9-14: $a, _, a1, café, a.class and a 257-byte two-segment chain, each
        # a NodeJS.WriteStream receiver; line 15 process.stdout.write (a global head); line 16
        # fs.readFileSync of `import fs from 'node:fs'`; line 17 stdout.write of `import { stdout }
        # from 'node:process'`. pred.js: `const { stderr } = require('node:process')` and
        # stderr.write; line 4 `const run = cp.execFileSync` of line 3's require('node:child_process')
        # and line 5 run('ls'): the map's destr-ns alias form reaches these (javascript.py
        # `_destructured(…, alias=True)` under `_ns_guard`). pred.js lines 6-15 are bindings no
        # map form reaches, so each gets a fact: `p = path` (an alias of a require alias),
        # `rf = fs.promises.readFile` (two steps), `s = cp['spawn']` (element access) and
        # `cp2 = cp`. Of pred.ts's names only the first three pass; its globals and Node module
        # bindings are left to the map's own forms
        sys.path.insert(0, str(ROOT / "build"))
        from lang.javascript import IDENT, RESERVED
        long = "k" + "x" * 127 + "." + "y" * 128
        self.assertEqual(len(long.encode()), 257)
        edge = "j" + "x" * 126 + "." + "y" * 128          # pred.ts line 19: 256 bytes, the most that passes
        self.assertEqual(len(edge.encode()), 256)
        p = oracle(FIX / "facts", files=["src/pred.ts", "src/pred.js"], surface=SURFACE)
        self.assertOk(p)
        f = facts(p.stdout)
        printed = {k[2] for k in f if k[1] == "src/pred.ts"}
        self.assertEqual(printed, {"$a", "_", "a1", edge})
        self.assertEqual({(k[0], k[2]) for k in f if k[1] == "src/pred.js"},
                         {("receiver", "p"), ("call", "rf"), ("call", "s"), ("receiver", "cp2")})
        self.assertEqual(f[("call", "src/pred.js", "rf")], ["fs/promises.readFile"])
        self.assertEqual(f[("call", "src/pred.js", "s")], ["child_process.spawn"])
        self.assertEqual(f[("receiver", "src/pred.js", "p")][0], "path")
        self.assertEqual(f[("receiver", "src/pred.js", "cp2")][0], "child_process")
        self.assertEqual(counts(p.stdout, "fact-name-skipped"), [("src/pred.ts", str(n)) for n in (12, 13, 14)])
        for name in ("$a", "_", "a1", "café", "a.class", long, edge):
            with self.subTest(name=name):
                segs = name.split(".")
                py = (all(IDENT.match(s) and s not in RESERVED for s in segs)
                      and len(segs) <= 8 and len(name.encode()) <= 256)
                self.assertEqual(py, name in printed)

    def test_JS_T90c_a_path_holding_a_tab_is_refused_and_gets_no_fact(self):
        # TJS29 (5): corpus.py files refuses the name (`#count refused-path` in --refused),
        # so the oracle never lists it; given the oracle anyway, the name is fatal (T57)
        base = scratch()
        repo = base / "corpus" / "facts-tab"
        (repo / "src").mkdir(parents=True)
        text = "declare const w: NodeJS.WriteStream;\nw.write('x');\nexport {};\n"
        for name in ("a.ts", "t\tb.ts"):
            (repo / "src" / name).write_text(text)
        env = {"PATH": "/usr/bin:/bin", "HOME": str(base), "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1",
               "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
               "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"}
        for args in (["init", "--quiet"], ["add", "-A"], ["commit", "--quiet", "-m", "pin"]):
            subprocess.run(["git", "-C", str(repo), *args], env=env, check=True, capture_output=True)
        head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], env=env, check=True,
                              capture_output=True, text=True).stdout.strip()
        (base / "corpus.yaml").write_text(f'corpora:\n  - name: facts-tab\n    repo: https://example.invalid/facts-tab\n'
                                          f'    commit: "{head}"\n    langs: [javascript]\n    paths: [src/]\n')
        py = str(ROOT / ".venv/bin/python") if (ROOT / ".venv/bin/python").exists() else sys.executable
        c = subprocess.run([py, str(ROOT / "tools/corpus.py"), "--config", str(base / "corpus.yaml"),
                            "--corpus-dir", str(base / "corpus"), "files", "facts-tab", "--refused", str(base / "refused.tsv")],
                           env=env, cwd=ROOT, capture_output=True, text=True, timeout=120)
        self.assertEqual(c.returncode, 0, c.stderr)
        self.assertEqual(c.stdout, "src/a.ts\n")
        self.assertEqual((base / "refused.tsv").read_text(), "#count\trefused-path\t-\t1\n")
        p = oracle(repo, files=c.stdout.split(), surface=SURFACE)
        self.assertOk(p)
        self.assertEqual({k[1] for k in facts(p.stdout)}, {"src/a.ts"})
        self.assertNotIn("t\tb", p.stdout)
        p = oracle(repo, files=["src/t\tb.ts"], surface=SURFACE)
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertEqual(p.stdout, "")

    def test_JS_T90e_a_deps_interface_member_redeclaring_a_node_member_gets_the_node_site(self):
        # C117: redecl/a.ts with --deps facts/redecl-deps. expresslike's `interface Req extends
        # http.IncomingMessage` redeclares url and method (and the method setTimeout) as member
        # signatures: line 6 req.url, line 7 req.method, line 13 req.setTimeout(1), line 14
        # `const { url: x } = req` and line 15 req['method'] get the Node member's id with
        # `#framework`. No site: line 8 srvlike's `class Srv` listen() (a
        # class member with a body), line 9 `declare class Srv2` listen(), line 11 w.url (Twice
        # declares url twice, merged), line 12 m.url (`interface Mine` declared in the corpus).
        # Line 10 l.url (`type Lit = http.IncomingMessage & { url: string }`) already had a site
        # before C117: the intersection's property carries Node's own declaration, so C117
        # leaves it as it was (slice-11.md, deviation). Line 19 r2.url: `interface Req2 extends
        # Base, http.IncomingMessage {}` with `type Base = { url: string }`; the property resolves
        # to Base's type-literal member, one declaration with no pinned one, so it had no site
        # before C117 and C117 adds none (a type-literal member is excluded: jsmap.js `redeclared`)
        p = oracle(FIX / "facts", files=["src/redecl/a.ts"], surface=SURFACE, deps=FIX / "facts/redecl-deps")
        self.assertOk(p)
        f = "src/redecl/a.ts"
        site_rows = sorted((r[0], r[1], int(r[3])) for r in rows(p.stdout) if not r[0].startswith("#") and r[2] == f)
        self.assertEqual(site_rows, [("http.IncomingMessage.method", "read", 7), ("http.IncomingMessage.method", "read", 15),
                                     ("http.IncomingMessage.setTimeout", "call", 13),
                                     ("http.IncomingMessage.url", "read", 6), ("http.IncomingMessage.url", "read", 10),
                                     ("http.IncomingMessage.url", "read", 14),
                                     ("http.Server", "new", 8), ("http.Server", "new", 9)])
        fw = sorted((r[1], int(r[3])) for r in rows(p.stdout) if r[0] == "#framework" and r[2] == f)
        self.assertEqual(fw, [("http.IncomingMessage.method", 7), ("http.IncomingMessage.method", 15),
                              ("http.IncomingMessage.setTimeout", 13),
                              ("http.IncomingMessage.url", 6), ("http.IncomingMessage.url", 10), ("http.IncomingMessage.url", 14),
                              ("http.Server", 8), ("http.Server", 9)])

    def test_JS_T91_a_call_fact_names_a_binding_every_use_of_which_is_one_node_function(self):
        # call/b.ts re-exports node:fs/promises' unlink as unlinkPromise; a.ts line 2 awaits
        # unlinkPromise(p); c.ts line 3 does too, and line 4 assigns a project function to it
        p = oracle(FIX / "facts", files=["src/call/a.ts", "src/call/b.ts", "src/call/c.ts"], surface=SURFACE)
        self.assertOk(p)
        self.assertIn(["#fact", "call", "src/call/a.ts", "unlinkPromise", "fs/promises.unlink"], rows(p.stdout))
        self.assertEqual(facts(p.stdout), {("call", "src/call/a.ts", "unlinkPromise"): ["fs/promises.unlink"]})


def surface_ids(path):
    """the ids of a 5-column surface file"""
    return [l.split("\t")[0] for l in pathlib.Path(path).read_text().splitlines() if l and not l.startswith("#")]


_SURFACE = {}


def surface_run(node):
    """`jsmap.js surface --node N` -> CompletedProcess, run once per line"""
    if node not in _SURFACE:
        _SURFACE[node] = run_jsmap("surface", "--tool", str(TOOL), "--node", node)
    return _SURFACE[node]


def surface_rows(node):
    """{id: (kind, module, detail)} of a surface run; a duplicate id fails"""
    p = surface_run(node)
    if p.returncode != 0:
        raise AssertionError(f"surface --node {node} exited {p.returncode}: {p.stderr[-2000:]}")
    out = {}
    for line in p.stdout.splitlines():
        f = line.split("\t")
        if f[0].startswith("#"):
            continue
        if f[0] in out:
            raise AssertionError(f"surface --node {node}: {f[0]} twice")
        out[f[0]] = tuple(f[1:])
    return out


def parts(detail):
    return set(detail.split(";"))


@needs_js
class Surface(unittest.TestCase):
    """`surface --node N` (T1-T5, T69a, T70a). Expected rows are read from the typings
    text under tools/oracle/javascript/node_modules (26.6.4 for --node 26, 22.20.5 for
    --node 22), with the line numbers cited."""

    def test_JS_T1_surface_ids_kinds_and_exact_details(self):
        rows = surface_rows("26")
        expected = {
            # fs.d.ts:3263-3275: NonSharedBuffer (= Buffer<ArrayBuffer>, buffer.buffer.d.ts:459), string, BufferView<T>
            "fs.readFileSync": ("function", "fs", "returns=globalThis.Buffer"),
            # fs/promises.d.ts:1342-1353 Promise<NonSharedBuffer>; fs.d.ts:4799 `export * as promises`
            "fs/promises.readFile": ("function", "fs/promises", "returns=globalThis.Buffer;aliases=fs.promises.readFile"),
            # child_process.d.ts:885-907, every overload returns ChildProcess
            "child_process.exec": ("function", "child_process", "returns=child_process.ChildProcess"),
            # lib.es5.d.ts `declare function eval(x: string): any`
            "globalThis.eval": ("function", "globalThis", "-"),
            # lib.es5.d.ts `interface JSON { parse(…): any }` + `declare var JSON: JSON`
            "globalThis.JSON.parse": ("method", "globalThis", "-"),
            "globalThis.JSON": ("variable", "globalThis", "-"),
            # module.d.ts:711 `var require: NodeJS.Require`; Require has a call signature (:607)
            "globalThis.require": ("variable", "globalThis", "callable"),
            # lib.es5.d.ts FunctionConstructor: `new(…)` and `(…)`
            "globalThis.Function": ("variable", "globalThis", "callable;constructible"),
            # url.d.ts:489 `interface URL`, :504 `var URL: { new(…) … }`; web-globals/url.d.ts:7 the global var
            "url.URL": ("variable", "url", "constructible;global=URL"),
            # buffer.buffer.d.ts:62 BufferConstructor.from overloads return Buffer<…>
            "globalThis.Buffer.from": ("method", "globalThis", "returns=globalThis.Buffer"),
            # path.d.ts:64 namespace function; :163-170 `export { path as posix, path as win32 }`;
            # path/posix.d.ts and path/win32.d.ts `export = path.posix` / `path.win32`
            "path.join": ("function", "path", "aliases=path.posix.join,path.win32.join,path/posix.join,path/win32.join"),
            # events.d.ts:782 namespace EventEmitter function; stream.d.ts:7 `class Stream extends
            # EventEmitter` is stream's `export =` (:1801), so `require('stream').once` is it too
            "events.once": ("function", "events", "aliases=stream.once"),
            # stream.d.ts:80 `class Readable extends Stream implements NodeJS.ReadableStream`
            "stream.Readable": ("class", "stream", "bases=globalThis.NodeJS.ReadableStream,stream.Stream"),
            # http.d.ts:1221 `class IncomingMessage extends stream.Readable`
            "http.IncomingMessage": ("class", "http", "bases=stream.Readable"),
            # cluster.d.ts:4 `class Worker implements EventEmitter`, :208 `interface Worker extends
            # InternalEventEmitter<…>`, :209 `type _Worker = Worker`; the module object's `Worker:
            # typeof Worker` (:311) is constructible, which a class row does not write (C87 N2)
            "cluster.Worker": ("class", "cluster", "bases=events.EventEmitter,events.InternalEventEmitter"),
            # cluster.d.ts:320 `fork(env?: any): Worker` on interface Cluster, the type of :426
            # `var cluster`, the module's `export =` (:427): a module object, elided (C60)
            "cluster.fork": ("method", "cluster", "returns=cluster.Worker"),
        }
        self.assertEqual({k: rows.get(k) for k in expected}, expected)
        self.assertEqual([i for i in rows if i.startswith(("path.path.", "cluster.cluster."))], [])
        self.assertNotIn("cluster", rows)

    def test_JS_T1_a_module_object_gives_one_id_in_22_and_26(self):
        # types-node-22/cluster.d.ts:572-573 `const cluster: Cluster; export default cluster;`,
        # 26.6.4 cluster.d.ts:426-427 `var cluster: cluster.Cluster; export = cluster;`: both are the
        # module object (C60), so Cluster's `fork` is cluster.fork on both lines
        for node in ("22", "26"):
            with self.subTest(node=node):
                rows = surface_rows(node)
                self.assertEqual(rows["cluster.fork"][:2], ("method", "cluster"))
                self.assertEqual([i for i in rows if i.startswith("cluster.cluster")], [])
                # its events and its `on` are the module's too: 22 declares `on(event: "fork", …)` on
                # Cluster, 26 `interface Cluster extends InternalEventEmitter<ClusterEventMap>` (:304,
                # "fork" at :298), which the oracle names cluster.on and cluster.event:fork
                self.assertEqual(rows.get("cluster.event:fork"), ("event", "cluster", "-"))
                self.assertEqual(rows["cluster.on"][:2], ("method", "cluster"))
                self.assertNotIn("aliases=cluster.on", rows.get("events.InternalEventEmitter.on", ("", "", ""))[2])

    def test_JS_T2_events_from_event_maps_and_no_unescaped_dot_after_event(self):
        rows = surface_rows("26")
        # http.d.ts IncomingMessageEventMap extends stream.ReadableEventMap ("data")
        self.assertEqual(rows.get("http.IncomingMessage.event:data"), ("event", "http", "-"))
        self.assertEqual(rows.get("stream.Readable.event:data"), ("event", "stream", "-"))
        events = [i for i, r in rows.items() if r[0] == "event"]
        self.assertGreater(len(events), 100)
        for i in events:
            with self.subTest(i):
                key = i.split(".event:", 1)[1]
                self.assertRegex(key, r"\A(?:[A-Za-z0-9_$-]|%[0-9A-F]{2})+\Z")
        # every name after the module is percent-encoded outside [A-Za-z0-9_$-] (C40), string-literal
        # member names included (http2.d.ts `":authority"`, module.d.ts `".js"`, lib.es5 `"$&"`)
        segment = r"(?:[A-Za-z0-9_$-]|%[0-9A-F]{2})+"
        bad = [i for i in rows if not re.fullmatch(rf"[a-z0-9_/]+|globalThis", i.split(".", 1)[0])
               or not re.fullmatch(rf"(?:{segment}(?:\.{segment})*\.)?event:{segment}|{segment}(?:\.{segment})*",
                                   i.split(".", 1)[1])]   # a module object's event is <module>.event:<key>
        self.assertEqual(bad, [])

    def test_JS_T3_events_folded_from_22_literal_and_union_overloads(self):
        rows = surface_rows("22")
        self.assertEqual(rows.get("stream.Readable.event:data"), ("event", "stream", "-"))
        # types-node-22/process.d.ts:286-322 `type Signals`, :2018 `on(event: Signals, …)`
        signals = ("SIGABRT SIGALRM SIGBUS SIGCHLD SIGCONT SIGFPE SIGHUP SIGILL SIGINT SIGIO SIGIOT SIGKILL "
                   "SIGPIPE SIGPOLL SIGPROF SIGPWR SIGQUIT SIGSEGV SIGSTKFLT SIGSTOP SIGSYS SIGTERM SIGTRAP "
                   "SIGTSTP SIGTTIN SIGTTOU SIGUNUSED SIGURG SIGUSR1 SIGUSR2 SIGVTALRM SIGWINCH SIGXCPU "
                   "SIGXFSZ SIGBREAK SIGLOST SIGINFO").split()
        self.assertEqual(len(signals), 37)
        got = {i.rsplit(":", 1)[1] for i in rows if i.startswith("globalThis.NodeJS.Process.event:SIG")}
        self.assertEqual(got, set(signals))

    def test_JS_T4_inherited_subclass_rows(self):
        rows = surface_rows("26")
        # fs.d.ts:660 `class WriteStream extends stream.Writable`, http.d.ts:798 ServerResponse
        # extends OutgoingMessage extends stream.Writable; neither declares write
        for i in ("fs.WriteStream.write", "http.ServerResponse.write"):
            with self.subTest(i):
                self.assertEqual(rows[i][0], "method")
                self.assertIn("inherited", parts(rows[i][2]))
        self.assertNotIn("inherited", parts(rows["stream.Writable.write"][2]))

    def test_JS_T5_type_facts(self):
        rows = surface_rows("26")
        # child_process.d.ts:697-730: ChildProcessWithoutNullStreams, ChildProcessByStdio<…>, ChildProcess
        returns = next(p for p in parts(rows["child_process.spawn"][2]) if p.startswith("returns="))
        self.assertIn("child_process.ChildProcess", returns.removeprefix("returns=").split(","))
        # child_process.d.ts:477 `stdout: Readable | null`
        self.assertIn("type=stream.Readable", parts(rows["child_process.ChildProcess.stdout"][2]))

    def test_JS_T69a_static_and_instance_name_is_one_static_mixed_row(self):
        rows = surface_rows("26")
        # buffer.d.ts BufferConstructor.compare (static) and Buffer.compare (instance)
        self.assertEqual(rows["globalThis.Buffer.compare"][0], "method")
        self.assertIn("static-mixed", parts(rows["globalThis.Buffer.compare"][2]))

    def test_JS_T70a_global_and_alias_spellings(self):
        rows = surface_rows("26")
        self.assertIn("global=URL", parts(rows["url.URL"][2]))
        aliases = next(p for p in parts(rows["path.join"][2]) if p.startswith("aliases="))
        self.assertTrue({"path.posix.join", "path.win32.join"} <= set(aliases.removeprefix("aliases=").split(",")))


AFIX = ROOT / "tests/javascript/anchors"


def anchors(fixture, files=None, extra_env=None, tool=TOOL):
    """jsmap.js anchors over a fixture; `files` defaults to every file under
    <fixture>/src, relative to the fixture, sorted"""
    fixture = pathlib.Path(fixture)
    if files is None:
        files = sorted(str(p.relative_to(fixture)) for p in (fixture / "src").rglob("*")
                       if p.is_file() or p.is_symlink())
    listing = scratch() / "files"
    listing.write_text("".join(f + "\n" for f in files))
    return run_jsmap("anchors", "--tool", str(tool), "--root", str(fixture), "--files", str(listing),
                     extra_env=extra_env)


def spans(stdout):
    """[(file, start line, start col, end line, end col, kind, name)] of the span lines"""
    return [(r[0], int(r[1]), int(r[2]), int(r[3]), int(r[4]), r[5], r[6])
            for r in rows(stdout) if r[0] != "#count"]


@needs_js
class Anchors(unittest.TestCase):
    """jsmap.js anchors (slice 4): T11b, T15c, T16, T17, T18 (C17, C28, C29, C35, C47, C56)"""

    def assertOk(self, p):
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])

    def test_JS_T16_probe3_and_red_team_f5_shapes(self):
        # src/a.js is probe-3's a.js; src/b.js red-team-1 F5's shapes. Positions are
        # 1-based, the end one past the span's last character, as the engine reports
        # them (a.js:3 `named` and a.js:6 `m` are the engine's own spans)
        p = anchors(AFIX)
        self.assertOk(p)
        self.assertEqual(spans(p.stdout), [
            ("src/a.js", 3, 1, 3, 43, "function", "named"),
            ("src/a.js", 4, 15, 4, 46, "arrow", "arrow"),
            ("src/a.js", 5, 22, 5, 64, "arrow", "<anonymous>:5"),
            ("src/a.js", 6, 11, 6, 41, "method", "K.m"),
            ("src/a.js", 7, 18, 7, 54, "function-expression", "module.exports"),
            ("src/b.js", 2, 1, 4, 2, "function", "outer"),
            ("src/b.js", 3, 24, 3, 63, "arrow", "<anonymous>:3"),
            ("src/b.js", 5, 15, 5, 42, "arrow", "K.f"),
            ("src/b.js", 6, 16, 6, 47, "function-expression", "k"),
        ])
        # top-level code (a.js:2) lies in no span: feed anchors it to <module>
        self.assertFalse([s for s in spans(p.stdout) if s[0] == "src/a.js" and s[1] <= 2 <= s[3]])

    def test_JS_T16_positions_are_lf_lines_and_utf8_byte_columns(self):
        # slice-4.md deviation 3: lines end at LF only (not at U+2028, a lone CR or the
        # CR of a CRLF), columns are 1-based UTF-8 bytes; an astral character before
        # two functions on one line (the per-file byte-offset table, security review).
        # Expected values counted by hand: é is 2 bytes, 😀 and U+2028 are 4 and 3
        base = tree(scratch(), {"src/p.js": "var s = 'éé😀'; function f() {}\n"
                                            "// x var g = () => 1;\n"
                                            "var h = 1;\rvar k = () => 2;\n"
                                            "var m = () => 3;\r\n"
                                            "var p = '😀', q = () => 5, r = () => 6;\n"
                                            "function w() {\n  '😀'; }\n"})
        p = anchors(base)
        self.assertOk(p)
        self.assertEqual(spans(p.stdout), [
            ("src/p.js", 1, 21, 1, 36, "function", "f"),
            ("src/p.js", 2, 16, 2, 23, "arrow", "g"),
            ("src/p.js", 3, 20, 3, 27, "arrow", "k"),
            ("src/p.js", 4, 9, 4, 16, "arrow", "m"),
            ("src/p.js", 5, 21, 5, 28, "arrow", "q"),
            ("src/p.js", 5, 34, 5, 41, "arrow", "r"),
            ("src/p.js", 6, 1, 7, 12, "function", "w"),
        ])

    def test_JS_T17_reserved_and_unprintable_names_are_escaped(self):
        # reserved/src/r.js: string keys of module.exports (C28, C56)
        p = anchors(AFIX / "reserved")
        self.assertOk(p)
        self.assertEqual([s[6] for s in spans(p.stdout)], [
            "\\<module>", "a\\u202eb", "c\\u202ed", "\\<anonymous>:1", "tab\\u0009here\\u000aline",
            'back\\\\slash\\"q', "tag\\udb40\\udc01x", "ls\\u2028ps\\u2029", "x" * 200 + "\\u2026",
            # the cap counts printed units (an escape is one, as feed counts them) and
            # never splits an escaped surrogate pair: 199 + 2 units is cut to 199, and
            # 198 + 2 + 1 to 200 (code review and security review, slice 4)
            "y" * 199 + "\\u2026", "z" * 198 + "\\udb40\\udc01\\u2026",
        ])
        # property over every output line: seven fields, no raw control, format,
        # separator or surrogate character, LF the only line end
        self.assertTrue(p.stdout.endswith("\n"))
        for line in p.stdout.split("\n")[:-1]:
            with self.subTest(line=line[:40]):
                self.assertEqual(len(line.split("\t")), 7)
                self.assertFalse([c for c in line.replace("\t", "")
                                  if unicodedata.category(c) in ("Cc", "Cf", "Cs", "Zl", "Zp")])

    def test_JS_T18_a_file_too_deep_to_parse_is_counted_and_the_others_listed(self):
        # deep/src/deep.js: an array literal nested 10,000 deep (C29)
        p = anchors(AFIX / "deep")
        self.assertOk(p)
        self.assertEqual(p.stdout, "src/ok.js\t1\t1\t1\t28\tfunction\tok\n"
                                   "#count\tanchor-failure\tsrc/deep.js\t1\n")

    def test_JS_T11b_anchors_read_only_the_listed_files(self):
        # the jail shapes (C23): a reference, a require and a tsconfig include out of
        # the root, a package in a node_modules above it; none is followed or read
        base = tree(scratch(), {
            "outside/o.js": "function evil() {}\n",
            "node_modules/evilpkg/index.js": "function evilpkg() {}\n",
            "root/tsconfig.json": '{"include": ["../**"], "files": ["../outside/o.js"]}\n',
            "root/src/a.js": '/// <reference path="../../outside/o.js" />\n'
                             "require('../../outside/o');\nrequire('evilpkg');\nfunction inner() {}\n",
        })
        p = anchors(base / "root", files=["src/a.js"])
        self.assertOk(p)
        self.assertEqual(p.stdout, "src/a.js\t4\t1\t4\t20\tfunction\tinner\n")
        # a reference to /etc/hosts, refused-read and exit 1 under the oracle, is never opened
        p = anchors(FIX / "jail-read")
        self.assertOk(p)
        self.assertEqual(p.stdout, "")

    def test_JS_T11b_a_non_canonical_list_line_exits_1_in_both_modes(self):
        # feed looks a point's file up by its canonical root-relative path: a LIST line
        # spelled any other way would print a path feed never matches, so every point
        # of that file would fall to <module> with exit 0 (code review, slice 4)
        for mode, fixture, good in [("anchors", AFIX, "src/a.js"), ("oracle", FIX / "basic", "src/a.ts")]:
            for bad in ["./" + good, good.replace("/", "//"), "src/", "src/./" + good[4:],
                        "src/../" + good, str(fixture / good)]:
                with self.subTest(mode=mode, bad=bad):
                    p = (anchors if mode == "anchors" else oracle)(fixture, files=[bad])
                    self.assertEqual(p.returncode, 1, p.stderr)
                    self.assertEqual(p.stdout, "")
                    self.assertEqual(p.stderr, f"jsmap: listed path {json.dumps(bad)} is not canonical "
                                               f"(relative to --root, normalised): want {json.dumps(good if bad != 'src/' else 'src')}\n")

    def test_JS_T11b_a_listed_symlink_out_of_the_root_exits_1(self):
        p = anchors(FIX / "jail/root", files=["src/a.js", "src/link.js"])
        self.assertEqual(p.returncode, 1, p.stderr)
        self.assertEqual(p.stdout, "")
        self.assertRegex(p.stderr, r"^jsmap: .*src/link\.js.*outside --root")

    def test_JS_T15c_anchors_refuse_a_polluted_environment(self):
        for k, v in [("npm_config_registry", "x"), ("NODE_OPTIONS", "--no-warnings"), ("LC_ALL", "C")]:
            with self.subTest(k):
                p = anchors(AFIX, extra_env={k: v})
                self.assertEqual(p.returncode, 3, p.stderr)
                self.assertEqual(p.stdout, "")
                self.assertIn(k, p.stderr)

    def test_JS_T15c_test_helper_runs_anchors_without_the_parent_preload(self):
        marker = scratch() / "marker"
        canary = scratch() / "canary.js"
        canary.write_text(f"require('fs').writeFileSync({str(marker)!r}, 'ran');\n")
        old = os.environ.get("NODE_OPTIONS")
        os.environ["NODE_OPTIONS"] = f"--require={canary}"
        try:
            p = anchors(AFIX)
        finally:
            if old is None:
                del os.environ["NODE_OPTIONS"]
            else:
                os.environ["NODE_OPTIONS"] = old
        self.assertOk(p)
        self.assertFalse(marker.exists())


# C102: five globalThis ids. Array.push and Error.message are declared only in
# TypeScript's lib (lib.es5.d.ts); @types/node 26.6.4 declares ImportMeta.dirname
# (its `interface ImportMeta` augmentation), ErrorConstructor.captureStackTrace
# (its `interface ErrorConstructor` augmentation) and the whole of Buffer.
BUILTINS_SURFACE = "".join(f"{i}\t{k}\tnode22\t-\t-\n" for i, k in [
    ("globalThis.Array.push", "method"), ("globalThis.Error.message", "property"),
    ("globalThis.ImportMeta.dirname", "property"), ("globalThis.ErrorConstructor.captureStackTrace", "method"),
    ("globalThis.Buffer.from", "method")])


def builtins(surface_text, extra_env=None):
    surface = scratch() / "surface.txt"
    surface.write_text(surface_text)
    return run_jsmap("builtins", "--tool", str(TOOL), "--surface", str(surface), extra_env=extra_env)


@needs_js
class Builtins(unittest.TestCase):

    def test_JS_T88_builtins_lists_the_ids_whose_declarations_all_lie_in_the_lib(self):
        p = builtins(BUILTINS_SURFACE)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(p.stdout, "globalThis.Array.push\nglobalThis.Error.message\n")

    def test_JS_T15f_builtins_refuses_a_polluted_environment(self):
        for k, v in [("npm_config_registry", "x"), ("NODE_OPTIONS", "--no-warnings")]:
            with self.subTest(k):
                p = builtins(BUILTINS_SURFACE, extra_env={k: v})
                self.assertEqual(p.returncode, 3, p.stderr)
                self.assertEqual(p.stdout, "")
                self.assertIn(k, p.stderr)


@needs_js
class Literal(unittest.TestCase):
    """C121, C128 (2): `#literal\\t<id>\\t<file>\\t<line>\\t<i>[,<i>…]` beside a call or
    `new` site whose argument i is a string literal or a template with no
    substitution, the arguments C94's `"..."` matches"""

    def test_JS_T98_the_oracle_marks_literal_arguments(self):
        p = oracle(FIX / "literal", surface=ROOT / "coverage/javascript-api-surface.txt")
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        lit = [r for r in rows(p.stdout) if r[0] == "#literal"]
        self.assertEqual(lit, [["#literal", "globalThis.require", "src/a.js", "2", "0"],
                               ["#literal", "globalThis.require", "src/a.js", "3", "0"],
                               ["#literal", "url.URL", "src/a.js", "6", "0"]])
        # the sites themselves are unchanged: every call stays a site, literal or not
        self.assertEqual({s for s in sites(p.stdout) if s[0] in ("globalThis.require", "url.URL")},
                         {("globalThis.require", "call", "src/a.js", str(n)) for n in (2, 3, 4, 5)}
                         | {("url.URL", "new", "src/a.js", "6")})

    def test_JS_T98_a_literal_mark_needs_every_call_of_its_line_literal(self):
        # sites are per (id, form, file, line): a line holding a literal and a
        # computed require is one site that a point on the computed call covers,
        # so it gets no mark; positions are those literal in every call of the line
        src = scratch() / "lit2"
        (src / "src").mkdir(parents=True)
        (src / "src/a.js").write_text("function f(n, m) {\n"
                                      "  require('a'); require(n);\n"
                                      "  new URL('x', 'y'); new URL('z', m);\n"
                                      "}\n")
        p = oracle(src, surface=ROOT / "coverage/javascript-api-surface.txt")
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        self.assertEqual([r for r in rows(p.stdout) if r[0] == "#literal"],
                         [["#literal", "url.URL", "src/a.js", "3", "0"]])



# ── express-map slice 1: the Express-pinned typings (C14-C16, C24, C34, C39, C40, C55,
# C61 (a), C63). The fixture surface stands in for the Express surface until slice 2
# (C78 (1)); every run passes the Node surface first, as the Makefile does.
EXF = FIX / "express"
NODE_SURFACE = ROOT / "coverage/javascript-api-surface.txt"


def express_oracle(major, surfaces=(NODE_SURFACE, EXF / "surface.txt"), **kw):
    """the oracle on the Express fixture with `--express major` (None: no flag)"""
    args = oracle_args(EXF, surface=surfaces[0], **kw)
    for extra in surfaces[1:]:
        args += ["--surface", str(extra)]
    if major is not None:
        args += ["--express", str(major)]
    return run_jsmap(*args)


@needs_js
class ExpressOracle(unittest.TestCase):

    def assertOk(self, p):
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])

    def test_EX_E1_both_majors_resolve_each_from_its_own_pinned_copies(self):
        digests = {}
        for major in (4, 5):
            with self.subTest(major=major):
                p = express_oracle(major)
                self.assertOk(p)
                typings = [l for l in p.stdout.splitlines() if l.startswith("#typings\texpress")]
                self.assertEqual(len(typings), 1, typings)
                self.assertRegex(typings[0], rf"^#typings\texpress{major} [0-9a-f]{{64}}\t-\t0$")
                digests[major] = typings[0].split("\t")[1].split()[1]
                # every Express declaration path printed lies under this major's pinned copies
                shown = {r[2] for r in rows(p.stdout) if len(r) > 2 and r[2].startswith("<express")}
                self.assertIn(f"<express{major}>/@types/express-serve-static-core/index.d.ts", shown)
                self.assertEqual({x for x in shown if not x.startswith(f"<express{major}>/@types/")}, set())
                self.assertNotIn("<deps>/node_modules/@types/", p.stdout)
                # the 4.x-only `req.param` type-checks in 4.x alone: each major reads its own core
                legacy = ("src/legacy.ts", "4")
                (self.assertNotIn if major == 4 else self.assertIn)(legacy, counts(p.stdout, "semantic-file"))
        self.assertNotEqual(digests[4], digests[5])

    def test_EX_E2_a_second_copy_of_a_closure_package_refuses_the_run(self):
        # deps-two holds its own @types/express-serve-static-core, reached by a reference path
        for major in (4, 5):
            with self.subTest(major=major):
                p = express_oracle(major, files=["two/a.ts"], deps=EXF / "deps-two")
                self.assertEqual((p.returncode, p.stdout), (4, ""), p.stderr[-2000:])
                self.assertIn("@types/express-serve-static-core", p.stderr)
        # the same copy with no --express is refused too: the closure is the pinned one only
        p = express_oracle(None, surfaces=(NODE_SURFACE,), files=["two/a.ts"], deps=EXF / "deps-two")
        self.assertEqual((p.returncode, p.stdout), (4, ""), p.stderr[-2000:])

    def test_EX_E3_node_ids_and_framework_kept_for_inherited_and_redeclared_members(self):
        # handler.ts: (req: Request, res: Response) => { req.url; req.headers; res.end(); req.on('data', f) }
        want = [("http.IncomingMessage.url", "read", "5"), ("http.IncomingMessage.headers", "read", "6"),
                ("http.ServerResponse.end", "call", "7"), ("http.IncomingMessage.event:data", "event", "8")]
        for major in (4, 5):
            with self.subTest(major=major):
                p = express_oracle(major)
                self.assertOk(p)
                s, fw = sites(p.stdout), set(map(tuple, tagged(p.stdout, "#framework")))
                for api, form, line in want:
                    self.assertIn((api, form, "src/handler.ts", line), s)
                    self.assertIn((api, "src/handler.ts", line), fw)
                # no Express id on those lines: core's `url` redeclares Node's (C24)
                self.assertEqual({x for x in s if x[2] == "src/handler.ts" and x[3] in ("5", "6", "7", "8")
                                  and x[0].startswith("express.")}, set())

    def test_EX_E4_express_ids_for_members_express_declares(self):
        # handler.ts: req.body; res.json(x); app.get('/', h) with app = express()
        want = {("express.Request.body", "read", "src/handler.ts", "9"),
                ("express.Response.json", "call", "src/handler.ts", "10"),
                ("express.Application.get", "call", "src/handler.ts", "12")}
        for major in (4, 5):
            with self.subTest(major=major):
                p = express_oracle(major)
                self.assertOk(p)
                self.assertLessEqual(want, sites(p.stdout))
        # with the Node surface only (the regress until slice 4, C78 (1)) no Express id is a site
        p = express_oracle(5, surfaces=(NODE_SURFACE,))
        self.assertOk(p)
        self.assertEqual({x for x in sites(p.stdout) if x[0].startswith("express")}, set())
        self.assertGreaterEqual(len(counts(p.stdout, "express-not-in-surface")), 3)

    def test_EX_E5b_express_counts_kept_off_the_node_categories(self):
        # counts.ts: req.params.id (core's index signature), app.on(x, f) (core's `on`), and
        # holder.default.body (a refused fact name on an Express site)
        for major in (4, 5):
            with self.subTest(major=major):
                p = express_oracle(major)
                self.assertOk(p)
                for cat in ("not-in-surface", "event-generic", "fact-name-skipped"):
                    self.assertEqual([c for c in counts(p.stdout, cat) if c[0] == "src/counts.ts"], [], cat)
                    self.assertGreaterEqual(len([c for c in counts(p.stdout, f"express-{cat}")
                                                 if c[0] == "src/counts.ts"]), 1, cat)
                self.assertNotIn(":mount", p.stdout)

    def test_EX_E6_augmentation_counted_by_origin_never_a_site(self):
        # augment/a.ts augments core's Request (evil, body) and the global Express.Request
        # (user); the deps canary package, which it imports, augments core the same way;
        # augment/script.d.ts (referenced by a.ts) and canary/global.d.ts are script files declaring a
        # top-level `namespace Express` (user2): global augmentations too
        for major in (4, 5):
            with self.subTest(major=major):
                p = express_oracle(major, files=["augment/a.ts"])
                self.assertOk(p)
                ids = {x[0] for x in sites(p.stdout)}
                for member in ("evil", "body", "user", "user2"):
                    self.assertNotIn(f"express.Request.{member}", ids)
                aug = [r for r in rows(p.stdout) if r[:2] == ["#count", "express-augment"]]
                self.assertGreaterEqual(len([r for r in aug if r[2] == "root"]), 1, aug)
                self.assertGreaterEqual(len([r for r in aug if r[2] == "deps"]), 1, aug)
                self.assertEqual({r[2] for r in aug}, {"root", "deps"})
                # a script file's top-level `declare namespace Express` is a global augmentation
                # too: augment/script.d.ts:2 (root) and canary/global.d.ts:2 (deps)
                self.assertIn(["#count", "express-augment", "root", "2"], aug)
                self.assertIn(["#count", "express-augment", "deps", "2"], aug)

    def test_EX_E8_express_owners_listed_nearest_first_in_facts(self):
        # alias.ts: `req: MyRequest`, a project interface extending Express's Request
        for major in (4, 5):
            with self.subTest(major=major):
                p = express_oracle(major)
                self.assertOk(p)
                fx = {(r[2], r[3]): r[4].split(",") for r in rows(p.stdout) if r[:2] == ["#fact", "receiver"]}
                req, res = fx[("src/alias.ts", "req")], fx[("src/alias.ts", "res")]
                self.assertLess(req.index("express.Request"), req.index("http.IncomingMessage"), req)
                self.assertLess(res.index("express.Response"), res.index("http.ServerResponse"), res)
        # with no Express surface the owners are the Node ones, as before (the Node overlay unchanged)
        p = express_oracle(5, surfaces=(NODE_SURFACE,))
        self.assertOk(p)
        self.assertNotIn("express.", "".join(l for l in p.stdout.splitlines(True) if l.startswith("#fact")))

    def test_EX_E9c_a_paths_file_naming_a_closure_module_types_or_star_exits_2(self):
        for name in ("express.json", "types.json", "star.json"):
            for major in (5, None):
                with self.subTest(paths=name, major=major):
                    p = express_oracle(major, surfaces=(NODE_SURFACE,), paths=EXF / "paths" / name)
                    self.assertEqual((p.returncode, p.stdout), (2, ""), p.stderr[-2000:])
                    self.assertIn("--paths", p.stderr)


NODE_SURFACE = ROOT / "coverage/javascript-api-surface.txt"
_EX_SURFACE = {}


def express_surface(major="5", base=NODE_SURFACE, tool=TOOL):
    """`jsmap.js surface --express <major> --base <base>` -> CompletedProcess, cached for the defaults"""
    key = (major, str(base), str(tool))
    if key not in _EX_SURFACE:
        _EX_SURFACE[key] = run_jsmap("surface", "--tool", str(tool), "--express", major, "--base", str(base))
    return _EX_SURFACE[key]


def express_rows(stdout):
    """{id: (kind, module, detail)} of a surface run, and the list of ids in order"""
    ids = [r[0] for r in rows(stdout) if not r[0].startswith("#")]
    return {r[0]: tuple(r[1:]) for r in rows(stdout) if not r[0].startswith("#")}, ids


@needs_js
class ExpressSurface(unittest.TestCase):
    """`jsmap.js surface --express {4|5}` (express-map 03 "surface --express", E10-E13)"""

    def run5(self):
        p = express_surface()
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        return express_rows(p.stdout)

    def test_EX_E10_ids_one_row_per_name_folded_and_no_self_base(self):
        rows_, ids = self.run5()
        self.assertEqual(len(ids), len(set(ids)), "an id listed twice")
        self.assertEqual(rows_["express.Router"][0], "function")          # e.Router function + interfaces: one row
        for i in ("express.Request.body", "express.Application.get"):
            self.assertIn(i, rows_)
        for i in ("express.Request", "express.Application", "express.Express", "express.RequestHandler"):
            self.assertEqual(ids.count(i), 1, i)
            bases = [v for f in rows_[i][2].split(";") if f.startswith("bases=") for v in f[6:].split(",")]
            self.assertNotIn(i, bases, rows_[i])
        self.assertTrue(all(i.startswith("express.") and rows_[i][1] == "express" for i in ids))
        self.assertEqual(p_head(express_surface().stdout)[:2], ["#typings", "#package\texpress"])

    def test_EX_E10_a_member_of_the_global_express_request_is_a_member_of_express_request(self):
        # a copy of the tool package whose express5 core declares one member in its global
        # `namespace Express { interface Request }` only (C64)
        tool = scratch() / "tool"
        shutil.copytree(TOOL, tool, ignore=shutil.ignore_patterns("deps", "paths"))
        core = tool / "node_modules/types-express5-express-serve-static-core/index.d.ts"
        text = core.read_text()
        self.assertIn("        interface Request {}\n", text)
        core.write_text(text.replace("        interface Request {}\n", "        interface Request { fromGlobal: string }\n", 1))
        p = express_surface(tool=tool)
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        rows_, ids = express_rows(p.stdout)
        self.assertEqual(rows_["express.Request.fromGlobal"][:2], ("property", "express"))
        self.assertNotIn("Express.Request", " ".join(ids))
        self.assertEqual(ids.count("express.Request"), 1)

    def test_EX_E11_inherited_node_members_and_events_with_bases_into_the_node_surface(self):
        rows_, ids = self.run5()
        self.assertEqual(rows_["express.Request"], ("interface", "express", "bases=http.IncomingMessage"))
        self.assertEqual(rows_["express.Request.url"], ("property", "express", "inherited"))      # core redeclares it (C24)
        self.assertEqual(rows_["express.Request.event:data"], ("event", "express", "inherited"))
        self.assertEqual(rows_["express.Request.headers"], ("property", "express", "type=http.IncomingHttpHeaders;inherited"))
        self.assertEqual(rows_["express.Response.end"][2].split(";")[-1], "inherited")
        self.assertIn("express.Application.on", rows_)                                          # EventEmitter's, redeclared
        self.assertEqual(rows_["express.Application.event:mount"], ("event", "express", "-"))   # Express's own key
        self.assertNotIn("inherited", rows_["express.Request.body"][2])
        self.assertNotIn("express.Express.on", rows_)       # no direct Node base: the Express chain reaches Application's

    @needs_yaml
    def test_EX_E12_callback_rows_in_the_c62_grammar(self):
        sys.path.insert(0, str(ROOT / "build"))
        from lang.javascript import parse_detail
        rows_, ids = self.run5()

        def callback(i):
            return [f[len("callback="):] for f in rows_[i][2].split(";") if f.startswith("callback=")]
        arities = ("2=express.Request,express.Response/3=express.Request,express.Response,express.NextFunction"
                   "/4=-,express.Request,express.Response,express.NextFunction")
        self.assertEqual(callback("express.Application.get"), ["1+:" + arities])
        self.assertEqual(callback("express.Application.use"), ["0+:" + arities + "|1+:" + arities])
        self.assertEqual(callback("express.Application.param"), ["1:5=express.Request,express.Response,express.NextFunction,-,-"])
        self.assertEqual(callback("express.IRouter.use"), ["0+:" + arities + "|1+:" + arities])
        self.assertEqual(callback("express.IRoute.get"), ["0+:" + arities])
        for i in ("express.Application.listen", "express.Response.render", "express.Request.body"):
            self.assertEqual(callback(i), [], i)                  # no Express handler parameter
        for i in ids:
            parse_detail(rows_[i][2])                             # every row parses

    def test_EX_E13_a_base_without_http_incomingmessage_exits_3_with_nothing_written(self):
        base = scratch() / "base.txt"
        base.write_text("".join(line for line in NODE_SURFACE.read_text().splitlines(True)
                                if not line.startswith("http.IncomingMessage\t")))
        p = express_surface(base=base)
        self.assertEqual((p.returncode, p.stdout), (3, ""), p.stderr[-2000:])
        self.assertIn("http.IncomingMessage", p.stderr)


EX_SURFACE = ROOT / "coverage/javascript-ext-express-api-surface.txt"


@needs_js
class ExpressShapes(unittest.TestCase):
    """the oracle's `shape=` column on the shape fixture (express-map C30, C33, C35, C37, C56; E7)"""

    def test_EX_E7_every_express_site_carries_its_shape_and_claimed_ranks_first(self):
        fix = FIX / "express/shapes"
        args = oracle_args(fix, surface=NODE_SURFACE) + ["--surface", str(EX_SURFACE), "--express", "5"]
        p = run_jsmap(*args)
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        tags = {}
        for r in rows(p.stdout):
            if r[0].startswith("#"):
                continue
            self.assertIn(len(r), (4, 5), r)
            if r[0].startswith("express."):
                self.assertEqual(len(r), 5, r)                   # C56: every Express site has exactly one tag
            if len(r) == 5:
                self.assertRegex(r[4], r"^shape=(inline-route|typed|chain|module|maker|alias|wrapper|destructured"
                                       r"|untyped-receiver|other)$")
                tags[(r[0], r[2], r[3])] = r[4][len("shape="):]
        want = {
            ("express.Request.body", "src/inline.ts", "3"): "inline-route",     # inline on express.Router()
            ("express.IRouter.get", "src/inline.ts", "3"): "maker",
            ("express.Router", "src/inline.ts", "3"): "module",
            ("express.Request.body", "src/inline.ts", "5"): "inline-route",     # typed and inline: claimed, inline first
            ("express.Application.get", "src/inline.ts", "5"): "maker",
            ("express.Request.body", "src/untyped.ts", "4"): "untyped-receiver",
            ("express.IRouter.post", "src/untyped.ts", "4"): "other",           # an unannotated parameter
            ("express.Request.body", "src/typed.ts", "4"): "typed",
            ("express.Response.json", "src/typed.ts", "4"): "typed",
            ("express.Request.body", "src/typed.ts", "5"): "typed",             # Req & {u}
            ("express.Response.status", "src/typed.ts", "6"): "typed",
            ("express.Response.json", "src/typed.ts", "6"): "chain",
            ("http.IncomingMessage.url", "src/typed.ts", "7"): "typed",         # a Node member, tagged
            ("express.Request.body", "src/alias.ts", "4"): "alias",
            ("express.Request.body", "src/wrapper.ts", "4"): "wrapper",
            ("express.Request.body", "src/wrapper.ts", "5"): "destructured",
            ("express.json", "src/module.ts", "3"): "module",
            ("express.static", "src/module.ts", "4"): "module",
            ("express.Application.listen", "src/module.ts", "6"): "maker",
        }
        self.assertEqual({k: tags.get(k) for k in want}, want)
        self.assertEqual(p.stdout, (fix / "expected.tsv").read_text())


GROWTHBOOK = ROOT / "corpus/growthbook"
GROWTHBOOK_TSV = ROOT / "scan-results/js-map/regress/growthbook/oracle.tsv"   # make regress-javascript's
ENTERPRISE = "packages/back-end/src/enterprise/"


@needs_js
class ExpressRootSites(unittest.TestCase):
    """sites only for root files (express-map C21, threat-model-1 TEX8): an imported file that is
    not in the list gives no site, and growthbook's scope leaves `src/enterprise` out"""

    def test_EX_E9b_no_site_from_a_file_outside_the_list_and_none_under_growthbook_enterprise(self):
        base = scratch()
        (base / "in").mkdir()
        (base / "out").mkdir()
        (base / "in/root.ts").write_text("import { app, handler } from '../out/uses';\n\napp.get('/', handler);\n")
        (base / "out/uses.ts").write_text(
            "import express, { Request, Response } from 'express';\n\nexport const app = express();\n"
            "export function handler(req: Request, res: Response) {\n  res.json(req.body);\n}\n"
            "app.post('/x', handler);\n")

        def run(files):
            p = run_jsmap(*oracle_args(base, files=files, deps=scratch(), surface=NODE_SURFACE),
                          "--surface", str(EX_SURFACE), "--express", "4")
            self.assertEqual(p.returncode, 0, p.stderr[-2000:])
            return sites(p.stdout)

        # the control: listed, the imported file's Express calls are sites
        both = run(["in/root.ts", "out/uses.ts"])
        self.assertTrue({s for s in both if s[2] == "out/uses.ts" and s[0].startswith("express.")}, both)
        # not listed: the root's own call is still a site, the imported file gives none
        root = run(["in/root.ts"])
        self.assertTrue({s for s in root if s[2] == "in/root.ts" and s[0].startswith("express.")}, root)
        self.assertEqual({s for s in root if s[2] != "in/root.ts"}, set())
        # growthbook: its listed files hold none of the src/enterprise sources the tree has
        if not GROWTHBOOK.is_dir():
            if os.environ.get("JS_REQUIRED"):
                self.fail("corpus/growthbook missing (tools/fetch-corpus.sh growthbook)")
            self.skipTest("corpus/growthbook not fetched")
        listed = subprocess.run([str(ROOT / ".venv/bin/python"), str(ROOT / "tools/corpus.py"), "files", "growthbook",
                                 "--refused", str(scratch() / "refused.tsv")], capture_output=True, text=True)
        self.assertEqual(listed.returncode, 0, listed.stderr)
        listed = listed.stdout.splitlines()
        tree = subprocess.run(["git", "-C", str(GROWTHBOOK), "ls-files", "--", ENTERPRISE],
                              capture_output=True, text=True, check=True).stdout.splitlines()
        self.assertGreater(len([f for f in tree if f.endswith(".ts") and not f.endswith(".d.ts")]), 0)
        self.assertGreater(len(listed), 0)
        self.assertEqual([f for f in listed if f.startswith(ENTERPRISE)], [])
        # and the regress's oracle TSV, once there is one, has no site under it
        if GROWTHBOOK_TSV.is_file():
            tsv = GROWTHBOOK_TSV.read_text()
            self.assertGreater(len(sites(tsv)), 0)
            self.assertEqual({s for s in sites(tsv) if s[2].startswith(ENTERPRISE)}, set())

    def test_EX_E9d_a_prefix_key_resolves_a_subpath_to_its_source_file_and_bad_prefixes_are_refused(self):
        fix = EXF / "prefix"

        def run(paths, files=("src/root.ts",)):
            return run_jsmap(*oracle_args(fix, files=list(files), deps=scratch(), surface=NODE_SURFACE, paths=paths),
                             "--surface", str(EX_SURFACE), "--express", "4")

        # root.ts: `pkg/lib/util` (a file), `pkg/lib` (its index), `pkg/decl` (only decl.d.ts) and
        # `pkg/both` (both.d.ts and both.js: TypeScript's order takes the .d.ts, express-map C90)
        p = run(fix / "paths/ok.json")
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        s = sites(p.stdout)
        self.assertIn(("express.Request.body", "read", "src/root.ts", "6"), s)     # req: Req, from pkg/lib/util
        self.assertIn(("express.Request.query", "read", "src/root.ts", "9"), s)    # r: D, from decl.d.ts
        self.assertIn(("express.Request.params", "read", "src/root.ts", "14"), s)  # b: B, from both.d.ts, not both.js
        self.assertEqual([r[1] for r in rows(p.stdout) if r[0] == "#unresolved"], [])
        self.assertEqual({x for x in s if x[2] != "src/root.ts"}, set())           # the resolved files give no site
        # without the key, all four are unresolved and none of those reads is a site
        p = run(None)
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        self.assertEqual(sorted(r[1] for r in rows(p.stdout) if r[0] == "#unresolved"),
                         ["pkg/both", "pkg/decl", "pkg/lib", "pkg/lib/util"])
        self.assertEqual({x for x in sites(p.stdout) if x[0].startswith("express.Request.")}, set())
        # refusals: a directory outside --root exits 1; express/* and @types/* exit 2 (C61 (a)), as does
        # every other Express closure module's prefix
        for name, code, says in (("outside.json", 1, "not a directory under --root"), ("express.json", 2, "Express closure"),
                                  ("types.json", 2, "Express closure")):
            with self.subTest(paths=name):
                p = run(fix / "paths" / name)
                self.assertEqual((p.returncode, p.stdout), (code, ""), p.stderr[-2000:])
                self.assertIn(says, p.stderr)
        for module in ("express-serve-static-core", "qs", "body-parser", "http-errors"):
            with self.subTest(module=module):
                f = scratch() / "paths.json"
                f.write_text(json.dumps({f"{module}/*": "pkgdir/*"}))
                p = run(f)
                self.assertEqual((p.returncode, p.stdout), (2, ""), p.stderr[-2000:])


def p_head(stdout):
    """the first two lines of a surface run: `#typings` (its tag) and the first `#package`"""
    lines = stdout.splitlines()
    return [lines[0].split("\t")[0], lines[1]]



# One file with one call to a project function, and one Node call so the TSV has a site;
# UTF-8 before the call, so a span counted in UTF-16 units would land wrong.
BINDINGS_TS = ("import { execSync } from 'child_process';\n\n"
               "// héllo: UTF-8 before the call\n"
               "function greet(name: string): string { return 'héllo ' + name; }\n\n"
               "execSync(greet('wörld'));\n")


@needs_js
class Bindings(unittest.TestCase):
    """BIND-3 (release C38): standard output is byte-identical with and without
    --bindings, the sidecar passes C38, and a run creates the sidecar and nothing else"""

    def test_BIND_3_stdout_unchanged_and_the_sidecar_binds_the_project_call(self):
        fixture, out = scratch() / "fixture", scratch()
        (fixture / "src").mkdir(parents=True)
        (fixture / "src/a.ts").write_bytes(BINDINGS_TS.encode("utf-8"))
        args = oracle_args(fixture)
        before = (listing(fixture), listing(out))
        plain = run_jsmap(*args, raw=True)
        self.assertEqual(plain.returncode, 0, plain.stderr[-2000:])
        self.assertIn(b"#file\t-\tsrc/a.ts\t1\n", plain.stdout)
        self.assertIn(b"child_process.execSync\tcall\tsrc/a.ts\t6\n", plain.stdout)
        self.assertEqual((listing(fixture), listing(out)), before)
        sidecar = out / "bindings.json"
        with_flag = run_jsmap(*args, "--bindings", str(sidecar), raw=True)
        self.assertEqual(with_flag.returncode, 0, with_flag.stderr[-2000:])
        self.assertEqual(with_flag.stdout, plain.stdout)                # bytes: no newline folding
        self.assertEqual((listing(fixture), listing(out)), (before[0], ["bindings.json"]))
        self.assertEqual(sidecar_problems(sidecar, "javascript", fixture), [])
        doc = json.loads(sidecar.read_text(encoding="utf-8"))
        text = BINDINGS_TS.encode("utf-8")

        def source(span):
            self.assertEqual(span["file"], "src/a.ts")
            return text[span["start"]:span["end"]].decode("utf-8")

        bound = [f for f in doc["frames"] if f["dispatch"] == "static-declaration"]
        self.assertEqual(len(bound), 1, doc["frames"])
        self.assertEqual(bound[0]["target"]["name"], "greet")
        self.assertEqual(source(bound[0]["call"]), "greet('wörld')")
        self.assertEqual(source(bound[0]["arguments"][0]["source"]), "'wörld'")
        self.assertEqual(source(bound[0]["target"]["parameters"][0]["source"]), "name: string")

if __name__ == "__main__":
    unittest.main()
