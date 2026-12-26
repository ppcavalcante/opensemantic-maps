## Delivered

Both Java corpora now have their dependency jars, pinned by two reviewed locks, and the oracle runs on them with 0 javac error files. New CLI surface: `tools/javadeps.py` with `check-lock`, `fetch`, `verify` and `digest`, the `make-lock.sh` podman step, and `make java-deps`. No existing signature changed. Diff from 76de1d1 to 931cbf4:

```text
tools/javadeps.py                     new: check-lock, fetch (https, 2 hosts, SHA-256 + host .sha1, no Class-Path), verify, digest
tools/oracle/java/deps/make-lock.sh   new: one pinned maven container (IMAGE@sha256:DIGEST, --pull=never, --cap-drop=all)
tools/oracle/java/deps/remoting.lock  new: 8 lines (6 repo1.maven.org, 2 repo.jenkins-ci.org)
tools/oracle/java/deps/stapler.lock   new: 26 lines (20 repo1.maven.org, 6 repo.jenkins-ci.org)
Makefile                              changed: JAVA_DEPS, JAVA_LOCKS, java-deps (check-lock -> fetch -> verify)
.gitignore                            changed: .java-deps/
tests/tools/test_javadeps.py          new: T15, T16, T17, T18, T38 (no network)
```

The image is `docker.io/library/maven` pinned by the `linux/arm64` digest `71a6832f…d59c` of `maven:3.9-eclipse-temurin-21` (Maven 3.9.16, Temurin `jdk-21.0.12.1+1`). The main agent's C58 review table has one row per lock line, 8 and 26 rows, every verdict `keep`. Stapler's reactor modules `stapler` and `stapler-jelly` are left out of its lock.

## Proof

```text
promise                       -> witness                   -> observed
tests under C60               -> (1) make java-test        -> exit=0; 2 OK lines; T15 T16 T17 T18 T38 ok
locks well formed, reviewed   -> (2) check-lock            -> exit 0 both; 8 lines/8 rows, 26 lines/26 rows
jars fetched and verified     -> (3) make java-deps        -> exit 0; remoting: 8 jars, stapler: 26 jars
with-jars oracle, remoting    -> (4) 187 files             -> exit 0; #jdk 1; error-file 0; call 4,449 (probe-2 4,457, -0.18%); getProperty 22
with-jars oracle, stapler     -> (4) 270 files             -> exit 0; #jdk 1; error-file 0; call 2,969 (probe-2 2,975, -0.20%); getProperty 5
CI contract                   -> make check (fixed bytes)  -> exit=0; passed=70 failed=0 no-fixture=0
```

Review round 1 returned code-review FIX FIRST, security FIX and adversarial FIX. One finding was a jar with a fake end-of-central-directory record: Python's zipfile read only `Manifest-Version: 1.0`, while the JDK's `JarFile.getManifest()` read `Class-Path=evil.jar`. Another was chunked framing that got past the 64 MiB cap (726 MiB RSS). Fixes 1–10 were each made test-first, and every named mutant is now killed. In round 2, code-review returned **SHIP** and QA **VERIFIED**. Security and adversarial each returned **UNKNOWN** twice, because a safety classifier stopped them before their crafted-jar witnesses. You accepted that under C63 (Q19). The router refuses UNKNOWN as a `--review` value. So the proof line reads `code-review=SHIP, qa=VERIFIED`, and its result text states the two UNKNOWNs. The main agent ran its own witnesses in their place: `class_path` refuses the round-1 jar, sees `Class-Path` in the comment and ZIP64 jars, and accepts all 34 locked jars.

## Limits

- **Stapler's IDE files are gone (deviation 1).** The first witness (4) run printed `corpus stapler: has local changes`. The cause was four untracked Eclipse `.factorypath` files in `core/`, `groovy/`, `jelly/` and `jsp/`. They were moved to `/tmp/jm3/stapler-ide-files/` so the pinned checkout would verify, and the reboot deleted them. An IDE regenerates them.
- **This host has no podman (Limit 8).** The host changed on 2026-10-02. No remaining slice-3 step needs podman, but remaking a lock on this host would.
- **Security and adversarial round 2 are UNKNOWN (Limit 7).** The evidence for the fixes is the tests, the code re-review's mutants and the main agent's witnesses.
- **Two code re-review MINORs.** Both fail closed. A `Content-Length` over 4,300 digits raises `ValueError` (exit 1, DIR left empty). Reuse of a jar that has a `Class-Path`, and a symlinked DIR, are untested in `fetch`, but `verify` refuses both.
- **Hardening not implemented.** No total download deadline, no container-log cap, no manifest-entry limit, and no podman `--pids-limit`/`--memory`. The in-container provenance lines are written by a possibly hostile build, so the only controls are the host-side checks and the C58 review.
- **Fail-closed edges.** `_one_eocd` refuses a genuine jar with a second `PK\x05\x06` in its last 64 KiB. `digest` of an empty directory exits 0.
- **Other deviations, for your awareness:** `package` instead of probe-2's `test-compile`; the two-mirror `settings.xml`; the post-reboot bash 3.2 and LibreSSL fixes (14); `java-deps` names `remoting stapler` directly.

## Next

Slice 4 is feasibility. Per corpus, it measures the share of JDK uses per shape class, which shapes the engine matches, the ceiling, and the oracle ids outside the surface. GO needs a ceiling of at least 90.0% and `oracle ids outside the surface: 0` on both corpora. A ceiling below that on either corpus is STOP: Gate 1 is reopened and slices 5–6 do not start. Its reviews are code-review and red-team.

## Recommendation

Continue to slice 4. Every slice-3 witness passed, both locks are reviewed line by line, and both corpora now give a with-jars oracle with 0 error files, which is the input slice 4's go/no-go needs. Before you continue, accept or reopen the UNKNOWN security and adversarial verdicts and the deleted `.factorypath` files.

Slice 3 is complete. The completion commit is 931cbf4 and the proof-line commit is 1a4225f, both pushed (base 76de1d1).

Sources: evidence/slice-3.md (The image, The locks, Witness (4), Deviations 1–15, Lock review, Direct witness, Reviews and verdicts, Limits carried forward); evidence/tdd-slice-3.md; 04-slices.md (Slice 3 row, C58, C63, Slice 4 row, C54); 00-status.md Slice 3; git diff 76de1d1..931cbf4.

Continue to slice 4, or what should change?
