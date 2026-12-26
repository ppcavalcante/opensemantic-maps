# Slice 5: complete. The cross-check goes 8 → 0, and the docs describe the widened surface

Subject: HEAD 3af5f28, branch `python-bundled-crosscheck`, 2026-09-29, plus this
slice's uncommitted doc changes. Engine: `../opengrep/bin/opengrep` (1.30.0,
43622ac0b). Bundled rules: `../opengrep/tests/semgrep-rules` at `f0a382de`
(`git -C ../opengrep/tests/semgrep-rules rev-parse HEAD`). No map, code or
generated file changed: `git status --short -- maps rules tests coverage build
tools Makefile` printed nothing before and after. The TDD lines are in
`tdd-slice-5.md`.

## Changed files

- `docs/BASELINES.md`:
  - new section `### Python surface: 3.10–3.15 union (2026-09-29)`, after
    "Against the bundled Python rules (2026-09-27)";
  - one line appended to that 2026-09-27 section's gap list, saying the gaps
    were closed and pointing to the new section.
- `docs/DECISIONS.md`: a D24 amendment, "Amended 2026-09-29: the surface spans
  3.10–3.15 and admits private module-level names".
- `CLAUDE.md`: Repo layout, Current state, Next 1(d), and Known limits (d),
  (g) and (h), plus the new limits (i)–(k).
- `README.md`: the Status row, the rule totals, and the Python surface paragraph.
- New: this file and `tdd-slice-5.md`.
- `docs/TOOLING.md`: **not changed**. It does not describe the surface. Its one
  line on `make surface-python` is still true, and it defers to
  `build/surface_python.py`'s header, which already describes the 3.10–3.15
  union (header L11–33). The `removed-module` oracle category it lists still
  exists: `tools/oracle/python/oracle.py` L37, and pip counts 17 of them.
- `Makefile` comment: **not changed**. Slice 2 already rewrote it to describe
  the union and `--keep` (Makefile L76–80).

## The cross-check rerun (T53)

`crosscheck-static.py` is the committed script, unchanged. It was run twice:
- at HEAD 3af5f28, as witness (1) is written;
- on an archive of 88fa712, for the measured "before":
  `git archive 88fa712 build maps coverage` into `/tmp/xc88/repo`, with
  `/tmp/xc88/opengrep` a symlink to `../opengrep`, so the same pinned rules
  resolve. The script ran with `/tmp/xc88/repo` as its working directory.

The script printed:

```
88fa712:  python rules 366 (rule,name) pairs 334 {'mapped': 184, 'excluded': 74, 'not-in-surface': 76}
          distinct names 125 {'mapped': 62, 'excluded': 36, 'not-in-surface': 27}
3af5f28:  python rules 366 (rule,name) pairs 334 {'mapped': 190, 'excluded': 81, 'not-in-surface': 63}
          distinct names 125 {'mapped': 67, 'excluded': 39, 'not-in-surface': 19}
```

Witness (1)'s `jq | grep -c` printed `8` at 88fa712 and `0` at HEAD. At 88fa712
there were 27 distinct names not in the surface, as on 2026-09-27
(`crosscheck-names.md`).

**What changed state.** `diff` of the sorted `(name, surface id, state)`
triples of the two runs shows exactly the 8 in-scope names, and nothing else:

| name | 88fa712 | HEAD: surface id | HEAD: state |
|---|---|---|---|
| `ssl.wrap_socket` | not-in-surface | `ssl.wrap_socket` (`removed=3.12`) | mapped |
| `ssl._create_unverified_context` | not-in-surface | `ssl._create_unverified_context` | mapped |
| `ssl._create_default_https_context` | not-in-surface | `ssl._create_default_https_context` | mapped |
| `_pickle.load` | not-in-surface | `pickle.load` (via `aliases=_pickle.load`) | mapped |
| `_pickle.loads` | not-in-surface | `pickle.loads` (via `aliases=_pickle.loads`) | mapped |
| `urllib.request.URLopener` | not-in-surface | `urllib.request.URLopener` (`removed=3.14`) | excluded |
| `urllib.request.FancyURLopener` | not-in-surface | `urllib.request.FancyURLopener` (`removed=3.14`) | excluded |
| `importlib.abc.ResourceReader` | not-in-surface | `importlib.resources.abc.ResourceReader` (via `aliases=`) | excluded |

**The 19 still not in the surface.** They are the 19 that `crosscheck-names.md`
put out of the count; `comm` shows the same 19 names. Each category was
rechecked on the widened surface:

| category | n | names | checked at HEAD |
|---|---:|---|---|
| already classified under another spelling | 4 | `multiprocessing.Process.close`, `.kill`; `os.environ.get`, `os.environb.get` | `multiprocessing.process.BaseProcess.close`/`.kill` are items and excluded; `os.environ`, `os.environb` and `os._Environ.get` are items and mapped (`coverage.py --list mapped/excluded`) |
| spellings that name no stdlib object | 5 | `http.server.StreamRequestHandler`, `http.server.DatagramRequestHandler`, `importlib.source_hash`, `multiprocessing.connection.Client.recv`, `ssl.get_ciphers` | none is an item id or an `aliases=` spelling in the merged surface. The real objects are items: `socketserver.StreamRequestHandler`/`DatagramRequestHandler`, `importlib.util.source_hash`, `ssl.SSLContext.get_ciphers`; `multiprocessing.connection.Client` is a `function` |
| module names | 2 | `importlib.resources`, `urllib.request` | they are `# package` lines, not items |
| Python 2 or removed before 3.10 | 8 | `os.popen2`, `os.popen3`, `os.popen4`, `urllib.urlopen`, `urllib.urlretrieve`, `urllib.URLopener`, `urllib.FancyURLopener`, `base64.decodestring` | none is in the surface. `grep` of the pinned stubs' `base64.pyi`, `os/__init__.pyi` and `urllib/__init__.pyi` finds none of them. VERSIONS gives `base64: 3.0-` and `urllib: 3.0-` |
| **total** | **19** | | 27 on 2026-09-27 less the 8 in-scope names |

## Doc changes, summarised

- **BASELINES**, new section. It gives the counts table: 23,134 symbols,
  2,266 mapped, 20,868 excluded, 0 unreviewed, 656/656 modules. It then covers:
  - how the 738 new ids break down;
  - platform counts, and the `added=`/`removed=` counts;
  - the rules by role;
  - build cost (from slice-2.md);
  - recall unchanged, with borg `private-name` 2 → 0 explained;
  - the cross-check table (88fa712 against HEAD);
  - the 8 moved names and the 19 remaining, by category;
  - the accepted limits (slice-2.md records 6–9).
- **DECISIONS D24 amendment.** It covers:
  - the version union (C5, C7, C10, C18, C20) and the oracle staying at 3.14
    (C6);
  - C14 admission, with C8's private-module spellings;
  - the `--keep` committed-id check (C9, C12), T50a, and the superset check
    with C11's one narrowing;
  - the rejected alternatives (C10's per-version detail union and
    newest-wins; the `--keep`-directed fold);
  - the measured result.

  It supersedes the D24 "Surface" paragraph's scope and points to
  `docs/plans/python-surface-gaps/`.
- **CLAUDE.md.**
  - Current state: the new counts and scope.
  - Next 1(d): done.
  - Known limits (d): the removed members, private names and `hashlib.scrypt`
    are resolved. `__import__` and the `turtle.cfg` read stay (rechecked:
    see Figures), and private modules and pre-3.10 names are out of scope by design.
  - (g): the `make check` load flake.
  - (h): slices 3–4's judgement calls, with slice-4 call 3 named as open and
    call 6's `make_parser` flag.
  - New (i)–(k): slice-2.md records 6–8.
  - Repo layout: the plan folder.
- **README.**
  - The Status row is now "3.10–3.15 union", 23,134 / 2,266 / 20,868 / 0.
  - The rule total is 4,276 (1,135 + 630 + 2,511, from `grep -c '^- id:'`
    per `rules/` directory).
  - A paragraph describes the surface and its limits.

## Figures measured in this slice (sources for the docs)

- Surface (`coverage/python-api-surface.txt`, `grep -v '^#'`):
  - 23,134 items; linux 22,236, win32 21,257, darwin 21,590.
  - `added=` 1,693 and `removed=` 3,344 items.
  - `removed=3.15` 179, all on 88fa712 ids.
  - `# package` lines: 686, against 673 at 88fa712.
- New ids: `comm` of the sorted ids against
  `git show 88fa712:coverage/python-api-surface.txt` gives 738 new and 0 gone.
  - 611 have a last part not starting with `_`: 337 `added=3.15`, 274 with a
    `removed=` in 3.11–3.14, 0 with neither.
  - 127 have a last part starting with `_`: 4 `added=3.15`, 9 with a
    `removed=`.
  - This agrees with slice-2.md.
- Rules: `rules/python` has 2,511 `- id:` lines and 5,773,582 bytes. By
  role: sink 1,275, source 667, propagator 166, sanitizer 107, config 111,
  crypto 103, entrypoint 78, guard 4.
  - All maps: 4,276. The Go frameworks sum to 630.
  - `via:.*import` in `maps/python.yaml`: 72, the same as at 88fa712.
- Known limits (d), rechecked:
  - `builtins.__import__` is still not an item.
  - `hashlib.scrypt` is now an item (`added=3.15`; the stub's `__all__` lists
    it only under `sys.version_info >= (3, 15)`, `hashlib.pyi` L25/L46) and is
    mapped crypto/kdf (`maps/python.yaml` L841).
  - The `turtle.pyi` stub declares no config reader, so the import-time
    `turtle.cfg` read is still outside the surface.
