# Slice 5: growthbook pinned, its lock reviewed, its oracle measured; both maps report on it

## Engineering

### What was built

- `corpus.yaml`: the growthbook entry (C44). Repository `https://github.com/growthbook/growthbook`, commit `ddd1141a419f56441ea754c5aa42795e81080291`, `langs: [javascript]`, `paths: [packages/back-end/src/]`, `exclude: [packages/back-end/src/enterprise/]`, `express: 4`. `tools/fetch-corpus.sh growthbook` cloned it under `corpus/` and verified it at the pin (45.5 s).
- `tools/oracle/javascript/deps/growthbook.lock` (new, 904 lines), made from the corpus's own `pnpm-lock.yaml` by `make-lock.py pnpm … --scope packages/back-end`. How it was made and what it holds are under "Lock review".
- `tools/oracle/javascript/deps/make-lock.py`, pnpm mode. growthbook's lock needed two changes, each red first:
  1. A registry snapshot's `link:` resolves from the lockfile root. The root `workspace:*` override of `@growthbook/growthbook` makes the registry package `@growthbook/proxy-eval@1.1.2` depend on `link:packages/sdk-js`. pnpm writes that path relative to the lockfile, not to an importer. make-lock refused it as "a link outside the workspace". The link now goes through the importer table like an importer's link, so `packages/sdk-js` is left out and followed. A snapshot link to `../outside` or to a path that is no importer is still refused.
  2. A package whose `packages:` entry declares `cpu` is a native build for one platform. It is dropped, its dependencies are not followed, and it is listed on stderr as `dropped (platform) <name> <version>`. The first `make js-deps` failed on `@swc/core-android-arm64@1.3.4: a member over 32 MiB` (jsdeps' extraction cap). The lock held 39 such packages: 13 `@swc/core-*`, 17 `@antoniomuso/lz4-napi-*`, 8 `@databricks/databricks-sql-kernel-*`, all reached as optional dependencies, and `@sentry/cli-linux-x64`, a regular back-end dependency. They are binaries with no typings, and pnpm installs each only on its own cpu. verdaccio's closure has none, so its lock regenerates unchanged (E41 passes).
- `tools/oracle/javascript/paths/growthbook.json` (new):
  - The three workspace packages the lock leaves out, each mapped to its source entry: `@growthbook/growthbook` → `packages/sdk-js/src/index.ts`, `shared` → `packages/shared/src/index.ts`, `stats-ts` → `packages/stats-ts/src/index.ts`.
  - Two prefix keys (C89, C90): `back-end/*` → `packages/back-end/*`, which is the back-end tsconfig's own `paths` entry (`"back-end/*": ["./*"]`, relative to `packages/back-end`), and `shared/*` → `packages/shared/*`.
  - With `shared/*` at the package root, `shared/validators` resolves to `packages/shared/validators.d.ts`, which is `export * from "./src/validators"`. It does not resolve to `validators.js`, which is `module.exports = require("./dist/validators")`, and the clone has no `dist/`.
  - `shared/types/*` resolves to `packages/shared/types/*.d.ts`, and `shared/util` to `packages/shared/util.ts` (`export * from "./src/util"`).
  - Under the C90 order, every one of the 731 distinct `back-end/…` and `shared/…` specifiers of the pre-C89 TSV names a file: a shell check of the same order over each specifier found none missing.
- `tools/oracle/javascript/jsmap.js`, `oracle` (C89, C90):
  - A paths-file key may be `<package name>/*`, its value a directory under `--root` written `<dir>/*` (`readPaths` returns `{ files, dirs }`).
  - `prefixed()` resolves `<name>/<rest>` to `<dir>/<rest>` in C90's order for an extensionless specifier: `.ts`, `.tsx`, `.d.ts`, `.js`, `.jsx`, `.mjs`, `.cjs`, then `index` with each. This matches TypeScript for `.ts`/`.tsx`/`.d.ts`/`.js`/`.jsx` only: code review measured that TypeScript does not try `.mjs`/`.cjs`, maps a written `.js` to its `.ts`, and reads a directory's `package.json` `types`, none of which `prefixed()` does (Reviews, code-review (1)); growthbook has none of these cases. A declaration file is allowed; the real path must lie under `--root`.
  - A matched prefix with no file is `#unresolved` and is never left to the deps.
  - `*`, `@types/*` and an Express closure module's prefix (`express/*` and every other `EXPRESS_MODULES` name) exit 2 (C61 (a)). A prefix directory outside `--root` exits 1. Bare keys are unchanged.
  - A resolved file outside `--files` enters the program and gives no site (C21, E9b).
  - The pinned `tsc --noEmit --allowJs --checkJs --types node --strict false` reports the same 4 errors as HEAD's `jsmap.js` (TS2345 twice, TS2552 `typeId`, TS2304 `exr`), none in the changed lines.
- `Makefile`:
  - growthbook joins both lists, `JS_CORPORA_javascript := pm2 verdaccio growthbook` and `JS_CORPORA_javascript-ext-express := verdaccio growthbook` (C26, C50, C78 (5)). `JS_CORPORA`, their union, is `pm2 verdaccio growthbook`; `js-deps` and the regress loop visit it.
  - C91: `SCAN_SECONDS_growthbook ?= 3600` sits next to `SCAN_SECONDS`.
  - `regress-javascript` writes every make variable named `SCAN_SECONDS_<corpus>` into the recipe's shell (`-` as `_`, like the `lst_` lists), and defines `scan_limit()`, which gives `SCAN_SECONDS_<corpus>` when set, else `$(SCAN_SECONDS)`. Its scan line passes `--seconds $(scan_limit $c)`.
  - The Python and Java regress recipes still pass `$(SCAN_SECONDS)`. `make -pn regress-javascript | grep -cE '^SCAN_SECONDS_growthbook :?= 3600$'` prints 1.
- Tests (`test_EX_E<n>_…`, no docstring, C73):
  - `tests/tools/test_corpus.py`: E42 (`Growthbook` class). On the real `corpus.yaml` and lock: growthbook's pin, langs, paths and exclude are C44's, `lock_major` is 4, `corpus.py express growthbook` prints `4`, and `corpus.py express pm2` exits 1 with nothing printed. T32 and T49 are unchanged.
  - `tests/tools/test_jsmap.py`: E9b (`ExpressRootSites` class). A fixture written to a temporary directory: `in/root.ts` imports `../out/uses.ts`, which makes an Express app and registers a handler. With both files listed, `out/uses.ts` has Express sites (the control). With `in/root.ts` alone, its own `app.get` is a site and no site names another file. On growthbook, `corpus.py files` lists files, none under `packages/back-end/src/enterprise/`, while the tree has `.ts` sources there. When `make regress-javascript` has written growthbook's oracle TSV, the test also checks it has sites and none under `src/enterprise`.
  - `tests/tools/test_jsmap.py`: E9d (C89, C90), on the new fixture `tests/javascript/oracle/express/prefix/`. `src/root.ts` imports four subpaths of `pkg/*` → `pkgdir/*`:
    - `pkg/lib/util` (a `.ts`), `pkg/lib` (its `index.ts`), `pkg/decl` (only `decl.d.ts`), and `pkg/both` (`both.d.ts` beside `both.js`, where the `.d.ts` wins);
    - each read typed through them is an Express site, there are no `#unresolved` lines, and the resolved files give no site;
    - without the key, all four are `#unresolved` and none of those reads is a site;
    - `outside.json` (`../*`) exits 1, `express.json` (`express/*`) and `types.json` (`@types/*`) exit 2, as do `express-serve-static-core/*`, `qs/*`, `body-parser/*` and `http-errors/*`.
  - `tests/tools/test_jsdeps.py`: two subtests for the make-lock changes, in T72 (the snapshot link) and T34 (the platform drop). This file is not on row 5's list (Deviation 1).
  - `tests/tools/test_regress_javascript.py`: E44b (C91). It reads the printed recipe (`make -n`) and runs its `SCAN_SECONDS_*` assignments, `scan_limit()` and the scan line's `--seconds` value in bash for each corpus:
    - by default pm2 and verdaccio get 1800 and growthbook 3600;
    - with `SCAN_SECONDS=1234`, pm2 and verdaccio get 1234 and growthbook 3600;
    - with `SCAN_SECONDS_growthbook=99`, growthbook gets 99.
    E44 and E45 pass with growthbook in both lists, unchanged.

### Lock review

How it was made, read by the converter only. No package manager ran, and no corpus code ran:
```text
$ .venv/bin/python tools/oracle/javascript/deps/make-lock.py pnpm corpus/growthbook/pnpm-lock.yaml --scope packages/back-end > tools/oracle/javascript/deps/growthbook.lock
dropped: @types/node	20.3.0 (the oracle's pinned copy, C39)
dropped: @types/node	22.8.6 (the oracle's pinned copy, C39)
dropped: typescript	5.7.3 (the oracle's pinned copy, C39)
dropped (C14) @types/body-parser 1.19.6
dropped (C14) @types/connect 3.4.38
dropped (C14) @types/express 4.17.14
dropped (C14) @types/express-serve-static-core 4.17.31
dropped (C14) @types/mime 1.3.2
dropped (C14) @types/qs 6.9.6
dropped (C14) @types/range-parser 1.2.3
dropped (C14) @types/serve-static 1.13.9
dropped (platform) <39 lines: 13 @swc/core-*, 17 @antoniomuso/lz4-napi-*, 8 @databricks/databricks-sql-kernel-*, @sentry/cli-linux-x64 2.58.4>
dropped duplicate: <127 lines, e.g. cookie 0.7.1 (kept 0.7.2), @aws-sdk/client-s3 3.1051.0 (kept 3.1031.0)>
workspace: packages/back-end (left out, its dependencies followed, C93)
workspace: packages/sdk-js (left out, its dependencies followed, C93)
workspace: packages/shared (left out, its dependencies followed, C93)
workspace: packages/stats-ts (left out, its dependencies followed, C93)
(exit 0; the full stderr is scan-results/express-map/growthbook.lock.err)
```

What the lock holds:
- 904 lines, one per package name, sorted, each with the registry tarball URL derived from its name and version and one sha512. `jsdeps.py check-lock` exits 0.
- 138 lines are direct dependencies of `packages/back-end` or of a workspace package it links (`shared`, `sdk-js`, `stats-ts`): their `dependencies` and `optionalDependencies`, and their `@types/*` `devDependencies`. The other 766 are reached from those. The largest scopes are `@opentelemetry` (81), `@smithy` (51), `@types` (51), `@aws-sdk` (43) and `@stdlib` (32).
- Express: `express 4.21.2`, the only Express version in the corpus's lock. `corpus.py express growthbook` reads it as major 4, which agrees with `corpus.yaml` (TEX10). The two `@types/express*` packages and the rest of the pinned typing closure are dropped (C14). The oracle reads them from the tool package.
- 0 names of the pinned closure (`cut -f1 … | grep -cxFf /tmp/ex-closure.txt` prints 0).
- Two locked typings augment Express (`grep -rlE 'namespace Express|declare module "express"' --include='*.d.ts' .js-deps/growthbook/node_modules`): `@types/cookie-parser 1.4.10` (`declare module "express"` adds `secret`, `cookies` and `signedCookies` to `Request`) and `@types/compression 1.7.0` (`declare global { namespace Express }` adds `flush()` to `Response`). The oracle counts such a merge as `#count express-augment deps` and never makes it a site (C16, E6; threat-model-2 TEX11). A third match, `mongoose/types/expressions.d.ts`, is mongoose's `namespace Expression`, not Express.

The corpus lock, all 2,851 `packages:` entries, checked by a reading script (`yaml.safe_load`, no execution):
- Every resolution is `{integrity: sha512-…}`: 0 tarball, 0 git, 0 directory resolutions.
- Non-registry versions: the importers' `link:` entries, each inside the workspace (`link:../sdk-js`, `link:../shared`, `link:../stats-ts`, `link:../sdk-react`, `shared`'s self-link `link:`), and one snapshot link, `@growthbook/proxy-eval@1.1.2` → `link:packages/sdk-js` (make-lock change 1). It comes from the root `overrides` entry `'@growthbook/growthbook': workspace:*`.
- npm aliases: three, all in `@isaacs/cliui@8.0.2`'s snapshot (`string-width-cjs: string-width@4.2.3`, `strip-ansi-cjs: strip-ansi@6.0.1`, `wrap-ansi-cjs: wrap-ansi@7.0.0`). `@isaacs/cliui` is not in the back-end's production closure: it is not in the lock, and make-lock, which refuses an alias it reaches, exited 0.
- No `file:` dependency.
- The root `overrides` (64 entries) pin versions inside the registry and are already applied in the lock's resolutions. Only the two `workspace:*` overrides change a source, and both point inside the workspace.

