## Delivered

**The Java map is complete and documented.** C98 adds sink/deserialize to `javax.naming.directory.DirContext.search` and `InitialDirContext.search`. The docs now describe the Java map, and every number in them was measured. Diff from d2f0403 to d16e38d:

```text
maps/java.yaml                         C98 only: L1353, L1360 gain {role: sink, facet: deserialize} (numstat 2 2)
rules/java/poi-sink.yaml               generated: 2 new rules, ...-DirContext-search, ...-InitialDirContext-search
tests/java/generated/poi-sink/06-10    generated: re-packed; 06.java holds the 20 new ruleid: lines
coverage/java-coverage.json            generated: javax.naming.directory sink 13 -> 15
CLAUDE.md                              Current state (Phase 6), repo layout, Next (4), Known limits Java (a)-(l);
                                       2 stale non-Java lines fixed: test-rules.sh has passed --timeout 0 since slice 6 (C39)
docs/BASELINES.md                      new "## Java — the JDK map, Phase 6 baseline (2026-10-08)"
docs/DECISIONS.md                      new D25, "The Java map"
docs/TOOLING.md                        Java Make targets, JavaMap.java, javadeps.py, Java recall scoring
docs/ENGINE-NOTES.md                   §9b "Traps met while classifying (java-map slices 5–19)"
tests/tools/test_feed.py               comment only (L328-329): only LF ends a line (slice 6 limit 1)
```

No `seed:` note was left (`grep -c` 0 before and after). No C75 shortfall was carried: the lowest recall in slices 8–19 was Stapler's 0.9583 in slice 9. `build/lang/java.py` and all Go and Python files are unchanged.

**The Java map at the end of Phase 6:**

| measure | remoting | Stapler |
|---|---:|---:|
| surface (JDK 8–27) | 50,240 symbols: 1,726 mapped, 48,514 excluded, **0 unreviewed**, 277/277 packages, 1,986 rules | |
| map-alone recall | 729/741 = 0.9838 | 234/240 = 0.9750 |
| precision | 100.0% | 100.0% |
| floor: lines / types | 34/39 / 3/7 | 10/25 / 0/2 |
| `source-sink` functions, each read | 10 | 1 |

The 11 `source-sink` functions are slice 19's, and each was read again at the pinned commits. No defect is claimed.

## Proof

```text
promise          -> witness                                   -> observed
C98 labels       -> grep ... | grep -c 'role: sink, facet: deserialize,'  -> red 0, green 2
C98 rules        -> HEAD poi-sink.yaml vs regenerated 06.java -> red exit 2 "'ruleid' annotation with no YAML rule=..."; green ok
C7 reviewed      -> build/coverage.py | grep -c 'unreviewed 0'  -> 1
C7 recall        -> make regress-java                         -> exit=0; 0.9838, 0.9750 (both >= 0.900); 2 floor lines
seed: notes      -> grep -c 'seed:' maps/java.yaml             -> 0
CI contract      -> RULE_TEST_SECONDS=300 make check          -> exit=0; passed=92 failed=0; Ran 329 tests, OK (skipped=113)
T26 Go/Python    -> regress diff                              -> empty; both exit=0; 36 TOTAL
docs             -> grep -c '^## Java' BASELINES; limits loop -> 1; 1,1,1,2,1
regress time C75 -> /usr/bin/time                             -> 1,055.96 s main agent (88%); 1,140.40 s implementer (95%), under load
```

**Recall cannot see C98**: neither corpus imports `javax.naming`. The regress output differs from slice 19's only by four new 0-site rows. The two labels are checked by the generated fixture and the label review.

**Reviews.** C81 review: **FIX** in round 1, then **SHIP** in round 2. Round 1's three findings were all doc text, and all were fixed. The docs had left slice 15's management packages and slice 10's `java.lang.foreign` out of what the corpora cannot confirm. D25 stated the `Object`-method rule backwards. CLAUDE.md said every Java Sound call is code-eval. **qa=VERIFIED.**

## Limits

**Recall measures only the labels the two corpora reach.** SQL, CORBA/RMI/naming (C98 included), JMX/management/JFR/prefs, `java.lang.foreign`, desktop and incubator labels are checked by fixtures and probes only (Known limits Java (k)). CLAUDE.md Known limits Java, in short:
- **(a)** Merged surface rows: C66 `static-mixed` (72), C67 range gaps (16 ids), C68 field/method pairs (17).
- **(b)** Untested: the class-wins half of `Index.closer`. A PartialParsing file gives 0 points.
- **(c) Typed-only chain cost:** 569 `via: [typed]` entries, so a call reached through a chain gets no point (6 of remoting's 12 `Matcher.matches`).
- **(d) Name-only chain matches:** they can create a co-location but not hide one.
- **(e) Shadowing the guards do not see:** a same-package class under an on-demand import still gets a JDK id. On a guard or sanitizer entry, that can drop a function from `sink − guard`.
- **(f)–(g)** Lambda and `var` recall loss; inherited-field typing (Stapler's `Facet.LOGGER`).
- **(h)** Confirmed judgement-call costs. **Open item:** `RowSet.setDataSourceName` stays sink/net-outbound only (C91), although its lookup reaches the decode that C98 now labels.
- **(i) The getResourceAsStream asymmetry:** excluded in Java (C85), but Python and Go map their equivalents as sink/file-read.
- **(j)** Release-specific claims rest on fetched sources (only JDK 27 is installed).
- **(l) Regress time near the bound:** 1,140.40 s is 95% of 1,200 s, and the time follows load. Further growth or a busier machine could pass the bound.

## Judgement calls

None new. The only map change is the one C98 decided. Its "every overload" note applies the collapsed-overload rule that is already confirmed.

## Next

CLAUDE.md "Next" item 4, Java follow-ups:
- (a) a third pinned Java corpus that reaches the unmeasured labels (JDBC, JNDI, XML, JMX, foreign-memory, desktop, incubator);
- (b) framework maps, Servlet first, then Spring;
- (c) generator forms for implicit lambda parameters, `var` from a call and same-package shadowing;
- (d) the open label questions: `RowSet.setDataSourceName` against C98, and the getResourceAsStream asymmetry.

The `java-map` branch is pushed but not merged into `main`. Merging is your decision.

## Recommendation

Complete the plan by merging `java-map` into `main`. All 20 slices are checked, the C7 bar is met on both corpora, and the open items are recorded as Known limits and as Next (4). Do (4)(d) first only if you want the `RowSet` label to agree with C98 before the merge.

Slice 20 is complete: completion commit d16e38d and proof-line commit ad33f1f, both pushed to origin on `java-map`. All 20 slices are checked.
Sources: evidence/slice-20.md (C98 change, Map content checks, Witness results, source-sink hits read, Label review, The docs written, Limits 1-5, Direct witness, Reviews); CLAUDE.md Current state, Next (4), Known limits Java (a)-(l); docs/BASELINES.md "## Java"; docs/DECISIONS.md D25; docs/TOOLING.md; docs/ENGINE-NOTES.md §9b; 04-slices.md slice 20 row, C98; 00-status.md proof line.
The Java map plan is complete — merge java-map into main, or what should change first?
