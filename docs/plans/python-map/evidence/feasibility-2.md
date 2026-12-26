# Feasibility 2: recall re-measured on the mapped set (slice 8, T38)

Purpose: decide by the C60 rule whether Python proceeds to the shared layer. The rule is GO only when recall over the MAPPED entries of `entry-set-1.yaml` reaches at least 90% on pip AND on borg. That recall is measured on the engine, per entry, with hand rules in the approved C33/C62 shapes, and scored against the fixed oracle (slice 6) with recall.py's line-span rule and the Gate 3 Python `forms_for`. This file is evidence only. No product file was changed.

## Verdict

**Verdict: GO.** The C60 rule is GO only if TOTAL recall over mapped entries, after C48 pruning, is at least 90.0% on pip AND on borg. The measured recall is pip 92.7% (1228/1325) and borg 93.6% (1244/1329), so both corpora clear the bar. The script computes the verdict mechanically (`remeasure.py`, last line).

## Headline

```
pip mapped=92.7% members=83.0% excluded-rows=3548 (71.6%)
borg mapped=93.6% members=77.4% excluded-rows=3872 (72.6%)
```

| corpus | TOTAL (after C48) | before C48 | members only | excluded ids' rows / all oracle id rows |
|---|---:|---:|---:|---:|
| pip | 1228/1325 = 92.7% | 1252/1325 = 94.5% | 474/571 = 83.0% | 3548/4955 = 71.6% |
| borg | 1244/1329 = 93.6% | 1312/1329 = 98.7% | 271/350 = 77.4% | 3872/5330 = 72.6% |

C60 reports member-only recall beside the TOTAL but does not make it a criterion. It is below 90% on both corpora (the shortfall list is below).

## Commands (every number in this file)

