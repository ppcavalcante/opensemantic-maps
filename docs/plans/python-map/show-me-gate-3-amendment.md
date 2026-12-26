## What problem do we have?
Slice 8 measured GO (pip 92.7%, borg 93.6%), but its red-team review found that the approved Gate 3 shapes miss real sites (feasibility-2.md § Limitations, § Red-team review):
- A WRITE-role variable is matched only as an assignment (`M.N = $V`), so the map would never report `shutil.rmtree(p)`.
- A WRITE-role attribute whose effect is a read (`wfile`, `Popen.stdin`) is matched only as a write, so `p.stdin.write(x)` scores 0 rows.
- The `import builtins` guard is inert, because almost no code writes that import.
- The engine's default 5 s per-rule timeout silently dropped 5 borg points of `builtins.str.format` (`helpers/parseformat.py`).
- A two-way import (`compression.zstd` or `backports.zstd`) binds to its last import, which costs 6 borg rows.

This is the plan correcting its own design after GO. The ≥ 90% bar and the entry-set-1.yaml decisions do not change.

## How will we solve it?
Five new rows, C69–C73: C69 and C70 amend C33, C71 amends C44, C72 changes the scan, and C73 records a limit. Slices 1–9 stay valid.
```diff
# build/lang/python.py: matching
- variable, alias:  M.N ; in a WRITE role M.N = $V
+ variable, alias:  M.N in every role               # C69: call, reference, assignment target
- attribute, property (WRITE role):  $X.m = $V
+ attribute, property (WRITE role):  bare $X.m, no not_assigned   # C70: read and write
+ owner's module is builtins:  no import branch, no builtins method constructor in ctor  # C71
+ exactly one rule body per (entry, label), however many alternatives  # C72
# by_name / name_hits
+ variable, alias: no form test in any role; WRITE-role attribute/property: none   # C69, C70
+ a member owned by builtins has no `member` tuple                                    # C71
# synth
+ variable/alias: call + reference positive per spelling, + assignment in a WRITE role
+ WRITE-role attribute/property: read + assignment-target positive per receiver shape
# tools/recall.py: forms_for
- variable, alias, attribute, property -> {ref}, or {write} in a WRITE role
+ variable, alias -> {ref, call}, + write in a WRITE role                # C69
+ attribute, property -> {ref}, or {ref, write} in a WRITE role          # C70
# tools/scan.sh (SCAN_FILES mode only; Go scans keep today's flags)
+ --timeout 0; a runaway rule is bounded by limit.py's SCAN_SECONDS      # C72
```
C73 is recorded as an engine limit: no shape is added, and the 6 borg rows of `compression.zstd.ZstdFile` stay as misses in recall. The new hand fixtures `tests/python/shapes/variable.py` and `attribute.py` use `# EXPECT MATCH`/`# EXPECT NO-MATCH` and no `# ruleid:`, so I5 holds.

**What changes for the user:** in a WRITE role every read becomes a point, so `name in sys.modules` becomes a sink point. The slice 11 source-sink read-out reads these. The same bare shape is the only way to catch the real writes `sys.path.insert(...)` and `sys.modules[n] = m`, which the oracle scores as `ref`.

Also: cosmetic fixes to the inventory rows C47, C60, C61 and C62. Their meaning does not change.

## How will we confirm it is solved?
| Behavior | Test | What it guards |
|---|---|---|
| `shutil.rmtree(p)`, `rt(p)`, `g = shutil.rmtree`, `shutil.rmtree = v` MATCH; `shutil.rmtree_x` does not | T40 | core, boundary (C69) |
| `p.stdin.write(x)` and `p.stdin = y` MATCH; WRITE-role rule text has no `= $V` or `not_assigned` | T41 | core (C70) |
| `builtins.str.format`: no `import builtins`, no `member` tuple, still matches; one rule body | T42 | core, performance (C71, C72) |
| Python scan passes `--timeout 0`; Go scan makes today's two calls with no `--timeout` | T43 | performance, Go unchanged (C72) |
| `SCAN_SECONDS=1` prints `error: pip: scan failed`, no TOTAL, no `scan-results/pip.json` | T22 (extended) | security, error (TM5) |
| WRITE-role variable scores `ref`, `call`, `write`; non-WRITE variable does not score `write` | T25 (extended) | core (C69, C70) |

These are planned checks, not passing proof. Measured so far (probe-5.md): bare `M.N` and `$X.m` match a call, a reference or read, and an assignment target. On borg, chunked scanning took 50.18 s and unchunked `--timeout 0` took 51.27 s, with the identical 2,230 points and 0 errors.

Security: threat-model-3b is MODELED with 0 new threats. C72 falls under TM5 (timeout plus session kill, old JSON deleted first) and the accepted C42. C69–C71 and C73 have no security surface.
Performance and DRY: `matching` emits one rule per (entry, label), with no chunking. Collapsing alternatives with `metavariable-pattern` was rejected because it over-matches (29 points instead of 27). The rules and the fixture annotations come from the same `Index` relation, and `name_hits` applies the same form test as the rule.

Recommendation: Approve. The amendment closes the three shape gaps slice 8 found, stops the per-rule timeout from dropping points (`--timeout 0`, bounded by `SCAN_SECONDS`), and leaves the bar, entry-set-1.yaml and the Go path unchanged. Gate QA is READY (round 2), and red-team-3c's 1 MAJOR and 4 MINOR findings are applied.
Limits: per-(entry, label) scan time is not yet measured; it will be reported against `SCAN_SECONDS` in the slice 10/11 regress evidence (Least confident decisions item 5). pip wall time with `--timeout 0` has not been measured. C73's two-way import stays a known miss. The engine claims in probe-5 were not re-executed by QA.
Status: Gate 3 (Program Design) was reopened after slice 9 for the amendment carried from slice 8. Gates 1–2 are approved. Gate 4 is pending, and its slice rows get updated in the next reopening. Slices 1–9 are done and stay valid.
Sources: 03-program-design.md C69–C73, § matching, § by_name, § synth, § tools/scan.sh, § tools/recall.py, § Threat model, T22, T25, T40–T43; evidence/probe-5.md; evidence/threat-model-3b.md; evidence/red-team-3c.md; gate-3-qa.md; evidence/feasibility-2.md § Limitations, § Red-team review.
Approve Gate 3, or what should change?
