# Research 3 — Python stdlib API surface source (Gate 2, C7)

Date: 2026-09-23 · Verdict: ANSWERED · Method: web, read-only, no probes run

## Question
Which primary source can enumerate the public API of the Python 3.14 standard
library AND of the 26 modules removed in 3.12/3.13, platform-independently
(including Windows-only and Unix-only modules), with per-symbol kind (function,
class, method, attribute/constant) and version availability?

## Decision
Gate 2 row C7: what defines "one standard-library item", so that completeness
(0 unreviewed) is measurable for Python the way `$GOROOT/api/go1*.txt` makes it
measurable for Go.

## Answer
**Use typeshed `stdlib/` stubs, pinned to one git commit, with `stdlib/VERSIONS`.**
One item is one public name in a stub. That means a module-level `def`, `class`
or annotated variable, or a `def` or attribute inside a class. The name comes from
the module path in `VERSIONS` plus the qualified name in the stub. The `sys.platform`
and `sys.version_info` conditions around a name are recorded as its availability.
This is the only candidate that meets all four criteria:

| Criterion | typeshed stdlib | Runtime introspection (CPython 3.14) | docs objects.inv |
|---|---|---|---|
| Platform coverage | Yes. One file set covers all platforms, and platform-only names sit inside `if sys.platform == "win32":` blocks | Module names only. `stdlib_module_names` is the same on every platform, but symbols can only be listed on the host OS | Yes. The docs are not tied to a platform |
| Per-symbol kind | Yes. It comes straight from stub syntax (`def`, `class`, a method inside a class, `Final` constant or annotated variable) | Partly. `inspect` says so itself: "not guaranteed complete" | Yes in principle, through Sphinx roles (UNKNOWN, see below) |
| Removed modules | Yes. All 26 are listed with upper bounds and have stub files | No. They cannot be imported on 3.14 | Only in older versions' inventories (3.11 or 3.12) |
| Version pinning | By git commit. Stdlib stubs have no separate releases | By interpreter build | One inventory per docs version, rebuilt over time |
| Completeness basis | Checked in CI against the runtime by stubtest on 3 OSes | "An interesting set of names", per the docs | Only names that are documented |

## Findings

1. **typeshed VERSIONS lists every one of the 26 removed modules with an upper bound.**
   Source: `python/typeshed` `stdlib/VERSIONS`, branch `main`, fetched 2026-09-23
   (raw.githubusercontent.com/python/typeshed/main/stdlib/VERSIONS). Documented.
   Header: `# Version ranges may be of the form "X.Y-A.B" or "X.Y-". The first form means that a module`
   / `# was introduced in version X.Y and last available in version A.B.`
   Lines quoted verbatim:
   ```
   cgi: 3.0-3.12
   lib2to3: 3.0-3.12
   tkinter.tix: 3.0-3.12
   distutils: 3.0-3.11
   imp: 3.0-3.11
   asyncore: 3.0-3.11
   ```
   The other 20 have the same form. aifc, audioop, cgitb, chunk, crypt, imghdr,
   mailcap, msilib, nis, nntplib, ossaudiodev, pipes, sndhdr, spwd, sunau,
   telnetlib, uu and xdrlib have `3.0-3.12`. asynchat and smtpd have `3.0-3.11`.
   Platform modules have open ranges: `winreg: 3.0-`, `msvcrt: 3.0-`, `_winapi: 3.3-`,
   `posix: 3.0-`, `fcntl: 3.0-`. The upper bound is the *last available* release,
   so the removal release is bound + 1: 3.13 for the `3.12` group and 3.12 for
   the `3.11` group. This matches Gate 1. The stub files are present at `main`
   (checked: `stdlib/cgi.pyi`, `stdlib/imp.pyi`, `stdlib/tkinter/tix.pyi`,
   `stdlib/distutils/`, `stdlib/lib2to3/`).
   Decision link: removed-module coverage and a per-module removal release come
   straight from a data file, with no hand curation.

2. **Per-symbol version and platform gates are ordinary `if` blocks in the stubs.**
   Source: `stdlib/shutil.pyi` and `stdlib/msvcrt.pyi` at `main`, 2026-09-23. Documented.
   Examples, quoted verbatim:
   `if sys.version_info >= (3, 14):` / `ExecError = RuntimeError`,
   `if sys.version_info < (3, 14):` / `__all__ += ["ExecError"]`,
   `if sys.platform == "win32" and sys.version_info < (3, 12):`, and in msvcrt:
   `# This module is only available on Windows` / `if sys.platform == "win32":`.
   Decision link: a generator can walk the `.pyi` AST and give each symbol a kind,
   a platform guard and a version guard. That is the Python equivalent of Go's
   per-release api files.

3. **typeshed versioning and scope.** Source: typeshed `README.md` at `main`,
   2026-09-23. Documented. Quotes: "Typeshed supports Python versions 3.10 to 3.14."
   Also: "a copy of the standard library part of typeshed is bundled with type
   checkers". Stdlib stubs have no independent release, so pin a **typeshed git
   commit** (the equivalent of `engine.yaml`). Do not pin a mypy or pyright version.
   `CONTRIBUTING.md` says typeshed drops a Python version three months after its
   end of life and removes the stubs after six months. It also says that
   undocumented objects are marked `# undocumented` and are generally accepted.
   Consequence: the `3.0-3.11` modules (distutils, imp, asynchat, asyncore, smtpd)
   may be deleted from `main` once 3.11 support is dropped. The pinned commit
   keeps them. Record the commit in the map header.

