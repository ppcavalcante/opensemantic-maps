**Status: witnessed (stage a and stage b's checks in `scan-results/php-map/w6b/`; see Witness of record).** `FORMS` is `literal/literal/guards-off` (C135). The overlay
keeps the case-insensitive method form whatever `FORMS` says (C138). `language.exit` and
`Core.exit` are written as `$F(...)` + `(?i)^exit$` whatever `FORMS` says, and `Core.die` is
refused (C139). Cacti's scan has its own
limit, `SCAN_SECONDS_cacti ?= 3600`, so the half-limit bar is 1,800 s (C137). The witness's own
Cacti run decides that bar: stage a, started under C136's load gate. Over 1,800 s is a STOP
back to the user. C46's last resort was not taken.

## What was built

Slice 6 measures the scan cost of the generated PHP forms at full scale, before any
classification (C46, C65, C112; P32). The classification slices (8-15) then do not spend their
work on an unmeasured generator (CLAUDE.md Strategy 5). C135, C137, C138 and C139 widened the
slice to the generator, the overlay, the tests and the Makefile line below.

- **`docs/plans/php-map/evidence/synthetic-map.py`** (new; C112).
  - Usage: `--surface S --forms V --out DIR [--corpus NAME ...] [--reuse-rules | --generate-only]`,
    where V is `<function>/<method>/guards-<on|off>`. The script sets `php.FORMS` to V in its own
    process only. `--corpus`, `--reuse-rules` and `--generate-only` are Deviations 1.
  - **The synthetic map, `DIR/php.yaml`.**
    - Every one of the surface's rows whose kind has a form is an entry, but for one: 5,966
      entries in runs 1-6, 5,965 since C139. Each has one label and the default `via`
      (`typed`, `ctor`).
    - The four include/require constructs carry `skip_literal: [0]`, the form C61 and C83
      decided for them.
    - Interface (29) and enum (21) rows have no form: `php.matching` refuses them (slice 2
      judgement call 2, confirmed in C127). So they are not entries, but their method and
      property rows are. They are named on the script's `synthetic no-form:` line. The surface
      has no trait row.
    - Since C139, a row whose rule `php.matching` refuses is not an entry either. It is named
      on the `synthetic refused:` line: `Core.die`, since the engine reads `die` as `exit`.
  - **The role per kind** (Judgement calls 1).
    - The role never enters a PHP rule body (`php.matching` ignores the label), so any role
      gives a rule the shape a real entry of that kind gets.
    - The role decides two things only: the rule file, and in recall a property's forms. A
      write role (`config`, `sink`) adds a property's write sites.
    - Properties are `source/network`, since a mapped property is mostly a read (a response's
      body or headers). Functions are `sink/process-exec`, their most common role.
    - Each other kind takes a role of its own, whatever its meaning: methods
      `propagator/copy`, classes `entrypoint/rpc`, superglobals `guard/csrf`, constructs
      `crypto/hash`, streams `config/header`.
    - Sharing roles would change the generation time, not the scan. The generator's fixture
      pass checks every fixture line against every entry of its role (Limits 4), and a stream
      entry's check reads the whole surface.
  - **Validation and generation.** `build/validate.py`'s `validate` checks the map (0 errors).
    `build/generate.py`'s `build` generates it into `DIR/rules/php/` and
    `DIR/tests/php/generated/`: one rule per entry in 7 role files. An `--out` inside `rules/`,
    `tests/`, `coverage/` or `maps/` is refused.
    - After each generation the script writes `DIR/rules.manifest`. It holds the sha256 of the
      surface file (since C139), the map, `build/lang/php.py`, `build/generate.py` and
      `build/common.py`, and of every rule file.
    - `--reuse-rules` skips generation only while that manifest still holds, and exits 1
      otherwise.
    - `--generate-only` generates, writes the manifest and stops before any scan (C139). A scan
      can then start later, under a load gate, on those rules.
  - **The scans.** Per corpus, FreshRSS then Cacti, or the `--corpus` ones:
    - Inputs: the regress's own file list and slice 5's oracle TSV,
      `scan-results/php-map/regress/<corpus>/{files,oracle.tsv}`. The TSV's sha256 is printed.
    - The scan is `tools/scan.sh` with `SCAN_FILES` (so `--timeout 0`), under
      `tools/limit.py --mem-mb 8192 --seconds L`, itself under `/usr/bin/time -l`.
    - L is the corpus's `SCAN_SECONDS_<corpus>`, else `SCAN_SECONDS`, read from
      `make -pn regress-php`, as the regress's `scan_limit` reads it. That gives 1,800 s for
      FreshRSS and, since C137, 3,600 s for Cacti. The value is printed in the detail line.
    - The process tree's RSS is sampled every 2 s, and the scan is stopped over 48 GB.
    - Then `tools/feed.py` and `tools/recall.py … --map-only`.
  - **What it prints.**
    - C112's lines: `synthetic kinds:`, then per corpus `synthetic: <corpus> <s> s, <n> rules,
      forms V` and `synthetic recall: <corpus> map F/T P%`.
    - Beside them: `synthetic no-form:`, `synthetic refused:`, `synthetic generate:` (`reused` under
      `--reuse-rules`), and per corpus `synthetic detail:`. The detail line gives the limit,
      scan exit, max RSS, sampled peak, oracle sha256, points, engine errors, partial parse and
      rule parse errors.
    - A scan killed by its limit, or stopped for memory, prints `synthetic recall: <corpus> map
      not scored: …`. A scan that finished is scored even when the engine exited non-zero.
    - The script exits 1 on a non-zero engine exit or a rule parse error, else 0 (Judgement
      calls 2).
- **`build/lang/php.py`** (C135).
  - `FORMS` is `{"function": "literal", "method": "literal", "guards": False}`, the last of
    C46's three steps as C65 orders them.
  - `UNQUALIFIED_ONLY` (C135): PHP 8.4's `exit`/`die` and 8.5's `clone` function rows are
    keywords. For them the literal function form wrote `name(...)` only, because the engine
    refuses `\exit(...)`, `\die(...)` and `\clone(...)`. Run 4 shows the refusal:
    `Rule parse error … Invalid pattern for PHP`. Since C139 it is `("clone",)`, because `exit`
    and `die` no longer reach the literal form.
  - `synth` drops the `\name('a')` positive fixture line for them under the literal form.
- **`tests/tools/test_lang_php.py`** (C135).
  - Each of the 18 earlier tests sets the forms it was written for, with the module's
    `forms(...)` helper as a decorator (`function="regex", method="regex", guards=True`). No
    assertion was changed.
  - New: `test_PHP_C135_the_literal_form_writes_exit_die_and_clone_unqualified_only_and_the_engine_loads_them`.
    - Under `literal/literal/guards-off` the rule text has `exit(...)`, `die(...)` and
      `clone(...)` and no qualified spelling, while `\exec(...)` keeps both.
    - The engine loads the rules with 0 errors and gives the expected points.
    - It pinned the `die` trap (Findings 1) with `Core.die` in a role of its own, and checked
      the sink role's synthesized fixtures only. C139 moved the trap to its own test and
      dropped both: `Core.die` is refused, and every role's fixtures are checked.
- **`build/overlay_php.py` and `build/lang/php.py`'s `_method_tail`** (C138).
  - `_method_tail(name, form=None)`: `form` overrides `FORMS["method"]`.
  - The overlay calls it with `"regex"`, so its method rules fold the letter case whatever
    `FORMS` says. It has one rule per (file, entry), so C46's whole-map cost reason does not
    reach it.
  - The property tail does not read `FORMS` (property names keep their case), and neither do
    `Index`, `VIA` or the kind sets the overlay uses. They are unchanged.
  - `tests/tools/test_overlay_php.py` joins the slice's files unchanged: P49 is the red test,
    as written.
  - A forms pin there would not help. The test runs the builder as a subprocess, which reads
    the committed `FORMS`, and with the overlay's form fixed the test no longer depends on it.
  - Slice 5's +overlay measurements stand (C138).
- **`build/lang/php.py`, `exit` and `die`** (C139).
  - `EXIT` is `$F(...)` + `metavariable-regex` `(?i)^exit$`. `_construct` writes it for
    `language.exit`, and `_function` writes it for the `Core.exit` row, whatever `FORMS`
    says.
  - The engine's literal `exit(...)` skips a file that never holds the text `exit`, and this
    form has no such prefilter (Findings 1).
  - `_function` refuses `Core.die` with `Core.die: the engine reads `die` as `exit`, so no rule
    can tell the two apart; map language.exit or Core.exit, which match both (C139)`.
    `validate` does not see the refusal; `generate` raises it, as for an interface row.
  - `clone` keeps C135's handling.
  - `synth`: `Core.exit` and `language.exit` write an `exit(1);` and a `die(1);` positive.
    `Core.exit` keeps the `$o->exit('a');` look-alike, and its `\exit('a');` line was already
    gone under the literal form.
  - `name_hits`: both entries hit any `exit` or `die` not after a word character, `$`, `->`,
    `::`, `\` or a quote, since `EXIT` matches both spellings. `eval` keeps its own branch.
- **`tests/tools/test_lang_php.py`** (C139).
  - New: `test_PHP_C139_language_exit_and_core_exit_mark_die_in_a_file_that_never_says_exit`.
    - A hand rule `pattern: exit(...)` gives 0 points on a file with `die(1);`, `die;` and
      `print('x') or die();` and no `exit`: the trap, pinned.
    - Under each of `function: regex` and `literal`, the generated `language.exit` and
      `Core.exit` rules hold `(?i)^exit$` and no `pattern: exit(...)`. Each marks all three
      lines, and every synthesized fixture, each with a `die(` line, passes its rule test.
  - New: `test_PHP_C139_generating_core_die_is_refused`, under both function forms.
  - C135's test maps `Core.exit`, `Core.clone` and `standard.exec`, all sink. It no longer
    narrows to the sink role, which existed only for `Core.die`.
  - `every_body` (P30, P31) expects `Core.die`'s refusal, as it does an interface's.
- **`rules/php/poi-sink.yaml`, `tests/php/generated/poi-sink/01.php`.** Regenerated by
  `make generate` under the new `FORMS` (733.42 s, exit 0): literal method names and no guard
  branch. The seed's other role files and `coverage/php-coverage.json` are unchanged. The seed
  rule tests pass: poi-sink 8/8, poi-source 5/5.
- **`Makefile`** (C137). `SCAN_SECONDS_cacti ?= 3600` follows `SCAN_SECONDS_growthbook`, with
  a comment citing C137 and runs 4-6. Since C139 the comment says that run 4 had 3 rules fewer. `regress-php`'s `scan_limit` picks it up:
  `make -pn regress-php` prints `SCAN_SECONDS_cacti = 3600`, `SCAN_SECONDS = 1800` and
  `SCAN_SECONDS_growthbook = 3600`.
- **`tests/tools/test_regress_php.py`** (C137).
  - New: `test_PHP_C137_cactis_scan_gets_its_own_limit_and_freshrss_scan_seconds`. It runs the
    printed `regress-php` recipe's scan-limit expression in bash for each corpus, as
    `test_regress_javascript`'s EX_E44b does for growthbook.
  - Results: by default `{freshrss: 1800, cacti: 3600}`; with `SCAN_SECONDS=1234`,
    `{1234, 3600}`; with `SCAN_SECONDS_cacti=99`, `{1800, 99}`.
- **`tests/tools/test_regress_javascript.py`** (Deviations 3). EX_E44b's extractor of the
  `SCAN_SECONDS_<corpus>="…";` definitions is fixed, and its assertions are unchanged.
- **`docs/plans/php-map/evidence/witness-6.sh`** (new): the Slice 6 block in two stages, as in
  witness-5.sh.
  - Stage a runs step (1)'s synthetic scan with the committed `FORMS` value as three calls.
    - `--generate-only` generates the rules and writes the manifest.
    - `--corpus freshrss --reuse-rules`, then `--corpus cacti --reuse-rules`, scan each corpus
      on those rules, held to the manifest.
    - Each scan starts only under C136's load gate: the 5-minute load average at or below 12,
      polled every 300 s, given up after 12 h. Generation runs ungated before it (C139: until
      then the FreshRSS call generated first, so its gate guarded generation, not the scan).
    - The gate opens only on a parsed number (`l ~ /^[0-9]+(\.[0-9]+)?$/`). It logs to
      `LOGDIR/w6-gate.txt`.
    - `date` and `uptime` are logged every 60 s while each scan runs (`LOGDIR/w6-load.txt`).
  - Between the stages, this file's current lines are set from stage a's output.
  - Stage b runs step (1)'s checks (C135's kinds check, which leaves out `interface` and
    `enum`) and step (2) on stage a's output.
    - Step (1) also counts `exit=0` in `LOGDIR/w6-a.txt` (3: generation, FreshRSS, Cacti) and
      `rule parse errors 0` in the output (2), C139.
    - Step (2) compares Cacti's seconds with half of Cacti's own limit, read as above. It also
      checks that the detail line printed that limit.
    - Then the immutability check, `make check`, and the immutability check again.
- **`docs/plans/php-map/evidence/tdd-slice-6.md`**: one tdd line per change.

## Measurements

Six runs, one at a time, each detached:
`.venv/bin/python docs/plans/php-map/evidence/synthetic-map.py --surface coverage/php-api-surface.txt --forms V --out scan-results/php-map/synthetic`
(run 6 with `--corpus cacti --reuse-rules`). Logs and outputs are in
`scan-results/php-map/synthetic-runs/` (`runN.txt`, `runN.load`, `runN-out/`; run 6's gate and
load logs `run6-gate.txt`, `run6-load.txt`). Run 6's Cacti outputs and run 5's FreshRSS outputs
stay in `scan-results/php-map/synthetic/`. Nothing here is committed. The shared machine has 18
cores and 128 GB.

### The current lines, which witness step (1) greps

From the witness of record's stage a, after C139 (`bash evidence/witness-6.sh
scan-results/php-map/w6b a`, 2026-11-19 16:36:55-17:40:01; `scan-results/php-map/w6b/php-synth.txt`),
which step (1) compares them with:

- synthetic: freshrss 725.4 s, 5965 rules, forms literal/literal/guards-off
- synthetic recall: freshrss map 7133/7872 90.6%
- synthetic: cacti 1110.4 s, 5965 rules, forms literal/literal/guards-off
- synthetic recall: cacti map 19788/19865 99.6%

Cacti's 1,110.4 s is within the C137 bar of 1,800 s, half its 3,600 s limit, at 61.7% of it.

Recall rose by 25 sites on FreshRSS (7108 → 7133) and 9 on Cacti (19779 → 19788) against the
first witness, the `die`-only sites C139 expected (Findings 1). The rule count is 5,965:
`synthetic refused: Core.die`.

Stage a made three calls, each `exit=0`: `--generate-only` (743.3 s, 5,965 rules, 7 fixture
files), then FreshRSS and Cacti, each on the reused rules and each started under its own C136 gate.
The load, from `w6b/w6-gate.txt` and `w6b/w6-load.txt` (`uptime` every 60 s; the 5-minute average):
- FreshRSS: gate open at 17:04:20 at 11.15. During the scan (12 samples) min 13.11, max 23.17,
  mean 19.23; 17.17 at the end, 17:16:28.
- Cacti: gate open at 17:21:28 at 10.23. During the scan (18 samples) min 12.71, max 24.81,
  mean 20.69; 17.19 at the end, 17:40:01.

Detail lines: FreshRSS limit 1800 s, scan exit 0, max RSS 4,633,804,800, points 8657, engine
errors 9, partial parse 9, rule parse errors 0; Cacti limit 3600 s, scan exit 0, max RSS
5,652,398,080, points 21368, engine errors 0, partial parse 0, rule parse errors 0.

### The first witness (before C139; its `make check` stopped)

`bash evidence/witness-6.sh scan-results/php-map/w6 a`, 2026-11-19 14:18:46-15:31:42
(`scan-results/php-map/w6/php-synth.txt`). Its lines:
```
synthetic: freshrss 941.0 s, 5966 rules, forms literal/literal/guards-off
synthetic recall: freshrss map 7108/7872 90.3%
synthetic: cacti 1559.7 s, 5966 rules, forms literal/literal/guards-off
synthetic recall: cacti map 19779/19865 99.6%
```

Cacti's 1,559.7 s was within the C137 bar at 86.7% of it; under the old 1,800 s limit it would
have been over its 900 s bar.

The load, from `w6/w6-gate.txt` and `w6/w6-load.txt`:
- FreshRSS: the gate opened at 14:23:46 at 11.81, but that call generated first (967.9 s), so it
  guarded generation, not the scan (C139). Generation's 16 samples were 11.60-14.00. The scan
  ran from about 14:39:54 (generate end; 11.93 at 14:39:47) to 14:55:38. During it, 15 samples
  gave min 14.56, max 32.59 and mean 27.54, and the load was 23.42 at the end.
- Cacti: gate open at 15:05:38 at 10.74. During the scan (26 samples) min 12.91, max 71.43,
  mean 35.59; 48.84 at the end, 15:31:42.

Detail lines: FreshRSS max RSS 5,168,054,272, points 8691; Cacti max RSS 7,017,267,200, points
22420; engine errors 9 and 0, partial parse 9 and 0, rule parse errors 0 on both.

### Every run's lines, verbatim (history)

Runs 1-4 explored C46's fallbacks with the C135-era generator. Runs 5-6 and the first witness ran C135's final code, before C139 changed the `exit`/`die` rules; the witness of record runs the current code. Earlier
runs' lines are in code blocks, not `- ` lines, because several are identical across runs (every
FreshRSS recall line), and `- ` copies would make the witness's `grep -cxFf … slice-6.md` count
more than 4.

Run 1, `regex/regex/guards-on` (the `FORMS` committed before C135). 23:38:01-00:38:12, real
3,611.37 s. Load averages 6.57 / 8.20 / 12.77 at the start, 14.65 / 21.91 / 25.18 at the end.
Exit 1.
```
synthetic kinds: class construct function method property stream variable
synthetic no-form: enum 21 interface 29
synthetic generate: 740.1 s, 5966 rules, 7 fixture files
synthetic: freshrss 1066.9 s, 5966 rules, forms regex/regex/guards-on
synthetic recall: freshrss map 7108/7872 90.3%
synthetic detail: freshrss limit 1800 s, scan exit 0, max RSS 4936335360, sampled peak 4922769408, oracle sha256 6845476f9af5fe84d5c99017d50cbe7a23ed7f5ee25844add5453cf2f277ca8b, points 8630, engine errors 9, partial parse 9
synthetic: cacti 1801.7 s, 5966 rules, forms regex/regex/guards-on
synthetic recall: cacti map not scored: the scan was killed by its limit
synthetic detail: cacti limit 1800 s, scan exit 124, max RSS 21118976, sampled peak 6165889024, oracle sha256 f250077a9b97b41dbc49d9a4589ce6cb9dd2c24b11aa3373147987f97bb6abfa
```

Run 2, `regex/regex/guards-off` (C65: the guards are dropped first). 00:38:32-01:35:11, real
3,399.17 s. Load averages 13.82 / 21.25 / 24.86 at the start, 18.05 / 20.34 / 22.66 at the end.
Exit 0.
```
synthetic kinds: class construct function method property stream variable
synthetic no-form: enum 21 interface 29
synthetic generate: 1135.6 s, 5966 rules, 7 fixture files
synthetic: freshrss 987.2 s, 5966 rules, forms regex/regex/guards-off
synthetic recall: freshrss map 7108/7872 90.3%
synthetic detail: freshrss limit 1800 s, scan exit 0, max RSS 4930060288, sampled peak 4875419648, oracle sha256 6845476f9af5fe84d5c99017d50cbe7a23ed7f5ee25844add5453cf2f277ca8b, points 8630, engine errors 9, partial parse 9
synthetic: cacti 1270.4 s, 5966 rules, forms regex/regex/guards-off
synthetic recall: cacti map 19779/19865 99.6%
synthetic detail: cacti limit 1800 s, scan exit 0, max RSS 6973456384, sampled peak 6902464512, oracle sha256 f250077a9b97b41dbc49d9a4589ce6cb9dd2c24b11aa3373147987f97bb6abfa, points 21364, engine errors 0, partial parse 0
```

Run 3, `literal/regex/guards-off` (C46: functions to literal spellings, before C135's
keyword fix). 01:35:29-02:23:52, real 2,903.30 s. Load averages 17.41 / 20.05 / 22.50 at the
start, 12.63 / 19.80 / 21.96 at the end; 24-31 during Cacti's scan. Exit 1.
```
synthetic kinds: class construct function method property stream variable
synthetic no-form: enum 21 interface 29
synthetic generate: 959.9 s, 5966 rules, 7 fixture files
synthetic: freshrss 687.5 s, 5966 rules, forms literal/regex/guards-off
synthetic recall: freshrss map 7108/7872 90.3%
synthetic detail: freshrss limit 1800 s, scan exit 0, max RSS 5198938112, sampled peak 5224464384, oracle sha256 6845476f9af5fe84d5c99017d50cbe7a23ed7f5ee25844add5453cf2f277ca8b, points 8492, engine errors 9, partial parse 9
synthetic: cacti 1252.9 s, 5966 rules, forms literal/regex/guards-off
synthetic recall: cacti map not scored: the scan was exit 2
synthetic detail: cacti limit 1800 s, scan exit 2, max RSS 5564628992, sampled peak 5514493952, oracle sha256 f250077a9b97b41dbc49d9a4589ce6cb9dd2c24b11aa3373147987f97bb6abfa
```
Cacti's scan finished and wrote its JSON (20,275 results). The engine's exit 2 comes from 3
`Rule parse error`s, the qualified keyword spellings C135 removed. The scan was scored by hand
afterwards, with the script's own feed and recall commands: `tools/feed.py … --root corpus/cacti`
exit 0, `tools/recall.py scan-results/php-map/synthetic/php.yaml
scan-results/php-map/regress/cacti/oracle.tsv … --scan … --map-only` exit 0. Its line, in the
script's form:
```
synthetic recall: cacti map 19779/19865 99.6%
```

Run 4, `literal/literal/guards-off` (C46: methods to literal names), by the script as changed
after run 3 (Deviations 2), before C135's keyword fix. 02:24:52-03:01:59, real 2,227.55 s. Load
averages 10.05 / 17.77 / 21.05 at the start, 12.46 / 17.62 / 18.54 at the end; 17-26 during
Cacti's scan. Exit 1 (the 3 rule parse errors).
```
synthetic kinds: class construct function method property stream variable
synthetic no-form: enum 21 interface 29
synthetic generate: 842.0 s, 5966 rules, 7 fixture files
synthetic: freshrss 509.1 s, 5966 rules, forms literal/literal/guards-off
synthetic recall: freshrss map 7108/7872 90.3%
synthetic detail: freshrss limit 1800 s, scan exit 0, max RSS 6095175680, sampled peak 6120554496, oracle sha256 6845476f9af5fe84d5c99017d50cbe7a23ed7f5ee25844add5453cf2f277ca8b, points 8492, engine errors 9, partial parse 9, rule parse errors 3
synthetic: cacti 872.0 s, 5966 rules, forms literal/literal/guards-off
synthetic recall: cacti map 19779/19865 99.6%
synthetic detail: cacti limit 1800 s, scan exit 2, max RSS 6701039616, sampled peak 6702333952, oracle sha256 f250077a9b97b41dbc49d9a4589ce6cb9dd2c24b11aa3373147987f97bb6abfa, points 20275, engine errors 0, partial parse 0, rule parse errors 3
```

Run 5, `literal/literal/guards-off`, the final code (C135: the keyword rules now load).
07:59:24-08:59:56, real 3,632.11 s. Load averages 6.63 / 7.10 / 5.27 at the start, 55.96 /
53.81 / 55.34 at the end; 40-106 from other users' jobs during Cacti's scan (C136). Exit 1
(Cacti killed).
```
synthetic kinds: class construct function method property stream variable
synthetic no-form: enum 21 interface 29
synthetic generate: 634.7 s, 5966 rules, 7 fixture files
synthetic: freshrss 1194.2 s, 5966 rules, forms literal/literal/guards-off
synthetic recall: freshrss map 7108/7872 90.3%
synthetic detail: freshrss limit 1800 s, scan exit 0, max RSS 6293749760, sampled peak 6319259648, oracle sha256 6845476f9af5fe84d5c99017d50cbe7a23ed7f5ee25844add5453cf2f277ca8b, points 8691, engine errors 9, partial parse 9, rule parse errors 0
synthetic: cacti 1800.7 s, 5966 rules, forms literal/literal/guards-off
synthetic recall: cacti map not scored: the scan was killed by its limit
synthetic detail: cacti limit 1800 s, scan exit 124, max RSS 21282816, sampled peak 5704531968, oracle sha256 f250077a9b97b41dbc49d9a4589ce6cb9dd2c24b11aa3373147987f97bb6abfa
```
Before run 6, run 5's rules were checked against a fresh generation with the final code
(1,276.3 s). Normalising the map path, 0 rule files differed, so run 6 reuses them, and the
manifest was written then.

Run 6, Cacti alone, `literal/literal/guards-off`, the final code, run 5's rules
(`--corpus cacti --reuse-rules`, C136). It was started under C136's load gate: the gate polled
from 09:25:11 (5-minute load 28.44) and opened at 12:50:13 at 8.96. Real 1,508.85 s, 12:50:13
to 13:15:21. Exit 0.
```
synthetic kinds: class construct function method property stream variable
synthetic no-form: enum 21 interface 29
synthetic generate: reused, 5966 rules, 7 fixture files
synthetic: cacti 1505.3 s, 5966 rules, forms literal/literal/guards-off
synthetic recall: cacti map 19779/19865 99.6%
synthetic detail: cacti limit 1800 s, scan exit 0, max RSS 6141427712, sampled peak 6149701632, oracle sha256 f250077a9b97b41dbc49d9a4589ce6cb9dd2c24b11aa3373147987f97bb6abfa, points 22420, engine errors 0, partial parse 0, rule parse errors 0
```
Its detail line reads `limit 1800 s`: it ran before C137 set Cacti's limit. The script reads the
limit through `make -pn`, so it now prints 3,600 s for Cacti.

Run 6's load, from `run6-load.txt` (25 samples during the scan, the start and end lines aside):

| | 1-min | 5-min | 15-min |
|---|---|---|---|
| at the start (12:50:13) | 5.53 | 8.96 | 15.41 |
| minimum during | 17.97 | 11.77 | 16.00 |
| maximum during | 36.00 | 31.47 | 27.05 |
| mean during | 27.63 | 25.42 | 22.88 |
| at the end (13:15:21) | 17.50 | 23.83 | 24.93 |

The 1-minute load was 25.86 two minutes after the start, and the 5-minute load stayed above 20
from 12:54 on. The gate fixes only the load at the start.

### Time, per run

| Run | `FORMS` | FreshRSS wall (user CPU) | Cacti wall (user CPU) | Cacti limit, bar | Cacti |
|---|---|---|---|---|---|
| 1 | regex/regex/guards-on | 1,066.9 s (8,869 s) | killed at 1,800 s | 1,800 s, 900 s | over |
| 2 | regex/regex/guards-off | 987.2 s (7,038 s) | 1,270.4 s (11,506 s) | 1,800 s, 900 s | over |
| 3 | literal/regex/guards-off | 687.5 s (5,382 s) | 1,252.9 s (11,914 s) | 1,800 s, 900 s | over |
| 4 | literal/literal/guards-off, 3 rules unparsed | 509.1 s (4,907 s) | 872.0 s (9,467 s) | 1,800 s, 900 s | within (96.9%) |
| 5 | literal/literal/guards-off | 1,194.2 s (7,477 s) | killed at 1,800 s | 1,800 s, 900 s | over |
| 6 | literal/literal/guards-off, Cacti only | — | 1,505.3 s (13,171 s) | 3,600 s, 1,800 s (C137) | within (83.6%) |

- Wall is the script's own timing of `limit.py` and `scan.sh`. User CPU is
  `/usr/bin/time -l`'s, and the engine runs on 7-11 cores.
- The machine is shared, so the step-to-step differences mix the forms' cost with the load:
  - Cacti's user CPU did not fall with literal functions (11,506 → 11,914 s). It fell 21%
    with literal methods (→ 9,467 s).
  - FreshRSS's fell at every step of runs 1-4: 8,869 → 7,038 → 5,382 → 4,907 s.
  - Run 1's Cacti scan was killed, so the guards' own Cacti cost is not separable from the
    load.
- Runs 4 to 5/6 differ in the forms by three rules only. Those are `Core.exit`, `Core.die` and
  `Core.clone`, which run 4's engine dropped and C135 made loadable.
  - Their user CPU still grew: FreshRSS 4,907 → 7,477 s (+52%), Cacti 9,467 → 13,171 s
    (+39%), under higher load.
  - Whether contention inflates the CPU (shared cores and caches) or the three rules cost
    that much is not measured (Limits 1).

Per rule at run 6: Cacti 1,505.3 s / 5,966 rules = 0.252 s wall (2.21 s of user CPU) per rule. At the witness of record: 1,110.4 s / 5,965 rules = 0.186 s wall per rule (12,655.62 s of user CPU, 2.12 s per rule; `synthetic/cacti/time.txt`).
No per-rule split was measured: `scan.sh` passes no `--time`.

### Peak RSS

The sampled tree peak (the engine and its wrappers) was 4.9-6.3 GB on FreshRSS and 5.5-6.9
GB on Cacti, against Express's 19 GB. `/usr/bin/time -l`'s maximum agrees within 1% wherever the
scan finished. It reads 21 MB for the killed Cacti scans (runs 1 and 5), because the killed
engine is not counted, so the sampled 6.17 and 5.70 GB stand there. `--mem-mb` is not enforced
on macOS.

### Recall cost of each fallback (the difference of the recall lines, and what they cannot see)

The recall lines score only oracle sites, and the oracle counts every `exit` and `die` site
under `language.exit`, never under the `Core.exit` function row. So a point `Core.exit` gains or
loses is an over-match to recall, and a fallback that costs `Core.exit` sites shows no recall
cost. The table below the bullets gives those points per run, from each run's `recall-map.txt`
(outside test files, C130).

- **Guards dropped** (run 1 → 2):
  - FreshRSS 7108/7872 → 7108/7872, a cost of 0. Its points are the same 8,630, by (api,
    file, line, column).
  - Cacti cannot be differenced: run 1's scan was killed, with no recall line. Dropping a
    guard only removes a suppression, so it cannot lose a point. It can add C24's two
    over-matches back (C65).
- **Functions to literal spellings** (run 2 → 3):
  - The recall lines are unchanged: FreshRSS 7108/7872 → 7108/7872, and Cacti 19779/19865 →
    19779/19865 (hand-scored). That is not a cost of 0. The literal `Core.exit` reaches 88
    and 1,070 sites, against the regex form's 113 and 1,079. It misses the 25 and 9 `die`
    sites in files that never say `exit` (Findings 1). Runs 5-6 measure that, once C135 made
    the rule load. The recall lines cannot see it (above).
  - Points fell 8,630 → 8,492 on FreshRSS and 21,364 → 20,275 on Cacti, and over-match fell
    135 → 6 and 1,100 → 11. That fall was mostly the 3 keyword rules the engine could not
    parse in runs 3-4, so `Core.exit` and `Core.clone` gave no point at all (113 + 16 and
    1,079 + 5).
  - The rest: on Cacti, 5 `standard.call_user_func` points sat on `($this->prop)(…)` calls of
    a callable property, none an oracle site (`lib/CactiForm.php:57`, `:97`;
    `lib/Console/Command/LegacyScriptCommand.php:83`, `:124`, `:139`). The literal form drops
    them.
- **Methods to literal names** (run 3 → 4):
  - FreshRSS and Cacti recall are unchanged, a cost of 0. The points are identical on both
    corpora.
  - Neither corpus calls a mapped method in another letter case, so the known loss (probe-1
    §3) is not measured here (Limits 2).
- **C135's keyword fix** (run 4 → runs 5/6):
  - The recall lines are unchanged: FreshRSS 7108/7872, Cacti 19779/19865.
  - Points rose 8,492 → 8,691 (FreshRSS, run 5's scan; recall counts 8,007 → 8,199 outside
    test files) and 20,275 → 22,420 (Cacti).
  - Over-match rose 6 → 198 and 11 → 2,156, and precision fell to 97.6% and 90.4%. Every
    added over-match is one of the three keyword rows (Findings 2).
- **C139** (measured by the witness of record's stage a, `scan-results/php-map/w6b/`). `language.exit` and
  `Core.exit` take the `$F(...)` form, and `Core.die` is refused.
  - Expected before the run: `language.exit` 113/113 and 1079/1079, so recall rises by 25 and 9
    sites, to 7133/7872 and 19788/19865; over-match FreshRSS 198 − 88 (`Core.die`) + 25
    (`Core.exit`) = 135, Cacti 2,156 − 1,070 + 9 = 1,095.
  - Measured (`synthetic/<corpus>/recall-map.txt`): `language.exit` 113/113 and 1079/1079 (100%);
    recall 7133/7872 (90.6%) and 19788/19865 (99.6%); `Core.exit` 113 and 1,079 points; over-match
    135 and 1,095, precision 98.3% and 94.9%; points 8,161 and 21,368 (recall's count). Every
    expected value held.
  - Probe, the die-only files only (`scan-results/php-map/probe-c139/`):
    - The generated `language.exit` and `Core.exit` rules were scanned over the 12 FreshRSS and
      3 Cacti files that hold an oracle `language.exit` site and never contain `exit`.
    - Each rule gave 27 and 9 points, 0 errors. Every `language.exit` point's (file, line) is
      one of the oracle's 27 and 9 sites there, and vice versa.
    - A hand rule `pattern: exit(...)` gives 0 on the same files.
    - FreshRSS's 27 include the 2 in its test file, which recall drops, so the expected
      recall gain is 25 and 9.

`Core.exit`, `Core.die` and `Core.clone` points per run (all over-matches to recall), with
`language.exit` found/oracle:

| Runs | Function form | `language.exit` | `Core.exit` | `Core.die` | `Core.clone` |
|---|---|---|---|---|---|
| 1-2 | regex | 88/113, 1070/1079 | 113, 1,079 | 0, 0 | 16, 5 |
| 3-4 | literal, 3 rules unparsed | 88/113, 1070/1079 | 0, 0 | 0, 0 | 0, 0 |
| 5-6 | literal (C135) | 88/113, 1070/1079 | 88, 1,070 | 88, 1,070 | 16, 5 |

FreshRSS first, then Cacti. Cacti's run 1 was killed, so its regex column is run 2's.

## Findings

1. **PHP's `die` is `exit`, and the literal pattern `exit(...)` misses a file that never says
   `exit`** (C139).
   - The engine reads `die` as `exit`, one construct. Its literal pattern `exit(...)` (or
     `die(...)`) prefilters on the text `exit`, so a file with only `die(1); die;` gets no
     point. With a `// exit` comment the same file gives one.
   - The trap is in the literal pattern, not in the engine as a whole. `$F(...)` with a
     metavariable-regex has no such prefilter, and under it `(?i)^exit$` matches both
     spellings in any file.
   - **`language.exit`** was the literal `exit(...)` under every form, so it found 88/113 on
     FreshRSS and 1070/1079 on Cacti in every run. Every miss is a `die` in a file that never
     contains `exit`. From the oracle TSVs: FreshRSS has 27 such sites in 12 files, 2 of them
     in `tests/cli/cli-parser-test.php`, which recall drops as a test file (C130), so 25.
     Cacti has 9 in 3 files.
   - **`Core.exit`** gave 113 and 1,079 points under the regex form (run 2: every site), and 88
     and 1,070 under the literal form (runs 5-6). The recall lines do not show this, because
     the oracle counts these sites under `language.exit`.
   - **`Core.die`** gave 0 points under the regex form: the engine names the callee `exit`, so
     `(?i)^\?die$` never matches. Under the literal form it gave the same lines as `exit`.
     Its synthesized fixture, with no `exit` in the file, fails its own rule.
   - **The fix (C139).** `language.exit` and `Core.exit` are written as `$F(...)` +
     `(?i)^exit$` whatever `FORMS` says, and the generator refuses `Core.die`.
     `test_PHP_C139_…` pins both the trap (a hand rule `pattern: exit(...)` gives 0 points on a
     die-only file) and the fix (both entries mark `die(1);`, `die;` and `… or die();` under
     either function form).
2. **The `Core.exit`, `Core.die` and `Core.clone` function rows over-match the constructs.**
   PHP 8.4 declares `exit` and `die` as functions, and 8.5 declares `clone`. Their rows'
   unqualified spelling is the construct itself.
   - Under the C135 form, `Core.exit` and `Core.die` each marked every `exit` and `die`
     construct in a file that says `exit`: 88 each on FreshRSS (run 5) and 1,070 each on Cacti
     (run 6). `Core.clone` marked 16 and 5 `clone` uses.
   - Under the regex form, `Core.exit` marked 113 and 1,079 and `Core.clone` 16 and 5 (run 2),
     with `Core.die` at 0. Counts are outside test files.
   - The oracle counts these sites as `language.exit`/`clone`, not as the function rows, so
     the over-matches cost precision on the recall lines: 97.6% on FreshRSS and 90.4% on
     Cacti, against run 4's near 100%.
   - Since C139, `Core.die` gives no rule, and `Core.exit`'s points are `language.exit`'s
     lines. A site holds both ids where both are mapped.
   - In a classified map, the function rows and the `language.exit` construct must be decided
     together (C126 already set `Core.exit`/`Core.die` beside `language.exit`). Mapping both
     gives one site two ids.

## Limits

1. **The time watch, and its load dependence** (C137; in the style of Known limits Express (j)).
   - The witness bar for Cacti's synthetic scan is 1,800 s, half its own 3,600 s limit.
   - One rule set took 1,505.3 s (run 6, mean 5-minute load 25.4 during the scan) and
     1,559.7 s (the first witness, mean 35.6), and was killed at 1,800 s (run 5, load 40-106).
     Run 4's 872.0 s ran on that set less the three keyword rows its engine could not parse,
     at load 17-26.
   - C139 changes the set again: two rules take the `$F(...)` form, and `Core.die`'s is
     gone. On that set the witness of record's Cacti scan took 1,110.4 s (61.7% of the bar),
     gated open at 10.23, mean 5-minute load 20.69 during the scan (max 24.81).
   - The wall time follows other users' load, and so, apparently, does the user CPU: 9,467 s
     in run 4 against 13,171 s in run 6, with the three rows' own cost unseparated.
   - C136's gate fixes only the load at the start: run 6 opened at 8.96, and the 5-minute
     load rose above 20 within four minutes.
   - A busier witness run can land over 1,800 s with these rules, which is a STOP (C137).
   - The classified map's rules are a subset (Limits 5), so its regress scan is expected to be
     cheaper. Its Cacti scan is watched against the same 3,600 s limit, and the cause of a
     jump is not measured.
2. **The literal method form loses another letter case.** PHP method names are
   case-insensitive, and the literal name matches its own case only (probe-1 §3). The regex
   form matched any case. Neither corpus calls a mapped method in another case, so the loss is
   unmeasured, not zero.
   - The `test_lang_php` tests whose fixtures do so (P24, P25, P27, C24, C124, among the 18
     pinned) run under the regex forms they were written for (C135), so no test checks the
     loss under the committed forms.
   - A corpus that spells `$pdo->Query(…)` gets no point from the map alone under the committed
     `FORMS`. The overlay still folds the case (C138), so it gets one there where the oracle
     has a fact for the receiver. The same loss holds for a qualified function in another case
     (probe-1 §1), which the overlay does not cover.
3. **No per-rule or per-kind split.** `scan.sh` runs without `--time`, so the cost per kind
   is unmeasured. The time per rule above is the scan's total divided by the rule count. Rule
   text is dominated by the method rules: 22 MB of 28 MB with the regex forms, 19 MB with the
   literal names.
4. **Generation of a large role is slow.**
   - `generate.build` took 634.7-1,135.6 s per synthetic run, and 1,276.3 s for run 5's
     regeneration check. In run 4, 13 of its 14 minutes went to the sink role's fixtures (its
     2,580 functions); the role directories' timestamps show it.
   - The fixture pass checks every fixture line against every entry of its role (`name_hits`,
     a regex per function entry). That is quadratic in the role's size. It was not profiled.
   - `make generate` on the seed map took 733.42 s under the new `FORMS`.
   - A classified map with many functions in one role will make `make generate` and
     `make check`'s drift step slow, before any scan.
5. **The synthetic map bounds the classified map from above.** It maps every row with a form,
   one label each, so its rules are a superset of any classified map's for the same forms.
   - Real entries will be fewer, with `skip_literal` and `via` chosen per entry, and some
     with several labels. A row with several labels gives several rules, but each has the
     shape of the one synthetic rule.
   - Its cost is an upper bound for the same forms, not a prediction of the classified map's.
6. **Run 1's Cacti recall is unknown.** The scan was killed at the limit, so the guards' recall
   cost on Cacti is argued from the form (a guard only suppresses), not measured.
7. **C24's two over-matches return with the guards dropped** (C65, known limit). Without the
   `e4` and `p1` file-text guards, a free-function rule marks a call to a project function of
   the same name declared below its call in the same namespace, and a class rule marks an
   unimported simple class name inside a namespace that names a project class.
   - FreshRSS measured 0 added points from dropping the guards: run 1 and run 2 have the same
     8,630 points, by (api, file, line, column).
   - Cacti's guards-on scan (run 1) was killed, so its cost there is not measured.
   - A point of this kind can add a function to `source ∩ sink`; on a guard or sanitizer entry
     it can drop one from `sink − guard` or `sink − sanitizer` (as Known limits Java (e)).

## Deviations

1. **`--corpus`, `--reuse-rules` and `--generate-only` were added to `synthetic-map.py`**
   (C136, C139; no tdd line, since it is an evidence script).
   - `--corpus NAME` (repeatable, default both) scans only the named corpora. With only
     `cacti`, Cacti's lines keep C112's formats.
   - `--reuse-rules` keeps the rules an earlier generation wrote, only while `rules.manifest`
     holds. The manifest holds the sha256 of the surface file (since C139), the map, the three
     generator sources and every rule file. Otherwise it exits 1 rather than regenerate.
   - `--generate-only` (C139) generates, writes the manifest and stops. It refuses
     `--corpus` and `--reuse-rules`.
   - Run 6 used `--corpus` and `--reuse-rules`. The first witness's FreshRSS call generated
     before its scan, so its gate guarded generation. Since C139, stage a generates first,
     then each scan reuses the rules under its own gate.
   - Since C139 the script also prints `synthetic refused:` and leaves out rows the generator
     refuses (`Core.die`).
2. **The script was changed between runs 3 and 4.**
   - A finished scan with a non-zero engine exit is now scored, and the `detail` line counts
     rule parse errors.
   - Before, run 3's Cacti scan was left unscored. Its recall line above was scored by hand,
     with the same commands.
   - Run 1's killed scan is unscored either way.
3. **`tests/tools/test_regress_javascript.py` was edited, outside C137's files.**
   - The Makefile line turned EX_E44b red: `{'growthbook': '1800', …} != {'growthbook':
     '3600', …}`.
   - Its regex `(?:^|; |\\\n\s*)(SCAN_SECONDS_…="…"; )` needs `; ` before each definition.
     The recipe prints two adjacent ones, `SCAN_SECONDS_cacti="3600";  SCAN_SECONDS_growthbook="3600"; `,
     and the first match takes that `; `.
   - The extractor is now `(?<![\w$])(SCAN_SECONDS_…="…"; )`, in this test and in the new PHP
     one. The new PHP one passed only because `cacti` prints first. No assertion was changed.
   - `test_regress_javascript` is in `PHP_SHARED_TESTS`, so `make php-test` needs it green.
4. **Earlier runs' lines are in code blocks.** Only the current four C112 lines are
   `- synthetic…` lines, because identical lines across runs would break the witness's count
   of 4.
5. **Witness step (1)'s kinds check leaves out `interface` and `enum`** (C127, C135). Stage
   a's three calls each print the kinds line, so the check sorts it with `sort -u`.
6. **`tests/tools/test_regress_php.py` was edited, outside C137's files** (C137 widens slice 6
   to the Makefile line and `synthetic-map.py` only).
   - It holds C137's red test, `test_PHP_C137_cactis_scan_gets_its_own_limit_and_freshrss_scan_seconds`
     (tdd line 4): it runs the printed `regress-php` recipe's scan-limit expression for each
     corpus, so the Makefile line is checked by a test, not only by `make -pn`.
   - It is a new test; no existing assertion in the file changed.

