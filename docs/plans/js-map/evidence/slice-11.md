# Slice 11: the overlay builder (C111 (3), (7)(a), (7)(c), (7)(f), (7)(g), (8)(a)-(f), D21), and the oracle's redeclared framework members (C117, C118)

**Projection: clears both C109 bars (C111 (8)(f) as amended by C118 (2)).** Projected with the oracle after C117, verdaccio's overlay precision is 98.17% (429/437) and pm2's is 97.66% (125/128). The deciding ceilings with the overlay are pm2 97.91% and verdaccio 96.38%, and the projected round 3 scan times are 92.6 s and 70.1 s of 1,800. The deciding denominators are unchanged (pm2 2,438, verdaccio 800). No round 2 oracle line is lost, and every site the rerun added is a `#framework` site with a surface id. The first projection, BLOCKED on verdaccio's precision (93.24%), is kept below as "History: the first projection, BLOCKED (2026-10-13)". It led to C117 and C118.

## Engineering

### What was built

- **`build/overlay_javascript.py`** (new): `python3 build/overlay_javascript.py --root DIR --surface FILE --entries {surface|MAP} [--built-ins FILE] TSV > overlay.yaml`.
  - The interface is `build(tsv, root, surface_path, entries="surface", built_ins=frozenset())`, which returns `Overlay(rules, tsv_sha256)` or raises `Refused`. `render(overlay)` gives the YAML, and `main` handles the exits. feasibility (slice 12) can call `build` in-process (C111 (8)(b)).
  - **Facts.** It reads the TSV's `#fact` and `#file` lines. Each fact is checked before any rule is built (TJS24, TJS26, TJS29, TJS30):
    - the line has five columns and the kind is `receiver` or `call`;
    - a call fact names one id;
    - every name segment passes javascript.py's `IDENT` (by `fullmatch`) and is not in `RESERVED`, with `this` allowed only as the head of a chain of two or more segments;
    - a `call` name is one identifier;
    - a name has at most 8 segments and 256 UTF-8 bytes;
    - the file path is relative and normalised, with no glob or control character;
    - the TSV has a `#file` line for the file;
    - the file is a regular file under `--root` by real path, so a symlink anywhere on the path, a directory, or another corpus's file is refused.

    Any failure exits 2 with nothing on stdout.
  - **Selection (C111 (8)(a)).** Entries are indexed by owner (`id.rpartition(".")[0]`) and member. A receiver fact selects, per member, the first entry on its owner chain, nearest first. Events are `event:<k>` members, so the same rule takes the first owner with that event row. A call fact selects its one id when that id is an entry.
  - **Rules.** There is one rule per (file, entry), or per (file, entry, label) in map mode. Its matching body is `javascript.receiver_forms` on `$R` (or `$F` for a call fact), guarded by `metavariable-regex`:
    - receivers: `^(` + the names, each segment `re.escape`d and joined by `(?:\?\.|\.)` + `)(?:\?\.)?$`;
    - callees: `^(` + the escaped names + `)$`.

    Names from several facts in one file that select the same entry share one regex. A rule carries the entry's labels (map mode), `api`, `pkg`, `symbol_kind`, `overlay: true` and `overlay_file`. Its `paths:` is `include: [/<file>]`. A root-level file also excludes every top-level directory of the root, and is refused when one of those names is a component of the root's absolute path (C111 (8)(d)). An entry whose `via` is exactly `[typed]` gets no rule (D21). Map mode honours the entry's `skip_literal` (C94).
  - **Output.** The rules are written through `generate.dump_rules` (TJS24) under a header that records `# tsv-sha256: <hex>` (TJS29 (3)). An empty overlay exits 1 with nothing on stdout.
- **`build/lang/javascript.py`**: `receiver_forms(sym, idx, write=False, guard=(), args=(), callee=False)` returns the member forms `shapes` writes for one item, on `$R`: call, `new`, read, write and event, with C105's bracket access through `_access`. They are composed from `uses`, `_member_expr`, `_core`, `_branch` and `not_assigned`, with `guard` around each. A property read's guard sits inside the read, so `not_assigned`'s restore keeps the regex on `$R`. With `callee`, it returns the call on `$F` only. Nothing else in the file changed, so the generator's output does not move (`git diff` adds lines only, all inside `receiver_forms`).
- **Tests**, `tests/tools/test_overlay_javascript.py` (11 tests at 29f7c38; 15 after Rework 1). Each copies a fixture from `tests/javascript/overlay/` to a scratch root under `scan-results/`, runs the builder as a child process, and scans through `tools/scan.sh` with `SCAN_FILES`, as feasibility and regress do. The facts are hand-written TSVs copied from the oracle's output on the same sources (T90, T91). T93c runs the oracle itself for its sites.
  - `Receiver`: T93, T93 (module owner), T93c, T93d.
  - `Call`: T94, T94 (skip_literal).
  - `Hostile`: T95 (two tests), T95b, T95d.
  - `Scope`: T93b.
- **`Makefile`**: `JS_TEST_MODULES` gains `test_overlay_javascript`.
- **`docs/plans/js-map/evidence/overlay-projection.py`** (new, diagnostic): witness (5)'s script. Its docstring states the method. After C118 (2) it reads its sites and `#framework` lines from witness (2b)'s oracle output. It reads round 2's `sites.tsv` only for each site's map-alone status, and round 2's oracle output only to count the added sites. It prints `<c> deciding sites`, `<c> added sites` and `<c> added-site ids outside the surface`.
- **`tools/oracle/javascript/jsmap.js`** (C117, C118 (1)): a new `redeclared(s, recvType, name, flags)` in `sitesOf`.
  - **When it applies.** The member's symbol has exactly one declaration. That declaration is a property or method signature, has no body, and its parent is an interface declared in a file under `--deps`.
  - **What it returns.** It walks the receiver type in C63's order: intersection members, then base types. On the first Node (pinned) type, it takes the pinned declaration of the property of the same name, if that property has the requested kind. The site's id then comes from `memberId` on that Node declaration, so the nearest owner with a surface row decides it. Membership (C24) is decided on the Node declaration.
  - **Where it is used.** In three places:
    - a property access that is not a callee;
    - `pinnedValue`, which covers element access, destructuring and assignment destructuring;
    - a member call whose resolved signature is not pinned (kind `Method`).
  - **`#framework`.** It comes from the existing `viaDeps(recv)`, since the receiver's type is declared under `--deps`.
  - **What gets no site.** A class member (with a body, or in a `declare class`), a type-literal member, a member with more than one declaration, and a corpus-declared member.
  - jsmap.js holds no `child_process` text (T35): `grep -c` prints 0.
- **`tests/tools/test_jsmap.py`**: `Facts.test_JS_T90e_a_deps_interface_member_redeclaring_a_node_member_gets_the_node_site`.
- **`tests/javascript/oracle/facts/`**: `src/redecl/a.ts`, and a deps fixture `redecl-deps/node_modules/`:
  - `expresslike/index.d.ts`, with `interface Req extends http.IncomingMessage { url; method; setTimeout(msecs): this }`, `declare class Srv2 extends http.Server { listen(): this }`, `type Lit = http.IncomingMessage & { url: string }`, and `interface Twice` declared twice;
  - `srvlike/index.ts`, with `class Srv extends http.Server { listen(): this { return this; } }`.

  The deps fixture is a separate directory, passed as `--deps`, so the other `Facts` tests keep their empty deps.

