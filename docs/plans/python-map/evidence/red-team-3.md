# Red-team 3: Gate 3 program design, Python semantic map

Review kind: red-team
Verdict: NEEDS REVISION
Review: independent
Subject: design docs/plans/python-map/03-program-design.md=602787c7340b818c18e8ba50746e8018d76ce5648c21dbccb0ccd586ed9c5ca0; docs/plans/python-map/01-product.md=5090717911ed976272caa85b4c70cfccbbc7f1232223a945cf203ea3e81c4612; docs/plans/python-map/02-architecture.md=4b2a2462104f03b2d43c0bb8c6d189ce6297c325c75ed31d8eb52fef135ab097

Bottom line: The design's purpose is to give Python the same measured, function-anchored inventory as Go, with recall of at least 90% on each of pip and borg and 0 unreviewed. The oracle and threat-model work is thorough. But the rule generator writes each symbol in one spelling only, and real code often calls the same function under a different name. The fixtures use that one spelling, so every self-test passes while real call sites are missed. Separately, two shared-layer changes will certainly break Go's `make check` and `make regress`. All six findings can be fixed inside Gate 3 without reopening Gates 1–2.

Findings:

1. **BLOCKER · Hard bar · Rules name only one spelling of each symbol, and the self-tests cannot see it**
   - **Location:** §`build/lang/python.py` L136 (`qualifier(pkg) = pkg`), L141 (`function`/`class` → `{"pattern": "M.N(...)"}`); §`Resolver` L197–203; C18.
   - **Evidence (measured).** I probed Opengrep 1.30.0 in the scratchpad:
     - `builtins.open(...)` does not match `open(p)`, and `builtins.eval(...)` does not match `eval(s)`. They match only a literal `builtins.open(p)`.
     - `posixpath.join(...)` does not match `os.path.join(a)`.
     - `asyncio.runners.run(...)` and `asyncio.subprocess.create_subprocess_exec(...)` do not match `asyncio.run(c)` or `asyncio.create_subprocess_exec(p)`. The control rule `asyncio.run(...)` does match.
   - **Where the ids come from.** probe-1 L86 measured mypy's name for `os.path.join` as `posixpath.join`. probe-2's C18 rule (script L106–107) keeps any non-private definition name, so the adopted surface would contain `posixpath.join`. That contradicts T9 and T14, which expect `os.path.join`, and the design states no rule that produces it.
   - **Builtins are unhandled.** probe-1's oracle filtered `builtins.` names out (L64), and the design never says whether `builtins` is in scope.
   - **Assumed, not measured:** that typeshed's `asyncio/__init__.pyi` re-exports through `from .runners import *`. There is no local typeshed to check.
   - **Consequence:**
     - `open`, `eval`, `exec`, `compile`, `__import__` and every public re-export (1,168 collapses, probe-2 L131) get a rule that fires only on a spelling real code rarely uses.
     - The generated fixtures use that same spelling, so T6 and `make check` pass. Recall on pip and borg then collapses for these entries, and it shows up only at T29, after classification.
     - `open` is also the constructor behind `io.*.read`/`write`, so those method rules fail as well.
   - **Smallest fix:**
     - Have the resolver record every public spelling of each item (`aliases=` in `detail`: re-exporting modules, bare names for `builtins`) and state the rule that picks the canonical id.
     - Have `matching` emit a `pattern-either` over all spellings, and have `synth` write one fixture line per spelling.
     - Settle `builtins` explicitly: in scope, bare-name pattern, oracle emits `NameExpr` builtins.
     - Add T7 rows for `open(p).read()`, `eval(s)`, `os.path.join`, `asyncio.run`, and run them in the C20 feasibility slice.

2. **BLOCKER · Dependencies (Go must not move) · Two certain Go breakages**
   - **Location:** §Makefile L304–306 ("The Go loop is otherwise unchanged"); §recall L283, L287; §schema L92.
   - **Evidence (measured, from reading the files):**
     - (a) The current Go loop runs `for m in $(MAPS)`, which is `maps/*.yaml`, through `recall.py` and `overlay.py`. Once `maps/python.yaml` exists, recall gets a Go oracle TSV with a Python map. Every Go id is then "not in the map's surface, for a Python map" (L283), so recall exits 3, and `a=$(recall.py …) || exit 1` (L306) aborts Go regress.
     - (b) `schema/map.schema.json` has the Go `api` pattern `^[A-Za-z0-9_./~-]+\.[A-Z][A-Za-z0-9_]*(\.[A-Z]…)?$`. The proposed `oneOf` adds a Python pattern that `os.Getenv` and `fmt.Println` also match. Under Draft 2020-12 (validate.py L23–29, grounding-3 L157), `oneOf` fails when both branches match, so every Go id without a `/` becomes invalid.
   - **Consequence:** `make check` fails at the first schema change, and `make regress` fails as soon as a Python map exists. Both are caught (T1), so nothing breaks silently, but the rework is certain.
   - **Smallest fix:**
     - Loop Go corpora over `GO_MAPS` (maps whose `lang` is `go`), for both recall and overlay.
     - Replace `oneOf` with `if {lang: python} then … else …` for `api` and `as_of`, or with `anyOf`.
     - Add a T5 case: `maps/go.yaml` still validates.

