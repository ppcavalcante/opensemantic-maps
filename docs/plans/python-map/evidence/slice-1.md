# Slice 1: tracer bullet (pinned mypy resolves a fixture corpus to public stdlib ids)

Branch `python-map`, base `e2ba4df`. Implemented by one implementation subagent under sf-tdd, over three review rounds.

## Diff summary

New files:
- `tools/oracle/python/requirements.txt`: mypy 2.3.1 as an sdist-only hash, plus hashed dependencies. setuptools, wheel and packaging are installed first, with `--only-binary :all:`.
- `tools/oracle/python/resolve.py`:
  - `check_pins` checks the version, rejects a compiled mypy, and checks the typeshed digest `b695733f…`.
  - `build` is the only constructor of `Options`. It asserts the isolation fields and runs with a fresh `mkdtemp` cache.
    - mypy runs from an empty temporary working directory.
    - A `_Confined` file-system cache limits reads to the common directory of the listed files' real paths, the pinned typeshed stdlib and the mypy-extensions stub.
  - `Resolver.site_id` maps a mypy name to a public id by the C18 rule.
- `tools/oracle/python/oracle.py`: the CLI `--root --files --platform`.
  - It prints `<id> <form> <file> <line>` lines, where the form is one of:
    - `call`: a call, including a bare decorator;
    - `write`: an assignment, augmented assignment, `del`, starred, `with … as` or `for` target, or a subscript store;
    - `value`: a function, method or class used without a call;
    - `ref`: any other read.
  - It also prints `#file` lines and `#count any` / `#count unchecked` lines.
  - It exits 2 when a `--files` entry is not a plain relative path, is missing, or has a real path outside `--root`; when the list is not UTF-8; or when no file was checked.
  - It exits 1, with one line on stderr, on a blocker in an unlisted in-root stub or on a mypy internal error.
- Tests: `tests/tools/test_resolve.py` (T11, T13, T14, T15, T31 and the confinement and `--files` cases) and `tests/tools/test_oracle_invariants.py` (T30).
- Fixtures: `tests/python/oracle/{basic,unchecked}/`.
- Controls: `docs/plans/python-map/controls/unsafe/tools/oracle/python/c49_*.py`, one file per C49 name.

Changed files:
- `Makefile`:
  - `unit` is added, and `check` becomes `validate drift unit test`.
  - `oracle-venv` is added: a two-step install with hashes enforced.
  - `oracle-test` is added. It fails closed when mypy is missing and sets `ORACLE_REQUIRED=1`.
  - `clean` also removes `.venv-oracle`.
- `.gitignore`: adds `.venv-oracle/`.

## Witness

`make oracle-venv oracle-test`
```
Ran 28 tests in 35.056s

OK
```
All 28 tests show `ok` in verbose mode under `.venv-oracle`, and none are skipped.
- `make oracle-test ORACLE_PY=.venv/bin/python` prints `error: no mypy in .venv/bin/python — run make oracle-venv` and exits with Error 1 (fails closed).
- `make check` reports `passed=57 failed=0 no-fixture=0`. There is no diff in `rules/`, `tests/go*`, `coverage/` or `maps/`.