Findings of the review:
- Nothing in the lock is outside the back-end's declared closure, and no lock line names a git, file, link, alias or workspace source.
- As in js-map's locks, duplicate versions are flattened to one directory per name (127 drops; js-map slice-3.md's limit). A package that asked for a dropped version sees the kept one's typings. This can change a type the oracle infers through such a package (a `#framework` site, C38). It cannot add an id the code does not reach.
- The 39 platform builds are dropped (make-lock change 2). The packages that require them, which hold the JavaScript and the typings, stay: `@swc/core 1.3.4`, `lz4-napi 2.9.1` and `@databricks/sql 2.0.0`, each requiring its builds as `optionalDependencies`. `@sentry/cli-linux-x64` has no parent in the closure: `packages/back-end/package.json` lists it directly (line 67), and nothing of it is typed.

## Witness

04-slices.md "Slice 5:", under `unset NODE_OPTIONS; set -o pipefail; export LC_ALL=C`, `X=docs/plans/express-map/evidence`, `PY=.venv/bin/python`, `NODE_BIN=/opt/homebrew/Cellar/node/26.7.0/bin`.
- Step (1) ran in the foreground; `make js-deps` ran detached, logging to `scan-results/express-map/js-deps.log`.
- Steps (2), (3), recall's timing on growthbook, (5) and (6) ran detached, one at a time, from `scan-results/express-map/long-5.sh`, logging to `long-5.log`. Copies of each step's output are beside it: `growthbook/` (step 2), `regress-5.txt`, `regress-5.err` and `regress-5/<corpus>/` (step 3), `js-test-5.txt` (step 5), `regress-now-5.txt` and `diff-5.txt` (step 6).
- `ls -d .git` printed `.git` before and after:
  - `tools/fetch-corpus.sh` and each `make js-deps` run;
  - each step of `long-5.sh`, `long-5b.sh` (the first C90 run) and `long-5c.sh` (the final steps (3)–(6)), in their `== (n) before/after` lines;
  - the C89 and C90 oracle runs and each c90-cost scan.
- The final steps (3)–(6) ran from `scan-results/express-map/long-5c.sh`, logging to `long-5.log`. Step (2)'s C90 oracle ran from `long-5b.sh`. The earlier runs' logs are in `pre-c89/` and `c90-failed/`.

### (1) growthbook pinned, its deps locked

```
tools/fetch-corpus.sh growthbook; $PY tools/corpus.py verify growthbook; echo "exit=$?"   -> "growthbook: verified at ddd1141a419f56441ea754c5aa42795e81080291"; exit=0
$PY tools/corpus.py express growthbook                                     -> 4
make js-deps; echo "exit=$?"                                               -> pm2: 75 packages … verdaccio: 452 packages … growthbook: 904 packages in .js-deps/growthbook; exit=0 (150.60 s)
cut -f1 tools/oracle/javascript/deps/growthbook.lock | grep -cxFf /tmp/ex-closure.txt   -> 0
```

The first `make js-deps`, on the lock before make-lock change 2, failed: `error: tools/oracle/javascript/deps/growthbook.lock: line 320: @swc/core-android-arm64@1.3.4: a member over 32 MiB`, exit 2. `.js-deps/growthbook` is 771 MB (`du -sh`).

### (2) the oracle on growthbook, measured (E9, C27 (4)) and scoped (E9b), on the C90 program (2026-10-29 19:31:18Z to 19:31:33Z)

```
$PY tools/corpus.py files growthbook --refused $d/refused.tsv > $d/files; echo "exit=$?"   -> exit=0 (1,145 files: 1,144 .ts, 1 .js; refused.tsv empty)
env -i … /usr/bin/time -l "$PWD/$PY" tools/limit.py --mem-mb 8192 --seconds 1800 -- "$NODE_BIN/node" --max-old-space-size=4096 … jsmap.js oracle … --express 4 … --paths tools/oracle/javascript/paths/growthbook.json > $d/oracle.tsv 2> $d/time.txt; echo "exit=$?"   -> exit=0
grep -E 'real|maximum resident set size' $d/time.txt                       -> "       14.53 real        21.62 user         1.75 sys" / "          3421421568  maximum resident set size"
grep -cE '^- oracle: growthbook [0-9.]+ s, [0-9]+ max RSS$' $X/slice-5.md  -> 1
grep -c 'packages/back-end/src/enterprise/' $d/oracle.tsv                  -> 0
grep -cE '^#unresolved\t(back-end|shared)/' $d/oracle.tsv                  -> 0
```

- `time.txt` also holds `limit: --mem-mb is not enforced on macOS`.
- The TSV has 38,522 lines: 1,145 `#file`, 25,911 sites, 5,540 of them Express ids, two `#typings` lines (`6.0.3/26.6.4` and `express4 22e67eb2…a3e7`), 130 `#framework` and 9 `#unresolved`.
- Express sites: `express.Request.*` 2,220, `express.Request.body` 986.
- Shapes: typed 1,366, chain 1,188, wrapper 1,162, alias 976, maker 730, other 92, module 55, inline-route 32, destructured 8.
- `#count`: qualifier-read 2,021, semantic-file 126, not-in-surface 48, express-closure 15, express-augment 12, express-not-in-surface 10, declare-global 10, event-generic 8, lib-reference 1, declare-module 1.
- The residual `#unresolved`, by package: `@slack/types` 5, `@growthbook/growthbook/plugins` 1, `dd-trace` 1, `prettier` 1, `snowflake-sdk/package.json` 1.
- The 126 `back-end/src/enterprise…` import lines in the listed files resolve, so enterprise files enter the program, and none of them gives a site.
- Load averages were 8.92 / 7.84 / 9.02 at the start.
- The pre-C89 and C89-as-written runs are under "Before C90".

### (3) the regress, on the C90 program with growthbook's own limit (C91) (2026-10-30 06:16:46Z to 06:52:04Z, 2,118.02 s)

```
make regress-javascript > regress-5.txt 2> regress-5.err; echo "exit=$?"   -> exit=0
grep -c '^== growthbook$'                                                  -> 1
grep -c '^  javascript-ext-express$'                                       -> 2
grep -c '^  javascript$'                                                   -> 3
grep -cE '^    claimed map-alone [0-9]+/[0-9]+ \([0-9.]+%\)$'              -> 2
grep -cE '^  by-origin (map|\+overlay) total [0-9]+$'                      -> 6
grep -c 'skipped (empty corpus list)'                                      -> 0
uptime   (right after)                                                     -> load averages: 6.45 13.08 17.57
```

Every grep ran on stdout (`regress-5.txt`), where the recipe echoes every line counted. Load averages were 5.20 / 5.47 / 4.89 at the start, 40.13 / 23.82 / 12.80 at 07:20 local, and 22.67 / 23.58 / 21.94 at 07:40. growthbook's block, with the per-row and source-sink listings left out:

