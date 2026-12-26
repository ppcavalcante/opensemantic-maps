# repo-view: tools/jsdeps.py (Gate 3 grounding)
<!-- sf-repo-view result, 2026-11-11, HEAD 4fb96b6, manual tier (SMTC unhealthy); saved by the main agent from the returned report -->

**Tier:** manual (SMTC unhealthy, as the caller reported; no smtc leg ran). File: <repo>/tools/jsdeps.py (476 lines). It is **not changed**; it is the model for a new `tools/phpdeps.py`.

## Declarations

| Declaration | Lines | Purpose | Callers |
|---|---|---|---|
| docstring | 2-30 | subcommands `check-lock` 6-8, `fetch` 9-14, `verify` 15-18, `digest` 19-20; lock line 22-30 (**tab-separated**) | — |
| `REGISTRY` | 34 | `https://registry.npmjs.org/` | `tarball_url`, `parse_lock`, `fetch`, `verify` defaults |
| `NAME` | 40 | npm name, case-insensitive | `parse_lock` 98; make-lock.py:74, 359, 367 |
| `_NUM`, `_PRE`, `SEMVER` | 41-43 | strict semver | `parse_lock` 98; make-lock.py:76, 360 |
| `INTEGRITY` | 44 | `sha512-<86 b64>==` | `parse_lock` 98; make-lock.py:91 |
| `TOOL_PACKAGE`, `_tool_package_names()` | 47, 50-52 | tool package.json dependency keys | `TOOL_NAMES` 55 |
| `TOOL_NAMES` | 55 | names the oracle takes from the tool root, refused | `parse_lock` 100; make-lock.py:112 |
| `PINNED_CLOSURE` | 59-61 | Express typing closure, refused | `parse_lock` 102; make-lock.py:21, 81 |
| `Entry` | 63 | `name version url integrity` | `parse_lock` 109; corpus.py:102-103 |
| `LockError`, `FetchError` | 66-71 | errors | throughout; corpus.py:269 |
| `tarball_url()` | 74-76 | derives the registry URL | `parse_lock` 104; make-lock.py:87 |
| `parse_lock(path, registry)` | 79-110 | bytes, non-empty, final newline, ASCII, 4 tab fields, regexes, refused names, derived URL, case-insensitive uniqueness; errors name the line number only | `fetch` 274, `verify` 365, `main` 468; corpus.py:102; test_regress_javascript.py:243, 455 |
| `MAX_BODY`, `TIMEOUT` | 113, 114 | 64 MiB, 120 s | `fetch` 300, `_get` 123 |
| `_get(link, context, limit, out)` | 117-150 | https only, **status 200 only (every redirect refused, 127-129)**, Content-Length framing only (no Transfer-Encoding, 132-136), streamed size cap, sha512, headers `Accept-Encoding: identity` and `User-Agent: jsdeps`; uses `u.path` (query dropped) | `fetch` 300 |
| `_unprintable(text)` | 153-157 | Cc/Cf/Cs/Zl/Zp | `_extract` 176 |
| `MAX_FILE`, `MAX_TOTAL`, `MAX_MEMBERS` | 160-162 | 32 MiB, 256 MiB, 100,000 | `_extract` |
| `_extract(tgz, dest)` | 165-227 | **tar.gz**: pre-checks every member (unprintable names, absolute paths, `..`, `.bin`, links, non-regular members, one top dir of any name, caps), then writes 0644 with `O_EXCL\|O_NOFOLLOW`; a duplicate path is kept only when the bytes match | `fetch` 305 |
| `MAX_PACKAGE_JSON` | 230 | 4 MiB | `_check_identity` |
| `_check_identity(pkgdir, e)` | 233-244 | package.json name and version equal the lock line | `fetch` 306, `verify` 410 |
| `_write_manifest(dir, entries)` | 247-258 | `lock\t…` lines plus `<path>\t<sha256>` for each file under `node_modules` | `_swap` 325; test_regress_javascript.py:243, 455 |
| `_sha256(path)` | 261-266 | file hash (AST-identical to javadeps.py:180-185) | 256, 402, 434 |
| `fetch(lock, dir, registry, context)` | 269-316 | verify-first short-circuit; staging dir beside DIR; temp file per tarball; integrity check; extract; identity; `_swap` | `main` 452; test_jsdeps.py:241; Makefile:202 |
| `_swap(stage, dir, entries, lock)` | 319-347 | writes the manifest, renames, moves the old tree aside, rolls back on error | `fetch` 313 |
| `_package_of(rel)` | 350-357 | `node_modules/<name>`, including `@scope` | `verify` 380, 407 |
| `verify(lock, dir, registry)` | 360-410 | top level is exactly `.manifest` and `node_modules`; manifest lines; lock set; no stray entries, no exec bits, hashes match; package set; identity | `fetch` 279, `main` 455; Makefile:203, 462 |
| `digest(dir)` | 413-438 | SHA-256 over relative paths, lstat mode, file bytes and link targets; never follows links | `main` 462; Makefile:442, 444 |
| `main(argv)` | 441-472 | CLI: check-lock exits 2; fetch, verify and digest exit 1 | `__main__` 476; Makefile:201-203, 442, 444, 462 |

