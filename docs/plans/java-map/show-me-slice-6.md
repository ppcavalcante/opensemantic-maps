## Delivered

Slice 6 adds `make regress-java`: it measures map-alone recall, the `@SuppressFBWarnings` floor and `source-sink` on remoting and Stapler for the seed map, and `make regress` is now `regress-go regress-python regress-java`. `compose.py` and `common.name_groups` are unchanged, and so are `floor.py`'s marker modes and Go's and Python's regress output. Diff from f40a912 to 2a33398:

```text
tools/recall.py      changed: Java forms (C32), COUNTED_JAVA, #jdk check (C42), C27(1) groups keyed (api, role, facet)
tools/floor.py       changed: --spans/--keys mode (C36, C45, C51); repeated spans lines are one span
tools/feed.py        changed: Java test flag, `<type>` anchor (C44), C47 counters, escaped names
tools/test-rules.sh  changed: --timeout 0 on every scan --test, under limit.py --seconds ${RULE_TEST_SECONDS:-600}
Makefile             changed: JAVA_MAPS, JAVA_CORPORA, JAVA_KEYS, JAVA_EXPORTS, regress-java, regress
docs/plans/java-map/evidence/crosscheck-java.py   new (C28, T41)
tests/tools/test_regress_java.py, test_crosscheck_java.py (new); test_recall, test_floor, test_feed, test_java_map
```

What the run measured (seed map, 8 entries; recall 100% means only that the seed's three firing ids are found):

```text
corpus    recall / precision      floor members  floor types  source-sink
remoting  27/27, 100.0% / 100.0%  3/39 (8%)      1/7 (14%)    1 function
Stapler   6/6,   100.0% / 100.0%  2/25 (8%)      0/2 (0%)     0 functions
```

The one `source-sink` hit, read by hand: `src/main/java/hudson/remoting/ClassFilter.java:202 loadPatternOverride`. Line 204 `System.getProperty(FILE_OVERRIDE_LOCATION_PROPERTY)` (source/env) names the file line 218 opens with `new FileInputStream(prop)` (sink/file-read); that file replaces remoting's default class blacklist. It is an operator setting, and no defect is claimed.

## Proof

```text
promise                       -> witness                                  -> observed (final bytes)
Java tests (C60)              -> (1) make java-test                       -> exit=0; 2 OK lines; 0 skipped/FAIL/ERROR; T27-T31, T33-T35, T36c, T39-T41, T44 ok
CI contract                   -> (2) make check                           -> exit=0; failed=0 once (passed=74)
regress-java                  -> (3) make regress-java                    -> exit=0; 2 TOTAL; error-file=[1-9] 0; getProperty rows 2; floor lines 2
Go/Python unchanged (C59,T26) -> (4) diff vs regress-before.txt           -> both exit=0; 36 TOTAL; empty diff
invariants (C61 (6))          -> (5) grep invariant lines in slice-6.md   -> 3
```

The reviews took several rounds, recorded per C70 (Q26):

- **Code review:** FIX FIRST in rounds 1-5, then **SHIP** in round 6. Rounds 3-5 were all on the hidden-name counter. After the loop detector flagged code-review->engineering rework x3, the approach changed: the declaration regex was dropped, and every line from the method's first line through the hit is checked, numbered by LF only, as the engine numbers lines.
- **Security:** FIX in both of its two allowed rounds (TJ15(a), TJ15(b)). **Adversarial:** FIX in rounds 1-3.
- Every finding was closed and confirmed by code-review rounds 4-6.
- **QA:** UNCERTAIN once, because the subject changed mid-run, then **VERIFIED** on the frozen bytes.

## Limits

- `tests/tools/test_feed.py:328-329` still says Java's line ends are CR, LF and CRLF. This stale comment was left as is to keep the verified bytes.
- A NUL in a comment plus a hidden-name method makes the engine report `PartialParsing` and emit 0 points for the whole file. Whether feed should count such files is open.
- Recall and floor cover the eight seed entries only, so they say nothing yet about either corpus's coverage (C55).
- From slice-6.md Limits: feed, recall, floor and compose run without `limit.py`. scan.sh's `M errors` count does not fail the run. The launcher's empty `mktemp -d` directory leaks if the shell is killed. recall.py has no digit cap on line numbers (this affects Go and Python too).

## Next

All six approved slices are done. Per C55, a Gate 4 update now adds the classification slices, a cross-check slice and a docs slice. Because it adds slices, it gets the full Gate 4 cycle: a fresh Gate QA and your approval before any of those slices start.

## Recommendation

Continue to the Gate 4 update: every witness passed, every review finding is closed, and the remaining limits are recorded or belong to classification.

Slice 6 is complete. The completion commit is 2a33398 and the proof-line commit is 8480d09, both pushed (base f40a912). render: not inspected.

Sources: evidence/slice-6.md (Files, Witness results, `make regress-java` output, `source-sink` read by hand, Limits, Direct witness, Reviews and verdicts, Limits carried forward); evidence/tdd-slice-6.md; 04-slices.md (Slice 6 row, Witness commands Slice 6, C55, C70); 00-status.md Slice 6; git diff --stat f40a912..2a33398.

Continue to the Gate 4 update for the classification slices, or what should change?
