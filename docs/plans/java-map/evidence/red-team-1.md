# Red team 1 — Java map, Gate 2

Source: sf-red-team, 2026-09-29. Saved verbatim by the main agent.

```text
Review kind: red-team
Verdict: NEEDS REVISION
Review: independent
Subject: architecture docs/plans/java-map/02-architecture.md=9478771271f20a82516831f3f2c4007cbd419119bfbc60d6cbed6b30cb6d192a; 01-product.md=a6ce023f06110cd624b7ecf556f8a9776429f92514ef45948915b90df4208fde; evidence/probe-1.md=1475fa7e3d15160fa118204ea5f247faa938db6d6f23e62bcf023d5743ab628e; evidence/probe-2.md=c9e6eca24fd7dd0d2a21087c45f8c843ead14f4b6b40c376727f9b827986c7d6; evidence/repository-structure.md=sha256 of the pre-release text, withheld; evidence/gate2-measurements.md=eb50bfe07337be39919c2d436ff8862d5b9c686c513da77b7d7eb01e469bfaa6; evidence/threat-model-1.md=sha256 of the pre-release text, withheld
Bottom line: The oracle, surface and trust-boundary decisions are sound and well measured. But the plan has no gate that tests whether the 90% bar is reachable before about 49,000 names are classified, even though Python needed that gate and it came back STOP. On top of that, the surface leaves out facts the generator needs (return and field types), and the id rules (C12 with C5) interact with recall's exact-id key in a way that nobody can see in the output.
Findings:
  1. BLOCKER · Hard bar / Risk order · 02:61, Flow 02:56-59 · no C-row, Fit row or Flow step measures the Java shapes or the per-corpus ceiling before classification; python-map needed C20 for this and its feasibility-1 said STOP (69.7%) · 49k classifications against an unproven generator · add a C25 go/no-go gate that mirrors python-map C20
  2. MAJOR · Foundations · C10 / Capabilities 02:26, Fit 02:41 · the surface records supertypes but no `returns=`/`type=`, so `Index` cannot build holder or chain shapes (`System.out.println`, `Runtime.getRuntime().exec`) · recall misses are built in · record per-method return types and per-field types in `detail`
  3. MAJOR · Verifiability · C12 02:10, C13 02:11, recall.py:121-141 · with overloads collapsed, the oracle id depends on which overload javac picks (`bw.write(s)`→Writer.write, `bw.write(s,0,n)`→BufferedWriter.write), and recall keys on the exact id · over-matches and denominator holes nobody can see · add hierarchy groups plus a rule that keeps overrides consistent
  4. MAJOR · Coverage · Fit cross-check row 02:49 · 4 of 122 rule files carry an import; 169 simple names, 19 of them `java.lang` · C7 (4) comes out 0 because the names are never resolved · resolve against a simple-name index with ambiguous and absent buckets
  5. MAJOR · Dependencies · Fit 02:44-50, Data 02:54 · items the Fit table misses: corpus scope, `scan.sh`, floor spans, recall's `#count`/fingerprint, `test_regress.py`, the canary inputs · `regress-java` fails closed on test sources, or drops points without saying so · add the rows
  6. MINOR · Sizing · 02:63 · the 49,198 count covers 6 of 20 releases and leaves out the C13 additions · slices get sized from a wrong number · size Gate 4 from the surface file the first slice emits
