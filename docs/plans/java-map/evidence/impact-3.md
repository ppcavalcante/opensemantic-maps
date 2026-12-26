# Gate 3 impact (2026-09-29)

sf-impact on the shared symbols the Java map changes. Manual tier. Saved verbatim by the main agent.

**Verdict: WIDE (Manual tier).** Each of the nine changes stays safe for Go and Python only if it is added beside the current behaviour rather than folded into the shared code paths. Four of them have a concrete break path:

- **`COUNTED` in `tools/recall.py`**: new categories would change Python's TOTAL line.
- **`forms_for` in `tools/recall.py`**: Java kinds reuse Go and Python kind names.
- **The schema's else-branch**: today it means Go.
- **`floor.py --misses`**: if the plan's "no source text" rule (C22) were applied globally, the pinned Python output would change.

The checked guard for "Go and Python must not move" is `make check`'s drift step (`build/generate.py:158-181` for rules and generated fixtures, `build/coverage.py --check` at `Makefile:40`). It compares full file contents, but only for build outputs. Recall, floor and corpus numbers are guarded only by `make regress` plus `docs/BASELINES.md`, and by `test_regress.py`, which skips under `make unit`.

All paths below are under `<repo>`.

## 1. `build/common.py` `vkey` (lines 56-65) gains `jdk27`
- **Callers:** only `excluded_by`, at `common.py:162-165`, and only for glob exclusions. `excluded_by` is called from `build/coverage.py:30`, which runs in `make drift` (`Makefile:40`) and `make generate` (`Makefile:70`).
  - `build/surface_go.py:32` defines a different, unrelated `vkey`.
- **What it relies on:** first matching regex wins, and each format returns a fixed-length tuple (Go always 3). `excluded_by` refuses to compare keys of different formats.
  - The `v` regex has no `$` anchor.
  - Committed `as_of` values: 207 `go1.25`, 20,868 `mypy2.3.1`, and 73 `v1.x`/`v5.3.1`.
- **Break risk:** low if the new tuple is appended, anchored (`jdk(\d+)$`), and cannot match `go…`, `v…` or `mypy…`. A regex inserted earlier that also matches those strings would reclassify Go/Python exclusions, and drift would show it.
- **Guards:** `tests/tools/test_common.py:69-74` (ordering, `bad version`) and `76-81` (format mismatch). No test pins that `jdk…` is rejected today.

## 2. `NAME_KINDS` (`common.py:30`) gains `java`
- **Reader:** only `name_groups` (`common.py:180`). It is called from `build/generate.py:56`, `build/overlay.py:104`, `tools/recall.py:121` and the evidence script `docs/plans/python-map/evidence/probe-6/compare.py:16`.
- **Break risk:** none if the change only adds a key; the existing lookups are unchanged. The lookup short-circuits, so a missing key only raises for an entry with `via: import`.
  - The risk is putting the Java hierarchy groups (C27) inside `name_groups` itself. That changes which API keeps the name shape in generated rules, which drift catches, and it changes recall aliasing, which nothing in `make check` catches.
- **Guards:** `test_common.py:103-117` covers Python groups. There is **no Go `name_groups` unit test**; Go is covered only by drift.

## 3. `surface_header` (100-114), `split_api` (33-53), `load_surface` (72-97) read a Java `# split: module` surface
- **Callers:**
  - `surface_header()[1]`: `build/coverage.py:24`, `build/validate.py:36`, `build/fmt_map.py:31`. Nobody reads `[0]`.
  - `split_api`: `Sym.__init__` (`common.py:16`, every symbol of every surface), `fmt_map.py:34`, and `pkg_of_pattern` (`common.py:140`, Go branch).
  - `load_surface`: `coverage.py:89`, `validate.py:35`, `generate.py:47,51`, `overlay.py:102`, `recall.py:69`, `tests/tools/test_lang_python.py:25`.
- **What they rely on:**
  - A Go surface has no `# split` line, so `packages` is `None` and the uppercase-based path split applies.
  - A Go `# package p name` line fills `PKG_NAMES`, which `build/lang/go.py:34-36` reads (for example `go-ext-gin` has one).
  - `# package` lines must have exactly 4 tokens (`common.py:81`).
- **Break risk:** reading Java through the existing split branch is safe. Adding a third return element to `surface_header` is safe because every caller indexes `[1]`. Changing the `packages is None` branch (for example for `org.omg.CORBA`) would move Go, and **no unit test covers the Go split branch**; only drift, `fmt_map --check` and `test_validate` do.
- **Guards:** `test_common.py:38-44`, `46-50`, `52-58`, `83-96` (split branch only) and `tests/tools/test_fmt_map.py:73` (Python layout).

