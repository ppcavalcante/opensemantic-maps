<!-- sf-red-team result, 2026-10-08, Gate 2 round 1; written by the main agent from the returned report -->
# Red team 1: JS/TS map Gate 2

FLAWED

```text
Review kind: red-team
Verdict: NEEDS REVISION (FLAWED)
Review: independent
Subject: architecture docs/plans/js-map/02-architecture.md=efd4542932c7312241d1fee458237dfbcd43acfc8f6a3ef2d399f78bbd034c5a; 01-product.md=920902c5a60f5b2a1982b668ead6c94d6748268e5de1d7837b803cdca24fcaf5; evidence/threat-model-1.md=sha256 of the pre-release text, withheld; evidence/repository-structure.md=sha256 of the pre-release text, withheld; evidence/probe-1.md=sha256 of the pre-release text, withheld; evidence/probe-2.md=8b95282a4b5fb8935ad911af34eb3ef05566e3d0ea0d6b7366cad6bb235a53a8; evidence/probe-3.md=754758227ea9d77e7bd0e9c0a6e76f6a79db22a0e78f3fe5af4c50334d5e51e8; evidence/research-1.md=0b2fee32b40b633e8abc55893a4d0d8679b7d48b2bbb79719e6a60f9e2463e82; evidence/research-3.md=b0f94435d4fff90dcebcf409d71cdc3865897c3471d76df12cb1d1ab33cd39d8
Bottom line: The trust-boundary design (C22–C31) is sound. The recall design is not. The event id rule (C5, C25) assumes per-event overloads that the pinned @types/node 26.6.4 no longer has. And C20, as written, can return a false GO, or miss the two receiver forms most likely to sink the 90% bar on these corpora.
Findings:
  F1 BLOCKER · Foundations · C5, C25 · 26.6.4 declares events through generic EventMaps; 22.x/24.x use literal overloads · event ids are unstable across lines, and C25 as written finds no event sites · redefine the event id and read it from the instantiated signature
  F2 BLOCKER · Hard bar · C20, Flow step 2 · no denominator, no precision admission rule, and no form for framework-typed or inherited receivers · a false GO, or a STOP found only after the classification work is planned · add java-map C64/C65-style admission and the missing forms
  F3 MAJOR · Dependencies · C5 guard, C11/Fit surface row · the surface has no bases=/returns=/type=; pm2 has 29 files with `.on('…')` and none imports stream/net/tty · inherited members miss by construction · record the type facts and guard on the producing module
  F4 MAJOR · Verifiability · C8 with C15; no Java C27 analogue · `fs.WriteStream#write` and `ServerResponse#write` both resolve to `stream.Writable.write` · one id carries two effects, so labels or recall break · add hierarchy groups and a receiver-expansion rule
  F5 MAJOR · Coverage (C6 (3)) · C17, C28, Constraints "the engine's anchor wins" · measured: an arrow inside `function outer` anchors to `outer`, a class-field arrow anchors to class `K` · mixed anchor granularity, and the join key differs from compose's · make the lister authoritative for every JS/TS point
  F6 MINOR · Risk order · C3, C8, Fit recall/oracle rows · the primary shape probe-1 measured reports the import line; oracle forms, lib set and lib since-lines are unset · C20 cannot start without inventing them · fix them in C-rows before C20
