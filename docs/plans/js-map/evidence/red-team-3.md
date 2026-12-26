<!-- sf-red-team result, 2026-10-08, Gate 4 round 1; written by the main agent from the returned report -->
# Red team 3: JS/TS map Gate 4

Verdict: FLAWED (NEEDS REVISION)
Review kind: red-team
Review: independent
Subject: slices docs/plans/js-map/04-slices.md=601d3225ad6695853d40cdad1b0d704dfaf46e3361fb4a5226a575fcfce538fa; 03-program-design.md=ad90b0d0eb5bb16317cf0f65ae814a56803eed672db92a0e2e05387246b54241; 02-architecture.md=de58809b5199cbdedc92e693ebe9c7346cd8998d2e1705221e40e6cd0d3e5c48; 01-product.md=920902c5a60f5b2a1982b668ead6c94d6748268e5de1d7837b803cdca24fcaf5
Bottom line: The order is right (oracle, surface, deps, anchors, generator, feasibility, regress), and feasibility comes as early as C20 allows. But the Makefile selector fixes (C43) are scheduled in slice 7, while the first JS map appears in slice 5, so slice 5's own regress witness cannot pass. Several test rows are also assigned to slices before their code exists, and the "Go/Python/Java unchanged" diff cannot see the outputs that slices 4 and 7 change.
**BLOCKER F1** (Foundations): `JAVA_MAPS`, `regress-go` and the `java-test` glob are fixed in slice 7, but the JS map and its test modules appear in slices 5 and 2. Slice 5 witness (3) fails for certain.
MAJOR F2 (Coverage): T63, T65 and T11 assert behaviour of later slices (recall, regress-javascript, anchors). Slices 5 and 6 add test modules but cannot register them in `js-test`.
MAJOR F3 (Security): T15's preload-canary legs for `anchors` mode, `feasibility-js.py` and the `regress-javascript` recipe belong to no slice (TJS6/D17).
MAJOR F4 (Verifiability): the C84 diff keeps only `TOTAL|exit=` lines, so it cannot see feed, compose or floor drift, which are the changes in slices 4 and 7.
MAJOR F5 (Dependencies): slice 6's allowed id-rule or surface fix forces regeneration and re-baselining in files outside its Exact files. No earlier witness is rerun.
MAJOR F6 (Hard bar): verdaccio's workspace `--paths` is "if needed" and is never passed by any witness or recipe. Feasibility could measure a degraded program.

## Findings

**F1 · BLOCKER · Foundations · C82/C43 placement; slice 5 witness (3); slice 7 Exact files (`Makefile` `JAVA_MAPS`, `java-test`, `regress-go`)**
- Evidence (Manual tier, Makefile read):
  - `Makefile:23` is `JAVA_MAPS := $(shell grep -l '^lang: java' $(MAPS))`, which matches `lang: javascript`.
  - `Makefile:284` loops `recall.py` over `JAVA_MAPS`. impact-3 §9 says this "fails as recall failed".
  - `Makefile:194` scans the whole `rules` directory, so `rules/javascript/` joins the Go scan from slice 5.
  - `Makefile:123` `java-test` discovers `test_*java*.py`, which matches `test_surface_javascript.py` (slice 2) and `test_lang_javascript.py`/`test_generate_javascript.py` (slice 5).
- Failure: slice 5 commits `maps/javascript.yaml`. Its witness (3) then runs `make regress-java`, which runs recall on the JS map before slice 7 adds the JS branch. The result is exit≠0 or extra TOTAL lines, so the diff fails. From slice 2, `make java-test` also runs JS modules.
- Fix: move the three C43 edits and T47 (using a temporary map, as T47 already does) into slice 2, which already edits the Makefile and adds the first `*javascript*` test module. At the latest, they go in slice 5.

