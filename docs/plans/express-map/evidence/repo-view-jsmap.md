# Repo view: tools/oracle/javascript/jsmap.js

Gate 3 grounding for express-map (02-architecture.md approved). Read-only view of
`tools/oracle/javascript/jsmap.js` at branch `express-map`, 1,841 lines,
sha256 `e14cf1dbc013718acaec088e6d6772aac95d34e8a7ed7c1ea0b013a505968eac`, last
changed by commit `fc8e03e` (js-map slice 14). The file is unmodified in the working tree.

Method: manual. SMTC was UNHEALTHY per the dispatching packet, so its daemon was not
started. The evidence comes from `grep -n` over declaration shapes and the identifier list,
plus a full read of lines 1-1841. Nothing was executed (no node, no make). Tier: Manual.
Line numbers are 1-based.

## CLI (header 1-71, `USAGE` 1820-1822, `main` 1824-1833, top-level try 1835-1841)

| mode | flags (all `--k v` pairs, `parseArgs` refuses unknown or repeated flags) | function |
|---|---|---|
| `oracle` | `--tool DIR --surface FILE --root DIR --files LIST --deps DIR` required; `--paths FILE` optional | `oracle` 228 |
| `surface` | `--tool DIR --node {22\|24\|26}` | `surface` 1310 |
| `runtime` | `--tool DIR` | `runtime` 1649 |
| `anchors` | `--tool DIR --root DIR --files LIST` | `anchors` 1800 |
| `builtins` | `--tool DIR --surface FILE` | `builtins` 506 |

Exit codes: 0 (stdout written only on success), 1 (`Refused(1)` or an internal error),
2 (usage), 3 (`guard`: an environment variable other than PATH/HOME/LANG, or node is
not v26.7.0), 4 (`loadTool`: the tool package is missing or has the wrong version).
Stderr goes through `ascii()`.

Outside callers (grep, not exhaustive): the Makefile `regress-javascript` target runs
`jsmap oracle ... --deps "$(JS_DEPS)/$c" [--paths $(JS_PATHS)/$c.json]` and `jsmap anchors`
(Makefile 413-426). `build/surface_javascript.py` runs `surface` and `runtime`.
`tools/recall.py` reads the oracle output, `tools/feed.py` reads `anchors`, and
`build/overlay_javascript.py` reads `#fact`. `docs/plans/js-map/evidence/feasibility-js.py`
and the tests `tests/tools/test_jsmap.py`, `test_feed`, `test_jsdeps`,
`test_lang_javascript` and `test_recall` also call or read it.

## Top-level declarations

Marks: **[P]** consults pinned-declaration membership (`pinned`, `pinnedFile`,
`ids.pinned`, `fromDeps`, `where`, or the lib closure). **[C]** walks a receiver, owner or
type chain.

