# impact: build core (Gate 3)
<!-- sf-impact result, 2026-11-11, HEAD 9708e34, manual tier (SMTC unhealthy); saved by the main agent from the returned report -->

**Verdict: breaks: none for all 5 symbols.** By this agent's definition the reach is WIDE for `rule_id`, `vkey` and `NAME_KINDS`, because their dependents sit in other modules: `overlay*.py`, `coverage.py`, `tools/recall.py` and `lang/javascript.py`. The reach is NARROW for the schema and for `validate()`. Tier: Manual. The callers come from `grep -rn`. The planned `rule_id`, `vkey` and schema were also checked in memory (Python run, no files written) against every committed map and surface, and the existing outputs did not change.

The files are unchanged between the repo-view base `4fb96b6` and HEAD `9708e34`: `git diff --stat 4fb96b6..HEAD -- build tests tools schema Makefile` is empty. Every line number the four repo-view files cite still holds. They miss a few callers, which are added below and marked **(new)**.

## build/generate.py `rule_id(lang, lab, api, stem=None)` (:77-86)

| Caller or reader | Kind | Behaviour or output changes? |
|---|---|---|
| generate.py:114 in `build()`, reached through `main()` :245-254, Makefile:64 (`drift`, `--check`), Makefile:94 (`generate`) | production | No. Of 111,144 comparisons (each entry×label of all 15 maps, plus every surface id of every map with one label), 0 differ and 0 are refused by `^[A-Za-z0-9._-]+$`. The 7,395 committed `^- id:` lines under `rules/` contain 0 outside the alphabet. |
| **(new)** Makefile:570 `feasibility-express`, an inline `generate.build(...)` | Makefile | No. These are JS ids, and the hook returns the same `rule_id_part`. |
| overlay.py:31 (import), :118 `rule_id(doc["lang"], lab, sym.id)`, run by Makefile:295 (`regress-go`) | production, Go maps | No. These are Go ids and fall back to line 86. `build/` is on `sys.path` because the script lives there, so the new `import_module("lang.go")` resolves. |
| overlay_javascript.py:60 (import), :245 | production | No. These are JS ids. The unlabelled branch at :245 (`poi-javascript--…`) and the `overlay-…--file` ids at :247 do not go through `rule_id`, so the new check does not cover them. Both are encoded with `rule_id_part`, so they stay inside the alphabet anyway. |
| **(new)** docs/plans/js-map/evidence/feasibility-js.py:96 (`import overlay_javascript`, transitive) | evidence script | No. |
| docs/plans/python-surface-gaps/evidence/rule-superset.py:21, :468 | evidence script | No. These are Python ids, and `build/` is put on `sys.path` at :18. |
| test_generate_javascript.py:17 (import) | test | Only by importing `lang.go`, `lang.python` and `lang.java` on first call. Their module level only defines constants and imports `common` (checked with ast). |
| Transitive id readers: tools/compose.py:184 (`poi-<stem>-` prefix), plus feed, recall and floor through the metadata | tools | No, because no existing id changes. |

**Tests that pin the current behaviour and must keep passing:**
- test_generate_javascript.py:36-40 (T21: Go, Python and Java ids are byte-identical)
- test_generate_javascript.py:24-33 (T21, JS id at :31; needs the engine)
- test_generate_javascript.py:46-62 (T21b: injectivity over the whole JS surface, regex at :54, literal pairs at :59-62; all 12 literals simulated identical)
- test_generate_javascript.py:184-200 (E24, stem ids)
- test_generate_javascript.py:209-217 (E24 hostile map)
- test_generate_javascript.py:219-233 (E24 injectivity, plus the Go id at :232)
- test_generate_javascript.py:247 (E25, byte-for-byte tree against `rules/javascript-ext-express`)
- test_lang_javascript.py:1019-1042 (T23 expects a `ValueError` matching `skip_literal`; it is unaffected only because the ids are valid and `rule_id` runs at :114, before `matching` at :119)
- test_overlay_javascript.py:457-461, :492 (E38), :506-517 (E38b, overlay ids)
- test_lang_java.py:45 and test_generate_java.py (`generate.build` on the real Java surface)
- the `make drift` guard at Makefile:64

