# repo-view: build/generate.py (Gate 3 grounding)
<!-- sf-repo-view result, 2026-11-11, HEAD 4fb96b6, manual tier (SMTC unhealthy); saved by the main agent from the returned report -->

sf-repo-view, 2026-11-11, HEAD `4fb96b6` (branch `php-map`), **manual tier**. **Verdict: FAILED on the SMTC leg only.** You said SMTC is unhealthy, so `smtc map` was not run. The read is complete: `cat -n` of the whole file (258 lines), top-level ranges from `python3 -I` `ast` (`lineno`/`end_lineno`), and callers from `grep -rn` over `build/ tools/ tests/ docs/plans/` and the Makefile.

**Gate 2 line check.** The file is unchanged since the grounding's HEAD `9fb65b7`: `git log`/`git diff 9fb65b7..HEAD` and the worktree status are empty for it. Every `generate.py` line that evidence/repository-structure.md §1 and §9 cite is still exact: `:83-86`, `:92`, `:97-102`, `:106`, `:115`, `:119`, `:133`, `:139-147`, `:150`, `:152-205`, `:158`, `:166`, `:168-169`, `:182`, `:187-188`, `:199-209` and `:206-214`. No correction is needed.

## Declarations

| Declaration | Lines | Purpose | Callers |
|---|---|---|---|
| `HEADER` | 23 | The `# GENERATED from {map}` banner on each rule file | generate.py:145 |
| `class _Dumper(yaml.SafeDumper)` (`ignore_aliases`) | 26-30 | A YAML dumper that writes no anchors or aliases, which the engine refuses | generate.py:73; overlay.py:31 (import), :152 |
| `_ENGINE_WORDS` | 39-40 | YAML 1.1 bool/null words the engine reads as non-strings | generate.py:44 |
| `_engine_non_string(s)` | 43-60 | Whether the engine would read a plain scalar as a bool, null or number | generate.py:64 |
| `_str(dumper, s)` | 63-65 | The str representer: block style for newlines, quoted for engine words | registered at generate.py:68 (module statement) |
| `dump_rules(rules)` | 71-74 | The YAML text of a `rules:` list | generate.py:145; overlay_javascript.py:60 (import), :258; tests/tools/test_generate_java.py:111, :121 |
| `rule_id(lang, lab, api, stem=None)` | 77-86 | Builds `poi-<stem or lang>-<role>-<facet>--<encoded api>` | generate.py:114; overlay.py:31 (import), :118; overlay_javascript.py:60 (import), :245; docs/plans/python-surface-gaps/evidence/rule-superset.py:21, :468; tests/tools/test_generate_javascript.py:40, :53, :62, :224, :230, :232 |
| `build(map_path, out_root=ROOT)` | 89-217 | One map to `rules/<stem>/poi-<role>.yaml` and `tests/<stem>/generated/`; exits on a tricky entry with no hand-written fixture | generate.py:228, :254; tests/tools/test_generate_javascript.py:187, :212, :253; test_lang_javascript.py:59, :103, :1025, :1030, :1040, :1301; test_lang_java.py:45 |
| `check(maps)` | 220-242 | Regenerates into a temp tree and diffs it against `rules/` and `tests/*/generated` | generate.py:252 |
| `main()` | 245-254 | CLI; puts `build/` on `sys.path` (246); refuses an empty map list (249-250) | `__main__` 257-258; Makefile:64 (`drift`, `--check`), :94 (`generate`) |

## Per-language branches and hooks inside `build` / `rule_id`

**Hard-coded language branches (two, both JS-only):**
- `rule_id` 83-85: `if lang == "javascript"` uses `lang.javascript.rule_id_part` (javascript.py:322-327, the injective encoder into `[A-Za-z0-9_-]`). Every other language uses 86: `/`→`_`, `.`→`-`.
- `id_stem` 104-106: `stem if lang == "javascript" and base else None` (express-map C45).

**Hooks read from `lang.<lang>` (`importlib`, 92):**
- `BASE_SURFACE` 97-98
- `Index` 99
- optional `Index.bind_entries` 100-102 (this is how `skip_literal` reaches JS: javascript.py:430-444)
- `VIA` 115
- `matching` 119
- optional `LANGUAGES`, default `[lang]`, 133
- optional `fixture_items` 150, 166
- `by_name` 158
- `imports_for` 168
- `qualifier` 169
- `synth` 182
- `name_hits` and `WRITE_ROLES` 187-188
- optional `EXTS`, else `EXT`, plus `render`, 199-204
- the hand-written fixture extension 209

## PHP change targets (02-architecture C22, C23, C29, C36, C42)

1. **`rule_id` 77-86 (C23).** The JS-only branch at 83-85 becomes a per-language hook. For example, use `lang.<lang>.rule_id_part` when the module defines it, else the default at 86. JS already exports `rule_id_part`, so JS ids stay identical, and Go, Python and Java keep line 86 byte for byte. PHP gets its own injective encoder into the engine alphabet `[A-Za-z0-9._-]`, covering `$`, `\`, `:` and `::` (C23).
   - Keep the signature `rule_id(lang, lab, api, stem=None)`. Its callers (overlay.py:118, overlay_javascript.py:245, rule-superset.py:468, the tests) then need no edit.
   - The hook import needs `build/` on `sys.path`, as today's `from lang.javascript import` at 84 already does.
   - tests/tools/test_generate_javascript.py:36-40 (T21, ids of the other languages unchanged) and :43-62 (C62 injectivity) are the model tests.
2. **The alphabet refusal (02-architecture line 59, C23).** "A rule id outside the engine's alphabet is refused by `generate.py` before the engine sees it." The target is in `build` right after `rid = rule_id(...)` at 114, or inside `rule_id`; only the latter also covers overlay ids built through `rule_id`.
   - Measured: 0 of the 7,395 committed `- id:` lines under `rules/` fall outside `^[A-Za-z0-9._-]+$` (grep), so a check over every language keeps existing outputs byte-identical.
   - overlay_javascript.py:247 builds `overlay-…` ids itself, so a check inside `rule_id` does not cover it.
3. **C42 `skip_literal`: no `generate.py` change.** The generator never reads the field. It is bound through `Index.bind_entries` (100-102), as JS does, so PHP's constant-expression rule belongs to `php.py`'s `Index` and `matching`.
4. **C29 lists: none in this file.** The defaults already serve PHP:
   - `LANGUAGES` defaults to `[lang]`, which gives `languages: [php]`;
   - `EXT` gives `tests/php/generated/poi-<role>/NN.php` (201) and the hand-written `tests/php/poi-<role>.php` (209);
   - the output stem is the map's file stem (94, 139, 152).
5. **`id_stem` 106: not a target of these rows.** If `php.BASE_SURFACE` is `None` (one surface, like Python and Java), `base` is `{}` and `id_stem` stays `None`. Only a later PHP framework map over its own surface would need it generalised (Gate 2 §1).
6. **C36 (rules only through the YAML dumper) adds a caller, not a change.** `build/overlay_php.py` should import `dump_rules` (and `rule_id`) from here, as overlay_javascript.py:60 does.

Limitations: manual tier; nothing was run. Callers come from text search, so a dynamic call through `importlib` or `getattr` is not proven complete.
SMTC receipt:
- `smtc map --root <repo> --output-format ranked_list --token-budget 256 --max-tokens 1024 --format json --session-id sf-repo-view-2026-11-11`: refused (not run; caller constraint "SMTC is unhealthy"); proposedNext: `sf-smtc-doctor health`.
- `inspect file`, `analyze architecture`: not run.
