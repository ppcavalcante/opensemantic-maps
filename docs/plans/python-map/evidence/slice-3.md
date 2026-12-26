# Slice 3: pinned, verified, scoped corpora and run limits

Branch `python-map`, base `43c9c56`. One implementation subagent built it under sf-tdd. The security review took four rounds.

## Diff summary

New files:
- `tools/corpus.py` (222 lines) is the only reader of corpus.yaml (C29). CLI: `fetch [NAME...] | verify NAME | files NAME --refused <tsv>`, with `--config` and `--corpus-dir` (C57). It also offers `load()` as a library call.
  - Validation exits 2 and names the corpus and field when:
    - a name does not match `^[a-z0-9][a-z0-9-]*$`;
    - a repo is not `https://`;
    - a commit is not 40 lowercase hex characters;
    - a `paths`/`exclude` glob is absolute or contains `..`;
    - two corpora have the same name;
    - a corpus name is unknown.
  - `fetch` runs `git clone --no-recurse-submodules --quiet -- <repo> <dir>/<name>` and `checkout --quiet <commit> --`, then `verify`. A corpus that is already present is verified, not skipped. `fetch` sets `GIT_LFS_SKIP_SMUDGE=1`.
  - `verify` exits 0 only when all of these hold:
    - HEAD equals the pin;
    - `git status --porcelain --untracked-files=all` prints nothing;
    - every `git ls-files -v` tag is `H` (no skip-worktree, no assume-unchanged, no sparse checkout);
    - the directory is its own git top level;
    - `<dir>/<name>` is not a symlink.
  - `files` runs `verify` first. Candidates come from `git ls-files -s -z` at the pin (C40). It keeps in-scope names ending in `.py` whose index mode is `100644`/`100755`. Each kept file's raw bytes are hashed with `hash-object --no-filters --stdin-paths`, fed as `./<name>`, and must equal the index blob. It prints the kept names sorted, one per line, and stdout never has a `#` line.
  - Each refused entry adds a distinct `#count\trefused-path\t-\t<n>` line to the refused file (C38), and its name is never printed. An entry is refused when it is any of:
    - a symlink;
    - not a regular file;
    - a real path outside the tree;
    - a name that is not strict UTF-8, starts with `#`, or fails `isprintable()`;
    - a mode other than regular-file;
    - bytes that differ from the pin.
  - Zero in-scope files exits 1.
  - Every git call runs with `-c core.fsmonitor=false -c core.hooksPath=/dev/null` and an environment with `GIT_*` removed and `GIT_LFS_SKIP_SMUDGE=1` added back.
- `tools/limit.py` (94 lines): `--seconds N [--mem-mb M] -- cmd…`.
  - It starts the child with `start_new_session=True`.
  - It kills and reaps the child's process group on every exit path: normal exit, a timeout (exit 124), and SIGINT/SIGTERM/SIGHUP (exit 128+signal).
  - A command that cannot start exits 127.
  - `--seconds` must be finite and > 0, and `--mem-mb` must be > 0; otherwise it exits 2.
  - `RLIMIT_AS` is set in the child. On darwin the `ValueError` is caught and `limit: --mem-mb is not enforced on macOS` is printed (C42).
  - Its signal handlers only record the signal and send SIGKILL, and they are installed before `Popen`.
  - A descendant that calls `setsid()` escapes; the docstring records this as accepted.
- Tests: `tests/tools/test_corpus.py` covers T19, T20, the T21 corpus cases and every security finding. `tests/tools/test_limit.py` covers the T22 limit.py cases and the security findings.
- `docs/plans/python-map/evidence/corpus-1.md` re-measures gate-2-qa N5 at the pins.

Changed files:
- `corpus.yaml`: every pin is now the full SHA of the same commit, confirmed with `git -C corpus/<name> rev-parse HEAD` before it was written. pip and borg are added with the C19 scope at the C56 pins.
- `tools/fetch-corpus.sh`: now a wrapper, `exec .venv/bin/python tools/corpus.py fetch "$@"`. It exits 1 when `.venv` is missing.

## Witness (main agent, after the last fix)

```
make unit                          -> OK (skipped=35); 20 of 21 corpus/limit tests run, 1 skipped (non-UTF-8 name: APFS refuses it)
tools/fetch-corpus.sh              -> fetch=0 (pip cloned at 892d13b3…, borg at 0dd454d7… on the first run)
corpus.py verify <name>            -> pip=0 borg=0 caddy=0 filebrowser=0 gotify=0 memos=0 shiori=0 jinja=0 stapler=0
make check                         -> --- passed=57 failed=0 no-fixture=0 ---
corpus.py files pip / borg         -> pip files=163 refused=0; borg files=108 refused=0
```
Go trees are unchanged: each pin is the full SHA of the commit already checked out. `git status` shows no change under `rules/`, `tests/go*`, `coverage/` or `maps/`.

