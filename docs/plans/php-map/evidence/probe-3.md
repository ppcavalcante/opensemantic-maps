# Probe 3: the PHPStan oracle under its jail

Measured 2026-11-11 for Gate 3 of the PHP map, before its contracts are fixed. The decisions under test are 02-architecture.md C16, C17, C21, C25, C31–C37, C41, C44, C45 and C47, and threat-model-1.md TPH1–TPH4. Nothing here works around a row. Where a row and a measurement disagree, the disagreement is listed under "Contradictions and gaps", and only the measurement is reported.

Scripts are in `probe-3/`:
- `run.sh` is the one launcher. It creates a fresh 0700 run directory with an empty cwd, writes a per-run neon through `gen_neon.py`, starts php under `env -i` with an allowlist, times the run, and samples the process group and its TCP sockets every 0.2 s with `ps` and `lsof`.
- `ext/` holds the probe extension: `bootstrap.php` and `SiteRule.php`.
- `fixtures/` holds the hand-written inputs.
- `q2.sh`, `q4.sh` and `q8.sh` are the loops for sections 2, 4 and 8. `lists.sh` writes the corpus file lists, and `setup-canary.sh` builds the canary copy for section 8.
- `sigpacket.py` reads the OpenPGP signature packet.

Every run's directory, under `$S/runs/` (`$S` = `…/scratchpad/php-probe3`), keeps:
- `launch.txt`, `phpstan.neon`, `stdout.json` and `stderr.txt`;
- `time.txt` (`/usr/bin/time -l`), `procs.txt` and `net.txt`;
- the extension's `tmp/probe-sites.tsv`.

`ls -d .git` from the repository root printed `.git` at the start and at the end. Load averages were 4.5–5.6 during the corpus runs. Only one PHPStan process ran at a time, each under GNU `timeout`.

## Setup

- **Download.** `gh release download 2.3.5 -R phpstan/phpstan -p 'phpstan.phar*'` went into the empty `$S/phar/`. The same two assets were fetched again with `curl --proto =https --netrc-file /dev/null` (no credentials) into `$S/phar-curl/`. That fetch took one redirect, `github.com` → `release-assets.githubusercontent.com`. Both copies are byte-identical:
  - `phpstan.phar` (30,523,570 bytes): sha256 `4b3ed7850a20b092331bd1040e4f54a1d3c0559b4cf006431073997ebcb4324b`
  - `phpstan.phar.asc`: sha256 `1de22125124bb7cf112beef3cec10807a69056deead440d6ffc7599d859bb77a`
- **GPG.** `gpg` is not installed (`which gpg`: not found). It was not installed, and **the signature is not verified**. `sigpacket.py` only reads the packet, which states:
  - a v4 binary-document signature, RSA, SHA-512, created 2026-11-03T12:10:33Z;
  - issuer fingerprint `CA7C2C7A30C8E8E1274A847651C67305FFC2E5C0`, issuer key id `51C67305FFC2E5C0`.

  C40's check, a signature verified against a recorded fingerprint, is still to be done.
- **Pins inside the phar** (`vendor/composer/installed.php`):
  - phpstan-src 2.3.5 `95d9e8b0…`;
  - `jetbrains/phpstorm-stubs` dev-master `f690ff36686b88114a0192df2b08c74768b5eafb`, which **confirms C21**;
  - `phpstan/php-8-stubs` 0.4.43, `ondrejmirtes/better-reflection` 6.75.0.4, `nikic/php-parser` v5.9.0.
- **php.** `/opt/homebrew/Cellar/php/8.5.12_1/bin/php`, sha256 `c765f879cf8a3a41ae9575a6b4e2727172b1e08cd5892c76ae175354f07ddf3d`.
  - `php -n -m` lists 67 module names (66 PHP modules + `Zend OPcache`).
  - The `-n` list and the default-ini list have the same sha256, `70a07106…`: Homebrew's `conf.d` is empty, and every module is built in.
- **Corpora.** The clones are at their pins: FreshRSS `6af8ebcb…` and Cacti `42a8591b…`. Neither was modified. Composer, corpus scripts and corpus configs were never run. FreshRSS's `phpstan.dist.neon` and Cacti's `.phpstan.neon` were read as text only.

