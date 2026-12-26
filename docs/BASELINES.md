# Baselines

Measured 2026-09-22 with Opengrep 1.30.0 (`43622ac0b`). These are the numbers
corpus regression compares against. A per-rule count falling to zero means a
rule broke; a count exploding means it over-matches.

Corpora are pinned in `corpus.yaml` and materialised by `tools/fetch-corpus.sh`.

| corpus | repo | commit | scale |
|---|---|---|---|
| caddy | caddyserver/caddy | `c18099a0` | 350 Go files (224 scanned) |
| jinja | pallets/jinja | `5ef70112` | 60 Python files (76 scanned) |
| stapler | jenkinsci/stapler | `794e47992` | 345 Java files (340 scanned) |

---

## Bundled corpus, per language ruleset

No taint flags, `--config rules/<lang>`:

| corpus | ruleset | files | time | findings | errors |
|---|---|---:|---:|---:|---:|
| jinja | python (334 rules) | 76 | 2.7s | 97 | 0 |
| caddy | go (76 rules) | 224 | 5.5s | 78 | 3 warn |
| stapler | java (122 rules) | 340 | 2.2s | 81 | 2 warn |

The warnings are all depth truncation (`the interfile search stopped at depth
3`), i.e. genuine under-reporting, not crashes.

With `--output-enclosing-context` and full taint flags, caddy/go yields **85**.

### Quality of those findings

**stapler, by declared confidence:**

```
80  LOW
 1  (no confidence field)
```

By likelihood/impact: 80 are `LOW likelihood, LOW impact`. The entire result was
self-declared noise.

**caddy, by subcategory:** 62 `audit` / 16 `vuln` / 7 unlabelled.
22 of 85 carried a dataflow trace.

### Curation effect

caddy, `curated/go-MEDIUM` (38 of 76 rule files, confidence ≥ MEDIUM) plus one
custom taint rule, with taint flags:

```
25 findings — 15 MEDIUM confidence, 10 HIGH, 0 LOW
```

vs 78 uncurated. The 53 that disappeared were all LOW confidence.

Top rules surviving: `math-random-used` ×9, `missing-ssl-minversion` ×9,
`cookie-missing-secure` ×3, `filepath-clean-misuse` ×3, `open-redirect` ×1.

Note: curation is right for *direct scanning* and wrong for a high-recall
points-of-interest map. It is recorded here as a measured effect, not a
recommendation for this project.

---

## POI inventory pack — the baseline that matters

`seed/go-poi-inventory.yaml`, six rules, `severity: INFO`, against caddy:

| rule | hits |
|---|---:|
| `poi-trust-boundary` | 113 |
| `poi-untrusted-input` | 59 |
| `poi-outbound-request` | 23 |
| `poi-crypto-material` | 16 |
| `poi-filesystem-write` | 16 |
| `poi-process-exec` | 3 |
| **total** | **230** |

Across **111 distinct functions** in **64 files**, with **100% anchored** to an
enclosing function via `--output-enclosing-context`.

For comparison: the entire bug-oriented Go corpus (76 rules) produced 85
findings on the same target. Six inventory rules produced 2.7× that.

### Composition result — and why it did not hold up

Intersecting `poi-untrusted-input` with the sink rules by enclosing function
yields **4 functions** holding both a source and a sink:

```
modules/caddyhttp/templates/tplcontext.go : funcHTTPInclude   [source, sink, validator]
modules/caddytls/certmanagers.go          : GetCertificate    [source, sink, validator]
modules/caddytls/capools.go               : Provision         [source, sink]
caddytest/caddytest.go                    : initServer        [source, sink]
```

This was first reported as a real SSRF surface in `funcHTTPInclude`. **It is
not.** Re-checked 2026-09-22, reading each function:

- **Three of four** come from one untyped source pattern, `io.ReadAll($R.Body)`,
  matching the body of the *response* to the function's own outbound request.
  Any function that sends a request and reads the answer "intersects".
- **`funcHTTPInclude`** issues no outbound request. `http.NewRequest` only
  builds a value; the function serves it **in-process** via
  `server.ServeHTTP(vrw, virtReq)` (`tplcontext.go:206`). Its "source" is a
  recursion-counter header unrelated to the URI. The function *is* worth a look
  — the included response is then executed as a template — but not for the
  reason claimed.

So: 0 of 4 as claimed. The failure is instructive, and every lesson is now in
the schema: label the call that performs the effect (`effect-not-constructor`),
a response body is `network` not `http-request` (`response-is-network`), type the
receiver, and never let a point intersect itself. See `schema/roles.yaml`.

---

## Generated seed map — Phase 2 baseline

`maps/go.yaml` at the end of Phase 2: 63 entries, **64 rules**, 8 role files.
Scanned on caddy with `tools/scan.sh` (full flag set), 2026-09-22.

| measure | value | how |
|---|---:|---|
| points | 634, 0 errors | `make regress` |
| points without an enclosing function | 3 | package-level `var x = os.Getenv(…)` — correct |
| **recall vs go/types oracle** | **89.7%** (601 / 670 sites) | `tools/recall.py` |
| **precision vs oracle** | **98.2%** (11 over-matches / 626 points) | same |
| **`//nolint:gosec` lines covered** | **34 / 43** | `tools/gosec_recall.py` |
| of which in scope for an API map | 34 / 35 | the other 8: secret-named struct fields, integer overflow, index bounds |

**Where recall is lost** (oracle, per entry): values whose type the engine
cannot see — `net.Conn.Read` 0/3 (conns held in struct fields),
`http.Response.Body` 15/36 (responses from untyped calls),
`http.ResponseWriter.Write` 6/11 (embedded `rw.ResponseWriter.Write`),
`http.Request.URL` 88/105 (requests from type assertions). This is the ceiling
of typed pattern matching, measured, not guessed (ENGINE-NOTES §9).

**Where precision is lost:** a source field matched on the left of an assignment
(`req.Body = …`) — a write, not a read.

**The one in-scope gosec miss:** `fmt.Fprintf(writer, …)` where `writer` is a
`tabwriter` wrapping the ResponseWriter (`browse.go:173`).

### Composition, with the artefacts removed

`tools/compose.py source-sink` (external sources only, no self-intersection,
test files excluded): **7 functions**, each read by hand:

| function | what it is |
|---|---|
| `staticfiles.go` `redirect` | `r.URL.RawQuery` appended to a redirect target — maintainers marked it `nolint:gosec` |
| `caddyconfig/load.go` `handleLoad` | admin API: request body in, `w.Write` out — `nolint:gosec // no XSS here` |
| `admin.go` `handleConfig` | admin config API: URL, headers, body in; response written |
| `cmd/commandfuncs.go` `cmdStart` | `exec.Command(os.Args[0], …)` — self re-exec, `nolint:gosec` |
| `cmd/commandfuncs.go` `cmdRun` | env reads and `net.Dial` co-located, unrelated — coincidence |
| `caddytest.go` `AssertResponseCode` | test helper; a `*http.Request` param that is outbound — label noise |
| `caddytest.go` `validateTestPrerequisites` | test helper — noise |

4 of 7 are places caddy's own maintainers reviewed for security, or its admin
API. Before the query rules, the same map gave 24 functions, 13 of them
`os.ReadFile` intersecting itself. `--all-sources` gives 14.

This is the project's proof of concept now: modest, checked line by line.

---

## The complete Go stdlib map — Phase 4 baseline

`maps/go.yaml` at the end of Phase 4 (2026-09-22): every one of the **10,303**
surface symbols (go1.25 + package `unsafe`) is `mapped` (1,116) or `excluded`
with a reason (9,187); **0 unreviewed, 171 of 171 packages done**. 1,135 rules
(sink 395, crypto 220, source 196, config 127, sanitizer 77, propagator 63,
entrypoint 48, guard 9), each with a passing positive and decoy fixture; 3
`tricky` entries with hand-written fixtures. Measured with `make regress`:

| measure | caddy | filebrowser |
|---|---:|---:|
| points | 2,304 | 503 |
| **recall vs go/types oracle** | **94.1%** (2,256 / 2,398) | **99.6%** (497 / 499) |
| **precision vs oracle** | **99.1%** | **99.8%** |
| `//nolint:gosec` lines covered | 35 / 43 (35 / 35 in scope) | — (none) |
| `source-sink` functions (hand-read) | 23 | 18 |
| scan time, full flag set | 6.1s | 1.9s |

Per-group history (caddy recall): seed 89.7% → G1 89.5% → G2 89.2% → G3
90.1% → G4 90.2% → G5 93.9% → G6 94.1%. Recall rose where generator shapes
were added (chained and package-level constructors, method-chain hops), not
where entries were.

**What the remaining 6% is:** values whose type the pattern engine cannot see —
struct fields (`s.server.Serve`, `rw.ResponseWriter.Write`), type assertions,
package-level vars declared below their use or in another file, and
constructors chained through other constructors (`tar.NewReader(f).Next()`
assigned first). ENGINE-NOTES §9 has each case.

### Against the bundled Go rules (76 rules, same scans)

| measure | bundled | map |
|---|---:|---:|
| caddy points / functions | 85 / 61 | 2,304 / 605 |
| filebrowser points / functions | 34 / 25 | 503 / 138 |
| filebrowser functions flagged ONLY by bundled | — | 0 |
| caddy gosec-reviewed lines | 12 / 43 | 35 / 43 |
| scan time caddy (bundled uses taint) | 20.5s | 6.1s |
| bundled findings with a map point on the same line | — | caddy 56/85, filebrowser 32/34 |

