# Slice 1: the superset check (rule-superset.py)

Subject: HEAD e3367b4, branch `python-bundled-crosscheck`, 2026-09-28. Engine:
`../opengrep/bin/opengrep` (1.30.0, 43622ac0b), resolved by `tools/_common.sh`.

## Diff summary

- New: `docs/plans/python-surface-gaps/evidence/rule-superset.py` (505 lines,
  sha256 `dd4b8385290dec79bbd3328d194da546e849e80120708ff0966c3ca7599af8da`
  after code review round 1).
  It provides `main`, `allowances`, `formula_check`, `set_losses`, `scan` and
  `line_losses` with the signatures in 03-program-design.md, plus `--self-test`
  (T52a).
- It reuses `lang.python.Index`, `common.load_surface`/`load_map`/`labels_of`,
  and `generate.rule_id`, so `excuse` is keyed by real rule ids. It imports
  `lang.python`'s `_public`, `_short`, `owner_id`, `MEMBER_KINDS`.
- Part 1 recomputes the old constructors and typed holders with `_ctors_of` and
  `_holders_of`. These copy `Index.ctors` (python.py L185–192) and
  `Index.typed_holders` (L195–201) over a given receiver set. `formula_check`
  runs first on the old `Index` and compares the copies with `Index`, with
  nothing removed.
- Before Part 2 scans anything, `_orphans` checks that every old fixture has a
  rule file. The fixtures are each `<base>.*` hand fixture and each
  `generated/<base>/` directory under `--old-fixtures`. Any fixture with no
  `<base>.yaml` under `--rules` is printed and the run exits 1, so an old
  fixture is never dropped silently.
- New: this file and `tdd-slice-1.md`. No other file changed. Nothing in `make`
  calls the script.

## Witness (1): self-test (T52a)

`.venv/bin/python docs/plans/python-surface-gaps/evidence/rule-superset.py --self-test`
exit 0, 0.18 s wall (after review round 1):

```
self-test: synthetic mod.S has no subclasses, returners or typed holders (C26 N6)
  PASS drop, no override: allowances == set()
  PASS drop, no override: set_losses == {receivers S, ctors S}
  PASS adds s.m: allowances == [('mod.T.m', 'mod.S')]
  PASS adds s.m: set_losses(..., allow) == []
  PASS adds private intermediate _x.m: allowances == [('mod.T.m', 'mod.S')]
  PASS adds private intermediate _x.m: set_losses(..., allow) == []
  PASS adds public intermediate x.m: allowances == [('mod.T.m', 'mod.S'), ('mod.T.m', 'mod.X')]
  PASS adds public intermediate x.m: set_losses(..., allow) == []
  PASS set_losses reports a dropped typed holder
  PASS set_losses reports an entry id missing from the new surface
  PASS set_losses reports a module-level spelling that disappears
  PASS set_losses == exactly those three
  PASS formula_check on an unchanged Index == []
  PASS formula_check on a disagreeing ctors == [(t.m, 'ctors')]
  PASS line_losses excuses a generated def _fN block naming an excused name
  PASS line_losses reports a generated block naming none
  PASS line_losses reports a hand-fixture line even when it names one
  PASS line_losses == exactly those two
  PASS line_losses excuses a method constructor only in the shape `y = r.files()`
  PASS _orphans names hand fixtures and generated dirs with no rule file
self-test: 20/20 passed
```

The synthetic surfaces are split against the module `mod` (`Sym(..., {"mod"})`),
so that `mod._X.m` splits. The private-intermediate case keeps `mod._X` out of
the old receivers, because `Index.subclasses` keeps only public classes.

The other cases:

- The three extra Part 1 cases use `mod.T2` (with holder `mod.v type=mod.T2`),
  `mod.T3.m` and `mod.g aliases=mod.h`, not `mod.S`. They cover the
  typed-holder, id and spelling losses.
- The hand fixture in the `line_losses` cases is the same `def _f1` text as
  the generated one, so the `generated` guard is the only thing separating
  them.

Each case has a red line in `tdd-slice-1.md`. The cases whose code already
existed got their red from a temporary mutation of the code, restored after
the run with its hash checked (`/tmp/sg-probe/mutate.py`).

## Witness (2): identity run, 88fa712 against itself

The slice 1 block from 04-slices.md, run as written at sha256 `dd4b8385…`:
exit 0, 3:05 wall (176.8 s user). The output is the same as before review
round 1, which gave 3:04 wall:

```
allowances: 0
part 1: 2198 entries compared (1336 member, 862 module-level; 0 not in the old surface); 0 losses
part 2: 8 rule files, 13 fixtures scanned (8 generated, 5 hand), 2439 rule ids with 9514 expected lines; 0 losses
```

