# OpenSemantic Maps — design

**Date:** 2026-09-22
**Status:** approved; Phases 1–4 implemented for Go (the complete stdlib map).
Revised 2026-09-22 during implementation — changes are marked *(revised)* and
recorded in `DECISIONS.md` D11–D18.
**Companion docs:** `ENGINE-NOTES.md` (every measurement behind this),
`BUILD.md` (obtaining the engine), `BASELINES.md` (regression numbers)

---

## 1. The idea

### 1.1 The question this answers

When you land in an unfamiliar codebase and have to reason about its security,
the questions you need answered are structural:

- Where does untrusted data enter this program?
- Where does it do something irreversible?
- Where are the checks, and what do they actually guard?

No tool answers those. Every existing tool answers a different question — *"is
this particular pattern a bug?"* — which requires whole-program reasoning, is
expensive, is frequently wrong, and produces output a reader must then
re-litigate. Worst of all it is **incomplete in an unknown way**: you never
learn what it did not look at.

We build the map instead of the verdict. For each language, enumerate every
construct that matters semantically to a security reader — every way data
enters, every consequential operation, every validator, every entry point,
every access check, every crypto primitive — record it as structured data, and
compile it into Opengrep rules. Any codebase in that language can then be
projected onto the map in seconds.

### 1.2 Why this is not a rule pack

This distinction is the whole project, and it is easy to miss because the output
format is the same (Semgrep YAML).

A **rule pack is a collection.** It grows by accretion: someone thinks of a bug
pattern and adds a rule. There is no denominator. "Does this ruleset cover every
way a Go program writes to the filesystem?" is not merely unanswered — it is
structurally unanswerable, because nothing defines the set the ruleset is a
subset of.

A **map is an enumeration.** You walk the language's API surface and classify
every symbol. You can then state precisely: what is covered, what was reviewed
and deliberately excluded and why, and what nobody has opened yet.

That is a categorically different object, and it is the reason the maps are
**data** rather than hand-written rules. Data can be diffed against an
enumerated surface; rules cannot. Everything else in this architecture follows
from wanting that property.

The evidence that accretion fails: the bundled 2,040-rule corpus fires only when
it thinks something is *wrong*, and on Jenkins Stapler **80 of 81 findings were
self-labelled LOW confidence, LOW likelihood, LOW impact**. It spent its entire
output budget on judgements it did not believe, while never answering where
input enters the program.

### 1.3 Completeness is a correctness precondition

Not a quality bar to aspire to — a precondition for the queries to mean
anything.

The value lives in intersections: `source ∩ sink`, `sink − sanitizer`,
`entrypoint − guard`. An intersection is sound only if **both sides are
complete**. A source list that is 60% complete intersected with a sink list that
is 70% complete misses over half the real co-locations — and, critically, gives
no indication of which half.

This is why D8 insists `excluded` and `unreviewed` never collapse into a single
percentage. A coverage number you cannot decompose is a number you cannot trust
a query against, and an untrustworthy query is worth less than no query.

### 1.4 The insight that makes it work

Points of interest **compose**. A single point is weakly informative — knowing
that `exec.Command` is called somewhere is barely news. But the *intersection*
of labelled points is strongly informative.

We tested this — twice. *(revised 2026-09-22)* The first test (six
hand-written rules on caddy, four `source ∩ sink` functions, one reported as an
SSRF surface) **did not hold up** when each function was read: three were a
source pattern matching the function's *own* outbound response, and the "SSRF"
helper serves its request in-process. Both were labelling mistakes, and the
schema now prevents them (`BASELINES.md` has the full account).

Re-run with the generated seed map and proper query semantics (D16),
`source ∩ sink` on caddy returns **7 functions**, each read by hand. Three are
lines caddy's maintainers themselves marked `//nolint:gosec` after a security
review — an open-redirect guard, an admin-API response write, a self re-exec —
and one is the admin config API. Found in seconds by intersecting pattern
rules, with no dataflow analysis. Co-location is a reason to look, not evidence
of a flow; for a map, that is the job.