**F2 · MAJOR · Coverage · Slice 1 Acceptance (T11, T63, T65); C85; slice 5 and 6 Exact files**
- Evidence:
  - T63 expects "`recall.py` counts each in its form", but recall's JS `forms_for` lands in slice 7 (T40, T68).
  - T65 expects "`regress-javascript` fails only on the first", and that target is slice 7.
  - T11 expects "the same fixture through `anchors` reads nothing outside", and `anchors` is slice 4.
  - T14's "no TSV file renamed" is the caller's rename, and the first real caller is the slice 7 recipe.
  - Under C85, a module "not yet written is skipped by name in the Makefile until its slice adds it". Slices 5 and 6 add `test_lang_javascript`, `test_generate_javascript` and `test_feasibility_javascript`, but `Makefile` is not in their Exact files.
- Failure: slice 1 either cannot make T63/T65/T11 pass, or it trims them silently. In slices 5 and 6, the named `test_T…` rows never print, so the C85 witness fails. The alternative is an existence-based skip, under which a deleted module passes unnoticed.
- Fix:
  - Split the rows as T60 and T61 were: T11a (oracle)/T11b (anchors, slice 4), T63a/T63b (recall, slice 7), T65a/T65b (regress gate, slice 7), T14b (rename, slice 7).
  - Add `Makefile` to slices 5 and 6, or list every module up front and fail on any module that is listed but missing.

**F3 · MAJOR · Security · T15a (slice 1) and T15b (slice 2) only; slices 4, 6 and 7 have no T15 leg**
- Evidence: T15 requires that `npm_config_registry` gives exit 3 for "each mode", and that the `NODE_OPTIONS=--require=<canary>` marker is absent through every caller: the Makefile recipe, `surface_javascript.py`, `test_jsmap.py` and `feasibility-js.py`. This is threat-model-2 D17's verification property for TJS6. Three legs are unassigned:
  - `anchors` mode is added in slice 4.
  - `feasibility-js.py` is a new node caller in slice 6, whose only acceptance row is T50.
  - The `regress-javascript` recipe runs node in slice 7, which has only T48.
- Failure: a caller that forgets the `env -i` allowlist runs a profile preload before the guard can detect it, and no witness fails.
- Fix: add T15c (anchors, slice 4), T15d (`feasibility-js.py`, slice 6) and T15e (`regress-javascript` recipe, slice 7).

**F4 · MAJOR · Verifiability · C84; "The regress diff"; slice 5 witness (3)**
- Evidence (Makefile read):
  - The diff keeps only `TOTAL|exit=`.
  - `Makefile:203-204` and `:233` send Go/Python `compose source-sink` to `/dev/null`.
  - Floor lines (`:202`, `:232`, `:290`) and Java's printed `source-sink` (`:291`) are not captured.
  - Recall TOTAL does not read `function`.
- Failure: slice 4 changes feed's anchoring and the `$F` branch. Slice 7 changes compose's key and floor's `--ext` default (C69's exact risk was Python's floor turning into `[".go",".py"]`). None of these can change a TOTAL line, so a real Go/Python/Java move passes. Slice 5's `git diff` also omits `tests/go-ext-*`.
- Cost: there are five triple runs (the baseline, then slices 3, 4, 5 and 7). regress-java alone took 1,140 s, 95% of its bound. The runs are feasible, but a diff that is blind to the changed outputs does not justify that cost.
- Fix: in the baseline and in every rerun, also record the floor lines and Java's `source-sink` lines. Also record the `sha256sum` of each corpus's `scan-results/<c>.poi.jsonl` and of `compose.py <c>.poi.jsonl source-sink` output. Add `tests/go-ext-*` to the git diff.

**F5 · MAJOR · Dependencies · C82 ("an outside-surface id is an id-rule defect fixed inside slice 6"); slice 6 Exact files; slice 6 witness (2)**
- Evidence: slice 6 may change `jsmap.js`, `surface_javascript.py`, the committed surface and `build/lang/javascript.py`. Any of those changes requires regenerating the outputs below, all of which belong to slices 1, 2 and 5 and none of which are slice 6 files:
  - `rules/javascript/`, `tests/javascript/generated/` and `coverage/javascript-coverage.json` (the drift check in `make check`);
  - the seed map ids;
  - `tests/javascript/oracle/basic/expected.tsv` and the surface canned runs;
  - the counts in slice-3.md.
