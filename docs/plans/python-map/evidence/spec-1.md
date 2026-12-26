# sf-spec-authoring: invariant I2

**Verdict: UNKNOWN.** SMTC can't express clause (a) at all. It can express only part of clause (b). So there is no candidate that enforces all of I2, and nothing should be written to `.smtc/analyzers/` as "I2".

**Invariant I2** (03-program-design.md:365): only `resolve.build` constructs mypy `Options`, and nothing under `tools/oracle/python/` imports `mypy.main`, `mypy.api`, `mypy.config_parser`, `subprocess` or `pip`.

**Overlap check:** `smtc spec list` returned 0 specs, so no existing check owns I2. The obligation registry has the right property class, `architecture/forbidden_dependency`, but it is `runnable: false` ("ModuleDependencySlice has no wired executor"). It lists only java, go, rust and typescript, not Python.

## Missing capabilities (the reasons for UNKNOWN)

1. **Clause (a), imports: not supported.**
   - `structural_pattern` rejects `imports:`. Its only fields are `declarations`, `call_sites`, `value_constraints`, `scope`, `where`.
   - Import statements are not call sites.
   - `declarations.kind: [import]` gave the same 2 findings (`run`, `not_build`) as `kind: [function]`. So SMTC does not model imports as declarations.
   - The only other spec kinds are `ordered_obligation`, `taint_query` and `scored_filter`, and none of them models imports.
   - Using calls instead of imports would be dishonest: `subprocess.run(...)` is reported as call site `'run'`, which loses the module.
2. **Clause (b), "only inside `build`": only partly expressible.**
   - `call_sites.in_method` accepts only a positive list, and it matches substrings: `in_method: ["build"]` matched a call inside `not_build`. There is no negation (`["!build"]` returned 0 on both controls).
   - The only fields `where:` can test are `severity, file, line, summary, type, count, path.count`. None of them is the enclosing function.
   - `scope:` is refused: "scope is unsupported for structural_pattern; files, packages and caller_paths are not implemented".

**Proposed next step:** the main agent decides between (i) adding an SMTC capability (a working `architecture/forbidden_dependency` for Python, or import predicates plus an enclosing-function negation for structural patterns), and (ii) enforcing I2 with a non-SMTC check, such as an Opengrep rule or a small AST test in `make check`. That choice is outside this agent's scope.

## Partial candidate (clause (b), file level only) — validated, not KEEP

```yaml
name: oracle-python-options-outside-resolve
kind: structural_pattern
severity: high
call_sites: {calls: {name: ["Options", "*.Options"]}}
where: 'file matches ".*/tools/oracle/python/.*[.]py" and not (file matches ".*/tools/oracle/python/resolve[.]py")'
```

This flags `Options(` built in any file under `tools/oracle/python/` except `resolve.py`. It does **not** catch a second function inside `resolve.py` that builds `Options`. A probe `helper()` in `resolve.py` returned no finding, as expected.

## Control files (for `docs/plans/python-map/controls/`)

`unsafe/tools/oracle/python/forbidden_imports.py` (clause a; SMTC cannot detect this, but it is the right fixture for any future checker):
```python
import subprocess
import pip._internal
import mypy.api
from mypy.main import main
from mypy import config_parser


def run():
    return subprocess.run(["mypy"])
```
`unsafe/tools/oracle/python/stray_options.py` (clause b):
```python
import mypy.options


def not_build():
    return mypy.options.Options()
```
`safe/tools/oracle/python/resolve.py`:
```python
import mypy.build
import mypy.options
from mypy.modulefinder import BuildSource


def build(paths):
    options = mypy.options.Options()
    options.preserve_asts = True
    sources = [BuildSource(p, None) for p in paths]
    return mypy.build.build(sources=sources, options=options)
```
The files are staged under `<scratch>/scratchpad/i2/{unsafe,safe,empty,absent,probe}`. Unsafe control root: `.../scratchpad/i2/unsafe`.

## Validation commands and results

Session `sf-spec-author-2026-09-23`. Every run was `smtc spec run --root <root> --spec '<yaml above>' --format json --max-tokens 2048 --session-id sf-spec-author-2026-09-23`.

| Root | Result |
|---|---|
| `i2/unsafe` | 1 finding: `stray_options.py` line 4 (zero-based; line 5 one-based), `'mypy.options.Options'`, Complete/Available |
| `i2/safe` | 0 findings, Complete, no VacuousObligation |
| `i2/empty` (no files) | 0 findings, Complete |
| `i2/absent` (`tools/` without `oracle/python/`) | 0 findings, Complete |
| repo root | 0 findings, Complete (the product source doesn't exist yet) |
| `i2/probe` (edge cases) | 2 findings: `Options()` and `mo.Options()` in `forms.py`. `BuildOptions()`, `other/elsewhere.py` and `resolve.py:helper()` did not fire. The last one is the known gap. |

Nothing fired for clause (a) with any SMTC spec kind.

## Limitations

- **Tier:** Structural (spec findings). Clause (a) has no evidence at all.
- **Unknown fields are silently ignored in one place:** an unknown `declarations.kind` value such as `bogus` or `import` doesn't error. It widens the match to every function. Anyone authoring against this schema could get a false "working" spec.
- **Aliased constructors are missed:** a form like `O = Options; O()` is not caught.
- **Duplicate findings:** overlapping name globs report the same call site twice (seen with `["*Options", "*"]`).

## SMTC receipt

| Operation | Args (session omitted) | Status | Outer / inner | Fidelity / truncation | What it showed |
|---|---|---|---|---|---|
| spec list | `--root <repo>` | run | ok / — | none | 0 specs, no overlap |
| file grep `I2` | `--root <repo>` | run | ok / — | not truncated | I2 text at 03-program-design.md:365 |
| spec obligation list-classes | `{"family":"architecture"}` | run | ok / property_classes | runnable_total 0 | forbidden_dependency not runnable, no Python |
| spec run (schema probes, ~12) | various `imports`/`scope`/`where`/`in_method` shapes | run | failed / `analysis_failed` | — | schema limits listed above |
| spec run (candidate ×5 roots + probe) | as in the table above | run | ok / Complete, Available | not truncated, no refs | clause (b) holds at file level only |
