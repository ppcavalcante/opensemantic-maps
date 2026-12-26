# repo-view: docs/plans/js-map/evidence/crosscheck-javascript.py (Gate 3 grounding)

sf-repo-view, 2026-10-22, branch express-map at a61db84. Manual tier: the packet gave SMTC as UNHEALTHY, so only native read-only tools were used. The file is 483 lines. It is an evidence script, not a tool: nothing in the Makefile runs it.

## Top-level declarations

| Decl | Lines | Purpose | Called from |
|---|---|---|---|
| `ROOT` | 68 | repo root (`parents[4]`); puts `build/` on sys.path (69) | :69 |
| imports | 70-73 | `yaml`; `load_map, load_surface, surface_header` (common); `dispositions` (build/coverage.py); `parse_detail` (lang.javascript) | — |
| `CLASSES` | 75 | `classified, ambiguous, absent` | :466, 472 |
| `JS_LANGS` | 76 | `javascript typescript js ts` | :167 |
| `SKIP` | 78-81 | rule keys not read (message, metadata, fix, …) | :99, 107 |
| `QUOTED` | 83 | quoted-string regex | :84-89, 368 |
| `MODULE` | 84 | any `require('m')`, `from 'm'` or `import 'm'` | :360 |
| `REQUIRE` | 85 | an inline `require('m')` | :368 |
| **`BIND_REQUIRE`** | **86** | **root binding** `[const\|let\|var] $X = require('m')` | :348 |
| **`BIND_IMPORT`** | **87** | **root binding** `import [* as] $X [, {…}] from 'm'` | :348 |
| `NAMED_IMPORT` | 88 | `import [$X,] { a as $B } from 'm'` | :352 |
| `NAMED_REQUIRE` | 89 | `{ a: $B } = require('m')` | :352 |
| `CHAIN` | 91 | `root.member…` chains (with `. ... .`) | :373 |
| `AFTER_CALL` | 93 | a member chain after `)` | :371 |
| `GLOBAL`, `WILD` | 94-95 | `globalThis`, `*` | Resolver, expand |
| `strings(x, code)` | 98-108 | collects pattern text, skipping `SKIP` keys | :341 |
| `class TooDeep`, `class AliasRefused` | 111-112, 115-116 | exit-2 errors | :135, 147-149, 414, 420 |
| **`class NoAliasLoader(yaml.SafeLoader)`** | **119-126** | **YAML loading**: SafeLoader whose `compose_node` (123-126) raises `AliasRefused` on any alias | :145 |
| **`js_rules(roots)`** | **129-169** | walks `root.rglob("*.y*ml")`, skipping symlinks and paths outside the root (134-136). **`yaml.load(f.read_text(), Loader=NoAliasLoader)` is at 145.** It skips files that are not YAML, have no `rules`, or whose rules are not a list, keeps rules whose `languages` meets `JS_LANGS`, and returns `([(shown, rule)], skipped)` | :412 |
| `is_mv(x)` | 172-175 | a metavariable is `$` plus capitals | :318-386 |
| `module_name(m)` | 178-179 | strips `node:` | :346 |
| **`class Resolver`** | **182-271** | the surface's spellings. **`__init__(surface, modules)` 189-210** builds `spell[(module, path)]` from each id's `pkg.name`, `global=` (under globalThis) and `aliases=`, and `members[p]` from module-level spellings. `unbound` 212-217 is `$ANY.member`. `longest` 219-225. `written` 227-253 handles a literal root: a global reading versus a module reading, and `absent` when the module lacks the member. `bound` 255-262 is a member of a bound module root, `absent` if missing. `wild` 264-271 is an open member | :407 |
| `alternation(rx)` | 274-283 | the values of a plain `^(a\|b)$` | :288, 295 |
| `regex_values(x, out)` | 286-301 | metavariable -> values from `metavariable-regex` | :343 |
| `MAX_READINGS`, `class TooMany` | 304, 307-308 | the fan-out cap | :315-323, 417 |
| `expand(members, values, fan)`, `_expand` | 311-324, 327-333 | expands metavariable members | :380 |
| **`rule_names(rule, res)`** | **336-392** | **root binding** happens at 345-357. `binds[$X]` holds `(module, ())` from BIND_REQUIRE and BIND_IMPORT (347-349), and `(module, (member,))` from named imports and requires (351-357). A module not in `res.modules` gives `("absent", m, None)`, labelled "no surface module" (359-360). An inline `require('m')` becomes a `__requireN__` placeholder root (362-368). Each `CHAIN` root is then read as bound (383-386), written (387-388), a metavariable with values (389-390), or unbound (391-392) | :413 |
| `main(argv)` | 395-479 | `--map` (one), `--surface` (one), `--rules …`, `--unread`. It loads the map and surface (403-406), and `Resolver(surface, surface_header(a.surface)[1])` takes **the surface's `# package` module list as the module set** (407). It prints the class counts and the last line `in-scope names the map cannot classify: N` (477) | :483; tests/tools/test_crosscheck_javascript.py (subprocess `SCRIPT`, line 19) |

## Notes for the design

- **One map, one surface.** `require('express')` resolves only if `express` is a `# package` module of the `--surface` given (407, 360). Run against the Node surface, every Express rule's root is `absent`, labelled "no surface module". To classify Express names, the Express surface has to be passed, and Node-inherited members (`req.headers`) then resolve only through that surface's own rows or `aliases=`. No base-surface walk exists.
- `dispositions(doc, surface)` (405, from build/coverage.py) gives the mapped, excluded or unreviewed state per id of that one map.
