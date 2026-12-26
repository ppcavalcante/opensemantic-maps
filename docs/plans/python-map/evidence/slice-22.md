# Slice 22: complete

Branch `python-map`, base `f9afd74` (the slice 21 presentation commit).

The slice has two parts:
1. The C48 precision-floor reductions, done by `sf-implement`.
2. The docs, done by `sf-implement`. README.md was added to the slice by the user's instruction and is recorded as a deviation in `00-status.md`.

## Part 1: the C48 floor (T32) and the C54 carries

**Measured before the change.** The measurement ran `tools/recall.py maps/python.yaml scan-results/<c>.oracle.tsv scan-results/<c>.poi.jsonl --scan scan-results/<c>.json` on slice 21's regress output, saved at `scan-results/slice22/before/`. Precision is found / (found + extra) for each entry. 74 entries carry `via: import`, and 5 per corpus have at least 10 points. Two were below 90%, and they are exactly the two carried by name since slice 13:

| entry | via before | pip found / extra | borg found / extra |
|---|---|---|---|
| `io.BufferedIOBase.read` | ctor, typed, import | 4 / 8 (33.3%) | 13 / 35 (27.1%) |
| `logging.Logger.info` | import | (54 / 1, 98.2%) | 16 / 10 (61.5%) |

**Change (C48).** Both entries are now `via: [ctor, typed]`. These are the only two changed lines in `maps/python.yaml`; role, facet and note are unchanged (C67).

**Hand fixtures (C54).** The generated fixtures needed no change, but three hand fixtures had lines that fired only through the `import` branch. The fixture header comments were updated to match.

| fixture | line | change |
|---|---|---|
| `tests/python/poi-source.py` | L46, `x.read()` in `base_override(x: http.client.HTTPResponse)`; L60, `q.read()` in `untyped(q)` | `io-BufferedIOBase-read` removed from the annotation. L46's typed shape does not reach the base, because `HTTPResponse` overrides `read` (C75). |
| `tests/python/poi-source.guard.py` | L14, `x.read()` | the annotation is removed, so the line now asserts that nothing fires there |
| `tests/python/poi-sink.prefix.py` | L9, `lg.info(m)` | the annotation is removed, so the line now asserts that nothing fires there |

The C59 guard cases stay tested. The two guard-only files had lost their only positive line, and the engine then reports "No unit tests found", which `test-rules.sh` counts as a failure. Each file gained one positive line that goes through a `via: import` entry that is still in place:
- `poi-source.guard.py` has a new `f2` whose `x.readlines()` fires `io-IOBase-readlines` and `typing-IO-readlines` through `http.client` only;
- `poi-sink.prefix.py` has a new `g2` whose `lg.critical(m)` fires `logging-Logger-critical` through `import logging.handlers` only.

The T8 unit tests in `tests/tools/test_lang_python.py` build their own items and pass unchanged. Their comments at L293–303 still describe these two entries with their old `via`, and `04-slices.md` C59 still names them. Both are approved or earlier text, left as they are and recorded here.

tdd lines (sf-implement):
```
tdd: poi-source.py base_override/untyped lose io.BufferedIOBase.read — red: "✖ poi-python-source-file-read--io-BufferedIOBase-read  missed lines: [47, 61], incorrect lines: []" (make check, 6/7) — green: opengrep scan --test --config rules/python/poi-source.yaml tests/python/poi-source.py passed (7/7)
tdd: poi-source.guard.py untyped x.read() under only http.client is no point; guard kept via readlines — red: "✖ poi-python-source-file-read--io-BufferedIOBase-read  missed lines: [14], incorrect lines: []" (make check, 0/1) — green: opengrep scan --test --config rules/python/poi-source.yaml tests/python/poi-source.guard.py passed (2/2)
tdd: poi-sink.prefix.py lg.info(m) under only logging.handlers is no point; prefix rule kept via critical — red: "✖ poi-python-sink-log-write--logging-Logger-info  missed lines: [9], incorrect lines: []" (make check, 0/1) — green: opengrep scan --test --config rules/python/poi-sink.yaml tests/python/poi-sink.prefix.py passed (1/1)
```
The two new positive lines passed on their first run, so no red was observed for them.

**Recall lost (C48 requires it to be reported).**

| entry | pip found | borg found | borg extra |
|---|---|---|---|
| `io.BufferedIOBase.read` | 4 → 4 | 13 → 12 | 35 → 4 |
| `logging.Logger.info` | 54 → 54 | 16 → 12 | 10 → 0 |
| TOTAL | 1236 → 1236 (92.3%, unchanged) | 1273 → 1268 (93.7% → 93.4%) | |

