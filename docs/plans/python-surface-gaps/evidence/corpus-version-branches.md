# Older-Python branches in pip and borg (C6)

Measured 2026-09-27 by the main agent, reproduced by Gate 2 QA. Run on the pinned corpora over the regress file lists (`scan-results/<c>.files`):

```sh
(cd corpus/<c> && cat ../../scan-results/<c>.files | xargs grep -nE 'sys\.version_info *(<|>=|>|<=)')
```

- **pip** has 10 version checks. Four of them guard older-Python code: `sys.version_info < (3, 11)` ×3 and `< (3, 12)` ×1, at `compat.py:72`, `freeze.py:12` and `metadata/__init__.py:53,64` (Gate 2 QA's reading). The other six are `>= (3, 11)` ×3, `>= (3, 12)` ×2 and `>= (3, 14)` ×1. `pyproject.toml` has `requires-python = ">=3.10"`.
- **borg** has one version check, `sys.version_info >= (3, 14)`, and none for older Pythons. `pyproject.toml` has `requires-python = ">=3.11"`.

An oracle at 3.14 treats code under `< (3, 11)` and `< (3, 12)` as unreachable, so any stdlib calls in those four pip branches are not scored.
