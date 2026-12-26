# Red Team 1 — Express map, Gate 2

Returned by sf-red-team on 2026-10-22. Recorded verbatim. Its census script is copied to `evidence/shape-census.js`.

Verdict: **FLAWED** (UNSOUND)

**Review kind:** red-team · **Review:** independent
**Subject:** architecture `docs/plans/express-map/02-architecture.md`=d8a1c23ebe27a8c9a8ffdcaff369db23ab3c118ce998e20f44d14bebb3d992af; `01-product.md`=2668245f199ccd0ba8020879b88be4e25b52fa7310f274caebddaa946bd57d80; `evidence/threat-model-1.md`=356804b5f8ea5a5cb57255b2df8bd95620b11a3b040fe99dc49a6c462013007b

**Bottom line:** Under this architecture, the two approved Gate 1 recall bars (check 2 on both corpora, and check 5) cannot be met. Most Express `req`/`res` uses on both corpora are in standalone functions whose parameters use project type aliases, or sit behind project wrappers; the new handler-callback forms (C13) never reach those. Separately, moving the Express typings into the pinned set would silently change how the Node map's verdaccio sites are attributed, which breaks the byte-identical promise (C19) and the 65-row list check 5 is counted over.

**Blocking findings**
- **F1 BLOCKER:** checks 2 and 5 are not reachable with the C13 forms. Measured ceilings are about 27–37% on growthbook, about 53% on verdaccio, and about 20–30% on the 65 rows.
- **F2 BLOCKER:** pinning the Express typings changes the oracle's C117 rule and its `#framework` flag. Express itself redeclares `url` and `method` (24 of the 65 rows), so the Node map's verdaccio line moves and check 5's rows lose their Node ids.

## Findings

**F1 — BLOCKER · Hard bar / Risk order · breaks C4 (2), C9 (Gate 1 checks 2 and 5), C5, and the Constraints line "feasibility … (Gate 4)"**
- **Evidence:** a syntax census with the pinned TypeScript parser (`scratchpad/shape.js`, no type checking). It counts `req.X`/`res.X` uses of request/response member names and finds the parameter each binds to.
  - **growthbook `packages/back-end/src`, without `src/enterprise`:** 3,732 uses, split as follows.
    - Inline callbacks in a route call, the only shape C13 reaches: 32 (0.9%).
    - Inline inside the project wrapper `createApiRequestHandler(spec)(async (req) => …)`: about 1,200, untyped and contextually typed.
    - Standalone `req: AuthRequest`: 763. `AuthRequest = Request<…> & {…}` is a project alias (`src/types/AuthRequest.ts:28`); about 200 more use other aliases.
    - Standalone `res: Response`: 1,260, plus `req: Request` 64. These are reachable only if the *typed* form is extended to Express types, and only if typed metavariables match generic annotations like `Response<…>`. Neither is stated or measured.
    - Separately, 1,213 `res.status(…).json(…)` chains: a method on a chain result is unreached (Known limit JS (b)).
  - **verdaccio `packages/`:** 262 uses. 123 are inline in a route call, 101 are standalone with the `$RequestExtend`/`$ResponseExtend` aliases (`packages/middleware/src/types.ts:5-6`), and 16 are typed `Request`/`Response`.
  - **The 65 C9 rows** (52 lines, from `scan-results/js-map/regress/verdaccio/oracle.tsv` `#framework` lines): of the accesses on those lines, 35+2 are standalone with an alias, for example `log.ts:52` `return function log(req: $RequestExtend, …)` and `make-url-relative.ts:16`. Only 11 are inline in a route call, and 5 are typed `Request`/`Response`.
  - The 90% bar is out of reach on both corpora unless the plan adds a form that is not designed.
