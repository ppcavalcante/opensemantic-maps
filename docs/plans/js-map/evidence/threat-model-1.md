<!-- sf-threat-model result, 2026-10-08, Gate 2; written by the main agent from the returned report (the agent has no write tool) -->
# Threat model 1: JS/TS map Gate 2

MODELED. Every boundary in scope is covered, and each threat below has a concrete mitigation and an observable verification property. The draft `02-architecture.md` does not adopt these mitigations yet. Four blocking findings must become design decisions before Gate 2 is approved:
1. **TJS1, Critical: "`--ignore-scripts`" is not containment for the corpus installs.** C18 leaves two things open: how pm2's lock is produced and which tool reads verdaccio's `pnpm-lock.yaml`. Running a package manager inside a corpus has execution and leak paths that `--ignore-scripts` does not close:
   - pnpm runs `.pnpmfile.cjs` hooks.
   - corepack downloads and runs whatever pnpm version the corpus's `packageManager` field names.
   - A corpus `.npmrc` can point the registry at another host and expand `${ENV}` into its auth token, sending your secrets there.
   - `npx` and `.bin` resolve to corpus-installed binaries.
   Fix (D1): no package manager ever runs on a corpus directory. `tools/jsdeps.py` fetches and extracts tarballs itself.
2. **TJS2, High: the checker's file reach is unbounded.** The oracle's fixed options and file access are not specified anywhere. A corpus tsconfig (`extends`, `paths`, `typeRoots`, `files`/`include` with `../`), triple-slash `reference path`, absolute imports, symlinks and the `node_modules` walk-up past the corpus root all pull host files into the program. Fix (D2): fixed options set in code, the corpus tsconfig never read, and a jailed CompilerHost.
3. **TJS3, High: the corpus can fake or move Node sites.** verdaccio's lock very likely carries its own `@types/node`. On top of that, `declare module 'node:fs'` augmentations and `/// <reference no-default-lib="true"/>` change which declarations calls resolve to. probe-2 names declarations by fully qualified name (`"node:fs".readFileSync`), which a corpus file can copy exactly. Fix (D3): a site counts only if its declaration file's real path is inside the pinned typings or TypeScript's lib directory, and the program holds exactly one `@types/node`.
4. **TJS4, Medium: event ids could come from corpus text.** C5 builds event ids from the typings, but the oracle side is not specified. If the oracle took the event from the call's argument, pm2's custom `EventEmitter` events would give ids not in the surface, which `recall.py` treats as fatal. Tabs or newlines in an event string would also break the TSV. Fix (D4): the event comes from the resolved overload's literal type only.

---

## Scope
I modelled the design, not code. I read `02-architecture.md` (C3–C21, Program behavior, Fit, Flow, Constraints, External), probe-2, probe-3, and java-map `threat-model-1.md` for structure. I did not run npm, node or any corpus code, and I did not open the corpora or the host shell profile.

## Actors
- **Untrusted:** the pm2 and verdaccio upstreams; the publishers of every package in their dependency trees; the author of any repository the oracle or anchor lister is pointed at.
- **Pinned, partly trusted:** the npm registry; the publishers of `typescript@6.0.3` and `@types/node` 22.20.5/24.19.1/26.6.4; Homebrew's node v26.7.0 and npm 11.19.0.
- **Trusted:** you, running as your own user; the committed locks once reviewed.
- **Trusted but open to injection:** humans and LLM agents reading the oracle TSV, records and `source-sink` lists.

## Entry points
- E1: corpus source files (`.js .mjs .cjs .jsx .ts .mts .cts .tsx`), including triple-slash directives, `declare module`/`declare global`, Unicode escapes in identifiers, bidi characters, string and computed object keys, and symlinks.
- E2: corpus config files: `tsconfig*.json`, `jsconfig.json`, `.npmrc`, `.pnpmfile.cjs`, `pnpm-workspace.yaml`, the `packageManager` field, `package.json` (scripts, git/tarball/`file:`/`workspace:` dependencies), and `pnpm-lock.yaml` (YAML from the corpus).
- E3: package tarballs: `.d.ts`/`.js`, `package.json` `types`/`typesVersions`/`exports`, paths inside the tar, symlinks, hardlinks, size; also nested `@types/node` or `typescript`.
- E4: npm registry responses (metadata and tarballs) when a lock is produced and when it is fetched.
- E5: your environment: `NODE_OPTIONS` (set by your profile), `NODE_PATH`, `npm_config_*`, `~/.npmrc` (tokens), `NODE_TLS_REJECT_UNAUTHORIZED`, `NODE_EXTRA_CA_CERTS`, proxy variables, the working directory, and the moving Homebrew `node`/`npm` paths.
- E6: the tool package's own lock (`tools/oracle/javascript/package-lock.json`).