| lines | declaration | purpose | callers in file |
|---|---|---|---|
| 73-75 | `fs`, `path`, `nodeModule` | the Node built-ins it requires | everywhere |
| 77 | `NODE_VERSION = 'v26.7.0'` | the only node version allowed | `guard` |
| 78 | `TS_VERSION = '6.0.3'` | the TypeScript version, checked twice | `loadTool` |
| 79 | `TYPINGS = {'@types/node':'26.6.4','types-node-22':'22.20.5','types-node-24':'24.19.1'}` | each typings package's folder name under `node_modules` and its required version | `loadTool`, `surface` (1317) |
| 83 | `ALLOWED_ENV` | PATH, HOME, LANG | `guard` |
| 86 | `PLATFORM_ENV` | `__CF_USER_TEXT_ENCODING` on darwin | `guard` |
| 87 | `SUBSCRIBE` | on/once/addListener/prepend* | `sitesOf` 977, `surface` 1557 |
| 93 | `UNPRINTABLE` | Cc/Cf/Zl/Zp, which are fatal in a path or id | `readList`, `oracle.display`, `surface`, `runtime` |
| 94 | `NO_DEFAULT_LIB` | `/// <reference no-default-lib>` | `oracle` 423 |
| 96-98 | `class Refused` | an Error that carries an exit code | everywhere |
| 101-105 | `guard()` | the environment and node-version guard (C27) | `main` |
| 107-116 | `parseArgs(argv, known, required)` | flag pairs | `oracle`, `builtins`, `surface`, `runtime`, `anchors` |
| 118 | `inside(p, base)` | a path-prefix test | `loadTool`, `readPaths`, `readList`, `oracle`, `libClosure`, `builtins`, `surface` |
| 121-145 | **`loadTool(dir)`** | the tool package and its version checks (C48), see below | `oracle`, `builtins`, `surface`, `runtime`, `anchors` |
| 148-159 | `readSurface(file)` | the surface TSV (5 fields) -> a Set of ids | `oracle`, `builtins` |
| 161-166 | `realDir(p, what)` | a real directory or `Refused(1)` | `oracle` (root, deps), `anchors` |
| 171 | `PACKAGE_NAME` | the npm name regex | `readPaths` |
| 173-174 | `SOURCE_EXT`, `DECLARATION_EXT` | which files `--paths` may name | `readPaths` |
| 175-190 | `readPaths(file, root)` | the `--paths` workspace map (C23, C93) | `oracle` |
| 194-199 | `escapeField(text)` | escapes a TSV field | `oracle` (`#unresolved`) |
| 206-226 | `readList(file, root)` | `--files` -> {roots, missing}, refuses zero work | `oracle`, `anchors` |
| 228-470 | **`oracle(argv)`** [P] | jailed program, checks, then `sitesOf` and `factsOf` per root file | `main` |
| 474-493 | `libClosure(ts, tsLib)` [P] | `lib.esnext.d.ts` and the closure of its `/// <reference lib>` refs, by real path | `oracle` 397, `builtins` 551 (**not** `surface`) |
| 506-584 | `builtins(argv)` [P] | the surface's `globalThis.*` ids whose declarations all lie in the lib closure (C102) | `main` |
| 587-712 | **`idRule(ts, checker, program, pinnedFile)`** [P] | the shared id rule (C40, C60, C61, C67, C72) | `oracle` 411, `surface` 1391 |
| 719-1038 | **`sitesOf(ts, checker, sf, ids, surface, counts, file, lineOf, fromDeps)`** [P][C] | site tuples `[id, form, node, esc, framework, subject, lits]` | `oracle` 446 |
| 1059-1060 | `FACT_SEGMENTS = 8`, `FACT_BYTES = 256` | the fact-name limits | `factName` |
| 1062-1066 | `IDENT`, `RESERVED` | mirror `build/lang/javascript.py`'s versions (T90c) | `factName` |
| 1070-1079 | `chainOf(ts, n)` | segments of an identifier, or of a property chain rooted at an identifier or `this` | `factsOf` |
| 1082-1087 | `factName(segs)` | the chain predicate, or null | `factsOf` |
| 1089-1282 | **`factsOf(ts, checker, sf, ids, surface, owners, found, counts, file, lineOf)`** [P][C] | `#fact receiver/call` lines for the overlay (C107, C108, C111) | `oracle` 462 |
| 1286-1288 | `ascii(text)` | stderr escaping | top-level catch 1839 |
| 1291-1298 | `encodeKey(k)` | percent-encodes outside `[A-Za-z0-9_$-]` (C40) | `idRule.nameOf`, `builtins.members`, `sitesOf` (761, 810, 980), `surface` (1538, 1553) |
| 1305 | `LINES = {22:'types-node-22', 24:'types-node-24', 26:'@types/node'}` | `--node` -> package | `surface` |
| 1306-1307 | `KIND_RANK`, `IMPLIED` | how `surface` collapses rows | `surface` |
| 1308 | `INTERNAL_EMITTER = 'events.InternalEventEmitter'` | the generic emitter owner (C32) | `sitesOf` (800, 808), `factsOf` 1179, `surface` (1553, 1565) |
| 1310-1642 | **`surface(argv)`** [P][C] | one Node line's rows `id kind module detail` | `main` |
| 1649-1665 | `runtime(argv)` | `module export` per own enumerable export of each built-in (C59) | `main` |
| 1675-1676 | `NAME_CAP`, `CUT_MARK` | anchor-name truncation | `printName` |
| 1680-1690 | `escapedUnits(text)` | JSON-escaped printed units | `printName` |
| 1692 | `HIGH_ESCAPE`, `LOW_ESCAPE` | keep a surrogate pair together when cutting | `printName` |
| 1698-1706 | `printName(n)` | the anchor's printed name | `spansOf` |
| 1708-1713 | `scriptKind(ts, file)` | TS/TSX/JSX/JS by extension | `spansOf` |
| 1715-1798 | `spansOf(ts, text, file)` | function-like spans, parse only, no checker | `anchors` |
| 1800-1818 | `anchors(argv)` | anchor TSV plus `#count anchor-failure` | `main` |
| 1820-1822 | `USAGE` | the usage text | `main` |
| 1824-1833 | `main(argv)` | `guard()` then the mode dispatch | top level 1836 |

