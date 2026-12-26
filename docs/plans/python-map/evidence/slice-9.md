# Slice 9: the shared layer is language-aware, and Go output is byte-identical

Branch `python-map`, base `8e395d5`. One implementation subagent built it under sf-tdd. Code review ran 2 rounds: round 1 said FIX FIRST (evidence plus 2 MINOR), round 2 said SHIP.

## Diff summary

- `build/common.py` (+95/−19):
  - `NAME_KINDS`;
  - `Sym.owner`/`member`;
  - `load_surface` honours `# split: module`, taking the longest declared module prefix. An id with no module raises. A `# package` line after any item raises;
  - `split_api(api, packages=None)`;
  - `surface_header`;
  - `vkey` accepts `mypy<x.y.z>`, and mixed formats raise;
  - `excluded_by(..., packages=None)`;
  - `glob_covers`;
  - `pkg_of_pattern` moved here from `fmt_map.py`, with the Python glob rule (`os*` and `*` are refused);
  - `name_groups` uses `NAME_KINDS[lang]`.
- `schema/map.schema.json` (+83/−15): `lang` is `go|python`. The Go api/as_of/kinds constraints moved unchanged into `else`, and `then` holds the Python ones (C45).
- `build/validate.py` (+14/−5): the `entries[i]: via <v> not valid for <lang>` check against `lg.VIA_ENUM`. The stale-exclusion check uses `glob_covers`, and a glob error is reported.
- `build/fmt_map.py` (+4/−11) and `build/coverage.py` (+3/−2): `packages` comes from `surface_header`, and is `None` for Go.
- `build/generate.py` (+18/−37): `lg.EXT` and `lg.BASE_SURFACE`. Fixture generation runs in two passes: pack, then synthesize and annotate against each file's final imports. `role_apis` is a dict `{api: via}`. The by-name code and `_typed_as_other` moved to `lang/go.py`.
- `build/lang/go.py` (+44/−2): `EXT`, `BASE_SURFACE`, `VIA_ENUM`, `by_name`, `name_hits`, and `synth(..., file_imports=None)`. The `{lit} & role_apis` intersection uses `.keys()`.
- New tests: `tests/tools/test_common.py` (T2, T3), `test_fmt_map.py` (T4) and `test_validate.py` (T5). `lang.python` doesn't exist until slice 10, so T5 registers a `types.ModuleType("lang.python")` stand-in with `VIA_ENUM=("typed","ctor","import")` through `mock.patch.dict(sys.modules)`.

## Witness (main agent)

Before the first edit, `make regress` was saved to `scan-results/regress-before/` (at HEAD `8e395d5`). The saved set is:
- `regress.txt`;
- `regress.err` (holds the overlay and compose summary lines, `exit=0`);
- `<corpus>.source-sink.txt` and `<corpus>.source-sink-calls.txt` for caddy, filebrowser, gotify, memos and shiori, from `tools/compose.py`.

```
make check          -> Ran 123 tests / OK (skipped=84: oracle tests need .venv-oracle); --- passed=57 failed=0 no-fixture=0 ---; every coverage file matches maps/
make generate; git status --short rules 'tests/go*'   -> (empty)
diff -r regress-before regress-after (regress.txt, regress.err, 5 x source-sink)      -> identical
source-sink-calls: caddy and memos differ by one caller label each on the first run  -> see below
```

Repeated after the review fixes (`scan-results/regress-after2/`): `regress.txt`, `regress.err` and all five `source-sink` lists are identical (`DIFF EMPTY`). All five `source-sink-calls` baselines are reproduced byte-for-byte at the same seeds.

**The `source-sink-calls` difference is not from this slice.** Where two caller chains tie, `tools/compose.py source-sink-calls` picks one according to Python's string-hash seed, even on identical inputs. On the post-change inputs, seeds 1–6 gave both labels for caddy (`changeConfig` 2 of 6, `caddy.go:280` 4 of 6) and both for memos (`serveMediaStream` 4 of 6, `serveStaticFile` 2 of 6). Every baseline file is reproduced **byte-for-byte** from the post-change `poi.jsonl` and `oracle.tsv` under some `PYTHONHASHSEED`: caddy 5, filebrowser 0, gotify 0, memos 5, shiori 0. Slice 9 touched neither `compose.py` nor the Go oracle.

## tdd lines

- T1: no red observed. It is a regression guard: `make check` was green before any edit (57/57), and is green after.
- T2: red was `ValueError: substring not found` (the Go `split_api` on `os.path.join`), plus a missing `path:7 no declared module` error. Green: `test_common.py` OK.
- T3: red was `ValueError: bad version 'mypy2.3.1'`; `module 'common' has no attribute 'glob_covers'`; `excluded_by() takes 2 positional arguments`. Green: OK.
- T4: red was a `fmt_map.py --check` traceback (`split_api` on a Python id). Green: `test_fmt_map.py` OK.
- T5: red was `Lists differ` (the schema rejected the Python api), then `lang.go has no attribute VIA_ENUM`. Green: the Python map gives `[]`; the `var` map gives `entries[0]: via var not valid for python`; `maps/go.yaml` and all 10 go-ext maps give `[]`.
- Review fix 1: red was `ValueError not raised` (late `# package`). Green: OK.
- Review fix 2: with `then` deleted, red was `Lists differ: [] != ['exclusions/0/as_of']`; with `else` deleted, the Go analogue. Green, with the schema restored and checked by `cmp`: OK.

## Review (code-review, 2 rounds): SHIP

Round 1 said FIX FIRST.
- **MAJOR:** no `tdd` red lines reached the reviewer, because the main agent had not forwarded them. This was closed with the lines above. The reviewer also removed each behaviour in memory and saw T2–T5 fail.
- **MINOR:** T5's schema half was vacuous. Fixed with two negatives.
- **MINOR:** a `# package` line after items was accepted silently. Fixed; it now raises.

The four declared deviations were judged as follows:
1. The `vkey` message names the bad value: ACCEPT.
2. The glob-error wording in validate: ACCEPT.
3. Pass 2 runs in item order, with the same `n` and the same per-file order: ACCEPT.
4. The TDD evidence lives here: closed.

Round 2 said SHIP with no findings. All 10 Go ext surfaces and the stdlib Go surface load unchanged. `coverage/python-api-surface.txt` loads all 22,396 items: its 673 `# package` lines are all in the leading block.

## Limits

- **`compose.py source-sink-calls` depends on the hash seed** when caller chains tie. The slice 11 and 12 T1-regress witnesses need the same seed-reproduction step, or `compose.py` needs a deterministic tie-break. That is a Go-visible tool change and outside every slice's exact files so far.
- One new Go behaviour is intended: an exclusion whose `since` and `as_of` use different version formats (`go1.x` against `v…`) now raises. No current map does this; `make check` passes.
- A `# split: module` header placed after items is not checked (a review note outside scope). No surface does this.
- A module-less glob that matches nothing (`zz*`) is reported as "matches no surface symbol" rather than as the glob error. It is still an error.
