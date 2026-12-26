## What problem do we have?

You approved C29, which said the map alone must find at least 90% of the uses
"in the shapes it claims to reach". At Gate 2, the red team showed that the
Gate 1 list of those shapes differed from what Gate 2 defines (red-team-3 R3-4).
Gate 2 dropped some inline handlers and added module and maker uses. C43 reopens
Gate 1 for this list only, so that check 2 and check 5 measure the shapes the
map actually reaches.

## How will we solve it?

C43 adopts Gate 2's exact list: 02-architecture.md C30, as amended by C33, C35,
C37 and C42. These are the changes to C29's list:

```diff
  claimed: the map alone must find >= 90% of these
- inline route handlers
+ route handlers written inline on an app or router the map itself reaches
+   (made by express()/express.Router()/Router(),
+   or annotated with an Express type)
- parameters annotated with an Express type
-   (direct, generic, namespace-qualified, or inside an intersection)
+ parameters annotated with any Express type (direct, generic,
+   namespace-qualified, renamed, type-only import,
+   or one member of an intersection)
+ calls chained on a claimed response (inline or annotated)
+ .route(...) on a reached app or router
+ calls or reads on the express module itself and on values made by its makers
  unclaimed: a stated limit
  a project's own alias or wrapper
+ a handler registered on an unannotated parameter
+ a destructured parameter
+ a union annotation
```

The measured cost of the shapes dropped from the claimed list (red-team-2,
red-team-3):

```text
dropped shape                          measured cost
handler on an unannotated parameter    2 verdaccio uses (search.ts:5)
route calls on other bindings          5 growthbook route calls
destructured parameter                 0 uses
```

C43 rewords Success metrics 2 and 5 and the Announcement to match. Handlers
written inline on an app or router the map itself reaches, or typed with
Express's own types, are found by the map alone. Handlers typed through a
project's own aliases, wrapped in a project's own helpers, registered on a
router passed in untyped, or written with destructured or union-typed
parameters are found with the project's overlay. Nothing else changes: the
scope, versions, labelling, both bars, checks 1, 3 and 4, and the non-goals.

## How will we confirm it is solved?

This is planned and has not run yet. Checks 2 and 5 hold both bars at 90%:
recall with the overlay over all uses, and map-alone recall over the claimed
shapes above. The recall tool measures both against the type-checking oracle.

Recommendation: approve C43. The claimed list then matches the shapes Gate 2
defines and can measure. Dropping shapes costs 2 verdaccio uses, 5 growthbook
route calls and 0 destructured uses. Those uses are still counted in the
overlay bar.

Limits:
- The costs come from the red teams' syntax censuses, not from oracle sites.
  QA checked them against those records and did not re-measure them.
- C43 states no measured cost for union annotations.
- The overlay is built from the oracle's own facts, so the overlay bar is not
  an independent measurement (D21's cost, as js-map C114).

Status: Gate 1 QA READY (`gate-1-qa.md`), with no blocking finding.
`router gate-qa verify --gate 1` returned READY. Non-blocking N-2: Success
metric 2's "calls chained on such a response" is looser than C43's "claimed
response (inline or annotated)". The cited exact list governs.

Sources: `docs/plans/express-map/01-product.md` (C29, C43, Success metrics 2
and 5, Announcement); `02-architecture.md` (C30, C33, C35, C37, C42);
`gate-1-qa.md`; `evidence/red-team-2.md` (N1, N5); `evidence/red-team-3.md`
(round-2 N1, R3-4).

Approve Gate 1, or what should change?
