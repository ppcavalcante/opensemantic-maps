"""
JavaScript/TypeScript (js-map 03 "build/lang/javascript.py"): the surface
reader parts build/surface_javascript.py uses (slice 2, C90 (3)), the surface
index, `check_entries` for validate.py (C34 (2)) and the pattern shapes behind
generate.py's per-language contract (slice 5).

Every shape was measured on the pinned engine (js-map evidence/probe-1.md and
slice-5.md "Shapes measured"). One map serves both languages: every rule lists
`languages: [typescript, javascript]` (C3). Import guards are `pattern-inside`,
so a point is reported at the use line (C36 (1)); a guard's module string is
bound as `$S` and checked by a regex that takes the bare and the `node:`
spelling (the scheme-only modules: `node:` only). For an id `<module>.<path>`:

  module spelling   import { head } / import { head as $F } from M; head.rest
  (M not            const/let/var { head: $F } = require(M) or = $M (a binding
  globalThis)       of M, as below); $F.rest
                    const/let/var $F = require(M).head or = $M.head, the member
                    alias, when the id's uses are calls or `new` (C99 (3)(g))
                    import * as $M / import $M from M, $M = require(M); $M.path
                    ($M alone for M's `export =` value, EXPORT_EQUALS, C99 (3)(f))
                    require(M).path (not under `new`)
  globalThis        path and globalThis.path, with no import
  global=G          G and globalThis.G (C73)
  aliases=A,...     each alias A through its own module's spellings (C73)

  function, method  E(...), plus new E(...) when `constructible`
  class             new E(...), plus E(...) when `callable`
  variable,         E(...) when `callable`, new E(...) when `constructible`,
  property          else the read E (an assignment target only in a WRITE role)
  interface         only what its flags give (C79)
  event             E.$ON("key", ...), $ON one of EMITTER (C32)

A member O.m (method, property, event) is reached through:
  static            each spelling of its owner O when O is a value (`JSON.parse`,
                    `Buffer.compare`; a module-object member through the module)
  import (C33)      $X.m in a file importing a module that produces a receiver
                    of O.m: the receivers' modules, and the modules whose
                    functions or methods return one (`returns=`) or whose
                    properties hold one (`type=`); globalThis is never a guard
  typed (TS only)   ($X: T).m with T naming a receiver through its module:
                    $TQ.P with $TQ an import of the module, P under
                    `import { P }`, $TY under `import { P as $TY }`; a
                    globalThis type (or a global= name) bare, only when no
                    other module's row has the name
  var               a global value holding a receiver, or a chain of typed
                    properties from one (`process.stdin.on('data', ...)`), or
                    `import.meta` (HELD, C99 (3)(i))
  ctor              a receiver the file makes in one expression (Index.makers:
                    a module's class or function, by name through the module
                    binding, bare under its own import or require from the
                    module, or on an inline require; a global's by name), bound
                    (`$V = make(...)`, then $V.m, until $V is assigned again) or
                    chained (make(...).m), directly or through a property
                    that holds one (`$V.signal.m`; C99 (3)(h), (j), (k))
The receivers of O.m are O and each subtype S of O with no entry X.m on the way
from S up to O (C34 (3)). A static-mixed member (C72) gets both the static and
the instance forms, as every member of a value owner does.

An Express id (express-map, module `express`; guards also take
`express-serve-static-core`, C37) has the module spellings above and none of the
import, var, handed or property-hop forms. An Express member O.m is reached on
a claimed head (express_heads, slice-3.md): a parameter annotated with a
receiver type (also in a two-member intersection, and `?.` for a read); a value
an Express maker made (`express()`, `express.Router()`, a named `Router()`); a
parameter of a function written inline in a route call on a claimed receiver,
at the position and arity of the callable's `callback=` row; and each of these
through one call of a method returning a receiver (`res.status(200).json(x)`,
`app.route('/x').get(h)`).
"""
import collections, json, re, urllib.parse

from common import excluded_by, labels_of, parse_callback, rule_id_part, surface_header  # noqa: F401 (rule_id_part: php-map C50)

# typed: TS receivers whose written type names a receiver class; import: a
# member by name in a file importing a module that produces its class (C33);
# var: a member through a global value's typed property (`process.stdin`);
# ctor: a member on a value the file makes in one expression, bound to a name
# or chained (`const w = fs.createWriteStream(p); w.once('close', f)`, C99 (3)(h),
# (j), (k)), the schema's `ctor` ("values returned by functions yielding T")
VIA = ("typed", "import", "var", "ctor")
VIA_ENUM = VIA

KINDS = ("function", "class", "interface", "method", "property", "variable", "event")

# the flag a kind implies, never written beside it on one line (js-map C87 N2); a
# row whose kind changed across lines writes the union of every line's flags,
# these included (C77)
IMPLIED = {"class": "constructible", "function": "callable", "method": "callable"}

# detail fields in output order: `key=a,b` values, then bare flags (C33, C67, C72, C73, C34 (2));
# the Express surface adds `callback=` (express-map C25, C62: its value reaches
# common.parse_callback as ",".join(values["callback"])) and `source=supplement` (C53)
VALUES = ("removed", "bases", "returns", "type", "callback", "source")
FLAGS = ("callable", "constructible", "static-mixed")
SPELLINGS = ("global", "aliases")
TAIL_FLAGS = ("inherited", "deprecated")


def parse_detail(detail):
    """`bases=a,b;callable;…` -> ({key: [value, …]}, {flag}); `-` is empty.
    ValueError on an unknown field, a repeated key or an empty value."""
    values, flags = {}, set()
    if detail == "-":
        return values, flags
    for part in detail.split(";"):
        key, eq, value = part.partition("=")
        if eq and key in VALUES + SPELLINGS and value and key not in values:
            values[key] = value.split(",")
        elif not eq and key in FLAGS + TAIL_FLAGS and key not in flags:
            flags.add(key)
        else:
            raise ValueError(f"unknown detail field {part!r}")
    return values, flags


def format_detail(values, flags):
    """the inverse of parse_detail, fields in their fixed order"""
    parts = [f"{k}={','.join(values[k])}" for k in VALUES if values.get(k)]
    parts += [f for f in FLAGS if f in flags]
    parts += [f"{k}={','.join(values[k])}" for k in SPELLINGS if values.get(k)]
    parts += [f for f in TAIL_FLAGS if f in flags]
    return ";".join(parts) or "-"


# ── generator values ─────────────────────────────────────────────────────────

EXT = "js"                             # the first fixture extension
EXTS = ("js", "ts")                    # every generated fixture is written once per extension (C41)
# The fixture split (C126 (3), C128 (5), slice-15.md). The engine drops every
# result of a file whose processed matches exceed max_match_per_file (10,000):
# slice 15's poi-sink/01.js reached 15,107, about 14 per fixture function,
# and failed every rule test. The count follows the fixture's size, not the
# rule file's (sink/02.js, 42 functions, 692 against the same rule file, 24,147
# lines in slice 15's first draft, measured 2026-10-15), so a role's fixtures
# split into files of at most this many entries.
# At 20 the four sink files measured 1,520, 420, 2,249 and 6,177: the count
# follows which entries meet in a file, so 10 keeps a wide margin: the largest
# file measured 1,866 at 10 (poi-sink/03.js, slice 15 Rework 1).
FIXTURE_ITEMS = 10


def fixture_items(rule_lines):
    """the most entries one fixture file of a role holds (generate.py's optional
    split hook): FIXTURE_ITEMS, whatever the role's rule file size"""
    return max(1, FIXTURE_ITEMS)
LANGUAGES = ["typescript", "javascript"]   # a list: PyYAML cannot dump a tuple (C3)
# the Node surface: the base of a JS map whose surface is another (the Express map's,
# express-map C11, C45); validate.py checks such a map against it, and Index sees both
BASE_SURFACE = "coverage/javascript-api-surface.txt"
WRITE_ROLES = ("config", "sink")       # a variable or property in these roles: its writes too

GLOBAL = "globalThis"
MEMBER_KINDS = ("method", "property", "event")
EMITTER = ("on", "once", "addListener", "prependListener", "prependOnceListener")
# modules the typings declare only as `node:<m>` (tools/oracle/javascript's
# @types/node 22/24/26, slice-5.md): a bare spelling of these is another package
SCHEME_ONLY = frozenset({"ffi", "quic", "sea", "sqlite", "test", "test/reporters", "vfs"})
# The Express map's module (express-map C16: the fixed table, never path text) and the
# modules its guards accept (C37: `express-serve-static-core` declares the same types).
# These are npm packages, not built-ins: no `node:` spelling.
EXPRESS = "express"
EXPRESS_MODULES = ("express", "express-serve-static-core")
PACKAGES = frozenset(EXPRESS_MODULES)
RESERVED = frozenset("""break case catch class const continue debugger default delete do else enum
export extends false finally for function if import in instanceof new null return super switch this
throw true try typeof var void while with yield let static implements interface package private
protected public await""".split())
IDENT = re.compile(r"^[A-Za-z_$][A-Za-z0-9_$]*$")
# A class whose instances an object of another class hands out through a
# callback parameter or an event argument: {handed-out class: (holder class, ...)}.
# The surface records `returns=` and `type=` but no callback parameter types, so
# these edges are listed by hand from the typings (code review finding 2,
# slice-5.md Rework 2): http.Server's RequestListener and event map pass
# (request: IncomingMessage, response: ServerResponse) (@types/node 26.6.4
# http.d.ts:345-360, :369-370; 24.19.1 :385; 22.20.5 :350); http.ClientRequest's
# 'response', 'connect' and 'upgrade' pass an IncomingMessage (26.6.4
# http.d.ts:990-996; 24.19.1 :1182-1215; 22.20.5 :1116-1164), as do the
# callbacks of http.request/get (26.6.4 http.d.ts:2032-2036, :2098-2099) and of
# https.request/get, which return http.ClientRequest (26.6.4 https.d.ts:354-394).
HANDED_OUT = {
    "http.IncomingMessage": ("http.Server", "http.ClientRequest"),
    "http.ServerResponse": ("http.Server",),
    # a connection listener's socket (slice 18 rework 1, label review 1):
    # net.createServer(listener) and tls.createServer(options, listener)
    # (@types/node 26.6.4 net.d.ts, tls.d.ts)
    "net.Socket": ("net.Server",),
    "tls.TLSSocket": ("tls.Server",),
    # the http2 compatibility API (slice 19): http2.createServer(listener) and
    # createSecureServer(options, listener), and their request and
    # checkContinue events, pass (request: Http2ServerRequest, response:
    # Http2ServerResponse) (@types/node 26.6.4 http2.d.ts:1305-1318,
    # 2400-2446); Http2SecureServer extends tls.Server, not Http2Server
    "http2.Http2ServerRequest": ("http2.Http2Server", "http2.Http2SecureServer"),
    "http2.Http2ServerResponse": ("http2.Http2Server", "http2.Http2SecureServer"),
    # the http2 core API (slice 19): a server's or a server session's stream
    # event passes (stream: ServerHttp2Stream, headers, ...) (26.6.4
    # http2.d.ts:950-961, 1305-1318); no maker callback hands one out (the
    # servers' callback gets the compatibility pair), so its holders are ()
    # and only HANDED_EVENTS reaches it
    "http2.ServerHttp2Stream": (),
    # the same stream event's second argument, the request's headers object
    # (26.6.4 http2.d.ts:950-961, 1305-1318): its pseudo-header fields are the
    # inbound request (slice 19 rework 1, label review 1); no maker callback
    # hands one out
    "http2.IncomingHttpHeaders": (),
}
# handed-out classes whose holder's subtypes hand out something else through
# the same maker callback: http.createServer's listener gets a request, not
# the socket net.Server's listener gets, so the callback form takes the
# holder's own makers only (the event form still takes its subtypes: an http
# server's 'connection' event passes the socket)
HANDED_OWN = frozenset({"net.Socket", "tls.TLSSocket"})
# One handed-out class, two meanings (C95, C72): the handed and event forms of
# an IncomingMessage label carry it only from the holder whose parameter has
# that meaning, a server's request (http-request) or a client's response
# (network) (slice 18 rework 1, label review 2, C137); the typed and ctor
# forms keep both: {handed-out class: {facet: holder classes}}
HANDED_FACETS = {
    "http.IncomingMessage": {"http-request": ("http.Server",), "network": ("http.ClientRequest",)},
    # a server's stream is the inbound request (slice 19): Http2Stream's
    # two-meaning rows (event:data, event:trailers) reach it with http-request
    # only; a client's response stream is ClientHttp2Stream, never handed
    "http2.ServerHttp2Stream": {"http-request": ("http2.Http2Server", "http2.Http2SecureServer",
                                                 "http2.ServerHttp2Session"), "network": ()},
}
# The callback parameter a handed-out class arrives in, for the callback form of
# handed_receivers (C122, C128 (1)): the request listener's (request, response)
# and the response callback's (response) (the typings lines above)
HANDED_PARAM = {"http.IncomingMessage": 0, "http.ServerResponse": 1, "net.Socket": 0, "tls.TLSSocket": 0,
                "http2.Http2ServerRequest": 0, "http2.Http2ServerResponse": 1, "http2.ServerHttp2Stream": 0,
                "http2.IncomingHttpHeaders": 1}
