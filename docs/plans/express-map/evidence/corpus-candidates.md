# Express map: second-corpus candidates (C5, C12)

Measured 2026-10-22. C12 asks for a real-world, typed (TypeScript preferred)
app that uses Express 4 directly. The first corpus, verdaccio, pins Express 5:
`corpus/verdaccio/packages/{auth,api,middleware,web}/package.json` declare
`"express": "5.2.1"`. So the second corpus must be an Express 4 app.

Nothing was installed, built or run. Every clone is `git clone --depth 1` of
the default branch into the session scratchpad (`$S/candidates`).
`NODE_OPTIONS` was unset. All counts are greps over the checkout, read-only.

## Method

```
S=<session scratchpad>; cd $S/candidates
for r in louislam/uptime-kuma actualbudget/actual directus/directus medusajs/medusa \
         NodeBB/NodeBB TryGhost/Ghost parse-community/parse-server juice-shop/juice-shop \
         seerr-team/seerr growthbook/growthbook danny-avila/LibreChat; do
  n=${r#*/}; git clone -q --depth 1 https://github.com/$r.git $n
  echo "$r $(git -C $n rev-parse HEAD) $(git -C $n log -1 --format=%cI) $(git -C $n rev-parse --abbrev-ref HEAD)"
done
grep -rnE --include=package.json '"express"\s*:' $n | grep -v node_modules   # declared ranges
grep -nE "^\s*express:" $n/pnpm-workspace.yaml                               # pnpm catalog value
grep -nE "^  express@[0-9]" $n/pnpm-lock.yaml                                # pnpm locked
grep -nE '^"express@' -A2 $n/yarn.lock                                       # yarn locked
python3 -c "…d['packages'][k]['version'] for k ending node_modules/express"  # npm locked
python3 $S/measure.py <package dir>                                          # items 3-5, 7
```

The extra candidates came from searching for typed Express server apps. n8n was
also checked: its `pnpm-workspace.yaml` catalog has `express: 5.1.0`, so it is
Express 5 and was not cloned.

`measure.py` walks the directory given. It skips directories named
`node_modules dist build .git coverage test tests __tests__ e2e spec fixtures
__mocks__ cypress playwright` or starting with `.`. It also skips
`*.test|spec|e2e.*` files and `*.d.ts`. It keeps the `.js .cjs .mjs .ts .cts
.mts .jsx .tsx` files that remain.

- An **express file** has `from 'express'`, `require('express')` or
  `import('express')`.
- **type-only** counts the express files whose only express import is
  `import type … from 'express'`.
- **registrations** counts matches of
  `\b(app|router|\w*Router|\w*router|\w*App|\w*app|api|server)\.(get|post|put|patch|delete|all|use)\(`
  in express files. This is approximate: the receiver is chosen by name, not
  by type.
- **req** counts matches of `\breq\.(body|query|params|headers|cookies|url|path|ip|get\()`
  in express files.
- **res** counts matches of `\bres\.(send|json|redirect|sendFile|render|set|setHeader|end|cookie|download)\b`
  in express files.
- **scope files / LOC** counts every source file kept and its newlines.

A receiver sample checks the registration regex. It prints the receiver names
matched across the whole package, not only in express files, so its totals can
differ slightly from the table:

- directus/api/src: `router` 305, `app` 74, `mcpOAuthPublicRouter` 7, …
- growthbook back-end/src: `router` 397, `app` 324, `oauthAs*Router` 8, …
- Ghost/ghost/core: `router` 297, `siteApp` 44, `membersApp` 33, `apiApp` 19, …
- uptime-kuma/server: `app` 30, `router` 17, …

The lock tool's header (`tools/oracle/javascript/deps/make-lock.py`) accepts
`npm PACKAGE_LOCK` (package-lock.json v2/v3) and `pnpm PNPM_LOCK` (pnpm-lock.yaml
v9) only. It refuses git, http, `file:` and other non-registry sources, and npm
aliases. A yarn project would therefore need its lock converted, or re-resolved
with `npm-resolve` from its package.json.

## Results

The measurements below are for the package that runs Express. The whole-repo
runs (same script, repo root) differ only where the repo has other packages.
For example, medusa's whole repo has 54 express files, 33 registrations and
51/23 req/res uses.

