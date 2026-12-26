# Program Design: Python semantic map
## Clarifications and decisions
| ID | Class | Status | Owning Gate | Target Gate | Question or disposition | Selected value or policy | Decision source |
|---|---|---|---|---|---|---|---|
| C26 | current-Gate decision | resolved | Gate 3 | none | How `load_surface` knows to split Python ids by module (the Go stdlib surface has no `# package` lines, impact-3 §split_api) | A surface opts in with a header line `# split: module`; then every `# package <module> <module>` line must precede the items and ids split at the LONGEST declared module. Without the header the Go uppercase rule runs unchanged, so every Go surface parses byte-identically by construction. Python `# package` lines never write the global `PKG_NAMES` | evidence/impact-3.md §common.split_api |
| C27 | current-Gate decision | resolved | Gate 3 | none | What `since` / `as_of` mean for Python, and how mixed version formats are prevented (impact-3 §vkey) | Python `since` = `mypyX.Y.Z`, the surface version that first listed the item (the builder carries a known id's `since` forward from the previous surface file); `as_of` uses the same format. `vkey` returns `(format, tuple)` for `go`, `v` (semver) and `mypy`; `excluded_by` raises on a format mismatch instead of comparing. A surface bump therefore shows new names as unreviewed | evidence/impact-3.md §vkey; C23 |
| C28 | current-Gate decision | resolved | Gate 3 | none | Python symbol kinds (C21) and how mypy nodes map to them | Seven kinds. At module level: `FuncDef`/`OverloadedFuncDef`/`Decorator` → `function`; `TypeInfo` → `class`; `Var` → `variable`; public `TypeAlias` (209 in probe-2) → `alias`; `TypeVarExpr`/`ParamSpecExpr` are not items (typing machinery). Inside a class: `FuncDef`/`OverloadedFuncDef` → `method`; a `Decorator` → `property` when a decorator's RESOLVED fullname (mypy `RefExpr.fullname`, so an alias of `property` such as the one in typeshed's `enum` stub counts) is `builtins.property`, `functools.cached_property` or `abc.abstractproperty` (or, for an `OverloadedFuncDef`, when its first item is such a `Decorator`), otherwise `method` (static, class and abstract methods are `method`); any other class-level node is not an item, and `surface_python.py` prints its count to stderr; `Var` → `attribute`; a nested `TypeInfo` → `class` with id `M.Outer.Inner` and its members under it (`Sym.owner` = all but the last part). Kinds matched by name are `method, attribute, property`, held in `common.NAME_KINDS[lang]` so the three `name_groups` callers keep their signature. The schema kinds enum for Python is these seven | evidence/impact-3.md §name_groups; evidence/probe-2.md; Gate 3 QA review rounds QA6-R3, QA7-R3, QA8-N3 |
| C29 | current-Gate decision | resolved | Gate 3 | none | Who reads corpus.yaml and owns scope, pins and hostile-path filtering (C15, C16, C19) | One new module `tools/corpus.py` (`fetch`, `verify`, `files`) is the only reader of corpus.yaml; `tools/fetch-corpus.sh` becomes a one-line wrapper to `corpus.py fetch` so its documented command stays. Every corpus pin (Go included) becomes the full 40-character SHA of the SAME commit, so Go trees are unchanged | evidence/grounding-3.md §fetch-corpus.sh |
| C30 | current-Gate decision | resolved | Gate 3 | none | How the scan gets an explicit file list without moving Go numbers (gate-2-qa N3) | `tools/scan.sh` gains an opt-in `SCAN_FILES=<list>` mode (explicit targets, JSON only, stale JSON removed first); without it the Go directory mode is byte-for-byte today's. Only the Python regress loop sets it | evidence/grounding-3.md §scan.sh; gate-2-qa N3 |
| C31 | current-Gate decision | resolved | Gate 3 | none | How the per-corpus time and memory limits are enforced on this macOS host (no `timeout`, `ulimit -v` unenforced) | New `tools/limit.py`: a wall-clock timeout that kills the child's process group (exit 124) is the hard guarantee; `RLIMIT_AS` is set and enforced on Linux, best-effort on macOS (recorded limitation) | evidence/grounding-3.md §scan.sh |
| C32 | current-Gate decision | resolved | Gate 3 | none | How the three per-platform oracle runs merge (C24) | Each run writes its own TSV; the Makefile concatenates the three and `sort -u` removes duplicate sites and duplicate `#count` lines; recall reads the merged file | 02-architecture.md C24 |
| C33 | current-Gate decision | resolved | Gate 3 | none | Which rule shapes `lang/python.py` emits (probe-3) | Module-level function/class/variable: the qualified pattern alone (the engine resolves every import spelling). Members: `ctor` (assignment or `with ... as` from a constructor, plus the chained call), `typed` (`metavariable-type` with the public FQN; annotated names only), and opt-in `import` (name + import guard). Python `VIA = ("ctor", "typed")`; `var` is invalid for Python. Go's typed-metavariable shape does not parse for Python and is never emitted. Measured (probe-3 addendum): one `pattern-inside: import M ...` guard covers `import M`, `from M import x`, `import M as a` and function-local imports; `metavariable-type` resolves from-imported and aliased annotations | evidence/probe-3.md |
| C34 | current-Gate decision | resolved | Gate 3 | none | `# nosec` floor semantics and where the tool lives (C12) | `tools/gosec_recall.py` is renamed `tools/floor.py` with flags `--marker --ext --comment --next-line --label --files`; the defaults reproduce the Go run and its output line exactly; Python uses `--marker '#\s*nosec' --ext .py --comment '#' --label nosec-reviewed` and same-line matching (Bandit's rule) | evidence/grounding-3.md §gosec_recall.py |
| C35 | current-Gate decision | resolved | Gate 3 | none | Where points outside any function anchor (probe-3: module-level matches have no enclosing context) | `feed.py` records them with `scope: module`, `function: "<module>"`, `function_line: 1`, so compose still joins on a key | evidence/probe-3.md §Anchoring |
| C36 | current-Gate decision | resolved | Gate 3 | none | How recall reports the C19/C25 counted categories without disturbing Go (impact-3 §recall) | Oracle lines `#count\t<category>\t<file>\t<line>` (a prefix no Go reader uses). TOTAL gains `; counted any=N unchecked=N not-in-surface=N shadowed=N removed-module=N dunder=N private-name=N ambiguous=N refused-path=N` (the last three added by C63(5)) ONLY when the TSV has `#count` lines (Go TSVs have none, so Go TOTAL text is unchanged; the suffix never contains `sites 0,`). `#call` and `#fact` stay known and skipped; any other malformed line exits 2 with no TOTAL; `not-in-surface` > 0 exits 3 with no TOTAL | evidence/impact-3.md §recall.py |
| C37 | current-Gate decision | resolved | Gate 3 | none | How the Python tool tests run (no Python unit tests exist in the repo) | Standard-library `unittest` under `tests/tools/`: `make unit` (no mypy, part of `make check`) and `make oracle-test` (needs `.venv-oracle` with the hash-pinned mypy; not part of the no-network `make check`) | evidence/impact-3.md (all five: "no Python unit tests exist") |
| C38 | current-Gate decision | resolved | Gate 3 | none | Where refused-path counts go, and how the merge stays exact (threat-model-3 TM10) | `corpus.py files NAME --refused <tsv>` prints only paths on stdout (`.files` never has a `#` line) and writes one `#count\trefused-path\t-\t<n>` line per refused entry, with `n` distinct, to the refused file. The Makefile deletes old per-platform TSVs, merges with `LC_ALL=C sort -u` over explicit names, then appends the refused file after the dedupe | evidence/threat-model-3.md TM10 |
| C39 | current-Gate decision | resolved | Gate 3 | none | What mypy may read beyond the listed files (TM9) | `resolve.build` sets `follow_imports="skip"` (typeshed stubs are still followed; `follow_imports_for_stubs=False`). Every in-scope file is a `BuildSource`, so in-scope cross-module types resolve, and no unlisted corpus module is ever read. The oracle emits `#file`, sites and `#count` only for `BuildSource` paths | evidence/threat-model-3.md TM9 |
| C40 | current-Gate decision | resolved | Gate 3 | none | Which files are candidates for scope (TM13) | `corpus.py files` enumerates `git ls-files -z` at the verified pin, then applies `paths`/`exclude` and the refusals, so ignored or untracked leftovers never enter scope | evidence/threat-model-3.md TM13 |
| C41 | current-Gate decision | resolved | Gate 3 | none | How `scan.sh` reads the list, and remaining hardening (TM11, TM12, TM14 and the threat model's low items) | `scan.sh` reads the list with `while IFS= read -r` into a bash array under `set -f` and quotes every target, failing closed on E2BIG. `oracle-venv` installs with `--require-hashes --no-build-isolation`, with setuptools/wheel pinned and hashed in requirements.txt. `limit.py` starts the child with `start_new_session=True` and kills and waits for the whole session; `corpus.py files` also runs under `limit.py`. the `regress-go` and `regress-python` targets set `SHELL := bash` (target-specific) and begin their single recipe with `set -euo pipefail;` (Make 3.81 ignores `.SHELLFLAGS`). `fetch` sets `GIT_LFS_SKIP_SMUDGE=1`. `cache_dir` comes from `tempfile.mkdtemp` | evidence/threat-model-3.md TM11, TM12, TM14, omitted list |
| C43 | current-Gate decision | resolved | Gate 3 | none | How rules match every spelling code uses for an item (red-team-3 F1; measured: the surface holds `posixpath.join`, `asyncio.runners.run`, `builtins.open`, `io.TextIOBase.read`, not `os.path.join`, `asyncio.run`, `open`, `io.TextIOWrapper.read`) | The id stays C18's (the definition's public name). The resolver also records `aliases=` in `detail`: every other public spelling, meaning each public module that re-exports the object (explicitly or by `*`), and the bare name for `builtins` (440 items, in scope). `matching` emits a `pattern-either` over the id and every alias; `synth` writes one positive fixture line per spelling. A spelling shared by several ids (`os.path.join` for `posixpath.join` and `ntpath.join`) makes every such rule fire on it; fixtures annotate all of them through `name_hits`, and recall is unaffected because the per-platform oracle emits each id at that line | evidence/red-team-3.md F1; measured on probe-2's `objs-linux.json` |
| C44 | current-Gate decision | resolved | Gate 3 | none | Receivers of subclasses, overloaded and union returns, and method constructors (F4; measured: `read` is an item only at `io.TextIOBase`) | Class items carry `bases=`; `Index.subclasses(T)` is derived from it. `returns=` is a comma list of public class ids over all overloads and union members, with type arguments stripped. The `ctor` shape for a member of `T` uses the constructors of `T` and of every public subclass of `T`; the `typed` shape lists `T` and every public subclass. A method constructor (`sqlite3.Connection.cursor`) is written as `$R.cursor(...)` and makes that branch carry the `import` guard of its module | evidence/red-team-3.md F4 |
| C45 | current-Gate decision | resolved | Gate 3 | none | Go loops meet the Python map; the schema's `oneOf` rejects Go ids (F2) | Makefile: `GO_MAPS` / `PY_MAPS` are selected by each map's `lang` (read with `yq`-free `grep -l '^lang: go'`); Go corpora loop over `GO_MAPS` only, Python corpora over `PY_MAPS`. Schema: `api` and `as_of` use `if: {properties: {lang: {const: python}}} then … else …` at the top level, keeping the Go patterns unchanged | evidence/red-team-3.md F2 |
| C46 | current-Gate decision | resolved | Gate 3 | none | Exclusion globs must not cross module boundaries in Python (F3) | For a split-module surface a glob covers `sym` only when `pkg_of_pattern(pat, packages) == sym.pkg`: `os.*` covers `os.getcwd`, not `os.path.join`. Submodules need their own glob. Go is unchanged, since `/` already separates its sub-packages | evidence/red-team-3.md F3 |
| C47 | current-Gate decision | resolved | Gate 3 | none | How the C20 ceiling is computed (F5) | `oracle.py --receiver-forms <tsv>` (feasibility only, never in the recall TSV) writes `<id>\t<receiver-form>\t<file>\t<line>\t<guarded or unguarded>`, where receiver-form is one of `module`, `construct`, `local-ctor`, `local-annotated`, `local-other`, `attribute`, `self`, `parameter-annotated`, `parameter`, `return`, `any`. T26 reports the ceiling twice per corpus: with the `ctor`+`typed` shapes only, and with `import` added, and the `import` figure is paired with its fixture precision. The precision floor for `import` entries is C48 | evidence/red-team-3.md F5 |
| C48 | user clarification | resolved | Gate 3 | none | Precision floor for entries that use the name-only `import` shape (F5) | An entry using `via: import` must reach ≥ 90% precision (recall.py per-entry over-match) on every corpus where it produces ≥ 10 points; below that it is reduced to `ctor`+`typed`, and the recall lost is reported. The C20 ceiling with `import` counts only entries that clear this floor on the fixtures | user answer, Gate 3 grilling Q15 |
| C49 | current-Gate decision | resolved | Gate 3 | none | How complete I2's tripwire is (F6) and the pip floor edge case | I2's forbidden list adds `os.system`, `os.popen`, `os.exec*`, `os.spawn*`, `os.posix_spawn*`, `runpy`, `importlib.import_module`, `__import__` and `ctypes` (as imports and as attribute calls). It also flags any `Options` reference outside `resolve.build`, which catches aliases, and scans `build/surface_python.py` too. Unsafe controls: one file per added name. The Python regress loop records `.venv-oracle/bin/pip freeze` before and after it and fails on any difference (TM2). `floor.py` always runs for a Python corpus, with `--allow-empty`: zero markers in scope prints `nosec-reviewed lines covered: 0/0 (no markers in scope)` and exits 0. Go never passes the flag, so Go still refuses empty input | evidence/red-team-3.md F6, Limitations |
| C42 | user clarification | resolved | Gate 3 | none | Accept the macOS memory-limit gap (TM14(2)): on this host only the wall-clock timeout bounds a runaway oracle or scan | Accepted. Owner: the user (<maintainer email>). Rationale: the corpora are pip and borg pinned to reviewed full SHAs, the timeout ends every run, and a failed run publishes no number (C16). Revisit when a corpus is added that is not a well-known project, or when regress moves to CI (Linux, where `RLIMIT_AS` is enforced) | user answer, Gate 3 grilling Q14 |
| C60 | user clarification | resolved | Gate 3 | none | After slice 5's STOP (evidence/slice-5.md), how Python proceeds | A1+A2, with B's shapes only where A2 keeps builtins mapped: fix the oracle's f-string phantom sites (C61); fix the entry-set rule before measuring (C64); amend the shapes (C62); classify the ids pip and borg use without looking at their receiver forms and re-measure on that mapped set (Gate 4). The Gate 1 bar (01-product.md:17, recall over mapped items) is unchanged. The Gate 4 re-measure is bound by feasibility-1.md § Ways forward A2 points 2–5: fixed oracle and `forms_for`, per corpus; every `via: import` entry meets C48 on pip and borg; beside each TOTAL it reports the excluded ids' oracle rows and share per corpus, and recall over mapped member entries alone (T38). The re-measure's rule: GO only if recall over the mapped entries, engine-measured per entry with the fixed oracle and `forms_for`, is ≥ 90% on pip AND on borg (the Gate 1 bar). Member-only recall is reported beside it, with its per-entry shortfall listed, and is not a separate criterion (a stricter bar than 01-product.md:17 would need the user). This meets Gate 2 C20 as written: slice 5 stated the ceiling (STOP) and Gate 1 was reopened with the user, whose Q18 answer chose to classify the ids pip and borg use (C64, T37) before re-measuring; if the re-measure says STOP, Gate 1 is reopened with the user again before any further classification. | user answer, Gate 3 reopening Q18 ("do as you recommend"); evidence/feasibility-1.md § Ways forward |
| C61 | current-Gate decision | resolved | Gate 3 | none | The oracle's f-string phantom sites (feasibility-1.md § The oracle defect: mypy lowers every f-string to `"".join(...)` / `"{}".format(...)`, 875 pip and 1,135 borg rows) | `oracle.py` emits no site, and no `#count`, for the two nodes mypy's fastparse synthesises from an f-string: a `MemberExpr` `join` whose receiver is the `StrExpr("")` placed at an `ast.JoinedStr`'s (lineno, col_offset), and a `MemberExpr` `format` whose receiver is a `StrExpr` `{:{}}`, `{!r:{}}`, `{!s:{}}` or `{!a:{}}` placed at an `ast.FormattedValue`'s (lineno, col_offset). Every other node is emitted as usual, including calls and references inside replacement fields and nested format specs, and any real `.join`/`.format` on the same line. Checked by T34 | evidence/feasibility-1.md; evidence/slice-5.md finding 1 |
| C62 | current-Gate decision | resolved | Gate 3 | none | C33 amendment: the shape defects slice 5 measured (T7 D1–D5, B1–B11) | (1) Every bare builtin alias pattern `N(...)` (all `builtins` aliases; e.g. `open`, `eval`, `exec`, `compile`, `__import__`, `input`, `print`), in the qualified branch and wherever a `ctor` branch writes a builtin constructor (`open(...).read()`, `with open(...) as $X`), is emitted as two branches: inside `class $K: ...`, with only `pattern-not-inside: from $M import N / ...`; outside any class, with that clause plus `pattern-not-inside: def N(...): ... / ...`. A method named `N` does not shadow the builtin, so calls in or after it still match. A module-level `def N` after its use, `N = ...` and `import x as N` are known over-matches; a module-level `def N` shadowing a call inside a class, and a nested `def N` inside a method, are known over-match and miss respectively. (2) The `typed` shape writes a `builtins` owner by its short name (`type: str`, `type: bytes`), because `type: builtins.str` matches nothing (B1 vs B2); generic (`list[str]`, `IO[str]`), union (a PEP 604 `X`-or-`None` annotation, `Optional[X]`) and string annotations are known misses and count as misses in every ceiling. (3) For a MAPPED member of `builtins.str` or `builtins.bytes`, a literal-receiver branch `"...".m(...)` is added (B10, B11); it cannot tell `str` from `bytes`, so a mapped `str` member's branch also fires on `b"..."` receivers, and that over-match is reported per entry; it is zero today, because `bytes` has no `format` and C64 maps no other `str` member. (4) A member `m` of class `T` also gets a qualified branch for each public module variable, attribute or property whose `type=` names `T` or a public subclass (`M.v.m(...)`, e.g. `os.environ.get(...)`, over every spelling of `M.v`), and, for a member read on the class object itself (a classmethod, staticmethod or class attribute, e.g. `pathlib.Path.home()`, `bytes.fromhex(s)`), a qualified branch `M.T.m(...)` over every spelling of `T`. These are the C47 `module` receiver form, reached by the qualified pattern that probe-3 L1–L7 measured; T39 checks that `matching` emits them. No unguarded name-only shape is added (sensitivity (b): unsound) | evidence/feasibility-1.md Step 1, Sensitivity (b), Ways forward B; red-team recheck, slice 5 |
| C63 | current-Gate decision | resolved | Gate 3 | none | Record the design refinements slices 2 and 4 made, so this document matches the committed code | (1) `site_id` sends a member of a private class to the nearest public class in the receiver's MRO whose own MRO contains it (slice 2; replaces "first public holder"). (2) `TYPESHED_SHA256` covers `stdlib/**` plus `stubs/mypy-extensions/**` (slice 2). (3) A name defined in place in a public module is an item whatever `__all__` says; a public alias of a private class becomes that class (slice 2). (4) Q17: private classes reachable from public items are items under their own id, with a `type=` detail on variables, attributes and properties (slice 4). (5) The oracle's `#count` categories are `any`, `unchecked`, `shadowed`, `removed-module`, `dunder`, `private-name`, `ambiguous` and `not-in-surface`; a module is stdlib only when its real path is its own pinned stub (slice 4) | evidence/slice-2.md, evidence/slice-4.md, 00-status.md Q17 |
| C64 | current-Gate decision | resolved | Gate 3 | none | The entry-set rule for builtins, fixed BEFORE any measurement on the mapped set (A2 point 1) | Go precedent (maps/go.yaml): every symbol of a package is read; those with a role are mapped; a remainder `<pkg>.*` records the rest (roles.yaml `remainder-exclusion`). `strings.*` L1551, `bytes.*` L1234, `slices.*` L1545, `maps.*` L1419, `sort.*` L1547, `math.*` L1421, `unicode.*` L1585, `cmp.*` L1236 map nothing; `strconv.*` L1549 is a remainder after `Atoi`/`Parse*` (sanitizer/type-coerce) and `Unquote*` (propagator/copy), L1043–L1050; codec decoders are propagator/copy (`encoding/hex` L329–L330, base32/base64 L311–L315), encoders are not mapped; `fmt.Sprintf` propagator/format L423, `fmt.Println` sink/log-write L418, `fmt.Scan` source/ipc L419. Rule, one criterion for members and module-level items: (1) Every `builtins` item is read. An item whose only effect is general value manipulation is EXCLUDED with reason "general value manipulation (Go precedent: strings/bytes/slices/maps/math excluded; strconv remainder)". This is the complete list, fixed now: every member of `str`, `bytes`, `bytearray`, `memoryview`, `list`, `tuple`, `dict`, `set`, `frozenset`, `int`, `float`, `complex`, `bool`, `range`, `slice`, `object`, except those in (2); and the module-level items `abs`, `aiter`, `all`, `anext`, `any`, `bin`, `bool`, `bytearray`, `bytes`, `callable`, `chr`, `classmethod`, `dict`, `divmod`, `enumerate`, `filter`, `frozenset`, `function`, `hash`, `hex`, `id`, `isinstance`, `issubclass`, `iter`, `len`, `list`, `map`, `max`, `memoryview`, `min`, `next`, `object`, `oct`, `ord`, `pow`, `property`, `range`, `reversed`, `round`, `set`, `slice`, `sorted`, `staticmethod`, `sum`, `super`, `tuple`, `type`, `zip`, `Ellipsis`, `ellipsis`, `NotImplemented`. (2) The only exceptions, fixed now by their Go analogue: `str.format`, `str.format_map`, module-level `format` → propagator/format (fmt.Sprintf L423); module-level `str`, `repr`, `ascii` → propagator/format (fmt.Sprint L422); `bytes.fromhex`, `bytearray.fromhex` → propagator/copy (hex.DecodeString L330); module-level `int`, `float`, `complex` → sanitizer/type-coerce (strconv.ParseInt/ParseFloat/ParseComplex L1043–L1050). (3) Every other item is classified one by one by `schema/roles.yaml`, citing a go.yaml line where an analogue exists; among `builtins` that is `open`, `eval`, `exec`, `compile`, `input`, `print`, `breakpoint`, `getattr`, `setattr`, `delattr`, `hasattr`, `vars`, `dir`, `globals`, `locals`, `help`, `exit`, `quit`, `copyright`, `credits`, `license`, every exception and warning class, and the aliases `EnvironmentError`, `IOError`, `WindowsError`. (4) The rule is applied without looking at receiver forms, corpus counts or any ceiling; changing (1)–(2) later needs a new C row stating the figures known when it was made | maps/go.yaml; schema/roles.yaml; red-team recheck, slice 5 (A2 point 1) |
| C65 | user clarification | resolved | Gate 3 | none | How deep security review goes, so it stops costing more than it returns (slices 3 and 4 took 4 and 5 rounds, mostly on hostile-corpus edges) | The scope rule and the two-round cap in § Threat model "Review scope (C65)". It does not relax Gate 2 C13–C17: a defect in those guarantees (own `Options`, no install, pins, full-SHA verified corpora, fail-closed runs, stdlib-only resolution with shadowing reported, refused hostile paths; tests T11–T23, T30, T31, T33) still blocks, for any repository. C65 bounds only how far a review chases edge cases outside them. The gates, the C20 checkpoint and code review are unchanged | user answer, 2026-09-24 ("lets manage this better so we dont waste too much time on the security review, we need to keep going forward, but solid") |
| C69 | current-Gate decision | resolved | Gate 3 | none | C33 amendment: a WRITE-role variable such as `shutil.rmtree` is matched only as an assignment, so `shutil.rmtree(p)` is never reported (slice 8 red-team finding 1; feasibility-2.md § Limitations) | `matching` emits `M.N` for a `variable` or `alias` in EVERY role, and never `M.N = $V`. The engine matches that one pattern in a call (including a from-import alias call), a reference and an assignment target (probe-5 § 1). `recall.forms_for` scores `variable`/`alias` as `{ref, call}`, plus `write` in a WRITE role (Go's recall.py L36–37 precedent). `name_hits` applies no form test to `variable`/`alias` in a WRITE role. `synth` writes a call line, a reference line and, in a WRITE role, an assignment line for each spelling. In a WRITE role every read is a point: `name in sys.modules` becomes a sink point, and the slice 11 source-sink read-out reads these. The same bare shape is the only way to catch the real writes `sys.path.insert(...)` and `sys.modules[n] = m`, which the oracle scores as `ref` (red-team-3c Q1). No decision in entry-set-1.yaml changes | evidence/probe-5.md § 1; evidence/feasibility-2.md § Red-team review F1 |
| C70 | current-Gate decision | resolved | Gate 3 | none | C33 amendment: a WRITE-role attribute or property whose effect is a read (`wfile`, `Popen.stdin`) scores 0 rows under the write-only shape (slice 8 red-team finding 2) | In a WRITE role, an `attribute`/`property` uses the bare member shape `$X.m` on every receiver branch, with no `not_assigned` wrapper and no `$X.m = $V` shape. That one pattern matches a read and an assignment target (probe-5 § 1). `recall.forms_for` scores it `{ref, write}`. `name_hits` applies no form test to it in a WRITE role. A non-WRITE-role attribute/property keeps `$X.m` wrapped by `not_assigned` and form `{ref}` | evidence/probe-5.md § 1; evidence/feasibility-2.md § Red-team review F2 |
| C71 | current-Gate decision | resolved | Gate 3 | none | C44 amendment: the `import builtins` guard that nearly no code writes (slice 8 red-team finding 5) | A member whose owner's module is `builtins` gets no `import` branch, whatever its `via` says, and `by_name` emits no `member` tuple for it. A method constructor from `builtins` (`str.lower` for a `str` member) is left out of every `ctor` branch, because it would need that guard. Slice 8 measured GO with both of these inert, so recall does not move. The literal branch (C62(3)), `typed` and the qualified holders stay | evidence/feasibility-2.md § How the rules were written, choice 2 |
| C72 | current-Gate decision | resolved | Gate 3 | none | The engine's per-rule timeout (default 5 s) drops a large rule's points on a file with an error, which cost 5 borg rows of `builtins.str.format` in slice 8 | One rule per (entry, label), as today. No chunking. `scan.sh` passes `--timeout 0` in `SCAN_FILES` mode, which is the Python path only; Go scans keep today's flags. A runaway rule is then bounded by the `limit.py` wall clock (`SCAN_SECONDS`, TM5), which fails the corpus closed. Measured on borg with slice 8's set, split per (entry, form, main/import branch) into 344 rules: chunked with the default timeout took 50.18 s, and unchunked with `--timeout 0` took 51.27 s. Both gave the identical 2,230 points and 0 errors. Per-(entry, label) rules are first timed in the slice 10/11 regress evidence, which reports scan wall time against `SCAN_SECONDS`. Rejected: chunking, which needs a positive fixture line for every chunk id, and collapsing alternatives with `metavariable-pattern`, which over-matches (probe-5 § 2) | evidence/probe-5.md § 2 |
| C73 | current-Gate decision | resolved | Gate 3 | none | A two-way import binds the name to its last import (borg `archiver/tar_cmds.py` 10–13: `compression.zstd` or `backports.zstd`) | Recorded as an engine limit. No shape is added. The misses stay in recall, which is 6 borg rows of `compression.zstd.ZstdFile` today. A pattern for the other module would label the backport as stdlib | evidence/probe-5.md § 3; evidence/feasibility-2.md § Limitations |
| C75 | current-Gate decision | resolved | Gate 3 | none | C44 amendment: base-class over-reach (slice 13 finding 1; `io.IOBase.read` fired on every `open(p).read()`, which the oracle files under `io.TextIOBase.read`) | For a member `T.m`, the receiver set is `T` plus each public subclass `S` of `T` whose MRO resolves `m` to `T`: no class before `T` on `Index.mro(S)` has the surface id `X.m`. `bases=` lists a class's public bases in declaration order: a private base is replaced in place by its own ordered public bases, and the first occurrence is kept. This means `tools/oracle/python/resolve.py` `_bases` must stop sorting (red-team-3d F1: sorted order reversed `ThreadingHTTPServer`'s MRO, and caused the two apparent C3 failures). Regenerating the surface changes only the order inside `bases=`. `Index.mro(S)` is C3 over that order. A class missing from the surface counts as having no bases. The two C3 failures seen under the sorted order both succeed in declaration order (red-team-3d). Whether every surface class does is checked, not assumed: T44 counts the classes that fall back on the regenerated surface, and each one is listed. The fallback is a left-to-right depth-first order that keeps each class's last occurrence, and it is reported for every class it is used for. Declarations: `Index.mro(S) -> list[str]`; `Index.receivers(T, m) -> list[str]` (T plus the qualifying subclasses); `Index.ctors(T, m)` and `Index.typed_holders(T, m)` take the member name, because the receiver set depends on it. This set replaces `Index.subclasses(T)` wherever a receiver is derived: the `typed` branches, `Index.ctors(T)` (classes and their `returns=` constructors), `Index.typed_holders(T)` (C62(4)), and the fixture side (`synth` receivers and QA8-R1 expected hits). The import guards (C59) are unchanged. It is the oracle's own nearest-declaring rule (C63(1)). Measured (probe-6 v1, which used the old sorted `bases=`): over-match falls 123 to 99 on pip and 224 to 165 on borg, and found is unchanged at 1236 and 1273. The slice that implements C75 re-measures with declaration order. red-team-3d estimates, from the typeshed source, that about 30 unmapped members and no mapped member change their receiver set between the two orders | evidence/probe-6.md § The rules as implemented, § Results; evidence/slice-13.md finding 1 |
| C76 | current-Gate decision | resolved | Gate 3 | none | C44 amendment: a name-only method constructor matching its own assignment (slice 13 finding 2; `console = console.copy()` on a dict matched `pathlib.Path.copy` and invented a source-sink function in pip; `url = url.replace(...)` matched `pathlib.Path.replace`) | Method-constructor branches stay name-only as C44 has them: any `$R`, plus the module import guard. Each assignment form (`$X = $R.n(...)` then a use of `$X`, and `with $R.n(...) as $X:`) gains `pattern-not-inside: $X = $R.n(...)`, one per method name `n`. `$X` and `$R` are already bound there, so the clause removes only a use inside the assignment that binds `$X`. Measured (probe-6 v1+2s against v1): pip over-match falls 99 to 90 and borg 165 to 164. The `wheel.py:274` function and all six self-assigned `Path.replace` points are gone, and no true site is lost (found stays 1236 and 1273; all 23 pip logger sites are kept). Rejected: anchoring `$R` to a typed or constructed instance of the method's class (probe-6 v12bc). It removes more name-only matches, but loses 26 true sites (pip recall 92.3% to 90.6%; the 23 loggers come from pip's own `getLogger` wrapper). As first specified it also cost 7 to 10 times the scan time. Also rejected for now: (b) no method constructors for `str`/`bytes` owners, which loses 1 borg site. Remaining limit: a name-only constructor still binds an unrelated receiver when the use comes after the assignment (pip `locations/__init__.py:96`) | evidence/probe-6.md § Addendum: v1+2s, § Recommendation; evidence/slice-13.md finding 2 |

