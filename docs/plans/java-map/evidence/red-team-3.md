# Red team 3 — Java map, Gate 3

Source: sf-red-team, 2026-09-29. Saved verbatim by the main agent.

Review kind: red-team
Verdict: NEEDS REVISION
Review: independent
Subject: design docs/plans/java-map/03-program-design.md=eb41868ee04882b44acc1596cd7f915f937eead70f2ea826b65c129bf7bfd575; 01-product.md=a6ce023f06110cd624b7ecf556f8a9776429f92514ef45948915b90df4208fde; 02-architecture.md=4254a7f75a916a916c421a82d263cc4ad0b41c3de670d5fbb66a6cc9e67b1f3a; evidence/grounding-3.md=sha256 of the pre-release text, withheld; evidence/impact-3.md=sha256 of the pre-release text, withheld; evidence/threat-model-2.md=sha256 of the pre-release text, withheld; evidence/probe-1.md=1475fa7e3d15160fa118204ea5f247faa938db6d6f23e62bcf023d5743ab628e; evidence/probe-2.md=c9e6eca24fd7dd0d2a21087c45f8c843ead14f4b6b40c376727f9b827986c7d6; evidence/gate2-measurements.md=628f5d06741a2fbbb6da6354ffc299d2bc95138401e235b659dd938d9a0e0856; evidence/red-team-1.md=sha256 of the pre-release text, withheld
Bottom line: The contracts are mostly complete. But as written, recall cannot produce a TOTAL on either corpus: the oracle reports uses of C6 constants, which the surface leaves out, and Java not-in-surface exits 3. The receiver-expansion rule also contradicts both Gate 2's C27(3) and its own test T25. Four MAJOR issues (the podman argv, test seams, missing positive controls, dropped or unchecked Gate 2 promises) are small edits.
Findings:
  1. BLOCKER · The oracle has no rule for C6 constants, so recall on Java is always fatal · Foundations · 03 L72 (oracle Returns), L125-126 (`COUNTED_JAVA`, not-in-surface on for Java), L165 (T1: `Integer.MAX_VALUE` in no surface), L171 (T7) · see detail 1 · every `regress-java` exits 3 with no TOTAL · the oracle applies the surface's constant test and counts the use apart
  2. BLOCKER · `Index.receivers` skips a subtype on a closer surface id, while C27(3) skips on a closer map entry; T25 expects the entry-based result · Hard bar · 03 L106, L108, L189; 02 L25 · see detail 2 · the 90% bar depends on this expansion, and implementation will be redone · make the skip entry-based
  3. MAJOR · The C43 podman argv puts every security option after the image, where they become the container's command; T38 cannot catch that · Security · 03 L17, L202 · see detail 3 · the adopted TJ11 control is not in effect as written, and the test passes anyway · move the options before the image and assert the order
  4. MAJOR · The tests have no named seams, so T16, T33, T36 and T39 cannot run as written · Dependencies · 03 L70-73, L81-89, L142-144, L180, L197, L200, L203 · see detail 4 · whoever implements them will weaken https or the host allowlist, or write into `tools/oracle/java/deps/` · name the seams in the contracts
  5. MAJOR · The canary and fingerprint rows have no positive control; they pass if the canary never fires or the two writers never agree · Verifiability · 03 L174 (T10), L200 (T36), L192/L201 (T28/T37) · see detail 5 · the TJ1 and TJ9 properties can go "green" without anything being shown · first show each canary fires on an unguarded run
  6. MAJOR · Gate 2 promises are reversed or left without a check · Coverage · 03 L6 vs 02 L53; L95 vs 02 L24/L32; L47; L72 vs L175; L85 vs L180; L96 vs 02 L18; L14 · see detail 6 · denominator and pin changes happen without user approval, and C7(4) has no contract · record the amendments and add the missing rows
Checked clean: Risk order — the surface (about 20 × 2 s) and the feasibility step (C25) come before any classification, and nothing is circular. See the risk-order note in the detail. Sizing — `JavaMap.java` as one source file is plausible (the prototypes are 200 + 372 lines), and each module contract is one coherent increment.
Threat model: MODELED (supplied: threat-model-2, D9–D16 = C41–C48, C49). Finding 3 is a defect in how C43 is written, not a new threat. TJ1–TJ16 were not re-modelled.
Limitations: Manual tier. See the end of this result.

---

## Detail

