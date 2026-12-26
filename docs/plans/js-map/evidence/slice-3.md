# Slice 3: the corpora, their dependency locks, and the deps-backed oracle

## Engineering

### What was built

- `corpus.yaml` pins the two corpora of C7:
  - `pm2`: `https://github.com/Unitech/pm2` at `cd6b1b4c592117212d7349d6932288613f336c15` (v7.0.4), `paths: [lib/, bin/, index.js]`;
  - `verdaccio`: `https://github.com/verdaccio/verdaccio` at `8e9efd1a907706d6e67416f102cd33f54b6d6fb0`, `paths: [packages/]`, `exclude: ["*/test/*", "*/tests/*", "*/e2e/*", "*-test*/*"]`.
- `tools/corpus.py`: the `javascript` lang (C45). `EXT` maps each lang to a tuple of extensions; `javascript` has `.js .mjs .cjs .jsx .ts .mts .cts .tsx`, and `.d.ts`, `.d.mts`, `.d.cts` are never sources. Messages print the tuple joined with `/`. `extension()` keeps its one-language rule.
- `tools/jsdeps.py` (new, C22, C26, C51, C53, C58, C65, C71), the only installer of corpus packages:
  - `check-lock LOCK`: one line `<name>\t<version>\t<url>\t<sha512 integrity>`; the URL must equal the one derived from name and version; names once (case-insensitively); `@types/node`, `typescript` and the tool package's names refused; a final newline; exit 2 naming the first bad line by its number only.
  - `fetch LOCK DIR`: https only, any status but 200 refused (every redirect), Content-Length framing only, a 64 MiB body cap, the sha512 checked. Each tarball is extracted into a staging tree beside DIR: exactly one top-level directory stripped whatever its name, no absolute path, no `..`, no link, device or fifo, no `.bin` component, no member name with a Cc/Cf/Cs/Zl/Zp character (tab, newline, bidi, a name that is not UTF-8), 32 MiB per file, 256 MiB per package, 100,000 members; files written `0644` with `O_EXCL|O_NOFOLLOW`; the package's `package.json` name and version must equal its lock line. DIR is replaced by the staging tree only when every line succeeded, with `DIR/.manifest` (one `<path>\t<sha256>` line per file). A DIR that already verifies is kept with no download.
  - `verify LOCK DIR`: DIR holds exactly `.manifest` and `node_modules`; every entry under `node_modules` is a regular file with no exec bit and its manifest hash, or a directory holding one; no manifest file missing; the packages are exactly the lock's names, each `package.json` naming its line.
  - `digest DIR`: one SHA-256 over paths, the whole lstat mode and contents.
- `tools/oracle/javascript/deps/make-lock.py` (new, C22, C39, C50, C51, C93):
  - `npm PACKAGE_LOCK --scope KEY...` and `pnpm PNPM_LOCK --scope GLOB...` print the lock on stdout, sorted by name, and on stderr each dropped `@types/node`/`typescript` line, each dropped duplicate version and each workspace package left out. The closure, the refusals and the version choice are in the module docstring.
  - `npm-resolve PACKAGE_JSON OUTDIR [--node-bin DIR]` writes the reduced `package.json` and runs the pinned npm in OUTDIR (C50).
- The locks: `tools/oracle/javascript/deps/pm2.lock` (75 lines) and `verdaccio.lock` (461 lines). How they were made is below; the review is the main agent's (C89).
- `tools/oracle/javascript/paths/verdaccio.json` (new, C93): 37 workspace package names, each mapped to its source entry file.
- `tools/oracle/javascript/jsmap.js`, oracle mode:
  - `--paths FILE` (C23, C93): a bare specifier equal to a key resolves to that file, before the deps. Each value must be a relative path to a source file whose real path lies under `--root`, else exit 1.
  - `#unresolved\t<specifier>\t<file>\t<line>` (C93): one line per bare specifier of a root file that neither `--paths` nor `<deps>/node_modules` resolves. The specifier is escaped (`\uXXXX` for any Cc/Cf/Cs/Zl/Zp character).
  - `#framework\t<id>\t<file>\t<line>` (C38, C42): beside each site whose receiver's type, its union or intersection members, or its base types up to the first Node type, include a type declared under `--deps`.
  - The `--deps` resolver itself (C49: bare specifiers against `<deps>/node_modules` only, `node:` and `@types/node` against the tool root) was already in slice 1; T53 and T56 now test it on a dependency tree.
- `Makefile`: `JS_DEPS := .js-deps`, `JS_LOCKS := tools/oracle/javascript/deps`, `make js-deps` (check-lock, fetch, verify per corpus); `JS_TEST_MODULES` += `test_jsdeps`. `.gitignore`: `.js-deps/`.
- Tests:
  - `tests/tools/test_jsdeps.py` (new): T30, T31, T32, T33, T34, T35, T54, T55, T57 (tar member names), T60a, T72. Fetch runs against a local TLS server with a test CA as the registry; npm-resolve against a recording stand-in for node.
  - `tests/tools/test_jsmap.py`: class `DepsOracle`, T10, T12, T53, T56, T64, T73a; T53, T56 and T73a build their corpus, deps and paths file in temporary directories.
  - `tests/tools/test_corpus.py`: T45, T49.

### How the locks were made (C89 input)

pm2, from the corpus's `package.json`, in a scratch directory outside `corpus/` (npm's output is `pm2-npm-resolve.txt`):
```text
$ .venv/bin/python tools/oracle/javascript/deps/make-lock.py npm-resolve corpus/pm2/package.json <scratch>/pm2-resolve
up to date in 3s                                   (exit 0)
$ .venv/bin/python tools/oracle/javascript/deps/make-lock.py npm <scratch>/pm2-resolve/package-lock.json --scope . > tools/oracle/javascript/deps/pm2.lock
workspace: . (left out, its dependencies followed, C93)
dropped duplicate: async	2.6.4 (kept 3.2.6)
dropped duplicate: debug	4.3.7 (kept 4.4.3)
```
The reduced `package.json` holds pm2's name, version and its 22 `dependencies`, every one an exact version; pm2 has no `optionalDependencies`. Its `devDependencies`, `scripts` and `overrides` were dropped. npm's `package-lock.json` has 77 packages: the 75 lock lines and the 2 dropped duplicates. No `@types/node` or `typescript` line was dropped.

verdaccio, from the corpus's `pnpm-lock.yaml`, read by the converter only:
```text
$ .venv/bin/python tools/oracle/javascript/deps/make-lock.py pnpm corpus/verdaccio/pnpm-lock.yaml --scope 'packages/*' > tools/oracle/javascript/deps/verdaccio.lock
dropped: @types/node	24.13.3 (the oracle's pinned copy, C39)
dropped: typescript	7.0.2 (the oracle's pinned copy, C39)
dropped duplicate: @noble/hashes	1.8.0 (kept 2.2.0)
dropped duplicate: @types/unist	2.0.11 (kept 3.0.2)
dropped duplicate: clsx	1.2.1 (kept 2.1.1)
dropped duplicate: debug	2.6.9 (kept 4.4.3)
dropped duplicate: has-flag	3.0.0 (kept 4.0.0)
dropped duplicate: is-arrayish	0.2.1 (kept 0.3.2)
dropped duplicate: lowercase-keys	3.0.0 (kept 4.0.1)
dropped duplicate: mime-db	1.52.0 (kept 1.54.0)
dropped duplicate: mime-types	2.1.35 (kept 3.0.2)
dropped duplicate: ms	2.0.0 (kept 2.1.3)
dropped duplicate: negotiator	1.0.0 (kept 0.6.4)
dropped duplicate: react-is	16.13.1 (kept 19.2.4)
dropped duplicate: safe-buffer	5.1.2 (kept 5.2.1)
dropped duplicate: source-map	0.5.7 (kept 0.6.1)
dropped duplicate: supports-color	5.5.0 (kept 7.2.0)
dropped duplicate: type-fest	2.19.0 (kept 5.8.0)
workspace: <37 lines, one per importer under packages/> (left out, its dependencies followed, C93)
```
verdaccio's lock holds 38 `@types/*` lines. 23 are direct dependencies of the root importer (its `devDependencies`): the root is above every workspace package, so its `@types/*` are the ones the packages' TypeScript resolves (deviation 4). 4 are direct dependencies of a package under `packages/`, and 14 are dependencies of other closure packages (`@types/unist`, `@types/hast`, `@types/react-router`, …). The lock has no git, tarball or directory resolution and no `npm:` alias in the closure; every `link:` stays inside the workspace.

### Witness

(1) The dependencies:
```text
$ make js-deps; echo "exit=$?"
pm2: 75 packages in .js-deps/pm2
verdaccio: 461 packages in .js-deps/verdaccio
exit=0
```
The first fetch of both trees took 57.6 s (`time make js-deps`). A rerun keeps both trees, which verify, and took 7.1 s. Sizes: `.js-deps/pm2` 21 MB, `.js-deps/verdaccio` 326 MB (`du -sh`).

(2) The deps-backed oracle, block (2) of "Slice 3:" as written:
```text
  pm2: verified at cd6b1b4c592117212d7349d6932288613f336c15
pm2 exit=0
0
0
2
  verdaccio: verified at 8e9efd1a907706d6e67416f102cd33f54b6d6fb0
verdaccio exit=0
0
0
2
117
0
```
A second run of each gave a byte-identical TSV (`cmp`). Wall time (`/usr/bin/time -p`): pm2 1.08 s, verdaccio 3.78 s. Blocks (1) and (2) were rerun on the final code with the same output.

(3) and (4): below, under "The JS test run" and "The regress diff".

### Per-corpus counts (C93)

From `scan-results/js-map/<c>.oracle.tsv` (`grep -c`, `cut | sort -u | wc -l`); verdaccio once without `--paths` (the same command without the flag) and once with it:

| | pm2 | verdaccio, no `--paths` | verdaccio, `--paths` |
|---|---|---|---|
| files listed (`corpus.py files`) | 83 | 684 | 684 |
| `#file` | 83 | 684 | 684 |
| site lines | 4,875 | 3,535 | 3,686 |
| distinct site ids | 327 | 477 | 482 |
| `#framework` | 0 | 93 | 117 |
| `#count semantic-file` | 52 | 484 | 350 |
| `#count error-file` | 0 | 0 | 0 |
| `#count refused-read` | 0 | 0 | 0 |
| `#count not-in-surface` | 37 | 85 | 85 |
| `#count event-generic` | 2 | 8 | 12 |
| `#count declare-global` / `declare-module` | 0 / 0 | 6 / 1 | 6 / 1 |
| `#unresolved` lines | 1 | 555 | 167 |
| of them `@verdaccio/` | 0 | 384 | 0 |
| distinct unresolved specifiers | 1 | 57 | 30 |

