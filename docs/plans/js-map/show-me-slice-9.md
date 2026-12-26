# Slice 9: feasibility round 2. The verdict is STOP

## Delivered

Feasibility round 2 ran once on pm2 and verdaccio, with its inputs fixed before the run. It says **STOP**, on verdaccio's deciding ceiling alone. The other GO conditions of C99 (4) hold. As C99 (5) requires, slice 9 fixed nothing beyond the C105 bracket form. Two entry points are new: `jsmap.js builtins --tool <dir> --surface <surface>` and `feasibility-js.py --built-ins-only --surface S --out D`. No other signature changed.

```diff
  tools/oracle/javascript/jsmap.js               # + builtins mode: C102 in the TypeScript checker, tool program only
  docs/plans/js-map/evidence/feasibility-js.py   # + deciding ceiling, built-in-ids.txt, engine parse of every rule, constants 80/90.0
  build/lang/javascript.py                       # + _access: bracket access for names that are not identifiers (C105)
  tests/tools/test_jsmap.py, test_feasibility_javascript.py, test_lang_javascript.py   # T15f, T80, T81, T88, T89
+ docs/plans/js-map/evidence/feasibility-2.md    # Verdict: STOP; per-form tables; verdaccio's misses by class A-H
```

`make generate` moved 0 files under `rules/javascript/`, `tests/javascript/generated/` and `coverage/javascript-coverage.json` (mechanical: no mapped entry has a non-identifier name).

| | pm2 | verdaccio | GO needs (C99 (4)) |
|---|---|---|---|
| **deciding ceiling** | **96.55% (2354/2438)** | **81.50% (652/800)** | >= 90.0% on both |
| admitted ceiling | 79.86% (2907/3640) | 57.77% (1316/2278) | (printed only) |
| without built-ins | 96.55% (2354/2438) | 73.75% (663/899) | (printed only) |
| outside-surface ids | 0 | 0 | 0 on both |
| shape defects | 0 over all 24,288 rules (103 before C105) | | 0 |

Built-in ids: 2053, equal to the committed list. In slice 6, verdaccio was at 46.89% without built-ins (with the DOM lib), and at 67.06% in the main agent's diagnostic. Those figures used slice 6's predicate, so they compare only roughly.

**Why verdaccio misses 148 sites** (feasibility-2.md; each projection is arithmetic only, `(652 + n) / 800`):

| class | misses | cause | projected if fully reached |
|---|---|---|---|
| A. receiver with no producer in the file | 71 | C98 | 90.38% |
| D. pair dropped by the 80% rule, receiver not made in the file | 40 | C99 (3)(k), C104 | 86.50% |
| B. Node function via another file's export | 19 | C99 (3)(l) | 83.88% |
| C, E, F, H. alias of a call's result, `as`-typed receiver, unwritten read spellings, `typeof require` | 3 + 5 + 6 + 1 | new | 81.62-82.25% each |
| G. global qualifying a member with no surface id | 3 | C101 generator side | 81.88% |

Class A leads with `this.context.stderr.write(` (`packages/admin-cli/src/commands/storage/base.ts:29`; the main agent checked this line), followed by Express `req.headers`, `req.socket` and `AbortSignal` through parameters.

## Proof

| Promise | Executed witness | Observed |
|---|---|---|
| (0) generate and check (C105) | `make generate`; `make check` | exit 0, 0 files moved; exit 0, 4,212 s |
| (1) JS tests | `make js-test` | exit 0, 1,010 s, both runs OK, 0 failures. T89 red was `103 != 0`. |
| (2) one run, inputs fixed first | hash greps, `merge-base --is-ancestor`, `git diff` of the inputs, then `feasibility-js.py --corpora pm2 verdaccio …` | 1, 1, `hash-first=0`, 1, `inputs=0`, 0; exit 0, 215 s; list diff empty, 0 non-surface ids; greps 2 2 2 2 4 2 1; last line `STOP` |
| (3) the evidence | feasibility-2.md | `Verdict: STOP`, `run base: 682c04d…`, `script sha256: dbb3c86b…`; its deciding ceilings equal the run's |

Commits (all pushed): 9184319 (phase A), c8ce75a (C105), 5a64b37 (rework 1), 682c04d (hash commit), 10163e7 (feasibility-2.md). Code review: SHIP in two rounds. Round 1 raised 4 MINOR findings and 2 notes, all settled in 5a64b37.

## Limits

- Red-team (the row's other review) and QA have not run. Under C82, a STOP goes to you first, as it did in slice 6.
- A `$_` member gives `$X.$_`, which matches any member. `$X[0]` misses `m["0"]`.
- Under C102, `eval`, `Function` and `JSON.parse` count as built-ins and leave the deciding denominator. The 49 `event:` ids under `globalThis` never count as built-ins.
- The feasibility tests run on a reduced surface (deviation 3). The engine skips `.mts`; neither corpus has any.
- Open question (feasibility-2.md, class D): should C104's in-file forms reach a receiver from `await <imported producer>`? Example: `const stat = await lstat(pathFolder);` then `stat.isDirectory()`, `packages/loaders/src/plugin-async-loader.ts:15-16`. This run does not settle it.
- Render: not inspected.

## Next

Slice 9 stays [ ] and slice 10 (`make regress-javascript`) does not start. No code will be written until you choose.

## Recommendation

**I recommend A.**
- **A. Replan with a per-project overlay for JavaScript, following Go's precedent (D21, `build/overlay.py`).** The oracle's own type facts would give each project receiver-typed rules for receivers with no producer in the file. That covers class A (71 sites, 90.38% on its own), and possibly D and B. GO would then be judged on map plus overlay, with map-alone still printed, the way Go reports recall. *Cost:* a Gate 2/3-level replan, with C98 amended and a new design and slices. The 90.38% is arithmetic, not measured.
- **B. Change the bar.** Accept pm2's GO, record verdaccio's 81.50% as a stated limit, and continue to slice 10. This is the cheapest option, but the gap stays measured and open.
- **C. Run another generator round** on classes C, E, F and H (15 sites) plus D (40). Even if every one is reached, the projection is at most about 88.4%, so this is still STOP without A.
- **D. End js-map** at this measurement and record it.

Status: Gates 1-4 APPROVED (Gate 4 last on 2026-10-12, C105). Slices 1-8 [x]. Slice 9 [ ]: STOP measured at 682c04d. Slice 10 not started. Presentation setting: auto (Markdown).

Sources: 04-slices.md row 9, C82, C98, C99 (4)-(5), C102, C104, C105, Witness commands Slice 9; evidence/feasibility-2.md; evidence/slice-9.md (Engineering, Deviations, Limits, C105, Rework 1, Inputs fixed, Run); evidence/tdd-slice-9.md; /tmp/js-feasibility-2.txt; /tmp/w9a.out; /tmp/w9b.out; show-me-slice-6.md; 00-status.md.

Choose A, B, C or D after the slice 9 STOP, or what should change?
