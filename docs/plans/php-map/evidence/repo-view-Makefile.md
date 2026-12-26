# repo-view: Makefile (Gate 3 grounding)
<!-- sf-repo-view result, 2026-11-11, HEAD 4fb96b6, manual tier (SMTC unhealthy); saved by the main agent from the returned report -->

sf-repo-view, 2026-11-11, branch `php-map`, HEAD `4fb96b6`. **Manual tier.**

**Verdict: FAILED on the SMTC leg only.** You said SMTC is unhealthy, so I did not call it and no SMTC leg ran. Everything below comes from native read-only `Read`, `grep -n` and `git log` at HEAD. Nothing was run, nothing under `../opengrep` was read, and no file was written.

**Freshness.** `git log 9fb65b7..HEAD -- Makefile .gitignore tests/tools/test_regress.py tests/tools/test_regress_javascript.py` is empty, and none of these files has a working-tree change. So the four scope files are byte-for-byte what the Gate 2 grounding read. The Makefile has 624 lines.

## 1. Variables (line, kind, purpose)

| Lines | Variable | Kind | Purpose / who reads it |
|---|---|---|---|
| :23 | `PY` | `:=` `.venv/bin/python` | the tool venv. It is the file prerequisite of most targets (rule :51-54). |
| :24 | `MAPS` | `:=` `$(wildcard maps/*.yaml)` | every map. Read by `validate` :58, `fmt` :61, `drift` :65 and `generate` :95. |
| :25-29 | `GO_MAPS` / `PY_MAPS` / `JAVA_MAPS` / `JS_MAPS` | `:=` `$(shell grep -l …)` | per-language map selection by the `lang:` line (C45). Go `'^lang: go'` and Python `'^lang: python'` have no `$` anchor. Java `'^lang: java$$'` and JS `'^lang: javascript$$'` are anchored. Read by regress-go :295/:299, regress-python :330, regress-java :357/:385 and regress-javascript :437/:449/:453/:471/:486. |
| :30 | `SCRATCH` | `:=` `scan-results` | the shared scratch directory. Removed by `clean`. |
| :32-34 | `JAVA_HOME` | `:=` literal Cellar path | the pinned JDK. `:=` means an exported `JAVA_HOME` cannot replace it; a command-line override still can. |
| :35-38 | `JAVA_FINGERPRINT` | `:=` | the canonical JDK fingerprint (vendor, runtime, ct.sym and modules sha256), checked by `surface-java`. **This is the model for a PHP fingerprint.** |
| :39 | `JAVA_SURFACE` | `:=` | `coverage/java-api-surface.txt` |
| :40-44 | `JAVA_DEPS`, `JAVA_LOCKS` | `:=` | `.java-deps`, `tools/oracle/java/deps` |
| :46 | `.PHONY` | — | see §4 |
| :75-82 | `ORACLE_PY`, `ORACLE_REQ` | `:=` | the Python oracle venv and its hash-pinned requirements |
| :101-106 | `PY_SURFACE` | `:=` | `coverage/python-api-surface.txt` |
| :126-129 | `JAVA_TEST_MODULES` | `:=` | the Java test modules, listed by name. The glob `test_*java*.py` was dropped because it also matched the JS modules. |
| :148-155 | `NODE_BIN` | `:=` literal `/opt/homebrew/Cellar/node/26.7.0/bin` | the pinned node. It is a literal path so witnesses can `sed` it (C90 (8)). **This is the model for a literal `PHP_BIN`.** |
| :156-158 | `NPM_VERSION` | `:=` `11.19.0` | checked before npm runs |
| :159 | `JS_TOOL` | `:=` `tools/oracle/javascript` | the tool package directory |
| :173-178 | `JS_TEST_MODULES`, `JS_SHARED_TESTS` | `:=` | the JS test modules, then the shared modules that hold JS rows |
| :187-197 | `JS_DEPS`, `JS_LOCKS` | `:=` | `.js-deps`, `tools/oracle/javascript/deps` |
| :207-213 | `JS_SURFACE` | `:=` | `coverage/javascript-api-surface.txt` |
| :219-226 | `EX_SURFACE`, `EX_SUPPLEMENT` | `:=` | the Express surface and its 4.x supplement |
| :242-254 | `GO_CORPORA` | `:=` `caddy filebrowser gotify memos shiori` | |
| :255-258 | `GO_RULES` | **`=`** (recursive) `$(filter-out $(JS_RULES),$(wildcard rules/*))` | every rules directory except the JS ones. It is recursive so that `JS_RULES` (:425, defined later) is read where `GO_RULES` is used. It still includes `rules/python`, `rules/java` and the `rules/go-ext-*` directories. Read only by regress-go's scan, :296. |
| :259-260 | `ORACLE_EXT` | `:=` | module prefixes the Go oracle resolves |
| :262-269 | `CORPUS_YAML` | `:=` `corpus.yaml` | overridden by the tests |
| :270 | `CORPUS_DIR` | `:=` `corpus` | |
| :271 | `PY_CORPORA` | `:=` `pip borg` | |
| :272 | `ORACLE_PIP` | `?=` | regress-python's freeze snapshot |
| :273 | `FREEZE` | `:=` `$(SCRATCH)/freeze` | |
| :274 | `FILES_SECONDS` | `?=` 120 | the limit on `corpus.py files`, verify, deps verify, feed, recall, floor and compose (Python :320, Java :369, JS :442-510 passim, feasibility) |
| :275 | `ORACLE_SECONDS` | `?=` 1800 | Python :323, Java :374, JS `jsmap()` :447 and overlay :473, feasibility :587 |
| :276 | `SCAN_SECONDS` | `?=` 1800 | **Read directly** by regress-python :327 and regress-java :382. **Read as the fallback** in `scan_limit()` by regress-javascript :452 and feasibility-express :575. regress-go's scan (:296) has **no limit**. |
| :277-279 | `SCAN_SECONDS_growthbook` | `?=` 3600 | a per-corpus scan limit (express-map C91). It is read through `$(foreach v,$(filter SCAN_SECONDS_%,$(.VARIABLES)),…)` plus `scan_limit()`: regress-javascript :451-452, used at :479, and feasibility-express :574-575, used at :592. **The comment at :277-278 is stale.** It says the variable is "read by regress-javascript only", but feasibility-express reads it too. |
| :280 | `LIMIT_MEM_MB` | `?=` 8192 | |
| :281 | `LIMIT` | `=` `$(PY) tools/limit.py --mem-mb $(LIMIT_MEM_MB)` | |
| :282 | `CORPUS` | `=` `$(PY) tools/corpus.py --config … --corpus-dir …` | |
| :340-352 | `JAVA_CORPORA`, `JAVA_KEYS`, `JAVA_EXPORTS` | `:=` | `remoting stapler`, the floor keys, the javac export |
| :395-422 | `JS_CORPORA_javascript` | `:=` `pm2 verdaccio growthbook` | one corpus list per map, named `JS_CORPORA_<map stem>` |
| :423 | `JS_CORPORA_javascript-ext-express` | `:=` `verdaccio growthbook` | |
| :424 | `JS_CORPORA` | `:=` | the union, with the Node list's order first. Read by the regress-javascript loop and by `js-deps`. |
| :425 | `JS_RULES` | `:=` `rules/javascript rules/javascript-ext-express` | read by `GO_RULES` |
| :426-428 | `EX_C9`, `EX_C9_MAP`, `EX_C9_CORPUS` | `:=` | the C9 rows |
| :429 | `JS_PATHS` | `:=` | the per-corpus `--paths` JSON |
| :430 | `JS_SCRATCH` | `:=` `$(SCRATCH)/js-map/regress` | one directory per corpus |
| :431-432 | `JS_FLOOR_EXT`, `JS_FLOOR_MARKER` | `:=` | the floor's extensions and marker regex. **This is the model for PHP floor flags.** |
| :514-530 | `EX_FEAS_MAP`, `EX_FEAS_SCRATCH`, `EX_FEAS_CORPORA` (`=`) | | feasibility inputs |
| :532-558 | `define EX_FEAS_C9_PY` … `endef`; `export` | | an inline Python recall wrapper |

