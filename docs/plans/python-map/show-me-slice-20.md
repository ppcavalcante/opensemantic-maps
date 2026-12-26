## Delivered

All 2,955 ids in slice 20's modules are now reviewed: 115 entries (126 labels) and 2,840 exclusions. `sf-implement` merged the four classifier fragments unchanged and made no generator, test or hand-fixture change. Signatures are unchanged; only map data and generated files moved.

```diff
 maps/python.yaml                 (git diff --numstat: 3,010 added, 0 deleted)
-entries 1,853   exclusions 14,007   rules 2,053
+entries 1,968   exclusions 16,847   rules 2,179
 coverage/python-coverage.json    (generated, 22,396 items)
-unreviewed ids in slice 20's modules 2,955
+unreviewed ids in slice 20's modules 0   (3,581 unreviewed overall; 84.0% reviewed)
```

- **Tcl evaluation is sink/code-eval**, verified on a live Python 3.12 `_tkinter`: `eval('exec echo hi')` ran echo; `exprstring('[set z 7] + 1')` ran `set`; `Tcl()` ran `~/.Tk.py`, and with HOME unset ran `./.Tk.py`. `ttk.Style.theme_create`/`theme_settings` too (an unquoted style key ran its command).
- **Interactive input is source/ipc** (tkinter `get`s and `ask*` dialogs, turtle, curses key reads, readline); **file effects** are sink/file-read or file-write; **audio headers** are sink/deserialize; **msilib table names** are sink/sql; `rlcompleter` is sink/reflection; `curses.putp` is sink/log-write; `getint`/`getdouble` are sanitizer/type-coerce (C64(2)).

## Proof

```
0 unreviewed ids   -> coverage            -> 0
rules self-test    -> make check          -> exit 0; passed=70 failed=0
oracle             -> make oracle-test    -> Ran 148 / OK; T46 0 mismatches (sf-implement)
recall/precision   -> make regress        -> exit 0; pip 92.3% / 93.2%, borg 93.7% / 88.8%
points unchanged   -> diff vs slice 19    -> pip and borg: diff empty
no new hit         -> source-sink         -> pip 18 (=), borg 34 (=)
Go untouched       -> regress Go corpora  -> exit 0, no Go-visible file changed
```

Reviews: **qa=VERIFIED** (`sf-verification`: all six promises held, no blocking finding; one load figure corrected to 36-51) and **fragment-check=OK**. Evidence limit: the corpora use 0 of the 2,955 ids, so they cannot confirm these labels.

**Scan CPU grew more than the rules.** User CPU: pip 603 s -> 728 s (+21%), borg 715 s -> 880 s (+23%), for +6% rules (2,053 -> 2,179). Cause not isolated: tkinter members reaching many receiver classes through C75, or user time inflating at load 36-53. Wall time: pip 201.4 s (11.2%), borg 314.2 s (17.5%) of `SCAN_SECONDS` 1800.

## Limits

- `Misc.send` could not be run (X11 only); its label rests on the source and the Tk documentation.
- Carried to slice 21: `_tkinter.TkappType.eval`/`call`/`expr*`/`evalfile` and `_msi._Database.OpenView`/`_msi._View.Execute` need the labels of their public counterparts.
- Carried to slice 22: turtle's import-time `./turtle.cfg` read and `__import__` via the `language=` key are not in the surface; measure per-rule scan cost on a quiet machine; C54 unchanged (`io.BufferedIOBase.read`, `logging.Logger.info`).

## Next

Slice 21, classified: the remaining 76 modules (3,244 items by the plan's count) - `logging`, `unittest`, `decimal`, `typing`, `optparse`, `collections`, `re`, `argparse`, `datetime` and the rest named in `### Slice 21 interfaces`. It also takes any module the surface holds but the plan does not name, listed in `00-status.md`, including the private `_tkinter` and `_msi` deferred here and those deferred from slice 17. Re-measured at start; above 3,500 it is split at its largest top-level module (C50). Slice 22 then completes the feature.

## Recommendation

Continue. There are 0 unreviewed ids in the slice, every check passed, points and source-sink are unchanged, and qa=VERIFIED. Confirm or change the seven judgement calls:
1. `tkinter.Tk` constructor excluded (it runs the profile, but would put a sink in every GUI program); `readprofile` and `Tcl()` carry code-eval.
2. `Tk.call` is code-eval, not reflection (the command can be `exec`, `source` or `eval`).
3. `IntVar`/`DoubleVar`/`BooleanVar`/`Scale.get` excluded; `askinteger`/`askfloat` and curses key reads are sources (D18.1).
4. String callbacks (`bind`/`command=` given Tcl text) stay excluded; `eval`/`call` are the evaluation points.
5. `rlcompleter` is reflection, not code-eval.
6. Audio openers carry deserialize even in write mode (as `tarfile.open`).
7. `register_shape`/`addshape` are file-read, although polygon calls also match.

Slices 1-20 are done, 21-22 open; Gates 1-4 approved. The judgement calls and options from earlier slices remain carried and unanswered.

Sources: evidence/slice-20.md; 04-slices.md (Slice 20 and 21 rows and interfaces); 00-status.md (slice 20 proof line); commits 74874ce, 32f35a9.

Continue to Slice 21 (classify the remaining modules), or what should change?
