# Decision record

Decisions taken during design, with the alternatives that were rejected and
why. Recorded so they are not silently re-litigated, and so a later session can
tell a deliberate choice from an accident.

---

## D1 — Separate repository, engine as a pinned dependency

**Decision.** `opensemantic-maps` is its own repo. The Opengrep checkout
lives outside it at `../opengrep`, pinned by commit in `engine.yaml`, and is
never edited from here.

**Alternatives rejected:**

- *Keep the work inside the Opengrep fork, committed.* Every upstream pull
  becomes a merge involving our files, inside a tree with 39 submodules.
- *Keep it inside the fork, gitignored.* This was the actual state during
  exploration and is the real hazard: all tooling and rules were invisible to
  git, one `git clean -xfd` — a routine thing to run in a build tree — from
  being lost.
- *Nested git repo inside a gitignored subdirectory.* Works technically, but
  tooling that walks up to find a repo root gets confused and it is easy to
  commit to the wrong repo.
- *Monorepo alongside a consumer.* Pre-commits to a coupling that is explicitly
  out of scope, and drags unrelated CI over YAML changes.

**Rationale.** The lifecycles genuinely differ: maps change constantly as
enumeration proceeds; the engine changes only when the pin moves. The cost —
path references — is handled by `engine.yaml` and `$OPENGREP_BIN`.

---

## D2 — Generate rules from data; never hand-author them

**Decision.** `maps/<lang>.yaml` is the artifact. `rules/` is a build output
carrying a `# GENERATED` header, and CI fails if it is dirty after a
regenerate.

**Alternative rejected:** hand-write Semgrep YAML per construct, the way the
bundled corpus does.

**Rationale.** Three things only the data form gives you: completeness becomes
measurable against an enumerated API surface; one entry feeds several rule
shapes without the same API string being typed into three files and drifting;
and bulk reclassification is a data edit rather than hundreds of YAML
surgeries. The cost is one indirection — you debug a generator, not only a
rule — which is acceptable at thousands of entries per language.

---

## D3 — The role/facet vocabulary is closed

**Decision.** Eight roles, a fixed facet set per role, enforced by JSON Schema
so a typo fails the build.

**Alternative rejected:** free-form tags.

**Rationale.** The entire value is composition, and composition requires a
fixed set — `"user-input"`, `"userInput"`, `"untrusted"` and `"http-param"` all
mean the same thing and none of them intersect. Closed also makes coverage
meaningful: "is `net/http` done?" is answerable only if the set of things it
could be done *with respect to* is finite.

**Extension rule.** A new facet needs at least two languages exhibiting it.
`role` stays at eight; new domains are absorbed as facets.

---

## D4 — Recall over precision; do not curate

**Decision.** Generated rules are `severity: INFO`, high recall, unfiltered.
Rule-declared `confidence`/`likelihood`/`impact` are carried through as
**priors in the record**, never used to drop points.

**Alternative rejected:** filter to HIGH/MEDIUM confidence, as a scanner would.

**Rationale.** These are not findings, they are places to look. Filtering them
defeats the purpose. The measurement that makes this concrete: curating caddy's
Go corpus to confidence ≥ MEDIUM cut 78 findings to 25 — the right move for
direct scanning, and exactly wrong for a map.

**Consequence.** `tools/curate.sh`, written during exploration, was **removed**.
It filtered corpus rules by confidence. Keeping it in `tools/` would have been
an invitation to use it, which would silently undermine the design. The measured
effect of curation is preserved in `BASELINES.md` as data, not as a recommended
workflow.

---

## D5 — Corpora by reference, not vendored

**Decision.** `corpus.yaml` pins repo + commit; `tools/fetch-corpus.sh`
materialises them into a gitignored `corpus/`.

**Alternative rejected:** vendor the corpora (115 MB of upstream clones lived in
the exploration tree).

**Rationale.** Regression numbers must be reproducible on any machine. Vendored
clones pinned only in someone's local checkout are not.

---

## D6 — Build nothing that depends on the taint engine

**Decision.** Map entries are pattern-based. Taint rules may exist, but the
project's correctness never rests on taint reachability.

**Rationale.** Measured, in `ENGINE-NOTES.md`: default mode resolves 3 of 14
propagation mechanisms; interface dispatch resolves in Java but not Go;
function values moving through data drop call-graph edges **silently**;
termination is by explicit cutoff rather than lattice convergence. Meanwhile the
pattern engine is fast, covers 64 languages, and its features all verified
working.

If a future proposal leans on taint reachability for correctness, it is fighting
the measurements and needs to re-read `ENGINE-NOTES.md` first.

---

## D7 — Go first

**Decision.** Phase 4 maps Go. Python, Java, JS/TS follow.

**Rationale.** Smallest stdlib of the candidates, so exhaustiveness is actually
reachable; caddy is already validated as a corpus with recorded hit counts;
first-class Opengrep support; and six working POI rules already exist in `seed/`
to seed the map from.

---

## D8 — `excluded` and `unreviewed` are different states

**Decision.** `coverage.json` records each `(package, role)` cell as `mapped`,
`excluded` (with a reason), or `unreviewed`.

**Alternative rejected:** a single percentage.

**Rationale.** "`net/rpc` was reviewed and has no sinks" and "nobody opened
`net/rpc`" are completely different facts. Collapsing them produces a coverage
number that cannot be trusted, which defeats the one property — measurable
completeness — that justifies the whole data-driven architecture (D2).

---

## D9 — `seed/` is reference, not authority

**Decision.** `seed/` holds the rules written during exploration
(`go-poi-inventory.yaml`, `cmdi-from-request.yaml` + fixture). They are working
examples and the source of the `BASELINES.md` numbers.

They are **not** part of the build. Once `maps/go.yaml` exists and
`build/generate.py` produces `rules/go/`, the seed rules are superseded and
should be deleted — their content having been absorbed into the map.

Until then they serve two purposes: a worked example of the rule shape the
generator should emit, and a live regression baseline (230 points on caddy, 4
source∩sink functions).

---

## D10 — GSD is the execution vehicle *(superseded by D23)*

**Decision.** Work proceeds through GSD (`/gsd-new-project`,
`/gsd-plan-phase`, `/gsd-execute-phase`), with `docs/specs/` as the input to
`.planning/` rather than re-deriving requirements.

**Rationale.** The roadmap (design §11) is deliberately shaped for it: phases 4
onward share one identical motion — enumerate, classify, generate, test, report
coverage. Repeated identical phases are exactly what a phase-driven workflow is
for, and make eventual automation plausible.

**Status.** `.planning/` does not exist yet. These commands are user-triggered;
an agent cannot invoke them. Phases 1–2 and the Go part of Phase 3 were built
directly (2026-09-22) to settle the schema before planning; GSD starts from
there.


---

## D11 — One rule per (entry, role); the api goes in the rule id

**Decision.** `build/generate.py` emits one rule per (map entry, role), with id
`poi-<lang>-<role>-<facet>--<api-slug>` and `role`/`facet`/`api` in metadata.
Rules are still grouped into one file per role.

**Alternative rejected:** one rule per facet with a `pattern-either` of every
API (design §5.1 as first written). Opengrep metadata is per rule, so a
`pattern-either` cannot say *which* branch matched — the claim that "the
specific api still travels in metadata" was false, and it broke composition.
Also rejected: deriving the api from matched text in `feed.py` (semantics in
the wrong layer) and one rule per (facet, package) (still loses the api).

**Cost, measured:** none that matters. 4,853 rules scan caddy in 10.7s
(ENGINE-NOTES §10). The id carries the api so a point stays self-describing even
if a consumer drops metadata.

---

## D12 — Completeness is decided per symbol; the surface is Go's own API record

**Decision.** Every symbol in `coverage/<lang>-api-surface.txt` is `mapped`,
`excluded` (with a reason) or `unreviewed`. Per-(package, role) numbers are a
rollup of that. For Go the surface is generated from `$GOROOT/api/go1*.txt`.

