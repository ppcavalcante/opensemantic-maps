# Slice 13: classified OS, process and files

Branch `python-map`, base `26f2d6c`.

**Size check (C50).** On the committed surface, the slice's 31 modules hold 2,458 items. That is under C50's 3,500 limit, so the slice was not split. 1,979 of those ids were unreviewed. The rest were already decided in `entry-set-1.yaml` (C67).

**Method.**
- Three classifier subagents ran in parallel, one per module group.
- Each read `schema/roles.yaml`, D18/D22 and `maps/go.yaml` (the precedent, cited per decision), C64/C67, and the typeshed stub, and wrote a fragment.
- The main agent checked all three fragments mechanically: every id exactly once, no duplicates across groups, every label a valid roles.yaml role/facet, no `via`, no globs.
- An engineering subagent merged them unchanged and applied the `via` fix carried from slice 12.

| group | modules | ids | entries | exclusions |
|---|---|---:|---:|---:|
| A | os, posixpath, ntpath, genericpath, shutil, pathlib, tempfile, glob, fnmatch, filecmp, fileinput, linecache, io | 721 | 145 | 576 |
| B | builtins, sys, subprocess, pipes, pty, atexit, posix, nt | 526 | 31 | 495 |
| C | errno, signal, fcntl, select, stat, mmap, selectors, resource, pwd, grp | 732 | 12 | 720 |

## Diff summary

- **`maps/python.yaml`:** 247 → 435 entries (472 labels) and 850 → 2,641 exclusions. The fragments are merged unchanged, with every note and reason kept.
- **`via` fix (carried from slice 12):** `import` is removed from `subprocess.Popen.stdin/stdout/stderr`, `subprocess.CompletedProcess.stdout/stderr` and `asyncio.subprocess.Process.stdout/stderr`, each keeping `[ctor, typed]`. The map's header comment records it. `asyncio.subprocess.Process.stdin` is not mapped yet; when asyncio is classified it must not get `import`.
- **`tests/python/poi-source.py`** (a C54-allowed hand fixture): `io.FileIO.read` and `io.IOBase.read` are added to the `ruleid:` lines where they now fire. This is an annotation update, not a code change.
- **Generated:** `rules/python/` (472 rules: sink 239, source 121, config 33, propagator 32, sanitizer 28, crypto 12, entrypoint 6, guard 1), `tests/python/generated/`, and `coverage/python-coverage.json` (22,396 items: 435 mapped, 2,641 excluded, 19,320 unreviewed).

## Witness (main agent)

```
unreviewed ids in slice 13's modules      -> 0
make check                                 -> exit 0; Ran 174 tests / OK (skipped=90); passed=70 failed=0
make oracle-test                           -> exit 0; Ran 146 tests / OK (skipped=4)
make regress                               -> exit 0
  pip   1368 findings, 0 errors; TOTAL oracle sites 1339, found 1236 -> recall 92.3%; points 1388, over-match 123 -> precision 91.1%; counted any=740 … refused-path=0
  borg  1520 findings, 0 errors; TOTAL oracle sites 1358, found 1273 -> recall 93.7%; points 1526, over-match 224 -> precision 85.3%; counted any=2743 … refused-path=0
scan wall time (SCAN_FILES=… /usr/bin/time -p tools/scan.sh corpus/<c> rules/python)
  pip   50.25 s  (slice 12: 40.69 s)   2.8% of SCAN_SECONDS 1800
  borg  70.66 s  (slice 12: 56.72 s)   3.9% of SCAN_SECONDS 1800
```

Compared with slice 12, recall moved by −0.5 points on pip and −0.3 on borg, and precision by −2.3 and −2.7. The oracle denominators did not change, because pip and borg use only ids that `entry-set-1.yaml` had already decided. New entries can therefore only add over-match, and the `via` fix can only remove points.
- **Recall.** The `via` fix cost 6 true pip sites (`subprocess.Popen.stdout` 0/4 and `.stdin` 0/2) and a few on borg. In those files `Popen(...)` is assigned inside a `try:` block, where the `ctor` shape cannot reach the later use. The fix also removed all 13 `sys.std*` mislabels; a recount finds 0 on both corpora.
- **Precision.** New entries add 35 over-match points on pip and 59 on borg. Nearly all of them come from four `io` base-class entries: `io.IOBase.read`/`write`, `io.FileIO.read` and `io.RawIOBase.write` (see finding 1).

