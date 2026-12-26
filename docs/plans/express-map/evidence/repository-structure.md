# Repository structure — Express map grounding (Gate 2)

Returned by sf-repo-view on 2026-10-22 at origin/main ba7f661 (branch express-map), Manual tier (SMTC unhealthy; native reads only). Recorded verbatim below. Open fact 1 is settled: "verdaccio framework 117/121" is the oracle's `#framework` line count in js-map slices 3 and 7 (`docs/plans/js-map/00-status.md` proof lines), not a recall figure.

I couldn't run SMTC's map step, so formally this is manual evidence only. Every question below is still answered from the code, with file:line references.

**Verdict:** FAILED. You said SMTC is unhealthy and not to start its daemon, so I took that as the doctor's verdict and used only read-only native tools (grep, sed, head, ls, Read). Everything below is Manual tier.

---

## 1. Go framework maps

**How they differ from `maps/go.yaml`**
- **Header:** the same two keys, `lang: go` and `surface:`. Only the surface file changes (`maps/go-ext-gin.yaml:4-5` vs `maps/go.yaml:13-14`). There is no separate "framework" or "base" key.
- **`via: [typed, var, ctor, import]`:** written only on the entries that need it, such as route registration (`maps/go-ext-gin.yaml:81-106`). In Go, `import` is opt-in (`build/lang/go.py:193-194`). In JS it is already in the default `VIA` (`build/lang/javascript.py:69`).
- **Name groups:** members matched by name that share a member and a label form a group (`build/common.py:176-188`). Only the group's first id keeps the name shape (`build/generate.py:108-110`), and recall pools the group (`tools/recall.py:297`).

**How their surfaces are made**
- `coverage/go-ext.yaml:1-35` pins each module version and its packages.
- `make surface-ext` (`Makefile:218-224`) runs `build/surface_gomod` once per entry and writes `coverage/go-ext-<name>-api-surface.txt`.
- In those files `since` is the module version, e.g. `v1.12.0` (`coverage/go-ext-gin-api-surface.txt:2-5`), which `vkey` parses as format `v` (`build/common.py:64-66`).

**How the build finds them**
- Maps are found by glob: `generate.py` takes `maps/*.yaml` (`build/generate.py:240`), `validate.py` the same (`build/validate.py:85`), and the Makefile takes `MAPS := $(wildcard maps/*.yaml)` split by each map's `lang:` line (`Makefile:23-28`).
- Output goes to `rules/<stem>/` and `tests/<stem>/generated/` (`build/generate.py:89,131,144`).
- **Base surface:** a framework map's index also loads the language's `BASE_SURFACE` (`build/generate.py:92-94`). For Go that is `coverage/go-api-surface.txt` (`build/lang/go.py:31`). For JS it is `BASE_SURFACE = None` (`build/lang/javascript.py:134`).
- `coverage.py` writes `coverage/<stem>-coverage.json` per map (`build/coverage.py:97`). `drift` checks every map (`Makefile:62-64`).

**How Go framework recall is measured**
- The go/types oracle also prints ids for the module prefixes in `$ORACLE_EXT` (`tools/oracle/go/main.go:78-90`; the list is `Makefile:244`, passed in at `Makefile:275`).
- One scan uses all `GO_RULES` plus one overlay built from all `GO_MAPS` (`Makefile:276-277`).
- `recall.py` then runs per map, `--map-only` and with the overlay. A map whose line shows `sites 0` is not printed (`Makefile:280-283`).
- Go's oracle is not "closed": ids outside the map's surface are ignored (`tools/recall.py:184,237`).

## 2. JS machinery and what Express would need