**Alternatives rejected:**

- *Per-(package, role) cells as the unit* (design §6.2 as first written). A
  `net/http` × sink cell becomes "mapped" with one entry while 180 symbols in
  the package are unopened — a vanity number of exactly the kind D8 forbids.
- *Walking `go doc` / parsing stdlib source.* The api files are maintained by
  the Go team, append-only per release, and include struct fields, vars and
  the version each symbol appeared in. Constants are excluded (128k of 156k
  lines, mostly syscall numbers; a constant's choice is reached through the
  field it is assigned to).

**Supplement.** Package `unsafe` is implemented by the compiler and absent from
the api files; `build/surface_go.py` adds its nine symbols by hand (found when
the bundled `use-of-unsafe-block` rule flagged five caddy lines the map could
not reach).

**Consequence.** Glob exclusions (`math.*`) carry `as_of: go1.N` and do not cover
symbols added later, so a Go bump surfaces new symbols as `unreviewed` instead
of silently excluding them.

---

## D13 — "CI" means `make check`

**Decision.** `make check` = validate maps → generated output current →
coverage current → rule tests. It needs no network and no corpus. A hosted CI,
once the repo has a remote, runs exactly that target. `make regress` is the
corpus layer, run by hand or on a schedule.

**Detail.** The staleness check regenerates into a temp tree and diffs, rather
than `git diff --exit-code rules/`: it gives the right answer on an uncommitted
tree and catches hand edits and forgotten regenerations alike.

---

## D14 — Classification rules live next to the vocabulary

**Decision.** `schema/roles.yaml` carries, besides the closed vocabulary, a short
list of classification rules: `effect-not-constructor`, `position-matters`,
`response-is-network`, `crypto-vs-config`, `interface-at-interface`,
`exclude-with-reason`. `crypto/tls-config` was dropped: `crypto` is an operation
on key material, `config` a setting; `tls.Config{…}` is `config/tls`.

**Why.** The caddy proof of concept was undone by exactly two mislabels a closed
vocabulary alone permits: a constructor (`http.NewRequest`) labelled as the
effect, and a response body labelled as inbound request data (BASELINES). A
vocabulary says what labels exist; these rules say how to choose between them.

---

## D15 — Recall is measured, two independent ways

**Decision.** Test layers are now four:

1. synthesized fixtures (generated with the rules),
2. hand-written fixtures (engine behaviour, `tricky` entries),
3. corpus regression, and
4. **measured recall**: `tools/oracle/go` type-checks a corpus with `go/types`
   and resolves every stdlib use exactly; `tools/recall.py` compares.

Plus an independent floor: `tools/gosec_recall.py` — every `//nolint:gosec` is
a line a security linter flagged and a maintainer reviewed.

**Why.** "Complete" was a claim about the map. The oracle turns it into a
measured property of what the rules find in real code (caddy: 89.7% recall,
98.2% precision), and names every miss. It is Go-specific; other languages
need their own oracle or fall back to the gosec-style floor.

---

## D16 — Composition queries have semantics, not just a group-by

**Decision.** `tools/compose.py` implements the queries with three rules:
a point never intersects itself (same line + same api); only *external*
sources count by default (`http-request`, `cli-arg`, `env`, `ipc`); test files
are excluded. *(Amended in Phase 4 G3: `deserialized` was removed from the
default — two `json.Unmarshal` calls in one function "intersected". A decoded
value is the output of the program's own operation; its input is the source.)* The join key is
`(file, function, function_line)`.

**Why.** Measured on caddy, a naive group-by returned 24 functions, 13 of which
were `os.ReadFile` intersecting itself and most of the rest a sink meeting its
own response. With the rules: 7, of which 4 are maintainer-reviewed security
spots. A bare function name as key also collides (two `ServeHTTP` in one file).

**Scope note.** This is a reference implementation of the queries the design
promises, not a consumer: it reaches no verdict.

---

## D17 — Receiver shapes are selectable per entry (`via`)

**Decision.** Method and field entries generate typed, package-var and
constructor-scoped shapes by default; `via: [typed]` restricts them.

**Why.** Constructor scope recovers values whose type the engine cannot infer —
but a constructor can change what the value *means*. An `*http.Request` from
`http.NewRequest` is one we are sending, so constructor-derived matches labelled
outbound headers as inbound `http-request` sources. Inbound-request entries are
therefore `via: [typed]`.

---

## D18 — Labelling policy fixed during Phase 4

**Decision.** These calls were made while classifying the Go stdlib, surfaced
for review, and left standing. They are precedent for every later language.

1. **Client-controlled but enum-like fields are still sources**
   (`http.Request.Method`). Completeness over tidiness; `--facet` narrows.
2. **Non-confining path functions are sanitizers with a warning note**
   (`filepath.Clean`, `Abs`, `HasPrefix`: "does NOT confine"). Confining ones
   (`IsLocal`, `Localize`, `os.Root`) say so. A consumer that needs only
   confinement filters on the note-free entries.
3. **Metadata reads are excluded** (`os.Stat`, `Lstat`): existence oracles, but
   ubiquitous; the open or read that follows is the sink.
4. **Confined file operations are still sinks** (`os.Root.*`), noted
   "confined — not a traversal sink": the effect is real.
5. **Remainder exclusions** (`<pkg>.*` last in a package) are allowed after
   every symbol was read; notable exclusions get their own reason above it.
   `as_of` keeps new symbols from hiding under them.
6. **General-purpose string APIs are never sanitizers** (`strings.HasPrefix`,
   `ReplaceAll`): labelling ad-hoc checks would let `sink − sanitizer` hide
   real unguarded sinks. Dedicated validators only (`regexp` match, address-class
   checks, `mail.ParseAddress`, `json.Valid`).
7. **Concrete types get entries alongside their interface** when the engine
   cannot see satisfaction (`net.TCPConn.Read` next to `net.Conn.Read`).
8. **Conditional roles use the escape hatch** (`fmt.Fprintf` is html-render
   only into a `ResponseWriter`; `pprof`/`expvar` are an import side effect).

**Rejected:** per-symbol exclusion records for all 9,187 excluded symbols — the
map would be 10k lines of "no role" with the same reason repeated, and
unreviewable.

---

## D19 — Framework maps: pinned module surfaces, one map per module, `via: import`

**Decision.** A third-party module gets `maps/go-ext-<name>.yaml` over a
surface extracted at a pinned version (`coverage/go-ext.yaml`,
`build/surface_gomod`, `make surface-ext`). Each map has its own outputs —
`rules/<stem>/`, `tests/<stem>/`, `coverage/<stem>-coverage.json` — and its
constructor index spans the stdlib too. The oracle resolves module symbols
listed in `$ORACLE_EXT`.

**`via: import` (opt-in).** Framework builders never expose a receiver type:
`api := r.PathPrefix("/api").Subrouter(); api.HandleFunc(...)`. Typed shapes
found 3 of 36 gorilla/mux sites on filebrowser. An import-scoped shape — the
member by name, only in files importing the package — found 36 of 36 at 97.3%
precision. Such entries have no look-alike decoy (a decoy would match by
design); their precision is measured by the oracle instead.

**Why it matters, measured:** with the gorilla/websocket map, filebrowser's
command handler — its CVE site — shows `Conn.ReadMessage` (client input) and
`exec.Command` in one function. The stdlib map alone could not.

---

## D20 — Composition across calls uses the oracle's static call graph

**Decision.** `tools/oracle/go` also prints the program's static call edges
(`#call` lines, keyed by the `func` line feed.py records); `compose.py
source-sink-calls --calls <oracle.tsv> --depth N` reports functions with an
external source whose callees up to N calls away hold a sink.

**Why not the taint engine:** D6 stands — its dispatch and function-value
edges drop silently. `go/types` resolves static calls exactly; interface calls
and function values are not followed, and the query says so. This remains
co-location over calls, a reason to look, not a flow claim. It needs a program
that type-checks (Go only, for now).

**Measured (depth 2):** caddy 18 functions, filebrowser 13 — including
filebrowser's `resourcePatchHandler` reaching `exec.Command` with request-
derived environment through its command-runner hook, which plain co-location
and the bundled rules both missed.

---

## D21 — A per-project overlay closes the recall the engine cannot type

**Problem, measured.** The engine types a receiver only where its type is
written in the same file (ENGINE-NOTES §9). On caddy 142 of 2,398 oracle sites
were missed: 103 plain variables holding a project function's result
(`tlsConfig := cm.TLSConfig()`) or a package var declared elsewhere, 24 field
chains (`r.TLS.VerifiedChains`), 15 struct fields. No map can know a program's
own functions and structs.

**Decision.** `tools/oracle/go` also prints `#fact kind scope name owners`: in
a package directory (or, failing that, one file), the NAME of a variable,
field or single-result method whose every use reaches the same std/framework
owner types — directly or through embedding. `build/overlay.py` turns the
facts into rules for that target only: for each map entry on an owner, one rule
per package, `paths:`-scoped to its directory, matching `$N.M`, `$X.$F.M` or
`$X.$M(...).M` with the names folded into a `metavariable-regex`. It carries the
map rule's labels plus `overlay: true`; feed.py drops an overlay point a map
rule already made. The overlay is a derived artefact of a target — never
committed, regenerated by `make regress`.

**What keeps it precise.** Facts are the INTERSECTION of the owner sets of all
uses: a name used once as a rune, or as a package alias (`nurl`), gets none.
The map's `via` binds it too: entries restricted to `typed` (Request's source
fields, D17) get no identifier facts — the oracle knows `req` is a
`*http.Request`, not that it is the INBOUND one (memos' webhook sender).

**Measured, map alone → with overlay (precision):** caddy 93.9% → 97.6% (100%),
filebrowser 99.6% → 100% (100%), gotify 89.3% → 100% (98.5%), memos 73.7% →
97.5% (100%), shiori 82.6% → 99.5% (100%); sqlx on shiori 49% → 100%.

**The cost.** Recall with the overlay is no longer independent of the oracle
(the facts come from it); the map-only number stays the map's own measurement
and is reported beside it. It needs a program that type-checks.

**Rejected:** emitting the oracle's sites as points directly — exact, but it
would turn the pattern map into a Go-only type checker's output and measure
the oracle against itself.

---

## D22 — Framework maps, second round, and name-matching discipline

gin v1.12.0, echo v5.3.1 (+ middleware), grpc v1.83.1 (+ metadata,
credentials, insecure, peer), gorm v1.31.2, sqlx v1.4.0, httprouter v1.3.0 —
2,058 symbols, all reviewed, over three new pinned corpora: gotify (gin, gorm),
memos (echo, grpc), shiori (sqlx, httprouter).

Labelling choices that later maps inherit:

- A request decoded INTO an argument (`c.ShouldBindJSON(&v)`, `c.Bind(&v)`,
  `stream.RecvMsg(&m)`) is `source/http-request` on that argument.
- A gRPC request is HTTP/2: inbound messages and metadata are
  `source/http-request` (no new facet); client-side receives are
  `source/network` (response-is-network).
- A framework's handler function type (`gin.HandlerFunc`, `echo.HandlerFunc`,
  `httprouter.Handle`) is `entrypoint`, matched as a signature; the oracle
  compares PARAMETERS only, as the pattern does.
