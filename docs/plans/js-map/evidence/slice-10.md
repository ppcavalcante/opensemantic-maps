# Slice 10: oracle facts (C107, C108, C111 (2), (7)(a)-(b), (8)(a)-(b), (8)(f))

## Engineering

### What was built

- **`jsmap.js oracle` prints `#fact\t<kind>\t<file>\t<name>\t<id>[,<id>…]`** (five columns, sorted with the other `#` lines, never a line number).
  - Candidates: a name is the receiver expression of a site (member call, `new` through a member, event, read and write, bracket access, and the initializer of `const {x} = recv` or the right side of `({x} = recv)`), or the callee identifier of a `call` site. Facts are made only for those names (C111 (8)(b)).
  - The name: an identifier, or a member chain of two or more segments rooted at an identifier or `this`, printed with `ts.idText` per segment (TJS24). A bare `this` is no name (Rework 1). It passes when every segment matches javascript.py's `IDENT` and is not in its `RESERVED` (both copied into jsmap.js), with `this` allowed only as the head, at most 8 segments and 256 UTF-8 bytes (TJS25, TJS30). Any other chain gets `#count\tfact-name-skipped\t<file>\t<line>`, one per name and line; an expression that is no chain (a call result, `new`, a literal) is no name and gets nothing.
  - Uses: every occurrence of the name's text in the file. That is a member chain or `this` with the same text, an identifier in an expression, or a declared name (variable, parameter, binding element, function, class, import clause, import specifier, namespace import, `import =`, shorthand property). Member names, type positions and export specifiers are not uses. The target of `name = expr` holds the type of `expr`.
  - `receiver`: each use's type gives its owner chain. `null` and `undefined` are stripped from a union, and any other union gives the owners common to its members. A non-union type is taken apparent and walked breadth first through intersections and base types (C63's order). An owner is a pinned type's id (the id rule's `ofSymbol`) that has at least one surface row under it, `events.InternalEventEmitter` excepted (C32: the id rule never builds an id on it). A module object's owner is its module (Rework 1): `declare module "node:child_process"` gives `child_process`, and a `namespace path` its module exports with `export = path` gives `path`; a class, function, interface, enum or variable merged with a namespace (`stream.Stream`, `events.EventEmitter`) keeps its own id. The fact is the first use's chain filtered to the owners every use shares; no fact when any use gives none.
  - `call`: every use resolves to one id, and that id is a surface id. A callee use takes its site's id; any other use takes the id of its type's symbol when that symbol is pinned.
  - Heads: no fact when any use's head identifier is a global or one of the Node module bindings build/lang/javascript.py's forms match (Rework 1, C116). A global is a non-alias symbol with a pinned declaration. The bindings are: any import of a built-in module; a variable initialized by `require` of a built-in (`_ns_guard`), which also covers `import x = require(…)` (probe below); `{ a: x }` destructured from such a call; and one `.name` step, `x = require(…).a`, or `x = m.a` and `{ a: x } = m` with `m` bound by a namespace or default import, `import m = require(…)` or `m = require(…)` (`_destructured(…, alias=True)`, `_bound_maker`). An element access (`cp['spawn']`), a longer chain (`fs.promises.readFile`) and an alias of a binding (`p = path`, `cp2 = cp`) are not bindings: the map's forms do not reach them, and they get facts. `this` is neither.
  - The jsmap.js header lists the line and the `fact-name-skipped` category.
