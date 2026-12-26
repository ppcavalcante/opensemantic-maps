# impact: corpus, floor, Makefile (Gate 3)
<!-- sf-impact result, 2026-11-11, HEAD 9708e34, manual tier (SMTC unhealthy); saved by the main agent from the returned report. Note: the packet wrongly named @codingStandardsIgnoreLine; C20 governs (only phpcs:ignore/disable naming a listed code count) -->

**Verdict: WIDE.** The readers span modules: tools, the Makefile, tests and evidence scripts. Evidence is **Manual tier**: no SMTC leg ran.

**Synthesis.** None of the five planned changes alters output for Go, Python, Java or JS, provided four things hold:
1. `corpus.yaml` gains its PHP entries in the same commit as `LANGS`, or after it.
2. The floor's `phpcs` mode is purely additive. It must not reuse `--keys` or the `KEY` regex, and must not change grep mode's defaults or its `--misses` text.
3. The regress-php scan line does not end in `scan-results/$c.overlay.yaml`.
4. The phar does not land under `tools/`.

All five scope files (`Makefile`, `.gitignore`, `corpus.yaml`, `tools/corpus.py`, `tools/floor.py`) and `tests/tools/` are unchanged from 4fb96b6 to HEAD 9708e34, and have no working-tree edits. So the four repo-view evidence files read the same bytes as HEAD. I checked each claim I relied on, below.

## tools/corpus.py — `LANGS` (:32) gains `php`; `EXT` (:35-36) gains `"php": (".php", ".phtml")`

The symbols are used inside the module like this:
- `load()` checks every corpus's `langs` against `LANGS` (:67-68). Its error text joins `LANGS`, so it gains ", php".
- `extension()` (:159-165) picks from `EXT`. Its error text, "exactly one of python, java or javascript", should name php. No test pins that wording.
- `files()` (:177-214) uses `extension()` and `is_source()`. `DECLARATION` applies to JS names only.
- `Corpus` is unchanged.

**Readers**

| Reader | How it reads | Change for existing languages? |
|---|---|---|
| Makefile `CORPUS` :282, used by regress-python :319-320, regress-java :368-369, regress-javascript :458/:460/:461, feasibility-express :585 | `verify`, `files`, `express` | No. The `EXT` lookups for python, java and javascript are unchanged. |
| `tools/fetch-corpus.sh:8` | `corpus.py fetch` | No (see corpus.yaml for the effect of new entries) |
| `tools/oracle/java/deps/make-lock.sh:40-50` | `corpus.load()`, then `"java" in c.langs` | No. A php corpus is refused, which is correct. |
| `tools/feed.py:97`, `tools/recall.py:219`, `tools/oracle/javascript/jsmap.js:262` | hand **copies** of the JS extensions ("tools/corpus.py's javascript") | No. **Co-change note:** none of them imports `EXT`. Any `.php`/`.phtml` copy in feed, recall or overlay_php will drift unless a test ties it to `corpus.EXT["php"]`. |
| `tests/tools/test_corpus.py` :72-83, :234, :253, :255-261, :263-268, :269-279, :302, :305-307 | real `corpus.py` on fixture configs | No. The asserts check `field langs`, `corpus demo` and the per-language "no in-scope" text. `["rust"]` is still refused, and `["go"]` and `["python","java"]` still exit 2. |
| `tests/tools/test_corpus.py` :309-329, :363-414, :421-435, :441-491 | load, express, files, verify | No |
| `tests/tools/test_jsmap.py:913`, `:1685` | `corpus.py files` (fixture config; real config for growthbook) | No |
| `tests/tools/test_java_map.py:473` | `corpus.py files` (fixture) | No |
| `tests/tools/test_regress_javascript.py:106-110`, `:175` | `corpus.load`, `express_major` | No |
| `docs/plans/python-map/evidence/entry-ids.py:18,43`, `feasibility.py:48,388`, `remeasure.py:420-426`; `docs/plans/js-map/evidence/feasibility-js.py:191-196` | `corpus.py verify/files <name>` with explicit names | No |