**Notes for the design:**
1. After the change, every `rule_id` call imports `lang.<lang>`. A caller with a `lang` that has no module now gets `ModuleNotFoundError` where today it falls back to line 86. No current caller does this, and every caller already has `build/` on `sys.path`.
2. The check inside `rule_id` covers `generate` and `overlay.py`, but not the ids built directly at overlay_javascript.py:245 (unlabelled branch) and :247.
3. A future `overlay_php.py` should build its ids through `rule_id`, or check them itself.

breaks: none

## build/common.py `vkey(v)` (:58-71)

| Caller or reader | Kind | Behaviour or output changes? |
|---|---|---|
| common.py:210 `excluded_by` (direct; the only production caller) | production | No. All 41 distinct `since` and `as_of` strings across the 15 maps and their surfaces give the same key from the old and new `vkey`. None starts with `p`, and `re.match` anchors at the start, so `php…` cannot match an earlier format. |
| → coverage.py:30 `dispositions`, reached by Makefile:65 (`drift`, `coverage.py --check`) and Makefile:95 | production | No. |
| → lang/javascript.py:2116 (`check_entries`, called from validate.py:63-65) | production | No. |
| → evidence scripts using `dispositions` (**new** to the list): java-map/evidence/crosscheck-java.py:42,:151; js-map/evidence/crosscheck-javascript.py:72,:406; express-map/evidence/crosscheck-express.py:107,:444; python-surface-gaps/evidence/crosscheck-static.py:4-5 | evidence | No. |
| build/surface_go.py:32 defines its own, unrelated `vkey` | n/a | Not affected. |

**Tests that must keep passing:**
- test_common.py:69-74 (mypy, go, and `vkey("2.3.1")` raising "bad version")
- test_common.py:76-86 (jdk; `"jdk27.1"` raises)
- test_common.py:88-93 (mixed formats are refused)
- test_common.py:134-146 (node; `"node22.1"` raises)
- test_common.py:168-180 (E16, express)
- test_lang_java.py:110-134 (the `excluded_by` sweep at :134)
- test_generate_javascript.py:266 (E29, `coverage.py --check`)

No test asserts that a `php…` string raises. As a side check, `('php', (8, 10)) > ('php', (8, 6))` holds.

breaks: none

## build/common.py `NAME_KINDS` (:30-32)

| Caller or reader | Kind | Behaviour or output changes? |
|---|---|---|
| common.py:228 `name_groups`, the only production index. It reads `NAME_KINDS[doc["lang"]]` only when `"import" in via`, because the `and` short-circuits. | production | No. Existing keys are unchanged, and nothing iterates over the keys. |
| → generate.py:108; overlay.py:104; tools/recall.py:586, :590 (Makefile `regress-*`) | production | No. |
| → **(new)** docs/plans/python-map/evidence/probe-6/compare.py:11, :16 | evidence | No. |

**Tests:** test_common.py:86 (the java value), :162 (the javascript value), :115-131 (python `name_groups`) and :148-162 (JS `name_groups`).

breaks: none

## schema/map.schema.json (`lang` enum :16-21, new `allOf` branch, `skip_literal` description :369)

| Reader | Kind | Behaviour or output changes? |
|---|---|---|
| validate.py:15 (load), :24 (`Draft202012Validator`), reached by Makefile:57 (`validate`, also run by `check` and `generate`) and Makefile:568 | production | No for existing maps. I appended `php` to the enum and a fifth `allOf` branch (api pattern, `as_of` `^php\d+\.\d+$`, the kinds enum, no `skip_literal` ban, new description), then re-validated all 15 committed maps: the error lists are identical (0 each). Go, Python and Java still refuse `skip_literal` at `entries/0`. |
| test_validate.py:198-206 (T28) runs `next(b for b in schema["allOf"] if b["if"]["properties"]["lang"]["const"] == "javascript")` | test | No, provided the PHP branch uses the same `if.properties.lang.const` shape or comes after the JS branch. With the branch appended, the branch order is python, java, go, javascript, php, and the lookup succeeds. |
| test_common.py:176-180 (E16 validates an Express doc) | test | No. |
| The descriptions (:255, :369, :442) | — | Inert: nothing in build, tools, tests or evidence reads a schema `description`. |

