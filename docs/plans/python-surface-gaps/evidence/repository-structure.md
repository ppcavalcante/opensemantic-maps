# Repository structure: how the Python surface is built (Gate 2 grounding)

Source: an `sf-repo-view` dispatch on 2026-09-27. The tier is **Manual**. SMTC's structural core failed (`smtc map` and `context from-files` returned `analysis_failed: parse error: workspace source parse is incomplete`; the diagnosis is with `sf-smtc-doctor`). Every claim below comes from SMTC `file read`/`file grep`, with file:line anchors. The report marks some line numbers as "about".

## 1. Producing `coverage/python-api-surface.txt`

- **Version.** One version is built for live modules: `CURRENT = (3, 14)` (`build/surface_python.py:45`), with each platform built as `build_items(live, p, CURRENT)` (`:173`). `resolve.build` sets `o.platform` and `o.python_version` (`tools/oracle/python/resolve.py:157-158`). Live modules come from typeshed `stdlib/VERSIONS` via `read_versions()` (`resolve.py:214`): a module is live when its governing range includes 3.14 (`surface_python.py:162-163`; longest-prefix rule `stub_modules`, `:61-83`). So names that `sys.version_info` guards out of a *live* module before 3.14 never reach the surface.
- **Platforms.** `PLATFORMS = ("linux", "win32", "darwin")` (`resolve.py:31`). The builder loops over them (`surface_python.py:171`, `:189`). `merge()` (`:97-118`) handles a repeated id as follows: platforms and aliases are unioned, bases are appended in declaration order, returns and type are unioned, and a callable kind wins a kind conflict (`CALLABLE_KINDS`, `:47`, `:108`).
- **Removed modules.** A module is removed when its `VERSIONS` upper bound is below `CURRENT`. Removed modules are grouped by their last version (`:164-167`) and built at it on every platform (`:191`); a failing batch is rebuilt module by module, with `not_loaded` counted (`:192-199`). Only their own items and the private classes those items reach are kept, and only when 3.14 has no such id (`:208-210`). `removed=` is the last version plus one minor (`:188`, `:212`).
- **Admitted names.**
  - Private modules are skipped (`_private`, `surface_python.py:57`). A private module gets a `# package` line only when it owns a reachable private class (`:180`, `:211`, `:220`).
  - `Resolver.items` (`resolve.py:359`) skips module-level names starting with `_`, dunders included (`:389`).
  - A name is kept if it is re-exported or defined in the module; `__all__` never narrows the list (`:392-395`).
  - The public id comes from `_public_id` and `_reexport`: the fewest-dots public re-exporter wins (`:257-265`). A public type alias of a private class takes the smallest alias id (about `:266-283`).
  - Members skip names starting with `_` (`:437`), and so does `site_id` (`:346`).
  - Q17's reachable private classes come from `_class_ids` (`:473-495`), which adds them transitively.
  - `aliases=` holds the other public spellings, plus the bare builtins name (`:402-405`, `:412-414`).
  - `bases=` lists public bases in declaration order, and a private base is replaced by its own public bases (`:446-456`).
- **Line format** (`surface_python.py:226-234`):
  - four header lines: the banner, `# source: typeshed bundled in mypy <ver>`, `# typeshed-sha256`, and `# split: module`;
  - one `# package <m> <m>` line per module;
  - the column line `# symbol\tkind\tsince\tdeprecated\tdetail`;
  - item rows, each `id  kind  since  deprecated  detail`, where `detail` is `;`-joined `platforms=`, `removed=`, `aliases=`, `bases=`, `returns=` and `type=` (`:136-141`).
- **Pins.** `check_pins` (`resolve.py:94`) checks `MYPY_VERSION = "2.3.1"` (`:24`), refuses a compiled mypy, and checks `TYPESHED_SHA256` (`:29`).

## 2. The oracle (`tools/oracle/python/oracle.py`)