`encodeKey` (1291) and `INTERNAL_EMITTER` (1308) are declared after the functions that use
them. They are only read at run time, after module load.

## loadTool / TYPINGS (121-145)

- `root = realpathSync(--tool)` (else exit 4) and `nm = root/node_modules`.
- `under(rel)` (125-130): the real path of `nm/rel`, which must stay inside `nm` (exit 4 otherwise).
- `version(rel)` (131-136): `JSON.parse(under(rel)/package.json).version`.
- The order is: `typescript` must equal `TS_VERSION`, then each `[rel, want]` of
  `TYPINGS` must equal `want`. That covers `@types/node` = 26.6.4, `types-node-22` = 22.20.5
  and `types-node-24` = 24.19.1. The lookup is by folder name, so the npm aliases are
  checked by their alias directory.
- Only after these checks does it `require(under('typescript')/lib/typescript.js)` and
  re-check `ts.version === TS_VERSION` (142).
- Return value: `{root, nm, ts, typesNode: typings['@types/node'], typings: {rel -> real dir}, tsLib: under('typescript')/lib}`.
- Not checked: `undici-types` (any copy) and the package-lock integrity. `npm ci` from the
  lock enforces those (see repo-view-tool-package.md).

## oracle (228-470): nested declarations

| lines | name | marks | purpose / callers |
|---|---|---|---|
| 237 | `owners` | | surface ids cut before their last `.`. Passed to `factsOf` (C111 (8)(a)) |
| 238 | `workspace` | | `readPaths` result, used by the resolver at 353 |
| 242-286 | `jail`, `ancestors`, `realOf`, `allowed`, `upwardWalk`, `probe`, `read` | | the jailed host (C23, C49): root, deps, tool.nm |
| 288-294 | `options` | | `types:['node']`, `typeRoots:[tool.nm/@types]`, `lib:['lib.esnext.d.ts']`, NodeNext, `maxNodeModuleJsDepth:0`, `libReplacement:false` |
| 300-312 | `dropLibReferences` | | drops `/// <reference lib>` outside tool.root and counts `lib-reference` |
| 313-327 | `host` | | wraps the base host's file and directory calls with `probe` and `read` |
| 329-339 | `bareHost`, `depsNm`, `bareHosts` | | resolves a bare specifier only under one node_modules (tool.nm or deps/node_modules) |
| 341-368 | `host.resolveModuleNameLiterals` | | builtin -> ambient. Relative -> normal. Workspace hit -> that file. Else a tool file or an `@types/node...` spec -> tool.nm, everything else -> `deps/node_modules`. Records `#unresolved` |
| 370-377 | `display` | | the file column |
| 378 | `lineOf` | | 1-based line, passed to `sitesOf` and `factsOf` |
| 386-392 | **`typingsRoots`** | [P] | every source file's real path matched against `/^(.*\/node_modules\/(?:@types\/node\|types-node-\d+))\//`. Exactly one root, equal to `tool.typesNode` (@types/node 26.6.4), else exit 1 |
| 393-402 | lib checks | [P] | `lib.esnext.d.ts` present. The program's lib files must equal `libClosure` exactly |
| 405-410 | **`pinnedFile(sf)`** | [P] | `inside(realOf(sf), tool.typesNode) \|\| closure.has(real)`, cached. Pinned means @types/node 26 or the lib closure. Not types-node-22/24, not deps |
| 411 | `ids = idRule(..., pinnedFile)` | [P] | |
| 412-416 | **`fromDeps(sf)`** | [P] | `inside(realOf(sf), deps)`, cached. Passed to `sitesOf` |
| 419-432 | augmentation loop | [P] | for each non-pinned, non-tool file: counts `no-default-lib`, `declare-global`, and `declare-module` of a builtin |
| 435-463 | root-file loop | | `error-file`/`semantic-file` counts, `#file`, then `sitesOf`. Each site -> `id form file line`. `framework` -> `#framework`. `#literal` per (id, line) intersection. Then `factsOf` |
| 465-469 | output | | `#node`, `#typings ts/@types-node-version`, then the sorted body |

