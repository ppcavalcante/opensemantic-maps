# Gate 2 QA
## Verdict
READY
## Questions and findings
Round 3. The round-2 findings G2Q-5 (residual), G2Q-6, G2Q-7, G2Q-8 and G2Q-9 are resolved in 3ade6b0. No blocking finding remains, and nothing is for the user to answer. The observations below are for Gate 3 and the presentation; none blocks.

None blocking.

Round-2 findings, re-checked against the current bytes:
- **G2Q-5 resolved.**
  - Failures line 60 now stops the surface build on a module-table sha256 mismatch and on a phar entry name with `..` or an absolute path (C34, C43).
  - Line 62 now lists C36's three overlay refusals: an empty overlay, a glob character in `paths:`, and a fact whose file has no `#file` line.
  - External line 106 now names php-src's `ext/` and `sapi/` listings at 7.4.0 … 8.6.0.
- **G2Q-6 resolved.**
  - C15 now says "Amended by C43 … and C48", and C3's summary points at C43's table and C48.
  - C34 now says "Amended by C41", with the id kinds listed.
  - C43 now says it amends C14, C15 and C22.
- **G2Q-7 resolved.** C41 takes construct and stream ids from the two supplements. It takes superglobal and predefined-variable ids from the stubs' `superglobals/_superglobals.php` (module `superglobals`, e.g. `superglobals.$_GET`), which agrees with C43, Capabilities ("two committed supplements") and Data.
- **G2Q-8 resolved.**
  - C24 (3), its "What no form reaches" clause and Constraints line 96 now say that the typed-property form worked only with the property name written out (probe-1 §3: "The property name must be written").
  - A generic form is to be probed before Gate 3 closes.
  - Until then, typed and promoted property receivers are map-alone misses that only the overlay reaches.
- **G2Q-9 resolved.**
  - The `tools/oracle/php/` row now owns the launcher (per-run neon, cwd, ini, environment, `limit.py`) and `bootstrap.php`, and cites C25, C28, C31–C37, C41, C42, C44, C45 and C47.
  - `build/lang/php.py` cites C36, C41, C42, C44, C45 and C46.
  - `overlay_php.py` cites C36.
  - `surface_php.py` cites C34.

**Presentation (owner: main agent).** The presentation must state:
- the amendments to user answers: C14 by C43, C15 by C21, C43 and C48, and C18 by C45 and C49;
- that C42 drops constant-path `include`/`require` sites from the recall denominator through `#literal`, as js-map C121 did.

**Gate 1 (informational).** Gate 1 is not reopened:
- C48 and C49 read C1 ("PHP itself") and C13 ("every stream URL PHP itself provides"), each answered by the user (Q18, Q19).
- C43 narrows the user's C14 after the user's C21.
- C42 and C47 (3) change only what the oracle counts, within C5 (2)'s "uses of mapped names a type-checking oracle finds".
- 01-product.md is unchanged since approval.

## Checked dimensions
- **Subject completeness and freshness: pass.**
  - HEAD is `3ade6b0`, and `git diff HEAD` is empty for 01-product.md, 02-architecture.md and evidence/.
  - The last commit to 01-product.md is 8835ddc, before approval.
  - Tracked through the router: 02-architecture.md, 01-product.md, red-team-1.md, threat-model-1.md, research-1.md, research-2.md, probe-1.md, corpus-candidates.md, repository-structure.md, `build/common.py`, `tools/recall.py` and `Makefile`.
- **Clarification inventory: pass.**
  - 41 rows, each with all 8 cells and a stable id. All are `resolved` with Target `none`.
  - The imported Gate 1 deferrals C3, C6, C7, C8 and C11 keep their ids and Owning Gate 1, and are resolved by C14–C21.
  - The user answers C14–C21, C40, C48 and C49 cite Q9–Q19. The current-Gate rows cite their evidence.
  - Gate 3 items are measurements whose policy and fallback are fixed:
    - C32's ini form and worker flag;
    - C33's `open_basedir` check, with a stop for the user;
    - C41's `print` and interpolation probes;
    - C24's generic property form and guard forms;
    - C42's census;
    - C46's cost scan, with an ordered fallback confirmed by the user at the slice presentation.
- **Gate 2 grounding: pass.** Re-verified against the current bytes:
  - `tools/recall.py:73-96`: per-language `COUNTED` sets, no PHP set yet;
  - `tools/recall.py:396-416`: `#literal` is accepted only when `js`;
  - `Makefile:276`: `SCAN_SECONDS ?= 1800`, and `SCAN_SECONDS_growthbook` is the per-corpus precedent;
  - `build/common.py:121-140`: `load_surface` splits by `# package` lines and keeps `detail` as a free field, so `bases=`/`returns=`/`type=`/`path=` need no format change.

  The typed-property wording matches probe-1 §3. C41's `superglobals` file contents (the nine superglobals and the four predefined variables, plus the pre-7.4 names C43 excludes) match red-team-1 F3.