## Measured facts (corpus-1.md; main agent recounted (c) and (d))

- **Scope:** pip has 163 in-scope `.py` files, borg 108; neither has a refused path.
- **Borg layout (C19):** borg's `src/borg/testsuite/` (121 tracked files) and `src/borg/conftest.py` exist at the pin, and none of them is in scope.
- **`distutils` in pip (C25): 10 import lines in 2 files, not 4.** They are `locations/__init__.py` L80, 105, 117, 131, 132 and `locations/_distutils.py` L22–25, 49. `_distutils.py` is product code, so C25's "the rest in tests" does not hold at this pin. borg imports no removed module. The policy is unchanged: these sites are counted as `removed-module`, never dropped.
- **Removed modules (C7):** all 26 have stubs in mypy 2.3.1's typeshed, with an upper bound of 3.11 or 3.12 (26/26).
- **`# nosec` (C6): borg has 28 lines in scope, not 37.** A bare `grep nosec` also matches "nanosecond" text; there are 32 over all of `src/borg`. pip has 0 markers anywhere. The floor can only be measured on borg. The policy is unchanged: C49's `--allow-empty` already covers a corpus with zero markers.

## tdd lines

Initial build:
```
tdd: test_invalid_fields_exit_2_naming_the_field (T19) — red: AssertionError: 1 != 2 : … NotImplementedError — green: .venv/bin/python -m unittest discover -s tests/tools -p test_corpus.py passed
tdd: test_clean_tree_at_the_pin_passes (T20) — red: AssertionError: 1 != 0 : … NotImplementedError: verify — green: same command passed
tdd: test_pin_mismatch_exits_1 (T20) — red: 'corpus demo: HEAD … != pin …' not found in '…NotImplementedError: verify' — green: same command passed
tdd: test_modified_file_exits_1 (T20) — red: 'corpus demo: has local changes' not found — green: same command passed
tdd: test_untracked_file_exits_1 (T20) — red: FAIL (NotImplementedError: verify) — green: same command passed
tdd: test_ignored_in_scope_file_never_listed (T20, C40) — red: AssertionError: 1 != 0 — green: same command passed
tdd: test_zero_in_scope_files_is_an_error (contract) — red not observed; mutation (guard → if False): AssertionError: 0 != 1 — green: same command passed
tdd: test_only_regular_py_files_are_listed_and_refusals_are_counted_not_named (T21 corpus cases) — red: Lists differ: ['pkg/a\tb.py', 'pkg/c', 'd.py', 'pkg/etc.py', …] != ['pkg/ok.py', 'pkg/real/inner.py'] — green: same command passed
tdd: test_timeout_exits_124 (T22) — red: AssertionError: 1 != 124 — green: .venv/bin/python -m unittest discover -s tests/tools -p test_limit.py passed
tdd: test_timeout_kills_the_whole_session (T22) — red: TimeoutExpired (with p.kill() only, the orphaned sleep held the pipe) — green: same command passed
tdd: test_child_exit_status_passes_through (T22) — red not observed; mutation (return 0): AssertionError: 0 != 3 — green: same command passed
```
Security rework 1:
```
tdd: T21 test with #evil.py (finding 1) — red: Lists differ: ['#evil.py', 'pkg/ok.py', 'pkg/real/inner.py'] != [...] — green: test_corpus.py passed
tdd: test_change_hidden_by_skip_worktree_exits_1 (finding 2) — red: AssertionError: 0 != 1 — green: test_corpus.py passed
tdd: test_change_hidden_by_assume_unchanged_exits_1 (finding 2) — red: AssertionError: 0 != 1 — green: test_corpus.py passed
tdd: T21 test with ESC and U+2028 names (finding 3; refused count 7) — red: Lists differ: ['pkg/esc\x1b[31mred.py', …] — green: test_corpus.py passed
tdd: test_name_that_is_not_utf8_is_refused (finding 3) — red not observed: skipped on darwin (APFS refuses such names); the reviewer confirmed refused_name(b"bad\xff.py") directly
tdd: test_repo_local_fsmonitor_never_runs (finding 6) — red: verify ran the repo's core.fsmonitor command — green: test_corpus.py passed
tdd: test_inherited_git_dir_is_ignored (finding 6) — red: AssertionError: 1 != 0 : not a git checkout — green: test_corpus.py passed
tdd: test_symlinked_corpus_dir_is_refused (finding 6, verify and fetch) — red: AssertionError: 0 != 1 — green: test_corpus.py passed
tdd: test_normal_exit_kills_background_children (finding 5a) — red: '59140\n' != '' — green: test_limit.py passed; mutation re-fails
tdd: test_bad_limits_exit_2 (finding 5b) — red: AssertionError: 0 != 2 for nan, inf, mem-mb 0, mem-mb -5 — green: test_limit.py passed
tdd: test_sigterm_kills_the_group_and_exits_143 (finding 5d) — red: -15 != 143 (a test pgrep fault, which also exposed handlers installed after Popen, now fixed) — green: test_limit.py passed ×3
```
Security rework 2 and 3:
```
tdd: test_edit_laundered_by_a_clean_filter_is_refused (N1) — red: Lists differ: ['src/m.py', 'src/ok.py'] != ['src/ok.py'] — green: test_corpus.py passed
tdd: test_quoted_names_are_hashed_literally (N2) — red: AssertionError: 1 != 0 : error: corpus demo: git hash-object failed — green: test_corpus.py passed
tdd: test_index_entry_that_is_not_a_regular_file_is_refused (N3) — red: Lists differ: ['link2.py', 'ok.py'] != ['ok.py'] — green: test_corpus.py passed
```

