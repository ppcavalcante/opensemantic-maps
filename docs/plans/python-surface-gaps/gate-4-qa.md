# Gate 4 QA
## Verdict
READY

## Questions and findings
Round 4. It ran after the round limit, with the user's go-ahead (2026-09-28; `gate-qa prepare --after-round-limit user`).
Blocking: none. No user question. No stage-owned choice is open.
Round 3's REVISE findings are both RESOLVED: R8 (L14) and R9 (L13–L17). N9 is RESOLVED (L136).
Open and non-blocking: N7 (L14–L16), N8 (L7), and N10, which is new (L14–L16).

Carried forward:
- **R8 — RESOLVED (L14, slice 2 Test prerequisites).**
  - The cell now reads "the system's /usr/bin/time (BSD; its -l option reports peak memory)". There are no backticks.
  - `witnessTools` gives slice 2 these names: `bash cmp corpus/ cut diff git go grep jq make mkdir python3 rm tar`. `-l` is not among them.
  - `/usr/bin/time` exists and is named in prose, which the rule allows.
- **R9 — RESOLVED (L13–L17; router.mts L612–L638).**
  - I re-parsed the table the way `sliceTable` does, with `line.split("|")`.
  - The header has 11 cells (9 columns). Every row, L13–L17, also splits into 11 cells, and no row contains `\|`.
  - `Test prerequisites` is at index 6 and `Reviews` at index 8. Each row reads its own cells:
    - Slice 1: `git mkdir rm tar`; Reviews `code-review`.
    - Slice 2: 14 tools, including `corpus/`; Reviews `code-review, adversarial`.
    - Slices 3–4: 11 tools each; Reviews `none`.
    - Slice 5: `bash git go grep jq make mkdir sort wc`; Reviews `none`.
  - So `missing-review-verdict` will require slice 2's `code-review` and `adversarial` verdicts, and slice 1's `code-review`.
  - C23–C27 (L5–L9) each split into 10 cells, which matches the ID header.
  - `router check` returns `findings: []`. That result now reflects the whole table.
- **N7 — OPEN, non-blocking (L14–L16).**
  - The POSIX tools that run inside make recipes are not named: `sort`, `tail`, `cat`, `basename`, `mv` (the `surface-python` recipe, Makefile L84), and `rm`/`mkdir` in slices 3–4.
  - This follows the approved python-map precedent. Every one resolves on PATH.
- **N8 — OPEN, non-blocking (L7).** C25's "about 2,500" is a soft threshold. Gate 2 Data bounds the new items at about 752 (02 L30).
- **N9 — RESOLVED (L136).**
  - The line now reads "every changed code, build and test file of the design … in slice 2 (the map and docs change in slices 3–5)".
  - This matches 03 Files (03 L17–L28) against the Exact files of slice 2 (L14), slices 3–4 (L15–L16) and slice 5 (L17).
  - The one new code file, `rule-superset.py`, is in slice 1, and the same sentence names it.

New finding:
- **N10 — non-blocking (L14–L16).**
  - The prerequisites of slices 2–4 backtick `corpus/`, which is a directory, not a program.
  - The literal rule (gate-documents.md L246–L247) backticks only programs.
  - `resolvesOnPath` resolves any name containing `/` against the current directory. So `corpus/` passes only when `check` runs from the repository root, which is how it runs here.
  - The approved python-map precedent backticks `corpus/` 15 times, so this does not block. A future edit could put it in prose.

## Checked dimensions
- **Subject completeness, readable regular paths and freshness: PASS.**
  - Tracked: 04-slices.md, 01–03, gate-documents.md, router.mts, build/coverage.py, the Makefile, evidence/crosscheck-static.py, evidence/red-team-2.md, coverage/python-api-surface.txt, docs/BASELINES.md and tools/_common.sh.
  - HEAD is 88fa712. `build/`, `tools/`, `tests/`, `coverage/`, `maps/`, `rules/` and the Makefile have no working-tree changes.
