# Slice 12: complete (C4 and C9 met) and documented

Base commit `f7345fc` (C102, the user's answer on slice 11). sf-implement ran this on 2026-11-10 and 2026-11-11.

**Status:** every bar is met in the witness of record (`witness-12.log`, `witness-exit=0`) and in this file's own runs, whose recall, precision, points, floor and `source-sink` lines are identical (Witness results).
- `coverage.py --list unreviewed` exits 0 and lists 0 ids: 394 symbols, 126 mapped, 268 excluded.
- `make regress-javascript` exits 0. On verdaccio, +overlay 97.4% (261/268) and claimed map-alone 98.9% (185/187); on growthbook, 98.9% (3025/3059) and 99.8% (874/876). Total map alone is 69.0% and 28.6%.
- C9: `c9 overlay 61/65` (bar 59) and `c9 claimed-map 19/21` (90.5%, bar 90.0%).
- 45 `source-sink` functions read; the cross-check's 0 re-cited; 0 seed markers; the one open watch, `scan-growthbook`, closed on its measured value, for the user's confirmation (Judgement call 1).
- `make generate && JS_REQUIRED=1 RULE_TEST_SECONDS=300 make check` exits 0 in the witness of record (`Ran 686 tests in 4448.523s`) and in this file's own run (8,407 s): `failed=0`, 0 timed out, `Ran 686 tests` `OK (skipped=113)`, `passed=336 failed=0 no-fixture=0`, and generated output and every coverage file match `maps/`.
- The `--js-only` regress diff prints nothing (diff-exit 0): the Node map's lines on pm2, verdaccio and growthbook equal `regress-before.txt`.
- BASELINES.md, DECISIONS.md (D27), TOOLING.md and CLAUDE.md describe the Express map.

## Files

- `maps/javascript-ext-express.yaml`: not changed. It holds no seed marker: `grep -c 'seed, provisional (C77)'` prints 0, and a PyYAML scan of every entry and exclusion finds none (slice 10 re-decided the last three and rewrote the header's seed paragraph in the past tense, slice-10.md Deviation 5). So row 12's "removing seed markers" had nothing to remove.
- Generated: `make generate` (in the CI-contract run, Witness results block (6)) changed no file: the hash of `git status --porcelain -- rules tests coverage maps` (empty) and of every file under those four trees are the same before and after.
- `docs/BASELINES.md`: new section "Express — the framework map, Phase 8 baseline".
- `docs/DECISIONS.md`: new D27, "The Express framework map".
- `docs/TOOLING.md`: the `make regress-javascript` row (three corpora, per-map lists, the Express lines, `--by-origin`), new rows for `make surface-express` and `make feasibility-express`, `surface_express.py` among the self-documenting `build/` scripts, a `compose.py source-sink --by-origin` paragraph, and a new section "The Express map's tools" (`build/surface_express.py`, `jsmap.js oracle --express`, `recall.py` on the Express map with `--c9`, `make feasibility-express`, the cross-check command).
- `CLAUDE.md`: the "Phases 1–8 done" line, a "Phase 8 done for Express" paragraph in Current state, the repo layout, "Next" (PHP chosen, C100, C101; a new item 6, Express follow-ups; item 5 (a) updated), and a Known limits Express block (a)–(j).
- New: this file.
- Not changed: every tool, build and test file, the Makefile, `04-slices.md`, the map, and every generated file. `docs/plans/express-map/.gate-3-review.json`, `00-status.md` and the untracked `.gate-4-review.json` were already in the working tree when this slice started; this slice did not touch them. `../opengrep` was not touched.

## Witness results

The slice 12 block (04-slices.md "Slice 12:"), with the shared header, the C76 block with `W=2` and the recall watch, the reads check, the rule-test slowest pair and the `--js-only` regress diff.

**The witness of record** is the coordinator's run of that block: `scan-results/express-map/witness-12.sh`, log `witness-12.log`, on 2026-11-11 from about 03:06 to 06:13 CET, ending `witness-exit=0 seconds=11203` (L1438). Its values are final: the `- time:` line, both watch lines, the judgement call, the carried limits and the docs take them, and this file's own runs below are kept for the record (as slice 10 did). Its order: the unreviewed check, the regress, `uptime`, the C76 block and recall watch, C9, the reads check, seeds and watches, `make generate && make check`, the docs block, the slowest-pair loop, then the `--js-only` diff. Every block printed its expected value:
```
ls -d .git (start, L2; end, L1433)        -> .git, .git
(1) coverage --list unreviewed            -> exit=0 (L11); 0 ids (L13)
regress                                   -> exit=0 (L756)
uptime right after the regress (C98, L758)-> 3:47  load averages: 5.04 8.47 10.63
scan s: pm2 109.8 (L27), verdaccio 208.9 (L447), growthbook 2040.0 (L518)
regress seconds 2412                      (mtime of /tmp/ex-regress.txt, 03:46:53, minus that of
                                           /tmp/ex-unrev.txt, 03:06:41, written just before the regress)
(2) bars                                  -> 2, 2, 2 (L760, L762, L764)
C76 block                                 -> recall 6 (L768), c9 1 (L770), time 1 (L772), time-watch=0,
                                             low 0, recall-watch=0, skip 0 (L785), lines covered 6 (L787),
                                             floor lines 4 (L789)
(3) C9                                    -> 1, 1 (L792, L794)
(4) reads                                 -> 45 needed (L801), 0 missing (L804), in-scope line 1 (L806)
(5) seeds and watches                     -> 0 (L809), 0 open (L815)
(6) make generate && make check           -> Ran 686 tests in 4448.523s (L929), OK (skipped=113) (L931),
                                             passed=336 failed=0 no-fixture=0 (L1351), exit=0 (L1352),
                                             failed=0 count 1 (L1353)
(7) docs                                  -> 1, 1, 4/1/2/3, Phase 8 2, carried 19, each row cited (L1356–L1388)
rule-test slowest pair                    -> 24.68 s (L1397)
--js-only diff                            -> exit=0 (L1429), prints nothing (L1430)
uptime at the end                         -> 6:13  load averages: 8.38 7.58 4.73
```
**Equality with this file's own run.** The witness's regress lines (the `findings,` counts, the Express and Node `TOTAL` lines with precision and points, `framework`, `claimed map-alone`, `no-callback-row`, `shapes`, both `c9` lines, the 6 `lines covered` lines, `source-sink` and `by-origin`: 66 lines in `witness-12.log`) equal this file's own run's (`s12-regress.txt`) line for line: `diff` printed nothing. Only the scan times and the loads differ.

This file's own runs, below, are kept **for the record**. Each ran detached under bash with `unset NODE_OPTIONS; set -o pipefail; export LC_ALL=C`, one at a time, logging to `scan-results/express-map/` with an `s12-` prefix: the regress (`s12-regress.sh`), then one chained script (`s12-long.sh`) for the slowest-pair loop, `make generate && JS_REQUIRED=1 RULE_TEST_SECONDS=300 make check`, and the `--js-only` snapshot. The block greps ran from `s12-blocks.sh` (the block's lines verbatim, reading `s12-regress.txt` and the copy `regress-12/`, Deviation 2). No test ran while another long run did.

Block (2)'s regress, own run (`s12-regress.sh`; `scan-results/express-map/s12-regress.log`, `s12-regress.txt`; copied to `scan-results/express-map/regress-12/`):
```
ls -d .git (before)                     -> .git
uptime (before)                         -> 23:32  load averages: 6.15 9.12 18.71
make regress-javascript                 -> exit=0   (2026-11-10 23:32:59 to 2026-11-11 00:33:50 CET)
uptime (right after the regress, C98)   -> 0:33  load averages: 8.39 13.69 18.57
regress seconds=3651                    (date +%s before and after make)
grep -c '^  javascript-ext-express$'    -> 2
copied=0
ls -d .git (after)                      -> .git
```

The Express blocks, with the per-row listings left out:
```
== verdaccio
    950 findings, 0 errors
  scan s: 401.3
  javascript-ext-express
    map      TOTAL oracle sites 268, found 185 -> recall 69.0%; points 194, over-match 3 -> precision 98.5%; …
    framework 46/65 (70.8%)
    +overlay TOTAL oracle sites 268, found 261 -> recall 97.4%; points 296, over-match 3 -> precision 99.0%; …
    claimed map-alone 185/187 (98.9%)
    no-callback-row 0
    shapes inline-route=123 typed=55 chain=5 module=19 maker=77 alias=108 wrapper=0 destructured=0 untyped-receiver=0 other=2
    c9 claimed-map 19/21
    c9 overlay 61/65
security-directive same-line lines covered: 0/0 (no markers in scope)
security-directive next-line lines covered: 0/0 (no markers in scope)
  source-sink map 5
  source-sink +overlay 6
  by-origin map javascript 1 / javascript-ext-express 4 / mixed 0 / other 0 / total 5
  by-origin +overlay javascript 1 / javascript-ext-express 1 / mixed 4 / other 0 / total 6
== growthbook
    5382 findings, 2 errors
  scan s: 2886.2
  javascript-ext-express
    map      TOTAL oracle sites 3059, found 874 -> recall 28.6%; points 904, over-match 2 -> precision 99.8%; …
    framework 16/59 (27.1%)
    +overlay TOTAL oracle sites 3059, found 3025 -> recall 98.9%; points 3123, over-match 7 -> precision 99.8%; …
    claimed map-alone 874/876 (99.8%)
    no-callback-row 0
    shapes inline-route=32 typed=1366 chain=1188 module=55 maker=730 alias=976 wrapper=1162 destructured=8 untyped-receiver=0 other=92
security-directive same-line lines covered: 0/0 (no markers in scope)
security-directive next-line lines covered: 0/0 (no markers in scope)
  source-sink map 17
  source-sink +overlay 40
  by-origin map javascript 9 / javascript-ext-express 7 / mixed 1 / other 0 / total 17
  by-origin +overlay javascript 9 / javascript-ext-express 9 / mixed 22 / other 0 / total 40
```
(the by-origin lines print one bucket per line; they are joined here.)

- The Node map's blocks print slice 10's lines on all three corpora: pm2 1470/1499 98.1% and 1475/1499 98.4%, verdaccio 398/497 80.1% and 476/497 95.8%, growthbook 1319/2179 60.5% and 1399/2179 64.2%. pm2 scanned in 247.1 s (1549 findings, 0 errors), and its `source-sink` is 65 map alone and 66 +overlay.
- The 2 errors on growthbook are slice 5's engine warnings (`Mixpanel.ts` partial, `AnalyticsExplorationModel.ts` unscanned).
- Against slice 10: every `poi.jsonl` of `regress-10` and `regress-12`, sorted, has the same sha256 on all three corpora (pm2 1,518 records, verdaccio 757, growthbook 4,525). The sorted `source-sink` point lists (corpus, `file:function_line`, function, line, role/facet, api, origin) compare equal with `cmp`, 633 rows each. Every recall, c9, shapes, floor and `source-sink` line above is slice 10's witness of record's, value for value.

Blocks (1)–(5) and (7), own run (`s12-blocks.sh`, output in `s12-blocks.txt`), on the final text of this file and the docs. In order: (1) coverage exit and unreviewed count; (2) the +overlay and claimed bars met per corpus and the Express map lines; the C76 block (recall lines, c9 line, time line, `slow` count, time-watch, low recall count, recall-watch, the empty-corpus skip, `lines covered` lines, floor lines); (3) the C9 overlay and claimed-map bars; (4) needed reads, missing reads, the `in-scope … 0` line; (5) seed markers and watches left open; (7) the docs' counts, the carried-limit lines and each carried row's count in CLAUDE.md's Known limits:
```
== (1) C4 (1)
exit=0
0
== (2) both bars
2
2
2
-- C76 block
6
1
1
slow 1
time-watch=0
0
recall-watch=0
0
6
4
== (3) C9
1
1
== (4) reads
45
0
1
== (5) seeds and watches
0
0
== (7) docs
1
1
4
1
2
3
2
19
C1 3
C102 1
C19 1
C2 4
C20 1
C26 1
C29 1
C31 1
C38 1
C4 3
C43 1
C44 1
C5 2
C55 1
C91 1
C95 1
C96 1
C97 1
C98 1
```

The rule-test slowest pair, own run (`s12-long.sh`, first step; `scan-results/express-map/s12-pairs.log`):
```
ls -d .git (before)  -> .git
uptime (before)      -> 0:34  load averages: 8.02 13.43 18.42
pairs=32 failed=0    (each of the 4 role files in `rules/javascript-ext-express/` against its hand fixture and generated chunks; engine `scan --test --timeout 0` under tools/limit.py --seconds 300)
24.63 tests/javascript-ext-express/generated/poi-source/02.ts
27.89 tests/javascript-ext-express/generated/poi-source/01.js
28.54 tests/javascript-ext-express/generated/poi-source/01.ts
seconds=245          (00:34:01 to 00:38:06)
uptime (after)       -> 0:38  load averages: 4.53 9.08 15.29
ls -d .git (after)   -> .git
```

Block (6), own run, `make generate && JS_REQUIRED=1 RULE_TEST_SECONDS=300 make check` (`s12-long.sh`, second step; `scan-results/express-map/s12-long.log`, `s12-check.txt`):
```
ls -d .git (before)   -> .git
uptime (before)       -> 0:38  load averages: 4.53 9.08 15.29
hashes (before): git status --porcelain -- rules tests coverage maps | shasum -a 256
                      -> e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855 (empty status)
                 every file under rules tests coverage maps, sha256 of the sha256 list
                      -> 952c3c7ff2ba3458a91cf0c8381a85326b53e4a3531d8cbe79a1164551be28df
make generate: validate.py ok on all 15 maps; maps/javascript-ext-express.yaml: 128 rules in 4 role files; 28 fixture files;
               coverage/javascript-ext-express-coverage.json: 394 symbols — mapped 126, excluded 268, unreviewed 0 (100.0% reviewed); packages done 1/1
exit=0                (make generate && JS_REQUIRED=1 RULE_TEST_SECONDS=300 make check, 00:38:06 to 02:58:13)
seconds=8407
hashes (after)        -> e3b0c442…b855 and 952c3c7f…28df: unchanged, so make generate changed no file
grep -c 'failed=0'    -> 1
grep -c 'timed out'   -> 0
generated output matches maps/   (and each of the 15 coverage/*-coverage.json "matches maps/")
Ran 686 tests in 4562.488s
OK (skipped=113)
--- passed=336 failed=0 no-fixture=0 ---
uptime (after)        -> 2:58  load averages: 2.30 2.71 3.50
ls -d .git (after)    -> .git
```

Block (6), own run, the `--js-only` regress diff (`s12-long.sh`, third step; `s12-snapshot.log`, `s12-node-now.txt`):
```
ls -d .git (before)   -> .git
uptime (before)       -> 2:58  load averages: 2.30 2.71 3.50
bash docs/plans/express-map/evidence/regress-snapshot.sh /tmp/ex-node-now.txt --js-only  -> exit=0
diff <(sed -n '/^== node map$/,$p' regress-before.txt) /tmp/ex-node-now.txt  -> no output, diff-exit=0
seconds=383           (02:58:13 to 03:04:36)
uptime (after)        -> 3:04  load averages: 7.11 7.78 5.82
ls -d .git (after)    -> .git
```

## C4 and C9, measured

C4 as amended by C29 and C43, and C9 as amended by C29 (`01-product.md`, Success metric 1–5):

1. **C4 (1), every surface name decided.** `coverage.py --list unreviewed` exits 0 and lists 0 ids; `build/coverage.py maps/javascript-ext-express.yaml` prints `394 symbols — mapped 126, excluded 268, unreviewed 0 (100.0% reviewed); packages done 1/1`.
2. **C4 (2), both bars on each Express corpus** (C29, C43), computed from found/sites as the witness does:
   - verdaccio: +overlay 261/268 = 0.974, claimed map-alone 185/187 = 0.989; total map alone 185/268 = 0.690, reported.
   - growthbook: +overlay 3025/3059 = 0.989, claimed map-alone 874/876 = 0.998; total map alone 874/3059 = 0.286, reported.
   - The lint-suppression floor is printed for both, 0/0 (Floor), and so is total map alone (Success metric 2).
3. **C9, the 65 rows** (C29): `c9 overlay 61/65`, at least 59; `c9 claimed-map 19/21` = 0.905, at least 0.900. The 4 rows no point reaches are `req.url` writes (C38; Carried limits).
4. **C4 (3), every new `source-sink` function read:** the reads check needs 45 and finds 0 missing (`source-sink hits read`).
5. **C4 (4), the cross-check's 0**, re-cited from slice 11's witness of record (`evidence/slice-11.md`, `scan-results/express-map/witness-11d.log`), which the user accepted as written (C102). The map, the surface and the pinned rules (`f0a382de`) are unchanged since that run:

in-scope names the map cannot classify: 0

### Recall

The C76 lines. The recall and c9 values are the witness of record's, and equal this file's own run's (Witness results). The `- time:` line is the witness of record's: its `scan s:` lines, its regress seconds from the two `tee` files' mtimes, its slowest-pair loop, and its `uptime` right after the regress.

- recall: verdaccio map 185/268 69.0%
- recall: verdaccio +overlay 261/268 97.4%
- recall: verdaccio claimed 185/187 98.9%
- recall: growthbook map 874/3059 28.6%
- recall: growthbook +overlay 3025/3059 98.9%
- recall: growthbook claimed 874/876 99.8%
- c9: overlay 61/65, claimed-map 19/21
- time: rule-test slowest 24.68 s, scan pm2 109.8 s, scan verdaccio 208.9 s, scan growthbook 2040.0 s, regress 2412 s, load 5.04/8.47/10.63
- watch: scan-growthbook open — time 2,040.0 s for growthbook's scan in the witness of record (`witness-12.log` L518), over half (1,800 s) of its own 3,600 s limit (C91), so the C76 block requires this line; it is closed below on the same value (Watches). This file's own run, for the record: 2,886.2 s.

This file's own runs gave, for the record: rule-test slowest 28.54 s, scans of 247.1 s (pm2), 401.3 s (verdaccio) and 2,886.2 s (growthbook), regress 3,651 s (`date +%s` around `make regress-javascript`) and load 8.39/13.69/18.57 right after it.

Total map alone, reported beside the bars: verdaccio 69.0% (185/268), growthbook 28.6% (874/3059). No recall watch is due: the four deciding values are all at least 90.0%. The two map-alone values are reported, not deciding.

| corpus | line | slice 10 (witness of record) | slice 12 | change |
|---|---|---|---|---|
| verdaccio | map | 185/268 | 185/268 | none |
| verdaccio | +overlay | 261/268 | 261/268 | none |
| verdaccio | claimed | 185/187 | 185/187 | none |
| growthbook | map | 874/3059 | 874/3059 | none |
| growthbook | +overlay | 3025/3059 | 3025/3059 | none |
| growthbook | claimed | 874/876 | 874/876 | none |

No map entry, rule or fixture changed after slice 10 (slice 11 changed no map file; its regress diff printed nothing), so nothing here could move. The scan times are not the map's: with identical rules, growthbook's scan took 1,991.4 s (slice 9), 2,872.6 s (slice 10), 2,886.2 s (this file's own run) and 2,040.0 s (this slice's witness of record). slice-10.md found that end-of-run load did not explain slice 10's jump. The witness's lower time coincides with a lower load (5.04/8.47/10.63 right after its regress, against 8.39/13.69/18.57 after this file's own); a cause is not measured.

### Floor

The lint-suppression floor (C4 (2), Success metric 2; js-map C9, C46), both corpora, from `make regress-javascript`:

- floor: verdaccio security-directive same-line lines covered: 0/0 (no markers in scope)
- floor: verdaccio security-directive next-line lines covered: 0/0 (no markers in scope)
- floor: growthbook security-directive same-line lines covered: 0/0 (no markers in scope)
- floor: growthbook security-directive next-line lines covered: 0/0 (no markers in scope)

Neither corpus holds an eslint-plugin-security directive or a rule-naming `nosemgrep`/`noopengrep`/`njsscan-ignore` marker in scope, so the floor gives no independent check here (Carried limits, C5). pm2's two lines are 0/0 too; the regress prints 6 `lines covered` lines in all.

### source-sink hits read

The C79 (4) reads check, run on `scan-results/express-map/regress-12/`, needs 45 functions: verdaccio 5 (each has a point whose api starts `express.`) and growthbook 40 (none is in `source-sink-before.tsv`; 31 have an Express point). No pm2 function is new. The +overlay `source-sink` lists hold 112 functions (pm2 66, verdaccio 6, growthbook 40).

The needed set is slice 10's 45, and every function has exactly slice 10's points: the sorted point lists of `regress-10` and `regress-12` compare equal with `cmp` (633 rows), and so do the whole `poi.jsonl` files (Witness results). The corpora are at their pins (`git rev-parse HEAD` equals `corpus.yaml`'s commit for pm2, verdaccio and growthbook, each with an empty `git status --porcelain`), so the code behind each point is the code slices 4–10 read. So each verdict below is carried from slice 10, and says so.

Read in this slice, at the pin:
- every point's source line, printed by a scratch loop over the 45 functions' points (291 distinct lines, 308 points on verdaccio and growthbook); each line holds the call or read its point names;
- in full: `dotfilesMiddleware` (dotfiles.ts:17–32), the static-file handler (render-web.ts:32–49), the readme handler (readme.ts:62–95), and the functions whose findings are withheld pending disclosure (listed below), with the code they call.

Each verdict held. The reads make five observations worth a security look, in six functions, none claimed as a defect; each is withheld pending disclosure to its project: `fetchAudit`, `findOrCreateGeneratedHypothesis`, `upsertInstallation`, `getProducts`, `updateResource` and `getExperimentsFrequencyMonth`. `getProducts`' own verdict is no flow; it is counted for one observation only. They are carried as one limit (Carried limits, C4). No slice 12 point is new, so none of them is new in this slice.

- read: verdaccio packages/middleware/src/middlewares/dotfiles.ts:17 dotfilesMiddleware — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: no flow, and a guard. `req.path` (24, overlay; `req` is `$RequestExtend`, a project alias) is split on `/`, and any segment starting with `.` makes the middleware answer 403 with a bare `res.end()` (28) when the policy is `deny`, or 404 through `next`. Request data only decides whether to refuse; nothing of it reaches the response.
- read: verdaccio packages/plugins/audit/src/audit.ts:33 fetchAudit — same points as slices 7 to 10 (re-read at the pin in slice 12); read; finding withheld pending disclosure.
- read: verdaccio packages/middleware/src/middlewares/web/render-web.ts:32 <anonymous>:32 — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: no flow from request to sink. `req.params.all` (33) becomes `filename`. The `sendFile` at 43 sends the operator's `config.web.favicon`, and only for `favicon.ico`. The request path goes through `sendFileSafe(staticPath, filename, …)` (47), which confines it to `staticPath`.
- read: verdaccio packages/web/src/api/readme.ts:62 <anonymous>:62 — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: no flow. `req.query.v` (80) only selects a version that must exist (`resolveVersion`). The sink (88) is a bare `res.end()` after a 404, and the readme leaves as `text/plain` through `next`.
- read: verdaccio packages/web/src/api/sidebar.ts:32 <anonymous>:32 — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: no flow. As readme.ts: `req.query.v` (46) is used only by `resolveVersion`. The sinks (54, 80, 93) are bare `res.end()` calls after a 404.
- read: growthbook packages/back-end/src/api/bulk-import/postBulkImportFacts.ts:43 <anonymous>:43 — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: no flow past validation. The REST bulk import (`createApiRequestHandler(postBulkImportFactsValidator)`, zod-checked body) reads `req.body` (44, 59, 187–188, 399–400, 470–471). The sink at 436 is `Object.assign(existingFactFilter, filterPayload)`, which mirrors into memory an update already persisted.
- read: growthbook packages/back-end/src/api/configs/getConfigSchema.ts:32 <anonymous>:32 — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: no flow. `req.params.key` (33) looks the config up in the caller's org; `req.query.format`, `effective` and `source` (38, 39, 69, 70) select an output form and a stored projection. The `JSON.parse` (95) parses `fieldsToJsonSchema(…)`'s own output.
- read: growthbook packages/back-end/src/app.ts:267 <anonymous>:267 — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: no request flow. The `/robots.txt` handler reads `process.env.ROBOTS_TXT_PATH` (270), the operator's path, falling back to `../robots.txt`, reads that file once into a cache (272) and sends it as `text/plain` (283). The request is not read. Slice 8 adds two config/header points that are not in the source-sink list: `res.setHeader` of Cache-Control (281) and of Content-Type `text/plain` (282), both constants; the file is served as text, not markup.
- read: growthbook packages/back-end/src/controllers/config.ts:99 getExperimentsScript — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: worth knowing, no direct flow. `GET /js/:key.js` takes `req.params.key` (104) and looks the org up by API key. The 200 response (199) is a JavaScript document built from the org's stored visual experiments, meant to run on the customer's site, so whoever can edit a visual experiment decides script that runs there, by design. The request value reaches the output only through the error branch (229), `console.error(${JSON.stringify(e.message)})`, whose message is the lookup's fixed text; the 400 at 110 is a fixed string. Slice 8 adds config/header points for `res.setHeader("Content-Type", "text/javascript")` (103) and Cache-Control (198), constants; they confirm the body is served as script.
- read: growthbook packages/back-end/src/controllers/experiments.ts:1190 postExperiments — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: no flow to the sink. The body (1211) is the new experiment, with `organization` set from the context. `req.query.originalId`, `allowSameSeedAsOriginal`, `allowDuplicateTrackingKey` and `autoRefreshResults` (1383–1534) steer duplication. The `Object.assign` (1468) merges `resetExperimentBanditSettings(…)`, a server-built object.
- read: growthbook packages/back-end/src/controllers/experiments.ts:2422 postExperimentStatus — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: no flow to the sink. `req.params.id` and `req.body` (2436, 2437) select the experiment and the status. The `Object.assign` (2562) merges `resetExperimentBanditSettings(…)` into `changes`.
- read: growthbook packages/back-end/src/controllers/experiments.ts:2852 putExperimentPhase — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: no flow to the sink. Params and body (2858–2860), and the `Object.assign` (2927) of `resetExperimentBanditSettings(…)`.
- read: growthbook packages/back-end/src/controllers/experiments.ts:2958 postExperimentTargeting — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: no flow to the sink. As above (2964, 2985; `Object.assign` at 3092).
- read: growthbook packages/back-end/src/controllers/experiments.ts:681 getExperimentsFrequencyMonth — same points as slices 7 to 10 (re-read at the pin in slice 12); read; finding withheld pending disclosure.
- read: growthbook packages/back-end/src/controllers/features.ts:5577 putFeature — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: no flow to the sink. `req.params.id` and the rest of `req.body` (5599, 5612) are the edit, behind `canEditFeatureDrafts`. The `Object.assign` (5750) merges `resolveDraftEdit(…)`'s `merged` result into `updates`.
- read: growthbook packages/back-end/src/controllers/features.ts:895 postFeatures — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: no cross-org flow. The body (912–919) is spread into the new feature, behind `canCreateFeature`; `organization`, `id`, `archived` and `version` are written after the spread. The `Object.assign` (1000) merges `normalizeTargetingProjects(feature)`.
- read: growthbook packages/back-end/src/init/dotenv.ts:1 <module> — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: no request flow. At start-up `process.env.SECRETS_DIR` (10) names a directory; every regular file in it (12), except dotfiles and names already set (13), becomes an environment variable of its name with its contents (16). A Docker/Kubernetes secrets mount.
- read: growthbook packages/back-end/src/models/GeneratedHypothesis.ts:41 findOrCreateGeneratedHypothesis — same points as slices 7 to 10 (re-read at the pin in slice 12); read; finding withheld pending disclosure.
- read: growthbook packages/back-end/src/models/RampScheduleModel.ts:710 RampScheduleModel.applyApiUpdateLocked — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: no flow to the sink. The REST body (721, 730) is the update, checked against the in-lock document by `assertRampScheduleReplanAllowed`; the `Object.assign` (877) merges `normalizeRampPlanForceValues(…)`.
- read: growthbook packages/back-end/src/routers/attributes/attributes.controller.ts:278 getAttributeReferences — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: no flow. `req.query.ids` (283) becomes a set of keys to match. The `JSON.parse` calls (316, 349, 363) parse stored targeting conditions of the org's features, experiments and saved groups.
- read: growthbook packages/back-end/src/routers/events/events.controller.ts:26 getEvents — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: parsed request JSON reaches a query, contained. `req.query.type` (31) is `JSON.parse`d (33) into `eventTypes`, which slice 5 traced into `{ event: { $in: eventTypes } }` beside `organizationId`.
- read: growthbook packages/back-end/src/routers/events/events.controller.ts:62 getEventsCount — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: as getEvents (67, 68), for a count.
- read: growthbook packages/back-end/src/routers/importing/importing.controller.ts:133 proxyLaunchDarklyRequest — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: a server-side proxy, confined. The body's `url` and `apiToken` (147) become a `fetch` (161) to `resolveProxyUrl(url, "https://app.launchdarkly.com")`, which refuses a URL whose origin or path prefix differs from the base (`importing.util.ts`); the token goes as the Authorization header.
- read: growthbook packages/back-end/src/routers/importing/importing.controller.ts:20 proxyStatsigRequest — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: as LaunchDarkly. Blocked on cloud (30). The body's `endpoint`, `apiKey`, `method` (checked by `validateHttpMethod`) and `apiVersion` (41) become a `fetch` (58) inside `https://statsigapi.net/console/v1/`, with no `redirect` option, so redirects are followed.
- read: growthbook packages/back-end/src/routers/importing/importing.controller.ts:85 proxyEppoRequest — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: as above, confined to `EPPO_API_BASE_URL` with `redirect: "error"`. The `JSON.parse` (124) parses Eppo's response body (capped at 50 MB) to send it back.
- read: growthbook packages/back-end/src/routers/metric-analysis/metric-analysis.controller.ts:183 getLatestMetricAnalysis — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: no flow. `req.query.settings` is `JSON.parse`d (198) and then zod-parsed before the lookup. `req.params.metricid` (207, 219) selects the metric.
- read: growthbook packages/back-end/src/routers/organizations/organizations.controller.ts:184 getDefinitions — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: no flow. The request's `if-none-match` header (220) is compared with the computed ETag; the sink (221) is a bare `res.status(304).end()`. Slice 8 adds config/header points at 217 (`set` Cache-Control `private, no-cache`), 218 (`vary` X-Organization) and 219 (`set` ETag, computed from the definitions): constants or server values, which key a cache on the organization header.
- read: growthbook packages/back-end/src/routers/organizations/organizations.controller.ts:2427 postImportConfig — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: admin-only. `canManageOrgSettings` is checked first. The body's `contents` (2439) is `JSON.parse`d (2441) and given to `importConfig` with no schema check here, the org admin's own configuration.
- read: growthbook packages/back-end/src/routers/ramp-schedule/ramp-schedule.controller.ts:128 postRampSchedule — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: no flow to the sink. The body (140) is the new schedule; the `Object.assign` (156) merges `normalizeRampPlanForceValues(…)`.
- read: growthbook packages/back-end/src/routers/revision/revision.controller.ts:999 postRebase — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: no flow. `req.params.id` and the body (1004, 1005) select the revision and the strategies. The `JSON.parse` (1066) parses the client's `mergeResultSerialized`, only to compare its conflict field names.
- read: growthbook packages/back-end/src/routers/slack-actions/slack-actions.controller.ts:112 postSlackEvents — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: no flow, guarded. `req.body` (117, 123, 127) is zod-parsed and queued; the only sink (130) is `res.status(200).send("")`. Slack's HMAC over the raw body is checked first (`signedSlackPost`).
- read: growthbook packages/back-end/src/routers/slack-actions/slack-actions.controller.ts:52 postSlackInteractions — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: no flow, guarded. `req.body.payload` (57) is JSON-parsed and zod-checked; the sinks (69, 92) send `""`.
- read: growthbook packages/back-end/src/routers/vercel-native-integration/vercel-native-integration.controller.ts:345 upsertInstallation — same points as slices 7 to 10 (re-read at the pin in slice 12); read; finding withheld pending disclosure.
- read: growthbook packages/back-end/src/routers/vercel-native-integration/vercel-native-integration.controller.ts:405 updateInstallation — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: no flow to the sinks. `billingPlanId` (411) must be one of the plans; `req.params.installation_id` (424) goes to the license server. The sinks send fixed text (415), a message with the org's id (439) and `{ billingPlan }` (454).
- read: growthbook packages/back-end/src/routers/vercel-native-integration/vercel-native-integration.controller.ts:488 provisionResource — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: no flow to the sinks. The body (496) gives the billing plan, checked against the list, and the name of a project and SDK connection; `req.params.installation_id` (519) goes to the license server. The sinks send fixed text (500) and a message with a number (545).
- read: growthbook packages/back-end/src/routers/vercel-native-integration/vercel-native-integration.controller.ts:621 updateResource — same points as slices 7 to 10 (re-read at the pin in slice 12); read; finding withheld pending disclosure.
- read: growthbook packages/back-end/src/routers/vercel-native-integration/vercel-native-integration.controller.ts:697 getProducts — same points as slices 7 to 10 (re-read at the pin in slice 12); read; finding withheld pending disclosure.
- read: growthbook packages/back-end/src/routers/vercel-native-integration/vercel-native-integration.controller.ts:740 postVercelIntegrationSSO — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: worth knowing. The body's `code` and `state` (741) are exchanged with Vercel for a token, which `checkAuth` checks; the token's user is found or created and added to the installation's org. The sinks are fixed text (751), a message holding the token's `installation_id` (763, from the verified token, not the request) and a JSON object (800).
- read: growthbook packages/back-end/src/scripts/diff-features.ts:1086 main — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: no request flow. A developer CLI: `process.argv` (1087, 1088) picks the sub-command; the usage text goes to `console.error` (1107).
- read: growthbook packages/back-end/src/scripts/diff-features.ts:345 cmdFetch — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: operator script, worth knowing. `--uri` is a MongoDB connection string; the script dumps features and their organizations' full documents as JSON into `TEST_FEATURES_DATA_DIR` (355) or `~/Downloads/features-diff` (434, 439). The log lines (348–445) print counts and paths.
- read: growthbook packages/back-end/src/scripts/diff-features.ts:72 getTestFeaturesDataDir — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: no flow. The env var (76) names the dump directory, created with `mkdirSync` (81). The operator's choice.
- read: growthbook packages/back-end/src/scripts/migrate-encryption-key.ts:1 <module> — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: no flow. The previous encryption key comes in as `process.argv[2]` (25), so it shows in the process list and shell history. The `console.error` lines (27, 32) are fixed text.
- read: growthbook packages/back-end/src/services/python.ts:78 PythonStatsServer.constructor — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: no injection. `GB_ENABLE_PYTHON_DD_PROFILING` (79) only switches the command between `python3` and `ddtrace-run python3`. `spawn` (83) runs it with an argv array and the constructor's `script` path, with no shell. The ipc sources are the child's stdout lines (90–92) and stderr (141).
- read: growthbook packages/back-end/src/services/stats.ts:164 runStatsEngine — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: no request flow. `EXTERNAL_PYTHON_SERVER_URL` (167, 169) is the operator's stats server; the experiment data goes out by `fetch` (168), with `PYTHON_SERVER_AUTH_TOKEN` as a bearer token when set (175, 177).
- read: growthbook packages/back-end/src/util/secrets.ts:1 <module> — same points as slices 7 to 10 (re-read at the pin in slice 12); the verdict stands: no request flow. The module reads its env vars at load. The sinks are `JSON.parse` of `POSTGRES_TEST_CONN` (232) and of the webhooks env string (467, zod-checked and strict), and a fixed `console.error` (386) when `SECRET_API_KEY` is `dev` outside localhost. The operator's configuration.

### Watches

Slices 4–11 opened one watch, `scan-growthbook` (slice-7.md to slice-10.md, each `open — time`; slice 5's was the pre-C89 `(superseded: …)` line, which the witness's `- watch: <name> open` grep does not count). No recall watch was ever due: both deciding values stayed at or above 90.0% on both corpora after every classification slice. This slice's measurements open none other: in the witness of record its rule-test slowest pair took 24.68 s (150 s is half of `RULE_TEST_SECONDS`), pm2's and verdaccio's scans 109.8 s and 208.9 s (900 s is half of `SCAN_SECONDS`), and growthbook's 2,040.0 s (its own watch, below). This file's own runs, for the record: 28.54 s, 247.1 s, 401.3 s and 2,886.2 s.

- watch: scan-growthbook closed — time 2,040.0 s for growthbook's scan in the witness of record (`scan s:` line, `witness-12.log` L518), 56.7% of its own 3,600 s limit (C91); this file's own run took 2,886.2 s (`s12-regress.txt`), 80.2% of it and 113.8 s under the packet's 3,000 s stop line. Classification is complete (0 unreviewed), so the rule set is final: no later slice of this plan adds or changes an Express rule, and this is the value the watch was waiting for. Across slices 7–12 (the rules identical from slice 9 on), the witnesses of record and this file's own run read 1,986.4 / 2,028.5 / 1,991.4 / 2,872.6 / 2,886.2 (own) / 2,040.0 s. Load right after the regress (C98): 5.04/8.47/10.63 in the witness of record, 8.39/13.69/18.57 in this file's own run (6.15/9.12/18.71 before it). slice-10.md found that end-of-run load did not explain slice 10's 44% jump; the witness's lower time here coincides with a lower load, and a cause is not measured. The watch closes on this measured value, for the user's confirmation (Judgement call 1), and is carried as a time-watch Known limit (CLAUDE.md Known limits Express (j); Carried limits, C91).

### Judgement calls

1. **[!] The `scan-growthbook` watch is closed on this slice's value, 2,040.0 s of growthbook's 3,600 s limit in the witness of record (2,886.2 s in this file's own run), with no cost fix.** The rule set is final, so no later slice of this plan can move the scan through the map. With the same rules the scan has measured 1,991.4 to 2,886.2 s; the engine runs about 10 workers (slice-5.md, c90-cost (a)), and what else moves the time is not measured. Cost: a run has come within 713.8 s of the limit (2,886.2 s), so a busier machine, a role that grows or a change to the Express forms could pass 3,600 s with no watch open. The watch's lever stays a cost fix to `build/lang/javascript.py`'s Express forms, red first (C76), not ordered (C95–C98). It is carried as CLAUDE.md Known limits Express (j) and as CLAUDE.md "Next" item 6 (a). The alternative is to keep the watch open into the next plan, which this plan's witness refuses (C76).


## Carried limits

Each limit carried out of express-map, by the C-row that owns it, with the evidence that measured it. CLAUDE.md's Known limits (Express) groups them and cites each row.

- carried limit: express-map C29 — the map alone reaches only the claimed shapes. A use through a project's own alias of an Express type (verdaccio's `$RequestExtend`/`$ResponseExtend`) or a project wrapper (growthbook's `AuthRequest`/`ApiRequest` handlers) gets no point map alone; the overlay reaches it. That is why total map alone is 69.0% on verdaccio and 28.6% on growthbook while claimed map-alone is 98.9% and 99.8% (Recall). The oracle tagged verdaccio's Express sites alias 108 and growthbook's wrapper 1,162 and alias 976 (feasibility-1.md; slice-5.md (2)). The overlay is built from the oracle's facts, so the deciding +overlay recall is not independent of it (D21; C29).
- carried limit: express-map C43 — the unclaimed receivers and parameters: a handler registered on an unannotated parameter, a destructured parameter (growthbook `vercel-native-integration.controller.ts:232`), a union annotation, an app imported from another module (growthbook `server.ts`), `app.router` (express5), a route kept in a variable, a router a project function returns, and `Pick<Request, …>` parameters (growthbook `services/growthbook.ts`, 7 misses even with the overlay) (slice-7.md Limits 4, slice-8.md Limits 5, slice-9.md Limits 4). The oracle tags a variable annotated with an Express type, the global `Express.Request` named without an import, and a member reached through a property (`req.app.get(…)`) as `other` (slice-2.md Limits).
- carried limit: express-map C31 — forms no generator writes on a claimed shape: a three-member intersection (`Request & A & B`), a chain of two calls (`res.status(s).type(t).send(b)`: growthbook's 2 claimed misses), an optional-chain call (`res?.json(x)`), a rest or destructured handler parameter, and `next(err)` (slice-3.md Limits; feasibility-1.md). The guards are by name, as Known limits JavaScript (e): a parameter or local named `express` or `Router` still counts as the import, and a reassigned handler parameter keeps its claim (slice-3.md Limits (a), (b)). `express.static` under a renamed import or destructuring gets no point, from the generator's `RESERVED` skip, not the language (slice-10.md call 3).
- carried limit: express-map C98 — option keys and middleware registrations (slice-10.md calls 1, 3, 5; Limits 3, 5). Cookie attributes (`httpOnly: false`), `RouterOptions` (`caseSensitive`, `strict`) and the `headers` of `sendFile` and `download` are options-literal keys, which no JS generator form reaches (Known limits JavaScript (c)); they are read only at the call that takes them. The `express.json`, `urlencoded` and `static` points are registrations in the function that sets up the app, never in a handler, so `source ∩ sink` never joins them and `sink − sanitizer` lists each one. The urlencoded label does not see `extended`. The `express.static` label does not tell express4's dot-directory exposure from express5's refusal: a probe on 4.21.2 (send 0.19.0, `dotfiles` unset) served `/s/.git/config` with 200 and refused `/s/.env`, while 5.2.1 refused both; only the note says so. Neither corpus calls `express.static`.
- carried limit: express-map C97 — entrypoints mark registrations, not handlers: no entrypoint point lands in a handler's function, so a function-level join of entrypoint with source, sink or guard finds nothing for Express (`source ∩ sink` is unaffected). `use` is an entrypoint, departing from D22. The handler types and `NextFunction` are excluded because the generator has no signature form. `Application.get`'s settings reads and `set`'s non-security settings are points (slice-9.md calls 1–3, 7; Limits 2, 5).
- carried limit: express-map C96 — the response's labels do not see the body: `send` is html-render whatever its argument and `json` is excluded whatever Content-Type the program set; a write by another stream (`stream.pipe(res)`, `pipeline(…, res)`) has `res` as an argument and gets no point (slice-8.md calls 1, 3; Limits 3, 4).
- carried limit: express-map C95 — the request's labels: `headers` and `event:data` keep their Node parents' second label, `source/network`, for the C9 credit (C92), though an Express request is never a client's response (slice-7.md call 1, Limits 6). 18 Request members have 0 oracle sites on both corpora and are checked by fixtures only (slice-7.md Limits 5).
- carried limit: express-map C38 — a write to a source property is an oracle site no rule matches: `req.url = …` and `req.originalUrl = req.url` stay misses, and 4 of the 65 C9 rows are such writes, so the C9 overlay stops at 61/65 and C9 claimed map-alone at 19/21 (feasibility-1.md, slice-7.md Limits 3).
- carried limit: express-map C55 — declaration merging moves the oracle's id. A middleware's typings (cookie-parser's global `Express.Request.cookies`) or a project alias that redeclares a member (`$RequestExtend`'s `query`) make right-in-meaning points count as over-matches: verdaccio `stage.ts:220` (twice) and `:221`, growthbook `cookie.ts:43` and `:51` (slice-4.md Limits 1, slice-7.md Limits 2).
- carried limit: express-map C19 — with the overlay, one request or response use can carry two points, the Express map's (`express.Request.headers`) and the Node overlay's (`http.IncomingMessage.headers`); `--by-origin` counts such a function `mixed`, and recall scores each map apart. The one-to-one credit is checked on fixtures, and the C9 line's Node half follows the hierarchy rule, not the Node map's name groups (slice-4.md Limits 3, 4, 7).
- carried limit: express-map C5 — what the corpora measure. Most Express labels have 0 oracle sites on both corpora and are checked by the generated fixtures only: 18 Request members, 15 of slice 8's 21 new Response rules (all its sink labels: `download`, `jsonp`, `location`, `render`, `sendfile`, `write`), 51 of slice 9's 57 new rules, and `express.static` (slice-7.md Limits 5, slice-8.md Limits 2, slice-9.md Limits 3, slice-10.md Limits 2). Neither corpus has a lint-suppression marker in scope, so the floor is 0/0 on both.
- carried limit: express-map C1 — Express's middleware packages are outside the surface: growthbook calls the body-parser package directly (11 `bodyParser.*` calls in `packages/back-end/src`), so its body decoding has no deserialize point; `SendFileOptions` extends @types/send's `SendOptions`, also outside (slice-10.md call 1, Counts). Each middleware package is a later map.
- carried limit: express-map C2 — the Express 4 sources read are 4.21.2 (growthbook's locked copy), while the surface's 4.x typings are 4.17.25/4.19.9 and its supplement reads 4.22.3; 4.22.3's `request.js`, `response.js`, `application.js` and `lib/express.js` were not opened by the classification slices (the supplement was read from 4.22.3's `lib/express.js` and `lib/application.js`, whose sha256 `build/surface_express.py` pins in `SOURCES`), so the 17 removed names' classification rests on 4.21.2's file and the supplement's header (slices 7–10 Limits).
- carried limit: express-map C44 — growthbook's engine warnings: `Mixpanel.ts` parses partially and `AnalyticsExplorationModel.ts` is not scanned, so its sites cannot get map points (slice-5.md Limits 8). growthbook's resolved oracle took 14.53 s and 3.42 GB max RSS (slice-5.md Limits 4).
- carried limit: express-map C26 — the Node map's growthbook line (60.5% (1,319/2,179) map alone, 64.2% (1,399/2,179) +overlay) is reported, not compared, and was not investigated; its largest misses are `globalThis.String`, `Number` and `RegExp.test` (slice-5.md Limits 9).
- carried limit: express-map C20 — the cross-check's binding by arity cannot see a handler passed by name or defined outside the pattern, destructured parameters, parameter lists with `...`, handlers of 1 or of 5 or more parameters, or class and object methods; bindings and regex values are rule-wide; literal roots other than `express` are not read; `$REQ.on('…')` is read as the listener method, not the event id. The 0 is over these readings (slice-11.md Limits 1–5, 7).
- carried limit: express-map C102 — the cross-check's hardening limits, accepted by the user: a rule id is printed raw in the 64 KB rule-text error (a hostile rules blob can put ESC, BEL or a forged line on stderr); trees are not re-hashed; js-map's `NAMED_REQUIRE` is quadratic, bounded at about 20 minutes under `MAX_TOTAL`; `GIT_CONFIG_NOSYSTEM` has no test; and the two NITs of security round 3 (slice-11.md Limits 6).
- carried limit: express-map C4 — places worth a security look found by the reads (C4 (3)), none claimed as a defect and none followed up: five observations in six functions (Reads), each withheld pending disclosure to its project. The express4 static dotfile exposure is C98's.
- carried limit: express-map C91 — the time watch, closed in slice 12 on the measured value, for the user's confirmation (Watches; Judgement call 1): growthbook's scan took 2,040.0 s in the witness of record and 2,886.2 s in this file's own run, against its own 3,600 s limit, after 1,986.4, 2,028.5, 1,991.4 and 2,872.6 s in slices 7–10, at a peak RSS of 19 GB (slice-5.md Limits 2; `--mem-mb` is not enforced on macOS, and 8 GB would not fit under Linux's RLIMIT_AS). Identical rules gave 1,991.4 / 2,872.6 / 2,886.2 / 2,040.0 s; end-of-run load did not explain slice 10's jump (slice-10.md), and the witness's lower time coincides with a lower load (5.04/8.47/10.63); a cause is not measured. `rules/javascript-ext-express/` is 128 rules, 436,676 lines and 15,921,397 bytes. The lever is a cost fix to `build/lang/javascript.py`'s Express forms, red first (C76), not ordered.

## The docs written

- **docs/BASELINES.md**, new section "Express — the framework map, Phase 8 baseline (2026-11-11)": the surface counts (`coverage.py`), the rule, entry, exclusion and fixture counts (`grep -c '^- id: '`, `wc -l`/`wc -c`, PyYAML over `entries` and `exclusions`, `find tests/javascript-ext-express`), the corpora with their pins and majors from `corpus.yaml`, both bars, total map alone, precision, points, shapes, the floor, `source-sink` and the scan times from this slice's regress, the 65 C9 rows, why total map alone is low, the run, recall after each slice (each slice's `- recall:` and `- c9:` lines), what the corpora cannot confirm, the reads, and the cross-check's 0 (slice-11.md).
- **docs/DECISIONS.md**, D27 "The Express framework map", in D26's form: the bar (C4, C9, C29, C43), scope (C1, C2, C8), its own map (C11, C45, C72), the surface (C3, C10, C13, C19, C25, C28, C46, C53, C62, C64, C67), the oracle (C6, C14, C15, C16, C24, C30, C34, C37, C39, C48, C54, C55, C56, C63), the two bars and the claimed shapes with the measured ceilings (C23, C29, C30, C33, C35, C37, C42, C43), cross-map credit (C10, C19, C36, C41, C51, C66), the corpora (C5, C12, C44, C91), feasibility (C27, C66, C71, C92), classification with every confirmation (C70, C75, C95–C98) and the four departures from the Go precedent, the cross-check (C7, C20, C47, C60, C102), the measured result, and what was rejected (C3 b, C7 b, C10 b, C11 B, C12, C13 a, C23 a, C4 as first written, C91's alternatives).
- **docs/TOOLING.md**: `grep -c` of `surface_express.py`, `recall.py --c9`, `compose.py source-sink --by-origin` and `feasibility-express` prints 4, 1, 2 and 3. Each was found in the code first: `build/surface_express.py` (its header), `make surface-express` (Makefile L228), `recall.py`'s `--c9` (`sys.argv`, L345; `c9_line`, L313; the row checks, L538–L553), `compose.py`'s `--by-origin` (`argparse`, L231; refused with `--json`, L235), and the `feasibility-express` target (Makefile L560). The `make regress-javascript` row now names three corpora, the per-map lists, the Express lines and `--by-origin`.
- **CLAUDE.md**: the opening line says Phases 1–8; Current state gains "Phase 8 done for Express"; the repo layout gains the Express map, `build/surface_express.py`, the supplement and surface, the Express coverage files, `tests/javascript/oracle/express/`, `recall.py --c9`, `compose.py --by-origin`, `paths/growthbook.json`, the two Makefile targets, growthbook in `corpus.yaml`'s JS list, and `docs/plans/express-map/`; "Next" says PHP is chosen (C100, C101), item 5 (a) is updated and item 6 (Express follow-ups) is new; Known limits gains the Express block (a)–(j), and the facet-drift line and JavaScript (i) mention Phase 8. Block (7)'s loop prints at least 1 for each of the carried rows. Nothing still true was removed.

## Deviations

1. **The regress ran before `make generate && make check`**, as in slices 7–10: the bars and the stop line decide whether the slice goes on, and the reads were written while the CI contract ran. Neither run reads the other's outputs, and the map did not change in between; block (6)'s `make generate` changed no file (the hashes before and after it are equal).
2. **Witness outputs.** The `tee` files the plan names under `/tmp` went to `scan-results/express-map/` with an `s12-` prefix where the run was detached (`s12-regress.txt`, `s12-check.txt`), and the regress directory was copied to `scan-results/express-map/regress-12/` before the `--js-only` snapshot overwrote `scan-results/js-map/regress/` (as slices 9 and 10). The reads check and the C76 block ran on that copy.
3. **The slowest-pair loop also prints each pair's file**, as in slices 9 and 10, so the slowest pair is named.

## TDD

No code changed: this slice measures, reads and writes docs. There is no red to observe, so no `tdd-slice-12.md` was written and no `tdd:` line exists.

## Limits

1. **Read lines are carried where nothing moved.** Each of the 45 verdicts is the classification slices' reading, carried because the function's points are unchanged (`cmp` of the sorted point lists of `regress-10` and `regress-12`). In this slice every point's source line was printed and read at the pin (291 distinct lines), and these functions were opened again in full: `dotfilesMiddleware`, `render-web.ts:32`, `readme.ts:62`, and the functions whose findings are withheld pending disclosure, with the code they call. The others were read at their point lines only.
2. **Two loaded runs.** The times are the witness of record's, with this file's own runs for the record, both on a shared machine: load averages right after the regress were 5.04/8.47/10.63 and 8.39/13.69/18.57, and growthbook's scan took 2,040.0 and 2,886.2 s. No load was recorded during either scan, and no quiet-machine figure exists (CLAUDE.md Known limits Express (j)).
3. **The cross-check was re-cited, not re-run.** Its inputs (the map, the surface, the pinned rules) are unchanged since slice 11's witness of record (`witness-11d.log`); crosscheck-names.md's 28 dispositions were not re-read.
4. **The bars rest on few ids** (Carried limits, C5). In the +overlay recall listings (`regress-12/<corpus>/javascript-ext-express.recall-overlay.txt`), 33 rows have an oracle site on verdaccio and 32 on growthbook. On growthbook, `Request.body`, `params` and `query` hold 2,182 of the 3,059 sites (71.3%: 986, 842 and 354). On verdaccio the largest rows are `Request.params` (31), `IRouter.use` (24), `IRouter.get` (22), `Application.use` (21), `Request.url` (20) and `Request.body` (19). Most sink labels have 0 sites on both corpora.

## Reviews


- Direct witness of record (main agent): `scan-results/express-map/witness-12.log` (script `witness-12.sh`: the shared header; the Slice 12 block with `uptime` right after the regress (C98), the C76 block with W=2 and the recall watch, and the reads check spliced in at its placeholders; then the rule-test slowest pair and the `--js-only` diff). Every step exit=0 (`witness-exit=0` is the closing `uptime`'s status), 11,203 s, on 2026-11-11 from 03:06 to 06:13 local. Its values are those in "Witness results" and the `- time:` line. Its 66 recall, precision, points, floor and source-sink lines equal Engineering's own run, line for line; only the times and loads differ (growthbook's scan 2,040.0 s against 2,886.2 s).
- code-review round 1: VERDICT FIX. Over 40 numbers spot-checked against the logs, all matching. The TOOLING entries were checked against the Makefile, recall.py, compose.py, jsdeps.py, corpus.py and surface_express.py; every flag exists as described. The carried reads were justified by identical sorted `poi.jsonl` hashes between regress-10 and regress-12. Findings, all fixed in the fix round:
  - (MAJOR 1) BASELINES said a site can carry more than one shape tag; shapes count every Express-receiver site, one tag each (C56).
  - (MAJOR 2) Engineering's own-run times stood as final in the watch lines, Judgement call 1, carried limit C91, CLAUDE.md and BASELINES, and CLAUDE.md stated the watch closure as settled before the user's answer. The witness of record's values are now used everywhere, with the own run kept "for the record", and CLAUDE.md states the closure as pending the user's confirmation.
  - (MINOR) Load readings taken during the run had no artifact; they were dropped. "Five functions" listed six. "The time follows load" asserted a cause that slice-10.md measured against.
  - NITs: two wording slips in withheld observations, a wrong Known-limits citation, a duplicate `compose.py`, the `callback=` wording, a bare "(C1)", a double blank line, and the 4.22.3 wording.
- code-review round 2: VERDICT SHIP. Every round-1 finding fixed; the witness values confirmed at their log lines; the witness greps still exact (checked with a word-boundary match for the carried rows). Two NITs, fixed by the main agent: the measurement behind a withheld observation now records its one-liner and run date (reproduced); "`surface_express.py` pins and reads 4.22.3" now says the supplement was read from 4.22.3's `lib/express.js` and `lib/application.js`, whose sha256 the script pins.
- qa round 1: VERDICT VERIFIED. The witness script is the plan's Slice 12 block plus the agreed splices only (0 plan lines missing). Every check printed its expected value at its log line. QA re-ran the doc and S checks under bash on the post-fix bytes: bars 2/2/2, C76 6/1/1 with time-watch=0, recall-watch=0, skip 0, floor 6 and 4, C9 1/1, reads 45 needed and 0 missing (re-derived from regress-12 too), seeds 0, open watches 0, docs 1/1/4/1/2/3, Phase 8 2, carried 19 each cited. It checked over 30 numbers in the four docs and found nothing still-true removed from CLAUDE.md; ../opengrep is untouched. Two optional slips, fixed by the main agent: the trend sentence said "identical rules from slice 9 on" over values from slices 7–12, and CLAUDE.md now says "closed in slice 12 on the measured value, pending the user's confirmation (judgement call 1)".
