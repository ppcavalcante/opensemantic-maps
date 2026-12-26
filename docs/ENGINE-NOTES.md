# Opengrep 1.30.0 — engine notes

Every claim here was measured or read from source on 2026-09-22, against
Opengrep 1.30.0 built from `43622ac0b` (fork of Semgrep 1.100.0), on macOS
arm64. Where a number appears, the command that produced it is given.

This file exists so the design does not have to be re-derived. If you are about
to propose something that depends on taint reachability, read §3 first.

---

## 1. Architecture, read from source

| Question | Answer | Evidence |
|---|---|---|
| Control-flow graph | **Yes**, per-function over its own IL | `src/analyzing/CFG_build.ml` |
| IFDS | **No** | zero occurrences in `src/` |
| Exploded supergraph | **No** | none constructed |
| IDE solver | **No** | no environment-transformer solver |
| PDG / SDG | **No** | only string hits are in `src/data/Entropy_data.ml`, a character-frequency table for secret detection |
| Forward taint | **Yes** | all fixpoint sites |
| Backward taint | **Framework only** | `fixpoint` takes `forward:bool`, but all three call sites pass `~forward:true` (`Dataflow_tainting.ml:3781,3815`, `Dataflow_svalue.ml:521`) |
| CHA | **In effect, not by name** | `Sig_inst.merge_dispatch_signatures` unions all implementations' effects |
| RTA | **No** | proven empirically, §4 |
| Points-to / alias analysis | **No** | no Andersen, no Steensgaard, no alias module |

### The intraprocedural layer

`src/analyzing/Dataflow_core.mli` is a classic monotone framework. Its
`fixpoint` function is given a time limit, an equality test on environments,
the starting environments, a transfer function, the control-flow graph and a
direction flag. It returns, for every node of the graph, the environment
flowing in and the environment flowing out, together with a status saying
whether the iteration converged or ran out of time.

The iteration stops when the equality test finds no environment changed. The
module is a functor over the graph type, so it runs on either the IL CFG or the
generic-AST control flow.

### The interprocedural layer

Sharir–Pnueli **functional (summary)** approach, not IFDS graph reachability.
The header comment of `src/tainting/Sig_fixpoint.mli` (lines 1–7 at the pin) says
that the intrafile and interfile modes share one fixpoint. A component of the call
graph that has a cycle is run again and again until no member's signatures change;
a component with no cycle is run once.

The interface has two parts: `sccs_callees_first`, which turns the call graph
into its strongly connected components, listed callees first, and `run`, which
takes the graph, those components and a per-function analysis that updates a
store of signatures, and returns the final store.

Build a call graph, condense to SCCs, process **callees before callers**,
summarize each function into a taint signature, iterate SCCs for recursion up to
`max_rounds`. On non-convergence it keeps the current store and warns. This is
why call-graph edges are stored **callee → caller**.

### Call graph construction

Nodes are `Function_id.t` = name + token (file/line/col). Resolution is
`Callee_resolution.identify_callee`, keyed on **name, arity and lexical scope**
(`caller_parent_path`), with `Receiver` stripping the implicit `self`/`this` so
arities line up. It is **not** type-based.

Hierarchy handling exists but is approximate. `src/tainting/Type_state.mli`'s
comments say that its maps are keyed by **the bare class name**, one entry for
each file that defines the class (line 5), and that a class has **one direct
parent: with multiple inheritance, the first one listed is kept** (line 14).

### Termination is by fiat, not by lattice convergence

`src/tainting/Sig_fixpoint.mli` (lines 28–31 at the pin) says that a
self-recursive builder nests its return shape one level deeper each round, so
**the shapes never converge**.
Termination comes from three explicit cutoffs — `max_shape_depth`, `max_rounds`,
and `--taint-interfile-depth`. All three cut silently except the last, which
warns.

---

## 2. The probe matrix

One rule (`SOURCE()` → `os.system()`), fourteen propagation mechanisms, three
modes. Python. Findings reported per case.

| Mechanism | default | `--taint-intrafile` | `--taint-interfile` |
|---|:--:|:--:|:--:|
| direct assignment | 1 | 1 | 1 |
| object attribute | 1 | 1 | 1 |
| alias chain | 1 | 1 | 1 |
| interprocedural call | 0 | 1 | 1 |
| decorator / wrapper | 0 | 1 | 1 |
| list container | 0 | 1 | 1 |
| global variable | 0 | 1 | 1 |
| recursion | 0 | 1 | 1 |
| constructor-stored field | 0 | 1 | 1 |
| lambda as argument | 0 | 1 | 1 |
| **method override via declared base type** | 0 | 0 | 0 |
| **dispatch table (function in a dict)** | 0 | 0 | 0 |
| **reflection via `getattr`** | 0 | 0 | 0 |
| **closure returned from a factory** | 0 | 0 | 0 |

**Default mode resolves 3 of 14.** This is the single most consequential
measurement in this document.

### Controls isolating each failure

Every control passed, so the four misses are precise boundaries, not broad
weakness:

| Control | Result |
|---|:--:|
| `obj = Impl()` (concrete type, not annotated base) | 1 |
| direct method call, no inheritance | 1 |
| direct call to the dispatch table's function | 1 |
| `H().danger(...)` without reflection | 1 |
| closure defined and called in place | 1 |
| closure capturing a tainted variable | 1 |

Root causes:

- **dispatch table + returned closure** share one cause: the call graph keys on
  name/arity/scope, so a function that flows through a dict or a return value
  resolves to nothing. A function passed *as an argument* works fine.
- **declared-type dispatch** needs a visible allocation site.
- **reflection** is expected, and shared with any analyser lacking a
  string-value domain. Noted only because it fails silently.

### Cross-file chains

A 5-hop chain across 5 files (`entry → hop1 → hop2 → hop3 → hop4`):

| mode | findings |
|---|:--:|
| default | 0 |
| `--taint-interfile` (default depth 3) | 0, plus a depth warning |
| `--taint-interfile-depth=10` | **1** |

`--dataflow-traces` reconstructed the whole chain: `entry.py:4` (source) →
`step1` → `hop1` → `step2` → `hop2` → `step3` → `hop3` → `step4` →
`hop4.py:3` (sink).

**Sanitizers compose across files.** With the sanitizer in `hop2.py`, source in
`entry.py` and sink in `hop4.py`:

| | vulnerable chain | sanitized chain |
|---|:--:|:--:|
| rule without sanitizer | 1 | 1 (false positive) |
| rule with sanitizer | 1 | 0 |

---

## 3. Interface dispatch is language-dependent

Identical test in each language — an interface, a safe impl, an evil impl, a
call through the interface type — run in isolation:

| case | result |
|---|:--:|
| Java interface dispatch, `--taint-interfile` | **1** |
| Java interface dispatch, `--taint-intrafile` | 0 |
| Go interface dispatch, either mode | **0** |
| Go concrete receiver (control) | 1 |
| Go plain function (control) | 1 |

Interface dispatch resolves in Java and not in Go. Recall therefore varies by
language in a way the output never states.

---

## 4. CHA without RTA, demonstrated

In the Java interface test, class `Evil` is **never instantiated anywhere** —
`grep -n "new Evil" M.java` has no match. The engine reports the finding anyway.

Unioning every implementation's effects at an interface call is the
class-hierarchy idea; declining to filter by which types are actually
constructed is the absence of RTA. The practical consequence is directional:
**interface dispatch over-reports, while unresolved dynamic dispatch
under-reports.**

---

## 5. Known bugs and gotchas

### 5.1 Duplicate bare class names break interface dispatch — silently

**Reproducible 3/3.** A second file anywhere in the project that reuses the same
bare class names (`Runner`, `Evil`, `M`) flipped a finding from **1 → 0** in a
file that *was* scanned, while the offending file was in a sibling directory
that was **never scanned and never appeared in `paths.scanned`**.

    with the sibling present      0 findings
    sibling moved out of tree     1 finding
    sibling restored              0 findings

Cause: `Type_state` is "keyed by the bare class name, with one entry per
defining file". Practical impact: monorepos, vendored copies, and test fixtures
that reuse names like `Base`/`Handler`/`Client` will lose interface-dispatch
findings with no diagnostic.

