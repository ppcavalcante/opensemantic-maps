# Red-team 4: Gate 4 slice plan, Python semantic map

Review kind: red-team
Verdict: NEEDS REVISION
Review: independent
Subject: slices docs/plans/python-map/04-slices.md=213f4cf4dd0aff027d9d402d3fee9de643b7c68574a6ef77f535f8367ac2486f; docs/plans/python-map/01-product.md=5090717911ed976272caa85b4c70cfccbbc7f1232223a945cf203ea3e81c4612; docs/plans/python-map/02-architecture.md=4b2a2462104f03b2d43c0bb8c6d189ce6297c325c75ed31d8eb52fef135ab097; docs/plans/python-map/03-program-design.md=a3e70c09d945fd1c679ea24acd01e52c57c08567d5467292ed3314d8a65e09fb

Bottom line: The plan is for building a Python map whose recall can be trusted, and it puts the C20 stop before any change Go can see. I checked two things here: slices 1–5 do not need `common.py` or `lang/python`, and `make regress` does not read `corpus.yaml`. But the stop gate at slice 5 measures less than the approved design asked for. Two uncertainties go unmeasured until after the classification work: whether the alias and constructor shapes (T7) work, and how precise the `import` shape is on real code. Also, the Gate 1 bar has no check that can fail until slice 15, which is the largest slice. None of this needs a gate reopened. Each fix is a change to a slice row.

Findings:

1. **MAJOR · Risk order · T7 runs after the stop gate, but the design puts it in the feasibility slice**
   - **Location:** Slice 7, Direct witness column (T6, T7, T8). Slice 5 interfaces, "Uses" (hand probes "for the `import` shape").
   - **Evidence (from reading the documents):**
     - The design's T7 row (03 L429) says the hand fixture runs "in the C20 feasibility slice".
     - red-team-3 finding 1, the fix adopted as C43, required the same.
     - Slice 5 probes only the `import` shape.
     - The `ctor`+`typed` ceiling counts the `construct` and `local-ctor` rows (03 L281–L285) as reachable. That assumes the C43 aliases (`open`, `os.path.join`, `asyncio.run`) and the C44 constructor paths (`open(p, "rb").read()`, `conn.cursor().execute(q)`) match on the engine.
     - None of those lines has been run against Opengrep. The red-team-3 probes showed only that the single-spelling rules miss them.
   - **Failure scenario:**
     - Slice 5 reports GO on a ceiling that assumes those rows are reached.
     - Slice 7 then finds that a C44 method-constructor branch or an alias `pattern-either` does not match.
     - By then slice 6 has already changed the Go shared layer.
   - **Smallest fix:**
     - Add T7's lines, with hand-written rules, to `feasibility-probes/` in slice 5, and have `feasibility-1.md` record match or no-match for each line.
     - Any line that does not match removes its receiver form from the `ctor`+`typed` ceiling.
     - Slice 7 re-runs T7 against the generated rules.

2. **MAJOR · Risk order / Hard bar · The C48 precision floor is first measured on real corpora at slice 15**
   - **Location:** Slice 5, Outcome and Direct witness ("C48 floor met on fixtures"). Slice 15, Acceptance (T32).
   - **Evidence:**
     - C48 defines the floor as recall.py's per-entry over-match on a corpus (03 L26). Slice 5 checks it only on hand-written fixtures, where precision depends on which decoys the author chose to write.
     - At slice 5 no map exists. So "entries that clear the floor" has no defined set, and neither does the ceiling's denominator. T29's recall counts only the sites of mapped entries.
     - probe-3 (L23) measured that `self.x.m()` and untyped parameters are reached only by the `import` shape. These are exactly the rows the design lists as its least-confident decision #1.
   - **Failure scenario (assumed, because the share of `import`-only sites is not yet measured):**
     - GO passes on fixture precision.
     - Slice 15 then cuts entries that fall below the floor on pip or borg back to `ctor`+`typed`, and recall drops below 90%.
     - That happens after about 17,700 classifications, the outcome CLAUDE.md Strategy step 5 exists to prevent.
   - **Smallest fix:**
     - In slice 5, for the member names that account for the `import`-only share, run a hand-written name-plus-guard rule over pip's and borg's `.files` under `limit.py` (explicit file arguments, no shell expansion).
     - Score over-match against the merged oracle TSV.
     - Declare GO only if the `+import` ceiling holds using names that reach at least 90% precision on the corpus.
     - State the entry set `feasibility.py` assumes (for example, every method, attribute and property item).