**Surface**
- `jsmap.js surface --node {22|24|26}` (`tools/oracle/javascript/jsmap.js:1305-1330`) builds a program whose only type root is one `@types/node` line, plus `lib.esnext.d.ts`.
- `build/surface_javascript.py` runs it three times (`LINES = (22, 24, 26)`, `:51`, `:208-211`) and merges the runs (`:135-178`). `since` is `node22`/`node24`/`node26`, `removed=nodeN` marks the first line without the id, and the file carries `# node-runtime:`, `# typings:` and `# split: module` headers (`coverage/javascript-api-surface.txt:1-4`).
- The tool package pins TypeScript and the three `@types/node` versions through npm aliases (`tools/oracle/javascript/package.json`). `loadTool` refuses any other version (`jsmap.js:79,121-145`).

**Id rule** (`jsmap.js:586-712`)
- The id is `<module>.<namespace path>.<name>`, where the module is the nearest `declare module "m"` (with `node:` stripped). Without one, it is `globalThis` (`:603-618`).
- Members are `Owner.member`; events are `Owner.event:<key>` (`:974`). Names are percent-encoded (`:593`).
- A module's `export =` object takes the bare module id (C60, `:620-627`).
- Only "pinned" declarations get ids: those in `@types/node` 26.6.4 or the lib closure (`:405-409`).

**How framework sites are reported**
- `#framework` is printed beside a site whose receiver type reaches a type declared under `--deps` before reaching a Node type (`viaDeps`, `jsmap.js:723-742`; output at `:450`).
- C117 `redeclared` (`:834-858`): a `--deps` interface member that redeclares a Node member is given the Node id. So `req.url` in an Express handler is printed as `http.IncomingMessage.url` plus `#framework`.
- `recall.py` prints `framework <missed>/<total>` (`tools/recall.py:357-358,372-376`).
- I could not find "117/121" anywhere in the repo (see open facts). The figures on record are:
  - "framework 67/67 / 10/67" (`docs/plans/js-map/evidence/slice-25.md:68`; `docs/BASELINES.md:728`);
  - earlier slices: 22/26 in slice 13, 26/26 in slices 14-17 (`slice-13.md:145`, `slice-15.md:84`).

**What would have to change for an Express surface and Express ids**

The surface side:
1. **Tool package:** add `@types/express` 4.x and 5.x and `@types/express-serve-static-core` 4.x and 5.x as npm aliases, the way `types-node-22` is done (`package.json`).
   - `TYPINGS` and `loadTool` must accept them (`jsmap.js:79,138-140`).
   - The tool's `node_modules` must then contain the express-serve-static-core version that each `@types/express` major needs. Express 4's typings may need version 4 of that package.
2. **Module names:**
   - `@types/express/index.d.ts` uses `declare namespace e {…}` + `export = e` (lines 20, 122). `express-serve-static-core` uses top-level `export interface Request … extends http.IncomingMessage, Express.Request` (lines 407-413) and `declare global { namespace Express }` (lines 6-7).
   - `container()` only knows `declare module "m"` strings, so these would come out as `globalThis.e.Request` or `globalThis.Request`. The id rule needs a module name taken from the package's file path.
3. **Pinned check:** `pinnedFile` and the surface's `where()` only accept `@types/node` and the lib (`jsmap.js:407-409,1386-1395`). An Express mode needs a second pinned set, and the `typingsRoots` checks (`:1370-1374`, `:392`) assume `@types/node` is the only typings root.
4. **Merge script:** `surface_javascript.py` has Node's versions hard-coded: `LINES`, `TITLE`, the `node{n}` labels (`:51-55,178`). `vkey` only knows `node(\d+)` (`build/common.py:64-66`), so `express4`/`express5` (or semver) values need a new format before exclusion globs can compare them (`build/common.py:167-171`).

The oracle side:

5. **Express ids in the oracle:** today a `--deps` declaration is never a site. The oracle would need Express typings pinned the same way, while keeping the C117 Node-id attribution, because C9 needs the Node ids too.
6. **Recall is closed for JS:**
   - An oracle id that is not in the map's surface stops `recall.py` with exit 3 (`tools/recall.py:184,237-241,266-270`). So once the TSV holds Express ids, `maps/javascript.yaml` recall fails, and the reverse holds for an Express map.
   - Fixes: filter the TSV per map, give the surface a combined/base mechanism, or relax `closed`.
   - Also, `#node`/`#typings` must match the surface's headers byte for byte (`:257-264`), so an Express surface needs the same two headers or a widened check.

