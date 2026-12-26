# Gate 3 grounding (2026-09-28)

Five read-only dispatches: `sf-repo-view` ×3, `sf-impact`, `sf-codebase-intel`. All are **Manual tier**. SMTC's structural core (`map`, `context from-files`, `callers`, `review impact`) fails in this repository, and `blast-radius` timed out. The evidence is SMTC `file read`/`file grep` with line anchors. Caller lists are as complete as text search allows, not proven from a call graph.

## `build/surface_python.py` (246 lines)

- **Declarations:** `CURRENT = (3, 14)` L45, `SINCE` L46, `CALLABLE_KINDS` L47, `log` L50, `read_versions` L54, `_private` L57, `stub_modules` L61, `build_items(mods, platform, version)` L86 (returns items, missing, not_items and reach), `merge(acc, items, platform, removed=None)` L97, `read_previous(path)` L121, `detail(it)` L136, `owning_module` L144, `main(argv=None)` L149.
- **CLI:**
  - The only argument is `--previous PATH` (default `""`).
  - Exit codes:
    - 2: `PinError`.
    - 1: a `CompileError` in a 3.14 build; no items; orphan ids.
    - 0: success.
  - stdout is written once, only on success: the header, `# package` lines, the column line, and the rows.
  - stderr goes through `log` (`surface_python: …`).
- **`merge`:**
  - A new id takes the build's fields, with `platforms={p}` and `removed=`.
  - An existing id:
    - kind: "callable wins" (L108), and the conflict counter still increments;
    - platforms: union;
    - aliases, returns and type: sorted union;
    - bases: appended in declaration order;
    - deprecated: OR;
    - `removed`: never touched after the first insertion.
- **The removed-module pass (L188–212):** modules are grouped by their last version and built on every platform. A failing batch is retried module by module. `removed=` is the last version plus one minor.

## `tools/oracle/python/resolve.py` (576 lines)

- **`Item`** is a frozen dataclass (L48–60) with the fields `id`, `kind`, `platforms`, `removed`, `returns`, `aliases`, `bases`, `deprecated` and `type`. It has **no `added` field**.
- **`Resolver.__init__` (L254–290):**
  - **`_reexport` pass 1** (L258–266) orders modules by (dots, name), skips private modules, and skips names that start with `_` or are not `module_public`. It records private fullname → `m.name` with `setdefault`, so the first spelling wins.
  - **Pass 2** handles type aliases of private classes (L271–285): `setdefault(class, min(ids))`.
- **`items(public)` (L359–415), module-level admission:**
  - **Skipped:** names starting with `_` (L389); `MypyFile`; `_TYPING_MACHINERY` (TypeVar, ParamSpec, TypeVarTuple); in `builtins`, names that `builtins.pyi` does not bind.
  - **Kept:** a name that is `module_public` or defined in place (L394).
  - **Id:** `_public_id(node.fullname)`, or else counted as `unresolved <Node>` (L399–402).
  - **Aliases:** every other `m.name` spelling (L403–405), attached only to ids in `found` (L412–414). Members never get aliases.
  - **Scope:** reachable private classes are drained from `_queue` (L408–411). `items()` resets `not_items`, `reachable` and `_queue` on every call (L384–385), a hazard for callers that read those counters.
- **`_public_id(fullname)` (L325–327)** maps through `_alias_class`, then returns the fullname if no part is private, else `_reexport.get`.
- **`_class_id` (L329–331)** returns `_public_id`, else the fullname if it is reachable, else None. It triggers a full `items()` walk once (`_ensure_reach`, L292–298).
- **`site_id(fullname, receiver)` (L333–355)** returns `str`, None, or the `NotInSurface` sentinel:
  - a member starting with `_`: `NotInSurface` (L346);
  - a module-level name: `_class_id` or `NotInSurface` (L342).
- **`_members` (L428–444):** exposers are the MRO classes that have a `_public_id` (L429). Member names starting with `_` are skipped (L437).
- **`_class_ids` (L473–495)** walks return types and declared types (Union, Tuple and Literal fallbacks, `Self`) and queues reachable private classes.
- **Divergence to test:** the exposers use `_public_id` while `site_id` uses `_class_id`. A member reached through a reachable private class could get different ids from the two paths.

## `build/lang/python.py` `Index` (L81–202)

