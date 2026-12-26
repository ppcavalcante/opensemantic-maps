# Red Team 3 — Express map, Gate 2

Returned by sf-red-team on 2026-10-22. Recorded verbatim. R3-1–R3-4 resolved as C39–C42.

**Review kind:** red-team
**Verdict:** NEEDS REVISION
**Review:** independent
**Subject:** architecture `docs/plans/express-map/02-architecture.md`=1ce158088e64a7b9e42db9dbdfbecf175b0e47cb744a8b158e4ee1d170f06a4d; `01-product.md`=80f24658f7b161e445a0968e39220c541c2a3bab97dadbe1114f76d3f1620649; `evidence/probe-1.md`=sha256 of the pre-release text, withheld; `evidence/red-team-1.md`=sha256 of the pre-release text, withheld; `evidence/red-team-2.md`=sha256 of the pre-release text, withheld; `evidence/threat-model-1.md`=356804b5f8ea5a5cb57255b2df8bd95620b11a3b040fe99dc49a6c462013007b

**Bottom line:** C33–C38 fix N1 and N3–N6 on paper, and the 5.x versions in C34 match verdaccio's lock exactly. But C34's blanket rule applies to `ownerChain` too. That keeps every Express owner out of the oracle's `#fact` lines, so the Express overlay can select nothing. Both +overlay bars of C29 (1) then fail, on growthbook and on the 65 rows.

**BLOCKER R3-1 · Hard bar / Foundations · C34 vs C29 (1), C32, C38.**
- **Evidence:** `jsmap.js:1177` gives an owner id only to a type with a pinned declaration. C34 says `ownerChain` treats Express-pinned declarations as dependency declarations, so facts list only Node owners. `overlay_javascript.py:167-174, 205-208` picks entries by the owner ids in a fact. The Express entries' owners (`express.Request`, …) never appear, so the result is "no overlay rules", which is a refusal. `repository-structure.md` §4 already noted that "facts would name Node owners, not Express ones", and no row addresses it.
- **Consequence:** growthbook's map-alone ceiling is 37.0%, so the overlay has to supply about 53 points and supplies none. The C9 overlay count stays at 57/65 (87.7%), below 59. C27 builds the overlay after step 5, so this would first show after classification.
- **Smallest fix:** narrow C34 to the walks that decide Node ids (`inherited`, `redeclared`, `viaDeps`, `constructed`). Let `ownerChain` list Express owners as well, nearest first. The Node overlay's rules stay unchanged because it only selects its own entries. Then add an Express overlay count to the step-5 probe.

**MAJOR R3-2 · Dependencies / Security · C34, C22, C14, C15 (the 4.x set).**
- **Evidence:** from `npm view`: `@types/express` 4.17.25 needs `serve-static ^1`. `serve-static` 1.15.10 needs `send <1`, i.e. 0.17.6, which needs `mime ^1`, i.e. 1.3.5. Core 4.19.9 needs `send *`.
- **Consequence:** in one tool package with the 5.x set hoisted, the 4.x program can load two copies of `@types/send` (0.17.6 and 1.2.1). That trips C14's "exactly one copy" refusal at tracer step 1. Also, the 4.x versions are still "as published" under C22, and C15 has no 4.x file set to assert against.
- **Smallest fix:** fix the 4.x closure in C34 (`send` 0.17.6, `mime` 1.3.5, `serve-static` 1.15.10, plus the shared ones), and route core 4's `send` to it through C15's table.

**MAJOR R3-3 · Verifiability · C36 vs C18.**
- **Evidence:** C36 adds the `#framework` Node-id sites to the Express map's sites. C18 requires N + M to equal the TSV's site count. Those sites are also the Express line's "other-map" M, so N + M exceeds the total and the check fails by construction.
- **Second gap:** C36 does not say which Express row decides whether such a site counts toward "uses of mapped Express names".
- **Smallest fix:** in C18, print those sites as a separate `inherited K` count and check N + M − K = total. Decide whether a site is mapped by the Express row X.m, where X is the nearest Express type on the receiver's chain.

