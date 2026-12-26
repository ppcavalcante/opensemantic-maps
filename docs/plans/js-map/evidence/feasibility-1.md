# Feasibility 1: can pattern rules reach 90% of the Node and built-in sites on pm2 and verdaccio? (slice 6; C20, C37, C38, C64, C66, C82, C93)

Branch `js-map`, base `1ec873e` (slice 5 acceptance). Evidence only. C82 makes this the go/no-go input for slice 7 and the classification slices.

## Verdict

```
Verdict: STOP
```

All three STOP conditions of C82 hold. None is fixed in this slice.

1. **The admitted ceiling is under 90.0% on both corpora:** pm2 80.16% (3,908/4,875), verdaccio 44.98% (1,658/3,686).
2. **verdaccio has 98 outside-surface ids (413 sites).** All are DOM names: `globalThis.window`, `document`, `HTMLElement`, `Response.status`, `URL`, …
3. **There is a shape defect.** The generator emits `$M..fork(...)` and `require($S)..fork(...)` for 58 surface ids, and the engine refuses these rules.

Without language built-ins, pm2 reaches 94.55% (3,245/3,432) and verdaccio 46.89% (739/1,576).

## How it was measured

```
.venv/bin/python docs/plans/js-map/evidence/feasibility-js.py --corpora pm2 verdaccio \
  --surface coverage/javascript-api-surface.txt --out scan-results/js-map/feasibility | tee /tmp/js-feasibility.txt
```

- Run once, 19:10:51–19:12:50 on 2026-10-10 (119 s wall time), with exit 0.
- `uptime` read load averages of 15.37, 10.33 and 9.48 at the end.
- The pm2 oracle TSV is byte-identical to slice 3's `scan-results/js-map/pm2.oracle.tsv` (`cmp`).
- The rule-test time per role is in "Rule-test time per role (C66)" below.

