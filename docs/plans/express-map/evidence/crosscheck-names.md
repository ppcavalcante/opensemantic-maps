# The bundled Express rules' names: hand dispositions (express-map slice 11; C4 (4), C7, C20)

Source: `crosscheck-express.py` (this slice), run from the repository root on 2026-11-10:

    .venv/bin/python docs/plans/express-map/evidence/crosscheck-express.py --map maps/javascript-ext-express.yaml \
        --surface coverage/javascript-ext-express-api-surface.txt \
        --rules-repo ../opengrep/tests/semgrep-rules --sha f0a382de1184139c5a356eb64ccd9bdfcc8ce526

- Inputs:
  - the map at SHA-256 `c04e1e76ae59c2e0…`, slice 10's map as confirmed in C98 (this slice does not change it);
  - the surface at `44de6015d6d4cd0c…`;
  - the rules: the engine checkout's `tests/semgrep-rules` submodule at `f0a382de`, read as git blobs. The fixed list is 47 files (45 under `javascript/express/` and the two named files), holding 53 rules. The tool reads 43 of them (`rules read 43, not JS/TS 10, not a mapping 0`); the 10 not read are the 10 rules under `javascript/express/security/audit/xss/` written for template files, not JavaScript: `ejs/explicit-unescape.yaml` (`template-explicit-unescape`, regex), `ejs/var-in-href.yaml` (`var-in-href`, regex), `ejs/var-in-script-src.yaml` (`var-in-script-src`, generic), `ejs/var-in-script-tag.yaml` (`var-in-script-tag`, generic), `mustache/explicit-unescape.yaml` (`template-explicit-unescape`, regex), `mustache/var-in-script-tag.yaml` (`var-in-script-tag`, generic), `pug/and-attributes.yaml` (`template-and-attributes`, regex), `pug/explicit-unescape.yaml` (`template-explicit-unescape`, regex), `pug/var-in-href.yaml` (`var-in-href`, regex) and `pug/var-in-script-tag.yaml` (`var-in-script-tag`, regex). Their `paths.include` is `*.ejs`/`*.html`, `*.mustache`/`*.hbs`/`*.html` or `*.pug`, and they match only template syntax (`<%- %>`, `{{{ }}}`, `!=` and `!{ }`, `&attributes`, an interpolation inside `<script>` or `href`), so they hold no Express API. The tool prints each file with its blob hash, and `entries skipped: link 0, submodule 0, other 45` (the `.js`/`.ts` test files beside the rules; slice-11.md).
- The script exits 0. It prints `counts bound 22 unread 24 ambiguous 22 absent 6` and `in-scope names the map cannot classify: 0`.
- What the 0 counts is js-map C149: bound names with an unreviewed id, and ambiguous names with an unreviewed candidate. The map has 0 unreviewed ids (C98), so every candidate below is mapped or excluded.
- Rule paths below are relative to `../opengrep/tests/semgrep-rules/`. Lines are the blob's, read with `git cat-file blob f0a382de:<path>`.

Evidence used:

- **Typings:** a member name was grepped in the pinned Express typings under `tools/oracle/javascript/node_modules`: `types-express4-express-serve-static-core` 4.19.9 and `types-express5-express-serve-static-core` 5.1.3 (`index.d.ts`). These are the ones the surface is read from.
- **Rule text:** the rule's own patterns, bindings and `metavariable-regex` values, at the lines cited.
- **The tool's binding lines:**
  - `$REQ` is express.Request, `$RES` express.Response and `$NEXT` express.NextFunction, each in the same 24 files.
  - No other parameter is bound (slice-11.md). So the bound names come from handler parameters the rules name as req, res and next, not from an overbinding.

## Ambiguous names (22)

Each is a member of a receiver that no import and no fixed-arity handler in the rule binds (`$ANY`). The tool reads it against every Express id ending in that member. Its candidates and their states are in the tool's fourth field. The disposition says which one the rule means, if any. Every candidate is mapped or excluded, so none counts in the 0.

