# Gate 2 QA
## Verdict
READY
## Questions and findings
No user questions and no blocking findings. The prior review's findings are resolved:
- QA3-R1: resolved. The Fit table now has a `build/lang/go.py` row: change, receives the C21 contract additions and Go's `by_name` post-processing and `_typed_as_other` unchanged, with Go output byte-identical under `make check` drift. The `build/lang/python.py` row names the C21 additions: `KINDS`, `VIA_ENUM`/`EXCLUSION_KINDS`, `vkey`, `name_hits` and `typed_as_other`. The shared-layer row cites both C10 and C21.
- QA3-R2: resolved. The `Makefile`/`corpus.yaml` row owns four regress-side duties:
  - the HEAD equals full-SHA pin and clean-tree check before each corpus (C15, T4);
  - no recall line when the oracle or scan exits non-zero (C16, T5; `set -o pipefail`, no `| tail` swallowing the status; the current recipe pipes `tools/scan.sh ... | tail -1`, SMTC read);
  - reading the corpus scope from corpus.yaml;
  - passing that scope to the oracle, scan and floor (C19).

  The oracle.py, scan.sh and suppression-floor rows each apply that scope.
- N1: resolved. C19 states both scopes: pip `src/pip/` minus `src/pip/_vendor/`; borg `src/borg/` minus `src/borg/testsuite/` and `src/borg/conftest.py`.
- N2: resolved. The §Constraints "Pins" bullet says the full 40-character SHAs are chosen in the first slice, before the C20 run.

Non-blocking notes for Gate 3 (no Gate 2 decision is missing):
- N3: the scan.sh change (timeout, memory limit, explicit regular-file list) is shared with the Go regress recipe. The Go corpora have no C19 scope. recall.py's `--scan` unread-file accounting depends on the engine's default skipping of `test/` directories (recall.py docstring). An explicit file list may bypass that default. §Constraints already requires unchanged Go `make regress` numbers, so Gate 3 must either confine the new scan behaviour to scoped (Python) corpora or show that Go numbers do not move. Sources: tools/scan.sh, tools/recall.py (SMTC reads); 02-architecture.md §Fit scan.sh row and §Constraints "Go must not move".
- N4: the `build/lang/python.py` row places today's fixture post-processing at "generate.py L122–140". The `by_name` construction, with its Go kind filter `("method","imethod","field")`, is at L102–103. C21 names `by_name`, so the move is decided. Gate 3 should include L102–103 in `name_hits`. Source: build/generate.py L95–L180 (SMTC read).
- N5: three measured facts are recorded only in the Gate rows, with no durable artifact:
  - C7: all 26 removed modules are present in mypy 2.3.1's bundled typeshed.
  - C19: borg's `src/borg/testsuite/` and `src/borg/conftest.py` layout.
  - C25: pip's corpus use of `distutils`.

  research-3 supports the first fact indirectly: typeshed `main` had all 26 on 2026-09-23, and it supports 3.10–3.14. The other two are checkable against the pinned checkouts the first slice creates (N2). None of them changes a selected policy.
