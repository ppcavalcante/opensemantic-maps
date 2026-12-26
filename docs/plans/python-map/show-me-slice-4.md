# Slice 4 done: oracle safety counts, receiver forms, reachable private classes

## Delivered

The oracle used to drop some stdlib sites without a trace: names with no public id, dunders, private names, reads typed through a stdlib `__getattr__`, and `super().x`. Each of these now becomes an id row or a `#count` line. Q17 is in: 164 reachable private classes and their 730 members are now surface items, so `os.environ.get` resolves (`os._Environ.get`: 18 sites in pip, 82 in borg). On pip and borg, `not-in-surface` is 0 and every emitted id is in the surface. `--receiver-forms` writes the guarded/unguarded table that slice 5 reads.

```diff
~tools/oracle/python/oracle.py    new #count categories: dunder, private-name, ambiguous,
                                  not-in-surface (a silent drop before this slice)
                                  shadowed = a stdlib-named import resolved to a file other
                                  than its stub; resolved nowhere stays any (F5)
                                  any also covers a read through a stdlib __getattr__
                                  visits super().x
                                  --receiver-forms <tsv> (C47): 5th column guarded/unguarded
                                  --files guard requires isprintable() (F6)
~tools/oracle/python/resolve.py   Q17 reachability: returns= naming private classes, new type= detail
                                  non-identifier member names filtered (-redefinition gone)
                                  is_stub_of: stdlib only when the real path is its own pinned stub (F1)
                                  read_versions moved here from surface_python.py
                                  Resolver + all_items, module_of, is_stdlib, shadows, shadowed, reachable
~build/surface_python.py          `# package` lines for private modules that own reachable classes
~coverage/python-api-surface.txt  regenerated: 21,645 -> 22,396 items (+894, -143 -redefinition)
+tests/tools/test_oracle.py       T12, T15-T18, T21 oracle case, receiver forms, super(), every security finding
~tests/tools/test_surface.py      the Q17 items; no -redefinition ids
~tests/tools/test_corpus.py       slice-3 file, fixed by the main agent: runs corpus.py with .venv/bin/python (C57)
```

Fixtures under `tests/python/oracle/`: `anytype`, `canary`, `forms`, `platform`, `removed`, `shadow`, `super`, `symlink`, `typeshed_link`, `unloaded`, `annotated`, `assigned`, `typecheck_only`, `override`, `q1_type_checking_else`, `q2_subclass_store`, `q3_factory_store`, `q4_closure_store`, `r1_classvar`, `r2_field_init_false`.

Slice 4 touched more files than its row listed, for two reasons:
- Q17 added `build/surface_python.py`, the surface file and `test_surface.py`.
- `test_corpus.py` is a two-line fix in a slice-3 file. Under `make oracle-test`, slice 3's test ran `corpus.py` with `.venv-oracle`, which has no PyYAML, so 18 tests failed. This slice's witness depends on that test, so the main agent fixed it locally.

The existing oracle options (`--root`, `--files`, `--platform`) are unchanged, and the new flag does not change stdout (`test_stdout_is_unchanged_by_the_flag`). The surface file gains `type=` details (a comma list, like `returns=`) and `# package` lines for private modules.

Surface after the slice: 164 reachable private classes with 730 members (154 and 676 on linux at 3.14; probe-4 estimated about 150 and 622, and the difference is the transitive closure). 8,694 lines carry `type=`, 167 `returns=` fields name a private class, and no `returns=`, `type=` or `bases=` points at a missing id.

Differences from the design, recorded in the evidence:
- C36 gains `dunder`, `private-name` and `ambiguous`.
- `not-in-surface` cannot be reached by any fixture on the current surface, so its test calls the classifier directly.
- `shadowed` also covers Any sites in a file that imports a live stdlib module which mypy found in the corpus and skipped. Precedence: shadowed > removed-module > any.
- Receiver-form rows are written for member sites only, and `any` rows (id `-`) are always unguarded.
- Guards come from the resolver's own walk. A reachable private class is guarded by its own module, so `hashlib.md5().hexdigest()` is unguarded (`_hashlib`).

## Proof

