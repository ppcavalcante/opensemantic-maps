## What problem do we have?

Every shared build step assumes Go. `split_api` ends the package at the first `.` followed by an uppercase letter, so an id like `subprocess.run` raises `ValueError` in `load_surface`. `vkey` accepts only `go1.x` and `vX.Y.Z`. The schema's `lang` enum is `["go"]`. `generate.py` hard-codes `EXT = {"go": "go"}` and the Go base surface (grounding-3). Python also has no surface, no oracle and no corpus scoping. The consequence: a Python map cannot be validated, generated or measured. And because `make check` and `make regress` are what protect the Go numbers, any careless shared change moves those numbers.

Gate 3 fixes the function-level design that lets Python reach recall of at least 90% on pip and borg with 0 unreviewed (T28, T29), with Go output byte-identical.

## How will we solve it?

### 1. What changes in existing Go code, and how Go stays byte-identical

Changed signatures. Everything not shown keeps its signature:

```diff
 # build/common.py
-def split_api(api)
+def split_api(api: str, packages: frozenset[str] | None = None) -> tuple[str, str]   # None -> today's Go rule
-def vkey(v)
+def vkey(v: str) -> tuple[str, tuple[int, int, int]]                                 # ("go"|"v"|"mypy", ...)
-def excluded_by(sym, exclusions)
+def excluded_by(sym: Sym, exclusions: list[dict], packages: frozenset[str] | None = None) -> dict | None
+def glob_covers(pat: str, sym: Sym, packages: frozenset[str] | None) -> bool
+def pkg_of_pattern(pat: str, packages: frozenset[str] | None = None) -> str          # moved from fmt_map.py
+def surface_header(path: str) -> tuple[str, frozenset[str] | None]                   # ("go", None) for every Go surface
+NAME_KINDS = {"go": ("method", "imethod", "field"), "python": ("method", "attribute", "property")}
 def name_groups(doc, surface)                        # unchanged signature; filter becomes NAME_KINDS[doc["lang"]]
 # build/lang/go.py
-def synth(sym, labels, idx, role_apis, n, via=VIA)
+def synth(sym, labels, idx, role_apis, n, via=VIA, file_imports=None)               # Go ignores file_imports
+EXT, BASE_SURFACE, VIA_ENUM, by_name, name_hits                                     # moved generate.py code, same behaviour
```

How each shared change leaves Go untouched:

| Change | Why Go is unaffected |
|---|---|
| C26 split header | A surface opts in with `# split: module`. Without the header the Go uppercase rule runs unchanged, and Python never writes `PKG_NAMES`. |
| C27 version formats | `vkey` tags each version with its format (`go`, `v`, `mypy`). `excluded_by` raises on mixed formats instead of comparing them. |
| C45 schema | A top-level `if lang == python / then / else`. The current Go `api`, `as_of` and `kinds` constraints move unchanged into `else`. |
| C45 Makefile | `GO_MAPS` / `PY_MAPS` are selected by each map's `lang`. Go corpora loop over `GO_MAPS` only. |
| C46 globs | Module-bounded matching only applies when `packages` is given. Go gets `None`. |
| Two-pass fixtures (generate.py) | Pass 1 packs items into files. Pass 2 synthesizes and annotates. Go's `name_hits` keeps using the entry's own `need`; only Python tests against `file_imports`. `role_apis` becomes `{api: via}`, and Go's L361 uses `.keys()` for the same result. |
| C30 `scan.sh` | `SCAN_FILES` is opt-in, and only the Python loop sets it. |
| C34 `floor.py` | The defaults reproduce `gosec_recall.py`, including its output line. `--allow-empty` is Python-only. |
| C36 `recall.py` | The TOTAL suffix appears only when the TSV has `#count` lines, and Go TSVs have none. |
| C29 corpus pins | Each pin becomes the full 40-character SHA of the same commit. |

The guarantee is checked by T1 (`make check` drift) and T1-regress (a `diff` of saved `make regress` output: every Go TOTAL line, the gosec floor line and the source-sink list). Both are planned checks; neither has run yet. One Go behaviour does change on purpose: `regress-go` runs as one `set -euo pipefail;` command. The exit statuses lost today at Makefile L71, L72, L74, L75, L78 and L79 become checked, so a failing step now stops the run. That differs only when a step fails.

### 2. The new modules and their contracts

