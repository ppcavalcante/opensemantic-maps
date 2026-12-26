## What problem do we have?
Slice 13 found two C44 precision defects. Every classification slice that maps more member entries makes them worse:
- **Base-class over-reach.** `io.IOBase.read` fires on every `open(p).read()`, which the oracle files under `io.TextIOBase.read` (C63(1), the nearest declaring class). That is 35 over-match points on pip and 59 on borg.
- **Name-only method constructors.** On a dict, `console = console.copy()` matched `pathlib.Path.copy` and invented a source-sink function in pip (`wheel.py:268 get_console_script_specs`). `url = url.replace(...)` matched `pathlib.Path.replace`.

## How will we solve it?
C75 and C76 amend C44. The import guards (C59) stay unchanged.

```diff
 # build/lang/python.py -- Index (C75)
+Index.mro(S) -> list[str]           # C3 over bases= in declaration order; a class missing from the surface has no bases
+                                    # fallback: left-to-right depth-first, last occurrence kept, reported per class
+Index.receivers(T, m) -> list[str]  # T plus each public subclass S whose MRO resolves m to T
-Index.ctors(T)
+Index.ctors(T, m)                   # classes and their returns= constructors, over receivers(T, m)
-Index.typed_holders(T)
+Index.typed_holders(T, m)          # C62(4) M.v.m holders, over receivers(T, m)
 Index.subclasses(T)                # replaced by receivers(T, m) wherever a receiver is derived:
                                    # typed branches, ctors, typed_holders, synth receivers, QA8-R1 hits
 # matching -- method-constructor branch (C76), still name-only: any $R + module import guard
 $X = $R.n(...)  ... use of $X
 with $R.n(...) as $X:  ... use of $X
+pattern-not-inside: $X = $R.n(...)  # one per method name n
```

```diff
 # tools/oracle/python/resolve.py -- _bases (C75, red-team-3d F1)
-bases=  public bases, sorted alphabetically
+bases=  declaration order; builtins.object omitted; a private base replaced in place
+        by its own ordered public bases; first occurrence kept
 # regenerated surface: only the order inside bases= changes, e.g.
 # http.server.ThreadingHTTPServer  bases=socketserver.ThreadingMixIn,http.server.HTTPServer
```

Effect: `open(p).read()` carries `io.TextIOBase.read`, `io.BufferedIOBase.read` and `io.FileIO.read`. It does not carry `io.RawIOBase.read` or `io.IOBase.read`.

Rejected: anchoring `$R` to a typed or constructed instance of the method's class (v12bc). Also rejected for now: (b), no method constructors for `str`/`bytes` owners, which loses 1 borg site.

## How will we confirm it is solved?
Measured in probe-6 on pip and borg with the product pipeline. Each scan time is a single run:

| variant | found pip / borg | over pip / borg | precision pip / borg | scan s pip / borg |
|---|---|---|---|---|
| v0 HEAD | 1236 / 1273 | 123 / 224 | 91.1% / 85.3% | 67.3 / 89.2 |
| v1 (C75) | 1236 / 1273 | 99 / 165 | 92.7% / 88.8% | 57.3 / 80.5 |
| v1+2s (C75+C76) | 1236 / 1273 | 90 / 164 | 93.4% / 88.8% | 64.3 / 97.3 |
| v12bc (rejected) | 1213 / 1270 | 89 / 152 | 93.3% / 89.5% | 85.6 / 109.5 |

With v1+2s, 0 true sites are lost and all 23 pip logger sites are kept. The `wheel.py:274` function and all six self-assigned `Path.replace` points are gone. v12bc loses 26 true sites (pip recall 92.3% -> 90.6%), and as first specified it cost 7 to 10 times the scan time.

| behavior | test | what it guards |
|---|---|---|
| override-aware receivers: `io.IOBase.read` does not match `open(p).read()` but does match `f: io.IOBase`; `ThreadingMixIn.process_request` keeps `s: http.server.ThreadingHTTPServer` and `BaseServer.process_request` drops it | T44 | core |
| `Index.mro`: C3 on a diamond; the fallback and its report on a synthetic inconsistent `bases=`; the count of fallback classes on the regenerated surface, each listed (expected 0) | T44 | boundary |
| every mapped member's new receiver set is a subset of `{T}` plus `Index.subclasses(T)` | T44 | security (narrowing only) |
| `bases=` equals mypy's `TypeInfo.bases` in order for every surface class, with 0 mismatches | T46 | core |
| `console = console.copy()` and `url = url.replace(a, b)` do NOT match; `c = db.cursor()` then `c.execute(q)` still MATCHES; the three positive controls match | T45 | core, boundary |
| the `open(p).read()` fixture carries the first three `read` ids and not `io.RawIOBase.read` | T8 | core |

Security: threat-model-3c is MODELED and found 0 new threats. Narrowing cannot hide a site, because the oracle row stays and shows as a miss. The T44 subset check was adopted. Performance: C75 makes the rules 10% smaller (1,982,650 -> 1,790,867 bytes), and v1+2s comes to 1,910,473 bytes.
DRY: C75 is the oracle's own nearest-declaring rule (C63(1)). The rules and the fixture side derive their receivers from the same `Index` relation.

Recommendation: approve C75 and C76 (v1+2s). They remove the invented source-sink function and every measured self-assignment over-match, and they lose 0 true sites. The anchored alternative costs 26 true sites.

Limits:
- probe-6 took its numbers with the old sorted `bases=`. The implementing slice re-measures them with declaration order. Three things are not yet measured: C3 success for every class (T44 reports it), red-team-3d's estimate of about 30 unmapped and 0 mapped members changing, and the probe figures themselves.
- A name-only constructor still binds an unrelated receiver when the use comes after the assignment (pip `locations/__init__.py:96`).
- threat-model-3c was not re-run after the `_bases` change. That change reorders a derived field and adds no entry point or input.
- The remaining `io.*` extras come from C44's union and overload returns, which need a separate decision.

Status: Gate 3 was reopened after slice 13 for the C44 amendment. Gate QA is READY (round 2). Gates 1-2 are approved. Gate 4 is pending and will add a slice for this work, because `resolve.py` and the surface are outside C54's file list. Slices 1-13 are done and stay valid.
Sources: 03-program-design.md C75, C76, § `matching`, `bases=` line, § Files, § Threat model, T8, T44-T46; evidence/probe-6.md; evidence/red-team-3d.md; evidence/threat-model-3c.md; evidence/slice-13.md § Findings; gate-3-qa.md
Approve Gate 3, or what should change?