That result generalises. `source ∩ sink` finds candidate flows.
`sink − sanitizer` finds unguarded operations. `entrypoint − guard` finds
unauthenticated surface. `crypto ∩ source` finds attacker-influenced key
material. None of these require the engine to be smart; they require the map to
be **complete and consistently labelled**.

Completeness and consistency are exactly what an enumeration gives you and what
hand-written rules never do.

### 1.5 Why this engine, specifically

The design follows from measured properties of Opengrep 1.30.0. Full detail in
`ENGINE-NOTES.md`; the decisive facts:

**Strong — and the design leans entirely on these:**

- 64 languages, fast: 224 Go files in 5.5s.
- Pattern matching with constant propagation, deep-expression matching
  (a pattern between `<...` and `...>`), `metavariable-comparison`, and typed metavariables — all
  verified working.
- A real rule test harness (`--test`, `# ruleid:` / `# ok:`).
- `--output-enclosing-context` anchors every finding to its enclosing function.
  Measured at **100% resolution** on caddy. This is what makes composition
  possible at all.

**Weak — and the design depends on none of these:**

- Default taint mode resolves **3 of 14** propagation mechanisms.
- Interface dispatch resolves in Java, not in Go.
- Function values moving through data (dispatch tables, returned closures) drop
  call-graph edges **silently** — no finding, no error.
- Termination is by explicit cutoff, not lattice convergence. `Sig_fixpoint.mli`
  states there is "no fixpoint in the shape domain."
- A duplicate bare class name **anywhere in the project** — including in a file
  that is never scanned — can flip an interface-dispatch finding from 1 to 0.

The bet is therefore precise: build the thing this engine is genuinely excellent
at, and build nothing that depends on the parts it is not. If a future proposal
leans on taint reachability for correctness, that proposal is fighting the
measurements.

### 1.6 Strategy, in order

1. **Bet entirely on the engine's strength.** 100% pattern matching, 0%
   dataflow. Not a compromise — choosing the substrate that holds weight.
2. **Data is the artifact; rules are a build output.** Completeness must be
   measurable, and only data can be measured against a surface.
3. **Close the vocabulary.** Intersections need both sides from one fixed set.
4. **Anchor every point to its enclosing function.** The join key for every
   query. Without it there is no composition, only a list.
5. **Sequence to de-risk the expensive part.** Schema → generator → coverage
   meter → *then* classification. Human classification is the irreplaceable
   work; never spend 800 classifications against an unproven generator or an
   unmeasured surface. This is the most important ordering decision here.
6. **Go first** — the smallest surface where exhaustiveness is genuinely
   achievable. Prove the method before scaling the motion.

**End state.** `maps/go.yaml` complete means: point it at any Go repository and
get back, in seconds, a labelled and anchored map of its entire
security-relevant structure with a stated coverage guarantee. Queries compose
for free; each additional language reuses the same machinery.

### 1.7 What this project explicitly is not

- **Not a vulnerability scanner.** It never says "this is a bug."
- **Not a triage system.** It reaches no verdict, assigns no priority beyond
  the labels the map itself carries.
- **Not coupled to a consumer.** What reads the map and what it concludes is a
  separate concern, deliberately out of scope.
- **Not a fork of the engine.** Opengrep is a pinned dependency, referenced by
  commit, never edited from this repo.

---

## 2. Architecture

### 2.1 Data flows one way

```
  coverage/<lang>-api-surface.txt        the enumerated API surface
            │
            │  human classification (the actual work)
            ▼
  maps/<lang>.yaml                       ← THE ARTIFACT
            │
            │  build/generate.py
            ▼
  rules/<lang>/poi-<role>.yaml           ← generated, never hand-edited
            │
            │  opengrep scan
            ▼
  findings (JSON/SARIF)  ──►  tools/feed.py  ──►  points-of-interest records
            │
            ▼
  coverage/<lang>-coverage.json          which surface cells are mapped
```

### 2.2 Repository layout

