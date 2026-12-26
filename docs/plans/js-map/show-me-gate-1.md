## What problem do we have?

Why you are seeing this again: you replied "approved" to round 2, but the router would not record it while Gates 2-4 were marked in progress. Setting them to pending changed the status file the review was bound to, so QA round 3 re-reviewed `01-product.md` and returned READY. The file has not changed since you last saw it (last change 6b414b8).

The 90% recall bar of C6 (2) said "map-alone recall". Slice 9's feasibility round 2 stopped on that bar: verdaccio's map-alone deciding ceiling was 81.50% (652/800) (`evidence/feasibility-2.md`). You chose a per-project overlay, following Go's precedent (D21; C106-C111 in `04-slices.md`, C112 in `02-architecture.md`). Gate 2 QA (G2Q-1) then asked which recall decides C6 (2), and your answer to Q29 became C114. Gate 1 is reopened for that one line only. Scope, non-goals and screens are unchanged since commit 1406912.

## How will we solve it?

What you get afterwards, in product terms:

```text
point the tools at a Node codebase  -> in seconds, the labelled map (map scan
                                       only; unchanged approved text)
read the recall on a pinned project -> two figures: the map with its overlay
                                       (decides the 90% bar) and the map alone
                                       (always shown beside it)
read the security-linter floor      -> still reported (C9)
```

The overlay is not part of the in-seconds result. It is built for each project from the type checker's facts, so the checker has to run on that project first (QA note N1). The Announcement mentions it only in the recall sentence, as the way the 90% is measured.

The whole change to `01-product.md` since 1406912, Success metric 2:

```diff
- the map alone finds at least 90% of the uses of mapped names that a
- type-checking oracle finds (C8), measured by the recall tool.
+ the map with its per-project overlay finds at least 90% of the uses of
+ mapped names that a type-checking oracle finds (C8, C114), measured by the
+ recall tool. The overlay is a set of extra matching rules built for that
+ one project from the type checker's own findings about which names in each
+ file hold Node objects; [...] recall with the overlay is not an
+ independent measurement. The share the map alone finds is therefore always
+ reported beside it.
```

The same decision shows up in three more places: a new row **C114**, C6 now ending "(2) amended by C114", and the Announcement. The Announcement now says the map, "with an overlay built for each project from the type checker's facts", finds at least 90%, and "the share the map finds on its own is shown beside it".

## How will we confirm it is solved?

Planned:

```text
each pinned Node project -> map + overlay finds >= 90% of -> recall tool
                            the oracle's uses of mapped names;
                            map alone reported beside it
```

Checks 1, 3 and 4 of C6 are unchanged.

Recommendation: approve. C114, C6 (2) and Success metric 2 agree. The Announcement ties the 90% to the overlay, shows the map's own share beside it, and keeps "in seconds" for the map scan. The 90% bar stays.

Limits: recall with the overlay is not independent of the type-checking oracle, because the overlay is built from that checker's facts. That is D21's cost, accepted in C106 and C109. The map-alone figure is the map's own measurement. The overlay needs the type checker to run on the project first. Q29 is recorded only in the C114 row.

Status: Gate 1 QA round 3 is READY, with no blocking findings. `router gate-qa verify --gate 1` returned READY. After approval: QA and re-approval for Gates 2, 3 and 4 in order, then slice 9's proof line, then slices 10-13.

Sources: `docs/plans/js-map/01-product.md` (C6, C114, Success metric 2, Announcement; `git diff 1406912`); `gate-1-qa.md` round 3 (N1); `gate-2-qa.md` G2Q-1; `evidence/feasibility-2.md`; `04-slices.md` C106, C109; `02-architecture.md` C112; `docs/DECISIONS.md` D21.

Approve Gate 1 — Product (amended by C114)? Reply "approve", or state what should change.