### 5.2 `--no-rewrite-rule-ids` silently drops findings

20 rule ids in the Python corpus alone are defined in more than one file
(`tainted-sql-string`, `insecure-hash-algorithm-sha1`,
`insecure-hash-algorithm-md5`, …). Stripping the path prefix makes them collide
and dedupe: **jinja went 97 → 94**, losing all three
`insecure-hash-algorithm-sha1` hits.

Strip the prefix at *display* time instead: `.check_id | split(".") | last`.

### 5.3 An interrupted submodule clone reports clean

If `git submodule update --init --recursive` dies partway (e.g. `ENOSPC`), a
submodule can end up **registered but empty** while `git submodule status`
reports it at the expected commit. The build then fails with an unhelpful
`Library "tree-sitter-lang.crystal" not found`.

Detect:

    for d in languages/*/tree-sitter/*/; do [ -f "$d/lib/dune" ] || echo "$d"; done

Fix: `git submodule update --init --force --recursive <path>`.

### 5.4 `generic` mode matches the rule file itself

A `languages: [generic]` rule will match its own YAML if the rule file is under
the scan root. Use `--exclude` or keep rules outside the target tree.

### 5.5 zsh does not word-split unquoted variables

`FLAGS="--a --b"; cmd $FLAGS` passes one argument in zsh, not two. Use an array:
`FLAGS=(--a --b); cmd "${FLAGS[@]}"`.

### 5.6 Silence is not a clean result

Depth truncation warns (`the interfile search stopped at depth N`). Dropped
dispatch edges produce **nothing at all** — no finding, no error. A zero-finding
scan cannot be distinguished from a scan whose call graph fell apart.

---

## 6. Flag reference

**Verified working:** `--json --sarif --gitlab-sast --junit-xml --emacs --vim`,
`--output`, `--severity`, `--jobs`, `--timeout`, `--dataflow-traces`,
`--output-enclosing-context`, `--inline-metavariables`, `--taint-intrafile`,
`--taint-interfile`, `--taint-interfile-depth` (accepts `-1` to remove the cap),
`--autofix`, `--test`, `--exclude`, `--include`, `--no-git-ignore`,
`--scan-unknown-extensions`, `--max-target-bytes`, `--rewrite-rule-ids`.

**Does not exist:** `--metrics` — telemetry was stripped from the fork entirely,
so there is nothing to opt out of.

**Avoid:** `--no-rewrite-rule-ids` (see §5.2).

The `--help` output is man-style overstruck; `col -b` before grepping it or
flags will appear to be missing.

### Performance

caddy, 224 Go files, 76 corpus rules:

| mode | wall clock |
|---|---:|
| default | 5.48s |
| `--taint-interfile` (depth 3) | 12.21s |
| `--taint-interfile-depth=10` | 15.20s |
| `--taint-interfile-depth=-1` | 14.1s |

~2.8× for full interfile. Given that default mode resolves 3 of 14 mechanisms,
this is close to free recall.

---

## 7. Rule language, verified

| Feature | Result | Evidence |
|---|---|---|
| constant propagation | works | pattern `hashlib.new("md5")` matched `hashlib.new(ALGO)` where `ALGO = "md5"` |
| deep expression `<... ...>` | works | matched `user.name` nested inside string concatenation |
| `metavariable-comparison` | works | matched `set_timeout(0)`, correctly skipped `set_timeout(30)` |
| typed metavariable | **Java yes, Python no, Go partly** | `run((String $X))` matched only the `String` arg; Python annotations are not inferred; Go: see §9 |
| `pattern-sanitizers` across files | works | §2 |
| `generic` mode | works | matched `ssl_protocols … TLSv1` in an nginx config with no parser |
| autofix (`fix:`) | works | corpus rules emit fixes, e.g. `MinVersion: tls.VersionTLS13` |

### Rule tests

Opengrep ships a test harness, and the corpus uses it:

    opengrep scan --test --config rule.yaml fixture.py

Fixture convention: `# ruleid: <id>` on the line before an expected match,
`# ok: <id>` before an expected non-match, and `<name>.fixed.<ext>` for autofix
output. Verified working on both corpus rules and hand-written ones.

---

## 8. The bundled corpus

`tests/semgrep-rules`, a git submodule pinned at `f0a382de`. **2,040 rule
definitions across 26 languages.**

    python 375   terraform 360   generic 256   javascript 182
    yaml 159     java 122        ruby 92       go 82
    php 61       csharp 52       dockerfile 36 ocaml 33
    scala 27     typescript 25   solidity 22   c 16
    kotlin 14    elixir 7        bash 7        html 6

Note the shape: Terraform/YAML/generic are ~38% of the corpus. **Rust has 0
rules** despite full engine support, as do most of the other 64 supported
languages. Engine support and rule coverage are very different numbers.

### Self-declared quality metadata — the most useful curation lever

    confidence:   960 LOW   479 MEDIUM   153 HIGH
    subcategory:  799 audit  732 vuln     (1530 of 2040 declare one)
    category:    1637 security  324 compatibility  259 best  121 correctness

Semgrep's convention: `audit` = "a place that needs review" (high recall by
design), `vuln` = "likely a real bug".

On Jenkins Stapler, **80 of 81 findings were LOW confidence, LOW likelihood,
LOW impact**. The entire result was self-declared noise, and nothing was reading
that metadata.

### Licensing

LGPL-2.1 **plus Commons Clause** ("you may not Sell"). One rule is outright
proprietary: `java/lang/security/audit/xss/no-direct-response-writer.yaml`
declares "proprietary license — copyright © Semgrep, Inc."

`opengrep/opengrep-rules`, the fork made the day before Semgrep's licence
change, carries a **byte-identical LICENSE** — it was never a licensing escape
hatch — and was **archived 2025-11-28**. Cloning it adds nothing: it contains
zero rules the bundled corpus lacks (the only two differences are the CI
meta-rules `changed-langs` and `trigger-run`, present in the bundled copy).

The registry (`--config p/...`, `r/...`, `auto`) still resolves to
`https://semgrep.dev/c/...` and works without auth. `Semgrep_envvars.ml:105-107`
allows overriding the host via `$SEMGREP_URL`. Registry rules come back tagged
`"license": "Semgrep Rules License v1.0"`.

---

## 9. Go pattern shapes, measured

Measured 2026-09-22 against this pin, while building `build/lang/go.py`. Every
shape the generator emits is here; the fixtures in `tests/go/` re-verify them on
every `make check`.

### Typed metavariables in Go work — where the type is written down

| Code | `($X : *http.Request).FormValue(...)` etc. |
|---|---|
| parameter `func h(r *http.Request)` | matches |
| `var w io.Writer = …` then `w.Write` | matches |
| `c := &http.Client{}` then `c.Do` | matches |
| look-alike type with the same method name | correctly **not** matched |
| `f, _ := os.Create(…)` then `f.Write` | **missed** — stdlib return types are not inferred |
| `http.DefaultClient.Do` (package var) | **missed** |
| `r := getReq()` (local func return) | **missed** |
| `var buf bytes.Buffer` matched as `io.Writer` | **missed** — no interface satisfaction |
| `c := *http.DefaultClient` (copy of a var) | **missed** |
| `x := v.(http.Request)` (type assertion) | **missed** |

`metavariable-type` also exists and works (`type: "*http.Request"`).

The misses are recovered by extra shapes, all verified:

- **constructor scope** — `pattern-inside: $X, $E := os.Create(...)` + `...`
  then `$X.Write(...)`; both `:=` and `=`, and `_` for the error.
- **package vars** — `http.DefaultClient.Do(...)` as a literal pattern, and
  `pattern-inside: $X := *http.DefaultClient` for copies.
- **package-level constructors** — `var re = regexp.MustCompile(...)` at file
  level, used in any function below: `pattern-inside: var $X = ctor(...)` +
  `...` works, including inside a `var (…)` block — but only when the var is
  declared ABOVE its use in the same file. Go allows use-before-declaration and
  other files of the package; `...` looks forward in one file only. caddy's
  four `regexp.MatchString` misses are all this case.
