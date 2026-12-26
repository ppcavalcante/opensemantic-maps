# Gate 3 QA
## Verdict
READY
## Questions and findings
Round 3. G3Q-1, G3Q-7 and G3Q-8 are fixed in 6f62e6f, checked by bytes. Nothing else changed since round 2. No blocking finding remains, and nothing needs the user. Gate 1 and Gate 2 are not reopened.

Round 2 findings, rechecked:
- **G3Q-1: fixed.** Checked by bytes, with Python over the UTF-8 text of 03-program-design.md (sha256 79045227…):
  - C59 (03:14) reads "written as \`" followed by 5c 75 30 30 33 63, the ASCII text backslash-`u003c`, then "(six ASCII characters)".
  - P61 (03:321) names its input in words ("`a` + U+202E + `.php`"), and expects "the ASCII text `a`" followed by 5c 75 32 30 32 65 and `.php`.
  - P65 (03:325) expects `a`, backslash-`u202e`, `b`, and backslash-`u003c` followed by `script>`, each marked "(ASCII)".
  - The document holds no U+202E. Its only non-ASCII characters are the punctuation § · × – — … →.
  - The form matches `tools/feed.py:205` `js_name` (lowercase `\uXXXX`). `_NAME_UNIT` (`feed.py:171`) counts such an escape as one unit, so C59's "keeps its length class" holds. It also matches C38 (02:34), which C59 amends.
  - P65 can now fail on a feed that escapes nothing, and C59's replacement can be recovered.
- **G3Q-7: fixed.** P30 (03:289) now checks the pattern elements (`pattern`, `pattern-inside`, `pattern-not`, `metavariable-pattern`), and allows the word only in a class rule's `p1` `pattern-not-regex` (C24, C80).
  - probe-6/p1/rule.yaml carries the guard as `pattern-not-regex` (lines 44 and 56), a key distinct from `pattern-not`. So the first clause no longer catches the guard.
  - The second clause excludes every other place. So the omitted `pattern-not-inside` and `pattern-regex` keys are still covered.
  - The generator contract (03:115, 03:118) and C80 (03:35) agree with it. Overlay rules carry no `p1`: the C69 class fact form is `new $C(...)` (03:174). So P49's "no `namespace`" (03:309) and the overlay refusal (03:179) stay consistent.
- **G3Q-8: fixed.** P72 (03:332) now expects "no `launch.py` line in regress-php carries `--probe` (C94)". This is the check that C94 (1) (03:49) cites.

Observations (not findings):
- O1 (new): P30's second clause applies to "every generated PHP rule", and could be read over the whole rule text. `build/generate.py:128-133` copies an entry's `note` into `metadata.note`, and `sym.id` into `message`. A PHP note that says "namespace" (for example, about a namespaced call falling back to the global function) would then fail the check, although no pattern is involved. C24's intent is plain: the check is on pattern-bearing keys. Engineering can scope the property that way, or keep notes free of the word.
- Round 2's O1–O6 stand unchanged (the descriptions of supplements/removals in the Accepts line, `paths.tsv` in `launch.py`'s Rejects, C76 (3)'s `include_path` in Uses, P46's internal-error count, P75 with no pass bar, P79's 300 KB clause). None of these lines changed.
## Checked dimensions
- **Subject completeness and freshness: pass.**
  - HEAD is 6f62e6f. The sha256 of the three subject files matches the hashes `prepare` registered (01 06a7f6e0…, 02 945c1cc5…, 03 79045227…).
  - The worktree has no diff against HEAD for 01–03 or for `evidence/`.
  - `git diff --stat 204490e 6f62e6f` over `docs/plans/php-map/`, `build`, `tools` and `Makefile` touches only 03-program-design.md (10 lines: C59, P30, P61, P65, P72) and gate-3-qa.md.
  - 01 and 02 have not changed since 3ade6b0 (Gate 2 QA round 2).
- **Clarification inventory: pass** (unchanged since round 2). C50–C96 are resolved, Owning Gate 3, Target `none`, each with a decision source. C59's row is amended in place, and still says "Amends C38".
- **Files, interfaces and flow: pass.** Unchanged. G3Q-8 is closed.
- **Test plan: pass.** P1–P87 with P4b and P33b are present. P30, P61, P65 and P72 each still name their caller, input, observable result, check kind and rows. P65 can now fail, and P30 can now pass.
- **Invariants & spec dispositions: pass** (unchanged). 16 lines, each `existing check:` or `deferred to slice <N>: source absent`.
- **Repository evidence: pass** (unchanged). One sf-repo-view per existing file, `not triggered` with a reason for the rest, and impact-1/2/3.
- **Threat model and Red Team: pass** (unchanged). threat-model-2 is MODELED; red-team-3's R3-1 to R3-14 map to C79–C92. The round-2 fixes are QA wording corrections and need no new red team.
- **Gate 1 or Gate 2 reopened: no.**
- **Stage dimensions of Gates 1, 2 and 4: not applicable.**
## Limitations
- The packet states SMTC is unhealthy and forbids it. SMTC was not used, and reads were native only (Manual tier). Nothing was run: no tests, make, scans or php.
- This round read the round-2 report, the 6f62e6f diff, and the bytes of C59, P61 and P65. It also read lines 35, 110–120, 168–182 and every `namespace`, `prefix` and `--probe` line of 03.
- Evidence read for these rows: `tools/feed.py:169-223`, `build/generate.py:128-133`, `probe-6/p1/rule.yaml`, impact-2.md H1–H5, and C38 of 02-architecture.md.
- The remaining dimensions are carried from rounds 1 and 2. The diff shows those lines did not change.
- The previous gate-3-qa.md was read but not tracked: the router refuses a generated report as a review source.