The jailed launch line (`run.sh`; flags in brackets vary by run):

    cd <RUN>/cwd   # empty, 0700
    env -i PATH=<Cellar bin> HOME=<RUN>/home LANG=C TMPDIR=<RUN>/tmp \
      php -n -d allow_url_fopen=0 -d allow_url_include=0 -d phar.readonly=1 -d memory_limit=4G \
          -d auto_prepend_file= -d auto_append_file= -d display_errors=stderr \
          [-d open_basedir=<corpus root>:<phar>:<probe-3/ext>:<RUN>] [-d phpstan.restarted=1] \
          [-d disable_functions=proc_open,popen,exec,shell_exec,system,passthru,pcntl_exec,pcntl_fork] \
          <phar> analyse -c <RUN>/phpstan.neon --error-format=json --no-progress --no-interaction \
          [-a <probe-3/ext>/bootstrap.php] [--debug] [-vvv]

Before launch, `run.sh` checks the following, and refuses to start if any check fails:
- `PHPRC`, `PHP_INI_SCAN_DIR` and `XDEBUG_*` are not set;
- the phar's sha256 and php 8.5.12;
- that the phar's directory and its two parents hold no `vendor`, `autoload.php` or `composer.json`;
- that there is no `turbo-ext/` next to the phar (§3).

The neon has no `includes` and no `%`. `tmpDir` is `<RUN>/tmp/phpstan`, and `phpVersion` is 80600. `phpVersion` 80600 was accepted: the schema allows up to 80699, and `-vvv` prints "PHP version for analysis: 8.6 (from config)".

## Answers

### 1. `php -n`, fixed `-d` flags, `env -i`

**It runs, with no missing extension.** No run failed for a missing module. `-n` drops nothing, because Homebrew 8.5.12 compiles all 66 modules in and loads none from an ini file.

**By default, PHPStan 2.3.5 does not stay under `-n`.** Its new `RestartManager` (`src/Process/Restart/`, which runs in `bin/phpstan` before the autoloader) re-execs php once:
- **Why.** The reason is "opcache (not configured the way PHPStan runs fastest)" (`-vvv`, runs `q3-autoload-default`, `q3-default-run2`, `q3-default-run3`).
- **How.**
  - It writes a composed ini to `sys_get_temp_dir()`, here `<RUN>/tmp/phpstan-restart-ini-…`.
  - It exports that ini as `PHPRC`, with `PHP_INI_SCAN_DIR=` and `PHPSTAN_RESTART=opcache`.
  - It then calls `pcntl_exec(PHP_BINARY, argv)`, and the new argv has no `-n`.
- **What the restarted process sees.** The extension's `#env` line in it reads `ini=<composed file>`, `PHPRC=<composed file>`, `opcache.enable_cli=1`.
- **Our `-d` values survive.** `allow_url_fopen=0`, `allow_url_include=0`, `phar.readonly=1` and `memory_limit=4G` are all still set, because the composed ini carries the runtime `ini_get_all()` diff.
- **An extra process.** The restarted process also forks a watchdog (2 processes in `q1-default`) that deletes the ini when the run ends.

**`-d phpstan.restarted=1` stops the restart.** It is read through `get_cfg_var`, `RestartManager::wasRestarted()`. With it, `#env` reads `ini=false`, `PHPRC=false`, `opcache.enable_cli=0` (runs `q3-debug-norestart*`, `q3-nodebug-disablefn`, all corpus runs).

### 2. `open_basedir` = {corpus root, phar, extension directory, per-run directory}

**It runs**, in-process, on the fixtures, FreshRSS, Cacti and the canary copy.
- **Sites are unchanged.** The site file is byte-identical with and without the jail on the fixtures (sorted md5 `636a5508…` in `q2-obd-debug`, `q3-debug-norestart-quiet`, `q3-nodebug-disablefn` and the default runs). On the canary copy, the only differences are the four lines of the symlink canary (§8).
- **Exit 0** with `customRulesetUsed` (FreshRSS, Cacti). There are no parse or internal errors.
- **Non-fatal warnings on stderr.** Every jailed corpus run printed one:

      Warning: realpath(): open_basedir restriction in effect. File(<scratchpad>) is not within the allowed path(s) … in phar://…/src/File/FuzzyRelativePathHelper.php on line 85

  This is PHPStan resolving the common parent of the analysed paths. With `-vvv` there are more:
  - `is_file('/etc/alpine-release')`, three times (`TurboExtensionSelector::isMusl`);
  - `is_dir`/`is_file` of `<phar dir>/turbo-ext/…/phpstan_turbo-8.5.so`.

  None of these warnings changes output.
