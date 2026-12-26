# Slice 1: the tracer — `jsmap.js oracle` on fixtures, and the Go/Python/Java baseline

## Engineering

### What was built

- `docs/plans/js-map/evidence/regress-snapshot.sh OUT` (C84). It runs `make regress-go`, `make regress-python` and `make regress-java` under `set -o pipefail` and appends each recipe's stdout to `OUT`, followed by `<target> exit=<code>`. Then it writes:
  - one `sha256 <hex> scan-results/<c>.poi.jsonl` line per corpus, in the order of the Makefile's `GO_CORPORA`, `PY_CORPORA` and `JAVA_CORPORA`;
  - one `sha256 <hex> compose:<c>` line per `compose.py … source-sink` output, in the same order.

  stderr is not captured, because it holds timings. A missing record file or a failed compose is written as a line instead of a hash, and the script exits 1.
- `docs/plans/js-map/evidence/regress-before.txt`: the baseline, written before any file a regress recipe reads was changed.
- The tool package, `tools/oracle/javascript/package.json` and `package-lock.json`:
  - exact pins `typescript` 6.0.3, `@types/node` 26.6.4, `types-node-22` (`npm:@types/node@22.20.5`) and `types-node-24` (`npm:@types/node@24.19.1`);
  - the lock has 7 packages, the three `undici-types` included;
  - the lock was made by `npm install --package-lock-only --ignore-scripts` under `env -i`, with empty user and global configs and the public registry.
- `tools/oracle/javascript/jsmap.js`, `oracle` mode only. It implements:
  - the C27 guard (exit 3) and the C48 pin (exit 4). Versions are read from `package.json` before TypeScript is loaded, and TypeScript loads only by an absolute path whose real path lies under `--tool`;
  - the C23 options with C70's `types: ["node"]` and a fixed `typeRoots`;
  - a jailed CompilerHost (C23, C49) and a resolver: built-ins go to the ambient typings, relative specifiers resolve inside the jail, and bare specifiers resolve only under `<deps>/node_modules` (or the tool's `node_modules` for the typings' own imports);
  - C24 membership by real path, plus the one-typings-root and `lib.esnext.d.ts` checks;
  - the id rule (C40, C60, C61, C67, C72) and event keys (C25, C32);
  - C63 inherited ids read from `--surface`;
  - C53 root files only, C54 `#node`/`#typings`, and C64 `error-file`/`semantic-file`;
  - the `#count` categories of 03.
- The fixtures under `tests/javascript/oracle/`:
  - `basic/`: probe-4's `a.ts`, `b.js` and `fakeexp`, a committed fixture `surface.txt`, and a hand-derived `expected.tsv`;
  - canaries `events/` (T8), `membership/` (T9, T59), `jail/` and `jail-read/` (T11a), `unicode/` (T13), `aliases/` (T62), `signatures/` (T63a), `errors/` (T65a) and `tworoots/` (T59). T14a, T15a and T52 build their trees in temp directories.
- `tests/tools/test_jsmap.py`: 31 methods named `test_JS_T<N>…`, with no docstrings (20 at 588d8a0, 27 after the first rework, 31 after Rework 2).
- `Makefile`: `NODE_BIN :=` a literal path (C90 (8)), `NPM_VERSION := 11.19.0` (rework 9), `js-tool`, `js-test` with `JS_TEST_MODULES := test_jsmap` and then the six shared modules (C85), and both targets added to `.PHONY`.
- `.gitignore`: `tools/oracle/javascript/node_modules/`.

### How `expected.tsv` was derived (independent of the code)

`basic/expected.tsv` was written by hand before `jsmap.js` first ran, from two sources:
- probe-4's measured resolutions (the declaring class, file and `param0` per call);
- the 26.6.4 typings text, read for each declaration. For example:
  - `spawn(command)` returns `ChildProcessWithoutNullStreams` (`child_process.d.ts:697`), whose `stdout` is declared at `:477`;
  - `interface Buffer` is in `global {}` (`buffer.d.ts:82`, `:205`);
  - `interface Process` is in `global { namespace NodeJS }` (`process.d.ts:140`, `:145`, `:739`);
  - `var require: NodeJS.Require` (`module.d.ts:711`).