### Judgement calls and deviations

1. **`receiver_forms` returns matching clauses, not pattern strings** (03 said "pattern strings … the builder adds the metavariable-regex"). A property read is `not_assigned`'s structure, not one string. Its restore binds `$R` inside a `metavariable-pattern`, so the regex has to sit inside the read; added around it, it would constrain a `$R` the restore branch never binds. The builder still supplies the regex, as the `guard` argument. T93d line 12 (`x.remoteAddress = sock.remoteAddress`, source role) shows the restore matching with the regex in place.
2. **One rule per (file, entry, label) in map mode**, as generate.py writes one rule per (entry, label). C111 (3) says "one rule per (file, entry) … the entry's labels". An entry with one label, every case in the tests, gives exactly one rule. `--entries surface` has no labels and gives one rule per (file, entry).
3. **`--entries surface` uses the write form for a property**, which matches every use, the assignment target included. The oracle has `read` and `write` sites of the same id, and both are credited by id and line.
4. **A typed-only entry that is nearest on the chain blocks a farther entry**, which then gets no rule either. This matches C34 (3), where a subtype's own entry stops the parent rule's receivers. T93 pins both cases: the typed-only entry alone, and the typed-only entry with `stream.Writable.write`.
5. **A module owner is an owner.** pm2's oracle prints `#fact receiver lib/God/ActionMethods.js p path` (`var p = path`). The `<owner>.<member>` row of `p.basename(…)` is the function `path.basename`, so entries of every kind are indexed by owner, not only methods, properties and events. A red test was written first (`test_JS_T93_a_module_owner_fact_reaches_the_module_functions`).
6. **`skip_literal` in map mode.** The seed map's `globalThis.require` has `skip_literal: [0]`, and verdaccio prints a call fact `requireModule` → `globalThis.require` (`packages/loaders/src/utils.ts`). Red first: `test_JS_T94_a_call_fact_keeps_the_entry_skip_literal`.
7. **T93d's bracket line.** Measured at the pin: `$R.remoteAddress` does not match `sock['remoteAddress']` (probe, below), and the map's own rules write `.remoteAddress` for an identifier name, as C105 has it. So T93d's `sock['remoteAddress']` (line 8) gets no point and is asserted so. The "property entry with a bracket form" is `http2.IncomingHttpHeaders.%3Aauthority` on a fact `hdrs`, which gives one point on `hdrs[':authority']` (line 11). No owner on `net.Socket`'s or `AbortController`'s chain has a non-identifier property in the committed surface (grep).
8. **T95d's mixed TSV** uses pm2's real lines (`backstop/pm2.tsv`, copied from its slice 10 output) with a scratch root, so the test needs no corpus. The real pair was run once, below: exit 2.
9. **The empty overlay exits 1, not 2.** A refusal is 2 (C111 (3)); an empty overlay is "non-zero" (C111 (7)(f)). T95d checks that the built-ins case is non-zero and not 2.
10. **Header format:** `# tsv-sha256: <hex>`. Slice 13's `recall.py --overlay` reads this line.
11. **T90e's `l.url` (DEVIATION from the T90e row).** The row expects no site for `l.url`, with `type Lit = http.IncomingMessage & { url: string }`. Measured before any C117 code: the unchanged oracle already prints `http.IncomingMessage.url read` at line 10, with `#framework`. The intersection's property symbol holds both declarations, and one of them is Node's own pinned `url`, which the existing `find(ids.pinned)` takes. That is not a C117 use, whose symbol has one declaration on a `--deps` interface. Removing this pre-C117 site would change the oracle's existing behaviour, and on a corpus it would lose round 2 lines, which (2b) forbids. So T90e asserts the site as it was, and this record and the test's comment say why. C117's own exclusion of a type-literal member holds: `redeclared` returns nothing for one.
12. **T90e covers more forms than the row lists.** C117 says "a use", so the rule also reaches:
    - a method signature called on the receiver (`req.setTimeout(1)` gives `http.IncomingMessage.setTimeout call`);
    - destructuring (`const { url: x } = req`);
    - element access (`req['method']`).

    The fixture adds these three lines (13–15), and each was red before the change.
13. **03's `receiver_forms` description no longer matches the code** (code review NIT, Rework 1). 03 "`build/lang/javascript.py`" describes `receiver_forms(item, index)` as returning "pattern strings". The function is `receiver_forms(sym, idx, write=False, guard=(), args=(), callee=False)` (javascript.py:920) and returns matching clauses. Deviation 1 gives the reason. 03 is not edited here.
14. **The projection still takes the map-alone status from round 2.** That status is the map rules' result, which only a map scan gives. A site the rerun added has none (status `-`). All 30 added sites are `#framework` sites, so they are outside the deciding set either way.

### Limits

- Carried to slice 12 (code review, Rework 1): `feasibility-js.py`'s `read_oracle` (line 205) skips a `#fact` line before checking its column count, so a malformed `#fact` line passes it unchecked. The builder refuses one (exit 2). Slice 12 edits feasibility-js.py and calls the builder.

- A `paths:` include matches by suffix (C111 (8)(d)). T93b shows the engine reporting `deep/packages/x/b.ts` for the `packages/x/b.ts` rule. The `overlay_file` drop in feasibility (slice 12) and feed (slice 13) is the guard that holds. In the diagnostic scan, out-of-scope was 0 on both corpora.
- One bad fact refuses the whole corpus (exit 2). This is the backstop, and the oracle prints no fact the builder refuses (TJS25).
- A map entry with `match:` is not skipped, unlike Go's `overlay.py`. No JS entry has one.
- The engine parse in witness (3) runs on an empty target, as feasibility's C99 (4) parse does. The diagnostic scan of witness (5) also ran every rule on the corpus files, and the projection script exits 1 on any `Rule parse error`; there were none.
- The diagnostic projection is not slice 12's measurement. It reads witness (2b)'s oracle sites, round 2's map-alone status per site, and an overlay built from (2b)'s oracle outputs.
- C117 covers a framework member that one interface declares once. A framework that declares the member twice, or in a class, still gives no site, and an overlay result there is uncredited (none on either corpus).

### Checks run

- Per cycle, a single test: `JS_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_overlay_javascript.<Class>.<test>` (tdd-slice-11.md).
- `JS_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_overlay_javascript`: 11 tests OK.
- `.venv/bin/python -m py_compile build/overlay_javascript.py build/lang/javascript.py` (no type checker is installed in `.venv`).
- `JS_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_lang_javascript tests.tools.test_generate_javascript`, once at the end (the modules covering javascript.py): 38 tests OK in 72.4 s, exit 0.
- C117 cycle: `JS_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_jsmap`: 71 tests OK (27.3 s). `basic/expected.tsv` and every other oracle fixture are unchanged.
- `JS_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_overlay_javascript`: 11 tests OK, rerun after C117.
- After Rework 1, `JS_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_overlay_javascript tests.tools.test_jsmap`: 86 tests OK (15 + 71) in 39.5 s.
- Not run here: block (1) `make js-test` and block (2) `make check`. The main agent runs them after code review.