- **The jail is needed, measured** (`q2.sh`, `fixtures/jail/inc.php`). PHPStan's level-0 rule `include.fileNotFound` (`RequireFileExistsRule`) calls `is_file` on corpus include strings:
  - Unjailed, `include '/etc/hosts'` gets no error. The file was stat'ed, and its existence leaks through the absence of a diagnostic.
  - Jailed, it is reported "not a file", like `/etc/no-such-file-probe3`, `ftp://canary.invalid/x.php` and `phar:///nonexistent/…`.
  - With `customRulesetUsed: true` and no `level`, no PHPStan rule runs at all (0 errors), while our rule still runs (5 construct lines). That is how C33's "only our collectors" can be configured.

### 3. In-process: no workers, no TCP socket

**By default there is a worker and a TCP socket.** PHPStan spawns workers through `react/child-process` (`proc_open`). Fork mode is refused: "running from a phar without the active turbo extension". The workers connect to a `TcpServer('127.0.0.1:0')`. `lsof` in `q3-default-run2`:

    php 94589 … TCP 127.0.0.1:58675 (LISTEN)
    php 94589 … TCP 127.0.0.1:58675->127.0.0.1:58677 (ESTABLISHED)
    php 94625 … TCP 127.0.0.1:58677->127.0.0.1:58675 (ESTABLISHED)   # the spawned worker

**`parallel.maximumNumberOfProcesses: 1` does not prevent it.** In `q3-maxproc1-norestart`, "Spawned worker 1/1 checked in", with the same LISTEN and ESTABLISHED sockets. The worker also inherits the listening fd.

**Two ways measured to analyse in-process.** Both give 1 process, 0 sockets and the same sites. Each was combined with `-d phpstan.restarted=1`.
- **`--debug`** (`q3-debug-norestart-quiet`). `AnalyserRunner::runAnalyser` skips the parallel branch when `$debug`.
  - It prints every analysed path on stdout before the JSON.
  - In code, `Analyser.php:100-101` rethrows an internal error when `$debug`. One internal error would then end the whole run instead of counting against one file. This is read from the code, not measured: no corpus produced an internal error.
- **`-d disable_functions=proc_open,…`**, without `--debug` (`q3-nodebug-disablefn`, every corpus run). The parallel branch requires `function_exists('proc_open')`, and every other path "analyses in-process" (the comment in `AnalyserRunner`).
  - Internal errors stay per-file.
  - It also removes the restart's `proc_open` fallback.
  - Disabled names are still resolved from the stubs: `proc_open`, `pcntl_exec` and `pcntl_fork` in `fixtures/main/proc.php` are built-in sites.

**`-vvv` starts one short-lived `(bash)` child.** It appeared in `q3-debug-norestart` (the diagnose path) whenever `proc_open` was available. There was none in `-vvv` runs with `proc_open` disabled (`q8-canary-*`, 1 process).

### 4. A minimal extension; which stub declares a built-in; shadowing

**`bootstrapFiles` cannot load the extension.** With exactly one `bootstrapFiles` entry, ours (`q1-default`), PHPStan stops before analysis:

    Service 'rules.0': Class 'ProbeOracle\SiteRule' not found.

In 2.3.5, `analyse` always defers `bootstrapFiles` until just before analysis (`AnalyseCommand` → `CommandHelper::begin(…, $deferBootstrapFiles = true)`; `BootstrapFilesRunner`). The DI container that instantiates `rules:` is compiled before that. **`--autoload-file` (`-a`) is executed before container creation** (`CommandHelper::begin`, lines 143-151), and it works. Every later run loads `ext/bootstrap.php` through `-a` and has no `bootstrapFiles` entry (`AUTOLOAD=1`).

The rule (`Rule<PhpParser\Node>`) resolves each call kind as follows:
- **Functions.** `ReflectionProvider::getFunction()`.
  - Built-ins come back as `NativeFunctionReflection`, with `isBuiltin()` yes and **no file name**.
  - Corpus functions come back as `PhpFunctionReflection`, with their file.
