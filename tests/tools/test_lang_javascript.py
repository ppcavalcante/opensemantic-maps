"""
build/lang/javascript.py, the JS/TS side of the generator (js-map 03 Test plan
T23, T24, T67, T69b, T70b).

Each test writes a scratch map over the committed surface, generates it into a
scratch tree, and runs the pinned engine on it: its rule-test harness over the
generated fixtures (as tools/test-rules.sh does), or a scan over a hand-written
fixture whose expected points are written out here. The engine tests skip when
the engine is absent; JS_REQUIRED=1 (make js-test) makes its absence an error.
"""
import importlib.util, json, os, pathlib, re, subprocess, sys, tempfile, types, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
try:
    import yaml  # noqa: F401
except ImportError:
    raise unittest.SkipTest("needs PyYAML: runs under make unit (.venv)")
sys.path.insert(0, str(ROOT / "build"))
import generate  # noqa: E402

SURFACE = "coverage/javascript-api-surface.txt"
SCRATCH = ROOT / "scan-results" / "test-lang-javascript"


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


def tmpdir():
    SCRATCH.mkdir(parents=True, exist_ok=True)
    return tempfile.TemporaryDirectory(dir=SCRATCH)


def scratch_map(d, name, rows):
    """a JS map under d: one entry per (api, role, facet[, extra yaml])"""
    m = pathlib.Path(d) / f"{name}.yaml"
    lines = []
    for row in rows:
        api, role, facet, extra = (tuple(row) + ("",))[:4]
        lines.append(f"  - {{api: '{api}', role: {role}, facet: {facet}{extra}}}\n")
    m.write_text(f"lang: javascript\nsurface: {SURFACE}\nentries:\n" + "".join(lines))
    return m


def rule_tests(map_path, out):
    """generate `map_path` into `out`, then run the engine's test harness on every
    (rule file, fixture file) pair, as tools/test-rules.sh does ->
    (passed fixture files, [failure text], rule ids with no `ruleid:` line)"""
    stem = generate.build(map_path, out)
    passed, failed, ids, positives = 0, [], set(), set()
    for rule in sorted((out / "rules" / stem).glob("*.yaml")):
        ids |= set(re.findall(r"^- id: (\S+)", rule.read_text(), re.M))
        for fx in sorted((out / "tests" / stem / "generated" / rule.stem).iterdir()):
            for m in re.finditer(r"ruleid: (.*)", fx.read_text()):
                positives |= {x.strip() for x in m.group(1).split(",")}
            p = subprocess.run([ENGINE, "scan", "--test", "--timeout", "0", "--config", str(rule), str(fx)],
                               capture_output=True, text=True)
            if "All tests passed" in p.stdout + p.stderr:
                passed += 1
            else:
                failed.append(f"{fx.name}: {p.stdout[-3000:]}{p.stderr[-800:]}")
    return passed, failed, sorted(ids - positives)


def scan(rules_dir, files):
    """the pinned engine with tools/scan.sh's flags over `files` -> [(file name,
    line, api, enclosing function name or None)], sorted"""
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        out = f.name
    try:
        subprocess.run([ENGINE, "scan", "--config", str(rules_dir), "--taint-interfile",
                        "--taint-interfile-depth=-1", "--dataflow-traces", "--output-enclosing-context",
                        "--timeout", "0", "--json", "--quiet", "--output", out, *map(str, files)],
                       check=True, capture_output=True, timeout=600)
        res = json.loads(pathlib.Path(out).read_text())
    finally:
        pathlib.Path(out).unlink()
    if res["errors"]:
        raise AssertionError(res["errors"])
    rows = []
    for r in res["results"]:
        ctx = r["extra"].get("enclosing_context") or []
        fn = next((c["name"] for c in ctx if c.get("kind") == "function"), None)
        rows.append((pathlib.Path(r["path"]).name, r["start"]["line"], r["extra"]["metadata"]["api"], fn))
    return sorted(rows)


def scan_fixture(name, rows, sources):
    """generate a scratch map of `rows`, write `sources` ({file name: text}) and
    scan them with the generated rules -> scan()'s rows"""
    with tmpdir() as d:
        d = pathlib.Path(d)
        stem = generate.build(scratch_map(d, name, rows), d)
        src = d / "src"
        src.mkdir()
        for fname, text in sources.items():
            (src / fname).write_text(text)
        return scan(d / "rules" / stem, [src / f for f in sorted(sources)])


def both(text):
    """the same source as a.js and a.ts"""
    return {"a.js": text, "a.ts": text}


class Guards(unittest.TestCase):

    @needs_engine
    def test_JS_T23_an_import_guard_reports_the_use_line_anchored_to_its_function(self):
        src = ("import { exec } from 'child_process';\n"
               "const unrelated = 1;\n"
               "\n"
               "function f(x) {\n"
               "  exec(x);\n"
               "}\n")
        got = scan_fixture("jguard", [("child_process.exec", "sink", "process-exec")], both(src))
        self.assertEqual(got, [("a.js", 5, "child_process.exec", "f"), ("a.ts", 5, "child_process.exec", "f")])


class Producers(unittest.TestCase):

    @needs_engine
    def test_JS_T24_a_member_is_guarded_by_a_module_producing_its_class(self):
        src = ("import { spawn } from 'child_process';\n"
               "function f(x) {\n"
               "  const c = spawn(x);\n"
               "  c.stdout.on('data', (d) => {});\n"
               "}\n")
        unrelated = ("import { thing } from 'some-package';\n"
                     "function g(s) {\n"
                     "  s.on('data', (d) => {});\n"
                     "}\n")
        got = scan_fixture("jprod", [("stream.Readable.event:data", "source", "network")],
                           {**both(src), "u.js": unrelated, "u.ts": unrelated})
        self.assertEqual(got, [("a.js", 4, "stream.Readable.event:data", "f"),
                               ("a.ts", 4, "stream.Readable.event:data", "f")])

    def test_JS_T24_the_producers_of_a_class_include_the_module_holding_one(self):
        from common import load_surface
        from lang import javascript
        idx = javascript.Index(load_surface(SURFACE))
        mods = idx.producers("stream.Readable", "event:data")
        self.assertIn("child_process", mods)          # ChildProcess.stdout: type=stream.Readable
        self.assertIn("stream", mods)
        self.assertIn("fs", mods)                     # fs.ReadStream, fs.createReadStream
        self.assertNotIn("globalThis", mods)
        self.assertEqual(idx.global_chains(idx.receivers("stream.Readable", "event:data")),
                         ["process.stderr", "process.stdin", "process.stdout"])


class HandedOut(unittest.TestCase):
    """C33, 03 line 120 (`http.createServer(cb)` callback parameters): a module
    whose server or client hands out an http.IncomingMessage produces it (code
    review finding 2)"""

    @needs_engine
    def test_JS_T24_an_https_only_file_reaches_the_incoming_message_it_is_handed(self):
        src = ("import https from 'https';\n"
               "function serve(opts) {\n"
               "  https.createServer(opts, (req, res) => {\n"
               "    const h = req.headers;\n"
               "    req.on('data', (d) => {});\n"
               "  });\n"
               "}\n"
               "function fetch(u) {\n"
               "  https.get(u, (res) => {\n"
               "    res.on('data', (d) => {});\n"
               "  });\n"
               "}\n")
        # slice 18 rework 1 (label review 2, C137): the handed form carries
        # http-request only from the server and network only from the client;
        # line 5 is event:data's import form (this row has the default via)
        rows = [("http.IncomingMessage.headers", "source", "http-request"),
                ("http.IncomingMessage.event:data", "source", "network")]
        got = scan_fixture("jhanded", rows, both(src))
        self.assertEqual([(f, line, api) for f, line, api, _ in got],
                         [(f, line, api) for f in ("a.js", "a.ts") for line, api in
                          ((4, "http.IncomingMessage.headers"), (5, "http.IncomingMessage.event:data"),
                           (10, "http.IncomingMessage.event:data"))])

    def test_JS_T24_https_produces_the_incoming_message_and_http2_does_not(self):
        from common import load_surface
        from lang import javascript
        idx = javascript.Index(load_surface(SURFACE))
        mods = idx.producers("http.IncomingMessage", "headers")
        self.assertIn("http", mods)
        self.assertIn("https", mods)      # https.Server extends http.Server; https.get returns http.ClientRequest
        # http2's compatibility API hands out Http2ServerRequest, not IncomingMessage
        # (@types/node 26.6.4 http2.d.ts:1312); its allowHTTP1 fallback is a Limit
        self.assertNotIn("http2", mods)