- **`basic/expected.tsv`** gains six `#fact` lines and nothing else: `c` (`child_process.ChildProcessWithoutNullStreams`), `c.stdout` (`stream.Readable`), `req` and `res` in `a.ts` (`http.IncomingMessage,stream.Readable`; `http.ServerResponse,stream.Writable`), and the same `req` and `res` in `b.js`. Each was checked by hand against `basic/src` and `basic/surface.txt`. `b.js`'s `fs`, `cp`, `exec` and `http` are `require` bindings and get none.
- **`feasibility-js.py`**: `read_oracle` skips a `#fact` line before its 4-column check. `fact-name-skipped` was already only counted, never printed.
- **Tests.**
  - `test_jsmap.Facts`: T90, T90b, T90c (two tests: the predicate and heads, the tab path), T90d, T91. The fixtures are `tests/javascript/oracle/facts/src/`, read against the committed surface.
  - `test_feasibility_javascript.Measurement`: T92, on T50's corpora and T50's literal lines, now one module list `T50_LINES` that both tests read.

### Judgement calls and deviations

1. **A bare `this` is no name** (Rework 1 finding 4; the first version accepted it, and neither corpus printed one).
2. **Node module bindings.** After reading pm2's first output, the first version widened the head rule to any alias or member chain of a binding, because `lib/TreeKill.js:4-5` `var spawn = childProcess.spawn; var exec = childProcess.exec` had got call facts. Code review found that rule too wide: it also dropped `lib/God/ActionMethods.js:18` `var p = path;`, whose `:794` `p.basename(…)` is a round 2 miss (`path.basename … 794 require no-result`). Rework 1 narrowed it to the forms javascript.py emits (above), red first, with `pred.js` lines 6-15 as cases that must get facts. TreeKill's two bindings are one `.name` step from `childProcess = require('child_process')` and still get none, so **pm2 prints 0 `call` facts**. C116 (user, Gate 4) changed witness (2) to ask for call facts on verdaccio only.
3. **T90c's tab path.** The oracle has no tab-path category of its own. A tab in a LIST line, or in a file the program reaches, is already fatal (T57, exit 1, nothing on stdout). TJS29 (5)'s `#count refused-path` is `corpus.py files --refused`'s line, and the test checks both halves: corpus.py refuses the name and the oracle never lists it, and the oracle given the name exits 1. Its red was not observed (tdd-slice-10.md).
4. **T90d's red** was observed by a temporary mutation (a union's owners as the union of its members' chains), because T90's cycle had already written the intersection.
5. **T90's first green** carried the call kind, the predicate and the head rule. They were removed before the cycle was recorded and added back in T90b, T90c and T91, each red first.

### Limits

- **Slice 9's hash-pinned witness no longer holds at HEAD.** Slice 9's block (2) checks `script sha256:` and `git diff --exit-code "$H" HEAD -- docs/plans/js-map/evidence/feasibility-js.py`, and this slice must edit that file (C111 (2)). The new hash and run base are slice 12's (C111 (4)). No test or Makefile target reads the pin (`grep -rln "script sha256" tools build tests Makefile` prints nothing).
- **Facts are by text, per file.** A name declared twice in a file with types that share no owner gets none. For example, `packages/store/src/storage.ts`'s two `localStorageWriteStream` declarations (lines 466 and 1507) give no fact, and 5 class D misses stay unreached. `this` chains intersect across the file's classes.
- **Built-in owners get facts too.** A name typed `string`, an array, a `Map` or a `Buffer` gets a chain under `globalThis.String`, `globalThis.Array` and so on. Counted by a nearest owner among 14 common built-ins: pm2 132 of 185 receiver facts, verdaccio 345 of 475. The builder leaves built-in ids out through `--built-ins` (C111 (8)(b), (e)).
- **A `\u`-escaped identifier** gets its cooked `idText`, which the source text does not hold. Neither corpus has one (`unicode-escape` 0 and 0).
- **The projection below is arithmetic on line text, not a scan.** Slice 11's diagnostic scan measures what the overlay's rules hit (C111 (8)(f)).

### Checks run

