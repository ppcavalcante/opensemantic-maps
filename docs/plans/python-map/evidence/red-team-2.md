# Red-team 2: Gate 2 architecture, Python semantic map

```text
Review kind: red-team
Verdict: NEEDS REVISION
Review: independent
Subject: architecture docs/plans/python-map/02-architecture.md=b14c30dd60ceb568b925dacea15916e825d47c344f0be3456d974329d79b30b7; docs/plans/python-map/01-product.md=5090717911ed976272caa85b4c70cfccbbc7f1232223a945cf203ea3e81c4612; docs/plans/python-map/evidence/threat-model-1.md=a0aba114b17eb2cdff6fa45796ba58fcf30bd1a822e141256501e11784c73a1c
```

**What the architecture is for:** it takes the Go machinery (surface, map, generator, coverage meter, oracle recall) and applies it to Python. The Gate 1 bar is 0 unreviewed items plus recall of at least 90% on pip and on borg separately. Recall is measured against a mypy oracle, with the `# nosec` floor reported beside it.

**Bottom line:** mypy as the oracle and typeshed as the surface are sound choices. But C7's definition of an item comes from what a stub *declares*, and in the pinned typeshed many of the most security-relevant public names are only re-exported, star-imported or inherited. With that definition, "0 unreviewed" says nothing about those names. The oracle's sites for them also drop silently out of recall's denominator, which pushes the number *up*. On top of that, the planned 90% has no measured feasibility yet, and C13–C17 are not assigned to any file in the Fit table.

## Findings

### 1. BLOCKER: C7 leaves re-exported, star-imported and inherited public names out of the surface
- **Lens:** Foundations.
- **Location:** C7; §Constraints "Surface size"; the Fit row for `build/surface_python.py` ("typeshed stubs → surface TSV", `ast` only per C17). The C3 alias table, owned by `oracle.py` and deferred to Gate 3.
- **Evidence (Manual/Structural, measured on the pinned stubs):** I parsed the typeshed bundled with mypy 2.3.1 (the probe venv, `__version__ = "2.3.1"`) with `ast`:
  - `os/path.pyi` declares **0** defs. Its whole body is `from posixpath import *` / `from ntpath import *`.
  - `asyncio/__init__.pyi` declares 0 defs and has 19 star imports.
  - `sqlite3.connect` exists only as `connect as connect` (a re-export).
  - `io.TextIOBase` is `class TextIOBase(_TextIOBase, IOBase): ...` with no members. `_io.TextIOWrapper` does not declare `read` either, because it is inherited from `_io._TextIOBase`.
  - Across 663 public modules: 2,156 `X as X` re-exports (1,135 of them from private modules) and 29 star-import modules.
  - The quoted size (~20,900 names in 661 modules) is a def/class count, so none of these are in it.
- **Failure scenario:**
  1. `surface_python.py` emits no `os.path.join`, `sqlite3.connect` or `open().read`/`.write` item.
  2. `coverage.py` reports 0 unreviewed, because nothing unreviewed exists to report.
  3. The oracle resolves `posixpath.join` and `_io._TextIOBase.read`. The C3 table maps them to public ids that are not in the surface, or it is built by a different resolver than the surface (mypy semantic analysis versus `ast`).
  4. So the core file, path and DB sinks can be neither classified nor measured. Rework is certain once Gate 3 designs the alias table.
- **Smallest fix:** redefine C7 so that an item is a name *reachable from a public module's namespace*: re-exports and star imports resolved, with `__all__` honoured. Each public class's members include inherited members up its MRO, attributed to that public class. Then state at Gate 2 that `surface_python.py` and the oracle's normaliser share **one resolver**. Semantic analysis of the stubs keeps C17 intact (no import). Re-measure the size afterwards.

