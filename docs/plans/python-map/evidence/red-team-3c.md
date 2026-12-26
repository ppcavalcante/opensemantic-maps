# Red team 3c: the Gate 3 amendment C69–C73 (sf-red-team, one round under C65, 2026-09-24)

**NEEDS REVISION.** The C69–C73 decisions hold, but five test and text fixes were needed before slice 10. There is no BLOCKER.

Subject hashes: `03-program-design.md`=9693f7d3…22f0; `02-architecture.md`=4b2a2462…b097; `evidence/probe-5.md`=520d270a…7e0; `evidence/threat-model-3b.md`=ae0118fe…93847. The threat model was supplied as MODELED and applied, not redone.

## Answers

- **Q1 (C69).** Nothing changes in a non-WRITE role. The design before the amendment already emitted a bare `M.N` there; the only addition is that recall now also scores `call`. This matches the oracle, which emits `call` for a callee or decorator, `write` for a store, and `ref` otherwise (`oracle.py` L304–312). A class passed as a value becomes `value`, which is not scored, and no mapped `alias` exists.
  - Engine run on /tmp/rt5/app.py: `@sh.rmtree` and `sh.rmtree(p)` through `import shutil as sh` both match, with 0 errors.
  - The real effect is in the WRITE role, for the sinks `sys.path`, `sys.modules` and `sys.meta_path`. A plain read such as `name in sys.modules` is now a sink point. The same bare shape is also the only way to catch the actual writes `sys.path.insert` and `sys.modules[n] = m`, which the oracle scores as `ref`.
- **Q2 (C70).** Every branch behaves the same (engine run, 0 errors). The bare `$X.stdin` matched all of these:
  - the `with` constructor;
  - chained, typed read and typed write;
  - `+=`, `del`, a chained assignment and a callee.
  
  The class object `tarfile.TarFile.extraction_filter` matched in the qualified, from-import and read forms. `name_hits` without a form test mirrors a rule that matches every occurrence.
- **Q3 (C71).** Among mapped owners, only `builtins.str` has builtins method constructors: 27 (e.g. `bytes.decode`), next to 1,116 others. feasibility-2 § Limitations measured them inert, so no site slice 8 counted is lost.
- **Q4 (C72).** The decision is sound: probe-5 § 2 found 5 points where the default timeout gave 0. The measured set was split per (entry, form, main/import branch) rather than per (entry, label), so the per-(entry, label) cost has not been measured yet. T43 could not run as written.
- **Q5 (tests).** T42 and the T22 extension can fail if their behaviour is removed. T40, T41 and T25 had gaps, and T43 was broken.

## Findings, and what was done with each

1. **MAJOR: T43's stub could not drive `scan.sh`.** `scan.sh` writes to `--output` and then runs `jq` on that file. Without `SCAN_FILES` it also makes a SARIF call. **Applied:** the stub appends its argv to `$ARGV_LOG` and writes the JSON to the `--output` path, with `REPO`/`OUT` redirected to a temp dir. The expected result is one call with `--timeout 0`, or today's two calls and no `--timeout`.
2. **MINOR: the QA8-R1 paragraph contradicted C70.** **Applied:** that paragraph now says "every occurrence in a WRITE role". The C71 line is added: a `builtins` method constructor never makes a `ctor` line reached, and `synth` never picks one.
3. **MINOR: T40, T41 and T25 would still pass with part of C69/C70 missing.** **Applied:**
   - T40 now also checks the `synth` call, reference and assignment lines and `name_hits(write=True)`.
   - T41 adds typed and chained lines, and checks that no WRITE-role rule text contains `= $V` or `not_assigned`.
   - T25 adds a check that a non-WRITE variable does not score its `write` row.
4. **MINOR: the non-WRITE `name_hits` form test for `variable`/`alias` did not mirror the bare rule.** **Applied:** `variable`/`alias` have no form test in any role. C69 now states that every WRITE-role read is a point (`name in sys.modules`), and that the slice 11 source-sink read-out reads these.
5. **MINOR: C72 overstated what was measured.** **Applied:** C72 now names the per-(entry, form, branch) split of 344 rules, and puts per-(entry, label) timing in the slice 10/11 regress evidence. T22 now expects `scan-results/pip.json` to be absent afterwards.
   - **Not applied:** "add `SCAN_SECONDS ?= 1800`". The § Makefile paragraph already declares `SCAN_SECONDS ?= 1800` and `ORACLE_SECONDS ?= 1800`.

**Checked clean:** coverage (each C row has a design change and a test), dependencies (slices 10 and 11), risk order, foundations, sizing, and the hard bar, which is unchanged.

**Limitations:** the reviewer read `oracle.py`, `scan.sh`, `recall.py` and `_common.sh` directly, not through SMTC, and no SMTC leg was run. The engine runs are executed evidence. pip wall time with `--timeout 0` was not measured.
