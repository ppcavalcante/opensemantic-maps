# Gate 1 QA
## Verdict
READY
## Questions and findings
None blocking. G1R-4 and G1R-5 from the previous round are resolved; note N-1 is addressed.
- G1R-4 resolved: Announcement now reads "Handlers written inline on an app or router the map itself reaches, or typed with Express's own types, are found by the map alone", and names as overlay-only: project aliases, project wrappers, "a router passed in untyped", destructured and union-typed parameters. This matches C43's unclaimed list and 02-architecture.md C33 (`untyped-receiver`, verdaccio `search.ts:5`) and C42.
- G1R-5 resolved: Success metric 2 says "calls and reads on the `express` module and on the apps and routers it makes" (C43; 02-architecture.md C35 "a call or read", "a member used on a value") and cites the exact list "02-architecture.md C30 as amended by C33, C35, C37 and C42 (C43)".
- N-1 addressed: C43 now names "a call chained on a claimed response (inline or annotated)" (C30/C33 chain heads inline-route, typed, intersection) and "`.route(…)` on a reached app or router" (C33).
- Non-blocking note N-2: Success metric 2's "calls chained on such a response" is looser than C43's "claimed response (inline or annotated)"; the cited exact list governs, so no revision is required.

## Checked dimensions
- Subject completeness, readable paths, freshness: 01-product.md read in full, committed at 6f381a9 with no working-tree diff. Pass.
- Clarification inventory: C1-C10, C29, C43 each carry ID, class, status, owning and target Gate, value and decision source. No row is open. C3, C5, C6, C7, C10 are deferred to Gate 2 under their IDs, and 02-architecture.md resolves them under the same IDs. 02-architecture.md imports C29 and C43. Pass.
- Gate 1 technical choices as Gate 2 deferrals under their original IDs: pass.
- Gate 1 problem, outcome, non-goals, product language: Problem, five Success metrics, Non-goals and Announcement are clear. Shapes are described by how code is written. Costs are counts of uses. Pass.
- C43 vs C29: C29 (2) records "the shape list amended by C43". Both bars, the reported total, the alias/wrapper limit and the overlay-independence caveat are unchanged. Pass.
- C43 vs C4 and C9: C4 (2) and C9 are "amended by C29", and Success metric 5 cites C9, C10, C29, C43. The lint floor is still reported, not deciding, as in C4 (2) and metric 2. Pass.
- C43 vs Success metrics 2 and 5: claimed and unclaimed shapes match (G1R-5 resolved; N-2 non-blocking). Pass.
- C43 vs Non-goals: no middleware package, other framework or pre-4 version enters through the shapes. Pass.
- C43 vs Announcement: matches (G1R-4 resolved). Pass.
- C43 vs 02-architecture.md C30/C33/C35/C37/C42 (all matched):
  - Inline-route needs a claimed receiver (C33): makers `express()`, `express.Router()` and a named `Router()` (C42), or a receiver typed `Router`/`Express`/`Application`/`IRouter` (C33).
  - Typed covers any Express type (C35), written direct, generic, namespace-qualified, renamed, as an `import type` or as one member of an intersection (C30).
  - Chain is on any claimed head (C33), and `.route(…)` is on claimed receivers (C33).
  - Module and maker shapes match C35 and C42.
  - Unclaimed: unannotated-parameter receiver (C33), destructured and union (C30), alias and wrapper (C30).
  - C37 (guard on both modules, checker-decided inline-route, "Express-reachable") is a Gate 2 mechanism the C43 reference carries.
- Numbers (all match):
  - C43's measured costs:
    - 2 verdaccio uses at `search.ts:5` (red-team-2.md line 27);
    - 5 growthbook route calls on other bindings (red-team-3.md line 39);
    - 0 destructured uses (red-team-2.md line 53).
  - C29's ceilings 37.0%, 54.2% and 32.3%, and its alias/wrapper shares 58.7%, 38.5% and 67.7%, are in probe-1.md lines 16-18 and 175-176.
  - Problem's 99 of 497 and 65, and C4's 57 of 65, are in js-map slice-25.md lines 65 and 70.
- Red Team: Gate 1 records "sf-red-team: not triggered — Gate 1 has no plan to challenge". The reopening comes from Gate 2 Red Team rounds 2 and 3 (red-team-3.md R3-4), resolved there as C33-C42 and C43. Pass.
- Gate 2, 3 and 4 stage-specific dimensions: not applicable.

## Limitations
- The dispatching agent reported SMTC UNHEALTHY, so only native read and grep were used. No source code is relied on: all evidence is plan and evidence text.
- 02-architecture.md was compared only on rows C3, C5, C6, C7, C10, C29, C30, C33, C35, C37, C42 and C43.
- Cost numbers are checked against the red-team and probe records, not re-measured on the corpora (those records are Manual tier).
- The user answers cited as "Gate 2 grilling Q16/Q17" are taken from the rows' decision sources.
- Evidence tracked: 01-product.md, 02-architecture.md, evidence/red-team-2.md, evidence/red-team-3.md, evidence/probe-1.md, js-map/evidence/slice-25.md.