No test enumerates `corpus.LANGS` or `EXT`; I grepped `tests/tools`, `tools` and `build`.

Notes:
- `is_source` is case-sensitive, so `Foo.PHP` is not listed.
- `express NAME` on a php corpus exits 1, the Node-only path, which is harmless.
- Update the docstring at :7-11 and docs/TOOLING.md:125-140, which say ".py".

**breaks: none**

## tools/floor.py — new `phpcs` marker mode keyed to a sniff list

How modes are selected today:
- **Span mode** is selected when `--spans` or `--keys` is given (:159-163). The two must go together, and span mode refuses `--marker/--ext/--comment/--next-line/--same-line/--files`.
- **Grep mode** is everything else. Its defaults are applied after that guard (:164-168): marker `nolint:.*gosec`, ext `[".go"]` (C69), comment `//`, and next-line.
- In grep mode, `--next-line` already means "a trailing marker covers its own line; a standalone marker (the line starts with `--comment`) covers the next line" (:199-201). That is C20's `phpcs:ignore` rule, but for only one comment prefix.

What each mode prints:
- **Grep mode:** `{label} lines covered: h/n (p%)` (:210). With `--allow-empty` and no markers it prints `… 0/0 (no markers in scope)` (:204). `--misses` prints `  miss f:ln  <code[:100]>`, which is corpus text (:214).
- **Span mode:** two `fsb-reviewed …` lines plus `fsb spans with no listed key: N` (:124-131). Its misses print keys only.

**Readers**

| Reader | Mode / flags | Change for existing languages? |
|---|---|---|
| Makefile regress-go :303 | grep defaults | No, if the defaults are untouched |
| Makefile regress-python :333 | grep `--marker '#\s*nosec' --ext .py --comment '#' --same-line --label nosec-reviewed --files --allow-empty` | No |
| Makefile regress-java :391 | `--spans --keys --allow-empty` | No, if `--keys` keeps meaning span mode |
| Makefile regress-javascript :498-500 (`JS_FLOOR_EXT`/`JS_FLOOR_MARKER` :431-432) | grep, run twice (`--same-line`, `--next-line`) | No |
| `tests/tools/test_floor.py` | see the pinning tests below | No, if additive |
| `tests/tools/test_regress_javascript.py:283` (T48) | two lines ending `lines covered: 0/0 (no markers in scope)` | No |
| `tests/tools/test_regress_java.py:138-139` (T33), `:170` (T34) | `fsb-reviewed lines covered: 1/1 (100%)`, `fsb spans with no listed key: 0` | No |
| `docs/plans/java-map/evidence/probe-2/floor.py`, `secfloor.py` | standalone scripts that do not import `tools/floor.py` | No |
| `docs/TOOLING.md` | prose | stale text only |

**Tests that pin current behaviour (must keep passing):**
- test_floor.py:23-26: the Go default line equals `fixtures/floor/go/expected.txt`, `gosec-reviewed lines covered: 2/3 (67%)`.
- test_floor.py:55-61, :63-70, :72-80, :82-87: Python. :79-80 pins the misses text **with code**: `  miss -r.py:2  os.system(r)  # nosec`.
- test_floor.py:109-127: JS T46. One `--ext` means that extension alone, and with no `--ext` the default is `.go` (C69, :125-127). The default label is `gosec-reviewed`.
- test_floor.py:150-261: Spans T30. This includes the keys-file grammar at :240-253 (a lowercase or dotted line is refused), "lowercase key" at :191, and span mode excluding the marker flags at :255-261.
- test_floor.py:286-305: SpansFromTheOracle (needs the JDK).

