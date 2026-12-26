# Gate 3 impact: existing shared or contract-changing symbols
One `sf-impact change` dispatch per symbol, subject git a8eba31. Each section is the agent's returned result, unedited.

---

## common.split_api

**Verdict: WIDE.** Changing `split_api` affects more than `common`: `fmt_map` calls it directly, and every module that calls `load_surface` gets a `Sym.pkg` computed by it. The bigger problem is that the proposed rule, taken literally, would break Go. The stdlib surface has no `# package` lines at all, so byte-identical output is not reachable unless Go keeps its current rule.

**Direct callers** (from `smtc callers` on `split_api`: 1 match, no ambiguity)
1. `Sym.__init__` at `build/common.py` L15, called as `split_api(sid)`. Exact edge. `Sym` is only ever built inside `load_surface`, at L65 (`syms[sid] = Sym(...)`).
2. `pkg_of_pattern` at `build/fmt_map.py` L26, called as `split_api(head + ("X" if head.endswith(".") else ""))`. Structural edge.
3. `render` at `build/fmt_map.py` L41, called as `split_api(e["api"])`. Structural edge.

**Which callers can know the declared package set when they call it**
- **`Sym.__init__` (via `load_surface`): only part of it.**
  - `load_surface` reads the file line by line. It adds each `# package` line to the global `PKG_NAMES` and builds each `Sym` straight away, so a symbol only sees the packages declared above it. All ten `go-ext-*` surfaces declare their packages first (lines 3–7), so order is safe for them.
  - `PKG_NAMES` is a global that is never cleared, so it keeps growing across calls. `build/generate.py` L48 loads the map's own surface and L52 loads the hard-coded `coverage/go-api-surface.txt` in the same run. A Python run would therefore split against a mix of Go and Python packages.
- **The stdlib surface declares no packages.** A grep of the whole tree for `^# package ` found 16 lines, all in the `go-ext-*` files and none in `coverage/go-api-surface.txt`. The first 4 lines of that file, which I read, are header comments only. A pure longest-declared-module split has nothing to match for all 10,303 stdlib symbols. It would error, or fall through to some default, and `make check` would fail. The fix has to either keep the uppercase rule when a surface has no declarations (or for Go generally), or have `build/surface_go.py` emit `# package` lines. The second option changes a generated file, so it is not byte-identical.
- **`fmt_map.render`: no.** It works only from the map YAML text and never loads a surface. It could load one, because `doc['surface']` is in scope, but it doesn't today.
- **`fmt_map.pkg_of_pattern`: no.** It runs on glob heads (`net/http.*`) with no surface. Its `"X"` suffix exists only to trigger the uppercase rule, so it needs its own per-language rule or a surface passed in. Otherwise the grouping of exclusions changes and `fmt_map --check` reports Go maps as not canonical.

