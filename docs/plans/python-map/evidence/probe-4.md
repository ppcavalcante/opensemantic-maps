# Probe 4: stdlib sites in pip and borg that the committed surface does not name

Question (slice 4, before C36's fail-closed `not-in-surface` count, exit 3): how many call and reference sites in the scoped pip and borg corpora resolve to a standard-library definition that has no id in `coverage/python-api-surface.txt`, and of which kind. The answer decides how the oracle treats these sites.

Measured 2026-09-24 on `python-map` at HEAD `ec58e0b`. Pins: mypy 2.3.1, typeshed sha256 `4f10402d…a382b5`, pip `892d13b3`, borg `0dd454d7`. Platform linux only, Python 3.14 (oracle.VERSION).

## Where the oracle drops these sites today

`tools/oracle/python/oracle.py`, `Sites._emit`:

```python
if not isinstance(sid, str):          # None: not stdlib; NotInSurface: slice 4
    return
```

A `NotInSurface` result is skipped silently. It produces no row and no `#count` line. The docstring says so ("A stdlib name with no public id is skipped until slice 4 counts it").

## Method

Scripts, all in scratch and none committed. Run from the repo root.

- `<scratch>/scratchpad/probe4/probe.py`. This is the corpus probe. It imports `oracle.py` and subclasses `oracle.Sites`, so traversal, forms and de-duplication stay the oracle's own. It wraps the Resolver so every `site_id` call records its `(fullname, receiver)`. Its `check` loop is a copy of `oracle.check`. It records:
  - every emitted row;
  - every `NotInSurface` site, with its mypy fullname, its receiver `TypeInfo`, the receiver's stdlib MRO, form, file and line;
  - three kinds of site that the oracle drops without resolving them (listed under "sites the oracle never counts").
- `.../probe4/reach.py`. This computes whole-surface reachability. It builds every live public module the way `build/surface_python.py` does (`stub_modules`, the VERSIONS range covering 3.14, one `resolve.build` on linux, `Resolver.items`). For every surface item it then reads the mypy type of the item's node directly, because `returns=` drops private classes. It uses three walks:
  - `ret-top`: a function, method or property return type, walked as `Resolver._class_ids` walks it (union members, tuple and literal fallbacks, `Self`), but keeping private classes;
  - `ret-deep`: the same, plus type arguments, tuple items and callable returns;
  - `var-top`: the declared type of a public variable or attribute.

  A class counts as private when a part of its fullname starts with `_` and `Resolver._public_id` returns nothing for it. The members that a reachable class would add are what `Resolver._members` lists for it.
- `.../probe4/classify.py`. This joins the probe output, `reach.json` and the committed surface, and prints the per-corpus tables below verbatim.

Commands:

```
S=<scratch>/scratchpad/probe4
.venv/bin/python tools/corpus.py files pip  --refused /dev/null > $S/pip.files     # 163 files
.venv/bin/python tools/corpus.py files borg --refused /dev/null > $S/borg.files    # 108 files
.venv-oracle/bin/python $S/probe.py --root corpus/pip  --files $S/pip.files  --platform linux --out $S/pip.jsonl    # 9 s
.venv-oracle/bin/python $S/probe.py --root corpus/borg --files $S/borg.files --platform linux --out $S/borg.jsonl   # 11 s
.venv-oracle/bin/python $S/reach.py --out $S/reach.json                                                            # 8 s
python3 $S/classify.py pip borg > $S/tables.md
```

Check that the probe sees exactly what the oracle sees. The real oracle was run on the same lists:

```
.venv-oracle/bin/python tools/oracle/python/oracle.py --root corpus/<c> --files $S/<c>.files --platform linux > $S/<c>.linux.tsv
```

The probe's rows (emitted ids, `#file` and `#count any`), rebuilt as TSV tuples, are set-equal to the oracle's output: pip 6,273 = 6,273 and borg 9,115 = 9,115. Both runs exited 0, and no file was unchecked.

The oracle took seconds, not minutes, on these lists: about 9 s each on this machine.

Definitions:
- A not-in-surface site is one of two things:
  - (NIS) `site_id` returned `NotInSurface`;
  - (ID) the oracle emitted an id that is not a symbol line of the committed surface. recall.py would count this as `not-in-surface` (03-program-design §`tools/recall.py`).
- Sites are de-duplicated the way the oracle de-duplicates rows: one per (mypy fullname, form, file, line). The `#count` column gives the de-duplication `#count not-in-surface <file> <line>` lines would get: one per file:line, because `Sites.counts` is a set of `(category, line)`.
- Categories are tried in this order, and the first match wins:
  - A: the last name part is `__x__`, on any receiver or none.
  - E: a single-underscore member on a class (for example `_replace` or `_long_opts`).
  - D: no receiver, and a private part in the fullname.
  - B: the receiver's first stdlib class is private and is in `ret-top`.
  - C: the receiver's first stdlib class is private and is not in `ret-top`.
  - E: anything else, listed row by row.
  - A corpus class that subclasses a private stdlib class would also be E. No such site occurred.

## Summary

| Corpus | Oracle id rows (linux) | A dunder | B private recv., reachable | C private recv., unreachable | D private module name | E other | Total sites (distinct names) | `#count` lines |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| pip | 5,660 | 37 (10) | 21 (13) | 35 (7) | 0 (0) | 12 (5) | 105 (35) | 101 |
| borg | 6,305 | 26 (8) | 12 (5) | 84 (3) | 2 (1) | 0 (0) | 124 (17) | 122 |

Cells read `sites (distinct resolved names)`. Every site in both corpora is an NIS site. The ID count, oracle ids missing from the surface, is 0 in both corpora. So the resolver and the surface already agree on every public id they emit, and the whole C36 count would come from the `NotInSurface` sentinel.

Top 5 names per category (both corpora; `pip`/`borg` site counts):

| Cat. | Top names |
|---|---|
| A | `builtins.object.__class__` 21/12 (all `ref`); `builtins.object.__setattr__` 4/0 (`object.__setattr__(self, …)`); `types.ModuleType.__name__` 0/4; `builtins.object.__doc__` 1/3; `builtins.object.__dict__` 2/2 (next: `builtins.__import__` 3/0) |
| B | `_hashlib.HASH.hexdigest` 7/3; `_hashlib.HASH.digest` 0/6; `_hashlib.HASH.update` 3/1; `tempfile._TemporaryFileWrapper.*` 8/1 (9 names, 1 site each); `_csv.Writer.writerows` 1/0 |
| C | `os._Environ.get` 18/82; `sys._implementation.name` 5/1; `sys._version_info.major` 4/0; `os._Environ.copy` 3/1; `os._Environ.pop` 2/0 |
| D | `os._exit` 0/2 (the only D name) |
| E | `optparse.Option._long_opts` 4/0; `optparse.Option._short_opts` 4/0; `urllib.parse._SplitResultBase._replace` 2/0; `optparse.OptionParser._get_all_options` 1/0; `tarfile.TarFile._extract_member` 1/0 |

## Whole-surface estimate: making category B complete (linux, 3.14)

From `reach.py`: the `variants` object of `$S/reach.json`, also on the last line of `$S/reach.summary`. The linux 3.14 build has 18,206 items. The committed surface has 21,645 symbol lines, covering all three platforms plus removed modules.

| If every member of every private class reachable by … became an item | Classes | New items | Closure: classes / new items |
|---|---:|---:|---:|
| a public function, method or property's return type (`ret-top`; category B as defined) | **94** | **428** (448) | 96 / 432 (456) |
| … or a public variable or attribute's declared type (`ret-top` + `var-top`) | 150 | 622 (642) | 154 / 676 (700) |
| … or a type argument of a return type (`ret-top` + `var-top` + `ret-deep`) | 178 | 703 (733) | 181 / 753 (787) |
| every private stdlib class with no public id, reachable or not (upper bound) | 542 | 2,258 (2,353) | n/a |

The number in parentheses includes `<field>-redefinition` members. mypy creates these for NamedTuple fields, and `Resolver._members` keeps them. They are not API names; see "Surprises" 5.

- Members are counted by the `Resolver._members` rule:
  - the class's own non-underscore members, plus those of private MRO classes that no public class in its MRO already exposes;
  - nested classes are recursed into;
  - dunders and `_`-names are excluded, as for every item.

  Members already reachable through a public base class (for example `IO.write` on a subclass that does not override it) already resolve to that public id and are not counted.
- The closure column also counts private classes reachable only through a member (return or declared type) of an already-reachable private class.
  - For `ret-top`, that adds `functools._CacheInfo` (via `functools._lru_cache_wrapper.cache_info`) and `email._policybase._MessageFactory`, which has no members.
  - With `var-top`, it adds `contextlib._GeneratorContextManager`, `unittest.mock._patch` and `unittest.mock._patch_pass_arg`. These come from `unittest.mock.patch`, a public variable of private type `_patcher`.
- The last row is not comparable to slice 2's "2,406 lookups over 377 receivers". That figure's derivation is not recorded in `evidence/slice-2.md`, so this probe does not reconcile the two.

Effect on the corpora:
- `ret-top` alone makes pip B = 21 and borg B = 12, as in the tables.
- Adding `var-top` moves all of borg's C (84) and 34 of pip's 35 C sites into reachable. The moved sites are `os._Environ` (via `os.environ`), `sys._version_info` (via `sys.version_info`) and `sys._implementation` (via `sys.implementation`).
- The one C site left is `ctypes._NamedFuncPointer.restype` (pip `utils/glibc.py:66`). It is reachable only through the dunder `ctypes.CDLL.__getattr__`, which is not an item.

## Per corpus

Generated by `classify.py`, unedited.

### pip

Oracle rows emitted (linux, TSV id rows, excluding `#file`/`#count`): **5660** over 163 files. Not-in-surface sites: **105** (105 NotInSurface, 0 emitted ids absent from the surface); as `#count not-in-surface` lines (one per file:line) they would be **101**.

| Category | Sites | Distinct resolved names | `#count` lines (file:line) |
|---|---:|---:|---:|
| A dunder | 37 | 10 | 37 |
| B private receiver, reachable | 21 | 13 | 21 |
| C private receiver, unreachable | 35 | 7 | 33 |
| D private module-level name | 0 | 0 | 0 |
| E other | 12 | 5 | 10 |
| total | 105 | 35 | 101 |

#### pip: A dunder (top 15 of 10 names)

| Resolved name (mypy fullname) | Sites | Receiver(s) | Forms | Example |
|---|---:|---|---|---|
| `builtins.object.__class__` | 21 | pip._internal.configuration.Configuration, pip._internal.exceptions._base.DiagnosticPipError, pip._internal.exceptions.hashes.HashError, pip._internal.models.format_control.FormatControl, pip._internal.req.req_install.InstallRequirement, pip._internal.req.req_set.RequirementSet, pip._internal.resolution.resolvelib.candidates.AlreadyInstalledCandidate, pip._internal.resolution.resolvelib.candidates.ExtrasCandidate, pip._internal.resolution.resolvelib.candidates.RequiresPythonCandidate, pip._internal.resolution.resolvelib.candidates._InstallRequirementBackedCandidate, pip._internal.resolution.resolvelib.requirements.ExplicitRequirement, pip._internal.resolution.resolvelib.requirements.RequiresPythonRequirement, pip._internal.resolution.resolvelib.requirements.SpecifierRequirement, pip._internal.resolution.resolvelib.requirements.UnsatisfiableRequirement, pip._internal.utils.temp_dir.TempDirectory | ref 21 | src/pip/_internal/configuration.py:395 |
| `builtins.object.__setattr__` | 4 | builtins.object | call 4 | src/pip/_internal/models/candidate.py:21 |
| `builtins.__import__` | 3 | - | call 3 | src/pip/_internal/commands/debug.py:57 |
| `builtins.object.__dict__` | 2 | optparse.Values | ref 2 | src/pip/_internal/req/req_file.py:195 |
| `types.ModuleType.__file__` | 2 | types.ModuleType | ref 2 | src/pip/_internal/commands/debug.py:67 |
| `builtins.dict.__getitem__` | 1 | builtins.dict | value 1 | src/pip/_internal/req/req_uninstall.py:146 |
| `builtins.dict.__iter__` | 1 | builtins.dict | call 1 | src/pip/_internal/vcs/versioncontrol.py:178 |
| `builtins.object.__doc__` | 1 | pip._internal.cli.base_command.Command | ref 1 | src/pip/_internal/cli/base_command.py:63 |
| `tempfile._TemporaryFileWrapper.__enter__` | 1 | tempfile._TemporaryFileWrapper | call 1 | src/pip/_internal/network/lazy_wheel.py:140 |
| `tempfile._TemporaryFileWrapper.__exit__` | 1 | tempfile._TemporaryFileWrapper | call 1 | src/pip/_internal/network/lazy_wheel.py:144 |

Dunder split: explicit calls 10 (`Base.__x__(self, ...)` on a class reference: 4; `obj.__x__(...)` on an instance: 6); other forms 27 (ref 26, value 1). Module-level dunders (no receiver): 3. The oracle emits no implicit dunder (`with`, operators, `for`): it visits only NameExpr and MemberExpr, and `super().__x__` (a SuperExpr) is not visited at all (see below).

Dunder member names: `__class__` 21, `__setattr__` 4, `__import__` 3, `__file__` 2, `__dict__` 2, `__doc__` 1, `__enter__` 1, `__exit__` 1, `__getitem__` 1, `__iter__` 1

#### pip: B private receiver, reachable (top 15 of 13 names)

| Resolved name (mypy fullname) | Sites | Receiver(s) | Forms | Example |
|---|---:|---|---|---|
| `_hashlib.HASH.hexdigest` | 7 | _hashlib.HASH | call 7 | src/pip/_internal/cache.py:30 |
| `_hashlib.HASH.update` | 3 | _hashlib.HASH | call 3 | src/pip/_internal/commands/hash.py:57 |
| `_csv.Writer.writerows` | 1 | _csv.Writer | call 1 | src/pip/_internal/operations/install/wheel.py:735 |
| `functools._SingleDispatchCallable.register` | 1 | functools._SingleDispatchCallable | call 1 | src/pip/_internal/utils/_jaraco_text.py:59 |
| `functools._lru_cache_wrapper.cache_clear` | 1 | functools._lru_cache_wrapper | call 1 | src/pip/_internal/network/auth.py:302 |
| `tempfile._TemporaryFileWrapper.close` | 1 | tempfile._TemporaryFileWrapper | call 1 | src/pip/_internal/network/lazy_wheel.py:86 |
| `tempfile._TemporaryFileWrapper.closed` | 1 | tempfile._TemporaryFileWrapper | ref 1 | src/pip/_internal/network/lazy_wheel.py:91 |
| `tempfile._TemporaryFileWrapper.name` | 1 | tempfile._TemporaryFileWrapper | ref 1 | src/pip/_internal/network/lazy_wheel.py:78 |
| `tempfile._TemporaryFileWrapper.read` | 1 | tempfile._TemporaryFileWrapper | call 1 | src/pip/_internal/network/lazy_wheel.py:105 |
| `tempfile._TemporaryFileWrapper.seek` | 1 | tempfile._TemporaryFileWrapper | call 1 | src/pip/_internal/network/lazy_wheel.py:119 |
| `tempfile._TemporaryFileWrapper.tell` | 1 | tempfile._TemporaryFileWrapper | call 1 | src/pip/_internal/network/lazy_wheel.py:123 |
| `tempfile._TemporaryFileWrapper.truncate` | 1 | tempfile._TemporaryFileWrapper | call 1 | src/pip/_internal/network/lazy_wheel.py:133 |
| `tempfile._TemporaryFileWrapper.write` | 1 | tempfile._TemporaryFileWrapper | call 1 | src/pip/_internal/network/lazy_wheel.py:215 |

Private receiver classes (5):

| Private receiver class | Sites | Public function(s) returning it (ret-top) |
|---|---:|---|
| `_hashlib.HASH` | 10 | `hashlib.file_digest`, `hashlib.md5`, `hashlib.new`, `hashlib.sha1` (+8) |
| `tempfile._TemporaryFileWrapper` | 8 | `tempfile.NamedTemporaryFile` |
| `functools._lru_cache_wrapper` | 1 | `functools.cache`, `functools.lru_cache` |
| `_csv.Writer` | 1 | `csv.writer` |
| `functools._SingleDispatchCallable` | 1 | `functools.singledispatch` |

#### pip: C private receiver, unreachable (top 15 of 7 names)

| Resolved name (mypy fullname) | Sites | Receiver(s) | Forms | Example |
|---|---:|---|---|---|
| `os._Environ.get` | 18 | os._Environ | call 18 | src/pip/_internal/build_env/venv.py:109 |
| `sys._implementation.name` | 5 | sys._implementation | ref 5 | src/pip/_internal/commands/debug.py:33 |
| `sys._version_info.major` | 4 | sys._version_info | ref 4 | src/pip/_internal/utils/entrypoints.py:13 |
| `os._Environ.copy` | 3 | os._Environ | call 3 | src/pip/_internal/network/auth.py:136 |
| `os._Environ.pop` | 2 | os._Environ | call 2 | src/pip/_internal/build_env/venv.py:127 |
| `sys._version_info.minor` | 2 | sys._version_info | ref 2 | src/pip/_internal/utils/entrypoints.py:14 |
| `_ctypes.CFuncPtr.restype` | 1 | ctypes._NamedFuncPointer | write 1 | src/pip/_internal/utils/glibc.py:66 |

Private receiver classes (4):

| Private receiver class | Sites | Reachable otherwise? |
|---|---:|---|
| `os._Environ` | 23 | declared type of `os.environ`, `os.environb` |
| `sys._version_info` | 6 | declared type of `sys.version_info` |
| `sys._implementation` | 5 | declared type of `sys.implementation` |
| `ctypes._NamedFuncPointer` | 1 | no public return, type argument or attribute type |

#### pip: D private module-level name (top 15 of 0 names)

None.

#### pip: E other (top 15 of 5 names)

| Resolved name (mypy fullname) | Sites | Receiver(s) | Forms | Example |
|---|---:|---|---|---|
| `optparse.Option._long_opts` | 4 | optparse.Option | ref 4 | src/pip/_internal/cli/autocompletion.py:84 |
| `optparse.Option._short_opts` | 4 | optparse.Option | ref 4 | src/pip/_internal/cli/autocompletion.py:84 |
| `urllib.parse._SplitResultBase._replace` | 2 | urllib.parse.SplitResult | call 2 | src/pip/_internal/models/link.py:225 |
| `optparse.OptionParser._get_all_options` | 1 | pip._internal.cli.parser.ConfigOptionParser | call 1 | src/pip/_internal/cli/parser.py:335 |
| `tarfile.TarFile._extract_member` | 1 | tarfile.TarFile | call 1 | src/pip/_internal/utils/unpacking.py:324 |

All E sites, individually:

| Resolved name | Emitted id | Receiver | Form | Why | Site |
|---|---|---|---|---|---|
| `optparse.Option._long_opts` | - | optparse.Option | ref | single-underscore member | src/pip/_internal/cli/autocompletion.py:84 |
| `optparse.Option._long_opts` | - | optparse.Option | ref | single-underscore member | src/pip/_internal/cli/autocompletion.py:124 |
| `optparse.Option._long_opts` | - | optparse.Option | ref | single-underscore member | src/pip/_internal/cli/parser.py:54 |
| `optparse.Option._long_opts` | - | optparse.Option | ref | single-underscore member | src/pip/_internal/cli/parser.py:55 |
| `optparse.Option._short_opts` | - | optparse.Option | ref | single-underscore member | src/pip/_internal/cli/autocompletion.py:84 |
| `optparse.Option._short_opts` | - | optparse.Option | ref | single-underscore member | src/pip/_internal/cli/autocompletion.py:124 |
| `optparse.Option._short_opts` | - | optparse.Option | ref | single-underscore member | src/pip/_internal/cli/parser.py:52 |
| `optparse.Option._short_opts` | - | optparse.Option | ref | single-underscore member | src/pip/_internal/cli/parser.py:53 |
| `optparse.OptionParser._get_all_options` | - | pip._internal.cli.parser.ConfigOptionParser | call | single-underscore member | src/pip/_internal/cli/parser.py:335 |
| `tarfile.TarFile._extract_member` | - | tarfile.TarFile | call | single-underscore member | src/pip/_internal/utils/unpacking.py:324 |
| `urllib.parse._SplitResultBase._replace` | - | urllib.parse.SplitResult | call | single-underscore member | src/pip/_internal/models/link.py:225 |
| `urllib.parse._SplitResultBase._replace` | - | urllib.parse.SplitResult | call | single-underscore member | src/pip/_internal/models/link.py:648 |

#### pip: sites the oracle never counts (outside C36 as the oracle stands)

- `super().name` (SuperExpr, not visited by `Sites`): 32 stdlib-resolving sites; 29 would be NotInSurface (`builtins.object.__init__` 16, `builtins.BaseException.__init__` 7, `optparse.IndentedHelpFormatter.__init__` 1, `optparse.OptionParser.__init__` 1, `html.parser.HTMLParser.__init__` 1, `xmlrpc.client.Transport.__init__` 1); 3 would be a public id (`optparse.HelpFormatter.expand_default` 1, `logging.Formatter.format` 1, `logging.Filter.filter` 1).
- A member read on a stdlib receiver class whose MRO declares no such name (mypy types it through the stub's `__getattr__`, as on `optparse.Values`, `types.ModuleType`, `types.SimpleNamespace`, `_thread._local`, `ctypes.CDLL`, or reports an attribute error; nothing emitted, nothing counted): 341; by receiver: `optparse.Values` 329, `types.SimpleNamespace` 4, `_thread._local` 3, `types.ModuleType` 2, `xmlrpc.client.ServerProxy` 1, `builtins.OSError` 1, `ctypes.CDLL` 1; top names (`optparse.Values.cache_dir` 16, `optparse.Values.target_dir` 13, `optparse.Values.isolated_mode` 13, `optparse.Values.release_control` 12, `optparse.Values.features_enabled` 10, `optparse.Values.verbose` 9, `optparse.Values.requirements` 9, `optparse.Values.ignore_requires_python` 9).
- A member read on a receiver that is neither Any nor a class (no TypeInfo; nothing emitted, nothing counted): 113 (untyped 72, TypeType 36, UnboundType 3, TypeVarType 1, CallableType 1; `untyped` = mypy never type-checked the expression, e.g. a `sys.platform` branch unreachable on linux).

### borg

Oracle rows emitted (linux, TSV id rows, excluding `#file`/`#count`): **6305** over 108 files. Not-in-surface sites: **124** (124 NotInSurface, 0 emitted ids absent from the surface); as `#count not-in-surface` lines (one per file:line) they would be **122**.

| Category | Sites | Distinct resolved names | `#count` lines (file:line) |
|---|---:|---:|---:|
| A dunder | 26 | 8 | 24 |
| B private receiver, reachable | 12 | 5 | 12 |
| C private receiver, unreachable | 84 | 3 | 84 |
| D private module-level name | 2 | 1 | 2 |
| E other | 0 | 0 | 0 |
| total | 124 | 17 | 122 |

#### borg: A dunder (top 15 of 8 names)

| Resolved name (mypy fullname) | Sites | Receiver(s) | Forms | Example |
|---|---:|---|---|---|
| `builtins.object.__class__` | 12 | borg.fslocking.ExclusiveLock, borg.fslocking.Lock, borg.fslocking.TimeoutTimer, borg.legacy.remote.LegacyRemoteRepository, borg.legacy.repository.LegacyRepository, borg.repository.Repository, borg.storelocking.Lock, builtins.BaseException, builtins.Exception | ref 12 | src/borg/fslocking.py:48 |
| `types.ModuleType.__name__` | 4 | types.ModuleType | ref 4 | src/borg/helpers/misc.py:55 |
| `builtins.object.__doc__` | 3 | borg.helpers.errors.BorgWarning, borg.helpers.errors.ErrorBase | ref 3 | src/borg/archiver/__init__.py:161 |
| `builtins.BaseException.__traceback__` | 2 | builtins.BaseException | ref 2 | src/borg/helpers/process.py:155 |
| `builtins.object.__dict__` | 2 | borg.helpers.parseformat.CompressionSpec, borg.helpers.parseformat.Location | ref 2 | src/borg/helpers/parseformat.py:216 |
| `contextlib.AbstractContextManager.__enter__` | 1 | contextlib._GeneratorContextManager | call 1 | src/borg/helpers/process.py:267 |
| `contextlib._GeneratorContextManager.__exit__` | 1 | contextlib._GeneratorContextManager | call 1 | src/borg/helpers/process.py:272 |
| `logging.Handler.__init__` | 1 | logging.Handler | call 1 | src/borg/logger.py:100 |

Dunder split: explicit calls 3 (`Base.__x__(self, ...)` on a class reference: 1; `obj.__x__(...)` on an instance: 2); other forms 23 (ref 23). Module-level dunders (no receiver): 0. The oracle emits no implicit dunder (`with`, operators, `for`): it visits only NameExpr and MemberExpr, and `super().__x__` (a SuperExpr) is not visited at all (see below).

Dunder member names: `__class__` 12, `__name__` 4, `__doc__` 3, `__dict__` 2, `__traceback__` 2, `__enter__` 1, `__exit__` 1, `__init__` 1

#### borg: B private receiver, reachable (top 15 of 5 names)

| Resolved name (mypy fullname) | Sites | Receiver(s) | Forms | Example |
|---|---:|---|---|---|
| `_hashlib.HASH.digest` | 6 | _hashlib.HASH | call 6 | src/borg/crypto/key.py:443 |
| `_hashlib.HASH.hexdigest` | 3 | _hashlib.HASH | call 3 | src/borg/crypto/keymanager.py:43 |
| `_hashlib.HASH.update` | 1 | _hashlib.HASH | call 1 | src/borg/crypto/keymanager.py:42 |
| `shutil._ntuple_diskusage.free` | 1 | shutil._ntuple_diskusage | ref 1 | src/borg/legacy/repository.py:699 |
| `tempfile._TemporaryFileWrapper.fileno` | 1 | tempfile._TemporaryFileWrapper | call 1 | src/borg/xattr.py:45 |

Private receiver classes (3):

| Private receiver class | Sites | Public function(s) returning it (ret-top) |
|---|---:|---|
| `_hashlib.HASH` | 10 | `hashlib.file_digest`, `hashlib.md5`, `hashlib.new`, `hashlib.sha1` (+8) |
| `shutil._ntuple_diskusage` | 1 | `shutil.disk_usage` |
| `tempfile._TemporaryFileWrapper` | 1 | `tempfile.NamedTemporaryFile` |

#### borg: C private receiver, unreachable (top 15 of 3 names)

| Resolved name (mypy fullname) | Sites | Receiver(s) | Forms | Example |
|---|---:|---|---|---|
| `os._Environ.get` | 82 | os._Environ | call 82 | src/borg/archiver/__init__.py:512 |
| `os._Environ.copy` | 1 | os._Environ | call 1 | src/borg/cockpit/runner.py:38 |
| `sys._implementation.name` | 1 | sys._implementation | ref 1 | src/borg/platformflags.py:25 |

Private receiver classes (2):

| Private receiver class | Sites | Reachable otherwise? |
|---|---:|---|
| `os._Environ` | 83 | declared type of `os.environ`, `os.environb` |
| `sys._implementation` | 1 | declared type of `sys.implementation` |

#### borg: D private module-level name (top 15 of 1 names)

| Resolved name (mypy fullname) | Sites | Receiver(s) | Forms | Example |
|---|---:|---|---|---|
| `os._exit` | 2 | - | call 2 | src/borg/helpers/process.py:54 |

#### borg: E other (top 15 of 0 names)

None.

#### borg: sites the oracle never counts (outside C36 as the oracle stands)

- `super().name` (SuperExpr, not visited by `Sites`): 23 stdlib-resolving sites; 13 would be NotInSurface (`builtins.object.__init__` 8, `argparse.Action.__init__` 3, `builtins.BaseException.__init__` 1, `unittest.result.TestResult.__init__` 1); 10 would be a public id (`tarfile.TarInfo.create_pax_header` 2, `_io._IOBase.close` 2, `builtins.dict.items` 1, `_io._TextIOBase.read` 1, `_io._TextIOBase.write` 1, `json.encoder.JSONEncoder.default` 1).
- A member read on a stdlib receiver class whose MRO declares no such name (mypy types it through the stub's `__getattr__`, as on `optparse.Values`, `types.ModuleType`, `types.SimpleNamespace`, `_thread._local`, `ctypes.CDLL`, or reports an attribute error; nothing emitted, nothing counted): 17; by receiver: `types.ModuleType` 8, `builtins.Exception` 2, `builtins.str` 2, `logging.Logger` 2, `builtins.BaseException` 1, `os.stat_result` 1, `http.server.ThreadingHTTPServer` 1; top names (`builtins.Exception.__name__` 2, `builtins.str.match` 2, `logging.Logger.json` 2, `types.ModuleType.doc_mode` 1, `types.ModuleType.itn` 1, `types.ModuleType.calc_chksums` 1, `builtins.BaseException.__name__` 1, `types.ModuleType._uid2user` 1).
- A member read on a receiver that is neither Any nor a class (no TypeInfo; nothing emitted, nothing counted): 56 (untyped 23, NoneType 17, CallableType 14, TypeType 2; `untyped` = mypy never type-checked the expression, e.g. a `sys.platform` branch unreachable on linux).

## Surprises

1. **No emitted id is missing from the surface.** The ID count is 0 in both corpora (`classify.py`, the "emitted ids absent from the surface" figure). So the recall-side `not-in-surface` check (03-program-design §recall.py) currently has nothing to catch on pip or borg. C36's exit 3 would fire only on the oracle's `NotInSurface` sentinel: 105 sites on pip and 124 on borg (101 and 122 `#count` lines).

2. **The single largest name is `os.environ.get`, and B as defined does not cover it.**
   - `os.environ` is a public *variable* whose declared type is the private `os._Environ`. No public function returns `os._Environ`, so its sites fall in C: 100 of the 229 sites, 18 in pip and 82 in borg.
   - `sys.version_info` and `sys.implementation` behave the same way.
   - Counting public variable and attribute types as well (`var-top`) moves 118 of the 119 C sites into reachable. That is 151 of the 229 not-in-surface sites instead of 33.
   - The cost is 622 new surface items instead of 428, on the whole-surface estimate.

3. **Dunders are mostly attribute reads, not calls.**
   - `__class__` accounts for 33 of the 63 A sites.
   - There are only 13 explicit dunder calls (10 in pip, 3 in borg): `object.__setattr__(self, …)`, `logging.Handler.__init__(self)`, `x.__enter__()`/`__exit__()`, and `d.__iter__()`.
   - The oracle does not visit `super().name` (a `SuperExpr`) at all. The probe adds `visit_super_expr` and finds 55 stdlib-resolving `super()` sites: 32 in pip and 23 in borg.
   - 42 of them would be `NotInSurface` (29 in pip, 13 in borg). 41 are `__init__`, mostly `builtins.object.__init__`. The other one is a single-underscore `_open` in pip.
   - The other 13 (3 in pip, 10 in borg) resolve to a public id, for example `logging.Formatter.format`, `json.encoder.JSONEncoder.default` and `tarfile.TarInfo.create_pax_header`. They are missing from the oracle today with no count.
   - If slice 4 visits `SuperExpr`, category A grows by 41 and E by 1.

4. **D is almost empty.** The only private module-level name is `os._exit`, with 2 sites in borg. E is pip only:
   - `optparse` internals: `_long_opts`, `_short_opts`, `_get_all_options`;
   - `tarfile.TarFile._extract_member`;
   - the namedtuple API method `SplitResult._replace`.

5. **The committed surface has 143 `<field>-redefinition` items across 32 classes.**
   - Example: `decimal.DecimalTuple.digits-redefinition`, `attribute`. These are mypy's internal names for shadowed NamedTuple field symbols. `Resolver._members` does not filter them.
   - Commands: `grep -c -- '-redefinition' coverage/python-api-surface.txt` gives 143, and `grep -v '^#' coverage/python-api-surface.txt | cut -f1 | grep -- '-redefinition' | sed 's/\.[^.]*$//' | sort -u | wc -l` gives 32.
   - They are not API names, so no site can ever resolve to them. It is an item-enumeration defect outside this question, and the estimate above leaves them out.

6. **pip reads 329 `optparse.Values` attributes that the oracle drops without any count.** Examples: `options.cache_dir` and `options.target_dir`. The stub types them through `Values.__getattr__`, so they are not stdlib definitions. They are also not counted as `any`, so they sit outside every C36 category.

Nothing under `tools/`, `build/`, `coverage/` or `maps/` was changed. Only this file was added.