## Judgement calls to confirm

1. **The role per kind** (What was built). Roles were chosen for the rule file and recall's
   property forms only, since PHP's rule body ignores the label. Properties are `source`, so
   recall counts their reads, not their writes.
2. **Rule parse errors fail the script.** An engine exit of 2 from rules it cannot parse makes
   `synthetic-map.py` exit 1, while it still prints the recall lines. A rule the engine
   drops is a silent hole in the map, so it is a defect, not a warning. After C135 no rule
   fails to parse (runs 5-6: 0).
3. **The per-corpus limit** (C137). Cacti's `SCAN_SECONDS_cacti ?= 3600` applies to every
   Cacti scan of `regress-php`, not only the synthetic one. So the classified map's regress
   gets the same 3,600 s, and its time watch is against that. FreshRSS keeps 1,800 s.
4. **The overlay keeps the case-insensitive method form** (C138, resolved).
   - C135's `FORMS` had made the overlay's method rules literal too, because
     `build/overlay_php.py` takes its tails from `build/lang/php.py`.
   - P49's engine test then failed: `src/A.php:6` `$this->db->QUERY($x); // ruleid` was not
     marked.
   - The user chose that the overlay keep the case-folding form: one rule per (file, entry), so
     the cost reason does not apply, and P49 stays as written.
   - So the case loss of Limits 2 is the map alone's, not the overlay's.