The bundled findings without a map point on the line, all read: bug patterns
that are not API constructs (`shared-url-struct-mutation` ×11,
`hidden-goroutine`); findings on an **import** line where the map points at
every call site in the same file instead (`math-random-used` ×9 — 13 call-site
points; `import-text-template` ×4); one `unsafe` block using a pattern the map
does not cover; `dangerous-command-write` (the map points at `StdinPipe()`,
the rule at the later `.Write`); `websocket-missing-origin-check`
(gorilla/websocket — third-party, no ext map yet).

The two are complementary: the bundled rules give verdicts and taint traces the
map deliberately does not; the map gives an inventory ~20× larger, labelled,
composable, with a measured coverage number, in a third of the time.

---

## Framework maps — first four (2026-09-22)

Surfaces pinned in `coverage/go-ext.yaml`; every symbol reviewed (0
unreviewed) in each. Measured on filebrowser with `make regress`:

| map | symbols | mapped | recall | precision |
|---|---:|---:|---:|---:|
| gorilla/mux v1.8.1 | 76 | 8 | 100% (36/36) | 97.3% |
| gorilla/websocket v1.5.3 | 76 | 11 | 100% (3/3) | 100% |
| golang-jwt/jwt v5.3.1 | 166 | 33 | 80% (4/5) | 100% |
| go-chi/chi v5.3.1 | 182 | 46 | — (caddy imports chi only indirectly) | — |

gorilla/mux recall was 8.3% before the `via: import` shape (D19).

---

## Framework maps, round two, and the per-project overlay (2026-09-22)

`make regress` over five pinned corpora (`corpus.yaml`). "map" is the committed
rules alone; "+overlay" adds the per-project overlay (D21), whose facts come
from the same oracle — so only the "map" column is independent evidence.
Sites in files the engine never read (its default ignores skip `test/`) are
set apart, not counted as misses (`recall.py --scan`).

| corpus | map | oracle sites | recall: map | recall: +overlay | precision (+overlay) |
|---|---|---:|---:|---:|---:|
| caddy | go (stdlib) | 2,403 | 93.9% | 97.6% | 100% |
| filebrowser | go (stdlib) | 499 | 99.6% | 100% | 100% |
| filebrowser | gorilla/mux | 36 | 100% | 100% | 97.3% |
| filebrowser | gorilla/websocket | 3 | 100% | 100% | 100% |
| filebrowser | golang-jwt | 5 | 80% | 80% | 100% |
| gotify | go (stdlib) | 197 | 89.3% | 100% | 98.5% |
| gotify | gin v1.12.0 | 158 | 100% | 100% | 100% |
| gotify | gorm v1.31.2 | 106 | 100% | 100% | 100% |
| memos | go (stdlib) | 1,681 | 73.7% | 97.5% | 100% |
| memos | echo v5.3.1 | 37 | 97.3% | 97.3% | 97.7% |
| memos | grpc v1.83.1 | 114 | 100% | 100% | 100% |
| memos | golang-jwt | 12 | 100% | 100% | 100% |
| shiori | go (stdlib) | 783 | 82.6% | 99.5% | 100% |
| shiori | sqlx v1.4.0 | 98 | 49.0% | 100% | 100% |
| shiori | httprouter v1.3.0 | 12 | 100% | 100% | 100% |

caddy's stdlib precision rose from 99.1% to 100% in the same change: read
fields no longer match assignment targets, and the oracle now reports
`unsafe.Pointer`/`unsafe.Add` and methods promoted through unexported types.

Before the name-matching rules of D22, echo measured **64.3%** precision on
memos (one route, two labels; `Echo.Add` on `w.Header().Add`; `Echo.FileFS` on
`c.FileFS`). Before the own-import guard, gotify's zerolog `log.Fatal()` matched
the stdlib `log.Fatal` rule. Before the overlay honoured `via`, memos' webhook
sender and OAuth user-info call showed outbound request headers as inbound
sources — recall did not see it; reading the hits did.

**Why caddy's +overlay figure dropped from 99.9% to 97.6%:** typed-only entries
(Request's source fields) no longer take identifier facts. The oracle counts
every `*http.Request` field read, outbound requests included; the map
deliberately does not call those inbound.

Composition with every map (`source-sink` / `source-sink-calls`, functions):
caddy 23 / 18, filebrowser 18 / 13, gotify 5 / 6, memos 9 / 4, shiori 27 / 13.
Read by hand among the new ones: gotify `UploadApplicationImage`
(`ctx.FormFile` → `SaveUploadedFile`; the saved name is generated, only the
allowlisted extension survives) and memos `serveUserAvatar` (`c.Param` selects
a user whose stored data URI is written with `c.Blob` under its own content
type, allowlisted). Most of shiori's 27 are CLI commands (`fmt.Scanln`
confirmation prompts, `source/ipc`, next to file and log writes).

---

## The Python stdlib map — Phase 5 baseline (2026-09-26)

`maps/python.yaml` at the end of Phase 5 (D24). The surface is the typeshed
bundled in mypy 2.3.1: Python 3.14 on linux, win32 and darwin, plus the 28
modules the surface marks `removed=` (3.11–3.13: the 26 the plan names, `binhex`
and the private `_msi`) (`coverage/python-api-surface.txt`, `coverage/python-coverage.json`):

| symbols | mapped | excluded | unreviewed | modules done |
|---:|---:|---:|---:|---:|
| 22,396 | 2,198 | 20,198 | **0** | 642 / 642 |

2,439 rules, 5,454,683 bytes (sink 1,241, source 654, propagator 160,
sanitizer 103, config 103, crypto 99, entrypoint 76, guard 3; `grep -c '^- id:'`
and `wc -c` on `rules/python/*.yaml`), each with a passing generated fixture;
72 entries keep `via: import` (`grep -c 'via:.*import' maps/python.yaml`).
Measured with `make regress` against the mypy oracle, corpora pinned in
`corpus.yaml` (`docs/plans/python-map/evidence/slice-22.md`):

| measure | pip `892d13b3` | borg `0dd454d7` |
|---|---:|---:|
| files in scope | 163 | 108 |
| points | 1,357 | 1,420 |
| **recall vs mypy oracle** | **92.3%** (1,236 / 1,339) | **93.4%** (1,268 / 1,358) |
| **precision vs oracle** | **93.2%** (92 over-match) | **91.3%** (123 over-match) |
| function values (not scored) | 16 | 6 |
| counted apart: `any` / `removed-module` / `dunder` / `private-name` | 740 / 17 / 64 / 12 | 2,743 / 0 / 37 / 2 |
| `# nosec` lines covered | 0 / 0 (no markers in scope) | 15 / 28 (54%) |
| `source-sink` functions | 18 | 34 |
| scan: wall / user CPU | 85.67 s / 503.05 s (load 47–60) | 181.04 s / 778.67 s (load 57–60) |

The other counted categories are 0 on both. File counts, counted suffix and
`# nosec` line are unchanged since `evidence/slice-12.md`; the last two were
re-read from slice 22's output with `tools/recall.py` and `tools/floor.py`.

**Scan time follows machine load, not the rules.** The highest wall time in
slices 12–22 was 423 s, 23.5% of `SCAN_SECONDS` (borg, slice 19, load 50–150).
User CPU is steadier — from 1,041 to 2,053 rules it grew 1.45× on pip and 1.42×
on borg (`evidence/slice-19.md`) — but inflates under contention too: in slice
21 it fell 10% on pip while the rules grew 12% (`evidence/slice-21.md`). Load
stayed between 17 and 205 at the recorded scans of slices 15–22, so the per-rule cost on a quiet
machine is **not measured** (`evidence/slice-22.md`).

**C48 reductions (slice 22).** Two `via: import` entries were below 90%
precision at ≥ 10 points and are now `[ctor, typed]`. Recall lost:

| entry | pip found | borg found | borg over-match |
|---|---:|---:|---:|
| `io.BufferedIOBase.read` | 4 → 4 | 13 → 12 | 35 → 4 |
| `logging.Logger.info` | 54 → 54 | 16 → 12 | 10 → 0 |
| TOTAL | 1,236 → 1,236 | 1,273 → 1,268 (93.7% → 93.4%) | |

Every remaining `via: import` entry with ≥ 10 points is at ≥ 90% (lowest: pip
`re.Pattern.search` 90.9%).

**What the remaining 7% is** (misses read in `evidence/feasibility-2.md`):
receivers no shape claims — attributes, `self`/`super()`, operator results
(`Path(p) / name`), loop variables, an `await`-ed constructor, pip's own
`getLogger` wrapper, `Popen` assigned inside `try:` (6 pip sites,
`evidence/slice-13.md`) — and borg's two-way `zstd` import (6 rows, C73).

**What the corpora cannot confirm.** Every id pip and borg use was decided in
entry-set-1 (slice 7); slices 13 and 15–21 each record that the corpora use
none of their ids. So these figures measure the shapes and entry-set-1's
labels; later labels are checked only by fixtures and `go.yaml` citations
(`evidence/slice-15.md`).

**Read by hand.** Each slice's new points, and in slice 12 every WRITE-role
point in the `source-sink` lists:

| slice | site | label | reading |
|---|---|---|---|
| 12 | pip, borg: `sys.stdin`/`stdout`/`stderr` (13 points) | `subprocess.Popen.stdin`, `CompletedProcess.stdout`/`stderr` | wrong: the `import` branch of a generic name; `import` dropped in slice 13 |
| 13 | pip `wheel.py:274` `console = console.copy()` on a dict | `pathlib.Path.copy` | wrong: invented a `source-sink` function; gone with C76 (slice 14) |
| 17 | pip `utils/unpacking.py:254` `tar.extractall(…)` | `tarfile.TarFile.extractall` | right (oracle: `any`, so scored as over-match) |
| 17 | pip `metadata/importlib/_dists.py:191` `….joinpath("scripts").iterdir()` | `zipfile.Path.iterdir` | wrong id and meaning: the receiver is a `pathlib.Path` (C76 name-only limit) |
| 18 | pip `locations/_distutils.py:58` `d.parse_config_files()` | `distutils.dist.Distribution.parse_config_files` | right (oracle: `removed-module`) |
| 21 | pip `req/req_uninstall.py:635`, `:643` `fh.writelines(…)` on `open(…, "wb")` | `typing.IO.writelines` | right meaning, wrong id (oracle: `io.IOBase.writelines`) |
| 22 | borg `archiver/__init__.py:172`, `:503` `logging.getLogger(…).info(…)` | `logging.Logger.info` | right; the oracle agrees |

The `source-sink` function sets (pip 18, borg 34) were identical from slice 14
to slice 22. Reproduce: `make oracle-venv` once, then `make regress`.

### Against the bundled Python rules (2026-09-27)

The bundled corpus is `tests/semgrep-rules/python` at `f0a382de`: 366 rule
definitions whose `languages` include python, in 334 files. It was scanned on
the same file lists (`SCAN_FILES=scan-results/<c>.files`, through symlinks
named `<c>-bundled` so the output does not overwrite the regress JSON), then
passed through `feed.py`. The map points are the slice 22 regress output.

| measure | bundled | map |
|---|---:|---:|
| pip points / functions | 114 / 74 | 1,339 / 530 |
| borg points / functions | 124 / 80 | 1,414 / 479 |
| bundled findings with a map point on the same line | — | pip 27/114, borg 30/124 |
| functions flagged ONLY by bundled | — | pip 33, borg 33 |
| scan wall / user CPU (bundled at load 36–41) | pip 28.1 s / 73.2 s, borg 52.8 s / 178.5 s | pip 85.7 s / 503.1 s, borg 181.0 s / 778.7 s |

**Every bundled finding without a map point on its line was read.** Most are
correctness and maintainability rules, not API constructs:
`is-function-without-parentheses` accounts for 76 on pip and 79 on borg, and
`string-concat-in-list`, `no-strings-as-booleans`, `pass-body-fn`,
`string-is-comparison`, `return-not-in-function`, `useless-inner-function`,
`baseclass-attribute-override` and `arbitrary-sleep` the rest. The
security-relevant ones are covered by the map elsewhere, or are not stdlib:
- `use-defused-xmlrpc` ×3 (pip) and `use-defused-xml` ×2 (borg) fire on
  **import** lines. The map points at the calls in the same files: pip's
  `xmlrpc.client.ServerProxy` (`commands/search.py:76`) and
  `Transport.parse_response`, sink/deserialize (`network/xmlrpc.py:53`); borg's
  `pyexpat` `XMLParserType.Parse`, sink/deserialize (`webdav.py:197`).
- `use-defusedcsv` (pip `wheel.py:734`) fires on `csv.writer(...)`. The map
  labels the effect, `_csv.Writer.writerows`, one line later (L735).
- `dangerous-subprocess-use-tainted-env-args` (borg `legacy/remote.py:240`)
  anchors on the argument line. The map's `subprocess.Popen` point is on the
  call line, L239.
- `logging-error-without-handling` ×5 (borg) calls borg's own
  `create_logger()` wrapper, not `logging.Logger`; the mypy oracle has no
  stdlib site on those lines.

The 33 functions each corpus has only from bundled findings come from those
correctness rules and from the import-line findings. The dynamic comparison
found no map gap. Unlike Go, the map scan is slower than the bundled one here;
user CPU was about 7× on pip and 4× on borg, at different times and loads.

**Static comparison: the stdlib names the bundled rules match.** Dotted names
were extracted from each Python rule's patterns (not its message or metadata),
kept where the first part is a surface module, and resolved through the
surface's `aliases=`. That gives 125 distinct names: 62 mapped, 36 excluded, 27
not in the surface. Rules that match by method name alone (`$X.load(...)`) are
not captured by this extraction.
- **Excluded (36), all read.** Most are names the rules use as context, not as
  the dangerous call: the `argparse`/`optparse` parsers as taint sources,
  exception types, `time.sleep`, `copy.*`, and Python-version compatibility
  checks. The rest are deliberate "label the effect" decisions: the
  `ssl.PROTOCOL_*` constants (the `ssl.SSLContext(protocol)` constructor and
  its settings are config/tls), `stat.S_I*` (`chmod` is the config point),
  `csv.writer`, `urllib.request.Request` and `OpenerDirector` (their
  `writerows`/`open` are mapped), and `code.InteractiveConsole` (its
  `push`/`interact`/`runsource` are code-eval). Two are vocabulary gaps,
  already recorded in their exclusion reasons: `re.compile` (ReDoS; no
  denial-of-service facet) and `shlex.quote`/`pipes.quote` (no shell-escape
  sanitizer facet).
- **Not in the surface (27).** Python 2 names (`os.popen2`, `urllib.urlopen`,
  `base64.decodestring`) do not apply. Two classes of real gap remain:
  - **Members removed from modules that still exist.** The surface is 3.14
    plus removed *modules*, so typeshed's `sys.version_info < (3, N)` members
    are absent: `ssl.wrap_socket` (removed in 3.12) and
    `urllib.request.URLopener`/`FancyURLopener` (removed in 3.14), among the
    27; `ssl.match_hostname` (removed in 3.12) is another, not named by the
    bundled rules. pip and
    borg support older Pythons, so code can still call them. Unmeasured: how
    many such members typeshed holds.
  - **Private names with a public role.** `ssl._create_unverified_context`
    and the `ssl._create_default_https_context` hook are the usual way to turn
    certificate verification off, process-wide in the second case. The surface
    admits private classes reachable from public items (Q17), not private
    functions or variables, so neither can be mapped.

  Both gaps were closed on 2026-09-29; the next section has the rerun.

### Python surface: 3.10–3.15 union (2026-09-29)

The feature `python-surface-gaps` (`docs/plans/python-surface-gaps/`, D24
amendment) widened the surface built from mypy 2.3.1's typeshed. It is now the
union of Python 3.10–3.15 on linux, win32 and darwin (18 builds). Each item
carries its version range (`added=`/`removed=`). Private (`_x`, not dunder)
module-level functions and variables of public modules are items. A public
item's private-module spelling is kept as an alias (`_pickle.load` for
`pickle.load`). Figures are from `build/coverage.py maps/python.yaml` and from
`grep`/`comm` on `coverage/python-api-surface.txt` against
`git show 88fa712:coverage/python-api-surface.txt` (the surface before the
feature), unless another source is named:

| symbols | mapped | excluded | unreviewed | modules done |
|---:|---:|---:|---:|---:|
| 23,134 (was 22,396) | 2,266 (was 2,198) | 20,868 (was 20,198) | **0** | 656 / 656 |

- **What was added.** None of the 22,396 earlier ids left the surface. The
  builder's `--keep` check fails the build if one would, and T50a checks each
  of them keeps its 3.14 details (`evidence/slice-2.md`). The 738 new ids are:
  - 611 whose last part is public: 337 `added=3.15` and 274 removed from a live
    module in 3.11–3.14, such as `ssl.wrap_socket` (`removed=3.12`) and
    `urllib.request.URLopener` (`removed=3.14`);
  - 127 whose last part starts with `_`: 4 of them `added=3.15` and 9 with a
    `removed=`.
- **Items by platform:** linux 22,236, win32 21,257, darwin 21,590.
- **Version ranges.** 1,693 items carry `added=` and 3,344 carry `removed=`.
  The `removed=` count includes the 28 removed modules the surface already held.
  179 earlier ids gain `removed=3.15`, because they are absent from every 3.15
  build.
- **Classification.** The 611 ids became 64 entries (68 labels) and 547
  exclusions (`evidence/slice-3.md`). The 127 became 4 entries and 123
  exclusions (`evidence/slice-4.md`). No earlier decision changed.
- **Rules.** 2,511, up 72, one per new label; 5,773,582 bytes. By role: sink
  1,275, source 667, propagator 166, sanitizer 107, config 111, crypto 103,
  entrypoint 78, guard 4 (`grep -c '^- id:'` and `wc -c` on
  `rules/python/*.yaml`). The number of `via: import` entries is still 72.
- **Build cost** (`evidence/slice-2.md`). `make surface-python` took 168–230 s
  wall at about 1.65 GB max RSS. `make oracle-test` took 668–757 s wall, with a
  concurrent peak of 3.75 GiB over the test runner and its 4 builders (32 GB
  machine).