1. Before computing anything, run the T37 check: `.venv/bin/python docs/plans/python-map/evidence/check-entry-set.py --since cbe54f3 --ids scan-results/slice7/entry-ids.txt`. The ids file's sha256 is `18d0077a54b1fc6e18ad3e2d7657bfa4e1a650b9aba6df985f6531d70842b74b`, the value the packet names. The check printed `ordering: pending (feasibility-2.md not committed)` and `T37 ok`, and exited 0. `git diff --quiet cbe54f3 -- docs/plans/python-map/evidence/entry-set-1.yaml` succeeded.
2. The full run is `.venv-oracle/bin/python docs/plans/python-map/evidence/remeasure.py --fresh`. It took 2:03.78 wall time (124 s by the script's clock) on the author's machine. A cached run without `--fresh` takes about 3 s. It exits 0 when every self-check holds. The run does the following:
   - Self-tests the scoring arithmetic and the C48 arithmetic against hand-computed examples.
   - Scans `remeasure-probes/fixture/` with the rules generated for the entries it names. All 31 `# EXPECT` lines must hold, or the script stops before the corpora.
   - Generates 445 rules (343 `main`, 102 `import`) for the 242 entries into `remeasure-probes/rules-1..7.yaml`.
   - Runs `corpus.py verify` and then `corpus.py files <c> --refused …` (pip 163 files, borg 108).
   - Runs the fixed oracle for linux, win32 and darwin, each under `tools/limit.py --seconds 1800` (slice 5's `run_oracle`), and merges the three with `LC_ALL=C sort -u`.
   - Scans each corpus once under `limit.py` with `../opengrep/bin/opengrep scan --json --taint-interfile --taint-interfile-depth=-1 --dataflow-traces --output-enclosing-context`, the 7 rule files, and explicit `corpus/<c>/<file>` arguments. There is no shell and no `--no-rewrite-rule-ids`. Every target is in `paths.scanned`, and the engine reported no errors.
   - Scores the points and prints the headline, the C48 table and the verdict.
   - Writes `scan-results/remeasure/tables.md`, which is the source of the tables below, and `scan-results/remeasure/summary.json`.
3. After writing this file, rerun the T37 check with the same command as step 1 (see the end of this file).

The oracle's `#count` lines (sites mypy did not resolve to an id, so none enters any figure) were:
- pip: `any` 740, `dunder` 64, `private-name` 12, `removed-module` 17;
- borg: `any` 2743, `dunder` 37, `private-name` 2.

## How the rules were written (the approved shapes, as applied)

One rule is written per (entry, mode, branch). The mode is `call` for function, class and method, `read` for a non-WRITE role, and `write` for `config`/`sink` (`WRITE_ROLES`). The branch is `import`, or `main` for every other shape. Each finding is tagged with its entry, mode and branch through the rule id.

- **Module-level function or class:** `S(...)` for every spelling S, meaning the id plus each `aliases=` entry (C43). A bare builtin spelling becomes the C62(1) two-branch shape. One branch is inside `class $K:`, with only `pattern-not-inside: from $M import N`. The other is outside any class, with that clause and `pattern-not-inside: def N(...): ... / ...`.
- **Variable or alias:** `S` for a read and `S = $V` for a WRITE role, over every spelling.
- **Member `m` of `T` (method, attribute, property):** the expression is `$X.m(...)`, `$X.m` or `$X.m = $V`.
  - `ctor`: the constructors are `Surface.ctors(T)`. These are every function, class or method whose `returns=` names `T` or a public subclass, plus those classes (C44). The script found 0 constructors of any other kind. A function or class constructor gives `$X.m` inside `$X = C(...) / ...` or `with C(...) as $X:` for every spelling of `C`, plus the chained `C(...).m`. A bare builtin constructor (`open`) goes through the C62(1) two-branch shape. A method constructor is written `$R.n(...)` in the same three forms and carries `pattern-inside: import <module of the ctor> ...`.
  - `typed`: `metavariable-type` with `T` and each public subclass. A `builtins` owner is written by its short name (C62(2)).
  - C62(4): `S.m` for every spelling S of every public variable, attribute or property whose `type=` names `T` or a public subclass (`os.environ.get(...)`). It also adds `S.m` for every spelling of `T` (the class object).
  - C62(3): `"...".m(...)` for the mapped `builtins.str` members (`format`, `format_map`).
  - `import`: only for the 102 entries with `via: import`. It is `$X.m`, plus a `pattern-either` of `pattern-inside: import G / ...` over `Surface.guards(T)`, which is the owner's module plus its public subclasses' modules.
  - A read-role attribute or property is wrapped like Go's `not_assigned` (03-program-design.md). The wrapper excludes `$GX.m = $GV` and restores reads on its right-hand side through `metavariable-pattern` on `$GR`.

Where the approved text left a choice open, the script makes the following choices. None of them adds a shape.

1. **Rules are split into pieces of at most 60 alternatives.** The first full run had one engine error: `Timeout when running …e18cm on corpus/borg/src/borg/helpers/parseformat.py`. That rule is `builtins.str.format` main, 2,518 alternatives before spelling expansion, because `str` has 1,160 constructors, 1,495 public typed holders and 10 typed classes (`Surface` on the committed surface). A timeout silently drops that rule's points on the file. So each rule's `pattern-either` is split across several rule ids that carry the same (entry, mode, branch). The union of alternatives is unchanged, and the engine reported no errors afterwards. Before the split, borg measured 93.2% (1239/1329) with the error. After it, borg measured 93.6% (1244/1329). pip was unchanged. This is a finding for slice 10 (`lang/python.py`): a generator that emits one rule per entry has to split large entries too.
2. **`builtins` guards are written literally.** A `builtins` method constructor of `str`, such as `str.lower`, and the `import` branch of `str.format`/`format_map` carry `import builtins`. Almost no code writes that import, so those branches almost never fire. C44 says "its module's import guard". `name_hits` treats `builtins` as always imported. The engine rule has no equivalent.
3. **`M.T.m` is emitted for every member.** The surface does not mark classmethods, staticmethods or class attributes, so the class-object branch is emitted for all of them. It only adds points where code calls through the class.
4. **"Public" means no dotted segment starting with `_`, except dunders.** This test applies to subclasses and typed holders. Constructors are not filtered, as C44 states.
5. **Scoring follows recall.py.** Rows are counted per label, so a two-label entry counts its rows twice. Counted once instead, the figures are pip 1200/1295 = 92.7% and borg 1229/1302 = 94.4%. Name groups are applied as recall.py applies them. They changed nothing: without them the figures are pip 1228/1325 and borg 1244/1329.
6. **C48 correctness uses the entry's own sites.** An `import` point is correct when a site of its entry, or of its name group, with one of the label's forms, lies within its line span. This is recall.py's over-match test.
7. **The rule files are JSON.** JSON is valid YAML, and `.venv-oracle` has no PyYAML. `entry-set-1.yaml` is read through the repo `.venv`'s PyYAML.

## Validation fixture (before the full run)

`remeasure-probes/fixture/` holds 31 `# EXPECT` lines, and all 31 hold. They cover:
- a qualified alias (`os.path.join` → `posixpath.join`);
- a bare builtin at module level, inside a method named `open`, in a class with bases, and under a module-level `def open` (no match);
- variable read, variable write, and a non-write that must not match;
- `ctor` by assignment, by `with`, chained, through the builtin `open`, and through a method constructor with its guard (`tf.getmember(n)` → `TarInfo.name`);
- `typed`, both qualified and from-imported, and for a `str` short name;
- the `str` literal branch;
- the `os.environ.get` holder branch and the `pathlib.Path.mkdir` class-object branch;
- an untyped receiver that must not match;
- the `import` branch, both guarded and unguarded;
- a read attribute's own assignment (no match) and its RHS-restore (match);
- a write attribute through `import`;
- the two-way imports in `version_import.py` and `fallback_import.py`, with the single import in `single_import.py` as the control, below.

The engine finding is a qualified pattern defeated by a two-way import. borg `src/borg/archiver/tar_cmds.py:10-13` binds `zstd` in a version-conditional import: `from compression import zstd` when `sys.version_info >= (3, 14)`, and `from backports import zstd` otherwise. With that import, `zstd.ZstdFile(stream, "rb")` (line 325) does not match `compression.zstd.ZstdFile(...)`. The oracle resolves the site to `compression.zstd.ZstdFile`. The fixture measures three cases:
- `version_import.py`, borg's exact form: NO-MATCH;
- `fallback_import.py`, the same pair as try/except: NO-MATCH;
- `single_import.py`, one `from compression import zstd`: MATCH.

The finding accounts for all 6 misses of `compression.zstd.ZstdFile` on borg.

## Read by hand

Each site below was read in `corpus/<c>/` with its surrounding lines, not only the line quoted.

### Missed sites (13)

| corpus | file:line | source line | entry | why the approved shapes miss it |
|---|---|---|---|---|
| pip | src/pip/_internal/commands/cache.py:91 | `logger.info(options.cache_dir)` | `logging.Logger.info` | `logger = getLogger(__name__)` (line 13) is pip's own `getLogger` (`utils/_log.py:26`, `cast(VerboseLogger, logging.getLogger(name))`), not a stdlib constructor. The name has no annotation. The `import` branch was pruned by C48 (borg precision 61.5%). |
| pip | src/pip/_internal/commands/install.py:788 | `logger.debug("Non-user install by explicit request")` | `logging.Logger.debug` | Same binding (`install.py:69`). `import` was pruned (borg 15.4%) |
| pip | src/pip/_internal/cli/spinners.py:56 | `self._file.write(" " * get_indentation() + …)` | `typing.IO.write` | An attribute receiver (`self._file = file`, line 50). No ctor or typed shape reaches it |
| pip | src/pip/_internal/commands/completion.py:128 | `COMPLETION_SCRIPTS.get(options.shell, "").format(prog=get_prog())` | `builtins.str.format` | The receiver is a `dict.get` result. `dict.get` is generic and has no `returns=builtins.str` |
| pip | src/pip/_internal/cache.py:201 | `origin_direct_url_path.read_text(encoding="utf-8")` | `pathlib.Path.read_text` | Bound by `Path(...).parent / ORIGIN_JSON_NAME` (line 197), an operator result, so no constructor shape applies |
| pip | src/pip/_internal/operations/install/wheel.py:132 | `parent_dir = dest_path.parent.resolve()` | `pathlib.Path.resolve` | The receiver is the `.parent` property of a ctor-bound name, and no shape chains through a property |
| borg | src/borg/archive.py:476 | `self.buffer.write(self.packer.pack(item.as_dict()))` | `io.BufferedIOBase.write` | A self attribute (`self.buffer = BytesIO()`, line 468). `import` was pruned (borg 52.4%) |
| borg | src/borg/legacy/repository.py:1522 | `crc, size, tag = self.header_fmt.unpack(d[: self.header_fmt.size])` | `struct.Struct.unpack` | A class attribute (`header_fmt = struct.Struct("<IIB")`, line 1230) read through `self`. `import` was pruned (borg 70.0%), which accounts for 14 of the entry's 18 borg misses |
| borg | src/borg/fslocking.py:149 | `with temp_unique_name.open("wb"):` | `pathlib.Path.open` | Bound by `Path(temp_path) / unique_base_name`, an operator result |
| borg | src/borg/archiver/tar_cmds.py:325 | `zstream = zstd.ZstdFile(stream, "rb")` | `compression.zstd.ZstdFile` | The version-conditional import (lines 10-13: `compression` on 3.14+, `backports` otherwise), measured in the fixture |
| borg | src/borg/helpers/misc.py:172 | `return super().read(n)` | `io.TextIOBase.read` | `super()` inside `ErrorIgnoringTextIOWrapper(io.TextIOWrapper)` (line 168) |
| borg | src/borg/cockpit/runner.py:53 | `read_stream(self.process.stdout, "stdout"), read_stream(self.process.stderr, "stderr")` | `asyncio.subprocess.Process.stdout` / `.stderr` | A self attribute assigned from `await asyncio.create_subprocess_exec(` (line 42). The `await` hides the constructor from the `$X = C(...)` shape |
| borg | src/borg/helpers/argparsing.py:162 | `(regex.match(message) for regex in MISSING_REQUIRED_RES)` | `re.Pattern.match` | A loop variable over a tuple of `re.compile(...)` (lines 112-114) |

Every miss read here is a receiver form that the approved shapes do not claim to reach: attribute, self or super, operator or generic results, loop variables and `await`. The exception is the two-way import, which is an engine limit of the qualified shape. None of these misses is a scoring artefact.

### Matched sites (12)

| corpus | file:line | source line | entry | branch that matched |
|---|---|---|---|---|
| pip | src/pip/_internal/operations/install/wheel.py:735 | `writer.writerows(_normalized_outrows(rows))` | `_csv.Writer.writerows` | main (`ctor`: `writer = csv.writer(cast("IO[str]", record_file))`, line 734). A real CSV write |
| pip | src/pip/_internal/operations/check.py:134 | `map(parse_tag, Parser().parsestr(wheel_file).get_all("Tag", []))` | `email.parser.Parser.parsestr` | main (the chained ctor) and import |
| pip | src/pip/_internal/utils/misc.py:112 | `source = pathlib.Path(pip_location).resolve().parent` | `pathlib.Path.resolve` | main (the chained ctor) |
| pip | src/pip/_internal/operations/build/build_tracker.py:44 | `root = os.environ.get("PIP_BUILD_TRACKER")` | `os._Environ.get` | main (the C62(4) holder `os.environ`) |
| pip | src/pip/_internal/operations/install/wheel.py:179 | `msg_lines.append(last_line_fmt.format("this directory"))` | `builtins.str.format` | main. `last_line_fmt` is a string literal (lines 174-177), and two chunks matched: the `typed` one (`e18cm14`) and the one holding the literal branch (`e18cm41`). The engine infers the literal's type and propagates it |
| pip | src/pip/_internal/utils/misc.py:282 | `return input(message)` | `builtins.input` | main (the bare-builtin two-branch shape) |
| borg | src/borg/webdav.py:468 | `query = self.path.partition("?")[2]` | `http.server.BaseHTTPRequestHandler.path` | import (`WebDAVHandler(BaseHTTPRequestHandler)`, line 383; `from http.server import …`, line 22). The inbound request path |
| borg | src/borg/webdav.py:666 | `self.send_header("Content-Range", f"bytes */{res.size}")` | `http.server.BaseHTTPRequestHandler.send_header` | import. C48 passes it at 28 points with 100% precision, and it is the only branch that reaches `self.` in a handler subclass |
| borg | src/borg/helpers/fs.py:490 | `fd.truncate()` | `io.BufferedRandom.truncate` | main (`ctor` through `with open(path, "r+b") as fd:`, line 489, with the builtin `open` in the two-branch shape) |
| borg | src/borg/cache.py:1093 | `content_size = int.from_bytes(f.read(8), "little")` | `io.BufferedIOBase.read` | main (`ctor`: `with io.BytesIO(...) as f`, line 1091; `BytesIO` is a public subclass) |
| borg | src/borg/logger.py:202 | `logging.config.fileConfig(f)` | `logging.config.fileConfig` | main (qualified) |
| borg | src/borg/archiver/repo_list_cmd.py:148 | `help="…; " "valid keys are: {}; default is to not group".format(", ".join(AI_GROUP_BY_KEYS))` | `builtins.str.format` | main (the C62(3) literal branch). The point spans lines 148-149, and the oracle row is at 148 |

Every matched site read here is the entry's own operation at the oracle's line. The main branch as a whole puts 96.8% (pip, 1176/1215) and 95.7% (borg, 1194/1248) of its points on a site of their own entry. That figure is information from the same run, not a criterion.

## C48: the precision floor on the `import` branch

C48 requires an `import` branch to reach at least 90% precision on every corpus where it produces 10 or more points. A branch below that is pruned on every corpus. 29 of the 102 `via: import` entries produce 10 or more `import` points on at least one corpus. Of those, 25 fail and are pruned, and 4 pass. The remaining 73 produce fewer than 10 on both corpora, so the floor does not apply to them; their counts are in the full list at the end.

The "recall lost" column works as follows. For a FAIL entry, it is the entry's own rows matched before pruning and not after, with every FAIL entry pruned. For a pass entry, it is the cost if only that entry were pruned. Name groups make the joint cost larger than the sum of the single costs. The joint cost is pip 1252 → 1228 (−24) and borg 1312 → 1244 (−68). The per-entry column below adds up to exactly those totals.

```
  entry                                                  pip pts   pip prec  borg pts  borg prec  floor  recall lost
  configparser.RawConfigParser.read                            3     100.0%        25       0.0%  FAIL   pip -0/6, borg -0/0
  http.server.BaseHTTPRequestHandler.send_error                0          -        12     100.0%  pass   pip -0/0, borg -12/12 (if pruned)
  http.server.BaseHTTPRequestHandler.send_header               0          -        28     100.0%  pass   pip -0/0, borg -28/28 (if pruned)
  importlib.metadata.Distribution.metadata                    16       6.2%         0          -  FAIL   pip -1/1, borg -0/0
  io.BufferedIOBase.read                                       4      25.0%        35      14.3%  FAIL   pip -0/4, borg -1/13
  io.BufferedIOBase.write                                      6      33.3%        42      52.4%  FAIL   pip -0/0, borg -9/12
  io.BufferedWriter.write                                      0          -        35      42.9%  FAIL   pip -0/2, borg -2/7
  io.TextIOBase.read                                           1       0.0%        34      11.8%  FAIL   pip -0/5, borg -1/5
  io.TextIOBase.write                                          0          -        35      42.9%  FAIL   pip -0/2, borg -1/10
  logging.Logger.critical                                     18     100.0%         1       0.0%  pass   pip -1/19, borg -0/0 (if pruned)
  logging.Logger.debug                                        77     100.0%        13      15.4%  FAIL   pip -0/96, borg -0/2
  logging.Logger.error                                        20      70.0%         4      75.0%  FAIL   pip -1/21, borg -1/3
  logging.Logger.info                                         55      98.2%        26      61.5%  FAIL   pip -0/81, borg -6/18
  logging.Logger.warning                                      87      98.9%        13      46.2%  FAIL   pip -1/94, borg -1/6
  optparse.OptionParser.values                                28      60.7%         0          -  FAIL   pip -1/17, borg -0/0
  os._Environ.copy                                            12      25.0%         1     100.0%  FAIL   pip -0/3, borg -0/1
  os._Environ.get                                             65      27.7%       249      32.1%  FAIL   pip -0/18, borg -0/82
  os._Environ.pop                                             10      20.0%        31       0.0%  FAIL   pip -0/2, borg -0/0
  pathlib.Path.open                                            3      33.3%        28      35.7%  FAIL   pip -1/1, borg -8/10
  pathlib.Path.read_text                                      11      27.3%         0          -  FAIL   pip -4/6, borg -0/0
  pathlib.Path.replace                                        13       0.0%         7      14.3%  FAIL   pip -0/0, borg -0/1
  pathlib.Path.resolve                                        10      80.0%         0          -  FAIL   pip -2/8, borg -0/0
  pathlib.Path.unlink                                          3       0.0%        14      57.1%  FAIL   pip -0/1, borg -5/8
  pathlib.PurePath.name                                       42      14.3%        54      16.7%  FAIL   pip -2/6, borg -6/9
  re.Pattern.match                                            17      58.8%        14      64.3%  FAIL   pip -1/10, borg -9/9
  re.Pattern.search                                           11      90.9%         5      60.0%  pass   pip -4/10, borg -1/3 (if pruned)
  struct.Struct.unpack                                         0          -        10      70.0%  FAIL   pip -0/0, borg -14/18
  typing.IO.read                                              11       9.1%        43       4.7%  FAIL   pip -0/1, borg -2/2
  typing.IO.write                                             17      64.7%        44       6.8%  FAIL   pip -10/20, borg -2/8
```

Some `logging.Logger` entries are pruned by one corpus although they are precise on the other. `logging.Logger.debug` is 100% on pip and 15.4% on borg; `logging.Logger.info` is 98.2% on pip and 61.5% on borg. C48 prunes an entry on every corpus when it fails on any one, so pip loses rows it had matched precisely. This is the C48 rule as written.

## Member-only recall and its shortfall

Member-only recall is pip 474/571 = 83.0% and borg 271/350 = 77.4%. C60 reports it and does not make it a criterion. The receiver forms of the misses come from the oracle's `--receiver-forms` output in the same run. Almost every miss is a receiver form that the approved shapes do not claim: `self`, `attribute` or `local-other`.

## Excluded rows

The excluded ids' oracle rows are 3548 of 4955 oracle id rows on pip (71.6%) and 3872 of 5330 on borg (72.6%). Every oracle id on both corpora is either mapped or excluded, and the script checks that (0 unclassified ids).

## Limitations

- **The approved Python form mapping leaves some rows of mapped ids out of the denominator, and the red-team's faithful re-score keeps GO.**
  - 112 pip and 156 borg rows fall out. 88 and 120 of them are `value` rows: function or class values such as `isinstance(x, str)`, `tuple[int, int]` and `map(str, …)`. Those are invisible to patterns, as Go reports them, and are not uses. The rest are calls through variable-kind ids and reads of WRITE-role variables and attributes, which the approved mapping scores only as writes.
  - **The faithful re-score** (red-team, slice 8). Variables score `ref` and `call` (Go's recall.py L37–38), plus `write` in a WRITE role. WRITE-role attributes whose effect is a read (`wfile`, `Popen.stdin`) also score `ref`. `value` rows stay out. The corrected read/call rules for the 9 affected entries were scanned with the pinned engine. Result: **pip 1242/1339 = 92.8%, borg 1272/1358 = 93.7%**. Counting os.path twin rows once per line gives 92.1% and 93.5%. GO holds under every defensible reading.
  - The earlier "all rows" figure (85.9% / 84.6%) is not a valid bound. It counted the `value` rows, and it scored call and read rows against rules written only as `S = $V`.
  - **Design gap this exposes (carried, before slice 10):** under the approved mapping and `matching`, a WRITE-role variable such as `shutil.rmtree` or `tarfile.open` is matched only as an assignment, so the map would never report `shutil.rmtree(p)`. A Gate 3 amendment must give `variable`/`alias` the forms `{ref, call}` (+`{write}` in a WRITE role), with `matching` emitting `M.N` (+`M.N = $V`); and give a WRITE-role attribute/property `{write, ref}`, with both shapes. It changes no decision in entry-set-1.yaml.
- **Untyped sites are not in any figure.** The oracle's `any` count (pip 740, borg 2743) covers sites mypy could not type, so no id row exists for them.
- **The evidence is two corpora.** C48 was judged only where an entry has 10 or more `import` points, which is 29 of the 102 entries. For the other 73 the floor is untested.
- **Shape coverage and precision checks are partial.**
  - The fixture validates each shape once, not each constructor or each spelling.
  - Main-branch precision (96.8% and 95.7%) was measured, but its over-matches were not read one by one.
  - The Go-style `not_assigned` restore branch cannot carry the `ctor` branches' `pattern-inside` context into `metavariable-pattern`. So a read on the right-hand side of an assignment to the same attribute is restored only for context-free branches: `typed`, qualified holders, chained ctor and `import`.
- **Some approved shapes lose real sites:**
  - the two-way import (`if`/`else` or try/except), which cost 6 borg rows: the engine binds a doubly-imported name to its LAST import (red-team probe: `backports.zstd.ZstdFile(...)` matches, `compression.zstd.ZstdFile(...)` does not), so neither branch order is safe for slice 10;
  - (implementer choice pending design, not an approved shape) the literal `import builtins` guard, which leaves the `str.format` import branch and the builtin method constructors inert, costing at most 4 `str.format` rows per corpus. Slice 10 needs a C-row: builtins-owned members get no `import` branch;
  - the engine's per-rule timeout, which the chunking avoided here and which `lang/python.py` has to avoid as well.
- **These rules are evidence, not the product generator.** Slice 10's `lang/python.py` may produce different points, and slice 11's recall is the product measure.
- **No TDD log file was written.** The packet limits the files this slice may create to three, so `tdd-slice-8.md` does not exist. The tdd lines are in the slice return.

## T37 after writing this file

`.venv/bin/python docs/plans/python-map/evidence/check-entry-set.py --since cbe54f3 --ids scan-results/slice7/entry-ids.txt` still prints `ordering: pending (feasibility-2.md not committed)` and `T37 ok`, because this file is not committed yet. The main agent commits it and runs the check again.

## Per-entry recall (every mapped entry, sorted by missed rows)

Rows, matched and recall are after C48 pruning, per corpus. A multi-label entry's rows are counted once per label, as recall.py counts them.

| entry | kind | pip rows | pip matched | pip recall | borg rows | borg matched | borg recall | missed |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `logging.Logger.info` (C48 pruned) | method | 81 | 54 | 67% | 18 | 12 | 67% | 33 |
| `logging.Logger.debug` (C48 pruned) | method | 96 | 77 | 80% | 2 | 2 | 100% | 19 |
| `struct.Struct.unpack` (C48 pruned) | method | 0 | 0 | - | 18 | 0 | 0% | 18 |
| `typing.IO.write` (C48 pruned) | method | 20 | 9 | 45% | 8 | 6 | 75% | 13 |
| `logging.Logger.warning` (C48 pruned) | method | 94 | 85 | 90% | 6 | 5 | 83% | 10 |
| `re.Pattern.match` (C48 pruned) | method | 10 | 9 | 90% | 9 | 0 | 0% | 10 |
| `io.BufferedIOBase.write` (C48 pruned) | method | 0 | 0 | - | 12 | 3 | 25% | 9 |
| `logging.Logger.error` (C48 pruned) | method | 21 | 13 | 62% | 3 | 2 | 67% | 9 |
| `pathlib.Path.open` (C48 pruned) | method | 1 | 0 | 0% | 10 | 2 | 20% | 9 |
| `builtins.str.format` | method | 48 | 44 | 92% | 31 | 27 | 87% | 8 |
| `pathlib.PurePath.name` (C48 pruned) | property | 6 | 4 | 67% | 9 | 3 | 33% | 8 |
| `compression.zstd.ZstdFile` | class | 0 | 0 | - | 6 | 0 | 0% | 6 |
| `pathlib.Path.unlink` (C48 pruned) | method | 1 | 0 | 0% | 8 | 3 | 38% | 6 |
| `pathlib.Path.read_text` (C48 pruned) | method | 6 | 2 | 33% | 0 | 0 | - | 4 |
| `io.BufferedWriter.write` (C48 pruned) | method | 2 | 2 | 100% | 7 | 5 | 71% | 2 |
| `pathlib.Path.resolve` (C48 pruned) | method | 8 | 6 | 75% | 0 | 0 | - | 2 |
| `typing.IO.read` (C48 pruned) | method | 1 | 1 | 100% | 2 | 0 | 0% | 2 |
| `asyncio.subprocess.Process.stderr` | attribute | 0 | 0 | - | 1 | 0 | 0% | 1 |
| `asyncio.subprocess.Process.stdout` | attribute | 0 | 0 | - | 1 | 0 | 0% | 1 |
| `builtins.str.format_map` | method | 0 | 0 | - | 2 | 1 | 50% | 1 |
| `importlib.metadata.Distribution.metadata` (C48 pruned) | property | 1 | 0 | 0% | 0 | 0 | - | 1 |
| `importlib.resources.abc.Traversable.open` | method | 1 | 0 | 0% | 0 | 0 | - | 1 |
| `io.BufferedIOBase.read` (C48 pruned) | method | 4 | 4 | 100% | 13 | 12 | 92% | 1 |
| `io.TextIOBase.read` (C48 pruned) | method | 5 | 5 | 100% | 5 | 4 | 80% | 1 |
| `io.TextIOBase.write` (C48 pruned) | method | 2 | 2 | 100% | 10 | 9 | 90% | 1 |
| `logging.Logger.critical` | method | 19 | 18 | 95% | 0 | 0 | - | 1 |
| `logging.Logger.exception` | method | 4 | 3 | 75% | 0 | 0 | - | 1 |
| `optparse.OptionParser.parse_args` | method | 3 | 2 | 67% | 0 | 0 | - | 1 |
| `optparse.OptionParser.values` (C48 pruned) | attribute | 17 | 16 | 94% | 0 | 0 | - | 1 |
| `pathlib.Path.iterdir` | method | 3 | 2 | 67% | 5 | 5 | 100% | 1 |
| `pathlib.Path.rmdir` | method | 1 | 0 | 0% | 3 | 3 | 100% | 1 |
| `_csv.Writer.writerows` | method | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `asyncio.subprocess.create_subprocess_exec` | function | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `base64.b64decode` | function | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `binascii.a2b_base64` | function | 0 | 0 | - | 4 | 4 | 100% | 0 |
| `binascii.unhexlify` | function | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `builtins.float` | class | 1 | 1 | 100% | 10 | 10 | 100% | 0 |
| `builtins.getattr` | function | 40 | 40 | 100% | 110 | 110 | 100% | 0 |
| `builtins.globals` | function | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `builtins.hasattr` | function | 16 | 16 | 100% | 27 | 27 | 100% | 0 |
| `builtins.input` | function | 2 | 2 | 100% | 2 | 2 | 100% | 0 |
| `builtins.int` | class | 20 | 20 | 100% | 79 | 79 | 100% | 0 |
| `builtins.open` | function | 35 | 35 | 100% | 36 | 36 | 100% | 0 |
| `builtins.print` | function | 8 | 8 | 100% | 136 | 136 | 100% | 0 |
| `builtins.repr` | function | 1 | 1 | 100% | 1 | 1 | 100% | 0 |
| `builtins.setattr` | function | 2 | 2 | 100% | 11 | 11 | 100% | 0 |
| `builtins.str` | class | 137 | 137 | 100% | 127 | 127 | 100% | 0 |
| `builtins.vars` | function | 1 | 1 | 100% | 2 | 2 | 100% | 0 |
| `compileall.compile_file` | function | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `configparser.RawConfigParser.read` (C48 pruned) | method | 6 | 6 | 100% | 0 | 0 | - | 0 |
| `csv.reader` | function | 2 | 2 | 100% | 0 | 0 | - | 0 |
| `ctypes.CDLL` | class | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `ctypes.c_char_p` | class | 0 | 0 | - | 0 | 0 | - | 0 |
| `email.feedparser.FeedParser.feed` | method | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `email.parser.Parser.parsestr` | method | 3 | 3 | 100% | 0 | 0 | - | 0 |
| `getpass.getpass` | function | 1 | 1 | 100% | 1 | 1 | 100% | 0 |
| `getpass.getuser` | function | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `hashlib.new` | function | 2 | 2 | 100% | 2 | 2 | 100% | 0 |
| `hashlib.pbkdf2_hmac` | function | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `hashlib.sha224` | function | 3 | 3 | 100% | 0 | 0 | - | 0 |
| `hashlib.sha256` | function | 1 | 1 | 100% | 9 | 9 | 100% | 0 |
| `hmac.compare_digest` | function | 0 | 0 | - | 5 | 5 | 100% | 0 |
| `hmac.new` | function | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `html.escape` | function | 0 | 0 | - | 5 | 5 | 100% | 0 |
| `html.parser.HTMLParser.feed` | method | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `http.server.BaseHTTPRequestHandler` | class | 0 | 0 | - | 0 | 0 | - | 0 |
| `http.server.BaseHTTPRequestHandler.address_string` | method | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `http.server.BaseHTTPRequestHandler.headers` | attribute | 0 | 0 | - | 6 | 6 | 100% | 0 |
| `http.server.BaseHTTPRequestHandler.path` | attribute | 0 | 0 | - | 3 | 3 | 100% | 0 |
| `http.server.BaseHTTPRequestHandler.requestline` | attribute | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `http.server.BaseHTTPRequestHandler.send_error` | method | 0 | 0 | - | 12 | 12 | 100% | 0 |
| `http.server.BaseHTTPRequestHandler.send_header` | method | 0 | 0 | - | 28 | 28 | 100% | 0 |
| `http.server.ThreadingHTTPServer` | class | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `importlib.import_module` | function | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `importlib.metadata.Distribution.at` | method | 2 | 2 | 100% | 0 | 0 | - | 0 |
| `importlib.metadata.Distribution.entry_points` | property | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `importlib.metadata.Distribution.read_text` | method | 4 | 4 | 100% | 0 | 0 | - | 0 |
| `importlib.metadata.Distribution.version` | property | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `io.BufferedRandom.truncate` | method | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `io.BufferedWriter.truncate` | method | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `io.IOBase.readline` | method | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `io.IOBase.readlines` | method | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `io.IOBase.truncate` | method | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `io.IOBase.writelines` | method | 2 | 2 | 100% | 0 | 0 | - | 0 |
| `io.TextIOWrapper.readline` | method | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `json.dump` | function | 1 | 1 | 100% | 2 | 2 | 100% | 0 |
| `json.dumps` | function | 6 | 6 | 100% | 15 | 15 | 100% | 0 |
| `json.load` | function | 2 | 2 | 100% | 4 | 4 | 100% | 0 |
| `json.loads` | function | 6 | 6 | 100% | 6 | 6 | 100% | 0 |
| `logging.Logger.handle` | method | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `logging.Logger.log` | method | 3 | 3 | 100% | 0 | 0 | - | 0 |
| `logging.config.dictConfig` | function | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `logging.config.fileConfig` | function | 0 | 0 | - | 2 | 2 | 100% | 0 |
| `logging.debug` | function | 0 | 0 | - | 4 | 4 | 100% | 0 |
| `logging.handlers.RotatingFileHandler` | class | 0 | 0 | - | 0 | 0 | - | 0 |
| `logging.warning` | function | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `marshal.dump` | function | 0 | 0 | - | 2 | 2 | 100% | 0 |
| `mmap.mmap` | class | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `ntpath.join` | function | 102 | 102 | 100% | 39 | 39 | 100% | 0 |
| `ntpath.realpath` | function | 7 | 7 | 100% | 6 | 6 | 100% | 0 |
| `operator.attrgetter` | class | 1 | 1 | 100% | 2 | 2 | 100% | 0 |
| `os._Environ.copy` (C48 pruned) | method | 3 | 3 | 100% | 1 | 1 | 100% | 0 |
| `os._Environ.get` (C48 pruned) | method | 18 | 18 | 100% | 82 | 82 | 100% | 0 |
| `os._Environ.pop` (C48 pruned) | method | 2 | 2 | 100% | 0 | 0 | - | 0 |
| `os.access` | function | 3 | 3 | 100% | 2 | 2 | 100% | 0 |
| `os.chmod` | function | 5 | 5 | 100% | 2 | 2 | 100% | 0 |
| `os.chown` | function | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `os.environ` | variable | 42 | 42 | 100% | 91 | 91 | 100% | 0 |
| `os.fchmod` | function | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `os.fchown` | function | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `os.fork` | function | 0 | 0 | - | 2 | 2 | 100% | 0 |
| `os.getenv` | function | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `os.link` | function | 0 | 0 | - | 3 | 3 | 100% | 0 |
| `os.listdir` | function | 6 | 6 | 100% | 10 | 10 | 100% | 0 |
| `os.makedirs` | function | 3 | 3 | 100% | 2 | 2 | 100% | 0 |
| `os.mkdir` | function | 2 | 2 | 100% | 3 | 3 | 100% | 0 |
| `os.mkfifo` | function | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `os.mknod` | function | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `os.open` | function | 3 | 3 | 100% | 14 | 14 | 100% | 0 |
| `os.read` | function | 0 | 0 | - | 7 | 7 | 100% | 0 |
| `os.readlink` | function | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `os.remove` | function | 6 | 6 | 100% | 1 | 1 | 100% | 0 |
| `os.removedirs` | function | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `os.replace` | function | 1 | 1 | 100% | 2 | 2 | 100% | 0 |
| `os.rmdir` | function | 1 | 1 | 100% | 3 | 3 | 100% | 0 |
| `os.scandir` | function | 1 | 1 | 100% | 3 | 3 | 100% | 0 |
| `os.symlink` | function | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `os.umask` | function | 2 | 2 | 100% | 1 | 1 | 100% | 0 |
| `os.unlink` | function | 6 | 6 | 100% | 5 | 5 | 100% | 0 |
| `os.urandom` | function | 0 | 0 | - | 19 | 19 | 100% | 0 |
| `os.utime` | function | 0 | 0 | - | 4 | 4 | 100% | 0 |
| `os.walk` | function | 7 | 7 | 100% | 1 | 1 | 100% | 0 |
| `os.write` | function | 2 | 2 | 100% | 5 | 5 | 100% | 0 |
| `pathlib.Path.absolute` | method | 0 | 0 | - | 4 | 4 | 100% | 0 |
| `pathlib.Path.mkdir` | method | 0 | 0 | - | 2 | 2 | 100% | 0 |
| `pathlib.Path.replace` (C48 pruned) | method | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `pathlib.Path.write_bytes` | method | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `pathlib.Path.write_text` | method | 2 | 2 | 100% | 0 | 0 | - | 0 |
| `pathlib.PurePath.joinpath` | method | 2 | 2 | 100% | 6 | 6 | 100% | 0 |
| `pathlib.PurePath.relative_to` | method | 3 | 3 | 100% | 0 | 0 | - | 0 |
| `pkgutil.get_data` | function | 0 | 0 | - | 2 | 2 | 100% | 0 |
| `posixpath.abspath` | function | 21 | 21 | 100% | 6 | 6 | 100% | 0 |
| `posixpath.basename` | function | 15 | 15 | 100% | 3 | 3 | 100% | 0 |
| `posixpath.commonpath` | function | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `posixpath.join` | function | 103 | 103 | 100% | 41 | 41 | 100% | 0 |
| `posixpath.normpath` | function | 12 | 12 | 100% | 19 | 19 | 100% | 0 |
| `posixpath.realpath` | function | 7 | 7 | 100% | 6 | 6 | 100% | 0 |
| `posixpath.relpath` | function | 3 | 3 | 100% | 0 | 0 | - | 0 |
| `pyexpat.XMLParserType.Parse` | method | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `random.choice` | variable | 0 | 0 | - | 0 | 0 | - | 0 |
| `random.randint` | variable | 0 | 0 | - | 0 | 0 | - | 0 |
| `random.random` | variable | 0 | 0 | - | 0 | 0 | - | 0 |
| `random.seed` | variable | 0 | 0 | - | 0 | 0 | - | 0 |
| `re.Pattern.fullmatch` | method | 0 | 0 | - | 0 | 0 | - | 0 |
| `re.Pattern.search` | method | 10 | 10 | 100% | 3 | 3 | 100% | 0 |
| `re.fullmatch` | function | 2 | 2 | 100% | 1 | 1 | 100% | 0 |
| `re.match` | function | 7 | 7 | 100% | 2 | 2 | 100% | 0 |
| `re.search` | function | 1 | 1 | 100% | 2 | 2 | 100% | 0 |
| `runpy.run_module` | function | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `shutil.copy` | function | 4 | 4 | 100% | 0 | 0 | - | 0 |
| `shutil.copyfileobj` | function | 4 | 4 | 100% | 0 | 0 | - | 0 |
| `shutil.move` | function | 4 | 4 | 100% | 0 | 0 | - | 0 |
| `shutil.rmtree` | variable | 0 | 0 | - | 0 | 0 | - | 0 |
| `shutil.which` | function | 5 | 5 | 100% | 0 | 0 | - | 0 |
| `signal.signal` | function | 0 | 0 | - | 4 | 4 | 100% | 0 |
| `signal.sigwait` | function | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `socket.getaddrinfo` | function | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `socketserver.StreamRequestHandler.rfile` | attribute | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `socketserver.StreamRequestHandler.wfile` | attribute | 0 | 0 | - | 0 | 0 | - | 0 |
| `struct.unpack` | function | 0 | 0 | - | 2 | 2 | 100% | 0 |
| `subprocess.CompletedProcess.stderr` | attribute | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `subprocess.CompletedProcess.stdout` | attribute | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `subprocess.Popen` | class | 1 | 1 | 100% | 4 | 4 | 100% | 0 |
| `subprocess.Popen.communicate` | method | 2 | 2 | 100% | 0 | 0 | - | 0 |
| `subprocess.Popen.stderr` | attribute | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `subprocess.Popen.stdin` | attribute | 0 | 0 | - | 0 | 0 | - | 0 |
| `subprocess.Popen.stdout` | attribute | 4 | 4 | 100% | 4 | 4 | 100% | 0 |
| `subprocess.call` | function | 0 | 0 | - | 3 | 3 | 100% | 0 |
| `subprocess.check_call` | function | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `subprocess.check_output` | function | 2 | 2 | 100% | 4 | 4 | 100% | 0 |
| `subprocess.run` | function | 3 | 3 | 100% | 0 | 0 | - | 0 |
| `sys.argv` | variable | 5 | 5 | 100% | 7 | 7 | 100% | 0 |
| `sys.meta_path` | variable | 0 | 0 | - | 0 | 0 | - | 0 |
| `sys.modules` | variable | 0 | 0 | - | 0 | 0 | - | 0 |
| `sys.path` | variable | 0 | 0 | - | 0 | 0 | - | 0 |
| `sys.stdin` | variable | 1 | 1 | 100% | 4 | 4 | 100% | 0 |
| `tarfile.LinkOutsideDestinationError` | class | 0 | 0 | - | 0 | 0 | - | 0 |
| `tarfile.TarFile` | class | 0 | 0 | - | 0 | 0 | - | 0 |
| `tarfile.TarFile.extractfile` | method | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `tarfile.TarFile.extraction_filter` | attribute | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `tarfile.TarFile.getmember` | method | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `tarfile.TarFile.getmembers` | method | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `tarfile.TarFile.next` | method | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `tarfile.TarFile.utime` | method | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `tarfile.TarInfo.linkname` | attribute | 4 | 4 | 100% | 1 | 1 | 100% | 0 |
| `tarfile.TarInfo.mode` | attribute | 2 | 2 | 100% | 0 | 0 | - | 0 |
| `tarfile.TarInfo.name` | attribute | 6 | 6 | 100% | 3 | 3 | 100% | 0 |
| `tarfile.data_filter` | function | 0 | 0 | - | 0 | 0 | - | 0 |
| `tarfile.fully_trusted_filter` | function | 0 | 0 | - | 0 | 0 | - | 0 |
| `tarfile.is_tarfile` | function | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `tarfile.open` | variable | 0 | 0 | - | 0 | 0 | - | 0 |
| `tarfile.tar_filter` | function | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `tempfile.NamedTemporaryFile` | function | 2 | 2 | 100% | 1 | 1 | 100% | 0 |
| `tempfile.TemporaryDirectory` | class | 1 | 1 | 100% | 1 | 1 | 100% | 0 |
| `tempfile._TemporaryFileWrapper.read` | method | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `tempfile._TemporaryFileWrapper.truncate` | method | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `tempfile._TemporaryFileWrapper.write` | method | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `tempfile.mkdtemp` | function | 2 | 2 | 100% | 1 | 1 | 100% | 0 |
| `timeit.timeit` | function | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `tomllib.load` | function | 2 | 2 | 100% | 0 | 0 | - | 0 |
| `tomllib.loads` | function | 6 | 6 | 100% | 0 | 0 | - | 0 |
| `traceback.format_exc` | function | 1 | 1 | 100% | 2 | 2 | 100% | 0 |
| `traceback.format_exception` | function | 1 | 1 | 100% | 3 | 3 | 100% | 0 |
| `traceback.format_exception_only` | function | 1 | 1 | 100% | 1 | 1 | 100% | 0 |
| `types.FrameType.f_locals` | property | 0 | 0 | - | 0 | 0 | - | 0 |
| `typing.IO.readline` | method | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `typing.IO.readlines` | method | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `typing.IO.truncate` | method | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `urllib.parse.quote` | function | 4 | 4 | 100% | 2 | 2 | 100% | 0 |
| `urllib.parse.unquote` | function | 6 | 6 | 100% | 0 | 0 | - | 0 |
| `urllib.parse.unquote_to_bytes` | function | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `urllib.parse.urljoin` | function | 6 | 6 | 100% | 0 | 0 | - | 0 |
| `urllib.request.pathname2url` | function | 2 | 2 | 100% | 0 | 0 | - | 0 |
| `urllib.request.url2pathname` | function | 3 | 3 | 100% | 0 | 0 | - | 0 |
| `uuid.uuid4` | function | 1 | 1 | 100% | 1 | 1 | 100% | 0 |
| `venv.EnvBuilder.create` | method | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `venv.EnvBuilder.ensure_directories` | method | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `warnings.showwarning` | function | 0 | 0 | - | 0 | 0 | - | 0 |
| `warnings.warn` | function | 1 | 1 | 100% | 2 | 2 | 100% | 0 |
| `xml.etree.ElementTree.tostring` | function | 0 | 0 | - | 1 | 1 | 100% | 0 |
| `xmlrpc.client.ServerProxy` | class | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `xmlrpc.client.Transport.parse_response` | method | 2 | 2 | 100% | 0 | 0 | - | 0 |
| `zipfile.ZipFile` | class | 12 | 12 | 100% | 0 | 0 | - | 0 |
| `zipfile.ZipFile.getinfo` | method | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `zipfile.ZipFile.infolist` | method | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `zipfile.ZipFile.namelist` | method | 5 | 5 | 100% | 0 | 0 | - | 0 |
| `zipfile.ZipFile.open` | method | 2 | 2 | 100% | 0 | 0 | - | 0 |
| `zipfile.ZipFile.read` | method | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `zipfile.ZipFile.write` | method | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `zipfile.ZipInfo.external_attr` | attribute | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `zipfile.ZipInfo.filename` | attribute | 1 | 1 | 100% | 0 | 0 | - | 0 |
| `zipfile.is_zipfile` | function | 2 | 2 | 100% | 0 | 0 | - | 0 |

## Member shortfall (every member entry with a missed row)

| member entry | pip missed/rows | borg missed/rows | receiver forms of the missed sites (oracle --receiver-forms) |
|---|---:|---:|---|
| `logging.Logger.info` | 27/81 | 6/18 | self 27, attribute 6 |
| `logging.Logger.debug` | 19/96 | 0/2 | self 19 |
| `struct.Struct.unpack` | 0/0 | 18/18 | attribute 16, local-other 2 |
| `typing.IO.write` | 11/20 | 2/8 | attribute 7, local-other 3, parameter-annotated 2, parameter 1 |
| `logging.Logger.warning` | 9/94 | 1/6 | self 9, attribute 1 |
| `re.Pattern.match` | 1/10 | 9/9 | attribute 9, local-other 1 |
| `io.BufferedIOBase.write` | 0/0 | 9/12 | attribute 9 |
| `logging.Logger.error` | 8/21 | 1/3 | self 8, attribute 1 |
| `pathlib.Path.open` | 1/1 | 8/10 | local-other 5, attribute 4 |
| `builtins.str.format` | 4/48 | 4/31 | local-other 3, construct 3, attribute 2 |
| `pathlib.PurePath.name` | 2/6 | 6/9 | local-other 5, attribute 4 |
| `pathlib.Path.unlink` | 1/1 | 5/8 | local-other 3, attribute 3 |
| `pathlib.Path.read_text` | 4/6 | 0/0 | local-other 4 |
| `io.BufferedWriter.write` | 0/2 | 2/7 | local-ctor 2 |
| `pathlib.Path.resolve` | 2/8 | 0/0 | attribute 2 |
| `typing.IO.read` | 0/1 | 2/2 | attribute 1, parameter-annotated 1 |
| `asyncio.subprocess.Process.stderr` | 0/0 | 1/1 | attribute 1 |
| `asyncio.subprocess.Process.stdout` | 0/0 | 1/1 | attribute 1 |
| `builtins.str.format_map` | 0/0 | 1/2 | attribute 1 |
| `importlib.metadata.Distribution.metadata` | 1/1 | 0/0 | attribute 1 |
| `importlib.resources.abc.Traversable.open` | 1/1 | 0/0 | local-other 1 |
| `io.BufferedIOBase.read` | 0/4 | 1/13 | attribute 1 |
| `io.TextIOBase.read` | 0/5 | 1/5 | self 1 |
| `io.TextIOBase.write` | 0/2 | 1/10 | self 1 |
| `logging.Logger.critical` | 1/19 | 0/0 | self 1 |
| `logging.Logger.exception` | 1/4 | 0/0 | self 1 |
| `optparse.OptionParser.parse_args` | 1/3 | 0/0 | self 1 |
| `optparse.OptionParser.values` | 1/17 | 0/0 | self 1 |
| `pathlib.Path.iterdir` | 1/3 | 0/5 | local-other 1 |
| `pathlib.Path.rmdir` | 1/1 | 0/3 | local-other 1 |

## Top 10 missed entries per corpus

- pip: `logging.Logger.info` 27/81; `logging.Logger.debug` 19/96; `typing.IO.write` 11/20; `logging.Logger.warning` 9/94; `logging.Logger.error` 8/21; `builtins.str.format` 4/48; `pathlib.Path.read_text` 4/6; `pathlib.Path.resolve` 2/8; `pathlib.PurePath.name` 2/6; `importlib.metadata.Distribution.metadata` 1/1
- borg: `struct.Struct.unpack` 18/18; `io.BufferedIOBase.write` 9/12; `re.Pattern.match` 9/9; `pathlib.Path.open` 8/10; `compression.zstd.ZstdFile` 6/6; `logging.Logger.info` 6/18; `pathlib.PurePath.name` 6/9; `pathlib.Path.unlink` 5/8; `builtins.str.format` 4/31; `io.BufferedWriter.write` 2/7

## C48, every `via: import` entry

`import` points and correct points per corpus. The floor applies only at 10 or more points on a corpus.

| entry | pip import points | pip correct | borg import points | borg correct | floor applies |
|---|---:|---:|---:|---:|---|
| `_csv.Writer.writerows` | 0 | 0 | 0 | 0 | no (< 10 points on both) |
| `asyncio.subprocess.Process.stderr` | 0 | 0 | 0 | 0 | no (< 10 points on both) |
| `asyncio.subprocess.Process.stdout` | 0 | 0 | 0 | 0 | no (< 10 points on both) |
| `builtins.str.format` | 1 | 1 | 1 | 1 | no (< 10 points on both) |
| `builtins.str.format_map` | 0 | 0 | 0 | 0 | no (< 10 points on both) |
| `configparser.RawConfigParser.read` | 3 | 3 | 25 | 0 | FAIL, pruned |
| `email.feedparser.FeedParser.feed` | 0 | 0 | 0 | 0 | no (< 10 points on both) |
| `email.parser.Parser.parsestr` | 3 | 3 | 0 | 0 | no (< 10 points on both) |
| `html.parser.HTMLParser.feed` | 1 | 1 | 0 | 0 | no (< 10 points on both) |
| `http.server.BaseHTTPRequestHandler.address_string` | 0 | 0 | 1 | 1 | no (< 10 points on both) |
| `http.server.BaseHTTPRequestHandler.headers` | 0 | 0 | 6 | 6 | no (< 10 points on both) |
| `http.server.BaseHTTPRequestHandler.path` | 0 | 0 | 7 | 3 | no (< 10 points on both) |
| `http.server.BaseHTTPRequestHandler.requestline` | 0 | 0 | 1 | 1 | no (< 10 points on both) |
| `http.server.BaseHTTPRequestHandler.send_error` | 0 | 0 | 12 | 12 | pass |
| `http.server.BaseHTTPRequestHandler.send_header` | 0 | 0 | 28 | 28 | pass |
| `importlib.metadata.Distribution.at` | 2 | 2 | 0 | 0 | no (< 10 points on both) |
| `importlib.metadata.Distribution.entry_points` | 1 | 1 | 0 | 0 | no (< 10 points on both) |
| `importlib.metadata.Distribution.metadata` | 16 | 1 | 0 | 0 | FAIL, pruned |
| `importlib.metadata.Distribution.read_text` | 2 | 2 | 0 | 0 | no (< 10 points on both) |
| `importlib.metadata.Distribution.version` | 1 | 1 | 0 | 0 | no (< 10 points on both) |
| `importlib.resources.abc.Traversable.open` | 0 | 0 | 0 | 0 | no (< 10 points on both) |
| `io.BufferedRandom.truncate` | 0 | 0 | 2 | 2 | no (< 10 points on both) |
| `io.BufferedWriter.truncate` | 0 | 0 | 2 | 2 | no (< 10 points on both) |
| `io.BufferedWriter.write` | 0 | 0 | 35 | 15 | FAIL, pruned |
| `io.BufferedIOBase.read` | 4 | 1 | 35 | 5 | FAIL, pruned |
| `io.BufferedIOBase.write` | 6 | 2 | 42 | 22 | FAIL, pruned |
| `io.IOBase.readline` | 1 | 1 | 1 | 0 | no (< 10 points on both) |
| `io.IOBase.readlines` | 0 | 0 | 0 | 0 | no (< 10 points on both) |
| `io.IOBase.truncate` | 2 | 0 | 2 | 2 | no (< 10 points on both) |
| `io.IOBase.writelines` | 0 | 0 | 0 | 0 | no (< 10 points on both) |
| `io.TextIOBase.read` | 1 | 0 | 34 | 4 | FAIL, pruned |
| `io.TextIOBase.write` | 0 | 0 | 35 | 15 | FAIL, pruned |
| `io.TextIOWrapper.readline` | 0 | 0 | 1 | 0 | no (< 10 points on both) |
| `logging.Logger.critical` | 18 | 18 | 1 | 0 | pass |
| `logging.Logger.debug` | 77 | 77 | 13 | 2 | FAIL, pruned |
| `logging.Logger.error` | 20 | 14 | 4 | 3 | FAIL, pruned |
| `logging.Logger.exception` | 3 | 3 | 1 | 0 | no (< 10 points on both) |
| `logging.Logger.handle` | 0 | 0 | 1 | 1 | no (< 10 points on both) |
| `logging.Logger.info` | 55 | 54 | 26 | 16 | FAIL, pruned |
| `logging.Logger.log` | 3 | 3 | 2 | 0 | no (< 10 points on both) |
| `logging.Logger.warning` | 87 | 86 | 13 | 6 | FAIL, pruned |
| `optparse.OptionParser.parse_args` | 3 | 2 | 0 | 0 | no (< 10 points on both) |
| `optparse.OptionParser.values` | 28 | 17 | 0 | 0 | FAIL, pruned |
| `os._Environ.copy` | 12 | 3 | 1 | 1 | FAIL, pruned |
| `os._Environ.get` | 65 | 18 | 249 | 80 | FAIL, pruned |
| `os._Environ.pop` | 10 | 2 | 31 | 0 | FAIL, pruned |
| `pathlib.Path.absolute` | 0 | 0 | 4 | 4 | no (< 10 points on both) |
| `pathlib.Path.iterdir` | 2 | 2 | 6 | 5 | no (< 10 points on both) |
| `pathlib.Path.mkdir` | 1 | 0 | 5 | 2 | no (< 10 points on both) |
| `pathlib.Path.open` | 3 | 1 | 28 | 10 | FAIL, pruned |
| `pathlib.Path.read_text` | 11 | 3 | 0 | 0 | FAIL, pruned |
| `pathlib.Path.replace` | 13 | 0 | 7 | 1 | FAIL, pruned |
| `pathlib.Path.resolve` | 10 | 8 | 0 | 0 | FAIL, pruned |
| `pathlib.Path.rmdir` | 0 | 0 | 5 | 3 | no (< 10 points on both) |
| `pathlib.Path.unlink` | 3 | 0 | 14 | 8 | FAIL, pruned |
| `pathlib.Path.write_bytes` | 1 | 1 | 0 | 0 | no (< 10 points on both) |
| `pathlib.Path.write_text` | 2 | 2 | 0 | 0 | no (< 10 points on both) |
| `pathlib.PurePath.joinpath` | 2 | 2 | 6 | 6 | no (< 10 points on both) |
| `pathlib.PurePath.name` | 42 | 6 | 54 | 9 | FAIL, pruned |
| `pathlib.PurePath.relative_to` | 3 | 3 | 0 | 0 | no (< 10 points on both) |
| `pyexpat.XMLParserType.Parse` | 0 | 0 | 0 | 0 | no (< 10 points on both) |
| `re.Pattern.fullmatch` | 2 | 0 | 1 | 0 | no (< 10 points on both) |
| `re.Pattern.match` | 17 | 10 | 14 | 9 | FAIL, pruned |
| `re.Pattern.search` | 11 | 10 | 5 | 3 | pass |
| `socketserver.StreamRequestHandler.rfile` | 0 | 0 | 1 | 1 | no (< 10 points on both) |
| `socketserver.StreamRequestHandler.wfile` | 0 | 0 | 0 | 0 | no (< 10 points on both) |
| `struct.Struct.unpack` | 0 | 0 | 10 | 7 | FAIL, pruned |
| `subprocess.CompletedProcess.stderr` | 1 | 1 | 5 | 1 | no (< 10 points on both) |
| `subprocess.CompletedProcess.stdout` | 7 | 5 | 8 | 4 | no (< 10 points on both) |
| `subprocess.Popen.communicate` | 1 | 1 | 0 | 0 | no (< 10 points on both) |
| `subprocess.Popen.stderr` | 1 | 1 | 5 | 1 | no (< 10 points on both) |
| `subprocess.Popen.stdin` | 0 | 0 | 0 | 0 | no (< 10 points on both) |
| `subprocess.Popen.stdout` | 7 | 5 | 8 | 4 | no (< 10 points on both) |
| `tarfile.TarFile.extractfile` | 1 | 1 | 0 | 0 | no (< 10 points on both) |
| `tarfile.TarFile.extraction_filter` | 0 | 0 | 1 | 1 | no (< 10 points on both) |
| `tarfile.TarFile.getmember` | 1 | 1 | 0 | 0 | no (< 10 points on both) |
| `tarfile.TarFile.getmembers` | 3 | 1 | 0 | 0 | no (< 10 points on both) |
| `tarfile.TarFile.next` | 0 | 0 | 1 | 1 | no (< 10 points on both) |
| `tarfile.TarFile.utime` | 1 | 1 | 0 | 0 | no (< 10 points on both) |
| `tarfile.TarInfo.linkname` | 5 | 4 | 1 | 1 | no (< 10 points on both) |
| `tarfile.TarInfo.mode` | 2 | 2 | 9 | 0 | no (< 10 points on both) |
| `tarfile.TarInfo.name` | 8 | 6 | 6 | 3 | no (< 10 points on both) |
| `tempfile._TemporaryFileWrapper.read` | 1 | 1 | 1 | 0 | no (< 10 points on both) |
| `tempfile._TemporaryFileWrapper.truncate` | 2 | 1 | 0 | 0 | no (< 10 points on both) |
| `tempfile._TemporaryFileWrapper.write` | 1 | 1 | 1 | 0 | no (< 10 points on both) |
| `types.FrameType.f_locals` | 0 | 0 | 0 | 0 | no (< 10 points on both) |
| `typing.IO.read` | 11 | 1 | 43 | 2 | FAIL, pruned |
| `typing.IO.readline` | 3 | 1 | 1 | 0 | no (< 10 points on both) |
| `typing.IO.readlines` | 2 | 1 | 0 | 0 | no (< 10 points on both) |
| `typing.IO.truncate` | 3 | 1 | 2 | 0 | no (< 10 points on both) |
| `typing.IO.write` | 17 | 11 | 44 | 3 | FAIL, pruned |
| `venv.EnvBuilder.create` | 0 | 0 | 0 | 0 | no (< 10 points on both) |
| `venv.EnvBuilder.ensure_directories` | 0 | 0 | 0 | 0 | no (< 10 points on both) |
| `xmlrpc.client.Transport.parse_response` | 1 | 1 | 0 | 0 | no (< 10 points on both) |
| `zipfile.ZipFile.getinfo` | 1 | 1 | 0 | 0 | no (< 10 points on both) |
| `zipfile.ZipFile.infolist` | 1 | 1 | 0 | 0 | no (< 10 points on both) |
| `zipfile.ZipFile.namelist` | 5 | 5 | 0 | 0 | no (< 10 points on both) |
| `zipfile.ZipFile.open` | 4 | 2 | 0 | 0 | no (< 10 points on both) |
| `zipfile.ZipFile.read` | 3 | 1 | 0 | 0 | no (< 10 points on both) |
| `zipfile.ZipFile.write` | 6 | 1 | 0 | 0 | no (< 10 points on both) |
| `zipfile.ZipInfo.external_attr` | 1 | 1 | 0 | 0 | no (< 10 points on both) |
| `zipfile.ZipInfo.filename` | 1 | 1 | 0 | 0 | no (< 10 points on both) |

## Red-team review (slice 8)

Round 1 (C68): NEEDS REVISION on the report and the design, **not the verdict**. GO holds at the faithful re-score of 92.8% (pip) and 93.7% (borg). Findings:
1. MAJOR: WRITE-role variables are scored and matched only as assignments. Carried to a Gate 3 amendment before slice 10.
2. MAJOR: WRITE-role attributes whose effect is a read (`wfile` 7/7 borg rows covered by the read branch; `Popen.stdin`) score 0 rows. Carried to the same amendment.
3. MAJOR: the sensitivity figures were mislabelled. Fixed above.
4. MINOR: the two-way import is last-import binding. Restated above.
5. MINOR: the literal `import builtins` guard is an implementer choice pending design. Restated above, and carried.

Checked clean: line-span scoring, two-label entries, chunking, C48 (reproduced), the platform merge, 12 random hits and 14 misses read. The report fixes were applied by the main agent from the reviewer's text. No second round was run, because every finding is either a report-text correction or a design item carried forward.
