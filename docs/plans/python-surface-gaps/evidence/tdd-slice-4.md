# TDD evidence, slice 4 (classify the 127 unreviewed ids whose last part starts with `_`)

The check is the slice 4 witness step (1), `coverage.py`'s unreviewed count, read through
`coverage.py --list unreviewed`. Each group's red is its ids as listed unreviewed before the
group's `maps/python.yaml` lines were added; its green is the same listing after.
Command (from the repository root):
`.venv/bin/python build/coverage.py maps/python.yaml --list unreviewed | cut -f1 | grep -cxFf <group ids>`

Red for the whole slice, before any change: witness (1) printed
`coverage/python-coverage.json: 23134 symbols — mapped 2262, excluded 20745, unreviewed 127 (99.45% reviewed); packages done 614/656`.

tdd: slice-4 group crosscheck-imported (11 ids) — red: coverage.py --list unreviewed listed 11 of the 11 group ids (unreviewed total: 127) — green: coverage.py --list unreviewed lists 0 of them (unreviewed total: 116) passed
tdd: slice-4 group asyncio-internals (21 ids) — red: coverage.py --list unreviewed listed 21 of the 21 group ids (unreviewed total: 116) — green: coverage.py --list unreviewed lists 0 of them (unreviewed total: 95) passed
tdd: slice-4 group concurrent-futures (18 ids) — red: coverage.py --list unreviewed listed 18 of the 18 group ids (unreviewed total: 95) — green: coverage.py --list unreviewed lists 0 of them (unreviewed total: 77) passed
tdd: slice-4 group multiprocessing (14 ids) — red: coverage.py --list unreviewed listed 14 of the 14 group ids (unreviewed total: 77) — green: coverage.py --list unreviewed lists 0 of them (unreviewed total: 63) passed
tdd: slice-4 group runtime (20 ids) — red: coverage.py --list unreviewed listed 20 of the 20 group ids (unreviewed total: 63) — green: coverage.py --list unreviewed lists 0 of them (unreviewed total: 43) passed
tdd: slice-4 group library-helpers (43 ids) — red: coverage.py --list unreviewed listed 43 of the 43 group ids (unreviewed total: 43) — green: coverage.py --list unreviewed lists 0 of them (unreviewed total: 0) passed

After `build/fmt_map.py maps/python.yaml` (canonical order and 3 new section headers; no id
changed), rerun on the final map: witness (1) printed `… mapped 2265, excluded 20869, unreviewed 0
(100.0% reviewed); packages done 656/656`; witness (2) printed `2` (it was `0` at the start: both ids
were in the starting unreviewed list).
tdd: slice-4 fix multiprocessing.spawn._main mapped sink/deserialize (QA: forkserver._serve_one also calls it, forkserver.py L393) — red: coverage.py --list mapped listed 0 of 1 (it was in --list excluded: 1) — green: coverage.py --list mapped lists 1 of 1 (--list excluded: 0) passed
Rerun on the corrected map (sha256 ccaf30b1…1081): witness (1) printed `… mapped 2266, excluded 20868, unreviewed 0 (100.0% reviewed); packages done 656/656`; witness (2) printed `2`; `make generate && make check` exit 0 (`passed=70 failed=0`); `make regress` exit 0, pip 92.3% / borg 93.4%, `source-sink` lists identical to the first run.