**Tests that must keep passing:**
- test_validate.py:62-87 (python, go, and every Go map)
- test_validate.py:181-212 (T28, including :208-212, which validates every non-`javascript*` map)
- test_validate.py:214-225 (T29 `differs`)
- test_validate.py:227-239 (T29 `skip_literal` ban, looping over go, python and java)
- test_common.py:168-180

**Couplings:**
1. Once `maps/php.yaml` exists, the T28 test at :208-212, `make validate` (`MAPS := $(wildcard maps/*.yaml)`, Makefile:24) and `generate.py main()` all include it, so the PHP map must validate cleanly from its first commit.
2. The test at :227 ("valid on javascript only") stays green but no longer describes the whole rule. A PHP positive twin is needed.
3. The enum change and the branch must ship together. A `php` enum value with no branch would leave PHP maps unconstrained.

breaks: none

## build/validate.py `validate(path)` (:18-84)

| Caller | Kind | Behaviour or output changes? |
|---|---|---|
| validate.py:154 `main()` ← Makefile:57 (`validate`, and so `check` and `generate`), Makefile:568 (`feasibility-express`) | production | No. The new block is gated on `doc["lang"] == "php"`, and no committed map has that `lang`. |
| test_validate.py:60, :70, :79, :87, :115, :139, :143, :156, :179, :212, :224, :238, :248, :293, plus the subprocess run at :343 | tests | No. They use only the python stand-in, go, java and javascript. |
| Through the Makefile, `java-test` (:133) and `js-test` (:178, `JS_SHARED_TESTS`) re-run test_validate and test_common | Makefile | No. |

No evidence script imports `validate`. Every test listed above must keep passing: :62-87, :117-127 (T24), :129-148, :150-158, :181-239, :241-276 (T25), :295-345 (E26, E26b, E27, E28).

**Placement and correctness notes for the PHP block:**
1. It must sit after the schema early return (:31-32) and after `load_surface` (:36).
2. For a name like `stream.compress.zlib://`, `split_api` returns `pkg="stream"` and `name="compress.zlib://"`, which is correct only as long as no declared module starts with `stream.`. `Sym.owner` and `Sym.member` would mis-split it (repo-view-common item 4). Taking `sym.id[len("stream."):]` when `sym.pkg == "stream"` avoids that.
3. `:` is outside the rule-id alphabet, so every mapped stream row relies on PHP's `rule_id_part` encoding it. Otherwise the new `rule_id` check will refuse it.

breaks: none

**SMTC receipt:**
- `search symbol`, `callers`, `review blast-radius --reverse`, `review impact`: not run (caller: SMTC unhealthy).
- Fallback, per the caller's constraint: `grep -rnI` over `build/ tools/ tests/ docs/plans/*/evidence Makefile`; `sed -n` and `cat -n` reads; `python3 -I` ast scans of `build/lang/*.py` module-level statements; and in-memory `.venv/bin/python3 -I` simulations of the new `rule_id`, `vkey` and schema. No files were written, and no tests or make targets were run.

Limitations: Manual tier. The caller lists come from text search, so a dynamic `importlib` or `getattr` call that does not spell the symbol's name could be missed. The simulations reproduce the planned code from the packet's description rather than from a diff, and stand in for the `make drift` and `make check` evidence, which was not run. The PHP api pattern and the kinds used in the schema simulation are placeholders; any test pinning the PHP branch must be written against `build/surface_php.py`'s grammar once it exists.