```
== growthbook
    4968 findings, 2 errors
  scan s: 1487.6
  overlay out-of-scope: 0
  anchor failures: 0
  javascript-ext-express
    map      TOTAL oracle sites 2834, found 673 -> recall 23.7%; points 701, over-match 0 -> precision 100.0%; function values (invisible to patterns) 0; unresolved 9; skipped literal 0; counted …
    framework 16/59 (27.1%)
    +overlay TOTAL oracle sites 2834, found 2813 -> recall 99.3%; points 2909, over-match 5 -> precision 99.8%; …
    claimed map-alone 673/675 (99.7%)
    no-callback-row 0
    shapes inline-route=32 typed=1366 chain=1188 module=55 maker=730 alias=976 wrapper=1162 destructured=8 untyped-receiver=0 other=92
  javascript
    map      TOTAL oracle sites 2179, found 1319 -> recall 60.5%; points 1361, over-match 31 -> precision 97.7%; …
    framework 59/59 (100.0%)
    +overlay TOTAL oracle sites 2179, found 1399 -> recall 64.2%; points 1480, over-match 31 -> precision 97.9%; …
security-directive same-line lines covered: 0/0 (no markers in scope)
security-directive next-line lines covered: 0/0 (no markers in scope)
  source-sink map 17
  source-sink +overlay 40
  by-origin map javascript 9 / javascript-ext-express 7 / mixed 1 / other 0 / total 17
  by-origin +overlay javascript 9 / javascript-ext-express 9 / mixed 22 / other 0 / total 40
```

- recall's counts line for the Express map on growthbook is `sites 5609, inherited 69, other-map 20371, outside 0`.
- The 4,968 findings are the c90-cost (a) count.
- The two scan errors are the engine warnings on `Mixpanel.ts` (partial parse) and `AnalyticsExplorationModel.ts` (not scanned).
- The Express map's map-alone line is low because of the seed map, not the scan.
  - 2,138 of growthbook's Express sites are tagged `alias` (976) or `wrapper` (1,162), shapes the seed rules do not claim. Most are the REST handlers' `req: ApiRequest<…>` and the controllers' `AuthRequest<…>`.
  - The largest map-alone misses (`javascript-ext-express.recall-map.txt`) are `express.Request.body` (986 sites, 19 found), `.params` (842, 17) and `.query` (354, 6).
  - Claimed map-alone is 673/675, and +overlay 2,813/2,834. Feasibility is slice 6's question.
- The Node blocks on pm2 and verdaccio print the lines of `regress-before.txt`, and they are the pre-C89 run's lines, recall, c9, source-sink and by-origin included. The extracted lines `diff` empty.
  - pm2 scanned in 254.2 s and verdaccio in 275.3 s, against 112.1 s and 114.3 s on the quieter evening run.
  - verdaccio's Express block is unchanged: 212/147, 212/206, claimed 147/149, c9 19/21 and 61/65.
- The Node map on growthbook is new and reported, not compared (C26). Its largest map-alone misses are `globalThis.String` (692 sites, 128 found), `globalThis.Number` (195, 36), `globalThis.RegExp.test` (75, 6), `http.IncomingMessage.headers` (21, 0, two rows) and `http.ServerResponse.setHeader` (9, 0).

recall's wall time on growthbook (`/usr/bin/time -p`, on step (3)'s outputs; `FILES_SECONDS` 120):

```
recall javascript --map-only exit=0 real 0.45
recall javascript +overlay exit=0 real 0.45
recall javascript-ext-express --map-only exit=0 real 0.45
recall javascript-ext-express +overlay exit=0 real 0.51
```

### (4) the evidence: the oracle watch, the lists, the reads check and the C76 block, S=$X/slice-5.md, W=2

```
o=…; [ "$(awk -v o="$o" 'BEGIN {print (o > 900)}')" -eq 0 ] || …          -> (nothing: 14.53 s)
make -pn regress-javascript 2>/dev/null | grep -E '^JS_CORPORA_javascript-ext-express :?= ' | head -1   -> JS_CORPORA_javascript-ext-express := verdaccio growthbook
make -pn regress-javascript 2>/dev/null | grep -cE '^SCAN_SECONDS_growthbook :?= 3600$'                -> 1
grep -cE '^- node: growthbook (map|\+overlay) [0-9]+/[0-9]+ [0-9.]+%$' $X/slice-5.md   -> 2
grep -c '^### Lock review$' $X/slice-5.md                                  -> 1
grep -c . /tmp/ex-need.txt                                                 -> 44
comm -23 /tmp/ex-need.txt /tmp/ex-read.txt | wc -l                         -> 0
grep -cE '^- recall: [a-z0-9-]+ (map|\+overlay|claimed) [0-9]+/[0-9]+ [0-9.]+%$' "$S"   -> 6
grep -cE '^- c9: overlay [0-9]+/65, claimed-map [0-9]+/[0-9]+$' "$S"       -> 1
grep -cE '^- time: rule-test slowest [0-9.]+ s(, scan [a-z0-9-]+ [0-9.]+ s)+, regress [0-9.]+ s, load [0-9.]+/[0-9.]+/[0-9.]+$' "$S"   -> 1
[ "$slow" -eq 0 ] || …; echo "time-watch=$?"                              -> time-watch=0 (slow=0)
```

- The reads check ran on `scan-results/express-map/regress-5/`, the copy of step (3)'s regress directory.
- The needed set is 40 growthbook functions and verdaccio's 4. Of the growthbook ones, 19 were needed and read before C89 (their points are unchanged), and 21 are new.
- No scan is over half its own limit (C91): growthbook 1,487.6 s of 3,600, pm2 254.2 s and verdaccio 275.3 s of 1,800. So there is no `- watch:` line.

### (5) the test run, R="E9b E9d E42 E44b"

```
make js-test > js-test-5.txt 2>&1; echo "exit=$?"                         -> exit=0: Ran 273 tests in 2581.224s OK; Ran 149 tests in 404.357s OK (skipped=1)
grep -cE '^(OK|OK \(skipped=[0-9]+\))$'                                   -> 2
grep -cE '^test_(JS_T|EX_E)[0-9]+[a-z]?_.* \.\.\. (skipped|FAIL|ERROR)'     -> 0
for r in E9b E9d E42 E44b; do grep -qE "^test_EX_${r}_.* \.\.\. ok$" … || echo "missing $r"; done   -> (nothing)
```

- The run took 06:52:06Z to 07:41:52Z (2,986 s), with load averages 6.18 / 12.91 / 17.48 at the start and 7.92 / 8.60 / 8.37 at the end.
- The one skip is `test_name_that_is_not_utf8_is_refused` (APFS), which is not an EX or JS row.
- E44, E45 and E41 pass unchanged, and so do T34 and T72 with their subtests.
- E9b ran its TSV half: `scan-results/js-map/regress/growthbook/oracle.tsv` is step (3)'s C90 TSV.

### (6) the regress diff

```
bash $X/regress-snapshot.sh /tmp/ex-regress-now.txt; echo "exit=$?"   -> exit=0
grep -c 'exit=0' /tmp/ex-regress-now.txt                              -> 4
diff $X/regress-before.txt /tmp/ex-regress-now.txt                    -> (nothing; diff exit 0)
```

- The run took 07:41:52Z to 08:09:32Z (1,660 s), with load averages 7.92 / 8.60 / 8.37 at the start and 10.21 / 13.41 / 14.02 at the end.
- A copy of the output is `scan-results/express-map/regress-now-5.txt`, and `diff-5.txt` is empty.
- The snapshot covers pm2 and verdaccio only, with the lists overridden to them, so growthbook's own limit (C91) is not in play there. growthbook's Node line is new and is reported under "Measured lines", not compared.
- The Go, Python and Java regress lines, the Node map's pm2 and verdaccio lines, both floor lines and the two `node-records` hashes match the baseline.

## Measured lines

- oracle: growthbook 14.53 s, 3421421568 max RSS
- node: growthbook map 1319/2179 60.5%
- node: growthbook +overlay 1399/2179 64.2%

These are the C90 program's numbers (step (2) and step (3)). The two `- node:` lines are reported, not compared (C26). The pre-C89 numbers are under "Before C90".

### C76 lines

- recall: verdaccio map 147/212 69.3%
- recall: verdaccio +overlay 206/212 97.2%
- recall: verdaccio claimed 147/149 98.7%
- recall: growthbook map 673/2834 23.7%
- recall: growthbook +overlay 2813/2834 99.3%
- recall: growthbook claimed 673/675 99.7%
- c9: overlay 61/65, claimed-map 19/21
- time: rule-test slowest 4.51 s, scan pm2 254.2 s, scan verdaccio 275.3 s, scan growthbook 1487.6 s, regress 2118.0 s, load 6.45/13.08/17.57

The rule-test value is slice 4's (4.51 s), carried, because slice 5 changes no rule. Each scan is under half its own limit (C91), so there is no watch. The recall watch starts at slice 7, and growthbook's 23.7% map-alone is the seed map's (C77).

## tdd lines