- Per cycle, single test or single class, e.g. `JS_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_jsmap.Facts` (tdd-slice-10.md).
- `JS_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_jsmap`: 70 tests OK (27 s), after Rework 1's last change.
- `JS_REQUIRED=1 .venv/bin/python -m unittest tests.tools.test_feasibility_javascript`: 7 tests OK (371 s) before Rework 1; after it, the `Measurement` class (T50, T92) OK.
- `node --check tools/oracle/javascript/jsmap.js`.
- Not run here: block (1), `make js-test`, `make check`, `make regress`. The main agent runs them after code review, because the machine is shared.

### Rework 1 (code review FIX FIRST; C116)

1. MAJOR, the head rule: narrowed to the bindings javascript.py's forms reach (What was built, Heads; judgement call 2). Evidence for `import x = require(…)`: a probe rule built from `javascript._ns_guard()` with `$M.readFileSync(...)` matched `fs.readFileSync('a')` after `import fs = require('fs')` as it matched the `const fs = require('fs')` and `import * as fs from 'fs'` files. A probe of `_destructured("spawn", "$M", True)` under `_ns_guard` matched `s1('x')` (`const s1 = cp.spawn`) and `s3('x')` (`const { spawn: s3 } = cp`) and not `s2('x')` (`cp['spawn']`) or `cp2.spawn('x')` (`const cp2 = cp`). `pred.js` lines 6-15 are now T90c cases that must get facts: `p` (`path`), `rf` (`fs/promises.readFile`), `s` (`child_process.spawn`), `cp2` (`child_process`). `cp2` and `p` needed a module object's owner (What was built, `receiver`).
2. MINOR: T90b passes an 8-segment chain (`skip.ts` line 5) and T90c a 256-byte chain (`pred.ts` line 19); each was shown red by mutating `<=` to `<`.
3. MINOR: T90c's tab-path test shown red by two mutations: corpus.py's printable check removed, and jsmap.js's two control-character refusals removed.
4. NIT: a bare `this` is no name (`more.ts` line 10, T90).
5. Wording: this file and jsmap.js's facts header state the measured rule, not "every alias and member chain".