3. **MAJOR · Coverage (0 unreviewed, D8) · Exclusion globs cross module boundaries in Python**
   - **Location:** §`vkey`/`excluded_by` L80–85 and §fmt_map L96 change versions and kinds but not what a glob matches; `build/common.py` `excluded_by` uses `fnmatch.fnmatchcase(sym.id, pat)`.
   - **Evidence (measured, from reading `build/common.py`):**
     - `*` matches `.`. Go is protected because a sub-package starts with `/` (`net/http.*` cannot match `net/http/httputil.X`).
     - Python submodules start with `.`, so `http.*` covers `http.server.BaseHTTPRequestHandler.rfile` and `http.client.*`, `os.*` covers `os.path.*`, and `xml.*` covers every XML parser.
     - The stale-exclusion check catches only a glob that matches nothing, never one that matches too much.
   - **Consequence:** a reason written for the parent module silently excludes security-relevant submodules. "0 unreviewed" is then reached without anyone reviewing them, which is the vanity number D8 forbids.
   - **Smallest fix:** for a split-module surface, a glob covers `sym` only when `pkg_of_pattern(pat, packages) == sym.pkg`; submodules need their own glob. Add a T3 case: `os.*` covers `os.getcwd` and not `os.path.join`.

4. **MAJOR · Foundations · The constructor lookup (`Index.ctors`) is undefined for methods, overloads and generic returns**
   - **Location:** L144, L150 (`Index.ctors(T)` = functions whose `detail` has `returns=T`); L168 (`returns=<public id>` for "functions and methods").
   - **Evidence:**
     - A method constructor such as `sqlite3.Connection.cursor` would be rendered `$X = sqlite3.Connection.cursor(...)`. By the same measured fact as finding 1, that never matches `cur = conn.cursor()`.
     - `returns=` holds one value. Assumed from typeshed, not measured here: `open` has overloads returning `TextIOWrapper`, `BufferedReader`, `BufferedWriter`, `FileIO` and others, and `Popen[bytes]` or `X | None` returns need normalising.
   - **Consequence:** the constructor shape (one of only two default shapes, C33) silently misses common receivers. T14 expects `io.TextIOWrapper.read` from `open(p).read()`, but no rule-side path is defined for it.
   - **Smallest fix:**
     - Define `returns=` as a comma list of public class ids over all overloads and union members, with type arguments stripped.
     - For a method constructor, emit `$Y.m(...)` (name only) or declare method constructors out of the constructor shape.
     - Add T7 rows for `open(p, "rb").read()` and `conn.cursor().execute(q)`.

5. **MAJOR · Verifiability · The C20 feasibility ceiling (T26) cannot be computed from the designed outputs, and its meaning is undefined**
   - **Location:** T26 (L362); oracle output L211 (`form` ∈ `call|ref|write|value`); C33 (`import` shape on request); least-confident #1 (L434).
   - **Evidence:**
     - C20 (02 L18) requires each form's share of sites: module function, construction, method on a local / attribute / parameter / return value, and `Any`. No module contract records a site's receiver form.
     - With the `import` shape (name plus import guard) allowed, any method site in a file that imports M is matchable. The ceiling is then about 100% by construction unless precision is bounded, and the design sets no precision floor.
     - `recall.py` already prints over-match and precision (L119).
   - **Consequence:** the gate that must stop classification (CLAUDE.md strategy step 5) either cannot be computed or always passes. The untyped-receiver failure mode CLAUDE.md warns against ("every function contain[s] a sink") would then go unchecked.
   - **Smallest fix:**
     - Add a feasibility-only output, e.g. `oracle.py --receiver-forms <file>`, kept out of the recall TSV.
     - Have T26 report the ceiling twice (constructor + annotated-type shapes only, and with `import`), with fixture precision for the `import` shape.
     - Record a user-owned precision floor for entries that use `import`.

