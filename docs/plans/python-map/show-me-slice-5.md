# Slice 5 done: feasibility verdict STOP, and the decision it hands back

## Delivered

Slice 5 asked one question before any Go-visible change: can pattern rules plausibly reach 90% recall on pip and borg? Under the approved rule (C53) the answer is **STOP**: 69.7% on pip and 69.2% on borg, where 90% is needed on each. Per C52 the plan halts here and the decision comes back to you at Gate 1.

**What STOP means, in plain terms.** C53(2) fixed a worst-case stand-in for "what the map must find": every stdlib method, attribute and property, including `str.split` and `dict.get`, plus every module-level item. The product bar you approved (01-product.md:17) counts only uses of **mapped** items, and `tools/recall.py` (L90-110) scores only map entries. Go's map excludes the equivalents: `strings.*`, `bytes.*` and `slices.*` (go.yaml:1551, :1234, :1545). So STOP does not show that the product bar is out of reach. It does not show that the bar is reachable either. No map exists yet, so the bar itself cannot be measured at this point.

What decides the figure is `builtins` members (`str`, `list`, `dict`, `set`, `bytes` methods): 32% of pip's id rows and 28% of borg's. Most sit on plain local variables (`local-other`), which only the opt-in `import` shape can reach, and only when the file imports a guard module: pip 90 of 1,333 rows, borg 96 of 1,549.

| Figure (recall forms) | pip | borg |
|---|---:|---:|
| ctor+typed, oracle as committed | 64.6% | 65.6% |
| **+import, oracle as committed (the verdict figure)** | **69.7%** | **69.2%** |
| +import, f-string phantom rows removed (what the oracle fix, A1, gives) | 82.8% | 85.8% |
| upper bound with builtins members and builtins module-level items removed (sensitivity (a)) | 92.4% | 92.6% |
| security-heuristic member rows only | 77.3% | 86.2% |

The builtins-free bound clears 90%, but only because module-level rows carry it. For security-relevant *members* the ceiling is 77.3% on pip, and the largest shortfall there is `logging.Logger`: 91 rows, mostly `self.debug/info/warning/error` on pip's own `Logger` subclass, in files that do not import `logging`.

The slice produced evidence only. No product file changed, no signature changed, and Go output is untouched (C52).

```diff
+docs/plans/python-map/evidence/feasibility.py       throwaway script, run with .venv-oracle;
                                                    exits 1 on the two decoy lines by design
+docs/plans/python-map/evidence/feasibility-probes/  T7 fixtures (t7/), t7-rules.yaml,
                                                    import-names-1.yaml, import-names-2.yaml,
                                                    builtins-names-1.yaml
+docs/plans/python-map/evidence/feasibility-1.md     the full report: verdict, sensitivity,
                                                    oracle defect, ways forward
+docs/plans/python-map/evidence/slice-5.md           summary, verdict table, witness, red-team rounds
```

**Found along the way. These stand whatever you decide:**
1. **Oracle defect, in committed `tools/oracle/python/oracle.py`.** mypy desugars every f-string into `"".join(...)` and `"{}".format(...)`, and the oracle reports both as stdlib sites. That gives 875 phantom rows in pip (461 `str.format`, 414 `str.join`) and 1,135 in borg. The main agent reproduced it independently: a two-line f-string fixture emits `builtins.str.format call` and `builtins.str.join call`. It must be fixed, with a regression fixture, under every option, because every recall figure divides by these rows. Slice 4's site-row counts (5,718 / 6,411) came from the same committed oracle, so they carry these rows too.
2. **The `open()` decoy fails.** The approved bare-builtin shape `open(...)` also fires on a local `def open` (D1), on its `.read()` chain (D2), and after `from mymod import open` (D4). A variant with two `pattern-not-inside` clauses excludes both decoys and keeps the real call (D3, D5, X3b). Slice 7 inherits the fix.
3. **The `typed` shape reaches fewer annotations than assumed.** `type: builtins.str` misses `s: str`, which only the short name `str` matches (B1 vs B2). `list[str]`, `X | None`, `Optional[...]` and string annotations match under neither name (B3, B3b, B6-B9).
4. **C48 on real code.** 116 of 155 probed names clear, but 105 of them only because they have fewer than 10 points. The frequent builtins names fail: `get`, `join`, `append`.