## 3. `build/lang/javascript.py`: pattern forms and callback parameters

**Value forms** (docstring at `:13-30`):
- Module spellings: named import, `import … as`, destructured `require`, member alias, namespace import and inline `require`.
- `globalThis` names, `global=` names and `aliases=` paths.
- Uses by kind: call, `new`, read/write, and events as `E.$ON("key", …)`.

**Member forms** (`:32-55`; built in `shapes`, `:1052-1127`):

| Form | What it matches | Where |
|---|---|---|
| static | the member through its owner's spelling | `:32-33` |
| import | `$X.m` in a file importing a module that produces the owner | `import_guard`, `:1094-1099` |
| typed | TS only: `($X: T).m` | `:1101-1105` |
| var | a global value or typed property chain, e.g. `process.stdin` | `:1106-1109` |
| ctor | a value the file makes, bound or chained | `ctor_receivers`, `:798-806`; `:1110-1116` |
| handed | a callback parameter | `handed_receivers`, `:809-841`; `:1117-1119` (under `ctor`) |
| event | a listener on a made holder | inside `handed_receivers`, `:830-840` |

**Producer guards:**
- `producer_patterns` (`:721-744`) and `Index.makers` (`:549-600`) cover a module's class or function by name (through a namespace binding, a bare import or require, or an inline require), plus global makers and statics.
- `_bound_maker` (`:703-718`) and `_bound` (`:784-795`) stop a match after the variable is reassigned. `_ns_guard` is at `:844`.
- `NO_IMPORT_FORM` (`:251-258`) narrows `http.IncomingMessage.headers` and `fs.WriteStream.write`.
- The import regex accepts the bare and `node:` spellings for every module not in `SCHEME_ONLY` (`module_regex`, `:305-317`). For `express` that means `node:express` would also match.

**Is there a form for `app.get(path, (req, res) => …)`? No.**
- The handed form only matches a callback passed to a maker of a holder class in `HANDED_OUT`, i.e. `http.createServer(…)`, `https.get(…)`, `net.createServer(…)` (`:159-184`, `:826-829`). The other case is `.on(event, cb)` on such a made holder (`HANDED_EVENTS`, `:217-232`).
- Parameter positions are hand-listed in `HANDED_PARAM` (`:208-210`), and destructured parameters are not reached (`:816`).
- An Express app or router is no Node holder, so the handlers of `app.get`, `router.use` and `app.listen` get nothing. That is why all 65 verdaccio `req`/`res` misses happen (`docs/BASELINES.md:742-746`).
- The typed form only knows Node type names (`typed_names`, `:889-913`).
- An Express map would need:
  - new tables of the same kind for Express holders (app, router, route), their handler-taking methods, and parameter positions (`req` 0, `res` 1, also `err, req, res, next`);
  - Express makers (`express()`, `express.Router()`);
  - `bases=` crossing into the Node surface for `receivers` and `subtypes`. That is impossible while `BASE_SURFACE = None` (`:134`) and `Index(surface)` sees one surface only.

## 4. Overlay and recall crediting

**Overlay** (`build/overlay_javascript.py`)
- It reads the oracle's `#fact` lines (`:66-88`) and, per (file, entry), writes one rule scoped to that file. The rule is built from `js.receiver_forms` with a regex on the receiver names (`:190-239`).
- A rule carries the entry's labels, `api=sid`, `overlay: true` and `overlay_file` (`:228-231`).
- `--surface` is one file: `Index(surface)` (`:193-194`). `load_entries` indexes `surface[sid]` for every map entry (`:160-167`, `:184`), so an Express map run with the Node surface would fail with a KeyError.
- The Makefile always passes `--surface $(JS_SURFACE)` (`Makefile:430-431`).
- Facts are only built from Node ids (pinned owners), so they would name Node owners, not Express ones.

