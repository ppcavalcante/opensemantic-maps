<!-- sf-threat-model result, 2026-10-08, Gate 3; written by the main agent from the returned report -->
# Threat model 2: JS/TS map Gate 3

MODELED. Every in-scope boundary is accounted for, and each retained threat has a mitigation and a verification property. Four blocking findings must become design decisions before Gate 3 is approved:

1. **TJS9 (Medium, new): "the tool directory" is named two ways, and the tool's own `require` is not pinned.** Lines 48 and 65 say `<tool>/node_modules/@types/node` and `<tool>/node_modules/typescript/lib`. But `make js-tool` (line 130) installs "into `.js-tool/` (gitignored)", while `jsmap.js` lives in `tools/oracle/javascript/`. That leaves the C23 jail roots and the C24 membership roots undefined. If `jsmap.js` loads TypeScript with a bare `require('typescript')` while the tool is installed elsewhere, Node searches parent directories (`<repo>/node_modules`, `<home>/Projects/node_modules`, …). A foreign `typescript` there would run and produce every surface and oracle id. Fix: D10.
2. **TJS10 (Medium, new): how `--deps DIR` reaches module resolution is unspecified.** The deps layout is a flat `DIR/<name>/`, which is not a `node_modules` tree. NodeNext resolution from `corpus/<c>/…` never reaches `.js-deps/<c>`. C23 (the jail), C24 (exactly one `@types/node`) and C39 (binding to the pinned typings) all depend on a resolver the design does not state. A flat `<name>` directory also cannot hold two versions of one package. Fix: D11.
3. **TJS11 (Medium, new): the hand-run `npm install --package-lock-only` for pm2 is prose only.** It has no script, no argument or environment check, and no test row. T35 explicitly excludes it, and pm2's `package.json` is copied whole, including any git or tarball specs, its scripts and `overrides`. Fix: D12.
4. **TJS6 (partly closed): the in-program environment guard is only a detective check.** `NODE_OPTIONS=--require=…` runs before any line of `jsmap.js`, so exit 3 comes after the preload has already run. This is the Java TJ9→C41 lesson. The design does not require `surface_javascript.py`, `test_jsmap.py` or `feasibility-js.py` to build an allowlisted environment. T6 and T15 assert exit 3 but not "the preload never ran". Fix: D17.

---

## Scope
I modelled the design, not code. I read `03-program-design.md` (C40–C47, the module contracts, the call stack, T1–T51, Invariants), `02-architecture.md` (C3–C39), `evidence/threat-model-1.md`, `evidence/probe-4.md`, `evidence/grounding-3.md` and `evidence/impact-3.md`, plus java-map 03 C41–C52 for structure. I ran nothing and did not open the corpora.

## Entry points
- E1: corpus source files (all eight extensions), including triple-slash directives, `declare module`/`declare global`, `\u` escapes, bidi characters, string and computed keys, symlinks.
- E2: corpus config. The checker never reads it (C23). Only `make-lock.py` reads `pnpm-lock.yaml`, and only the hand step reads pm2's `package.json`.
- E3: tarball contents: member names, links, sizes, `package.json` `types`/`exports`/`typesVersions`, ambient `declare module` augmentations in dependency `.d.ts` files.
- E4: registry responses, both when the lock is made (hand step) and when `jsdeps fetch` runs.
- E5: the host: `NODE_OPTIONS` from your profile, `npm_config_*`, Homebrew's global `npmrc`, ancestor `node_modules` directories, the moving Homebrew `node`.
- E6: the tool package's own lock and its installed tree.

## Boundaries
- BJS1: registry → tool tree (`make js-tool`).
- BJS2: corpus lock + registry → `.js-deps` (`make-lock.py`, the hand step, `jsdeps.py`).
- BJS3: corpus + deps → TypeScript program (`oracle`, `anchors`).
- BJS4: anchors TSV → feed and compose join keys.
- BJS5: TSV, records and compose output → `recall.py`, humans and agents.
- BJS6: host environment → every node and npm process.
- BJS7 (new): `jsmap.js` → its own module resolution (which TypeScript and which typings it loads).

