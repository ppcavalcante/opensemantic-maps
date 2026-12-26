# Slice 4: the anchor lister, and feed's JavaScript anchors

## Engineering

### What was built

- `tools/oracle/javascript/jsmap.js`, new mode `anchors --tool DIR --root DIR --files LIST` (C17, C28, C29, C35, C47, C56):
  - Each LIST file is parsed alone with `ts.createSourceFile`. The script kind comes from the extension. No program is built, no tsconfig is read and no import or reference is followed, so only the listed files are read. Each listed file must have a real path under `--root`.
  - The LIST checks are slice 1's, moved out of `oracle` into `readList` with no change in behaviour. They refuse an empty or unprintable line, a path whose real path lies outside `--root`, a file listed twice, and a list with no existing file.
  - It prints one line per function-like span: `<file>\t<start line>\t<start col>\t<end line>\t<end col>\t<kind>\t<name>`, per file in LIST order, then by start.
    - The kinds are `function`, `function-expression`, `arrow`, `method`, `getter`, `setter` and `constructor`. A span is only printed when it has a body.
    - A file that cannot be read, or whose parse or walk throws, prints only `#count\tanchor-failure\t<file>\t1`. A 10,000-deep nesting throws a `RangeError` inside TypeScript's parser.
  - Positions are the engine's: see deviation 3.
  - Names (deviation 4) are escaped and cut at 200 printed units with the marker `\u2026` (deviations 5, 6; rework finding 2). A corpus name that begins with `<` gets a `\` prefix (C28).
- `tools/feed.py` (C35, C47, C56, C71):
  - `--anchors FILE` takes `jsmap.js anchors` output. `load_anchors` refuses any line that is neither a 7-field span nor a 4-field `#count\tanchor-failure` line, and exits 2 naming the line number. A span needs positive integer positions, a kind and a name; the count line needs a file and a positive integer.
  - For a `.js .mjs .cjs .jsx .ts .mts .cts .tsx` point, the lister decides `function`, `function_line`, `function_column` and `scope`. It uses the innermost span that holds the point's line and column, else `<module>` at 1:1 with scope `module`.
  - The engine's innermost context is compared with that choice, and each disagreement counts as `js_anchor_mismatch` (deviation 8). Failed files are counted as `js_anchor_failure`.
  - `function_column` sits between `function_line` and `scope`, and only JS records carry it. Go, Python and Java records are built in the same key order as before.
  - JS names go through `js_name` (deviation 5).
  - A scan holding a JS/TS point with no `--anchors` exits 2 (deviation 1).
  - `is_test`: a JS/TS branch for `__tests__/`, `test/` and `tests/` directories and `*.test.*`/`*.spec.*` names (T36).
  - The `$F`/`func` branch now applies to `.go` paths only (C47).
- Fixtures under `tests/javascript/anchors/`:
  - `src/a.js` is probe-3's `a.js`, byte for byte.
  - `src/b.js` holds red-team-1 F5's shapes: an arrow passed to `server.on` inside `function outer`, a class-field arrow `K.f`, and `k: function () {}`.
  - `execsync.yaml` is the one rule `$C.execSync(...)`. `src/` holds exactly 7 matches, one per anchor (deviation 10).
  - `reserved/src/r.js` (T17) and `deep/src/{deep,ok}.js` (T18). `r.js` holds a raw U+202E, U+2028 and U+2029 on purpose: they are the characters T17 checks. They sit inside string keys, and the anchors output prints them only escaped.
- Tests:
  - `tests/tools/test_jsmap.py`, class `Anchors`: T11b, T15c, T16, T17, T18.
  - `tests/tools/test_feed.py`, class `JavaScript`: T36, T37, T38, T39, T61a. T37's first test runs the pinned engine on `src/` with `execsync.yaml`, then feed against a literal anchors file, which is T16's expected output.

### Witness

#### (1) The JS test run (C85)