# The listener events of a made holder that hand the same parameter, for the
# event form of handed_receivers (slice 18 rework 1, label review 1): a
# server's request-family events pass (request, response), its upgrade and
# connect (request, socket, head); a ClientRequest's response, upgrade and
# connect pass the response first (@types/node 26.6.4 http.d.ts:345-370,
# :990-996): {handed-out class: {holder class: events}}
HANDED_EVENTS = {
    "http.IncomingMessage": {"http.Server": ("checkContinue", "checkExpectation", "connect", "request", "upgrade"),
                             "http.ClientRequest": ("connect", "response", "upgrade")},
    "http.ServerResponse": {"http.Server": ("checkContinue", "checkExpectation", "request")},
    "net.Socket": {"net.Server": ("connection",)},
    "tls.TLSSocket": {"tls.Server": ("secureConnection",)},
    "http2.Http2ServerRequest": {"http2.Http2Server": ("checkContinue", "request"),
                                 "http2.Http2SecureServer": ("checkContinue", "request")},
    "http2.Http2ServerResponse": {"http2.Http2Server": ("checkContinue", "request"),
                                  "http2.Http2SecureServer": ("checkContinue", "request")},
    "http2.ServerHttp2Stream": {"http2.Http2Server": ("stream",), "http2.Http2SecureServer": ("stream",),
                                "http2.ServerHttp2Session": ("stream",)},
    "http2.IncomingHttpHeaders": {"http2.Http2Server": ("stream",), "http2.Http2SecureServer": ("stream",),
                                  "http2.ServerHttp2Session": ("stream",)},
}
# The subtypes of net.Socket that are terminal handles, not network
# connections: tty.ReadStream and tty.WriteStream, and below them the stdio
# types (globalThis.NodeJS.ReadStream, WriteStream: process.stdin, stdout,
# stderr). A member of net.Socket does not reach them, so `process.stdin`'s
# data event is not a socket's (slice 18 rework 1, code review 4)
SOCKET = "net.Socket"
TERMINALS = frozenset({"tty.ReadStream", "tty.WriteStream"})
# Entries whose import form (C33: the member on any receiver, in a file that
# imports a producer module) is not written: {id: the over-match it made}. The
# import guard cannot tell these members from a namesake every such file also
# meets, so their receivers come from the ctor, typed and var forms only, and
# these entries alone get the two forms that take over what the import form
# reached: a variable set from a cast (cast_receivers, under typed) and a
# handed-out callback parameter (handed_receivers, under ctor). Every other
# entry's shapes are unchanged, and with them slice 12's feasibility (C122,
# C128 (1)). Measured on the slice 13 regress (slice-13.md "Read while listing"):
NO_IMPORT_FORM = {
    # 46 points on pm2 and 62 on verdaccio, against 0 and 1 sites: stdio writes
    # (`process.stdout.write`, `std.write` over the stdio pair, pm2 lib/API.js:294,
    # :607, :608) and project objects (`this.context.stdout.write`, verdaccio
    # admin-cli) in files that import fs
    "fs.WriteStream.write": "stdio and project-object writes in files importing fs",
    # 6 on each corpus: a `fetch` Response's headers (pm2 CliAuth.js:230, :249,
    # :256) and verdaccio's own RequestOptions (packages/core/url/src/index.ts:125,
    # :126, :135) in files importing http or https
    "http.IncomingMessage.headers": "outbound fetch responses and project request options in files importing http",
}


def _via(sym, via):
    """the forms an entry's rule and fixtures use: its `via`, less the import
    form for an entry of NO_IMPORT_FORM. An Express id (express-map C31, C33,
    C43) takes no import and no var form: a member by name in a file importing
    express is the unclaimed `untyped-receiver` shape, and no global holds an
    Express value"""
    if sym.pkg == EXPRESS:
        return tuple(v for v in via if v not in ("import", "var"))
    return tuple(v for v in via if not (v == "import" and sym.id in NO_IMPORT_FORM))


# Language expressions that hold a value of a surface type with no import and no
# surface row of their own: `import.meta` is an ImportMeta (TypeScript's
# lib.es5.d.ts:629 `interface ImportMeta`, which @types/node 26.6.4
# web-globals/importmeta.d.ts:6 extends with dirname, filename, url, resolve).
# The var form reaches its members as it reaches `process.stdin`'s (C99 (3)(i)).
HELD = {"globalThis.ImportMeta": ("import.meta",)}

# The value a module's `export =` names, which its default import and a
# `require` of the module bind (C99 (3)(f)): `import assert from 'node:assert';
# assert(x)`. The surface marks no `export =`, so they are listed by hand from
# the typings, the same in @types/node 22.20.5, 24.19.1 and 26.6.4 (26.6.4:
# assert.d.ts:1072, assert/strict.d.ts:63, events.d.ts:1003, module.d.ts:721,
# stream.d.ts:1801, test.d.ts:2557). The other `export =` modules (path,
# console, cluster, process, constants, path/posix, path/win32) export an
# object whose members are reached through the module object already.
EXPORT_EQUALS = {
    "assert": "assert.assert", "assert/strict": "assert/strict.strict", "events": "events.EventEmitter",
    "module": "module.Module", "stream": "stream.Stream", "test": "test.test",
}

# The Express makers (express-map C35, C42), listed by hand from the typings as
# EXPORT_EQUALS is: the module's `export =` function `e(): core.Express`
# (@types/express 4.17.25 index.d.ts:19, :128; 5.0.6 :18, :122), which has no
# surface row, and `Router(options?): core.Router` (4.17.25 :63; 5.0.6 :57),
# whose row is also its own type (C28): {made type: (Index.makers kind, module,
# name)}. Kind `mcall` is a call of the module object itself.
EXPRESS_MAKERS = {"express.Express": ("mcall", EXPRESS, ""), "express.Router": ("call", EXPRESS, "Router")}


def _mangle(module):
    return re.sub(r"[^A-Za-z0-9_]", "_", module)


def _quoted(module, node):
    """the fixture's module string: `node:` when asked for or scheme-only; a
    package (PACKAGES) never"""
    if module in PACKAGES:
        return f"'{module}'"
    return f"'node:{module}'" if node or module in SCHEME_ONLY else f"'{module}'"


def module_regex(modules, expand=True):
    """the `$S` regex for an import of any of `modules` (bare or `node:`; the
    scheme-only ones `node:` only; a package bare only). An ES import binds $S
    unquoted, a require quoted (slice-5.md). With `expand`, the Express module
    stands for both Express modules (C37); a maker's guard does not expand:
    `express-serve-static-core` exports types only, no `express()` or
    `Router()` (slice-3.md rework 4)"""
    modules = set(modules)
    if expand and EXPRESS in modules:
        modules |= set(EXPRESS_MODULES)
    bare = sorted(m for m in modules if m not in SCHEME_ONLY and m not in PACKAGES)
    only = sorted(m for m in modules if m in SCHEME_ONLY)
    pkgs = sorted(m for m in modules if m in PACKAGES)
    alts = []
    if bare:
        alts.append("(?:node:)?(?:" + "|".join(re.escape(m) for m in bare) + ")")
    if only:
        alts.append("node:(?:" + "|".join(re.escape(m) for m in only) + ")")
    if pkgs:
        alts.append("(?:" + "|".join(re.escape(m) for m in pkgs) + ")")
    return "^['\"`]?(?:" + "|".join(alts) + ")['\"`]?$"


# ── the surface index the generator needs ────────────────────────────────────

Spelling = collections.namedtuple("Spelling", "form module path")
# form: global (path written bare), named, named-as, destr (from require(M)),
# destr-ns (from a binding of M, code review finding 3), ns, inline; module
# is the import's module (globalThis for `global`); path the dotted rest ("" is
# the module object itself)


