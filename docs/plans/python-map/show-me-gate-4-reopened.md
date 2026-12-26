## What problem do we have?
Slice 5 said STOP: the +import ceiling was 69.7% on pip and 69.2% on borg. That figure used C53(2)'s worst-case entry set (every member plus every module-level item), not the product bar, which is recall over *mapped* items (01-product.md:17). It also found that the oracle reports f-string phantom sites (875 pip / 1,135 borg rows) that every recall figure divides by. You chose A1+A2 (Q18), and Gate 3 was re-approved with C60-C65. The slice plan now has to fix the ground truth and measure the real bar before any Go-visible change (C52).

## How will we solve it?
Three evidence slices go in before the shared layer. Only these rows are new:

| Slice | Outcome | APIs used or changed | Witness | Review | Temporary limit |
|---|---|---|---|---|---|
| 6 | The oracle drops mypy's synthesised f-string `join`/`format` sites; real sites inside replacement fields stay (C61) | `tools/oracle/python/oracle.py`; `tests/python/oracle/fstring/`; `evidence/fstring-check.py` | `make oracle-test` OK for T34; before/after on pip and borg removes only `builtins.str.join`/`builtins.str.format` rows at `ast.JoinedStr`/`ast.FormattedValue` positions (about 875 and 1,135) | code-review | `scan-results/fstring-before/`, `scan-results/fstring-after/` removed at slice end |
| 7 | The ids pip and borg use, classified under C64 and `schema/roles.yaml` without their receiver forms, committed before any mapped-set figure (T37) | no product code; `entry-ids.py`, `entry-set-1.yaml`, `check-entry-set.py` | `check-entry-set.py` exits 0 and prints `T37 ok` | red-team | `entry-set-1.yaml` is evidence until slice 10 imports it (C67) |
| 8 | Recall re-measured per mapped entry on the engine, with hand rules in the C33/C62 shapes. `GO` only at >= 90% on pip AND borg (C60) | no product code; `remeasure.py`, `remeasure-probes/`, `feasibility-2.md` | `Verdict: GO` or `Verdict: STOP`; `T37 ok` both before and after | red-team | **The new hard stop:** on STOP, Gate 1 reopens with you before any further classification |

```diff
  1-5    done, unchanged
+ 6      oracle drops f-string phantom sites
+ 7      ids pip and borg use, classified blind
+ 8      re-measure on the mapped set: GO or STOP
- 6-18   shared layer ... complete
+ 9-21   the same slices, renumbered; slice 9 depends on "slice 8 = GO"
```

- **C67, slice 7 into the map.** Slice 10's seed `maps/python.yaml` imports every decision in `entry-set-1.yaml` unchanged. Where an id is in both, `entry-set-1.yaml` decides the role, facet or exclusion, and the seed list keeps only its `via`. Slice 10 stops and comes to you as a C59 change if `entry-set-1.yaml` excludes `io.BufferedIOBase.read`, `http.client.HTTPResponse.read` or `logging.Logger.info`, or gives them a role other than source, source, sink. Slices 13-20 keep these decisions. Changing one needs a new C row that states the figures known at the time (C64(4)).
- **C68, your review-scope rule (C65), from slice 6 on.** A defect in a Gate 2 C13-C17 guarantee always blocks. Beyond that, a finding blocks only if a pinned corpus can trigger it by itself and it runs corpus code, escapes confinement, corrupts an output, or hides or invents a site in non-evasive code. Each slice gets at most two security-review rounds; after that, non-correctness findings are recorded limits.
- **Slice 10** adds the C62 shapes to `matching`. T35, T36 and T39 run through `make unit` -> `tests/tools/test_lang_python.py` on `tests/python/shapes/*.py`.
- **Slice 11:** `recall.py` handles all nine `#count` categories (C36 as amended by C63(5)).

## How will we confirm it is solved?
All of these are planned. None has run yet.
- f-string fix -> T34 OK, and only phantom rows change -> `make oracle-test` + `fstring-check.py` (slice 6)
- blind classification -> every printed id classified, C64(1) excluded, only the C64(2) exceptions mapped, commit before any `feasibility-2.md` -> `check-entry-set.py` `T37 ok` (slice 7)
- mapped-set bar -> `<corpus> mapped=<x>% members=<y>% excluded-rows=<n> (<share>%)`, the C48 table, and the verdict; `entry-set-1.yaml` unchanged since slice 7's completion commit -> `remeasure.py` + `check-entry-set.py` (slice 8)
- C62 shapes -> OK for T35, T36, T39 -> `make unit` (slice 10); nine categories -> T25 OK -> `make unit` (slice 11)

Recommendation: approve. The three slices carry out the re-approved C60-C64 exactly. Gate QA is READY with nothing blocking. Slice 8 settles the Gate 1 question before slice 9 touches Go.
Limits: The QA note (non-blocking): slice 7's own `check-entry-set.py` run has no completion commit to compare against yet, so the unchanged-since check is skipped there or takes the commit as input. The Gate 3 format lint found 4 `clarification-row` findings in the approved 03-program-design.md; two of them (C47, C60) are cosmetic format defects for the Gate 3 owner to fix. No witness has run; figures were checked against the evidence files only. `sf-red-team` was not triggered for this revision (the reason is recorded). The GO/STOP result is still open.
Gate 4 reopened after slice 5's STOP. Gates 1-3 are approved (Gate 3 re-approved 2026-09-24). Slices 1-5 are done; slices 6-21 are proposed.
Sources: 04-slices.md (C66-C68, rows 6-11, Slice 6/7/8/10/11 interfaces, "Reopening after slice 5"); 03-program-design.md C60-C65, T34-T39; evidence/slice-5.md; evidence/feasibility-1.md; 00-status.md Q18; gate-4-qa.md
Approve Gate 4, or what should change?