Every witness block was rerun after Rework 1 (transcripts below are the rerun's).

## Witness

### (2) facts on both corpora

Slice 3's block (2) as written, then block (2)'s four counts, run with `bash -x` (`unset NODE_OPTIONS`, `set -o pipefail`, `PY=.venv/bin/python`, `NODE_BIN` from the Makefile).

**Result: PASS (C116: call facts on verdaccio only).** Both oracles exit 0, `error-file` 0, `refused-read` 0, `#node`/`#typings` 2, verdaccio `#framework` 121, verdaccio `#unresolved @verdaccio/` 0, receiver facts 185 and 475, call facts pm2 0 and verdaccio 15.

pm2 facts: receiver 185, call 0
verdaccio facts: receiver 475, call 15

`fact-name-skipped`: 0 on both corpora. Files with a fact: pm2 52 of 83 listed, verdaccio 124 of 278. Output sha256 after Rework 1: pm2 `d1e405d6…f060`, verdaccio `eba9e316…b221` (verdaccio byte-identical to the first version's output; pm2 gained one line, `#fact\treceiver\tlib/God/ActionMethods.js\tp\tpath`).

```text
+ unset NODE_OPTIONS
+ set -o pipefail
+ cd <repo>
+ PY=.venv/bin/python
++ sed -n 's/^NODE_BIN := //p' Makefile
+ NODE_BIN=/opt/homebrew/Cellar/node/26.7.0/bin
+ echo NODE_BIN=/opt/homebrew/Cellar/node/26.7.0/bin
NODE_BIN=/opt/homebrew/Cellar/node/26.7.0/bin
+ for c in pm2 verdaccio
+ tools/fetch-corpus.sh pm2
  pm2: verified at cd6b1b4c592117212d7349d6932288613f336c15
+ .venv/bin/python tools/corpus.py files pm2 --refused scan-results/js-map/pm2.refused.tsv
++ mktemp -d
++ '[' pm2 = verdaccio ']'
+ env -i PATH=/opt/homebrew/Cellar/node/26.7.0/bin:/usr/bin:/bin HOME=<scratch>/tmp.6zRQcKJRdt LANG=C.UTF-8 .venv/bin/python tools/limit.py --seconds 1800 -- /opt/homebrew/Cellar/node/26.7.0/bin/node --max-old-space-size=4096 --stack-size=4000 tools/oracle/javascript/jsmap.js oracle --tool tools/oracle/javascript --surface coverage/javascript-api-surface.txt --root corpus/pm2 --files scan-results/js-map/pm2.files --deps .js-deps/pm2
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
+ env -i PATH=/opt/homebrew/Cellar/node/26.7.0/bin:/usr/bin:/bin HOME=<scratch>/tmp.KTza1oPwHt LANG=C.UTF-8 .venv/bin/python tools/limit.py --seconds 1800 -- /opt/homebrew/Cellar/node/26.7.0/bin/node --max-old-space-size=4096 --stack-size=4000 tools/oracle/javascript/jsmap.js oracle --tool tools/oracle/javascript --surface coverage/javascript-api-surface.txt --root corpus/verdaccio --files scan-results/js-map/verdaccio.files --deps .js-deps/verdaccio --paths tools/oracle/javascript/paths/verdaccio.json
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
121
++ printf '^#unresolved\t@verdaccio/'
+ grep -c '^#unresolved	@verdaccio/' scan-results/js-map/verdaccio.oracle.tsv
0
+ for c in pm2 verdaccio
++ printf '^#fact\treceiver\t'
+ grep -c '^#fact	receiver	' scan-results/js-map/pm2.oracle.tsv
185
++ printf '^#fact\tcall\t'
+ grep -c '^#fact	call	' scan-results/js-map/pm2.oracle.tsv
0
+ for c in pm2 verdaccio
++ printf '^#fact\treceiver\t'
+ grep -c '^#fact	receiver	' scan-results/js-map/verdaccio.oracle.tsv
475
++ printf '^#fact\tcall\t'
+ grep -c '^#fact	call	' scan-results/js-map/verdaccio.oracle.tsv
15
```

### (3) class A–E coverage and the projected ceiling

Method (C111 (8)(a)). Entries are the committed surface's ids minus the 2,053 built-in ids of slice-9.md, which equal `scan-results/js-map/feasibility/built-in-ids.txt` (`diff -q`). A receiver fact selects, for a site's member `m` (the id's last name, `event:<k>` for an event), the first owner `o` on its chain with `o.m` among the entries. A call fact selects its one id, for a `call` site.
- A site of round 2's deciding set (`scan-results/js-map/round2/<c>.sites.tsv`: not `framework`, not built in) that round 2 missed counts as having a fact when a fact of its file selects its id, and the site's line holds the fact's name as the receiver: `name.m`, `name?.m` or `name['m']`, or for an event `name.<subscribe method>`; for a call fact, `name(`.
- The projection is `(admitted + misses with a fact) / deciding` over all misses, the two F sites included. Over A–E alone verdaccio is 96.25% (770/800).
- The looser count, with a selecting fact anywhere in the file, is printed beside it.
- verdaccio's classes are rebuilt from feasibility-2.md's per-id table and reproduce its counts exactly (A 71, B 19, C 3, D 40, E 5, F 6, G 3, H 1):
  - D: `dropped`.
  - Among `no-result`: B is `fs/promises.*` and `Buffer.toString`.
  - C is the `require` call and `execFile.__promisify__`.
  - E is `NodeJS.WriteStream.write` and `NodeJS.ReadStream.isTTY`.
  - F is `gc`, `url.URL.protocol` and `IncomingHttpHeaders.host` on a `['host']` line.
  - G is the `process` and `console` reads.
  - H is the `require` read.
  - A is the rest.

verdaccio class A with a fact: 67/71
verdaccio class B with a fact: 14/19
verdaccio class C with a fact: 3/3
verdaccio class D with a fact: 29/40
verdaccio class E with a fact: 5/5
pm2 projected deciding ceiling with overlay: 97.91% (2387/2438)
verdaccio projected deciding ceiling with overlay: 96.50% (772/800)

Every A–E miss no fact reaches was read on its corpus line:
- A 4:
  - `packages/api/src/stage.ts:179` `cryptoUtils.createTarballHash().update(tarball).digest('hex')` ×2: a chain on a call result, which is no name.
  - `packages/auth/src/auth.ts:532` and `:794` `const { authorization } = req.headers`: a fact on `req.headers` selects the id, but the line is a destructuring, not `name.m`. This is the looser count's 2.
- B 5: `packages/plugins/htpasswd/src/crypt3.ts:24-36` `randomBytes(n).toString('base64')`: a call result.
- D 11:
  - `packages/store/src/storage.ts:413`, `:486`, `:492` ×2 and `:505` ×2: `.on(` on a continuation line. The receiver is on an earlier line, and these are the looser count's 6.
  - `storage.ts:1511`, `:1526` ×2 and `:1560` ×2 on `localStorageWriteStream`, which has no fact (Limits).

A sample of the reached sites, read: `this.context.stderr.write` and `this.context.stdout.write` (A, Clipanion's context typed `Writable`); `req.socket.localPort`; `options.abort.signal.removeEventListener`; `await unlinkPromise(src)` (B, `local-fs.ts:53`); `run(cmd, args, …)` with `run = promisify(execFile)` (C, `env-info.ts:14`); `output.write` and `input.isTTY` (E, `base.ts`). The 15 verdaccio call facts are the 11 `local-storage` `*Promise` and `readFile` bindings imported from project files, 3 `createRequire` results (`requireModule` ×2, `vite.config.mjs`'s local `require`) and `run`.

Transcript of the projection (output indented two spaces, so that each witness line above appears once):

```text
  pm2 facts: receiver 185, call 0
  pm2 deciding: 2438 sites, 2354 admitted, 84 misses
  pm2 projected deciding ceiling with overlay: 97.91% (2387/2438)
  pm2 looser projection (a selecting fact anywhere in the file): 98.07% (2391/2438)
  verdaccio facts: receiver 475, call 15
  verdaccio deciding: 800 sites, 652 admitted, 148 misses
  verdaccio class A misses: 71
  verdaccio class B misses: 19
  verdaccio class C misses: 3
  verdaccio class D misses: 40
  verdaccio class E misses: 5
  verdaccio class F misses: 6
  verdaccio class G misses: 3
  verdaccio class H misses: 1
  verdaccio class A with a fact: 67/71
  verdaccio class B with a fact: 14/19
  verdaccio class C with a fact: 3/3
  verdaccio class D with a fact: 29/40
  verdaccio class E with a fact: 5/5
  verdaccio class F with a fact (recorded limit, C110): 2/6
  verdaccio class G with a fact (recorded limit, C110): 0/3
  verdaccio class H with a fact (recorded limit, C110): 0/1
  verdaccio classes A-E with a selecting fact anywhere in the file (looser): A 69/71, B 14/19, C 3/3, D 35/40, E 5/5
  verdaccio projected deciding ceiling with overlay: 96.50% (772/800)
  verdaccio looser projection (a selecting fact anywhere in the file): 97.50% (780/800)
```

The projection script, kept in the session scratchpad (`fact_projection.py`), run with `.venv/bin/python`:

```python
"""js-map slice 10 witness (3): for round 2's deciding misses, whether a `#fact`
line of slice 10's oracle output selects the site's id under C111 (8)(a), and
the projected deciding ceiling with overlay. Arithmetic only, no scan.

Inputs (read only): scan-results/js-map/round2/<c>.sites.tsv (round 2's sites:
id, form, file, line, oracle class, status, shape), the built-in ids of slice-9.md
(scan-results/js-map/feasibility/built-in-ids.txt, the same list), the committed
surface, scan-results/js-map/<c>.oracle.tsv (slice 10's oracle) and corpus/<c>.

C111 (8)(a): entries are every surface id not built in. A receiver fact selects,
for a site's member m (the id's last name; `event:<k>` for an event), the first
owner o on its chain with `o.m` among the entries; a call fact selects its id.
A site "has a fact" when a fact of its file selects its id AND the site's line
holds the fact's name as the member's receiver (`name.m`, `name?.m`,
`name['m']`; for an event, `name.<subscribe method>`) or, for a call fact,
`name(`. The looser count (a selecting fact anywhere in the file) is printed
beside it.
"""
import collections, pathlib, re, sys, urllib.parse

ROOT = pathlib.Path("<repo>")
SUBSCRIBE = ("on", "once", "addListener", "prependListener", "prependOnceListener")

surface = {l.split("\t")[0] for l in (ROOT / "coverage/javascript-api-surface.txt").read_text().splitlines()
           if l and not l.startswith("#")}
builtins = set((ROOT / "scan-results/js-map/feasibility/built-in-ids.txt").read_text().split())
entries = surface - builtins


def facts_of(c):
    out = collections.defaultdict(list)          # file -> [(kind, name, [ids])]
    kinds = collections.Counter()
    for line in (ROOT / f"scan-results/js-map/{c}.oracle.tsv").read_text().splitlines():
        f = line.split("\t")
        if f[0] == "#fact":
            out[f[2]].append((f[1], f[3], f[4].split(",")))
            kinds[f[1]] += 1
    return out, kinds


def select(chain, member):
    for o in chain:
        if f"{o}.{member}" in entries:
            return f"{o}.{member}"
    return None


def on_line(text, kind, name, member, form):
    segs = r"(?:\?\.|\.)".join(re.escape(s) for s in name.split("."))
    head = r"(?<![\w$.])" + segs
    if kind == "call":
        return re.search(head + r"\s*(?:\?\.)?\(", text) is not None
    if form == "event":
        names = SUBSCRIBE
    else:
        names = (urllib.parse.unquote(member),)
    alt = "|".join(re.escape(n) for n in names)
    return re.search(head + r"\s*(?:\?\.|\.)\s*(?:" + alt + r")\b", text) is not None or \
        re.search(head + r"\s*(?:\?\.)?\[\s*['\"](?:" + alt + r")['\"]", text) is not None


def has_fact(site, facts, lines):
    sid, form, file, line = site[0], site[1], site[2], int(site[3])
    member = sid.rsplit(".", 1)[1]
    text = lines(file)[line - 1] if line - 1 < len(lines(file)) else ""
    strict = loose = False
    for kind, name, ids in facts.get(file, []):
        if kind == "receiver":
            hit = select(ids, member) == sid
        else:
            hit = form == "call" and ids == [sid]
        if hit:
            loose = True
            if on_line(text, kind, name, member, form):
                strict = True
    return strict, loose


def verdaccio_class(site, text):
    sid, form, status = site[0], site[1], site[5]
    if status == "dropped":
        return "D"
    if sid == "globalThis.Buffer.toString" or sid.startswith("fs/promises."):
        return "B"
    if (sid == "globalThis.require" and form == "call") or sid == "child_process.execFile.__promisify__":
        return "C"
    if sid in ("globalThis.NodeJS.WriteStream.write", "globalThis.NodeJS.ReadStream.isTTY"):
        return "E"
    if sid in ("globalThis.gc", "url.URL.protocol") or (sid == "http.IncomingHttpHeaders.host" and "['host']" in text):
        return "F"
    if form == "read" and sid in ("globalThis.process", "globalThis.console"):
        return "G"
    if sid == "globalThis.require" and form == "read":
        return "H"
    return "A"


def main():
    for c in ("pm2", "verdaccio"):
        facts, kinds = facts_of(c)
        cache = {}

        def lines(file):
            if file not in cache:
                cache[file] = (ROOT / "corpus" / c / file).read_text(encoding="utf-8", errors="replace").split("\n")
            return cache[file]
        rows = [l.split("\t") for l in (ROOT / f"scan-results/js-map/round2/{c}.sites.tsv").read_text().splitlines() if l]
        deciding = [r for r in rows if r[4] != "framework" and r[0] not in builtins]
        admitted = sum(r[5] == "admitted" for r in deciding)
        misses = [r for r in deciding if r[5] != "admitted"]
        reached = loose = 0
        per = collections.defaultdict(lambda: [0, 0, 0])      # class -> [with fact, loose, misses]
        for r in misses:
            s, l = has_fact(r, facts, lines)
            reached += s
            loose += l
            if c == "verdaccio":
                k = verdaccio_class(r, lines(r[2])[int(r[3]) - 1])
                per[k][0] += s
                per[k][1] += l
                per[k][2] += 1
        print(f"{c} facts: receiver {kinds['receiver']}, call {kinds['call']}")
        print(f"{c} deciding: {len(deciding)} sites, {admitted} admitted, {len(misses)} misses")
        if c == "verdaccio":
            for k in sorted(per):
                print(f"verdaccio class {k} misses: {per[k][2]}")
            for k in "ABCDE":
                print(f"verdaccio class {k} with a fact: {per[k][0]}/{per[k][2]}")
            for k in "FGH":
                print(f"verdaccio class {k} with a fact (recorded limit, C110): {per[k][0]}/{per[k][2]}")
            print(f"verdaccio classes A-E with a selecting fact anywhere in the file (looser): "
                  + ", ".join(f"{k} {per[k][1]}/{per[k][2]}" for k in "ABCDE"))
        n = admitted + reached
        print(f"{c} projected deciding ceiling with overlay: {100 * n / len(deciding):.2f}% ({n}/{len(deciding)})")
        nl = admitted + loose
        print(f"{c} looser projection (a selecting fact anywhere in the file): {100 * nl / len(deciding):.2f}% ({nl}/{len(deciding)})")


if __name__ == "__main__":
    sys.exit(main())
```

### (4) nothing else in the oracle moved (C111 (8)(f))

**Result: PASS.** Both corpora's lines other than `#fact` and `fact-name-skipped` equal round 2's oracle outputs (`same=0` twice; sha256 of round 2's files as C111 (8)(f) names them). `basic/expected.tsv` changed, since slice 9's last evidence commit (`cacdc98`), only by added `#fact` lines: 6 changed lines, 0 of them other than `+#fact`. The transcript was run after commit 62e5ed3.

```text
+ unset NODE_OPTIONS
+ set -o pipefail
+ cd <repo>
+ shasum -a 256 scan-results/js-map/round2/pm2.oracle.tsv scan-results/js-map/round2/verdaccio.oracle.tsv
3ce8903deca91de8318c163b8b06ff27d57d5313353d3b3ce31c43ca1ca1d313  scan-results/js-map/round2/pm2.oracle.tsv
ee09c587a95b6a01e33ae962c2f2c8e52a6158f88ffecdd07037a31c7fbe9948  scan-results/js-map/round2/verdaccio.oracle.tsv
+ for c in pm2 verdaccio
+ diff /dev/fd/63 scan-results/js-map/round2/pm2.oracle.tsv
+++ printf '^#(fact\t|count\tfact-name-skipped\t)'
++ grep -vE '^#(fact	|count	fact-name-skipped	)' scan-results/js-map/pm2.oracle.tsv
+ echo 'pm2 same=0'
pm2 same=0
+ for c in pm2 verdaccio
+ diff /dev/fd/63 scan-results/js-map/round2/verdaccio.oracle.tsv
+++ printf '^#(fact\t|count\tfact-name-skipped\t)'
++ grep -vE '^#(fact	|count	fact-name-skipped	)' scan-results/js-map/verdaccio.oracle.tsv
+ echo 'verdaccio same=0'
verdaccio same=0
++ git log -n1 --format=%H -- docs/plans/js-map/evidence/slice-9.md
+ grep -E '^[-+][^-+]'
++ printf '^\\+#fact\t'
+ grep -cvE '^\+#fact	'
+ git diff cacdc98018c0dd39c1dd4c184b557ed6251632c2 HEAD -- tests/javascript/oracle/basic/expected.tsv
0
```

## Reviews

- code-review round 1 (0ecbe40..4c8963f): FIX FIRST. One MAJOR: the head rule dropped facts for aliases the map's forms do not reach (pm2 `lib/God/ActionMethods.js:18` `var p = path`). Two MINOR: the length limits were tested only from the refusing side, and the tab-path test was never red. One NIT: a bare `this` was a name. One convention breach: the doc claims went beyond what was measured. All settled in 0069cdd (Rework 1).
- security (0ecbe40..4c8963f): CLEAR. TJS24 (4), TJS25, TJS29 (5) and TJS30 (1) were confirmed in the code (Manual tier). Notes for slice 11: an escaped name (`$X`) prints decoded as `$X`, so T95's `$X` and `$FN` cases matter. A fact name written with escapes may not match the source text as written; this is a recall loss, not a forgery.
- code-review round 2 (4c8963f..0069cdd): SHIP. All five findings are settled.

## Limits carried forward

1. One `.name` step counts as reached even for a non-member variable id that javascript.py reaches only by destructuring (`_alias_ok`, build/lang/javascript.py:848-855). So `const k = crypto.constants; k.DH_CHECK_P_NOT_PRIME` would get neither a fact nor a map point. This was found by code review round 2, by inspection; it was not run. Neither corpus has the shape: a grep for `= … .constants` aliases prints nothing.
2. The `reached` branches `x = require(…).a`, `{ a: x } = m` and `import x = require(…)` are backed by the probes recorded above, not by a negative fixture case. If one of them broke, the result would be extra facts that duplicate map points, not lost recall.

## Witness (1), run by the main agent after code review

The first run, at 80f346b, gave exit=2: T35 (`test_JS_T35_no_package_manager_but_js_tool_and_npm_resolve`) FAILED. Its assertion is that `jsmap.js` must not contain the text `child_process` ("the oracle starts no process"), and Rework 1 had added a comment naming `node:child_process`. Commit 7065546 rewords that comment to `node:<name>`; no code changed. After that, `node --check` passed and `tests.tools.test_jsdeps.NoPackageManager` passed on its own.

Rerun at 7065546, `make js-test 2>&1 | tee /tmp/js-test.txt`:
- exit=0 (real 817.49 s)
- `Ran 141 tests in 460.716s` / `OK`; `Ran 106 tests in 356.496s` / `OK (skipped=1)`; the OK-line grep prints 2
- the skipped/FAIL/ERROR grep prints 0
- among the ok rows: test_JS_T90_ test_JS_T90b_ test_JS_T90c_ test_JS_T90d_ test_JS_T91_ test_JS_T92_

## QA

- qa (sf-verification, 0ecbe40..118a172): VERIFIED. Witness blocks (1)–(4) were checked, and (2)–(4) were rerun read-only with the same results. The projection script, rerun, gives the recorded transcript byte for byte. 7065546 changes comments only.
- Noted by QA: C111 (8)(f) abbreviates verdaccio.sites.tsv's sha256 as `d70c73dc…cd3`, but the file ends `…4cc8d3`. The file is identical to the round 2 run's `feasibility/verdaccio.sites.tsv`, so the abbreviation in the plan text is a typo, not drift. It is carried to the next Gate 4 update; slice 11 checks the file against the full hash.

- user: slice 10 accepted on 2026-10-13 ("continue" at the slice 10 presentation), with the Limits and the QA note as recorded here.
