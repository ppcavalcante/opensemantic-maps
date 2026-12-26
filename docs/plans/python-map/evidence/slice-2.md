# Slice 2: the committed Python surface (3 platforms plus removed modules)

Branch `python-map`, base `27bb5e2`. One implementation subagent built it under sf-tdd. It went through two code-review rounds.

## Diff summary

New files:
- `build/surface_python.py`: the CLI `surface_python.py [--previous <surface.txt>]`.
  - It calls `resolve.check_pins`, then runs `resolve.build` for linux, win32 and darwin at 3.14. It merges the three results by id and records `platforms=`.
  - Removed modules come from the typeshed `VERSIONS` file. Each one is built at its last version, batched by version per platform. When a build hits a blocking error, the modules in it are retried one per build. The removed pass keeps only ids under the removed modules themselves.
  - `since` carries forward from `--previous`. A missing file starts every item at `mypy2.3.1`, and one line goes to stderr.
  - When an item's kind differs between platforms, `function` or `class` wins over `variable` or `alias`. The number of such conflicts goes to stderr.
  - The builder exits 1 when it finds zero items, and exits 2 on a `PinError`.
- `coverage/python-api-surface.txt` is generated. It has the GENERATED header, the typeshed digest line, `# split: module` and `# package` lines, and one line per item: `<id>\t<kind>\t<since>\t<deprecated>\t<detail>`. The `detail` field holds `platforms=`, `removed=`, `aliases=`, `bases=` and `returns=`. The `deprecated` column is `yes` or `-`.
- `tests/tools/test_surface.py` holds T9, T10 and the finding tests.

Changed files:
- `tools/oracle/python/resolve.py`:
  - `Item` and `Resolver.items` implement the C18 item rule, the C28 kinds, C43 aliases and C44 bases and returns.
  - `site_id` is changed (see "Differs from the design").
  - `TYPESHED_SHA256` is widened.
- `tests/tools/test_resolve.py`: adds the digest test.
- `Makefile`: adds `surface-python`. It fails early without mypy, writes `….new`, and runs `mv` only after the build succeeds.

## Witness

The main agent ran `make surface-python oracle-test` after the round-1 fixes:
```
surface_python: 21645 items (linux 20806, win32 19919, darwin 20238); removed modules: 144 loaded, 0 not loaded (2851 items); kind differs across platforms: 3
mv coverage/python-api-surface.txt.new coverage/python-api-surface.txt
21645
Ran 39 tests in 135.474s
OK
```
- `grep -c 'aliases=.*os.path.join' coverage/python-api-surface.txt` printed `2` (`ntpath.join` and `posixpath.join`).
- The committed file was copied, `make surface-python` was run again, and `cmp` printed nothing: the two builds are byte-identical.
- `make check` printed `--- passed=57 failed=0 no-fixture=0 ---`, and Go output is unchanged. No diff appears under `rules/`, `tests/go*` or `maps/`, and `coverage/` gains only the new Python surface file.
- An oracle reproducer ran on all three platforms over a scratch fixture. The fixture calls `logging.getLogger().addFilter`, `EmailMessage().set_content`, `subprocess.list2cmdline`, `threading.Lock().acquire()`, `asyncio.SelectorEventLoop().close()` and `http.client.OK`. The oracle emitted 11 ids, and all 11 are lines of the surface.

## Surface size

| Measure | Items |
|---|---:|
| Total | 21,645 |
| Live at 3.14 | 18,794 |
| From 144 removed modules | 2,851 |
| linux (with removed modules) | 20,806 |
| win32 (with removed modules) | 19,919 |
| darwin (with removed modules) | 20,238 |

By kind: method 6,891; attribute 4,439; variable 4,381; function 2,600; class 2,497; property 653; alias 184.

The live count is 1,082 higher than probe-2's 17,712. The difference is the names that round 1's BLOCKER fix admits (see below). C50's per-group sizes were measured on probe-2. Its 3,500-item split check is applied to this file when each classification slice starts.

