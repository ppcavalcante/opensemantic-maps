# Gate 3 QA
## Verdict
READY

## Questions and findings
Round 4. It ran after the round limit, with the user's go-ahead (2026-09-28; `gate-qa prepare --after-round-limit user`). N4 is RESOLVED. The revision adds no blocking finding. There is no user question. The notes below do not block.
- **N4 RESOLVED (L167 T52a).** Checked against `Index` (`build/lang/python.py` L122–202):
  - (a) Drop case: `set(set_losses(...)) == {(t.m, "receivers", s), (t.m, "ctors", s)}`. This is correct: `ctors` is `set(recv) | returners`, filtered to function, class or method kinds (L190–192), so dropping `s` from the receivers also drops `s` from `ctors`. `allowances(...) == set()` holds because the allowance needs a new `x.m`.
  - (b) `s.m`, or a private `_x.m`, gives `{(t.m, s)}`. `_x` is never a receiver, because `subclasses` keeps only public classes (L130; `_public` L64–66). `s` is still found through `_x`, because the walk adds every child (L127–129).
  - (c) A public `x.m` gives `{(t.m, s), (t.m, x)}`. `x` is its own `x` before `t` (C19, L15). With those allowances, old and new receivers are both `{t}`, so `set_losses(..., allow) == []` in every case.
  - (d) `formula_check` names the mismatch: `[(t.m, "ctors")]`, which fits its declared type (L114).
- **Round 3 notes RESOLVED.**
  - L11 C18(3) now reads "`X.m`'s observations at the newest version in V (merge step 3)" and "before the survivor was an item".
  - L11's known results include the win32 `WindowsSelectorEventLoopPolicy` pair. `asyncio.WindowsSelectorEventLoopPolicy` is a 3.14 win32 item with no `child_watcher` member (surface L1580–1583).
  - L181 no longer cites C22, and it states the measured `WindowsProactorEventLoopPolicy` duplicate.
  - `evidence/gate3-measurements.md` L36–52 records the 18-build numbers. They agree with L11 (59 links, 3 kept, 56 folds, 0 failures, 6 re-owned).
- **N5 (note, L181):** the unlinked win32 duplicate probably also shares a spelling with `asyncio.DefaultEventLoopPolicy`. Say so in L181.
- **N6 (note, L167):** T52a's exact-set values assume a minimal synthetic `Index`. Say so.
- **N7 (note, L188–189; `evidence/gate3-measurements.md` L3):** the round 3 mapping is not recorded.
- **Carried notes (not blocking):**
  - L173–177 use `existing check` for tests that are still planned.
  - L26–28 put the `not triggered` reasons in `## Files`.
  - Gate 2's Data count of "276 removed members" shifts by the 6 re-owned members.

### Details
- **N5.**
  - Below 3.14, `asyncio.windows_events.WindowsProactorEventLoopPolicy` is a public class (`windows_events.pyi` L111). `asyncio` star-imports it on win32 (`__init__.pyi` L31), so `asyncio.WindowsProactorEventLoopPolicy` is one of its spellings.
  - At 3.14, the same spelling is an alias of `asyncio.DefaultEventLoopPolicy` (`__init__.pyi` L45; surface L1556).
  - Merge step 4 takes the union of aliases (L104). Both items would then carry the alias `asyncio.WindowsProactorEventLoopPolicy`, and the generated rules would label that call once for each item.
  - Nothing fails: `build/` has no alias-uniqueness check, and T49b (L157) checks only aliases against ids.
  - This is Manual (read from the stubs), not measured. It is a consequence of the duplicate that L181 already accepts, and it loses nothing.
  - Suggested fix: add to L181 "and both items carry the spelling `asyncio.WindowsProactorEventLoopPolicy`".
