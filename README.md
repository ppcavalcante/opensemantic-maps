# OpenSemantic Maps

**Semantic API maps for Opengrep: labelled inventories of where a Go, Python,
Java, JavaScript/TypeScript or PHP program takes input, does something
irreversible, and checks things. Each map classifies every symbol of its API
surface, and states the recall measured on its pinned corpora. Points guide
review; they assert no defect.**

OpenSemantic Maps is independent of the Opengrep project. It uses Opengrep as
its engine, and neither ships nor endorses an Opengrep build.

When you land in an unfamiliar codebase and have to reason about its security,
the first questions are structural:

- Where does untrusted data enter?
- Where does the program execute, write, query or send something?
- Where are the checks, and what do they guard?

Bug-finding tools answer a different question: *"is this pattern a bug?"* They
are incomplete in a way you cannot measure, because you never learn what they
did not look at. This project builds the **map** instead of the verdict. For
each language it enumerates the API surface and classifies every symbol. Every
point found in a scanned codebase is then labelled with a role and anchored to
its enclosing function. The output asserts no defect.

```text
maps/<lang>.yaml ──build/generate.py──▶ rules/<lang>/poi-<role>.yaml ──opengrep──▶ labelled points
(the artifact)                           (a build output)                           joined per function
```

## Why a map and not a rule pack

A rule pack grows by accretion, so it cannot tell you what it covers. A map is
an **enumeration**:

- every symbol of the language's API surface is either **mapped** (labelled)
  or **excluded** with a written reason;
- a coverage report distinguishes *excluded* (reviewed) from *unreviewed*
  (nobody looked) and never merges the two into one percentage.

That matters because the useful questions are intersections: `source ∩ sink`,
`sink − sanitizer`, `entrypoint − guard`. An intersection is only as sound as
the less complete of its two sides.

## Status

Every symbol of each surface below is reviewed: none is unreviewed. Symbol
figures come from `coverage/*-coverage.json`; rule counts from
`grep -c '^- id:'` on each `rules/<map>/*.yaml`.

| Map | Surface | Symbols | Mapped | Excluded | Unreviewed | Rules |
|---|---|---:|---:|---:|---:|---:|
| Go standard library (`maps/go.yaml`) | go1.25 and package `unsafe` | 10,303 | 1,116 | 9,187 | 0 | 1,135 |
| Go frameworks (`maps/go-ext-*.yaml`): gorilla mux/websocket, golang-jwt, chi, gin, echo, grpc, gorm, sqlx, httprouter | the module versions in `coverage/go-ext.yaml` | 2,558 | 592 | 1,966 | 0 | 630 |
| Python standard library (`maps/python.yaml`) | typeshed in mypy 2.3.1, Python 3.10–3.15 | 23,134 | 2,266 | 20,868 | 0 | 2,511 |
| Java (`maps/java.yaml`) | the JDK, releases 8–27 | 50,240 | 1,726 | 48,514 | 0 | 1,986 |
| JavaScript and TypeScript (`maps/javascript.yaml`) | Node.js 22, 24 and 26: built-in modules and globals | 17,120 | 950 | 16,170 | 0 | 1,005 |
| Express (`maps/javascript-ext-express.yaml`) | Express 4.x and 5.x | 394 | 126 | 268 | 0 | 128 |
| PHP (`maps/php.yaml`) | PHP 7.4–8.6, with the extensions and SAPIs that shipped with it | 6,016 | 1,099 | 4,917 | 0 | 1,305 |

These maps compile to 8,700 Opengrep rules.

Recall is measured against a type-checking oracle for each language, which
lists every site the type checker resolves to a mapped symbol, on corpora
pinned by commit in `corpus.yaml`. *Map alone* is the rules as generated. The
per-project *overlay* (D21) adds path-scoped rules derived from the same
oracle's type facts, so only the map-alone figures are independent of the
oracle. Every figure is from `docs/BASELINES.md`, which says how each was
measured.

