# `make check` IS the CI contract (DECISIONS.md D13). It needs no corpus, but its first run downloads
# the Python packages of requirements.txt (hash-pinned) from PyPI into .venv and it needs the engine
# built per docs/BUILD.md. PYTHON (default python3) must be Python 3.11–3.14: make PYTHON=<it> check.
# A hosted CI, once the repo has a remote, runs exactly it.
#
#   make check     validate -> generated output current -> coverage current -> unit tests -> rule tests
#   make oracle-venv  hash-pinned mypy for the Python oracle (network: PyPI)
#   make oracle-test  the unit tests again, with the mypy ones (network: PyPI, T31)
#   make generate  maps/ -> rules/ + tests/*/generated/ + coverage/*.json
#   make fmt       canonical map layout (validate fails without it)
#   make regress   corpus measurements: regress-go, regress-python, regress-java, regress-javascript, regress-php, regress-csharp (needs tools/fetch-corpus.sh, Go, oracle-venv, the pinned JDK, java-deps, js-tool, js-deps, php-tool, php-deps, csharp-tool, csharp-deps; regress-csharp fetches the packs when absent)
#   make surface   re-enumerate the Go API surface (after a Go toolchain bump)
#   make surface-ext  re-enumerate pinned third-party surfaces (coverage/go-ext.yaml)
#   make surface-python  re-enumerate the Python stdlib surface (pinned mypy typeshed; needs oracle-venv)
#   make surface-java    re-enumerate the Java API surface, releases 8-27 (needs the pinned JDK)
#   make java-fingerprint  print the pinned JDK's canonical fingerprint (for JAVA_FINGERPRINT)
#   make java-test  the Java tests, with the pinned JDK required (JAVA_REQUIRED=1)
#   make java-deps  fetch the Java corpora's reviewed dependency jars into .java-deps/ (network)
#   make js-tool   install the pinned TypeScript and @types/node into tools/oracle/javascript/node_modules (network: npm registry)
#   make js-test   the JS tests, with the pinned node and the tool package required (JS_REQUIRED=1)
#   make js-deps   fetch the JS corpora's reviewed dependency tarballs into .js-deps/ (network: npm registry)
#   make surface-javascript  re-enumerate the JS/TS surface of Node 22, 24, 26 (needs js-tool)
#   make surface-express     re-enumerate the Express 4.x + 5.x surface (needs js-tool)
#   make php-tool  fetch or verify the pinned phpstan.phar and its .asc into .php-tool/, and check the pinned php (network: github.com)
#   make surface-php  re-enumerate the PHP surface, 7.4-8.6, from the phar's phpstorm-stubs (needs php-tool)
#   make php-test  the PHP tests, with the pinned php and the phar required (PHP_REQUIRED=1)
#   make php-deps  fetch the PHP corpora's reviewed dependency zipballs into .php-deps/ (network: api.github.com, codeload.github.com)
#   make csharp-tool  check the pinned .NET SDK against sdk.lock and build our C# tool into .csharp-tool/ inside the no-network profile
#   make csharp-packs fetch (when absent) and verify the 16 pinned reference packs into .csharp-packs/ (network: api.nuget.org)
#   make surface-csharp  re-enumerate the C# surface, netcoreapp3.1 and net5.0-net11.0, from the reference packs (needs csharp-tool)
#   make csharp-deps  check, fetch (when it does not verify) and verify the C# corpora's reviewed dependency locks into .csharp-deps/ (network: api.nuget.org)
#   make csharp-test  the C# tests, with the SDK, our tool, the packs and the engine required (CSHARP_REQUIRED=1)