## Boundaries
| ID | Boundary | What crosses it |
|---|---|---|
| BJS1 | registry → tool package (`npm ci --ignore-scripts`, C21) | Network bytes become the TypeScript code that runs every oracle, surface and anchor run |
| BJS2 | corpus config + registry → corpus deps directory (C18) | Corpus-chosen dependency graph and package-manager configuration; tarball contents land on disk |
| BJS3 | corpus + deps → TypeScript program (oracle, C8) | Untrusted files steer module resolution, which files are read, and which declarations calls resolve to |
| BJS4 | corpus → anchor lister (C17) → feed/compose join keys | Corpus-chosen names become function anchors |
| BJS5 | outputs → recall.py, compose, humans and agents | Corpus-derived paths, names and event text |
| BJS6 | host environment → every node/npm process | Preloads, config, credentials, TLS trust, runtime version |

## Assets
- A1: code execution and credentials on your machine (`~/.npmrc` tokens, `~/.ssh`, git and cloud tokens, environment secrets).
- A2: the integrity of the recall measurement (C6 (2), C20 feasibility).
- A3: the integrity of the surface (C11).
- A4: the integrity of the anchors and of the `source-sink` intersection.
- A5: the confidentiality of host files outside the corpus.
- A6: `make regress` completing.

## Threats (8 shown)
| ID | Property / STRIDE | Entry → mechanism | Asset | Sev. | Planned location | Tier | Covered by a C-row? | Design evidence |
|---|---|---|---|---|---|---|---|---|
| TJS1 | EoP, ambient authority, supply chain | E2/E5 → BJS2. Producing pm2's lock or installing verdaccio's runs npm, pnpm or corepack inside the corpus. `--ignore-scripts` does not stop: pnpm's `.pnpmfile.cjs`; corepack fetching and running the `packageManager` version; a corpus `.npmrc` with `registry=` pointing elsewhere plus `//host/:_authToken=${SECRET}` (env expansion leaks the secret); git dependencies being packed; `npx` or `.bin` running corpus-installed binaries; `~/.npmrc` tokens sent along | A1, A2 | Critical | lock production (unspecified); `tools/jsdeps.py`; Makefile `js-deps` | decision + structural | No. C18 says only `--ignore-scripts` + integrity, and pm2's lock production is open | 02 C18, Fit deps row, Constraints ("never executed") |
| TJS2 | Info disclosure, isolation, config injection | E1/E2/E3 → BJS3. If the oracle loads the corpus `tsconfig`/`jsconfig`: `extends`, `files`, `include: ["../../**"]`, `paths`, `typeRoots`, `references`. Regardless of config: `/// <reference path="/abs">`, absolute or `../../..` imports, `resolveJsonModule`, symlinks, `typesVersions`/`exports` pointing outside a package, and the `node_modules` walk-up past the corpus root (`opensemantic-maps/node_modules`, `~/node_modules`). Host files enter the program; their paths and text reach diagnostics and the TSV. `compilerOptions.plugins` only matter if a LanguageService or tsserver is ever used | A5, A2 | High | oracle CompilerHost and options (`tools/oracle/javascript`) | structural | Partly: C8 fixes `allowJs`/`checkJs` only | 02 C8, Fit oracle row; probe-2 §3 options |
| TJS3 | Tampering, noninterference, spoofing | E1/E3 → BJS3. (a) A corpus or dependency `.d.ts` with `declare module "node:fs"`/`"child_process"` creates or augments the fully qualified name the probe prints. (b) A second `@types/node` (verdaccio devDeps, and packages' `/// <reference types="node"/>`) gives duplicate declarations or a different Node line. (c) `no-default-lib` removes `lib.*.d.ts`, so built-in sites disappear. (d) The corpus's own `typescript` (verdaccio pins 7.0.2) could be picked up. Each fabricates, moves or drops sites | A2 | High | oracle membership test; jsdeps refusal list | structural | Partly: C8 says "declaration lies in those files", but the test (path or name) and duplicate typings are not specified | probe-2 §3 (`"node:fs".readFileSync`), §2 (verdaccio pins TS 7.0.2) |
| TJS4 | Tampering, output integrity, DoS | E1 → BJS3/BJS5. Building the event part of an id from the argument (`em.on('x\ty', …)` resolving to the generic `string\|symbol` overload) puts corpus text into ids: TSV forging, or "oracle id not in surface is fatal", which aborts recall on pm2's custom events | A2, A6 | Medium | oracle event emission | structural | Partly: C5 covers the surface side only | 02 C5, Failures |
| TJS5 | Tampering, supply chain, TOCTOU, unsafe deserialization | E2/E3/E4/E6 → BJS1/BJS2. (a) Hashes are trust-on-first-use, and pm2's lock resolves semver ranges against today's registry, so a recently compromised version gets pinned. (b) Lock entries that are git, `http:`, tarball-URL, `file:`, `link:` or `workspace:`, or carry only a sha1 hash. (c) Tar extraction risks: `../`, absolute paths, symlinks, hardlinks, device files, decompression bombs. (d) Stray packages in the deps directory. (e) `yaml.load` on the corpus's `pnpm-lock.yaml` can run code, and alias bombs exhaust memory. (f) Workspace packages fetched from the registry instead of using corpus source | A1 (via e), A2 | Medium | lock format, `jsdeps.py`, lock converter | structural + manual | Partly: C18/C21 cover integrity and the registry-only rule | 02 C18, C21, External, Failures |
| TJS6 | EoP, tampering (environment) | E5 → BJS6. `NODE_OPTIONS` (`--require`/`--import`, `--conditions`, heap size); `NODE_PATH`; `npm_config_*` and `~/.npmrc`; `NODE_TLS_REJECT_UNAUTHORIZED=0` or proxies at lock time, when metadata decides the hashes; `brew upgrade` moving node or npm; a Node process whose cwd is in the corpus (possible auto-loading of project config, unverified); the `runtime` cross-check calling `require(m)` with an `m` from outside `builtinModules`, which would run package code | A1, A3, A2 | Medium | Makefile launchers; tool package entry point; `runtime` mode | decision + structural | Partly: External clears `NODE_OPTIONS`; C21 checks the version for the surface only | 02 C21, External |
| TJS7 | Spoofing, repudiation toward readers, evasion | E1 → BJS4/BJS5. (a) Anchor names come from string or computed keys, which can hold `\n`, `\t`, bidi characters or a fake `'<module>'`/`'<anonymous>:12'`, merging scopes and fabricating a `source ∩ sink` co-location, or forging record fields. (b) Agent-directed instructions placed in names or hit lines. (c) `\u0065val(x)` and `require('child\u005fprocess')` are live code the TS checker normalises but the tree-sitter patterns may miss: silent on hostile targets, visible as lower recall on the pinned corpora. (d) Trojan Source bidi | A4, A6, A2 | Medium | anchor lister naming, feed and compose output | structural + manual | No. C17 defines names but not their escaping or the reserved sentinels | 02 C17; probe-3 |
| TJS8 | DoS, complexity the attacker controls | E1/E3 → BJS3/BJS4. Exponential conditional or recursive types, deep nesting overflowing the parser stack, huge files. macOS does not enforce `RLIMIT_AS` (C42). A crash after partial output, or the anchor lister failing on many files, shrinks the denominator or drops anchors | A6, A2 | Medium | oracle and anchor launch flags; `regress-javascript` limits | structural | Partly: Failures covers crash/time limit → no TSV, and counts parse failures | 02 Failures, Constraints (run time) |

## Mitigations (phrased as decisions)
- **TJS1 → D1:**
  - No `npm`, `pnpm`, `yarn`, `corepack`, `npx` or `node` process ever runs with its cwd under `corpus/`, in any `make` target or by hand.
  - **pm2:** the lock is produced once. A scratch directory holds only a copy of pm2's `package.json`: no `.npmrc`, no scripts executed. Run there `npm install --package-lock-only --ignore-scripts --before=2026-08-24` (pm2 v7.0.4's date), with `--userconfig`/`--globalconfig` pointing at empty files, a scrubbed environment (D6) and `HOME` set to a scratch directory. A sandbox is optional, unlike Java: lock-only resolution runs no package code. The resulting `package-lock.json` is converted to the repository lock format and reviewed.
  - **verdaccio:** `pnpm-lock.yaml` is parsed by the converter, never by pnpm.
  - Installs are done only by `tools/jsdeps.py`: it fetches each tarball by URL, checks its `sha512` hash and extracts it. No `.bin` links, exec bits cleared, no lifecycle scripts possible.
