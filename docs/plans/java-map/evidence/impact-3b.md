# Gate 3 impact, part 2 (2026-09-29)

sf-impact on `feed.is_test`, `feed.main`'s anchor fallback and stats, `validate.validate`'s hook and `corpus.load`'s `langs` (gate-3-qa R2). Manual tier. Saved verbatim by the main agent.

The verdict is **UNKNOWN** at graph grade: the call-graph checks timed out or failed. Reading the source directly, each change is low risk for Go and Python if it is guarded as proposed. The real problem is test coverage: nothing in the unit tests pins feed.py's Go behaviour, so a Go regression there would go unnoticed.

SMTC was not fully broken. Symbol lookup and file inspection worked; the callers and blast-radius checks did not. So everything below comes from reading files and searching text by hand. Line numbers are one-based.

## 1. `tools/feed.py` `is_test` (lines 91-98)

**Callers:**
- The only caller is feed.py:178, `"test": is_test(path)`.
- `path` is the root-stripped path (144-146). If `--root` is not a prefix, the path stays absolute.
- Readers of the resulting `where.test` field:
  - tools/compose.py:44 drops test points unless `--include-tests`.
  - tools/recall.py:113 skips test points.

**What it relies on:** `.py` files get their own branch (94-97). Every other extension, `.java` included, falls through to the Go rule at line 98: `_test.go` suffix or a `/testdata/` segment. So a `.java` file under `testdata/` is flagged as a test today.

**Break risk for Go/Python:**
- Low if the new branch is keyed on `path.endswith(".java")` and sits between the `.py` branch and line 98.
- It breaks Go if the `src/test/` check is not tied to the extension: a `.go` file under `src/test/` would become a test and drop out of compose and recall.
- Use the `f"/{path}"` idiom so a `src/test/` at the repo root matches, as line 97 does for Python.

**Tests that pin it:**
- tests/tools/test_feed.py:43-50 covers the Python paths only.
- **No test pins the Go branch.** A search of tests/tools/ for `_test.go`, `testdata`, `package-var` and `go_package_decl` found nothing.

## 2. `tools/feed.py` `main`: anchor fallback, stats, escaping (lines 101-220)

**Callers:**
- Makefile:146 (regress-go) runs it with `2>/dev/null`, so Go never sees the stats.
- Makefile:177 (regress-python) keeps stderr, so the stats reach the make output.
- tests/tools/test_feed.py:25 runs it as a subprocess.

**Readers of the output:**
- tools/compose.py:44 and :54 join on `(file, function, function_line)` and skip records with no `function`.
- tools/recall.py:113-119 and tools/floor.py:54-55 read `where.file`, `where.line` and `labels`.
- tools/oracle/go/main.go:349 relies on the same `function_line` key.

**The anchor chain (155-164):**
- 157: the `$F` branch fires for any extension; it checks only that the matched lines start with `func`.
- 159: `.go` → `package-var`.
- 161: `.py` → `<module>`, scope `module`.
- 163: `scope="package"` catch-all.
- A `.java` branch before 163 doesn't overlap the Go and Python branches, since they are keyed by extension.
- Side effect: Java records gain a `function`, so compose will now group them, the same way Python `<module>` records are grouped today.

**Stats:**
- The Counter (112) is printed as a single JSON line (220). test_feed.py:31 parses **all of stderr** with `json.loads`.
- So any extra stderr line breaks all four test_feed tests. The new counters must go into the same dict.
- "Only when non-zero" holds automatically if they are only ever incremented. Pre-seeding them to 0 would print them.
- test_feed.py:58-60 (`refused_path` absent on a Go scan) is the pattern a matching guard would follow.

**Escaping:** Go and Python records are unaffected only if the escaping is limited to `.java`. If it runs on every record, the `function` join key changes for Go and Python.

**Other checks to keep:** refused paths (117-119) and overlay de-duplication (208-217) are untouched and must stay ahead of, or independent from, the new work.

**Tests that pin it:**
- test_feed.py:37-41: Python `<module>` anchor.
- test_feed.py:52-56: `refused_path` and `emitted` counts.
- test_feed.py:58-60: no `refused_path` on a Go scan.
- **Nothing pins** the `$F`, `package-var` or `package` branches.

## 3. `build/validate.py` `validate` (lines 17-78)

**Callers:**
- validate.py:87, inside `main`.
- Makefile:31-32 (`validate`), which runs under `check` (Makefile:23) and `generate`.
- tests/tools/test_validate.py:60, :70, :79 and :87.
- Nothing in build/ or tools/ imports it.

**What it relies on:** the module is loaded as `importlib.import_module(f"lang.{doc['lang']}")` (34). build/lang/go.py and python.py define no `check_entries`; the search found none. The test stand-in at test_validate.py:43-44, patched in at :53, has only `VIA_ENUM`.

**Break risk:**
- Calling `lg.check_entries` directly raises `AttributeError` for go.yaml, every go-ext-*.yaml, python.yaml, and the stand-in. That breaks `make validate` and `make check`.
- The call must be `getattr(lg, "check_entries", None)`.
- The hook must add to `errs`, not return early, or it hides the exclusion errors (63-77).
- It must not change `surface`, which the exclusions loop reads again at 68.
- It never sees a document with schema errors, because of the early return at 30-31.