class Index:
    """The class hierarchy of one surface (`bases=`), and for the generator its
    producers (`returns=`), holders (`type=`), spellings (`global=`, `aliases=`)
    and receivers (C33, C34 (3), C73). `surface` maps an id to anything with a
    `.detail` (a common.Sym, or one line's row); the generator parts need
    common.Sym values. With `base` (express-map: the Node surface of the Express
    map), the index is over both: `bases=` reach from one into the other."""

    def __init__(self, surface, base=None):
        surface = {**base, **surface} if base else surface
        self.surface = surface
        self.bases = {}
        for sid, sym in surface.items():
            values, _ = parse_detail(sym.detail)
            if "bases" in values:
                self.bases[sid] = tuple(values["bases"])
        self.entries = frozenset()
        self._gen = None
        self._subs, self._recv, self._chains = {}, {}, {}
        self._names = None
        self.skip_literal = {}

    def ancestors(self, sid):
        """sid, then every class or interface it extends or implements, nearest first"""
        out, queue = [], [sid]
        while queue:
            s = queue.pop(0)
            if s not in out:
                out.append(s)
                queue.extend(self.bases.get(s, ()))
        return out

    # the generator's indexes, built on first use (surface_javascript.py needs none)
    def _build(self):
        if self._gen is None:
            g = {"values": {}, "flags": {}, "children": collections.defaultdict(set),
                 "returners": collections.defaultdict(set), "holders": collections.defaultdict(set)}
            for sid, sym in self.surface.items():
                values, flags = parse_detail(sym.detail)
                g["values"][sid], g["flags"][sid] = values, flags
                for b in values.get("bases", ()):
                    g["children"][b].add(sid)
                if sym.kind in ("function", "method"):
                    for r in values.get("returns", ()):
                        g["returners"][r].add(sid)
                if sym.kind in ("property", "variable"):
                    for t in values.get("type", ()):
                        g["holders"][t].add(sid)
            self._gen = g
        return self._gen

    def bind_entries(self, entries):
        """the map's entries, which `receivers` stops at (C34 (3)); generate.py
        calls this once before any rule is built"""
        self.entries = frozenset(e["api"] for e in entries)
        self._recv, self._chains = {}, {}
        # C94: an entry's skip_literal, refused unless the fixtures can render it
        self.skip_literal = {}
        for e in entries:
            if "skip_literal" not in e:
                continue
            skip, api = tuple(sorted(e["skip_literal"])), e["api"]
            if skip != (0,):
                raise ValueError(f"{api}: skip_literal {list(skip)}: the fixtures can render a "
                                 "literal at position 0 only")
            if api in self.surface and not {f for f, _ in uses(self.surface[api], self, False)} & {"call", "new"}:
                raise ValueError(f"{api}: skip_literal on a {self.kind(api)} with no call or new form")
            if api in self.surface and not _fixture_exprs(self.surface[api], self, tuple(e.get("via", VIA))):
                # a typed-only entry: no untyped spelling to write the literal decoy on
                raise ValueError(f"{api}: skip_literal on an entry with no untyped form (via {list(e.get('via', VIA))})")
            self.skip_literal[api] = skip

    def kind(self, sid):
        return self.surface[sid].kind if sid in self.surface else None

    def callbacks(self):
        """[(callable id, [common.Run])] of every `callback=` row, sorted
        (express-map C25, C62; parsed by the one shared parser, C61 (c))"""
        if "_cbs" not in self.__dict__:
            self._cbs = [(sid, parse_callback(",".join(self.values(sid)["callback"])))
                         for sid in sorted(self.surface) if "callback" in self.values(sid)]
        return self._cbs

    def values(self, sid):
        return self._build()["values"].get(sid, {})

    def flags(self, sid):
        return self._build()["flags"].get(sid, set())

    def module_of(self, sid):
        return self.surface[sid].pkg

    def subtypes(self, t):
        """t and every class or interface below it (the reverse `bases=` closure), sorted"""
        if t not in self._subs:
            children = self._build()["children"]
            seen, todo = {t}, [t]
            while todo:
                for c in children[todo.pop()] - seen:
                    seen.add(c)
                    todo.append(c)
            self._subs[t] = sorted(seen)
        return self._subs[t]

    def receivers(self, t, m):
        """C34 (3): t, then each subtype s of t with no entry x.m on the way from
        s up to t (x below t, s at or below x), sorted. A socket's members stop
        at the terminal handles (TERMINALS): below net.Socket, tty's streams and
        the stdio types are no network connection (slice 18 rework 1, code
        review 4)"""
        if (t, m) not in self._recv:
            socket = SOCKET in self.ancestors(t) and not TERMINALS & set(self.ancestors(t))

            def reaches(s):
                if socket and TERMINALS & set(self.ancestors(s)):
                    return False
                return not any(x != t and f"{x}.{m}" in self.entries and t in self.ancestors(x)
                               for x in self.ancestors(s))
            self._recv[t, m] = [t] + [s for s in self.subtypes(t) if s != t and reaches(s)]
        return self._recv[t, m]

    def is_value(self, sid):
        """a module-level id code can write as an expression"""
        k = self.kind(sid)
        return k in ("function", "class", "variable") or (
            k == "interface" and bool(self.flags(sid) & {"callable", "constructible"}))

    def has_instances(self, t):
        """an owner whose members are reached on instances: a class or interface,
        or a variable merged with one (C67: `constructible` or `bases=`)"""
        k = self.kind(t)
        return k in ("class", "interface") or (
            k == "variable" and ("constructible" in self.flags(t) or "bases" in self.values(t)))

    def split_alias(self, alias):
        """'path.posix.join' -> ('path', 'posix.join'); 'path/posix.join' -> ('path/posix', 'join').
        No built-in module name holds a dot, so the module ends at the first one; a
        module the surface declares with no row of its own (`path/posix`) splits too."""
        module, _, path = alias.partition(".")
        return module, path

    def _alias_modules(self, sid):
        return {self.split_alias(a)[0] for a in self.values(sid).get("aliases", ())}

    def producers(self, t, m):
        """C33: the modules that produce a receiver of t.m: each receiver's module,
        and the module of each function or method returning one and of each
        property or variable holding one (with their alias modules), and the
        modules producing a class that hands one out (HANDED_OUT: https's server
        and requests give http.IncomingMessage); never globalThis, which no
        file imports"""
        mods = set()
        for r in self.receivers(t, m):
            mods |= self._made_by(r)
            for holder in HANDED_OUT.get(r, ()):
                for s in ([holder] if r in HANDED_OWN else self.subtypes(holder)):
                    mods |= self._made_by(s)
        mods.discard(GLOBAL)
        return sorted(mods)

    def _made_by(self, r):
        """r's module and the modules of what returns or holds an r (with alias modules)"""
        g = self._build()
        mods = set()
        if r in self.surface:
            mods.add(self.module_of(r))
            mods |= self._alias_modules(r)
        for f in g["returners"][r] | g["holders"][r]:
            mods.add(self.module_of(f))
            mods |= self._alias_modules(f)
        return mods

    def typed_names(self, t, m):
        """the (module, path) a TS annotation names a receiver of t.m by, sorted.
        A module's class is named through that module only (`fs.WriteStream`
        under an import of fs, never `tty.WriteStream`). A globalThis type, and
        the global= name of a module's class, are written with no import, so
        they are kept only when no other module's row has that name (code
        review finding 1: `WriteStream` is fs's, tty's and `NodeJS.`'s)."""
        out = set()
        for r in self.receivers(t, m):
            if r not in self.surface:
                continue
            path, mod = self.surface[r].name, self.module_of(r)
            if mod != GLOBAL:
                out.add((mod, path))
                out |= {(GLOBAL, g) for g in self.values(r).get("global", ()) if self._global_type_free(g, r)}
            elif self._global_type_free(path, r):
                out.add((GLOBAL, path))
        return sorted(out)

    def _global_type_free(self, name, r):
        """no row of a module other than globalThis is named `name`, except r
        and the rows whose global= name it is (the same object, C73)"""
        if self._names is None:
            self._names = collections.defaultdict(set)
            for sid, sym in self.surface.items():
                if sym.pkg != GLOBAL and sym.kind in ("class", "interface", "variable"):
                    self._names[sym.name].add(sid)
        return all(s == r or name in self.values(s).get("global", ()) for s in self._names.get(name, ()))

    def global_chains(self, types, depth=2):
        """the bare expressions that hold a value of one of `types` with no import:
        a global variable typed so (`process`), a language expression (HELD:
        `import.meta`), or a typed property of a global value or of such a
        holder (`process.stdin`), sorted"""
        key = (frozenset(types), depth)
        if key not in self._chains:
            holders = self._build()["holders"]
            out = set()
            for t in types:
                out |= set(HELD.get(t, ()))
                for h in holders[t]:
                    k, sym = self.kind(h), self.surface[h]
                    if k == "variable" and sym.pkg == GLOBAL:
                        out.add(sym.name)
                    elif k == "property" and depth > 1:
                        o, _, p = h.rpartition(".")
                        if o in self.surface and self.module_of(o) == GLOBAL and self.is_value(o):
                            out.add(f"{self.surface[o].name}.{p}")
                        out |= {f"{c}.{p}" for c in self.global_chains(self.subtypes(o), depth - 1)}
            self._chains[key] = sorted(out)
        return self._chains[key]

    def value_chains(self, t, m):
        """the bare expressions other than t's own spellings that hold the
        instance-less value t (global_chains over t.m's receivers: `require.main`,
        `process.mainModule`, `module.parent` for globalThis.module), sorted"""
        own = {sp.path for sp in self.value_spellings(t) if sp.form == "global"}
        return [c for c in self.global_chains(self.receivers(t, m)) if c not in own]

    def makers(self, types):
        """C99 (3)(h), (j), (k): the one-expression ways code makes a value of one
        of `types` -> {kind: {key: {name: id}}}, sorted on use:
          new      {module: {class name: id}}   new X(...) of a module's class
          call     {module: {name: id}}         a module's function, or a method
                                                of its module object (`cluster.fork`)
          gnew     {"": {name: id}}             new X(...) of a global value
          gcall    {"": {name: id}}             a global function
          static   {global owner: {name: id}}   a method of a global value
                                                (`Buffer.from`)
        from each type that is a constructible value (with its global= name and
        alias paths) and each function or method whose `returns=` names one. A
        method of a module's class is no maker: a static call of it needs its
        class written out, and an instance call needs a receiver first."""
        key = frozenset(types)
        cache = self.__dict__.setdefault("_makers", {})
        if key in cache:
            return cache[key]
        out = collections.defaultdict(lambda: collections.defaultdict(dict))

        def put(kind, owner, name, sid):
            if IDENT.match(name) and name not in RESERVED:
                out[kind][owner].setdefault(name, sid)

        def spelled(kind, sid):
            """sid's own name, its global= names and its alias paths"""
            mod, name = self.module_of(sid), self.surface[sid].name
            put(("g" + kind) if mod == GLOBAL else kind, "" if mod == GLOBAL else mod, name, sid)
            for g in self.values(sid).get("global", ()):
                put("g" + kind, "", g, sid)
            for a in self.values(sid).get("aliases", ()):
                m, path = self.split_alias(a)
                put(kind, m, path, sid)

        g = self._build()
        for r in sorted(types):
            if r in self.surface and self.is_value(r) and (self.kind(r) == "class" or "constructible" in self.flags(r)):
                spelled("new", r)
            for f in sorted(g["returners"][r]):
                k, sym = self.kind(f), self.surface[f]
                if k == "function":
                    spelled("call", f)
                elif k == "method":
                    o = self.owner(f)
                    if o == sym.pkg and o not in self.surface:
                        put("call", o, sym.member, f)
                    elif o in self.surface and self.module_of(o) == GLOBAL and self.is_value(o):
                        put("static", self.surface[o].name, sym.member, f)
            if r in EXPRESS_MAKERS and r in self.surface:
                kind, mod, name = EXPRESS_MAKERS[r]
                out[kind][mod].setdefault(name, r)
        cache[key] = {k: {o: dict(v) for o, v in d.items()} for k, d in out.items()}
        return cache[key]

    def hops(self, types):
        """the properties that hold a value of one of `types` on an object code
        makes in one expression: ({property name}, {owner and its subtypes}) for
        the bound forms `$V.signal.throwIfAborted()` (C99 (3)(h))"""
        holders = self._build()["holders"]
        props, owners = set(), set()
        for t in types:
            for h in holders[t]:
                if self.kind(h) == "property":
                    o, _, p = h.rpartition(".")
                    if o in self.surface and IDENT.match(p) and p not in RESERVED:
                        props.add(p)
                        owners |= set(self.subtypes(o))
        return props, owners

    def owner(self, sid):
        """the owner id of a member (`http.IncomingMessage`), or its module when the
        member hangs off the module object (`cluster.on`)"""
        return sid.rpartition(".")[0]

    # spellings (C73)
    def module_spellings(self, module, path):
        """the spellings of `module`'s export `path` ("" for the module object)"""
        if module == GLOBAL:
            return ([Spelling("global", GLOBAL, path)] if path else []) + [
                Spelling("global", GLOBAL, f"{GLOBAL}.{path}" if path else GLOBAL)]
        head = path.split(".")[0]
        out = []
        if path and IDENT.match(head) and head not in RESERVED:
            out += [Spelling(f, module, path) for f in ("named", "named-as", "destr", "destr-ns")]
        return out + [Spelling("ns", module, path), Spelling("inline", module, path)]

    def value_spellings(self, sid):
        """the spellings of a module-level id: its own, the module itself when the
        id is the module's `export =` value (EXPORT_EQUALS), its global= name and
        each alias"""
        module = self.module_of(sid)
        out = list(self.module_spellings(module, self.surface[sid].name))
        if EXPORT_EQUALS.get(module) == sid:
            out += self.module_spellings(module, "")
        for g in self.values(sid).get("global", ()):
            out += self.module_spellings(GLOBAL, g)
        for a in self.values(sid).get("aliases", ()):
            out += self.module_spellings(*self.split_alias(a))
        return _unique(out)

    def owner_spellings(self, sid):
        """the spellings of a member's owner written as a value, or of the module
        object a module-level member hangs off (`cluster.on`); [] when the owner
        is no value (an interface)"""
        o = self.owner(sid)
        if o not in self.surface and o == self.module_of(sid):
            return self.module_spellings(o, "")
        if o in self.surface and self.is_value(o):
            return self.value_spellings(o)
        return []

    def member_aliases(self, sid):
        """the spellings of each alias path of a member (`process.on`)"""
        return _unique([sp for a in self.values(sid).get("aliases", ())
                        for sp in self.module_spellings(*self.split_alias(a))])


def _join(head, path):
    """`head.path`, or `head` alone for the module object itself (path "": a
    member of a module object is `$M.fork`, never `$M..fork`, C99 (3)(e))"""
    return f"{head}.{path}" if path else head


def _unique(xs):
    seen, out = set(), []
    for x in xs:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out


# ── shapes ───────────────────────────────────────────────────────────────────

def _inside(text):
    return {"pattern-inside": f"{text}\n..."}


def _regex(modules, expand=True):
    return {"metavariable-regex": {"metavariable": "$S", "regex": module_regex(modules, expand)}}


def import_guard(modules):
    """C33: any import of one of `modules` earlier in the file or block: every ES
    form and every `require` (slice-5.md)"""
    return [{"pattern-either": [_inside("import $Q from $S;"), _inside("import * as $Q from $S;"),
                                _inside("import { $...Q } from $S;"), _inside("import $S;"),
                                _inside("$Q = require($S);"), _inside("require($S);")]},
            _regex(modules)]


def _names(mv, names):
    """`mv` bound to one of `names`"""
    return {"metavariable-regex": {"metavariable": mv,
                                   "regex": "^(?:" + "|".join(re.escape(n) for n in sorted(names)) + ")$"}}


def _bound_maker():
    """$PA, the local name, bound to the export $PN of the module $S: `import
    { $PN as $PA }`, `{ $PN }` or `{ $PN: $PA }` destructured from `require($S)`,
    or the member alias `$PA = require($S).$PN`; or those two from a module
    binding $M under _ns_guard (`const { $PN } = fs`, `var make = fs.$PN`; code
    review at d1cd5b8). Code review finding 1 at 11ee1b6: the bare maker is
    tied to its own binding, not to any import of the module in the file. A
    plain `import { $PN }` binds no $PA (measured): its branch is `$PN(...)`
    under `import { $PN } from $S;`."""
    forms = ["import { $PN as $PA } from $S;"]
    forms += [f"{kw} {{ $PN: $PA }} = require($S);" for kw in KEYWORDS]
    forms += [f"{kw} $PA = require($S).$PN;" for kw in KEYWORDS]
    bound = [f"{kw} {{ $PN: $PA }} = $M;" for kw in KEYWORDS]
    bound += [f"{kw} $PA = $M.$PN;" for kw in KEYWORDS]
    return {"pattern-either": [_inside(f) for f in forms]
            + [{"patterns": [_inside(f), _ns_guard()]} for f in bound]}


def producer_patterns(makers):
    """[(expression, [guard clauses])] that make a value in one expression, from
    Index.makers: a module's class or function by name through the module
    binding, bare under its own import or require from the module (_bound_maker),
    or on an inline require; a global's by name with no import. A name is matched
    against every maker's module of its kind (not paired):
    `$M.createWriteStream(...)` with $M bound to any producing module."""
    out = []
    for kind, new in (("new", "new "), ("call", "")):
        by = makers.get(kind, {})
        if by:
            mods, pn = sorted(by), _names("$PN", set().union(*by.values()))
            out += [(f"{new}$M.$PN(...)", [_ns_guard(), _regex(mods, expand=False), pn]),
                    (f"{new}$PN(...)", [_inside("import { $PN } from $S;"), _regex(mods, expand=False), pn]),
                    (f"{new}$PA(...)", [_bound_maker(), _regex(mods, expand=False), pn])]
            if not new:
                out.append(("require($S).$PN(...)", [_regex(mods, expand=False), pn]))
    for kind, new in (("gnew", "new "), ("gcall", "")):
        names = makers.get(kind, {}).get("", {})
        if names:
            out.append((f"{new}$PN(...)", [_names("$PN", names)]))
    for o, names in sorted(makers.get("static", {}).items()):
        out.append((f"{o}.$PN(...)", [_names("$PN", names)]))
    by = makers.get("mcall", {})
    if by:
        # the module object called (express-map C42: `express()` through a default
        # or namespace import or a require binding, or on an inline require)
        mods = sorted(by)
        out += [("$M(...)", [_ns_guard(), _regex(mods, expand=False)]), ("require($S)(...)", [_regex(mods, expand=False)])]
    return out