class HandedForms(unittest.TestCase):
    """js-map slice 18 rework 1 (label review 1, C133 (b)): the members of a
    class a server or a client hands to a listener reach the listener's
    untyped parameters, for every `[ctor, ...]` entry, not only the
    NO_IMPORT_FORM ones; expected lines are the engine probe's (slice-18.md
    Rework 1)"""

    CT = ", via: [ctor, typed]"

    @needs_engine
    def test_a_request_listener_parameter_reaches_every_ctor_member(self):
        src = ("const http = require('http');\n"
               "const express = require('express');\n"
               "function serve(app, client, x) {\n"
               "  http.createServer((req, res) => {\n"
               "    const u = req.url;\n"
               "    res.end(u);\n"
               "  });\n"
               "  http.createServer(app);\n"
               "  app.get('/', (req, res) => { const v = req.url; res.end(v); });\n"
               "  client.get('/x', (req, res) => req.url);\n"
               "  http.createServer((req, res) => { [x].forEach((req) => req.url); });\n"
               "}\n")
        rows = [("http.IncomingMessage.url", "source", "http-request", self.CT),
                ("http.ServerResponse.end", "sink", "html-render", self.CT)]
        got = scan_fixture("jhandall", rows, both(src))
        self.assertEqual([(f, line, api) for f, line, api, _ in got],
                         [(f, line, api) for f in ("a.js", "a.ts") for line, api in
                          ((5, "http.IncomingMessage.url"), (6, "http.ServerResponse.end"))])

    @needs_engine
    def test_a_listener_of_a_made_server_or_request_event_reaches_the_members(self):
        src = ("const http = require('http');\n"
               "function serve(app, emitter, u) {\n"
               "  const server = http.createServer();\n"
               "  server.on('request', (req, res) => {\n"
               "    const a = req.url;\n"
               "    res.end(a);\n"
               "  });\n"
               "  server.on('request', app);\n"
               "  emitter.on('request', (req, res) => req.url);\n"
               "  const r = http.request(u);\n"
               "  r.on('response', (res) => res.statusMessage);\n"
               "  http.get(u, (res) => res.statusMessage);\n"
               "  emitter.on('response', (res) => res.statusMessage);\n"
               "}\n")
        rows = [("http.IncomingMessage.url", "source", "http-request", self.CT),
                ("http.IncomingMessage.statusMessage", "source", "network", self.CT),
                ("http.ServerResponse.end", "sink", "html-render", self.CT)]
        got = scan_fixture("jhandev", rows, both(src))
        self.assertEqual([(f, line, api) for f, line, api, _ in got],
                         [(f, line, api) for f in ("a.js", "a.ts") for line, api in
                          ((5, "http.IncomingMessage.url"), (6, "http.ServerResponse.end"),
                           (11, "http.IncomingMessage.statusMessage"), (12, "http.IncomingMessage.statusMessage"))])

    @needs_engine
    def test_a_connection_listener_parameter_is_the_socket_of_that_server_only(self):
        src = ("const net = require('net');\n"
               "const tls = require('tls');\n"
               "const http = require('http');\n"
               "function serve(o) {\n"
               "  net.createServer((c) => {\n"
               "    c.on('data', (d) => d);\n"
               "  });\n"
               "  const srv = http.createServer();\n"
               "  srv.on('connection', (s) => s.on('data', (d) => d));\n"
               "  http.createServer((req) => req.on('data', (d) => d));\n"
               "  tls.createServer(o, (t) => t.on('data', (d) => d));\n"
               "}\n")
        rows = [("net.Socket.event:data", "source", "network", self.CT),
                ("tls.TLSSocket.event:data", "source", "network", self.CT)]
        got = scan_fixture("jhandsock", rows, both(src))
        self.assertEqual([(f, line, api) for f, line, api, _ in got],
                         [(f, line, api) for f in ("a.js", "a.ts") for line, api in
                          ((6, "net.Socket.event:data"), (9, "net.Socket.event:data"),
                           (11, "tls.TLSSocket.event:data"))])

    @needs_engine
    def test_a_socket_member_does_not_reach_the_stdio_and_terminal_handles(self):
        src = ("import * as net from 'net';\n"
               "import * as tty from 'tty';\n"
               "export function f(s: NodeJS.ReadStream, n: net.Socket) {\n"
               "  s.on('data', (d) => d);\n"
               "  n.on('data', (d) => d);\n"
               "  new tty.ReadStream(0).on('data', (d) => d);\n"
               "  new net.Socket().on('data', (d) => d);\n"
               "}\n")
        rows = [("net.Socket.event:data", "source", "network", self.CT)]
        got = scan_fixture("jstdio", rows, {"s.ts": src})
        self.assertEqual([(f, line, api) for f, line, api, _ in got],
                         [("s.ts", 5, "net.Socket.event:data"), ("s.ts", 7, "net.Socket.event:data")])

    FILTER_SRC = ("const http = require('http');\n"
                  "const https = require('https');\n"
                  "function f(u) {\n"
                  "  http.createServer((req, res) => {\n"
                  "    const h = req.headers;\n"
                  "    const s = req.statusMessage;\n"
                  "  });\n"
                  "  https.get(u, (res) => {\n"
                  "    const h = res.headers;\n"
                  "    const v = res.url;\n"
                  "  });\n"
                  "  const srv = http.createServer();\n"
                  "  srv.on('request', (req) => req.headers);\n"
                  "  http.request(u).on('response', (res) => res.headers);\n"
                  "}\n")

    @needs_engine
    def test_a_server_listener_parameter_is_an_inbound_request_only(self):
        rows = [("http.IncomingMessage.headers", "source", "http-request"),
                ("http.IncomingMessage.url", "source", "http-request", self.CT)]
        got = scan_fixture("jhandreq", rows, both(self.FILTER_SRC))
        self.assertEqual([(f, line, api) for f, line, api, _ in got],
                         [(f, line, "http.IncomingMessage.headers") for f in ("a.js", "a.ts") for line in (5, 13)])

    @needs_engine
    def test_a_client_callback_parameter_is_an_outbound_response_only(self):
        rows = [("http.IncomingMessage.headers", "source", "network"),
                ("http.IncomingMessage.statusMessage", "source", "network", self.CT)]
        got = scan_fixture("jhandresp", rows, both(self.FILTER_SRC))
        self.assertEqual([(f, line, api) for f, line, api, _ in got],
                         [(f, line, "http.IncomingMessage.headers") for f in ("a.js", "a.ts") for line in (9, 14)])


class Http2HandedForms(unittest.TestCase):
    """js-map slice 19 (C133 (b)): the http2 servers hand their listeners an
    Http2ServerRequest and an Http2ServerResponse (the maker callback, and the
    request and checkContinue events), and a ServerHttp2Stream (the stream
    event of a server or a server session; @types/node 26.6.4 http2.d.ts:
    1305-1318, 950-961, 2400-2457); expected lines are read off the source"""

    CT = ", via: [ctor, typed]"

    @needs_engine
    def test_a_compat_listener_parameter_is_the_http2_request_and_response(self):
        src = ("const http2 = require('http2');\n"
               "const http = require('http');\n"
               "function serve(app, emitter, o) {\n"
               "  http2.createServer((req, res) => {\n"
               "    const u = req.url;\n"
               "    res.end(u);\n"
               "  });\n"
               "  http2.createSecureServer(o, (req, res) => res.write(req.url));\n"
               "  const s = http2.createServer();\n"
               "  s.on('request', (req, res) => req.url);\n"
               "  http.createServer((req, res) => res.end(req.url));\n"
               "  app.get('/', (req, res) => res.end(req.url));\n"
               "  emitter.on('request', (req, res) => req.url);\n"
               "}\n")
        rows = [("http2.Http2ServerRequest.url", "source", "http-request", self.CT),
                ("http2.Http2ServerResponse.end", "sink", "html-render", self.CT),
                ("http2.Http2ServerResponse.write", "sink", "html-render", self.CT)]
        got = scan_fixture("jh2compat", rows, both(src))
        self.assertEqual([(f, line, api) for f, line, api, _ in got],
                         [(f, line, api) for f in ("a.js", "a.ts") for line, api in
                          ((5, "http2.Http2ServerRequest.url"), (6, "http2.Http2ServerResponse.end"),
                           (8, "http2.Http2ServerRequest.url"), (8, "http2.Http2ServerResponse.write"),
                           (10, "http2.Http2ServerRequest.url"))])

    STREAM_SRC = ("const http2 = require('http2');\n"
                  "function serve(o, sock, emitter, u) {\n"
                  "  const s = http2.createSecureServer(o);\n"
                  "  s.on('stream', (stream, headers) => {\n"
                  "    stream.respond({ ':status': 200 });\n"
                  "    stream.on('data', (d) => d);\n"
                  "  });\n"
                  "  http2.createServer().on('stream', (st) => st.respond({}));\n"
                  "  http2.performServerHandshake(sock).on('stream', (st) => st.on('data', (d) => d));\n"
                  "  http2.createServer((req, res) => req.stream);\n"
                  "  http2.createServer((st) => st.respond({}));\n"
                  "  emitter.on('stream', (st) => st.respond({}));\n"
                  "  http2.connect(u).on('stream', (st) => st.on('data', (d) => d));\n"
                  "}\n")

    @needs_engine
    def test_a_stream_listener_parameter_is_the_server_stream(self):
        rows = [("http2.ServerHttp2Stream.respond", "config", "header", self.CT),
                ("http2.Http2Stream.event:data", "source", "http-request", self.CT)]
        got = scan_fixture("jh2stream", rows, both(self.STREAM_SRC))
        self.assertEqual([(f, line, api) for f, line, api, _ in got],
                         [(f, line, api) for f in ("a.js", "a.ts") for line, api in
                          ((5, "http2.ServerHttp2Stream.respond"), (6, "http2.Http2Stream.event:data"),
                           (8, "http2.ServerHttp2Stream.respond"), (9, "http2.Http2Stream.event:data"))])

    HEADERS_SRC = ("const http2 = require('http2');\n"
                   "const s = http2.createSecureServer({});\n"
                   "s.on('stream', (stream, headers) => {\n"
                   "  const p = headers[':path'];\n"
                   "});\n"
                   "http2.createServer().on('stream', function (st, h) { return h[':method']; });\n"
                   "function f(emitter) { emitter.on('stream', (st, h) => h[':path']); }\n"
                   "const srv = http2.createServer();\n"
                   "srv.on('stream', (st, h) => h['x-foo']);\n"
                   "srv.on('request', (q, r) => r[':path']);\n"
                   "http2.performServerHandshake(sock).on('stream', (st, h) => h[':path']);\n"
                   "http2.createServer((st, h) => h[':path']);\n")

    @needs_engine
    def test_a_stream_listener_headers_argument_is_the_inbound_request(self):
        rows = [("http2.IncomingHttpHeaders.%3Apath", "source", "http-request", self.CT),
                ("http2.IncomingHttpHeaders.%3Amethod", "source", "http-request", self.CT)]
        got = scan_fixture("jh2headers", rows, both(self.HEADERS_SRC))
        self.assertEqual([(f, line, api) for f, line, api, _ in got],
                         [(f, line, api) for f in ("a.js", "a.ts") for line, api in
                          ((4, "http2.IncomingHttpHeaders.%3Apath"), (6, "http2.IncomingHttpHeaders.%3Amethod"),
                           (11, "http2.IncomingHttpHeaders.%3Apath"))])
        # these rows are the pseudo-header reads only; the stream event's own
        # entry, which carries no source since rework 1, is not in this scratch map

    EVENTS_SRC = ("const http2 = require('http2');\n"
                  "function serve(o) {\n"
                  "  const a = http2.createServer();\n"
                  "  a.on('checkContinue', (req, res) => res.end(req.url));\n"
                  "  const b = http2.createSecureServer(o);\n"
                  "  b.on('checkContinue', (req, res) => res.end(req.url));\n"
                  "  b.on('request', (req, res) => res.end(req.url));\n"
                  "  a.on('request', (st) => st.respond({}));\n"
                  "  b.on('request', (st) => st.respond({}));\n"
                  "}\n")

    @needs_engine
    def test_the_compat_events_of_both_servers_and_no_stream_in_a_request_listener(self):
        # each table cell of HANDED_EVENTS for the http2 servers (code review
        # of 474e61d): checkContinue on both servers, the secure server's
        # request event, and a request listener's parameter is no server stream
        rows = [("http2.Http2ServerRequest.url", "source", "http-request", self.CT),
                ("http2.Http2ServerResponse.end", "sink", "html-render", self.CT),
                ("http2.ServerHttp2Stream.respond", "config", "header", self.CT)]
        got = scan_fixture("jh2events", rows, both(self.EVENTS_SRC))
        self.assertEqual([(f, line, api) for f, line, api, _ in got],
                         [(f, line, api) for f in ("a.js", "a.ts") for line in (4, 6, 7) for api in
                          ("http2.Http2ServerRequest.url", "http2.Http2ServerResponse.end")])

    @needs_engine
    def test_a_server_stream_parameter_carries_no_network_label(self):
        rows = [("http2.Http2Stream.event:data", "source", "network", self.CT)]
        got = scan_fixture("jh2streamnet", rows, both(self.STREAM_SRC))
        self.assertEqual(got, [])


