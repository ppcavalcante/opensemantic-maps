# Gate 3 QA
## Verdict
READY
## Questions and findings
None. The reopened amendment (C75, C76) was re-reviewed after the previous round's REVISE, and R1–R4 are resolved.

- **R1 (resolved).** The `synth` example and T8 now match C75:
  - `open(p).read()` carries `io.TextIOBase.read`, `io.BufferedIOBase.read` and `io.FileIO.read`.
  - It does not carry `io.RawIOBase.read` or `io.IOBase.read`.
  - The surface agrees:
    - `builtins.open` has `returns=io.BufferedRandom,io.BufferedReader,io.BufferedWriter,io.FileIO,io.TextIOWrapper,typing.BinaryIO,typing.IO` (L2612);
    - `io.FileIO.read` is at L10265 and `io.TextIOBase.read` at L10311;
    - no `io.Buffered{Reader,Random,Writer}.read` or `io.TextIOWrapper.read` row exists;
    - `fix1_stats.txt` has `io.RawIOBase.read … dropped ['io.FileIO']`.
- **R2 (resolved).** T46 and the `bases=` format line state that `builtins.object` is omitted. This matches `resolve.py` `_bases` (L446–454) and the `io.IOBase` row, which has no `bases=` (L10267).
- **R3 (resolved).** C75 now gives each claim its actual evidence:
  - It claims C3 success only for the two classes that failed under the sorted order.
  - T44 prints and lists the classes that fall back on the regenerated surface, expecting 0.
  - The probe-6 v1 figures are marked as sorted-order measurements, and the implementing slice re-measures them.
  - "No mapped member changes" is attributed to red-team-3d's estimate.
- **R4 (resolved).** C75 defines the fallback: left-to-right depth-first, last occurrence kept, reported. It declares `Index.mro(S) -> list[str]`, `Index.receivers(T, m)`, `Index.ctors(T, m)` and `Index.typed_holders(T, m)`. The § `matching` amendment uses them, and the § Files shapes line lists T44 and T45.

Non-blocking wording note: later in the C75 row and at § `synth` (QA8-R1 bullets), the one-argument forms `Index.ctors(T)`, `Index.typed_holders(T)` and `Index.subclasses(owner(E'))` still appear. The row's own declarations sentence and the "Amended by C75" paragraph govern them, which is the document's established amendment convention.

Not a Gate 3 defect (per the dispatch): the `resolve.py`, `test_resolve.py` and surface changes lie outside C54's classification file list. Gate 4 routes them.
## Checked dimensions
- **Subject completeness, readable paths, freshness:** pass.
  - Re-tracked after the new prepare:
    - 01, 02 and 03;
    - probe-6.md and probe-6/fix1_stats.txt;
    - threat-model-3c.md, red-team-3d.md and slice-13.md;
    - coverage/python-api-surface.txt, tools/oracle/python/resolve.py and tests/python/poi-source.py.
  - `git diff` shows that this round changed only the C75 row, § Files, the `bases=` line, the `matching` amendment, the `synth` example, T8, T44, T46 and the § Threat model note.
- **Clarification inventory:** pass.
  - C75 and C76 are `current-Gate decision`, `resolved`, Gate 3 → none. Each has a selected policy and exact sources (probe-6 sections; slice-13 findings 1 and 2).
  - There are no `open` or `deferred` rows. C26–C73 are unchanged.
- **Gate 1 technical choices remaining Gate 2 deferrals:** not applicable.
- **Gate 1 and Gate 2 stage dimensions:** not applicable. Both are approved and unchanged.
- **Gate 3: files, interfaces, flow, tests, invariants, threat model:** pass.
  - C75 and C76 appear in:
    - the module text (§ `matching` amendment, `synth` example);
    - § Files (the `resolve.py` `_bases` change, the shapes readers);
    - the surface-format line (declaration order, `builtins.object` omitted, private bases replaced in place).
  - Each has a named test with a seam and assertions that can fail:
    - T44: `matching` + `Index.mro`, with the ThreadingMixIn/BaseServer and io cases, the synthetic fallback, the real-surface fallback count and the subset guard;
    - T45: `matching` on `method_ctor_self.py`, with three positive controls;
    - T46: `test_resolve.py` against `TypeInfo.bases`.
  - The rejected anchored alternative is recorded with its measured cost (−26 true sites, pip 92.3% → 90.6%, 7–10× scan time).
  - § Invariants: no new load-bearing invariant.
  - § Threat model: present, with the 3c source and its staleness noted.
- **Consistency with the unchanged parts:** pass.
  - C44 is amended by rows.
  - C63(1): C75 follows the nearest-declaring rule; red-team-3d Q1 checked it against `site_id`/`_members`.
  - C59 guards are unchanged.
  - C69–C72 are untouched.
  - The surface format and § resolve.py are amended.
  - T8 has been reconciled with C75.
- **Gate 4 dimensions:** not applicable.
- **Implementation-verification labels hiding choices:** none.
- **Red Team before this review:** pass.
  - red-team-3d came back NEEDS REVISION: BLOCKER F1 and MINORs F2 and F3.
  - All three were applied from the reviewer's text: declaration order and T46; the T44 ThreadingMixIn/BaseServer cases and synthetic fallback; the T45 positive controls.
  - This QA round followed a `prepare --from red-team`.
## Limitations
- threat-model-3c predates the red-team-3d `_bases` change and was not re-run. The Gate records this. The change reorders a derived surface field and adds no entry point, input or boundary.
- The following were not re-measured by this review:
  - C3 success for all classes in declaration order (T44 will report it);
  - red-team-3d's "about 30 unmapped, 0 mapped members change" estimate;
  - the probe-6 figures under declaration order.
  The implementing slice re-measures them.
- SMTC legs used: `file grep` on the surface and `file read` of `resolve.py` L440–458, both ok and untruncated once narrowed.
