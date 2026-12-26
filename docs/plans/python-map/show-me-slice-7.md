# Slice 7 done: the ids pip and borg use, classified blind (C64, T37)

## Delivered

Every one of the 1,092 ids pip and borg use now has a decision: 242 mapped entries (262 labels, since 20 entries carry two roles) and 850 exclusions, each by exact id, with no globs. No product code changed.

```diff
+docs/plans/python-map/evidence/entry-ids.py         distinct oracle ids of pip and borg, 3 platforms, sorted, ids only
+docs/plans/python-map/evidence/entry-set-1.yaml     242 mapped + 850 exact-id exclusions = all 1,092 ids, once each
+docs/plans/python-map/evidence/check-entry-set.py   the T37 checker, rules 1-10; --self-test 31/31
```

The work was blind by design, not by promise. The tooling subagent wrote the scripts without seeing ids or counts. A fresh classifier worked only from the id list, the surface, the typeshed stubs, `schema/roles.yaml`, D18/D22, `maps/go.yaml` and C64. The main agent had seen the feasibility figures, so it classified nothing. It saved the list (`scan-results/slice7/entry-ids.txt`, 1,092 lines, sha256 `18d0077a…`) without viewing it.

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

Some representative decisions from `entry-set-1.yaml`:

```text
io.TextIOBase.read          source/file-read   the item for open(p).read()
typing.IO.write             sink/file-write    also catches sys.stdout/sys.stderr writes
posixpath.join              propagator/concat  THE traversal pattern
tarfile.fully_trusted_filter config/permission accepts every member unchanged
subprocess.run              sink/process-exec  os/exec.Command + Run, go.yaml L975, L982
builtins.len                excluded           general value manipulation
shlex.quote                 excluded           roles.yaml has no shell-escape facet
re.compile                  excluded           ReDoS; roles.yaml has no denial-of-service facet
```

Every mapped member carries `via: [ctor, typed, import]`, a uniform rule fixed before classifying. Module-level items carry no `via`. Slice 8 prunes `import` by C48.

## Proof

| Promise | Witness (main agent) | Observed |
|---|---|---|
| T37 holds on the saved list | `check-entry-set.py --ids scan-results/slice7/entry-ids.txt` | `T37 ok` (exit 0); `ordering: pending (feasibility-2.md not committed)` |
| The checker catches each violation | `check-entry-set.py --self-test` | `self-test: 31/31 ok` |
| No globs | `grep -c '\.\*' entry-set-1.yaml` | `0` |

For each of the 10 rules, the red was a synthetic violation that produced no FAIL line before the rule existed. `io.BufferedIOBase.read` is source/file-read and `logging.Logger.info` is sink/log-write (C59), and C67 is satisfied.

Red-team **round 1 said NEEDS REVISION**. It found no sign that any decision tracked usage, but it did find two real structural errors:
- **BLOCKER:** the `io.TextIOBase.*`, `io.BufferedIOBase.*` and `io.IOBase.*` exclusions would have unlabelled every `open(p).read()`, because the item model files members at the base that declares them (C18, C44).
- **BLOCKER:** 105 `<prefix>.*` globs would have marked thousands of never-read ids as reviewed-excluded, `os.system` among them.

The round also found a MAJOR on inconsistent labels, a MAJOR on `fully_trusted_filter` labelled a sanitizer, and a MINOR that T37 passed on a file meeting C67's stop condition. All five were fixed. The checker gained rule 9 (no remainder globs) and rule 10 (C59 ids mapped). **Round 2 said SOUND**, with no role or facet regression.

## Limits

- `shlex.quote`/`shlex.join` and `re.compile` fit no facet, so they are excluded with reasons. `escape-shell` and a ReDoS facet are vocabulary candidates once a second language shows them.
- `typing.IO.write` also catches `sys.stderr.write` and the Popen pipe writes as file-write. This is noted on the entry.
- The `via: import` over-match for generic names (`os._Environ.get`, `PurePath.name`) is left to slice 8's C48 pruning.
- In round 1, two broad greps returned lines from forbidden files. The reviewer did not open them and no finding used them; the classifier opened none.

## Next

Slice 8 re-measures on the mapped set, and it is the new hard stop. `remeasure.py` writes one hand rule per mapped entry and runs them on pip and borg with the pinned engine. A `via: import` entry below the C48 floor (< 90% precision where it has >= 10 points) is scored without `import`, and the recall that costs is reported.

```diff
+docs/plans/python-map/evidence/remeasure.py         per-entry engine rules, scored against the fixed oracle
+docs/plans/python-map/evidence/remeasure-probes/
+docs/plans/python-map/evidence/feasibility-2.md     per corpus: mapped=, members=, excluded-rows=, C48 table, Verdict
```

**GO only at >= 90% mapped-entry recall on pip AND on borg (C60).** Member-only recall and the excluded ids' rows are reported beside it, but they are not a criterion. `check-entry-set.py` runs before and after, and requires `entry-set-1.yaml` unchanged since `cbe54f3`. **On STOP, the plan halts and Gate 1 reopens with you.** Review: red-team.

## Recommendation

Continue to Slice 8. T37 passes, every id has an exact decision, and round 2 of the red-team said SOUND after both structural blockers were fixed. The recorded limits are labelled and do not change which ids slice 8 measures.

Slice 7 is complete and recorded by router complete-slice. It is on `python-map` (pushed) as completion commit `cbe54f3` and proof line `bbf3630`. Gates 1-4 are approved; slices 1-7 are done and 8-21 are open.

Sources: evidence/slice-7.md (files, label table, witness, tdd lines, red-team rounds, limits); evidence/entry-set-1.yaml (entries quoted above); 04-slices.md (Slice 7 and 8 rows, `### Slice 8 interfaces`); 03-program-design.md (C48, C60); 00-status.md (slice 7 proof line).

Continue to Slice 8 (re-measure on the mapped set: GO or STOP), or what should change?
