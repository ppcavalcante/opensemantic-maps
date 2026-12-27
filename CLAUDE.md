# opensemantic-maps

Read this first. It is the orientation for any session in this repo.

## What this project is

When you land in an unfamiliar codebase and have to reason about its security,
you need to answer structural questions: *where does untrusted data enter? where
does this program do something irreversible? where are the checks, and what do
they actually guard?*

No tool answers those. Every existing tool answers a different question — *"is
this particular pattern a bug?"* — which is expensive, frequently wrong, and
**incomplete in an unknown way**. You never learn what it didn't look at.

We build the map instead of the verdict: a complete inventory of the
semantically-interesting constructs in a language, so that any codebase in that
language can be projected onto it in seconds. The output asserts no defect and
reaches no verdict. What consumes the map is explicitly **out of scope**.

### This is not a rule pack

A rule pack is a *collection*. It grows by accretion — someone thinks of a bug
pattern and adds a rule. You can never say what it covers. "Does this ruleset
cover every way a Go program writes to the filesystem?" is structurally
unanswerable.

A map is an *enumeration*. You walk the API surface and classify every symbol,
so you can state exactly what is covered, what was deliberately skipped and why,
and what nobody has opened yet. That is a different kind of object, and it is
why the maps are **data** rather than hand-written rules — data can be diffed
against a surface; rules cannot.

### Completeness is a correctness precondition, not a quality bar

The value lives in the intersections: `source ∩ sink`, `sink − sanitizer`,
`entrypoint − guard`. An intersection is sound only if **both sides are
complete**. A 60%-complete source list and a 70%-complete sink list miss over
half the real co-locations — and give you no way to know which.

This is why `excluded` and `unreviewed` must never collapse into one percentage
(D8). A coverage number you cannot decompose is one you cannot trust a query
against.

## Strategy

1. **Bet entirely on the engine's strength.** The pattern matcher is fast,
   spans 64 languages, and everything we tested worked. The taint engine
   resolves 3 of 14 propagation mechanisms and drops call-graph edges silently.
   So this is 100% pattern matching and 0% dataflow — choosing the substrate
   that holds weight, not a compromise.
2. **Data is the artifact; rules are a build output.** Completeness must be
   measurable, and you can only measure data against an enumerated surface.
3. **Close the vocabulary.** Intersections need both sides drawn from one fixed
   set. Free-form labels don't intersect, they accumulate.
4. **Anchor every point to its enclosing function.** That is the join key for
   every query. Without it there is no composition, only a list.
5. **Sequence to de-risk the expensive part.** Schema → generator → coverage
   meter → *then* classification. Human classification is the irreplaceable
   work; never spend 800 classifications against an unproven generator or an
   unmeasured surface. This is the most important ordering decision in the
   roadmap.
6. **Go first** — the smallest surface where "exhaustive" is genuinely
   achievable. Prove the method end-to-end before scaling the motion.

### The end state

`maps/go.yaml` complete means: point it at any Go repository, get back in
seconds a labelled, anchored map of its whole security-relevant structure, with
a stated coverage guarantee. Queries compose for free. Each new language reuses
the same machinery.

The caddy result is the miniature proof — the *corrected* one. The first
version (six rules, four functions, "a real SSRF surface") did not survive
reading the code: three hits were a source matching the function's own
outbound response, and the "SSRF" helper serves its request in-process
(`docs/BASELINES.md`). Re-run on the 63-entry seed map with proper query
semantics: 7 functions, read by hand; 3 are lines caddy's maintainers marked
`//nolint:gosec` after review, one is the admin config API. That is with a *toy*
map. The bet is that a complete one makes that the normal mode of working.

**Read every hit before you quote a result.** The original proof was repeated
through five documents without anyone opening `tplcontext.go`.

## The one thing to internalise

**`maps/` is the artifact. `rules/` is a build output.**

    maps/<lang>.yaml  --build/generate.py-->  rules/<lang>/poi-<role>.yaml

Never hand-edit anything under `rules/` or `tests/<lang>/generated/`. Generated
files carry a `# GENERATED` header and `make check` fails if they differ from a
fresh regeneration.

    make check      # the CI contract: validate, drift, rule tests; the first run downloads
                    # its Python packages from PyPI, and it needs the engine (docs/BUILD.md)
    make generate   # after editing maps/
    make regress    # corpus: oracle, overlay, recall (map / +overlay), floor, source-sink

## Why the design is shaped this way

The design is not a guess. It follows from measurements of Opengrep 1.30.0
recorded in `docs/ENGINE-NOTES.md`. The short version:

- The **pattern engine is strong**: 64 languages, 224 files in 5.5s, with
  constant propagation, deep-expression matching, metavariable comparison and
  typed metavariables all verified working.
- The **taint engine is weak**: default mode resolves 3 of 14 propagation
  mechanisms. Interface dispatch resolves in Java but not Go. Function values
  moving through data drop call-graph edges *silently* — no finding, no error.

Enumeration-driven mapping depends entirely on the first list and not at all on
the second. That is the core bet. If you find yourself proposing a design that
leans on taint reachability, re-read `docs/ENGINE-NOTES.md` first.

A second measurement drives the emphasis on inventory over judgement: the
bundled 2,040-rule corpus fires only when it thinks something is *wrong*, and on
Jenkins Stapler **80 of 81 findings were self-labelled LOW confidence, LOW
likelihood, LOW impact**. Six hand-written inventory rules produced 230
anchorable points on caddy versus 85 from the entire bug-oriented Go corpus.