def producer_texts(makers):
    """[(fixture text, import needs)]: one maker of each kind of
    producer_patterns that a fixture writes (through `ns_<module>` or the global
    name; the bare and inline forms are checked by hand tests)"""
    out = []
    for kind, new in (("new", "new "), ("call", "")):
        by = makers.get(kind, {})
        if by:
            m = min(by)
            out.append((f"{new}ns_{_mangle(m)}.{min(by[m])}(_x)", {("m", m)}))
    for kind, new in (("gnew", "new "), ("gcall", "")):
        names = makers.get(kind, {}).get("", {})
        if names:
            out.append((f"{new}{min(names)}(_x)", set()))
    for o, names in sorted(makers.get("static", {}).items()):
        out.append((f"{o}.{min(names)}(_x)", set()))
    for m in sorted(makers.get("mcall", {}))[:1]:
        out.append((f"def_{_mangle(m)}(_x)", {("m", m)}))
    return out


def producer_regex(makers):
    """the regex of every fixture text producer_texts could write for `makers`
    (any maker of each kind, not only the one written), or None"""
    alts = []
    for kind, new in (("new", r"\bnew\s+"), ("call", r"(?<![\w$.])")):
        by = makers.get(kind, {})
        if by:
            alts.append(new + "ns_(?:" + "|".join(re.escape(_mangle(m)) for m in sorted(by)) + r")\.(?:"
                        + "|".join(re.escape(n) for n in sorted(set().union(*by.values()))) + r")\(")
    for kind, new in (("gnew", r"\bnew\s+"), ("gcall", r"(?<![\w$.])")):
        names = makers.get(kind, {}).get("", {})
        if names:
            alts.append(new + "(?:" + "|".join(re.escape(n) for n in sorted(names)) + r")\(")
    for o, names in sorted(makers.get("static", {}).items()):
        alts.append(r"(?<![\w$.])" + re.escape(o) + r"\.(?:" + "|".join(re.escape(n) for n in sorted(names)) + r")\(")
    by = makers.get("mcall", {})
    if by:
        alts.append(r"(?<![\w$.])def_(?:" + "|".join(re.escape(_mangle(m)) for m in sorted(by)) + r")\(")
    return "(?:" + "|".join(alts) + ")" if alts else None


def _bound(p, gp, v="$V"):
    """the bound ctor form's guard: $V made by `p` (under its guard `gp`), and
    not assigned anything else since (code review finding 2 at 11ee1b6). An
    assignment's sequence `$V = $VY; ...` reaches the use only when it is no
    making of $V: the engine compares a `pattern-not-inside` range by
    containment, so `$V = p; ... $V = $VY; ...` also took the uses before the
    reassignment (measured), and the maker is taken out of the assignments by
    an equal-range `pattern-not` instead"""
    return [_inside(f"{v} = {p};"),
            {"pattern-not-inside": {"patterns": [
                {"pattern": f"{v} = {v}Y;\n..."},
                {"pattern-not": {"patterns": [{"pattern": f"{v} = {p};\n..."}, *gp]}}]}}]


def ctor_receivers(idx, t, m):
    """[(chain, makers, extra guard)] of the ctor form of t.m: the receivers
    made directly, and those held in a property (`.$HP`) of an object made"""
    recv = idx.receivers(t, m)
    out = [("", idx.makers(recv), [])]
    # express-map C35: an Express member is claimed on a made value itself, not
    # through a property of one (`app.request.body` is the `other` shape)
    props, owners = idx.hops(recv) if idx.module_of(t) != EXPRESS else (set(), set())
    if props:
        out.append((".$HP", idx.makers(owners), [_names("$HP", props)]))
    return [(c, mk, g) for c, mk, g in out if mk], props


def handed_receivers(idx, t, m, facet=None):
    """[(receiver expression, [guard clauses])] of the receivers of t.m that a
    holder class hands out through a callback (HANDED_OUT, HANDED_PARAM): `$V`,
    the parameter of a function or arrow passed to one of the holder's makers
    (`http.createServer((req, res) => req.headers)`, `https.get(u, (res) => …)`).
    The engine matches an async function or arrow, a named function expression
    and a one-parameter arrow with no parentheses on these forms (measured); a
    destructured parameter (`({ headers }) => …`) is not reached"""
    out, seen = [], set()
    for r in idx.receivers(t, m):
        if r not in HANDED_OUT or (r, HANDED_OUT[r]) in seen:
            continue
        seen.add((r, HANDED_OUT[r]))
        params = ", ".join([f"$H{j}" for j in range(HANDED_PARAM[r])] + ["$V", "..."])
        allowed = HANDED_FACETS.get(r, {}).get(facet)
        roots = [h for h in HANDED_OUT[r] if allowed is None or h in allowed]
        holders = sorted({s for h in roots for s in ([h] if r in HANDED_OWN else idx.subtypes(h))})
        cbs = [f"function ({params}) {{ ... }}", f"({params}) => $CB"]
        for p, gp in producer_patterns(idx.makers(holders)):
            head = p[:-len("(...)")]
            out.append(("$V", [{"pattern-either": [{"pattern-inside": f"{head}(..., {cb}, ...)"} for cb in cbs]}, *gp]))
        # the event form: a listener of a made holder's event (`const s =
        # http.createServer(); s.on('request', (req, res) => …)`, or chained on
        # the maker), with $HS bound as the ctor form binds $V
        for holder, events in sorted(HANDED_EVENTS.get(r, {}).items()):
            if allowed is not None and holder not in allowed:
                continue
            hs = sorted(idx.subtypes(holder))
            for p, gp in producer_patterns(idx.makers(hs)):
                for recv, bound in (("$HS", _bound(p, gp, "$HS")), (p, [])):
                    ins = [{"pattern-inside": f"{recv}.$HE({json.dumps(e)}, {cb})"} for e in events for cb in cbs]
                    out.append(("$V", [{"pattern-either": ins}, *bound, *gp, _names("$HE", EMITTER)]))
    return out


def callback_pairs(run, types):
    """{(n, j): type}: a function literal of n parameters at `run`'s argument
    position has a value of `type`, one of `types`, at parameter j (express-map
    C25, C62). n runs
    from 1 to the run's largest arity; an n the row lists takes its types, any
    other n the leading types of the next larger arity the row lists (a function
    with fewer parameters fits a handler type: `(req) => …`, `param`'s
    `(req, res, next) => …`)"""
    out = {}
    for n in range(1, max(run.arities) + 1):
        larger = [a for a in sorted(run.arities) if a >= n]
        params = run.arities[larger[0]][:n]
        out.update({(n, j): t for j, t in enumerate(params) if t in types})
    return out


def _route_args(first, rest, n, j):
    """the argument list of a route call whose function literal of n parameters,
    at a run's position (`first`, a rest run from it when `rest`), has $V as
    parameter j. `function (…) { ... }` matches an
    arrow of either body, a function expression and an async one, with exactly
    n parameters (slice-3.md Least confident 3); `=> $CB` would match an arrow
    with an expression body only"""
    params = ", ".join("$V" if k == j else f"$H{k}" for k in range(n))
    cb = f"function ({params}) {{ ... }}"
    lead = [f"$A{i}" for i in range(first)]
    return ", ".join(lead + (["...", cb, "..."] if rest else [cb, "..."]))


def _express_types(idx, owners):
    """the Express types among `owners` and their subtypes, sorted"""
    return sorted({s for o in owners for s in idx.subtypes(o) if idx.module_of(s) == EXPRESS})


def route_receivers(idx, types, via, depth=1):
    """[(receiver expression on $RT or a chain, [guard clauses])] of a claimed value
    of one of `types` (express-map C33, C35, C42): a parameter annotated with one
    (named, renamed, default or namespace qualified, either Express module); a
    value an Express maker made, bound (`const app = express()`, until
    reassigned) or chained (`express.Router().get(…)`); and, `depth` times, a
    method of another type returning one, called on such a value
    (`app.route('/x')`: C33 names `.route(…)`; a method returning its own
    type, `app.set(…).get(…)`, is no route receiver)"""
    out = []
    if "typed" in via:
        for t in types:
            if idx.kind(t) in ("class", "interface") or "bases" in idx.values(t):
                out += [(f"($RT: {tt})", g) for tt, g in typed_types(idx.module_of(t), idx.surface[t].name)]
    if "ctor" in via:
        for p, gp in producer_patterns(idx.makers(types)):
            out += [("$RT", [*_bound(p, gp, "$RT"), *gp]), (p, gp)]
    if depth > 0:
        returners = idx._build()["returners"]
        by_owner = collections.defaultdict(set)
        for t in types:
            for r in returners[t]:
                o = idx.owner(r)
                if idx.kind(r) == "method" and o in idx.surface and idx.has_instances(o) and o not in types:
                    by_owner[o].add(idx.surface[r].member)
        for o, names in sorted(by_owner.items()):
            for e, g in route_receivers(idx, _express_types(idx, [o]), via, depth - 1):
                out.append((f"{e}.$RC(...)", [*g, _names("$RC", names)]))
    return out


def handler_groups(idx, types):
    """[(first, rest, {(n, j): parameter type}, {owner: {callable name}})]: the
    callables whose `callback=` rows hand a value of one of `types` to a
    function literal (express-map C13, C25), grouped by run position and
    (arity, parameter) pairs (callback_pairs), sorted"""
    recv = set(types)
    groups = {}
    for cid, runs in idx.callbacks():
        for run in runs:
            pairs = callback_pairs(run, recv)
            if pairs:
                g = groups.setdefault((run.first, run.rest, frozenset(pairs)), ({}, collections.defaultdict(set)))
                for pair, typ in pairs.items():
                    g[0].setdefault(pair, typ)
                g[1][idx.owner(cid)].add(idx.surface[cid].member)
    return [(first, rest, ptypes, dict(by_owner))
            for (first, rest, pairs), (ptypes, by_owner) in sorted(groups.items(), key=lambda kv: (kv[0][:2], sorted(kv[0][2])))]


def express_handler_receivers(idx, types, via):
    """[(receiver expression, [guard clauses])] of a value of one of `types`
    that a route call hands to a function written inline in it (express-map
    C13, C25, C33): `$V`, the parameter at a position the callable's `callback=`
    row types as one, of a literal at the row's argument position, in a call of
    the callable's name on a claimed receiver of its owner (route_receivers).
    A receiver claimed for several owners takes the names of all of them, and
    only theirs (a Router takes IRouter's `use`, not IRoute's `get`, at
    position 0)"""
    out = []
    for first, rest, ptypes, by_owner in handler_groups(idx, types):
        args = [_route_args(first, rest, n, j) for n, j in sorted(ptypes)]
        recvs = {}
        for o, names in sorted(by_owner.items()):
            for e, g in route_receivers(idx, _express_types(idx, [o]), via):
                recvs.setdefault(json.dumps([e, g], sort_keys=True), [e, g, set()])[2].update(names)
        for e, g, names in recvs.values():
            out.append(("$V", [{"pattern-either": [{"pattern-inside": f"{e}.$RM({a})"} for a in args]},
                               *g, _names("$RM", names)]))
    return out


def _typed_express(idx, types):
    """the types among `types` a TS annotation can name: a class or interface,
    or a row that is also its own type (`bases=`: `express.Router`, C28)"""
    return [t for t in sorted(types) if idx.kind(t) in ("class", "interface") or "bases" in idx.values(t)]


def express_heads(idx, types, via):
    """[(head kind, receiver expression, [guard clauses])] of a claimed value of
    one of `types` (express-map C30, C31, C33, C35, C42): `typed`, a parameter
    annotated with one through either Express module (named, renamed,
    type-only, default or namespace qualified, generic); `inter`, one member of
    a two-member intersection; `maker`, a value an Express maker made, bound or
    chained; `handler`, a parameter of a function written inline in a route
    call on a claimed receiver"""
    out = []
    if "typed" in via:
        for t in _typed_express(idx, types):
            mod, name = idx.module_of(t), idx.surface[t].name
            out += [("typed", e, g) for e, g in typed_receivers(mod, name)]
            out += [("inter", e, g) for e, g in intersection_receivers(mod, name)]
    if "ctor" in via:
        for p, gp in producer_patterns(idx.makers(types)):
            out += [("maker", "$V", [*_bound(p, gp), *gp]), ("maker", p, gp)]
        out += [("handler", e, g) for e, g in express_handler_receivers(idx, types, via)]
    return out