The C63 rows come from the fixture surface. With an empty surface the same run gives `stream.Writable.write`, `stream.Writable.end` and `net.Server.listen` instead, which was checked by hand.

### Witness (0): the baseline (C84)

```text
$ grep -c 'exit=0' docs/plans/js-map/evidence/regress-before.txt
3
$ grep -c '^sha256 ' docs/plans/js-map/evidence/regress-before.txt
18
$ bash docs/plans/js-map/evidence/regress-snapshot.sh /tmp/js-regress-again.txt; diff docs/plans/js-map/evidence/regress-before.txt /tmp/js-regress-again.txt
(exit=0; diff printed nothing)
```

The second run took 21:52 wall and the committed one 21:06. Both ran before the Makefile changed. The new files that existed by then were in directories no regress recipe reads: the tool package, the fixtures and the draft test module.

The first attempt failed and is not the baseline:
- It ran from 22:59 to 23:37. `make regress-java` exited 2 with `limit: tools/scan.sh: timed out after 1800s` / `error: remoting: scan failed`.
- Its remoting and stapler hashes were of record files left by an earlier run at 14:15.
- The 15-minute load average was 9.43 at the time, from another project's processes on this shared machine (Known limits Java (l)).
- No code was involved, so nothing was patched. The file was moved aside, and the script was rerun unchanged at a lower load and passed. The failed file is kept outside the repository, in the session scratchpad.

### Witness (1): the tool package (rerun after the rework)

```text
$ make js-tool; echo "exit=$?"
added 7 packages in 348ms
exit=0
$ "$NODE_BIN/node" -p 'require("./tools/oracle/javascript/node_modules/typescript").version'
6.0.3
```

The recipe now checks `npm --version` = 11.19.0 under `env -i` before `npm ci`: `make js-tool NPM_VERSION=0.0.0` prints `error: /opt/homebrew/Cellar/node/26.7.0/bin/npm is 11.19.0, which is not 0.0.0` and exits 2, and npm ci never runs.

### Witness (2): the oracle on the basic fixture (rerun after Rework 2)

```text
exit=0
$ diff tests/javascript/oracle/basic/expected.tsv scan-results/js-map/basic.tsv
(nothing)
$ cut -f1,2 scan-results/js-map/basic.tsv | sort -u | grep -cxE '(fs\.createWriteStream<TAB>call|fs\.WriteStream\.write<TAB>call|fs/promises\.readFile<TAB>call|globalThis\.require<TAB>call)'
4
```

`basic/expected.tsv` has not changed since 588d8a0.

### Witness (3): the JS test run (C85; rerun after Rework 2)

```text
$ make js-test > /tmp/js-test.txt 2>&1; echo "exit=$?"
exit=0
Ran 31 tests in 13.218s / OK
Ran 84 tests in 314.332s / OK (skipped=1)
$ grep -cE '^(OK|OK \(skipped=[0-9]+\))$' /tmp/js-test.txt
2
$ grep -cE '^test_JS_T[0-9]+[a-z]?_.* \.\.\. (skipped|FAIL|ERROR)' /tmp/js-test.txt
0
$ grep -E '^test_JS_T[0-9]+[a-z]?_.* \.\.\. ok$' /tmp/js-test.txt | grep -oE '^test_JS_T[0-9]+[a-z]?_' | sort -u
test_JS_T11a_ test_JS_T13_ test_JS_T14a_ test_JS_T15a_ test_JS_T52_ test_JS_T57_ test_JS_T59_ test_JS_T62_ test_JS_T63a_ test_JS_T65a_ test_JS_T7_ test_JS_T8_ test_JS_T9_
```

The one skip is in the shared run: `test_corpus`'s `APFS refuses file names that are not valid UTF-8`, a platform skip that C85 allows. T57 is slice 3's row (C53, `jsdeps` tar names); its oracle half was added at the security review's request.

### TDD

The `tdd:` lines are in `tdd-slice-1.md`, one per test.

