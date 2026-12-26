# Probe 6: override-aware receivers and anchored method constructors (C44 amendment)

Gate 3 feasibility probe for the two C44 precision defects that slice 13 carried
forward (evidence/slice-13.md § Findings carried forward). All figures below were
measured on 2026-09-25 in an isolated worktree at `python-map` HEAD `35c82dd`,
with Opengrep 1.30.0 (`OPENGREP_BIN=<home>/Projects/opengrep/bin/opengrep`).
Nothing is merged. The code, the scripts and every per-variant output are in
`evidence/probe-6/`.

## Setup

- The worktree was reset to `python-map` HEAD (it had been created at `main`).
  `corpus`, `.venv` and `.venv-oracle` are symlinks to the main checkout. `make` ran
  as `make -o .venv/bin/python …`, because the symlinked venv looks older than
  `requirements.txt` after the reset, and a plain `make` then tries to rebuild it.
- Baseline `make check` passed before any change: 174 unit tests OK (90 skipped),
  and test-rules `passed=70 failed=0`.
- Both fixes sit behind an environment switch in `build/lang/python.py`
  (`probe-6/python.py.diff`). `PROBE6` contains `1` for Fix 1 and `2` for Fix 2.
  Two cost-reduction flags, `b` and `c`, were added after v2 was measured (see
  below). With `PROBE6` unset the generator's output is byte-identical to HEAD
  (`build/generate.py --check`: "generated output matches maps/", run before and
  after the probe).
- Each variant was run by `probe-6/variant.sh <name> <PROBE6>`. It runs
  `make generate`, then `make -k check`, then `make regress-python`, then
  `tools/recall.py … --scan` and `tools/compose.py … source-sink` on the regress
  outputs, and looks up the pip `wheel.py:274` point. Last, it times one scan per
  corpus with `SCAN_FILES=<c>.files /usr/bin/time -p tools/scan.sh corpus/<c> rules/python`.
  v0 reuses the baseline regress, which ran before any code change. The variants
  ran one after another on one machine, with nothing else scanning. Each time is
  a single run.
- `probe-6/compare.py` compares each variant with v0. It lists the per-entry
  found/extra changes and every oracle site that v0 found and the variant does
  not, using recall.py's own scoring: forms, name groups, the `--scan` read set,
  and test files excluded.

## The rules as implemented

**Fix 1 (override-aware receivers).** `Index.mro(S)` is the C3 linearisation of
`S` over the surface's `bases=`. A class that is not in the surface counts as
having no bases. If C3 fails, the fallback is a left-to-right depth-first order
that keeps each class's last occurrence. C3 fails for 2 of the 2,661 surface
classes, `asyncio.streams.StreamReaderProtocol` and
`importlib.machinery.AppleFrameworkLoader` (`probe-6/fix1_stats.txt`).
`Index.resolves(S, T, m)` holds when no class on `mro(S)` before `T` has the
surface id `X.m`. For a member `T.m`, `subs_for(T, m)` keeps `T` itself and each
public subclass `S` with `resolves(S, T, m)`. That set replaces `subclasses(T)`
everywhere a receiver is derived:

- in the `typed` branches;
- in `ctors(T, m)`, which covers the classes themselves and the `returns=`
  constructors of each;
- in `typed_holders(T, m)`, the C62(4) `M.v.m` holders. The task names only
  `ctor` and `typed`, but a holder is the same kind of receiver;
- in the fixture side (`_ctor_pick`, `_receivers`, `_reached`).

The import guards (`guards`, C59) are unchanged. Of the 178 member entries, Fix 1
drops at least one subclass for 27. Examples: `io.IOBase.read` goes from 22
subclasses and 49 constructors to 1 and 2, and `typing.IO.read` from 22 and 71
to 3 and 27.

**Fix 2 (anchored method constructors).** The rule concerns a method
constructor `U.n` of a member entry `T.m`, where `U.n` returns `T` or a
receiver subclass and its module is not builtins (C71 is unchanged). For each
such constructor the name-only `$R.n(...)` pair of branches is replaced. Every
branch carries the `import <module of U.n>` guard, and `$R` must be reached by
one of these one-level shapes of `U`:

1. **typed.** `metavariable-type` on `$R` for `U` and each public subclass of
   `U`. Under Fix 1 this uses `subs_for(U, n)`.