## Assets
- A1: code execution and credentials on your machine.
- A2: recall and feasibility integrity.
- A3: surface integrity.
- A4: anchors and `source-sink` integrity.
- A5: confidentiality of host files.
- A6: `make regress` completing.

## Does the design close TJS1–TJS8?
| Gate 2 threat | Status | Design text | Verifying T-row |
|---|---|---|---|
| TJS1, package manager on a corpus | **Partly closed** | C22. `jsdeps.py` is the only installer (line 98). `make-lock.py` reads both lockfiles without a package manager (line 111). | T34, T35, T30. Gaps: the hand step (TJS11) has no row, and T35 is a grep, which cannot see a process's cwd. Better phrasing: "the only npm invocation in the Makefile and `tools/` is the `js-tool` recipe, plus `make-lock.py npm-resolve`". |
| TJS2, checker file reach | **Partly closed** | `oracle` Effects (line 65): fixed options, tsconfig never read. "Three allowed roots". | T11. Gaps: the deps resolver is unspecified (TJS10). `refused-path` and `refused-read` are undefined, and "exit 1 on refused read" (line 64) conflicts with the `refused-read > 0` gate in recall (line 150). The "diagnostic codes, never message text" rule has no row. Anchors mode has no jail row. |
| TJS3, faked or moved Node sites | **Partly closed** | Line 64 (more than one `@types/node` root or a missing `lib.esnext.d.ts` → exit 1). Line 65 (membership by real path). Lock refusals (line 101). | T9, T10, T30, T34. Gaps: no negative row for a second root or a missing lib. No row for `declare-global` or `no-default-lib`. Augmentations made from deps `.d.ts` files are not counted (TJS13). The membership roots depend on TJS9. |
| TJS4, event ids from corpus text | **Closed** | Line 65 (key = literal type of the resolved signature), C25, C32. C40 percent-encodes keys. | T8, T2 (property over every event row), T3 |
| TJS5, supply chain and extraction | **Partly closed** | `jsdeps.py` (lines 101–105). `make-lock.py` uses `safe_load` with a size cap. | T30–T34, T48 (digest trap). Gaps: the URL is not bound to name and version, and duplicate names and aliases are not handled (TJS12). No row covers a redirect or non-200 response, an oversized body, cleared exec bits or the absence of `.bin`. |
| TJS6, environment | **Partly closed** | Line 44 (in-program guard). Caller example (line 67). `js-tool` "under the C27 environment". | T6, T15. They test the exit only, not that the preload never ran. Callers outside the Makefile are not required to scrub. `js-tool` sets no empty `--globalconfig`/`--userconfig`. `recall.py`'s Node check has no stated mechanism (TJS15). |
| TJS7, names, escapes, agents | **Partly closed** | C44, C47, feed contract (line 117), anchors naming (line 72). | T17, T37, T39, T13. Gaps listed below this table. |
| TJS8, attacker-controlled complexity | **Closed** | Caller obligations (line 66): `limit.py`, fixed heap and stack flags, temp file renamed on exit 0. Anchor failure is counted. | T14, T18. The `error-file` gate is wired in the call stack (line 150). |

TJS7 gaps:
- **compose escaping depends on column presence.** C44 escapes only records that carry a column. 02's Failures section says a file that fails to parse keeps the engine's anchor, which could give a JS record no column, so it would print raw. C47 says `<module>` at 1:1. The two contradict each other.
- **No compose escaping row.** T44 asserts no escaping.
- **No name-length cap.** C28's cap is in no contract and no row.
- **T13's fixture text has lost its escape.** It reads `eval(x)`, which contains no `\u` escape and cannot produce `#count unicode-escape`. It must read `\u0065val(x)`.
- **Agent packets marking corpus text as data has no owner.** This is a manual process.
- **recall's miss listing prints corpus paths unescaped.**

