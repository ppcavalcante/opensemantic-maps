# Slice 5 evidence: the generator and the seed Java map (C54, C57, C65–C68)

## Engineering

sf-implement built this on 2026-10-03.

BASE=eba8c26 (the slice's base commit, for witness (3)'s `git diff --exit-code "$BASE"`).

The red and green line for each row is in [tdd-slice-5.md](tdd-slice-5.md).

### What was built

- **C66, the surface's static flag.** `JavaMap.java` surface mode now writes `static` only when every collapsed member of a name is static (each overload, and a merged field, C68), and the new bare flag `static-mixed` when only some are. `build/surface_java.py` accepts the flag and carries it from the newest release. `make surface-java` rebuilt `coverage/java-api-surface.txt` with `--previous`/`--keep`.
  - The rebuild changed 72 rows, and only from `static` to `static-mixed`. Checked by mapping `static-mixed` back to `static` in the new file and diffing against the old one: no difference.
  - Counts in the rebuilt surface: `static` **8,378** rows, `static-mixed` **72** rows (before: `static` 8,450). Command: `grep -cP '(\t|;)static(;|$)'` and `grep -cP '(\t|;)static-mixed(;|$)'` on the surface.
  - 72 rather than the code review's 70: the review counted names at release 27, while the surface takes each id's details from the newest release that has it, so ids removed before 27 count too.
- **`build/common.py`** (C31): `vkey` gains `jdk(\d+)$`, appended after the existing formats and anchored. `NAME_KINDS` gains `java: (method, field, enum-constant)`.
- **`schema/map.schema.json`** (C38): `lang` gains `java`. The single `if python / else` became an `allOf` of three `if lang == X then …` branches (python, java, go). The python and go branches carry today's constraints unchanged. The java branch has the api pattern `^[A-Za-z_$][A-Za-z0-9_$]*(\.[A-Za-z_$][A-Za-z0-9_$]*)+$`, `as_of` `^jdk\d+$`, and the eight C32 kinds.
  - The new optional entry property `differs` (string, 10+ characters) is declared on the shared entry definition, because `additionalProperties: false` only sees properties declared beside it. The python and go branches forbid it (`not: {required: [differs]}`), so those maps accept exactly what they accepted before. Checked by validating a Go map with `differs`: one schema error.
- **`build/validate.py`**: after the per-entry loop, `hook = getattr(lg, "check_entries", None)`, and its errors are added. Go, Python and the stand-in in `test_validate.py` have no hook.
- **`build/lang/java.py`**, extended from slice 1:
  - `Index(surface)` reads `bases=`, `returns=`, `type=` and the bare flags (`static`, `static-mixed`, `inherited`, …) itself.
  - `Index.lookup(t)`: the order Java's member lookup visits t's supertypes — t, its class chain, then each class's interfaces, breadth first.
  - `Index.receivers(t, m, entries=None)` (C27(3), T25): t, then each JDK subtype S whose lookup meets no closer X with an entry `X.m`. X is closer than t when t is an ancestor of X, or X is a class and t an interface; this does not depend on the order `bases=` lists supertypes in (review fix 1). A subtype whose own surface id `S.m` has no entry stays. `entries` defaults to the bound map entries.
  - `Index.bind_entries(entries)`: the map's entries, which `receivers` skips at (see Deviations 1).
  - `Index.hierarchy(api)` (C27(1)): the surface ids with the member's name on the owner's lookup and on its subtypes. Used by recall in slice 6.
  - `Index.parent(api, entries)` and `check_entries(doc, surface)` (C27(2), T24): the parent is the most specific mapped supertype member, one no other candidate is closer than; ties go to lookup order (review fix 1). One error per member entry whose parent has other labels, unless the entry has `differs`. An entry on an enum type is refused (review fix 2).
  - The shapes, `matching`, `synth`, `imports_for`, `qualifier`, `by_name`, `name_hits`, `render`: see "The shapes".