- **Methods.** `$scope->getType($var)->getMethod()->getDeclaringClass()`.
- **Static calls and `parent::`.** `$scope->resolveName()`, then `getClass()->getMethod()`.
- **`new`.** `getClass()`, with `getConstructor()->getDeclaringClass()`.

There are three ways to find the stub of a built-in:
- **(a) `PhpStormStubsMap`, by name.** It is loaded in the process as `_PHPStan_95d9e8b05\JetBrains\PHPStormStub\PhpStormStubsMap`. The prefix is the build's and must be discovered; the extension scans `get_declared_classes()`. It holds 5,277 functions and 1,516 classes, for example `exec` → `standard/standard_2.stub` and `PDO` → `PDO/PDO.stub`.
- **(b) `ClassReflection::getFileName()`, for classes and their members.** It gives `phar://<phar>/vendor/ondrejmirtes/better-reflection/src/SourceLocator/SourceStubber/../../../../../jetbrains/phpstorm-stubs/PDO/PDO.stub`, which must be normalised. `getNativeReflection()->getBetterReflection()` gives `InternalLocatedSource` with `ext=PDO`. Every built-in class and member site on both corpora resolved to a `.stub` under `jetbrains/phpstorm-stubs/`. PHPStan's own `stubFiles` (e.g. `PDOStatement.stub`) do not change the file name.
- **(c) The BetterReflection reflector service, for functions** (`betterReflectionReflector`, then `reflectFunction()->getLocatedSource()`). It gives `InternalLocatedSource`, `ext=standard`, and the stub path. **But it follows a scanned or analysed polyfill** (below), while PHPStan's own reflection does not.

Fixtures `q4-*` (`q4.sh`) test shadowing:
- **A corpus `class PDO`** (`fixtures/shadow-class/pdo.php`) wins over the stub.
  - `new PDO()` and `$p->query()` resolve to the corpus class: `isBuiltin` no, file = the corpus file.
  - `$p->commit()`, which only the stub declares, becomes unresolved (`hasMethod=No`).
  - Way (a) still says `PDO/PDO.stub`. **By-name lookup is wrong for a shadowed class**: the oracle must test the reflection's file or `isBuiltin()`.
- **A polyfill `str_contains`** (guarded by `function_exists`) and an unguarded `function str_starts_with` (`fixtures/shadow-func/polyfill.php`), whether analysed or given as `scanDirectories`:
  - PHPStan's `getFunction()` still returns the native built-in: `NativeFunctionReflection`, `isBuiltin` yes. The PHP 8.5 runtime has the function, and the runtime's answer wins.
  - BetterReflection's reflector returns the polyfill file (`LocatedSource`, not internal).
  - PHPStan reported no error for the redeclaration at level 0.
- **A PECL name is built-in too.** `apcu_fetch` is `isBuiltin` yes, from `apcu/apcu.stub`. `isBuiltin()` alone does not separate kept extensions from PECL ones.

### 5. Superglobals, constant strings, constructs

**Superglobals** (`fixtures/main/vars.php`, run `q3-autoload-default`). Every `$_GET`…`$GLOBALS`, `$argc` and `$argv` arrives as an `Expr\Variable` node, and the enclosing `ArrayDimFetch` arrives too. The write context, line by line:

| Line | Code | `isInExpressionAssign` of the Variable |
|---|---|---|
| 3 | `$a = $_GET['q']` | no |
| 4 | `$_GET['q'] = 'x'` | **yes** |
| 5 | `$_SESSION['u'] .= 'y'` | **no** (compound) |
| 6 | `unset($_COOKIE['c'])` | no (`isUndefinedExpressionAllowed` yes) |
| 7 | `$_POST = []` | yes |
| 8, 10 | `$_SERVER[…] ?? ''`, `$GLOBALS[…] ?? null` | no (`isUndefinedExpressionAllowed` yes) |
| 9 | `$_REQUEST['k'] = $_REQUEST['k'] . '1'` | one node yes, one node no |

The rule also receives the `Assign`, `AssignOp` (`Concat`) and `Unset_` nodes, with their target's root variable. C41's write set (assignment, compound assignment, `unset`) is therefore visible, but only by reading those nodes: `isInExpressionAssign` misses compound assignment and `unset`. A line that writes and reads keeps a separate read node (line 9).