- Recall and `source-sink` are not rerun here: this slice changes no map.
  The figures are slice 4's (`slice-4.md` witness 4).

## Witness

These are the 04-slices.md "Witness commands, Slice 5", run from the repository
root.

1. **T53: `0`.**
   - At the slice's start (HEAD 3af5f28, before any edit) it printed `0`. At
     88fa712 it printed `8` (the archive run above).
   - It was rerun on the final doc tree, during `make check`, and printed `0`
     again, with
     the same counts line: `distinct names 125 {'mapped': 67, 'excluded': 39, 'not-in-surface': 19}`.
   - The two HEAD runs' `static.json` hold the same 334 rows. `cmp` differs
     only in row order (the script iterates a Python `set`); `diff` of the
     sorted rows is empty.
   - The script took 1:26 wall (81.6 s user).
2. **`make check`: exit 0,** `--- passed=70 failed=0 no-fixture=0 ---`.
   - 14:57 wall (807 s user), load average 25–31.
   - Every map `ok (0 errors)`.
   - `generated output matches maps/`.
   - `coverage/python-coverage.json matches maps/`.
   - `T44: 0 of 2723 surface classes use the MRO fallback: []`.
   - `unit`: `Ran 204 tests`, `OK (skipped=113)`; the tests that need mypy
     skip here and run under `make oracle-test`.
   - No rule test timed out, so no pair needed a rerun.
   - Timing: it ran from 10:50 to 11:05, while the docs were edited. `make
     check` reads none of the four docs: `grep` of `build/`, `tools/` and
     `tests/tools/` finds them only in two comments, `generate.py` L11 and
     `coverage.py` L15. The files it checks (`maps rules tests coverage build
     tools Makefile`) were unchanged before and after.
   - The committed `coverage/python-coverage.json` `summary` (`jq`):
     `{"symbols":23134,"mapped":2266,"excluded":20868,"unreviewed":0,…,"packages":656,"packages_done":656}`.
3. **Unreviewed count: `0`,** from
   `.venv/bin/python build/coverage.py maps/python.yaml --list unreviewed | wc -l`.
   It printed `0` both before and after the edits.
4. **BASELINES heading: `1`.** `grep -c '^### Python surface: 3.10–3.15' docs/BASELINES.md`
   printed `0` before the edit and `1` after it.

## Stale claims found

- **Fixed:**
  - CLAUDE.md Known limits (d) said `hashlib.scrypt` was a surface gap. It is
    now an item (the 3.15 stubs list it in `__all__`) and is mapped. This was
    not in the packet's list; it was found by checking.
  - CLAUDE.md Current state and README gave 22,396 / 2,198 / 20,198 and "3.14
    + 28 removed modules". README's rule total was 4,204.
  - The BASELINES 2026-09-27 gap list read as current; it now points to the
    rerun.
- **Left, as dated history:**
  - BASELINES "The Python stdlib map — Phase 5 baseline (2026-09-26)" (22,396,
    642/642 modules, 2,439 rules).
  - D24's original Bar, Surface and Measured paragraphs; the amendment
    supersedes them and says so.
  - `docs/plans/python-map/`.
- **Left, not in this slice's files:**
  - `00-status.md`'s note "88fa712 plus uncommitted BASELINES/CLAUDE.md
    `match_hostname` edits" describes the branch's start, not now.
  - The committed `webbrowser.BaseBrowser.open` note and the `TransportSocket`
    class reason, flagged in slice-3.md, are map text and out of scope here.

## Direct witness, main agent

Run on the uncommitted slice 5 tree with `/tmp/sg5-witness.sh`:
- (1) T53: `distinct names 125 {'mapped': 67, 'excluded': 39, 'not-in-surface': 19}`; in-scope names missing: `0`.
- (2) `make check`: exit 0, `passed=70 failed=0`.
- (3) Unreviewed: `0`.
- (4) BASELINES heading count: `1`.

## Reviews and verdicts (main agent)

- **QA (`sf-verification`):** VERIFIED.
  - T53 was rerun: `0`.
  - The 19 names still missing from the surface are exactly `crosscheck-names.md`'s 19 out-of-scope names, and each is categorised.
  - Every new number in the four docs traces to evidence or to a check QA ran itself.
  - The D24 amendment matches C5/C9/C12/C14/C18.
  - Scope is limited to the slice's files.
- **Minor wording notes, left as they are:**
  - README L79: "each name carries the versions it exists in" simplifies two things. `added=`/`removed=` appear only outside 3.10–3.15, and the lineage ranges are covered in CLAUDE.md (k).
  - README L83: private-module spellings still match as aliases (C8).
  - BASELINES rounds the max RSS to "about 1.65 GB". The measured value is 1,657,667,584 B.