**The `*_REQUIRED` variables are not Makefile variables.** They are environment assignments inside recipes, read by the test modules to turn a skip into an error:
- `ORACLE_REQUIRED=1` in `oracle-test` :91;
- `JAVA_REQUIRED=1` in `java-test` :132-133;
- `JS_REQUIRED=1` in `js-test` :184-185.

The readers are `tests/tools/test_regress.py:24-25`, `test_jsmap.py:30-31` and `test_lang_java.py:36-37`.

## 2. Targets (line ranges, prerequisites, recipe)

| Lines | Target | Prereqs | Recipe |
|---|---|---|---|
| :48 | `check` | `validate drift unit test` | none of its own (D13: the CI contract) |
| :50 | `venv` | `$(PY)` | — |
| :51-54 | `$(PY)` (file) | `requirements.txt` | `python3 -m venv .venv`; pip install; touch |
| :56-58 | `validate` | `$(PY)` | `build/validate.py`; `build/fmt_map.py --check $(MAPS)` |
| :60-61 | `fmt` | `$(PY)` | `fmt_map.py $(MAPS)` |
| :63-65 | `drift` | `$(PY)` | `generate.py --check`; `coverage.py $$m --check` for each map |
| :67-70 | `unit` | `$(PY)` | `unittest discover -s tests/tools -p 'test_*.py'` |
| :72-73 | `test` | — | `tools/test-rules.sh` |
| :84-87 | `oracle-venv` | — | the hash-pinned mypy venv |
| :89-91 | `oracle-test` | — | mypy check; then `ORACLE_REQUIRED=1` discover |
| :93-95 | `generate` | `validate` | `generate.py`; `coverage.py` for each map |
| :97-99 | `surface` | — | `surface_go.py > coverage/go-api-surface.txt` |
| :108-112 | `surface-python` | — | mypy check; builder `> .new` with `--previous/--keep`, rm on failure; `mv`; count |
| :119-120 | `surface-java` | `$(PY)` | `surface_java.py --java-home --expect-fingerprint`, with `--previous/--keep` if the surface exists, `> .new`; rm on failure; `mv` |
| :123-124 | `java-fingerprint` | `$(PY)` | `--print-fingerprint` |
| :131-133 | `java-test` | `$(PY)` | `JAVA_REQUIRED=1 unittest` on `JAVA_TEST_MODULES`, then the shared modules |
| :140-146 | `java-deps` | `$(PY)` | loop over the **hard-coded** `remoting stapler` (:141): `javadeps.py check-lock`, `fetch`, `verify`, then echo a count |
| :161-171 | `js-tool` | none | see §3 |
| :180-185 | `js-test` | `$(PY)` | see §3 |
| :199-205 | `js-deps` | `$(PY)` | see §3 |
| :215-217 | `surface-javascript` | `$(PY)` | see §3 |
| :228-231 | `surface-express` | `$(PY)` | `env -u NODE_OPTIONS … surface_express.py --tool --node --base --supplement --out`; count |
| :234-240 | `surface-ext` | `$(PY)` | the Go third-party surfaces from `coverage/go-ext.yaml` |
| :284 | `regress` | `regress-go regress-python regress-java regress-javascript` | none (see §3) |
| :286-306 | `regress-go` | `$(PY)`; `SHELL := bash` (:286) | see the per-corpus notes after this table |
| :308-335 | `regress-python` | `$(PY)`; bash | see the per-corpus notes after this table |
| :337-338 | `clean` | — | `rm -rf .venv .venv-oracle $(SCRATCH)`. It does **not** remove `.java-deps` or `.js-deps`. |
| :354-393 | `regress-java` | `$(PY)`; bash | see the per-corpus notes after this table |
| :434-512 | `regress-javascript` | `$(PY)`; bash (:434) | see §3 |
| :560-624 | `feasibility-express` | `$(PY)`; bash (:561) | `.PHONY` at :560, recipe :562-624. It validates the probe map and generates it into `EX_FEAS_SCRATCH/rules/<stem>` (never `rules/`). Per corpus it reuses the JS regress outputs, checks each overlay's `# tsv-sha256`, overlays, scans under `scan_limit`, and runs feed and recall. **This is the precedent for C46's synthetic cost scan**, if that scan becomes a target. |