## Repo layout

    maps/<lang>.yaml           source of truth — entries AND exclusions
                               (maps/go.yaml, maps/go-ext-*.yaml, maps/python.yaml,
                               maps/java.yaml, maps/javascript.yaml,
                               maps/javascript-ext-express.yaml, maps/php.yaml)
    schema/roles.yaml          closed vocabulary + classification rules
    schema/map.schema.json     map structure
    build/validate.py          schema + roles + surface checks
    build/overlay.py           per-project overlay from oracle facts (D21; never committed)
    build/overlay_javascript.py  the JS/TS overlay, one rule per (file, entry) from the
                               JS oracle's #fact lines (js-map C111 (3))
    build/overlay_php.py       the PHP overlay, one rule per (file, entry) from the
                               PHP oracle's #fact lines, a case-insensitive method
                               form whatever FORMS says (php-map C26, C89, C138)
    build/generate.py          maps/ -> rules/ + tests/<lang>/generated/
    build/lang/<lang>.py       per-language pattern shapes (Go: ENGINE-NOTES §9;
                               python.py: §9a; java.py: §9b, with the shadowing
                               guards and the fixture split; javascript.py: the
                               producer guards, ctor, handed and event forms,
                               measured in docs/plans/js-map/evidence/; the
                               Express forms: handler parameters from the
                               surface's callback= rows, and the typed, chain,
                               module and maker forms,
                               docs/plans/express-map/evidence/; php.py: §9c,
                               FORMS literal/literal/guards-off (php-map C135),
                               the stream and constant-path include forms)
    build/surface_go.py        $GOROOT/api -> coverage/go-api-surface.txt
    build/surface_python.py    mypy 2.3.1's typeshed -> coverage/python-api-surface.txt
    build/surface_java.py      the pinned JDK 27's ct.sym, releases 8-27 ->
                               coverage/java-api-surface.txt
    build/surface_javascript.py  @types/node 22.20.5, 24.19.1, 26.6.4 and TypeScript
                               6.0.3's lib -> coverage/javascript-api-surface.txt
    build/surface_express.py   @types/express 4.17.25 and 5.0.6 (with core 4.19.9,
                               5.1.3) plus coverage/express-4x-supplement.txt ->
                               coverage/javascript-ext-express-api-surface.txt
    build/surface_php.py       the phpstorm-stubs inside the pinned phpstan.phar 2.3.5,
                               PHP 7.4-8.6, read by tools/oracle/php/stubs.php, plus
                               the module table and supplements ->
                               coverage/php-api-surface.txt
    build/coverage.py          per-symbol mapped/excluded/unreviewed
    rules/<lang>/              GENERATED — never hand-edited
    tests/<lang>/              hand-written fixtures; generated/ is GENERATED
                               (tests/java/oracle/: the Java oracle's fixture
                               corpora and the shape fixtures of ENGINE-NOTES §9b;
                               tests/javascript/oracle/, anchors/, overlay/: the
                               JS oracle's, anchor lister's and overlay's fixtures;
                               tests/javascript/oracle/express/: the Express
                               oracle's and shape fixtures; tests/php/forms/: the
                               PHP generator's form fixtures;
                               tests/tools/fixtures/php-oracle/ and php-map/: the
                               PHP oracle's and the PHP tools' fixtures)
    coverage/<lang>-api-surface.txt    the enumerated API surface (generated)
    coverage/<lang>-coverage.json      which of it is mapped (generated)
                               (go-*, go-ext-*, python-*, java-*, javascript-*,
                               javascript-ext-express-*, php-*)
    tools/                     scan.sh, feed.py, compose.py (--by-origin),
                               test-rules.sh,
                               fetch-corpus.sh -> corpus.py (pins, scope),
                               limit.py (run limits), recall.py (--c9: the 65
                               Express C9 rows),
                               floor.py (formerly gosec_recall.py; --phpcs: the
                               PHP floor),
                               oracle/go (go/types ground truth),
                               oracle/python (mypy ground truth: oracle.py,
                               resolve.py, hash-pinned requirements.txt),
                               oracle/java (JavaMap.java: the surface and the
                               javac ground truth; fsb-security-keys.txt, the
                               floor's keys; deps/: make-lock.sh and one
                               reviewed jar lock per corpus),
                               javadeps.py (check, fetch and verify the locked jars),
                               oracle/javascript (jsmap.js: the surface, the
                               TypeScript ground truth, the anchor lister; the
                               pinned tool package's package-lock.json; deps/:
                               make-lock.py and one reviewed npm lock per corpus;
                               paths/verdaccio.json, paths/growthbook.json; both
                               Express typing sets in the tool package),
                               jsdeps.py (check, fetch and verify the locked tarballs),
                               oracle/php (launch.py: the jailed launcher for
                               PHPStan and the stub reader; src/ and bootstrap.php:
                               the PHPStan extension; modules.tsv, constructs.tsv,
                               streams.tsv, removals.tsv, paths.tsv: the reviewed
                               tables; phar.lock; floor-keys.txt, the floor's keys;
                               deps/cacti.lock),
                               phpdeps.py (check, fetch and verify the locked zipballs)
    .venv-oracle/              the oracle's own env (make oracle-venv; gitignored)
    .java-deps/                the Java corpora's locked jars (make java-deps; gitignored)
    .js-deps/                  the JS corpora's locked packages (make js-deps; gitignored;
                               the tool package's node_modules/ is make js-tool's)
    .php-tool/                 the pinned phpstan.phar and its .asc (make php-tool; gitignored)
    .php-deps/                 Cacti's locked packages (make php-deps; gitignored)
    Makefile                   check / generate / regress / surface /
                               surface-python / oracle-venv / oracle-test /
                               surface-java / java-fingerprint / java-test /
                               java-deps / regress-java / js-tool / js-test /
                               js-deps / surface-javascript / regress-javascript /
                               surface-express / feasibility-express / php-tool /
                               surface-php / php-test / php-measure / php-deps /
                               regress-php
    seed/                      6 working Go POI rules + a taint rule w/ fixture
    engine.yaml                pinned Opengrep build
    corpus.yaml                regression corpora by repo+commit (Go regress:
                               caddy, filebrowser, gotify, memos, shiori; Python
                               regress: pip, borg, with scope paths; Java regress:
                               remoting, stapler (stapler also, with jinja, a
                               bundled-rule baseline); JS regress: pm2, verdaccio,
                               growthbook, the last two also Express's, with
                               their `express:` major; PHP regress: freshrss,
                               cacti, with scope paths);
                               under corpus/
    docs/specs/                the design — the idea in full
    docs/ENGINE-NOTES.md       every measurement behind the design
    docs/DECISIONS.md          decisions taken, and alternatives rejected
    docs/TOOLING.md            tools/ reference + the feed.py record schema
    docs/BUILD.md              how to obtain/build the engine
    docs/BASELINES.md          numbers to regress against
    docs/plans/python-map/     Phase 5 plan (C-rows) and per-slice evidence
    docs/plans/python-surface-gaps/  the 3.10–3.15 surface widening (D24 amendment)
    docs/plans/java-map/       Phase 6 plan (C-rows) and per-slice evidence (D25)
    docs/plans/js-map/         Phase 7 plan (C-rows) and per-slice evidence (D26)
    docs/plans/express-map/    Phase 8 plan (C-rows) and per-slice evidence (D27)
    docs/plans/php-map/        Phase 9 plan (C-rows) and per-slice evidence (D28)

## The engine is a dependency, not part of this repo

`engine.yaml` pins Opengrep 1.30.0 at commit
`43622ac0bd991ed85b0de359f0b626241194c26f`. No published Opengrep release is that
commit, so build it from source with `docs/BUILD.md`, which has the procedure
and the gotchas that will otherwise cost you an hour.

The tools use `$OPENGREP_BIN` first, then a sibling checkout at
`../opengrep/bin/opengrep`, then an `opengrep` on `PATH` (with a `note:` on
stderr). **Never edit the engine checkout from here.**

Before moving the pin, run corpus regression. Upstream behaviour has been
observed to change silently — see the duplicate-class-name bug in
`docs/ENGINE-NOTES.md`.

## Always scan with these flags

    --taint-interfile --taint-interfile-depth=-1 \
    --dataflow-traces --output-enclosing-context

Reasons, all measured:

- Default mode resolves 3 of 14 propagation mechanisms.
- A depth cap silently under-reports; `-1` removes it. (The default *does* warn,
  unlike dropped dispatch edges, which are silent.)
- `--output-enclosing-context` anchors each point to its enclosing function —
  100% resolution on caddy, and without it a point is much less usable.
- Python, Java and JavaScript scans (`SCAN_FILES=…`) also pass `--timeout 0`: the default
  5 s per-rule timeout silently dropped `builtins.str.format` points on a borg
  file (C72, ENGINE-NOTES §9a).

`tools/scan.sh` sets all of these; prefer it over calling the binary directly.

`--metrics` **does not exist**; telemetry was stripped from the fork. Do not use
`--no-rewrite-rule-ids`: it silently drops findings when bare rule ids collide
(jinja 97 → 94).

**Do not filter points by confidence.** These are places to look, not findings.
Rule-declared confidence travels as a prior in the record. See `DECISIONS.md`
D4 — `tools/curate.sh` was deliberately removed for this reason.

## Working agreements

- Everything claimed in a doc here should be something that was *measured*.
  If you add a number, say how you got it.
- Prefer patterns over taint for map entries. That is the whole design bet.
- The role/facet vocabulary in `schema/roles.yaml` is **closed**. A new facet
  needs at least two languages exhibiting it. `role` stays at eight.
- `coverage.json` must distinguish `excluded` (reviewed, reason recorded) from
  `unreviewed` (nobody looked). Collapsing those produces a vanity number.
  Completeness is per **symbol** (D12).
- Classify with the rules in `schema/roles.yaml` (label the effect, not the
  constructor; a response body is `network`; …) — they encode the mistakes that
  broke the first proof of concept.
- A recall claim cites `tools/recall.py` (oracle) or `tools/floor.py` (the
  lint-suppression floor, formerly `gosec_recall.py`).
