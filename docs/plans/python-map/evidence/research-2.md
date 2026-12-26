# Research 2 — Python recall oracle (Gate 2, row C3)

Date: 2026-09-23 · Verdict: **UNKNOWN** (the leading candidate has been identified but not yet verified by a probe)

## Question
Which currently maintained, primary-documented tool or library API can, for
Python 3.14 source, enumerate every expression that resolves to a
standard-library symbol together with that symbol's fully qualified name and
file:line?

## Answer in one paragraph
**None documents this capability.** **mypy is the best-evidenced candidate.** It
is maintained (2.3.1, 2026-08-15), supports 3.14, and is independent of Opengrep.
Its build API keeps the inferred type of every expression. A hidden flag,
`--export-ref-info`, runs a function named `get_undocumented_ref_info_json`,
which emits `{line, column, target}` with fully qualified targets for every
`NameExpr` and `MemberExpr`. Both mechanisms are **undocumented internals**,
seen only in the source. The documented plugin hooks do receive full names, but
only for calls and instance attributes, and the plugin API is declared
experimental. pyright and basedpyright expose no per-expression names in bulk.
pytype stops at Python 3.12. **Recommendation for C3:** build the oracle on
`mypy.build.build()` + `options.export_types` (or `mypy/refinfo.py`), pin the
mypy version as `engine.yaml` pins Opengrep, and accept C3 only after the probe
in §4 passes.

## 1. Candidate matrix

| Fact | mypy | pyright / basedpyright | pytype |
|---|---|---|---|
| Resolved FQN per expression? | **Not documented.** Observed in source: `BuildResult.types` "Dictionary from parse tree node to its inferred type … Non-empty if export_types True in options" (`mypy/build.py`); `NameExpr/MemberExpr.fullname`; `mypy/refinfo.py` → `{line, column, target}` with target `"{TypeInfo.fullname}.{attr}"`, falling back to `"*.{attr}"` when unresolved. Documented subset: plugin `get_function_hook` / `get_method_hook` receive the fullname "using the class where the method is defined"; `get_attribute_hook` covers instance attributes. | **No.** `--outputjson` schema = `version, time, generalDiagnostics, summary`. `--verifytypes` = "Verify completeness of types in py.typed package". Per-expression data only via LSP (definition / hover / references), one position at a time; no documented bulk API. | xref emits "cross-reference data in kythe format" (docs/developers/tools.md); no invocation documented. Moot: see 3.14 row. |
| Python 3.14 target syntax | Yes. PyPI classifier "Python :: 3.14"; changelog: t-strings (PEP 750) in 1.20; experimental 3.14 WASM wheel in 2.2. PEP 758 / PEP 649 not mentioned: UNKNOWN (covered by the §4 probe). | Yes. Issues #10320 (PEP 750) and #10546 (3.14 multi-exception syntax) closed "addressed in next version"; default Python version moved to 3.14 per release notes. | **No.** README: "The last supported Python version for Pytype will be 3.12." Classifiers 3.10–3.12. |
| Maintained as of 2026-09 | Yes: 2.3.1 (2026-08-15), 2.3.0 (2026-07-13), 2.2.0 (2026-07-08). | Yes: pyright 1.1.414 (2026-09-10); basedpyright 1.40.1 (2026-09-10). | **No.** Last release 2024.10.11. |
| Access method | `mypy.api.run()` (documented, but returns only report text); `mypy.build.build(sources, options, extra_plugins=…) -> BuildResult` (undocumented); `Options.export_types`; hidden CLI `--export-ref-info` (`help=argparse.SUPPRESS`); plugins via `extra_plugins` / `plugins=` config. | CLI flags listed above; LSP server. | `pytype.tools.xref` (Kythe output). |

