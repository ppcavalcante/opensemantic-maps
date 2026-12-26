# Slice 11: the bundled-rule cross-check — 0 in-scope Express names the map cannot classify

## Delivered

A new tool reads the pinned bundled Express rules as git blobs at `f0a382de`, binds handler parameters by arity, and sorts every Express-rooted name it reads into four classes. It printed **`in-scope names the map cannot classify: 0`**, so the map did not change. The 28 leftovers (22 ambiguous, 6 absent) are disposed by hand.

```diff
+ docs/plans/express-map/evidence/crosscheck-express.py   the cross-check: pinned-blob read (C60), binding by arity (C20)
+ tests/tools/test_crosscheck_express.py                  E46 (14) and E47 (4): 18 methods
  Makefile                                                test_crosscheck_express joins JS_TEST_MODULES (C73); nothing else
+ docs/plans/express-map/evidence/crosscheck-names.md     the 28 dispositions and Notes
+ docs/plans/express-map/evidence/slice-11.md
```

No map, rule, generated fixture or coverage file changed (`git status --short -- maps rules tests coverage` printed only the new test). js-map's `crosscheck-javascript.py` and its test are unchanged (C47); the new tool imports its readers by path. No existing signature changed.

```
git ls-tree -r -z <sha> -- javascript/express + 2 named files    92 entries: 47 files read, 45 .js/.ts skipped
  git cat-file -s, then blob (bounded, re-hashed)               53 rules: 43 read, 10 not JS/TS
    roots: express module | handler by arity (2: req,res; 3: +next; 4: err,req,res,next) | unbound $X
      counts bound 22 unread 24 ambiguous 22 absent 6
      in-scope names the map cannot classify: 0
```

**What the 0 proves for completeness.** It counts as js-map C149 does: a bound name with an unreviewed id, or an ambiguous name with an unreviewed candidate. The map has 0 unreviewed ids (C98), so every bound id and every ambiguous candidate is mapped or excluded. The 0 is over the names the tool reads; the Express-shaped names it does not read were found by hand and are each decided or disposed (crosscheck-names.md, Notes).

| class | n | what the dispositions found |
|---|---:|---|
| bound | 22 | 20 ids and 2 open members (`express.Request.*`, `express.Response.*`), 0 unreviewed. `express.Response.get` (excluded) is the same artefact as the absent verbs |
| ambiguous | 22 | 13 are Express names, each mapped: the 6 route verbs on `$APP.$METHOD`, `app.use`, `req.body`, `cookies`, `headers`, `params`, `query`, `res.redirect`. `$EXPRESS.Request` is the `express.Request` interface (excluded). 8 are another library's member: 7 session-cookie options and node-expat's `write` |
| absent | 6 | `express.Request.files` is the upload middleware's `req.files` (express-fileupload); neither pinned typing declares it. `express.Response.delete`, `head`, `options`, `post`, `put` are artefacts: `$METHOD`'s regex values (`direct-response-write.yaml` line 46) taken rule-wide onto `$RES.$METHOD` (line 118). None is an Express 4 or 5 API, so none is a surface gap |
| unread | 24 | other libraries' members: puppeteer, phantom, vm, vm2, sandbox, wkhtmltopdf, xml2json, node-expat, libxmljs, sequelize, the xss sanitizer, String |

**The 10 rules not read** are the ejs, mustache and pug rules under `javascript/express/security/audit/xss/` (`regex` or `generic`; `paths.include` `*.ejs`/`*.html`, `*.mustache`/`*.hbs`/`*.html` or `*.pug`). They match only template syntax (`<%- %>`, `{{{ }}}`, `!=` and `!{ }`, `&attributes`, an interpolation inside `<script>` or `href`) and hold no Express API.

## Proof

Witness of record: `scan-results/express-map/witness-11d.log`, every step exit=0, `witness-exit=0 seconds=5754`, on the final bytes.

| promise | witness | observed |
|---|---|---|
| pinned rules | (1) `rev-parse --verify` | `f0a382de1184139c5a356eb64ccd9bdfcc8ce526`, exit=0 |
| the 0 | (2) the cross-check | exit 0; the counts line and the 0 line; greps 1, 1, 1 |
| every leftover disposed | (3) counts vs `- disposition:` | 28 = 28; QA matched the 28 by name, no duplicates |
| tests | (4) `make js-test` | `Ran 292 tests` `OK`, `Ran 149 tests` `OK (skipped=1)`; 18 E46/E47 rows ok |
| no map change | (5) `make generate && make validate drift` | exit 0 |
| regress | `witness-11.log` (code-review bytes) | 4 `exit=0`, empty diff. Not re-run: only the script, its test and prose changed since, none of which the regress reads |

