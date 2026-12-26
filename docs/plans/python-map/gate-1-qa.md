# Gate 1 QA
## Verdict
READY
## Questions and findings
None. QA8 (singular "we publish that number") is resolved: the Announcement now reads "we publish each project's number separately", which matches C9 and the Success metric ("each measured and reported on its own"). QA1-QA7 were not reopened by the current bytes. The C5 module count (21 removed in 3.13 + 5 removed in 3.12 = 26) matches evidence/research-1.md Q1, Q2 and "Conflicts and alternatives".
## Checked dimensions
- Subject completeness, readable regular paths and freshness: pass. Tracked 01-product.md, evidence/research-1.md, references/gate-documents.md, CLAUDE.md, docs/DECISIONS.md, docs/BASELINES.md. All are regular files and were read in full or for the cited sections (D8, D12, D15, D19, D23). The Gate has no upstream Gates. 00-status.md is bookkeeping, so the helper refused to track it as a decision source, and no decision rests on it.
- Reference closure: complete. The Gate's only relative references are evidence/research-1.md (in C4, C5 and C8) and D12 (in C7). There are no mockups, grounding or Red Team artifacts. The external facts (the 3.13 and 3.12 module removals, 3.14.7 as the newest stable line, the 3.15.0 date) are backed by the durable research artifact, which is marked ANSWERED.
- Clarification inventory: pass. C1-C9 have stable IDs, a valid class, status, owner and target. Each resolved row (C1, C2, C4, C5, C8, C9) names its selected value and cites "user answer, Gate 1 grilling Q<n>" as a valid source. The deferred rows (C3 ground truth, C6 corpus projects, C7 the unit of one standard-library item) are technical choices that target Gate 2 with empty value and source cells, as the protocol requires. There are no incoming deferrals.
- Gate 1 problem: pass. It is stated in the reviewer's own words (where does untrusted data enter, where are the irreversible effects, where are the checks) and contrasted with rule packs that never say what they did not look at. This is consistent with CLAUDE.md.
- Gate 1 success metric: pass. It gives one number (recall >= 90% on each of two projects, per C9) with a stated measurement (the share of real uses of mapped standard-library items found, against an exact independent ground truth). It is gated on 0 unreviewed across Python 3.14 plus the 26 C5 modules, and the `# nosec` floor is reported beside it. This matches C2, C4, C5 and C9, and it mirrors D15 (oracle plus a lint-marker floor) and D8/D12 (excluded is distinct from unreviewed).
- Gate 1 non-goals: pass. Frameworks and third-party libraries are excluded (C1). So are vulnerability verdicts, releases older than 3.14 beyond C5 (with nothing removed before 3.12), and any change to the Go map. None of them conflicts with a resolved row.
- Gate 1 announcement: pass. It is 5 sentences of product language. The scope (3.14 plus the 26 removed modules), the mapped/excluded/unreviewed promise, per-project publication and the framework/ORM gap all agree with C1, C5, C9 and the Non-goals.
- Gate 1 screens: pass ("No UI.").
- Technical choices deferred to Gate 2: pass. C3, C6 and C7 keep their original IDs for Gate 2 to import. The Gate text contains no technical selection.
- Red Team: not applicable at Gate 1. The Gate records "sf-red-team: not triggered — Gate 1 has no plan to challenge".
- Gate 2, 3 and 4 dimensions: not applicable.
## Limitations
- Residual risk (not a Gate 1 finding): C3 may prove infeasible at Gate 2. If no exact, independent Python ground truth can be built, the Success metric reopens. The same applies to C6: if the chosen projects have few or no `# nosec` lines, the floor would be weak. Both belong to Gate 2.
- evidence/research-1.md is made of fetch-tool summaries, not character-exact quotes. Its URLs point at docs.python.org/3/, which will serve 3.15 documentation after 2026-10-01. The research itself names the durable /3.14/ URLs. Removals before 3.12 were not surveyed; C5 excludes them by user decision.
- The 3.15.0 final release (due 2026-10-01) is time-sensitive. C8 handles it by pinning 3.14.
- SMTC legs were not relevant: the Gate relies on no source code, only prose documents, which were read natively.
