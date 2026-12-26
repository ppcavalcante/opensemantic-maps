# repo-view: build/lang/javascript.py (Gate 3 grounding)
<!-- sf-repo-view result, 2026-11-11, HEAD 4fb96b6, manual tier (SMTC unhealthy); saved by the main agent from the returned report -->

sf-repo-view, 2026-11-11, HEAD `4fb96b6` (branch `php-map`), **manual tier**.

**Verdict: FAILED on the SMTC leg; manual evidence only.** You said SMTC is unhealthy and not to call it, so the required `smtc map` was never run. Everything below comes from read-only `python3 -I` ast listings, `sed -n`, `grep -n` and Read at HEAD. I ran no tests and read nothing under `../opengrep`. All paths are relative to `<repo>`.

Scope: the rule-id encoder, its helpers, and the module-level names the generator contract reads. The rest of the file (Index, the form builders, render) is listed only where `generate.py`, `validate.py` or `overlay.py` read it.

## Declarations in scope

| Name | Lines | Kind | Read by (file:line) |
|---|---|---|---|
| `rule_id_part(api)` | 322-327 | function, **the id encoder** (js-map C62) | `build/generate.py:84-85`; `build/overlay_javascript.py:245`, `:247` |
| `_mangle(module)` | 330-331 | function. Not part of the encoder: it builds a fixture qualifier (`ns_<m>`, `def_<m>`), with `[^A-Za-z0-9_]`→`_`, and is not injective | internal only (`:821`, `:829`, `:840`, `:850`, `:1474`, `:1582`, `:1620`, `:1642-1643`, `:1965`, `:2040`) |
| `VIA` | 80 | tuple `("typed","import","var","ctor")` | `generate.py:115`; `overlay.py:121` |
| `VIA_ENUM` | 81 | `= VIA` | `validate.py:48` |
| `KINDS` | 83 | tuple of 7 kinds | `build/surface_javascript.py:47`, `build/surface_express.py:54` (not the generator) |
| `IMPLIED` | 88 | dict | `surface_javascript.py:47` |
| `VALUES`, `FLAGS`, `SPELLINGS`, `TAIL_FLAGS` | 93, 94, 95, 96 | detail-field grammar | through `parse_detail`/`format_detail` |
| `parse_detail` / `format_detail` | 99-113 / 116-122 | functions | `validate.py:107`, `:137` (JS cross-surface path); `tools/recall.py:107`, `:173`; surface builders |
| `EXT` | 127 | `"js"` | `generate.py:201`, `:209` |
| `EXTS` | 128 | `("js","ts")` | `generate.py:199`, `:209` |
| `FIXTURE_ITEMS` / `fixture_items` | 139 / 142-145 | the fixture-split hook (optional) | `generate.py:150` |
| `LANGUAGES` | 146 | `["typescript","javascript"]` (optional) | `generate.py:133`; `overlay_javascript.py:249` |
| `BASE_SURFACE` | 149 | `"coverage/javascript-api-surface.txt"` | `generate.py:97-98`; `validate.py:66`, `:100-104` |
| `WRITE_ROLES` | 150 | `("config","sink")` | `generate.py:188`; `overlay.py:116` |
| `Index` (`bind_entries` at 425-444) | 374-719 | class | `generate.py:99-102`; `validate.py:104` |
| `not_assigned` | 1258-1270 | function | `overlay.py:124` (Go overlay only) |
| `matching` | 1439-1442 | function | `generate.py:119` |
| `qualifier` | 1462-1465 | function | `generate.py:169` |
| `imports_for` | 1591-1595 | function | `generate.py:168` |
| `synth` | 1805-1886 | function | `generate.py:182` |
| `by_name` | 1920-1923 | function | `generate.py:158` |
| `name_hits` | 2001-2012 | function | `generate.py:187-188` |
| `render(imports, items, rid_by_api, ext)` | 2015-2073 | function | `generate.py:202-203` |
| `check_entries` | 2093-2121 | function (optional) | `validate.py:63-65` |

The encoder has **no helpers**. It uses only a local `esc` dict and builtins.

## The encoder

```python
def rule_id_part(api):
    esc = {".": "-", "_": "__", "/": "_s", "-": "_d", ":": "_c", "%": "_p", "$": "_D"}
    return "".join(c if c.isascii() and c.isalnum() else esc.get(c, f"_x{ord(c):x}_") for c in api)
```

It is called from one place in the generator, `build/generate.py:77-86` `rule_id(lang, lab, api, stem=None)`. The branch is `:83 if lang == "javascript":`, followed by a lazy import at `:84` and the return at `:85`. The non-JS branch at `:86` is `api.replace('/', '_').replace('.', '-')`.

The callers of `generate.rule_id` are:
- `generate.py:114`;
- `overlay.py:118` (`rule_id(doc["lang"], …)`);
- `overlay_javascript.py:245`;
- `docs/plans/python-surface-gaps/evidence/rule-superset.py:468`;
- `tests/tools/test_generate_javascript.py:40`, `:53`, `:62`, `:224`, `:230`, `:232`.