**1. Constants (BLOCKER).**
- The surface leaves out any field with `VariableElement.getConstantValue() != null` (probe-1 L19; T1 at 03 L165).
- The oracle prototype prints `ref` for every field read (probe-2 L25, L40), and remoting alone has 619 refs. Red-team-1 L100 names `XMLConstants.ACCESS_EXTERNAL_DTD` (9 uses) as a C6 constant the corpora use.
- The design gives oracle mode no constant rule and no count category (L72). It turns on not-in-surface for Java (L126), which is fatal: `recall.py:91-99` exits 3.
- C34 says `JavaMap` owns "the id rule" for both modes, but the constant test is written only for the surface.
- Other ids outside the surface that have no fixture: array `.length`/`.clone()` (javac's synthetic array class) and C17 elements.
- Change:
  - Oracle mode applies the same predicate. A constant use prints `#count\tconstant\t<file>\t<line>` and no site, and `constant` is added to `COUNTED_JAVA`.
  - T7 gains `Integer.MAX_VALUE` (no site, one `#count constant`) and `arr.length`/`arr.clone()` (no site).
  - The C25 feasibility step's subset check stays as the backstop.

**2. The receiver-expansion rule (BLOCKER).**
- Gate 2 C27(3) says "skipping a subtype that has its own **entry** for the member" (02 L25). The design skips when there is "no closer surface id `X.m`" (L106), which is Python's C11 rule.
- Because overloads are collapsed (C5), nearly every concrete `Writer` subclass declares `write`: it has to implement the abstract `write(char[],int,int)`. `FileWriter` reaches `OutputStreamWriter.write` first. So by the design's own definition, `receivers("java.io.Writer","write")` is just `{Writer}`, and T25 (L189: includes `FileWriter`) fails a correct implementation.
- `bw.write(s)` still resolves to `Writer.write` (probe-2 L45). With a surface-id skip, only `BufferedWriter.write`'s rule can match that receiver. If that override is excluded or unreviewed, every such site is a miss.
- `check_entries` (L108) checks only overrides that are entries, so nothing flags the hole. Grounding-3 L160 predicted this.
- Change:
  - `receivers(t, m, entries)` skips `S` only when a closer `X.m` has a map entry, as C27(3) says.
  - T25 passes an explicit two-entry map (`Writer.write`, `BufferedWriter.write`), expects `FileWriter` and `OutputStreamWriter` in and `BufferedWriter` out, and adds a negative case: the same call with the map holding `OutputStreamWriter.write` removes `FileWriter`.
  - Least confident 2 is then settled now.

**3. The podman argv (MAJOR).**
- podman's syntax is `podman run [options] IMAGE [COMMAND [ARG…]]`. At L17 `--cap-drop=all --security-opt=no-new-privileges -v …` follow `<image>@sha256:<digest>`, so they would be passed to the container's entrypoint as its command.
- T38's stub only logs argv and checks "exactly one `-v`". It would pass on this order.
- The image digest also has no named owner, and `--pull=never` needs a manual pull step that is not described.
- Change:
  - Write `podman run --rm --pull=never --cap-drop=all --security-opt=no-new-privileges -v "$OUT":/out:rw "$IMAGE@sha256:$DIGEST" <script>`, with `IMAGE` and `DIGEST` as constants at the top of `make-lock.sh`.
  - T38 asserts that every option comes before the image reference.
  - Name the one-time `podman pull` as a manual step.

**4. Test seams (MAJOR).**
- **T16** (a local test server) cannot reach `fetch`: fetch is https-only and restricted to two hard-coded hosts (L80, L85). Give `fetch(lock, dir, hosts=ALLOWED, context=None)` an in-process seam that tests call with a local TLS server and a test CA. The CLI keeps the fixed allowlist.
- **T33, T36 and T39** need these Makefile overrides, none of which exists (L142):
  - the lock directory: add `JAVA_LOCKS ?= tools/oracle/java/deps`, or the fixture corpus's lock lands in the repository;
  - the jar root: `JAVA_DEPS` exists, but it is `:=` rather than `?=`;
  - the oracle command, which could be stubbed through `JAVA_HOME`: say so.
- **The oracle's arguments** say nothing of the jar directory it checks C46 against (L70-73), so T10 and T11 cannot place their canary jars. Add `--jars DIR`.
- **T39** expects "no `.spans`". A killed oracle leaves `OUT.tmp` (C48). The recipe should delete `*.tmp` on failure, and T39 should assert that no `.tmp` is left.

**5. Positive controls (MAJOR).**
- The canary rows pass vacuously if the canary never fires:
  - T10: a processor jar without its `META-INF/services` entry;
  - T36: a `-javaagent` jar without `Premain-Class`, or a `FileSystemProvider` that nothing loads.
- Each row should first show that the marker appears on an unguarded run: plain `javac -cp canary.jar X.java`; `java -javaagent:canary.jar` on a trivial class; the provider with `CLASSPATH` passed through. Only then should it assert that the guarded run leaves no marker (the python-map red-team-3d precedent).
- T28 and T37 cover only mismatches. C42 has two writers of the canonical fingerprint (the Java oracle, and Python's `canonical_fingerprint`). Add a row: the real oracle, with the real surface header, exits 0 and prints a `#jdk` line that recall accepts.

**6. Coverage (MAJOR, bundled).**
- (a) **C32 reverses Gate 2.** 02 L53 counts a constructor reference (`File::new`) as a form; C32 (L6) makes it a function value. Record this as a Gate 2 amendment the user approves, or follow 02. Either way, have the C25 step measure the share of method references (this settles Least confident 3).
- (b) **The module is dropped from the surface.** C26 and 02 L32 promise the surface records each name's module, but the `surface_java.py` output (L95) drops it. Write `# package <pkg> <module|->`: `load_surface` and `surface_header` read only token 2 in module mode (`common.py:81,87,113`), so this is free.
- (c) **C28's `crosscheck-java.py` has no contract and no row** (L47), although it measures C7(4), part of the bar.
- (d) **Two count categories have no fixture:** `#count excluded-module` and `#count unresolved` (L72; T11 checks only `module-info`).
- (e) **The `.sha1` cross-check (L85) is untested** in T16.
- (f) **C20's `make surface-java` leg has no owner.** C20 says surface-java refuses a fingerprint mismatch. L96 checks only that the 20 releases agree with each other. Either pin an expected fingerprint (for example a `JAVA_FINGERPRINT` Makefile variable) or amend C20.
- (g) **C40 does not define `feasibility.py`'s input for "the fixture results"** (L14), nor the shape-class vocabulary shared by the shapes file and the fixtures.

## The six challenges

1. **Contract completeness.** Each of C9–C30 has an owner and a caller. The checks that are missing or cannot fail are findings 5 and 6.
2. **The surface.**
   - The header order (`# split: module`, then 4-token `# package` lines, then items) and the 5 tab-separated fields fit `load_surface`. `# jdk-fingerprint:` does not collide with `# package`.
   - `split_api`'s longest-prefix rule is safe within one release: JLS §7.1 forbids a package and a type sharing a name. Across 8–27 it can only be asserted, and it cannot be today, because `JavaMap` rows carry no package column. Add one and have `surface_java.py` assert `split_api(id, pkgs)[0] == pkg`.
   - Python's `_fields` drops bare flags with no `=` (`python.py:58-61`). `lang.java` must parse `static` and `inherited` itself.
   - `--keep $(JAVA_SURFACE)` on the first run hits `surface_python.py:283-290`'s refusal of an empty keep file, if copied. State how the first run bootstraps.
3. **recall.**
   - `#jdk\t…\t-\t0` passes the 4-column and digit checks once it is whitelisted for Java only.
   - Keeping `COUNTED_JAVA` and the hierarchy groups inside recall keeps Go and Python byte-identical, as impact-3 §5 says. `COUNTED_JAVA` needs `constant` (finding 1).
   - `alias` is keyed on `(api, role)` (`recall.py:121`), so the Java groups must filter on facet themselves, as C27(1) requires.
4. **Sequencing.**
   - The C25 step needs, in order: the surface (C42 makes `--surface` mandatory); oracle `--shapes`; `.java` support in `corpus.py`; the lock → fetch pipeline, including the manual podman step and C18's review; and shape fixtures.
   - Whether the shape fixtures use hand-written rules or the provisional generator is unstated. Say which.
   - Nothing is circular.
5. **Test plan.** T16 and T38 are covered by findings 4 and 3. T25's semantics are wrong (finding 2). The positive controls are finding 5.
6. **Least confident decisions.**
   - Decide LC2 (entry-based) and LC3 (amend Gate 2) now.
   - LC4: pin the find-sec-bugs version the key list is taken from.
   - LC1 and LC5 are fine as they are.

## Further MINOR notes (not among the six)
- **Fixture packing.** `qualifier(pkg)` returns the package (L105), so the generator's pass 1 never separates `java.util.List` from `java.awt.List` (`generate.py:105-117`). The claim "two same-named types never share a fixture file" is therefore false. Fix: `imports_for` returns type-qualified names and `qualifier` returns the simple name.
- **Annotation kinds.** The `annotation` kind maps to `{call}`, but the oracle emits no annotation uses, and no shape exists for them. JDK 8 guard and entrypoint annotations (`javax.annotation.security.RolesAllowed`, `javax.jws.WebMethod`) would have no form. T23 needs an annotation fixture.
- **Anchor behaviour for C44.** Opengrep's Java `enclosing_context` for field initialisers, `static {}` blocks and enum constant bodies is unmeasured. Add it to C25's fixture set: T31 uses synthetic records only.
- **Risk-order note.** An early sources-only shape-share run on remoting, which differs from the with-jars run by 0.16% (probe-2 §3.1), could reach the 90% STOP before the podman/lock pipeline exists.

## Limitations
- The main agent said SMTC is broken this session. No SMTC leg was run and no `sf-smtc-doctor` verdict was supplied.
- Evidence is Manual tier: direct reads of the plan documents, `build/common.py`, `tools/recall.py`, `build/generate.py:95-160`, `build/lang/python.py:50-62`, `build/surface_python.py:270-345` and `Makefile`.
- The podman argument-order semantics come from podman's documented CLI syntax and were not run.
- No tests or programs were run.

## SMTC receipt
- No leg was run. State: `refused` by the packet ("SMTC is broken in this session; read files directly"). No argv, fidelity, truncation or ref.
- The verdict is not SMTC-backed. Fallback: native reads, as listed under Limitations.

Files: <repo>/docs/plans/java-map/03-program-design.md, <repo>/docs/plans/java-map/02-architecture.md, <repo>/tools/recall.py, <repo>/build/common.py, <repo>/build/generate.py, <repo>/docs/plans/java-map/evidence/probe-1.md, <repo>/docs/plans/java-map/evidence/probe-2.md
