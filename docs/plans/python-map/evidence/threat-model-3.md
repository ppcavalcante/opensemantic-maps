# sf-threat-model: Gate 3 program design

**Verdict: MODELED.** Every in-scope boundary is covered. Each retained threat has a concrete mitigation and a check you can observe. Three fixes need to go into the design before Gate 3 is approved: TM2's missing test row, the `.files` stream format, and the mypy import-following scope. Each has a mitigation below.

Threat IDs are written `TM<n>`. Gate 2's T1–T8 become TM1–TM8, and new threats start at TM9. `T<n>` means a check in the 03-program-design.md test plan.

## Scope
The operations in `docs/plans/python-map/03-program-design.md` that cross a trust boundary:
- `tools/corpus.py` (`fetch`, `verify`, `files`) and its `tools/fetch-corpus.sh` wrapper
- `tools/oracle/python/resolve.py` (`build`, `check_pins`, `Resolver`) and `oracle.py`
- `tools/limit.py`, the `tools/scan.sh` `SCAN_FILES` mode, `tools/feed.py`, `tools/recall.py`, `tools/floor.py`
- the Makefile `regress`, `oracle-venv` and `oracle-test` wiring, including the three-platform `sort -u` merge

`surface_python.py` is covered only where it goes through `resolve`. Overlay and `#call` are out of scope (C11). The model uses only the design documents; no proposed code was analysed.

## Entry points
- corpus file contents, names, symlinks and ignore files (`.gitignore`, `.semgrepignore`, `.gitattributes`/`.lfsconfig`)
- mypy config inside the corpus
- the git remote's responses to `fetch`
- the `oracle-venv` install: the mypy sdist, its dependencies and its build dependencies
- the operator's environment (`MYPYPATH`, `OPENGREP_BIN`, locale, TMPDIR)
- `corpus.yaml` (committed, trusted)
- derived files handed between steps: `.files`, the per-platform TSVs and the merged TSV, the scan JSON, records

## Trust boundaries
- **B1:** corpus → mypy, run in the operator's process
- **B2:** mypy package → surface and oracle
- **B3:** git remote → `corpus/`
- **B4:** corpus → Opengrep, through `SCAN_FILES`
- **B5:** derived files → recall, compose, agents
- **B6 (new):** the `.files` list plus the Makefile merge. This one list sets the scope for the oracle, the scan and the floor (I4, C19).

## Assets
- **A1:** code execution and credentials on the operator's host
- **A2:** integrity of the recall number (C2, C9, C19)
- **A3:** integrity of the surface
- **A4:** availability of `make regress`
- **A5:** host files outside the corpus

## Gate 2 threats (TM1–TM8) against the concrete design
| Gate 2 | Mechanism / location now | Check | Status |
|---|---|---|---|
| TM1 corpus mypy config runs code | `resolve.build`: its own `Options`, asserted fields, no CLI or config parser | T12 canary, T13 | Covered. T12 should also cover `python_executable=./canary.sh`, a seeded `.mypy_cache`, and `MYPYPATH` set to a canary dir. Note that `python_executable is None` replaces Gate 2's `== sys.executable`. That is stricter (no site-packages probe), so it is acceptable. |
| TM2 installing corpus code | C14; I2 (no `subprocess`/`pip` import) | **none**: I2 is still "pending spec" and no T-row exists | **Gap**, see TM2 below |
| TM3 shadowing | real-path check against the pinned `stdlib`; `mypy_path == []`, `custom_typeshed_dir None` | T16, T13 | Covered |
| TM4 pins / existing directories | `corpus.py` checks full SHA, `https://`, `--`, `--no-recurse-submodules`; `verify` also checks directories already present | T19, T20 | Covered, apart from the blind spot in TM13 |
| TM5 resource exhaustion | `limit.py` (process-group kill, exit 124); the regress run stops that corpus | T22 | Covered. The residual risks are in TM14. |
| TM6 control characters in paths | `corpus.py files` refuses them; `feed.py` drops them; `recall` exits 2 | T21, T24, T25 | Covered, but the merge breaks the count (TM10) |
| TM7 symlinks | `files` refuses; `oracle.py` re-checks with realpath; `SCAN_FILES` | T21, T23 | Covered for sources. Imports mypy follows are not covered (TM9). |
| TM8 supply chain | `--require-hashes`, `--no-binary mypy`, `check_pins` (version, not mypyc, typeshed digest) | T11 | Covered for mypy itself. Build dependencies are not covered (TM12). |