## idRule (587-712): the shared id rule

Returns `{pinned, resolve, ofSymbol, ofDecl, ofOwner, isMemberOwner, soleVar, aliasTarget, moduleObject, elidedStatic}` (711).

| lines | name | marks | purpose | callers |
|---|---|---|---|---|
| 589 | **`pinned(d)`** | [P] | `d && pinnedFile(d.getSourceFile())` | `aliasTarget`, `ofSymbol`, and through `ids.pinned` in `sitesOf`, `factsOf`, `surface` |
| 590 | `resolve(s)` | | follows an alias | throughout |
| 591 | `strip(m)` | | drops `node:` | `container` |
| 594 | `nameOf(d)` | | `encodeKey(name.text)` for an identifier, string, private or numeric name | `ofDecl` |
| 597-601 | `exportEquals(m)` | | the identifier of `export = X` in a module body | `container` |
| 603-613 | **`container(d)`** | | **the id rule's module naming.** Walks the ancestors of `d`. Namespace names are prepended. A `declare global` stops at `mod = 'globalThis'`. A string-literal `declare module "X"` sets `mod = strip(X)` and `exportEq`. The default is `globalThis` | `pathId`, `moduleObject`, `elidedStatic`, `aliasTarget`, `ofDecl` 704 |
| 614-619 | `pathId(d, name)` | | `${mod}.${names.join('.')}`. C60 drops a leading namespace equal to the `export =` name | `ofOwner`, `ofDecl` |
| 623-627 | `moduleObject(d)` | | a var that is its module's `export =` target. Its id is the bare module name (no row) | `ofDecl`, `surface.topVar` |
| 629-634 | `elidedStatic(d)` | | a static of the module's `export =` class -> `mod.name` | `ofDecl`, `surface.membersOf` |
| 636-651 | **`soleVar(sym)`** | [P] | builds a lazy index of the var declarations a type reference names, **only in `pinnedFile` files** (647). Returns the single var, or null (C67 (1)) | `ofOwner`, `surface.staticSide` |
| 653-661 | `aliasTarget(d)` | [P] | a global `var X: typeof M.X` (conditional: false branch) -> M.X's symbol when that symbol is pinned (C67 (2)) | `ofDecl`, `surface.topVar` |
| 662-673 | **`ofSymbol(sym)`** | [P] | filters `sym.declarations` to pinned ones and ranks class < var < interface < other. Then `ofDecl(first)`, with a cycle-safe cache | everywhere an id is named |
| 674 | `isMemberOwner(o)` | | a class, interface or type literal | `ofDecl`, `sitesOf` |
| 675-686 | `ofOwner(o)` | | class -> pathId. Interface -> `soleVar` decl id, else pathId. Type literal -> its var/property/alias holder | `ofDecl`, `sitesOf`, `surface` |
| 687-710 | `ofDecl(d)` | | dispatch: constructor -> owner, signatures, function-type holders, var (module object, alias), interface, member (`elidedStatic` or `ofOwner.name`), enum member, else `pathId` | |

`ofSymbol` is the only declaration filter, and it uses `pinned`. A symbol with no pinned
declaration gets id null, which is counted as `not-in-surface` in the oracle.

## sitesOf (719-1038)

