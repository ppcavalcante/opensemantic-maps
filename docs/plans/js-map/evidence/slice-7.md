# Slice 7: oracle and scope fixes

## Engineering

### Result

The four C99 (2) changes are in, each red first; the TDD lines are in [tdd-slice-7.md](tdd-slice-7.md).
- The oracle's program holds no DOM lib, whatever a dependency references.
- verdaccio's scope is its Node packages.
- A `new` site names the class constructed.
- A bare global that only qualifies a surface member is no site.

On verdaccio's slice-3 list of 684 files, the oracle now prints 0 ids outside the surface. Slice 6 printed 98.

The eight counts (witness block (3)). "Before" is slice 6's oracle output at `scan-results/js-map/feasibility/{pm2,verdaccio}.oracle.tsv` (83 and 684 files). It was written at 19:10–19:12 on 2026-10-10 by the measurement whose results 0e6c0c3 committed at 19:17, so the oracle is HEAD's (1d6ebbf's `jsmap.js` is unchanged since). "After" is this slice's slice-3 block (2) run, at `scan-results/js-map/{pm2,verdaccio}.oracle.tsv` (83 and 278 files):

pm2 lib-reference before: 0
pm2 lib-reference after: 0
pm2 semantic-file before: 52
pm2 semantic-file after: 52
verdaccio lib-reference before: 0
verdaccio lib-reference after: 0
verdaccio semantic-file before: 350
verdaccio semantic-file after: 32

How to read them:
- `lib-reference` did not exist before this slice, so each "before" is 0 by construction. It does not measure the directives honoured then. On the 684-file list the program reached one such directive: `<deps>/node_modules/highlight.js/types/index.d.ts` line 4, `/// <reference lib="dom" />`. The 684-file run below counts it.
  - verdaccio's "after" is 0 because no file in the 278-file scope reaches highlight.js.
  - `.js-deps/verdaccio/node_modules/decode-named-character-reference/index.dom.d.ts` also holds a `lib` reference. No program file reaches it.
- verdaccio's two semantic-file values are on different file lists (684 before, 278 after). The comparisons that hold the list fixed:
  - Slice 6's 350 semantic files, restricted to the 278 in-scope files, are 32. That equals the "after" value.
  - On the 684-file list, semantic-file goes from 350 to 358. Removing the DOM lib adds 8 semantic files. All 8 lie in the two excluded packages:
    - `packages/plugins/ui-theme/src/i18n/config.ts`;
    - in `packages/ui-components/`: `src/components/CopyClipboard/utils.ts`, `src/components/MenuItem/MenuItem.tsx`, `src/configuration.ts`, `src/hooks/useLocalStorage.ts`, `src/hooks/useOnClickOutside.ts`, `src/utils/cli-utils.ts`, `src/utils/url.ts`.

  No file lost its semantic diagnostics (`comm -23` prints nothing). These are TJS18's files that leaned on DOM types.
- pm2's 52 semantic files are the same set before and after (the `#count semantic-file` lines are identical).

Scope (C99 (2)(b)):
- verdaccio's file count after the scope change: 278 (`tools/corpus.py files verdaccio`). It was 684 at slice 3's `corpus.yaml` (3f87637).
- No listed file lies under `packages/ui-components/` or `packages/plugins/ui-theme/` (`grep -cE` prints 0).
- `corpus.yaml` changed in one line, verdaccio's `exclude` (`git diff -U0 3f87637 -- corpus.yaml` gives 2 changed lines).

Node sites inside the two excluded packages, from the 684-file oracle run (`scan-results/js-map/verdaccio-684.oracle.tsv`), counting ids outside `globalThis` (the awk of witness block (3)): **90**.

These are measured, not asserted (TJS21). By id: `url.URL` 19, `path.resolve` 19, `buffer.Blob` 10, `fs.readFileSync` 6, `url.URLSearchParams.get` 4, `url.URL.pathname` 4, `path.join` 4, `url.URLSearchParams` 3, then 21 more over 16 ids, among them `fs.writeFileSync` 1 and `module.createRequire` 1.

By file, 58 of the 90 are in build and test tooling that runs under Node:
- in `packages/plugins/ui-theme/`: `vite.config.mjs` 12, `vitest.config.mjs` 5, `tools/verdaccio.js` 3, `tools/getPackageJson.js` 2, `tools/vite-plugins.mjs` 1, `config/env.js` 3, `index.js` 1;
- in `packages/ui-components/`: `vitest.config.mjs` 3, `tools/vite-plugins.mjs` 2, `tools/generate-github-markdown.mjs` 2, the `vitest/` helpers 5, `src/utils/url.test.ts` 13, `src/store/api.test.ts` 4, the other `*.test.tsx` 2.

The other 32 are browser source, stories and the service worker:
- `src/utils/url.ts` 8, `.storybook/preview.tsx` 2, `public/mockServiceWorker.js` 4;
- `*.stories.tsx` 9, `src/sections/Security/{utils.ts,Success.tsx}` 5, `src/utils/{cli-utils,session-id}.ts` 4.

So the cut removes real Node code (the two packages' build configuration) from the measurement, as well as browser code.

### What was built

- `tools/oracle/javascript/jsmap.js`, `oracle` mode:
  - (a) The compiler host's `getSourceFile` drops every parsed `/// <reference lib=…>` of a file whose real path is outside the tool root. It empties the parsed `libReferenceDirectives` (no host refusal, no diagnostic) and counts `#count\tlib-reference\t<file>\t<line>`, once per file and line.
    - `libReplacement: false` is a fixed option.
    - After the build, the program's lib files must equal `libClosure` exactly, else exit 1 with nothing on stdout. Lib files are the files TypeScript loaded as libs (`program.isSourceFileDefaultLibrary`) and every file under TypeScript's lib directory, by real path. `libClosure` is `lib.esnext.d.ts` and the libs its `lib` references reach through `ts.libMap`, by real path.
    - C24's pinned membership for lib files is narrowed from "under TypeScript's lib directory" to "in that closure".
    - `@types/node` 26.6.4's own references (es2020, esnext.disposable, esnext.float16) lie under the tool root and are kept. The basic fixture and both corpora exit 0, so they are inside the closure.
  - (c) `constructed`: the id of `new X(…)` comes from the symbol the callee names.
    - A Node class or constructor value gives its own `ofSymbol` id.
    - A corpus class, or a corpus value, walks the constructed type's base chain to the nearest pinned type whose id is a `--surface` row (C63).
    - Neither: the signature decides as before ("else the declaring id").
  - (d) `qualifiedBy` and `qualifiers`: each member access whose id is a `--surface` row records its receiver. The visit reaches a member access before its receiver. A bare identifier whose id is one segment under `globalThis` (`/^globalThis\.[^.]+$/`) and that is such a receiver gets `#count\tqualifier-read\t<file>\t<line>` (one per id and line) in place of its `read` site.
  - Header comment: the two categories and the new exit 1.
- `corpus.yaml`: verdaccio's `exclude` gains `"packages/ui-components/"` and `"packages/plugins/ui-theme/"`. `corpus.py` matches a trailing-`/` entry as a path prefix.
- `docs/plans/js-map/evidence/feasibility-js.py` (C99 (2)(e) only): the existing per-corpus `oracle counts` line also prints `lib-reference N, qualifier-read N`. No denominator reads them.
- `tests/tools/test_jsmap.py`: class `Slice7Oracle` with T74, T74b, T75, T76; helper `surface_ids`.
- `tests/javascript/oracle/`: new fixtures `libref/` (T74), `libpath/` and `libname/` (T74b), `newid/` (T75), `qualifiers/` (T76).
  - `libref/`, `newid/` and `qualifiers/` each carry a fixture `surface.txt`. `qualifiers/surface.txt` copies its ten rows from `coverage/javascript-api-surface.txt`.
  - `basic/expected.tsv` changed as C99 (2)(d) allows: `-globalThis.process	read	src/a.ts	10` and `+#count	qualifier-read	src/a.ts	10`. a.ts line 10 is `process.on('SIGINT', …)`, and `globalThis.NodeJS.Process.on` is a row of the basic surface.
- `tests/tools/test_feasibility_javascript.py`: T15d's and T50's literals, worked out again by hand from the fixture text.
  - a.js line 4 `return JSON.parse(p);`: `JSON` only qualifies `globalThis.JSON.parse`, a surface id. So `globalThis.JSON read 4` is no longer a site, and each corpus gets one `qualifier-read`.
  - feasibility-good: 3 sites, 3/3 admitted. Without built-ins it stays 2/2. Framework share 0/3.
  - feasibility-mixed: 10 sites, 8 admitted, 80.00%. Without built-ins it stays 7/9, since the JSON read was a built-in. Framework share 1/10, 10.00%. `form builtin` 1/1. Still STOP.
  - T50 also checks that each corpus's `oracle counts` line ends `, lib-reference 0, qualifier-read 1`.

Site changes against slice 6's TSVs (`comm` of the site lines):
- pm2: 4,875 → 3,640 sites. 1,237 removed:
  - 1,236 one-segment `globalThis.<X> read` lines, equal to its 1,236 `qualifier-read` lines;
  - `events.EventEmitter new` at `lib/tools/multimeter/charm/index.js:67`, now `stream.Stream new` (`new Stream`, with `Stream = require('stream').Stream`; Stream declares no constructor, so the signature was EventEmitter's).

  2 added: that `stream.Stream new` line, and `globalThis.FormData new` at `lib/API/Modules/TAR.js:337` (`new FormData()`).
  - FormData's signature is in undici-types, which is not pinned, so slice 6 gave no site.
  - The id now comes from @types/node's global `var FormData`, a pinned declaration and a surface row. Membership is decided on it (C99 (2)(c)).
- verdaccio, 684 files: 3,686 → 2,869 sites, 482 → 389 ids, 0 outside the surface.
  - The 6 `stream.Transform new` lines became `stream.PassThrough new`, `proxy.ts:532` among them.
  - The DOM ids are gone (`globalThis.Console.error` → `globalThis.console.error`, `globalThis.URL` → `url.URL`, `globalThis.Blob` → `buffer.Blob`).
  - `globalThis.Error new` is new at `packages/ui-components/src/store/api.ts:86` and twice in `api.test.ts`: `new CustomError(…)` of a corpus subclass of Error with its own constructor.
  - Every other added `new` line pairs with a removed one on the same file and line (the DOM ids, `stream.Transform` → `stream.PassThrough`), except four `new` of a class declared in a dependency, whose own constructor slice 6 did not resolve to a pinned declaration (corrected after code review; `#framework` since the rework below):
    - `https.Agent new` at `packages/proxy/src/agent.ts:37` and `packages/plugins/audit/src/audit.ts:55`: `new HttpsProxyAgent(…)`, hpagent's `declare class HttpsProxyAgent extends https.Agent`;
    - `http.Agent new` at `packages/proxy/src/agent.ts:38`: `new HttpProxyAgent(options)`, hpagent's `declare class HttpProxyAgent extends http.Agent`;
    - `events.EventEmitter new` at `packages/logger/src/prettify.ts:25`: `new SonicBoom(opts)`, sonic-boom's `export class SonicBoom extends EventEmitter`.
  - So the comm's added `new` lines that have no removed twin are seven: the three `globalThis.Error` and these four. All four lie in the 278-file scope.

### Checks run

- `JS_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_jsmap tests.tools.test_feasibility_javascript`: exit 0, `Ran 64 tests`, `OK`. No `test_JS_T` line is skipped, FAIL or ERROR. T74, T74b, T75, T76, T15d and T50 are `ok`.
- `node --check tools/oracle/javascript/jsmap.js` after each change. There is no typechecker for this JavaScript, and `.venv/bin/python -m py_compile` for the feasibility script.
- Slice 1 block (2): the oracle on `basic/` exits 0, the `diff` with `expected.tsv` prints nothing, and the four named sites grep gives 4.
- Slice 3 block (2) on pm2 and verdaccio, with the committed scope:
  - `fetch-corpus.sh` exit 0, `corpus.py files` exit 0 (83 and 278 files), oracle exit 0;
  - per corpus, `error-file` 0, `refused-read` 0, `#node`/`#typings` 2;
  - verdaccio `#framework` 117, `#unresolved @verdaccio/` 0.
- Slice 7 block (3):
  - the scoped list holds 0 files under the two packages;
  - the 684-file list: `corpus.py` exit 0, 684 lines, oracle exit 0, ids outside the surface 0, Node sites in the two packages 90;
  - `corpus.yaml` diff lines 2;
  - `basic/expected.tsv`: the disallowed-line grep gives 0, and the one-for-one `comm` gives 0.
- Not run, as instructed: `make check`, `make js-test`, the regress snapshot and the full feasibility measurement. The main agent runs the witness.
- SMTC was not used. The sf-smtc-doctor verdict of 2026-10-09 says its daemon is unhealthy in this repository (`smtc search symbol` kills it). The daemon was not started or restarted. All structure was read natively, and every claim rests on executed tests and oracle runs, which is weaker evidence than SMTC's slices.

### Rework after code review (FIX FIRST)

One red-green cycle; the `tdd:` line is in [tdd-slice-7.md](tdd-slice-7.md).

1. **A dependency's class constructed gave an untagged site (code review at a4337f8, MAJOR).** (c)'s walk in `constructed` also reaches classes declared under `--deps`, and `emit` got no receiver for a bare `new X(…)`, so `viaDeps` could not tag it. A dependency's `export declare class Command extends EventEmitter` with `new Command('x')` gave `events.EventEmitter new` with no `#framework` line (slice 6 gave no site at all).
   - Decision (main agent, under C38/C42/C97): such a `new` keeps the Node id and is a framework site. A corpus subclass (declared in a root file) stays untagged.
   - Fix: for a `new` that `constructed` names, `emit` gets the receiver's type when `viaDeps` tags it (`new dep.X()` keeps its old tag), else the type constructed (`checker.getTypeAtLocation` of the `new` expression). `viaDeps` walks that type's base chain to the first Node type, as it does for a receiver, so a corpus subclass of a Node class and a Node class itself stay untagged.
   - Test: T75's fixture `newid/` gains `deps/node_modules/cmddep/index.d.ts` (`export declare class Command extends EventEmitter`, from `node:events`), `src/d.ts` line 2 `new Command('x')`, and an `events.EventEmitter` row in its surface. T75 expects `events.EventEmitter new src/d.ts 2` and exactly one `#framework` line, `events.EventEmitter src/d.ts 2`. The corpus subclasses at `n.ts` lines 4 and 6 get none.
   - Slice 3 block (2), verdaccio only (278 files): `fetch-corpus.sh` exit 0, `corpus.py files` exit 0 (278), oracle exit 0, `error-file` 0, `refused-read` 0, `#node`/`#typings` 2, `#unresolved @verdaccio/` 0. `#framework` 117 → 121. `diff` against the a4337f8 run adds exactly these four lines and changes nothing else (no site line moves):

     ```
     #framework	events.EventEmitter	packages/logger/src/prettify.ts	25
     #framework	http.Agent	packages/proxy/src/agent.ts	38
     #framework	https.Agent	packages/plugins/audit/src/audit.ts	55
     #framework	https.Agent	packages/proxy/src/agent.ts	37
     ```

     Each has its site line beside it (`events.EventEmitter new …prettify.ts 25`, and so on). The four corpus lines and the three dependency declarations were read (Site changes, above).

Checks run for the rework: the T75 single-test command (red, then green); `node --check tools/oracle/javascript/jsmap.js`; `JS_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_jsmap tests.tools.test_feasibility_javascript` (`Ran 64 tests`, `OK`, T75 `ok`); the verdaccio oracle run above. pm2 was not rerun, as instructed. Not run: `make check`, `make js-test`, regress, the feasibility measurement.

### Deviations from 03's contract

C99 (2) already amends 03's oracle Returns (the two categories and the exit 1) and narrows C24/C57. Beyond that:
1. `qualifier-read` is counted once per (id, file, line), one count for each `read` line it replaces. Two different bare globals qualifying on one line give two identical `#count` lines. That keeps the basic-fixture rule "one for one, same file and line" true on any file.
2. A qualifier is the receiver of a property access `X.m`, or of a string-literal element access `X['m']`, whether the access is called, constructed or read. C36 (2) already treats `process['env']` as `process.env`. "Resolves to a surface id" means the member's oracle id is a row of the `--surface` given to the run. So under a fixture surface a qualifier can keep its read where the committed surface would drop it (the basic fixture's surface has no `globalThis.Buffer.from`).
3. A `#count lib-reference` is printed for any program file outside the tool root, dependency files included. The file is named by the existing `display` rule (the LIST line, else relative to `--root`, else `<deps>/…`), as `declare-module` is. In T74 the fixture's `deps/` lies under its root, so the dependency is `deps/node_modules/domdep/index.d.ts`.
4. The lib-set check names the extra and absent lib files on stderr by basename.
5. (c) also applies when the corpus subclass declares its own constructor (`newid` line 6, verdaccio `api.ts:86`). There the signature's declaration is the corpus constructor, so slice 6 emitted no site. It also applies to a pinned global value whose signature lies outside the pinned set (pm2 `new FormData()`). Both follow "membership is decided on the declaration the id comes from". Both add sites that slice 6 did not have.
6. `feasibility-js.py` prints the two counts on its existing `oracle counts` line. No new line, and no denominator change.

### Limits

1. `super()` in a subclass of a Node class still takes the declaring class's id as a `call` (newid line 5: `stream.Transform call`). (c) covers `new` sites only.
2. The qualifier rule depends on the member's id being in the surface. A qualifier of a member the oracle names outside the surface, or counts `not-in-surface`, keeps its `read` (by design, C101 and T76's `JSON.notAMember`).
3. Dropping a directive means emptying the parsed `SourceFile.libReferenceDirectives`. TypeScript 6.0.3's `processLibReferenceDirectives` reads only that field. A later TypeScript that read directives elsewhere would be caught by the post-build closure check (exit 1), not silently.
4. `libClosure` follows `ts.libMap`. A lib name that TypeScript's own lib files reference but `libMap` lacks exits 1. That does not occur at 6.0.3: the basic fixture and both corpora run.
5. On the corpora, the drop is exercised only on verdaccio's 684-file list (one directive). The committed 278-file scope reaches none, and neither does pm2. The fixture T74 covers a root file and a dependency.
6. The scope cut removes 90 Node sites, 58 of them in build and test tooling (above), from what slice 9 will measure on verdaccio.
7. The `lib-reference` "before" values are 0 because the category did not exist. They are not a count of the directives honoured at 1d6ebbf.
8. T74b's "corpus `lib.esnext.d.ts`" subtest already passed at HEAD, because membership was already by real path. Its red is from the `libpath` subtest only (tdd-slice-7.md).

## Reviews and the main agent's witness

- code-review: round 1 FIX FIRST (MAJOR: a constructed dependency class got an untagged Node `new` site; fixed in d0ffa06); round 2 SHIP.
- security: CLEAR (no findings; one pre-existing speculative limit: global declarations in a dependency or corpus script `.d.ts` could merge into pinned globals and drop a site uncounted, TJS2/C24 territory).
- Witness (1), `make js-test` at a13f43f (09:38–09:46): exit=0; both runs OK (`Ran 110`, `Ran 106`); 0 `test_JS_T` lines skipped, FAIL or ERROR; T49, T74, T74b, T75, T76, T15d, T50 and slices 1 and 3's rows ok. An earlier run at d0ffa06 failed T50 because the code reviewer ran the same module at the same time: `tearDownModule` removes the shared `scan-results/test-feasibility-javascript/` directory (a limit for concurrent runs); the next run failed only T49, fixed by C103.
- Witness (2) and (3), at d0ffa06 (00:28–00:29; a13f43f changes only a test literal): slice 1 block (2) exit 0, diff empty, 4; slice 3 block (2) pm2 and verdaccio exit 0, error-file 0, refused-read 0, node+typings 2; verdaccio `#framework` 121, `#unresolved @verdaccio/` 0; block (3): file list exit 0, 0 files under the two packages, 278 files; 684-file list exit 0, 684; oracle exit 0; 0 ids outside the surface; 90 Node sites inside the two packages; 8 count lines; `corpus.yaml` 2 diff lines; `expected.tsv` checks 0 and 0.

- user: slice 7 accepted on 2026-10-11 ("continue" at the slice 7 presentation), with deviations 1-6 and Limits 1-8 as recorded here, including the 90 Node sites the scope cut removes.
