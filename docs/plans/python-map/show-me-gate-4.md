## What problem do we have?

Gates 1-3 approved what the Python map is and how it is built. This Gate fixes the build order. The riskiest unknowns are whether the engine's Python shapes match and how precise the `import` shape is on real code. They have to be measured before the ~17,700-item classification starts and before any change that Go can see (C52, C53). If they are measured later, a STOP could come only after the classification work is spent.

## How will we solve it?

Eighteen vertical slices. Slices 1-5 build the oracle and measure feasibility without changing any Go output. Slice 5 is a hard `GO`/`STOP`. Slice 6 checks that Go output is byte-identical. Slices 7-9 bring the rules and the pipeline online with a seed map. Slices 10-17 classify by topic, and each one runs a recall/precision check. Slice 18 meets the Gate 1 bar and writes the docs.

```text
 1 oracle -> 2 surface -> 3 corpora -> 4 oracle safety -> 5 FEASIBILITY (C53)
                                                            |
            STOP: the plan halts, and Gate 1 is reopened with the user
            GO:   v
 6 shared layer, Go byte-identical -> 7 rules + seed map -> 8 tools -> 9 regress
   -> 10..17 classify by topic (C54 check after each) -> 18 Gate 1 bar + docs
```

| # | Outcome | Changes | Witness (planned) | Temporary limit | Reviews |
|---|---|---|---|---|---|
| 1 | Tracer bullet: the pinned mypy resolves a fixture corpus to public stdlib ids | `resolve.check_pins`, `resolve.build`, `Resolver.site_id`; `oracle.py`; make `oracle-venv`, `oracle-test`, `unit` (`check` gains `unit`) | `make oracle-venv oracle-test` prints `OK` for T11, T13, T14, T15, T30, T31 | oracle has no `shadowed`/`removed-module`/`not-in-surface` counts or `--receiver-forms` until slice 4 | security, code-review |
| 2 | Committed Python surface: three platforms plus the removed modules | `Resolver.items`; `build/surface_python.py`; `coverage/python-api-surface.txt` | T9, T10 `OK`; surface has an `os.path.join` alias | none | code-review |
| 3 | Pinned, verified, scoped corpora; `limit.py` bounds a child's run | `tools/corpus.py`, `fetch-corpus.sh` wrapper, `tools/limit.py`, `corpus.yaml` (full SHAs; pip and borg at the C56 commits) | `make unit` T19-T22 `OK`; `corpus.py verify` exits 0 for all nine corpora | none | security |
| 4 | Oracle safety and receiver forms | oracle counts, `--receiver-forms` (`guarded` column), real-path guard on `--files` | `make oracle-test` T12, T15-T18, T21 oracle case (a symlinked `evil.py` adds no site) | none | security |
| 5 | Feasibility decision: `GO` or `STOP` | no product code: `evidence/feasibility.py`, `feasibility-probes/`, `feasibility-1.md` | per-corpus `ctor+typed=<x>% +import=<y>%`, match/no-match per T7 line; `feasibility-1.md` states `GO`/`STOP` | script and probes stay as evidence | red-team |
| 6 | Shared layer is language-aware; Go byte-identical | `common.py`, schema, `validate.py`, `fmt_map.py`, `coverage.py`, `generate.py`, `lang/go.py` | `make check` T2-T5; Go regress diff vs `scan-results/regress-before/` empty (T1-regress) | `regress-before/` kept until slice 9 | code-review |
| 7 | Python rules generate and self-test from a seed map; Go loop kept to `GO_MAPS` | `build/lang/python.py`, seed `maps/python.yaml`, `tests/python/poi-*.py`, Makefile `GO_MAPS`/`PY_MAPS` | every Python rule `ok` (T6-T8); Go diff still empty | seed labels provisional; everything else unreviewed | code-review |
| 8 | Measurement tools speak Python | `scan.sh` `SCAN_FILES`, `feed.py`, `recall.py`, `gosec_recall.py` -> `floor.py`, `docs/TOOLING.md` | `make unit` T23-T25, T27 (fixture part); Go diff empty | one-line `gosec_recall.py` shim until slice 9 | code-review, security |
| 9 | End-to-end Python regress, fail-closed, Go unchanged | Makefile `regress-go`/`regress-python`, `set -euo pipefail`, limits, `pip freeze` check; `test_regress.py` | pip and borg `TOTAL ...; counted`; Go diff empty; T21 merge (`refused-path=4`), T22 regress, T33 | pip/borg recall uses the seed map only: low by design until 18 | security |
| 10-17 | Classified by topic (below) | `maps/python.yaml` plus generated outputs; C54 notes in `00-status.md` | no unreviewed id of the slice's modules; `make check`; `make regress` pip/borg TOTAL with C54 recorded; new source-sink hits read | none | none |
| 18 | Complete and documented | C48 reductions, carried C54 fixes; D24 in `DECISIONS.md`, `BASELINES.md`, `ENGINE-NOTES.md`, `CLAUDE.md` | `unreviewed 0` (T28); recall >= 90.0% on pip and borg (T29); every `via: import` entry >= 90% precision where it has >= 10 points (T32) | none | qa |

Classification sizing (C50) comes from probe-2's platform union: 17,712 items in 194 top-level modules. Removed modules are not loaded under 3.14. They are not counted here and go with their topic.

