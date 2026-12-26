<!-- sf-red-team result, 2026-10-08, Gate 3 round 1; written by the main agent from the returned report -->
# Red team 2: JS/TS map Gate 3

FLAWED

```text
Review kind: red-team
Verdict: NEEDS REVISION (FLAWED). Three BLOCKERs, two MAJORs, one MINOR.
Review: independent
Subject: design docs/plans/js-map/03-program-design.md=f1afc869b9349eef9f9315d466dbedd17eecf2d2ffa182ef89f25a8229472821; 02-architecture.md=de58809b5199cbdedc92e693ebe9c7346cd8998d2e1705221e40e6cd0d3e5c48; evidence/grounding-3.md=sha256 of the pre-release text, withheld; evidence/impact-3.md=sha256 of the pre-release text, withheld; evidence/probe-4.md=a03947616379a08a2c0c0c2e7919199de526089480c088599aaecc2beac1de26; evidence/threat-model-2.md=sha256 of the pre-release text, withheld
Bottom line: The design is for an oracle and generator that let C20 measure whether a JS/TS map can reach 90% recall before any classification starts. As written, C40's id rule contradicts its own test rows. It has no id for require() or new Function(). And the pinned engine refuses every rule id an event entry would produce. All three must be fixed before the C20 slice.
BLOCKER F1 · C40 ignores `export =` namespaces and export aliases: under C40, T1/T2/T5/T7/T42 expect the wrong ids, and alias reads crash the closed-surface check
BLOCKER F2 · C40 has no id for call or construct signatures, nor for interface + var symbols: `require(x)`, `new Function(s)` and `globalThis.JSON` are undefined (probe-4 §7 left this open, and it is still open)
BLOCKER F3 · The pinned engine refuses rule ids containing `:`, `%` or `$`, so every C32 event entry makes its role file invalid
MAJOR F4 · C34(2) `inherited` rows are never named by the oracle, so their sites are invisible to recall and to the C37 admission rule
MAJOR F5 · `error-file` is never defined for checkJs, yet C58 makes `error-file > 0` fatal. It also sets the C20 denominator, so it must be decided first
MINOR F6 · The jsdeps extraction contract contradicts itself, and @types tarballs do not unpack from `package/`
```

## Findings

**F1 — BLOCKER · Foundations · C40, T1, T2, T5, T7, T42, `build/lang/javascript.py` shapes**
- **Design text:** C40 says "`<path>` is the dotted chain of enclosing namespace, class and interface names, then the member."
- **Evidence (Structural; my probe with the pinned TS 6.0.3 and @types/node 26.6.4):**
  - In the typings, `stream.d.ts` declares `class Stream` and `namespace Stream { class Readable …; class Writable … }`, then `export = Stream`.
  - `path.d.ts` declares `namespace path { function join }` with `export = path`.
  - `events`, `module`, `console`, `cluster` and `assert` use the same pattern.
  - What the checker resolved:
    - `res.write` and `fs.createWriteStream('p').write` → `"node:stream" / Stream / Writable / write`
    - `path.join` → `"node:path" / path / join`
    - `path.posix.join` → the same declaration
    - `events.once` → `"node:events" / EventEmitter / once`
    - Reading `fs.promises` → an export alias in `node:fs` (`export * as promises`)
    - Reading `path.posix` → an alias in namespace `path`
    - Reading `events.EventEmitter` → an alias in namespace `EventEmitter`
- **What goes wrong:**
  - C40 as written gives `stream.Stream.Writable.write`, `stream.Stream.Readable` and `path.path.join`. But T1 expects `bases=stream.Readable`, T2 expects `stream.Readable.event:data`, T7 and T42 expect `stream.Writable.write`, and T5 expects `type=stream.Readable`. Either the code or the tests have to change.
  - The surface walk produces no rows for export aliases. The oracle then emits `fs.promises read` (pm2-style code), which is `not-in-surface`. The language is closed, so recall exits 3, and C37 requires 0 outside-surface ids. C20 will crash or STOP for reasons unrelated to feasibility.
  - The generator gets the module-relative access path from the id (`require('path').join`). With `path.path.join` it would generate shapes nobody writes.
  - The C11 runtime cross-check (`path\tjoin`, `events\tonce`) also reports every member of an `export =` module as "typings lack it", which buries the real gaps.
- **Smallest fix:** amend C40 before the C20 slice:
  1. The target of a module's `export =` (namespace, class or const) is elided from the path. So `stream.Readable`, `path.join` and `events.once` (static) become the ids. The class's own instance members keep `<module>.<Class>.<m>`.
  2. The oracle resolves aliases (`checker.getAliasedSymbol`) before forming an id. A read of a namespace or module object is not a site.
  3. Add T-rows for `path.join`, `path.posix.join`, `fs.promises` (read, then call), `events.once` and `new (require('stream').Readable)()`.