```
maps/<lang>.yaml                 source of truth — data, not rules
schema/roles.yaml                the closed POI vocabulary
schema/map.schema.json           validates a map's structure
build/validate.py                schema + roles.yaml + surface; names the entry
build/generate.py                maps/ -> rules/ AND synthesized fixtures
build/lang/<lang>.py             per-language pattern shapes + fixture synthesis
build/surface_<lang>.py          enumerates the API surface
build/coverage.py                per-symbol coverage report
rules/<lang>/                    GENERATED — never hand-edited
tests/<lang>/                    hand-written fixtures (# ruleid: / # ok:)
tests/<lang>/generated/          GENERATED fixtures
coverage/<lang>-api-surface.txt  the enumerated surface (generated, checked in)
coverage/<lang>-coverage.json    per-symbol status, rolled up per package
tools/feed.py                    findings -> POI records
tools/compose.py                 the composition queries
tools/oracle/go, tools/recall.py measured recall against go/types
tools/gosec_recall.py            recall floor: //nolint:gosec lines
Makefile                         `make check` is the CI contract (D13)
tools/scan.sh                    scan wrapper w/ correct flags
tools/test-rules.sh              rule test harness runner
tools/fetch-corpus.sh            materialise pinned corpora
engine.yaml                      pinned Opengrep build
corpus.yaml                      regression corpora by repo+commit
seed/                            working rules from the exploration phase
```

### 2.3 Why generate rather than hand-author

This is the load-bearing architectural decision.

1. **Completeness becomes measurable.** The map can be diffed against an
   enumerated API surface, producing a real coverage number per symbol,
   rolled up per package. Hand-written rules can never answer "are we done with
   `net/http`?"
2. **One entry feeds many rules.** The same entry supplies a POI inventory
   rule, a taint `pattern-sources` block, and a sink list — without the same
   API string being typed into three files and drifting apart.
3. **Bulk edits stay safe.** Reclassifying a facet across 400 entries is a data
   edit. As hand-written YAML it is 400 surgeries, and some will be missed.
4. **Review is tractable.** A map entry diff is readable. A 2,000-line
   generated `pattern-either` block is not.

The cost is one indirection: you debug a generator, not only a rule. At the
expected scale — thousands of entries per language — that trade is clearly
worth it.

**Enforcement:** generated files carry a `# GENERATED from maps/<lang>.yaml —
do not edit` header, and `make check` fails if `rules/` or the generated
fixtures differ from a fresh regeneration (D13). That is what stops hand-edits
from silently surviving.

---

## 3. The map entry

### 3.1 Schema *(revised — as built: `schema/map.schema.json`)*

A map is a document rather than a bare list, because exclusions are
classification work too:

```yaml
lang: go
surface: coverage/go-api-surface.txt
entries:
  - api: os/exec.Command        # the surface symbol id, exactly
    role: sink                  # closed set (schema/roles.yaml)
    facet: process-exec         # closed set, scoped to role
    args: [0, 1]                # parameter indices carrying the value
    returns: [0]                # result indices carrying the value (sources)
    via: [typed, var, ctor]     # receiver shapes to generate; default all (D17)
    tricky: false               # true = hand-written fixture required
    match: {pattern: ...}       # escape hatch: raw Opengrep body; needs tricky
    note: "argv[0] is the binary; shell semantics only via `sh -c`"
    refs: [https://pkg.go.dev/os/exec#Command]
exclusions:
  - match: "math.*"             # a symbol id, or a glob
    as_of: go1.25               # a glob does not cover symbols added later
    reason: pure arithmetic; no I/O, no trust boundary
```

Only `api` plus `role`/`facet` (or `roles:`) are required. What the first draft
repeated per entry is now derived: `lang` from the file; package, receiver,
kind (func / method / field / var / type), signature and `since` from the
surface. `variadic_from` was dropped — nothing consumed it. `receiver_type`
(§12 Q4) was not needed: typed metavariables work in Go (ENGINE-NOTES §9).

### 3.2 An entry may hold several roles

This is not a rare edge case, and single-label schemes get it wrong.

```yaml
- api: os.ReadFile
  lang: go
  pkg: os
  roles:
    - {role: sink,   facet: file-read, args: [0],
       note: "the path argument — path traversal"}
    - {role: source, facet: file-read,
       note: "the returned bytes — untrusted content"}
```