Gate QA notes carried from Gate 2: N3 → C30. N4 → the `name_hits` contract below takes the `by_name` construction (generate.py L102–103) as well as L122–140. N5 → pip `distutils` use and borg layout are re-measured by the first slice against the full-SHA pins (C29) and written to evidence then. N6 → Gate 2 is approved and no longer edited.

## Files
- `build/common.py` — change: `split_api` longest-module mode (C26), `vkey`/`excluded_by` formats (C27), `NAME_KINDS` (C28), `Sym.owner` = all but the last name part; `surface_header` helper for fmt_map.
- `schema/map.schema.json` — change: `lang` adds `python`; `api` accepts the Python id shape; `as_of` accepts `mypyX.Y.Z`; `exclusion.kinds` adds the C28 kinds.
- `build/validate.py` — change: rejects a `via` value not in `lg.VIA_ENUM` for the map's language; stale-exclusion check uses `glob_covers`.
- `build/fmt_map.py` — change: groups by `split_api(api, packages)` with the packages of the map's surface; imports `pkg_of_pattern` from common.
- `build/coverage.py` — change: `dispositions` passes the surface's packages to `excluded_by` (C46).
- `build/generate.py` — change: `EXT` → `lg.EXT`, base surface → `lg.BASE_SURFACE`, Go name-hit code → `lg.by_name` / `lg.name_hits`.
- `build/lang/go.py` — change: gains `EXT`, `BASE_SURFACE`, `VIA_ENUM`, `by_name`, `name_hits` (moved code, same behaviour); `synth` L361 `{lit} & role_apis` becomes `{lit} & role_apis.keys()` because `role_apis` is now a dict (same result), and `synth` gains a trailing `file_imports=None` parameter it ignores.
- `build/lang/python.py` — new: the per-language contract for Python.
- `build/surface_python.py` — new: typeshed → `coverage/python-api-surface.txt`.
- `coverage/python-api-surface.txt`, `maps/python.yaml`, `coverage/python-coverage.json`, `rules/python/`, `tests/python/generated/` — new (generated except the map).
- `tests/python/poi-<role>.py` — new hand fixtures: every probe-3 form, plus tricky entries.
- `tests/python/shapes/*.py` — new hand fixtures that only `tests/tools/test_lang_python.py` reads (T35, T36, T39, T40, T41, T44, T45), including `variable.py` and `attribute.py`. They mark each expected line with a `# EXPECT MATCH` or `# EXPECT NO-MATCH` comment and carry no `# ruleid:`/`# ok:` annotation, so `tools/test-rules.sh` (L38–40) never counts one of their lines as a generated rule's positive (I5).
- `tools/oracle/python/resolve.py` — new: pins, the only mypy `Options` builder, the shared resolver (C13, C17, C18). C75 changes `_bases` to keep declaration order, and the regenerated `coverage/python-api-surface.txt` differs only in the order within `bases=`.
- `tools/oracle/python/oracle.py` — new: corpus → oracle TSV.
- `tools/oracle/python/requirements.txt` — new: mypy 2.3.1 and dependencies with hashes.
- `tools/corpus.py` — new: corpus.yaml reader, fetch, verify, scoped file list (C29).
- `tools/fetch-corpus.sh` — change: wrapper to `corpus.py fetch`.
- `tools/limit.py` — new: timeout and memory limit for a child command (C31).
- `tools/scan.sh` — change: opt-in `SCAN_FILES` mode (C30).
- `tools/feed.py` — change: Python test flag, module scope (C35), refused paths.
- `tools/recall.py` — change: Python kinds, `#count` categories, fail-closed exits (C36).
- `tools/gosec_recall.py` → `tools/floor.py` — rename + flags (C34).
- `docs/plans/python-map/evidence/entry-ids.py` — new, evidence: lists the distinct oracle ids pip and borg use, ids only (T37).
- `docs/plans/python-map/evidence/entry-set-1.yaml` — new, evidence: the classification of those ids under C64 and `schema/roles.yaml`, in the `maps/` entry/exclusion format; later imported into `maps/python.yaml` (T37).
- `docs/plans/python-map/evidence/remeasure.py` and `evidence/feasibility-2.md` — new, evidence: per-entry engine-measured recall on the mapped set, the C60 GO rule, and the T38 report lines.
- `corpus.yaml` — change: full SHAs; pip and borg with `paths`/`exclude`.
- `Makefile` — change: `unit`, `oracle-venv`, `oracle-test`, `surface-python`; `regress` splits into `regress-go` (over `GO_MAPS`) and `regress-python` (over `PY_MAPS`), both failing closed; `validate`, `fmt`, `drift` and `generate` keep iterating all `MAPS`.
- `tests/tools/test_*.py` — new unit and integration tests (C37); `tests/python/oracle/` — new oracle fixture corpora (canary, shadowing, removed module, platform branch, `Any`).
- `docs/TOOLING.md`, `docs/ENGINE-NOTES.md`, `docs/DECISIONS.md`, `docs/BASELINES.md`, `CLAUDE.md` — change: document the new tools, Python engine shapes (probe-3), D24, Python baselines.

