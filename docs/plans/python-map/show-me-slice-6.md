# Slice 6 done: the oracle drops f-string phantom sites

## Delivered

The oracle no longer reports mypy's synthesised f-string `join`/`format` nodes as stdlib sites, and real sites inside replacement fields still count (C61). On linux, pip goes from 6,709 to 5,833 rows (876 phantoms removed) and borg from 9,268 to 8,132 (1,136 removed). No other row changed.

```diff
~tools/oracle/python/oracle.py                    +30/-4: FSTRING_RECEIVERS, fstring_positions;
                                                  Sites.visit_member_expr returns early after visiting children
~tests/tools/test_oracle.py                       class FString, 7 cases (T34)
+tests/python/oracle/fstring/app.py               the T34 fixture
+docs/plans/python-map/evidence/fstring-check.py  the before/after checker
```

A row is dropped only if both of these hold:
- it is `join` on `StrExpr("")`, or `format` on `StrExpr` `{:{}}`, `{!r:{}}`, `{!s:{}}` or `{!a:{}}`;
- its receiver sits at the (line, col) of an `ast.JoinedStr` (for `join`) or an `ast.FormattedValue` (for `format`).

The positions come from one `ast.parse` of each file, in the same process. The only new import is `ast`, and I2/T30 still pass. The oracle's options and output format are unchanged. The slice interfaces say "Nothing else changes".

## Proof

| Promise | Witness (main agent) | Observed |
|---|---|---|
| T34 passes | `make oracle-test` | `Ran 111 tests in 243.885s / OK (skipped=1: the known darwin non-UTF-8 test_corpus case)` |
| Only phantom rows go | `fstring-check.py scan-results/fstring-before scan-results/fstring-after` | `pip removed=876 join=415 format=461 other-changes=0`, `borg removed=1136 join=534 format=602 other-changes=0`, `exit=0` |
| Go output unchanged | `make check` | `--- passed=57 failed=0 no-fixture=0 ---` |
| T34 also runs directly | `python tests/tools/test_oracle.py` | `Ran 48 tests / OK` |

The test that failed before and passes now is `test_fstring_with_conversion_has_no_join_or_format_row`. It failed with `Lists differ: ['builtins.str.format\tcall\tapp.py\t7', 'builtins.str.join\tcall\tapp.py\t7'] != []`. The other six T34 cases guard against removing too much, so they were only seen failing against deliberate mutants.

feasibility-1.md estimated 875 and 1,135 removals, and each corpus lost one more. The main agent read both extra lines and both were phantoms:
- pip `req/req_uninstall.py:568`: the only `join` there is `os.path.join`.
- borg `helpers/parseformat.py:1086`: the only `format` there is `self.format.format_map`.

The code review took 1 round and returned SHIP with three MINOR findings. Finding 1 is **fixed**: the `FString` class sat after the `__main__` guard, so running the file directly skipped T34.

## Limits

- **MINOR 2 (recorded):** on its own, `fstring-check.py` cannot tell a real row from a phantom. The reviewer checked the before/after TSVs separately and found every removed row on a JoinedStr/FormattedValue start line.
- **MINOR 3 (recorded):** for `f"{a}".join(xs)`, the `--receiver-forms` label moved from `construct` to `return`. C47 says it should be `local-other`, so both labels are wrong. Only slice 5's feasibility tables use receiver forms; slices 7 and 8 use the site TSV.
- The position rule has only been shown to hold on the pinned host (Python 3.14.7, mypy 2.3.1, native parser off). Changing any of these needs a new probe.
- T34's "exactly one row" case cannot catch a phantom that was left behind, because rows are de-duplicated on (id, form, file, line). It only catches over-removal.
- The row counts are for linux. Slice 4's figures still include the phantom rows; slice 8 will give the first figures without them.

## Next

Slice 7 classifies the ids pip and borg use, without seeing their receiver forms (C64, T37). It adds no product code. Review: red-team.

```diff
+docs/plans/python-map/evidence/entry-ids.py        distinct oracle ids of pip and borg, sorted; ids only
+docs/plans/python-map/evidence/entry-set-1.yaml    every id: C64(1) exclusions, C64(2) mappings, the rest under schema/roles.yaml
+docs/plans/python-map/evidence/check-entry-set.py  the T37 checker
```

The classifier works only from the id list, the surface, `schema/roles.yaml` and `maps/go.yaml` (for precedent). It does not open `feasibility-1.md`'s form tables, the scan caches, or any per-id count. `entry-set-1.yaml` must be committed before any `feasibility-2.md` exists, so slice 8's GO or STOP (C60) is measured against decisions made without seeing the results. Planned witness, not run yet: `.venv/bin/python docs/plans/python-map/evidence/check-entry-set.py` exits 0 and prints `T37 ok`.

## Recommendation

Continue to Slice 7. The witness passed: only phantom rows went, `other-changes=0` on both corpora, and Go output is unchanged. Both extra rows were read and confirmed as phantoms, and code review returned SHIP. The two recorded limits do not affect the site TSV that slices 7 and 8 read.

Slice 6 is complete and recorded by router complete-slice. It is on `python-map` (pushed) in three commits:
- `54570d3`: docs and evidence;
- `c6cdfd2`: the oracle code, tests and fixture, which the first commit missed;
- `5c80340`: the proof line.

Gates 1-4 are approved; slices 1-6 are done and 7-21 are open.

Sources: evidence/slice-6.md (diff summary, witness, extra lines, tdd lines, review findings, limits); 04-slices.md (Slice 6 and 7 rows, `### Slice 6 interfaces`, `### Slice 7 interfaces`); 00-status.md (slice 6 proof line).

Continue to Slice 7 (classify the ids pip and borg use, blind to receiver forms), or what should change?