## Language-neutral parts (copy into phpdeps.py; jsdeps itself is unchanged)

Sharing would mean extracting a common module, which changes jsdeps. Copying keeps jsdeps untouched.

- **Lock framing** (`parse_lock` 81-96, 106-108): bytes; empty refused; final newline; ASCII; fixed tab-split field count; errors name the line number only; names unique case-insensitively.
  - Note: C28 and C35 write the line as `<name> <version> <url> <sha256>`. jsdeps' separator is **tab**, so the program design should say tab.
- **https GET** (`_get` 117-150): https only, an explicit `HTTPSConnection`, Content-Length-only framing, a streamed cap, hashing while writing to a temp file.
  - It sends no credentials. `http.client` never reads `.netrc`, a token or a credential helper, which meets C35's "never with credentials" by construction.
  - Swap the hash to sha256: javadeps.py's `_get` (95-131) already returns sha256 hex, so it is the closer copy.
- **`_unprintable`** (153-157), **`_sha256`** (261-266), **`_swap`** (319-347): all fully neutral.
- **`digest`** (413-438): fully neutral, and meets C35's "digest checked before and after `make regress-php` under an EXIT trap" (Makefile:442-446 is the pattern).
- **The fetch skeleton** (269-316): verify-first, a stage beside DIR, per-entry temp files, replace only on full success. This is C35's "replaced only on full success".
- **The extraction check order** (`_extract`: check every member, then write), the 0644 mode, `O_EXCL|O_NOFOLLOW`, and the caps.
- **Manifest and verify shape** (247-258, 360-410): manifest lock lines plus per-file sha256; verify refuses stray entries, exec bits and changed files, and checks the lock set against the manifest. This is C35's "verified against a per-file manifest".
- **CLI and exit codes** (441-472).

## npm-bound parts, and what C34 and C35 need instead