## Gate 2 mitigations: owners and test rows
| C-row | Owner module | Test rows | Missing |
|---|---|---|---|
| C22 | `jsdeps.py`, `make-lock.py`, Makefile | T30, T34, T35 | The hand step has no script or row (D12). |
| C23 | `jsmap.js` `oracle`/`anchors` (jailed host) | T11 | Resolver and categories (D11). Anchors-mode jail row. Diagnostics-text row. |
| C24 | `jsmap.js` `oracle`, `jsdeps check-lock`, `make-lock.py` | T9, T10, T30, T34 | Negative rows (D19). Deps augmentations (D14). Fixed tool root (D10). |
| C25 | `jsmap.js` `oracle` | T8 | — |
| C26 | `jsdeps.py`, `make-lock.py`, Makefile trap | T30–T34, T48 | URL binding and duplicate names (D13). Redirect, size cap, exec bits and `.bin` rows (D20). |
| C27 | `jsmap.js` guard, Makefile | T6, T15 | Allowlisted environment for every caller, and a preload canary (D17). The `js-tool` npm configs. |
| C28 | `feed.py`, `compose.py`, `jsmap.js` `anchors`/`oracle` | T17, T37, T39, T13 | Compose escape row, length cap, T13 text, an owner for agent packets (D18). |
| C29 | `limit.py` callers, `jsmap.js`, `recall.py` and Makefile gates | T14, T18, T48 | An explicit row: `error-file > 0` and `refused-read > 0` each fail `regress-javascript`. |
| C30 | All of the above (tool properties) | T7–T18 run on non-pinned fixture roots | T11's wording "exit 1 on the pinned-corpus gate" contradicts C30: the refusal must not depend on which corpus is being checked. |

## New threats (7 shown)
| ID | Property | Entry → mechanism | Asset | Sev. | Location | Tier |
|---|---|---|---|---|---|---|
| TJS9 | EoP, ambient authority, tampering | E5/E6 → BJS7. The two tool locations, plus a bare `require('typescript')` that searches parent directories, can load a TypeScript or `@types/node` from an ancestor `node_modules`. The jail and membership roots are relative to an undefined `<tool>`. | A1, A2, A3 | Medium | `jsmap.js` loading; `make js-tool` | decision + structural |
| TJS10 | Isolation, tampering | E3 → BJS3. The design does not say how bare specifiers reach `--deps`, so the implementer may: add parent-directory search, add `paths: {"*": …}`, or symlink into `corpus/`, which writes into the corpus. A flat `<name>` holds one version of each package. | A5, A2 | Medium | `jsmap.js` oracle resolver; `jsdeps` layout | decision + structural |
| TJS11 | EoP, supply chain | E2/E4 → BJS2. The hand step runs npm on pm2's whole `package.json`: git or GitHub specs (npm clones them, and git dependencies may be prepared), `overrides`, and the Homebrew global `npmrc`. None of this is scripted or checked. | A1, A2 | Medium | `make-lock.py` (new `npm-resolve` mode) | decision + structural |
| TJS12 | Tampering, spoofing | E2 → BJS2. Lock URLs are checked by prefix only (grounding-3: "validated against the prefix rather than derived"). A line `lodash 4.17.21 https://registry.npmjs.org/evil/-/evil-1.0.0.tgz sha512-…` taken from verdaccio's `pnpm-lock.yaml` `resolution.tarball` installs other content under the name `lodash/`. npm aliases and duplicate versions collide in `DIR/<name>`. | A2 | Medium | `jsdeps check-lock`; `make-lock.py` | structural |
| TJS13 | Tampering, noninterference | E3 → BJS3. A dependency's `.d.ts` that augments `"fs"` or `global` adds overloads, so calls resolve to its declarations. Membership by real path drops those sites silently, and C24's counts cover corpus files only. | A2 | Low | `jsmap.js` oracle counts | structural |
| TJS14 | Tampering (TSV forging), output integrity | E1/E3 → BJS5. Sites are not limited to the root files in `LIST`. Deps or non-root corpus files could emit sites, and tar member names may hold control or bidi characters (`filter="data"` allows them). | A2, A4 | Low | `jsmap.js` oracle; `jsdeps` extraction | structural |
| TJS15 | Tampering (binding) | E5/E6 → BJS5. "Node runtime equal to surface header" (call stack, line 150) has no mechanism. If `recall.py` runs `node`, it does so under your profile's environment. The `@types/node` and TypeScript versions behind the oracle are not tied to the surface. | A2, A3 | Low | `jsmap.js` oracle, `recall.py` | structural |