**Reverse dependents**
- The graph reports 1 transitive dependent (`Sym.__init__`, distance 1, module `common`) and does not truncate. That is an undercount. It missed the two structural `fmt_map` edges, and it records nothing that constructs `Sym` (callers of `Sym.__init__` came back with 0 edges and 5,794 calls it couldn't resolve).
- A text search fills the gap. `load_surface` is called from `build/validate.py` L34, `build/generate.py` L48 and L52, `build/coverage.py` L88, `build/overlay.py` L102 and `tools/recall.py` L54. All of them consume `Sym.pkg`, `.name`, `.owner` and `.member`.
- `smtc deps reverse` lists 7 modules that depend on `common`: `surface_go`, `overlay`, `coverage`, `validate`, `generate`, `fmt_map`, `recall`. The highest-risk ones are `generate` (produces `rules/` and `tests/*/generated/`, which the drift check compares), `fmt_map` (canonical map layout) and `validate` (the evidence file says it currently crashes with `ValueError` on Python ids).

**Tests**
- No Python unit tests exist: a find for `**/*test*.py` returned 0 files, and none of the matches for `split_api` are in a test file.
- The only thing that exercises this path is `make check`: validate, the `fmt_map --check` drift check on all maps, generated-file drift, and the rule tests. `make regress` covers it further downstream through `tools/recall.py`.
- The byte-identity guarantee therefore rests entirely on those drift checks. There is no direct test of `split_api`, and none of `pkg_of_pattern`'s glob handling. Test impact: **PARTIAL (Manual)**.

**Tier:** Structural for the caller edges and the module list; Manual for the text-search dependents, the reading of the `load_surface` and `fmt_map` code, and the absence of `# package` lines in the stdlib surface.

**Limitations**
- The blast-radius leg matched `split_api` exactly, but its reverse graph is incomplete (see above).
- My first `callers` and `blast-radius` calls used `common.split_api` and found nothing. The resolved qualified name is plain `split_api`, and I reran both with it.
- I did not check `Makefile` targets or process entry points beyond what `grounding-3.md` says: the Makefile's `validate` and `fmt` targets run `fmt_map.py`.
- I did not open the map-side `surface:` values in `maps/*.yaml` to see which maps point at which surface.

**SMTC receipt** (session `sf-change-impact-2026-09-23`, root is the repository root)
| Leg | Status | Result |
|---|---|---|
| `search symbol --name-pattern split_api` | run, ok | 1 declaration, `build/common.py` zero-based lines 28–40, enumeration complete |
| `callers --name common.split_api` | run, error `invalid_args` | FQN not found; retried with the bare name |
| `review blast-radius --symbol common.split_api --reverse` | run, ok / matched 0 | superseded by the retry |
| `review impact --file build/common.py --start-line 28 --end-line 40` | run, ok | 1 dependent (`Sym.__init__`), not truncated; misses `fmt_map` |
| `callers --name split_api` | run, ok | matched 1; 3 direct callers (1 exact, 2 structural); 5,794 unresolved call sites |
| `review blast-radius --symbol split_api --reverse --include-resolution` | run, ok | matched 1, FQN contributing; 1 affected, modules `[common]`; incomplete |
| `deps reverse --module common --top-k 5` | run, ok | 7 dependent modules |
| `callers --name Sym.__init__` | run, ok, truncated to ref-9 (not opened) | 0 edges: constructor calls not tracked |
| `file grep split_api\|Sym\(\|pkg_of_pattern…` | run, hit max-results | only doc hits; narrowed |
| `file grep (= \|\()Sym\(\|load_surface\(` | run, ok | 11 matches, not truncated; 6 `load_surface` call sites, 1 `Sym(` site |
| `file grep ^# package ` | run, ok | 16 matches, all in `go-ext-*`, none in the stdlib surface |
| `file find **/*test*.py` | run, ok | 0 files |
| `file find coverage/*surface*` | run, ok | 11 surfaces |
| `file read` `common.py` 1–70, `fmt_map.py` 1–80, `go-api-surface.txt` 1–4 | run, ok | Manual explanation of the results above |

Relevant files:
- <repo>/build/common.py
- <repo>/build/fmt_map.py
- <repo>/build/generate.py
- <repo>/build/validate.py
- <repo>/build/coverage.py
- <repo>/build/overlay.py
- <repo>/tools/recall.py
- <repo>/coverage/go-api-surface.txt

---

## common.vkey / excluded_by

**Verdict: WIDE by the rule, but the actual reach is small.** Changing `vkey` affects one production chain: `vkey` → `excluded_by` → `coverage.dispositions` → `coverage.main`. It is WIDE only because that chain leaves the `common` module and ends at a command-line entry point. There are no unit tests for either function. The only thing that exercises them is `make check` → `drift` → `build/coverage.py <map> --check`. The schema's `as_of` pattern rejects `3.12` today, so it has to change together with `vkey`.

Subject check passed: HEAD is `a8eba31` and the `build/common.py` sha256 matches (`ea6a3fc6…`).

**Callers**
- `vkey` (`build/common.py` lines 44–49; zero-based 43–48): its only caller is `excluded_by`, which calls it twice on line 90: `vkey(sym.since) <= vkey(ex["as_of"])`. The impact leg reports this with confidence "Exact", and the call-site grep agrees.
- `excluded_by` (lines 80–92; zero-based 79–91): its only caller is `dispositions` in `build/coverage.py` line 29 (callers leg, unique match).
- `build/surface_go.py:32` has its own `vkey(name)`, called at lines 112, 115 and 120. It is a different function, not a caller. The call graph can't tell the two apart, which matters if `vkey` is renamed or moved.

**Dependents**
- `coverage.dispositions`, then `coverage.main` (`build/coverage.py` line 88). That is 3 transitive dependents across 2 modules (`common`, `coverage`); `main` is the command-line entry point.
- Make targets that run it: `drift` (and so `check`, the CI contract) and `generate`. Both loop over every `maps/*.yaml`: the Go stdlib map (`as_of: go1.25`) and the ten framework maps (`vX.Y.Z`).

**Tests**
- No test calls `vkey`, `excluded_by` or `dispositions`; a bounded grep found none. `tools/test-rules.sh` (`make test`) never reaches this code.
- The only coverage is the byte-for-byte drift check of `coverage/*-coverage.json` in `make check`. It proves Go output is unchanged. Nothing tests the new Python format or rejects mixed formats.

**Schema.** In `schema/map.schema.json` (around line 224), `as_of` is required and must match `^(go1(\.\d+)?|v\d+\.\d+\.\d+\S*)$`. So `3.12` or `3.14` fails `validate.py` before `vkey` ever runs. Two existing mismatches: the schema allows only `go1…` while `vkey` accepts any `goN`, and the schema allows a `\S*` suffix while `vkey`'s semver regex ignores it, so `v1.2.3-rc1` counts as equal to `v1.2.3`.

**What can break**
1. **Silent wrong results.** `vkey` returns a bare number tuple with no record of which format it came from. If it accepts `3.12` → `(3,12,0)`, comparing against a Go `since` like `go1.25` → `(1,25,0)` gives no error. A glob exclusion would then cover symbols it should not. Today that mix raises `ValueError`; afterwards the coverage report would quietly count unreviewed symbols as excluded, which is the D8 failure. Tagging the tuple with a language prefix is not enough, because Python compares `'go' < 'py'` without error. `excluded_by` should explicitly refuse to compare keys from different formats.
2. **Errors only show up on a glob hit.** `vkey` runs only after a glob matches; exact-id exclusions never parse a version. A bad `since` or `as_of` stays hidden until some glob matches it.
3. **Python `since` values are unknown.** Every glob hit parses `sym.since`, the third column of the surface file. If the Python surface writes an empty or unknown value there, the run raises `ValueError`. Not checked; it depends on the Python surface generator.
4. **Making it per-language changes signatures.** C21 puts `vkey` in `build/lang/<lang>.py`. `excluded_by` then needs the language (or its key function) passed in, and so does `coverage.dispositions(doc, surface)`. That is 2 signature changes in 2 files. The rename or move must also stay clear of the `surface_go.vkey` homonym.
5. **Pattern order.** A bare `\d+\.\d+` pattern must not change how `go1`, `go1.25` or `v5.3.1` parse. Otherwise the Go coverage JSON changes and `drift` fails, which is the intended guard.

**Limitations**
- The call graph labels these `.py` files as `language: go` and qualifies both `vkey` functions simply as `vkey`. So the `vkey` callers and blast-radius legs stopped at the two-candidate choice (identity conflict, UNKNOWN). The file-range impact leg resolved it instead.
- For `excluded_by`, blast-radius and impact both reported 0 dependents while the callers leg found `dispositions`. The review legs seem to miss imports across files (`from common import excluded_by`), so their totals are undercounts. The caller chain comes from the callers leg.
- The callers leg also reported 5,794 unresolved dispatch sites, though these functions are called directly by name, not through dispatch.
- `tools/recall.py` and `validate.py` were not read line by line. The grep shows neither calls `vkey` or `excluded_by`.
- Tier: Structural for the caller chain; Manual for schema, Makefile and test findings.

**SMTC receipt** (session `sf-change-impact-2026-09-23`)
1. `search symbol vkey`: run, ok. 2 declarations, list complete. Chose `build/common.py`, zero-based 43–48, per the packet path.
2. `search symbol excluded_by`: run, ok. 1 declaration, zero-based 79–91.
3. `callers --name common.vkey` / `common.excluded_by`: run, `invalid_args` (name not resolvable). Retried with the bare names.
4. `review blast-radius common.vkey` / `common.excluded_by --reverse`: run, `matched: 0`. Retried with bare names.
5. `review blast-radius excluded_by --reverse`: run, ok, `matched: 1`, total_affected 0, not truncated. Contradicts leg 7, so the total is treated as an undercount.
6. `review blast-radius vkey` and `callers vkey`: run, returned 2 candidates. Identity conflict, UNKNOWN.
7. `callers excluded_by`: run, ok, `matched: 1`. 1 caller (`dispositions`), confidence "structural".
8. `callers dispositions`: run, ok. 1 caller (`coverage.main`), confidence "exact".
9. `review impact common.py 43–48`: run, ok. Direct caller `excluded_by`, total 1, not truncated.
10. `review impact common.py 79–91`: run, ok, 0 impacted. Same undercount as leg 5.
11. `file grep` ×5 (names, call sites, schema keys, coverage/Makefile): run, ok. Two were truncated and then narrowed; the call-site grep was not truncated (15 matches).
12. `file read` ×3 (`common.py` 40–92, `map.schema.json` 185–235, `Makefile` 1–45): run, ok.

Omitted: none of the deciding items.

Files:
- <repo>/build/common.py
- <repo>/build/coverage.py
- <repo>/build/surface_go.py
- <repo>/schema/map.schema.json
- <repo>/Makefile

---

## common.name_groups

**Verdict: WIDE.** Tier: Structural for callers, Manual for tests. Three direct callers in three other files share this one function, and two of them sit behind command-line entry points. One problem: the reverse blast-radius and impact tools returned zero dependents, which contradicts the direct-caller result. So the transitive counts are unconfirmed (see Limitations).

The subject is bound: HEAD is `a8eba31` and `build/common.py` matches sha256 `ea6a3fc6…9baa132`. The target resolved to exactly one symbol, `name_groups`, in `<repo>/build/common.py`, 0-based lines 94–106 (1-based 95–107).

### Direct callers
All three are Structural and pass both arguments as `(doc, surface)`. Line numbers are 1-based.
1. **`build` in `build/generate.py`, L56.** Its docstring says only the first api in each group keeps the name-based pattern. Any change in which kinds count as "grouped" changes what is written to `rules/<lang>/` and `tests/<lang>/generated/`. `make check` runs `generate.py --check`, so a change that alters Go output fails the drift check.
2. **`build` in `build/overlay.py`, L104.** Same first-api rule, applied to the per-project overlay rules. It runs under `make regress`.
3. **`main` in `tools/recall.py`, L87.** It builds `alias = {(a, k[2]): set(g) …}`, which lets a point on any member of a group count as a hit for any other member. It runs under `make regress`, in both the `--map-only` and overlay recall runs.

### What can break
- **Go behaviour.** Go must still get exactly the set `{"method", "imethod", "field"}`. If Go's kind set gets bigger or smaller, the groups change. The Go generated rules then differ from a fresh build, `make check` fails on drift, and recall numbers move without any map change.
- **Callers.** All three callers use the signature `name_groups(doc, surface)`. If the kind set becomes a new parameter, all three must pass it (or rely on a default) and must pass the same set. If generate/overlay and recall disagree, a site deduplicated when rules are built won't be aliased when recall is scored, or the other way round. That fails silently and shows up only as a recall shift.
- **Map scope.** The set is chosen per language, but the entries being grouped come from `doc`, which is one map. Framework maps (the go-ext ones) must get the Go set too.

### Dependents
- The blast-radius leg (reverse) and the impact leg both returned `total_affected: 0`, no affected modules and no entry points, with no truncation. That contradicts the three callers found directly, so I'm treating both legs as UNKNOWN rather than clean.
- Affected modules, from the direct callers: `build/generate.py`, `build/overlay.py`, `tools/recall.py`. All are outside `build/common.py`, which is why the verdict is WIDE.
- `deps reverse` was not run, because blast-radius named no modules.
- Omitted: 0.

### Tests (Manual)
- There are no Python unit tests for `name_groups`. My one search for `name_groups`, the three caller filenames and their imports hit its 20-result cap before any test file matched, so I can't rule out a test file I missed.
- It is exercised only indirectly:
  - **`make check`**: `Makefile` L33 runs `generate.py --check`, the drift check against the generated `rules/` and `tests/<lang>/generated/`. The first matches include `tests/go-ext-httprouter/generated/poi-{entrypoint,sink,sanitizer}/01.go`.
  - **`make regress`**: `Makefile` L70 runs `overlay.py`, and L74–75 run `recall.py`.
- Test impact is **PARTIAL**. The fastest check that Go is unchanged is: `make check` shows no drift, and `make regress` recall totals are the same.

### Limitations
- The caller legs disagree: `callers` found 3, while blast-radius and impact found 0. The transitive dependents are therefore unconfirmed. I couldn't check whether callers of `generate.build` and `overlay.build` go beyond their own scripts' `main`.
- `callers` reports 5,794 unresolved dispatch sites across the repo.
- The analysis snapshot was built from uncommitted files (`dirty_build: true`); the untracked files are `.smtc-cache/` and two evidence docs.
- Proposed next step: `sf-smtc-doctor freshness` on `smtc review blast-radius --root <repo> --symbol name_groups --reverse --include-resolution --format json --max-tokens 2048 --session-id sf-change-impact-2026-09-23`.

### SMTC receipt (session `sf-change-impact-2026-09-23`)
| # | Operation | Status | Result | Interpretation |
|---|---|---|---|---|
| 1 | `search symbol --name-pattern 'name_groups'` | run | ok, 1 match, enumeration complete, not truncated | identity resolved |
| 2 | `callers --name name_groups --limit 5` | run | ok, matched 1, `contributing_fqns=[name_groups]` | 3 structural callers |
| 3 | `review blast-radius --symbol name_groups --reverse --include-resolution` | run | ok, matched 1, total_affected 0, not truncated | contradicts leg 2, so UNKNOWN |
| 4 | `review impact --file build/common.py --start-line 94 --end-line 106` | run | ok, 0 impacted | contradicts leg 2, so UNKNOWN |
| 5 | `file grep` (`name_groups`, caller filenames, imports), max 20 | run | ok, but truncated (hit the 20-result cap) | no test file among the first 20 matches; test impact PARTIAL |
| 6 | `file read build/common.py` L95–107 | run | ok | used only to explain what the change affects |
| — | `deps reverse` | irrelevant | — | blast-radius named no modules |

---

## generate.py Go-only code (L22, L52, L102–140, L162–174)

**Verdict: WIDE.** The spec calls a change WIDE whenever a process entry point depends on it, and `generate.main` is one. In practice the risk is contained. Every call-graph dependent is in the one module `generate`, and nothing outside it depends on the lines being moved. The one outside importer, `overlay.py`, uses `_Dumper` and `rule_id`, and neither is in scope. The Go output is protected byte for byte by `make check`, specifically the `drift` step that runs `generate.py --check`.

Subject check: HEAD is `a8eba31` and the sha256 of `build/generate.py` matches the packet.

**Direct callers** (Structural, all confidence Exact)
- `_typed_as_other` (L162–174): called only by `build` at L134, 1 of 1.
- `build` in `generate.py` (L44–159, which holds L52 and L102–140): called by `check` at L177, via `stem = build(m.resolve(), tmp)`, and by `main` at L202.
- `EXT` (L22): read only inside `build`, at L145 (generated fixture file names) and L151 (the hand-written fixture path used by the tricky-entry test). Found by text search, so Manual.

**Reverse dependents**
- There are 3 transitive dependents across 1 module: `build` (distance 1), then `check` and `main` (distance 2). `main` is the entry point and the result was not truncated.
- `build/overlay.py:31` does `from generate import _Dumper, rule_id`. Both are outside the scope, so it only breaks if the refactor moves or renames them. Its own `importlib.import_module(f"lang.{lang}")` (about L101) would just gain unused attributes.
- `build/lang/go.py` is the only language module. The change adds to its contract, which is currently `Index`, `VIA`, `WRITE_ROLES`, `qualifier`, `matching`, `not_assigned`, `imports_for`, `synth`, `render`, plus `Index.module_quals` and `Index.owners_of`. The additions would be `name_hits`, an extension attribute and a base-surface attribute.

**What could break the Go output** (from reading L44–202, Manual)
1. **The `extra` set feeds two branches.** When the line is a decoy (`dec`), it replaces the hits (`body[i] = (line, extra, False)`); otherwise it is unioned with them (`hits | extra`). `name_hits` must return exactly the same set, and both branches must stay unchanged.
2. **`by_name` is rebuilt for each role.** It is built from that role's `items` and filtered by `"import" in via and sym.kind in ("method","imethod","field")`. The per-role rebuild and the filter both have to move with it.
3. **The extra-hits test has many inputs.** It reads the prefix match `p == pkg or p.startswith(pkg + "/")` over `need`, the character after `.mem` being one of `( "" space )`, `idx.module_quals(pkg)`, the whole `body` list, and `lg`. `_typed_as_other` also has a local `import re`, and uses `lg.qualifier` and `idx.owners_of`. If any of these is dropped from the new signature, some fixture lines silently get different hits.
4. **The base surface rule at L52 must behave the same.** Today the base is loaded only when `doc["surface"] != "coverage/go-api-surface.txt"`, and the merge order `{**base, **surface}` lets the map's own surface win. All ten `go-ext-*` maps depend on this. If the new attribute ends up as `None` or empty, the stdlib map (`maps/go.yaml`) must still get `{}`.
5. **Both `EXT[lang]` uses must switch.** If L151 is missed, the "tricky entries without a hand-written fixture" exit could fire or be skipped wrongly, and `--check` does not compare hand-written fixtures.

**Checks that exercise this** (no Python unit tests exist: `**/test*.py` returned 0)
- `make check` runs `validate`, then `drift`, then `test`.
- `drift` runs `build/generate.py --check`, which calls `check` then `build` for every map into a temp tree. It then compares `rules/<stem>` and `tests/<stem>/generated` with `filecmp.dircmp` (left_only, right_only, diff_files, funny_files). This is the byte-identity proof for all 11 Go maps.
- `tools/test-rules.sh` runs the engine harness on each rule/fixture pair and fails any rule with no `ruleid:` positive. It only proves the fixtures still pass, not that they are unchanged. It pairs fixtures by globbing `tests/<lang>/<base>.*` and `tests/<lang>/generated/<base>/*`, so it has no hard-coded extension.
- Test files affected: `tests/go/generated/**` and `tests/go-ext-*/generated/**` (regenerated output), plus the hand-written `tests/<stem>/poi-<role>.go` files read at L151.

**Tier:** Structural for callers and dependents; Manual for the `EXT` and `overlay.py` reach, the behaviour points and the checks.

**Limitations**
- Identity of `build` is ambiguous in SMTC: `callers` and `blast-radius` on `build` returned 2 candidates, `generate.py` and `overlay.py`, both with qualified name `build`. I did not merge them. Its dependents come from the `_typed_as_other` reverse graph and from `review impact` on the line ranges, both of which resolved to `generate.py#1565-7705`.
- SMTC mislabels Python here: files under `build/` are ranked `build_output` and `generated: true`, and `callers` reports `language: "go"`. The graph also reports 5,794 unresolved dispatch sites workspace-wide. None of these hit the scoped edges, which resolved Exact.
- `from generate import` and dynamic `import_module` loading are not call-graph edges. They were found by text search, which cannot prove there are no other importers.
- `inspect file --limit 5` truncated the declaration list, so `build`, `check` and `main` were located with `file grep`.
- One protocol slip: my first `callers` call was wrapped in a shell loop and failed with `invalid_args` on `generate.build`. I re-ran it as plain argv.

**SMTC receipt** (session `sf-change-impact-2026-09-23`)
| Leg | Status | Result |
|---|---|---|
| `inspect file build/generate.py --limit 5` | run, ok | 5 declarations shown, list truncated |
| `search symbol _typed_as_other` | run, ok | 1 match, zero-based L161–173 |
| `search symbol build` | run, ok | 2 matches, ambiguous |
| `callers --name build` | run, ok | 2 candidates, identity UNKNOWN |
| `callers --name _typed_as_other` | run, ok | matched 1, caller `build` (Exact) |
| `review blast-radius --symbol _typed_as_other --reverse --include-resolution` | run, ok | matched 1, contributing FQN matches; 3 affected, modules [generate], entry point `main`, not truncated |
| `review blast-radius --symbol build --reverse …` | run, ok | 2 candidates, identity UNKNOWN |
| `review impact` on zero-based 101–139, 161–173, 21–51 | run, ok ×3 | not truncated; 2/3/3 impacted, all in `generate` |
| `file grep` (importers, `EXT`, `by_name`, base surface, `import_module`) | run, ok | Manual; `overlay.py:31` import; `EXT` at L145/L151 |
| `file find` (`build/lang/*`, `**/test*.py`) | run, ok | only `go.py`; no Python tests |
| `file read` (`generate.py` 44–215, `Makefile`, `tools/test-rules.sh`) | run, ok | explanation only |
| `deps reverse --module generate` | not run | Adaptive leg, would not change the verdict |

Relevant files:
- <repo>/build/generate.py
- <repo>/build/lang/go.py
- <repo>/build/overlay.py
- <repo>/Makefile
- <repo>/tools/test-rules.sh

---

## recall.py forms_for, TSV parser, TOTAL

**Verdict: WIDE.** The code-graph change is small, but it reaches beyond this file through a shared data format. `forms_for` has exactly one caller, `main` in the same file, and that `main` is the script's process entry point, which makes the verdict WIDE by rule. The TSV format and the TOTAL line are also read by `tools/compose.py`, `build/overlay.py` and the Makefile. Of the three edits, only the TOTAL line and the stricter parser can break those readers.

The subject matched: HEAD is a8eba31 and `tools/recall.py` has the expected sha256.

**Callers (Structural)**
- The only direct caller of `forms_for` is `main` in `<repo>/tools/recall.py`, at 0-based line 94: `forms_for(sym, lab["role"])`. Confidence is Exact. Transitive dependents: 1. Modules: 1 (`recall`). Nothing was truncated.
- The parser range (0-based L57–64) and the TOTAL range (L117–120) sit inside `main`, which has no in-tree code callers (`review impact` returned 0).
- Outside callers are shell, not Python: `Makefile` L74–75 run `recall.py`, once with `--map-only` and once without, for each map and each of the five Go corpora in `make regress`.

**Dependents and what breaks**
1. **Oracle TSV parser (L58–65).**
   - The Go oracle `<repo>/tools/oracle/go/main.go` writes three `#` line kinds, and each must keep its current handling:
     - `#file\t-\t<file>\t1` has 4 fields and is parsed, not skipped.
     - `#call\t<file:line>\t<file>\t<line>` (L387) has 4 fields and must keep being skipped.
     - `#fact\t<kind>\t<scope>\t<name>\t<owners>` (L540) has **5 fields** and must keep being skipped.
   - A strict check such as "every line has 4 fields" or "an unknown `#` kind is fatal" would crash every Go run on `#fact`, so `#call` and `#fact` have to be listed as known, skipped kinds.
   - Malformed data lines already crash today, as an uncaught ValueError from tuple unpacking or `int(ln)`. A blank line crashes too. The change turns that into a deliberate error.
   - Two other programs read the same TSV by line prefix:
     - `tools/compose.py` L103 (`#call\t`), used by `make regress` `source-sink-calls`.
     - `build/overlay.py` L40 (`#fact\t`).
   - The new category line names therefore must not start with `#call\t`, `#fact\t` or `#file\t`. Any other name is ignored by both.
2. **TOTAL line (L118–121).**
   - The Makefile keeps only `grep ^TOTAL`, and L76 hides a map whose TOTAL text contains `*"sites 0,"*`.
   - Appending counts is safe only if all three hold:
     - the text still starts with `TOTAL oracle sites N,`;
     - it stays on one line;
     - no appended text contains the substring `sites 0,`. For example, "removed-module sites 0," would wrongly hide a map that does have sites.
   - Go runs will print the new categories as well (as zeros), unless they are left out when zero. That changes the Go TOTAL text that `docs/BASELINES.md` figures are compared against by eye.
3. **Fail-closed does not reach `make`.**
   - Makefile L74–75 wrap the run as `$(… | grep ^TOTAL)` with no pipefail, so `recall.py`'s exit status is lost.
   - A fatal parse error, the C19 "resolved, not in surface" failure, or T6's "failed run prints no TOTAL" all just give an empty `$a`. An empty value does not match `sites 0,`, so the loop prints a blank "map" row and `make regress` still succeeds.
   - Making C19 fail closed therefore needs a Makefile change too. `grounding-3.md` finding 1 says the same.
4. **`forms_for` (L33–44).**
   - Go kinds today:
     - `func`, `method` and `imethod` map to `call`;
     - `var` maps to `ref` and `call`;
     - `field` maps to `write` and `key` for the config and sink roles, otherwise `ref`;
     - other kinds fall through to `detail`: `struct…` gives `lit`, `func(…` gives `decl`, anything else `call`.
   - New Python kind strings must not reuse a Go kind with a different meaning. They must return forms the Python oracle actually writes in its form column.
   - Python symbols need a string `detail`, otherwise L40's `.startswith` raises.
   - L99 counts function values only for the kinds `("func", "method")`. A Python function kind with any other name would silently report fnval 0. This line is outside the declared ranges, but its behaviour depends on the kind names.
   - `build/overlay.py` L109 checks the same kind strings.

**Tests**
- No unit tests or fixtures exercise `recall.py`.
- `make check` does not run it. The only thing that does is `make regress`, which needs the fetched `corpus/` and a Go build.
- To verify: run `make regress` on the five Go corpora and compare every TOTAL line with `docs/BASELINES.md`. Recall, precision and the unread counts must be unchanged, and each map must still be shown or hidden as before.
- Also add negative controls: a malformed line and an unknown `#` kind must make the run exit non-zero and print no TOTAL, and `make` itself must fail.

**Tier:** Structural for the callers and dependents. Manual for the TSV readers, the Makefile and the docs (text search only).

**Limitations**
- `review blast-radius --symbol main` was refused as ambiguous: 12 functions are named `main`. So `main`'s own reverse graph is `UNKNOWN`, and only the range `review impact` (0 callers) covers it.
- Text search cannot prove that there are no other TSV or TOTAL readers outside the repo, such as ad-hoc scripts.
- Several searches hit their result limit. `docs/BASELINES.md` never showed up in the matches, so I could not confirm whether it quotes the literal TOTAL text or only the percentages.
- The surface kind definitions in `build/common.py` were not read; the Go kinds above come from `forms_for` and `overlay.py`.

**SMTC receipt** (session `sf-change-impact-2026-09-23`, root `<repo>`)

| Leg | Status (outer/inner) | Result |
|---|---|---|
| `inspect file tools/recall.py` | run, ok | Top-level functions: `forms_for` (L32–43) and `main` (L46–128). |
| `search symbol forms_for` | run, ok | 1 match, complete, not truncated. |
| `search symbol main` | run, ok | 12 matches, truncated. Ambiguous. |
| `callers --name forms_for` | run, ok | matched=1, contributing `forms_for`. 1 caller, `main`, Exact. |
| `review blast-radius forms_for --reverse` | run, ok | matched=1. total_affected=1, modules [`recall`], entry point `main`. |
| `review blast-radius main --reverse` | refused (disambiguation) | 12 candidates. This leg is `UNKNOWN`. |
| `review impact` 32–43 / 57–64 / 117–120 | run, ok ×3 | 1 / 0 / 0 impacted. Not truncated. |
| `file read` recall.py, Makefile 55–85, compose.py 95–115, overlay.py 30–50 | run, ok | Manual. |
| `file grep` ×6 | run, ok | Several truncated at 20 results. `ref-11` was opened (about 2.2k tokens). Manual. |

`deps reverse --module recall` was not run: the only affected module is the target's own, so it could not change the verdict.

Omitted count: 0.
