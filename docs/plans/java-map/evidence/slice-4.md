# Slice 4 evidence: feasibility (C25, C40, C54)

## Engineering

sf-implement built this on 2026-10-02, on base commit e3a681e. The red and green lines for each row are in [tdd-slice-4.md](tdd-slice-4.md). The result and the verdict are in [feasibility-1.md](feasibility-1.md); the engine measurements are in `docs/ENGINE-NOTES.md` §9b.

### What was built

- **`docs/plans/java-map/evidence/feasibility.py`** (T43; C40; C61 (3)). It is built to 03's declaration, and `--engine-json` takes a directory.
  - It reads the oracle's shapes files: the first line must be `#shapes`, every row's class must be in that line, and every corpus must carry the same vocabulary.
  - It reads every `<name>.java` under `--fixtures` and requires `<name>.json` in `--engine-json` for each. Fixture lines carry markers:
    - `// shape: <class> expect: hit|miss` marks a class line;
    - `// probe: <name> expect: hit|miss` marks a §9b probe, which is reported apart and is never a class.
  - A class or probe is matched when it has at least one hit line, every hit line is the start line of an engine result, no miss line is, and the JSON has no error of level `error`. A `warn`, such as PartialParsing, is printed but does not disqualify, because the lines it hides already miss.
  - Per corpus it prints the share of each class, the matched mark, the annotation share, `ceiling`, `ceiling without annotation` and `oracle ids outside the surface: N`, followed by each outside id.
  - It exits 1 with an empty stdout when:
    - the shapes vocabulary and the fixtures' classes differ;
    - a shapes file lacks its `#shapes` line;
    - a fixture has no JSON;
    - any input is empty.
- **`tests/java/oracle/shapes/`**: one `<class>.java` and one hand-written `<class>.yaml` for each of the 22 classes. There are three probe fixtures:
  - `c14-nested-names` for C14;
  - `c22-unicode-escape` for C22;
  - `c44-enclosing-context` for C44.

  Two other-file superclasses sit in `base/` (`ForeignBase.java`, `ProjectSuperBase.java`). They are compiled with the fixtures by T14, and the engine never scans them, since the witness globs `shapes/*.java` only. Method and constructor references and annotation uses are covered by their own class fixtures (`method-ref`, `ctor-ref`, `annotation`).
- **`tools/oracle/java/JavaMap.java`**: four classes split out, and two class-literal fixes. See "The vocabulary change".
- **`tests/tools/test_java_map.py`**: a new test, `test_T14_each_shape_fixture_line_gets_its_marked_class`. It runs the oracle over every shape fixture plus `base/` and checks three things:
  - each `expect: hit` line holds a site of its class;
  - no `expect: miss` line does;
  - the marked classes equal the `#shapes` vocabulary.

  This pins both the oracle's classification and the fixtures' honesty: a fixture line marked with a class the oracle does not give it fails the test, as `receiver-call.java:56` did when first drafted.
- **`tests/tools/test_java_feasibility.py`**: T43's three cases as the row states, and five more from the review and C64 (revision 2 below).
- **`tests/java/oracle/basic/expected.shapes`**: its `#shapes` line is regenerated (see Deviations).

### The vocabulary change

These are the four splits (feasibility-1.md has the definitions and counts):
- `untyped-chain-call` from chain-call;
- `foreign-field-receiver` from receiver-call, subtype-receiver-call, instance-field-ref and field-write;
- `project-super-member` from this-call, holder-call, instance-field-ref and field-write;
- `typevar-receiver-call` from receiver-call and subtype-receiver-call (revision 2, code review MINOR 3).

All four come from one reason, measured on the engine: it types a receiver only from a declaration it can see in the file, or from the expression itself, or from a JDK producer chained through `returns=`. It infers no return types, follows no class hierarchy and does no subtyping (§9b). Each new class holds the sites of one such gap, taken out of a class whose other sites the engine reaches.

The same rule was applied wherever the mechanism occurs, including where it holds 0 corpus sites (project-super-member on remoting). Classes whose misses come from another mechanism were left whole and count as misses: project-receiver-call, var-receiver-call and method-ref.