- **Construction:** `Index(surface)` takes only a `{id: common.Sym}` dict; the map is never an input. It builds `fields`, plus `children` (from `bases=`), `returners` (from `returns=`) and `holders` (from `type=`) (L86–98).
- **Only production caller:** `generate.py:53`, as `Index(load_surface(<map's surface>))`.
- **`receivers(t, m)` (L175–183):** `t` plus the public subclasses whose MRO resolves `m` to `t`. A subclass is dropped when some class `x` before `t` on its MRO has an id `x.m` of any kind in the surface. This is the only place an override is skipped.
- **`ctors(t, m)` (L185–193):** `receivers ∪ {r : r in returners[s], s in receivers}`, filtered to ids in the surface of kind function, class or method.
- **`typed_holders(t, m)` (L195–202):** `{h : h in holders[s], s in receivers}`, filtered to public ids in the surface of kind variable, attribute or property.
- **Return values:** all three return sorted lists, cached per `(t, m)`, and none of them takes `via`.
- **Other surfaces:** `common.load_surface(<absolute path>)` works with no code change (`ROOT / "/abs"` gives the absolute path), so an `Index` can be built from `git show HEAD:coverage/python-api-surface.txt` written to a temp file.
- **Existing loop:** `test_lang_python.py:263-273` already loops over the map's member entries and calls `IDX.receivers`.

## Tests

- **`tests/tools/test_surface.py`:**
  - **T9 `Surface`** runs 3 full generator subprocesses in parallel.
    - `test_complete` checks `telnetlib.Telnet removed=3.13` and `# package telnetlib`.
    - `test_previous_since_carried_forward` expects the fixture id `gone.away` to be dropped with exit 0.
    - `test_kind_prefers_function_or_class_across_platforms` checks `ntpath.realpath` and `tempfile.TemporaryFile`.
    - `test_reachable_private_classes_are_items` asserts that the `os.environ` line ends with `;type=os._Environ`.
  - **T10 `SharedResolver`:** `fresh(platform)` builds at the literal `(3, 14)` on 3 platforms (about 25 s), and `test_every_site_id_is_an_item` checks that every `site_id` is an item or `NotInSurface`.
  - **T11 pins.**
- **`tests/tools/test_resolve.py`:**
  - T13 asserts `python_version == (3, 14)`.
  - T14 `SiteIds` asserts that no output line starts with `_`.
  - **T46 `BasesInDeclarationOrder`** runs one in-process `surface_python.main` and keeps every Resolver alive. Its filter `(v == (3, 14)) != removed` (L443) expects exactly one base order per class, with `unchecked == []`.
- **`tests/tools/test_oracle.py`:** T15 `Counted.test_private_name_is_counted` expects `os._exit` (fixture line 13) and `optparse.Option._long_opts` (line 12) to be `#count private-name`. T17 checks `telnetlib` as `removed-module`.
- **Timing and memory (estimates, not measured):**
  - The last recorded full `make oracle-test` took 243.9 s for 111 tests (slice 6 of python-map). The current baseline is unmeasured.
  - With 18 builds, `Surface.setUpClass` and T46 grow from about 55 s to about 150 s each.
  - T46 holding 18 Resolvers could peak near 4.5 GB.

## Impact (`sf-impact`, verdict WIDE)

These must change in the same commit:
1. `resolve.py`: the `Item.added` field, `_reexport` (kind filter and public-first precedence), `_public_id`, and the `items` admission filter. Names imported into a stub without `as` are not `module_public`, so admitting imported private names needs an explicit rule.
2. `surface_python.py` and the regenerated `coverage/python-api-surface.txt`. Otherwise `recall.py:91-98` exits 3 and `test_committed_surface_matches` fails.
3. `test_oracle.py:57` (`os._exit` becomes a call site).
4. `test_surface.py`: the `gone.away` fixture conflicts with a committed-id check if that check reads `--previous`.
5. `test_resolve.py` T46: its version filter and its memory use.
6. Regenerated `rules/python/`, `tests/python/generated/` and `coverage/python-coverage.json` (for `make drift`).
7. Docs: the `oracle.py` docstring (L39–41, L202–205), the Makefile comment (L76–78), and the `surface_python.py` docstring.

Other points:
- **The `_reexport` risk:** `setdefault` by (dots, name) means a `_`-named re-export in an earlier module could take over an existing public id (e.g. `sqlite3.connect`). Public spellings must take precedence.
- **Second-order:** admitted names' return and declared types are walked, so more private classes may become reachable (Q17).
- **Unaffected:** `build/common.py` consumers ignore `added=`. The Python map has 0 glob exclusions, so `excluded_by` cannot silently absorb new ids.
