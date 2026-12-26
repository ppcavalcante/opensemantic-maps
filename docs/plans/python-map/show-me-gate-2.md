## What problem do we have?

Python repositories have no labelled, function-anchored inventory of security-relevant standard-library use. Go has one, with a stated coverage guarantee and a measured recall. The Go machinery cannot simply be pointed at Python: its shared layer assumes Go names (`split_api` ends the package at the first uppercase-led segment, so `os.path.join` and `subprocess.run` never split), and Python has no API record like `$GOROOT/api` and no `go/types` oracle.

## How will we solve it?

Reuse the Go pipeline (surface -> map -> generator -> coverage -> oracle recall), add Python-specific modules, and remove the Go-only assumptions from the shared layer while Go output stays byte-identical.

**Requirement -> module**

```text
Surface of 3.14 + 26 removed modules (C4, C5, C7) -> build/surface_python.py
One item definition, surface and oracle agree (C18) -> tools/oracle/python/resolve.py
Classification, 0 unreviewed (C2)                -> maps/python.yaml
                                                     (checked by validate, coverage.py)
Rules + self-testing fixtures, make check passes -> build/lang/python.py,
                                                     build/generate.py (shared)
Python ids split by longest module path (C10,C21) -> build/common.py, schema,
                                                     generate.py, fmt_map.py
Points anchored to function or module scope     -> tools/feed.py, tools/scan.sh
Recall >= 90% on pip and borg, per corpus (C2,C6,C9) -> tools/oracle/python/oracle.py,
                                                     tools/recall.py, Makefile
# nosec floor (C12)                              -> suppression floor
                                                     (generalised gosec_recall.py)
Corpus pins and scope (C15, C19)                 -> corpus.yaml, fetch-corpus.sh
Go must not move                                 -> build/lang/go.py + make check
                                                     drift + Go make regress numbers
Overlay (D21) and #call edges (C11)              -> out of scope; stay Go-only
```

**What gets built (the Fit table)**

```text
build/
  surface_python.py   NEW     typeshed from pinned mypy -> surface TSV; refuses
                              another mypy version or typeshed digest (C17)
  lang/python.py      NEW     Python shapes + fixtures (# ruleid:); lang contract
                              plus KINDS, VIA_ENUM/EXCLUSION_KINDS, vkey,
                              name_hits, typed_as_other (C21)
  lang/go.py          CHANGE  takes Go's by_name and _typed_as_other out of
                              generate.py unchanged; Go output byte-identical
  common.py, generate.py, fmt_map.py
                      CHANGE  remove Go-only assumptions (C10, C21)
schema/map.schema.json CHANGE per-language lang/api/as_of, via, exclusion kinds
maps/python.yaml      NEW     every surface item mapped or excluded with a reason
tools/
  oracle/python/resolve.py        NEW  one resolver for surface and oracle (C18)
  oracle/python/oracle.py         NEW  sites + #file lines; C13, C14, C16, C19
  oracle/python/requirements.txt  NEW  mypy 2.3.1 + deps, hashes, --no-binary mypy
  recall.py        CHANGE  Python kinds in forms_for; C19 categories beside
                           TOTAL; malformed line fatal; failed run prints no TOTAL
  gosec_recall.py  CHANGE  -> suppression floor, marker per language (C12)
  feed.py          CHANGE  Python test flag, module-level scope; refuses and
                           counts paths with tab/CR/LF (T6)
  fetch-corpus.sh  CHANGE  full-SHA pin, HEAD/clean check, --, https only (C15)
  scan.sh          CHANGE  timeout, memory limit, explicit regular-file list,
                           corpus scope (C16, C19, C22)
  compose.py, test-rules.sh   REUSE as is
schema/roles.yaml     REUSE   closed vocabulary unchanged
Makefile, corpus.yaml CHANGE  surface-python; pip + borg in regress; refuse HEAD
                              != full SHA or dirty tree; no recall line on non-zero
                              oracle/scan exit (set -o pipefail); scope per corpus
```

**What one item is, and how many (C7, C18, C24, C25, C23).** One item per defining object reachable from a public module of the typeshed bundled in mypy 2.3.1: re-exports and star imports resolved (`__all__` honoured), a private definition takes the public name (`sqlite3.connect`), a member inherited from a private base is listed under the public class that exposes it, a public base's member once at that base. The resolver runs on linux, win32 and darwin; the surface is their union, each item recording its platforms in the TSV `detail` field. The 26 removed modules are resolved at the last version their VERSIONS range allows (3.12 or 3.11).

```text
Platform (3.14)        Items
linux                  17,169
win32                  16,181
darwin                 16,719
union (the surface)    17,712   about 1.7x Go's 10,303
  on all three         15,788
  on one or two         1,924
+ the 26 removed modules (second pass at their last version)
```

The declared-only ~20,900 is withdrawn. Gate 4 sizes the classification slices from the surface file the first slice emits, not from this estimate.

**Order, with the feasibility stop before classification (C20).**

```text
pin pip + borg (full SHAs)          first slice
build oracle + Python shapes
run oracle on pip and borg -> site share per form
  (module function, construction, method on local / attribute /
   parameter / return value, Any)
measure each form's shape on a fixture -> ceiling per corpus
        |
        +-- below 90% on either corpus -> STOP, reopen Gate 1
        |
        +-- otherwise -> classify maps/python.yaml -> make generate
                         -> make check -> make regress
```

