# Probe 1 — Express handler shapes: engine forms and per-shape ceilings (express-map C23)

Run on 2026-10-22 by a subagent for Gate 2. It answers C23 (b): which Express `req`/`res` code shapes a map-alone pattern form can reach, measured on the pinned engine, and how much of each corpus, and of the 65 C9 rows, falls in each shape. It asserts no recall: the census is syntax only (no type checking), and nothing here ran the oracle.

**Provenance.**
- Engine: `../opengrep/bin/opengrep` (→ `_build/default/src/main/Main.exe`), `--version` 1.30.0. Flags as `tools/scan.sh` (`--taint-interfile --taint-interfile-depth=-1 --taint-intrafile --dataflow-traces --output-enclosing-context`) plus `--timeout 0 --json`. One engine run at a time; every run reported 0 errors.
- Parser for the census: `tools/oracle/javascript/node_modules/typescript` 6.0.3, `createSourceFile` only.
- growthbook: shallow clone at `scratchpad/candidates/growthbook`, commit `ddd1141a419f56441ea754c5aa42795e81080291` (origin `https://github.com/growthbook/growthbook.git`). Scope: `packages/back-end/src`, walked with red-team-1's skip set (`enterprise`, `test`, `__tests__`, `dist`, … and `*.test.*`/`*.spec.*`/`*.d.ts`): 1,134 files.
- verdaccio: `corpus/verdaccio` at `8e9efd1a907706d6e67416f102cd33f54b6d6fb0`. Scope: `.venv/bin/python tools/corpus.py files verdaccio --refused <tmp>` (the `--refused` argument is required): 278 files, 0 refused, identical to `scan-results/js-map/regress/verdaccio/files`. The red-team walk of `packages/` gives the same 262 uses.
- Scratchpad: `<scratch>/scratchpad/probe1/` (`a/` fixtures and rules, `census.js`, `gb.lines`, `vd.lines`, `c9.tsv`, `c9.out`). `census.js` sha256 `0c6d6234b2526a57f5d7d0aaa04959b856e606866d889c2a6bef66b92a8850ec`; it is reproduced in the Appendix.

## Summary

| | uses | (i) only | (i)+(ii-a) | (i)+(ii-a)+(ii-b) |
|---|---:|---:|---:|---:|
| growthbook `back-end/src` | 3,732 | 32 (0.9%) | 1,364 (36.5%) | 1,381 (37.0%) |
| verdaccio `packages/` (scope) | 262 | 123 (46.9%) | 139 (53.1%) | 142 (54.2%) |
| the 65 C9 rows | 65 | 13 (20.0%) | 19 (29.2%) | 21 (32.3%) |

- (ii-a) is a parameter annotated with an Express type, written directly (`Request`, `Response<…>`, `express.Request<…>`); Part A shows the typed form matches every such spelling. (ii-b) is an intersection or union containing one (`Request & {…}`): the plain typed form misses it, a separate `($Q: Request & $X)`/`($Q: $X & Request)` form matches it (Part A, A7/E2).
- (i) is counted, not measured: no inline-route (C13) form was run here. The (i) column assumes C13's forms reach every use inside an inline route callback.
- The largest shapes no form reaches are (iii), project aliases (growthbook 26.5%, verdaccio 38.5%, 44 of the 65 rows), and (iv), growthbook's `createApiRequestHandler(…)(async (req) => …)` wrapper (32.2%). Part A item 2: no typed form follows an alias, in the same file or another.
- Chained calls (`res.status(…).json(…)`) are counted apart from the uses: growthbook 1,213, verdaccio 8. The typed chain form `($R: Response).status(...).json(...)` matches (Part A, A8). 1,167 of growthbook's chains have a (ii-a) head.

## Part A — engine probe

Every rule is `languages: [typescript]`. "Guard (named)" is the generator's form (`build/lang/javascript.py` `typed_types`):

```yaml
patterns:
- pattern-inside: "import { Response } from $S;\n...\n"     # Request for the req rules
- metavariable-regex: {metavariable: $S, regex: "^['\"]?express['\"]?$"}
- pattern: <the pattern>
```

"Guard (default/ns)" is `pattern-either` of `import $TQ from $S;\n...\n` and `import * as $TQ from $S;\n...\n`, with the same regex. "Guard (as)" is `import { Response as $TY } from $S;\n...\n`.

Measured trap: an ES import binds `$S` **unquoted**. The first run used `^['"]express['"]$` and every guarded rule matched nothing; with the quotes optional (as `module_regex` documents) they match. Recorded so the Gate 3 forms keep the unquoted regex.

### Rules