**Recall is unchanged.** `make regress` gave the same pip and borg TOTAL lines
in slices 2, 3 and 4 (`evidence/slice-4.md`): pip 92.3% (1,236 / 1,339),
precision 93.2%; borg 93.4% (1,268 / 1,358), precision 91.3%. `source-sink`
still finds 18 functions on pip and 34 on borg. After each slice the point
records were compared as sets, leaving out the rule-hash `id`: pip 1,330 and
borg 1,393, with 0 only-old and 0 only-new. So there was no new hit to read.
The only counted change is borg `private-name` 2 → 0: its two `os._exit` sites
(`helpers/process.py` L54, L60) are now items. `os._exit` is excluded, so they
are not scored. The oracle still type-checks at 3.14 only (`02-architecture.md` C6). None of the 68
new entries fires on pip or borg (the greps in `evidence/slice-3.md` and
`slice-4.md`), so only the generated fixtures check their labels.

**The static cross-check, rerun.** The script is
`docs/plans/python-surface-gaps/evidence/crosscheck-static.py`, the
2026-09-27 extraction, over the same 366 rules at `f0a382de`. It was run on
HEAD 3af5f28 and on an archive of 88fa712 (`evidence/slice-5.md`):

| | 88fa712 (2026-09-27) | 3af5f28 (2026-09-29) |
|---|---:|---:|
| distinct names: mapped / excluded / not in surface | 62 / 36 / 27 | 67 / 39 / 19 |
| (rule, name) pairs: mapped / excluded / not in surface | 184 / 74 / 76 | 190 / 81 / 63 |
| **in-scope names not in the surface** | **8** | **0** |

The 8 in-scope names are exactly the 8 that moved, and no other name changed
state:
- mapped: `ssl.wrap_socket`, `ssl._create_unverified_context`,
  `ssl._create_default_https_context`, and `_pickle.load`/`_pickle.loads`,
  which now resolve through `aliases=` to the mapped `pickle.load`/`pickle.loads`;
- excluded: `urllib.request.URLopener` and `FancyURLopener`, as opener classes
  like `OpenerDirector` (their `open*` members are mapped), and
  `importlib.abc.ResourceReader`, which is now an alias of the excluded
  `importlib.resources.abc.ResourceReader`.

The 19 names still missing are the 19 that
`evidence/crosscheck-names.md` left out of scope. Each was rechecked against
the widened surface:
- **Already classified under another spelling (4).**
  `multiprocessing.Process.close`/`.kill` are
  `multiprocessing.process.BaseProcess.close`/`.kill` (excluded).
  `os.environ.get` and `os.environb.get` read `os.environ`/`os.environb`
  (mapped; `os._Environ.get` is mapped too).
- **Spellings that name no stdlib object (5).**
  - `http.server.StreamRequestHandler` and `DatagramRequestHandler`: both live
    in `socketserver`.
  - `importlib.source_hash`: it is `importlib.util.source_hash`.
  - `multiprocessing.connection.Client.recv`: `Client` is a function.
  - `ssl.get_ciphers`: it is `ssl.SSLContext.get_ciphers`.
  - None of the five is an item id or an `aliases=` spelling in the merged
    surface, which holds every build's spellings.
- **Module names (2).** `importlib.resources` and `urllib.request`.
- **Python 2, or removed before 3.10 (8).** `os.popen2`/`3`/`4`,
  `urllib.urlopen`, `urllib.urlretrieve`, `urllib.URLopener`,
  `urllib.FancyURLopener` and `base64.decodestring`. None is in the surface,
  and the pinned stubs' `base64.pyi`, `os/__init__.pyi` and
  `urllib/__init__.pyi` do not mention them.

**Accepted limits of the widened surface** (`evidence/slice-2.md` records 6–9):
- Three objects are split over 14 unlinked duplicate ids, because no build
  lists one id among the other's spellings. The three are `zipfile.CompleteDirs`,
  `_typeshed.wsgi.ErrorStream`/`InputStream` and `_ctypes._CField`, with their
  members. N5, `asyncio.windows_events.WindowsProactorEventLoopPolicy` and its
  2 members, is a fourth case. Each duplicate is classified like its twin.
- A private module's re-export bindings are not recorded as spellings: 228 at
  3.14 linux, for example `importlib._bootstrap_external.FileFinder`. C8 records
  only the defining fullname.
- 71 earlier ids take their `added=`/`removed=` from a folded lineage, not from
  their own history. For example, `typing.Never` has no `added=3.11`. No
  consumer reads these fields.
- `typing._Never` became a spelling of `typing.Never` through a binding that
  exists only in typeshed.

---

## Java — the JDK map, Phase 6 baseline (2026-10-08)

`maps/java.yaml` at the end of Phase 6 (D25). The surface is the union of JDK
releases 8–27, read from the pinned Homebrew OpenJDK 27's `ct.sym` by
`make surface-java` (`coverage/java-api-surface.txt`; the row count is
`grep -vc '^#'`). The other counts are from `.venv/bin/python build/coverage.py
maps/java.yaml` (`docs/plans/java-map/evidence/slice-20.md`):

| symbols | mapped | excluded | unreviewed | packages done |
|---:|---:|---:|---:|---:|
| 50,240 | 1,726 | 48,514 | **0** | 277 / 277 |

- **Rules:** 1,986 rules, 13,751,808 bytes (`grep -c '^- id: '` and `wc -c` on
  `rules/java/*.yaml`). By role: sink 1,046, source 376, crypto 184, config 104,
  sanitizer 103, entrypoint 79, guard 58, propagator 36.
- **Fixtures:** each rule has a passing generated fixture, in 22 fixture files
  split by `FIXTURE_BUDGET` 20,000,000.
- **Typed-only entries:** 569 entries are `via: [typed]`
  (`grep -c 'via:.*typed\]' maps/java.yaml`).
- **Exclusions:** 2,700 lines, 1,705 of them globs.

Measured with `make regress-java` against the javac oracle (`JavaMap.java
oracle`, release 27). The corpora are pinned in `corpus.yaml`, and the jars in
`tools/oracle/java/deps/*.lock`:

| measure | remoting `a37faa30` | Stapler `794e4799` |
|---|---:|---:|
| files in scope (`scan-results/<c>.files`) | 187 | 270 |
| points | 741 | 234 |
| **recall vs javac oracle** | **98.4%** (729 / 741) | **97.5%** (234 / 240) |
| **precision vs oracle** | **100.0%** (0 over-match) | **100.0%** (0 over-match) |
| counted apart: `constant` / `array-member` | 49 / 128 | 26 / 108 |
| `@SuppressFBWarnings` floor: member declarations | 34 / 39 (87%) | 10 / 25 (40%) |
| floor: type declarations | 3 / 7 (43%) | 0 / 2 (0%) |
| `@SuppressFBWarnings` spans naming no listed key | 50 | 29 |
| `source-sink` functions (of functions with points) | 10 (of 322) | 1 (of 142) |

The other counted categories are 0 on both (`not-in-surface`, `refused-path`,
`error-file`, `erroneous-supertype`, `module-info`, `unicode-escape`,
`excluded-module`, `unresolved`). Both TOTAL lines, verbatim:

    TOTAL oracle sites 741, found 729 -> recall 98.4%; points 741, over-match 0 -> precision 100.0%; function values (invisible to patterns) 0; counted not-in-surface=0 refused-path=0 error-file=0 erroneous-supertype=0 module-info=0 unicode-escape=0 excluded-module=0 unresolved=0 constant=49 array-member=128
    TOTAL oracle sites 240, found 234 -> recall 97.5%; points 234, over-match 0 -> precision 100.0%; function values (invisible to patterns) 0; counted not-in-surface=0 refused-path=0 error-file=0 erroneous-supertype=0 module-info=0 unicode-escape=0 excluded-module=0 unresolved=0 constant=26 array-member=108

**The run.** `make regress-java` exited 0 in 1,140.40 s wall (`/usr/bin/time
-p`), 95% of C75's 1,200 s bound. The oracle, scan, recall, floor and
`source-sink` steps for both corpora are included. `uptime` read load averages
of 2.15, 2.38 and 3.55 before it, and 5.72, 12.12 and 13.25 after. Slices 17–19
took 808.84–1,092.99 s, and slice 8 took 85.69 s (`evidence/slice-8.md` …
`slice-19.md`). So the time grew with the map and also follows load. It has no
quiet-machine figure, and the scan's own share is not separated.

**The 18 misses** (the TOTAL counts sites per (entry, role); the regress's
miss list, read in `evidence/slice-20.md`):

| corpus | entry | missed | why |
|---|---|---:|---|
| remoting | `Matcher.matches` (sanitizer) | 6 of 12 | chained `OPTIMIZE1.matcher(pattern).matches()` (`ClassFilter.java:281`); the entry is typed-only |
| remoting | `URL.openStream` (sink and source rows) | 2 + 2 | `cf.local.openStream()`, a field of another object; `toResourceURL(…).openStream()`, a corpus method's result |
| remoting | `ClassLoader.loadClass` | 1 | a conditional receiver (`RemoteClassLoader.java:1073`) |
| remoting | `Logger.log` | 1 | `Logger.getLogger(…).log(…)`, a chain (`Launcher.java:1043`) |
| Stapler | `Logger.log`, `Logger.fine` | 2 + 1 | `LOGGER` inherited from `Facet`, declared in another file (`GroovyFacet.java:87`, `JellyFacet.java:76`, `JSPFacet.java:131`) |
| Stapler | `File.getAbsoluteFile`, `MethodHandle.invokeWithArguments`, `URLConnection.getURL` | 1 + 1 + 1 | `getHomeDir().getAbsoluteFile()` and `handle().invokeWithArguments(…)`, corpus methods' results; `con.connection.getURL()`, a field of another object |

