# Slice 4: oracle safety counts, receiver forms, and the Q17 surface extension

Branch `python-map`, base `ec58e0b`. One implementation subagent built it under sf-tdd. It went through one measurement probe (probe-4), one user decision (Q17), and five security rounds.

## Q17 (user decision, 2026-09-24)

probe-4 (`evidence/probe-4.md`) found this: as designed, the fail-closed `not-in-surface` count (C36, exit 3) would have stopped both corpora. There were 105 such sites in pip and 124 in borg, and `oracle.py` dropped them silently. More than half were members of private classes that public API hands out: `os.environ.get` alone had 100 sites, plus `hashlib.md5().hexdigest()` and `NamedTemporaryFile().write`. The user agreed to option 1, recorded in `00-status.md`:
- A private class that a public item reaches (through a return type, or the declared type of a public variable, attribute or property; transitively) becomes a surface item under its own private id, with its members.
- Dunder sites and private names get their own `#count dunder` / `#count private-name` lines and never fail a run.
- Anything else stays `not-in-surface`.

The same decision folded three defects that probe-4 found into this slice:
- The oracle did not visit `super().x`.
- mypy's `-redefinition` pseudo-members were in the surface.
- Reads typed through `__getattr__` were dropped without a count.

## Diff summary

- **`tools/oracle/python/resolve.py`:**
  - The Q17 reachability: classes and members, `returns=` naming private classes, and a new `type=` detail for variables, attributes and properties.
  - Non-identifier member names are filtered out.
  - `is_stub_of`: a module counts as stdlib only when its real path is its own pinned stub (security F1).
  - `read_versions` moved here from `surface_python.py`.
  - New `Resolver` members: `all_items`, `module_of`, `is_stdlib`, `shadows`, `shadowed`, `reachable`.
- **`tools/oracle/python/oracle.py`:**
  - New `#count` categories: `dunder`, `private-name`, `not-in-surface` (it used to drop these silently), and `ambiguous`.
  - `shadowed` means a stdlib-named import that resolved to a file other than its stub. An import that resolved nowhere stays `any` (F5).
  - `any` now also covers reads through a stdlib `__getattr__`.
  - The oracle visits `super().x`.
  - `--receiver-forms <tsv>` (C47) writes the fifth `guarded`/`unguarded` column. Guard modules come from the owner plus its public subclasses, and a guard import counts by prefix.
  - The `--files` guard now requires `isprintable()` (F6).
  - `Sites.declaring` / `_maybe_absent` produce `ambiguous` (see Reviews).
- **`build/surface_python.py`:** adds `# package` lines for the private modules that own reachable classes, and uses `resolve.read_versions`.
- **`coverage/python-api-surface.txt`:** regenerated.
- **`tests/tools/test_oracle.py`** (new) covers T12, T15–T18, the T21 oracle case, the receiver forms, super(), and every security finding. **`tests/tools/test_surface.py`** covers the Q17 items and the absence of `-redefinition` ids.
- **Fixtures** under `tests/python/oracle/`: `anytype`, `canary`, `forms`, `platform`, `removed`, `shadow`, `super`, `symlink`, `typeshed_link`, `unloaded`, `annotated`, `assigned`, `typecheck_only`, `override`, `q1_type_checking_else`, `q2_subclass_store`, `q3_factory_store`, `q4_closure_store`, `r1_classvar`, `r2_field_init_false`.
- **`tests/tools/test_corpus.py`**, fixed by the main agent: slice 3's test ran `corpus.py` with the current interpreter. Under `make oracle-test` that is `.venv-oracle`, which has no PyYAML, so 18 tests failed. It now uses the repo's `.venv/bin/python`, as C57 requires (`corpus.py` always runs with `.venv`). The fix was local because it is two lines in a slice-3 file that this slice's witness depends on.

## Surface after this slice

`make surface-python`:
```
surface_python: 22396 items (linux 21512, win32 20642, darwin 20944); removed modules: 144 loaded, 0 not loaded (2882 items); kind differs across platforms: 3
```
- The surface went from 21,645 to 22,396 items: 894 were added and the 143 `-redefinition` items removed.
- By kind: method 7,215; attribute 4,553; variable 4,381; class 2,661; function 2,600; property 802; alias 184.
- 164 reachable private classes with 730 members. On linux at 3.14: 154 classes and 676 members. The probe-4 estimate was about 150 and 622; the difference is the transitive closure.
- 8,694 lines carry `type=`, and 167 `returns=` fields name a private class. No `returns=`, `type=` or `bases=` points at a missing id.
- Two builds are byte-identical.