**Conditional breaks: the design must avoid these**
1. **Reusing `--keys` for the sniff list** trips the guard at :159-161, which makes it span mode. Relaxing the guard leaves T30 green, but the Java recipe at :391 relies on the pairing.
2. **Reusing `KEY`** (`[A-Z][A-Z0-9_]*`, :42) or `span_floor`'s keys parser refuses every phpcs code, because codes like `WordPress.Security.EscapeOutput.OutputNotEscaped` have dots and lowercase letters. Widening `KEY` breaks test_floor.py:191 and :240-249. PHP needs its own key-line grammar.
3. **Changing grep mode's `--ext` default or label default** breaks test_floor.py:123-127 and :26.
4. **Making `--misses` print no code for PHP:** C38 (02-architecture :34) says floor prints ids, `file:line` and names only. That needs a phpcs-only print path, because grep mode's misses text is pinned at :79-80.

**Design gaps (not breaks):**
- PHP comments are `//`, `#`, `/* */` and docblock ` *`. A single `--comment` prefix misreads a standalone `# phpcs:ignore` as same-line.
- There is no `phpcs:disable`…`enable` block mode.
- These are pre-existing crash paths, now more likely on Cacti: in next-line mode, a marker on a file's last line raises `IndexError`, and `open(path)`/`text=True` decoding of a non-UTF-8 file raises `UnicodeDecodeError` (:181-201).

**Spec conflict for the caller.** Your brief names `@codingStandardsIgnoreLine`. C20 (02-architecture :16, :79) names `phpcs:ignore` and `phpcs:disable` naming a listed code, says "bare markers do not count", and says nothing about the legacy `@codingStandardsIgnore*` forms. `@codingStandardsIgnoreLine` names no code, so under C20 it would not count. Settle this before Gate 3 fixes the mode.

**breaks: none** (if additive; the four conditional breaks above happen only if the mode reuses `--keys`/`KEY`, changes grep defaults, or changes grep-mode misses)

## corpus.yaml — two new corpora, FreshRSS and Cacti, `langs: ["php"]`, with scope paths

**Readers**

| Reader | Change for existing languages? |
|---|---|
| `tools/corpus.py` `load()` (:44-82; every subcommand loads **every** entry) and `express_major()` (:85-93) | No, once `LANGS` has `php`. **Before that, every call fails with exit 2 (`field langs`).** |
| Makefile `$(CORPUS)` with default `CORPUS_YAML` (:262-282): regress-python :319-320, regress-java :368-369, regress-javascript :458-461, feasibility-express :585 | No. The corpus lists are explicit (`GO_CORPORA` :254, `PY_CORPORA` :271, `JAVA_CORPORA` :350, `JS_CORPORA*` :395-424), so the new corpora enter no existing loop. `java-deps` hard-codes `remoting stapler` (:141). |
| `tools/fetch-corpus.sh` (no args = fetch all) | **Behaviour change:** a bare `tools/fetch-corpus.sh` now also clones freshrss and cacti (network, about 340k lines), and exits 1 if either clone fails. Fetches by name are unchanged. |
| `tools/oracle/java/deps/make-lock.sh:43-47` | No (java-only filter) |
| test_corpus.py:269-279 (T32: "every entry of the real corpus.yaml loads"), :309-329 (T49), :421-435 (EX_E42: `corpus.py express growthbook`/`pm2` on the real config) | No after `LANGS`; **red before it** |
| test_regress_javascript.py:106-110 (`express_corpora`, which filters to `javascript` with an express major), E44 :112-129, E44b :131-154, E45 :156-176 (runs the printed `corpus.py express` against the real config) | No after `LANGS`; **red before it** |
| test_jsmap.py:1685 (`corpus.py files growthbook`, real config) | No after `LANGS`; **red before it** (when growthbook is fetched) |
| python-map evidence `entry-ids.py`, `feasibility.py`, `remeasure.py`; js-map `feasibility-js.py` (default config, explicit names) | No after `LANGS`; fail with exit 2 before it |

Entry constraints:
- `name` must match `[a-z0-9][a-z0-9-]*` (:30). Use `freshrss` and `cacti`; `FreshRSS` is refused.
- Commits are 40 lowercase hex, `repo` is https, and `paths`/`exclude` are relative globs.
- Leave out the `express:` field.

The repo-view note (test_regress.py §5) is right: a `lang="php"` fixture through the real `corpus.py` needs `php` in `LANGS`.