| Slice | Topic | Items | Removed modules |
|---|---|---|---|
| 10 | OS, process and files | 2,303 | 1 |
| 11 | synchronous networking and mail | 2,682 | 5 |
| 12 | async and concurrency | 961 | 2 |
| 13 | data formats, parsers and archives | 2,488 | 3 |
| 14 | code loading, introspection and crypto | 2,191 | 6 |
| 15 | `encodings` (mostly bulk exclusions) | 1,732 | 0 |
| 16 | UI, terminal and media | 2,111 | 9 |
| 17 | the remaining 76 named modules | 3,244 | 0 |
| | **total** | **17,712** | 26 |

Slice 2 emits the real surface. If any group then has more than 3,500 items, it is split at its largest top-level module before its slice starts, and the split is recorded in `00-status.md`.

Decisions recorded at this Gate:
- **C56 (user answer, Q16):** slice 3 pins the heads that C6 was measured on: pip `892d13b34a20b3244a05d90622bbb5bf8e7ccf46` (2026-09-21) and borg `0dd454d7f8147e901ba8a20ea3fbb14891e4b23c` (2026-09-23).
- **C50:** eight classification slices (10-17), then completion (18), sized as above.
- **C51:** the feasibility script and probes are throwaway evidence, and nothing in `make` calls them.
- **C52:** slices 1-5 change no Go output. Slice 6 starts only after slice 5 reports `GO`.
- **C53:** `GO` requires three things. Every T7 line is recorded as match or no-match on the engine. The `import` over-match is scored on pip and borg against the merged oracle TSV. The `ctor`+`typed`+`import` ceiling is >= 90% on each corpus, where `import` counts only names with >= 90% corpus precision wherever they have >= 10 points.
- **C54:** each of slices 10-17 reads pip and borg TOTAL and the `via: import` precision. A shortfall is written to `00-status.md` before the next slice starts. It is fixed in that slice or carried by name to slice 18. A fix touches only `maps/python.yaml`, `build/lang/python.py`, `tests/tools/test_lang_python.py` and `tests/python/poi-*.py`. A fix that needs any other file becomes its own slice.
- **C55:** T7 lines go in one hand fixture per role. `asyncio.run(c)` is replaced by `asyncio.create_subprocess_exec(p)`.
- **C57:** `corpus.py` gains `--config`/`--corpus-dir`. `test_regress.py` drives `make regress-python` with overrides for T21 and T33.
- **C58:** T27 is split: a synthetic Go floor fixture in `make unit`, and caddy in T1-regress.
- **C59:** T8's pair is `io.BufferedIOBase.read` / `http.client.HTTPResponse.read`, with hand guard fixtures `poi-source.guard.py` and `poi-sink.prefix.py`.

## How will we confirm it is solved?

All checks are planned. No slice code exists yet, so nothing has been run.

| Scenario | Expected result | Check |
|---|---|---|
| Engine shapes and `import` precision on real code | `feasibility-1.md` states `GO` or `STOP` by the C53 rule; on `STOP`, Gate 1 is reopened | slice 5: T26, T7 (hand-rule form) |
| Go output across the shared-layer, rules, tools and regress changes | regress output and each Go corpus's `source-sink`/`source-sink-calls` diff empty | T1, T1-regress in slices 6-9 |
| A classification slice drifts below the bar | shortfall and the entries responsible recorded before the next slice | C54 witness in slices 10-17 |
| Gate 1 bar | `unreviewed 0`; recall >= 90.0% on pip and borg; `import` precision floor met | slice 18: T28, T29, T32 |
| Untrusted corpus input | canary, shadowing, symlink, refused-path, timeout and `pip freeze` cases pass | T12, T13, T16, T21, T22, T30, T31, T33 (slices 1, 3, 4, 9) |

Review history: red-team-4 (NEEDS REVISION on an earlier revision) raised six findings. All six are resolved: F1/F2 -> C53, F3 -> C55, F4 -> C54, F5 -> C50, F6a-c -> `GO_MAPS` in slice 7, C57, and C52. Gate QA iterated to READY with no blocking findings.

Recommendation: approve. Gate QA is READY, every test row has a slice, and the stop gate comes before any Go-visible change. N9-N11 are non-blocking and can be fixed now or left as they are.

Limits:
- **N11:** a slice added under C54 or under C50's split rule is recorded only in `00-status.md`. It runs without a Gate 4 row of its own.
- **N9:** slice 10's "(only for a C54 fix)" can be read as covering only `tests/python/poi-*.py`. C54 means all three of those files.
- **N10:** slice 1 does not say that `make unit` skips T31. An explicit skip would keep `make check` in slices 6-18 off the network.
- The share of `import`-only sites on pip and borg is unknown until slice 5 runs.
- The C50 sizes exclude the removed modules.
- `make oracle-test` needs network access to PyPI (T31).
- Gate QA tier: Manual/Structural.

Status: Gate 4 (Vertical Slices) is awaiting approval. Gates 1-3 are approved (bb0dd47). Gate QA is READY.

Sources: `04-slices.md` (C50-C59, slice table, slice details); `gate-4-qa.md` (verdict, N9-N11); `evidence/red-team-4.md` (findings 1-6); `evidence/probe-2.md` (17,712 union); `evidence/probe-3.md` (shapes); `evidence/candidates-1.md` (pip/borg heads); `evidence/threat-model-3.md` (TM1-TM14).

Approve Gate 4, or what should change?