## 4. `schema/map.schema.json` `lang` enum (16-19) and if/then/else (38-113)
- **Reader:** `build/validate.py:14,23-31`, run by `make validate` over every map (`Makefile:31-33`).
- **Does the else-branch mean Go today?** In practice yes: it applies to every `lang` other than `python`, and the enum allows only `go`.
  - Adding `java` to the enum without its own branch would put Java under Go's rules: Go's API pattern (line 86) and `as_of` pattern (line 95), plus Go kinds.
  - Rewriting as `allOf` of three `if/then` blocks leaves Go/Python validation unchanged, provided the constraints are copied exactly. Error paths are instance paths, so the messages the tests pin would not change.
- **Guards:** `tests/tools/test_validate.py:62-64` (Python `via`), `66-71` (Python refuses `go1.2`, error path `exclusions/0/as_of`), `73-81` (Go refuses Python shapes: `entries/0/api`, `exclusions/0/kinds/0`), `83-87` (every Go map validates). There is no test that the real `maps/python.yaml` validates; `make validate` covers that.

## 5. `tools/recall.py`
- **Callers:** `Makefile:148-149` (Go, `--map-only` and plus overlay; it greps `^TOTAL` and skips on `*"sites 0,"*` at line 150), `Makefile:179` (Python), and `compare.py:12,43`, which imports `forms_for`.
- **`forms_for` (39-59):** it dispatches on kind with no language argument. Go and Python share `method`.
  - `field` goes to Go's branch (`{"write","key"}` for config and sink roles).
  - `class`/`function` go to Python's branch.
  - The write set comes from `lang.python.WRITE_ROLES` (line 31).
  - The function-value set at 134-135 is keyed on `("func","method","function")`.
  - **Risk:** if Java reuses `method`, `field` or `class` and any branch is changed to suit it, Go or Python recall moves. Use Java-only kind names or a language argument.
- **`COUNTED` (35-36):** it both validates `#count` lines (line 82, an unknown category exits 2) and sets the order of the TOTAL suffix (line 95).
  - Only the Python oracle emits `#count` (`tools/oracle/python/oracle.py:547,562`); the Go oracle has none, so Go's TOTAL is unaffected.
  - **Risk:** appending Java categories (`module-info`, `unicode-escape`, the javac-error count) to the shared tuple adds `=0` fields to Python's TOTAL line. That breaks `test_recall.py:151-160` (exact `endswith`) and the pip/borg TOTAL lines recorded in BASELINES. The tuple needs to be per language.
- **`python = doc["lang"] == "python"` (74, used at 91):** it makes an oracle id missing from the surface fatal (exit 3).
  - **Risk:** it must stay False for Go. The Go oracle reports ids of every map; the test feeds `net/http.Get`, which is not in the surface. Write it as `lang in ("python","java")`, never `!= "go"`-style inversions that could cover Go.
- **Name-group covering (121, 136, 139):** the Java hierarchy groups (C27) must be kept apart from Go/Python aliasing. **No unit test** exercises recall aliasing; the test entries have no `via`.
- **TOTAL line (154-158):** any new field changes the Go/Python strings.
- **Guards:** `test_recall.py:78-108` (Python forms), `110-124` (malformed lines, unknown `#count` exits 2), `126-134` (exit 3 with the exact counted string), `136-149` (Go TOTAL exact, no suffix, an out-of-surface Go id tolerated), `151-160`. No Go `field`/`imethod`/`var`/`type` form tests (NOT FOUND in `test_recall.py`).

## 6. `tools/floor.py` gains a declaration-span mode
- **Callers:** `Makefile:151` (Go defaults, only when the corpus contains `nolint:gosec`) and `Makefile:181` (Python flags).
- **What callers rely on:**
  - Positional `root records`.
  - Defaults `MARKER`/`.go`/`//`/next-line (28, 36-45).
  - A point covers a line when it *starts* there (55, 86).
  - The exact output line (87, 81) and the error exit when nothing matched (83-85).
  - `--misses` prints `code[:100]` (91).
- **Break risk:** safe as a new, mutually exclusive option. Applying C22's "never source text" rule to all modes changes Python/Go `--misses` output, and that output is pinned.
- **Guards:** `tests/tools/test_floor.py:21-25` (Go stdout equals `tests/tools/fixtures/floor/go/expected.txt`), `53-59`, `61-68`, **`70-78` (pins the miss line with source text: `  miss -r.py:2  os.system(r)  # nosec`)**, `80-86`.