`os.ReadFile` is a **sink** with respect to its path argument (an attacker who
controls the path reads arbitrary files) and a **source** with respect to its
return value (the bytes are untrusted). Both are true simultaneously and about
different positions in the same call.

The schema therefore accepts either a single `role`/`facet` pair at top level,
or a `roles:` list. The generator normalises to the list form.

### 3.3 Worked examples across roles

```yaml
# source — untrusted data enters (a FIELD read; covers r.URL.Query() too)
- api: net/http.Request.URL
  role: source
  facet: http-request
  via: [typed]    # a *Request built by http.NewRequest is OUTBOUND (D17)

# sanitizer — narrows or validates
- api: strconv.Atoi
  role: sanitizer
  facet: type-coerce
  args: [0]
  note: "total: the int result cannot carry string payload. Errors ignored in
         practice, but the value is still safe."

# entrypoint — external control begins
- api: net/http.HandlerFunc
  role: entrypoint
  facet: http-handler
  note: "the canonical Go HTTP entry point; also match methods with the
         (ResponseWriter, *Request) signature"

# guard — access decision
- api: crypto/subtle.ConstantTimeCompare
  role: guard
  facet: authn
  note: "presence indicates a deliberate secret comparison; absence near
         secret material is itself interesting"

# config
- api: crypto/tls.Config
  role: config
  facet: tls
  note: "a struct type: generated as the literal tls.Config{...}; the fields
         that matter (InsecureSkipVerify, MinVersion) are their own entries"

# propagator
- api: fmt.Sprintf
  role: propagator
  facet: format
  args: [1]
  note: "format string at 0 is usually constant; taint rides the varargs"
```

*(revised)* The first draft marked `tls.Config` `tricky` because literals need
a different shape from calls. The generator now derives the shape from the
symbol's kind, so it is not. `tricky` is for roles no generated shape can
express: `fmt.Fprintf` is an `html-render` sink only when its writer is an
`http.ResponseWriter` — a `match:` override plus a hand-written fixture.

---

## 4. The vocabulary

### 4.1 The closed set

`role` is what the construct **is**. `facet` is the **domain**. Both live in
`schema/roles.yaml` and are enforced by JSON Schema, so a mistyped facet fails
the build instead of silently creating a category of one.

| role | meaning | facets |
|---|---|---|
| `source` | untrusted data enters | `http-request` `cli-arg` `env` `file-read` `network` `ipc` `database` `deserialized` |
| `sink` | consequential operation | `process-exec` `sql` `file-write` `file-read` `net-outbound` `deserialize` `template-render` `html-render` `log-write` `redirect` `reflection` `code-eval` |
| `sanitizer` | neutralizes or validates | `escape-html` `escape-sql` `path-normalize` `allowlist` `type-coerce` `encode-url` |
| `propagator` | carries a value through | `copy` `concat` `format` `collection` |
| `entrypoint` | external control begins | `http-handler` `cli-main` `rpc` `event` `scheduled` |
| `guard` | access decision | `authn` `authz` `csrf` `ratelimit` |
| `crypto` | operations on key material or randomness | `rng` `hash` `cipher` `kdf` `signature` `key-material` |
| `config` | settings that change the security model | `tls` `cors` `cookie` `header` `permission` |

**`crypto` vs `config`:** `crypto` is an *operation* on key material or
randomness; `config` is a *settings object* that changes the security model.
`tls.Config{...}` is settings → `config/tls`. (`crypto/tls-config` existed in an
earlier draft and collided with `config/tls`; it was removed. The seed rule
labelling it `crypto` is wrong and is superseded per D9.) `schema/roles.yaml`
also defines every facet in one line and carries classification rules (D14).

### 4.2 Why closed

The entire value proposition is composition, and composition requires a fixed
set. The caddy `source ∩ sink` result was only possible because both sides drew
from the same vocabulary. An open vocabulary degrades into free-text tags:
`"user-input"`, `"userInput"`, `"untrusted"` and `"http-param"` all mean the
same thing and none of them intersect.