def chain_owners(idx, types):
    """[(owner, {method name})]: the methods of an Express owner that return a
    value of one of `types` (`returns=`), by owner, sorted: `res.status(…)`
    returns a Response (C30's chain), `router.route(…)` an IRoute"""
    returners = idx._build()["returners"]
    by_owner = collections.defaultdict(set)
    for t in types:
        for r in returners[t]:
            o = idx.owner(r)
            if idx.kind(r) == "method" and o in idx.surface and idx.has_instances(o):
                by_owner[o].add(idx.surface[r].member)
    return sorted(by_owner.items())


def express_member_branches(sym, idx, via, us, args):
    """the pattern-either branches of an Express member t.m (express-map C30,
    C31, C33, C35): one per claimed head (express_heads) of a receiver of t.m,
    or of an owner whose method returns one (chain_owners). A branch matches
    the member on the head itself, or on the result of one call of such a
    method on it (`res.status(200).json(x)`, `$CM`), and a property read on a
    plain typed head also through an optional chain (`req?.headers`)"""
    t, m = idx.owner(sym.id), sym.member
    recv = idx.receivers(t, m)
    heads = {}
    for kind, e, g in express_heads(idx, recv, via):
        heads.setdefault(json.dumps([e, g]), [kind, e, g, True, set()])[3] = True
    for o, names in chain_owners(idx, recv):
        for kind, e, g in express_heads(idx, _express_types(idx, [o]), via):
            heads.setdefault(json.dumps([e, g]), [kind, e, g, False, set()])[4].update(names)
    out = []
    for kind, e, g, direct, names in heads.values():
        for form, use in us:
            exprs = [(_member_expr(sym, e), [])] if direct else []
            if names:
                exprs.append((_member_expr(sym, f"{e}.$CM(...)"), [_names("$CM", names)]))
            optional = direct and kind == "typed" and sym.kind == "property" and form in ("read", "write")
            core = _express_core(sym, form, use, exprs, g, args, _optional(e, m) if optional else None)
            out.append(_branch(core, g))
    return out


def _express_core(sym, form, use, exprs, guard, args, optional):
    """_core over several (expression, extra clauses) alternatives of one head,
    plus an optional-chain read pattern"""
    alts = []
    for e, extra in exprs:
        main = {"pattern": use(e)}
        if args and form in ("call", "new"):
            main = {"patterns": [main, {"pattern-not": literal_call(e, form, args)}]}
        if form == "event":
            main = {"patterns": [main, _on()]}
        if extra:
            main = {"patterns": (main["patterns"] if "patterns" in main else [main]) + extra}
        alts.append(main)
    if optional:
        alts.append({"pattern": optional})
    main = alts[0] if len(alts) == 1 else {"pattern-either": alts}
    if form == "read" and sym.kind == "property":
        return not_assigned(sym.member, main, guard)
    return main


def _ns_guard():
    """$M bound to the module: a namespace or default import, or a require alias"""
    return {"pattern-either": [_inside("import * as $M from $S;"), _inside("import $M from $S;"),
                               _inside("$M = require($S);")]}


KEYWORDS = ("const", "let", "var")


def _destructured(head, source, alias=False):
    """`{ head: $F }` (or the shorthand `{ head }`) destructured from `source` in
    a const, let or var declaration: the `const` pattern matched no `let` and no
    top-level `var` (slice-5.md Rework 3). With `alias`, also the member alias
    `$F = source.head` (C99 (3)(g): pm2's `var spawn = require('child_process').spawn`)."""
    forms = [f"{kw} {{ {head}: $F }} = {source};" for kw in KEYWORDS]
    if alias:
        forms += [f"{kw} $F = {source}.{head};" for kw in KEYWORDS]
    return {"pattern-either": [_inside(f) for f in forms]}


def expression(sp, alias=False):
    """(pattern expression, [guard clauses]) of a spelling. `alias`: a `destr` or
    `destr-ns` spelling also takes the member alias `$F = require($S).head` (or
    `= $M.head`); it is asked for where the alias line is no use of the id (a
    call, `new` or member of the value, not a read of it: _alias_ok)"""
    rest = sp.path.split(".", 1)[1] if "." in sp.path else ""
    tail = f".{rest}" if rest else ""
    if sp.form == "global":
        return sp.path, []
    if sp.form == "named":
        return sp.path, [_inside(f"import {{ {sp.path.split('.')[0]} }} from $S;"), _regex([sp.module])]
    if sp.form == "named-as":
        return f"$F{tail}", [_inside(f"import {{ {sp.path.split('.')[0]} as $F }} from $S;"), _regex([sp.module])]
    head = sp.path.split(".")[0]
    if sp.form == "destr":
        return f"$F{tail}", [_destructured(head, "require($S)", alias), _regex([sp.module])]
    if sp.form == "destr-ns":
        return f"$F{tail}", [_ns_guard(), _destructured(head, "$M", alias), _regex([sp.module])]
    if sp.form == "ns":
        return _join("$M", sp.path), [_ns_guard(), _regex([sp.module])]
    if sp.form == "inline":
        return _join("require($S)", sp.path), [_regex([sp.module])]
    raise ValueError(f"spelling form {sp.form}")


def typed_types(module, path):
    """[(type text, [guard clauses])] that name the type `module`.`path` in TS:
    through a namespace, default or require binding `$TQ`, a named import, or a
    named import `as $TY`; a globalThis type with no import"""
    if module == GLOBAL:
        return [(path, [])]
    head, _, rest = path.partition(".")
    tail = f".{rest}" if rest else ""
    out = [(f"$TQ.{path}", [
        {"pattern-either": [_inside("import * as $TQ from $S;"), _inside("import $TQ from $S;"),
                            _inside("$TQ = require($S);")]}, _regex([module])])]
    if IDENT.match(head) and head not in RESERVED:
        out += [(path, [_inside(f"import {{ {head} }} from $S;"), _regex([module])]),
                (f"$TY{tail}", [_inside(f"import {{ {head} as $TY }} from $S;"), _regex([module])])]
    return out


def typed_receivers(module, path):
    """[(receiver expression, [guard clauses])] that name a value of type
    `module`.`path` in TS (code review finding 1). The typed metavariable
    `($X: $TQ.P)` unifies $TQ with the guard's binding; a metavariable in
    `metavariable-type`'s `types` does not (it matched any qualifier: slice-5.md
    Rework 1). A globalThis type is written with no import."""
    return [(f"($X: {t})", guard) for t, guard in typed_types(module, path)]


def intersection_receivers(module, path):
    """[(receiver expression, [guard clauses])] of a value annotated with a
    two-member intersection holding the type `module`.`path`, in either order
    (express-map C31; probe-1 r13, slice-3.md Least confident 3): the plain
    typed form does not match `Request & U`. A three-member intersection is
    matched by neither (measured, slice-3.md)"""
    return [(f"($X: {t} & $I)", guard) for t, guard in typed_types(module, path)] + \
        [(f"($X: $I & {t})", guard) for t, guard in typed_types(module, path)]


def cast_receivers(module, path):
    """[(receiver expression, [guard clauses])] of a variable set from a cast to
    the type (`const d = make() as unknown as WriteStream`, verdaccio
    packages/logger/src/prettify.ts:110; C128 (1)): the engine gives `d` no
    type from the cast (measured), so the cast is matched as _bound matches a
    maker, and the variable is no longer this value once assigned anything
    else. Limit: the engine's `$CE as T` also matches `$CE satisfies T`, and a
    `pattern-not-inside` of the `satisfies` form removes the `as` cast too
    (measured, rework 1), so the two cannot be told apart. `e satisfies T` keeps
    `e`'s own type, which need only be assignable to T: such a variable is a
    possible over-match"""
    return [("$V", [*_bound(f"$CE as {t}", guard), *guard]) for t, guard in typed_types(module, path)]


def _decoded(name):
    """C40's percent-encoding undone: `%3Aauthority` -> ':authority'. jsmap.js's
    encodeKey writes the name's UTF-8 bytes, so they are decoded as UTF-8
    (`%C3%A9` -> 'é'); bytes that are no UTF-8 raise"""
    return urllib.parse.unquote(name, errors="strict")


def _event_key(member):
    """`event:test%3Acomplete` -> 'test:complete' (C40's percent-encoding undone)"""
    return _decoded(member[len("event:"):])


def _access(member):
    """the member access text of a member name (C105): `.name` for an identifier;
    bracket access on the decoded name otherwise, `[0]` for a non-negative
    integer, `[':authority']`, or `["$'"]` when the name holds `'`. A name with
    both quotes, a backslash or a control character has no bracket form and
    keeps `.name`, which the engine refuses (a shape defect)"""
    if IDENT.match(member):
        return f".{member}"
    name = _decoded(member)
    if re.fullmatch(r"0|[1-9][0-9]*", name):
        return f"[{name}]"
    if "\\" in name or any(ord(c) < 0x20 or 0x7f <= ord(c) <= 0x9f for c in name):   # C0, DEL, C1
        return f".{member}"
    if "'" not in name:
        return f"['{name}']"
    if '"' not in name:
        return f'["{name}"]'
    return f".{member}"


def uses(sym, idx, write):
    """[(form, use(expr) -> pattern text)] of an id: call, new, read, event (C68, C79)"""
    k, flags = sym.kind, idx.flags(sym.id)
    if k == "event":
        key = json.dumps(_event_key(sym.member))
        return [("event", lambda e: f"{e}.$ON({key}, ...)")]
    out = []
    if k in ("function", "method") or "callable" in flags:
        out.append(("call", lambda e: f"{e}(...)"))
    if k == "class" or "constructible" in flags:
        out.append(("new", lambda e: f"new {e}(...)"))
    if not out and k in ("variable", "property"):
        out.append(("write" if write else "read", lambda e: e))
    return out


def _on():
    return {"metavariable-regex": {"metavariable": "$ON", "regex": f"^(?:{'|'.join(EMITTER)})$"}}


def not_assigned(prop, main, guard=()):
    """a property READ is not the same property ASSIGNED: the assignment target
    is excluded and a read on its right-hand side restored (python.py's form,
    measured on JS in slice-5.md). The restore repeats the branch's guard: a
    metavariable the guard binds ($TY, $TQ, $M, $F) is unbound inside the
    `metavariable-pattern` otherwise, and `($X: $TY)` there matched any
    receiver (slice-5.md Rework 1)."""
    acc = _access(prop)
    return {"pattern-either": [
        {"patterns": [main, {"pattern-not-inside": f"$GX{acc} = $GV"}]},
        {"patterns": [{"pattern": f"$GY{acc} = $GR"}, *guard,
                      {"metavariable-pattern": {"metavariable": "$GR", **main}},
                      {"focus-metavariable": "$GR"}]}]}


def literal_call(expr, form, args):
    """the call (or `new`) of `expr` with a string literal at each position in
    `args`, an entry's skip_literal (`"..."` matches '', "" and a template literal with no
    substitution, not `${a}`: slice-5.md Map change, C94)"""
    head = ", ".join('"..."' if i in args else f"$LA{i}" for i in range(max(args) + 1))
    return f"{'new ' if form == 'new' else ''}{expr}({head}, ...)"


def _core(sym, idx, form, use, expr, guard=(), args=()):
    """one use of `expr` as a matching clause; `guard` is the branch's guard,
    which _branch adds around it and a property read's restore repeats. `args`
    is the entry's skip_literal (C94), not a label's `args` (metadata, as in
    Go, Python and Java): a call or `new` with a string literal at every listed
    position is no point"""
    main = {"pattern": use(expr)}
    if args and form in ("call", "new"):
        main = {"patterns": [main, {"pattern-not": literal_call(expr, form, args)}]}
    if form == "event":
        main = {"patterns": [main, _on()]}
    if form == "read" and sym.kind == "property":
        return not_assigned(sym.member, main, guard)
    return main


def _branch(core, guard):
    if not guard:
        return core
    return {"patterns": (core["patterns"] if list(core) == ["patterns"] else [core]) + guard}


def _optional(receiver, member):
    """`receiver?.member`, the optional-chain read (`?.['x']` for bracket access)"""
    acc = _access(member)
    return f"{receiver}?{acc}" if acc.startswith(".") else f"{receiver}?.{acc}"


def _member_expr(sym, receiver):
    """the expression of member sym on `receiver` (an event is matched on the receiver)"""
    return receiver if sym.kind == "event" else f"{receiver}{_access(sym.member)}"


def _not_qualifier(e):
    """a global value read `e` (`process`, `globalThis.process`) is no point where
    it is the object of a member access (`process.env`), in either spelling: C101
    took a bare global head that qualifies a member out of the oracle's sites
    (code review finding 3 at 11ee1b6). Any member is taken, with or without a
    surface id: the pattern cannot tell, where the oracle keeps the read of a
    member with no id (`JSON.notAMember`)."""
    bare = e[len(GLOBAL) + 1:] if e.startswith(GLOBAL + ".") else e
    return [{"pattern-not-inside": f"{bare}.$QP"}, {"pattern-not-inside": f"{GLOBAL}.{bare}.$QP"}]