- **Recall cannot see a wrong label.** A type-correct point with the wrong
  meaning (an OUTBOUND request's headers labelled inbound) scores as a hit.
  Read the `source-sink` list after every change that adds points.
- **Regenerate every input before comparing.** A "17 functions only the
  bundled rules flag" came from stale records; regenerated, it was 0.
- **A script that reports success on zero work is worse than one that
  crashes.** `test-rules.sh`, `validate.py`, `generate.py`, `floor.py`
  refuse empty input (`floor.py --allow-empty` prints `0/0 (no markers in
  scope)` instead); keep it that way for new tools.
- Anything carried over from exploration is *run*, not assumed. git has no
  trailing comments (`corpus/   # …` in `.gitignore` matched nothing).
- When a new language starts, compare against its bundled Opengrep rules: for
  Go it found three real gaps in an hour (closures without an anchor, package
  `unsafe` missing from the surface, `StdinPipe` wrongly excluded).
- Engine and shell traps (zsh word-splitting, `--help` needs `col -b`, import
  patterns match by path prefix, path-glob anchoring) are in
  `docs/ENGINE-NOTES.md` §5 and §9; Python's (typed metavariables only on
  annotations, the 5 s rule timeout, two-way imports) in §9a.

## Current state

Phases 1–9 done: 1–4 for Go, 5 for Python, 6 for Java, 7 for JavaScript/TypeScript,
8 for its Express framework map, 9 for PHP (below).

Released publicly on 2026-12-27 as OpenSemantic Maps, under Apache-2.0
(`LICENSE`, `NOTICE`).
- **Repository:** `github.com/ppcavalcante/opensemantic-maps`.
- **Platform:** macOS arm64 only; Linux is a later release.
- **Engine:** stock Opengrep 1.30.0, built from source at the pin
  (`docs/BUILD.md`). The project ships no engine binary.
- **Check:** a fresh clone of the first release commit passed `make check`.
  It passed `make regress` with the scan limits raised (Known limits Java (l)),
  and its summary equalled, line for line, the one measured on the development
  checkout.
- **Releases since:** they changed `README.md` only.

Phases 1–4 done for Go (2026-09-22). `maps/go.yaml` classifies every one of
the 10,303 stdlib symbols — 1,116 mapped, 9,187 excluded with reasons, 0
unreviewed — into 1,135 rules. Ten framework maps (gorilla mux/websocket, jwt,
chi, gin, echo, grpc, gorm, sqlx, httprouter; D19, D22) cover 2,558 more
symbols, all reviewed. Measured against a go/types oracle on five corpora, map
alone: caddy 93.9% recall / 100% precision, filebrowser 99.6% / 100%; with the
per-project overlay (D21) the stdlib map reaches 97.5–100% on all five, the
framework maps 97–100% except jwt on filebrowser (80%) (`docs/BASELINES.md`).
Labelling precedent is D18 and D22.

Remote: the public repository `github.com/ppcavalcante/opensemantic-maps`.

Phase 5 done for Python (2026-09-26, D24; plan and evidence in
`docs/plans/python-map/`). The surface was widened on 2026-09-29
(`python-surface-gaps`, D24 amendment; plan and evidence in
`docs/plans/python-surface-gaps/`). `maps/python.yaml` now classifies every
one of the 23,134 surface symbols — 2,266 mapped, 20,868 excluded, 0
unreviewed — into 2,511 rules.
- The surface is typeshed in mypy 2.3.1: the union of Python 3.10–3.15 on
  linux/win32/darwin, each item with its `added=`/`removed=` range. It also
  holds the private (`_x`) module-level functions and variables of public
  modules.
- That added 738 ids to the earlier 22,396, which all stay. The 738 are 337
  3.15 additions, 274 ids removed from live modules in 3.11–3.14 and 127
  `_`-named ids.
- Against the mypy oracle, which still checks at 3.14 only
  (python-surface-gaps C6), map alone:
  pip 92.3% recall / 93.2% precision, borg 93.4% / 91.3%; `source-sink` 18 and
  34 functions (`docs/BASELINES.md`). None of this changed with the widening.
- pip and borg use only ids decided in the first, blind entry set, so they
  cannot confirm the labels decided after it. That includes the 68 entries the
  widening added, none of which fires on either corpus.

Phase 6 done for Java (2026-10-08, D25; plan and evidence in
`docs/plans/java-map/`). `maps/java.yaml` classifies every one of the 50,240
surface symbols — 1,726 mapped, 48,514 excluded, 0 unreviewed — into 1,986
rules.
- The surface is the union of JDK releases 8–27, read from the pinned Homebrew
  OpenJDK 27's `ct.sym`. `JavaMap.java surface` runs once per release, and
  `build/surface_java.py` merges the runs. Each item carries its
  `added=`/`removed=` range, and overloads collapse into one name per method.
- Against the javac oracle at release 27 (`JavaMap.java oracle`, with jars from
  reviewed locks), map alone: remoting 98.4% recall / 100.0% precision, Stapler
  97.5% / 100.0%.
  - The `@SuppressFBWarnings` floor is 34/39 and 10/25.
  - `source-sink` gives 10 and 1 functions, each read by hand
    (`docs/BASELINES.md`).
- The bundled-rule cross-check finds 0 in-scope JDK names the map cannot
  classify (java-map slice-19.md).
- The user confirmed each classification slice's judgement calls before the
  next slice (C84, C85, C87–C91, C93–C95, C97 and C98). One correction was applied, C98.
- Neither corpus uses the SQL, naming, JMX/management/JFR/prefs, `java.lang.foreign`,
  desktop or incubator APIs. Those labels
  are checked by fixtures and probes only (Known limits Java (k)).

Phase 7 done for JavaScript/TypeScript (2026-10-21, D26; plan and evidence in
`docs/plans/js-map/`). `maps/javascript.yaml` classifies every one of the
17,120 surface symbols — 950 mapped, 16,170 excluded, 0 unreviewed — into
1,005 rules, each for both `typescript` and `javascript`.
- The surface is Node.js's built-in modules and every global Node provides,
  web-standard ones included, as the union of Node 22, 24 and 26. It is read
  from `@types/node` 22.20.5, 24.19.1 and 26.6.4 and TypeScript 6.0.3's lib
  by `jsmap.js surface`, and merged by `build/surface_javascript.py`. The DOM,
  Deno and Bun are later maps.
- Recall is against the TypeScript oracle (`jsmap.js oracle`, with
  dependencies from reviewed npm locks). **+overlay decides** (C114): the
  per-project overlay of D21, built from the oracle's own facts, so not
  independent of it.
  - +overlay: pm2 98.4% recall / 100.0% precision, verdaccio 95.8% / 99.8%.
  - Map alone: pm2 98.1%, verdaccio 80.1%. 65 of verdaccio's 99 map-alone
    misses are express handlers' `req`/`res` (`docs/BASELINES.md`).
  - The floor is 0/0 on both: neither has a security lint marker in scope.
  - `source-sink` gives 66 and 1 functions (+overlay), each read by hand.
- The bundled-rule cross-check finds 0 in-scope names the map cannot
  classify (js-map slice-24.md, re-run in slice-25.md).
- The user confirmed each classification slice's judgement calls before the
  next slice (C130, C132, C134, C136, C140, C141, C143, C146–C148), with no
  correction.
- Neither corpus uses tls, http2, quic, dgram, dns, sqlite, Web Crypto, most
  of crypto, the decompressors, `v8`, `node:test` or `async_hooks`. Those
  labels are checked by fixtures and probes only (Known limits JavaScript (i)).

Phase 8 done for Express (2026-11-11, D27; plan and evidence in
`docs/plans/express-map/`). `maps/javascript-ext-express.yaml` classifies every
one of the 394 Express surface symbols — 126 mapped, 268 excluded, 0
unreviewed — into 128 rules, each for both `typescript` and `javascript`,
with ids under its own stem (`poi-javascript-ext-express-…`).
- The surface is the union of Express 4.x and 5.x: `@types/express` 4.17.25
  and 5.0.6 with `@types/express-serve-static-core` 4.19.9 and 5.1.3, plus the
  names the typings lack from the express release sources. It is read by
  `jsmap.js surface --express` and merged by `build/surface_express.py`, with
  the Node surface as its base: members Express inherits from Node are rows
  with `bases=` into it, carrying their Node parents' labels. Express's
  middleware packages are later maps.