tdd: test_EX_E42_growthbook_prints_4_and_a_corpus_without_express_exits_1 — red: AssertionError: 'growthbook' not found in {'caddy': Corpus(name='caddy', … 'verdaccio': Corpus(…)} — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_corpus passed
tdd: test_JS_T72_workspace_packages_left_out_and_their_dependencies_followed [a registry snapshot's link from the lockfile root is followed] — red: AssertionError: 2 != 0 : error: a link outside the workspace (link:packages/c) — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_jsdeps passed
tdd: test_EX_E9b_no_site_from_a_file_outside_the_list_and_none_under_growthbook_enterprise — red: AssertionError: Lists differ: ['packages/back-end/src/enterprise/api/vis[2759 chars].ts'] != [] (observed with growthbook's `exclude: [packages/back-end/src/enterprise/]` taken out of corpus.yaml; the test was written after the entry, so the red was produced by removing the scope it checks, then restoring it) — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_jsmap.ExpressRootSites passed
tdd: test_JS_T34_drops_types_node_and_refuses_git_workspace_links_and_yaml_tags [pnpm: a platform build (a `cpu` field) dropped and listed, required or optional] — red: AssertionError: Lists differ: [['cli-linux-x64', '1.0.0'], ['core', '1.3.4'[46 chars].3']] != [['core', '1.3.4'], ['ms', '2.1.3']] — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_jsdeps passed
tdd: test_EX_E9d_a_prefix_key_resolves_a_subpath_to_its_source_file_and_bad_prefixes_are_refused — red: AssertionError: 1 != 0 : jsmap: --paths: "pkg/*" is not a package name (HEAD's readPaths takes bare names only) — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_jsmap.ExpressRootSites passed (E9b and E9d)
tdd: test_EX_E9d_a_prefix_key_resolves_a_subpath_to_its_source_file_and_bad_prefixes_are_refused (C90: a `.d.ts` resolves, and `.d.ts` wins over a `.js` of the same stem) — red: AssertionError: ('express.Request.query', 'read', 'src/root.ts', '9') not found in {('express.Request.body', 'read', 'src/root.ts', '6')} (C89's prefixed() refused decl.d.ts and took both.js) — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_jsmap.ExpressRootSites passed (E9b and E9d)
tdd: test_EX_E44b_growthbooks_scan_gets_its_own_limit_and_every_other_corpus_scan_seconds — red: AssertionError: Regex matched: '1800' matches '^\d+$' in '1800' : the scan limit is one number for every corpus (HEAD's recipe: `--seconds $(SCAN_SECONDS)`) — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_regress_javascript.ExpressLists passed (E44, E44b, E45; the test's scan-line regex was widened to read a `$(…)` value, which the red run never reached)

## Deviations

1. **`tests/tools/test_jsdeps.py` changed.**
   - Row 5 allowed `make-lock.py` "only if growthbook's pnpm v9 lock needs it, red first", and make-lock's tests live in `test_jsdeps.py` (js-map T34, T72; express-map E40, E41).
   - Each make-lock change got one subtest in the existing test that owns its behaviour: T72 (workspace links) and T34 (what make-lock drops).
   - Neither subtest gets an E-row name, because neither is a 03 test-plan row.
   - C89 (3) later added the file to slice 5's list.
2. **make-lock drops platform builds** (`dropped (platform)`, pnpm mode only). 03 has no such rule.
   - Without it `make js-deps` cannot fetch growthbook's closure. `@swc/core-android-arm64@1.3.4` holds a member over jsdeps' 32 MiB per-file extraction cap (`MAX_FILE`, js-map C26), and raising the cap would loosen a security bound.
   - npm mode is unchanged (pm2's lock is npm's).
   - verdaccio's pnpm closure holds no `cpu` package, so its lock regenerates unchanged (E41).
3. **E9b's growthbook half reads the regress's TSV only when it exists.** No other test reads `scan-results/`, and `make js-test` must not need a regress first.
   - The behaviour E9b pins, no site from a file outside the list, is proved on the fixture.
   - On growthbook the test checks the scope `corpus.py files` gives, and the regress TSV when present.
   - The witness runs `make js-test` after the regress, so in this slice's run the TSV half ran (step (5)).
4. **E9b's red came from taking out the scope it checks.** The test was written after the `corpus.yaml` entry, so it passed at once. The red was observed by removing growthbook's `exclude:` line, and the line was restored (tdd-slice-5.md).
5. **C89 (slice 5 grilling Q26, commit e7a7d51) extended the slice past 03.** The first run's oracle left growthbook's own `back-end/*` imports and its `shared/<sub>` imports unresolved: 7,486 `#unresolved` lines, and 24 `express.Request.body` sites.
   - C89 added paths-file prefix keys to `jsmap.js` (C23 and C61 (a) amended), growthbook's two prefix keys, E9d and the fixture, and `jsmap.js` and `test_jsdeps.py` to slice 5's files.
   - As written, C89 refused declaration files. 1,483 lines then stayed unresolved, every one a corpus `.d.ts`, so its 0 check could not pass ("Before C90").
6. **C90 (slice 5 grilling Q27, commit 732d8cc) amended C89.**
   - A prefix key resolves in TypeScript's order, `.ts`, `.tsx`, `.d.ts`, then the JS extensions, then `index` files, and a `.d.ts` is allowed under `--root`.
   - `shared/*` maps to `packages/shared/*`.
   - E9d's declaration-file case changed from refused to resolved, with a `.d.ts`-over-`.js` case.
   - `.mts` and `.cts` are not tried: TypeScript does not try them for an extensionless specifier, and neither corpus imports one. `.mjs` and `.cjs` are tried, which TypeScript does not do (measured in code review), so the order is C90's, not TypeScript's in full.
7. **C91 (slice 5 grilling Q28, commit 6e0ce06) gave growthbook its own scan limit.**
   - Under C90 the growthbook scan exceeded `SCAN_SECONDS` (1,800 s) at load averages about 20–30. The cost was measured as evidence (`c90-cost/`, "Before C90").
   - `SCAN_SECONDS_growthbook ?= 3600` and a per-corpus lookup in `regress-javascript` were added, with the new row E44b.
   - C76's time watch is 50% of each corpus's own limit, and the `- time:` line ends with the load after the regress. The Python and Java recipes are unchanged.

## Limits

1. **The oracle now resolves growthbook's own imports, and the scan cost is a recorded risk.**
   - With C90, 0 `#unresolved` lines name `back-end/` or `shared/`. 9 remain: `@slack/types` 5, and 1 each for `@growthbook/growthbook/plugins`, `dd-trace`, `prettier` and `snowflake-sdk/package.json`, none of them on Express's path.
   - `semantic-file` fell from 1,089 to 126, and `express.Request.body` sites rose from 24 to 986.
   - The 1,063 `req.body` texts of the listed files are not all sites, because some receivers are not Express requests. The gap that remains has not been measured.
2. **The peak RSS of the growthbook scan is 19 GB.** c90-cost (a), both maps and both overlays, peaked at 19,080,380,416 bytes, and (b), the maps alone, at 18,158,731,264. `--mem-mb 8192` is not enforced on macOS, as js-map C42 accepts, and did not bind. On Linux, where RLIMIT_AS is enforced, the scan as configured would not fit in 8 GB.
3. **The scan time depends on machine load.**
   - The engine runs about 10 workers: c90-cost (a) used 19,533.68 s of user CPU in 1,924.91 s of wall time.
   - On the same rules and files, growthbook took 975.5 s (load up to 16, pre-C89, smaller overlays), 1,924.91 s and over 1,800 s (load 20–32), and 1,487.6 s in the final run (load 5–40).
   - pm2 and verdaccio, with unchanged rules, ranged from 112 s to 275 s.
   - C91's 3,600 s limit has room at the loads seen. A busier machine could still exceed it.
4. **The oracle's heap and time (C27 (4)) are measured on the resolved program:** 14.53 s and 3.42 GB max RSS, under the 4,096 MB old-space cap. Before C89 they were 7.77 s and 1.99 GB, on the partial program.
5. **E9b on growthbook** now sees the 126 `back-end/src/enterprise…` import lines resolve. The enterprise files are in the program, and the root-only rule (C21) is what keeps their sites out of the TSV.
6. As in js-map's locks, duplicate versions are flattened to one per name (127 here).
7. The platform rule (Deviation 2) keys on pnpm's `cpu` field only. An `os`-only package stays: `fsevents`, `systeminformation` and the 32 `@stdlib/*`.
8. The two engine warnings on growthbook (step (3)): `Mixpanel.ts` parses partially, and `AnalyticsExplorationModel.ts` is not scanned, so its sites cannot get map points.
9. The Node map's growthbook line (60.5% / 64.2%) is reported and was not investigated. Its largest misses are listed under step (3).
10. The pinned `tsc --checkJs` reports 4 errors in `jsmap.js` that are at HEAD too, in surface mode (`typeId`, `exr`) and in the `--express` checks. They are untouched by this slice, and are noted for whoever owns that code.

## Reads

The C79 (4) reads check (04's shared block) ran on `scan-results/express-map/regress-5/`, the copy of the final regress (step (3)). It needs 44 functions: 40 on growthbook, every one new, and 4 on verdaccio, which have a point whose api starts `express.`. No pm2 function is new.
- 19 of the growthbook functions were needed and read on the pre-C89 run. Their +overlay points are identical in the final run: each function's sorted `line role/facet api [origin]` list compares equal. The code is unchanged, so those 19 verdicts and the four security observations still hold. They were re-checked against the code.
- The other 21 are new with C90. Their `req` is an `AuthRequest<…>` (controllers) or an `ApiRequest<…>` (REST handlers, `ApiRequestLocals` from `back-end/types/api.d.ts`), types the oracle sees only once those imports resolve. Their request sources are overlay points.
- verdaccio's four have the same points as in slice 4.

I opened each function's code and read every point the +overlay `source-sink` list gives for it before writing its verdict.

- read: growthbook packages/back-end/src/app.ts:267 <anonymous>:267 — no request flow. The `/robots.txt` handler reads `process.env.ROBOTS_TXT_PATH` (270), the operator's path, falling back to `../robots.txt`. It reads that file once into a cache (272) and sends it as `text/plain` (283). The request is not read. It is the operator choosing a file to serve.
- read: growthbook packages/back-end/src/controllers/config.ts:99 getExperimentsScript — worth knowing, no direct flow. `GET /js/:key.js` (`app.ts:320`, registered before `auth.middleware` at 547, so public) takes `req.params.key` (104), a string, and looks the org up by API key. The 200 response (199) is a JavaScript document (`Content-Type: text/javascript`), built from the org's stored visual experiments: CSS and DOM mutations, tracking keys, URL regexes, each through `JSON.stringify`. It is meant to run on the customer's site, so whoever can edit a visual experiment decides script that runs there, by design. The request value reaches the output only through the error branch (229), `console.error(${JSON.stringify(e.message)})`, where `dangerousLookupOrganizationByApiKey` throws the fixed "Invalid API key". The 400 at 110 is a fixed string.
- read: growthbook packages/back-end/src/init/dotenv.ts:1 <module> — no request flow. At start-up, `process.env.SECRETS_DIR` (10) names a directory. Every regular file in it (12, `readdirSync`), except dotfiles and names already set (13), becomes an environment variable of its name with its contents (16). That is a Docker/Kubernetes secrets mount. Whoever sets `SECRETS_DIR` chooses any env var the process does not already have.
- read: growthbook packages/back-end/src/models/GeneratedHypothesis.ts:41 findOrCreateGeneratedHypothesis — read; finding withheld pending disclosure.
- read: growthbook packages/back-end/src/routers/slack-actions/slack-actions.controller.ts:112 postSlackEvents — no flow, guarded. `req.body` (117, 123, 127; overlay points) is zod-parsed and queued. The only sink (130) is `res.status(200).send("")`. The route is registered by `signedSlackPost`, so `requireSlackSignature` checks Slack's HMAC over the raw body first (`slack-actions.router.ts`).
- read: growthbook packages/back-end/src/routers/slack-actions/slack-actions.controller.ts:52 postSlackInteractions — no flow, guarded. As above: `req.body.payload` (57) is JSON-parsed and zod-checked, and the sinks (69, 92) send `""`. The same signature chain applies.
- read: growthbook packages/back-end/src/routers/vercel-native-integration/vercel-native-integration.controller.ts:345 upsertInstallation — read; finding withheld pending disclosure.
- read: growthbook packages/back-end/src/routers/vercel-native-integration/vercel-native-integration.controller.ts:405 updateInstallation — no flow to the sinks. `authContext` checks the token. `billingPlanId` from the body (411) must be one of `allBillingPlans`. `req.params.installation_id` (424) goes to the license server. The sinks send fixed text (415), a message with the org's id (439), and `{ billingPlan }` as JSON (454).
- read: growthbook packages/back-end/src/routers/vercel-native-integration/vercel-native-integration.controller.ts:488 provisionResource — no flow to the sinks. The body (496) gives the billing plan, checked against the list, and `payload.name`, which becomes a project and SDK connection name. `req.params.installation_id` (519) goes to the license server. The sinks send fixed text (500) and a message with a number (545).
- read: growthbook packages/back-end/src/routers/vercel-native-integration/vercel-native-integration.controller.ts:621 updateResource — read; finding withheld pending disclosure.
- read: growthbook packages/back-end/src/routers/vercel-native-integration/vercel-native-integration.controller.ts:697 getProducts — read; finding withheld pending disclosure.
- read: growthbook packages/back-end/src/routers/vercel-native-integration/vercel-native-integration.controller.ts:740 postVercelIntegrationSSO — worth knowing. The body's `code` and `state` (741) are exchanged with Vercel for a token (`getVercelSSOToken`), which `checkAuth` checks. The token's user email is then found or created as a GrowthBook user. That user is added to the installation's org (admin when the plan has no roles), and the Vercel token is set as the session's id-token cookie. `resourceId` from the body chooses which resource's project id is returned. The sinks are fixed text (751), a message holding the token's `installation_id` sent as `text/html` (763, the value from the verified token, not the request), and a JSON object (800).
- read: growthbook packages/back-end/src/scripts/diff-features.ts:1086 main — no request flow. A developer CLI: `process.argv` (1087, 1088) picks the sub-command, and the usage text goes to `console.error` (1107).
- read: growthbook packages/back-end/src/scripts/diff-features.ts:345 cmdFetch — operator script, worth knowing. `--uri` is a MongoDB connection string. The script dumps up to 20 features a month and the full documents of their organizations (`.project({})`) as JSON into `TEST_FEATURES_DATA_DIR` (355), or `~/Downloads/features-diff` (434, 439). The env value is only a directory. The log lines (348–445) print counts and paths.
- read: growthbook packages/back-end/src/scripts/diff-features.ts:72 getTestFeaturesDataDir — no flow. The env var (76) names the dump directory, created with `mkdirSync` (81). The operator's choice.
- read: growthbook packages/back-end/src/scripts/migrate-encryption-key.ts:1 <module> — no flow. The previous encryption key comes in as `process.argv[2]` (25), so it shows in the process list and shell history. The `console.error` lines (27, 32) are fixed text.
- read: growthbook packages/back-end/src/services/python.ts:78 PythonStatsServer.constructor — no injection. `GB_ENABLE_PYTHON_DD_PROFILING` (79) only switches the command between `python3` and `ddtrace-run python3`. `spawn` (83) runs it with an argv array and the constructor's `script` path, with no shell. The ipc sources are the child's stdout lines (90–92), parsed and matched to pending promises by id, and its stderr (141), filtered and logged.
- read: growthbook packages/back-end/src/services/stats.ts:164 runStatsEngine — no request flow. `EXTERNAL_PYTHON_SERVER_URL` (167, 169) is the operator's stats server. The experiment data goes out by `fetch` (168), with `PYTHON_SERVER_AUTH_TOKEN` as a bearer token when set (175, 177). An error body from that server is logged and thrown.
- read: growthbook packages/back-end/src/util/secrets.ts:1 <module> — no request flow. This module reads about 100 env vars at load. The sinks are `JSON.parse` of `POSTGRES_TEST_CONN` (232) and of the webhooks env string (467, zod-checked and strict), and a fixed `console.error` (386) when `SECRET_API_KEY` is `dev` outside localhost. The operator's config.
- read: growthbook packages/back-end/src/api/bulk-import/postBulkImportFacts.ts:43 <anonymous>:43 — no flow past validation. The REST bulk import (`createApiRequestHandler(postBulkImportFactsValidator)`, zod-checked body) reads `req.body` (44 on). The sink at 436 is `Object.assign(existingFactFilter, filterPayload)`, which mirrors into memory an update `updateFactFilter` has already persisted. `filterPayload` is the validated `data` of one filter, behind `canCreateAndUpdateFactFilter` for its fact table. The filter id is matched against `^[-a-zA-Z0-9_]+$`.
- read: growthbook packages/back-end/src/api/configs/getConfigSchema.ts:32 <anonymous>:32 — no flow. `req.params.key` looks the config up in the caller's org; `req.query.format`, `effective` and `source` select an output form and a stored projection. The `JSON.parse` (95) parses `fieldsToJsonSchema(…)`'s own output.
- read: growthbook packages/back-end/src/controllers/experiments.ts:1190 postExperiments — no flow to the sink. The body (1211) is the new experiment, with `organization` set from the context and a `canCreateExperiment` check. `req.query.originalId` and `allowSameSeedAsOriginal` (1383 on) steer duplication. The `Object.assign` (1468) merges `resetExperimentBanditSettings(…)`, a server-built object, into the experiment.
- read: growthbook packages/back-end/src/controllers/experiments.ts:2422 postExperimentStatus — no flow to the sink. `req.params.id` and `req.body` (2436, 2437) select the experiment and the status. The `Object.assign` (2562) merges `resetExperimentBanditSettings(…)` into `changes`.
- read: growthbook packages/back-end/src/controllers/experiments.ts:2852 putExperimentPhase — no flow to the sink. As above: params and body (2858–2860), and the `Object.assign` (2927) of `resetExperimentBanditSettings(…)`.
- read: growthbook packages/back-end/src/controllers/experiments.ts:2958 postExperimentTargeting — no flow to the sink. As above (2964, 2985; `Object.assign` at 3092).
- read: growthbook packages/back-end/src/controllers/experiments.ts:681 getExperimentsFrequencyMonth — read; finding withheld pending disclosure.
- read: growthbook packages/back-end/src/controllers/features.ts:5577 putFeature — no flow to the sink. `req.params.id` and the rest of `req.body` (5599, 5612) are the edit, behind `canEditFeatureDrafts`. The `Object.assign` (5750) merges `resolveDraftEdit(…)`'s `merged` result into `updates`. Metadata then keeps only `metadataKeys` (tags, description, project, targeting, owner, custom fields).
- read: growthbook packages/back-end/src/controllers/features.ts:895 postFeatures — no cross-org flow. The body (912–919) is spread into the new feature (`...otherProps`). `organization`, `id`, `archived` and `version` are written after the spread, so the body cannot change the org. The `Object.assign` (1000) merges `normalizeTargetingProjects(feature)`. The body can set any other feature field on its own new feature, after `canCreateFeature`.
- read: growthbook packages/back-end/src/models/RampScheduleModel.ts:710 RampScheduleModel.applyApiUpdateLocked — no flow to the sink. The REST body (721, 730) is the update. It is checked against the in-lock document by `assertRampScheduleReplanAllowed`, and the `Object.assign` (877) merges `normalizeRampPlanForceValues(…)`, the server's normalized force values.
- read: growthbook packages/back-end/src/routers/attributes/attributes.controller.ts:278 getAttributeReferences — no flow. `req.query.ids` (283) becomes a set of keys to match. The `JSON.parse` calls (316, 349, 363) parse stored targeting conditions of the org's features, experiments and saved groups.
- read: growthbook packages/back-end/src/routers/events/events.controller.ts:26 getEvents — parsed request JSON reaches a query, contained. `req.query.type` is `JSON.parse`d (33) into `eventTypes`, and `applyFiltersToQuery` (`EventModel.ts:347`) puts it in `{ event: { $in: eventTypes } }` beside `organizationId`. A non-array either has no `length` and is dropped, or is refused by `$in`, which takes only an array. `$in` compares its elements as values, not as operators. The query stays in the caller's org.
- read: growthbook packages/back-end/src/routers/events/events.controller.ts:62 getEventsCount — as getEvents (67, 68), for a count.
- read: growthbook packages/back-end/src/routers/importing/importing.controller.ts:133 proxyLaunchDarklyRequest — a server-side proxy, confined. The body's `url` and `apiToken` (147) become a `fetch` (161) to `resolveProxyUrl(url, "https://app.launchdarkly.com")`, which refuses a URL whose origin or path prefix differs from the base (`importing.util.ts:7`). It is blocked on cloud. The fetch follows redirects (no `redirect: "error"`, unlike the Eppo proxy), so the vendor's redirect decides the final host.
- read: growthbook packages/back-end/src/routers/importing/importing.controller.ts:20 proxyStatsigRequest — as LaunchDarkly. The body's `endpoint`, `apiKey`, `method` (checked by `validateHttpMethod`) and `apiVersion` (41) become a `fetch` (58) inside `https://statsigapi.net/console/v1/`, following redirects.
- read: growthbook packages/back-end/src/routers/importing/importing.controller.ts:85 proxyEppoRequest — as above, confined to `EPPO_API_BASE_URL` with `redirect: "error"`. The `JSON.parse` (124) parses Eppo's response body (capped at 50 MB) to send it back.
- read: growthbook packages/back-end/src/routers/metric-analysis/metric-analysis.controller.ts:183 getLatestMetricAnalysis — no flow. `req.query.settings` is `JSON.parse`d (198) and then `metricAnalysisSettingsValidator.parse`d (zod) before the lookup. A `null` document throws on the date fix-up, an error rather than a flow. `req.params.metricid` (207, 219) selects the metric.
- read: growthbook packages/back-end/src/routers/organizations/organizations.controller.ts:184 getDefinitions — no flow. The request's `if-none-match` header (220) is compared with the computed ETag. The sink (221) is a bare `res.status(304).end()`.
- read: growthbook packages/back-end/src/routers/organizations/organizations.controller.ts:2427 postImportConfig — admin-only. `canManageOrgSettings` is checked first. The body's `contents` (2439) is `JSON.parse`d (2441) and given to `importConfig` as a `ConfigFile` with no schema check here, the org admin's own configuration.
- read: growthbook packages/back-end/src/routers/ramp-schedule/ramp-schedule.controller.ts:128 postRampSchedule — no flow to the sink. The body (140) is the new schedule, behind the plan check and `assertRampScheduleReplanAllowed`. The `Object.assign` (156) merges `normalizeRampPlanForceValues(…)`.
- read: growthbook packages/back-end/src/routers/revision/revision.controller.ts:999 postRebase — no flow. `req.params.id` and the body (1004, 1005) select the revision and the strategies. The `JSON.parse` (1066) parses the client's `mergeResultSerialized`, only to compare its conflict field names with the server's.
- read: verdaccio packages/middleware/src/middlewares/web/render-web.ts:32 <anonymous>:32 — no flow from request to sink (slice 4's verdict, re-read). `req.params.all` (33) becomes `filename`. The `sendFile` at 43 sends the operator's `config.web.favicon`, and only for `favicon.ico`. The request path goes through `sendFileSafe(staticPath, filename, …)`, which confines it to `staticPath`.
- read: verdaccio packages/plugins/audit/src/audit.ts:33 fetchAudit — read; finding withheld pending disclosure.
- read: verdaccio packages/web/src/api/readme.ts:62 <anonymous>:62 — no flow (slice 4's verdict, re-read). `req.query.v` (80) only selects a version that must exist. The sink (88) is a bare `res.end()` after a 404, and the readme leaves as `text/plain` through `next`.
- read: verdaccio packages/web/src/api/sidebar.ts:32 <anonymous>:32 — no flow (slice 4's verdict, re-read). As readme.ts: `req.query.v` (46) is used only by `resolveVersion`. The sinks (54, 80, 93) are bare `res.end()` calls after a 404.

## Before C90

### The pre-C89 run (2026-10-29), on the partial program

These are the witness steps (3)–(6) and the lines of the run before C89, as recorded then. Their `- oracle:`, `- node:`, `- recall:`, `- time:` and `- watch:` lines are marked `(pre-C89)`, so the witness greps count only the final ones. The oracle then took 7.77 s with 1,993,310,208 max RSS, under step (2)'s old command. Its outputs are in `scan-results/express-map/pre-c89/` and `scan-results/express-map/c89/before-growthbook/`.

#### (3) the regress (16:33:55Z to 16:55:10Z, 1,275.61 s)

```
make regress-javascript > regress-5.txt 2> regress-5.err; echo "exit=$?"   -> exit=0
grep -c '^== growthbook$'                                                  -> 1
grep -c '^  javascript-ext-express$'                                       -> 2
grep -c '^  javascript$'                                                   -> 3
grep -cE '^    claimed map-alone [0-9]+/[0-9]+ \([0-9.]+%\)$'              -> 2
grep -cE '^  by-origin (map|\+overlay) total [0-9]+$'                      -> 6
grep -c 'skipped (empty corpus list)'                                      -> 0
```

stdout and stderr went to separate files, and every grep ran on stdout, where the recipe echoes every line counted. growthbook's block, with the per-row and source-sink listings left out:

```
== growthbook
    2727 findings, 2 errors
  scan s: 975.5
  overlay out-of-scope: 0
  anchor failures: 0
  javascript-ext-express
    map      TOTAL oracle sites 681, found 666 -> recall 97.8%; points 701, over-match 13 -> precision 98.1%; function values (invisible to patterns) 0; unresolved 7486; skipped literal 0; counted … semantic-file=1089 … express-not-in-surface=10 express-event-generic=0 express-fact-name-skipped=0 express-augment=3 express-closure=15
    framework 2/38 (5.3%)
    +overlay TOTAL oracle sites 681, found 677 -> recall 99.4%; points 713, over-match 13 -> precision 98.2%; …
    claimed map-alone 666/668 (99.7%)
    no-callback-row 0
    shapes inline-route=32 typed=1362 chain=1188 module=55 maker=730 alias=6 wrapper=0 destructured=8 untyped-receiver=0 other=38
  javascript
    map      TOTAL oracle sites 2157, found 1319 -> recall 61.1%; points 1361, over-match 31 -> precision 97.7%; …
    framework 38/38 (100.0%)
    +overlay TOTAL oracle sites 2157, found 1377 -> recall 63.8%; points 1440, over-match 31 -> precision 97.8%; …
security-directive same-line lines covered: 0/0 (no markers in scope)
security-directive next-line lines covered: 0/0 (no markers in scope)
  source-sink map 17
  source-sink +overlay 19
  by-origin map javascript 9 / javascript-ext-express 7 / mixed 1 / other 0 / total 17
  by-origin +overlay javascript 9 / javascript-ext-express 9 / mixed 1 / other 0 / total 19
```

- recall's counts line for the Express map on growthbook is `sites 3419, inherited 55, other-map 15058, outside 0`.
- The Express seed map's numbers on growthbook rest on Limits 1: an oracle that resolves few of the back-end's own imports.
- The Node blocks on pm2 and verdaccio print the lines of `regress-before.txt`. pm2 is 1499/1470 and 1499/1475, verdaccio 497/398 and 497/476 with framework 67/67. verdaccio's Express block is slice 4's: 212/147, 212/206, claimed 147/149, c9 19/21 and 61/65. source-sink is pm2 65/66 and verdaccio 5/5, as in slice 4.
- The Node map on growthbook is new and reported, not compared (C26). Its largest map-alone misses (`javascript.recall-map.txt`) are `globalThis.String` (692 sites, 128 found), `globalThis.Number` (195, 36), `globalThis.RegExp.test` (74, 6; js-map Known limits (c), the regex literal), `http.IncomingMessage.headers` (12, 0, two rows), `http.ServerResponse.setHeader` (9, 0) and `http.IncomingMessage.method` (6, 0). They were not investigated in this slice.
- The 2 scan errors on growthbook are engine warnings:
  - `PartialParsing` at `packages/back-end/src/integrations/Mixpanel.ts:249`: `import("shared/types/integrations").` was unexpected, a type-position `import()`.
  - A `Syntax error` that leaves `packages/back-end/src/models/AnalyticsExplorationModel.ts` unscanned.
- Load averages were 3.56 / 3.86 / 4.13 at the start and 6.21 / 12.49 / 12.45 at the end; at 16:52 they read 11.82 / 16.00 / 13.48.

recall's wall time on growthbook (carried from slice 4: `one_to_one`'s cost was unmeasured there). Each run is `/usr/bin/time -p $PY tools/recall.py <map> …/growthbook/oracle.tsv …/poi.jsonl --scan … --overlay …`, on step (3)'s outputs:

```
recall javascript --map-only exit=0 real 0.41
recall javascript +overlay exit=0 real 0.42
recall javascript-ext-express --map-only exit=0 real 0.41
recall javascript-ext-express +overlay exit=0 real 0.41
```

0.41 s against `FILES_SECONDS` 120. The matching is cheap at the seed map's 681 wanted Express sites, and that number will grow as ids are classified (slices 7–10).

#### (4) the evidence: the oracle watch, the lists, the reads check and the C76 block, S=$X/slice-5.md, W=2

```
o=…; [ "$(awk -v o="$o" 'BEGIN {print (o > 900)}')" -eq 0 ] || …          -> (nothing: 7.77 s)
make -pn regress-javascript 2>/dev/null | grep -E '^JS_CORPORA_javascript-ext-express :?= ' | head -1   -> JS_CORPORA_javascript-ext-express := verdaccio growthbook
make -pn regress-javascript 2>/dev/null | grep -E '^JS_CORPORA_javascript :?= ' | head -1               -> JS_CORPORA_javascript := pm2 verdaccio growthbook
grep -cE '^- node: growthbook (map|\+overlay) [0-9]+/[0-9]+ [0-9.]+%$' $X/slice-5.md   -> 2
grep -c '^### Lock review$' $X/slice-5.md                                  -> 1
grep -c . /tmp/ex-need.txt                                                 -> 23
comm -23 /tmp/ex-need.txt /tmp/ex-read.txt | wc -l                         -> 0
grep -cE '^- recall: [a-z0-9-]+ (map|\+overlay|claimed) [0-9]+/[0-9]+ [0-9.]+%$' "$S"   -> 6
grep -cE '^- c9: overlay [0-9]+/65, claimed-map [0-9]+/[0-9]+$' "$S"       -> 1
grep -cE '^- time: rule-test slowest [0-9.]+ s(, scan [a-z0-9-]+ [0-9.]+ s)+, regress [0-9.]+ s$' "$S"   -> 1
[ "$slow" -eq 0 ] || [ "$(grep -cE '^- watch: [A-Za-z0-9-]+ open — time ' "$S")" -ge 1 ]; echo "time-watch=$?"   -> time-watch=0 (slow=1: the growthbook scan, 975.5 s)
```

The reads check ran on `scan-results/express-map/regress-5/`, the copy of step (3)'s regress directory. Step (6)'s snapshot reruns pm2 and verdaccio into `scan-results/js-map/regress/`. The needed set is 19 growthbook functions and verdaccio's 4.

#### (5) the test run, R="E9b E42"

```
make js-test > js-test-5.txt 2>&1; echo "exit=$?"                         -> exit=0: Ran 271 tests in 2483.588s OK; Ran 149 tests in 418.233s OK (skipped=1)
grep -cE '^(OK|OK \(skipped=[0-9]+\))$'                                   -> 2
grep -cE '^test_(JS_T|EX_E)[0-9]+[a-z]?_.* \.\.\. (skipped|FAIL|ERROR)'     -> 0
for r in E9b E42; do grep -qE "^test_EX_${r}_.* \.\.\. ok$" … || echo "missing $r"; done   -> (nothing)
```

16:55:12Z to 17:43:34Z (2,902 s). The one skip is `test_name_that_is_not_utf8_is_refused` (APFS), not an EX or JS row. E44, E45 and E41 pass unchanged, and so do T34 and T72 with their new subtests. E9b ran its TSV half: `scan-results/js-map/regress/growthbook/oracle.tsv` was step (3)'s.

#### (6) the regress diff

```
bash $X/regress-snapshot.sh /tmp/ex-regress-now.txt; echo "exit=$?"   -> exit=0
grep -c 'exit=0' /tmp/ex-regress-now.txt                              -> 4
diff $X/regress-before.txt /tmp/ex-regress-now.txt                    -> (nothing; diff exit 0)
```

17:43:34Z to 18:32:14Z (2,920 s). A copy of the output is `scan-results/express-map/regress-now-5.txt`, and `diff-5.txt` is empty. The snapshot covers pm2 and verdaccio only, with the lists overridden to them. growthbook's Node line is new and is reported under "Measured lines", not compared. The Go, Python and Java regress lines, the Node map's pm2 and verdaccio lines, both floor lines and the two `node-records` hashes match the baseline. Load averages were 12.27 / 10.32 / 8.27 at the start; at 19:07 local, during the Java regress, they read 28.42 / 30.14 / 31.58, and 21.14 / 35.06 / 35.51 at the end.

#### Measured lines (pre-C89)

- (pre-C89) oracle: growthbook 7.77 s, 1993310208 max RSS
- (pre-C89) node: growthbook map 1319/2157 61.1%
- (pre-C89) node: growthbook +overlay 1377/2157 63.8%

The two `- node:` lines are reported, not compared (C26): growthbook was not in js-map slice 25's baseline.

#### C76 lines (pre-C89)

- (pre-C89) recall: verdaccio map 147/212 69.3%
- (pre-C89) recall: verdaccio +overlay 206/212 97.2%
- (pre-C89) recall: verdaccio claimed 147/149 98.7%
- (pre-C89) recall: growthbook map 666/681 97.8%
- (pre-C89) recall: growthbook +overlay 677/681 99.4%
- (pre-C89) recall: growthbook claimed 666/668 99.7%
- (pre-C89) c9: overlay 61/65, claimed-map 19/21
- (pre-C89) time: rule-test slowest 4.51 s, scan pm2 112.1 s, scan verdaccio 114.3 s, scan growthbook 975.5 s, regress 1275.6 s
- (pre-C89) watch: scan-growthbook (superseded: under C91 the growthbook watch is at 1,800 s) — time 975.5 s, over half of `SCAN_SECONDS` (1,800 s), with both maps' rules on 1,145 files. It is the first growthbook scan, so there is no earlier value to compare. Load averages went from 3.56 to 16.00 (5-minute) during the regress. The rule-test value is slice 4's (4.51 s, its witness run), carried because slice 5 changes no rule.

The growthbook recall lines are for the seed map (21 rules) against an oracle that resolves few of growthbook's own imports (Limits 1). They are not a measure of the finished map. The recall watch starts at slice 7.


### C89 as written (stopped for a decision)


C89 (the user's answer to slice 5 grilling Q26, commit e7a7d51) extends this slice. Paths-file prefix keys make growthbook's `back-end/*` and `shared/*` imports resolve. Everything above this section is the pre-C89 run, on the partial program.

Done, red first:
- `tools/oracle/javascript/jsmap.js`:
  - `readPaths` takes `<package name>/*` keys whose value is a directory under `--root` written `<dir>/*`. It returns `{ files, dirs }`.
  - `prefixed()` resolves `<name>/<rest>` to `<dir>/<rest>`, trying `.ts .tsx .mts .cts .js .jsx .mjs .cjs` and then `index` with each. It never takes a declaration file, and the real path must stay under `--root`.
  - A matched prefix with no source file is `#unresolved`, never left to the deps. `*`, `@types/*` and every Express closure module's `<name>/*` exit 2 (C61 (a)). A directory outside `--root` exits 1. Bare keys are unchanged.
  - The pinned `tsc --noEmit --allowJs --checkJs` gives the same 4 errors as HEAD's `jsmap.js` (lines 332, 1792, 1909 and 1932 there), none in the changed lines.
- `tests/javascript/oracle/express/prefix/` (new fixture) and E9d in `tests/tools/test_jsmap.py`. E9b and E9d pass.
- `tools/oracle/javascript/paths/growthbook.json` adds `"back-end/*": "packages/back-end/*"` and `"shared/*": "packages/shared/src/*"`.

The oracle on growthbook with C89 (`scan-results/express-map/oracle-c89.log`, outputs in `scan-results/express-map/c89/as-c89/`): exit 0, 14.22 s, 3,013,591,040 max RSS, 0 enterprise sites. `grep -cE '^#unresolved\t(back-end|shared)/'` prints **1483, not 0**.

| | before C89 | C89 as written | `.d.ts` allowed (scratch) | `.d.ts` allowed, `shared/*` → `packages/shared/*` (scratch) |
|---|---|---|---|---|
| seconds / max RSS | 7.77 / 1,993,310,208 | 14.22 / 3,013,591,040 | 14.44 / 3,044,802,560 | 11.24 / 2,449,571,840 |
| `#unresolved` `back-end/` + `shared/` | 7,477 | 1,483 | 1,113 | 0 |
| sites / Express sites | 18,422 / 3,364 | 22,316 / 4,320 | 23,924 / 5,540 | 24,218 / 5,540 |
| `express.Request.*` / `.body` | 82 / 24 | 1,000 / 406 | 2,220 / 986 | 2,220 / 986 |
| `semantic-file` | 1,089 | 639 | 573 | 798 |

Why the residue is not 0:
- All 1,483 lines are declaration-file targets, which C89 says a prefix never resolves to.
  - 370 are `back-end/types/{api,request,scim,sdk-payload,installation,sdk-webhook-log}`: `packages/back-end/types/*.d.ts`, hand-written and committed.
  - 1,113 are `shared/types/…`: `packages/shared/types/*.d.ts`, 59 files, one of them a `.ts`. They are outside `packages/shared/src/`, so `shared/* → packages/shared/src/*` cannot reach them.
- The cost is large. `ApiRequest` (`src/util/handler.ts:45`) is `ApiRequestLocals & Request<…>`, and `ApiRequestLocals` is declared in `back-end/types/api.d.ts`. While that file is unresolved, the REST API handlers' `req` is not an Express request. Allowing the `.d.ts` targets moves `express.Request.body` from 406 to 986 sites.
- The two scratch columns ran `scan-results/express-map/c89/jsmap-dts.js`, a copy of `jsmap.js` that also tries `.d.ts`. That copy is evidence only, never committed. In it `.d.ts` comes after `.js`, unlike TypeScript's own order. With `shared/*` at the package root, a subpath with both a `.js` stub and a `.d.ts` (`packages/shared/validators.js`) resolves to the `.js`.

E9b on growthbook now sees the enterprise imports resolved. The 126 `back-end/src/enterprise…` import lines in the listed files were all `#unresolved` before C89 and are 0 now. The TSV still has 0 sites under `src/enterprise`, so the root-only rule (C21) is what keeps them out.

C90 (the user's answer to slice 5 grilling Q27, commit 732d8cc) amended C89 on these numbers. See below.

### The first C90 run (stopped: the growthbook scan timed out under `SCAN_SECONDS`)

C90 is done red first:
- `prefixed()` follows TypeScript's order (`.ts`, `.tsx`, `.d.ts`, `.js`, `.jsx`, `.mjs`, `.cjs`, then `index`), with a `.d.ts` allowed under `--root`.
- `shared/*` maps to `packages/shared/*`.
- E9d now has the `.d.ts` case and the `.d.ts`-beats-`.js` case (tdd-slice-5.md).

Witness steps (2)–(6) ran detached from `scan-results/express-map/long-5b.sh`, logging to `long-5.log`. The pre-C89 run's outputs moved to `scan-results/express-map/pre-c89/`.

(2) The oracle on growthbook (19:31:18Z to 19:31:33Z):
```
oracle exit=0
       14.53 real        21.62 user         1.75 sys
          3421421568  maximum resident set size
grep -c 'packages/back-end/src/enterprise/' $d/oracle.tsv                  -> 0
grep -cE '^#unresolved\t(back-end|shared)/' $d/oracle.tsv                  -> 0
```
- The TSV has 38,522 lines: 25,911 sites, 5,540 of them Express ids. `express.Request.*` has 2,220 sites and `express.Request.body` 986.
- `semantic-file` is 126, against 1,089 before C89. `express-augment` is 12. `#framework` is 130.
- Shapes: typed 1,366, chain 1,188, wrapper 1,162, alias 976, maker 730, other 92, module 55, inline-route 32, destructured 8.
- 9 `#unresolved` lines remain, none `back-end/` or `shared/`: `@slack/types` 5, `@growthbook/growthbook/plugins` 1, `dd-trace` 1, `prettier` 1, `snowflake-sdk/package.json` 1.
- The 126 `back-end/src/enterprise…` import lines resolve: enterprise files enter the program, and give no site.

(3) The regress (19:31:33Z to 20:09:39Z, 2,286.44 s) **exited 2**:
```
limit: tools/scan.sh: timed out after 1800s
error: growthbook: scan failed
make: *** [regress-javascript] Error 1
```
- pm2 and verdaccio completed. Their blocks, recall, c9, source-sink and by-origin lines included, are identical to the pre-C89 run (`diff` of the extracted lines is empty). Their scans took 192.0 s and 197.9 s, against 112.1 s and 114.3 s before.
- Load averages went from 8.80 / 7.87 / 9.00 at the start to 32.40 / 30.60 / 22.74 at 20:52 local, and 12.77 / 20.56 / 22.37 at the end.
- Why the growthbook scan grew: the overlay is built from the oracle's facts, and C90 types far more receivers. `#fact` went from 2,617 to 5,365 lines. The Node overlay went from 1,114 rules (0.9 MB) to 9,223 (9.7 MB), and the Express overlay from 669 (0.5 MB) to 3,375 (3.6 MB). Before C89 the scan took 975.5 s, with load averages up to 16.
- `SCAN_SECONDS` (1,800) was not raised.

Not run then: recall on growthbook (no `poi.jsonl`; the four timing runs exited 1 in 0.38–0.40 s), `make js-test` (stopped after 8 s), the regress snapshot and the reads. That run's outputs are in `scan-results/express-map/c90-failed/`.

#### The growthbook scan's cost under C90 (evidence only), which led to C91

`scan-results/express-map/c90-cost/cost.sh`, logged to `cost.log`, was run on the failed regress's C90 overlays (copied into `c90-cost/`) and its file list (1,145 files). Each scan ran alone, as `SCAN_FILES=… /usr/bin/time -l .venv/bin/python tools/limit.py --mem-mb 8192 --seconds 7200 -- tools/scan.sh corpus/growthbook <rule sets>`. No limit, Makefile, builder or plan was changed.

Inputs (`inputs.txt`):

| rule set | rules | bytes |
|---|---|---|
| `rules/javascript` (8 files) | 1,005 | 17,022,172 |
| `rules/javascript-ext-express` (4 files) | 21 | 3,243,091 |
| `javascript.overlay.yaml` (growthbook, C90) | 9,223 | 9,709,508 |
| `javascript-ext-express.overlay.yaml` (growthbook, C90) | 3,375 | 3,552,916 |

| scan | rule sets | exit | wall s | user s | max RSS | results | load before → after |
|---|---|---|---|---|---|---|---|
| (a) | both maps + both overlays | 0 | 1,924.91 | 19,533.68 | 19,080,380,416 | 4,968 | 6.15 / 15.41 / 20.08 → 8.73 / 17.77 / 23.13 |
| (b) | both maps only | 0 | 1,895.37 | 20,483.00 | 18,158,731,264 | 2,032 | 8.73 / 17.77 / 23.13 → 10.39 / 19.12 / 23.20 |
| (c) | both overlays only | 0 | 102.15 | 105.75 | 1,761,214,464 | 2,936 | 10.39 / 19.12 / 23.20 → 7.63 / 15.64 / 21.39 |
| (d) | not run: (c) is not the larger cost | | | | | | |

- Between those readings, `uptime` showed load averages of 28.36 / 28.23 / 25.09 at 21:23 local and 16.93 / 23.92 / 25.31 at 22:13.
- (a)'s points are exactly (b)'s plus (c)'s. Each result was keyed (`check_id`, path, start line and column, end line and column) with `jq`. The 4,968 sorted keys of (a) equal the 4,968 of (b) and (c) together (`cmp` exit 0).
- (a) and (b) each report the 2 engine warnings (`Mixpanel.ts` partial, `AnalyticsExplorationModel.ts`); (c) reports the second only.
- The cost is the two maps' rules, not the overlay. Those rules and the file list are the same as before C89, when the whole regress scan took 975.5 s.
- About 20,000 s of user CPU in about 1,900 s of wall time is roughly 10 engine workers in parallel. That is why the scan follows machine load: pm2's and verdaccio's scans, which use the same rules as before, went from 112–114 s to 192–198 s on this evening's load.

## Reviews

- Direct witness (main agent): `scan-results/express-map/witness-5.log`, exit 0, 6,320 s. Every check printed its expected value:
  - (1) growthbook verified at `ddd1141`, `corpus.py express growthbook` printed 4, `make js-deps` exit 0 (904 packages), 0 closure names in the lock.
  - (2) The oracle exit 0 under `limit.py`: 12.96 s real, 3,369,861,120 bytes max RSS. The `- oracle:` line is present once, with 0 `src/enterprise` sites and 0 `back-end/` or `shared/` `#unresolved` lines.
  - (3) The regress exit 0: 1 `== growthbook`, 2 Express headings, 3 Node headings, 2 claimed lines, 6 by-origin totals, 0 skip lines; `SCAN_SECONDS_growthbook` printed 1. Scans: growthbook 1,420.0 s, pm2 152.2 s, verdaccio 152.1 s.
  - (4) Reads: 44 needed, 0 missing. The C76 block printed 6, 1 and 1, with `time-watch=0`. The oracle watch printed nothing. The list was `verdaccio growthbook`, with 2 `- node:` lines and 1 `### Lock review`.
  - (5) `make js-test`: 2 OK lines (273 tests; 149 tests, skipped=1), 0 skipped/FAIL/ERROR rows, none of E9b, E9d, E42 or E44b missing.
  - (6) The regress diff: 4 `exit=0` lines and an empty diff.
  - The recall, c9 and node values equal Engineering's run. The `- time:` line holds Engineering's `long-5c` run, and the `- oracle:` line its `long-5b` run (`scan-results/express-map/c90-failed/long-5.log`).
  - E9d's fixture `tests/javascript/oracle/express/prefix/` (new) is required by C89 (3) and is not on row 5's literal list. The "heap" of Least confident 5 is max RSS from `/usr/bin/time -l`, not V8's heap, and `--mem-mb` is not enforced on macOS.
- code-review round 1: VERDICT SHIP. No blocking or major finding. Mutants M5, M6, M9, MK1, MK4 and ML1–ML4 were killed. Five MINOR findings, carried and not fixed:
  - (1) `prefixed()` is not TypeScript's resolution in full. TypeScript does not try `.mjs`/`.cjs` for an extensionless specifier, while `prefixed()` does. TypeScript maps a written `pkg/u.js` to `p/u.ts` and reads a directory's `package.json` `types`, while `prefixed()` leaves both `#unresolved` (visible, not silent). growthbook has 0 such imports. The two claims in this file that called the order TypeScript's were corrected after the review.
  - (2) A prefix specifier that leaves `--root` (`pkg/../../x`, or a symlink) is probed with `fs.realpathSync` outside the jail and counted only as `#unresolved`, not `refused-path`. Nothing is read outside `--root`. Fix: check `inside(path.resolve(stem), root)` before any filesystem call, and count a failure as `refused-path`.
  - (3) E9d leaves `.ts` before `.d.ts`, the under-`--root` check, the no-fallthrough to the deps, index-after-file, the `/*` value check and scoped keys untested (mutants M1–M4, M7 and M8 survive).
  - (4) E44b does not cover the `-` → `_` mapping or an environment override (MK2, MK3 and MK5 survive). A hyphenated corpus name with its own limit would break the recipe if the `subst` were lost.
  - (5) E9b's growthbook TSV half skips silently when the TSV is absent, and reads whatever TSV is present. The fixture and `corpus.py files` halves always run, and witness step (2) greps a fresh TSV.
  - Omitted by the reviewer: `*/*` exits 1, not 2 (still refused); no T34 case pins "an `os`-only package is kept" (ML5 survives).
- security round 1: VERDICT PASS. No path reads outside `--root`, replaces the Express closure's typings (a planted copy with a `package.json` exits 4; one without gives no Express id), or injects shell. TEX8 holds: 0 `src/enterprise` paths in any oracle, overlay, point, anchor or source-sink output. The one `scan.json` hit is an engine parse-error message quoting a root file's import line. TEX10 holds: the lock's express 4.21.2 agrees with `express: 4`. Three MINOR findings, carried and not fixed:
  - (6) The same issue as code-review (2): a prefix may leave its directory while staying under `--root`, which relative imports already allow, and an attempt to leave `--root` is not counted.
  - (7) make-lock's `cpu` drop runs before the NAME/SEMVER, DROP and PINNED_CLOSURE checks, and prints the raw name without `shown()`. The effect is fidelity only: a hidden package becomes `#unresolved`, and nothing resolves from an unreviewed place. Fix: validate first, and print through `shown()`.
  - (8) `regress-javascript` splices every environment `SCAN_SECONDS_*` value into the recipe inside double quotes. That is the operator's own environment, and `SCAN_SECONDS` is already spliced, so it adds no new trust boundary.
  - Corpus reads: the `GeneratedHypothesis.ts` description matches the code (its finding is withheld pending disclosure).
- qa round 1 (sf-verification): VERDICT VERIFIED. The witness log (exit 0, 6,320 s) printed every expected value. Nothing changed under rules/, generated/ or coverage/. E9b, E9d, E42 and E44b and the T34/T72 subtests assert their rows, and each tdd red matches HEAD's code. 8 of 40 growthbook reads were checked against the code, and 44 of 44 needed functions are read. The oracle, time, recall, c9 and node lines match the long-5b, long-5c and witness logs. Least confident 5 is measured at 14.53 s and 3.42 GB max RSS (witness: 12.96 s, 3.37 GB). The MINORs are carried, none blocking; MINOR (3) (E9d's surviving mutants) should be fixed in a later tool slice. QA's wording notes (the prefix fixture, the oracle line's run, two reads) were applied after the verdict.
