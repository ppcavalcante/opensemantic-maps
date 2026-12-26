## What problem do we have?

Feasibility round 2 stopped the plan before classification. verdaccio's map-alone deciding ceiling was 81.50% (652/800), under the 90.0% bar; pm2's was 96.55% (evidence/feasibility-2.md). Most of verdaccio's 148 misses are a receiver with no producer in the file (class A, 71, e.g. `this.context.stderr.write(`) or a pair dropped by the 80% rule (class D, 40). You chose the per-project overlay (C106-C110), and C114 made recall with the overlay decide C6 (2). Gate 2 must say which modules carry it.

## How will we solve it?

C112 adds the overlay, D21's design at JavaScript's module scope. C3-C39 are unchanged since the last approval.

```text
receiver/callable facts (C107, C108) -> `oracle` prints per-file `#fact` lines
overlay rules (D21)                  -> build/overlay_javascript.py (new)
feasibility round 3 (C109, C111)     -> overlay over every non-built-in id
C6 (2) recall (C114)                 -> recall.py: map alone (--map-only)
                                        and with the overlay (deciding)
overlay scope (C111 (7)(c), (f))     -> feed.py drops and counts records
                                        outside `overlay_file`
```

```diff
 tools/oracle/javascript/     # surface, runtime, oracle, anchors
+                             #   oracle also prints per-file `#fact` lines
+build/overlay_javascript.py  # one rule per (file, entry), scoped to that file;
+                             #   `overlay: true`, `overlay_file`; refuses
+                             #   hostile fact text and paths (threat-model-4)
 build/overlay.py             # Go's overlay, unchanged
 tools/feed.py                # + drops and counts out-of-file overlay records
 tools/recall.py              # + two recall lines; refuses an overlay built
                              #   from another oracle TSV
 scan-results/                # + overlay rules, per target, never committed
```

```text
make regress (per corpus; oracle and builder run fresh in one recipe)
  oracle                      -> oracle TSV with `#fact` lines
  build/overlay_javascript.py -> the corpus's overlay (the map's entries)
  tools/scan.sh               -> `rules/javascript` + overlay -> feed.py
  recall.py                   -> map alone | with the overlay
  floor (C9); compose source-sink
```

The decisions you are approving: **C112** amends C20/C37 for round 3 (via C109) and C38's recall line (two ways), and records C111 (1)'s amendment of C98: the overlay may reach a receiver with no producer in the file. **Failures:** the builder exits 2 with nothing written on a fact name that fails the chain predicate, a path holding a glob character or outside the root, a fact whose file has no `#file` line, or a root-level exclude naming part of the root's absolute path. An empty overlay exits non-zero. `recall.py` exits 2 on an overlay from another oracle TSV. Out-of-scope overlay results are dropped and counted, never credited.

## How will we confirm it is solved?

All planned; round 3 has not run.

```text
round 3, pm2 + verdaccio -> deciding ceiling with overlay >= 90.0%,  -> GO/STOP
                            overlay precision >= 95.0% (non-built-in
                            ids), 0 outside-surface ids, 0 shape defects
round 3 map-alone lines  -> equal round 2's                          -> diff
make regress (JS)        -> recall with overlay decides C6 (2), -> recall.py
                            map alone printed beside it
Go/Python/Java           -> byte-identical, same numbers             -> drift
```

Recommendation: approve. red-team-5 projects verdaccio at about 95.1% with the overlay (pessimistic about 92.0%), by arithmetic on round 2's sites, not measured. threat-model-4 is MODELED and red-team-5 approved in round 2.

Limits:
- Recall with the overlay is not independent of the oracle (D21's cost; TJS27 accepted in C106 and C109). Map-alone recall stays printed.
- A name used with two Node subclasses in one file intersects to the farther owner (red-team-5 round 2, recorded limit).
- G2N-2: C112's decision-source column omits C114, cited inline only.
- G2N-3: C111 (7)(e) makes regress `source-sink` map records only, `+overlay` printed separately; Flow step 5 and the compose Fit row do not say so, and `tools/compose.py` has no `origin` handling today. Slice 13 must add it.
- G2N-4: C9's "the oracle recall alone decides C6 (2)" could be misread as map alone after C114.
- Evidence is manual tier.

Status: Gate 2 QA is READY (G2Q-1, G2R-1 to G2R-4 and G2N-1 closed); `router gate-qa verify --gate 2` returned READY. After approval: Gate 3 then Gate 4 QA and re-approval, slice 9's proof line, then slices 10-13.

Sources: `02-architecture.md` (C112, Program behavior, Fit, Data, Flow 2 and 5; `git diff 13c6cea`); `gate-2-qa.md`; `evidence/` feasibility-2, threat-model-4, red-team-5.

Approve Gate 2 — Architecture (amended by C112)? Reply "approve", or state what should change.