## 7. `tools/corpus.py` `files` accepts `.java`
- **Callers:** `Makefile:168` (`CORPUS files`), `tools/fetch-corpus.sh:8` (`fetch`), and `test_regress.py` through make.
- **What it relies on:** `.py` is hard-coded at 116, 127 and 214, the last in the message `no in-scope .py files`. The refused count covers in-scope `.py` files only, and it becomes the `refused-path` count in Python's TOTAL. `langs` is loaded (48-49, 60) but never validated or used.
- **Break risk:** accepting `.py`-or-`.java` for every corpus would add `.java` files and refusals to a Python corpus. pip and borg have 0 `.java` files today (`git ls-files` on both), so the numbers would not move now, but nothing pins it. Choosing the extension from `c.langs` avoids this. Changing the error message breaks a test.
- **Guards:** `tests/tools/test_corpus.py:229-233` (exact message), `240-272` (only `.py` listed; `.pyx`/`.c` ignored; 7 refusals), `275-289`, and `67-83` (`langs` present but not checked).

## 8. `tools/test-rules.sh` gains `--timeout 0`
- **Caller:** `Makefile:48` (`make test`, part of `check`). It loops over every `rules/*/*.yaml` (lines 33, 38), so Java rule tests join automatically once `rules/java` exists.
- **Break risk:** it changes the harness for all of Go (11 rule directories) and Python.
  - Expected effects: load-induced failures stop (Known limit (g)), and a pathological rule can hang `make check` with no cap.
  - It changes no generated bytes.
  - The engine's `scan --help` lists `--timeout` (0 means no limit). **Whether `--test` mode honours it is not measured.**
- **Guards:** none (NOT FOUND: searched `tests/tools/` for `test-rules`). The nearby guard is `tests/tools/test_scan.py:51-55,57-61`, which pins `--timeout 0` in `scan.sh`'s `SCAN_FILES` mode only. Do not extend that to `scan.sh`'s default mode (Go regress).

## 9. `Makefile` `regress` and `check`
- **Relied on:**
  - `GO_MAPS`/`PY_MAPS` are chosen with `grep '^lang: go'` / `'^lang: python'` (17-18); `lang: java` matches neither.
  - `regress: regress-go regress-python` (132).
  - `check: validate drift unit test` (23). `validate` and `drift` loop over all `$(MAPS)` (32-33, 39-40), so a Java map joins `check` automatically.
- **Break risk:** adding `regress-java` beside the others does not affect Go/Python if it uses its own `JAVA_MAPS`/`JAVA_CORPORA`. Two cautions:
  - Under `make -j` the three recipes would run in parallel against the same `scan-results/`.
  - A Java failure in `validate`/`drift`/`test` now fails `check` for every language (coupling, not byte movement).
  - `test_regress.py` calls `regress-python`/`regress-go` directly with variable overrides, so renaming those variables breaks it.
- **Guards:** `tests/tools/test_regress.py:130-146`, `148-166`, `168-177`, `179-188` and `190` onward. They run only under `make oracle-test`; under `make unit` they are skipped.

Omitted: 3 evidence scripts under `docs/plans/python-map/evidence/` that load surfaces or reimplement `name_groups`/`forms_for`. They are outside `make check`.

**Limitations:**
- **SMTC:** the resolution leg worked (`search symbol vkey`, 2 declarations, `enumeration_complete: false`, 2 parse-error files). The mandatory graph legs failed: `callers` hit the 100 s daemon timeout, and `review blast-radius` returned `analysis_failed` ("workspace source parse is incomplete"). `review impact` was not run. Following your note that SMTC is broken, I read files and ran `grep` directly.
- **Evidence quality:** callers come from text search, not a call graph. `importlib` dispatch on `lang.{lang}` (`generate.py:46`, `validate.py:34`, `overlay.py:101`) is invisible to both.
- **Not run:** no tests were run and no engine behaviour was measured except `--help`.
- **Next step:** `sf-smtc-doctor health` for `smtc callers --root <root> --name common.vkey --limit 5 …`.

**SMTC receipt**
| Leg | Argv (redacted) | State | Outer / inner | Fidelity | Interpretation |
|---|---|---|---|---|---|
| resolve | `search symbol --name-pattern 'vkey' --limit 6` | run | ok / 2 of 2, enumeration incomplete | 207 files, 2 error nodes, not truncated | `build/common.py` 0-based span 55-64; the `surface_go.py` `vkey` is a different function |
| callers | `callers --name common.vkey --limit 5` | refused | error `timeout` | — | no evidence |
| blast-radius | `review blast-radius --symbol common.vkey --reverse --include-resolution` | refused | error `analysis_failed` | — | no evidence |
| impact | `review impact …` | not run | — | — | not reached after the graph legs failed |