## Witness (main agent, after the last fix)

```
make oracle-test   -> Ran 104 tests in 231.280s / OK (skipped=1: test_corpus's APFS non-UTF-8 case)
make check         -> --- passed=57 failed=0 no-fixture=0 ---
make surface-python twice -> BYTE-IDENTICAL (22,396 items)
```
The oracle on pip and borg (linux), run with the `corpus.py files` list:

| | pip | borg |
|---|---:|---:|
| site rows | 5,718 | 6,411 |
| ids not in the surface | 0 | 0 |
| any | 735 | 2,710 |
| dunder | 64 | 37 |
| private-name | 12 | 2 |
| removed-module | 17 | 0 |
| not-in-surface | **0** | **0** |
| shadowed | 0 | 0 |
| ambiguous | 0 | 0 |
| unchecked | 0 | 0 |

- Across all four security fix rounds, the pip and borg output stayed byte-identical to the first post-Q17 run: `cmp` after each round.
- `os._Environ.get` appears 18 times in pip and 82 in borg.
- Compared with probe-4, site rows rose by 58 in pip and 106 in borg, as predicted.

Receiver forms on linux (`guarded/unguarded`), which feed slice 5 (T26):

| form | pip | borg |
|---|---:|---:|
| any | 0/752 | 0/2,710 |
| attribute | 220/59 | 179/56 |
| construct | 42/70 | 59/53 |
| local-annotated | 21/101 | 5/9 |
| local-ctor | 389/106 | 244/103 |
| local-other | 167/1,264 | 133/1,458 |
| module | 60/29 | 114/32 |
| parameter | 3/0 | 21/22 |
| parameter-annotated | 119/96 | 17/21 |
| return | 3/8 | 0/0 |
| self | 89/75 | 105/13 |

Note for T26: members owned by `builtins` can never be guarded, because nothing imports `builtins`. They make up 1,867 of 3,673 pip rows and 1,813 of 5,354 borg rows, and most of the unguarded `local-other` rows. borg's `any` share is about 30% of its sites, against about 11% for pip.

## tdd lines

