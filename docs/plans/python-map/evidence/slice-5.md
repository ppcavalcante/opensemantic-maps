# Slice 5: feasibility decision (C20, C53), verdict STOP

Branch `python-map`, base `3a34a07`. One implementation subagent built it; there were two red-team rounds. The slice produced evidence only, with no product code. The full report is `evidence/feasibility-1.md`, the script is `evidence/feasibility.py`, and the probes are in `evidence/feasibility-probes/`.

## Verdict

`Verdict: STOP` under C53(3): the +import ceiling must be ≥ 90% on both corpora.

| Figure (recall forms, C53(2) worst-case entry set) | pip | borg |
|---|---:|---:|
| ctor+typed, oracle as committed | 64.6% | 65.6% |
| +import, oracle as committed (**the verdict figure**) | **69.7%** | **69.2%** |
| +import, f-string phantom rows removed | 82.8% | 85.8% |
| upper bound, builtins members and builtins module-level items removed (sensitivity (a)) | 92.4% | 92.6% |
| security-heuristic member rows only | 77.3% | 86.2% |

The verdict applies to C53(2)'s worst-case entry set: every method, attribute and property item, plus every module-level item. **It is not a measurement of the product bar.** 01-product.md:17 defines recall over uses of *mapped* items, and `tools/recall.py` L90–110 scores only map entries.

## Findings that stand whatever the user decides

1. **Oracle defect, in committed `tools/oracle/python/oracle.py`.** mypy desugars every f-string into `"".join(...)` and `"{}".format(...)`, and the oracle emits both as stdlib sites. That is 875 phantom rows in pip and 1,135 in borg. The main agent reproduced it independently: a two-line f-string fixture emits `builtins.str.format call` and `builtins.str.join call`. The fix needs a regression fixture.
2. **The T7 decoy fails.** `open(...)` also matches a local `def open` and `from mymod import open`. A two-clause `pattern-not-inside` variant fixes it, and slice 7 inherits the fix.
3. **The `typed` shape reaches fewer annotations than assumed.** `type: builtins.str` misses `s: str`; only the short name matches. `list[str]`, `X | None`, `Optional[...]` and string annotations do not match.
4. **C48 on real code.** 116 of 155 probed names clear, but 105 of them only because they have fewer than 10 points. The frequent builtins names fail: `get`, `join`, `append`.

## Witness

`.venv-oracle/bin/python docs/plans/python-map/evidence/feasibility.py` takes about 9 s from its cache and 84 s with `--fresh`. The main agent reran it after each revision:
```
pip ctor+typed=64.6% +import=69.7%
borg ctor+typed=65.6% +import=69.2%
Verdict: STOP
elapsed 9s; self-check failures: 2
  failed: T7 D1-decoy-open: expected NO-MATCH, got MATCH
  failed: T7 D2-decoy-open-read: expected NO-MATCH, got MATCH
```
The two self-check failures are the documented decoy defect (finding 2). The script exits 1 by design.

## Reviews (red-team)

1. **NEEDS REVISION.** STOP holds and survives every correction the reviewer could build. The report needed four changes:
   - say that C53(2) is stricter than the product bar;
   - filter through the approved `forms_for`, because the report's figures were biased upward by `value`/`write` rows;
   - make sensitivity (a) consistent: it had removed builtins members but kept builtins module-level rows as reached;
   - treat the f-string rows as a ground-truth defect.
   It also flagged minor misstatements. All were fixed; every figure reproduces the reviewer's independent recomputation. The one exception is 23 annotated misses against the reviewer's 22, and the reviewer confirmed 23.
2. **NEEDS REVISION.** Findings 1–5 were resolved. Three wording errors remained, and four points in "Ways forward" diverged from the reviewer's assessment:
   - A2 point 3 conflicted with C52's slice order;
   - A2 lacked the Go precedent and the symmetry rule;
   - A2 lacked member-only reporting;
   - B's goalpost guard named C48, which does not cover B's shapes.
   The main agent applied the reviewer's supplied text verbatim, as a doc-only change.

## Ways forward (the user's decision at Gate 1, per C52)

- **A1: fix the oracle.** Required under every option.
- **A2: measure against the product's own mapped set.** The entry-set rule is fixed first, cites the Go precedent, and applies alike to members and module-level items. The ids pip and borg use (1,092 distinct, 446 of them members) are classified without looking at receiver forms and committed. Then recall is engine-measured per entry, with member-only recall reported next to the total.
- **B: add shapes.** A literal-receiver shape and a short-name `typed` shape. B is useful only together with A2, and by itself stays STOP (86.2% / 88.8%).
- **C: lower the bar.** Highest goalpost risk.
- **D: park Python.** Sound, but premature.

The soundness judgements and the conditions each option must meet are in `feasibility-1.md` § Ways forward.