- **chained constructors** — `json.NewDecoder(...).Decode(...)`: the receiver
  is the constructor call itself. Without this shape `Decoder.Decode` recall
  was 1/4 on caddy and 0/9 on filebrowser; with it, 13/13. Extended to two
  method hops (`reflect.ValueOf(x).Elem().FieldByName(n)`) as explicit chains
  `ctor(...).$M1(...).M(...)`: a deep-expression receiver `<... ctor(...) ...>`
  over-matched `wrap(ctor(...)).M()`, and `pattern-not` inside
  `metavariable-pattern` did not remove it.

**Struct fields resolve within ONE file.** With `type App struct{ server
*http.Server }` declared in the same file, `($X : *http.Server).ListenAndServe()`
matches `a.server.ListenAndServe()`. The same call in another file of the
package does not — with or without `--taint-interfile` (measured 2026-09-22).
This is most of the remaining recall gap: in Go, structs and their methods are
routinely split across files.

What stays missed: struct fields declared in another file, type assertions,
and untyped call results. `tools/recall.py` measures it at ~10% of sites on caddy.

### Other shapes

| Shape | Result |
|---|---|
| `exec.Command(...)` with `import x "os/exec"` | matches — aliases resolve |
| `exec.Command(...)` where `exec` is a **local variable** shadowing the package | **matches** — over-match, the engine compares the name |
| `f := exec.Command; f(...)` | missed — a function value is not a call site |
| `tls.Config{..., F: $V, ...}` | matches, also inside `&tls.Config{…}` |
| `tls.Config{...}` | also matches `new(tls.Config)` |
| `($C : *tls.Config).F = $V` | matches assignments |
| `($X : *http.Request).URL` (field read) | matches, **also on the left of an assignment** (`r.URL = u`) — the generator guards read fields (below) |
| `func $F($W http.ResponseWriter, $R *http.Request) { ... }` | matches funcs whose results differ too |
| `func ($S $T) $F(…) { ... }` | named receivers only — `func (T) F(…)` needs `func ($T) $F(…)` |
| `func($W …, $R …) { ... }` | matches func literals |
| `os.Args` | matches, including `os.Args[0]` |
| `import _ "net/http/pprof"` | matches — reported at the start of the `import (` block, not on the spec line |
| `pprof.Index` (a function used as a value) | matches as a plain reference |

A match that IS a declaration (a signature shape) has **no enclosing context** —
the match is the function, not inside one. `tools/feed.py` names it from `$F`.

A match inside a **package-level closure** (`var h = f(func(w, r) {...})`) also
has no enclosing context: 27 points on caddy, 78 on filebrowser. `feed.py`
recovers the enclosing `var` from the source.

### Packages that share a qualifier cannot be told apart by name

`rand.Read(...)` matches `crypto/rand.Read` **and** `math/rand.Read`; `template.*`
matches both `html/template` and `text/template`. `pattern-inside: import
"crypto/rand"` does not help — it matches any file that also imports it.
The working disambiguation is `pattern-not-inside: import "<sibling>"`, which
misses files importing both.

**Import patterns match by path prefix:** `import "math/rand"` also matches
`import "math/rand/v2"`. A guard naming a prefix of the rule's own package would
suppress every match; the generator skips those. The flip side: a crypto/rand
rule guarded by `import "math/rand"` is also suppressed in files importing
`math/rand/v2`. And a `math/rand/v2` rule, which cannot be guarded against its
prefix `math/rand`, fires in plain `math/rand` files — found by the G4 fixtures.
The generator instead REQUIRES the own import (`pattern-inside: import
"math/rand/v2"`), which is safe in that direction.

**Every rule now requires its own import** (2026-09-22). A qualifier is only a
name: zerolog's `github.com/rs/zerolog/log` is also `log`, and the stdlib
`log.Fatal` rule matched `log.Fatal().Err(err).Msg(...)` on gotify. Measured:
`pattern-inside: import "log"` rejects the zerolog file and still matches an
aliased `import stdlog "log"`. Safe for typed shapes too: a type can only be
written where its package is imported.

### Scoping, names and guards (measured for the overlay and framework maps)

| Shape | Result |
|---|---|
| `paths: include: ["/pkg/sub/*.go"]` | that directory only — not `pkg/sub/deeper/`, not siblings |
| `paths: include: ["/*.go"]` (one component) | **every depth** — a one-component glob is unanchored |
| `include: ["/*.go"], exclude: ["/dir/", …]` | root files only, when each top-level dir is excluded by name (`exclude: ["/*/"]` excluded everything) |
| `$N.M(...)` + `metavariable-regex` on `$N` | matches; one rule folds any number of names |
| `$X.$F.M(...)` / `$X.$M(...).F` + regex on `$F` / `$M` | matches field and method-result receivers |
| `pattern-not-inside: $X.F = $V` | drops the assignment target **and** every read on its right-hand side |
| `patterns: [$Y.F = $R, metavariable-pattern: {$R: <typed shape>}, focus-metavariable: $R]` | restores the RHS read (`r.Body = MaxBytesReader(w, r.Body, n)`), reported at the RHS; typed metavariables work inside `metavariable-pattern` |
| a sub-pattern emitted twice by PyYAML (anchor/alias) | **rule rejected** (`Expected a list for pattern-either`) — the generator's dumper never emits aliases |
| `$X.Static(...)` in a file importing echo | also matches `middleware.Static(...)` — a package qualifier is a receiver to the engine; name shapes exclude the module's qualifiers |

A guard that reuses a metavariable the main pattern binds (`$X`) constrains it:
`$X.$M(...).Body` with `pattern-not-inside: $X.Body = $V` never excludes
`c.Request().Body = …` (`$X` is `c`). Guards use fresh names (`$GX`).

### The test harness

- `--test` with a **directory** target requires a directory config (`the config
  must be a local directory`); pair one rule file with one fixture file.
- A rule that matches nothing in its fixture is reported as `'ruleid'
  annotation with no YAML rule` rather than as missed lines. Still a failure.
- `// todoruleid:` records an expected-but-missing match and passes; used in
  `tests/go/*.go` to document known misses.

---

## 9a. Python pattern shapes, measured

Measured 2026-09-23 to 2026-09-25 against this pin, before `build/lang/python.py`
was written (`docs/plans/python-map/evidence/probe-3.md`, `probe-5.md`,
`probe-6.md`). The fixtures in `tests/python/` re-verify each shape on every
`make check`.

| Code | Shape | Result |
|---|---|---|
| `subprocess.run(x)`, `sp.run(x)`, `from subprocess import run [as r2]; run(x)` | `subprocess.run(...)` | matches all four — imports resolve |
| `os.path.join(a)`, `path.join(a)`, `join(a)` via the three import forms | `os.path.join(...)` | matches all three |
| `c = sqlite3.connect(p)` or `with sqlite3.connect(p) as c:`, then `c.execute(q)` | `pattern-inside` on the assignment / `with` | matches |
| `sqlite3.connect(":memory:").execute(q)` | the chained call | matches |
| `def f(c: sqlite3.Connection)`, `x: sqlite3.Connection = …` | `metavariable-type`, `type: sqlite3.Connection` | matches — **annotated names only**; also through `from sqlite3 import Connection` and `import sqlite3 as s3` |
| the same with `type: Connection` | | no match |
| `c = sqlite3.connect(p); c.execute(q)` | `metavariable-type` | **no match**: no type is inferred from a constructor |
| `self.conn.execute(q)`, untyped parameter `c.execute(q)` | `$X.execute(...)` + `pattern-inside: import sqlite3 ...` | matches, by name only |
| `(sqlite3.Connection $C).execute(...)`, `($C: sqlite3.Connection)…` | §9's Go typed metavariable | **parse error** in Python |

So a module-level function, class or variable needs its qualified pattern alone.
A member has four shapes: a constructor local (assignment or `with … as`), the
chained call, `metavariable-type` on annotated names, and name + import guard,
the only one that reaches attributes, untyped parameters and call results.

**Import guards.** One `pattern-inside: import M ...` is met by `import M`,
`from M import x`, `import M as a` and a function-local import, and by any
import of a submodule `M.x`; not by importing a parent or sibling of `M`
(probe-3 addenda; the Go path-prefix rule of §9).

