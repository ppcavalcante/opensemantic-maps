# Threat model 1 — Express map, Gate 2

Returned by sf-threat-model on 2026-10-22 against `02-architecture.md` at commit after C13. Recorded verbatim. Adopted as C14–C21; the transferred risk is C22.

**MODELED.** Every boundary this design adds or changes is covered, and each threat below has a concrete mitigation and a verification property. The draft does not adopt three of these mitigations yet. They are blocking and must become C-rows before Gate 2 is approved:
1. **TEX1 (High), a contradiction in the design.** Failures says js-map C22–C30 "hold unchanged". But C24 makes `jsdeps.py` refuse "any name the tool package uses", and verdaccio's reviewed lock already holds `@types/express` 5.0.6, `@types/express-serve-static-core` 5.1.3, `@types/serve-static`, `@types/send`, `@types/qs`, `@types/body-parser` and `@types/connect` (`repository-structure.md` §6). growthbook's lock will hold its own `@types/express` 4.x. So one of three things happens:
   - verdaccio's and growthbook's installs are refused;
   - the program holds a corpus copy beside the pinned copy, and Express sites silently vanish;
   - the membership test is loosened to a name or path pattern, and a corpus-supplied typing decides sites.

   Fix: a C39-style amendment for the whole pinned Express closure (TEX1 below).
2. **TEX2 (High).** One tool `node_modules` holds two majors. `@types/express` 4.17.25's `import … from "express-serve-static-core"` can resolve to core 5.1.3. Real-path membership still passes, because both are pinned, so ids from the wrong major are emitted. Nothing fixes which major a corpus gets, or forbids reading it from the corpus's `package.json`. Fix: a committed major per corpus, resolution by a fixed table, and an exact source-file set assertion.
3. **TEX5 (High).** In the C6 per-map filter, an Express map whose sites were all filtered away or misattributed shows `sites 0`. Go's recipe hides a `sites 0` line (`Makefile:280-283`). So C4 (2) can "pass" by not being printed. Fix: zero sites on a pinned corpus is fatal, the two surfaces must be disjoint, and the counts must add up.

---

**Scope.** I read `docs/plans/express-map/02-architecture.md` (C3, C5–C7, C10–C13, Program behavior, Fit, Flow, Constraints, External), `01-product.md`, the evidence files `repository-structure.md`, `research-1.md` and `corpus-candidates.md`, and the baseline (js-map `02-architecture.md` C22–C39, `threat-model-1.md`, `threat-model-4.md`). Read-only; I analysed no code. The baseline (TJS1–TJS8, TJS24–TJS31, C22–C30) is treated as given.

**Entry points.**
- EX1: growthbook `packages/back-end` source, including `declare global { namespace Express }` and `declare module "express-serve-static-core"` augmentations.
- EX2: growthbook's `pnpm-lock.yaml` (v9) and its workspace specifiers.
- EX3: the tarballs of the two new pinned typing sets and their `@types` closure.
- EX4: Express v4.22.3 `lib/express.js`, read for 4.x-only names.
- EX5: Opengrep's bundled rules at `f0a382de`, third-party YAML.
- EX6: the generated surface's callback rows and `bases=` rows, as input to generate, recall and validate.

**Boundaries.**
- BEX1: corpus lock → deps directory, now overlapping the tool package's names.
- BEX2: two pinned sets → one checker program, where membership and the module name are taken from the path.
- BEX3: typings → surface callback rows → generated rule text (C13).
- BEX4: oracle TSV → per-map filter → recall (C6).
- BEX5: Express point → Node site credit (C10).
- BEX6: bundled rules → cross-check count (C7).

**Assets.**
- A2: recall integrity (C4 (2), C9).
- A3: surface integrity.
- A6: regress completes.
- A10: rule-text integrity (generated rules match only what the classifier decided).
- A11: the C4 (4) cross-check count is honest.
- A1 (host execution and credentials) is unchanged: no new path runs code.

**Threats (8 shown)**