Closed also makes coverage meaningful. "Is `net/http` done?" is answerable only
if the set of things it could be done *with respect to* is finite.

### 4.3 Extension rules

- A new **facet** requires at least two languages exhibiting it. Otherwise it is
  a `note`, not a category. This prevents the taxonomy accreting one-off
  language quirks. **The initial table above is exempt** — it is the seed, drawn
  from Go alone; the rule governs additions made after the first language.
- **`role` stays at eight.** New domains are absorbed as facets. If something
  genuinely cannot be expressed as a facet of an existing role, that is a design
  discussion, not a routine addition.
- Adding either requires updating `schema/roles.yaml`, and every existing map is
  revalidated against the new schema in CI.

---

## 5. Generation

### 5.1 What gets produced

**One rule per map entry and role** (an entry with two roles yields two
rules). Not per facet — that was an earlier mistake, since
Opengrep metadata is attached to the *rule*, not to each `pattern-either`
branch. A rule matching `exec.Command`, `exec.CommandContext` and
`syscall.Exec` cannot carry three different `api` values, so grouping by facet
destroys exactly the label that makes points composable.

The api travels in **both** the rule id and the metadata, so it survives even if
a consumer drops metadata:

```yaml
# GENERATED from maps/go.yaml — do not edit
rules:
  - id: poi-go-sink-process-exec--os_exec-Command
    message: "Process execution — os/exec.Command"
    languages: [go]
    severity: INFO
    metadata:
      role: sink
      facet: process-exec
      api: os/exec.Command
      pkg: os/exec
      subcategory: [audit]
      confidence: HIGH
    pattern: exec.Command(...)
```

Design choices in that output, each deliberate:

- **`severity: INFO`** — these are not findings. Anything higher pollutes
  severity filtering downstream.
- **`subcategory: [audit]`** — reuses Semgrep's existing convention for "a place
  that needs review", so the output interoperates with the corpus.
- **`role`/`facet`/`api` in metadata** — this is what makes points composable.
  Without it, a point is an unlabelled location.
- **One rule per entry** — the only shape that preserves api identity.
  `pattern-either` is still used *within* an entry when one api has several
  syntactic forms (a method and its package-qualified equivalent, say).

**Rule count is not a constraint — measured.** *(revised)* The earlier
argument here ("2,040 rules over 224 caddy files in ~5.5s") misread the
baseline: that figure is the 76-rule Go corpus. Measured directly instead: one
rule per stdlib func and method, **4,853 rules, scans caddy in 10.7s** with 0
errors (ENGINE-NOTES §10). A complete Go map is well inside that.

### 5.2 Generation is not a trivial string substitution

Each language needs a small amount of pattern-construction logic:

- **Go**: package-qualified calls (`exec.Command`) vs methods on a receiver
  (`(*http.Request).FormValue`) vs composite literals (`tls.Config{...}`).
  Import aliasing means the qualifier is not reliable — Opengrep resolves this,
  but the pattern shape differs.
- **Python**: module functions, methods, and the `from x import y` form that
  strips the qualifier entirely. Needs both `os.system(...)` and `system(...)`
  variants where the import form is common.
- **Java**: fully-qualified vs imported, method overloads (same name, different
  arity), and static vs instance. Typed metavariables work here and should be
  used — `(String $X)` is verified working.
- **JS/TS**: CommonJS vs ESM, destructured imports, dynamic property access.

This logic lives per-language in `build/lang/<lang>.py`, so adding a language is
a bounded task with a clear interface.

### 5.3 Scanning

The generated rules must be run with:

```
--taint-interfile --taint-interfile-depth=-1 \
--dataflow-traces --output-enclosing-context
```

`--output-enclosing-context` is not optional — it is what anchors a point to a
function, and composition is impossible without it. The taint flags matter less
for pure pattern rules but cost little (~2.8×) and keep output consistent when a
map also feeds taint rules.

---

## 6. Enumeration: how a language actually gets mapped

This is the bulk of the work and the part most likely to be underestimated.

### 6.1 Producing the surface

