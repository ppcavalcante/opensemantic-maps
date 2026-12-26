# Probe 3: what the engine anchors a JS/TS point to (2026-10-08)

The main agent ran this probe for the anchoring decision (C17), on the pinned Opengrep 1.30.0 (`scan --json --timeout 0 --output-enclosing-context`). The scratch files are in the session scratchpad under `jsanchor/`. `a.ts` is a byte copy of `a.js`:

```js
const cp = require('child_process');
cp.execSync('top');                                                 // 2
function named() { cp.execSync('named'); }                          // 3
const arrow = () => { cp.execSync('arrow'); };                      // 4
server.on('request', (req, res) => { cp.execSync('callback'); });   // 5
class K { m() { cp.execSync('method'); } }                          // 6
module.exports = function () { cp.execSync('anon'); };              // 7
```

The rule is `pattern: $C.execSync(...)` with `languages: [typescript, javascript]`. The `enclosing_context` per result was:

```text
a.js 2 null
a.js 3 [{"kind": "function", "name": "named", ...}]
a.js 4 null
a.js 5 null
a.js 6 [{"kind": "function", "name": "m", ...}, {"kind": "class", "name": "K", ...}]
a.js 7 null
```

The `a.ts` lines are identical.

## What it shows

1. The engine anchors only to a `function` declaration (line 3) and a class method (line 6).
2. A const-bound arrow function (line 4), a callback passed to `on(...)` (line 5) and an anonymous function expression (line 7) get **no** enclosing context. So does top-level code (line 2).
3. In `tools/feed.py`, a `.js`/`.ts` point with no context and no `$F` falls to `scope = "package"` with no function name. `tools/compose.py` drops it (`evidence/repository-structure.md`, compose.py:43-44).

Node handlers are mostly callbacks like line 5. Without a fallback, the points inside them never reach `source-sink`.

## Not measured

An arrow function nested inside a named function, getters and setters, object-literal methods, and `export default` forms.
