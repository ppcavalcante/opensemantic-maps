# repo-view: corpus.yaml (Gate 3 grounding)

sf-repo-view, 2026-10-22, branch express-map at a61db84. Manual tier: the packet gave SMTC as UNHEALTHY, so only native read-only tools were used. The file is 63 lines. Its only parser is tools/corpus.py `load()` (36-72), which also reaches it through tools/oracle/java/deps/make-lock.sh:43-44.

## Declarations

| Decl | Lines | Fields |
|---|---|---|
| `corpora:` | 4 | top-level list |
| caddy, filebrowser, gotify, memos, shiori | 5-24 | name, repo, commit, `langs: [go]` |
| jinja | 25-28 | `langs: [python]` (bundled-rule baseline only) |
| stapler, remoting | 29-39 | `langs: [java]`, `paths` |
| pip, borg | 40-51 | `langs: [python]`, `paths`, `exclude` |
| **pm2** | **52-56** | `repo: https://github.com/Unitech/pm2`, `commit: cd6b1b4c…` (v7.0.4, js-map C7), `langs: [javascript]`, `paths: [lib/, bin/, index.js]`, with no exclude |
| **verdaccio** | **57-63** | `repo: https://github.com/verdaccio/verdaccio`, `commit: 8e9efd1a…` (main 2026-10-08, C7), `langs: [javascript]`, `paths: [packages/]`, `exclude: ["*/test/*", "*/tests/*", "*/e2e/*", "*-test*/*", "packages/ui-components/", "packages/plugins/ui-theme/"]` |

## JS entry fields

The JS entries use only `name`, `repo`, `commit`, `langs`, `paths` and `exclude`, which are exactly the `Corpus` namedtuple's fields (tools/corpus.py:21).

- There is **no** typing-set or major field (C15's `express4`/`express5`).
- There is **no** per-map list (C26).
- `load()` ignores unknown keys, so adding such a field is silent until `Corpus` and `load` read and validate it.
- The Makefile does not read corpus.yaml for corpus names: `JS_CORPORA` (Makefile:393) and the hard-coded `js-deps` loop (Makefile:199) are separate lists.