5. **`exit` and `die`** (C139, resolved; Findings 1).
   - `language.exit` and `Core.exit` are written as `$F(...)` + `(?i)^exit$` whatever `FORMS`
     says, so a die-only file gets its point.
   - `Core.die` is refused at generation, since no rule can tell `die` from `exit`. A
     classifier maps `language.exit` or `Core.exit`.
   - The cost: the regex form's per-rule cost on two rules.

## Checks run here

- C139 round (after the exit/die fix, the Minors and `make generate`):
  - `make generate`: exit 0, real 759.26 s. Under `rules/` and `tests/*/generated/` only the
    C135 changes to `rules/php/poi-sink.yaml` and `tests/php/generated/poi-sink/01.php`
    remain, since the seed map maps no `exit` or `die`.
  - `make php-test`: exit 0, real 668.98 s.
    - `PHP_TEST_MODULES`: `Ran 119 tests in 107.341s`, `OK (skipped=2)` (P46b, P54).
    - `PHP_SHARED_TESTS`: `Ran 208 tests in 561.124s`, `OK (skipped=2)` (P69, APFS).
  - The immutability check after it: `diff=0`, `status=0`.
  - The probe above.
  - Logs: `scan-results/php-map/synthetic-runs/make-generate-c139.log`, `php-test-c139.log`.
