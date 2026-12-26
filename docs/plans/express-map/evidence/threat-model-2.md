# Threat model 2 — Express map, Gate 3

Returned by sf-threat-model on 2026-10-22 against `03-program-design.md` (C44–C52, E1–E47). Recorded verbatim. Adopted as C53–C61 with E-row amendments.

**MODELED.** Every boundary this design adds or changes is accounted for, and each threat I kept has a concrete mitigation and a test row to verify it. Six findings block Red Team. Each needs a C-row or E-row before the design goes forward:

1. **TEX9 (Medium, the surface contract contradicts itself).** `surface_express.py` refuses "a supplement whose recorded `lib/express.js` sha256 differs from the line in the file". Nothing outside the supplement is named to compare against, so as written the check compares the file with itself and E15 tests nothing. The supplement's names also reach surface ids, and so rule text, with no grammar check.
2. **TEX10 (Medium, TEX2's second verification has no row).** "A run given the other major fails before emitting" is not tested anywhere. With `--express 5` on growthbook, the fixed table routes every module to the 5.x copy, the set check passes, and the run emits 5.x ids.
3. **TEX14 (Medium, TEX5's silent pass comes back).** Under C50 the Express loop skips a map with an empty list, and E32 asserts "no Express line". `JS_CORPORA_javascript-ext-express=` therefore makes C4 (2) pass by printing nothing.
4. **TEX11 (Medium).** A package in the dependencies (growthbook-style `@types/passport` or `@types/express-session`) can merge into or redeclare `Express.Request`. C16 and E6 cover augmentation in the corpus's own source only. If the code takes the first declaration as the one the checker resolved, a dependency file decides membership and the site disappears with no count.
5. **TEX8 → E gap.** C21's new rule, "sites only for root files, none under `src/enterprise`", has no E-row.
6. **TEX13 (Medium).** `--c9 FILE` sets the C9 bar's denominator. The file's path, where it came from and its hash are all left unsaid.

---

**Scope.** I read `03-program-design.md` (C44–C52, the contracts, E1–E47, the invariants), `02-architecture.md` (C3–C43), `evidence/threat-model-1.md`, `evidence/impact-2.md`, the repo-view files for make-lock, jsdeps and crosscheck, and js-map `02-architecture.md` C22–C39. I did not re-read js-map's Gate 3 `## Threat model` section; its contents (TJS1–TJS31) are taken as given. I made no edits and analysed no proposed source. I read corpus-derived text as data only.

**Entry points.** EX1–EX6 from threat-model-1, plus:
- EX7: `coverage/express-4x-supplement.txt`
- EX8: the `callback=` row grammar, read by validate, generate and recall
- EX9: the oracle TSV's `shape=` column
- EX10: `--c9 FILE`
- EX11: `corpus.py express` output, substituted into the Makefile
- EX12: the regenerated `verdaccio.lock`, and growthbook's lock and `paths/growthbook.json`, both converted from pnpm
- EX13: `git show` in `../opengrep/tests/semgrep-rules`
- EX14: the per-map `JS_CORPORA_*` overrides

**Boundaries.** BEX1–BEX6 from threat-model-1, plus:
- BEX7: supplement → surface → rules
- BEX8: oracle tag → claimed-shape denominator
- BEX9: committed config (corpus.yaml, Makefile lists, the C9 file) → which measurements run
- BEX10: a working tree outside this repo → the cross-check

**Assets.** A2 recall integrity (C29 (1)/(2), C9), A3 surface integrity, A6 regress completes, A10 rule-text integrity, A11 cross-check honesty, and A12 the reviewed-lock chain (js-map C89). A1, host execution, is unchanged: no new path runs corpus or package code.

**Threats (8 shown)**

- **TEX9.** Integrity / tampering. A3, A10. Location: `build/surface_express.py`, `coverage/express-4x-supplement.txt`.
  - Mechanism: the hash check has nothing to compare against, so a supplement edited or stale relative to v4.22.3 passes. A supplement line with an odd id, or one that collides with an id from the typings, enters the surface with `since=express4 removed=express5` and then reaches the generator.
  - Severity: Medium. Tier: structural.
  - Mitigation:
    - Pin the expected `lib/express.js` sha256 as a constant in `surface_express.py`, recorded in C28/C21, and refuse a supplement whose line differs.
    - Each supplement line must full-match `^express(\.[A-Za-z_$][A-Za-z0-9_$]*)+$`.
    - Refuse a supplement id that also comes from either typings run (exit 3).
    - Supplement rows carry no `bases=`, `callback=`, `returns=` or `type=`.
  - Verification: E15 is amended to compare against the pinned constant. A new E15b refuses a malformed id and a colliding id, with the surface unchanged.
  - Covered: no. E15 as written is vacuous.

- **TEX10.** Integrity. A2, A3. Location: `tools/corpus.py`, `corpus.yaml`, the Makefile oracle line.
  - Mechanism: a pin bump or edit leaves `express:` disagreeing with the Express major the corpus actually locks. The program is consistent with the wrong major, so the C15 set check passes, and wrong-major ids are emitted and credited.
  - Severity: Medium. Tier: structural.
  - Mitigation: `corpus.py express NAME` exits non-zero when the committed major differs from the major of the `express` runtime line in that corpus's reviewed lock. This reads a reviewed artifact, never corpus files, so it is consistent with C15. It also refuses any value other than `4` or `5`, and the Makefile passes `--express` only from a zero exit.
  - Verification: new E42b. growthbook with `express: 5` exits non-zero. `express: "5;x"` is refused at `load`.
  - Covered: no.

- **TEX11.** Integrity. A2. Mechanism: a lock-time npm package merges into or redeclares a pinned member (TEX3's class, through deps). Location: `jsmap.js` membership (C16).
  - Mechanism: a dependency-dir declaration of `Request.body` or `Request.user`, or a `declare global { namespace Express }` in a dependency, merges into the pinned symbol. If "resolved declaration" means `declarations[0]`, the site is dropped with no count.
  - Severity: Medium. Tier: structural.
  - Mitigation: C16's "corpus declaration" means any declaration whose real path is outside the pinned directories, root files and deps alike. A pinned member that has any such declaration is `#count express-augment`, split by origin (`root`/`deps`). A member with no pinned declaration is never an Express site.
  - Verification: E6 gains a deps-dir canary package that redeclares `body` and adds `evil`, and a `declare global { namespace Express … }` case. Each gives a count and no `express.Request.evil` site.
  - Covered: partly (C16, E6, which uses a corpus source file only).

- **TEX12.** Integrity / noninterference with the classifier. A2. Location: the `shape=` column in `jsmap.js` and `recall.py` (C30, C37).
  - Corpus code cannot set the tag through names: the tag comes from the checker's binding.
  - Two residual risks remain:
    - a site that meets two criteria, or a classifier that falls back to `other`, moves misses out of the claimed denominator and inflates `claimed map-alone`;
    - a corpus path holding a tab or ` shape=` could be misparsed if the column is found by key search rather than by position.
  - Severity: Medium. Tier: structural.
  - Mitigation:
    - Every Express site carries exactly one tag from the closed set.
    - The precedence is fixed in code: any claimed criterion wins over the unclaimed ones.
    - `recall.py` reads the column by position, and exits 2 on an unknown tag or a missing one on an Express site.
    - `recall.py` prints per-tag counts that must sum to the Express site total.
  - Verification: E7 gains a site that meets two criteria (`app.get('/', (req: Request, res) => …)` on a claimed `app`, expected tag claimed). E35 becomes a property: the per-tag counts sum to the sites, and an unknown or missing tag exits 2.
  - Covered: partly (C30, C37, E7, E35).

- **TEX13.** Integrity. A2 (the C9 bar). Location: `recall.py --c9`, Makefile.
  - Mechanism: the 65-row file is unnamed and its hash unchecked. A file that drops or edits rows changes `F/65` or `F/C` silently.
  - Severity: Medium. Tier: decision + structural.
  - Mitigation:
    - Commit the list at a fixed path, extracted once from js-map slice-25.md.
    - `recall.py` pins its sha256 and requires exactly 65 rows.
    - Each row must match a Node-map site in verdaccio's TSV, or recall exits 3.
    - The Makefile passes only that path.
  - Verification: E34 gains refusal cases (64 rows, a changed hash, a row with no site).
  - Covered: no.

- **TEX14.** Fail-open / repudiation. A2. Location: the Makefile per-map lists (C50) and E32.
  - Mechanism: an empty or overridden Express list skips the map silently. This is the "pass by not printing" path that TEX5 closed.
  - Severity: Medium. Tier: structural.
  - Mitigation:
    - The skip prints an explicit `javascript-ext-express skipped (empty corpus list)` line.
    - The default Express list must equal the set of `corpus.yaml` corpora that have an `express:` field, checked by `make -n` / E44.
    - A regress run that measures C4 (2) refuses a skip line.
  - Verification: E32 is amended to expect the skip line rather than nothing. E44 checks that the list equals the corpus.yaml set.
  - Covered: no. E32 currently pins the silent form.

- **TEX15.** A weakening of js-map C24. A2. Location: `tools/jsdeps.py` `TOOL_NAMES`.
  - Mechanism: C24 refuses "any name the tool package uses". The tool package gains npm aliases for both closures (C34, C40), but only the 10 real names enter `PINNED_CLOSURE`. A corpus lock entry named like an alias is not refused. The real-path membership rule limits the harm, but the baseline's wording no longer holds.
  - Severity: Low. Tier: structural.
  - Mitigation: `TOOL_NAMES` gains every alias key of `tools/oracle/javascript/package.json`, derived from that file. These are refused, not dropped, and stay separate from `PINNED_CLOSURE`.
  - Verification: E40 gains an alias-name subtest that exits 2.
  - Covered: no.

- **TEX16.** Tampering / ambient authority. A11. Location: `crosscheck-express.py` (C20, C47).
  - Mechanism, three parts:
    - `git -C … show f0a382de:<path>` runs in a checkout with modified state. Its repo-local config (pager, textconv) applies.
    - `rev:path` is relative to the repo root, so if `tests/semgrep-rules` is a subdirectory rather than its own repo, the wrong blobs are read.
    - The contract says `yaml.safe_load`, which accepts aliases. The js-map reader uses `NoAliasLoader` against alias-expansion blowup in `strings()`.
  - Severity: Low. Tier: structural.
  - Mitigation:
    - Record the full 40-hex SHA and check it with `rev-parse`.
    - Build the file list from `git ls-tree -r --name-only <sha> -- javascript/express`, plus the two named files.
    - Read with `git --no-pager cat-file blob`, under `env -i`, with `GIT_CONFIG_NOSYSTEM=1` and an empty global config.
    - Reuse js-map's `NoAliasLoader` with the size cap.
  - Verification: E46 gains an alias-bearing blob that is refused, and its fixture mirrors the real repo/submodule layout.
  - Covered: partly (C20, E46).

**Omitted: 4, all Low.**
- (a) `paths/growthbook.json` keys naming a closure module, `@types/*` or `*` should be refused by the oracle. Today this fails closed through C15's set check (exit 4).
- (b) E41's reference must be the js-map slice-3 reviewed blob (`git show <slice-3 commit>:…verdaccio.lock`) minus the 9 lines. Comparing against the committed lock becomes self-referential once it is regenerated.
- (c) The `callback=` grammar needs one full-match parser shared by validate, generate and recall, with a round-trip property.
- (d) `surface_express.py` must launch node through js-map C27's launcher (`env -i`, the `NODE_OPTIONS` refusal), the same one `surface_javascript.py` uses. Nothing in the design says so.

**Mapping TEX1–TEX8 to E-rows**

| Threat | C-rows | E-rows | Gaps |
|---|---|---|---|
| TEX1 | C14, C48 | E40 (refusal), E41 (drop), E2 (one copy), E1 (paths only under the pinned directories) | alias names (TEX15); E41's reference (omitted b) |
| TEX2 | C15, C40 | E1, E2, E36, E42, E45 | "the other major fails" has **no row** (TEX10) |
| TEX3 | C16 | E6 | no global-namespace case; no deps-dir case (TEX11) |
| TEX4 | C17, C25 | E12, E27, E23 (drift), E24 | E27 lacks an out-of-range index/arity case; the invariant "no typings text reaches rule text" is deferred with no E-row (suggest E24's property: every generated Express pattern token is fixed form text or a surface id); "rules reload with the expected count" has no row |
| TEX5 | C18, C26, C41 | E28, E30, E31 | E32 pins a silent skip (TEX14) |
| TEX6 | C19, C36 | E33, E5, E26 | covered |
| TEX7 | C20 | E46, E47 | the loader and git invocation (TEX16) |
| TEX8 | C21 | `jsdeps verify` (Makefile:420), E9 (time) | **no row** for root-only sites, "no site under `src/enterprise`". Add E9b: a root file importing an out-of-scope file that uses Express gives no site from it. No row for the paths-file review either |

**Decisions to record.**
- the supplement hash constant and line grammar (TEX9)
- the major checked against the reviewed lock (TEX10)
- augmentation from any non-pinned origin (TEX11)
- one tag per site, precedence fixed, per-tag counts (TEX12)
- the pinned C9 file (TEX13)
- a printed skip, with the Express list derived from corpus.yaml (TEX14)
- aliases in `TOOL_NAMES` (TEX15)
- the hardened `git` read and `NoAliasLoader` (TEX16)
- an E-row for TEX8's root-only rule

C22's transferred risk is unchanged. C48 adds no new trusted party.

**Where the design weakens js-map C22–C30.**
- C24: aliases are not refused (TEX15).
- C27: the new launcher is unstated (omitted d).
- C23: the paths-file keys are unrestricted (omitted a).

C22, C26, C28, C29 and C30 are kept: growthbook's lock comes from the converter and is never run through pnpm, and no new path prints corpus text.

**Limitations.**
- Not checked:
  - whether `tests/semgrep-rules` is a submodule;
  - the tool package's actual alias names;
  - whether growthbook's dependencies include `@types/passport` or `@types/express-session` (likely, not verified);
  - whether growthbook's pnpm lock uses the `catalog:` or `patch` protocols (the converter would fail closed);
  - whether js-map's oracle TSV already escapes tabs in paths.
- C50/E45 leave it unclear what the Makefile passes to the oracle for pm2, a corpus with no Express major: two surfaces with no `--express` exits 2. This is an availability point for Red Team, not a threat.
- No receipt path was named, so none was written.