| rule | pattern | guard |
|---|---|---|
| r1 | `($R: Response).json(...)` | none |
| r2 | `($Q: Request).body` | none |
| r3 | `($R: Response).json(...)` | named |
| r4 | `($Q: Request).body` | named |
| r5 | `($R: $TQ.Response).json(...)` | default/ns |
| r6 | `($Q: $TQ.Request).body` | default/ns |
| r7 | `($R: Response).status(...).json(...)` | none |
| r8 | `$R.json(...)` + `metavariable-type: {metavariable: $R, type: Response}` | none |
| r9 | `($Q: AuthRequest).body` | none |
| r10 | `($N: NextFunction)()` | none |
| r11 | `($R: Response<$T>).json(...)` | none |
| r12 | `($R: Response).$M(...).json(...)` | none |
| r13 | `($Q: Request & $X).body` (and, in run 2, either that or `($Q: $X & Request).body`) | none |
| g-named, g-named-req | `($R: Response).json(...)`; `($Q: Request).body` or `($Q: Request).headers` | named |
| g-as | `($R: $TY).json(...)` | as |
| g-bare | `($R: Response).json(...)` or `($R: Response).end(...)` | none |
| o1 / o2 / o3 / o4 | `($Q: Request).headers` / `($Q: Request)?.headers` / `$Q?.headers` / `req.headers` | none |

### Results (fixture lines are in the Appendix, tagged A1…G7)

| # | fixture shape | line | matched by | not matched by |
|---|---|---|---|---|
| A1 | `function h1(req: Request, res: Response)` | `req.body`, `res.json(a1)` | r1 r2 r3 r4 r8 r11 | |
| A2 | `const h2 = (req: Request, res: Response) =>` | both | r1 r2 r3 r4 r8 r11 | |
| A3 | class method `m(req: Request, res: Response)` | both | r1 r2 r3 r4 r8 r11 | |
| A4 | `res: Response<any>` | `res.json(1)` | r1 r3 r8 r11 | |
| A5 | `req: Request<{ id: string }, any, Body>` | `req.body` | r2 r4 | |
| A7 | `req: Request & { user: U }` | `req.body` | r13 | r2 r4 |
| E2 | `req: { user: U } & Request` | `req.body` | r13 (second branch) | r2 |
| A8 | `res.status(200).json(1)` | the chain | r7 r12 | r1 r3 r8 r11 |
| A9 | `({ body }: Request, res: Response) =>` | `res.json(body)` | r1 r3 r8 r11 | no rule reaches the destructured `body` |
| A10 | `next: NextFunction` | `next()` | r10 | |
| B1 | `import express from 'express'`; `req: express.Request, res: express.Response` | both | r5 r6 | |
| B2 | `express.Request<{ id: string }>`, `express.Response<any>` | both | r5 r6 | |
| C1 | `type AuthRequest = Request<…> & { user: U }` in the same file; `req: AuthRequest, res: ResAlias` | both | r9 (the alias name, written literally) | r1 r2 r3 r4 r8 r11 r13 |
| C2 | the same aliases imported from `./alias` | both | r9 | r1 r2 r3 r4 r8 r11 r13 |
| D1 | no import: the global (fetch) `Request`/`Response` | both | r1 r2 r8 r11 | r3 r4 (the guard excludes it) |
| E1 | `[1].forEach((i) => res.json(i))` in a typed handler; `await Promise.resolve(req.body)` | both | r1, r2 | |
| E3 | `const r2 = res; r2.json(1)` | `r2.json(1)` | r1 | |
| G1 | `import type { Request, Response } from "express"` | both | g-named g-named-req g-bare | |
| G2 | `import express, { Request, Response } from "express"` | both | g-named g-named-req g-bare | |
| G3 | `import { type Request, type Response } from "express"` | both | g-named g-named-req g-bare | |
| G4 | multi-line `import {\n NextFunction,\n Request,\n Response,\n} from "express"` | both | g-named g-named-req g-bare | |
| G5 | `import { Request as ExpressRequest, Response as ExpressResponse }` | `res.json` | g-as | g-named g-bare |
| G6 | `req?.headers?.via` (optional chaining), typed `req: Request` | `req?.headers` | o2 o3 | o1, g-named-req |
| G7 | `req.headers.via`, same file | `req.headers` | o1 o4 | |