## tdd lines

Round 0:
```
tdd: test_runs_and_is_byte_identical / test_header / test_complete / test_no_previous_starts_since_at_this_mypy / test_previous_since_carried_forward (T9) — red: AssertionError: 1 != 0 : NotImplementedError: surface_python.py; AssertionError: 0 not greater than or equal to 17000 — green: .venv-oracle/bin/python -m unittest tests.tools.test_surface -v passed
tdd: test_complete (injected-builtins exclusion) — red (mutation: `node.line < 1` guard removed): AssertionError: 'builtins.True' unexpectedly found — green: same command passed
tdd: test_oracle_ids_are_surface_ids (T10) — red: AssertionError: False is not true : …/coverage/python-api-surface.txt missing: run make surface-python — green: same command passed
tdd: test_private_base_after_a_public_one (T10) — red (mutation: `declaring in c.mro` removed from site_id): AssertionError: 'encodings.big5.Codec.read' != 'encodings.big5.StreamReader.read' — green: same command passed
tdd: test_surface_refuses_another_typeshed (T11 surface) — red (mutation: PinError handling removed): resolve.PinError: typeshed digest — green: same command passed
tdd: test_pins_cover_the_mypy_extensions_stub (T11 digest) — red: AssertionError: PinError not raised — green: .venv-oracle/bin/python -m unittest tests.tools.test_resolve -v passed
```
Round 1 fixes:
```
tdd: test_every_site_id_is_an_item (finding 1, T10 property test, all three platforms) — red: AssertionError: Lists differ: ['_codecs.type_check_only -> typing.type_c[1383 chars]IPE'] != [] (linux; win32 and darwin fail the same way) — green: .venv-oracle/bin/python -m unittest tests.tools.test_surface.SharedResolver -v passed
tdd: test_every_site_id_is_an_item (builtins core classes, found by the property test after fix 1) — red: AssertionError: Lists differ: ['sys._object -> builtins.object'] != [] — green: same command passed
tdd: test_public_alias_of_a_private_class_is_that_class (finding 2) — red: AssertionError: 'alias' != 'class' — green: same command passed
tdd: test_kind_prefers_function_or_class_across_platforms (finding 3) — red: AssertionError: 'variable' != 'function' — green: .venv-oracle/bin/python -m unittest tests.tools.test_surface.Surface -v passed
```
The five T9 methods share one `setUpClass` and went red together. In round 1, the property test replaced the single-fixture T10 check `test_oracle_ids_are_surface_ids`, which the reviewer showed passed against the BLOCKER.

## Reviews

**Round 1: code-review FIX FIRST.**

1. **BLOCKER.** `items()` skipped names that are not `module_public` (not in `__all__`). `_public_id` / `site_id` / `_members` counted any name without an underscore as public. The oracle therefore emitted ids the surface lacked: 606 member ids across 100 classes, plus 619 module-level names on linux. Examples: `logging.Filterer.addFilter`, `subprocess.list2cmdline`, `http.client.OK`.
   - **Fix (main-agent decision):** a name defined in place in a public module is an item whatever `__all__` says. `__all__` still decides what a `*` import re-exports. Code calls these names, and completeness is a correctness precondition.