The reds were taken against the repository with `jsmap.js` absent. Each feature was then also mutated one at a time, and the matching test was run against the mutant.

Measured at 588d8a0: 17 mutant runs of 16 distinct mutations ("jail open" ran against two tests). On the first run 16 were killed and 1 survived: "no C61 callee id". It survived because C67's sole-var rule already named every T63 site. So `require.resolve('./x')` was added to the T63a fixture, and the rerun killed it. Its signature belongs to `interface RequireResolve`, which types a property, not a var. C61 gives `globalThis.require.resolve`; the owner path would give `globalThis.NodeJS.RequireResolve`.

In the rework, 7 more mutants were run, one per new feature, and all 7 were killed on the first run: no instantiating owner, no destructured reads, no bracket reads, no zero-work refusal, duplicates kept, display unchecked, and the old denylist guard. One new test, the T14a rewrite, did not fail against the current code; its red was observed against a mutant, as `tdd-slice-1.md` says.

### Deviations from the approved design, and judgement calls

1. **Order of step 1.** The task asked for the baseline before any other file changed. The baseline file was written before any file a regress recipe reads changed: the Makefile, `tools/*.py`, `build/`, `maps/`, `rules/` and `corpus.yaml` were untouched until both snapshot runs had finished. The new tool package, fixtures and draft test module were created while the first run was going.
2. **`--paths` is not accepted yet.** It is a usage error, exit 2. Slice 3 adds it with its resolver, so a run that passes it cannot be silently ignored.
3. **`#framework` and `#unresolved` are not emitted yet** (slice 3, C42, C93). The bare-specifier part of the C49 resolver is needed now: T7's `http.ServerResponse.write` at `a.ts:5` reaches the typings only through `fakeexp`, which the witness passes with `--deps`. When slice 3 adds `#framework`, `basic/expected.tsv` gains those lines for the `a.ts` sites typed through `fakeexp`.
4. **What `refused-path` counts.** One line per import whose resolution probed outside the roots, at that import's file and line. A probe outside any import context gets `- 0`, once per refused real path.

   TypeScript's own upward walks are answered "absent" and not counted. These are probes of an ancestor of a jail root, of `<ancestor>/package.json`, or of anything under `<ancestor>/node_modules`, made for the package.json scope, `node_modules` and `@types`. They are searches past an allowed root, which C49 forbids. Counting them would make the count, and `basic/expected.tsv`, depend on how deep the checkout sits.

   Content reads of those paths are still refused and still fail the run.
5. **What `not-in-surface` means in the oracle.** It counts a pinned declaration the id rule cannot name, for example a member of an anonymous type. The oracle does not filter sites by `--surface`: it reads the surface only for C63. Recall counts ids missing from the surface (T43, slice 7), as it does for Java, so `--surface` never decides which sites exist.
6. **Event subscriptions give two sites.** `req.on('end', f)` gives the call site `http.IncomingMessage.on call` (C36 (2): a method gives `call`) and the event site `http.IncomingMessage.event:end event`.

   T8's "no site" is read as no event site. The `on` call stays, for example `globalThis.NodeJS.EventEmitter.on call`: in 26.6.4 `EventEmitter`'s `on` is declared on `NodeJS.EventEmitter`.

   Subscription methods are `on`, `once`, `addListener`, `prependListener` and `prependOnceListener`. A key whose instantiated type is not a string literal is `event-generic`, unions included.
7. **Reads of variables.** C36 (2) and C68 give a variable or property a `read`/`write` site when it is not a callee. So receivers such as `process` in `process.on(…)`, `Buffer` in `Buffer.from(…)` and `JSON` in `JSON.parse(…)` are `read` sites. Module objects and namespaces (`fs`, `fs.promises`, `path.posix`) are not (C60).
8. **C67 (1) counts var declarations.** "The declared type of exactly one var" is counted over declarations in the pinned files:
   - `var process: NodeJS.Process` is declared twice (`globals.d.ts:3` and `process.d.ts:141`), so `process.on` stays `globalThis.NodeJS.Process.on`, as C40 and 03's Least-confident 1 spell it;
   - `require`, `Buffer` (through `BufferConstructor`), `Function`, `JSON` and `url.URL` have one declaration each and take the var's id.