Answers to the four questions:
1. **Typed metavariables match generic and qualified annotations.** `($R: Response)` matches `Response` and `Response<any>`; `($Q: Request)` matches `Request<{id: string}, any, Body>`; the generator's `$TQ.Response` form matches `express.Response` and `express.Response<any>`; function declarations, arrows, class methods, nested closures and a local copy all match. `metavariable-type` (r8) behaves the same. An intersection `Request & {user: U}` is **not** matched by the plain form; it needs its own form (r13), which matches either order. Without the import guard the form also matches the global fetch `Request`/`Response` (D1); with it, not. The named guard matches `import type {…}`, `import { type X }`, a default-plus-named import and a multi-line import; a renamed import needs the `as $TY` guard.
2. **Aliases: no.** `type AuthRequest = Request<…> & {…}`, in the same file (C1) or imported (C2), is matched by no `Request`/`Response` form, plain, generic or intersection. Only a rule naming `AuthRequest` itself matches, which is project knowledge (an overlay's, not a map's).
3. **Chains: the plain form no; a chain form yes.** `($R: Response).json(...)` does not match `res.status(200).json(x)`; `($R: Response).status(...).json(...)` and `($R: Response).$M(...).json(...)` do.
4. **Destructured parameters:** the `res` half matches; nothing reaches `body` destructured from `{ body }: Request` (no member access exists to match).

Also: optional chaining needs its own form. `($Q: Request).headers` misses `req?.headers`; `($Q: Request)?.headers` matches it (G6). In the census, 0 growthbook uses and 1 verdaccio use (`antiLoop.ts:13`, one of the 65 rows, shape (iii)) are optional.

## Part B — census per shape

**Method.** `census.js` (Appendix) extends `shape-census.js`: the same member sets, the same `req`/`res` receiver names, the same binding search (the nearest enclosing function with a parameter of that name). Each use is put in the first shape that applies:

- (i) inline route: the binding function is an argument of a call `X.get|post|put|patch|delete|del|all|use|head|options|param(…)`, whatever its annotation. The receivers seen: growthbook `app`, `router`; verdaccio `route`, `router`, `app`, `pkgRouter`.
- (ii-a) the parameter's annotation is a type reference to a name imported from `express` or `express-serve-static-core` (named, `as`, `import type`), or `X.Name` with `X` a default/namespace/`require` binding of it, generics included.
- (ii-b) an intersection or union with such a member.
- (iii) a project alias of an Express type: a `type`/`interface` whose definition (or `extends`) names an Express type or another such alias, found by name, project-wide, to a fixpoint. The index covers the scanned files plus `.ts`/`.d.ts` under `ALIAS_ROOTS` (growthbook `packages/back-end` and `packages/shared`, which brings in `back-end/types/scim.d.ts`; verdaccio `packages`). growthbook: 119 aliases; verdaccio: 3 (`$RequestExtend`, `$ResponseExtend`, `$NextFunctionVer`, `packages/middleware/src/types.ts:5-7`).
- (iv) unannotated, and the binding function is an argument of any other call (a project wrapper).
- (v) unannotated, not an argument of a call.
- (vi) other: no parameter binds the name, or another annotation (`Pick<Request, …>`, an object literal type, `Parameters<…>`, a non-Express type).

Chains (`res.X(…).Y` with `Y` a response member) are counted separately, by the shape of their `res` head, as in the red team's census.

### growthbook `packages/back-end/src` (without `src/enterprise`): 3,732 uses

| shape | uses | share | chains (`res.X(…).Y`) |
|---|---:|---:|---:|
| (i) inline route | 32 | 0.9% | 10 |
| (ii-a) Express type, direct | 1,332 | 35.7% | 1,167 |
| (ii-b) Express type in `&`/`\|` | 17 | 0.5% | 8 |
| (iii) project alias | 989 | 26.5% | 19 |
| (iv) project wrapper | 1,200 | 32.2% | 0 |
| (v) unannotated standalone | 39 | 1.0% | 6 |
| (vi) other | 123 | 3.3% | 3 |
| **total** | **3,732** | | **1,213** |

- (ii-a): `res: Response` 691, `res: Response<…>` 577, `req: Request` 50, `req: Request<…>` 14.
- (ii-b): `res: Response & { log: Request["log"] }` 12, `req: Request & ApiRequestLocals` 4, `res: Response & { sentry?: string }` 1.
- (iii): `req: AuthRequest` 772 (`src/types/AuthRequest.ts:28`, `Request<Params, unknown, Body, QueryParams> & {…}`), `res: ResponseWithStatusAndError` 19, then about 70 named request aliases (`PutSavedGroupRequest` 15, `PutConfigRequest` 11, `PutConstantRequest` 10, …), `AuthRequest & { user: IdToken }` 5, `ScimGetRequest` 4.
- (iv): all 1,200 are `req` inside `createApiRequestHandler(…)(…)` (`src/util/handler.ts:384`), unannotated and contextually typed.
- (vi): `Pick<ApiRequestLocals, …>` 35, `Parameters<InstanceType<typeof BaseClass…>>` 28, no binding parameter 23, `Pick<Request, …>` 15, object literal types 11, `IncomingRequest` 5, `ApiRequestLocals & {…}` 4, `RequestWithCookies` 2.
- (v) and (vi) were not read; by file (`models/TeamModel.ts`, `services/licenseServerManagedClickhouse.ts`, …) some are not Express receivers at all. The name-based census can over-count them; it cannot under-count (i)/(ii).