## Mitigations and verification properties
- **TJS9 → D10.** The verification has three parts:
  - Structural: `jsmap.js`'s only `require` or `import` targets are `node:*` and absolute paths under `--tool`.
  - Decoy: with a decoy `typescript` in a parent `node_modules` and none in the tool tree, the run exits non-zero and never loads the decoy.
  - Version: a tool tree whose TypeScript is not 6.0.3 gives exit 4 and no stdout.
- **TJS10 → D11.** Verification:
  - Allowed: a deps package importing a sibling dependency resolves inside `<deps>/node_modules`.
  - Never read: decoy packages in `<repo>/node_modules` and `<corpus parent>/node_modules`. Probes for them count `refused-path`, no site comes from them, and every path the host returned content for is under the three roots.
- **TJS11 → D12.** Verification:
  - A canary `package.json` with a `github:` dependency, a `file:` dependency and a `preinstall` marker script is refused before any process starts. A spawn recorder sees zero calls, and no marker file appears.
  - On the accepted path, npm's argv and environment equal the allowlist, and its cwd is a scratch directory outside `corpus/`.
- **TJS12 → D13.** Verification: `check-lock` exits 2 on each of these:
  - a URL that differs from the one derived from name and version;
  - a duplicate name;
  - an alias entry.

  `fetch` refuses a tarball whose `package/package.json` name or version differs from its lock line.
- **TJS13 → D14.** Verification: a deps `.d.ts` with `declare module "fs" { function readFileSync(x: 1): void }` produces no fabricated site, and the `declare-module` count goes up.
- **TJS14 → D15.** Verification: every `<file>` column in the oracle and anchors output is byte-equal to a line of `LIST`. A tarball member name holding `\n` or U+202E is refused before any write.
- **TJS15 → D16.** Verification:
  - Recall exits 4 when `#node` or `#typings` is missing or differs from the surface header.
  - `recall.py` contains no subprocess call (structural).

## Decisions the design should adopt
1. **D10.** There is one tool root. `jsmap.js` takes `--tool DIR` (resolved to its real path, required). It loads TypeScript by absolute path. It checks `ts.version === "6.0.3"` and the three `@types/node` `package.json` versions, and exits 4 on a mismatch. The jail and membership roots derive from that same real path. Fix lines 48, 65 and 130 to use one location.
2. **D11.** Layout and resolution:
   - Deps go to `.js-deps/<c>/node_modules/<name>/`, one version per name.
   - The oracle's fixed resolver handles:
     - relative specifiers, normally (inside the jail);
     - bare specifiers, against `<deps>/node_modules` and `--paths` entries only;
     - `node:` names and `@types/node`, against the tool root.
   - The resolver never searches beyond an allowed root, and nothing is ever symlinked into `corpus/`.
   - `refused-path` means a refused existence probe. It is counted and is normal.
   - `refused-read` means content was requested outside the roots. It is never served, it is counted, and it gives exit 1, which settles the contradiction between lines 64 and 150.
3. **D12.** Script the hand step as `make-lock.py npm-resolve PACKAGE_JSON`. It builds a reduced `package.json` with only `name`, `version`, `dependencies` and `optionalDependencies`. It refuses any spec that is not a semver range, before npm runs. It runs npm with:
   - an allowlisted environment;
   - empty `--userconfig` and `--globalconfig`;
   - `--registry=https://registry.npmjs.org/`;
   - `--ignore-scripts --package-lock-only --before=2026-08-24 --no-audit --no-fund`;
   - a scratch cwd.

   It writes npm's stdout and stderr to evidence.