# The interpreter that builds .venv (release C23, C40, C53): Python 3.11–3.14, refused otherwise
# by the $(PY) recipe before .venv is made or removed. Exported, so tools/test-rules.sh and the
# tests that run make see the same one.
PYTHON  ?= python3
export PYTHON
PY      := .venv/bin/python
# C53: the major.minor of $(PYTHON) and of the Python that built .venv (its pyvenv.cfg `version`
# line), read at parse time. .venv/bin/python links to the shared base interpreter, so its age
# says nothing about this .venv: a build is current only while pyvenv.cfg, which the recipe
# touches after pip succeeds, is newer than requirements.txt (VENV_STALE).
PYTHON_MM  := $(shell $(PYTHON) -I -c 'import sys; print(*sys.version_info[:2], sep=".")' 2>/dev/null)
VENV_MM    := $(shell sed -n 's/^version *= *\([0-9]*\.[0-9]*\).*/\1/p' .venv/pyvenv.cfg 2>/dev/null)
VENV_STALE := $(shell [ .venv/pyvenv.cfg -nt requirements.txt ] || echo stale)
# .venv is this Makefile's own: run from its directory, never through a link (the checks below)
MAKEFILE_DIR := $(realpath $(dir $(lastword $(MAKEFILE_LIST))))
MAPS    := $(wildcard maps/*.yaml)
# per language, by each map's `lang:` line (C45); a corpus loop runs its own language's maps only
GO_MAPS := $(shell grep -l '^lang: go' $(MAPS))
PY_MAPS := $(shell grep -l '^lang: python' $(MAPS))
JAVA_MAPS := $(shell grep -l '^lang: java$$' $(MAPS))
JS_MAPS   := $(shell grep -l '^lang: javascript$$' $(MAPS))
PHP_MAPS  := $(shell grep -l '^lang: php$$' $(MAPS))
CS_MAPS   := $(shell grep -l '^lang: csharp$$' $(MAPS))
SCRATCH := scan-results

# The pinned JDK (java-map C20; gate2-measurements M4). `:=`, so an exported
# JAVA_HOME cannot replace the pin; a make command-line override still can (tests).
JAVA_HOME := /opt/homebrew/Cellar/openjdk/27/libexec/openjdk.jdk/Contents/Home
# Its canonical fingerprint, printed by `make java-fingerprint` and checked against
# an independent `shasum -a 256` of lib/ct.sym and lib/modules (slice-1.md);
# `make surface-java` refuses any other JDK (C20, C50 (2)).
JAVA_FINGERPRINT := vendor=Homebrew;runtime=27;ct.sym=29c9497f6e7eb95ae12862779a3a53140de68348a0667788fe8f91bd30544937;modules=55720b0a8c4fca948e4ff4032788e2884b15d64df0202d5a29930dd596f97458
JAVA_SURFACE := coverage/java-api-surface.txt
# The Java corpora's dependency jars (java-map C19, C46): one reviewed lock per
# corpus under JAVA_LOCKS, made by tools/oracle/java/deps/make-lock.sh (C43), and
# one jar directory per corpus under JAVA_DEPS.
JAVA_DEPS  := .java-deps
JAVA_LOCKS := tools/oracle/java/deps

.PHONY: check validate drift unit test generate coverage regress regress-go regress-python regress-java regress-javascript surface surface-ext surface-python surface-java java-fingerprint java-test java-deps venv clean fmt oracle-venv oracle-test js-tool js-test surface-javascript surface-express js-deps php-tool surface-php php-test php-measure php-deps regress-php go-test venv-rebuild venv-force csharp-tool csharp-packs csharp-deps surface-csharp csharp-test regress-csharp

check: validate drift unit test

# What decides a rebuild (C53). With PYTHON outside 3.11–3.14 (or not found), $(PY) is always
# remade, so its recipe refuses and nothing is removed; inside the range, a .venv of another
# major.minor, or stale for requirements.txt, is removed by venv-rebuild first.
venv: $(PY)
ifeq ($(filter 3.11 3.12 3.13 3.14,$(PYTHON_MM)),)
$(PY): venv-force
else
ifneq ($(PYTHON_MM),$(VENV_MM))
$(PY): venv-rebuild
endif
ifneq ($(VENV_STALE),)
$(PY): venv-rebuild
endif
endif
# run before .venv is removed or made: only in the Makefile's own directory (so `make -f` from
# elsewhere touches no other .venv), and never through a symlinked .venv (venv --clear would
# empty its target)
VENV_GUARD = @[ "$(realpath $(CURDIR))" = "$(MAKEFILE_DIR)" ] || { echo "error: run make in $(MAKEFILE_DIR), whose .venv this Makefile builds, not with -f from $(CURDIR)" >&2; exit 1; }; \
	[ ! -L .venv ] || { echo "error: .venv is a symlink (to $$(readlink .venv)); make builds .venv as a directory: remove the link" >&2; exit 1; }
venv-force:
venv-rebuild:
	$(VENV_GUARD)
	rm -rf .venv
# a failed venv or install removes .venv, so a half-built one is never taken as current;
# pyvenv.cfg is dated back to requirements.txt's time until pip has succeeded
$(PY):
	$(VENV_GUARD)
	@case "$(PYTHON_MM)" in 3.11|3.12|3.13|3.14) ;; *) echo "error: PYTHON=$(PYTHON) is $(if $(PYTHON_MM),Python $(PYTHON_MM),not a Python make can run); .venv needs Python 3.11–3.14: run make PYTHON=<a Python 3.11–3.14 interpreter> $(or $(MAKECMDGOALS),check)" >&2; exit 1;; esac
	$(PYTHON) -I -m venv --clear .venv || { rm -rf .venv; exit 1; }
	@touch -r requirements.txt .venv/pyvenv.cfg
	$(PY) -I -m pip install -q --disable-pip-version-check --require-hashes --only-binary=:all: -r requirements.txt || { rm -rf .venv; exit 1; }
	@touch .venv/pyvenv.cfg

validate: $(PY)
	$(PY) build/validate.py
	$(PY) build/fmt_map.py --check $(MAPS)

fmt: $(PY)
	$(PY) build/fmt_map.py $(MAPS)

drift: $(PY)
	$(PY) build/generate.py --check
	@for m in $(MAPS); do $(PY) build/coverage.py $$m --check || exit 1; done

# tests/tools/: stdlib unittest. Tests that need mypy skip here; oracle-test
# runs them with the .venv-oracle Python (C37).
unit: $(PY)
	$(PY) -m unittest discover -s tests/tools -p 'test_*.py'

test: $(PY)
	PYTHON=$(abspath $(PY)) tools/test-rules.sh

# The Python oracle's own environment: mypy 2.3.1 pure-Python (--no-binary: the
# compiled wheel rejects Python subclasses of its visitors), every distribution
# hash-pinned. --no-build-isolation builds mypy with the hashed setuptools
# installed first (the lines above `# runtime` in requirements.txt, wheels only,
# so that step builds nothing), instead of unhashed build dependencies pip would
# fetch into an isolated env (C41, TM12).
ORACLE_PY  := .venv-oracle/bin/python
ORACLE_REQ := tools/oracle/python/requirements.txt

oracle-venv:
	$(PYTHON) -I -m venv .venv-oracle
	sed '/^# runtime/q' $(ORACLE_REQ) | $(ORACLE_PY) -I -m pip install -q --require-hashes --only-binary :all: -r /dev/stdin
	$(ORACLE_PY) -I -m pip install -q --require-hashes --no-build-isolation --no-binary mypy -r $(ORACLE_REQ)

oracle-test:
	@$(ORACLE_PY) -c 'import mypy' 2>/dev/null || { echo "error: no mypy in $(ORACLE_PY) — run make oracle-venv" >&2; exit 1; }
	ORACLE_REQUIRED=1 $(ORACLE_PY) -m unittest discover -s tests/tools -p 'test_*.py'

# The Go oracle's --bindings smoke test (release C39): it builds tools/oracle/go, which
# fetches golang.org/x/tools from the Go module proxy, so make check skips it.
go-test: $(PY)
	GO_REQUIRED=1 GOTOOLCHAIN=local $(PY) -m unittest -v tests.tools.test_oracle_go

generate: validate
	$(PY) build/generate.py
	@for m in $(MAPS); do $(PY) build/coverage.py $$m; done

surface: $(PY)
	$(PY) build/surface_go.py > coverage/go-api-surface.txt
	@head -3 coverage/go-api-surface.txt

# The Python stdlib surface from the typeshed bundled in the pinned mypy: the
# union of Python 3.10-3.15 on linux, win32 and darwin (18 builds), each item with
# its version range (added=/removed=). `since` carries forward from the committed
# file (C27); --keep fails the build if a committed id would leave the surface
# (python-surface-gaps C9, C12); the file is replaced only when the builder succeeds.
PY_SURFACE := coverage/python-api-surface.txt

surface-python:
	@$(ORACLE_PY) -c 'import mypy' 2>/dev/null || { echo "error: no mypy in $(ORACLE_PY) — run make oracle-venv" >&2; exit 1; }
	$(ORACLE_PY) build/surface_python.py --previous $(PY_SURFACE) --keep $(PY_SURFACE) > $(PY_SURFACE).new || { rm -f $(PY_SURFACE).new; exit 1; }
	mv $(PY_SURFACE).new $(PY_SURFACE)
	@grep -vc '^#' $(PY_SURFACE)

# The Java API surface of releases 8-27 from the pinned JDK's ct.sym (java-map
# C10): tools/oracle/java/JavaMap.java once per release, merged by
# build/surface_java.py, which refuses a JDK whose fingerprint is not
# JAVA_FINGERPRINT (C20, C50 (2)). `since` carries forward and --keep refuses a
# lost id only once the surface exists; the file is replaced only on success.
surface-java: $(PY)
	$(PY) build/surface_java.py --java-home $(JAVA_HOME) --expect-fingerprint '$(JAVA_FINGERPRINT)' $$( [ -f $(JAVA_SURFACE) ] && echo --previous $(JAVA_SURFACE) --keep $(JAVA_SURFACE) ) > $(JAVA_SURFACE).new || { rm -f $(JAVA_SURFACE).new; exit 1; }; mv $(JAVA_SURFACE).new $(JAVA_SURFACE)

# The canonical fingerprint of $(JAVA_HOME), reviewed and then written into JAVA_FINGERPRINT (T42).
java-fingerprint: $(PY)
	@$(PY) build/surface_java.py --java-home $(JAVA_HOME) --print-fingerprint

# The Java test modules, by name: the glob test_*java*.py also matched the
# JavaScript modules (js-map C43, C91). The second run holds the Java rows
# living in shared tools' test modules (java-map C60).
JAVA_TEST_MODULES := test_crosscheck_java test_generate_java test_java_feasibility test_java_map test_javadeps test_lang_java test_regress_java test_surface_java

java-test: $(PY)
	JAVA_REQUIRED=1 $(PY) -m unittest -v $(addprefix tests.tools.,$(JAVA_TEST_MODULES))
	JAVA_REQUIRED=1 $(PY) -m unittest -v tests.tools.test_recall tests.tools.test_floor tests.tools.test_feed tests.tools.test_corpus tests.tools.test_validate tests.tools.test_common

# Each lock is checked, then its jars fetched over https from the allowed hosts
# into $(JAVA_DEPS)/<corpus>/, each checked against the lock's SHA-256 and the
# host's .sha1 and refused with a manifest Class-Path (tools/javadeps.py).
# Then the directory is verified: a jar left over from an older lock fails here,
# not later in regress-java.
java-deps: $(PY)
	@for c in remoting stapler; do \
	  $(PY) tools/javadeps.py check-lock $(JAVA_LOCKS)/$$c.lock || exit 1; \
	  $(PY) tools/javadeps.py fetch $(JAVA_LOCKS)/$$c.lock $(JAVA_DEPS)/$$c || exit 1; \
	  $(PY) tools/javadeps.py verify $(JAVA_LOCKS)/$$c.lock $(JAVA_DEPS)/$$c > /dev/null || exit 1; \
	  echo "$$c: $$(wc -l < $(JAVA_LOCKS)/$$c.lock | tr -d ' ') jars in $(JAVA_DEPS)/$$c"; \
	done

# The JS/TS tool package (js-map C21, C48, C55): TypeScript 6.0.3 and the three
# @types/node copies, from the committed package-lock.json only, installed by
# `npm ci --ignore-scripts` into tools/oracle/javascript/node_modules
# (gitignored). npm runs from the pinned Homebrew node by absolute path, under
# `env -i` with an allowlisted environment (PATH, a scratch HOME, LANG), empty
# user and global npm configs and the public registry; node must be v26.7.0.
# NODE_BIN is a literal path, so the witnesses can read it with sed (C90 (8)).
NODE_BIN := /opt/homebrew/Cellar/node/26.7.0/bin
# NODE_BIN/npm is a symlink to Homebrew's global npm (/opt/homebrew/lib/node_modules),
# outside the pinned Cellar, so its version is checked before it runs
NPM_VERSION := 11.19.0
JS_TOOL  := tools/oracle/javascript

js-tool: SHELL := bash
js-tool:
	@set -euo pipefail; \
	test "$$(env -i "$(NODE_BIN)/node" --version)" = v26.7.0 || { echo "error: $(NODE_BIN)/node is not v26.7.0" >&2; exit 1; }; \
	cfg=$$(mktemp -d); trap 'rm -rf "$$cfg"' EXIT; mkdir "$$cfg/home"; : > "$$cfg/user"; : > "$$cfg/global"; \
	v=$$(env -i PATH="$(NODE_BIN):/usr/bin:/bin" HOME="$$cfg/home" LANG=C.UTF-8 $(NODE_BIN)/node $(NODE_BIN)/npm --version); \
	test "$$v" = "$(NPM_VERSION)" || { echo "error: $(NODE_BIN)/npm is $$v, which is not $(NPM_VERSION)" >&2; exit 1; }; \
	env -i PATH="$(NODE_BIN):/usr/bin:/bin" HOME="$$cfg/home" LANG=C.UTF-8 \
	  $(NODE_BIN)/node $(NODE_BIN)/npm ci --ignore-scripts --prefix $(JS_TOOL) \
	  --userconfig "$$cfg/user" --globalconfig "$$cfg/global" --registry=https://registry.npmjs.org/ \
	  --no-audit --no-fund --no-update-notifier

# The JS tests (js-map C85): JS_REQUIRED=1, so a missing node or tool package is
# an error, not a skip. First the JS test modules, listed by name in
# JS_TEST_MODULES (each slice that adds one adds it here; a listed module that
# does not exist fails the run), then the shared modules holding JS rows.
JS_TEST_MODULES := test_jsmap test_surface_javascript test_surface_express test_regress_javascript test_jsdeps test_lang_javascript test_generate_javascript test_feasibility_javascript test_overlay_javascript test_crosscheck_javascript test_crosscheck_express
JS_SHARED_TESTS := test_recall test_floor test_feed test_corpus test_validate test_common

js-test: SHELL := bash
js-test: $(PY)
	@set -euo pipefail; \
	for m in $(JS_TEST_MODULES); do test -f tests/tools/$$m.py || { echo "error: tests/tools/$$m.py missing (JS_TEST_MODULES)" >&2; exit 1; }; done; \
	JS_REQUIRED=1 $(PY) -m unittest -v $(addprefix tests.tools.,$(JS_TEST_MODULES)); \
	JS_REQUIRED=1 $(PY) -m unittest -v $(addprefix tests.tools.,$(JS_SHARED_TESTS))

# The JS/TS corpora's dependencies (js-map C22, C26, C49): one reviewed lock per
# corpus under JS_LOCKS, made once per pin by tools/oracle/javascript/deps/make-lock.py,
# and one tree per corpus, JS_DEPS/<corpus>/node_modules/<name>/, installed by
# tools/jsdeps.py alone: each tarball fetched over https from the npm registry,
# its sha512 checked against the lock, extracted with no link, no exec bit and no
# .bin, its package.json bound to its lock line. No package manager and no
# package code runs. fetch replaces the tree only when every line succeeded, and
# keeps a tree that already verifies; verify then checks every file against the
# tree's .manifest, so a stray or changed file fails here, not in regress.
JS_DEPS  := .js-deps
JS_LOCKS := tools/oracle/javascript/deps

js-deps: $(PY)
	@for c in $(JS_CORPORA); do \
	  $(PY) tools/jsdeps.py check-lock $(JS_LOCKS)/$$c.lock || exit 1; \
	  $(PY) tools/jsdeps.py fetch $(JS_LOCKS)/$$c.lock $(JS_DEPS)/$$c || exit 1; \
	  $(PY) tools/jsdeps.py verify $(JS_LOCKS)/$$c.lock $(JS_DEPS)/$$c || exit 1; \
	  echo "$$c: $$(wc -l < $(JS_LOCKS)/$$c.lock | tr -d ' ') packages in $(JS_DEPS)/$$c"; \
	done

# The JS/TS API surface of Node 22, 24 and 26 (js-map C11): jsmap.js surface once
# per line and jsmap.js runtime, merged by build/surface_javascript.py, which runs
# node by absolute path with an allowlisted environment (C55) and refuses a node
# other than v26.7.0 (C21). --keep refuses a lost id once the surface exists; the
# file is replaced only on success. Kind transitions and the runtime exports no
# typings declare go to stderr.
JS_SURFACE := coverage/javascript-api-surface.txt

surface-javascript: $(PY)
	$(PY) build/surface_javascript.py --tool $(JS_TOOL) --node $(NODE_BIN)/node --out $(JS_SURFACE) $$( [ -f $(JS_SURFACE) ] && echo --keep $(JS_SURFACE) )
	@grep -vc '^#' $(JS_SURFACE)

# The Express 4.x + 5.x surface (express-map C3, C28, C46, C53): jsmap.js surface
# --express 4 and --express 5 over the tool package's pinned typings, with the Node
# surface as their base, merged with the committed 4.x supplement by
# build/surface_express.py. Its launcher refuses NODE_OPTIONS and the other variables
# js-map C27 names (C61 (d)), so the profile's NODE_OPTIONS is cleared here; the file
# is replaced only on success.
EX_SURFACE    := coverage/javascript-ext-express-api-surface.txt
EX_SUPPLEMENT := coverage/express-4x-supplement.txt

surface-express: $(PY)
	env -u NODE_OPTIONS $(PY) build/surface_express.py --tool $(JS_TOOL) --node $(NODE_BIN)/node --base $(JS_SURFACE) \
	  --supplement $(EX_SUPPLEMENT) --out $(EX_SURFACE)
	@grep -vc '^#' $(EX_SURFACE)

# PHP (php-map). The pinned php (C17): PHP_BIN is a literal Cellar path, so the witnesses
# can read it with sed; `:=`, so only a make command-line override (tests) replaces it.
# PHPStan 2.3.5's phar and its .asc live in PHP_TOOL, outside tools/ and gitignored (C56),
# pinned by tools/oracle/php/phar.lock (PHP_LOCK, overridable for tests, C94). Every PHP run
# goes through PHP_ORACLE, the launcher.
PHP_BIN := /opt/homebrew/Cellar/php/8.5.12_1/bin/php
PHP_TOOL    := .php-tool
PHP_DEPS    := .php-deps
PHP_LOCKS   := tools/oracle/php/deps
PHP_CORPORA := freshrss cacti
PHP_SCRATCH := $(SCRATCH)/php-map/regress
PHP_LOCK    ?= tools/oracle/php/phar.lock
PHP_ORACLE  ?= $(PY) -I tools/oracle/php/launch.py
# The oracle's scan directories, relative to the corpus root (C114): FreshRSS's four bundled
# libraries, which corpus.yaml excludes from its files, as probe-3 §7 ran. A corpus with a lock
# under PHP_LOCKS also gets its deps tree, PHP_DEPS/<corpus>/pkgs, which phpdeps.py verifies
# (Cacti; regress-php's scan_dirs).
PHP_SCAN_DIRS_freshrss := lib/marienfressinaud lib/phpgt lib/phpmailer lib/simplepie

# Fetch or verify (C35, C40, C70, C77): a missing phar or .asc is fetched over https from
# phar.lock's URL with no credentials, no ~/.curlrc and exactly one redirect, to
# redirect-host, into a temporary file that must match its sha256 pin before it is renamed;
# a present one must match its pin, or the target fails (remove it to fetch it again). The
# signature was verified once, at pin time; this checks the two sha256 pins, then
# `launch.py check` the php binary's sha256, version and `php -n -m` list.
php-tool: SHELL := bash
php-tool: $(PY)
	@set -euo pipefail; \
	pin() { local v; v=$$(sed -n "s/^$$1 //p" "$(PHP_LOCK)"); test -n "$$v" || { echo "error: $(PHP_LOCK) has no $$1" >&2; return 1; }; printf '%s' "$$v"; }; \
	mkdir -p "$(PHP_TOOL)"; \
	for f in phar asc; do \
	  name=phpstan.phar; [ $$f = phar ] || name=phpstan.phar.asc; \
	  dst="$(PHP_TOOL)/$$name"; want=$$(pin $$f-sha256); \
	  if [ ! -e "$$dst" ]; then \
	    url=$$(pin $$f-url); host=$$(pin redirect-host); tmp=$$(mktemp "$(PHP_TOOL)/.$$name.XXXXXX"); trap 'rm -f "$$tmp"' EXIT; \
	    eff=$$(env -i PATH=/usr/bin:/bin /usr/bin/curl -q --proto =https --proto-redir =https --max-redirs 1 --netrc-file /dev/null \
	      --max-time 600 -fsSL -o "$$tmp" -w '%{url_effective} %{num_redirects}' "$$url") || { echo "error: $$name: fetch failed" >&2; exit 1; }; \
	    case "$$eff" in "https://$$host/"*" 1") ;; *) echo "error: $$name: not fetched through one redirect to $$host" >&2; exit 1 ;; esac; \
	    got=$$(shasum -a 256 "$$tmp" | cut -d' ' -f1); \
	    [ "$$got" = "$$want" ] || { echo "error: fetched $$name sha256 $$got is not phar.lock's" >&2; exit 1; }; \
	    chmod 0644 "$$tmp"; mv "$$tmp" "$$dst"; trap - EXIT; \
	  fi; \
	  got=$$(shasum -a 256 "$$dst" | cut -d' ' -f1); \
	  [ "$$got" = "$$want" ] || { echo "error: $$dst: $$name sha256 $$got is not phar.lock's (remove it to fetch it again)" >&2; exit 1; }; \
	done; \
	$(PHP_ORACLE) check --php "$(PHP_BIN)" --phar "$(abspath $(PHP_TOOL))/phpstan.phar" --lock "$(abspath $(PHP_LOCK))"; \
	echo "$(PHP_TOOL)/phpstan.phar and .asc match phar.lock; $(PHP_BIN) checked"

# The PHP surface (php-map 03 `build/surface_php.py`): the stub reader runs through the
# launcher, which checks php and the phar first; a committed surface is passed as --keep,
# so a build that drops one of its ids is refused (C21, C22).
PHP_SURFACE := coverage/php-api-surface.txt
surface-php: SHELL := bash
surface-php: $(PY)
	@set -euo pipefail; keep=; [ ! -f $(PHP_SURFACE) ] || keep="--keep $(PHP_SURFACE)"; \
	$(PY) build/surface_php.py --php "$(PHP_BIN)" --phar "$(abspath $(PHP_TOOL))/phpstan.phar" --oracle tools/oracle/php \
	  --out $(PHP_SURFACE) $$keep; \
	grep -vc '^#' $(PHP_SURFACE)

# The PHP tests (php-map C100, C117): its own modules, then the shared ones it changes.
PHP_TEST_MODULES := test_surface_php test_generate_php test_lang_php test_oracle_php test_overlay_php \
                    test_phpdeps test_regress_php test_crosscheck_php
PHP_SHARED_TESTS := test_common test_generate_javascript test_regress_javascript test_validate test_corpus \
                    test_recall test_feed test_floor
php-test: SHELL := bash
php-test: $(PY)
	@set -euo pipefail; \
	for m in $(PHP_TEST_MODULES) $(PHP_SHARED_TESTS); do test -f tests/tools/$$m.py || { echo "error: tests/tools/$$m.py missing (PHP_TEST_MODULES, PHP_SHARED_TESTS)" >&2; exit 1; }; done; \
	PHP_REQUIRED=1 $(PY) -m unittest -v $(addprefix tests.tools.,$(PHP_TEST_MODULES)); \
	PHP_REQUIRED=1 $(PY) -m unittest -v $(addprefix tests.tools.,$(PHP_SHARED_TESTS))

# The measured rows (C113): P46b and P69 (slice 3), P54 (slice 5) skip with `PHP_MEASURE unset`
# under php-test and check. `make php-measure ROWS="P46b P69"` runs only the named rows, with
# PHP_MEASURE=1 PHP_REQUIRED=1; no ROWS, or a named row that does not print `... ok`, fails.
php-measure: SHELL := bash
php-measure: $(PY)
	@set -euo pipefail; \
	rows="$(strip $(ROWS))"; [ -n "$$rows" ] || { echo "error: php-measure needs ROWS, e.g. ROWS=\"P46b P69\"" >&2; exit 2; }; \
	k=(); for r in $$rows; do [[ "$$r" =~ ^P[0-9]+[a-z]?$$ ]] || { echo "error: php-measure: $$r is not a row name" >&2; exit 2; }; k+=(-k "test_PHP_$${r}_"); done; \
	log=$$(mktemp); trap 'rm -f "$$log"' EXIT; \
	PHP_MEASURE=1 PHP_REQUIRED=1 $(PY) -m unittest -v "$${k[@]}" $(addprefix tests.tools.,$(PHP_TEST_MODULES) $(PHP_SHARED_TESTS)) 2>&1 | tee "$$log"; \
	for r in $$rows; do grep -qE "^test_PHP_$${r}_.* \.\.\. ok$$" "$$log" || { echo "error: php-measure: row $$r did not print ... ok" >&2; exit 1; }; done

# C# (csharp-map). The pinned SDK 11.0.101 from the dotnet-sdk cask (C47, C96): DOTNET_BIN is a
# literal path, so the witnesses and tests read it with sed (C74); `:=`, so only a make
# command-line override (tests) replaces it, and CSHARP_ORACLE likewise (C86). Every dotnet
# process goes through the launcher, which checks the SDK against tools/oracle/csharp/sdk.lock
# and runs it with no network (C38, C41). Our tool is built into CSHARP_TOOL; the 16 reference
# packs, pinned by tools/oracle/csharp/packs.lock, are fetched into CSHARP_PACKS (C39, C82).
DOTNET_BIN := /usr/local/share/dotnet/dotnet
CSHARP_TOOL    := .csharp-tool
CSHARP_PACKS   := .csharp-packs
CSHARP_DEPS    := .csharp-deps
CSHARP_LOCKS   := tools/oracle/csharp/deps
CSHARP_CORPORA := btcpay jackett
CSHARP_SCRATCH := $(SCRATCH)/csharp-map/regress
CSHARP_ORACLE  := $(PY) -I tools/oracle/csharp/launch.py

# Our tool (C64, C79): `check` compares the SDK with sdk.lock, then `build` builds
# tools/oracle/csharp/CsMap/'s committed files in a fresh run directory inside the no-network
# profile and writes CsMap.dll, its two json files and the stamp into CSHARP_TOOL.
csharp-tool: SHELL := bash
csharp-tool: $(PY)
	@set -euo pipefail; \
	$(CSHARP_ORACLE) check --dotnet "$(DOTNET_BIN)"; \
	$(CSHARP_ORACLE) build --dotnet "$(DOTNET_BIN)" --tool "$(abspath $(CSHARP_TOOL))"

# The reference packs (C39, C82, C105): fetched from api.nuget.org when CSHARP_PACKS is absent,
# each .nupkg against its lock line's sha512 and each extraction against its manifest sha256,
# then verified in full; a present tree is only verified (remove it to fetch it again).
csharp-packs: $(PY)
	@[ -e "$(CSHARP_PACKS)" ] || $(PY) -I tools/csdeps.py packs fetch tools/oracle/csharp/packs.lock $(CSHARP_PACKS)
	$(PY) -I tools/csdeps.py packs verify tools/oracle/csharp/packs.lock $(CSHARP_PACKS)

# The C# corpora's dependencies (csharp-map C39, C66, C84 (2), C94 (4), C116 (8)): each reviewed
# lock under CSHARP_LOCKS, made by tools/oracle/csharp/deps/make-lock.py at pin time, is checked
# against the projects TSV it was made from (no SDK), fetched into CSHARP_DEPS/<corpus> under
# CSHARP_DEPS_SECONDS (a tree that already verifies is kept), then verified in full; csdeps.py
# prints `<corpus>: <n> packages verified`. Every corpus of CSHARP_CORPORA must have its lock:
# a missing one is an error naming the corpus, before any fetch, as is an empty CSHARP_CORPORA.
CSHARP_DEPS_SECONDS := 3600
csharp-deps: $(PY)
	@set -e; [ -n "$(strip $(CSHARP_CORPORA))" ] || { echo "error: CSHARP_CORPORA is empty" >&2; exit 1; }; \
	for c in $(CSHARP_CORPORA); do \
	  [ -f $(CSHARP_LOCKS)/$$c.lock ] || { echo "error: corpus $$c has no lock $(CSHARP_LOCKS)/$$c.lock (CSHARP_CORPORA)" >&2; exit 1; }; \
	done; \
	for c in $(CSHARP_CORPORA); do \
	  l=$(CSHARP_LOCKS)/$$c.lock; \
	  $(PY) -I tools/csdeps.py check-lock "$$l" $(CSHARP_LOCKS)/$$c.projects || exit 1; \
	  $(LIMIT) --seconds $(CSHARP_DEPS_SECONDS) -- $(PY) -I tools/csdeps.py fetch "$$l" $(CSHARP_DEPS)/$$c || exit 1; \
	  $(PY) -I tools/csdeps.py verify "$$l" $(CSHARP_DEPS)/$$c || exit 1; \
	done

# The C# surface (csharp-map 03 `build/surface_csharp.py`): our tool reads each release's two
# packs through the launcher; a committed surface is passed as --keep, so a build that drops one
# of its ids is refused (C60).
CSHARP_SURFACE := coverage/csharp-api-surface.txt
surface-csharp: SHELL := bash
surface-csharp: csharp-packs
	@set -euo pipefail; keep=; [ ! -f $(CSHARP_SURFACE) ] || keep="--keep $(CSHARP_SURFACE)"; \
	$(PY) build/surface_csharp.py --packs "$(abspath $(CSHARP_PACKS))" --lock "$(abspath tools/oracle/csharp/packs.lock)" \
	  --oracle tools/oracle/csharp --out $(CSHARP_SURFACE) --dotnet "$(DOTNET_BIN)" --tool "$(abspath $(CSHARP_TOOL))" $$keep; \
	grep -vc '^#' $(CSHARP_SURFACE)

# The C# tests (csharp-map C109): its own modules, then the shared ones it changes, each with the
# SDK, our tool and the packs required (CSHARP_REQUIRED=1); CSHARP_NETWORK=1 runs the rows that
# reach api.nuget.org.
CSHARP_TEST_MODULES := test_surface_csharp test_generate_csharp test_lang_csharp test_csdeps test_oracle_csharp test_overlay_csharp test_regress_csharp
CSHARP_SHARED_TESTS := test_common test_validate test_corpus test_recall test_feed test_floor test_regress_javascript test_regress_php
csharp-test: SHELL := bash
csharp-test: $(PY)
	@set -euo pipefail; \
	for m in $(CSHARP_TEST_MODULES) $(CSHARP_SHARED_TESTS); do test -f tests/tools/$$m.py || { echo "error: tests/tools/$$m.py missing (CSHARP_TEST_MODULES, CSHARP_SHARED_TESTS)" >&2; exit 1; }; done; \
	CSHARP_REQUIRED=1 CSHARP_NETWORK="$(CSHARP_NETWORK)" $(PY) -m unittest -v $(addprefix tests.tools.,$(CSHARP_TEST_MODULES)); \
	CSHARP_REQUIRED=1 CSHARP_NETWORK="$(CSHARP_NETWORK)" $(PY) -m unittest -v $(addprefix tests.tools.,$(CSHARP_SHARED_TESTS))

# Third-party surfaces pinned in coverage/go-ext.yaml (network: go get).
surface-ext: $(PY)
	@$(PY) -c 'import yaml; [print(s["name"], s["module"], *s["packages"]) for s in yaml.safe_load(open("coverage/go-ext.yaml"))["surfaces"]]' | \
	while read name mod pkgs; do \
	  echo "== $$name ($$mod)"; \
	  (cd build/surface_gomod && go run . $$mod $$pkgs) > coverage/go-ext-$$name-api-surface.txt || exit 1; \
	  grep -vc '^#' coverage/go-ext-$$name-api-surface.txt; \
	done

# Corpus regression. `make regress` = regress-go, regress-python, regress-java,
# regress-javascript, regress-php, then regress-csharp; they share scan-results/, so never run them with `make -j`. Each
# recipe runs as ONE bash command under `set -euo pipefail` (GNU Make 3.81 ignores
# .SHELLFLAGS). A failed step prints `error: <corpus>: <step> failed` and exits
# non-zero at once: a failed oracle, scan, feed or recall step stops the corpus
# before its TOTAL; a floor or compose failure comes after it (as do TOTALs of
# earlier corpora, C57), but the exit status is non-zero. Other targets keep /bin/sh.
#
# Go, per corpus: the go/types oracle (ground truth + overlay facts), the
# per-project overlay (build/overlay.py, D21), one scan with the map's rules AND
# the overlay, then recall two ways — the map alone, and with the overlay — plus
# the //nolint:gosec floor where the corpus has any.
GO_CORPORA := caddy filebrowser gotify memos shiori
# every rules directory but the JS ones, which today's `rules` scan would reach
# (js-map C43, C91; express-map C50); the same directory set as before rules/javascript existed.
# `=`, so JS_RULES, set with the JS recipe below, is read where GO_RULES is used.
# Nor the PHP ones (php-map C111): rules/php and any rules/php-ext-*, nor the C# ones (csharp-map C74)
GO_RULES = $(filter-out $(JS_RULES) rules/php% rules/csharp%,$(wildcard rules/*))
# module prefixes the oracle resolves besides the stdlib (the go-ext-* maps)
ORACLE_EXT := github.com/gorilla/,github.com/golang-jwt/,github.com/go-chi/,github.com/gin-gonic/,github.com/labstack/,google.golang.org/grpc,gorm.io/,github.com/jmoiron/,github.com/julienschmidt/

# Python, per corpus (C57 variables; tests/tools/test_regress.py overrides them):
# verify the pin, list the in-scope files, run the mypy oracle for three
# platforms and merge (refused paths appended after the dedupe, C38), scan
# exactly those files, then recall and the `# nosec` floor. Every untrusted step
# runs under tools/limit.py (C31). `pip freeze --all` of .venv-oracle is taken
# before the loop and again on EXIT, whether the loop succeeded or failed; a
# difference fails the run: nothing in it may install (C49, TM2).
CORPUS_YAML := corpus.yaml
CORPUS_DIR  := corpus
PY_CORPORA  := pip borg
ORACLE_PIP  ?= .venv-oracle/bin/pip
FREEZE      := $(SCRATCH)/freeze
FILES_SECONDS  ?= 120
ORACLE_SECONDS ?= 1800
SCAN_SECONDS   ?= 1800
# express-map C91: a corpus's own scan limit, SCAN_SECONDS_<corpus> (`-` as `_`), read by
# regress-javascript, feasibility-express and regress-php through their scan_limit(); the
# Go, Python and Java scans take SCAN_SECONDS. growthbook's scan took 1,924.91 s at load
# averages about 20-30
SCAN_SECONDS_growthbook ?= 3600
# php-map C137: Cacti's synthetic scan (every surface row mapped, slice 6) took 1,505.3 s (run 6)
# and was killed at 1,800 s (run 5) with one rule set under other users' load; run 4, whose engine
# dropped 3 of those rules it could not parse, took 872.0 s
SCAN_SECONDS_cacti ?= 3600
LIMIT_MEM_MB   ?= 8192
LIMIT  = $(PY) tools/limit.py --mem-mb $(LIMIT_MEM_MB)
CORPUS = $(PY) tools/corpus.py --config "$(CORPUS_YAML)" --corpus-dir "$(CORPUS_DIR)"

regress: regress-go regress-python regress-java regress-javascript regress-php regress-csharp

regress-go: SHELL := bash
regress-go: $(PY)
	@set -euo pipefail; \
	for c in $(GO_CORPORA); do test -d "$(CORPUS_DIR)/$$c" || { echo "error: $(CORPUS_DIR)/$$c missing — run tools/fetch-corpus.sh" >&2; exit 1; }; done; \
	echo "go build -C tools/oracle/go -o $(abspath $(SCRATCH))/oracle ."; \
	go build -C tools/oracle/go -o $(abspath $(SCRATCH))/oracle . || { echo "error: go oracle build failed" >&2; exit 1; }; \
	for c in $(GO_CORPORA); do \
	  echo "== $$c"; \
	  (cd "$(CORPUS_DIR)/$$c" && go mod download && ORACLE_EXT="$(ORACLE_EXT)" $(abspath $(SCRATCH))/oracle ./... > $(abspath $(SCRATCH))/$$c.oracle.tsv) || { echo "error: $$c: oracle failed" >&2; exit 1; }; \
	  $(PY) build/overlay.py --root "$(CORPUS_DIR)/$$c" $(SCRATCH)/$$c.oracle.tsv $(GO_MAPS) > $(SCRATCH)/$$c.overlay.yaml || { echo "error: $$c: overlay failed" >&2; exit 1; }; \
	  s=$$(tools/scan.sh "$(CORPUS_DIR)/$$c" $(GO_RULES) $(SCRATCH)/$$c.overlay.yaml) || { echo "error: $$c: scan failed" >&2; exit 1; }; \
	  tail -1 <<< "$$s"; \
	  $(PY) tools/feed.py $(SCRATCH)/$$c.json --root "$(CORPUS_DIR)/$$c" > $(SCRATCH)/$$c.poi.jsonl 2>/dev/null || { echo "error: $$c: feed failed" >&2; exit 1; }; \
	  for m in $(GO_MAPS); do \
	    a=$$($(PY) tools/recall.py $$m $(SCRATCH)/$$c.oracle.tsv $(SCRATCH)/$$c.poi.jsonl --scan $(SCRATCH)/$$c.json --map-only) && a=$$(grep ^TOTAL <<< "$$a") || { echo "error: $$c: recall failed" >&2; exit 1; }; \
	    b=$$($(PY) tools/recall.py $$m $(SCRATCH)/$$c.oracle.tsv $(SCRATCH)/$$c.poi.jsonl --scan $(SCRATCH)/$$c.json) && b=$$(grep ^TOTAL <<< "$$b") || { echo "error: $$c: recall failed" >&2; exit 1; }; \
	    case "$$a" in *"sites 0,"*) ;; *) echo "  $$(basename $$m .yaml)"; echo "    map      $$a"; echo "    +overlay $$b";; esac; done; \
	  if grep -rqs --include='*.go' 'nolint:.*gosec' "$(CORPUS_DIR)/$$c"; then $(PY) tools/floor.py "$(CORPUS_DIR)/$$c" $(SCRATCH)/$$c.poi.jsonl || { echo "error: $$c: floor failed" >&2; exit 1; }; fi; \
	  $(PY) tools/compose.py $(SCRATCH)/$$c.poi.jsonl source-sink > /dev/null || { echo "error: $$c: compose failed" >&2; exit 1; }; \
	  $(PY) tools/compose.py $(SCRATCH)/$$c.poi.jsonl source-sink-calls --calls $(SCRATCH)/$$c.oracle.tsv > /dev/null || { echo "error: $$c: compose failed" >&2; exit 1; }; \
	done

regress-python: SHELL := bash
regress-python: $(PY)
	@set -euo pipefail; \
	mkdir -p $(SCRATCH); \
	$(ORACLE_PIP) freeze --all > $(FREEZE).before || { echo "error: $(ORACLE_PIP) freeze failed" >&2; exit 1; }; \
	trap 'rc=$$?; set +e; \
	  if ! $(ORACLE_PIP) freeze --all > $(FREEZE).after; then echo "error: $(ORACLE_PIP) freeze failed" >&2; rc=$$(( rc ? rc : 1 )); \
	  elif ! cmp -s $(FREEZE).before $(FREEZE).after; then echo "error: .venv-oracle changed during regress" >&2; rc=$$(( rc ? rc : 1 )); fi; \
	  exit $$rc' EXIT; \
	for c in $(PY_CORPORA); do \
	  echo "== $$c"; \
	  $(CORPUS) verify $$c || { echo "error: $$c: verify failed" >&2; exit 1; }; \
	  $(LIMIT) --seconds $(FILES_SECONDS) -- $(CORPUS) files $$c --refused $(SCRATCH)/$$c.refused.tsv > $(SCRATCH)/$$c.files || { echo "error: $$c: files failed" >&2; exit 1; }; \
	  rm -f $(SCRATCH)/$$c.oracle.tsv $(SCRATCH)/$$c.oracle.linux.tsv $(SCRATCH)/$$c.oracle.darwin.tsv $(SCRATCH)/$$c.oracle.win32.tsv; \
	  for p in linux darwin win32; do \
	    $(LIMIT) --seconds $(ORACLE_SECONDS) -- $(ORACLE_PY) tools/oracle/python/oracle.py --root "$(CORPUS_DIR)/$$c" --files $(SCRATCH)/$$c.files --platform $$p > $(SCRATCH)/$$c.oracle.$$p.tsv || { echo "error: $$c: oracle failed" >&2; exit 1; }; \
	  done; \
	  LC_ALL=C sort -u $(SCRATCH)/$$c.oracle.linux.tsv $(SCRATCH)/$$c.oracle.darwin.tsv $(SCRATCH)/$$c.oracle.win32.tsv > $(SCRATCH)/$$c.oracle.tsv || { echo "error: $$c: merge failed" >&2; exit 1; }; \
	  cat $(SCRATCH)/$$c.refused.tsv >> $(SCRATCH)/$$c.oracle.tsv || { echo "error: $$c: merge failed" >&2; exit 1; }; \
	  s=$$(SCAN_FILES=$(SCRATCH)/$$c.files $(LIMIT) --seconds $(SCAN_SECONDS) -- tools/scan.sh "$(CORPUS_DIR)/$$c" rules/python) || { rm -f $(SCRATCH)/$$c.json; echo "error: $$c: scan failed" >&2; exit 1; }; \
	  tail -1 <<< "$$s"; \
	  $(PY) tools/feed.py $(SCRATCH)/$$c.json --root "$(CORPUS_DIR)/$$c" > $(SCRATCH)/$$c.poi.jsonl || { echo "error: $$c: feed failed" >&2; exit 1; }; \
	  for m in $(PY_MAPS); do \
	    a=$$($(PY) tools/recall.py $$m $(SCRATCH)/$$c.oracle.tsv $(SCRATCH)/$$c.poi.jsonl --scan $(SCRATCH)/$$c.json) && a=$$(grep ^TOTAL <<< "$$a") || { echo "error: $$c: recall failed" >&2; exit 1; }; \
	    echo "  $$(basename $$m .yaml)"; echo "    map      $$a"; done; \
	  $(PY) tools/floor.py "$(CORPUS_DIR)/$$c" $(SCRATCH)/$$c.poi.jsonl --marker '#\s*nosec' --ext .py --comment '#' --same-line --label nosec-reviewed --files $(SCRATCH)/$$c.files --allow-empty || { echo "error: $$c: floor failed" >&2; exit 1; }; \
	  $(PY) tools/compose.py $(SCRATCH)/$$c.poi.jsonl source-sink > /dev/null || { echo "error: $$c: compose failed" >&2; exit 1; }; \
	done

clean:
	rm -rf .venv .venv-oracle $(SCRATCH)

# Java, per corpus (java-map 03 "Makefile"): verify the pin, list the in-scope
# files, build the classpath from the reviewed lock only (javadeps verify, C19),
# run the oracle (JavaMap.java) with the C41 environment allowlist (`env -i`) and
# the C21 limits, scan exactly those files with rules/java, then recall (map
# alone; the full table, so each entry's row is visible), the error-file check
# (C21: the pinned corpora compile, so a javac error file fails the run), the
# @SuppressFBWarnings floor (C36) and `source-sink`, printed for reading. The
# oracle's stdout and side files are temp files renamed only on success; on
# failure none is left (C48). JAVA_DEPS is digested before the loop and again on
# EXIT, whether the loop succeeded or failed; a difference fails the run (C19).
JAVA_CORPORA := remoting stapler
JAVA_KEYS    := tools/oracle/java/fsb-security-keys.txt
JAVA_EXPORTS := jdk.compiler/com.sun.tools.javac.code=ALL-UNNAMED

regress-java: SHELL := bash
regress-java: $(PY)
	@set -euo pipefail; \
	test -n "$(strip $(JAVA_MAPS))" || { echo "error: no Java map (JAVA_MAPS is empty)" >&2; exit 1; }; \
	test -n "$(strip $(JAVA_CORPORA))" || { echo "error: no Java corpus (JAVA_CORPORA is empty)" >&2; exit 1; }; \
	mkdir -p $(SCRATCH); \
	before=$$($(PY) tools/javadeps.py digest $(JAVA_DEPS)) || { echo "error: javadeps digest of $(JAVA_DEPS) failed" >&2; exit 1; }; \
	trap 'rc=$$?; set +e; \
	  after=$$($(PY) tools/javadeps.py digest $(JAVA_DEPS)); \
	  if [ $$? -ne 0 ] || [ "$$after" != "$$before" ]; then echo "error: $(JAVA_DEPS) changed during regress-java" >&2; rc=$$(( rc ? rc : 1 )); fi; \
	  exit $$rc' EXIT; \
	for c in $(JAVA_CORPORA); do \
	  echo "== $$c"; \
	  o=$(SCRATCH)/$$c.oracle.tsv; \
	  $(CORPUS) verify $$c || { echo "error: $$c: verify failed" >&2; exit 1; }; \
	  $(LIMIT) --seconds $(FILES_SECONDS) -- $(CORPUS) files $$c --refused $(SCRATCH)/$$c.refused.tsv > $(SCRATCH)/$$c.files || { echo "error: $$c: files failed" >&2; exit 1; }; \
	  cp=$$($(PY) tools/javadeps.py verify $(JAVA_LOCKS)/$$c.lock $(JAVA_DEPS)/$$c) || { echo "error: $$c: classpath failed" >&2; exit 1; }; \
	  rm -f $$o $$o.tmp $(SCRATCH)/$$c.spans $(SCRATCH)/$$c.shapes $(SCRATCH)/$$c.spans.tmp $(SCRATCH)/$$c.shapes.tmp; \
	  empty=$$(mktemp -d); \
	  if ! env -i PATH=/usr/bin:/bin HOME="$$HOME" TMPDIR="$${TMPDIR:-/tmp}" LANG=C.UTF-8 \
	      $(PY) tools/limit.py --seconds $(ORACLE_SECONDS) -- "$(JAVA_HOME)/bin/java" -Xmx4g -Xss8m -XX:+ExitOnOutOfMemoryError \
	      --class-path "$$empty" --add-exports $(JAVA_EXPORTS) tools/oracle/java/JavaMap.java oracle \
	      --root "$(CORPUS_DIR)/$$c" --files $(SCRATCH)/$$c.files --classpath "$$cp" --jars "$(JAVA_DEPS)/$$c" \
	      --surface $(JAVA_SURFACE) --spans $(SCRATCH)/$$c.spans --shapes $(SCRATCH)/$$c.shapes > $$o.tmp; then \
	    rmdir "$$empty"; rm -f $$o.tmp $(SCRATCH)/$$c.spans $(SCRATCH)/$$c.shapes $(SCRATCH)/$$c.spans.tmp $(SCRATCH)/$$c.shapes.tmp; \
	    echo "error: $$c: oracle failed" >&2; exit 1; fi; \
	  rmdir "$$empty"; \
	  cat $(SCRATCH)/$$c.refused.tsv >> $$o.tmp && mv $$o.tmp $$o || { rm -f $$o.tmp; echo "error: $$c: merge failed" >&2; exit 1; }; \
	  s=$$(SCAN_FILES=$(SCRATCH)/$$c.files $(LIMIT) --seconds $(SCAN_SECONDS) -- tools/scan.sh "$(CORPUS_DIR)/$$c" rules/java) || { rm -f $(SCRATCH)/$$c.json; echo "error: $$c: scan failed" >&2; exit 1; }; \
	  tail -1 <<< "$$s"; \
	  $(PY) tools/feed.py $(SCRATCH)/$$c.json --root "$(CORPUS_DIR)/$$c" > $(SCRATCH)/$$c.poi.jsonl || { echo "error: $$c: feed failed" >&2; exit 1; }; \
	  for m in $(JAVA_MAPS); do \
	    a=$$($(PY) tools/recall.py $$m $$o $(SCRATCH)/$$c.poi.jsonl --scan $(SCRATCH)/$$c.json --map-only) || { echo "error: $$c: recall failed" >&2; exit 1; }; \
	    echo "  $$(basename $$m .yaml)"; echo "$$a"; \
	    n=$$(grep ^TOTAL <<< "$$a" | sed -n 's/.* error-file=\([0-9]*\).*/\1/p'); \
	    [ "$${n:-0}" -eq 0 ] || { echo "error: $$c: error-file failed ($$n files javac could not compile)" >&2; exit 1; }; \
	  done; \
	  $(PY) tools/floor.py "$(CORPUS_DIR)/$$c" $(SCRATCH)/$$c.poi.jsonl --spans $(SCRATCH)/$$c.spans --keys $(JAVA_KEYS) --allow-empty || { echo "error: $$c: floor failed" >&2; exit 1; }; \
	  $(PY) tools/compose.py $(SCRATCH)/$$c.poi.jsonl source-sink || { echo "error: $$c: compose failed" >&2; exit 1; }; \
	done

# JavaScript/TypeScript, per corpus (js-map 03 "Makefile", C111 (5)): read the
# corpus's Express major (`corpus.py express`, checked against its reviewed lock:
# exit 0 passes `--express N` to the oracle, exit 1 none, any other exit stops the
# run; express-map C15, C54, C78 (1)), verify the pin, list the in-scope files, verify the deps tree against its reviewed lock
# (jsdeps.py), run the oracle and the anchor lister (jsmap.js, node by absolute
# path with an allowlisted environment, C55; temp files renamed only on exit 0,
# C29) and the per-project overlay of each JS map from that oracle run
# (build/overlay_javascript.py, D21), all fresh into one directory per corpus
# (TJS29); scan the files with rules/javascript and the overlays together; feed
# (which drops and counts an overlay point outside its fact's file, C111 (7)(c));
# then per map recall two ways, the map alone and with the overlay (the +overlay
# line decides C6 (2), C114), with the framework share (C42); an error-file or
# refused-read fails the run (C58, C64); the lint-suppression floor twice
# (C9, C46: an eslint-plugin-security directive or a rule-naming nosemgrep,
# noopengrep or njsscan-ignore); and `source-sink`, the map's records alone (the
# list, printed for reading) and with the overlay (a count, C111 (7)(e); its list
# is written as JSON, so each point keeps its origin, map or overlay). Every
# step runs under tools/limit.py. JS_DEPS is digested before the loop and again
# on EXIT; a difference fails the run (C26).
# One corpus list per JS map (express-map C26, C50, C58): the Node map's, and the
# Express map's, which is the corpus.yaml corpora with an `express:` field (E44).
# Each is overridable on the command line; a map whose list is empty is skipped
# with the line `<map> skipped (empty corpus list)`. JS_CORPORA, the corpora the
# loop and js-deps visit, is their union, the Node list's order first. A corpus
# is scanned with the rules, and scored by the recall, of the maps whose list
# holds it; the Express map's recall on EX_C9_CORPUS also scores the C9 rows
# (EX_C9, C57).
JS_CORPORA_javascript := pm2 verdaccio growthbook
JS_CORPORA_javascript-ext-express := verdaccio growthbook
JS_CORPORA := $(JS_CORPORA_javascript) $(filter-out $(JS_CORPORA_javascript),$(JS_CORPORA_javascript-ext-express))
JS_RULES   := rules/javascript rules/javascript-ext-express
EX_C9        := docs/plans/express-map/evidence/c9-rows.tsv
EX_C9_MAP    := javascript-ext-express
EX_C9_CORPUS := verdaccio
JS_PATHS   := tools/oracle/javascript/paths
JS_SCRATCH := $(SCRATCH)/js-map/regress
JS_FLOOR_EXT := --ext .js --ext .mjs --ext .cjs --ext .jsx --ext .ts --ext .mts --ext .cts --ext .tsx
JS_FLOOR_MARKER := \(eslint-disable\(-next\)\{0,1\}-line\|eslint-disable\)[[:space:]].*security/detect-\(buffer-noassert\|child-process\|eval-with-expression\|new-buffer\|non-literal-fs-filename\|non-literal-regexp\|non-literal-require\|pseudoRandomBytes\)\|\(nosemgrep\|noopengrep\|njsscan-ignore\):[[:space:]]*[A-Za-z0-9]

regress-javascript: SHELL := bash
regress-javascript: $(PY)
	@set -euo pipefail; \
	test -n "$(strip $(JS_MAPS))" || { echo "error: no JavaScript map (JS_MAPS is empty)" >&2; exit 1; }; \
	test -n "$(strip $(JS_CORPORA))" || { echo "error: no JavaScript corpus (JS_CORPORA is empty)" >&2; exit 1; }; \
	for c in $(JS_CORPORA); do test -d "$(CORPUS_DIR)/$$c" || { echo "error: $(CORPUS_DIR)/$$c missing — run tools/fetch-corpus.sh" >&2; exit 1; }; done; \
	mkdir -p $(JS_SCRATCH); \
	home=$$(mktemp -d); \
	before=$$($(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) tools/jsdeps.py digest $(JS_DEPS)) || { rm -rf "$$home"; echo "error: jsdeps digest of $(JS_DEPS) failed" >&2; exit 1; }; \
	trap 'rc=$$?; set +e; rm -rf "$$home"; \
	  after=$$($(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) tools/jsdeps.py digest $(JS_DEPS)); \
	  if [ $$? -ne 0 ] || [ "$$after" != "$$before" ]; then echo "error: $(JS_DEPS) changed during regress-javascript" >&2; rc=$$(( rc ? rc : 1 )); fi; \
	  exit $$rc' EXIT; \
	jsmap() { env -i PATH="$(NODE_BIN):/usr/bin:/bin" HOME="$$home" LANG=C.UTF-8 $(LIMIT) --seconds $(ORACLE_SECONDS) -- \
	  "$(NODE_BIN)/node" --max-old-space-size=4096 --stack-size=4000 $(JS_TOOL)/jsmap.js "$$@"; }; \
	$(foreach m,$(JS_MAPS),lst_$(subst -,_,$(notdir $(basename $(m))))="$(JS_CORPORA_$(notdir $(basename $(m))))"; ) \
	mine() { local v="lst_$${1//-/_}"; case " $${!v} " in *" $$2 "*) return 0;; esac; return 1; }; \
	$(foreach v,$(filter SCAN_SECONDS_%,$(.VARIABLES)),$(subst -,_,$(v))="$($(v))"; ) \
	scan_limit() { local v="SCAN_SECONDS_$${1//-/_}"; echo "$${!v:-$(SCAN_SECONDS)}"; }; \
	for m in $(JS_MAPS); do n=$$(basename $$m .yaml); v="lst_$${n//-/_}"; l=$${!v}; \
	  [ -n "$${l// /}" ] || echo "$$n skipped (empty corpus list)"; done; \
	for c in $(JS_CORPORA); do \
	  echo "== $$c"; \
	  d=$(JS_SCRATCH)/$$c; rm -rf "$$d"; mkdir -p "$$d"; \
	  rc=0; e=$$($(LIMIT) --seconds $(FILES_SECONDS) -- $(CORPUS) --locks $(JS_LOCKS) express $$c) || rc=$$?; \
	  case $$rc in 0) x="--surface $(EX_SURFACE) --express $$e";; 1) x="";; *) echo "error: $$c: express major failed" >&2; exit 1;; esac; \
	  $(LIMIT) --seconds $(FILES_SECONDS) -- $(CORPUS) verify $$c || { echo "error: $$c: verify failed" >&2; exit 1; }; \
	  $(LIMIT) --seconds $(FILES_SECONDS) -- $(CORPUS) files $$c --refused "$$d/refused.tsv" > "$$d/files" || { echo "error: $$c: files failed" >&2; exit 1; }; \
	  $(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) tools/jsdeps.py verify $(JS_LOCKS)/$$c.lock $(JS_DEPS)/$$c || { echo "error: $$c: deps failed" >&2; exit 1; }; \
	  p=""; if [ -f $(JS_PATHS)/$$c.json ]; then p="--paths $(JS_PATHS)/$$c.json"; fi; \
	  if ! jsmap oracle --tool $(JS_TOOL) --surface $(JS_SURFACE) $$x --root "$(CORPUS_DIR)/$$c" --files "$$d/files" \
	      --deps "$(JS_DEPS)/$$c" $$p > "$$d/oracle.tsv.tmp"; then \
	    rm -f "$$d/oracle.tsv.tmp"; echo "error: $$c: oracle failed" >&2; exit 1; fi; \
	  cat "$$d/refused.tsv" >> "$$d/oracle.tsv.tmp" && mv "$$d/oracle.tsv.tmp" "$$d/oracle.tsv" || { rm -f "$$d/oracle.tsv.tmp"; echo "error: $$c: merge failed" >&2; exit 1; }; \
	  if ! jsmap anchors --tool $(JS_TOOL) --root "$(CORPUS_DIR)/$$c" --files "$$d/files" > "$$d/anchors.tsv.tmp"; then \
	    rm -f "$$d/anchors.tsv.tmp"; echo "error: $$c: anchors failed" >&2; exit 1; fi; \
	  mv "$$d/anchors.tsv.tmp" "$$d/anchors.tsv"; \
	  rs=""; for m in $(JS_MAPS); do n=$$(basename $$m .yaml); mine "$$n" "$$c" || continue; rs="$$rs rules/$$n"; \
	    o="$$d/$$n.overlay.yaml"; sf=$$(sed -n 's/^surface: *//p' "$$m"); b=""; [ "$$sf" = "$(JS_SURFACE)" ] || b="--base $(JS_SURFACE)"; \
	    if ! $(LIMIT) --seconds $(ORACLE_SECONDS) -- $(PY) build/overlay_javascript.py --root "$(CORPUS_DIR)/$$c" \
	        --surface "$$sf" $$b --entries $$m "$$d/oracle.tsv" > "$$o.tmp"; then \
	      rm -f "$$o.tmp"; echo "error: $$c: overlay failed" >&2; exit 1; fi; \
	    mv "$$o.tmp" "$$o"; done; \
	  [ -n "$$rs" ] || { echo "error: $$c: in no JS map's corpus list" >&2; exit 1; }; \
	  t0=$$($(PY) -c 'import time; print(time.time())'); \
	  s=$$(SCAN_FILES="$$d/files" $(LIMIT) --seconds $$(scan_limit $$c) -- tools/scan.sh "$(CORPUS_DIR)/$$c" $$rs "$$d"/*.overlay.yaml) || { rm -f $(SCRATCH)/$$c.json; echo "error: $$c: scan failed" >&2; exit 1; }; \
	  tail -1 <<< "$$s"; \
	  echo "  scan s: $$($(PY) -c "import time; print(f'{time.time() - $$t0:.1f}')")"; \
	  mv $(SCRATCH)/$$c.json "$$d/scan.json"; \
	  $(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) tools/feed.py "$$d/scan.json" --root "$(CORPUS_DIR)/$$c" --anchors "$$d/anchors.tsv" > "$$d/poi.jsonl" 2> "$$d/feed.json" || { cat "$$d/feed.json" >&2; echo "error: $$c: feed failed" >&2; exit 1; }; \
	  st=$$(tail -1 "$$d/feed.json"); oos=$$(jq -e '.overlay_out_of_scope // 0' <<< "$$st"); af=$$(jq -e '.js_anchor_failure // 0' <<< "$$st"); \
	  echo "  overlay out-of-scope: $$oos"; echo "  anchor failures: $$af"; \
	  for m in $(JS_MAPS); do n=$$(basename $$m .yaml); mine "$$n" "$$c" || continue; o="$$d/$$n.overlay.yaml"; \
	    c9=""; if [ "$$n" = $(EX_C9_MAP) ] && [ "$$c" = $(EX_C9_CORPUS) ]; then c9="--c9 $(EX_C9)"; fi; \
	    a=$$($(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) tools/recall.py $$m "$$d/oracle.tsv" "$$d/poi.jsonl" --scan "$$d/scan.json" --overlay "$$o" --map-only $$c9) || { echo "error: $$c: recall failed" >&2; exit 1; }; \
	    b=$$($(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) tools/recall.py $$m "$$d/oracle.tsv" "$$d/poi.jsonl" --scan "$$d/scan.json" --overlay "$$o" $$c9) || { echo "error: $$c: recall failed" >&2; exit 1; }; \
	    printf '%s\n' "$$a" > "$$d/$$n.recall-map.txt"; printf '%s\n' "$$b" > "$$d/$$n.recall-overlay.txt"; \
	    ta=$$(grep '^TOTAL' <<< "$$a"); tb=$$(grep '^TOTAL' <<< "$$b"); fw=$$(grep '^framework ' <<< "$$a"); \
	    for k in error-file refused-read; do x=$$(sed -n "s/.* $$k=\([0-9]*\).*/\1/p" <<< "$$ta"); \
	      [ "$${x:-0}" -eq 0 ] || { echo "error: $$c: $$k failed ($$x files)" >&2; exit 1; }; done; \
	    echo "  $$n"; echo "    map      $$ta"; echo "    $$fw"; echo "    +overlay $$tb"; \
	    { grep -E '^(claimed map-alone|no-callback-row|shapes|c9 claimed-map) ' <<< "$$a" || true; \
	      grep '^c9 overlay ' <<< "$$b" || true; } | sed 's/^/    /'; \
	  done; \
	  for w in same-line next-line; do \
	    $(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) tools/floor.py "$(CORPUS_DIR)/$$c" "$$d/poi.jsonl" --marker '$(JS_FLOOR_MARKER)' \
	      $(JS_FLOOR_EXT) --comment '//' --$$w --label "security-directive $$w" --files "$$d/files" --allow-empty || { echo "error: $$c: floor failed" >&2; exit 1; }; done; \
	  $(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) tools/compose.py "$$d/poi.jsonl" source-sink --map-only > "$$d/source-sink-map.txt" 2> "$$d/source-sink-map.err" || { cat "$$d/source-sink-map.err" >&2; echo "error: $$c: compose failed" >&2; exit 1; }; \
	  $(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) tools/compose.py "$$d/poi.jsonl" source-sink --json > "$$d/source-sink-overlay.jsonl" 2> "$$d/source-sink-overlay.err" || { cat "$$d/source-sink-overlay.err" >&2; echo "error: $$c: compose failed" >&2; exit 1; }; \
	  nm=$$(sed -n 's/^\([0-9][0-9]*\) functions (source-sink; .*/\1/p' "$$d/source-sink-map.err"); \
	  no=$$(sed -n 's/^\([0-9][0-9]*\) functions (source-sink; .*/\1/p' "$$d/source-sink-overlay.err"); \
	  [ -n "$$nm" ] && [ -n "$$no" ] || { echo "error: $$c: compose printed no function count" >&2; exit 1; }; \
	  cat "$$d/source-sink-map.txt"; \
	  echo "  source-sink map $$nm"; \
	  echo "  source-sink +overlay $$no"; \
	  bm=$$($(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) tools/compose.py "$$d/poi.jsonl" source-sink --map-only --by-origin 2> "$$d/by-origin-map.err") || { cat "$$d/by-origin-map.err" >&2; echo "error: $$c: compose failed" >&2; exit 1; }; \
	  bo=$$($(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) tools/compose.py "$$d/poi.jsonl" source-sink --by-origin 2> "$$d/by-origin-overlay.err") || { cat "$$d/by-origin-overlay.err" >&2; echo "error: $$c: compose failed" >&2; exit 1; }; \
	  sed 's/^by-origin /  by-origin map /' <<< "$$bm"; sed 's/^by-origin /  by-origin +overlay /' <<< "$$bo"; \
	done

# The PHP corpora's dependencies (php-map C35, C60, C78): one reviewed lock per corpus that
# has one under PHP_LOCKS (Cacti), fetched by tools/phpdeps.py from GitHub's zipballs into
# PHP_DEPS/<corpus>/pkgs/<vendor>/<package>/, never a vendor/ directory; no Composer, plugin
# or package script runs. A corpus list with no lock at all fails: nothing was fetched.
# One corpus's whole fetch under tools/limit.py: phpdeps bounds each package to its DEADLINE
# (900 s, wall clock), but not name resolution (php-map C78 (1)). Cacti's 62 took 44.2 s.
PHP_DEPS_SECONDS ?= 3600

php-deps: $(PY)
	@set -e; n=0; \
	for c in $(PHP_CORPORA); do \
	  l=$(PHP_LOCKS)/$$c.lock; [ -f "$$l" ] || continue; n=$$((n + 1)); \
	  $(PY) -I tools/phpdeps.py check-lock "$$l" || exit 1; \
	  $(LIMIT) --seconds $(PHP_DEPS_SECONDS) -- $(PY) -I tools/phpdeps.py fetch "$$l" $(PHP_DEPS)/$$c || exit 1; \
	  $(PY) -I tools/phpdeps.py verify "$$l" $(PHP_DEPS)/$$c || exit 1; \
	  echo "$$c: $$(grep -c . "$$l") packages verified"; \
	done; \
	[ $$n -gt 0 ] || { echo "error: no lock under $(PHP_LOCKS) for $(PHP_CORPORA)" >&2; exit 1; }

# PHP, per corpus (php-map 03 "Makefile" and Call stack; C37, C51, C73, C87, C114, C118):
# verify the pin, list the in-scope files, verify the deps tree against its reviewed lock (a
# corpus with one), write the scan-dirs list (scan_dirs: the deps tree, then the corpus's
# PHP_SCAN_DIRS_<corpus>, absolute; C114), then the PHPStan oracle through PHP_ORACLE, the
# launcher (C94), jailed, under ORACLE_SECONDS. The corpus's .git, every path but objects/,
# is digested in Python before the oracle and compared right after it, before any later git
# command; then `corpus.py verify` runs. Either failing fails the corpus with `<c>: corpus
# changed during oracle` (C73 (3), C87). The oracle's TSV is renamed only on its exit 0, and
# the refused paths are appended. Then the per-project overlay (build/overlay_php.py, D21),
# ONE scan of the files with rules/php and the overlay, written to the corpus's directory
# (C51; never scan-results/<c>.overlay.yaml, E43), feed, and per map recall two ways, the map
# alone and with the overlay; an error-file or internal-error fails the corpus (C37). Then the
# phpcs floor (C58) and `source-sink`, the map's list printed for reading and the +overlay
# list written as JSON, with their counts and by-origin lines. `oracle s:` and `scan s:` are
# the two steps' seconds (C118). PHP_DEPS is digested before the loop and again on EXIT; a
# difference fails the run (C35).
PHP_RULES      = $(patsubst maps/%.yaml,rules/%,$(PHP_MAPS))
PHP_FLOOR_KEYS := tools/oracle/php/floor-keys.txt

regress-php: SHELL := bash
regress-php: $(PY)
	@set -euo pipefail; \
	test -n "$(strip $(PHP_MAPS))" || { echo "error: no PHP map (PHP_MAPS is empty)" >&2; exit 1; }; \
	test -n "$(strip $(PHP_CORPORA))" || { echo "error: no PHP corpus (PHP_CORPORA is empty)" >&2; exit 1; }; \
	for c in $(PHP_CORPORA); do test -d "$(CORPUS_DIR)/$$c" || { echo "error: $(CORPUS_DIR)/$$c missing — run tools/fetch-corpus.sh" >&2; exit 1; }; done; \
	mkdir -p $(PHP_SCRATCH) $(PHP_DEPS); \
	phpdeps() { $(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) -I tools/phpdeps.py "$$@"; }; \
	before=$$(phpdeps digest $(PHP_DEPS)) || { echo "error: phpdeps digest of $(PHP_DEPS) failed" >&2; exit 1; }; \
	trap 'rc=$$?; set +e; \
	  after=$$(phpdeps digest $(PHP_DEPS)); \
	  if [ $$? -ne 0 ] || [ "$$after" != "$$before" ]; then echo "error: $(PHP_DEPS) changed during regress-php" >&2; rc=$$(( rc ? rc : 1 )); fi; \
	  exit $$rc' EXIT; \
	$(foreach c,$(PHP_CORPORA),sd_$(subst -,_,$(c))="$(PHP_SCAN_DIRS_$(c))"; ) \
	scan_dirs() { local v="sd_$${1//-/_}" l; \
	  if [ -f "$(PHP_LOCKS)/$$1.lock" ]; then echo "$(abspath $(PHP_DEPS))/$$1/pkgs"; fi; \
	  for l in $${!v}; do echo "$(abspath $(CORPUS_DIR))/$$1/$$l"; done; }; \
	$(foreach v,$(filter SCAN_SECONDS_%,$(.VARIABLES)),$(subst -,_,$(v))="$($(v))"; ) \
	scan_limit() { local v="SCAN_SECONDS_$${1//-/_}"; echo "$${!v:-$(SCAN_SECONDS)}"; }; \
	now() { $(PY) -c 'import time; print(time.time())'; }; \
	since() { $(PY) -c "import time; print(f'{time.time() - $$1:.1f}')"; }; \
	for c in $(PHP_CORPORA); do \
	  echo "== $$c"; \
	  d=$(abspath $(PHP_SCRATCH))/$$c; r="$(abspath $(CORPUS_DIR))/$$c"; rm -rf "$$d"; mkdir -p "$$d"; \
	  $(LIMIT) --seconds $(FILES_SECONDS) -- $(CORPUS) verify $$c || { echo "error: $$c: verify failed" >&2; exit 1; }; \
	  $(LIMIT) --seconds $(FILES_SECONDS) -- $(CORPUS) files $$c --refused "$$d/refused.tsv" > "$$d/files" || { echo "error: $$c: files failed" >&2; exit 1; }; \
	  if [ -f "$(PHP_LOCKS)/$$c.lock" ]; then \
	    phpdeps verify "$(PHP_LOCKS)/$$c.lock" "$(PHP_DEPS)/$$c" || { echo "error: $$c: deps failed" >&2; exit 1; }; fi; \
	  scan_dirs $$c > "$$d/scan-dirs"; sd=""; [ ! -s "$$d/scan-dirs" ] || sd="--scan-dirs $$d/scan-dirs"; \
	  g0=$$(phpdeps digest "$$r/.git" --skip objects) || { echo "error: $$c: .git digest failed" >&2; exit 1; }; \
	  t0=$$(now); orc=0; \
	  $(LIMIT) --seconds $(ORACLE_SECONDS) -- $(PHP_ORACLE) oracle --php "$(PHP_BIN)" --phar "$(abspath $(PHP_TOOL))/phpstan.phar" \
	    --root "$$r" --files "$$d/files" $$sd --surface "$(abspath $(PHP_SURFACE))" --out "$$d/oracle.raw.tsv" \
	    --seconds $(ORACLE_SECONDS) || orc=$$?; \
	  g1=$$(phpdeps digest "$$r/.git" --skip objects) || g1=""; \
	  if [ -z "$$g1" ] || [ "$$g1" != "$$g0" ]; then rm -f "$$d/oracle.raw.tsv"; echo "error: $$c: corpus changed during oracle" >&2; exit 1; fi; \
	  [ $$orc -eq 0 ] || { rm -f "$$d/oracle.raw.tsv"; echo "error: $$c: oracle failed" >&2; exit 1; }; \
	  $(LIMIT) --seconds $(FILES_SECONDS) -- $(CORPUS) verify $$c || { rm -f "$$d/oracle.raw.tsv"; echo "error: $$c: corpus changed during oracle" >&2; exit 1; }; \
	  echo "  oracle s: $$(since $$t0)"; \
	  cat "$$d/oracle.raw.tsv" "$$d/refused.tsv" > "$$d/oracle.tsv.tmp" && mv "$$d/oracle.tsv.tmp" "$$d/oracle.tsv" && rm "$$d/oracle.raw.tsv" || { rm -f "$$d/oracle.tsv.tmp"; echo "error: $$c: merge failed" >&2; exit 1; }; \
	  for m in $(PHP_MAPS); do n=$$(basename $$m .yaml); o="$$d/$$n.overlay.yaml"; sf=$$(sed -n 's/^surface: *//p' "$$m"); \
	    if ! $(LIMIT) --seconds $(ORACLE_SECONDS) -- $(PY) build/overlay_php.py --root "$(CORPUS_DIR)/$$c" --surface "$$sf" \
	        --entries $$m "$$d/oracle.tsv" > "$$o.tmp"; then \
	      rm -f "$$o.tmp"; echo "error: $$c: overlay failed" >&2; exit 1; fi; \
	    mv "$$o.tmp" "$$o"; done; \
	  t0=$$(now); \
	  s=$$(SCAN_FILES="$$d/files" $(LIMIT) --seconds $$(scan_limit $$c) -- tools/scan.sh "$(CORPUS_DIR)/$$c" $(PHP_RULES) "$$d"/*.overlay.yaml) || { rm -f $(SCRATCH)/$$c.json; echo "error: $$c: scan failed" >&2; exit 1; }; \
	  tail -1 <<< "$$s"; \
	  echo "  scan s: $$(since $$t0)"; \
	  mv $(SCRATCH)/$$c.json "$$d/scan.json"; \
	  $(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) tools/feed.py "$$d/scan.json" --root "$(CORPUS_DIR)/$$c" > "$$d/poi.jsonl" 2> "$$d/feed.json" || { cat "$$d/feed.json" >&2; echo "error: $$c: feed failed" >&2; exit 1; }; \
	  st=$$(tail -1 "$$d/feed.json"); \
	  echo "  engine errors: $$(jq '.engine_errors // 0' <<< "$$st")"; echo "  partial parse: $$(jq '.partial_parse // 0' <<< "$$st")"; \
	  for m in $(PHP_MAPS); do n=$$(basename $$m .yaml); o="$$d/$$n.overlay.yaml"; \
	    a=$$($(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) tools/recall.py $$m "$$d/oracle.tsv" "$$d/poi.jsonl" --scan "$$d/scan.json" --overlay "$$o" --map-only) || { echo "error: $$c: recall failed" >&2; exit 1; }; \
	    b=$$($(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) tools/recall.py $$m "$$d/oracle.tsv" "$$d/poi.jsonl" --scan "$$d/scan.json" --overlay "$$o") || { echo "error: $$c: recall failed" >&2; exit 1; }; \
	    printf '%s\n' "$$a" > "$$d/$$n.recall-map.txt"; printf '%s\n' "$$b" > "$$d/$$n.recall-overlay.txt"; \
	    ta=$$(grep '^TOTAL' <<< "$$a"); tb=$$(grep '^TOTAL' <<< "$$b"); \
	    for k in error-file internal-error; do x=$$(sed -n "s/.* $$k=\([0-9]*\).*/\1/p" <<< "$$ta"); \
	      [ "$${x:-0}" -eq 0 ] || { echo "error: $$c: $$k failed ($$x files)" >&2; exit 1; }; done; \
	    echo "  $$n"; echo "    map      $$ta"; echo "    +overlay $$tb"; \
	  done; \
	  $(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) tools/floor.py "$(CORPUS_DIR)/$$c" "$$d/poi.jsonl" --phpcs $(PHP_FLOOR_KEYS) --files "$$d/files" --allow-empty || { echo "error: $$c: floor failed" >&2; exit 1; }; \
	  $(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) tools/compose.py "$$d/poi.jsonl" source-sink --map-only > "$$d/source-sink-map.txt" 2> "$$d/source-sink-map.err" || { cat "$$d/source-sink-map.err" >&2; echo "error: $$c: compose failed" >&2; exit 1; }; \
	  $(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) tools/compose.py "$$d/poi.jsonl" source-sink --json > "$$d/source-sink-overlay.jsonl" 2> "$$d/source-sink-overlay.err" || { cat "$$d/source-sink-overlay.err" >&2; echo "error: $$c: compose failed" >&2; exit 1; }; \
	  nm=$$(sed -n 's/^\([0-9][0-9]*\) functions (source-sink; .*/\1/p' "$$d/source-sink-map.err"); \
	  no=$$(sed -n 's/^\([0-9][0-9]*\) functions (source-sink; .*/\1/p' "$$d/source-sink-overlay.err"); \
	  [ -n "$$nm" ] && [ -n "$$no" ] || { echo "error: $$c: compose printed no function count" >&2; exit 1; }; \
	  cat "$$d/source-sink-map.txt"; \
	  echo "  source-sink map $$nm"; \
	  echo "  source-sink +overlay $$no"; \
	  bm=$$($(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) tools/compose.py "$$d/poi.jsonl" source-sink --map-only --by-origin 2> "$$d/by-origin-map.err") || { cat "$$d/by-origin-map.err" >&2; echo "error: $$c: compose failed" >&2; exit 1; }; \
	  bo=$$($(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) tools/compose.py "$$d/poi.jsonl" source-sink --by-origin 2> "$$d/by-origin-overlay.err") || { cat "$$d/by-origin-overlay.err" >&2; echo "error: $$c: compose failed" >&2; exit 1; }; \
	  sed 's/^by-origin /  by-origin map /' <<< "$$bm"; sed 's/^by-origin /  by-origin +overlay /' <<< "$$bo"; \
	done

# C#, per corpus (csharp-map C73 as amended by C81, C82, C86, C94 (3), C105 (3), C113, C117):
# the reference packs are fetched once when CSHARP_PACKS is absent and verified, then CSHARP_DEPS
# and CSHARP_PACKS are digested before the loop, and ONE EXIT handler (the recipe's only trap)
# removes every run directory this run made and digests both again; a difference fails the run,
# keeping an earlier failure's status (C81 (1)). Per corpus: verify the pin, list the in-scope
# files, verify the corpus's dependencies and the packs (C82), make the run directory
# regress/<c>/run with mkdir -m 0700, refusing one that exists (exit 2, C81 (2)), digest
# <corpus>/.git but objects/ (phpdeps.py digest, the same digest regress-php takes), run the
# jailed oracle (it writes the shadows and their manifest into the run directory), compare the
# digest and re-verify the pin (`<c>: corpus changed during oracle`) and the dependencies
# (`<c>: deps changed during oracle`), append the refused paths, fail the corpus on a C67 fatal
# count (a syntax-error, Razor-error or timeout file), compare the TSV's unbound and
# semantic-error counts with the approved caps (C117, C136: over a cap fails the corpus with no
# TOTAL), build the overlay (build/overlay_csharp.py), then ONE
# scan of the `.cs` files and the shadows (listed relative to the root, with `..`, C88) with
# rules/csharp and the overlay, feed with the manifest (its name-line fallback count fails the
# corpus, C94 (3)), recall map alone with the claimed line and +overlay (C94 (2)), the floor
# (C23) and `source-sink`, printing C113's lines. `oracle s:` and `scan s:` are the two steps'
# seconds. CSHARP_ORACLE is `:=` (C86): only a make command-line override replaces it (tests).
CS_RULES          = $(patsubst maps/%.yaml,rules/%,$(CS_MAPS))
CSHARP_FLOOR_KEYS := tools/oracle/csharp/floor-keys.txt
CSHARP_PACKS_LOCK := tools/oracle/csharp/packs.lock
# C136: the counts slice 4 measured, with no margin; a rise fails the regress until a cap is
# raised on purpose with a reason. A corpus with no cap here has cap 0 (C117)
CSHARP_UNBOUND_CAP_btcpay := 1
CSHARP_SEMANTIC_CAP_btcpay := 3
CSHARP_UNBOUND_CAP_jackett := 0
CSHARP_SEMANTIC_CAP_jackett := 0

# the shadows regress-csharp scans: the manifest's `view` names only, each a regular file (lstat,
# no symlink followed), relative to the corpus root (security review LOW 8)
define CSHARP_SHADOW_LIST_PY
import os, re, stat, sys
r, s = os.path.realpath(sys.argv[1]), os.path.realpath(sys.argv[2])
with open(os.path.join(s, "manifest.tsv"), encoding="utf-8") as f:
    names = sorted({row[1] for row in (line.split("\t") for line in f.read().splitlines()) if row[0] == "view" and len(row) > 1})
for n in names:
    p = os.path.join(s, n)
    try:
        mode = os.lstat(p).st_mode
    except OSError:
        mode = 0
    if not re.fullmatch(r"[0-9]+[.]cs", n) or not stat.S_ISREG(mode):
        sys.exit(f"error: shadow {n} is not a regular file (C81)")
    print(os.path.relpath(p, r))
endef
export CSHARP_SHADOW_LIST_PY

regress-csharp: SHELL := bash
regress-csharp: $(PY)
	@set -euo pipefail; \
	test -n "$(strip $(CS_MAPS))" || { echo "error: no C# map (CS_MAPS is empty)" >&2; exit 1; }; \
	test -n "$(strip $(CSHARP_CORPORA))" || { echo "error: no C# corpus (CSHARP_CORPORA is empty)" >&2; exit 1; }; \
	for c in $(CSHARP_CORPORA); do test -d "$(CORPUS_DIR)/$$c" || { echo "error: $(CORPUS_DIR)/$$c missing — run tools/fetch-corpus.sh" >&2; exit 1; }; done; \
	[ -e "$(CSHARP_PACKS)" ] || $(PY) -I tools/csdeps.py packs fetch $(CSHARP_PACKS_LOCK) $(CSHARP_PACKS) || { echo "error: packs fetch failed" >&2; exit 1; }; \
	$(PY) -I tools/csdeps.py packs verify $(CSHARP_PACKS_LOCK) $(CSHARP_PACKS) || { echo "error: packs verify failed" >&2; exit 1; }; \
	mkdir -p $(CSHARP_SCRATCH) $(CSHARP_DEPS); \
	digest() { $(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) -I tools/phpdeps.py digest "$$@"; }; \
	deps0=$$(digest $(CSHARP_DEPS)) || { echo "error: digest of $(CSHARP_DEPS) failed" >&2; exit 1; }; \
	packs0=$$(digest $(CSHARP_PACKS)) || { echo "error: digest of $(CSHARP_PACKS) failed" >&2; exit 1; }; \
	runs=(); \
	trap 'rc=$$?; set +eu; for x in "$${runs[@]}"; do rm -rf "$$x"; done; \
	  a=$$(digest $(CSHARP_DEPS)); if [ $$? -ne 0 ] || [ "$$a" != "$$deps0" ]; then echo "error: $(CSHARP_DEPS) changed during regress-csharp" >&2; rc=$$(( rc ? rc : 1 )); fi; \
	  a=$$(digest $(CSHARP_PACKS)); if [ $$? -ne 0 ] || [ "$$a" != "$$packs0" ]; then echo "error: $(CSHARP_PACKS) changed during regress-csharp" >&2; rc=$$(( rc ? rc : 1 )); fi; \
	  exit $$rc' EXIT; \
	$(foreach c,$(CSHARP_CORPORA),cap_unbound_$(subst -,_,$(c))="$(CSHARP_UNBOUND_CAP_$(c))"; cap_semantic_error_$(subst -,_,$(c))="$(CSHARP_SEMANTIC_CAP_$(c))"; ) \
	cap() { local v="cap_$${2//-/_}_$${1//-/_}"; echo "$${!v:-0}"; }; \
	count() { awk -F'\t' -v k="$$1" '$$1=="#count" && $$2==k {s+=$$4} END {print s+0}' "$$2"; }; \
	$(foreach v,$(filter SCAN_SECONDS_%,$(.VARIABLES)),$(subst -,_,$(v))="$($(v))"; ) \
	scan_limit() { local v="SCAN_SECONDS_$${1//-/_}"; echo "$${!v:-$(SCAN_SECONDS)}"; }; \
	now() { $(PY) -c 'import time; print(time.time())'; }; \
	since() { $(PY) -c "import time; print(f'{time.time() - $$1:.1f}')"; }; \
	for c in $(CSHARP_CORPORA); do \
	  echo "== $$c"; \
	  d=$(abspath $(CSHARP_SCRATCH))/$$c; r="$(abspath $(CORPUS_DIR))/$$c"; run="$$d/run"; \
	  mkdir -p "$$d"; find "$$d" -mindepth 1 -maxdepth 1 ! -name run -exec rm -rf {} +; \
	  $(LIMIT) --seconds $(FILES_SECONDS) -- $(CORPUS) verify $$c || { echo "error: $$c: verify failed" >&2; exit 1; }; \
	  $(LIMIT) --seconds $(FILES_SECONDS) -- $(CORPUS) files $$c --refused "$$d/refused.tsv" > "$$d/files" || { echo "error: $$c: files failed" >&2; exit 1; }; \
	  $(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) -I tools/csdeps.py verify "$(CSHARP_LOCKS)/$$c.lock" "$(CSHARP_DEPS)/$$c" || { echo "error: $$c: deps failed" >&2; exit 1; }; \
	  $(PY) -I tools/csdeps.py packs verify $(CSHARP_PACKS_LOCK) $(CSHARP_PACKS) || { echo "error: $$c: packs failed" >&2; exit 1; }; \
	  mkdir -m 0700 "$$run" || { echo "error: $$c: $$run exists or cannot be made (C81)" >&2; exit 2; }; runs+=("$$run"); \
	  g0=$$(digest "$$r/.git" --skip objects) || { echo "error: $$c: .git digest failed" >&2; exit 1; }; \
	  t0=$$(now); orc=0; \
	  $(LIMIT) --seconds $(ORACLE_SECONDS) -- $(CSHARP_ORACLE) oracle --dotnet "$(DOTNET_BIN)" --root "$$r" --files "$$d/files" \
	    --deps "$(abspath $(CSHARP_DEPS))/$$c" --surface "$(abspath $(CSHARP_SURFACE))" --packs "$(abspath $(CSHARP_PACKS))" \
	    --run "$$run" --out "$$d/oracle.raw.tsv" || orc=$$?; \
	  g1=$$(digest "$$r/.git" --skip objects) || g1=""; \
	  if [ -z "$$g1" ] || [ "$$g1" != "$$g0" ]; then rm -f "$$d/oracle.raw.tsv"; echo "error: $$c: corpus changed during oracle" >&2; exit 1; fi; \
	  [ $$orc -eq 0 ] || { rm -f "$$d/oracle.raw.tsv"; echo "error: $$c: oracle failed" >&2; exit 1; }; \
	  $(LIMIT) --seconds $(FILES_SECONDS) -- $(CORPUS) verify $$c || { rm -f "$$d/oracle.raw.tsv"; echo "error: $$c: corpus changed during oracle" >&2; exit 1; }; \
	  $(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) -I tools/csdeps.py verify "$(CSHARP_LOCKS)/$$c.lock" "$(CSHARP_DEPS)/$$c" 2>/dev/null || { rm -f "$$d/oracle.raw.tsv"; echo "error: $$c: deps changed during oracle" >&2; exit 1; }; \
	  echo "  oracle s: $$(since $$t0)"; \
	  cat "$$d/oracle.raw.tsv" "$$d/refused.tsv" > "$$d/oracle.tsv.tmp" && mv "$$d/oracle.tsv.tmp" "$$d/oracle.tsv" && rm "$$d/oracle.raw.tsv" || { rm -f "$$d/oracle.tsv.tmp"; echo "error: $$c: merge failed" >&2; exit 1; }; \
	  for k in syntax-error-file razor-error-file timeout-file; do n=$$(count $$k "$$d/oracle.tsv"); \
	    [ "$$n" -eq 0 ] || { echo "error: $$c: $$k failed ($$n files)" >&2; exit 1; }; done; \
	  for k in unbound semantic-error; do n=$$(count $$k "$$d/oracle.tsv"); x=$$(cap $$c $$k); \
	    [ "$$n" -le "$$x" ] || { echo "error: $$c: $$k $$n is over its cap $$x (C117)" >&2; exit 1; }; done; \
	  sha=$$(awk -F'\t' 'NR==2 && $$1=="#shadows" {print $$2}' "$$d/oracle.tsv"); \
	  [ -n "$$sha" ] || { echo "error: $$c: the TSV has no #shadows line (C81)" >&2; exit 1; }; \
	  [[ "$$sha" =~ ^[0-9a-f]{64}$$ ]] || { echo "error: $$c: the TSV's #shadows line is not a sha256 (C81)" >&2; exit 1; }; \
	  for m in $(CS_MAPS); do n=$$(basename $$m .yaml); sf=$$(sed -n 's/^surface: *//p' "$$m"); \
	    $(LIMIT) --seconds $(ORACLE_SECONDS) -- $(PY) -I build/overlay_csharp.py --tsv "$$d/oracle.tsv" --root "$$r" --surface "$$sf" \
	      --map $$m --shadows "$$run/shadows/manifest.tsv" --out "$$d/$$n.overlay.yaml" || { echo "error: $$c: overlay failed" >&2; exit 1; }; done; \
	  { grep '\.cs$$' "$$d/files" || true; $(PY) -I -c "$$CSHARP_SHADOW_LIST_PY" "$$r" "$$run/shadows"; } > "$$d/scan-files" || { echo "error: $$c: shadow listing failed" >&2; exit 1; }; \
	  [ -s "$$d/scan-files" ] || { echo "error: $$c: no .cs file or shadow to scan" >&2; exit 1; }; \
	  t0=$$(now); \
	  s=$$(SCAN_FILES="$$d/scan-files" $(LIMIT) --seconds $$(scan_limit $$c) -- tools/scan.sh "$(CORPUS_DIR)/$$c" $(CS_RULES) "$$d"/*.overlay.yaml) || { rm -f $(SCRATCH)/$$c.json; echo "error: $$c: scan failed" >&2; exit 1; }; \
	  tail -1 <<< "$$s"; \
	  echo "  scan s: $$(since $$t0)"; \
	  mv $(SCRATCH)/$$c.json "$$d/scan.json"; \
	  $(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) tools/feed.py "$$d/scan.json" --root "$(CORPUS_DIR)/$$c" --shadows "$$run/shadows/manifest.tsv" --shadows-sha256 "$$sha" > "$$d/poi.jsonl" 2> "$$d/feed.json" || { cat "$$d/feed.json" >&2; echo "error: $$c: feed failed" >&2; exit 1; }; \
	  st=$$(tail -1 "$$d/feed.json"); \
	  echo "  engine errors: $$(jq '.engine_errors // 0' <<< "$$st")"; echo "  shadow engine errors: $$(jq '.shadow_engine_errors // 0' <<< "$$st")"; \
	  echo "  shadow-unreached: $$(count shadow-unreached "$$d/oracle.tsv")"; \
	  fb=$$(jq '.csharp_name_line_fallback // 0' <<< "$$st"); [ "$$fb" -eq 0 ] || { echo "error: $$c: feed's name-line fallback $$fb (C80, C94 (3))" >&2; exit 1; }; \
	  for m in $(CS_MAPS); do n=$$(basename $$m .yaml); o="$$d/$$n.overlay.yaml"; \
	    rs=(--scan "$$d/scan.json" --shadows "$$run/shadows/manifest.tsv" --shadows-sha256 "$$sha"); \
	    a=$$($(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) tools/recall.py $$m "$$d/oracle.tsv" "$$d/poi.jsonl" "$${rs[@]}" --overlay "$$o" --map-only) || { echo "error: $$c: recall failed" >&2; exit 1; }; \
	    b=$$($(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) tools/recall.py $$m "$$d/oracle.tsv" "$$d/poi.jsonl" "$${rs[@]}" --overlay "$$o") || { echo "error: $$c: recall failed" >&2; exit 1; }; \
	    printf '%s\n' "$$a" > "$$d/recall-map.txt"; printf '%s\n' "$$b" > "$$d/recall-overlay.txt"; \
	    ta=$$(grep '^TOTAL' <<< "$$a"); tb=$$(grep '^TOTAL' <<< "$$b"); ca=$$(grep '^claimed map-alone ' <<< "$$a"); \
	    ce=$$(grep '^component-extra ' <<< "$$a"); \
	    echo "  $$n"; echo "    map      $$ta"; echo "    $$ca"; echo "    +overlay $$tb"; echo "  $$ce"; \
	  done; \
	  $(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) tools/floor.py "$(CORPUS_DIR)/$$c" "$$d/poi.jsonl" --csharp $(CSHARP_FLOOR_KEYS) --files "$$d/files" --allow-empty || { echo "error: $$c: floor failed" >&2; exit 1; }; \
	  $(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) tools/compose.py "$$d/poi.jsonl" source-sink --map-only > "$$d/source-sink-map.txt" 2> "$$d/source-sink-map.err" || { cat "$$d/source-sink-map.err" >&2; echo "error: $$c: compose failed" >&2; exit 1; }; \
	  $(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) tools/compose.py "$$d/poi.jsonl" source-sink --json > "$$d/source-sink-overlay.jsonl" 2> "$$d/source-sink-overlay.err" || { cat "$$d/source-sink-overlay.err" >&2; echo "error: $$c: compose failed" >&2; exit 1; }; \
	  nm=$$(sed -n 's/^\([0-9][0-9]*\) functions (source-sink; .*/\1/p' "$$d/source-sink-map.err"); \
	  no=$$(sed -n 's/^\([0-9][0-9]*\) functions (source-sink; .*/\1/p' "$$d/source-sink-overlay.err"); \
	  [ -n "$$nm" ] && [ -n "$$no" ] || { echo "error: $$c: compose printed no function count" >&2; exit 1; }; \
	  cat "$$d/source-sink-map.txt"; \
	  echo "  source-sink map $$nm"; \
	  echo "  source-sink +overlay $$no"; \
	  bm=$$($(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) tools/compose.py "$$d/poi.jsonl" source-sink --map-only --by-origin 2> "$$d/by-origin-map.err") || { cat "$$d/by-origin-map.err" >&2; echo "error: $$c: compose failed" >&2; exit 1; }; \
	  bo=$$($(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) tools/compose.py "$$d/poi.jsonl" source-sink --by-origin 2> "$$d/by-origin-overlay.err") || { cat "$$d/by-origin-overlay.err" >&2; echo "error: $$c: compose failed" >&2; exit 1; }; \
	  sed 's/^by-origin /  by-origin map /' <<< "$$bm"; sed 's/^by-origin /  by-origin +overlay /' <<< "$$bo"; \
	done

# The Express feasibility report (express-map slice 6: tracer step 5, C27 (5), C38, C66,
# C71, C78 (6)), taken before any classification. It reuses, per corpus of
# EX_FEAS_CORPORA (the Express map's list), what `make regress-javascript` left under
# JS_SCRATCH: the oracle TSV, the file list, the anchors, and the records of every rule
# but the Express map's (the Node map and its overlay), so the regress runs first; every
# overlay there must name that TSV's sha256. It adds only the probe map, EX_FEAS_MAP:
# validated, generated into EX_FEAS_SCRATCH/rules/<stem>/ (never rules/, C77), overlaid
# from the corpus's TSV, and scanned alone over the same files; its records join the
# regress's, and tools/recall.py scores the probe on them. Printed per corpus: the
# Express sites in a claimed shape (the oracle's tags, whatever the map), and the
# probe's claimed map-alone and +overlay recall; then, on EX_C9_CORPUS, the C9 lines and
# one line per C9 row the overlay misses, with its shape tag (C38). recall.py prints only
# the C9 counts, so EX_FEAS_C9_PY runs it with its c9_line wrapped: the rows of its
# one-to-one pass that stay uncredited are the misses, and their number must be 65 - F.
EX_FEAS_MAP     := docs/plans/express-map/evidence/probe-map.yaml
EX_FEAS_SCRATCH := $(SCRATCH)/express-map/feasibility
EX_FEAS_CORPORA  = $(JS_CORPORA_javascript-ext-express)

define EX_FEAS_C9_PY
import sys
sys.path.insert(0, "tools")
import recall
c9_line, one_to_one = recall.c9_line, recall.one_to_one
def remaining(rows, recs, inherit_of, node_site, base_path, map_only):
    passes = []
    def spy(sites, points, covers):
        got = one_to_one(sites, points, covers)
        passes.append((list(sites), got))
        return got
    recall.one_to_one = spy
    try:
        line = c9_line(rows, recs, inherit_of, node_site, base_path, map_only)
    finally:
        recall.one_to_one = one_to_one
    if len(passes) != 1:
        sys.exit("error: recall.c9_line made %d one-to-one passes, not 1" % len(passes))
    rest, got = passes[0]
    for i in sorted(set(rest) - got):
        sid, f, ln = rows[i][0], rows[i][3], rows[i][4]
        print("c9 remaining %s %s:%s shape=%s" % (sid, f, ln, node_site.get((sid, f, int(ln))) or "untagged"))
    return line
recall.c9_line = remaining
recall.main()
endef
export EX_FEAS_C9_PY

.PHONY: feasibility-express
feasibility-express: SHELL := bash
feasibility-express: $(PY)
	@set -euo pipefail; \
	test -n "$(strip $(EX_FEAS_CORPORA))" || { echo "error: no Express corpus (EX_FEAS_CORPORA is empty)" >&2; exit 1; }; \
	case " $(strip $(EX_FEAS_CORPORA)) " in *" $(EX_C9_CORPUS) "*) ;; \
	  *) echo "error: EX_C9_CORPUS ($(EX_C9_CORPUS)) is not in EX_FEAS_CORPORA, so there would be no C9 line" >&2; exit 1;; esac; \
	g=$(EX_FEAS_SCRATCH); rm -rf "$$g"; mkdir -p "$$g"; \
	$(PY) build/validate.py $(EX_FEAS_MAP) > "$$g/validate.txt" || { cat "$$g/validate.txt" >&2; echo "error: $(EX_FEAS_MAP): validate failed" >&2; exit 1; }; \
	stem=$$(basename $(EX_FEAS_MAP) .yaml); \
	$(PY) -c 'import pathlib, sys; sys.path.insert(0, "build"); import generate; generate.build(pathlib.Path(sys.argv[1]).resolve(), pathlib.Path(sys.argv[2]).resolve())' \
	  $(EX_FEAS_MAP) "$$g" > "$$g/generate.txt" || { echo "error: $(EX_FEAS_MAP): generate failed" >&2; exit 1; }; \
	echo "probe: $$(cat "$$g/generate.txt")"; \
	cl=$$($(PY) -c 'import sys; sys.path.insert(0, "tools"); import recall; print(*recall.CLAIMED)'); \
	$(foreach v,$(filter SCAN_SECONDS_%,$(.VARIABLES)),$(subst -,_,$(v))="$($(v))"; ) \
	scan_limit() { local v="SCAN_SECONDS_$${1//-/_}"; echo "$${!v:-$(SCAN_SECONDS)}"; }; \
	c9=""; \
	for c in $(EX_FEAS_CORPORA); do \
	  echo "== $$c"; \
	  r=$(JS_SCRATCH)/$$c; d=$$g/$$c; mkdir -p "$$d"; \
	  for f in oracle.tsv files anchors.tsv poi.jsonl; do \
	    test -s "$$r/$$f" || { echo "error: $$c: $$r/$$f missing: run make regress-javascript first" >&2; exit 1; }; done; \
	  h=$$(shasum -a 256 "$$r/oracle.tsv" | cut -d' ' -f1); \
	  for o in "$$r"/*.overlay.yaml; do [ -e "$$o" ] || continue; \
	    grep -qx "# tsv-sha256: $$h" "$$o" || { echo "error: $$c: $$o was built from another oracle run than $$r/oracle.tsv" >&2; exit 1; }; done; \
	  $(LIMIT) --seconds $(FILES_SECONDS) -- $(CORPUS) verify $$c || { echo "error: $$c: verify failed" >&2; exit 1; }; \
	  o="$$d/$$stem.overlay.yaml"; \
	  if ! $(LIMIT) --seconds $(ORACLE_SECONDS) -- $(PY) build/overlay_javascript.py --root "$(CORPUS_DIR)/$$c" \
	      --surface $(EX_SURFACE) --base $(JS_SURFACE) --entries $(EX_FEAS_MAP) "$$r/oracle.tsv" > "$$o.tmp"; then \
	    rm -f "$$o.tmp"; echo "error: $$c: overlay failed" >&2; exit 1; fi; \
	  mv "$$o.tmp" "$$o"; \
	  t0=$$($(PY) -c 'import time; print(time.time())'); \
	  s=$$(SCAN_FILES="$$r/files" $(LIMIT) --seconds $$(scan_limit $$c) -- tools/scan.sh "$(CORPUS_DIR)/$$c" "$$g/rules/$$stem" "$$o") || { rm -f $(SCRATCH)/$$c.json; echo "error: $$c: scan failed" >&2; exit 1; }; \
	  echo "  probe scan: $$(tail -1 <<< "$$s" | sed 's/^ *//'), $$($(PY) -c "import time; print(f'{time.time() - $$t0:.1f}')") s"; \
	  mv $(SCRATCH)/$$c.json "$$d/scan.json"; \
	  $(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) tools/feed.py "$$d/scan.json" --root "$(CORPUS_DIR)/$$c" --anchors "$$r/anchors.tsv" > "$$d/probe.jsonl" 2> "$$d/feed.json" || { cat "$$d/feed.json" >&2; echo "error: $$c: feed failed" >&2; exit 1; }; \
	  st=$$(tail -1 "$$d/feed.json"); \
	  echo "  overlay out-of-scope: $$(jq -e '.overlay_out_of_scope // 0' <<< "$$st")"; echo "  anchor failures: $$(jq -e '.js_anchor_failure // 0' <<< "$$st")"; \
	  jq -c 'select((.rule // "") | contains("javascript-ext-express") | not)' "$$r/poi.jsonl" > "$$d/poi.jsonl"; \
	  cat "$$d/probe.jsonl" >> "$$d/poi.jsonl"; \
	  x=""; if [ "$$c" = "$(EX_C9_CORPUS)" ]; then x="--c9 $(EX_C9)"; fi; \
	  a=$$($(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) tools/recall.py $(EX_FEAS_MAP) "$$r/oracle.tsv" "$$d/poi.jsonl" --scan "$$d/scan.json" --overlay "$$o" --map-only $$x) || { echo "error: $$c: recall failed" >&2; exit 1; }; \
	  b=$$($(LIMIT) --seconds $(FILES_SECONDS) -- $(PY) -c "$$EX_FEAS_C9_PY" $(EX_FEAS_MAP) "$$r/oracle.tsv" "$$d/poi.jsonl" --scan "$$d/scan.json" --overlay "$$o" $$x) || { echo "error: $$c: recall failed" >&2; exit 1; }; \
	  printf '%s\n' "$$a" > "$$d/recall-map.txt"; printf '%s\n' "$$b" > "$$d/recall-overlay.txt"; \
	  echo "    map      $$(grep '^TOTAL' <<< "$$a")"; echo "    +overlay $$(grep '^TOTAL' <<< "$$b")"; \
	  sh=$$(sed -n 's/^shapes //p' <<< "$$a" | awk -v cl="$$cl" 'BEGIN { n = split(cl, k, " "); for (i = 1; i <= n; i++) C[k[i]] = 1 } \
	    { for (i = 1; i <= NF; i++) { split($$i, p, "="); t += p[2]; if (p[1] in C) s += p[2] } } \
	    END { if (NR == 1) printf "%d/%d (%.1f%%)", s, t, t ? 100 * s / t : 0 }'); \
	  cm=$$(sed -n 's/^claimed map-alone //p' <<< "$$a"); \
	  ov=$$(grep '^TOTAL' <<< "$$b" | sed -nE 's/^TOTAL oracle sites ([0-9]+), found ([0-9]+) -> recall ([0-9.]+)%.*/\2\/\1 (\3%)/p'); \
	  [ -n "$$sh" ] && [ -n "$$cm" ] && [ -n "$$ov" ] || { echo "error: $$c: recall printed no shapes, claimed or TOTAL line" >&2; exit 1; }; \
	  echo "feasibility $$c claimed-shape share $$sh"; \
	  echo "feasibility $$c probe claimed map-alone $$cm"; \
	  echo "feasibility $$c +overlay $$ov"; \
	  if [ -n "$$x" ]; then \
	    o9=$$(grep -E '^c9 overlay [0-9]+/[0-9]+$$' <<< "$$b" || true); m9=$$(grep -E '^c9 claimed-map [0-9]+/[0-9]+$$' <<< "$$a" || true); \
	    left=$$(grep '^c9 remaining ' <<< "$$b" || true); \
	    [ -n "$$o9" ] && [ -n "$$m9" ] || { echo "error: $$c: recall printed no C9 lines" >&2; exit 1; }; \
	    n=$$(grep -c . <<< "$$left" || true); \
	    [ "$$n" -eq "$$(tr '/' ' ' <<< "$${o9#c9 overlay }" | awk '{print $$2 - $$1}')" ] || \
	      { echo "error: $$c: $$n C9 rows left over, which is not what recall's \"$$o9\" leaves" >&2; exit 1; }; \
	    c9=$$(echo "$$o9"; echo "$$m9"; [ -z "$$left" ] || echo "$$left"); \
	  fi; \
	done; \
	sed 's/^/feasibility /' <<< "$$c9"