The build:
```
tdd: test_reachable_private_classes_are_items (T9) — red: KeyError: 'os._Environ' — green: .venv-oracle/bin/python -m unittest tests.tools.test_surface passed
tdd: test_every_site_id_is_an_item (T10, broken by Part A) — red: Lists differ: [...155 site ids not in the surface] != [] — green: tests.tools.test_surface.SharedResolver passed
tdd: test_dunder_is_counted (T15) — red: Lists differ: ['builtins.print\tcall\tapp.py\t11'] != ['#count\tdunder\tapp.py\t11', …] — green: tests.tools.test_oracle passed
tdd: test_private_name_is_counted (T15) — red: Lists differ: [] != ['#count\tprivate-name\tapp.py\t12'] — green: same
tdd: test_not_in_surface_is_the_rest (T15) — red: AssertionError: None != 'not-in-surface' — green: same (classifier tested directly; no fixture can reach it after Q17)
tdd: test_read_through_a_stub_getattr_is_any (T15) — red: Lists differ: […] != ['#count\tany\tapp.py\t10', …] — green: same
tdd: test_super_sites (super()) — red: '#count\tdunder\tapp.py\t7' not found — green: same
tdd: test_local_subprocess_is_shadowed (T16) — red: '#count\tshadowed\tapp.py\t4' not found — green: same
tdd: test_unlisted_local_subprocess_is_shadowed (T16 extended) — red: '#count\tshadowed\tapp.py\t4' not found — green: same
tdd: test_telnetlib_is_removed_module (T17) — red: '#count\tremoved-module\tapp.py\t4' not found — green: same
tdd: test_win32_only_site_appears_once (T18) — red under mutation (platform forced to win32): Lists differ: ['linux','win32','darwin'] != ['win32'] — green: same
tdd: test_symlinked_evil_py_adds_nothing (T21 oracle case) — red under mutation (follow_imports="normal" + root "/") — green: same
tdd: test_plugins_in_every_config_are_not_loaded (T12) — red under mutation (build reads corpus mypy.ini): Lists differ: ['…/canary.marker'] != [] — green: same
tdd: test_python_executable_in_config_is_not_run (T12) — red under the same mutation — green: same
tdd: test_seeded_mypy_cache_is_not_read (T12) — red only under the config mutation (see F2) — green: same
tdd: test_mypypath_is_ignored (T12) — red under mutation (MYPYPATH kept, confinement widened) — green: same
tdd: ReceiverForms test_module / construct / return / local_ctor / local_annotated / parameter_annotated / parameter / attribute / self / guarded_and_unguarded (C47) — red: usage error, then Lists differ ['local-other'] != ['<form>'] per form — green: tests.tools.test_oracle.ReceiverForms passed
tdd: test_stdout_is_unchanged_by_the_flag, test_local_other, test_any (C47) — red not observed (default branch / written after the flag existed)
```
The security rework:
```
tdd: test_symlink_into_typeshed_is_shadowed (F1) — red: Lists differ: ['#count\tany\tapp.py\t3'] != ['#count\tshadowed\tapp.py\t3'] — green: tests.tools.test_oracle.Shadowed passed
tdd: test_build_keeps_its_own_cache (F2) — red under the reviewer's mutation: True is not False — green: tests.tools.test_oracle.Canary passed
tdd: test_stdlib_import_that_resolved_nowhere_is_not_shadowed (F5) — red: '#count\tany\tapp.py\t8' not found — green: tests.tools.test_oracle passed
tdd: test_unprintable_entry_exits_2 (F6) — red: AssertionError: 0 != 2 — green: FilesGuard, FilesList passed
tdd: test_bare_annotation_is_ambiguous (F4 → ambiguous) — red: Lists differ: ['subprocess.Popen.communicate\tcall\tapp.py\t6'] != ['#count\tambiguous\tapp.py\t6'] — green: tests.tools.test_oracle.AnnotatedOverride passed
tdd: test_type_checking_only_method_is_ambiguous (N2) — mutation red: Lists differ: [] != ['#count\tambiguous\tapp.py\t7'] — green: same
tdd: test_stored_annotation_is_ambiguous_and_a_dataclass_field_is_the_corpus_member (N1) — two mutation reds — green: same
tdd: test_type_checking_def_with_runtime_else_is_ambiguous (B1b) — mutation red — green: same
tdd: test_store_from_a_subclass_is_ambiguous / _factory_ / _closure_ (B1) — mutation reds: Lists differ: [] != ['#count\tambiguous\tapp.py\t8'] — green: same
tdd: test_plain_override_is_the_corpus_method — mutation red: Lists differ: ['#count\tambiguous\tapp.py\t11'] != [] — green: same
tdd: test_valueless_classvar_is_ambiguous (C1) — red: Lists differ: [] != ['#count\tambiguous\tapp.py\t6'] — green: same
tdd: test_dataclass_field_without_default_or_init_is_ambiguous (C2) — red: Lists differ: [] != ['#count\tambiguous\tapp.py\t7'] — green: same
```
T12, T18 and T21 test behaviour from earlier slices, so their reds were seen only under a temporary mutation of `resolve.py`. Each mutation was reverted, and the file was compared back byte for byte.

## Reviews (security, 5 rounds)

1. **FIX FIRST.** TM1 and I2 held; no corpus code runs. The findings:
   - **F1 (MAJOR, TM3):** a corpus symlink into typeshed (`subprocess.pyi` pointing at another stub) made `subprocess.run` a silent `any`. The `shlex.pyi` variant emitted the made-up id `subprocess.split`.
   - **F2:** the seeded-cache test could not go red.
   - **F3:** `shadowed` is counted eagerly.
   - **F4:** a bare class annotation silently hid a stdlib call. This predates slice 4.
   - **F5:** Any sites were mislabelled `shadowed`.
   - **F6:** the oracle's own `--files` guard accepted tabs.

   F1, F2, F5 and F6 were fixed. **F3 was kept by decision:** the hidden site stays visible as a counted line.
2. **FIX FIRST.** F1, F2, F5 and F6 were confirmed fixed, and F4 was fixed for its reported case. The F4 change introduced:
   - **N1:** an invented site when the annotated name is assigned (`self.x = …`, or a dataclass field).
   - **N2:** a `TYPE_CHECKING`-only method still hid the call.
   - **N3**, a corpus `.pyi` overriding its own `.py`, was recorded by decision: a static oracle cannot be complete against a corpus that hides its own uses.