### 2. MAJOR: `recall.py` silently drops unnormalised and `Any` sites, so the number can only go up
- **Lens:** Verifiability.
- **Location:** Fit row `tools/recall.py` ("change: Python kinds in `forms_for`" only); §Failures ("counted apart, never as misses"); C3; C16.
- **Evidence (Structural, SMTC `file read tools/recall.py`):** the denominator is `oracle[(sym.id, fm)]` for each map entry's exact `api`. Any oracle line whose symbol is not a map id is ignored, with no count. No code path reports `Any` sites or unmatched names.
- **Failure scenario:**
  - An alias-table gap such as `_sqlite3.connect` left unnormalised, or a C16-rejected shadowing site, simply vanishes from the denominator.
  - borg has only 22 of 121 files typed and has C extensions (candidates-1), so most of its receivers may be `Any`. It could print "95%" over a small, module-function-heavy residue, and nothing on the report would show that.
  - pip's scope is undefined: candidates-1 excluded `_vendor/`, but the architecture never says whether the oracle, the scan and the floor include it. The pip number can therefore measure vendored requests/urllib3 rather than pip.
  - pip's floor is a single `# nosec` line.
- **Smallest fix:** extend the recall.py row and the oracle TSV contract with counted categories printed beside TOTAL for each corpus:
  - `Any` receivers;
  - resolved-to-stdlib sites that are not in the surface;
  - shadowing sites that were rejected.

  Treat a non-zero "resolved, not in surface" count as a failed normalisation. That makes it fail closed, in line with C16. Also fix `_vendor/` and test-directory scope per corpus in `corpus.yaml`, applied the same way to the oracle, the scan and the floor.

### 3. MAJOR: nothing measures early whether the patterns can reach 90% on pip and borg
- **Lens:** Hard bar.
- **Location:** §Constraints, first bullet (engine measurement is "the first slice's work"); C3; C6.
- **Evidence (Manual):**
  - The oracle has only run on a 29-line fixture (probe-1).
  - candidates-1 states that type-checking pip and borg under 2.3.1/3.14 "is not yet run".
  - The probe's typed sites are exactly those that are hard for patterns: `self.rfile.read` resolved through the MRO, and `open(...).read` resolved through a return type.
  - Go's `typed` VIA rests on ENGINE-NOTES §9 measurements. Python has none.
- **Failure scenario:**
  1. The ~20,000-item classification (the irreplaceable human work, per CLAUDE.md Strategy step 5) finishes first.
  2. Only then does the first pip run show that most resolved sites are methods on inferred or attribute receivers, which `var`/`ctor` shapes cannot reach.
  3. That recall is structurally below 90%, and it is discovered after the expensive work.
- **Smallest fix:** add a go/no-go gate before classification:
  1. Run the oracle on pinned pip and borg. Report the site share by form: module function, class construction, method on a local variable, method on an attribute, method on a parameter, and `Any`.
  2. Measure the Opengrep Python shapes against a fixture of each form.
  3. State the achievable ceiling per corpus.

  If the ceiling is below 90%, return to Gate 1 before classifying.

### 4. MAJOR: C10's list of shared-layer changes leaves out Go-only code its own evidence names
- **Lens:** Dependencies.
- **Location:** C10; Fit row for `build/common.py`, `generate.py` and friends.
- **Evidence (Structural, SMTC `file read build/generate.py` L45–175, plus repository-structure §4):**
  - Fixture post-processing matches imports by `p.startswith(pkg + "/")` and `.{mem}(`, and filters on kinds `("method","imethod","field")`.
  - `_typed_as_other` parses the Go-only form `var X *?q.T`.
  - `name_groups` assumes Go kinds.
  - The schema's `via` enum and `exclusion.kinds` enum are Go-only.
  - `vkey` accepts only `go1.N`/`vX.Y.Z`.
  - The 5-field TSV has no field for C7's platform guard.

  C10 lists only `split_api`, schema `lang`/`api`/`as_of`, `vkey`, `EXT` and the base-surface path.
- **Failure scenario:** the Python kinds (class attribute, module variable) never enter `by_name`. Import-scoped name hits are never credited, so generated fixtures fail `make check`. Or the fix is patched ad hoc inside shared code, and the Go byte-identity promise breaks late.
- **Smallest fix:** make the C10 list complete, using repository-structure §4 as the checklist:
  - Python kind vocabulary mapped to the `forms_for` / `name_groups` roles;
  - per-language `via` and `exclusion.kinds`;
  - fixture post-processing and `_typed_as_other` moved behind the `lang` contract;
  - a Python version key (VERSIONS lower bounds are fake, per research-3; only the removal release is meaningful);
  - where the platform guard lives in the TSV (e.g. `detail`);
  - one id per qualified name even when several overloads or `sys.version_info` branches declare it (a de-duplication rule).

