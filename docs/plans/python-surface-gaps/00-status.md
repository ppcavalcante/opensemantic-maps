# Status: Python surface gaps

- Gate 1 — Product: APPROVED 2026-09-27
- Gate 2 — Architecture: APPROVED 2026-09-28
- Gate 3 — Program Design: APPROVED 2026-09-28
- Gate 4 — Slice plan: APPROVED 2026-09-28

## Factory settings

- presentation: auto

## Loop signal

{"generation":10,"boundary":null,"reopened":false,"history":[]}

## Slices

- [x] Slice 1 — tracer bullet: the superset check (rule-superset.py) runs, self-test and identity run
  - proof: .venv/bin/python docs/plans/python-surface-gaps/evidence/rule-superset.py --self-test; identity run 88fa712 vs itself (04-slices.md Witness commands, Slice 1) -> self-test 20/20 exit 0; identity: allowances 0, part 1 2198 entries 0 losses, part 2 13 fixtures 9514 expected lines 0 losses, exit 0 (completion commit 9167c35); reviews: code-review=SHIP, qa=VERIFIED
- [x] Slice 2 — the surface is the 3.10–3.15 × 3-platform union with private module-level names
  - proof: 04-slices.md Witness commands, Slice 2: make surface-python; id count; make oracle-test; make generate && make check; rule-superset.py T52b vs 88fa712; make regress -> surface 23134 items exit 0; id count 3; oracle-test 169 OK (4 skipped); check passed=70 (first run 69/70 under load avg 28, pair passed alone, full rerun 70/70); T52b 1 allowance (C11) 0 losses; regress pip 92.3% borg 93.4%, source-sink unchanged 18/34 (completion commit 0a0a955); reviews: code-review=SHIP, adversarial=PASS, qa=VERIFIED
- [x] Slice 3 — classified: new ids whose last part does not start with `_`
  - proof: 04-slices.md Witness commands, Slice 3: remaining-count; classified-count; make check; make regress -> remaining 0; classified 2; check passed=70; regress pip 92.3% borg 93.4%, source-sink unchanged 18/34 (completion commit 84771d6); reviews: qa=VERIFIED
- [x] Slice 4 — classified: new ids whose last part starts with `_`; 0 unreviewed
  - proof: 04-slices.md Witness commands, Slice 4: coverage.py (T28); classified-count; make check; make regress (T29) -> unreviewed 0 (23134 symbols, 656/656 packages); classified 2; check passed=70; regress pip 92.3% borg 93.4%, source-sink unchanged 18/34 (completion commit 634b610); reviews: qa=VERIFIED
- [x] Slice 5 — complete: cross-check 8 → 0; docs describe the widened surface
  - proof: 04-slices.md Witness commands, Slice 5: crosscheck-static.py T53; make check; unreviewed count; BASELINES heading -> T53 in-scope missing 0 (was 8 at 88fa712; 19 out-of-scope remain); check passed=70; unreviewed 0; heading 1 (completion commit c2cb29f); reviews: qa=VERIFIED

## Notes for a fresh session

- Branch `python-bundled-crosscheck` (from 88fa712; plan, slices 1–5 committed). After slice 5: merge to main, then discuss Java (user's instruction).
- 88fa712 is the fixed baseline for T48, T50a and rule-superset.py; its surface equals main's.
- Gate 3 QA round 3 fixes (N4 T52a values; C18(3) wording; the win32 WindowsSelectorEventLoopPolicy pair; Least confident 2 rewritten) are not listed in 03-program-design.md's round list (N7); 03 is approved and left unedited.
- Gate 2's "276 removed members" count shifts by the 6 re-owned `child_watcher` members (gate3-measurements.md).
- SMTC's structural core is broken in this repository; evidence is Manual tier.
- Deviations recorded in slice evidence, not in 03: slice 1 `scan` reads `ruleid:` annotations itself (engine refuses mismatched fixtures); slice 2 `merge_versions` step 3 also renames bases=/returns=/type= through the fold.
- Slice 2 accepted limits (slice-2.md records 6–8): 14 unlinked duplicate ids (zipfile.CompleteDirs, _typeshed.wsgi.*, _ctypes._CField, + members) plus N5 — slice 3 classifies each like its twin; 228 private-module re-exports not recorded as spellings (C8 = defining fullname only); C20 lineage ranges.
- `make check` can flake under heavy load (tools/test-rules.sh has no --timeout 0); a failing rule test that passes alone is load, not a defect — rerun.