| lines | name | marks | purpose | callers |
|---|---|---|---|---|
| 722-742 | **`viaDeps(t0)`** | [P][C] | BFS (cap 200): union/intersection members, then base types of a class or interface. **Stops at a pinned type** (735). Hit when a declaration `fromDeps`. Decides `#framework` (C38, C42) | `emit` 901, `visit` 959 |
| 743-745 | `SIG`, `VALUE`, `escaped` | | | `visit` |
| 747 | `typeOf(node)` | | apparent type at the node | throughout |
| 748-768 | **`inherited(recvType, decl, member)`** | [P][C] | BFS: intersection members and base types. The first type whose symbol has a pinned declaration -> `oid = ids.ofSymbol`. Returns null if `oid === declOwner`, else `oid.member` if it is in the surface (C63) | `memberId` |
| 774-794 | **`instantiator(recvType, owner)`** | [P][C] | BFS for the nearest pinned class or interface whose heritage clause instantiates the generic owner (`InternalEventEmitter`, C32) | `ownerVia` |
| 796-802 | `ownerVia(recvType, decl)` | [C] | owner id. For `INTERNAL_EMITTER` it delegates to `instantiator` | `memberId`, `visit` 979 |
| 804-814 | `memberId(decl, name, recvType)` | [C] | `inherited` first, then the internal emitter case, else `ids.ofDecl` | `visit` 968, 991, 997, 1005, 1014 |
| 815-819 | `isCallee(n)` | | | `visit` |
| 820-827 | `forms(n)` | | read/write | `visit` |
| 834-858 | **`redeclared(s, recvType, name, flags)`** | [P][C] | C117. When `s` has exactly one declaration, which is a property or method **signature of an interface whose file `fromDeps`**, it walks the receiver chain (intersection, base types). On the first pinned type it returns the pinned declaration of `getPropertyOfType(t, name)` with matching flags. Else undefined | `visit` 953, 989; `pinnedValue` |
| 861-865 | **`pinnedValue(t, name)`** | [P] | the value property's pinned declaration, else `redeclared(..., VALUE)` | `visit` 996, 1004, 1012 |
| 867-882 | `patternType(pattern)` | | type a binding pattern destructures (recursive) | `visit` 1011 |
| 885-894 | `targetType(obj)` | | type an assignment object literal destructures (recursive) | `visit` 1001 |
| 898-902 | `emit(id, form, node, esc, recv, subject, lits)` | | null id -> `not-in-surface`. A dotless id (module object) is skipped. Else it pushes the tuple with `viaDeps(recv)` | `visit` |
| 905-906 | `literals`, `receiver` | | | `visit` |
| 910-915 | `qualifiers`, `qualifiedBy`, `qualifierSeen` | | C101 qualifier reads | `visit` |
| 922-940 | **`constructed(n, nameNode)`** | [P][C] | `new X`: a pinned X -> `ofSymbol`. Otherwise BFS over the constructed type for the nearest pinned owner in the surface (C99 (2)(c), TJS20) | `visit` 955 |
| 941-1034 | `visit(n)` | [P] | the walker, see below | `sitesOf` 1036 |
| 1035 | `moduleString(lit)` | | a `\u` in a module specifier -> `unicode-escape` | `visit` |

`visit` branches:
- **Call and `new` path, 942-985.** `sig = getResolvedSignature(n)` and `d = sig.declaration`.
  `acc` handles `recv.name(...)` and `recv['name'](...)` (948-950).
  - **952-953:** `if (d && !ids.pinned(d) && acc && isCallExpression(n)) d = redeclared(resolve(symbolAt(acc.node)), typeOf(acc.recv), acc.name, Method) || d;`
    That is C117: a deps interface's method signature over a Node method.
  - 955-960: for `new`, `constructed` names the id. `#framework` is decided by the
    receiver if `viaDeps(typeOf(acc.recv))`, else by the constructed type.
  - 961-982: the `d && ids.pinned(d)` gate. For SIG kinds the id is
    `ofSymbol(symbolAt(nameNode)) || ofDecl(d)` (C61). For an accessed member it is
    `memberId(d, acc.name, typeOf(acc.recv))`, else `ofDecl(d)`. Then `emit`. A `SUBSCRIBE`
    method with a string-literal first argument also emits `owner.event:key` through
    `ownerVia`, otherwise it counts `event-generic`.
  - 984-985: `require('…')` -> `moduleString`.
- **Property-access emitter, 986-992** (`isPropertyAccessExpression(n) && !isCallee(n)`):
  - 987-989:
    ```js
    const s = ids.resolve(checker.getSymbolAtLocation(n.name));
    const d = s && s.flags & VALUE && s.declarations
      && (s.declarations.find(ids.pinned) || redeclared(s, typeOf(n.expression), n.name.text, VALUE));
    ```
  - 990-992: `recv = typeOf(n.expression)`, `id = qualifiedBy(n.expression, memberId(d, name, recv))`,
    then one emit per form, with subject `receiver(n.expression)`.
- **Element access `x['k']`, 993-998:** `pinnedValue(typeOf(n.expression), k)`.
- **Object literal assignment target, 999-1007:** `targetType`, then per key `pinnedValue`.
- **Binding element `const {k} = x`, 1008-1015:** `patternType`, then `pinnedValue`.
- **Bare identifier, 1016-1027:** `s.declarations.some(ids.pinned)`, then `ofSymbol`. The C101
  qualifier rule applies here.