2. **assigned.** `pattern-inside: $R = C(...) / ...` or
   `with C(...) as $R: ...`, for each non-method constructor `C` of `U`. That is
   `ctors(U, n)` without the methods. A bare builtin `C` (`open`) keeps the C62(1)
   two-branch form.
3. **chained.** The receiver is `C(...)` itself.

Each anchor is consumed in three forms: `$X = R.n(...)`, `with R.n(...) as $X:`
(both followed by `use($X)`), and the chained `use(R.n(...))`. Each assignment
form also carries `pattern-not-inside: $X = R.n(...)`, so it never matches its
own right-hand side. The shapes were first checked by hand
on `probe-6/mini/t.py` (`mini/run.sh`), and the result was as intended:

| Case | Result |
|---|---|
| Typed, assigned, `with` and chained receivers of `sqlite3.Connection.cursor` | still match |
| An untyped `db.cursor()` | no longer matches |
| `console = console.copy()` | no longer matches |

The following were kept as they were:

- one rule per (entry, label), as C72 requires;
- the C69 variable/alias shape, the C70 write-role shape and C71's
  no-builtins-guard rule;
- the non-method `ctor` branches.

**Cost-reduction flags**, added after v2 measured about 10× the scan time.
Neither flag changes any point on either corpus: the (rule, file, line) sets of
v12, v12b and v12bc are identical (`post.sh`, `cmp` of the sorted point lists).

- **`b`: no method constructors for a builtins owner.** Under Fix 2, a member
  whose owner is in `builtins` (the only mapped ones are `str` and `bytes`) gets
  no method-constructor branch at all. This extends C71 from builtins methods to
  every method. `builtins.str.format` has 786 non-builtins method constructors
  over 371 owner classes, which gives 3,839 typed anchors and 4,187 constructor
  anchors. Its body alone grows from 325 KB to 5.9 MB (`probe-6/sizes.py`).
- **`c`: compact layout.** The same anchors, grouped per guard module:
  - one typed branch pair per receiver type, with an `either` over the method
    names it anchors;
  - one assigned branch pair per set of qualified constructors that anchor the
    same names;
  - one chained branch pair over every (constructor, name);
  - one own-right-hand-side exclusion `$X = R.$P6N(...)` instead of one per name.

## Results

Scoring: recall.py TOTAL lines from `make regress-python`, map `maps/python.yaml`.
"Over" is over-match. "ss fns" is the `compose.py source-sink` function count.
"Scan s" is the wall time in seconds of the one timed scan.

| variant | pip found / 1339 | pip recall | pip points | pip over | pip precision | borg found / 1358 | borg recall | borg points | borg over | borg precision | ss fns pip / borg | scan s pip / borg | rules bytes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| v0 HEAD | 1236 | 92.3% | 1388 | 123 | 91.1% | 1273 | 93.7% | 1526 | 224 | 85.3% | 19 / 34 | 67.3 / 89.2 | 1,982,650 |
| v1 Fix 1 | 1236 | 92.3% | 1364 | 99 | 92.7% | 1273 | 93.7% | 1467 | 165 | 88.8% | 19 / 34 | 57.3 / 80.5 | 1,790,867 |
| v2 Fix 2 | 1213 | 90.6% | 1355 | 113 | 91.7% | 1270 | 93.5% | 1505 | 206 | 86.3% | 18 / 34 | 696.9 / 853.6 | 22,251,346 |
| v12 both | 1213 | 90.6% | 1331 | 89 | 93.3% | 1270 | 93.5% | 1451 | 152 | 89.5% | 18 / 34 | 524.7 / 654.3 | 19,434,377 |
| v12b both + `b` | 1213 | 90.6% | 1331 | 89 | 93.3% | 1270 | 93.5% | 1451 | 152 | 89.5% | 18 / 34 | 110.9 / 158.6 | 5,788,542 |
| v12bc both + `b` + `c` | 1213 | 90.6% | 1331 | 89 | 93.3% | 1270 | 93.5% | 1451 | 152 | 89.5% | 18 / 34 | 85.6 / 109.5 | 3,568,338 |

- **Engine errors.** None in any regress or timed scan (`.errors | length` = 0),
  because both run with `--timeout 0`.