The steps, fixed before the run (the script's docstring):
1. `tools/corpus.py files <c>` at the verified pin.
2. `jsmap.js oracle` with `.js-deps/<c>`, plus `--paths tools/oracle/javascript/paths/verdaccio.json` for verdaccio (C93).
3. Rules for every id the oracle reports, in every form its kind has (C36 (2): read, and also write where the generator's write form differs, the `+w` rows).
   - Each id's rules are split by the **shape form** of `build/lang/javascript.py` that produced them.
   - The spelling forms are `global`, `named`, `named-as`, `destr`, `destr-ns`, `ns` and `inline`; the receiver forms are `import`, `typed` and `var`.
   - One engine rule per (id, shape form).
   - The script checks that an id's shape forms add up exactly to the generator's `shapes()` for that id.
4. `tools/scan.sh` (the always-on flags, `--timeout 0`) over the same files.
5. **C37, fixed in advance.** A pair is admitted when ≥ 80% of its results (deduplicated by file and line span) span a line holding an oracle site of the same id. A site is credited only by an admitted pair of its own id.

Before the corpora, `shapes()` was also run on every surface id: 16,082 of 17,120 have a form, giving 228,939 branches; 1,038 interfaces have none (C79). This shape check raised no error. The `..` defect is a valid Python string that only the engine refuses, so the scan found it.

"Language built-in" means a `globalThis` id whose head name (`Array` in `globalThis.Array.push`) is declared at top level by TypeScript's `lib.esnext.d.ts` or a lib it references. That is 2,005 surface ids.

## Headline lines (verbatim from /tmp/js-feasibility.txt)

```
generated: 16082 of 17120 surface ids, 228939 branches (read and write forms); no form (C79): 1038 ids; language built-in ids: 2005; 0.7 s
pm2 sites: 4875 in 83 files, 327 ids (0 with no form); oracle 1.2 s
pm2 oracle counts: not-in-surface 37, error-file 0, event-generic 2, unresolved 1
pm2 engine: 1926 rules in 35 scans, 83/83 files scanned, errors 0, warnings 0, rules refused 8, 78.4 s
pm2 unfiltered ceiling: 84.35% (4112/4875)
pm2 admitted ceiling: 80.16% (3908/4875)
pm2 outside-surface ids: 0
pm2 framework share: 0.00% (0/4875 sites; admitted 0)
pm2 semantic-file share: 62.65% (52/83 files)
verdaccio sites: 3686 in 684 files, 482 ids (0 with no form); oracle 4.3 s (with its paths file)
verdaccio oracle counts: not-in-surface 85, error-file 0, event-generic 12, unresolved 167
verdaccio engine: 2115 rules in 1 scans, 684/684 files scanned, errors 0, warnings 3, rules refused 0, 32.2 s
verdaccio unfiltered ceiling: 48.72% (1796/3686)
verdaccio admitted ceiling: 44.98% (1658/3686)
verdaccio outside-surface ids: 98
verdaccio framework share: 3.17% (117/3686 sites; admitted 11)
verdaccio semantic-file share: 51.17% (350/684 files)
shape defects: 8
rule-test poi-propagator: 0.27 s, passed 2, failed 0
rule-test poi-propagator size: 2 rules, 2 fixture files
rule-test poi-sink: 0.26 s, passed 2, failed 0
rule-test poi-sink size: 5 rules, 2 fixture files
rule-test poi-source: 0.84 s, passed 2, failed 0
rule-test poi-source size: 4 rules, 2 fixture files
STOP
```

## Per corpus, per form

`form` is the site's class. It is decided from the oracle and the file's text, before any engine result, in this order:
- `framework`: a C38 `#framework` site.
- `inherited-unimported`: C37's second form, an `inherited` row whose declaring module (the nearest ancestor that declares the member itself) is not imported by the file.
- `event`.
- `builtin` / `global`: a language built-in, or another `globalThis` id.
- `es-import` / `require` / `no-import`: a module-level id, by how the file imports its module.
- `receiver-producer-imported` / `receiver-no-producer`: a member reached on an instance, by whether the file imports a producer module (C33).
- `outside`: not a surface id.

`admitted` counts the sites an admitted pair credits. The C37 receiver of a non-Node package type is `framework`.

| form | pm2 sites | pm2 admitted | pm2 ceiling | verdaccio sites | verdaccio admitted | verdaccio ceiling |
|---|---:|---:|---:|---:|---:|---:|
| `framework` | 0 | 0 | n/a | 117 | 11 | 9.40% |
| `inherited-unimported` | 113 | 83 | 73.45% | 21 | 6 | 28.57% |
| `event` | 58 | 38 | 65.52% | 25 | 6 | 24.00% |
| `builtin` | 1,443 | 663 | 45.95% | 2,088 | 919 | 44.01% |
| `global` | 2,673 | 2,622 | 98.09% | 472 | 303 | 64.19% |
| `es-import` | 0 | 0 | n/a | 321 | 288 | 89.72% |
| `require` | 490 | 453 | 92.45% | 7 | 7 | 100.00% |
| `no-import` | 5 | 5 | 100.00% | 3 | 0 | 0.00% |
| `receiver-producer-imported` | 90 | 44 | 48.89% | 174 | 118 | 67.82% |
| `receiver-no-producer` | 3 | 0 | 0.00% | 45 | 0 | 0.00% |
| `outside` | 0 | 0 | n/a | 413 | 0 | 0.00% |

| oracle form | pm2 sites | pm2 admitted | pm2 ceiling | verdaccio sites | verdaccio admitted | verdaccio ceiling |
|---|---:|---:|---:|---:|---:|---:|
| `call` | 2,717 | 2,139 | 78.73% | 2,032 | 1,075 | 52.90% |
| `new` | 156 | 155 | 99.36% | 266 | 243 | 91.35% |
| `read` | 1,922 | 1,560 | 81.17% | 1,324 | 331 | 25.00% |
| `write` | 22 | 16 | 72.73% | 28 | 2 | 7.14% |
| `event` | 58 | 38 | 65.52% | 36 | 7 | 19.44% |

Per shape form: pairs with at least one result (admitted), their results (on a site of the same id), and the sites an admitted pair of the form credits. A site can be credited by several forms, and a multi-line result can credit more sites than it has results.

| shape | pm2 pairs (admitted) | pm2 results (on a site) | pm2 sites credited | verdaccio pairs (admitted) | verdaccio results (on a site) | verdaccio sites credited |
|---|---:|---:|---:|---:|---:|---:|
| `global` | 63 (61) | 2,696 (2,672) | 2,672 | 84 (78) | 959 (922) | 905 |
| `destr` | 1 (1) | 2 (2) | 2 | - | - | - |
| `ns` | 66 (66) | 442 (442) | 442 | 50 (50) | 185 (185) | 185 |
| `inline` | 7 (7) | 9 (9) | 9 | - | - | - |
| `typed` | 28 (28) | 177 (177) | 177 | 90 (82) | 600 (540) | 531 |
| `import` | 81 (27) | 960 (274) | 65 | 100 (38) | 864 (305) | 161 |
| `var` | 58 (55) | 722 (667) | 674 | 20 (20) | 64 (64) | 65 |
| `global+w` | 14 (12) | 1,166 (1,142) | 1,141 | 13 (9) | 259 (234) | 222 |
| `ns+w` | 4 (4) | 6 (6) | 6 | 4 (4) | 6 (6) | 6 |
| `typed+w` | 6 (6) | 12 (12) | 12 | 10 (7) | 70 (56) | 48 |
| `import+w` | 25 (8) | 336 (75) | 15 | 23 (11) | 188 (50) | 27 |
| `var+w` | 21 (21) | 401 (401) | 405 | 9 (9) | 38 (38) | 38 |
| `named` | - | - | - | 36 (36) | 111 (111) | 112 |
| `named-as` | - | - | - | 2 (2) | 3 (3) | 3 |
| `named+w` | - | - | - | 2 (2) | 2 (2) | 2 |

The pairs dropped by the 80% rule: pm2 78 of 374, verdaccio 95 of 443 (`scan-results/js-map/feasibility/<c>.pairs.tsv`).

Where the misses are, by class (`<c>.sites.tsv`):

| | pm2 | verdaccio |
|---|---:|---:|
| missed sites | 967 | 2,028 |
| of them no result at all / only dropped pairs | 763 / 204 | 1,890 / 138 |
| `builtin` | 780 | 1,169 |
| `outside` | 0 | 413 |
| `global` | 51 | 169 |
| `framework` | 0 | 106 |
| `receiver-*` | 49 | 101 |
| `require` / `es-import` / `no-import` | 37 / 0 / 0 | 0 / 33 / 3 |
| `inherited-unimported` | 30 | 15 |
| `event` | 20 | 19 |

## The three causes, with samples (each read in the corpus)

### 1. Built-in receivers the generator cannot reach

Most pm2 losses are language built-ins on untyped receivers, and so are the biggest verdaccio losses after the DOM ids. pm2 loses 780 such sites and verdaccio 1,169. With the built-ins excluded, pm2's ceiling is 94.55%.

- `lib/API.js:1026` `apps_name.push(app.name);` gives `globalThis.Array.push` with no result. This is an array in plain JS: no module produces it, nothing names its type, and the `import` form needs an import of a producer. pm2 misses 65 of its 66 `Array.push` sites, and verdaccio 98 of 100.
- `lib/API.js:83` `Object.assign(conf, …)`. The oracle gives two sites: `globalThis.Object.assign call`, which is admitted, and `globalThis.Object read`, which gets no result. A callable or constructible variable gets no read form (slice 5 deviation 6), so the read of `Object` as the receiver of a static call is unreachable. That is 96 sites on pm2 and 152 on verdaccio.
- `lib/API.js:717` `mas.length > 0` gives `globalThis.Array.length`: 64 sites on pm2 and 175 on verdaccio, all missed.
- `lib/Client.js:48` `Client.prototype.start = function…` gives `globalThis.Function.prototype` read, which the oracle names for the project's own constructor function. Its `import+w` pair matches every `.prototype` in an importing file and is dropped (30 of 81 results on a site).
- `lib/API/Containerizer.js:180` `.then(function() {` gives `globalThis.Promise.then`. Its `import` pair is dropped at 60.00% (21/35).
- `lib/API.js:88` `crypto.randomBytes(8).toString('hex')`. `crypto.randomBytes` is admitted (`ns`). `globalThis.Buffer.toString` is dropped: its `import` pair `$X.toString(...)` fires on every `.toString(` in a file importing a Buffer producer, at 36.36% (20/55). This is the C33 name-matching risk (03 Least confident 3).

### 2. verdaccio's front end puts the DOM lib into the oracle's program

The 98 outside-surface ids are DOM declarations from TypeScript's own `lib.dom.d.ts`. The oracle counts it as pinned because it lies under the tool's `typescript/lib`. The surface reads `lib.esnext.d.ts` only (C36 (3)).

- Where the 413 outside sites are: 305 in `packages/ui-components/src` (the React UI), 66 elsewhere in `packages/ui-components` (`public` 49, `vitest` 15, `.storybook` 2) and 13 in `packages/plugins/ui-theme`. The other 29 are in server packages (`store` 7, `search` 7, `hooks` 6, `api` 5, `admin-cli` 4).
- `highlight.js/types/index.d.ts:4` is `/// <reference lib="dom" />`.
- The DOM lib also retypes Node's own globals in server files. `@types/node` declares `URL` conditionally on DOM's absence, so in the whole-corpus program `new URL(uplink.url)` (`packages/admin-cli/src/commands/storage/doctor-checks.ts:47`) and `new URL(url)` (`packages/hooks/src/notify-request.ts:63`) are `globalThis.URL`, outside the surface.

Experiments, each one oracle run, diagnostic only:

| oracle input | outside-surface ids | `new URL` at `notify-request.ts:63` and `search-pages.ts:30` |
|---|---:|---|
| all 684 files (the measurement) | 98 | `globalThis.URL` |
| 683 files, without `ui-components/src/components/Readme/utils.ts` (highlight.js's only direct importer) | 98 | — |
| each server file alone | — | `url.URL` (a surface id) |
| the 278 files outside `packages/ui-components/` and `packages/plugins/ui-theme/` | **0** | — |

So the DOM lib enters through the front-end packages' import closure. It is not that one file alone, so some other dependency of theirs also reaches a DOM reference. Because the oracle builds one program per corpus, that lib then changes the ids of Node globals in every file.

### 3. A generator shape defect: `$M..member` for members of a module object

For a member that hangs off a module object (owner = the module, with no row of its own), `expression()` in `build/lang/javascript.py` builds the `ns` and `inline` spellings as `_join("$M", "")` and `_join("require($S)", "")`. `_join(path, m)` returns `"$M."` when `m` is empty, and `_member_expr` then appends `.fork`.

- **Reproduction:** the stock `Index` (not the script's split) gives `{"pattern": "$M..fork(...)"}` for `cluster.fork`. The engine on that one rule exits 2 with `Rule parse error … Invalid pattern for TypeScript: Stdlib.Parsing.Parse_error`.
- **Reach:** 58 surface ids are affected (`cluster` 35, `console` 23).
- **Cost here:** on pm2, 8 rules were refused (`cluster.fork`, `cluster.settings`, `cluster.setupMaster`, `ns` and `inline` with their `+w`), and 6 sites have no result because of it. verdaccio has 0 such sites.
- **Why no earlier check caught it:** the seed map has no such entry, so `make check` never generated one.

## The ids that lose the most sites (verbatim)

```
pm2 loss: globalThis.Object missed 96/96 (builtin; no result 96, dropped 0; best -) e.g. lib/API.js:83, lib/API.js:95, lib/API.js:872
pm2 loss: globalThis.Array.push missed 65/66 (builtin; no result 65, dropped 0; best typed 100.00% (1/1)) e.g. lib/API.js:1026, lib/API.js:1108, lib/API.js:1133
pm2 loss: globalThis.Array.length missed 64/64 (builtin; no result 64, dropped 0; best import+w 0.00% (0/1)) e.g. lib/API.js:717, lib/API.js:1090, lib/API.js:1172
pm2 loss: globalThis.Function.prototype missed 52/52 (builtin; no result 22, dropped 30; best import+w 37.04% (30/81)) e.g. lib/Client.js:48, lib/Client.js:130, lib/Client.js:190
pm2 loss: globalThis.Array.forEach missed 45/45 (builtin; no result 45, dropped 0; best -) e.g. lib/API.js:287, lib/API.js:1367, lib/API.js:1784
pm2 loss: globalThis.Array.indexOf missed 34/34 (builtin; no result 34, dropped 0; best import 0.00% (0/1)) e.g. lib/API.js:325, lib/API.js:1048, lib/API.js:1084
pm2 loss: globalThis.String.split missed 25/26 (builtin; no result 25, dropped 0; best typed 100.00% (1/1)) e.g. lib/API/Serve.js:458, lib/API/UX/helpers.js:159, lib/API/UX/pm2-ls.js:501
pm2 loss: globalThis.String.replace missed 24/24 (builtin; no result 24, dropped 0; best -) e.g. lib/API.js:1470, lib/API/Containerizer.js:158, lib/API/Containerizer.js:162
pm2 loss: globalThis.Promise.then missed 21/21 (builtin; no result 0, dropped 21; best import 60.00% (21/35)) e.g. lib/API/Containerizer.js:180, lib/API/Containerizer.js:219, lib/API/Containerizer.js:259
pm2 loss: globalThis.Buffer.toString missed 20/20 (global; no result 0, dropped 20; best import 36.36% (20/55)) e.g. lib/API.js:88, lib/API.js:123, lib/API.js:139
pm2 loss: globalThis.Array.concat missed 19/19 (builtin; no result 19, dropped 0; best -) e.g. lib/API.js:1080, lib/API.js:1094, lib/API.js:1167
pm2 loss: globalThis.String.toString missed 19/19 (builtin; no result 19, dropped 0; best -) e.g. lib/API/Containerizer.js:96, lib/API/Modules/TAR.js:283, lib/API/Modules/TAR.js:284
pm2 loss: globalThis.Array missed 17/20 (builtin; no result 17, dropped 0; best global 100.00% (3/3)) e.g. lib/API.js:324, lib/API.js:953, lib/API.js:1227
pm2 loss: globalThis.Date missed 16/38 (builtin; no result 16, dropped 0; best global 100.00% (22/22)) e.g. lib/API/Modules/TAR.js:143, lib/API/Modules/TAR.js:158, lib/API/Serve.js:447
pm2 loss: globalThis.RegExp.test missed 16/22 (builtin; no result 16, dropped 0; best typed 100.00% (6/6)) e.g. lib/API/Modules/Modularizer.js:42, lib/API/UX/helpers.js:180, lib/API/pm2-plus/PM2IO.js:372
verdaccio loss: globalThis.Array.length missed 175/175 (builtin; no result 167, dropped 8; best import+w 47.06% (8/17)) e.g. packages/admin-cli/src/commands/storage/access.ts:83, packages/admin-cli/src/commands/storage/access.ts:85, packages/admin-cli/src/commands/storage/cache.ts:88
verdaccio loss: globalThis.Object missed 152/152 (builtin; no result 152, dropped 0; best -) e.g. packages/admin-cli/src/commands/storage/access.ts:83, packages/admin-cli/src/commands/storage/access.ts:85, packages/admin-cli/src/commands/storage/access.ts:92
verdaccio loss: globalThis.window missed 117/117 (outside; no result 117, dropped 0; best -) e.g. packages/plugins/ui-theme/src/App/App.test.tsx:47, packages/plugins/ui-theme/src/App/App.test.tsx:49, packages/plugins/ui-theme/src/App/App.tsx:112
verdaccio loss: globalThis.Array.push missed 98/100 (builtin; no result 98, dropped 0; best import 100.00% (2/2)) e.g. packages/admin-cli/src/commands/storage/cache.ts:86, packages/admin-cli/src/commands/storage/cache.ts:107, packages/admin-cli/src/commands/storage/doctor-checks.ts:27
verdaccio loss: globalThis.Array.map missed 54/56 (builtin; no result 54, dropped 0; best import 100.00% (2/2)) e.g. packages/admin-cli/src/commands/storage/cache.ts:148, packages/admin-cli/src/commands/storage/migrate.ts:143, packages/admin-cli/src/commands/storage/stats.ts:127
verdaccio loss: globalThis.ImportMeta.dirname missed 54/54 (builtin; no result 54, dropped 0; best -) e.g. packages/admin-cli/src/cli.ts:21, packages/admin-cli/vite.config.mjs:3, packages/api/vite.config.mjs:3
verdaccio loss: globalThis.Array.filter missed 39/39 (builtin; no result 36, dropped 3; best import 75.00% (3/4)) e.g. packages/admin-cli/src/commands/storage/doctor-checks.ts:38, packages/admin-cli/src/commands/storage/migrate.ts:81, packages/admin-cli/src/commands/storage/view-helpers.ts:61
verdaccio loss: globalThis.Array.join missed 39/41 (builtin; no result 39, dropped 0; best import 100.00% (2/2)) e.g. packages/admin-cli/src/commands/storage/cache.ts:89, packages/admin-cli/src/commands/storage/migrate.ts:119, packages/admin-cli/src/commands/storage/migrate.ts:123
verdaccio loss: globalThis.Array missed 38/39 (builtin; no result 38, dropped 0; best global 100.00% (1/1)) e.g. packages/admin-cli/src/commands/storage/access.ts:35, packages/api/src/v1/profile.ts:112, packages/api/src/v1/token.ts:106
verdaccio loss: globalThis.Array.includes missed 38/38 (builtin; no result 38, dropped 0; best -) e.g. packages/api/src/v1/profile.ts:136, packages/auth/src/utils.ts:124, packages/auth/src/utils.ts:178
verdaccio loss: globalThis.document missed 34/34 (outside; no result 34, dropped 0; best -) e.g. packages/plugins/ui-theme/src/index.tsx:15, packages/plugins/ui-theme/vitest/setup.ts:34, packages/plugins/ui-theme/vitest/setup.ts:36
verdaccio loss: globalThis.Promise missed 31/74 (builtin; no result 31, dropped 0; best global 100.00% (43/43)) e.g. packages/api/src/user.ts:137, packages/api/src/v1/profile.ts:89, packages/api/src/v1/search.ts:119
verdaccio loss: globalThis.String.length missed 30/43 (builtin; no result 30, dropped 0; best typed+w 100.00% (13/13)) e.g. packages/admin-cli/src/commands/storage/cache.ts:148, packages/admin-cli/src/commands/storage/stats.ts:128, packages/admin-cli/src/commands/storage/storage-copy.ts:63
verdaccio loss: globalThis.Error.message missed 28/28 (builtin,framework; no result 27, dropped 1; best import+w 10.00% (1/10)) e.g. packages/api/src/user.ts:166, packages/api/src/v1/login.ts:144, packages/api/src/v1/search.ts:68
verdaccio loss: globalThis.String.split missed 28/45 (builtin; no result 28, dropped 0; best typed 100.00% (17/17)) e.g. packages/api/src/stage.ts:180, packages/api/src/user.ts:77, packages/config/src/package-access.ts:39
```

## The two C37 forms and the C38 share

- **Receiver typed by a non-Node package type extending a Node class** (`framework`): pm2 has 0 sites; verdaccio has 117 (3.17%), of which 11 are admitted.
  - Admitted: `packages/middleware/src/middlewares/request-options.ts:15` `req.socket.remoteAddress`, by `import` in a file importing `http`.
  - The 106 misses include `globalThis.Error.message` 19, `http.IncomingMessage.headers` 12, `http.IncomingMessage.socket` 9, `http.ServerResponse.statusCode` 6 and `http.ServerResponse.setHeader` 6. The two `headers` misses read above are Express handlers' `req.headers`, in files that import no `http` producer.
- **Inherited member whose declaring module is not imported** (`inherited-unimported`): 83 of 113 admitted on pm2 (73.45%) and 6 of 21 on verdaccio (28.57%).
  - Admitted: `lib/API/Containerizer.js:21` `install_instance.on('close', …)` (`child_process.ChildProcess.event:close`, by `import`).
- **Semantic-file share (C64):** pm2 52/83 files (62.65%), verdaccio 350/684 (51.17%). Sites in these files are still listed (C64).

## Rule-test time per role (C66)

`tools/test-rules.sh`, run per role in a scratch tree holding only that role's committed generated fixtures (the seed map):
- poi-propagator: 0.27 s (2 rules, 2 fixture files);
- poi-sink: 0.26 s (5 rules, 2 files);
- poi-source: 0.84 s (4 rules, 2 files).

All passed. These are 11 seed rules, so the numbers give no scale for C41's `fixture_items` decision (Limits).

## Limits

- The ceiling scores only ids the oracle reports. Rules for the other 15,000-odd ids are generated but not scanned (slice-6.md deviation 1): their pairs have no site to credit.
- No map entries are bound, so each id's receivers reach every subtype (C34 (3) without entries). A complete map would bind its entries and narrow some `import` guards.
- Site credit is by line-span containment, as in java-map C65. A multi-line result (an event callback, a `createServer(…)` call) spans the lines of other sites; only sites of its own id are credited.
- "Language built-in" is decided by head name. `globalThis.ImportMeta.dirname` (54 verdaccio sites) and `globalThis.Error.captureStackTrace` count as built-ins, although Node declares those members.
- The site classes are this script's own decomposition of C20's forms. `typed receiver` is not a class, because the oracle does not say how a receiver was typed. The `typed` shape rows show what TS annotations reach.
