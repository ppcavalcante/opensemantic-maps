# Slice 3: corpora pinned, locks reviewed, deps-backed oracle on pm2 and verdaccio

## Delivered

pm2 at `cd6b1b4` (v7.0.4) and verdaccio at `8e9efd1` are pinned. Their dependency locks hold 75 and 461 packages, and each lock line is bound to its tarball's sha512 and its `package.json`. The deps-backed oracle runs on both with 0 error files. No package manager touches a corpus. No existing signature changed. The oracle gained `--paths`, `#framework` and `#unresolved`, and `corpus.py` gained the `javascript` lang.

```diff
  corpus.yaml                                  # + pm2 cd6b1b4 (lib/, bin/, index.js); + verdaccio 8e9efd1 (packages/, 4 test excludes)
  tools/corpus.py                              # + javascript: .js .mjs .cjs .jsx .ts .mts .cts .tsx; never .d.ts (C45)
+ tools/jsdeps.py                              # check-lock | fetch | verify | digest; the only installer of corpus packages
+ tools/oracle/javascript/deps/make-lock.py    # npm --scope KEY | pnpm --scope GLOB | npm-resolve [--node-bin DIR]
+ tools/oracle/javascript/deps/pm2.lock        # 75 lines
+ tools/oracle/javascript/deps/verdaccio.lock  # 461 lines
+ tools/oracle/javascript/paths/verdaccio.json # 37 workspace packages -> source entry files (C93)
  tools/oracle/javascript/jsmap.js             # oracle: + --paths FILE, + #unresolved, + #framework (C38, C42, C93)
  Makefile, .gitignore                         # JS_DEPS, JS_LOCKS, make js-deps; JS_TEST_MODULES += test_jsdeps; .js-deps/
+ tests/tools/test_jsdeps.py                   # T30-T35 T54 T55 T57 T60a T72; test_jsmap.py, test_corpus.py extended
```

| | pm2 | verdaccio, no `--paths` | verdaccio, `--paths` |
|---|---|---|---|
| site lines | 4,875 | 3,535 | 3,686 |
| `#framework` | 0 | 93 | 117 |
| `#unresolved` (of them `@verdaccio/`) | 1 (0) | 555 (384) | 167 (0) |
| `#count error-file` | 0 | 0 | 0 |

pm2's one unresolved is `@pm2/io` in a sample app. verdaccio's 167 are test and build tooling (`vitest` 80, `msw` 19, ...) and 12 `dayjs/locale/<x>`. The 117 framework sites are mostly Express request and response members.

## Proof

| Promise | Executed witness | Observed |
|---|---|---|
| (1) deps fetched and verified | `make js-deps` | `pm2: 75 packages`, `verdaccio: 461 packages`, exit=0 |
| (2) oracle on both corpora | block (2), verdaccio with `--paths` | exit=0; error-file 0, refused-read 0, `#node`/`#typings` 2; framework 117; `@verdaccio/` unresolved 0; rerun byte-identical |
| (3) JS tests (C85) | `make js-test` | `Ran 75 tests ... OK`, `Ran 86 tests ... OK (skipped=1)`; T10 T12 T30-T35 T45 T49 T53-T57 T60a T64 T72 T73a ok |
| (4) Go/Python/Java unchanged (C84) | `regress-snapshot.sh`; `diff regress-before.txt` | 3 `exit=0`, 18 `sha256`, diff empty |
| (5) C22 line, lock review (C86, C89) | block (5) greps | 1 invariant line, keep-verified=0, 75 + 461 review rows |

The main agent reran (1)-(3) on the rework `d38a942`, with the trees refetched with integrity lines. (4) ran on `12a76d6`, and no regress input changed after it. Reviews: code-review FIX FIRST at `72cc859` (MAJOR: `fetch` kept an existing tree without checking the lock's sha512; 2 MINOR: `--paths` suffix check, the swap's partial failure), then SHIP at `d38a942`. Security FIX (MINOR: npm-resolve followed git, URL, file and directory deps below the top level), fixed with four `--allow-*=none` flags; the rerun pm2 lock is byte-identical. Then CLEAR. qa VERIFIED at `adef96b`. Red before: `AssertionError: None is not true : no js-deps recipe` (T35); one line per cycle in `tdd-slice-3.md`.

## Limits

- **Duplicate versions are flattened** to one directory per name (2 dropped for pm2, 16 for verdaccio). pm2's `@pm2/js-api` asks for `async ^2.6.3` and sees 3.2.6's typings. This can shift a framework-typed inference but cannot add a Node id. It is recorded and not fixed.
- **C22 invariant**: the SMTC spec came back UNKNOWN, the same limit as slice 1. The invariant is kept as existing tests T35 and T54, which do not prove the cwd of every process start.
- **Six deviations change an approved Gate 3 contract** and are recorded only in slice-3.md:
  - **1** upper-case lock names (`JSONStream`).
  - **3** `npm-resolve --node-bin`.
  - **4** `pnpm --scope` globs; the root's `devDependencies` `@types/*` are in the lock.
  - **5** `yaml.safe_load_all`, choosing one lockfile document (verdaccio's `pnpm-lock.yaml` has two).
  - **6** the paths file maps all 37 workspace packages to entry files, not directories, because `build/` is absent.
  - **7** `#framework` also reaches corpus types that wrap a dependency type, and lib members reached through one. It excludes corpus classes that extend a Node class directly.
- Render: not applicable (Markdown).

## Next

Slice 4: the anchor lister anchors every JS/TS point (`jsmap.js anchors`, `feed.py --anchors`).

## Recommendation

Continue to slice 4, accepting deviations 1, 3, 4, 5, 6 and 7 as recorded. All five witness blocks pass, code-review=SHIP, security=CLEAR and qa=VERIFIED. If any deviation should become a C-row or change, say so before slice 4.

Status: Gates 1-4 APPROVED 2026-10-08; slice 3 [x], completion commit 976a32e, proof 7459a00 (commits 12a76d6, 72cc859, d38a942, adef96b, 976a32e, 7459a00 pushed); loop boundary slice 4.

Sources: 00-status.md Slice 3; 04-slices.md slice 3 row, Slice 3 interfaces, Witness commands Slice 3; evidence/slice-3.md (What was built, Per-corpus counts, Deviations, Rework, Lock review (C89), Invariant dispositions (C86), Reviews); evidence/tdd-slice-3.md; evidence/pm2-npm-resolve.txt.

Continue to slice 4, or what should change?