- disposition: `$ANY.Request` (candidates: express.Request=excluded): `javascript/express/security/audit/express-ssrf.yaml:50` and `javascript/express/security/injection/tainted-sql-string.yaml:51`, in an arrow-function pattern whose destructured first parameter is annotated with Express's request type, reached through a namespace binding (`$EXPRESS`), so the rule means `express.Request`, the one candidate. The interface row is excluded; its members are decided one by one.
- disposition: `$ANY.body` (candidates: express.Request.body=mapped): `express-ssrf.yaml:40` and `tainted-sql-string.yaml:41` (`$REQ.body`). There `$REQ` is a parameter of a function pattern that fixes neither its position nor the parameter count, so it has no arity (`express-ssrf.yaml:37`, `tainted-sql-string.yaml:38`). The rule means `express.Request.body` (mapped), the one candidate.
- disposition: `$ANY.cookie` (candidates: express.Response.cookie=mapped): `javascript/express/security/audit/express-cookie-settings.yaml:94,106,156,168,219,231,281,293,343,355` (assignments that set the `cookie` option's `secure` flag on `$OPTS`). `$OPTS` is the options object passed to a call of `$SESSION`, which the rule binds to the cookie-session or express-session import. The rule means that middleware's `cookie` option, not `express.Response.cookie` (mapped). No Express name.
- disposition: `$ANY.cookies` (candidates: express.Request.cookies=mapped): `express-ssrf.yaml:42` and `tainted-sql-string.yaml:43` (`$REQ.cookies`, unbound as for `$ANY.body`). The rule means `express.Request.cookies` (mapped), the one candidate.
- disposition: `$ANY.delete` (candidates: express.IRoute.delete=mapped, express.IRouter.delete=mapped): a value of the `$METHOD` regex, an alternation of six HTTP verbs, on a call of `$APP.$METHOD` with an inline handler taking `$REQ` and `$RES`. It occurs in 24 rule files, e.g. `javascript/express/security/audit/express-open-redirect.yaml:43`, `javascript/express/security/cors-misconfiguration.yaml:38` and `javascript/sequelize/security/audit/sequelize-injection-express.yaml:47`. `$APP` is an Express app or router, so the rule means route registration, `app.delete`. In the typings that is IRouter's `delete: IRouterMatcher<this, "delete">` (4.19.9 line 260). Both candidates are mapped (entrypoint/http-handler).
- disposition: `$ANY.domain` (candidates: express.CookieOptions.domain=excluded): `express-cookie-settings.yaml:225,231` (an assignment to `$COOKIE.domain`, and `$OPTS.cookie.domain`). The cookie options of cookie-session or express-session, as for `$ANY.cookie`. Not `express.CookieOptions.domain` (excluded), which is `res.cookie`'s options type. No Express name.
- disposition: `$ANY.expires` (candidates: express.CookieOptions.expires=excluded): `express-cookie-settings.yaml:349,355`. The session middleware's cookie option, as for `$ANY.domain`. No Express name.
- disposition: `$ANY.get` (candidates: express.Application.get=mapped, express.IRoute.get=mapped, express.IRouter.get=mapped, express.Request.get=mapped, express.Response.get=excluded): the `$METHOD` value `get` on a call of `$APP.$METHOD`, in the same 24 files as `$ANY.delete`. The rule means route registration, `app.get`: `express.Application.get` and `express.IRouter.get`, both mapped. It does not mean `Request.get` or `Response.get`.
- disposition: `$ANY.head` (candidates: express.IRoute.head=mapped, express.IRouter.head=mapped): the `$METHOD` value `head`, the same 24 files. The rule means route registration, `app.head` (`express.IRouter.head`, mapped).
- disposition: `$ANY.headers` (candidates: express.DownloadOptions.headers=excluded, express.Request.headers=mapped, express.SendFileOptions.headers=excluded): `express-ssrf.yaml:43` and `tainted-sql-string.yaml:44` (`$REQ.headers`, unbound as for `$ANY.body`). The rule means `express.Request.headers` (mapped), not the two option types' `headers`.
- disposition: `$ANY.httpOnly` (candidates: express.CookieOptions.httpOnly=excluded): `express-cookie-settings.yaml:162,168`. The session middleware's cookie option, as for `$ANY.domain`. No Express name.
- disposition: `$ANY.name` (candidates: express.ILayer.name=excluded): `express-cookie-settings.yaml:44` (an assignment to `$OPTS.name`). The session cookie's name option of cookie-session or express-session. Not `express.ILayer.name` (excluded). No Express name.
- disposition: `$ANY.options` (candidates: express.IRoute.options=mapped, express.IRouter.options=mapped): the `$METHOD` value `options`, the same 24 files. The rule means route registration, `app.options` (`express.IRouter.options`, mapped).
- disposition: `$ANY.params` (candidates: express.ILayer.params=excluded, express.Request.params=mapped): `express-ssrf.yaml:41` and `tainted-sql-string.yaml:42` (`$REQ.params`, unbound as for `$ANY.body`). The rule means `express.Request.params` (mapped), not `ILayer.params`.
- disposition: `$ANY.path` (candidates: express.Application.path=excluded, express.CookieOptions.path=excluded, express.ILayer.path=excluded, express.IRoute.path=excluded, express.Request.path=mapped): `express-cookie-settings.yaml:287,293` (`$COOKIE.path`, `$OPTS.cookie.path`). The session middleware's cookie option, as for `$ANY.domain`. None of the Express candidates. No Express name.
- disposition: `$ANY.post` (candidates: express.IRoute.post=mapped, express.IRouter.post=mapped): the `$METHOD` value `post`, the same 24 files. The rule means route registration, `app.post` (`express.IRouter.post`, mapped).
- disposition: `$ANY.put` (candidates: express.IRoute.put=mapped, express.IRouter.put=mapped): the `$METHOD` value `put`, the same 24 files. The rule means route registration, `app.put` (`express.IRouter.put`, mapped).
- disposition: `$ANY.query` (candidates: express.IRouter.query=mapped, express.Request.query=mapped, express.query=excluded): `express-ssrf.yaml:39` and `tainted-sql-string.yaml:40` (`$REQ.query`, unbound as for `$ANY.body`), and `javascript/express/security/audit/possible-user-input-redirect.yaml:36` (a member of `$A.query` assigned to `$UNK`, then `$UNK` inside an argument of `$RES.redirect`). The rule means the request's query, `express.Request.query` (mapped). It does not mean the QUERY-method route registration `IRouter.query` or express4's `express.query` middleware maker.
- disposition: `$ANY.redirect` (candidates: express.Response.redirect=mapped): `possible-user-input-redirect.yaml:41` (a `$RES.redirect` call). This rule has no handler form, so `$RES` is unbound. The rule means `express.Response.redirect` (mapped), the one candidate.
- disposition: `$ANY.secure` (candidates: express.CookieOptions.secure=excluded, express.Request.secure=excluded): `express-cookie-settings.yaml:100,106` (assignments that set `$COOKIE.secure` and `$OPTS.cookie.secure`). The session middleware's cookie option, as for `$ANY.domain`. Not `res.cookie`'s option, and not `req.secure`. No Express name.
- disposition: `$ANY.use` (candidates: express.Application.use=mapped, express.IRouter.use=mapped): `javascript/express/security/audit/express-check-directory-listing.yaml:33,53` (`$APP.use` given the serve-index middleware, called inline or through `$SERVEINDEX`) and `javascript/express/security/audit/express-session-hardcoded-secret.yaml:50,54` (`$APP.use` given a call of `$SESSION`). The rule means middleware registration on an app, `express.Application.use` (mapped; `IRouter.use` on a router, mapped).
- disposition: `$ANY.write` (candidates: express.Response.write=mapped): `javascript/express/security/express-expat-xxe.yaml:88` (`$PARSER.write` on a query value, where `$PARSER` is a node-expat parser built at line 84). The rule means node-expat's `Parser.write`, not `express.Response.write` (mapped). No Express name.

## Absent names (6)

Each is a member of a bound root (a handler's req or res) that no surface spelling takes. An absent name is no surface id, so no map entry can classify it. An Express 4 or 5 API among them would be a surface gap. None is.

- disposition: `express.Request.files`, used in `javascript/express/security/audit/express-libxml-noent.yaml:52,53`, `javascript/express/security/audit/express-third-party-object-deserialization.yaml:52,53`, `javascript/express/security/express-xml2json-xxe.yaml:52,53` and `sequelize-injection-express.yaml:54,55` (the `data` buffer of any member of `$REQ.files`, decoded as UTF-8). This is the upload middleware's `req.files` (express-fileupload; `.data` is its uploaded file's buffer), not Express's own: neither pinned typing declares a `files` member (the one textual match of `files:` in each, 4.19.9 line 1115 and 5.1.3 line 1092, is a doc comment, `".html" files:`). It is not a surface gap. The overlay reaches such a project's augmented `Request` only through the oracle's facts.
- disposition: `express.Response.delete`, from `javascript/express/security/audit/xss/direct-response-write.yaml`. The tool takes the `$METHOD` regex values (line 46, the six HTTP verbs, written for `$APP.$METHOD` at line 43) rule-wide, and applies them to a `$RES.$METHOD` call with an object argument at line 118, a `pattern-not-inside` whose `$METHOD` is any method (slice-11.md Limits). The rule names no `res.delete`. Response has no such member: the verbs are IRouter's and IRoute's (4.19.9 lines 258-263 and 318-323). This is an artefact of the reading, not a surface gap.
- disposition: `express.Response.head`, from `direct-response-write.yaml`: the same rule-wide `$METHOD` value applied to the `$RES.$METHOD` call (lines 46, 118). Not a name the rule means and not a surface gap.
- disposition: `express.Response.options`, from `direct-response-write.yaml`: the same artefact (lines 46, 118). Not a surface gap.
- disposition: `express.Response.post`, from `direct-response-write.yaml`: the same artefact (lines 46, 118). Not a surface gap.
- disposition: `express.Response.put`, from `direct-response-write.yaml`: the same artefact (lines 46, 118). Not a surface gap.

## Notes (not names; no disposition needed)

- note: the same artefact gives one bound name, `express.Response.get` (excluded), from `direct-response-write.yaml:46,118`. It is a surface id, decided, and the rule does not mean it.
- note: the 24 unread members (`$ANY.<member>`, where no Express id ends in that member) are other libraries' members. They are on receivers that the same rules bind to other packages:
  - puppeteer's `evaluate`, `evaluateHandle`, `evaluateOnNewDocument`, `goto` and `setContent`;
  - phantom's `evaluateJavaScript`, `open`, `openUrl` and `property`;
  - vm's `compileFunction`, `runInContext`, `runInNewContext` and `runInThisContext`, on an unbound `$VM`, which js-map's crosscheck-names.md disposes;
  - vm2's and sandbox's `run`;
  - wkhtmltopdf's `generate`;
  - xml2json's `toJson`;
  - node-expat's `parse` and libxmljs's `parseXml`;
  - the xss sanitizer's `sanitize`;
  - sequelize's `sequelize` and a hash's `hash`;
  - `String.prototype`'s `includes`, `indexOf` and `replace`.
  None is an Express name.
- note: Express-shaped names the tool does not read (slice-11.md Limits). Each is either decided in the map or disposed of above:
  - The literal roots `req.$SOMETHING` (`possible-user-input-redirect.yaml:39`) and `query.$B` (line 33) are counted on the `outside:` line. If read, they would be `express.Request.*` (113 ids, 0 unreviewed) and `express.Request.query` (mapped).
  - `files.$ANYTHING` (`express-libxml-noent.yaml:68,69` and three other rules) is a member of the destructured `$REQ` parameter that the rule focuses on. It would be `express.Request.files`, absent and disposed of above. The bare `params`, `query`, `cookies`, `headers` and `body` in the same forms (e.g. `express-ssrf.yaml:53-57`) are no chain. They would be the Request members of those names, each also bound in the same rules or ambiguous above, and mapped.
  - `$REQ.$VALUE`, and `$VALUE` reached through a chain of members of `$REQ`, in `express-ssrf.yaml` (lines 73-123), on a `$REQ` no fixed arity binds, are dropped as an open member of an unbound receiver. If read, they would be `express.Request.*` (0 unreviewed).
  - `.send` at the end of a chain on `$RES` that calls `.set` or `.type` first (`direct-response-write.yaml:116,117,225`) is dropped as a member after a call result. It is `express.Response.send` (mapped), which the same rule also names directly at line 115 (a bound name).