- **`build/generate.py`**: three lines that call `idx.bind_entries(doc["entries"])` when the index has it (see Deviations 1).
- **`maps/java.yaml`** (new, seed, C57): the eight entries below (seven C32 kinds; C69), plus two exclusions: `java.lang.Object.*` (kinds `[method]`, `as_of: jdk27`) and the enum type `java.nio.file.attribute.PosixFilePermission` (C69, Deviations 4). The map is in `fmt_map.py`'s canonical layout.
- **Generated** by `make generate`: `rules/java/poi-{config,entrypoint,sink,source}.yaml`, `tests/java/generated/poi-*/01.java` (four fixture files), `coverage/java-coverage.json`.
- **Tests**:
  - `tests/tools/test_lang_java.py` (new; it matches `test_*java*.py`): T23 ×4, T25 ×2;
  - `tests/tools/test_validate.py`: T24;
  - `tests/tools/test_common.py`: `test_T23_jdk_versions_order_numerically_and_only_among_themselves`;
  - `tests/tools/test_java_map.py`: `test_T1_static_only_when_every_overload_is_static_else_static_mixed` (C66);
  - `tests/tools/test_surface_java.py`: `test_T19_static_mixed_is_carried_from_the_newest_release` (C66).

### The seed entries (C57; every label provisional)

| api | kind | label |
|---|---|---|
| `java.lang.Runtime.exec` | method | sink/process-exec |
| `java.lang.System.getProperty` | method (`static`) | source/env |
| `java.io.FileInputStream` | class | sink/file-read |
| `javax.net.ssl.HostnameVerifier` | interface | config/tls |
| `jdk.net.UnixDomainPrincipal` | record | source/ipc |
| `java.lang.System.in` | field (`static`) | source/ipc |
| `java.nio.file.attribute.PosixFilePermission.OTHERS_WRITE` | enum-constant | config/permission |
| `javax.jws.WebMethod` | annotation | entrypoint/rpc |

Exclusions:
- `java.lang.Object.*`, kinds `[method]`: "every object's identity, monitor and string form; a security effect lives in an override, which has its own id".
- `java.nio.file.attribute.PosixFilePermission` (review fix 2; C57 listed it as the enum entry): "an enum type has no site the oracle records (C32: no construction in valid Java); its constants and methods carry the meaning, e.g. OTHERS_WRITE". See Deviations 4.

Every label is in `schema/roles.yaml`'s closed vocabulary, and each note starts with `seed:`.

### The shapes

The forms are those of slice 4's `feasibility.py` `Generator`, every one measured in ENGINE-NOTES §9b. What changed from that generator:
- The receiver types come from the entry-based `Index.receivers`, not the name-based closure. Feasibility also pruned subtypes by the corpus's words; a map-wide generator cannot.
- `via` keeps the schema's existing words: `typed` (typed receivers, this-calls, inherited fields), `var` (JDK fields holding a receiver, as Go's package vars), `ctor` (producer chains and `var $X = new T(...)`). The default is all three. `import` is not valid for Java.
- A static member gets the static forms; an instance member the receiver forms; a `static-mixed` member both (C66). A merged field+method row (`method` with `type=`) gets both the call and the field-reference forms (C68).
- In a WRITE role (config, sink) a field also gets `= $V`, `+= $V`, `-= $V`, `++`, `--`. An enum constant never does.
- Object's final methods (`getClass`, `notify`, `notifyAll`, `wait`) get the name-only forms only (`$X.m(...)`, a bare call, any producer). A typed form over every JDK type would add nothing they do not already match. The first scratch run without this gave a 31,371-line rule for `Object.getClass`.

Fixture files are Java: one class `Fx` with a method per body, and the top-level declarations (`Sub<n>`, `Fsub<n>`, `Holder<n>`, `Ann<n>`, `Decoy<n>`) after it. `imports_for` returns the types a fixture writes; `qualifier` is the simple name, so generate.py's pass 1 never puts two types with one simple name in one file. `render` writes no import for a java.lang type. `// ruleid:` and `// ok:` annotate the lines.