2. **MAJOR.** A public type alias of a private class got no members. Examples: `threading.Lock = _thread.lock`, `socket.SocketType`, `asyncio.unix_events.SelectorEventLoop`/`EventLoop`, `enum.EnumDict`, `ctypes.CField`, `ctypes.wintypes.SMALL_RECT`.
   - **Fix (main-agent decision, C18's "a private definition takes the public name"):** the private class takes its lexicographically first public alias id, as kind `class`, with bases and members. The other spellings go into `aliases=`. An alias of a public class stays kind `alias`.
3. **MINOR.** On a kind conflict, linux's kind was kept, so `ntpath.realpath` came out as a `variable`.
   - **Fix:** `function` and `class` win.

Round 1 judged the implementer's other differences sound (listed below). It found no wrong label from shared spellings. There are six: `os.path.join`, `os.path.realpath`, `os.path.altsep`/`os.altsep`, `asyncio.EventLoop` and `asyncio.SelectorEventLoop`. Each pair means the same operation.

**Round 2: code-review SHIP.**
- Every finding is fixed, with file:line evidence: `resolve.py:317`, `resolve.py:237-251` and `319-321`, `surface_python.py:44` and `118-119`.
- The property test cannot pass against a regression of finding 1. It covers module names and member lookups on every class, on all three platforms.
- The builtins rule is exact. The grep for the injected names prints 0, and the grep for `object`/`bool`/`function` prints 3.
- The choice between two aliases of one class is deterministic (`min` over a set).
- `bases=` and `returns=` go through the renamed id, for example `socket.socket` has `bases=socket.SocketType`.
- Process note: three round-2 reviewers stalled on the stream watchdog, with no result. The router flagged `sf-code-review -> sf-code-review : retry x3`. The approach was then changed: a read-only packet (no mypy builds, only greps) went to the same agent type on another model. It returned SHIP in about 4 minutes. During one stalled run, a win32 oracle run took 19 minutes under contention; alone it took 17.9 s and used 127 MB peak RSS.

## Differs from the design

1. **`site_id`:** a member declared on a private class goes to the nearest public class in the receiver's MRO whose own MRO contains that private class. 03-program-design.md L258 said "first public holder". The old rule sent `encodings.*.StreamReader.read` to `Codec.read`, which is not in the surface. There are 84 such cases in the stdlib.
2. **`TYPESHED_SHA256`** is now `4f10402d…`. It covers `stdlib/**` plus `stubs/mypy-extensions/**` (755 files), because `_Confined` also reads the mypy-extensions stub. The text for C17 and `check_pins` still says stdlib only.
3. **Injected builtins:** a `builtins` name that `builtins.pyi` does not bind is not an item. This excludes `None`, `True`, `False`, `reveal_type`, `reveal_locals` and `__debug__`.
4. **Names outside `__all__`:** a name defined in place counts as an item even when `__all__` leaves it out. This is round 1's finding 1, and it refines C18's "`__all__` honoured" to mean honoured for re-exports.
5. **A public alias of a private class becomes a `class` item** under the alias id. This is round 1's finding 2. C28 maps a public `TypeAlias` to `alias`, and that still holds for an alias of a public class.
6. **Formats:** the `deprecated` column is written `yes`/`-`, and deprecation is ORed across platforms. `platforms=` is always written, in the order linux, win32, darwin.
7. **Division of work:** `Resolver.items()` leaves `platforms` and `removed` empty, and `surface_python.py` fills them in.

## Carried items

To slice 4, needing a decision before C36's `not-in-surface` exit 3:
- Members looked up on a private receiver class that no public name exposes resolve to NotInSurface. An example is `tempfile.NamedTemporaryFile().write`, through `tempfile._TemporaryFileWrapper`. That is 2,406 lookups over 377 receivers on linux.
- The dunder decision from slice 1 (for example `threading.Thread.__init__`) is still open.

Other limits:
- Aliases are recorded only for module-level spellings. A class member re-exported under another name gets no member alias.
- `returns=` keeps only public class ids. `Self` resolves to its class. Other TypeVars, `type[X]` and callables are dropped. `bases=` leaves out `builtins.object`.
- Aliases are not recorded per platform. `os.path.X` names both the ntpath and the posixpath item on every platform. This is harmless while each pair has the same label, and the classification slices must keep it that way.
- The `own` filter in the removed-module pass drops the re-export aliases of removed modules. The effect is negligible.
- C50's group sizes have to be re-measured against this file at the start of slices 10–17.