def _alias_ok(sym, us, member):
    """whether sym's own spellings take the member alias (C99 (3)(g)): only when
    every use is a call or `new`, so the alias line itself (a read of the value)
    is no use. A read or write would be a point on the alias line already
    (through the inline or namespace spelling), and the alias would add the
    later reads of a copy. An owner's alias always qualifies: its line is no use
    of the member."""
    return not member and {f for f, _ in us} <= {"call", "new"}


def shapes(sym, labels, idx, via=VIA):
    """the pattern-either branches of one id under one label"""
    for v in via:
        if v not in VIA_ENUM:
            raise ValueError(f"{sym.id}: via {v} not valid for javascript")
    write = labels["role"] in WRITE_ROLES
    args = idx.skip_literal.get(sym.id, ())
    us = uses(sym, idx, write)
    if not us:
        raise ValueError(f"{sym.id}: kind {sym.kind} with no call, new or read form (C79)")
    via = _via(sym, via)
    out = []
    member = sym.kind in MEMBER_KINDS
    exprs = []                              # (expression, guard, spelling form)
    if member:
        for sp in idx.owner_spellings(sym.id):
            e, guard = expression(sp, alias=True)
            exprs.append((_member_expr(sym, e), guard, sp.form))
        spellings = idx.member_aliases(sym.id)
    else:
        spellings = idx.value_spellings(sym.id)
    alias = _alias_ok(sym, us, member)
    for sp in spellings:
        e, guard = expression(sp, alias)
        exprs.append((e, guard, sp.form))
    for e, guard, sform in exprs:
        for form, use in us:
            if not (form == "new" and sform == "inline"):
                core = _core(sym, idx, form, use, e, guard, args)
                if sform == "global" and form in ("read", "write") and not member:
                    core = {"patterns": [core, *_not_qualifier(e)]}
                out.append(_branch(core, guard))
    if not member:
        return out
    t, m = idx.owner(sym.id), sym.member
    if t not in idx.surface:
        return out
    if idx.module_of(t) == EXPRESS:
        # express-map: an Express member's forms are the claimed shapes only
        # (C31, C33, C35), never the Node import, var or handed forms
        return out + express_member_branches(sym, idx, via, us, args)
    if not idx.has_instances(t):
        # a value with no instances whose type other values hold (the surface's
        # type= rows): the var form reaches the member through each of them
        # (`require.main.require(x)`, `process.mainModule.require(x)`; slice 16
        # rework 1)
        if "var" in via:
            for chain in idx.value_chains(t, m):
                for form, use in us:
                    out.append(_core(sym, idx, form, use, _member_expr(sym, chain), args=args))
        return out
    recv_expr = _member_expr(sym, "$X")
    if "import" in via:
        mods = idx.producers(t, m)
        if mods:
            for form, use in us:
                guard = import_guard(mods)
                out.append(_branch(_core(sym, idx, form, use, recv_expr, guard, args), guard))
    narrowed = sym.id in NO_IMPORT_FORM
    if "typed" in via:
        for module, path in idx.typed_names(t, m):
            for recv, guard in typed_receivers(module, path) + (cast_receivers(module, path) if narrowed else []):
                for form, use in us:
                    out.append(_branch(_core(sym, idx, form, use, _member_expr(sym, recv), guard, args), guard))
    if "var" in via:
        for chain in idx.global_chains(idx.receivers(t, m)):
            for form, use in us:
                out.append(_core(sym, idx, form, use, _member_expr(sym, chain), args=args))
    if "ctor" in via:
        for chain, makers, extra in ctor_receivers(idx, t, m)[0]:
            for p, gp in producer_patterns(makers):
                for form, use in us:
                    for e, guard in ((_member_expr(sym, f"$V{chain}"), [*_bound(p, gp), *gp, *extra]),
                                     (_member_expr(sym, f"{p}{chain}"), [*gp, *extra])):
                        out.append(_branch(_core(sym, idx, form, use, e, guard, args), guard))
        for recv, guard in handed_receivers(idx, t, m, labels.get("facet")):
            for form, use in us:
                out.append(_branch(_core(sym, idx, form, use, _member_expr(sym, recv), guard, args), guard))
    return out


def receiver_forms(sym, idx, write=False, guard=(), args=(), callee=False):
    """js-map slice 11 (C111 (3)): the member forms `shapes` writes for one
    surface item, on the receiver `$R`, as matching clauses with `guard` (the
    overlay's metavariable-regex on `$R`) around each: call, `new`, read, write
    and event, with bracket access per C105 (`_access`). A property read's
    guard sits inside the read itself, so `not_assigned`'s restore of a read on
    an assignment's right-hand side names the same `$R` under the same guard.
    With `callee`, the item's call on the callee `$F` only (`$F(...)`; the
    guard is on `$F`); [] when it has no call form. `args` is the entry's
    skip_literal (C94)."""
    guard, out = list(guard), []
    if callee:
        return [_branch(_core(sym, idx, form, use, "$F", args=args), guard)
                for form, use in uses(sym, idx, write) if form == "call"]
    expr = _member_expr(sym, "$R")
    for form, use in uses(sym, idx, write):
        if form == "read" and sym.kind == "property":
            out.append(not_assigned(sym.member, {"patterns": [{"pattern": use(expr)}, *guard]}))
        else:
            out.append(_branch(_core(sym, idx, form, use, expr, args=args), guard))
    return out


def matching(sym, labels, idx, via=VIA):
    """The rule's matching body: one per (entry, label)."""
    branches = shapes(sym, labels, idx, via)
    return branches[0] if len(branches) == 1 else {"pattern-either": branches}


# ── fixture synthesis ────────────────────────────────────────────────────────
# A fixture file is four zones (render): the declarations above every import
# (the guards' decoys and the TS-typed receivers no import names: no import
# guard reaches them), the imports, the declarations after them (TS-typed
# receivers named through an import, code review finding 1), then one
# `function _f<n>(_y, _x)` per body. A body is a list of (line, hits, decoy);
# `hits` is the set of ids whose rule matches the line, and generate.py adds to
# it the ids of other entries (name_hits). A declaration is (name, params,
# ts_params, [(line, hits, mode)], zone), zone "top" or "after": mode "ts" is a
# TS-only positive (`ruleid:` in the .ts render, `ok:` in the .js one, C41),
# "ok" a decoy in both, "" no annotation, and "split" a line whose hits are a
# pair (in .ts, in .js): after the imports an untyped import-guarded form may
# match the .js line too.
# An import need is ("m", module) (`import * as ns_<q>` and `import def_<q> from
# 'node:<module>'`), ("n", module, head) (`import { head }`) or ("a", module,
# head) (`import { head as head_as_<q> } from 'node:<module>'`).

def qualifier(need):
    """the name a need binds in the fixture: a named import binds its head, so two
    modules' `join` never meet in one file; the others bind unique names"""
    return need[2] if need[0] == "n" else "|".join(need)


def _texts(sp, alias=False):
    """[(setup lines, expression text, needs)] that write one spelling in a
    fixture; `alias` as in expression()"""
    m, path = sp.module, sp.path
    head, _, rest = path.partition(".")
    tail = f".{rest}" if rest else ""
    q = _mangle(m)
    if sp.form == "global":
        return [([], path, set())]
    if sp.form == "named":
        return [([], path, {("n", m, head)})]
    if sp.form == "named-as":
        return [([], f"{head}_as_{q}{tail}", {("a", m, head)})]
    if sp.form == "destr":
        out = [([f"const {{ {head}: _d }} = require({_quoted(m, True)});"], f"_d{tail}", {("m", m)})]
        if alias:
            out.append(([f"var _d = require({_quoted(m, False)}).{head};"], f"_d{tail}", {("m", m)}))
        return out
    if sp.form == "destr-ns":
        out = [([f"const {{ {head}: _e }} = def_{q};"], f"_e{tail}", {("m", m)}),
               ([f"const _cm = require({_quoted(m, False)});", f"let {{ {head}: _e }} = _cm;"], f"_e{tail}", {("m", m)})]
        if alias:
            out.append(([f"const _e = ns_{q}.{head};"], f"_e{tail}", {("m", m)}))
        return out
    if sp.form == "ns":
        return [([], _join(f"ns_{q}", path), {("m", m)}), ([], _join(f"def_{q}", path), {("m", m)}),
                ([f"const _cj = require({_quoted(m, False)});"], _join("_cj", path), {("m", m)})]
    if sp.form == "inline":
        return [([], _join(f"require({_quoted(m, False)})", path), {("m", m)})]
    raise ValueError(f"spelling form {sp.form}")


def _use_lines(sym, form, expr, arg="_x"):
    """the fixture statements of one use form on an expression"""
    if form == "call":
        return [f"{expr}({arg});"]
    if form == "new":
        return [f"new {expr}({arg});"]
    if form == "read":
        return [f"const _r = {expr};"]
    if form == "write":
        return [f"const _r = {expr};", f"{expr} = {arg};"]
    if form == "event":
        key = json.dumps(_event_key(sym.member))
        return [f"{expr}.on({key}, (_e) => {{}});", f"{expr}.once({key}, (_e) => {{}});"]
    raise ValueError(form)


def _fixture_exprs(sym, idx, via):
    """[(setup, expression text, needs, spelling form)] a fixture exercises in the
    body zone: every spelling, the import-guarded receiver, the global chains"""
    via = _via(sym, via)
    member = sym.kind in MEMBER_KINDS
    out = []
    if member:
        for sp in idx.owner_spellings(sym.id):
            out += [(s, _member_expr(sym, e), n, sp.form) for s, e, n in _texts(sp, True)]
        sps = idx.member_aliases(sym.id)
    else:
        sps = idx.value_spellings(sym.id)
    alias = _alias_ok(sym, uses(sym, idx, False), member)
    for sp in sps:
        out += [(s, e, n, sp.form) for s, e, n in _texts(sp, alias)]
    out = _unique_texts(out)
    if not member:
        return out
    t, m = idx.owner(sym.id), sym.member
    if t not in idx.surface:
        return out
    if not idx.has_instances(t):
        if "var" in via:
            out += [([], _member_expr(sym, c), set(), "global") for c in idx.value_chains(t, m)]
        return out
    if "import" in via:
        mods = idx.producers(t, m)
        if mods:
            p = idx.module_of(t) if idx.module_of(t) in mods else mods[0]
            out.append(([], _member_expr(sym, "_y"), {("m", p)}, "import"))
    if "var" in via:
        for c in idx.global_chains(idx.receivers(t, m))[:2]:
            out.append(([], _member_expr(sym, c), set(), "global"))
    if "ctor" in via:
        made, props = ctor_receivers(idx, t, m)
        for chain, makers, _ in made:
            chain = f".{min(props)}" if chain else ""
            for text, needs in producer_texts(makers):
                out.append(([f"const _b = {text};"], _member_expr(sym, f"_b{chain}"), needs, "ctor"))
                out.append(([], _member_expr(sym, f"{text}{chain}"), needs, "ctor"))
    return out


def _unique_texts(exprs):
    """one fixture body per written text: `Buffer.compare` is both the global and
    `import { Buffer } from 'buffer'`'s spelling"""
    seen, out = set(), []
    for setup, expr, needs, sform in exprs:
        if (tuple(setup), expr) not in seen:
            seen.add((tuple(setup), expr))
            out.append((setup, expr, needs, sform))
    return out


def _typed_texts(sym, idx, via):
    """[(written type, needs, (module, path))] the typed fixture lines of sym
    use: its owner named through each import form of its module, or a free
    globalThis name with no import; [] when sym gets no typed form"""
    if "typed" not in via or sym.kind not in MEMBER_KINDS:
        return []
    t = idx.owner(sym.id)
    if t not in idx.surface or not idx.has_instances(t):
        return []
    path, module = idx.surface[t].name, idx.module_of(t)
    if module == GLOBAL:
        return [(path, set(), (GLOBAL, path))] if (GLOBAL, path) in idx.typed_names(t, sym.member) else []
    q, (head, _, rest) = _mangle(module), path.partition(".")
    tail = f".{rest}" if rest else ""
    out = [(f"ns_{q}.{path}", {("m", module)}, (module, path)), (f"def_{q}.{path}", {("m", module)}, (module, path))]
    if IDENT.match(head) and head not in RESERVED:
        out += [(path, {("n", module, head)}, (module, path)),
                (f"{head}_as_{q}{tail}", {("a", module, head)}, (module, path))]
    return out


def imports_for(sym, idx):
    """every import need a fixture for sym may use, whatever its via"""
    return set().union(set(), *(n for _, _, n, _ in _fixture_exprs(sym, idx, VIA_ENUM)),
                       *(n for _, n, _ in _typed_texts(sym, idx, VIA_ENUM)),
                       *(f.needs for f in express_frames(sym, idx, VIA_ENUM)))