- Middleware registration (`Use`, interceptors) is excluded, as chi's was; the
  middleware's own calls (BasicAuth, CSRF, KeyAuth, RateLimiter) are the guards.
- ORM string arguments are SQL (`db.Where("name = " + x)`); struct writes bind.

Name matching (`via: import`) needed three rules, all found by fixtures or the
oracle:

1. **One name shape per group.** Entries with the same member and label
   (Echo.GET, Group.GET, IRoutes.GET) would each match every `.GET(`. Only the
   group's first api keeps the name shape; recall counts a point of any member
   for a site of any other (`common.name_groups`).
2. **Not a package, not another owner.** The name shape excludes the module's
   package qualifiers (`middleware.Static(...)`) and receivers TYPED as another
   owner of the member (`(*echo.Context).FileFS` serves, `Echo.FileFS` routes).
3. **Not a generic name.** `Add`/`Match` stay typed-only: `w.Header().Add(...)`
   matched echo's `Echo.Add` by name.

**Measured (map alone):** gin 100%/100%, gorm 100%/100% (gotify); echo
97.3%/97.7%, grpc 100%/100% (memos); httprouter 100%/100%, sqlx 49%/100% →
100% with the overlay (shiori). Every rule also requires its own import
(ENGINE-NOTES §9: zerolog's `log`).

---

## D23 — Software Factory, not GSD, runs the phases (supersedes D10)

**Decision.** Phase 5 onward runs through Software Factory (four approval
gates — Product, Architecture, Program Design, Vertical Slices — with
fresh-context reviewers and SMTC code intelligence), installed project-locally
under `.claude/` (gitignored). Plans live in `docs/plans/<slug>/`.

**Why over GSD.** GSD was never used: Phase 4 and the framework maps ran as a
per-group loop. The Factory's rules match this project's: evidence over intent,
"incomplete analysis is never a clean pass", a direct witness per slice, and
reviews by agents that do not share the author's beliefs — the failure this
project keeps meeting (the SSRF proof repeated through five documents).

**Adaptations.**
- Classification is data, not TDD: a package group is a slice whose witness
  is `coverage.py` showing it 0-unreviewed, `make check`, and a `make regress`
  recall floor.
- Decisions stay in this file: a Factory ADR candidate becomes a D-entry here,
  not a file under `docs/adr/`.
- Corpus, oracle and scan output are build/test state, read natively.
- Small follow-ups (one more Go framework map) skip the gates, as the
  Factory's own threshold allows.

---

## D24 — The Python map

Phase 5, run under D23; C-rows are in `docs/plans/python-map/`. Bar: every
stdlib item of Python 3.14 plus the 26 modules removed in 3.12–3.13 mapped or
excluded, and recall ≥ 90% on EACH of two pinned projects against an exact,
independent ground truth (`01-product.md` C2, C9). The surface as built also holds
`binhex` (removed in 3.11) and the private `_msi`, so it marks 28 modules
`removed=`; all are classified.

**Surface.** Python has no `$GOROOT/api` (D12): the surface is the typeshed in
mypy 2.3.1, pinned by version, hashes and a stub digest (C7, C17). One item per
object reachable from a public module, under its public name, other spellings
kept as `aliases=` (C18, C43); the union of linux, win32 and darwin (C24) plus
the removed modules (C25). Private classes reachable from a public item are
items (Q17: 164 classes, 730 members; `evidence/slice-4.md`); dunders are not,
and their sites are counted apart. Completeness stays per symbol.

**Oracle.** mypy replaces go/types: in-process `mypy.build.build()` with its
own `Options` (a corpus config can name plugins), no dependency installs, one
run per platform, merged (C3, C13, C14, C32). Unscorable sites are counted
beside TOTAL, never as misses (`any`, `unchecked`, `removed-module`, `dunder`,
…); `not-in-surface` fails the run (C19, C36). The phantom `"".join`/`.format`
sites mypy synthesises for f-strings (pip 876, borg 1,136) are dropped (C61,
`evidence/slice-6.md`).

**Shapes** (ENGINE-NOTES §9a). A module-level item is its qualified pattern. A
member's `via` defaults to `[ctor, typed]`: constructor local, `with … as`,
chained call; `metavariable-type` on annotations (C33, C44). The name + import
guard `import` shape is opt-in, kept only at ≥ 90% precision wherever it makes
≥ 10 points, else reduced with the recall lost reported (C48). Variables and
aliases are bare `M.N`, WRITE-role attributes bare `$X.m` (C69, C70); scans
pass `--timeout 0` (C72). A subclass receives `T.m` only if its
declaration-order MRO resolves `m` to `T` (C75); a method constructor never
matches inside its own assignment (C76).

**Classification.** First, blind to receiver forms and figures, every id pip
and borg use: 1,092 ids, 242 mapped, 850 excluded (entry-set-1, C64,
`evidence/slice-7.md`). C64 excludes `builtins` value manipulation (Go's
`strings`/`bytes` precedent) except a fixed list with a Go analogue
(`str.format` like `fmt.Sprintf`, `int`/`float` like `strconv`). Then eight
topic slices (13, 15–21), classified by parallel subagents citing a `go.yaml`
line per decision; each fragment was checked mechanically (every id once,
valid labels, no `via`, no globs) and merged unchanged. No slice re-decides
an earlier one; a change needs a new C-row (C67).

**Corpora.** pip `892d13b3` (`src/pip/` minus `_vendor/`) and borg `0dd454d7`
(`src/borg/` minus tests), full SHA, verified clean per run (C6, C15, C56).

**Measured** (`docs/BASELINES.md`): 0 of 22,396 unreviewed; pip 92.3% recall /
93.2% precision, borg 93.4% / 91.3%. Feasibility said STOP on the worst-case
entry set (69.7% / 69.2%, `evidence/slice-5.md`), then GO after the f-string
fix and entry-set-1 (92.8% / 93.7%, `evidence/slice-8.md`, C60).

**Rejected.** Rule chunking against the 5 s rule timeout (every chunk needs a
fixture line; `--timeout 0` gave the same 2,230 borg points in 51.27 s vs
50.18 s) and `metavariable-pattern` collapsing (over-matches) (C72,
`evidence/probe-5.md`). Anchoring method constructors to a typed receiver:
loses 26 true sites, pip 92.3% → 90.6% (C76, `evidence/probe-6.md`). mypy's
`--export-ref-info` CLI route (C13); pyright (no per-expression names) and
pytype (stops at 3.12) (`evidence/research-2.md`). The overlay and `#call`
edges for Python: the bar is the map's own recall (C11). No shape uses taint
(D6).

**Amended 2026-09-29: the surface spans 3.10–3.15 and admits private
module-level names** (`python-surface-gaps`; C-rows, per-slice evidence and the
cross-check in `docs/plans/python-surface-gaps/`). The bundled-rule
cross-check (`docs/BASELINES.md`, 2026-09-27) found stdlib names the rules match
that the surface could not hold: members removed from live modules
(`ssl.wrap_socket`, `urllib.request.URLopener`) and private functions with a
public role (`ssl._create_unverified_context`). This amendment supersedes the
**Surface** paragraph's "3.14 plus the removed modules".
- **Version union (C5, C7, C10, C18, C20).**
  - The builder runs 18 builds: 3.10–3.15 on linux, win32 and darwin. It
    merges them into one surface, and each item carries `added=`/`removed=`.
  - This replaces the removed-module pass. Every removed module is live in
    some version from 3.10 on.
  - An id present at 3.14 keeps its 3.14 details (kind, `bases=`, `returns=`,
    `type=`, `deprecated`). Any other id takes the details of the newest
    version that has it.
  - Spellings are merged across every build.
  - An id that moved between versions is folded into one item. The builds
    alone decide the direction. Two survivors, a chain or a tie stop the build
    (`MergeError`).
  - The oracle still type-checks at 3.14 only (C6). So recall on pip and borg
    is measured as before, and names that exist only before 3.14 or only in
    3.15 are checked by fixtures.
- **C14 admission.** A private (`_x`, not dunder) function or variable is an
  item when it is defined in a public module, or imported into one whatever
  `module_public` says. Two examples are `ssl._create_unverified_context` and
  `asyncio._enter_task` (from `_asyncio`).
  - It is recognised by node type, never by the name's shape, so
    `TypeVar`-style placeholders stay out.
  - An imported name that re-exports an existing item becomes that item's
    alias (`posix._exit` → `os._exit`).
  - A public item's private-module spelling becomes an alias (C8:
    `_pickle.load` on `pickle.load`).
  - Private modules themselves stay outside: `_thread.start_new_thread(...)`
    is still not labelled.
