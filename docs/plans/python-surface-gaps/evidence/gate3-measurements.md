# Gate 3 measurements (2026-09-28)

These values were measured by the Gate 3 QA reviewer (`sf-gate-qa`) in rounds 1 and 2. They are copied here because each QA round overwrites `gate-3-qa.md`.

**Method:** today's resolver (without C8's private-module spellings and without C14), run in `.venv-oracle` through `surface_python.build_items` and `resolve.build`/`Resolver.items`, on linux only, at 3.10–3.15. Structural tier. The scratch scripts were in `/tmp/g3qa2` and are not kept.

## Links and folding (C18)

- **Links:** 55 linked pairs. In 1 pair both ids are items at 3.14 (`typing.TypeVarTuple` / `typing_extensions.TypeVarTuple`). The other 54 pairs have exactly one id that is an item at 3.14.
- **Failures:** 0 two-survivors, 0 chains, 0 ties.
- **Folded members with no counterpart on the survivor: 4.**
  - `asyncio.events.AbstractEventLoopPolicy.get_child_watcher` and `.set_child_watcher`;
  - `asyncio.unix_events.DefaultEventLoopPolicy.get_child_watcher` and `.set_child_watcher`.
  - Stubs: `asyncio/events.pyi` L626–642 defines `AbstractEventLoopPolicy = _AbstractEventLoopPolicy` below 3.14, with `get_child_watcher`/`set_child_watcher` (L637, L640; deprecated, "removed in Python 3.14"). At 3.14 (L616–623) only `get_event_loop`, `set_event_loop` and `new_event_loop` remain. `asyncio/unix_events.pyi` L173–181 follows the same pattern for `DefaultEventLoopPolicy`.
  - At 88fa712 the surface has only the three event-loop members under `asyncio.AbstractEventLoopPolicy` and `asyncio.DefaultEventLoopPolicy` (L1553–1559), and no `child_watcher` id.
- **Also folds:** `importlib.abc.TraversableResources` → `importlib.resources.abc.TraversableResources`.

## Spellings

| Version | Id | Observation |
|---|---|---|
| 3.10 | `importlib.abc.ResourceReader`, `importlib.abc.Traversable` | both are items |
| 3.11 | `importlib.resources.abc.ResourceReader` | `aliases=importlib.abc.ResourceReader,importlib.resources.ResourceReader` |
| 3.11 | `importlib.resources.abc.Traversable` | `aliases=importlib.abc.Traversable` |
| 3.14 | the two `importlib.abc` ids | neither is an item or an alias |
| 3.14 | `_socket.socket` | `_public_id(…)` and `site_id(…)` both return `socket.SocketType` |
| 3.15 | `builtins.sentinel` | `aliases=sentinel,typing_extensions.sentinel` |
| 3.15 | `typing_extensions.sentinel` | not an item |
| 3.10 | `tomllib.loads` | absent (typeshed `VERSIONS`: `tomllib: 3.11-`) |
| 3.11 | `tomllib.loads` | an item |

## Baseline (88fa712)

154 class ids have a `_` part, linux among their `platforms=`, and no `removed=` (`git show 88fa712:coverage/python-api-surface.txt`; also recounted by the main agent with `awk`).

## Round 3: all 18 builds (3 platforms × 3.10–3.15)

These are Structural tier, from the same resolver: without C8 and without C14. The reviewer's script was `/tmp/g3qa3/fold.py` and is not kept.

- **Links:** 59.
  - 3 pairs have both ids as items at 3.14, and C9 keeps both.
  - 56 ids fold.
- **Failures:** 0 two-survivors, 0 chains, 0 ties.
- **Re-owned members: 6.**
  - The 4 linux members above.
  - The win32 pair `asyncio.windows_events.WindowsSelectorEventLoopPolicy.get_child_watcher`/`set_child_watcher`, re-owned as `asyncio.WindowsSelectorEventLoopPolicy.…`.
  - All 6 are items at 3.10–3.13, so each gets `removed=3.14` and no `added=`.
- **The 88fa712 surface** (22,396 ids) contains none of the 56 folded ids, none of their members, no re-owned target, and no `child_watcher` id.
- **One duplicate that is not linked (win32):**
  - `asyncio.windows_events.WindowsProactorEventLoopPolicy` and its `get_child_watcher`/`set_child_watcher` (3.10–3.13) are not linked to `asyncio.DefaultEventLoopPolicy`.
  - That id's 3.14 alias is `asyncio.WindowsProactorEventLoopPolicy` (surface L1556), which is a different spelling.
  - So they stay separate items.
