# Probe 2: corpus candidates and the TypeScript compiler API (2026-10-08)

The main agent measured these for C7 (corpora) and for the "pinned TypeScript compiler" that C8 and C11 rely on. The scratch files are in the session scratchpad under `jscorp/`, `tsapi/` and `count.py`.

## 1. Corpus candidates

Each candidate was shallow-cloned from GitHub at its default branch on 2026-10-08. `count.py` walks the source files (`.js`, `.mjs`, `.cjs`, `.ts`, `.mts`, `.cts`, excluding `.d.ts`). It skips these directories: `node_modules`, `test`/`tests`, `__tests__`, `fixture(s)`, `dist`, `docs`, `example(s)`, `vendor`, `public` and `bench*`. It also skips `*.test.*` and `*.spec.*` files. For node-red, the walk covers `packages/node_modules/@node-red` without `editor-client`.

It counts every `require('m')`, `from 'm'` and `import('m')` where `m` (with or without `node:`) is in Node v26.7.0's `require('module').builtinModules`.

| repo | head | js files | ts files | kloc | built-in imports | modules | top modules |
|---|---|---:|---:|---:|---:|---:|---|
| npm/cli | b317f16 (2026-10-01) | 289 | 0 | 46 | 208 | 12 | path 85, fs 72, util 16, child_process 4 |
| node-red/node-red | 935b8d3 (2026-10-08, 5.0.8) | 134 | 0 | 44 | 105 | 18 | path 28, util 13, fs 13, crypto 12, child_process 5 |
| Unitech/pm2 | cd6b1b4 (2026-08-24, v7.0.4) | 176 | 0 | 31 | 220 | 21 | fs 52, path 51, child_process 28, os 26, http 7 |
| remy/nodemon | bc5990c (2026-09-12) | 29 | 0 | 3 | 34 | 8 | path 12, fs 10, child_process 4 |
| google/zx | 65fc542 (2026-08-14) | 28 | 20 | 29 | 183 | 23 | path 42, fs 30, process 21, stream 17 |
| verdaccio/verdaccio | 8e9efd1 (2026-10-08) | 64 | 404 | 30 | 166 | 16 | path 47, fs 40, stream 16, url 13, crypto 11 |
| pnpm/pnpm | 3b5af3f (2026-10-08) | 149 | 1,264 | 170 | 1,135 | 25 | path 412, fs 304, url 64, child_process 55 |

http-party/http-server (12 files, 1 kloc) was cloned too and is too small.

Notes:
- **pm2** is plain JavaScript. It has the most `child_process` imports per kloc, and it runs an HTTP server.
- **verdaccio** is TypeScript, and it is an HTTP registry built on Express 5.2.1 (`packages/{api,auth,middleware,web}/package.json`). Express's `req` extends Node's `http.IncomingMessage`.
- **pnpm** is the largest by far: 170 kloc, about 5.7 times verdaccio.
- These counts are import lines, not oracle sites. The oracle (C8) has not run on any candidate.

## 2. The TypeScript compiler API

- The installed `tsc` reports `Version 7.0.2`. On npm, `latest` is 7.0.2 (published 2026-07-08) and `next` is 7.1.0-dev.20261008.1.
- In a scratch `npm i`, `require('typescript')` at 7.0.2 has no `createProgram` (`typeof` is `undefined`).
  - Its `exports` map offers only `./lib/version.cjs` and `./unstable/*` entry points (`unstable/sync`, `unstable/async`, `unstable/ast`, …).
  - The checker runs in a native binary (`@typescript/typescript-darwin-arm64`).
- `typescript@6.0.3` (published 2026-04-16, the last 6.x) still has the classic API: `createProgram` and `getTypeChecker` are both functions.
- verdaccio's own `package.json` pins `"typescript": "7.0.2"`.

So the stable JavaScript compiler API that a surface reader and an oracle would call exists in 6.0.3, not in 7.0.2.

Not measured: whether 6.0.3 type-checks the candidate corpora without errors. Its check of `@types/node` 26.6.4 is in §3.

## 3. TypeScript 6.0.3 with `@types/node` 26.6.4

A scratch file `a.ts` imports `readFileSync` from `node:fs` and `* as cp` from `child_process`, and calls `readFileSync`, `cp.exec`, `process.stdin.on('data', …)`, `console.log(localStorage, …)` and `JSON.parse`. It was compiled with `typescript@6.0.3` `createProgram` using:
- `types: ['node']`
- `lib: ['lib.esnext.d.ts']`
- `strict`
- `skipLibCheck: false`
- `module` and `moduleResolution` NodeNext

`getPreEmitDiagnostics` printed `diagnostics 0`. For each call, `getResolvedSignature(...).declaration` gives the declaration's fully qualified name and file:

```text
readFileSync('x','utf8') -> "node:fs".readFileSync fs.d.ts
cp.exec(s) -> "node:child_process".exec child_process.d.ts
process.stdin.on('data', d =>  -> "node:net".Socket.on net.d.ts
console.log(localStorage, JSON -> console.Console.log console.d.ts
JSON.parse(s) -> JSON.parse lib.es5.d.ts
```

- `process.stdin.on('data', …)` resolves to the `on` overload declared on `net.Socket`, because `tty.ReadStream` extends `net.Socket`.
- The checker therefore names the class that declares the event overload, which is what C5's class-and-event names need.

## 4. Suppression markers in the chosen corpora (C9)

The search covered pm2 (cd6b1b4) and verdaccio (8e9efd1): every `.js`, `.ts`, `.mjs` and `.cjs` file, excluding `node_modules` and `.git`, and test files included. It used `grep -rEo` for `eslint-disable*`, `nosemgrep`, `noopengrep`, `njsscan-ignore`, `NOSONAR`, `@ts-ignore`, `@ts-expect-error`, `istanbul ignore` and `c8 ignore`. Each marker was counted with its rule list, and `<bare>` means no rule was named.

```text
== pm2
  12 eslint-disable-line <bare>
   2 istanbul ignore
== verdaccio
 171 @ts-ignore
 113 @ts-expect-error
   6 eslint-disable-next-line @typescript-eslint/no-unused-vars
   2 eslint-disable-next-line no-bitwise
   2 eslint-disable @typescript-eslint/no-var-requires
   1 eslint-disable-next-line no-unassigned-vars
   1 eslint-disable-next-line no-console
   1 eslint-disable-next-line guard-for-in
   1 eslint-disable-next-line  @typescript-eslint/no-empty-function
   1 eslint-disable no-async-promise-executor
   1 eslint-disable <bare>
   1 eslint-disable @typescript-eslint/no-unused-vars
   1 eslint-disable @typescript-eslint/explicit-member-accessibility
```

Neither corpus has a `security/<rule>` directive, `nosemgrep`, `noopengrep`, `njsscan-ignore` or `NOSONAR`.

Across all seven cloned candidates, `grep -rlE 'eslint-plugin-security|security/detect-'` outside `node_modules` finds only two npm/cli test fixtures (`browserslist` registry mocks). No candidate uses eslint-plugin-security.
