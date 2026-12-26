## Delivered

`JavaMap.java` now has an `oracle` mode. It runs `javac` as a `JavacTask` and prints the 4-column contract: `#file`, the eight `#count` categories and one `#jdk` line. It also writes the spans and shapes side files. New CLI surface: `oracle` and `--print-options`. `corpus.py files` lists `.java` for a java corpus, and `load` refuses a missing `langs`. No other signatures changed.

```text
tools/oracle/java/JavaMap.java           changed: oracle mode, --print-options, SHAPES (18 C40 classes)
tools/oracle/java/fsb-security-keys.txt  new: 144 SECURITY BugPattern types, find-sec-bugs 1.14.0
tools/corpus.py                          changed: langs non-empty from go/python/java; files .py or .java (C52)
corpus.yaml                              changed: remoting entry; Stapler's four paths
tests/java/oracle/                       new: basic, errors, tj1, tj4, tj7, tj8 (trees named tree/), spans
tests/tools/test_java_map.py             changed: T7-T14, T36b, T37, T45
tests/tools/test_corpus.py               changed: T32
```

The fixed javac option list gained one option. This is C62, which you decided during the slice (Q18):

```diff
 --release 27 -proc:none -processorpath <empty> -sourcepath <empty> -implicit:none -encoding UTF-8
+-Xmaxerrs 2147483647
 -cp <classpath>
```

## Proof

```text
promise                     -> witness                    -> observed
exact on fixtures, no code  -> make java-test (C60)       -> exit 0; OK, OK (skipped=1); 24 rows ok incl T7-T14 T32 T36b T37 T45
JDK origin invariant (C17)  -> T11; disposition line      -> passes; fails under a by-name originOf mutant; grep -c -> 1
remoting, sources only      -> witness (2)                -> exit=0; #jdk count 1; #shapes line lists 18 classes
Go/Python unchanged (C59)   -> regress diff               -> exit=0 x2, 36 TOTAL lines, diff empty
CI contract                 -> make check (final bytes)   -> exit 0, passed=70 failed=0 no-fixture=0
```

T9 now passes on the code reviewer's reproducer: 100 `import org.missing.M<i>;` files plus `q/Ov.java`. Before C62 it failed with `AssertionError: Lists differ: ['#file\t-\tsrc/q/Ov.java\t1', 'java.lang.Ov[82 chars]\t4'] != ['#count\terror-file\tsrc/q/Ov.java\t4']`.

The reviews:
- Code review round 1 returned FIX FIRST: 1 BLOCKER, 2 MAJOR and 2 MINOR.
  - The BLOCKER: the tj1/tj4/tj8 fixtures sat under `corpus/`, which `.gitignore:3` ignores.
  - The MAJORs: javac's 100-error cap let error files through, and T11 could not fail on a by-name origin.
  - The MINORs: side files were renamed before stdout was written, and `#count` rows were merged per line.
- Security review returned CLEAR, with one hardening note: separator and format characters in list lines.
- All six were fixed, and each fix's test fails under a mutant. Code review round 2 returned SHIP and QA returned VERIFIED.

Remoting's shares are over 529 shape lines from the 50 clean files:

| receiver-call | annotation | static-call | new | static-field-ref | subtype-receiver-call | project-receiver-call | this-call | chain-call |
|---|---|---|---|---|---|---|---|---|
| 40.6% | 17.4% | 9.3% | 7.4% | 6.6% | 4.5% | 4.2% | 4.0% | 3.0% |

The other classes are 1.3% or less.

## Limits

- **The shares are a biased early signal.** 137 of the 187 files are javac error files without the jars, so the shares cover only 50 files. Those are the files with no third-party import. The go/no-go uses the with-jars runs of slices 3 and 4, and slice 4 reports `annotation` separately.
- **Engineering deviations, for your awareness (slice-2.md):**
  - Error files get no `#file` line, as with Python's `unchecked`.
  - File-list refusals (exit 2) go wider than a symlink out of the root. They include empty, `#`-leading, separator and format characters, non-`.java`, `..`, duplicates, any link, and an empty list.
  - `unicode-escape` is judged on whole lines, so it can over-report (TJ15 accepts this).
  - The 18-class shape vocabulary is defined in this slice, and slice 4 may split a class.
  - The keys file holds find-sec-bugs 1.14.0's 144 keys.
  - Some reds were forced by temporarily breaking the code: T9's cap, T10's `-processorpath`, T11's `originOf` mutant and T36b's unscrubbed environment.
- **Stapler's new `paths` were not run.** Stapler is not fetched in this slice.
- **T36b has no production caller yet.** That caller is T36c, in slice 6.

## Next

Slice 3 adds:
- `javadeps.py` and the podman lock step (`make-lock.sh`);
- the two locks, each with a per-line review table;
- with-jars oracle runs on remoting and Stapler, which must show 0 error files.

Its reviews are code-review, security and adversarial.

It needs network access (github, the image registry, Maven Central, the Jenkins repo) and podman. If the implementer's sandbox cannot reach podman, the main agent runs `make-lock.sh` with your permission (C58).

## Recommendation

Continue to slice 3. Every slice-2 witness passed, and all review findings were fixed and re-reviewed to SHIP. The sources-only shares cannot decide feasibility on their own, and slice 3's with-jars runs are what feed the go/no-go.

Slice 2 is complete. The completion commit is 67785f5, and the proof line in 00-status.md reads code-review=SHIP, security=CLEAR, qa=VERIFIED. Three slice-1 decisions are still open for you before slice 5: mixed static overloads, gaps in release ranges, and a field and method with the same name.

Sources: evidence/slice-2.md (Engineering, deviations 1-16, Direct witness, Reviews and verdicts); evidence/tdd-slice-2.md (Review fixes); 04-slices.md (Slice 2 row, C62, Slice 3 row); git 67785f5 (diff from d323ab9); 00-status.md.

Continue to slice 3, or what should change?
