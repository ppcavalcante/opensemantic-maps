# Repo view: tools/oracle/javascript/package.json and package-lock.json

Gate 3 grounding for express-map. This is a read-only view on branch `express-map`.
Neither file is modified in the working tree. The last commit touching jsmap.js,
package.json or package-lock.json is `fc8e03e`.

| file | lines | sha256 |
|---|---|---|
| package.json | 14 | `900c953468e2e71e9e463d2860a7a14964b10937b11b3e0611d1d1cb97281de8` |
| package-lock.json | 79 | `e970a9106cbafdc2f713d5d73749e2c15395ec19dc5ca0efaf18d97a9797e42d` |

Method: manual. SMTC was UNHEALTHY per the packet. The sources are `cat package.json`, a
`python3 json` dump of the lock's `packages`, the installed `node_modules/*/package.json`
versions, the Makefile `js-tool` target (Makefile 147-170), and jsmap.js lines 77-79 and
121-145. No npm or node was run. Tier: Manual.

## package.json (declarations)

| key | value |
|---|---|
| `name` | `jsmap-tool` |
| `version` | `0.0.0` |
| `private` | `true` |
| `description` | "The pinned TypeScript and @types/node that tools/oracle/javascript/jsmap.js loads (js-map C21, C48). Installed by `make js-tool` only." |
| `license` | `UNLICENSED` |
| `dependencies` | 4 entries, exact pins with no ranges (below) |

There are no `scripts`, `bin`, `devDependencies`, `engines`, `overrides` or `workspaces`.

### Dependencies and aliases

| dependency key (folder under node_modules) | spec | real package | version |
|---|---|---|---|
| `@types/node` | `26.6.4` | @types/node | 26.6.4 |
| `types-node-22` | `npm:@types/node@22.20.5` | @types/node (alias) | 22.20.5 |
| `types-node-24` | `npm:@types/node@24.19.1` | @types/node (alias) | 24.19.1 |
| `typescript` | `6.0.3` | typescript | 6.0.3 |

## package-lock.json

`lockfileVersion: 3`, `name: jsmap-tool`. The root entry repeats the four dependencies
above. There are 7 package entries, all with `resolved` pointing at
`https://registry.npmjs.org/…tgz` and a sha512 `integrity`:

| lock path | name (alias) | version | dependencies | license |
|---|---|---|---|---|
| `node_modules/@types/node` | - | 26.6.4 | `undici-types ~8.9.0` | MIT |
| `node_modules/types-node-22` | `@types/node` | 22.20.5 | `undici-types ~6.21.0` | MIT |
| `node_modules/types-node-22/node_modules/undici-types` | - | 6.21.0 | - | MIT |
| `node_modules/types-node-24` | `@types/node` | 24.19.1 | `undici-types >=7.24.0 <7.24.7` | MIT |
| `node_modules/types-node-24/node_modules/undici-types` | - | 7.24.6 | - | MIT |
| `node_modules/typescript` | - | 6.0.3 | - (engines `node >=14.17`, bins `tsc`, `tsserver`) | Apache-2.0 |
| `node_modules/undici-types` | - | 8.9.0 (hoisted, for @types/node 26) | - | MIT |

The installed tree (`tools/oracle/javascript/node_modules`, gitignored) matches the lock:
typescript 6.0.3, @types/node 26.6.4, types-node-22 -> @types/node 22.20.5, types-node-24
-> @types/node 24.19.1, and undici-types 8.9.0 / 6.21.0 / 7.24.6.

## How it is installed (Makefile `js-tool`, 147-170)

1. `NODE_BIN := /opt/homebrew/Cellar/node/26.7.0/bin`. The target checks
   `env -i node --version` = v26.7.0.
2. It checks `npm --version` = `NPM_VERSION` (11.19.0) under `env -i` with PATH, a scratch
   HOME and LANG.
3. It runs `npm ci --ignore-scripts --prefix tools/oracle/javascript` with empty user and
   global configs, `--registry=https://registry.npmjs.org/`, `--no-audit --no-fund --no-update-notifier`.

`npm ci` installs from the lock only, which enforces the integrity hashes and the
undici-types versions.

## How loadTool checks versions (jsmap.js 77-79, 121-145)

- Constants: `TS_VERSION = '6.0.3'` and
  `TYPINGS = {'@types/node':'26.6.4','types-node-22':'22.20.5','types-node-24':'24.19.1'}`.
  The keys are the **folder names** under `node_modules` (the alias names), not npm package
  names.
- `root = realpath(--tool)`, `nm = root/node_modules` (exit 4 when missing).
- `under(rel)`: `realpath(nm/rel)` must lie inside `nm` (exit 4 otherwise).
- `version(rel)`: reads `under(rel)/package.json`'s `.version`. For an alias folder this is
  the real @types/node version (the `name` field is `@types/node` and is not checked).
- Order:
  1. `version('typescript') === TS_VERSION`.
  2. Each `TYPINGS` entry `version(rel) === want`.
  3. Only then `require(under('typescript')/lib/typescript.js)` and re-check
     `ts.version === TS_VERSION`.

  Any mismatch is `Refused(4)`.
- Returns `typesNode = typings['@types/node']` (the 26.6.4 real dir), `typings`
  (rel -> real dir, used by `surface --node 22|24|26` through
  `LINES = {22:'types-node-22', 24:'types-node-24', 26:'@types/node'}`), and
  `tsLib = …/typescript/lib`.
- Not checked by loadTool: the undici-types copies, the lock's integrity, and any other
  package that might exist in `node_modules`. The program-level checks then require exactly
  one typings root: in `oracle`/`builtins` it must equal `typesNode`, in `surface` the
  line's dir (regex `node_modules/(@types/node|types-node-\d+)/`).
- `guard()` (101-105) separately requires node `v26.7.0` and an environment of only
  PATH/HOME/LANG (plus `__CF_USER_TEXT_ENCODING` on darwin). Its exit code is 3.

## Related files beside the package (not in scope, listed for orientation)

- `tools/oracle/javascript/deps/` holds `make-lock.py`, `pm2.lock` and `verdaccio.lock`.
  These are the corpus dependency locks given to `--deps`, not the tool package.
- `tools/oracle/javascript/paths/verdaccio.json` is the `--paths` workspace map.

## Limitations

- Manual tier. SMTC was not run (UNHEALTHY per the packet).
- No npm or node invocation, so the registry and integrity values are as recorded in the
  lock, not re-verified.
