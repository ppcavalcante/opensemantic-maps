# impact-3: `tools/compose.py source-sink --by-origin` (C51, C66)

Change: `compose.py source-sink` gains `--by-origin`, printing source-sink
function counts per map origin (the rule-id stem, `javascript` vs
`javascript-ext-express`, C45) and in total. Without the flag the output must
not change.

Verdict: **NARROW**. Tier: **Manual** (native reads only; SMTC was reported
UNHEALTHY in the packet, so no graph legs ran). Risk: low for the existing
outputs if the flag is purely additive. Medium for the flag's own correctness,
for the reasons in §6.

## 1. Callers of `q_source_sink` and `main`

`q_source_sink` (compose.py:75) is reached only through `QUERIES["source-sink"]`
(compose.py:178), dispatched by `main()` (compose.py:182-215). Nothing imports
compose.py: `grep -rIn "compose.py|from compose|import compose"` over Makefile,
tools, build and tests finds only CLI invocations.

| caller | line | invocation | uses |
|---|---|---|---|
| Makefile `regress-go` | 285 | `compose.py … source-sink > /dev/null` | exit code, and the stderr count reaches the terminal |
| Makefile `regress-go` | 286 | `… source-sink-calls --calls …` | exit code (`q_source_sink_calls`, not the target) |
| Makefile `regress-python` | 315 | `… source-sink > /dev/null` | exit code and stderr count |
| Makefile `regress-java` | 373 | `… source-sink` | stdout listing and stderr count |
| Makefile `regress-javascript` | 454 | `… source-sink --map-only > source-sink-map.txt 2> .err` | stdout is cat'ed; **stderr is parsed** |
| Makefile `regress-javascript` | 455 | `… source-sink --json > source-sink-overlay.jsonl 2> .err` | **stderr is parsed** |
| Makefile `regress-javascript` | 456-461 | `sed -n 's/^\([0-9][0-9]*\) functions (source-sink; .*/\1/p'` on both .err files | `source-sink map N`, `source-sink +overlay N` |

Main dependent: the `regress-javascript` recipe (Makefile:454-461), which
parses compose's stderr line `N functions (source-sink; M functions with points)`
(compose.py:215). If `--by-origin` adds any line to stderr that matches
`^[0-9]+ functions (source-sink; `, `nm`/`no` become multi-line. The
`[ -n ]` guard still passes, so the printed counts would be wrong silently.

No caller passes `--by-origin` today. The design's Makefile section (03 §"Makefile")
changes `JS_RULES` and `GO_RULES`, but it does not say which recipe calls
`--by-origin`. Without one, C51's "counts reported per map origin" has no
producer in `make regress-javascript` (gap; see §6 (7)).

## 2. Tests that pin compose output

| test | file:line | what it pins |
|---|---|---|
| `T31_code_outside_a_method_is_anchored_to_its_type_and_composes` | tests/tools/test_feed.py:225-238 (helper :206) | header lines of text stdout (Java records) |
| `T31_invisible_characters_in_names_are_escaped_and_counted` | test_feed.py:270-290 | escaped header in stdout |
| `Compose.test_JS_T44_go_and_javascript_records_compose_together` | test_feed.py:612-624 | JS+Go headers; **Go lines byte-identical** (`both.stdout.endswith(go.stdout)`); `--json` function_column |
| `Compose.test_JS_T61b_…escapes…` | test_feed.py:626-641 | escaping in text and `--json` |
| `Compose.test_JS_T97c_source_sink_map_only_drops_overlay_records_first` | test_feed.py:643-657 | stderr prefix `1 functions (source-sink; ` / `2 …`; `--json` `points[].origin` = `map`/`overlay`; old records without `labels.origin` |
| `test_JS_T48_regress_wiring_…source_sink` | tests/tools/test_regress_javascript.py:177-210 | exactly one `  source-sink map \d+` and one `  source-sink \+overlay \d+` line (fullmatch); values 0 and 1; `source-sink-overlay.jsonl` shape |
| `test_T33_one_total_per_map_with_floor_and_source_sink` | tests/tools/test_regress_java.py:129-140 | `src/main/java/p/A.java:4 run\n` in stdout |

The test helper `poi()` (test_feed.py:585-591) builds records with only
`where` and `labels`, and no `rule` field. Old Go records (T97c) have no
`labels.origin`. Code that reads `r["rule"]` unconditionally would crash on
these records, even with the flag off if it reads the field outside the flag's
branch.

## 3. Do records carry what tells origin?

The feed.py record (tools/feed.py:359-386) has these fields:
- `rule` = `check_id.split(".")[-1]` (feed.py:362): the bare rule id. The
  engine's `check_id` directory prefix (for example `rules.javascript.`) is dropped.
- `labels.api`, `labels.role`, `labels.facet`.
- `labels.origin`, which is `"overlay"` if the rule metadata has `overlay`, else
  `"map"` (feed.py:385). This is a **different axis** from the map origin
  (map vs per-project overlay).
- The generated rules carry `metadata.map` (generate.py:120, `rel_map`, for
  example `maps/javascript.yaml`). Go overlay rules also carry `map` (overlay.py:126).
  **feed.py does not copy `metadata.map` into the record**. JS overlay rules have
  no `map` key (overlay_javascript.py:229-231).

Rule-id shapes (generate.py:77-81, overlay.py:118/134, overlay_javascript.py:232-234):
- map rules: `poi-<lang>-<role>-<facet>--<api>`. Today `<lang>` is the
  language, **not the map stem**. Every Go framework map's ids are `poi-go-…`,
  identical in stem to the stdlib map's (rules/go-ext-*/).
