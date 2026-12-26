## Delivered

Slice 4 measured whether pattern rules can reach the JDK sites the oracle finds on remoting and Stapler. The answer is **GO**: the admitted per-site ceiling without annotation uses is remoting **95.55%** (4809/5033) and stapler **92.91%** (2949/3174), with `oracle ids outside the surface: 0` on both. New CLI surface: `feasibility.py`, with a `--per-site` mode. No existing signature changed, and `rules/`, `maps/`, `coverage/` and the Go and Python tests did not move. Diff from e3a681e to 4ecdfd0:

```text
docs/plans/java-map/evidence/feasibility.py   new: T43; shares, matched classes, ceiling, outside-surface ids;
                                              --per-site: Surface, Generator, per_site, (id, family) admission at >= 80%
tests/java/oracle/shapes/                     new: one <class>.java + hand-written <class>.yaml per class (22),
                                              probes c14-nested-names, c22-unicode-escape, c44-enclosing-context, base/
tools/oracle/java/JavaMap.java                changed: 4 class splits, 2 class-literal fixes
tests/tools/test_java_feasibility.py          new: 10 T43 cases (4 per-site cases run the pinned engine)
tests/tools/test_java_map.py                  changed: test_T14_each_shape_fixture_line_gets_its_marked_class
tests/java/oracle/basic/expected.shapes       changed: #shapes line only (22 classes; 30 rows unchanged)
docs/ENGINE-NOTES.md                          changed: ## 9b. Java pattern shapes, measured
```

The vocabulary grew from 18 to 22 shape classes: `untyped-chain-call`, `foreign-field-receiver`, `project-super-member` and `typevar-receiver-call`. Each holds the sites of one gap in how the engine types a receiver (§9b). With the original 18, the matched-class ceiling was STOP: 45.26% on remoting and 59.32% on stapler.

What decides GO changed twice, both times by your rulings. C64 (Q20) replaced C54's matched-class ceiling with the realistic per-site ceiling without annotation uses. C65 (Q21) then admits a generated (id, form) pair only when at least 80% of its engine results land on a site of the same id.

## Proof

```text
promise                       -> witness                         -> observed
tests under C60               -> (1) make java-test              -> exit=0; 2 OK lines; 10 test_T43_ rows ok
with-jars oracle reruns       -> (2) remoting / stapler          -> exit 0; #jdk 1; error-file 0; call 4,449 / 2,969
matched-class ceiling (C54)   -> (2) feasibility.py              -> exit 0; remoting 93.48% (92.49% w/o annotation),
                                                                    stapler 91.22% (85.26%); outside surface 0 / 0
admitted ceiling (C64, C65)   -> (2) feasibility.py --per-site   -> exit 0; w/o annotation remoting 95.55%,
                                                                    stapler 92.91%; unfiltered 96.05% / 93.79%
ENGINE-NOTES section          -> (3) grep -c '^## 9b\.'          -> 1
CI contract                   -> make check                      -> exit=0; 245 tests OK (skipped=113); failed=0
```

The other numbers, so nothing is hidden. Read literally, C64 gives stapler 85.63% per site. Counting a result only on its start line gives stapler 89.51%. That reading is wrong, because the oracle records a chained call on its `.m` line (`JavaMap.java:737`, `nameLine`). 477 of stapler's 630 admitted pairs have fewer than 5 results, and they credit 817 sites. Judged by their form family's precision instead, the ceilings are 93.10% (stapler) and 95.71% (remoting). Stapler's margin is 92 sites, 2.91 points.

The reviews took three rounds. Code review returned FIX FIRST, FIX FIRST, then **SHIP**; every scoring mutant is killed. Red team returned NEEDS REVISION, NEEDS REVISION, then **SOUND**: the numbers reproduce exactly, and four inflation checks move nothing. QA: **VERIFIED**.

## Limits

- **Small-sample pairs.** Carried to slice 5: the generator's C65 emission gate judges a pair with fewer than 5 results by its family's precision on that corpus.
- **Member lookup.** The name-based declaration check hides inherited overloads (`ByteBuffer.position(int)` hides `Buffer.position()`) and costs 63 remoting sites. T25 in slice 5 owns the real lookup rule.
- **Three untested code paths:** pooling one id across class runs, the `Object` final-method restriction, and a warning count above 0. Each is correct as written.
- **The engine is blind behind `\u` escapes (C22).** It matches none of the four escaped probe lines. Neither corpus has such a site, and the oracle counts each one in `#count unicode-escape`.
- **Precision** is measured only over ids that have oracle sites. Id assignment by the generator is untested until T25.
- **Open for you before slice 5, from slice 1:** (a) a collapsed overload that mixes static and instance is marked `static`; (b) 16 ids have gaps that `added=`/`removed=` cannot express; (c) a field and a method with the same name share one row (17 pairs).

## Next

Slice 5: a seed Java map with one mapped entry per kind validates and generates rules with the measured shapes. Those rules pass their fixtures, and Go and Python stay unchanged. Its witness is `make java-test` (T23–T25), `make generate` and `make check` with `failed=0`, and an empty regress diff (T26, C59). Its review is code-review.

## Recommendation

Continue to slice 5. Both deciding ceilings clear 90.0%, both outside-surface counts are 0, and all three reviews passed. First decide (a)–(c), and whether the C65 small-pair rule and the 2.91-point stapler margin are acceptable.

Slice 4 is complete. The completion commit is 4ecdfd0 and the proof-line commit is 7975888, both pushed (base e3a681e).

Sources: evidence/slice-4.md (Engineering revisions 1–3, Direct witness, Reviews and verdicts, Limits carried forward); evidence/feasibility-1.md; evidence/tdd-slice-4.md; docs/ENGINE-NOTES.md §9b; 04-slices.md (Slice 4 and 5 rows, C54, C64, C65); evidence/slice-1.md; 00-status.md Slice 4; git diff e3a681e..4ecdfd0.

Continue to slice 5, or what should change?
