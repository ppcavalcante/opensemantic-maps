# repo-view: .gitignore (Gate 3 grounding)
<!-- sf-repo-view result, 2026-11-11, HEAD 4fb96b6, manual tier (SMTC unhealthy); saved by the main agent from the returned report -->

sf-repo-view, 2026-11-11, HEAD `4fb96b6`, **manual tier**. Verdict: FAILED on the SMTC leg (not run, by instruction). The file has 18 lines and is unchanged since `9fb65b7`.

## Entries

| Line | Entry | What it ignores |
|---|---|---|
| :1-2 | comment | `corpus/` comes from `tools/fetch-corpus.sh`. Git has no trailing comments: a `# …` written after a pattern becomes part of the pattern. |
| :3 | `corpus/` | the pinned corpora |
| :4 | `scan-results/` | `$(SCRATCH)`: every regress output, `js-map/regress/`, `express-map/feasibility/` and the freeze snapshots |
| :5 | `__pycache__/` | |
| :6 | `*.pyc` | |
| :7 | `.DS_Store` | |
| :8 | `.venv/` | the tool venv (`$(PY)`) |
| :9 | `.venv-oracle/` | the Python oracle venv |
| :10-11 | comment, then `.java-deps/` | the Java corpora's jars (`make java-deps`) |
| :12-13 | comment, then `tools/oracle/javascript/node_modules/` | the JS tool package's tree (`make js-tool`) |
| :14-15 | comment, then `.js-deps/` | the JS corpora's dependency trees (`make js-deps`) |
| :16 | blank | |
| :17-18 | comment, then `.claude/` | local agent tooling |

The Gate 2 citations `.gitignore:9-15` (§9 item 21) and `:10-15` (§5) still hold.

## PHP change targets (02-architecture.md row "`.gitignore`", C35)

- **Add `.php-deps/`** after :15, with its own comment line above it (never a trailing comment, per :2). Following the style of :10-15: `# PHP corpora's dependency trees, fetched by \`make php-deps\` from the reviewed locks` on one line, then `.php-deps/` on the next.
- **The pinned `phpstan.phar`.** If `make php-tool` stores it inside the tree, it needs an entry like `tools/oracle/javascript/node_modules/` at :13. 02-architecture.md does not name its location; Gate 3 must.
- **"The per-run directories"** (row 84; C31, C32: the fresh 0700 cwd, `TMPDIR` and `tmpDir`). If they live under `scan-results/`, :4 already covers them. If they come from `mktemp` outside the repository, no entry is needed. Gate 3 should name the location, and the entry follows from it.

**SMTC receipt:** no SMTC leg ran (your instruction). Native `Read` of `.gitignore`. Manual tier.

---
