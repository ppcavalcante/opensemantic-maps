# Slice 6: feasibility before any classification (the probe map, `make feasibility-express`, the class groups)

## Engineering

### What was built

- `docs/plans/express-map/evidence/probe-map.yaml` (new): the step-5 probe map (C27 (5), C66), 32 entries, 34 rules.
  - It holds the seed's 20 entries with the seed's labels. Their generated rule bodies are byte-identical to the seed's 21 rules (compared with `id` and `metadata` left out), so on those ids the probe must score what the regress scores. It does, on every row (Witness (1)).
  - It adds 12 ids that carry the most claimed-shape sites on the two corpora, so each claimed shape is measured where it is largest: `Response.status` (growthbook typed 1,175), `Response.json` (growthbook chain 1,158), `Response.set`, `Response.header`, `Request.get`, `Request.event:data` (the sixth C9 id), `IRouter.put`/`delete`/`patch`/`options`/`param`, and `express.Router` (growthbook module 55).
  - The 12 added labels are placeholders that give each id a rule. The file's header says so, and each note says `probe (C66): placeholder`. `Request.event:data` carries its Node parent's two labels (C19), and `validate.py` passes the file (0 errors).
  - It is never generated into `rules/`: `MAPS` is `maps/*.yaml`, so `make generate`, `validate` and `drift` do not see it.