4. **typeshed is checked against the runtime on all three OSes.** Source:
   `.github/workflows/stubtest_stdlib.yml` at `main`, 2026-09-23. Documented. The matrix is
   os `["ubuntu-latest", "windows-latest", "macos-latest"]` and python-version
   `["3.10", "3.11", "3.12", "3.13", "3.14", "3.15"]`. `tests/README.md`: stubtest
   checks "the stdlib stubs against the objects at runtime", using per-version
   allowlists (`stdlib/@tests/stubtest_allowlists/py312.txt.local`, …).
   Decision link: this is the completeness evidence for the source itself. A
   runtime name that stubtest tolerates is listed in an allowlist, so it can be
   seen rather than lost silently.

5. **Runtime introspection lists modules on every platform but symbols only on the host, and it is not rigorous.**
   Source: docs.python.org/3/library/sys.html (`sys.stdlib_module_names`, "Added in
   version 3.10"): "It is the same on all platforms. Modules which are not
   available on some platforms and modules disabled at Python build are also
   listed. … For packages, only the main package is listed". Also from
   docs.python.org/3.14/library/functions.html (`dir()`): "it tries to supply an
   interesting set of names more than it tries to supply a rigorously or
   consistently defined set of names, and its detailed behavior may change across
   releases". From docs.python.org/3/library/inspect.html: `getmembers()` returns
   metaclass attributes only if they are listed in a custom `__dir__()`. Documented.
   Decision link: introspection is useful for checking module names against a
   3.14 build. It cannot be the surface: it misses Windows-only symbols on Unix
   and the reverse, it has no removed modules on 3.14, and it lists no submodules.

## objects.inv (docs inventory)
- docs.python.org/3.14/objects.inv exists. Header, observed verbatim:
  `# Sphinx inventory version 2` / `# Project: Python` / `# Version: 3.14` /
  `# The remainder of this file is compressed using zlib.`
- Sphinx describes it as "a mapping from object names to URIs". It can be dumped with
  `python -m sphinx.ext.intersphinx https://docs.python.org/3/objects.inv`
  (sphinx-doc.org intersphinx page). Sphinx does not say whether undocumented objects are included.
  By construction, it only covers objects that have a docs directive.
- Removed modules have docs only in older versions. Example: docs.python.org/3.12/library/cgi.html
  exists ("Deprecated since version 3.11, will be removed in version 3.13") and
  documents FieldStorage, MiniFieldStorage, parse, parse_multipart, parse_header, test,
  print_* and the getfirst/getlist methods.
- UNKNOWN: the per-symbol role values (`py:function`, `py:method`, `py:attribute`,
  `py:data`, …) and the symbol counts in the 3.14 inventory. The payload was not decompressed.
  **Settling check:** run `python -m sphinx.ext.intersphinx https://docs.python.org/3.14/objects.inv`
  and grep the `py:` sections.
- Best use: a **cross-check**, not the surface. Names in typeshed that are missing from
  objects.inv are candidates for undocumented or private (see `# undocumented`). Names in
  objects.inv that are missing from typeshed are gaps to report.

## Recommendation for C7
1. Surface source: typeshed `stdlib/**/*.pyi` at a pinned commit, plus `stdlib/VERSIONS`.
   Build `coverage/python-api-surface.txt` by parsing the stubs with `ast`. Record the
   qualified name, the kind, and the `sys.platform`/`sys.version_info` guard for each.
2. Select modules with VERSIONS: ranges that cover 3.14, plus the 26 bounded modules.
   The removal release for each is its upper bound + 1.
3. Public filter (a project decision, not evidence): exclude leading-underscore
   modules and names unless they are re-exported. Honour `__all__` where the stub declares it.
4. Cross-check (optional, for the regress stage): objects.inv 3.14 (plus 3.12 or 3.11 for
   removed modules), and `sys.stdlib_module_names` from a 3.14 build.

## Open points (not decision-bearing)
- VERSIONS lower bounds are set to `3.0` and are not real introduction releases. Only
  the upper bound is meaningful for this plan.
- Guards are only kept for versions inside the supported window. Gates below 3.10 have
  been removed, which does not matter for a 3.14-plus-removed scope.
- How complete stubs are for names missing at runtime depends on the stubtest allowlists.
  Their size for 3.14 is UNKNOWN. **Settling check:** count the entries in
  `stdlib/@tests/stubtest_allowlists/*.txt` at the pinned commit.

Sources:
- https://raw.githubusercontent.com/python/typeshed/main/stdlib/VERSIONS
- https://github.com/python/typeshed/blob/main/README.md
- https://github.com/python/typeshed/blob/main/CONTRIBUTING.md
- https://github.com/python/typeshed/blob/main/tests/README.md
- https://raw.githubusercontent.com/python/typeshed/main/.github/workflows/stubtest_stdlib.yml
- https://raw.githubusercontent.com/python/typeshed/main/stdlib/shutil.pyi
- https://raw.githubusercontent.com/python/typeshed/main/stdlib/msvcrt.pyi
- https://raw.githubusercontent.com/python/typeshed/main/stdlib/cgi.pyi
- https://raw.githubusercontent.com/python/typeshed/main/stdlib/imp.pyi
- https://raw.githubusercontent.com/python/typeshed/main/stdlib/tkinter/tix.pyi
- https://docs.python.org/3/library/sys.html
- https://docs.python.org/3.14/library/functions.html
- https://docs.python.org/3/library/inspect.html
- https://docs.python.org/3.14/objects.inv
- https://docs.python.org/3.12/library/cgi.html
- https://www.sphinx-doc.org/en/master/usage/extensions/intersphinx.html
