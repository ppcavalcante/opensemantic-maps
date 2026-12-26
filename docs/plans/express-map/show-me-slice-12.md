# Slice 12: completion — the Express map is complete (Phase 8)

## Delivered

Every Express name is decided: **394 symbols, 126 mapped, 268 excluded, 0 unreviewed**, in 128 rules. Both bars hold on verdaccio and growthbook, and on the 65 C9 rows. Slice 12 changed no map, rule, tool or test. It measured, re-read the 45 `source-sink` functions and wrote the docs. No tool, build or test file changed, so no signature changed.

```diff
  maps/javascript-ext-express.yaml       not changed: 0 seed markers left to remove (slice 10 re-decided the last three)
  rules/ tests/ coverage/ (generated)    make generate changed no file (hashes equal before and after)
  docs/BASELINES.md                      + "Express — the framework map, Phase 8 baseline (2026-11-11)"
  docs/DECISIONS.md                      + D27 "The Express framework map": the bar, scope, surface, oracle, the 4 departures from Go, Rejected
  docs/TOOLING.md                        regress-javascript row (3 corpora, Express lines, --by-origin); + surface-express, feasibility-express; + "The Express map's tools"
  CLAUDE.md                              "Phases 1–8 done"; "Phase 8 done for Express"; repo layout; Next (PHP chosen; new item 6, Express follow-ups); Known limits Express (a)–(j)
  docs/plans/express-map/00-status.md    the slice 12 proof line
+ docs/plans/express-map/evidence/slice-12.md
```

| corpus | +overlay (deciding, bar 90.0%) | claimed map-alone (deciding, bar 90.0%) | total map alone (reported) |
|---|---|---|---|
| verdaccio (Express 5.2.1) | 261/268 97.4% | 185/187 98.9% | 185/268 69.0% |
| growthbook (Express 4.21.2) | 3025/3059 98.9% | 874/876 99.8% | 874/3059 28.6% |

`c9 overlay 61/65` (bar 59) and `c9 claimed-map 19/21` (90.5%, bar 90.0%, so no margin). The 4 rows no point reaches are `req.url = …` writes (C38). The floor is 0/0 on both corpora. Every value is slice 10's: on all three corpora, every sorted `poi.jsonl` has the same sha256 as slice 10's.

**Why total map alone is low.** The claimed shapes hold 187 of verdaccio's 268 sites and 876 of growthbook's 3,059. The rest are uses through a project's own alias of an Express type (`$RequestExtend`/`$ResponseExtend`) or a project wrapper (`AuthRequest`/`ApiRequest` handlers), which no pattern follows. The overlay reaches them (C29).

**Reads (45, none new).** The reads check needs verdaccio 5 and growthbook 40, and 0 are missing. Each function has exactly slice 10's points (`cmp`, 633 rows), and the corpora are at their pins. Each verdict was re-read at its point lines (291 distinct lines); the functions whose findings are withheld, among others, were opened again in full. None is claimed as a defect. The reads make five observations worth a security look, in six functions, none followed up (C4); each is withheld pending disclosure to its project.

## Proof

Witness of record: `scan-results/express-map/witness-12.log`, `witness-exit=0 seconds=11203`, 2026-11-11 03:06–06:13 CET.

| promise | witness | observed |
|---|---|---|
| C4 (1) every name decided | `coverage.py --list unreviewed` | exit=0, 0 ids |
| C4 (2) both bars, total map alone printed | `make regress-javascript` | exit=0; bars 2, 2; map TOTAL lines 2 |
| C9, the 65 rows | the two `c9` lines | 1, 1 |
| C4 (3) every new source-sink function read | reads check | 45 needed, 0 missing |
| C4 (4) cross-check | re-cited from slice 11 (C102) | `in-scope names the map cannot classify: 0` |
| no seed, no open watch | block (5) | 0, 0 |
| CI contract | `make generate && JS_REQUIRED=1 RULE_TEST_SECONDS=300 make check` | `Ran 686 tests in 4448.523s`, `OK (skipped=113)`, `passed=336 failed=0 no-fixture=0` |
| Node map unchanged | `--js-only` regress diff | empty, exit=0 |
| docs | block (7) | 1/1/4/1/2/3, Phase 8, 19 carried limits each cited |

The slice's own run, kept for the record, gives the same 66 recall, precision, points, floor and `source-sink` lines, line for line. Only the times and loads differ. No code changed, so there is no red and no `tdd:` line. Code review: FIX, then SHIP. QA: VERIFIED.

## Limits