**breaks: none** if it lands with or after the `LANGS` change. Otherwise it breaks test_corpus.py:269-279, :309-329, :421-435; test_regress_javascript.py:112-176 (E44, E44b, E45); test_jsmap.py:1685; and every `make regress-python`/`regress-java`/`regress-javascript`/`feasibility-express` run.

## Makefile — `GO_RULES`, `regress`, `PHP_MAPS`, new targets, `.PHONY`

I checked the repo-view claims at HEAD:
- `PHP_MAPS` goes after :29 (`JS_MAPS`).
- `GO_RULES` is recursive at :258 (comment :255-257). `JS_RULES` is set later at :425.
- `regress` is at :284, and `.PHONY` is at :46. `.PHONY` lists `coverage`, which has no rule; `feasibility-express` has its own `.PHONY` at :560.
- The `SCAN_SECONDS_*` foreach and `scan_limit` are at :451-452 (used at :479) and :574-575 (used at :592).
- Two comments are stale: :242-243 omits regress-javascript, and :277-278 says "read by regress-javascript only", but feasibility-express reads it too.

**Readers**

| Change | Readers | Change for existing languages? |
|---|---|---|
| `GO_RULES` also filters `rules/php` | regress-go :296 only. Tests: test_regress_javascript.py:59-67 (T47: scan dirs == `RULE_DIRS − JS_RULE_DIRS`, in a temp tree without `rules/php`) and :69-77 (E43); test_regress.py:168-177 (T22(a), scan stub exits 1); js-map `evidence/regress-snapshot.sh` (hashes regress-go output) | No. It is a no-op until `rules/php` exists. Without it, `make generate` would put `rules/php` into the Go scan: no points on `.go` files, but extra rule load and cost. The snapshot script is the witness. A broader `rules/php%` would also cover future `php-ext-*` maps. |
| `regress` gains `regress-php` | E43 :69-77 (`make -n regress` in a temp tree with no php map) | **No, under three constraints.** (a) The regress-php scan line must not end in ` scan-results/$c.overlay.yaml`, or E43's `len(go) == 1` fails. Use a per-corpus dir like JS's `"$d"/*.overlay.yaml`, not `$(SCRATCH)/$$c.overlay.yaml`. C29's two-scan flow also adds a second `tools/scan.sh` match. (b) No prerequisite may be a file with no rule, such as the phar, or `make -n` errors. (c) The empty-`PHP_MAPS`/`PHP_CORPORA` checks must be bash-time, as Java and JS do them, never `$(error)`/`$(if …)` at expansion. Intended change: `make regress` now also needs the PHP toolchain; regress-php runs last, so the earlier targets complete first. |
| `PHP_MAPS := $(shell grep -l '^lang: php$$' $(MAPS))` | all make invocations (parse-time) | No. The unanchored `'^lang: go'`/`'^lang: python'` (:26-27) do not match `lang: php`. Keep every other PHP `$(shell …)` cheap and toolchain-free, such as no `php --version` at parse time: the dry-run tests and `make check` parse the file. |
| new `php-tool`, `surface-php`, `php-deps`, `php-test`, `regress-php` | test_jsdeps.py:742-766 (T35) parses **every** recipe (`recipes()` :720-734) | No, if no PHP recipe matches `/npm\b`, `npm ci/install/...`, `pnpm`, `yarn`, `corepack` or `npx` (:747-749). |
| `SCAN_SECONDS_cacti ?=` (C46, optional) | E44b :131-154 gathers every `SCAN_SECONDS_*="…";` from the printed regress-javascript and evaluates only pm2, verdaccio and growthbook | No; it adds one harmless definition. It only takes effect if regress-php copies the :451-452 idiom. |
| `.PHONY` :46 gains them | make only; `recipes()` skips lines starting with `.` | No |
| — | test_regress_javascript.py:53-57 (regress-java loop), :79-92 (java-test modules: `test_*php*` names contain no "java"); test_java_map.py:20, test_jsmap.py:22, test_recall.py:305 (regex `^JAVA_HOME :=`/`^NODE_BIN :=`); test_regress.py:121-128; test_regress_java.py:116-119, :256-258; test_corpus.py:406-414; express-map `evidence/regress-snapshot.sh:48` | No |

