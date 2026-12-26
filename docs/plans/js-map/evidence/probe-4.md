# Probe 4: binding dependencies to the pinned `@types/node`, and event keys per Node line (2026-10-08)

The main agent ran this probe at Gate 3 for C39, C32 and C34. Scratch files are in the session scratchpad under `c39/`.

## Setup

- **The tool package** (`c39/tool`, `npm i --ignore-scripts`): `typescript@6.0.3`, `@types/node@26.6.4`, and `types-node-22@npm:@types/node@22.20.5` and `types-node-24@npm:@types/node@24.19.1` as aliases. npm also installed `undici-types`, a dependency of `@types/node`.
- **A fake corpus** (`c39/corpus`) contains:
  - `node_modules/fakeexp/index.d.ts`, an Express-like package typed with `/// <reference types="node" />`. It imports `IncomingMessage`/`ServerResponse` from `"http"` and declares `Request extends IncomingMessage` and `Response extends ServerResponse`.
  - `src/a.ts` (TypeScript, ES imports).
  - `src/b.js` (plain JavaScript, CommonJS `require`).
- **`probe.js`** calls `ts.createProgram` with:
  - `allowJs`, `checkJs`, `noEmit`;
  - `lib: ['lib.esnext.d.ts']`, `types: ['node']`;
  - `typeRoots: [<tool>/node_modules/@types]`;
  - NodeNext module resolution, `maxNodeModuleJsDepth: 0`, `resolveJsonModule: false`.

  It prints, for each call:
  - the line number;
  - the class and name of the resolved signature's declaration, and the declaration's file;
  - `param0`, the type of the resolved (instantiated) signature's first parameter.

  The 22 and 24 runs copy the aliased package into `t22/@types/node` and `t24/@types/node` and pass that directory as `typeRoots`.

## Results with 26.6.4

```text
typings roots in program: [ 'tool/node_modules/@types/node' ]
diagnostics 0
-- a.ts
 3 handler                      -> .handler                 corpus/node_modules/fakeexp/index.d.ts
 4 req.on                       -> IncomingMessage.on       tool/node_modules/@types/node/http.d.ts  param0="data"
 5 res.write                    -> Writable.write           tool/node_modules/@types/node/stream.d.ts
 8 spawn                        -> .spawn                   tool/node_modules/@types/node/child_process.d.ts
 9 c.stdout.on                  -> Readable.on              tool/node_modules/@types/node/stream.d.ts  param0="data"
10 process.on                   -> Process.on               tool/node_modules/@types/node/process.d.ts  param0="SIGINT"
11 require                      -> Require.?                tool/node_modules/@types/node/module.d.ts
-- b.js
 4 fs.createWriteStream('p').wr -> Writable.write           tool/node_modules/@types/node/stream.d.ts
 4 fs.createWriteStream         -> .createWriteStream       tool/node_modules/@types/node/fs.d.ts
 5 exec                         -> .exec                    tool/node_modules/@types/node/child_process.d.ts
 6 cp.execSync('ls').toString   -> Buffer.toString          tool/node_modules/@types/node/buffer.d.ts
 6 cp.execSync                  -> .execSync                tool/node_modules/@types/node/child_process.d.ts
 7 fs.promises.readFile         -> .readFile                tool/node_modules/@types/node/fs/promises.d.ts
 9 http.createServer((req, res) -> Server.listen            tool/node_modules/@types/node/net.d.ts
 9 http.createServer            -> .createServer            tool/node_modules/@types/node/http.d.ts
 9 req.on                       -> IncomingMessage.on       tool/node_modules/@types/node/http.d.ts  param0="end"
 9 res.end                      -> Writable.end             tool/node_modules/@types/node/stream.d.ts
```

(The `arg0type` column and the `require` lines of `b.js` are omitted here.)

## Results with 22.20.5 and 24.19.1 (identical in both)

```text
diagnostics 0
 4 req.on                       -> Readable.on              …/stream.d.ts  arg0type="data"
 5 res.write                    -> Writable.write           …/stream.d.ts
 9 c.stdout.on                  -> Readable.on              …/stream.d.ts  arg0type="data"
10 process.on                   -> Process.on               …/process.d.ts  arg0type=Signals
 9 req.on                       -> Readable.on              …/stream.d.ts  arg0type="end"
 9 res.end                      -> Writable.end             …/stream.d.ts
```

## What it shows

1. **C39 works through `typeRoots` alone.** The dependency's `/// <reference types="node" />` and its `import … from "http"` both bind to the tool package's `@types/node` 26.6.4. The program holds exactly one typings root, with 0 diagnostics, and no `@types/node` sits beside the dependency. Through `Request extends IncomingMessage`, `req.on` and `res.write` in a callback typed only by the dependency resolve to Node declarations. These are the sites C38 marks.
2. **The event key comes from the instantiated signature.** On 26.6.4, the resolved signature's first parameter type is the literal key (`"data"`, `"end"`, `"SIGINT"`). It is not read from the argument text (C25, C32).
3. **The declaring class of an event differs between lines.** `req.on` is declared on `IncomingMessage` in 26.6.4 and on `stream.Readable` in 22.20.5 and 24.19.1. This confirms red-team-1 F1 on the pinned versions. C32's fold maps both onto one id.
4. **Signals in 22/24 come from a union-typed overload.** `process.on('SIGINT')` resolves to a parameter of type `Signals` (a union), not to a literal. The surface must expand that union into one key per member when folding 22/24 onto the 26 ids.
5. **Inherited members resolve to the base class** (C34). An HTTP `res.write`/`res.end` and `fs.createWriteStream(p).write` all resolve to `stream.Writable.write`/`.end` on every line. `server.listen` resolves to `net.Server.listen`.
6. **CommonJS is typed in `.js` files.** With `checkJs`, `require('fs')`, destructured `require('node:child_process')`, `fs.promises.readFile` and chains (`cp.execSync(…).toString`) all resolve. In a `.ts` file, `require('fs')` is untyped (no site after line 11 of `a.ts`).
7. **`require` itself resolves to `module.d.ts`'s `Require` interface.** The oracle needs an id rule for the global `require` function (C1, Gate 3).