class Subtypes(unittest.TestCase):
    """C34 (3): a class's entry reaches its subtypes' receivers, except a
    subtype with its own entry"""

    ROWS = [("stream.Writable.write", "sink", "file-write"), ("http.ServerResponse.write", "sink", "net-outbound")]

    @needs_engine
    def test_JS_T67_an_entry_reaches_a_subtype_without_its_own_entry_and_not_one_with(self):
        node = ("import fs from 'fs';\n"
                "function f(p, x) {\n"
                "  fs.createWriteStream(p).write(x);\n"
                "}\n")
        express = ("import express from 'express';\n"
                   "const app = express();\n"
                   "app.get('/', (req, res) => {\n"
                   "  res.write('x');\n"
                   "});\n")
        got = scan_fixture("jsub", self.ROWS, {**both(node), "e.js": express, "e.ts": express})
        self.assertEqual(got, [("a.js", 3, "stream.Writable.write", "f"), ("a.ts", 3, "stream.Writable.write", "f")])

    @needs_engine
    def test_JS_T67_a_typed_entry_reaches_a_subtype_without_its_own_entry_and_not_one_with(self):
        # typed only: an import of http or fs arms the name-based import form of
        # stream.Writable.write on any `.write` (Limits), which would hide the skip.
        # A type is named through its module's import (code review finding 1), so
        # the bare `WriteStream` of u.ts, with no import, is no point: tty's and
        # NodeJS's WriteStream have the name too.
        typed = ("import { ServerResponse } from 'http';\n"
                 "import { WriteStream } from 'fs';\n"
                 "function h(res: ServerResponse, x) {\n"
                 "  res.write(x);\n"
                 "}\n"
                 "function k(w: WriteStream, x) {\n"
                 "  w.write(x);\n"
                 "}\n")
        bare = ("function k(w: WriteStream, x) {\n"
                "  w.write(x);\n"
                "}\n")
        rows = [r + (", via: [typed]",) for r in self.ROWS]
        got = scan_fixture("jsubt", rows, {"t.ts": typed, "u.ts": bare})
        self.assertEqual(got, [("t.ts", 4, "http.ServerResponse.write", "h"), ("t.ts", 7, "stream.Writable.write", "k")])

    def test_JS_T67_receivers_skip_a_subtype_with_its_own_entry(self):
        from common import load_surface
        from lang import javascript
        idx = javascript.Index(load_surface(SURFACE))
        idx.bind_entries([{"api": a} for a, _, _ in self.ROWS])
        got = idx.receivers("stream.Writable", "write")
        self.assertEqual(got[0], "stream.Writable")
        self.assertIn("fs.WriteStream", got)
        self.assertIn("http.ClientRequest", got)
        self.assertNotIn("http.ServerResponse", got)


class TypedForms(unittest.TestCase):
    """The TS typed form names a receiver by its module (code review finding 1):
    `$TQ.X` only with $TQ bound to the module, a bare `X` only under an import
    of X from it, a globalThis type unguarded"""

    @needs_engine
    def test_JS_T22_a_typed_receiver_is_tied_to_its_module(self):
        rows = [("fs.WriteStream.write", "sink", "file-write", ", via: [typed]")]
        w = "function f(w: {t}, x) {{\n  w.write(x);\n}}\n"
        sources = {
            # another module's WriteStream, and the global one, are no fs.WriteStream
            "n1.ts": "import * as tty from 'tty';\n" + w.format(t="tty.WriteStream"),
            "n2.ts": "import { WriteStream } from 'tty';\n" + w.format(t="WriteStream"),
            "n3.ts": w.format(t="NodeJS.WriteStream"),
            "n4.ts": w.format(t="WriteStream"),
            "n5.ts": "import * as fs from 'fs';\n" + w.format(t="tty.WriteStream"),
            # each import style of fs
            "p1.ts": "import * as fs from 'fs';\n" + w.format(t="fs.WriteStream"),
            "p2.ts": "import fs from 'node:fs';\n" + w.format(t="fs.WriteStream"),
            "p3.ts": "const fs = require('fs');\n" + w.format(t="fs.WriteStream"),
            "p4.ts": "import { WriteStream } from 'fs';\n" + w.format(t="WriteStream"),
            "p5.ts": "import type { WriteStream } from 'node:fs';\n" + w.format(t="WriteStream"),
            "p6.ts": "import { WriteStream as FW } from 'fs';\n" + w.format(t="FW"),
        }
        got = scan_fixture("jtypedmod", rows, sources)
        self.assertEqual(got, [(f"p{i}.ts", 3, "fs.WriteStream.write", "f") for i in range(1, 7)])


class Spellings(unittest.TestCase):

    @needs_engine
    def test_JS_T69b_a_static_mixed_rule_matches_the_static_and_the_instance_call(self):
        src = ("import fs from 'fs';\n"
               "function f(p, a, b, t) {\n"
               "  Buffer.compare(a, b);\n"
               "  const buf = fs.readFileSync(p);\n"
               "  buf.compare(t);\n"
               "}\n")
        got = scan_fixture("jmixed", [("globalThis.Buffer.compare", "sink", "file-read")], both(src))
        self.assertEqual(got, [(f, line, "globalThis.Buffer.compare", "f") for f in ("a.js", "a.ts") for line in (3, 5)])

    @needs_engine
    def test_JS_T70b_a_global_name_and_alias_paths_each_give_a_point(self):
        src = ("import path from 'path';\n"
               "function f(u, a, p) {\n"
               "  new URL(u);\n"
               "  path.posix.join(a);\n"
               "  require('fs').promises.readFile(p);\n"
               "}\n")
        rows = [("url.URL", "propagator", "concat"), ("path.join", "propagator", "concat"),
                ("fs/promises.readFile", "sink", "file-read")]
        got = scan_fixture("jalias", rows, both(src))
        self.assertEqual(got, [(f, line, api, "f") for f in ("a.js", "a.ts")
                               for line, api in ((3, "url.URL"), (4, "path.join"), (5, "fs/promises.readFile"))])

    @needs_engine
    def test_JS_T70b_destructuring_from_a_module_binding_is_a_spelling(self):
        # code review finding 3 (C73): `const { posix } = path` after the module is
        # bound, in every declaration keyword
        js = ("const path = require('path');\n"
              "const cp = require('child_process');\n"
              "function f(a, x) {\n"
              "  const { posix } = path;\n"
              "  posix.join('/a', x);\n"
              "  const { exec } = cp;\n"
              "  exec(x);\n"
              "  let { join: j } = path;\n"
              "  j(a);\n"
              "  var { execSync } = require('child_process');\n"
              "  execSync(x);\n"
              "}\n")
        ts = js.replace("const path = require('path');", "import * as path from 'path';").replace(
            "const cp = require('child_process');", "import cp from 'node:child_process';")
        rows = [("path.join", "propagator", "concat"), ("child_process.exec", "sink", "process-exec"),
                ("child_process.execSync", "sink", "process-exec")]
        got = scan_fixture("jdestr", rows, {"a.js": js, "a.ts": ts})
        self.assertEqual(got, [(f, line, api, "f") for f in ("a.js", "a.ts")
                               for line, api in ((5, "path.join"), (7, "child_process.exec"), (9, "path.join"),
                                                 (11, "child_process.execSync"))])