## Modules and interfaces
Programming entry points stay the CLIs and make targets; no library API is published.

### `build/common.py` (existing, changed)
Purpose: shared map/surface model for every language.
Provides: surface loading, id splitting, version comparison, name groups.
Owns: `Sym`; the surface TSV format; `NAME_KINDS`.
Public types and values: `Sym(id, kind, since, deprecated, detail, pkg, name)`; `owner` = `name` minus its last dotted part or `None`; `member` = last part. `NAME_KINDS: dict[str, tuple[str, ...]] = {"go": ("method", "imethod", "field"), "python": ("method", "attribute", "property")}`.
Callers and visibility: module-internal to the repo; imported by validate, generate, coverage, fmt_map, overlay, recall, lang/go.

#### `load_surface` (changed)
Declaration: `def load_surface(path: str) -> dict[str, Sym]`
Accepts: a surface TSV; optional header `# split: module`.
Returns: `{id: Sym}`. With `# split: module`, `Sym.pkg` is the longest `# package` module that prefixes the id followed by `.`; otherwise today's Go rule.
Rejects: split-module surface with an item whose id has no declared module prefix, or an item before the `# package` lines → `ValueError("<path>:<line>: no declared module for <id>")`.
Effects: Go surfaces still update `PKG_NAMES`; split-module surfaces do not.
Checks: T1, T2.

#### `split_api` (changed)
Declaration: `def split_api(api: str, packages: frozenset[str] | None = None) -> tuple[str, str]`
Returns: `packages` given → `(longest p with api.startswith(p + "."), rest)`; `None` → the Go rule, unchanged.
Rejects: `packages` given and no prefix → `ValueError`.
Checks: T1, T2.

#### `surface_header` (proposed)
Declaration: `def surface_header(path: str) -> tuple[str, frozenset[str] | None]`
Returns: `("module", packages)` for a split-module surface, `("go", None)` otherwise; reads only leading `#` lines. Every caller passes the second element straight through as `packages`, so Go always gets `None`, never an empty set.
Checks: T4.

#### `vkey` / `excluded_by` (changed)
Declaration: `def vkey(v: str) -> tuple[str, tuple[int, int, int]]`; `def excluded_by(sym: Sym, exclusions: list[dict], packages: frozenset[str] | None = None) -> dict | None`; `def glob_covers(pat: str, sym: Sym, packages: frozenset[str] | None) -> bool`; `def pkg_of_pattern(pat: str, packages: frozenset[str] | None = None) -> str` (moved from fmt_map.py; Go behaviour unchanged when `packages is None`). With `packages`, the result is the longest declared module `m` such that the glob text itself starts with `m + "."` and that prefix contains no `*`, `?` or `[`: `os.*` → `os`, `os.path.*` → `os.path`, `os.path.join*` → `os.path`. No such module, as in `os*` or `*`, raises `ValueError("<pat>: glob must start with a declared module")`, which validate reports as an error, so a Python glob can never span modules.
Accepts: `go1`, `go1.25` → `("go", …)`; `v1.2.3…` → `("v", …)`; `mypy2.3.1` → `("mypy", …)`.
Returns: `excluded_by` as today; a glob covers a symbol only if `vkey(sym.since) <= vkey(as_of)` within ONE format and `glob_covers(pat, sym, packages)`: `fnmatchcase(sym.id, pat)`, and, when `packages` is given, `pkg_of_pattern(pat, packages) == sym.pkg` (C46). `coverage.dispositions` passes `surface_header(doc["surface"])[1]`, which is `None` for Go; `validate.py`'s stale-exclusion check uses `glob_covers` with the same packages.
Rejects: unknown format → `ValueError("bad version")`; formats differ → `ValueError("<id>: since <a> and as_of <b> are different version formats")`.
Checks: T3, T1.

