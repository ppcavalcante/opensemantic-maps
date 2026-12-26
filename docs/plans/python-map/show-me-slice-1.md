# Slice 1 done: the pinned mypy resolves a fixture corpus to public stdlib ids

## Delivered

A Python oracle now exists. `oracle.py --root --files --platform` runs mypy 2.3.1, pinned by hash and built from its sdist, over a listed set of files. For each site it prints one tab-separated line `<id> <form> <file> <line>`, where the form is `call`, `write`, `value` or `ref`. It also prints `#file` lines and `#count any` / `#count unchecked` lines. The code is new, and no existing signature changed. The Makefile gains targets, and `check` now runs `unit` too. Go output is unchanged.

```diff
 tools/oracle/python/
+  requirements.txt      mypy 2.3.1 sdist-only hash + hashed deps
+  resolve.py            check_pins, build (sole Options constructor), Resolver.site_id
+  oracle.py             CLI --root --files --platform
 tests/tools/
+  test_resolve.py       T11, T13, T14, T15, T31, confinement and --files cases
+  test_oracle_invariants.py   T30
+tests/python/oracle/{basic,unchecked}/
+docs/plans/python-map/controls/unsafe/tools/oracle/python/c49_*.py
                        one file per C49 name
 Makefile              + unit (check = validate drift unit test), + oracle-venv,
                       + oracle-test (fails closed without mypy), clean removes .venv-oracle
 .gitignore            + .venv-oracle/
```

These lines are asserted by the passing tests. They are quoted from the tdd lines; the evidence has no captured run of the oracle on `basic/`.

```text
json.loads  call   app.py  5
sys.argv    ref    app.py  34
sys.argv    write  app.py  47      (for-target)
sys.argv    write  app.py  48      (augmented write)
#file  -  b/conftest.py  1       (two files with the same module name, each checked)
```

The reviews forced these changes:

| Review finding | Now |
|---|---|
| Unlisted `.pyi` stubs were read, including through a symlink out of the corpus | Reads are confined by `_Confined` to the common real-path directory of the listed files, the pinned typeshed stdlib and the mypy-extensions stub. Round 4 ran six routes under an audit hook and found no read outside those. |
| The working directory was on the search path | mypy runs from an empty temporary working directory, with a fresh `mkdtemp` cache and `python_executable=None` |
| `--files` accepted `..`-through-symlink (round 2), and two symlink routes widened the root to `/` (round 3) | `--files` takes only plain relative paths whose real path is inside `--root`. The confinement root is computed from real paths. |
| Zero-work run exited 0; `oracle-test` passed without mypy | Exit 2 on a bad, missing, out-of-root, NUL or non-UTF-8 entry, or when no file was checked. Exit 1 with one stderr line on an unlisted in-root stub blocker or a mypy internal error. `oracle-test` fails closed. |

The `--files` real-path guard was planned for slice 4 (04-slices.md) and landed here.

## Proof

| Promise | Witness | Observed |
|---|---|---|
| T11, T13, T14, T15 (`any`, `unchecked`), T30, T31 pass | `make oracle-venv oracle-test` | `Ran 28 tests in 35.056s` / `OK`; all 28 `ok` under `.venv-oracle`, none skipped |
| Fails closed without mypy | `make oracle-test ORACLE_PY=.venv/bin/python` | `error: no mypy in .venv/bin/python — run make oracle-venv`, Error 1 |
| Go output unchanged | `make check` | `passed=57 failed=0 no-fixture=0`; no diff in `rules/`, `tests/go*`, `coverage/`, `maps/` |
| Reviews | security, code-review over 4 rounds | security=CLEAR (round 4), code-review=SHIP |

Before the fix, the fail-closed test printed `OK (skipped=9)` with exit 0; after it, `FAILED (errors=1)` and `make oracle-test` Error 1. Every other test also records a red line: a stub `NotImplementedError`, a failed assertion, or a mutation. The exception is `test_crlf_list_is_read`: it never went red on its own, so the code reviewer made it fail by mutation (`newline=""`).

Evidence limit: T31 needs network on every `oracle-test`. Two defensive paths are untested: the `_Confined` ENOENT refusal, and SystemExit->RuntimeError (mutation-checked in round 1).

## Limits

Carried to slice 4:
- **Decision needed before C36's exit 3:** dunder members such as `threading.Thread.__init__` resolve to NotInSurface.
- There are no `shadowed`, `removed-module` or `not-in-surface` counts yet, and no `--receiver-forms`.
- A stdlib-named `.py`/`.pyi` in the corpus hides sites without any count.
- `super()` calls are not resolved.
- A file whose only blocker is `from .. import x` beyond the top level exits 1 with "blocking error outside the listed files" instead of counting `#count unchecked`.

Also:
- Files that share a module name are checked in separate builds. Imports between those builds resolve to Any, and they are counted as `any`.
- Blocked files cost quadratic time: 30 files take 4.5 s.
- The mypy-extensions stubs are pinned by the sdist hash, but `TYPESHED_SHA256` does not cover them. Slice 2 can widen the digest.

Recorded ways mypy 2.3.1 differed from the design include:
- it writes `cache_dir` even with `incremental=False`;
- `MYPYPATH` is read directly;
- `.pyi` is followed under `follow_imports=skip`;
- the working directory is on the search path;
- `python_executable` pulls in site-packages;
- a blocker stops the whole build.

## Next

Slice 2 builds the committed Python surface. `make surface-python` writes `coverage/python-api-surface.txt` from the pinned typeshed for three platforms plus the removed modules. It uses `resolve.build` and `check_pins` from this slice. Its witness is T9, T10 and `grep -c 'aliases=.*os.path.join'` printing at least `1`.

## Recommendation

Continue to slice 2. The witness passed, the reviews ended CLEAR and SHIP, and Go is unchanged. The dunder decision is not needed until slice 4, but it is the one open decision this slice raises.

Slice 1 complete, commit `27bb5e2` on `python-map` (pushed). Gates 1-4 approved; slices 2-18 open.

Sources: evidence/slice-1.md (diff, witness, tdd lines, reviews, mypy deltas, carried items); 04-slices.md (Slice 1 and 2 rows, `### Slice 1 interfaces`, `### Slice 4 interfaces`); 00-status.md (proof line).

Continue to Slice 2 (the committed Python surface), or what should change?