- **Consequence:** classification would be spent against a bar that cannot pass, which is the "two feasibility STOPs" pattern js-map hit. The plan puts the feasibility check at Gate 4, after C5 and C13 are already fixed.
- **Smallest fix:**
  - Move the feasibility measurement into Gate 2. Run the oracle with the Express ids on both corpora, sort each site by shape (inline route / typed Express / alias / wrapper / chain), and record each ceiling.
  - Add the typed form over Express `Request`/`Response`/`NextFunction` to the Fit table for `javascript.py`, with a generic-annotation probe.
  - Then take the result to the user. Either (a) reopen Gate 1 to restate checks 2 and 5 (for example per-shape recall, or deciding +overlay as js-map C114 did), or (b) pick a corpus whose handlers are inline. Neither growthbook nor verdaccio is such a corpus.
  - Per CLAUDE.md, a name-based `req`/`res` heuristic is not an acceptable way to get there.

**F2 — BLOCKER · Foundations / Dependencies · breaks C6, C10, C19 and the Constraints line "Node map … byte-identical"**
- **Evidence:**
  - C117 `redeclared` fires only for a member whose declaration is `fromDeps` (`tools/oracle/javascript/jsmap.js:834-839`). `viaDeps`, which sets `#framework`, stops at any `ids.pinned` type (`jsmap.js:723-740`).
  - Express core redeclares `method: string` and `url: string` on `Request` (`.js-deps/verdaccio/node_modules/@types/express-serve-static-core/index.d.ts` 5.1.3, around lines 651 and 663). So `req.url` is *Express-declared*, not inherited as C6's example says.
  - Once the Express typings are pinned, `req.url` (20 rows) and `req.method` (4) become Express ids. They leave the Node TSV, and verdaccio's `framework 67/67` line changes (`docs/BASELINES.md:728`).
  - C19 credits only "Express inherited rows", so those 24 of the 65 rows can never be credited.
- **Smallest fix:**
  - Specify two pinned sets: Node-pinned, and Express-pinned treated as "deps-like" for C117 and `viaDeps`.
  - State that a redeclared Node member keeps its Node id, and that its Express row is a `bases=` row that C19 can credit.
  - Prove the Node map's pm2 and verdaccio lines byte-identical as the tracer's first check.

**F3 — MAJOR · Foundations · breaks C13, C17**
- **Evidence:**
  - Route methods are *properties* typed by `IRouterMatcher`/`IRouterHandler`, whose overloads take rest parameters `...handlers: Array<RequestHandler | RequestHandlerParams>` (core `index.d.ts:125-230, 264-265, 299`).
  - `Application.get` is `((name: string) => any) & IRouterMatcher<this>` (line 1125), and `use` is `ApplicationRequestHandler` (line 1234).
  - The handler type is a union: `RequestHandler`, `ErrorRequestHandler` or nested arrays. Which one applies is decided by arity, not by position.
  - C17's row "(method id, argument index, parameter index, type)" with an out-of-range refusal does not describe a rest argument or a union.
- **Smallest fix:**
  - Make the row "from index i onward (rest), callback arity → parameter types", for property-typed callables as well as methods.
  - Have `validate.py` check arity sets instead of a fixed index.

**F4 — MAJOR · Verifiability · contradicts C18 and the Makefile flow**
- **Evidence:**
  - C18: "on a pinned corpus a map with 0 sites exits non-zero (no Go-style skip)".
  - `JS_CORPORA := pm2 verdaccio` (`Makefile:393`). The recall loop runs over every `JS_MAPS` entry for every corpus (`Makefile:442`), and pm2 has no Express (`repository-structure.md` §6).
  - So `make regress-javascript` fails on pm2 by construction.
- **Smallest fix:** add a per-map corpus list (Express map: verdaccio and growthbook), and apply the 0-site refusal only to that list.