**Recall crediting** (`tools/recall.py`)
- Points are keyed by `(labels.api, role)` (`:293-294`). A site is covered when a point in its group covers the site's line (`:344-346`).
- The group is:
  - the entry itself;
  - its name-group peers (`:297-301`);
  - for JS, members of the same name along the `bases=` chain that are mapped in the same map with the same role and facet (`js_hierarchy`, `:95-109`; applied at `:306-319`).
- `--map-only` drops records whose origin is the overlay (`:291-292`; origin set in `tools/feed.py:384-385`).
- **Consequence for C10:** an Express point with api `<express>.Request.url` never counts toward `http.IncomingMessage.url` in a `maps/javascript.yaml` recall. The hierarchy reads only one map's surface and entries, and points are matched by exact api.
- The surface's `bases=` rows (e.g. `http.IncomingMessage … bases=stream.Readable`, `coverage/javascript-api-surface.txt:8125`; 463 rows hold `bases=`) give a working model. An Express id with `bases=http.IncomingMessage` would join the hierarchy only if:
  - (a) both ids are in one surface `Index`;
  - (b) the alias step reads labels from both maps, i.e. a second map or a base surface added to `:312-319`.

## 5. The cross-check tool (`docs/plans/js-map/evidence/crosscheck-javascript.py`)

- **Generic in its arguments:** `--map`, `--surface` and `--rules …` (one or more directories) (`:396-402`). It loads any map/surface pair through `dispositions`.
- It reads every rule whose `languages` include JS or TS (`:73`), so it can be pointed at `../opengrep/tests/semgrep-rules/javascript/express` together with an Express map and surface.
- **The catch:** it binds roots only through `require('m')` or `import` forms (`:79-84`). A metavariable root bound to no module is read by its first member against module-level members, or counted unread or dropped (`:21-24`, `:44-50`).
- The bundled Express rules mostly write `$REQ.query/.params/.body/.headers/.cookies` (26/26/26/25/25 occurrences) and `$RES.redirect` (16). 23 rule files use `function ($REQ…)` or `($REQ, $RES…)` handler shapes. Only one Express-directory rule names the express module (`express-check-csurf-middleware-usage.yaml`).
- So unless it learns to read handler parameters as Express `Request`/`Response`, most Express names would land in "unread" or "dropped", and the C4 (4) count of 0 would be hollow.

## 6. Corpus pinning

**Config**
- A JS corpus entry needs `name`, `repo`, a 40-hex `commit`, `langs: [javascript]`, and optional `paths`/`exclude` (`corpus.yaml:52-63`; validated in `tools/corpus.py:36-60`).
- `tools/fetch-corpus.sh` runs `corpus.py fetch`.

**Locks**
- Each corpus needs a reviewed lock at `tools/oracle/javascript/deps/<name>.lock`, made once per pin by `make-lock.py npm|pnpm …` (`make-lock.py:1-31`).
- The format is `<name>\t<version>\t<url>\t<sha512>`, one version per name. `@types/node`/`typescript` are refused (`tools/jsdeps.py:1-48`).
- `make js-deps` fetches and verifies the tarballs (`Makefile:195-204`). An optional `tools/oracle/javascript/paths/<name>.json` maps workspace specifiers (`Makefile:421`).

**Makefile wiring**
- The corpus name must be added to `JS_CORPORA := pm2 verdaccio` (`Makefile:393`).
- `tests/tools/test_regress_javascript.py` also refers to `JS_CORPORA`.

**Express in the existing locks**
- **verdaccio** (`deps/verdaccio.lock`):
  - `express 5.2.1` (`:182`), `@types/express 5.0.6` (`:62`), `@types/express-serve-static-core 5.1.3` (`:63`);
  - also `router 2.2.0`, `body-parser 2.2.1`, `send 1.2.1`, `serve-static 2.2.1`;
  - `@types/serve-static 2.2.0`, `@types/send 1.2.1`, `@types/qs 6.15.1`, `@types/body-parser 1.19.6`, `@types/connect 3.4.38`.
  - Express 5 only: there is no 4.x anywhere.