pip's `io.BufferedIOBase.read` extras went from 8 to 5. It has 9 points in total, which is under the 10-point threshold, and it is no longer a `via: import` entry.

## Witness (main agent)

```
T28 unreviewed                              -> 0   (build/coverage.py --list unreviewed | wc -l; coverage summary unreviewed 0, 642/642 packages)
make check                                  -> exit 0; Ran 183 tests / OK (skipped=92); passed=70 failed=0 no-fixture=0
make oracle-test (sf-implement's run)       -> Ran 148 tests / OK (skipped=4)
make regress                                -> exit 0
  T29 pip   1339 findings, 0 errors; recall 92.3% (1236/1339); points 1357, over-match 92 -> precision 93.2%
  T29 borg  1414 findings, 0 errors; recall 93.4% (1268/1358); points 1420, over-match 123 -> precision 91.3%
  Go corpora: exit 0, no Go-visible file changed
T32 (per-entry recall.py, via: import entries with >= 10 points)
  pip   re.Pattern.search 90.9%, builtins.str.format 100%, logging.Logger.critical 100%  -> 0 below 90%
  borg  builtins.str.format 100%, BaseHTTPRequestHandler.send_header 100%, .send_error 100% -> 0 below 90%
oracle.tsv before/after                     -> pip and borg identical (cmp)
points before/after (slice 21's poi.jsonl at scan-results/slice22/before/)
  pip  -3 (all io.BufferedIOBase.read), +0
  borg -48 (32 io.BufferedIOBase.read, 16 logging.Logger.info), +2 (below)
source-sink                                 -> pip 18, borg 34 functions; the function sets are identical before and after (borg's detail lines lose Logger.info points)
scan time (SCAN_FILES=… /usr/bin/time -p tools/scan.sh corpus/<c> rules/python)
  pip   real  85.67 s (4.8% of SCAN_SECONDS 1800)    user 503.05 s   load 47–60
  borg  real 181.04 s (10.1% of SCAN_SECONDS 1800)   user 778.67 s   load 57–60
```

**New points read by hand (borg +2): both correct.** `src/borg/archiver/__init__.py:172`, `logging.getLogger("borg.output.list").info("%1s %s", status, remove_surrogates(path))`, and `:503`, `logging.getLogger("borg.output.show-version").info(...)`. The oracle has `logging.Logger.info` on both lines. The receiver is the `getLogger(...)` return value, which the `ctor` shape now reaches and the old `import`-only shape did not.

**Scan cost.** User CPU fell (pip 658 → 503 s, borg 851 → 779 s) with the same rules less two import branches, at a higher load (47–60) than slice 21 (17–31). The per-rule cost on a quiet machine was **not measured**: load on this shared machine stayed between 17 and 205 at the recorded scans of slices 15–22 and was never quiet. The docs record this as open. Across slices 12–22 the highest wall time was 423 s (23.5% of `SCAN_SECONDS`, slice 19, at load 50–150).

## Part 2: docs

`sf-implement` updated six files. `git diff --stat` for them: 374 insertions and 42 deletions. The Slice 22 interfaces list four docs; README.md and TOOLING.md are the recorded deviation (user instruction, 2026-09-26).

- **`docs/DECISIONS.md`: new D24, "The Python map".** It has seven parts: surface, oracle, shapes, classification, corpora, what was measured, and the rejected alternatives (rule chunking, per C72, and taint). Each part cites its C-rows.
- **`docs/BASELINES.md`: new section "The Python stdlib map — Phase 5 baseline (2026-09-26)".** It covers:
  - the surface table, and the rules and bytes;
  - the pip and borg measure table with the TOTAL line's counted categories;
  - scan wall time and user CPU with load;
  - the C48 reductions and the recall lost;
  - what the corpora cannot confirm;
  - the hand-read table (slices 13, 17, 18, 21, 22).
- **`docs/ENGINE-NOTES.md`: new §9a, "Python pattern shapes, measured".** It has probe-3's shape table and anchoring, probe-5's two-way import limit and `--timeout 0`, and C75/C76 with the rebind limit. §10 was not edited: its "rule count does not limit scan time" was measured for Go, and §9a records the Python difference.
- **`CLAUDE.md`:**
  - the repo layout lists the Python files;
  - `--timeout 0` is noted for Python scans;
  - the `gosec_recall.py` references now point to `tools/floor.py`;
  - "Current state" says Phases 1–5 are done and gives the Python figures;
  - "Next" option 1 becomes the Python follow-ups: a third corpus, framework maps, the Gate 3 shape fixes, and the comparison with the bundled Python rules, which was never done;
  - "Known limits" gains Python items (a)–(h), each citing its evidence file.