class Slice8Shapes(unittest.TestCase):
    """C99 (3): the generator shape fixes, one class per row (slice 8)"""

    @needs_engine
    def test_JS_T77_a_module_object_member_rule_parses_and_matches(self):
        # (e) `$M.fork`, not `$M..fork`: scan() raises on any engine error
        src = ("import cluster from 'node:cluster';\n"
               "function f() {\n"
               "  cluster.fork();\n"
               "}\n")
        cjs = ("const console = require('console');\n"
               "function g(x) {\n"
               "  console.log(x);\n"
               "}\n")
        rows = [("cluster.fork", "sink", "process-exec"), ("console.log", "sink", "file-write")]
        got = scan_fixture("jmodobj", rows, {**both(src), "c.js": cjs})
        self.assertEqual(got, [("a.js", 3, "cluster.fork", "f"), ("a.ts", 3, "cluster.fork", "f"),
                               ("c.js", 3, "console.log", "g")])
        with tmpdir() as d:     # and the generated fixtures pass the engine's harness
            d = pathlib.Path(d)
            passed, failed, untested = rule_tests(scratch_map(d, "jmodobjt", rows), d)
        self.assertEqual((passed, failed, untested), (2, [], []))

    @needs_engine
    def test_JS_T78_calling_a_default_or_export_equals_import(self):
        # (f) verdaccio packages/config/src/config.ts:3/98
        es = ("import assert from 'node:assert';\n"
              "function f(x) {\n"
              "  assert(x);\n"
              "}\n")
        cjs = ("const assert = require('assert');\n"
               "function g(x) {\n"
               "  assert(x);\n"
               "}\n")
        rows = [("assert.assert", "sink", "process-exec")]
        got = scan_fixture("jdefault", rows, {**both(es), "c.js": cjs, "c.ts": cjs})
        self.assertEqual(got, [(f, 3, "assert.assert", fn) for f, fn in
                               (("a.js", "f"), ("a.ts", "f"), ("c.js", "g"), ("c.ts", "g"))])
        with tmpdir() as d:
            d = pathlib.Path(d)
            passed, failed, untested = rule_tests(scratch_map(d, "jdefaultt", rows), d)
        self.assertEqual((passed, failed, untested), (2, [], []))

    @needs_engine
    def test_JS_T79_a_commonjs_member_alias_is_a_spelling(self):
        # (g) pm2 lib/API/Containerizer.js:2/15, in each declaration keyword, and
        # the alias taken from a module binding
        cjs = ("var spawn   = require('child_process').spawn;\n"
               "const exec = require('child_process').exec;\n"
               "function f(c, a, o) {\n"
               "  spawn(c, a, o);\n"
               "  let s2 = require('node:child_process').spawn;\n"
               "  s2(c);\n"
               "  exec(c);\n"
               "}\n")
        ns = ("import cp from 'node:child_process';\n"
              "const ex = cp.exec;\n"
              "function g(x) {\n"
              "  ex(x);\n"
              "}\n")
        rows = [("child_process.spawn", "sink", "process-exec"), ("child_process.exec", "sink", "process-exec")]
        got = scan_fixture("jcjsalias", rows, {**both(cjs), "n.js": ns, "n.ts": ns})
        self.assertEqual(got, [(f, line, api, fn) for f, rows_ in
                               (("a.js", ((4, "child_process.spawn"), (6, "child_process.spawn"),
                                          (7, "child_process.exec"))),
                                ("a.ts", ((4, "child_process.spawn"), (6, "child_process.spawn"),
                                          (7, "child_process.exec"))),
                                ("n.js", ((4, "child_process.exec"),)), ("n.ts", ((4, "child_process.exec"),)))
                               for line, api in rows_ for fn in ("f" if f.startswith("a") else "g",)])
        with tmpdir() as d:
            d = pathlib.Path(d)
            passed, failed, untested = rule_tests(scratch_map(d, "jcjsaliast", rows), d)
        self.assertEqual((passed, failed, untested), (2, [], []))

    @needs_engine
    def test_JS_T79_a_commonjs_member_alias_imports_its_module_for_a_receiver(self):
        # (g) pm2 lib/binaries/DevCLI.js:17/43/46: the alias is the file's only
        # import of child_process, and the receiver comes from calling it
        src = ("var exec = require('child_process').exec;\n"
               "function f(c, cb) {\n"
               "  var exec_cmd = exec(c);\n"
               "  exec_cmd.stdout.on('data', cb);\n"
               "}\n")
        rows = [("stream.Readable.event:data", "source", "network", ", via: [ctor]")]
        got = scan_fixture("jcjsrecv", rows, both(src))
        self.assertEqual(got, [(f, 4, "stream.Readable.event:data", "f") for f in ("a.js", "a.ts")])

    @needs_engine
    def test_JS_T83_members_through_a_global_value(self):
        # (h) verdaccio packages/api/src/v1/search.ts:89/111, stage.ts:350/357
        src = ("function f(s, x) {\n"
               "  const abort = new AbortController();\n"
               "  abort.signal.throwIfAborted();\n"
               "  const t = Buffer.from(s);\n"
               "  t.toString('base64');\n"
               "  x.toString();\n"
               "}\n")
        rows = [("globalThis.AbortSignal.throwIfAborted", "sink", "process-exec"),
                ("globalThis.Buffer.toString", "propagator", "concat")]
        got = scan_fixture("jglobval", rows, both(src))
        self.assertEqual(got, [(f, line, api, "f") for f in ("a.js", "a.ts") for line, api in
                               ((3, "globalThis.AbortSignal.throwIfAborted"), (5, "globalThis.Buffer.toString"))])
        with tmpdir() as d:
            d = pathlib.Path(d)
            passed, failed, untested = rule_tests(scratch_map(d, "jglobvalt", rows), d)
        self.assertEqual((failed, untested), ([], []))

    @needs_engine
    def test_JS_T83_a_bare_global_qualifier_is_no_read_point(self):
        # code review finding 3 at 11ee1b6: C101 took a bare global head that
        # qualifies a member out of the oracle's sites (pm2 `process.env`); the
        # read form gives it no point, in either spelling. The value itself read
        # (`const p = process`, as `const B = Buffer` keeps its site) and passed
        # (`f(globalThis.process)`) stay points. `Buffer` is constructible, so it
        # has no read form; `process` is the measured case (pm2 14/551).
        src = ("function f(g) {\n"
               "  const e = process.env.HOME;\n"
               "  process.on('exit', g);\n"
               "  globalThis.process.exit(1);\n"
               "  const p = process;\n"
               "  g(globalThis.process);\n"
               "}\n")
        rows = [("globalThis.process", "source", "env")]
        got = scan_fixture("jqualifier", rows, both(src))
        self.assertEqual(got, [(f, line, "globalThis.process", "f") for f in ("a.js", "a.ts") for line in (5, 6)])
        with tmpdir() as d:
            d = pathlib.Path(d)
            passed, failed, untested = rule_tests(scratch_map(d, "jqualifiert", rows), d)
        self.assertEqual((failed, untested), ([], []))

    @needs_engine
    def test_JS_T84_import_meta_members(self):
        # (i) verdaccio packages/admin-cli/src/cli.ts:21
        src = ("import path from 'node:path';\n"
               "function f() {\n"
               "  const d = import.meta.dirname;\n"
               "  return new URL('x', import.meta.url);\n"
               "}\n")
        rows = [("globalThis.ImportMeta.dirname", "source", "file-read"),
                ("globalThis.ImportMeta.url", "source", "file-read")]
        got = scan_fixture("jmeta", rows, both(src))
        self.assertEqual(got, [(f, line, api, "f") for f in ("a.js", "a.ts") for line, api in
                               ((3, "globalThis.ImportMeta.dirname"), (4, "globalThis.ImportMeta.url"))])
        with tmpdir() as d:
            d = pathlib.Path(d)
            passed, failed, untested = rule_tests(scratch_map(d, "jmetat", rows), d)
        self.assertEqual((failed, untested), ([], []))

    @needs_engine
    def test_JS_T85_an_event_on_a_receiver_the_file_makes(self):
        # (j) verdaccio packages/plugins/local-storage/src/local-fs.ts:264/277; the
        # ctor form alone: the import form names any `.once('close')` in a file
        # importing fs (C33)
        src = ("import fs from 'node:fs';\n"
               "class Emitter { once(e, f) {} }\n"
               "function f(p, cb) {\n"
               "  const writeStream = fs.createWriteStream(p);\n"
               "  writeStream.once('close', cb);\n"
               "  const emitter = new Emitter();\n"
               "  emitter.once('close', cb);\n"
               "}\n")
        rows = [("fs.WriteStream.event:close", "source", "file-read", ", via: [ctor]")]
        got = scan_fixture("jevent", rows, both(src))
        self.assertEqual(got, [(f, 5, "fs.WriteStream.event:close", "f") for f in ("a.js", "a.ts")])
        with tmpdir() as d:
            d = pathlib.Path(d)
            passed, failed, untested = rule_tests(scratch_map(d, "jeventt", rows), d)
        self.assertEqual((failed, untested), ([], []))

    @needs_engine
    def test_JS_T86_an_imported_producer_receiver_is_precise(self):
        # (k) verdaccio packages/store/src/storage.ts:5/381 (C104): a PassThrough the file
        # builds gets the points; an object of a project class in the same file,
        # which the import form would name (pairs.tsv: stream.PassThrough.on
        # import 7/34), gets none
        named = ("import { PassThrough } from 'node:stream';\n"
                 "class Other { on(e, f) {} }\n"
                 "function f(cb) {\n"
                 "  const remoteStream = new PassThrough();\n"
                 "  remoteStream.on('data', cb);\n"
                 "  const other = new Other();\n"
                 "  other.on('data', cb);\n"
                 "}\n")
        ns = ("const stream = require('stream');\n"
              "function g(cb, other) {\n"
              "  const s = new stream.PassThrough();\n"
              "  s.on('data', cb);\n"
              "  other.on('data', cb);\n"
              "}\n")
        rows = [("stream.PassThrough.on", "source", "network", ", via: [ctor]"),
                ("stream.Duplex.event:data", "source", "network", ", via: [ctor]")]
        got = scan_fixture("jprecise", rows, {**both(named), "b.js": ns, "b.ts": ns})
        self.assertEqual(got, [(f, line, api, fn) for f, line, fn in
                               (("a.js", 5, "f"), ("a.ts", 5, "f"), ("b.js", 4, "g"), ("b.ts", 4, "g"))
                               for api in ("stream.Duplex.event:data", "stream.PassThrough.on")])
        with tmpdir() as d:
            d = pathlib.Path(d)
            passed, failed, untested = rule_tests(scratch_map(d, "jpreciset", rows), d)
        self.assertEqual((failed, untested), ([], []))

    @needs_engine
    def test_JS_T86_a_bare_maker_is_tied_to_its_own_import(self):
        # code review finding 1 at 11ee1b6: a bare maker call is a maker only when
        # its own name is bound by an import or require of a producing module, not
        # by name in any file that imports one (a.js: `createWriteStream` from
        # 'my-lib' beside `fs`); b.js-d.js bind it every way the guard reads
        other = ("import fs from 'node:fs';\n"
                 "import { createWriteStream } from 'my-lib';\n"
                 "function f(p, x) {\n"
                 "  const w = createWriteStream(p);\n"
                 "  w.write(x);\n"
                 "  createWriteStream(p).write(x);\n"
                 "  fs.createWriteStream(p).write(x);\n"
                 "}\n")
        named = ("import { createWriteStream } from 'node:fs';\n"
                 "import { createWriteStream as cws } from 'fs';\n"
                 "function f(p, x) {\n"
                 "  const w = createWriteStream(p);\n"
                 "  w.write(x);\n"
                 "  cws(p).write(x);\n"
                 "}\n")
        cjs = ("const { createWriteStream } = require('fs');\n"
               "let { createWriteStream: cws } = require('node:fs');\n"
               "var make = require('fs').createWriteStream;\n"
               "function f(p, x) {\n"
               "  createWriteStream(p).write(x);\n"
               "  const v = cws(p);\n"
               "  v.write(x);\n"
               "  make(p).write(x);\n"
               "}\n")
        rows = [("fs.WriteStream.write", "sink", "file-write", ", via: [ctor]")]
        got = scan_fixture("jbaremaker", rows, {"a.js": other, "a.ts": other, "b.js": named, "b.ts": named,
                                                "c.js": cjs, "c.ts": cjs})
        self.assertEqual(got, [(f, line, "fs.WriteStream.write", "f") for f, lines in
                               (("a.js", (7,)), ("a.ts", (7,)), ("b.js", (5, 6)), ("b.ts", (5, 6)),
                                ("c.js", (5, 7, 8)), ("c.ts", (5, 7, 8)))
                               for line in lines])

    @needs_engine
    def test_JS_T86_a_maker_destructured_from_a_module_binding(self):
        # code review at d1cd5b8: a maker taken from a module binding, not from
        # `require(…)` itself, is still a maker (a.js-b.js: `{ X }`, `{ X: Y }` and
        # the member alias, with const, let and var); the same names taken from a
        # binding of 'my-lib' are not (c.js)
        es = ("import fs from 'node:fs';\n"
              "const { createWriteStream } = fs;\n"
              "let { createWriteStream: cws } = fs;\n"
              "var make = fs.createWriteStream;\n"
              "function f(p, x) {\n"
              "  const w = createWriteStream(p);\n"
              "  w.write(x);\n"
              "  cws(p).write(x);\n"
              "  make(p).write(x);\n"
              "}\n")
        cjs = ("const fs = require('fs');\n"
               "var { createWriteStream } = fs;\n"
               "const make = fs.createWriteStream;\n"
               "function f(p, x) {\n"
               "  createWriteStream(p).write(x);\n"
               "  make(p).write(x);\n"
               "}\n")
        other = ("import lib from 'my-lib';\n"
                 "import fs from 'node:fs';\n"
                 "const { createWriteStream } = lib;\n"
                 "const make = lib.createWriteStream;\n"
                 "function f(p, x) {\n"
                 "  createWriteStream(p).write(x);\n"
                 "  make(p).write(x);\n"
                 "}\n")
        rows = [("fs.WriteStream.write", "sink", "file-write", ", via: [ctor]")]
        got = scan_fixture("jbindmaker", rows, {"a.js": es, "a.ts": es, "b.js": cjs, "b.ts": cjs,
                                                "c.js": other, "c.ts": other})
        self.assertEqual(got, [(f, line, "fs.WriteStream.write", "f") for f, lines in
                               (("a.js", (7, 8, 9)), ("a.ts", (7, 8, 9)), ("b.js", (5, 6)), ("b.ts", (5, 6)))
                               for line in lines])

    @needs_engine
    def test_JS_T86_a_reassigned_receiver_is_no_longer_made(self):
        # code review finding 2 at 11ee1b6: after `v = o` the name holds another
        # object, so `v.write(x)` there is no point; the use before it stays one
        src = ("import fs from 'node:fs';\n"
               "function f(p, x, o) {\n"
               "  let v = fs.createWriteStream(p);\n"
               "  v.write(x);\n"
               "  v = o;\n"
               "  v.write(x);\n"
               "}\n")
        rows = [("fs.WriteStream.write", "sink", "file-write", ", via: [ctor]")]
        got = scan_fixture("jreassign", rows, both(src))
        self.assertEqual(got, [(f, 4, "fs.WriteStream.write", "f") for f in ("a.js", "a.ts")])

    @needs_engine
    def test_JS_T86_default_via_keeps_the_import_form(self):
        # slice-8.md Deviation 1, made executable (code review finding 4 at
        # 11ee1b6): with the entry's default `via`, C33's import form stays, so
        # `other.on('data', cb)` on a project object, in a file importing a
        # producer, IS a point; only `via: [ctor]` drops it (the T86 test above)
        src = ("import { PassThrough } from 'node:stream';\n"
               "class Other { on(e, f) {} }\n"
               "function f(cb) {\n"
               "  const remoteStream = new PassThrough();\n"
               "  remoteStream.on('data', cb);\n"
               "  const other = new Other();\n"
               "  other.on('data', cb);\n"
               "}\n")
        got = scan_fixture("jdefaultvia", [("stream.PassThrough.on", "source", "network")], both(src))
        self.assertEqual(got, [(f, line, "stream.PassThrough.on", "f") for f in ("a.js", "a.ts") for line in (5, 7)])

    @needs_engine
    def test_JS_T87_a_cross_file_re_export_is_out_of_reach(self):
        # (l) verdaccio packages/plugins/local-storage/src/local-fs.ts:53: the
        # callee is bound in another file, which a one-file pattern cannot read;
        # the oracle still lists the site, so it stays a miss
        b = "export { unlink as unlinkPromise } from 'node:fs/promises';\n"
        a = ("import { unlinkPromise } from './b';\n"
             "async function f(p) {\n"
             "  await unlinkPromise(p);\n"
             "}\n")
        # c.ts, the same call on a direct import, shows the rule reaches the call
        c = a.replace("import { unlinkPromise } from './b';", "import { unlink as unlinkPromise } from 'node:fs/promises';")
        got = scan_fixture("jreexport", [("fs/promises.unlink", "sink", "file-write")], {"a.ts": a, "b.ts": b, "c.ts": c})
        self.assertEqual(got, [("c.ts", 3, "fs/promises.unlink", "f")])