9. **The line of a site** is the line of the member's name (`.write`) or of the identifier. This follows the Java oracle's `nameLine`; no JS C-row fixes it.
10. **The C24 lib check, and T59's `no-default-lib`.** TypeScript 6.0.3 ignores `/// <reference no-default-lib="true"/>`: the parser drops it (`typescript.js:40533`) and the lib is always loaded. So T59's "no `lib.esnext.d.ts`" case is tested with a copied tool tree whose `typescript/lib` holds only `typescript.js`. The `no-default-lib` count is read from the file's leading comments.

### Rework after code review (FIX FIRST) and security review (FIX)

Each fix was made red first. Its `tdd:` line is under "Rework" in `tdd-slice-1.md`.

1. **Events declared through `InternalEventEmitter` (code review 1, C32).** Ten classes declare their events only as `interface X extends InternalEventEmitter<XEventMap>`: net.Server, ChildProcess, readline.Interface, fs.FSWatcher, dgram.Socket, both Workers, cluster, Http2Session and Utf8Stream. Their `on` resolves to the generic `events.InternalEventEmitter`, which merged different classes' events under one id.

   Reading of C32: "the class that declares `on` for the receiver" is the class that instantiates the event map. So when the declaring owner is `events.InternalEventEmitter`, the owner is taken from the receiver's apparent type: the nearest pinned class or interface whose heritage clause names `InternalEventEmitter`. This applies to the event id and to the `on` call id. C63 is tried first for the call id, so a surface row on a nearer subclass still wins.

   The new fixture `events/src/internal.js` gives `net.Server.event:connection`, `net.Server.on`, `child_process.ChildProcess.event:exit` and `child_process.ChildProcess.on`. The expected ids come from `net.d.ts:628`, `:760` and `:619`, and `child_process.d.ts:26`, `:473` and `:14`. `spawn` returns `ChildProcessWithoutNullStreams`, so the BFS reaches `ChildProcess` through its base types.
2. **Destructuring and bracket reads (code review 2, C36 (2); narrowed in Rework 2).** Reading of C36 (2): a property that is not a callee is a read site. The forms handled and tested:
   - an object binding pattern in a `const`/`let`/`var` with an initializer (`const { argv, env: e } = process`, r.js:1);
   - the same pattern in a `for … of` declaration (`for (const { env } of [process])`, r.js:7, Rework 2);
   - an object literal as the target of `=` (`({ argv: a1, execPath } = process)`, r.js:6, Rework 2);
   - a string-literal element access (`process['env']`, r.js:2; `process['exitCode'] = 1`, r.js:3, a `write`).

   Handled in code but not tested: a destructured parameter typed by its declaration, and nested patterns and targets.

   **Known limit: not handled.** No site, and no count, for:
   - `for ({ env } of xs)` (an assignment target in for-of);
   - array patterns;
   - rest elements;
   - computed keys (`{ [k]: v } = process`);
   - element access with a non-literal key (`process[k]`);
   - a `catch` binding pattern.

   The property is looked up on the apparent type of the destructured value, and the member id goes through C63 and the internal-emitter rule. Functions, and modules such as `const { readFileSync } = require('fs')`, still give no read site.