- pm2's one `#unresolved` is `@pm2/io` in `lib/templates/sample-apps/pm2-plus-metrics-actions/custom-metrics.js:2`, a sample app; `@pm2/io` is no dependency of pm2.
- verdaccio's 167 with `--paths` are test and build tooling (`vitest` 80, `msw` 19, `@storybook/react-vite` 18, `@testing-library/react` 9, `vite` 5, `@vitejs/plugin-react` 5, …), which no production closure reaches, and 12 `dayjs/locale/<x>` imports. dayjs is in the deps; an extensionless subpath does not resolve under NodeNext from an ES module file.
- The 117 `#framework` sites are mostly Express request and response members (`http.IncomingMessage.headers` 12, `.socket` 8, `http.ServerResponse.statusCode` 6, `.setHeader` 6, …). A few lib members come through a dependency type too: `globalThis.Function.apply` 2, `globalThis.RegExp.exec` 1, `globalThis.Error.message` 1.
- pm2 has no `#framework` site: it is plain JavaScript, and its few typed dependencies hand back no Node subclass.

### The JS test run (C85)

```text
$ make js-test 2>&1 | tee /tmp/js-test.txt; echo "exit=$?"      # on the final code
Ran 75 tests in 28.713s / OK
Ran 86 tests in 342.465s / OK (skipped=1)
exit=0
$ grep -cE '^(OK|OK \(skipped=[0-9]+\))$' /tmp/js-test.txt
2
$ grep -cE '^test_JS_T[0-9]+[a-z]?_.* \.\.\. (skipped|FAIL|ERROR)' /tmp/js-test.txt
0
$ grep -E '^test_JS_T[0-9]+[a-z]?_.* \.\.\. ok$' /tmp/js-test.txt | grep -oE '^test_JS_T[0-9]+[a-z]?_' | sort -u
test_JS_T1_ test_JS_T10_ test_JS_T11a_ test_JS_T12_ test_JS_T13_ test_JS_T14a_ test_JS_T15a_ test_JS_T15b_ test_JS_T19_ test_JS_T2_ test_JS_T20_ test_JS_T3_ test_JS_T30_ test_JS_T31_ test_JS_T32_ test_JS_T33_ test_JS_T34_ test_JS_T35_ test_JS_T4_ test_JS_T45_ test_JS_T47_ test_JS_T49_ test_JS_T5_ test_JS_T52_ test_JS_T53_ test_JS_T54_ test_JS_T55_ test_JS_T56_ test_JS_T57_ test_JS_T59_ test_JS_T6_ test_JS_T60a_ test_JS_T62_ test_JS_T63a_ test_JS_T64_ test_JS_T65a_ test_JS_T66_ test_JS_T69a_ test_JS_T7_ test_JS_T70a_ test_JS_T71_ test_JS_T72_ test_JS_T73a_ test_JS_T8_ test_JS_T9_
```
Every slice 3 row is `ok`: T10, T12, T30–T35, T45, T49, T53–T57, T60a, T64, T72, T73a. The one skip is slice 1's APFS platform skip in `test_corpus`, which C85 allows.

### The regress diff (C84)

Run from 11:40:18 to 12:03:52 (23:34), after the last edit to `Makefile`, `tools/corpus.py` and `corpus.yaml`. Later edits touched only `tools/jsdeps.py`, `jsmap.js`, tests and docs, none on a Go, Python or Java path. `uptime` at the end read load averages of 7.96, 15.08 and 15.26.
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
So `corpus.py`'s extension tuple and the two new corpora change no Go, Python or Java record, recall line, floor line or compose output.

### Deviations from the approved design

1. **Lock names may hold upper-case letters.** 03's name pattern is lower-case only. verdaccio's `packages/proxy` depends directly on `JSONStream`, a name from before npm's 2017 lower-case rule. The registry serves it at `…/JSONStream/-/JSONStream-1.3.5.tgz`. The unscoped part of a name now matches `[A-Za-z0-9][A-Za-z0-9._-]*` (scopes stay lower-case). Names are compared case-insensitively, so two lines can never share one directory on a case-insensitive file system. T30 accepts `JSONStream` and refuses a case-only duplicate and an upper-case scope.
2. **Files outside the slice's list.**
   - `tests/javascript/oracle/basic/expected.tsv` gains its four `#framework` lines. The basic fixture is T10's: `fakeexp` in its deps carries `/// <reference types="node" />`. T7 compares the oracle byte for byte with this file, and slice 1's witness (2) diffs it. The four lines were listed in T12's test before the code produced them.
   - Slice 1's `test_JS_T11a_jail_probes_counted_nothing_outside_read` now expects `#unresolved\tevilpkg\tsrc/a.js\t5`. That package sits only in a `node_modules` above the root, so it is unresolved. The test's "no outside word on stdout" check skips that one line: the specifier is a.js's own text.
   - slice 1's T57 C53 check now also covers `#framework` and `#unresolved` lines.
3. **`make-lock.py npm-resolve` has `--node-bin DIR`.** It defaults to the Makefile's `NODE_BIN`. It is the seam T54's spawn recorder needs. Before `npm install`, npm-resolve checks `node --version` (v26.7.0) and `npm --version` (the Makefile's `NPM_VERSION`) by absolute path under the same allowlist, as `make js-tool` does. It also passes `--no-update-notifier`, as `js-tool` does.
4. **`--scope` and the `@types/*` rule.** 03 has `--scope PKG...`. In `npm` mode a scope is a package-lock key (`.` the root); in `pnpm` mode it is an fnmatch glob over the importer keys (`'packages/*'`), and each glob must match an importer.
   - "The `@types/*` they need" is read as the `@types/*` direct dependencies, of any kind, of each scoped package and of each workspace package above it.
   - The root `.` is above every package, and Node's resolution from `packages/x/` reaches the root's `node_modules`. verdaccio keeps its `@types/express`, `@types/node`, … there as root `devDependencies`.
   - A package's other `devDependencies` (vitest, msw, storybook) stay out.
   - Peers present in a package-lock are followed as optional dependencies.
5. **`pnpm-lock.yaml` is two YAML documents.** pnpm 11+ writes its own `packageManagerDependencies` lock first. make-lock reads `yaml.safe_load_all`, not `safe_load`, and keeps the one document whose importers are not only `configDependencies`/`packageManagerDependencies`. Any other count is refused. A YAML tag is still refused (T34).
6. **The paths file.**
   - It maps all 37 workspace packages under `packages/`, not only the 29 `@verdaccio/*` ones. Of the 8 other names, three are imported in scope (`verdaccio`, `verdaccio-htpasswd`, `verdaccio-audit`: 4 `#unresolved` lines without the file).
   - Each name maps to its source entry file, not a directory:
     - `<package>/src/index.ts` (or `.tsx`), the source of the `build/index.js` its `main` names (`rootDir: ./src`);
     - otherwise `main` itself, when it is a source file in the checkout: `@verdaccio/types` → `src/types.ts`, and the three fake plugins → `index.js`.
   - `build/` is absent from the checkout, and `@verdaccio/types` has no index.
   - Only exact names are mapped; no subpath import of a workspace package occurs in scope.
   - It was built by reading each importer's `package.json`, with this rule.
7. **`#unresolved` and `#framework` print for root files only** (as C53 says for sites). A dependency's own unresolved imports are not printed, nor are an error file's (C64: it prints its `error-file` count alone).
   - `#framework` follows the receiver's declared type: union and intersection members, then base types, stopping at the first pinned (Node or lib) type.
   - A corpus type that wraps a framework type counts, for example `interface $RequestExtend extends Request`.
   - A corpus class that extends a Node class directly does not count, so pm2's `EventEmitter` subclasses are not framework sites.
   - Lib members reached through a dependency type count too (`globalThis.Error.message` on an `http-errors` error).
8. **`jsdeps.py` details 03 leaves open.**
   - `fetch` replaces the whole DIR at once: a staging tree, then two renames.
   - A tarball that gives one path twice is kept once when the bytes are equal, else refused. agent-base 7.1.4 holds `package/./dist/index.js` beside `package/dist/index.js`.
   - The member cap is 100,000: `@mui/icons-material` 7.3.11 has 43,103 members, 19 MB.
   - A `.bin` path component is refused.
   - `digest` is jsdeps' own, not `javadeps.digest`: that one hashes the file type only and missed a `chmod +x` (T33's red).
9. **verdaccio's `tests/` directories are excluded** with `test/`. 03 names "test, e2e and `*-test*` directories". verdaccio uses both spellings (`packages/plugins/htpasswd/tests/`, `packages/core/url/tests/`). The four globs leave 684 of the 955 source files under `packages/`.
10. **T35 is structural.** Checked:
    - every Makefile recipe line that runs npm, pnpm, yarn, corepack or npx is in `js-tool`, and it holds `npm ci --ignore-scripts`;
    - `js-deps` runs `tools/jsdeps.py check-lock`, `fetch` and `verify`;
    - under `tools/`, the words npm, pnpm, yarn, corepack and npx occur only in `make-lock.py`;
    - in `make-lock.py`, process-starting calls lie only in `npm_resolve`, which names none of pnpm, yarn, corepack or npx;
    - `jsmap.js` mentions no `child_process`.

    One `jsdeps.py` comment was reworded ("the registry's 2017 rule") to keep the word check exact.
11. **TDD order.**
    - T53, T56 and T72 were green when written: slice 1's resolver and C52 counts, and T34's workspace following, already held. Each red was taken against a mutant that undoes the behaviour; `tdd-slice-3.md` says so per line.
    - T55's `check-lock` subtests and T60a's 302, cap and exec-bit subtests were green from T30–T32's code. Their reds came from the remaining subtests.
12. **Where T53's decoys live.** The test builds `<tmp>/node_modules/sibling`, a stand-in for a repository's `node_modules`, and `<tmp>/corpus/node_modules/sibling` in the corpus's parent. It never writes a `node_modules` into the repository root.

### Checks run

- After each cycle, the single test file named on its `tdd:` line.
- `node --check` and the pinned `tsc --noEmit --allowJs --checkJs --types node --strict false` on `jsmap.js`: exit 0. Slice 2's deviation 16 says why strict is off.
- `py_compile` on `jsdeps.py`, `make-lock.py` and `corpus.py`. There is no Python typechecker (slice prerequisites).
- `make js-deps` twice; witness block (2); the oracle twice per corpus, byte-identical.
- `make js-test` (above) and the regress snapshot (above).
- The full unit suite once at the end, on the final code: `make unit` ran 406 tests, `OK (skipped=113)`, in 37:24. The skips are the JS_REQUIRED, ORACLE_REQUIRED and JAVA_REQUIRED tests that `make unit` does not require.

### Rework after code review (FIX FIRST) and security review (FIX)

One red-green cycle per finding; the `tdd:` lines are at the end of `tdd-slice-3.md`.