For Go *(revised, D12)*: `build/surface_go.py` reads `$GOROOT/api/go1*.txt`
— Go's own append-only API-compatibility record — into
`coverage/go-api-surface.txt`: **10,294 symbols in 170 packages** (funcs,
methods, struct fields, interface methods, vars and types; constants excluded),
each with its signature, the version it appeared in and any deprecation. Fields
and vars matter: `config` is mostly fields (`tls.Config.InsecureSkipVerify`) and
many sources are vars (`os.Args`). Equivalents exist per language (Python `pydoc`/`inspect`, Java
`javap` over the JDK modules, TS `.d.ts`).

The surface file is **mechanically produced and checked in**, so the denominator
of the coverage number is reviewable and stable across runs.

### 6.2 Classifying

Walk the surface package by package. For each symbol, decide: does it carry a
role? Most do not — the great majority of any stdlib is data structures,
formatting and arithmetic. The output of a package pass is either map entries or
an explicit exclusion.

**The exclusion record is as important as the entries.** *(revised, D12)*
`coverage.json` marks each **symbol** as below and rolls that up per package.
The first draft used `(package, role)` cells, which read "mapped" after a single
entry while the rest of the package was unopened:

- `mapped` — entries exist
- `excluded` — reviewed, with a recorded reason
- `unreviewed` — nobody has looked

Collapsing `excluded` into `unreviewed` produces a vanity coverage number.
"`net/rpc` was reviewed and has no sinks" and "nobody opened `net/rpc`" are
completely different states and must not be conflated.

### 6.3 Ordering within a language

Work highest-yield packages first, so the map is useful before it is complete:

1. `net/http`, `os`, `os/exec`, `io`, `path/filepath` — the constructs that
   appear in nearly every program.
2. `database/sql`, `encoding/*`, `crypto/*`, `html/template`, `text/template`.
3. The long tail.

A map covering (1) alone already supports `source ∩ sink`.

### 6.4 Beyond the stdlib

The stdlib is the spine, not the whole body. Dominant third-party packages
(`gorilla/mux`, `gin`, `gorm`, `sqlx` for Go) carry real sources and sinks.
These go in `maps/go-ext-<pkg>.yaml`, kept separate so stdlib coverage remains
a clean, defensible number and ecosystem coverage is tracked independently.

---

## 7. Hard cases

Recorded here so they are decided once rather than re-litigated per language.

| Case | Decision |
|---|---|
| **Methods vs functions** | *(revised)* Derived from the surface symbol's kind; no `receiver:` field. The generator emits the shape per kind (ENGINE-NOTES §9). |
| **Overloads** | One entry per arity where argument positions differ; otherwise one entry with a note. |
| **Variadic** | *(revised)* The surface signature records it; `args` indexes parameters as declared. `variadic_from` was dropped. |
| **Interfaces** | Map the *interface* method, not each implementation (classification `interface-at-interface`). *(revised)* Matched with a typed metavariable at the interface type, not by bare name — `$X.Write(...)` would catch every Write. Concrete types with an extra effect (`*os.File.Write`) get their own entry. |
| **Generics** | Match on the erased form. Typed metavariables help in Java; Python type annotations are **not** inferred (measured). |
| **Aliased imports** | Opengrep resolves these; `tests/go/poi-sink.go` confirms it. *(added)* Packages sharing a qualifier (`crypto/rand`, `math/rand`) cannot be told apart by name — guarded by `pattern-not-inside: import "<sibling>"`, which misses files importing both. |
| **Deprecated APIs** | Keep them. Old code is exactly the code worth mapping. Record `since`/`deprecated` as metadata. |
| **Constructs that are not calls** | *(revised)* Literals, field writes, field reads, var references, conversions and signatures are all generated from the symbol's kind — not tricky. Struct tags and decorators are not surface symbols. |
| **Role conditional on an argument's type** | *(added)* `fmt.Fprintf` is an html-render sink only into an `http.ResponseWriter`. `tricky: true` + `match:` override + hand-written fixture. |
| **A constructor that changes meaning** | *(added)* An `*http.Request` from `http.NewRequest` is outbound; inbound-request entries use `via: [typed]` (D17). |
| **Same API, different role by argument** | Use the `roles:` list with per-role `args` — see `os.ReadFile` in §3.2. |