### Probe: bracket access and the `$R`/`$F` regexes at the pin

Rules `$R.remoteAddress`, `$R.write(...)`, `$R.signal`, `$F(...)` and `$R[':authority']`, each with its anchored regex, were run with the pinned engine on one scratch file. Results by line:
- `sock.write(b)` and `sock?.write(b)`: the write rule (`^(sock)(?:\?\.)?$`).
- `const r = sock.remoteAddress`: the read rule. `sock['remoteAddress']` got none.
- `this.ctl?.signal`: `^(this(?:\?\.|\.)ctl)(?:\?\.)?$`.
- `h[':authority']`: the bracket rule.
- `$X(b)`: `^(\$X)$`; `other(b)` got none.

The engine reported 0 errors.

### Rework 1 (code review SHIP with MINORs; security review FIX, MINOR)

Each fix went red first (tdd-slice-11.md).
1. **Backslash in a fact path** (security 1). The engine's glob lexer reads `\` as an escape (`../opengrep/libs/glob/Lexer.mll:33`), so a corpus file `lib/x\y.js` would be scoped to `lib/xy.js`. `GLOB` now holds the backslash, so such a path exits 2: `test_JS_T93b_a_backslash_in_a_fact_path_is_refused`.
2. **Top-level directory names** (security 2, code review MINOR 3). A root-level file's excludes were built from the top-level directory names with no glob check, so a directory named `*` or `[c]orpus` could exclude the file itself and blank the rule. A top-level directory name holding a `GLOB` character or a backslash now exits 2: `test_JS_T93b_a_top_level_directory_name_holding_a_glob_character_is_refused`, with subtests `*`, `[c]orpus`, `a\b` and `{x,y}`.
3. **The type-literal exclusion is now tested** (code review MINOR 1). The deps fixture adds `type Base = { url: string }; interface Req2 extends Base, http.IncomingMessage {}`, and `src/redecl/a.ts` line 19 adds `r2.url`.
   - Measured before asserting:
     - the oracle as it stands prints no site there;
     - with `redeclared`'s `ts.isInterfaceDeclaration(d.parent)` check deleted, it prints `http.IncomingMessage.url read` with `#framework` at line 19.
   - So the property resolves to `Base`'s type-literal member: one declaration and no pinned one. The use had no site before C117, and C117 adds none.
   - T90e's exact site list asserts that line 19 has no site. The red was the mutation; the check was then restored, and `git diff` on jsmap.js against the mutation's backup was empty.
   - The `l.url` case and its existing site stay as they were (deviation 11). The coordinator takes the T90e row change, the `l.url` site and this case, through a Gate 4 update.
4. **Witness (5)'s count of new results** is corrected to the scan: 8 results from the new `req` facts, which with the first run's 429 make 437.
5. **NITs.**
   - A TSV that is not UTF-8 now exits 2 with no traceback: `test_JS_T95b_a_tsv_that_is_no_utf8_is_refused`.
   - A repeated `(kind, file, name)` fact exits 2 rather than replacing the first: `test_JS_T95b_a_repeated_fact_is_refused`.
6. **Notes.** Deviation 13 records 03's `receiver_forms` description, and Limits records the `read_oracle` item carried to slice 12.

**Block (3) rerun after Rework 1.** Both builds exit 0, the engine refuses 0 rules on each, and the `build/overlay.py` diff exits 0. The overlays are byte-identical to the ones (3) records: pm2 `96d9940e…c993`, 2,218 rules, 1,318,285 bytes; verdaccio `80900da6…931d`, 6,244 rules, 4,030,312 bytes. That is because neither corpus has a backslash, glob character or repeated fact the new checks refuse. The projection's input is unchanged, so (5)'s projection lines stand. The parse times measured again under a load of 7.52 were pm2 0.20 0.21 0.20 s and verdaccio 0.48 0.53 0.51 s. The lines in (3) keep the earlier measurement of the same files.

## Witness

### (2b) the oracle after C117 (C118 (2))

Slice 3's block (2) as written on both corpora, then (2b)'s diff, run with `bash -x` (`unset NODE_OPTIONS`, `set -o pipefail`, `PY=.venv/bin/python`, `NODE_BIN` from the Makefile).

**Result: PASS.**
- Both oracles exit 0, with `error-file` 0, `refused-read` 0 and `#node`/`#typings` 2.
- verdaccio's `#framework` lines are 150, up from 121: 29 new lines over 30 added sites. The read and write at `encode-pkg.ts:33` share one line.
- `#unresolved @verdaccio/` is 0.
- The diff against `round2/<c>.oracle.tsv` (`#fact` lines aside) loses 0 lines on each corpus.

pm2 deciding sites: 2438
verdaccio deciding sites: 800
pm2 added sites: 0
verdaccio added sites: 30
pm2 added-site ids outside the surface: 0
verdaccio added-site ids outside the surface: 0

The deciding counts come from `overlay-projection.py` (its transcript under (5)): sites not on a `#framework` line and not of a built-in id. They equal feasibility-2.md's 2,438 and 800.

**pm2.** The output is byte-identical to slice 10's (sha256 `d1e405d6…f060`). pm2 has no `--deps` interface that redeclares a Node member on a receiver.

**verdaccio's 30 added sites.** Each has a `#framework` line and a surface id. Checked with a script over the two TSVs: 0 added sites lack a `#framework` line, and 0 lines are lost. The new output's sha256 is `53358e94382e05adeacbd4aa0f73121e4c391f45e9904734f7b1494f126e05d2`.
- `http.IncomingMessage.url`: 16 reads and 5 writes, in `make-url-relative.ts`, `log.ts`, `encode-pkg.ts`, `package.ts`, `render-web.ts:38` and `server/express/src/server.ts:95`.
- `http.IncomingMessage.method`: 4 reads, `log.ts:71/109`, `token-auth.ts:111`, `audit.ts:70`.
- `http.ServerResponse.headersSent`: 5 reads, `package.ts:78/85`, `stage.ts:294`, `error.ts:54/68`.

These are Express's `Request.url`/`.method` and `Response.headersSent` (`@types/express-serve-static-core/index.d.ts:650`, `:662`, `:932`). The rerun also adds two `#fact` lines: `req` in `encode-pkg.ts` and in `web/render-web.ts`. Each `req` is now a receiver of a site, which makes it a fact candidate (C111 (8)(b)).

Transcript (indented two spaces):

