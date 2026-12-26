# Slice 7: the ids pip and borg use, classified blind to receiver forms (C64, T37)

Branch `python-map`, base `5c80340`. Evidence only; no product code changed. The work was split across two subagents so the classification stayed blind (C64(3)–(4)):
- **Tooling subagent:** wrote `entry-ids.py` and the T37 checker. It was told not to look at ids or counts.
- **Classifier:** a fresh subagent that had never seen slice 5's figures. It worked from the id list, the surface, the typeshed stubs, `schema/roles.yaml`, DECISIONS D18/D22, `maps/go.yaml` and C64 only. It was barred from `feasibility-1.md`, `probe-4.md`, `slice-4/5.md`, the feasibility probes, `corpus/`, and every oracle or scan output.
- **Main agent:** had seen the feasibility figures, so it did not classify. It saved the id list (`scan-results/slice7/entry-ids.txt`) without viewing it: 1,092 lines, sha256 `18d0077a…`.

## Files

- `evidence/entry-ids.py`: the distinct oracle ids of pip and borg over three platforms, sorted, ids only.
- `evidence/entry-set-1.yaml`: 242 mapped entries (262 labels; 20 entries carry two roles) and 850 exact-id exclusions, with no globs. Together they cover all 1,092 ids exactly once.
- `evidence/check-entry-set.py`: the T37 checker, rules 1–10. Its `--self-test` passes 31/31.

Mapped labels:

| role | facets |
|---|---|
| sink | file-write 48, file-read 17, deserialize 14, log-write 13, process-exec 10, reflection 9, code-eval 8, html-render 2, net-outbound 2 |
| source | file-read 33, ipc 11, deserialized 7, env 6, http-request 5, cli-arg 3, network 1 |
| sanitizer | path-normalize 14, allowlist 6, type-coerce 2, encode-url 2, escape-html 1 |
| propagator | format 12, copy 8, concat 4 |
| crypto | rng 6, hash 4, kdf 1 |
| config | permission 7, header 1 |
| entrypoint | event 2, http-handler 2 |
| guard | authn 1 |

- Every mapped member carries `via: [ctor, typed, import]`, a uniform rule fixed before classification. Slice 8 prunes `import` by C48.
- Module-level items carry no `via`.

## Witness (main agent)

```
.venv/bin/python docs/plans/python-map/evidence/check-entry-set.py --ids scan-results/slice7/entry-ids.txt
  ordering: pending (feasibility-2.md not committed)
  T37 ok          (exit 0)
.venv/bin/python docs/plans/python-map/evidence/check-entry-set.py --self-test  ->  self-test: 31/31 ok
grep -c '\.\*' docs/plans/python-map/evidence/entry-set-1.yaml  ->  0
```
The C59 ids: `io.BufferedIOBase.read` is source/file-read and `logging.Logger.info` is sink/log-write. `http.client.HTTPResponse.read` is not in the id list. C67 is satisfied.

## tdd lines (checker)

For every rule, the command was `check-entry-set.py --self-test`, and the red was a synthetic violation with no FAIL line before the rule existed.
```
tdd: rule 1 (every id covered once) — red: no FAIL line — green: self-test passed
tdd: rule 2 (C64(1) excluded with the C64 reason) — red: no FAIL line — green: same
tdd: rule 3 (C64(2) mapped with exact labels) — red: no FAIL line — green: same
tdd: rule 4 (closed vocabulary) — red: no FAIL line — green: same
tdd: rule 5 (owner citations: go.yaml line or roles.yaml rule id) — red: no FAIL line — green: same
tdd: rule 6 (ids only) — red: a count column passed as an unclassified id — green: same
tdd: rule 7 (--since: unchanged since a commit) — red: no FAIL line — green: same
tdd: rule 8 (ordering: entry-set before feasibility-2.md) — red: no FAIL line — green: same
tdd: rule 9 (no remainder globs; red-team finding 2) — red: no FAIL line — green: same
tdd: rule 10 (C59 ids mapped with their roles; red-team finding 5) — red: no FAIL line — green: same
```

## Review (red-team, 2 rounds, C68)

**Round 1: NEEDS REVISION.** There was no sign that any decision tracked usage: every mapped member carries the same `via`; rare, high-effect ids (`os.mkfifo`, `timeit.timeit`, `ctypes.c_char_p`) are mapped next to common ones; every reason cites a rule or a go.yaml line. The findings:
1. **BLOCKER:** `io.TextIOBase.*`, `io.BufferedIOBase.*` and `io.IOBase.*` were excluded as abstract bases. Under the item model (C18, C44), members are filed once at the public base that declares them, so this unlabelled every concrete stream read (`open(p).read()`). It also met C67's slice 10 stop condition.
2. **BLOCKER:** 105 `<prefix>.*` globs would, once imported by C67, mark thousands of never-read surface ids as reviewed-excluded (for example `os.system`, `tarfile.TarFile.extractall`, `http.client.HTTPResponse.read`). That breaks roles.yaml's `remainder-exclusion` and D18.5.
3. **MAJOR:** inconsistent labels on analogous ids:
   - the text writes were unlabelled while the binary writes were labelled;
   - the `open` family was split between file-read and file-write;
   - `configparser.read` had no source role;
   - `rfile` was labelled `network` while `wfile` was labelled HTTP;
   - `f_locals` and `sigwait` were missing labels.
4. **MAJOR:** `tarfile.fully_trusted_filter` was labelled a sanitizer, but it accepts every member unchanged. The `re.match`/`search` notes needed the D18.8 gating condition.
5. **MINOR:** T37 passed on a file that met C67's stop condition.

All of these were resolved:
- the `io` bases, and by the same item-model check the `typing.IO` read/write members, are mapped;
- every glob became exact ids from the list;
- the consistency fixes were applied;
- `fully_trusted_filter` became config/permission;
- the checker gained rules 9 and 10.

**Round 2 (final, bounded): SOUND.** All five findings were resolved with no role or facet regression. The reviewer confirmed that the `typing.IO` entries are right under the item model: typeshed's fallback `open()` overload returns `IO[Any]`. One MINOR note correction was applied by the main agent, notes only:
- `sys.stdout.write` resolves to `typing.IO.write`, not `io.TextIOBase.write`;
- the `sys.stdout`/`sys.stderr` exclusion reasons now say so.

## Recorded limits

- **Unclassifiable under the closed vocabulary:** `shlex.quote`/`shlex.join` (no shell-escape facet) and `re.compile` (no ReDoS facet) are excluded, with reasons. `escape-shell` and a ReDoS facet are vocabulary candidates for when a second language shows them (roles.yaml extension rule).
- **`typing.IO.write` also catches `sys.stderr.write` and the Popen pipe writes** as file-write. This is noted on the entry.
- **The `via: import` over-match for generic member names** (`os._Environ.get`, `PurePath.name`) is left to slice 8's C48 pruning.
- **Round 1 incidental exposure:** two broad greps returned lines from forbidden files, but the reviewer did not open them and no finding used them. The classifier opened none.