- `make php-test` (C138 round, after the overlay fix): exit 0, real 881.78 s.
  - `PHP_TEST_MODULES`: `Ran 117 tests in 167.572s`, `OK (skipped=2)`, the skips being
    P46b and P54 (`PHP_MEASURE unset`).
  - `PHP_SHARED_TESTS`: `Ran 208 tests in 713.486s`, `OK (skipped=2)`, the skips being P69
    (`PHP_MEASURE unset`) and the APFS file-name test.
- The C137 round's `make php-test` failed P49 only (`Ran 117 tests`, `FAILED (failures=1,
  skipped=2)`). The shared modules, run alone, gave `Ran 208 tests`, `OK (skipped=2)`.
- Single tests, red then green: `tdd-slice-6.md`.
- The immutability check, after it: `diff=0`, `status=0`.
- Witness stage b's checks (no `make check`) on the current lines, run 5's FreshRSS and run 6's
  Cacti, with the detail line's limit as the script now prints it. They printed `2`, `2`, `4`,
  `limit 3600`, `1`, `within`, `diff=0` and `status=0`.
- Logs: `scan-results/php-map/synthetic-runs/php-test-c137.log`, `php-shared-c137.log` and
  `php-test-c138.log`.

## Witness of record

`bash docs/plans/php-map/evidence/witness-6.sh scan-results/php-map/w6b a`, then `… b`, run by the main agent on 2026-11-19 after C139. Step (1) compares this file's current lines with the run, so the main agent set them from stage a's `php-synth.txt` between the stages.

- Stage a, 16:36:55-17:40:01 (load 9.80 / 9.84 / 9.55 at the start): `literal/literal/guards-off`; three calls, each `exit=0`: `--generate-only` (743.3 s, 5,965 rules, `synthetic refused: Core.die`), FreshRSS (gate open 17:04:20 at 11.15; 725.4 s) and Cacti (gate open 17:21:28 at 10.23; 1,110.4 s). The lines and loads are in Measurements.
- Stage b, 17:40:50-19:59:32:
  - (1) the kinds diff printed nothing; `synthetic:` lines 2; `synthetic recall:` lines 2; the four lines found in this file 4; `exit=0` 3; `rule parse errors 0` 2.
  - (2) `limit 3600`; the Cacti detail line with that limit 1; `within` (1,110.4 s against 1,800 s).
  - The immutability check: `diff=0`, `status=0`.
  - (4) `make check` exit 0, 17:40:50-19:59:32, real 8,322.09 s: `Ran 840 tests in 4994.863s`, `OK (skipped=116)`, `--- passed=338 failed=0 no-fixture=0 ---`. Load average after: 4.99 / 5.21 / 5.54.
  - The immutability check after `make check`: `diff=0`, `status=0`.
- Code review re-check's new Minor (the refused row unchecked) was fixed after the run, since the script was running: stage b now also runs `grep -cx 'synthetic refused: Core.die'` and `grep -c '^synthetic refused: '`. Run by hand on `w6b/php-synth.txt` they print 3 and 3.

An earlier witness (`scan-results/php-map/w6/`, before C139) passed stage b's checks; its `make check` was stopped by the main agent at C139 (Measurements, "The first witness"). Logs of record: `scan-results/php-map/w6b/` (`w6-a.txt`, `php-synth.txt`, `w6-gate.txt`, `w6-load.txt`, `w6-short.txt`, `w6-check.log`), uncommitted.

## tdd lines

In `docs/plans/php-map/evidence/tdd-slice-6.md`: C135's generator test, `FORMS` with the tests'
forms pinned, the witness kinds check, C137's Makefile line and its extractor fix, and C138's
overlay method form (P49), and C139's exit/die form, the `Core.die` refusal and C135's
test widened back to every role.

The 9 lines of `tdd-slice-6.md`, in order, are copied here.

tdd: test_PHP_C135_the_literal_form_writes_exit_die_and_clone_unqualified_only_and_the_engine_loads_them — red: AssertionError: '\\exit(' unexpectedly found in "rules:\n- id: poi-php-sanitizer-allowlist--Core-die … - pattern: die(...)\n  - pattern: \\die(...) … - pattern: exit(...)\n  - pattern: \\exit(...) … - pattern: clone(...)\n  - pattern: \\clone(...) …" : Core.exit: the engine refuses the qualified spelling (C135) (the engine's refusal itself: slice-6.md run 3, `Rule parse error … Invalid pattern for PHP` for the three rules). A first green attempt failed on the test's rule test of the synthesized fixtures: `poi-php-sanitizer-allowlist--Core-die … missed lines: [7]`. The engine reads the pattern `die(...)` as `exit(...)` and skips a file that never says `exit`, so the test now runs the rule test on the sink role's fixtures only and pins the trap (a `die(1);` file gives no point; with `// exit` it gives Core.die and Core.exit) — green: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php.RuleTests.test_PHP_C135_…` passed (`build/lang/php.py`: `UNQUALIFIED_ONLY`, `_qualified_spelling`, `_function`, and `synth` drops the `\name('a')` positive for them under the literal form)
tdd: FORMS = literal/literal/guards-off with each test of tests/tools/test_lang_php.py pinning its forms (C135) — red: with `build/lang/php.py`'s FORMS set and the tests unchanged, `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php`: `Ran 19 tests`, `FAILED (failures=9, errors=1)`: FAIL C124, C24 (via ctor), P21, P24, P25, P27, P30, P78, P79; ERROR P31 (`ValueError: standard.fFoo$X: function 'fFoo$X' is outside the PHP name grammar (C74)`) — green: each test decorated with the module's `forms(...)` helper (the 18 earlier rows `function="regex", method="regex", guards=True`, the forms they were written for; C135's `literal/literal/guards-off`), no assertion changed: the same command, `Ran 19 tests`, `OK`
tdd: witness-6.sh step (1)'s kinds check leaves out interface and enum (C127, C135) — red: the plan's line on run 4's output printed `> enum` and `> interface` (diff=1) — green: the line with `grep -vxE 'interface|enum'` on the surface side printed nothing (diff=0); run 4's `synthetic no-form: enum 21 interface 29` line is unchanged
tdd: test_PHP_C137_cactis_scan_gets_its_own_limit_and_freshrss_scan_seconds (Makefile `SCAN_SECONDS_cacti ?= 3600`, C137) — red: `.venv/bin/python -m unittest tests.tools.test_regress_php.Selectors.test_PHP_C137_…`: `AssertionError: {'freshrss': '1800', 'cacti': '1800'} != {'freshrss': '1800', 'cacti': '3600'}`, `FAILED (failures=1)` — green: the Makefile line after `SCAN_SECONDS_growthbook`, the same command `Ran 1 test`, `OK`; `make -pn regress-php` prints `SCAN_SECONDS_cacti = 3600`, `SCAN_SECONDS = 1800`, `SCAN_SECONDS_growthbook = 3600`
tdd: EX_E44b's definitions extractor reads adjacent `SCAN_SECONDS_<corpus>` definitions (slice-6.md Deviations 3) — red: with the Makefile line, `.venv/bin/python -m unittest tests.tools.test_regress_javascript.ExpressLists.test_EX_E44b_…`: `AssertionError: {'pm2': '1800', 'verdaccio': '1800', 'growthbook': '1800'} != {… 'growthbook': '3600'}` (the recipe prints `SCAN_SECONDS_cacti="3600";  SCAN_SECONDS_growthbook="3600"; ` and the regex `(?:^|; |\\\n\s*)(…)` loses the second) — green: the extractor `(?<![\w$])(SCAN_SECONDS_[A-Za-z0-9_]+="[^"]*"; )` in both tests, no assertion changed: EX_E44b and C137 together `Ran 2 tests`, `OK`
tdd: test_PHP_P49_the_overlay_reloads_in_the_engine_and_marks_exactly_the_ruleid_lines (the overlay keeps the case-insensitive method form whatever FORMS says, C138) — red: under C135's committed FORMS, before the fix, `PHP_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_overlay_php.Overlay.test_PHP_P49_…`: `AssertionError: Lists differ: …`, the one missing element `+  ('src/A.php', 6, 'PDO.PDO.query')` (`$this->db->QUERY($x); // ruleid`), `Ran 1 test`, `FAILED (failures=1)` — green: `build/lang/php.py` `_method_tail(name, form=None)` (form overrides FORMS["method"]) and `build/overlay_php.py` calling it with "regex", the test unchanged: the same command, `Ran 1 test`, `OK`
tdd: test_PHP_C139_language_exit_and_core_exit_mark_die_in_a_file_that_never_says_exit and test_PHP_C139_generating_core_die_is_refused (EXIT `$F(...)` + `(?i)^exit$` for language.exit and Core.exit whatever FORMS says; Core.die refused; C139) — red: `PHP_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_lang_php.RuleTests.test_PHP_C135_… …test_PHP_C139_language_exit_… …test_PHP_C139_generating_core_die_is_refused`: C135 `... ok` (its sink-role narrowing and Core.die entry removed: they existed only for Core.die); C139 exit (function='regex') and (function='literal') `FAIL`: `AssertionError: 'pattern: exit(...)' unexpectedly found in "# GENERATED from scan-results/php-map/test-lang-php/tmp5rp5pill/regex/exit.yaml by build/generate.py — do not edit\nrules:\n- id: poi-php-sink-process-exec--language-exit …"` (the test's hand rule `pattern: exit(...)` already gives 0 points on the die-only file, the trap, before that assertion); C139 die (function='regex') and (function='literal') `FAIL`: `AssertionError: ValueError not raised`; `Ran 3 tests in 0.234s`, `FAILED (failures=4)` — green: `build/lang/php.py` EXIT in `_construct` and `_function`, `_function` raising `Core.die: the engine reads `die` as `exit`, so no rule can tell the two apart; map language.exit or Core.exit, which match both (C139)`, `UNQUALIFIED_ONLY = ("clone",)`, synth's `exit(1);`/`die(1);` positives and name_hits' exit-or-die branch: the same command, all `... ok`, `Ran 3 tests in 0.512s`, `OK`. Then `tests.tools.test_lang_php tests.tools.test_generate_php`: `ERROR` P30 and P31, `ValueError: Core.die: the engine reads `die` as `exit` …` from `every_body`, which walks every surface row; `every_body` now expects Core.die's refusal as it does an interface's: `Ran 25 tests in 9.975s`, `OK`
tdd: witness-6.sh gate opens only on a parsed load (C139 Minor) — red: the old test `awk -v l="$l" 'BEGIN { exit !(l != "" && l + 0 <= 12) }'` opens on `abc` and on `load` (an unparsed `uptime`: `"abc" + 0` is 0) — green: `l ~ /^[0-9]+(\.[0-9]+)?$/ && l + 0 <= 12`: `abc`, `load` and `` closed; 8.96 and 12 open, 12.01 and 28 closed
tdd: witness-6.sh stage b counts `exit=0` and `rule parse errors 0` (C139 Minor) — red: without them stage b passed run 4's output, whose 3 rule parse errors only the script's exit showed; `grep -c 'rule parse errors 0$'` on run 4's lines prints 0, against 2 wanted — green: on the first witness's output both checks print 2 (its two calls; stage a now makes three, generation first, so `exit=0` must print 3)

## Reviews

- **code-review** (the only review for slice 6).
  - Round 1: FIX FIRST. Major: the literal `exit(...)` pattern misses `die` in a file that never says `exit` (`Core.exit` 115 → 88 points on FreshRSS, raw counts with its 2 test-file sites, 113 → 88 outside test files; 1,079 → 1,070 on Cacti), `Core.die`'s synthesized fixture failed its own rule while C135's test ran the sink role only, and Findings 1 said the trap did not come from the forms. Minors: stage b did not check each call's `exit=0` or `rule parse errors 0`; FreshRSS's gate guarded generation; the `--reuse-rules` manifest omitted the surface; an unparsed `uptime` opened the gate. Conventions: the Makefile comment called runs 4-6 the same rules; `test_regress_javascript.py` outside the slice's lists (Deviations 3). The user decided the Major as C139 (Q57).
  - Re-check after the C139 fix round: SHIP. All six settled, each confirmed in `w6b`'s logs and the recall-map files. One new Minor, the synthetic map's refused rows unchecked by the witness, fixed as in Witness of record; three stale sentences, fixed.