- **Committed ids stay (C9, C12).** `make surface-python` passes the
  committed surface to `build/surface_python.py --keep`. The build exits 1 and
  names the id if any committed id would stop being an item. `KEEP_EXEMPT` is
  empty.
  - T50a checks that all 22,396 earlier ids keep their 3.14 details.
  - A one-off superset check (`evidence/rule-superset.py`) showed that the
    existing rules lost no receiver, constructor, typed holder or fixture line.
    The one exception is C11's accepted narrowing, where
    `importlib.resources.simple.ResourceContainer` leaves
    `Traversable.joinpath`'s rule; the override
    `ResourceContainer.joinpath` is mapped with the same label.
- **Rejected.**
  - A union of per-version details: it would have added values to about 60–120
    committed ids.
  - Newest-version details: they would have dropped values from about 5 ids
    (C10, `evidence/red-team-1.md` F2).
  - Folding moved ids in the direction `--keep` gives: it folded one way only
    (C18, `evidence/red-team-2.md` F1).
- **Measured** (`docs/BASELINES.md`, "Python surface: 3.10–3.15 union").
  - 23,134 symbols: 2,266 mapped, 20,868 excluded, 0 unreviewed, compiled into
    2,511 rules.
  - The cross-check's in-scope names missing from the surface went 8 → 0.
  - pip 92.3% / 93.2% and borg 93.4% / 91.3%, unchanged, as are the 18 and 34
    `source-sink` functions.
  - The limits accepted with it (unlinked duplicates, C8's scope, lineage
    ranges) are in `CLAUDE.md` Known limits.

---

## D25 — The Java map

Phase 6, run under D23; C-rows are in `docs/plans/java-map/` (Gates 1–3 in
`01-product.md` to `03-program-design.md`, Gate 4 and every later answer in
`04-slices.md`). Bar (C7): every surface name decided, 0 unreviewed; map-alone
recall ≥ 90% on EACH of two pinned projects against a type-checking oracle,
reported beside a lint-suppression floor; every `source-sink` function read by
hand; and 0 in-scope JDK names that the bundled Opengrep Java rules match and
the map cannot classify.

**Surface.** The JDK only; framework maps (Servlet, Spring, Jakarta EE) come
later (C1). The modules are `java.se` plus every JDK module that exports a
package unqualified in some release 9–27, minus six tool modules (C2, C3). The
releases are 8–27, every release Temurin and Corretto still update on
2026-09-29 plus the newest GA (C4). The surface is their union, read from the
pinned Homebrew OpenJDK 27's `ct.sym` by `javac --release N` for each N in
`JavaMap.java`'s surface mode, and merged by `build/surface_java.py` (C10, C34).
- A name present in any release is an item, with `added=`/`removed=` (C10, C31).
- One name per method: overloads are collapsed and decided once (C5).
- The id is the declaring type as javac resolves it (C12). A member reached
  through a non-public JDK class is listed under the public type it is
  inherited through, marked `inherited` (C13).
- Nested types are spelled canonically (`java.util.Map.Entry`), and the package
  boundary comes from the surface's `# package` lines (C14).
- Enum constants and preview APIs are items (C30, C33). Compile-time constants
  are not (C6).
- The header carries a JDK fingerprint (vendor, runtime, SHA-256 of `ct.sym`
  and `lib/modules`). `make surface-java`, the oracle and `recall.py` refuse
  any other JDK (C20, C42).

**Oracle.** `JavaMap.java oracle`, a `JavacTask` that parses and analyses the
corpus at release 27 and writes no class files (C9, C15). It runs with one
fixed javac option list that loads no corpus code (`-proc:none`, empty
processor and source paths, `-implicit:none`, `-Xmaxerrs 2147483647`; C16,
C62). An element is a JDK element by where its class file was read, never by
name prefix (C17). The classpath is built only from a reviewed lock per corpus
(C18, C19, C35, C43, C46). The lock is made once per pin inside a disposable
podman container and checked against the host's SHA-1; the oracle runs with an
allowlisted environment (C41) under `tools/limit.py` (C21, C48). Unscorable
sites are counted beside TOTAL (`unicode-escape`, `error-file`, `unresolved`,
…), and an error file fails the run.