**Recall as the map grew** (each slice's `- recall:` lines, `evidence/slice-N.md`):

| after slice | remoting | Stapler |
|---|---:|---:|
| 8 (I/O, files) | 104/104 = 1.0000 | 31/32 = 0.9688 |
| 9 (network) | 172/176 = 0.9773 | 46/48 = 0.9583 |
| 10 (lang, reflection) | 336/341 = 0.9853 | 155/158 = 0.9810 |
| 11–14 (security, XML, SQL, CORBA/RMI/naming) | 389/394, then 393/398 = 0.9874 | 155/158 = 0.9810 |
| 15 (logging measured; management not) | 716/722 = 0.9917 | 217/223 = 0.9731 |
| 16–20 | 729/741 = 0.9838 | 234/240 = 0.9750 |

The bar (C7: ≥ 0.900 on each) held after every slice, so no C75 shortfall was
carried.

**What the corpora cannot confirm.** Neither corpus uses the packages of slices
13 (SQL), 14 (CORBA, RMI, naming), 17 (desktop) or 18 (incubators), nor
slice 15's management packages (`java.util.prefs`, JMX, `java.lang.management`,
`com.sun.management`, `jdk.jfr`; slice-15.md Limits 10: recall measures only
`java.util.logging` there) or slice 10's `java.lang.foreign`; slice
16 has oracle sites on 10 of its 162 entries (counted on slice 16's map
`b24159fb…`; `evidence/slice-13.md`,
`slice-14.md`, `slice-16.md`, `slice-17.md`, `slice-18.md` Limits). C98's two
`search` labels add only zero rows: the regress output differs from slice
19's by four `DirContext.search`/`InitialDirContext.search` sink rows with 0
sites and 0 points, and by nothing else (`time` lines aside).

**Read by hand.** The 11 `source-sink` functions (remoting 10, Stapler 1) have
been the same since slice 15 (`evidence/slice-15.md` to `slice-19.md`). Each
was read again at the pinned commit for this baseline, one `- read:` line each
in `evidence/slice-20.md`.
In ten of them, operator configuration (system properties, environment
variables, the default proxy selector) meets a log write, a file read, a class
load or a network call. In the eleventh, remoting's `runWithStdinStdout`,
`System.in` sits beside `System.setOut(System.err)` with no flow between them.
No defect is claimed. Remoting's include `ClassFilter.loadPatternOverride` (an override
blacklist file named by a property), `UserRequest.perform` (`Class.forName` of
a class a property names) and `RemoteClassLoader.fetchJar` (a property
disabling the jar URL validator before `url.openStream()`). Stapler's one is
`MetaClassLoader.createDebugLoader` (`stapler.resourcePath` into a
`URLClassLoader`).

**Against the bundled Java rules** (`evidence/slice-19.md`,
`evidence/crosscheck-names.md`). `crosscheck-java.py` over
`../opengrep/tests/semgrep-rules/java` printed `in-scope names the map cannot
classify: 0`. It found:
- 88 unique-JDK names: 30 mapped, and 58 excluded, each re-read with none
  wrong;
- 3 ambiguous and 52 absent names, each with a hand disposition. The absent
  ones are 49 library names and 3 rule defects;
- 6 constants and 97 member-only names, not disposed (C28).

Reproduce: `make java-deps` once (network), then `make regress-java` (needs the
pinned JDK at the Makefile's `JAVA_HOME`).

---

## JavaScript — the Node.js map, Phase 7 baseline (2026-10-21)

`maps/javascript.yaml` at the end of Phase 7 (D26), measured in js-map slice 25
(`docs/plans/js-map/evidence/slice-25.md`). The surface is the union of Node
22, 24 and 26, read from `@types/node` 22.20.5, 24.19.1 and 26.6.4 and
TypeScript 6.0.3's lib by `make surface-javascript`
(`coverage/javascript-api-surface.txt`; the row count is `grep -vc '^#'`). The
other counts are from `.venv/bin/python build/coverage.py
maps/javascript.yaml`:

| symbols | mapped | excluded | unreviewed | packages done |
|---:|---:|---:|---:|---:|
| 17,120 | 950 | 16,170 | **0** | 60 / 60 |

- **Rules:** 1,005 rules, 559,144 lines and 17,022,172 bytes (`grep -c '^- id:
  '`, `wc -l` and `wc -c` on `rules/javascript/*.yaml`). Each lists
  `languages: [typescript, javascript]`. By role: sink 406, source 143, crypto
  129, config 109, propagator 93, entrypoint 86, sanitizer 30, guard 9.
- **Entries:** 950, 55 of them with two labels. By `via`: the default forms
  566, `[ctor, typed]` 271, `[var, typed]` 57, `[typed]` 56. 4 carry a
  `skip_literal` (counted with PyYAML over `entries`).
- **Exclusions:** 1,283, 508 of them globs.
- **Fixtures:** 208 generated files, one `.js` and one `.ts` per chunk, each
  passing its rule test.

Measured with `make regress-javascript` against the TypeScript oracle
(`jsmap.js oracle`, TypeScript 6.0.3 with `checkJs`, node v26.7.0). The corpora
are pinned in `corpus.yaml`, and their dependencies in
`tools/oracle/javascript/deps/*.lock`. Two recalls per corpus (js-map C114):
**+overlay decides** (D21's per-project overlay, built from the oracle's own
type facts, so not independent of it), and map alone is the map's own
measurement, reported beside it.

| measure | pm2 `cd6b1b4c` (v7.0.4) | verdaccio `8e9efd1a` |
|---|---:|---:|
| scope (`paths:` in `corpus.yaml`) | `lib/`, `bin/`, `index.js` | `packages/`, tests and the two browser packages excluded |
| **recall +overlay** (deciding) | **98.4%** (1,475 / 1,499) | **95.8%** (476 / 497) |
| recall, map alone | 98.1% (1,470 / 1,499) | 80.1% (398 / 497) |
| precision, map alone and +overlay | 100.0% (0 over-match) | 99.8% (1 over-match) |
| points, map alone / +overlay | 1,516 / 1,521 | 416 / 521 |
| framework-typed sites missed, map / +overlay | 0 / 0 of 0 | 67 / 10 of 67 |
| `skipped literal` (C121) | 482 | 4 |
| floor, same-line and next-line | 0/0 and 0/0 (no markers in scope) | 0/0 and 0/0 (no markers in scope) |
| `source-sink` functions, map / +overlay | 65 / 66 | 1 / 1 |
| `scan s:` (wall, shared machine) | 152.7 | 197.8 |

The map-alone TOTAL lines, verbatim (the `+overlay` lines differ only in found,
recall and points):

    TOTAL oracle sites 1499, found 1470 -> recall 98.1%; points 1516, over-match 0 -> precision 100.0%; function values (invisible to patterns) 0; unresolved 1; skipped literal 482; counted not-in-surface=37 refused-path=0 refused-read=0 error-file=0 semantic-file=52 event-generic=2 unicode-escape=0 declare-module=0 declare-global=0 no-default-lib=0 lib-reference=0 qualifier-read=1236 fact-name-skipped=0
    TOTAL oracle sites 497, found 398 -> recall 80.1%; points 416, over-match 1 -> precision 99.8%; function values (invisible to patterns) 0; unresolved 3; skipped literal 4; counted not-in-surface=80 refused-path=0 refused-read=0 error-file=0 semantic-file=32 event-generic=12 unicode-escape=0 declare-module=1 declare-global=4 no-default-lib=0 lib-reference=0 qualifier-read=316 fact-name-skipped=0

**Why verdaccio's map-alone recall is 80.1%.** Of its 99 map-alone misses
(the per-entry rows of the `--map-only` recall output):
- 65 are express handlers' `req` and `res`, whose types reach Node's
  `IncomingMessage` (`url`, `headers`, `method`, `event:data`) and
  `ServerResponse` (`end`, `setHeader`) through express's typings. These are
  framework-typed sites, and the engine sees no Node producer in the file
  (js-map C38, C98).
- 17 are `fs/promises` calls (15) and a promisified `execFile` (2), reached
  through verdaccio's own re-exports and `promisify` (slice-17.md Limits 2,
  slice-23.md Limits 6).
- 9 are `RegExp.test` on regular-expression literals (slice-21.md Limits 1).
- The other 8 are `require` (3), `https.Agent` (2), `String` (2) and `Number`
  (1) sites.

The overlay closes 78 of the 99. verdaccio's one over-match is
`notify.ts:47`, a right point the oracle gives no site: verdaccio compiles
with `noImplicitAny: false`, so `let regex;` is `any` there (slice-21.md).

**The run.** `make regress-javascript` in slice 25's witness exited 0 in
388.0 s wall (`time`: `real 6m28.015s`), with load averages of 5.54, 13.49 and
16.21 before it and 21.14, 21.60 and 19.07 after. The oracle, anchors, overlay,
scan, feed, both recalls, the floor and `source-sink` are included for both
corpora. A run of the same inputs 9 minutes earlier gave byte-identical `poi.jsonl`, `oracle.tsv` and
recall files (`cmp`). So the scan times follow load, and there is no
quiet-machine figure. Against `SCAN_SECONDS` (1,800 s), the slowest scan is 11.0%.
`JS_REQUIRED=1 make check` (C142), the CI contract over every language, exited
0 in 8,645.8 s (`real 144m5.760s`): `Ran 603 tests`, `OK (skipped=113)`, and
`--- passed=304 failed=0 no-fixture=0 ---` from the rule tests.

