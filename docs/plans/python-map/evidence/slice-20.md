# Slice 20: classified UI, terminal and media

Branch `python-map`, base `e6bb01f` (the slice 19 presentation commit).

**Size check (C50).** Counted the way C50 counts (named live modules), the slice holds 2,458 items on the committed surface. That is under 3,500, so the slice was not split. The ids classified are **2,955**, which includes the removed modules `msilib`, `ossaudiodev`, `audioop`, `aifc`, `sunau`, `sndhdr`, `imghdr`, `chunk` and `tkinter.tix`. The private `_tkinter` (37 ids) and `_msi` (24 ids) are named by no slice, so they go to slice 21, as `_csv` and the others did in slice 17.

**Method (as slices 13 and 15–19).**
- Four classifier subagents ran in parallel, and the main agent's check (`scan-results/slice20/check.py`) printed `ALL OK`.
- `sf-implement` merged the fragments unchanged. It is the implementation subagent the updated software-factory skill names.

| group | modules | ids | entries | labels | exclusions |
|---|---|---:|---:|---:|---:|
| A | tkinter core, filedialog, messagebox, simpledialog, commondialog, colorchooser, dialog, dnd, font, scrolledtext | 927 | 39 | 42 | 888 |
| B | tkinter.tix, tkinter.ttk, turtle | 630 | 18 | 18 | 612 |
| C | curses, termios, tty, readline, rlcompleter | 820 | 15 | 15 | 805 |
| D | wave, winsound, colorsys, ossaudiodev, audioop, aifc, sunau, sndhdr, imghdr, chunk, msilib | 578 | 43 | 51 | 535 |
| total | | 2,955 | 115 | 126 | 2,840 |

**What was mapped, with what the classifiers verified.**
- **Tcl evaluation is sink/code-eval** (`plugin.Open` precedent).
  - The mapped calls are `tkinter.Tk.eval`, `evalfile`, `expr*`, `call`, `readprofile`, `tkinter.Tcl`, `Misc.send`, and `tkinter.ttk.Style.theme_create`/`theme_settings`.
  - Group A ran these on the local Python 3.12 `_tkinter`:
    - `eval('exec echo hi')` ran echo;
    - `exprstring('[set z 7] + 1')` ran `set`;
    - `Tcl()` ran `~/.Tk.py` and sourced `~/.Tk.tcl`, and with HOME unset it ran `./.Tk.py` from the current directory;
    - `record` does not evaluate, so it is excluded.
  - Group B found that `ttk` builds a Tcl script from the settings dict without quoting style names, and a crafted key ran its command.
  - The `Tk` constructor itself is excluded. It does run the profile, but a label there would put a sink in every GUI program.
- **Interactive input is source/ipc, following `builtins.input` and `getpass`:**
  - tkinter: `Entry`/`Text`/`Spinbox`/`StringVar.get`, `clipboard_get`, `selection_get`, the `simpledialog.ask*` calls and the `filedialog.ask*` calls;
  - turtle: `textinput`/`numinput`;
  - curses: `getch`/`getkey`/`get_wch`/`getstr`/`getmouse` and `textpad.Textbox.edit`;
  - readline: `get_line_buffer`/`get_history_item`.
- **File effects by path are sink/file-read or sink/file-write:**
  - tkinter: `PhotoImage.read`/`write`, `Canvas.postscript`, `option_readfile`, and `filedialog.askopenfile(s)`/`asksaveasfile`;
  - turtle: `save`, `bgpic`, `register_shape` and `write_docstringdict`;
  - readline: the history and init files;
  - media and installer: the `wave`/`aifc`/`sunau` openers and frame I/O, `winsound.PlaySound`, and the `ossaudiodev` devices;
  - msilib: its database and cabinet files.
- **Parsing an audio header is sink/deserialize:** `wave.open`, `aifc.open`, `sunau.open` and their reader classes, following `image.Decode` and `tarfile.open`.
- **msilib table and stream names are pasted into SQL text, so these are sink/sql:** `msilib.add_data`, `add_stream`, `add_tables` and `Table.create`.
- **`rlcompleter.Completer.attr_matches`/`complete` are sink/reflection, not code-eval.** The classifier checked the source: `eval` only ever receives a dotted name, because of the regex `\w+(\.\w+)*`.
- **`curses.putp` is sink/log-write.** The drawing calls are excluded, because ncurses renders control characters as ^X (`curs_addch(3X)`).
- **`tkinter.getint`/`getdouble` and `Misc.getint`/`getdouble` are sanitizer/type-coerce (C64(2)).**
- **Registered callbacks are excluded, as in slice 16:** `bind`, `after`, `register`, `protocol`, the turtle `on*` handlers, and the readline hooks.

## Diff summary