**Builtins and annotations** (`03-program-design.md` C62, measured in slice 5).
`type: builtins.str` matches nothing; `type: str` works. Generic (`list[str]`,
`IO[str]`), union (`X | None`, `Optional[X]`) and string annotations are
recorded there as known misses of `metavariable-type`.

**Anchoring** (`--output-enclosing-context`): a call in a method has context
`[function m, class A]`; a call in a lambda anchors to the enclosing `def`; a
module-level call has `enclosing_context: null`, so `feed.py` labels it
`scope: module`.

**Bare names match every use** (probe-5 §1). `shutil.rmtree` matches a call
(also through `from shutil import rmtree as rt`), a reference (`g =
shutil.rmtree`) and the target of `shutil.rmtree = v`; `$X.stdin` matches a
read and an assignment target. Each `= $V` shape matches a strict subset.

**The 5 s per-rule timeout drops points silently** (probe-5 §2). The largest
rule, `builtins.str.format` (2,518 alternatives), on borg's
`helpers/parseformat.py`: default timeout, 0 points in 7.26 s; `--timeout 0`,
5 points in 13.68 s. On all of borg in a full rule set the cost vanishes into
parallelism (51.27 s against 50.18 s chunked, identical 2,230 points).
`tools/scan.sh` passes `--timeout 0` for Python (`SCAN_FILES` mode).
`metavariable-pattern` over the holder names is no substitute: it matches
anywhere inside the bound expression (29 points against 27).

**A two-way import binds the last one** (probe-5 §3). borg imports `zstd` from
`compression` on 3.14+ and from `backports` otherwise; `backports.zstd.ZstdFile(...)`
matches and `compression.zstd.ZstdFile(...)` does not. 6 borg rows are lost,
and no import order is safe.

**Excluding a method constructor's own assignment** (C76, probe-6 addendum).
In the `patterns` block that binds `$X` and `$R`, `pattern-not-inside: $X =
$R.copy(...)` removes a use inside the assignment that binds `$X`
(`console = console.copy()`): over-match fell 99 → 90 on pip and 165 → 164 on
borg, with found unchanged. Two limits,
both measured: a use AFTER the assignment still binds an unrelated receiver
(pip `locations/__init__.py:96`); and with `p = q.resolve()` then
`p = q.resolve(p.read_text())`, the `read_text` use inside the second
assignment is also suppressed, though it binds from the first
(`evidence/slice-14.md`, 0 sites lost on pip and borg).

**Rule size costs CPU in Python**, unlike §10's Go measurement: from 1,041 to
2,053 rules, user CPU grew 1.45× on pip and 1.42× on borg
(`evidence/slice-19.md`). Wall time on this shared machine followed load; the
per-rule cost on a quiet machine is not measured (`docs/BASELINES.md`).

---

## 9b. Java pattern shapes, measured

Measured 2026-10-02 against this pin, before `build/lang/java.py` gets its shapes
(java-map slice 4, C25/C40; `docs/plans/java-map/evidence/feasibility-1.md`).
Each C40 shape class has a fixture `tests/java/oracle/shapes/<class>.java` whose
lines are marked `// shape: <class> expect: hit|miss`, and one hand-written rule
`<class>.yaml`: the shapes a generator could emit from the surface (`returns=`,
`type=`, `bases=`) for the ids the fixture uses. Every `expect: hit` line is a
site of that class by the oracle (`tests/tools/test_java_map.py`, T14); the
`expect: miss` lines are decoys. A class is matched when every hit line is the
start line of an engine result and no decoy is. Command, per fixture (04-slices
witness, slice 4 (2)):

    opengrep scan --json --timeout 0 --taint-interfile --taint-interfile-depth=-1 \
      --dataflow-traces --output-enclosing-context --config <class>.yaml <class>.java

`feasibility.py` prints the per-class verdicts below from those JSON files.

| Class | Fixture (hit lines / decoys) | Rule shapes | Result |
|---|---|---|---|
| `static-call` | 6 / 2 | `java.util.regex.Pattern.compile(...)`; java.lang also by simple name (`System.getenv(...)`) | **matched**: 6/6, decoys 0 |
| `static-import-call` | 2 / 1 | `java.lang.Math.max(...)` (resolves `import static`, also `.*`) | **matched**: 2/2, decoys 0 |
| `receiver-call` | 34 / 2 | `(T $X).m(...)` in raw, `<$A>`, `<$A, $B>`, `<?>`, `<? extends $A>`, `<? super $A>`, `<?, ?>` forms; the simple name under an import guard; `(T[] $A)[$I].m(...)`; `$T.class.m(...)` for Class; a `catch (T $X) { ... }` scope; a classic-`for` header scope | **matched**: 34/34, decoys 0 |
| `subtype-receiver-call` | 7 / 1 | the receiver-call shapes for each JDK subtype (`(java.nio.ByteBuffer $X).remaining(...)` for `Buffer.remaining`) | **matched**: 7/7, decoys 0 |
| `project-receiver-call` | 4 / 1 | the id's own type and JDK subtypes; `$X.getClass()` | **miss**: 1/4 (only `w.getClass()`) |
| `chain-call` | 8 / 1 | `<producer>.m(...)`: a static producer by name (`Runtime.getRuntime(...).exec(...)`), an instance producer by name on any receiver or none (`$X.getClass(...).getName(...)`, `getClass(...).getName(...)`) | **miss**: 8/8, but the decoy `n.map(null).collect(null)` on a project type is hit |
| `holder-call` | 6 / 1 | `java.lang.System.out.println(...)` (and `System.out…`); an inherited JDK field (`out.write(...)`, `this.out…`, `super.out…`) inside `class $C extends java.io.FilterOutputStream { ... }` | **matched**: 6/6, decoys 0 |
| `var-receiver-call` | 4 / 1 | typed receivers; `var $X = new T(...); ...` scope | **miss**: 1/4 (only the `var` constructor local) |
| `this-call` | 12 / 1 | Object's final methods bare, on `this` or `$C.this`; inside `class $C extends T` or `new T(...) { ... }`: `super.m(...)` and `$C.this.m(...)`, and `m(...)`/`this.m(...)` under `pattern-not-inside: class $D { ... $R m(...) { ... } ... }` | **matched**: 12/12, decoys 0 (fourth rule form) |
| `new` | 8 / 1 | `new T(...)`, `new T<>(...)`, `new T<$A>(...)`, `new T<$A, $B>(...)` | **matched**: 8/8, decoys 0 |
| `anonymous-new` | 5 / 1 | `new T(...) { ... }`, `new T<>(...) { ... }`, `new T<$A>(...) { ... }` | **matched**: 5/5, decoys 0 |
| `ctor-chain` | 3 / 1 | `super(...);` inside `class $C extends T { ... }` and inside `$C(...) { ... }` | **matched**: 3/3, decoys 0 (second rule form) |
| `method-ref` | 6 / 1 | `$R` + `metavariable-regex` on the text `^(java\.lang\.)?String::trim$` | **miss**: 4/6 (`host::endsWith`, `props::get` missed) |
| `ctor-ref` | 3 / 1 | as method-ref, `…::new` | **matched**: 3/3, decoys 0 |
| `static-field-ref` | 10 / 2 | `java.util.concurrent.TimeUnit.SECONDS`; a bare case label: `switch ((T $X)) { case $L: ... }` or `switch ($E.producer()) { case $L: ... }` + `metavariable-regex` on `$L` + `focus-metavariable: $L` | **matched**: 10/10, decoys 0 (second rule form) |
| `instance-field-ref` | 4 / 2 | `(java.awt.Point $X).x`; an inherited field as in holder-call, bare `out` guarded by `pattern-not-inside` a same-named parameter or local | **matched**: 4/4, decoys 0 (second rule form) |
| `field-write` | 4 / 1 | `(T $X).f = $V`, `+= $V`, `(T $X).f++` | **matched**: 4/4, decoys 0 |
| `annotation` | 9 / 1 | `@A` and `@A(...)`, qualified (java.lang also simple) | **matched**: 9/9, decoys 0 |
| `untyped-chain-call` (slice 4) | 4 / 1 | the chain-call shapes and typed receivers | **miss**: 2/4 (`helper().trim()`, `shelper().trim()` missed) |
| `foreign-field-receiver` (slice 4) | 10 / 1 | the receiver-call and field shapes | **miss**: 0/10 |
| `project-super-member` (slice 4) | 5 / 1 | the this-call and holder-call shapes | **miss**: 0/5 |
| `typevar-receiver-call` (slice 4) | 3 / 1 | the receiver-call shapes for the bound's type | **miss**: 0/3 |