`JavaMap.java`:
- `callShape`:
  - a chain whose producer is not a JDK method of an admitted module (`origin == JDK`), or returns a type variable, gives `untyped-chain-call`;
  - a receiver that `foreignField` accepts gives `foreign-field-receiver`;
  - an unqualified, `this.` or `super.` call, or a call on a JDK field so used, where `viaProjectSuper` holds, gives `project-super-member`.
- `field()` applies the same two checks to field reads and writes.
- `viaProjectSuper(m)` finds the innermost lexically enclosing class that has `m` as a member. It holds when that class names no JDK supertype that declares or inherits `m`. It is false for java.lang.Object's members, and false when no enclosing class inherits `m`, as for a bare enum constant in a case label.
- `foreignField(x)` holds when `x`, or an array access's base, is a project field that no lexically enclosing class declares.

The class-literal fix in `callShape` stands apart from the splits, and its reason holds without them. A receiver `List.class` was classed `holder-call`, because javac resolves `.class` to a synthetic field. It is now classed by its type (`Class`), so it is `receiver-call`. `visitMemberSelect` already treated `.class` as no field. T14's `receiver-call.java:48` was red on the HEAD oracle for exactly this.

### Rule forms tried (more than one per class)

Each rule's final form is in its `.yaml`; the probes behind each step are in §9b.
- **this-call**:
  1. Without a guard, the decoy `start()` in a nested `Plain` with its own `start()` matched, because `pattern-inside: class $C extends Thread { ... }` is lexical.
  2. One `pattern-not-inside: class $D { ... void start() { ... } ... }` for every method also dropped the true `setName` in an anonymous `Thread` inside `Plain` (8/9).
  3. A guard per method name matched (9/9, decoy 0).
- **ctor-chain**: `super(...);` inside `class $C extends T` also matched the decoy in a nested `Leaf extends Mid` (decoy hit). Adding `pattern-inside: $C(...) { ... }` matched (3/3, decoy 0).
- **instance-field-ref**: a bare `out` inside a FilterOutputStream subclass matched the decoy parameter `out` of `g(byte[] out)`. Guards against a same-named parameter and local matched (4/4, decoy 0).
- **static-field-ref**:
  1. The case-label lines were first drafted as a separate class, with a rule `switch ((T $X)) { ... case $L: ... }`. That rule was a parse error.
  2. `switch ((T $X)) { case $L: ... }` with `metavariable-regex` and `focus-metavariable`, plus the chain-call selector form, matched all four labels. That includes a label that is not the first and a selector that is a call.

     So case labels are not a separate class: they went back into static-field-ref's fixture and rule. The class matched (10/10, decoys 0).
- **receiver-call**: the first draft missed:
  - the class literal, fixed with `$T.class.m(...)`;
  - an array element, fixed with `(T[] $A)[$I].m(...)`;
  - a catch parameter, fixed with a `try { ... } catch (T $X) { ... }` scope.

  These are generator shapes, not fixture edits. The line `inherited.trim()` moved to foreign-field-receiver with the split.
- **chain-call**: one form. `untyped-chain-call`'s `l.get(0).trim()` and `m.get("k").isEmpty()` hit through the engine's `get` heuristic (§9b); the class stays a miss on `helper().trim()`.
- **method-ref**: structural `::` patterns matched nothing (`String::isEmpty`, `$T::$M`, `<... String::isEmpty ...>`). `$R` with `metavariable-regex` matched the type-qualified lines, and `pattern-regex` was rejected because it matches comments.
- **this-call** (revision 2): a fourth form. The per-name guard also dropped `super.run()` inside an override `run()`, so `super.m(...)` and `$C.this.m(...)` now sit outside the guard; 12/12, decoy 0.
- **chain-call** (revision 2): with the new decoy `n.map(null).collect(null)` on a project type, the name-only producer form `$X.map(...).collect(...)` hits it. No generator form separates a project `map` from `Stream.map` without typing the chain, so the class is unmatched; its per-site score is 214/214 and 216/216.

