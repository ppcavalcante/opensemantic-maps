# Gate 4 QA
## Verdict
READY

## Questions and findings
Round 5 (C85). The C84 fix for G4Q-19 holds: `export LC_ALL=C` is in the witness header, the seed check reads entries and exclusions as JSON, and seed exclusions must name one exact id. No blocking finding. All dimensions below pass.

Non-blocking observation (not a verdict finding; fixing it is optional):
- N1, classification witness line 278 (C84 (3)).
  - What: the glob test is `"*" in x["match"]`, but `build/common.py:166` (`excluded_by`) also treats `?` and `[` as glob characters.
  - Failure scenario: a marked seed exclusion written as a `?` or `[` glob would not be refused, and line 281 would then miss the ids it covers.
  - Why it is not blocking: the JavaScript `api` pattern forbids those characters in ids (schema, js-map C40). Measured: 0 of the 25,131 exclusions across all 14 committed maps use a `?` or `[` glob without a `*`.
  - Optional fix: `if any(c in x["match"] for c in "*?["):`.

## Checked dimensions
- Subject completeness, readability, freshness: pass.
  - HEAD is 98e36ee, and the review state is `prepared`.
  - 04-slices.md is unchanged against HEAD. The only change since round 4 (4a1ed9f) is C84, C85 and the witness lines 40 and 271–280.
  - There is no product change between ba7f661 and HEAD outside docs/plans/express-map, so slice 1 (0)'s baseline is still taken on ba7f661's code.
- C84 (1), `LC_ALL=C`: holds.
  - Every `sort` and `comm` in the witnesses now runs in one byte order. That includes `mine`, `ids`, the seed list, the reads check and the class groups.
  - No called program is put at risk by the export:
    - Every node launch strips it. The witnesses' and the Makefile's `env -i … LANG=C.UTF-8`, `test_jsmap.py`'s `scrubbed_env`, and `surface_javascript.py`'s allowlist all do this. The future `surface_express.py` does too, under 03 C61 (d). So jsmap.js's `ALLOWED_ENV` guard (PATH, HOME, LANG) is not tripped.
    - Python 3.14 enables UTF-8 mode under the C locale.
    - `tools/test-rules.sh` sorts both sides of its `comm`, and Makefile line 306 already uses `LC_ALL=C`.
    - The baseline (slice 1 (0)) and every later snapshot run under the same header, so the C72 diff compares like with like.
- C84 (2), the JSON-based seed check: holds.
  - `json.dumps` never folds, and the marker is ASCII, so `ensure_ascii` cannot split it.
  - The check reads both `entries` (`api`, which the schema requires) and `exclusions` (`match` and `reason`, which the schema requires).
  - Measured: `json.dumps` succeeds on all 950 entries and 1,283 exclusions of maps/javascript.yaml (no date or other non-JSON scalar).
  - Under `pipefail`, a Python failure or `sys.exit` reaches `exit=$?`. An empty list gives one blank line, which `comm -12` against `mine` ignores.
- C84 (3), exact-id seed exclusions: holds, with N1.
  - An exact `match` equals a surface id. `excluded_by` then covers that id alone, so `comm` against `mine` sees it.
  - A marked `*` glob exits 1 in every classification slice, slice 7 included, so a seed glob from slice 4 cannot pass slice 7.
- Clarification inventory: pass.
  - C70–C85 are resolved, owned by Gate 4 and targeted at none, each with a decision source.
  - 01's Gate 2 deferrals (C3, C5, C6, C7, C10) are resolved in 02 under the same IDs.
  - 02 and 03 hold no open row. The 2 apparent 03 matches were test-plan rows, not C-rows.
  - No choice is deferred to Engineering.
- Every 03 test row has exactly one owning slice: pass.
  - 03 has 59 E-rows. The union of the `Acceptance:` lines is the same 59, none twice.
  - Each slice's `R=` list equals its Acceptance list, minus the witness blocks E5, E9 and E23.
