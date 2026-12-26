# Slice 2 done: the committed Python surface (3 platforms plus removed modules)

## Delivered

`make surface-python` now writes `coverage/python-api-surface.txt`. It is a committed list of 21,645 Python stdlib items across linux, win32 and darwin, plus 144 removed modules, and two builds of it are byte-identical. "0 unreviewed" will be counted against this list. No map or generator reads it until slice 7. The builder uses `resolve.build` and `check_pins` from slice 1. `Resolver.items` is new. `site_id` changes behaviour (see "Differs from the design" below); the evidence records no signature change. Go output is unchanged.

```diff
+build/surface_python.py           CLI: surface_python.py
                                     [--previous <surface.txt>]
+coverage/python-api-surface.txt   GENERATED; one line per item
+tests/tools/test_surface.py       T9, T10 and the finding tests
 tools/oracle/python/resolve.py    + Item, Resolver.items (C18, C28, C43, C44)
                                   ~ site_id (nearest public holder in the MRO)
                                   ~ TYPESHED_SHA256 widened (+ mypy-extensions)
 tests/tools/test_resolve.py       + the digest test
 Makefile                          + surface-python: fails early without mypy,
                                     writes ....new, runs mv only on success
```

The builder runs `check_pins`, then builds linux, win32 and darwin at 3.14 and merges them by id. It then builds each removed module at its last version (from typeshed `VERSIONS`). `since` carries forward from `--previous`. When that file is missing, every item starts at `mypy2.3.1` and one line goes to stderr. When platforms disagree on an item's kind, `function` or `class` wins. The builder exits 1 when it finds zero items and exits 2 on a `PinError`.

```text
header: GENERATED, typeshed digest, "# split: module" and "# package" lines
item:   <id>\t<kind>\t<since>\t<deprecated>\t<detail>
detail: platforms= removed= aliases= bases= returns=     deprecated: yes | -
```

| Measure | Items |
|---|---:|
| Total | 21,645 |
| Live at 3.14 | 18,794 |
| From 144 removed modules | 2,851 |
| linux / win32 / darwin (with removed modules) | 20,806 / 19,919 / 20,238 |

By kind: method 6,891; attribute 4,439; variable 4,381; function 2,600; class 2,497; property 653; alias 184. The live count is 1,082 higher than probe-2's 17,712. The extra items are the names that round 1's BLOCKER fix admits. C50's 3,500-item split check is applied to this file when each classification slice starts.

Review round 1 (code-review FIX FIRST) forced two real corrections and one minor one:

| Review finding | Now |
|---|---|
| BLOCKER: `items()` skipped names missing from `__all__`, but the oracle treated them as public. The oracle emitted ids the surface lacked: 606 member ids across 100 classes, plus 619 module-level names on linux, e.g. `subprocess.list2cmdline`, `logging.Filterer.addFilter`, `http.client.OK` | Main-agent decision: a name defined in place in a public module is an item whatever `__all__` says. `__all__` still decides what a `*` import re-exports. |
| MAJOR: a public alias of a private class got no members, e.g. `threading.Lock = _thread.lock`, `socket.SocketType`, `enum.EnumDict` | Main-agent decision (C18's "a private definition takes the public name"): the private class takes the lexicographically first public alias id as kind `class`, with bases and members. The other spellings go into `aliases=`. An alias of a public class stays `alias`. |
| MINOR: on a kind conflict linux's kind won, so `ntpath.realpath` was a `variable` | `function` and `class` win |

The reviewer showed that the old single-fixture T10 check, `test_oracle_ids_are_surface_ids`, passed against the BLOCKER. A property test replaced it: `test_every_site_id_is_an_item` checks that every oracle id is an item, covering module names and member lookups on every class, on all three platforms. Before the fix it failed with `AssertionError: Lists differ: ['_codecs.type_check_only -> typing.type_c[1383 chars]IPE'] != []`. After fix 1 it then caught `['sys._object -> builtins.object']`, and that was fixed in the same round.

These differences from the design were recorded in the evidence, and round 1 judged them sound:
- `site_id` sends a member of a private class to the nearest public class in the receiver's MRO whose own MRO contains that private class. The design said "first public holder", which sent `encodings.*.StreamReader.read` to `Codec.read`, an id that is not in the surface. The stdlib has 84 such cases.
- `TYPESHED_SHA256` is now `4f10402d…` and covers `stdlib/**` plus `stubs/mypy-extensions/**` (755 files).
- A `builtins` name that `builtins.pyi` does not bind is not an item: `None`, `True`, `False`, `reveal_type`, `reveal_locals`, `__debug__`.
- Names outside `__all__` and public aliases of private classes are handled as in the table above. This refines C18 and C28.
- Formats: `deprecated` is `yes`/`-`, ORed across platforms. `platforms=` is always written, in the order linux, win32, darwin.
- `Resolver.items()` leaves `platforms` and `removed` empty, and `surface_python.py` fills them in.

## Proof

| Promise | Witness | Observed |
|---|---|---|
| T9, T10 and the finding tests pass | `make surface-python oracle-test`, run after the round-1 fixes | `surface_python: 21645 items (linux 20806, win32 19919, darwin 20238); removed modules: 144 loaded, 0 not loaded (2851 items); kind differs across platforms: 3`, then `Ran 39 tests in 135.474s` / `OK` |
| Aliases recorded (the plan asked for at least `1`) | `grep -c 'aliases=.*os.path.join' coverage/python-api-surface.txt` | `2` (`ntpath.join` and `posixpath.join`) |
| Deterministic | copy the committed file, run `make surface-python` again, `cmp` | no output: byte-identical |
| Oracle ids are surface ids on real calls | oracle on a scratch fixture, all three platforms (`logging.getLogger().addFilter`, `EmailMessage().set_content`, `subprocess.list2cmdline`, `threading.Lock().acquire()`, `asyncio.SelectorEventLoop().close()`, `http.client.OK`) | 11 ids emitted; all 11 are lines of the surface |
| Go output unchanged | `make check` | `--- passed=57 failed=0 no-fixture=0 ---`; no diff under `rules/`, `tests/go*`, `maps/`; `coverage/` gains only the Python surface file |
| Review | code-review, 2 rounds | round 1 FIX FIRST, round 2 SHIP |

Before this slice, the plan's witness failed because the `surface-python` target did not exist. Every test records a red line: an unimplemented stub, a failed assertion, or a mutation.

Process: three round-2 reviewers stalled on the stream watchdog and returned no result. The router flagged `sf-code-review -> sf-code-review : retry x3`. The approach then changed: a read-only packet (greps only, no mypy builds) went to the same agent type on another model. It returned SHIP in about 4 minutes, citing `resolve.py:317`, `resolve.py:237-251` and `319-321`, and `surface_python.py:44` and `118-119`. During one stalled run, a win32 oracle run took 19 minutes under contention. Run alone, it took 17.9 s and used 127 MB peak RSS.

Evidence limits:
- The witness ran after the round-1 fixes. Round 2 was read-only, so it re-ran no build or test.
- The oracle reproducer used a scratch fixture that is not in the slice's files.
- Every `make oracle-test` needs network access to PyPI (T31).

## Limits

**Carried to slice 4. One user decision is needed before C36's fail-closed `not-in-surface` count (exit 3):**
- Members looked up on a private receiver class that no public name exposes resolve to NotInSurface. For example, `tempfile.NamedTemporaryFile().write` goes through `tempfile._TemporaryFileWrapper`. On linux that is 2,406 lookups over 377 receivers.
- Dunders such as `threading.Thread.__init__` also resolve to NotInSurface. This has been open since slice 1.

Also:
- Aliases are recorded only for module-level spellings. A class member re-exported under another name gets no member alias.
- `returns=` keeps only public class ids, and `Self` resolves to its class. Other TypeVars, `type[X]` and callables are dropped. `bases=` leaves out `builtins.object`.
- Aliases are not recorded per platform: `os.path.X` names both the ntpath and the posixpath item on every platform. This is harmless while each pair has the same label, and the classification slices must keep it that way. There are six shared spellings. Round 1 found no wrong label from them.
- The removed-module pass drops the re-export aliases of removed modules. The evidence calls the effect negligible.
- C50's group sizes must be re-measured against this file at the start of slices 10-17.
- The text for C17 and `check_pins` still says the digest covers stdlib only.

## Next

Slice 3 delivers pinned, verified, scoped corpora. `corpus.py` fetches pip and borg at full SHAs, refuses wrong or dirty trees, and lists only in-scope `.py` files. `limit.py` bounds a child process. The slice depends only on slice 1 (`make unit`) and changes no Go output (C52). Go's pins become full SHAs of the same commits.

```diff
+tools/corpus.py                fetch | verify | files --refused;
                                --config, --corpus-dir (C57)
~tools/fetch-corpus.sh          becomes a wrapper around corpus.py fetch
+tools/limit.py                 bounds a child's run
~corpus.yaml                    every pin a full SHA;
                                + pip, borg with paths/exclude
+tests/tools/test_corpus.py
+tests/tools/test_limit.py
+docs/plans/python-map/evidence/corpus-1.md
                                re-measures gate-2-qa N5 at the pins
```

The pins are pip `892d13b34a20b3244a05d90622bbb5bf8e7ccf46` and borg `0dd454d7f8147e901ba8a20ea3fbb14891e4b23c` (C56). Witness (planned, not yet run):
1. `make unit` prints `OK` for T19, T20, T21 (the corpus cases) and T22 (the `limit.py` cases).
2. `tools/fetch-corpus.sh` fetches pip and borg.
3. Run with the repo's `.venv` Python, `corpus.py verify` exits 0 for each of pip, borg, caddy, filebrowser, gotify, memos, shiori, jinja and stapler.

Review: security. Its triggers are TM4, TM6, TM7, TM10, TM13 and TM14, because every corpus byte enters through this slice.

## Recommendation

Continue to slice 3. The witness passed, the two builds are byte-identical, code-review ended SHIP, and Go is unchanged. Slice 3 does not depend on the open decision about private receivers and dunders. That decision is needed before slice 4's `not-in-surface` exit.

Slice 2 complete, recorded by router complete-slice, commit `43c9c56` on `python-map` (pushed). Gates 1-4 approved; slices 3-18 open.

Sources: evidence/slice-2.md (diff summary, witness, surface size, tdd lines, both review rounds, differences from the design, carried items); 04-slices.md (Slice 2 and 3 rows, `### Slice 2 interfaces`, `### Slice 3 interfaces`, C52, C56); 00-status.md (slice 2 proof line).

Continue to Slice 3 (pinned, verified, scoped corpora), or what should change?