```python
# tools/oracle/python/resolve.py -- the only place mypy runs; one mapping from mypy names to public ids
MYPY_VERSION = "2.3.1"
TYPESHED_SHA256: str                          # filled in by the first slice from the pinned install
PLATFORMS = ("linux", "win32", "darwin")
class PinError(Exception)                     # wrong mypy, compiled mypy, or typeshed digest
NotInSurface                                  # sentinel: a stdlib name with no public id
@dataclass(frozen=True) class Item: id, kind, platforms: frozenset, removed: str | None,
    returns: tuple[str, ...], aliases: tuple[str, ...], bases: tuple[str, ...], deprecated: bool
def check_pins() -> None                      # raises PinError(<which>)
def build(sources: list[BuildSource], platform: str, version: tuple[int, int]) -> BuildResult
                                              # the only Options builder; asserts follow_imports="skip", plugins==[],
                                              # python_executable None, mypy_path==[], fresh mkdtemp cache, no MYPYPATH
class Resolver:
    def __init__(self, modules: Mapping[str, MypyFile])
    def items(self, public: Iterable[str]) -> Iterator[Item]                 # the C18 item rule
    def site_id(self, fullname: str, receiver: TypeInfo | None = None) -> str | NotInSurface | None
                                              # _sqlite3.connect -> sqlite3.connect; None for non-stdlib

# tools/oracle/python/oracle.py -- corpus -> oracle TSV at python_version (3, 14)
# CLI: oracle.py --root <dir> --files <list> --platform <p> [--receiver-forms <tsv>]
#   stdout: <id> <call|ref|write|value> <file> <line>; #file for BuildSource files only;
#           #count <any|unchecked|not-in-surface|shadowed|removed-module>
#   exit 2 on PinError or a --files entry outside --root; exit 1 on a mypy internal error

# build/surface_python.py -- typeshed -> coverage/python-api-surface.txt
# CLI: surface_python.py [--previous <surface.txt>]
#   header "# split: module", one "# package <m> <m>" per module, items with
#   detail platforms= removed= aliases= bases= returns=; exit 2 on pin failure, 1 on zero items

# build/lang/python.py -- Python rules and self-testing fixtures, probe-3 shapes only
EXT = "py"; BASE_SURFACE = None
VIA = ("ctor", "typed"); VIA_ENUM = ("typed", "ctor", "import")      # `var` is invalid for Python
WRITE_ROLES = ("config", "sink")
def qualifier(pkg) -> str                     # the full dotted module
def matching(sym, labels, idx, via=VIA) -> dict       # one branch per spelling (id + every alias, C43)
def not_assigned(sym, labels, main) -> dict           # read guard for member reads
def imports_for(sym, idx) -> set[str]                 # imports a fixture needs
def synth(sym, labels, idx, role_apis, n, via, file_imports) -> (bodies, decls)
                                              # one positive per spelling and per receiver shape; computes ctor,
                                              # method-ctor and typed reach hits itself
def render(imports, items, rid_by_api) -> str         # each body inside its own def _f<n>():
def by_name(items) -> list[tuple[str, str, str, str, str]]   # (match_kind, spelling_or_member, module, api, kind)
def name_hits(by_name, need, file_imports, body, line, idx, write: bool) -> set[str]
                                              # dotted + member hits, same form test as the rule

# tools/corpus.py -- the only reader of corpus.yaml
# CLI: corpus.py fetch [NAME...] | verify NAME | files NAME --refused <tsv>
def load() -> list[Corpus]        # Corpus(name, repo, commit, langs, paths, exclude); https, 40-hex pin
#   verify: HEAD == pin and a clean tree; files: git ls-files -z, .py only; refuses symlinks, non-regular files,
#   paths outside the corpus, and names with \t \r \n (counted, never printed)

# tools/limit.py -- per-corpus time and memory limit
# CLI: limit.py --seconds N [--mem-mb M] -- <cmd> ...   new session; on timeout kill + wait, exit 124;
#   RLIMIT_AS enforced on Linux, best-effort on macOS

# tools/floor.py (renamed from tools/gosec_recall.py) -- the lint-suppression recall floor
# CLI: floor.py <root> <poi.jsonl> [--misses] [--marker RE] [--ext .go] [--comment //]
#               [--next-line | --same-line] [--label gosec-reviewed] [--files LIST] [--allow-empty]
#   Python: --marker '#\s*nosec' --ext .py --comment '#' --label nosec-reviewed, same-line matching
```