- Two bars decide (express-map C29, C43), on verdaccio (Express 5) and
  growthbook (Express 4, `packages/back-end/src`): +overlay recall over every
  use of a mapped Express name, and the map alone over the uses in the shapes
  it claims (inline handlers on an app or router it reaches, Express-typed
  parameters, chains on them, the `express` module and its makers).
  - +overlay: verdaccio 97.4% (261/268), growthbook 98.9% (3,025/3,059).
  - Claimed map-alone: verdaccio 98.9% (185/187), growthbook 99.8% (874/876).
  - Total map alone, reported: 69.0% and 28.6%. Uses through a project's
    own alias of an Express type or a project wrapper carry the rest; the
    overlay reaches them.
  - The 65 Express-handler `req`/`res` uses the Node map alone missed on
    verdaccio (C9): 61/65 with the overlay, 19/21 claimed map-alone.
  - The floor is 0/0 on both. `source-sink` gives 6 and 40 functions
    (+overlay), each read by hand (`docs/BASELINES.md`).
- The bundled-rule cross-check finds 0 in-scope names the map cannot
  classify (express-map slice-11.md).
- The user confirmed each classification slice's judgement calls before the
  next slice (C95–C98), the cross-check (C102) and completion (C103), with no
  correction. Four
  departures from the Go precedent are among them: `send` as html-render,
  `use` as an entrypoint, `json`/`urlencoded` as deserialize, and the option
  types' members excluded (D27).
