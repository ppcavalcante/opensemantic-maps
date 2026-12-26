# Feasibility 1: can pattern rules reach 90% of JDK sites on remoting and Stapler? (slice 4; C25, C40, C54, C64, C65)

Branch `java-map`, base `e3a681e` (the slice 3 presentation commit). Evidence only; the go/no-go input for slices 5–6.

This is revision 3. Revision 2 answered the round-1 code review and red team and applied C64. Revision 3 answers round 2 and applies C65, which amends C64.

## Verdict

```
Verdict: GO
```

The rule (C64 as amended by C65):
- Every oracle site is scored against rules generated from the surface for every id.
- A generated (id, form family) pair is **admitted** on a corpus when at least 80% of its engine results land on a line holding an oracle site of the same id.
- Only admitted pairs credit a site.
- GO needs the **admitted ceiling without annotation uses** ≥ 90.0% on both corpora, and 0 oracle ids outside the surface.

| corpus | sites | **admitted ceiling without annotation (deciding)** | admitted ceiling | unfiltered ceiling without annotation | unfiltered ceiling | matched-class ceiling without annotation | matched-class ceiling | annotation share | ids outside the surface |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| remoting | 5,797 | **95.55%** (4,809/5,033) | 96.14% (5,573/5,797) | 96.05% (4,834/5,033) | 96.57% (5,598/5,797) | 92.49% | 93.48% | 13.18% | **0** |
| stapler | 5,330 | **92.91%** (2,949/3,174) | 95.78% (5,105/5,330) | 93.79% (2,977/3,174) | 96.30% (5,133/5,330) | 85.26% | 91.22% | 40.45% | **0** |

Both deciding numbers are ≥ 90.0% and both outside-surface counts are 0, so the result is **GO**.

Stapler's margin is 2.91 points, which is 92 sites of 3,174.

The admitted ceilings with annotation uses are higher on both corpora, so annotation uses do not carry the verdict. The matched-class ceiling without annotation uses is 85.26% on Stapler. It is printed but does not decide.

## The precision rule and what it dropped

`feasibility.py --per-site` works as follows:
1. **Split each rule by form family.** It splits each generated rule (one per oracle id and class) into one engine rule per form family. The families:
   - `typed`: a typed receiver or qualified name in all its written forms, including the import-guarded simple name;
   - `objname`: `$X.m` on Object's final methods;
   - `chain`: named producers through `returns=`;
   - `chain-any`: any producer, for Object's final methods;
   - `this`: unqualified, `this.`, `super.` or `$C.this.` calls in a subclass scope;
   - `holder`: a call on a JDK field;
   - `inhfield`: an inherited field;
   - `ref`: a method or constructor reference.
2. **Pool the results.** Each (id, family) pair gets its own results, pooled over the class runs and deduplicated.
3. **Measure precision.** A pair's precision is the share of those results whose line span holds an oracle site of that id, in any class.
4. **Admit and credit.** Pairs at ≥ 80% are admitted. A site is credited when a result of an admitted pair of its own id, from its own class's run, spans its line.

The per-pair table is in `scan-results/feasibility/per-site/<corpus>.pairs.tsv` (id, family, results on a site, results, precision, admitted or dropped).

Pairs dropped, from the final run:
- remoting: 10 of 867;
- stapler: 13 of 643.

| corpus | id | family | on a site / results |
|---|---|---|---|
| remoting | `java.lang.Object.notifyAll` | objname | 13/19 (68.42%) |
| remoting | `java.util.Collection.isEmpty` | typed | 3/4 |
| remoting | `java.util.concurrent.ConcurrentMap.remove` | typed | 3/4 |
| remoting | `javax.net.ssl.X509ExtendedTrustManager.checkClientTrusted`, `…checkServerTrusted` | typed | 4/6 each |
| remoting | `java.io.FilterInputStream.read` | this | 2/3 |
| remoting | `java.io.OutputStream.flush` | holder | 1/5 |
| remoting | `java.util.Map.get`, `java.nio.ShortBuffer.get` | chain | 3/5 each |
| remoting | `java.util.stream.Stream.filter` | chain | 2/7 |
| stapler | `java.lang.StringBuilder.append` | chain | 6/10 |
| stapler | `java.lang.CharSequence.toString` | chain | 7/16 |
| stapler | `java.io.PrintWriter.append` | chain | 3/10 |
| stapler | `java.lang.StringBuffer.append`, `…toString` | chain | 1/10, 0/1 |
| stapler | `java.util.Collection.iterator`, `…toArray`, `java.util.Map.isEmpty`, `java.util.stream.IntStream.allMatch` | chain | 1/2, 0/2, 0/1, 1/2 |
| stapler | `java.io.FilterWriter.write` | this | 5/8 |
| stapler | `java.lang.reflect.AnnotatedElement.getAnnotations`, `…isAnnotationPresent` | typed | 2/4, 1/2 |
| stapler | `java.util.zip.GZIPInputStream.read` | typed | 1/2 |