Also changed: `feed.py` (Python test flag; module-level points get `scope: module`, `function: "<module>"`, `function_line: 1`, C35; tab/CR/LF paths dropped and counted), `recall.py` (Python kinds, `#count` categories; exit 2 on a malformed line and exit 3 on `not-in-surface`, both with no TOTAL), and the Makefile (`unit`, `oracle-venv`, `oracle-test`, `surface-python`, `regress-go`, `regress-python`).

### 3. Engine facts that shaped the rules (probe-3 and its two addenda)

| Measured on Opengrep 1.30.0 | Consequence for `lang/python.py` |
|---|---|
| A qualified pattern (`subprocess.run(...)`, `os.path.join(...)`) matches every import spelling: alias, from-import, from-import alias | Module-level function, class and variable entries use the qualified pattern alone (C33) |
| One `pattern-inside: import M ...` guard covers `import M`, `from M import x`, `import M as a` and function-local imports. A guard `G` is met by importing `G` or a submodule `G.x`, not a parent or sibling (a prefix match, like Go's L129 rule) | The `import` shape uses one guard per module. `name_hits` and `--receiver-forms` apply the same prefix rule |
| `metavariable-type` works on annotated names only, including from-imported and aliased annotations. It infers nothing from `c = sqlite3.connect(p)`. A short type name does not match | `typed` uses the fully qualified public type. Constructor locals need the `ctor` shape |
| Go's typed metavariable `(sqlite3.Connection $C)` / `($C: sqlite3.Connection)` is a parse error in Python | Never emitted for Python |
| `self.conn.execute(q)` and an untyped parameter match only through name plus import guard | These receivers are reachable only by `import`, which is what the feasibility stop measures |
| A module-level match has `enclosing_context: null` | `feed.py` anchors it to `<module>` (C35) |

red-team-3 also measured that `builtins.open(...)` does not match `open(p)`, and that `posixpath.join(...)` does not match `os.path.join(a)`. Hence C43: the resolver records `aliases=`, and every rule is a `pattern-either` over the id and all of its aliases.

### 4. The feasibility stop (C20, C47, C48)

`oracle.py --receiver-forms` classifies every method site. That output is for feasibility only and never enters the recall TSV:

```text
receiver form          example                                  reached by
module                 subprocess.run(x), open(p)               qualified pattern
construct              sqlite3.connect(p).execute(q)            ctor (chained)
local-ctor             c = sqlite3.connect(p); c.execute(q)     ctor
local-annotated        x: sqlite3.Connection = ...              typed
parameter-annotated    def f(c: sqlite3.Connection)             typed
return                 get_conn().execute(q)                    import only
local-other            c = get_conn(); c.execute(q)             import only
attribute              self.conn.execute(q)                     import only
self                   self.rfile.read() in a subclass          import only
parameter              def f(c): c.execute(q)                   import only
any                    receiver type is Any                     none; counted apart
```

- A site is `guarded` only if its file imports one of the entry's guard modules: the owner's module plus the modules of its public subclasses. Unguarded sites never count toward a ceiling.
- T26 reports two ceilings per corpus. The first uses `ctor`+`typed` only (the first five rows). The second adds `import`, paired with that shape's fixture precision.
- C48 is the user's own decision. An entry using `via: import` must reach at least 90% precision on every corpus where it produces at least 10 points. Below that it is reduced to `ctor`+`typed`, and the recall lost is reported (T32).
- **Stop rule:** if the `ctor`+`typed`+`import` ceiling is below 90% on either corpus, or if `import` would be needed below the C48 floor, stop and reopen Gate 1.

### 5. Security

The threat model is MODELED, with TM1 to TM14. Each threat has a mitigation and a check:

| ID | Threat | Mitigation | Check |
|---|---|---|---|
| TM1 (Critical) | Corpus mypy config sets plugins or `python_executable`, or seeds a cache | `resolve.build` builds its own `Options` and asserts each field (C13) | T12, T13 |
| TM2 (Critical) | A recipe installs corpus code | C14; I2 | T30, T33 (`pip freeze` unchanged) |
| TM3 | A corpus module shadows the stdlib | Real-path check against the pinned stdlib | T16, T13 |
| TM4 | Wrong or modified checkout | Full SHA, https, `--`, no submodules; `verify` | T19, T20 |
| TM5, TM14 | A pathological corpus, or grandchildren that survive the kill | `limit.py` with a new session, kill and wait; `files` under `limit.py` | T22 |
| TM6, TM7 | Tab/CR/LF in paths; symlinks out of the corpus | Refuse and count; realpath re-check | T21, T23, T24, T25 |
| TM8, TM12 | Tampered mypy or typeshed; unhashed build dependencies | `--require-hashes`, `--no-binary mypy`, `--no-build-isolation`, `check_pins` | T11, T31 |
| TM9 | mypy follows imports outside `.files` | `follow_imports="skip"`; emit only for `BuildSource` paths (C39) | T13, T21 |
| TM10 | Refused counts collapse in the merge | Separate refused file, appended after `LC_ALL=C sort -u` (C38) | T21, T25 |
| TM11 | Shell splitting or globbing of listed names | `read -r` array, `set -f`, quoted targets, E2BIG fails closed (C41) | T23 |
| TM13 | Ignored leftovers enter the scope | Candidates come from `git ls-files -z` (C40) | T20, T23 |

- **Accepted risk C42 (TM14(2)).** macOS does not enforce `RLIMIT_AS`, so on this host only the wall-clock timeout bounds a runaway oracle or scan. The owner is the user (<maintainer email>). Revisit when a corpus is added that is not a well-known project, or when regress moves to CI on Linux.
- **I2 is enforced by T30 because SMTC could not express it.** I2 says: only `resolve.build` references mypy `Options`, and nothing in `tools/oracle/python/` or `build/surface_python.py` uses `mypy.main`/`api`/`config_parser`, `subprocess`, `pip`, or any C49 name. SMTC cannot match import statements or negate the enclosing function (spec-1: UNKNOWN). T30 is a stdlib-`ast` test in `make unit`. It must flag every clause in `controls/unsafe/`, with one file per C49 name (`os.system`, `os.popen`, `os.exec*`, `os.spawn*`, `os.posix_spawn*`, `runpy`, `importlib.import_module`, `__import__`, `ctypes`, aliased `Options`). It must flag nothing in `controls/safe/`, the real `tools/oracle/python/` or `build/surface_python.py`.

### Review history

red-team-3 returned NEEDS REVISION with six findings: two blockers (one spelling per symbol; two certain Go breakages), three majors (cross-module globs; undefined constructors; a ceiling that could not be computed) and one minor (I2 gaps). They are resolved as C43 to C49. Repeated Gate QA rounds followed, and the final report is READY with QA10-R1 closed.

## How will we confirm it is solved?

Every row is planned; none has been executed.

| Behavior | Test | Guards |
|---|---|---|
| Go output unchanged by every shared change | T1 `make check`, T1-regress saved-output `diff` | boundary (Go) |
| Module split; an id with no module raises `ValueError` | T2 `test_common.py` | error |
| `mypy` versions order; mixed formats raise; `os.*` excludes `os.getcwd`, not `os.path.join`; `os*` rejected | T3 `test_common.py` | error, boundary |
| fmt_map groups Python ids by module | T4 `test_fmt_map.py` | core |
| Schema accepts Python, rejects `via: [var]`, Go maps still validate | T5 `test_validate.py` | error, boundary |
| Generated Python rules fire on their own fixtures | T6 `test-rules.sh` over `rules/python` | core |
| Each probe-3 form, `open(p).read()`, `eval(s)`, `os.path.join`, `asyncio.run`, a local `open` decoy | T7 hand fixture `poi-sink.py` | boundary |
| Shared aliases and name groups annotate every rule that reaches a line | T8 | core, boundary |
| Surface is deterministic, at least 17,000 items, with the named spot ids | T9 `make surface-python` twice | core |
| Surface and oracle share one resolver | T10 `oracle-test` | core |
| Pins refuse another mypy or typeshed | T11 | security |
| Corpus config, plugins, `python_executable`, cache and `MYPYPATH` canaries never run | T12 | security |
| `Options` invariants hold even with `MYPYPATH` set | T13 | security |
| Site ids normalised (`posixpath.join`, `sqlite3.connect`, `io.TextIOBase.read`) | T14 | core |
| `Any`, unchecked, shadowed and removed-module sites counted, never scored | T15 to T17 | error, security |
| Per-platform merge keeps one `winreg.OpenKey` site | T18 | boundary |
| corpus.yaml validation; `verify` refuses wrong or dirty trees | T19, T20 `test_corpus.py` | error, security |
| Hostile paths never reach oracle, scan or records; `refused-path=4` | T21 | security |
| Limits fail closed (exit 124; no surviving `sleep`; no TOTAL) | T22 `test_limit.py` | error, performance |
| Explicit scan lists exactly the given files, even for odd names | T23 `test_scan.py` | security |
| Module scope, Python test flag, tab path dropped | T24 `test_feed.py` | core, security |
| Recall categories; exit 2 and exit 3 with no TOTAL | T25 `test_recall.py` | error |
| C20 feasibility ceiling, two figures per corpus | T26 into `evidence/feasibility-1.md` | stop rule |
| Floor generalised: identical Go line; Python same-line; `0/0` with `--allow-empty` | T27 | boundary |
| 0 unreviewed | T28 `coverage.py` | core |
| Recall at least 90.0% per corpus | T29 `make regress` | core |
| I2 tripwire over the controls | T30 `test_oracle_invariants.py` | security |
| Every installed distribution is hash-pinned | T31 | security |
| `import` entries meet the C48 floor | T32 | precision |
| No install during regress | T33 `pip freeze` before/after | security |

Security and performance practices named in the design: one pinned, hash-installed mypy that is never driven through its CLI or config parser; fail-closed exits with no TOTAL on any failed step; per-corpus limits `FILES_SECONDS ?= 120`, `ORACLE_SECONDS ?= 1800`, `SCAN_SECONDS ?= 1800`, `LIMIT_MEM_MB ?= 8192`; and a JSON-only explicit-file scan.

DRY and separation of concerns: one resolver serves both surface and oracle (T10), and one function builds `Options`. `corpus.py` is the only reader of corpus.yaml. Rules and fixture annotations come from the same `Index` relation. The per-language contract lives in `lang/<lang>.py`, and `name_groups` keeps its three callers' signature through `NAME_KINDS`.

**Least confident decisions**
1. The precision of the `import` shape for Python is unknown. If attribute and untyped-parameter receivers are a large share of pip or borg sites, many entries need `import`, and precision could fall well below Go's 97 to 100%.
2. The macOS memory limit is not enforced. On this host the timeout is the only hard limit (C42).
3. `removed-module` counting is a heuristic. A file that also has a third-party `Any` receiver may be counted as removed-module instead of `any`. Both are counted apart, so recall is unaffected.
4. `since` carry-forward depends on `--previous` pointing at the committed surface. If it does not, glob-excluded items show as unreviewed after a mypy bump. That fails loudly, not silently.

Recommendation: Approve. The design resolves all six red-team-3 findings as C43 to C49 and passed Gate QA as READY. Every shared change that touches Go is opt-in or `None` for Go and is covered by T1 and T1-regress. T26 is placed before any classification and has an explicit stop rule.

Limits:
- Every check above is planned; none has run.
- `TYPESHED_SHA256` and the full-SHA corpus pins are filled in by the first slice.
- These mypy 2.3.1 behaviours are unmeasured until the extended T12, T13 and T21 run: the `follow_imports` scope, whether `build()` reads `MYPYPATH`, and what `python_executable=None` implies.
- Two Opengrep behaviours for explicit file targets are unmeasured until T23 runs: whether it honours `.semgrepignore`, and whether it follows symlinks.
- The last QA round reviewed only the changes since QA10 and did not re-read grounding-3 and the other large evidence files in full.
- The brief said there were nine Gate QA rounds. The READY report instead refers to a prior QA10 report, so this presentation does not state a round count.

Gate 3 QA: READY (`gate-3-qa.md`); `router gate-qa verify --gate 3` returned READY. Gates 1 and 2 are approved (a8eba31).

Sources: `03-program-design.md` (C26 to C49, Modules and interfaces, Test plan, Invariants, Threat model, Least confident decisions); `gate-3-qa.md`; `evidence/probe-3.md`, `probe-2.md`, `probe-1.md`, `red-team-3.md`, `threat-model-3.md`, `spec-1.md`, `impact-3.md`, `grounding-3.md`.

Approve Gate 3, or what should change?
