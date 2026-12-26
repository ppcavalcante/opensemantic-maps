# Slice 3 done: pinned, verified, scoped corpora and run limits

## Delivered

`corpus.yaml` now pins 9 corpora at full SHAs. pip and borg are new. The 7 existing pins (the Go corpora caddy, filebrowser, gotify, memos and shiori, plus jinja and stapler) are mechanical churn: each is the full SHA of the commit already checked out, so those trees did not change. `corpus.py files` lists pip's 163 and borg's 108 in-scope `.py` files and refuses 0. `limit.py` bounds a child's run. No existing API changed. The only existing tool that changed is `fetch-corpus.sh`, which is now a wrapper.

```diff
+tools/corpus.py            (222 lines) the only reader of corpus.yaml (C29)
                            fetch [NAME...] | verify NAME | files NAME --refused <tsv>
                            --config, --corpus-dir (C57); load() as a library call
+tools/limit.py             (94 lines) --seconds N [--mem-mb M] -- cmd...
~tools/fetch-corpus.sh      exec .venv/bin/python tools/corpus.py fetch "$@"
                            exits 1 when .venv is missing
~corpus.yaml                every pin the full SHA of the same commit (existing 7: mechanical)
                            + pip  892d13b34a20b3244a05d90622bbb5bf8e7ccf46
                                   paths [src/pip/], exclude [src/pip/_vendor/]
                            + borg 0dd454d7f8147e901ba8a20ea3fbb14891e4b23c
                                   paths [src/borg/], exclude [src/borg/testsuite/,
                                   src/borg/conftest.py]
+tests/tools/test_corpus.py T19, T20, the T21 corpus cases, every security finding
+tests/tools/test_limit.py  the T22 limit.py cases, the security findings
+docs/plans/python-map/evidence/corpus-1.md   re-measures gate-2-qa N5 at the pins
```

What each command guarantees:

```text
fetch   clone --no-recurse-submodules, checkout the pin, then verify
        (a corpus that is already present is verified, not skipped)
verify  exit 0 only if: HEAD == pin; `git status --porcelain --untracked-files=all` is empty;
        every `ls-files -v` tag is H; the dir is its own git top level; it is not a symlink
files   verify first; candidates from `git ls-files -s -z` at the pin (C40)
        keep in-scope *.py with index mode 100644/100755
        and raw bytes (hash-object --no-filters, fed as ./<name>) == index blob
        print kept names sorted, never a `#` line
        refused entry -> `#count\trefused-path\t-\t<n>` line in the refused file (C38), never named
        zero in-scope files -> exit 1
every git call: -c core.fsmonitor=false -c core.hooksPath=/dev/null, GIT_* removed, GIT_LFS_SKIP_SMUDGE=1
limit.py: own session; kills and reaps the process group on normal exit, timeout (124),
          SIGINT/SIGTERM/SIGHUP (128+signal); cannot start -> 127; bad limits -> 2
```

Two measured facts contradict the Gate rows. Neither one changes a policy:

| Gate row | Gate said | Measured at the pin | Policy |
|---|---|---|---|
| C25, pip `distutils` | 4 imports, the rest in tests | 10 import lines in 2 files: `locations/__init__.py` L80, 105, 117, 131, 132 and `locations/_distutils.py` L22-25, 49. `_distutils.py` is product code. The "4" matches 4 importing functions, not 4 lines | Unchanged: these sites are counted as `removed-module` and never dropped |
| C6, borg `# nosec` | 37 lines (measured on a different head) | 28 in scope. A bare `grep nosec` also matches "nanosecond" text. 32 over all of `src/borg`; the 4 extra lines are in the excluded testsuite and conftest. pip has 0 markers anywhere | Unchanged: C49's `--allow-empty` already covers a corpus with zero markers. The floor can only be measured on borg |

Also confirmed: borg's `src/borg/testsuite/` (121 tracked files) and `conftest.py` exist at the pin and none of them is in scope (C19). All 26 removed modules have stubs in mypy 2.3.1's typeshed with an upper bound of 3.11 or 3.12 (C7, 26/26). borg imports no removed module.