6. **MINOR · Security · The I2/T30 tripwire misses other ways to run a process or install code**
   - **Location:** I2 (L372), T30 (L365); threat-model-3 TM2 (L56).
   - **Evidence:**
     - The forbidden set is `subprocess`, `pip`, `mypy.main`, `mypy.api` and `mypy.config_parser`. Not covered: `os.system`, `os.popen`, `os.exec*`/`spawn*`, `importlib.import_module("subprocess")`, `runpy`, `__import__`, and aliased `Options` construction (spec-1 L92).
     - `build/surface_python.py` also drives mypy but is outside I2's scope.
     - TM2's second check, `pip freeze` of `.venv-oracle` identical before and after `make regress`, was dropped.
   - **Consequence:** a Critical threat (TM2) is verified by a check that a routine refactor could get around without tripping it.
   - **Smallest fix:** add those names to the forbidden list (imports and attribute calls), scan `surface_python.py` too, add an unsafe control file for each, and restore the `pip freeze` diff in `oracle-test`.

Checked clean:
- **Risk order:** C20 is gated before any classification (T26 → stop and reopen Gate 1). The feasibility slice needs only `resolve`, `oracle`, `corpus` and `limit`, not the Go-touching shared layer, so Go risk can come after it. Folding finding 1's probes into that slice keeps it cheap.
- **Sizing:** about 22 files with separable contracts; one design is right, and slicing is Gate 4's job. The 17,712-item classification is sized from the emitted surface (C23).

Threat model: MODELED (supplied). TM1–TM14 each map to C38–C42 and a T-row. The one material gap is finding 6. C42 records the accepted risk with a named owner.

Limitations:
- **What was measured and how.**
  - The engine claims in findings 1, 2 and 4 come from Opengrep 1.30.0 probes run in the scratchpad (`rt3/`).
  - The schema, Makefile and `excluded_by` claims come from reading the files through SMTC.
  - The asyncio re-export structure, `open`'s overloads and mypy's handling of generic returns are assumed. There is no local typeshed and no `.venv-oracle`.
- **probe-2's spot check tested the wrong set.** Its "all five present" check (L94) tested the 38,838-item all-inherited set (`items`), not the adopted 16,719-item set (`objs`). So whether `os.path.join` and `io.TextIOWrapper.read` are in the C18 surface is unproven until T9 runs.
- **The pip floor may have nothing to count.** pip's `# nosec` floor is 1 line (candidates-1, a shallow clone with the looser grep `#.*nosec`). With `--marker '#\s*nosec'` and the `src/pip/` scope it may be 0. `floor.py` then refuses empty input and stops pip's regress run (L332). Measure it in the first slice.
- **Least-confident #4 (L437) is wrong in one case.** After a mypy bump, running without `--previous` gives every item a `since` newer than the map's `as_of`. The globs then stop covering anything, so every glob-excluded item shows as unreviewed; coverage does not stay "unchanged". This fails loudly, not silently.
- **Go corpora are safe to verify.** All five are clean at their pins after earlier regress runs (`git status --porcelain` empty), so C29's `verify` will not break Go.

SMTC receipt (session `sf-red-team-2026-09-23`, root `<repo>`):

| Leg | Status | Outer / inner | Truncation | What it showed |
|---|---|---|---|---|
| `file grep` for `"api"`, `"as_of"`, `oneOf`, `"kinds"` | run | ok / — | truncated at 20 | located the schema `api` definition (L38) |
| `file read schema/map.schema.json` L30–60 | run | ok / — | not clamped | the Go `api` pattern (finding 2b) |
| `file find corpus/*` | run | ok / 0 matches | none | corpus/ is gitignored, so it was checked with native `git` as a task input |
| `file grep` for `jsonschema`, `Draft`, `validator` | run | ok / — | truncated | Draft 2020-12 validator (grounding-3 L157) |
| `file grep` for `builtins`, `overload`, `per-form`, `precision` | run | ok / — | truncated | probe-1 L64 filters out builtins; recall.py L119 prints precision |
| `file read Makefile` | run | ok / — | not clamped | the Go loop runs over every map (finding 2a) |
| `file read build/common.py` L1–107 | run | ok / — | not clamped | glob matching with `fnmatchcase` (finding 3) |

No symbol legs were run: every code claim was file-level.

Relevant files:
- <repo>/docs/plans/python-map/03-program-design.md
- <repo>/schema/map.schema.json
- <repo>/Makefile
- <repo>/build/common.py
- <repo>/docs/plans/python-map/evidence/probe-1.md
- <repo>/docs/plans/python-map/evidence/probe-2.md
- <repo>/docs/plans/python-map/evidence/probe-3.md
