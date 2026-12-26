## Delivered

All 3,581 unreviewed ids left on the surface are now reviewed: 230 entries (260 labels) and 3,351 exclusions. They cover the 76 named modules plus 16 modules that no slice names: 15 private ones and the removed `binhex`, listed in `00-status.md`. Engineering was `sf-implement`, which merged seven classifier fragments and made no generator, test or hand-fixture change. Signatures are unchanged. Only map data and generated files changed.

```diff
 maps/python.yaml                 (git diff --numstat: 3,692 added, 0 deleted)
-entries 1,968   exclusions 16,847   rules 2,179
+entries 2,198   exclusions 20,198   rules 2,439
 coverage/python-coverage.json    (generated, whole surface 22,396 items)
-unreviewed 3,581
+unreviewed 0    (2,198 mapped, 20,198 excluded; 642 of 642 packages done)
```

- **C50: a recorded deviation, no split.** The 76 named modules hold 3,710 items, which is over the 3,500 limit. Only 3,399 of those were unreviewed, and slice 18 already classified 3,726 ids in a single slice. The user chose "Deviation, no split", so `logging` (385 items) was not split off and no slice was renumbered.
- **One reconciliation by the main agent.** `_msi._View.Execute` is now excluded because it takes bound parameters. The query text is fixed earlier, at `_msi._Database.OpenView`, which stays the sql point. Go does the same: `database/sql.Stmt.*` is excluded (go.yaml L1293). The slice 20 carry note was wrong about this id.
- **Mapped (the classifiers verified the behaviour):**
  - code-eval (55 labels): `logging.config.listen` (also entrypoint/event), the doctest runner, pydoc, unittest `discover`, `ForwardRef.evaluate`, `timeit` and `profile`;
  - process-exec (10): the pydoc pagers, which take the command from `$PAGER`, plus `venv.EnvBuilder.upgrade_dependencies` and `platform.architecture`;
  - net-outbound (6): the logging socket, HTTP and SMTP handlers;
  - log-write (27);
  - cli-arg (8): argparse, getopt and optparse.

## Proof

```
0 unreviewed      -> build/coverage.py --list unreviewed -> 0 (whole surface)
rules self-test   -> make check          -> exit 0; passed=70 failed=0
oracle            -> make oracle-test    -> Ran 148 / OK; T46 0 mismatches (sf-implement)
recall/precision  -> make regress        -> exit 0; pip 92.3% / 93.0%, borg 93.7% / 88.8%
oracle files      -> cmp oracle.tsv      -> pip and borg identical
points            -> diff vs slice 20    -> pip +2, borg empty
no new hit        -> source-sink         -> pip 18 (=), borg 34 (=)
Go untouched      -> regress Go corpora  -> exit 0, no Go-visible file changed
```

Reviews: **qa=VERIFIED** and **fragment-check=OK**. `sf-verification` found all six promises held and no blocking finding; two text discrepancies were fixed before the commit. Evidence limit: the corpora use 0 of the 3,581 ids, so they cannot confirm these labels.

**The two new pip points (read by hand): right meaning, wrong id.**
- **Where:** `req_uninstall.py:635` and `:643`, `fh.writelines(...)` after `open(self.file, "wb")`, labelled `typing.IO.writelines` sink/file-write.
- **Why the id is wrong:** the oracle says `io.IOBase.writelines`. The cause is that the `open()` constructor reaches `typing.IO` even for a literal binary mode.
- **Effect:** each is a third file-write label on the same line, so the function lists do not change. Both count as over-match, which is why pip precision went from 93.2% to 93.0%.

**Scan time.** Wall time was pip 144.89 s (8.0%) and borg 170.03 s (9.4%) of `SCAN_SECONDS` 1800. User CPU fell (pip 728 -> 658 s, -10%; borg 880 -> 851 s, -3%) while the rules grew 12%. The machine load was 17-31 here, against 36-53 in slice 20. That supports the load explanation for slice 20's rise, and it also shows user CPU depends on load on this machine.

## Limits

- Two rules will rarely fire: `argparse.ArgumentParser.fromfile_prefix_chars` matches only the attribute, and `cmd.Cmd` matches only direct calls, not subclasses.
- The `_tkinter` checks ran on Python 3.12 and the `binhex` checks on 3.9. `pyclbr` is labelled file-read, not code-eval.
- Carried to slice 22:
  - the `open()` constructor reaching `typing.IO` members for literal binary modes, together with the C76/C44 limits (fixing it is a C44 change, Gate 3);
  - C54 (`io.BufferedIOBase.read`, `logging.Logger.info`);
  - the per-rule scan cost, measured on a quiet machine;
  - the other slice 15-20 carries.

## Next

Slice 22, the completion slice: "0 unreviewed, recall >= 90% on pip and borg with the precision floor met, documented". Its interfaces require:
- every `via: import` entry below the C48 floor cut back to `ctor`+`typed`, with the recall lost reported;
- every C54 shortfall carried by name resolved;
- `DECISIONS.md` D24, the Python rows in `BASELINES.md`, the Python shapes (probe-3) in `ENGINE-NOTES.md`, and the current state in `CLAUDE.md`.

Witnesses: T28 (`unreviewed 0`), T29 (recall >= 90.0% on both corpora), T32 (every `via: import` entry at >= 90% precision wherever it has >= 10 points), and the scan wall time. Review: qa.

## Recommendation

Continue. The whole surface has 0 unreviewed ids, every check passed, source-sink is unchanged, and the review is qa=VERIFIED. Confirm or change the ten judgement calls:
1. `logging.basicConfig` is sink/file-write on every call. The network handlers are labelled at their constructors.
2. winreg reads and writes are file-read/file-write, because there is no registry facet. `ConnectRegistry` is net-outbound and `ExpandEnvironmentStrings` is source/env.
3. `unittest.mock.patch`, `unittest.main` and `doctest.testmod` are excluded. `TestLoader.loadTestsFromName`/`discover`, the doctest runner and the file suites are code-eval.
4. pydoc `doc`/`render_doc`/`writedoc` are code-eval. `pydoc.help`/`Helper` stay excluded to match `builtins.help` (C64(3)).
5. `Decimal`, `Fraction` and `locale.atoi`/`atof` are sanitizer/type-coerce. The `datetime`/`time` parsers are excluded.
6. `ForwardRef.evaluate` and `typing.evaluate_forward_ref` are code-eval. `get_type_hints`/`get_annotations` are excluded.
7. gettext `translation`/`install` are file-read. The per-string lookups and the plural-forms `exec` are excluded.
8. `cmd.Cmd` is entrypoint/cli-main and `Cmd.onecmd` is reflection. `getopt` is a cli-arg source, not a propagator.
9. `_dbm`/`_gdbm` `get`/`setdefault`/`keys` are source/file-read. `_msi._View.Fetch`/`_SummaryInformation.GetProperty` are source/database.
10. `pprint.pformat`/`reprlib.repr` are propagator/format, and `pprint.pprint` is log-write.

The judgement calls and options from earlier slices remain carried and unanswered.

Slices 1-21 are done and 22 is open; Gates 1-4 are approved.

Sources: evidence/slice-21.md; 04-slices.md (Slice 21 and 22 rows and interfaces); 00-status.md (slice 21 proof line, C50 deviation and unnamed-module notes); commits 0c3d446, d2dd430.

Continue to Slice 22 (complete the feature), or what should change?
