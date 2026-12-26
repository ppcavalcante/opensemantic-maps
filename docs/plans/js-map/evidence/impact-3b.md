# Gate 3 impact, part 2 (2026-10-08)

sf-impact on `generate.rule_id`, the `lg.render` call and `floor.py --ext` (gate-3-qa QA3-5). Manual tier. Saved verbatim by the main agent.

**Verdict: WIDE, Manual tier.** The three changes sit in shared code that Go, Python and Java all go through, and `rule_id` has a reader in another module (`build/overlay.py`). That makes it WIDE by this agent's rule. But each break path is small and loud, and an existing test or `make check` catches it.

## 1. `build/generate.py` `rule_id` (lines 77–78, encoding JS ids only, C62)

**Callers:**
- `build/generate.py:103` calls `rule_id(lang, lab, sym.id)`.
- `build/overlay.py:31` imports it, and `:118` calls it as `base = rule_id(doc["lang"], lab, sym.id)`. Line 134 then builds `f"overlay-{base}--{slug}"`.
- `docs/plans/python-surface-gaps/evidence/rule-superset.py:21,468` also imports it. That is an evidence script, not on any make path.

**Readers of the id string:**
- `tools/test-rules.sh:46-47` collects ids with `grep -ho '^- id: [^ ]*'` and positives with `ruleid:`, split on `,` and stripped of spaces. An id holding a space or a comma would break both. Ids drawn only from `[A-Za-z0-9_-]` are safe.
- `tools/feed.py:247` sets `"rule": r["check_id"].split(".")[-1]`. A `.` left in a JS id would cut the `rule` field short. The C62 alphabet has no `.`, so this holds.
- `build/generate.py:193-197`, the tricky-entry check, looks for each id as a substring of the hand-written fixture.
- `tools/scan.sh:72-78` splits `check_id` on `.` for its summary table.
- **Parse-back:** only `tests/tools/test_lang_java.py:311` takes the id apart, with `cid.rpartition("--")[2]`. That is a Java test on Java ids. No tool in `tools/` or `build/` splits an id on `--`. `recall.py` and `compose.py` never matched a grep for `check_id`, `.rule` or `"rule"`.

**Break path:** none for Go, Python or Java, as long as the new encoding branches strictly on `lang == "javascript"` and leaves the existing `replace('/', '_').replace('.', '-')` untouched. If the shared encoding changed instead, every Go, Python and Java id and every `overlay-` id would change.

**Guard:**
- `make check` drift (`generate.check`, lines 203–225) fails on any change under `rules/` or `tests/*/generated`.
- Java ids are pinned in tests: `tests/tools/test_generate_java.py:61,155-156` and `tests/tools/test_lang_java.py:193,261-262,338-339,380-381`.
- **Gap:** no test pins an overlay id or a Go or Python id directly; only drift covers them, and overlay output is per-project and never committed.

## 2. Fixture loop over `EXTS` and the `lg.render(...)` call (`generate.py:188-189`, C41)

**Signatures:** all three are `render(imports, items, rid_by_api)`, with no `*args`, `**kwargs` or default:
- `build/lang/go.py:459`
- `build/lang/python.py:581`
- `build/lang/java.py:880`

`build/fmt_map.py:22` has a `render(text)` with the same name but is unrelated.

**Callers:**
- `generate.py:189` is the only call, written as `(d / f"{i:02d}.{lg.EXT}").write_text(lg.render(f["imports"], f["items"], rid_by_api) + "\n")`.
- No test calls `render` directly. The searches found no other call, import or monkeypatch.
- Tests reach it through `generate.build`: `tests/tools/test_lang_java.py:45`. `tests/tools/test_generate_java.py:20` also imports `generate`, but the calls I saw there use `dump_rules`.
- `lg.EXT` is also read at `generate.py:193` for the hand-written fixture path.

**Break path:**
- Passing the extension as a fourth positional argument, or as a keyword, to every language raises `TypeError` in all three modules on the first role. That is loud, not silent.
- Safe forms are to pass it only when the module defines `EXTS`, or to add `ext=None` to all three signatures and ignore it there.
- `getattr(lg, "EXTS", (lg.EXT,))` gives one pass with the same `01.go`/`.py`/`.java` names, so the output is byte-identical.
- **Silent risk:** if the per-extension loop wraps pass 2, `synth` and `name_hits` run again and change `f["items"]` a second time. That would only show up as drift. Keep the loop around the write alone, with `render` pure.
- The `n_files` count in the printed summary changes only for JS.