- **`wheel.py:274` `console = console.copy()`.** In v0 and v1 it yields two
  `pathlib.Path.copy` points (file-read, file-write). In v2, v12, v12b and v12bc
  it yields none.
- **source∩sink functions.**
  - Fix 1 does not change the function lists.
  - Every Fix 2 variant removes exactly one pip function,
    `src/pip/_internal/operations/install/wheel.py:268 get_console_script_specs`.
    Its only sink was that invented `Path.copy` point.
  - The borg list is unchanged in every variant (`probe-6/ss_diff.sh`).
- **Rule bytes** are for `rules/python/*.yaml`; the per-role split is in
  `results/<v>/sizes.txt`.
- **Scan timing.** v1 scanning faster than v0 is partly run-to-run variation,
  because each time is a single run. Fix 1 removes rule text (rules are 10%
  smaller) and adds nothing.

### `make check` per variant

| variant | unit | test-rules | cause |
|---|---|---|---|
| v1 | OK | 69/70: `poi-source.py` | Fix 1: hand annotations of rules that no longer fire |
| v2, v12 | 1 failure | 68/70: `poi-source.py` and generated `poi-propagator/01.py` | see below |
| v12b, v12bc | 1 failure | 69/70: `poi-source.py` | as v2, without the timeout |

The causes, measured by `probe-6/fixture_diff.py` (the engine run on each hand
fixture with `--timeout 0`, compared with its annotations):

- **Unit test.** `C44MethodConstructorGuard.test_a_method_constructor_matches_in_a_file_importing_its_module`
  fails under every Fix 2 variant, because `tests/python/shapes/method_ctor_guarded.py`
  calls `db.cursor()` on an untyped `db`. The variant needs `db: sqlite3.Connection`
  on both functions.
- **Generated fixture (v2 and v12 only).** It fails on the per-rule timeout, not
  on a wrong match. `test-rules.sh` runs `scan --test` with the default 5 s
  per-rule timeout. `builtins.str.format` and `builtins.str.format_map` (5.9 MB
  and 6.0 MB rule bodies) time out on the fixture: 2 Timeout errors in 18.2 s.
  With `--timeout 0` both rules fire 5 times each, with 0 errors, in 26.8 s
  (`probe-6/fixture_timeout.sh`). Flag `b` removes the failure.
- **Hand fixture annotations** that no longer fire, all in
  `tests/python/poi-source.py`:
  - Fix 1: `io-IOBase-read` and `io-RawIOBase-read` on L19, L25, L31 and L36
    (`open(p).read()` and the `fh.read()` variants), and `io-IOBase-read` and
    `typing-IO-read` on L44 (`x: http.client.HTTPResponse`; HTTPResponse
    overrides `read`). v1 also loses `io-IOBase-read` and `io-RawIOBase-read`
    on L52.
  - Fix 2: on L52 `r.open(n).read()` (untyped `r`), `io-FileIO-read`,
    `io-IOBase-read`, `io-RawIOBase-read`, `io-TextIOBase-read` and
    `typing-IO-read`. `BufferedIOBase-read` and `ZipFile-read` stay, because
    they fire by name (`via: import`).
  - No unexpected finding appeared in any hand fixture.

With exactly those changes (`probe-6/fixtures_12.diff`: the removed annotations
and the two `db` annotations), `PROBE6=12bc make generate && make -k check`
passed: unit OK, test-rules `passed=70 failed=0`. The fixture edits were then
reverted in the worktree.

### Per-entry changes vs v0 (recall.py rows; found / extra)

**v1, Fix 1.** No found change on either corpus.

| corpus | api | role | extra |
|---|---|---|---|
| pip | `io.IOBase.read` | source | 9→0 |
| pip | `io.IOBase.write` | sink | 4→0 |
| pip | `io.RawIOBase.read` | source | 9→0 |
| pip | `io.TextIOBase.readline` | source | 2→0 |
| borg | `io.IOBase.read` | source | 16→0 |
| borg | `io.IOBase.write` | sink | 18→0 |
| borg | `io.RawIOBase.read` | source | 14→0 |
| borg | `typing.IO.read` | source | 16→14 |
| borg | `typing.IO.write` | sink | 18→9 |

