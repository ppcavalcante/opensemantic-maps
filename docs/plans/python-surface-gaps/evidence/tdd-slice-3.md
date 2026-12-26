# TDD evidence, slice 3 (classify the 611 unreviewed ids whose last part does not start with `_`)

The check is the slice 3 witness step (1), `coverage.py --list unreviewed` filtered to ids whose
last dotted part does not start with `_`. Each group's red is its ids as listed unreviewed
before the group's `maps/python.yaml` lines were added; its green is the same listing after.
Command (from the repository root):
`.venv/bin/python build/coverage.py maps/python.yaml --list unreviewed | cut -f1 | grep -cvE '\._[^.]*$'`

Red for the whole slice, before any change: witness (1) printed `611`; witness (2) printed `0`.

tdd: slice-3 group ssl-urllib (50 ids) — red: coverage.py --list unreviewed listed 50 of the 50 group ids (witness (1): 611) — green: coverage.py --list unreviewed lists 0 of them (witness (1): 561) passed
tdd: slice-3 group asyncio (74 ids) — red: coverage.py --list unreviewed listed 74 of the 74 group ids (witness (1): 561) — green: coverage.py --list unreviewed lists 0 of them (witness (1): 487) passed
tdd: slice-3 group import-system (62 ids) — red: coverage.py --list unreviewed listed 62 of the 62 group ids (witness (1): 487) — green: coverage.py --list unreviewed lists 0 of them (witness (1): 425) passed
tdd: slice-3 group twins (13 ids) — red: coverage.py --list unreviewed listed 13 of the 13 group ids (witness (1): 425) — green: coverage.py --list unreviewed lists 0 of them (witness (1): 412) passed
tdd: slice-3 group profiling (108 ids) — red: coverage.py --list unreviewed listed 108 of the 108 group ids (witness (1): 412) — green: coverage.py --list unreviewed lists 0 of them (witness (1): 304) passed
tdd: slice-3 group os-platform (101 ids) — red: coverage.py --list unreviewed listed 101 of the 101 group ids (witness (1): 304) — green: coverage.py --list unreviewed lists 0 of them (witness (1): 203) passed
tdd: slice-3 group net-clients (20 ids) — red: coverage.py --list unreviewed listed 20 of the 20 group ids (witness (1): 203) — green: coverage.py --list unreviewed lists 0 of them (witness (1): 183) passed
tdd: slice-3 group data (101 ids) — red: coverage.py --list unreviewed listed 101 of the 101 group ids (witness (1): 183) — green: coverage.py --list unreviewed lists 0 of them (witness (1): 82) passed
tdd: slice-3 group language (82 ids) — red: coverage.py --list unreviewed listed 82 of the 82 group ids (witness (1): 82) — green: coverage.py --list unreviewed lists 0 of them (witness (1): 0) passed

After `build/fmt_map.py maps/python.yaml` (canonical quoting on 7 of the new lines; no id
changed), rerun on the final map: witness (1) printed `0`; witness (2) printed `2`.