**Guard:**
- `make check` drift catches any change to the generated files.
- `tools/test-rules.sh` picks up `generated/<base>/*` of any extension.
- `test_lang_java.py`'s `generate.build` tests would raise `TypeError`.

## 3. `tools/floor.py --ext` made repeatable (C46)

**Current state:**
- `floor.py:143` defines `ap.add_argument("--ext", ...)` with an implicit `default=None`.
- The `--spans` guard at `:160-161` errors if `a.ext is not None`.
- `:163` then sets `a.ext = ".go" if a.ext is None else a.ext`.
- `a.ext` is used in two places: `:173` builds `--include=*{a.ext}` for the `grep -r` path, and `:178` filters with `f.endswith(a.ext)` on the `--files` path.

**Callers:**
| Location | Call | Path it takes |
|---|---|---|
| `Makefile:202` (Go) | default flags, no `--ext` | `grep -r` |
| `Makefile:232` (Python) | `--ext .py ... --files` | `endswith` |
| `Makefile:290` (Java) | `--spans/--keys`, no `--ext` | guard must still let it through |
| Docstring `:5-6,28`, `docs/TOOLING.md:326-327` | usage examples | — |

**Tests** in `tests/tools/test_floor.py`:
- `GoDefaults` (about line 23) checks the default output byte for byte against `fixtures/floor/go/expected.txt`.
- The Python tests use `PY_FLAGS` with `--ext .py` (about line 29), including the `--files` cases.
- `test_T30_spans_mode_excludes_the_marker_flags` (near the end of the file) expects `--ext .java` together with `--spans` to exit 2.

**Break paths:**
- **(a)** `action="append", default=[".go"]` breaks two things. The guard at `:160` sees a non-`None` value on every Java run, so `Makefile:290` exits 2. And `--ext .py` appends to `.go`, so it becomes `[".go", ".py"]`.
- **(b)** Turning the list into the string `"*['.py']"` in `--include`, or passing a list to `endswith`, raises `TypeError` or silently matches nothing. With `--allow-empty`, the Python call would then print a misleading `0/0`.
- **(c)** `nargs="+"` would swallow the positional `root` and `records` if `--ext` came first. All current calls put the positionals first, so this is latent.

**What keeps every call identical:**
- Use `action="append"` with `default=None` and keep the `is not None` guard.
- Then set `a.ext = [".go"] if a.ext is None else a.ext`.
- Emit one `--include=*{e}` per extension. With one extension the grep argv is the same as today.
- Filter with `f.endswith(tuple(a.ext))`.

**Guard:** `GoDefaults`, the Python tests and the T30 spans-exclusion test cover the paths above. `make regress` floor lines are a second check.

## Limitations
- The SMTC graph legs (`callers`, `review blast-radius --reverse`, `review impact`) all hit the 100 s daemon deadline, as the packet expected. They are UNKNOWN, with no transitive or module counts. `proposedNext: sf-smtc-doctor health` with argv `smtc callers --root <repo> --name rule_id --limit 5 ...`.
- The symbol was resolved structurally: `rule_id` at `build/generate.py` zero-based lines 76–77, plus the three `render` definitions. Everything after that is SMTC file reads and greps, which is Manual tier.
- The repo-wide greps were capped at 20 matches and some were full of docs, so a reader that reaches an id indirectly (through a variable, or through jq in other scripts) may be missed. Text search cannot prove there are no other callers.
- The `test_floor.py` line numbers are approximate. I did not read `recall.py`, `compose.py` or the rest of `test_generate_java.py` in full.

**SMTC receipt** (session `sf-change-impact-2026-10-08`)
| Leg | Status | Result |
|---|---|---|
| `search symbol rule_id` | run, ok | 1 match, generate.py lines 76–77 zero-based; parse_loss on 3 files, enumeration incomplete |
| `search symbol render` | run, ok | 5 matches, not truncated |
| `callers rule_id` | run, refused | timeout |
| `review blast-radius --reverse` | run, refused | timeout |
| `review impact generate.py 76-77` | run, refused | timeout |
| `file read`: generate.py 60–240, overlay.py 100–165, floor.py 135–215, test-rules.sh, test_floor.py | run, ok | test_floor.py read through a ref of 3,974 tokens |
| `file grep` ×14 | run, ok | several truncated at 20 matches |
| `file find tests/tools/test_*.py` | run, ok | truncated at 20 |