The four classes marked (slice 4) were split out of the C40 vocabulary along the
engine's typing boundary below; their reason and the counts are in
`feasibility-1.md` and `evidence/slice-4.md`.

### Where the engine has a type for a receiver

A typed metavariable `(T $X)` matches when `$X` is (each measured on fixture
lines above, and on scratch probes with the same command):

- a parameter, a local with a written type, a try-with-resources variable, a
  typed lambda parameter: a qualified pattern `(java.util.regex.Pattern $X)`
  matches these through the file's imports;
- a for-each variable (also `final`), an `instanceof` pattern binding: only when
  the pattern spells the type as the code writes it. On a probe,
  `(java.util.regex.Pattern $X)` matched `for (java.util.regex.Pattern q : ps)`
  but not `for (Pattern p : ps)` with `import java.util.regex.Pattern`;
  `(String $X)` matched `for (String e : l)` and `o instanceof String s2`, and
  `(java.lang.String $X)` matched neither. So these need the simple-name form,
  which for a type outside java.lang the generator guards with an import of it
  (`pattern-inside: import java.util.regex.Pattern;` then `...`, or the
  on-demand `import java.util.regex.*;`). The guard's precision cost: a
  same-named project type that shadows the import inside the file (a nested
  class, or a same-package class under an on-demand import) is typed as the JDK
  one;
- a field declared by a lexically enclosing class, whatever qualifies it:
  `f`, `this.f`, `C.f` and also `other.f` and `Outer.this.f` (probe:
  `other.names.add(...)` with `List<String> names` in the enclosing class matches);
- the expression itself: a cast `((String) o)`, a literal, a conditional
  `(b ? s : "y")`, `new T()`.

It does **not** match (each a fixture `expect: hit` line that misses, or a probe):

| Receiver | Example | Result |
|---|---|---|
| a field of another class, even in the same file | `h.items.add(s)`, `Holder.SB.append(s)` | missed |
| an inherited field, even from a superclass in the same file | `items.add(s)` in `class W extends WBase` | missed |
| a JDK supertype pattern on a subtype receiver | `(java.nio.Buffer $X).remaining()` on a `ByteBuffer` local | missed: **no subtyping** |
| a JDK type pattern on a project subclass receiver | `(java.io.FileInputStream $X).read()` on `MyStream extends FileInputStream` (same file) | missed: **no class hierarchy** |
| `class $C extends T { ... }` (pattern-inside) on an indirect subclass | `class T2 extends T1`, `class T1 extends Thread` | missed |
| a method's result | `helper().trim()` (`String helper()` in the same file); `o.getClass().getName()` with `(Class<$A> $X)` | missed: **no return types are inferred** |
| …except `get` on a parameterised receiver | `l.get(0).trim()` (`List<String>`), `m.get(k).intValue()` (`Map<String,Integer>`), `o.get().trim()` (`Optional<String>`), and a project `Mine<String>.get(0)` | matched as the last type argument; `it.next()`, `l.remove(0)`, `mi.first()` missed |
| a catch parameter | `catch (IOException e) { e.getMessage(); }` with `(java.io.IOException $X)` | missed; `pattern-inside: catch (java.io.IOException $X) { ... }` matches. `pattern-inside: try { ... } catch (T $X) { ... }` misses a catch of a `try` that also has a `finally` |
| a local declared in a classic `for` header | `for (Class<?> c = …; …; …) c.getName();` | missed; `pattern-inside: for (T $X = $E; ...; ...) ...` matches, and `for (T $X = $E; ...;) ...` when the update clause is empty (`for (Iterator<…> it = …; it.hasNext(); )`); the header's condition is inside the scope |
| a receiver whose static type is a type variable | `<X extends CharSequence> … x.length()`, a field of type `E` | missed with `(java.lang.CharSequence $X)` and `(CharSequence $X)`; only the project's own variable name `(X $X)` matched (class `typevar-receiver-call`) |
| a generic cast | `((Map<?, ?>) v).entrySet()` | matched by `(java.util.Map<?, ?> $X)` and `(Map<?, ?> $X)`, not by `(java.util.Map<$A, $B> $X)` or the raw `(java.util.Map $X)` |
| an assignment expression | `(t = s).trim()` | missed |
| a class literal | `P.class.getName()` with `(Class $X)` or `(Class<$A> $X)` | missed; `$T.class.getName(...)` matches |
| an array element | `arr[0].trim()` with `(String $X)` | missed; `(String[] $A)[$I].trim(...)` matches (`(Class<?>[] $A)[$I]` for a generic element type) |
| a `var` local, an implicit lambda parameter | `var e = m.entrySet().iterator().next(); e.getKey()`; `l.forEach(x -> x.trim())` | missed; `var $X = new T(...); ...` matches a constructor-initialised `var` |

### Names: qualified, simple, generic, nested (C14)

| Rule | Code | Result |
|---|---|---|
| `java.util.regex.Pattern.compile(...)` | `Pattern.compile(s)` with `import java.util.regex.Pattern` or `java.util.regex.*`; `java.util.regex.Pattern.compile(s)` | matches all three |
| `java.lang.System.getenv(...)` | `System.getenv(s)` (no import) | **missed**: a java.lang type used through the implicit import does not resolve; `System.getenv(...)` matches. Same for `java.lang.System.out.println`, `new java.lang.StringBuilder(...)`, `new java.lang.Runnable() { ... }`, `@java.lang.Override` |
| `(java.util.List $X).add(...)` | `List<String> l` | **missed**: a raw type does not match a parameterised one; `(java.util.List<$A> $X)` matches; `(java.util.List<...> $X)` matches nothing |
| `(java.util.List<$A> $X).get(...)` | `List<? extends CharSequence> w` | missed; `(java.util.List<? extends $A> $X)` matches |
| `new java.util.ArrayList<$A>(...)` | `new ArrayList<>()` | missed; `new java.util.ArrayList<>(...)` matches the diamond and not `new ArrayList<String>()` |
| `(java.util.Map.Entry<$A, $B> $X).getKey(...)` | `Map.Entry<…> a`, `Entry<…> b` (`import java.util.Map.Entry`), `java.util.Map.Entry<…> c` | **matches all three** (probe `c14-nested`, `tests/java/oracle/shapes/c14-nested-names.java`) |
| `java.lang.Thread.State.RUNNABLE` | `State.RUNNABLE` (`import java.lang.Thread.State`), `java.lang.Thread.State.BLOCKED` | matches |
| `java.lang.Thread.State.NEW` | `Thread.State.NEW` (no import) | **missed** (probe `c14-java-lang-implicit`): the java.lang rule above, for a nested type too |
| `java.util.Map.Entry.comparingByKey(...)` | `Map.Entry.comparingByKey()` | matches |