- **Import, export and import-equals specifiers, 1028-1032:** `moduleString`.

## factsOf (1089-1282)

| lines | name | marks | purpose | callers |
|---|---|---|---|---|
| 1091-1109 | `wanted`, `callSite`, `skipped` | | names from site subjects (`chainOf` + `factName`). Counts `fact-name-skipped` | |
| 1113-1132 | `DECLARES`, `isUse`, `uses`, `walk` | | every use of a wanted name | |
| 1135-1139 | `useType(n)` | | an assignment target takes the type of its right side | `ownerChain` caller loop 1270, `callId` |
| 1140-1141 | `NULLISH`, `common` | | | `ownerChain`, loop |
| 1145-1158 | **`moduleOf(s)`** | [P] | a pure ValueModule symbol (not class, function, interface, enum or var) whose **pinned** module declaration is `declare module "X"`, or a namespace that module exports with `export =` -> `X` without `node:` | `ownerChain` |
| 1159-1186 | **`ownerChain(t)`** | [P][C] | a union (nullish stripped) gives the intersection of its members' chains. Otherwise BFS (cap 200) over the apparent type: intersection members, then base types. Each step takes `oid = moduleOf(s) \|\| (pinned ? ids.ofSymbol(s) : null)` and keeps it if `oid !== INTERNAL_EMITTER && owners.has(oid)`, nearest first, cached | loop 1270 |
| 1197-1237 | `builtinSpec`, `requiresBuiltin`, `importOf`, `moduleObject`, `isModuleObject`, `reached`, `moduleBinding` | | the Node module bindings javascript.py's forms already reach (`_ns_guard`, `_destructured`, `_bound_maker`, named) | `nodeHead` |
| 1239-1246 | **`nodeHead(n)`** | [P][C] | walks a property-access chain to its head identifier. A non-alias symbol with a pinned declaration (a global) -> true. Otherwise `moduleBinding` | loop 1266 (a name with any such use gets no fact) |
| 1249-1261 | **`callId(n)`** | [P] | a recorded call site's id, else the use type (a single non-nullish union member) whose symbol is pinned -> `ofSymbol` | loop 1276 |
| 1263-1281 | output loop | | `#fact receiver file name id,id…` (common chain of every use). `#fact call file name id` (exactly one id, in the surface) | |

## surface (1310-1642)

| lines | name | marks | purpose |
|---|---|---|---|
| 1311-1318 | args | | `--node` must be a key of `LINES`. `pkg = LINES[n]`, `typesDir = tool.typings[pkg]`, `typesVersion = TYPINGS[pkg]` |
| 1321-1326 | `options` | | `types:[pkg==='@types/node' ? 'node' : pkg]`, `typeRoots:[@types/node -> nm/@types, else nm]`. No `libReplacement` key (the oracle and builtins set it false) |
| 1327-1356 | `realOf`, `ok`, `ROOT_FILE` (`nm/__jsmap_surface__.ts`), `read`, `host` | | reads only under tool.nm, with a virtual root |
| 1359-1364 | `host.resolveTypeReferenceDirectiveReferences` | | binds `/// <reference types="node"/>` to this line's package (C39) |
| 1368-1374 | **`typingsRoots`** | [P] | same regex. Exactly one root, equal to `typesDir` |
| 1375-1376 | lib check | | only checks that `lib.esnext.d.ts` is present. **No `libClosure` equality check here** |
| 1379-1388 | **`where(sf)`** | [P] | `'node'` if the real path is inside `typesDir` and not inside `typesDir/node_modules` (undici-types nested under types-node-22/24). `'lib'` if inside `tool.tsLib` (the whole lib dir, not the closure). Else null. Cached |
| 1389 | `pinnedFile = where(sf) !== null` | [P] | given to `idRule` |
| 1390 | `nodeDecl = where(...) === 'node'` | [P] | |
| 1391 | `ids = idRule(...)` | [P] | |
| 1392-1402 | `isRow`, `symOf`, `nameText`, `isPrivate`, `isStatic`, `heritageSym` | | a dotless id is a module object (C60) |
| 1406-1419 | `typeIds` | [P] | `returns=`/`type=` facts: Node classes and interfaces (`nodeDecl`), Promise<T> -> T via `where === 'lib'` |
| 1420-1458 | `valueType`, `entries`, `add`, `entryOf` (heritage via `ids.pinned`), `top` | [P] | one entry per declaration |
| 1459-1476 | `memberKind`, `staticSide` (uses `ids.soleVar`), `owners`, `membersOf` | | |
| 1477-1488 | `globals`, `topVar` | | C73 `global=` aliases through `ids.aliasTarget` |
| 1489-1510 | `walk(statements)` | | module declarations, vars, functions, classes and interfaces (pushed to `owners`), type-literal aliases, enums |
| 1511-1520 | **`packages`** loop | [P] | **module naming:** for each `pinnedFile`, `packages` = `{'globalThis'}` plus every top-level `declare module "X"` (without `node:`). In a module file only `declare module "…"` and `declare global` are walked |
| 1522-1540 | inherited rows | [P][C] | C34 (2): for each Node owner (`nodeDecl`) with heritage, `getPropertiesOfType(declared type)` minus own -> `oid.name`, `inherited:true` (`decls.find(ids.pinned)`) |
| 1542-1571 | `events`, `keysOf`, `addEvents` | [C] | C32 `owner.event:key`. `InternalEventEmitter<Map>` keys go to the instantiating owner |
| 1573-1601 | `aliases`, `reexportOnly`, `walkExports` | [P] | C73 `aliases=` from each ambient module with a pinned declaration (1597). Namespaces followed one level |
| 1603-1641 | `rows`, `detail`, `kindOf`, output | | per-id collapse (C61 clash split, `static-mixed`). **The module column is `id.slice(0, id.indexOf('.'))` and must be in `packages`, else exit 1** (1635-1637). Refuses zero rows. Output: `#typings`, `#package` lines, then rows |