#### `name_groups` (changed)
Declaration: unchanged `def name_groups(doc, surface)`; the kind filter becomes `NAME_KINDS[doc["lang"]]`.
Checks: T1 (Go output unchanged), T8.

### `schema/map.schema.json` and `build/validate.py` (existing, changed)
`lang` enum `["go", "python"]`. The language-specific constraints move out of the shared `$defs` into a top-level `if: {properties: {lang: {const: "python"}}}` / `then` / `else` (C45):
- `$defs.api` becomes `{"type": "string"}`; the current Go pattern moves unchanged into `else` as `properties.entries.items.properties.api.pattern`, and `then` sets `^[A-Za-z_][A-Za-z0-9_]*(\.[A-Za-z_][A-Za-z0-9_]*)+$`.
- `exclusion.as_of`: `else` keeps `^(go1(\.\d+)?|v\d+\.\d+\.\d+\S*)$`; `then` sets `^mypy\d+\.\d+\.\d+$`.
- `exclusion.kinds` items: `else` keeps the Go enum `func, method, field, type, imethod, var`; `then` sets `function, class, variable, alias, method, attribute, property` (C21, C28).

The `then`/`else` branches only add `pattern`/`enum` constraints to properties that `entry` and `exclusion` already declare, so the `additionalProperties: false` at L7, L80 and L193 is unaffected (grounding-3 §schema). Go maps therefore meet exactly today's constraints. `validate(path)` additionally imports `lang.<lang>` and reports `entries[i]: via <v> not valid for <lang>` when `v ∉ lg.VIA_ENUM`.
Checks: T5.

### `build/fmt_map.py` (existing, changed)
`render(text)` groups entries by `split_api(api, packages)` and exclusions by `pkg_of_pattern(pat, packages)`, where `packages` comes from `surface_header(doc["surface"])`; with Go surfaces `packages` is `None`, so output is unchanged.
Checks: T4, T1.

### `build/generate.py` (existing, changed)
`build(map_path, out_root)` keeps its signature. Changes:
- file extension `lg.EXT`;
- base surface `lg.BASE_SURFACE` (Go: `"coverage/go-api-surface.txt"`, loaded only when the map's own surface differs; Python: `None`, no base);
- fixture generation runs in two passes per role (QA9-R2):
  1. **Pack.** Assign every item to a file by the existing qualifier rule (L108–119), accumulating each file's `imports`.
  2. **Synthesize and annotate**, per file: `lg.synth(sym, labels, idx, role_apis, n, via, file_imports)` for each item with the same `n` as today, then for each line `extra = lg.name_hits(by, need, file_imports, body, line, idx, role in lg.WRITE_ROLES)`, where `by = lg.by_name(items)`.
  
  Both passes replace generate.py L102–103, L129–134 and `_typed_as_other` L162–174. `name_hits` receives the entry's own `need` AND the final `file_imports`: Go keeps using `need` exactly as today, so its output is byte-identical (T1), while Python tests guards against `file_imports`, which is what the engine sees.

The decoy/positive update at L135–140 stays in generate.py.
Checks: T1, T6.

### `build/lang/<lang>.py` contract (existing for Go; proposed for Python)
Every language module provides:

| Name | Declaration | Meaning |
|---|---|---|
| `EXT` | `str` | fixture file extension (`"go"`, `"py"`) |
| `BASE_SURFACE` | `str \| None` | extra surface merged for constructor lookup |
| `VIA`, `VIA_ENUM` | `tuple[str, ...]` | default receiver shapes; values valid in a map |
| `WRITE_ROLES` | `tuple[str, ...]` | roles where a member access is a write |
| `Index` | `Index(surface: dict[str, Sym])` with `module_quals(pkg) -> list[str]`, `owners_of(pkg, member) -> list[str]` | lookup over the merged surface |
| `qualifier` | `(pkg) -> str` | the name code uses for the module |
| `matching` | `(sym, labels, idx, via) -> dict` | Opengrep matching body |
| `not_assigned` | `(sym, labels, main) -> dict` | read-guard for member reads |
| `imports_for` | `(sym, idx) -> set[str]` | imports a fixture needs |
| `synth` | `(sym, labels, idx, role_apis, n, via, file_imports) -> (bodies, decls)` (Go ignores `file_imports`; Python's constructor-reach hits need it); `role_apis: dict[api, via]` (Go's L361 intersection uses `.keys()`) | fixture lines `(line, hits, decoy)`, with `hits` including every other entry whose shape reaches the line (Python) |
| `render` | `(imports, items, rid_by_api) -> str` | a fixture file |
| `by_name` | `(items) -> list[tuple]` (tuple shape is per language; opaque to generate.py) | the role's name-matched entries |
| `name_hits` | `(by_name, need, file_imports, body, line, idx, write) -> set[str]` (Go uses `need`, Python `file_imports`) | extra apis a name-matched entry hits on `line` |

Go values: `EXT="go"`, `VIA_ENUM=("typed","var","ctor","import")`, `by_name`/`name_hits` = the moved generate.py code.

### `build/lang/python.py` (proposed)
Purpose: turn a Python map entry into Opengrep rules and self-testing fixtures using only probe-3-measured shapes.
Owns: Python pattern shapes; Python fixture syntax (`# ruleid: <ids>` on the line above a positive, `# ok: <ids>` above a decoy).
Public values:
- `EXT = "py"`, `BASE_SURFACE = None`
- `VIA = ("ctor", "typed")`, `VIA_ENUM = ("typed", "ctor", "import")`
- `WRITE_ROLES = ("config", "sink")`
- `qualifier(pkg) = pkg`, the full dotted module, so fixtures write `import os.path`.

#### `matching`
Declaration: `def matching(sym, labels, idx, via=VIA) -> dict`
Returns, by `sym.kind` (`M` = module, `N` = name, `m` = member, `T` = public owner id, `C` = each constructor of `T` from `Index.ctors`):
Every branch below is emitted once per spelling (the id and each alias, C43); a bare builtin alias is written as `N(...)`.
- `function`, `class`: `{"pattern": "M.N(...)"}`.
- `variable`, `alias`: `{"pattern": "M.N"}` in every role (C69). It matches a call, a reference and an assignment target.
- `method`:
  - ctor: `$X.m(...)` inside `$X = C(...)` … or `with C(...) as $X:` …, and `C(...).m(...)`.
  - typed: `$X.m(...)` + `metavariable-type: {metavariable: $X, type: T}`.
  - import: `$X.m(...)` + a `pattern-either` of `pattern-inside: import G ...` over the entry's guard modules (the owner's module and the modules of its public subclasses; one guard per module covers every import spelling, probe-3 addendum).
- `attribute`, `property`: the same receivers with `$X.m`. In a non-WRITE role it is wrapped by `not_assigned`. In a WRITE role it is bare, with no wrapper, so it matches both reads and assignment targets (C70).