So canonical nested names (C14's `Map.Entry`, `Thread.State`) need nothing
special; a java.lang type, top-level or nested, needs its simple-name form too.

### Shapes that need care

- **Method and constructor references.** No `::` pattern matches anything:
  `String::isEmpty`, `java.io.File::new`, `$T::new`, `$T::isEmpty`, `$T::$M`,
  `System.out::println` as an argument, and `<... String::isEmpty ...>` all give
  0 results on lines that contain them. `pattern: $R` with `metavariable-regex`
  on `$R`'s text matches the reference expression; it cannot type a receiver
  expression (`host::endsWith`), so `method-ref` stays a miss. `pattern-regex`
  also matches, but in comments too.
- **`pattern-inside: class $C extends T { ... }` is lexical:** it also covers a
  nested class inside `$C`. The decoy `start()` in a nested `Plain` (with its own
  `start()`) matched until the rule added `pattern-not-inside: class $D { ... $R
  start(...) { ... } ... }`, per method name; one guard for all names also
  removed a true `setName` in an anonymous `Thread` inside `Plain` (8/9). The guard
  also dropped `super.run()` inside an override `public void run()` (probe), so
  `super.m(...)` and `$C.this.m(...)` (an outer instance, `ThisCall.this.interrupt()`)
  sit outside it; only a bare or `this.` call is guarded.
  `ctor-chain`'s `super(...)` decoy in a nested `Leaf extends Mid` matched until
  `pattern-inside: $C(...) { ... }` tied it to `$C`'s own constructor.
- **A bare name matches every identifier.** `out` inside a FilterOutputStream
  subclass matched the parameter `out` of `g(byte[] out)` until guarded by
  `pattern-not-inside: $R $M(..., $T out, ...) { ... }` and `$T out = $V; ...`.
- **Switch labels.** `switch ((T $X)) { case $L: ... }` with `metavariable-regex`
  on `$L` and `focus-metavariable: $L` reports the label's line; the same with
  `{ ... case $L: ... }` is a rule parse error, and so is `pattern-inside: switch
  ((T $X)) { ... }`. A selector that is a call result needs the chain-call shape
  (`switch ($E.getHandshakeStatus()) { case $L: ... }`).
- **Anonymous classes and chains.** `new java.util.Comparator<>(...) { ... }`
  matches the diamond `new Comparator<>() { … }`, which `new T<$A>(...) { ... }`
  does not. A producer with no receiver, `getClass().getName()`, needs
  `$P(...).m(...)` beside `$X.$P(...).m(...)`. An instance producer matched by
  name also matches a project method of that name: the chain-call decoy
  `n.map(null).collect(null)` on a project `Names` with `map` and `collect` is hit
  by `$X.map(...).collect(...)`, so `chain-call` is unmatched as a class; that is a
  precision cost of name-only producers.
- **Method and constructor references of an imported type** need the text of
  the simple name (`^ArrayList::new$`), under the same import guard as a
  simple-name typed form.
- **Annotations:** `@A` matches a marker use only, not `@A(args)`; `@A(...)`
  matches both (probe: `@Deprecated(...)` on a bare `@Deprecated`), so `@A(...)`
  alone covers every use. `@java.lang.annotation.Retention(...)` matches
  `@Retention(...)` imported explicitly or by `.*`.

### Code behind a `\u` escape (C22)

`tests/java/oracle/shapes/c22-unicode-escape.java`, rule
`Runtime.getRuntime(...).exec(...)` and `new ProcessBuilder(...)` (qualified and
simple): the two plain control lines match (probe `c22-control`); none of the four
escaped lines does (probe `c22-escape`: `.exec(`, `Runtime.`,
`new ProcessBuilder(`, and a `\u000a` that ends a `//` comment so that javac
reads the call after it). The engine reads the escapes as text: its JSON carries
one `warn` error, `PartialParsing`, with ranges on lines 10, 11 and 12. The
engine is blind behind escapes; the oracle prints those sites and counts each in
`#count unicode-escape` (C22), so the loss is visible in recall's TOTAL.

### Enclosing context outside a method (C44)

`tests/java/oracle/shapes/c44-enclosing-context.java`, rule
`java.util.logging.Logger.getLogger(...)`, all 7 lines matched; the
`enclosing_context` of each result:

| Code | `enclosing_context` |
|---|---|
| a static field initialiser, a lambda in a field initialiser, a `static {}` block, an instance initialiser | `[class C44EnclosingContext]` — no function |
| a method of an enum constant's body (`PLAIN { void run() { … } }`) | `[function run, class Mode, class C44EnclosingContext]` — the constant's body is not a level |
| an enum constant's argument (`FAST(Logger.getLogger("f"))`) | `[class Mode, class C44EnclosingContext]` |
| a method, for comparison | `[function method, class C44EnclosingContext]` |

So C44's anchor holds: code outside a method has the class as its innermost
context, and `feed.py` names it `<type>` qualified with that class.

### Every site, scored against generated rules (C64)

A matched fixture class is an upper bound: the corpus holds forms no fixture
line has. `feasibility.py --per-site` generates one rule per (oracle id, class)
from the surface alone, in the forms of the class fixtures' rules above, scans
each corpus's oracle file list with the witness flags, and counts a site found
when a result of its id's rule spans its line (`feasibility-1.md`). The generator
reproduces every matched class's fixture hit lines (slice-4.md). The misses it
leaves in matched classes, read by hand:

| Site | Why |
|---|---|
| remoting `RemoteClassLoader.java:497` `definePackage(…)` (this-call) | the class declares its own `definePackage(String)` overload, so the same-name guard drops the inherited one |
| remoting `RemoteClassLoader.java:1073` `(referer == null ? this.cl : …).loadClass(…)` (receiver-call) | a conditional whose branches are a field and a call |
| remoting `JnlpAgentEndpointResolver.java:395` `RequestorType.PROXY` (static-field-ref) | a nested type named bare inside an anonymous `Authenticator`, visible by inheritance only |

A first per-site run also showed three forms now in the rules: a catch of a
`try` that has a `finally`; a classic `for` header with no update clause; and
`Outer.this.m()` for Object's methods.

C65 then admits a generated (id, form family) pair only when at least 80% of its
results on a corpus land on a line holding a site of that id. Measured this way,
two generator rules hurt precision (feasibility-1.md, revision 3):

- **A receiver typed by every JDK subtype reaches overriding members.** For
  example, `Closeable.close` on a `FileInputStream` receiver gave 5 of 43 results
  on its sites on remoting, because `FileInputStream.close` is its own id. Stopping
  the subtype closure at a type that declares the member raised that pair to 5/5.
  Because overloads are collapsed by name, this also hides an inherited overload:
  `ByteBuffer.position(int)` (added in 9) removed ByteBuffer from
  `Buffer.position()`'s receivers.
- **Name-only forms on Object's non-final methods** (`$X.toString()`,
  `$X.equals(...)`) land mostly on overrides. Remoting's `Object.equals` gave 5 of
  46 results on its sites. They are emitted for `getClass`, `notify`, `notifyAll`
  and `wait` only.

The pairs C65 still drops are mostly instance producers chained by name, such as
Stapler's `StringBuilder.append` (6/10) and `CharSequence.toString` (7/16).

### Traps met while classifying (java-map slices 5–19)

Each was measured on the pinned engine with minimal files and rules, then fixed
in `build/lang/java.py` or recorded as a limit. Evidence is in
`docs/plans/java-map/evidence/slice-N.md`.

**An import pattern matches by path prefix, from a parent down** (§9's Go rule,
measured again for Java).
- `import javax.management.DefaultLoaderRepository;` also holds in a file that
  imports `javax.management.loading.DefaultLoaderRepository`, and
  `import javax.management.*;` in one that imports `javax.management.loading.*`.
  An unrelated `import foo.bar.DefaultLoaderRepository;` does not match.
  The twin's own import patterns hold only where those lines are
  (slice-15.md Deviations 1; slice-16.md Deviations 1).
- A nested type's import is read the same way:
  `import jdk.incubator.foreign.VaList;` also matches
  `import jdk.incubator.foreign.CLinker.VaList;` (slice-18.md, "The C96 fix").
- So a simple-name form fires for a same-named type in a subpackage, or for a
  nested type of the same package. `twins()`, `parent_twins()`,
  `nested_twins()` and `nested_parents()` add a `pattern-not-inside` for each
  twin's import (T50, T51).

**The implicit `java.lang` import is not shadowed.** A `java.lang` type must
also be matched by its simple name, since the qualified pattern does not
resolve through the implicit import (above). The simple-name form then matches
even where a single-type import hides the `java.lang` type:
`import java.io.IO; IO.readln();` gave both `java.io.IO.readln` and
`java.lang.IO.readln`. The qualified forms resolve through the imports and do
not match. `shadows()` adds a `pattern-not-inside: import X;` for each surface
type with the same simple name (slice-10.md "Blockers", C86, T49). It knows
only the surface's types: a project class `IO` is not seen.