```text
  + unset NODE_OPTIONS
  + set -o pipefail
  + cd <repo>
  + PY=.venv/bin/python
  ++ sed -n 's/^NODE_BIN := //p' Makefile
  + NODE_BIN=/opt/homebrew/Cellar/node/26.7.0/bin
  + for c in pm2 verdaccio
  + tools/fetch-corpus.sh pm2
    pm2: verified at cd6b1b4c592117212d7349d6932288613f336c15
  + .venv/bin/python tools/corpus.py files pm2 --refused scan-results/js-map/pm2.refused.tsv
  ++ mktemp -d
  ++ '[' pm2 = verdaccio ']'
  + env -i PATH=/opt/homebrew/Cellar/node/26.7.0/bin:/usr/bin:/bin HOME=<scratch>/tmp.wJTdjlrpfY LANG=C.UTF-8 .venv/bin/python tools/limit.py --seconds 1800 -- /opt/homebrew/Cellar/node/26.7.0/bin/node --max-old-space-size=4096 --stack-size=4000 tools/oracle/javascript/jsmap.js oracle --tool tools/oracle/javascript --surface coverage/javascript-api-surface.txt --root corpus/pm2 --files scan-results/js-map/pm2.files --deps .js-deps/pm2
  + echo 'pm2 exit=0'
  pm2 exit=0
  ++ printf '^#count\terror-file\t'
  + grep -c '^#count	error-file	' scan-results/js-map/pm2.oracle.tsv
  0
  ++ printf '^#count\trefused-read\t'
  + grep -c '^#count	refused-read	' scan-results/js-map/pm2.oracle.tsv
  0
  ++ printf '^#(node|typings)\t'
  + grep -cE '^#(node|typings)	' scan-results/js-map/pm2.oracle.tsv
  2
  + for c in pm2 verdaccio
  + tools/fetch-corpus.sh verdaccio
    verdaccio: verified at 8e9efd1a907706d6e67416f102cd33f54b6d6fb0
  + .venv/bin/python tools/corpus.py files verdaccio --refused scan-results/js-map/verdaccio.refused.tsv
  ++ mktemp -d
  ++ '[' verdaccio = verdaccio ']'
  ++ echo --paths tools/oracle/javascript/paths/verdaccio.json
  + env -i PATH=/opt/homebrew/Cellar/node/26.7.0/bin:/usr/bin:/bin HOME=<scratch>/tmp.Xlpqp7Jp2O LANG=C.UTF-8 .venv/bin/python tools/limit.py --seconds 1800 -- /opt/homebrew/Cellar/node/26.7.0/bin/node --max-old-space-size=4096 --stack-size=4000 tools/oracle/javascript/jsmap.js oracle --tool tools/oracle/javascript --surface coverage/javascript-api-surface.txt --root corpus/verdaccio --files scan-results/js-map/verdaccio.files --deps .js-deps/verdaccio --paths tools/oracle/javascript/paths/verdaccio.json
  + echo 'verdaccio exit=0'
  verdaccio exit=0
  ++ printf '^#count\terror-file\t'
  + grep -c '^#count	error-file	' scan-results/js-map/verdaccio.oracle.tsv
  0
  ++ printf '^#count\trefused-read\t'
  + grep -c '^#count	refused-read	' scan-results/js-map/verdaccio.oracle.tsv
  0
  ++ printf '^#(node|typings)\t'
  + grep -cE '^#(node|typings)	' scan-results/js-map/verdaccio.oracle.tsv
  2
  + grep -c '^#framework' scan-results/js-map/verdaccio.oracle.tsv
  150
  ++ printf '^#unresolved\t@verdaccio/'
  + grep -c '^#unresolved	@verdaccio/' scan-results/js-map/verdaccio.oracle.tsv
  0
  + for c in pm2 verdaccio
  + diff /dev/fd/63 /dev/fd/62
  +++ printf '^#fact\t'
  + grep -c '^<'
  ++ grep -v '^#fact	' scan-results/js-map/round2/pm2.oracle.tsv
  +++ printf '^#fact\t'
  ++ grep -v '^#fact	' scan-results/js-map/pm2.oracle.tsv
  0
  + for c in pm2 verdaccio
  + grep -c '^<'
  + diff /dev/fd/63 /dev/fd/62
  +++ printf '^#fact\t'
  +++ printf '^#fact\t'
  ++ grep -v '^#fact	' scan-results/js-map/round2/verdaccio.oracle.tsv
  ++ grep -v '^#fact	' scan-results/js-map/verdaccio.oracle.tsv
  0
```

### (3) the overlay over every surface id, and (4) Go's overlay untouched

**Result: PASS.** The overlays are built from (2b)'s oracle outputs. Both builds exit 0 and the engine refuses 0 rules on each. `git diff --exit-code` on `build/overlay.py` against slice 10's last commit (`a017b80`) exits 0.

pm2 overlay rules: 2218, 1318285 bytes, parse 0.19 s
verdaccio overlay rules: 6244, 4030312 bytes, parse 0.47 s

Rule counts are `grep -c '^- id: '` and bytes are `wc -c`. The parse time is the median of three runs of the witness's engine command under `/usr/bin/time -p` (pm2 0.19 0.19 0.19 s, verdaccio 0.47 0.46 0.47 s), with a load average of 3.07.
- pm2's overlay is byte-identical to the first run's (`96d9940e…c993`), since its oracle output did not change.
- verdaccio's overlay sha256 is `80900da6a9f2b455f7bde7ed71f2865b505d25cc7023e3179dece0d59acd931d`, and its header records the (2b) TSV's sha256, `53358e94…05d2`. It has 172 more rules than the first run, from the two new `req` facts.

pm2 projected round 3 scan s: 92.6 of SCAN_SECONDS 1800
verdaccio projected round 3 scan s: 70.1 of SCAN_SECONDS 1800

Each projection is round 2's map scan (feasibility-2.md: 91.3 s and 49.8 s) plus (5)'s overlay scan (1.3 s and 20.3 s). That is an estimate, since round 3 scans both together.

The backstop on the real pair (TJS29), pm2's TSV with verdaccio's root, run on the first build:

```text
$ .venv/bin/python build/overlay_javascript.py --root corpus/verdaccio --surface coverage/javascript-api-surface.txt --entries surface scan-results/js-map/pm2.oracle.tsv > /dev/null; echo "exit=$?"
error: lib/API.js: not a regular file under corpus/verdaccio by real path (TJS29: a symlink, a directory, or another corpus's oracle output)
exit=2
```

Transcript of blocks (3) and (4) after (2b), run with `bash -x`, indented two spaces:

```text
  + unset NODE_OPTIONS
  + set -o pipefail
  + cd <repo>
  + PY=.venv/bin/python
  + mkdir -p scan-results/js-map/overlay
  + for c in pm2 verdaccio
  + .venv/bin/python build/overlay_javascript.py --root corpus/pm2 --surface coverage/javascript-api-surface.txt --entries surface --built-ins /dev/fd/63 scan-results/js-map/pm2.oracle.tsv
  ++ sed -n '/^```built-in-ids$/,/^```$/p' docs/plans/js-map/evidence/slice-9.md
  ++ sed '1d;$d'
  + echo 'pm2 exit=0'
  pm2 exit=0
  ++ bash -c 'source tools/_common.sh; resolve_engine'
  + jq '[.errors[] | select(.type == "Rule parse error")] | length'
  ++ mktemp -d
  + <home>/Projects/opengrep/bin/opengrep scan --config scan-results/js-map/overlay/pm2.yaml --json <scratch>/tmp.eFlbCaFQE2
  ┌─────────────┐
  │ Scan Status │
  └─────────────┘
    Scanning 0 files with 2218 Code rules:
    Nothing to scan.
  ┌──────────────┐
  │ Scan Summary │
  └──────────────┘
  Ran 2218 rules on 0 files: 0 findings.
  0
  + for c in pm2 verdaccio
  + .venv/bin/python build/overlay_javascript.py --root corpus/verdaccio --surface coverage/javascript-api-surface.txt --entries surface --built-ins /dev/fd/63 scan-results/js-map/verdaccio.oracle.tsv
  ++ sed -n '/^```built-in-ids$/,/^```$/p' docs/plans/js-map/evidence/slice-9.md
  ++ sed '1d;$d'
  + echo 'verdaccio exit=0'
  verdaccio exit=0
  ++ bash -c 'source tools/_common.sh; resolve_engine'
  + jq '[.errors[] | select(.type == "Rule parse error")] | length'
  ++ mktemp -d
  + <home>/Projects/opengrep/bin/opengrep scan --config scan-results/js-map/overlay/verdaccio.yaml --json <scratch>/tmp.an27MlTnfW
  ┌─────────────┐
  │ Scan Status │
  └─────────────┘
    Scanning 0 files with 6244 Code rules:
    Nothing to scan.
  ┌──────────────┐
  │ Scan Summary │
  └──────────────┘
  Ran 6244 rules on 0 files: 0 findings.
  0
  ++ git log -n1 --format=%H -- docs/plans/js-map/evidence/slice-10.md
  + git diff --exit-code a017b808f90e539a9b6cdc9e2c93145718c1019b HEAD -- build/overlay.py
  + echo exit=0
  exit=0
```

### (5) the diagnostic projection (C111 (8)(f), amended by C118 (2))

**Inputs, by full sha256:**

| File | sha256 |
|---|---|
| `round2/pm2.sites.tsv` | `64fe17fbd6b036673c6f0d2f14c9670a3172fc82abdac825adac6790d8c47e1d` |
| `round2/verdaccio.sites.tsv` | `d70c73dcbf13edba55d6cfda0e24a8ea808949420127ca3239330ff2df4cc8d3` |
| `round2/pm2.oracle.tsv` | `3ce8903deca91de8318c163b8b06ff27d57d5313353d3b3ce31c43ca1ca1d313` |
| `round2/verdaccio.oracle.tsv` | `ee09c587a95b6a01e33ae962c2f2c8e52a6158f88ffecdd07037a31c7fbe9948` |

- Each sites file is identical to round 2's `feasibility/<c>.sites.tsv`.
- C111 (8)(f)'s `d70c73dc…cd3` is the abbreviation C118 (5) corrects to `d70c73dcbf13…4cc8d3`.
- The sites now come from (2b)'s oracle outputs: pm2 `d1e405d6…f060`, verdaccio `53358e94…05d2`.

**Method:** `.venv/bin/python docs/plans/js-map/evidence/overlay-projection.py --corpora pm2 verdaccio` (its docstring). It is the first run's method, with the oracle's sites and `#framework` lines in place of `round2/<c>.sites.tsv`.

pm2 projected: deciding ceiling with overlay 97.91%, overlay precision 97.66%, uncredited no site 0 other id 3
verdaccio projected: deciding ceiling with overlay 96.38%, overlay precision 98.17%, uncredited no site 5 other id 3

**The projection clears both C109 bars, and the projected scan times clear `SCAN_SECONDS`.**
- The deciding sites admitted only by the overlay are pm2 33 and verdaccio 119, and out-of-scope is 0 on both corpora.
- verdaccio's overlay gives 437 results, 8 more than the first run's 429. All 8 come from the two new `req` facts: 7 in `encode-pkg.ts` (`:20/23/24/33 (×2)/35/36`) and 1 at `render-web.ts:38`. Each was read on its corpus line, and all are credited; `encode-pkg.ts:33`'s two results take its read site and its write site. `render-web.ts:101/102` are `res.setHeader` results from the file's `res` fact, which slice 10 already printed, so they were in the first run's 429. (Rework 1 corrected this paragraph, which said 10 results and counted those two.)

**Every uncredited result, read again on its corpus line.** All were already uncredited in the first run, and the reasons are the same.
- **verdaccio, 5 `no site`, all surplus: a second same-id use on one line.** The oracle prints one site per (id, form, file, line).
  - `store/src/lib/storage-utils.ts:592` `parsed.protocol === uplinkUrl.protocol`;
  - `:593` and `store/src/storage.ts:2100`, the same with `.host`;
  - `plugins/audit/src/audit.ts:81` `response.statusCode >= 200 && response.statusCode < 300`;
  - `middleware/src/middlewares/final.ts:44`, the same on `res`.
- **verdaccio, 3 `other id`.**
  - `admin-cli/src/commands/storage/base.ts:55/57`: the fact chain for `rl` starts at `readline.Interface`, while the oracle's sites are `readline/promises.Interface.question`/`.close`.
  - `search/src/search.ts:107`, `bodyStream.on('end', resolve)`: the oracle counts `event-generic` and prints no event site there.
- **pm2, 3 `other id`.**
  - `lib/API.js:289` `std.bufferSize` and `:294` `std.write(…)`: `std` iterates `[process.stdout, process.stderr]`, and its chain starts at `NodeJS.WriteStream` while the sites are `net.Socket.*`.
  - `lib/API/Serve.js:230` `http.IncomingHttpHeaders.authorization`.

The 21 Express-member results of the first run are now credited to the (2b) sites. The full lists are in `scan-results/js-map/overlay/<c>.uncredited.tsv` (not committed).

Transcript (indented two spaces):