```text
$ make js-test 2>&1 | tee /tmp/js-test.txt; echo "exit=$?"
Ran 82 tests in 46.469s / OK
Ran 95 tests in 576.537s / OK (skipped=1)
exit=0
$ grep -cE '^(OK|OK \(skipped=[0-9]+\))$' /tmp/js-test.txt
2
$ grep -cE '^test_JS_T[0-9]+[a-z]?_.* \.\.\. (skipped|FAIL|ERROR)' /tmp/js-test.txt
0
$ grep -E '^test_JS_T[0-9]+[a-z]?_.* \.\.\. ok$' /tmp/js-test.txt | grep -oE '^test_JS_T[0-9]+[a-z]?_' | sort -u
test_JS_T1_ test_JS_T10_ test_JS_T11a_ test_JS_T11b_ test_JS_T12_ test_JS_T13_ test_JS_T14a_ test_JS_T15a_ test_JS_T15b_ test_JS_T15c_ test_JS_T16_ test_JS_T17_ test_JS_T18_ test_JS_T19_ test_JS_T2_ test_JS_T20_ test_JS_T3_ test_JS_T30_ test_JS_T31_ test_JS_T32_ test_JS_T33_ test_JS_T34_ test_JS_T35_ test_JS_T36_ test_JS_T37_ test_JS_T38_ test_JS_T39_ test_JS_T4_ test_JS_T45_ test_JS_T47_ test_JS_T49_ test_JS_T5_ test_JS_T52_ test_JS_T53_ test_JS_T54_ test_JS_T55_ test_JS_T56_ test_JS_T57_ test_JS_T59_ test_JS_T6_ test_JS_T60a_ test_JS_T61a_ test_JS_T62_ test_JS_T63a_ test_JS_T64_ test_JS_T65a_ test_JS_T66_ test_JS_T69a_ test_JS_T7_ test_JS_T70a_ test_JS_T71_ test_JS_T72_ test_JS_T73a_ test_JS_T8_ test_JS_T9_
```
Every slice 4 row is `ok`: T11b, T15c, T16, T17, T18, T36, T37, T38, T39, T61a. The one skip is slice 1's APFS platform skip in `test_corpus`, which C85 allows. After the run, `jsmap.js` gained only its header comment (the `anchors` usage line). `tests.tools.test_jsmap` was rerun on that final file: `OK`.

#### (2) The anchors fixture through the engine and feed

```text
$ find tests/javascript/anchors/src -type f | sed 's#^tests/javascript/anchors/##' | sort > scan-results/js-map/anchors.files
$ env -i PATH="$NODE_BIN:/usr/bin:/bin" HOME="$(mktemp -d)" LANG=C.UTF-8 "$NODE_BIN/node" tools/oracle/javascript/jsmap.js anchors \
    --tool tools/oracle/javascript --root tests/javascript/anchors --files scan-results/js-map/anchors.files > scan-results/js-map/anchors.tsv
$ SCAN_FILES=scan-results/js-map/anchors.files tools/scan.sh tests/javascript/anchors tests/javascript/anchors/execsync.yaml
==> scanning 2 listed files of tests/javascript/anchors with 1 ruleset(s)  [taint: interfile+intrafile, depth=-1, no rule timeout]
==> wrote:
    <repo>/scan-results/anchors.json
    7 findings, 0 errors
$ $PY tools/feed.py scan-results/anchors.json --root tests/javascript/anchors --anchors scan-results/js-map/anchors.tsv > scan-results/js-map/anchors.jsonl
{"total":7,"unlabelled":7,"js_anchor_mismatch":1,"emitted":7}
$ grep -c . scan-results/js-map/anchors.jsonl
7
$ $PY -c '…len({(function, function_line, function_column)})…'
7
$ jq -c '.where|[.file,.line,.function,.function_line,.function_column,.scope]' scan-results/js-map/anchors.jsonl
["src/a.js",2,"<module>",1,1,"module"]
["src/a.js",3,"named",3,1,"function"]
["src/a.js",4,"arrow",4,15,"arrow"]
["src/a.js",5,"<anonymous>:5",5,22,"arrow"]
["src/a.js",6,"K.m",6,11,"method"]
["src/a.js",7,"module.exports",7,18,"function-expression"]
["src/b.js",3,"<anonymous>:3",3,24,"arrow"]
```

The one mismatch is `b.js:3`. The engine anchors it to `outer` (2:1); the lister anchors it to the arrow at 3:24 (red-team-1 F5). Before this slice, feed gave a.js:2, 4, 5 and 7 no function (`scope: package`, probe-3), and gave b.js:3 `outer`.

#### (3) The regress diff (C84)