Ceiling, growthbook: (i) only **32/3,732 = 0.9%**; (i)+(ii-a) **1,364/3,732 = 36.5%**; with the intersection form (ii-b) **1,381 = 37.0%**. Counting the chains' tail calls as further uses (3,732 + 1,213 = 4,945) and adding the chain form: (i)+(ii-a)+(ii-b) heads 1,381 + 1,185 chain tails = 2,566/4,945 = 51.9%. That last figure is derived, not a census line; whether the oracle counts a chain tail as its own site is not measured here.

### verdaccio `packages/` (corpus.py scope, 278 files): 262 uses

| shape | uses | share | chains |
|---|---:|---:|---:|
| (i) inline route | 123 | 46.9% | 3 |
| (ii-a) Express type, direct | 16 | 6.1% | 1 |
| (ii-b) Express type in `&` | 3 | 1.1% | 3 |
| (iii) project alias | 101 | 38.5% | 1 |
| (iv) wrapper call | 7 | 2.7% | 0 |
| (v) unannotated standalone | 12 | 4.6% | 0 |
| (vi) other | 0 | 0.0% | 0 |
| **total** | **262** | | **8** |

- (i): 112 of the 123 are in callbacks annotated with the aliases (`route.get(…, async (req: $RequestExtend, res: $ResponseExtend, …) =>`); the inline-route form reaches them by position, not by type.
- (ii-a): `req: Request` 8 (`token-auth.ts`, `require-otp.ts`, `audit.ts`), `res: Response` 8. (ii-b): `res: Response & { report_error?: Function }` 3 (`audit.ts`).
- (iii): `req: $RequestExtend` 67, `res: $ResponseExtend` 34.
- (iv): all 7 are `res.statusCode` in `packages/store/src/storage.ts:414-447`, `remoteStream.on('response', async (res) => …)`: the **upstream** response, not Express's `res`. The census over-counts them; excluding them the total is 255 and the ceilings 48.2% / 54.5% / 55.7%.
- (v): `security.ts` `setSecurityWebHeaders(_req, res, next)` 8, `server.ts:65` `compressionFilter = (req, res) =>` 1, `file-utils.ts:57` 1, `api/src/index.ts:81` `getUsername: (req) => req.body…` 2.

Ceiling, verdaccio: (i) only **123/262 = 46.9%**; (i)+(ii-a) **139/262 = 53.1%**; with (ii-b) **142/262 = 54.2%**.

## Part C — the 65 C9 rows

The rows are the `#framework` lines of `scan-results/js-map/regress/verdaccio/oracle.tsv` for the six ids slice-25.md lists (`http.IncomingMessage.url` 20, `headers` 12, `method` 4, `event:data` 1, `http.ServerResponse.end` 9, `setHeader` 6): 52 (id, line) pairs. `headers` and `event:data` each carry two labels in the recall file (12 + 12, 1 + 1), so the 52 lines are 65 rows. `census.js rows` finds, on each line, the access of the id's member (`on` for `event:data`), walks to its root identifier and classifies the binding; every line had exactly one such access except `encode-pkg.ts:33` (two `req.url`, both (iii)).

| shape | rows | of which chains | rows by id |
|---|---:|---:|---|
| (i) inline route | 13 | 1 (`stage.ts:438` `res.status(…).end()`) | url 4, end 5, setHeader 4 |
| (ii-a) Express type, direct | 6 | 1 (`audit.ts:97` `res.status(500).end()`) | headers 2 (one line, two labels), method 2, end 1, setHeader 1 |
| (ii-b) `Response & {…}` | 2 | 2 (`audit.ts:85`, `:89`) | end 2 |
| (iii) `$RequestExtend`/`$ResponseExtend` | 44 | 0 | url 16, headers 22, method 2, event:data 2, end 1, setHeader 1 |
| (iv), (v), (vi) | 0 | | |
| **total** | **65** | 4 | |

