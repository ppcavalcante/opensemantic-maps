# Probe 5: WRITE-role shapes and the engine's per-rule timeout (Gate 3 amendment, 2026-09-24)

These are the measurements behind C69–C73. Everything ran on the pinned engine, `../opengrep/bin/opengrep` (Opengrep 1.30.0), on this host with 10 CPUs.

## 1. What a plain name or member pattern matches (C69, C70)

The files are `probe-5/app.py` and `probe-5/rules.yaml`. The command is `opengrep scan --config rules.yaml --json app.py`. It reported 0 errors.

| Rule | Pattern | Lines matched | Meaning |
|---|---|---|---|
| var-ref | `shutil.rmtree` | 6, 8, 10, 12 | `shutil.rmtree(p)`; `rt(p)` after `from shutil import rmtree as rt`; `g = shutil.rmtree`; the assignment target in `shutil.rmtree = v` |
| var-write | `shutil.rmtree = $V` | 12 | the assignment only |
| attr-read | `$X.stdin` inside `$X = subprocess.Popen(...) ...` | 15, 18 | `p.stdin.write(x)`; the assignment target in `p.stdin = y` |
| attr-write | `$X.stdin = $V`, in the same context | 18 | the assignment only |

The decoy `shutil.rmtree_x` (line 20) is not matched.

So a bare name pattern `M.N` matches the name in a call, including through a from-import alias, in a reference and as an assignment target. A bare member pattern `$X.m` matches a read and an assignment target. Each `= $V` shape matches a strict subset of its bare shape.

## 2. The per-rule timeout: chunking against `--timeout 0` (C72)

The inputs are slice 8's rule set, `evidence/remeasure-probes/rules-*.yaml`: 445 rules, in which 16 entries were split into pieces of at most 60 alternatives. The same set was also merged back into one rule per (entry, mode, branch), giving 344 rules with the same union of alternatives.

| Scan (corpus/borg/src) | Wall time | Points (rule key, path, line, col) | Engine errors |
|---|---:|---:|---:|
| chunked, default `--timeout 5` | 50.18 s | 2,230 | 0 |
| unchunked, `--timeout 0` | 51.27 s | 2,230 (identical set) | 0 |

The worst single rule is `builtins.str.format`, with 2,518 alternatives: 375 constructors in assignment, `with` and chained form, 1,649 typed holders and class-object spellings, and the rest. On `helpers/parseformat.py`:
- the default `--timeout 5` gives `Timeout when running … on …/parseformat.py` and 0 points, in 7.26 s;
- `--timeout 0` gives 5 points and 0 errors, in 13.68 s;
- its 42 chunks give 5 points in 9.42 s.

Alone on all of borg, it takes 64.04 s whole and 23.14 s chunked, with the same 27 points. In a full rule set the engine runs rules in parallel, so the whole-rule cost disappears: 51.27 s against 50.18 s.

**Rejected: collapsing alternatives with `metavariable-pattern`.** One `$S.format(...)` alternative with a `metavariable-pattern` over the 1,649 holder names ran in 8.16 s, but gave 29 points instead of 27. The two extra points were `textwrap.dedent("""…""").format(…)`. A metavariable-pattern matches anywhere inside the bound expression, so `$S.format(...)` would also fire on `foo(os.sep).format(...)`. Collapsing only the constructors (`$X = $C(...)` plus `metavariable-pattern` on `$C`) timed out on 3 borg files.

## 3. Two-way import (C73)

This is restated from `feasibility-2.md` § Limitations. In borg `archiver/tar_cmds.py` 10–13, `zstd` is bound by `from compression import zstd` on 3.14+ and by `from backports import zstd` otherwise. The engine binds the name to its last import. Red-team probe: `backports.zstd.ZstdFile(...)` matches, and `compression.zstd.ZstdFile(...)` does not. This cost 6 borg rows, and neither import order is safe.
