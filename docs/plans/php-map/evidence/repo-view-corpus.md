# repo-view: tools/corpus.py (Gate 3 grounding)
<!-- sf-repo-view result, 2026-11-11, HEAD 4fb96b6, manual tier (SMTC unhealthy); saved by the main agent from the returned report -->

**Tier:** manual. The caller reported SMTC as unhealthy, so no smtc leg ran. All evidence here comes from Read, grep, sed and `python3 -I` with ast, at HEAD 4fb96b6 on branch php-map. File: <repo>/tools/corpus.py (307 lines).

## Declarations

| Declaration | Lines | Purpose | Callers |
|---|---|---|---|
| module docstring | 2-21 | Subcommand usage. Lines 7-11 name the "python, java or javascript" `files` languages. Lines 19-20 say it is the only reader of corpus.yaml | — |
| `ROOT` | 25 | repo root | 26, 44, 85, 99-100, 239-241 |
| `LOCKS` | 26 | default JS lock dir, `tools/oracle/javascript/deps` | `lock_major` default 96, `--locks` 241 |
| `Corpus` | 28 | namedtuple `name repo commit langs paths exclude` | `load` 81 |
| `NAME`, `SHA` | 30, 31 | name regex `[a-z0-9][a-z0-9-]*`; 40-hex pin | `load` 59, 64 |
| **`LANGS`** | 32 | `("go","python","java","javascript")` | `load` 67-68 |
| `EXPRESS_MAJORS` | 33 | `(4, 5)` | `load` 77-78 |
| **`EXT`** | 35-36 | lang → source extensions, for `files` | `extension` 162 |
| **`DECLARATION`** | 37 | `.d.ts/.d.mts/.d.cts`, never a source | `is_source` 174 |
| `ConfigError` | 40-41 | config error | 45-93, 164, 252, 287; test_corpus.py:381 |
| `load(config)` | 44-82 | validates corpus.yaml and returns `[Corpus]` | `express_major` 88, `main` 251; tools/oracle/java/deps/make-lock.sh:43-44; test_corpus.py:272, 312, 382, 424; test_regress_javascript.py:109 |
| `express_major(name, config)` | 85-93 | the `express:` field, or None | `main` 263; test_corpus.py:395-396; test_regress_javascript.py:109, 176 |
| `lock_major(name, locks)` | 96-105 | major of the `express` line in the JS lock, via `jsdeps.parse_lock` | `main` 268; test_corpus.py:430 |
| `GIT`, `GIT_ENV` | 112-114 | hardened git argv and env (no fsmonitor or hooks, no `GIT_*`, LFS smudge off) | `git` 118, `fetch` 225-226 |
| `git(tree,*args)` | 117-118 | runs git in tree | 127, 130, 133, 136, 180, 205, 227 |
| `verify(c, tree)` | 121-140 | None only when the tree is at the pin, clean, not a symlink, with no skip-worktree or assume-unchanged entries | `fetch` 228, `main` 278, 290 |
| `in_scope(rel, c)` | 143-146 | `paths`/`exclude`: a glob ending in `/` is a prefix, anything else is `fnmatchcase` over the whole path | `files` 190 |
| **`refused_name(raw)`** | 149-156 | refuses non-UTF-8, a leading `#`, or `not str.isprintable()` | `files` 195 |
| **`extension(c)`** | 159-165 | the one `EXT` tuple of c's langs, else ConfigError "…python, java or javascript…" | `files` 179, `main` 286 |
| `shown(exts)` | 168-170 | `"/".join(exts)` for messages | `main` 299 |
| `is_source(rel, exts)` | 173-174 | `endswith(exts)` and not `DECLARATION` | `files` 190 |
| `files(c, tree)` | 177-214 | in-scope sources from `git ls-files -s -z`. Refuses non-regular index modes, refused names, symlinks, paths escaping the root, and blobs whose `hash-object --no-filters` differs from the index | `main` 294 |
| `fetch(corpora, cdir)` | 217-234 | `git clone --no-recurse-submodules`, checkout of the pin, then verify | `main` 303 |
| `main(argv)` | 237-303 | argparse with `fetch`, `verify`, `files --refused`, `express`. Refusals become `#count\trefused-path\t-\tN` (295-297) | 307; Makefile:282 (`CORPUS`), used at 319-320, 368-369, 458-461, 585; tools/fetch-corpus.sh:8; test_corpus.py (subprocess); test_java_map.py:473; test_jsmap.py:913, 1685; docs/plans/{python-map,js-map}/evidence scripts |