| Promise | Witness (main agent, after the last fix) | Observed |
|---|---|---|
| T12, T15-T18, T21 oracle case pass | `make oracle-test` | `Ran 104 tests in 231.280s / OK (skipped=1: test_corpus's APFS non-UTF-8 case)` |
| Go output unchanged | `make check` | `--- passed=57 failed=0 no-fixture=0 ---` |
| Surface is reproducible | `make surface-python` twice | byte-identical, `22396 items (linux 21512, win32 20642, darwin 20944)` |
| No site is lost on real corpora | oracle on pip and borg (linux), `corpus.py files` lists | table below: `not-in-surface` 0, ids not in the surface 0 |

Examples of the check that failed before and passes now:
- T9 went red with `KeyError: 'os._Environ'`.
- F1 went red with `Lists differ: ['#count\tany\tapp.py\t3'] != ['#count\tshadowed\tapp.py\t3']`.

T12, T18 and T21 test behaviour from earlier slices, so their reds were seen only under a temporary mutation of `resolve.py`. Each mutation was reverted and the file compared back byte for byte. Three tests had no observed red: `test_stdout_is_unchanged_by_the_flag`, `test_local_other` and `test_any`.

| Oracle, linux | pip | borg |
|---|---:|---:|
| site rows | 5,718 | 6,411 |
| ids not in the surface | 0 | 0 |
| any | 735 | 2,710 |
| dunder | 64 | 37 |
| private-name | 12 | 2 |
| removed-module | 17 | 0 |
| not-in-surface | **0** | **0** |
| shadowed / ambiguous / unchecked | 0 / 0 / 0 | 0 / 0 / 0 |

Compared with probe-4, site rows rose by 58 in pip and 106 in borg, as predicted. The pip and borg output stayed byte-identical to the first post-Q17 run through all four security fix rounds (`cmp` after each).

The security review took 5 rounds and ended CLEAR:

| Round | Verdict | Findings and outcome |
|---|---|---|
| 1 | FIX FIRST | **F1 (MAJOR, TM3):** a corpus symlink into typeshed made `subprocess.run` a silent `any`, and the `shlex.pyi` variant produced a made-up id, `subprocess.split`. F2: a test that could not go red. F3: `shadowed` is counted eagerly. F4: a bare class annotation hid a stdlib call (this predates slice 4). F5: Any sites were labelled `shadowed`. F6: the `--files` guard accepted tabs. F1, F2, F5 and F6 were fixed; F3 was kept by decision |
| 2 | FIX FIRST | The F4 fix introduced N1 (an invented site when the annotated name is assigned) and N2 (a call still hidden behind a `TYPE_CHECKING`-only method). N3 was recorded by decision |
| 3 | FIX FIRST | B1: stores from a subclass, factory or closure still invented a site. B1b: `TYPE_CHECKING` with a runtime `else` did the same. The router flagged `sf-security-review -> engineering : rework x3`, and the approach changed (below) |
| 4 | FIX FIRST | B1 and B1b fixed. C1 (a valueless `ClassVar`) and C2 (`field(init=False)` with no default) still hid the call |
| 5 | CLEAR | C1 and C2 fixed. A regression fixture of neighbouring cases (`exS1`) matches runtime, and the earlier fixtures are unchanged |

Three patch rounds on the bare-annotation problem each closed one edge case and opened another. So the main agent stopped guessing whether a corpus annotation creates an attribute. When the first declaration in the MRO is one that may be absent at runtime, and a later stdlib class declares the same name, the site is counted as `#count ambiguous` with no id. The store scan was deleted. Under this rule the oracle does not invent a site and does not silently hide one.

**The CLEAR depends on the scope rule the main agent set for rounds 3-5**, as in slice 3. An issue blocks only if both of these hold:
- a hostile corpus can trigger it by itself;
- it makes the oracle run corpus code, read outside its confinement, corrupt the TSV, or hide or invent a stdlib site in code that is not deliberately evading static analysis.

Evidence limits:
- The oracle and receiver-form tables are for linux only.
- One test is skipped on darwin (APFS refuses a non-UTF-8 name).

## Limits

These items were recorded as out of scope. The CLEAR does not say they are fixed:
- **N3:** a corpus `.pyi` that is not in the file list overrides its own `.py`.
- **exR3:** a class *variable* that exists only under `TYPE_CHECKING` hides the call.
- **exR4:** a method assigned on an instance (`p.communicate = mine`) is reported as the stdlib method. The oracle did the same before slice 4.
- **Computed names**, for example `getattr(subprocess, "r" + "un")`.
- **F3:** `shadowed` fires more eagerly than runtime import rules do. The site stays visible as a count.
- **The `--receiver-forms` path:** `open(…, "w")` follows a symlink if an operator points the path inside a corpus tree. This is the operator's choice.
- **The deleted temp directory:** mypy's search path keeps the deleted temporary working directory. Recreating it needs local write access, and `_Confined` blocks reads there anyway.