| jsdeps | npm-bound because | phpdeps needs (C28, C34, C35) |
|---|---|---|
| `NAME` (40) | npm grammar, `@scope` | Composer `vendor/package` pattern |
| `SEMVER` (41-43) | strict semver | a "strict version". composer.lock versions are often `v`-prefixed (e.g. Symfony), so the rule (strip `v`, or allow it) must be decided |
| `INTEGRITY` (44) | sha512 base64 SRI | sha256 hex (javadeps' `SHA256` `[0-9a-f]{64}`, javadeps.py:29) |
| `tarball_url` (74-76), the URL check (104-105) | derived from name and version | `https://api.github.com/repos/<owner>/<repo>/zipball/<ref>`, with `<ref>` 40 hex. Owner and repo cannot be derived from the Composer name, so the URL is checked by shape, and the ref is the reviewed `dist.reference` |
| `TOOL_NAMES`, `PINNED_CLOSURE`, `_tool_package_names` (47-61) | npm tool package | refuse C34's six names (`phpstan/*`, `jetbrains/phpstorm-stubs`, `nikic/php-parser`, `ondrejmirtes/better-reflection`, `roave/better-reflection`, `phpstan/php-8-stubs`) and `phpstan/extension-installer`. `composer-plugin` is a package *type* the lock line does not carry, so it can only be refused when the lock is made (the make-lock step) |
| `_get` refusing every 3xx (127-129) | the npm registry needs no redirect | **exactly one** redirect, `api.github.com` → `codeload.github.com` (and `github.com` → the release-asset host for `phpstan.phar`). Check `Location` for https and the host allow-list; refuse a second 3xx |
| `_extract` (165-227) | tar.gz via `tarfile`; `.bin` refusal; any top-dir name (C65) | zip via `zipfile`. Refuse links and devices from `external_attr` mode bits; refuse backslashes (new); refuse **duplicates after NFC and case-folding** (jsdeps keeps byte-identical duplicates, 211-217, which C35 does not allow); add a **ratio cap** (compressed vs declared size, new); bound the actual read, not only the declared `file_size`; the single top dir must end in `<ref>[:7]` |
| `_check_identity`, `MAX_PACKAGE_JSON` (230-244) | package.json | identity is the top-dir `<ref>[:7]` suffix (C35). Reading `composer.json`'s `name` (size-capped `json.load`) is optional; Composer packages usually carry no version there |
| `node_modules` layout: `fetch` 293-305, `_write_manifest` 252, `_package_of` 350-357, `verify` 371-372, 393 | npm tree | a `.php-deps/<corpus>/<subtree>/<vendor>/<package>/` layout. A subtree name other than `vendor/` keeps away from C31's no-`vendor/` assertions. Every Composer name has one `/`, so the scoped-dir `mkdir` (303-304) always applies |
| manifest `lock` line `name version integrity` (251, 377-378, 385) | integrity field | `name version url sha256` |
| `User-Agent: jsdeps` (125) | cosmetic | `phpdeps` (api.github.com requires a User-Agent) |

**Risks not measured here, for Gate 3:**
- jsdeps refuses any response not framed by Content-Length (133-134). Whether `codeload.github.com` zipballs carry a Content-Length or are chunked is unknown. If chunked, the copied `_get` refuses them, and C35's framing rule needs a decision.
- `api.github.com` limits unauthenticated REST calls per IP per hour, and C35 forbids credentials. Fetching Cacti's 62 packages in one all-or-nothing run (jsdeps' stage-and-swap redoes every package after any failure) may reach that limit. This comes from general knowledge of GitHub's limits, not from a measurement in this repository.

## Gate 2 grounding (§5, dependency lines) checked at HEAD

| Citation | Status |
|---|---|
| jsdeps lock line `:21-30` | **`:22-30`** |
| jsdeps "no package manager" `:1-4` | correct (`:2-4`) |
| `TOOL_NAMES`, `PINNED_CLOSURE` `:55-59` | **`:55-61`** |
| fetch, manifest and verify behaviour `:5-20` | **`:9-20`** (check-lock 6-8) |
| javadeps lock line `:17-22` | **`:18-22`** |
| javadeps subcommands `:4-15` | **`:5-16`** |
| javadeps `ALLOWED` `:26` | correct |
| make-lock.sh `:1-30` | the header is **`:1-23`** (`set -euo` 24, image digest 26-28) |
| make-lock.py `:1-35` | the docstring runs to **`:37`** |
| Makefile `:141`, `:155-171`, `:199-205`, `:360-364`, `:442-446`, `:463`, `:34-38`; .gitignore `:10-15` | correct |
| Makefile "per-corpus verify before the oracle (`:370`, `:462`)" | both are the *deps* verify (javadeps 370, jsdeps 462); the `corpus.py verify` lines are `:368` and `:460` |

SMTC receipt (all six documents): no smtc leg ran (`irrelevant`). The caller reported SMTC as unhealthy and told me not to call it, so every result is manual tier. Native operations used:
- Read of the six scoped files, 02-architecture.md, repository-structure.md §5–§6 and test_corpus.py;
- grep and sed on the Makefile, feed.py, compose.py, scan.sh, test-rules.sh, javadeps.py, make-lock.sh/.py, `.gitignore`, corpus-candidates.md and 03-program-design.md;
- `python3 -I` for AST listings of both test files, an AST comparison of jsdeps and javadeps, and a probe of a *copy* of `refused_name`.

Nothing under ../opengrep was read, and no test was run.
