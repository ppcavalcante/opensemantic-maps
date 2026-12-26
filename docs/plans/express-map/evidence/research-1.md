# Research 1 — Express releases, type packages, 5.x removals, re-exports (express-map C3)

Answered by sf-research on 2026-10-22 (fetches through primary sources, listed per finding). The research agent had no write tool, so the main agent recorded its answer here and settled its two gaps with `npm view` on 2026-10-22 (commands below, run from `/tmp`).

## Q1 — latest releases and support

- `npm view express dist-tags --json` → `{"latest": "5.3.0", "latest-4": "4.22.3"}`.
- `npm view express time --json` → `"4.22.3": "2026-09-14T06:46:38.631Z"`, `"5.3.0": "2026-10-09T12:56:54.505Z"`. (GitHub release `published_at`: 2026-09-14T06:45:17Z and 2026-10-09T12:50:31Z; https://api.github.com/repos/expressjs/express/releases/tags/v5.3.0, …/v4.22.3.)
- https://expressjs.com/en/support/ lists v5.x and v4.x as supported, end "ongoing": "Only the latest version of any given major release line is supported." v3.x and earlier are end-of-life.

## Q2 — type packages

- `npm view @types/express versions --json` (highest per major): 4 → 4.17.25, 5 → 5.0.6 (`latest`).
- `npm view @types/express-serve-static-core versions --json`: 4 → 4.19.9, 5 → 5.1.3 (`latest`).
- `@types/express` 5.0.6 depends on `@types/body-parser: *`, `@types/serve-static: ^2`, `@types/express-serve-static-core: ^5.0.0` (https://registry.npmjs.org/@types/express/latest). `@types/express-serve-static-core` 5.1.3 depends on `@types/node`, `@types/qs`, `@types/range-parser`, `@types/send`.
- DefinitelyTyped `types/express/v4` declares 4.17.9999 (core `^4.17.33`, serve-static `^1`); `types/express-serve-static-core/v4` declares 4.19.9999 (https://raw.githubusercontent.com/DefinitelyTyped/DefinitelyTyped/master/types/express/v4/package.json, …/express-serve-static-core/v4/package.json).
- No `@types` package names an `express` version; only its own major/minor.

## Q3 — names Express 5 removed (https://expressjs.com/en/guide/migrating-5.html, "Removed methods and properties", as written)

`app.del()`; `app.param(fn)`; pluralized `req.acceptsCharset`/`acceptsEncoding`/`acceptsLanguage`; leading colon in `app.param(name, fn)`; `req.param(name)`; `res.json(obj, status)`; `res.jsonp(obj, status)`; `res.redirect(url, status)`; `res.redirect('back')` and `res.location('back')`; `res.send(body, status)`; `res.send(status)`; `res.sendfile()` (→ `res.sendFile()`); the `hidden`/`from` options of `res.sendFile` and `express.static`; `router.param(fn)`; `express.static.mime`; the `express:router` debug namespace.

"Changed" (semantics, not removals): path syntax, rejected promises, `express.urlencoded` `extended` default false, `express.static` `dotfiles` default "ignore", `router.param` with array names, `app.listen`, `app.router`, `req.body`, `req.host` (keeps the port), `req.params`, `req.query` (not writable, simple parser), `res.clearCookie`, `res.status`, `res.vary`.

`express.query` is not in the guide; its removal shows only in the source (Q4).

## Q4 — re-exports (`lib/express.js` at v4.22.3 and v5.3.0)

In both tags `exports.json`, `exports.raw`, `exports.text`, `exports.urlencoded` are `bodyParser.<x>` from `require('body-parser')`, and `exports.static` is `require('serve-static')`. Only 4.22.3 has `exports.query = require('./middleware/query')`. (https://raw.githubusercontent.com/expressjs/express/v4.22.3/lib/express.js, …/v5.3.0/lib/express.js.)

## Q5 — the 4.x typing closure's dependency ranges (added 2026-10-22 for C40)

`npm view <pkg> dependencies --json`, run by the main agent from `/tmp` on 2026-10-22 (re-run live by Gate 2 QA round 2 with the same result):

- `@types/express@4.17.25`: `{"@types/qs":"*","@types/body-parser":"*","@types/serve-static":"^1","@types/express-serve-static-core":"^4.17.33"}`
- `@types/express-serve-static-core@4.19.9`: `{"@types/qs":"*","@types/node":"*","@types/send":"*","@types/range-parser":"*"}`
- `@types/serve-static@1.15.10`: `{"@types/node":"*","@types/send":"<1","@types/http-errors":"*"}`
- `@types/send@0.17.6`: `{"@types/mime":"^1","@types/node":"*"}`

So the shared packages (qs, body-parser, range-parser, http-errors) accept any version, and `send` must be < 1 for serve-static 1.

## Limitations

- Web fetches went through a summarising model; the dist-tags, versions and publish times above were re-read with `npm view`. The re-export lines and the guide text were not re-read locally.
- The research agent rejected a summarised GitHub releases page that gave 4.22.2 and impossible years, in favour of the registry.