**F2 — BLOCKER · Coverage · C40, C36(2), recall `forms_for`, `common.load_surface`**
- **Evidence (Structural; same probe):**
  - Every `require(...)` resolves to `"node:module" / global / NodeJS / Require / <CallSignature>`.
  - `new Function('…')` resolves to `FunctionConstructor / <ConstructSignature>` in `lib.es5.d.ts`.
  - `new URL()` resolves to a construct signature inside `var URL: { new … }`, with `interface URL` beside it.
  - `Buffer.from` resolves to `global / BufferConstructor / from`.
  - At least 32 `@types/node` 26 classes are written as `var X: { … }` plus `interface X`. Another 32 lib globals are `declare var X: XConstructor` plus `interface X` (`JSON`, `Array`, `Function`, …).
  - `load_surface` (`build/common.py:74-99`, located by SMTC `search symbol`) does `syms[sid] = …`, so a duplicate id silently overwrites the earlier one.
- **What goes wrong:**
  - Probe-4 §7 says "The oracle needs an id rule for the global `require` function (C1, Gate 3)". The design gives none.
  - `require(x)` would get the id `globalThis.NodeJS.Require` with kind `interface`, and `new Function(s)` would get `globalThis.FunctionConstructor`. `forms_for` gives an interface no forms. These are code-load and code-eval sinks, `require` is in nearly every pm2 file, and recall can never measure them.
  - `globalThis.JSON` (which T1 needs), `globalThis.Buffer` and `url.URL` each come out as interface and variable within one line. "An id with two kinds" is refused only across lines; within a line the last row wins in `load_surface`. So `new URL(x)` (form `new`) may be checked against `variable` forms (read/write) and dropped silently.
- **Smallest fix:**
  1. A call or construct signature takes the id of the callee expression's symbol: `globalThis.require` call, `globalThis.Function` new/call, `url.URL` new.
  2. Merged symbols get one row with a kind precedence (class/constructible variable > interface) and keep both type facts.
  3. `forms_for` gives a constructible variable or class `new` (and `call` where a call signature exists).
  4. `surface_javascript.py` refuses a duplicate id within one line.
  5. Add T-rows for `require('./x')`, `new Function('x')`, `Function('x')`, `new URL(u)`, `Buffer.from` and `JSON.parse`.

**F3 — BLOCKER · Verifiability · C40 event ids and `rule_id` (`build/generate.py:77-78`); schema `api` pattern allows `:`, `%` and `$`**
- **Evidence (Decision; pinned Opengrep 1.30.0, scratch `rid/`):**
  - Rules with ids `poi-js-a--x-event:SIGINT`, `poi-js-a--x-event%2Ey` and `poi-js-a--x-$y` each fail with `Invalid YAML … Expected a valid rule ID at id`.
  - The same rule with `event_SIGINT` loads and matches.
  - `rule_id` only maps `/`→`_` and `.`→`-`, so `globalThis.NodeJS.Process.event:SIGINT` becomes `…-event:SIGINT`.
- **What goes wrong:** the first event entry mapped makes that role's rule file unloadable. `test-rules.sh` and the regress scan then fail for every rule in the role. No T-row puts an event or a percent-encoded id through the engine: T21 is a one-entry map of unspecified kind.
- **Smallest fix:** for `javascript` only, make `rule_id` map `:`, `%` and `$` to engine-legal sequences injectively (Go, Python and Java ids are unchanged). Then add a T21b row that generates an event entry with a dotted key and runs `test-rules.sh` on it.

**F4 — MAJOR · Hard bar · C34(2), C37, T4, T7, T42; `tools/recall.py:180-205`**
- **Evidence (Structural):**
  - The oracle names the declaring class. `fs.createWriteStream('p').write` and `res.write` both resolve to `Stream.Writable.write` (probe-4 §5, my probe).
  - `recall.py` builds each entry's `want` only from `oracle[(entry id, form)]`.
  - C34(2) rows such as `fs.WriteStream.write` and `http.ServerResponse.write` are synthesised `inherited` rows. No declaration carries them, so the oracle never emits them.