- N6: §Repository evidence describes the linked gate-2-qa.md as "QUESTIONS: platform (C24) and removed-module version (C25)". That description is stale once this report replaces the file. The decisions themselves live in C24 and C25.
## Checked dimensions
- Subject completeness, readable regular paths and freshness: PASS.
  - Tracked and read: 02-architecture.md, 01-product.md and all nine evidence files (repository-structure, threat-model-1, red-team-2, probe-1, probe-2, research-1, research-2, research-3, candidates-1).
  - Also tracked, as relied-on repository files: build/generate.py, build/common.py, build/lang/go.py, build/fmt_map.py, build/overlay.py, build/validate.py, build/coverage.py, schema/map.schema.json, schema/roles.yaml, tools/recall.py, tools/gosec_recall.py, tools/feed.py, tools/compose.py, tools/test-rules.sh, tools/scan.sh, tools/fetch-corpus.sh, Makefile, corpus.yaml and CLAUDE.md.
  - Planned outputs are treated as planned, not as missing evidence: build/surface_python.py, build/lang/python.py, tools/oracle/python/*, maps/python.yaml, coverage/python-*, rules/python/ and tests/python/.
- Clarification inventory: PASS.
  - C3, C6, C7 and C10–C25 each have a stable ID, class, status, owner, target, selected policy and decision source.
  - No row is open or deferred.
  - The user answers are cited as Gate 2 grilling Q8–Q13. The ADR candidates are marked (C3, C7, C13, C18).
- Gate 1 technical choices carried as Gate 2 deferrals: PASS. C3 (oracle), C6 (corpora) and C7 (item definition, revised by C18) are imported under their original IDs and resolved.
- Gate 1 requirements covered:
  - PASS. C1 (stdlib only; frameworks out of scope).
  - C2: 0 unreviewed through coverage.py, recall of at least 90% through the oracle and recall.py, and the `# nosec` floor through C12.
  - C4: 3.14 through the VERSIONS selection.
  - C5: the 26 removed modules through C7 and C25.
  - C8: stay on 3.14.
  - C9: per-corpus reporting through §Program behavior and the Makefile.
  - Non-goal "Go must not move": §Constraints and the go.py row.
- Gate 2 grounded fit: PASS. Every Fit row names an actual module and says reuse, change or new with a reason. The rows are grounded in repository-structure §1–§4 and in SMTC reads of generate.py, Makefile, scan.sh, fetch-corpus.sh, gosec_recall.py and recall.py, and in an SMTC search of `name_groups` (build/common.py).
- Gate 2 interfaces: PASS.
  - The surface is the 5-field TSV with `# package` lines. Platforms go in `detail` (C21, C24).
  - The oracle TSV is 4 fields plus `#file`, with the counted C19 categories.
  - The `lang` contract additions are named (C21).
  - Overlay and `#call` stay Go-only (C11).
  - Programming entry point: the existing CLIs.
- Gate 2 flow: PASS. Surface, then classification and generation, then `make check`, then `make regress`. C20 puts the feasibility go/no-go before any classification.
- Gate 2 constraints: PASS. The constraints cover:
  - engine Python matching is unmeasured (first slice, a Gate 3 input);
  - 17,712 items (probe-2 addendum);
  - the pins are chosen in the first slice;
  - the C20 go/no-go;
  - mypy is pinned exactly;
  - Go stays byte-identical.
- Threat decisions have owning files: PASS.
  - T1 (C13): oracle.py.
  - T2 (C14): oracle.py.
  - T3: oracle.py (typeshed real-path check, shadowing report).
  - T4 (C15): fetch-corpus.sh and the Makefile/corpus.yaml row.
  - T5 (C16): oracle.py, scan.sh and the Makefile, fail closed.
  - T6: oracle.py, feed.py and recall.py.
  - T7: oracle.py and scan.sh.
  - T8 (C17): requirements.txt and surface_python.py.
  - Verification inputs are in §Data: the T1 canary corpus, and a hostile-filename and symlink tree generated at test time.
- Red Team: PASS. red-team-2 (independent, NEEDS REVISION) preceded this review. All six findings are resolved:
  - F1: C18 and the resolve.py row.
  - F2: C19 and the recall.py and Makefile rows.
  - F3: C20.
  - F4: C21 and the go.py and python.py rows.
  - F5: C22, the fetch-corpus.sh, scan.sh and requirements.txt rows, and §Data.
  - F6: C23 and probe-2.
- Prior QA findings: PASS. QA2-Q1 and QA2-Q2 are answered by C24 and C25. QA3-R1, QA3-R2, N1 and N2 are resolved, as above.
- Gate 1, Gate 3 and Gate 4 stage-specific dimensions: not applicable.
## Limitations
- The Gate 2 grilling answers (Q8–Q13) are known only from their decision-source cells. No transcript was supplied.
- External facts rest on research-1–3 and probe-1–2. The probes ran in a scratch venv, not a hash-verified install. This review re-ran none of them. The measured facts with no artifact are listed in N5.
- The previous gate-2-qa.md is a generated report, so the helper refuses it as a source. It was read only to confirm that its findings were addressed.
- SMTC read generate.py L95–L180, Makefile, corpus.yaml, scan.sh, fetch-corpus.sh, gosec_recall.py and recall.py in full, and searched `name_groups`. These reads are Structural/Manual. The other tracked repository files are relied on through repository-structure.md and were not re-read.