It ran from 16:13:58 to 16:42:21 (28:23). The last edit to `tools/feed.py` was at 16:11:24, before the run started. The only later product edit is `jsmap.js`'s header comment, which is not on a Go, Python or Java path. `uptime` at the end read load averages of 9.41, 23.22 and 23.03.
```text
$ bash docs/plans/js-map/evidence/regress-snapshot.sh /tmp/js-regress-now.txt; echo "exit=$?"
exit=0
$ grep -c 'exit=0' /tmp/js-regress-now.txt
3
$ grep -c '^sha256 ' /tmp/js-regress-now.txt          # the baseline's count is 18
18
$ diff docs/plans/js-map/evidence/regress-before.txt /tmp/js-regress-now.txt
(nothing)
```
So the `.go`-only `$F` branch, the JS branch and the conditional `function_column` change no record from the repository's map rules (none outside Go binds `$F`), and no recall line, floor line or compose output. A Python or Java record with no enclosing context that binds `$F` on a line starting `func` does change: it was `('partial', 'function')` and is now `<module>` (Python) or `<type>` (Java). T38 pins that (rework, finding 3).

### The lister on the two corpora (not a witness; measured for slice 7)

`jsmap.js anchors` over each corpus's `scan-results/js-map/<c>.files` (slice 3's lists), with the pinned node and the allowlisted environment:

| corpus | files | spans | anchor-failure | wall time | arrow | function | function-expression | method | constructor | getter |
|---|---|---|---|---|---|---|---|---|---|---|
| pm2 | 83 | 1,637 | 0 | 0.20 s | 199 | 190 | 1,186 | 60 | 1 | 1 |
| verdaccio | 684 | 2,889 | 0 | 0.36 s | 1,905 | 542 | 132 | 290 | 20 | 0 |

Of those spans, 962 (pm2) and 1,581 (verdaccio) are `<anonymous>:<line>` callbacks, and no name needed an escape. The engine-against-lister mismatch count on the corpora is slice 7's to measure, because it needs the seed map's points.

### Deviations from the approved design