- **TJS2 → D2:**
  - The oracle and anchor lister use `ts.createProgram` with one fixed `CompilerOptions` object in code: `allowJs`, `checkJs`, `noEmit`, `maxNodeModuleJsDepth: 0`, `resolveJsonModule: false`, `types: []`, explicit lib root files and fixed `typeRoots`. Any workspace `paths` map comes from a committed per-corpus oracle file.
  - Root names come only from `corpus.py files`.
  - The corpus `tsconfig`/`jsconfig` is never parsed. No LanguageService or tsserver is used, so plugins cannot load.
  - A custom CompilerHost denies `readFile`, `fileExists`, `directoryExists`, `getDirectories` and `realpath` to any path whose real path is outside {corpus root, that corpus's deps directory, the tool package `node_modules`}. Refused lookups are counted, and on the pinned corpora any refused read *outside* those roots fails the run.
  - Stats keep diagnostic codes and positions only, never message text.
- **TJS3 → D3:**
  - A site is emitted only if the real path of its declaration's source file is inside the pinned `@types/node` 26.6.4 directory or the tool package's `typescript/lib`. The fully qualified name never decides membership.
  - After the program is built, assert that exactly one `@types/node` copy and the expected `lib.*.d.ts` set are in `getSourceFiles()`. Otherwise fail.
  - `jsdeps.py` refuses to install `@types/node`, `typescript`, or any package whose name collides with the tool package's.
  - Corpus `declare module "<node built-in>"` and `declare global` augmentations, and `no-default-lib` directives, are reported as `#count` lines.
- **TJS4 → D4:** the event part of an id is the string-literal type of the resolved overload's `event` parameter in the pinned declaration. A call that resolves to a generic `string | symbol` overload is a `#count event-generic`, not a site.
- **TJS5 → D5:**
  - Lock lines are limited to `name`, `version`, `https://registry.npmjs.org/` tarball URL and `sha512` integrity.
  - Refused: git, http, `file:`, `link:` and other tarball URLs; sha1-only entries; `workspace:` entries, which map to corpus source through D2's paths file.
  - Names and versions are validated against a strict pattern, and file names are derived from them, never read.
  - Fetch: https only, no cross-host redirect, temporary file → hash check → atomic rename.
  - Extraction (Python `tarfile` `filter='data'` or equivalent) refuses `..`, absolute paths, links and devices, with per-file and total size caps.
  - The deps directory holds only lock entries (stray file → stop), and its digest must match before and after `make regress`.
  - YAML is read with `yaml.safe_load`, with a size cap.
  - Lock scope is the production dependency closure of the scoped packages plus the `@types/*` they need, which keeps it reviewable.
- **TJS6 → D6:**
  - Every node and npm process starts through `env -i` with an allowlist (`PATH` of the pinned Cellar `bin`, a scratch `HOME`, `LANG`).
  - The oracle, surface, anchor and `jsdeps` entry points refuse to start if `NODE_OPTIONS`, `NODE_PATH`, any `npm_config_*`, `NODE_TLS_REJECT_UNAUTHORIZED` or `NODE_EXTRA_CA_CERTS` is set. The Makefile itself clears your profile's `NODE_OPTIONS` before launching, so they don't fail on every run.
  - The absolute node path is pinned. `node --version == v26.7.0` is checked on **every** tool-package run, not only `surface-javascript`.
  - Node processes run with the tool package directory as cwd.
  - The `runtime` mode calls only `require('node:' + m)` for `m` in `require('module').builtinModules`.
- **TJS7 → D7:**
  - Anchor names from string or computed keys are JSON-escaped and quoted. Names starting with `<` are reserved for sentinels, and a corpus-supplied one is prefixed.
  - The anchor join key is `(file, span start line, span start column, name)`, never the name alone.
  - feed and compose escape C0/C1 controls and U+202A–202E/U+2066–2069 on output, cap name length, and print ids, `file:line` and names only, never source text.
  - The oracle reports sites whose identifier or module-string span contains a `\u` escape as `#count unicode-escape`. Once that is measured, the limit goes in `docs/ENGINE-NOTES.md`.
  - Agent packets treat corpus text as data.
- **TJS8 → D8:**
  - The oracle and anchor lister run under `tools/limit.py --seconds`, with fixed `--max-old-space-size` and `--stack-size` flags (not from the environment).
  - Output goes to a temporary file renamed only on exit 0, with no TOTAL line on failure.
  - The anchor lister catches each file's `RangeError` and counts it. On the pinned corpora a non-zero oracle error-file count fails the run, and the anchor parse-failure count is printed beside recall.

## Verification properties
- **TJS1:** no Makefile recipe or `jsdeps.py` path spawns npm, pnpm, yarn, corepack or npx with a cwd under `corpus/`.
  - Canary: a corpus containing `.pnpmfile.cjs`, a `packageManager` field and a `.npmrc` with `registry=https://canary.invalid` and `${CANARY}`, plus a lock line using `git+https`.
  - Expected: the canary install fetches nothing from `canary.invalid`, leaves no marker file, and refuses the git line before any download.
- **TJS2:** every path the CompilerHost returned content for resolves under the three allowed roots.
  - Canary: `/// <reference path="<abs outside file>"/>`, `require('../../../outside')`, a symlink pointing out of the corpus, a corpus `tsconfig.json` with `include: ["../../**"]`, and a `node_modules` directory one level above the corpus.
  - Expected: none of them is read, the refused count is non-zero, and the TSV and stats contain no outside path.
- **TJS3:** every emitted site's declaration real path is in the pinned set, and the program contains exactly one `@types/node`.
  - Canary: a corpus `.d.ts` with `declare module "node:child_process" { export function exec(...) }`, a deps `@types/node@20`, and a file with `no-default-lib`.
  - Expected: no site from the fake declaration, the install refuses the extra `@types/node`, and the oracle fails or counts as specified.
- **TJS4:** every oracle event id is a surface id. Canary: `new EventEmitter().on('x\ty', f)` gives no site and increments `event-generic`.
- **TJS5:**
  - The fetch refuses every lock entry that is not a registry `sha512` line.
  - A tar containing `../x`, a symlink or an oversized member is refused before anything is written outside the deps directory.
  - The deps directory digest is unchanged across `make regress`.
  - A YAML canary with a `!!python/object` tag is refused.
- **TJS6:** with `NODE_OPTIONS=--require=/canary.js` and `npm_config_registry=https://canary.invalid` set:
  - each entry point either refuses to start or clears them (the Makefile path);
  - the canary preload never runs;
  - a node other than v26.7.0 stops every tool-package run.
- **TJS7:** canary `module.exports = {'<module>': function(){ sink }, 'a\u202Eb\nc': function(){ source }}`.
  - Expected: two distinct anchors, neither equal to `<module>`.
  - No output line contains a raw newline, tab or bidi codepoint from the corpus.
  - `\u0065val(x)` appears in the `unicode-escape` count.
- **TJS8:** every published recall number comes from runs that exited 0 within their limits. A killed run leaves no TSV and no TOTAL line. A 10,000-deep nested-expression fixture produces a counted anchor failure, not a crash.

## Decisions the plan must record
1. **D1:** no package manager on corpus directories; how pm2's lock is produced (scratch `package.json` only, `--package-lock-only --ignore-scripts --before=<release date>`, empty npm configs); `pnpm-lock.yaml` converted, never installed by pnpm; `jsdeps.py` as the only installer (TJS1). This fills C18's open point.
2. **D2:** the fixed CompilerOptions object, roots from `corpus.py files`, no corpus tsconfig, no LanguageService, and the jailed CompilerHost (TJS2).
3. **D3:** membership by declaration real path; a single pinned `@types/node`; refused package names; augmentation and `no-default-lib` counts (TJS3). This sharpens C8.
4. **D4:** event ids from the resolved overload's literal type; the `event-generic` count (TJS4). This extends C5 to the oracle.
5. **D5:** the lock format and allowlist (registry host, `sha512` only), safe extraction, a deps directory digest, `safe_load`, a scoped closure, and workspace packages mapped to corpus source (TJS5). This extends C18 and C21.
6. **D6:** the `env -i` launcher, the refusal list, the pinned absolute node path checked on every run, the tool-package cwd, and the `node:`-prefixed runtime `require` (TJS6). This extends C21 and External.
7. **D7:** escaped and quoted anchor names, reserved sentinels, a positional join key, output escaping, and the `unicode-escape` count (TJS7). This extends C17.
8. **D8:** fail closed under limits, with fixed heap and stack flags (TJS8).
9. **D9:** all of the above hold for any repository the oracle, anchor lister or `jsdeps.py` is pointed at, not only the pinned two (as Java D8).

## Transferred risk (needs your explicit approval at Gate 2)
- **What is trusted without further local proof:**
  - the npm registry's contents at the moment each lock is made (trust on first use);
  - the publishers of `typescript@6.0.3` and `@types/node` 22.20.5/24.19.1/26.6.4;
  - Homebrew's node v26.7.0 and npm 11.19.0.
- **Rationale:** these are upstream artefacts that cannot be verified further locally. D1, D2 and D5 make sure no package code runs and no file outside the jail is read, so a malicious package can only distort measurement. D5's `--before` date and the review bound that to one reviewed moment.
- **Owner:** you (repository owner). **Approval: not yet given.**
- **Already accepted and unchanged:** macOS does not enforce `RLIMIT_AS` (C42); a local attacker running as your user can race the verify step against the oracle's read.

## Limitations
- These behaviours come from general knowledge and were not tested:
  - pnpm running `.pnpmfile.cjs` despite `--ignore-scripts`;
  - npm expanding `${VAR}` in `.npmrc`, and command-line flags overriding `npm_config_*`;
  - `createProgram` never loading `compilerOptions.plugins`;
  - `no-default-lib` behaviour in TypeScript 6.0.3;
  - whether Node 26 auto-loads a project config file from the cwd;
  - whether Opengrep's JS/TS parser normalises `\u` escapes in identifiers.

  The canaries settle each one, and the mitigations hold either way.
- Not checked: whether verdaccio actually has `.pnpmfile.cjs`, `.npmrc`, a `packageManager` field or `@types/node` in its lock, and whether pm2 depends on git or tarball URLs or sha1-only packages. I did not inspect your `NODE_OPTIONS` value either.
- Mitigations are proposed, not adopted, and no proposed code was analysed. No receipt path was named, so no receipt was written.

## Omitted
3 threats, all low severity:
- How the tool package's own lock is first produced. Low: it has two dependencies, no install scripts, and gets the same D5/D6 checks.
- Workspace packages resolving to published copies instead of corpus source. This is a measurement issue, and D5 maps workspace packages to corpus source.
- The Python T4/T6/T7 controls (pinned commits, tab/CR/LF in file names, symlinks via `corpus.py files`), which carry over once `files` accepts the JS/TS extensions.

Relevant files:
- <repo>/docs/plans/js-map/02-architecture.md
- <repo>/docs/plans/js-map/evidence/probe-2.md
- <repo>/docs/plans/js-map/evidence/probe-3.md
- <repo>/docs/plans/java-map/evidence/threat-model-1.md
