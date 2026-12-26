# Threat model 1 — Python semantic map, Gate 2 design

Source: sf-threat-model, verdict **MODELED**, 2026-09-23. Inputs: 02-architecture.md (draft), 01-product.md (approved), evidence/*. Context read: tools/fetch-corpus.sh, tools/scan.sh, Makefile, corpus.yaml, top of tools/oracle/go/main.go. No proposed code exists; nothing was analysed as implementation.

## Scope
Trust boundaries the design adds or changes: (1) `tools/oracle/python/oracle.py` runs mypy 2.3.1 over an untrusted corpus checkout; (2) `build/surface_python.py` reads the typeshed bundled in mypy; (3) `tools/fetch-corpus.sh` clones corpora by pinned commit; (4) `tools/scan.sh` runs Opengrep over the checkout. The Go oracle only as comparison. Overlay and `#call` edges out of scope (C11).

## Actors
- Untrusted: authors of any corpus (incl. whoever controls or compromises upstream pip or borg) and of any repository a user points the oracle at.
- Pinned, partly trusted: PyPI publishers of mypy 2.3.1 and its dependencies.
- Trusted: the operator (developer or scheduled `make regress`), running as their own user.
- Trusted but open to injection: consumers of the outputs, including LLM agents following "read every hit".

## Entry points
- Corpus contents: `.py`/`.pyi`, `py.typed`; mypy config files (`mypy.ini`, `.mypy.ini`, `setup.cfg [mypy]`, `pyproject.toml [tool.mypy]`); file/dir names, symlinks, size and nesting; packaging files (`setup.py`, `pyproject.toml [build-system]`, `requirements*.txt`).
- Git remote responses for repositories/commits in `corpus.yaml`.
- The mypy 2.3.1 sdist (built from source with `--no-binary`) and its bundled `typeshed/stdlib` + `VERSIONS`.
- Operator environment: `MYPYPATH`, `OPENGREP_BIN`.
- `corpus.yaml`: committed and reviewed, trusted.

## Boundaries
| ID | Boundary | Crossing |
|---|---|---|
| B1 | corpus checkout -> oracle (mypy in the operator's process) | Untrusted files become input to a type checker that can load plugins, run interpreters and read search paths when told to by config |
| B2 | mypy package -> surface builder | Third-party package contents define the completeness universe (C7) |
| B3 | git remote -> `corpus/` | Network content becomes the measured corpus |
| B4 | corpus checkout -> Opengrep scan | Untrusted files parsed by the engine; matched text copied into `scan-results/` |
| B5 | derived outputs (oracle TSV, scan JSON/MD, feed records) -> recall.py, compose.py, agents | Attacker-controlled strings (paths, source lines) reach parsers and readers |

## Assets
A1 code execution and credentials on the operator's host or CI · A2 integrity of the recall measurement (C2, C9) · A3 integrity of the surface and the "0 unreviewed" guarantee · A4 availability of `make regress` · A5 confidentiality of host files outside the corpus.

## Threats
| ID | Property / STRIDE | Mechanism | Asset | Planned location | Severity | Tier |
|---|---|---|---|---|---|---|
| T1 | Elevation of privilege; ambient authority | The mypy CLI path (`mypy --export-ref-info`, `mypy.api.run`, `mypy.main`, `config_parser.parse_config_file`) with the corpus as working directory reads the corpus's config: `plugins=` imports and runs corpus code, `python_executable=` spawns that interpreter, `install_types` runs pip; a seeded `.mypy_cache` is read if incremental is on. | A1 | oracle.py (B1) | Critical | decision + structural |
| T2 | Elevation of privilege | A later slice installs the corpus or its requirements (`pip install -e`, `-r`) to improve resolution (Go's `go mod download` analogue), running `setup.py` / the build backend. | A1 | Makefile regress, oracle venv (B1) | Critical | decision + structural |
| T3 | Tampering; noninterference | The corpus controls resolution: a top-level `subprocess.py`, a `typing/` package, local `.pyi`, `py.typed`, `mypy_path`, `custom_typeshed_dir` — stdlib sites disappear or fake ones appear. | A2 | oracle resolution and alias table (B1) | Medium | structural |
| T4 | Tampering; TOCTOU | Pins are abbreviated hashes; a compromised upstream can force-push a commit with the same prefix. `fetch-corpus.sh` skips an existing directory without checking HEAD or a clean tree. The repo URL reaches `git clone` without `--` or a scheme check. | A2, A1 (low) | fetch-corpus.sh, corpus.yaml (B3) | Medium | structural |
| T5 | Denial of service | Adversarial or huge code blows up mypy (RecursionError, overload/union explosions) or Opengrep (interfile taint, depth -1): hang, crash, or partial output reported as a complete number. | A4, A2 | oracle, scan.sh (B1, B4) | Medium | structural |
| T6 | Tampering; injection | File names containing `\t`, `\n`, `\r` forge `#file`/site lines in the 4-field TSV and records, or break the parse, skewing recall. | A2 | oracle output, recall.py parse (B5) | Medium | structural |
| T7 | Information disclosure | Symlinks pointing outside the checkout (`~/.ssh`, `/etc`) are read by mypy discovery or Opengrep; matched lines are copied into `scan-results/*.json`/`*.md`. | A5 | oracle enumeration, scan (B1, B4) | Medium | structural |
| T8 | Tampering; supply chain | mypy pinned by version only and installed from its sdist (build backend runs at install); its typeshed defines the surface, so a tampered package runs code or silently drops symbols. | A1, A3 | venv requirements, surface_python.py (B2) | Medium | decision + structural |

## Mitigations
- T1: the oracle calls `mypy.build.build()` in-process with an `Options` object it constructs itself (as the probe did); never the CLI, `mypy.api`, `mypy.main` or `parse_config_file`. Before `build()` assert `options.plugins == []`, `options.python_executable == sys.executable`, `install_types` false, `custom_typeshed_dir` unset, `mypy_path` empty; pass `extra_plugins=[]`, keep `incremental=False`, `cache_dir` in a fresh scratch directory, clear `MYPYPATH`.
- T2: never install the corpus or its dependencies into the oracle's environment; unresolved third-party imports are counted with `Any` receivers (C3). Installing would need a new decision and an isolated sandbox.
- T3: a site counts only if its resolved symbol is declared in a file under the pinned mypy's `typeshed/stdlib` (by real path); corpus modules shadowing stdlib names (per `VERSIONS`) are reported and excluded from `#file`.
- T4: Python corpora pinned by full 40-char SHA; fetch and `make regress` check `git rev-parse HEAD` == pin and empty `git status --porcelain`, including existing directories; `git clone --no-recurse-submodules -- <repo>`, `https://` only. (Tightening the Go pins is advised, out of this scope.)
- T5: oracle and scan under a wall-clock timeout and memory limit per corpus; a single-file crash leaves the file out of `#file` (counted unread); a whole-run timeout/crash exits non-zero and publishes no recall number (D8 spirit).
- T6: oracle and feed.py refuse paths containing tab, CR or LF and report them in a counted "unrepresentable path" line; recall.py treats a malformed line as fatal.
- T7: source enumeration keeps only regular files whose real path is inside the corpus root; the scan uses the same filter (explicit file list, or symlinks excluded).
- T8: pin mypy 2.3.1 and dependencies with `--require-hashes` (sdist hash); surface_python.py refuses to run unless `mypy.__version__ == "2.3.1"` and a digest of `typeshed/stdlib/**` + `VERSIONS` matches the surface header; stubs only `ast.parse`d, never imported.

## Verification properties
- T1: corpus bytes reach mypy only as `BuildSource` paths; `Options` identical for every corpus. Canary: a fixture corpus with `mypy.ini`, `pyproject.toml`, `setup.cfg` naming `plugins = canary` and `python_executable = ./canary.sh` (both write a marker) — after an oracle run the marker is absent and output is byte-identical to a run without those files.
- T2: no Python regress recipe invokes pip, uv, `setup.py` or a build backend on a path under `corpus/`; `pip freeze` of the oracle venv identical before and after `make regress`.
- T3: every emitted site's declaring file resolves inside the pinned typeshed `stdlib`; adding a corpus-local `subprocess.py` changes no stdlib site elsewhere and is reported as shadowing.
- T4: regress prints no numbers when HEAD differs from the full pinned SHA or the tree is dirty.
- T5: every published recall number comes from a run that exited 0 within its limits; a killed run leaves no TOTAL line.
- T6: every oracle/feed line has exactly the expected field count; no emitted path contains `\t`, `\r`, `\n`; a fixture with such a filename is counted, not emitted.
- T7: every path in the oracle TSV and scan JSON resolves under the corpus root; a fixture symlink outside the root never appears.
- T8: the surface builder fails with a different mypy version or a changed typeshed tree; no stub module is imported (`sys.modules` has no typeshed entries after the run).

## Decisions for the design to adopt
1. Oracle invocation (T1): in-process `build.build` with explicit `Options`, no config parsing; the CLI / `--export-ref-info` route of research-2.md is rejected. ADR / D-entry candidate next to C3.
2. Never install corpus code (T2) — an explicit difference from Go's `go mod download`.
3. Full-SHA pins with HEAD and clean-tree checks (T4).
4. Limits and fail-closed reporting (T5, T6).
5. Hash-pinned mypy and a recorded typeshed digest (T8).
6. Same rules for any repository: `oracle.py` is a CLI a user can point anywhere, so T1, T3, T6, T7 hold whatever the target.

## Go comparison (context, not new scope)
The Go regress recipe runs `go mod download` and loads the module graph with `go/packages` in the corpus: the same class of risk (a toolchain reading target-controlled config) but narrower — downloads checked against `go.sum` and the checksum database; a `go.mod` `toolchain` line fetches only official, checksum-verified toolchains; cgo flags pass Go's allowlist (reduced, not eliminated: CVE-2023-29404). Go has no counterpart to `plugins=` / `python_executable=`. T1 is new; T4's short pins and unchecked existing-directory skip already apply to the Go corpora.

## Limitations
- mypy claims (honoured config keys, `python_executable` subprocess, `install_types`, cache with incremental off, whether `MYPYPATH` is read in `build()`, `build.build` not parsing config) come from knowledge of its source, not from testing 2.3.1; the T1 canary settles them.
- Whether Opengrep follows symlinks is unmeasured (T7 holds either way).
- Only the top of the Go oracle was read.
- All mitigations are proposed, not yet adopted.

## Omitted
1 threat: corpus text in `scan-results/*.md` and feed records can carry prompt injection into LLM agents that read hits (manual tier); it already exists for Go and is not introduced here.
