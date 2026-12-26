# Repo view: build/lang/javascript.py

Gate 3 grounding for the Express framework map (02-architecture.md, approved).
Read-only orientation; no code changed.

- Subject: `build/lang/javascript.py`, 1,632 lines, at `a61db84` (branch express-map, worktree file as read 2026-10-22).
- Method: SMTC was UNHEALTHY per the dispatch packet, so native tools only.
  Declarations and line ranges come from Python `ast` over the file. Callers
  are AST `Name`/`Attribute` references across `build/`, `tools/`, `tests/`:
  same-file names, names imported from `lang.javascript`, and `lg.X`/`js.X`/
  `javascript.X` attributes, plus `getattr(lg, "X")`. Index methods count
  only receivers `idx`, `self` or `index` (java.py/python.py have their own
  same-named methods, so they are dropped).
- Tier: manual (text/AST evidence, not a call graph). `lg.X` in generate.py,
  validate.py and overlay.py is dynamic dispatch over `lang.<lang>`: it is a
  caller of this module only when `doc["lang"] == "javascript"`.

## Module role

The JS/TS language module behind generate.py's per-language contract
(`VIA`, `VIA_ENUM`, `BASE_SURFACE`, `LANGUAGES`, `EXT`/`EXTS`, `WRITE_ROLES`,
`fixture_items`, `Index`, `matching`, `imports_for`, `qualifier`, `synth`,
`by_name`, `name_hits`, `render`), plus `check_entries` for validate.py, the
surface-row codec (`parse_detail`/`format_detail`, `KINDS`, `IMPLIED`) for
surface_javascript.py, and `receiver_forms`/`rule_id_part` for overlay_javascript.py.
Line 61 imports `excluded_by, labels_of, surface_header` from common.

## Marked items

- **`BASE_SURFACE` (134)**: `None` ("the Node surface is the only one"). generate.py:92-93
  loads it only when truthy and different from the map's `surface:`; Go's is
  `"coverage/go-api-surface.txt"` (build/lang/go.py:31), which is how Go framework
  maps see stdlib constructors. With `None`, a JS framework map's Index sees only
  its own surface.
- **`VIA` (69) / `VIA_ENUM` (70)**: `("typed", "import", "var", "ctor")`; import is a
  default for JS (Go: build/lang/go.py:193 and Python: build/lang/python.py:40 make it opt-in).
  generate.py:107 uses `ent.get("via", lg.VIA)`; validate.py:47 checks `lg.VIA_ENUM`;
  shapes (1055) refuses others.