## Reviews (security, 4 rounds)

1. **FIX FIRST.** Six findings, all reproduced in scratch repos:
   - **1 (MAJOR):** `#evil.py` printed a `#` line (TM10).
   - **2 (MAJOR):** `verify` passed a tree changed under skip-worktree or assume-unchanged (TM4).
   - **3 (MINOR):** control characters other than `\t\r\n`, and non-UTF-8 names, got through (TM6).
   - **4 (MINOR):** option-like names such as `-rf.py` are printed.
   - **5 (MINOR):** limit.py left background processes after a normal exit, accepted `nan`/`inf`, and reaped inside the signal handler.
   - **6 (MINOR):** repo-local `core.fsmonitor` ran; `GIT_*` was inherited; a symlinked corpus dir was accepted.
   All were fixed except 4. **Decision on 4:** such names stay in scope, and the consumer owns them. T23 (slice 8, `scan.sh`) asserts that `-r.py` is scanned as a file. Carried to slice 8.
2. **FIX FIRST.** Findings 1, 2, 3, 5 and 6 were confirmed fixed. New: **N1 (MINOR, local write).** A repo-local clean filter hid a same-size edit from `verify`.
   - Fix: `files` compares raw bytes with the index blob.
3. **FIX FIRST.** N1 was confirmed fixed as reported. New:
   - **N2 (MINOR, remote-triggerable in part):** `hash-object --stdin-paths` C-unquotes names starting with `"`. It could hash a different file, stop a whole corpus run (`"unbalanced.py`), or hash `/etc/hosts`.
   - **N3 (MINOR, local):** the index mode was not checked, so a pinned symlink materialised as a regular file was listed.
   - Fixes: a `./` prefix, and the mode check.
   - Process: the router flagged `sf-security-review -> engineering : rework x3`. Each round's findings were fewer and smaller, so this was convergence, not a loop. **Main-agent scope rule for the final round:** only issues a hostile remote can trigger alone block the verdict. Issues that need local write access to the checkout or `.git` are recorded below, because that actor can already edit `tools/`.
4. **CLEAR.** N2 and N3 are fixed, all repros reran, and no regression or remote-triggerable finding remains.

## Recorded, out of scope (local write access needed; from round 4)

- **Hash-then-read race:** a file can change between `files` and the consumer's read. Only consumer-side hashing would close it.
- **Filter commands still run:** repo-local `filter.*.clean` drivers still execute inside `git status` during `verify`. Their laundering is caught by `files`, but the execution is not prevented.
- **`verify` alone can pass an edited tree:** once git's stat cache is refreshed, a same-size edit passes `verify`, and `fetch` says "verified". Only `files` checks content. Every Python measurement goes through `files`. The Go regress path does not call `corpus.py`.

## Differs from the design

- **Additions beyond the contract:** limit.py's signal handling, and the 127 and 128+signal exit codes. `verify`'s top-level, `ls-files -v` and symlink checks. Validation of globs and duplicate names. `files` running `verify` first. The byte and mode checks.
- **Order of checks:** the `.py` suffix filter runs before the refusal checks, so a symlink whose name does not end in `.py` is out of scope, not refused (the contract says a `.c` file is "not counted").
- **Globs:** a pattern ending in `/` is a directory prefix; any other pattern is matched with `fnmatchcase` against the whole relative path.
- **Stream:** `fetch` progress goes to stderr.

## Carried items

- **To slice 8:** option-like names (`-rf.py`); T23 owns them.
- **To slice 9 and to slice 4's `removed-module` count:** C25's pip `distutils` count is 10 lines in 2 files, not 4.
- **To slice 8:** the C6 `# nosec` count is 28 in borg's scope, not 37; pip has 0.
- **To slice 9:** the Makefile merge, recall and oracle-symlink parts of T21, and the `make regress-go` / `ORACLE_SECONDS` parts of T22.
- **Linux only:** `RLIMIT_AS` fail-closed behaviour on Linux is untested on this host (C42).
