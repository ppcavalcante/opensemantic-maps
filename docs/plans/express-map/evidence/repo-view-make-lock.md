# repo-view: tools/oracle/javascript/deps/make-lock.py (Gate 3 grounding)

sf-repo-view, 2026-10-22, branch express-map at a61db84. Manual tier: the packet gave SMTC as UNHEALTHY, so only native read-only tools were used. The file is 412 lines. It imports `tools/jsdeps.py` as the owner of the lock format (36-37).

## Top-level declarations

| Decl | Lines | Purpose | Called from |
|---|---|---|---|
| `ROOT` | 35 | repo root (`parents[4]`) | :36, 324, 348 |
| **`DROP`** | **39** | `("@types/node", "typescript")`: the oracle's pinned copies, dropped from every lock (C39) | :71 |
| `MAX_LOCK` | 40 | a 64 MiB input cap | :108-110 |
| `class Refused` | 43-44 | exit 2 | throughout; caught at 396, 402 |
| `shown(text)` | 47-49 | escapes corpus text for messages | many |
| `semver_key(v)` | 52-54 | the semver sort key | :93 |
| `class Closure` | 57-103 | the closure accumulator. `__init__` 60-63 sets `found`, `dropped` and `workspaces`. `package(name, version, depth, integrity, resolved)` 65-84 validates and records the package, and returns True to follow its dependencies. `lines()` 86-103 renders the lock and notes | :131 (npm), 226 (pnpm), 401 |
| `read_text(path)` | 106-111 | capped UTF-8 read | :120, 212 |
| `is_types(name)` | 114-115 | `@types/*` | :155, 180, 245, 268 |
| **`npm_closure(path, scopes)`** | **119-202** | **npm converter** (package-lock v2/v3), with inner `keyname` 133-134, `resolve` 136-145, `edges` 147-156 and `owners_above` 158-160 | :400 |
| `PEERS` | 206 | the `(peer)` suffix regex | :279, 288 |
| **`pnpm_closure(path, scopes)`** | **209-291** | **pnpm converter** (pnpm-lock v9), with inner `target_of` 228-239, `deps_of` 241-248 and `above` 250-251 | :400 |
| `_PART`, `_ID`, `_PARTIAL`, `COMPARATOR`, `HYPHEN` | 295-299 | the node-semver range grammar | :316-318 |
| `BEFORE` | 300 | `2026-08-24` (pm2 v7.0.4 date, C22) | :301 |
| `NPM_FLAGS` | 301-305 | npm-resolve flags | :373 |
| `is_range(spec)` | 308-320 | a semver range test | :345 |
| `makefile_value(name)` | 323-327 | reads `^NAME := value` from the Makefile (`NODE_BIN`, `NPM_VERSION`) | :366, 395 |
| `npm_resolve(package_json, outdir, node_bin)` | 330-378 | runs the pinned npm on a reduced package.json to write a package-lock (C50) | :395 |
| `main(argv)` | 381-408 | `npm`, `pnpm` and `npm-resolve` subcommands | :412; tests/tools/test_jsdeps.py (subprocess `MAKE_LOCK`, line 14) |

Nothing in the Makefile runs it. Makefile:187 only names it in a comment, since locks are made once per pin by hand.

## Where a package can be dropped (not written to the lock)

1. **`DROP` names**, at `Closure.package` 71-73. `@types/node` and `typescript` are listed on stderr as `dropped: … (C39)`, and their dependencies are not followed.
2. **Duplicate versions**, at `Closure.lines` 90-96. One version per name is kept, the shallowest and then the highest, and the rest are noted `dropped duplicate:`.
3. **npm, optional and missing**, at 185-187. A dependency that is optional, or an optional peer (152-153), and that does not resolve is skipped silently.
4. **npm `inBundle`**, at 196-197. It is skipped as being inside its parent's tarball.
5. **npm `link`**, at 190-195. A workspace package is left out and its dependencies are followed (noted `workspace:`).
6. **npm devDependencies**, at 154-155 and 179-180. They are followed only when `@types/*` and on an own (workspace) package. Every other devDependency is never reached.
7. **pnpm optional and missing**, at 281-283. An optional entry missing from `packages` or `snapshots` is skipped silently.
8. **pnpm devDependencies**, at 245-246. As for npm, only `@types/*` on an importer is followed.
9. **pnpm `link:`**, at 275-277. The importer is followed and not written.
10. **pnpm env-only documents**, at 216-217. `configDependencies` and `packageManagerDependencies` documents are discarded.

A name in `jsdeps.TOOL_NAMES` that survives `DROP`, such as `jsmap-tool` or `types-node-22`/`types-node-24`, is **refused**, not dropped (97-98).

## Notes for the design

`express`, `@types/express` and their closure are not in `DROP`. If they become pinned tool copies (C24), adding them here and to `jsdeps.TOOL_NAMES` together keeps the lock and the check consistent. The two lists have separate owners today (39 here, jsdeps.py:44).