Per-corpus steps of the three earlier regress recipes:
- **regress-go:** corpus dirs exist (:289); build the Go oracle (:290-291). Then per corpus: oracle (:294), `overlay.py … $(GO_MAPS)` (:295), **one** scan with `$(GO_RULES)` plus the overlay, no limit (:296), feed (:298), recall `--map-only` and +overlay for each Go map (:299-302), the floor if any `nolint:.*gosec` exists (:303), and compose `source-sink` and `source-sink-calls` (:304-305).
- **regress-python:** freeze trap (:312-316). Then per corpus: verify (:319), files (:320), the oracle on 3 platforms (:322-324), `sort -u` merge (:325) with refused paths appended (:326), scan with `SCAN_FILES` and `rules/python` under `$(SCAN_SECONDS)` (:327), feed (:329), recall per map (:330-332), the `nosec` floor (:333) and compose (:334).
- **regress-java:** maps and corpora are non-empty (:357-358); digest trap (:360-364). Then per corpus: verify (:368), files (:369), the classpath from `javadeps verify` (:370), the oracle under `env -i` and `limit.py` into `.tmp`, cleaned on failure (:371-380), refused merge and `mv` (:381), scan with `rules/java` under `$(SCAN_SECONDS)` (:382), feed (:384), recall per map with an `error-file` check (:385-390), the spans floor (:391) and compose (:392).

