# Slice 21: classified the remaining modules

Branch `python-map`, base `e662b71` (the slice 20 presentation commit).

**Size check (C50): a recorded deviation, no split.** The slice's 76 named modules hold 3,710 items on the committed surface, which is over C50's 3,500. Only 3,399 of them were unreviewed; the other 311 were decided earlier (C67). The user chose "Deviation, no split" (2026-09-26, recorded in `00-status.md`). The reason: the work is the unreviewed ids, which are under 3,500, and slice 18 classified 3,726 ids in one slice with six parallel groups. So `logging` (385 items, the largest) was not split out, and no slice was added or renumbered.

**Unnamed modules (the Slice 21 interfaces clause).** 16 modules the surface holds are named by no slice. They are listed in `00-status.md` and classified here as group G. Together they hold 182 unreviewed ids:
- the private modules `_codecs`, `_collections_abc`, `_csv`, `_ctypes`, `_dbm`, `_gdbm`, `_hashlib`, `_msi`, `_multibytecodec`, `_pickle`, `_sitebuiltins`, `_tkinter`, `_typeshed`, `_typeshed.importlib` and `_typeshed.xml`;
- the removed module `binhex`.

`_collections_abc` and `_typeshed*` went to group D with `typing`. The slice classifies **3,581 ids**, which is every unreviewed id left on the surface.

**Method (as slices 13 and 15–20).**
- Seven classifier subagents ran in parallel. The main agent's check (`scan-results/slice21/check.py`) printed `ALL OK`.
- The main agent made one reconciliation edit (below).
- `sf-implement` merged the fragments and made no generator, test or hand-fixture change.

| group | modules | ids | entries | labels | exclusions |
|---|---|---:|---:|---:|---:|
| A | logging (all), syslog, warnings, faulthandler, tracemalloc | 445 | 36 | 39 | 409 |
| B | unittest (all), doctest, pydoc, pydoc_data | 543 | 42 | 51 | 501 |
| C | decimal, math, cmath, statistics, numbers, fractions, operator, calendar, datetime, time, zoneinfo, heapq, bisect | 666 | 7 | 7 | 659 |
| D | typing, typing_extensions, collections, weakref, enum, functools, contextlib, dataclasses, abc, annotationlib, copy, itertools, graphlib, array, reprlib, pprint, _collections_abc, _typeshed | 578 | 16 | 18 | 562 |
| E | re, sre_*, string, textwrap, difflib, unicodedata, stringprep, shlex, token, tokenize, keyword, gettext, locale, opcode, tabnanny | 591 | 15 | 15 | 576 |
| F | argparse, optparse, getopt, cmd, platform, winreg, msvcrt, venv, ensurepip, zipapp, modulefinder, pyclbr, symtable, pstats, profile, cProfile, timeit, nturl2path, this, antigravity, xxlimited | 597 | 84 | 98 | 513 |
| G | _codecs, _csv, _ctypes, _dbm, _gdbm, _hashlib, _msi, _multibytecodec, _pickle, _sitebuiltins, _tkinter, binhex | 161 | 30 | 32 | 131 |
| total | | 3,581 | 230 | 260 | 3,351 |

**Main-agent reconciliation (one decision changed in a fragment).** Group G mapped `_msi._View.Execute` as sink/sql, because the slice 20 carry note (mine) said so. It also flagged that Go points the other way: `database/sql.Stmt.*` is excluded (go.yaml L1293), because the query text is fixed at Prepare. `_View.Execute(params)` takes a record of bound values; the text was fixed at `_msi._Database.OpenView`. So `_View.Execute` became an exclusion whose reason names this reconciliation, and `OpenView` stays the sql point. The `_msi._View` class exclusion reason, which said "Execute and Fetch mapped", was corrected to match (found by sf-verification). The slice 20 carry note was wrong on this id.