On the corpora, the rule saw:
- FreshRSS: 411 superglobal and predefined-variable nodes and 382 dim fetches;
- Cacti: 1,509 nodes and 1,719 dim fetches.

**Constant strings** (`fixtures/main/calls.php`). `$scope->getType($arg)->getConstantStrings()` returned the value for every form C45 names:

| Line | Argument | Value |
|---|---|---|
| 15 | `'php://input'` (literal) | `"php://input"` |
| 17 | `$u` (local variable) | `"php://input"` |
| 18 | `Cfg::URL` (class constant) | `"php://memory"` |
| 19 | `LOCAL_URL` (namespace `const`) | `"php://input"` |
| 20 | `DEF_URL` (`define`) | `"php://stdin"` |
| 21 | `'PHP://INPUT'` | `"PHP://INPUT"`, so the case is kept |
| 22 | `fopen('php://filter/read=…')` | the full filter URL |
| 23 | `'php://' . 'input'` (concatenation) | `"php://input"` |
| 24 | a nowdoc | `"php://input"` |

`call_user_func('exec', …)` resolves to `call_user_func` only, with `"exec"` as its argument's constant. A dynamic `$fn($c)` is unresolved (`non-Name callee`).

**Constructs.** The rule receives `Stmt\Echo_` (both `echo` and `<?=`, lines 13, 14, 25), `Expr\Print_` (15), `Expr\Include_` with its type (16-18), `Expr\Eval_` (19), `Expr\ShellExec` (20), `Expr\Exit_` (`exit` 21 and `die` 22, the same class) and `Stmt\InlineHTML` (24). On the corpora:

| Construct | FreshRSS | Cacti |
|---|---|---|
| `Echo_` | 3,439 | 8 |
| `Print_` | 0 | 4,882 |
| `InlineHTML` | 4,001 | 1,403 |
| `Include_` | 135 | 994 |
| `Exit_` | 115 | 1,079 |
| `Eval_` | 4 | 0 |
| all construct lines | 7,694 | 8,366 |

The constant type of `echo 'plain'` is `"plain"`. For an interpolated `print "v=$b"`, it is `string`.

### 6. Subclasses (C44)

From `fixtures/main/minz.php` (`class Minz_Pdo extends PDO`, which overrides `prepare`):

| Line | Call | Resolved | Declaring class | `isBuiltin` |
|---|---|---|---|---|
| 18 | `$this->pdo->commit()` (inherited) | `PDO::commit` | `PDO` | yes |
| 20 | `$this->pdo->query('y')` (inherited) | `PDO::query` | `PDO` | yes |
| 19 | `$this->pdo->prepare('x')` (override) | `Minz_Pdo::prepare` | `Minz_Pdo` | no |
| 8 | `parent::prepare(...)` | `PDO::prepare` | `PDO` | yes |
| 15 | `new Minz_Pdo(…)` | class `Minz_Pdo` | constructor declared by `PDO::__construct` | class: no |

The same holds on FreshRSS's real `Minz_Pdo`:
- inherited `commit` 11, `beginTransaction` 8 and `errorInfo` 74 report `PDO`;
- overrides `exec` 24 and `lastInsertId` 4 report `Minz_Pdo`.

### 7. Cost on the corpora

The configuration for these runs:
- in-process (`disable_functions=proc_open,…`, no `--debug`), no restart (`phpstan.restarted=1`);
- jailed with `open_basedir`, no workers;
- no `scanDirectories` except FreshRSS's four libraries.

Each corpus was run twice: `customRulesetUsed` (our rule only, C33) and `level: 0`. The site files of the two runs are identical (sorted md5 `0f6e30dc…` FreshRSS, `01a1704b…` Cacti). Sites are lines of `tmp/probe-sites.tsv`; "resolved" means the declaration was found, built-in or not.