class NarrowedShapes(unittest.TestCase):
    """C122, C128 (1): the two shapes slice 13 measured over-matching
    (slice-13.md "Read while listing") reach only their own receivers"""

    WRITE_TS = ("import fs from 'fs';\n"
                "import type { WriteStream } from 'node:fs';\n"
                "declare function make(): unknown;\n"
                "class Out { write(x: string) {} }\n"
                "export class K {\n"
                "  out = new Out();\n"
                "  f(p: string, x: string) {\n"
                "    fs.createWriteStream(p).write(x);\n"
                "    const w = fs.createWriteStream(p);\n"
                "    w.write(x);\n"
                "    const d = make() as unknown as WriteStream;\n"
                "    d.write(x);\n"
                "    process.stdout.write(x);\n"
                "    this.out.write(x);\n"
                "    for (const std of [process.stdout, process.stderr]) std.write(x);\n"
                "  }\n"
                "}\n")

    @needs_engine
    def test_JS_T99_fs_write_stream_write_reaches_only_a_write_stream(self):
        # the negatives are pm2 lib/API.js:294 (`std.write`), :607/:608
        # (`process.stdout.write`) and verdaccio's `this.context.stdout.write`; the
        # cast is verdaccio packages/logger/src/prettify.ts:110 (C128 (1))
        js = (self.WRITE_TS.replace("import type { WriteStream } from 'node:fs';\n", "")
              .replace("declare function make(): unknown;\n", "")
              .replace("write(x: string)", "write(x)").replace("f(p: string, x: string)", "f(p, x)")
              .replace("    const d = make() as unknown as WriteStream;\n    d.write(x);\n", ""))
        got = scan_fixture("jwrite", [("fs.WriteStream.write", "sink", "file-write")], {"a.ts": self.WRITE_TS, "a.js": js})
        self.assertEqual([(f, line, api) for f, line, api, _ in got],
                         [("a.js", 6, "fs.WriteStream.write"), ("a.js", 8, "fs.WriteStream.write"),
                          ("a.ts", 8, "fs.WriteStream.write"), ("a.ts", 10, "fs.WriteStream.write"),
                          ("a.ts", 12, "fs.WriteStream.write")])

    HEADERS_TS = ("import http from 'http';\n"
                  "import type { RequestOptions } from 'node:http';\n"
                  "import type { Request } from 'express';\n"
                  "declare const app: { get(p: string, h: (req: Request) => unknown): void };\n"
                  "function serve() {\n"
                  "  http.createServer((req, res) => req.headers);\n"
                  "  app.get('/', (req: Request) => req.headers);\n"
                  "}\n"
                  "async function out(u: string, requestOptions: RequestOptions) {\n"
                  "  const h = (await fetch(u)).headers;\n"
                  "  fetch(u).then(res => res.headers.get('x'));\n"
                  "  const o = requestOptions.headers;\n"
                  "}\n")

    @needs_engine
    def test_JS_T100_incoming_message_headers_reaches_only_an_incoming_request(self):
        # the negatives are pm2 lib/API/pm2-plus/auth-strategies/CliAuth.js:230, :249,
        # :256 (`fetch(…).then(res => res.headers…)`) and verdaccio
        # packages/core/url/src/index.ts:125, :126, :135 (`requestOptions.headers`).
        # The express handler's `req.headers` (line 7) is the accepted loss of C128 (1):
        # its Request is express's type, which the overlay reaches, not the map
        js = (self.HEADERS_TS.replace("import type { RequestOptions } from 'node:http';\n", "")
              .replace("import type { Request } from 'express';\n", "")
              .replace("declare const app: { get(p: string, h: (req: Request) => unknown): void };\n",
                       "const app = require('express')();\n")
              .replace("(req: Request)", "(req)").replace("(u: string, requestOptions: RequestOptions)",
                                                         "(u, requestOptions)"))
        got = scan_fixture("jheaders", [("http.IncomingMessage.headers", "source", "http-request")],
                           {"a.ts": self.HEADERS_TS, "a.js": js})
        self.assertEqual([(f, line, api) for f, line, api, _ in got],
                         [("a.js", 4, "http.IncomingMessage.headers"), ("a.ts", 6, "http.IncomingMessage.headers")])


