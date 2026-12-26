# repo-view: tests/tools/test_floor.py (Gate 3 grounding)
<!-- sf-repo-view result, 2026-11-11, HEAD 4fb96b6, manual tier (SMTC unhealthy); saved by the main agent from the returned report -->

**Tier:** manual (SMTC unhealthy, as the caller reported; no smtc leg ran; no tests run). File: <repo>/tests/tools/test_floor.py (309 lines). Runners: Makefile:70, :91, :133, :178 (`JS_SHARED_TESTS`).

## Declarations

| Declaration | Lines | Purpose | Enumerates languages? |
|---|---|---|---|
| `ROOT`, `FLOOR`, `GO` | 10-12 | paths; Go fixture at `tests/tools/fixtures/floor/go` | — |
| `floor(*args)` | 15-17 | runs floor.py with a 60 s timeout | — |
| `GoDefaults.test_default_flags_print_the_saved_gosec_recall_line` | 20-26 (23-26) | default flags print exactly `expected.txt` | Go |
| `PY_FLAGS` | 29-30 | the nosec flags | — |
| `point(f, line)` | 33-35 | builds a record | — |
| `Python` (setUp 41-46, write 48-53, 4 tests 55-87: marker line only, 0/0 only with allow-empty, `--files` restriction including a `-r.py` name, colons in a name) | 38-87 | same-line mode | Python |
| `KEYS`, `SPANS` | 91, 92-102 | span fixtures | — |
| `JavaScript.test_JS_T46_ext_repeats_and_each_language_keeps_its_own` | 105-127 (109-127) | `--ext` repeats; `.js` and `.ts` only; one `--ext .py`; no `--ext` means `.go` | **yes**: `.js .ts .py .go` |
| `Spans` (setUp 133-143, run_floor 145-148, 9 T30 tests 150-261) | 130-261 | span mode: lines, misses without source text, 0/0, refusals, malformed spans or keys, dedupe, exclusive flags | Java |
| import `test_java_map` (`FIXTURES, Oracle, needs_jdk`) | 266 | — | — |
| `MULTI` | 268-277 | Java source | — |
| `SpansFromTheOracle.test_T30_identical_oracle_spans_lines_are_one_span` | 281-305 (286-305) | oracle spans dedupe | Java |

**Language-enumerating test:** `JavaScript.test_JS_T46` (the extension set at 111-115, assertions 119-127).

## What the PHP map changes (tests to add)

A `Phpcs` class, red first, using `Python.setUp`/`write` as `JavaScript` does (107). Cases:
- A trailing `// phpcs:ignore <listed code>` covers its own line.
- A stand-alone one covers the next line (and its own).
- `#`, `/* */` and docblock forms.
- A `disable`…`enable` block covers every line inside it, and an unclosed block runs to EOF.
- `enable <code>` closes only that code.
- A bare `phpcs:ignore`, an unlisted code, `NOSONAR` and `@phpstan-ignore-line` are not sites and are counted apart (C20).
- `.phtml` is searched; `.inc` is not.
- A stand-alone marker on the last line does not crash.
- `--misses` prints `file:line` and keys only, never code (C38; see `test_T30_misses_print_listed_keys_only_and_no_source_text` at 157-166 for the model).
- An empty or malformed keys file exits 2.
- `--phpcs` with the grep flags or `--spans` is refused.
- 0/0 with `--allow-empty`.

T46 should gain a check that a `.php` file is not picked up by the JS or Go defaults, so each language keeps its own. GoDefaults and every existing expected string stay byte-identical.

---