## Engineering, revision 2 (code review FIX FIRST, red team NEEDS REVISION, C64)

The red and green line for each fix is in [tdd-slice-4.md](tdd-slice-4.md), under "Review fixes". The result, under C64, is in [feasibility-1.md](feasibility-1.md) revision 2.

### What changed

1. **Class literal of a project class** (MAJOR, red team 4). `foreignField` returns false for a `.class` select. T14's new line `ForeignBase.class.getName()` was red, `receiver-call.java:49 … -> ['foreign-field-receiver']`, and is green now. foreign-field-receiver falls from 42 to 37 sites on remoting and from 53 to 38 on stapler.
2. **T43 can fail when the matched rule breaks** (MAJOR). There are three new cases and a stronger refusal assertion. All six review mutants are killed:

   | mutant | result | failing tests |
   |---|---|---|
   | M1 hit-line check removed | KILLED | matrix, probe |
   | M2 `errors == 0` removed | KILLED | matrix, probe |
   | M3 "at least one hit line" removed | KILLED | matrix, probe |
   | M4 annotation not excluded from `hit_na` | KILLED | matrix |
   | M5 probes counted as classes | KILLED | matrix, probe |
   | M6 vocabulary refusal disabled | KILLED | refusal |

   "matrix" is `test_T43_matched_needs_every_hit_line_a_hit_line_and_no_error`; "probe" is `test_T43_a_probe_is_reported_apart_and_is_no_class`; "refusal" is `test_T43_refuses_a_shapes_class_absent_from_the_fixtures`. Each mutant was applied in place to the file, one at a time, and the file was restored after all six (`restored: True`).
3. **Type-variable receivers** (MINOR) are split out as `typevar-receiver-call`, with a fixture and rule. The fixture's three lines miss; the class holds 4 sites on remoting and 8 on stapler. Per site, 3 and 8 of them are found, all Object methods matched by name.
4. **Decoys** (MINOR) now reuse a rule's member name on a project type: `n.map(null).collect(null)` and `h.text.append(s)`. The first is hit (see "Rule forms tried").
5. **`--shapes` and `--oracle` must share a stem** (MINOR). There is a new T43 case.
6. **Imported-type sub-forms** (red team 1). receiver-call gains these hit lines:
   - for-each over `List<Pattern>` and over `Pattern[]`, and with `final`;
   - for-each over `Map.Entry<…>`;
   - `instanceof Pattern p1`;
   - a classic `for` with an update clause, and one without;
   - `((Map<?, ?>) o).entrySet()` and `ks[0].getName()` on `Class<?>[]`;
   - a catch of a `try` with `finally`.

   It also gains a decoy, `mine.getKey()` on a project `Entry`. The new rule forms are:
   - the import-guarded simple name;
   - `for (T $X = $E; ...; ...) ...` and `for (T $X = $E; ...;) ...`;
   - `catch (T $X) { ... }`, which replaces `try { ... } catch …`, since that form misses a try with `finally`;
   - `<?, ?>` and `<?>[]`.

   §9b no longer says a for-each variable is typed: it is typed only when the pattern spells the type as the code does.
7. **More sub-forms** (red team 3):
   - `new Comparator<>() { … }` (anonymous-new);
   - `super.run()` in an override, `ThisCall.this.interrupt()` and `ThisCall.this.notifyAll()` (this-call);
   - `getClass().getName()` (chain-call, `$P(...).m(...)`);
   - the generic cast and `Class<?>[]` (receiver-call).
8. **C64's per-site realistic ceiling in `feasibility.py --per-site`.** It adds `Surface`, `Generator` and `per_site`, and a T43 case that runs the pinned engine on a four-site corpus. It reuses the red team's emulator only as a reading aid; nothing depends on the scratchpad.

### Generator against the fixtures

To check that the generator emits the fixture rules' forms, it was run on the shape fixtures as if they were a corpus. Steps:
1. Run the oracle on `tests/java/oracle/shapes` (all fixtures plus `base/`) into `<scratch>/sh.shapes`.
2. Keep each `expect: hit` line's site of its marked class.
3. Score those rows with `per_site`.

