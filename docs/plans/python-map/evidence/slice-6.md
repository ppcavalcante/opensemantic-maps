# Slice 6: the oracle drops f-string phantom sites (C61)

Branch `python-map`, base `39d4873`. One implementation subagent built it under sf-tdd, and it had one code-review round.

## Diff summary

- `tools/oracle/python/oracle.py` (+30/−4): new `FSTRING_RECEIVERS` and `fstring_positions`, and `Sites.visit_member_expr` returns early after visiting children.
  - The oracle drops a `MemberExpr` only if both of these hold:
    - it is `join` on `StrExpr("")`, or `format` on `StrExpr` `{:{}}`, `{!r:{}}`, `{!s:{}}` or `{!a:{}}`;
    - its receiver sits at the (line, col) of an `ast.JoinedStr` (for `join`) or an `ast.FormattedValue` (for `format`).
  - The positions come from one `ast.parse` of each listed file mypy checked, in the same process. The only new import is `ast`, and I2/T30 still pass.
- `tests/tools/test_oracle.py`: class `FString`, 7 cases (T34). The main agent moved it above the `__main__` guard (code-review finding 1).
- `tests/python/oracle/fstring/app.py`: the T34 fixture.
- `docs/plans/python-map/evidence/fstring-check.py`: the before/after checker.

## Witness (main agent)

```
make oracle-test  -> Ran 111 tests in 243.885s / OK (skipped=1: the known darwin non-UTF-8 test_corpus case)
fstring-check.py scan-results/fstring-before scan-results/fstring-after
  borg removed=1136 join=534 format=602 other-changes=0
  pip removed=876 join=415 format=461 other-changes=0
  exit=0
make check        -> --- passed=57 failed=0 no-fixture=0 ---
python tests/tools/test_oracle.py (direct run, after the guard move) -> Ran 48 tests / OK
```
- The oracle's row counts go from 6,709 to 5,833 for pip and from 9,268 to 8,132 for borg (linux).
- feasibility-1.md estimated 875 and 1,135 removals; each corpus has one more. The main agent read both extra lines:
  - pip `req/req_uninstall.py:568`, `os.path.join(bin_dir, f"{script}.bat")`: the `builtins.str.join` row was a phantom, because the only `join` attribute on the line is `os.path.join`.
  - borg `helpers/parseformat.py:1086`: the only `format` attribute on the line is `self.format.format_map`, so the `builtins.str.format` row was a phantom.
- slice 5's filter could not remove these two; the position match can.

## tdd lines (T34)

Only the first test went red on the old code. The other six guard against over-removal, so their reds were seen against deliberate mutants.
```
tdd: test_fstring_with_conversion_has_no_join_or_format_row (T34) — red: Lists differ: ['builtins.str.format\tcall\tapp.py\t7', 'builtins.str.join\tcall\tapp.py\t7'] != [] — green: ORACLE_REQUIRED=1 .venv-oracle/bin/python -m unittest discover -s tests/tools -p test_oracle.py -k FString passed
tdd: test_nested_format_spec_has_no_join_or_format_row (T34) — red (mutant: format-spec f-strings skipped): Lists differ: ['builtins.str.join\tcall\tapp.py\t11'] != [] — green: same
tdd: test_multiline_fstring_has_no_join_or_format_row (T34) — red (mutant: format positions on the start line only): Lists differ: ['builtins.str.format\tcall\tapp.py\t16'] != [] — green: same
tdd: test_member_inside_replacement_field_is_emitted (T34) — red (mutant: synthesised call's arguments not traversed): 'http.server.BaseHTTPRequestHandler.path\tref\tapp.py\t22' not found — green: same
tdd: test_call_and_reference_inside_replacement_fields_are_emitted (T34) — red (same mutant): 'os.getcwd\tcall\tapp.py\t26' not found — green: same
tdd: test_real_join_inside_replacement_field_is_emitted (T34) — red (mutant: all join/format dropped on an f-string line): Lists differ: [] != ['builtins.str.join\tcall\tapp.py\t30'] — green: same
tdd: test_real_join_beside_fstring_is_the_one_row (T34) — red (same mutant): Lists differ: [] != ['builtins.str.join\tcall\tapp.py\t34'] — green: same
```

## Review (code-review, 1 round): SHIP

The reviewer confirmed that no real `"".join`/`"{}".format` can sit at a JoinedStr or FormattedValue position on the pinned host (Python 3.14.7, mypy 2.3.1, native parser off):
- mypy represents a real call whose receiver is an f-string as a call, not a `StrExpr`, so it does not match;
- Python 3.14 never produces a `JoinedStr` holding a single `Constant("")`.

The reviewer ran 17 real join/format sites through the old and new oracle, including the multi-line, nested, PEP 701 same-quote, `=`-debug and non-ASCII cases. Every one was kept. There were no BLOCKER or MAJOR findings, and three MINORs:
1. The `FString` class sat after the `__main__` guard, so a direct run skipped T34. **Fixed** by the main agent; the direct run now gives 48 tests, OK.
2. `fstring-check.py` accepts any join/format row on a line an f-string spans, so on its own it cannot tell a real row from a phantom. **Recorded as a limit.** The reviewer's independent audit of the before/after TSVs found every removed row on a JoinedStr/FormattedValue start line. The only lines that also hold a `.join`/`.format` attribute are the two read above, and neither holds a real `str` site.
3. For `f"{a}".join(xs)`, the real join's `--receiver-forms` label moved from `construct` to `return`. By C47 it should be `local-other`, so both labels are wrong. **Recorded as a limit.** The receiver forms feed only slice 5's feasibility tables; slices 7 and 8 use the site TSV.

## Limits

- The position argument holds for the pinned host. A change of Python, mypy, or the native-parser setting needs a new probe.
- T34's "exactly one row" case cannot catch a leftover phantom, because rows are de-duplicated on (id, form, file, line). It only guards against over-removal.
- Temporary artifacts `scan-results/fstring-before/` and `fstring-after/` were removed at the end of the slice.