| Corpus | Map | Oracle | Recall, map alone | Recall, +overlay | Precision |
|---|---|---|---:|---:|---:|
| caddy | Go stdlib | `go/types` | 93.9% | 97.6% | 100% (+overlay) |
| filebrowser | Go stdlib | `go/types` | 99.6% | 100% | 100% (+overlay) |
| gotify | Go stdlib | `go/types` | 89.3% | 100% | 98.5% (+overlay) |
| memos | Go stdlib | `go/types` | 73.7% | 97.5% | 100% (+overlay) |
| shiori | Go stdlib | `go/types` | 82.6% | 99.5% | 100% (+overlay) |
| pip | Python stdlib | mypy 2.3.1 | 92.3% | — | 93.2% |
| borg | Python stdlib | mypy 2.3.1 | 93.4% | — | 91.3% |
| remoting | Java | javac, release 27 | 98.4% | — | 100.0% |
| Stapler | Java | javac, release 27 | 97.5% | — | 100.0% |
| pm2 | Node.js | TypeScript 6.0.3 | 98.1% | 98.4% | 100.0% |
| verdaccio | Node.js | TypeScript 6.0.3 | 80.1% | 95.8% | 99.8% |
| verdaccio | Express | TypeScript 6.0.3 | 98.9% claimed, 69.0% total | 97.4% | 98.5% / 99.0% |
| growthbook | Express | TypeScript 6.0.3 | 99.8% claimed, 28.6% total | 98.9% | 99.8% / 99.8% |
| FreshRSS | PHP | PHPStan 2.3.5 | 93.8% | 94.4% | 100.0% / 98.2% |
| Cacti | PHP | PHPStan 2.3.5 | 99.9% | 100.0% | 100.0% / 99.9% |

Where a row gives two precision figures they are map alone / +overlay; one
figure is +overlay where the column says so, and otherwise holds for every run
of that row. For Express, *claimed* is the map alone over the uses in the
shapes it claims to reach (inline handlers on an app or router it reaches,
Express-typed parameters, chains on them, the `express` module and its makers);
*total* is over every use, including those through a project's own alias of an
Express type or a project wrapper, which the overlay reaches.

Each map's plan and per-slice evidence are under `docs/plans/`: `python-map/`,
`python-surface-gaps/`, `java-map/`, `js-map/`, `express-map/`, `php-map/`.
The design choices are `docs/DECISIONS.md` (D24–D28 for the languages after
Go), and the known limits of each map are in `CLAUDE.md`.

## Requirements

This release supports **macOS arm64 only**: every measurement and pin was taken
there, and the optional suites use Homebrew's paths under `/opt/homebrew`.
Linux is a later release.

- `git`, `make`, `bash` and `jq`.
- Python 3.11–3.14. The Makefile uses `python3`; when that is outside the
  range, name an interpreter that is in it with `make PYTHON=<interpreter>`,
  for example `make PYTHON=python3.13 check`. An interpreter outside
  3.11–3.14 is refused before `.venv` is created.
- The Opengrep engine, built from source at the pinned commit (next section).
- Network on first use: GitHub for the engine, opam.ocaml.org for its build,
  and PyPI for this project's Python packages.

## Install

1. **Build the engine.** `engine.yaml` pins Opengrep 1.30.0 at commit
   `43622ac0bd991ed85b0de359f0b626241194c26f`, the commit every number in this
   repository was measured with. Build it from source by following
   `docs/BUILD.md`, which checks out that full SHA and stops unless
   `git rev-parse HEAD` prints `43622ac0bd991ed85b0de359f0b626241194c26f`
   before it fetches the submodules.

   No published Opengrep release is that commit. The v1.30.0 release binary
   and Opengrep's `install.sh` are not the pin: they report the same version,
   1.30.0, so `opengrep --version` cannot tell them apart.