- **`maps/python.yaml`:** entries went from 1,853 to 1,968 (2,179 labels), and exclusions from 14,007 to 16,847. `git diff --numstat` shows 3,010 lines added and 0 deleted (C67).
- **Generated:**
  - `rules/python/`: 2,179 rules (sink 1,052, source 615, propagator 143, config 103, crypto 97, sanitizer 93, entrypoint 73, guard 3), growing from 4,819,988 to 5,165,222 bytes;
  - `tests/python/generated/`;
  - `coverage/python-coverage.json`: 22,396 items, of which 1,968 are mapped, 16,847 excluded and 3,581 unreviewed (84.0% reviewed).
- `sf-implement` made no generator, test or hand-fixture change.

## Witness (main agent)

```
unreviewed ids in slice 20's modules       -> 0
make check                                  -> exit 0; Ran 183 tests / OK (skipped=92); passed=70 failed=0 no-fixture=0
make oracle-test (sf-implement's run)       -> Ran 148 tests / OK (skipped=4); T46 0 mismatches
make regress                                -> exit 0
  pip   1340 findings, 0 errors; recall 92.3%; points 1358, over-match 93 -> precision 93.2%
  borg  1460 findings, 0 errors; recall 93.7%; points 1466, over-match 164 -> precision 88.8%
  Go corpora: exit 0, no Go-visible file changed
points before/after (slice 19's poi.jsonl saved at scan-results/slice20/before/)
  pip and borg: diff empty
source-sink                                 -> pip 18 functions (=), borg 34 (=)
scan time (SCAN_FILES=… /usr/bin/time -p tools/scan.sh corpus/<c> rules/python)
  pip   real 201.38 s (11.2% of SCAN_SECONDS 1800)   user 727.66 s   load ~53
  borg  real 314.16 s (17.5% of SCAN_SECONDS 1800)   user 879.90 s   load ~36–51
```

The corpora use none of the 2,955 ids decided here (`comm`: 0 and 0).

**Scan CPU grew more than the rules.** User CPU rose from slice 19's 603 s to 728 s on pip (+21%) and from 715 s to 880 s on borg (+23%). The rules grew 6% (2,053 to 2,179) and the rule bytes 7%. The cause is **not isolated**. There are two candidates:
- the new tkinter member entries, which reach many receiver classes through C75 (`Misc` has dozens of widget subclasses);
- user time inflating under CPU contention, since load was 36–53.

Wall time is still at most 17.5% of `SCAN_SECONDS`. **Carried to slice 22:** measure per-rule cost once on a quiet machine (for example with `--time`) before the last big slice lands.

## C54

Unchanged. `io.BufferedIOBase.read` and `logging.Logger.info` stay carried to slice 22.

## New source-sink hits read by hand

There are none: the point lists are identical.

## Judgement calls to confirm

1. **The `tkinter.Tk` constructor is excluded**, although it runs `~/.<className>.py`, or `./.<className>.py` when HOME is unset. `readprofile` and `Tcl()` carry the code-eval label instead.
2. **`Tk.call` is code-eval, not reflection**, because the named Tcl command can be `exec`, `source` or `eval`.
3. **Numeric input:** `IntVar`/`DoubleVar`/`BooleanVar`/`Scale.get` are excluded, while `askinteger`/`askfloat` and the curses key reads are sources (D18.1).
4. **String callbacks** (a `bind`/`command=` given Tcl text) stay excluded. `eval`/`call` are the evaluation points.
5. **`rlcompleter` is reflection, not code-eval.**
6. **The audio openers carry deserialize even in write mode**, the same trade-off as `tarfile.open`.
7. **`register_shape`/`addshape` are file-read**, although polygon calls also match.

## Carried to slice 21 (private modules) and slice 22

- **Slice 21:** `_tkinter.TkappType.eval`/`call`/`expr*`/`evalfile` (reached by `root.tk.eval(...)`) and `_msi._Database.OpenView`/`_msi._View.Execute` (the SQL execution) need the same labels as their public counterparts here.
- **Slice 22, surface gaps:** importing turtle reads `./turtle.cfg` and can `__import__` a docstring module named by the `language=` key (`read_docstrings`). None of this is in the surface.
- **Slice 22:** the scan-cost step above.

## Limits

- The corpora cannot confirm this slice's labels (0 ids used).
- Group A could not run `Misc.send` (X11 only), so that label is based on the source and the Tk documentation.

## Review (sf-verification): VERIFIED

All six promises hold, and there was no blocking finding. Before the commit, `sf-verification` checked:
- the unreviewed count is 0 for the slice's modules;
- a fresh `make check` exits 0;
- the regress totals match the log, and both recall figures are at least 90%;
- `cmp` shows the pip and borg `poi.jsonl` and `oracle.tsv` identical to the baseline, and `compose.py` source-sink gives 18 before and after on pip and 34 on borg;
- the scan times match the log;
- the only changed files are the row's files;
- a YAML comparison against HEAD shows 0 old decisions changed, and the added entries and exclusions are exactly the combined fragments, with 2,955 distinct new ids.

It found one inaccuracy: the borg load average was 36–51, not 36–49. That is corrected above.
