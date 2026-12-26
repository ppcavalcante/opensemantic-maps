# Slice 11: the bundled-rule cross-check for Express (C4 (4), C7, C20, C47, C60)

## Engineering

sf-implement built this on 2026-11-10 on branch `express-map` at `f3b69a1`, where C98 records the user's confirmation of slice 10. Nothing is committed.

### Files

- `docs/plans/express-map/evidence/crosscheck-express.py` (new). The Express cross-check. Its docstring is the contract: the git read, the fixed list, the roots it reads, the four classes, the per-name line `<class>\t<name>\t<rule files>\t<disposition>`, the counts line and the 0 line.
  - It imports js-map's `crosscheck-javascript.py` by path and reuses its readers: `NoAliasLoader`, `AliasRefused`, `TooDeep`, `TooMany`, `strings`, `regex_values`, `expand`, `is_mv`, `module_name`, the binding regexes, `CHAIN`, `AFTER_CALL` and `Resolver`.
  - It adds the pinned-blob read (C60) and the binding by arity (C20).
  - js-map's tool and its test are unchanged (C47). `git status` shows neither.
- `tests/tools/test_crosscheck_express.py` (new): E46 and E47, as 18 methods, `test_EX_E46_…` (14) and `test_EX_E47_…` (4), with no docstrings (C73); 7 before fix round 1, 10 after it, 15 after security fix round 1.
  - Each test builds a fixture rules repository in a temporary directory and runs the script through its command line. The fixture mirrors the real layout: an outer repository with the rules at `tests/semgrep-rules`, whose `.git` is a file pointing into the outer `.git/modules/` (`git init --separate-git-dir`), as `../opengrep/tests/semgrep-rules` is.
  - The tests use the committed Express surface and a fixed scratch map. Expected blob hashes are computed with `hashlib` over the committed text, not by the script's git read.
