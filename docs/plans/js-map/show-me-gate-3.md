## What problem do we have?

Slice 11's diagnostic projection returned BLOCKED (evidence/slice-11.md). verdaccio's projected overlay precision is 93.24% (400/429), under C109's 95.0% bar. 21 of its 29 uncredited results are Express `req.url` (x12), `req.method` (x4) and `res.headersSent` (x5). `@types/express-serve-static-core/index.d.ts` declares `method` (:650), `url` (:662) and `headersSent` (:932) again in its own interfaces. The oracle resolves the use to that declaration, which is no Node symbol, so it prints no site. The overlay's `http.IncomingMessage.url` result then has nothing to be credited to.

## How will we solve it?

C117, your answer to Gate 4 grilling Q32 (b). Only `jsmap.js oracle` changes (`git diff 0927149 -- 03-program-design.md`):

```diff
 tools/oracle/javascript/jsmap.js   oracle
   #framework\t<id>\t<file>\t<line> per C38 site (C42)
+    including a use of a `--deps` interface member that a Node base type also declares (C117)
+      site under the Node member's id; owner found on the receiver's base chain (C63's order, nearest first)
+      C24 membership decided on that Node member's own declaration, in the pinned typings
+    no site: class member with a body | `declare class` member | type-literal member
+             | member with more than one declaration | corpus-declared member
```

| Behavior | Test | Guards |
|---|---|---|
| `req.url`, `req.method` on a `--deps` interface -> `http.IncomingMessage.url read`, `.method read`, each with `#framework` | T90e | core |
| `Srv.listen` (body), `Srv2.listen` (`declare class`), `l.url` (type literal), `w.url` (two declarations), `m.url` (corpus) -> no site | T90e | boundary, security |

Security: sites still need a declaration in the pinned typings (C24, on the Node member); sf-red-team not triggered, no new trust boundary. DRY: the change reuses the C38/C42 `#framework` contract and the line format is unchanged; sf-impact not triggered.

## How will we confirm it is solved?

Planned, not yet run (C118, Gate 4):
- T90e red first, then green -> `make js-test`
- oracle rerun on both corpora -> no round 2 line lost; deciding sites stay pm2 2438 and verdaccio 800 -> slice 11 witness (5)
- projection rerun -> BLOCKED rule (C111 (8)(f)) unchanged

Recommendation: approve. These are framework sites, so they stay out of the deciding denominator (C99 (4)). C109's precision credit now has a site to match the overlay's results against.
Limits:
- Without the 21, verdaccio's precision would be 400/408 = 98.04% (slice-11.md). That is arithmetic, not a run.
- The other 8 verdaccio results (5 same-line surplus, 3 id disagreements) are not addressed by C117.
- QA N2 (non-blocking): T90e's `l.url` case (`http.IncomingMessage & { url: string }`) has two declarations, so it also meets the multiple-declaration exclusion and does not test the type-literal check alone. Harmless: every reachable type-literal case meets a Node owner only through such an intersection.
- QA read natively (SMTC UNHEALTHY); `jsmap.js` site emission was not read; no tests, scans or oracle runs. C117's sites enter recall's framework share (C38); their effect on slice 13 is not measured.
- render: not inspected.

sf-gate-qa READY on round 3 (gate-3-qa.md); `router gate-qa verify --gate 3` returned READY. Gate 4 is pending and gets its own update (C118) after this one.
Sources: 03-program-design.md (C117, oracle Returns/Effects/Checks, C24 invariant, Repository evidence); 04-slices.md T90e, C118; evidence/slice-11.md Projection, "Every uncredited result"; gate-3-qa.md
Approve Gate 3, or what should change?