## C54

- Recall is at least 90% on both corpora, so there is no recall shortfall.
- Two `via: import` entries have 10 or more points and precision below 90%:
  - `io.BufferedIOBase.read`: pip 4 found / 8 extra (33.3%), borg 13 / 35 (27.1%);
  - `logging.Logger.info`: borg 16 / 10 (61.5%).

  These are the two entries slice 10 recorded. C67 gives the seed list's `via` precedence, because C59's T8 guard cases need their `import` branch. They are **carried by name to slice 21** in `00-status.md`.

## New source-sink hits read by hand

`compose source-sink` was run on the full `poi.jsonl`, and again on a copy that holds only the points of entries mapped before this slice. The difference is:
- **pip: 1 new function**, `operations/install/wheel.py:268 get_console_script_specs`, via `pathlib.Path.copy` at line 274, labelled sink file-read and file-write. The code at that line is `console = console.copy()` on a `dict[str, str]`. **The label is wrong** (finding 2).
- **pip:** no new-entry line inside any function that was already listed (19 functions against 18 without the new entries).
- **borg:** 34 functions, none new. Slice 12 listed 39; the 5 that dropped out were intersections invented by the `sys.std*` mislabels.

## Findings carried forward

Both findings are C44 precision problems. Each classification slice that maps more member entries makes them worse.

1. **Base-class over-reach.** The `ctor` and `typed` shapes for a member `T.m` use the constructors and annotations of every public subclass of `T`, even a subclass that overrides `m`. So `io.IOBase.read` fires on every `open(p).read()`, which the oracle files under `io.TextIOBase.read` (C63(1): the nearest declaring class). The meaning is right (a file read on the same line), so source∩sink is unaffected. The id is wrong, and it counts as over-match: 35 points on pip and 59 on borg in this slice.
   - Fix candidate: build the subclass receiver set only from subclasses whose MRO resolves `m` to `T` (the same rule the oracle uses).
2. **Method-constructor branches are name-only.** C44 writes a method constructor as `$R.<m>(...)` for ANY `$R`, guarded only by an import of its module. `pathlib.Path.copy` returns `Path`, so `$X = $R.copy(...)` counts as building a Path. In a file that imports pathlib, `console = console.copy()` on a dict then matches `$X.copy(...)` on its own right-hand side, which invents a source∩sink function in pip.
   - This belongs to the same family as the `sys.std*` import mislabels.
   - Fix candidate: a method-constructor branch requires its receiver `$R` to be reached by a `ctor`/`typed` shape of the method's own class, or is dropped for generic names. A method-constructor assignment should also not match its own right-hand side.

Both change C44, which is a Gate 3 decision. The main agent recommends a Gate 3 amendment before slice 14, so that the next classification slices do not multiply these points.

## Judgement calls to confirm

Engineering and the classifiers flagged these decisions. They were kept as classified.
- `fcntl.ioctl` is sink/reflection. The only Go route to ioctl is the raw `syscall.Syscall`, which go.yaml maps (L1178).
- `sys.set_int_max_str_digits` is config/header, as an input-size limit against CVE-2020-10735. It fits only the facet's "server limits" wording.
- `genericpath.commonprefix` is sanitizer/path-normalize, with the note "character-wise, WRONG for containment" (D18.2, the `filepath.HasPrefix` precedent).
- `tempfile.mktemp` is sink/file-write, although it only returns a name, because the later create races.
- `sys.pycache_prefix` and `builtins.breakpoint` / `sys.breakpointhook` are sink/code-eval.
- `mmap.mmap.move` and `.resize` are sink/file-write.

## Limits

- Scan time grows with the rules: 472 rules take 50 s on pip and 71 s on borg. If a full map holds several thousand rules and cost stays roughly linear in the rule count, a scan would take about 10 minutes per corpus, still under `SCAN_SECONDS`. Each slice records it.
- Popen objects assigned inside `try:` are not reached by `ctor` (6 pip sites).
- `compose.py source-sink-calls` still depends on the hash seed. It was not used here.