**What was mapped, with what the classifiers verified** (on Homebrew CPython 3.14.7 unless noted).
- **Code loaded or evaluated (sink/code-eval, 55 labels):**
  - `logging.config.listen` also gets entrypoint/event. Its socket server passes the received text to `dictConfig`/`fileConfig`, and `verify=None` means no check. Also `DictConfigurator.configure` and `BaseConfigurator.resolve`.
  - doctest's `DocTestRunner.run` (`exec(compile(...))`), `testfile`/`DocFileSuite`/`DocFileTest` (also file-read), `run_docstring_examples` (its string was run in a test), `DocTestSuite`/`testsource` (import by name) and `debug*`.
  - pydoc: `locate`, `safeimport`, `resolve`, `importfile`, `render_doc`/`doc`/`writedoc` given a string, `writedocs`, `apropos`, `ModuleScanner.run`, `synopsis` and `cli`.
  - unittest: `TestLoader.loadTestsFromName(s)` and `discover`. `discover` inserts the top directory into `sys.path` and imports every `test*.py`.
  - `annotationlib.ForwardRef.evaluate` and `typing.evaluate_forward_ref`. `ForwardRef("__import__('os').getpid()").evaluate()` returned a pid.
  - `optparse.Values.read_file` (`exec(open().read())`) and `read_module`.
  - `timeit.Timer`, `Timer.timeit`/`repeat`/`autorange`, `timeit.repeat` and `timeit.main`, as the existing `timeit.timeit`.
  - `profile`/`cProfile` `run`/`runctx`, and `Profile.run`/`runctx`/`runcall`.
  - `_tkinter.TkappType.eval`, `call`, `evalfile` and `expr*`, carried from slice 20.
- **Process execution (sink/process-exec, 10):**
  - the pydoc pagers: `pipe_pager` runs `Popen(cmd, shell=True)` and `tempfile_pager` runs `os.system(cmd + file)`, both with the command taken from `$PAGER`/`$MANPAGER`;
  - `venv.EnvBuilder.upgrade_dependencies` (runs pip);
  - `platform.architecture`, which runs `file -b <path>` on the caller's path.
- **Files by path:**
  - logging's `FileHandler`/`TimedRotatingFileHandler`/`WatchedFileHandler`/`BaseRotatingHandler`, `rotate` and `basicConfig`;
  - `tracemalloc.Snapshot.dump`/`load`, where `load` is file-read + deserialize + deserialized, as `pickle.load`;
  - `gettext.translation`/`Catalog`/`install`, which read `.mo` files located from the LANGUAGE/LC_* variables;
  - `shlex.shlex.sourcehook`, `tokenize.open` and `tabnanny.check`;
  - `argparse.FileType`, and `argparse.ArgumentParser.fromfile_prefix_chars` (see Limits);
  - `pstats.Stats`/`add`/`load_stats`/`init` (marshal.load: file-read + deserialize) and `dump_stats`;
  - `zipapp`, `modulefinder`, `pyclbr.readmodule*`, the `venv` writers and `ensurepip.bootstrap`;
  - `array.array.fromfile`/`tofile`, `typing.IO.writelines`, `binhex` and `_msi._Record.SetStream`.
- **Network (sink/net-outbound, 6):** `logging.handlers.SocketHandler`, `DatagramHandler`, `SysLogHandler`, `HTTPHandler` (sends the record `__dict__`) and `SMTPHandler` (STARTTLS through `ssl._create_stdlib_context`, which does not verify the server). Also `winreg.ConnectRegistry`.
- **Log writes (sink/log-write, 27):**
  - the module-level `logging.info/error/critical/exception/log/warn/fatal`, `Logger.warn`/`fatal` and the `LoggerAdapter` methods, completing the existing Logger set;
  - `syslog.syslog` and `warnings.warn_explicit`;
  - `pprint.pprint`/`pp`, following `builtins.print`;
  - `calendar.format`, and pydoc's `plain_pager`/`tty_pager`.
- **Command-line input (source/cli-arg, 8):** argparse `parse_args` and its three variants, `getopt.getopt`/`gnu_getopt`, and `optparse.OptionParser.largs`/`rargs`. `cmd.Cmd` is entrypoint/cli-main, `Cmd.cmdloop`/`stdin` are source/ipc and `Cmd.onecmd` is sink/reflection (`getattr(self, 'do_' + cmd)`). `msvcrt.getch` and its siblings are source/ipc.
- **Other labels:**
  - propagator/format: `string.Formatter.format`/`vformat` (field names resolved with `getattr`), `string.Template.substitute`, `locale.format_string`, `pprint.pformat`, `reprlib.repr`, `collections.UserString.format` and `venv.EnvBuilder.replace_variables` (`.bat` values are unquoted);
  - sanitizer/type-coerce: `decimal.Decimal`, `Context.create_decimal`, `fractions.Fraction` and `locale.atoi`/`atof`;
  - source/env: `locale.getdefaultlocale`, `winreg.ExpandEnvironmentStrings` and `pydoc.Doc.PYTHONDOCS`/`getdocloc`;
  - `operator.methodcaller`: sink/reflection, as `attrgetter`;
  - `statistics.NormalDist.samples`/`kde_random`: crypto/rng, "not cryptographically secure";
  - the winreg reads and writes: file-read and file-write (see judgement calls);
  - `_msi._Database.OpenView`: sink/sql; `_msi._View.Fetch`: source/database;
  - `nturl2path.url2pathname`: propagator/copy; `nturl2path.pathname2url`: sanitizer/encode-url.