## Threats (8 shown)
| ID | Property | Mechanism | Asset | Planned location | Sev | Mitigation | Verification property (T-check) | Tier |
|---|---|---|---|---|---|---|---|---|
| TM1 | EoP / ambient authority | Corpus `mypy.ini`/`pyproject`/`setup.cfg` sets `plugins=`, `python_executable=`, or a seeded cache | A1 | `resolve.build` | Critical | C13 as designed | Corpus bytes reach mypy only as `BuildSource` paths. No canary marker appears, and the TSV is byte-identical to a run without the config files (**T12**, extended as above). Every asserted `Options` field holds even with `MYPYPATH` set (**T13**). | decision + structural |
| TM2 | EoP | A later recipe runs pip/uv/`setup.py` on `corpus/` to improve resolution | A1 | Makefile `regress`, `tools/oracle/python/*` | Critical | C14; the I2 static rule | Add **T30**. (a) A unit test parses every `tools/oracle/python/*.py` with `ast` and finds no import of `subprocess`, `pip`, `mypy.main`, `mypy.api` or `mypy.config_parser`. (b) `pip freeze` of `.venv-oracle` is identical before and after `make regress`. | structural |
| TM9 | Isolation / info disclosure / noninterference | mypy follows imports from the listed sources. It then reads modules that are not in `.files`, such as `_vendor/`, `testsuite/`, or a symlinked `evil.py` pointing to `~/.ssh/...`. It may emit `#file` or sites for them ("each file mypy type-checked") and put their text in stderr. | A2, A5 | `oracle.py`, `resolve.build` | Medium | Emit `#file`, sites and `#count` lines only for `BuildSource` paths from `.files`. A followed module whose realpath is outside `--root` is treated as unresolved (`Any`, counted). Record the `follow_imports` value among the T13-asserted options. | Every TSV path appears in `.files`. A fixture source that does `import evil`, where `evil.py` is a symlink outside the root, adds no site and no path (**T21 extended**, run through `oracle-test`). | structural |
| TM10 | Tampering / integrity of counts | 1) `corpus.py files` writes `#count refused-path` lines to the same stdout that becomes `.files`. The oracle, `scan.sh` and `floor.py` then read those lines as paths. 2) The refused-path lines are all identical (`- 0`), so `sort -u` collapses N of them into 1. 3) `sort -u` compares with the locale's collation, so distinct lines can merge. | A2 | `corpus.py files`, Makefile merge (C32) | Medium | Write refused counts to a separate `<c>.refused.tsv` (or to stderr), so `.files` holds paths only. Append that file after the `sort -u`, or give each line a distinct field. Run `LC_ALL=C sort -u`. | `.files` contains no line starting with `#`. With 4 refused entries, the merged TSV holds 4 `refused-path` counts and recall's TOTAL suffix reports `refused-path=4` (**T21 + T25**, one end-to-end case). | structural |
| TM11 | Tampering / isolation | `SCAN_FILES` expands paths through the shell. Names with a space, `*`, `?`, `[`, or a leading `-` split into several arguments or glob-expand to files outside the list, such as excluded or vendored code. A huge list hits ARG_MAX. | A2 | `tools/scan.sh` | Medium | Read the list with `while IFS= read -r`, build a bash array, quote `"$target/$f"`, and run under `set -f`. Fail closed on E2BIG. | JSON `paths.scanned` equals the list exactly for fixture names `a b.py`, `[x].py`, `*.py` and `-r.py` (**T23 extended**) | structural |
| TM12 | Supply chain | `--require-hashes` does not cover pip's build-isolation dependencies (setuptools/wheel pulled in to build the mypy sdist). Those dependencies run code at install time without a hash check. | A1, A3 | `Makefile oracle-venv`, `requirements.txt` | Medium | Pin and hash the build dependencies in `requirements.txt` and install with `--no-build-isolation`, or use a hashed pre-built wheel plus `check_pins` | Every distribution pip installs into `.venv-oracle`, build dependencies included, is covered by a hash in `requirements.txt`. A test compares `pip install --report` against the hash list (**new T31**). | structural |
| TM13 | Tampering / noninterference | `verify` uses `git status --porcelain --untracked-files=all`, which does not show gitignored files. `files` walks the filesystem, so ignored leftovers (`build/`, a `*.py` matched by the corpus's own `.gitignore`) enter the measured scope. A corpus-controlled `.semgrepignore` may also hide files from the scan (unmeasured with explicit targets). | A2 | `corpus.py verify/files`, `scan.sh` | Medium-low | `files` takes candidates from `git ls-files -z` at the pinned commit, then applies the scope and the refusals. Alternatively `verify` adds `--ignored`. | A test repo with an ignored in-scope `x.py` fails `verify`, or the file is left out of `files` (**T20 extended**). A fixture `.semgrepignore` does not change `paths.scanned` (**T23 extended**). | structural |
| TM14 | DoS | 1) Grandchildren that call `setsid` (Opengrep workers) survive the process-group kill. 2) On macOS `RLIMIT_AS` is not enforced, so memory exhaustion is limited only by wall time. 3) `corpus.py files` walks an adversarially deep tree outside `limit.py`. | A4, A2 | `limit.py`, Makefile | Medium | Use `start_new_session=True` and, on timeout, kill the group and wait for it. Run `files` under `limit.py`. Accept the macOS memory gap explicitly (see Decisions). | A timeout leaves no process from the child's session and prints no TOTAL. Test: `limit.py --seconds 1 -- sh -c 'sleep 30 & wait'` → exit 124, and no `sleep` process remains (**T22 extended**). | structural + manual (accepted risk) |