Most drops on Stapler are name-matched chain producers. This is the precision cost of chaining on a producer's name: chain-call loses 19 of its 216 sites there. Slice 5's generator does not emit a form that fails the 80% rule on both corpora (C65).

### Per class (final run)

| class | remoting admitted / unfiltered / total (pairs dropped) | stapler admitted / unfiltered / total (pairs dropped) |
|---|---|---|
| static-call | 603 / 603 / 603 (0/123) | 444 / 444 / 444 (0/99) |
| receiver-call | 2,272 / 2,283 / 2,285 (4/430) | 1,528 / 1,532 / 1,532 (3/316) |
| subtype-receiver-call | 251 / 254 / 318 (1/48) | 76 / 76 / 91 (0/29) |
| chain-call | 208 / 213 / 214 (2/66) | 197 / 216 / 216 (6/57) |
| holder-call | 58 / 59 / 59 (1/9) | 8 / 8 / 8 (0/4) |
| this-call | 109 / 111 / 119 (1/37) | 49 / 54 / 62 (1/8) |
| new | 666 / 666 / 666 | 360 / 360 / 360 |
| anonymous-new | 16 / 16 / 16 | 21 / 21 / 21 |
| ctor-chain | 37 / 37 / 37 | 18 / 18 / 18 |
| ctor-ref | — | 4 / 4 / 4 |
| static-field-ref | 537 / 537 / 538 | 159 / 159 / 159 |
| instance-field-ref | 12 / 12 / 12 | 7 / 7 / 7 |
| field-write | 2 / 2 / 2 | — |
| annotation | 764 / 764 / 764 | 2,156 / 2,156 / 2,156 |
| method-ref | 11 / 11 / 12 | 10 / 10 / 12 |
| typevar-receiver-call | 3 / 3 / 4 | 5 / 5 / 8 |
| untyped-chain-call | 12 / 15 / 32 (1/20) | 58 / 58 / 110 (4/46) |
| foreign-field-receiver | 2 / 2 / 37 | 4 / 4 / 38 |
| project-receiver-call | 10 / 10 / 74 | 1 / 1 / 56 |
| project-super-member | — | 0 / 0 / 7 |
| var-receiver-call | 0 / 0 / 5 | 0 / 0 / 21 |

The engine reported warnings in one class run: remoting receiver-call, 2 warnings (NoTokenLocation). Every other class run had 0. Every run scanned every listed file with 0 errors of level `error`.

## Diamond and override lookup (red team F3) and Object's name-only forms (F2)

Two generator changes went in before the final run. Neither was tuned to the bar.
- **Override lookup (C27(3) without entries).** A typed form's receiver types are the id's type and its JDK subtypes (the `bases=` closure). The closure now stops at a subtype that declares the member itself, meaning a surface id `S.m` not flagged `inherited`. Member lookup from there reaches that declaration first. The same pruning applies to the subclass scopes of this-call and inherited fields.
- **Object's name-only forms** are now emitted only for Object's final methods (`getClass`, `notify`, `notifyAll`, `wait`), as the this-call fixture comment says. These forms are `$X.m`, a bare or `this.` call with no scope, and the `.*` producer chain.

Before and after, both runs with C65's 80% rule. "Before" is a copy of `feasibility.py` with only these changes reverted. It reproduces the red team's round-2 figures exactly:

| | remoting admitted / unfiltered (without annotation) | stapler admitted / unfiltered (without annotation) | pairs dropped |
|---|---|---|---|
| before | 95.41% (4,802) / 97.58% (4,911) | 91.15% (2,893) / 94.90% (3,012) | 34/877, 44/655 |
| after | **95.55%** (4,809) / 96.05% (4,834) | **92.91%** (2,949) / 93.79% (2,977) | 10/867, 13/643 |

Pair precision before → after, on the pairs the red team named:

| pair | remoting | stapler |
|---|---|---|
| `java.io.Closeable.close` typed | 5/43 → 5/5 | 0/20 → no results |
| `java.lang.CharSequence.isEmpty` typed | — | 7/26 → 7/7 |
| `java.lang.Throwable.getCause` typed | 12/12 → 12/12 | 5/15 → 5/5 |
| `java.lang.Object.toString` objname | 11/52 → no form | 40/100 → no form |
| `java.lang.Object.toString` typed | 1/20 → 1/1 | 26/43 → 26/26 |
| `java.lang.Object.equals` objname | 5/46 → no form | 4/63 → no form |

The changes raise the admitted ceiling and lower the unfiltered ceiling. The recall they cost is real:
- **Overloads are collapsed in the surface.** A subtype that redeclares one overload hides every overload of that name. For example, `ByteBuffer.position(int)` and `limit(int)` were redeclared covariantly in Java 9, so the surface has `java.nio.ByteBuffer.position` with `added=9`. That removes ByteBuffer from `Buffer.position`'s receivers, including the no-argument getter, which ByteBuffer still inherits. remoting's `Buffer.position` pair drops from 60 to 26 results, all on sites, and subtype-receiver-call's unfiltered count falls from 318 to 254.
- **this-call loses Object's non-final methods.** A bare `toString()` was 4/5 admitted on remoting and 4/4 on Stapler. Admitted this-call sites fall from 116 to 109 on remoting and from 53 to 49 on Stapler.

**T25 (slice 5) owns the generator's real lookup rule.** That is C27(3), entry-based, with overloads and release ranges. These numbers show only that a declaration-aware closure is needed, and what it buys.

## From round 1 to now (the red team's accounting)

The red team's round-2 review accounts for the change in Stapler's deciding number since round 1, in sites:
- real generator gains: +153;
- the policy change from C64 to C65: −90;
- name-only forms: −31.

That is the red team's decomposition, quoted, not re-derived here. This run's own steps, all on Stapler without annotation uses:
- round 2, C64 unfiltered: 94.90% (3,012);
- this run's "before" under C65: 91.15% (2,893), a drop of 119 sites from the admission rule alone;
- after F2 and F3: 92.91% (2,949).

## How the per-site rules are generated (C64)

The forms are those of the class fixtures' hand-written rules (ENGINE-NOTES §9b). The receiver types come from the declaration-aware closure above. Each type is written qualified, and also by simple name: unguarded for java.lang, otherwise under an import guard.

The generic forms are `""`, `<$A>`, `<$A, $B>`, `<?>`, `<? extends $A>`, `<? super $A>`, `<?, ?>`, `<$A, ?>` and `<?, $B>`. There are also:
- array elements;
- classic-`for` header scopes, with and without an update clause;
- `catch (T $X) { ... }` scopes;
- `$T.class.m` for Class;
- a `var $X = new T(...)` scope.

Run against the shape fixtures as a corpus, the generator finds every hit line of every matched class (slice-4.md, revision 2, "Generator against the fixtures").

To keep rule size down, a subtype is kept only when its simple name occurs somewhere in the corpus files. A typed form needs the type's name written, so this pruning cannot drop a match.

### What the ceilings are, and are not

- **The admitted ceiling is recall through forms whose precision was measured on the same corpus.** It is the best a generator emitting only those forms could reach. It is not the product's recall. That comes from slice 6's `regress-java`, per mapped id, with slice 5's generator.
- **Precision counts a result as right when its span holds a site of the same id.** Two consequences:
  - a chain result spanning several lines can contain a site it did not produce;
  - the import guard's cost is that a same-named project type which shadows the import inside the file is typed as the JDK one.