No classification slice starts before that ceiling is stated.

**Security posture (C13-C17, C22).** The oracle runs mypy over untrusted corpus code, so:

```text
C13 T1  in-process mypy.build.build() with an Options object the oracle builds;
        never the mypy CLI, mypy.api, mypy.main or config parsing; asserts no
        plugins, own python_executable, no install_types, no custom_typeshed_dir
        / mypy_path, incremental=False, fresh cache_dir, MYPYPATH cleared
C14 T2  never install a corpus or its dependencies; unresolved imports count
        as Any receivers (unlike Go's go mod download)
C15 T4  full 40-char SHA in corpus.yaml; fetch and make regress refuse unless
        HEAD == pin and tree clean; git clone --no-recurse-submodules --, https
C16 T3,T5-T7  fail closed: per-corpus timeout and memory limit, failed run
        publishes no recall; a site counts only if it resolves into the pinned
        typeshed stdlib (shadowing reported); tab/CR/LF paths counted, never
        emitted; regular files under the corpus root only; any repository
C17 T8  mypy 2.3.1 + deps with --require-hashes; surface header records a
        digest of typeshed/stdlib/** + VERSIONS; builder refuses a different
        version or tree; stubs analysed, never imported
C22     owners outside the oracle: fetch-corpus.sh (C15); scan.sh (timeout,
        memory limit, regular-file list); requirements.txt hash-pinned (C17);
        verification inputs: canary corpus (T1) and a hostile-filename/symlink
        tree generated at test time (T6, T7)
```

## How will we confirm it is solved?

All checks below are planned; none has run.

```text
Scenario                                  Expected                 Check
id not in surface / unknown role or facet validate fails the build validate
  / stale exclusion
generated rule misses its own fixture     make check fails         make check
Go rules, fixtures, coverage after the    byte-identical; Go       make check drift,
  shared-layer change                       regress numbers same     make regress
Any receiver, unchecked file, shadowing,  counted beside TOTAL,    recall.py (C19)
  removed-module site                       never as misses
resolved-to-stdlib site not in surface    run fails (fail closed)  recall.py (C19)
oracle form distribution on pip and borg  ceiling >= 90% on both,  C20 run, before
                                            else reopen Gate 1       classification
classified map                            0 unreviewed             coverage.py
recall per corpus                         >= 90% on pip and borg,  make regress
                                            # nosec floor beside it
corpus config names a plugin writing a    marker absent; output    canary corpus (T1)
  marker                                    identical without it
HEAD != full pinned SHA, or dirty tree    regress prints no        fetch/Makefile (T4)
                                            numbers
killed or timed-out run                   no TOTAL line            Makefile (T5)
filename with tab/CR/LF; symlink outside  counted, not emitted;    hostile tree
  the corpus root                           never appears            (T6, T7)
different mypy version or typeshed tree   surface builder fails    surface_python (T8)
```

Recommendation: approve Gate 2. Every clarification (C3, C6, C7, C10-C25) is resolved, the six red-team-2 findings are resolved as C18-C23, and sf-gate-qa returned READY with no blocking finding; the feasibility risk is contained by the C20 stop before any classification.

Limits:
- The engine's Python matching is unmeasured (import resolution, aliases, typed metavariables, attribute receivers); it is the first slice's work and a Gate 3 input.
- The 90% bar is unproven for Python until the C20 run; the oracle has run only on a 29-line fixture (probe-1).
- pip and borg are recorded with 7-character heads only; full SHAs are chosen in the first slice, before the C20 run.
- mypy internals are unstable: 2.3.1 pinned exactly, pure-Python install. The probes ran in a scratch venv, not a hash-verified install; the T1 canary has not run, so the mypy config claims are untested.
- Surface counts are approximate (de-duplication stops at the first public base, +/- a few hundred; probe-2).
- Carried to Gate 3 from gate-2-qa.md (non-blocking):
  - N3: the scan.sh change is shared with Go's regress recipe; an explicit file list may bypass the engine's default `test/` skipping that recall.py's `--scan` relies on. Gate 3 must confine it to scoped (Python) corpora or show Go numbers do not move.
  - N4: Gate 3 should also put in `name_hits` the `by_name` construction at generate.py L102-103 (kind filter `("method","imethod","field")`), not only L122-140.
  - N5: three measured facts have no durable artifact: all 26 removed modules present in mypy 2.3.1's typeshed (C7); borg's `src/borg/testsuite/` and `src/borg/conftest.py` layout (C19); pip's `distutils` use (C25). None changes a selected policy.
  - N6: §Repository evidence still describes gate-2-qa.md as "QUESTIONS"; the current report is READY. The decisions live in C24 and C25.

Status: Gate 1 approved 2026-09-23; Gate 2 (Architecture) in progress; sf-gate-qa READY (router `gate-qa verify --gate 2` READY). READY is not approval.

Sources: 02-architecture.md (Clarifications C3-C25, Program behavior, Fit, Flow, Constraints); gate-2-qa.md; evidence/probe-2.md (sizes); evidence/red-team-2.md; evidence/threat-model-1.md (T1-T8); evidence/probe-1.md; evidence/repository-structure.md; evidence/research-1.md, research-2.md, research-3.md; evidence/candidates-1.md.

Approve Gate 2, or what should change?