Still not counted:
- A read that mypy reports as an attribute error, with no `__getattr__` behind it, produces no count (for example borg's `logging.Logger.json`).
- Probe-4 also found member reads on a receiver with no class type: pip 113, borg 56. The slice 4 evidence does not say whether these are now counted.

Carried items:
- To slice 8: `recall.py` must list the new `#count` categories in its TOTAL suffix.
- To slices 10-17: the C50 group sizes must be re-measured against the 22,396-item surface.
- Design text (03-program-design.md L258, C17, `check_pins`, and the C28 alias rule) was refined in slices 2 and 4. The evidence files record the actual rules.

## Next

Slice 5 is the feasibility decision (C20, C53) and a hard stop, reviewed by red-team. It produces evidence only and no product code. Nothing in `make` calls it.

```diff
+docs/plans/python-map/evidence/feasibility.py       throwaway script, run with .venv-oracle
+docs/plans/python-map/evidence/feasibility-probes/  hand-written Opengrep rules and fixtures
+docs/plans/python-map/evidence/feasibility-1.md     states GO or STOP by the C53 rule
```

Planned witness, not run yet: `feasibility.py` prints, per corpus, `ctor+typed=<x>% +import=<y>%`, a match/no-match line for each T7 fixture line, and the corpus precision of each probed member name. The run needs:
- the pinned engine at `../opengrep/bin/opengrep` (or `OPENGREP_BIN`);
- the repo's `.venv` for `corpus.py`, and `.venv-oracle`;
- pip and borg, verified.

**GO** only if, on each corpus, the `ctor`+`typed`+`import` ceiling is at least 90%. `import` counts only names whose corpus precision is at least 90% wherever they have at least 10 points. **On STOP, the plan halts and Gate 1 reopens with the user before any Go-visible change.** Slice 6, the first change to Go outputs, starts only after GO.

Early signals from slice 4 that slice 5 (T26) will face:
- borg's `any` share is about 30% of its sites, against about 11% for pip.
- Members owned by `builtins` can never be import-guarded, because nothing imports `builtins`. They are 1,867 of 3,673 pip member rows and 1,813 of 5,354 borg member rows, and most of the unguarded `local-other` rows.
- Reachable private classes are guarded only by their private module.

Receiver forms on linux (guarded/unguarded), the input to slice 5:

| form | pip | borg |
|---|---:|---:|
| any | 0/752 | 0/2,710 |
| attribute | 220/59 | 179/56 |
| construct | 42/70 | 59/53 |
| local-annotated | 21/101 | 5/9 |
| local-ctor | 389/106 | 244/103 |
| local-other | 167/1,264 | 133/1,458 |
| module | 60/29 | 114/32 |
| parameter | 3/0 | 21/22 |
| parameter-annotated | 119/96 | 17/21 |
| return | 3/8 | 0/0 |
| self | 89/75 | 105/13 |

## Recommendation

Continue to Slice 5. The witness passed, and pip and borg have 0 `not-in-surface` sites and 0 ids outside the surface. Go output is unchanged. Security is CLEAR under the stated scope rule, with the out-of-scope items listed above. `--receiver-forms` produces the table that slice 5 needs. Slice 5's GO or STOP decides whether the plan continues past it.

Slice 4 is complete, recorded by router complete-slice, and committed as `3a34a07` on `python-map` (pushed). Gates 1-4 are approved; slices 1-4 are done and 5-18 are open.

Sources: evidence/slice-4.md (Q17, diff summary, surface counts, witness, pip/borg category and receiver-form tables, tdd lines, security rounds 1-5, scope rule, out-of-scope items, differences from the design, carried items); evidence/probe-4.md (the Q17 measurement, the uncounted no-class-type reads); 04-slices.md (Slice 4 and 5 rows, `### Slice 4 interfaces`, `### Slice 5 interfaces`, C52, C53); 00-status.md (slice 4 proof line, Q17 note, the slice 5 hard-stop note).

Continue to Slice 5 (feasibility decision: GO or STOP), or what should change?
