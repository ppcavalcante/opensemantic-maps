## What problem do we have?

Express's request, response, routers and handlers are outside the Node surface.
On verdaccio the map alone misses 99 of 497 Node uses, and 65 of those misses
are Express handlers' `req` and `res` (js-map slice-25.md). Gate 1 asks for an
Express map that decides every Express 4.x and 5.x name and holds two 90% bars
(+overlay; map alone on the claimed shapes) on two corpora and on the 65 rows.

## How will we solve it?

Your decisions: own map with the Node surface as base, 17,120 Node ids
unchanged (C11). Surface read from `@types/express` 4.17.25/5.0.6 and core
4.19.9/5.1.3 (C3). Credit across maps along `bases=` (C10). One oracle run
(C6). Cross-check binds handler parameters (C7). Corpora: verdaccio
(Express 5) and growthbook `packages/back-end` (Express 4) (C5). Handler shapes
from the typings' callback rows (C13). Typings publishers trusted (C22). Widen
to typed annotations and measure first (C23).

```text
check 1 every name decided  -> coverage/javascript-ext-express-api-surface.txt
                               + maps/javascript-ext-express.yaml
handlers/sources labelled   -> build/lang/javascript.py -> rules/javascript-ext-express/
checks 2, 5 recall          -> jsmap.js oracle + tools/recall.py + build/overlay_javascript.py
check 4 cross-check         -> crosscheck-javascript.py (or an Express copy)
growthbook corpus           -> corpus.yaml, deps/growthbook.lock, paths/growthbook.json

tools/oracle/javascript/
  jsmap.js           # Express surface mode; second pinned set; shape tag per site
  package.json+lock  # both typing closures as npm aliases (C34, C40)
build/
  surface_javascript.py  # merge 4.x + 5.x (or a sibling)
  common.py          # vkey for express4/express5
  lang/javascript.py # BASE_SURFACE = Node; handler, typed, chain forms
  validate.py        # bases= across surfaces, callback rows, disjoint surfaces
Makefile             # JS_RULES adds the Express rules; GO_RULES excludes them
```

What the reviews forced:
- Two pinned sets: Express declarations count as dependencies in the walks
  that decide Node ids, so `req.url`, `req.headers`, `res.end` keep their
  Node ids; `ownerChain` lists Express owners so the Express overlay can
  select (C24, C34, C39).
- Claimed shapes `inline-route`, `typed`, `chain`, `module`, `maker`, tagged
  by the checker, with forms for each, incl. `Router`-typed and maker-bound
  receivers (C30, C31, C33, C35, C37).
- Per-map corpus lists: Node map pm2, verdaccio, growthbook; Express map
  verdaccio, growthbook (C26). Counts `sites N, inherited K, other-map M,
  outside 0` with N − K + M = total (C41).
- Fixed 5.x and 4.x closures (`@types/send` 1.2.1 / 0.17.6) (C34, C40);
  threat model TEX1–TEX8 adopted as C14–C21.
- Tracer order (C27): (1) both majors resolve, exact file sets; (2) Express
  ids with the Node pm2/verdaccio lines byte-identical; (3) per-map filter;
  (4) oracle heap and time on growthbook; (5) feasibility report to you
  before classification: claimed-shape share, probe-map score, overlay
  counts, the 8 missed lines and their cause (C33, C38, C39).

## How will we confirm it is solved?

Planned, nothing run yet:
```text
Node map pm2/verdaccio lines -> byte-identical to slice 25 -> tracer step 2
feasibility                  -> reported before classifying  -> tracer step 5
coverage                     -> 0 unreviewed                 -> coverage report
verdaccio, growthbook        -> +overlay >= 90%, claimed map-alone >= 90%,
                                N - K + M = total            -> recall.py
the 65 rows                  -> same two bars (>= 59 overlay) -> C9 line
cross-check                  -> 0 unclassifiable names       -> bound/unread/ambiguous/absent
Go, Python, Java, Node       -> unchanged                    -> make check drift
```

Recommendation: approve. Every review finding is a C-row, QA is READY, and
step 5 measures the bar before any classification is spent.
Limits:
- Map-alone ceilings (probe-1, syntax census): 37.0% growthbook, 54.2%
  verdaccio, 32.3% of the 65 rows; project aliases and wrappers hold the rest.
- The overlay starts at 57/65 (87.7%); 59 are needed, so the Express map must
  close 2 of the 8 left (`http.IncomingMessage.url` 4,
  `http.ServerResponse.end` 4) (C32, C38).
- The Node map's lines must stay byte-identical to slice 25.
- growthbook is 284k LOC, about pm2 and verdaccio together; time is unmeasured.
- The overlay is not independent of the oracle (D21).

Status: Gate 2 QA READY (round 4, `gate-2-qa.md`). Carried to Gate 3: N1 name
the site emitters and other walks; N2 growthbook's commit not yet pinned
(census on `ddd1141`); N3 research-1 Q5 lacks body-parser's `connect: *`;
N4 Constraints should repeat C14's amendment of js-map C24/C39.

Sources: `02-architecture.md` (C3, C5–C7, C10–C43, Fit, Flow, Constraints);
`01-product.md` (C29, C43); `gate-2-qa.md`; `evidence/probe-1.md`,
`red-team-1.md`, `red-team-2.md`, `red-team-3.md`, `threat-model-1.md`,
`research-1.md`, `corpus-candidates.md`, `repository-structure.md`.

Approve Gate 2, or what should change?
