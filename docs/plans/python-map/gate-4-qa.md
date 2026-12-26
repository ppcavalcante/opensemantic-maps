# Gate 4 QA
## Verdict
READY
## Questions and findings
Round 2 of the Gate 4 reopening after slice 13 (C77, the new slice 14, slices 14–21 renumbered to 15–22). All five round-1 findings are resolved:

- **R1 (resolved).** Slice 14's interfaces now cite `evidence/probe-6/results/v1s/fixture_diff.txt` and state its list: `io-IOBase-read` and `io-RawIOBase-read` on L19, L25, L31, L36 and L52, and `io-IOBase-read` and `typing-IO-read` on L44. They explicitly exclude `fixtures_12.diff`. This agrees with results/v1s and results/v1 fixture_diff.txt and with probe-6 § Addendum.
- **R2 (resolved).** Slice 22's interfaces read `Uses: slices 1–21.`
- **R3 (resolved).** Slice 14's prerequisites now list:
  - the Go corpora as well as pip and borg (`make regress` also runs `regress-go`, Makefile L130);
  - network to PyPI (T31);
  - `sed`.
- **R4 (resolved).** Before the first edit, the witness saves `scan-results/slice14-before/` from `make regress-python` at HEAD. After the change it requires two things:
  - found not lower than 1236/1273 and precision not lower than 91.1%/85.3%;
  - a per-site check: `BASE=before .venv/bin/python probe6/compare.py after` reporting `lost true sites: 0` for pip and borg.

  Why the per-site check can run as written:
  - compare.py resolves `ROOT` as the parent of its own directory. Staged at `probe6/compare.py`, that is the repo root.
  - It reads `probe6/out/<name>/<c>.oracle.tsv`, `<c>.json` and `<c>.poi.jsonl`. The regress-python recipe writes those files to `scan-results/`.
  - It prints `-- lost true sites: N`.

  Both scratch directories are declared as temporary artifacts, removed at the end of slice 14 and not committed.
- **R5 (resolved).** The surface check is a runnable `diff` of the HEAD and regenerated files, with each `bases=` value masked by `sed`. Python ids contain only `[A-Za-z0-9_.]`, and the `;` delimiter ends the match. The timing line names the `SCAN_FILES=… /usr/bin/time -p tools/scan.sh …` command.

Non-blocking notes:
- The per-class `bases=` set comparison is described as a scratch check with no command. T46, which compares `bases=` with mypy's `TypeInfo.bases` for every surface class, is the stronger check and does have one.
- "`make unit` prints `OK` for … the updated T8": the changed T8 case is checked by `test-rules.sh` under `make check`, which the witness also runs.
- T44's fallback count is "expected 0". C75 allows a reported fallback, so a non-zero count would be recorded, not treated as a failure.

## Checked dimensions
- **Subject completeness and freshness: pass.** The helper re-tracked all 23 evidence files after the new prepare. The following were read:
  - 04-slices.md: the revised slice 14 row and interfaces, the slice 22 interfaces, and the diff against HEAD;
  - 03-program-design.md: C44, C75, C76, the § `matching` amendment, the `bases=` line, T8 and T44–T46;
  - evidence: probe-6.md with its fixture diffs and compare.py, red-team-3d.md, threat-model-3c.md, slice-13.md;
  - source: resolve.py `_bases`, the Makefile targets and the regress-python output names, python.py `Index.subclasses`, oracle.py's use of `bases`, test_surface.py.
- **Clarification inventory: pass.** C77 is resolved, owned by Gate 4, target none, with its source. There are no deferrals and no open choices.
- **Renumbering: pass.**
  - Updated consistently: the rows, anchors and headings for 15–22; C50 (names and sizes); C54 (13, 15–22; carried to 22); C67; C68; C74; slice 10's and slice 12's temporary behaviour; slice 15's dependency; slice 22's `Uses`.
  - The historical reopening sections keep their numbers. Only the forward rule of "Reopening after slice 9" is updated.
  - 00-status.md (bookkeeping, consistency only): the checklist runs 14–22 and the C54 carry note says slice 22.
  - 03 names no slice number ≥ 14.
- **Gate 4 vertical slices and direct witnesses: pass.**
  - Slice 14's exact files cover resolve.py and test_resolve.py (T46), the surface, python.py (C75, C76), test_lang_python.py (T44, T45), `shapes/*.py`, `poi-*.py` and the generated outputs, and nothing unneeded.
  - The witness fails today: `_bases` sorts, and T44–T46 do not exist.
  - The thresholds match slice-13.md and probe-6 v0.
  - Every check names a runnable command.
  - The 9-column table is intact: rows 13–22 each have 11 `|`-split fields.
- **Resolved prerequisites and witness tools: pass.** `router check` reports 0 findings.
- **No unresolved planning choice and no deferral to Engineering: pass.**
- **Red Team: pass.** Not triggered, for the recorded reason: red-team-3d challenged C75–C76 at Gate 3 and its findings were applied, threat-model-3c found no new threats, and gate-3-qa was READY.
- Gate 1–3 stage-specific dimensions: not applicable.

## Limitations
- 01-product.md and 02-architecture.md are approved and unchanged since 2026-09-23. They were tracked, but checked only for slice-number references. 03-program-design.md was read in its amendment sections and test rows, not in full.
- 00-status.md and gate-3-qa.md are bookkeeping, and the helper refuses to track them. They were read for consistency only.
- No witness command was executed. The claims that they fail today and that they can be run rest on reading the source, the Makefile and compare.py.