| | FreshRSS | Cacti (dependencies absent) |
|---|---|---|
| Analysed files (`lists.sh`) | 641 (110,205 lines; libraries excluded as `phpstan.dist.neon`; `tests/` kept) | 459 (244,908 lines; `include/vendor`, `plugins`, `rector.php`, `tests` excluded as `.phpstan.neon`) |
| Wall, custom / level 0 | 17.8 s / 19.5 s | 59.3 s / 59.7 s |
| Peak RSS (`time -l`), custom / level 0 | 389 MB / 409 MB | 641 MB / 645 MB |
| Processes / TCP lines | 1 / 0 | 1 / 0 |
| Resolved call sites (func + method + static + new) | 17,694 (7,605 + 4,941 + 4,429 + 719) | 57,388 (55,000 + 1,344 + 815 + 229) |
| … of which built-in | 5,716 | 13,893 |
| Unresolved calls | 875 (727 static: PHPUnit's `TestCase` is absent; 75 method, 47 func, 26 new) | 640 (319 `new` of absent dependency classes, 195 method, 96 func, 30 static) |
| Files with a parse or internal error | **0** (JSON `errors: []`, no `phpstan.internal` or `phpstan.parse`) | **0** |
| Rule errors at level 0 | 884 in 42 files, 41 of them under `tests/` | 460 in 53 files |

The rule errors at level 0, by identifier:
- **FreshRSS:** `staticMethod.notFound` 708, `attribute.notFound` 68, `method.notFound` 45, `class.notFound` 41, `method.override` 21, `unset.possiblyHookedProperty` 1.
- **Cacti:** `class.notFound` 425, `method.notFound` 12, `class.noParent` 10, `includeOnce.fileNotFound` 6, `method.override` 2, `new.noConstructor` 2, `requireOnce.fileNotFound` 1, `interface.notFound` 1, `unset.possiblyHookedProperty` 1.

**Built-in sites by stub directory.**
- **FreshRSS:** standard 3,523, Core 655, PDO 414, date 319, pcre 218, json 157, dom 78, SPL 69, ctype 55, Reflection 52, session 34, curl 30, random 22, filter 21, hash 20, …
- **Cacti:** standard 9,526, Core 2,106, date 704, pcre 546, json 263, ldap 67, filter 65, SPL 58, sockets 53, pcntl 51, gd 49, …

`Result cache not used because only files were passed as analysed paths`. With explicit file lists, PHPStan neither reads nor writes a result cache. `tmpDir` holds only the DI container cache: 25 MB on Cacti, under `<RUN>/tmp/phpstan`, created 0755 inside the 0700 run directory. Nothing was created in `/tmp` or `/var/tmp`. The restart-ini files of the default runs (§1) were written inside their `<RUN>/tmp` and deleted.

### 8. Corpus `phpstan.neon` and `vendor/autoload.php` from an empty cwd with `-c`

**Neither is loaded.** The test ran on a canary copy of FreshRSS, `$S/canary/freshrss` (`setup-canary.sh`). The clone is untouched. The copy holds:
- `phpstan.neon`, `.phpstan.neon`, `phpstan.neon.dist` and FreshRSS's own `phpstan.dist.neon`, each with an `includes` entry and a `bootstrapFiles` entry that write a marker;
- `vendor/autoload.php` and `include/vendor/autoload.php`;
- a `composer.json` with `vendor-dir: include/vendor`, `autoload.files` and `config.platform.php: 7.0`;
- `vendor/phpstan/extension-installer/src/GeneratedConfig.php`;
- a symlink `lib/phpgt/zz-outside-link` → `$S/outside-canary` (class `OutsideCanary`), used from the analysed `p/canary-user.php`;
- a file named `p/%env.HOME%.php`.

Results (`q8.sh`, runs `q8-*`, all from an empty cwd with `-c`):
- **Markers:** none in `$S/canary-markers/` after either run, jailed or not. No `CANARY RAN` line, and no "Note: Using configuration file". `-vvv` printed "Discovered Composer project roots: None".
- **Config discovery.** In 2.3.5 it looks only in the cwd. `ComposerHelper::getComposerJsonPath` and `vendor/autoload.php` are also looked up in the cwd only, and the phar's third parent is searched for `autoload.php` (`bin/phpstan`). `findDiscoverableConfigFile` also tries `.phpstan.neon`, `.phpstan.neon.dist` and `.phpstan.dist.neon` (Cacti ships `.phpstan.neon`).
- **`%env.HOME%.php`.** It was refused by our emitter (`gen_neon: refused path …`, `run.sh` exit 2) before PHPStan started.
- **The symlink.** Unjailed (`q8-canary-obd0`), `scanDirectories` **followed it** out of the corpus: `new OutsideCanary()` and `->hello()` resolved to the outside class, `isBuiltin` no. Jailed (`q8-canary-obd1`), both were unresolved (`hasClass(OutsideCanary)=no`). Its file was read for symbols, not executed: there was no `outside` marker.

## Contradictions and gaps, by row

1. **C31 (and C28's amendment): our extension cannot be loaded through one `bootstrapFiles` entry in 2.3.5.**
   - `analyse` defers `bootstrapFiles` past container compilation, so a rule class they define is "not found" (§4).
   - What worked is `--autoload-file <absolute path of our bootstrap>` with no `bootstrapFiles`. Choosing it is Gate 3's or the user's call.
2. **C32: the ini does not stay "`-n` plus fixed `-d` flags" by default.**
   - PHPStan re-execs itself without `-n`, from a composed ini in `TMPDIR`, exported as `PHPRC`. It also forks a watchdog (§1).
   - The values we set survive. `-d phpstan.restarted=1` keeps the process as launched.
3. **C32 "in-process with no worker sockets": the flag is `--debug` or `disable_functions=proc_open`.**
   - `parallel.maximumNumberOfProcesses: 1` still spawns a worker and a TCP server (§3).
   - `--debug` rethrows internal errors, read in the code. That would conflict with C37's per-file `#count internal-error`. `disable_functions` does not have that effect.
4. **C31 and C34: a native-code path the rows do not name.**
   - PHPStan 2.3.5 loads `turbo-ext/macos-arm64/phpstan_turbo-8.5.so` (plus `phpstan_turbo_core.so`) from next to the phar. It does so through the restart (`-d extension=`) or through spawned workers. It probes for the file even when neither happens (`-vvv` warnings, §2).
   - C31's pre-launch check lists only `vendor/`, `autoload.php` and `composer.json`. `run.sh` also refuses a `turbo-ext/` there.
5. **C34: "the resolved declaration … its source file is a phpstorm-stubs file" cannot be read the same way for functions and classes.**
   - Built-in functions resolve to `NativeFunctionReflection`, which has no file. The stub file comes only from `PhpStormStubsMap` by name, or from the BetterReflection reflector, and that reflector returns a scanned polyfill instead (§4).
   - For classes, the reflection's file is reliable. The by-name map is wrong when the corpus declares the class.
   - A guarded polyfill of a built-in function is not reported as shadowed by PHPStan: it resolves to the built-in.
   - `isBuiltin()` is also true for PECL stubs (`apcu`), so C34's kept-extension table is required.
6. **C41 and C43: the stubs in the phar are `.stub` files.**
   - There are 560 `.stub` files under `vendor/jetbrains/phpstorm-stubs/`. The variable source is `superglobals/_superglobals.stub`, not `_superglobals.php`.
   - The phar holds 199 stub directories. `PhpStormStubsMap` references 197 of them; `meta` and `superglobals` are unreferenced.
   - red-team-1 F3 counted 202 directories (195 indexed) in the git tree through `gh api`. C43's table must say which set it covers.
7. **C41: the write set needs `AssignOp` and `Unset_` nodes.** `Scope::isInExpressionAssign()` is false for compound assignments and `unset` targets (§5).
8. **C44 does not say what `new Sub(…)` of a project subclass is.** PHPStan gives class `Minz_Pdo`, not built-in, with the constructor declared by `PDO::__construct` (§6).
9. **TPH1: the list of discoverable configs is longer.** 2.3.5 also discovers `.phpstan.neon`, `.phpstan.neon.dist` and `.phpstan.dist.neon`. C31's `-c` plus empty cwd covers them all (§8).
10. **C40: the GPG signature is not verified on this machine** (no `gpg`). Only the packet's claimed issuer fingerprint is recorded.

Confirmed as decided:
- C17 (the pinned binary and phar run);
- C21 (stubs `f690ff36…` inside the phar);
- C25 (`phpVersion` 80600 accepted; `fileExtensions [php, phtml]` analyses `.phtml`);
- C33 (`open_basedir` holds, measured on symlinks and include stats);
- C37 (no result cache with file lists; `tmpDir` per run; 0 error files on both corpora);
- C45 (every listed constant form resolves);
- C47 (2) (rule errors are separable from parse and internal errors);
- TPH1 (no corpus config or autoloader is loaded with `-c` and an empty cwd);
- TPH3 (without the jail, outside files are stat'ed and symlinks followed).
