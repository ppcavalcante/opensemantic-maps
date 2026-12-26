## Delivered

Slice 1 adds the superset check as plan evidence. It is the tracer bullet (C23): the check is proven before the surface changes. Nothing in `make` calls it, and no other file changed. The functions have the signatures 03-program-design.md declares; only `_orphans` is new.

```diff
 docs/plans/python-surface-gaps/evidence/
+├── rule-superset.py   # the superset check (C10, C11, C19) and --self-test (T52a); 505 lines
+├── slice-1.md         # engineering record, reviews and verdicts
+└── tdd-slice-1.md     # one red/green line per self-test case
```

```text
main
  formula_check(map, old Index)          # the copied formula equals Index.ctors/typed_holders
  allowances(map, old, new)              # C19 (entry, class) pairs, printed
  set_losses(map, old, new, allow)       # Part 1: receivers, ctors, typed_holders, id, spelled
  _orphans(rule stems, old fixtures)     # added: an old fixture with no rule file -> exit 1
  scan(rules, old fixtures)              # Part 2: one engine run per fixture
  line_losses(expected, reported, ...)   # excused only in a generated `def _fN` block
```

**Deviation from 03-program-design.md (recorded, not re-approved; the interface is unchanged).** The pinned engine refuses a fixture whose annotated rule ids differ from the ids it reports (exit 2, no JSON; `Test_subcommand.ml` L853–895). That happens when a rule loses every line in a fixture, or when a widened rule matches where it has no annotation.

```diff
- scan takes its expected lines from the engine's `scan --test --json`
+ scan reads the `ruleid:` annotations itself; they must equal the engine's
+ expected_lines wherever it answers (13/13 in the identity run). A refused
+ fixture is rescanned as a copy with the annotations neutralised.
```

## Proof

```text
T52a      --self-test                -> self-test: 20/20 passed, exit 0 (0.18 s)
          red before, e.g. "FAIL drop, no override: set_losses == {receivers S, ctors S}: got set(), ..."
identity  88fa712 vs itself          -> exit 0, 3:05 wall
          allowances: 0
          part 1: 2198 entries compared (1336 member, 862 module-level; ...); 0 losses
          part 2: 8 rule files, 13 fixtures scanned (8 generated, 5 hand),
                  2439 rule ids with 9514 expected lines; 0 losses
control   poi-config rule neutered   -> exit 1, 3 losses: generated/poi-config/01.py L39, L45, L50
control   poi-sink rule widened      -> exit 0, 0 losses, refusal printed
make check (pre-review code)         -> exit 0; passed=70 failed=0
```

**Reviews:**
- Code review round 1: FIX FIRST on dc397407…, with 5 findings, all fixed. The `.member` excuse was too broad; orphan fixtures were dropped silently; the hand-fixture case could not fail; three Part 1 loss paths were untested; three cases had no red line.
- Code review round 2: SHIP on dd4b8385….
- QA: VERIFIED on dd4b8385…. Every T52a clause fails under a targeted mutant, and the identity run's counts were recounted independently.

**Evidence limit:** the identity run used no fallback. The refusal path is proven only by the two negative controls, and `scan` has no permanent test. On a refused fixture, the annotation reader has no engine `expected_lines` to be checked against.

## Limits

- **(a) Mutant M15 survives the self-test.** It drops the `not in old_idx.surface` clause in `allowances` (L69). The shipped code handles that case: QA's rebase probe gave `allowances == set()`.
- **(b) The dotted-prefix excuse is too broad.** `_names` matches a dotted prefix, so an excused `mod.S` also excuses `y = mod.S.Inner()` (L291).
- (a) and (b) matter only if allowances are non-empty. Slice 2 reads by hand every allowance and every excuse name that T52b prints.
- **Hand-copied formula:** `formula_check` proves the copies equal `Index` when nothing is removed. It cannot prove they still agree after a removal if `Index` later stops deriving constructors and holders from `receivers`.
- **Least confident 4 still applies:** a block that names an excused class can hide a miss that has another cause.
- **Run time:** the runs are serial, about 3 minutes wall.

## Next

Slice 2 widens the surface to 3.10–3.15 on linux/win32/darwin, adds private module-level names, and lands in one commit (C24). Its first step is C22's full 18-build `make surface-python` with `--keep`. A missing committed id or a `MergeError` stops the slice and sends the case back to Gate 3. Its T52b step runs this script on the regenerated surface and rules, and should print the allowance `(importlib.resources.abc.Traversable.joinpath, importlib.resources.simple.ResourceContainer)`.

## Recommendation

Continue. The check passes its self-test 20/20, the identity run shows 0 losses, and both negative controls behave as expected. Code review says SHIP and QA says VERIFIED. Weaknesses (a) and (b) matter only for allowances, and slice 2 reads every one of those by hand.

Slice 1 complete (completion commit 9167c35, proof-line commit 3194cb0; code-review=SHIP, qa=VERIFIED); Gates 1–4 approved; slices 2–5 open.

Sources: evidence/slice-1.md (incl. "Reviews and verdicts (main agent)"); evidence/tdd-slice-1.md; evidence/rule-superset.py; 04-slices.md (C23, C24, Slice 1 row, interfaces and witness commands); 03-program-design.md (rule-superset.py, C19, C22, T52a, Least confident 4); 00-status.md.

Continue to slice 2, or what should change?
