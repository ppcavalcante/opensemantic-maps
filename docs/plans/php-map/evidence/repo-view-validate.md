# repo-view: build/validate.py (Gate 3 grounding)
<!-- sf-repo-view result, 2026-11-11, HEAD 4fb96b6, manual tier (SMTC unhealthy); saved by the main agent from the returned report -->

sf-repo-view, 2026-11-11, HEAD `4fb96b6`, **manual tier**. **Verdict: FAILED on the SMTC leg only** (not run, by your instruction). The read is complete: `cat -n` (163 lines), `ast` ranges and `grep` callers.

**Gate 2 line check.** The file is unchanged since `9fb65b7`. The cited lines `:35`, `:47-49`, `:63-65`, `:66-67`, `:69-83`, `:88` and `:104-107` are all still exact. No correction is needed.

## Declarations

| Declaration | Lines | Purpose | Callers |
|---|---|---|---|
| `SCHEMA` | 15 | `schema/map.schema.json`, loaded once | validate.py:24 |
| `validate(path)` | 18-84 | Checks one map: schema first (24-32, returns early on structure errors), then known role and facet, api in the surface, no duplicate api, `via` against `lg.VIA_ENUM`, `match:` requires `tricky`, the `check_entries` hook, `cross_surface`, and that each exclusion matches at least one symbol and is not also mapped | validate.py:154; tests/tools/test_validate.py:60, :70, :79, :87, :115, :139, :143, :156, :179, :212, :224, :238, :248, :293 |
| `NODE_MAP` | 88 | `maps/javascript.yaml`, the map that supplies the parent labels for an Express inherited entry | validate.py:132 |
| `cross_surface(doc, surface, lg)` | 91-145 | JS over a non-base surface (express-map C17-C19, C25, C67): no id in both surfaces, `bases=` targets exist and form no cycle, `callback=` parses and names known ids, an inherited entry carries its parent's labels or a `differs:` reason | validate.py:67 |
| `main()` | 148-159 | CLI; refuses an empty map list (150-151); exits 1 on any error | `__main__` 162-163; Makefile:57 (`validate`), :568 (feasibility-express) |

## Per-language points

- 35: `importlib.import_module(f"lang.{doc['lang']}")`. A new `build/lang/php.py` is picked up with no registration.
- 37: `surface_header(...)[1]` gives the split-module set (`None` for Go). PHP's `# split: module` surface makes exclusion globs module-scoped (75), and a cross-module glob is refused (77-79).
- 47-49: `lg.VIA_ENUM`.
- 63-65: the optional `lg.check_entries(doc, surface)` hook (Java C27(2), JS js-map C34).
- 66-67: the only hard-coded language branch, `doc["lang"] == "javascript" and lg.BASE_SURFACE and doc["surface"] != lg.BASE_SURFACE` → `cross_surface`. 88 hard-codes `NODE_MAP`, and 100/104/107 call `lg.BASE_SURFACE`, `lg.Index(surface, base)` and `lg.parse_detail`.

## PHP change targets (02-architecture C22, C23, C29, C36, C42)

1. **C36: refuse a stream name outside `^[a-z][a-z0-9.+-]*://[A-Za-z0-9/._-]*$`** (02-architecture C36 and the build row at line 73, which names `validate.py`). The new code goes in `validate()` next to the hook at 63-67, for example a `doc["lang"] == "php"` block. Gate 3 has to decide two things:
   - **Which names are checked.**
     - (a) Every `stream`-kind row of `surface` (loaded at 36). This covers excluded and unreviewed rows, so a name is refused before anyone maps it, and it is closest to "supplement URLs".
     - (b) Mapped entries only, the only rows that reach rule text today.
     - The checked text is `sym.name` after the `stream` module, e.g. `stream.php://input` gives `php://input` (common.Sym, C22).
   - **Where the check lives.** The alternative is `php.py`'s `check_entries` hook (63-65), which keeps `validate.py` free of language names. The architecture row assigns the check to `validate.py`, so Gate 3 should state the placement.
2. **`cross_surface` / `NODE_MAP` (66-67, 88, 91-145): not a target.** It is JS-only and does not fire for PHP if `php.BASE_SURFACE` is `None`.
   - Open point: C44 gives PHP rows `bases=`. The `bases=` integrity checks (targets exist, no cycle) that `cross_surface` runs for Express at 111-122 have no PHP owner. If they are wanted, they belong in `php.check_entries` or `build/surface_php.py`.
3. **C22, C23, C29, C42: no edit here.** They reach `validate()` through the schema (24-32: `lang` enum, PHP branch, `skip_literal`) and through `php.py` (`VIA_ENUM`, an optional `check_entries`).
4. **Tests that enumerate languages:**
   - tests/tools/test_validate.py:198-206 (JS T28: every committed surface id fits the branch's api pattern) is the model for a PHP twin.
   - :213-238 loop over go/python (`differs` ban, 218) and go/python/java (`skip_literal` ban, 231). PHP is the positive `skip_literal` case (C42), not a member of the ban loop.

Limitations: manual tier; nothing was run.
SMTC receipt: `smtc map … --session-id sf-repo-view-2026-11-11` was refused (not run; caller constraint) with proposedNext `sf-smtc-doctor health`; no other leg was run.