**Floor.** Each `@SuppressFBWarnings` whose key is a find-sec-bugs security
pattern (`tools/oracle/java/fsb-security-keys.txt`, 144 keys) is a floor site.
It is covered when a point starts inside the declaration it annotates (C11,
C36, C45, C51). `NOSONAR` names no rule and was rejected.

**Shapes** (ENGINE-NOTES §9b). Feasibility was measured before the generator.
Per-site rules were generated from the surface for every id, and a form's
credit counted only where ≥ 80% of its results landed on a site of its id. The
admitted ceilings without annotation uses were remoting 95.55% and Stapler
92.91%: GO (C25, C54, C64, C65; `evidence/slice-4.md`).
- A receiver type's subtype closure stops at a type that declares the member.
- Name-only forms on `Object`'s methods are emitted only for the final ones
  (`getClass`, `notify`, `notifyAll`, `wait`); on the non-final ones they
  would land on overrides.
- A `java.lang` type is also matched by its simple name.
- A `static-mixed` name gets both the static and the typed forms (C66).
- A field and a method sharing a name share one row, and get both forms (C68).

**Typed-only rule** (`evidence/slice-8.md` calls 32–33, D22 rule 3). An
instance entry's producer-chain forms match by the producer's name only. So:
- every path sanitizer, and every entry whose chain could swap labels on one call
  (the file, socket and datagram channel entries), is `via: [typed]`;
- a sink or source keeps its chains, since a wrong sink or source point can
  only create a co-location, never hide one.

Later slices applied the same line (569 typed-only entries; see Measured).

**Fixture split** (C78, `evidence/slice-7.md`). Rule-test time grows with
fixture lines times rule-file lines. `generate.py` therefore caps each Java
fixture file at `FIXTURE_BUDGET // rule-file lines` entries. The budget was
40,000,000, then 20,000,000 after the slowest file reached 202.77 s (C92).
Every fixture file is still tested against its whole role, so a clash between
entries still fails `make check`.

**Shadowing guards.** These are fixed in the generator as C75 fixes, each with
a red-first test:
- the implicit `java.lang` import (C86, T49);
- subpackage twins under the engine's prefix import match (slices 15–16, T50);
- a nested type and a top-level type of one package (C96, T51).

Same-package classes, and a single-type import of an unrelated package, still
get JDK ids (Known limits).

**Classification.** Eleven theme slices (8–18), most security-relevant first.
`evidence/class-groups.tsv` assigns each of the 277 packages to exactly one
slice (C71, C74, C79). Each slice had QA plus an independent label review. The
reviewer read every new mapped entry, every glob exclusion and 50 random exact
exclusions (C73, C81). Each slice listed its judgement calls, and the user
confirmed or corrected them before the next slice started. Each answer is a
row: C84, C85, C87–C91, C93–C95, C97 and C98. One correction was applied: C98 added
sink/deserialize to `DirContext.search` and `InitialDirContext.search`. Slices
8–19 ran `make regress-java`, and a recall below 0.900 or a regress over 1,200 s
had to be fixed or carried by name (C75). None was. Slice 19 cross-checked the
bundled rules (C28, C80).

**Corpora.** Jenkins remoting `a37faa30` (`src/main/java/`) and Stapler
`794e4799` (its four main source trees), full SHA in `corpus.yaml`. Both
compile with 0 javac errors given their locked jars (C8).

**Measured** (`docs/BASELINES.md`, "Java — the JDK map";
`evidence/slice-20.md`).
- 0 of 50,240 unreviewed: 1,726 mapped and 48,514 excluded, compiled into
  1,986 rules. 569 entries are typed-only.
- Map alone: remoting 98.4% recall (729 / 741) and 100.0% precision; Stapler
  97.5% (234 / 240) and 100.0%.
- The `@SuppressFBWarnings` floor (member declarations): remoting 34 / 39 and
  Stapler 10 / 25.
- `source-sink`: 10 and 1 functions, each read by hand.
- The bundled-rule cross-check: 0 in-scope names the map cannot classify.

**Rejected.**
- Servlet or Spring in the first map: prove the method on the JDK first (C1).
- One name per overload (C5).
- Binary nested names (`Thread$State`): code and patterns spell them
  canonically (C14).
- A suffixed field id for the 17 field+method pairs: it would break canonical
  names (C68).
- A broken release range for the 16 ids with a gap: no consumer reads the
  fields (C67).
- The matched-class ceiling as the GO number: it counted annotation uses, 40%
  of Stapler's sites (C64).
- Splitting the rule files per chunk (deferred, not taken): it would lose the
  check that a fixture line fires no other entry of its role
  (`evidence/slice-7.md` Limits 1 names it the fix to take if `make check`
  time calls for it; C92 lowered the fixture budget instead).
- Typing every entry with a generic producer name: it would lose real idioms
  such as `f.getParentFile().mkdirs()` (slice-8.md call 33).
- No shape uses taint (D6).

---

## D26 — The JavaScript/TypeScript map

Phase 7, run under D23. The C-rows are in `docs/plans/js-map/`: Gates 1–3 in
`01-product.md` to `03-program-design.md`, and Gate 4 with every later answer
in `04-slices.md`. Bar (C6, amended by C114):
- every surface name decided, 0 unreviewed;
- recall ≥ 90% on EACH of two pinned Node projects against a type-checking
  oracle, measured **with the per-project overlay** (D21), with map-alone
  recall reported beside it and a lint-suppression floor;
- every `source-sink` function read by hand;
- 0 in-scope names that the bundled Opengrep JS/TS rules match and the map
  cannot classify.

**Scope.** Node.js's built-in modules and the language built-ins every runtime
has (C1). Every global Node 22, 24 or 26 provides is in, the web-standard ones
included (`fetch`, `URL`, `WebSocket`, `crypto.subtle`, `localStorage`; C13).
The browser DOM, and Deno's and Bun's own APIs, are later maps (C1, C14).
- One map, `maps/javascript.yaml`, serves plain JavaScript and TypeScript.
  Every rule lists `languages: [typescript, javascript]`, and import- and
  `require`-scoped forms come first. Typed-metavariable forms are additive and
  fire only where TypeScript writes a type (C2, C3, C19).
- The kinds are functions, methods, classes (construction counts), properties
  and events (C4). Fixed-value constants are left out, as in Go and Java.
- Experimental and deprecated APIs are classified like any other (C12). One
  name per function, decided once for all its overloads (C15).

**Surface.** The union of Node 22, 24 and 26, every line the project supported
on 2026-10-08 (C10). It is read from `@types/node` 22.20.5, 24.19.1 and 26.6.4
and TypeScript's `lib.*.d.ts` through the TypeScript 6.0.3 compiler API, one
run per line, merged by `build/surface_javascript.py` (C11, C16, C21).
- The id is `<module>.<path>`, with globals under `globalThis` (C40, C60, C61,
  C67).
- An event is an id of its own, `<class>.event:<key>`, read from the typings'
  event maps (C5, C25, C32).
- A row carries `bases=`, `returns=`, `type=`, `global=`, `aliases=`,
  `callable`/`constructible` and `static-mixed` (C33, C72, C73, C77).
- 17,120 ids in 60 packages.

**Oracle.** `tools/oracle/javascript/jsmap.js oracle` type-checks each corpus,
JavaScript included (`checkJs`), with one fixed option object (C8, C23).
- A use is a Node use when its declaration lies in the pinned `@types/node` or
  TypeScript's lib, by real path, never by name (C24).
- Dependencies come only from one reviewed lock per corpus, fetched by
  `tools/jsdeps.py` with integrity checks. No package manager or package code
  ever runs under `corpus/` (C18, C22, C26, C31, C49).
