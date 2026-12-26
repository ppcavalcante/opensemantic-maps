# Gate 2 QA
## Verdict
READY

## Questions and findings
Round 6 has no blocking findings and no user questions. Round 6 was run after the round limit, with the user's go-ahead on 2026-09-27.
- **R2 (round 5): RESOLVED at all four places.**
  - L10, C10 part 1: the check removes C11's dropped receiver classes from the committed receivers, recomputes the committed constructor and typed-holder sets from what remains, and requires the regenerated sets to contain them. It names `TraversableReader.files` and `ResourceHandle.parent`.
  - L11, C11: it allows "the receiver classes dropped this way and the constructors and typed holders that reach the entry only through them". The measured case names receiver `ResourceContainer`, constructors `ResourceContainer` and `TraversableReader.files`, and typed holder `ResourceHandle.parent`.
  - L33, Fit `rule-superset.py`: it uses the same wording in (1). In (2) it allows "C11's lines".
  - L44, Flow step 2: "except for C11's dropped receiver classes, the constructors and typed holders that reach the entry only through them, and their fixture lines".
  - Reproduced in memory with nothing written. On the committed surface, the only change was the id `importlib.resources.simple.ResourceContainer.joinpath`. For (`importlib.resources.abc.Traversable`, `joinpath`):
    - lost receivers: {`ResourceContainer`}; lost ctors: {`ResourceContainer`, `TraversableReader.files`}; lost typed holders: {`ResourceHandle.parent`};
    - after C10's recomputation (drop `ResourceContainer` from the committed receivers), all three containments hold (True, True, True). So the pass rule now passes on the narrowing C11 accepts, and it still fails on any other loss.
  - Surface rows confirm "only through them": `TraversableReader.files` `returns=importlib.resources.simple.ResourceContainer` (surface L10012); `ResourceHandle.parent` `type=importlib.resources.simple.ResourceContainer` (L10004).
- **N1 (round 5): RESOLVED.** L10 C10 part 1 reads the committed surface with `git show HEAD:coverage/python-api-surface.txt`.
- **N2 (new, non-blocking, L10 "after removing C11's dropped receiver classes from the committed receivers").** The allowance is per entry. C11 (L11) defines a dropped class as a subclass that an override of member m removes from the base entry (t, m). Gate 3 should key the allowance by (entry, class). Removing `ResourceContainer` from every entry's committed receivers would also excuse an unrelated loss of it from, for example, another `Traversable` member. This is Gate 3 mechanics, and C11's wording already scopes it, so it does not block.

## Checked dimensions
- **Subject completeness, readable regular paths and freshness: PASS.**
  - `02-architecture.md` has 65 lines, every template section and the Red Team line.
  - 22 files were tracked before they were read. They include the Gate, `01-product.md`, `gate-1-qa.md`, 7 evidence files, the protocol reference, `SKILL.md`, `build/lang/python.py`, `build/generate.py`, `surface_python.py`, `resolve.py`, `oracle.py`, `recall.py`, `Makefile`, `maps/python.yaml`, `tests/python/generated/poi-propagator/01.py` and `coverage/python-api-surface.txt`.
  - `git status` shows no change under `build/`, `tools/`, `tests/`, `maps/`, `rules/`, `coverage/` or `Makefile`. HEAD is `88fa712`.
  - The Makefile L76-78 comment anchor still describes the removed-module pass.
  - `router check` returned `findings: []`.
- **Clarification inventory: PASS.** C5-C11 each have a stable ID, a valid class, status `resolved`, target `none`, a selected policy and an exact decision source. No open or deferred row remains.
- **Gate 1 deferral C5 imported and resolved under its original ID: PASS.** `01-product.md` L9 defers it to Gate 2. `02-architecture.md` L5 resolves it.
- **Gate 1 stage dimensions: not applicable.** Gate 1 is READY (`gate-1-qa.md`) and approved on 2026-09-27.
- **Gate 2 grounded fit: PASS.**
  - `Index.receivers`/`ctors`/`typed_holders` exist at `build/lang/python.py` L175-202 (SMTC `file read`).
  - `ctors` is built from the receivers and `returners`, and `typed_holders` from the receivers and `holders`. So the recomputation that C10 defines is the generator's own derivation.
  - `generate.py` L53 builds the same `Index`.
- **Gate 2 interfaces, data, flow and constraints: PASS.**
  - C10, C11, Fit L33 and Flow L44 agree on the two-part check and on its allowance.
  - The fixture allowance (lines whose receiver is a dropped class, in any form) covers the one committed line, `tests/python/generated/poi-propagator/01.py` L1440 (`ResourceHandle.parent.joinpath()`).
  - No regression from rounds 1-5: the C9 committed-id guard; C10's 3.14-details rule and its merge of spellings; the C6 oracle scope and its recorded limit; the one-commit ordering; the Fit test rows T9/T13/T15/T46; the Data total (at most about 752); the C11 recall claim; and the Makefile comment row.
- **Gate 2 target-Gate choices resolved: PASS.** No open choice remains. The check's mechanics, and N2's per-entry keying, are Gate 3's.
- **Red Team: PASS.** It was invoked (`evidence/red-team-1.md`, NEEDS REVISION) before this review. L65 maps F1-F6 to C7-C10, Fit, Data, Flow and Constraints.
- **Gate 3 and Gate 4 dimensions: not applicable.**

## Limitations
- Tier is Structural/Manual:
  - the R2 reproduction is an in-memory Python pass over the committed `Index`, with one made-up surface id;
  - SMTC runs with a dirty daemon build (`meta.dirty_build: true`), as `evidence/repository-structure.md` records.
- The complete list of override cases is known only when the surface is regenerated. C11 records the measured count as a lower bound.
- `gate-2-qa.md` (round 5) was read for context, not as evidence. The router refuses to track it as a review source.