- **Excluded, among others, with what was checked:**
  - `collections.namedtuple` (already excluded) and `dataclasses.make_dataclass`: both reject non-identifier field names before their `exec`, which was tested.
  - `gettext.c2py`/`GNUTranslations`: the plural expression is `exec`uted, but its tokenizer admits only `n`, integers and C operators, capped at 1,000 characters and depth 20.
  - `zoneinfo.ZoneInfo` and its siblings: `_validate_tzfile_path` rejects absolute keys, non-normalised keys and `..` escapes, and the C accelerator calls it too.
  - The time parsers (Go keeps `time.Parse` in its remainder, L1583).
  - `unittest.mock.patch` (it imports only on `start()`, and labelling it would mark every test function), `unittest.main`/`TestProgram`, `doctest.testmod` (module objects only), `pydoc.help`/`Helper` (as `builtins.help`, C64(3)), `typing.get_type_hints` and `annotationlib.get_annotations`.
  - `copy.deepcopy`, and the enum lookups.
  - `platform.uname`/`processor`: they run `uname -p` with fixed arguments, as `uuid.getnode`.

## Diff summary

- **`maps/python.yaml`:** entries went from 1,968 to 2,198 (2,439 labels), and exclusions from 16,847 to 20,198. `git diff --numstat` shows 3,692 lines added and 0 deleted: 3,581 data lines plus 111 module header comments (C67). `sf-implement` compared the parsed data: the new map is the old map plus the fragments, and no existing decision changed.
- **Generated:**
  - `rules/python/`: 2,439 rules (sink 1,241, source 654, propagator 160, sanitizer 103, config 103, crypto 99, entrypoint 76, guard 3), growing from 5,165,222 to 5,452,475 bytes;
  - `tests/python/generated/`;
  - `coverage/python-coverage.json`: 22,396 items, of which 2,198 are mapped, 20,198 excluded and **0 unreviewed** (100% reviewed; 642 of 642 packages done).
- `docs/plans/python-map/00-status.md`: the C50 deviation and the unnamed-module list.

## Witness (main agent)

```
unreviewed ids (whole surface)              -> 0   (build/coverage.py --list unreviewed | wc -l)
make check                                  -> exit 0; Ran 183 tests / OK (skipped=92); passed=70 failed=0 no-fixture=0
make oracle-test (sf-implement's run)       -> Ran 148 tests / OK (skipped=4); T46 2661 classes, 0 mismatches
make regress                                -> exit 0
  pip   1342 findings, 0 errors; recall 92.3%; points 1360, over-match 95 -> precision 93.0%
  borg  1460 findings, 0 errors; recall 93.7%; points 1466, over-match 164 -> precision 88.8%
  Go corpora: exit 0, no Go-visible file changed
oracle.tsv before/after                     -> pip and borg identical (cmp)
points before/after (slice 20's poi.jsonl saved at scan-results/slice21/before/)
  pip +2 (below), borg diff empty
source-sink                                 -> pip 18 functions (=, diff empty), borg 34 (=, diff empty)
scan time (SCAN_FILES=… /usr/bin/time -p tools/scan.sh corpus/<c> rules/python)
  pip   real 144.89 s (8.0% of SCAN_SECONDS 1800)    user 658.46 s   load 17–31
  borg  real 170.03 s (9.4% of SCAN_SECONDS 1800)    user 850.97 s   load 21–31
```

The corpora use none of the 3,581 ids decided here (`comm`: 0 and 0).

**Scan CPU fell while the rules grew.** The rules grew 12% (2,179 to 2,439) and the rule bytes 6%. Over the same step, user CPU fell on both corpora: pip from 728 s to 658 s (−10%), borg from 880 s to 851 s (−3%). Load was 17–31 here, against 36–53 in slice 20. This supports slice 20's second explanation, that user time inflates under CPU contention, over tkinter receiver reach. It also shows that user CPU is not load-independent either on this machine. The quiet-machine per-rule measurement stays **carried to slice 22**.

## New points read by hand (pip +2; both count as over-match)

**`src/pip/_internal/req/req_uninstall.py:635` (`remove`) and `:643` (`rollback`), `fh.writelines(...)` after `with open(self.file, "wb") as fh`, labelled `typing.IO.writelines` sink/file-write. The meaning is right; the id is not.** Each line rewrites a `.pth` file. The oracle says `io.IOBase.writelines`, and both lines already carried that point and an `io.TextIOBase.writelines` point, both file-write. The new entry adds a third file-write label to the same site, so the function lists do not change. Cause: the `open()` constructor branch reaches `typing.IO` even for a literal binary mode, the same way the existing `typing.IO.write` does (13 pip points). **Carried to slice 22** with the C76/C44 constructor limits: the `open()` constructor for `typing.IO` members could be restricted to non-literal modes (a C44 change, Gate 3).