## 3. The recipes you asked about

**`check`** (:48). Prerequisites only: `validate` (:57-58), `drift` (:64-65), `unit` (:70) and `test` (:73). Every step loops over `$(MAPS)` or discovers `tests/tools/test_*.py`, so `maps/php.yaml`, `rules/php/` and any `tests/tools/test_*php*.py` are picked up **with no edit**. Toolchain-dependent tests must skip there unless `PHP_REQUIRED` is set.

**`regress`** (:284). This is an aggregate with no recipe. Two comments around it disagree with it:
- The header line :9 lists all four sub-targets.
- The comment at :242-243 still says "`make regress` = regress-go, regress-python, then regress-java". **It is stale: it omits regress-javascript.**

Both comments say the sub-targets share `scan-results/` and must never be run with `make -j`.

**`js-tool`** (:161-171). It sets `SHELL := bash` as a target-specific variable at :161 and has no prerequisites. The recipe, from :163:
1. `set -euo pipefail`.
2. Check `env -i $(NODE_BIN)/node --version` is v26.7.0 (:164).
3. Make `cfg=$(mktemp -d)` with `trap 'rm -rf "$cfg"' EXIT` (a cleanup trap, not a digest trap), plus an empty home, user config and global config (:165).
4. Check the npm version against `NPM_VERSION` (:166-167).
5. Run `env -i PATH=… HOME=… LANG=C.UTF-8 node npm ci --ignore-scripts --prefix $(JS_TOOL)` with the empty configs, the public registry and no audit, fund or update-notifier (:168-171).

**`js-deps`** (:199-205). Prerequisite `$(PY)`; it runs under `/bin/sh`. For each `c` in `$(JS_CORPORA)`: `jsdeps.py check-lock $(JS_LOCKS)/$c.lock`, then `fetch … $(JS_DEPS)/$c`, then `verify`, each with `|| exit 1`, then echo `<c>: N packages in …`.

**`js-test`** (:180-185). `SHELL := bash` (:180), prerequisite `$(PY)`. The recipe:
1. `set -euo pipefail`.
2. Every module in `JS_TEST_MODULES` must exist as `tests/tools/$m.py`, or the run stops with `error: … missing (JS_TEST_MODULES)` (:183).
3. `JS_REQUIRED=1 $(PY) -m unittest -v` on `tests.tools.<JS_TEST_MODULES>` (:184).
4. The same on `<JS_SHARED_TESTS>` (:185).

**`surface-javascript`** (:215-217). Prerequisite `$(PY)`. Runs `build/surface_javascript.py --tool $(JS_TOOL) --node $(NODE_BIN)/node --out $(JS_SURFACE)`, adding `--keep $(JS_SURFACE)` if the surface exists (:216), then `grep -vc '^#'` (:217). The builder replaces the file only on success. **It does not depend on `js-tool`**; only the header (:20) says it needs it.