- node runs by absolute path with an allowlisted environment (C27, C55).
- Sites a dependency's types reach are marked `#framework` (C38, C42, C117).
- Literal arguments are marked `#literal` (C128 (2)).
- Per-file type facts are printed as `#fact` for the overlay (C107, C108,
  C111 (2)).

**Anchors.** The TypeScript parser lists every function-like span. A JS/TS
point takes the innermost span holding it, with a column in the join key, and
the engine's anchor is only a cross-check (C17, C35, C44, C47, C56).

**Floor.** An ESLint disable directive naming one of eslint-plugin-security's
eight Node-built-in rules, or `nosemgrep`/`noopengrep`/`njsscan-ignore` naming
a rule. A bare directive and `NOSONAR` were rejected (C9). Neither corpus has
one in scope.

**Feasibility, three rounds** (C20, C37: the java-map C65 rule, under which an
(id, form) pair is credited only where ≥ 80% of its results land on its own
sites).
- Round 1 (slice 6): STOP. pm2 80.16%, verdaccio 44.98%, 98 outside-surface
  ids, 8 shape defects. It was replanned by C96–C105: the oracle dropped the
  DOM lib and verdaccio's browser packages, `new` ids and qualifier reads were
  fixed, and the generator gained module members, CommonJS aliases, global
  values and bracket access (C105).
- Round 2 (slice 9): STOP. The deciding ceilings were pm2 96.55% and verdaccio
  81.50%, with language built-ins (C102) and framework sites (C97) out of the
  denominator. verdaccio's largest class was receivers with no producer in the
  file, which the map deliberately does not match by name (C98).
- The user chose a per-project overlay on D21's precedent (C106 option A),
  built from the oracle's per-file facts (C107–C112).
- Round 3 (slice 12): GO, at deciding ceilings with the overlay of pm2 97.91%
  and verdaccio 96.38%, and overlay precision of 97.66% and 98.17% (C109).

**The deciding recall is +overlay** (C114). It is not independent of the
oracle, since the facts come from it. That is D21's cost, accepted by the user
in C106 and C109 and confirmed in C111 (7)(d) (TJS27). Map-alone recall is the
map's own measurement and is always printed beside it.
- Recall leaves out the sites an entry's `skip_literal` gives no point by
  design (`require('lodash')`, C94), and prints their count (C121, C127).
- `source-sink` is counted map alone and +overlay, and every +overlay function
  is read (C111 (7)(e), C128 (6)).

**Shapes** (`build/lang/javascript.py`; evidence in `feasibility-1.md` to
`feasibility-3.md`, `slice-5.md`, `slice-8.md` and `slice-14.md`).
- A member reaches a receiver only through a producer the file shows: an
  import, a written type, a maker call bound in the same block, or a handed or
  event parameter of a made holder. The producer guard is C33.
- A member never matches by name alone (C98): a name-only form would label
  every project object's `write` or `on`.
- `require(x)` is code-eval only for a computed specifier (C94).
- One type with two meanings carries both labels, as a server's request and a
  client's response share `http.IncomingMessage` (C95, C72).
- Slice 14 narrowed the `fs.WriteStream.write` and `headers` shapes before any
  classification (C122, C128 (1)).
- Later generator changes were made red-first in the classification slices
  (C133, C135, C137–C139).

**Classification.** Nine slices (15–23), riskiest first (C123, C126, C128 (3)).
`evidence/class-groups.tsv` assigns each of the 60 packages to one slice.
- Each slice had QA and an independent label review (C125), and listed its
  judgement calls with their costs (C124).
- The user confirmed each list before the next slice started: C130, C132,
  C134, C136, C140, C141, C143, C146, C147 and C148. No correction was asked.
- Each slice ran `make regress-javascript`. A +overlay recall under 0.900, or
  a time over 50% of its limit, would have been a `- c126:` item, to be fixed
  or carried. None was written (C126 (3), C128 (4)–(5)).
- From slice 21 the witness ran `JS_REQUIRED=1 make check` once instead of a
  separate `make js-test` (C142).
- Slice 24 cross-checked the bundled rules. The count holds names that resolve
  to an unreviewed id, and every ambiguous or absent name has a hand
  disposition (C128 (6), C149).

**Corpora.** Unitech/pm2 v7.0.4 `cd6b1b4c` (plain JavaScript) and
verdaccio/verdaccio `8e9efd1a` (TypeScript, its `packages/` without tests and
the two browser packages), full SHA in `corpus.yaml` (C7, C96).

**Measured** (`docs/BASELINES.md`, "JavaScript — the Node.js map";
`evidence/slice-25.md`).
- 0 of 17,120 unreviewed: 950 mapped and 16,170 excluded, compiled into 1,005
  rules.
- +overlay: pm2 98.4% recall (1,475 / 1,499) and 100.0% precision; verdaccio
  95.8% (476 / 497) and 99.8%.
- Map alone: pm2 98.1% and verdaccio 80.1%.
- The floor: 0/0 on both.
- `source-sink`: 66 and 1 functions +overlay, 65 and 1 map alone, each read by
  hand.
- The cross-check: 0 in-scope names the map cannot classify.

**Rejected.**
- A separate `maps/typescript.yaml`: one map serves both, and types only add
  precision (C2, C3, C19).
- The DOM, Deno and Bun APIs in the first map (C1, C14), and constants as
  items (C4).
- One name per overload (C15).
- Name-only member forms on receivers with no producer in the file (C98). They
  would label every project object's `write` or `on` (java-map Known limit (d)).
- Map-alone recall as the bar after round 2's STOP. verdaccio's map-alone
  ceiling was 81.50% for reasons no map can fix. The overlay (C106) and
  +overlay as the deciding recall (C114) were taken instead.
- `require('literal')` as a code-eval point: it would put a sink in every
  function that loads a library (C94).
- Emitting the oracle's sites as points: D21's rejection stands. The overlay
  emits pattern rules scoped to one file, and recall scores the overlay's
  points (C111 (3)).
- No shape uses taint (D6).

---

## D27 — The Express framework map

Phase 8, run under D23. The C-rows are in `docs/plans/express-map/`: Gates 1–3
in `01-product.md` to `03-program-design.md`, and Gate 4 with every later
answer in `04-slices.md`. The bar (C4, amended by C9, C29 and C43):
- every surface name decided, 0 unreviewed;
- on each of two pinned Express projects, two recalls of the uses of mapped
  Express names a type-checking oracle finds, each ≥ 90%: **with the
  per-project overlay** (D21), of all of them; and **map alone, of those in the
  shapes the map claims to reach** (C29, C43). Total map-alone recall and the
  lint-suppression floor are reported beside them;
- the same two bars over the 65 Express-handler `req`/`res` uses the Node map
  alone misses on verdaccio (js-map slice 25; C9): the overlay at least 59/65;
- every new `source-sink` function read by hand;
- 0 in-scope names that Opengrep's bundled Express rules match and the map
  cannot classify.

**Scope.** Only the `express` package's own API: the application, routers and
routes, the request and response objects, and the built-in middleware makers
`static`, `json`, `urlencoded`, `raw` and `text` (C1). Each middleware package
(body-parser, cookie-parser, multer, express-session, cors, helmet, …) is its
own later map, one map per module as Go's (D19). The surface is the union of
the latest Express 4.x and 5.x; a name Express 5 removed is classified like
any other (C2). D22's labelling precedent applies (C8): a route registration is
`entrypoint`, request data is `source/http-request`.

**Its own map** (C11, option A), `maps/javascript-ext-express.yaml`, with its
own surface and the Node surface as its base, as Go's framework maps beside
`go.yaml`. Its rule ids carry the stem, `poi-javascript-ext-express-…` (C45), so
two JS maps labelling one api alike never share an id. The Node map, its
surface (17,120 ids) and its pm2 and verdaccio lines stay byte-identical: every
slice's regress diff against js-map slice 25 printed nothing (C72).