- **The 80% rule is per corpus.** A pair admitted on one corpus can be dropped on the other.
- **Id assignment by the generator is untested until T25 (slice 5).** That includes which id it reports when an interface member is reachable along two paths (03 Least confident 2).
- **Sites behind a `\u` escape:** there are 0 on either corpus.

## The vocabulary change

C40's 18 classes are now 22. The four new classes were split out along the engine's typing boundary (ENGINE-NOTES §9b). Over the 18 classes slice 2 committed, the matched-class rule gives 45.26% on remoting (2,624/5,797) and 59.32% on stapler (3,162/5,330), computed on slice 3's `scan-results/java-map/<c>.shapes`. The deciding number is now per site and per pair. A site in a split class is scored with its parent class's forms, so the number hardly depends on the split.

| new class | taken from | definition (oracle, `JavaMap.java`) | remoting | stapler |
|---|---|---|---:|---:|
| `untyped-chain-call` | chain-call | the receiver is a call to a project method, to a method of a JDK module the surface excludes, or to a JDK method whose declared return type is a type variable | 32 | 110 |
| `foreign-field-receiver` | receiver-call, subtype-receiver-call, instance-field-ref, field-write | the receiver (or an array access's base) is a project field that no lexically enclosing class declares; a class literal is no field | 37 | 38 |
| `project-super-member` | this-call, holder-call, instance-field-ref, field-write | a JDK member used with no receiver or on `this`/`super` (or a call on a JDK field so used) that is inherited through a project supertype | 0 | 7 |
| `typevar-receiver-call` | receiver-call, subtype-receiver-call | a call whose JDK-typed receiver's static type is a type variable (code review MINOR 3) | 4 | 8 |

Two oracle defects, both fixed, are independent of the splits:
- **Class literal as a JDK field.** A class literal receiver of a JDK type (`List.class.isAssignableFrom(t)`) was classed `holder-call`, because javac resolves `.class` to a synthetic field. That was fixed in revision 1.
- **Class literal as a foreign field.** A class literal of a project class declared in another file (`Other.class.getName()`) was classed `foreign-field-receiver`, for the same reason. That is fixed here (code review MAJOR 1, red team finding 4).

Both are now `receiver-call`. Revision 1 overstated foreign-field-receiver's counts by these sites (42 → 37 on remoting, 53 → 38 on stapler).

Class counts against slice 3's run. The oracle's site TSVs are byte-identical between the two runs (`diff` of their non-`#` lines is empty):

| class | remoting before → after | stapler before → after |
|---|---|---|
| receiver-call | 2,318 → 2,285 | 1,569 → 1,532 |
| subtype-receiver-call | 322 → 318 | 91 → 91 |
| chain-call | 246 → 214 | 326 → 216 |
| holder-call | 63 → 59 | 20 → 8 |
| this-call | 119 → 119 | 63 → 62 |
| instance-field-ref | 12 → 12 | 10 → 7 |

## Commands

The witness is 04-slices "Witness commands", Slice 4 (2), as written, with `PY=.venv/bin/python` and `JH=$(sed -n 's/^JAVA_HOME := //p' Makefile)`:
1. slice 3's block (4), into `scan-results/feasibility/`;
2. the engine on each `tests/java/oracle/shapes/*.java`;
3. `feasibility.py`;
4. the per-site run below, added after it.

The exact script is in slice-4.md.

```
$PY docs/plans/java-map/evidence/feasibility.py \
  --shapes scan-results/feasibility/remoting.shapes scan-results/feasibility/stapler.shapes \
  --fixtures tests/java/oracle/shapes --engine-json scan-results/feasibility/engine \
  --oracle scan-results/feasibility/remoting.tsv scan-results/feasibility/stapler.tsv \
  --surface coverage/java-api-surface.txt \
  --per-site --files scan-results/feasibility/remoting.files scan-results/feasibility/stapler.files \
  --corpora corpus --engine "$OG" --scratch scan-results/feasibility/per-site
```

Block (4)'s checks printed:
- remoting: `exit=0`, 1 `#jdk`, 0 `error-file`, 4,449 `call` rows, 22 `System.getProperty` calls;
- stapler: `exit=0`, 1 `#jdk`, 0 `error-file`, 2,969 `call` rows, 5 `System.getProperty` calls.

Both `feasibility.py` runs exited 0. The per-site run's full output, whose first part is the plain run's output:

```
fixtures:
  shape annotation: matched (hit lines 9, miss lines 1)
  shape anonymous-new: matched (hit lines 5, miss lines 1)
  shape chain-call: miss (hit lines 8, miss lines 1) wrong: chain-call.java:24 miss
  shape ctor-chain: matched (hit lines 3, miss lines 1)
  shape ctor-ref: matched (hit lines 3, miss lines 1)
  shape field-write: matched (hit lines 4, miss lines 1)
  shape foreign-field-receiver: miss (hit lines 10, miss lines 1) wrong: foreign-field-receiver.java:31 hit, foreign-field-receiver.java:32 hit, foreign-field-receiver.java:37 hit, foreign-field-receiver.java:38 hit, foreign-field-receiver.java:39 hit, foreign-field-receiver.java:40 hit, foreign-field-receiver.java:41 hit, foreign-field-receiver.java:42 hit, foreign-field-receiver.java:43 hit, foreign-field-receiver.java:44 hit
  shape holder-call: matched (hit lines 6, miss lines 1)
  shape instance-field-ref: matched (hit lines 4, miss lines 2)
  shape method-ref: miss (hit lines 6, miss lines 1) wrong: method-ref.java:22 hit, method-ref.java:23 hit
  shape new: matched (hit lines 8, miss lines 1)
  shape project-receiver-call: miss (hit lines 4, miss lines 1) wrong: project-receiver-call.java:19 hit, project-receiver-call.java:20 hit, project-receiver-call.java:21 hit
  shape project-super-member: miss (hit lines 5, miss lines 1) wrong: project-super-member.java:13 hit, project-super-member.java:14 hit, project-super-member.java:25 hit, project-super-member.java:26 hit, project-super-member.java:27 hit
  shape receiver-call: matched (hit lines 34, miss lines 2)
  shape static-call: matched (hit lines 6, miss lines 2)
  shape static-field-ref: matched (hit lines 10, miss lines 2)
  shape static-import-call: matched (hit lines 2, miss lines 1)
  shape subtype-receiver-call: matched (hit lines 7, miss lines 1)
  shape this-call: matched (hit lines 12, miss lines 1)
  shape typevar-receiver-call: miss (hit lines 3, miss lines 1) wrong: typevar-receiver-call.java:16 hit, typevar-receiver-call.java:17 hit, typevar-receiver-call.java:18 hit
  shape untyped-chain-call: miss (hit lines 4, miss lines 1) wrong: untyped-chain-call.java:21 hit, untyped-chain-call.java:22 hit
  shape var-receiver-call: miss (hit lines 4, miss lines 1) wrong: var-receiver-call.java:17 hit, var-receiver-call.java:19 hit, var-receiver-call.java:21 hit
  probe c14-java-lang-implicit: miss (hit lines 1, miss lines 0) wrong: c14-nested-names.java:21 hit
  probe c14-nested: matched (hit lines 6, miss lines 1)
  probe c22-control: matched (hit lines 2, miss lines 0) engine-warnings=1
  probe c22-escape: miss (hit lines 4, miss lines 0) engine-warnings=1 wrong: c22-unicode-escape.java:10 hit, c22-unicode-escape.java:11 hit, c22-unicode-escape.java:12 hit, c22-unicode-escape.java:13 hit
  probe c44-context: matched (hit lines 7, miss lines 0)
matched classes: static-call,static-import-call,receiver-call,subtype-receiver-call,holder-call,this-call,new,anonymous-new,ctor-chain,ctor-ref,static-field-ref,instance-field-ref,field-write,annotation
unmatched classes: project-receiver-call,chain-call,var-receiver-call,method-ref,untyped-chain-call,foreign-field-receiver,project-super-member,typevar-receiver-call
== remoting
sites: 5797
  static-call	603	10.40%	matched
  static-import-call	0	0.00%	matched
  receiver-call	2285	39.42%	matched
  subtype-receiver-call	318	5.49%	matched
  project-receiver-call	74	1.28%	miss
  chain-call	214	3.69%	miss
  holder-call	59	1.02%	matched
  var-receiver-call	5	0.09%	miss
  this-call	119	2.05%	matched
  new	666	11.49%	matched
  anonymous-new	16	0.28%	matched
  ctor-chain	37	0.64%	matched
  method-ref	12	0.21%	miss
  ctor-ref	0	0.00%	matched
  static-field-ref	538	9.28%	matched
  instance-field-ref	12	0.21%	matched
  field-write	2	0.03%	matched
  annotation	764	13.18%	matched
  untyped-chain-call	32	0.55%	miss
  foreign-field-receiver	37	0.64%	miss
  project-super-member	0	0.00%	miss
  typevar-receiver-call	4	0.07%	miss
annotation share: 13.18% (764/5797)
ceiling: 93.48% (5419/5797)
ceiling without annotation: 92.49% (4655/5033)
oracle ids outside the surface: 0
  per-site static-call	admitted 603/603	unfiltered 603/603	pairs dropped 0/123	warnings 0
  per-site receiver-call	admitted 2272/2285	unfiltered 2283/2285	pairs dropped 4/430	warnings 2
  per-site subtype-receiver-call	admitted 251/318	unfiltered 254/318	pairs dropped 1/48	warnings 0
  per-site project-receiver-call	admitted 10/74	unfiltered 10/74	pairs dropped 0/16	warnings 0
  per-site chain-call	admitted 208/214	unfiltered 213/214	pairs dropped 2/66	warnings 0
  per-site holder-call	admitted 58/59	unfiltered 59/59	pairs dropped 1/9	warnings 0
  per-site var-receiver-call	admitted 0/5	unfiltered 0/5	pairs dropped 0/3	warnings 0
  per-site this-call	admitted 109/119	unfiltered 111/119	pairs dropped 1/37	warnings 0
  per-site new	admitted 666/666	unfiltered 666/666	pairs dropped 0/101	warnings 0
  per-site anonymous-new	admitted 16/16	unfiltered 16/16	pairs dropped 0/13	warnings 0
  per-site ctor-chain	admitted 37/37	unfiltered 37/37	pairs dropped 0/13	warnings 0
  per-site method-ref	admitted 11/12	unfiltered 11/12	pairs dropped 0/8	warnings 0
  per-site static-field-ref	admitted 537/538	unfiltered 537/538	pairs dropped 0/42	warnings 0
  per-site instance-field-ref	admitted 12/12	unfiltered 12/12	pairs dropped 0/1	warnings 0
  per-site field-write	admitted 2/2	unfiltered 2/2	pairs dropped 0/1	warnings 0
  per-site annotation	admitted 764/764	unfiltered 764/764	pairs dropped 0/6	warnings 0
  per-site untyped-chain-call	admitted 12/32	unfiltered 15/32	pairs dropped 1/20	warnings 0
  per-site foreign-field-receiver	admitted 2/37	unfiltered 2/37	pairs dropped 0/10	warnings 0
  per-site typevar-receiver-call	admitted 3/4	unfiltered 3/4	pairs dropped 0/3	warnings 0
unfiltered realistic ceiling: 96.57% (5598/5797)
unfiltered realistic ceiling without annotation: 96.05% (4834/5033)
admitted ceiling: 96.14% (5573/5797)
admitted ceiling without annotation: 95.55% (4809/5033)
missed sites (no admitted pair): 224 (listed in scan-results/feasibility/per-site/remoting.missed; pair precision in scan-results/feasibility/per-site/remoting.pairs.tsv)
== stapler
sites: 5330
  static-call	444	8.33%	matched
  static-import-call	0	0.00%	matched
  receiver-call	1532	28.74%	matched
  subtype-receiver-call	91	1.71%	matched
  project-receiver-call	56	1.05%	miss
  chain-call	216	4.05%	miss
  holder-call	8	0.15%	matched
  var-receiver-call	21	0.39%	miss
  this-call	62	1.16%	matched
  new	360	6.75%	matched
  anonymous-new	21	0.39%	matched
  ctor-chain	18	0.34%	matched
  method-ref	12	0.23%	miss
  ctor-ref	4	0.08%	matched
  static-field-ref	159	2.98%	matched
  instance-field-ref	7	0.13%	matched
  field-write	0	0.00%	matched
  annotation	2156	40.45%	matched
  untyped-chain-call	110	2.06%	miss
  foreign-field-receiver	38	0.71%	miss
  project-super-member	7	0.13%	miss
  typevar-receiver-call	8	0.15%	miss
annotation share: 40.45% (2156/5330)
ceiling: 91.22% (4862/5330)
ceiling without annotation: 85.26% (2706/3174)
oracle ids outside the surface: 0
  per-site static-call	admitted 444/444	unfiltered 444/444	pairs dropped 0/99	warnings 0
  per-site receiver-call	admitted 1528/1532	unfiltered 1532/1532	pairs dropped 3/316	warnings 0
  per-site subtype-receiver-call	admitted 76/91	unfiltered 76/91	pairs dropped 0/29	warnings 0
  per-site project-receiver-call	admitted 1/56	unfiltered 1/56	pairs dropped 0/13	warnings 0
  per-site chain-call	admitted 197/216	unfiltered 216/216	pairs dropped 6/57	warnings 0
  per-site holder-call	admitted 8/8	unfiltered 8/8	pairs dropped 0/4	warnings 0
  per-site var-receiver-call	admitted 0/21	unfiltered 0/21	pairs dropped 0/9	warnings 0
  per-site this-call	admitted 49/62	unfiltered 54/62	pairs dropped 1/8	warnings 0
  per-site new	admitted 360/360	unfiltered 360/360	pairs dropped 0/69	warnings 0
  per-site anonymous-new	admitted 21/21	unfiltered 21/21	pairs dropped 0/12	warnings 0
  per-site ctor-chain	admitted 18/18	unfiltered 18/18	pairs dropped 0/6	warnings 0
  per-site method-ref	admitted 10/12	unfiltered 10/12	pairs dropped 0/7	warnings 0
  per-site ctor-ref	admitted 4/4	unfiltered 4/4	pairs dropped 0/1	warnings 0
  per-site static-field-ref	admitted 159/159	unfiltered 159/159	pairs dropped 0/32	warnings 0
  per-site instance-field-ref	admitted 7/7	unfiltered 7/7	pairs dropped 0/2	warnings 0
  per-site annotation	admitted 2156/2156	unfiltered 2156/2156	pairs dropped 0/8	warnings 0
  per-site untyped-chain-call	admitted 58/110	unfiltered 58/110	pairs dropped 4/46	warnings 0
  per-site foreign-field-receiver	admitted 4/38	unfiltered 4/38	pairs dropped 0/20	warnings 0
  per-site project-super-member	admitted 0/7	unfiltered 0/7	pairs dropped 0/2	warnings 0
  per-site typevar-receiver-call	admitted 5/8	unfiltered 5/8	pairs dropped 0/5	warnings 0
unfiltered realistic ceiling: 96.30% (5133/5330)
unfiltered realistic ceiling without annotation: 93.79% (2977/3174)
admitted ceiling: 95.78% (5105/5330)
admitted ceiling without annotation: 92.91% (2949/3174)
missed sites (no admitted pair): 225 (listed in scan-results/feasibility/per-site/stapler.missed; pair precision in scan-results/feasibility/per-site/stapler.pairs.tsv)
```

`sites` counts the shapes file's rows. A site whose line holds two classes for one id is two rows, so the denominators are 20 above the oracle TSV's site rows (5,777 and 5,310).

## Judgement calls (repeated in slice-4.md)

1. **C65's 80% rule, as implemented.**
   - Precision is per (id, family), pooled over class runs, on each corpus alone.
   - "On a site" means the result's span holds a site of the same id in any class.
   - A site is credited only by its own class's run of an admitted pair.
2. **The declaration-aware closure (F3)** is decided by name, because overloads are collapsed in the surface. It hides inherited overloads, for example `Buffer.position()` on a ByteBuffer, and costs that recall. T25 owns the real rule.
3. **Object's name-only forms are restricted to its final methods (F2).** This drops an admitted `toString()` this-call form: 4 sites on each corpus.
4. **The four-class vocabulary split.** The deciding number hardly depends on it.
5. **The red team's round-1-to-now accounting** is quoted, not re-derived.