- **pm2:** has no express in its lock, and 0 `require('express')` in `lib/` or `bin/`.
- **Express importers in verdaccio:** 36 `.ts`/`.js` files under `packages/` import express, by my rough grep filter (not `corpus.py files`).

**Rules directory gotchas**
- `GO_RULES := $(filter-out rules/javascript,$(wildcard rules/*))` (`Makefile:242`). A new `rules/javascript-ext-express/` directory would be swept into the Go scans.
- `JS_RULES := rules/javascript` (`Makefile:394`) would leave it out of the JS scan.
- `tools/test-rules.sh` takes the directory name as `lang` (`:18`) and pairs `tests/<dir>/…`, which matches the per-stem layout.

## 7. Bundled Opengrep Express rules

- Path: `../opengrep/tests/semgrep-rules`, git `f0a382de` (2024-12-04), the same checkout js-map slice 24 used (`docs/plans/js-map/evidence/slice-24.md:17`).
- `javascript/express/`: 45 rule YAML files, 51 rule ids. They sit in `security/` (14 files), `security/audit/` (17), `audit/xss/` plus `xss/{ejs,mustache,pug}` (1+4+3+4) and `security/injection/` (2).
- There is no `typescript/express/` directory.
- Rules outside that directory that mention express include `javascript/sequelize/security/audit/sequelize-injection-express.yaml` and `javascript/lang/security/detect-no-csrf-before-method-override.yaml`.
- A case-insensitive "express" grep over all languages hits 105 files, but that number is noise: it includes "expression" and "regular-expression".

---

**Tier:** Manual.

**Limitations:**
- No SMTC leg was run. I followed your instruction not to start the daemon, so even the required `smtc map` was never attempted.
- Nothing was executed except read-only grep, sed, head, ls and find. In particular, no make target, no `jsmap.js` and no crosscheck run.

**SMTC receipt:**
- `smtc map --root <repo> --output-format ranked_list --token-budget 256 …`: refused (not run, per your constraint); no output; fell back to manual reading. `proposedNext: sf-smtc-doctor health`
- inspect file, analyze architecture, imports, entry-points, deps reverse: not run (irrelevant or unsupported under the fallback).

## Open facts I could not settle
1. The "verdaccio framework 117/121" figure is in no repo document. The recorded figures are 67/67 map-alone and 10/67 with the overlay (`slice-25.md:68`), and 22/26 or 26/26 in earlier slices.
2. Whether Express 4.x typings depend on express-serve-static-core 4.x, and how two majors can coexist in one tool `node_modules`. This is not measured.
3. Whether `jsmap.js`'s checker resolves verdaccio's `Request` through the `@types/express` `e` namespace or straight from express-serve-static-core. This changes which file-path module name the id rule would pick.
4. The cross-check's actual output on `javascript/express` with any map. I ran nothing, so the unread and dropped counts are a prediction.
5. The exact in-scope count of express-importing verdaccio files under `corpus.py files`. The 36 above is a grep with an approximate exclude.
6. Which second public corpus uses Express 4 directly (C5). Nothing in the repo points to one.
7. Whether `tests/tools/test_regress_javascript.py` hard-codes the `rules/javascript` or `JS_CORPORA` values. I saw only that it refers to `JS_CORPORA`.

Key files:
- `<repo>/build/generate.py`
- `<repo>/build/common.py`
- `<repo>/build/lang/javascript.py`
- `<repo>/build/overlay_javascript.py`
- `<repo>/build/surface_javascript.py`
- `<repo>/tools/oracle/javascript/jsmap.js`
- `<repo>/tools/recall.py`
- `<repo>/Makefile`
- `<repo>/corpus.yaml`
- `<repo>/tools/oracle/javascript/deps/verdaccio.lock`
- `<repo>/docs/plans/js-map/evidence/crosscheck-javascript.py`
- `<home>/Projects/opengrep/tests/semgrep-rules/javascript/express/`