- C45 makes the Express ids `poi-javascript-ext-express-<role>-<facet>--…`.
- JS overlay rules: `overlay-poi-javascript-<role>-<facet>--<api>--<file>`. An
  unlabelled overlay id is `overlay-poi-javascript--<api>--<file>`, with **no
  role segment**.
- Go overlay rules: `overlay-poi-go-…--<pkgslug>`.
- seed rules: ids such as `poi-sink-process-exec` (test_feed.py:17, 96), with no
  language segment.

So `rule` is enough to tell `javascript` from `javascript-ext-express`
once C45 lands. The stem must be parsed carefully (see §6). It cannot tell
Go's stdlib from a Go framework map, because both are `go`.

## 4. Can Go, Python or Java compose output move?

Not if the flag is additive. `q_source_sink`, `by_function`, `load`, the sort
and both printers do not read `rule`. Go, Python and Java records are unchanged
by C45: GO_RULES gets `rules/javascript-ext-express` filtered out (design 03
§Makefile; today `GO_RULES := $(filter-out rules/javascript,$(wildcard rules/*))`,
Makefile:242, would otherwise **pull the new dir into the Go scan**). So the
inputs and the default code path are unchanged.

Ways the outputs could move:
- (a) The default path reads `r["rule"]`. KeyError on test-helper records, so T44,
  T61b and T97c fail.
- (b) The stderr count line is reworded or duplicated. T97c and the JS regress
  sed break.
- (c) The `--json` `origin` key is reused for the map stem. T97c and the JS
  `source-sink-overlay.jsonl` consumers break.
- (d) An alternative is to copy `metadata.map` into records in feed.py. That changes every
  `poi.jsonl` byte for all four languages. compose's output would not move,
  but tests that compare whole records would, and the risk widens to feed.py's
  callers.

## 5. How BASELINES' source-sink numbers are produced

- Go caddy 7 (BASELINES.md:148): `compose.py source-sink` text output, read by hand.
  The "with every map" row (BASELINES.md:282-283, caddy 23 / 18 …) comes from the
  `regress-go` compose calls (Makefile:285-286). Their stdout is discarded, so the
  count is compose's stderr line.
- Python pip 18 / borg 34 (BASELINES.md:320): Makefile:315, from the stderr count.
- Java remoting 10 / Stapler 1 (BASELINES.md:603): Makefile:373, from stdout and stderr.
- JS pm2 65/66 and verdaccio 1/1 (BASELINES.md:731): Makefile:454-461, the
  sed-parsed `source-sink map N` / `source-sink +overlay N` lines.

None of these use `--by-origin`. Once Express rules join `JS_RULES`, verdaccio's
`+overlay` count is expected to move (C51). That move comes from the scan
inputs, not from this flag.

## 6. Risks and design gaps the build must settle

1. **Stem parsing.** A naive `rule.split("-")[1]` gives `javascript` for Express ids.
   The parse has to strip `overlay-` and then `poi-`, and take the text before the first
   `-<role>-`, with role from the closed eight in schema/roles.yaml. This fails
   for unlabelled JS overlay ids (`poi-javascript--…`) and for seed ids. Simpler:
   match against the known stems longest-first, and put anything else in
   an explicit `unknown` bucket. Never drop it silently.
2. **Mixed functions.** A function whose pair has a Node source and an Express
   sink belongs to both stems. E49 says "per-origin counts summing to the total".
   That holds only if each function gets one bucket (for example
   `javascript+javascript-ext-express`). Counting it in both breaks the sum.
   Grouping must use the records `q_source_sink` returns (only the paired points).
3. **Overlay records.** Should `labels.origin: overlay` points count under their
   stem or apart? Combining `--by-origin` with `--map-only` must be defined.
4. **Name collision.** "origin" already means map vs overlay
   (`labels.origin`, `--json` `points[].origin`, TOOLING.md:286-288). Reusing
   the word for the stem is ambiguous. Keep the JSON key unchanged.
5. **stderr line format.** New lines must not match
   `^[0-9]+ functions (source-sink; ` (Makefile:456-457) or the T97c prefixes.
6. **Missing `rule`.** Use `r.get("rule")`, and refuse (or bucket) records without it
   only under the flag. This keeps old records and the test helper working.
7. **No producer.** No Makefile recipe is planned to call `--by-origin`, so C51's
   per-origin report is manual unless `regress-javascript` gains a line. The
   T48 fullmatch pins would need a third pattern in that case.
8. **Go scope.** Go maps cannot be split by rule stem (all are `poi-go-`). The flag
   should say it is defined by the C45 stem, and that it reports Go as one origin.

## Counts

Direct callers: 1 function (`main` → `q_source_sink`). There are 6 Makefile
invocations of compose across 4 recipes (5 of them are `source-sink`), and 7
tests in 3 files. The only module is tools/compose.py, with no importers. There
are no transitive Python dependents. Omitted: 0.

## SMTC receipt

| operation | argv (redacted) | status | interpretation |
|---|---|---|---|
| search symbol / callers / blast-radius / impact | not run | refused (packet: SMTC UNHEALTHY, native tools only, do not start daemon) | no graph evidence; Manual tier |
| native fallback | `grep -rIn compose.py…`, Read compose.py, feed.py:340-409, generate.py:70-130, overlay*.py ids, Makefile:242-461, test_feed.py, test_regress_*.py, BASELINES.md | run | text evidence only. It locates the callers but cannot prove there are no others outside these paths |

Limitation: the claim that `check_id` carries the rules-directory prefix
(`rules.javascript.…`) comes from test fixtures (test_feed.py:17, 96, 160), not
from a live scan.
