# Repo view: schema/map.schema.json

Gate 3 grounding for the Express framework map. Read-only orientation.

- Subject: `schema/map.schema.json`, 447 lines, JSON Schema draft 2020-12, at
  `a61db84` (branch express-map).
- Method: SMTC UNHEALTHY per the dispatch packet; native tools only (`json.load`
  plus line grep). Tier: manual.
- Consumers: build/validate.py:14 (`SCHEMA`, applied by
  `Draft202012Validator` at validate.py:23-24); tests/tools/test_validate.py:200
  (the javascript branch test, :174). No other in-repo reader.

## Top level (1-39)

`type: object`, `additionalProperties: false`, `required: [lang, surface, entries]`.

| Property | Lines | Shape |
|---|---|---|
| `lang` | 14-22 | string enum `go`, `python`, `java`, `javascript` |
| `surface` | 23-26 | string: repo-relative path of the enumerated surface this map classifies |
| `entries` | 27-32 | array of `$defs/entry` |
| `exclusions` | 33-38 | array of `$defs/exclusion` (optional) |

There is no top-level property naming a base surface, a framework or a module
set: a map has one `surface` (generate.py loads a language's `BASE_SURFACE`
from the language module, not from the map).

## allOf: per-language branches (40-251)

| Branch | Lines | entries.api pattern | Forbidden entry keys | exclusions.as_of | exclusions.kinds enum |
|---|---|---|---|---|---|
| python | 41-98 | `^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)+$` | differs, skip_literal | `^mypy\d+\.\d+\.\d+$` | function, class, variable, alias, method, attribute, property |
| java | 99-148 | `^[A-Za-z_$][A-Za-z0-9_$]*(\.[A-Za-z_$][A-Za-z0-9_$]*)+$` | skip_literal | `^jdk\d+$` | class, interface, enum, record, annotation, method, field, enum-constant |
| go | 149-205 | `^[A-Za-z0-9_./~-]+\.[A-Z][A-Za-z0-9_]*(\.[A-Z][A-Za-z0-9_]*)?$` | differs, skip_literal | `^(go1(\.\d+)?\|v\d+\.\d+\.\d+\S*)$` | func, method, field, type, imethod, var |
| javascript | 206-250 | `^[A-Za-z_$][A-Za-z0-9_$-]*(/[A-Za-z0-9_$-]+)*(\.[A-Za-z0-9_$:%-]+)+$` (js-map C40: module may hold `/`, member `$`, event key `:` and `%`-escapes; never a glob) | none | `^node\d+$` | function, class, interface, method, property, variable, event |

The javascript `as_of` pattern accepts only `nodeN`, matching `common.vkey`'s
`node` format (common.py:66). The api pattern's first segment allows `-`
(`[A-Za-z_$][A-Za-z0-9_$-]*`), so a module such as `body-parser` or
`express` fits; a scoped npm module (`@scope/pkg`) does not, since `@` is in no
character class (from the regex; not run).

## $defs (252-446)

| Def | Lines | Shape |
|---|---|---|
| `api` | 253-256 | string; canonical id exactly as in the surface file (per-language pattern in allOf) |
| `indices` | 257-264 | array of unique integers >= 0 |
| `labels` | 265-291 | object, required `role`, `facet`; optional `args`, `returns` (indices), `note`; `additionalProperties: false` |
| `entry` | 292-413 | object, `additionalProperties: false`, required `api`; `oneOf` (371): either `role`+`facet` (no `roles`) or `roles` (no role/facet/args/returns) |
| `exclusion` | 414-445 | object, `additionalProperties: false`, required `match`, `reason`, `as_of`; optional `kinds` |

`entry` properties: `api`; `role`, `facet`, `args`, `returns` (single-label form);
`roles` (array of `labels`, minItems 2); `tricky` (bool: hand-written fixture);
`via` (326-339: array, minItems 1, unique, enum `typed`, `var`, `ctor`, `import`);
`match` (raw Opengrep body; keys pattern/patterns/pattern-either; requires tricky,
enforced by validate.py:49-50); `note`; `differs` (Java and JavaScript only,
minLength 10); `refs` (array of strings); `skip_literal` (indices; JavaScript
only, js-map C94: string-literal positions that make a call no point).

`exclusion` properties: `match` (id or fnmatch glob), `kinds` (array, minItems 1,
per-language enum), `reason` (minLength 10), `as_of` (surface version reviewed;
a glob covers only symbols with `since <= as_of`, common.excluded_by).

## Limitations

Structure only: role/facet membership and api-in-surface are validate.py's.
Not run. SMTC receipt: no leg run (UNHEALTHY per packet; native fallback).