The (iii) rows are `log.ts` (18 rows), `encode-pkg.ts` (6), `make-url-relative.ts` (8), `auth.ts:532,794`, `antiLoop.ts:13` (optional chaining), `media.ts:7`, `request-options.ts:14`, `dotfiles.ts:28`, `user-agent.ts:8`: the middleware functions `function x(req: $RequestExtend, …)`. The (i) rows include `package.ts:46,49`, whose receiver is named `_res`, which a name-based count would have missed.

Reachable under (i)+(ii): **19/65 = 29.2%** with the plain typed form (17 direct + `stage.ts:438` and `audit.ts:97`, which need the chain form; without it 17/65 = 26.2%). With the intersection form, **21/65 = 32.3%**. Under (i) only: **13/65 = 20.0%** (12 without a chain form). The other 44 rows (67.7%) are behind verdaccio's own aliases.

## What this means for the bar (for the user's decision, C4 (2), C9)

- No combination of the measured forms reaches 90% map-alone on either corpus or the 65 rows. The ceilings are 37.0% (growthbook), 54.2% (verdaccio) and 32.3% (65 rows) with every form Part A proved, and they assume C13's inline forms reach all of (i), which is not yet measured.
- The gap is (iii) project aliases and (iv) project wrappers: 58.7% of growthbook's uses, 38.5% of verdaccio's (41.2% counting the 7 non-Express (iv) uses), 67.7% of the 65 rows. Part A shows the engine does not follow an alias; reaching it needs project knowledge, which is the overlay's job (D21).
- The ceilings are census ceilings: the oracle's site count for these corpora under the Express ids is not measured, and the census counts `req`/`res`-named receivers only (the 65-row pass shows a `_res` handler the census misses).

## Appendix — fixtures

`fx/named.ts`

```ts
import { Request, Response, NextFunction } from 'express';
interface Body { a: string }
interface U { id: string }

function h1(req: Request, res: Response) {
  const a1 = req.body;            // A1 function decl, Request
  res.json(a1);                   // A1 function decl, Response
}
const h2 = (req: Request, res: Response) => {
  const a2 = req.body;            // A2 arrow
  res.json(a2);                   // A2 arrow
};
class C {
  m(req: Request, res: Response) {
    const a3 = req.body;          // A3 class method
    res.json(a3);                 // A3 class method
  }
}
function h4(req: Request, res: Response<any>) {
  res.json(1);                    // A4 Response<any>
}
function h5(req: Request<{ id: string }, any, Body>, res: Response) {
  const a5 = req.body;            // A5 Request<..., Body>
}
function h7(req: Request & { user: U }, res: Response) {
  const a7 = req.body;            // A7 Request & {user}
}
function h8(req: Request, res: Response) {
  res.status(200).json(1);        // A8 chain status().json()
}
const h9 = ({ body }: Request, res: Response) => {
  res.json(body);                 // A9 destructured param, res half
};
function h10(req: Request, res: Response, next: NextFunction) {
  next();                         // A10 NextFunction
}
```

`fx/defaultns.ts`

```ts
import express from 'express';

function g1(req: express.Request, res: express.Response) {
  const b1 = req.body;            // B1 express.Request
  res.json(b1);                   // B1 express.Response
}
function g2(req: express.Request<{ id: string }>, res: express.Response<any>) {
  const b2 = req.body;            // B2 express.Request<...>
  res.json(b2);                   // B2 express.Response<any>
}
```

`fx/alias.ts`

```ts
import { Request, Response } from 'express';
interface U { id: string }
export type AuthRequest<B = unknown> = Request<{ id: string }, unknown, B> & { user: U };
export type ResAlias = Response;

function k1(req: AuthRequest, res: ResAlias) {
  const c1 = req.body;            // C1 alias same file
  res.json(c1);                   // C1 alias same file
}
```

`fx/alias-other.ts`

```ts
import { AuthRequest, ResAlias } from './alias';

function k2(req: AuthRequest, res: ResAlias) {
  const c2 = req.body;            // C2 alias other file
  res.json(c2);                   // C2 alias other file
}
```

`fx/notexpress.ts`

```ts
// no express import: global fetch Request/Response
function n1(req: Request, res: Response) {
  const d1 = req.body;            // D1 global (non-Express) Request
  res.json();                     // D1 global Response
}
```

`fx2/extra.ts`

```ts
import { Request, Response } from 'express';
interface U { id: string }
export async function e1(req: Request, res: Response) {
  [1].forEach((i) => res.json(i));          // E1 nested closure use
  const x = await Promise.resolve(req.body); // E1 await operand
}
export const e2 = async (req: { user: U } & Request, res: Response): Promise<void> => {
  const y = req.body;                        // E2 intersection, Request second
};
export function e3(req: Request, res: Response) {
  const r2 = res;
  r2.json(1);                                // E3 local copy of res
}
```