2. **Point this project at it.** Set `OPENGREP_BIN` to the binary you built,
   for example `export OPENGREP_BIN=<the checkout>/bin/opengrep` (see
   `docs/BUILD.md`, step 7). The tools try `OPENGREP_BIN` first, then a
   sibling checkout at `../opengrep/bin/opengrep` (`engine.yaml`'s `bin:`),
   then an `opengrep` on `PATH`.

   An engine found only on `PATH` is used, with one `note:` line on stderr
   that names it and points to `OPENGREP_BIN` and `docs/BUILD.md`. It may not
   be the pin; set `OPENGREP_BIN` to be sure.

   The engine you build is yours to trust: this project ships no Opengrep
   binary and does not check the one you point `OPENGREP_BIN` at.

3. **Run the checks.**

   ```sh
   make check
   ```

   The first `make check` creates `.venv` and downloads its Python packages
   from PyPI (`requirements.txt`, every file hash-pinned, installed with
   `--require-hashes --only-binary=:all:`), and every run needs the engine
   built per `docs/BUILD.md`. It validates the maps, checks that the generated
   rules, fixtures and coverage reports are current, and runs the unit tests
   and every rule's fixtures. It needs no corpus.

## Quick start

Scan a repository with every map's rules, then list the functions where an
external source and a sink meet:

```sh
tools/scan.sh /path/to/repo rules
.venv/bin/python tools/feed.py scan-results/repo.json --root /path/to/repo > poi.jsonl
.venv/bin/python tools/compose.py poi.jsonl source-sink
```

This works as written only if no JavaScript or TypeScript rule fires. On the
first `.js`, `.ts` or other JS/TS point, `feed.py` exits with status 2 and
asks for `--anchors` (below).

For a Python, Java, JavaScript or PHP repository, list its files and scan them
with that language's rules. `SCAN_FILES` mode also removes the engine's
per-rule timeout, which otherwise drops points of the largest rules:

```sh
(cd /path/to/repo && git ls-files '*.py') > scan-results/repo.files
SCAN_FILES=scan-results/repo.files tools/scan.sh /path/to/repo rules/python
```

`feed.py` and `compose.py` then run as above.

### JavaScript and TypeScript: `--anchors`

A JavaScript or TypeScript point takes its enclosing function from the
project's anchor lister, `jsmap.js anchors`, not from the engine, so `feed.py`
needs `--anchors`. The lister runs on the pinned TypeScript, which
`make js-tool` installs under `tools/oracle/javascript/node_modules/`. It must
run with the Homebrew node 26.7.0 the Makefile names,
`/opt/homebrew/Cellar/node/26.7.0/bin/node`. It refuses to start under any
other node, or with an environment variable it does not allow, hence the
`env -i`. The command is the Makefile's: node's memory and stack options, under
`tools/limit.py`'s time and memory bounds (on macOS it prints that `--mem-mb`
is not enforced):

```sh
make js-tool
(cd /path/to/repo && git ls-files '*.js' '*.mjs' '*.cjs' '*.jsx' '*.ts' '*.mts' '*.cts' '*.tsx') > scan-results/repo.files
SCAN_FILES=scan-results/repo.files tools/scan.sh /path/to/repo rules/javascript
mkdir -p scan-results/home
env -i PATH=/opt/homebrew/Cellar/node/26.7.0/bin:/usr/bin:/bin HOME="$PWD/scan-results/home" LANG=C.UTF-8 \
  .venv/bin/python tools/limit.py --mem-mb 8192 --seconds 1800 -- \
  /opt/homebrew/Cellar/node/26.7.0/bin/node --max-old-space-size=4096 --stack-size=4000 tools/oracle/javascript/jsmap.js anchors \
  --tool tools/oracle/javascript --root /path/to/repo --files scan-results/repo.files > scan-results/repo.anchors.tsv
.venv/bin/python tools/feed.py scan-results/repo.json --root /path/to/repo --anchors scan-results/repo.anchors.tsv > poi.jsonl
.venv/bin/python tools/compose.py poi.jsonl source-sink
```

Pass the same `--anchors` file to the every-map scan above when the
repository holds JavaScript or TypeScript. Add `rules/javascript-ext-express`
to the scan for the Express map.

`tools/scan.sh` writes `scan-results/<name>.{json,sarif,md}` (JSON only in
`SCAN_FILES` mode) and always passes the flags this project depends on
(`--output-enclosing-context` and the taint flags). `feed.py` turns findings
into one record per point. Each record carries its role, facet, API, enclosing
function, and a test-file flag. `compose.py` runs the intersections:
`source-sink`, `sink-sanitizer` and `entrypoint-guard`.

## Example: filebrowser

`filebrowser` is one of the pinned regression corpora (`corpus.yaml`); run
`tools/fetch-corpus.sh` (after `make check`) to check it out under `corpus/`.
The figures below were measured on 2026-12-26 at the pinned commit, with
exactly these commands:

```sh
tools/scan.sh corpus/filebrowser rules/go rules/go-ext-*
.venv/bin/python tools/feed.py scan-results/filebrowser.json --root corpus/filebrowser > scan-results/filebrowser.poi.jsonl
.venv/bin/python tools/compose.py scan-results/filebrowser.poi.jsonl source-sink
```

The scan took 3.5 seconds of wall time on a shared Apple-silicon Mac and
reported 544 points in 141 functions. Its output is named after the scanned
directory (`scan-results/<dir>.json`). The five largest groups, and the
command-execution sinks:

| Points | Role / facet |
|---:|---|
| 118 | `source/http-request` |
| 80 | `sink/log-write` |
| 66 | `propagator/format` |
| 41 | `entrypoint/http-handler` |
| 38 | `config/header` |
| 16 | `sink/process-exec` |

`source-sink` narrows those to the 18 functions where an external source and a
sink sit in the same function. One of them is filebrowser's command hook:

```text
auth/hook.go:87 RunCommand
       90  sink       process-exec    os/exec.Command
       91  sink       process-exec    os/exec.Cmd.Env
       91  source     env             os.Environ
       92  sink       process-exec    os/exec.Cmd.Env
       93  sink       process-exec    os/exec.Cmd.Output
```

Each record in `poi.jsonl` carries its role, facet and API. It also records the
enclosing function (`RunCommand`, line 87), which is the key that queries join on:

```json
{"where": {"file": "auth/hook.go", "line": 90, "function": "RunCommand", "function_line": 87, "test": false},
 "labels": {"role": "sink", "facet": "process-exec", "api": "os/exec.Command", "origin": "map"},
 "code": "cmd := exec.Command(command[0], command[1:]...)"}
```

That record is trimmed to its main fields; `docs/TOOLING.md` lists them all.
The other queries are `sink-sanitizer` (add `--facet process-exec` to narrow
it) and `entrypoint-guard`. `--json` gives machine-readable output.
`docs/TOOLING.md` documents every tool and the full record schema.

## Measuring against the corpora

`make regress` reproduces the recall table above on the pinned corpora. After
`make check`, set it up once, then run it:

```sh
tools/fetch-corpus.sh   # the corpora of corpus.yaml under corpus/, each verified at its pin
make oracle-venv        # the hash-pinned mypy of the Python oracle
make java-deps          # the Java corpora's reviewed dependency jars
make js-tool            # the pinned TypeScript and typings of the JS oracle
make js-deps            # the JS corpora's reviewed dependency tarballs
make php-tool           # the pinned phpstan.phar, and a check of the pinned php
make php-deps           # Cacti's reviewed dependency zipballs
make regress            # oracle, overlay, scan, recall, floor and source-sink, per corpus
```

Besides the engine, `make regress` needs the Go toolchain and the Go module
proxy, `proxy.golang.org` and `sum.golang.org`: the Go oracle is built from
`tools/oracle/go` and each Go corpus's modules are downloaded before it is
type-checked. The oracle needs Go 1.26 (its `go.mod` says `go 1.26.0`).
`make regress` sets no `GOTOOLCHAIN`, so Go's default applies: a local Go older
than that (1.21 or later) fetches go1.26.0 through the module proxy and runs it. A
corpus whose `go.mod` asks for a newer Go is handled the same way: memos says
`go 1.27.0`, so its download fetches go1.27.0. `make regress` also needs the
Homebrew openjdk 27, node 26.7.0 (with npm 11.19.0) and php 8.5.12 the Makefile
names by path, and network for GitHub (the corpora, the PHPStan phar, Cacti's
packages), PyPI, Maven Central and repo.jenkins-ci.org, and the npm registry.
On a shared machine the whole run has taken more than an hour; growthbook's
scan alone took 2,040 s of its own 3,600 s limit (`docs/BASELINES.md`). Each
scan stops at `SCAN_SECONDS` (1,800 s; growthbook's at `SCAN_SECONDS_growthbook`,
3,600 s). On a busy machine remoting's scan has passed that limit, so raise it,
for example `make regress SCAN_SECONDS=5400 SCAN_SECONDS_growthbook=5400`; the
limit stops a scan and changes no number.

## Optional test suites

Under `make check` the tests that need an outside tool skip, each with a reason
naming its variable. Each target below sets that variable, so a missing tool
fails instead of skipping. `docs/TOOLING.md` has the same table.