- **N6.** The drop case's exact set holds only when `s` has no public subclass, no returner and no typed holder. The intermediate cases also need `s` to have no public subclass. Add "(`s` has no subclasses, returners or typed holders)" to T52a, so that the implementer builds the synthetic the values describe.
- **N7.**
  - L188–189 map QA rounds 1 and 2 to their fixes, but not round 3: N4 → T52a, and the notes → C18(3) and L181.
  - `gate3-measurements.md` L3 still says "rounds 1 and 2", although L36 adds a Round 3 section.

## Checked dimensions
- **Subject completeness, readable regular paths and freshness: PASS.**
  - 23 files were tracked through `router gate-qa track`:
    - the Gate, 01, 02 and 8 evidence files;
    - `build/lang/python.py`, `surface_python.py`, `resolve.py` and `oracle.py`;
    - `test_surface.py`, `test_resolve.py` and `test_oracle.py`;
    - the `Makefile`, `coverage/python-api-surface.txt`, and the typeshed `asyncio/windows_events.pyi` and `asyncio/__init__.pyi`.
  - `router check` returned `findings: []`. HEAD is 88fa712, and the source, tests, surface and Makefile have no working-tree change.
- **Clarification inventory: PASS.** C12–C22 are resolved, owned by Gate 3, with target `none`, a policy and a source. Gate 1's C5 was resolved at Gate 2, and there are no incoming deferrals.
- **C-row consistency: PASS.**
  - C18's revised step 3 agrees with C20 (L12), T49c(v) (L158) and T47a (L151).
  - The win32 pair agrees with the surface (L1580–1583) and with the measurements (L44–47).
  - The L181 duplicate is a disclosed departure from the letter of Gate 2 C7(1), and nothing is lost (N5).
- **`merge_versions`/`MergeError` against C18 and T49c: PASS**, unchanged since round 3 (L83, L97, L99, L158, L175).
- **rule-superset.py contracts: PASS.** The declarations are at L111–123. T52a's values match `Index` (N4).
- **Test plan (name, seam, assertion): PASS.**
  - Every line has a name, a seam declared in the design and an assertion.
  - T52a's values are correct for a minimal synthetic (N6).
- **Files, modules, call stack and impact list: PASS**, unchanged.
  - The `repository-structure.md` repo-view (L187) covers `oracle.py`, the `Makefile` and the surface.
  - `grounding-3.md` covers the rest, including one `sf-impact` result (WIDE).
- **Invariant dispositions: PASS.** L173–178 each take an allowed form (see the carried note).
- **Repository evidence: PASS.** L186–191. The threat model is `not triggered`, with a reason.
- **Red Team before this review: PASS.** `evidence/red-team-2.md` F1–F6 are mapped at L193.
- **Gate 1, 2 and 4 stage dimensions:** not applicable.

## Limitations
- **Tiers.** All evidence is Manual. The packet says SMTC's structural core is broken, so no structural leg was run, and nothing was rebuilt; the 18-build numbers are round 3's (Structural, recorded in `gate3-measurements.md`).
- **SMTC receipt** (session `sf-sf-gate-qa-2026-09-28`). Every leg below was run and returned `ok: true` with `dirty_build: true`.
  - `file read`:
    - `build/lang/python.py` L81–205, L60–80 and L540–565;
    - `coverage/python-api-surface.txt` L1550–1562.
    - None of these reads was truncated. They were used for N4, `_public` and the aliases consumer.
  - `file grep`:
    - Test anchors: the T9 and T10 names, `_public_id`, `_reexport` and `--previous`.
    - The `Windows…EventLoopPolicy` ids: 4 matches, not truncated.
    - The `aliases` consumers: 20 matches, not truncated.
    - Two broader greps hit their result cap and were narrowed.
- **Native fallback.** After an SMTC `alias` grep was capped at 20 results that were all map files, one native `grep` of `build/common.py`, `validate.py`, `coverage.py` and `generate.py` looked for alias indexing. It found none.
- **Direct reads.** The plan documents and the typeshed stubs were read directly.
- **N5 is inferred** from the stubs and is not measured.
- **Not review sources.** `00-status.md` and the round 3 `gate-3-qa.md` were read as inputs but not tracked, because the router refuses them.