`fx3/g1-typeonly.ts`

```ts
import type { Request, Response } from "express";
export function f1(req: Request, res: Response) {
  res.json(req.body);             // G1 import type { }
}
```

`fx3/g2-default-and-named.ts`

```ts
import express, { Request, Response } from "express";
export function f2(req: Request, res: Response) {
  res.json(req.body);             // G2 import default, { }
}
```

`fx3/g3-inline-type.ts`

```ts
import { type Request, type Response } from "express";
export function f3(req: Request, res: Response) {
  res.json(req.body);             // G3 import { type X }
}
```

`fx3/g4-multiline.ts`

```ts
import {
  NextFunction,
  Request,
  Response,
} from "express";
export function f4(req: Request, res: Response, next: NextFunction) {
  res.json(req.body);             // G4 multi-line import
}
```

`fx3/g5-renamed.ts`

```ts
import { Request as ExpressRequest, Response as ExpressResponse } from "express";
export function f5(req: ExpressRequest, res: ExpressResponse) {
  res.json(req.body);             // G5 import { X as Y }
}
```

`fx4/g6-optional.ts`

```ts
import { Request, Response } from "express";
export function f6(req: Request, res: Response) {
  if (req?.headers?.via != null) { res.end(); }   // G6 optional chaining
}
export function f7(req: Request) {
  const v = req.headers.via;      // G7 plain, same file
}
```

## Appendix — census.js

