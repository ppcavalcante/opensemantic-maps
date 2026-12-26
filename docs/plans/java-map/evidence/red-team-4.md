# Red team 4 — Java map, Gate 4

Source: sf-red-team, 2026-09-29. Saved verbatim by the main agent.

**Review kind: red-team**
**Verdict: NEEDS REVISION**
**Review: independent**
**Subject:** slices `docs/plans/java-map/04-slices.md`=45dd227a3a36655ee12991c7243f8c2f5e32df737cae0ea20b39ca669b62d4d2; `01-product.md`=a6ce023f06110cd624b7ecf556f8a9776429f92514ef45948915b90df4208fde; `02-architecture.md`=4254a7f75a916a916c421a82d263cc4ad0b41c3de670d5fbb66a6cc9e67b1f3a; `03-program-design.md`=sha256 of the pre-release text, withheld; `gate-3-qa.md`=b780de1ff90cb6e21fea8ab01b7218ef7b873be85325144a626039a830a47c33

**Bottom line:** The plan builds the Java surface and oracle, then decides whether the 90% bar can be met before anyone classifies about 50,000 names. It has the right shape, but the checks are weak in four places:
- The Go/Python "unchanged" check (T26) takes its baseline only after slices 1 and 2 have already changed shared code.
- The GO rule does not stop on oracle ids missing from the surface, and those ids make slice 4's recall exit 3.
- The slice 3 witness does not match the approved `feasibility.py` interface, and it reads slice 2's leftovers in /tmp.
- Several `make java-test` claims name tests that the target never runs.

**BLOCKER 1. T26's baseline comes after the shared-layer changes, and its diff can pass when no work ran** (Verifiability; fix in finding 1 below)

---

## Findings

### 1. BLOCKER · Verifiability · The Go/Python-unchanged check is taken too late, and can pass on zero work

**Location:**
- 04-slices.md:78-79 and :87: slice 4 witness steps (0) and (4).
- 04-slices.md:33-34: slice 1 witness step (5).
- 04-slices.md:95: slice 1 Acceptance lists T26.

**Evidence:**
- T26 (03:219) requires the TOTAL lines to be "identical to the pre-change run" after every shared-layer change.
- Slice 1 changes `common.py` (`NAME_KINDS`). That code is on both regress paths:
  - `tools/recall.py:30` imports `name_groups` and uses it at `:121`.
  - `build/overlay.py:30,104` also uses `name_groups`, inside regress-go's overlay step.
- Slice 2 changes `tools/corpus.py`, which regress-python runs at `Makefile:167-168` (`verify` and `files`).
- Slice 1's only T26 step is `git status --porcelain`, which checks generated files and not regress numbers. It is also empty once the slice's regenerated files are committed.
- The slice 4 baseline is written at slice 4's start, so it already contains any change slices 1–2 caused.
- `make regress-go regress-python 2>&1 | grep TOTAL` runs under `sh` without `pipefail`. If both runs fail at the same step, both files are empty and `diff` passes. Examples: a missing Go corpus (`Makefile:137`), or `go mod download` failing offline (`:142`).
- Precedent: python-map saved `scan-results/regress-before/` before its shared-layer slices and diffed against it at slices 10–12 (python-map 04-slices.md:32-34).

**Consequence:** a Go or Python regress change from slice 1 or 2 is absorbed into the baseline and never detected. This is a Gate 2 hard constraint (02:77), and C53's stated reason for the tracer ("a Go or Python regression shows in the first slice") does not hold.

**Smallest fix:**
- Before slice 1, save the Go and Python TOTAL lines, with each make's exit status and the line count, to `scan-results/java-map-before/` (or evidence), not /tmp.
- In slices 1, 2 and 4, rerun and diff under `set -o pipefail`. Assert both runs exit 0 and the line count equals the baseline's non-zero count.
- Replace step (5)'s `git status` with `git diff --exit-code <slice base commit> -- rules/go … coverage/python-*`, with the base commit recorded in slice-N.md.
- Add `go` and a warm module cache (or network) for `go mod download` to the prerequisites of every slice that runs regress-go.

### 2. MAJOR · Hard bar · The GO rule ignores C25's subset check, which slice 4's recall treats as fatal

**Location:** 04-slices.md:6 (C54) and :16 (slice 3 Outcome and witness step (2)).