**Recall as the map grew** (each slice's `- recall:` lines, `evidence/slice-N.md`; map alone / +overlay):

| after slice | pm2 | verdaccio |
|---|---:|---:|
| 13 (seed, 9 entries) | 21.9% / 21.9% | 75.4% / 95.8% |
| 14 (`skip_literal` out of the denominator) | 135/135 / 135/135 | 85/114 / 113/114 |
| 15 (code execution) | 96.8% / 97.3% | 73.3% / 99.1% |
| 16 (`globalThis`, not built-ins) | 99.4% / 99.5% | 80.5% / 99.4% |
| 17 (files) | 99.4% / 99.6% | 85.1% / 99.7% |
| 18–19 (network, http2, quic) | 99.1% / 99.2% | 76.0% / 97.0% |
| 20 (crypto) | 99.1% / 99.2% | 77.3% / 97.1% |
| 21 (language built-ins) | 98.0% / 98.4% | 79.5% / 95.7% |
| 22 (streams, zlib, buffer, events) | 98.0% / 98.4% | 79.9% / 95.7% |
| 23–25 (the rest; cross-check; completion) | 98.1% / 98.4% | 80.1% / 95.8% |

+overlay stayed at or above 0.900 on both corpora after every slice, so no
`- c126:` item was written (C126 (3), C128 (4)).

**What the corpora cannot confirm.** Neither corpus imports tls, http2, quic,
dgram, dns, sqlite, `v8`, `node:test`, `async_hooks` or `console`, or uses
`vm` beyond `runInThisContext`, `worker_threads.Worker`, Web Crypto, the
crypto KDFs, signatures and keys, or a decompressor. Those labels are checked
by the generated fixtures and probes only (slices 15–23, Limits). Neither has a
lint-suppression marker in scope, so the floor is 0/0 on both and gives no
independent check.

**Read by hand.** The 67 +overlay `source-sink` functions (pm2 66, 65 of them
map alone, and verdaccio 1) were read in the classification slices, and their
point sets have not changed since slice 23: this run's `poi.jsonl` is
byte-identical to slice 24's, whose rules are slice 23's. Each has a `- read:`
line in `evidence/slice-25.md` carrying its verdict. In pm2 they are operator
configuration (environment, argv, the terminal) beside process, file, log or
code-load sinks. Some are real flows by design: `$EDITOR` spawned
(`helpers.js:170`), `PM2_HOME`, `PWD` or `USER` naming a file that is read or written, the
daemon-named script `require`d. One, `SUDO_USER` before `sudo -u`, is checked
by an inline regex literal that no point marks (Known limits). The localhost
OAuth callback server (`WebAuth.js:116`) and the HTTP interface
(`HttpInterface.js:19`) parse `req.url` only for routing and query values. In
the HTTP interface, `Access-Control-Allow-Origin: *` exposes the process list
to any web page. verdaccio's one, `LocalDatabase.getTokenDb`, copies the
token file into `Object.create(null)`, the hardening against `__proto__`
keys. No defect is claimed.

**Against the bundled JS/TS rules** (`evidence/slice-24.md`,
`evidence/crosscheck-names.md`). `crosscheck-javascript.py` over
`../opengrep/tests/semgrep-rules/{javascript,typescript}` (203 rule files) printed
`in-scope names the map cannot classify: 0`. Slice 25 ran it again on its map
(only the header comment differs from slice 24's) with the same summary. It
found:
- 158 classified names: 153 ids and 5 open members (`child_process.*`,
  `console.*`, `fs.*`, `fs/promises.*`, `zlib.*`), 0 of them unreviewed;
- 29 ambiguous and 72 absent names, each with a hand disposition. 68 absent
  names are npm packages, and 4 are of a surface module: a typo in a rule
  (`realpathync`, twice), and two global members (`localStorage.setItem`,
  `exports.handler`). None is a Node 22–26 API;
- 105 members of an unbound receiver, unread (slice-24.md Limits 1).

Reproduce: `make js-tool` and `make js-deps` once (network), then
`make regress-javascript`.

---

## Express — the framework map, Phase 8 baseline (2026-11-11)

`maps/javascript-ext-express.yaml` at the end of Phase 8 (D27), measured in
express-map slice 12 (`docs/plans/express-map/evidence/slice-12.md`). The
surface is the union of Express 4.x and 5.x, read from `@types/express` 4.17.25
and 5.0.6 with `@types/express-serve-static-core` 4.19.9 and 5.1.3 and a
supplement from the express release sources, by `make surface-express`
(`coverage/javascript-ext-express-api-surface.txt`; the row count is
`grep -vc '^#'`). The other counts are from `.venv/bin/python
build/coverage.py maps/javascript-ext-express.yaml`:

| symbols | mapped | excluded | unreviewed | packages done |
|---:|---:|---:|---:|---:|
| 394 | 126 | 268 | **0** | 1 / 1 |

- **Rules:** 128 rules, 436,676 lines and 15,921,397 bytes (`grep -c '^- id:
  '`, `wc -l` and `wc -c` on `rules/javascript-ext-express/*.yaml`), every id
  under the stem `poi-javascript-ext-express-`. Each lists
  `languages: [typescript, javascript]`. By role: entrypoint 59, source 36,
  config 19, sink 14.
- **Entries:** 126, 2 of them with two labels (`express.Request.headers` and
  `event:data`: `source/http-request` and `source/network`, their Node
  parents' labels, C92). 7 carry a `differs:` reason. Counted with PyYAML over
  `entries`.
- **Exclusions:** 116 rows, 8 of them globs.
- **Fixtures:** 28 generated files, one `.js` and one `.ts` per chunk, and 4
  hand fixtures, each passing its rule test.

Measured with `make regress-javascript` against the TypeScript oracle
(`jsmap.js oracle --express <major>`, TypeScript 6.0.3, node v26.7.0), with
dependencies from reviewed locks. Two bars decide on each corpus (express-map
C29, C43): **+overlay** over every oracle use of a mapped Express name (D21's
overlay, built from the oracle's own facts, so not independent of it), and
**claimed map-alone**, the map alone over the uses in the shapes it claims to
reach. Total map alone is reported beside them.

| measure | verdaccio `8e9efd1a` (Express 5.2.1) | growthbook `ddd1141a` (Express 4.21.2) |
|---|---:|---:|
| scope (`paths:` in `corpus.yaml`) | `packages/`, tests and the two browser packages excluded | `packages/back-end/src/`, `src/enterprise/` excluded |
| **recall +overlay** (deciding) | **97.4% (261/268)** | **98.9% (3025/3059)** |
| **claimed map-alone** (deciding) | **98.9% (185/187)** | **99.8% (874/876)** |
| recall, total map alone | 69.0% (185/268) | 28.6% (874/3059) |
| precision, map alone / +overlay | 98.5% / 99.0% | 99.8% / 99.8% |
| points, map alone / +overlay | 194 / 296 | 904 / 3,123 |
| shapes: every Express-receiver site, mapped or not, one tag each (`sites` 389 and 5,609; C56) | inline-route 123, typed 55, chain 5, module 19, maker 77, alias 108, other 2 | inline-route 32, typed 1,366, chain 1,188, module 55, maker 730, alias 976, wrapper 1,162, destructured 8, other 92 |
| floor, same-line and next-line | 0/0 and 0/0 (no markers in scope) | 0/0 and 0/0 (no markers in scope) |
| `source-sink` functions, map / +overlay | 5 / 6 | 17 / 40 |
| `scan s:` (wall, both maps, shared machine; witness of record) | 208.9 | 2,040.0 (own limit 3,600, C91) |

The Express map's map-alone TOTAL lines, verbatim:

```
verdaccio:  map      TOTAL oracle sites 268, found 185 -> recall 69.0%; points 194, over-match 3 -> precision 98.5%; function values (invisible to patterns) 0; unresolved 3; skipped literal 0; counted not-in-surface=80 refused-path=0 refused-read=0 error-file=0 semantic-file=32 event-generic=12 unicode-escape=0 declare-module=1 declare-global=4 no-default-lib=0 lib-reference=0 qualifier-read=316 fact-name-skipped=0 express-not-in-surface=30 express-event-generic=0 express-fact-name-skipped=0 express-augment=5 express-closure=25
growthbook: map      TOTAL oracle sites 3059, found 874 -> recall 28.6%; points 904, over-match 2 -> precision 99.8%; function values (invisible to patterns) 0; unresolved 9; skipped literal 0; counted not-in-surface=48 refused-path=0 refused-read=0 error-file=0 semantic-file=126 event-generic=8 unicode-escape=0 declare-module=1 declare-global=10 no-default-lib=0 lib-reference=1 qualifier-read=2021 fact-name-skipped=0 express-not-in-surface=10 express-event-generic=0 express-fact-name-skipped=0 express-augment=12 express-closure=15
```

**The 65 C9 rows** (express-map C9, C57): the Express-handler `req`/`res`
uses on verdaccio that the Node map alone missed in js-map slice 25. With the
Express map, `c9 overlay 61/65` (the bar is 59) and `c9 claimed-map 19/21 (90.5%)`
(the 21 rows in a claimed shape; the bar is 90.0%). The 4 rows no point
reaches are writes, `req.url = …`, which no source rule matches; 2 of them are
claimed, so 19/21 has no margin (`evidence/feasibility-1.md`).

**Why total map alone is low.** The claimed shapes hold 187 of verdaccio's 268
mapped Express sites and 876 of growthbook's 3,059. The rest are uses through
a project's own alias of an Express type (verdaccio's `$RequestExtend` and
`$ResponseExtend`) or a project wrapper (growthbook's `AuthRequest` and
`ApiRequest` handlers), which no pattern follows; the overlay reaches them
(express-map C29's stated limit).

**The run.** express-map slice 12's witness of record
(`scan-results/express-map/witness-12.log`), 2026-11-11 from about 03:06 to
06:13 CET, `witness-exit=0`: `make regress-javascript` exited 0 in 2,412 s
(the mtime of its `tee` file minus that of the file written just before it), with scans of 109.8 s (pm2),
208.9 s (verdaccio) and 2,040.0 s (growthbook). `uptime` right after the
regress read load averages of 5.04/8.47/10.63, on a shared machine. The
slice's own run, for the record (2026-11-10 23:32:59 to 2026-11-11 00:33:50
CET), took 3,651 s, with scans of 247.1, 401.3 and 2,886.2 s, at
8.39/13.69/18.57 right after; its recall, precision, points, shapes, floor and
`source-sink` lines equal the witness's line for line. With identical rules,
growthbook's scan has taken 1,991.4, 2,872.6, 2,886.2 and 2,040.0 s; what
moves it is not measured (`evidence/slice-12.md`, Watches). Every corpus's
`poi.jsonl`, sorted, has the same sha256 as slice 10's, so every recall value
above is also slice 10's witness of record's.

**Recall as the map grew** (each slice's `- recall:` and `- c9:` lines,
`evidence/slice-N.md`; claimed map-alone / +overlay, with total map alone in
brackets):

| after slice | verdaccio | growthbook | C9 overlay, claimed-map |
|---|---:|---:|---:|
| 4 (seed, 21 rules) | 98.7% / 97.2% (69.3%) | — | 61/65, 19/21 |
| 5 (growthbook added) | 98.7% / 97.2% (69.3%) | 99.7% / 99.3% (23.7%) | 61/65, 19/21 |
| 7 (Request) | 98.7% / 97.0% (65.8%) | 99.7% / 98.8% (23.9%) | 61/65, 19/21 |
| 8 (Response) | 98.8% / 97.2% (67.1%) | 99.7% / 98.8% (24.3%) | 61/65, 19/21 |
| 9 (app, router, route) | 98.9% / 97.4% (69.0%) | 99.8% / 98.9% (28.6%) | 61/65, 19/21 |
| 10–12 (the rest; cross-check; completion) | 98.9% / 97.4% (69.0%) | 99.8% / 98.9% (28.6%) | 61/65, 19/21 |

Both deciding values stayed at or above 90.0% on both corpora after every
classification slice, so no recall watch was opened (C76).

**What the corpora cannot confirm.** Most labels have 0 oracle sites on both
corpora: 18 Request members, every sink label slice 8 added (`download`,
`jsonp`, `location`, `render`, `sendfile`, `write`), 51 of slice 9's 57 new
rules, and `express.static`. Those are checked by the generated fixtures only
(slices 7–10, Limits). Neither corpus has a lint-suppression marker in scope,
so the floor is 0/0 on both and gives no independent check.

**Read by hand.** The +overlay `source-sink` lists hold 6 functions on verdaccio and 40 on growthbook. The 45 the reads check needs (verdaccio 5 with an Express point, growthbook 40) were read by hand in slices 4–10 and re-read at the pins in slice 12 (`evidence/slice-12.md`, "source-sink hits read"). None is claimed as a defect. They make five observations worth a security look, in six functions; each is withheld pending disclosure to its project:

- verdaccio `packages/plugins/audit/src/audit.ts` `fetchAudit`: read; finding withheld pending disclosure.
- growthbook `packages/back-end/src/models/GeneratedHypothesis.ts` `findOrCreateGeneratedHypothesis`: read; finding withheld pending disclosure.
- growthbook `packages/back-end/src/routers/vercel-native-integration/vercel-native-integration.controller.ts` `upsertInstallation`: read; finding withheld pending disclosure.
- growthbook `packages/back-end/src/routers/vercel-native-integration/vercel-native-integration.controller.ts` `getProducts`: read; finding withheld pending disclosure.
- growthbook `packages/back-end/src/routers/vercel-native-integration/vercel-native-integration.controller.ts` `updateResource`: read; finding withheld pending disclosure.
- growthbook `packages/back-end/src/controllers/experiments.ts` `getExperimentsFrequencyMonth`: read; finding withheld pending disclosure.

**Against the bundled Express rules** (`evidence/slice-11.md`,
`evidence/crosscheck-names.md`). `crosscheck-express.py` over the rules at
`f0a382de` (`javascript/express/` and the two other files that name Express)
printed `counts bound 22 unread 24 ambiguous 22 absent 6` and
`in-scope names the map cannot classify: 0`. Each of the 28 ambiguous and
absent names has a hand disposition: the 6 absent names are
express-fileupload's `req.files` and five artefacts of one rule's
`$METHOD` regex values read across the whole rule.

Reproduce: `make js-tool` and `make js-deps` once (network), then
`make regress-javascript`.

---

## PHP — the PHP map, Phase 9 baseline (2026-12-01)

`maps/php.yaml` at the end of Phase 9 (D28), measured in php-map slice 17
(`docs/plans/php-map/evidence/slice-17.md`). The surface is PHP 7.4 and
8.0–8.6, read from the phpstorm-stubs (commit `f690ff36`) inside the pinned
`phpstan.phar` 2.3.5, plus the language constructs, stream wrappers and
removals of the oracle's reviewed tables, by `make surface-php`
(`coverage/php-api-surface.txt`). The counts are from `.venv/bin/python
build/coverage.py maps/php.yaml`:

| symbols | mapped | excluded | unreviewed | packages done |
|---:|---:|---:|---:|---:|
| 6,016 | 1,099 | 4,917 | **0** | 73 / 73 |

- **Rules:** 1,305 rules in 8 role files, 87,878 lines and 3,087,604 bytes
  (`grep -c '^- id: '`, `wc -l` and `wc -c` on `rules/php/*.yaml`). By role:
  sink 637, source 263, crypto 214, propagator 63, sanitizer 54, config 43,
  entrypoint 17, guard 14.
- **Entries:** 1,099, 166 with more than one label (128 two, 36 three, 2
  four), 4 with `skip_literal`. Counted with PyYAML over `entries`.
- **Exclusions:** 1,398 rows, 148 of them globs.
- **Seed markers:** `grep -c 'seed, provisional (C104)' maps/php.yaml` prints 0.

Measured with `make regress-php` against the PHPStan oracle (`launch.py
oracle`, PHPStan 2.3.5 run by Homebrew php 8.5.12, jailed), with Cacti's
dependencies from a reviewed lock. The bar (php-map C5) is **+overlay** recall
of at least 90.0% on both corpora (D21's overlay, built from the oracle's own
facts, so not independent of it), with the map alone reported beside it.

| measure | FreshRSS `6af8ebcb` | Cacti `42a8591b` |
|---|---:|---:|
| scope (`exclude:` in `corpus.yaml`) | the four bundled libraries (`lib/marienfressinaud/`, `lib/phpgt/`, `lib/phpmailer/`, `lib/simplepie/`), `node_modules/`, `vendor/`, `extensions/node_modules/`, `extensions/symbolic/` and `extensions/vendor/`; tests kept | `include/vendor/`, `plugins/`, `tests/`, `rector.php` |
| **recall +overlay** (deciding) | **94.4% (3982/4216)** | **100.0% (9710/9711)** |
| recall, map alone | 93.8% (3956/4216) | 99.9% (9700/9711) |
| precision, map alone / +overlay | 100.0% / 98.2% | 100.0% / 99.9% |
| points, map alone / +overlay | 5,088 / 5,206 | 10,896 / 10,915 |
| over-match, map alone / +overlay | 1 / 92 | 3 / 11 |
| skipped literal (constant-path includes) | 80 | 971 |
| test-file sites (left out, C130) | 453 | 0 |
| engine errors, partial parse | 9, 9 | 0, 0 |
| floor, ignore lines and disable blocks | 0/0 and 0/0 (no markers in scope) | 0/0 and 0/0 (no markers in scope) |
| `source-sink` functions, map / +overlay | 34 / 34 | 248 / 248 |
| `oracle s:`, `scan s:` (wall, shared machine; slice 17's witness of record) | 23.7, 72.7 | 74.5, 146.3 (own limit 3,600, C137) |

The map-alone TOTAL lines, verbatim:

```
freshrss: map      TOTAL oracle sites 4216, found 3956 -> recall 93.8%; points 5088, over-match 1 -> precision 100.0%; function values (invisible to patterns) 0; skipped literal 80; test-file sites 453; counted not-in-surface=0 refused-path=0 error-file=0 internal-error=0 rule-error=0 shadowed=0 runtime-reflection=0 fact-name-skipped=0 overrides-builtin=206 stream-wider=0 not-kept-extension=0 removed-at-phpversion=0 dynamic-callee=0
cacti:    map      TOTAL oracle sites 9711, found 9700 -> recall 99.9%; points 10896, over-match 3 -> precision 100.0%; function values (invisible to patterns) 0; skipped literal 971; test-file sites 0; counted not-in-surface=0 refused-path=0 error-file=0 internal-error=0 rule-error=0 shadowed=0 runtime-reflection=0 fact-name-skipped=0 overrides-builtin=4 stream-wider=0 not-kept-extension=0 removed-at-phpversion=0 dynamic-callee=5
```

**What the misses are** (the per-id rows of `php.recall-map.txt` and
`php.recall-overlay.txt`):

- FreshRSS map alone, 260: `language.echo` 233 (231 in 7 templates the engine
  parses partially, 2 in a file with an empty list slot), `PDOStatement.fetchAll`
  16 and `fetch` 7 (statements of `Minz_Pdo`, a project subclass of `PDO`),
  `SplFileInfo.getFilename` 2 and `getBasename` 1 (a `foreach` value), `$argv` 1
  (`global $argv;`). With the overlay, 234: the 233 `echo` and the `$argv`.
- Cacti map alone, 11: `DOMDocument.saveXML` 3 (a project function's result),
  `SplFileInfo.getFilename` 3 and `getRealPath` 1, `PDO.prepare` 1 and `quote` 1
  (a `mixed` parameter), `SNMP` 1 (a project subclass), `$argv` 1 (`$argv ??=
  …`). With the overlay, 1: the `$argv`.

**What the over-matches are.** FreshRSS's 92 with the overlay are `PDO.prepare`
57, `exec` 22 and `query` 12 on `Minz_Pdo`, which overrides them (an overlay
fact selects every member of a class, php-map C133), and the `PDO.PDO` class
point on `class Minz_Pdo extends PDO`, which is also its one map-alone
over-match. Cacti's map-alone 3 are a `call_user_func` and a
`Closure.fromCallable` point the engine's representation of `(expr)(…)` and of
`f(...)` gives (slice-8.md Findings 3), and the `SNMP` class point on its
subclass's declaration; the overlay adds `SQLite3.exec` 4 and `prepare` 3,
right-meaning points on receivers the oracle types `object` or `mixed`, and
`PDO.prepare` 1.

**The run.** php-map slice 17's own run, 2026-12-01 from 07:48:14 to 07:54:15
CET: `make regress-php` took 361.64 s (`/usr/bin/time -p`), with load averages
of 7.84/7.29/5.66 before and 25.89/18.99/11.67 right after, on a shared machine.
With the time lines removed, its output equals slice 15's witness of record
line for line (3,637 lines), so every value above is also slice 15's. The
witness of record re-ran it from 13:24:26 to 13:29:56 CET: 328.35 s, load
averages 7.65/8.22/8.53 before and 20.51/17.03/12.60 right after, and the same
output; the table's times are that run's. Slice 15's witness, on the same
rules, took 46.1 and 75.4 s; slice 14's, on its own rules, 200.9 and 290.2 s.
The time follows the load, and the split is not measured. The
synthetic map that maps every surface row took 1,110.4 s on Cacti
(`evidence/slice-6.md`). `make check` took 8,575.85 s in slice 16's witness of
record.

**Recall as the map grew** (each slice's `- recall:` lines,
`evidence/slice-N.md`; +overlay / map alone, with the `source-sink` +overlay
count):

| after slice | FreshRSS | Cacti | `source-sink`, FreshRSS / Cacti |
|---|---:|---:|---:|
| 5 (seed, regress end to end) | 100.0% / 100.0% (149) | 100.0% / 99.4% (173) | — |
| 7 (feasibility) | 100.0% / 100.0% (149) | 100.0% / 99.4% (173) | — |
| 8 (request input and process) | 99.8% / 99.8% (432) | 99.9% / 99.9% (1,455) | 5 / 81 |
| 9 (output) | 93.2% / 93.2% (3,461) | 100.0% / 100.0% (7,522) | 27 / 230 |
| 10 (files and streams) | 93.8% / 93.7% (3,779) | 100.0% / 99.9% (8,299) | 32 / 238 |
| 11 (network and URLs) | 93.9% / 93.8% (3,830) | 100.0% / 99.9% (8,403) | 33 / 242 |
| 12 (databases) | 93.9% / 93.3% (3,853) | 100.0% / 99.9% (8,444) | 33 / 243 |
| 13 (crypto and randomness) | 94.0% / 93.4% (3,932) | 100.0% / 99.9% (8,595) | 33 / 243 |
| 14 (parsing, serialization, XML) | 94.4% / 93.8% (4,189) | 100.0% / 99.9% (9,334) | 34 / 247 |
| 15 (everything else) | 94.4% / 93.8% (4,216) | 100.0% / 99.9% (9,711) | 34 / 248 |
| 17 (completion) | 94.4% / 93.8% (4,216) | 100.0% / 99.9% (9,711) | 34 / 248 |

The bracketed number is the oracle sites of mapped ids, which grows with the
map. Both +overlay values stayed at or above 90.0% after every classification
slice, so no recall watch was opened (C103). FreshRSS's drop at slice 9 is the
233 `echo` sites the engine loses in partially parsed templates.

**What the corpora cannot confirm.** Most labels have 0 oracle sites on both
corpora: 90 of slice 8's 135 mapped ids, 9 of slice 9's 25, and in slices
10–15 IMAP, SOAP, FTP, `mail`, mysqli, pgsql, oci8, odbc, dba, sodium, most of
openssl, XSLT, XMLReader, XMLWriter, tidy, the `Dom\` classes, `compact`, the
mb regex functions, enchant and pspell. Those are checked by the generated
fixtures and the probes only. Ids absent from the pinned php 8.5.12 rest on the
stubs' documentation. Neither corpus has a phpcs marker naming a reviewed key
(FreshRSS has 1 marker naming none), so the floor is 0/0 on both and gives no
independent check.

**Read by hand.** The `source-sink` lists hold 34 functions on FreshRSS and 248
on Cacti, the same with and without the overlay, every point a map point. Each
was read by hand in slices 8–15; slice 17 found none new and each with slice
15's points (`evidence/slice-17.md`, Reads). None is claimed as a defect. The
reads name places worth a security look, in the functions below (some outside
the `source-sink` lists); each finding is withheld pending disclosure to its
project. Slice 9 also printed the print-only functions, whose only sinks are
`echo` and `print`: 5 and 80 then, 4 and 72 on slice 17's run.

- cacti `automation_graph_rules.php` `automation_graph_rules_form_actions`: read; finding withheld pending disclosure.
- cacti `automation_networks.php` `form_actions`: read; finding withheld pending disclosure.
- cacti `automation_snmp.php` `form_actions`: read; finding withheld pending disclosure.
- cacti `automation_templates.php` `form_actions`: read; finding withheld pending disclosure.
- cacti `automation_tree_rules.php` `automation_tree_rules_form_actions`: read; finding withheld pending disclosure.
- cacti `data_source_profiles.php` `form_actions`: read; finding withheld pending disclosure.
- cacti `lib/poller.php` `resource_cache_out`: read; finding withheld pending disclosure.
- cacti `lib/auth.php` `compat_password_verify`: read; finding withheld pending disclosure.
- cacti `cli/copy_user.php` `<file>`: read; finding withheld pending disclosure.
- cacti `lib/functions.php` `cacti_unserialize`: read; finding withheld pending disclosure.
- cacti `lib/import.php` `import_public_key_meets_minimum`: read; finding withheld pending disclosure.
- cacti `lib/poller.php` `exec_poll_php`: read; finding withheld pending disclosure.
- cacti `include/global.php` `<file>`: read; finding withheld pending disclosure.
- cacti `auth_changepassword.php` `<file>`: read; finding withheld pending disclosure.
- freshrss `app/Utils/feverUtil.php` `updateKey`: read; finding withheld pending disclosure.
- freshrss `p/api/fever.php` `authenticate`: read; finding withheld pending disclosure.
- freshrss `p/api/greader.php` `checkToken`: read; finding withheld pending disclosure.

**Against the bundled PHP rules** (`evidence/slice-16.md`).
`crosscheck-php.py` over the rules at `f0a382de` (`php/lang/`) printed
`counts bound 248 unread 20 ambiguous 14 absent 78` and `in-scope names the map
cannot classify: 0`, each leftover disposed by hand; the user confirmed it
(php-map C150).

Reproduce: `make php-tool` and `make php-deps` once (network), then
`make regress-php`.

---

## Custom taint rule — validation method

`seed/cmdi-from-request.yaml` (taint mode, sanitizers, CWE-78):

- Its own test fixture: **2 positive, 3 negative** (including both sanitizer
  paths) — `opengrep scan --test` passes.
- Against real caddy: **0 findings** — a true negative; caddy does not exec
  request data.
- Against caddy **with a planted positive** (`zz_probe.go` added to the tree):
  **1 finding** at the planted line.

That pairing — silent on real code, loud on a planted positive in the same tree
— is the validation pattern worth reusing for any rule claimed to be precise.

---

## Reproducing

```sh
tools/fetch-corpus.sh                    # materialise pinned corpora
OPENGREP_BIN=../opengrep/bin/opengrep \
  tools/scan.sh corpus/caddy rules/go
```

`tools/scan.sh` writes `.json`, `.sarif` and a readable `.md` per target, sets
the taint flags by default, and surfaces depth-truncation warnings rather than
hiding them in stderr. `DEPTH=-1` removes the cap.