```js
// express-map C23 probe-1: shape census of req/res member uses (syntax only, no type checking).
// usage: node census.js walk <root>            (red-team-1's walk and skip set)
//        node census.js list <root> <filelist> (one path per line, relative to root)
//        node census.js rows <root> <filelist> <rows.tsv>   (Part C: classify oracle rows)
// env LINES=1 prints one line per use.
const ts = require('<repo>/tools/oracle/javascript/node_modules/typescript');
const fs = require('fs'), path = require('path');
const [mode, root, listFile, rowsFile] = process.argv.slice(2);
const SKIP = new Set(['node_modules','dist','build','test','tests','__tests__','enterprise','e2e','spec','fixtures','__mocks__','cypress']);
const REQ = new Set('body query params headers cookies url path ip ips get header method hostname protocol originalUrl baseUrl signedCookies host secure subdomains xhr accepts is on socket rawHeaders param'.split(' '));
const RES = new Set('send json status redirect sendFile render set setHeader end cookie download header type write attachment sendStatus locals clearCookie jsonp writeHead format location append vary getHeader headersSent statusCode links'.split(' '));
const ROUTE = new Set('get post put patch delete del all use head options param'.split(' '));
const EXPRESS_MODS = new Set(['express', 'express-serve-static-core']);

let files = [];
function walk(d) { for (const e of fs.readdirSync(d, { withFileTypes: true })) {
  if (e.name.startsWith('.') || SKIP.has(e.name)) continue; const p = path.join(d, e.name);
  if (e.isDirectory()) walk(p);
  else if (/\.(ts|js|mjs|cjs|tsx)$/.test(e.name) && !/\.d\.ts$/.test(e.name) && !/\.(test|spec)\./.test(e.name)) files.push(p); } }
if (mode === 'walk') walk(root);
else files = fs.readFileSync(listFile, 'utf8').split('\n').filter(Boolean).map(f => path.join(root, f));

const kindOf = f => f.endsWith('.tsx') ? ts.ScriptKind.TSX : (/\.(ts|mts|cts)$/.test(f) ? ts.ScriptKind.TS : ts.ScriptKind.JS);
const SF = new Map();
for (const f of files) SF.set(f, ts.createSourceFile(f, fs.readFileSync(f, 'utf8'), ts.ScriptTarget.Latest, true, kindOf(f)));

// per file: express imports (local name -> imported name; namespace/default names)
function expressImports(sf) {
  const named = new Map(), ns = new Set();
  for (const st of sf.statements) {
    if (ts.isImportDeclaration(st) && ts.isStringLiteral(st.moduleSpecifier) && EXPRESS_MODS.has(st.moduleSpecifier.text) && st.importClause) {
      const c = st.importClause; if (c.name) ns.add(c.name.text);
      const b = c.namedBindings;
      if (b && ts.isNamespaceImport(b)) ns.add(b.name.text);
      if (b && ts.isNamedImports(b)) for (const el of b.elements) named.set(el.name.text, (el.propertyName || el.name).text);
    }
    // const express = require('express')
    if (ts.isVariableStatement(st)) for (const d of st.declarationList.declarations)
      if (d.initializer && ts.isCallExpression(d.initializer) && d.initializer.expression.getText(sf) === 'require'
          && d.initializer.arguments[0] && ts.isStringLiteral(d.initializer.arguments[0]) && EXPRESS_MODS.has(d.initializer.arguments[0].text) && ts.isIdentifier(d.name)) ns.add(d.name.text);
  }
  return { named, ns };
}
const IMP = new Map(); for (const [f, sf] of SF) IMP.set(f, expressImports(sf));

// an Express type reference, written directly: Request, Request<...>, express.Request, X as imported
function expressRef(t, f) {
  if (!t || !ts.isTypeReferenceNode(t)) return null; const { named, ns } = IMP.get(f); const n = t.typeName;
  if (ts.isIdentifier(n) && named.has(n.text)) return named.get(n.text);
  if (ts.isQualifiedName(n) && ts.isIdentifier(n.left) && ns.has(n.left.text)) return n.right.text;
  return null;
}
function refNames(t, out = []) { // identifiers named as type references anywhere inside t
  const v = n => { if (ts.isTypeReferenceNode(n)) out.push(n); if (ts.isExpressionWithTypeArguments(n)) out.push(n); ts.forEachChild(n, v); }; v(t); return out;
}
// project aliases of Express types (by name, project-wide, to a fixpoint): type X = ...Express type...; interface X extends Express type
const decls = []; // [name, file, node]
// declaration index: the scanned files plus ALIAS_ROOTS (colon-separated dirs; .d.ts included; node_modules/dist/build skipped)
const extra = []; function walkD(d) { for (const e of fs.readdirSync(d, { withFileTypes: true })) {
  if (e.name.startsWith('.') || ['node_modules', 'dist', 'build'].includes(e.name)) continue; const p = path.join(d, e.name);
  if (e.isDirectory()) walkD(p); else if (/\.(ts|tsx|mts|cts)$/.test(e.name) && !SF.has(p)) extra.push(p); } }
for (const d of (process.env.ALIAS_ROOTS || '').split(':').filter(Boolean)) walkD(d);
const DSF = new Map(SF); for (const f of extra) { const sf = ts.createSourceFile(f, fs.readFileSync(f, 'utf8'), ts.ScriptTarget.Latest, true, kindOf(f)); DSF.set(f, sf); IMP.set(f, expressImports(sf)); }
for (const [f, sf] of DSF) { const v = n => { if (ts.isTypeAliasDeclaration(n) || ts.isInterfaceDeclaration(n)) decls.push([n.name.text, f, n]); ts.forEachChild(n, v); }; v(sf); }
const ALIAS = new Set();
function mentionsExpress(node, f) {
  const parts = ts.isTypeAliasDeclaration(node) ? [node.type] : (node.heritageClauses || []).flatMap(h => h.types);
  for (const p of parts) for (const r of refNames(p)) {
    if (ts.isTypeReferenceNode(r)) { if (expressRef(r, f)) return true; const nm = r.typeName.getText(); if (ALIAS.has(nm.split('.').pop())) return true; }
    else { const e = r.expression; const { named, ns } = IMP.get(f);
      if (ts.isIdentifier(e) && (named.has(e.text) || ALIAS.has(e.text))) return true;
      if (ts.isPropertyAccessExpression(e) && ts.isIdentifier(e.expression) && ns.has(e.expression.text)) return true; }
  }
  return false;
}
for (let changed = true; changed;) { changed = false; for (const [nm, f, n] of decls) if (!ALIAS.has(nm) && mentionsExpress(n, f)) { ALIAS.add(nm); changed = true; } }

function paramOf(id) { let n = id.parent; const name = id.text;
  while (n) { if (ts.isFunctionLike(n) && n.parameters) for (const p of n.parameters) if (ts.isIdentifier(p.name) && p.name.text === name) return [n, p]; n = n.parent; }
  return null; }
function annotation(t, f) {
  if (expressRef(t, f)) return ['ii-a', (t.typeArguments ? 'generic ' : '') + expressRef(t, f)];
  if (ts.isIntersectionTypeNode(t) || ts.isUnionTypeNode(t)) {
    if (t.types.some(m => expressRef(m, f))) return ['ii-b', (ts.isIntersectionTypeNode(t) ? '& ' : '| ') + t.getText().slice(0, 40)];
    if (t.types.some(m => ts.isTypeReferenceNode(m) && ALIAS.has(m.typeName.getText().split('.').pop()))) return ['iii', 'alias in ' + t.getText().slice(0, 40)];
  }
  if (ts.isTypeReferenceNode(t) && ALIAS.has(t.typeName.getText().split('.').pop())) return ['iii', t.typeName.getText()];
  return ['vi', 'annot ' + t.getText().replace(/\s+/g, ' ').slice(0, 40)];
}
function classify(id, f) { // id: the receiver identifier
  const r = paramOf(id); if (!r) return ['vi', 'no param binding'];
  const [fn, p] = r; const call = fn.parent; const sf = SF.get(f);
  const isArg = call && ts.isCallExpression(call) && call.arguments.includes(fn);
  if (isArg && ts.isPropertyAccessExpression(call.expression) && ROUTE.has(call.expression.name.text)) return ['i', 'route ' + call.expression.expression.getText(sf).slice(0, 20) + '.' + call.expression.name.text + (p.type ? ' annotated' : '')];
  if (p.type) return annotation(p.type, f);
  if (isArg) return ['iv', 'call ' + call.expression.getText(sf).replace(/\s+/g, ' ').slice(0, 40)];
  return ['v', 'unannotated standalone'];
}
const rootId = e => { while (true) { if (ts.isIdentifier(e)) return e; if (ts.isCallExpression(e) || ts.isPropertyAccessExpression(e) || ts.isElementAccessExpression(e) || ts.isNonNullExpression(e) || ts.isParenthesizedExpression(e)) { e = e.expression; continue; } return null; } };

const C = {}, D = {}, CH = {}; const inc = (o, k) => o[k] = (o[k] || 0) + 1; let total = 0, chains = 0;
const loc = (f, n) => path.relative(root, f) + ':' + (SF.get(f).getLineAndCharacterOfPosition(n.getStart()).line + 1);

if (mode !== 'rows') {
  for (const [f, sf] of SF) { if (!/\b(req|res)\b/.test(sf.text)) continue;
    const v = n => {
      if (ts.isPropertyAccessExpression(n)) { const m = n.name.text, e = n.expression;
        if (ts.isIdentifier(e) && ((e.text === 'req' && REQ.has(m)) || (e.text === 'res' && RES.has(m)))) {
          const [k, d] = classify(e, f); inc(C, k); inc(D, k + ' | ' + e.text + ' | ' + d); total++;
          if (process.env.LINES) console.log('L\t' + loc(f, n) + '\t' + e.text + '.' + m + '\t' + k + '\t' + d + (n.questionDotToken ? '\toptional' : ''));
        } else if (ts.isCallExpression(e) && ts.isPropertyAccessExpression(e.expression) && ts.isIdentifier(e.expression.expression) && e.expression.expression.text === 'res' && RES.has(m)) {
          const [k] = classify(e.expression.expression, f); inc(CH, k); chains++; } }
      ts.forEachChild(n, v); }; v(sf); }
  console.log('files', SF.size, 'express-derived project aliases', ALIAS.size + ':', [...ALIAS].sort().join(' '));
  console.log('TOTAL uses', total);
  for (const k of ['i', 'ii-a', 'ii-b', 'iii', 'iv', 'v', 'vi']) console.log('SHAPE', k, C[k] || 0, ((C[k] || 0) * 100 / total).toFixed(1) + '%');
  console.log('CHAINS res.X(...).Y', chains); for (const k of ['i', 'ii-a', 'ii-b', 'iii', 'iv', 'v', 'vi']) console.log('CHAIN', k, CH[k] || 0);
  for (const [k, n] of Object.entries(D).sort((a, b) => b[1] - a[1])) console.log('DETAIL', n, k);
} else {
  // rows: tag, id, file, line. member: last id segment; event:data -> on
  const rows = fs.readFileSync(rowsFile, 'utf8').split('\n').filter(Boolean).map(l => l.split('\t'));
  for (const [, id, file, line] of rows) {
    let m = id.split('.').pop(); if (m.startsWith('event:')) m = 'on';
    const f = path.join(root, file), sf = SF.get(f); const hits = [];
    const v = n => { if (ts.isPropertyAccessExpression(n) && n.name.text === m && sf.getLineAndCharacterOfPosition(n.name.getStart()).line + 1 === +line) hits.push(n); ts.forEachChild(n, v); }; v(sf);
    const out = hits.map(n => { const r = rootId(n.expression); const chain = !ts.isIdentifier(n.expression);
      const [k, d] = r ? classify(r, f) : ['vi', 'no root']; return `${k}\t${chain ? 'chain' : 'direct'}\t${r ? r.text : '?'}\t${d}`; });
    console.log(`${id}\t${file}:${line}\t${hits.length}\t${out[0] || 'NOT FOUND'}${out.length > 1 ? '\t+' + out.slice(1).map(o => o.split('\t')[0] + '/' + o.split('\t')[1]).join(',') : ''}`);
  }
}
```