**Pinning tests:**
- test_regress_javascript.py:59-67, :69-77, :112-129, :131-154, :156-176
- test_jsdeps.py:744-766
- test_regress.py:130-215
- test_regress_java.py:129-282
- test_regress_javascript.py:274-368

**Red line:** add `"php"` to `RULE_DIRS` (:16), subtract it at :67, and assert no `rules/php` in E43.

**breaks: none** (under the E43, prerequisite and parse-time constraints above)

## .gitignore — gains `.php-deps/` and the phar's location

| Reader | Change for existing languages? |
|---|---|
| git itself (`git status`, `add`) for this repo | No. No tool or test runs git on this repo, and test_corpus.py:223 writes a fixture-repo `.gitignore` only. |
| test_jsdeps.py:760-766 (T35) walks **the filesystem** under `tools/` (not git), reading every file except `node_modules`, `package.json`, `package-lock.json` and `*.lock/.jar/.class/.pyc`; any file but `make-lock.py` naming `npm`, `pnpm`, `yarn`, `corepack` or `npx` fails it | **Conditional break:** if the phar (about 20+ MB of bundled vendor code) is stored under `tools/oracle/php/`, T35 reads it whether or not it is gitignored, and fails if any bundled text contains those words (likely, but unverified). It also slows `make check`. Put the phar outside `tools/` (e.g. `.php-tool/`), or add `.phar` to T35's exclusions as a deliberate change. `tools/phpdeps.py` and `tools/oracle/php/*` must not use those words either. |
| `make clean` :337-338 | No. It removes `.venv .venv-oracle scan-results` only, and `.java-deps`/`.js-deps` are kept; keep `.php-deps` out of `clean` too. A phar under `scan-results/` would be covered by :4 but deleted by `clean`. |

Add the entry on its own line with its own comment line, never a trailing comment (:2). It should follow :10-15. `.php-deps` and `tools/oracle/php` do not exist yet.

**breaks: none** (one conditional break: T35 if the phar lands under `tools/`)

Limitations: Manual tier: no SMTC leg ran (caller: SMTC unhealthy), so readers come from `grep -rn`/`sed`/Read only, not a call or dependency graph. Dynamic readers (e.g. `sys.path` imports built at runtime) may be missed beyond the grep patterns used. I ran no test or make target, `-n` included, so every "still passes" is read from the test and recipe text, not executed. That a phar contains the T35 words is unverified. `docs/*.md` prose readers are listed only where they go stale, and `../opengrep` was not read.

**SMTC receipt**
- `search symbol` / `callers` / `review blast-radius --reverse` / `review impact`: **not run** (caller: SMTC unhealthy). No outer or inner status, no fidelity, no ref. Interpretation: no graph evidence.
- Native fallback (as the caller instructed): `Read` of tools/corpus.py, tools/floor.py, tests/tools/test_corpus.py and test_floor.py; `sed -n` of Makefile :1-48, :125-186, :240-306, :337-338, :449-500, :560-593, test_regress_javascript.py :1-180, test_jsdeps.py :720-766, corpus.yaml and .gitignore; `grep -rn` for readers across tools/, build/, tests/tools/, the Makefile and docs/plans/*/evidence/; `git log 4fb96b6..HEAD` over the scope (empty). Tier: Manual.

Files:
- <repo>/tools/corpus.py
- <repo>/tools/floor.py
- <repo>/corpus.yaml
- <repo>/Makefile
- <repo>/.gitignore
- <repo>/tests/tools/test_corpus.py
- <repo>/tests/tools/test_floor.py
- <repo>/tests/tools/test_regress_javascript.py
- <repo>/tests/tools/test_jsdeps.py
- <repo>/tests/tools/test_regress.py
- <repo>/tests/tools/test_regress_java.py
- <repo>/tests/tools/test_jsmap.py
- <repo>/docs/plans/js-map/evidence/regress-snapshot.sh