**Java's other shadowing rules are not followed** (recorded each slice from 12
to 18, not fixed).
- A same-package class shadows an on-demand import, but the engine still types
  `rs.getString(1)` as `java.sql.ResultSet` under `import java.sql.*;` when the
  package has its own `ResultSet` (slice-13.md Limits 1).
- A single-type import of an unrelated package wins over an on-demand import in
  Java. The typed forms still accept the on-demand import: `st.execute(s)` with
  `import java.sql.Statement;` and `import java.beans.*;` gets
  `java.beans.Statement.execute` too (slice-16.md Limits 1).
- Static calls follow the engine's own resolution instead: `Objects.toString(o)`
  with `import com.example.Objects;` beside `import java.util.*;` gives no
  point (slice-16.md Limits 1, `P4.java`).

**The rule loader reads some plain scalars as non-strings** and refuses the
rule (`Invalid rule schema … Expected a string value`, rc 7). Refused:
- YAML 1.1's booleans and nulls: `y`, `N`, `on`, `OFF`, `NULL`, `~` and the like;
- anything that is a decimal or hex float once underscores are removed,
  `inf`, `NaN` and `infinity` in any case included (`_1e5`, `_inf`).

Surface members such as `Point.y`, `DigestInputStream.on`,
`InflaterInputStream.inf` and `Float16.NaN` are bare patterns in some forms, so
the generator single-quotes them (`generate._engine_non_string`;
slice-7.md "YAML-ambiguous member names").

**Rule-test time grows with fixture lines times rule-file lines.**
- Loading a 394,011-line rule file on a 2-line fixture took 6.06 s.
- On top of that, each fixture line cost about 12.5 ms against it: a 4,266-line
  chunk took 59.4 s (slice-7.md "Measurement before the design").
- So Java's generated fixtures are split at `FIXTURE_BUDGET // rule-file lines`
  entries per file; the rule files are not split (C78).
- The cost is not proportional to the test count. Slice 14's `poi-sink/02.java`
  had fewer tests than `01.java` and took longer (slice-14.md Limits 11).
- The slowest file grew from 72 s (slice 8) to 202.77 s (slice 15) at a budget
  of 40,000,000. At 20,000,000 (C92) it was 138.60 s in slice 18, with the sink
  rule file at 169,734 lines (slice-18.md "Each rule-test file's time").

**`'ruleid' annotation with no YAML rule=` followed by an empty list** means a
rule matched a line that carries no annotation. The printed list is the
annotated ids that did not match (`../opengrep/src/osemgrep/cli_test/Test_subcommand.ml`
lines 853–895; slice-18.md "The C96 fix").

**A NUL in a comment can cost a whole file.** With a NUL in a comment and a
method whose name holds a format character, the engine reports
`PartialParsing` and emits 0 points for the file. feed has nothing to count,
since the loss is in the engine (slice-6.md "Limits carried forward" 2).

**Receivers with no written type, measured on real idioms.** The §9b table's
`var` and implicit-lambda rows cost sinks as well as sources.
- `var st = c.createStatement(); st.executeQuery(q);` gives no sink/sql.
- Spring's `t.query(q, (rs, i) -> rs.getString(1))` gives no source.
- A lambda parameter with a declared type keeps its points
  (slice-13.md Limits 2).
- A `var` set from a constructor is typed (`var v = new InitialContext();
  v.lookup(n)`; slice-14.md Limits 2).
- A field declared in a project class in another file has no type the engine
  sees. Stapler's three misses in slice 15 read `Facet.LOGGER` that way
  (slice-15.md Limits 2).

---

## 9c. PHP pattern shapes, measured

Measured 2026-11-11 against this pin, before `build/lang/php.py` got its forms
(php-map Gates 2 and 3: `docs/plans/php-map/evidence/probe-1.md`, `probe-2.md`,
`probe-6.md`), and in php-map slices 3, 6, 8, 9 and 16 (`evidence/slice-N.md`).
Each probe has hand-written fixtures and rules in `evidence/probe-N/<dir>/`, run
one engine process at a time with the always-on flags and `--timeout 0`:

    ../opengrep/bin/opengrep scan --config <dir>/rule.yaml --json --timeout 0 \
      --taint-interfile --taint-interfile-depth=-1 --dataflow-traces \
      --output-enclosing-context <fixture files>

No oracle site was compared in the probes; the slices measured against the
PHPStan oracle on FreshRSS and Cacti.

| Map shape | Verdict | Where |
|---|---|---|
| free functions by name | **supported**: `f(...)` and `\f(...)`, or `$F(...)` + `(?i)^\\?f$` | probe-1 §1 |
| superglobals | **supported**: the 8 names the engine special-cases written bare; `$GLOBALS` and upper-case variables only as `$V` + regex | probe-1 §2 |
| typed receivers | **only through `metavariable-type`**; no inline typed metavariable parses | probe-1 §3 |
| constructor-bound locals | **supported**: `metavariable-type` alone types a `new` local | probe-1 §3, §4 |
| stream URLs | **supported**: a literal, or `"$S"` + `metavariable-regex`, through constant propagation | probe-1 §5 |
| constructs | **supported**: eval, the four include forms, backtick, echo, print, exit; `echo` needs a guard against inline HTML | probe-1 §6, probe-2 §1 |
| anchors | **supported**: `extra.enclosing_context`; top-level code gives `[]` | probe-1 §7 |
| typed and promoted properties | **supported** with the property name compared | probe-2 §4 |
| `parent::` | **supported** for direct subclasses | probe-2 §6 |
| namespace guard | only as a whole-file text regex, never a `namespace` pattern | probe-1 §3, probe-2 §7, probe-6 §2 |

**Free functions** (probe-1 §1).
- The bare pattern is case-insensitive both ways: `exec(...)` hits `EXEC($c)`.
  The qualified pattern is case-sensitive, and neither spelling covers the
  other: `\EXEC($c)` is hit by neither `exec(...)` nor `\exec(...)`.
- The engine resolves `use function`, so `exec(...)` also hits a call that PHP
  sends to `Other\exec` under `use function Other\exec;`, and a same-namespace
  user function named `exec`: an over-match by name. The committed forms carry
  no guard for it (php-map C71, C135).
- A first-class callable `strlen(...)` is not hit by the name pattern, and
  `$F(...)` binds `$F` to the text `...`.
- **A call head's regex is given the whole callee text** (slice-16.md, `probe4/`).
  A `$F(...)` rule with regex `.*` reports `exec`, `$pdo->exec`, `PDO::exec`,
  `$this->exec`, `$a->b->exec` and `$o?->exec`. A namespaced static call holds
  spaces for its separators: `\Uri WhatWg Url::parse`. So a case-insensitive
  regex for exactly `exec` on `$F` matches the free function only, and a
  case-insensitive regex for any text holding `password` matches methods by
  running past the receiver. Metavariable regexes are case-sensitive in all
  three positions (`$F`, `$O->$M`, `new $C`).

**Superglobals** (probe-1 §2, probe-2 §2). `$_GET`, `$_POST`, `$_COOKIE`,
`$_REQUEST`, `$_FILES`, `$_SERVER`, `$_ENV` and `$_SESSION` match written bare.
A PHP variable whose name is upper case cannot be written literally in a pattern
(it reads as a metavariable), so `$GLOBALS`, `$HTTP_RAW_POST_DATA` and the like
need `$V` + `metavariable-regex`. `$_GET` matches its own write target; a
`pattern-not-inside` of the assignment forms, focused on the target, removes
writes. Lower-case predefined variables (`$argv`, `$http_response_header`) are
literal and match `global $argv;` too.

**Typed receivers** (probe-1 §3, §4).
- `'($X : PDO)->query(...)'` and `(PDO $X)->query(...)` are rule parse errors.
  The only typed form is `metavariable-type`.
- A constructor-initialised local (`$db = new PDO(…)`) is typed by
  `metavariable-type` alone, unlike Python (§9a).
- The type is matched by its written spelling, the class name
  case-insensitively: `PDO` and `\PDO` are separate branches. Imports resolve,
  aliases included (`use PDO as Conn;`).
- **Namespace over-match**: in `namespace App;` with no `use PDO;`, `type: PDO`
  and `new PDO(...)` still hit, though PHP reads `App\PDO`.