| Variable | Target | Needs |
|---|---|---|
| `GO_REQUIRED` | `make go-test` | the Go toolchain, Go 1.26 (`go 1.26.0` in `go.mod`; not a Homebrew pin), and the Go module proxy |
| `ORACLE_REQUIRED` | `make oracle-test` | `.venv-oracle` from `make oracle-venv`: mypy 2.3.1, hash-pinned from PyPI (no Homebrew pin) |
| `JAVA_REQUIRED` | `make java-test` | Homebrew openjdk 27 at `/opt/homebrew/Cellar/openjdk/27/`, checked against `JAVA_FINGERPRINT` |
| `JS_REQUIRED` | `make js-test` | Homebrew node 26.7.0 at `/opt/homebrew/Cellar/node/26.7.0/bin` (npm 11.19.0), and `make js-tool` |
| `PHP_REQUIRED` | `make php-test` | Homebrew php 8.5.12 at `/opt/homebrew/Cellar/php/8.5.12_1/bin/php`, and `make php-tool` |

## The vocabulary

Eight roles, each with a closed set of facets (`schema/roles.yaml`):

| Role | Meaning | Facets |
|---|---|---|
| `source` | untrusted data enters | `http-request`, `cli-arg`, `env`, `file-read`, `network`, `ipc`, `database`, `deserialized` |
| `sink` | an effect that is hard to undo | `process-exec`, `sql`, `file-write`, `file-read`, `net-outbound`, `deserialize`, `template-render`, `html-render`, `log-write`, `redirect`, `reflection`, `code-eval` |
| `sanitizer` | a value is made safe for one context | `escape-html`, `escape-sql`, `path-normalize`, `allowlist`, `type-coerce`, `encode-url` |
| `propagator` | data passes through, and the label carries | `copy`, `concat`, `format`, `collection` |
| `entrypoint` | a handler the outside world can call | `http-handler`, `cli-main`, `rpc`, `event`, `scheduled` |
| `guard` | a check that controls access | `authn`, `authz`, `csrf`, `ratelimit` |
| `crypto` | cryptographic construction or use | `rng`, `hash`, `cipher`, `kdf`, `signature`, `key-material` |
| `config` | security-relevant configuration | `tls`, `cors`, `cookie`, `header`, `permission` |

The vocabulary is closed on purpose: labels only intersect if both sides are
drawn from one fixed set.

## Working on the maps

```sh
make generate    # after editing maps/: regenerates rules/, tests/*/generated/, coverage/
make check       # the CI contract: needs the engine; no corpus
make regress     # corpus measurement (set up as in "Measuring against the corpora")
```

- `maps/` is the source of truth. **Never hand-edit `rules/` or
  `tests/*/generated/`.** They carry a `# GENERATED` header, and `make check`
  fails if they differ from a fresh build.
- A recall claim cites `tools/recall.py` (the oracle) or `tools/floor.py`
  (the lint-suppression floor: `//nolint:gosec`, `# nosec`,
  `@SuppressFBWarnings`, phpcs markers).
- Recall cannot see a wrong label. After any change that adds points, read the
  `source-sink` list.

`CONTRIBUTING.md` says how pull requests are reviewed; `SECURITY.md` says how
to report a vulnerability privately.

## Repository layout

```text
maps/              the artifact: entries and exclusions per language and framework
schema/            closed role/facet vocabulary and the map schema
build/             validate, generate, coverage, overlays, surface readers; per-language shapes in build/lang/
rules/             GENERATED Opengrep rules
tests/             hand-written fixtures; tests/*/generated/ is GENERATED
coverage/          enumerated API surfaces and per-symbol coverage reports
tools/             scan, feed, compose, recall, floor, corpus fetch and limits; the oracles under tools/oracle/ (go, python, java, javascript, php)
docs/              design, decisions, engine measurements, baselines, tooling, plans
seed/              the exploration-phase rules, and the one taint rule
corpus.yaml        regression corpora, pinned by commit
engine.yaml        the pinned Opengrep commit
```

## Licence

Apache-2.0 (`LICENSE`). `NOTICE` credits the third-party sources the API
surfaces are read from, the corpora quoted in the evidence notes, and MITRE's
CWE.

## Design and background

- `docs/specs/2026-09-22-semantic-maps-design.md`: the design and roadmap.
- `docs/ENGINE-NOTES.md`: the Opengrep measurements that shape the design. The
  pattern engine is strong; the taint engine resolves 3 of 14 propagation
  mechanisms, so the maps rely on pattern matching only.
- `docs/DECISIONS.md`: decisions taken and alternatives rejected.
- `docs/BASELINES.md`: every number above, and how it was measured.
- `docs/TOOLING.md`: each tool and the point record schema.
- `docs/BUILD.md`: building the pinned engine.
- `CLAUDE.md`: orientation for working in this repository.