Result: every matched class finds all its hit lines, among them:
- receiver-call 38/38;
- this-call 12/12;
- static-field-ref 10/10;
- chain-call 9/9 (the lines' chain sites).

The unmatched classes miss exactly what their fixture rules miss:
- method-ref 4/6;
- untyped-chain-call 2/4;
- var-receiver-call 1/4;
- project-receiver-call 1/4;
- foreign-field-receiver 0/10;
- project-super-member 0/6;
- typevar-receiver-call 0/3.

`<scratch>/shapes.main.files` is the fixture list without `base/` and the probes. The script:

```python
import sys, pathlib, re
sys.path.insert(0, "docs/plans/java-map/evidence")
import feasibility as F
S = pathlib.Path("<scratch>/scratchpad")
files = [l for l in (S/"shapes.main.files").read_text().split()]
marks = {}
for f in files:
    for n, l in enumerate(pathlib.Path("tests/java/oracle/shapes", f).read_text().splitlines(), 1):
        m = F.MARK.search(l)
        if m and m[1] == "shape" and m[3] == "hit": marks[(f, n)] = m[2]
rows = []
for l in (S/"sh.shapes").read_text().splitlines()[1:]:
    i, c, f, n = l.split("\t")
    if (f, int(n)) in marks and marks[(f, int(n))] == c: rows.append((i, c, f, int(n)))
found, missed = F.per_site("fx", rows, F.Surface(pathlib.Path("coverage/java-api-surface.txt")), S/"shapes.main.files", pathlib.Path("tests/java/oracle/shapes"), "<home>/Projects/opengrep/bin/opengrep", S/"fxgen")
for c, v in sorted(found.items()): print(c, v)
print("\n".join(missed))
```

### Witness (2), as run on the final bytes

This is block (2) as written, with the C64 run added after the plain `feasibility.py` run. It ran from the repository root as `bash w2.sh`, and the main agent can rerun it as is:

```bash
set -u
cd <repo>
PY=.venv/bin/python
JH=$(sed -n 's/^JAVA_HOME := //p' Makefile)
mkdir -p scan-results/feasibility
for c in remoting stapler; do
  tools/fetch-corpus.sh "$c"
  $PY tools/corpus.py files "$c" --refused scan-results/feasibility/$c.refused.tsv > scan-results/feasibility/$c.files
  cp=$($PY tools/javadeps.py verify tools/oracle/java/deps/$c.lock .java-deps/$c)
  env -i PATH=/usr/bin:/bin HOME="$HOME" TMPDIR="$TMPDIR" LANG=C.UTF-8 $PY tools/limit.py --seconds 1800 -- \
    "$JH/bin/java" -Xmx4g -Xss8m -XX:+ExitOnOutOfMemoryError --class-path "$(mktemp -d)" \
    --add-exports jdk.compiler/com.sun.tools.javac.code=ALL-UNNAMED tools/oracle/java/JavaMap.java oracle \
    --root corpus/$c --files scan-results/feasibility/$c.files --classpath "$cp" --jars .java-deps/$c \
    --surface coverage/java-api-surface.txt --spans scan-results/feasibility/$c.spans \
    --shapes scan-results/feasibility/$c.shapes > scan-results/feasibility/$c.tsv
  echo "$c exit=$?"
  grep -c '^#jdk' scan-results/feasibility/$c.tsv
  grep -c "^#count	error-file" scan-results/feasibility/$c.tsv
  cut -f2 scan-results/feasibility/$c.tsv | grep -cx call
  grep -c '^java\.lang\.System\.getProperty	call' scan-results/feasibility/$c.tsv
done
OG=$(bash -c 'source tools/_common.sh; resolve_engine')
mkdir -p scan-results/feasibility/engine
rm -f scan-results/feasibility/engine/*.json
for f in tests/java/oracle/shapes/*.java; do
  "$OG" scan --json --timeout 0 --taint-interfile --taint-interfile-depth=-1 --dataflow-traces --output-enclosing-context \
    --config "${f%.java}.yaml" "$f" > "scan-results/feasibility/engine/$(basename "${f%.java}").json"
done
$PY docs/plans/java-map/evidence/feasibility.py \
  --shapes scan-results/feasibility/remoting.shapes scan-results/feasibility/stapler.shapes \
  --fixtures tests/java/oracle/shapes --engine-json scan-results/feasibility/engine \
  --oracle scan-results/feasibility/remoting.tsv scan-results/feasibility/stapler.tsv \
  --surface coverage/java-api-surface.txt
echo "feasibility exit=$?"
# C64: the same, with the per-site realistic ceiling
$PY docs/plans/java-map/evidence/feasibility.py \
  --shapes scan-results/feasibility/remoting.shapes scan-results/feasibility/stapler.shapes \
  --fixtures tests/java/oracle/shapes --engine-json scan-results/feasibility/engine \
  --oracle scan-results/feasibility/remoting.tsv scan-results/feasibility/stapler.tsv \
  --surface coverage/java-api-surface.txt \
  --per-site --files scan-results/feasibility/remoting.files scan-results/feasibility/stapler.files \
  --corpora corpus --engine "$OG" --scratch scan-results/feasibility/per-site
echo "feasibility per-site exit=$?"
grep -c '^## 9b\.' docs/ENGINE-NOTES.md
```

It printed:
- remoting `exit=0`, `1`, `0`, `4449`, `22`; stapler `exit=0`, `1`, `0`, `2969`, `5`;
- `feasibility exit=0` and `feasibility per-site exit=0`;
- `1` for the `## 9b.` count.

The deciding lines:
- remoting: `realistic ceiling: 97.90% (5675/5797)`, `realistic ceiling without annotation: 97.58% (4911/5033)`, `oracle ids outside the surface: 0`;
- stapler: `realistic ceiling: 96.96% (5168/5330)`, `realistic ceiling without annotation: 94.90% (3012/3174)`, `oracle ids outside the surface: 0`.

**Verdict under C64: GO.**

The matched-class lines are:
- remoting: `ceiling: 93.48%` and `ceiling without annotation: 92.49%`;
- stapler: `ceiling: 91.22%` and `ceiling without annotation: 85.26%`.

No oracle id lies outside the surface, so the surface and `surface_java.py` are unchanged.

### Checks run

- `set -o pipefail; make java-test 2>&1 | tee <tmp>; echo exit=$?` printed `exit=0`.
  - Its two runs end `OK` (37 tests) and `OK (skipped=1)` (49 tests; the darwin platform skip).
  - There are 0 `test_T… (skipped|FAIL|ERROR)` lines.
  - All seven `test_T43_…` lines read `... ok`, including the per-site case, which ran the engine, and so do both `test_T14_…` lines.
- `make check` printed `exit=0`: unit tests `Ran 242 tests … OK (skipped=113)`, rule tests `passed=70 failed=0 no-fixture=0`.
- Witness (2), above, ran on the final bytes of every code and fixture file. After it, only documents changed: ENGINE-NOTES, feasibility-1.md, slice-4.md and tdd-slice-4.md.
- Witness (3): `grep -c '^## 9b\.' docs/ENGINE-NOTES.md` prints `1`.
- `git status` shows no change under `rules/`, `maps/`, `coverage/`, `tests/go*` or `tests/python`, so the Go and Python outputs did not move.

### Deviations

1. **`tests/java/oracle/basic/expected.shapes` changed, though it is not in the slice's file list.** Its `#shapes` line is the vocabulary, now 22 classes; its 30 rows are unchanged.
2. **`tests/java/oracle/shapes/base/`** holds two superclasses declared in another file. The class-literal fixture line reuses `ForeignBase`.
3. **Probe markers.** C14, C22 and C44 use `// probe:`; feasibility.py reports probes apart.
4. **An engine `warn` does not disqualify a class**; only an error of level `error` does.
5. **Witness (2)** deletes old engine JSON before the engine loop. It adds the C64 run after the plain run, as the coordinator asked.
6. **Revision 1's within-class spot check is withdrawn.** It was a scratchpad script; the committed `--per-site` mode replaces it.
7. **`feasibility.py --per-site` needs `--files`, `--corpora`, `--engine` and `--scratch`** beyond 03's declaration. It writes the generated rules, engine JSON and missed-site lists under `scan-results/feasibility/per-site/`.
8. **The T43 per-site case runs the pinned engine.** It is skipped without it. `JAVA_REQUIRED=1` (`make java-test`) makes a missing engine an error, so the C60 run cannot skip it.

### Judgement calls to confirm

1. **The vocabulary split** (four classes). The matched-class rule over slice 2's 18 classes says STOP (45.26% and 59.32%). C64's per-site number decides now. It scores each site with forms, and a split class keeps its parent's forms, so it hardly depends on the split.
2. **The import guard** for simple-name typed forms. Its precision cost: a same-named project type that shadows the import in the file is typed as the JDK one.
3. **Name-only forms count as found:** instance producers, Object's methods and bare inherited fields. chain-call's own decoy shows the precision cost of the first.
4. **"A result spans the line"** is the site criterion, as the coordinator specified. It is generous for multi-line chain results.
5. **The matched-class ceiling without annotation uses on Stapler is 85.26%.** Under C64 it does not decide.
6. **Kept from revision 1:** the class-literal reclassification, and type-variable producers placed in untyped-chain-call.

### Not done

- Precision is not measured.
- Id assignment by the generator, including diamond interface lookup, is untested until T25 (slice 5).
- `build/lang/java.py` is unchanged; it gets its shapes in slice 5, from §9b and the `Generator` forms here.

## Engineering, revision 3 (round 2: code review FIX FIRST, red team NEEDS REVISION, C65)

The red and green lines are in [tdd-slice-4.md](tdd-slice-4.md), under "Review fixes round 2". The result is in [feasibility-1.md](feasibility-1.md), revision 3.

### What changed

1. **C65 in `feasibility.py --per-site`.**
   - `Generator.rule` returns `{family: patterns}`. The families are typed, objname, chain, chain-any, this, holder, inhfield and ref.
   - `per_site` writes one engine rule per (id, family), as `r<k>__<family>`.
   - It pools each pair's results over the class runs, deduplicated, and computes its precision against the oracle sites of the same id.
   - It admits pairs at ≥ 80% (`ADMIT = 0.80`) and credits a site only through an admitted pair of its own id, from its own class's run.
   - It prints, per class, `admitted h/t`, `unfiltered u/t`, `pairs dropped d/p` and `warnings w`. Per corpus it prints `unfiltered realistic ceiling` (relabelled from revision 2), then `admitted ceiling`, each also without annotation uses.
   - It writes `<corpus>.pairs.tsv` (id, family, results on a site, results, precision, admitted or dropped) and `<corpus>.missed` (sites no admitted pair credits) to the scratch dir.
   - The red team's `fam.py`, `score.py` and `idprec.py` were read, not imported. Nothing depends on the scratchpad.
2. **The per-site T43 cases can fail.**
   - The corpus is now two files with 11 hand-written sites. Each site was worked out by hand before the code changed (the test's comment lists them).
   - New cases: a listed file the engine does not scan, `notes.txt` (`scanned 2/3`); a `--files` list of another corpus; and the declaration-aware closure.
   - Mutant results (each applied in place, one at a time, the file restored after):

     | mutant | result |
     |---|---|
     | P1 span cut to start line | KILLED |
     | P2 any result in the file credits every site | KILLED |
     | P3 any rule in the class credits any site | KILLED |
     | P9 another id's rule credits a site | the same filter as P3 in this code, `pair[0] == i`; dies with P3 |
     | P9' precision counted against any id's sites | KILLED |
     | P4 engine-error and scanned-count refusal removed | KILLED |
     | P6 no import guard | KILLED |
     | P11 `--files` stem check removed | KILLED |
     | C65a every pair admitted | KILLED |
     | C65b admission at > 80% | KILLED |
3. **Engine warnings** are counted per class run and printed. remoting's receiver-call run has 2; every other run has 0.
4. **Object's name-only forms** (`$X.m`, a bare or `this.` call with no scope, the `.*` producer chain) are emitted only for `getClass`, `notify`, `notifyAll` and `wait`.
5. **Declaration-aware closure.** `Surface.closure(t, words, member)` stops at a subtype that declares the member: a surface id `S.m` not flagged `inherited`. It is used for typed receivers and for the subclass scopes of this-call and inherited fields. A T43 case pins it: `Closeable.close` and `Object.toString` pairs are 1/1, where the old forms gave 1/2 and an `objname` pair.
6. **feasibility-1.md** is rewritten as revision 3.
7. **ENGINE-NOTES §9b** gains the C65 findings.

### Witness (2), as run on the final bytes

This is the same script as in revision 2, `bash w2.sh`, printed there in full. Its per-site run now prints the admitted lines.

`feasibility.py` was not edited after the run started. After it, only documents and `tests/tools/test_java_feasibility.py` changed; the witness does not run that test file.

It printed:
- block (4): remoting `exit=0`, `1`, `0`, `4449`, `22`; stapler `exit=0`, `1`, `0`, `2969`, `5`;
- `feasibility exit=0` and `feasibility per-site exit=0`;
- `1` for `## 9b.`.

The deciding lines:
- remoting: `admitted ceiling without annotation: 95.55% (4809/5033)`, `oracle ids outside the surface: 0`;
- stapler: `admitted ceiling without annotation: 92.91% (2949/3174)`, `oracle ids outside the surface: 0`.

**Verdict under C64 and C65: GO.**

The "before" comparison in feasibility-1.md ran a copy of `feasibility.py` with only fixes 4 and 5 reverted (`<scratch>/before/feasibility_before.py`), with the same arguments and `--scratch <scratch>/before/out`. It printed 95.41% and 91.15%, the red team's figures.

### Checks run

- `set -o pipefail; make java-test 2>&1 | tee <tmp>; echo exit=$?` printed `exit=0`.
  - Its two runs end `OK` (40 tests) and `OK (skipped=1)` (49 tests; the darwin platform skip).
  - There are 0 `test_T… (skipped|FAIL|ERROR)` lines.
  - All ten `test_T43_…` lines and both `test_T14_…` lines read `... ok`. The four per-site cases ran the pinned engine.
- `make check` printed `exit=0`: unit tests `Ran 245 tests … OK (skipped=113)`, rule tests `passed=70 failed=0 no-fixture=0`.
- Witness (2): see above.
- Witness (3): `grep -c '^## 9b\.' docs/ENGINE-NOTES.md` prints `1`.
- `git status` shows no change under `rules/`, `maps/`, `coverage/`, `tests/go*` or `tests/python`.

### Deviations (revision 3, in addition to revision 2's)

1. **P9 has no separate code path.** "Another id's rule credits a site" is the same id filter as P3. A precision variant, P9', was mutated instead and killed.
2. **The "before" run is evidence only**, a scratchpad copy. Its numbers are quoted in feasibility-1.md beside this run's own.
3. **The declaration-aware closure is decided by name.** It is an approximation of C27(3) for feasibility only, and its recall cost is stated.

### Judgement calls to confirm (revision 3)

1. **The C65 implementation choices:**
   - a family is a form group;
   - precision is pooled over class runs;
   - "on a site" means any class's site of the same id;
   - a site is credited only from its own class's run.
2. **Name-based declaration pruning** loses inherited overloads: remoting's subtype-receiver-call unfiltered count falls from 318 to 254, mostly `Buffer.position`/`limit` on ByteBuffer.
3. **Restricting Object's name-only forms** loses an admitted bare `toString()`: 4 this-call sites on each corpus.
4. **Stapler's margin is 92 sites**, 2.91 points.
5. **The red team's round-1-to-now accounting** (+153, −90, −31) is quoted, not re-derived.

## Direct witness (main agent)

Run on the final bytes (2026-10-03: `feasibility.py` `2d870ea3…`, `test_java_feasibility.py` `fee50d21…`, `JavaMap.java` `115cc396…`), as 04-slices.md "Witness commands", Slice 4, with the C64 and C65 per-site run added. That is the script in "Witness (2), as run on the final bytes" in revision 2 above.

| block | observed |
|---|---|
| (1) `make java-test` | `exit=0`; 2 `OK` lines; 0 skipped/FAIL/ERROR `test_T` rows; 10 `test_T43_` rows ok |
| (2) oracle reruns | remoting exit 0, `#jdk` 1, error-file 0, `call` 4,449; stapler exit 0, 1, 0, 2,969 |
| (2) `feasibility.py` | exit 0. Matched-class ceilings: remoting 93.48% (92.49% without annotations), stapler 91.22% (85.26%). `oracle ids outside the surface: 0` on both |
| (2) `feasibility.py --per-site`, C64 and C65 | exit 0. Unfiltered without annotations: remoting 96.05%, stapler 93.79%. **Admitted without annotations: remoting 95.55% (4809/5033), stapler 92.91% (2949/3174)** |
| (3) `## 9b.` count | 1 |

**Verdict under C64 and C65: GO.** Both admitted ceilings without annotation uses are at least 90.0%, and N = 0 on both corpora.

## Reviews and verdicts (main agent)

- **Round 1.**
  - code-review returned FIX FIRST: project class literals were classed foreign-field-receiver, and T43 could not fail (mutants M1–M6).
  - red-team returned NEEDS REVISION: the fixtures missed sub-forms, and annotation uses masked Stapler's ceiling. The user decided C64 (Q20): GO is decided by the realistic per-site ceiling without annotation uses.
- **Round 2.**
  - code-review returned FIX FIRST: the per-site T43 case could not fail (P1–P4, P6, P9).
  - red-team returned NEEDS REVISION with one BLOCKER: read literally, C64 credits only matched classes' forms, which gives Stapler 85.63%. The user decided C65 (Q21): forms are admitted by a measured per-(id, form) precision of at least 80%.
- **Round 3.**
  - code-review: **SHIP**. Every scoring mutant is killed, and the C65 code reads faithfully.
  - red-team: **SOUND**.
    - The numbers reproduce exactly. Four inflation checks move nothing: pooling, one site per result, column-split results, and member-name-line placement.
    - The rise from 91.15% to 92.91% comes entirely from 23 pairs crossing 80%. The two generator fixes only remove patterns.

### Limits carried forward

1. **Small-sample pairs (red team round 3, MINOR).** 477 of Stapler's 630 admitted pairs have fewer than 5 results, and they credit 817 sites.
   - If such pairs take their form family's precision instead, the ceilings are **93.10% (Stapler) and 95.71% (remoting)**. Under per-pair confidence bounds, almost no rare id can qualify: the ceilings would be 41.87% (Stapler) and 46.85% (remoting) under the 95% Wilson bound. That reflects measuring per id, not the forms.
   - Carried to slice 5: the generator's emission gate (C65) judges pairs with fewer than 5 results by their family's precision on that corpus.
2. **Start-line reading.** Counting a result only on its start line gives Stapler 89.51%. That reading is wrong, because the oracle records a chained call on its `.m` line (`JavaMap.java:737`, `nameLine`). Member-name-line placement gives exactly the reported ceiling.
3. **Code re-review round 3, three untested paths (MINOR).** Each is correct as written, but none can be caught by a test if it breaks:
   - pooling one id across class runs;
   - the `Object` final-method restriction on chain and this-call forms;
   - a warning count above 0.
4. **The name-based declaration check is an approximation of C27(3).** Overload collapse hides inherited members, for example `ByteBuffer.position(int)` hides `Buffer.position()`; this costs 63 remoting sites. T25 in slice 5 owns the real lookup rule. `producers` and `holders` still use the full closure; that can only lower the ceiling.
5. **Precision is measured only over ids that have oracle sites.** It is not the map's product-wide precision.
6. **`tdd-slice-4.md` says "passed (11 tests)"** for a round-2 line, but the file holds 10 `test_T43` tests.
