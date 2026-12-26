# Slice 6: feasibility, GO or STOP

## Engineering

### Result

**STOP** (C82). The measurement and its causes are in [feasibility-1.md](feasibility-1.md), which holds `Verdict: STOP`.

| | pm2 | verdaccio | GO needs |
|---|---|---|---|
| admitted ceiling | 80.16% (3,908/4,875) | 44.98% (1,658/3,686) | ≥ 90.0% on both corpora |
| without built-ins | 94.55% (3,245/3,432) | 46.89% (739/1,576) | (printed only) |
| outside-surface ids | 0 | 98 (413 sites, all DOM names) | 0 on both corpora |
| framework share | 0.00% | 3.17% (117 sites; 11 admitted) | (printed only) |
| semantic-file share | 62.65% (52/83) | 51.17% (350/684) | (printed only) |

There is also one shape defect: the generator writes `$M..member` for a member of a module object (58 ids, `cluster.*` and `console.*`). The engine refuses those rules.

As C82 requires, no id rule, shape or oracle change was made in this slice. The three causes go to the user:
1. built-in receivers that no shape reaches;
2. the DOM lib that verdaccio's front-end packages bring into the oracle's single program;
3. the `..` shape defect.

### What was built

- `docs/plans/js-map/evidence/feasibility-js.py` (new). It implements the 03 contract; the steps are in its docstring and in feasibility-1.md "How it was measured". In short:
  - **Generation check.** `shapes()` is run on every surface id, as read and, where the generator's write form differs, as write. A `ValueError` other than C79's is a shape defect.
  - **Per corpus, the inputs.** `corpus.py files`, then `jsmap.js oracle` with `.js-deps/<c>`, and with `--paths` when `<paths-dir>/<c>.json` exists (verdaccio, C93).
  - **Per corpus, the rules.** One engine rule per (oracle id, shape form). `SplitIndex`, a subclass of the generator's `Index`, narrows the spelling forms `shapes()` may use. The script checks that an id's forms add up exactly to `shapes()` for that id.
  - **Per corpus, the scan.** `tools/scan.sh` runs in chunks (`--chunk`, 3,000 rules). A chunk the engine refuses is halved until each refused rule is found; every refused rule is a shape defect.
  - **The score.** C37's 80% admission is fixed in code (`5 * tp >= 4 * n`), and GO compares `10 * hit >= 9 * n` exactly.
  - **Printed.** The five line heads the witness greps, then:
    - per site class (`form`), including C37's two forms (`framework` and `inherited-unimported`);
    - per oracle form (`site-form`) and per shape form (`shape`);
    - the 15 ids that lose the most sites, with reason, best pair and sample `file:line`;
    - `tools/test-rules.sh` time per role (C66);
    - `GO` or `STOP`.
  - **Written to `--out`.** `<c>.sites.tsv` (each site, its class, status and crediting forms), `<c>.pairs.tsv` (each pair's precision), `<c>.rulekey.tsv`, the rule chunks and the engine JSON.
  - **D17.** Node children get exactly PATH, a scratch HOME and LANG, and node runs by absolute path (the Makefile's `NODE_BIN`). The other children (`corpus.py`, `scan.sh`, `test-rules.sh`, the engine resolver) get PATH, HOME and LANG plus `SCAN_FILES`, `OPENGREP_BIN` and `RULE_TEST_SECONDS`. Nothing else of the parent's environment passes.
  - **Refusals.** Exit 1 with nothing on stdout when:
    - a corpus lists no files;
    - the oracle gives no `#file` or no site;
    - the engine scans no file;
    - there are no rules for a corpus;
    - there is no role file to time, or `test-rules.sh` tests nothing;
    - a child fails.
- `tests/tools/test_feasibility_javascript.py` (new): T15d and T50. Each run builds two committed git corpora, their `corpus.yaml`, deps (a `fakeexp` typings package for the C38 site) and an empty paths dir under `scan-results/test-feasibility-javascript/`. The script then runs through its command line.
  - **T50** expects literal values worked out by hand from the fixture text and its oracle sites, listed in the test's comments: 100.00% (4/4) and 81.82% (9/11), 77.78% (7/9) without built-ins, the framework and semantic-file shares, the form and shape lines, the two loss lines, the three rule-test roles, and `STOP`.
  - **T15d** first shows that the canary fires when node inherits the parent environment. It then runs the script with `NODE_OPTIONS=--require=<canary>` and asserts exit 0, `GO` and no marker.
- `Makefile`: `JS_TEST_MODULES` += `test_feasibility_javascript`.
- `docs/plans/js-map/evidence/feasibility-1.md`, `tdd-slice-6.md`, this file.

### Checks run

- `JS_REQUIRED=1 .venv/bin/python -m unittest -v tests.tools.test_feasibility_javascript`: 2 tests, OK (`test_JS_T15d_… ok`, `test_JS_T50_… ok`), 6.7 s.
- T15d against a mutant that passes `os.environ` to node: `AssertionError: 1 != 0`. The script was then restored.
- `.venv/bin/python -m py_compile` on both new Python files. There is no Python typechecker (slice prerequisites).
- The full measurement, once, as briefed: exit 0, 119 s wall time, 19:10:51–19:12:50. `uptime` at the end read 15.37, 10.33 and 9.48. The witness greps on `/tmp/js-feasibility.txt` give:
  - 2 `admitted ceiling:` lines;
  - 2 `without built-ins:` lines;
  - 2 `outside-surface ids:` lines;
  - 4 `framework`/`semantic-file share:` lines;
  - 1 `STOP` line.
- Diagnostic oracle runs for the DOM cause (feasibility-1.md cause 2), and one engine run of a single refused rule (cause 3). These measure nothing in the verdict.
- Not run, as briefed: `make check`, `make js-test`, the regress snapshot (the main agent runs the witness).
- SMTC was not used. The sf-smtc-doctor verdict of 2026-10-09 says its daemon is unhealthy in this repository. The debugging of the refused rules used native reads and executed reproductions, which is weaker evidence than SMTC's slices.

### Deviations from 03's contract

1. **Rules are scanned only for the ids the oracle reports on each corpus.** pm2 has 327 such ids and 1,926 rules; verdaccio 482 ids and 2,115 rules. 03 says rules are generated "for every surface id". They are generated for every id: 16,082 ids with a form, 228,939 branches, checked for shape errors. But only the oracle's ids are scanned. Admission and credit are per id, against that id's own sites, so a pair whose id has no site on the corpus cannot change the ceiling. Scanning the other ids whose name occurs in the corpus text (6,561 on pm2, 7,250 on verdaccio, counted with a word regex over the listed files) would cost engine time and change no printed number. One effect: a shape defect is found by the engine only when the oracle reports that id. The `..` defect was found because pm2 calls `cluster.fork`; the 23 `console.*` ids with the same defect were found by the follow-up count (feasibility-1.md cause 3), not by the run.
2. **"Form" is two decompositions.**
   - The C37 (id, form) pair uses the generator's **shape forms** (spelling forms and `via` forms, with a `+w` variant for the write form).
   - C20's "share per form" uses **site classes** decided before the engine runs. C37's two forms are the classes `framework` and `inherited-unimported`. 03 does not define these sets.
   - C20's "typed receiver" is no site class, because the oracle does not say how a receiver got its type. The `typed` shape rows show what TS annotations reach.
3. **Language built-ins** are `globalThis` ids whose head name is declared at top level by `lib.esnext.d.ts` or the libs it references. The surface carries no lib/Node origin, so the head name decides. Node's additions to lib types (`ImportMeta.dirname`, `Error.captureStackTrace`) count as built-ins.
4. **The C66 rule-test time is taken on the committed generated fixtures** (the seed map, 11 rules in 3 roles). Each role runs in a scratch tree that symlinks `tools/test-rules.sh`, `_common.sh` and `limit.py` and copies that role's rule file and fixtures, so `test-rules.sh` runs unchanged on one role.
5. **No map entries are bound** (`bind_entries([])`). Each id's receivers therefore reach every subtype, as for an id that is the only entry.
6. **`tools/scan.sh` writes `scan-results/<corpus dir name>.json`.** The script copies each chunk's JSON into `--out`. The test removes its two corpora's JSON and `.err` files in `tearDownModule`.

### Limits

- The ceiling assumes no map entries are bound (deviation 5). A complete map would narrow some `import` guards, and that could raise the precision of dropped pairs.
- Credit is by line span, as java-map C65. A result spanning many lines can credit other sites of its own id on those lines.
- The rule-test times give no scale for C41's `fixture_items` decision: the seed has 11 rules, 0.26–0.84 s per role.
- The oracle runs one program per corpus. The DOM finding shows that one root file's typings can change the ids of every other file's sites (feasibility-1.md cause 2). Slice 3 counted verdaccio's distinct ids (482) but did not check them against the surface.
- The site classes use regexes on the file text for imports. A dynamic `import()` of a computed specifier, or a module reached through a re-export, counts as `no-import`.
- `outside` sites are in the denominator as misses, so on verdaccio cause 2 also lowers the ceiling.

## Main agent's diagnostic (not the measurement)

To see how much of verdaccio's STOP cause 2 explains, the main agent reran the script on verdaccio alone with a scratch copy of `corpus.yaml` whose `exclude` adds `packages/ui-components/` and `packages/plugins/ui-theme/` (`--config <scratch>/corpus.yaml`; nothing committed changed). 278 files, 2,590 sites, 24 s wall:

    verdaccio admitted ceiling: 51.31% (1329/2590)
    verdaccio admitted ceiling without built-ins: 67.06% (629/938)
    verdaccio outside-surface ids: 0
    verdaccio framework share: 4.52% (117/2590 sites; admitted 11)
    verdaccio semantic-file share: 11.51% (32/278 files)

So the DOM lib explains the outside ids, not the ceiling. The largest non-built-in losses there (`--losses 400`), each with a site read:
- `stream.Writable.write` 22/84 missed: `this.context.stderr.write(` (admin-cli `base.ts:29`), a receiver with no producer in the file.
- `assert.assert` 12/12 missed: `assert(…)` after `import assert from 'node:assert'` (`config.ts:98`); no shape covers calling a default import.
- `http.IncomingMessage.*` and `http.ServerResponse.*` (framework, 117 sites, 11 admitted): `const { authorization } = req.headers;` on an Express `req` (`auth.ts:532`).
- `globalThis.Buffer`/`Buffer.toString`/`AbortSignal.*`: globals reached as values or members of untyped receivers.
The built-in losses are members of untyped receivers, e.g. `Object.keys(…).length` (admin-cli `access.ts:83`) and, on pm2, `apps_name.push(app.name)` (`lib/API.js:1026`).

## Reviews

- code-review (sf-code-review, on 1ec873e..0e6c0c3): FIX FIRST. "Slice 6's STOP is correct." Its four findings concern reusing the script for round 2, and land in the Gate 4 update:
  1. [MAJOR] The GO line is judged on the ceiling with built-ins (`feasibility-js.py:483`), not C96's ceiling without them. At 0e6c0c3 this matched C37 as it stood. Lands in C99 (4): GO on the deciding ceiling (C96 (3), C97), T80 with ceilings that straddle 90%.
  2. [MAJOR] Built-ins decided by head name alone (`feasibility-js.py:560-561`): `globalThis.ImportMeta.dirname` (54 verdaccio sites), `.filename` (2), `.url` (1) count as built-ins though `@types/node` declares them. Lands in C102 and T80.
  3. [MINOR] The engine-level shape check covers only the ids the oracle reports (`:36, 374-392, 577`). Lands in C99 (4): an engine parse of every generated rule against an empty target; T81.
  4. [MINOR] Any failed scan child is treated as a refused rule (`:285-293`). Lands in C99 (4): a refusal only on a rule parse error, else exit 1; T81.
  No BLOCKER; T50 and T15d judged not tautological. Tier Manual (SMTC UNHEALTHY).
- red-team (sf-red-team): NEEDS REVISION. The three causes hold; a fourth (the CommonJS member alias, 22 of pm2's 37 missed `require` sites, all `child_process`) is C99 (3)(g); the C38 blocker became user question Q17 (C97); receivers with no producer became Q18 (C98).
- qa (sf-verification, at a4666e0): VERIFIED. Witness (1) from the main agent's `make js-test` at a4666e0 (exit 0, both runs OK, T15d and T50 ok); witness (2) greps 2, 2, 2, 4, 1 and `STOP`; witness (3) `Verdict: STOP`; each cause backed by a site read.