### 5. MAJOR: C13–C17 are adopted, but no file in the Fit table owns them, and one row contradicts them
- **Lens:** Security.
- **Location:** Fit table; §Data; C15; C16; C17.
- **Evidence (Manual, threat-model-1 T4, T5, T7, T8 and their verification properties):**
  - `tools/fetch-corpus.sh` is not in the Fit table, although C15 (full SHA, HEAD/clean check, `--`, https only) requires changing it.
  - `tools/scan.sh` is marked "reuse as is", but T5 requires a scan timeout and memory limit, and T7 requires the scan to use the same regular-file, inside-root filter. C16 claims both hold "for ANY repository".
  - No hash-locked requirements file for mypy is listed (C17).
  - The T1 canary fixture corpus and the T6/T7 filename and symlink fixtures are not in §Data.
- **Failure scenario:** the slices implement the oracle-side mitigations only. Opengrep follows a corpus symlink to `~/.ssh`, which is unmeasured (threat-model limitations), and copies the matched lines into `scan-results/*.md`. Or a hung scan leaves partial JSON that recall.py scores as complete.
- **Smallest fix:** add to the Fit table:
  - `tools/fetch-corpus.sh` (change: C15);
  - `tools/scan.sh` (change: limits and an explicit file list, T5/T7);
  - a hash-pinned `tools/oracle/python/requirements.txt` (C17).

  Add the canary and hostile-filename fixture corpora to §Data as the T1/T6/T7 verification inputs.

### 6. MINOR: the ~20,900 count cannot be used to plan slices
- **Lens:** Sizing.
- **Location:** §Constraints, "Surface size".
- **Evidence (Manual):**
  - The count inflates: `subprocess.pyi` alone has 12 `def run` (overloads × version branches), and the text itself says "overloads not de-duplicated".
  - The count also deflates: finding 1 adds re-exports, star imports and inherited members.
- **Failure scenario:** the package-group classification slices are sized from a number that is wrong in both directions by thousands, and the classification phase overruns.
- **Smallest fix:** mark the count as provisional. Re-measure it with the C7 definition from finding 1 and the de-duplication rule from finding 4 before Gate 4 sizes the slices.

## Checked clean

- **Coverage:** every Gate 1 requirement maps to a delivery and a check: C2 through coverage.py and regress, C4/C5 through VERSIONS plus the 26 modules, C9 per-corpus reporting, the non-goal "Go must not move" through drift. The corpus-scope gap is carried by finding 2.
- **Risk order:** the Constraints already put the engine Python-shape measurement first. The remaining ordering gap (no feasibility run on the real corpora before classification) is carried by finding 3.

## Threat model

MODELED (supplied, threat-model-1.md). T1, T2, T3 and T6 are covered by C13, C14 and C16. The gaps in T4, T5, T7 and T8 are in finding 5.

## Limitations

- The typeshed measurements used the probe venv's mypy 2.3.1 copy in the session scratchpad, not a hash-verified install. My re-export count includes relative `from . import X as X` lines.
- I did not measure how much inheriting members up the MRO would add.
- Opengrep's Python matching and the oracle's behaviour on pip and borg are unmeasured. Finding 3 is a risk assessment, not a measured ceiling.
- Code claims come from SMTC reads (Structural). The typeshed claims come from a native `ast` count (Manual).

## SMTC receipt

| Operation | argv (redacted) | Status | Outer/inner | Fidelity / truncation | Interpretation |
|---|---|---|---|---|---|
| search symbol | `smtc search symbol --root <root> --name-pattern 'split_api' --limit 6 …` | run | ok / 1 declaration, `enumeration_complete: true` | parse_health 72 files, 0 error nodes; not truncated | `split_api` is at `build/common.py` L29–41 (one-based), matching repository-structure §4 |
| file read | `smtc file read --root <root> --path tools/recall.py …` | run | ok / 133 lines | not clamped | the denominator is exact-id oracle sites only; no Any or unmatched count exists (finding 2) |
| file read | `smtc file read --root <root> --path build/generate.py --start-line 45 --end-line 175 …` | run | ok / 131 lines | not clamped | Go-only fixture post-processing and `_typed_as_other` sit outside the C10 list (finding 4) |