**F5 — MAJOR · Dependencies / Risk order · Fit table and Flow**
- **Evidence:**
  - `JS_MAPS` is a glob on `lang: javascript` (`Makefile:28`). The first commit of `maps/javascript-ext-express.yaml` therefore enters the overlay loop, which passes `--surface $(JS_SURFACE)` (`Makefile:429-431`); per §4 this gives a KeyError in `overlay_javascript.py`.
  - Once the oracle emits Express ids, `recall.py` exits 3 for the Node map (`tools/recall.py:184,237`).
  - Two-major `@types/express` in one tool `node_modules`: npm aliases do not redirect the transitive `import "express-serve-static-core"`/`"serve-static"`. This is open fact 2, unmeasured.
- **Consequence:** no slice can land the map file, the oracle ids or the surface on its own.
- **Smallest fix:** name the tracer bullet in the architecture, in this order:
  1. Two majors resolve in one tool package, each program with its exact file set (C15).
  2. The oracle emits Express ids, with the F2 split, and the Node lines stay byte-identical.
  3. The per-map recall filter.
  4. The F1 shape census.

  Only after that come the surface rows, the base-surface overlay and the generator forms.

**F6 — MINOR · Coverage · C3, C16, C17, C21**
- **Evidence:**
  - The `@types` closure (qs, send, serve-static, connect, body-parser, mime, range-parser, http-errors) is pinned (C14), but no rule says which of it is surface and which is closure-only.
  - `@types/express`'s `e.Request`/`e.Router` (an interface and a function) and core's `Request`/`Router` both map to `express.*` (C16). No merge rule covers that collision.
  - 4.x-only names "added by hand" (C21) conflict with "surface committed and drift-checked" (C17) unless they come from a committed input file.
  - Event rows (`event:data`, 2 of the 65) are not named as inherited rows.
- **Smallest fix:**
  - Fix the closure-only list, where a site of one of those packages is a `#count`, not exit 3.
  - Add a merge rule for one id that covers both an interface and a value.
  - Commit a supplement file for the 4.x-only names.
  - Name inherited event rows in C10.

## Checked clean
- **Sizing:** clean. No slices exist yet, and the gate's scope is coherent.
- **Security:** the C14–C21 adoption accounts for TEX1–TEX8 and the transferred risk C22. The F2 pinned-set split has to keep C14's "real path inside a pinned directory" membership rule.
- **Run time** (an F5 aside, not blocking):
  - growthbook has about 1,139 files in scope against verdaccio's 278 (197.8 s scan, 388 s full regress, `docs/BASELINES.md:732,758`).
  - The oracle's `--max-old-space-size=4096` and `ORACLE_SECONDS=1800` (`Makefile:259,414`) on 284k LOC are unmeasured.
  - `make check` already takes 144 min.
  - Measure the oracle heap and time in the tracer.

**Threat model:** MODELED (supplied, threat-model-1, adopted as C14–C22).

## Limitations
- The census is syntax-level: it binds by parameter name and has no type checking, and the member sets are my approximation of what will be "mapped". So the ceilings are estimates (Manual tier), not oracle sites. Their size, roughly 3× below the bar, makes the conclusion robust to that error.
- It ran over `packages/`, not `corpus.py files`, and growthbook is the scratch clone at `ddd1141`, not a pinned commit.
- Whether Opengrep typed metavariables match `Response<…>` generics, or see through cross-file aliases, is unmeasured.
- No make target was run.

**SMTC receipt:** no leg was run (`smtc file read`, `search symbol` and `inspect symbol` were all `refused`), because the packet says SMTC is UNHEALTHY and not to start its daemon. Fallback: native `sha256sum`, `sed`, `grep` and `find`, plus a read-only `node` parse with `tools/oracle/javascript/node_modules/typescript`. `proposedNext: sf-smtc-doctor health`.

Files:
- <repo>/docs/plans/express-map/02-architecture.md
- <repo>/tools/oracle/javascript/jsmap.js
- <repo>/Makefile
- <repo>/.js-deps/verdaccio/node_modules/@types/express-serve-static-core/index.d.ts
- <scratch>/scratchpad/shape.js (census script)