Checked clean: Security (C16–C23 take D1–D8 over one for one, C24 records the transferred risk; the missing canary inputs are carried in finding 5(e))
Threat model: MODELED (supplied; threat-model-1.md, D1–D8 adopted as C16–C23, transferred risk accepted as C24)
Limitations: SMTC is broken in this session (the packet says so), so every code claim is Manual tier from direct file reads. The feasibility ceiling itself is not measured.
```

**What the architecture is for:** it gives Java what Go and Python have. It builds a JDK 8–27 surface with javac's `ct.sym`, a `JavacTask` oracle that shares the surface's resolver, and a generator for `build/lang/java.py`. Recall is measured map-alone on remoting and Stapler against the Gate 1 bar (C7: 0 unreviewed, at least 90% recall per corpus, and a cross-check count of 0).

## Findings

### 1. BLOCKER: nothing tests whether 90% is reachable before classification starts
- **Lens:** Hard bar / Risk order.
- **Where:** `02-architecture.md:61` (Constraints) and Flow `:56-59`.
- **Evidence (Manual):**
  - The Constraints bullet (`:61`) says Java matching is "unmeasured beyond one row" and that "the 90% bar is unproven until then". Nothing acts on that sentence:
    - no C-row owns the measurement;
    - no Fit row produces it;
    - Flow step 2 goes straight from surface to "A human classifies".
  - The precedent: python-map `02-architecture.md:18` (C20) added exactly this gate after red-team-2 finding 3. The first run of that gate, `python-map/evidence/feasibility-1.md`, gave **STOP** at 69.7% and 69.2% on the worst-case entry set. The same question came back unfavourable once already.
  - Java-specific reasons the ceiling is uncertain:
    - probe-2 §3.3 (`probe-2.md:142-148`): some JDK method calls have a receiver that is a project or third-party type, an implicit `this`, or `this.`/`super.`. That is 77+86+9 = 172 of 3,806 calls (4.5%) in remoting and 58+45+6 = 109 of 2,631 (4.1%) in Stapler. Expanding over JDK supertypes cannot reach these. Whether the engine's own class hierarchy (ENGINE-NOTES §4, measured only for taint dispatch) reaches them through a typed metavariable is unmeasured.
    - ENGINE-NOTES §9 (`:369-374`): Go's typed metavariables missed untyped call results and package variables. Go still lost about 10% to struct fields declared in other files (`:406`).
    - For Java, only `run((String $X))` is recorded (`ENGINE-NOTES.md:291`).
    - Also unmeasured:
      - imports and static imports;
      - canonical nested names (`Map.Entry`);
      - whether a generic type matches its erased form (spec `:564` asserts it without a measurement);
      - `var` locals (10 in Stapler main);
      - method references.
  - The id join is untested too. probe-1 spells ids in binary form (`$`) and probe-2 in canonical form, and the two outputs were never compared. `recall.py`'s not-in-surface check, which the plan makes fatal for Java (`02:33`), therefore meets C12–C14 for the first time in a real run.
- **Consequence:** CLAUDE.md Strategy step 5 is broken. The irreplaceable human work (2.1× Python's) is spent before anyone knows whether the generator can reach 90%.
- **Smallest fix:** add C25, modelled on python-map C20. Before any classification slice:
  1. Run the oracle on pinned remoting and Stapler. Report the share of sites per form: qualified or static call, `new`, receiver declared as a local/field/parameter, subtype receiver, chained call-result receiver, field holder (`System.out`), implicit `this` or project subclass, `var`, method reference, field write.
  2. Measure each Java shape on a fixture and record it as ENGINE-NOTES §9b.
  3. Check that the oracle ids are a subset of the surface on both corpora.
  4. State the ceiling per corpus. If it is below 90% on either corpus, reopen Gate 1.

### 2. MAJOR: the surface leaves out the return and field types the generator needs
- **Lens:** Foundations.
- **Where:** Capabilities `02:26`; Fit `02:41` (the `Index` export).
- **Evidence (Manual):**
  - Each surface line carries only first and last release, supertypes and module (`02:26`).
  - Python's `Index` reads `bases=`, `returns=` and `type=` (`build/lang/python.py:81-100`) to build constructor and holder shapes.
  - Go's chained-constructor shape took `Decoder.Decode` recall from 1/4 to 13/13 (`ENGINE-NOTES.md:390-395`).
  - In Java the same need is concrete:
    - `System.out.println` resolves to `java.io.PrintStream.println` (probe-2 `:40` gives `java.lang.System.out` as an id). Matching it needs `System.out`'s type.
    - `Runtime.getRuntime().exec(..)` needs `getRuntime` to return `Runtime`.
    - `url.openConnection().getInputStream()` needs the same kind of fact.
- **Consequence:** the generator can only emit shapes for receivers whose type is written down. Chained and holder sites miss by construction, and this is found only after classification.
- **Smallest fix:**
  - C10 records `returns=` for each method: the erased union over its collapsed overloads.
  - C10 records `type=` for each non-constant field.
  - Say in the `Index` row that `java.py` consumes them, as Python's `Index` does.

### 3. MAJOR: C12 with collapsed overloads makes recall's exact-id key unreliable
- **Lens:** Verifiability.
- **Where:** C12 `02:10`, C13 `02:11`, Constraints `02:62`; `tools/recall.py:121-141`; `build/common.py:171-183`.
- **Evidence:**
  - Checked with `javap` on the pinned JDK 27. `BufferedWriter` declares `write(int)`, `write(char[],int,int)` and `write(String,int,int)`. `Writer` also declares `write(char[])` and `write(String)`.
  - So `bw.write(s)` resolves to `java.io.Writer.write`, while `bw.write(s,0,n)` resolves to `java.io.BufferedWriter.write`. The same holds for `FileInputStream.read` against `InputStream.read` (probe-2 `:45`).
  - Under C5, a rule matches a method name, not an overload, so it cannot tell these apart.
  - `recall.py` scores `(exact api, role)` pairs. The only cross-id covering is `name_groups`, which applies to `via: import` entries only.
- **Consequence:**
  - An expanded `Writer.write` rule scores as "extra" on every override site (`recall.py:139-141`).
  - If the classifier follows the design spec's "map the interface method, not each implementation" and excludes the override, those sites fall out of the denominator. The point that hits them still counts as an over-match.
  - If the generator removes overriding subtypes from the parent's expansion, it creates misses instead.
  - Precision and recall move in directions the output does not show.
- **C13 wording problem:** "the nearest public supertype of the receiver's static type that has the member" (`02:11`) returns a *project* type when the receiver is a project subclass. It should say "nearest public JDK type".
- **Smallest fix:** a Gate 2 decision that does three things:
  1. Ids with the same member name along a supertype chain and the same label form a hierarchy group. Its members cover each other in recall and precision, extending `name_groups`.
  2. `validate.py` requires an override to carry its parent's labels, or a stated reason for differing.
  3. The generator's subtype-expansion rule is stated.
  - Also fix C13's wording.

### 4. MAJOR: the C7 (4) cross-check method cannot resolve the rules' names, so it reports 0 without checking
- **Lens:** Coverage.
- **Where:** the Fit cross-check row, `02:49`.
- **Evidence (Manual; I parsed `../opengrep/tests/semgrep-rules/java` with PyYAML):**
  - Only 4 of 122 rule files contain an `import` in a pattern.
  - Across the non-metadata pattern text there are 169 distinct capitalised simple names, of which 19 are `java.lang`.
  - Unresolvable by "the rule's imports or java.lang": `Cipher`, `MessageDigest`, `ObjectInputStream`, `DocumentBuilderFactory`, `SSLContext`, `Files`, `ScriptEngine`, `InitialDirContext`, `ServerSocket`.
  - Ambiguous: `Connection`, `List`, `Path`, `Cookie`, `Context`, `Logger`, `Query`, `Message`.
  - Mixed with non-JDK names: `HttpServletRequest` (18 typed uses), Spring, Ognl.
  - There are also C6 constants such as `XMLConstants.ACCESS_EXTERNAL_DTD` (9 uses) and `XMLInputFactory.SUPPORT_DTD`, which by design are not surface names.
- **Consequence:** unresolved names drop out, and the check prints 0 by construction. That is CLAUDE.md's "a script that reports success on zero work".
- **Smallest fix:**
  - Resolve simple names (typed-metavariable types, `new X(`, `X.m(`) against a simple-name index of the surface's types over all releases.
  - Put each name in one of these buckets:
    - unique JDK;
    - ambiguous, with its candidates;
    - absent from the JDK;
    - C6 constant, out of scope;
    - member-name only (`$X.readObject(`).
  - Dispose of the ambiguous and absent names by hand, as `crosscheck-names.md` did for Python.
  - Refuse empty input, and print every bucket's count.

### 5. MAJOR: the Fit table misses shared-layer points that would stop `regress-java` or lose data silently
- **Lens:** Dependencies.
- **Where:** Fit `02:44-50`, Data `02:54`, Flow `02:59`.
- **Evidence (Manual):**
  - (a) **Corpus scope.**
    - Stapler's `corpus.yaml:29-32` entry has no `paths` or `exclude`, and the corpus has 345 `.java` files against 276 under `src/main/java`.
    - The lock is compile-scope (C18, C19), so test sources and `core/maven-example` would give javac errors. C21 then fails `regress-java`.
    - The Fit row for `corpus.yaml` names no scope. threat-model-1 T4 carry-over (`:133`) asks for it.
  - (b) **`tools/scan.sh` has no Fit row.**
    - `--timeout 0` applies only in `SCAN_FILES` mode (`scan.sh:28-44`).
    - Flow step 4 runs plain `scan.sh`, yet subtype-expanded rules will be large. This is python C72's silent point loss (`ENGINE-NOTES.md:530-535`).
    - `test-rules.sh` also lacks `--timeout 0` (CLAUDE.md Known limit (g)).
  - (c) **Floor spans have no owner.**
    - The floor's "point inside the annotated declaration" (C11) needs declaration spans, and nothing owns producing them.
    - `floor.py` is line-based. If the oracle emitted a new `#` line for spans, `recall.py:78-84` would exit 2 on it.
  - (d) **The recall row is incomplete.**
    - It leaves out C20's fingerprint check and the new `#count` categories (`module-info`, `unicode-escape`, erroneous supertype, error file).
    - Adding them to `COUNTED` (`recall.py:35`) changes the text of Python's TOTAL line (`:95,158`).
    - C17 drops JDK elements from modules the surface does not list (tool modules) with no count, where red-team-2 finding 2's precedent is a counted category.
  - (e) **Missing test and fixture inputs.**
    - `tests/tools/test_regress.py` (repository-structure `:62`) is not in the Fit table.
    - §Data lists none of the verification inputs: the TJ1 canary jar, the TJ4 `module jdk.canary` corpus, the TJ7 `\u000a` fixture, the TJ8 symlink fixture. This is the precedent of python red-team-2 finding 5.
  - (f) **`forms_for` gaps.**
    - Java kinds named `field`/`type` fall into Go branches (`recall.py:53-59`).
    - A constructor reference (`File::new`, form `ref` for a type) lands in neither the forms nor the values set (`:133-135`), so it is dropped without a count.
- **Smallest fix:**
  - Add Fit rows for `corpus.yaml` scope, `scan.sh` (`SCAN_FILES` with the oracle's file list), the owner of floor spans, the recall additions (including an `excluded-module` count), `test_regress.py` and the Java kind names.
  - Add the canary and fixture corpora to §Data.

### 6. MINOR: the surface size cannot be used to plan slices yet
- **Lens:** Sizing.
- **Where:** `02:63`.
- **Evidence (Manual):**
  - The 49,198 names are a union over 6 of the 20 releases (`probe-1.md:91`).
  - Incubators admitted by C3 were never enumerated (`jdk.incubator.httpclient` 9–10 and `jdk.incubator.concurrent` 19–20 show "–" at `probe-1.md:166,168`). Nor were the C13 inherited-under-each-public-type additions.
  - On a split-module surface a glob cannot span packages (`common.py:128-141`), so each bulk exclusion covers one package.
- **Smallest fix:** as python-map C23 did (`02-architecture.md:21`), Gate 4 sizes slices from the surface file the first slice emits.

## Checked clean
- **Security:** threat-model-1's D1–D8 are adopted one for one as C16–C23, and C24 records the transferred risk with its owner. The missing canary and fixture inputs are carried in finding 5(e). I did not re-model any threat.

## Limitations
- The packet states that SMTC is broken in this session, and no `sf-smtc-doctor` verdict was supplied. All evidence comes from direct reads (Manual tier):
  - the plan documents, `recall.py`, `common.py`, `build/lang/python.py`, `scan.sh`, `corpus.yaml` and `test_regress.py`;
  - a PyYAML parse of the bundled Java rules;
  - one `javap` run on the pinned JDK 27.
- The feasibility ceiling, the engine's Java shapes, and the scale of the id mismatch in finding 3 are unmeasured. Finding 1 is a risk assessment, not a measured ceiling.
- The simple-name count in finding 4 comes from a regex heuristic, so it is approximate.

## SMTC receipt
| Operation | argv (redacted) | Status | Outer/inner | Fidelity / truncation | Interpretation |
|---|---|---|---|---|---|
| search symbol / inspect symbol | not issued | unsupported (packet: "SMTC is broken in this session") | n/a | n/a | fell back to direct reads under the packet's instruction; the verdict is not SMTC-backed. To rerun on SMTC: `sf-smtc-doctor health` |

Relevant files:
- <repo>/docs/plans/java-map/02-architecture.md
- <repo>/docs/plans/python-map/02-architecture.md (C20, C23 precedents)
- <repo>/docs/plans/python-map/evidence/feasibility-1.md
- <repo>/tools/recall.py
- <repo>/build/common.py
- <repo>/build/lang/python.py
- <repo>/tools/scan.sh
- <repo>/corpus.yaml