- **A `namespace $N; ...` pattern breaks the file.** On any file with an
  anonymous global block `namespace { … }` the engine warns `Failure:
  name_of_ids: empty ids`, and **every rule in the run** gives 0 results for
  that file. So no rule may hold a `namespace` pattern; probe-6 §2's guard is a
  whole-file regex instead.
- Method names are case-sensitive in `$X->query(...)` and `C::m(...)`, while
  PHP's are not; `$X->$M(...)` + `(?i)^query$` hits both.
- Not typed: nullable and union parameters, catch parameters, docblocks, method
  results, and subtypes (`SplFileObject $f` for `type: SplFileInfo`).
- `new class extends T {}` is hit by `new class extends T { ... }`, but an
  anonymous class with constructor arguments needs `new class(...) extends T
  { ... }`.

**Typed properties and `parent::`** (probe-2 §4, §6). `class $C { ... T $P; ...
}` with `$this->$Q->m(...)` and `metavariable-comparison: str($P) ==
f"${$Q}"` hits public, readonly and promoted properties. `parent::$M(...)`
inside `class $C extends T { ... }` works for a direct subclass; an indirect
subclass in another file is not knowable.

**Stream URLs** (probe-1 §5; slice-3.md).
- Constant propagation resolves a local, a `define`d constant, a top-level
  `const` and a class constant, for literal and regex forms alike. The quote
  style does not matter.
- `metavariable-regex` on `"$S"` sees the content without quotes; on `$S` it
  sees the literal's source text.
- The scheme is compared case-sensitively: `'PHP://INPUT'` is hit by no form,
  though PHP accepts it.
- **The engine reads source text and decodes no escape**: `"php:\x2f/input"` and
  `"php://\151nput"` are not `php://input` to it, while `"php://input\0"` is (a
  prefix). The oracle counts such uses apart.

**Constructs** (probe-1 §6, probe-2 §1, probe-6 §1; slice-6.md Findings 1).
- `echo(...)` is a rule parse error. `echo $X;` hits inline HTML and each
  `<?= … ?>`: **inline HTML is an `echo` of a string.** The form that keeps only
  expression output is `echo ..., $X, ...;` (or `print $X`) with a
  `metavariable-pattern` of `pattern-not: '"..."'` on `$X`.
- **Constant propagation folds echo operands.** With it on, that form drops
  `$s = 'lit'; echo $s;`, `echo 'a' . 'b';`, `print C;` for a `const`, a plain
  heredoc or nowdoc, and `"a$s"` when `$s` folds. The oracle cannot copy the
  folding, so the echo and print rules carry `options: {constant_propagation:
  false}` (php-map C81); a variable holding a literal is then a point.
- **`exit` and `die` are one construct.** Either keyword's pattern hits both.
  The literal pattern `exit(...)` prefilters on the text `exit`, so a file with
  only `die(1); die;` gets no point: 27 FreshRSS sites in 12 files and 9 Cacti
  sites in 3 files were lost that way. `$F(...)` with `(?i)^exit$` has no such
  prefilter and matches both; a `die` regex never matches, because the engine
  names the callee `exit`. The generator writes `exit` in the regex form
  whatever `FORMS` says, and refuses `Core.die` (php-map C139).
- `\exit(...)`, `\die(...)` and `\clone(...)` are refused by the engine as
  patterns, so those function rows are written unqualified only (php-map C135).

**Engine representations with another meaning** (slice-8.md Findings 3).
- **`(expr)(args)` is a `call_user_func` call** when the file's text holds
  `call_user_func` or `call_user_func_array`: the literal rule's text prefilter
  decides. `($o->m)(1)` alone gives no point. Cacti's `($this->mailer)(...)`
  gets one, from `call_user_func_array` 31 lines above.
- **A first-class callable is a `Closure::fromCallable` call**: `strlen(...)`,
  `self::x(...)` and `$o->y(...)`, with or without `fromCallable` in the file.

**Silent losses** (probe-1 §8; slice-3.md; slice-9.md Findings 2, Limits 1).
- **A list with an empty slot** (`[$a, , $b] = f();`, or a leading `[, $b]`)
  drops every `echo` point in its file, with `errors` empty; `print`, `printf`
  and `exec` points stay. FreshRSS's `cli/actualize-user.php:57` costs its 2
  `echo` sites.
- `echo B'x';`, an upper-case binary-string prefix, stops every later `echo`
  point in the file. `<?= $a, 'b' ?>` is an engine parse error.
- `final readonly class` and `abstract readonly class` give `PartialParsing`
  ("`readonly` was unexpected"); calls inside the class still hit. FreshRSS has
  9 partially parsed files; 7 templates among them hold 231 of its 2,492 `echo`
  sites, which get no point (`app/install.php` 103, `app/layout/aside_feed.phtml`
  58, five views).
- Braced and unbraced namespaces in one file parse in the engine but are a
  parse error to PHPStan.

**Anchors** (probe-1 §7). Functions, methods (of a class, trait or enum),
property hooks and nested functions are levels. The namespace never is, and an
anonymous class's method has no class level. Closures and arrow functions are
not levels: they anchor to the enclosing function. Top-level code and templates
give `[]` (Python gives `null`), so `feed.py` anchors them to a `<file>`
pseudo-function at line 1 (php-map C27).

**Files and ids** (probe-1 §8). `.php`, `.phtml`, `.tpl` (parsed as PHP even
when it is Smarty) and a `#!/usr/bin/env php` script are scanned. `.inc`,
`.php5`, `.module` and the other extensions are not, **even as explicit
targets** (`Ran 2 rules on 0 files`, rc 0), unless `--scan-unknown-extensions`
is passed; `tools/corpus.py` lists `.php` and `.phtml` only. A rule id must
match `^[a-zA-Z0-9._-]*$`, and one bad id refuses the whole rule file, so
`PDO::query`, `$_GET` and `Foo\Bar` go through an injective encoder (php-map
C23). PHP 8.x syntax (attributes, enums, `match`, named arguments, `?->`,
property hooks, `new Foo()->bar()`, DNF types) parses.

**Cost** (probe-1 §9, probe-2 §8, probe-6 §3; slice-6.md).
- On a 2,000-line fixture, a literal branch costs about 0.5 ms; a
  `$X->$M(...)` + `(?i)` regex branch 1.9× that; one alternation over 50 names
  0.1× the 50 literal branches. The whole-file guard added 2.5–3.6 ms per rule
  on a 76 KB file.
- Probe-6's guard, anchored at `\A` with possessive and bounded repetitions,
  took at most 1.5 s on 2 MB adversarial files. Where it cannot fire (a file
  over roughly 0.4–0.7 MB, or `use` text near the class name) it keeps the
  point: an over-report, never a loss.
- **At corpus scale the forms decided the cost.** A synthetic map that maps
  every surface row (5,965–5,966 rules) scanned Cacti in 1,252.9–1,270.4 s with
  case-insensitive regex functions or methods, 872.0 s with literal names
  (3 rules unparsed), and 1,505.3 s and 1,110.4 s with literal names under
  other loads; Cacti's user CPU fell 21% with literal methods. Each fallback
  cost 0 recall on the synthetic map (php-map C135: Cacti 19779/19865). So the committed `FORMS` is
  `literal/literal/guards-off` (php-map C135) and Cacti has its own 3,600 s
  scan limit (C137). The engine's cost follows the machine's load, and the
  per-rule split was not measured (`scan.sh` passes no `--time`).
- The sampled peak RSS of a synthetic scan was 4.9–6.3 GB on FreshRSS and
  5.5–6.9 GB on Cacti.

## 10. Rule count does not limit scan time

One generated rule per stdlib func/method, caddy (224 files), full flag set:

| rules | wall clock | findings |
|---:|---:|---:|
| 100 | 2.5s | 950 |
| 500 | 3.0s | 1,145 |
| 1,500 | 5.2s | 1,771 |
| 4,853 | 10.7s | 3,337 |

0 errors at every size. A complete Go map is well inside this range, so one
rule per (entry, role) costs nothing that matters. (The earlier "5.5s" figure in
§6 is 76 corpus rules in default mode, not the 2,040-rule corpus.)