1. **feed refuses JS/TS points without `--anchors` (exit 2).** The design leaves this case open. The alternative, `<module>` for every such point, would put every point of a file in one function: a false `source ∩ sink` (red-team-1 F5's concern), with no count to show it. A scan with no JS/TS result does not need the flag, so the Go, Python and Java recipes are unchanged.
2. **The span end is exclusive.** It is the 1-based position one past the span's last character, as the engine's `enclosing_context` reports `end`: `named` at a.js:3 is 3:1–3:43 in both. The design says only "1-based". Containment is start ≤ point < end.
3. **Positions are the engine's units, not TypeScript's.** The design says "TypeScript's 0-based positions converted". The engine numbers lines at LF only and gives columns in UTF-8 bytes, 1-based. This was measured on the pinned engine with a scratch file:
   - `function f` after `'éé😀'` is at column 23 (the byte column). Code units would give 19 and code points 18.
   - A U+2028 and a lone CR did not start a new engine line.

   TypeScript counts UTF-16 units and also breaks lines at CR, U+2028 and U+2029. So the lister computes lines by LF and columns as UTF-8 byte offsets from the TypeScript position, and the lister and engine positions are directly comparable. Limit: a file that is not valid UTF-8 is decoded by node with U+FFFD (3 bytes) for each bad byte, so columns after one on the same line can differ from the engine's.
4. **Names beyond the design's list.** The design lists `const x =`, object keys, `module.exports`, `exports.x`, class members, else `<anonymous>:<line>`. Some shapes it does not cover take a name as follows:
   - Any assignment target that is a chain of identifiers, `this`, and string or number element accesses is named by its dotted text: `CLI.prototype.trigger`, `this.x`, `exports['a']` → `exports.a`.
   - A named function expression with no binding takes its own name, so `on('x', function handler(){})` is `handler`, not `<anonymous>`.
   - `export default function () {}` and `export default () => …` are named `default`.
   - Class members are qualified by the class name (`K.m`, `K.f`, `K.constructor`, getters and setters too). An anonymous class takes its binding, else `default` or `<anonymous>:<line>`. Object-literal members are not qualified (`k`), as T16 asks.
   - A computed key is printed as `[<source text>]`, escaped and cut like any name.
   - Parentheses, `as`, `satisfies`, type assertions and `!` around a function are looked through when finding its binding.
5. **The cut and its marker.** The lister escapes the raw name, then cuts it at 200 printed units and appends the marker `\u2026`: six ASCII characters, which escaping never produces because U+2026 is not escaped. A unit is one escape sequence (`\uXXXX`, `\\`, `\"`) or one unescaped code point. feed's `js_name` escapes any raw unprintable character, then counts the same units (`\<` is one too). A trailing marker is kept, and anything over 200 is cut again. Neither side cuts between the two `\uXXXX` escapes of a surrogate pair: it keeps 199 units instead. So a lister-cut name passes through feed unchanged (T17, T61a). Before the rework, the lister cut at 200 raw code points; see the rework, finding 2.
6. **"JSON-escaped" means the JSON escapes, plus `\uXXXX` for every Cc/Cf/Cs/Zl/Zp UTF-16 unit, with no quotes.**
   - `JSON.stringify` alone leaves U+202E and U+2028 raw, and C28 needs them escaped.
   - Quoting would hide the reserved `<`: T17 expects `\<module>`, not `"<module>"`.
   - Backslashes are doubled, so `\<` at the start can only be the reserved-name prefix, and a corpus string spelling `\u202e` stays distinct from a real U+202E.
7. **A JS record's `scope` is the lister's kind** (`function`, `arrow`, `method`, `function-expression`, `getter`, `setter`, `constructor`), or `module`. The design says the lister decides `scope`, and its kind is what it knows. compose does not read `scope`.
8. **What counts as a mismatch.** A point counts when the engine gives an innermost context and either:
   - its start (line, column) differs from the chosen span's start, or
   - the lister chose `<module>`.

   A point with no engine context is not compared: probe-3 shows the engine gives none for arrows, callbacks and top-level code, so counting those would measure the engine's gaps, not disagreement. Comparing by position, not name, means a method (`m` for the engine, `K.m` for the lister) is no mismatch.
9. **A listed file that does not exist prints an `anchor-failure` line.** The oracle counts this as `error-file`. The lister has one failure category, and feed then anchors that file's points to `<module>`.
10. **Fixture layout.** The witness scans every file under `tests/javascript/anchors/src` and needs exactly 7 points. probe-3's `a.js` gives 6, so `b.js` contributes one, the F5 inner arrow. Its class-field and `k:` shapes call `cp.exec`, which `$C.execSync(...)` does not match. T16 checks their spans, and T37 runs the engine over both files. The reserved-name and deep-nesting fixtures sit in `reserved/` and `deep/`, outside `src/`. T11b builds its jail shapes in a temporary directory. It also reuses slice 1's `tests/javascript/oracle/jail` (the symlink) and `jail-read` (`/// <reference path="/etc/hosts" />`), read only.
11. **TDD order.** T17, T18, T11b, T15c, T38, T39 and T61a passed when first run, so their reds were not observed.
    - The escaping, the cut and the per-file catch went in with the T16 cycle. T18's catch was then checked against a mutant that rethrows (it fails).
    - T11b and T15c are slice 1's list check and guard, which the new mode inherits.
    - feed's JS branch went in with the T37 cycle. T39 and T61a were checked against a mutant that skips `js_name` (both fail).

    `tdd-slice-4.md` says so per line.

### Limits

- C47's innermost-span choice (Least confident 2). A source read in `outer` and a sink in a callback inside it fall in two functions, so `source-sink` misses that co-location. The engine's coarser anchor would have shown it. This slice implements the choice as designed.
- Decorated and modified members: TypeScript's start includes decorators and modifiers. Where the engine starts a method at its name, the point counts as a `js_anchor_mismatch` but is still anchored by the lister.
- The non-UTF-8 column drift of deviation 3.

### Checks run

- After each cycle, the test command named on its `tdd:` line.
- `node --check` and the pinned `tsc --noEmit --allowJs --checkJs --types node --strict false` on `jsmap.js`: exit 0. `py_compile` on `tools/feed.py`: exit 0.
- Whole files: `tests.tools.test_jsmap` and `tests.tools.test_feed` (`Ran 25 tests in 409.954s` OK, and `Ran 56 tests in 34.419s` OK).
- Witness blocks (1)–(3), above.

### Rework after code review (FIX FIRST) and security review (FIX)

One red-green cycle per finding; the `tdd:` lines are in `tdd-slice-4.md`.

1. **A non-canonical LIST line (code review, MAJOR).** `readList` accepted `./src/a.js`, because its real path is under `--root`, and the lister printed it as given. feed looks spans up by `src/a.js`, so every point of that file fell to `<module>` and feed exited 0.
   - Fix: `readList` now refuses, with exit 1, any line for which `path.relative(root, path.resolve(root, line))` is not the line itself. That covers `./a`, `a//b`, a trailing `/`, `a/./b`, `a/../b` and an absolute path. The message names the canonical spelling. Both `oracle` and `anchors` read the LIST through `readList`.
   - Test: `test_JS_T11b_a_non_canonical_list_line_exits_1_in_both_modes`, 6 spellings × 2 modes.
   - Callers checked: `corpus.py files` prints `git ls-files` paths, and the witness LIST is `find … | sed 's#^tests/javascript/anchors/##'`. Every line of `scan-results/js-map/{anchors,basic,pm2,verdaccio}.files` (2, 2, 83 and 684 lines) is canonical by the same test, run with node.
   - T11a's duplicate test listed `src/../src/a.ts` as its second spelling of one file. That line is now refused as not canonical, so the subtest lists one file twice through an in-root symlink instead (`src/b.ts -> a.ts`).
   - Not done: a feed count of points in a JS file the lister never listed. A listed file with no function prints no line, so feed cannot tell it from an unlisted file without a new line form in the C71 grammar. With non-canonical lines refused, an unlisted file means the scan and the LIST disagree; slice 7's witness can compare the two lists.
2. **The name cap in two units (code review and security review, MINOR).** The lister cut at 200 raw code points and feed at 200 escape units. A 200-code-point name ending in an astral Cf (U+E0001) is 201 units once escaped, so feed cut it again and split the surrogate pair (`…aaa\udb40\u2026`).
   - Fix: the lister escapes first and cuts at 200 printed units, as feed counts them (deviation 5, rewritten). Neither side cuts between a `\ud800`–`\udbff` escape and a following `\udc00`–`\udfff` escape: each keeps 199 units.
   - Tests: T17's fixture `reserved/src/r.js` gains two keys. 199 `y` and U+E0001 print as 199 `y` and the marker. 198 `z`, U+E0001 and `z` print as 198 `z`, `\udb40\udc01` and the marker (exactly 200 units). T61a feeds 199 `a` and the pair, escaped and raw, and gets 199 `a` and the marker both times.
   - On pm2 and verdaccio no name reaches the cap, and the lister's output is byte-identical to HEAD 4a8301f's (1,637 and 2,889 lines, `cmp`).
3. **The `.go`-only `$F` branch was not pinned (code review, MINOR).** Block (3)'s sentence now says what changes: no record from the repository's map rules, since none outside Go binds `$F`.
   - Test: `test_JS_T38_only_a_go_declaration_is_named_by_its_dollar_f`. A Python and a Java point with no context, `$F` bound and a line starting `func` get `<module>` and `<type>`. A Go point with `func handler(…) {` keeps `handler`. The mutant that restores the unrestricted branch fails it (the line in `tdd-slice-4.md`).
4. **Quadratic columns (security review, MINOR).** Each column was `Buffer.byteLength(text.slice(lineStart, pos))`, so n functions on one line cost O(n × line length).
   - Fix: one `Uint32Array(text.length + 1)` per file of UTF-8 byte offsets by UTF-16 index (a surrogate pair is 4 bytes, a lone surrogate 3, as `Buffer.byteLength` counts them). A column is `bytes[pos] - bytes[lineStart] + 1`.
   - Test: `test_JS_T16_positions_are_lf_lines_and_utf8_byte_columns`, written first and green on the old code: é, an astral character, U+2028, a lone CR and a CRLF, two arrows after an astral character on one line, and a span ending on a later line. Expected columns were counted by hand. With the table's surrogate-pair branch disabled it fails.
   - The reviewer's probe, re-run with the pinned node and the allowlisted environment: a one-line file of 160,000 `var fN=()=>N;`, and the same one per line. Load averages at the end: 4.99, 7.91, 13.84.

     | file | before (HEAD 4a8301f) | after |
     |---|---|---|
     | one line | 10.71 s, 10.72 s | 0.50 s, 0.48 s |
     | one per line | 0.51 s, 0.50 s | 0.51 s, 0.49 s |

     Both outputs (160,000 spans each) are byte-identical before and after. On pm2 and verdaccio the output is byte-identical to HEAD's (finding 2).

Checks run for the rework: each cycle's single-test command; `node --check` and the pinned `tsc --noEmit --allowJs --checkJs --types node --strict false` on `jsmap.js` (exit 0); `py_compile` on `tools/feed.py`; `JS_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_jsmap` (`Ran 58 tests in 23.315s` OK) and `.venv/bin/python -m unittest tests.tools.test_feed` (`Ran 26 tests in 342.608s` OK). The first-pass line above swaps the two files' counts: before the rework test_jsmap held 56 tests and test_feed 25. `make js-test`, `make check` and the regress snapshot were left to the dispatcher.

## Limits carried forward

1. **A file listed twice under a case or Unicode-normalisation variant of its name is not refused** (security re-review, round 2, MINOR). `readList` keys duplicates by `fs.realpathSync`, which on APFS keeps the spelling it was given, so `src/a.js` and `SRC/A.js` (or the NFC and NFD forms of a name) are two keys for one file. Nothing is read outside `--root` and no field is forged; a variant listed alone gives feed no spans for the engine's spelling, so its points fall back to `<module>`. Neither pinned corpus can trigger it: `git ls-files` lists 0 case-variant duplicates and 0 non-ASCII paths in pm2 and in verdaccio (main agent, 2026-10-09). Smallest fix, not applied: `fs.realpathSync.native` for `--root` in `realDir` and for the duplicate key in `readList`. Recorded under the two-round security cap (bounded review).
2. **No feed count for JS files the lister never listed** (code review round 1, optional part of the MAJOR fix, not done): a listed file with no functions prints no line, so feed cannot tell it from an unlisted one without a new C71 line form. `readList` now refuses every non-canonical line, which closes the path-form mismatch that caused the silent fallback.
3. **The non-UTF-8 column drift** (deviation 3) stays: in a file that is not valid UTF-8, a column can differ from the engine's, which can move a point to another function of the same file.

## Reviews

- code-review: FIX FIRST at 4a8301f (MAJOR: a non-canonical LIST line silently anchored a file's points to `<module>`; MINOR: the name cap counted in different units by the lister and feed; MINOR: the `.go`-only `$F` branch unpinned, and the "no Go/Python/Java record changes" claim too broad), then SHIP at 608d380.
- security: round 1 was UNKNOWN (SMTC daemon down; sf-smtc-doctor UNHEALTHY: the daemon dies on the first `search symbol` in this repository, logging nothing), rerun on native reading and executed probes under that verdict: FIX (MINOR: column computation quadratic in functions per line, 160,000 functions on one line in 10.6 s). Round 2 at 608d380: the quadratic finding closed (0.66 s), escape-then-cut fuzzed clean (20,000 names: no raw Cc/Cf/Cs/Zl/Zp, no split pair, feed changed 0 lister names), no read outside `--root`; one new MINOR (case or normalisation variants, Limits 1), recorded under the two-round cap. Both reviews' evidence is Manual plus executed tests and probes; no SMTC leg ran.
- qa (sf-verification): VERIFIED at 0032a0b. Witness block (2) rerun as written (7 records, 7 distinct keys, mismatch 1 at b.js:3) with every anchor checked against the fixture source; `tests.tools.test_jsmap.Anchors` and `tests.tools.test_feed.JavaScript` pass (19 tests); blocks (1) and (3) rest on the main agent's runs on 608d380. QA names four deviations that go against approved decision text, put to the user at the slice 4 presentation: 1 (feed exits 2 for JS points without `--anchors`), 3 (columns in engine units, UTF-8 bytes on LF-only lines, against C35's "TypeScript's 0-based positions converted"), 4 (a named function expression passed as a callback is named `handler`, against C17's `<anonymous>:<line>` for a callback, the user's Gate 2 answer; also `default`, `[computed]` and dotted targets) and 6 (names escaped but not quoted, against C28's "JSON-escaped and quoted").
- user: slice 4 accepted on 2026-10-09 ("continue" at the slice 4 presentation), with deviations 1, 3, 4 (including the named-callback rule that departs from C17's literal text) and 6 as recorded here.
