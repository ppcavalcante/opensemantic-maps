# Gate 4 QA
## Verdict
READY
## Questions and findings
Round 3. No blocking finding. All six round-2 fixes (G4Q-11 to G4Q-16) landed. None of them adds a defect that would stop a witness from passing, let it pass on empty input or a failed command, or contradict an approved row. Two wording notes follow; neither blocks.

No blocking findings (no new G4Q ID).

Notes (wording or robustness only, not REVISE):
- N-1 · slice 9 print-only snippet (04:310). `for grp, i in ids` unpacks exactly two tab-separated columns of `class-groups.tsv`.
  - Slice 7's checks (04:266-268: `cut -f1`, `cut -f2`, no header) imply that two-column layout, but no row states it.
  - A third column (for example a reason) would raise in Python. `$n` would then be empty and the `grep -cxe` would print 0. That fails closed, not vacuously.
  - Optional: state "two columns, group then id" in slice 7's interfaces, or index `[0]`/`[1]` as the round-2 text did.
- N-2 · regress-lines block (04:104-105). `grep -cF "regress $real s, load $ld"` requires slice-N.md to copy `/usr/bin/time -p`'s `real` value byte for byte (two decimals, e.g. `2040.03`) and `uptime`'s three averages as printed. This is intended (C103 and G4Q-14), but no row tells the engineer not to round. A sentence beside C103 would help.

## Checked dimensions
- **Subject and freshness.** HEAD is `0dbb553`.
  - 04-slices.md was read in full: C97–C122, the 17-row table, `## Witness commands` and `## Slice interface details` 1–17.
  - `git diff --stat e4e31fb HEAD -- build tools tests rules coverage maps schema Makefile corpus.yaml` is empty, and the Makefile has no `php-tool`, `surface-php`, `php-test`, `php-measure`, `php-deps` or `regress-php` target. Every Direct witness therefore still fails at HEAD.
  - 00-status.md's 17 checklist lines match the table's order and titles. Its only uncommitted change is the loop-signal line.
- **router check** (`router check --plan-root docs/plans/php-map`, exit 0):
  - `findings: []`.
  - inFlight: red-team (event 0), hand (event 1), qa (event 4).
  - Gates 1–3 are approved 2026-11-11 and Gate 4 is in progress. There are 17 slices, none done.
- **Round-2 fixes:**
  - G4Q-11: landed (04:79). The filter is `^test_PHP_(P46b|P54|P69)_.* \.\.\. skipped 'PHP_MEASURE unset'$`, and C113 (3)'s "only those three rows" agrees with it. Run on stand-in unittest lines with macOS grep:
    - P46b and P54 skips plus a P46 `ok` print 0;
    - adding a P46 skip prints 1.
  - G4Q-12: landed (04:318), as `grep -cxe "- print-only: …"`. On a stand-in slice-9.md, both bash and `/usr/bin/grep` print 1.
  - G4Q-13: landed (04:305-311). The count keeps group-9 ids whose last dot segment is `echo` or `print`. The construct ids are `language.<name>`, as 03 `language.include` and `language.exit` show. This matches census-3.md:11 and C121.
    - Stand-in data gave the expected counts: echo-only counts 1, printf-only 0, print with fopen 0, and an empty jsonl 0.
    - `points[].role` and `points[].api` match compose.py's `--json` output (tools/compose.py:247-249).
  - G4Q-14: landed.
    - Slices 5 (04:212), 7 (04:271), 8–15 (04:299) and 17 (04:340) each run `/usr/bin/time -p make regress-php 2>&1 | tee /tmp/php-regress.txt`, then `uptime > /tmp/php-load.txt`.
    - `uptime` is in slice 1's prerequisites, which every other slice inherits. Slice 7's cell says "a timed `make regress-php` and `uptime`".
    - 04:104-105 was run on a stand-in `/usr/bin/time -p` run and the real `uptime`. It printed two values, and the `- time:` regex and the `grep -cF` each printed 1. An empty load file gives exit 1 with no count, so it fails closed.
    - The sed also parses the Linux `load average: a, b, c` form.
    - Neither 02 nor 03 has regress-php itself call `/usr/bin/time`, so `^real ` matches one line. The `real`/`user`/`sys` lines fall in the cacti block, where no TOTAL, `oracle s:` or `scan s:` parser matches them.
  - G4Q-15: landed. Slice 5's Exact files end with "`.smtc/analyzers/php-*.yaml` and controls (only on `KEEP`)".
  - G4Q-16: landed. Each cell step names the block step that runs it:
    - slice 3: (1)–(4);
    - slice 5: (1) deps, (2) regress, (3) Cacti oracle, (4) C103 and reads, (5) tests, (6) seed, (7) check, (8) diff and immutability, (9) invariants;
    - slice 17: (1)–(6), with "(5, continued)" for growthbook;
    - slices 1, 2, 4, 6, 7 and 16 also agree.
- **Coverage.** All 89 test rows of 03 are in a slice's `R`/`M` list or are a witnessed row, computed with `comm`. The witnessed rows are P32 (slice 6), P47 (slices 3 and 5) and P75 (printed in slice 5, decided in slice 17). P5a and P46b are added, and no row is named twice.
- **Deferred invariants.** Unchanged since round 2: slices 1–5 each name `sf-verify-cert verdict` and list the `KEEP` outputs. Slice 5 now lists them as well.
- **Ordering.** Unchanged. No slice uses a later slice's output: `php-measure` (slice 3) precedes its uses, the synthetic scan (6) precedes feasibility (7), and classification (8–15) precedes the cross-check (16) and completion (17).
- **Fail-closed and GNU-only behaviour.**
  - Every new line prints `exit=`, a count or a computed comparison. The `[ -n … ] &&` guards stop an empty value from matching.
  - The tested commands behaved the same under macOS BSD tools: `sed -nE` with `?` and `\/`, `grep -cxe`, `grep -cF`, and awk.
- **Consistency.** The C-rows, table cells, blocks and interfaces agree, and the C113, C121, C103 and C118 wording matches the snippets. The notes N-1 and N-2 are wording.
- **Clarification inventory.** C97–C122 are resolved, owned by Gate 4, Target none. The user rows cite Q22–Q24. There is no open choice and no Engineering deferral.
- **Red Team.** red-team-4 preceded round 1. The round-2 fixes are mechanical and add no planning choice that would need another Red Team.
- **Gate 1–3 stage dimensions.** Not applicable.

## Limitations
- SMTC is unhealthy and the caller required native tools, so no SMTC leg ran. SMTC receipt: none run (refused by caller policy).
- Tier:
  - Manual for the text.
  - Structural for coverage and ordering.
  - Decision only for snippets run on stand-in data in the scratchpad: the 04:79 filter, the 04:307-318 print-only snippet, and the 04:104-105 time and load check.
- 00-status.md and the earlier gate-4-qa.md are machine state or the report itself, so the helper refused to track them. They were read directly as bookkeeping, not as decision sources.
- No make, test, scan, php or network command was run. Python 3.14's unittest `-v` line format and the regress-php output come from reading.
- Evidence beyond census-3.md:11 and red-team-4.md (tracked) was not re-read this round, because the fixes cite nothing new.