class NoImportFormTable(unittest.TestCase):

    def test_JS_T99_every_no_import_form_id_is_a_committed_surface_id(self):
        # rework 1, moved here in rework 2: a NO_IMPORT_FORM row that names no id of
        # the committed surface (a typo, or an id a surface change removed) would
        # narrow nothing, silently. Checked against the committed surface, not in
        # Index.bind_entries: the overlay builder binds fixture surfaces that lack
        # these ids, where a missing row is harmless (T95d)
        from common import load_surface
        from lang import javascript
        self.assertEqual(sorted(set(javascript.NO_IMPORT_FORM) - set(load_surface(SURFACE))), [])


class SkipLiteral(unittest.TestCase):
    """C94: `skip_literal` lists the positions at which a string literal makes a
    call no point (`globalThis.require`); a label's `args` stay metadata, as in
    Go, Python and Java (code re-review finding 1)"""

    @needs_engine
    def test_JS_T23_a_literal_require_specifier_is_no_code_eval_point(self):
        src = ("const fs = require('fs');\n"
               "function f(name, a) {\n"
               "  const lib = require('lodash');\n"
               "  const l2 = require(\"x\");\n"
               "  const l3 = require(`y`);\n"
               "  const l4 = require(name);\n"
               "  const l5 = require(`y${a}`);\n"
               "  const l6 = globalThis.require('z');\n"
               "}\n")
        got = scan_fixture("jlit", [("globalThis.require", "sink", "code-eval", ", skip_literal: [0]")], both(src))
        self.assertEqual(got, [(f, line, "globalThis.require", "f") for f in ("a.js", "a.ts") for line in (6, 7)])

    @needs_engine
    def test_JS_T23_args_are_metadata_and_keep_a_literal_call(self):
        src = ("import fs from 'fs';\n"
               "import cp from 'child_process';\n"
               "function f() {\n"
               "  fs.readFileSync('/etc/passwd');\n"
               "  cp.exec('rm -rf /tmp/x');\n"
               "}\n")
        rows = [("fs.readFileSync", "sink", "file-read", ", args: [0]"),
                ("child_process.exec", "sink", "process-exec", ", args: [0]")]
        got = scan_fixture("jargs", rows, both(src))
        self.assertEqual(got, [(f, line, api, "f") for f in ("a.js", "a.ts")
                               for line, api in ((4, "fs.readFileSync"), (5, "child_process.exec"))])

    def test_JS_T23_skip_literal_the_fixtures_cannot_render_is_refused(self):
        for value in ("[0, 1]", "[1]"):
            with self.subTest(value=value), tmpdir() as d:
                d = pathlib.Path(d)
                m = scratch_map(d, "jskip", [("path.join", "propagator", "concat", f", skip_literal: {value}")])
                with self.assertRaisesRegex(ValueError, "skip_literal"):
                    generate.build(m, d)
        with tmpdir() as d:     # a form with no call: nothing to skip
            d = pathlib.Path(d)
            m = scratch_map(d, "jskipr", [("http.IncomingMessage.headers", "source", "network", ", skip_literal: [0]")])
            with self.assertRaisesRegex(ValueError, "skip_literal"):
                generate.build(m, d)

    def test_JS_T23_skip_literal_on_a_typed_only_entry_is_refused_by_id(self):
        # slice 16 rework 1 (code review): a typed-only entry has no untyped
        # spelling to write the literal decoy on; synth raised IndexError
        with tmpdir() as d:
            d = pathlib.Path(d)
            m = scratch_map(d, "jskipt", [("globalThis.NodeModule.require", "sink", "code-eval",
                                           ", via: [typed], skip_literal: [0]")])
            with self.assertRaisesRegex(ValueError, r"globalThis\.NodeModule\.require: skip_literal"):
                generate.build(m, d)


def feasibility():
    """docs/plans/js-map/evidence/feasibility-js.py as a module"""
    spec = importlib.util.spec_from_file_location(
        "feasibility_js", ROOT / "docs/plans/js-map/evidence/feasibility-js.py")
    fz = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fz)
    return fz


