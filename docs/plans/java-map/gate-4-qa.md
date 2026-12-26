# Gate 4 QA
## Verdict
READY

## Questions and findings
Round 2 of the C98 routing update (slice 20 widened). No blocking findings.
- R1 (resolved). The C98 line of the "Slice 20:" witness commands now ends `grep -c 'role: sink, facet: deserialize,'`. Slice 20's Witness cell says "each carry sink/deserialize (`role: sink, facet: deserialize,`; …)". I ran the pipeline on scratch copies of `maps/java.yaml`:
  - unchanged map: 0;
  - `role: source, facet: deserialized` added to both entries: 0;
  - a note on both entries that mentions `facet: deserialize`: 0;
  - `role: sink, facet: deserialize` added to both entries: 2;
  - added to `DirContext.search` only: 1.
  So the line fails for the wrong role and for a note-only mention, and prints 2 only when both entries carry the label. 142 map entries use the same form, e.g. `Context.lookup` at L1326.
- N1 (note). A note that contained the literal `role: sink, facet: deserialize,` would still match. The label review (C81) reads the two entries and would catch that.

## Checked dimensions
- **Subject and freshness.** Against HEAD, `git diff` of 04-slices.md touches the same four places as round 1: row C98, slice 20's row, the C98 witness line, and the Changes/Design lines of `### Slice 20 interfaces`. The only round-2 change is the R1 fix in the witness line and the Witness cell. 00-status.md changes only the loop signal and the Gate 4 status. Gates 1–3 are unedited. I re-tracked these files before reading: 04, 03, slice-19.md, crosscheck-names.md, show-me-slice-19.md, maps/java.yaml and schema/roles.yaml.
- **C98 completeness and evidence.** C98 has every field. Its record of slice 19's calls matches slice-19.md: call 1's decode path, C91 calls 12 and 13, and calls 2–5 against C88, C84, C89 and C84. The answers it records fit show-me-slice-19.md L72 and L76.
- **Consistency.**
  - C7: corpus figures are unmoved, because 0 corpus files use `javax.naming`.
  - C72: call 1 is routed before slice 20.
  - C75: only `maps/java.yaml` widens, for two named ids.
  - C81: the label review covers both labels.
  - C84/C85: the collapsed-overload rule applies to every overload.
  - C91: only the inconsistency slice 19 found is resolved.
- **The witness proves the outcome.** The api regex matches exactly L1353 and L1360. The facet test is now role-exact (R1).
- **Minimality.** Nothing else in slice 20 changes, and no other slice changes.
- **Clarification inventory.** C53–C98 are resolved. Nothing is open or deferred to Engineering.
- **Gate 4 slice chain.** Slice 20 depends on slice 19, which is done. No Gate 3 invariant was newly deferred.
- **Red Team.** Not triggered. This is a light routing update, which gets one QA pass.
- **Gates 1–3 stage dimensions.** Not applicable.

## Limitations
- Round 1's SMTC `file grep` (ok, 2 matches, not truncated) is the SMTC leg. The round-2 mutation runs used native grep/sed on scratch copies (Manual tier).
- The JDK decode-path facts come from slice-19.md and the label review. The user's answers come from the packet.
- `00-status.md` is machine state, which the helper does not track.
- slice-20.md is a planned output, not evidence.
