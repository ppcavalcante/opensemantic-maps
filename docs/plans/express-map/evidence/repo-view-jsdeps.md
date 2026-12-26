# repo-view: tools/jsdeps.py (Gate 3 grounding)

sf-repo-view, 2026-10-22, branch express-map at a61db84. Manual tier: the packet gave SMTC as UNHEALTHY, so only native read-only tools were used. The file is 457 lines.

## Top-level declarations

| Decl | Lines | Purpose | Called from |
|---|---|---|---|
| `REGISTRY` | 32 | `https://registry.npmjs.org/` | :57, 62, 250, 341 |
| `NAME` | 38 | registry name regex (allows pre-2017 upper case) | :81; make-lock.py:67, 337, 345 |
| `_NUM`, `_PRE`, `SEMVER` | 39-41 | strict semver | :81; make-lock.py:69, 338 |
| `INTEGRITY` | 42 | `sha512-<86 b64>==` | :81; make-lock.py:78 |
| **`TOOL_NAMES`** | **44** | **the refusal list for tool-package names**: `frozenset({"@types/node", "typescript", "jsmap-tool", "types-node-22", "types-node-24"})`. The oracle resolves these from the tool root only (C24, C39) | **:83** (`parse_lock`: `a name the oracle takes from the tool root only`); **make-lock.py:97** (`Closure.lines`) |
| `Entry` (namedtuple) | 46 | `name version url integrity` | :63, 90 |
| `class LockError`, `class FetchError` | 49-50, 53-54 | errors | throughout; caught at 437, 450 |
| `tarball_url(name, version, registry)` | 57-59 | the derived tarball URL (C51) | :85; make-lock.py:74 |
| `parse_lock(path, registry)` | 62-91 | a LOCK file as `[Entry]`. Each line is `name\tversion\turl\tintegrity`, ASCII, with a final newline. **83-84 refuses `TOOL_NAMES`.** It also refuses a URL that is not the derived one, and a name repeated case-insensitively | :255, 346, 449; tests/tools/test_regress_javascript.py:149 |
| `MAX_BODY`, `TIMEOUT` | 94-95 | 64 MiB, 120 s | :281, 104 |
| `_get(link, context, limit, out)` | 98-131 | HTTPS GET with limits | :281 |
| `_unprintable(text)` | 134-138 | check on a tar member name | :157 |
| `MAX_FILE`, `MAX_TOTAL`, `MAX_MEMBERS` | 141-143 | extraction limits | :155-183 |
| `_extract(tgz, dest)` | 146-208 | safe untar: no links, no exec bit, no `.bin` | :286 |
| `MAX_PACKAGE_JSON` | 211 | 4 MiB | :218 |
| `_check_identity(pkgdir, e)` | 214-225 | the package.json name and version equal the lock line | :287, 391 |
| `_write_manifest(dir, entries)` | 228-239 | `DIR/.manifest` | :306; **tests/tools/test_regress_javascript.py:149** |
| `_sha256(path)` | 242-247 | file hash | :237, 383, 415 |
| `fetch(lock, dir, registry, context)` | 250-297 | downloads, checks, extracts and swaps | :432 (main); tests/tools/test_jsdeps.py:199; Makefile:201 |
| `_swap(stage, dir, entries, lock)` | 300-328 | atomic replace | :294 |
| `_package_of(rel)` | 331-338 | `node_modules/<name>/…` -> name | :361, 388 |
| `verify(lock, dir, registry)` | 341-391 | the tree equals the lock: manifest, no stray files, no exec bit, identity | :434; Makefile:202, 420 |
| `digest(dir)` | 394-419 | one SHA-256 over the tree (the regress trap) | :441; Makefile:408, 410 |
| `main(argv)` | 422-453 | `check-lock / fetch / verify / digest` | :457; Makefile:200-202, 408-410, 420 |

## Notes for the design

- `TOOL_NAMES` does not contain `express` or `@types/express`. A corpus lock may therefore carry them: `tools/oracle/javascript/deps/verdaccio.lock` holds `@types/express 5.0.6` (line 62), `@types/express-serve-static-core 5.1.3` (line 63) and `express 5.2.1` (line 182). If the Express typings become a *pinned tool set* (C24), the same refusal must extend to the Express-pinned names, or the oracle could bind a corpus copy. The list has two readers, :83 and make-lock.py:97.