- **`Index` (328-660)**: built from a `{id: Sym}` surface; `bases` read in `__init__`,
  generator indexes (values, flags, children, returners, holders) built lazily in
  `_build`. Constructed at generate.py:94, overlay_javascript.py:194,
  surface_javascript.py:140 (one per Node line, ancestors only), tools/recall.py:100
  and :308, lang/javascript.py:1609 (check_entries).
  - `makers(types)` (549-598): `{new|call|gnew|gcall|static: {module or owner: {name: id}}}`
    from constructible types and `returns=` functions/methods; a method of a module's
    class is no maker. Callers: ctor_receivers 802, 805; handed_receivers 827, 837.
  - `receivers(t, m)` (422-437): t plus subtypes not overridden by a mapped `x.m`
    (`self.entries` from bind_entries), with the SOCKET/TERMINALS cut. Callers:
    producers 470, typed_names 498, value_chains 547, ctor_receivers 801,
    handed_receivers 818, shapes 1113, _fixture_exprs 1260.
  - `subtypes(t)` (410-420): reverse `bases=` closure, cached. Callers: receivers 436,
    producers 473, global_chains 538, hops 612, handed_receivers 825, 836; tools/recall.py:108.
  - `typed_names(t, m)` (490-507): the (module, path) TS annotations name a receiver by.
    Callers: shapes 1108, _typed_texts 1294, _typed_reach 1326, synth 1394.
  - `producers(t, m)` (462-476): modules whose import arms the import form (incl.
    HANDED_OUT holders' modules); `globalThis` dropped. Callers: shapes 1101,
    _fixture_exprs 1255, _matchers 1480.
  - `bind_entries(entries)` (377-396): sets `entries` and `skip_literal`; called by
    generate.py:95 through `getattr(idx, "bind_entries")` and overlay_javascript.py:196.
- **`HANDED_OUT` (159-185)** `{handed-out class: holder classes}`: http.IncomingMessage
  <- (http.Server, http.ClientRequest); http.ServerResponse <- (http.Server); net.Socket <-
  (net.Server); tls.TLSSocket <- (tls.Server); http2 request/response <- (Http2Server,
  Http2SecureServer); http2.ServerHttp2Stream and http2.IncomingHttpHeaders <- ().
  Read by Index.producers 472 and handed_receivers 819-824. Companions:
  `HANDED_OWN` (191), `HANDED_FACETS` (197-204).
- **`HANDED_PARAM` (208-210)**: callback parameter index per handed-out class (request 0,
  response 1, socket 0, IncomingHttpHeaders 1). Read only by handed_receivers 822.
- **`HANDED_EVENTS` (217-231)**: `{class: {holder: events}}` (e.g. IncomingMessage on
  http.Server: checkContinue, checkExpectation, connect, request, upgrade). Read only
  by handed_receivers 833.
- **`handed_receivers(idx, t, m, facet=None)` (809-841)**: `$V` as the HANDED_PARAM-th
  parameter of a function/arrow passed to a holder maker (`producer_patterns(idx.makers(holders))`),
  and the event form `$HS.$HE("event", cb)` on a bound or chained made holder
  (`_bound`, `_names("$HE", EMITTER)`). Only caller: shapes 1123 (under via ctor).
- **`ctor_receivers(idx, t, m)` (798-806)**: `([(chain, makers, extra guard)], props)`; chain
  `""` for receivers made directly, `".$HP"` for a property (Index.hops) of a made
  object. Callers: shapes 1117, _fixture_exprs 1263, _matchers 1494.
- **`typed_names`**: see Index above (it is a method, not a module function).
- **`shapes(sym, labels, idx, via=VIA)` (1052-1126)**: the pattern-either branches of one
  (id, label): value/owner spellings via `expression`, then for members of an
  instance owner the import form (`import_guard(idx.producers)`), typed form
  (`typed_receivers` + `cast_receivers` for NO_IMPORT_FORM ids), var form
  (`idx.global_chains`) and ctor form (`ctor_receivers` + `producer_patterns` + `_bound`,
  then `handed_receivers`). Only caller: matching 1154 (and receiver_forms' docstring).
- **`producer_patterns(makers)` (721-744)**: `[(expression, guards)]` for `new $M.$PN(...)`,
  bare `$PN(...)` under `import { $PN }`, `$PA(...)` under `_bound_maker`,
  `require($S).$PN(...)`, global `new $PN`/`$PN`, and `Owner.$PN(...)` statics.
  Callers: handed_receivers 827, 837; shapes 1118.
- **`import_guard(modules)` (688-694)**: `pattern-either` of every ES import/require
  form binding `$S`, plus `_regex(modules)` (= `module_regex`). Only caller: shapes 1104.
- **`module_regex(modules)` (305-316)**: `^['"`]?(?:(?:node:)?(?:bare…)|node:(?:scheme-only…))['"`]?$`.
  Only caller: `_regex` 685, which every guard uses (import_guard, producer_patterns,
  expression, typed_types).
- **`SCHEME_ONLY` (142)**: frozenset ffi, quic, sea, sqlite, test, test/reporters, vfs.
  Read by _quoted 302 and module_regex 309-310. A non-Node package such as
  `express` is no member, so module_regex would take both `express` and
  `node:express` (inferred from module_regex's code; not run).
- **`NO_IMPORT_FORM` (248-258)**: `{fs.WriteStream.write, http.IncomingMessage.headers}`
  -> over-match reason. Read by _via 264 (drops "import" from the via) and shapes 1106
  (`narrowed`: adds cast_receivers). 1 test reference.
- **`receiver_forms(sym, idx, write=False, guard=(), args=(), callee=False)` (1129-1149)**: the
  member forms on `$R` (or the callee `$F`) for the overlay. Callers:
  overlay_javascript.py:222, :225 (build).

## Index methods

| Method | Lines | Purpose | Production callers | Test refs |
|---|---|---|---|---|
| `Index.__init__` | 335-346 | (no docstring) | — (no in-repo production caller) | 0 |
| `Index.ancestors` | 348-356 | sid, then every class or interface it extends or implements, nearest first | lang/javascript.py:1601 (parent_entry); lang/javascript.py:429 (Index.receivers); lang/javascript.py:432 (Index.receivers); lang/javascript.py:434 (Index.receivers); lang/javascript.py:435 (Index.receivers); build/surface_javascript.py:150 (merge); build/surface_javascript.py:160 (merge); tools/recall.py:108 (js_hierarchy) | 0 |
| `Index._build` | 359-375 | (no docstring) | lang/javascript.py:402 (Index.values); lang/javascript.py:405 (Index.flags); lang/javascript.py:413 (Index.subtypes); lang/javascript.py:480 (Index._made_by); lang/javascript.py:526 (Index.global_chains); lang/javascript.py:583 (Index.makers); lang/javascript.py:604 (Index.hops) | 0 |
| `Index.bind_entries` | 377-396 | the map's entries, which `receivers` stops at (C34 (3)); generate.py calls this once before any rule is built | build/generate.py:95 (build, via getattr(idx, "bind_entries") at :95); build/overlay_javascript.py:196 (build) | 4 |
| `Index.kind` | 398-399 | (no docstring) | lang/javascript.py:392 (Index.bind_entries); lang/javascript.py:441 (Index.is_value); lang/javascript.py:448 (Index.has_instances); lang/javascript.py:531 (Index.global_chains); lang/javascript.py:585 (Index.makers); lang/javascript.py:588 (Index.makers); lang/javascript.py:608 (Index.hops) | 0 |
| `Index.values` | 401-402 | (no docstring) | lang/javascript.py:450 (Index.has_instances); lang/javascript.py:460 (Index._alias_modules); lang/javascript.py:504 (Index.typed_names); lang/javascript.py:517 (Index._global_type_free); lang/javascript.py:577 (Index.makers); lang/javascript.py:579 (Index.makers); lang/javascript.py:640 (Index.value_spellings); lang/javascript.py:642 (Index.value_spellings); lang/javascript.py:659 (Index.member_aliases) | 0 |
| `Index.flags` | 404-405 | (no docstring) | lang/javascript.py:443 (Index.is_value); lang/javascript.py:450 (Index.has_instances); lang/javascript.py:585 (Index.makers); lang/javascript.py:963 (uses) | 0 |
| `Index.module_of` | 407-408 | (no docstring) | lang/javascript.py:1257 (_fixture_exprs); lang/javascript.py:1292 (_typed_texts); lang/javascript.py:1387 (synth); lang/javascript.py:483 (Index._made_by); lang/javascript.py:486 (Index._made_by); lang/javascript.py:501 (Index.typed_names); lang/javascript.py:536 (Index.global_chains); lang/javascript.py:575 (Index.makers); lang/javascript.py:595 (Index.makers); lang/javascript.py:636 (Index.value_spellings); lang/javascript.py:651 (Index.owner_spellings) | 0 |
| `Index.subtypes` | 410-420 | t and every class or interface below it (the reverse `bases=` closure), sorted | lang/javascript.py:436 (Index.receivers); lang/javascript.py:473 (Index.producers); lang/javascript.py:538 (Index.global_chains); lang/javascript.py:612 (Index.hops); lang/javascript.py:825 (handed_receivers); lang/javascript.py:836 (handed_receivers); tools/recall.py:108 (js_hierarchy) | 1 |
| `Index.receivers` | 422-437 | C34 (3): t, then each subtype s of t with no entry x.m on the way from s up to t (x below t, s at or below x), sorted. | lang/javascript.py:1113 (shapes); lang/javascript.py:1260 (_fixture_exprs); lang/javascript.py:470 (Index.producers); lang/javascript.py:498 (Index.typed_names); lang/javascript.py:547 (Index.value_chains); lang/javascript.py:801 (ctor_receivers); lang/javascript.py:818 (handed_receivers) | 6 |
| `Index.is_value` | 439-443 | a module-level id code can write as an expression | lang/javascript.py:536 (Index.global_chains); lang/javascript.py:585 (Index.makers); lang/javascript.py:595 (Index.makers); lang/javascript.py:653 (Index.owner_spellings) | 0 |
| `Index.has_instances` | 445-450 | an owner whose members are reached on instances: a class or interface, or a variable merged with one (C67: `constructible` or `bases=`) | lang/javascript.py:1089 (shapes); lang/javascript.py:1250 (_fixture_exprs); lang/javascript.py:1290 (_typed_texts); lang/javascript.py:1324 (_typed_reach); lang/javascript.py:1493 (_matchers) | 0 |
| `Index.split_alias` | 452-457 | 'path.posix.join' -> ('path', 'posix.join'); 'path/posix.join' -> ('path/posix', 'join'). | lang/javascript.py:460 (Index._alias_modules); lang/javascript.py:580 (Index.makers); lang/javascript.py:643 (Index.value_spellings); lang/javascript.py:660 (Index.member_aliases) | 0 |
| `Index._alias_modules` | 459-460 | (no docstring) | lang/javascript.py:484 (Index._made_by); lang/javascript.py:487 (Index._made_by) | 0 |
| `Index.producers` | 462-476 | C33: the modules that produce a receiver of t.m: each receiver's module, and the module of each function or method returning one and of each property or variable holding … | lang/javascript.py:1101 (shapes); lang/javascript.py:1255 (_fixture_exprs); lang/javascript.py:1480 (_matchers) | 2 |
| `Index._made_by` | 478-488 | r's module and the modules of what returns or holds an r (with alias modules) | lang/javascript.py:471 (Index.producers); lang/javascript.py:474 (Index.producers) | 0 |
| `Index.typed_names` | 490-507 | the (module, path) a TS annotation names a receiver of t.m by, sorted. | lang/javascript.py:1108 (shapes); lang/javascript.py:1294 (_typed_texts); lang/javascript.py:1326 (_typed_reach); lang/javascript.py:1394 (synth) | 0 |
| `Index._global_type_free` | 509-517 | no row of a module other than globalThis is named `name`, except r and the rows whose global= name it is (the same object, C73) | lang/javascript.py:504 (Index.typed_names); lang/javascript.py:505 (Index.typed_names) | 0 |
| `Index.global_chains` | 519-540 | the bare expressions that hold a value of one of `types` with no import: a global variable typed so (`process`), a language expression (HELD: `import.meta`), or a typed p… | lang/javascript.py:1113 (shapes); lang/javascript.py:1260 (_fixture_exprs); lang/javascript.py:538 (Index.global_chains); lang/javascript.py:547 (Index.value_chains) | 1 |
| `Index.value_chains` | 542-547 | the bare expressions other than t's own spellings that hold the instance-less value t (global_chains over t.m's receivers: `require.main`, `process.mainModule`, `module.p… | lang/javascript.py:1095 (shapes); lang/javascript.py:1252 (_fixture_exprs) | 0 |
| `Index.makers` | 549-598 | C99 (3)(h), (j), (k): the one-expression ways code makes a value of one of `types` -> {kind: {key: {name: id}}}, sorted on use: new {module: {class name: id}} new X(...) … | lang/javascript.py:802 (ctor_receivers); lang/javascript.py:805 (ctor_receivers); lang/javascript.py:827 (handed_receivers); lang/javascript.py:837 (handed_receivers) | 0 |
| `Index.hops` | 600-613 | the properties that hold a value of one of `types` on an object code makes in one expression: ({property name}, {owner and its subtypes}) for the bound forms `$V.signal.t… | lang/javascript.py:803 (ctor_receivers) | 0 |
| `Index.owner` | 615-618 | the owner id of a member (`http.IncomingMessage`), or its module when the member hangs off the module object (`cluster.on`) | lang/javascript.py:1086 (shapes); lang/javascript.py:1247 (_fixture_exprs); lang/javascript.py:1289 (_typed_texts); lang/javascript.py:1323 (_typed_reach); lang/javascript.py:1386 (synth); lang/javascript.py:1480 (_matchers); lang/javascript.py:1492 (_matchers); lang/javascript.py:592 (Index.makers); lang/javascript.py:650 (Index.owner_spellings) | 0 |
| `Index.module_spellings` | 621-630 | the spellings of `module`'s export `path` ("" for the module object) | lang/javascript.py:637 (Index.value_spellings); lang/javascript.py:639 (Index.value_spellings); lang/javascript.py:641 (Index.value_spellings); lang/javascript.py:643 (Index.value_spellings); lang/javascript.py:652 (Index.owner_spellings); lang/javascript.py:660 (Index.member_aliases) | 0 |
| `Index.value_spellings` | 632-644 | the spellings of a module-level id: its own, the module itself when the id is the module's `export =` value (EXPORT_EQUALS), its global= name and each alias | lang/javascript.py:1072 (shapes); lang/javascript.py:1240 (_fixture_exprs); lang/javascript.py:1486 (_matchers); lang/javascript.py:546 (Index.value_chains); lang/javascript.py:654 (Index.owner_spellings) | 0 |
| `Index.owner_spellings` | 646-655 | the spellings of a member's owner written as a value, or of the module object a module-level member hangs off (`cluster.on`); [] when the owner is no value (an interface) | lang/javascript.py:1067 (shapes); lang/javascript.py:1236 (_fixture_exprs) | 0 |
| `Index.member_aliases` | 657-660 | the spellings of each alias path of a member (`process.on`) | lang/javascript.py:1070 (shapes); lang/javascript.py:1238 (_fixture_exprs); lang/javascript.py:1486 (_matchers) | 0 |

## Every top-level declaration

Bold rows are the ones the packet asked to mark. "Test refs" counts references
under `tests/` (mostly tests/tools/test_lang_javascript.py,
test_generate_javascript.py).

| Declaration | Kind | Lines | Purpose | Production callers (file:line (enclosing)) | Test refs |
|---|---|---|---|---|---|
| **`VIA`** | const | 69-69 | default via forms for a JS entry: typed, import, var, ctor (import is a default here, unlike Go/Python) | build/generate.py:107 (build); lang/javascript.py:70 (module); lang/javascript.py:393 (Index.bind_entries); lang/javascript.py:395 (Index.bind_entries); lang/javascript.py:1052 (shapes); lang/javascript.py:1152 (matching); lang/javascript.py:1331 (synth); build/overlay.py:121 (build); build/overlay_javascript.py:214 (build) | 1 |
| `VIA_ENUM` | const | 70-70 | the via values validate.py accepts for javascript (= VIA) | lang/javascript.py:1055 (shapes); lang/javascript.py:1306 (imports_for); lang/javascript.py:1307 (imports_for); build/validate.py:47 (validate) | 0 |
| `KINDS` | const | 72-72 | the seven surface kinds (function, class, interface, method, property, variable, event) | build/surface_javascript.py:96 (parse_line) | 0 |
| `IMPLIED` | const | 77-77 | flag each kind implies (class->constructible, function/method->callable) | build/surface_javascript.py:169 (merge); build/surface_javascript.py:170 (merge) | 0 |
| `VALUES` | const | 80-80 | detail `key=a,b` fields in output order: removed, bases, returns, type | lang/javascript.py:94 (parse_detail); lang/javascript.py:105 (format_detail) | 0 |
| `FLAGS` | const | 81-81 | detail bare flags: callable, constructible, static-mixed | lang/javascript.py:96 (parse_detail); lang/javascript.py:106 (format_detail) | 0 |
| `SPELLINGS` | const | 82-82 | detail spelling fields: global, aliases | lang/javascript.py:94 (parse_detail); lang/javascript.py:107 (format_detail) | 0 |
| `TAIL_FLAGS` | const | 83-83 | trailing detail flags: inherited, deprecated | lang/javascript.py:96 (parse_detail); lang/javascript.py:108 (format_detail) | 0 |
| `parse_detail` | def | 86-100 | `bases=a,b;callable;…` -> ({key: [value, …]}, {flag}); `-` is empty. | lang/javascript.py:339 (Index.__init__); lang/javascript.py:364 (Index._build); lang/javascript.py:1615 (check_entries); lang/javascript.py:1623 (check_entries); build/surface_javascript.py:101 (parse_line); tools/recall.py:61 (forms_for) | 0 |
| `format_detail` | def | 103-109 | the inverse of parse_detail, fields in their fixed order | build/surface_javascript.py:180 (merge) | 0 |
| `EXT` | const | 114-114 | first fixture extension (js) | build/generate.py:193 (build); build/generate.py:201 (build) | 0 |
| `EXTS` | const | 115-115 | fixture extensions, each fixture rendered once per ext (js, ts; C41) | build/generate.py:191 (build); build/generate.py:201 (build) | 0 |
| `FIXTURE_ITEMS` | const | 126-126 | max entries per fixture file (10; engine max_match_per_file guard, C126/C128) | lang/javascript.py:132 (fixture_items) | 3 |
| `fixture_items` | def | 129-132 | the most entries one fixture file of a role holds (generate.py's optional split hook): FIXTURE_ITEMS, whatever the role's rule file size | build/generate.py:142 (build) | 1 |
| `LANGUAGES` | const | 133-133 | rule `languages:` list [typescript, javascript] (C3) | build/generate.py:125 (build); build/overlay_javascript.py:236 (build) | 0 |
| **`BASE_SURFACE`** | const | 134-134 | None: the Node surface is the only one (no base surface merged into Index) | build/generate.py:92 (build); build/generate.py:93 (build) | 0 |
| `WRITE_ROLES` | const | 135-135 | roles whose variable/property entries also match writes (config, sink) | build/generate.py:180 (build); lang/javascript.py:1057 (shapes); lang/javascript.py:1336 (synth); lang/javascript.py:1434 (by_name); build/overlay.py:116 (build); build/overlay_javascript.py:218 (build) | 0 |
| `GLOBAL` | const | 137-137 | the pseudo-module 'globalThis' | lang/javascript.py:475 (Index.producers); lang/javascript.py:502 (Index.typed_names); lang/javascript.py:504 (Index.typed_names); lang/javascript.py:506 (Index.typed_names); lang/javascript.py:515 (Index._global_type_free); lang/javascript.py:532 (Index.global_chains); lang/javascript.py:536 (Index.global_chains); lang/javascript.py:576 (Index.makers); lang/javascript.py:595 (Index.makers); lang/javascript.py:623 (Index.module_spellings); … +11 more | 0 |
| `MEMBER_KINDS` | const | 138-138 | kinds that are members of an owner (method, property, event) | lang/javascript.py:1064 (shapes); lang/javascript.py:1233 (_fixture_exprs); lang/javascript.py:1287 (_typed_texts); lang/javascript.py:1339 (synth); lang/javascript.py:1486 (_matchers); lang/javascript.py:1493 (_matchers); tools/recall.py:314 (main) | 0 |
| `EMITTER` | const | 139-139 | listener-registration method names (on, once, addListener, prepend*) | lang/javascript.py:840 (handed_receivers); lang/javascript.py:978 (_on); lang/javascript.py:1420 (_regex_of) | 0 |
| **`SCHEME_ONLY`** | const | 142-142 | modules declared only as `node:<m>`; a bare spelling is another package | lang/javascript.py:302 (_quoted); lang/javascript.py:309 (module_regex); lang/javascript.py:310 (module_regex) | 0 |
| `RESERVED` | const | 143-146 | JS reserved words, never written as an identifier in a pattern | lang/javascript.py:570 (Index.makers); lang/javascript.py:610 (Index.hops); lang/javascript.py:628 (Index.module_spellings); lang/javascript.py:900 (typed_types); lang/javascript.py:1298 (_typed_texts); build/overlay_javascript.py:99 (check_name) | 1 |
| `IDENT` | const | 147-147 | JS identifier regex | lang/javascript.py:570 (Index.makers); lang/javascript.py:610 (Index.hops); lang/javascript.py:628 (Index.module_spellings); lang/javascript.py:900 (typed_types); lang/javascript.py:947 (_access); lang/javascript.py:1298 (_typed_texts); build/overlay_javascript.py:99 (check_name) | 1 |
| **`HANDED_OUT`** | const | 159-185 | {handed-out class: holder classes} whose maker callback/event hands it out (http request/response, sockets, http2) | lang/javascript.py:472 (Index.producers); lang/javascript.py:819 (handed_receivers); lang/javascript.py:821 (handed_receivers); lang/javascript.py:824 (handed_receivers) | 0 |
| `HANDED_OWN` | const | 191-191 | handed-out classes whose callback form takes the holder's own makers only (net.Socket, tls.TLSSocket) | lang/javascript.py:473 (Index.producers); lang/javascript.py:825 (handed_receivers) | 0 |
| `HANDED_FACETS` | const | 197-204 | {class: {facet: holders}}: per-facet holder restriction for two-meaning classes (IncomingMessage, ServerHttp2Stream) | lang/javascript.py:823 (handed_receivers) | 0 |
| **`HANDED_PARAM`** | const | 208-210 | callback parameter index each handed-out class arrives in | lang/javascript.py:822 (handed_receivers) | 0 |
| **`HANDED_EVENTS`** | const | 217-231 | {class: {holder: events}}: listener events of a made holder that pass the class | lang/javascript.py:833 (handed_receivers) | 0 |
| `SOCKET` | const | 237-237 | 'net.Socket', root of the TERMINALS cut in Index.receivers | lang/javascript.py:429 (Index.receivers) | 0 |
| `TERMINALS` | const | 238-238 | tty.ReadStream/WriteStream: subtypes of net.Socket a socket member does not reach | lang/javascript.py:429 (Index.receivers); lang/javascript.py:432 (Index.receivers) | 0 |
| **`NO_IMPORT_FORM`** | const | 248-258 | {id: reason}: entries whose import form is not written (fs.WriteStream.write, http.IncomingMessage.headers); they get cast and handed forms instead | lang/javascript.py:264 (_via); lang/javascript.py:1106 (shapes) | 1 |
| `_via` | def | 261-264 | the forms an entry's rule and fixtures use: its `via`, less the import form for an entry of NO_IMPORT_FORM | lang/javascript.py:1062 (shapes); lang/javascript.py:1232 (_fixture_exprs) | 0 |
| `HELD` | const | 272-272 | language expressions holding a surface type with no row ({globalThis.ImportMeta: (import.meta,)}) | lang/javascript.py:529 (Index.global_chains) | 0 |
| `EXPORT_EQUALS` | const | 282-285 | {module: id} of a module's `export =` value (assert, events, stream, ...) | lang/javascript.py:638 (Index.value_spellings) | 0 |
| `rule_id_part` | def | 288-293 | C62: a JS id encoded injectively into [A-Za-z0-9_-]: `.` -> `-`, and `_` escapes the rest (`__` `_`, `_s` `/`, `_d` `-`, `_c` `:`, `_p` `%`, `_D` `$`, `_x<hex>_` anything… | build/generate.py:80 (rule_id); build/overlay_javascript.py:232 (build); build/overlay_javascript.py:234 (build) | 0 |
| `_mangle` | def | 296-297 | (no docstring) helper | lang/javascript.py:756 (producer_texts); lang/javascript.py:773 (producer_regex); lang/javascript.py:1187 (_texts); lang/javascript.py:1295 (_typed_texts); lang/javascript.py:1476 (_matchers); lang/javascript.py:1551 (render) | 0 |
| `_quoted` | def | 300-302 | the fixture's module string: `node:` when asked for or scheme-only | lang/javascript.py:1195 (_texts); lang/javascript.py:1197 (_texts); lang/javascript.py:1201 (_texts); lang/javascript.py:1207 (_texts); lang/javascript.py:1209 (_texts); lang/javascript.py:1553 (render); lang/javascript.py:1554 (render); lang/javascript.py:1556 (render); lang/javascript.py:1558 (render) | 0 |
| **`module_regex`** | def | 305-316 | the `$S` regex for an import of any of `modules` (bare or `node:`; the scheme-only ones `node:` only). | lang/javascript.py:685 (_regex) | 0 |
| `Spelling` | const | 321-321 | namedtuple(form, module, path): one way code writes an id | lang/javascript.py:624 (Index.module_spellings); lang/javascript.py:625 (Index.module_spellings); lang/javascript.py:629 (Index.module_spellings); lang/javascript.py:630 (Index.module_spellings) | 0 |
| **`Index`** | class | 328-660 | The class hierarchy of one surface (`bases=`), and for the generator its producers (`returns=`), holders (`type=`), spellings (`global=`, `aliases=`) and receivers (C33, … | build/generate.py:94 (build); lang/javascript.py:1609 (check_entries); build/overlay_javascript.py:194 (build); build/surface_javascript.py:140 (merge); tools/recall.py:100 (js_hierarchy); tools/recall.py:308 (main) | 5 |
| `_join` | def | 663-666 | `head.path`, or `head` alone for the module object itself (path "": a member of a module object is `$M.fork`, never `$M..fork`, C99 (3)(e)) | lang/javascript.py:883 (expression); lang/javascript.py:885 (expression); lang/javascript.py:1206 (_texts); lang/javascript.py:1207 (_texts); lang/javascript.py:1209 (_texts) | 0 |
| `_unique` | def | 669-675 | (no docstring) helper | lang/javascript.py:644 (Index.value_spellings); lang/javascript.py:659 (Index.member_aliases) | 0 |
| `_inside` | def | 680-681 | (no docstring) helper | lang/javascript.py:691 (import_guard); lang/javascript.py:692 (import_guard); lang/javascript.py:693 (import_guard); lang/javascript.py:717 (_bound_maker); lang/javascript.py:718 (_bound_maker); lang/javascript.py:734 (producer_patterns); lang/javascript.py:792 (_bound); lang/javascript.py:846 (_ns_guard); lang/javascript.py:847 (_ns_guard); lang/javascript.py:861 (_destructured); … +6 more | 0 |
| `_regex` | def | 684-685 | (no docstring) helper | lang/javascript.py:694 (import_guard); lang/javascript.py:733 (producer_patterns); lang/javascript.py:734 (producer_patterns); lang/javascript.py:735 (producer_patterns); lang/javascript.py:737 (producer_patterns); lang/javascript.py:874 (expression); lang/javascript.py:876 (expression); lang/javascript.py:879 (expression); lang/javascript.py:881 (expression); lang/javascript.py:883 (expression); … +4 more | 0 |
| **`import_guard`** | def | 688-694 | C33: any import of one of `modules` earlier in the file or block: every ES form and every `require` (slice-5.md) | lang/javascript.py:1104 (shapes) | 0 |
| `_names` | def | 697-700 | `mv` bound to one of `names` | lang/javascript.py:732 (producer_patterns); lang/javascript.py:741 (producer_patterns); lang/javascript.py:743 (producer_patterns); lang/javascript.py:805 (ctor_receivers); lang/javascript.py:840 (handed_receivers) | 0 |
| `_bound_maker` | def | 703-718 | $PA, the local name, bound to the export $PN of the module $S: `import { $PN as $PA }`, `{ $PN }` or `{ $PN: $PA }` destructured from `require($S)`, or the member alias `… | lang/javascript.py:735 (producer_patterns) | 0 |
| **`producer_patterns`** | def | 721-744 | [(expression, [guard clauses])] that make a value in one expression, from Index.makers: a module's class or function by name through the module binding, bare under its ow… | lang/javascript.py:827 (handed_receivers); lang/javascript.py:837 (handed_receivers); lang/javascript.py:1118 (shapes) | 0 |
| `producer_texts` | def | 747-763 | [(fixture text, import needs)]: one maker of each kind of producer_patterns that a fixture writes (through `ns_<module>` or the global name; the bare and inline forms are… | lang/javascript.py:1266 (_fixture_exprs) | 0 |
| `producer_regex` | def | 766-781 | the regex of every fixture text producer_texts could write for `makers` (any maker of each kind, not only the one written), or None | lang/javascript.py:1496 (_matchers) | 0 |
| `_bound` | def | 784-795 | the bound ctor form's guard: $V made by `p` (under its guard `gp`), and not assigned anything else since (code review finding 2 at 11ee1b6). | lang/javascript.py:838 (handed_receivers); lang/javascript.py:926 (cast_receivers); lang/javascript.py:1120 (shapes) | 0 |
| **`ctor_receivers`** | def | 798-806 | [(chain, makers, extra guard)] of the ctor form of t.m: the receivers made directly, and those held in a property (`.$HP`) of an object made | lang/javascript.py:1117 (shapes); lang/javascript.py:1263 (_fixture_exprs); lang/javascript.py:1494 (_matchers) | 0 |
| **`handed_receivers`** | def | 809-841 | [(receiver expression, [guard clauses])] of the receivers of t.m that a holder class hands out through a callback (HANDED_OUT, HANDED_PARAM): `$V`, the parameter of a fun… | lang/javascript.py:1123 (shapes) | 0 |
| `_ns_guard` | def | 844-847 | $M bound to the module: a namespace or default import, or a require alias | lang/javascript.py:718 (_bound_maker); lang/javascript.py:733 (producer_patterns); lang/javascript.py:881 (expression); lang/javascript.py:883 (expression) | 0 |
| `KEYWORDS` | const | 850-850 | declaration keywords const, let, var | lang/javascript.py:713 (_bound_maker); lang/javascript.py:714 (_bound_maker); lang/javascript.py:715 (_bound_maker); lang/javascript.py:716 (_bound_maker); lang/javascript.py:858 (_destructured); lang/javascript.py:860 (_destructured) | 0 |
| `_destructured` | def | 853-861 | `{ head: $F }` (or the shorthand `{ head }`) destructured from `source` in a const, let or var declaration: the `const` pattern matched no `let` and no top-level `var` (s… | lang/javascript.py:879 (expression); lang/javascript.py:881 (expression) | 0 |
| `expression` | def | 864-886 | (pattern expression, [guard clauses]) of a spelling. | lang/javascript.py:1068 (shapes); lang/javascript.py:1075 (shapes) | 0 |
| `typed_types` | def | 889-903 | [(type text, [guard clauses])] that name the type `module`.`path` in TS: through a namespace, default or require binding `$TQ`, a named import, or a named import `as $TY`… | lang/javascript.py:912 (typed_receivers); lang/javascript.py:926 (cast_receivers) | 0 |
| `typed_receivers` | def | 906-912 | [(receiver expression, [guard clauses])] that name a value of type `module`.`path` in TS (code review finding 1). | lang/javascript.py:1109 (shapes) | 0 |
| `cast_receivers` | def | 915-926 | [(receiver expression, [guard clauses])] of a variable set from a cast to the type (`const d = make() as unknown as WriteStream`, verdaccio packages/logger/src/prettify.t… | lang/javascript.py:1109 (shapes) | 0 |
| `_decoded` | def | 929-933 | C40's percent-encoding undone: `%3Aauthority` -> ':authority'. | lang/javascript.py:938 (_event_key); lang/javascript.py:949 (_access) | 0 |
| `_event_key` | def | 936-938 | `event:test%3Acomplete` -> 'test:complete' (C40's percent-encoding undone) | lang/javascript.py:965 (uses); lang/javascript.py:1224 (_use_lines); lang/javascript.py:1421 (_regex_of) | 1 |
| `_access` | def | 941-958 | the member access text of a member name (C105): `.name` for an identifier; bracket access on the decoded name otherwise, `[0]` for a non-negative integer, `[':authority']… | lang/javascript.py:988 (not_assigned); lang/javascript.py:1028 (_member_expr); lang/javascript.py:1414 (_regex_of); lang/javascript.py:1416 (_regex_of) | 3 |
| `uses` | def | 961-974 | [(form, use(expr) -> pattern text)] of an id: call, new, read, event (C68, C79) | lang/javascript.py:391 (Index.bind_entries); lang/javascript.py:1059 (shapes); lang/javascript.py:1142 (receiver_forms); lang/javascript.py:1144 (receiver_forms); lang/javascript.py:1241 (_fixture_exprs); lang/javascript.py:1311 (_forms); lang/javascript.py:1337 (synth); lang/javascript.py:1451 (_matchers) | 0 |
| `_on` | def | 977-978 | (no docstring) helper | lang/javascript.py:1014 (_core) | 0 |
| `not_assigned` | def | 981-993 | a property READ is not the same property ASSIGNED: the assignment target is excluded and a read on its right-hand side restored (python.py's form, measured on JS in slice… | lang/javascript.py:1016 (_core); lang/javascript.py:1146 (receiver_forms); build/overlay.py:124 (build) | 0 |
| `literal_call` | def | 996-1001 | the call (or `new`) of `expr` with a string literal at each position in `args`, an entry's skip_literal (`"..."` matches '', "" and a template literal with no substitutio… | lang/javascript.py:1012 (_core) | 0 |
| `_core` | def | 1004-1017 | one use of `expr` as a matching clause; `guard` is the branch's guard, which _branch adds around it and a property read's restore repeats. | lang/javascript.py:1080 (shapes); lang/javascript.py:1097 (shapes); lang/javascript.py:1105 (shapes); lang/javascript.py:1111 (shapes); lang/javascript.py:1115 (shapes); lang/javascript.py:1122 (shapes); lang/javascript.py:1125 (shapes); lang/javascript.py:1141 (receiver_forms); lang/javascript.py:1148 (receiver_forms) | 0 |
| `_branch` | def | 1020-1023 | (no docstring) helper | lang/javascript.py:1083 (shapes); lang/javascript.py:1105 (shapes); lang/javascript.py:1111 (shapes); lang/javascript.py:1122 (shapes); lang/javascript.py:1125 (shapes); lang/javascript.py:1141 (receiver_forms); lang/javascript.py:1148 (receiver_forms) | 0 |
| `_member_expr` | def | 1026-1028 | the expression of member sym on `receiver` (an event is matched on the receiver) | lang/javascript.py:1069 (shapes); lang/javascript.py:1097 (shapes); lang/javascript.py:1099 (shapes); lang/javascript.py:1111 (shapes); lang/javascript.py:1115 (shapes); lang/javascript.py:1120 (shapes); lang/javascript.py:1121 (shapes); lang/javascript.py:1125 (shapes); lang/javascript.py:1143 (receiver_forms); lang/javascript.py:1237 (_fixture_exprs); … +7 more | 0 |
| `_not_qualifier` | def | 1031-1039 | a global value read `e` (`process`, `globalThis.process`) is no point where it is the object of a member access (`process.env`), in either spelling: C101 took a bare glob… | lang/javascript.py:1082 (shapes) | 0 |
| `_alias_ok` | def | 1042-1049 | whether sym's own spellings take the member alias (C99 (3)(g)): only when every use is a call or `new`, so the alias line itself (a read of the value) is no use. | lang/javascript.py:1073 (shapes); lang/javascript.py:1241 (_fixture_exprs) | 0 |
| **`shapes`** | def | 1052-1126 | the pattern-either branches of one id under one label | lang/javascript.py:1154 (matching) | 0 |
| **`receiver_forms`** | def | 1129-1149 | js-map slice 11 (C111 (3)): the member forms `shapes` writes for one surface item, on the receiver `$R`, as matching clauses with `guard` (the overlay's metavariable-rege… | build/overlay_javascript.py:222 (build); build/overlay_javascript.py:225 (build) | 0 |
| `matching` | def | 1152-1155 | The rule's matching body: one per (entry, label). | build/generate.py:111 (build) | 0 |
| `qualifier` | def | 1175-1178 | the name a need binds in the fixture: a named import binds its head, so two modules' `join` never meet in one file; the others bind unique names | build/generate.py:161 (build) | 0 |
| `_texts` | def | 1181-1210 | [(setup lines, expression text, needs)] that write one spelling in a fixture; `alias` as in expression() | lang/javascript.py:1237 (_fixture_exprs); lang/javascript.py:1243 (_fixture_exprs); lang/javascript.py:1489 (_matchers) | 0 |
| `_use_lines` | def | 1213-1226 | the fixture statements of one use form on an expression | lang/javascript.py:1346 (synth); lang/javascript.py:1363 (synth); lang/javascript.py:1369 (synth) | 0 |
| `_fixture_exprs` | def | 1229-1269 | [(setup, expression text, needs, spelling form)] a fixture exercises in the body zone: every spelling, the import-guarded receiver, the global chains | lang/javascript.py:393 (Index.bind_entries); lang/javascript.py:1306 (imports_for); lang/javascript.py:1341 (synth); lang/javascript.py:1351 (synth); lang/javascript.py:1356 (synth); lang/javascript.py:1453 (_matchers) | 0 |
| `_unique_texts` | def | 1272-1280 | one fixture body per written text: `Buffer.compare` is both the global and `import { Buffer } from 'buffer'`'s spelling | lang/javascript.py:1244 (_fixture_exprs) | 0 |
| `_typed_texts` | def | 1283-1301 | [(written type, needs, (module, path))] the typed fixture lines of sym use: its owner named through each import form of its module, or a free globalThis name with no impo… | lang/javascript.py:1307 (imports_for); lang/javascript.py:1365 (synth) | 0 |
| `imports_for` | def | 1304-1307 | every import need a fixture for sym may use, whatever its via | build/generate.py:160 (build) | 0 |
| `_forms` | def | 1310-1311 | (no docstring) helper | lang/javascript.py:1324 (_typed_reach) | 0 |
| `_typed_reach` | def | 1314-1328 | the other entries of the role whose typed form matches a receiver named `named` ((module, path), through an import of the module, or a globalThis name) on sym's member: s… | lang/javascript.py:1382 (synth); lang/javascript.py:1393 (synth) | 0 |
| `synth` | def | 1331-1397 | Fixture material for one (id, label): (bodies, decls). | build/generate.py:174 (build) | 0 |
| `LITERAL_ARG0` | const | 1401-1401 | regex: a string literal first argument (C94 skip_literal) | lang/javascript.py:1411 (_regex_of) | 0 |
| `_regex_of` | def | 1404-1428 | the text one use form of sym's rule matches in a fixture line, on the literal expression `expr`, or on any receiver when `expr` is None (the import-guarded `$X`); `args` … | lang/javascript.py:1461 (_matchers); lang/javascript.py:1466 (_matchers); lang/javascript.py:1476 (_matchers); lang/javascript.py:1477 (_matchers); lang/javascript.py:1478 (_matchers); lang/javascript.py:1481 (_matchers); lang/javascript.py:1499 (_matchers); lang/javascript.py:1500 (_matchers) | 0 |
| `by_name` | def | 1431-1434 | The role's entries for name_hits: [(sym, write, via)]. | build/generate.py:150 (build) | 2 |
| `_matchers` | def | 1437-1502 | [(regex, guard modules or None, binder regex or None)] of one entry's rule on fixture text: each spelling written with no import (a global, a chain), every module spellin… | lang/javascript.py:1523 (name_hits) | 0 |
| `_packages` | def | 1505-1509 | the module names of the surface (cached on the index) | lang/javascript.py:1468 (_matchers) | 0 |
| `name_hits` | def | 1512-1523 | Ids in `by` whose rule also matches this fixture line: a global or chain spelling written in it, a guarded member on any receiver in a file importing one of its modules, … | build/generate.py:179 (build); lang/javascript.py:1378 (synth) | 2 |
| `render` | def | 1526-1584 | JS or TS source for one fixture file (C41). | build/generate.py:194 (build); build/generate.py:195 (build) | 0 |
| `_labels` | def | 1589-1590 | (no docstring) helper | lang/javascript.py:1618 (check_entries); lang/javascript.py:1619 (check_entries); lang/javascript.py:1620 (check_entries); lang/javascript.py:1630 (check_entries) | 0 |
| `_shown` | def | 1593-1594 | (no docstring) helper | lang/javascript.py:1619 (check_entries); lang/javascript.py:1620 (check_entries); lang/javascript.py:1630 (check_entries) | 0 |
| `parent_entry` | def | 1597-1601 | the entry an inherited row `api` inherits from: the same member on the nearest ancestor of its owner (Index.ancestors order) that has an entry; None | lang/javascript.py:1617 (check_entries); lang/javascript.py:1625 (check_entries) | 0 |
| `check_entries` | def | 1604-1632 | js-map C34 (2), for validate.py: an `inherited` row whose parent entry (parent_entry) has other labels needs a `differs:` reason; an `inherited` row an exclusion covers w… | build/validate.py:62 (validate) | 0 |

## Limitations

- Callers are syntactic references, not resolved calls; `lg.X` sites are
  shared with the Go, Python and Java modules.
- Docstring purposes are each declaration's first sentence, truncated at 170 chars.
- Not run: generate, check, any test. SMTC receipt: no leg run (UNHEALTHY per packet;
  native fallback recorded above).