- Every deferred invariant has exactly one owning slice: pass.
  - 03's 7 `deferred to slice N` lines map to C79 (5)'s names: `node-lines`, `pinned-directory`, `no-closure-in-locks` and `site-counts` in slice 1; `disjoint-surfaces` in 2; `no-typings-text` in 3; `one-to-one-credit` in 4.
  - Each slice's Exact files hold the source.
  - Slice 1 (7) names `sf-verify-cert verdict` on `.smtc/analyzers/ex-<name>.yaml` against `docs/plans/express-map/controls/`. The fallback is the E-row test while SMTC is unhealthy (C74, C80 (8)).
- Direct witnesses fail before their work and pass only when the outcome holds, read against the real formats: pass.
  - Lock lines are `name<TAB>version`. verdaccio.lock holds exactly 9 closure `@types` lines.
  - compose `--json` records carry `file`, `function`, `function_line` and `points[].api`. Measured on the current scratch output: 67 distinct baseline keys, and no function name with a space, so the awk `$1 $2 $3` key is sound.
  - The regress echoes and floor loop (Makefile lines 401–462):
    - recall's `TOTAL oracle sites N, found F` (recall.py:366);
    - floor's `<label> lines covered:` (floor.py:204, 210);
    - `failed=` printed only by test-rules.sh;
    - no `exit=` printed by any recipe, so the `exit=0` count of 4 is exact.
  - test-rules.sh's lang and fixture layout matches `tests/javascript-ext-express/{<base>.*,generated/<base>/*}`.
  - `coverage.py --list {mapped,excluded,unreviewed}`.
  - The surface headers match 03 line 96.
  - The `JS_CORPORA_<map>` names match 03 C50.
- Dependencies and build order: pass.
  - Slices 1–5 run in sequence. Slice 6 depends on 2, 4 and 5 and ends at the user's GO or STOP.
  - Slices 7–10 run in sequence, each on the user's answer to the one before. Slice 11 runs on the answer to 10, and slice 12 depends on all of them.
- No open rows, no unresolved planning choice, no deferral to Engineering: pass. Conditional files have stated triggers.
- 01 success checks each have a delivering slice and check: pass.
  - Metric 1: slice 10 and slice 12 (1).
  - Metric 2: slice 12 (2). It checks both bars and prints total map-alone and the floor, recorded as `- floor:` lines.
  - Metric 3: the reads check in slices 4, 5, 7–10 and 12.
  - Metric 4: slice 11 (2), re-cited in slice 12 (4).
  - Metric 5: slice 12 (3). The threshold 59/65 = 90.8% is the least count at or above 90%.
  - The out-of-reach shapes: slice 12's carried-limit lines.
- Backticked prerequisites resolve on PATH: pass.
  - `type -P` under bash resolves every program in the slice 1, 5 and 7 lists, including `go`, `jq`, `shasum`, `smtc` and `pnpm`.
  - These exist: `.venv/bin/python`, `../opengrep/bin/opengrep`, `$NODE_BIN/{node,npm}` (v26.7.0 Cellar), tools/fetch-corpus.sh, tools/_common.sh, tools/limit.py and docs/plans/js-map/evidence/regress-snapshot.sh.
  - `f0a382de…^{commit}` resolves in ../opengrep/tests/semgrep-rules, and `ba7f6617…^{commit}` resolves here.
- Red Team before this review, findings resolved: pass. red-team-5's findings 1–6 are adopted as C79 and are reflected in the witnesses. Rounds 1–4's fixes (C80, C81, C82, C84) are present.
- Template conformance: pass. It has the 9-column slice table and one interface subsection per slice, with Uses, Changes, Design, Acceptance and Temporary behavior.
- Gate 1, 2 and 3 stage dimensions: not applicable. Those gates are approved upstream and were read as evidence.

## Limitations
- SMTC was not run. The packet states that it is unhealthy here and forbids it, and no `sf-smtc-doctor` verdict was supplied. The evidence is native file reading and read-only shell or Python probes (Manual tier).
- No witness, test, `make` target or regress was run. The probes were:
  - `json.dumps` over maps/javascript.yaml;
  - glob-character counts over maps/*.yaml;
  - the source-sink key count over the existing scratch files under scan-results/js-map/regress/.
- threat-model-1.md and threat-model-2.md were not reread. The TEX mapping was checked against 03's Threat model section and C75/C79 (3).
- 00-status.md and round 4's gate-4-qa.md are bookkeeping or a generated report, which the helper refuses to track. They were read directly, for context only.