```text
  built-in ids: 2053
  pm2 inputs: overlay sha256 96d9940eb0bab741ab69ea73aa5a83276c8bfd38abf5475e9c84f444fdc4c993, oracle TSV sha256 d1e405d6312eb9945bdd186d98b85c8c5b7cebf3e2c25ce3396fde0b8ef4f060 (the overlay header's), round 2 oracle sha256 3ce8903deca91de8318c163b8b06ff27d57d5313353d3b3ce31c43ca1ca1d313, round 2 sites sha256 64fe17fbd6b036673c6f0d2f14c9670a3172fc82abdac825adac6790d8c47e1d
  pm2 deciding sites: 2438
  pm2 added sites: 0
  pm2 added-site ids outside the surface: 0
  pm2 overlay rules: 2218
  pm2 overlay scan: 128 results, out-of-scope 0, built-in ids 0, kept 128, 1.3 s
  pm2 deciding: 2438 sites, 2354 admitted by the map alone (round 2's status), 2387 with the overlay
  pm2 deciding sites admitted only by the overlay: 33
  pm2 projected: deciding ceiling with overlay 97.91%, overlay precision 97.66%, uncredited no site 0 other id 3
  pm2 uncredited detail: credited 125/128; no site 0 (of which a surplus on a line whose own-id sites are taken: 0); other id 3
  pm2 projected round 3 scan s: 92.6 of SCAN_SECONDS 1800
  pm2 uncredited id: globalThis.NodeJS.WriteStream.bufferSize 1 e.g. lib/API.js:289 (other id: net.Socket.bufferSize)
  pm2 uncredited id: globalThis.NodeJS.WriteStream.write 1 e.g. lib/API.js:294 (other id: net.Socket.write)
  pm2 uncredited id: http.IncomingHttpHeaders.authorization 1 e.g. lib/API/Serve.js:230 (other id: globalThis.String.indexOf,http.IncomingMessage.headers)
  verdaccio inputs: overlay sha256 80900da6a9f2b455f7bde7ed71f2865b505d25cc7023e3179dece0d59acd931d, oracle TSV sha256 53358e94382e05adeacbd4aa0f73121e4c391f45e9904734f7b1494f126e05d2 (the overlay header's), round 2 oracle sha256 ee09c587a95b6a01e33ae962c2f2c8e52a6158f88ffecdd07037a31c7fbe9948, round 2 sites sha256 d70c73dcbf13edba55d6cfda0e24a8ea808949420127ca3239330ff2df4cc8d3
  verdaccio deciding sites: 800
  verdaccio added sites: 30
  verdaccio added-site ids outside the surface: 0
  verdaccio overlay rules: 6244
  verdaccio overlay scan: 437 results, out-of-scope 0, built-in ids 0, kept 437, 20.3 s
  verdaccio deciding: 800 sites, 652 admitted by the map alone (round 2's status), 771 with the overlay
  verdaccio deciding sites admitted only by the overlay: 119
  verdaccio projected: deciding ceiling with overlay 96.38%, overlay precision 98.17%, uncredited no site 5 other id 3
  verdaccio uncredited detail: credited 429/437; no site 5 (of which a surplus on a line whose own-id sites are taken: 5); other id 3
  verdaccio projected round 3 scan s: 70.1 of SCAN_SECONDS 1800
  verdaccio uncredited id: url.URL.host 2 e.g. packages/store/src/lib/storage-utils.ts:593; packages/store/src/storage.ts:2100
  verdaccio uncredited id: http.IncomingMessage.statusCode 1 e.g. packages/plugins/audit/src/audit.ts:81
  verdaccio uncredited id: http.ServerResponse.statusCode 1 e.g. packages/middleware/src/middlewares/final.ts:44
  verdaccio uncredited id: readline.Interface.close 1 e.g. packages/admin-cli/src/commands/storage/base.ts:57 (other id: readline/promises.Interface.close)
  verdaccio uncredited id: readline.Interface.question 1 e.g. packages/admin-cli/src/commands/storage/base.ts:55 (other id: globalThis.String.trim,readline/promises.Interface.question)
  verdaccio uncredited id: stream.Readable.event:end 1 e.g. packages/search/src/search.ts:107 (other id: globalThis.Promise,stream.Readable.on)
  verdaccio uncredited id: url.URL.protocol 1 e.g. packages/store/src/lib/storage-utils.ts:592
  projection clears both C109 bars and SCAN_SECONDS
```

### (6) Invariant disposition (C86)

SMTC is UNHEALTHY in this session, so `sf-spec-authoring` could not run. The disposition is the existing check:

- invariant: every overlay point lies in its fact's file and name, rule half (C86; the paths: suffix limit, C111 (8)(d)) — existing check: tests/tools/test_overlay_javascript.py: test_JS_T93b_a_rule_is_scoped_to_its_fact_file_and_a_glob_name_is_refused, test_JS_T95_fact_text_never_becomes_pattern_text, test_JS_T95_a_root_exclude_naming_a_component_of_the_root_path_is_refused. Limit: the tests pin the rule half on fixtures: every rule is `paths:`-scoped to its fact's file, and its `$R`/`$F` regex admits only the fact's escaped names. They do not prove every code path. A `paths:` include matches by suffix, so the engine still reports a point in a deeper file with the same suffix (T93b: `deep/packages/x/b.ts`). The point half is the `overlay_file` drop in slices 12 and 13.

## History: the first projection, BLOCKED (2026-10-13)

This was recorded before C117 and C118, on the overlays built from slice 10's oracle outputs and with sites from `round2/<c>.sites.tsv`. The evidence lines are indented four spaces, so that the witness greps count only the current ones.

#### (3), first run: the overlay over every surface id, and (4) Go's overlay untouched

**Result: PASS.** Both builds exit 0 and the engine refuses 0 rules on each. `git diff --exit-code` on `build/overlay.py` against slice 10's last commit (`a017b80`) exits 0.

    pm2 overlay rules: 2218, 1318285 bytes, parse 0.19 s
    verdaccio overlay rules: 6072, 3914424 bytes, parse 0.45 s

Rule counts are `grep -c '^- id: '` and bytes are `wc -c` of `scan-results/js-map/overlay/<c>.yaml`. The overlay sha256s are pm2 `96d9940eb0bab741ab69ea73aa5a83276c8bfd38abf5475e9c84f444fdc4c993` and verdaccio `89ab6d804b56b3c63740d9dce2a11b9fe61477d26bdf229ac3aca5e24eea7531`. Both are byte-identical across two builds, so the builder is deterministic. Their headers record the oracle TSVs' sha256: pm2 `d1e405d6…f060` and verdaccio `eba9e316…b221`, slice 10's outputs.

The parse time is the wall time of the witness's engine command (`/usr/bin/time -p`, the median of three runs: pm2 0.19 0.19 0.19 s, verdaccio 0.46 0.45 0.45 s). The load average was 7.34 at the time. The builder itself took 0.94 s and 2.46 s.

    pm2 projected round 3 scan s: 93.4 of SCAN_SECONDS 1800
    verdaccio projected round 3 scan s: 64.5 of SCAN_SECONDS 1800

Each projection is round 2's map scan (feasibility-2.md: `pm2 engine: … 91.3 s`, `verdaccio engine: … 49.8 s`) plus witness (5)'s overlay scan (2.1 s and 14.7 s). Both are under `SCAN_SECONDS`, so TJS30 (4)'s regrouping is not triggered. Round 3 scans the map's rules and the overlay together, so the sum is an estimate, not a measurement.

The backstop on the real pair (TJS29), pm2's TSV with verdaccio's root:

```text
$ .venv/bin/python build/overlay_javascript.py --root corpus/verdaccio --surface coverage/javascript-api-surface.txt --entries surface scan-results/js-map/pm2.oracle.tsv > /dev/null; echo "exit=$?"
error: lib/API.js: not a regular file under corpus/verdaccio by real path (TJS29: a symlink, a directory, or another corpus's oracle output)
exit=2
```

Transcript of blocks (3) and (4), run with `bash -x`. The engine's empty-target banners are kept, and the output is indented two spaces:

```text
  + unset NODE_OPTIONS
  + set -o pipefail
  + cd <repo>
  + PY=.venv/bin/python
  + mkdir -p scan-results/js-map/overlay
  + for c in pm2 verdaccio
  + .venv/bin/python build/overlay_javascript.py --root corpus/pm2 --surface coverage/javascript-api-surface.txt --entries surface --built-ins /dev/fd/63 scan-results/js-map/pm2.oracle.tsv
  ++ sed -n '/^```built-in-ids$/,/^```$/p' docs/plans/js-map/evidence/slice-9.md
  ++ sed '1d;$d'
  + echo 'pm2 exit=0'
  pm2 exit=0
  ++ bash -c 'source tools/_common.sh; resolve_engine'
  + jq '[.errors[] | select(.type == "Rule parse error")] | length'
  ++ mktemp -d
  + <home>/Projects/opengrep/bin/opengrep scan --config scan-results/js-map/overlay/pm2.yaml --json <scratch>/tmp.ky8ksVcCA7
  ┌─────────────┐
  │ Scan Status │
  └─────────────┘
    Scanning 0 files with 2218 Code rules:
    Nothing to scan.
  ┌──────────────┐
  │ Scan Summary │
  └──────────────┘
  Ran 2218 rules on 0 files: 0 findings.
  0
  + for c in pm2 verdaccio
  + .venv/bin/python build/overlay_javascript.py --root corpus/verdaccio --surface coverage/javascript-api-surface.txt --entries surface --built-ins /dev/fd/63 scan-results/js-map/verdaccio.oracle.tsv
  ++ sed -n '/^```built-in-ids$/,/^```$/p' docs/plans/js-map/evidence/slice-9.md
  ++ sed '1d;$d'
  + echo 'verdaccio exit=0'
  verdaccio exit=0
  ++ bash -c 'source tools/_common.sh; resolve_engine'
  + jq '[.errors[] | select(.type == "Rule parse error")] | length'
  ++ mktemp -d
  + <home>/Projects/opengrep/bin/opengrep scan --config scan-results/js-map/overlay/verdaccio.yaml --json <scratch>/tmp.6nkVnOVC1V
  ┌─────────────┐
  │ Scan Status │
  └─────────────┘
    Scanning 0 files with 6072 Code rules:
    Nothing to scan.
  ┌──────────────┐
  │ Scan Summary │
  └──────────────┘
  Ran 6072 rules on 0 files: 0 findings.
  0
  ++ git log -n1 --format=%H -- docs/plans/js-map/evidence/slice-10.md
  + git diff --exit-code a017b808f90e539a9b6cdc9e2c93145718c1019b HEAD -- build/overlay.py
  + echo exit=0
  exit=0
```

#### (5), first run: the diagnostic projection (C111 (8)(f))

**Inputs, checked against their full hashes.** The round 2 files C111 (8)(f) abbreviates:

| File | sha256 |
|---|---|
| `scan-results/js-map/round2/pm2.sites.tsv` | `64fe17fbd6b036673c6f0d2f14c9670a3172fc82abdac825adac6790d8c47e1d` |
| `scan-results/js-map/round2/verdaccio.sites.tsv` | `d70c73dcbf13edba55d6cfda0e24a8ea808949420127ca3239330ff2df4cc8d3` |
| `scan-results/js-map/round2/pm2.oracle.tsv` | `3ce8903deca91de8318c163b8b06ff27d57d5313353d3b3ce31c43ca1ca1d313` |
| `scan-results/js-map/round2/verdaccio.oracle.tsv` | `ee09c587a95b6a01e33ae962c2f2c8e52a6158f88ffecdd07037a31c7fbe9948` |

- Each sites file is identical to round 2's `scan-results/js-map/feasibility/<c>.sites.tsv` (`shasum -a 256` gives the same hash).
- C111 (8)(f)'s `d70c73dc…cd3` for verdaccio is an abbreviation of `d70c73dcbf…4cc8d3`. The file is unchanged.
- The deciding counts reproduce slice-10.md's: pm2 2,438 sites with 2,354 admitted, verdaccio 800 with 652.

**Method:** `docs/plans/js-map/evidence/overlay-projection.py` (its docstring), run as `.venv/bin/python docs/plans/js-map/evidence/overlay-projection.py --corpora pm2 verdaccio`.
- It runs one scan of the overlay alone per corpus through `tools/scan.sh` (`SCAN_FILES`) under `tools/limit.py --seconds 1800`.
- It drops results outside their `overlay_file` (0 on both corpora) and leaves out built-in ids (the overlay holds none).
- It credits one-to-one against round 2's sites by id, file and spanned line.
- An uncredited result is `other id` when a site of another id is on its line, else `no site`.

    pm2 projected: deciding ceiling with overlay 97.91%, overlay precision 97.66%, uncredited no site 0 other id 3
    verdaccio projected: deciding ceiling with overlay 96.38%, overlay precision 93.24%, uncredited no site 24 other id 5

**Verdict of the projection: BLOCKED**, because verdaccio's overlay precision is under 95.0%.

The deciding sites admitted only by the overlay are pm2 33 and verdaccio 119. The ceilings equal slice-10.md's arithmetic projection on pm2 (97.91%, 2387/2438) and fall 1 short of it on verdaccio (771 against 772 of 800).

**Every uncredited result, read on its corpus line:**

- **verdaccio, 21 of 29: members the Express typings redeclare.**
  - `http.IncomingMessage.url` ×12 and `.method` ×4, on Express `Request`.
  - `http.ServerResponse.headersSent` ×5, on Express `Response`.
  - `@types/express-serve-static-core/index.d.ts` declares `method: string` (:650), `url: string` (:662) and `headersSent: boolean` (:932) in its own interfaces. The oracle resolves `req.url` to that declaration, which is no Node symbol, so it prints no site and no `#framework` line. An example is `packages/api/src/package.ts:90`, `debug('…', req.url)`: the file's only lines there are `#framework` lines for other members (`:91` destroy, `:97` removeHeader).
  - The fact for `req` names the nearest Node owner, `http.IncomingMessage` (C63), so the overlay labels the read with the Node id.
  - The lines are `package.ts:78/85/90/103`, `stage.ts:294`, `error.ts:54/68`, `log.ts:66/67/71 (×2)/76/109`, `make-url-relative.ts:21/32/34/38/40/41`, `token-auth.ts:111` and `audit.ts:70`. `make-url-relative.ts:32` and `token-auth.ts:111` count as `other id`, since another member's site is on the line.
  - Without these 21, verdaccio's precision would be 400/408 = 98.04%. That is arithmetic, not a measurement.
- **verdaccio, 5: a second use of one id on one line.** The oracle prints one site per (id, form, file, line), so the second result is a surplus under one-to-one credit:
  - `storage-utils.ts:592` `parsed.protocol === uplinkUrl.protocol`;
  - `:593` and `storage.ts:2100`, the same with `.host`;
  - `audit.ts:81` `response.statusCode >= 200 && response.statusCode < 300`;
  - `final.ts:44`, the same shape on `res`.

  Each line's first result is credited. If results were deduplicated by line instead, as round 2 deduplicates map results by line span, verdaccio would be 94.33% (399/423 in the script's first run). That is still under 95.0%.
- **verdaccio, 3: fact and site disagree on the id.**
  - `admin-cli/src/commands/storage/base.ts:55/57`: `rl` is made by `readlinePromises.createInterface`. The oracle's sites are `readline/promises.Interface.question`/`.close`, but the fact's chain starts at `readline.Interface`.
  - `search/src/search.ts:107`, `bodyStream.on('end', resolve)`: the oracle counts `event-generic` there and prints no event site, while the overlay's `stream.Readable.event:end` rule matches.