class BracketAccess(unittest.TestCase):
    """C105: a member whose surface name is no identifier is written as bracket
    access on its decoded name (`$X[':authority']`, `$X[0]`), not `$X.%3Aauthority`,
    which the engine refuses (slice-9.md Limits 1)"""

    def test_JS_T89_bracket_access_decodes_utf8_and_refuses_c1_controls(self):
        # code review finding 1 at c8ce75a: C40's encodeKey (jsmap.js) writes a
        # name's UTF-8 bytes, so `%C3%A9t%C3%A9` is `été`; a C1 control (U+0085,
        # `%C2%85`) is a control character and gets no bracket form
        from lang import javascript as js
        self.assertEqual(js._access("%C3%A9t%C3%A9"), "['été']")
        self.assertEqual(js._access("a%C2%85b"), ".a%C2%85b")
        self.assertEqual(js._access("a%0Ab"), ".a%0Ab")
        self.assertEqual(js._event_key("event:%C3%A9t%C3%A9"), "été")

    @needs_engine
    def test_JS_T89_a_name_that_is_no_identifier_gets_bracket_access(self):
        src = ("import http2 from 'node:http2';\n"
               "function f(req, m: RegExpExecArray) {\n"
               "  const h = req.headers[':authority'];\n"
               "  const d = m[0];\n"
               "}\n")
        rows = [("http2.IncomingHttpHeaders.%3Aauthority", "source", "network"),
                ("globalThis.RegExpExecArray.0", "source", "network")]
        got = scan_fixture("jbracket", rows, {"a.ts": src})
        self.assertEqual(got, [("a.ts", 3, "http2.IncomingHttpHeaders.%3Aauthority", "f"),
                               ("a.ts", 4, "globalThis.RegExpExecArray.0", "f")])
        # and the generated fixtures pass the engine's harness; the http2 row only:
        # a typed-only globalThis id has no `ruleid:` line in its .js fixture,
        # which the harness fails whatever the member name (`RegExpExecArray.input`
        # too, measured), so its fixtures are no test of the bracket form
        with tmpdir() as d:
            d = pathlib.Path(d)
            passed, failed, untested = rule_tests(scratch_map(d, "jbrackett", rows[:1]), d)
        self.assertEqual((failed, untested), ([], []))

    def test_JS_T89_parsing_no_rule_is_refused(self):
        # code review finding 2 at c8ce75a: an engine parse of zero rules is no
        # parse (CLAUDE.md: a script that reports success on zero work)
        fz = feasibility()
        with tmpdir() as d:
            with self.assertRaisesRegex(fz.Refused, "no rule"):
                fz.engine_parse(types.SimpleNamespace(chunk=3000, scan_seconds=5400), [], pathlib.Path(d), None)

    @needs_engine
    def test_JS_T89_the_engine_refuses_no_rule_of_the_committed_surface(self):
        # feasibility-js.py's own every_id and engine_parse (C99 (4)): one rule
        # per surface id and variant, parsed against an empty target; 103
        # refused before C105
        fz = feasibility()
        idx = fz.SplitIndex(generate.load_surface(ROOT / SURFACE))
        idx.bind_entries([])
        _, _, _, defects, rules = fz.every_id(idx)
        self.assertEqual(len(rules), 24288)
        with tmpdir() as d:
            d = pathlib.Path(d)
            env = fz.Env(d)
            env.resolve_engine()
            refused = fz.engine_parse(types.SimpleNamespace(chunk=3000, scan_seconds=5400), rules, d, env)
        self.assertEqual(defects, [])
        self.assertEqual(len(refused), 0, sorted(refused.items())[:10])


class FixtureSplit(unittest.TestCase):
    """C126 (3), C128 (5), slice-15.md: the engine drops EVERY result of a file
    whose processed matches exceed its max_match_per_file (10,000), so one
    fixture file holding a whole role's entries failed every rule test once
    slice 15's code-execution entries reached 15,107 on poi-sink/01.js. The
    count follows the fixture's size, not the rule file's (slice-15.md
    Deviations), so a role's fixtures split into files of at most
    FIXTURE_ITEMS entries each."""

    def test_the_cap_is_a_fixed_entry_count_whatever_the_rule_file_size(self):
        from lang import javascript
        caps = {javascript.fixture_items(n) for n in (1, 114, 24147, 10**6)}
        self.assertEqual(caps, {javascript.FIXTURE_ITEMS})
        self.assertGreaterEqual(javascript.FIXTURE_ITEMS, 1)
        # at most 10: at 10 the largest fixture file measured 1,866 processed
        # matches (poi-sink/03.js, slice-15.md Rework 1) against the engine's
        # 10,000 cap; at 20 one reached 6,177, and a whole role 15,107
        self.assertLessEqual(javascript.FIXTURE_ITEMS, 10)

    @needs_engine
    def test_a_role_with_more_entries_than_the_cap_splits_and_every_file_passes(self):
        from unittest import mock
        from lang import javascript
        rows = [("vm.runInContext", "sink", "code-eval"), ("vm.runInNewContext", "sink", "code-eval"),
                ("vm.runInThisContext", "sink", "code-eval")]
        with tmpdir() as d, mock.patch.object(javascript, "FIXTURE_ITEMS", 2):
            d = pathlib.Path(d)
            passed, failed, untested = rule_tests(scratch_map(d, "jsplit", rows), d)
            names = sorted(p.name for p in (d / "tests" / "jsplit" / "generated" / "poi-sink").iterdir())
        self.assertEqual(names, ["01.js", "01.ts", "02.js", "02.ts"])
        self.assertEqual((passed, failed, untested), (4, [], []))

    @needs_engine
    def test_a_typed_only_entry_beside_another_passes_in_both_extensions(self):
        # slice 15's `ExecException.stdout` (via: [typed]) has no JS form, so the
        # .js fixture held its `ok:` lines and no `ruleid:`, which the engine's
        # test harness refuses ("rule id mismatch"). Alone in a role it would
        # leave the .js file with no test at all, so it is tested as slice 15
        # meets it: beside another entry of the role
        with tmpdir() as d:
            d = pathlib.Path(d)
            passed, failed, untested = rule_tests(scratch_map(
                d, "jtyped", [("child_process.ExecException.stdout", "source", "ipc", ", via: [typed]"),
                              ("child_process.ChildProcess.stdout", "source", "ipc", ", via: [ctor, typed]")]), d)
            ts = (d / "tests" / "jtyped" / "generated" / "poi-source" / "01.ts").read_text()
        self.assertIn("// ruleid: poi-javascript-source-ipc--child__process-ExecException-stdout", ts)
        self.assertIn("// ok: poi-javascript-source-ipc--child__process-ExecException-stdout", ts)
        self.assertEqual((passed, [f[:120] for f in failed], untested), (2, [], []))


class EngineNameResolution(unittest.TestCase):
    """C126 (3), slice-16.md Deviations: the engine resolves a name bound from
    a module to that module's dotted path, so a rule matches fixture lines the
    generator did not annotate, and the rule test fails ("incorrect lines" or
    "rule id mismatch"). Each test generates a scratch map of slice 16's
    entries and runs the engine's test harness on every fixture."""

    @needs_engine
    def test_a_property_destructured_from_its_module_is_a_read_on_that_line(self):
        # `const { env: _d } = require('node:process')` reads process.env: the
        # rule's inline spelling `require($S).env` matches the destructuring
        # (measured on slice 16's poi-source/03.js: argv, argv0, env)
        with tmpdir() as d:
            d = pathlib.Path(d)
            passed, failed, untested = rule_tests(scratch_map(
                d, "jdestrread", [("globalThis.NodeJS.Process.env", "source", "env", ", via: [var, typed]"),
                                  ("globalThis.NodeJS.Process.stdout", "sink", "log-write", ", via: [var, typed]")]), d)
        self.assertEqual((passed, [f[:300] for f in failed], untested), (4, [], []))

    def test_the_destructuring_line_is_predicted_without_a_named_import(self):
        # rework 1 (code review): in a generated file the named-import
        # prediction also covers `{ env: _d }`, so this asks name_hits with only
        # a namespace import of process. Expected values from an engine probe of
        # the generated Process.env rule (slice-16.md Rework 1): lines 1 and 2
        # are points, the destructuring from os is not
        from common import load_surface
        from lang import javascript
        idx = javascript.Index(load_surface(SURFACE))
        sym = idx.surface["globalThis.NodeJS.Process.env"]
        idx.bind_entries([{"api": sym.id, "role": "source", "facet": "env", "via": ["var", "typed"]}])
        by = javascript.by_name([("r", sym, {"role": "source", "facet": "env"}, ("var", "typed"))])
        imports = {("m", "process")}

        def hits(body, line):
            return javascript.name_hits(by, None, imports, [(b, set(), False) for b in body], line, idx, False)

        line = "const { env: _d } = require('node:process');"
        self.assertEqual(hits([line], line), {sym.id})
        cm, line = "const _cm = require('process');", "let { env: _e } = _cm;"
        self.assertEqual(hits([cm, line], line), {sym.id})
        line = "const { env: _d } = require('node:os');"
        self.assertEqual(hits([line], line), set())

    def test_two_entries_sharing_a_module_spelling_predict_each_others_module_lines(self):
        # slice 23: console.log (the node26 module's own id) and globalThis.Console.log
        # (aliases=console.log) are both spelt `console.log` through the module, so the
        # engine reports both rules on each module line either entry's fixture writes:
        # the default import, the require binding and the inline require, not only the
        # namespace import (measured: slice 23's poi-sink/03.js and 28.js, `incorrect
        # lines` on exactly those three lines of each body)
        from common import load_surface
        from lang import javascript
        idx = javascript.Index(load_surface(SURFACE))
        apis = ("console.log", "globalThis.Console.log")
        idx.bind_entries([{"api": a, "role": "sink", "facet": "log-write"} for a in apis])
        by = javascript.by_name([("r", idx.surface[a], {"role": "sink", "facet": "log-write"}, javascript.VIA)
                                 for a in apis])
        imports = {("m", "console")}

        def hits(body, line):
            return javascript.name_hits(by, None, imports, [(b, set(), False) for b in body], line, idx, False)

        cj = "const _cj = require('console');"
        for body, line in (([], "ns_console.log(_x);"), ([], "def_console.log(_x);"),
                           ([cj], "_cj.log(_x);"), ([], "require('console').log(_x);")):
            with self.subTest(line):
                self.assertEqual(hits(body + [line], line), set(apis))
        # a require binding of another module is not the console module
        self.assertEqual(hits(["const _cj = require('os');", "_cj.log(_x);"], "_cj.log(_x);"), set())

    @needs_engine
    def test_a_member_of_the_module_object_reaches_every_value_typed_as_it(self):
        # rework 1 (label review): `require.main`, `process.mainModule` and
        # `module.parent` hold a globalThis.module (the surface's type= rows),
        # and the first version reached only `module.require(...)`; the engine
        # probe gave 0 points on the other three receivers
        src = ("function g(name, p) {\n"
               "  module.require(name);\n"
               "  require.main.require(name);\n"
               "  process.mainModule.require(name);\n"
               "  module.parent.require(name);\n"
               "  require.main.paths.push(p);\n"
               "  require.main.require('fixed');\n"
               "}\n")
        rows = [("globalThis.module.require", "sink", "code-eval", ", args: [0], skip_literal: [0]"),
                ("globalThis.module.paths", "sink", "code-eval")]
        got = scan_fixture("jmodrecv", rows, both(src))
        self.assertEqual(got, [(f, line, api, "g") for f in ("a.js", "a.ts")
                               for line, api in ((2, "globalThis.module.require"), (3, "globalThis.module.require"),
                                                 (4, "globalThis.module.require"), (5, "globalThis.module.require"),
                                                 (6, "globalThis.module.paths"))])

    @needs_engine
    def test_a_bare_global_call_under_a_named_import_of_its_name_is_the_module_export(self):
        # slice 21: a fixture file holding querystring.unescape's named-import
        # line has `import { unescape } from 'querystring'` at the top, so the
        # bare `unescape(_x)` written for globalThis.unescape is that import, and
        # the engine reports querystring.unescape's rule on it (measured on
        # slice 21's poi-propagator/02.js: `incorrect lines: [122]`)
        with tmpdir() as d:
            d = pathlib.Path(d)
            passed, failed, untested = rule_tests(scratch_map(
                d, "jnamedglobal", [("globalThis.unescape", "propagator", "copy", ", args: [0]"),
                                    ("querystring.unescape", "propagator", "copy", ", args: [0]")]), d)
        self.assertEqual((passed, [f[:300] for f in failed], untested), (2, [], []))

    @needs_engine
    def test_a_global_member_rule_matches_its_namesake_module_bindings(self):
        # the pattern `module.paths` (the CommonJS module object) also matches
        # `ns_module.paths` and `_cj.paths` with `_cj = require('module')`, and
        # `console.log` matches `log(_x)` under `import { log } from 'console'`:
        # the engine resolves a namespace import, a require binding and a named
        # import of a module to its dotted name, and a pattern's bare head names
        # the module (measured on slice 16's poi-sink/06, 07 and 11; a default
        # import, an inline require and `import { log as … }` do not match)
        with tmpdir() as d:
            d = pathlib.Path(d)
            passed, failed, untested = rule_tests(scratch_map(
                d, "jnamesake", [("globalThis.module.paths", "sink", "code-eval"),
                                 ("module.Module.paths", "sink", "code-eval", ", via: [ctor, typed]"),
                                 ("globalThis.console.log", "sink", "log-write"),
                                 ("globalThis.Console.log", "sink", "log-write")]), d)
        self.assertEqual((passed, [f[:300] for f in failed], untested), (2, [], []))


