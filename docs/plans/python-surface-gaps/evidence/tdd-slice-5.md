# TDD evidence, slice 5 (complete: the cross-check 8 → 0; the docs describe the widened surface)

Slice 5 changes no code and no map. Its two checks are the slice 5 witness steps (1)
and (4) (04-slices.md, Witness commands, Slice 5), run from the repository root.

- T53, witness (1). Its red is the same script and `jq | grep -c` run on an archive
  of 88fa712 (`git archive 88fa712 build maps coverage` into `/tmp/xc88/repo`, with
  `/tmp/xc88/opengrep` a symlink to `../opengrep`, so `../opengrep/tests/semgrep-rules/python`
  resolves to the same pinned rules). The script is the committed
  `evidence/crosscheck-static.py`, unchanged. Slices 2–4 made it green before slice 5
  started, so the green was observed at the slice's start (HEAD 3af5f28), not produced
  by a slice 5 edit.
- Witness (4). Its red is the heading count before `docs/BASELINES.md` was edited.

tdd: T53 in-scope cross-check names missing from the surface — red: at 88fa712 witness (1) printed `8` (`distinct names 125 {'mapped': 62, 'excluded': 36, 'not-in-surface': 27}`) — green: `mkdir -p /tmp/xc && .venv/bin/python docs/plans/python-surface-gaps/evidence/crosscheck-static.py; jq … | grep -cxE …` at HEAD 3af5f28 printed `0` (`distinct names 125 {'mapped': 67, 'excluded': 39, 'not-in-surface': 19}`) passed
tdd: witness (4) the BASELINES section slice 5 adds — red: `grep -c '^### Python surface: 3.10–3.15' docs/BASELINES.md` printed `0` before the edit (exit 1) — green: the same command printed `1` after `### Python surface: 3.10–3.15 union (2026-09-29)` was added passed

Final run on the finished doc tree: witness (1) `0`, (3) `0`, (4) `1`; the full suite,
witness (2) `make check`, exit 0 with `--- passed=70 failed=0 no-fixture=0 ---` (14:57 wall,
load 25–31). Outputs in `slice-5.md`, "Witness".