# ── express-map: fixtures of the Express forms ───────────────────────────────
# One declaration per frame: a claimed head of an Express member written out,
# and the lines using the member on it. Each line lists the uses it holds
# (ExUse), so the entries of the role it is a point of come from the same
# predicates the rules are built from (_express_hits); in a .js render the
# uses an annotation makes (ts_only) are no point.
ExUse = collections.namedtuple("ExUse", "member forms families type method optional ts_only")
# member, the use forms of its line, the families of the forms its head takes
# (typed, ctor), the type of its head, the returning method it is called
# through (a chain) or None, an optional-chain read, TypeScript only
Head = collections.namedtuple("Head", "param setup recv needs families type uses ts_only")
# param: the TS parameter `_h: T` the head needs ("" none); setup: lines before the
# use; recv: the receiver text, or (prefix, parameter, suffix) of a handler;
# uses: the ExUse its own text holds (a route call, a `.route(…)`)
Frame = collections.namedtuple("Frame", "params setup lines needs")
# params: (TS text, JS text); setup: [line]; lines: [(line, [ExUse])]


def _typed_written(idx, t):
    """[(written type, needs)] naming the Express type t: through the namespace
    and the default import, by name, and renamed (as _typed_texts)"""
    mod, path = idx.module_of(t), idx.surface[t].name
    q = _mangle(mod)
    return [(f"ns_{q}.{path}", {("m", mod)}), (f"def_{q}.{path}", {("m", mod)}),
            (path, {("n", mod, path)}), (f"{path}_as_{q}", {("a", mod, path)})]


def _typed_head(idx, t, written_i=2):
    written, needs = _typed_written(idx, t)[written_i]
    return Head(f"_h: {written}", [], "_h", needs, frozenset({"typed"}), t, [], True)


def _maker_heads(idx, types):
    """[Head] of a value one Express maker of each kind makes, bound and chained
    (producer_texts' choice of maker)"""
    makers, out = idx.makers(types), []
    for kind in ("new", "call", "mcall"):
        by = makers.get(kind, {})
        if not by:
            continue
        m = min(by)
        name = min(by[m])
        sid = by[m][name]
        made = sid if sid in types else next((r for r in idx.values(sid).get("returns", ()) if r in types), None)
        text = {"new": f"new ns_{_mangle(m)}.{name}(_x)", "call": f"ns_{_mangle(m)}.{name}(_x)",
                "mcall": f"def_{_mangle(m)}(_x)"}[kind]
        fam = frozenset({"ctor"})
        out += [Head("", [f"const _b = {text};"], "_b", {("m", m)}, fam, made, [], False),
                Head("", [], text, {("m", m)}, fam, made, [], False)]
    return out


def _route_heads(idx, owner, via):
    """[Head] of claimed receivers of `owner`'s route calls, as route_receivers
    claims them: typed (by name), made, and one call of a method of another
    type returning one (`.route(…)`) on a made value"""
    types = _express_types(idx, [owner])
    out = []
    if "typed" in via:
        out += [_typed_head(idx, t) for t in _typed_express(idx, types)[:1]]
    if "ctor" in via:
        out += _maker_heads(idx, types)
        returners = idx._build()["returners"]
        for t in types:
            for r in sorted(returners[t]):
                o = idx.owner(r)
                if idx.kind(r) != "method" or o not in idx.surface or not idx.has_instances(o) or o in types:
                    continue
                name = idx.surface[r].member
                for h in _maker_heads(idx, _express_types(idx, [o]))[:1]:
                    use = ExUse(name, ("call",), h.families, h.type, None, False, False)
                    out.append(h._replace(recv=f"{h.recv}.{name}(_x)", type=t, uses=h.uses + [use]))
    return out


def _handler_heads(idx, types, via, every=True):
    """[Head] of a parameter of a function literal in a route call on a claimed
    receiver (express_handler_receivers): per handler group, each owner's route
    heads (IRoute's are `.route(…)` on a made router), every arity pair on the
    group's first head and one pair on the others (every=False: the first
    group only, one pair on each route head, for the chain frames)"""
    if "ctor" not in via:
        return []
    out = []
    for first, rest, ptypes, by_owner in handler_groups(idx, types):
        seen, k = set(), 0
        for o in sorted(by_owner):
            name = min(by_owner[o])
            for rh in _route_heads(idx, o, via):
                if (rh.param, rh.recv) in seen:
                    continue
                seen.add((rh.param, rh.recv))
                for n, j in sorted(ptypes)[:None if k == 0 and every else 1]:
                    params = ", ".join(f"_p{i}" for i in range(n))
                    route = ExUse(name, ("call",), rh.families, rh.type, None, False, rh.ts_only)
                    out.append(rh._replace(recv=(f"{rh.recv}.{name}({'_x, ' * first}function ({params}) {{ ",
                                                 f"_p{j}", " });"),
                                           families=rh.families | {"ctor"}, type=ptypes[(n, j)],
                                           uses=rh.uses + [route]))
                k += 1
        if not every:
            return out
    return out


def _frame(sym, idx, write, head, method=None, optional=False):
    """the Frame of sym's use lines on `head` (through one call of `method`,
    or as an optional-chain read)"""
    forms = tuple(f for f, _ in uses(sym, idx, write))
    recv = head.recv[1] if isinstance(head.recv, tuple) else head.recv
    extra = []
    if method:
        extra = [ExUse(method, ("call",), head.families, head.type, None, False, head.ts_only)]
        recv = f"{recv}.{method}(_x)"
    use = ExUse(sym.member, forms, head.families, head.type, method, optional, head.ts_only)
    if optional:
        stmts = [f"const _r = {_optional(recv, sym.member)};"]
    else:
        stmts = [s for f in forms for s in _use_lines(sym, f, _member_expr(sym, recv), "_v")]
    if isinstance(head.recv, tuple):                      # one line: the uses inside the route call
        lines = [(head.recv[0] + " ".join(stmts) + head.recv[2], head.uses + extra + [use])]
    else:
        lines = [(s, head.uses + extra + [use]) for s in stmts]
    params = (f"{head.param}, _x, _v" if head.param else "_x, _v", "_h, _x, _v" if head.param else "_x, _v")
    return Frame(params, list(head.setup), lines, set(head.needs))


def express_frames(sym, idx, via, write=False):
    """[Frame] of an Express member's forms (express-map C31, C33, C35): the
    intersections and the optional read (TypeScript), handler parameters on
    every route head kind and arity pair, and one chain line per head kind.
    The plain typed and made forms are synth's typed declarations and ctor
    bodies"""
    if sym.pkg != EXPRESS or sym.kind not in MEMBER_KINDS:
        return []
    t = idx.owner(sym.id)
    if t not in idx.surface or not idx.has_instances(t):
        return []
    via = _via(sym, via)
    recv = idx.receivers(t, sym.member)
    frames = []
    typed = _typed_express(idx, recv) if "typed" in via else []
    if typed:
        for written, needs in _typed_written(idx, typed[0]):
            for ann in (f"{written} & _I", f"_I & {written}"):
                h = Head(f"_h: {ann}", [], "_h", needs, frozenset({"typed"}), typed[0], [], True)
                frames.append(_frame(sym, idx, write, h))
        if sym.kind == "property" and {f for f, _ in uses(sym, idx, write)} & {"read", "write"}:
            frames.append(_frame(sym, idx, write, _typed_head(idx, typed[0]), optional=True))
    frames += [_frame(sym, idx, write, h) for h in _handler_heads(idx, recv, via)]
    for o, names in chain_owners(idx, recv):
        otypes = _express_types(idx, [o])
        heads = [_typed_head(idx, ot) for ot in _typed_express(idx, otypes)[:1]] if "typed" in via else []
        if "ctor" in via:
            heads += _maker_heads(idx, otypes)[:1] + _handler_heads(idx, otypes, via, every=False)
        frames += [_frame(sym, idx, write, h, method=min(names)) for h in heads]
    return frames


def _express_hits(line_uses, role_apis, idx, write, ts):
    """the Express entries of the role whose rule matches a line holding
    `line_uses`, in a .ts render (ts) or a .js one: the predicates
    express_member_branches builds its heads from"""
    out = set()
    for api, b_via in role_apis.items():
        b = idx.surface.get(api)
        if b is None or b.pkg != EXPRESS or b.kind not in MEMBER_KINDS:
            continue
        bt = idx.owner(api)
        if bt not in idx.surface or not idx.has_instances(bt):
            continue
        bvia, brecv = set(_via(b, tuple(b_via))), idx.receivers(bt, b.member)
        bforms = tuple(f for f, _ in uses(b, idx, write))
        for u in line_uses:
            if u.member != b.member or u.forms != bforms or not u.families <= bvia or (u.ts_only and not ts):
                continue
            if u.method is None:
                hit = u.type in brecv and (not u.optional or b.kind == "property")
            else:
                hit = any(u.method in names and u.type in _express_types(idx, [o])
                          for o, names in chain_owners(idx, brecv))
            if hit:
                out.add(api)
    return out


def _forms(sym, idx, write):
    return [f for f, _ in uses(sym, idx, write)]


def _typed_reach(sym, named, role_apis, idx, write):
    """the other entries of the role whose typed form matches a receiver named
    `named` ((module, path), through an import of the module, or a globalThis
    name) on sym's member: same member name, kind and forms"""
    out = set()
    for api, e_via in role_apis.items():
        e = idx.surface.get(api)
        if api == sym.id or e is None or e.kind != sym.kind or e.member != sym.member or "typed" not in e_via:
            continue
        t = idx.owner(api)
        if t not in idx.surface or not idx.has_instances(t) or _forms(e, idx, write) != _forms(sym, idx, write):
            continue
        if named in idx.typed_names(t, e.member):
            out.add(api)
    return out


def synth(sym, labels, idx, role_apis, n, via=VIA, file_imports=None):
    """Fixture material for one (id, label): (bodies, decls). role_apis: {api:
    via} of the role; n makes the declarations' names unique; file_imports are
    the file's final imports (the untyped forms a typed line also meets)."""
    api = sym.id
    write = labels["role"] in WRITE_ROLES
    forms = [f for f, _ in uses(sym, idx, write)]
    bodies, decls = [], []
    member = sym.kind in MEMBER_KINDS
    prop_read = sym.kind == "property" and forms == ["read"]
    for setup, expr, _, sform in _fixture_exprs(sym, idx, via):
        for form in forms:
            if form == "new" and sform == "inline":
                continue
            body = [(line, set(), False) for line in setup]
            body += [(line, {api}, False) for line in _use_lines(sym, form, expr)]
            if prop_read and sform == "import":
                body += [(f"{expr} = _x;", set(), True), (f"{expr} = {expr};", {api}, False)]
            bodies.append(body)
    if not member and "read" not in forms and "write" not in forms:
        _, expr, _, _ = _fixture_exprs(sym, idx, via)[0]
        bodies.append([(f"const _r = {expr};", set(), True)])          # a reference is no call
    args = idx.skip_literal.get(api, ())
    if args:
        # C94: a string literal at the skip_literal positions is no point
        _, expr, _, _ = _fixture_exprs(sym, idx, via)[0]
        lit = ", ".join("'_lit'" if i in args else "_x" for i in range(max(args) + 1))
        for form in forms:
            if form in ("call", "new"):
                bodies.append([(f"{'new ' if form == 'new' else ''}{expr}({lit});", set(), True)])
    if member:
        decls.append((f"_d{n}", "_z, _x", "_z, _x",
                      [(line, {api}, "ok") for form in forms for line in _use_lines(sym, form, _member_expr(sym, "_z"))],
                      "top"))
    texts = _typed_texts(sym, idx, via)
    if texts:
        by = [(idx.surface[a], write, tuple(v)) for a, v in role_apis.items() if a in idx.surface]
        expr = _member_expr(sym, "_x")
        uses_ = [line for form in forms for line in _use_lines(sym, form, expr, "_v")]
        if prop_read:
            uses_ += [f"{expr} = _v;", f"{expr} = {expr};"]

        def annotated(line, ts_hits, after):
            if prop_read and line == f"{expr} = _v;":
                return (line, {api}, "ok")
            if not after:
                return (line, ts_hits, "ts") if ts_hits else (line, {api}, "ok")
            js_hits = name_hits(by, None, file_imports or set(), None, line, idx, write)
            return (line, (ts_hits | js_hits, js_hits), "split")

        for i, (written, needs, named) in enumerate(texts):
            hits = {api} | _typed_reach(sym, named, role_apis, idx, write)
            after = bool(needs)
            decls.append((f"_t{n}_{i}", "_x, _v", f"_x: {written}, _v",
                          [annotated(line, hits, after) for line in uses_], "after" if after else "top"))
        t = idx.owner(api)
        if idx.module_of(t) != GLOBAL:
            # the owner's name with no import of its module (bare, or another
            # module's qualifier): a point only for a free global name (global=)
            path = idx.surface[t].name
            for i, written in enumerate((path, f"_o.{path}")):
                named = (GLOBAL, written)
                hits = _typed_reach(sym, named, role_apis, idx, write) | (
                    {api} if named in idx.typed_names(t, sym.member) else set())
                decls.append((f"_u{n}_{i}", "_x, _v", f"_x: {written}, _v",
                              [annotated(line, hits, False) for line in uses_], "top"))
    frames = express_frames(sym, idx, via, write)
    if frames:
        by = [(idx.surface[a], write, tuple(v)) for a, v in role_apis.items() if a in idx.surface]
        imports = file_imports or set()
        for i, fr in enumerate(frames):
            lines, seen = [], []
            for line in fr.setup:
                rx = name_hits(by, None, imports, [(s,) for s in seen], line, idx, write)
                lines.append((line, (rx, rx), "split"))
                seen.append(line)
            for line, line_uses in fr.lines:
                rx = name_hits(by, None, imports, [(s,) for s in seen], line, idx, write)
                lines.append((line, (_express_hits(line_uses, role_apis, idx, write, True) | rx,
                                     _express_hits(line_uses, role_apis, idx, write, False) | rx), "split"))
            decls.append((f"_e{n}_{i}", fr.params[1], fr.params[0], lines, "after"))
    return bodies, decls