3. **FIX FIRST.** N1 was fixed only for stores in the class's own methods. **B1:** stores from a subclass, a factory or a closure still invented a site. **B1b:** `TYPE_CHECKING` plus a runtime `else` did the same.
   - The router flagged `sf-security-review -> engineering : rework x3`, so the approach changed. **Main-agent decision:** stop guessing whether a corpus annotation creates an attribute. When the first MRO declaration is a corpus declaration that may be absent at runtime (an annotation-only Var outside dataclass/attrs/NamedTuple/TypedDict, or a mypy-only definition) and a later stdlib class declares the same name, the site gets `#count ambiguous` and no id. The store scan was deleted. A site is never invented and never silently hidden.
4. **FIX FIRST.** B1 and B1b were fixed; every former invented site is now `ambiguous`. Two edges remained:
   - **C1:** a valueless `ClassVar` annotation still hid the call.
   - **C2:** a dataclass `field(init=False)` with no default still hid the call.
5. **CLEAR.** C1 and C2 were fixed. A regression fixture (`exS1`) of neighbouring cases matches runtime, and the earlier fixtures are unchanged.

Scope rule for rounds 3–5, set by the main agent as in slice 3: an issue blocks only if a hostile corpus can trigger it by itself AND it makes the oracle run corpus code, read outside its confinement, corrupt the TSV, or hide or invent a stdlib site in code that is not deliberately evading static analysis.

## Recorded, out of scope

- **N3:** a corpus `.pyi` that is not in the file list overrides its own `.py`.
- **exR3:** a `TYPE_CHECKING`-only class *variable* hides the call.
- **exR4:** a method assigned on an instance (`p.communicate = mine`) is reported as the stdlib method. The oracle did the same before slice 4.
- **Computed names:** for example `getattr(subprocess, "r" + "un")`.
- **F3:** `shadowed` fires more eagerly than runtime import rules; the site stays visible as a count.
- **`--receiver-forms` path:** `open(…, "w")` follows a symlink if an operator points the path inside a corpus tree. This needs the operator's choice.
- **Deleted temp directory:** mypy's search path keeps the deleted temp working directory. Recreating it needs local write access, and `_Confined` blocks reads there anyway.

## Differs from the design

- **C36 categories:** they gain `dunder`, `private-name` and `ambiguous` (Q17 and round 3). recall.py (slice 8) must list them in the TOTAL suffix.
- **`private-name`:** any stdlib definition with a `_`-prefixed part. `not-in-surface` is then unreachable by any fixture on the current surface, so its test calls the classifier directly.
- **`shadowed`:** also covers Any sites in a file that imports a live stdlib module which mypy found in the corpus and skipped. The precedence is shadowed > removed-module > any.
- **`any`:** covers a read only when the first `__getattr__` in the receiver's MRO is a stdlib class's. A read that is a mypy attribute error with no `__getattr__` behind it is still not counted (for example borg's `logging.Logger.json`).
- **Receiver-form rows:**
  - rows are written for member sites only;
  - `any` rows have id `-` and are always unguarded;
  - forms are tried in the order any, self, module, construct/return, attribute, parameter-annotated/parameter, local-annotated, local-ctor, local-other;
  - `self` includes `super()`;
  - `construct` includes any stdlib call result.
- **Guards:** computed from the resolver's own walk, not from reading the surface file. The owner's module is where the class is defined (`json.decoder`, not `json`). A reachable private class is guarded by its own module, so `hashlib.md5().hexdigest()` is unguarded (`_hashlib`).
- **`type=`:** a comma list, like `returns=`.
- **Canary configs:** they name the plugin as `canary_plugin.py`, because mypy runs a plugin only when it is given as a path.

## Carried items

- **To slice 5 (T26):**
  - `builtins` members can never be guarded;
  - borg's `any` share is about 30%;
  - reachable private classes are guarded by their private module.
- **To slice 8 (recall.py):** the three new `#count` categories.
- **To slices 10–17:** C50 group sizes must be re-measured against the 22,396-item surface.
- **Design text:** 03-program-design.md L258 ("first public holder"), C17 and `check_pins` ("stdlib only"), and the C28 alias rule were refined in slices 2 and 4. The evidence files record the actual rules.