- **TEX1.** High. A2, A6. EX2/EX3 → BEX1/BEX2. Decision + structural. Evidence: Failures line 26; C24; verdaccio.lock:62-63.
  - Threat: corpus locks carry the same `@types/express*` closure as the tool package. C24's refusal breaks both installs. If not refused, the corpus copy shadows the pinned copy, and Express sites drop out with no error. A loosened membership test would let a corpus or TOFU tarball's `.d.ts` decide Express ids.
  - Mitigation (design rule): amend C24/C39. The lock converter drops every package in the pinned Express closure (`@types/express`, `-serve-static-core`, `serve-static`, `send`, `qs`, `range-parser`, `body-parser`, `connect`, `mime`, `http-errors`, …, exact list fixed in code) and prints each dropped line. `jsdeps.py` refuses a lock that still holds one. Fixed options resolve those module names to the pinned copy. Membership stays "real path inside a pinned directory", never a name pattern. After the build, exactly one copy of each closure package is in `getSourceFiles()`, or the run fails.
  - Verification: a canary deps `@types/express@5.0.0` with a fake `Request.body` is refused at install, and no emitted Express site's declaration path lies outside the pinned directories.
  - Covered: no. C24/C39 cover `@types/node` only.
- **TEX2.** High. A2, A3. EX1/EX3 → BEX2. Structural. Evidence: Fit jsmap row; open fact 2.
  - Threat: mixed majors. Express 4 typings bind to core 5, or the major is picked from the corpus's `package.json`. Wrong-major ids are emitted, 5.x-only names are credited on growthbook, and the surface run can merge the wrong pair.
  - Mitigation: the major per corpus (`express4` or `express5`) is a committed field in `corpus.yaml` or the paths file, never read from corpus files. A fixed table in code maps each major's module names to its own pinned directories, in both the surface runs and the oracle. Each program asserts its exact (package, version) source-file set. The TSV header echoes the typing set, and `recall.py` checks it against the surface header byte for byte (extending §2's `#typings` check).
  - Verification: in the growthbook program, every Express declaration path is under the 4.17.25/4.19.9 directories. A run given the other major fails before emitting.
  - Covered: no.