**v12, both fixes (v12b and v12bc identical).**

pip:

| api | role | oracle | found | extra |
|---|---|---|---|---|
| `logging.Logger.debug` | sink | 96 | 77→57 | |
| `logging.Logger.warning` | sink | 94 | 85→82 | |
| `pathlib.Path.copy` | sink | | | 2→0 per label |
| `pathlib.Path.replace` | sink | | | 6→0 |
| `io.IOBase.read`, `io.IOBase.write`, `io.RawIOBase.read`, `io.TextIOBase.readline` | | | | as v1 |

borg:

| api | role | oracle | found | extra |
|---|---|---|---|---|
| `builtins.str.format_map` | propagator | 2 | 1→0 | |
| `io.TextIOBase.read` | source | 5 | 4→2 | 10→10 |
| `io.BufferedIOBase.read` | source | | | 35→33 |
| `io.BufferedIOBase.write` | sink | | | 8→7 |
| `io.BufferedWriter.write` | sink | | | 4→3 |
| `io.FileIO.read` | source | | | 14→12 |
| `io.IOBase.read` | source | | | 16→0 |
| `io.IOBase.write` | sink | | | 18→0 |
| `io.RawIOBase.read` | source | | | 14→0 |
| `io.RawIOBase.write` | sink | | | 9→8 |
| `io.TextIOBase.write` | sink | | | 7→6 |
| `pathlib.Path.replace` | sink | | | 2→0 |
| `typing.IO.read` | source | | | 16→12 |
| `typing.IO.write` | sink | | | 18→8 |

**v2, Fix 2 alone.** The same found changes as v12. The extra drops on `Path.copy`
and `Path.replace` are the same; the io entries drop only by the Fix 2 part (for
example borg `io.IOBase.read` 16→14).

The `pathlib.Path.replace` over-matches Fix 2 removes are all `str.replace`
self-assignments matched through the name-only `$R.replace(...)` constructor:
`url = url.replace("git+", …)` in pip `vcs/git.py:521`, `path = path.replace(os.path.sep, "/")`
in pip `wheel.py:232`, and `path = path.replace(":", "", 1)` in borg `helpers/fs.py:324`.
Full lists are in `results/<v>/compare.txt` and `*.recall.txt`.

### True sites Fix 2 loses (identical in v2, v12, v12b, v12bc)

**pip, 23 sites, all one cause.** `logging.Logger.debug`: 12 in
`index/package_finder.py` (L81, 98, 293, 319, 358, 813, 859, 947, 1070, 1077,
1085, 1093) and 8 in `network/auth.py` (L90, 97, 294, 371, 381, 387, 394, 407).
`logging.Logger.warning`: 3 in `network/auth.py` (L200, 296, 567), for example
`logger.debug("Found link %s, version: %s", link, version)`.

The receiver is `logger = getLogger(__name__)`, where `getLogger` is pip's own
wrapper, imported with `from pip._internal.utils._log import getLogger` in
package_finder.py and with `from pip._internal.utils.logging import getLogger`
in auth.py. That wrapper returns a `VerboseLogger` (a `logging.Logger` subclass),
through `cast(VerboseLogger, logging.getLogger(name))` in `utils/_log.py`.

v0 reached these sites only through the name-only method constructor
`logging.Manager.getLogger`: `$X = $R.getLogger(...)` matched the from-imported
bare call, and the v0 points carry the binding `{"$R": "getLogger", "$X": "logger"}`.
A name-only branch was right here by coincidence. No one-level shape of
`logging.Manager` reaches a corpus function, so the anchored branch cannot.

**borg, 3 sites.**

- `io.TextIOBase.read`, `src/borg/security.py:97` `type = fd.read()` and `:119`
  `previous_location = fd.read()`. The receiver comes from
  `with self.key_type_file.open() as fd:` (and `self.location_file.open()`). The
  method constructor `pathlib.Path.open` sits on an attribute `self.key_type_file`
  (`self.dir / "key-type"`). That attribute is neither typed nor assigned from a
  Path constructor inside the function, so the anchored branch cannot reach it.
- `builtins.str.format_map`, `src/borg/helpers/parseformat.py:473`
  `lambda match: match.group(1).format_map(mapping)`. The method constructor is
  `re.Match.group`, and its receiver `match` is an untyped lambda parameter. This
  site is lost in v2 as well as in v12b, so the builtins-owner flag `b` costs
  nothing beyond Fix 2 itself.