- growthbook's scan took 2,040.0 s of its own 3,600 s limit in slice 12's
  witness of record (2,886.2 s in the slice's own run; C91). The watch was
  closed in slice 12 on the measured value, with no cost fix (the user
  confirmed, express-map C103); it is carried as Known limits Express (j).

Phase 9 done for PHP (2026-12-01, D28; plan and evidence in
`docs/plans/php-map/`, measured in
`docs/plans/php-map/evidence/slice-17.md`). `maps/php.yaml` classifies every
one of the 6,016 surface symbols — 1,099 mapped, 4,917 excluded, 0
unreviewed, in 73 packages — into 1,305 rules.
- The surface is PHP 7.4–8.6 with every extension and SAPI that shipped with
  it (a reviewed table maps 199 stub directories to modules), the
  superglobals and predefined variables, the stream URLs and transports, and
  the call-like constructs (`eval`, `include`, backticks, `echo`, `print`,
  `exit`). It is read from the phpstorm-stubs inside the pinned
  `phpstan.phar` 2.3.5 (commit `f690ff36`) by `tools/oracle/php/stubs.php`,
  through the jailed launcher, and written by `build/surface_php.py` with the
  committed construct, stream, removal and `path=` tables. Frameworks and PECL
  extensions are later maps.
- Recall is against a PHPStan 2.3.5 oracle (an extension of ours, run jailed
  by Homebrew php 8.5.12; no corpus or package code runs), with Cacti's
  dependencies from a reviewed lock. **+overlay decides** (C5), not
  independent of the oracle (D21).
  - +overlay: FreshRSS 94.4% (3982/4216), Cacti 100.0% (9710/9711).
  - Map alone: FreshRSS 93.8%, Cacti 99.9%. 233 of FreshRSS's 260 map-alone
    misses are `echo` sites in files the engine parses partially or that hold
    a list with an empty slot.
  - The phpcs floor is 0/0 on both: neither has a marker from the reviewed
    key list. `source-sink` gives 34 and 248 functions, map alone and
    +overlay alike, each read by hand in slices 8–15 (`docs/BASELINES.md`).
- The bundled-rule cross-check over `php/lang` finds 0 in-scope names the map
  cannot classify (php-map slice-16.md).
- The user confirmed each classification slice's judgement calls before the
  next slice (C142–C149), the cross-check's (C150) and completion (C152),
  with no correction.
  C150 records a `sanitizer/escape-shell` facet (PHP's `escapeshellarg`,
  Python's `shlex.quote`) as a follow-up, with no schema change.
- Neither corpus uses IMAP, SOAP, FTP, `mail`, mysqli, pgsql, oci8, odbc, dba,
  sodium, most of openssl, XSLT, XMLReader, XMLWriter, tidy, the `Dom\`
  classes, `compact`, the mb regex functions, enchant or pspell. Those labels
  are checked by fixtures and probes only (Known limits PHP (j)).
- The re-pin of the php-src construct, stream and removal tables at the 8.6
  GA, which Gate 2 required before classification, was not done; the user
  left it a follow-up (php-map C151; Known limits PHP (k)).

`seed/` holds the exploration-phase rules. The inventory rules are now
superseded by `maps/go.yaml` and can be deleted per D9; the taint rule
(`cmdi-from-request`) is not, and is the only remaining reason to keep `seed/`.

### Next

**C# is next** (express-map C100, C101): PHP was chosen after Express and is
done (Phase 9, D28); C# comes after it, as its own Software Factory plan.

The other options, not yet chosen:

1. **Python follow-ups.** (a) A third pinned Python corpus that uses ids
   decided after entry-set-1 (networking, XML, archives), so those labels are
   measured, not only fixture-checked. (b) Python framework maps (Flask,
   Django, FastAPI, requests, SQLAlchemy; Gate 1 C1), same loop as Go's.
   (c) The Gate-3-level shape fixes in Known limits (a)–(c). (d) Done
   2026-09-29 (`python-surface-gaps`): the removed members and private names
   the bundled-rule comparison named are in the surface and classified. The
   cross-check's in-scope names missing from the surface went 8 → 0
   (`docs/BASELINES.md`, "Python surface: 3.10–3.15 union"). What is left of
   Known limits (d) is not reached by a surface change.
2. **More Go frameworks**, same loop: pin surface → classify → fixtures →
   pinned corpus → `make regress` → read the hits. Candidates: fiber (not
   net/http-based), pgx, go-redis, aws-sdk-go-v2 s3, cobra/urfave (cli-arg).
3. **Map-only recall of framework request objects.** `c.Request().Body` (echo)
   and `c.Request.Body` (gin) reach `net/http.Request` only via the overlay.
   Letting the stdlib map's constructor index span framework surfaces would
   need an exception to the own-import guard.
4. **Java follow-ups.** (a) A third pinned Java corpus that uses JDBC, JNDI,
   XML, JMX, the foreign-memory, desktop or incubator APIs, so the labels of
   slices 10 and 12–18 that neither
   remoting nor Stapler reaches are measured, not only fixture-checked.
   (b) Java framework maps, the Servlet API first: its request is the source
   Stapler's request-driven sinks lack (Known limits Java (k)), then Spring.
   (c) Generator forms for Known limits Java (e)–(f): implicit lambda
   parameters, `var` from a call, same-package shadowing. Each changes
   `build/lang/java.py`'s measured forms.
   (d) The open label questions: `RowSet.setDataSourceName` against C98, and
   the getResourceAsStream asymmetry (Known limits Java (h), (i)).
5. **JavaScript follow-ups.** (a) Framework maps after Express (done,
   Phase 8): Express's middleware packages, each its own map (body-parser,
   cookie-parser, multer, express-session, cors, helmet; express-map C1), got,
   pino, and the browser DOM map (js-map C1). (b) A third
   pinned corpus that uses tls, http2, the crypto KDFs, signatures and keys,
   sqlite or zlib decompression, so those labels are measured, not only
   fixture-checked (Known limits JavaScript (i)). (c) Generator forms for
   Known limits JavaScript (c): an options literal's keys
   (`rejectUnauthorized: false`), a regular-expression literal's `.test`, and
   the slot assignment. Each changes `build/lang/javascript.py`'s measured
   forms. (d) The open label question `fs/promises.FileHandle.writer`
   (Known limits JavaScript (d)).
6. **Express follow-ups.** (a) A cost fix to `build/lang/javascript.py`'s
   Express forms, red first, before a busier machine or a larger role takes
   growthbook's scan past its 3,600 s limit (Known limits Express (j)).
   (b) Generator forms the user left unordered (express-map C97, C98): an
   options literal's keys (shared with 5 (c)), a handler signature form, and
   the `RESERVED` spellings of `express.static`. (c) A corpus that uses the
   labels only fixtures check: `express.static`, `download`, `jsonp`,
   `render`, `location`, `write` (Known limits Express (g)).
7. **PHP follow-ups.** (a) The `sanitizer/escape-shell` facet (php-map C150):
   it meets `roles.yaml`'s two-language bar with PHP's `escapeshellarg` and
   Python's `shlex.quote`, `shlex.join` and `pipes.quote`, not
   `escapeshellcmd`; a schema change that revalidates every map. (b) The 8.6
   GA re-pin of the php-src tables (Known limits PHP (k); php-map C151). (c) PHP framework maps (Laravel, Symfony, WordPress,
   Doctrine) and PECL extensions, each its own map (php-map C1). (d) A third
   pinned corpus that uses the labels only fixtures check (Known limits PHP
   (j)). (e) Generator forms: a producer form for a static factory with
   `returns=` (slice-14.md Limits 2), a `pattern-not` for the two engine
   representations (slice-8.md Limits 1), a D18.8 `match:` entry for an
   option constant (`CURLOPT_SSL_VERIFYPEER`; php-map C145), and a handler
   signature form shared with Express 6 (b).

The working loop that produced Phase 4 and the framework maps, one commit per
group: list unreviewed → classify with reasons → `make generate` → `make check`
→ `make regress` → hand-read every new `source-sink` hit → commit.

### Known limits

- `feed.py` flags `_test.go` and `testdata/` as tests; helper packages such as
  caddy's `caddytest/` are not, and show up in composition. The engine skips
  `test/` directories by default; `recall.py --scan` sets those sites apart.
- Overlay facts are per package or per file: a name that is a `*sql.Tx` in one
  function and an interface in another function of the same file gets none
  (most of memos' remaining 2.5%).
- memos type-checks with 79 package errors; its oracle sites are partial.
- Cross-language facet drift (design §12 Q3) did not bite in Phases 7–9:
  the JavaScript, Express and PHP maps use the vocabulary unchanged (no commit
  to `schema/roles.yaml` since Phase 4). The spec's example, JS's DOM, belongs
  to the later browser map. PHP found one facet two languages now exhibit,
  `sanitizer/escape-shell`, left as a follow-up (php-map C150).

Python ((a)–(h) carried to slice 22 and not fixed, evidence in
`docs/plans/python-map/evidence/`; (i)–(k) accepted with the 3.10–3.15
surface, evidence in `docs/plans/python-surface-gaps/evidence/`):

- (a) Method-constructor branches are name-only (C44/C76): a generic name
  binds an unrelated receiver. pip `_dists.py:191` `….joinpath(…).iterdir()`
  on a `pathlib.Path` is labelled `zipfile.Path.iterdir` (slice-17.md).
- (b) C76's self-assignment guard also suppresses a rebind from the same
  receiver (`p = q.resolve(p.read_text())`); 0 sites lost (slice-14.md).
- (c) The `open()` constructor reaches `typing.IO` members even for a literal
  binary mode (pip `req_uninstall.py:635/643`: right meaning, wrong id;
  slice-21.md).
- (d) Surface gaps. Two remain:
  - `__import__`: dunders are not items (slice-18.md).
  - turtle's import-time `turtle.cfg` read: the stub declares no reader
    (slice-20.md).

  Resolved on 2026-09-29 by the 3.10–3.15 surface (`python-surface-gaps`):
  - Members removed from live modules are items: `ssl.wrap_socket`,
    `ssl.match_hostname` and `urllib.request.URLopener`.
  - Private functions with a public role are items:
    `ssl._create_unverified_context` and the `_create_default_https_context`
    hook.
  - `hashlib.scrypt` is an item, since typeshed's `hashlib.__all__` lists it
    from 3.15 (mapped crypto/kdf).

  Out of scope by design: private modules (`_thread.start_new_thread(...)`),
  and Python 2 or pre-3.10 names such as `os.popen2`.
- (e) Label inconsistencies not reconciled (C67 keeps earlier decisions):
  `zipimport.zipimporter.get_data` lacks its siblings' sink/file-read
  (slice-18.md); the `unicode_escape`/`raw_unicode_escape` IncrementalDecoder
  `decode` gets no point (slice-19.md); stale "provisional until slice N"
  notes on seed entries (slice-17.md).
- (f) `mailcap.findmatch` process-exec rests on the classifier's recall, not
  on the source (slice-17.md).
- (g) The per-rule scan cost on a quiet machine is not measured; wall time
  followed load up to 423 s, 23.5% of `SCAN_SECONDS` (slice-19.md, slice-22.md).
  Before java-map slice 6, `make check` could fail a rule test under heavy
  load, because `tools/test-rules.sh` passed no `--timeout 0`. A pair that
  passed when rerun alone failed on load, not on a defect (python-surface-gaps
  slice-2.md). Since java-map slice 6 (C39), every rule test runs with
  `--timeout 0` under `RULE_TEST_SECONDS`, and a timeout is a FAIL.
- (h) Each slice's "Judgement calls to confirm" were kept as classified and
  remain unconfirmed:
  - python-map slices 13 and 15–21;
  - python-surface-gaps slice-3.md (12 calls) and slice-4.md (10 calls).
  - Open for the user: slice-4 call 3. `ssl._create_unverified_context` is
    labelled config/tls only, although it passes `certfile`/`keyfile` to
    `load_cert_chain`, for which `ssl.wrap_socket` carries sink/file-read and
    crypto/key-material.
  - Slice-4 call 6 also flags the committed `xml.sax.make_parser` exclusion:
    `parser_list` picks modules to import.
- (i) Some objects are split over unlinked duplicate ids. No build lists one
  id among the other's spellings, so they stay separate items (Gate 3 Least
  confident 2; slice-2.md record 6).
  - There are 14 such ids: `zipfile.CompleteDirs`,
    `_typeshed.wsgi.ErrorStream`/`InputStream` and `_ctypes._CField`, with
    their members.
  - `asyncio.windows_events.WindowsProactorEventLoopPolicy` and its 2 members
    are a further case (N5).
  - Each is classified like its twin.
- (j) C8 records only a module-level item's defining fullname as its
  private-module spelling. Re-export bindings inside private modules are not
  spellings: 228 at 3.14 linux, e.g.
  `importlib._bootstrap_external.FileFinder` (slice-2.md record 7).
- (k) `added=`/`removed=` follow the folded lineage (C20), not the id's own
  history (slice-2.md record 8).
  - 71 committed ids are affected, e.g. `typing.Never` has no `added=3.11`.
  - No consumer reads these fields.

Java (Phase 6, D25). Each item's measurements are in the Limits sections of
`docs/plans/java-map/evidence/slice-N.md`:

- (a) Surface rows that merge things Java keeps apart:
  - java-map C66: 72 collapsed method names are `static-mixed` (some overloads
    static), and the generator emits both the static and the typed forms
    (`grep -c static-mixed coverage/java-api-surface.txt`).
  - java-map C67: 16 ids whose release range has a gap (8u backports, e.g.
    `MGF1ParameterSpec.SHA512_224`) keep one unbroken `added=`/`removed=`
    range. No consumer reads these fields.
  - java-map C68: 17 field and method pairs with one name share one `method`
    row with both `returns=` and `type=`, and get both forms.
- (b) Untested or engine-side gaps:
  - The class-wins half of `Index.closer` is untested (slice 5 limit 1, in
    slice-5.md "Limits carried forward"): its mutant survives, and losing it
    would give `DatagramChannel.close` two labels.
  - PartialParsing files (slice-6.md Limits carried forward, item 2): a NUL in a comment, with a method
    whose name holds a format character, makes the engine report
    `PartialParsing` and emit 0 points for the whole file. feed has nothing to
    count.
- (c) Typed-only misses on chains. 569 entries are `via: [typed]` (slice-8.md
  calls 32–33), so a call reached only through a chain gets no point:
  - `SSLContext.getInstance("TLS").init(…)` and `Pattern.compile(r).matcher(s).matches()`;
  - 6 of remoting's 12 `Matcher.matches` sites (slice-16.md);
  - `Logger.getLogger(n).log(…)`, among remoting's misses (slice-15.md).
- (d) Name-only chain matches. A kept chain form matches any producer of the
  JDK producer's name. For example, Camel's `context.getRegistry().lookup(n)`
  gets `java.rmi.registry.Registry.lookup`'s sink/net-outbound and
  sink/deserialize (slice-14.md Limits 1). This can create a co-location but
  not hide one. Precision is 100% on both corpora.
- (e) Shadowing the guards do not see. The guards cover `java.lang` namesakes in
  the surface, and subpackage and nested twins (T49–T51). These still get JDK ids
  (slices 12–18 Limits 1):
  - a same-package class under an on-demand import;
  - a single-type import of an unrelated package beside an on-demand one;
  - a project type named like a `java.lang` type (slice-10.md Limits 8).

  On a guard or sanitizer entry, such a point can drop a function from
  `sink − guard` or `sink − sanitizer`.
- (f) Lambda and `var` recall loss.
  - Implicit lambda parameters, and `var` locals set from a method call, are
    untyped.
  - A handler written as `createContext("/", e -> …)` gets no request sources
    (slice-9.md Limits 5).
  - Spring's `JdbcTemplate` lambdas get no sink or source (slice-13.md Limits 2).
  - Class and interface entries match constructors, anonymous classes and an
    explicit `super(…)` only (C32). Remoting's named trust-all
    `X509ExtendedTrustManager` classes give no config/tls point; their
    installation calls do (slice-11.md Limits 4).
- (g) Inherited-field typing. A field declared in a project class in another
  file has no type the engine sees. Stapler's `Facet.LOGGER` uses are misses
  for that reason (slice-15.md Limits 2).
- (h) Judgement calls, confirmed by the user with their costs (C84, C85,
  C87–C91, C93–C95, C97 and C98). Each slice's `### Judgement calls` names
  the cost. Some examples:
  - Collapsed overloads label unconnected sockets: 3 `new Socket()` points on
    remoting (slice-9.md Limits 3).
  - XXE hardening switches are excluded, so `parse − hardening` cannot be asked
    (C89).
  - Every mapped Java Sound entry (the 29 `AudioSystem`/`MidiSystem` provider
    lookups and three one level out) is code-eval (C95).
  - HTML in Swing labels is unlabelled (C95).
  - `RowSet.setDataSourceName` stays sink/net-outbound only (C91), although its
    lookup reaches the decode that C98 now labels on `DirContext.search`.
- (i) The getResourceAsStream asymmetry. `Class`, `ClassLoader` and `Module`
  resource lookups are excluded as the program's packaged data (slice-9.md
  call 24, C85). Python maps `pkgutil.get_data` and Go maps `io/fs.FS.Open`
  as sink/file-read, and a bundled Spring rule treats these lookups as
  path-traversal sinks (slice-19.md Limits 8).
- (j) Release-specific claims rest on fetched sources or documentation. Only
  JDK 27 is installed, so none of these was run:
  - the removed modules (`java.xml.ws`, `java.corba`, MLet, the applet API);
  - the incubators;
  - jdk8u, jdk-11 and jdk-23 behaviour;
  - C98's "ungated in jdk-11".

  See slice-12.md, slice-14.md, slice-15.md, slice-17.md, slice-18.md and
  slice-19.md, Limits.
- (k) What recall cannot see. Neither corpus uses SQL, CORBA/RMI/naming
  (C98's two labels included), slice 15's management packages
  (`java.util.prefs`, JMX, `java.lang.management`, `com.sun.management`,
  `jdk.jfr`), slice 10's `java.lang.foreign`, desktop or incubator packages
  (slice-13.md, slice-14.md, slice-15.md, slice-17.md and slice-18.md
  Limits). Those labels are checked
  by fixtures and probes only. The servlet request is outside the JDK surface,
  so Stapler's request-driven sinks have no source beside them
  (slice-10.md Limits 6).
- (l) The time watch. `FIXTURE_BUDGET` is 20,000,000 (C92). The slowest
  rule-test file took 138.60 s in slice 18, against C92's 200 s and C83's 300 s.
  `make regress-java` took 808.84–1,092.99 s in slices 17–19, against C75's 1,200 s
  bound, on a shared machine.
  In slice 20, `RULE_TEST_SECONDS=300 make check` took 3,808.39 s, and
  `make regress-java` took 1,140.40 s (95% of the bound). `uptime` after the
  regress read 5- and 15-minute load averages of 12.12 and 13.25
  (java-map slice-20.md). A role that grows further needs the
  budget lowered again.
  The release's fresh-clone run (2026-12-26) hit the limit:
  - remoting's scan passed `SCAN_SECONDS` (1,800 s) twice, at load averages
    of 13–17;
  - with `SCAN_SECONDS=5400 SCAN_SECONDS_growthbook=5400`, `make regress`
    passed in 5,438 s, with the same summary;
  - on the same 20 of remoting's 187 files, two builds of the pin took 342 s
    and 612 s at similar load. So the machine's load, not the engine,
    explains the timeouts.

  The README says how to raise the limit.

JavaScript (Phase 7, D26). Each item's measurements are in the Limits sections
of `docs/plans/js-map/evidence/slice-N.md`; slice-25.md lists every carried
limit by the C-row that owns it.

- (a) The deciding recall leans on the oracle.
  - +overlay recall is not independent of the oracle, whose facts build the
    overlay (D21's cost, TJS27; js-map C111, accepted in js-map C114). Map
    alone, verdaccio is 80.1%. Credit is per line, not column.
  - Facts are per file and by name: a name declared twice with no shared owner
    gets none (js-map C107).
  - Sites an entry's `skip_literal` gives no point leave the denominator, 482
    on pm2 and 4 on verdaccio, printed as `skipped literal` (js-map C121).
- (b) Receivers the map does not reach (js-map C98; js-map C140).
  - No point on a receiver with no producer in the file: a parameter, a field,
    a project function's result, an `await` of a promise-returning maker, a
    method's result in a chain, or a function re-exported by a project module.
  - Listener and callback parameters are reached only when the function is
    written inline in the maker or `.on(…)` call on a made holder.
- (c) Forms no generator writes (js-map C133; js-map C146; js-map C36;
  js-map C45).
  - An options literal's keys (`https.get(u, {rejectUnauthorized: false})`,
    sqlite's constructor options), dynamic `import()`, `util.format.apply`.
  - A regular-expression literal's `.test(s)`: pm2 16 of 22 and verdaccio 9
    of 10 sites get no sanitizer point, so `sink − sanitizer` over-reports
    where a literal regex guards a sink (pm2 `PM2IO.js:372`'s `SUDO_USER`).
  - Computed property access, and function values (`.map(Number)`).
  - Oracle forms: some destructuring targets give no site, and `super()` takes
    the declaring class's id. The engine skips `.mts`; neither corpus has one.
- (d) Labels with a known cost, each confirmed by the user except the
  open `FileHandle.writer()` question (js-map C134;
  js-map C141; js-map C143; js-map C147; js-map C148; js-map C95).
  - `process.env.X = v` is a source point, and the var form starts at a bare
    `process`.
  - Readline input is ipc whatever its stream. `os.homedir()`/`tmpdir()` carry
    no env source, and node's own diagnostics channels are unlabelled.
  - `fs/promises.FileHandle.writer()`'s writes have no point while its reads
    do (open, js-map C147). Generic streams, `pipe` and the `once`/`on` helpers have none, and the
    decompression bomb is in the notes only.
  - The global Web Crypto object gets no point without a crypto import, while
    `crypto.subtle.*` on any binding named `crypto` does.
  - quic handler slots are excluded. An `IncomingHttpHeaders` holding a
    client's response gets source/http-request.
  - `http.IncomingMessage.headers` and `event:data` carry both
    source/http-request and source/network.
- (e) Name-based, file-wide guards (js-map C33). A parameter or local that
  shadows an imported name, a local `process`, a global shadowed by a
  same-named import, and an aliased named import still match. A file that
  imports `console` gives a console call up to three points. The typed form
  needs an import of the module.
- (f) Inherited rows were decided with their parents' labels and are checked by
  validate's C34 (2). `DiffieHellmanGroup` has no `bases=`, so its labels are
  carried by hand (js-map C34).
- (g) Anchors (js-map C47). A point takes the innermost function, so a source
  in `outer` and a sink in its callback are two functions, and `source-sink`
  misses them. A file listed under two case variants is not refused, and a
  non-UTF-8 file can drift a column.
- (h) The cross-check's 0 does not cover instance members of an unbound
  receiver (105 unread). It reads regex values only from a plain alternation,
  and does not follow `type=` (js-map C149).
- (i) What recall cannot see (js-map C7; js-map C38).
  - Neither corpus uses tls, http2, quic, dgram, dns, sqlite, `vm` beyond
    `runInThisContext`, `worker_threads.Worker`, Web Crypto, the KDFs,
    signatures and keys, the decompressors, `v8`, `node:test` or
    `async_hooks`. Those labels are checked by fixtures and probes only.
  - Neither has a lint marker in scope, so the floor is 0/0.
  - verdaccio's 67 framework-typed sites are all map-alone misses, and 10
    remain missed with the overlay. Express's own members are outside the
    Node surface; the Express map (Phase 8) covers them.
- (j) The time watch (js-map C128). `rules/javascript/` is 559,144 lines and
  17 MB. In slice 25, `make regress-javascript` took 388.0 s, with scans of
  152.7 s (pm2) and 197.8 s (verdaccio), 11.0% at most of `SCAN_SECONDS`
  (1,800 s). `JS_REQUIRED=1 make check` took 8,645.8 s (144 min). The load
  average went from 5.54 to over 21 during the regress (js-map slice-25.md).
  No value went over 50% of its limit: rule-test pairs through slice 23
  (23.87 s; no rule changed after it), scans through slice 25. The event and
  handed forms grew the scan cost fastest (slice-18.md Limits 7).

Express (Phase 8, D27). Each item's measurements are in the Limits sections
of `docs/plans/express-map/evidence/slice-N.md`; slice-12.md lists every
carried limit by the C-row that owns it.

- (a) The map alone reaches the claimed shapes only (express-map C29;
  express-map C43).
  - A use through a project's own alias of an Express type or a project
    wrapper gets no point map alone; the overlay reaches it. Total map alone
    is 69.0% on verdaccio and 28.6% on growthbook, against claimed
    map-alone 98.9% and 99.8%.
  - Also unclaimed: a handler on an unannotated parameter, a destructured
    parameter, a union annotation, an app imported from another module,
    `app.router`, a route kept in a variable, a router a project function
    returns, and `Pick<Request, …>` (growthbook: 7 misses even with the
    overlay).
- (b) Forms no generator writes on a claimed shape (express-map C31): a
  three-member intersection, a chain of two calls (growthbook's 2 claimed
  misses), an optional-chain call, a rest or destructured handler parameter,
  and `next(err)`. The guards are by name, as JavaScript (e): a parameter named
  `express` or `Router` still counts as the import. `express.static` under a
  renamed import or destructuring gets no point (the generator's `RESERVED`
  skip).
- (c) Option keys and registrations (express-map C98).
  - Cookie attributes (`httpOnly: false`), `RouterOptions` and the `headers`
    of `sendFile`/`download` are options-literal keys, with no point
    (JavaScript (c)).
  - The `express.json`, `urlencoded` and `static` points are registrations in
    the set-up function, never in a handler: `source ∩ sink` never joins them,
    and `sink − sanitizer` lists each one.
  - The `static` label does not tell express4's dot-directory exposure (a
    probe on 4.21.2 served `/s/.git/config`) from express5's refusal; only its
    note does.
- (d) Entrypoints mark registrations, not handlers (express-map C97). A
  function-level join of entrypoint with source, sink or guard finds nothing
  for Express. `use` is an entrypoint, against D22. Handler types and
  `NextFunction` are excluded: the generator has no signature form.
- (e) Labels with a known cost, each confirmed by the user (express-map C95;
  express-map C96).
  - `headers` and `event:data` keep `source/network` beside
    `source/http-request`, for the C9 credit.
  - `send` is html-render whatever its argument, and `json` is excluded
    whatever Content-Type was set. `stream.pipe(res)` writes get no point.
- (f) Sites recall cannot credit (express-map C38; express-map C55;
  express-map C19).
  - A write to a source property (`req.url = …`) is a site no rule matches: 4
    of the 65 C9 rows, so the C9 lines stop at 61/65 and 19/21.
  - Declaration merging moves the oracle's id: verdaccio's `$RequestExtend`
    `query` (3 over-matches) and cookie-parser's `cookies` on growthbook (2).
  - With the overlay, one use can carry an Express and a Node point,
    `--by-origin` `mixed`.
- (g) What recall cannot see (express-map C5; express-map C1; express-map C2;
  express-map C44; express-map C26).
  - Most labels have 0 oracle sites on both corpora (every sink slice 8
    added, 51 of slice 9's 57 new rules, `express.static`): fixtures only.
    The floor is 0/0 on both.
  - growthbook calls body-parser directly, outside the surface, so it has no
    deserialize point. The Express 4 sources the classification slices read
    are 4.21.2, not 4.22.3 (the supplement was read from 4.22.3's `lib/express.js` and
    `lib/application.js`, whose sha256 `build/surface_express.py` pins).
  - growthbook's `AnalyticsExplorationModel.ts` is not scanned and
    `Mixpanel.ts` parses partially. The Node map's growthbook line (60.5% /
    64.2%) is reported, not investigated.
- (h) The cross-check's 0 is over its readings (express-map C20;
  express-map C102): binding by arity misses handlers passed by name, destructured or `...`
  parameters and class methods, and regex values are rule-wide. The hardening
  limits are accepted: a raw rule id on stderr, unverified trees, js-map's
  quadratic `NAMED_REQUIRE` (about 20 minutes at worst), no
  `GIT_CONFIG_NOSYSTEM` test.
- (i) Found by the reads, not followed up (express-map C4): five
  observations worth a security look, in six verdaccio and growthbook
  functions, each withheld pending disclosure to its project;
  `docs/BASELINES.md` (Express, Read by hand) lists the functions.
- (j) The time watch (express-map C91). growthbook's scan took 2,040.0 s in
  slice 12's witness of record (load averages 5.04/8.47/10.63 right after the
  regress) and 2,886.2 s in the slice's own run (8.39/13.69/18.57), against
  its own 3,600 s limit, after 1,986.4, 2,028.5, 1,991.4 and 2,872.6 s in
  slices 7–10. Identical rules gave 1,991.4 to 2,886.2 s; end-of-run load did
  not explain slice 10's jump, and a cause is not measured. The watch was
  closed in slice 12 on the measured value, with no cost fix (express-map
  C103). With the same rules, php-map slice 17's witness measured 3,089.4 s
  (85.8% of the limit; load 8.86/13.29/19.91 at the start), the longest yet. Its peak RSS is 19 GB (slice-5.md), and `--mem-mb` is not
  enforced on macOS. `rules/javascript-ext-express/` is 128 rules and 15.9 MB.
  A role that grows, or a busier machine, needs a cost fix to the Express
  forms (express-map C76).

PHP (Phase 9, D28). Each item's measurements are in the Limits sections of
`docs/plans/php-map/evidence/slice-N.md`; slice-17.md lists every carried
limit by the slice and C-row that own it.

- (a) The deciding recall leans on the oracle (php-map C5 (2); C26; C133;
  C130; C42).
  - +overlay recall is not independent of the oracle, whose facts build the
    overlay (D21). Facts are per file and by name, and a right point on a
    receiver the oracle cannot type scores as an over-match (Cacti's 7
    `SQLite3` points; slice-12.md).
  - A fact selects every member of a class, overrides included: 91 of
    FreshRSS's 92 +overlay over-matches are `Minz_Pdo`'s own `prepare`,
    `exec` and `query` (slice-4.md, slice-5.md Limits 2).
  - Test files leave the base on both sides (453 FreshRSS sites), and so do
    constant-path includes (`skipped literal` 80 and 971). C78 (9):
    `define('ROOT', $_GET['r']); include ROOT . '/x.php'` gets no point and no
    oracle site.
- (b) Receivers the map alone does not reach (php-map C24; C44; C64; C69). A
  project subclass of a surface class gets its class point on the `extends`
  line and its calls only through the overlay (FreshRSS's 23 `PDOStatement`
  misses). Also: a `foreach` value, a static factory's result (18 entries,
  slice-14.md Limits 2), a project function's result, an unqualified nullable
  or union parameter, a spread argument, a class-constant chain, a static
  property, `$phar['x']`, dynamic dispatch, and an untyped `Randomizer`
  (slice-2.md Limits 5; slices 10–13 Limits). The overlay's pattern misses
  `$this -> db`, a multi-line chain and `?->` (slice-4.md Limits 4).