- **TEX3.** Medium. A2, A3. EX1 → BEX2. Structural. Evidence: §2 item 2; C24 counts built-ins only.
  - Threat: module name from a package path, plus corpus augmentation. growthbook-style `declare global { namespace Express { interface Request { user … } } }` and `declare module "express-serve-static-core"` merge into the pinned symbol. If membership or the module name is read from the merged symbol's first declaration, or from raw path text, corpus members get Express ids, or path text enters ids.
  - Mitigation: the module name comes from a fixed table (pinned directory → `express`), not from path text. Membership is tested on the declaration the checker resolved for that member, not on the symbol. A member with both pinned and corpus declarations becomes `#count express-augment`, not a site. Corpus augmentations of `express`, `express-serve-static-core` and the global `Express` namespace are `#count` lines (extending C24).
  - Verification: a canary augmentation adding `Request.evil` and redeclaring `Request.body` gives no `express.Request.evil` site, and a count increments.
  - Covered: partly (C24's real-path rule).
- **TEX4.** Medium. A10. EX3/EX6 → BEX3. Structural. Evidence: C13; Program behavior.
  - Threat: callback rows (parameter type text, argument positions) flow from the typings into pattern text. A type or name holding `$`, `...` or a quote becomes a metavariable or breaks YAML (TJS24's class). A typings bump silently changes rules. The corpus does not reach this path: the surface program's roots are pinned typings only.
  - Mitigation: a callback row holds only (method id, argument index, parameter index, parameter type as a surface id). `validate.py` refuses a row whose type id is in neither surface, or whose indices are out of range. The generator spells receivers from ids through the existing escaped forms, writes only through the YAML dumper, and never emits typings text. The surface is committed and drift-checked.
  - Verification: a fixture row with type text `$X` is refused by validate. Generated rules reload with the expected rule count. A surface diff is the only way rules change.
  - Covered: partly (TJS24 escaping, C21 pin).
- **TEX5.** High. A2. BEX4. Structural. Evidence: Failures line 24; §1 `Makefile:280-283`; §2 item 6.
  - Threat: the filter hides a failure. Every Express site is filtered as "other map", or misattributed by C117 `redeclared`. The Express line then reads `sites 0` and is not printed, or the filtered count is never reconciled. An id in both surfaces is ambiguous.
  - Mitigation:
    - An id in no surface stays exit 3.
    - `validate.py` requires the two surfaces to be disjoint.
    - `recall.py` prints `sites N, other-map M, outside 0` per map and requires N + M to equal the TSV's site count.
    - On a pinned corpus, a map with 0 sites exits non-zero (no Go-style skip).
  - Verification: deleting the Express typings from the TSV makes recall fail, not print nothing. The counts add up on both corpora.
  - Covered: partly (the "counted, never silently dropped" wording).
- **TEX6.** Medium. A2. EX6 → BEX5. Structural. Evidence: C10; §4; TJS27.
  - Threat: crafted or overbroad `bases=` credits wrongly. A chain that reaches `stream.Readable` would let `express.Request.read` credit unrelated sites. Credit pooled into C4 (2), or into the Node map's slice-25 numbers, inflates both. One point could credit two sites.
  - Mitigation:
    - Credit runs only from an Express inherited row X.m to the Node site O.m, where O is on X's validated chain, with the same member name and equal labels, on the same file and line (and column where both have one), one to one.
    - Credit is applied only to the C9 line, over the fixed 65-site list from slice-25.
    - Validate refuses `bases=` cycles, absent targets and label mismatches against the parent (C34 (2)).
  - Verification: the Node map's pm2 and verdaccio lines match slice-25 byte for byte. A two-points-one-site fixture credits 1.
  - Covered: partly (C34, TJS27 (1)).
- **TEX7.** Medium. A11. EX5 → BEX6. Structural + manual. Evidence: C7; §5; CLAUDE.md "Loose ends".
  - Threat: overbinding (every `function($A,$B)` in any rule becomes `Request`/`Response`) makes the C4 (4) zero hollow, or underbinding inflates it. The `../opengrep` working tree is modified and holds untracked directories, so rules read from it may not be the `f0a382de` ones. YAML could be read unsafely.
  - Mitigation:
    - Bind only in a fixed file list: `javascript/express/**` plus the two named files.
    - Bind by arity: 2 → req, res; 3 → req, res, next; 4 → err, req, res, next.
    - Read rule bytes with `git show f0a382de:<path>`, not from the working tree, using `safe_load` with a size cap.
    - Print `bound / unread / ambiguous / absent` counts, and hand-dispose every leftover (C149).
  - Verification: the file list and its blob hashes are recorded. A planted untracked rule file is not read. The counts sum to every Express-rooted name.
  - Covered: partly (js-map C149).
- **TEX8.** Medium. A2, A6. EX1/EX2 → BJS2/BJS3. Structural. Evidence: C5; corpus-candidates growthbook row.
  - Threat: the new growthbook corpus. A TOFU pnpm v9 lock; `workspace:` packages (shared); licence-excluded `src/enterprise` files pulled in as non-root imports, which could add sites to the scope; 284k LOC against the time limits.
  - Mitigation: C22/C23/C26/C29/C30 apply as written. In addition:
    - The paths file for workspace specifiers is committed and reviewed.
    - The oracle emits sites only for root files from `corpus.py files`.
    - Time is measured per slice (C128).
  - Verification: no TSV site lies under `src/enterprise`. `jsdeps.py check` exits 0 before regress.
  - Covered: mostly (C22–C30). New: only the root-only sites rule.

**Decisions the plan must record.**
1. Amend C24/C39 for the Express closure (TEX1).
2. A committed per-corpus major, fixed-table resolution and an exact source set (TEX2).
3. Module names from a table, resolved-declaration membership and augmentation counts (TEX3).
4. Callback rows hold ids only, and validate checks them (TEX4).
5. Disjoint surfaces, reconciled counts and zero sites fatal (TEX5).
6. Scoped, one-to-one C9-only credit (TEX6).
7. Pinned-blob reading and an arity-bound file list (TEX7).
8. Root-only sites (TEX8).

**Transferred risk (needs your explicit approval).** The publishers of `@types/express` 4.17.25/5.0.6, `@types/express-serve-static-core` 4.19.9/5.1.3 and their closure, at lock time. This extends C31. Owner: you. Not yet approved.

**Limitations.**
- Not checked:
  - whether `jsdeps.py`'s refusal list is literally "any tool-package name" or only `@types/node`/`typescript` (TEX1 holds either way);
  - how npm aliases nest the two core majors;
  - whether growthbook augments `Express.Request` (very likely, not verified);
  - whether the cross-check uses `safe_load`.
- The overlay's Express facts (Fit, overlay row) are taken as covered by TJS24–TJS31.
- No receipt path was named, so none was written.

**Omitted: 3, all low.**
- Reading `lib/express.js` for 4.x-only names: record its hash and add the names by hand, never by executing it.
- The `GO_RULES` glob sweeping the new rules directory: a measurement issue the design already lists.
- The overlay's single `--surface` KeyError: it fails closed.
