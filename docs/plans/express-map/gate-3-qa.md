# Gate 3 QA
## Verdict
READY

## Questions and findings
Blocking: none.

Round 4 fixes verified:
- G3R4-1: fixed. C45 now reads "A JavaScript map whose stem is not `javascript` puts its stem in every rule id". Go, Python and Java maps keep the language, and the ten `go-ext-*` maps are named as unchanged. This matches the code. `generate.py:106` calls `rule_id(lang, lab, sym.id)` with `lang = doc["lang"]`, and a Go framework map's `lang` is `go`. The invariant "Go, Python and Java generated outputs do not move" (line 232) and the compose rule "Go, Python and Java records each count under their language as one origin" no longer disagree with C45.
- N1 (round 4): fixed. E24 asserts that every Express id starts `poi-javascript-ext-express-`, which is the prefix compose's origin test needs (line 150). It also asserts that Go framework rule ids are unchanged.
- N2 (round 4): fixed. C45 states `rule_id(lang, lab, api, stem=None)`, with the encoding chosen by `lang` and `stem` as the prefix when given. Its three callers exist as named: `generate.py:106`, `build/overlay.py:118` (`rule_id(doc["lang"], …)`) and `build/overlay_javascript.py:232` (`rule_id("javascript", …)`). With the keyword defaulting to `None`, the Go/Python overlay caller needs no change.

Non-blocking notes:
- N1. `build/overlay.py` is named in C45 as a caller but is not in `## Files`. That is consistent, because it never passes `stem` and the default keeps its behaviour. Saying "unchanged" beside it would remove a question for sf-tdd.

## Checked dimensions
- Subject completeness, readable regular paths, freshness: PASS. 01, 02 and 03 are tracked at HEAD b1a59ca. Gates 1 and 2 are APPROVED 2026-10-22 (00-status.md). The 03 diff since round 4 is the C45 row and the E24 row only.
- Clarification inventory: PASS. C44–C69 each have a stable ID, class, status `resolved`, owning Gate 3, target `none`, a policy and a decision source. Incoming Gate 1 deferrals were resolved at Gate 2 under their original IDs.
- Gate 1, 2 and 4 stage-specific dimensions: not applicable.
- Gate 3 files, interfaces, flow: PASS. Each contract names a seam that exists or a proposed file. C45 and the generate, overlay and compose contracts agree with each other and with `generate.py:77-81,106`, `overlay.py:118` and `overlay_javascript.py:232`. `feed.py:362` takes the rule's last dotted component, so the id format change needs nothing there.
- Test plan (name, seam, assertion): PASS. Every row has an E-number, a caller/input and an observable result. C45 → E23 and E24; C69 → E38b.
- `## Repository evidence`: PASS. Every linked `evidence/` file exists. verdaccio.lock has a `not triggered` reason. impact-1, impact-2 and impact-3 cover the changed symbols. sf-dataflow, sf-protocol-check and sf-codebase-intel each have a `not triggered` reason.
- Invariants & spec dispositions: PASS. Every line is in the `existing check:` or `deferred to slice <N>:` form. T11a (test_jsmap.py:180) and T15a (test_jsmap.py:270) exist.
- Threat model: PASS. threat-model-2 is MODELED. TEX9–TEX16 are mapped to C53–C61 and E-rows. TEX1–TEX8 are mapped to E-rows.
- Red Team: PASS. red-team-4 preceded the QA rounds, and F1–F6 are resolved as C62–C67.
- No open row or Engineering deferral: PASS.

## Limitations
- SMTC was UNHEALTHY per the packet (the supplied doctor verdict), so native read and grep were used: Manual tier. No make target, test, oracle or regeneration was run.
- This round re-read the rows changed since round 4, plus the rule_id code and its callers. The rows and evidence confirmed in rounds 1–4 (probe-1, research-1, the repo-view files, impact-1–3, threat-model-2 and red-team-4) were relied on as recorded and not re-read.
- This review is the one the user approved after the round limit.
