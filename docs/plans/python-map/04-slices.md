# Slices: Python semantic map
## Clarifications and decisions
| ID | Class | Status | Owning Gate | Target Gate | Question or disposition | Selected value or policy | Decision source |
|---|---|---|---|---|---|---|---|
| C50 | current-Gate decision | resolved | Gate 4 | none | How the ~17,700-item classification is sliced (C23: size from the emitted surface) | Eight classification slices (13 and 15–21), then a completion slice (22); slice 14 builds the C44 amendment (C77). Sizes come from probe-2's platform union (17,712 items in 194 top-level modules) grouped by each slice's module list: 13 = 2,303, 15 = 2,682, 16 = 961, 17 = 2,488, 18 = 2,191, 19 = 1,732, 20 = 2,111, 21 = 3,244 (76 named modules). The committed surface is now 22,396 items (slice 4), so each group is re-measured against it at its slice's start. The removed modules are not loaded under 3.14 and are not counted here; they go with their topic. Slice 2 emits the real surface. If any group then exceeds 3,500 items, it is split at its largest top-level module before that group's slice starts, and the split is recorded in `00-status.md` | red-team-4 finding 5 (measured over probe-2 `objs-*.json`) |
| C51 | current-Gate decision | resolved | Gate 4 | none | Where the C20 feasibility computation lives | A throwaway script, `docs/plans/python-map/evidence/feasibility.py`, and hand rules and fixtures in `evidence/feasibility-probes/`. They produce `evidence/feasibility-1.md`. They are evidence, not product code, and nothing in `make` calls them | 03-program-design.md T26, C47 |
| C52 | current-Gate decision | resolved | Gate 4 | none | Order: feasibility before any change to Go outputs | Slices 1–5 change no Go output. Slice 1 adds make targets (`check` gains `unit`); slice 3 moves the Go pins to full SHAs of the same commits and rewrites `fetch-corpus.sh`. `make regress` never reads `corpus.yaml`, and slice 3's witness verifies every corpus in corpus.yaml at its new pin. Slices 6–8 (added after slice 5's STOP, C66) also change no Go output. Slice 9 (the shared layer) starts only after slice 8 reports `GO`; on `STOP`, Gate 1 is reopened with the user before any further classification (03-program-design.md C60) | red-team-4 finding 6c |
| C53 | current-Gate decision | resolved | Gate 4 | none | What slice 5 must prove before `GO` (red-team-4 findings 1, 2) | (1) Every T7 line, with a hand-written rule in the C43/C44 shape, is recorded as match or no-match on the engine. A receiver form whose lines do not match leaves the `ctor`+`typed` ceiling. (2) The entry set assumed is every `method`, `attribute` and `property` item of the surface. For the member names that make up the `import`-only share, a hand name-plus-guard rule runs over pip's and borg's `.files` under `limit.py`, and its over-match is scored against the merged oracle TSV. (3) `GO` only if, on each corpus, the `ctor`+`typed`+`import` ceiling is ≥ 90%, where `import` counts only names whose corpus precision is ≥ 90% wherever they have ≥ 10 points (C48) | red-team-4 findings 1, 2; 03-program-design.md T7, T26, C48 |
| C54 | current-Gate decision | resolved | Gate 4 | none | How classification slices are held to the Gate 1 bar as they go (red-team-4 finding 4) | Each of slices 13 and 15–21 runs `make regress` and reads pip and borg TOTAL for the map so far, plus the per-entry precision of `via: import` entries. Recall < 90% on either corpus, or an `import` entry with ≥ 10 points below 90% precision, is written to `00-status.md` (the shortfall and the entries responsible) before the next slice starts. It is fixed in that slice or carried by name to slice 22. A fix may touch only `maps/python.yaml`, `build/lang/python.py`, `tests/tools/test_lang_python.py` and the hand fixtures `tests/python/poi-*.py`, which every classification slice (13, 15–22) lists in its Exact files. A fix that would touch any other file becomes its own slice, recorded in `00-status.md` before work starts | red-team-4 finding 4 |
| C55 | current-Gate decision | resolved | Gate 4 | none | How Gate 4 applies the approved T7 row (red-team-4 finding 3) | T7's lines are spread over one hand fixture per role (`poi-sink.py`, `poi-source.py`, `poi-propagator.py`), because `test-rules.sh` pairs a hand fixture only with the rule file of the same role. The async alias line `asyncio.run(c)` is replaced by `asyncio.create_subprocess_exec(p)`: `asyncio.run` is an unlikely map entry, while `asyncio.subprocess.create_subprocess_exec` is a sink with alias `asyncio.create_subprocess_exec`, so the C43 alias shape is still exercised by a real rule | red-team-4 finding 3; Gate 4 QA round 1 (R7) |
| C56 | user clarification | resolved | Gate 4 | none | Which commits of pip and borg slice 3 pins (C6, C15; the full SHAs are chosen in the first corpus slice) | The heads that C6 was measured on (candidates-1.md): pip `892d13b34a20b3244a05d90622bbb5bf8e7ccf46` (2026-09-21) and borg `0dd454d7f8147e901ba8a20ea3fbb14891e4b23c` (2026-09-23) | user answer, Gate 4 grilling Q16 |
| C57 | current-Gate decision | resolved | Gate 4 | none | How the regress-level cases T21 (merge) and T33 (failure) are made testable (Gate 4 QA round 1, R3) | `corpus.py` takes `--config <yaml>` (default `corpus.yaml`) and `--corpus-dir <dir>` (default `corpus/`), added in slice 3. The Makefile passes the variables `CORPUS_YAML`, `CORPUS_DIR`, `PY_CORPORA` and `ORACLE_PIP` (default `.venv-oracle/bin/pip`) through. `tests/tools/test_regress.py` (run by `make oracle-test`; `corpus.py` always runs with the repo's `.venv` Python, which has PyYAML, while the oracle runs with `.venv-oracle`) builds a temporary clean git repo with the four T21 hostile names and a temporary corpus.yaml, then runs `make regress-python` with those overrides and a one-entry map. It asserts `refused-path=4` in the TOTAL suffix. It then reruns with `ORACLE_PIP` set to a stub whose `freeze` output changes between calls, and asserts that make exits non-zero and prints `error: .venv-oracle changed during regress` as its last error line. TOTAL lines printed before the final check may appear, because the second `pip freeze` runs after the whole Python loop, as the approved design places it | Gate 4 QA round 1 (R3); round 2 (R9) |
| C58 | current-Gate decision | resolved | Gate 4 | none | Where T27's Go comparison runs without breaking the no-corpus `make check` (Gate 4 QA round 1, R2) | Split in two. (1) In `make unit`, slice 11 runs `gosec_recall.py` once, BEFORE the rename, on a small synthetic Go fixture tree `tests/tools/fixtures/floor/go/` (three `//nolint:gosec` lines plus a `poi.jsonl`), and commits its output as `expected.txt`. `test_floor.py` then asserts that `floor.py` with default flags prints exactly that line; it also covers the Python same-line and `--allow-empty` cases. (2) The comparison on caddy is part of T1-regress: the gosec floor line is in the saved `scan-results/regress-before/` | Gate 4 QA round 1 (R2) |
| C59 | current-Gate decision | resolved | Gate 4 | none | T8's base/override and guard-through-another-entry cases need a pair that exists in the surface (Gate 4 QA round 2, R8 and Q2; round 4, R15) | `http.server.BaseHTTPRequestHandler.handle` is not an item: `handle` is declared only at `socketserver.BaseRequestHandler`, and C18 lists it there. T8's pair becomes `io.BufferedIOBase.read` and `http.client.HTTPResponse.read`. `http/client.pyi` declares `class HTTPResponse(io.BufferedIOBase, …)` with its own `def read` (L129, L148), and both ids are in the probe-2 union. Both entries are `source` (a response body is `network`, per the roles.yaml rules). `io.BufferedIOBase.read` takes `via: [ctor, typed, import]`; its guard modules are `io` plus the module of every public subclass (03-program-design.md L295; transitive, since `bases=` is walked to closure), `http.client` among them. Both guard cases are HAND-written, because the generator's imports come from `imports_for` and cannot be steered: (1) guard through a subclass module: a file whose imports are only `http.client`, with `def f(x): x.read()` annotated `io.BufferedIOBase.read` (reached only through the `http.client` guard) and not `http.client.HTTPResponse.read` (default `via`, no `import`); (2) prefix guard: a file importing `logging.handlers` and never `logging`, with `def g(lg): lg.info(m)` annotated `logging.Logger.info`, labelled sink/`log-write`, `via: import`. Each case needs its own file's import block, so each is its own hand fixture file: `tests/python/poi-source.guard.py` and `tests/python/poi-sink.prefix.py`. `test-rules.sh` pairs both with their role's rules through its `tests/<lang>/<base>.*` glob. `tests/tools/test_lang_python.py` tests `name_hits` directly: the prefix rule, and that the guard is checked against the whole file's imports (with `need=set()` and `file_imports={"http.client"}`, a `.read(` line returns `io.BufferedIOBase.read`) The seed has no `entrypoint` entry, so there is no `poi-entrypoint.py` | Gate 4 QA rounds 2 and 4; mypy 2.3.1 typeshed `http/client.pyi` |
| C66 | current-Gate decision | resolved | Gate 4 | none | What replaces C53 after slice 5's STOP (03-program-design.md C60–C64, the user's Q18 answer) | C53 stays the record of slice 5. Three slices are inserted before the shared layer, and the old slices 6–18 become 9–21: slice 6 fixes the oracle's f-string phantom sites (C61, T34); slice 7 classifies the ids pip and borg use under C64 and `schema/roles.yaml`, blind to receiver forms, and commits that before any mapped-set figure (T37); slice 8 re-measures on that mapped set with per-entry engine rules in the C33/C62 shapes and reports GO or STOP by the C60 rule (T38). The C62 shapes reach product code in slice 10 (T35, T36, T39) | 03-program-design.md C60–C64; evidence/slice-5.md; 00-status.md Q18 |
| C67 | current-Gate decision | resolved | Gate 4 | none | How slice 7's classification reaches `maps/python.yaml` without being re-decided | Slice 10's seed `maps/python.yaml` imports every decision of `evidence/entry-set-1.yaml` unchanged, as entries and exclusions, beside the seed entries its details list. For an id in both, `entry-set-1.yaml` decides role, facet or exclusion, and the seed list keeps only its `via` value (a shape choice, not a label), because C59's T8 guard cases depend on it. If `entry-set-1.yaml` EXCLUDES an id that C59 relies on (`io.BufferedIOBase.read`, `http.client.HTTPResponse.read`, `logging.Logger.info`), or labels it with a different role than C59's (source, source, sink), slice 10 stops and the main agent raises it with the user as a C59 change. Seed ids outside `entry-set-1.yaml` stay provisional and are reviewed with their modules in slices 13 and 15–21. The classification slices 13–20 keep those decisions; changing one needs a new C row stating the figures known when it was made (C64(4)) | 03-program-design.md C64(4) |
| C68 | user clarification | resolved | Gate 4 | none | How security review is run in slices 6–22 | By 03-program-design.md C65: a defect in a Gate 2 C13–C17 guarantee always blocks; beyond that, only an issue a pinned corpus can trigger by itself that runs corpus code, escapes confinement, corrupts an output or hides or invents a site in non-evasive code blocks; at most two security-review rounds per slice, after which non-correctness findings are recorded limits. Every security-review packet states this rule in its first round | user answer, 2026-09-24; 03-program-design.md C65 |
| C74 | current-Gate decision | resolved | Gate 4 | none | Where the approved Gate 3 amendment C69–C73 lands (slice 8's carried note) | Slice 10 builds C69–C71 and the one-rule-per-(entry, label) part of C72 into `lang/python.py`, adding T40, T41 and T42 to `tests/tools/test_lang_python.py` and the `tests/python/shapes/variable.py` and `attribute.py` fixtures, which are already in its exact files. Slice 11 adds `--timeout 0` to `scan.sh` in `SCAN_FILES` mode (T43, in `tests/tools/test_scan.py`) and the C69/C70 `forms_for` changes to `recall.py` (T25 extended). Slice 12 adds T22's `SCAN_SECONDS=1` case, run against a sleeping stub engine. Slice 12 also reads by hand C69's WRITE-role points in the Python `source-sink` lists; C69 names slice 11, but those lists first exist in slice 12. Slices 12–22 each record the pip and borg Python scan wall time against `SCAN_SECONDS`, which is the per-(entry, label) cost that C72 leaves to measurement. No slice is added, removed or reordered, and no exact file changes. C73 needs no slice. Rule chunking is not built (C72) | 03-program-design.md C69–C73, approved 2026-09-24 |
| C77 | current-Gate decision | resolved | Gate 4 | none | Where the approved C44 amendment (03-program-design.md C75–C76, 2026-09-25) is built | In a new slice 14, before the next classification slice. C75 changes `tools/oracle/python/resolve.py` and regenerates `coverage/python-api-surface.txt`, and both are outside C54's file list for classification slices, so C54 requires a slice of their own. The classification slices become 13 and 15–21, and the completion slice becomes 22. Slice 14 carries T44, T45, T46 and the updated T8. Its witness re-measures pip and borg under declaration order, because probe-6 was measured with the old sorted `bases=`. C54's per-slice rules apply to slices 15–22 unchanged | 03-program-design.md C75, C76; C54 |

| Slice | Outcome | Dependencies | Exact files | Direct witness | Test prerequisites | Temporary artifacts | Reviews | Visible review triggers |
|---|---|---|---|---|---|---|---|---|
| 1 | Tracer bullet: the pinned mypy resolves a fixture corpus to public stdlib ids. Details: [Slice 1](#slice-1-interfaces) | none (new code only) | `tools/oracle/python/requirements.txt`, `tools/oracle/python/resolve.py`, `tools/oracle/python/oracle.py`, `tests/python/oracle/basic/app.py`, `tests/tools/test_resolve.py`, `tests/tools/test_oracle_invariants.py`, `docs/plans/python-map/controls/unsafe/tools/oracle/python/c49_*.py`, `Makefile` (`oracle-venv`, `oracle-test`, `unit`; `clean` also removes `.venv-oracle`), `.gitignore` (adds `.venv-oracle/`) | `make oracle-venv oracle-test` prints `OK` for T11, T13, T14, T15 (the `any` and `unchecked` cases), T30 and T31. Today it fails with `No rule to make target 'oracle-venv'` | `make`, `python3`; network to PyPI for `make oracle-venv` and for T31 in every `make oracle-test` | none | security, code-review | TM1, TM2, TM8, TM12: the first code that runs mypy near untrusted input |
| 2 | The committed Python surface: `make surface-python` writes `coverage/python-api-surface.txt` from the pinned typeshed, for three platforms plus the removed modules. Details: [Slice 2](#slice-2-interfaces) | slice 1 (`resolve.build`, `check_pins`) | `build/surface_python.py`, `tools/oracle/python/resolve.py` (`Resolver.items`), `coverage/python-api-surface.txt`, `tests/tools/test_surface.py`, `Makefile` (`surface-python`) | `make surface-python oracle-test` prints `OK` for T9 and T10, and `grep -c 'aliases=.*os.path.join' coverage/python-api-surface.txt` prints at least `1`. Today the target does not exist | `make`, `grep`; the .venv-oracle environment from slice 1; network to PyPI (T31's pip dry-run install report, run by every make oracle-test) | none | code-review | C18, C43, C44: the item rule decides what "0 unreviewed" means |
| 3 | Pinned, verified, scoped corpora: `corpus.py` fetches pip and borg at full SHAs, refuses wrong or dirty trees, and lists only in-scope `.py` files; `limit.py` bounds a child's run. Details: [Slice 3](#slice-3-interfaces) | slice 1 (`make unit`) | `tools/corpus.py`, `tools/fetch-corpus.sh`, `tools/limit.py`, `corpus.yaml`, `tests/tools/test_corpus.py`, `tests/tools/test_limit.py`, `docs/plans/python-map/evidence/corpus-1.md` | `make unit` prints `OK` for T19, T20, T21 (the corpus cases) and T22 (the `limit.py` cases). Then `tools/fetch-corpus.sh` fetches pip and borg, and `corpus.py verify` exits 0 for each of pip, borg, caddy, filebrowser, gotify, memos, shiori, jinja and stapler, run with the repo's `.venv` Python. Today `tools/corpus.py` does not exist | `make`, `git`, `bash`, `python3`; the repo's .venv Python; network to GitHub for the fetch | none | security | TM4, TM6, TM7, TM10, TM13, TM14: every corpus byte enters through here |
| 4 | Oracle safety and receiver forms: shadowing, removed modules, platform branches, canary config, hostile paths and `--receiver-forms` all behave as designed. Details: [Slice 4](#slice-4-interfaces) | slices 1–3 | `tools/oracle/python/oracle.py`, `tools/oracle/python/resolve.py`, `tests/python/oracle/{canary,shadow,removed,platform,anytype}/`, `tests/tools/test_oracle.py` | `make oracle-test` prints `OK` for T12, T15–T18 and the oracle case of T21 (a fixture importing a symlinked `evil.py` adds no site). Today these tests do not exist | `make`, `git`, `python3`; the repo's .venv Python; the .venv-oracle environment from slice 1; network to PyPI (T31's pip dry-run install report, run by every make oracle-test) | none | security | TM1, TM3, TM9: the canary and follow-imports behaviour of mypy 2.3.1 is unmeasured until this runs |
| 5 | Feasibility decision (C20, C53): shape reach on the T7 lines, the real-corpus precision of `import`, and both ceilings per corpus are measured. The result is `GO` or `STOP`. Details: [Slice 5](#slice-5-interfaces) | slices 1–4 | `docs/plans/python-map/evidence/feasibility.py`, `docs/plans/python-map/evidence/feasibility-1.md`, `docs/plans/python-map/evidence/feasibility-probes/` | Run `feasibility.py` with the .venv-oracle Python. It prints, per corpus, `ctor+typed=<x>% +import=<y>%`, one match/no-match line per T7 fixture line, and each probed member name's corpus precision. `feasibility-1.md` then states `GO` or `STOP` by the C53 rule. Today neither file exists | `make`, `python3`, `git`; the repo's .venv Python (it runs corpus.py, which needs PyYAML); the pinned engine at ../opengrep/bin/opengrep (or the OPENGREP_BIN environment variable); the .venv-oracle environment from slice 1; pip and borg fetched and verified by slice 3 | `evidence/feasibility.py` and `evidence/feasibility-probes/` stay as evidence; no product code uses them | red-team | C20 stop rule; C48 precision floor on real code |
| 6 | The oracle stops reporting f-string phantom sites: mypy's synthesised `join`/`format` nodes are dropped, and real sites inside replacement fields stay (C61). Details: [Slice 6](#slice-6-interfaces) | slices 4, 5 | `tools/oracle/python/oracle.py`, `tests/tools/test_oracle.py`, `tests/python/oracle/fstring/`, `docs/plans/python-map/evidence/fstring-check.py` | `make oracle-test` prints `OK` for T34. Then the oracle runs on pip and borg (linux) before and after the change, and `.venv-oracle/bin/python docs/plans/python-map/evidence/fstring-check.py scan-results/fstring-before scan-results/fstring-after` shows that the removed rows are exactly `builtins.str.join`/`builtins.str.format` rows at an `ast.JoinedStr` or `ast.FormattedValue` position (about 875 and 1,135, feasibility-1.md) and that no other row changed. Today T34 does not exist | `make`, `python3`; the .venv-oracle environment from slice 1; the repo's .venv Python; pip and borg verified (slice 3); network to PyPI (T31, run by every make oracle-test) | `scan-results/fstring-before/` and `scan-results/fstring-after/` (the pip and borg linux TSVs), removed at the end of slice 6; `fstring-check.py` stays as evidence | code-review | C61: the ground truth every recall figure divides by |
| 7 | The ids pip and borg use are classified under C64 and `schema/roles.yaml`, without their receiver forms, and committed before any mapped-set figure exists (T37). Details: [Slice 7](#slice-7-interfaces) | slice 6 | `docs/plans/python-map/evidence/entry-ids.py`, `docs/plans/python-map/evidence/entry-set-1.yaml`, `docs/plans/python-map/evidence/check-entry-set.py` | `.venv/bin/python docs/plans/python-map/evidence/check-entry-set.py` exits 0 and prints `T37 ok`. It checks that every id `entry-ids.py` prints is classified; that every C64(1) item is excluded with the C64 reason and only C64(2)'s exceptions are mapped among `builtins`; that `entry-ids.py` prints ids only; that each decision on an owner in feasibility-1.md § Sensitivity (c)/(d) cites a go.yaml line or a roles.yaml rule id; and that `git log` puts the commit adding `entry-set-1.yaml` before any commit adding `feasibility-2.md`. Today none of these files exists | `python3`, `git`; the repo's .venv Python (PyYAML); the .venv-oracle environment; pip and borg verified | none | red-team | C64, T37: the goalpost guard |
| 8 | Feasibility re-measured on the mapped set: recall per mapped entry, engine-measured with hand rules in the C33 and C62 shapes, and `GO` or `STOP` by the C60 rule (T38). Details: [Slice 8](#slice-8-interfaces) | slice 7 | `docs/plans/python-map/evidence/remeasure.py`, `docs/plans/python-map/evidence/remeasure-probes/`, `docs/plans/python-map/evidence/feasibility-2.md` | `.venv-oracle/bin/python docs/plans/python-map/evidence/remeasure.py` prints, per corpus, `<corpus> mapped=<x>% members=<y>% excluded-rows=<n> (<share>%)`, the C48 table for every `via: import` entry, and `Verdict: GO` or `Verdict: STOP` by C60 (≥ 90% mapped-entry recall on pip AND borg). `feasibility-2.md` holds those lines (T38). `check-entry-set.py` prints `T37 ok` both before the run and after `feasibility-2.md` is committed, including the check that `entry-set-1.yaml` is unchanged since slice 7's completion commit. Today neither `remeasure.py` nor `feasibility-2.md` exists | `python3`, `git`; the pinned engine at ../opengrep/bin/opengrep (or OPENGREP_BIN); the repo's .venv Python; the .venv-oracle environment; pip and borg verified | `remeasure.py` and its probes stay as evidence; no product code uses them | red-team | C60: the Gate 1 bar on the mapped set; C48 |
| 9 | The shared layer is language-aware, and Go output is byte-identical. Details: [Slice 9](#slice-9-interfaces) | slice 8 = `GO` | `build/common.py`, `schema/map.schema.json`, `build/validate.py`, `build/fmt_map.py`, `build/coverage.py`, `build/generate.py`, `build/lang/go.py`, `tests/tools/test_common.py`, `tests/tools/test_fmt_map.py`, `tests/tools/test_validate.py` | `make check` passes and prints `OK` for T2–T5, and the saved pre-change `scan-results/regress-before/` diffed against a fresh run (regress output plus each Go corpus's `source-sink` and `source-sink-calls` lists) is empty (T1-regress). Today T2–T5 do not exist | `make`, `python3`, `go`, `git`, `jq`, `cmp`, `diff`, `bash`, `grep`; the repo's .venv Python; the pinned engine at ../opengrep/bin/opengrep (or the OPENGREP_BIN environment variable); `corpus/` with the Go corpora; the .venv-oracle environment from slice 1 | `scan-results/regress-before/`, removed at the end of slice 12: `regress.txt` (the full `make regress` output), plus `<corpus>.source-sink.txt` and `<corpus>.source-sink-calls.txt` for each Go corpus, written by `tools/compose.py` from that run's `poi.jsonl` (the Makefile discards them) | code-review | Go byte-identity rests on T1 and T1-regress alone |
| 10 | Python rules generate and self-test from a seed map, and the Go regress loop is kept to Go maps. Details: [Slice 10](#slice-10-interfaces) | slices 2, 9 | `build/lang/python.py`, `maps/python.yaml` (seed entries listed in the slice details), `tests/python/poi-sink.py`, `tests/python/poi-source.py`, `tests/python/poi-propagator.py`, `tests/python/poi-source.guard.py`, `tests/python/poi-sink.prefix.py`, `tests/tools/test_common.py`, `tests/tools/test_lang_python.py` (T8's name-group unit case; T35, T36, T39, T40, T41, T42 through `matching`), `tests/python/shapes/*.py`, `rules/python/`, `tests/python/generated/`, `coverage/python-coverage.json`, `Makefile` (`GO_MAPS`, `PY_MAPS`; the Go regress loop iterates `GO_MAPS`) | `make check` passes with `rules/python/` present, and `test-rules.sh` shows every Python rule `ok` (T6, T7, T8), and `make unit` prints `OK` for `tests/tools/test_lang_python.py`, which covers the C62 shapes (T35, T36, T39) and the C69–C72 shapes (T40, T41, T42). A fresh `make regress` diffed against `scan-results/regress-before/` is still empty. Today `rules/python/` does not exist | `make`, `python3`, `go`, `git`, `jq`, `cmp`, `diff`, `bash`, `grep`; the repo's .venv Python; the pinned engine at ../opengrep/bin/opengrep (or the OPENGREP_BIN environment variable); `corpus/` with the Go corpora (and pip and borg from slice 3 onward); the .venv-oracle environment from slice 1 | none | code-review | QA8–QA10: fixture annotation mechanics |
| 11 | Measurement tools speak Python: scan in file-list mode, feed, recall and floor, each tested on its own. Details: [Slice 11](#slice-11-interfaces) | slices 3, 4, 10 | `tools/scan.sh`, `tools/feed.py`, `tools/recall.py`, `tools/gosec_recall.py` → `tools/floor.py`, `tests/tools/test_scan.py`, `tests/tools/test_feed.py`, `tests/tools/test_recall.py`, `tests/tools/test_floor.py`, `tests/tools/fixtures/floor/go/`, `docs/TOOLING.md` | `make unit` prints `OK` for T23, T24, T25, T27 (the fixture part, C58) and T43, and a fresh `make regress` diffed against `scan-results/regress-before/` (with each Go corpus's `source-sink` and `source-sink-calls` output regenerated the same way) is empty (T1-regress for the changed Go-path tools). Today these tests do not exist | `make`, `python3`, `go`, `git`, `jq`, `cmp`, `diff`, `bash`, `grep`; the repo's .venv Python; the pinned engine at ../opengrep/bin/opengrep (or the OPENGREP_BIN environment variable); `corpus/` with the Go corpora (and pip and borg from slice 3 onward); the .venv-oracle environment from slice 1 | `tests/tools/fixtures/floor/go/` stays as a unit fixture; `tools/gosec_recall.py` becomes a one-line shim that runs `floor.py`, deleted in slice 12 | code-review, security | TM6, TM11: path handling and list expansion; TM5: `--timeout 0` |
| 12 | End-to-end Python regress: `make regress` measures pip and borg with the seed map, fails closed, and leaves Go unchanged. Details: [Slice 12](#slice-12-interfaces) | slice 11 | `Makefile` (`regress-go`, `regress-python`, target `SHELL`, `set -euo pipefail`, limit variables, `pip freeze` check, the `CORPUS_YAML`/`CORPUS_DIR`/`PY_CORPORA`/`ORACLE_PIP` variables of C57), `tests/tools/test_regress.py`, `tools/gosec_recall.py` (the slice 11 shim, deleted) | `make regress` prints a `TOTAL` line with the `; counted` suffix for pip and borg. The Go part diffed against `scan-results/regress-before/` (with each Go corpus's `source-sink` and `source-sink-calls` output regenerated the same way) is empty (T1-regress). `make oracle-test` passes `tests/tools/test_regress.py`, which covers T21 (the merge case, `refused-path=4`) and T33 (a changing `ORACLE_PIP` stub fails the run) per C57, and T22, both regress cases: (a) a failing scan stub stops `regress-go` with no TOTAL for that corpus; (b) `ORACLE_SECONDS=1` makes the Python oracle time out on the temporary repo (a one-file mypy build took about 2.4 s when the Gate 4 QA reviewer timed it; the witness itself fails if a build ever finishes under 1 s), and the run prints `error: <corpus>: oracle failed` and no TOTAL for that corpus; (c) with `OPENGREP_BIN` pointing at a stub that sleeps 30 s, then writes `{"results":[],"errors":[],"paths":{"scanned":[]}}` to the path after `--output` and exits 0 (so an unenforced limit makes the case fail), `SCAN_SECONDS=1` makes the Python scan of the temporary repo time out, so the scan step ends well before the stub's 30 s sleep would (the test times the scan step, not the whole `make` run), and the run prints `error: <corpus>: scan failed`, no TOTAL for that corpus, and leaves no `scan-results/<corpus>.json` (C72, TM5). Today there is no `regress-python` target. The main agent reads by hand every WRITE-role `variable`/`attribute` point in the pip and borg Python `source-sink` lists from `python3 tools/compose.py scan-results/<c>.poi.jsonl source-sink`, such as `sys.path`, `sys.modules`, `sys.meta_path`, `wfile` and `Popen.stdin`. This is C69's source-sink read-out: Python source-sink lists first exist in this slice, not in slice 11. Each Python scan's wall time on pip and borg is recorded in the slice evidence against `SCAN_SECONDS` (1800), measured by `SCAN_FILES=scan-results/<c>.files /usr/bin/time -p tools/scan.sh corpus/<c> rules/python` (C72, C74). | `make`, `python3`, `go`, `git`, `jq`, `cmp`, `diff`, `bash`, `grep`; the repo's .venv Python; the pinned engine at ../opengrep/bin/opengrep (or the OPENGREP_BIN environment variable); `corpus/` with the Go corpora (and pip and borg from slice 3 onward); the .venv-oracle environment from slice 1; network to PyPI (T31's pip dry-run install report, run by every make oracle-test) | `scan-results/regress-before/`, removed here; the `tools/gosec_recall.py` shim is deleted here | security | TM2, TM5, TM10: first end-to-end run over untrusted corpora |
| 13 | Classified: OS, process and files. Details: [Slice 13](#slice-13-interfaces) | slice 12 | `maps/python.yaml`, `rules/python/`, `tests/python/generated/`, `coverage/python-coverage.json`, `docs/plans/python-map/00-status.md` (C54 notes), `build/lang/python.py`, `tests/tools/test_lang_python.py`, `tests/python/poi-*.py` (only for a C54 fix) | Run with the repo's `.venv` Python, `build/coverage.py maps/python.yaml --list unreviewed` prints no id of this slice's modules. `make check` passes. `make regress` prints pip and borg TOTAL, and any C54 shortfall is recorded. The new source-sink hits are read and summarised in the commit message. Each Python scan's wall time on pip and borg is recorded in the slice evidence against `SCAN_SECONDS` (1800), measured by `SCAN_FILES=scan-results/<c>.files /usr/bin/time -p tools/scan.sh corpus/<c> rules/python` (C72, C74). | `make`, `python3`, `go`, `git`, `jq`, `cmp`, `diff`, `bash`, `grep`; the repo's .venv Python; the pinned engine at ../opengrep/bin/opengrep (or the OPENGREP_BIN environment variable); `corpus/` with the Go corpora (and pip and borg from slice 3 onward); the .venv-oracle environment from slice 1 | none | none | none |
| 14 | The C44 amendment is built: `bases=` in declaration order, override-aware receivers, and method constructors that never match their own assignment. pip and borg are re-measured. Details: [Slice 14](#slice-14-interfaces) | slice 13 | `tools/oracle/python/resolve.py`, `tests/tools/test_resolve.py`, `coverage/python-api-surface.txt`, `build/lang/python.py`, `tests/tools/test_lang_python.py`, `tests/python/shapes/*.py`, `tests/python/poi-*.py`, `rules/python/`, `tests/python/generated/`, `coverage/python-coverage.json` | `make oracle-test` prints `OK` and includes T46. `make surface-python` regenerates the surface. After `git show HEAD:coverage/python-api-surface.txt > /tmp/surface-head.txt`, the command `diff <(sed -E 's/bases=[A-Za-z0-9_.,]*/bases=X/' /tmp/surface-head.txt) <(sed -E 's/bases=[A-Za-z0-9_.,]*/bases=X/' coverage/python-api-surface.txt)` prints nothing, which means every field except `bases=` is identical. A per-class comparison (the main agent's scratch check) confirms that the set of classes in each `bases=` is the same at HEAD and after the change, so only the order moved. `make check` passes, and `make unit` prints `OK` for T44, T45 and the updated T8. T44's run prints the number of surface classes that use the MRO fallback and lists each one (expected 0). Before the first edit, the slice saves `scan-results/slice14-before/`: pip's and borg's `poi.jsonl`, `oracle.tsv` and `json` from a `make regress-python` at HEAD. After the change, `make regress` prints pip and borg TOTAL with found not lower than 1236 / 1273 and precision not lower than slice 13's 91.1% / 85.3%. For the per-site check, `evidence/probe-6/compare.py` is copied to `probe6/compare.py` at the repo root, which is the layout it resolves `ROOT` from. `scan-results/slice14-before/` is copied to `probe6/out/before/` and the new pip/borg outputs to `probe6/out/after/` (`<c>.oracle.tsv`, `<c>.json`, `<c>.poi.jsonl`). Then `BASE=before .venv/bin/python probe6/compare.py after` reports `lost true sites: 0` for pip and borg. A per-entry recall comparison is recorded, and the pip `wheel.py:274` `pathlib.Path.copy` point is gone. The new source-sink hits are read by hand. Each Python scan's wall time on pip and borg is recorded against `SCAN_SECONDS` (1800), measured by `SCAN_FILES=scan-results/<c>.files /usr/bin/time -p tools/scan.sh corpus/<c> rules/python`. Today `bases=` is sorted and T44–T46 do not exist | `make`, `python3`, `go`, `git`, `jq`, `cmp`, `diff`, `bash`, `grep`, `sed`; the repo's .venv Python; the pinned engine at ../opengrep/bin/opengrep (or the OPENGREP_BIN environment variable); `corpus/` with the Go corpora and pip and borg (make regress also runs regress-go); the .venv-oracle environment from slice 1; network to PyPI (T31's pip dry-run install report, run by every make oracle-test) | `scan-results/slice14-before/` (the HEAD pip/borg regress outputs) and `probe6/` at the repo root (the staged comparison script and its two output sets). Both are removed at the end of slice 14 and neither is committed | code-review | C75: MRO fidelity against mypy; C76: the self-assignment clause's binding |
| 15 | Classified: synchronous networking and mail. Details: [Slice 15](#slice-15-interfaces) | slice 14 | as slice 13 | as slice 13, for this slice's modules. Each Python scan's wall time on pip and borg is recorded in the slice evidence against `SCAN_SECONDS` (1800), measured by `SCAN_FILES=scan-results/<c>.files /usr/bin/time -p tools/scan.sh corpus/<c> rules/python` (C72, C74). | `make`, `python3`, `go`, `git`, `jq`, `cmp`, `diff`, `bash`, `grep`; the repo's .venv Python; the pinned engine at ../opengrep/bin/opengrep (or the OPENGREP_BIN environment variable); `corpus/` with the Go corpora (and pip and borg from slice 3 onward); the .venv-oracle environment from slice 1 | none | none | none |
| 16 | Classified: async and concurrency. Details: [Slice 16](#slice-16-interfaces) | slice 15 | as slice 13 | as slice 13, for this slice's modules. Each Python scan's wall time on pip and borg is recorded in the slice evidence against `SCAN_SECONDS` (1800), measured by `SCAN_FILES=scan-results/<c>.files /usr/bin/time -p tools/scan.sh corpus/<c> rules/python` (C72, C74). | `make`, `python3`, `go`, `git`, `jq`, `cmp`, `diff`, `bash`, `grep`; the repo's .venv Python; the pinned engine at ../opengrep/bin/opengrep (or the OPENGREP_BIN environment variable); `corpus/` with the Go corpora (and pip and borg from slice 3 onward); the .venv-oracle environment from slice 1 | none | none | none |
| 17 | Classified: data formats, parsers and archives. Details: [Slice 17](#slice-17-interfaces) | slice 16 | as slice 13 | as slice 13, for this slice's modules. Each Python scan's wall time on pip and borg is recorded in the slice evidence against `SCAN_SECONDS` (1800), measured by `SCAN_FILES=scan-results/<c>.files /usr/bin/time -p tools/scan.sh corpus/<c> rules/python` (C72, C74). | `make`, `python3`, `go`, `git`, `jq`, `cmp`, `diff`, `bash`, `grep`; the repo's .venv Python; the pinned engine at ../opengrep/bin/opengrep (or the OPENGREP_BIN environment variable); `corpus/` with the Go corpora (and pip and borg from slice 3 onward); the .venv-oracle environment from slice 1 | none | none | none |
| 18 | Classified: code loading, introspection and crypto. Details: [Slice 18](#slice-18-interfaces) | slice 17 | as slice 13 | as slice 13, for this slice's modules. Each Python scan's wall time on pip and borg is recorded in the slice evidence against `SCAN_SECONDS` (1800), measured by `SCAN_FILES=scan-results/<c>.files /usr/bin/time -p tools/scan.sh corpus/<c> rules/python` (C72, C74). | `make`, `python3`, `go`, `git`, `jq`, `cmp`, `diff`, `bash`, `grep`; the repo's .venv Python; the pinned engine at ../opengrep/bin/opengrep (or the OPENGREP_BIN environment variable); `corpus/` with the Go corpora (and pip and borg from slice 3 onward); the .venv-oracle environment from slice 1 | none | none | none |
| 19 | Classified: `encodings` (codec classes, mostly bulk exclusions). Details: [Slice 19](#slice-19-interfaces) | slice 18 | as slice 13 | as slice 13, for this slice's modules. Each Python scan's wall time on pip and borg is recorded in the slice evidence against `SCAN_SECONDS` (1800), measured by `SCAN_FILES=scan-results/<c>.files /usr/bin/time -p tools/scan.sh corpus/<c> rules/python` (C72, C74). | `make`, `python3`, `go`, `git`, `jq`, `cmp`, `diff`, `bash`, `grep`; the repo's .venv Python; the pinned engine at ../opengrep/bin/opengrep (or the OPENGREP_BIN environment variable); `corpus/` with the Go corpora (and pip and borg from slice 3 onward); the .venv-oracle environment from slice 1 | none | none | none |
| 20 | Classified: UI, terminal and media. Details: [Slice 20](#slice-20-interfaces) | slice 19 | as slice 13 | as slice 13, for this slice's modules. Each Python scan's wall time on pip and borg is recorded in the slice evidence against `SCAN_SECONDS` (1800), measured by `SCAN_FILES=scan-results/<c>.files /usr/bin/time -p tools/scan.sh corpus/<c> rules/python` (C72, C74). | `make`, `python3`, `go`, `git`, `jq`, `cmp`, `diff`, `bash`, `grep`; the repo's .venv Python; the pinned engine at ../opengrep/bin/opengrep (or the OPENGREP_BIN environment variable); `corpus/` with the Go corpora (and pip and borg from slice 3 onward); the .venv-oracle environment from slice 1 | none | none | none |
| 21 | Classified: the remaining 76 modules, named in the slice details. Details: [Slice 21](#slice-21-interfaces) | slice 20 | as slice 13 | as slice 13, for this slice's modules. Each Python scan's wall time on pip and borg is recorded in the slice evidence against `SCAN_SECONDS` (1800), measured by `SCAN_FILES=scan-results/<c>.files /usr/bin/time -p tools/scan.sh corpus/<c> rules/python` (C72, C74). | `make`, `python3`, `go`, `git`, `jq`, `cmp`, `diff`, `bash`, `grep`; the repo's .venv Python; the pinned engine at ../opengrep/bin/opengrep (or the OPENGREP_BIN environment variable); `corpus/` with the Go corpora (and pip and borg from slice 3 onward); the .venv-oracle environment from slice 1 | none | none | none |
| 22 | Complete: 0 unreviewed, recall ≥ 90% on pip and borg with the precision floor met, documented. Details: [Slice 22](#slice-22-interfaces) | slice 21 | `maps/python.yaml` (C48 reductions and carried C54 fixes), `build/lang/python.py`, `tests/tools/test_lang_python.py`, `tests/python/poi-*.py` (only for a C54 fix), `rules/python/`, `tests/python/generated/`, `coverage/python-coverage.json`, `docs/DECISIONS.md`, `docs/BASELINES.md`, `docs/ENGINE-NOTES.md`, `CLAUDE.md` | Run with the repo's `.venv` Python, `build/coverage.py maps/python.yaml` prints `unreviewed 0` (T28). `make regress` prints recall ≥ 90.0% on both pip and borg (T29), and every `via: import` entry has ≥ 90% precision wherever it has ≥ 10 points (T32). Each Python scan's wall time on pip and borg is recorded in the slice evidence against `SCAN_SECONDS` (1800), measured by `SCAN_FILES=scan-results/<c>.files /usr/bin/time -p tools/scan.sh corpus/<c> rules/python` (C72, C74). | `make`, `python3`, `go`, `git`, `jq`, `cmp`, `diff`, `bash`, `grep`; the repo's .venv Python; the pinned engine at ../opengrep/bin/opengrep (or the OPENGREP_BIN environment variable); `corpus/` with the Go corpora (and pip and borg from slice 3 onward); the .venv-oracle environment from slice 1 | none | qa | C2, C9, C48: the Gate 1 bar |

## Slice interface details
### Slice 1 interfaces
Uses: mypy 2.3.1 (`mypy.build.build`, `mypy.options.Options`, `mypy.nodes`), installed by `make oracle-venv` from `requirements.txt` with `--require-hashes --no-build-isolation --no-binary mypy`.
Changes:
- In the resolver: `resolve.check_pins`, `resolve.build` and `Resolver.site_id`.
- `oracle.py --root --files --platform`, emitting sites, `#file`, and the `#count any` and `#count unchecked` lines.
- Make targets `oracle-venv`, `oracle-test` and `unit`; `check` gains `unit`.
- `TYPESHED_SHA256` is filled in from the installed tree.

Design: 03-program-design.md `tools/oracle/python/resolve.py`, `tools/oracle/python/oracle.py`, `Makefile`, Invariants I2.
Acceptance: T11, T13, T14, T15 (`any`, `unchecked`) and T30; the T30 slice creates the C49 control files. Also T31.
Temporary behavior: the oracle does not yet count `shadowed`, `removed-module` or `not-in-surface`, and has no `--receiver-forms`. Slice 4 adds them.

### Slice 2 interfaces
Uses: `resolve.build` and `check_pins` from slice 1.
Changes:
- `Resolver.items`: the C18 item rule, the C28 kinds, C43 aliases and C44 bases/returns.
- The `build/surface_python.py` CLI and `make surface-python`.
- The committed surface file.

Design: 03-program-design.md `build/surface_python.py`, `Resolver`.
Acceptance: T9, T10.
Temporary behavior: none. No map or generator reads the surface until slice 10.

### Slice 3 interfaces
Uses: `git`, `corpus.yaml`.
Changes:
- `corpus.py fetch | verify | files --refused`, with `--config` and `--corpus-dir` (C57).
- `fetch-corpus.sh` becomes a wrapper around `corpus.py fetch`.
- New `limit.py`.
- `corpus.yaml`: every pin becomes the full SHA of the same commit, and pip and borg are added with `paths`/`exclude` at the C56 commits.
- `evidence/corpus-1.md` re-measures gate-2-qa N5 at the pins: pip's `distutils` use, borg's layout, and the `# nosec` count in scope.

Design: 03-program-design.md `tools/corpus.py`, `tools/limit.py`.
Acceptance: T19, T20, T21 (the corpus cases), T22 (the `limit.py` cases), and `verify` for all nine corpora in corpus.yaml.
Temporary behavior: none.

### Slice 4 interfaces
Uses: slices 1–3.
Changes:
- The oracle's `shadowed`, `removed-module` and `not-in-surface` counts.
- `--receiver-forms`, with the `guarded` column.
- The real-path guard on `--files`.
- The C39 `follow_imports` behaviour, asserted.

Design: 03-program-design.md `oracle.py` (receiver-form table), C38, C39.
Acceptance: T12, T15–T18, T21 (the oracle case).
Temporary behavior: none.

### Slice 5 interfaces
Uses:
- `oracle.py --receiver-forms` on the verified, scoped pip and borg, three platforms each, merged with `LC_ALL=C sort -u`.
- `limit.py`.
- `corpus.py files` lists, passed to the engine as explicit file arguments without shell expansion.
- Hand-written Opengrep rules in the C33, C43 and C44 shapes.

Changes: no product code. It produces `evidence/feasibility-1.md` (C53), which holds:
1. The match/no-match result on the engine for every T7 line: the probe-3 forms, `open(p).read()`, `open(p, "rb").read()`, `eval(s)`, `os.path.join(a)`, `asyncio.create_subprocess_exec(p)`, `conn.cursor().execute(q)`, and the local-`open` decoy.
2. Per corpus, the site share per receiver form, over every `method`/`attribute`/`property` item.
3. The `ctor`+`typed` ceiling, counting only receiver forms whose T7 lines matched.
4. For the member names that make up the guarded `import`-only share, the hand name-plus-guard rule's points and its over-match against the merged oracle TSV, per corpus.
5. The `+import` ceiling, counting only names with corpus precision ≥ 90% wherever they have ≥ 10 points.
6. The verdict, `GO` or `STOP`.

Design: 03-program-design.md T7, T26, C47, C48; C51, C53.
Acceptance: T26 and T7 (hand-rule form). On `STOP`, the plan halts here and the main agent reopens Gate 1 with the user.
Temporary behavior: `feasibility.py` and the probe fixtures are evidence only.

### Slice 6 interfaces
Uses: slice 4's oracle (`Sites`, the category logic) and mypy 2.3.1's f-string lowering (`fastparse.visit_JoinedStr`, `visit_FormattedValue`).
Changes: `oracle.py` recognises the two synthesised nodes by their receiver string and their `ast.JoinedStr`/`ast.FormattedValue` position (03-program-design.md C61) and emits neither a site nor a `#count` for them. Nothing else changes.
Design: 03-program-design.md C61, the oracle.py category list.
Acceptance: T34, plus the before/after pip and borg check in the row.
Temporary behavior: none. slice 4's figures (site rows 5,718 / 6,411) carry the phantom rows; slice 8 is the first figure without them.

### Slice 7 interfaces
Uses: the fixed oracle (slice 6) on pip and borg, three platforms merged; the committed surface; `schema/roles.yaml`; `maps/go.yaml` for precedent.
Changes: no product code.
- `entry-ids.py` prints the distinct oracle ids of pip and borg, one per line, sorted, with no receiver form, count, corpus or ceiling column.
- `entry-set-1.yaml` classifies every such id in the `maps/` entry/exclusion format: C64(1) exclusions, C64(2) mappings, and every other id decided one by one under `schema/roles.yaml`, citing a go.yaml line where an analogue exists (C64(3)).
- `check-entry-set.py` is the T37 checker.
The classifier works from the id list, the surface and the rules only. It does not open `feasibility-1.md`'s form tables, the scan caches, or any per-id count while classifying.
Design: 03-program-design.md C64, T37.
Acceptance: T37.
Temporary behavior: `entry-set-1.yaml` is evidence until slice 10 imports it into `maps/python.yaml` (C67).

### Slice 8 interfaces
Uses: `entry-set-1.yaml` (slice 7); the fixed oracle; `corpus.py files`; `limit.py`; the pinned engine.
Changes: no product code. `remeasure.py` writes one hand rule per mapped entry in the C33 shapes as amended by C62 (qualified, `ctor`, short-name `typed`, the literal branch for mapped `str` members, the `M.v.m`/`M.T.m` branches, and `import` only for entries marked `via: import`). It runs them on pip's and borg's `.files` under `limit.py` and scores each point against the merged oracle TSV with recall.py's line-span rule and the approved Gate 3 Python form mapping (03-program-design.md `tools/recall.py` section: `function`, `class`, `method` → `call`; `variable`, `alias`, `attribute`, `property` → `ref`, or `write` for WRITE roles), which the committed `forms_for` does not have yet (slice 11). A `via: import` entry below the C48 floor (under 90% precision on a corpus where it has ≥ 10 points) is scored WITHOUT its `import` branch, and the recall that costs is reported per entry. It prints and writes to `feasibility-2.md`:
1. per corpus, the TOTAL recall over mapped entries;
2. recall over mapped member entries alone, with each member entry's shortfall;
3. the excluded ids' oracle rows and their share of the corpus;
4. the C48 table for every `via: import` entry (precision wherever it has ≥ 10 points), and for each entry below the floor, the recall lost by dropping its `import` branch;
5. the verdict by C60: `GO` only at ≥ 90% TOTAL on pip AND on borg.
Before computing anything and again after writing `feasibility-2.md`, slice 8 runs `check-entry-set.py`. By then `feasibility-2.md` exists, so T37's ordering clause can fail. The checker also requires that `git diff --quiet <slice-7 completion commit> -- docs/plans/python-map/evidence/entry-set-1.yaml` succeeds, so the file is unchanged since slice 7 completed; slice 7's proof line in `00-status.md` records that commit.
Design: 03-program-design.md C60, C62, T38, C48.
Acceptance: T38. On `STOP`, the plan halts here and the main agent reopens Gate 1 with the user before any further classification (C60).
Temporary behavior: `remeasure.py` and its probes are evidence only.

### Slice 9 interfaces
Uses: the Go maps and surfaces as they are today, and the `make regress` output saved before the first edit.
Changes:
- `common.py`: `split_api`, `vkey`, `excluded_by`, `glob_covers`, `pkg_of_pattern`, `surface_header`, `NAME_KINDS` and `Sym.owner`.
- The schema: `if/then/else`.
- `validate.py`: the `via` check and `glob_covers`.
- `fmt_map.py` and `coverage.py`: they use the surface's packages.
- `generate.py`: `lg.EXT`, `lg.BASE_SURFACE`, two-pass fixtures, and `role_apis` as a dict.
- `lang/go.py`: `EXT`, `BASE_SURFACE`, `VIA_ENUM`, `by_name`, `name_hits`, and `synth(..., file_imports=None)`, with L361 using `.keys()`.

Design: 03-program-design.md `build/common.py`, schema, `fmt_map.py`, `generate.py`, the `lang/<lang>.py` contract.
Acceptance: T1, T1-regress, T2, T3, T4, T5.
Temporary behavior: `lang.python` does not exist yet, and neither does a Python map, until slice 10.

### Slice 10 interfaces
Uses: the slice 9 contract and the slice 2 surface.
Changes:
- `build/lang/python.py` implements the full contract.
- The Makefile gains `GO_MAPS` and `PY_MAPS`, selected by each map's `lang`, and the existing Go regress loop iterates `GO_MAPS`. Without this, the Go loop would run the Python map through `overlay.py` and `recall.py`.
- A seed `maps/python.yaml`, labelled by the `schema/roles.yaml` rules and the D18 precedent (Go labels `filepath.Join` propagator, `os.ReadFile` sink plus source, `os.Open` sink):
  - sink: `subprocess.run`, `asyncio.subprocess.create_subprocess_exec` (alias `asyncio.create_subprocess_exec`), `builtins.eval`, `builtins.open` (the path argument), `zipfile.ZipFile.open`, `pathlib.Path.open`, `sqlite3.Connection.execute` and `sqlite3.Cursor.execute` (both `via: import`);
  - source: `io.TextIOBase.read`, `io.BufferedIOBase.read` (`via: [ctor, typed, import]`, C59), `io.RawIOBase.read`, `http.client.HTTPResponse.read`;
  - propagator: `posixpath.join`, `ntpath.join` (alias `os.path.join`);
  - sink/`log-write`: `logging.Logger.info` (`via: import`), exercised by the hand fixture `tests/python/poi-sink.prefix.py`, which imports `logging.handlers` and never `logging` (C59).
- One hand fixture per role that the seed uses: `tests/python/poi-{sink,source,propagator}.py`, plus the two guard-case files `poi-source.guard.py` and `poi-sink.prefix.py` (C59). Each holds the T7 and T8 lines for its role's entries.
- The C62 shapes in `matching` (03-program-design.md C62(1)–(4)), and the import of `evidence/entry-set-1.yaml` into the seed map (C67).
- The C69–C71 shapes, with one rule body per (entry, label) (C72): bare `M.N` for `variable`/`alias` in every role; bare `$X.m` for a WRITE-role `attribute`/`property`; no `import` branch, no `member` tuple and no `builtins` method constructor for `builtins`-owned members. `synth` and `name_hits` follow the same rules (C74).
- The seam for T35, T36 and T39 is `tests/tools/test_lang_python.py`. It builds synthetic entries for `builtins.open`, `builtins.str.format`, `os._Environ.get`, `pathlib.Path.home` and `bytes.fromhex` (independent of slice 7's labels), writes their `matching` rules to a temporary file, and runs the pinned engine on hand fixtures `tests/python/shapes/*.py`. Those fixtures hold the T35 lines (the D1–D5 decoys, a class with `def open(self)` calling `open(p)` in it and in a later method, and copies of borg `legacy/repository.py` 442, 506 and 633 in their class context), the T36 lines and the T39 lines.

Design: 03-program-design.md `build/lang/python.py`, C33, C43, C44, `by_name`/`name_hits`, `synth`.
Acceptance: T6, T7, T8, T35, T36, T39, T40, T41, T42; and `make regress` still diffs empty against `scan-results/regress-before/`.
Temporary behavior: seed labels for ids outside `entry-set-1.yaml` are provisional. They are reviewed again with their modules, in slices 13, 15, 16, 17 and 21. The imported `entry-set-1.yaml` decisions are kept (C67). Every other item stays unreviewed until its slice.

### Slice 11 interfaces
Uses: slices 3, 4 and 10.
Changes:
- `scan.sh`: the `SCAN_FILES` mode, which passes `--timeout 0` to the engine (C72).
- `feed.py`: the Python branches.
- `recall.py`: Python kinds with the C69/C70 forms (`variable`/`alias` score `{ref, call}` plus `write` in a WRITE role; a WRITE-role `attribute`/`property` scores `{ref, write}`), `#count` handling for all nine categories (03-program-design.md C36 as amended by C63(5)), and exits 2 and 3.
- `floor.py`: the rename, with flags.
- `docs/TOOLING.md` documents them.

Design: 03-program-design.md `scan.sh`, `feed.py`, `recall.py`, `floor.py`.
Acceptance: T23, T24, T25, T27 (the fixture part, C58), T43, and T1-regress. The caddy part of T27 is part of that diff.
Temporary behavior: the Makefile still calls `tools/gosec_recall.py` by its old name until slice 12, so slice 11 keeps a one-line `gosec_recall.py` shim that runs `floor.py`. Slice 12 removes it.

### Slice 12 interfaces
Uses: slice 11's tools.
Changes, all in the Makefile:
- `regress: regress-go regress-python`;
- a target-specific `SHELL := bash` for both;
- recipes that begin `set -euo pipefail;`, with explicit per-step errors;
- the limit variables;
- the Python loop from the call stack, including the `pip freeze` before/after check;
- the Go loop calls `floor.py`, and the `gosec_recall.py` shim is deleted.

Design: 03-program-design.md `Makefile`, the call stack.
Acceptance: T1-regress, T21 (the merge case), T22 (the regress cases (a)–(c)), T33, all through `tests/tools/test_regress.py` except T1-regress (C57).
Temporary behavior: pip and borg recall is measured with the seed map only, so it is low by design until slice 22.

### Slice 13 interfaces
Uses: the full pipeline (slices 1–12).
Changes: `maps/python.yaml` entries and exclusions, with their generated outputs; C54 notes in `00-status.md`. Modules (2,303 items): `builtins`, `os`, `posixpath`, `ntpath`, `genericpath`, `subprocess`, `shutil`, `io`, `pathlib`, `tempfile`, `glob`, `fnmatch`, `sys`, `signal`, `stat`, `fcntl`, `select`, `selectors`, `pty`, `resource`, `pwd`, `grp`, `mmap`, `posix`, `nt`, `filecmp`, `fileinput`, `linecache`, `atexit`, `errno`, and `pipes` (removed).
Design: the `schema/roles.yaml` classification rules; D18 and D22 labelling precedent.
Acceptance: none of this slice's module ids is unreviewed; `make check` passes; `make regress` passes with C54 recorded; the new `source-sink` hits are read by hand.
Temporary behavior: none.

### Slice 14 interfaces
Uses: the slice 13 map and the full pipeline (slices 1–13).
Changes:
- `resolve.py` `_bases`: keeps declaration order, omits `builtins.object`, replaces a private base in place by its own ordered public bases, and keeps the first occurrence (C75). `tests/tools/test_resolve.py` gets T46.
- `coverage/python-api-surface.txt`, regenerated by `make surface-python`. Only the order inside `bases=` changes.
- `build/lang/python.py`:
  - `Index.mro(S)`, which is C3 over `bases=`, with the left-to-right depth-first fallback that keeps each class's last occurrence and is reported per class;
  - `Index.receivers(T, m)`;
  - `Index.ctors(T, m)` and `Index.typed_holders(T, m)`;
  - the receiver sets in the `typed` branches and on the fixture side (C75);
  - on each method-constructor assignment branch, `pattern-not-inside: $X = $R.n(...)` (C76).
- `tests/tools/test_lang_python.py` gets T44 and T45. `tests/python/shapes/override.py` and `method_ctor_self.py` are new.
- `tests/python/poi-*.py`: annotations are removed only where a rule no longer fires under C75/C76. The expected list is probe-6's adopted variant, `evidence/probe-6/results/v1s/fixture_diff.txt`: `io-IOBase-read` and `io-RawIOBase-read` on L19, 25, 31, 36 and 52, and `io-IOBase-read` and `typing-IO-read` on L44. It is not `fixtures_12.diff`, which belongs to the rejected v12 variant. T8's `open(p).read()` case now expects `io.TextIOBase.read`, `io.BufferedIOBase.read` and `io.FileIO.read`, and not `io.RawIOBase.read`.
- The rules, fixtures and coverage are regenerated.

Design: 03-program-design.md C75, C76, § `matching` ("Amended by C75 and C76"), the `bases=` line, T8, T44, T45, T46. Evidence: evidence/probe-6.md; its `probe-6/python.py.diff` is a reference implementation behind a `PROBE6` switch, not product code.
Acceptance: T8, T44, T45, T46; `make check`; `make oracle-test`; `make regress`, with no true site lost against slice 13 and precision not lower; the new source-sink hits are read by hand.
Temporary behavior: none.

### Slice 15 interfaces
Uses and Design: as slice 13.
Changes: modules (2,682 items) `socket`, `ssl`, `http`, `urllib`, `ftplib`, `smtplib`, `imaplib`, `poplib`, `socketserver`, `wsgiref`, `xmlrpc`, `email`, `mailbox`, `mimetypes`, `ipaddress`, `webbrowser`, `netrc`; removed: `nntplib`, `telnetlib`, `smtpd`, `cgi`, `cgitb`.
Acceptance: as slice 13.
Temporary behavior: none.

### Slice 16 interfaces
Uses and Design: as slice 13.
Changes: modules (961 items) `asyncio`, `concurrent`, `multiprocessing`, `threading`, `queue`, `sched`, `contextvars`; removed: `asyncore`, `asynchat`.
Acceptance: as slice 13.
Temporary behavior: none.

### Slice 17 interfaces
Uses and Design: as slice 13.
Changes: modules (2,488 items) `xml`, `pyexpat`, `json`, `pickle`, `pickletools`, `copyreg`, `marshal`, `shelve`, `dbm`, `sqlite3`, `csv`, `configparser`, `plistlib`, `tomllib`, `zipfile`, `tarfile`, `zlib`, `gzip`, `bz2`, `lzma`, `compression`, `base64`, `binascii`, `struct`, `codecs`, `html`, `quopri`; removed: `xdrlib`, `uu`, `mailcap`.
Acceptance: as slice 13.
Temporary behavior: none.

### Slice 18 interfaces
Uses and Design: as slice 13.
Changes: modules (2,191 items) `importlib`, `ast`, `inspect`, `types`, `runpy`, `code`, `codeop`, `pdb`, `bdb`, `ctypes`, `pkgutil`, `dis`, `trace`, `traceback`, `gc`, `sysconfig`, `site`, `zipimport`, `compileall`, `py_compile`, `hashlib`, `hmac`, `secrets`, `random`, `getpass`, `uuid`; removed: `imp`, `distutils`, `lib2to3`, `crypt`, `spwd`, `nis`.
Acceptance: as slice 13.
Temporary behavior: none.

### Slice 19 interfaces
Uses and Design: as slice 13.
Changes: module `encodings` (1,732 items).
Acceptance: as slice 13.
Temporary behavior: none.

### Slice 20 interfaces
Uses and Design: as slice 13.
Changes: modules (2,111 items) `tkinter`, `turtle`, `curses`, `termios`, `tty`, `readline`, `rlcompleter`, `wave`, `winsound`, `colorsys`; removed: `msilib`, `ossaudiodev`, `audioop`, `aifc`, `sunau`, `sndhdr`, `imghdr`, `chunk`, `tkinter.tix`.
Acceptance: as slice 13.
Temporary behavior: none.

### Slice 21 interfaces
Uses and Design: as slice 13.
Changes: these modules (3,244 items): `logging`, `unittest`, `decimal`, `typing`, `optparse`, `collections`, `calendar`, `sre_constants`, `datetime`, `winreg`, `re`, `token`, `doctest`, `argparse`, `platform`, `math`, `operator`, `time`, `weakref`, `sre_parse`, `enum`, `symtable`, `tracemalloc`, `syslog`, `pstats`, `string`, `modulefinder`, `statistics`, `cmd`, `difflib`, `unicodedata`, `cmath`, `contextlib`, `gettext`, `reprlib`, `shlex`, `textwrap`, `stringprep`, `msvcrt`, `functools`, `dataclasses`, `typing_extensions`, `locale`, `venv`, `array`, `itertools`, `pyclbr`, `tokenize`, `opcode`, `profile`, `numbers`, `cProfile`, `annotationlib`, `zoneinfo`, `heapq`, `fractions`, `warnings`, `pprint`, `abc`, `faulthandler`, `graphlib`, `timeit`, `xxlimited`, `bisect`, `tabnanny`, `getopt`, `keyword`, `sre_compile`, `copy`, `zipapp`, `nturl2path`, `this`, `pydoc_data`, `ensurepip`, `antigravity`, `pydoc`. Any module the slice 2 surface holds but this plan does not name also goes here, and is listed in `00-status.md`.
Acceptance: as slice 13.
Temporary behavior: none.

### Slice 22 interfaces
Uses: slices 1–21.
Changes:
- Every `via: import` entry below the C48 floor on either corpus is reduced to `ctor`+`typed`, and the recall lost is reported.
- Any C54 shortfall carried by name is resolved.
- Docs:
  - `DECISIONS.md` gets D24 (the Python map);
  - `BASELINES.md` gets the Python rows;
  - `ENGINE-NOTES.md` gets the Python shapes (probe-3);
  - `CLAUDE.md` gets the current state.

Design: 03-program-design.md T28, T29, T32; C48.
Acceptance: T28, T29, T32.
Temporary behavior: none.

## Reopening after slice 5 (2026-09-24)

Slice 5 said STOP (evidence/slice-5.md). The user chose A1+A2 (Q18), and Gate 3 was re-approved on 2026-09-24 with C60–C65. This revision:
- inserts slices 6–8 (C66);
- renumbers the old slices 6–18 as 9–21, updating every reference in this document;
- routes slice 7's classification into the seed map (C67);
- applies the user's review-scope rule (C68).

Slices 1–5 are unchanged and stay done.

`sf-red-team`: not triggered for this revision. The three inserted slices carry out Gate 3 C60–C64, which red-team-3b already challenged, and the A2 conditions, which the slice-5 red-team set (feasibility-1.md § Ways forward). The rest is renumbering and routing that Gate QA checks. The one open uncertainty is the GO/STOP result itself, and slice 8 measures that under the red-team review in its row.

## Reopening after slice 9 (2026-09-24)

Gate 3 was re-approved on 2026-09-24 with the amendment C69–C73, which slice 8's red-team carried forward. This revision routes the amendment into the existing slices (C74):
- slice 10 builds the shapes, with T40–T42;
- slice 11 builds the `--timeout 0` scan (T43) and the recall forms (T25 extended);
- slice 12 adds T22's `SCAN_SECONDS=1` case, against a sleeping stub engine, and reads the WRITE-role points in the Python `source-sink` lists;
- slices 12–22 record the Python scan wall time on pip and borg (renumbered after slice 13).

No slice is added, removed or reordered, and no exact file changes. Witnesses 12–22 (as renumbered after slice 13) gain a timing line, and witness 12 gains a hand-read (Gate 4 QA round 1). Slices 1–9 stay done.

`sf-red-team`: not triggered for this revision. The amendment was challenged at Gate 3 by red-team-3c, and its threat model is threat-model-3b. This revision only assigns the approved tests to the slices whose exact files already hold them, which Gate QA checks.

## Reopening after slice 13 (2026-09-25)

Gate 3 was re-approved on 2026-09-25 with the C44 amendment C75–C76, which the user asked for after slice 13's findings. This revision:
- inserts slice 14, which builds C75–C76, carries T44–T46 and the updated T8, and re-measures pip and borg (C77);
- renumbers the old slices 14–21 as 15–22, and updates every reference above this section. The sections "Reopening after slice 5" and "Reopening after slice 9" keep the numbers they had when written, except where they state a rule for later slices.

Slices 1–13 are unchanged and stay done. This is not pure routing, because a slice is added and exact files change, so it gets the full Gate 4 cycle (the working agreement "light Gate 4 routing" does not apply).

`sf-red-team`: not triggered for this revision. C75–C76 were challenged at Gate 3 by red-team-3d, whose BLOCKER is already folded into C75, and modelled by threat-model-3c. This revision adds one slice with that design's files and tests, and renumbers. Gate QA checks both.