First red: `can't open file '…/crosscheck-express.py'`. The security fix's red: `AssertionError: True is not false : the promisor remote's command ran`; green after.

**Security, in brief.** Round 1 (FIX) found a real command-execution path: the rules repository's own `.git/config` could make `origin` a promisor remote whose url is `ext::sh -c …`, run by git's lazy fetch of a missing object (reproduced). Closed by a five-key git environment adding `GIT_NO_LAZY_FETCH=1` and an empty `GIT_ALLOW_PROTOCOL` (the repository's `protocol.ext.allow=always` outranks `-c protocol.allow=never`, which is passed too), with four LOWs fixed: a linear `PARAM`, 500-entry and 10 MB caps, blob re-hash, a path alphabet. Round 2 (FIX): no command execution left; four LOWs, each needing a tampered local object store (a lying blob header, a tree bomb at 405 MB RSS, wrong text, raw repository bytes on stderr). Under C99 all four were fixed test first and a third, confirm-only round ran, exceeding the two-round cap once for this slice: PASS, all four CLOSED, every reproducer at 30.9–31.2 MB peak RSS, no `PWNED*` marker. Code review SHIP; QA VERIFIED in round 2, after one gap and four slips in slice-11.md were fixed.

## Limits

- **What binding by arity cannot see:** a handler passed by name or defined outside the pattern; destructured parameters (a typed arrow function that destructures `$REQ` and takes `$RES` binds `$RES` only); lists with `...` (these made 5 of the 22 ambiguous names); 1 or 5+ parameters; type annotations (binding is by position); class and object methods; rules outside the fixed list. Bindings and regex values are rule-wide (the five Response artefacts), and `$REQ.on('...')` reads as `express.Request.on`, not the event id.
- **Carried, not fixed:**
  - The raw rule id on stderr in the 64 KB rule-text error: a hostile blob's double-quoted id can put ESC, BEL or a forged line there; stdout is unaffected and the run exits 2. The fix is `{rule.get('id')!r}` (round 3 MINOR). Two NITs: the docstring's "one byte past" (the helper can hold up to 64 KiB past), and an empty NUL record counted toward the cap.
  - Trees are not verified: a rewritten tree object can list other blob ids under the same paths (`ttree` exits 0); the printed blob hashes show what was read. An `objects/info/alternates` store is not refused.
  - js-map's `NAMED_REQUIRE` is quadratic on a run of `{`: measured 7.98 s per 65,536-byte rule; extrapolated, not run, 152 such rules under `MAX_TOTAL` take about 1,213 s, some 20 minutes. js-map's tool is not changed.
  - `GIT_CONFIG_NOSYSTEM` is not exercised by a test (writing the system config needs root); dropping only `GIT_CONFIG_GLOBAL` while `HOME` is replaced would pass E46.
- The witness of record ended at load averages 30.67 / 33.47 / 30.31.

## Next

Slice 12, completion: every Express name decided, both bars met on verdaccio, growthbook and the 65 rows, every new source-sink function read, the cross-check 0, and the docs updated (BASELINES, CLAUDE.md, DECISIONS D27, TOOLING).

## Recommendation

Confirm. The 0 holds on the final bytes, the 28 dispositions match the tool's names one for one, and none of the 6 absent names is an Express API, so no map change is due. The carried limits concern a hostile rules repository (stderr, tree objects, run time) or names the tool does not read, which were checked by hand. If you want the one-line `!r` fix before slice 12, name it.

Status: slice 11 complete and committed at e78f52a on branch express-map.
Sources: evidence/slice-11.md (Files, How the tool reads the rules, The cross-check on the pinned rules, How the hardening is tested, Witness, tdd lines, Deviations, Limits, Fix round 1, Security fix rounds 1 and 2, Reviews); evidence/crosscheck-names.md; 04-slices.md (rows 11 and 12, C99, Slice 12 interfaces); 00-status.md (slice 11 proof line); scan-results/express-map/witness-11d.log, witness-11.log
Do you accept slice 11's cross-check result — 0 in-scope names the map cannot classify, the 28 hand dispositions, no map change, and the carried limits — (reply "confirm"), or name what should change?