## Proof

| Promise | Executed witness | Observed |
|---|---|---|
| Both ceilings per corpus | `.venv-oracle/bin/python docs/plans/python-map/evidence/feasibility.py` (about 9 s from cache, 84 s with `--fresh`), rerun by the main agent after each revision | `pip ctor+typed=64.6% +import=69.7%`, `borg ctor+typed=65.6% +import=69.2%` |
| Verdict by C53(3) | same run | `Verdict: STOP`. The straight and phantom-removed figures also give STOP |
| Every T7 line recorded on the engine | same run, `feasibility-probes/t7-rules.yaml` | every required line matches its approved shape; D1 and D2 fail as documented (finding 2) |
| C48 precision per probed name | 156 name-plus-guard rules over pip's and borg's `.files` | 116 of 155 names clear; only 11 names with at least 10 points pass |
| Script self-checks | hand-computed 6-row example; `guarded` column recomputed from the surface | red under a mutation (`expected (2, 3, 6), got (2, 4, 6)`); 0 mismatches over 2,921 pip and 2,647 borg member rows |

```
pip ctor+typed=64.6% +import=69.7%
borg ctor+typed=65.6% +import=69.2%
Verdict: STOP
elapsed 9s; self-check failures: 2
  failed: T7 D1-decoy-open: expected NO-MATCH, got MATCH
  failed: T7 D2-decoy-open-read: expected NO-MATCH, got MATCH
```

The red-team reviewed the slice twice, and both rounds returned NEEDS REVISION.
- **Round 1:** STOP held under every correction the reviewer could build. The report had to say that C53(2) is stricter than the product bar, filter through the approved `forms_for`, make sensitivity (a) consistent, and treat the f-string rows as a ground-truth defect. All of this was fixed, and every figure reproduces the reviewer's recomputation. The one exception is 23 annotated misses against the reviewer's 22, and the reviewer confirmed 23.
- **Round 2:** three wording errors and four "Ways forward" points were left. The main agent applied the reviewer's supplied text verbatim, as a doc-only change.

Evidence limits: every ceiling is an **upper bound**. Module-level reach is assumed per spelling, not measured per id. Receiver forms count as reached without checking per-id rule reach (B5). The headline counts annotated rows that the `typed` shape misses as reached; counted as misses, the phantom-removed figure is pip 77.0%, borg 85.1%. The T7 oracle run is linux only.

## Limits

- The verdict applies to C53(2)'s worst-case entry set, **not** to the product bar.
- The f-string filter used in the meantime cannot remove 6 pip and 20 borg rows, where an f-string shares a line with a real `.join` or `.format`.
- The `open` shadow fix does not cover a `def open` placed after its use, `open = ...`, or `import x as open`.
- A string-literal receiver shape cannot tell a `str` receiver from a `bytes` one (B11): 17 borg `bytes.join` rows would match a `str.join` rule.
- A builtins value bound from a method constructor carries C44's module guard, so `data = fh.read(); data.split(",")` is missed when the file does not import `io` (B5).

## Next

The decision is yours (C52). Slices 6-18 stay on hold until it is made. These are the options from `feasibility-1.md` § Ways forward, each with the red-team's soundness judgement:

| Option | What it does | Figure it faces | Red-team judgement | What it must prove |
|---|---|---|---|---|
| **A1** fix the oracle | Remove the f-string phantom sites, with a regression fixture | 69.7% / 69.2% -> 82.8% / 85.8%, still STOP under C53(2) | sound and required | a two-line f-string emits no `builtins.str.join` and no `builtins.str.format` |
| **A2** measure the mapped set | Replace C53(2)'s worst case with the set the map will actually contain, under a rule fixed before measuring | builtins-free upper bound 92.4% / 92.6%; security members 77.3% / 86.2% | sound only under its points 1-5 (below) | recall measured on the engine per entry, member-only recall reported next to the total |
| **B** new shapes | A string-literal receiver shape (`"...".join(...)`) and a short-name `typed` (`type: str`) | alone 86.2% / 88.8%, still STOP | the literal and short-name form is useful only together with A2; the unguarded-name variant is unsound | precision of each new shape measured on the engine on both corpora (C48 does not cover them), including `str`/`bytes` |
| **C** lower the bar | A Gate 1 change to the 90% figure | any bar at or below 69% passes today | sound only as your explicit decision, with the number fixed before remeasuring; highest goalpost risk; breaks comparability with Go's 93.9-100% | - |
| **D** park Python | Stop after slice 4 and keep Go as the only language | - | sound and safe, but premature: the STOP applies to the worst case, not the product bar | slices 1-4 stay committed and reusable; A1 is still needed before any future Python recall figure is trusted |

A2 is a measurement, not a moved goalpost, only if it shows all five points:
1. The entry-set rule is fixed first, written from `schema/roles.yaml`, and approved before it is run on pip or borg. It cites the Go precedent (`strings.*`, `bytes.*`, `slices.*` excluded; `fmt.Sprintf` mapped as propagator/format, go.yaml:423, so real `str.format` uses probably stay mapped). It applies alike to member items and module-level items.
2. It uses the fixed oracle (A1) with recall.py's `forms_for`, and reports each corpus on its own.
3. Recall is measured on the engine per entry. The ids pip and borg use (1,092 distinct, 446 of them members) are classified without looking at their receiver forms and committed before any figure is computed. Generated rules (slice 7) need a Gate 4 change first, because C52 starts slice 6 only after GO.
4. Every `via: import` entry meets C48 on real code.
5. What the entry set leaves out is reported (its oracle rows and their share of each corpus), with member-only recall next to the total. The `open` decoy and annotation-spelling defects are fixed.

**The goalpost risk (A2, B, C).** Now that these figures are known, some entry set, shape set or bar can always be chosen to clear 90%. A2 guards against this by fixing its rule before measuring and reporting what it excludes. B guards against it only through engine-measured precision. C is the only option that changes the product statement itself.

## Recommendation

**A1 + A2, with B's literal and short-name shapes only where A2 keeps builtins mapped:**
1. Fix the oracle f-string defect, with a regression fixture.
2. Fix the entry-set rule **before** measuring. Cite the Go precedent (`strings`/`bytes`/`slices` excluded; `fmt.Sprintf` mapped as propagator/format) and apply the rule alike to members and module-level items.
3. Classify the 1,092 distinct ids pip and borg use (446 members) without looking at their receiver forms, and commit that. This is about 6% of the ~17,700-item classification (C50), done earlier.
4. Re-run feasibility on that mapped set with throwaway rules, and report member-only recall next to the total. GO only at 90% or more on both corpora.

This changes C53 and the slice order: a Gate 4 revision, which goes through Gate QA and your approval. It does not change the Gate 1 product bar. The reason: A2 measures the bar you actually approved, and it guards against the goalpost risk by fixing the rule first and reporting what is left out.

Slice 5 is complete with verdict STOP, recorded by router complete-slice, and committed as `3c1ff2b` on `python-map` (pushed). Per C52 the plan halts here, and you decide at Gate 1 before any Go-visible change. Slices 1-5 are done; slices 6-18 are on hold.

Sources: evidence/slice-5.md (verdict table, standing findings 1-4, witness, red-team rounds 1-2, ways forward); evidence/feasibility-1.md ("Read this first", headline, Steps 1-5, "The oracle defect", "Sensitivity" (a), (b), (d), "Ways forward" with soundness judgements, Limitations); 01-product.md:17 (the product bar); 04-slices.md (C50, C52, C53, Slice 5 row and interfaces); 00-status.md (slice 5 proof line, hard-stop note); show-me-slice-4.md (format, slice 4 site-row counts).

After the STOP, how should Python proceed: A1+A2 (fix the oracle, fix the entry-set rule first, classify the 1,092 ids pip and borg use, then re-measure on that mapped set), B, C, D, or what should change?