- Slice 6's witness also reruns neither `make check` nor the slice 2/3/5 witnesses. Separately, `... | tee /tmp/js-feasibility.txt; echo "exit=$?"` has no `set -o pipefail` in the slice 6 block, so `exit=` reports tee's status.
- Failure: GO is declared on a surface that `make check` then rejects, or the fix is made in out-of-scope files without review.
- Fix: either add those files to slice 6 and require `make check` plus the slice 2, 3 and 5 witnesses after any fix, or make any id-rule fix a STOP-and-replan. Add `set -o pipefail` to the slice 6 block.

**F6 · MAJOR · Hard bar · Slice 3 Exact files ("`paths/verdaccio.json` (new, if workspace paths are needed)"); slice 3 witness (2); 03 `regress-javascript` recipe**
- Evidence:
  - 02 C26 says `workspace:` entries are refused and "workspace packages map to corpus source through C23's paths file".
  - verdaccio's pin is `paths: [packages/]` in a pnpm monorepo.
  - Neither the slice 3 oracle command nor 03's regress recipe passes `--paths`, and no check shows whether cross-package imports resolved.
- Failure: verdaccio's `@verdaccio/*` imports stay unresolved. Those files keep only semantic diagnostics (non-fatal under C64), so `error-file` stays 0 and the witness passes. Meanwhile receivers typed through workspace packages, including C38's Express `req`/`res`, drop out of the oracle. The 90% ceiling and the framework share are then measured on a different denominator. make-lock's closure may also stop at workspace links.
- Fix:
  - In slice 3, measure unresolved workspace specifiers as a printed count and decide on the paths file from that count.
  - Pass `--paths` in the slice 3 witness, in `feasibility-js.py` and in the regress recipe whenever the file exists.
  - Have make-lock follow workspace links for the closure instead of failing.

Checked clean:
- **Risk order:** feasibility needs the deps-backed oracle (slice 3) and the shapes (slice 5). C20 also requires the anchor lister first, so slice 6 is the earliest position. Slice 7 recall changes do not alter what `feasibility-js.py` scores.
- **Sizing:** slice 1 is large (the guard, jail, membership and the whole id rule with C60/C61/C63/C67/C72) but forms one coherent oracle increment. No slice is ceremony only.
- **Structure:** router `check` reports no findings. T1–T71 and T21b are all assigned, with T51 deferred to C83.
- **Witness commands (macOS):** the scan output path `scan-results/anchors.json` matches `tools/scan.sh:26,42`. The feed, `corpus.py files`, `fetch-corpus.sh` and `limit.py` argv match the current code. `cut -f1` matches the tab-split surface (`common.py:93`). The printf tab patterns work with BSD grep.

Threat model: MODELED (supplied in the approved 03 §Threat model, evidence/threat-model-2.md, D10–D20 as C48–C58). Gate 4 adds no boundary, and F3 is the gap it finds.

Limitations:
- verdaccio is not fetched (`corpus/` has no pm2 or verdaccio), so F6's need for a paths file and pnpm's workspace `link:` lines are inferred from 02 C26 and C7, not measured.
- The C88 seed maps `fs.WriteStream.write` without its parent `stream.Writable.write`. Whether `check_entries` (C34 (2)) then demands `differs` is not settled by 03's wording. It could fail slice 5's `make check`; this is unverified.
- Slice 7's `^framework` grep assumes the line starts the output, while 03 says the line is printed "beside TOTAL".
- The expected TSV in slice 1 is written by the slice itself. Consider grepping T7's named sites as well.
- The regress run times are taken from CLAUDE.md, not rerun.
- Plan documents were read with the native Read tool, because SMTC `file read` returned a 5,293-token ref (over the 4,096 cap). Makefile and tools facts are Manual tier, from `grep`/`sed`.

SMTC receipt:
- `file read` (`smtc file read --root <repo> --path docs/plans/js-map/04-slices.md --start-line 1 --end-line 60 --format json --max-tokens 2048 --session-id sf-plan-red-team-2026-10-08`): run; outer ok, `truncated: true`, ref token_estimate 5293 > 4096, so the ref was not opened. Interpretation: the plan artifacts were read natively instead.
- No symbol legs: every finding rests on Makefile and plan text (Manual tier), not on a code-symbol claim.
