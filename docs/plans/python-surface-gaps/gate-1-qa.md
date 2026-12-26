# Gate 1 QA
## Verdict
READY

## Questions and findings
No blocking findings. No user questions.
- N1 (round 3, line 19): RESOLVED. The non-goal now says 45 top-level private stub modules have no surface item, or 51 counting private submodules. Both figures were reproduced independently (see "Checked dimensions").
- Round-3 limitation about `ssl.match_hostname`: RESOLVED outside the Gate. BASELINES L440-442 and CLAUDE.md L311 now call it another removed member that no bundled rule names. The bundled rules at `f0a382de` do not contain it, and `ssl.pyi` puts it under the `< (3, 12)` guard.
- Round-1 F1 and F2, round-2 F2-residual, and the C5 `_pickle.loads` note: not regressed.
- N2 (non-blocking, line 19): the counts are attributed to "Gate 1 QA's count". A QA report is bookkeeping, not a durable evidence artifact. This report reproduces the derivation, and the non-goal does not depend on the exact number, so this does not block. The main agent may move the derivation into `evidence/` if it wants the figure to last beyond the QA report.

## Checked dimensions
- Subject completeness, readable regular paths and freshness: PASS.
  - `01-product.md` has 25 lines and every template section.
  - All 19 relied-on files were tracked before they were read, and each was a readable regular file. They are: the Gate, both evidence files, BASELINES, CLAUDE.md, the surface file, `maps/python.yaml`, `build/common.py`, `build/coverage.py`, `schema/roles.yaml`, typeshed `VERSIONS` plus six stubs, and python-map `01-product.md` and `evidence/slice-4.md`.
  - `router check` returned `findings: []`.
- Clarification inventory: PASS.
  - C1-C5 have stable IDs, a valid class and status, and owner Gate 1.
  - C1-C4 are resolved, target `none`, give a selected policy and cite grilling answers Q1-Q4.
  - C5 is a `current-Gate decision` deferred to Gate 2.
  - Gate 1 has no incoming deferral.
- Gate 1 technical choice deferred under its original ID: PASS. C5 covers the builder, the version and platform merge, re-export resolution (`_pickle.load`/`loads`) and the oracle check. Gate 2 must import and resolve C5 under that ID.
- Gate 1, user problem (line 11): PASS. It is in product language, and its examples match the stubs:
  - `ssl.pyi` L331 `< (3, 12)` guards `wrap_socket`.
  - `urllib/request.pyi` L353 `< (3, 14)` guards `URLopener`, and L386 guards `FancyURLopener`.
  - `ssl.pyi` L444 defines `_create_unverified_context`.
  - The typeshed version guards run from 3.11 to 3.15, with none at 3.10 or lower. That fits C4.
- Gate 1, success metric (line 13, C3): PASS.
  - It gives one number: 8 today, 0 after.
  - Re-running `evidence/crosscheck-static.py` against the rules at `f0a382de` gives 366 rules, 125 distinct names, and 62 mapped / 36 excluded / 27 not in the surface. The 27 names are exactly those in `evidence/crosscheck-names.md`.
  - The in-scope stub lines match: `importlib/abc.pyi` L91, `ssl.pyi` L457, and `_pickle.pyi` L33 and L41.
  - `pickle.pyi` re-exports `load` and `loads`, and `pickle.load`/`pickle.loads` are surface lines 14158-14159. The surface has no `ssl.wrap_socket`, `ssl._create*` or `_thread.*` item.
  - The held-alongside bars match python-map C2 (L6) and C9 (L13).
- Gate 1, non-goals (lines 15-19): PASS.
  - Line 19's counts were reproduced. There are 60 top-level `_`-prefixed modules in `VERSIONS`, and all are live at 3.10 or later. 47 of them have no surface item. Dropping the dunders `__future__` and `__main__` leaves 45.
  - The private submodules with no surface item, dunders excluded, are `importlib._abc`, `importlib._bootstrap`, `importlib._bootstrap_external`, `importlib.resources._common`, `importlib.resources._functional` and `sys._monitoring`. They make 6, for 51 in total.
  - The examples `_thread`, `_winapi` and `_socket` are in the 45. `_thread.pyi` L73 defines `start_new_thread`. `_pickle` has surface items (Q17 private classes) and so is correctly not in the 45.
  - The other non-goals match C4, the vocabulary gaps in BASELINES, and C2 plus Q17 (python-map `evidence/slice-4.md` L5-L12).
- Gate 1, announcement matches scope (line 21): PASS.
  - Its claims stay within C1-C5 and the non-goals, including "that version's public standard library".
  - "configuration point" matches the `config` role (`schema/roles.yaml` L100).
- Gate 1, banned material: PASS. There are no databases, schemas, endpoints or architecture. `evidence/crosscheck-names.md` is an evidence citation.
- Red Team: PASS. It does not run at Gate 1, and the last line records that it was not triggered.
- Gate 2, 3 and 4 dimensions: not applicable.

## Limitations
- The pinned typeshed is in the git-ignored `.venv-oracle/`.
  - SMTC `file read` worked on `ssl.pyi`, `urllib/request.pyi`, `importlib/abc.pyi` and `_pickle.pyi`.
  - SMTC `file grep` does not reach ignored paths. The module counts, the `match_hostname` guard, `_thread.start_new_thread`, the `pickle` re-export and the version-guard tally therefore came from in-memory Python checks. That is Manual-tier evidence.
- One batched SMTC read loop was piped, against protocol, and failed on output parsing. Its output was discarded, and each read was re-run as exact argv.
- The bundled rules directory `../opengrep/tests/semgrep-rules/python` (`f0a382de`) is outside the repository and holds many files, so it was not tracked. It was read only by the cross-check script. That script wrote `/tmp/xc/static.json` and nothing in the repository.
- C2's "about 112" was not recounted this round. Round 3 judged it plausible, and the exact set is Gate 2 work (C5).
- The extraction cannot see rules that match by method name alone (`$X.load(...)`), as BASELINES records.
- The round-3 `gate-1-qa.md` and `00-status.md` were read only as context, not as evidence.