**Evidence:**
- C25 (02:23) requires the feasibility step to "check the oracle ids are a subset of the surface on both corpora".
- `feasibility.py` prints `oracle ids outside the surface: N`, and "N > 0 is reported, not hidden" (03:164).
- The GO rule in C54 looks only at the ceiling.
- `recall.py:88-96` exits 3 on any not-in-surface use. 03:130 extends this to Java, and 02:42 says "An oracle id not in the surface is fatal".

**Consequence:** slice 3 can report GO with N > 0. Slice 4's `make regress-java` then exits 3 on both corpora after GO. The cause is a surface or oracle id mismatch (C12–C14), which belongs to slices 1–2's code, found two slices late.

**Smallest fix:**
- In C54, GO means: ceiling ≥ 90.0% and `oracle ids outside the surface: 0` on both corpora.
- If N > 0, fix it inside slice 3 by re-running the surface or oracle, or stop.
- Slice 3's witness greps both lines per corpus.

### 3. MAJOR · Dependencies · Slice 3's witness does not match the approved `feasibility.py` interface and relies on slice 2's /tmp files

**Location:** 04-slices.md:68-69 (slice 3 witness step (2)) and :16 (slice 3 Exact files).

**Evidence:**
- 03:163 declares `feasibility.py … --engine-json <scan json> …`. The witness omits `--engine-json`, and no witness step runs the engine over `tests/java/oracle/shapes/<class>.java` with the hand-written rules (C40, 03:14).
- The inputs `/tmp/jm-{remoting,stapler}.{shapes,tsv}` are whatever slice 2's witness left behind (04:49-55). macOS clears `/tmp` on reboot, and CLAUDE.md says "Regenerate every input before comparing".
- C40 puts the shape-class vocabulary in `JavaMap.java` as a constant list. Slice 3's Exact files do not include `JavaMap.java`. If the fixtures show that a class must be split (for example implicit-`this` versus project-subclass receivers, Least confident 3), slice 3 cannot make that change.

**Consequence:** one of three things happens:
- the witness fails on its arguments;
- the implementer departs from the approved CLI;
- the ceiling is computed from stale oracle output.

**Smallest fix:**
- Slice 3's witness reruns the oracle for both corpora itself, using slice 2's block (4), and writes to `scan-results/feasibility/`.
- It runs `$OG scan --json --config <class>.yaml <class>.java` for each shape class into `scan-results/feasibility/engine.json` and passes `--engine-json`.
- Add `tools/oracle/java/JavaMap.java` (shape vocabulary only) and `tests/tools/test_java_map.py` to slice 3's Exact files.

### 4. MAJOR · Coverage · Several claimed test rows never run, the seed map misses four kinds, and T36 and T41 have no home

**Location:** 04-slices.md:14-17 (witness step (1) or (3) of each slice), :9 (C57), :116 (slice 4 Acceptance), :7 (C55).

**Evidence:**

(a) `make java-test` does not run every row the witnesses name.
- The target runs `-p 'test_*java*.py'` (03:147). That pattern finds only `test_java_map`, `test_surface_java`, `test_lang_java`, `test_javadeps` and `test_regress_java`.
- Slice 4 says `make java-test` passes T27–T31 and T44, but their exact files are `test_recall.py`, `test_floor.py` and `test_feed.py`.
- Slice 2 says the same for T32, which lives in `test_corpus.py`. Slice 1's T24 is also outside the pattern if it lands in `test_validate.py`.
- `unittest` exits 0 on `OK (skipped=N)`. `JAVA_REQUIRED=1` only turns a missing JDK into a failure. Any other skip passes, and the repository already uses platform skips (`test_corpus.py:274`).

(b) The seed map (C57) does not have "one entry per C32 kind".
- It covers method, class, field and enum-constant.
- It has no interface, enum or record entry.
- Its annotation, `java.lang.Deprecated`, is an exclusion, so no rule is generated for it.
- T23 (03:216) and the `lang.java` contract (03:114: "every surface kind of C32 gets a positive and a decoy fixture line") are therefore unmet. The generator's shapes for four of the eight kinds would first run during classification.