| candidate | HEAD (date) | licence | express declared → locked | 4.x? | express files (ts/js; type-only) | registrations | req / res uses | lockfile | scope files / LOC |
|---|---|---|---|---|---|---|---|---|---|
| louislam/uptime-kuma `server/` | 2adb5bc32cb53a93722a7c348364a8290acd74d4 (2026-10-20) | MIT | `~4.22.1` → 4.22.2 | yes | 8 (2/6; 0) | 48 | 8 / 6 | package-lock v3 | 214 / 30,138 |
| actualbudget/actual `packages/sync-server` | d1a536f35c5a114eda0582d5a1d744a9103cc90e (2026-10-21) | MIT | `^5.3.0` → 5.3.0 | **no (5)** | 15 (9/6; 3) | 123 | 81 / 120 | yarn berry (`__metadata` 10) | 116 / 12,917 |
| directus/directus `api/` | d1ea172e678ccc6841a87ccabebda241f6ed2aee (2026-10-21) | Monospace Sustainable Core License 1.0 (source-available, not OSI; bars "Competing Use") | `catalog:` = `4.22.3` → 4.22.3 | yes | 90 (90/0; 41) | 385 | 795 / 138 | pnpm v9 | 850 / 85,574 |
| medusajs/medusa `packages/medusa` + `packages/core/framework` | f7add009dd2f142d98090a5194750e71b2147ddf (2026-10-21) | MIT, except Enterprise Edition materials | `^4.21.0` → 4.22.1 | yes | 16 + 33 (all ts; 0 + 2) | 8 + 18 | 15+33 / 0+17 | yarn berry (`__metadata` 6) | 800+146 / 46,862+9,219 |
| NodeBB/NodeBB `src/` | acca7f3471abd1c9ad1748a982b2408afa9dda73 (2026-10-21) | GPL-3.0 | `4.22.3` (install/package.json) → none | yes | 19 (0/19; 0) | 74 | 9 / 5 | **none committed** | 627 / 81,392 |
| TryGhost/Ghost `ghost/core` | c6cebcd2221e7492c5c84aa1c90411a421977118 (2026-10-21) | MIT | `catalog:` = `4.22.3` → 4.22.3 | yes | 60 (20/40; 20) | 413 | 127 / 88 | pnpm v9 | 1,798 / 180,872 |
| parse-community/parse-server `src/` | d7e308702b92bb159d66982b76f8f2b9f212b0de (2026-10-21) | Apache-2.0 | `5.2.1` → 5.2.1 | **no (5)** | 5 (1/4; 0) | 32 | 49 / 34 | package-lock v2 | 197 / 50,238 |
| juice-shop/juice-shop (reference only; C12 excludes) | 399fba76194305a312693eee44f4df64bdf0c3ce (2026-10-15) | MIT | `^4.22.1` → none | yes | 64 (64/0; 0) | 177 | 166 / 69 | **none committed** | 403 / 70,228 |
| *added:* growthbook/growthbook `packages/back-end` | ddd1141a419f56441ea754c5aa42795e81080291 (2026-10-22) | "Mixed": MIT except `src/enterprise` (GrowthBook Enterprise License) | `^4.21.2` → 4.21.2 | yes | 155 (155/0; 45) | 728 | 1,082 / 89 | pnpm v9 | 1,182 / 284,184 |
| *added:* seerr-team/seerr `server/` | 62ed636b0d4afbac8d3690c6c005d0dcd5b0d543 (2026-10-21) | MIT | `5.2.1` → 5.2.1 | **no (5)** | 29 (29/0; 2) | 60 | 533 / 17 | pnpm v9 | 239 / 39,656 |
| *added:* danny-avila/LibreChat `api/` | e081b566a42d3a83b8102157bd7806cf4ff63b17 (2026-10-17) | ISC | `^5.2.1` (+ `packages/api` `^5.1.0`) | **no (5)** | 84 (0/84; 0) | 642 | 303 / 138 | package-lock + bun.lock | 374 / 85,592 |

Notes on the rows:

- **directus.** The pnpm lock also holds `express@5.3.0`. It is pulled only by
  `@modelcontextprotocol/sdk`, `braintrust` and `express-rate-limit@8.7.1`;
  the `api` package's own import resolves to 4.22.3. The lock has no tarball,
  git, `file:` or `npm:` alias entries (`grep -c` = 0 each).
- **Ghost.** 22 more files take Express through the wrapper
  `ghost/core/core/shared/express.js`, which does `require('express')` and
  returns an `express()` app. measure.py does not count these files, because
  they never import `express` directly. The lock has 2 `npm:` aliases, both for
  TypeScript (`npm:typescript@7.0.2`, `npm:@typescript/typescript6@6.0.2`).
  The lock tool drops `typescript` (C39), but whether it refuses these aliases
  in scope was not run. Two thirds of the express files are JavaScript, typed
  through JSDoc.
- **growthbook.** `src/enterprise` holds 5 of the 155 express files (5
  registrations, 8/6 req/res uses, 43 files, 19,654 LOC) and would be scoped
  out for licence reasons. The lock has 0 tarball, git, `file:` and `npm:`
  entries. It is the largest candidate: back-end has 284k LOC. The pnpm lock
  holds one Express version, 4.21.2.
- **medusa.** Routes are file-based (`export const GET = (req: MedusaRequest, res) => …`),
  so few registrations are direct Express calls. Its yarn berry lock needs
  conversion.
- **uptime-kuma.** Most of its server API is socket.io; Express serves only 8
  files.
- **parse-server's** lock has 2 non-registry `resolved` entries
  (`spec/dependencies/mock-*-adapter`), both test-only. It is Express 5 anyway.
- **NodeBB** and **juice-shop** commit no lockfile.

## Picks

1. **growthbook/growthbook `packages/back-end`.** It is the most Express 4 use
   of any candidate: 155 all-TypeScript files, about 728 registrations and
   1,082 `req.` uses. It has a clean pnpm v9 lock that the lock tool accepts,
   and is MIT once `src/enterprise` is scoped out. The cost is size: 284k LOC
   means scan and oracle time to watch.
2. **directus/directus `api/`.** It is all-TypeScript Express 4.22.3 with 385
   registrations and 795 `req.` uses, a third of growthbook's size (85k LOC),
   and a clean pnpm v9 lock. Its licence, the Monospace Sustainable Core
   License, is source-available rather than OSI open source, so the user has
   to accept it.

If directus's licence is not acceptable, the next fit is TryGhost/Ghost
`ghost/core`. It is MIT, Express 4.22.3 with a pnpm v9 lock and about 413
registrations, but two thirds of its express files are JavaScript.

Ruled out:

- On the major version (Express 5): actual's sync-server, parse-server, seerr
  and LibreChat (and n8n).
- On the lockfile: NodeBB (no lock, JavaScript only) and medusa (yarn berry,
  file-based routing).
- On thin Express use: uptime-kuma (8 files; its API is socket.io).
