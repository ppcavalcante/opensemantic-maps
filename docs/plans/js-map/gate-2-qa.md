# Gate 2 QA
## Verdict
READY
## Questions and findings
Blocking: none. All five findings from the previous round are closed (G2Q-1, G2R-1 to G2R-4), and so is note G2N-1. Three notes follow. None of them blocks.

- G2Q-1, closed. 01-product.md C114 (user answer Q29, Gate 1 re-approved 2026-10-13) makes recall with the overlay decide C6 (2), with map-alone recall always reported beside it. C6's row says "(2) amended by C114", and Success metric 2 (01:30) matches. 02's C112 ends "the recall with the overlay decides C6 (2) (C114)". No line in 02 contradicts this.
- G2R-1, closed. Flow step 2 (02:79) now gives round 3's GO conditions:
  - the overlay over every non-built-in surface id, scanned with the map rules;
  - on both corpora, the deciding ceiling with the overlay ≥ 90.0%;
  - overlay precision ≥ 95.0% over non-built-in ids;
  - 0 outside-surface ids and 0 shape defects;
  - the map-alone lines are printed and equal round 2's.

  This matches C109 as amended by C111 (8)(e), and C111 (7)(e).
- G2R-2, closed. `## Repository evidence` (02:106-108) now links feasibility-2.md (STOP, 81.50%), threat-model-4.md (MODELED, TJS24–TJS31; TJS27 accepted) and red-team-5.md (NEEDS REVISION, then round 2 APPROVE). All three files exist, and each verdict matches the file's own header.
- G2R-3, closed. Flow step 5 (02:82) now does three things:
  - builds the overlay from `#fact` lines;
  - scans `rules/javascript` and the overlay together, with the oracle and the builder run fresh in one recipe;
  - has `feed.py` drop and count overlay records outside `overlay_file`, per C111 (7)(c), (f).

  The Fit row for `tools/oracle/javascript/` now names `build/overlay_javascript.py` and feasibility round 3 as users.
- G2R-4, closed. `Failures:` (02:51) lists the builder's failures, each with its outcome:
  - exit 2 with nothing written on a chain-predicate failure, a glob character in a path, a path outside the root, a missing `#file` line, or a root-level exclude that names part of the root path;
  - non-zero exit on an empty overlay;
  - `recall.py` exit 2 when the overlay comes from a different TSV;
  - an out-of-scope result is dropped and counted.

  This matches C111 (3), (7)(c), (f) and (8)(d), and 03's `Rejects:` line (03:156).
- G2N-1, closed. C112 now "records C111 (1)'s amendment of C98" and no longer claims to amend C98.
- G2N-2 (note, not blocking). C112's Decision source column lists Q25–Q28, C106–C110 and C111. The cell's C6 (2) clause comes from C114 (Q29), which the cell cites inline only. If C114 is added to the source column, the row's provenance is complete.
- G2N-3 (note, not blocking). C111 (7)(e) (TJS28) makes the regress `source-sink` the map alone, prints `+overlay` separately and keeps `origin`. 02's Flow step 5 and the compose Fit row say only "`compose source-sink`". Today's `tools/compose.py` has no `origin` handling, and Go's regress composes map and overlay records together (Makefile:284). 02 does not contradict C111, which C112 records and which Gate 3 C113 and slice 13 (T97) carry. Stating "source-sink over map records" in Flow step 5 would make Gate 2's text match.
- G2N-4 (note, not blocking). The C9 row says "the oracle recall alone decides C6 (2)". In context this means the oracle recall rather than the floor. After C114, that oracle recall is the recall with the overlay. A reader could take "alone" to mean map alone, so rewording it to "the oracle recall (with the overlay, C114), not the floor" would remove the ambiguity.
## Checked dimensions
- Subject completeness and freshness: pass.
  - 02-architecture.md, 01-product.md and 04-slices.md have no uncommitted changes (`git status`).
  - The diff from 13c6cea to the working tree on 02 consists of the C112 row, the regress bullet, the overlay Failures line, the Fit rows (oracle, feed, recall, new `build/overlay_javascript.py`), the Data line, Flow steps 2 and 5, and three evidence links.
  - Every file relied on was tracked before it was read, and each is a regular, readable file.
- Clarification inventory: pass.
  - Every row (C3, C5, C7–C9, C11, C16–C39, C112) has a stable ID, class, status resolved, owner, target none and a decision source.
  - Gate 1's deferrals C3, C5, C7, C8, C9 and C11 (target Gate 2 in 01) are imported under their original IDs and resolved.
  - No row is deferred or open, and no Gate 2 choice targets a later Gate.
  - See G2N-2 for C112's source column.
- Consistency with C114: pass.
  - C112, Program behavior (recall reported two ways), the recall Fit row and Flow step 5 all report map-alone recall beside recall with the overlay. With the overlay is the deciding figure.
  - C38's "under 90%" stop is amended through C112 and C109.
  - D21 is the precedent; its "the map-only number stays the map's own measurement and is reported beside it" matches C114.
- Consistency with C106–C111: pass. The C112 elements each trace to a C111 clause:
  - per-file facts for receivers and calls: C107, C108, C111 (2), (8)(a)–(b);
  - the per-file builder with `overlay: true` and `overlay_file`: (3), (7)(c);
  - non-built-in entries for feasibility: (8)(e);
  - recall two ways: (5);
  - the TSV hash refusal: (7)(f);
  - Go's `build/overlay.py` unchanged: (3);
  - the independence cost accepted in C106 and C109: (6), (7)(d).
- Gate 2 grounded fit, interfaces, flow and constraints: pass.
  - The new module is modelled on `build/overlay.py`, whose per-target `paths:` scoping, `overlay: true` and never-committed output are confirmed in D21.
  - Overlay records carry `origin` in `tools/feed.py:378-394`.
  - The Data section states that overlay rules are derived under `scan-results/` and never committed.
  - "Go, Python and Java must not move" still holds, because Go's overlay is untouched.
  - See G2N-3.
- Target-Gate choices: resolved; none remain open.
- Red Team and threat model: pass. Both ran before this fresh review on the overlay replan's text (04-slices.md C111):
  - threat-model-4.md: MODELED, mitigations C111 (7);
  - red-team-5.md: round 1 NEEDS REVISION, findings 1–6 resolved as C111 (8); round 2 APPROVE.

  Every architecture element C112 adds traces to a clause those reviews covered. C114 is a product-level choice of which recall decides and adds no architecture element, so no new Red Team round is triggered. The accepted risk (TJS27, independence from the oracle) is owned by the user through C106, C109 and C114.
- The dimensions specific to Gates 1, 3 and 4 do not apply. 01, 03 and 04 were read only for consistency.
## Limitations
- The packet stated that SMTC was unhealthy, so only native reads, grep and git were used. No `sf-smtc-doctor` verdict was supplied. Evidence tier: Manual.
- Round 3's ceilings and precision were not re-measured. GO or STOP is decided by slice 12's run, not by this review.
- threat-model-4's engine-level limits (glob matching in `paths:`, `idText`) are settled in C111 (7) and (8)(d) as refusals and test rows. They were not re-probed here.