**`regress-javascript`** (:434-512). `SHELL := bash` (:434), prerequisite `$(PY)`. The recipe:
1. `set -euo pipefail`. Fail if `JS_MAPS` or `JS_CORPORA` is empty (:437-438). Each corpus dir must exist (:439). `mkdir -p $(JS_SCRATCH)` (:440).
2. `home=$(mktemp -d)` (:441).
3. **Digest trap** (:442-446): `before=$($(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) tools/jsdeps.py digest $(JS_DEPS))`, with `rm -rf "$home"` and an error on failure. Then `trap 'rc=$?; set +e; rm -rf "$home"; after=$(… digest …); if [ $? -ne 0 ] || [ "$after" != "$before" ]; then echo "error: $(JS_DEPS) changed during regress-javascript" >&2; rc=$(( rc ? rc : 1 )); fi; exit $rc' EXIT`.
4. `jsmap()` (:447-448): a wrapper running node under `env -i` and `limit.py --seconds $(ORACLE_SECONDS)`.
5. One `lst_<map>="…"` per JS map from `JS_CORPORA_<stem>` (:449), and `mine()` to test membership (:450).
6. The per-corpus limits (:451-452): `$(foreach v,$(filter SCAN_SECONDS_%,$(.VARIABLES)),$(subst -,_,$(v))="$($(v))"; )` writes every `SCAN_SECONDS_*` into a bash variable. `scan_limit() { local v="SCAN_SECONDS_${1//-/_}"; echo "${!v:-$(SCAN_SECONDS)}"; }` returns the corpus's own limit or `SCAN_SECONDS`.
7. Print `<map> skipped (empty corpus list)` for any map with an empty list (:453-454).
8. For each corpus (:455-512):
   - fresh `d=$(JS_SCRATCH)/$c` (:457);
   - `corpus.py express`, where exit 0 gives `--surface $(EX_SURFACE) --express N`, exit 1 gives nothing, and anything else is an error (:458-459);
   - verify (:460); files with `--refused` (:461); `jsdeps.py verify` (:462); optional `--paths` (:463);
   - `jsmap oracle … > oracle.tsv.tmp`, rm on failure (:464-466); refused appended, then `mv` (:467);
   - `jsmap anchors` into `.tmp`, then `mv` (:468-470);
   - one overlay per map whose list holds the corpus, with `--base` when the map's surface is not the Node one, into `.tmp` then `mv`, while collecting `rs` (:471-476);
   - an error if the corpus is in no map's list (:477);
   - a timed **single** scan: `SCAN_FILES=… $(LIMIT) --seconds $(scan_limit $c) -- tools/scan.sh … $rs "$d"/*.overlay.yaml`, removing `$(SCRATCH)/$c.json` on failure (:478-481); then `mv` to `scan.json` (:482);
   - `feed.py --anchors`, stderr to `feed.json` (:483); print the overlay out-of-scope and anchor-failure counts (:484-485);
   - per map: recall `--map-only` and +overlay with `--overlay`, plus `--c9` on the C9 map and corpus (:486-489). Save both outputs (:490). Print the TOTAL and framework lines (:491, :494). **Fail on a non-zero `error-file` or `refused-read`** (:492-493). Print the claimed, no-callback-row, shapes and c9 lines (:495-496);
   - the floor `--same-line` and `--next-line` (:498-500);
   - compose `source-sink --map-only` and `--json`, parse both counts and fail if either is missing (:501-505); print (:506-508);
   - `--by-origin` map and +overlay (:509-511).

## 4. `.PHONY` and the header

`.PHONY` (:46) lists: check validate drift unit test generate **coverage** regress regress-go regress-python regress-java regress-javascript surface surface-ext surface-python surface-java java-fingerprint java-test java-deps venv clean fmt oracle-venv oracle-test js-tool js-test surface-javascript surface-express js-deps.
- `coverage` has **no rule** anywhere in the file.
- `feasibility-express` has its own `.PHONY` at :560.

The header comment (:1-21) lists the user-facing targets. It omits `feasibility-express`, `clean`, `venv` and the sub-targets of `check`.