## tdd lines (all rounds)
```
tdd: test_unsafe_c49_names_each_reported — red (mutation: "os.system" removed): AssertionError: (1, 'forbidden import os.system') not found in [] : c49_os_system.py — green: .venv/bin/python -m unittest tests.tools.test_oracle_invariants -v passed
tdd: test_unsafe_forbidden_imports_each_reported — red (mutation: "subprocess" removed from FORBIDDEN): AssertionError: (1, 'forbidden import subprocess') not found — green: same command passed
tdd: test_unsafe_options_outside_build_reported — red (mutation: Options allowed anywhere): AssertionError: (5, 'Options outside resolve.build') not found in [] — green: same command passed
tdd: test_product_clean — red (mutation: `import subprocess` appended to oracle.py): AssertionError: {... 'forbidden import subprocess'} != {} — green: same command passed
tdd: test_safe_controls_clean — red (mutation: `import subprocess` appended to the safe control): AssertionError: {...} != {} — green: same command passed
tdd: test_install_report_every_distribution_hashed / test_installed_distributions_pinned — red: AssertionError: [] is not true : pip reported nothing to install; 'mypy' not found in {} — green: .venv-oracle/bin/python -m unittest tests.tools.test_resolve -v passed
tdd: test_pins_refuse_another_typeshed (+ accept, refuse another mypy) — red: NotImplementedError (check_pins stub) — green: passed
tdd: test_options_invariants_hold_with_mypypath_set — red: NotImplementedError (build stub) — green: passed
tdd: test_site_ids_normalised_linux / _win32 — red: AssertionError: 1 != 0 : oracle.py: not implemented — green: passed
tdd: test_any_and_unchecked_counted — red by mutation (syntax-error recovery removed: CompileError; any count removed: '#count\tany\t…' not found) — green: passed
tdd: oracle-test fails closed without mypy — red: OK (skipped=9), exit 0 — green: FAILED (errors=1); make oracle-test Error 1
tdd: test_forms — red: 'sys.argv\tref\tapp.py\t34' not found — green: passed
tdd: test_forms (union with Any) — red (mutation: `if anyt:` restored): '#count\tany\tapp.py\t41' unexpectedly found — green: passed
tdd: test_forms (for-target and augmented write) — red (mutation: _store calls deleted): 'sys.argv\twrite\tapp.py\t47' / '…48' not found — green: passed
tdd: test_unlisted_stub_symlinked_outside_root_is_not_read — red: 1 != 0 : CompileError …/corpus/evil.pyi Invalid syntax — green: passed
tdd: test_unlisted_malformed_stub_in_root_fails_closed — red: 35 != 1 : Traceback — green: passed
tdd: test_stub_in_working_directory_does_not_replace_stdlib — red (mutation: no chdir, no fscache guard): 'json.loads\tcall\tapp.py\t5' not found — green: passed
tdd: test_missing_entry_exits_2 — red: 0 != 2 — green: passed
tdd: test_listed_symlink_out_of_root_exits_2 — red: 'link.py' not found in '' — green: passed
tdd: test_no_file_checked_exits_2 — red: 0 != 2 — green: passed
tdd: test_same_module_name_each_checked — red: '#file\t-\tb/conftest.py\t1' not found — green: passed
tdd: test_crlf_list_is_read — red not observed (text-mode open normalises \r\n); the code reviewer produced a red by mutation (open with newline="") — green: passed
tdd: test_dotdot_through_symlink_exits_2 — red: 0 != 2 — green: passed
tdd: test_absolute_entry_exits_2 — red: 0 != 2 — green: passed
tdd: test_two_routes_through_a_symlink_do_not_widen_confinement — red: 1 != 0 : blocking error outside the listed files … evilmod.pyi — green: passed
tdd: test_nul_in_entry_exits_2 — red: 1 != 2 : ValueError embedded null character — green: passed
tdd: test_non_utf8_list_exits_2 — red: 1 != 2 : UnicodeDecodeError — green: passed
```

## Reviews

| Round | security | code-review |
|---|---|---|
| 1 | FIX FIRST: unlisted `.pyi` stubs read, including through a symlink out of the corpus (executed); working directory on the search path; install step 1 could build from sdist | FIX FIRST: `oracle-test` passed without mypy; reads emitted as `value`; T30 red lines missing; union-with-Any double count; zero-work exit 0; module-name collision; temp dir leak |
| 2 | FIX FIRST (MINOR): `..` through a symlink passed the `--files` guard (reproduced) | SHIP; MINOR: `for` and augmented `write` untested |
| 3 | FIX FIRST (MINOR): the confinement root was computed from textual paths, and two routes through a symlink widened it to `/` (reproduced) | MAJOR (record only: the red lines existed and were left out of the packet; the reviewer reproduced them) and MINOR (docstring exit-2 list), both fixed |
| 4 | **CLEAR**: the old reproducer plus five other routes, run under an audit hook; no read outside `realpath(--root)`, typeshed or mypy-extensions | none (no code-review subject changed after round 3 apart from the docstring fix) |

## How mypy 2.3.1 differed from the design (recorded for later slices)
- mypy writes to `cache_dir` even with `incremental=False`.
- `python_executable` defaults to `sys.executable`, which adds site-packages, so `build` sets it to `None`.
- `num_workers`, `report_dirs` and `config_file` are checked by `build`.
- `mypy.build.build` reads `MYPYPATH` directly.
- `.pyi` stubs are followed even with `follow_imports=skip`.
- The working directory is on mypy's search path.
- mypy treats `mypy_extensions` as core and reads `typeshed/stubs/mypy-extensions`. That directory comes from the hash-pinned sdist but is not covered by `TYPESHED_SHA256`, which covers stdlib only. Slice 2 can widen the digest.
- A blocking error stops the whole build. The oracle drops the file, counts it `unchecked`, and rebuilds. This makes cost quadratic in the number of blocked files: 30 files take 4.5 s.

## Carried to later slices
- **Slice 4:**
  - the `shadowed`, `removed-module` and `not-in-surface` counts, and `--receiver-forms`;
  - a stdlib-named `.py` or `.pyi` file in the corpus hides sites without any count;
  - dunder members such as `threading.Thread.__init__` resolve to NotInSurface. **A decision is needed before C36's exit 3.**
  - `super()` calls are not resolved;
  - a listed file whose only blocker is a relative import beyond the top level (`from .. import x`) exits 1 with "blocking error outside the listed files" instead of `#count unchecked` (security recheck, round 4).
- **Untested defensive code:** the `_Confined` ENOENT refusal and the SystemExit→RuntimeError conversion. The latter was mutation-checked in round 1.
- Two listed files with the same module name are type-checked in separate builds. Imports between the groups resolve to Any, which is counted.
- T31 needs network on every `oracle-test`.