## What the PHP map changes (C28, C29, C31, C33, C37)

- **`LANGS` (32):** add `"php"`, as C29 says (`corpus.LANGS`).
- **`EXT` (35-36):** add `"php": (".php", ".phtml")`, as C28 says.
  - `.inc` and `.tpl` are never listed.
  - The match is case-sensitive, so `.PHP` is not listed either. Gate 3 should state whether that is intended.
- **`DECLARATION` (37):** no change. `is_source` applies it to every language, and no `.php` name ends in `.d.ts`, so the PHP lists are unaffected.
- **`extension()` (159-165):** the logic needs no change once `EXT` has `php`.
  - The error text at 164 hard-codes "python, java or javascript", and so does the docstring at 7-11. Both need `php`.
  - The tests check only "corpus demo" in that message (test_corpus.py:260), so changing it breaks no test. It is error output, though, which C29's "byte-identical" may or may not cover; the program design should say.
- **`refused_name()` (149-156)** refuses non-UTF-8, a leading `#`, and anything `isprintable()` rejects. That covers C0/C1 controls, DEL, tab and newline, Cf (bidi), Zl/Zp, and non-ASCII spaces such as U+00A0. A copy of the function was probed with these results:
  - **`%` is not refused** (`a%b.php`, `%env.x%.php`).
  - **`@` is not refused.**
  - **`'` and `"` are not refused.**
  - **A leading `-` is not refused** (`-x.php`, `src/-x.php`). Backslash, `,`, `[` `]` and ASCII space are not refused either.
  - Inside corpus.py, a leading `-` or `"` cannot reach git argv: names go to `hash-object --stdin-paths` with a `./` prefix (201-206).
- **Design consequence for C31 and C37:**
  - C37 requires the oracle's `#file` set to equal `corpus.py files` minus the counted error files. C31's NEON emitter refuses `%`, `@` and quotes.
  - If only the emitter refuses them, `corpus.py files` still lists the file. The scan then sees a file the oracle never analysed, and the set equality fails.
  - Option: add a **PHP-only** refusal in `files()` that runs when `extension(c)` is the php tuple. It would count those names as `#count refused-path`, with the emitter's refusal as the second guard (precedent: tools/oracle/python/oracle.py:496, "second guard").
  - Widening `refused_name` for every language would change other corpora's lists only if they hold such names. That is not measured, which is why a lang-gated branch is the safe form for C29's byte-identical rule.
  - On a leading `-`: C31 emits absolute paths, which never start with `-`. A path *component* starting with `-` is a separate question that C31's wording leaves open.
- **No `phpdeps` coupling is needed here.** `lock_major` and `LOCKS` are the Express precedent for a per-corpus field checked against a lock, and PHP has no such field (C19, C28).
- `files()` compares raw bytes with the index blob. That is what C33 relies on for "analysed files are exactly `corpus.py files`"; its "no 120000 mode" assertion is a separate `git ls-files -s` check, not something `files()` provides.

## Gate 2 grounding (evidence/repository-structure.md §5) checked at HEAD

| Citation | Status |
|---|---|
| "only reader (`:18-19`)" | moved: **`:19-20`** |
| `Corpus` `:28`, `NAME`/`SHA` `:30-31`, `LANGS` `:32`, `load` refusal `:66-68`, `EXPRESS_MAJORS` `:33` | correct |
| `verify` `:121-140`, `extension` `:159-165`, `EXT` `:35-36`, `DECLARATION` `:37`, `files()` `:177-214`, `#count refused-path` `:283-302`, `fetch` `:217-234` | correct |
| `express` "(`:85-111`, `:262-276`)" | **`:85-105`** (`express_major` 85-93, `lock_major` 96-105); `:262-276` is correct |
| `tools/fetch-corpus.sh` `:7-8` | correct |

---