3. **MAJOR · Verifiability · The hand fixture is sink-only, so most T7 lines are never tested by their own rules**
   - **Location:** Slice 7, Exact files column (`tests/python/poi-sink.py` only) and Outcome (seed "the entries named in T7 and T8").
   - **Evidence (measured):**
     - `tools/test-rules.sh` L16–19 pairs `tests/<lang>/<base>.*` only with `rules/<lang>/<base>.yaml`.
     - Go precedent labels path joins `propagator` (`maps/go.yaml` L1001: `path/filepath.Join`). It labels the bytes of a file read as `source`, and opening a file as `sink` (L942: `os.ReadFile`).
     - So `os.path.join(a)` and the `.read()` of `open(p).read()` belong to non-sink rule files. `asyncio.run` is likely excluded and would have no rule at all.
   - **Failure scenario:** one of two outcomes.
     - The seed map mislabels these entries as `sink` so that T7 can exercise them, and later slices inherit the wrong labels.
     - Or the lines have no `ruleid:` annotation, T7 passes, and the C43 alias shapes are never exercised by their own rules.
   - **Smallest fix:**
     - List `tests/python/poi-<role>.py` for each role the T7 entries carry under D18, and state each seed entry's role in slice 7.
     - For the async alias case, use a mapped item instead of `asyncio.run`, for example `asyncio.create_subprocess_exec`, whose id is `asyncio.subprocess.create_subprocess_exec` (a sink).

4. **MAJOR · Hard bar · Classification slices 9–14 have no check that can fail on recall or precision**
   - **Location:** Slices 9–14, Direct witness column ("`make regress` runs").
   - **Evidence:**
     - Recall counts only the sites of mapped entries (01 Success metric), and recall.py prints per-entry over-match (red-team-3 finding 5). So after each slice there is a measurable recall and C48 figure for the entries mapped so far.
     - Yet the first check that can fail against the Gate 1 bar is T29/T32 in slice 15.
   - **Failure scenario:** a systematic shape or label problem in slice 9 (`builtins`, `os`, `io`, the densest module groups) goes unnoticed through five more slices of classification.
   - **Smallest fix:**
     - Each witness for slices 9–14 checks that pip and borg TOTAL (map so far) is at least 90%, and that every `via: import` entry with at least 10 points has at least 90% precision.
     - If not, the slice records the shortfall and the entries responsible in `00-status.md` before the next slice starts.

5. **MAJOR · Sizing · Slice 14 already exceeds C50's cap, and slice 15 is the largest unnamed group plus the bar and the docs**
   - **Location:** C50. Slice 14 and slice 15, Outcome and Changes columns.
   - **Evidence (measured):** I grouped probe-2's `objs-{linux,win32,darwin}.json` union (17,712 items, 194 top-level modules) by the module lists in the slice table. Removed modules are not loaded under 3.14, so they are excluded.

     | Slice | Items |
     |---|---|
     | 9 | 2,303 |
     | 10 | 2,682 |
     | 11 | 961 |
     | 12 | 2,488 |
     | 13 | 2,191, plus `distutils`, `lib2to3` and 4 other removed modules (not measured) |
     | 14 | **3,843**, of which `encodings` is 1,732 and `tkinter` 1,037 |
     | 15 | **3,244** across 76 unnamed modules |

     - Slice 15's 76 modules include `logging` (346, including its network handlers), `optparse` 135, `argparse` 70, `winreg` 78, `re` 78, `syslog` 45 and `shlex`.
     - `idlelib` and `turtledemo`, listed in slice 14, are absent from the surface.
     - Slice 8 is also broad: 13 files and 7 test rows, and the Go regress rewrite and the Python pipeline share one T1-regress diff.
   - **Failure scenario:**
     - Slice 15 cannot be reviewed as one increment.
     - The Gate 1 bar is first attempted in the same commit as 3,244 new decisions.
     - Any failure in slice 15 cannot be pinned to one cause.
   - **Smallest fix:**
     - Split slice 14 at `encodings` now.
     - Name slice 15's modules and make it a classification slice only.
     - Add a slice 16 for T28, T29 and T32, the C48 reductions and the docs.
     - Optionally, split slice 8 into (a) the tool changes (scan, feed, recall, floor; T23–T25, T27) and (b) the Makefile wiring (T22 regress, T33, T1-regress).

6. **MINOR · Dependencies / Security · Three wiring gaps**
   - **Location:** Slice 7, Temporary artifacts column. Slice 8, Acceptance. Slice 3, Direct witness. C52.
   - **Evidence:**
     - **(a) Regress breaks between slices 7 and 8 (measured).** The current Makefile L64–72 loops `for m in $(MAPS)` into `overlay.py` and `recall.py`. Once slice 7 adds `maps/python.yaml`, the Go regress loop consumes a Python map, and it keeps doing so until slice 8 adds `GO_MAPS`. Slice 7's Temporary behavior says nothing about this.
     - **(b) TM10's end-to-end check has no slice.** T21's clause "after the Makefile merge recall prints `refused-path=4`" is TM10's end-to-end verification (threat-model-3 L58). No slice claims it: slice 3 takes the corpus cases, slice 4 the oracle case, and slice 8 lists no T21.
     - **(c) C52 is not accurate.** It says slices 1–5 "touch no Go code", but slice 1 edits the Makefile `check` target and slice 3 edits the Go pins and `fetch-corpus.sh`. Go regress numbers are unaffected, because the Makefile never reads `corpus.yaml` (measured). But slice 3's witness verifies only pip.
   - **Smallest fix:**
     - Move the `GO_MAPS`/`PY_MAPS` split into slice 7, or record the breakage as slice 7's temporary behavior.
     - Add "T21 (the merge case)" to slice 8's acceptance.
     - Add `corpus.py verify` for caddy, filebrowser, gotify, memos and shiori to slice 3's witness, and reword C52 to "no change to Go outputs".

