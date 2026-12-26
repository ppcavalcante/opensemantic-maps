# Red Team: Gate 3 amendments C60–C64 (after slice 5's STOP)

`sf-red-team`, 2026-09-24. The subject was 03-program-design.md at sha256 `05ff270f…`, the first draft of C60–C64 and T34–T37. **Verdict: NEEDS REVISION.** The reviewer found the plan sound: pairing A1 and A2, and excluding the builtins value-type members on the Go precedent, does not simply follow which rows are reached. But four wording defects would cause real harm if built as written. Every finding below was resolved by applying the reviewer's replacement text verbatim.

| # | Severity | Finding | Evidence | Resolution |
|---|---|---|---|---|
| F1 | MAJOR | C62(1)'s "enclosing `def N`" clause drops real builtin calls inside, and after, any *method* named `N` | The oracle emits `builtins.open call` at borg `legacy/repository.py` 260, 315, 442, 506, 633, 1339, 1395, 1513. The measured `q-builtins-open-noshadow` rule matches only 260, 315, 1339, 1395, 1513, losing 442 (inside `def open(self)`), 506 and 633. That is 3 of borg's 36 `builtins.open` rows. A class-aware two-branch variant matches all 8 and no decoy (scratch probe) | C62(1) replaced with the two-branch shape (inside `class $K:` / outside any class). Known over-matches and misses are restated. T35 adds the method-`open` case and borg 442/506/633 |
| F2 | MAJOR | C61's "no counterpart call" also covers real references inside replacement fields (`self.path`, `sys.argv`), which are HTTP-request and CLI sources | Pinned oracle on a scratch fixture. mypy's `fastparse.visit_FormattedValue` gives the real value the FormattedValue's position, so a position-only filter is unsafe | C61 replaced: drop only the `join` on `StrExpr("")` at a JoinedStr position, and the `format` on the `{[!r\|!s\|!a]:{}}` StrExpr at a FormattedValue position. T34 extended with nested specs, multi-line strings, and real sources inside fields |
| F3 | MAJOR | C64 misstated its precedent: `strconv.*` is a remainder after `Atoi`/`Parse*` (sanitizer/type-coerce) and `Unquote*` (copy), and codec decoders are propagator/copy. C64 also applied a blanket rule to members only, leaving module-level value helpers open | maps/go.yaml L1043–L1050, L1549, L311–L315, L329–L330; roles.yaml `remainder-exclusion` | C64 replaced: one criterion for members and module-level items. The exceptions are fixed now by their Go analogue (`str.format`/`format_map`, `bytes.fromhex`/`bytearray.fromhex`, module-level `int`/`float`/`complex`). A later change needs a new C row stating the figures known when it was made |
| F4 | MAJOR | T37 checked the mechanical rule and the input file's shape, not blindness. The classifier has already read feasibility-1's unreached-owner tables | feasibility-1 § Sensitivity (c)/(d) | T37 replaced: the classification commit must precede every mapped-set figure, and each decision on a listed owner cites a go.yaml line or a roles.yaml rule id |
| F5 | MAJOR | Gate 3 recorded only A2 point 1 and part of point 3. Points 2, 4 and 5 (fixed oracle and `forms_for` per corpus, C48 on real code, excluded rows and member-only recall) were missing | grep of 03/04 | Appended to C60. T38 added |
| F6 | MINOR | The body still contradicted C63 (the digest text at `check_pins`, and "first public holder"). T36 tested `join` literals, which no entry maps | 03 L252, L268; B10/B11 are `join` lines | Amendment notes added in both places. T36 now tests `str.format` through `matching`, with f-string negatives. The `bytes` over-match is stated as zero today |

Checked clean by the reviewer:
- sizing;
- security: C61 adds only an `ast.parse` of the same corpus files inside the existing `limit.py` boundary, and no new trust boundary;
- C63 is accurate against slice-2.md and slice-4.md.

Limitations stated by the reviewer:
- The engine and oracle witnesses are scratch probes, not repository tests.
- pip was not checked for methods named `open`.
- The class-aware variant was measured only on `open`.

Threat model: no amendment adds a trust boundary (the existing TM1–TM14 apply).
