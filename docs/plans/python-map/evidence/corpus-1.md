# Corpus 1: pip and borg at their pins (gate-2-qa N5 re-measured)

Measured 2026-09-24 on branch `python-map` (base `43c9c56`), after `tools/fetch-corpus.sh` cloned both corpora and `tools/corpus.py verify` exited 0 for each:

| Corpus | Pin | Scope (corpus.yaml) |
|---|---|---|
| pip | `892d13b34a20b3244a05d90622bbb5bf8e7ccf46` | `paths: [src/pip/]`, `exclude: [src/pip/_vendor/]` |
| borg | `0dd454d7f8147e901ba8a20ea3fbb14891e4b23c` | `paths: [src/borg/]`, `exclude: [src/borg/testsuite/, src/borg/conftest.py]` |

In the commands, `$S` is a scratch directory, and each file list comes from:

```
.venv/bin/python tools/corpus.py files <c> --refused $S/<c>.refused.tsv > $S/<c>.files
```

Both runs exited 0. Every grep below runs over exactly that list: `cd corpus/<c> && tr '\n' '\0' < $S/<c>.files | xargs -0 grep …`.

## (e) In-scope files and refused paths

| Corpus | In-scope `.py` files | Refused paths | `#` lines in the list |
|---|---|---|---|
| pip | 163 | 0 | 0 |
| borg | 108 | 0 | 0 |

Commands: `wc -l < $S/<c>.files`, `wc -l < $S/<c>.refused.tsv`, `grep -c '^#' $S/<c>.files`.

Cross-check with git alone:
- pip: `git -C corpus/pip ls-files -- 'src/pip/*.py' | wc -l` gives 415, and the same command for `'src/pip/_vendor/*.py'` gives 252. 415 − 252 = 163.
- borg: `git -C corpus/borg ls-files -- 'src/borg/*.py' | wc -l` gives 227, and the same command for `'src/borg/testsuite/*.py'` gives 118. 227 − 118 − 1 (`conftest.py`) = 108.

The file lists contain no `_vendor` path (`grep -c _vendor $S/pip.files` gives 0).

## (b) C19: borg's test layout exists at the pin

`git -C corpus/borg ls-tree --name-only HEAD -- src/borg/testsuite src/borg/conftest.py` prints both `src/borg/conftest.py` and `src/borg/testsuite`. `git -C corpus/borg ls-files -- src/borg/testsuite | wc -l` gives 121 tracked files under the testsuite. None of them is in scope: `grep -c '^src/borg/testsuite/\|^src/borg/conftest.py$' $S/borg.files` gives 0.

## (c) C25: pip's `distutils` use inside scope

The command was:

```
grep -nE '^\s*(import|from)\s+distutils'
```

It finds 10 import lines in 2 files:

| File | Lines | Count |
|---|---|---|
| `src/pip/_internal/locations/__init__.py` | 80, 105, 117, 131, 132 | 5 (4 functions: 131 and 132 are in one function) |
| `src/pip/_internal/locations/_distutils.py` | 22, 23, 24, 25, 49 | 5 |

The expectation of 4 imports in `locations/__init__.py` matches 4 importing functions, not 4 lines: that file has 5 import lines. C25's "the rest in tests" does not hold at this pin. `_distutils.py` is product code inside scope, and it holds 5 more imports.

For all 26 removed modules, the command was:

```
grep -nE '^[[:space:]]*(import|from)[[:space:]]+(aifc|asynchat|asyncore|audioop|cgi|cgitb|chunk|crypt|distutils|imghdr|imp|lib2to3|mailcap|msilib|nis|nntplib|ossaudiodev|pipes|smtpd|sndhdr|spwd|sunau|telnetlib|tkinter\.tix|uu|xdrlib)([.[:space:]]|$)'
```

It finds 10 lines in pip, the same 10 as above, so every one is `distutils`. It finds 0 in borg.

## (a) C7: all 26 removed modules are in mypy 2.3.1's bundled typeshed

`.venv-oracle/bin/python -c "import mypy.version; print(mypy.version.__version__)"` prints `2.3.1`. `T=.venv-oracle/lib/python3.14/site-packages/mypy/typeshed/stdlib`.

- `grep -vE '^\s*#' $T/VERSIONS | grep -E ':\s*[0-9.]+-[0-9.]+\s*$' | wc -l` gives 33: all entries with an upper bound. Their upper bounds are 3.10 (2), 3.11 (5), 3.12 (22), 3.13 (1) and 3.14 (3).
- 27 of those entries have an upper bound of 3.11 or 3.12, so they were removed in 3.12 or 3.13. They are the 26 named modules plus the private `_msi`.
- A loop over the 26 names checked two things for each: that `$T/<mod>.pyi` or `$T/<mod>/__init__.pyi` exists, and that its VERSIONS line matches `:[0-9.]+-3\.1[12]$`. It printed `present with upper bound: 26/26`.

The binhex module (`3.0-3.10`) and `distutils.command.bdist_msi` (`3.0-3.10`) fall outside the 26. Slice 2 loaded 144 removed modules, submodules included (`evidence/slice-2.md`, witness line).

## (d) `# nosec` lines inside scope

The command was:

```
grep -nE '#[[:space:]]*nosec([^a-z]|$)'
```

| Corpus | `# nosec` lines in scope |
|---|---|
| pip | 0 |
| borg | 28 |

C6 recorded 37 lines for borg, measured on a different head. The number depends on the pattern:
- A bare `grep -n nosec` over the same borg scope gives 36 lines. 8 of them are `nanosecond(s)` in comments, which leaves 28 markers.
- `git -C corpus/borg grep -nE '#[[:space:]]*nosec([^a-z]|$)' -- src/borg` gives 32 at this pin. The 4 extra lines are in the excluded testsuite and conftest.

pip has no `# nosec` marker anywhere in the repository: `git -C corpus/pip grep -nE '#[[:space:]]*nosec([^a-z]|$)' | wc -l` gives 0. A bare `git -C corpus/pip grep -n nosec` gives 31 lines, all in `src/pip/_vendor/` and all `nanosec`/`Nanosec` text. The `nosec` floor can be measured only on borg. On pip it would be `0/0 (no markers in scope)`.