**Alphabet.**
- Input: any string.
- Output: `[A-Za-z0-9_-]`. This is a strict subset of the engine's `^[a-zA-Z0-9._-]*$` (probe-1.md §8, `Rule_ID.ml:47` as cited there); the encoder never writes `.`.
- The full id is `poi-<lang or stem>-<role>-<facet>--<enc(api)>` (`generate.py:85`).

**Why it is injective.** Each input character becomes exactly one codeword, and the set of codewords is prefix-free:
- an ASCII letter or digit stands for itself;
- `-` stands for `.` only (an input `-` becomes `_d`);
- `_` followed by one of `_ s d c p D` stands for `_ / - : % $`;
- `_x<lowercase hex>_` stands for anything else, including non-ASCII letters, because the test is `isascii() and isalnum()`.

`x` is not among the six one-letter codes, and the hex run is closed by `_`, which is not a hex digit. So a string decodes left to right in exactly one way, and the encoder is injective on all text.

For one fixed prefix, role and facet, the full id is therefore injective in `api`. Across labels, it also needs that no role or facet holds `--` or ends in `-`. A `grep` of `schema/roles.yaml` (162 lines) for both found none.

The property is tested on the 17,000+ committed Node ids and on adversarial pairs (`test_generate_javascript.py:46-62`), and on all 394 Express ids (`:219-228`).

**PHP ids under this encoder.** I computed these with a copied body of the function, not the repository module:

| PHP id | Encoded |
|---|---|
| `standard.exec` | `standard-exec` |
| `PDO.PDO.query` | `PDO-PDO-query` |
| `random.Random\Randomizer.getInt` | `random-Random_x5c_Randomizer-getInt` |
| `stream.php://input` | `stream-php_c_s_sinput` |
| `stream.tcp://` | `stream-tcp_c_s_s` |
| `superglobals.$_GET` (module name illustrative; C43 fixes it) | `superglobals-_D__GET` |

Every one is inside the engine's alphabet. Under the non-JS branch, `\`, `:` and `$` would pass through unencoded, and the engine refuses the whole rule file on one such id (probe-1.md §8).

**Can a shared encoder serve PHP without changing any JavaScript id (C23)? Yes,** provided the function body is unchanged.
- JS ids are a pure function of `rule_id_part`'s body and `generate.py:85`'s format. Moving the body (for example to `build/common.py`) while keeping the name `rule_id_part` importable from `lang.javascript` leaves both direct callers unchanged: the lazy import at `generate.py:84`, and `overlay_javascript.py:245`/`:247` (`js.rule_id_part`).
- The language switch must stay keyed on `lang`, not on the stem. `test_generate_javascript.py:229-231` asserts this, and `:232-233` pins Go's legacy encoding.

Two hook shapes keep Go, Python and Java byte-identical:
- `rule_id` takes the encoder from `getattr(importlib.import_module(f"lang.{lang}"), "rule_id_part", None)` and falls back to `:86`'s replace. `go.py`, `python.py` and `java.py` define no `rule_id_part` (grep: the only definition is `javascript.py:322`).
- Or `lang in ("javascript", "php")`.

Either way, `overlay.py:118` picks the change up, because it calls `generate.rule_id(doc["lang"], …)`. Its `--{slug}` suffix (`overlay.py:132`) is already restricted to `[A-Za-z0-9_]`.

One caveat: `\` becomes 5 characters, so long namespaced ids get longer. No engine limit on id length was measured.

## PHP change targets (this file)
- None needed in `javascript.py` if the encoder stays here and `php.py` imports it. If it moves to `common.py`, `javascript.py:322-327` becomes a re-export, and the name `rule_id_part` must stay for `generate.py:84` and `overlay_javascript.py:245`/`:247`.
- The real change target is `build/generate.py:83-85`, the JS-only branch, which becomes the per-language hook. Possibly also `:106` `id_stem`, if a PHP framework map later needs a stem.
- A new `build/lang/php.py` must supply the contract names in the table above that `generate.py` reads unconditionally: `EXT`, `BASE_SURFACE`, `Index`, `VIA`, `VIA_ENUM`, `matching`, `by_name`, `imports_for`, `qualifier`, `synth`, `name_hits`, `WRITE_ROLES` and `render`. `EXTS`, `LANGUAGES`, `fixture_items`, `bind_entries` and `check_entries` are optional.

## Check of the Gate 2 grounding at HEAD
Every `javascript.py` line in repository-structure.md §1's table matches HEAD 4fb96b6. The same goes for its `generate.py` citations (`:77-86`, `:83-85`, `:106`, `:97-99`, `:115`, `:119`, `:133`, `:150`, `:158`, `:168-169`, `:182`, `:187-188`, `:199-203`, `:209`) and its `validate.py` ones (`:35`, `:48`, `:63`, `:66`, `:88`).

---