**Tests that pin it:**
- test_validate.py:62-64: the Python map is clean, and `var` is rejected.
- test_validate.py:66-71 and 73-81: the exact error lists.
- test_validate.py:83-87: every Go map still validates with `[]`.

## 4. `tools/corpus.py` `load` (lines 27-61)

**Callers:**
- corpus.py:186, the only caller, inside `main`. It runs for every subcommand and loads every entry.
- Invoked by tools/fetch-corpus.sh:8 (`fetch`) and Makefile:130/167/168 (`verify` and `files`, in regress-python only).
- regress-go (Makefile:134-154) never calls corpus.py; it only checks that the corpus directory exists.

**What it relies on:**
- `langs` is read unchecked (49) and stored in `Corpus` (17), but nothing reads it yet.
- `files` hard-codes `.py` (127), and so does its error message (214).

**Break risk:**
- corpus.yaml passes the proposed rule. The five Go corpora have `[go]` (lines 8, 12, 16, 20, 24), jinja, pip and borg have `[python]` (28, 36, 42), and stapler has `[java]` (32).
- Because `load` checks every entry, one bad `langs` would make `fetch` of any corpus, Go included, exit 2.
- `files` on a Go corpus will now fail, but nothing does that today.
- A new `langs` error should go through `bad("langs", …)`, so it gets the `field langs` message that test_corpus.py:82-83 checks for the other fields.

**Tests that pin it:**
- Every config in test_corpus.py includes `langs: ["python"]`: lines 70, 92, 152, 174, 258, 285.
- test_corpus.py:72-83: an invalid field exits 2 and names the field.
- test_corpus.py:230-234: the exact text `no in-scope .py files`.
- test_corpus.py:240-272: `.pyx` and `.c` are excluded from the output (263).
- tests/tools/test_regress.py:110-113 writes `langs: ["{lang}"]`; test_regress.py:168-177 uses `lang="go"` with regress-go, which never calls `load`.

## Extra: does anything read `.gitignore`?

**Not found.** I searched tools/, build/, tests/tools/, Makefile and tools/scan.sh for `gitignore`, `check-ignore`, `--ignored` and `exclude-standard`.

The only hit is test_corpus.py:222-228, which writes a `.gitignore` inside a temporary corpus repo. It proves that `files` lists only tracked files (via `git ls-files`) and never ignored ones. It never reads this repo's own `.gitignore`.

## Tier and limitations

- **Tier:** Manual (file and text evidence only).
- **Graph checks failed:**
  - Both `callers` runs failed: `is_test` timed out after 100 s, and `validate` returned `analysis_failed` because the workspace parse was incomplete.
  - Reverse blast-radius timed out, so neither caller counts nor module reach come from the graph.
  - Impact analysis was not run.
- **Text-search limits:** the search covered the 460 tracked files outside `rules/`, `tests/*/generated/` and `coverage/`. It cannot prove there are no other dynamic callers.
- **Next step:** `proposedNext: sf-smtc-doctor health`. The failing command was `smtc callers --root <repo> --name is_test --limit 5 --format json --max-tokens 2048 --session-id sf-sf-change-impact-2026-09-29`.

## Main gaps the Gate 3 design should name

1. No unit test pins feed.py's Go behaviour: `_test.go`, `testdata/`, `package-var`, the `$F` branch, `package` scope, or which stats keys are absent. Only recall on the Go corpora would catch a regression.
2. The `check_entries` hook has to be optional because of the test stand-in and the Go and Python lang modules.
3. test_feed parses all of stderr as one JSON object.

## SMTC receipt

| Operation | Status | Outer / inner | Interpretation |
|---|---|---|---|
| search symbol `is_test` | run | ok / 1 of 1 | feed.py lines 90-97 (zero-based); parse loss in 2 test fixtures, enumeration incomplete |
| search symbol `main` | run | ok / 6 of 29 | truncated; feed.py `main` not among the 6; located by inspect and read |
| search symbol `validate` | run | ok / 3 of 3 | validate.py lines 16-77 (zero-based) |
| search symbol `load` | run | ok / 6 of 10 | truncated; corpus.py lines 26-60 (zero-based) found |
| inspect file tools/feed.py | run | ok | first 5 declarations only (limit 5) |
| callers `is_test` | run | fail: timeout | no graph evidence |
| callers `validate` | run | fail: `analysis_failed`, parse incomplete | no graph evidence |
| review blast-radius `is_test --reverse` | run | fail: timeout | no graph evidence |
| review blast-radius, other three; review impact | not run | n/a | skipped after the same timeouts |

Fallback: direct reads and grep, as the packet directed.

Files:
- <repo>/tools/feed.py
- <repo>/build/validate.py
- <repo>/tools/corpus.py
- <repo>/corpus.yaml
- <repo>/Makefile
- <repo>/tools/compose.py
- <repo>/tools/recall.py
- <repo>/tests/tools/test_feed.py
- <repo>/tests/tools/test_corpus.py
- <repo>/tests/tools/test_validate.py
- <repo>/tests/tools/test_regress.py