## C54

Recall is at least 90% on both corpora. The new points are on an entry without `via: import`. `io.BufferedIOBase.read` and `logging.Logger.info` stay **carried by name to slice 22**. Slice 21 did not change `logging.Logger.info` (C67).

## Judgement calls to confirm

1. **`logging.basicConfig` is sink/file-write**, and it fires on every call, not only with `filename=` (the `builtins.open` trade-off). The network log handlers are labelled at the constructor.
2. **The winreg registry is labelled file-read/file-write**, because the vocabulary has no registry facet (hives are files). `ConnectRegistry` is net-outbound, and `ExpandEnvironmentStrings` is source/env.
3. **Test tooling:** `unittest.mock.patch`, `unittest.main` and `doctest.testmod` are excluded. `TestLoader.loadTestsFromName`/`discover`, the doctest runner and the file suites are code-eval.
4. **pydoc:** `doc`/`render_doc`/`writedoc` are code-eval, but `pydoc.help`/`Helper` stay excluded to match `builtins.help` (C64(3)), although `help('name')` imports the name.
5. **String-to-number parsers are sanitizer/type-coerce** (`Decimal`, `Fraction`, `locale.atoi`/`atof`), following `strconv` and C64(2), while the `datetime`/`time` parsers are excluded (`time.Parse` remainder).
6. **`annotationlib.ForwardRef.evaluate` and `typing.evaluate_forward_ref` are code-eval**, while `get_type_hints`/`get_annotations(eval_str=True)` are excluded (their strings come from source code).
7. **`gettext` catalogs:** `translation`/`install` are file-read, the per-string lookups are excluded (they would mark every `_()` call), and the plural-forms `exec` is excluded as allowlisted.
8. **`cmd.Cmd`** is entrypoint/cli-main and `Cmd.onecmd` is reflection. `getopt` is a source (cli-arg), not a propagator.
9. **`_dbm`/`_gdbm` `get`/`setdefault`/`keys`** are source/file-read, and `_msi._View.Fetch`/`_SummaryInformation.GetProperty` are source/database.
10. **`pprint.pformat`/`reprlib.repr` are propagator/format** (the `builtins.repr` precedent), and `pprint.pprint` is log-write.

## Limits

- The corpora cannot confirm this slice's labels (0 ids used). The two new pip points have the right meaning but the wrong id.
- `sf-implement` noted two rules that will rarely fire:
  - `argparse.ArgumentParser.fromfile_prefix_chars` matches only the attribute, while the feature is usually enabled through the constructor keyword;
  - `cmd.Cmd` matches only `cmd.Cmd(...)`, while programs subclass it. `http.server.BaseHTTPRequestHandler` already has the same shape.
- The `_tkinter` checks ran on Python 3.12, because the local 3.14 build has no `_tkinter`. The `binhex` checks ran on 3.9.
- Group F found that `pyclbr` does not import parent packages, which contradicts the packet's premise. It is labelled file-read, not code-eval.

## Carried to slice 22

- The `open()` constructor reaching `typing.IO` members for literal binary modes (above), together with the C76/C44 limits.
- C54 (`io.BufferedIOBase.read`, `logging.Logger.info`), the scan-cost step, and the other slice 15–20 carries.

## Review (sf-verification): VERIFIED

`sf-verification` marked all six promises held, and there was no blocking finding. It checked:
- 0 unreviewed on the whole surface (642 of 642 packages done). Its own derivation of the unnamed modules matches the `00-status.md` list, module for module and count for count.
- A fresh `make check` exits 0.
- The regress totals match the log.
- `cmp` shows both `oracle.tsv` files identical, source-sink is 18 and 34 before and after, and the point diff is pip +2 and borg 0. It read `req_uninstall.py` L617–644 and agrees with the reading above.
- The scan times and load averages match the logs.
- Only the row's files changed. A parsed-YAML comparison shows 0 old decisions changed, and the added items are exactly the combined fragments: 230 entries, 3,351 exclusions and 3,581 ids, each once.
- The C50 deviation's counts: 3,710 items, 3,399 unreviewed, `logging` 385.

It found two text discrepancies, both fixed before the commit, after which `make check` still exits 0:
- the `_msi._View` class exclusion reason still said "Execute and Fetch mapped";
- the `00-status.md` unnamed-module line gives unreviewed counts per module, which now says so.
