## What problem do we have?

Slice 5 said STOP. On C53(2)'s worst-case entry set (every member and every module-level item), the `ctor`+`typed`+`import` ceiling came out at **69.7% on pip and 69.2% on borg**. The bar is 90%. That figure is not the product bar: 01-product.md:17 measures recall over *mapped* items. Two problems sit underneath it:

- **The oracle is wrong.** mypy rewrites every f-string as `"".join(...)` / `"{}".format(...)`, and the oracle reports both as stdlib sites: 875 phantom rows in pip, 1,135 in borg. Removing them raises the figures to 82.8% / 85.8%.
- **The shapes are wrong.** `open(...)` also matches a local `def open` and `from mymod import open` (T7 D1, D2, D4). `type: builtins.str` does not match `s: str` (B1). No shape reaches literal receivers.

This reopening changes only C60–C65 and T34–T39. The rest of Gate 3 was approved on 2026-09-23 and still stands.

## How will we solve it?

**C60: the plan (your Q18 answer: A1 + A2, plus B's shapes only where A2 keeps builtins mapped).**
```text
fix oracle (C61) -> fix entry-set rule (C64) -> amend shapes (C62)
  -> classify the ids pip and borg use, ids only (entry-set-1.yaml, T37)
  -> re-measure per entry on the engine (remeasure.py -> feasibility-2.md, T38)
  -> GO    only if mapped-entry recall >= 90% on pip AND on borg
     STOP  reopens Gate 1 with you again before any more classification
```
The re-measure is bound by feasibility-1.md A2 points 2–5: the fixed oracle and `forms_for`, each corpus on its own, every `via: import` entry meeting C48 on pip and borg, and beside each TOTAL the excluded ids' oracle rows and their share. Member-only recall is reported with its per-entry shortfall, but it is **not** a criterion. A stricter bar than 01-product.md:17 would need your decision. This satisfies Gate 2 C20 as written.

**C61 + C63(5): `tools/oracle/python/oracle.py`** (the CLI is unchanged)
```text
emit no site and no #count for the two nodes fastparse synthesises:
  MemberExpr join    on StrExpr("")               at an ast.JoinedStr's (lineno, col_offset)
  MemberExpr format  on StrExpr "{[!r|!s|!a]:{}}" at an ast.FormattedValue's (lineno, col_offset)
emit everything else: calls and refs inside replacement fields,
  nested format specs, and any real .join/.format on the same line
#count: any unchecked shadowed removed-module dunder private-name ambiguous not-in-surface
  precedence for an Any site: shadowed > removed-module > any
```

**C62: `build/lang/python.py`** (`def matching(sym, labels, idx, via=VIA) -> dict` keeps its declaration)
```text
(1) bare builtin N(...), e.g. open/eval/exec/compile/__import__/input/print
      inside `class $K: ...`  + pattern-not-inside `from $M import N / ...`
      outside any class       + that clause + pattern-not-inside `def N(...): ... / ...`
      (a method named N does not shadow the builtin)
(2) typed: a builtins owner by its short name   type: str   (not builtins.str)
(3) mapped member of builtins.str/bytes: literal branch   "...".m(...)
(4) member m of T, two more qualified branches, over every spelling:
      M.v.m(...)  for each M.v whose type= names T or a subclass
                  via Index.typed_holders(T)            e.g. os.environ.get(...)
      M.T.m(...)  for a member read on the class object  e.g. pathlib.Path.home()
no unguarded name-only shape (sensitivity (b): unsound)
```

**C63: the document now matches the code from slices 2 and 4.**
1. `site_id` picks the nearest public class in the receiver's MRO whose own MRO contains the member. This replaces "first public holder".
2. `TYPESHED_SHA256` covers `stdlib/**` plus `stubs/mypy-extensions/**`.
3. A name defined in place in a public module is an item whatever `__all__` says. A public alias of a private class becomes that class.
4. Q17: private classes reachable from public items are items under their own id, with `type=` on variables, attributes and properties.
5. The eight `#count` categories listed above. A module counts as stdlib only when its real path is its own pinned stub.

**C64: the entry-set rule, fixed before any measurement.** The precedent is Go: `strings.*`, `bytes.*`, `slices.*`, `maps.*`, `sort.*`, `math.*`, `unicode.*` and `cmp.*` map nothing, and `strconv.*` is a remainder after `Atoi`/`Parse*`/`Unquote*`.

| Disposition | Items |
|---|---|
| **Excluded**: "general value manipulation (Go precedent: strings/bytes/slices/maps/math excluded; strconv remainder)" | every member of `str bytes bytearray memoryview list tuple dict set frozenset int float complex bool range slice object`, except the mapped ones below; module-level `abs aiter all anext any bin bool bytearray bytes callable chr classmethod dict divmod enumerate filter frozenset function hash hex id isinstance issubclass iter len list map max memoryview min next object oct ord pow property range reversed round set slice sorted staticmethod sum super tuple type zip Ellipsis ellipsis NotImplemented` |
| **Mapped**: propagator/format | `str.format`, `str.format_map`, `format` (fmt.Sprintf L423); `str`, `repr`, `ascii` (fmt.Sprint L422) |
| **Mapped**: propagator/copy | `bytes.fromhex`, `bytearray.fromhex` (hex.DecodeString L330) |
| **Mapped**: sanitizer/type-coerce | `int`, `float`, `complex` (strconv.ParseInt/ParseFloat/ParseComplex L1043–L1050) |
| **Classified one by one** under `schema/roles.yaml`, citing go.yaml | `open eval exec compile input print breakpoint getattr setattr delattr hasattr vars dir globals locals help exit quit copyright credits license`, every exception and warning class, `EnvironmentError IOError WindowsError` |

The rule is applied without looking at receiver forms, corpus counts or any ceiling. Changing the excluded or mapped rows later needs a new C row that states the figures known at the time.

**C65: your review-scope rule.** A defect in a Gate 2 C13–C17 guarantee (T11–T23, T30, T31, T33) always blocks, for any repository. Beyond that, a security review blocks only when both of these hold:
- the pinned corpus's own content can trigger the issue;
- the issue makes a tool run corpus code, read or write outside its confinement, corrupt an output format, or hide or invent a stdlib site in code that is not deliberately evading analysis.

Everything else is recorded as a limit. Each slice gets at most two security-review rounds.

| Behavior | Test | Guards |
|---|---|---|
| No f-string phantom rows; real sources inside fields stay (`self.path`, `os.getcwd()`, `sys.argv`, a real `", ".join(xs)`) | T34 | core, boundary |
| `open(p)` and `open(p).read()` still match inside and after a method `open`, and on borg `legacy/repository.py` 442, 506, 633; a module-level `def open` and `from m import open` do not | T35 | core, error |
| `s: str; s.format(x)` and `"{}".format(x)` match; `f"{a}".format(b)` (a known miss) and `f"{x}"` do not | T36 | core, boundary |
| Only C64(1) is excluded and only C64(2) is mapped; the input is ids only; the classification commit precedes every recall figure; each owner decision cites go.yaml or roles.yaml | T37 | core (goalpost guard) |
| feasibility-2.md reports mapped TOTAL, excluded rows and their share, member-only recall, and the C48 table | T38 | core |
| `os.environ.get(k)`, `from os import environ; environ.get(k)`, `pathlib.Path.home()`, `from pathlib import Path; Path.home()`, `bytes.fromhex(s)` all match | T39 | core |

Security: C61 adds only an `ast.parse` of the same corpus files inside the existing `limit.py` boundary. It adds no trust boundary, and TM1–TM14 are unchanged. Performance: the amendments name no performance practice, and the run limits (C31) are unchanged.
DRY: C62(4) reuses the qualified pattern that probe-3 L1–L7 measured. `Index.typed_holders` derives from the surface's `type=` field, so rules and fixture annotations come from one `Index` relation.

## How will we confirm it is solved?

All of these checks are planned; none has run yet.
- f-string fixture -> no `builtins.str.join`/`format` rows, and real field sources emitted -> T34 (`oracle-test`)
- the amended shapes on the T7 decoys, the method `open` and the borg lines -> MATCH / NO-MATCH as stated -> T35, T36, T39
- the classification commit precedes every figure, and owner decisions cite go.yaml -> T37 (structural + execution)
- re-measure on the mapped set -> **GO only at >= 90% on pip AND borg**, with the excluded share and member-only recall beside each TOTAL -> T38 (feasibility-2.md)

Recommendation: Approve. Gate 3 QA is READY. red-team-3b's five MAJOR findings and one MINOR finding are resolved with the reviewer's own text. The entry-set rule is fixed, and T37 checks it, before any mapped-set figure exists.
Limits:
- **Goalpost risk.** The figures are already known. Removing builtins alone lifts the ceiling to 92.4% / 92.6% (sensitivity (a)), so any entry set can be chosen to clear 90%. C64 guards against this by fixing (1)–(2) before measuring and requiring a new C row to change them. T37 checks blindness through commit order and the go.yaml citations, and T38 reports what the set leaves out.
- **C62 over-matches.** (1): a module-level `def N` after its use, `N = ...`, `import x as N`, and a module-level `def N` shadowing a call inside a class. (3): the literal branch also fires on `b"..."`; that count is zero today and reported per entry.
- **C62 misses.** (1): a nested `def N` inside a method. (2): generic (`list[str]`, `IO[str]`), union (`X | None`, `Optional[X]`) and string annotations, counted as misses in every ceiling. (3): `f"{a}".format(b)`.
- **The class-aware `open` shape** was measured only on `open`, and pip was not checked for methods named `open` (red-team-3b).
- **QA made no engine or oracle run.** T39's from-import member chains (`environ.get`, `Path.home()`) rest on probe-3 and are unmeasured. T36's f-string negatives rest on mypy's documented lowering.
- **QA advisory.** C64(3)'s list omits the members of `property` (6) and `type` (1), and 49 members of 14 exception classes. The "every other item one by one" clause covers them, but T37 checks only C64(1)–(2).
- **Status file.** 00-status.md still shows Gate 1 APPROVED. C60's "Gate 1 was reopened with the user" refers to your Q18 answer.
- **C65's wording** is the agent's rendering of your instruction; the C65 row quotes your words.

Gate 3 is reopened after slice 5's STOP. Gates 1–2 are approved; Gate 4 is pending revision; slices 1–5 are done and stay valid.
Sources: 03-program-design.md C60–C65, `matching`, `oracle.py`, T34–T39; gate-3-qa.md; evidence/red-team-3b.md F1–F6; evidence/slice-5.md; evidence/feasibility-1.md (Step 1, Sensitivity, Ways forward); evidence/slice-2.md and evidence/slice-4.md (Differs from the design); 00-status.md Q17, Q18, C42
Approve Gate 3, or what should change?