**MINOR R3-4 · Coverage · C33, C35 vs Gate 1 C29; stale C30 text.**
- **Evidence:** Gate 1 claims "inline route handlers and parameters annotated with an Express type". C33 drops inline handlers whose receiver is unclaimed; C35 adds `module` and `maker`. C30 still says a site whose receiver is not a `Request`/`Response` is "no Express site", which contradicts C35 and C37.
- **Smallest fix:** import the claimed-shape list into Gate 1 C29 as a re-presentation line, and strike C30's sentence in favour of C37.

## Round-2 findings
- **N1: resolved in design; the bar is plausible, not yet measured.** Of the 21 claimed rows among the 65, all 21 have a form now:
  - `package.ts:46,49,90,103` and `stage.ts:438` are on `Router`-typed parameters, using `import type`.
  - `render-web.ts:38,101,102` are on `express.Router()`; `server.ts:95` is on `express()`.
  - `readme.ts:88` and `sidebar.ts:54,80,93` are on a named `Router()`. The existing `$PN(...)` under `import { $PN }` producer form covers these, but C33 only gives `express.Router()` as an example. If the oracle tags them and the forms miss them, the count falls to 17/21. Name `Router()` explicitly.
  - Chain heads: `stage.ts:438` (inline-route) and `audit.ts:85,89` (intersection) are covered by C33.

  Receiver census (`rt2/recv.js`, rerun):
  - growthbook: route calls are almost all on `express()` or `express.Router()` makers; 5 are on other bindings.
  - verdaccio: 30 route calls are on `Router`-typed parameters.
  - Neither corpus binds a maker to a field.

  Inline-route forms on parameters annotated with a project alias are still unprobed. C33's step-5 probe map is the right early test.
- **N2: partly resolved.**
  - **5.x versions:** all nine equal `deps/verdaccio.lock:55-87`, and their `package.json` dependencies close exactly over those nine.
  - **Walks over-covered:** `ownerChain` is included, which causes R3-1.
  - **Walks not listed:** `instantiator` (C32, `:774-794`; round 2 listed it), `nodeHead`, `callId`, `moduleOf` and `soleVar`. Checked: no `var` in the Express closure is typed with a Node interface, so `soleVar` cannot move Node ids.
  - **4.x set:** open (R3-2).
- **N3: resolved.** The Gate 1 wording still needs updating (R3-4).
- **N4: resolved.** The C18 contradiction remains (R3-3).
- **N5: resolved.** C37 decides inline-route from the checker, prints the zero count, guards on both module names and defines "Express-reachable". This is decidable through the C14 real-path membership test.
- **N6: resolved as asked** (the 8 lines are named in the report). R3-1 makes their closure impossible as written.

**Checked clean:**
- Sizing: no slices yet, and the scope is coherent.
- Risk order: step 5 now scores map-alone before classification. The overlay part is folded into R3-1's fix.
- C36 does not double-count against the Node map's own lines: credit is one-to-one and those lines stay unchanged.

**Threat model:** MODELED (supplied: threat-model-1, adopted as C14–C22). R3-2 leaves C22's "as published" trust in place for 4.x.

**Limitations:**
- Manual tier only. I read code and ran syntax censuses; no oracle or make target was run.
- growthbook is the scratch clone at `ddd1141`.
- The 4.x dependency facts come from live `npm view` queries, not a lock.
- Whether opengrep's untyped parameter patterns match annotated parameters is unmeasured.

**SMTC receipt:** no legs run. `search symbol` and `inspect symbol` were not attempted because the packet marks SMTC UNHEALTHY. Fallback: native `sha256sum`, `grep`, `sed`, and read-only `node` and `npm view` with `NODE_OPTIONS` unset. proposedNext: `sf-smtc-doctor health`.

Files:
- <repo>/docs/plans/express-map/02-architecture.md
- <repo>/tools/oracle/javascript/jsmap.js
- <repo>/build/overlay_javascript.py
- <repo>/tools/oracle/javascript/deps/verdaccio.lock