Cross-entry hits in one role file:
- `synth` adds every other entry of the role whose receivers, producers or holders reach a positive (as Python's `_reach_hits`).
- `by_name`/`name_hits` add Object's final methods, whose name-only forms match any call of that name.

### C65: the emission gate

Slice 5's generator emits no form that fails 80% precision on both corpora. Small pairs (fewer than 5 results) are judged by their form family's precision on that corpus (slice-4.md, Limits carried forward 1). From slice 4's final per-pair tables (`scan-results/feasibility/per-site/<corpus>.pairs.tsv`), pooled per family:

| family | remoting | stapler |
|---|---:|---:|
| typed | 5162/5172 (99.81%) | 4774/4778 (99.92%) |
| chain | 227/236 (96.19%) | 267/302 (88.41%) |
| chain-any | — | 5/5 (100.00%) |
| objname | 61/69 (88.41%) | 44/44 (100.00%) |
| holder | 59/63 (93.65%) | 8/8 (100.00%) |
| this | 111/112 (99.11%) | 54/57 (94.74%) |
| inhfield | 12/13 (92.31%) | 7/7 (100.00%) |
| ref | 11/11 (100.00%) | 14/14 (100.00%) |

No family fails on either corpus. Under the same rule, 12 (id, family) pairs fail on one corpus and none on both: 10 have results on one corpus only, and the 2 with results on both pass on the other (`java.lang.StringBuilder.append` chain: 14/14 on remoting, 6/10 on Stapler; `java.util.stream.Stream.filter` chain: 2/7 on remoting, 3/3 on Stapler). So the gate withholds nothing. Computed with a short script over the two `pairs.tsv` files (family precision pooled over the pairs; a pair with fewer than 5 results takes its family's precision on that corpus). The seed's own pairs on the corpora are all admitted: `System.getProperty` typed 22/22 (remoting) and 5/5 (stapler), `FileInputStream` typed 4/4 and 1/1, `System.in` typed 1/1 (remoting).

### Witnesses

All run from the repository root on the bytes before the code-review fixes, in this order; the figures after the fixes are in "Review fixes" below and in "Direct witness (main agent)". The engine and JDK were otherwise idle.

(1) The Java tests (C60): `set -o pipefail; make java-test 2>&1 | tee …; echo "exit=$?"`

```
exit=0
grep -cE '^(OK|OK \(skipped=[0-9]+\))$'                       -> 2   (Ran 48 tests … OK; Ran 51 tests … OK (skipped=1))
grep -cE '^test_T[0-9]+[a-z]?_.* \.\.\. (skipped|FAIL|ERROR)'   -> 0
rows ok: test_T1_ test_T10_ … test_T19_ test_T2_ test_T20_ test_T21_ test_T22_ test_T23_ test_T24_ test_T25_ test_T3_ test_T32_
         test_T36a_ test_T36b_ test_T37_ test_T38_ test_T4_ test_T42_ test_T43_ test_T45_ test_T5_ … test_T9_
```

T23, T24 and T25 are in the list. The one skip is `test_corpus.py`'s darwin platform skip, which C60 allows.

(2) The CI contract. `make generate` exited 0 (`maps/java.yaml: 9 rules in 4 role files; 4 fixture files`; `coverage/java-coverage.json: 50240 symbols — mapped 9, excluded 9, unreviewed 50222 (0.04% reviewed)`). Then `set -o pipefail; make check 2>&1 | tee …`:

```
exit=0
grep -c '^  ok java/'                 -> 4
find tests/java/generated -type f | wc -l -> 4   (no tests/java/poi-*.java: no seed entry is tricky)
grep -c 'failed=0'                    -> 1   (--- passed=74 failed=0 no-fixture=0 ---)
unit: Ran 255 tests … OK (skipped=113)
```

The four `ok` lines: `java/poi-config`, `java/poi-entrypoint`, `java/poi-sink`, `java/poi-source`. The rule files hold 149, 21, 257 and 144 lines.

(3) Go and Python unchanged (T26, C59):

```
git diff --exit-code eba8c26 -- rules/go rules/go-ext-* rules/python tests/go tests/go-ext-* tests/python coverage/go-* coverage/python-*
-> exit 0, no output
grep -c 'exit=0' jm-regress-now.txt   -> 2   (regress-go exit=0, regress-python exit=0)
grep -c TOTAL jm-regress-now.txt      -> 36  (regress-before.txt: 36)
diff docs/plans/java-map/evidence/regress-before.txt jm-regress-now.txt -> no output, exit 0
```

The regress runs had `/usr/local/go/bin` on `PATH` for `go build`. Their outputs and logs are in `scan-results/s5/` (gitignored).

Checks also run: `.venv/bin/python -m py_compile` on every changed Python file (the slice row names no type checker), and each test module on its own after each cycle (tdd-slice-5.md).

### Witnesses after the review fixes

These were run on the final bytes:
- **`make generate`:** exit 0. `maps/java.yaml: 8 rules in 4 role files; 4 fixture files`, and coverage is mapped 8, excluded 10, unreviewed 50,222.
- **`make check` (`pipefail`, `tee`):** exit 0. It printed 4 `  ok java/` lines, and there are 4 files under `tests/java/generated`. `--- passed=74 failed=0 no-fixture=0 ---`; unit tests `Ran 259 tests … OK (skipped=113)`. The rule files hold 59, 21, 257 and 130 lines (config, entrypoint, sink, source).
- **`make java-test`:** exit 0. `OK` appears twice (50 tests; 53 with one skip). No `test_T` line is skipped, FAIL or ERROR. The rows marked ok include T23, T24 and T25.
- **`git diff --exit-code eba8c26 -- rules/go … coverage/python-*`:** exit 0.
- **The regress diff was not rerun.** The fixes changed only `build/lang/java.py`, `maps/java.yaml`, the generated Java outputs and tests. No shared file (`common`, schema, `validate`, `generate`) changed after the regress diff above, which was empty with both exits 0. `lang.java` is imported only for a map whose `lang` is `java`.

### Deviations

1. **`build/generate.py` changed (3 lines), though it is not in the slice's Exact files.** 03 defines `Index.receivers(t, m, entries)` and its call stack row passes "entries, `Index`" from `generate.py` to `lang.java`. But generate.py calls `lg.matching(sym, lab, idx, via)` and never hands the language its entries. The smallest change that keeps the contract is an optional hook, mirroring validate's: `bind = getattr(idx, "bind_entries", None); if bind: bind(doc["entries"])`. Go's and Python's `Index` have no such method, and T26 shows their output byte-identical.
2. **T23 grew.** Beyond the 03 row (the seed map's rules pass their fixtures), `test_lang_java.py` adds two more T23 tests. One generates a three-entry `Writer.write` / `BufferedWriter.write` / `OutputStreamWriter.write` map, checking the entry-based receivers in a real rule. The other generates eleven entries covering C66, C68, a holder, an instance field in a WRITE role, nested and java.lang enum constants, a nested receiver, a catch scope, an Object final method and a `_`-named type. The seed alone exercises none of these. Both write their scratch tree under `scan-results/test-lang-java/` (gitignored), because `generate.build` names the map relative to the repository root.
3. **`Index.hierarchy`'s test is named `test_T25_…`.** C27(1) has no slice-5 row; `hierarchy` is in the slice-5 interface and is consumed by slice 6's recall.

4. **The seed map no longer maps the enum type `java.nio.file.attribute.PosixFilePermission` (review fix 2). This changes C57, a Gate 4 decision, and needs the user's confirmation.** C57 asked for one entry per C32 kind, including this enum, so every generator shape runs. But an enum type has no site the oracle can record: C32's forms for it are constructions, which Java forbids for an enum. So any rule for it either matches nothing or matches only code javac rejects. The type is excluded with that reason; its constant `OTHERS_WRITE` stays mapped with the same label. `check_entries` refuses an enum type entry, and `test_T23_an_enum_type_entry_is_refused_it_has_no_site` covers that. The seed now covers seven of the eight kinds.

### Review fixes (slice 5 code review FIX FIRST)

1. **`Index.lookup` reached a super-interface before its sub-interface in an interface diamond (MAJOR).** `lookup` walks interfaces breadth-first in `bases=` order. `AbstractInterruptibleChannel` lists `Channel` before `InterruptibleChannel`, which extends `Channel`, so `Channel.close` counted as closer. `receivers` and `check_entries` no longer depend on the visit order:
   - `receivers` drops S when its lookup holds any X ≠ t with an entry `X.m` that is closer than t. Closer means t is an ancestor of X, or X is a class and t an interface.
   - `Index.parent` takes the most specific mapped candidate.
   - Tests: `test_T25_a_sub_interface_entry_is_closer_whatever_the_bases_order` and `test_T24_the_parent_is_the_sub_interface_in_a_diamond`, both red on the old code (tdd-slice-5.md).
   - Generate-and-scan check, with `Channel.close` (sink/file-write) and `InterruptibleChannel.close` (sink/process-exec, `differs`): `fc.close()` on a `FileChannel` hits only `…InterruptibleChannel-close`; `c.close()` on a `Channel` hits only `…Channel-close`.
2. **Constructor-kind fixtures asserted hits on code javac rejects (MINOR).** See judgement call 1 and Deviations 4.
   - Compile check, run with the pinned `javac` on each generated fixture (`--release 27`; `--release 8` for `poi-entrypoint`, whose `javax.jws` exists only there). No error is a kind error for a constructor form. The remaining errors are of three kinds:
     - arity and target typing, which the surface cannot model because it holds no signatures: `no suitable constructor found for FileInputStream(no arguments)`, `exec(no arguments)`, `Object is not a functional interface`, `UnixDomainPrincipal … cannot be applied to given types`, an anonymous `HostnameVerifier` that does not implement `verify`;
     - `cannot find symbol` on untyped chain receivers (`w.getRuntime()` with `Object w`);
     - two member-form subclass scopes on final classes: `cannot inherit from final Runtime` (this-call) and `cannot inherit from final System` (inherited field). The surface records no `final` flag; see Known limits 6.
   - So the positives are valid for their kind by construction, not compilable as written.

### Judgement calls to confirm

1. **Constructor forms follow the kind (revised by review fix 2).** C32 gives class, interface, enum and record `{call, ref}` through constructors; the generator emits only the forms valid Java allows for each kind:
   - a class: `new T(...)`, the anonymous `new T(...) { ... }`, `super(...)` in a subclass constructor, and `T::new`;
   - an interface: the anonymous `new T(...) { ... }` only;
   - a record, which is final: `new T(...)` and `T::new`;
   - an enum: nothing, since an enum is never constructed. `check_entries` therefore refuses an enum type entry, and the seed excludes `PosixFilePermission` instead of mapping it (Deviations 4).
   - The first version emitted all four forms for every kind, and its fixtures asserted hits on `new PosixFilePermission();`, `new HostnameVerifier();` and `class Sub3 extends HostnameVerifier`.
2. **The engine refuses some generic forms of a type named with a leading `_`.** `(_T<$A, $B> $X)`, `(_T<?> $X)`, `(_T<? extends $A> $X)`, `(_T<? super $A> $X)`, `(_T<?, ?> $X)`, `(_T<$A, ?> $X)`, `(_T<?, $B> $X)` and `(_T<?>[] $A)[$I]` are a Java pattern parse error ("Invalid pattern for Java: Stdlib.Parsing.Parse_error"), with the qualified name too. The raw form, `<$A>`, `new _T<$A, $B>(...)`, class scopes and for-header scopes all parse. Measured on scratch rules with the pinned engine, one pattern each. The surface has 853 ids with a `_`-leading segment, mostly CORBA stubs and ties (releases 8–10). For those names the generator emits only the raw and `<$A>` receiver forms, and no `<?>[]` array form. This is not in ENGINE-NOTES §9b yet; the docs slice should add it.
3. **Write forms for an enum constant are not emitted**, although C32 says "plus `write` for a write role" for `field`/`enum-constant`. A constant is never assigned.
4. **Inherited-field forms are not emitted for an enum constant**, though feasibility's generator did emit them. An enum cannot be subclassed outside its own constant bodies, so the scope `class $C extends <the enum>` matches no valid code.
5. **`var $X = new T(...)` sits under `via: ctor`**, with the chain forms; feasibility emitted it only in the var-receiver-call class run, where it admitted 0 sites on either corpus (feasibility-1.md per class). It is a measured form (ENGINE-NOTES §9b) whose precision was never observed.

### Known limits

1. **Rule size grows with the receiver count.** Each receiver type costs about 20 patterns per name, and a simple name under an import guard doubles that. Feasibility kept rules small by pruning subtypes the corpus never names; a map cannot. Measured on a scratch map: `java.lang.Throwable.getMessage` gave a 49,832-line rule (every JDK Throwable subtype, each with a catch scope). Scan time for such rules is not measured; the classification slices will meet it first with widely implemented interfaces (`Closeable.close`, `Collection.*`).
2. **A read pattern in a non-WRITE role also matches an assignment target** (`(T $X).f` on `x.f = v`). Python guards this with `not_assigned`; the Java equivalent is not measured, so it is not emitted.
3. **C67, unchanged:** 16 ids whose release range has a gap keep one unbroken `added=`/`removed=` range (8u backports present in 8, absent in 9–10, present from 11, e.g. `java.security.spec.MGF1ParameterSpec.SHA512_224`). No consumer reads these fields.
4. **C68:** 17 field+method name pairs stay merged in one `method` row with both `returns=` and `type=`; the generator emits both forms for such a row.
5. **The cross-entry fixture hits are modelled, not measured.** `synth` predicts which other entries of a role match a positive by their receivers, producers and holders. A wrong prediction fails `make check` loudly, so it cannot pass silently.
6. **The surface records no `final` flag**, so this-call and inherited-field fixtures write a subclass scope even for a final class (`class Sub2 extends Runtime`, `class Fsub2 extends System`). On real code those scopes simply never match.
7. **An interface entry's only site is an anonymous class.** `class X implements HostnameVerifier { … }` and a lambda or method reference typed as the interface are not oracle sites (C32), so the generator does not emit them. For an interface like `HostnameVerifier`, most real implementations are therefore not points. Whether to label them is a question for the classification slices.

## Direct witness (main agent)

The witness was run twice as 04-slices.md "Witness commands", Slice 5, with BASE eba8c26: on the reviewed bytes, and on the fixed bytes (`java.py` `b9b5e736…`, `maps/java.yaml` `1d6f4158…`). Both runs gave the same result, except the T23–T25 row count, which went from 8 to 12.

| block | observed (fixed bytes) |
|---|---|
| (1) `make java-test` | `exit=0`; 2 `OK` lines; 0 skipped/FAIL/ERROR `test_T` rows; 12 `test_T23_`–`test_T25_` rows ok |
| (2) `make generate && make check` | `exit=0`; 4 `  ok java/` lines, 4 generated Java fixture files, 0 hand `tests/java/poi-*.java`; `failed=0` |
| (3) Go/Python git diff against eba8c26 | `exit=0` |
| (3) regress diff (C59) | `exit=0` on both runs; 36 TOTAL lines; the diff against `regress-before.txt` is empty |

## Reviews and verdicts (main agent)

- **Code review round 1: FIX FIRST.**
  - [MAJOR] In an interface diamond, `Index.lookup` reached a super-interface before its own sub-interface. `fc.close()` got `Channel.close` instead of `InterruptibleChannel.close`, and 87 combinations on the surface were affected.
  - [MINOR] The constructor-kind fixtures asserted hits on code that javac rejects.
  - Both were fixed test-first (tdd-slice-5.md "Review fixes").
  - The user decided C69 (Q25): an entry on an enum type is refused, so the seed covers seven kinds.
- **Code review round 2: SHIP.**
  - Mutants that put back the order-dependent `receivers` and `parent` both fail the new T25 and T24 cases.
  - 13 synthetic member-lookup checks pass in both `bases=` orders: a default-method diamond, a class method beating an interface default, an abstract class, and a sub-interface as the parent.
  - The enum refusal leaves enum constants and enum methods alone.

### Limits carried forward (main agent)

1. **The class-wins half of `Index.closer` is untested** (round 2, MINOR). Mutant `no_classwins` survives. Losing that half would give `DatagramChannel` two labels for `close`.
2. **A subtype method that overrides both a mapped class and a mapped interface** (e.g. `ObjectInputStream.read`) has its labels checked against the class only.
3. **Generated fixtures are valid for their kind, but not compilable.** The surface has no signatures and no `final`/`abstract` flags (slice-5.md limits).
4. **Rule size grows with the number of subtypes.** `Throwable.getMessage` gives a 49,834-line rule. Its scan cost on a corpus is not measured; slice 6's `regress-java` meets it first.
5. **C67:** 16 ids have gaps in their release range. **C68:** 17 field+method pairs share one row. **C66:** 72 `static-mixed` rows.