**Surface** (C3, C28, C46, C53, C62, C64). `@types/express` 4.17.25 with
`@types/express-serve-static-core` 4.19.9, and 5.0.6 with 5.1.3, read by
`jsmap.js surface --express {4|5}` and merged by `build/surface_express.py` with
a supplement read from the express 4.22.3 and 5.3.0 release sources (each
file's sha256 pinned): `app.del`, `express.Route` and the 17 middleware names
4.x keeps as throwing getters. 394
ids in one package.
- Members Express inherits from Node are rows marked `inherited`, under a class
  row with `bases=` into the Node surface (`express.Request` →
  `http.IncomingMessage`). Such an entry carries its Node parent's labels or a
  `differs:` reason, which validate checks (C10, C19, C67).
- Every route and middleware method carries a `callback=` row: which arguments
  take a handler and, per handler arity, its parameters' surface ids (C13, C25,
  C62). The generator derives the handler-parameter forms from those rows, not
  from tables in code.

**Oracle** (C6, C14, C15, C16, C24, C34, C39, C54, C55, C63). One
`jsmap.js oracle` run per corpus with two pinned typing sets: members Express
declares get Express ids (`express.Request.body`), and a Node member Express
inherits or redeclares keeps its Node id (`http.IncomingMessage.url`), so the
Node map's sites do not move. The pinned typing closure is the tool package's
own: corpus locks drop it and `jsdeps.py` refuses it (C14, C48). Each corpus's
major is a `corpus.yaml` field, checked against its reviewed lock (C15, C54).
A project's augmentation of Express's types is counted, not a site (C16, C55).
Every site on an Express receiver carries one shape tag from a closed set,
decided from the checker's binding, never by name (C30, C37, C56).

**Two bars, because the ceilings were measured first** (C23, C29, C43). With
inline handlers and typed annotations only, the map alone could reach at most
37.0% of growthbook's, 54.2% of verdaccio's and 32.3% of the 65 rows' `req`/`res`
uses; project aliases and wrappers held 58.7%, 38.5% and 67.7% (probe-1). No
pattern follows a project's own alias or wrapper. So the user set two bars
(C29): +overlay over all uses, and map alone over the claimed shapes. The
claimed shapes (C30 as amended by C33, C35, C37 and C42; accepted as C43):
- `inline-route`: a handler written inline in a route call on an app or router
  the map itself reaches;
- `typed`: a parameter annotated with any Express type (direct, generic,
  namespace-qualified, renamed, type-only import, or one member of an
  intersection);
- `chain`: a call chained on a claimed response;
- `module` and `maker`: calls and reads on the `express` module and on the
  values `express()`, `express.Router()` and `Router()` make, and `.route(…)` on
  a reached app or router.