- `Makefile`: the `feasibility-express` target, its four variables and `EX_FEAS_C9_PY`, appended after `regress-javascript`; nothing else in the file changed.
  - Inputs reused from `make regress-javascript`, per corpus of `EX_FEAS_CORPORA` (default: the Express map's list, `verdaccio growthbook`), under `JS_SCRATCH`: `oracle.tsv`, `files`, `anchors.tsv`, and `poi.jsonl`'s records of every rule whose id does not contain `javascript-ext-express` (the Node map and the Node overlay). Each must exist, and every `*.overlay.yaml` there must carry the TSV's sha256 in its `# tsv-sha256:` header, else exit 1. The oracle is not run again.
  - Steps: `validate.py` on the probe map; `generate.build` of the probe into `EX_FEAS_SCRATCH/rules/probe-map/` (rule ids `poi-probe-map-…`); per corpus, `corpus.py verify`, the probe overlay from the corpus's TSV (`overlay_javascript.py --base`), one scan of the probe rules and overlay over the regress's file list under the corpus's own scan limit (C91), `feed.py` with the regress's anchors, then the probe's records joined to the regress's Node records, and `recall.py` with the probe map, map-alone and +overlay (`--c9` on `EX_C9_CORPUS`).
  - Printed per corpus: `feasibility <c> claimed-shape share S/T (P%)`, the Express sites (own and inherited, the `shapes` line) whose oracle tag is claimed (`recall.CLAIMED`) over all of them, whatever the map; `feasibility <c> probe claimed map-alone F/C (P%)`, recall's `claimed map-alone` line; `feasibility <c> +overlay F/T (P%)`, recall's +overlay `TOTAL`. Then `feasibility c9 overlay F/65`, `feasibility c9 claimed-map F/C`, and one `feasibility c9 remaining <id> <file>:<line> shape=<tag>` per row the overlay misses (C78 (6)). Context lines (`== <c>`, the probe scan's findings and seconds, both `TOTAL` lines) start with no `feasibility`.
  - The remaining rows. `recall.py` prints only the C9 counts, and it is not in row 6's files. `EX_FEAS_C9_PY` runs `recall.main()` with `c9_line` wrapped: during the call, `one_to_one` is replaced by a spy, and the rows of its one pass left uncredited are the misses. No C9 logic is copied. The recipe exits 1 unless the printed rows number `rows − F` of recall's own `c9 overlay F/rows` line, and the wrapper exits 1 unless `c9_line` made exactly one pass.
  - Refusals: an empty `EX_FEAS_CORPORA`, an `EX_C9_CORPUS` outside it, a missing regress output, an overlay of another oracle run, and an empty share, claimed, `TOTAL` or C9 line each exit 1.
- `tests/tools/test_regress_javascript.py`: E48 (`FeasibilityExpress`). Two fixture Express corpora (`express: 5`, each with an `express` lock line) go through the real `make regress-javascript`, then the real `make feasibility-express` with the committed probe map. Corpus A is the C9 corpus: one file per path of the 65 rows, each row's member used at its row's line on a parameter typed with Express's own `Request`/`Response`. The four rows verdaccio's overlay misses are written as verdaccio writes them, `req.url = …`. Corpus B has one site per claimed shape it needs and one alias. The test compares the twelve `feasibility` lines with values worked from the text (the comment above the class).
- `docs/plans/express-map/evidence/class-groups.py` and `.tsv` (new, C70, C78 (7)): every Express surface id once, `<slice>\t<id>`, sorted by slice then id. 7 `express.Request` and its members (114); 8 `express.Response` and its members (96); 9 `Application`, `Express`, `Router`, `IRouter*`, `IRoute*` with their members, the handler types (`Handler`, `RequestHandler`, `ErrorRequestHandler`, `RequestParamHandler`), `express.Route` and `express.NextFunction` (114); 10 the rest (70). Two placements go beyond C78 (7)'s literal list (`express.Route` and `express.NextFunction` in 9); Deviation 4 gives them, and three ids left in 10 by the literal list that are flagged for confirmation.

### What was reused, and what was run again

- Reused from slice 5's `make regress-javascript`, unchanged since (HEAD 774c6cb changes no map, rule, oracle or surface after it):
  - growthbook's `scan-results/js-map/regress/growthbook/` (the C90 run, 2026-10-30 09:17–09:41 local);
  - verdaccio's directory as the slice 5 regress snapshot left it (2026-10-30 10:53 local, both maps).
  - From each: the oracle TSV, the file list, the anchors, and the Node map's and Node overlay's records. The oracle and the anchor lister were not run again, and the Node rules (17 MB) were not scanned again.
  - Every overlay in each directory carries its TSV's sha256, which the target checks.
- Run again: only the probe. Its rules (4,541,770 bytes, 34 rules) and its overlay, scanned over the regress's file list: 36.8 s on verdaccio, 365.0 s on growthbook.
- Cross-check of the reuse: on the 20 ids the probe shares with the seed, the probe's map-alone and +overlay rows equal slice 5's regress rows on both corpora, row by row (e.g. verdaccio `Response.send` 6/4, `Request.url` 20/16, `Request.params` 31/31; growthbook `Request.body` 986/19 and 986/981).

## Witness

04-slices.md "Slice 6:", under `unset NODE_OPTIONS; set -o pipefail; export LC_ALL=C`, `X=docs/plans/express-map/evidence`, `PY=.venv/bin/python`, `NODE_BIN=/opt/homebrew/Cellar/node/26.7.0/bin`.
- Steps (1), (4) and (5) ran detached, one at a time: (1) from `scan-results/express-map/long-6a.sh` (log `long-6a.log`), and (4) then (5) from `long-6b.sh` (log `long-6b.log`). Steps (2) and (3) ran in the foreground, with no test or scan running.
- `ls -d .git` printed `.git` before and after each of the three long runs, and before and after both E48 runs.

### (1) the feasibility report (2026-10-30 19:56:27Z to 20:03:15Z, 408.46 s)

```
make feasibility-express > feas-6.txt 2> feas-6.err; echo "exit=$?"        -> exit=0
for k in 'claimed-shape share' 'probe claimed map-alone' '\+overlay'; do grep -cE "^feasibility (verdaccio|growthbook) $k [0-9]+/[0-9]+ \([0-9.]+%\)$" /tmp/ex-feas.txt; done   -> 2, 2, 2
f=$(sed -nE 's#^feasibility c9 overlay ([0-9]+)/65$#\1#p' /tmp/ex-feas.txt); echo "$f"   -> 61
grep -cE '^feasibility c9 remaining [^ ]+ [^ ]+:[0-9]+ shape=[a-z-]+$' /tmp/ex-feas.txt   -> 4 (65 - 61)
```

- The twelve `feasibility` lines are quoted in feasibility-1.md. Load averages were 7.39 / 6.82 / 5.90 at the start and 14.56 / 15.37 / 10.58 at the end.
- After the run, `git status --porcelain -- maps rules tests/javascript-ext-express tests/javascript/generated coverage` printed 0 lines. The probe's rules are only under `scan-results/express-map/feasibility/rules/probe-map/`.

### (2) the verdict for the user (C71)

```
grep -cE '^verdict: (GO|STOP)$' $X/feasibility-1.md                        -> 1 (verdict: GO)
```

### (3) the class groups (C70, C78 (7))

```
$PY $X/class-groups.py > /tmp/ex-groups.tsv; cmp /tmp/ex-groups.tsv $G; echo "exit=$?"   -> exit=0
cut -f2 $G | sort | uniq -d | wc -l                                        -> 0
diff <(cut -f2 $G | sort) <(grep -v '^#' coverage/javascript-ext-express-api-surface.txt | cut -f1 | sort -u)   -> (nothing)
cut -f1 $G | sort -un | tr '\n' ' '                                        -> 7 8 9 10
```

Per slice: 7 has 114 ids, 8 has 96, 9 has 114 and 10 has 70, 394 in all.

### (4) the test run, R="E48" (2026-10-30 20:04:10Z to 20:57:23Z, 3,193 s)

```
make js-test > js-test-6.txt 2>&1; echo "exit=$?"                         -> exit=0: Ran 274 tests in 2781.332s OK; Ran 149 tests in 411.228s OK (skipped=1)
grep -cE '^(OK|OK \(skipped=[0-9]+\))$'                                   -> 2
grep -cE '^test_(JS_T|EX_E)[0-9]+[a-z]?_.* \.\.\. (skipped|FAIL|ERROR)'     -> 0
for r in E48; do grep -qE "^test_EX_${r}_.* \.\.\. ok$" … || echo "missing $r"; done   -> (nothing)
```

- Load averages were 8.03 / 13.39 / 10.14 at the start and 7.92 / 9.41 / 11.75 at the end. The one skip is `test_name_that_is_not_utf8_is_refused` (APFS), not an EX or JS row.
- The first module run has 274 tests, one more than slice 5's 273: E48.

### (5) the --js-only regress diff (2026-10-30 20:57:23Z to 21:05:30Z, 487 s)

```
bash $X/regress-snapshot.sh /tmp/ex-node-now.txt --js-only; echo "exit=$?"   -> exit=0
diff <(sed -n '/^== node map$/,$p' $X/regress-before.txt) /tmp/ex-node-now.txt   -> (nothing; diff exit 0)
```

- A copy of the output is `scan-results/express-map/node-now-6.txt` (18 lines), and `diff-6.txt` is empty. Load averages were 14.76 / 18.67 / 16.32 at the end.
- This snapshot rewrote `scan-results/js-map/regress/pm2/` and `verdaccio/` after step (1) had read them. They hold the same code's outputs.

## tdd lines

tdd: test_EX_E48_feasibility_prints_the_shares_the_probe_scores_and_the_c9_remaining_lines — red: AssertionError: 2 != 0 : make: *** No rule to make target `feasibility-express'.  Stop. — green: unset NODE_OPTIONS; .venv/bin/python -m unittest -v tests.tools.test_regress_javascript.FeasibilityExpress passed

- The red run took 24.8 s (`scan-results/express-map/e48-red-6.log`): the fixture `make regress-javascript` exited 0, and the test stopped at the missing target. The green run took 28.7 s (`e48-green-6.log`).
- The twelve expected lines were worked from the fixture text before the target existed (the comment above `FeasibilityExpress`), and the first green run printed them all.
- `class-groups.py` has no E-row. Its seam is the witness's byte comparison (step (3)).

## Deviations

1. **The C9 remaining rows come from a wrapper in the Makefile, not from `recall.py`.**
   - `recall.py` prints only `c9 overlay F/65`, and it is not in row 6's files.
   - `EX_FEAS_C9_PY` (a `define`, exported to the recipe) runs `recall.main()` with `c9_line` wrapped. It spies on the one `one_to_one` pass, whose uncredited rows are the misses, and copies none of the C9 logic.
   - Two guards hold it to recall's own count: the wrapper exits 1 unless `c9_line` made exactly one pass, and the recipe exits 1 unless the rows printed number `rows − F` of recall's `c9 overlay F/rows`.
   - A later tool slice could give `recall.py` a flag that prints the rows, and the wrapper would go.
2. **`feasibility-express` does not run the oracle.** It needs `make regress-javascript` first and refuses a missing output, or an overlay whose `tsv-sha256` is not the TSV's. "Reuse the scans and oracle TSVs the regress already makes" was the brief; 03's Makefile line ("runs recall over `evidence/probe-map.yaml` on both corpora and the C9 rows") does not say where the TSVs come from.
3. **The probe map is the seed plus 12 ids, not only "a few entries per claimed shape" (C66).**
   - The seed (C77) already holds a few per shape, and a probe equal to it would only repeat the regress.
   - The 12 added ids are the ones with the most claimed-shape sites, so each shape is measured where it is largest: 1,158 of growthbook's 1,188 `chain` sites are `Response.json`, and 1,175 of its 1,366 `typed` sites are `Response.status`. Their labels are placeholders, and the file says so.
   - The probe's rule ids are `poi-probe-map-…` (generate's stem rule, C45), so its records never mix with the seed's.
4. **`class-groups.tsv`: two placements beyond C78 (7)'s literal list, and three ids flagged.**
   - `express.Route` (the Route class, a supplement row added by C88 after C78 was written) is in 9, as the "route" of C70's app/router/route group.
   - `express.NextFunction`, the third parameter of every handler (C25's arity rows), is in 9 with the handler types.
   - `express.errorHandler` (lower case: a 3.x middleware function in the 4.x supplement) and the router internals `express.ILayer` (9 ids) and `express.RouterOptions` (4) are in 10, by the literal list.
   - These are judgement calls for you to confirm before slice 7: moving one moves it between the slices that decide it.
5. **The `verdict:` line holds the verdict alone.** The witness's regex `^verdict: (GO|STOP)$` ends the line at the word, so the reason is on the line under it, starting `Why:`.
6. **Context lines.** The target also prints `== <c>`, the probe scan's findings and seconds, the overlay and anchor counts, and recall's two `TOTAL` lines, which carry the total map-alone recall C29 asks to be reported. None of them starts with `feasibility`, so C78 (6)'s lines and the witness's counts are unchanged.
7. **Witness step (1) ran with stdout and stderr in two files** (`feas-6.txt`, `feas-6.err`) under `/usr/bin/time -l`, not `2>&1 | tee`. Its greps ran on their concatenation, `/tmp/ex-feas.txt`.

## Limits

1. The wrapper depends on two facts about `recall.c9_line`: that it makes one `one_to_one` pass, over the rows no Node point found, and that its found set is the direct finds plus that pass. Both guards above fail loudly if either changes. They do not prove that the rows printed are the right ones when the count happens to agree.
2. The regress's `poi.jsonl` is not hash-bound to its TSV. Only the overlays are (`# tsv-sha256:`). A `poi.jsonl` from another run beside a current TSV and overlays would pass the check. The regress writes all of them in one run.
3. The probe's 12 added labels are placeholders. The bars are computed over mapped ids, so the final map's numbers move with what slices 7–10 map (feasibility-1.md, Risks).
4. E48's corpus A uses one shape, `typed`. Corpus B adds `inline-route`, `chain`, `maker` and `alias`. `module`, `wrapper` and `destructured` are measured on the real corpora only.
5. The engine's syntax errors on growthbook's `Mixpanel.ts` (partial) and `AnalyticsExplorationModel.ts` (whole file) are slice 5's Limit 8, and they hold for the probe scan too.
6. The scan cost of a fully classified Express map is not measured. The probe's 34 rules took 365.0 s alone on growthbook at load averages 7–15, and the regress scan with the seed took 1,487.6 s of growthbook's 3,600 s (C91). C76's watch follows it from slice 7.
7. The run's max RSS (3,765,420,032 bytes, `/usr/bin/time -l` on make) is the largest single process's peak. A concurrent load is not separated out.
8. The reused regress records are checked for presence, not content (code review MINOR 1). A `poi.jsonl` holding no Node-map records for the C9 corpus (a regress run with another `JS_MAPS` or corpus list), a missing `javascript.overlay.yaml` on it, or an empty `probe.jsonl` is scored without refusal; the C9 overlay line would then read low, a pessimistic error.
9. E48 runs the positive path only (code review MINOR 2): none of the refusals listed under Engineering has a test, so one could break unseen.

## Reviews

- Direct witness (main agent): `scan-results/express-map/witness-6.log`, exit 0, 4,401 s. Every check printed its expected value:
  - (1) `make feasibility-express` exit 0, with the twelve `feasibility` lines identical to Engineering's run. The per-kind greps printed 2, 2 and 2; `c9 overlay` 61; 4 remaining lines (65 − 61). Probe scans: 86.1 s on verdaccio and 913.0 s on growthbook.
  - (2) 1 `verdict:` line.
  - (3) `class-groups.py`'s output is byte-identical to the `.tsv`, with 0 duplicates, no diff against the surface, and slices `7 8 9 10`.
  - (4) `make js-test`: 2 OK lines (274 tests; 149 tests, skipped=1), 0 skipped/FAIL/ERROR rows, E48 not missing.
  - (5) The `--js-only` regress diff printed nothing. `ls -d .git` printed `.git` before and after; `uptime` at the end read load averages of 9.65, 10.16 and 9.07.
- code-review round 1: VERDICT SHIP. No blocking or major finding.
  - The `EX_FEAS_C9_PY` wrapper is correct. The spy is scoped to the `c9_line` call and restored in `finally`.
  - The printed numbers match `feasibility/<c>/recall-*.txt`, and the 20 seed-id rows equal the regress rows on both corpora.
  - The probe writes only under `scan-results/express-map/feasibility/`, and its `poi-probe-map-` ids cannot mix with the seed's.
  - `class-groups.py` is deterministic. E48 passed when the reviewer ran it (45.6 s), and its expected values are worked out from the fixture text.
  - MINORs, carried:
    - (1) The reused regress records are checked for presence, not content (Limit 8).
    - (2) E48 runs no refusal case (Limit 9).
    - (3) The count of unnamed class-group ids was inconsistent. Fixed after the review: two placements go beyond C78 (7), and three ids are flagged.
  - Documentation notes, both fixed after the review:
    - feasibility-1.md now says 4 of the 5 verdaccio `req.url` writes stay misses, because `encode-pkg.ts:33` is credited through a read on the same line.
    - It also gives the provenance of the per-corpus output directories, which now hold the witness rerun.
- security: not assigned to slice 6 (C75).
- qa round 1 (sf-verification): VERDICT FAILED, on one line. feasibility-1.md's `Why:` line said C19 already requires the six inherited C9 ids to stay mapped with their Node labels. validate's C19 check (`build/validate.py:131-144`) skips an excluded entry and one with a `differs:` reason. Every number, bar claim, miss cause and witness check was verified. Fixed: lines 60 and 91 now say C19 ties the labels only while the ids stay mapped and carry no `differs:`, so slices 7 and 8 must keep them mapped. The Risks section's scan cost now also gives the witness rerun's 913.0 s.
- qa round 2 (sf-verification): VERDICT VERIFIED. The reworded lines match validate's code. The other seven files are unchanged since round 1 (sha256), and nothing changed under maps/, rules/, coverage/ or tests/*/generated/. Carried for the user: Deviation 4's class-group placements, to confirm before slice 7.