4. **D13.** The lock URL must equal the derived `https://registry.npmjs.org/<name>/-/<basename>-<version>.tgz`. `check-lock` refuses duplicate names. `make-lock.py` refuses `npm:` aliases (or records the real name in a fifth field) and lists the dropped duplicate versions on stderr. After extraction, the package's `package.json` name and version must equal its lock line.
5. **D14.** The `declare-module`, `declare-global` and `no-default-lib` counts cover every source file not in the pinned set, deps included. Extend T9 with a deps augmentation.
6. **D15.** The oracle emits sites, `#framework` lines and `#file` lines only for root files in `LIST`. `jsdeps` refuses tar member names holding C0/C1, bidi or tab characters.
7. **D16.** The oracle prints `#node\tv26.7.0\t-\t0` and a `#typings` line with the `@types/node` and TypeScript versions. The surface gains a `# typings:` header. `recall.py` (JavaScript only) compares the two byte for byte and never runs node.
8. **D17.** Every caller builds the child environment from an allowlist and runs node by absolute path: the Makefile, `surface_javascript.py`, `test_jsmap.py` and `feasibility-js.py`. `make js-tool` also gets empty npm configs. The in-program guard stays as a second, detective check. T15 gains a `NODE_OPTIONS=--require=<canary>` case whose marker must be absent under each caller path.
9. **D18.**
   - feed and compose escape by file extension, not by column presence.
   - Every JS record carries `function_column`, with `<module>` at 1:1 when there is no span or the anchor lister failed. This supersedes 02's Failures line.
   - Set a name-length cap and test it.
   - T44 gains a name with a newline and U+202E.
   - recall escapes JS paths in its miss listing.
   - T13 must spell `\u0065val(x)`.
   - Name an owner for corpus text in agent packets: the main agent's packet template, manual tier.
10. **D19.** Add C24 negative rows: two `@types/node` roots gives exit 1; no `lib.esnext.d.ts` gives exit 1; one fixture each for `declare-global` and `no-default-lib`.
11. **D20.** Add C26 rows: a 302 or other non-200 response is refused; an oversized body is refused; no extracted file has an exec bit; there is no `.bin`. Add a regress row: `error-file > 0` and `refused-read > 0` each fail `regress-javascript`.

## Limitations
These were not tested:
- whether npm 11.19.0 prepares git dependencies under `--package-lock-only --ignore-scripts`;
- whether pm2's `package.json` has git or tarball specs;
- whether verdaccio's `pnpm-lock.yaml` has `resolution.tarball` entries;
- whether `tarfile`'s `data` filter clears owner exec bits (the design clears them separately);
- whether a parent `node_modules` exists on this host.

A correctness observation outside the threat model, not verified on v26.7.0: recent Node lines list built-ins that only exist with a prefix (`node:sqlite`, `node:test`, `node:sea`) in `builtinModules`. `'node:' + m` would then give `node:node:test`, which makes `runtime` throw and exit 1. The fix is to strip a leading `node:` before adding the prefix.

No proposed code was analysed. No receipt path was named, so no receipt was written.

## Omitted
Four low-severity threats are not shown:
- The jail admits the whole tool `node_modules` rather than only `@types/node`, `undici-types` and `typescript/lib`. A dependency's `types` field could point at a pinned file, which inflates sites.
- The `jsmap: <reason>` stderr line may carry host paths into regress logs.
- `make js-tool` reads Homebrew's global `npmrc`. Integrity hashes still hold.
- The anchors TSV is parsed by feed with no stated column or number checks.

Files:
- <repo>/docs/plans/js-map/03-program-design.md
- <repo>/docs/plans/js-map/02-architecture.md
- <repo>/docs/plans/js-map/evidence/threat-model-1.md
- <repo>/docs/plans/js-map/evidence/probe-4.md
- <repo>/docs/plans/js-map/evidence/grounding-3.md
- <repo>/docs/plans/js-map/evidence/impact-3.md