- **What goes wrong:**
  - The `fs.WriteStream.write` (file-write) and `http.ServerResponse.write` (network) entries that C34 exists to separate always have 0 sites.
  - If `stream.Writable.write` is excluded, those sites leave the denominator and recall is overstated. If it is mapped with a different label, every point is a miss (T42's "with a different label not covered").
  - In C20, every inherited-row (id, form) pair scores 0% under the 80% admission rule.
  - T7 asserts `stream.Writable.write call` for exactly this line, which locks the blind spot in.
- **Smallest fix:** the oracle emits the id of the nearest Node class on the receiver's apparent type that has a surface row for the member (the `inherited` row), falling back to the declaring id. Change T7 to expect `fs.WriteStream.write call`, and add a T-row with a `res.write` under an Express-like type (C38).

**F5 — MAJOR · Risk order · C58/T60, call stack row "`error-file` > 0 → run fails", `#count error-file`**
- **Evidence (Manual):**
  - Neither 02 nor 03 says which TypeScript diagnostics make a file an `error-file`.
  - In Java, `error-file` meant javac errors, and those files were removed from `checked`. Java-map slice-2 recorded that this kept only 27% of files on a sources-only run.
  - With `checkJs` on untyped CommonJS (pm2), semantic diagnostics are expected, for example "property does not exist on type '{}'" or an optional dependency outside the lock. This was not measured, because I may not run node on corpus code.
- **What goes wrong:** if any diagnostic counts, `regress-javascript` fails on every run. If error files are dropped from `#file`, the C20 denominator shrinks to a biased subset, as it did in Java.
- **Smallest fix:** define `error-file` as syntactic diagnostics, plus a root that fails to load, before the C20 slice. Report semantic-diagnostic files as their own `#count` that does not fail the run, and have `feasibility-js.py` print the per-corpus share of files with semantic diagnostics.

**F6 — MINOR · Security · `tools/jsdeps.py` contract (lines 112 vs 114), C51; threat-model-2 D13 verification**
- **Evidence (Structural; registry fetch to scratch):** the Declaration line says packages land in `DIR/node_modules/<name>/`, but `fetch` says "into `DIR/<name>/`". D13's check reads `package/package.json`. Measured tarball roots: `ms-2.1.3.tgz` unpacks to `package/…`, but `@types/express-5.0.3.tgz` unpacks to `express/…`.
- **What goes wrong:** an implementation that follows D13 refuses or misplaces every `@types/*` dependency verdaccio needs for C38. A literal implementation lands deps outside the C49 resolver's root.
- **Smallest fix:** one layout, `DIR/node_modules/<name>/`. Strip exactly one top-level directory whatever its name, and refuse more than one. Add a T32 case with an `express/` root.

Two smaller hygiene items do not need findings of their own:
- C32's fold gives `http.IncomingMessage.event:*` the value `since node26`, although 22/24 had the same subscription through `Readable`.
- C41/Least confident 4 make `fixture_items` depend on "if C20 measures a rule-test cost problem", but `feasibility-js.py` (T50) measures no rule-test time.

## Checked clean
- **Dependencies:**
  - C43: the pinned engine gives identical check_ids (`rules.go.…`, `rules.javascript.…`) for `--config rules` and for per-directory configs, and `scan.sh` accepts several rulesets. So `$(filter-out rules/javascript, …)` does not move Go rule ids.
  - C44: the 4-tuple key with `None` and `key[::2]` hold as grounding-3 describes.
  - C41: `getattr` defaults are the right shape.
  - C41's typed forms: one `[typescript, javascript]` rule holding `($P: ChildProcess).kill()` loads without error and matches only in `.ts`.
- **Sizing:** a design-level artifact. Every module has a bounded contract, and slicing is Gate 4's job.

**Answers to scope item 5 (what C20 needs, and what is only decidable after it):**
- **Needed before C20:** the surface (three runs and the merge), the oracle with jail and deps (both locks, `jsdeps`), corpus pins, and every generator form, including C33 producers. F1–F3 and F5 must be settled before that slice, not after.
- **Only decidable after C20:** `fixture_items` and Least confident 2/3. None of these is measured by C20 as specified.

**Threat model:** MODELED (supplied; threat-model-2, D10–D20 adopted as C48–C58, with rows T52–T61). One residual gap is F6.

**Limitations:**
- No corpus was opened and nothing ran on corpus code. F5's diagnostic counts are an expectation, not a measurement.
- The probes ran against @types/node 26.6.4 only. Nesting in 22.20.5 and 24.19.1 was not checked.
- I did not test whether an invalid rule id drops only that rule or the whole config. The file-level `Invalid YAML` error suggests the whole config.
- The JSX parse question (Least confident 5) was not probed.
- The red-team-3 precedent was not read in full.

**SMTC receipt:**
1. `smtc search symbol --root <root> --name-pattern 'rule_id' --limit 6 --format json --max-tokens 2048 --session-id sf-red-team-2026-10-08`: run; ok:true; `build/generate.py` zero-based 76–77 (one-based 77–78); enumeration incomplete (parse_loss: 7 error nodes, known fixtures); not truncated.
2. The same recipe with `--name-pattern 'load_surface'`: run; ok:true; `build/common.py` zero-based 73–98; same parse_loss; not truncated.

`inspect symbol` was not run, because a direct read of the resolved spans was enough. The other code reads (`recall.py` 140–227, `floor.py`, `Makefile` 183–292, `scan.sh`, `generate.py` 81–204) were native reads, a reduced Manual tier, because SMTC's graph legs fail on this repo (grounding-3, impact-3). The engine and TypeScript facts are scratch probes in `<scratch>/scratchpad/rt/probe2.js` and `.../scratchpad/rid/`.