- (c) Forms (php-map C135; C46; C71; C143–C149).
  - `FORMS` is `literal/literal/guards-off`: a method or qualified function
    written in another letter case gets no map-alone point, and a project
    function or class named like a built-in gets the built-in's point
    (slice-6.md Limits 2, 7). No rule carries the class guard, so C85's guard
    size limit does not arise.
  - No form reads an argument's value: a header's name, an open mode, an
    option or attribute constant (`CURLOPT_SSL_VERIFYPEER`, `verify_peer`), a
    fetch mode, a cipher or algorithm, a libxml flag, `allowed_classes`, a
    regex's anchoring. A D18.8 `match:` entry could read a literal; none is
    written (slices 9–15 Limits).
- (d) Over-reports by name or form (php-map C41; C78 (4); C127; C142).
  `$argv` is matched by name, while `global $argv;` and `$argv ??= …` are
  sites no form matches; `$GLOBALS` writes have no point (slice-8.md Limits 2,
  3). A `path=` method name (`open`, `load`) gets a stream point on any
  receiver (slice-12.md Limits 7). `K.<type>` can equal a method anchor
  `K.Foo`. The constructor-local branch still matches after reassignment.
- (e) Engine-side (php-map C63; C81; C142; C28). A `PartialParsing` file loses
  its points: 231 of FreshRSS's 2,492 `echo` sites. A list with an empty slot
  drops every `echo` point in its file, with no error. `echo B'x'` stops
  later `echo` points, and `<?= $a, 'b' ?>` is a parse error. `(expr)(…)` in
  a file whose text holds `call_user_func` is a `call_user_func` point, and a
  first-class callable `f(...)` a `Closure::fromCallable` point, both wrong in
  meaning (slice-8.md Limits 1). `echo` of a variable holding a literal is a
  point. `.inc` files are not scanned (ENGINE-NOTES §9c).