Checked clean:
- **Coverage.** Every test row from T1 to T33 is assigned (the T7 placement and T21 clause are covered in findings 1 and 6). Every product outcome has a delivering slice: surface in 2, generation in 7, anchoring in 8, the removed modules spread across 9–14 by topic, `# nosec` in 8, and 0 unreviewed plus the recall bar in 15.
- **Foundations.** Each piece exists before its first consumer:

  | Foundation | Built in | First consumer |
  |---|---|---|
  | Surface and `bases=` | slice 2 | `--receiver-forms guarded`, slice 4 |
  | Scope and `limit.py` | slice 3 | first corpus run, slice 5 |
  | C46 glob rule | slice 6 | first exclusion, slice 9 |
  | T30/I2 | slice 1 | first oracle code, slice 1 |

  Slices 1–5 need no `common.load_surface` or `lang/python`: surfaces are reached only through a map's `surface:` key (grep), and T9/T10 read the TSV directly.
- **Security** (except finding 6b). Each threat has its check in a slice before or where it bites: TM1 T13 (slice 1) and T12 (slice 4, before the first real-corpus run in slice 5), TM2 T30 (slice 1) and T33 (slice 8), TM3 and TM9 (slice 4), TM4, TM13 and TM14 (slice 3), TM8 and TM12 (slice 1), and TM11 (slice 8). Security reviews sit on slices 1, 3, 4 and 8, where the threat model puts risk.
- **Temporary artifacts.** `regress-before.txt` is created in slice 6 and removed at the end of slice 8. `feasibility.py` and `feasibility-probes/` are evidence and nothing under `make` calls them.

Threat model: MODELED (supplied: evidence/threat-model-3.md, TM1–TM14, applied above)

Limitations:
- **Measured:**
  - the slice group sizes, from a Python count over probe-2's scratchpad `objs-*.json`;
  - the Makefile regress loop over `$(MAPS)`;
  - test-rules.sh's per-role pairing;
  - Go label precedent, `coverage.py --list`, and that surfaces are reached only through maps (SMTC file read and grep).
- **Assumed, not measured:**
  - The share of `import`-only sites on pip and borg (finding 2's scenario). It is unknown until slice 5 runs.
  - The item counts for the removed modules in slices 13 and 14.
  - Whether Opengrep `--test` fails on a `ruleid:` naming a rule missing from the config.
- **Tier: Manual/Structural.** No symbol legs were run and nothing was compiled. The plan documents were read directly as task inputs.

SMTC receipt (session `sf-red-team-2026-09-23`, root `<repo>`):

| Leg | Argv (redacted) | Status | Outer / inner | Truncation | Interpretation |
|---|---|---|---|---|---|
| file read | `smtc file read --path Makefile` | run | ok / — | not clamped | Regress loops `$(MAPS)` into overlay and recall, and does not read `corpus.yaml` (findings 6a, 6c) |
| file read | `smtc file read --path tools/test-rules.sh` | run | ok / — | not clamped | Hand fixtures pair only with the rule file of the same role (finding 3) |
| file grep | `smtc file grep --pattern '(ReadFile\|os\.Open\|filepath\.Join\|os\.Getenv)'` | run | ok / — | truncated at 20 | Go labels: Join is `propagator`, ReadFile is sink plus source (finding 3) |
| file grep | `smtc file grep --pattern '(glob\(\|api-surface\|listdir\|maps/\*)'` | run | ok / — | truncated at 20 | Surfaces are reached only through a map's `surface:` key (checked clean: foundations) |
| file grep | `smtc file grep --pattern '(add_argument\|--list)'` | run | ok / — | truncated at 20 | `coverage.py --list unreviewed` exists (slices 9–14 witness can run) |

Relevant files:
- <repo>/docs/plans/python-map/04-slices.md
- <repo>/docs/plans/python-map/03-program-design.md
- <repo>/docs/plans/python-map/evidence/threat-model-3.md
- <repo>/Makefile
- <repo>/tools/test-rules.sh
- <scratch>/scratchpad/mypyprobe/objs-linux.json (plus the win32 and darwin files)
