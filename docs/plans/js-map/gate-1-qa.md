# Gate 1 QA
## Verdict
READY
## Questions and findings
No blocking findings. Round 3 of the Gate 1 reopening for C114 (user answer, Gate 2 grilling Q29). 01-product.md has not changed since commit 6b414b8, the text round 2 reviewed. Round 3 exists because round 2's binding to 00-status.md was invalidated when Gates 2-4 were set to "pending"; that file is machine state, and `gate-qa track` refuses it as a review source.
C114, C6 (2) and Success metric 2 agree. The Announcement does not overclaim. No clarification row is `open`. Gate 1 stays in product language.

None blocking.

- N1 (note, non-blocking; source: 01-product.md Announcement). "In seconds" (approved text, unchanged) describes the map scan. The overlay needs the type checker to run on the project first (D21: "It needs a program that type-checks"). The Announcement offers the overlay only in the recall sentence, as the way the 90% figure was measured, not as part of the in-seconds result. So it does not overclaim. Recorded so that the presentation keeps those two claims apart.

## Checked dimensions
- Subject completeness, readability and freshness: pass. 01-product.md is a regular, readable file, and `git log` shows 6b414b8 as its last change. `git diff 1406912 -- docs/plans/js-map/01-product.md` (1406912 is the approved text) shows exactly four changes: C6's closing "(2) amended by C114", the new C114 row, Success metric 2 and the Announcement's recall sentence. `router check` returns no findings.
- Clarification inventory: pass. C1-C15 and C114 each have a stable ID, class, status, owning Gate, target and decision source. No row is `open`. The `deferred` rows are C3, C5, C7, C8, C9 and C11, each targeting Gate 2. 02-architecture.md imports each one under its original ID as a `current-Gate decision`, `resolved`, owned by Gate 1 with target `none`. C114 is a `user clarification`, `resolved`, owned by Gate 1 with target `none`, sourced "user answer, Gate 2 grilling Q29". That is a valid source for a user answer under the protocol: the row itself is the deciding section.
- Gate 1 technical choices remain Gate 2 deferrals under their original IDs: pass (see above). C114 is a product decision about which number decides "done", not a technical choice.
- C114, C6 (2) and Success metric 2 agree: pass.
  - C114 selects recall with the per-project overlay at >= 90% on each of the two pinned projects, with map-alone recall always reported beside it (D21).
  - C6's row keeps its original text and ends "(2) amended by C114", which points the reader to the amendment.
  - Success metric 2 states the overlay bar (C8, C114) and explains that the overlay is not independent of the checker. It reports the map-alone share beside it and keeps the lint-suppression floor (C9).
  - Upstream is consistent. 02-architecture.md C112 says "the recall with the overlay decides C6 (2) (C114)". 04-slices.md C106 and C109 judge GO with the overlay, and C111 (5) reports recall both ways. gate-2-qa.md G2Q-1 asked exactly this question, and C114 answers it.
  - The motivating number is sourced: feasibility-2.md gives verdaccio's map-alone deciding ceiling as 81.50% (652/800).
- Announcement does not overclaim: pass. It says the map finds >= 90% "with an overlay built for each project from the type checker's facts" and shows the map-alone share beside it. It does not present the 90% as map-alone. Note N1 applies.
- Gate 1 product language: pass. The changed text defines the overlay in plain words ("extra matching rules built for that one project from the type checker's own findings") and gives the reason the map-alone figure is reported. Mechanism details (fact format, builder, thresholds) stay in Gates 2-4 (C107-C112).
- Gate 1 problem, outcome, non-goals and product-language evidence: pass. These are unchanged from the approved text. Problem, Success metric, Non-goals, Announcement and Screens ("No UI.") are present. The rule counts cite evidence/research-2.md, and the Node line dates cite evidence/research-1.md.
- Red Team: pass. The Gate records "sf-red-team: not triggered — Gate 1 has no plan to challenge".
- Gate 2, 3 and 4 stage-specific dimensions: not applicable.

## Limitations
- 00-status.md was not tracked: `gate-qa track` refuses it as machine state. The Gate's status values were read only through `router check` (gates: Gate 1 in progress, Gates 2-4 pending, findings empty).
- The decision source "Gate 2 grilling Q29" is attested only by the C114 row and by show-me-gate-1.md. show-me-gate-1.md is a generated presentation, not a decision source. This matches the protocol's convention for user answers.
- No SMTC leg was run. Gate 1 relies on no source code, only on plan documents, evidence documents and DECISIONS.md D21.