The 2198 entries and 2439 rule ids are the map's mapped count and rule count
(CLAUDE.md, Phase 5). The 13 fixtures are the 8 generated files plus 5 hand
fixtures: `poi-propagator.py`, `poi-sink.py`, `poi-sink.prefix.py`,
`poi-source.py`, `poi-source.guard.py`. No `scan:` fallback line was printed,
so the engine returned JSON for all 13, and the annotation reader matched the
engine's `expected_lines` on every one (see below).

## The engine JSON that `scan` reads

This is `scan --test --json --config <rule> <fixture>` output, measured on
a two-rule probe in /tmp/sg-probe:

```
{"results": {"<config path as given>": {"checks": {"<rule id>": {
    "passed": bool,
    "matches": {"<fixture real path, e.g. <scratch>/...>": {
        "expected_lines": [5, 9], "reported_lines": [5]}},
    "errors": []}}}},
 "fixtest_results": {}, "config_missing_tests": [], "config_missing_fixtests": [],
 "config_with_errors": []}
```

- The exit code is 0 when every check passes and 1 when one fails; in both
  cases the JSON is complete.
- `expected_lines` are the `ruleid:` annotation line + 1. `ok:` lines are not
  expected lines.
- `reported_lines` are every match line, including lines outside any
  annotation.
- Paths are real paths, so `scan` resolves both sides before relativising.

**Engine refusal (not in the design; found in this slice).** If a file has
any match, the engine requires the set of rule ids annotated
(`ruleid`/`todoruleid`/`ok`) in that file to equal the set of rule ids reported
in it. Otherwise it exits 2 with no JSON ("Found rule id mismatch …";
`../opengrep/src/osemgrep/cli_test/Test_subcommand.ml` L853–895, L993–997).
Measured on the probe:

- One rule annotated but with zero findings, while the other rule matched:
  exit 2, no JSON.
- Both rules annotated and neither matched: JSON, exit 1. The check is skipped
  when a file has no match.

Two cases the superset check must handle trip this refusal:

- A rule that loses every line in a fixture. This is a real loss.
- A widened rule that newly matches in a fixture where it has no annotation.
  C10 allows this.

`scan` handles both:

- Expected lines come from its own reading of `ruleid:` annotations. The
  regex and the +1 follow `Test_annotation.ml` L55, L121–127, L294–300.
  Whenever the engine does return JSON, this reading must equal the engine's
  `expected_lines`; a difference raises and the run exits 2.
- On the refusal, the run is repeated on a temp copy with every annotation
  keyword's `:` turned into `=`. The line count stays the same, and the engine
  skips the check for a file with no annotation. That run supplies the
  reported lines, and a `scan: … engine refused …; reported lines from a
  neutralised copy` line is printed.
- Any other engine failure exits 2.

Negative controls use copies under /tmp/sg-old, with the surfaces as in
witness 2. They were first run on single-file rules directories. After review
round 1, a single-file directory stops at the orphan check (probe: `--rules`
holding only `poi-config.yaml` prints `part 2: 12 old fixtures have no rule
file …` and exits 1). So both controls were rerun on complete copies of
`rules/python`, with one file changed in each:

1. `poi-config.yaml` with its first rule's body replaced by
   `pattern: zzz_never_matches_zzz(...)`
   (`poi-python-config-tls--asyncio-base_events-BaseEventLoop-start_tls`).
   - Before the fix: exit 2, `error: engine: … 'ruleid' annotation with no YAML rule=poi-python-config-tls--…`.
   - After the fix, on the complete rules copy: exit 1, 3:04 wall, with the
     refusal printed and
     `part 2: 8 rule files, 13 fixtures scanned (8 generated, 5 hand), 2439 rule ids with 9514 expected lines; 3 losses`.
     The losses are lines 39, 45 and 50 of `generated/poi-config/01.py`,
     which are the rule's three `ruleid:` annotations (lines 38, 44, 49) + 1.
2. `poi-sink.yaml` with its first rule
   (`poi-python-sink-sql--_msi-_Database-OpenView`) widened by an alternative
   `pattern: $F(...)`.
   - Raw engine on `poi-sink.prefix.py`: exit 2, 0 bytes of stdout, `… with no YAML rule=`
     (the list of unmatched ids is empty; the extra reported id is not named).
   - The script, on the complete rules copy: exit 0, 3:27 wall (run in
     parallel with control 1), with the refusal printed for
     `poi-sink.prefix.py` and `poi-sink.py` and
     `part 2: 8 rule files, 13 fixtures scanned (8 generated, 5 hand), 2439 rule ids with 9514 expected lines; 0 losses`.

Other exits, measured:

| Case | Exit | Output |
|---|---|---|
| Flags missing | 2 | `required without --self-test: …` |
| Unreadable surface | 2 | `error: unreadable input: …` |
| Missing fixtures directory | 2 | `error: unreadable input: not a directory: …` |
| Rules directory missing 7 of 8 rule files | 1 | `part 2: 12 old fixtures have no rule file …`, one `orphan` line each |
| Empty rules and fixtures directories | 1 | `error: no work done …`, with `part 2: 0 rule files, 0 fixtures scanned` |

