## What problem do we have?
Slices 1–6 are done: feasibility said GO, and `make regress-java` works. But it measures only the seed map (remoting 27/27, Stapler 6/6). Almost all of the surface's 50,240 ids are still unreviewed. C55 holds that classification, the cross-check and the docs come in this Gate 4 update, with the full Gate 4 cycle. Red-team-5 (NEEDS REVISION) measured problems in the first draft before any classification ran:
- With 1,932 entries, `tools/test-rules.sh` timed out after 600 s. Test time grows about with the square of the entries.
- The engine rejects bare `inf` and `NaN` member names.
- Once `InputStream.read` is mapped, `System.in.read()` fires the seed entry unannotated.
- The classification witness passes on nothing.
- The package assignment departs from C71.
- The cross-check slice cannot see a wrong exclusion.

## How will we solve it?
Fourteen slices run in a chain, 7 → 20. Slice 7 gets the generator ready (C78). Slices 8–18 classify by theme, most security-relevant first (C71). Slice 19 cross-checks and slice 20 completes and documents.

| # | Outcome | APIs used or changed | Witness (what fails today) | Temporary limit |
|---|---|---|---|---|
| 7 | Generator ready: Java-only fixture split, YAML quoting, no fixture clash | `build/generate.py` (a `lang` hook Go/Python do not define), `build/lang/java.py`; new `test_generate_java.py`, `stress-8.yaml` | T46–T48 (do not exist); every stress rule-test file passes at `RULE_TEST_SECONDS`=300 (one times out at 600 s today); Go/Python `git diff --exit-code "$BASE"` | none |
| 8–18 | Every id of the slice's packages in `class-groups.tsv` is mapped or excluded with a reason | `maps/java.yaml`; regenerated `rules/java/`, `tests/java/generated/`, `coverage/java-coverage.json`; C72 rows in 04-slices.md | unreviewed prints 0 (today non-zero); mapped + excluded = the tsv sum; `RULE_TEST_SECONDS=300 make check`, no `timed out`; `make regress-java` with 2 `- recall:` lines; one `- read:` per `source-sink` function; regress diff empty | recall covers the map so far; seed labels stay provisional until their package's slice |
| 19 | Cross-check clean (C28, C80) | `crosscheck-java.py` on `../opengrep/tests/semgrep-rules/java`; new `crosscheck-names.md` | `in-scope names the map cannot classify: 0` (84 today); one `- disposition:` line per ambiguous or absent name; one `- excluded unique-jdk:` line per excluded `unique-jdk` name | none |
| 20 | Complete and documented | `CLAUDE.md`, `docs/BASELINES.md`, `DECISIONS.md`, `TOOLING.md`, `ENGINE-NOTES.md`, `test_feed.py` | `unreviewed 0`; found/sites ≥ 0.9000 on both corpora; `grep -c "seed:"` prints 0; `## Java` in BASELINES; Known limits cite `java-map C66`/`C67`/`C68`, PartialParsing, `Index.closer` (each greps 0 today) | none |

These are the slices and their ids from `class-groups.tsv`: 277 packages and 50,240 ids, each package in exactly one slice (C74).

```text
 8 I/O, files, archives    1,946    14 CORBA, RMI, naming          4,098
 9 network                 1,358    15 management, logging, prefs  2,085
10 lang, reflection, ...   6,785    16 util, time, text, beans     6,189
11 security and crypto     2,656    17 desktop and UI             18,983
12 XML and web services    3,519    18 incubator and the rest      1,305
13 SQL                     1,316
```

**Your answers, recorded as rows:**
- C63 and C70: how the reviews of slices 3 and 6 are recorded.
- C64 and C65: the admitted per-site ceiling decides GO.
- C66: `static-mixed`.
- C67 and C68: the 16 ids with a gap in their range and the 17 merged field/method pairs stay as known limits.
- C69: a map entry on an enum type is refused.
- C71: eleven theme slices.
- C72: you confirm each slice's judgement calls before the next slice starts.
- C73: each slice gets QA plus an independent label review.

**Decided from evidence. Object here if needed:**
- C74: `class-groups.tsv` owns the package assignment.
- C75: recall, floor and regress time are watched. Below 0.900, or over 1200 s, is recorded and fixed or carried to slice 20. A fix may touch only the files C75 names. No label is changed only to raise recall.
- C76: podman is a lock-step tool only.
- C77: the proof lines record the real verdicts.
- C78: slice 7 comes first.
- C79: package moves: `java.beans` → 16, `java.lang.management` → 15, `javax.net.ssl` → 11. Slice 17 names its carve-outs.
- C80: the `unique-jdk` exclusions are re-read.
- C81: 50 random single-id exclusions per label review.
- C82: slices 7–20 change no tool code. Slice 7 amends 03's `## Files` (`build/generate.py`).
- C83: `RULE_TEST_SECONDS=300` in every classification witness.

## How will we confirm it is solved?
All of this is planned. Nothing has run.
- Slice 7: the stress map of slice 8's ids passes rule tests at 300 s, and Go/Python generated files do not move. This is checked by T26 and by `git diff --exit-code` against `BASE`.
- Slices 8–18: the classification witness with `N`. It refuses an empty package list or a `coverage.py` failure, and requires 0 unreviewed, the tsv sum, `failed=0`, recall recorded and the regress diff empty.
- Slice 19: a cross-check result of 0, with the count of disposition and re-read lines equal to the script's buckets.
- Slice 20: found/sites ≥ 0.9000 on remoting and Stapler (C7), and the docs quote measured output.

Recommendation: approve. The update covers all six of red-team-5's findings: findings 1–2 by C78, C75 and C83; 3 by C79; 4 by C74 and the refusing witness; 5 by C80; 6 by C81. Gate QA's round 5 has no blocking finding.

Limits:
- The evidence is Manual tier. SMTC was DOWN: an orphaned daemon holds the runtime.
- QA did not run slice 7's stress run, `make check` or `make regress-java`. Red-team-5's scratch maps are under the session scratchpad.
- N4 is accepted: slices 19 and 20 run `make check` at the default 600 s.
- Remaking a lock on this host needs podman reinstalled (C76).
- The last verdicts were security=UNKNOWN and adversarial=UNKNOWN for slice 3 (C63), and security=FIX and adversarial=FIX for slice 6, with every finding closed (C70).

Status:
- Gate 4 was reopened after slice 6. Slices 1–6 are complete, and slices 7–20 have not started.
- sf-gate-qa is READY at round 5 (`gate-4-qa.md`). That round ran past the three-REVISE limit with your go-ahead.
- `router gate-qa verify` returned READY.
- READY is not your approval.

Sources: 04-slices.md (C63–C83, slice rows 7–20, Witness commands, Slice 7–20 interfaces); gate-4-qa.md; evidence/red-team-5.md; evidence/class-groups.tsv; 00-status.md.

Approve Gate 4, or what should change?