- `Makefile`: `test_crosscheck_express` joins `JS_TEST_MODULES` (C73). Nothing else changed.
- `docs/plans/express-map/evidence/crosscheck-names.md` (new): one `- disposition:` line for each ambiguous or absent name, 28 in all (22 + 6), and notes on the unread members and on the Express-shaped readings the tool does not make.
- New: this file.
- No map, rule, generated fixture or coverage file changed. The cross-check found no in-scope name the map cannot classify (`git status --short -- maps rules tests coverage`, run in the long step (5a), printed only `?? tests/tools/test_crosscheck_express.py`, this slice's new test).

### How the tool reads the rules (C20, C60)

- **The commit.** `--sha` must be 40 lowercase hex digits, and `git rev-parse --verify --end-of-options <sha>^{commit}` must give it back. The rules path must be its repository's top level (`rev-parse --show-toplevel`, resolved). So a plain subdirectory of another repository is refused, since `<sha>:<path>` would be read against the outer root (TEX16).
- **The fixed list.** `git ls-tree -r -z --full-tree <sha> -- javascript/express`, plus the same call for each of the two named files.
  - Every listed path must be UTF-8 and fullmatch `[A-Za-z0-9._/-]+`, and more than 500 listed entries (`MAX_ENTRIES`) are refused, each exit 2 before anything prints (security fix round 1). The pinned commit lists 92: 47 read and 45 skipped.
  - The listing is read through a pipe (security fix round 2). At the 501st NUL-ended record, or at a record over `MAX_RECORD` (4,096 bytes), the read stops, git is killed, and the run exits 2. So a tree bomb is never held whole.
  - Only `.yaml`/`.yml` entries of type blob and mode 100644/100755 are kept, so links and submodules are not read.
  - A named file missing at the commit is refused (exit 1).
- **The read.**
  - Each blob is sized with `git cat-file -s <blob>`, which reports the size in the object's header, and refused over `MAX_BLOB` (1,000,000 bytes). The header sizes are summed before any blob is read, and a total over `MAX_TOTAL` (10,000,000 bytes) is refused.
  - Each blob is then read with `git cat-file blob <blob>` through a pipe, never past its header's size plus one byte: past that, git is killed (security fix round 2). The bytes read must equal the header's size, else exit 2, so a header cannot understate what is read, and the two caps hold for the bytes read.
  - Each blob is re-hashed: `sha1(b"blob <len>\0" + data)` must equal its id, else exit 2 (security fix round 1). The pinned set's largest blob is 10,987 bytes and its total 115,216.
  - Any other git call's stdout is bounded by `MAX_GIT_OUT` (65,536 bytes). A path git prints (`--show-toplevel`) and git's own stderr reach an error message only as a Python repr, so a repository's config cannot print a raw newline or escape (security fix round 2).
  - Every git call is `git -c protocol.allow=never --no-pager --no-replace-objects -C <repo> …`, with an environment of exactly five keys: `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=<an empty file>`, `HOME=<an empty directory>`, `GIT_NO_LAZY_FETCH=1` and `GIT_ALLOW_PROTOCOL=` (empty) (security fix round 1).
  - A rule whose pattern text, joined, is over `MAX_RULE_TEXT` (65,536 bytes) is refused, exit 2. The pinned set's largest is 2,500 bytes.
  - YAML is loaded with js-map's `NoAliasLoader`. A blob that is not UTF-8, not YAML or holds no `rules` list is refused (exit 2), not skipped.
- **The roots.** Names are read from Express roots only:
  - the express module: a `require`/`import` binding, a named import, an inline `require('express')`, the literal `express`, or a metavariable whose `metavariable-regex` values hold `express` (fix round 1);
  - a handler parameter, bound by arity: in `function [name|...] (…)` and `(…) [: T] =>`, 2 parameters are req, res; 3 req, res, next; 4 err, req, res, next, read as `express.Request`, `express.Response` and `express.NextFunction`. err binds no Express type;
  - a receiver that no import and no handler binds, an unbound metavariable such as `$APP`. Its member is read against every Express id ending in that member.
- **What does not bind.** A parameter list holding `...` or a rest parameter has no arity and binds nothing. A destructured parameter (`{ $REQ }`) takes its place but binds nothing. A type annotation is not read: `$RES: Response` binds by position.
- **The classes.**
  - `bound`: a bound root's member that reaches surface ids. An open member (`$REQ.$F`) is one name, `express.Request.*`.
  - `absent`: a bound root's member that no spelling takes.
  - `ambiguous`: `$ANY.<m>`, an unbound receiver's member that some Express id ends in.
  - `unread`: `$ANY.<m>`, one that no Express id ends in.
  - Their counts sum to every Express-rooted name the tool reads.
- **The other lines.**
  - `binding` lines list each bound parameter with its type and rule files, so an overbinding shows.
  - `outside:` counts names on another module, a non-express literal, a regex value other than `express`, a global or an err parameter.
  - `entries skipped: link L, submodule S, other O` counts the listed tree entries not read, and `rules read R, not JS/TS J, not a mapping M` counts every rule of the files read (fix round 1). The files read plus the skipped entries are every listed entry; R + J + M is every rule.
  - Two `dropped:` lines count the readings js-map's tool also drops.
- **The 0.** `in-scope names the map cannot classify: N` counts as js-map C149 does: bound names with an unreviewed id, and ambiguous names with an unreviewed candidate.

### The cross-check on the pinned rules

Map `maps/javascript-ext-express.yaml` at SHA-256 `c04e1e76ae59c2e0…` (slice 10's, confirmed in C98), surface `44de6015d6d4cd0c…`, rules `../opengrep/tests/semgrep-rules` at `f0a382de1184139c5a356eb64ccd9bdfcc8ce526`. The fixed list is 47 files holding 53 rules, which matches C7's 45 files and 51 ids under `javascript/express/` plus the two named files. The tool reads 43 rules (`rules read 43, not JS/TS 10, not a mapping 0`). The 10 not read are the 10 rules under `javascript/express/security/audit/xss/` written for template files, not JavaScript: `ejs/explicit-unescape.yaml` (`template-explicit-unescape`, regex), `ejs/var-in-href.yaml` (`var-in-href`, regex), `ejs/var-in-script-src.yaml` (`var-in-script-src`, generic), `ejs/var-in-script-tag.yaml` (`var-in-script-tag`, generic), `mustache/explicit-unescape.yaml` (`template-explicit-unescape`, regex), `mustache/var-in-script-tag.yaml` (`var-in-script-tag`, generic), `pug/and-attributes.yaml` (`template-and-attributes`, regex), `pug/explicit-unescape.yaml` (`template-explicit-unescape`, regex), `pug/var-in-href.yaml` (`var-in-href`, regex) and `pug/var-in-script-tag.yaml` (`var-in-script-tag`, regex). Their `paths.include` is `*.ejs`/`*.html`, `*.mustache`/`*.hbs`/`*.html` or `*.pug`, and they match only template syntax (`<%- %>`, `{{{ }}}`, `!=` and `!{ }`, `&attributes`, an interpolation inside `<script>` or `href`), so they hold no Express API. The tree lists 45 more entries under `javascript/express/`, the rules' `.js`/`.ts` test files, none read (`entries skipped: link 0, submodule 0, other 45`). The largest blob is 10,987 bytes (`express-cookie-settings.yaml`).

counts bound 22 unread 24 ambiguous 22 absent 6

in-scope names the map cannot classify: 0

| class | names | detail |
|---|---:|---|
| bound | 22 | 20 ids and 2 open members. Request: `body`, `params`, `query` (24 files each), `cookies`, `headers` (23 each), all mapped; `on` (excluded, `express-xml2json-xxe-event.yaml`). Response: `header`, `redirect`, `render`, `send`, `sendFile`, `sendfile`, `set`, `setHeader`, `type`, `write`, `writeHead`, all mapped; `get` (excluded, an artefact, crosscheck-names.md). Module: `express.csrf` and `express.methodOverride` (excluded, the named csrf rule). Open: `express.Request.*` (113 ids: mapped 34, excluded 79) and `express.Response.*` (95: 26, 69). 0 unreviewed |
| ambiguous | 22 | 6 route verbs on `$APP.$METHOD` (24 files); `$REQ.body`, `cookies`, `headers`, `params`, `query` under handlers with no arity; `$RES.redirect` with no handler; `$EXPRESS.Request` in an annotation; `$APP.use`; 7 session-cookie options; node-expat's `$PARSER.write`. Every candidate is mapped or excluded |
| absent | 6 | `express.Request.files` (the upload middleware's `req.files`) and 5 `express.Response.<verb>`, artefacts of rule-wide regex values. None is an Express 4 or 5 API |
| unread | 24 | other libraries' members (puppeteer, phantom, vm, vm2, sandbox, wkhtmltopdf, xml2json, node-expat, libxmljs, sequelize, the xss sanitizer, String) |

Other lines:
- binding: `$REQ` express.Request, `$RES` express.Response and `$NEXT` express.NextFunction, each in the same 24 files. No other parameter is bound, and no err is bound: no rule writes a 4-parameter handler.
- `outside: … 30`;
- `dropped: open members of an unbound receiver 4`;
- `dropped: members after a call result 3` (crosscheck-names.md, Notes).

What the dispositions found:
- 13 of the 22 ambiguous names mean an Express name in their candidates, each mapped:
  - 6 route registrations: `app.get`, `post`, `put`, `delete`, `head` and `options`;
  - `app.use`;
  - `req.body`, `cookies`, `headers`, `params` and `query`;
  - `res.redirect`.
- `$EXPRESS.Request` means the `express.Request` interface (excluded).
- 8 mean another library's member that has an Express namesake: the 7 session-cookie options and node-expat's `write`.
- The 6 absent names are no Express API: they are an upload middleware's member and the reading's own artefact. So none is a surface gap, and no map change or routing update is needed.

### The file list and blob hashes the tool printed

```
rules f0a382de1184139c5a356eb64ccd9bdfcc8ce526
file	1bff22701057909d7272a8641f59e3e48cda0b7d	javascript/express/security/audit/express-check-csurf-middleware-usage.yaml
file	afc25b663e22cc75c7d38943daa07e6700692eef	javascript/express/security/audit/express-check-directory-listing.yaml
file	2b146566d247428fe3b1b64569b965d25abdacea	javascript/express/security/audit/express-cookie-settings.yaml
file	64d7ae17c72cd047e071a2e9ec6b58c7790c09cb	javascript/express/security/audit/express-detect-notevil-usage.yaml
file	0bfcb4bcf48c2e2ea3bf67a6a16713e922a37018	javascript/express/security/audit/express-jwt-not-revoked.yaml
file	eba805430167aa6c34e7a4ffb3dc1c8fe23a13d3	javascript/express/security/audit/express-libxml-noent.yaml
file	27b50f51f7ac6269a8724bcea2050da651bad175	javascript/express/security/audit/express-libxml-vm-noent.yaml
file	d3749fac4fa6a9692b775a8fcb8ee09b73fb8584	javascript/express/security/audit/express-open-redirect.yaml
file	2a97343032b885b3cdcf16d085f8ae54136b9354	javascript/express/security/audit/express-path-join-resolve-traversal.yaml
file	d6c0ccfba98062c55376376c7e93889c4099ffaa	javascript/express/security/audit/express-res-sendfile.yaml
file	42598cc565e972aab75a1de599da89e5790e0c6a	javascript/express/security/audit/express-session-hardcoded-secret.yaml
file	bdcb2b8f74c6b824b6d423b6dbc557c220185785	javascript/express/security/audit/express-ssrf.yaml
file	176bb066556c6bc83798e898916f0356d4488b57	javascript/express/security/audit/express-third-party-object-deserialization.yaml
file	c0e513da24aa3cc7fb1ceb8015e912c405e82aed	javascript/express/security/audit/express-xml2json-xxe-event.yaml
file	3a9f2d1f409249ed1991e46fa636ff924e274f53	javascript/express/security/audit/possible-user-input-redirect.yaml
file	0dcc49c7b2b404e850a23f4408552e58b6b41526	javascript/express/security/audit/remote-property-injection.yaml
file	4f4f39be5dec416753e1b00227a9a06215581a51	javascript/express/security/audit/res-render-injection.yaml
file	25959b56878abf341b16c61fac93e9cc5036bd93	javascript/express/security/audit/xss/direct-response-write.yaml
file	15c016fb450704338d124517b5fa665d88d16a0a	javascript/express/security/audit/xss/ejs/explicit-unescape.yaml
file	7d4c2ad5641d04738893e3ac2737b9cafdec1e58	javascript/express/security/audit/xss/ejs/var-in-href.yaml
file	8d8b43239e1aaca871f3024371f6cf5a360a7a70	javascript/express/security/audit/xss/ejs/var-in-script-src.yaml
file	cc68ddeb74c8fa7ff3f4164c8984dcb16532b87e	javascript/express/security/audit/xss/ejs/var-in-script-tag.yaml
file	0f9b1fc45638d9d7ed65e9466dc2bf44a43233f2	javascript/express/security/audit/xss/mustache/escape-function-overwrite.yaml
file	92cb4ad54710f04210b049c0bf5a9e8e6bb17555	javascript/express/security/audit/xss/mustache/explicit-unescape.yaml
file	24c2bd21b1de39991444b76bafc656efeb0db03b	javascript/express/security/audit/xss/mustache/var-in-script-tag.yaml
file	926e211bd22e556421aee2e32b9bdec2aeedd705	javascript/express/security/audit/xss/pug/and-attributes.yaml
file	b2a29670d1bc3aa23b7f77b1779a5e65c43470dc	javascript/express/security/audit/xss/pug/explicit-unescape.yaml
file	587b3912ed9466cbe179042ebd5ddec120cd3b83	javascript/express/security/audit/xss/pug/var-in-href.yaml
file	3cbf33fd2d201c72099a77ce2194c18fd5974b75	javascript/express/security/audit/xss/pug/var-in-script-tag.yaml
file	318e1881a1b4e00032f889a00f26f825e15c1992	javascript/express/security/cors-misconfiguration.yaml
file	18bb8d2fb379cd3132c66747098a82dffd6cee1d	javascript/express/security/express-data-exfiltration.yaml
file	1b0eb43b7239fc8b46df30052ef431228fbaad75	javascript/express/security/express-expat-xxe.yaml
file	0512c2380ff7dcb5689d72ac6dd109c290ffb2a9	javascript/express/security/express-insecure-template-usage.yaml
file	e958dd108068e307b843cce92f7de41cf77fbdb7	javascript/express/security/express-jwt-hardcoded-secret.yaml
file	cf4271b2175883249dc36d70a4ef89bb1f7d07c1	javascript/express/security/express-phantom-injection.yaml
file	519464f24871d4338e0ec0a81aa3758e29688b26	javascript/express/security/express-puppeteer-injection.yaml
file	194bbcea80d3f36f39f3fa521ea1936edcde0130	javascript/express/security/express-sandbox-injection.yaml
file	243c4eb6d0f58d3861dd0924b03819a3622e1dc1	javascript/express/security/express-vm-injection.yaml
file	cc5080fa562bd53d6557c1471e93ad199d1f7c88	javascript/express/security/express-vm2-injection.yaml
file	aba98fd1f2d174226ad28cfbf018ee07c232c82c	javascript/express/security/express-wkhtml-injection.yaml
file	e494d7dcc0c6ece36b458f148ed515ea2802ce7e	javascript/express/security/express-xml2json-xxe.yaml
file	16aab225aa095d66858b0083a473e21bdea60b82	javascript/express/security/injection/raw-html-format.yaml
file	cc6536d2b44900a20bd19064681546a5329eaeea	javascript/express/security/injection/tainted-sql-string.yaml
file	780b42bfcf6455e9e80e208d3390e25a1256ef95	javascript/express/security/require-request.yaml
file	5f246b1acfe2f287bd4d8f047d84fd2b05ade1a1	javascript/express/security/x-frame-options-misconfiguration.yaml
file	66dc5c4a82198c7c321b48c97a499d547cdbfe39	javascript/lang/security/detect-no-csrf-before-method-override.yaml
file	47aa8ded7fd25587b8c308f538c7011e5cc8ea28	javascript/sequelize/security/audit/sequelize-injection-express.yaml
files 47
```

The list was checked against an ordinary `git -C ../opengrep/tests/semgrep-rules ls-tree -r f0a382de -- <the same three specs>`, filtered to `.yaml`/`.yml`. A `diff` of the two printed nothing.

### How the hardening is tested (E46)

- **Never the working tree.** A planted untracked rule under `javascript/express/`, and an uncommitted change to a committed rule, are not read. Their names (`express.text`, `express.Router`) do not appear. A rule under another directory (`javascript/lang/other.yaml`) and a `.js` fixture beside the rules are not listed.
- **The SHA selects the tree.** One fixture repository holds four commits, each read by its SHA: the clean one reads, and the alias-bearing one is refused.
- **NoAliasLoader.** A blob with a YAML alias exits 2 with `a YAML alias is refused` and the blob's path.
- **The size cap.** A rule blob of exactly 1,000,000 bytes is read. One of 1,000,001 bytes exits 2 with `1000001 bytes, over the 1000000-byte cap`, refused before it is read.
- **env -i and the empty config.** The caller's environment is made hostile:
  - `GIT_DIR`/`GIT_WORK_TREE` point at a decoy repository;
  - `GIT_CONFIG_GLOBAL` and `HOME/.gitconfig` hold an unparseable config;
  - `GIT_CONFIG_COUNT` sets `core.bare=true`.

  Each of these, if it reached git, would fail the read or send it elsewhere. The run's exit and stdout equal the plain run's.
  - Mutation: with the caller's environment passed through (`{**os.environ, …}`), the test fails with `(1, '') != (0, …)`.
  - Losing only the empty global config is not caught, because `HOME` is already replaced (Limits 6).
- **Replace refs.** A `git replace` of the committed blob by one naming `express.Router` does not change the read. This was added after the first draft: red without `--no-replace-objects` (tdd line 7).
- **Every entry and rule is read or counted** (fix round 1). A fixture tree of 6 entries (two rule files, a `.js` file, a symlink, a submodule gitlink and the second named file) prints `files 3` and `entries skipped: link 1, submodule 1, other 1`; its 5 rules (3 JavaScript, 1 `languages: [regex]`, 1 that is no mapping) print `rules read 3, not JS/TS 1, not a mapping 1`. The test sums the printed numbers to 6 and 5.
- **A blob that does not read is refused** (fix round 1). A rule blob with a byte that is not UTF-8 exits 2 (`not UTF-8: refused`), as does a YAML document with no `rules` list (``no `rules` list: refused``), each with nothing on stdout.
- **Zero work is refused** (fix round 1). Named files holding only `languages: [python]` rules exit 1 (`no JavaScript or TypeScript rule in the fixed list`). JavaScript rules naming no Express root (`eval`, `path.join`, a `require('vm')` binding) exit 1 (`2 rules, but no Express name read`).
- **A promisor remote runs no command** (security fix round 1). The rules repository's own config makes `origin` a promisor remote (`extensions.partialClone`) whose url is `ext::sh -c touch% <marker>`, with `protocol.ext.allow=always`. A `--sha` the store lacks would make git fetch it lazily and run the command. The run exits non-zero with nothing on stdout, and the marker is never made.
  - Mutations, corrected in security fix round 2: with both keys in place, removing either one alone (`GIT_NO_LAZY_FETCH=1`, or the empty `GIT_ALLOW_PROTOCOL`) is not detected, since each alone blocks the attack. Only removing both makes the marker (red), with `-c protocol.allow=never` still passed: the repository's `protocol.ext.allow=always` outranks the `-c`. Both keys stay, as defence in depth. Round 1's "without `GIT_NO_LAZY_FETCH`, the marker is made" was measured before the empty `GIT_ALLOW_PROTOCOL` was added, and does not hold with it.
- **A blob that does not hash to its id** (security fix round 1). `a.yaml`'s loose object is rewritten in place with other content. The run exits 2 with `javascript/express/a.yaml: blob <oid> does not hash to its id`, nothing on stdout.
- **The entry and byte caps** (security fix round 1). 499 small blobs under `javascript/express/` with the two named files (501 entries) exit 2 with `501 entries, over the 500-entry cap`. Eleven blobs of 999,000 bytes exit 2 with `over the 10000000-byte total cap`, before any is read. Each prints nothing on stdout.
- **Tree paths** (security fix round 1). A tree entry forged with a newline and an ESC in its name (`z\nin-scope names the map cannot classify: 0\n\x1b[2K.yaml`) exits 2 with `a tree path outside [A-Za-z0-9._/-]`. One whose name holds the byte `\xff` exits 2 with `a tree path that is not UTF-8`. Each prints nothing on stdout.
- **A long parameter and a long rule** (E47, security fix round 1). A parameter of 40,000 spaces between `$A` and a stray `x` reads in under 2 s, and `$B`, `$Q` and `$S` keep their bindings. A rule of 4,000 `express.json($Xi)` patterns (82,889 bytes joined) exits 2 with `javascript/express/big.yaml: rule r: pattern text over the 65536-byte cap`.
- **A header that misstates the size** (security fix round 2). A loose object whose header says 10 bytes holds 999,000, named by the true hash of those bytes, under 11 names. Before the fix the run read about 11 MB past the total cap and exited 0. Now it exits 2 with `javascript/express/b00.yaml: blob <oid> holds more than the 10 bytes its header gives`. A header that says 1,000 bytes more than the object holds (git exits 0 on that short read) exits 2 with `holds <n> bytes, not the <n+1000> its header gives`. Each prints nothing on stdout.
- **A tree bomb and a long record** (security fix round 2). Four levels of 16 subtrees over one blob list 65,536 entries from six objects. The test calls `pinned_blobs` in process with `Popen` wrapped to count the bytes read from git's stdout. It gets `501 entries, over the 500-entry cap`, git ends on SIGKILL (`returncode == -9`), and the bytes read are under a tenth of the full listing. An entry name of 5,000 characters exits 2 with `<sha>: a tree record over the 4096-byte bound`.
- **Escaped errors** (security fix round 2). A `core.worktree` holding a newline, the forged line `in-scope names the map cannot classify: 0` and an OSC escape reaches the top-level check's message. An `include.path` naming a broken config file with the same name reaches git's own stderr (`bad config line 1`). Each exits non-zero with nothing on stdout, no ESC byte on stderr, and no stderr line equal to the forged one.
- **The repository layout.** A plain `rules/` directory committed in the outer repository is refused as `not the top level of its repository (<outer>)`. Without that check, the run fails later, on the missing named files, with another message. A 12-digit SHA, a 40-hex blob hash and a commit lacking a named file are each refused (exit 1, empty stdout).

## Witness

Each block was run from the repository root under the shared header (`unset NODE_OPTIONS; set -o pipefail; export LC_ALL=C`), on 2026-11-10, on the code-review bytes (before fix round 1 and both security fix rounds). The witness of record on the final bytes is `witness-11d`, under Reviews.
- Blocks (1)-(3) ran in the foreground.
- Blocks (4) and (5) ran detached, one at a time, from `scan-results/express-map/s11-long.sh`. Its log is `s11-long.log`, with `s11-js-test.log`, `s11-generate.log`, `s11-regress.log` and `s11-regress-now.txt` beside it.
- `ls -d .git` printed `.git` before and after each long step.

### (1) the pinned rules

`git -C ../opengrep/tests/semgrep-rules rev-parse --verify 'f0a382de1184139c5a356eb64ccd9bdfcc8ce526^{commit}'` printed `f0a382de1184139c5a356eb64ccd9bdfcc8ce526`, then `exit=0`.

### (2) the cross-check

`crosscheck-express.py` exited 0 (output in `/tmp/ex-cc.txt`, copied to `scan-results/express-map/s11-cc.txt`).
- The counts-line grep printed 1: the line is `counts bound 22 unread 24 ambiguous 22 absent 6`.
- The `…: 0` grep printed 1 on the output and 1 on this file.
- The run was repeated after `--no-replace-objects` was added, and its output was byte-identical.

### (3) every leftover disposed

The awk over the counts line printed 28, and `grep -c '^- disposition: '` on crosscheck-names.md printed 28. A sorted `diff` of the tool's ambiguous and absent names against the disposed names printed nothing.

### (4) the test run, R="E46 E47"

`make js-test` printed `exit=0` (2,959 s).
- The OK grep printed 2: `Ran 281 tests in 2574.948s`, `OK`, then `Ran 149 tests in 384.304s`, `OK (skipped=1)`.
- The skipped/FAIL/ERROR grep printed 0, and the missing loop printed nothing.
- 7 `test_EX_E4[67]_` rows and T51's 23 rows printed `… ok`.

### (5) generate, validate, drift; the regress diff

- `make generate && make validate drift` printed `exit=0` (1,364 s). Every coverage line reads `… matches maps/`. `git status --short -- maps rules tests coverage` printed only `?? tests/tools/test_crosscheck_express.py`.
- `regress-snapshot.sh /tmp/ex-regress-now.txt` printed `exit=0` (1,598 s, 17:04:39Z to 17:31:17Z).
  - `grep -c 'exit=0'` printed 4.
  - `diff` against `regress-before.txt` printed nothing (`diff exit=0`).
  - `uptime` afterwards read load averages of 6.81, 9.68 and 9.59.

## tdd lines

tdd: test_EX_E46_only_the_fixed_list_is_read_from_the_pinned_commit — red: AssertionError: 2 != 0 : …/Python: can't open file '<repo>/docs/plans/express-map/evidence/crosscheck-express.py': [Errno 2] No such file or directory — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_crosscheck_express passed
tdd: test_EX_E47_handler_parameters_are_bound_by_arity_and_the_counts_sum — red: AssertionError: Lists differ: [] != ['binding\t$A\texpress.Request\tjavascript[425 chars]aml'] — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_crosscheck_express passed (the first green run failed on the test's own expected list, which left out `$RES`'s binding; the expectation was corrected by hand from the rule, not from the output)
tdd: test_EX_E47_unbound_receivers_are_ambiguous_or_unread_and_unknown_members_absent — red: AssertionError: Lists differ: ['bou[292 chars]uest'] != ['bou[292 chars]uest', 'ambiguous\t$ANY.cookies\tjavascript/ex[541 chars] it'] — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_crosscheck_express passed
tdd: test_EX_E46_an_alias_blob_and_a_blob_over_the_cap_are_refused — red (mutation: the code was written in cycle 1; `Loader=yaml.SafeLoader` and `MAX_BLOB = 10_000_000`, then the cap alone lifted): AssertionError: Tuples differ: (0, 'rules bc991c14c97b0eccbb29e81b4c342f3[990 chars]3\n') != (2, '') — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_crosscheck_express passed
tdd: test_EX_E46_the_callers_git_environment_and_config_do_not_reach_the_read — red (mutation: git's environment `{**os.environ, …}`): AssertionError: Tuples differ: (1, '') != (0, 'rules 46ea1c992c5381293ea9fb032c7323d[855 chars]2\n') — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_crosscheck_express passed
tdd: test_EX_E46_a_directory_inside_another_repository_a_bad_sha_and_a_missing_named_file_are_refused — red (mutation: the top-level check removed): AssertionError: 'rules: not the top level of its repository (<scratch>/…/outer)' not found in 'error: 4b0b5343d89bee8eba4b78df918bf6a9c4d28e96: no blob javascript/lang/security/detect-no-csrf-before-method-override.yaml, javascript/sequelize/s… — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_crosscheck_express passed
tdd: test_EX_E46_a_replace_ref_in_the_rules_repository_does_not_change_the_blob_read — red: AssertionError: 'bound\texpress.static\tjavascript/express/a.yaml\tunreviewed' not found in ['rules e002eb40e7886128dbe2d0ec3cf020c5c5573256', 'file\te11e9c8c5dcfedff2791807c4dcaaebc1eb3c61a\tjavascript/express/a.yaml', … — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_crosscheck_express passed

Fix round 1 (code review: MINOR 1-3, NIT 3-4):

tdd: test_EX_E46_every_listed_entry_and_rule_is_read_or_counted — red: AssertionError: 'entries skipped: link 1, submodule 1, other 1' not found in ['rules 6ca2a64703e7e8d59b67825ed09adeff64bde770', 'file\t5a4dcd900cafb2142514b4e5820d6f0f8eedfd2b\tjavascript/express/a.yaml', 'file\tac35d921708aa7c6b1eb1da86e822b6257bc1d59\tjavascript/lang/security/detect-no-csrf-before… — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_crosscheck_express passed
tdd: test_EX_E46_a_blob_not_utf8_or_without_a_rules_list_is_refused — red (mutation: the blob decoded with errors="replace" and a document with no `rules` list read as no rules): AssertionError: Tuples differ: (0, 'rules 2438ffba3cdd6c02f9ad30a59f2b656[944 chars]2\n') != (2, '') — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_crosscheck_express passed
tdd: test_EX_E47_rules_that_read_no_express_name_are_a_refusal — red (mutation: both zero-work guards, `if not rules` and `if not found`, made `if False`): AssertionError: Tuples differ: (0, 'rules fd4033e44949270661d7c9591e3ef96[600 chars]0\n') != (1, '') — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_crosscheck_express passed (the first green run failed on the test's own fixture: an unbound `$V.runInContext` is an Express-rooted receiver, read as unread `$ANY.runInContext`; the fixture binds `$V` to `require('vm')` instead)
tdd: test_EX_E47_unbound_receivers_are_ambiguous_or_unread_and_unknown_members_absent [`$LIB.static` with `$LIB` in `^(express|koa)$`] — red: AssertionError: Lists differ: ['bou[109 chars]ress.urlencoded\tjavascript/sequelize/security[724 chars] it'] != ['bou[109 chars]ress.static\tjavascript/express/u.yaml\tunrevi[788 chars] it'] — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_crosscheck_express passed
tdd: test_EX_E47_handler_parameters_are_bound_by_arity_and_the_counts_sum [`({ $DQ }: Request, $RS: Response, $NX) =>`] — red (mutation: braces stripped from a parameter before PARAM, `re.sub(r"[{}]", "", p).strip()`; a first mutation, `p.strip("{} ")`, did not bind the slot and was not a red): AssertionError: Lists differ: ['bin[185 chars]ng\t$DQ\texpress.Request\tjavascript/express/h[479 chars]aml'] != ['bin[185 chars]ng\t$E\t-\tjavascript/express/h.yaml', 'bindin[419 chars]aml'] — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_crosscheck_express passed

Each mutation was reverted and checked with `diff` against the saved file. After every green, `MYPYPATH=build .venv-oracle/bin/mypy --ignore-missing-imports --follow-imports=silent` on the script and the test printed `Success: no issues found in 2 source files`. That is the oracle environment's mypy 2.3.1, because `.venv` has no type checker.

## Deviations

1. **ls-tree's full format, not `--name-only` (C60).** `git ls-tree -r -z --full-tree <sha> -- <spec>` gives each entry's mode, type and blob hash in the same call. So links (120000) and submodules (160000) are not read, `-z` takes names unquoted, and the printed hash is the object read. The listed paths are the ones `--name-only` gives (checked by the `diff` above).
2. **Blobs are read by hash.** The tool runs `git cat-file blob <blob hash>` after `git cat-file -s`, not `cat-file blob <sha>:<path>`. It reads the same object, and the size is known before the bytes are.
3. **`env -i` is `subprocess`'s `env=`.**
   - Git gets an environment of exactly `GIT_CONFIG_NOSYSTEM=1`, `GIT_CONFIG_GLOBAL=<empty file>`, `HOME=<empty dir>`, `GIT_NO_LAZY_FETCH=1` and `GIT_ALLOW_PROTOCOL=` (empty), which is what `env -i K=V … git` gives. The `env` binary is not called.
   - The last two, and `-c protocol.allow=never`, came with security fix round 1. The fix asked for `GIT_NO_LAZY_FETCH` and the `-c`. The empty `GIT_ALLOW_PROTOCOL` is this tool's addition: the repository's own `protocol.<name>.allow=always` outranks the `-c`, so the `-c` alone does not stop the reviewer's promisor remote. The empty list does (the E46 test's mutations).
   - git is found on the caller's `PATH` (`shutil.which`) before the call.
   - `--no-replace-objects` is added, which TEX16 does not name (the replace-ref test).
4. **The size cap is this tool's.** C60 says to reuse js-map's `NoAliasLoader` "with the size cap", but js-map's tool has no byte cap; its cap is `MAX_READINGS`. `MAX_BLOB` is 1,000,000 bytes, about 91 times the largest blob at `f0a382de`. Security fix round 1 adds `MAX_ENTRIES` (500), `MAX_TOTAL` (10,000,000 bytes) and `MAX_RULE_TEXT` (65,536 bytes). The entry cap counts every listed entry, read or skipped (92 at `f0a382de`). Security fix round 2 adds `MAX_RECORD` (4,096 bytes per listing record), `MAX_GIT_OUT` (65,536 bytes of any other git stdout) and `MAX_ERR` (4,096 bytes of git's stderr in a message).
5. **The four classes are defined here.** C20 and C78 (8) name `bound / unread / ambiguous / absent` without defining them. The definitions follow js-map's model (above), with one change. An unbound receiver's member is read against every Express id ending in it (`express.Response.redirect`), where js-map's tool reads module-level members only. Express's receivers are instances. Read js-map's way, `$RES.redirect` and `$APP.get` would be unread, and the 0 would not cover them.
6. **What "Express-rooted" includes.** The counts include the unbound receivers in the fixed list (the ambiguous and unread names). So `$PAGE.goto` is an unread "Express-rooted" name, though it is puppeteer's: the fixed list is Express's, and the tool cannot tell an unbound `$APP` from an unbound `$PAGE`. Names on another module's binding are not counted, but the `outside:` line counts them.
7. **A fixed-list file that does not load is refused, not skipped.** js-map's tool skips and counts such files. Here a blob that is not UTF-8, not YAML or has no `rules` list exits 2, because a skipped file would leave a hole in the claim. All 47 load.
8. **The output has more lines than C78 (8)'s two:** `rules`, `file` and `files`; `binding`; `outside:` and `dropped:`; and the per-name lines. The two lines the witness greps are as written.
9. **Three of the seven reds are mutation reds** (tdd lines 4-6). Cycle 1 wrote the git read with its cap and loader before those tests existed, so each later test was shown red by breaking the guard it checks, then restoring it.
10. **The tdd lines are in this file.** There is no `tdd-slice-11.md`, as the packet asked.
11. **The long witness steps ran twice.** The first `make js-test` was stopped after about 3.5 minutes (`scan-results/express-map/s11-long-aborted.log`) to add `--no-replace-objects`. All results below are from the second run.

## Limits

1. **What binding by arity cannot see.**
   - A handler passed by name, or defined outside the pattern: only a `function` or arrow literal in the rule's text binds.
   - Destructured parameters: a typed arrow function whose first parameter destructures `$REQ` and whose second is `$RES` binds `$RES` only. The `focus-metavariable: $REQ` patterns `params`, `query`, `cookies`, `headers`, `body` and `files.$ANYTHING…` are not read (crosscheck-names.md, Notes).
   - Parameter lists with an ellipsis (a function whose list is `$REQ` and then an ellipsis, or `$RES` between two ellipses). Their members fall to the unbound reading, which made 5 of the 22 ambiguous names (`$REQ.body` and the like, express-ssrf and tainted-sql-string).
   - Handlers of 1 or of 5 or more parameters.
   - Type annotations: `$X: Response` in first position would bind as req. A function type inside an annotation (`cb: (err, d) => void`) would be read as a 2-parameter arrow and over-bound; the pinned rules have none (the binding lines show only `$REQ`, `$RES` and `$NEXT`).
   - Class and object methods (`handle($REQ, $RES) { … }`) are not bound as handlers: only `function` and arrow forms are.
   - Rules outside the fixed list: a `$REQ.query` in `javascript/lang/` is not read. js-map's cross-check reads those against the Node surface.
2. **Bindings and regex values are rule-wide.** A metavariable bound in one pattern branch is bound in all, and a `metavariable-regex` alternation gives its values to every use of the metavariable (js-map Limits 2). That made `express.Response.get`, `post`, `put`, `head`, `delete` and `options` from `direct-response-write.yaml`. They are disposed of as artefacts.
3. **Literal roots other than `express` are not read.** `req.$SOMETHING` and `query.$B` (`possible-user-input-redirect.yaml:33,39`) are counted on the `outside:` line (30 in all). A metavariable root with `metavariable-regex` values is read once per value (fix round 1): `express` as the module, any other value outside. The pinned rules have no such root on an Express value, so the counts did not change.
4. **Dropped readings, as in js-map:**
   - an open member of an unbound receiver: 4, of which `$REQ.$VALUE` is Express's;
   - a member chain after a call's `)`: 3, of which `send` is Express's.

   Their Express readings are decided (crosscheck-names.md, Notes).
5. **Events are read as their listener method.** `$REQ.on('...', …)` is `express.Request.on` (excluded), not the event id the rule means (`express.Request.event:data`/`event:end`).
6. **Hardening limits.**
   - The repository's own config cannot be turned off; git reads `.git/config` for every command. The commands used (`rev-parse`, `ls-tree`, `cat-file -s`/`blob`) run no hook, pager, textconv or fsmonitor. A local `core.worktree` would move `--show-toplevel`, which the check refuses.
   - The repository's config could also make a missing object a lazy fetch from a promisor remote, whose url can be an `ext::` command (the security review's finding). TEX7 and TEX16 did not model it. Since security fix round 1, `GIT_NO_LAZY_FETCH=1` stops the fetch and the empty `GIT_ALLOW_PROTOCOL` allows no transport. `-c protocol.allow=never` is passed too, but a repository's `protocol.<name>.allow` outranks it.
   - Blobs are re-hashed against their ids since security fix round 1, so a rewritten loose object is refused. Trees are not verified: a rewritten tree object can list other blob ids under the same paths, and the tool reads those blobs (the reviewer's `ttree` reproducer exits 0). The printed blob hashes show what was read. An `objects/info/alternates` store is not refused either; its blobs must still hash to their ids.
   - js-map's `NAMED_REQUIRE` is quadratic on a run of `{`: 2.987 s at 40,000 and 7.953 s at 65,536 bytes (`perf_counter` on one `findall`, this machine). `MAX_RULE_TEXT` bounds one rule. Since security fix round 2, `MAX_TOTAL` holds for the bytes read, not only for the headers. The bound below is recomputed against it (security fix round 2):
     - Run: one blob of 15 rules, each a 65,536-byte joined text of `{` (984,067 bytes, 65,604 per rule), with the two named files. `/usr/bin/time -p` gave `real 119.65` on this machine (load average 2.68–2.80), exit 0, so 7.98 s per rule.
     - Extrapolated, not run: 10,000,000 / 65,604 is 152 such rules under `MAX_TOTAL`, in 11 blobs under `MAX_BLOB` and the entry cap. 152 × 7.98 s is about 1,213 s, some 20 minutes.
     - js-map's tool is not changed here.
   - `GIT_CONFIG_NOSYSTEM` is not exercised by a test: writing the system config needs root.
   - Dropping only `GIT_CONFIG_GLOBAL` while `HOME` is replaced would pass E46. Each of the two is enough alone.
   - A rule id is printed raw in the 64 KB rule-text error (`rule_names`, crosscheck-express.py:365). A hostile rules blob's double-quoted id can put ESC, BEL or a forged line on stderr. stdout is unaffected and the run exits 2. The fix is `{rule.get('id')!r}` (security round 3, MINOR, carried, not fixed).
     - The docstring's "a blob read stops one byte past the size its object header gives" (crosscheck-express.py:27) is loose: the helper reads 64 KiB chunks, so it can hold up to 64 KiB past the size before refusing (security round 3, NIT, carried).
     - The bounded-read helper counts an empty NUL-ended record toward the record cap while the caller skips empty items, so a listing could stop short without a refusal. Real `ls-tree -z` never writes an empty record (security round 3, NIT, carried).
7. **The 0 is over the readings above.** Names the tool does not read (Limits 1, 3 and 4) are not in the counts. Each Express-shaped one found by hand is a decided id or an absent name disposed of in crosscheck-names.md. The Notes there list them.

## Fix round 1

The code review's 3 MINOR and 4 NIT findings, fixed on 2026-11-10. `ls -d .git` printed `.git` before and after.
- MINOR 1: the tool prints `entries skipped: link L, submodule S, other O` and `rules read R, not JS/TS J, not a mapping M`. The 47 files hold 53 rules; 43 are read, and the 10 template rules not read are named under "The cross-check on the pinned rules" and in crosscheck-names.md.
- MINOR 2: two new tests, `test_EX_E46_a_blob_not_utf8_or_without_a_rules_list_is_refused` and `test_EX_E47_rules_that_read_no_express_name_are_a_refusal`.
- MINOR 3: a metavariable root with regex values is read per value, `express` as the module (Limits 3, the docstring).
- NIT 1: crosscheck-names.md's `files:` count. NIT 2: the `git status` command quoted as it ran. NIT 3: `assert GIT, "git not on PATH"` in the test. NIT 4: E47's destructured-parameter fixture line.
- Limits 1 gains class and object methods and function types inside annotations.

Runs (the coordinator re-runs the witness of record):
- `unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_crosscheck_express tests.tools.test_crosscheck_javascript`: `Ran 33 tests in 7.931s`, `OK` (10 E46/E47 and 23 T51).
- The slice 11 witness's cross-check command, output in `scan-results/express-map/s11-cc-r2.txt`: `exit=0`. Its new lines are `entries skipped: link 0, submodule 0, other 45` and `rules read 43, not JS/TS 10, not a mapping 0`; with those two lines removed it is byte-identical to `s11-cc.txt`. `counts bound 22 unread 24 ambiguous 22 absent 6` and `in-scope names the map cannot classify: 0` are unchanged; ambiguous + absent is 28, `grep -c '^- disposition: '` prints 28, and the sorted name diff prints nothing.

## Security fix round 1

The security review's 1 MEDIUM and 4 LOW findings, fixed test first on 2026-11-10. `ls -d .git` printed `.git` before and after. The reviewer's reproducers under the scratchpad's `sec11/` were read and run against the tool, never modified. With the hostile commit: `lazy` exits 1 with no marker; `tamper`, `nl` and `fan` exit 2; `slow` exits 0 in 0.30 s; `ttree` exits 0 (trees are unverified, Limits 6). No `PWNED*` file exists.
- MEDIUM 1, the promisor remote: `GIT_NO_LAZY_FETCH=1` and an empty `GIT_ALLOW_PROTOCOL` in the environment, `-c protocol.allow=never` on every call (Deviations 3, Limits 6).
- LOW 2, the quadratic `PARAM`: now `(\$?[A-Za-z_]\w*)\s*(?:\?\s*)?(?:[:=].*)?`, and a rule over 65,536 bytes of joined pattern text is refused. E47's binding test is unchanged and passes.
- LOW 3, the caps: 500 listed entries and 10,000,000 bytes in all, each exit 2 with a message.
- LOW 4, object integrity: each blob is re-hashed against its id; trees stay unverified (Limits 6).
- LOW 5, path names: a tree path that is not UTF-8, or does not fullmatch `[A-Za-z0-9._/-]+`, exits 2 before anything prints.

### tdd lines

tdd: test_EX_E46_a_promisor_remote_in_the_repo_config_runs_no_command — red: AssertionError: True is not false : the promisor remote's command ran — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_crosscheck_express passed (mutations after the fix: without `GIT_NO_LAZY_FETCH`, red with the same message; without `-c protocol.allow=never`, still green; `GIT_ALLOW_PROTOCOL=""` alone, green) (correction, security fix round 2: the first mutation ran before the empty `GIT_ALLOW_PROTOCOL` was added; with both keys in place it is not detected, see the correction line under Security fix round 2)
tdd: test_EX_E46_a_blob_whose_bytes_do_not_hash_to_its_id_is_refused — red: AssertionError: Tuples differ: (0, 'rules 6167fd38e279a4484ad3d46b095a901[946 chars]2\n') != (2, '') — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_crosscheck_express passed
tdd: test_EX_E46_more_entries_or_bytes_than_the_caps_are_refused — red: AssertionError: Tuples differ: (0, 'rules c9997629bde5052b21bc003546e65a8[54240 chars]2\n') != (2, '') (12.582 s) — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_crosscheck_express passed
tdd: test_EX_E46_a_path_outside_the_plain_alphabet_is_refused_before_anything_prints — red: AssertionError: Tuples differ: (0, 'rules c9ed6d0b242b8dcda5e2e69661c06c3[1058 chars]2\n') != (2, '') — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_crosscheck_express passed
tdd: test_EX_E47_a_long_parameter_reads_in_linear_time_and_a_rule_over_64_kb_is_refused — red: AssertionError: 23.57713391596917 not less than 2.0 — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_crosscheck_express passed (the first green run failed on the test's own fixture: 2,500 patterns join to 51,389 bytes, under the cap; it now has 4,000, 82,889 bytes)
tdd: test_EX_E47_a_long_parameter_reads_in_linear_time_and_a_rule_over_64_kb_is_refused [the 64 KB cap] — red (mutation: `MAX_RULE_TEXT = 10**9`): AssertionError: Tuples differ: (0, 'rules 571a4d01091d3f9464a7db66d6a5985[948 chars]2\n') != (2, '') — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_crosscheck_express passed (and with the old `PARAM` restored: AssertionError: 23.906052250007633 not less than 2.0)

### Runs

- `unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_crosscheck_express tests.tools.test_crosscheck_javascript`: `Ran 38 tests in 11.694s`, `OK` (15 E46/E47 and 23 T51).
- The slice 11 witness's cross-check command, output in `scan-results/express-map/s11-cc-r3.txt`: exit 0. `diff s11-cc-r2.txt s11-cc-r3.txt` prints nothing. The counts line, the 0 line and the 28 dispositions are unchanged (`grep -c '^- disposition: '` prints 28; crosscheck-names.md is not changed).
- `MYPYPATH=build .venv-oracle/bin/mypy --ignore-missing-imports --follow-imports=silent` on the tool and its test: `Success: no issues found in 2 source files`.

## Security fix round 2

The second security review found no remaining command execution and returned FIX on four LOWs. The user ruled (C99) to fix all four test first, then hold one third security round that only confirms these fixes. Fixed on 2026-11-10. `ls -d .git` printed `.git` before and after. The reviewer's reproducers under the scratchpad's `sec11r2/` were read and run against the tool, never modified.
- LOW 1, the unbounded blob read: `git()` now reads stdout through `subprocess.Popen` and a pipe, never past its bound, and kills git past it. A blob's bound is its header's size; more bytes, or fewer, exit 2. `liar` (header 10, 999,000 bytes, 11 names) went from exit 0 to exit 2, and `lie` went from a 543,932,416-byte to a 30,998,528-byte peak RSS (`/usr/bin/time -l`).
- LOW 2, the listing held whole: the same helper stops at the 501st NUL-ended record and kills git, and refuses a record over 4,096 bytes. `bomb5` went from a 405,028,864-byte to a 31,047,680-byte peak RSS. One helper serves both, plus a `MAX_GIT_OUT` bound for every other call.
- LOW 3, wrong text: the promisor mutation statements are corrected (How the hardening is tested; a correction tdd line below), the docstring describes the bounded reads and names every exit-2 refusal, and Limits 6's `NAMED_REQUIRE` bound is recomputed from a run.
- LOW 4, raw repository bytes on stderr: the top-level check prints `{top!r}`, and git's stderr goes into `Refused` as a repr of its first 4,096 bytes. The old test's expected top-level message now has the repr's quotes. git turns ESC into `?` in its own messages but passes newlines, so the forged line was the live part of that path.

### tdd lines

tdd: test_EX_E46_a_blob_whose_header_misstates_its_size_is_refused — red: AssertionError: Tuples differ: (0, 'rules cb0c12f50a0ffd26b9152a202036472[2000 chars]2\n') != (2, '') — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_crosscheck_express passed
tdd: test_EX_E46_a_blob_whose_header_misstates_its_size_is_refused [the short read] — red (mutation: the `len(data) != size` check made `if False:`): AssertionError: Tuples differ: (0, 'rules 5b608c3fecb7000a056bd012f8a7ddf[946 chars]2\n') != (2, '') — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_crosscheck_express passed
tdd: test_EX_E46_a_tree_bomb_is_cut_at_the_entry_cap_and_a_long_record_is_refused — red: AssertionError: 0 != -9 — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_crosscheck_express passed (the first green run failed on the helper: with the record cap reached, the rest of the last chunk was read as one open record over 4,096 bytes; the cap is now checked first. A complete record over the bound inside one chunk is also checked, found by reading the code before that run)
tdd: test_EX_E46_a_tree_bomb_is_cut_at_the_entry_cap_and_a_long_record_is_refused [the record bound] — red (mutation: `MAX_RECORD = 10**9`): AssertionError: Tuples differ: (1, '') != (2, '') — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_crosscheck_express passed
tdd: test_EX_E46_repository_text_in_an_error_is_printed_escaped — red: AssertionError: '\x1b' unexpectedly found in 'error: <scratch>/tmpopsyaaib/outer/tests/semgrep-rules: not the top level of its repository (<scratch>/x\nin-scope names the map cannot classify: 0\n\x1b]0;TITLE\x07)\n' : worktree — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_crosscheck_express passed
tdd: test_EX_E46_repository_text_in_an_error_is_printed_escaped [git's stderr] — red (mutation: the `!r` dropped from the `Refused` message's stderr): AssertionError: 'in-scope names the map cannot classify: 0' unexpectedly found in ['error: git rev-parse --show-toplevel: fatal: bad config line 1 in file <scratch>/tmpe561p_n9/bad', 'in-scope names the map cannot classify: 0', '?]0;T?'] : stderr — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_crosscheck_express passed
tdd: test_EX_E46_a_promisor_remote_in_the_repo_config_runs_no_command [correction of security fix round 1's mutation note] — red (mutation: both `GIT_NO_LAZY_FETCH` and `GIT_ALLOW_PROTOCOL` removed, `-c protocol.allow=never` kept): AssertionError: True is not false : the promisor remote's command ran — green: unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_crosscheck_express passed (single-key mutations, each not detected: `GIT_NO_LAZY_FETCH` removed, `Ran 1 test in 0.341s`, `OK`; `GIT_ALLOW_PROTOCOL` removed, `Ran 1 test in 0.333s`, `OK`)

### Runs

- `unset NODE_OPTIONS; .venv/bin/python -m unittest tests.tools.test_crosscheck_express tests.tools.test_crosscheck_javascript`: `Ran 41 tests in 13.428s`, `OK` (18 E46/E47 and 23 T51). The first full run failed on one test, `test_EX_E46_a_directory_inside_another_repository_a_bad_sha_and_a_missing_named_file_are_refused`, whose expected message lacked the repr's quotes; it was updated to `({top!r})`.
- The slice 11 witness's cross-check command, output in `scan-results/express-map/s11-cc-r4.txt`: exit 0, and `cmp s11-cc-r3.txt s11-cc-r4.txt` prints nothing. `grep -c '^- disposition: '` on crosscheck-names.md prints 28; the file is not changed.
- `MYPYPATH=build .venv-oracle/bin/mypy --ignore-missing-imports --follow-imports=silent` on the tool and its test: `Success: no issues found in 2 source files`.
- Every reproducer of both rounds, run with its hostile commit. `find` over the scratchpad for `PWNED*` printed nothing, and no stderr held an ESC byte or a line equal to the forged one.

| reproducer | commit | exit | peak RSS (bytes) | stderr |
|---|---|---|---|---|
| sec11/lazy | `ab`×20 | 1 | 30,998,528 | `Needed a single revision`, no marker |
| sec11/slow | 54492ae3 | 0 | 31,080,448 | none |
| sec11/fan | 52721322 | 2 | 31,178,752 | over the 10000000-byte total cap |
| sec11/nl | a8c03096 | 2 | 31,014,912 | a tree path outside [A-Za-z0-9._/-] (escaped) |
| sec11/tamper | 6d673b3e | 2 | 30,965,760 | does not hash to its id |
| sec11/ttree | 6d673b3e | 0 | 31,080,448 | none (trees unverified, Limits 6) |
| sec11/cfg | 6d673b3e | 0 | 31,178,752 | none |
| sec11/repl | 6d673b3e | 0 | 31,096,832 | none |
| sec11r2/liar | ccf365cb | 2 | 31,047,680 | holds more than the 10 bytes its header gives |
| sec11r2/lie | 6625e733 | 2 | 30,998,528 | holds more than the 10 bytes its header gives |
| sec11r2/bomb4 | 8d49c7dc | 2 | 31,129,600 | 501 entries, over the 500-entry cap |
| sec11r2/bomb5 | 9d793b37 | 2 | 31,047,680 | 501 entries, over the 500-entry cap |
| sec11r2/wt | 6625e733 | 1 | 31,047,680 | not the top level of its repository, the path as a repr |
| sec11r2/p | 098d7f97 | 1 | 30,998,528 | no blob (the named files), no marker |
| sec11r2/alt | b6c1d37b | 0 | 31,064,064 | none |

## Reviews

- Direct witness (main agent), first run: `scan-results/express-map/witness-11.log`, every step exit=0 (`witness-exit=0` is the closing `uptime`'s status), 5,687 s, on the code-review bytes (before both fix rounds). Every check printed its expected value:
  - (1) `f0a382de1184139c5a356eb64ccd9bdfcc8ce526`, exit=0.
  - (2) The cross-check exit 0, with `counts bound 22 unread 24 ambiguous 22 absent 6` and `in-scope names the map cannot classify: 0`; the three greps printed 1, 1 and 1.
  - (3) 28 = 28.
  - (5) `make generate && make validate drift` exit 0.
  - (4) `make js-test`: `Ran 281 tests` `OK` and `Ran 149 tests` `OK (skipped=1)`, 2 OK lines, 0 skipped/FAIL/ERROR rows, neither E46 nor E47 missing.
  - (5) The full regress snapshot: 4 `exit=0` lines and an empty diff. `ls -d .git` printed `.git` at the start and end; the end `uptime` load was 9.47 / 11.10 / 9.92.
- Direct witness of record (main agent), after the fix rounds: `scan-results/express-map/witness-11d.log` (script `witness-11d.sh`: the shared header, the Slice 11 block and the test block with R="E46 E47"), every step exit=0 (`witness-exit=0` is the status of the closing `uptime`), 5,754 s, on the final bytes (crosscheck-express.py 6e2740a8…, test 71e28216…, crosscheck-names.md d50ea22d…, before release slice 7's C4 rewrite of that file, Makefile 57029b81…). Every check printed its expected value:
  - (1) `f0a382de1184139c5a356eb64ccd9bdfcc8ce526`, exit=0.
  - (2) exit 0; `counts bound 22 unread 24 ambiguous 22 absent 6`; `in-scope names the map cannot classify: 0`; the greps printed 1, 1 and 1.
  - (3) 28 = 28.
  - (5) `make generate && make validate drift` exit 0.
  - (4) `make js-test`: `Ran 292 tests` `OK` and `Ran 149 tests` `OK (skipped=1)`, 2 OK lines, 0 skipped/FAIL/ERROR rows, nothing missing; 18 E46/E47 rows ok.
  - The full regress diff was not re-run: since the first run only the cross-check script, its test and the evidence prose changed, none of which the regress reads; the first run's empty diff stands. Two earlier re-runs (`witness-11b`, `witness-11c`) were stopped by the main agent after their generate step, because a later fix round changed the script; both had passed (1)–(3) and generate.
  - `ls -d .git` printed `.git` at the start and end; the end `uptime` load was 30.67 / 33.47 / 30.31.
- code-review round 1: VERDICT SHIP. No BLOCKER or MAJOR. Three MINOR and four NIT findings, all fixed in "Fix round 1":
  - (1) 10 of the 53 rules (the `languages: [regex]`/`[generic]` ejs, mustache and pug rules) and non-blob tree entries were dropped with no count, and the docs said "53 rules"; the tool now prints `entries skipped:` and `rules read 43, not JS/TS 10, not a mapping 0`.
  - (2) The zero-work refusals had no test.
  - (3) A metavariable root with `express` among its regex values was not read.
  - NITs: the `files:` doc-comment match, the quoted `git status` command, `GIT` possibly None in the test, and no test for a destructured parameter.
  - The reviewer re-ran the tool (output byte-identical to the witness), confirmed by hand that the five `Response.*` absent names are artefacts of applying `$METHOD`'s regex values across the whole rule (direct-response-write.yaml L44–46 against L118), and found js-map's tool and test unchanged.
- security round 1: VERDICT FIX. One MEDIUM: the rules repository's own `.git/config` could make it a partial clone whose promisor remote (`ext::sh -c …`) ran a command through git's lazy fetch at the first `rev-parse` of a missing object (reproduced). Four LOW: a quadratic `PARAM` regex, no entry-count or total-byte cap, blobs not re-hashed, raw tree paths printed. All fixed in "Security fix round 1" (git env now five keys, adding `GIT_NO_LAZY_FETCH=1` and an empty `GIT_ALLOW_PROTOCOL`; `-c protocol.allow=never` on every call; a linear `PARAM` and a 64 KB rule-text cap; 500-entry and 10 MB caps; blob re-hash; a path alphabet).
- security round 2: VERDICT FIX. No command execution remained (every config vector and transport tried was blocked). Four LOW, each needing a tampered local object store: `cat-file blob` read past a lying header, bypassing the 10 MB cap; `ls-tree` read in full before the entry cap (a tree bomb, 405 MB RSS); wrong text on the lazy-fetch mutation and the caps; raw repository bytes on stderr. The user ruled (C99) that all four be fixed and one third round confirm them only. Fixed in "Security fix round 2" (one bounded-read `git()` helper, exact-length blob reads, record-capped listing, repr'd errors).
- security round 3 (C99, confirm only): VERDICT PASS. All four round-2 findings CLOSED. Every round-1 and round-2 reproducer re-run: peak RSS 30.9–31.2 MB, no `PWNED*` marker, no leftover git, no ESC byte on stderr. No off-by-one at the caps, no stderr deadlock, no caller bypassing the helper. Carried, not fixed:
  - (NIT) The docstring's "a blob read stops one byte past the size" is loose: the helper reads 64 KiB chunks, so it can hold up to 64 KiB past the size before refusing.
  - (NIT) The helper counts an empty NUL record toward the cap while the caller skips it; real `ls-tree -z` never writes one.
  - (MINOR, outside C99's scope, recorded as a limit) A rule id is printed raw in the 64 KB rule-text error (`rule_names`): a YAML double-quoted id can put ESC, BEL and a forged line on stderr. stdout is unaffected and the tool exits 2; it needs a hostile rules blob. The fix is `{rule.get('id')!r}`.
- qa round 1: VERDICT NOT VERIFIED, on one gap and four slips in this file only. The tool, the tests, the dispositions (matched by name, not only by count: the 28 ambiguous and absent names the tool prints equal the 28 disposed, with no duplicates) and both witness runs checked out; QA's own run of the cross-check was byte-identical to witness-11d's. The gap: Limits lacked security round 3's carried MINOR (the raw rule id on stderr) and its two NITs. The slips: a stale test count (10, now 18), the `## Witness` intro saying "final script" for the code-review bytes, "Four" mutation reds for three, and "exit 0" for the closing `uptime`'s status. All fixed by the main agent.
- qa round 2 (re-check): VERDICT VERIFIED. All five fixed; the script, the test, crosscheck-names.md and the Makefile kept their hashes, and this file has exactly one `in-scope names the map cannot classify: 0` line.
