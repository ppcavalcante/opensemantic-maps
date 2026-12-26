# Gate 2 QA
## Verdict
READY

## Questions and findings
Blocking: none.

Round 3 status:
- G2R-7 is fixed (commit dd80f24).
  - C7 ends "Refined by C20".
  - C10 reads "Amended by C19, C24, C28, C36".
  - C17 reads "Amended by C25. Refined by C28".
- G2R-8 is fixed (commit dd80f24).
  - External bullet 1 cites `evidence/research-1.md` Q2 and Q5, and says "pinned in the tool package at the C34/C40 versions".
  - The Fit row for `tools/oracle/javascript/package.json` + lock now names express 4.17.25/5.0.6, core 4.19.9/5.1.3, `@types/serve-static` 1.15.10/2.2.0, `@types/send` 0.17.6/1.2.1, `@types/mime` 1.3.5, and the shared closure at the C34 versions (C34, C40). This agrees with C40 and with research-1 Q5.

Non-blocking notes (for Gate 3):
- N1 (carried): name the site emitters and the other walks: `jsmap.js:987-990`, `:861-865`, `:952`, `nodeHead`, `callId` and `moduleOf`.
- N2 (carried): growthbook's commit is not yet pinned. C5 and External say it is pinned when the corpus is added. The census used the scratch clone at `ddd1141`.
- N3 (carried): research-1 Q5 does not record `@types/body-parser@1.19.6`'s `connect: *`. body-parser and connect have the same versions in both sets, so C40 is unaffected.
- N4 (new, cosmetic): Constraints bullet 5 says js-map C22–C30 "hold for growthbook and for the Express typings" but does not repeat that C14 amends js-map C24/C39 for the Express closure. Failures bullet 6 and C14 both state the amendment, so Gate 3 is not misled. Adding "(js-map C24/C39 as amended by C14)" to Constraints would make the two lines read alike.

## Checked dimensions
- **Subject completeness, readable paths and freshness:** pass.
  - These files were tracked and read whole: 01-product.md, 02-architecture.md, research-1, red-team-1/2/3 and threat-model-1.
  - Tracked and spot-read: probe-1, repository-structure, corpus-candidates, shape-census.js, `Makefile`, `deps/verdaccio.lock`, `jsmap.js`, js-map slice-25.md and `crosscheck-javascript.py`.
  - In the working tree, 02-architecture.md, 01-product.md and the evidence files equal HEAD (dd80f24). 01-product.md has not changed since its re-approval at 8417aa5.
- **Clarification inventory:** pass.
  - C3, C5–C7 and C10–C43 each have a stable ID, class, status, owning and target Gate, and a decision source.
  - No row is open or deferred, and every target is `none`.
- **Gate 1 deferrals imported under their own IDs and resolved:** pass.
  - The Gate 1 deferrals C3, C5, C6, C7 and C10 are resolved by Gate 2 grilling Q7 and Q9–Q12.
  - C29 and C43 are imported, and their text matches 01-product.md.
- **Amendments noted both ways:** pass. Each "amends/refines" in C14–C43 has a matching back-note on the target row:
  - C17→C13; C18, C20, C24, C25 and C28 to all their targets; C19, C26, C33–C42.
  - C24 is now on C10 and C28 is now on C17.
- **Amendments do not contradict each other:** none found.
  - C41's N − K + M check replaces C18's N + M in Program behavior, Failures and Fit.
  - C36 extends C19's credit to the Express lines. The Node map's own lines stay byte-identical.
  - C39 narrows C34 and leaves `ownerChain` out of it.
  - C40 fixes the 4.x set that C22 and C15 rely on.
  - C30's stale "no Express site" sentence now defers to C37.
- **Gate 2 grounded fit, interfaces, flow and constraints:** pass.
  - Purpose, Capabilities, Failures, Fit, Data, Flow, Constraints and External agree with the rows: C15, C18, C26, C28–C30, C36 and C39–C43.
- **Target-Gate choices resolved:** pass.
  - The 5.x and 4.x typing sets are fixed in C34 and C40.
  - What is left to Gate 3 is mechanism, each bounded by a stated test or rule: the target name, the id-collision merge rule and the fixtures for each form.
- **Threat model:** pass. TEX1–TEX8 map to C14–C21, and the omitted item 1 maps to C21. The transferred risk is C22 (user answer), fixed to exact versions by C34 and C40.
- **Red Team:** pass.
  - red-team-1 F1–F6 map to C23 (with probe-1 and C29–C31) and C24–C28.
  - red-team-2 N1–N6 map to C33–C38.
  - red-team-3 R3-1–R3-4 map to C39–C42, and to C43.
  - The QA rounds since red-team-3 changed only wording, back-notes, a research record (Q5) and a Fit row that restates C34/C40. None added design, so no further Red Team was triggered.
- **Evidence grounding (spot-checked):** pass.
  - `Makefile:242` is GO_RULES and `:393` is JS_CORPORA.
  - The nine `@types` versions in `verdaccio.lock:55-87` equal C34.
  - slice-25.md:70 gives the 65 rows and the overlay's 57 (`url` 4, `end` 4), matching C32 and C38.
  - probe-1:16-18 and :175-176 give the ceilings in Constraints and C29: 37.0%, 54.2% and 32.3%.
  - research-1 Q5 gives C40's ranges.
  - corpus-candidates:86 gives C5's growthbook figures.
  - repository-structure §7 gives C7's 45 files and 51 ids.
- **Gate 1, 3 and 4 stage-specific dimensions:** not applicable.

## Limitations
- The dispatcher declared SMTC UNHEALTHY, so no SMTC leg was run. This review used native read, grep, sed and git only (Manual tier). SMTC receipt: none run; proposedNext: sf-smtc-doctor health.
- The router refused to track gate-2-qa.md (round 3) and 00-status.md as machine state or generated reports. Both were read for context only.
- These were not re-run: `npm view`, the probe, the census, the oracle and any make target. Spot checks covered the cited lines listed above, not every line of probe-1, repository-structure or jsmap.js.