# ── express-map slice 3: the Express forms (C13, C25, C31, C33, C35, C37, C42) ──
EXPRESS_FIXTURES = ROOT / "tests" / "tools" / "fixtures" / "express-map"
EXPRESS_MAP = EXPRESS_FIXTURES / "generate" / "javascript-ext-express.yaml"


def scan_express(names):
    """generate the fixture Express map and scan the hand fixtures `names`
    (under tests/tools/fixtures/express-map/src/) with its rules -> [(file name,
    line, api)], sorted"""
    with tmpdir() as d:
        d = pathlib.Path(d)
        stem = generate.build(EXPRESS_MAP, d)
        return [(f, line, api) for f, line, api, _ in
                scan(d / "rules" / stem, [EXPRESS_FIXTURES / "src" / n for n in names])]


class ExpressUnclaimed(unittest.TestCase):
    """C33, C43: a route call on an unannotated parameter is unclaimed, and no
    Express id gets the Node import form (a member by name in a file importing
    the module)"""

    @needs_engine
    def test_EX_E18_no_point_on_an_unclaimed_receiver(self):
        self.assertEqual(scan_express(["unclaimed.js", "unclaimed.ts"]), [])



class ExpressModuleAndMakers(unittest.TestCase):
    """C35, C42: calls and reads on the express module, and members of values
    its makers return: `express()` (an Express app), `express.Router()` and a
    named `Router()` (a Router)"""

    @needs_engine
    def test_EX_E21_module_calls_and_members_of_made_apps_and_routers(self):
        expected = [(7, "express.json"), (8, "express.static"), (9, "express.Application.get"),
                    (10, "express.Router"), (11, "express.IRouter.get"),
                    (12, "express.IRouter.get"), (12, "express.Router"),
                    (13, "express.json"), (14, "express.Application.get"), (18, "express.Router")]
        self.assertEqual(scan_express(["modules.js", "modules.ts"]),
                         [(f, line, api) for f in ("modules.js", "modules.ts") for line, api in expected])


class ExpressTyped(unittest.TestCase):
    """C31, C35, C37: a parameter annotated with an Express type, through either
    Express module: named, renamed, type-only, default or namespace qualified,
    generic, or one member of a two-member intersection (Least confident 3)"""

    @needs_engine
    def test_EX_E19_points_on_each_member_use_of_an_annotated_parameter(self):
        b, h, j = "express.Request.body", "express.Request.headers", "express.Response.json"
        expected = [("typed-only.ts", 6, b), ("typed-only.ts", 6, j), ("typed-only.ts", 9, j),
                    ("typed.ts", 8, b), ("typed.ts", 8, j), ("typed.ts", 11, h), ("typed.ts", 11, h),
                    ("typed.ts", 11, j), ("typed.ts", 14, b), ("typed.ts", 14, j), ("typed.ts", 17, b),
                    ("typed.ts", 17, j), ("typed.ts", 20, b), ("typed.ts", 21, j)]
        self.assertEqual(scan_express(["typed-only.ts", "typed.ts"]), expected)


class ExpressOptionalChain(unittest.TestCase):
    """C31: `req?.headers` takes its receiver's shape (probe-1 G6: the plain
    typed form misses it)"""

    @needs_engine
    def test_EX_E22_an_optional_chain_read_on_a_typed_receiver_is_a_point(self):
        b, h = "express.Request.body", "express.Request.headers"
        self.assertEqual(scan_express(["optional.ts"]),
                         [("optional.ts", 5, h), ("optional.ts", 5, h), ("optional.ts", 6, b),
                          ("optional.ts", 7, b), ("optional.ts", 8, h), ("optional.ts", 8, h)])


class ExpressHandlers(unittest.TestCase):
    """C13, C25, C33: a parameter of a function written inline in a route call
    on a claimed receiver (a maker's value, a typed router, `.route(…)` on
    one), at the callback position and arity of the callable's `callback=`
    row; fewer parameters take the next arity's leading types"""

    @needs_engine
    def test_EX_E17_request_and_response_members_in_handlers_on_claimed_receivers(self):
        b, h, j = "express.Request.body", "express.Request.headers", "express.Response.json"
        ag, rg, rtg, rt = ("express.Application.get", "express.IRouter.get", "express.IRoute.get",
                           "express.Router")
        # every point of the files, the route calls' own included (each read by hand)
        common = [(5, rg), (5, b), (5, rt), (7, rtg), (8, h), (8, h), (8, j), (10, b), (10, j),
                  (11, ag), (11, b), (12, b), (13, ag), (13, b), (14, ag), (14, h), (14, h), (14, j),
                  (15, b), (15, j), (17, rg), (17, rt)]
        got = scan_express(["handlers.js", "handlers.ts"])
        self.assertEqual(got, sorted([("handlers.js", line, api) for line, api in common]
                                     + [("handlers.ts", line, api) for line, api in common + [(6, j)]]))

    @needs_engine
    def test_EX_E17_a_router_takes_no_handler_at_a_position_only_another_owner_has(self):
        # line 17: IRoute's `get` takes a handler at position 0 (`0+`), IRouter's
        # at 1 (`1+`); a Router is no IRoute, so no point on `req.body`
        got = [r for r in scan_express(["handlers.js", "handlers.ts"]) if r[1] == 17]
        self.assertEqual(got, [(f, 17, a) for f in ("handlers.js", "handlers.ts")
                               for a in ("express.IRouter.get", "express.Router")])


class ExpressChains(unittest.TestCase):
    """C30, C33: a member called on the result of a method returning a claimed
    response (`res.status(200).json(x)`), with an inline, typed or
    intersection head; the plain forms miss the chain (probe-1 A8)"""

    @needs_engine
    def test_EX_E20_a_json_point_on_each_chain_with_a_claimed_head(self):
        j, ag, rtg, rt = "express.Response.json", "express.Application.get", "express.IRoute.get", "express.Router"
        # every point of the files, the route calls' own included (each read by hand)
        js = [(4, ag), (4, j), (11, rt), (12, j), (13, rtg), (13, j)]
        ts = js[:2] + [(5, j), (6, j), (7, j), (9, j)] + js[2:] + [(14, j)]
        self.assertEqual(scan_express(["chain.js", "chain.ts"]),
                         [("chain.js", line, api) for line, api in js] + [("chain.ts", line, api) for line, api in ts])

if __name__ == "__main__":
    unittest.main()