## Mitigations
Each mitigation is in the table's Mitigation column. The design already contains the TM1, TM3, TM4, TM6 and TM8 mitigations. TM2, TM9, TM10, TM11, TM12, TM13 and TM14 need the design additions listed above.

## Verification properties
Each property is in the table's Verification column. New checks: T30 (TM2) and T31 (TM12). Extended checks: T12, T13, T20, T21, T22, T23, T25.

## Decisions for the design to adopt
1. Split `.files` from the refused counts. Use `LC_ALL=C sort -u`, and append refused counts after the dedupe (TM10). This fixes an inconsistency in the current design: the call-stack row says refused counts are "appended to the oracle TSV", but the `files` contract prints them into `.files`.
2. The oracle emits only for paths in `.files`; followed modules outside the root count as unresolved (TM9).
3. Add T30 and T31, and close I2 with a concrete check rather than "pending spec" (TM2, TM12).
4. `files` enumerates from `git ls-files -z`, or `verify` checks with `--ignored` (TM13).
5. **Accepted risk, TM14(2), macOS memory:** rationale is C31 plus least-confident decision #4, and the hard limit left is the wall-clock timeout. It needs a **named owner (proposed: the user, <maintainer email>) and explicit approval** at the Gate 3 sign-off. Neither is recorded yet.

## Limitations
- None of these mypy behaviours have been tested on 2.3.1: `follow_imports` scope, whether `build()` reads `MYPYPATH`, and what `python_executable=None` implies. The extended T12, T13 and T21 settle them.
- Two Opengrep behaviours are unmeasured for explicit file targets: whether it honours `.semgrepignore`/`.gitignore`, and whether it follows symlinks.
- The pip build-isolation hash gap (TM12) is based on known pip behaviour, not a run in this repo.
- No time-of-check/time-of-use threat was kept. No corpus code runs during `regress`, so the only actor who could change the tree between `files` and the scan is local.
- `.SHELLFLAGS -o pipefail` needs `SHELL := bash`, or recipes fail on dash. That fails closed, so it is not treated as a threat.

## Omitted: 5 threats
- the TM3, TM4 and TM6 mechanisms, already covered by T16, T19/T20 and T21/T24/T25
- git LFS/filter smudge driven by a repo's `.lfsconfig` during `fetch` (low; use `GIT_LFS_SKIP_SMUDGE=1`)
- a predictable or pre-seeded mypy `cache_dir` (low; use `tempfile.mkdtemp`, asserted in T13)
- stale per-platform TSVs picked up by a merge glob (low; delete them first and use explicit names)
- prompt injection through corpus text in hits (it already exists for Go; manual tier)

Relevant files:
- <repo>/docs/plans/python-map/03-program-design.md
- <repo>/docs/plans/python-map/02-architecture.md
- <repo>/docs/plans/python-map/01-product.md
- <repo>/docs/plans/python-map/evidence/threat-model-1.md