## 5. Corrections to evidence/repository-structure.md §7 (Gate 2, HEAD 9fb65b7)

None of the cited lines moved, because the Makefile is unchanged. Three claims are imprecise:
1. `feasibility-express` `:560-623` should be **`:560-624`**: `.PHONY` at :560, `SHELL` at :561, recipe :562-624. The last line is `sed 's/^/feasibility /' <<< "$$c9"`.
2. "`.PHONY` lists every target by name (`:46`)" is not quite right. :46 omits `feasibility-express`, which has its own `.PHONY` at :560, and it names `coverage`, which has no rule.
3. "per-corpus `SCAN_SECONDS_<corpus>` (`:279`)" is right about where the variable is defined, but the readers should be added:
   - regress-javascript reads it at :451-452 and uses it at :479;
   - feasibility-express reads it at :574-575 and uses it at :592;
   - regress-python (:327) and regress-java (:382) read `$(SCAN_SECONDS)` directly and **ignore any per-corpus value**;
   - regress-go's scan (:296) has no limit at all.

Every other §7 citation checks out at HEAD, including the §5 and §6 Makefile citations: :26-29, :48, :56-58, :60-61, :63-65, :69-70, :72-73, :93-95, :97-99, :234-240, :286-306, :254, :260, :108-112, :84-87, :89-91, :308-335, :271, :327, :119-120, :123-124, :140-146, :141, :131-133, :129, :354-393, :350, :382, :215-217, :228-231, :161-171, :199-205, :180-185, :177, :178, :434-512, :422-424, :425, :284, :4-21, :274-276, :280-282, :337-338, :258, :296, :295, :471-476, :326, :381, :463, :360-364, :442-446, :155-171, :479, :303, :333, :391, :431-432 and :498-500.

## 6. PHP change targets (02-architecture.md C29, C35, C37, C46)