- It always uses `VERSION = (3, 14)` (`:101`), via `resolve.build(sources, platform, VERSION)` (`:539`). It runs one platform per invocation (`:482`), and the three runs are merged with `sort -u`.
- It never reads the surface file. `Sites._emit` calls `self.r.site_id(fullname, receiver)` (`:296`), the same `Resolver` the builder uses. A `NotInSurface` becomes `#count <category>` (`:297-298`). `category()` (`:202-211`) returns `dunder`, then `private-name` (any `_` part), and otherwise `not-in-surface`. `removed-module` is assigned to an Any site when the file imports a module whose upper bound is below 3.14 (`:165-188`, `:559`).
- The surface-file comparison happens in `tools/recall.py:91-92`, where an oracle id that is not in the surface is an error (`:96-97`).
- The oracle never emits ids for removed modules. Their items are covered, but recall cannot score them.

## 3. Consumers of the surface

- `build/common.py`: `load_surface` (`:72-98`, 5-field TSV, `# package` lines before items), `Sym.detail` kept as an opaque string (`:8-24`), `surface_header` (`:100-114`) and `excluded_by` (`:152-168`: an exact match always covers; a glob covers only when `since <= as_of`).
- `build/validate.py`: an entry must be `in surface` (`:44-45`), and each exclusion must match at least one symbol (`:63-75`).
- `build/coverage.py`: `dispositions` (`:21-31`) applies no filter on removed or platforms.
- `build/lang/python.py`: `_fields` (`:58-61`); `Index` reads `bases`, `returns` and `type` (`:88-96`, `:141`, `:164`); `aliases` are read in `spelled` (`:114`) and `by_name` (`:551`).
- **No non-test consumer reads `removed=` or `platforms=`** (text-level grep). Only `test_surface.py:100-103` and `test_resolve.py:389` read them.

## 4. Tests and the Makefile

- **`tests/tools/test_surface.py`:**
  - T9 builds three times.
  - `test_complete` checks at least 17,000 items, some aliases, `winreg.OpenKey` `platforms=win32`, and `telnetlib.Telnet` `removed=3.13` (`:88-103`).
  - It also checks the reachable private classes (`:114`) and the kind preference (`:133`).
  - T11 pins.
  - `fresh()` hard-codes `(3, 14)`.
  - T10 shared resolver.
- **`tests/tools/test_resolve.py`:** T11, T13 (asserts `("win32", (3, 14))`, `:111`), T14 site ids, T15 and T46.
- **`tests/tools/test_oracle.py`:** T15 (dunder, private-name and not-in-surface), T16, T17 (`removed-module`) and T18.
- **Makefile `surface-python`** (`:79-85`): runs `build/surface_python.py --previous $(PY_SURFACE) > $(PY_SURFACE).new` and moves it into place on success.

## Hard-coded decisions

1. **Version:** `CURRENT` (`surface_python.py:45`) and `VERSION` (`oracle.py:101`) are separate constants. `(3, 14)` also appears in `test_surface.py fresh()`, `test_resolve.py:94-95,111` and `test_oracle.py:334`. The `removed=` rule is at `surface_python.py:188`, and the pins are at `resolve.py:24,29`.
2. **Platform:** `PLATFORMS` (`resolve.py:31`, copied in `docs/plans/python-map/evidence/entry-ids.py:20`), the merge policy (`surface_python.py:47,108`), and the oracle's `--platform` choices (`oracle.py:482`).
3. **Privacy:** `_private` is defined twice (`surface_python.py:57`, `resolve.py:205`). `_` names are dropped at `resolve.py:389`, `:437` and `:346`. The Q17 walk is at `:473-495`, and `oracle.category` at `oracle.py:202-211`. `lang/python._public` (`:64-66`) treats dunders as public, unlike the resolver.
4. **Aliases:** the module spellings and the bare builtins name (`resolve.py:402-405`), the fewest-dots re-exporter (`:257-265`), the private-class alias `min(ids)` (about `:266-283`), and the rule that `__all__` never narrows (`:392-395`).

## Facts checked by the main agent (2026-09-27)

- The pinned mypy's `PYTHON3_VERSION_MIN` is `(3, 10)` (`.venv-oracle`, `mypy.defaults`).
- Typeshed `VERSIONS` lists four modules that start in 3.15: `_remote_debugging`, `math.integer`, `profiling` and `xml.utils`.