- **pm2, 3: fact and site disagree on the id.**
  - `lib/API.js:289` `std.bufferSize` and `:294` `std.write(…)`: `std` iterates `[process.stdout, process.stderr]`. Its fact chain starts at `globalThis.NodeJS.WriteStream`, and the oracle's sites are `net.Socket.bufferSize` and `net.Socket.write`.
  - `lib/API/Serve.js:230`: `http.IncomingHttpHeaders.authorization`, beside `http.IncomingMessage.headers` and `String.indexOf` sites.

The full lists are `scan-results/js-map/overlay/<c>.uncredited.tsv` (not committed).

Transcript (output indented two spaces, so each witness line above appears once):

```text
  built-in ids: 2053
  pm2 inputs: overlay sha256 96d9940eb0bab741ab69ea73aa5a83276c8bfd38abf5475e9c84f444fdc4c993, oracle TSV sha256 d1e405d6312eb9945bdd186d98b85c8c5b7cebf3e2c25ce3396fde0b8ef4f060 (the overlay header's), round 2 sites sha256 64fe17fbd6b036673c6f0d2f14c9670a3172fc82abdac825adac6790d8c47e1d
  pm2 overlay rules: 2218
  pm2 overlay scan: 128 results, out-of-scope 0, built-in ids 0, kept 128, 2.1 s
  pm2 deciding: 2438 sites, 2354 admitted by the map alone (round 2), 2387 with the overlay
  pm2 deciding sites admitted only by the overlay: 33
  pm2 projected: deciding ceiling with overlay 97.91%, overlay precision 97.66%, uncredited no site 0 other id 3
  pm2 uncredited detail: credited 125/128; no site 0 (of which a surplus on a line whose own-id sites are taken: 0); other id 3
  pm2 projected round 3 scan s: 93.4 of SCAN_SECONDS 1800
  pm2 uncredited id: globalThis.NodeJS.WriteStream.bufferSize 1 e.g. lib/API.js:289 (other id: net.Socket.bufferSize)
  pm2 uncredited id: globalThis.NodeJS.WriteStream.write 1 e.g. lib/API.js:294 (other id: net.Socket.write)
  pm2 uncredited id: http.IncomingHttpHeaders.authorization 1 e.g. lib/API/Serve.js:230 (other id: globalThis.String.indexOf,http.IncomingMessage.headers)
  verdaccio inputs: overlay sha256 89ab6d804b56b3c63740d9dce2a11b9fe61477d26bdf229ac3aca5e24eea7531, oracle TSV sha256 eba9e31686a9ac45da46a8e29317646fba860260504feacda2fd3f3d1360b221 (the overlay header's), round 2 sites sha256 d70c73dcbf13edba55d6cfda0e24a8ea808949420127ca3239330ff2df4cc8d3
  verdaccio overlay rules: 6072
  verdaccio overlay scan: 429 results, out-of-scope 0, built-in ids 0, kept 429, 14.7 s
  verdaccio deciding: 800 sites, 652 admitted by the map alone (round 2), 771 with the overlay
  verdaccio deciding sites admitted only by the overlay: 119
  verdaccio projected: deciding ceiling with overlay 96.38%, overlay precision 93.24%, uncredited no site 24 other id 5
  verdaccio uncredited detail: credited 400/429; no site 24 (of which a surplus on a line whose own-id sites are taken: 5); other id 5
  verdaccio projected round 3 scan s: 64.5 of SCAN_SECONDS 1800
  verdaccio uncredited id: http.IncomingMessage.url 12 e.g. packages/api/src/package.ts:90; packages/api/src/package.ts:103; packages/middleware/src/middlewares/log.ts:66
  verdaccio uncredited id: http.ServerResponse.headersSent 5 e.g. packages/api/src/package.ts:78; packages/api/src/package.ts:85; packages/api/src/stage.ts:294
  verdaccio uncredited id: http.IncomingMessage.method 4 e.g. packages/middleware/src/middlewares/log.ts:71; packages/middleware/src/middlewares/log.ts:109; packages/middleware/src/middlewares/token-auth.ts:111 (other id: globalThis.Set.has)
  verdaccio uncredited id: url.URL.host 2 e.g. packages/store/src/lib/storage-utils.ts:593; packages/store/src/storage.ts:2100
  verdaccio uncredited id: http.IncomingMessage.statusCode 1 e.g. packages/plugins/audit/src/audit.ts:81
  verdaccio uncredited id: http.ServerResponse.statusCode 1 e.g. packages/middleware/src/middlewares/final.ts:44
  verdaccio uncredited id: readline.Interface.close 1 e.g. packages/admin-cli/src/commands/storage/base.ts:57 (other id: readline/promises.Interface.close)
  verdaccio uncredited id: readline.Interface.question 1 e.g. packages/admin-cli/src/commands/storage/base.ts:55 (other id: globalThis.String.trim,readline/promises.Interface.question)
  verdaccio uncredited id: stream.Readable.event:end 1 e.g. packages/search/src/search.ts:107 (other id: globalThis.Promise,stream.Readable.on)
  verdaccio uncredited id: url.URL.protocol 1 e.g. packages/store/src/lib/storage-utils.ts:592
  BLOCKED
```


## Witness (1) and (2), run by the main agent after code review and C119

Both were run one after the other at bfa512a (Gate 4 re-approved with C119; the code is 31911fc's).
- (1) `make js-test 2>&1 | tee /tmp/js-test.txt`: js-test exit=0 (real 886.50 s). `Ran 157 tests` ended `OK`, and `Ran 106 tests` ended `OK (skipped=1)`, so the OK-line grep prints 2. The skipped/FAIL/ERROR grep prints 0. The ok rows include test_JS_T90e_, test_JS_T93_, test_JS_T93b_, test_JS_T93c_, test_JS_T93d_, test_JS_T94_, test_JS_T95_, test_JS_T95b_ and test_JS_T95d_.
- (2) `make check; echo "exit=$?"`: check exit=0 (real 4230.89 s), `Ran 508 tests` ended `OK (skipped=113)`, with rule tests `passed=98 failed=0 no-fixture=0`. Afterwards `git status --porcelain --untracked-files=no` prints nothing, so no generated file moved.

## Reviews and QA

- code-review round 1 (590f3ff..c5b256d): SHIP with three MINORs and two NITs. The MINORs: the type-literal exclusion was untested; witness (5) gave 10 new-`req` results where the scan shows 8; top-level directory names were not checked for glob characters. The NITs: 03's `receiver_forms` description, and the exit codes for a non-UTF-8 TSV and a repeated fact. Q4 judged the T90e `l.url` row wrong and the code right; C119 corrected the row. All of these were settled in 31911fc (Rework 1).
- security round 1: FIX (MINOR). A backslash in a fact path, and glob characters in top-level directory names, could shift or blank a rule's `paths:` scope. Settled in 31911fc.
- code-review round 2 (c5b256d..31911fc): SHIP, with every finding settled and nothing new.
- security round 2: CLEAR, with both findings closed and nothing carried.
- qa (sf-verification, 590f3ff..HEAD): VERIFIED. Witness blocks (1)–(5) and (2b) match. The overlays rebuild byte-identical, and the engine parse refuses 0 rules. The projection was replayed from the saved scan JSON, line for line. Every test row has an observed red.

- user: slice 11 accepted on 2026-10-13 ("continue" at the slice 11 presentation), with the Limits as recorded here.