Surface-mode id rule in short: `id = <mod>.<namespace…>.<name>[.<member>]`. `mod` is the
nearest enclosing string-literal `declare module` without `node:`, or `globalThis`. A
member of a class or interface takes `ofOwner` (an interface typed onto exactly one var
takes that var's id). C60 elides the module's `export =` head. Names pass through
`encodeKey`. The id is the same string the oracle produces, because both call `idRule`.
Only the `pinnedFile` predicate differs: the oracle uses @types/node 26 plus the lib
closure, and surface uses `where`.

## builtins (506-584), nested

- `options` 513-517. `realOf`/`ok`/`read`/`host` read only under tool.nm, with virtual root
  `__jsmap_builtins__.ts`.
- `typingsRoots` 544-550 [P] (must be tool.typesNode). Closure equality 551-555 [P].
- `resolve` 558. `members(sym, name)` 559-567: namespace exports, declared-type properties
  and value-type properties matched by `encodeKey`.
- `inClosure(d)` 569-573 [P]: the declaration's real path is in the closure.
- The loop 575-582 keeps an id when every declaration its last name reaches is `inClosure`.

## anchors / spansOf (1715-1818), nested

`at`, `anon`, `corpus`, `dot`, `propName`, `isDefault`, `chain` (1746-1754: names an
assignment target such as `module.exports` or `this.x`. It is not a receiver-type chain and
has no pinned test), `binding`, `className`, `kindOf`, `nameOf` and `walk`. This mode has
no checker and no pinned membership.

## Pinned membership by mode (summary)

| mode | `pinnedFile` | deps |
|---|---|---|
| oracle | inside `tool.typesNode` (@types/node 26.6.4 real dir) or in `libClosure` | `fromDeps` = inside `--deps`, used only in `sitesOf` (`viaDeps`, `redeclared`) |
| surface | `where(sf) !== null`: the `--node` line's typings dir minus its nested `node_modules`, or anywhere under `tool.tsLib` | none |
| builtins | no `pinnedFile`. `inClosure` only | none |
| anchors, runtime | none | none |

Functions with no pinned or deps test that build or walk ids: `container`, `pathId`,
`ofOwner`, `ofDecl`, `memberId`, `ownerVia`. They inherit membership through `ofSymbol`,
`soleVar`, or their callers' `ids.pinned` gates.

## Limitations

- Manual tier. SMTC was not run (UNHEALTHY per the packet), so this view has no
  structural call graph. The caller lists come from reading the file plus `grep -n`.
- Callers outside this file come from a `grep` for `jsmap.js`/`jsmap` and may be incomplete.
- Nothing was executed, so the behaviour is as read, not as measured.
