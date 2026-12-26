## Delivered

Slice 7 makes the generator ready for full classification (C78). It does three things. It splits Java fixtures so each rule-test file stays under 300 s. It quotes member names that the engine's YAML reads as non-strings. It stops a fixture line from firing a different mapped entry without an annotation. No generated file changed: the seed map has at most 3 entries per role, and none of the fixed clashes occurs in it. Go and Python define no `fixture_items`, so their packing loop runs as before. Diff from 0817229 to ac3bf53:

```text
build/generate.py   changed: optional hook cap = lg.fixture_items(rule_lines[role]); pass 1 also needs < cap entries
                             _engine_non_string + _str single-quote engine non-strings; dump_rules(rules) factored out
build/lang/java.py  changed: FIXTURE_BUDGET = 40,000,000; fixture_items(n) = max(1, FIXTURE_BUDGET // n)
                             _sub/_holder_pick skip a simple name already taken; synth holder + `var` (needs `new`) rules
tests/tools/test_generate_java.py              new: T46 (3), T47 (3), T48 (3)
docs/plans/java-map/evidence/stress-8.yaml     new: 1,934 entries, every non-enum id of slice 8's 12 packages, all sink/file-write
tools/test-rules.sh, every intake tool         unchanged (C82)
```

The three fixture clashes, each test red first (tdd-slice-7.md):

```text
holder line   System.in.read() fired System.in        -> incorrect lines: [52]                 (T48, red-team-5 finding 2)
interface var var v = new T(); annotated for Closeable -> missed lines: [46]                   (T48)
simple name   java.io + org.omg.CORBA.portable OutputStream -> missed lines: [20, 25, 258, 357] (T48, found by the stress run)
```

Quoted names include `.y` (13 java.awt fields), `.N`, `.NULL` (7), `.on`, `.inf`, `.NaN`, `.TRUE`/`.FALSE` and `.OFF`/`.ON`. A bare inherited-field pattern is now `- pattern: 'inf'`.

## Proof

```text
promise                      -> witness (BASE 0817229, final bytes)        -> observed (direct witness, main agent)
Java tests (C60)             -> (1) make java-test                         -> exit=0; 2 OK lines; 0 skipped/FAIL/ERROR; T1-T25, T27-T48 ok
per-file rule test < 300 s   -> (2) stress map, RULE_TEST_SECONDS=300      -> 1934 rules in 1 role files; 20 fixture files;
                                                                              passed=20 failed=0; timed out 0; wall 1,184 s
CI contract                  -> (3) make generate && make check            -> exit=0; passed=74 failed=0
Go/Python unchanged (T26)    -> (3) git diff --exit-code 0817229 -- ...    -> exit 0; Java generated files also unchanged
```

Before the split, one 80,013-line fixture file timed out at 600 s (red-team-5 finding 1). After it, the slowest of the 20 files took 92 s, 31% of the limit. In the implementer's run, which had a 1 s resolution, the 20 files took 1,256 s in total.

Reviews: **code-review=SHIP** (round 1, no findings) and **qa=VERIFIED** (hashes stable). QA's one note, an incomplete list of affected members, was fixed in slice-7.md only.

## Limits

- The total `make check` time for a role grows with the square of its size; the split bounds only each file. If a role nears the stress size, the rule-file split needs a routing Gate 4 update, because C75's fix scope excludes `generate.py`.
- The cap counts entries, not fixture lines: the 101-entry files ran 2,757-4,741 lines and 47-92 s.
- "No unannotated site of another entry" is modelled, not proven. It rests on the stress run and T48.
- The quoting mirrors the pinned engine's scalar resolution as it was probed.
- The stress map exercises one label and one role.
- Slice 5 limit 2 (`ObjectInputStream.read` is checked against the class parent only) carries to slice 8.
- render: not inspected.

## Next

Slice 8, classified: I/O, files and archives (1,946 ids). Under C72 it starts after you confirm slice 7. Slice 7 has no judgement calls of its own.

## Recommendation

Continue to slice 8. All three witnesses passed and both reviews cleared. The carried limits are recorded, and each has a named place to be handled.

Slice 7 is complete. The completion commit is ac3bf53. The proof-line commit f2934a2 has been pushed, and the proof line is in 00-status.md.

Sources: evidence/slice-7.md (Files, The split, YAML-ambiguous member names, Fixture lines, Witness results, Limits, Direct witness, Reviews and verdicts, Limits carried forward); evidence/tdd-slice-7.md; 04-slices.md (Slice 7 and 8 rows, Witness commands Slice 7, Slice 7 interfaces, C72, C75, C78, C82, C83); 00-status.md Slice 7; git show --stat ac3bf53.

Proceed to slice 8, or what should change?