---

## 8. Testing

*(revised)* Four layers plus a floor, because hand-writing a fixture per entry
does not scale to thousands and a fixture cannot tell you what real code does.

### 8.1 Generated fixtures (whole map)

`build/generate.py` emits, for each (entry, role), a **positive** per generated
shape (typed receiver, package var, constructor scope, …) and a **decoy** — the
same member name on a look-alike local type. They are written in the same pass
as the rules because only the generator knows which rules should fire on which
line (overlapping entries annotate each other). Mutation-tested: replacing a
typed receiver with an untyped one fails on the decoy; pointing a rule at the
wrong package fails on the positive.

This is partly tautological — the same data produced both rule and fixture —
but it catches the failures that actually occur in practice:

- a pattern that does not parse
- a pattern that does not match its own construct
- a pattern that over-matches a lookalike

Those three account for essentially all generator bugs.

### 8.2 Hand-written fixtures (`tricky: true`, and engine behaviour)

`tests/<lang>/poi-<role>.<ext>`. Required for every `tricky` entry — the
generator refuses to run without one — and used to pin engine behaviour the
synthesized fixtures cannot show (aliases, shadowing, packages sharing a
qualifier). Known misses are recorded with `// todoruleid:`. Small set, high
value. Uses Opengrep's own
harness, verified working:

```sh
opengrep scan --test --config rules/go/poi-sink.yaml tests/go/sink.go
```

with `# ruleid: <id>` before an expected match and `# ok: <id>` before an
expected non-match.

### 8.3 Corpus regression (real code)

Per-rule hit counts against the repos pinned in `corpus.yaml`, compared against
`BASELINES.md`. A count falling to zero means a rule broke; a count exploding
means it over-matches. This is the only layer that catches real-world drift, and
it is cheap — caddy scans in seconds.

### 8.4 Measured recall *(added, D15)*

For Go, `tools/oracle/go` type-checks a corpus with `go/types` and lists every
stdlib use resolved exactly — including what patterns cannot see.
`tools/recall.py` compares per entry: recall, over-match, and each miss by file
and line. Caddy, seed map: **89.7% recall, 98.2% precision**.

As an independent floor, `tools/gosec_recall.py` counts coverage of lines
maintainers marked `//nolint:gosec` — security-relevant lines a human reviewed.
Caddy: 34 of 43, and 34 of the 35 that are API constructs at all.

### 8.5 The precision-validation pattern

For any rule claimed to be precise, the validation is a pair:

- silent on the real corpus (true negative), **and**
- loud on a planted positive inserted into that same corpus.

`seed/cmdi-from-request.yaml` demonstrates it: 0 findings on real caddy,
1 finding on caddy plus a planted `zz_probe.go`. Either half alone proves
nothing.

---

## 9. Definition of done, per language

A language map is complete when:

1. `coverage/<lang>-api-surface.txt` exists and is mechanically reproducible.
2. Every symbol in it is `mapped` or `excluded` — **zero `unreviewed`**.
3. Every `excluded` carries a reason.
4. Generated fixtures pass for every entry.
5. Hand-written fixtures pass for every `tricky: true` entry.
6. Corpus regression hit counts are recorded in `BASELINES.md`.
7. `source ∩ sink` over a corpus in that language returns a non-empty,
   manually-spot-checked result.
8. *(added)* Recall is measured against an oracle where one exists (Go:
   `tools/recall.py`) and every miss is either explained or turned into a
   shape.

Criterion 7 is the end-to-end proof that the map is not merely complete but
*useful*.

---

## 10. Failure handling

*(revised)* "The build" is `make check` (D13).

- Schema violation fails the build.
- Generated output that differs from a fresh regeneration fails the build.
- A `tricky` entry without a hand-written fixture fails the build.
- A generated rule Opengrep rejects fails the build, naming the offending entry.
- A generated fixture that does not match its own rule fails the build.
- Corpus regression drift is a warning that requires acknowledgement, not an
  automatic failure — real code changes too.