Differences from the design, recorded in the evidence:
- Beyond the contract: limit.py's signal handling and its 127 and 128+signal exits; `verify`'s top-level, `ls-files -v` and symlink checks; glob and duplicate-name validation; `files` running `verify` first; the byte and mode checks.
- The `.py` suffix filter runs before the refusal checks, so a symlink whose name does not end in `.py` is out of scope, not refused.
- A glob ending in `/` is a directory prefix. Any other glob is matched with `fnmatchcase` against the whole relative path.
- `fetch` writes its progress to stderr.

## Proof

Before this slice the witness could not run, because `tools/corpus.py` did not exist. Most tdd lines record a red, for example T19 `AssertionError: 1 != 2 : ... NotImplementedError`. Two tests had no observed red and were checked by mutation instead. The non-UTF-8-name test is skipped on darwin.

| Promise | Witness (main agent, after the last fix) | Observed |
|---|---|---|
| T19-T22 (corpus and limit cases) pass | `make unit` | `OK (skipped=35)`. 20 of the 21 corpus/limit tests ran; 1 was skipped because APFS refuses a non-UTF-8 name |
| pip and borg fetch | `tools/fetch-corpus.sh` | `fetch=0`. The first run cloned pip at `892d13b3...` and borg at `0dd454d7...` |
| All 9 corpora verify at their pins | `corpus.py verify <name>` | 0 for pip, borg, caddy, filebrowser, gotify, memos, shiori, jinja, stapler |
| Scoped file lists | `corpus.py files pip` / `borg` | `pip files=163 refused=0`; `borg files=108 refused=0`. A cross-check with git alone gives 415 - 252 = 163 and 227 - 118 - 1 = 108 |
| Go output unchanged | `make check` | `--- passed=57 failed=0 no-fixture=0 ---`. `git status` shows no change under `rules/`, `tests/go*`, `coverage/` or `maps/` |
| Security review | `sf-security-review`, 4 rounds | CLEAR, under the scope rule described below |

The security review took 4 rounds and found 2 MAJOR issues plus smaller ones. It converged to CLEAR:

| Round | Verdict | Findings and fixes |
|---|---|---|
| 1 | FIX FIRST | **MAJOR:** `#evil.py` printed a `#` line (TM10). **MAJOR:** `verify` passed a tree changed under skip-worktree or assume-unchanged (TM4). MINOR: control characters and non-UTF-8 names got through (TM6); option-like names such as `-rf.py` were printed; limit.py left background processes after a normal exit, accepted `nan`/`inf`, and reaped inside the signal handler; repo-local `core.fsmonitor` ran, `GIT_*` was inherited, and a symlinked corpus dir was accepted. All were fixed except the option-like names |
| 2 | FIX FIRST | N1 (MINOR, local write): a repo-local clean filter hid a same-size edit from `verify`. Fix: `files` compares raw bytes with the index blob |
| 3 | FIX FIRST | N2 (MINOR, remote-triggerable in part): `hash-object --stdin-paths` C-unquotes names that start with `"`. It could hash a different file, stop a whole corpus run, or hash `/etc/hosts`. Fix: a `./` prefix. N3 (MINOR, local): the index mode was not checked. Fix: the mode check |
| 4 | CLEAR | N2 and N3 fixed, every repro reran, and no regression or remote-triggerable finding remains |

After round 3, the router flagged `sf-security-review -> engineering : rework x3`. The main agent then set a scope rule for the final round. Only an issue that a hostile remote can trigger alone blocks the verdict. An issue that needs local write access to the checkout or `.git` is recorded as out of scope, because an actor with that access can already edit `tools/`. **The CLEAR rests on that rule.** It does not say the local-write issues under Limits are fixed.

Decision on option-like names (round 1, finding 4): names such as `-rf.py` stay in scope, and the consumer owns them. Slice 8's T23 (`scan.sh`) asserts that `-r.py` is scanned as a file.

