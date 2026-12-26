# Slices: Python surface gaps
## Clarifications and decisions
| ID | Class | Status | Owning Gate | Target Gate | Question or disposition | Selected value or policy | Decision source |
|---|---|---|---|---|---|---|---|
| C23 | current-Gate decision | resolved | Gate 4 | none | What the tracer bullet is | The superset check, `rule-superset.py`, comes first. It is a working caller of `lang.python.Index` and the pinned engine. Its `--self-test` (T52a) and an identity run (88fa712 against itself: exit 0, 0 allowances) prove the check before the surface changes, so slice 2's witness rests on a tool that has already been run | 03-program-design.md (rule-superset.py, T52a/T52b) |
| C24 | current-Gate decision | resolved | Gate 4 | none | How the surface change is cut (Gate 2 Flow; red-team-1 F4: resolver, builder, regenerated surface and the T9/T15/T46 updates land in one commit, or `recall.py` exits 3 and `test_committed_surface_matches` fails) | One slice (2), one commit, holds `resolve.py`, `surface_python.py`, the Makefile, the three test files, the `oracle.py` docstring, the regenerated surface and the outputs regenerated with `maps/` unchanged. Its first step is C22's full 18-build run with `--keep`. A missing committed id or a `MergeError` stops the slice and returns the case to Gate 3 | 02-architecture.md Flow; 03-program-design.md C22; evidence/red-team-1.md F4 |
| C25 | current-Gate decision | resolved | Gate 4 | none | How the new items (about 800; the exact count is known only after slice 2) are split for classification | By the id's last dotted part. Slice 3: every unreviewed id whose last part does not start with `_` (removed members, 3.15 additions, re-owned members, the unlinked win32 duplicate). Slice 4: every unreviewed id whose last part starts with `_` (C14's private module-level names, and any new private class whose own name starts with `_`), which leaves 0 unreviewed. A private class reached only in older versions whose own name is public (e.g. `_typeshed.wsgi.ErrorStream`) and its members fall in slice 3. The split can be computed from `coverage.py --list unreviewed` alone. Slice 2 records both counts. If either exceeds about 2,500 ids (python-map's largest classification slices were 2,303–3,244), slice 2's completion stops and Gate 4 is reopened to split it; Engineering does not re-slice | evidence/probe-1.md §2–§3; python-map slice sizes (python-map 04-slices.md C50) |
| C26 | current-Gate decision | resolved | Gate 4 | none | Where Gate 3 QA's non-blocking notes N5–N7 land | N5 (the unlinked win32 `WindowsProactorEventLoopPolicy` duplicate may give one spelling two items): slice 2 greps the regenerated surface and records the result in slice-2.md; slice 3 classifies both items. N6 (T52a's synthetic `s` has no subclasses, returners or typed holders): slice 1 builds its fixtures that way and says so in the self-test. N7 (round 3's fixes not listed in 03-program-design.md): recorded in `00-status.md` notes, because 03 is approved and is not edited | gate-3-qa.md round 4 |
| C27 | current-Gate decision | resolved | Gate 4 | none | How classification slices are held to the Gate 1 bar as they go (python-map C54) | Slices 2, 3 and 4 run `make regress` and read pip and borg TOTAL, and each new `source-sink` hit is read by hand and summarised in the commit message. Recall ≥ 90.0% on both corpora is part of each of these slices' witness, so a shortfall fails the slice. In slices 3–4 it is fixed in that slice by a `maps/python.yaml` change; if it needs code, the slice stops and Gate 4 is reopened. In slice 2, which leaves `maps/` unchanged (C24), a shortfall stops the slice and Gate 4 is reopened. Nothing is carried to slice 5 | 01-product.md C3; python-map C54 |

| Slice | Outcome | Dependencies | Exact files | Direct witness | Test prerequisites | Temporary artifacts | Reviews | Visible review triggers |
|---|---|---|---|---|---|---|---|---|
| 1 | The superset check runs: its self-test passes, and 88fa712 against itself shows no loss. Details: [Slice 1](#slice-1-interfaces) | `lang.python.Index` and `common.load_surface` (existing); the pinned engine (existing) | `docs/plans/python-surface-gaps/evidence/rule-superset.py` (new), `docs/plans/python-surface-gaps/evidence/slice-1.md` (new) | Run the commands in [Witness commands, slice 1](#witness-commands) from the repository root. (1) The self-test exits 0 and prints each T52a case as passed; it fails today, because the file does not exist. (2) The identity run exits 0 and prints `allowances: 0`, with Part 1 and Part 2 counts above 0 (it did work) | `rm`, `mkdir`, `git`, `tar`; the repo's .venv Python; the pinned engine at ../opengrep/bin/opengrep (or the OPENGREP_BIN environment variable). No typechecker: the project has none (python-map ran none) | `/tmp/sg-old/` | code-review | none |
| 2 | The surface is the union of 3.10–3.15 on three platforms, with private module-level names; every committed id stays; existing rules lose nothing but C11's. Details: [Slice 2](#slice-2-interfaces) | slice 1 (`rule-superset.py`) | `tools/oracle/python/resolve.py`, `build/surface_python.py`, `tools/oracle/python/oracle.py` (docstring), `Makefile`, `tests/tools/test_surface.py`, `tests/tools/test_resolve.py`, `tests/tools/test_oracle.py`, `coverage/python-api-surface.txt`, `rules/python/`, `tests/python/generated/`, `coverage/python-coverage.json`, `docs/plans/python-surface-gaps/evidence/slice-2.md` (new) | Run the commands in [Witness commands, slice 2](#witness-commands) from the repository root. (1) `make surface-python` exits 0; this is C22's first step, and a `--keep` or `MergeError` failure stops the slice. (2) The id count prints 3; it prints 0 today. (3) `make oracle-test` passes, including T9, T10, T15, T46, T47a–d, T48, T49a–c, T50a–c and T51. (4) `make generate` and `make check` pass. (5) The T52b run exits 0 and prints the allowance `(importlib.resources.abc.Traversable.joinpath, importlib.resources.simple.ResourceContainer)`. (6) `make regress` prints pip and borg TOTAL, recall ≥ 90.0% on both, and each new `source-sink` hit is read by hand. slice-2.md records the C25 counts, the N5 grep and its lines, the `removed=3.15` count, the wall times of `make surface-python` and `make oracle-test`, and the peak memory of `make surface-python` | `make`, `python3`, `go`, `git`, `jq`, `cmp`, `diff`, `bash`, `grep`, `rm`, `mkdir`, `tar`, `cut`; the repo's .venv Python; the .venv-oracle environment (`make oracle-venv`); the pinned engine at ../opengrep/bin/opengrep (or the OPENGREP_BIN environment variable); `corpus/` with the Go corpora and pip and borg (`make regress`); network access to PyPI for `make oracle-test`'s regress tests; the system's /usr/bin/time (BSD; its -l option reports peak memory) for the recorded measurement. No typechecker: the project has none | `/tmp/sg-old/` | code-review, adversarial | C18 fold and C14 admission (Gate 3 Least confident 1–2); build time and memory are estimates (Least confident 3) |
| 3 | Classified: every new id whose last part does not start with `_`. Details: [Slice 3](#slice-3-interfaces) | slice 2 | `maps/python.yaml`, `rules/python/`, `tests/python/generated/`, `coverage/python-coverage.json`, `docs/plans/python-surface-gaps/evidence/slice-3.md` (new) | Run the commands in [Witness commands, slice 3](#witness-commands) from the repository root. (1) The remaining-count prints 0; at the slice's start (after slice 2) it prints the slice 3 count. (2) The classified-count prints 2; it prints 0 today (neither id is in the surface) and after slice 2 (neither is classified). (3) `make check` passes. (4) `make regress` prints pip and borg TOTAL, recall ≥ 90.0% on both, and each new `source-sink` hit is read and summarised in the commit message | `make`, `python3`, `go`, `git`, `jq`, `cmp`, `diff`, `bash`, `grep`, `cut`; the repo's .venv Python; the .venv-oracle environment (`make oracle-venv`); the pinned engine at ../opengrep/bin/opengrep (or the OPENGREP_BIN environment variable); `corpus/` with the Go corpora and pip and borg (`make regress`) | none | none | none |
| 4 | Classified: every new id whose last part starts with `_`; 0 unreviewed. Details: [Slice 4](#slice-4-interfaces) | slice 3 | `maps/python.yaml`, `rules/python/`, `tests/python/generated/`, `coverage/python-coverage.json`, `docs/plans/python-surface-gaps/evidence/slice-4.md` (new) | Run the commands in [Witness commands, slice 4](#witness-commands) from the repository root. (1) `coverage.py` prints `unreviewed 0` (T28); at the slice's start (after slice 3) it prints the slice 4 count. (2) The classified-count prints 2; it prints 0 today and after slice 3. (3) `make check` passes. (4) `make regress` prints recall ≥ 90.0% on pip and borg (T29), and each new `source-sink` hit is read and summarised in the commit message | `make`, `python3`, `go`, `git`, `jq`, `cmp`, `diff`, `bash`, `grep`, `cut`; the repo's .venv Python; the .venv-oracle environment (`make oracle-venv`); the pinned engine at ../opengrep/bin/opengrep (or the OPENGREP_BIN environment variable); `corpus/` with the Go corpora and pip and borg (`make regress`) | none | none | none |
| 5 | Complete: the 8 in-scope cross-check names are all in the surface and classified, and the docs describe the widened surface. Details: [Slice 5](#slice-5-interfaces) | slice 4 | `docs/DECISIONS.md` (D24 amendment), `docs/BASELINES.md`, `CLAUDE.md`, `README.md`, `docs/plans/python-surface-gaps/evidence/slice-5.md` (new) | Run the commands in [Witness commands, slice 5](#witness-commands) from the repository root. (1) The cross-check count prints 0 (T53); it prints 8 today. (2) `make check` passes. (3) The unreviewed count prints 0. (4) The BASELINES heading count prints 1; it prints 0 today, because slice 5 adds that section | `mkdir`, `jq`, `sort`, `grep`, `wc`, `make`, `go`, `bash`, `git`; the repo's .venv Python (with PyYAML); the pinned engine at ../opengrep/bin/opengrep (or the OPENGREP_BIN environment variable), for `make check`; the pinned bundled rules at ../opengrep/tests/semgrep-rules/python | `/tmp/xc/` | none | none |

## Witness commands
Each block runs from the repository root. `grep -c` exits 1 when it prints 0; the printed count is the check.

Slice 1:
```sh
# (1) self-test (T52a)
.venv/bin/python docs/plans/python-surface-gaps/evidence/rule-superset.py --self-test
# (2) identity run: 88fa712 against itself
rm -rf /tmp/sg-old && mkdir -p /tmp/sg-old
git show 88fa712:coverage/python-api-surface.txt > /tmp/sg-old/surface.txt
git archive -o /tmp/sg-old/t.tar 88fa712 tests/python && tar -xf /tmp/sg-old/t.tar -C /tmp/sg-old
.venv/bin/python docs/plans/python-surface-gaps/evidence/rule-superset.py --map maps/python.yaml \
  --old-surface /tmp/sg-old/surface.txt --new-surface /tmp/sg-old/surface.txt \
  --old-fixtures /tmp/sg-old/tests/python --rules rules/python
```

Slice 2:
```sh
# (1) C22's first step; wall time and peak memory recorded in slice-2.md
/usr/bin/time -l make surface-python
# (2) id count: whole ids only
cut -f1 coverage/python-api-surface.txt | grep -cxE 'ssl\.wrap_socket|ssl\._create_unverified_context|urllib\.request\.URLopener'
# (3) tests; wall time recorded
/usr/bin/time -p make oracle-test
# (4)
make generate && make check
# (5) T52b: slice 1's identity run with the regenerated surface and rules
rm -rf /tmp/sg-old && mkdir -p /tmp/sg-old
git show 88fa712:coverage/python-api-surface.txt > /tmp/sg-old/surface.txt
git archive -o /tmp/sg-old/t.tar 88fa712 tests/python && tar -xf /tmp/sg-old/t.tar -C /tmp/sg-old
.venv/bin/python docs/plans/python-surface-gaps/evidence/rule-superset.py --map maps/python.yaml \
  --old-surface /tmp/sg-old/surface.txt --new-surface coverage/python-api-surface.txt \
  --old-fixtures /tmp/sg-old/tests/python --rules rules/python
# (6)
make regress
# recorded, not checked: N5 and the C25 counts
grep 'asyncio\.WindowsProactorEventLoopPolicy' coverage/python-api-surface.txt
.venv/bin/python build/coverage.py maps/python.yaml --list unreviewed | cut -f1 | grep -cvE '\._[^.]*$'
.venv/bin/python build/coverage.py maps/python.yaml --list unreviewed | cut -f1 | grep -cE '\._[^.]*$'
grep -c 'removed=3\.15' coverage/python-api-surface.txt
```

Slice 3:
```sh
# (1) remaining-count
.venv/bin/python build/coverage.py maps/python.yaml --list unreviewed | cut -f1 | grep -cvE '\._[^.]*$'
# (2) classified-count
{ .venv/bin/python build/coverage.py maps/python.yaml --list mapped; .venv/bin/python build/coverage.py maps/python.yaml --list excluded; } | cut -f1 | grep -cxE 'ssl\.wrap_socket|urllib\.request\.URLopener'
# (3), (4)
make check
make regress
```

Slice 4:
```sh
# (1) T28
.venv/bin/python build/coverage.py maps/python.yaml
# (2) classified-count
{ .venv/bin/python build/coverage.py maps/python.yaml --list mapped; .venv/bin/python build/coverage.py maps/python.yaml --list excluded; } | cut -f1 | grep -cxE 'ssl\._create_unverified_context|os\._exit'
# (3), (4) T29
make check
make regress
```

Slice 5:
```sh
# (1) T53: in-scope names still missing from the surface
mkdir -p /tmp/xc && .venv/bin/python docs/plans/python-surface-gaps/evidence/crosscheck-static.py
jq -r '.[] | select(.[4]=="not-in-surface") | .[2]' /tmp/xc/static.json | sort -u | grep -cxE 'ssl\.wrap_socket|urllib\.request\.(Fancy)?URLopener|importlib\.abc\.ResourceReader|ssl\._create_(unverified_context|default_https_context)|_pickle\.loads?'
# (2)
make check
# (3) unreviewed count; the --list form writes no file
.venv/bin/python build/coverage.py maps/python.yaml --list unreviewed | wc -l
# (4) the BASELINES section slice 5 adds
grep -c '^### Python surface: 3.10–3.15' docs/BASELINES.md
```

## Slice interface details
### Slice 1 interfaces
Uses: `lang.python.Index` (`receivers`, `ctors`, `typed_holders`, `subclasses`, `spelled`), `common.load_surface`, `common.load_map`, the engine's `scan --test --json` resolved as `tools/_common.sh` resolves it.
Changes: new `rule-superset.py` with `main`, `allowances`, `formula_check`, `set_losses`, `scan` and `line_losses`, and `--self-test`, exactly as 03-program-design.md declares them. The T52a synthetic class `s` has no subclasses, returners or typed holders (N6). Fixtures are paired as `tools/test-rules.sh` pairs them.
Design: 03-program-design.md "`docs/plans/python-surface-gaps/evidence/rule-superset.py`", C19, T52a.
Acceptance: T52a (the self-test) and the identity run.
Temporary behavior: none. The script stays as plan evidence; nothing in `make` calls it.

### Slice 2 interfaces
Uses: `rule-superset.py` (slice 1); `resolve.build` and `Resolver` (existing).
Changes: `resolve.py` gets `Item.added`, C13's two-pass `_reexport`, C14's admitted set and `_public_id` order, and C8's private-module spellings. `surface_python.py` gets `VERSIONS`, `DETAIL_VERSION`, `KEEP_EXEMPT`, `merge_versions`/`MergeError`, `--keep` and C17's field order; `CURRENT`, `merge` and the removed-module pass are deleted. The Makefile passes `--keep $(PY_SURFACE)` and its comment describes the union. The tests: T9, T10, T15 and T46 changed; T47a–d, T48, T49a–c, T50a–c and T51 new. The surface and the generated outputs are regenerated with `maps/` unchanged, so the new items are unreviewed.
Design: 03-program-design.md C12–C22, "`tools/oracle/python/resolve.py`", "`build/surface_python.py`", "`merge_versions(obs)`", Call stack, Test plan rows T9–T51.
Acceptance: the witness steps (1)–(6). The allowances T52b reports beyond the known one are listed in slice-2.md and classified in slice 3 under C11's rule.
Temporary behavior: the new items stay unreviewed until slices 3–4, as Gate 2 Flow allows: recall scores only map entries, and `make check` has no zero-unreviewed gate.

### Slice 3 interfaces
Uses: the slice 2 surface and the full pipeline.
Changes: `maps/python.yaml` entries and exclusions for the slice 3 ids, with their generated outputs.
Design: the `schema/roles.yaml` classification rules; the D18, D22 and D24 labelling precedent. A removed member is labelled like its live siblings. A re-owned member is labelled like its folded twin's siblings. The C11 override `importlib.resources.simple.ResourceContainer.joinpath`, and any further allowance slice 2 lists, is classified with its base entry's label (02-architecture.md C11). N5: the unlinked win32 `asyncio.windows_events.WindowsProactorEventLoopPolicy` duplicate is classified like `asyncio.DefaultEventLoopPolicy`.
Acceptance: the slice 3 count reaches 0; `make check`; `make regress` with C27.
Temporary behavior: none.

### Slice 4 interfaces
Uses: the slice 3 map and the full pipeline.
Changes: `maps/python.yaml` entries and exclusions for the slice 4 ids, with their generated outputs.
Design: as slice 3. A private module-level name with a public role (for example `ssl._create_unverified_context`) is labelled by its effect. An implementation helper is excluded with a reason; C14's 16 imported names are read one by one (Gate 3 Least confident 1).
Acceptance: T28 `unreviewed 0`; T29 recall ≥ 90.0%; `make check`.
Temporary behavior: none.

### Slice 5 interfaces
Uses: the complete map (slice 4) and `evidence/crosscheck-static.py`.
Changes: the docs.
- `docs/DECISIONS.md`: the D24 amendment (the surface spans 3.10–3.15 and admits private module-level names).
- `docs/BASELINES.md`: the new counts, recall, and the cross-check rerun.
- `CLAUDE.md`: Current state, and Known limits (d) resolved for the removed and private names.
- `README.md`: the surface description.
Design: 01-product.md C3 (the success measure); 03-program-design.md T53.
Acceptance: T53 (0 of 8); `unreviewed 0`; `make check`.
Temporary behavior: none.

`sf-red-team`: not triggered. The slice order follows from approved decisions: Gate 2's one-commit rule (C24) puts every changed code, build and test file of the design, and so every new or changed test in `tests/tools/`, in slice 2 (the map and docs change in slices 3–5); the plan-local T52a is slice 1 (the tracer, C23) and T53 is slice 5; classification and docs follow as in python-map. C23, C25 and C27 add an order, a split rule computable from `coverage.py`, and a stop rule, not a design choice. The design risks C18 and C14 were challenged at Gate 3 by red-team-2, and slice 2's first step stops on a missing committed id or a `MergeError`. Build time and memory remain an estimate (Gate 3 Least confident 3); slice 2 records the `make surface-python` and `make oracle-test` wall times and the peak memory of `make surface-python` (`/usr/bin/time -l`), which a Red Team could not do before the code exists. Gate QA checks the routing.