(c) Half of T36 has no slice.
- T36 (03:229) covers both `surface_java.py` and `make regress-java`. It is assigned only to slice 1 ("surface callers"), and slice 4's Acceptance leaves it out.
- M8 (gate-3-qa:29) asked that each invariant be deferred to the slice where its last source lands. C56 does this only for "one JDK".
- Invariants 1 (C41: regress-java's `env -i`) and 3 (C19: the digest EXIT trap) also have their last source in slice 4 (03:240, 242).

(d) T41 has no slice.
- T41 and `crosscheck-java.py` (03:50, 168-174) appear in no slice. C55 defers them to a slice that is not written yet.

**Consequence:** witness steps pass without observing their rows. Four kinds of generated rules are first tested during classification, and the C41 check on regress-java is dropped.

**Smallest fix:**
- Name test methods by row (`test_T27_…`). Each witness runs `make java-test unit`, asserts that the output contains no `skipped=`, and counts the expected row names. Alternatively, widen java-test's pattern.
- Add a seed entry for each missing kind, labelled by the D18/D22 precedent and recorded in slice-1.md. Examples:
  - interface: `javax.net.ssl.HostnameVerifier` or `X509TrustManager`, config/tls;
  - enum: `java.nio.file.StandardOpenOption`;
  - record: `jdk.net.UnixDomainPrincipal`;
  - annotation: one mapped annotation next to the excluded `Deprecated`.
  - If you prefer, narrow C57 and T23 explicitly instead.
- Add T36's regress-java part to slice 4's Acceptance and witness, and extend C56 so invariants 1 and 3 close in slice 4.
- Put T41 in slice 4 (it is a fixture test and does not depend on classification), or record "T41, crosscheck-java.py: deferred to the cross-check slice (C55)" in 04 and in `00-status.md`.

### 5. MAJOR · Risk order / Sizing · Work that a STOP would waste comes before feasibility, and slice 2 is too big for one TDD pass

**Location:** 04-slices.md:6 (C54 order), :5 (C53), :14 (slice 1 files), :15 (slice 2).

**Evidence:**
- Slice 1 changes the shared layer (the schema `allOf`, `vkey`/`NAME_KINDS`, the validate hook). It also builds `lang.java`'s `Index.receivers`, `check_entries` and provisional shapes (T23–T25, Least confident 2) before the go/no-go.
- 03:114 says the feasibility fixtures use hand-written rules "so feasibility does not wait for `lang.java`". Slice 3 needs only the surface (for the subset check) and the oracle.
- Precedent: python-map C52 (python-map 04-slices.md:7), adopted from its red-team-4 finding 6c, put "feasibility before any change to Go outputs". Python's first feasibility run said STOP.
- Slice 1 builds provisional shapes and slice 3 replaces them, so that work is certainly done twice.
- Slice 2 carries 16 test rows (T7–T18, T32, T37, T38, T45) plus:
  - the oracle mode and its canaries;
  - javadeps with a local TLS server;
  - the podman lock step with a manual review;
  - the fsb key list;
  - the corpus.py changes.
- All of slice 2 comes before any feasibility number. 03 Least confident 6 records that a sources-only run on remoting differs by 8 sites (0.16%, probe-2:104), so the shape shares can be measured before the locks exist.

**Consequence:** a STOP would come after the lock pipeline and the shared-layer work are already done. That work may be thrown away if reopening Gate 1 changes the corpora or the bar. Slice 2's review load also invites a shallow review of the security-relevant parts.

**Smallest fix:** reorder the slices:
1. Surface: T1–T6, T19–T22, T36's surface part, T42.
2. (2a) Oracle core on fixtures: T7–T14, T37, T45, plus a sources-only run on remoting that records a preliminary ceiling (an early STOP if it is far below 90%). (2b) Jars and locks: T15–T18, T32, T38, `java-deps`, and the with-jars witness.
3. Feasibility: GO/STOP on the with-jars runs.
4. Generator tracer: the schema, common, validate, `lang.java` with the measured shapes, and the seed map (T23–T26).
5. `regress-java`.

This removes the provisional-shapes step altogether. At the very least, split slice 2 into 2a and 2b.

### 6. MAJOR · Security · The lock review (C58) cannot be observed, the lock step's prerequisites are incomplete, and slice 4 has no security review

**Location:** 04-slices.md:10 (C58), :15 (slice 2 prerequisites and witness step (2)), :42-43, :17 (slice 4 Reviews).

**Evidence:**
- The lock step's prerequisites are incomplete:
  - `make-lock.sh` runs `--pull=never` and needs a one-time manual `podman pull` of the pinned digest (03:155, 157). Neither the pull nor registry network access is in slice 2's prerequisites.
  - Choosing `IMAGE`/`DIGEST` is left to the implementer, and nothing records or reviews that choice.
- The review cannot be observed:
  - C58 says the main agent reviews "against the corpus POMs' compile-scope dependencies". The lock contains transitive jars that the POMs do not list, and no review procedure or record format is given.
  - The only observable step is `check-lock` exit 0, which passes whether or not a review happened.
  - It also passes on an empty lock: "every line is well formed" (03:86) is true of zero lines.
- The lock step is not clearly executable by a subagent:
  - The implementer subagent must reach the podman machine's socket and the network from its sandbox. The plan does not say who runs the step if the sandbox refuses.
- Slice 4 has no security review:
  - Slice 4 lands regress-java's C41 environment scrub, the C19 digest trap, feed escaping (C44, C47: TJ12, TJ15), the floor's spans parsing (C45: TJ13) and side files (C48: TJ16).
  - That is the first end-to-end run over corpus text, and slice 4's reviews are only code-review and adversarial.
  - python-map's equivalent slice 12 ran `security` (python-map 04-slices.md:34).

**Consequence:** the C18 human review, which is the control for TJ2 and TJ11, can be skipped with no trace. Slice 4's trust-boundary code also ships without the review type its threats call for.

**Smallest fix:**
- slice-2.md records the image reference and digest, with the reason for choosing them. List `podman pull` of that digest and registry network in the prerequisites.
- The review is a table in slice-2.md: one row per lock line, giving the coordinate and either the corpus POM file:line that declares it directly, or the published parent POM (on an allowed host) that pulls it in. A witness line checks that the row count equals `wc -l` of the lock.
- `check-lock` refuses an empty lock (CLAUDE.md: "success on zero work").
- If the sandbox refuses podman, the implementer stops, and the main agent runs `make-lock.sh` with the user's permission.
- Add `security` to slice 4's Reviews, with the trigger "TJ12, TJ13, TJ15, TJ16: first end-to-end run over corpus text".

---

**Checked clean: Foundations.** The fingerprint helpers (slice 1) exist before the oracle's `#jdk` line (slice 2) and before recall's check (slice 4). T44 pins feed's Go branches before feed changes. The spans format (slice 2) exists before floor's span mode (slice 4). The C40 shapes file exists before `feasibility.py`. Apart from findings 1–6, no type, invariant or check lands after the code that uses it.

**Threat model: MODELED (supplied).** threat-model-2 is embedded in the approved 03 (03:247-465). I applied it without re-modelling; the gaps are findings 4(c) and 6.

**Limitations:**
- **SMTC:** the packet reports SMTC broken, so no SMTC leg ran and no `sf-smtc-doctor` verdict was supplied. All evidence comes from native reads: `sha256sum`, `cat`, `sed`, `grep`, and `ls`/`command -v`/`podman machine list` for the prerequisites.
- **Tier:** Manual throughout. The line citations in the repository (recall.py:30,88-96,121; overlay.py:30,104; Makefile:137-183; test-rules.sh; scan.sh:32-46) come from direct reads.
- **Nothing executed:** no test, make target, JDK or podman run. The claim that the sandbox may refuse podman is inferred, not observed.
- **Prerequisites seen present:** the JDK Cellar path, podman (machine running), `go`, `jq`, `openssl`, `.venv-oracle`, the engine symlink, `corpus/stapler`, and 24 GiB free disk.
- **Not reviewed:** the full python-surface-gaps plan, beyond its Gate 4 rows.

**Other notes** (non-blocking; each can be folded into the fixes above):
- (a) The slice 1 witness step (2) checks only four names. Add a row count of at least 49,198 (probe-1, six releases), and record the count for C55/C29 sizing.
- (b) The slice 2 witness asks for ">1,000 site lines", which would still pass after losing about 70% of sites. Compare against probe-2's 5,078 (remoting) and 3,240 (Stapler) within a stated tolerance.
- (c) The slice 2 oracle loop runs without `tools/limit.py` and the C21 JVM flags. Use the same invocation regress-java will use.
- (d) Slice 1's "written into JAVA_FINGERPRINT after review" does not name a reviewer. Record an independent `shasum -a 256` of `lib/ct.sym` and `lib/modules` in slice-1.md.
- (e) T16's local TLS server needs a test CA: `openssl` or a committed test certificate should be named.
- (f) `javac` on PATH is the moving `/opt/homebrew/opt/openjdk` link, so T10's positive control should call the pinned `$JAVA_HOME/bin/javac`.
- (g) Slice 4's `regress-java` witness should require `sites` > 0 on each corpus for at least one seed entry. Neither corpus starts a process (C8), so the `exec`/`ProcessBuilder` entries give 0 sites.

**SMTC receipt:** no leg was `run`. Every SMTC recipe was `refused` per the packet ("SMTC is broken in this session"), with no doctor verdict supplied. Fallback: native reads of the files listed above, at Manual tier. This verdict is not SMTC-backed.