3. **T14a (code review 3).** It is renamed to `test_JS_T14a_limit_kills_the_oracle_exit_124_and_no_stdout`. It runs `limit.py --seconds 1` on the oracle and checks exit 124 and an empty stdout, which a streaming oracle would fail. That no TSV is renamed is left to T14b in slice 7. The dead `refused-read` count assertion in the jail test was dropped.
4. **Zero work (code review 4).** An empty `--files`, or one whose every line is missing, now exits 1 with `jsmap: --files lists no existing file`, before `createProgram`.
5. **A file listed twice (code review 5).** Two LIST lines resolving to one real path now exit 1, naming both lines, instead of the second being dropped.
6. **The mutant count (code review 6).** It is corrected in "TDD" above.
7. **Unprintable paths (security review 7, T57).** One check, `UNPRINTABLE` (C0/C1 controls, tab, LF and CR included, and the bidi controls U+202A–202E and U+2066–2069), applies in two places. It refuses a LIST line (it was C0/C1 only before), and it refuses every path `display` would print, so a corpus or deps file pulled in by an import fails the run with exit 1. The stderr message escapes the path to ASCII. The T57 tests:
   - the reviewer's tab+LF name forging `#count\tforged\tx\t9`, plus U+202E and U+0085 names, each imported by a root file and carrying `declare global`, exit 1 with no stdout;
   - over basic, membership and jail, every site and `#file` line names a LIST line (C53).
8. **An allowlist, not a denylist (security review 8, C55).** The guard now refuses every variable except `PATH`, `HOME` and `LANG`. No caller sets `LC_*` (the Makefile, `test_jsmap.py` and the witness commands pass exactly those three), so `LC_*` is refused too. T15a adds `NODE_COMPILE_CACHE`, `NODE_PRESERVE_SYMLINKS`, `NODE_REDIRECT_WARNINGS`, `NODE_V8_COVERAGE`, `NODE_ICU_DATA`, `OPENSSL_CONF`, `NODE_DEBUG`, `NODE_DEBUG_NATIVE`, `LC_ALL`, `TZ` and an arbitrary name.

   One platform exception: macOS CoreFoundation sets `__CF_USER_TEXT_ENCODING` inside node at startup. It is in node's `process.env` under `env -i`, while `env -i /usr/bin/env` prints nothing, so no caller passes it. It is allowed on darwin only.

   For slice 7: `env -i bash -c env` prints `PWD`, `SHLVL` and `_`. A recipe must therefore put `env -i` directly before node (or `limit.py`), never before a shell.
9. **The npm version (security review 9).** `$(NODE_BIN)/npm` is a symlink to Homebrew's global npm (`/opt/homebrew/lib/node_modules/npm/bin/npm-cli.js`), outside the pinned Cellar. `make js-tool` now runs `npm --version` under the same `env -i` and fails unless it prints `NPM_VERSION` (11.19.0), before `npm ci` runs.

### Rework 2 (code re-review SHIP with three minor gaps; security re-review FIX)

Each fix was made red first. Its `tdd:` line is under "Rework 2" in `tdd-slice-1.md`. One mutant per fix was run, 6 in all, and all were killed on the first run.

- **S1: the character class.** `UNPRINTABLE` is now `[\p{Cc}\p{Cf}\p{Zl}\p{Zp}]`: controls, format characters, and the line and paragraph separators. This is a superset of the review's list: it includes U+061C, U+200B–U+200F and U+FEFF, and also the soft hyphen, U+2060–U+2064 and the other `Cf` characters. T57 now adds nine names: U+200F, U+061C, U+2028, U+200B, U+200E, U+2029, U+FEFF, U+200C and U+200D. The reviewer's rr2 reproducer now exits 1 with `src/b\u200fq.ts`.
- **S2: stderr.** `jsmap.js` writes stderr in one place, and every message goes through one helper, `ascii`, which turns anything outside printable ASCII into `\uXXXX`. That covers `refused-read` paths, listed paths and program paths. A new T11a test uses `/// <reference path="../../outside/\x1b[31mRED.d.ts" />` and checks that every stderr line is printable ASCII, with the ESC shown as `\u001b`.
- **A: string-bracket calls.** `recv['name'](…)` with a string-literal key is read like `recv.name(…)`: the same `memberId` and owner logic on the receiver's type, and the same subscribe branch. `srv['on']('connection', f)` on a `net.Server` gives `net.Server.on call` and `net.Server.event:connection event` (internal.js:6).
- **B: union receivers.** When a member is declared on `events.InternalEventEmitter` and no single pinned class on the receiver's type instantiates it, for example `(c ? net.createServer() : cp.spawn('x')).on('close', f)` (internal.js:8), no id is built on the generic owner. The call is counted `#count not-in-surface` and the event `#count event-generic`. `instantiator` follows intersections but not unions; a union has no single class.
- **C: assignment and for-of destructuring.** See item 2 above for the forms now handled and the ones left as a known limit. For a for-of declaration, the checker gives the declaration node `any`, and the binding pattern node the element type. This was measured on `[process]` and `new Set([process])`, both of which gave `Process`.