Fix 2 loses no site in any other way. Points bound by `$R` that survive Fix 2
are anchored as intended. For example borg `helpers/fs.py:456` `fd.write(…)` is
reached through `path_obj = Path(path)` and then `with path_obj.open("r+b") as fd:`
(`probe-6/mctor_points.py`). Some of those points are still extras, because
`Path.open` has a union return, which neither fix addresses.

## Recommendation (judgement, separate from the measurements)

*Item 2 is superseded by § "Addendum: v1+2s" below, which measured a narrower
Fix 2 that keeps every true site. Items 1, 3 and 4 stand as written.*

1. **Adopt Fix 1 as specified.** It loses no true site on either corpus. It
   removes 24 over-match points on pip and 59 on borg, and every removed point
   was the `io.IOBase`/`io.RawIOBase`/`typing.IO` mis-id that slice 13 described.
   The rules get 10% smaller, and scan time does not grow. It follows the
   oracle's own rule (C63(1): the nearest declaring class in the MRO). The cost
   is the annotation removals in `poi-source.py` listed above. The remaining
   `io.*` extras (for example `io.FileIO.read` and `io.BufferedIOBase.read` on
   `open(p).read()`) come from C44's union and overload returns (`open` returns
   TextIOWrapper|BufferedReader|…|FileIO), not from overrides. They need a
   separate decision.
2. **Adopt Fix 2 only in its v12bc form, and only if the recall trade is
   accepted.** It removes the invented source∩sink function (pip
   `get_console_script_specs`), the `str.replace`/`dict.copy` self-assignment
   over-matches, and 10 more pip and 13 more borg over-match points on top of
   Fix 1. It costs 23 pip and 3 borg true sites: pip recall 92.3% → 90.6%,
   borg 93.7% → 93.5%.
   - All 23 pip losses reached the site through a name-only coincidence (a
     corpus function named `getLogger`), which is exactly the unsound mechanism
     Fix 2 removes. Keeping them would mean keeping name-only method constructors.
   - Fix 2 as literally specified (v2/v12) is not viable: 7–10× the scan time
     (525–854 s per corpus), 19–22 MB of rules, and a test-rules timeout.
   - Any adoption should carry the two cost rules measured here, which change no
     point on either corpus:
     - **(b)** a C71 extension: no method constructor for a `builtins` owner,
       because `str` alone draws 786 of them;
     - **(c)** the compact per-guard layout: 3.6 MB of rules and 1.2–1.3× v0's
       scan time.
3. **Rule text for the C44 amendment.** It would read: "a member's receiver
   classes are `T` and each public subclass whose MRO resolves the member to `T`
   (C3 over `bases=`). A method constructor `U.n` counts only through a receiver
   typed as a receiver class of `U.n`, or assigned from, or chained on, a
   non-method constructor of `U`, under `U.n`'s module guard. An assignment never
   matches its own right-hand side. A `builtins`-owned member has no method
   constructor."
4. **Not measured here.** Untested options for recovering the lost sites:
   - A name-only branch kept for method names that are distinctive in the
     surface. `getLogger` would qualify, `copy` and `replace` would not. This was
     slice 13's "dropped for generic names" candidate, and it would reopen the
     name-only class of error.
   - Python type facts in an overlay, the D21 analogue, which would reach
     `logger = getLogger(...)` through the wrapper's return annotation.

   Neither was run. Both need their own measurement before a decision.

## Addendum: v1+2s, Fix 1 plus a narrow Fix 2

The coordinator asked for this variant after the report above was written. The
setup, worktree and scripts are the same (`probe-6/narrow.sh`). The flags are
`PROBE6=1s` and `PROBE6=1sb`.

**The rule ("2s").** Method-constructor branches stay name-only, as at HEAD: any
`$R`, plus the module import guard. The assignment branch
(`$X = $R.n(...)` / `with $R.n(...) as $X:`, then `use($X)`) gains one
`pattern-not-inside: $X = $R.n(...)` per method name `n`. `$X` and `$R` are
already bound, so the clause removes only a use that lies inside the very
assignment that binds `$X`. `metavariable-comparison` was not needed and was not
tried. On `probe-6/mini/t.py` (`MINI_VARIANTS="1 1s 1sb" mini/run.sh`),
`console = console.copy()` stops matching `pathlib.Path.copy`. The untyped
`db.cursor()` and `console.exists()` still match, as they do at HEAD.

