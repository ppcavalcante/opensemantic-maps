# Contributing

Issues and pull requests are welcome. For a security problem, use the private
route in `SECURITY.md` instead of an issue.

## The rules of the repository

- `maps/<lang>.yaml` is the source. Everything under `rules/` and
  `tests/<lang>/generated/` is generated from it by `make generate`; never edit
  those by hand. A generated file carries a `# GENERATED` header, and
  `make check` fails when one differs from a fresh build.
- `make check` must pass on your branch. It validates the maps, checks that the
  generated output and the coverage reports are current, and runs the unit and
  rule tests. Set it up as the README's "Install" section says.
- The role and facet vocabulary in `schema/roles.yaml` is closed. A new facet
  needs at least two languages that exhibit it; say which in the pull request.
- Every map entry is labelled with the rules in `schema/roles.yaml`, and every
  excluded symbol gets a written reason. Do not leave a symbol unreviewed to
  make a number look better.
- A recall or precision number in a pull request says how it was measured
  (`tools/recall.py`, `tools/floor.py` or `make regress`), on which corpus and
  commit.

## How pull requests are reviewed

The maintainers read a pull request's diff before running any of its code.
That includes `make check`, the Makefile, the scripts in `tools/` and `build/`,
and the test fixtures: nothing from a pull request runs on a maintainer's
machine before its diff has been read. Changes to `CLAUDE.md`, the Makefile,
`tools/`, `build/` and `.github/` need the code owner's review
(`.github/CODEOWNERS`).

Keep a pull request to one change, and say in its description what you ran.
