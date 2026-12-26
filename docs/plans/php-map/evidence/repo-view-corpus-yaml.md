# repo-view: corpus.yaml (Gate 3 grounding)
<!-- sf-repo-view result, 2026-11-11, HEAD 4fb96b6, manual tier (SMTC unhealthy); saved by the main agent from the returned report -->

**Tier:** manual (SMTC unhealthy, as the caller reported; no smtc leg ran). File: <repo>/corpus.yaml (74 lines). The Gate 2 citation `:1-74` is correct.

## Declarations

Field rules, from `corpus.load` (tools/corpus.py:44-82):
- `name` must match `^[a-z0-9][a-z0-9-]*$`;
- `repo` must start with `https://`;
- `commit` is 40 lowercase hex;
- `langs` is a non-empty list drawn from `LANGS`;
- `paths` and `exclude` are optional lists of relative globs. A glob ending in `/` is a prefix; any other is `fnmatchcase` over the whole relative path, where `*` also matches `/`;
- `express` is optional, 4 or 5.

| Entry | Lines | Fields | Purpose |
|---|---|---|---|
| header comment | 1-3 | — | pins are by commit, materialised under `corpus/` |
| `corpora:` | 4 | — | the list |
| caddy | 5-8 | repo, commit `c18099a0…`, langs [go] | Go regress |
| filebrowser | 9-12 | repo, commit `833d9088…`, langs [go] | Go |
| gotify | 13-16 | repo, commit `74b75e93…`, langs [go] (gin, gorm) | Go |
| memos | 17-20 | repo, commit `61ea0711…`, langs [go] (echo v5, grpc) | Go |
| shiori | 21-24 | repo, commit `9a9a426a…`, langs [go] (sqlx, httprouter) | Go |
| jinja | 25-28 | repo, commit `5ef70112…`, langs [python] | bundled-rule baseline |
| stapler | 29-34 | repo, commit `794e4799…`, langs [java], paths: 4 `*/src/main/java/` | Java |
| remoting | 35-39 | repo, commit `a37faa30…`, langs [java], paths [src/main/java/] | Java |
| pip | 40-45 | repo, commit `892d13b3…`, langs [python], paths [src/pip/], exclude [src/pip/_vendor/] | Python |
| borg | 46-51 | repo, commit `0dd454d7…`, langs [python], paths [src/borg/], exclude: testsuite, conftest.py | Python |
| pm2 | 52-56 | repo, commit `cd6b1b4c…`, langs [javascript], paths [lib/, bin/, index.js] | JS |
| verdaccio | 57-65 | repo, commit `8e9efd1a…`, langs [javascript], paths [packages/], 6 excludes, express: 5 | JS and Express |
| growthbook | 66-74 | repo, commit `ddd1141a…`, langs [javascript], paths [packages/back-end/src/], exclude [enterprise/], express: 4 | JS and Express |

**Readers:**
- tools/corpus.py:44, through `load`, and :89 (`express_major` re-reads it);
- Makefile:269 (`CORPUS_YAML := corpus.yaml`), passed with `--config` at :282;
- tools/oracle/java/deps/make-lock.sh:39-44;
- test_corpus.py:272, 312, 424;
- test_regress_javascript.py:109.

The corpus names are also hard-coded in Makefile lists: `GO_CORPORA` :254, `PY_CORPORA` :271, `JAVA_CORPORA` :350, `JS_CORPORA_*` :422-424. PHP needs its own list (C29).

## What the PHP map changes (C19, C28)

Two new entries, after the existing ones (no existing entry changes):

- **freshrss:**
  - repo `https://github.com/FreshRSS/FreshRSS`, commit `6af8ebcbff9f10ec8fc7573879aa6151bc68ac56`, langs [php];
  - exclude the four committed libraries `lib/{simplepie,phpmailer,phpgt,marienfressinaud}`, as its `phpstan.dist.neon` does (evidence/corpus-candidates.md:121, 228-229);
  - no lock (C19, C28).
- **cacti:**
  - repo `https://github.com/Cacti/cacti`, commit `42a8591b78c588f9060c7f6a36e1101341665d65`, langs [php];
  - its 62-package lock lives in `tools/oracle/php/deps/cacti.lock`, not in corpus.yaml.
- **No new field is needed.** The `express:` precedent applies only to a per-corpus framework major; PHP has none.

**Scope caveat, to settle at Gate 3:**
- The candidate counts (505 files / 95,099 lines for FreshRSS; 461 / 244,958 for Cacti) came from a measurement scanner, not from corpus.yaml globs. That scanner skipped directories named `vendor node_modules 3rdparty test tests testing testdata fixtures __tests__`, dot-directories, and `*Test.php`/`*TestCase.php` (evidence/corpus-candidates.md:40-44).
- corpus.yaml has no "directory named X at any depth" form. `*/tests/*` misses a top-level `tests/`, which needs its own `tests/` prefix entry (verdaccio's pattern at :63).
- The `exclude` globs must be spelled out so that `corpus.py files` reproduces 505 and 461. The exact case of FreshRSS's `lib/` directory names was not checked here; the corpus was not read.
- The `--refused` count is the other check on that list.

---