## 2. Findings (with citations)
1. mypy's release history and 3.14 support: https://pypi.org/project/mypy/#history ; https://mypy.readthedocs.io/en/stable/changelog.html (documented).
2. mypy's `BuildResult.types` and `build()` signature: https://github.com/python/mypy/blob/master/mypy/build.py (observed in source, not in the docs).
3. mypy's reference exporter: https://github.com/python/mypy/blob/master/mypy/refinfo.py ; flag defined as `internals_group.add_argument("--export-ref-info", action="store_true", help=argparse.SUPPRESS)` in https://github.com/python/mypy/blob/master/mypy/main.py (observed; the name `get_undocumented_ref_info_json` itself signals no stability promise).
4. mypy's plugin hooks and stability warning ("The plugin system is experimental and prone to change … no guarantees about backwards compatibility"): https://mypy.readthedocs.io/en/stable/extending_mypy.html ; hook docstrings in https://github.com/python/mypy/blob/master/mypy/plugin.py (documented).
5. pyright's CLI and JSON schema: https://github.com/microsoft/pyright/blob/main/docs/command-line.md ; releases https://pypi.org/project/pyright/#history , https://pypi.org/project/basedpyright/#history ; 3.14 issues https://github.com/microsoft/pyright/issues/10320 , https://github.com/microsoft/pyright/issues/10546 (documented).
6. pytype's end of support: https://github.com/google/pytype (README), https://pypi.org/project/pytype/ ; xref https://github.com/google/pytype/blob/main/docs/developers/tools.md (documented).

## 3. Design caveats for a mypy-based oracle (to settle in the probe, not assumptions)
- **Defining-class resolution.** mypy names a method by the class that *defines* it. An inherited method may therefore resolve to a base class or a private typeshed module (e.g. `_io.*`, `posixpath.*` for `os.path.*`, `_socket.*`) rather than the public name the map uses. The oracle needs a normalization table, as the Go oracle does for embedded methods.
- **Unresolved receivers.** An untyped or `Any` receiver yields `*.attr` or nothing. Recall against such a receiver is not measurable. Count these separately; never fold them into a percentage (as with D8).
- **Unchecked function bodies.** By default mypy does not type-check the bodies of unannotated functions, so the probe must run with `--check-untyped-defs`.
- **Stability.** Pin the exact mypy version. Internals can change without a deprecation period.

## 4. Settling check (run before accepting C3)
A ~15-line script on a fixture file calling `mypy.build.build([BuildSource(path, None)], opts)` with `opts.export_types = True`, `opts.check_untyped_defs = True`, `opts.python_version = (3, 14)`, walking the module's `CallExpr`, `NameExpr` and `MemberExpr` nodes and printing `node.fullname` or `type_fullname(result.types[node.expr]) + "." + node.name` with `node.line` — or `mypy --export-ref-info --check-untyped-defs --python-version 3.14 fixture.py` and the `.refs.json` in the cache directory.
**Pass:** `subprocess.Popen.communicate`, `subprocess.Popen`, a resolved `os.path.join` (name recorded as emitted), and a resolved `.read` target, each with the correct line; PEP 758 / t-string lines parse without error.
**Fail:** any of those is `*`-prefixed or missing. Then evaluate Jedi, ty and pyrefly (§5).

## 5. Not evaluated (out of the requested scope)
Jedi (`Script.infer` / `goto`, `Name.full_name`), ty and pyrefly.

Sources: https://pypi.org/project/mypy/#history · https://mypy.readthedocs.io/en/stable/changelog.html · https://mypy.readthedocs.io/en/stable/extending_mypy.html · https://github.com/python/mypy/blob/master/mypy/build.py · https://github.com/python/mypy/blob/master/mypy/refinfo.py · https://github.com/python/mypy/blob/master/mypy/main.py · https://github.com/python/mypy/blob/master/mypy/plugin.py · https://github.com/microsoft/pyright/blob/main/docs/command-line.md · https://github.com/microsoft/pyright/issues/10320 · https://github.com/microsoft/pyright/issues/10546 · https://pypi.org/project/pyright/#history · https://pypi.org/project/basedpyright/#history · https://github.com/google/pytype · https://pypi.org/project/pytype/