Unclaimed: a handler on an unannotated parameter, a destructured parameter, a
union annotation, and a project's own alias or wrapper. The overlay reaches
them; it is built from the oracle's facts, so +overlay is not independent of
the oracle (D21's cost, as js-map C114).

**Cross-map credit** (C10, C19, C36, C41). An Express point on an inherited row
(`express.Request.headers`) credits the Node site beneath it, one point to one
site, with equal labels, on the Express map's lines and the C9 lines only. The
Node map's lines never see that credit. `compose.py source-sink --by-origin`
counts each function by the map its points come from (C51, C66).

**Corpora** (C5, C12, C44). verdaccio `8e9efd1a` (Express 5.2.1, already
pinned for the Node map) and growthbook `ddd1141a` (`packages/back-end/src`
without `src/enterprise`, which is under another licence; Express 4.21.2), so
both majors are measured on real code. growthbook's scan has its own limit,
3,600 s (C91).

**Feasibility before classification** (C27, C66, C71). Slice 6 scored a probe
map on both corpora: claimed map-alone 99.2% and 99.9%, +overlay 98.1% and
99.0%, C9 overlay 61/65 and C9 claimed map-alone 19/21, with no margin. The user
chose GO (C92), and kept the six inherited C9 ids mapped with their Node
parents' labels, `network` on `headers` and `event:data` included, since an
exclusion would fail the C9 bar and no check covers it.

**Classification.** Four slices by object (C70): the request (sources, slice
7), the response (sinks and outputs, 8), the app, router, route and handler
types (entrypoints and middleware, 9), and the module functions and the rest
(10). Each had QA and an independent label review (C75) and listed its
judgement calls with their costs. The user confirmed each list before the next
slice started (C95, C96, C97, C98), with no label changed. Four departures from
the Go precedent were confirmed with their costs:
- `send` is `sink/html-render`, while gin's and echo's `String` are excluded
  (C96);
- `use` is an entrypoint, against D22's exclusion of middleware registration
  (C97);
- `express.json` and `express.urlencoded` are `sink/deserialize`, against
  D22's bind-is-source rule and go.yaml's `ParseForm` exclusion (C98);
- the option types' members (cookie attributes, `RouterOptions`) are excluded,
  while the Go maps label the same settings, because the JS generator has no
  form for an options literal's keys (C98).

**Cross-check** (C7, C20, C47, C60). Slice 11's
`evidence/crosscheck-express.py` reads the bundled rules at `f0a382de` as git
blobs, binds handler parameters by arity in a fixed file list, and found
`in-scope names the map cannot classify: 0`, with the 28 ambiguous and absent
names each disposed of by hand. The user accepted it with its carried limits
(C102).

**Measured** (`docs/BASELINES.md`, "Express — the framework map";
`evidence/slice-12.md`).
- 0 of 394 unreviewed: 126 mapped and 268 excluded, compiled into 128 rules.
- verdaccio: +overlay 97.4% (261/268), claimed map-alone 98.9% (185/187); total map alone 69.0% (185/268).
- growthbook: +overlay 98.9% (3025/3059), claimed map-alone 99.8% (874/876); total map alone 28.6% (874/3059).
- The 65 rows: overlay 61/65, claimed map-alone 19/21 (90.5%).
- The floor: 0/0 on both corpora.
- `source-sink`, +overlay: 6 functions on verdaccio and 40 on growthbook (5 and 17 map alone), each read by hand.
- The cross-check: 0 in-scope names the map cannot classify.

**Rejected.**
- The Express modules inside `maps/javascript.yaml`'s surface (C11 option B):
  it would move the Node map's baseline.
- Express's own JavaScript sources as the surface (C3 option b): the typings
  give types and handler signatures; the release sources only supply the
  names the typings lack.
- Rules that emit Node ids for Express members (C10 option b): each point keeps
  the map that made it, and credit runs only along the validated `bases=`
  chain.
- Hard-coded handler tables in the generator (C13 option a): the surface's
  `callback=` rows carry them.
- Map-alone recall over all uses as the bar (C4 as first written): its measured
  ceilings were 32–54% (C29).
- Reopening Gate 1 with +overlay alone deciding (C23 option a): the typed and
  maker forms were added and measured first.
- A deliberately vulnerable app, or the busiest Express app, as the second
  corpus (C12).
- Merging the overlays or narrowing growthbook's scope to fit `SCAN_SECONDS`:
  the cost is the maps' rules, not the overlays (C91).
- Hand-reading every bundled rule instead of a cross-check (C7 option b).
- No shape uses taint (D6).

## D28 — The PHP map

Phase 9, run under D23. The C-rows are in `docs/plans/php-map/`: Gates 1–3 in
`01-product.md` to `03-program-design.md`, and Gate 4 with every later answer
in `04-slices.md`. The bar (C5) is the one the JavaScript map ended with
(js-map C6 as amended by C114):
- every surface name decided, 0 unreviewed;
- on each of two pinned PHP projects, recall **with the per-project overlay**
  (D21) of at least 90% of the uses of mapped names a type-checking oracle
  finds, with map-alone recall and the lint-suppression floor reported beside
  it;
- every new `source-sink` function read by hand;
- 0 in-scope names that Opengrep's bundled PHP rules match and the map cannot
  classify.

**Scope** (C1, C2, C4, C9, C10, C12, C13, C48). PHP itself and every extension
that shipped with a PHP release from 7.4 to the latest 8.x, the SAPIs php-src
ships included, each name marked with the release that added or removed it, so
`create_function` and the removed extensions stay in reach for legacy code. The
name kinds are functions, classes with their members, the superglobals, the
predefined variables (`$argv`, `$http_response_header`, …), the call-like
language constructs (`eval`, `include`/`require` and their `_once` forms,
`echo`, `print`, `exit`, the backtick), and the stream wrappers and transports
PHP provides (`php://input`, `phar://`, …). PECL extensions and frameworks
(Laravel, Symfony, WordPress) are later maps.

**Surface** (C3, C14, C15, C21, C22, C43, C68, C93). The phpstorm-stubs inside
the pinned `phpstan.phar` (commit `f690ff36`), read by `stubs.php` through the
oracle's launcher and built by `build/surface_php.py`, so the map and the oracle
read the same stub files by construction (C21 amended C15's v2026.2 tag). A
reviewed `modules.tsv` maps each of the phar's 199 stub directories to a module
or to a reason it is out of scope; the constructs, the stream wrappers and
transports, the extension removals the stubs do not mark, and the stream path
arguments are four more reviewed tables, each with a sha256 header the oracle
checks (C93). 6,016 ids in 73 modules, ids `<ext>.<name>` and
`<ext>.<Class>.<member>`, with `bases=`, `returns=` and `type=` (C44). The latest
8.x is 8.6 (C14); its GA re-pin of the php-src tables was not done, a
departure from C14 the user accepted as a follow-up (php-map C151).

**Oracle** (C7, C16, C17, C25, C31–C37, C66–C69, C73, C75, C88). PHPStan 2.3.5
with an extension of ours, run by Homebrew php 8.5.12, both pinned by sha256 in
`phar.lock`; the phar's GPG signature was checked once, at pin time (C40, C70,
C77). Every run goes through `tools/oracle/php/launch.py`: `env -i`, `php -n`
with fixed `-d` flags, a fresh run directory, `open_basedir` set to the corpus,
its deps, the phar and the run directory, `sendmail_path=/usr/bin/false`
(C125). No corpus or package code runs, and Cacti's 62 dependencies come from a
reviewed lock through `tools/phpdeps.py`, with no Composer (C28, C35, C60, C78).
A site is emitted only when PHPStan resolves the declaration to a stub inside
the pinned phar (C34, C67, C76); a member reached through a project subclass is
spelled with the declaring surface class's id (C44, C69).

**Forms** (C24, C41, C46, C61–C65, C71, C81, C135, C137, C139). One generator
form per shape measured in probe-1, probe-2 and probe-6: free functions,
superglobals, typed and constructor receivers over the `bases=` closure,
statics, typed and promoted properties, classes, the constructs, and the
stream URLs at a path argument. Slice 6 scanned a synthetic map that maps every
surface row before any classification (C46, C112). Its cost decided the forms:
`FORMS` is `literal/literal/guards-off` (C135), so a function or method is
matched by its literal name, and no file-text guard is emitted (C65, C71).
Cacti's scan got its own `SCAN_SECONDS_cacti`, 3,600 s, as growthbook's (C137);
the one-alternation-rule-per-role fallback was not taken. `exit` keeps a
case-insensitive form whatever `FORMS` says, and `Core.die` is refused, since
the engine reads `die` as `exit` (C139). `echo`
and `print` points exist only when an operand is not a plain string literal,
with constant propagation off (C41, C81). A constant-path include gets no point
and leaves the denominator (`skip_literal`, C42, C61, C83).

**Overlay** (C26, C36, C89, C133, C138). `build/overlay_php.py` on the
per-file model of `overlay_javascript.py`: one rule per (file, entry, label)
from the oracle's receiver and class facts, the name in an anchored
`metavariable-regex`. A fact selects every member of a class, overrides
included; the user accepted the over-matches this gives on a project subclass
that overrides them (C133). +overlay is not independent of the oracle (D21's
cost).

**Floor** (C8, C20, C58). `phpcs:ignore` and `phpcs:disable` comments that name a
code from the reviewed `floor-keys.txt`, each key mapped to the built-ins it
fires on, counted by `floor.py --phpcs`.

**Corpora** (C6, C19, C96, C114, C130). FreshRSS `6af8ebcb` (request-driven,
no framework; its four bundled libraries excluded and analysed as scan
directories, as its own PHPStan configuration does) and Cacti `42a8591b`
(process- and file-heavy; 62 locked packages). Adminer was the named
replacement for Cacti and was not needed (C96). Test files leave the recall
base on both sides (C130).

**Feasibility before classification** (C98, C115). Slice 7 measured the seed
map at +overlay 149/149 and 173/173, the synthetic map's map-alone share of
oracle sites at 90.6% (FreshRSS) and 99.6% (Cacti), and named FreshRSS's 231
`echo` sites in 7 partially parsed templates that no rule reaches. The user
chose GO (C141).

**Classification.** Eight slices by effect (C97, with C121's eighth group):
request input and process (slice 8), output (9), files and streams (10),
network and URLs (11), databases (12), crypto and randomness (13), parsing,
serialization and XML (14), and everything else (15). Each listed its judgement
calls with their costs, and the user confirmed each list before the next slice
started, with no label changed (C142–C149: 29, 16, 23, 20, 24, 17, 21 and 25
calls). Departures from the earlier maps' precedent, each confirmed with its
cost:
- `header` is `sink/redirect` on every call, beside `config/header`, since PHP
  has no other redirect call; the other maps' general header setters are
  `config/header` only (C143);
- `echo` and `print` are `sink/html-render`, as Express's `send` (D27; C143);
- `mail` is `sink/process-exec` on every call, since it runs `sendmail_path`
  through a shell, and `curl_setopt` is excluded (C145);
- the numeric coercions are `sanitizer/type-coerce` by presence, while casts,
  `is_*`, `ctype_*` and `in_array` give no point (C149);
- `escapeshellarg` is excluded until a `sanitizer/escape-shell` facet exists, a
  follow-up recorded after php-map with no schema change now (C150).

**Cross-check** (C5 (4), C30). Slice 16's
`evidence/crosscheck-php.py` reads `php/lang` at `f0a382de` as git blobs through
express-map's hardened reader, and found `in-scope names the map cannot
classify: 0`, with every leftover disposed of by hand. The user confirmed it
(C150).

**Measured** (`docs/BASELINES.md`, "PHP — the PHP map";
`evidence/slice-17.md`).
- 0 of 6,016 unreviewed: 1,099 mapped and 4,917 excluded, compiled into 1,305 rules.
- FreshRSS: +overlay 94.4% (3982/4216); map alone 93.8% (3956/4216).
- Cacti: +overlay 100.0% (9710/9711); map alone 99.9% (9700/9711).
- The floor: 0/0 on both corpora.
- `source-sink`: 34 functions on FreshRSS and 248 on Cacti, map alone and +overlay alike, each read by hand.
- The cross-check: 0 in-scope names the map cannot classify.

**Rejected.**
- Psalm, or our own resolver on PHP-Parser, as the oracle (C16): PHPStan reads
  the same phpstorm-stubs as the surface.
- A digest-pinned container for php and PHPStan (C17): Homebrew php and the
  published phar, each pinned by sha256, as the JDK is.
- The phpstorm-stubs v2026.2 tag as the surface (C15 as first written): the
  stubs inside the pinned phar keep the map and the oracle on one set (C21).
- Composer, or any package script, to install corpus dependencies (C17, C28,
  C35).
- The case-insensitive function and method forms and the file-text guards
  (C46, C65, C71, C135): their scan cost on the synthetic map; one alternation
  rule per role, C46's last resort (C137).
- An oracle stream site through a local variable (C62 as first written): the
  oracle gives only direct operands, the rest counted `stream-wider` (C128).
- A `sanitizer/escape-shell` facet during php-map (C150).
- No shape uses taint (D6).
