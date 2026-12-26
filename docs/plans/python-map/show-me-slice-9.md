# Slice 9 done: the shared layer is language-aware, and Go output is byte-identical

## Delivered

The shared build layer now reads a map's `lang` (`go|python`) and the surface's `# split: module` / `# package` header, so slice 10 can add `lang.python` without touching Go. Three signatures gain an optional argument that is `None` for Go; every other Go call is unchanged:

```diff
 build/common.py        (+95/-19)
-  split_api(api)                    excluded_by(...)
+  split_api(api, packages=None)     excluded_by(..., packages=None)
+  NAME_KINDS, Sym.owner/member, surface_header, glob_covers
+  pkg_of_pattern (moved from fmt_map.py; Python glob rule refuses `os*` and `*`)
+  vkey accepts mypy<x.y.z>; mixed formats raise
+  load_surface: `# split: module` (longest module prefix); no module raises; late `# package` raises
 build/lang/go.py       (+44/-2)
-  synth(...)
+  synth(..., file_imports=None)
+  EXT, BASE_SURFACE, VIA_ENUM, by_name, name_hits   (by-name code and _typed_as_other moved from generate.py)
 build/generate.py      (+18/-37)   lg.EXT, lg.BASE_SURFACE; two-pass fixtures; role_apis is {api: via}
 schema/map.schema.json (+83/-15)   lang go|python; Go constraints unchanged in `else`, Python in `then` (C45)
 build/validate.py      (+14/-5)    `entries[i]: via <v> not valid for <lang>`; stale-exclusion check uses glob_covers
 build/fmt_map.py, build/coverage.py   packages from surface_header (None for Go)
+tests/tools/test_common.py (T2, T3), test_fmt_map.py (T4), test_validate.py (T5)
```

## Proof

| Promise | Witness | Observed |
|---|---|---|
| Go build unchanged (T1) | `make check` | `Ran 123 tests / OK (skipped=84: oracle tests need .venv-oracle)`; `passed=57 failed=0 no-fixture=0`; `make generate` leaves `rules` and `tests/go*` clean |
| New behaviour tested (T2-T5) | red before, green after | T2 `ValueError: substring not found`; T3 `ValueError: bad version 'mypy2.3.1'`; T4 `fmt_map.py --check` traceback; T5 `Lists differ` -> all `OK` |
| Go regress byte-identical (T1-regress) | `diff -r` of `regress-before` vs `regress-after2` | `regress.txt`, `regress.err` and all 5 `source-sink` lists: `DIFF EMPTY` |
| `source-sink-calls` | reproduce each baseline under `PYTHONHASHSEED` | caddy and memos differed by one tied caller label; all 5 baselines reproduced byte-for-byte (caddy 5, filebrowser 0, gotify 0, memos 5, shiori 0) |

The `source-sink-calls` difference comes from `tools/compose.py`, not this slice: it breaks ties between caller chains by string-hash order. Slice 9 touched neither `compose.py` nor the Go oracle. Code review: round 1 FIX FIRST (tdd lines not forwarded; T5 schema half vacuous; late `# package` accepted), round 2 SHIP with no findings.

## Limits

- `compose.py source-sink-calls` depends on the hash seed. The slice 11 and 12 T1-regress witnesses need the same seed-reproduction step, or `compose.py` needs a deterministic tie-break (a Go-visible tool change outside every slice's files so far).
- One intended new Go behaviour: an exclusion whose `since` and `as_of` mix version formats (`go1.x` vs `v...`) now raises. No current map does this.
- A `# split: module` header after items is not checked; a module-less glob matching nothing (`zz*`) reports "matches no surface symbol" instead of the glob error (still an error).

## Next

Not Slice 10 yet. First, the Gate 3 amendment carried from slice 8 (red-team findings 1, 2, 5) is reopened, QA'd and brought to you:

```text
variable/alias            forms {ref, call} (+write in WRITE roles); matching emits M.N (+M.N = $V)
WRITE-role attr/property  score {write, ref}, both shapes
builtins-owned members    no `import` branch
```

Slice 10 (Python rules generate and self-test from a seed map; `GO_MAPS`/`PY_MAPS`) follows once it is approved, and also handles last-import binding and rule chunking.

## Recommendation

Continue to the Gate 3 amendment. Go byte-identity holds, the one diff is explained by a pre-existing tie-break, and slice 10 cannot write correct WRITE-role rules without the amendment.

Slice 9 is complete, recorded by router complete-slice; committed and pushed on `python-map` as `861854e` (code, tests, evidence) and `b361d1e` (proof line). Gates 1-4 are approved; slices 1-9 are done and 10-21 are open.

Sources: evidence/slice-9.md (diff summary, witness, tdd lines, review, limits); 00-status.md (slice 9 proof line; note "Slice 8 said GO"); 04-slices.md (Slice 9 and 10 rows, `### Slice 10 interfaces`).

Continue to the Gate 3 amendment (WRITE-role shapes, needed before Slice 10), or what should change?