- **Witness blocks against the table (L19–L94 against L13–L17): PASS.**
  - Slice 1: blocks (1)–(2) match the self-test and the identity run. The printed-result contract matches 03 L116 and L122.
  - Slice 2: blocks (1)–(6) match the six table steps. The unnumbered "recorded, not checked" lines cover the records the table lists: the N5 grep, the C25 counts and the `removed=3.15` count. The wall times come from `/usr/bin/time -l` in (1) and `-p` in (3), and the peak memory from `-l` in (1).
  - Slice 3: (1)–(4). Slice 4: (1)–(4), with T28 and T29. Slice 5: (1)–(4), with T53.
  - Every link resolves: `#witness-commands` and `#slice-N-interfaces`.
- **Witness values today (measured in this round): PASS.**
  - Slice 2 (2) prints 0. Slice 3 (2) prints 0. Slice 4 (2) prints 0; `os._exit` is not yet in the surface. The BASELINES heading count prints 0. Slice 5 (1) prints 8.
  - The unreviewed count prints 0 today. That is the value slice 5 expects, but slice 5's pre-change failure rests on step (1) and step (4).
  - `coverage.py`'s plain form prints `unreviewed N` (coverage.py L106–L107). Its `--list` form prints `id<TAB>kind`, so `cut -f1` is correct.
- **Every program a block runs is named in that slice's Test prerequisites: PASS, with N7 and N10.**
  - Slice 1: `rm`, `mkdir`, `git`, `tar`; the .venv Python and the engine in prose.
  - Slice 2: also `/usr/bin/time` (prose), `make`, `cut` and `grep`.
  - Slices 3–4: the .venv Python, `cut`, `grep` and `make`.
  - Slice 5: `mkdir`, `jq`, `sort`, `grep`, `wc` and `make`; the .venv Python with PyYAML and the bundled rules in prose.
  - Every backticked name resolves on PATH. `corpus/pip`, `corpus/borg`, `../opengrep/bin/opengrep`, the bundled python rules and `.venv-oracle` all exist.
- **Clarification inventory: PASS.**
  - C23–C27 are current-Gate, resolved, owned by Gate 4, target none, and each has a source.
  - There are no incoming deferrals and no `clarification-row` finding.
- **C23–C27 against the approved Gates: PASS**, with N8 on C25. C27 is consistent with Gate 1 C3 (≥ 90%).
- **Product outcomes and test-plan coverage: PASS.**
  - Tests by slice: T52a in slice 1; T9–T51 and T52b in slice 2; T28 and T29 in slice 4; T53 in slice 5.
  - The temporary unreviewed state is removed in slice 4 (L109, L122).
- **Tracer: PASS (L13).** It makes real calls to `lang.python.Index`, `common.load_surface` and the pinned engine.
- **Direct witnesses fail today: PASS**, as measured above. Slice 1's self-test fails because the file does not exist.
- **Typechecker: PASS.** Slices 1–2 state "No typechecker: the project has none". Slices 3–5 change no typed source.
- **Reviews and Visible review triggers: PASS.**
  - The cells are now machine-readable (R9).
  - Slice 2's `code-review, adversarial` matches its triggers. Slices 3–5 are `none`.
- **No unresolved planning choice or deferral to Engineering: PASS.** Every stop path returns to Gate 3 or reopens Gate 4 (C24, C25, C27).
- **Gate 3 invariants `deferred to slice <N>`: not applicable.** 03 has none.
- **Red Team before this review: PASS (L136).** The not-triggered reason is factually correct now (N9).
- **Gate 1, 2 and 3 stage dimensions: not applicable.**

## Limitations
- **Tier:** Manual. Per the packet and the 00-status notes, SMTC's structural core is broken, so all reads were native.
  - SMTC receipt: no legs run. Reason: the packet directs direct reads.
- **Not tracked:**
  - The router refused gate-4-qa.md and 00-status.md ("machine state or generated report"). They were read as round 3 input and as bookkeeping only.
  - router.mts is skill tooling, not a plan decision source.
- **Commands run** (read-only; the repository is unchanged; `/tmp/xc/static.json` was rewritten):
  - A node reimplementation of `sliceTable` and `witnessTools`.
  - `router check`. The mtimes of 00-status.md and `.gate-4-review.json` did not change.
  - The today-values of the witness counts, the T53 pipeline (`crosscheck-static.py`, 77 s), PATH resolution and `git status`.
- **Not run:** the make targets, and the post-change results of the witnesses.