# a string literal first argument, as the fixtures write it (C94)
LITERAL_ARG0 = r"""(?!\s*(?:'[^'\n]*'|"[^"\n]*"|`[^`$\n]*`)\s*[,)])"""


def _regex_of(sym, form, expr, args=(), lead=None):
    """the text one use form of sym's rule matches in a fixture line, on the
    literal expression `expr`, or on any receiver when `expr` is None (the
    import-guarded `$X`); `args` is the entry's skip_literal (C94), which
    Index.bind_entries allows only as [0]"""
    if args and tuple(args) != (0,):
        raise ValueError(f"{sym.id}: skip_literal {list(args)}: the fixtures can render position 0 only")
    lit = LITERAL_ARG0 if args and form in ("call", "new") else ""
    if lead is not None:
        # a raw receiver regex (the ctor forms); `expr` is any non-None value
        lead = lead + ("" if sym.kind == "event" else re.escape(_access(sym.member)))
    elif expr is None:
        lead = r"\." if sym.kind == "event" else re.escape(_access(sym.member))
    else:
        lead = r"(?<![\w$.])" + re.escape(expr)
    if form == "event":
        return lead + (r"\." if expr is not None else "") + f"(?:{'|'.join(EMITTER)})" + r"\(\s*" \
            + re.escape(json.dumps(_event_key(sym.member)))
    if form == "call":
        return lead + r"\s*\(" + lit
    if form == "new":
        return (r"\bnew\s+\S*" if expr is None else r"\bnew\s+") + lead + r"\s*\(" + lit
    if form == "read" and sym.kind == "property":
        return lead + r"(?![\w$])(?!\s*=(?!=))"
    return lead + r"(?![\w$])"


def by_name(items):
    """The role's entries for name_hits: [(sym, write, via)].
    items: [(rule_id, sym, labels, via)]."""
    return [(sym, lab["role"] in WRITE_ROLES, tuple(via)) for _, sym, lab, via in items]


def _matchers(idx, sym, write, via):
    """[(regex, guard modules or None, binder regex or None)] of one entry's rule
    on fixture text: each spelling written with no import (a global, a chain),
    every module spelling (the `ns_<module>` and `def_<module>` imports, the
    `_cj` require binding, bound to its own `const _cj = require(…)` line, and
    the inline require), because two entries can share one (console.log and
    globalThis.Console.log, aliases=console.log; slice-23.md Deviations), the
    import-guarded member on any receiver, and the ctor forms: a member on `_b`
    in a body whose `const _b = ` line writes one of its makers, or chained on a
    maker. Cached on the index."""
    cache = idx.__dict__.setdefault("_matchers", {})
    key = (sym.id, write, via)
    args = idx.skip_literal.get(sym.id, ())
    if key not in cache:
        forms = [f for f, _ in uses(sym, idx, write)]
        out = []
        for setup, expr, needs, sform in _fixture_exprs(sym, idx, via):
            if sform in ("global", "ns", "inline"):
                # every module line: two entries can share a module spelling
                # (console.log and globalThis.Console.log, aliases=console.log),
                # and the engine reports both rules on each other's default
                # import, require binding and inline require (slice-23.md
                # Deviations, measured); `_cj` is bound to its own require line
                binder = rf"^{re.escape(setup[-1])}$" if setup else None
                out += [(_regex_of(sym, f, expr, args), None, binder) for f in forms]
            elif sform == "named":
                # `import { unescape } from 'querystring'` binds the bare name in
                # the whole file, so another entry's line writing it (the global
                # `unescape(_x)`) is this export too (slice-21.md Deviations)
                out += [(_regex_of(sym, f, expr, args), frozenset(needs), None) for f in forms]
            head, _, rest = expr.partition(".")
            if sform == "global" and rest and head != GLOBAL and head in _packages(idx):
                # the engine resolves a namespace import, a require binding and
                # a named import of the module `head` to its dotted name, which
                # the pattern's bare head names (`module.paths` matches
                # `ns_module.paths`); a default import, an inline require and a
                # named import `as` do not match (slice-16.md Deviations, measured)
                named = frozenset({("n", head, rest.partition(".")[0])})
                cj = rf"^const _cj = require\('(?:node:)?{re.escape(head)}'\);$"
                out += [(_regex_of(sym, f, f"ns_{_mangle(head)}.{rest}", args), None, None) for f in forms]
                out += [(_regex_of(sym, f, f"_cj.{rest}", args), None, cj) for f in forms]
                out += [(_regex_of(sym, f, rest, args), named, None) for f in forms]
            elif sform == "import":
                mods = frozenset(idx.producers(idx.owner(sym.id), sym.member))
                out += [(_regex_of(sym, f, None, args), mods, None) for f in forms]
        if {"read", "write"} & set(forms):
            # a destructuring of the id's own name from its module reads it on
            # that line: the inline and namespace spellings match `{ env: _d } =
            # require('node:process')` (slice-16.md Deviations, measured)
            sps = idx.member_aliases(sym.id) if sym.kind in MEMBER_KINDS else idx.value_spellings(sym.id)
            for sp in sps:
                if sp.form in ("destr", "destr-ns") and "." not in sp.path:
                    for setup, _, _ in _texts(sp):
                        binder = rf"^{re.escape(setup[0])}$" if len(setup) > 1 else None
                        out.append((rf"^{re.escape(setup[-1])}$", None, binder))
        t = idx.owner(sym.id)
        if "ctor" in via and sym.kind in MEMBER_KINDS and t in idx.surface and idx.has_instances(t):
            made, props = ctor_receivers(idx, t, sym.member)
            for chain, makers, _ in made:
                rx = producer_regex(makers)
                hop = r"\.(?:" + "|".join(re.escape(p) for p in sorted(props)) + ")" if chain else ""
                for f in forms:
                    out.append((_regex_of(sym, f, "", args, r"(?<![\w$.])_b" + hop), None, rf"^const _b = {rx}"))
                    out.append((_regex_of(sym, f, "", args, rx + r"_x\)" + hop), None, None))
        cache[key] = out
    return cache[key]


def _packages(idx):
    """the module names of the surface (cached on the index)"""
    if "_pkgs" not in idx.__dict__:
        idx._pkgs = frozenset(s.pkg for s in idx.surface.values())
    return idx._pkgs


def name_hits(by, need, file_imports, body, line, idx, write):
    """Ids in `by` whose rule also matches this fixture line: a global or chain
    spelling written in it, a guarded member on any receiver in a file
    importing one of its modules, or a ctor form on a maker `body` binds.
    `need` and `write` (by carries each entry's) are unused."""
    mods = {n[1] for n in file_imports}
    bound = [b[0] for b in body or ()]
    # a guard holds module names, or import needs (a named import of a head)
    return {sym.id for sym, w, via in by
            if any((guard is None or mods & guard or set(file_imports) & guard) and re.search(rx, line)
                   and (binder is None or any(re.search(binder, b) for b in bound))
                   for rx, guard, binder in _matchers(idx, sym, w, via))}


def render(imports, items, rid_by_api, ext="js"):
    """JS or TS source for one fixture file (C41). items: [(rule_id, bodies,
    decls)]; rid_by_api: api -> rule ids in this role file."""
    out = ["// GENERATED by build/generate.py — do not edit"]

    def ids(hits):
        return ", ".join(sorted({r for a in hits for r in rid_by_api.get(a, [])}))

    def decl(name, params, ts_params, lines):
        out.append(f"function {name}({ts_params if ext == 'ts' else params}) {{")
        for line, hits, mode in lines:
            if mode == "split":
                ts_hits, js_hits = hits
                hits, mode = (ts_hits, "ruleid") if ext == "ts" else (js_hits or ts_hits, "ruleid" if js_hits else "ok")
            if hits and ids(hits):
                tag = mode if mode == "ruleid" else "ruleid" if mode == "ts" and ext == "ts" else "ok"
                out.append(f"  // {tag}: {ids(hits)}")
            out.append(f"  {line}")
        out.append("}")

    for _, _, decls in items:
        for name, params, ts_params, lines, zone in decls:
            if zone == "top":
                decl(name, params, ts_params, lines)
    for need in sorted(imports):
        q = _mangle(need[1])
        if need[0] == "m":
            out += [f"import * as ns_{q} from {_quoted(need[1], False)};",
                    f"import def_{q} from {_quoted(need[1], True)};"]
        elif need[0] == "n":
            out.append(f"import {{ {need[2]} }} from {_quoted(need[1], False)};")
        else:
            out.append(f"import {{ {need[2]} as {need[2]}_as_{q} }} from {_quoted(need[1], True)};")
    for _, _, decls in items:
        for name, params, ts_params, lines, zone in decls:
            if zone == "after":
                decl(name, params, ts_params, lines)
    fn = 0
    for rid, bodies, _ in items:
        for body in bodies:
            fn += 1
            out.append(f"function _f{fn}(_y, _x) {{")
            for line, hits, is_decoy in body:
                if hits and ids(hits):
                    out.append(f"  // ruleid: {ids(hits)}")
                if is_decoy:
                    out.append(f"  // ok: {rid}")
                out.append(f"  {line}")
            out.append("}")
    # The engine's test harness refuses a file in which a rule has `ok:` lines
    # and no `ruleid:` line: an entry with no form in this extension (a
    # `via: [typed]` entry in .js, slice-15.md Deviations 2) keeps its decoys
    # only where it has a positive
    pos = {i.strip() for ln in out if ln.startswith("  // ruleid: ") for i in ln[13:].split(",")}
    for k, ln in enumerate(out):
        if ln.startswith("  // ok: "):
            kept = [i.strip() for i in ln[9:].split(",") if i.strip() in pos]
            out[k] = f"  // ok: {', '.join(kept)}" if kept else None
    return "\n".join(ln for ln in out if ln is not None)


# ── C34 (2): an inherited row carries its parent's labels ────────────────────

def _labels(entry):
    return {(lab["role"], lab["facet"]) for lab in labels_of(entry)}


def _shown(pairs):
    return ", ".join(f"{r}/{f}" for r, f in sorted(pairs))


def parent_entry(idx, api, entries):
    """the entry an inherited row `api` inherits from: the same member on the
    nearest ancestor of its owner (Index.ancestors order) that has an entry; None"""
    t, _, m = api.rpartition(".")
    return next((f"{a}.{m}" for a in idx.ancestors(t)[1:] if f"{a}.{m}" in entries), None)


def check_entries(doc, surface):
    """js-map C34 (2), for validate.py: an `inherited` row whose parent entry
    (parent_entry) has other labels needs a `differs:` reason; an `inherited` row
    an exclusion covers while its parent entry is mapped is an error. Rows not in
    the surface were already reported by validate.py."""
    idx = Index(surface)
    by_api = {e["api"]: e for e in doc["entries"]}
    packages = surface_header(doc["surface"])[1]
    errs = []
    for i, ent in enumerate(doc["entries"]):
        api = ent["api"]
        if api not in surface or "inherited" not in parse_detail(surface[api].detail)[1] or "differs" in ent:
            continue
        parent = parent_entry(idx, api, by_api)
        if parent and _labels(by_api[parent]) != _labels(ent):
            errs.append(f"entries[{i}] {api}: inherits {parent} ({_shown(_labels(by_api[parent]))}) with other "
                        f"labels ({_shown(_labels(ent))}); carry the parent's labels or give a `differs:` "
                        "reason (C34 (2))")
    for sid, sym in sorted(surface.items()):
        if sid in by_api or "inherited" not in parse_detail(sym.detail)[1]:
            continue
        parent = parent_entry(idx, sid, by_api)
        if parent:
            ex = excluded_by(sym, doc.get("exclusions") or [], packages)
            if ex:
                errs.append(f"{sid}: excluded by {ex['match']} while the row it inherits, {parent} "
                            f"({_shown(_labels(by_api[parent]))}), is mapped; map it with the parent's "
                            "labels or a `differs:` reason (C34 (2))")
    return errs