- Moving `engine.yaml` requires a passing regression run first. This guard
  exists because upstream behaviour has been observed to change silently: a
  duplicate bare class name in an **unscanned** sibling directory flipped a
  finding from 1 to 0, reproducibly (`ENGINE-NOTES.md` §5.1).

---

## 11. Roadmap

| Phase | Deliverable | Rationale |
|---|---|---|
| **1** Foundation ✅ | Repo, `schema/roles.yaml`, `map.schema.json`, pinned engine, `make check` | Data model precedes rules |
| **2** Pipeline ✅ | `generate.py` (rules + fixtures), four test layers, proven on a 63-entry Go seed map | A broken generator discovered at entry 800 is expensive |
| **3** Coverage instrumentation ✅ Go | API-surface enumeration + `coverage.json` reporting | "Exhaustive" needs a meter *before* the first exhaustive pass |
| **4** Go map ✅ | Exhaustive `maps/go.yaml`: 10,303 symbols, 0 unreviewed, 1,135 rules; recall 94.1% / 99.6% | First real language |
| **5** Python map | Exhaustive `maps/python.yaml` | Largest corpus rule base to cross-check against (375 rules) |
| **6** Java map | Exhaustive `maps/java.yaml` | Only language where interface dispatch resolves; typed metavariables work |
| **7** JS/TS map | `maps/javascript.yaml`, `maps/typescript.yaml` | Shared surface; TS adds typed entries |

**Go first:** smallest stdlib of the candidates, so exhaustiveness is actually
reachable; caddy is already validated as a corpus with known hit counts;
first-class Opengrep support; and six working POI rules exist in `seed/` to seed
the map from.

Phases 4 onward share one shape — enumerate, classify, generate, test, report —
which suits repeated phase execution and eventual automation.

Phases 5–7 are each large and are expected to decompose into sub-phases by
package group (`net/*`, `os/*`, `crypto/*`) during planning. That split is
deliberately deferred: it should be discovered per language rather than guessed
now.

---

## 12. Open questions

Recorded rather than resolved, because each is better answered with an
implementation in hand:

1. ~~**Rule granularity.**~~ *Answered:* one rule per (entry, role); 4,853
   rules scan caddy in 10.7s (D11, ENGINE-NOTES §10).
2. **Third-party map scope.** How many ecosystem packages per language before
   the maintenance cost exceeds the value? Start with the top 5 by usage and
   reassess.
3. **Cross-language facet drift.** Will `escape-html` mean the same thing in
   Go's `html/template` and JS's DOM APIs? Probably not exactly. Decide whether
   facets need per-language notes or genuine subdivision.
4. ~~**Do typed metavariables work in Go?**~~ *Answered (ENGINE-NOTES §9):*
   yes where the type is written in the code (params, `var`, `&T{}`); not for
   stdlib return values, struct fields or type assertions. Constructor-scoped
   and package-var shapes recover most of the rest; the oracle measures the
   remainder (~10% of sites on caddy). No `receiver_type` field was needed.
   Original question, kept for the record: `ENGINE-NOTES.md` confirms them for
   Java and records that Python annotations are *not* inferred. Go is untested.
   This matters because interface methods matched by name over-match badly —
   `$X.Write(...)` catches every `Write` call, and the seed does exactly this
   with `$C.Do` and `$X.Sign`. Recall-first tolerates noise only until it
   degrades the intersections, which are the product. Test before the schema
   commits to name-only matching; if typed metavariables fail, entries need a
   `receiver_type` the generator can use to narrow the pattern, which changes
   §3.1. **Do this in Phase 1.**
5. **Version skew.** `since:` is recorded but unused. Do we eventually need to
   emit version-conditional rules, or is matching deprecated APIs always
   correct? Current assumption: always match.

---

## 13. Out of scope

- Deciding whether a point of interest is a real defect.
- Any coupling to a specific downstream consumer.
- Modifying the Opengrep engine.
- Re-deriving the engine measurements. They are in `ENGINE-NOTES.md`; treat
  them as established unless the pin moves.