## Checks

- Witnesses (1) and (2) above.
- `make check`: exit 0, 13:53 wall, run on the pre-review code; the review round
  1 edits touch only this plan-local script, which nothing in `make` calls. It printed `generated output matches maps/`, every coverage file
  `matches maps/`, and `--- passed=70 failed=0 no-fixture=0 ---`. The script is not part of it.
- Exit-code runs and the two negative controls, above.

## Limitations

- **Hand-copied formula.** Part 1's recomputation copies `Index`'s formula;
  it does not call `Index`. `formula_check` proves the copies equal `Index`
  with nothing removed, on every member entry of the old surface. It cannot
  prove that they still agree after a removal if `Index` later stops deriving
  constructors and holders from `receivers`.
- **How an excused block is recognised.** Part 2 excuses a missed line when its
  `def _fN` block names an excused item, in any of these forms:
  - one of the item's spellings;
  - a builtin's short name (`_short`);
  - for a method constructor, `.member`. This matches only the whole line
    `<v> = <r>.member()`, the shape `synth` writes (`build/lang/python.py`
    L514), not any other use of the attribute. That narrowing was review round
    1, finding 1.

  Comment lines are ignored, and a dotted name matches only whole.
  03-program-design.md Least confident 4 still applies: a block that names an
  excused class can hide a miss with another cause. Every allowance and every
  excuse name is printed, so they can be read by hand.
- **Annotation reader.** The fallback depends on the script's own reading of
  the annotations. It covers `#` comments only, which are Python's. It is
  checked against the engine on every fixture where the engine returns JSON:
  in witness 2, 13 of 13 fixtures and 9514 lines. A refused fixture has no
  engine `expected_lines` to check against.
- **Run time.** The runs are serial, one engine run per fixture, as in
  `tools/test-rules.sh`: about 3 minutes wall on this machine.
- **Tests.** The `scan` fallback has no permanent test. T52a's seam is the
  pure functions with no engine, and `scan` has no agreed test seam. The two
  negative controls above are its execution evidence.

## Code review round 1 (FIX FIRST on sha256 dc397407…)

1. The `.member` excuse now matches only synth's `<v> = <r>.member()` line.
   New case: `y = importlib.resources.files()` and a bare `x.files()` are not
   excused.
2. Orphan fixtures (no rule file under `--rules`) make the run exit 1 before
   Part 2 (`_orphans`, one case plus the probe above).
3. The hand-fixture case now uses the same `def _f1` block as the generated
   one. Red: removing the `fx in generated` guard fails it.
4. New Part 1 cases for the typed-holder, id and spelling losses. Each is red
   under a mutation that removes its branch.
5. Reds by mutation for `allowances == set()`, `formula_check` unchanged `== []`
   and the `line_losses` excuse, replacing their "red not observed" lines.

## Reviews and verdicts (main agent)

- **Direct witness** (run by the main agent on dd4b8385…):
  - `--self-test`: 20/20, exit 0.
  - Identity run: `allowances: 0`; part 1: 2198 entries, 0 losses; part 2: 13 fixtures, 2439 rule ids, 9514 expected lines, 0 losses; exit 0.
- **Code review, round 1:** FIX FIRST on dc397407…, with 5 findings (the `.member` excuse was too broad; orphan fixtures were dropped silently; the hand-fixture case could not fail; three Part 1 loss paths were untested; three cases had no red line). The `scan` deviation was judged sound.
- **Code review, round 2:** SHIP on dd4b8385…. All 5 findings were resolved, and the correction introduced no new defect.
- **QA (`sf-verification`):** VERIFIED on dd4b8385…. Every T52a clause fails under a targeted mutant. The identity run's counts were recounted independently. Nothing outside the slice's files changed.
- **Deviation from 03-program-design.md (recorded, not re-approved):**
  - 03 says `scan` takes its expected lines from the engine's `scan --test --json`.
  - The pinned engine refuses a fixture whose annotated rule ids differ from the rule ids it reports (Test_subcommand.ml L853–895).
  - So `scan` reads the `ruleid:` annotations itself, and requires them to equal the engine's `expected_lines` wherever the engine answers (13/13 in the identity run).
  - For a refused fixture, it rescans a copy with the annotations neutralised to get the reported lines.
  - The interface is unchanged.
- **Known weaknesses carried to slice 2** (unscored, outside both reviews' scope):
  - (a) Mutant M15, which drops the `not in old_idx.surface` clause in `allowances` (L69), survives the self-test. The shipped code handles that case correctly (QA's rebase probe gave `allowances == set()`).
  - (b) `_names` matches a dotted prefix: an excused `mod.S` also excuses `y = mod.S.Inner()` (L291).
  - Both matter only when allowances are non-empty. Slice 2 reads by hand every allowance and every excuse name that T52b prints.