Amended by C62: (1) a bare builtin alias pattern is emitted as the two class-aware branches with their `pattern-not-inside` decoy clauses; (2) the `typed` shape writes a `builtins` owner by its short name; (3) a mapped `builtins.str`/`bytes` member adds a literal-receiver branch `"...".m(...)`; (4) for `method`, `attribute` and `property`, two more qualified branches: `M.v.m(...)` (or `M.v.m` for a read) for every public module variable, attribute or property `M.v` whose `type=` names `T` or a public subclass, over every spelling of `M.v`, found through `Index.typed_holders(T)` (from the surface's `type=` field); and `M.T.m(...)` on the class object, over every spelling of `T`, for a member readable on the class (classmethod, staticmethod, class attribute). Checks: T35, T36, T39.

Amended by C69–C71:
- (C69) `variable`/`alias` is the bare `M.N` in every role.
- (C70) A WRITE-role `attribute`/`property` is the bare `$X.m` on every receiver branch.
- (C71) A member whose owner's module is `builtins` gets no `import` branch, and no `builtins` method constructor appears in any `ctor` branch.

`matching` emits exactly one rule body per (entry, label), whatever its number of alternatives (C72). Checks: T40, T41, T42.
Rejects: an unknown kind → `ValueError(<id>: kind <k>)`; `via` value `var` → `ValueError`.
Uses: `Index.ctors(T)`: every function, class or method whose `returns=` names `T` or a public subclass of `T`, plus those classes themselves. A method constructor is written `$R.<m>(...)` and its branch carries `pattern-inside: import <its module> ...` (C44). `Index.subclasses(T)` comes from `bases=`; the `typed` shape lists `T` and every public subclass.
Amended by C75 and C76. (C75) Wherever a receiver of member `T.m` is derived (`typed`, `Index.ctors(T, m)`, `Index.typed_holders(T, m)`, and the fixture side), "public subclass of `T`" means a public subclass whose MRO resolves `m` to `T` (`Index.receivers(T, m)` over `Index.mro`, which is C3 over `bases=` in declaration order). (C76) Each assignment form of a method-constructor branch carries `pattern-not-inside: $X = $R.n(...)`, so a use inside the assignment that binds `$X` does not match. Checks: T44, T45, T46.
Checks: T6, T7.

#### `by_name`, `name_hits` (C43)
Declaration: `def by_name(items) -> list[tuple[str, str, str, str, str]]` returns `(match_kind, spelling, module, api, kind)` tuples of two match kinds:
- `("dotted", spelling, module, api, kind)` for every spelling (the id and each alias) of every item in the role. `module` is the spelling's own module, the longest declared module that prefixes the spelling: for the alias `os.path.join` of `ntpath.join` it is `os.path`, not `ntpath`. A bare builtin gets `module = "builtins"`.
- `("member", member, module-of-owner, api, kind)` for `via: import` entries of the kinds method, attribute and property, as Go's `(pkg, member, api, owner)` tuples.

`def name_hits(by_name, need, file_imports, body, line, idx, write: bool) -> set[str]` applies the same FORM test as the entry's rule, where `write` is true when the role is in `WRITE_ROLES`. The tuples carry the item kind as a fifth field: `(match_kind, spelling_or_member, module, api, kind)`. The form tests are:
- call kinds (`function`, `class`, `method`): the name must be followed by `\s*\(`;
- `variable`, `alias`: no form test in any role, because the rule is the bare `M.N`, which matches every occurrence (C69);
- `attribute`, `property`: in a non-WRITE role the name must NOT be followed by `\s*=(?!=)`; in a WRITE role there is no form test (C70).

On top of the form test:
- `dotted`: the spelling occurs as a whole dotted name, `(?<![\w.])<spelling>(?![\w])`, and `module` is met by `file_imports` or is `builtins`.
- `member`: `.<member>` occurs, and one of the entry's guard modules G is met by an import in `file_imports`. A member owned by `builtins` has no `member` tuple (C71).

A guard or module G is met by an import I when `I == G` or `I.startswith(G + ".")`, which is the engine's rule measured in probe-3 addendum 2 and Go's L129 rule. `--receiver-forms` uses the same rule to decide `guarded`.

So a decoy such as `f = subprocess.run` gets no extra hit, because it is not a call. Go's `name_hits` keeps its existing signature semantics; generate.py passes `write` to both languages, and Go ignores it. There are no further exclusions, because the Python `import` branch has no `pattern-not`: the fixture annotation applies exactly the same test as the rule. Go's two exclusions (module qualifier, `_typed_as_other`) mirror the Go import branch's two `pattern-not` lists and stay in `lang/go.py`; Python provides no `typed_as_other`.

The contract table's `by_name` row is language-specific in its tuple shape; generate.py passes the list back to `name_hits` without looking inside it.

Effect: a fixture line `os.path.join(a)` written for `posixpath.join` is annotated with both `posixpath.join` and `ntpath.join`. A line `cur.execute(q)` in a file importing `sqlite3` is annotated with every `via: import` entry named `execute` in `sqlite3`. Recall needs no grouping for aliases, because the per-platform oracle runs emit both ids at that line (C32) and both rules fire.
Checks: T6, T8.

#### `synth`, `render`
Each body goes inside its own `def _f<n>():` so every point has an anchor. `render` writes the imports at the top.

Receivers:
- `synth` writes one positive line per spelling (C43). For a `variable`/`alias` it writes a call positive and a reference positive per spelling, plus an assignment-target positive in a WRITE role (C69). For a WRITE-role `attribute`/`property` it writes both a read positive and an assignment-target positive per receiver shape (C70).
- For a member entry, it writes one positive per receiver shape in its `via`:
  - a `ctor` line uses the first NON-method constructor of `Index.ctors(T)` in sorted order, or the first method constructor only when `T` has no other kind;
  - a `typed` line uses the annotation `T`.

Expected hits on a line (QA8-R1). For every other entry `E'` in `role_apis` with the same member name, whose rule matches the line's form (call for `method`; for `attribute`/`property`, read in a non-WRITE role, and every occurrence in a WRITE role, C70), the line is also annotated with `E'` exactly when `E'`'s own rule reaches the line's receiver:
- a `ctor` line built by a function or class constructor `C` is reached when `C ∈ Index.ctors(owner(E'))` and `ctor ∈ via(E')`;
- a `ctor` line built by a method constructor spelled `$R.<m>(...)` is reached, as the rule matches it, when `Index.ctors(owner(E'))` contains ANY method constructor named `<m>` whose module guard is met by `file_imports`, and `ctor ∈ via(E')`;
- a `typed` line with annotation `T` is reached when `T ∈ {owner(E')} ∪ Index.subclasses(owner(E'))` and `typed ∈ via(E')`.
- a method constructor from `builtins` never makes a `ctor` line reached, and `synth` never picks one (C71).

Python's `synth` computes these receiver-reach hits itself, using `file_imports` for the method-constructor guard; `name_hits` adds only the `dotted` and `member` hits. Rules and annotations are therefore derived from the same `Index` relation. For example, `open(p).read()` carries every `read` entry of the role that its receiver resolves to under C75. `builtins.open` returns `io.TextIOWrapper`, the `io.Buffered*` classes and `io.FileIO`, so the line carries `io.TextIOBase.read`, `io.BufferedIOBase.read` and `io.FileIO.read` when they are in the role. It does NOT carry `io.RawIOBase.read` or `io.IOBase.read`, because `io.FileIO` and `io.TextIOBase` redeclare `read`.

To support this, generate.py passes `role_apis` as `{api: via}` instead of a set. Go's `synth` intersects it at L361, which changes to `role_apis.keys()` with the same result, and T1 checks that.
Checks: T6, T8.

### `build/surface_python.py` (proposed)
Declaration: CLI `surface_python.py [--previous <surface.txt>] > coverage/python-api-surface.txt`. A `--previous` path that does not exist is empty history: every item gets `since=mypy<current>`, and one line goes to stderr (`no previous surface; since starts at mypy2.3.1`). That is the first run. (make target `surface-python`, run with `.venv-oracle/bin/python`).
Returns (stdout), in this order:
1. The header:
   - `# Python stdlib API surface — GENERATED by build/surface_python.py, do not edit`;
   - `# source: typeshed bundled in mypy <v>`;
   - `# typeshed-sha256: <digest>`;
   - `# split: module`.
2. One `# package <module> <module>` line per module.
3. `# symbol	kind	since	deprecated	detail`, then one line per item.

Item lines are sorted and de-duplicated by id. `detail` is `;`-joined `key=value` fields:
- `platforms=<subset of linux,win32,darwin>`;
- `removed=<3.x>` (removed modules only);
- `aliases=<comma list>` (C43);
- `bases=<comma list of public class ids>` (classes, C44), in declaration order, with `builtins.object` omitted (a class with no other base has no `bases=`), and a private base replaced in place by its own ordered public bases, keeping the first occurrence (C75);
- `returns=<comma list of class ids>` (functions and methods; all overloads and union members, type arguments stripped, C44; may name a reachable private class, C63(4));
- `type=<comma list of class ids>` (variables, attributes and properties whose declared type is a class, C63(4)).
Rejects: `resolve.check_pins()` failure → exit 2 with the reason; zero items → exit 1.
Uses: `resolve.build` once per platform at 3.14, plus a pass at each removed module's last VERSIONS version (C25); `Resolver.items`.
Checks: T9, T10, T11.

### `tools/oracle/python/resolve.py` (proposed)
Purpose: the single place that runs mypy and the single mapping from mypy names to public ids (C13, C17, C18).
Public values:
- `MYPY_VERSION = "2.3.1"`
- `TYPESHED_SHA256: str`, filled in by the first slice from the pinned install
- `PLATFORMS = ("linux", "win32", "darwin")`
- `class PinError(Exception)`
- `NotInSurface`, a sentinel
- `@dataclass(frozen=True) class Item: id, kind, platforms: frozenset, removed: str | None, returns: tuple[str, ...], aliases: tuple[str, ...], bases: tuple[str, ...], deprecated: bool`

#### `check_pins`
Declaration: `def check_pins() -> None`
Rejects: installed mypy version ≠ `MYPY_VERSION`, compiled (mypyc) mypy, or the SHA-256 of `typeshed/stdlib/**` (with `VERSIONS`) + `typeshed/stubs/mypy-extensions/**` ≠ `TYPESHED_SHA256` (C63(2)) → `PinError(<which>)`.
Checks: T11.

#### `build`
Declaration: `def build(sources: list[mypy.build.BuildSource], platform: str, version: tuple[int, int]) -> mypy.build.BuildResult`
Accepts: sources the caller already filtered (C19 scope).
Returns: the mypy result with `preserve_asts=True`, `export_types=True`, `check_untyped_defs=True`.
Rejects: `PinError` (it calls `check_pins` first).
Effects: builds the `Options` itself and asserts `follow_imports == "skip"`, `follow_imports_for_stubs is False` (C39), `plugins == []`, `python_executable is None`, `install_types is False`, `custom_typeshed_dir is None`, `mypy_path == []`, `incremental is False`, a fresh `tempfile.mkdtemp()` `cache_dir`, and `MYPYPATH` removed from the environment. It never calls `mypy.main`, `mypy.api` or `mypy.config_parser`.
Checks: T12, T13.

#### `Resolver`
Declaration: `class Resolver: def __init__(self, modules: Mapping[str, mypy.nodes.MypyFile]); def items(self, public: Iterable[str]) -> Iterator[Item]; def site_id(self, fullname: str, receiver: mypy.nodes.TypeInfo | None = None) -> str | NotInSurface | None`
Returns: `items` follows the C18 rule (probe-2 method). `site_id` maps a resolved definition to its public id:
- `posixpath.join` → `posixpath.join` (already public; `os.path.join` is its alias, C43);
- `_sqlite3.connect` → `sqlite3.connect`;
- `_io._TextIOBase.read` with receiver `_io.TextIOWrapper` → `io.TextIOBase.read` (the nearest public class in the receiver's MRO whose own MRO contains the declaring private class, C18 as refined by C63(1)).

It returns `None` for a non-stdlib name and `NotInSurface` for a stdlib name with no public id.
Caller obligations: `modules` must come from `build` with the same platform.
Checks: T10, T14.

### `tools/oracle/python/oracle.py` (proposed)
Declaration: CLI `oracle.py --root <corpus dir> --files <list> --platform <p> [--receiver-forms <tsv>]`
Always analyses at `python_version=(3, 14)` (C3, C25).
Accepts: `--files` from `corpus.py files`, one relative path per line.
Returns (stdout, TSV):
- `<id>\t<form>\t<file>\t<line>`, where `form` is one of `call`, `ref`, `write`, `value`;
- `#file\t-\t<file>\t1` for each `BuildSource` file mypy type-checked (never a followed module, C39);
- `#count\t<category>\t<file>\t<line>`, where `category` is one of `any`, `unchecked`, `not-in-surface`, `shadowed`, `removed-module`, `dunder`, `private-name`, `ambiguous` (C63(5)).

Receiver forms and the shapes that reach them (C47). This table decides the C20 ceiling:

| Receiver form | Example | Reached by |
|---|---|---|
| `module` | `subprocess.run(x)`, `open(p)` | qualified pattern (always) |
| `construct` | `sqlite3.connect(p).execute(q)`, `open(p).read()` | `ctor`, chained branch |
| `local-ctor` | `c = sqlite3.connect(p); c.execute(q)`; `with open(p) as f: f.read()` | `ctor` |
| `local-annotated` | `x: sqlite3.Connection = …; x.execute(q)` | `typed` |
| `parameter-annotated` | `def f(c: sqlite3.Connection): c.execute(q)` | `typed` |
| `return` | `get_conn().execute(q)`, where `get_conn` is a corpus or third-party function | `import` only |
| `local-other` | `c = get_conn(); c.execute(q)` | `import` only |
| `attribute` | `self.conn.execute(q)` | `import` only |
| `self` | `self.rfile.read()` in a subclass of `http.server.BaseHTTPRequestHandler` | `import` only |
| `parameter` | `def f(c): c.execute(q)` | `import` only |
| `any` | the receiver type is `Any` | none; counted apart (C19) |

A chained call on a stdlib constructor is `construct`, not `return`. `self` is a receiver whose static type is a corpus class that inherits the member from a stdlib class. The `ctor`+`typed` ceiling counts the first five rows. The `import` ceiling adds the `import only` rows, but only for a site whose file imports one of the entry's guard modules, and only for entries that clear C48 on fixtures.

An entry's guard modules are the module of its owner `T` plus the module of every public subclass of `T`, taken from `bases=`. So `socketserver.StreamRequestHandler.rfile` is guarded by `socketserver` or `http.server`, and the `import` branch's `pattern-inside` is a `pattern-either` over those modules. `--receiver-forms` writes a fifth column, `guarded` or `unguarded`, and unguarded sites never count toward a ceiling.

With `--receiver-forms <tsv>` (C47, feasibility only) it also writes `<id>\t<receiver-form>\t<file>\t<line>\t<guarded|unguarded>` to that file, never to stdout. The three platform files merge with `LC_ALL=C sort -u`, as the site TSVs do.

How each category is decided:
- `any`: the receiver type is `Any`, or the read is typed through a stdlib `__getattr__` (the first `__getattr__` in the receiver's MRO is a stdlib class's; slice 4).
- `unchecked`: the file has a mypy blocking error; one line per file.
- `shadowed`: a stdlib-named module resolved to a file other than its own pinned stub (`is_stub_of`, real path; C63(5)), or, for an `Any` site, the file imports a live stdlib module that mypy found in the corpus and skipped (slice 4).
- `removed-module`: an `Any` site in a file that imports a module removed before 3.14.
- Precedence for an `Any` site: `shadowed` > `removed-module` > `any` (slice 4).
- `dunder`, `private-name`, `ambiguous`, `not-in-surface`: as implemented in slice 4 (C63(5), evidence/slice-4.md).
- Sites mypy synthesised from an f-string are never emitted (C61).

Rejects:
- `PinError` → exit 2;
- a `--files` entry that is not a regular file under `--root` after `realpath` → exit 2 (`corpus.py` already filtered, so this is the second guard);
- a mypy internal error → exit 1.

Effects: none outside stdout; it runs no corpus code and installs nothing (C14).
Uses: `resolve.build`, `Resolver.site_id`.
Caller example: `limit.py --seconds 1800 --mem-mb 8192 -- .venv-oracle/bin/python tools/oracle/python/oracle.py --root corpus/pip --files scan-results/pip.files --platform linux > scan-results/pip.linux.tsv || exit 1`
Checks: T14–T18.

### `tools/corpus.py` (proposed)
Declaration: CLI `corpus.py fetch [NAME...] | verify NAME | files NAME --refused <tsv>`; library `load() -> list[Corpus]`, where `Corpus(name, repo, commit, langs, paths: list[str], exclude: list[str])`.
Accepts: `corpus.yaml` parsed with `yaml.safe_load`. `name` must match `^[a-z0-9][a-z0-9-]*$`, `repo` must start with `https://`, and `commit` must be 40 lowercase hex characters. `paths` and `exclude` are optional globs relative to the corpus root.
Returns:
- `fetch` runs `git clone --no-recurse-submodules --quiet -- <repo> corpus/<name>` and `git -C corpus/<name> checkout --quiet <commit> --`, then `verify`. A corpus that is already present is verified, not skipped.
- `verify` exits 0 only if `git rev-parse HEAD` equals `commit` and `git status --porcelain --untracked-files=all` prints nothing.
- `files NAME --refused <tsv>` prints the in-scope regular files from `git ls-files -z` (C40) whose name ends in `.py`, sorted and relative, one per line. Other suffixes, such as `.pyx`, `.pyi`, `.c` or `.h`, are not in scope and are not counted as refused. It writes one distinct `#count\trefused-path\t-\t<n>` line per refused entry to the refused file (C38) and never prints the entry's name.

A `files` entry is refused when it:
- is a symlink;
- is not a regular file;
- has a real path outside `corpus/<name>`;
- has a name containing `\t`, `\r` or `\n`.

Rejects: an invalid corpus.yaml field → exit 2, naming the corpus and field; `verify` mismatch → exit 1 with `corpus <name>: HEAD <x> != pin <y>` or `… has local changes`.
Checks: T19, T20, T21.

### `tools/limit.py` (proposed)
Declaration: CLI `limit.py --seconds N [--mem-mb M] -- <cmd> <args...>`
Returns the child's exit status. It starts the child with `start_new_session=True`; on timeout it kills the whole session, waits for it, and exits 124.
Effects: sets `RLIMIT_AS` in the child before exec. Linux enforces this; macOS does not (C31).
Checks: T22.

### `tools/scan.sh` (existing, changed)
With `SCAN_FILES=<list>`, the script (C41):
- deletes `scan-results/<name>.json` first;
- reads the list with `while IFS= read -r` into a bash array under `set -f` and passes each path as the quoted `"$target/$f"`, with the same `TAINT` flags; E2BIG fails closed;
- writes JSON only (no SARIF or markdown);
- adds `--timeout 0` to the engine flags, so a large rule is never dropped by the per-rule timeout. A runaway rule is bounded by `limit.py`'s wall clock (`SCAN_SECONDS`, TM5), which fails the corpus closed (C72).

It exits non-zero on engine failure. Without `SCAN_FILES` it runs byte-for-byte today's script.
Checks: T23, T43, T1-regress.

### `tools/feed.py` (existing, changed)
For `.py` paths:
- `test` is true for `test_*.py`, `*_test.py`, `conftest.py`, or a `/tests/` or `/testing/` component.
- A result with no `enclosing_context` gets `scope: "module"`, `function: "<module>"`, `function_line: 1`.

For any path containing `\t`, `\r` or `\n`, the record is dropped and the new stat `refused_path` is incremented. Go branches are unchanged.
Checks: T24.

### `tools/recall.py` (existing, changed)
`forms_for` gains the Python kinds:
- `function`, `class` → `{"call"}`;
- `method` → `{"call"}`;
- `variable`, `alias` → `{"ref", "call"}`, plus `"write"` in a WRITE role (C69);
- `attribute`, `property` → `{"ref"}`, or `{"ref", "write"}` in a WRITE role (C70).

The oracle emits form `ref` for a read of any of these (an alias included), `call` for a call through a variable or alias, and `write` for an assignment to it.

For Python kinds `detail` is never parsed. The function-value count covers `("func", "method", "function")`.

Oracle parsing:
- `#file`, `#call`, `#fact` and `#count` are known lines; the `#count` categories are the eight of C63(5) plus `refused-path`, each printed in the TOTAL suffix.
- `#count` lines are tallied by category.
- Any other line that is not 4 tab fields with an integer line number → `error: <tsv>:<n>: malformed oracle line`, exit 2, no TOTAL.
- An oracle id that is not in the map's surface, for a Python map, is counted as `not-in-surface`.

Output:
- The C36 TOTAL suffix is appended only when any `#count` line exists.
- `not-in-surface > 0` → the categories are printed, then exit 3 with no TOTAL.

Checks: T25, T26, T1-regress.

### `tools/floor.py` (renamed from `tools/gosec_recall.py`)
Declaration: `floor.py <root> <poi.jsonl> [--misses] [--marker RE] [--ext .go] [--comment //] [--next-line | --same-line] [--label gosec-reviewed] [--files LIST] [--allow-empty]`
The defaults reproduce `gosec_recall.py`, including the output line `gosec-reviewed lines covered: N/M (P%)`. With `--files`, only the listed files are searched.
Checks: T27.

### `Makefile` (existing, changed)
Targets:
- `check: validate drift unit test`;
- `unit`: `$(PY) -m unittest discover -s tests/tools -p 'test_*.py'`, with the tests that need mypy skipped;
- `oracle-venv`: `python3 -m venv .venv-oracle && .venv-oracle/bin/pip install --require-hashes --no-build-isolation --no-binary mypy -r tools/oracle/python/requirements.txt` (setuptools and wheel pinned and hashed first, C41);
- `oracle-test`: the same discovery run with `.venv-oracle/bin/python`, so the mypy tests run;
- `surface-python`: `.venv-oracle/bin/python build/surface_python.py --previous coverage/python-api-surface.txt > coverage/python-api-surface.txt.new && mv …`.

`regress` becomes `regress: regress-go regress-python`, and only those two targets get the target-specific `SHELL := bash`. This host's GNU Make 3.81 ignores `.SHELLFLAGS` (it needs 3.82+; probe-3 addendum 2), so each regress recipe is ONE shell command that begins `set -euo pipefail;`. Every step inside it either exits non-zero on failure or is followed by `|| { echo "error: $$c: <step> failed" >&2; exit 1; }`, and no step is piped into `tail` or `grep` without pipefail; `generate`, `surface-ext` and the other targets keep today's shell (grounding-3 §Makefile: a global pipefail would change their failure behaviour). In `regress-go` the lost exit statuses at Makefile L71, L72, L74, L75, L78 and L79 become checked. This changes behaviour only when a step fails; T1-regress shows that the Go numbers are identical. Limits are variables: `FILES_SECONDS ?= 120`, `ORACLE_SECONDS ?= 1800`, `SCAN_SECONDS ?= 1800`, `LIMIT_MEM_MB ?= 8192`. Each corpus is verified first (`corpus.py verify`). Each step's exit status is checked, and a failed step prints `error: <corpus>: <step> failed` and stops that corpus before any recall line.

Recall runs as `a=$(recall.py …) || exit 1`, and the TOTAL line is extracted afterwards. The Go loop runs over `GO_MAPS` only (C45) and is otherwise unchanged. The Python loop runs, per `PY_CORPORA := pip borg`:
1. `files --refused` under `limit.py`;
2. three platform oracle runs under `limit.py` into explicitly named TSVs (old ones deleted first), merged with `LC_ALL=C sort -u`, then the refused file appended;
3. `SCAN_FILES` scan under `limit.py`;
4. `feed`;
5. `recall --scan` for `maps/python.yaml`;
6. `floor.py --files … --allow-empty` (with `--allow-empty`, zero markers in scope prints `nosec-reviewed lines covered: 0/0 (no markers in scope)` and exits 0; Go never passes it, so Go still refuses empty);
7. `compose source-sink`;
8. around the whole Python loop: `.venv-oracle/bin/pip freeze > scan-results/freeze.before` first and `… > freeze.after` last, then `cmp` them; any difference fails `regress-python` (C49, T33).

Checks: T1-regress, T21, T22, T26.

## Call stack
| Caller -> operation | Value/state passed | Why accepted | Result/failure handling |
|---|---|---|---|
| `make surface-python` → `surface_python.py` → `resolve.check_pins` | installed mypy | the hash-pinned `.venv-oracle` (C17) | `PinError` → exit 2, surface file untouched (`.new` not moved) |
| `surface_python.py` → `resolve.build(public stubs, p, (3,14))` ×3 + removed passes | synthetic `import` sources | built by surface_python from VERSIONS, never corpus data | mypy errors in stubs are tolerated (probe-2: 15); zero items → exit 1 |
| `surface_python.py` → `Resolver.items` | per-platform module tables | same platform as the build | union by id, platforms recorded |
| `make generate` → `validate.py` → `load_surface` | `coverage/python-api-surface.txt` | header `# split: module` written by the builder | missing module prefix → `ValueError` names the line |
| `generate.build` → `lg.matching` / `synth` / `render` / `by_name` / `name_hits` | `Sym`, labels, `Index` | map validated first (`generate: validate`) | unknown kind → `ValueError`, build stops |
| `make check` → `generate.py --check`, `coverage.py --check`, `unit`, `test-rules.sh` | committed outputs | CI contract | any drift or failed fixture → non-zero |
| `make regress` → `corpus.py verify <c>` | `corpus/<c>` | pins from corpus.yaml | mismatch → exit 1 → corpus stops, no numbers |
| `make regress` → `limit.py` → `corpus.py files <c> --refused scan-results/<c>.refused.tsv` → `scan-results/<c>.files` | scope globs over `git ls-files` | validated corpus.yaml, verified pin | refused paths → distinct `#count` lines in the refused file, appended after the merge |
| `make regress` → `limit.py` → `oracle.py --platform p` ×3 → `LC_ALL=C sort -u` | `.files` list (paths only) | regular files under the root only | timeout 124 / error → corpus stops, no recall |
| `oracle.py` → `resolve.build` → `Resolver.site_id` | corpus sources, receiver `TypeInfo` | `.files` list re-checked with `realpath` | `None` → skip (non-stdlib); `NotInSurface` → `#count not-in-surface`; `Any` → `#count any` |
| `make regress` → `limit.py` → `SCAN_FILES=… scan.sh` | same `.files` list | same scope as the oracle | engine failure → corpus stops; stale JSON already deleted |
| `make regress` → `feed.py` → `recall.py` | scan JSON, merged TSV | TSV well-formed (else exit 2) | exit 2/3 → corpus stops, no TOTAL |
| `make regress-python` → `pip freeze` before and after → `cmp` | `.venv-oracle` package list | nothing in the loop may install (C14) | difference → `regress-python` fails |
| `make regress` → `floor.py --marker … --files … --allow-empty` | `.files` list | same scope | zero markers → `0/0 (no markers in scope)`, exit 0; Go runs keep refusing empty |

## Test plan
| API promise | Caller and input/state | Expected observable result | Planned check and evidence kind |
|---|---|---|---|
| Go output unchanged by every shared-layer change | `make check` and `make regress` after each shared change | no drift; every Go TOTAL line, gosec floor line and source-sink list identical to the pre-change run (saved beforehand) | T1 `make check` + T1-regress `diff` of saved regress output; execution |
| `load_surface` / `split_api` module split | `tests/tools/test_common.py` with a 6-line `# split: module` surface (`os`, `os.path`, `subprocess`) | `os.path.join` → pkg `os.path`, name `join`; `os.getcwd` → `os`; an id with no declared module → `ValueError` naming the line | T2; execution |
| `vkey` formats and mixed-format refusal | `test_common.py` | `mypy2.3.1` < `mypy2.4.0`; `excluded_by` with `since=go1.2`, `as_of=mypy2.3.1` raises; on a split-module surface `os.*` covers `os.getcwd` and not `os.path.join`; `os.path.*` covers `os.path.join`; `os*` and `*` are rejected with the glob error | T3; execution |
| fmt_map groups Python ids by module | `test_fmt_map.py` with a 4-entry Python map + surface | `--check` passes on canonical text and fails on a reordered copy | T4; execution |
| schema and validate accept Python, reject `via: [var]` | `test_validate.py` with two tiny maps | first → `[]`; second → `entries[0]: via var not valid for python`; `maps/go.yaml` and every `maps/go-ext-*.yaml` still validate | T5; execution |
| generated Python rules fire on their own fixtures | `make check` → `test-rules.sh` over `rules/python` | every rule `ok`, none without a positive line | T6; execution |
| each probe-3 form matches or is known not to | hand fixture `tests/python/poi-sink.py` with the probe-3 lines L1–L18 plus `open(p).read()`, `open(p, "rb").read()`, `eval(s)`, `os.path.join(a)`, `asyncio.run(c)`, `conn.cursor().execute(q)`, and a local function named `open` (decoy) | expected `ruleid:`/`ok:` annotations pass under `--test`; run in the C20 feasibility slice | T7; execution |
| Python name groups and shared aliases | `test_common.py` map with `sqlite3.Connection.execute` and `sqlite3.Cursor.execute` via `import`; a generated fixture for `posixpath.join` + `ntpath.join` | one group, first id canonical; the `os.path.join(a)` line carries both rule ids; a generated fixture for `sqlite3.Connection.execute` and `sqlite3.Cursor.execute` (both `via: import`) annotates `cur.execute(q)` with both; a decoy `f = subprocess.run` stays a decoy; a fixture importing only `logging.handlers` annotates a `logging`-guarded member line; a `via: import` entry whose guard module reaches the file only through ANOTHER entry's import is still annotated on its member lines; `open(p).read()` in a role holding `io.TextIOBase.read`, `io.BufferedIOBase.read`, `io.FileIO.read` and `io.RawIOBase.read` carries the first three ids and not `io.RawIOBase.read`, which `io.FileIO` overrides (C75); a base/override pair (`socketserver.BaseRequestHandler.handle`, `http.server.BaseHTTPRequestHandler.handle`) annotates the subclass-typed line with both; two same-named method constructors from different modules (`zipfile.ZipFile.open`, `pathlib.Path.open`) in one file annotate a `$R.open(...).read()` line with every `read` entry either reaches; all pass `test-rules.sh` | T8; execution |
| surface is deterministic and complete | `make surface-python` twice | byte-identical output; ≥17,000 items; contains `posixpath.join` (`aliases` includes `os.path.join`), `builtins.open` (alias `open`), `asyncio.runners.run` (alias `asyncio.run`), `io.TextIOBase.read`, `io.TextIOWrapper` (`bases` includes `io.TextIOBase`), `sqlite3.connect`, `winreg.OpenKey` (`platforms=win32`), `telnetlib.Telnet` (`removed=3.13`), `subprocess.Popen.returncode` (`attribute`), `pathlib.Path.home` (`method`, a classmethod `Decorator`), `pathlib.PurePath.name` (`property`), an `alias` item; and a run with no `--previous` file gives every item `since=mypy2.3.1` and prints the note to stderr | T9; execution |
| surface and oracle share one resolver | `oracle-test`: oracle on `tests/python/oracle/basic/` (probe-1 fixture) | every emitted id is in `coverage/python-api-surface.txt` | T10; execution |
| pins refuse another mypy or typeshed | `oracle-test` with `TYPESHED_SHA256` patched | `check_pins` raises `PinError("typeshed digest")`; surface_python exits 2 | T11; execution |
| mypy never reads corpus config or plugins (C13) | `oracle-test` on `tests/python/oracle/canary/` (`mypy.ini`, `pyproject.toml`, `setup.cfg` each naming plugin `canary_plugin` that writes `canary.marker`) | no marker file after the run; TSV identical to a copy without the config files; also with `python_executable=./canary.sh` in the config, a seeded `.mypy_cache/`, and `MYPYPATH` set to a canary dir | T12; execution |
| Options invariants (C13) | `oracle-test`: `resolve.build` on one file, inspect `result.manager.options` | each asserted field (including `follow_imports`, `follow_imports_for_stubs`, `cache_dir` under the temp dir) has the stated value even with `MYPYPATH` set | T13; execution |
| site ids normalised | `oracle-test` on fixture using `os.path.join`, `sqlite3.connect(p).execute`, `open(p).read()` | lines `posixpath.join call` (linux, darwin) / `ntpath.join call` (win32), `sqlite3.connect call`, `sqlite3.Connection.execute call`, `builtins.open call`, `io.TextIOBase.read call` | T14; execution |
| `Any` and unchecked counted | fixture importing an uninstalled `requests` and calling `requests.get(u).json()`; a file with a syntax error | `#count any …` and `#count unchecked …` lines; no site line for them | T15; execution |
| shadowing counted | fixture with a local `subprocess.py` and `import subprocess; subprocess.run(x)` | `#count shadowed`; no `subprocess.run` site | T16; execution |
| removed modules counted | fixture `import telnetlib; telnetlib.Telnet(h)` | `#count removed-module` | T17; execution |
| per-platform merge (C24, C32) | fixture with `if sys.platform == "win32": winreg.OpenKey(k, s)` run ×3 + `sort -u` | the `winreg.OpenKey` site appears once in the merge, only from the win32 run | T18; execution |
| corpus.yaml validation | `test_corpus.py` with a short SHA, an `http://` repo, a `../x` name | each exits 2 naming the field | T19; execution |
| verify refuses wrong or dirty trees | `test_corpus.py` with a temp git repo: pin mismatch; modified file; untracked file | exit 1 each; clean pinned tree exit 0; an ignored in-scope `x.py` never appears in `files` (C40) | T20; execution |
| hostile paths never reach oracle, scan or records (T6, T7) | `test_corpus.py` generates a tree with `a\tb.py`, `c\nd.py`, a symlink to `/etc`, a symlink dir | `files` lists only the regular `.py` files (a `.pyx` and a `.c` file in the tree are absent and not counted as refused); the refused file holds 4 distinct `refused-path` lines, never the names; `.files` has no `#` line; after the Makefile merge recall prints `refused-path=4`; an oracle fixture importing a symlinked `evil.py` adds no site and no path (C39) | T21; execution |
| limits fail closed | `test_limit.py`: `limit.py --seconds 1 -- sleep 5`; `make regress-go` with `OPENGREP_BIN` pointing at a stub that exits 1 prints `error: caddy: scan failed`, prints no TOTAL for caddy, and make exits non-zero; `make regress` with `ORACLE_SECONDS=1` on pip; `make regress-python` with `SCAN_SECONDS=1` (C72) | exit 124; `limit.py --seconds 1 -- sh -c 'sleep 30 & wait'` leaves no `sleep` from the session; regress prints `error: pip: oracle failed` and no TOTAL for pip; with `SCAN_SECONDS=1` it prints `error: pip: scan failed` and no TOTAL for pip, and `scan-results/pip.json` is absent afterwards | T22; execution |
| explicit scan mode | `tests/tools/test_scan.py` (unittest, runs `tools/scan.sh` through `subprocess` with the pinned engine; part of `make unit`): `SCAN_FILES` with 2 of 3 fixture files | JSON `paths.scanned` lists exactly the 2; also exactly for names `a b.py`, `[x].py`, `*.py`, `-r.py`, and unchanged by a fixture `.semgrepignore` | T23; execution |
| module scope and Python test flag | `test_feed.py` with a synthetic scan JSON (module-level match, `tests/x.py`, a tab path) | `scope: module`, `function: <module>`; `test: true`; tab path dropped, `refused_path: 1` | T24; execution |
| recall categories and fail-closed exits | `test_recall.py` with small TSVs | `#count` lines of all nine categories (C63(5) plus `refused-path`) → TOTAL suffix with each count; an `alias` entry scores its `ref` and `call` sites; a WRITE-role `variable` entry scores `ref`, `call` and `write` sites; a WRITE-role `attribute` entry scores `ref` and `write` sites, and a non-WRITE one only `ref`; a non-WRITE `variable` entry does not score its `write` row (C69, C70); malformed line → exit 2, no TOTAL; oracle id outside surface → exit 3, no TOTAL; Go-shaped TSV (`#call`, `#fact`) → no suffix | T25; execution |
| C20 feasibility ceiling | first slices: oracle on pinned pip and borg; per-form share; each form's shape on fixture (T7) | `oracle.py --receiver-forms` share per form; a ceiling per corpus twice (`ctor`+`typed`; plus `import` with fixture precision) in `evidence/feasibility-1.md`; the `ctor`+`typed`+`import` ceiling below 90% on either corpus, or `import` needed below the C48 floor → stop, reopen Gate 1 | T26; execution |
| floor generalised | `floor.py` with defaults on caddy vs saved `gosec_recall.py` output; Python fixture with `x()  # nosec` | identical Go line; Python counts same-line only; with `--allow-empty` and no markers → `nosec-reviewed lines covered: 0/0 (no markers in scope)`, exit 0; without the flag and no markers → exit 1 (Go behaviour) | T27; execution |
| 0 unreviewed (C2) | `coverage.py maps/python.yaml` after classification | `summary.unreviewed == 0` | T28; execution |
| oracle entry invariant I2 (C13, C14) | `make unit` → `test_oracle_invariants.py` over `controls/unsafe`, `controls/safe`, `tools/oracle/python/` | unsafe: every clause and every C49 name reported by file:line; safe, product and `build/surface_python.py`: none | T30; execution |
| no install during regress (TM2) | `make regress`, Python loop | `pip freeze` of `.venv-oracle` identical before and after; a difference fails regress | T33; execution |
| every installed distribution is hash-pinned (TM12) | `oracle-test` → compare `pip install --dry-run --report` for requirements.txt with its hash list | every distribution, build dependencies included, has a hash in requirements.txt | T31; execution |
| `import` entries meet the C48 floor | `make regress` per-entry table for entries with `via: import` | precision ≥ 90% wherever points ≥ 10, else the entry is reduced and the change committed | T32; execution |
| recall ≥ 90% per corpus (C2, C9) | `make regress` on pip and borg | each TOTAL recall ≥ 90.0% with its counted categories and floor line beside it | T29; execution |
| no f-string phantom sites (C61) | `oracle-test`: `f"{a} {b!r}"`; `f"{x:>{w}}"`; a multi-line triple-quoted f-string; `f"a{self.path}b"` in a `BaseHTTPRequestHandler` subclass; `f"{os.getcwd()} {sys.argv}"`; `f"a{sep.join(xs)}b"`; a line with an f-string and a real `", ".join(xs)` | no `builtins.str.join`/`format` row on the first three lines; `BaseHTTPRequestHandler.path ref`, `os.getcwd call`, `sys.argv ref` and both real `str.join` rows emitted | T34; execution |
| open decoys (C62(1)) | T7 lines D1–D5 with the amended shape; a class with `def open(self)` whose body, and a later method, call `open(p)`; borg `legacy/repository.py` 442, 506, 633 | real `open(p)` and `open(p).read()` MATCH, including in and after the method `open` and the three borg lines; local module-level `def open` and `from m import open` do not | T35; execution |
| builtins typed and literal shapes (C62(2), (3)) | rules produced by `lang/python.py` `matching` for `str.format`: `s: str; s.format(x)`, `"{}".format(x)`, and the negatives `f"{a}".format(b)` and a plain `f"{x}"` | MATCH for the short-name typed and literal branches; NO-MATCH for both f-string negatives (the `f"{a}".format(b)` line is a real `str.format` site, recorded as a known miss of the literal branch; the plain `f"{x}"` has no oracle site, C61); generic and union annotations recorded as misses | T36; execution |
| entry-set rule applied blind (C64) | `evidence/entry-set-1.yaml`, `evidence/entry-ids.py` and `git log` | every item C64(1) names is excluded with the C64 reason and only C64(2)'s exceptions are mapped; the input list carries ids only; the classification commit precedes every commit that adds a mapped-set recall figure; each decision on an owner listed in feasibility-1.md § Sensitivity (c)/(d) cites a go.yaml line or roles.yaml rule id (e.g. `logging.Logger.debug/info/warning/error` ↔ `log.Logger.Print*`, go.yaml L498–L507) | T37; structural + execution |
| mapped-set re-measure reports what it leaves out (C60, A2 points 2–5) | `evidence/remeasure.py` → `evidence/feasibility-2.md` for pip and borg | per corpus: TOTAL over mapped entries with the fixed oracle and `forms_for`; the excluded ids' oracle rows and their share; recall over mapped member entries alone; the C48 table for every `via: import` entry | T38; execution |
| module-variable and class-object receivers (C62(4)) | rules produced by `lang/python.py` `matching` for `os._Environ.get`, `pathlib.Path.home` and `bytes.fromhex`, on `os.environ.get(k)`, `from os import environ; environ.get(k)`, `pathlib.Path.home()`, `from pathlib import Path; Path.home()`, `bytes.fromhex(s)` | every line MATCH | T39; execution |
| variable and alias forms (C69) | `test_lang_python.py`: `matching` rules for a synthetic WRITE-role `variable` entry `shutil.rmtree` and a non-WRITE `variable` entry `os.environ`, on `tests/python/shapes/variable.py` | `shutil.rmtree(p)`, `from shutil import rmtree as rt; rt(p)`, `g = shutil.rmtree` and `shutil.rmtree = v` MATCH; `shutil.rmtree_x` does not; `os.environ.get(k)` (the name inside the call chain) MATCH; `synth` for sink `shutil.rmtree` emits call, reference and assignment `ruleid:` lines per spelling; `name_hits(..., write=True)` on `shutil.rmtree(p)` returns `{shutil.rmtree}` | T40; execution |
| WRITE-role attribute read and write (C70) | `test_lang_python.py`: a synthetic WRITE-role `attribute` entry `subprocess.Popen.stdin` (`via: [ctor, typed]`), on `tests/python/shapes/attribute.py` | `p = subprocess.Popen(a); p.stdin.write(x)` and `p.stdin = y` MATCH on the stdin line; `def f(p: subprocess.Popen): p.stdin.write(x)` and `subprocess.Popen(a).stdin.write(x)` MATCH; in a WRITE role no branch of the rule text contains `= $V` or the `not_assigned` wrapper; the same lines for a non-WRITE-role copy of the entry match only the reads | T41; execution |
| builtins members have no import branch (C71) | `test_lang_python.py`: `matching` for `builtins.str.format` with `via: [ctor, typed, import]` | the rule text contains no `import builtins` and no method-constructor branch `$R.<m>(...)` for a `builtins` method; `by_name` returns no `member` tuple for it; `"{}".format(x)` and `s: str; s.format(x)` still MATCH; `matching` returns a single rule body (one dict) for this 2,000+-alternative entry (C72) | T42; execution |
| no per-rule timeout drop in Python scans (C72) | `tests/tools/test_scan.py`: `tools/scan.sh` run with `OPENGREP_BIN` set to a stub that appends its argv, one line per call, to `$ARGV_LOG` and writes `{"results":[],"errors":[],"paths":{"scanned":[]}}` to the path after `--output`; `tools/scan.sh` and `tools/_common.sh` copied into `<tmp>/tools/`, so `REPO` (derived from the script's location, `_common.sh` L4) and `OUT` (`scan.sh` L9) both land in the temp dir; no product change | with `SCAN_FILES`, one call whose argv contains `--timeout 0`; without it, exactly today's two calls (json, sarif) and no `--timeout`. The effect on a large rule is measured in probe-5 § 2 | T43; execution |
| override-aware receivers (C75) | `test_lang_python.py`: `matching` for synthetic entries `io.IOBase.read`, `io.TextIOBase.read`, `socketserver.ThreadingMixIn.process_request` and `socketserver.BaseServer.process_request`, on `tests/python/shapes/override.py`; plus `Index.mro` unit cases | `io.IOBase.read` does NOT match `open(p).read()` or `f: io.TextIOWrapper` then `f.read()`, and does match `f: io.IOBase` then `f.read()`; `io.TextIOBase.read` still matches `open(p).read()`; `ThreadingMixIn.process_request` keeps the receiver `s: http.server.ThreadingHTTPServer` and `BaseServer.process_request` drops it; `Index.mro` gives the C3 order for a diamond, and the left-to-right depth-first fallback (last occurrence kept) plus a report for a synthetic inconsistent `bases=`; on the regenerated surface, the number of classes that use the fallback is printed and each is listed (expected 0); as a guard against a future reimplementation, every mapped member's new receiver set is a subset of `{T}` plus `Index.subclasses(T)` | T44; execution |
| surface `bases=` in declaration order (C75) | `tests/tools/test_resolve.py` (`make oracle-test`), on the pinned typeshed | for every surface class, `bases=` equals mypy's `TypeInfo.bases` in order, with `builtins.object` omitted, each private base replaced by its public bases, and duplicates dropped after their first occurrence; `http.server.ThreadingHTTPServer` has `bases=socketserver.ThreadingMixIn,http.server.HTTPServer`; 0 mismatches | T46; execution |
| method constructors do not match their own assignment (C76) | `test_lang_python.py`: `matching` for synthetic sink entries `pathlib.Path.copy`, `pathlib.Path.replace` and `sqlite3.Cursor.execute`, on `tests/python/shapes/method_ctor_self.py` (imports pathlib and sqlite3) | `console = console.copy()` and `url = url.replace(a, b)` do NOT match; `c = db.cursor()` then `c.execute(q)` still MATCHES (name-only kept); positive controls that also MATCH: `x = x.copy()` followed by `x.copy()` on the next line, `y = z.copy()` then `w = v.copy(y.copy())`, and `p = q.copy()` then `p = p.copy(p.exists())` | T45; execution |
`sf-tdd` implements these rows one at a time at the named seam.

## Invariants & spec dispositions
- I1 Go output byte-identical after shared changes: no spec; an existing check owns it (`make check` drift) plus T1-regress.
- I2 Only `resolve.build` references mypy `Options`, and nothing under `tools/oracle/python/` or in `build/surface_python.py` imports or calls `mypy.main`, `mypy.api`, `mypy.config_parser`, `subprocess`, `pip` or any C49 name (C13, C14, C49): `UNKNOWN: SMTC structural_pattern cannot match import statements and cannot negate the enclosing function (evidence/spec-1.md); re-dispatch after SMTC gains Python import predicates or a runnable architecture/forbidden_dependency`. It is enforced meanwhile by T30, a stdlib-`ast` test in `make unit` (`tests/tools/test_oracle_invariants.py`). T30 must report each clause on `docs/plans/python-map/controls/unsafe/`: forbidden_imports.py (5 imports), stray_options.py (Options outside `build`), resolve.py (`helper` builds Options), and one file per C49 name, created by the T30 slice as `controls/unsafe/tools/oracle/python/c49_<name>.py` (`os.system`, `os.popen`, `os.exec*`, `os.spawn*`, `os.posix_spawn*`, `runpy`, `importlib.import_module`, `__import__`, `ctypes`, aliased `Options`). It must report nothing on `controls/safe/`, on the real `tools/oracle/python/` or on `build/surface_python.py`.
- I3 Every oracle site is scored or counted (C19): no spec; one tool owns it at runtime (recall exit 3) and T25 checks it.
- I4 The oracle, the scan and the floor read only `corpus.py files` output (C19): no spec; one-off Makefile wiring, checked by T21 and T23.
- I5 Every generated rule has a positive fixture: no spec; an existing check owns it (`test-rules.sh` "rules with no positive fixture line").

## Threat model
Source: `sf-threat-model`, MODELED ([evidence/threat-model-3.md](evidence/threat-model-3.md)). Tier: design evidence (decision + structural); no proposed code exists yet.
Amendment C75–C76: `sf-threat-model`, MODELED ([evidence/threat-model-3c.md](evidence/threat-model-3c.md)). It found 0 new threats. Narrowing cannot hide a site, because the oracle row stays and shows as a miss. The T44 subset check was adopted. The model predates red-team-3d's `resolve.py` `_bases` change and was not re-run. That change only reorders a derived field of the committed surface, and it adds no entry point or input (Gate 3 QA noted this as a limitation).
Amendment C69–C73: `sf-threat-model`, MODELED ([evidence/threat-model-3b.md](evidence/threat-model-3b.md)). It found 0 new threats. C72 is covered by TM5, amended below with the T22 `SCAN_SECONDS=1` case and T43, and by the accepted C42. C69–C71 and C73 have no security surface. Limitation: the engine's other per-file skips (file-size limit, parse errors) are unchanged by the amendment and were not modelled.

**Scope:**
- `tools/corpus.py` and `fetch-corpus.sh`
- `resolve.py` and `oracle.py`
- `limit.py`, `scan.sh` in `SCAN_FILES` mode, `feed.py`, `recall.py`, `floor.py`
- the Makefile targets `regress`, `oracle-venv` and `oracle-test`, including the three-platform merge

**Entry points:**
- corpus contents: file contents, names, symlinks, ignore files and mypy config;
- the git remote;
- the `oracle-venv` install;
- the operator environment (`MYPYPATH`, `OPENGREP_BIN`, locale, TMPDIR);
- `corpus.yaml`;
- derived files handed between steps (`.files`, the TSVs, the scan JSON, records).

**Trust boundaries:**
- B1: corpus → mypy
- B2: mypy package → surface and oracle
- B3: git remote → `corpus/`
- B4: corpus → Opengrep
- B5: derived files → recall and compose
- B6: the `.files` list and the merge

**Assets:**
- A1: host code execution and credentials
- A2: integrity of the recall number
- A3: integrity of the surface
- A4: availability of `make regress`
- A5: host files outside the corpus

| ID | Property | Mechanism | Asset | Planned location | Sev | Mitigation | Verification | Tier |
|---|---|---|---|---|---|---|---|---|
| TM1 | EoP | corpus mypy config sets `plugins=`/`python_executable=`, or seeds a cache | A1 | `resolve.build` | Critical | C13: its own `Options`, asserted fields | T12 (extended), T13 | decision + structural |
| TM2 | EoP | a recipe installs corpus code to improve resolution | A1 | Makefile, `tools/oracle/python/*` | Critical | C14; I2 | T30 (ast test), T33 (`pip freeze` unchanged) | structural |
| TM3 | Tampering | a corpus module shadows the stdlib | A2 | `oracle.py` | High | real-path check against the pinned `stdlib`; `mypy_path == []` | T16, T13 | structural |
| TM4 | Tampering | wrong or modified checkout | A2 | `corpus.py` | High | full SHA, https, `--`, no submodules; `verify` also checks trees already present | T19, T20 | structural |
| TM5 | DoS | pathological corpus, including one rule running with no per-rule limit once `--timeout 0` is set (C72) | A4, A2 | `limit.py`, Makefile, `scan.sh` | Medium | timeout plus session kill; stop the corpus, no recall; old JSON deleted first | T22 (extended: `SCAN_SECONDS=1`), T43 | structural |
| TM6 | Tampering | tab/CR/LF in paths | A2 | `corpus.py files`, `feed.py`, `recall.py` | Medium | refuse and count; malformed line → exit 2 | T21, T24, T25 | structural |
| TM7 | Info disclosure | symlinks out of the corpus | A5 | `corpus.py files`, `oracle.py` | Medium | refuse; realpath re-check | T21, T23 | structural |
| TM8 | Supply chain | tampered mypy or typeshed | A1, A3 | `requirements.txt`, `check_pins` | High | `--require-hashes`, `--no-binary mypy`, version and digest | T11 | structural |
| TM9 | Info disclosure / integrity | mypy follows imports outside `.files` | A2, A5 | `resolve.build`, `oracle.py` | Medium | C39: `follow_imports="skip"`; emit only for `BuildSource` paths | T13, T21 (extended) | structural |
| TM10 | Tampering | refused counts inside `.files`; `sort -u` collapses them; locale collation | A2 | `corpus.py files`, Makefile | Medium | C38: separate refused file with distinct lines, appended after `LC_ALL=C sort -u` | T21, T25 | structural |
| TM11 | Tampering | shell word-splitting or globbing of listed names | A2 | `scan.sh` | Medium | C41: `read -r` array, `set -f`, quoted targets, E2BIG fails closed | T23 (extended) | structural |
| TM12 | Supply chain | unhashed build-isolation dependencies | A1, A3 | `oracle-venv` | Medium | C41: `--no-build-isolation`, setuptools/wheel hashed | T31 | structural |
| TM13 | Tampering | ignored leftovers enter scope; corpus `.semgrepignore` hides files | A2 | `corpus.py`, `scan.sh` | Medium-low | C40: `git ls-files -z` candidates | T20, T23 (extended) | structural |
| TM14 | DoS | grandchildren survive the kill; macOS does not enforce `RLIMIT_AS`; `files` walks a deep tree | A4, A2 | `limit.py`, Makefile | Medium | C41: new session, kill and wait; `files` under `limit.py`; macOS memory gap is C42 | T22 (extended) | structural + manual |

**Limitations:**
- Unmeasured on mypy 2.3.1: the `follow_imports` scope, whether `build()` reads `MYPYPATH`, and what `python_executable=None` implies. The extended T12, T13 and T21 settle these.
- Unmeasured for explicit Opengrep file targets: whether it honours `.semgrepignore` and whether it follows symlinks. The extended T23 settles these.
- Five low items were folded into C41 or left as existing manual practice: LFS smudge, cache seeding, stale merge inputs, prompt injection through hit text, and the covered mechanisms of TM3, TM4 and TM6.

**Accepted risk:** TM14(2), the macOS memory limit. It is accepted with the user as owner (C42).

**Review scope (C65):** the corpora are pinned, well-known projects verified at full SHAs (C15, C56). A defect in a Gate 2 C13–C17 guarantee (tests T11–T23, T30, T31, T33) always blocks, for any repository. Beyond those, a security review blocks only on an issue that such a corpus's content can trigger by itself AND that makes a tool run corpus code, read or write outside its confinement, corrupt an output format, or hide or invent a stdlib site in code that is not deliberately evading static analysis. Issues that need local write access to the repository, `.venv-oracle` or a corpus's `.git`, an operator's own choice, or a corpus hiding its own uses on purpose are recorded as limits in the slice evidence. A slice gets at most two security-review rounds; after the second, anything that is not a correctness defect under that rule is recorded as a limit.

## Least confident decisions
1. **`import`-via precision for Python is unknown.** Attribute receivers (`self.conn.execute`) and untyped parameters are reachable only by name (probe-3). If they are a large share of pip or borg sites (C20), recall needs `import` on many entries, and precision could fall well below Go's 97–100%.
2. **macOS memory limit.** `RLIMIT_AS` is not enforced there (C31). On this host the timeout is the only hard limit.
3. **`removed-module` counting is a heuristic:** an `Any` site in a file that imports a removed module. A file that also uses a third-party `Any` receiver may be counted as removed-module rather than `any`. Both are counted apart, so recall is unaffected.
4. **`since` carry-forward** relies on `--previous` pointing at the committed surface. Running the builder without it after a mypy bump gives every item a `since` newer than the map's `as_of`, so every glob-excluded item shows as unreviewed. That fails loudly, not silently (red-team-3).
5. **C72 removes the engine's per-rule timeout from Python scans.** On slice 8's rule set this cost nothing (51.27 s against 50.18 s on borg), but the full map will have many more large entries. A scan that grows past `SCAN_SECONDS` fails closed rather than dropping points. The cost is reported in each slice's regress evidence, not guessed here.

## Repository evidence
- [evidence/grounding-3.md](evidence/grounding-3.md) — `sf-repo-view` on each existing source, schema and Makefile file in §Files (13 dispatches; `corpus.yaml` within the fetch-corpus dispatch; `build/coverage.py` in its own). The docs files in §Files are prose and were read directly, not grounded.
- [evidence/impact-3.md](evidence/impact-3.md) — `sf-impact` on `split_api`, `vkey`/`excluded_by`, `name_groups`, the Go-only code in generate.py, and recall.py's parser and TOTAL line.
- [evidence/spec-1.md](evidence/spec-1.md) — `sf-spec-authoring` on I2, UNKNOWN (SMTC capability); controls under `controls/`.
- [evidence/probe-3.md](evidence/probe-3.md) — Opengrep 1.30.0 Python shapes and anchoring.
- [evidence/probe-2.md](evidence/probe-2.md), [evidence/probe-1.md](evidence/probe-1.md) — the resolver method and the mypy oracle probe.
- [evidence/threat-model-1.md](evidence/threat-model-1.md) — the Gate 2 threat model (C13–C17).
- [evidence/red-team-3.md](evidence/red-team-3.md) — `sf-red-team`, NEEDS REVISION: six findings, resolved as C43–C49.
- [evidence/slice-5.md](evidence/slice-5.md), [evidence/feasibility-1.md](evidence/feasibility-1.md) — slice 5's STOP, the oracle f-string defect, the shape probes (T7 B1–B11, D1–D5) and the ways forward that C60–C64 adopt.
- [evidence/slice-2.md](evidence/slice-2.md), [evidence/slice-4.md](evidence/slice-4.md) — the refinements C63 records.
- [evidence/red-team-3b.md](evidence/red-team-3b.md) — `sf-red-team` on C60–C64, NEEDS REVISION: five MAJOR and one MINOR finding, each resolved with the reviewer's replacement text.
- [evidence/probe-5.md](evidence/probe-5.md) — the WRITE-role shapes, chunking against `--timeout 0`, and the two-way import, measured for C69–C73.
- [evidence/red-team-3d.md](evidence/red-team-3d.md) — `sf-red-team` on C75–C76, NEEDS REVISION. BLOCKER: `bases=` was sorted, not in declaration order, so C75 was fixed to declaration order and T46 was added. Two MINORs strengthened T44 and T45. All three used the reviewer's replacement text.
- [evidence/threat-model-3c.md](evidence/threat-model-3c.md) — `sf-threat-model` on C75–C76, MODELED.
- [evidence/probe-6.md](evidence/probe-6.md) — four variants plus v1+2s of the C44 receiver fixes, run on pip and borg with the product pipeline in a scratch worktree; the measurements behind C75 and C76.
- [evidence/red-team-3c.md](evidence/red-team-3c.md) — `sf-red-team` on C69–C73, NEEDS REVISION: one MAJOR and four MINOR findings, applied from the reviewer's replacement text. The `SCAN_SECONDS` default it asked for already exists (§ Makefile).
- [evidence/threat-model-3b.md](evidence/threat-model-3b.md) — `sf-threat-model` on C69–C73, MODELED: 0 new threats; C72 is covered by TM5 (amended, with the T22 `SCAN_SECONDS=1` case) and the accepted C42.
- [evidence/threat-model-3.md](evidence/threat-model-3.md) — `sf-threat-model`, MODELED: TM1–TM14; decisions adopted as C38–C41, the accepted risk as C42.
