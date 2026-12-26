# Probe 1: how the pinned engine matches JavaScript and TypeScript (2026-10-08)

The main agent ran this probe for C3 and C5, on the pinned Opengrep 1.30.0 at `<home>/Projects/opengrep/bin/opengrep` (`scan --json --timeout 0`). The scratch files are in the session scratchpad under `jsprobe/`.

## Input

`a.ts` (TypeScript); `a.js` is the same file with the type annotations and the `ChildProcess` import removed:

```ts
import { exec, ChildProcess, spawn } from 'child_process';   // 1
import * as fs from 'node:fs';                               // 2
const cp = require('child_process');                         // 3
function f(x: string, p: ChildProcess) {                     // 4
  exec(x);                                                   // 5
  cp.exec(x);                                                // 6
  p.kill();                                                  // 7
  const q = spawn(x);                                        // 8
  q.kill();                                                  // 9
  fs.readFileSync(x);                                        // 10
  process.stdin.on('data', (d) => {});                       // 11
}
```

The rules:

| id | languages | pattern |
|---|---|---|
| `exec-import` | typescript, javascript | either `import { exec } from 'child_process'; ... exec(...);`, or `require('child_process').exec(...)` |
| `kill-typed` | typescript | `($P: ChildProcess).kill()` |
| `readfile` | typescript, javascript | `import * as $FS from 'node:fs'; ... $FS.readFileSync(...)` |
| `data-event` | typescript, javascript | `process.stdin.on('data', ...)` |

## Observed results

```text
a.js 1 exec-import
a.js 2 readfile
a.js 11 data-event
a.ts 1 exec-import
a.ts 2 readfile
a.ts 7 kill-typed
a.ts 11 data-event
errors []
```

## What it shows

1. **Import-scoped patterns match in both languages.** An import pattern followed by `...` and a call matches, and the match is reported from the import line (1 and 2), not from the call line.
2. **Event subscriptions match by their string** in both languages (`process.stdin.on('data', ...)`, line 11).
3. **Typed metavariables see written types only.** `($P: ChildProcess).kill()` matches the annotated parameter `p` (line 7). It does not match `q`, whose type is only inferred from `spawn(x)` (line 9). This is the same limit measured for Go and Python (ENGINE-NOTES §9, §9a).
4. **A CommonJS alias is not matched by the inline `require(...)` form.** `const cp = require('child_process'); cp.exec(x)` (line 6) gave no point for `require('child_process').exec(...)`. CommonJS needs its own pattern shape.
5. **One rule can list both languages.** `languages: [typescript, javascript]` runs on both files.

## Not measured

Re-exports, default imports, `import()` expressions, destructured `require`, namespace member chains such as `fs.promises.readFile`, and the report line when the rule has `focus-metavariable`. These are left to Gate 3 and to the tracer slice.