| Item | Where | Change | Model lines |
|---|---|---|---|
| `PHP_MAPS` | add after :29 | `PHP_MAPS := $(shell grep -l '^lang: php$$' $(MAPS))` (C29: anchored, like Java and JS). The unanchored `'^lang: go'` and `'^lang: python'` do not match `lang: php`, so :26-27 stay as they are. | :28-29 |
| `GO_RULES` | :258, and its comment :255-257 | Exclude `rules/php` as well, e.g. `$(filter-out $(JS_RULES) $(PHP_RULES),$(wildcard rules/*))` with `PHP_RULES := rules/php` defined later (this works because `GO_RULES` is recursive). This departs from Python and Java, whose rules stay in the Go scan; C29 makes it explicit. | :258, :425 |
| `php-tool` | new, next to :148-171 | `SHELL := bash`, `set -euo pipefail`. Check a literal `PHP_BIN` Cellar path (C17: 8.5.12) for its version and a fingerprint variable (sha256, version, `-m` list; C32), in the `JAVA_FINGERPRINT` style. Fetch or verify `phpstan.phar` 2.3.5 against a pinned sha256: https, `github.com` with one redirect, no credentials, a temp file then rename (C35). Use `env -i` with an allowlist like :164-171. Refuse to start when `PHPRC`, a non-empty `PHP_INI_SCAN_DIR` or `XDEBUG_*` is set (C32). **The phar's location is not named in 02-architecture.** Gate 3 must name it, and gitignore it if it lands in the tree. | :155-171, :34-38 |
| `surface-php` | new, near :213-217 | Variable `PHP_SURFACE := coverage/php-api-surface.txt`. Run `build/surface_php.py` with the pinned php and phar; `--keep` once the surface exists; replace only on success; `grep -vc '^#'`. | :215-217, :119-120 |
| `php-deps` | new, near :187-205 | Variables `PHP_DEPS := .php-deps` and `PHP_LOCKS := tools/oracle/php/deps`. For each corpus: `tools/phpdeps.py check-lock`, `fetch`, `verify`, then a count. **Only Cacti has a lock** (C28: FreshRSS needs none), so the loop needs its own list or a skip of corpora with no lock. Do not hard-code corpora as :141 does. | :199-205 |
| `php-test` | new, near :173-185 | `PHP_TEST_MODULES` and `PHP_SHARED_TESTS`; the existence check; `PHP_REQUIRED=1 $(PY) -m unittest -v …`. Include `test_regress_php`. | :177-185 |
| `regress-php` | new, after :512 (or after :393) | `SHELL := bash`, `set -euo pipefail`. Fail if `PHP_MAPS` or `PHP_CORPORA` is empty; check the corpus dirs; set up the digest trap. Per corpus: verify → files `--refused` → `phpdeps.py verify` (Cacti) → oracle under `$(LIMIT) --seconds $(ORACLE_SECONDS)` into `.tmp`, renamed only on exit 0 (C37) → refused merge → scan with `SCAN_FILES` under `$(scan_limit $c)` → feed → `overlay_php.py` → recall map alone and +overlay → **fail on a non-zero `error-file` or `internal-error`** (C37, C47 (2); the JS loop is at :492-493) → floor with C20's keys → `compose source-sink`. Remove the scan json on failure (C37: "a scan timeout exits 1, never with a partial count"). **Design point for Gate 3:** C29 and Flow step 4 put "scan → feed → overlay → scan", two scans. Go (:295-296) and JS (:471-479) build the overlay from oracle facts first and scan **once**. Two scans would double Cacti's cost against C46's limit. | :434-512 (JS shape), :354-393 |
| `regress` | :284; comments :9 and :242-243 | Append `regress-php`. Fix :242-243, which already omits regress-javascript. | :284 |
| `PHP_CORPORA` | new | The FreshRSS and Cacti names as `corpus.yaml` will spell them (C19; neither is in `corpus.yaml` yet). Use `:=` so the tests can override it on the command line. | :271, :350 |
| `SCAN_SECONDS_cacti` | optional `?=` after :279; comment :277-278 | C46: the limit is `SCAN_SECONDS` (1,800 s, `:276`, which C46 cites correctly), or `SCAN_SECONDS_cacti` if one is set. **It takes effect only if regress-php copies the `foreach`/`scan_limit` idiom of :451-452.** The Python and Java form (`$(SCAN_SECONDS)`, :327 and :382) would silently ignore it. Amend the :277-278 comment, which is already stale. Defining it adds one harmless definition line to regress-javascript's printed recipe; test E44b gathers every definition and still passes. | :277-279, :451-452, :479 |
| Digest EXIT trap | inside regress-php | `before=$($(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) tools/phpdeps.py digest $(PHP_DEPS))`, then `trap 'rc=$?; set +e; …; after=…; if [ $? -ne 0 ] \|\| [ "$after" != "$before" ]; then echo "error: $(PHP_DEPS) changed during regress-php" >&2; rc=$(( rc ? rc : 1 )); fi; exit $rc' EXIT` (C35). The error text should keep the `error: <dir> changed during regress-<lang>` form that the tests match. If the per-run directories (C31, C32) come from `mktemp` here, clean them in the same trap, as `home` is at :443. | :442-446, :360-364 |
| `.PHONY` and header | :46, :4-21 | Add `surface-php php-tool php-deps php-test regress-php` to `.PHONY` and a header line for each. | :46 |
| Floor flags | inside regress-php | `--ext .php --ext .phtml` and the `phpcs` marker mode from C20 (a new `floor.py` mode; it has no grep-mode equivalent). | :431-432, :498-500 |
| `clean` | :337-338 | No change is needed unless the phar or per-run directories live outside `scan-results/`. | |
| C46 cost scan | optional new target | If the synthetic all-mapped Cacti scan becomes a target, generate into a scratch `rules/<stem>` and never into `rules/`, as feasibility-express does at :569-571. | :560-624 |

**SMTC receipt**
- `smtc map` / `context from-files`: not run. Refused by your instruction (SMTC unhealthy). Outer and inner status: none. No fidelity data. Interpretation: no SMTC evidence.
- Enrichment legs (`inspect file`, `analyze architecture`, `inspect imports`): not run, for the same reason.
- Native fallback: `Read` of the Makefile in full; `grep -n` for rule and variable lines; `git log 9fb65b7..HEAD -- <scope>` (empty). Evidence tier: manual.

---