- **Ownership in Fit: pass.**
  - Every row C-rows create or change has an owning module: surface, lang, build, oracle and launcher, deps, recall, overlay, feed/compose/corpus, floor and key list, corpus.yaml, Makefile, cross-check, the reused-unchanged row and `.gitignore`.
  - Observations 1–2 are citation gaps that can be traced through the amendment chains.
- **Behaviour, failures, flow, constraints, external: pass.**
  - Purpose and Capabilities reflect C43, C48 and C49.
  - Failures covers C17, C21–C23, C25, C28 and C31–C37, plus C43 and C47.
  - Flow places C46's scan before classification.
  - Constraints match C24, C28 and C43.
  - External lists the phar with its `.asc` check (C40), the hosts and redirects with no credentials (C35), php-src at both tag ranges, the corpora and the bundled rules (read only).
- **Amendment chains: pass.**
  - C14 → C43.
  - C15 → C21, C43, C48, and C3's summary follows.
  - C18 → C45, C49.
  - C22 → C43, C44.
  - C24 → C36, C41, C42, C44, C46.
  - C25 → C34, C41, C42, C44, C45, C47.
  - C26 → C36.
  - C28 → C31, C33, C35.
  - C31 → C47 (1).
  - C34 → C41.
  - C37 → C47 (2).

  Pairs checked for contradictions, none found:
  - C41 with C43 (variable source);
  - C36 with C44 (`parent` refused in facts, reached by the `parent::` form);
  - C42 with C45;
  - C47 (2) with C37;
  - C19 with C42 (Adminer as the alternate).
- **Threat model and Red Team: pass.**
  - threat-model-1 is MODELED. TPH1–TPH8 are adopted as C31–C38, with C39 as their scope. The user accepted the transferred risks in C40, with the added signature check. Omitted item 4 is in C35; omitted item 3 is a later known limit.
  - red-team-1 ran on 97c64ca, after the threat model and before this review, with verdict NEEDS REVISION. F1→C41, F2→C42, F3→C43 and C48, F4→C44, F5→C45 and C49, F6→C46, and the MINOR notes→C47.
  - The C41–C49 changes add no new trust boundary. The php-src listings are read as reviewed data into a hashed table.
- **Gate 1: not reopened** (see above).
- **Not applicable at Gate 2:**
  - Gate 1 product dimensions (approved).
  - Gate 3 stage dimensions: files, test plan, per-file repository evidence, invariant dispositions.
  - Gate 4 stage dimensions: slices, witnesses, `sf-verify-cert`.

Observations for Gate 3, not findings:
1. The `tools/phpdeps.py` Fit row cites only C28. Its refusals, hosts, redirects and extraction rules are in C34 and C35, which C28's "Amended by" reaches. Gate 3 should cite them directly.
2. No Fit row names who makes C35's lock (`json.load` with a size cap; js-map's converter is a tool), who checks C40's `.asc`, or who generates C46's synthetic map. Gate 3's file list should name each.
3. Two wording points:
   - C34's "kept extension directory" should be read as C43's kept set, which also holds the SAPI and `superglobals` directories.
   - Flow step 4's "our `phpstan.neon`" is C47 (1)'s per-run neon from a template.
4. `SCAN_SECONDS_<corpus>` is read only by `regress-javascript` today (`Makefile` comment at line 277). C46's `SCAN_SECONDS_cacti` needs `regress-php` to read it.
5. Not probed on the engine yet, so Gate 3 should measure them:
   - C41's rule that a line which writes and reads a superglobal keeps its read;
   - C42's constant-expression skip;
   - C41's case where a constant-propagated dynamic callee is not a site.

## Limitations
- SMTC was not used, on the caller's instruction ("SMTC is unhealthy"). The fallback was native read-only `sed`, `grep` and `git` over tracked files. Tier: Manual. SMTC receipt: no leg run (refused by caller constraint); `proposedNext: sf-smtc-doctor health`.
- No engine, PHPStan, test, make target or scan was run, and nothing under `../opengrep` was read.
- External facts were not refetched. They rest on research-1, research-2, red-team-1 and threat-model-1.
- The probe and red-team directories under evidence/ were not reread. probe-1.md §3 was reread for the typed-property wording.
- corpus-candidates.md, research-2.md and repository-structure.md were reread only at the sections the rows cite. Their figures were checked in round 2 and are unchanged at HEAD.
- `00-status.md`, `gate-2-qa.md` and `.gate-2-review.json` are bookkeeping or generated. The router refuses them as review sources, so they were read as context only.
