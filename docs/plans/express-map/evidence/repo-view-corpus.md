# repo-view: tools/corpus.py (Gate 3 grounding)

sf-repo-view, 2026-10-22, branch express-map at a61db84. Manual tier: the packet gave SMTC as UNHEALTHY, so only native read-only tools were used. The file is 257 lines. Its docstring says it is "the only reader of corpus.yaml".

## Top-level declarations

| Decl | Lines | Purpose | Called from |
|---|---|---|---|
| `ROOT` | 19 | repo root | :206-207 |
| `Corpus` (namedtuple) | 21 | `name repo commit langs paths exclude`. **Fixed fields: no slot exists for an extra key** such as an Express major | :37, 71 |
| `NAME` | 23 | `[a-z0-9][a-z0-9-]*` | :51 |
| `SHA` | 24 | 40 lowercase hex characters | :56 |
| `LANGS` | 25 | `go, python, java, javascript` | :59-60 |
| `EXT` | 27-28 | the source extensions per language (JS has 8) | :129 |
| `DECLARATION` | 29 | `.d.ts/.d.mts/.d.cts`, which are never a source | :141 |
| `class ConfigError` | 32-33 | invalid config | :41-47, 131; caught at 217, 237 |
| `load(config)` | 36-72 | `yaml.safe_load` of corpus.yaml, validating name, repo, commit, langs, paths and exclude. **Unknown keys are silently ignored** (only these 6 are read, and nothing rejects extras) | :216; tools/oracle/java/deps/make-lock.sh:43-44; tests/tools/test_corpus.py (`corpus.load`, 2 uses) |
| `GIT`, `GIT_ENV` | 79-80 | a hardened git argv and environment | :85, 192-193 |
| `git(tree, *args, **kw)` | 84-85 | runs git in tree | :94-103, 145, 172 |
| `verify(c, tree)` | 88-107 | the pin is checked out with a clean tree, or a reason is returned | :195, 227, 240 |
| `in_scope(rel, c)` | 110-113 | `paths` and `exclude` globs. A trailing `/` means a prefix, otherwise `fnmatchcase` | :157 |
| `refused_name(raw)` | 116-123 | a name that is not UTF-8, not printable, or starts with `#` | :162 |
| `extension(c)` | 126-132 | exactly one of python, java or javascript in langs | :146, 236 |
| `shown(exts)` | 135-137 | message helper | :249 |
| `is_source(rel, exts)` | 140-141 | the extension matches and the file is not a declaration file | :157 |
| `files(c, tree)` | 144-181 | `git ls-files -s -z`, scoped, then refuses symlinks, gitlinks and edited blobs, returning (sorted paths, refused count) | :244 |
| `fetch(corpora, cdir)` | 184-201 | clones and checks out the missing corpora, then verifies all | :253 |
| `main(argv)` | 204-253 | subcommands `fetch / verify / files --refused`, with `--config` and `--corpus-dir` | :257; Makefile:263 (`CORPUS`), used at 300-301, 349-350, 418-419; tools/fetch-corpus.sh:8; tests/tools/test_jsmap.py:912; tests/tools/test_java_map.py:473; docs/plans/js-map/evidence/feasibility-js.py:191 |

## Notes for the design

- `files` writes `#count\trefused-path\t-\t<n>` lines to `--refused` (245-247). The JS recipe appends them to the oracle TSV (Makefile:425).
- A new corpus field, such as the Express major (C15), needs `Corpus` (21) and `load` (36-72) extended. Nothing currently exposes it to the Makefile: only `verify` and `files` are subcommands.