Evidence limits:
- The non-UTF-8-name test is skipped on darwin. The reviewer called `refused_name(b"bad\xff.py")` directly instead.
- `RLIMIT_AS` fail-closed behaviour on Linux is untested on this host (C42).

## Limits

These 3 items were recorded out of scope in round 4. Each needs local write access:
- **Hash-then-read race:** a file can change between `files` and the moment the consumer reads it. Only hashing on the consumer side would close this.
- **Filter commands still run:** repo-local `filter.*.clean` drivers still execute inside `git status` during `verify`. `files` catches what they launder, but nothing stops them from running.
- **`verify` alone can pass an edited tree:** once git's stat cache is refreshed, a same-size edit passes `verify`, and `fetch` reports "verified". Only `files` checks content. Every Python measurement goes through `files`. The Go regress path does not call `corpus.py`.

Also:
- `limit.py`: a descendant that calls `setsid()` escapes. The docstring records this as accepted. `--mem-mb` is not enforced on macOS (C42, accepted; the user owns it).
- Carried to slice 8: option-like names (T23), and the C6 `# nosec` count (28 in borg's scope, not 37; pip has 0).
- Carried to slice 9 and to slice 4's `removed-module` count: pip's `distutils` is 10 lines in 2 files, not 4.
- Carried to slice 9: the Makefile merge, recall and oracle-symlink parts of T21, and the `make regress-go` / `ORACLE_SECONDS` parts of T22.

## Next

Slice 4 covers oracle safety counts and receiver forms. It tests shadowing, removed modules, platform branches, the canary config, hostile paths and `--receiver-forms`, and checks that each behaves as designed. It depends on slices 1-3.

```diff
~tools/oracle/python/oracle.py
~tools/oracle/python/resolve.py
+tests/python/oracle/{canary,shadow,removed,platform,anytype}/
+tests/tools/test_oracle.py
```

The changes: the oracle's `shadowed`, `removed-module` and `not-in-surface` counts; `--receiver-forms` with the `guarded` column; the real-path guard on `--files`; and an assertion of the C39 `follow_imports` behaviour.

Witness (planned, not yet run): `make oracle-test` prints `OK` for T12, T15-T18 and the oracle case of T21, in which a fixture that imports a symlinked `evil.py` adds no site. These tests do not exist yet. The witness needs network access to PyPI for T31. Review: security. Triggers: TM1, TM3 and TM9. The canary and follow-imports behaviour of mypy 2.3.1 has not been measured until this slice runs.

**Slice 4 needs one user decision before its fail-closed `not-in-surface` count (C36, exit 3).** Two kinds of lookup now resolve to NotInSurface:
- Members of private receiver classes that no public name exposes. For example, `tempfile.NamedTemporaryFile().write` goes through `tempfile._TemporaryFileWrapper`. On linux that is 2,406 lookups over 377 receivers.
- Dunders, such as `threading.Thread.__init__`.

The main agent will ask this as one question, with a recommendation, at the start of slice 4.

## Recommendation

Continue to slice 4. The witness passed, all 9 corpora verify at full-SHA pins, Go output is unchanged, and security ended CLEAR. That CLEAR holds under the stated hostile-remote scope rule, with the 3 local-write items recorded above. The two counts that contradicted the Gate rows change no policy. The open decision on private receivers and dunders is due at the start of slice 4, before its `not-in-surface` exit.

Slice 3 complete, recorded by router complete-slice, commit `ec58e0b` on `python-map` (pushed). Gates 1-4 approved; slices 1-3 done, 4-18 open.

Sources: evidence/slice-3.md (diff summary, witness, measured facts, tdd lines, security rounds 1-4, out-of-scope items, differences from the design, carried items); evidence/corpus-1.md (sections (a)-(e), with commands); 04-slices.md (Slice 3 and 4 rows, `### Slice 3 interfaces`, `### Slice 4 interfaces`); 00-status.md (slice 3 proof line, C42 note); show-me-slice-2.md (the private-receiver and dunder decision, 2,406 lookups over 377 receivers).

Continue to Slice 4 (oracle safety counts and receiver forms), or what should change?