**"+b"** is the v12b rule applied to the narrow fix: a member owned by
`builtins` (mapped: `str`, `bytes`) gets no method-constructor branch.

| variant | pip found / over / precision | borg found / over / precision | ss fns pip / borg | scan s pip / borg | rules bytes |
|---|---|---|---|---|---|
| v1 (for reference) | 1236 / 99 / 92.7% | 1273 / 165 / 88.8% | 19 / 34 | 57.3 / 80.5 | 1,790,867 |
| v1+2s | 1236 / 90 / 93.4% | 1273 / 164 / 88.8% | 18 / 34 | 64.3 / 97.3 | 1,910,473 |
| v1+2s+b | 1236 / 90 / 93.4% | 1272 / 164 / 88.8% | 18 / 34 | 42.7 / 54.1 | 1,372,008 |

Recall is 92.3% on pip and 93.7% on borg for both variants. Points: pip 1355,
borg 1466 (v1+2s) and 1465 (+b). Engine errors: 0 in every scan. Each scan time
is a single run.

**What changes against v1** (`BASE=v1 probe-6/compare.py`):

- **`wheel.py:274` `console = console.copy()`.** Gone: both `pathlib.Path.copy`
  labels. pip's source∩sink list loses exactly `wheel.py:268 get_console_script_specs`,
  as it does under the full Fix 2. borg's list is unchanged.
- **`pathlib.Path.replace` self-assignments.** All gone:
  - pip `vcs/git.py:521` and `:523` (`url = url.replace(...)`);
  - pip `wheel.py:232`, `req/req_install.py:690` and `locations/__init__.py:92`;
  - borg `helpers/fs.py:324`.
- **Name-only extras that remain.**
  - pip `locations/__init__.py:96` `unpatched.replace(...)`: the receiver was
    bound on L95 by `unpatched = platlib.replace(...)`, a different variable.
  - borg `helpers/parseformat.py:582`: a chained `text.replace(...).replace(...)`.
  - pathlib extras: pip `Path.replace` 6→1, borg 2→1.
- **The pip logger sites.** All 23 kept. pip found is 1236, as in v1.
- **True sites lost against v1.**
  - v1+2s: none.
  - v1+2s+b: one, borg `src/borg/helpers/parseformat.py:473`
    `lambda match: match.group(1).format_map(mapping)` (`builtins.str.format_map`).
    It was reached through the name-only method constructor `re.Match.group`
    on an untyped lambda parameter, which (b) removes. Under the anchored Fix 2
    it was lost anyway. Under the narrow fix it is lost only because of (b).
- **`make check`.**
  - Unit tests pass in both variants: 174, OK. The C44 shape fixture still
    matches, because the branches stay name-only.
  - test-rules fails only on `tests/python/poi-source.py`, and the failures are
    exactly v1's Fix 1 annotation removals. `probe-6/fixture_diff.py` gives an
    output identical to v1's for both variants.
  - Nothing is needed for the narrow fix itself.

### Recommendation, revised (judgement)

- **Adopt v1+2s.** It removes the invented source∩sink function and every
  self-assignment over-match seen here. It keeps all the recall that the anchored
  Fix 2 lost (the 23 pip logger sites and the 2 borg `security.py` reads). Its
  rule size and scan time are close to v1's.
- **The name-only unsoundness stays.** A method-constructor name can still bind
  an unrelated receiver when the use comes after the assignment, as at pip
  `locations/__init__.py:96`. The anchored v12bc is the stricter alternative and
  costs 26 true sites. It remains the option if name-only method constructors
  are to go entirely.
- **Treat (b) as a separate call.**
  - It saves 28% of the rule bytes (1.91 MB → 1.37 MB), and the one timing
    measured 33–44% less scan time.
  - It costs one borg `format_map` site that only a name-only branch reached.
  - With the narrow fix, the full rule set is only 1.9 MB, so (b) is optional.
  - I would take it only if scan time becomes the constraint as the map grows.