- **`README.md`:**
  - the pipeline diagram now shows `<lang>`;
  - the Status table gains the Python row, with 4,204 rules in total;
  - a new pip/borg recall table, measured against the mypy oracle;
  - the "In progress" note is replaced;
  - a Python quick start in `SCAN_FILES` mode, which sf-implement ran on a one-file temporary repo;
  - `make oracle-venv` is added;
  - the lint-suppression floor is now `floor.py`;
  - the layout lines are updated.
- **`docs/TOOLING.md`** was stale:
  - the Makefile table now covers the Python regress loop, `oracle-venv`, `oracle-test` and `surface-python`;
  - `fetch-corpus.sh` is now documented as the wrapper around `corpus.py`;
  - a new section for `tools/limit.py`;
  - the floor example uses the Makefile's `# nosec` marker;
  - the claim that a `gosec_recall.py` shim exists is removed, because slice 12 deleted it.

**Main-agent check of the docs.** I spot-checked the README and CLAUDE.md changes against their sources.
- The rule total, 4,204, matches `grep -c '^- id:' rules/*/*.yaml`.
- The `--timeout 0` claim for `SCAN_FILES` mode matches `tools/scan.sh` L30–42.
- One error was corrected: README, CLAUDE.md and (after sf-verification's first round) BASELINES said "26 removed modules", but the surface marks 28 top-level modules with `removed=`. That is the 26 the plan names, plus `binhex` and the private `_msi`, with `removed=` values 3.11, 3.12 and 3.13. All three now say 28, and D24 notes that the built surface goes beyond the bar's "26 modules removed in 3.12–3.13".
- `grep -rn gosec_recall CLAUDE.md README.md` prints only "formerly" mentions.
- `make check` exits 0.

**sf-implement flagged these and left them alone:**
- README's tagline and CLAUDE.md's end-state text say a map comes back "in seconds". The Python scans of pip and borg take 85–181 s of wall time. Go's scans do take seconds.
- BASELINES' Phase 2 table still names `tools/gosec_recall.py`, because it records how that measurement was taken at the time.
- Sources disagreed in two places. The f-string phantom counts are 875/1,135 in `00-status.md` and 876/1,136 removed in slice-6; slice-6's figures are used. Slice 8 says rules must be chunked, and C72 later rejects chunking; the later decision is used.

## Review (sf-verification)

**Round 1: FAILED on one number.** Five of the six promises held:
- T28: 0 unreviewed.
- T29: pip 92.3% and borg 93.4%. Its own `recall.py` rerun was byte-identical to the main agent's files.
- T32 and C48: recomputed. 72 `import` entries remain, the lowest with ≥ 10 points is 90.9%, the recall lost matches, and the map diff is exactly the two `via` lines.
- The scan times.
- The scope of the changed files. A fresh `make check` exits 0.

Promise 4 (docs) failed. It traced 38 numbers in the new docs to their cited sources, and 37 matched. The exception was `docs/BASELINES.md` L296–297, "the 26 modules removed in 3.12 and 3.13", while the surface marks 28 (the same error corrected in README and CLAUDE.md). The main agent made these fixes:
- BASELINES now says 28, and names `binhex` and `_msi`.
- D24's bar line (which restates `01-product.md` C5's "26 modules removed in 3.12–3.13") gained a sentence: the built surface marks 28 modules, and all are classified.
- The load range "10–205" has no recorded source for its lower bound, so BASELINES and this file now say 17–205 at the recorded scans.

Non-blocking notes it made:
- C59 (`04-slices.md`) and the T8 comments in `tests/tools/test_lang_python.py` L293–303 still name the two reduced entries with their old `via`. The guard cases now run through `io.IOBase.readlines`, `typing.IO.readlines` and `logging.Logger.critical`. This is recorded above in Part 1, and the approved text is left unchanged.
- The surface holding `binhex` (3.11) and `_msi` goes beyond C5's "nothing removed before 3.12". It dates from the surface slice, and slice 21 classified both.

**Round 2: VERIFIED.** The five files not edited since round 1 still have their round-1 hashes, and the diff covers the same 15 tracked files. Its finding on promise 4:
- It grouped the surface ids by top-level module and found exactly 28 marked `removed=`: C5's 26, plus `binhex` and `_msi`. All 28 have 0 unreviewed.
- The recorded loads run from 17 (slice 21) to 205 (slice 18).
- The only "26" left about the surface is D24's line labelled "Bar:".

A fresh `make check` exited 0. It left one loose wording as a note: CLAUDE.md says "28 modules removed since 3.11", but for `tkinter` only the `tkinter.tix` submodule is removed. The count itself is correct.