Checked clean: Sizing (no slice sizing at Gate 2; size from the first emitted surface as java-map C29 did. Note: `make check` already took 3,808 s and gets no JS bound in Constraints, only regress does); Security (C22–C30 take threat-model-1's D1–D9 one for one, C31 records the transferred risk; the shared-layer changes default to `[lang]` and keep the drift guarantee)
Threat model: MODELED (supplied; evidence/threat-model-1.md, D1–D9 → C22–C30, transferred risk → C31)
Limitations: see the end
```

## Findings

### F1 · BLOCKER · Foundations: event ids rest on a typings shape that 26.6.4 dropped

**Plan text attacked.**
- C5: "read from the typings' listener overloads", e.g. `on(event: 'data', …)`.
- C25: "the string-literal type of the resolved overload's `event` parameter in the pinned declaration".
- C8: the oracle checks against 26.6.4 only.

**Evidence (Manual: typings files on the host).**
- The pinned `@types/node@26.6.4` (the probe-2 copy in `scratchpad/tsapi/node_modules/@types/node`) declares events through generic event maps:
  - `stream.d.ts:709` `on<E extends keyof ReadableEventMap>(eventName: E, …)`
  - `net.d.ts:435` `on<E extends keyof SocketEventMap>`
  - `http.d.ts:1491` `IncomingMessage.on<E extends keyof IncomingMessageEventMap>`
  - The maps inherit from each other: `IncomingMessageEventMap extends stream.ReadableEventMap`, `SocketEventMap extends Omit<stream.DuplexEventMap,"close">`.
- Every 22.x and 24.x copy on the host (22.19.x, 22.20.0, 24.12–24.13) has literal overloads and no event maps: `on(event: "data", …)` in `stream.d.ts:646`, 0 `ReadableEventMap`. Every 25.x/26.x copy has 0 literals and 20 `ReadableEventMap` mentions.
- In 22.x, `class IncomingMessage extends stream.Readable` (`http.d.ts:1241`) declares no `on`.

**Failure scenario.**
- C25 implemented as written reads the declaration's parameter type. In 26.6.4 that is the type parameter `E`, not a literal, so no subscription in either corpus becomes an event site.
- If someone patches it to use the argument instead, it reopens TJS4.
- On the surface side, `req.on('data')` belongs to `stream.Readable`+`data` under 22/24 but to `http.IncomingMessage`+`data` (the class that declares `on`) under 26. The three-run merge (C11) then gives two ids for one fact, with different first/last lines.
- The 26-only id is what the oracle emits. Either it is fatal in `recall.py` when missing from the surface, or it splits labels between twins.

**Plan change.**
- Add a C-row that defines an event id as (the class that declares `on` at the subscription, event key). Read the keys from the event-map interface, with inherited and `Omit`-ted keys resolved, and fold 22/24's literal overloads onto the same ids.
- The oracle reads the event from the resolved signature's instantiated type argument for `E` (still never from the argument text), and keeps `#count event-generic` for the `string|symbol` fallback.
- Add a fixture with `req.on('data')`, `child.stdout.on('data')` and `process.on('SIGINT')`, checked against both 22.20.5 and 26.6.4 before C20.

### F2 · BLOCKER · Hard bar: C20 can declare GO, or miss its decisive forms

**Plan text attacked.** C20 and Flow step 2 ("site share per form … ceiling per corpus"). Its list of forms is: ES import, `require`, global, typed receiver, untyped receiver reached through a call, and event.

**Evidence.**
1. **No precision rule.**
   - Java's feasibility needed C64/C65: a (id, form) pair credits sites only when at least 80% of its results land on an oracle site of that id (java-map `feasibility-1.md`). Without that rule, a name-only `$R.headers` or `$X.write(...)` under an import guard covers nearly every site.
   - The plan's own Constraints say "the import guard and name-only forms carry plain JavaScript".
   - CLAUDE.md names "untyped receivers that make every function contain a sink" as the wrong decision.
2. **Missing form: a framework-typed receiver that extends a Node class.**
   - C18 installs verdaccio's dependencies so the checker resolves Express `req`/`res` to `http.IncomingMessage`/`ServerResponse` members.
   - A grep of verdaccio's non-test `packages/**/*.{ts,js}` (Manual) finds 139 `req|res.(headers|url|method|on|pipe|setHeader|getHeader|writeHead|write|end|statusCode|socket)` sites in 25 files. Only 2 of those files import `http`, and 0 write an `IncomingMessage`/`ServerResponse` type.
   - The written type is Express's, so neither the typed form nor the import guard can reach these sites. C18 adds oracle sites the map cannot reach, the same way Go's echo/gin requests reach `net/http` only through the overlay (CLAUDE.md Next 3).
3. **Missing form: inherited members reached through another module** (F3).

**Failure scenario.**
- Without the admission rule, C20 reports a high unfiltered ceiling and says GO, and the bar fails after classification.
- Or, with the rule, it says STOP over a structural choice (C18 plus Express) that could have been decided now.

**Plan change.** Amend C20:
- (a) Score every surface id, with the java-map C64/C65 admission rule fixed in advance.
- (b) Add the forms "receiver whose declared type is a non-Node package type that extends a Node class" and "inherited member whose declaring module is not imported".
- (c) Report both with and without language built-in ids.
- (d) Record now what happens to framework-typed sites if they decide the verdict: counted, set apart as in `recall.py --scan`, or a reason to change corpus. Go's map-alone figure is the precedent.

### F3 · MAJOR · Dependencies: the generator needs type facts the surface does not record

**Plan text attacked.**
- C5: the event rule matches "only in a file that imports the class's module".
- The `surface` Fit row lists functions, classes, methods, properties and events, with no `bases=`, `returns=` or `type=`.

**Evidence (Manual grep of pm2 `lib`/`bin` at cd6b1b4).**
- 29 files contain `.on('…')`; none imports `stream`, `net` or `tty`.
- The 16 `.stdout/.stderr/.stdin` `.on/.pipe/.once` sites sit in 9 files, and none imports those modules either.
- Probe-2 §3 shows `process.stdin.on` resolving to `net.Socket.on`. Probe-1's `data-event` rule had no guard, so the guard itself was never measured.

**Failure scenario.**
- Every inherited subscription or method gets no point. That includes `child.stdout.on('data')`, `server.listen` (net.Server) and `req.pipe`, all reached through `child_process` or `http` factories.
- This is java-map red-team-1 finding 2 again, unfixed.

**Plan change.**
- The surface records `bases=` per class, `returns=` per function or method and `type=` per property, as java-map C26 does.
- `build/lang/javascript.py`'s `Index` guards each member by every module that produces the declaring class or a subtype of it (through `returns=`), and builds holder and chain shapes: `process.stdin`, `child.stdout`, `http.createServer(cb)` with its callback parameters.
- Measure these shapes on fixtures in the C20 slice.

### F4 · MAJOR · Verifiability: one declaring-class id covers two different effects

**Plan text attacked.** C8 keys oracle ids on the declaration (probe-2 §3: "names the class that declares"), with C15 collapsing overloads. Nothing plays the role of java-map C27.

**Evidence (Manual, 26.6.4):**
- `fs.WriteStream` and `fs.ReadStream` declare only `on`.
- `net.Socket` declares `write`/`end`.
- So `fs.createWriteStream(p).write(x)` and an HTTP `res.write(x)` (which ends at Writable unless OutgoingMessage declares its own) both resolve to `stream.Writable.write`. Likewise `ReadableEventMap`'s `data` covers file, child-process and request streams.

**Failure scenario.**
- One id gets one label. Label it `network` and file writes are wrong; label it file-write and the response body is lost.
- Recall cannot see either mistake ("Recall cannot see a wrong label", CLAUDE.md).
- If labels move to subclass ids instead, `recall.py`'s exact-id key (`:194`) makes every site a miss plus an over-match.

**Plan change.** Adopt C27's three parts for JS:
1. Same-name members along a declared supertype chain form a hierarchy group in `recall.py`, for `javascript` only.
2. `validate.py` requires an override to carry its parent's labels or a reason.
3. The generator expands a class's entry to its subtypes' receivers.

Also add a labelling rule for base-stream members, i.e. which subtype's effect wins. Settle that before classification starts.

### F5 · MAJOR · Coverage (C6 (3) source-sink): the anchor rule contradicts itself and mixes granularities

**Plan text attacked.**
- C17: "a point takes the innermost span holding it".
- Constraints: "the engine's anchor wins when it exists".
- C28 join key: (file, start line, start column, name).

**Evidence (Structural; engine probe on the pinned Opengrep, `scratchpad/rt-js/b.js`):**
- An `execSync` inside an arrow passed to `server.on` inside `function outer` gets engine context `outer`. The same arrow at top level gets none (probe-3).
- A class-field arrow `f = () => {…}` gets only `class K`, and `feed.py:219` then anchors it to `K`.
- `k: function(){}` is named `k` with column 50, the `function` keyword, not the key.
- compose joins on `(file, function, function_line)` (`compose.py:50-54`, read through SMTC), with no column.

**Failure scenario.**
- Inside named functions, every nested callback merges into one join scope: a source in one handler meets a sink in another, a false `source ∩ sink`.
- At top level, the same code splits per callback.
- Class fields anchor to the whole class.
- The column-bearing C28 key and the engine's 1-based columns against TypeScript's 0-based positions do not join with compose's key.

**Plan change.**
- For `.js`/`.ts` points, the anchor lister is authoritative for every point, including those the engine anchors. The engine's anchor becomes a counted cross-check (mismatches reported).
- State the column base.
- Extend compose's key for JavaScript only, so Go, Python and Java records stay byte-identical.

### F6 · MINOR · Risk order: inputs C20 needs are left unspecified

**Plan text attacked.**
- C3 ("import- and `require`-scoped forms are the primary forms", citing probe-1).
- C8 ("call, construction, property read and event subscription").
- The Fit rows "a `javascript` branch in `forms_for`" and "explicit lib files" (C23).

**Evidence.**
- Probe-1 measured only the sequence shape `import …; ... exec(...)`, which reports at the import line. Under C17 that point would anchor to `<module>`.
- My probe, with `pattern-inside` and then the call, reports the call line in function `f`. Inline, aliased and destructured `require` and `fs.promises.readFile` all match that way (`scratchpad/rt-js/a.js`).
- Not specified anywhere:
  - whether a callee's property access (`fs.readFileSync` in a call) is also a "property read" site, which counts the site twice;
  - which forms count for which kind;
  - which `lib.*.d.ts` set is used. Including `lib.dom` would put browser ids in the oracle, which is fatal under a closed surface.
- Every lib name gets node22–node26 from one TypeScript lib, although e.g. ES2025 members are not in Node 22's V8.

**Failure scenario.** The first C20 slice has to invent these rules. The ceiling then depends on unreviewed choices, such as double-counted read sites or an import-line span covering every site below it.

**Plan change.** Add C-rows:
- Rules use `pattern-inside` for guards.
- The oracle form table per kind, with a callee's access never a read site.
- The lib set is `lib.esnext.d.ts` with no DOM (as in probe-2).
- First/last lines for lib names, or a stated limit for them.

## Limitations

- **Tiers.**
  - Plan and evidence documents and the typings were read directly (Manual).
  - The engine claims come from two scratch probes on the pinned Opengrep (Structural). Their files are in `<scratch>/scratchpad/rt-js/`.
  - The repository code claims rest on two SMTC `file read` legs, `compose.py:40-56` and `feed.py:214-230`, both run with `ok:true`. `recall.py:185-200` was read natively. Nothing executable reached Decision tier.
- **Typings versions.** The event-map shape is confirmed for 26.6.4 itself. For 22.x/24.x it was checked on host copies 22.19.x/22.20.0 and 24.12–24.13, not on the pinned 22.20.5 and 24.19.1.
- **Grep counts.** All pm2 and verdaccio counts are grep candidates, not oracle sites, so no ceiling is estimated. Whether the checker resolves verdaccio's `req.headers` to `http.IncomingMessage` depends on Express's typings in the lock, which is unmeasured.
- **Not checked:** whether `OutgoingMessage` declares its own `write`, and the size of the language built-in surface.
- **Commands.** No npm or node ran on corpus code. The protocol's verdict words are NEEDS REVISION, which maps to the FLAWED you asked for.

## SMTC receipt

| Leg | argv (redacted) | State | Outer / inner status | Fidelity | Truncation / ref | Interpretation |
|---|---|---|---|---|---|---|
| file read | `smtc file read --root <root> --path tools/compose.py --start-line 40 --end-line 56 --format json --max-tokens 2048 --session-id sf-red-team-2026-10-08` | run | ok:true / — | n/a | not clamped, no refs | Join key is `(file, function, function_line)` |
| file read | `smtc file read --root <root> --path tools/feed.py --start-line 214 --end-line 230 …` | run | ok:true / — | n/a | not clamped, no refs | JS falls to `scope="package"`; the innermost class context names the anchor |

Relevant files:
- <repo>/docs/plans/js-map/02-architecture.md
- <repo>/docs/plans/java-map/evidence/feasibility-1.md
- <repo>/docs/plans/java-map/02-architecture.md (C25–C29)