1. **`fetch` kept a tree whose lock differed only in an integrity** (code review, MAJOR). `fetch` returned 0 on any DIR that `verify` accepted, and `verify` never read the lock's sha512.
   - Fix: `_write_manifest` now also writes one `lock\t<name>\t<version>\t<integrity>` line per lock line fetched. `verify` refuses when those lines differ from LOCK's (`…/.manifest: the lock lines fetched (name, version, integrity) differ from the lock's`), so `fetch` refetches, into a staging tree and with the atomic swap as before. The URL is still not recorded, so a lock with the real registry's URLs verifies a tree fetched from the test registry (T33's existing check).
   - Test: T33 subtests "a lock differing only in integrity no longer verifies, and fetch refetches" (ms 2.1.3 served with other bytes: verify exits 1, fetch exits 0 with the new bytes, the new lock verifies and the old one no longer does) and "a lock differing only in a wrong sha512: verify refuses, fetch refetches and fails" (exit 1 naming the sha512, the tree's digest unchanged).
   - Effect on existing trees: a `.js-deps/<corpus>/.manifest` written before this fix has no `lock` lines. It no longer verifies, and the next `make js-deps` refetches it. Not run here.
2. **`--paths` values checked with `ts.extensionFromPath`** (code review, MINOR). A `README.md` value threw TypeScript's `Debug Failure … has unknown extension` as `jsmap: internal error`, and a `.json` value was accepted.
   - Fix: `readPaths` tests the real path's suffix against `tools/corpus.py`'s javascript extensions (`.js .mjs .cjs .jsx .ts .mts .cts .tsx`, C45) and refuses `.d.ts .d.mts .d.cts`, with `--paths: <name>: not a source file`, exit 1. It no longer takes `ts`. The committed `paths/verdaccio.json` passes: its 37 values are all source files.
   - Test: T73a subtests "a paths value that is not a source file (C45)": a `.md` file, a `.json` file and a declaration file, each exit 1, no stdout, stderr `^jsmap: --paths: @ws/pkg: not a source file`.
3. **`fetch`'s final swap let an OSError escape** (code review, MINOR). An OSError from `_write_manifest`, `mkdtemp` or a rename escaped as a traceback, and a failed second rename left the old tree moved aside.
   - Fix: the swap is `_swap`. It catches OSError, prints `error: <lock>: could not replace <DIR> with the fetched tree: …`, puts the moved-aside old tree back at DIR when DIR is absent, removes the empty aside directory and returns 1. The staging tree is removed as before. A failure to remove the old copy after a successful swap is a warning, exit 0.
   - Test: T31 subtest "a swap that fails (a read-only DIR cannot be moved aside)". A read-only DIR cannot be renamed into another parent (measured on APFS: `os.rename` gives EACCES across parents, and succeeds within one), so the first rename fails. fetch exits 1 with the message and no traceback, and the tree under the test directory is exactly as before, with no `.deps.fetch-*` or `.deps.old-*` left.
   - Limit: the second rename's failure (the old tree already moved aside) cannot be injected through the public interface without a race. Its restore path has no red; `tdd-slice-3.md` says so.
4. **`npm-resolve` let npm follow git, URL, file and directory dependencies below the top level** (security review, MINOR).
   - Fix: `NPM_FLAGS` gains `--allow-git=none --allow-remote=none --allow-file=none --allow-directory=none`. npm 11.19.0 defines all four (`@npmcli/config` `definitions.js`, type `all | none | root`).
   - Test: T54's argv assertion lists the four flags.
   - Rerun: `make-lock.py npm-resolve corpus/pm2/package.json <scratch>/pm2-resolve` at 2026-10-09T10:58:09Z, pm2 at cd6b1b4, then `make-lock.py npm … --scope .`. The produced lock is byte-identical to the committed `tools/oracle/javascript/deps/pm2.lock` (`cmp` exit 0, sha256 `f3f50df6…5e77` both). The run is appended to `pm2-npm-resolve.txt`.

Checks run for the rework: the single test file after each cycle; `node --check` and the pinned `tsc --noEmit --allowJs --checkJs --types node --strict false` on `jsmap.js` (exit 0); `py_compile` on `jsdeps.py` and `make-lock.py`; at the end, `JS_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_jsdeps tests.tools.test_jsmap`: 60 tests, OK. `make js-deps`, `make check` and `make regress*` were not run.

## Lock review (C89)

The main agent's review, 2026-10-09. One row per lock line: 75 for pm2, 461 for verdaccio. "Why in the closure" is derived from the fetched trees, not typed by hand: `/tmp/lockreview.py` reads each package's `package.json` under `.js-deps/<c>/node_modules` (and asserts its name and version equal the lock line), then lists the corpus `package.json` files that name it directly (pm2's root; verdaccio's workspace packages, `devDependencies` included) and the lock packages that require it (`dependencies`, `optionalDependencies`, `peerDependencies`). Every row has a reason; the one row the script found no parent for (pm2's `lodash`) was traced by hand.

Dropped lines: `@types/node`/`typescript` 0 for pm2, 2 for verdaccio (`@types/node` 24.13.3 and `typescript` 7.0.2, the oracle's pinned copies, C39). Dropped duplicate versions: 2 for pm2, 16 for verdaccio (listed above).

Findings of the review:
- Nothing in either lock is outside its corpus's declared dependency closure, and no lock line names a git, file, link or workspace source: every URL is the registry URL derived from name and version (`check-lock`).
- Duplicate versions are flattened to one directory per name. A package that asked for the dropped version sees the kept one's typings. pm2's `@pm2/js-api` asks for `async ^2.6.3` and gets 3.2.6; `lodash` stays in the lock only because `async` 2.6.4 required it. This can change a type the oracle infers through such a package (a framework-typed site, C38); it cannot add a Node id the code does not reach. Recorded as a limit, not fixed.

| corpus | package | version | why in the closure |
|---|---|---|---|
| pm2 | `@pm2/blessed` | 0.1.81 | direct: `pm2` dependencies |
| pm2 | `@pm2/js-api` | 0.8.1 | direct: `pm2` dependencies |
| pm2 | `@pm2/pm2-version-check` | 1.0.4 | direct: `pm2` dependencies |
| pm2 | `@tootallnate/quickjs-emscripten` | 0.23.0 | required by `pac-proxy-agent` |
| pm2 | `agent-base` | 7.1.4 | required by `http-proxy-agent`, `https-proxy-agent`, `pac-proxy-agent` and 2 more |
| pm2 | `amp` | 0.3.1 | direct: `pm2` dependencies; required by `amp-message` |
| pm2 | `amp-message` | 0.1.2 | direct: `pm2` dependencies |
| pm2 | `ansi-styles` | 4.3.0 | required by `chalk` |
| pm2 | `ansis` | 4.0.0-node10 | direct: `pm2` dependencies |
| pm2 | `anymatch` | 3.1.3 | required by `chokidar` |
| pm2 | `argparse` | 2.0.1 | required by `js-yaml` |
| pm2 | `ast-types` | 0.13.4 | required by `degenerator` |
| pm2 | `async` | 3.2.6 | direct: `pm2` dependencies; required by `@pm2/js-api` |
| pm2 | `basic-ftp` | 5.3.1 | required by `get-uri` |
| pm2 | `binary-extensions` | 2.3.0 | required by `is-binary-path` |
| pm2 | `braces` | 3.0.3 | required by `chokidar` |
| pm2 | `chalk` | 3.0.0 | required by `cli-tableau` |
| pm2 | `chokidar` | 3.6.0 | direct: `pm2` dependencies |
| pm2 | `cli-tableau` | 2.0.1 | direct: `pm2` dependencies |
| pm2 | `color-convert` | 2.0.1 | required by `ansi-styles` |
| pm2 | `color-name` | 1.1.4 | required by `color-convert` |
| pm2 | `commander` | 2.15.1 | direct: `pm2` dependencies |
| pm2 | `croner` | 4.1.97 | direct: `pm2` dependencies |
| pm2 | `data-uri-to-buffer` | 6.0.2 | required by `get-uri` |
| pm2 | `dayjs` | 1.11.15 | direct: `pm2` dependencies |
| pm2 | `debug` | 4.4.3 | direct: `pm2` dependencies; required by `@pm2/js-api`, `@pm2/pm2-version-check`, `get-uri` and 5 more |
| pm2 | `degenerator` | 5.0.1 | required by `pac-resolver` |
| pm2 | `escodegen` | 2.1.0 | required by `degenerator` |
| pm2 | `esprima` | 4.0.1 | required by `degenerator`, `escodegen` |
| pm2 | `estraverse` | 5.3.0 | required by `escodegen` |
| pm2 | `esutils` | 2.0.3 | required by `escodegen` |
| pm2 | `eventemitter2` | 6.4.9 | direct: `pm2` dependencies; required by `@pm2/js-api` |
| pm2 | `extrareqp2` | 1.0.0 | required by `@pm2/js-api` |
| pm2 | `fast-json-patch` | 3.1.1 | direct: `pm2` dependencies |
| pm2 | `fill-range` | 7.1.1 | required by `braces` |
| pm2 | `follow-redirects` | 1.16.0 | required by `extrareqp2` |
| pm2 | `fsevents` | 2.3.3 | required by `chokidar` |
| pm2 | `get-uri` | 6.0.5 | required by `pac-proxy-agent` |
| pm2 | `glob-parent` | 5.1.2 | required by `chokidar` |
| pm2 | `has-flag` | 4.0.0 | required by `supports-color` |
| pm2 | `http-proxy-agent` | 7.0.2 | required by `pac-proxy-agent`, `proxy-agent` |
| pm2 | `https-proxy-agent` | 7.0.6 | required by `pac-proxy-agent`, `proxy-agent` |
| pm2 | `ip-address` | 10.5.0 | required by `socks` |
| pm2 | `is-binary-path` | 2.1.0 | required by `chokidar` |
| pm2 | `is-extglob` | 2.1.1 | required by `is-glob` |
| pm2 | `is-glob` | 4.0.3 | required by `chokidar`, `glob-parent` |
| pm2 | `is-number` | 7.0.0 | required by `to-regex-range` |
| pm2 | `js-yaml` | 4.3.1 | direct: `pm2` dependencies |
| pm2 | `json-stringify-safe` | 5.0.1 | required by `tx2` |
| pm2 | `lodash` | 4.18.1 | required by `async` 2.6.4 (a dropped duplicate, kept 3.2.6), which `@pm2/js-api` requires as `^2.6.3`; checked against the registry's `async@2.6.4` dependencies |
| pm2 | `lru-cache` | 7.18.3 | required by `proxy-agent` |
| pm2 | `ms` | 2.1.3 | required by `debug` |
| pm2 | `netmask` | 2.1.1 | required by `pac-resolver` |
| pm2 | `normalize-path` | 3.0.0 | required by `anymatch`, `chokidar` |
| pm2 | `pac-proxy-agent` | 7.2.0 | required by `proxy-agent` |
| pm2 | `pac-resolver` | 7.0.1 | required by `pac-proxy-agent` |
| pm2 | `picomatch` | 2.3.2 | required by `anymatch`, `readdirp` |
| pm2 | `pidusage` | 4.0.1 | direct: `pm2` dependencies |
| pm2 | `pm2-deploy` | 1.0.2 | direct: `pm2` dependencies |
| pm2 | `proxy-agent` | 6.5.0 | direct: `pm2` dependencies |
| pm2 | `proxy-from-env` | 1.1.0 | required by `proxy-agent` |
| pm2 | `readdirp` | 3.6.0 | required by `chokidar` |
| pm2 | `run-series` | 1.1.9 | required by `pm2-deploy` |
| pm2 | `safe-buffer` | 5.2.1 | required by `pidusage` |
| pm2 | `semver` | 7.7.2 | direct: `pm2` dependencies |
| pm2 | `smart-buffer` | 4.2.0 | required by `socks` |
| pm2 | `socks` | 2.8.9 | required by `socks-proxy-agent` |
| pm2 | `socks-proxy-agent` | 8.0.5 | required by `pac-proxy-agent`, `proxy-agent` |
| pm2 | `source-map` | 0.6.1 | required by `escodegen` |
| pm2 | `supports-color` | 7.2.0 | required by `chalk` |
| pm2 | `to-regex-range` | 5.0.1 | required by `fill-range` |
| pm2 | `tslib` | 2.8.1 | required by `ast-types` |
| pm2 | `tv4` | 1.3.0 | required by `pm2-deploy` |
| pm2 | `tx2` | 1.0.5 | direct: `pm2` dependencies |
| pm2 | `ws` | 8.21.0 | direct: `pm2` dependencies; required by `@pm2/js-api` |
| verdaccio | `@babel/code-frame` | 7.29.0 | required by `@babel/template`, `@babel/traverse`, `parse-json` |
| verdaccio | `@babel/generator` | 7.29.1 | required by `@babel/traverse` |
| verdaccio | `@babel/helper-globals` | 7.28.0 | required by `@babel/traverse` |
| verdaccio | `@babel/helper-module-imports` | 7.27.1 | required by `@emotion/babel-plugin` |
| verdaccio | `@babel/helper-string-parser` | 7.27.1 | required by `@babel/types` |
| verdaccio | `@babel/helper-validator-identifier` | 7.28.5 | required by `@babel/code-frame`, `@babel/types` |
| verdaccio | `@babel/parser` | 7.29.0 | required by `@babel/generator`, `@babel/template`, `@babel/traverse` |
| verdaccio | `@babel/runtime` | 7.29.7 | required by `@emotion/babel-plugin`, `@emotion/react`, `@emotion/styled` and 14 more |
| verdaccio | `@babel/template` | 7.28.6 | required by `@babel/traverse` |
| verdaccio | `@babel/traverse` | 7.29.0 | required by `@babel/helper-module-imports` |
| verdaccio | `@babel/types` | 7.29.0 | required by `@babel/generator`, `@babel/helper-module-imports`, `@babel/parser` and 2 more |
| verdaccio | `@emotion/babel-plugin` | 11.13.5 | required by `@emotion/react`, `@emotion/styled` |
| verdaccio | `@emotion/cache` | 11.14.0 | required by `@emotion/react`, `@mui/styled-engine` |
| verdaccio | `@emotion/hash` | 0.9.2 | required by `@emotion/babel-plugin`, `@emotion/serialize` |
| verdaccio | `@emotion/is-prop-valid` | 1.3.1 | required by `@emotion/styled` |
| verdaccio | `@emotion/memoize` | 0.9.0 | required by `@emotion/babel-plugin`, `@emotion/cache`, `@emotion/is-prop-valid` and 1 more |
| verdaccio | `@emotion/react` | 11.14.0 | direct: 2 workspace packages (e.g. `@verdaccio/ui-components`) dependencies/devDependencies; required by `@emotion/styled`, `@mui/material`, `@mui/styled-engine` and 1 more |
| verdaccio | `@emotion/serialize` | 1.3.3 | required by `@emotion/babel-plugin`, `@emotion/react`, `@emotion/styled` and 1 more |
| verdaccio | `@emotion/sheet` | 1.4.0 | required by `@emotion/cache`, `@mui/styled-engine` |
| verdaccio | `@emotion/styled` | 11.14.1 | direct: 2 workspace packages (e.g. `@verdaccio/ui-components`) dependencies/devDependencies; required by `@mui/material`, `@mui/styled-engine`, `@mui/system` |
| verdaccio | `@emotion/unitless` | 0.10.0 | required by `@emotion/serialize` |
| verdaccio | `@emotion/use-insertion-effect-with-fallbacks` | 1.2.0 | required by `@emotion/react`, `@emotion/styled` |
| verdaccio | `@emotion/utils` | 1.4.2 | required by `@emotion/cache`, `@emotion/react`, `@emotion/serialize` and 1 more |
| verdaccio | `@emotion/weak-memoize` | 0.4.0 | required by `@emotion/cache`, `@emotion/react` |
| verdaccio | `@hookform/resolvers` | 5.9.1 | direct: `@verdaccio/ui-components` dependencies |
| verdaccio | `@jridgewell/gen-mapping` | 0.3.13 | required by `@babel/generator` |
| verdaccio | `@jridgewell/resolve-uri` | 3.1.1 | required by `@jridgewell/trace-mapping` |
| verdaccio | `@jridgewell/sourcemap-codec` | 1.5.5 | required by `@jridgewell/gen-mapping`, `@jridgewell/trace-mapping` |
| verdaccio | `@jridgewell/trace-mapping` | 0.3.31 | required by `@babel/generator`, `@jridgewell/gen-mapping` |
| verdaccio | `@jsonjoy.com/base64` | 1.1.2 | required by `@jsonjoy.com/json-pack` |
| verdaccio | `@jsonjoy.com/json-pack` | 1.2.0 | required by `memfs` |
| verdaccio | `@jsonjoy.com/util` | 1.5.0 | required by `@jsonjoy.com/json-pack`, `memfs` |
| verdaccio | `@keyv/serialize` | 1.1.1 | required by `keyv` |
| verdaccio | `@microlink/react-json-view` | 1.31.34 | direct: `@verdaccio/ui-components` dependencies |
| verdaccio | `@mui/core-downloads-tracker` | 7.3.11 | required by `@mui/material` |
| verdaccio | `@mui/icons-material` | 7.3.11 | direct: `@verdaccio/ui-components` dependencies |
| verdaccio | `@mui/material` | 7.3.11 | direct: 2 workspace packages (e.g. `@verdaccio/ui-components`) dependencies/devDependencies; required by `@mui/icons-material` |
| verdaccio | `@mui/private-theming` | 7.3.11 | required by `@mui/system` |
| verdaccio | `@mui/styled-engine` | 7.3.10 | required by `@mui/system` |
| verdaccio | `@mui/system` | 7.3.11 | direct: `@verdaccio/ui-components` dependencies; required by `@mui/material` |
| verdaccio | `@mui/types` | 7.4.12 | required by `@mui/material`, `@mui/system`, `@mui/utils` |
| verdaccio | `@mui/utils` | 7.3.11 | required by `@mui/material`, `@mui/private-theming`, `@mui/system` |
| verdaccio | `@noble/hashes` | 2.2.0 | required by `@paralleldrive/cuid2`, `otpauth` |
| verdaccio | `@nodelib/fs.scandir` | 2.1.5 | required by `@nodelib/fs.walk` |
| verdaccio | `@nodelib/fs.stat` | 2.0.5 | required by `@nodelib/fs.scandir`, `fast-glob` |
| verdaccio | `@nodelib/fs.walk` | 1.2.8 | required by `fast-glob` |
| verdaccio | `@paralleldrive/cuid2` | 2.2.2 | required by `formidable` |
| verdaccio | `@pinojs/redact` | 0.4.0 | required by `pino` |
| verdaccio | `@popperjs/core` | 2.11.8 | required by `@mui/material` |
| verdaccio | `@remix-run/route-pattern` | 0.22.1 | required by `react-router` |
| verdaccio | `@sec-ant/readable-stream` | 0.4.1 | required by `get-stream` |
| verdaccio | `@sindresorhus/is` | 8.1.0 | required by `got` |
| verdaccio | `@standard-schema/spec` | 1.1.0 | required by `@hookform/resolvers` |
| verdaccio | `@standard-schema/utils` | 0.3.0 | required by `@hookform/resolvers` |
| verdaccio | `@types/body-parser` | 1.19.6 | direct: `verdaccio-dev` devDependencies; required by `@types/express` |
| verdaccio | `@types/connect` | 3.4.38 | direct: `verdaccio-dev` devDependencies; required by `@types/body-parser` |
| verdaccio | `@types/cookiejar` | 2.1.5 | direct: `verdaccio-dev` devDependencies; required by `@types/superagent` |
| verdaccio | `@types/cors` | 2.8.19 | direct: `@verdaccio/types` dependencies |
| verdaccio | `@types/debug` | 4.1.13 | direct: 3 workspace packages (e.g. `@verdaccio/package-filter`) devDependencies; required by `micromark` |
| verdaccio | `@types/estree` | 1.0.8 | required by `@types/estree-jsx`, `hast-util-to-jsx-runtime` |
| verdaccio | `@types/estree-jsx` | 1.0.3 | required by `mdast-util-mdx-expression`, `mdast-util-mdx-jsx`, `mdast-util-mdxjs-esm` |
| verdaccio | `@types/express` | 5.0.6 | direct: `verdaccio-dev` devDependencies |
| verdaccio | `@types/express-serve-static-core` | 5.1.3 | direct: `verdaccio-dev` devDependencies; required by `@types/express` |
| verdaccio | `@types/hast` | 3.0.4 | required by `hast-util-to-jsx-runtime`, `hast-util-whitespace`, `mdast-util-mdx-expression` and 5 more |
| verdaccio | `@types/history` | 4.7.11 | required by `@types/react-router`, `@types/react-router-dom` |
| verdaccio | `@types/http-cache-semantics` | 4.0.4 | required by `cacheable-request` |
| verdaccio | `@types/http-errors` | 2.0.5 | direct: `verdaccio-dev` devDependencies; required by `@types/serve-static` |
| verdaccio | `@types/jsonwebtoken` | 9.0.10 | direct: 2 workspace packages (e.g. `@verdaccio/types`) dependencies/devDependencies |
| verdaccio | `@types/lodash` | 4.17.23 | required by `@types/lodash-es`, `react-base16-styling` |
| verdaccio | `@types/lodash-es` | 4.17.12 | direct: 14 workspace packages (e.g. `@verdaccio/api`) devDependencies |
| verdaccio | `@types/mdast` | 4.0.3 | required by `mdast-util-from-markdown`, `mdast-util-mdx-expression`, `mdast-util-mdx-jsx` and 8 more |
| verdaccio | `@types/methods` | 1.1.4 | required by `@types/superagent`, `@types/supertest` |
| verdaccio | `@types/ms` | 2.1.0 | direct: `verdaccio-dev` devDependencies; required by `@types/debug`, `@types/jsonwebtoken` |
| verdaccio | `@types/node-fetch` | 2.6.13 | direct: `verdaccio-dev` devDependencies |
| verdaccio | `@types/parse-json` | 4.0.0 | required by `cosmiconfig` |
| verdaccio | `@types/prop-types` | 15.7.15 | required by `@mui/utils`, `@types/react-virtualized` |
| verdaccio | `@types/qs` | 6.15.1 | direct: `verdaccio-dev` devDependencies; required by `@types/express-serve-static-core` |
| verdaccio | `@types/range-parser` | 1.2.7 | direct: `verdaccio-dev` devDependencies; required by `@types/express-serve-static-core` |
| verdaccio | `@types/react` | 19.2.18 | direct: `verdaccio-dev` devDependencies; required by `@mui/icons-material`, `@mui/material`, `@mui/private-theming` and 9 more |
| verdaccio | `@types/react-dom` | 19.2.5 | direct: `verdaccio-dev` devDependencies |
| verdaccio | `@types/react-router` | 5.1.20 | required by `@types/react-router-dom` |
| verdaccio | `@types/react-router-dom` | 5.3.3 | direct: `verdaccio-dev` devDependencies |
| verdaccio | `@types/react-transition-group` | 4.4.12 | required by `@mui/material` |
| verdaccio | `@types/react-virtualized` | 9.22.3 | direct: `verdaccio-dev` devDependencies |
| verdaccio | `@types/semver` | 7.8.0 | direct: `verdaccio-dev` devDependencies |
| verdaccio | `@types/send` | 1.2.1 | direct: `verdaccio-dev` devDependencies; required by `@types/express-serve-static-core` |
| verdaccio | `@types/serve-static` | 2.2.0 | direct: `verdaccio-dev` devDependencies; required by `@types/express` |
| verdaccio | `@types/superagent` | 8.1.11 | direct: `verdaccio-dev` devDependencies; required by `@types/supertest` |
| verdaccio | `@types/supertest` | 7.2.1 | direct: `verdaccio-dev` devDependencies |
| verdaccio | `@types/trusted-types` | 2.0.7 | required by `dompurify` |
| verdaccio | `@types/unist` | 3.0.2 | required by `@types/hast`, `@types/mdast`, `hast-util-to-jsx-runtime` and 13 more |
| verdaccio | `@types/validator` | 13.15.10 | direct: `verdaccio-dev` devDependencies |
| verdaccio | `@ungap/structured-clone` | 1.2.0 | required by `mdast-util-to-hast` |
| verdaccio | `JSONStream` | 1.3.5 | direct: `@verdaccio/proxy` dependencies |
| verdaccio | `accepts` | 2.0.0 | required by `express` |
| verdaccio | `ajv` | 8.20.0 | direct: `@verdaccio/core` dependencies; required by `@hookform/resolvers` |
| verdaccio | `ansi-styles` | 4.3.0 | required by `chalk` |
| verdaccio | `apache-md5` | 1.1.8 | direct: `verdaccio-htpasswd` dependencies |
| verdaccio | `argparse` | 2.0.1 | required by `js-yaml` |
| verdaccio | `array-union` | 2.1.0 | required by `globby` |
| verdaccio | `asap` | 2.0.6 | required by `dezalgo` |
| verdaccio | `asynckit` | 0.4.0 | required by `form-data` |
| verdaccio | `atomic-sleep` | 1.0.0 | required by `pino`, `sonic-boom` |
| verdaccio | `b4a` | 1.6.6 | required by `tar-stream` |
| verdaccio | `babel-plugin-macros` | 3.1.0 | required by `@emotion/babel-plugin` |
| verdaccio | `bail` | 2.0.2 | required by `unified` |
| verdaccio | `balanced-match` | 4.0.4 | required by `brace-expansion` |
| verdaccio | `bare-events` | 2.4.2 | required by `streamx` |
| verdaccio | `bcryptjs` | 3.0.3 | direct: `verdaccio-htpasswd` dependencies |
| verdaccio | `body-parser` | 2.2.1 | required by `express` |
| verdaccio | `brace-expansion` | 5.0.12 | required by `minimatch` |
| verdaccio | `braces` | 3.0.3 | required by `micromatch` |
| verdaccio | `browserify-zlib` | 0.1.4 | required by `gunzip-maybe` |
| verdaccio | `buffer-equal-constant-time` | 1.0.1 | required by `jwa` |
| verdaccio | `buffer-from` | 1.1.2 | required by `peek-stream` |
| verdaccio | `byte-counter` | 0.1.0 | required by `got` |
| verdaccio | `bytes` | 3.1.2 | required by `body-parser`, `compression`, `raw-body` |
| verdaccio | `cacheable-lookup` | 7.0.0 | required by `got` |
| verdaccio | `cacheable-request` | 13.0.18 | required by `got` |
| verdaccio | `call-bind-apply-helpers` | 1.0.2 | required by `call-bound`, `dunder-proto`, `get-intrinsic` |
| verdaccio | `call-bound` | 1.0.4 | required by `side-channel-map`, `side-channel-weakmap` |
| verdaccio | `callsites` | 3.1.0 | required by `parent-module` |
| verdaccio | `ccount` | 2.0.1 | required by `mdast-util-mdx-jsx` |
| verdaccio | `chalk` | 4.1.2 | direct: 2 workspace packages (e.g. `@verdaccio/admin-cli`) dependencies |
| verdaccio | `character-entities` | 2.0.2 | required by `decode-named-character-reference`, `parse-entities` |
| verdaccio | `character-entities-html4` | 2.1.0 | required by `stringify-entities` |
| verdaccio | `character-entities-legacy` | 3.0.0 | required by `parse-entities`, `stringify-entities` |
| verdaccio | `character-reference-invalid` | 2.0.1 | required by `parse-entities` |
| verdaccio | `chunk-data` | 0.1.0 | required by `got` |
| verdaccio | `clipanion` | 4.0.0-rc.4 | direct: 3 workspace packages (e.g. `@verdaccio/admin-cli`) dependencies |
| verdaccio | `clsx` | 2.1.1 | required by `@mui/material`, `@mui/system`, `@mui/utils` and 1 more |
| verdaccio | `color` | 4.2.3 | required by `react-base16-styling` |
| verdaccio | `color-convert` | 2.0.1 | required by `ansi-styles`, `color` |
| verdaccio | `color-name` | 1.1.4 | required by `color-convert`, `color-string` |
| verdaccio | `color-string` | 1.9.1 | required by `color` |
| verdaccio | `colorette` | 2.0.20 | direct: `@verdaccio/logger` dependencies |
| verdaccio | `combined-stream` | 1.0.8 | required by `form-data` |
| verdaccio | `comma-separated-tokens` | 2.0.3 | required by `hast-util-to-jsx-runtime` |
| verdaccio | `component-emitter` | 1.3.1 | required by `superagent` |
| verdaccio | `compressible` | 2.0.18 | required by `compression` |
| verdaccio | `compression` | 1.8.2 | direct: `@verdaccio/server` dependencies |
| verdaccio | `content-disposition` | 1.0.1 | required by `express` |
| verdaccio | `content-type` | 1.0.5 | required by `body-parser`, `express`, `type-is` |
| verdaccio | `convert-source-map` | 1.9.0 | required by `@emotion/babel-plugin` |
| verdaccio | `cookie` | 0.7.2 | required by `express` |
| verdaccio | `cookie-es` | 3.1.1 | required by `react-router` |
| verdaccio | `cookie-signature` | 1.2.2 | required by `express` |
| verdaccio | `cookiejar` | 2.1.4 | required by `superagent` |
| verdaccio | `core-util-is` | 1.0.3 | required by `readable-stream` |
| verdaccio | `cors` | 2.8.6 | direct: `@verdaccio/server` dependencies |
| verdaccio | `cosmiconfig` | 7.1.0 | required by `babel-plugin-macros` |
| verdaccio | `country-flag-icons` | 1.6.20 | direct: 2 workspace packages (e.g. `@verdaccio/ui-components`) dependencies/devDependencies |
| verdaccio | `csstype` | 3.2.3 | required by `@emotion/serialize`, `@mui/material`, `@mui/styled-engine` and 4 more |
| verdaccio | `dayjs` | 1.11.23 | direct: 3 workspace packages (e.g. `@verdaccio/logger`) dependencies/devDependencies |
| verdaccio | `debug` | 4.4.3 | direct: 27 workspace packages (e.g. `@verdaccio/api`) dependencies/devDependencies; required by `@babel/traverse`, `body-parser`, `compression` and 7 more |
| verdaccio | `decode-named-character-reference` | 1.0.2 | required by `mdast-util-from-markdown`, `micromark`, `micromark-core-commonmark` and 2 more |
| verdaccio | `decompress-response` | 10.0.0 | required by `got` |
| verdaccio | `delayed-stream` | 1.0.0 | required by `combined-stream` |
| verdaccio | `depd` | 2.0.0 | required by `express`, `http-errors`, `router` |
| verdaccio | `dequal` | 2.0.3 | required by `devlop`, `swr` |
| verdaccio | `destroy` | 1.2.0 | required by `compression` |
| verdaccio | `devlop` | 1.1.0 | required by `hast-util-to-jsx-runtime`, `mdast-util-from-markdown`, `mdast-util-mdx-expression` and 9 more |
| verdaccio | `dezalgo` | 1.0.4 | required by `formidable` |
| verdaccio | `dir-glob` | 3.0.1 | required by `globby` |
| verdaccio | `dom-helpers` | 5.2.1 | required by `react-transition-group`, `react-virtualized` |
| verdaccio | `dompurify` | 3.4.16 | direct: `@verdaccio/ui-components` dependencies |
| verdaccio | `dunder-proto` | 1.0.1 | required by `get-proto` |
| verdaccio | `duplexify` | 3.7.1 | required by `peek-stream`, `pumpify` |
| verdaccio | `ecdsa-sig-formatter` | 1.0.11 | required by `jwa` |
| verdaccio | `ee-first` | 1.1.1 | required by `on-finished` |
| verdaccio | `encodeurl` | 2.0.0 | required by `express`, `finalhandler`, `send` and 1 more |
| verdaccio | `end-of-stream` | 1.4.4 | required by `duplexify`, `pump` |
| verdaccio | `error-ex` | 1.3.2 | required by `parse-json` |
| verdaccio | `es-define-property` | 1.0.1 | required by `get-intrinsic` |
| verdaccio | `es-errors` | 1.3.0 | required by `call-bind-apply-helpers`, `dunder-proto`, `es-object-atoms` and 6 more |
| verdaccio | `es-object-atoms` | 1.1.1 | required by `get-intrinsic`, `get-proto` |
| verdaccio | `es-set-tostringtag` | 2.1.0 | required by `form-data` |
| verdaccio | `escape-html` | 1.0.3 | required by `express`, `finalhandler`, `send` and 1 more |
| verdaccio | `escape-string-regexp` | 4.0.0 | required by `@emotion/babel-plugin` |
| verdaccio | `estree-util-is-identifier-name` | 3.0.0 | required by `hast-util-to-jsx-runtime` |
| verdaccio | `etag` | 1.8.1 | required by `express`, `send` |
| verdaccio | `express` | 5.2.1 | direct: 8 workspace packages (e.g. `@verdaccio/api`) dependencies/devDependencies; required by `express-rate-limit` |
| verdaccio | `express-rate-limit` | 8.6.0 | direct: `@verdaccio/middleware` dependencies |
| verdaccio | `extend` | 3.0.2 | required by `unified` |
| verdaccio | `fast-deep-equal` | 3.1.3 | required by `ajv` |
| verdaccio | `fast-fifo` | 1.3.2 | required by `streamx`, `tar-stream` |
| verdaccio | `fast-glob` | 3.3.3 | required by `globby` |
| verdaccio | `fast-safe-stringify` | 2.1.1 | required by `superagent` |
| verdaccio | `fast-uri` | 3.1.6 | required by `ajv` |
| verdaccio | `fastq` | 1.20.1 | required by `@nodelib/fs.walk` |
| verdaccio | `fill-range` | 7.1.1 | required by `braces` |
| verdaccio | `finalhandler` | 2.1.1 | required by `express` |
| verdaccio | `find-root` | 1.1.0 | required by `@emotion/babel-plugin` |
| verdaccio | `form-data` | 4.0.6 | required by `@types/node-fetch`, `@types/superagent`, `superagent` |
| verdaccio | `formidable` | 3.5.4 | required by `superagent` |
| verdaccio | `forwarded` | 0.2.0 | required by `proxy-addr` |
| verdaccio | `fresh` | 2.0.0 | required by `express`, `send` |
| verdaccio | `function-bind` | 1.1.2 | required by `call-bind-apply-helpers`, `get-intrinsic`, `hasown` |
| verdaccio | `get-intrinsic` | 1.3.0 | required by `call-bound`, `es-set-tostringtag`, `side-channel-map` and 1 more |
| verdaccio | `get-proto` | 1.0.1 | required by `get-intrinsic` |
| verdaccio | `get-stream` | 9.0.1 | direct: `@verdaccio/proxy` devDependencies; required by `cacheable-request` |
| verdaccio | `glob-parent` | 5.1.2 | required by `fast-glob` |
| verdaccio | `globby` | 11.1.0 | direct: `@verdaccio/local-storage` dependencies |
| verdaccio | `gopd` | 1.2.0 | required by `dunder-proto`, `get-intrinsic` |
| verdaccio | `got` | 15.1.0 | direct: 4 workspace packages (e.g. `@verdaccio/hooks`) dependencies/devDependencies |
| verdaccio | `gunzip-maybe` | 1.4.2 | direct: `@verdaccio/tarball` dependencies |
| verdaccio | `handlebars` | 4.7.9 | direct: `@verdaccio/hooks` dependencies |
| verdaccio | `has-flag` | 4.0.0 | required by `supports-color` |
| verdaccio | `has-symbols` | 1.1.0 | required by `get-intrinsic`, `has-tostringtag` |
| verdaccio | `has-tostringtag` | 1.0.2 | required by `es-set-tostringtag` |
| verdaccio | `hasown` | 2.0.4 | required by `es-set-tostringtag`, `form-data`, `get-intrinsic` and 1 more |
| verdaccio | `hast-util-to-jsx-runtime` | 2.3.0 | required by `react-markdown` |
| verdaccio | `hast-util-whitespace` | 3.0.0 | required by `hast-util-to-jsx-runtime` |
| verdaccio | `highlight.js` | 11.12.0 | direct: `@verdaccio/ui-components` dependencies |
| verdaccio | `hoist-non-react-statics` | 3.3.2 | required by `@emotion/react` |
| verdaccio | `hpagent` | 1.2.0 | direct: 2 workspace packages (e.g. `@verdaccio/proxy`) dependencies |
| verdaccio | `html-parse-stringify` | 3.0.1 | required by `react-i18next` |
| verdaccio | `html-url-attributes` | 3.0.0 | required by `react-markdown` |
| verdaccio | `http-cache-semantics` | 4.2.0 | required by `cacheable-request` |
| verdaccio | `http-errors` | 2.0.1 | direct: 3 workspace packages (e.g. `@verdaccio/core`) dependencies/devDependencies; required by `body-parser`, `express`, `raw-body` and 1 more |
| verdaccio | `http-status-codes` | 2.3.0 | direct: `@verdaccio/core` dependencies |
| verdaccio | `http2-wrapper` | 2.2.1 | required by `got` |
| verdaccio | `hyperdyperid` | 1.2.0 | required by `@jsonjoy.com/json-pack` |
| verdaccio | `i18next` | 25.10.10 | direct: 2 workspace packages (e.g. `@verdaccio/ui-components`) dependencies/devDependencies; required by `react-i18next` |
| verdaccio | `iconv-lite` | 0.7.2 | required by `body-parser`, `raw-body` |
| verdaccio | `ignore` | 5.2.4 | required by `globby` |
| verdaccio | `import-fresh` | 3.3.0 | required by `cosmiconfig` |
| verdaccio | `inherits` | 2.0.4 | required by `duplexify`, `http-errors`, `pumpify` and 1 more |
| verdaccio | `inline-style-parser` | 0.2.2 | required by `style-to-object` |
| verdaccio | `ip-address` | 10.4.0 | required by `express-rate-limit` |
| verdaccio | `ipaddr.js` | 1.9.1 | required by `proxy-addr` |
| verdaccio | `is-alphabetical` | 2.0.1 | required by `is-alphanumerical` |
| verdaccio | `is-alphanumerical` | 2.0.1 | required by `parse-entities` |
| verdaccio | `is-arrayish` | 0.3.2 | required by `error-ex`, `simple-swizzle` |
| verdaccio | `is-core-module` | 2.16.1 | required by `resolve` |
| verdaccio | `is-decimal` | 2.0.1 | required by `is-alphanumerical`, `parse-entities` |
| verdaccio | `is-deflate` | 1.0.0 | required by `gunzip-maybe` |
| verdaccio | `is-extglob` | 2.1.1 | required by `is-glob` |
| verdaccio | `is-glob` | 4.0.3 | required by `glob-parent` |
| verdaccio | `is-gzip` | 1.0.0 | required by `gunzip-maybe` |
| verdaccio | `is-hexadecimal` | 2.0.1 | required by `parse-entities` |
| verdaccio | `is-number` | 7.0.0 | required by `to-regex-range` |
| verdaccio | `is-plain-obj` | 4.1.0 | required by `unified` |
| verdaccio | `is-promise` | 4.0.0 | required by `router` |
| verdaccio | `is-stream` | 4.0.1 | required by `get-stream` |
| verdaccio | `isarray` | 1.0.0 | required by `readable-stream` |
| verdaccio | `js-base64` | 3.9.3 | direct: `@verdaccio/ui-components` dependencies |
| verdaccio | `js-tokens` | 4.0.0 | required by `@babel/code-frame`, `loose-envify` |
| verdaccio | `js-yaml` | 5.4.1 | direct: `@verdaccio/config` dependencies |
| verdaccio | `jsesc` | 3.1.0 | required by `@babel/generator` |
| verdaccio | `json-parse-even-better-errors` | 2.3.1 | required by `parse-json` |
| verdaccio | `json-schema-traverse` | 1.0.0 | required by `ajv` |
| verdaccio | `jsonparse` | 1.3.1 | required by `JSONStream` |
| verdaccio | `jsonwebtoken` | 9.0.3 | direct: `@verdaccio/signature` dependencies |
| verdaccio | `jwa` | 2.0.1 | required by `jws` |
| verdaccio | `jws` | 4.0.1 | required by `jsonwebtoken` |
| verdaccio | `keyv` | 5.6.0 | required by `cacheable-request`, `got` |
| verdaccio | `lines-and-columns` | 1.2.4 | required by `parse-json` |
| verdaccio | `localstorage-memory` | 1.0.3 | direct: `@verdaccio/ui-components` dependencies |
| verdaccio | `lockfile` | 1.0.4 | direct: `@verdaccio/file-locking` dependencies |
| verdaccio | `lodash-es` | 4.18.1 | direct: 13 workspace packages (e.g. `@verdaccio/api`) dependencies; required by `react-base16-styling` |
| verdaccio | `lodash.includes` | 4.3.0 | required by `jsonwebtoken` |
| verdaccio | `lodash.isboolean` | 3.0.3 | required by `jsonwebtoken` |
| verdaccio | `lodash.isinteger` | 4.0.4 | required by `jsonwebtoken` |
| verdaccio | `lodash.isnumber` | 3.0.3 | required by `jsonwebtoken` |
| verdaccio | `lodash.isplainobject` | 4.0.6 | required by `jsonwebtoken` |
| verdaccio | `lodash.isstring` | 4.0.1 | required by `jsonwebtoken` |
| verdaccio | `lodash.once` | 4.1.1 | required by `jsonwebtoken` |
| verdaccio | `longest-streak` | 3.1.0 | required by `mdast-util-to-markdown` |
| verdaccio | `loose-envify` | 1.4.0 | required by `prop-types`, `react-transition-group`, `react-virtualized` |
| verdaccio | `lowdb` | 7.0.1 | direct: `@verdaccio/local-storage` dependencies |
| verdaccio | `lowercase-keys` | 4.0.1 | required by `got`, `responselike` |
| verdaccio | `lru-cache` | 11.5.0 | direct: `@verdaccio/middleware` dependencies |
| verdaccio | `marked` | 17.0.6 | direct: `@verdaccio/ui-components` dependencies; required by `marked-highlight` |
| verdaccio | `marked-highlight` | 2.2.4 | direct: `@verdaccio/ui-components` dependencies |
| verdaccio | `math-intrinsics` | 1.1.0 | required by `get-intrinsic` |
| verdaccio | `mdast-util-from-markdown` | 2.0.0 | required by `mdast-util-mdx-expression`, `mdast-util-mdx-jsx`, `mdast-util-mdxjs-esm` and 1 more |
| verdaccio | `mdast-util-mdx-expression` | 2.0.0 | required by `hast-util-to-jsx-runtime` |
| verdaccio | `mdast-util-mdx-jsx` | 3.0.0 | required by `hast-util-to-jsx-runtime` |
| verdaccio | `mdast-util-mdxjs-esm` | 2.0.1 | required by `hast-util-to-jsx-runtime` |
| verdaccio | `mdast-util-phrasing` | 4.0.0 | required by `mdast-util-to-markdown` |
| verdaccio | `mdast-util-to-hast` | 13.0.2 | required by `react-markdown`, `remark-rehype` |
| verdaccio | `mdast-util-to-markdown` | 2.1.0 | required by `mdast-util-mdx-expression`, `mdast-util-mdx-jsx`, `mdast-util-mdxjs-esm` |
| verdaccio | `mdast-util-to-string` | 4.0.0 | required by `mdast-util-from-markdown`, `mdast-util-to-markdown` |
| verdaccio | `media-typer` | 1.1.0 | required by `type-is` |
| verdaccio | `memfs` | 4.17.2 | direct: 2 workspace packages (e.g. `verdaccio-docker-memory`) dependencies |
| verdaccio | `merge-descriptors` | 2.0.0 | required by `express` |
| verdaccio | `merge2` | 1.4.1 | required by `fast-glob`, `globby` |
| verdaccio | `methods` | 1.1.2 | required by `superagent`, `supertest` |
| verdaccio | `micromark` | 4.0.0 | required by `mdast-util-from-markdown` |
| verdaccio | `micromark-core-commonmark` | 2.0.0 | required by `micromark` |
| verdaccio | `micromark-factory-destination` | 2.0.0 | required by `micromark-core-commonmark` |
| verdaccio | `micromark-factory-label` | 2.0.0 | required by `micromark-core-commonmark` |
| verdaccio | `micromark-factory-space` | 2.0.0 | required by `micromark`, `micromark-core-commonmark`, `micromark-factory-title` and 1 more |
| verdaccio | `micromark-factory-title` | 2.0.0 | required by `micromark-core-commonmark` |
| verdaccio | `micromark-factory-whitespace` | 2.0.0 | required by `micromark-core-commonmark` |
| verdaccio | `micromark-util-character` | 2.0.1 | required by `micromark`, `micromark-core-commonmark`, `micromark-factory-destination` and 7 more |
| verdaccio | `micromark-util-chunked` | 2.0.0 | required by `micromark`, `micromark-core-commonmark`, `micromark-util-combine-extensions` and 1 more |
| verdaccio | `micromark-util-classify-character` | 2.0.0 | required by `micromark-core-commonmark` |
| verdaccio | `micromark-util-combine-extensions` | 2.0.0 | required by `micromark` |
| verdaccio | `micromark-util-decode-numeric-character-reference` | 2.0.1 | required by `mdast-util-from-markdown`, `micromark`, `micromark-util-decode-string` |
| verdaccio | `micromark-util-decode-string` | 2.0.0 | required by `mdast-util-from-markdown`, `mdast-util-to-markdown` |
| verdaccio | `micromark-util-encode` | 2.0.0 | required by `micromark`, `micromark-util-sanitize-uri` |
| verdaccio | `micromark-util-html-tag-name` | 2.0.0 | required by `micromark-core-commonmark` |
| verdaccio | `micromark-util-normalize-identifier` | 2.0.0 | required by `mdast-util-from-markdown`, `micromark`, `micromark-core-commonmark` |
| verdaccio | `micromark-util-resolve-all` | 2.0.0 | required by `micromark`, `micromark-core-commonmark` |
| verdaccio | `micromark-util-sanitize-uri` | 2.0.0 | required by `mdast-util-to-hast`, `micromark` |
| verdaccio | `micromark-util-subtokenize` | 2.0.0 | required by `micromark`, `micromark-core-commonmark` |
| verdaccio | `micromark-util-symbol` | 2.0.0 | required by `mdast-util-from-markdown`, `micromark`, `micromark-core-commonmark` and 12 more |
| verdaccio | `micromark-util-types` | 2.0.0 | required by `mdast-util-from-markdown`, `micromark`, `micromark-core-commonmark` and 11 more |
| verdaccio | `micromatch` | 4.0.8 | required by `fast-glob` |
| verdaccio | `mime` | 2.6.0 | required by `superagent` |
| verdaccio | `mime-db` | 1.54.0 | required by `compressible`, `mime-types` |
| verdaccio | `mime-types` | 3.0.2 | required by `accepts`, `express`, `form-data` and 2 more |
| verdaccio | `mimic-response` | 4.0.0 | required by `cacheable-request`, `decompress-response` |
| verdaccio | `minimatch` | 10.2.6 | direct: 2 workspace packages (e.g. `@verdaccio/core`) dependencies |
| verdaccio | `minimist` | 1.2.8 | required by `handlebars` |
| verdaccio | `ms` | 2.1.3 | required by `debug`, `jsonwebtoken`, `send` |
| verdaccio | `negotiator` | 0.6.4 | required by `accepts`, `compression` |
| verdaccio | `neo-async` | 2.6.2 | required by `handlebars` |
| verdaccio | `normalize-url` | 8.1.1 | required by `cacheable-request` |
| verdaccio | `normalize.css` | 8.0.1 | direct: `@verdaccio/ui-components` dependencies |
| verdaccio | `object-assign` | 4.1.1 | required by `cors`, `prop-types` |
| verdaccio | `object-inspect` | 1.13.4 | required by `side-channel`, `side-channel-list`, `side-channel-map` and 1 more |
| verdaccio | `on-exit-leak-free` | 2.1.2 | direct: `@verdaccio/logger` dependencies; required by `pino` |
| verdaccio | `on-finished` | 2.4.1 | required by `body-parser`, `express`, `finalhandler` and 1 more |
| verdaccio | `on-headers` | 1.1.0 | required by `compression` |
| verdaccio | `once` | 1.4.0 | required by `end-of-stream`, `express`, `formidable` and 1 more |
| verdaccio | `otpauth` | 9.5.1 | direct: 2 workspace packages (e.g. `@verdaccio/api`) dependencies/devDependencies |
| verdaccio | `pako` | 0.2.9 | required by `browserify-zlib` |
| verdaccio | `parent-module` | 1.0.1 | required by `import-fresh` |
| verdaccio | `parse-entities` | 4.0.1 | required by `mdast-util-mdx-jsx` |
| verdaccio | `parse-json` | 5.2.0 | required by `cosmiconfig` |
| verdaccio | `parseurl` | 1.3.3 | required by `express`, `finalhandler`, `router` and 1 more |
| verdaccio | `path-parse` | 1.0.7 | required by `resolve` |
| verdaccio | `path-to-regexp` | 8.3.0 | required by `router` |
| verdaccio | `path-type` | 4.0.0 | required by `cosmiconfig`, `dir-glob` |
| verdaccio | `peek-stream` | 1.1.3 | required by `gunzip-maybe` |
| verdaccio | `picocolors` | 1.1.1 | required by `@babel/code-frame` |
| verdaccio | `picomatch` | 2.3.2 | required by `micromatch` |
| verdaccio | `pino` | 10.3.1 | direct: `@verdaccio/logger` dependencies |
| verdaccio | `pino-abstract-transport` | 3.0.0 | direct: `@verdaccio/logger` dependencies; required by `pino` |
| verdaccio | `pino-std-serializers` | 7.0.0 | required by `pino` |
| verdaccio | `process-nextick-args` | 2.0.1 | required by `readable-stream` |
| verdaccio | `process-warning` | 5.0.0 | direct: `@verdaccio/core` dependencies; required by `pino` |
| verdaccio | `prop-types` | 15.8.1 | required by `@mui/material`, `@mui/private-theming`, `@mui/styled-engine` and 4 more |
| verdaccio | `property-expr` | 2.0.6 | required by `yup` |
| verdaccio | `property-information` | 6.2.0 | required by `hast-util-to-jsx-runtime` |
| verdaccio | `proxy-addr` | 2.0.8 | required by `express` |
| verdaccio | `pump` | 2.0.1 | required by `pumpify` |
| verdaccio | `pumpify` | 1.5.1 | required by `gunzip-maybe` |
| verdaccio | `qs` | 6.14.2 | required by `body-parser`, `express`, `superagent` |
| verdaccio | `queue-microtask` | 1.2.3 | required by `run-parallel` |
| verdaccio | `queue-tick` | 1.0.1 | required by `streamx` |
| verdaccio | `quick-format-unescaped` | 4.0.4 | required by `pino` |
| verdaccio | `quick-lru` | 5.1.1 | required by `http2-wrapper` |
| verdaccio | `range-parser` | 1.2.1 | required by `express`, `send` |
| verdaccio | `raw-body` | 3.0.2 | required by `body-parser` |
| verdaccio | `react` | 19.3.0 | direct: 2 workspace packages (e.g. `@verdaccio/ui-components`) dependencies/devDependencies; required by `@emotion/react`, `@emotion/styled`, `@emotion/use-insertion-effect-with-fallbacks` and 20 more |
| verdaccio | `react-base16-styling` | 0.10.0 | required by `@microlink/react-json-view` |
| verdaccio | `react-dom` | 19.3.0 | direct: 2 workspace packages (e.g. `@verdaccio/ui-components`) dependencies/devDependencies; required by `@microlink/react-json-view`, `@mui/material`, `react-router` and 2 more |
| verdaccio | `react-hook-form` | 7.88.0 | direct: `@verdaccio/ui-components` dependencies; required by `@hookform/resolvers` |
| verdaccio | `react-i18next` | 16.6.6 | direct: 2 workspace packages (e.g. `@verdaccio/ui-components`) dependencies/devDependencies |
| verdaccio | `react-is` | 19.2.4 | required by `@mui/material`, `@mui/utils`, `hoist-non-react-statics` and 1 more |
| verdaccio | `react-lifecycles-compat` | 3.0.4 | required by `@microlink/react-json-view`, `react-virtualized` |
| verdaccio | `react-markdown` | 10.1.0 | direct: 2 workspace packages (e.g. `@verdaccio/ui-components`) dependencies/devDependencies |
| verdaccio | `react-router` | 8.4.0 | direct: 2 workspace packages (e.g. `@verdaccio/ui-components`) dependencies/devDependencies |
| verdaccio | `react-textarea-autosize` | 8.5.9 | required by `@microlink/react-json-view` |
| verdaccio | `react-transition-group` | 4.4.5 | required by `@mui/material` |
| verdaccio | `react-virtualized` | 9.22.6 | direct: `@verdaccio/ui-components` dependencies |
| verdaccio | `readable-stream` | 2.3.8 | required by `duplexify`, `through2` |
| verdaccio | `real-require` | 0.2.0 | required by `pino`, `thread-stream` |
| verdaccio | `remark-parse` | 11.0.0 | required by `react-markdown` |
| verdaccio | `remark-rehype` | 11.0.0 | required by `react-markdown` |
| verdaccio | `require-from-string` | 2.0.2 | required by `ajv` |
| verdaccio | `resolve` | 1.22.10 | required by `babel-plugin-macros` |
| verdaccio | `resolve-alpn` | 1.2.1 | required by `http2-wrapper` |
| verdaccio | `resolve-from` | 4.0.0 | required by `import-fresh` |
| verdaccio | `responselike` | 4.0.2 | required by `cacheable-request`, `got` |
| verdaccio | `reusify` | 1.1.0 | required by `fastq` |
| verdaccio | `router` | 2.2.0 | required by `express` |
| verdaccio | `run-parallel` | 1.2.0 | required by `@nodelib/fs.scandir` |
| verdaccio | `safe-buffer` | 5.2.1 | required by `compression`, `ecdsa-sig-formatter`, `jwa` and 3 more |
| verdaccio | `safe-stable-stringify` | 2.4.3 | required by `pino` |
| verdaccio | `safer-buffer` | 2.1.2 | required by `iconv-lite` |
| verdaccio | `sanitize-filename` | 1.6.3 | direct: 2 workspace packages (e.g. `@verdaccio/core`) dependencies |
| verdaccio | `scheduler` | 0.28.0 | required by `react-dom` |
| verdaccio | `semver` | 7.8.5 | direct: 6 workspace packages (e.g. `@verdaccio/cli`) dependencies/devDependencies; required by `jsonwebtoken` |
| verdaccio | `send` | 1.2.1 | required by `express`, `serve-static` |
| verdaccio | `serve-static` | 2.2.1 | required by `express` |
| verdaccio | `setprototypeof` | 1.2.0 | required by `http-errors` |
| verdaccio | `side-channel` | 1.1.0 | required by `qs` |
| verdaccio | `side-channel-list` | 1.0.0 | required by `side-channel` |
| verdaccio | `side-channel-map` | 1.0.1 | required by `side-channel`, `side-channel-weakmap` |
| verdaccio | `side-channel-weakmap` | 1.0.2 | required by `side-channel` |
| verdaccio | `signal-exit` | 3.0.7 | required by `lockfile` |
| verdaccio | `simple-swizzle` | 0.2.2 | required by `color-string` |
| verdaccio | `slash` | 3.0.0 | required by `globby` |
| verdaccio | `sonic-boom` | 4.2.1 | direct: `@verdaccio/logger` dependencies; required by `pino` |
| verdaccio | `source-map` | 0.6.1 | required by `@emotion/babel-plugin`, `handlebars` |
| verdaccio | `space-separated-tokens` | 2.0.2 | required by `hast-util-to-jsx-runtime` |
| verdaccio | `split2` | 4.2.0 | required by `pino-abstract-transport` |
| verdaccio | `statuses` | 2.0.2 | required by `express`, `finalhandler`, `http-errors` and 1 more |
| verdaccio | `steno` | 4.0.2 | required by `lowdb` |
| verdaccio | `stream-shift` | 1.0.1 | required by `duplexify` |
| verdaccio | `streamx` | 2.16.1 | required by `tar-stream` |
| verdaccio | `string_decoder` | 1.1.1 | required by `readable-stream` |
| verdaccio | `stringify-entities` | 4.0.3 | required by `mdast-util-mdx-jsx` |
| verdaccio | `style-to-object` | 1.0.5 | required by `hast-util-to-jsx-runtime` |
| verdaccio | `stylis` | 4.2.0 | required by `@emotion/babel-plugin`, `@emotion/cache` |
| verdaccio | `superagent` | 10.2.3 | required by `supertest` |
| verdaccio | `supertest` | 7.1.4 | direct: 8 workspace packages (e.g. `@verdaccio/api`) dependencies/devDependencies |
| verdaccio | `supports-color` | 7.2.0 | required by `chalk` |
| verdaccio | `supports-preserve-symlinks-flag` | 1.0.0 | required by `resolve` |
| verdaccio | `swr` | 2.5.1 | direct: `@verdaccio/ui-components` dependencies |
| verdaccio | `tagged-tag` | 1.0.0 | required by `type-fest` |
| verdaccio | `tar-stream` | 3.1.7 | direct: `@verdaccio/tarball` dependencies |
| verdaccio | `thingies` | 1.21.0 | required by `@jsonjoy.com/json-pack` |
| verdaccio | `thread-stream` | 4.0.0 | required by `pino` |
| verdaccio | `through` | 2.3.8 | required by `JSONStream` |
| verdaccio | `through2` | 2.0.5 | required by `gunzip-maybe`, `peek-stream` |
| verdaccio | `tiny-case` | 1.0.3 | required by `yup` |
| verdaccio | `to-regex-range` | 5.0.1 | required by `fill-range` |
| verdaccio | `toidentifier` | 1.0.1 | required by `http-errors` |
| verdaccio | `toposort` | 2.0.2 | required by `yup` |
| verdaccio | `tree-dump` | 1.0.2 | required by `memfs` |
| verdaccio | `trim-lines` | 3.0.1 | required by `mdast-util-to-hast` |
| verdaccio | `trough` | 2.1.0 | required by `unified` |
| verdaccio | `truncate-utf8-bytes` | 1.0.2 | required by `sanitize-filename` |
| verdaccio | `tslib` | 2.8.1 | required by `@jsonjoy.com/base64`, `@jsonjoy.com/json-pack`, `@jsonjoy.com/util` and 3 more |
| verdaccio | `typanion` | 3.14.0 | required by `@hookform/resolvers`, `clipanion` |
| verdaccio | `type-fest` | 5.8.0 | required by `got`, `yup` |
| verdaccio | `type-is` | 2.0.1 | required by `body-parser`, `express` |
| verdaccio | `uglify-js` | 3.19.0 | required by `handlebars` |
| verdaccio | `uint8array-extras` | 1.5.0 | required by `got` |
| verdaccio | `unified` | 11.0.4 | required by `react-markdown`, `remark-parse`, `remark-rehype` |
| verdaccio | `unist-util-is` | 6.0.0 | required by `mdast-util-phrasing`, `unist-util-visit`, `unist-util-visit-parents` |
| verdaccio | `unist-util-position` | 5.0.0 | required by `hast-util-to-jsx-runtime`, `mdast-util-to-hast` |
| verdaccio | `unist-util-remove-position` | 5.0.0 | required by `mdast-util-mdx-jsx` |
| verdaccio | `unist-util-stringify-position` | 4.0.0 | required by `mdast-util-from-markdown`, `mdast-util-mdx-jsx`, `vfile` and 1 more |
| verdaccio | `unist-util-visit` | 5.0.0 | required by `mdast-util-to-hast`, `mdast-util-to-markdown`, `react-markdown` and 1 more |
| verdaccio | `unist-util-visit-parents` | 6.0.1 | required by `unist-util-visit` |
| verdaccio | `unix-crypt-td-js` | 1.1.4 | direct: `verdaccio-htpasswd` dependencies |
| verdaccio | `unpipe` | 1.0.0 | required by `raw-body` |
| verdaccio | `use-composed-ref` | 1.3.0 | required by `react-textarea-autosize` |
| verdaccio | `use-isomorphic-layout-effect` | 1.1.2 | required by `use-latest` |
| verdaccio | `use-latest` | 1.2.1 | required by `react-textarea-autosize` |
| verdaccio | `use-sync-external-store` | 1.6.0 | required by `react-i18next`, `swr` |
| verdaccio | `utf8-byte-length` | 1.0.4 | required by `truncate-utf8-bytes` |
| verdaccio | `util-deprecate` | 1.0.2 | required by `readable-stream` |
| verdaccio | `validator` | 13.15.35 | direct: 2 workspace packages (e.g. `@verdaccio/ui-components`) dependencies |
| verdaccio | `vary` | 1.1.2 | required by `compression`, `cors`, `express` |
| verdaccio | `vfile` | 6.0.1 | required by `react-markdown`, `remark-rehype`, `unified` |
| verdaccio | `vfile-message` | 4.0.2 | required by `hast-util-to-jsx-runtime`, `mdast-util-mdx-jsx`, `vfile` |
| verdaccio | `void-elements` | 3.1.0 | required by `html-parse-stringify` |
| verdaccio | `wordwrap` | 1.0.0 | required by `handlebars` |
| verdaccio | `wrappy` | 1.0.2 | required by `dezalgo`, `once` |
| verdaccio | `xtend` | 4.0.2 | required by `through2` |
| verdaccio | `yaml` | 1.10.2 | required by `cosmiconfig` |
| verdaccio | `yup` | 1.7.1 | direct: `@verdaccio/ui-components` dependencies; required by `@hookform/resolvers` |
| verdaccio | `zwitch` | 2.0.4 | required by `mdast-util-to-markdown` |

## Invariant dispositions (C86)

sf-spec-authoring on C22 returned UNKNOWN (2026-10-09): the closest spec SMTC can express fired on the unsafe control with Partial completeness, and its zero on the safe control was Unassessed ("no safety claim"). The spec language matches calls by name only: it cannot test a `cwd=` value, the literal `corpus/`, or a package-manager name inside an argv list, and it does not parse the Makefile. This is the same limit as slice 1's three invariants. So C22 keeps its existing tests:

- invariant: No package manager or node process runs with its cwd under `corpus/` (C22) — existing check: tests/tools/test_jsdeps.py: test_JS_T35_no_package_manager_but_js_tool_and_npm_resolve, test_JS_T54_npm_resolve_refuses_before_any_process_and_runs_npm_allowlisted. Limit: T35 is a structural word check over the Makefile, `tools/` and `make-lock.py`, and T54 pins `npm-resolve`'s refusals and its scratch cwd with a recorder; neither proves the cwd of every process start on every code path.

## Reviews

- code-review: first FIX FIRST at 72cc859 (1 MAJOR: `fetch` kept an existing tree without checking the lock's sha512; 2 MINOR: `--paths` suffix check, the swap's partial failure), then SHIP at d38a942. The re-review reproduced each new test's red against the old code and checked the second-rename restore path by scratch injection (no committed test: it needs a race). Advisory: a race in which DIR reappears leaves the old tree at `.deps.old-*/d` with no message naming it; T31's read-only subtest would fail, not skip, as root.
- security: first FIX at 72cc859 (1 MINOR, TJS11: npm-resolve followed git, URL, file and directory dependencies below the top level), then CLEAR at d38a942. The four `--allow-*=none` flags cover every non-registry spec type arborist 11.19.0 knows, and `npm:` aliases cannot name one; manifest `lock` lines cannot be forged through member names; `_swap()` follows no symlink. Out of scope, noted: a transitive optional dependency of a disallowed type would be left out of the lock silently (none in either lock: the pm2 rerun is byte-identical). Limit: git and remote refusal rests on reading arborist and pacote, not on a live fetch.
- qa (sf-verification): VERIFIED at adef96b. Block (5) rerun as written; `jsdeps.py check-lock` and `verify` exit 0 on both trees against the committed locks (a crossed lock exits 1); the three JS test modules pass (80 tests); both corpora verify at their pins and hold no `node_modules`. Blocks (1)–(4) rest on the main agent's runs (on d38a942 for (1)–(3); (4) on 12a76d6, and no regress input changed after it). QA names six deviations that change an approved 03 or C93 contract, put to the user at the slice 3 presentation: 1 (upper-case lock names), 3 (`npm-resolve --node-bin`), 4 (`pnpm --scope` globs, and root `devDependencies` `@types/*` in the lock), 5 (`yaml.safe_load_all`, one lockfile document chosen), 6 (the paths file maps all 37 workspace packages to entry files, not directories) and 7 (the `#framework` rule's reach).
- user: slice 3 accepted on 2026-10-09 ("continue" at the slice 3 presentation), with deviations 1, 3, 4, 5, 6 and 7 as recorded here.