### Checks run

- `node --check` and the pinned `tsc --noEmit --allowJs --checkJs --types node` on `jsmap.js`: exit 0, at 588d8a0 and again after each rework.
- `JS_REQUIRED=1 .venv/bin/python -m unittest -v tests/tools/test_jsmap.py`: 20 tests OK at 588d8a0, 27 after the first rework, 31 after Rework 2.
- `make js-test`: both runs OK, as above.
- `make validate drift unit` (at 588d8a0; the rework touches only `jsmap.js`, `test_jsmap.py`, the JS fixtures and the `js-tool` recipe): exit 0 in 39:47. Validate passed, every coverage file matches its map, and unit ran 349 tests, `OK (skipped=113)`; the skips are the mypy- and JDK-gated tests that `make unit` skips by design. `make test`, the rule tests, was not run: this slice changes no map, rule or generator.

## Invariant dispositions (C86)

Each invariant went to `sf-spec-authoring` on 2026-10-09, run on commit 588d8a0:
- The jail returned REJECT. SMTC's call-site shapes cannot see the path-value checks or methods inherited through `...base`, and the closest candidate's unsafe control did not fire.
- Membership returned UNKNOWN, missing two capabilities: an interprocedural, closure-aware `ordered_obligation`, and a guard that matches a function passed as a callback. All 4 `emit` sites came back unresolved with `missing_caller`.
- The environment guard returned REJECT. One `ordered_obligation` site in `main` decided both controls correctly. It is tied to the mode names, and the cheaper fix is a test per mode.

So each invariant keeps an existing check, with its limit stated below.

- invariant: the oracle's program reads no content outside its three roots (C23, C49) — existing check: tests/tools/test_jsmap.py: test_JS_T11a_content_request_outside_the_roots_exits_1 (with test_JS_T11a_jail_probes_counted_nothing_outside_read and test_JS_T11a_listed_path_resolving_outside_the_root_exits_1). Limit: the tests exercise fixture paths only, not every CompilerHost method. Whether `...base` passes TypeScript an unjailed method such as `readDirectory` is a review question for this slice.
- invariant: a site is emitted only when its declaration's real path is under the pinned @types/node or typescript/lib (C24, C57) — existing check: tests/tools/test_jsmap.py: test_JS_T9_membership_by_real_path_not_by_name (with the three test_JS_T59_* tests). Limit: fixture declarations only.
- invariant: every tool-package node run is version-checked and refuses a polluted environment; callers use node by absolute path with an allowlisted environment (C27, C48, C55) — existing check: tests/tools/test_jsmap.py: test_JS_T15a_refuses_a_polluted_environment (with test_JS_T15a_test_helper_never_passes_the_parent_environment and the test_JS_T52_* tests). Limit: in slice 1 these cover only the `oracle` mode. Slices 2 and 4 must run the T15 and T52 cases for `surface`, `runtime` and `anchors` (T15b, T15c).

## Reviews

- code-review: first FIX FIRST (5 findings), then SHIP with three MINOR gaps after rework 1, then SHIP after rework 2 (commit 12ca641).
- security: first FIX (1 MAJOR on forged TSV lines, 2 MINOR), then FIX after rework 1 (2 MINOR: missing invisible and bidi characters, raw stderr paths), then CLEAR after rework 2. Known limit: blank-rendering characters outside the control and format classes (U+3164, U+2800, U+00A0, …) can still appear in a printed path. They cannot forge a line, and the threat model's scope (TJS14/C53) is control and bidi characters.
- qa (sf-verification): VERIFIED at 12ca641. Witness blocks (1)–(4) were rerun. For block (0), git shows no regress-recipe input changed after the baseline apart from the Makefile's js-* targets.