**Judgement call 1 [!]: the `scan-growthbook` watch closes at 2,040.0 s, with no cost fix.** That is the witness of record's value: 56.7% of growthbook's own 3,600 s limit (C91), over the 1,800 s at which the watch opens. The slice's own run took 2,886.2 s (80.2%).

```
growthbook scan, s   slice 7   slice 8   slice 9   slice 10   slice 12 own run   slice 12 witness
                     1,986.4   2,028.5   1,991.4   2,872.6    2,886.2            2,040.0
                                         (rules identical from slice 9 on)
load after regress                                             8.39/13.69/18.57   5.04/8.47/10.63
```
- **Why close now.** The rule set is final, so no later slice of this plan can move the scan through the map.
- **The cause is not measured.** slice-10.md found that end-of-run load did not explain slice 10's jump. The witness's lower time coincides with a lower load. Peak RSS is 19 GB, and `--mem-mb` is not enforced on macOS.
- **What closing costs.** One run came within 713.8 s of the limit. A busier machine, a role that grows, or a change to the Express forms could pass 3,600 s with no watch open.
- **The lever.** A cost fix to `build/lang/javascript.py`'s Express forms, red first (C76), not ordered (C95–C98). It is carried as Known limits Express (j) and Next item 6 (a).
- **The alternative.** Keep the watch open into the next plan. This plan's witness refuses that (C76).

**The 19 carried limits**, by owning row:
- **Reach.** C29: the map alone reaches only the claimed shapes. C43: unclaimed receivers, e.g. `Pick<Request, …>`, 7 growthbook misses even with the overlay. C31: forms no generator writes, such as a two-call chain (growthbook's 2 claimed misses) and `next(err)`.
- **Labels and joins.**
  - C98: option keys get no point. The `json`/`urlencoded`/`static` points are registrations, never joined. `static` does not tell express4's dot-directory exposure from express5's refusal.
  - C97: entrypoints mark registrations, not handlers.
  - C96: `send` is html-render whatever its body, and `pipe(res)` gets no point.
  - C95: `headers` and `event:data` keep `source/network`.
- **Recall accounting.** C38: the `req.url` writes. C55: declaration merging gives over-matches. C19: one use can carry two points (`mixed`).
- **Not measurable on these corpora.** C5: most labels are fixture-only, and the floor is 0/0. C1: body-parser is outside the surface. C2: the 4.21.2 sources were read, not 4.22.3's. C44: `Mixpanel.ts` is partial and `AnalyticsExplorationModel.ts` is unscanned. C26: the Node growthbook line (60.5%/64.2%) is not investigated.
- **Cross-check.** C20: the 0 is over the arity bindings. C102: the hardening limits are accepted.
- **Reads and time.** C4: the five observations. C91: the watch (call 1).

Slice limits: the read verdicts are carried where no point moved; both runs were on a loaded machine; the cross-check was re-cited, not re-run; the bars rest on few ids (growthbook `Request.body`, `params` and `query` hold 2,182 of the 3,059 sites, 71.3%).

## Next

This is the plan's last slice. Your answer becomes a C-row first, as C102 recorded slice 11's. Then PHP opens as a new Software Factory plan (C100, C101). Its superglobal sources and global-function sinks match by name, its function surface is enumerable from stubs, and PHPStan can serve as the oracle. C# comes after it. The `express-map` branch is not merged to `main` (5de8131 is not an ancestor of `main`), and merging is a separate decision. Express follow-ups stay unordered in CLAUDE.md Next item 6: (a) the cost fix, (b) the options-literal, handler-signature and `RESERVED` forms, (c) a corpus for the fixture-only labels.

## Recommendation

Confirm. Every bar is met in the witness of record, and the own run matches it line for line. Nothing has moved since slice 10. The rule set is final, so keeping the watch open would wait on nothing this plan can change. The risk is recorded as Known limits Express (j), and its lever as Next item 6 (a). If you want the cost fix ordered before PHP, or the watch kept open, name it.

Status: slice 12 complete and committed at 5de8131 on branch express-map; the plan's last slice; branch not merged to main.
Sources: evidence/slice-12.md (Status, Files, Witness results, C4 and C9 measured, Recall, Floor, source-sink hits read, Watches, Judgement calls, Carried limits, The docs written, TDD, Limits, Reviews); git show 5de8131 (CLAUDE.md, docs/BASELINES.md, docs/DECISIONS.md D27, docs/TOOLING.md); 04-slices.md (row 12, C91, C98, C100, C101, C102); 00-status.md (slice 12 proof line); scan-results/express-map/witness-12.log
Do you confirm slice 12's judgement call 1 — closing the growthbook scan-time watch at 2,040.0 s with no cost fix — and accept the Express map as complete (reply "confirm"), or name what should change?