- (f) Labels with a known cost, each confirmed by the user (php-map
  C143–C150).
  - `header` is sink/redirect on every call; output through `exit`/`die`,
    output buffers and `fwrite` to the output has no point.
  - `popen`/`proc_open` output is not a source; `curl_setopt` is excluded;
    `mail` is process-exec on every call.
  - Bound values are not escape-sql, so all 79 of FreshRSS's sql functions
    stay on `sink − sanitizer`.
  - Raw signature checks are crypto only; every generator is crypto/rng.
  - The decoders are sinks with no source; `preg_match` is an allowlist
    whether anchored or not.
  - The numeric coercions clear a function by presence (in 39 of the 59 Cacti
    functions they alone clear, the coerced value reaches no sink), and casts,
    `is_*`, `ctype_*` and `in_array` give no point.
  - The stat family is excluded, though `phar://` deserialized metadata on a
    stat in PHP 7.x (slice-16.md).
- (g) Questions with no facet or no handler (php-map C145; C146; C148; C150).
  LDAP injection and escaping, XPath, XML through `writeRaw`, a regex built
  from input, shell escaping (`escapeshellarg` excluded until C150's facet)
  and a `$_SESSION` write. A SOAP server's handlers get no entrypoint and no
  source; the registration does, as Express (d).
- (h) The oracle's own gaps (php-map C67; C88; C128; C62). A stream site is a
  direct operand only; a URL through a local, a `define()` or another file's
  constant is counted `stream-wider`, not scored (0 on both corpora).
  Backed-enum `->value` and `jsonSerialize()` are counted `overrides-builtin`.
  Calls in unreachable code, trait methods every user overrides, first-class
  callables and callable strings give no site (slice-3.md Limits).
- (i) The cross-check's 0 is over its readings (php-map C30; C150): Python's
  `re` reads a name-position regex, readings are textual and rule-wide, and a
  regex naming a receiver variable reads an absent name (slice-16.md Limits).
- (j) What recall cannot see (php-map C5; C20).
  - Neither corpus uses IMAP, SOAP, FTP, `mail`, mysqli, pgsql, oci8, odbc,
    dba, sodium, most of openssl, XSLT, XMLReader, XMLWriter, tidy, the `Dom\`
    classes, `compact`, the mb regex functions, enchant or pspell; 90 of slice
    8's 135 mapped ids have no site. Those labels are checked by fixtures and
    probes only.
  - Ids absent from the pinned 8.5.12 (IMAP, oci8, xmlrpc, enchant, pspell,
    50 crypto functions) rest on the stubs' documentation, and PHP 7.4 was not
    run.
  - Neither corpus holds a reviewed phpcs marker, so the floor is 0/0.
  - A function read in an earlier slice was not re-read when a later one
    added points to it (C105).
- (k) The surface's tables and the pins (php-map C14; C43; C40; C70; C78
  (1)). `constructs.tsv`, `streams.tsv` and `removals.tsv` cite the pinned
  8.5.12 and research-1.md; the re-pin to php-src at the 8.6 GA that Gate 2
  required before classification was not done, a departure from C14 the
  user accepted as a follow-up (php-map C151). The phar's signature was checked once,
  at pin time, against a key tied to PHPStan only through its GitHub bot.
  Accepted Low hardening: `PHP_LOCK`/`PHP_ORACLE` from the environment, the
  sha256 check and the use as separate steps, unbounded name resolution in a
  direct `phpdeps.py fetch` (slice-1.md Limits 1, slice-5.md Limits 6–11).
- (l) The time watch (php-map C137; C140). Cacti's scan has its own 3,600 s
  limit. In slice 17's witness of record, `make regress-php` took 328.35 s,
  with scans of 72.7 s (FreshRSS) and 146.3 s (Cacti), at a load of 20.51
  right after; slices 12–15's witnesses read 46.1–200.9 s and 75.4–290.2 s.
  Slice 17's values are under 5% of their limits; the highest in slices
  12–15 was 11.2% (FreshRSS's scan, slice 14). The synthetic every-row map took
  1,110.4 s on Cacti (slice-6.md). `make check` took 8,575.85 s in slice 16's witness of record.
  `rules/php/` is 1,305 rules, 87,878 lines and 3.1 MB.
- (m) Found by the reads, not followed up (php-map C5 (3)): findings in
  Cacti and FreshRSS functions, each withheld pending disclosure to its
  project; `docs/BASELINES.md` (PHP, Read by hand) lists the functions.

### Loose ends (the user's call)

- `../opengrep` has a modified `.gitignore` and untracked `lab/ lab2/ myrules/
  curated/ targets/ scan-results/` — nothing needed; do not delete unasked.
- `seed/`: see above. `pyrightconfig.json` with `extraPaths: ["build"]` would
  silence editor noise about `from common import …`.

### The test for any design decision

The justification is that intersecting labelled points finds the places worth
reading — on caddy and filebrowser every `source ∩ sink` function was read by
hand: admin API, file server, FastCGI transport, the lines maintainers marked
`nolint:gosec`, filebrowser's command-execution handler (its CVE site). If a
decision would make that intersection harder — free-form labels, dropping
enclosing context, filtering by confidence, untyped receivers that make every
function contain a "sink" — it is the wrong decision.

Roadmap and rationale: `docs/specs/2026-09-22-semantic-maps-design.md`.
Decisions and rejected alternatives: `docs/DECISIONS.md`.
