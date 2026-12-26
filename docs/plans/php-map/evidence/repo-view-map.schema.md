# repo-view: schema/map.schema.json (Gate 3 grounding)
<!-- sf-repo-view result, 2026-11-11, HEAD 4fb96b6, manual tier (SMTC unhealthy); saved by the main agent from the returned report -->

sf-repo-view, 2026-11-11, HEAD `4fb96b6`, **manual tier**. **Verdict: FAILED on the SMTC leg only** (not run, by your instruction). The read is complete: `cat -n` (448 lines), and `python3 -I` `json` for the branch order (`python, java, go, javascript`) and `$defs` keys (`api, indices, labels, entry, exclusion`).

**Gate 2 line check.** The file is unchanged since `9fb65b7`. These single-line citations are exact: `:14-22`, `:41-98`, `:55`, `:58-71`, `:78`, `:99-148`, `:113`, `:127`, `:149-205`, `:163`, `:186`, `:206-251`, `:221`, `:231`, `:356-360`, `:367-370`, `:441-443`. The corrections are to block ends:

| Gate 2 cite | Corrected | Note |
|---|---|---|
| `allOf :40-251` | `:40-252` | |
| Python kinds `:80-91` | `:80-92` | enum items 83-89 |
| Java kinds `:129-141` | `:129-142` | items 132-139 |
| Go kinds `:188-198` | `:188-199` | items 191-196 |
| JS kinds `:235-243` | `:233-244` | the cited range is the enum (items 236-242) |
| `via` enum `:327-339` | `:327-340` | items 333-338 |

Gate 2 left two bans uncited: Java's `skip_literal` ban is 116-120 and Go's `differs`/`skip_literal` ban is 166-179.

## Declarations

| Declaration | Lines | Purpose |
|---|---|---|
| `$schema`, `$id`, `title`, `description` | 2-5 | Draft 2020-12 header |
| top-level `type`, `additionalProperties: false`, `required` | 6-12 | `lang`, `surface`, `entries` required |
| `properties.lang` | 14-22 | **`enum` 16-21: `go python java javascript`** |
| `properties.surface` | 23-26 | The surface path |
| `properties.entries` | 27-32 | → `$defs/entry` |
| `properties.exclusions` | 33-38 | → `$defs/exclusion` |
| `allOf` | 40-252 | One `if lang == X` branch per language (below) |
| `$defs.api` | 254-257 | A string; the description (255) names Go/Python/Java grammars, and the pattern lives in the branches |
| `$defs.indices` | 258-265 | Unique non-negative integers |
| `$defs.labels` | 266-292 | `role facet args returns note` |
| `$defs.entry` | 293-414 | See the property list below |
| `$defs.exclusion` | 415-446 | `match` 424-427, `kinds` 428-436, `reason` (min 10) 437-440, `as_of` 441-444 (description 442) |

`$defs.entry` properties:
- `api` 300-302, `role` 303-305, `facet` 306-308, `args` 309-311, `returns` 312-314
- `roles` 315-322, `tricky` 323-326
- `via` 327-340 (enum `typed var ctor import`)
- `match` 341-352, `note` 353-355
- `differs` 356-360 ("Java … and JavaScript … only", 357)
- `refs` 361-366
- `skip_literal` 367-370 ("JavaScript only (js-map C94)", 369)
- `oneOf` 372-413: `role`+`facet` xor `roles`

**Readers:**
- validate.py:15 (load) and :24 (`Draft202012Validator`), reached by `make validate` (Makefile:57) and Makefile:568;
- tests/tools/test_validate.py:200-202 (reads the JS branch's api pattern);
- tests/tools/test_common.py:176-180 (validates an Express doc).

## Per-language branches (`allOf`)

| Branch | Lines | api pattern | Bans | `as_of` | exclusion `kinds` enum |
|---|---|---|---|---|---|
| python | 41-98 | 55 | `differs`, `skip_literal` 58-71 | 78 `^mypy\d+\.\d+\.\d+$` | 80-92 |
| java | 99-148 | 113 (allows `$`) | `skip_literal` 116-120 | 127 `^jdk\d+$` | 129-142 |
| go | 149-205 | 163 | `differs`, `skip_literal` 166-179 | 186 | 188-199 |
| javascript | 206-251 | 219-222, pattern 221 (allows `/ $ : % -`, never `* ? [`) | none | 229-232, pattern 231 `^(node\|express)[0-9]+$` | 233-244 |

A `lang` with no branch gets no api, `as_of` or kinds constraint, and is allowed both `differs` and `skip_literal`.

## PHP change targets (02-architecture C22, C23, C29, C36, C42)

1. **`lang` enum 16-21 (C29):** add `"php"`. This must ship together with item 2. With the enum value but no branch, a PHP map would be unconstrained (Gate 2 §3).
2. **A new `allOf` branch `if lang == "php"` after 251 (C29, C22, C42):**
   - **`api` pattern (C22, C23, C36).** It must admit:
     - `<module>.<rest>`;
     - `\` in namespaced class names (`random.Random\Randomizer.getInt`);
     - `$` (C23 names ids holding `$`);
     - `:`/`::`;
     - stream ids `stream.<scheme>://<path>`, with C36's characters `[a-z0-9.+-]` in the scheme and `[A-Za-z0-9/._-]` in the path.

     It must refuse the fnmatch glob characters `* ? [`, as JS's description at 220 does. Derive the exact pattern from `build/surface_php.py`'s id grammar. Pin it with a twin of test_validate.py:198-206 (every committed surface id fits the pattern).
   - **`as_of`:** `^php\d+\.\d+$`, matching the new `vkey` format (C22).
   - **`kinds` enum (C22):** `function class interface trait enum method property variable construct stream`.
   - **`skip_literal` (C42): no ban.** "Lifting the ban for php" means the PHP branch omits the `not: {required: [skip_literal]}` that Python, Java and Go carry.
   - **`differs`: not decided by C22/C23/C29/C36/C42.** Java and JS allow it, for override and inherit labels with a `check_entries` hook; Go and Python ban it. C44 gives PHP `bases=`, subclass ids and overrides, so Gate 3 should say whether a PHP entry may carry `differs:`. Banning it follows the Go/Python precedent.
3. **Descriptions:**
   - `skip_literal` 369 ("JavaScript only") becomes JavaScript and PHP. PHP's semantics differ from JS's string literal: per C42, a literal, or `__DIR__`/`__FILE__`/a defined constant concatenated with literals. The field stays `indices`, and the semantics live in `build/lang/php.py`.
   - `api` 255 and `as_of` 442 gain the PHP grammar.
   - `differs` 357 changes only if PHP allows `differs`.
4. **Unchanged:** `via` enum 333-338. PHP's subset is `php.VIA_ENUM`, checked at validate.py:47-49. None of the five rows adds a `via` value.
5. **C23, C36 stream refusal: no schema change beyond item 2.** The refusals are in `generate.py` (rule-id alphabet) and `validate.py` (stream-name pattern).

Limitations: manual tier; nothing was run. The exact PHP api pattern cannot be fixed until `build/surface_php.py`'s id grammar exists. C23's `::` and `$` ids are taken from the C23 text, not from a surface file.
SMTC receipt: `smtc map … --session-id sf-repo-view-2026-11-11` was refused (not run; caller constraint) with proposedNext `sf-smtc-doctor health`; no other leg was run.
