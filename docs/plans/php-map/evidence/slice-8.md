# Slice 8: classified — group 8, request input and process

Status: implemented and witnessed (Witness of record, below). sf-implement
classified group 8 on 2026-11-20, on branch `php-map` from start commit `60dc6d0` (C141, the
user's GO on slice 7). The measured lines below are the witness of record's stage a, run after
fix round 1 (engineering's run beside them where it differs); stage b compared them with it.

## What was built

- **`maps/php.yaml`**: every one of group 8's 962 ids (`class-groups.tsv`, C97 (1)) is
  decided: **135 mapped, 827 excluded, 0 unreviewed** (134 and 828 before fix round 1, which
  mapped `session_reset`). Ids outside group 8 are unchanged: the
  five seed entries of groups 12 and 14 and the seed exclusion `standard.abs` (group 15) keep
  their `seed, provisional (C104)` markers. No id of group 9 is mapped (C104, C121).
  - The 8 seed ids in group 8 were re-decided and lost their marker (C104):
    `language.eval` sink/code-eval, `standard.exec` sink/process-exec (now also source/ipc),
    `language.backtick` sink/process-exec (now also source/ipc), `stream.php://input`,
    `superglobals.$_GET`, `$_POST`, `$_COOKIE` and `$_REQUEST` source/http-request. Each keeps
    the seed's label; the two exec forms gain source/ipc (judgement call 4).
  - `Core.die` is excluded, naming C139, so the generator is never asked to emit it.
  - The header comment now says the map is classified group by group, with the seed entries
    left in groups 9-15.
  - Exclusions: 318 lines, 259 exact ids and 59 globs. Every glob covers group-8 ids only:
    a scratch check (`check8.py`, below) walks each glob over the whole surface and refuses one
    reaching another group (it caught `standard.PS_UNRESERVE_PREFIX_*`, which also covered
    group-15 stubs, so those four are exact ids). Globs are whole-package remainders where the
    package is all group 8 (`filter.*`, `session.*`, `pcntl.*`, `posix.*`, `readline.*`,
    `phpdbg.*`, `apache.*`, `opcache.*`, `shmop.*`, `sysv*.*`, `com_dotnet.*`), or per-class
    member remainders (`Core.Exception.*`, `Reflection.ReflectionClass.*`, `FFI.FFI\CType.*`,
    …) where the package is shared or the class's members share a reason. No package glob sits
    beside a class glob of the same package, so the first match `fmt_map.py`'s order gives is
    the reason written for it.
- **Generated** by `make generate`: `rules/php/poi-{source,sink,config,entrypoint,sanitizer,crypto}.yaml`,
  `tests/php/generated/`, `coverage/php-coverage.json`.
- **Hand fixtures** (new): `tests/php/poi-source.php`, `poi-sink.php`, `poi-config.php` and
  `poi-entrypoint.php`, the shapes a PHP program writes group 8's names in, beside the
  generated fixtures (tdd lines below).
- **`docs/plans/php-map/evidence/witness-8.sh`** (new; Deviations 1).
- This file.

### Counts by package

| package | ids | mapped | excluded | mapped labels |
|---|---:|---:|---:|---|
| Reflection | 344 | 27 | 317 | sink/reflection 27 |
| Core | 220 | 7 | 213 | sink/code-eval 1 (`create_function`), sink/log-write 2 (`trigger_error`, `user_error`), sink/reflection 4 (`Closure` `fromCallable`, `bind`, `bindTo`, `call`) |
| standard | 75 | 23 | 52 | sink/process-exec 6 (3 also source/ipc), source/env 1, source/cli-arg 1, source/http-request 4, sink/code-eval 3, sink/reflection 6, config/header 1, entrypoint/event 1 |
| com_dotnet | 48 | 5 | 43 | sink/code-eval 2 (`COM`, `DOTNET`), sink/file-read 1, entrypoint/event 1, crypto/rng 1 |
| session | 44 | 5 | 39 | sink/deserialize 3 (`session_start`, `session_reset`, `session_decode`), config/cookie 1, crypto/rng 1 |
| FFI | 43 | 9 | 34 | sink/code-eval 2 (`cdef`, `load`), sink/reflection 7 |
| posix | 41 | 10 | 31 | config/permission 6, sink/file-write 2, sink/file-read 2 |
| pcntl | 33 | 6 | 27 | sink/process-exec 2, entrypoint/event 3, config/permission 1 |
| readline | 13 | 6 | 7 | source/ipc 4, sink/file-read 1, sink/file-write 1 |
| superglobals | 13 | 10 | 3 | source/http-request 6 (`$_SERVER` also source/env), source/env 1, source/cli-arg 1, source/network 1, sink/reflection 1 (`$GLOBALS`) |
| phpdbg | 11 | 0 | 11 | |
| apache | 10 | 2 | 8 | source/env 1 (`apache_getenv`), sink/code-eval 1 (`virtual`) |
| filter | 9 | 4 | 5 | source/http-request 2, sanitizer/allowlist 2 |
| sysvmsg | 9 | 3 | 6 | config/permission 2, `msg_receive` sink/deserialize and source/ipc |
| sysvshm | 9 | 2 | 7 | config/permission 1, `shm_get_var` sink/deserialize and source/ipc |
| opcache | 8 | 1 | 7 | sink/file-read 1 |
| language | 7 | 6 | 1 | sink/code-eval 5 (eval and the four includes, these with `skip_literal: [0]`), sink/process-exec and source/ipc 1 (backtick) |
| shmop | 7 | 2 | 5 | config/permission 1, source/ipc 1 |
| SPL | 6 | 4 | 2 | sink/code-eval 4 (`spl_autoload*`) |
| sysvsem | 6 | 1 | 5 | config/permission 1 |
| litespeed | 3 | 1 | 2 | source/http-request 1 |
| fpm | 2 | 0 | 2 | |
| stream | 1 | 1 | 0 | source/http-request 1 (`php://input`) |
| **total** | **962** | **135** | **827** | |

The 135 entries carry 142 labels (seven entries have two: `$_SERVER`, `exec`, `shell_exec`,
`system`, backtick, `shm_get_var`, `msg_receive`): sink 87 (reflection 45, code-eval 18,
process-exec 9, file-read 5, deserialize 5, file-write 3, log-write 2), source 32
(http-request 14, ipc 11, env 4, cli-arg 2, network 1), config 14 (permission 12, cookie 1,
header 1), entrypoint/event 5, sanitizer/allowlist 2, crypto/rng 2. (Counted from
`maps/php.yaml` by a scratch script over the entries whose id `class-groups.tsv` puts in group
8; the mapped and excluded columns come from the same script's walk of the surface with
`common.excluded_by`, and sum to 962.)

### Labels by family, with the precedent each follows

- **Process execution**: `exec`, `shell_exec`, `system`, `passthru`, `popen`, backtick
  sink/process-exec with shell semantics (`os.system`, python.yaml L1551); `proc_open`
  (`subprocess.Popen`, L2046, with `cwd`/`env` as steering args); `pcntl_exec` (`os.execv`,
  L1483); `pcntl_fork` (`os.fork`, L1489). Output-returning forms add source/ipc
  (`subprocess.check_output`, L2056). `escapeshellarg`/`escapeshellcmd` excluded
  (`shlex.quote`, L16621: no shell-escape facet). Lifecycle (`proc_close`, `pcntl_wait*`),
  priority and signals sent (`posix_kill`, `proc_terminate`) excluded (Python's `os.kill`,
  `os.nice`, `os.WEXITSTATUS`).
- **Environment and arguments**: `getenv`, `$_ENV`, `apache_getenv` source/env (`os.Getenv`,
  go.yaml L930); `$argv`, `getopt` source/cli-arg (`os.Args`, L910); `putenv`,
  `apache_setenv` excluded (`os.putenv`, python.yaml L15019).
- **Request input**: the superglobals, `php://input`, `getallheaders`,
  `apache_request_headers`, `litespeed_request_headers`, `request_parse_body`,
  `get_browser`, `filter_input(_array)` source/http-request (Go `net/http.Request`, Express
  `Request`). `$http_response_header` is source/network (rule response-is-network).
- **Dynamic code and loading**: `eval`, the four include constructs (with `skip_literal: [0]`,
  as `globalThis.require`, javascript.yaml L648), `create_function`, `assert`, `dl`,
  `set_include_path` and `spl_autoload*` (`sys.path`/`sys.path_hooks`), `FFI::cdef`/`load`
  (`ctypes.CDLL`), `COM`/`DOTNET`, `apache.virtual` sink/code-eval.
- **Reflection**: Java's split (`Class.getMethod`/`getDeclaredField` lookups,
  `Method.invoke`, `Field.set`, `setAccessible`, `newInstance` mapped; `Field.get` and the
  accessors excluded, java.yaml L2579/L2585). PHP's lookups are the `new ReflectionMethod`/
  `ReflectionProperty`/`ReflectionFunction`/`ReflectionClassConstant`/`ReflectionConstant`
  class points and `ReflectionClass::getMethod`/`getProperty`/`getConstant`/…; dispatch by a
  computed callable (`call_user_func*`, `forward_static_call*`, `Closure::fromCallable`),
  `extract`, `constant` and `$GLOBALS` reads follow `operator.methodcaller`, `setattr`,
  `getattr` and `globals()`. FFI's raw-memory calls follow `ctypes.cast`/`memmove`/
  `string_at`.
- **Signals and events**: `pcntl_signal`, `pcntl_sigwaitinfo`, `pcntl_sigtimedwait`,
  `sapi_windows_set_ctrl_handler`, `com_event_sink` entrypoint/event (`signal.signal`).
  Error, exception, shutdown and tick handlers excluded (`sys.excepthook`, `atexit.register`).
- **Credentials and isolation**: `posix_set{uid,euid,gid,egid}`, `posix_initgroups`,
  `posix_setrlimit`, `pcntl_unshare` config/permission (Python's `os.setuid`, …).
- **Session**: `session_start`, `session_reset` and `session_decode` sink/deserialize (shelve precedent),
  `session_set_cookie_params` config/cookie, `session_create_id` crypto/rng; `$_SESSION` and
  the rest excluded (judgement call 3).
- **IPC**: the System V creators config/permission (judgement call 18); `shmop_read` source/ipc;
  `shm_get_var` and `msg_receive` sink/deserialize and source/ipc (`multiprocessing.queues.Queue.get`,
  python.yaml L1388); IPC writes excluded (`Queue.put`, L14271).
- **Terminal**: `readline` and its history and buffer reads source/ipc, history file reads and
  writes sink/file-read and file-write (Python's `readline`).
- **Errors and logs**: `trigger_error`/`user_error` sink/log-write (`warnings.warn`); the
  Throwable family excluded (`java.lang.Throwable.*`, java.yaml L2451).
- **Introspection, types, strings, GC, attributes, interfaces and enums**: excluded with the
  Go/Python remainders' reasons. Interface and enum rows have no generator form (C127), so none
  is mapped.

Every Go, Python, Java and JavaScript line a note or reason cites (`<map>.yaml L<n>`) was
checked against the cited line by a scratch script (Checks run here).

## Measurements

### `make regress-php` (witness stage a: exit 0; real 110.21 s; load 5.38 / 9.76 / 11.59 before, `uptime` right after 7.88 / 9.15 / 11.10. Engineering's run: real 202.13 s, load 21.69 / 18.96 / 17.19 after)

`scan-results/php-map/w8/` (`w8-a.txt`, `php-regress.txt`, `php-load.txt`), 2026-11-20
10:08:01–10:09 CET, on the rules fix round 1's `make generate` wrote (860.04 s, exit 0).
Engineering's run (09:13–09:16, before fix round 1) and stage a's first run (09:25, 130.76 s,
`scan-results/php-map/w8-pre-fix1/`) gave the same recall and `source-sink` counts.

- FreshRSS: oracle 20.3 s, scan 7.0 s (engineering's run: 35.3 s, 29.5 s) (`768 findings, 9 errors`); engine errors 9, partial
  parse 9, as in slice 7. map 431/432, +overlay 431/432 (944 points, 92 over-matches: C133's 91
  `Minz_Pdo` overrides and the `PDO.PDO` class point, all seed entries of group 12, as in
  slice 7). The miss is `cli/CliOptionsParser.php:15`, `global $argv;` (Limits 2). Floor `0/0`
  and `0/0`; 1 phpcs marker with no listed code. `source-sink` map 5, +overlay 5.
- Cacti: oracle 60.1 s, scan 18.3 s (engineering's run: 94.0 s, 36.4 s) (`1538 findings, 0 errors`); engine errors 0, partial parse
  0. map 1453/1455, +overlay 1454/1455. The misses: `lib/database.php:1450` (`PDO.PDO.prepare`,
  map only, as in slice 5) and `lib/Console/Input/RawArgvInput.php:27`, `$argv ??= ...`
  (Limits 2). Over-matches: map 2, +overlay 3 (Findings 3). Floor `0/0` and `0/0`.
  `source-sink` map 81, +overlay 81.

- recall: freshrss map 431/432 99.8%
- recall: freshrss +overlay 431/432 99.8%
- recall: cacti map 1453/1455 99.9%
- recall: cacti +overlay 1454/1455 99.9%
- time: oracle freshrss 20.3 s, oracle cacti 60.1 s, scan freshrss 7.0 s, scan cacti 18.3 s, regress 110.21 s, load 7.88/9.15/11.10

No value is over half its limit (`ORACLE_SECONDS` 1,800; `SCAN_SECONDS` 1,800; Cacti's
`SCAN_SECONDS_cacti` 3,600), so no time watch is opened. Both +overlay lines are at or above
90.0%, so no recall watch is opened (C103). The scans grew from slice 7's 1.9 s and 7.9 s with
the rules (13 entries then, 139 now); the load is not comparable between the runs.

## Reads

Every +overlay `source-sink` function of both corpora, 5 and 81, keyed as the witness's reads
check keys them (`"\(.file):\(.function_line)"` and `.function` from
`scan-results/php-map/regress/<corpus>/source-sink-overlay.jsonl`); no earlier slice read any
(slice 7's lists were empty). Each was read at every point line and, where a variable reaches
the sink, back to where it is set (`scan-results/php-map/regress/` and `corpus/`; a scratch
script printed each function's point lines). The 42 `scripts/ss_*.php` files were checked by
`grep` to share one template (`if (!isset($called_by_script_server))`, `array_shift`,
`print call_user_func_array('ss_<name>', $_SERVER['argv'])`), and one was read in full.

- read: freshrss app/Controllers/updateController.php:101 gitPull — two literal `git` commands (`fetch --prune`, `reset --hard FETCH_HEAD`); the first's output is only checked through `$return`, not passed on. The co-location is exec's own source/ipc (judgement call 4); no input reaches a command
- read: freshrss app/Controllers/updateController.php:73 hasGitUpdate — literal `git fetch` then `git status -sb --porcelain remote`; the second's output is parsed for the ahead/behind state. Exec source/ipc only (judgement call 4); no input reaches a command
- read: freshrss app/Controllers/updateController.php:17 migrateToGitEdge — four literal `git` commands; the `symbolic-ref` output is compared with 'master'/'dev', never put into a command. Exec source/ipc only (judgement call 4)
- read: freshrss app/install.php:100 saveStep2 — installer step 2: `$_POST` database settings are type-checked and stored in the session; the sink is `include $customConfigPath`, a variable holding `DATA_PATH . '/config.custom.php'` (judgement call 5: a variable operand is a point even when it holds a fixed path). No request value reaches the include
- read: freshrss app/layout/layout.phtml:1 <file> — `$_SERVER['SCRIPT_NAME']` becomes a CSS class through `pathinfo(..., PATHINFO_FILENAME)`; `call_user_func($this->callbackBeforeFeeds, $this)` calls a closure `indexController.php:162` assigns, not a name (judgement call 10's cost). No flow
- read: cacti cactid.php:1 <file> — CLI daemon (`cli_check.php`): literal `pgrep -a php | grep cactid.php` to refuse a second instance, then `pcntl_fork()` to daemonize. No input reaches either
- read: cacti cli/audit_database.php:1058 create_tables — CLI: `shell_exec('which mysql')`'s output becomes the program of the `exec($cmd)` at 1171 unescaped (the defaults file is escaped). A real ipc-to-exec flow, decided by `PATH`, not by a user
- read: cacti cli/audit_database.php:232 upgrade_database — CLI: literal `php .../upgrade_database.php --debug`; `require_once($plugin . '/setup.php')` over `glob(CACTI_PATH_PLUGINS . '/*')` directories that `plugin_installed()` accepts; the plugin name and version reach the 336 `exec` unescaped. Admin-installed plugin directories, no request input
- read: cacti cli/batchgapfix.php:1 <file> — CLI (`cli_check.php`): `$_SERVER['argv']` options; the 447 command is a `sprintf` whose every argument goes through `cacti_escapeshellarg`/`cacti_escapeshellcmd`
- read: cacti cli/float_rrdfiles.php:341 float_rrdfile — CLI: `rrdtool dump` of `cacti_escapeshellarg($rrd_path)`, then `rrdtool restore -f` of an escaped temp file onto the escaped path (lines 520-524). Exec source/ipc only (judgement call 4)
- read: cacti cli/push_out_hosts.php:1 <file> — CLI (`cli_check.php`), deprecated wrapper: `implode(' ', $_SERVER['argv'])` goes unescaped into `passthru(... rebuild_poller_cache.php $parameters)`. argv reaches a shell command, but only for a local caller who already runs commands
- read: cacti cli/remove_broken_graphs.php:1 <file> — CLI: argv options; the sink is a literal `shell_exec('stty size')` for the terminal width. No flow
- read: cacti cli/splice_rrd.php:1 <file> — CLI (`cli_check.php`): `--oldrrd`/`--newrrd` from argv reach `rrdtool dump` through `cacti_escapeshellarg`, the binary through `cacti_escapeshellcmd`
- read: cacti cli/update_heartbeat.php:1 <file> — CLI: argv options; the 288 command is `rrdtool tune` with every part escaped (`cacti_escapeshellcmd`/`cacti_escapeshellarg`)
- read: cacti cli/upgrade_database.php:1 <file> — CLI: `include($upgrade_file)` and `call_user_func($upgrade_function)` are built from the keys of `$cacti_version_codes`, Cacti's own version table, with `.` replaced by `_`; argv only sets options. No input picks the file or function
- read: cacti cmd.php:1 <file> — CLI poller (`cli_check.php`): `--poller=<value>` from argv goes unescaped into the `proc_open` command line that starts `script_server.php`, beside the unescaped `path_php_binary` option. A local caller's argv only
- read: cacti cmd_realtime.php:1 <file> — CLI: `$_SERVER['argv'][1]` reaches `proc_open` through `cacti_escapeshellarg($poller_id)`; argv 2 and 3 are cast with `(int)` and refused unless above 0 (lines 44-60), and do not reach the command
- read: cacti include/csrf.php:397 csrf_error_callback — CSRF timeout handler: `$GLOBALS['auth_json']`/`['is_request_ajax']` are literal-key reads (judgement call 9's cost); `$_SERVER['REQUEST_URI']` goes through `validate_redirect_url(..., 'index.php')` before the `Location` header. No sink is fed by the source
- read: cacti include/global.php:1 <file> — read; finding withheld pending disclosure.
- read: cacti include/session.php:80 cacti_db_session_write — the session save handler's `write`: `session_decode($data)` decodes the payload PHP itself just serialized from this request's `$_SESSION`, only when no user id is set; `HTTP_USER_AGENT` is stored with the row through `db_execute_prepared`. The bytes are the program's own (judgement call 3's cost)
- read: cacti lib/cacti_dispatch.php:49 cacti_dispatch — the action dispatcher: the action (a project request getter) must match `[A-Za-z0-9_-]` and be a key of the caller's fixed `$actions` table; `REQUEST_METHOD` is checked against the entry's method; `call_user_func` runs the entry's own `object_acl` and `callback`. The request picks among the program's callables, an allowlist
- read: cacti lib/database.php:46 db_connect_real — `constant($found_rows_const)` reads a fixed constant name chosen by PHP version (`Pdo\Mysql::ATTR_FOUND_ROWS`); `getenv('CACTI_TEST_BOOTSTRAP')` gates a test-only schema skip, behind `PHP_TESTING`; the PDO points are the seed's. No flow
- read: cacti lib/database.php:2728 db_dump_data — `mysqldump` command lines: the database, user, password, tables and output file go through `cacti_escapeshellarg`, but other credential pairs (`host`, `port`, …) and `$options` are appended unescaped (lines 2747-2763). Both callers pass `[]` and a literal option (`cli/audit_database.php:1277`, an integration test), and the outputs are only checked. Exec source/ipc only (judgement call 4)
- read: cacti lib/functions.php:10900 detect_cpu_cores — five literal CPU-count commands (`powershell`, `sysctl`, `nproc`); outputs parsed as integers. Exec source/ipc only
- read: cacti lib/functions.php:9219 get_installed_rrdtool_version — `rrdtool -v` with the admin-set `path_rrdtool` through `cacti_escapeshellcmd`; output parsed for a version. Exec source/ipc only
- read: cacti lib/functions.php:9603 get_running_user — literal `id -nu`; `getenv('USERNAME')`/`getenv('USER')` are fallbacks for the running user's name. No flow into the command
- read: cacti lib/functions.php:8553 posix_kill — Cacti's Windows polyfill of `posix_kill` (defined when the extension is absent): `$pid` is an `int` parameter interpolated into `powershell` `Get-Process`/`Stop-Process`. Exec source/ipc only; the int type stops injection
- read: cacti lib/functions.php:2733 test_data_source — data-source test: `shell_exec($script_path)` runs the data input method's command line built by `get_full_test_script_path()` from database templates and host fields; the php form escapes the binary only. The only sources are exec outputs (judgement call 4); the command's inputs are stored configuration, outside this function
- read: cacti lib/installer.php:926 setPaths — installer binary checks: the path the installer saved goes through `cacti_escapeshellcmd` with fixed arguments (`cli_test.php` and a random int, `--version`). Exec source/ipc only
- read: cacti lib/ping.php:125 ping_icmp — ICMP ping by OS: the host name goes through `cacti_escapeshellarg_cmd`, timeouts and retries are numbers, the pattern is fixed per branch. Exec source/ipc only (judgement call 4)
- read: cacti lib/poller.php:306 exec_background — `exec_background($filename, $args)`: the file must exist; it is escaped with `cacti_escapeshellarg` on POSIX and `cacti_escapeshellcmd` on Windows unless `file_escaped()` says it already is; array args are escaped per item, string args taken as given, and `redirect_args` bypass escaping by design (its comment). A wrapper whose inputs are its callers'
- read: cacti lib/poller.php:245 exec_poll_php — read; finding withheld pending disclosure.
- read: cacti lib/poller.php:465 exec_with_timeout — `exec_with_timeout($cmd, ...)`: `shell_exec('which setsid 2>/dev/null')`'s output is only tested against `''` (lines 479-483); when set, the fixed prefix `'setsid -- '` goes before the caller's command in `proc_open('exec ' . ...)`. No exec output reaches the command; the co-location is judgement call 4's cost
- read: cacti lib/rrd.php:116 __rrd_init — `getenv('LANG')` is saved to restore later; `proc_open([$path, '-'], ..., ['bypass_shell' => true])` starts the admin-set rrdtool with an argv array, no shell. No flow
- read: cacti lib/rrd.php:3965 rrdtool_function_theme_font_options — `include($rrdtheme)` of `include/themes/<theme>/rrdtheme.php` with the theme through `cacti_validate_theme()`; `$_COOKIE['CactiColorMode']` must be one of three literals before it names a variable-variable (`${$themecolors}`). An allowlisted cookie, no flow into the include
- read: cacti lib/utility.php:1543 utilities_get_mysql_recommendations — MySQL tuning page: `getenv('NUMBER_OF_PROCESSORS')` on Windows, else `system('nproc')`, a literal command. `system` also prints its output, so the CPU count lands in the page's HTML before the table, a stray output and no defect (C121 leaves `system`'s output write unlabelled)
- read: cacti lib/utility.php:2231 utilities_get_system_memory — literal `wmic os get ...` and `/usr/bin/free`; outputs parsed into memory figures. Exec source/ipc only
- read: cacti link.php:1 <file> — `HTTP_REFERER` stored after `validate_redirect_url`; `require_once($file)` only after `realpath()` under `include/content` and a `str_starts_with($basepath . DIRECTORY_SEPARATOR)` check, the file named by the link's stored `contentfile`, an admin setting. The source does not reach the include
- read: cacti poller_realtime.php:1 <file> — CLI: `--graph`/`--interval` cast with `intval`, `--poller_id` through `cacti_escapeshellarg`, the binary through `cacti_escapeshellcmd`, into `shell_exec`
- read: cacti script_server.php:1 <file> — the PHP script server (CLI): argv and `getopt` pick the mode; the include file and function come from STDIN lines (not a mapped source: group 10), and are gated by `realpath()` under the allowed roots and a `ReflectionFunction` check that refuses PHP internals before the call. The map's points sit on the guard; the `TASKLIST` exec takes an `intval` pid
- read: cacti scripts/ss_apache_stats.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_apache_stats', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_aruba_instant_ap.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_aruba_instant_ap', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_aruba_instant_client.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_aruba_instant_client', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_aruba_oscx_6x00.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_aruba_oscx_6x00', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_count_oids.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_count_oids', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_cpoller.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_cpoller', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_entity_sensor.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_entity_sensor', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_esxi_vhosts.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_esxi_vhosts', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_f5_cpu.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_f5_cpu', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_fortigate_ips.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_fortigate_ips', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_fortigate_ipsec.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_fortigate_ipsec', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_fortigate_virus.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_fortigate_virus', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_fping.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_fping', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_gexport.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_gexport', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_host_cpu.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_host_cpu', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_host_disk.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_host_disk', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_hstats.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_hstats', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_juniper_operating.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_juniper_operating', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_mikrotik_cpu.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_mikrotik_cpu', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_mikrotik_disk.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_mikrotik_disk', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_mikrotik_health.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_mikrotik_health', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_mikrotik_interfaces.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_mikrotik_interfaces', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_mikrotik_mem.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_mikrotik_mem', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_mikrotik_procs.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_mikrotik_procs', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_mikrotik_qcount.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_mikrotik_qcount', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_mikrotik_qtrees.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_mikrotik_qtrees', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_mikrotik_queues.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_mikrotik_queues', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_mikrotik_qusers.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_mikrotik_qusers', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_mikrotik_snmpget.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_mikrotik_snmpget', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_mikrotik_trees.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_mikrotik_trees', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_mikrotik_uptime.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_mikrotik_uptime', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_mikrotik_users.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_mikrotik_users', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_mikrotik_wapcount.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_mikrotik_wapcount', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_mikrotik_wireless_reg.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_mikrotik_wireless_reg', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_mikrotik_wrcount.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_mikrotik_wrcount', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_multicpu_avg.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_multicpu_avg', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_net_snmp_disk_bytes.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_net_snmp_disk_bytes', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_net_snmp_disk_io.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_net_snmp_disk_io', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_netsnmp_lmsensors.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_netsnmp_lmsensors', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_nimble_alletra_total.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_nimble_alletra_total', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_nimble_alletra_volumes.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_nimble_alletra_volumes', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti scripts/ss_webseer.php:1 <file> — CLI script-server script (`cli_check.php`; `scripts/.htaccess` denies all): `array_shift($_SERVER['argv'])`, then `print call_user_func_array('ss_webseer', $_SERVER['argv'])` with a literal function name. One of 42 files on this template (checked by grep); the co-location is judgement calls 2 and 10's cost, argv as http-request/env and a literal callable
- read: cacti snmpagent_mibcache.php:1 <file> — `popen`/`exec` of the escaped `path_php_binary` with a literal escaped script name; the exec's output is discarded (`> /dev/null &`). No flow
- read: cacti snmpagent_persist.php:1 <file> — literal `ps -ef | grep ... snmpagent_mibcache.php` to test for a running child, then `popen`/`exec` of the escaped php binary and a literal script. No flow
- read: cacti support.php:2009 show_tech_environment — support page: `shell_exec` of the escaped `path_php_binary` with `cli_check.php extensions`, and of each admin-set binary (`cacti_escapeshellarg($path)`) with a fixed version flag; outputs shown. Exec source/ipc only
- read: cacti support.php:1282 show_tech_summary — support summary: escaped admin-set binaries (`path_rrdtool`, `snmpget`, `path_spine`) run for their versions; `$_SERVER['SERVER_SOFTWARE']` is only printed. No source reaches a command

## Findings

1. **No source-sink function shows a request value reaching a sink.** Of the 86 functions, the
   42 script-server scripts alone are nearly half the list. In 21 (FreshRSS 3, Cacti 18) every
   source is an exec call's own source/ipc, met by a second exec (judgement call 4); in 52
   (Cacti) every `$_SERVER` source reads `argv` or `argc`, labelled http-request and env
   (judgement call 2). (Both counted by a scratch script over `source-sink-overlay.jsonl` and
   the source lines.) Where a
   request value meets a sink in one function, it is allowlisted first: Cacti's dispatcher
   (`lib/cacti_dispatch.php:49`), the theme cookie (`lib/rrd.php:3965`), `link.php`'s content
   file. Cacti's script server gates its STDIN-chosen include and function with `realpath()`
   roots and a `ReflectionFunction::isInternal()` refusal, and the map's points sit on that
   guard (`script_server.php:337`, `:353`).
2. **Real flows the reads found, none a defect.** `which mysql`'s output becomes the program
   of the next command unescaped (`cli/audit_database.php:1133`→`:1171`): decided by `PATH`.
   (`lib/poller.php:479`'s `which setsid` output is only tested against `''`; the prefix it
   enables is the fixed `'setsid -- '`, so no output reaches a command there. Engineering's
   first read said otherwise; the label review corrected it, fix round 1.) CLI argv reaches a
   shell unescaped in `cli/push_out_hosts.php:50` and `cmd.php:343` (`--poller`): a local
   caller only. `lib/database.php:2728`'s `db_dump_data` appends credential pairs other than
   user and password, and `$options`, unescaped; both callers pass none. `lib/utility.php:2113`'s `system('nproc')` prints the CPU count into the page,
   `system`'s output write, which C121 leaves unlabelled.
3. **Two engine representations give points with the wrong meaning** (Cacti: map 2,
   +overlay 2 of the 3 over-matches). Probes in `scratchpad/probe8/` (re-created in fix round 1;
   `cuf.yaml` holds the two generated rules, run with `opengrep scan --json`):
   - **`(expr)(args)` is a `call_user_func` point when the file's text holds
     `call_user_func`.** `function f($o) { $a = ($o->m)(1); }` alone gives no point (v1), nor
     with `$g(2)` beside it (v2) or at top level (`q.php`), nor a Closure-typed property call
     `($this->mailer)($x)` in a class (`r.php`); the label review's probes, without that text,
     also gave none. The same call gives a point, spanning only the callee `($o->m)`, once the
     file holds `call_user_func(...)` (v3, v5, v6) or `call_user_func_array(...)` (v8), and
     not beside another function's call (v7). So the engine represents a parenthesized-callee
     call as a `call_user_func` call, and the literal rule's text prefilter decides whether it is
     seen. Cacti's `lib/CactiEmailChannel.php:66`, `($this->mailer)(...)`, sits in a file whose
     line 35 holds `call_user_func_array('mailer', …)`.
   - **The first-class callable syntax is a `Closure::fromCallable` point**: `strlen(...)`,
     `self::x(...)` and `$o->y(...)` (`p.php`), also with no `fromCallable` text in the file
     (v4). Cacti's `lib/CactiMd5FileFinder.php:65`, `self::compareManifestPaths(...)`.
   - Both are **wrong-meaning points**: judgement call 10 labels a callable because it names its
     callee by a computed string or array, and here the callee is a held closure or a name fixed
     in the source. `$g(2)` gives neither point. A fix is a `pattern-not` in `build/lang/php.py`,
     outside this slice (Limits 1).
4. **`$argv` inside a function is not the CLI's argv unless declared `global`.** PHP defines
   `$argv` in the global scope only. Cacti's `RawArgvInput::__construct(?array $argv = null)`
   names a parameter `$argv` (defaulting to `$_SERVER['argv']`), and both the oracle and the map
   count its uses (lines 29, 31) as `superglobals.$argv`. The value is the CLI's argv when
   defaulted, so the label holds here, but a parameter or local of that name gets the label
   whatever it holds (Limits 2).
5. **Group 8's labels reach the corpora unevenly.** Of the 135 mapped ids, 45 have oracle
   sites outside test files on either corpus and 90 have none (the `oracle` column of
   `php.recall-overlay.txt`, by a scratch script). The 90 are all of FFI (9), COM/DOTNET (5),
   readline (6), System V `sysvmsg`/`sysvshm`/`sysvsem` (6), `apache`, `litespeed` and
   `opcache` (4), 26 of Reflection's 27 (only `ReflectionFunction`, 1 Cacti site), 9 of posix's
   10 (only `posix_seteuid`, 2), 4 of pcntl's 6, the backtick operator, `create_function`,
   `dl`, `session_create_id`, `session_reset` and others. FreshRSS's Reflection use is in its tests, which the
   oracle sets apart (453 test-file sites).
6. **Withheld pending disclosure.** Findings in Cacti `exec_poll_php` (`lib/poller.php`) and
   `include/global.php`; their notes are kept privately until the project has them.


### Judgement calls

Each is kept as classified until the user confirms it (C120's per-slice confirmation, as Express
C95-C98). The cost names what a query loses or gains.

1. **The existence checks and type queries are excluded, though autoload runs code.** Given a
   class-name string, these run the registered autoloaders on an unknown name, so a computed
   name picks which loader runs (measured with the pinned PHP 8.5.12 and
   `docs/plans/php-map/evidence/autoload-8/probe.php`, fix round 1): `class_exists`, `interface_exists`,
   `trait_exists`, `enum_exists`, `method_exists`, `property_exists`, `is_a` with
   `allow_string`, `is_subclass_of`, `get_class_methods`, `get_parent_class`,
   `get_class_vars`, `class_alias`, `defined('C::X')`, and `new` of `ReflectionClass`,
   `ReflectionEnum`, `ReflectionEnumUnitCase`, `ReflectionEnumBackedCase` and
   `ReflectionParameter` (all excluded; `is_a` without `allow_string` ran no loader;
   `get_object_vars` and `new ReflectionObject` take an object by signature, so cannot
   autoload; their probe rows are placeholders that call nothing, so they were not probed). Each exclusion's reason cites this call. The map
   labels the loader instead: `spl_autoload_register`, `spl_autoload`, `spl_autoload_call` and
   `spl_autoload_extensions` sink/code-eval. Java maps `Class.forName` (java.yaml L326), and the
   mapped by-name lookups here autoload too (`new ReflectionMethod`, `constant('C::X')` and
   `call_user_func('C::m')` ran the loader, `docs/plans/php-map/evidence/autoload-8/probe2.php`). Cost: `class_exists($_GET['c'])` gives no sink point at the call; the loader's
   registration, usually in a bootstrap file, is a different function.
2. **`$_SERVER` carries source/http-request and source/env.** Its keys mix the request
   (headers, `REQUEST_URI`, `PHP_SELF`, `QUERY_STRING`) with the environment (every variable
   under the CLI, and FPM's parameters). The form cannot tell keys apart. Cost: every
   `$_SERVER['SCRIPT_FILENAME']` or `['REQUEST_TIME']` read is two source points, and
   `source ∩ sink` lists functions whose only source is a server setting. `$_SERVER['argv']` is
   not labelled cli-arg (`$argv` is).
3. **`$_SESSION` is excluded; `session_start`, `session_reset` and `session_decode` are
   sink/deserialize.** The values are the program's own stored state; the decode of the stored
   bytes, objects included, is at `session_start`, and again at `session_reset`, which re-reads
   the same stored bytes (the shelve precedent, python.yaml L1832; `session_reset` was excluded
   until fix round 1, with a reason that contradicted `session_start`'s). `session_id` (whose
   setter with input is session fixation) and `session_regenerate_id` are excluded: no facet
   names fixation. Cost: no point marks a read of the session, so a function that trusts
   `$_SESSION['user']` for an access decision shows nothing at that read (see also call 24).
4. **The exec family's output is source/ipc.** `exec`, `shell_exec`, `system` and the backtick
   operator return the child's output, labelled as `subprocess.check_output` (python.yaml
   L2056); `passthru` and `popen` return none (popen's pipe is read with group 10's stream
   functions). Cost: each of these calls is now a source and a sink at one line;
   `source ∩ sink` does not join a point with itself (same line, same api), but a function with
   two exec calls is listed, which is the second command consuming the first's output.
5. **The four include constructs are sink/code-eval with `skip_literal: [0]`.** A literal,
   `__DIR__`, a constant or `dirname(...)` joined by `.` names the program's own file and gets
   no point (C42, C61); a variable, another call or a static call does. Cost: an include of a
   project constant set from configuration (`PLUGIN_DIR . 'x.php'`) gives no point, while
   `include $file` with `$file` from a fixed list does.
6. **`exit` (construct and 8.4 function) and `die` are excluded.** They end the script; the
   string form prints, an output effect C121 leaves to slice 9's echo/print decision. `Core.die`
   names C139 (the generator refuses it).
7. **`get_browser` is source/http-request.** With no argument it parses the current request's
   `User-Agent`. Cost: a call with a literal agent string is a point.
8. **`assert` is sink/code-eval.** Through 7.4 a string assertion is eval'd; on 8.x every
   `assert` call is still a point. Cost: on 8.x code each assertion is a code-eval point that
   evaluates nothing dynamic.
9. **`$GLOBALS` is sink/reflection on reads.** `$GLOBALS[$k]` reads a global by a computed
   name (`builtins.globals`); writes get no point (the variable form matches reads only). Cost:
   a literal key (`$GLOBALS['config']`) is a point too, and the 8.0-era write-through
   (`$GLOBALS[$k] = $v`, refused from 8.1) has none.
10. **Callables are sink/reflection.** `call_user_func(_array)`, `forward_static_call(_array)`
    and `Closure::fromCallable` call a function or method a string or array names
    (`operator.methodcaller`, python.yaml L1452; `reflect.Value.Call`, go.yaml L1016). This
    departs from JS, which excludes `Function.prototype.call/apply` (javascript.yaml L1727):
    there the callee is a held function value, here it is a name. Cost: a literal callable
    (`call_user_func('trim', $x)`) is a point.
11. **`escapeshellarg` and `escapeshellcmd` are excluded.** They are the sanitizers of
    sink/process-exec, but `schema/roles.yaml`'s sanitizer facets have no shell-escape facet
    (Python's `shlex.quote`, L16621, is excluded for the same reason) and the vocabulary is
    closed. Cost: `sink − sanitizer` cannot tell an escaped command from an unescaped one.
12. **`set_time_limit` is config/header; `ini_set` is excluded.** `set_time_limit` is a
    server limit, as Go's `TimeoutHandler` (go.yaml L797). `ini_set`'s effect depends on the
    directive named (`session.cookie_secure`, `display_errors`, `open_basedir`,
    `allow_url_include`), so no one facet fits (Java's `System.setProperty`, java.yaml L2384).
    Cost: `ini_set('display_errors', '1')` and `ini_set('session.cookie_httponly', 0)` give no
    point; options-literal-like keys are a known gap in every map (JavaScript (c)).
13. **`filter_var(_array)` is sanitizer/allowlist whatever the filter.** `FILTER_VALIDATE_*`
    is an allowlist check; `FILTER_SANITIZE_*` strips characters, and `FILTER_DEFAULT`/
    `FILTER_UNSAFE_RAW` does nothing. The form cannot read the filter constant. Cost:
    `filter_var($x, FILTER_UNSAFE_RAW)` counts as a sanitizer and can hide a function from
    `sink − sanitizer`.
14. **`readline_info` and `readline_callback_handler_install` are source/ipc.** The first can
    return the line being typed; the second's callback receives each line typed.
15. **phpdbg is excluded whole.** Its functions exist only under the phpdbg SAPI, a developer's
    console; Python maps `pdb.set_trace` (L1609), because there a debugger can open in a served
    process. Cost: a `phpdbg_*` call left in production code, which fails outside phpdbg, gives
    no point.
16. **`apache.virtual` is sink/code-eval.** It runs an Apache sub-request in-process, a PHP
    file, CGI or SSI, and includes the output; no connection is made, so it is not
    net-outbound.
17. **`opcache_compile_file` is sink/file-read, departing from its precedent.** It reads and
    compiles a PHP file without running it; later includes use the cached code. Its precedent
    `py_compile.compile` (python.yaml L1699) is sink/file-write, because it writes a `.pyc`
    file. opcache keeps the code in shared memory and writes no file unless
    `opcache.file_cache` is set, so the read of the named path is the effect labelled. Cost: a
    `file-write` query does not list it, and a path from input that poisons a later include
    (under `opcache.file_cache`) is labelled as a read.
18. **The System V creators are config/permission on their mode argument.** `shmop_open`,
    `shm_attach`, `msg_get_queue`, `sem_get` (0666 by default for the last three) and
    `msg_set_queue` set who on the host may read and write the object. Python labels
    `SharedMemory` sink/file-write (L1399), a named `/dev/shm` object; System V objects have
    an integer key, no path. Cost: `shmop_open(..., 'c', 0644, ...)` is a config point, not a
    write; the IPC writes (`shmop_write`, `shm_put_var`, `msg_send`) are excluded, as Python's
    `Queue.put`.
19. **FFI's raw-memory calls are sink/reflection, `FFI::free` and `memcmp` included.** `cast`,
    `addr`, `memcpy`, `memset`, `string` follow `ctypes`; `free` (double free) and `memcmp`
    (an unchecked read) are labelled for the same unchecked access. `FFI::new` is excluded
    (`create_string_buffer`).
20. **`COM` and `DOTNET` are sink/code-eval; `com_get_active_object` is excluded.** Creating a
    component by ProgID runs its code (WScript.Shell, then `->Run`); a member call on a
    component has no surface id, so the creation is the only point. Attaching to an already
    running instance loads nothing. Cost: `$shell->Run($cmd)` is not a process-exec point.
21. **`Closure::bind`, `bindTo` and `call` are sink/reflection.** Binding a closure to another
    class's scope reaches its private members, as Java's `setAccessible` (java.yaml L506). Cost:
    a framework's routine use (binding a route closure to a controller) is a point.
22. **`BackedEnum::from` and `tryFrom` are excluded.** They are allowlists in effect, but are
    called as `Suit::from($v)` on the program's own enum, which no generator form reaches
    (C127: interfaces and enums have no form). Cost: an enum-backed allowlist gives no
    sanitizer point.
23. **The Reflection lookups are the constructors.** `new ReflectionMethod`, `ReflectionProperty`,
    `ReflectionFunction`, `ReflectionClassConstant` and `ReflectionConstant` are sink/reflection
    (a lookup by name, as Java's `Class.getMethod`, L330); `new ReflectionClass` is excluded,
    since the class's own effects (instantiation, member lookup by name) are mapped on its
    methods. The read accessors (`getValue`, `getRawValue`) are excluded, as Java's `Field.get*`
    (java.yaml L2579). Cost: one reflective call is two points, the lookup and the
    invoke or setValue, often in different functions; a `ReflectionClass::getMethods()` loop
    that then invokes is a point only at the invoke.
24. **`session_start`, `session_reset` and `session_decode` take only the sink half of their
    precedent** (label review, fix round 1; not changed, the user's call). `shelve.Shelf.get`
    (python.yaml L1832), like `json.loads` (L1134), `pickle.loads` (L1618) and
    `encoding/gob.Decoder.Decode` (go.yaml L325), also carries source/deserialized. With `$_SESSION` excluded (call 3), no source marks decoded
    session values. Cost: `source ∩ sink` never joins a decoded session value with a sink in the
    same function, and a `deserialized` query finds no PHP session.
25. **`session_cache_limiter` is excluded** (label review, fix round 1). `session_cache_limiter('public')`
    makes session pages storable by shared caches, a candidate for config/header; its reason
    calls it a caching policy. Cost: a session page cached for every user gives no config point.
26. **`session_save_path` is excluded, while the same kind of setting is mapped elsewhere**
    (label review, fix round 1). It decides where the bytes `session_start` decodes come from
    (a shared `/tmp`, another tenant's directory), as `set_include_path` and
    `spl_autoload_extensions` decide which files run and are mapped sink/code-eval. Its reason
    cited call 3, which never discussed it; it now cites this call. Cost: a save path from
    configuration or input gives no point beside the decode it feeds.
27. **`filter_input(INPUT_ENV | INPUT_SERVER, …)` is source/http-request only** (label review,
    fix round 1), while `$_SERVER` carries both http-request and env (call 2). The form cannot
    read the input-type constant. Cost: an env query misses `filter_input(INPUT_ENV, 'HOME')`.
28. **`session_start($options)` has no config/cookie label** (label review, fix round 1). Its
    options array can set `cookie_secure`, `cookie_httponly` and `cookie_samesite`, as
    `session_set_cookie_params` (mapped config/cookie) does. Cost: a cookie-attribute query
    misses session cookies configured at `session_start`; options-literal keys are a known gap
    of every map (call 12).
29. **Call 2's cost, in numbers** (label review, fix round 1). In 52 of the 86 source-sink
    functions every `$_SERVER` source reads `argv` or `argc`, labelled http-request and env
    (Findings 1). A `cli-arg ∩ process-exec` query misses Cacti's argv-to-shell scripts
    (`cli/push_out_hosts.php:50`, `cmd.php:343`), and `http-request ∩ process-exec` lists them
    as if they were request-driven.

## Limits

1. **Engine representations** (Findings 3): a parenthesized-callee call `(expr)(...)` is a
   `call_user_func` point in a file whose text holds `call_user_func`, and the first-class
   callable `f(...)` is a `Closure::fromCallable` point; both are wrong-meaning points. Measured
   on Cacti: 1 site each, 2 of the 3 +overlay over-matches. A generator fix belongs to
   `build/lang/php.py` (outside row 8).
2. **`$argv` is matched by name** (Findings 4): a parameter or local named `$argv` gets
   source/cli-arg; `global $argv;` (FreshRSS `cli/CliOptionsParser.php:15`) and a compound
   assignment (`$argv ??= …`, Cacti `RawArgvInput.php:27`) are oracle sites the read-only form
   does not match (C41). Each corpus misses 1 site.
3. **`$GLOBALS` writes have no point** (judgement call 9): the variable form matches reads only
   (C41, C63), so `$GLOBALS[$k] = $v` before 8.1 is unseen.
4. **What recall cannot see.** 90 of the 135 mapped ids have no oracle site on either corpus
   (Findings 5): FFI, COM/DOTNET, readline, System V messages, shared variables and semaphores,
   the Apache, LiteSpeed and opcache functions, Reflection but `new ReflectionFunction`, the
   posix calls but `posix_seteuid`, `pcntl_exec`, the backtick operator, `create_function`,
   `dl`. Their labels are checked by the generated and hand fixtures only.

5. **Member calls on a COM component have no surface id** (judgement call 20):
   `$shell->Run($cmd)` is not a process-exec point; only `new COM(...)` is.
6. **Options and directives decide effects the map cannot read**: `ini_set`'s directive
   (judgement call 12), `filter_var`'s filter constant (judgement call 13), and
   `session_set_cookie_params`'s array keys are one point each whatever they say.
7. **Exclusion globs.** 59 globs; each covers group-8 ids only, checked by a scratch script over
   the whole surface (Deviations 2). A later slice that adds an id to a globbed package
   (a new PHP release's `posix_*`) inherits the glob's reason without review; `as_of: php8.6`
   bounds that by the `since` column (common.excluded_by).

## Deviations

1. **`witness-8.sh`** (new, outside row 8's file list): the witness of record in two stages, as
   `witness-5.sh` and `witness-7.sh`. Stage a runs the timed `make regress-php` and `uptime`;
   stage b runs step (1)'s checks with N=8, the regress lines, the recall watch and reads check,
   the `### Judgement calls` heading check, the immutability check, `make check`, and the
   immutability check again.
2. **Exclusion globs** (the plan neither asks for nor forbids them): used only where every id a
   glob covers is in group 8, so no later slice's id is decided here. A scratch script walked
   every glob over the surface with `common.glob_covers` and refused one reaching another group
   (it caught `standard.PS_UNRESERVE_PREFIX_*`, now four exact ids). `fmt_map.py` sorts exact
   ids before globs per package; no package glob sits beside a class glob of its package, so
   the reason each id gets is the one written for it.
3. **`04-slices.md` is not edited.** Row 8 lists it for the C-row recording the user's answer
   on the slice before (C120): that answer is C141, already committed in `a294a66`. The user's
   answer on this slice's judgement calls is recorded after its presentation.
4. **`evidence/autoload-8/`** (new, outside row 8's file list): the two autoload probes
   (`probe.php`, `probe2.php`) and their outputs (`probe.out`, `probe2.out`) that judgement
   call 1 and 14 exclusion reasons cite, moved there from the scratchpad after the re-check
   (Reviews).

## Fix round 1

The independent label review (C102) returned FIX FIRST: 1 Major, 5 Minor; the labels held.

1. **Major: hand-fixture negatives that could not fail.** The `// ok:` lines that named a rule
   on a call to another function (`poi-sink.php` exec on `escapeshellarg`, setValue on
   `getValue`, newInstanceArgs on `getShortName`; `poi-source.php` exec on `passthru` and
   `$argv` on `$argc`; `poi-entrypoint.php` pcntl_signal on `register_shutdown_function`;
   `poi-config.php` set_time_limit on `ini_set`) are gone. The negatives now test a guard or a
   form: the write guard (`$_SERVER`, `$GLOBALS`), the compound-assignment guard
   (`$argv ??= []`), the anchored name regex (`$argv_rest`), the typed form (untyped
   `setValue`, `newInstanceArgs`, `getMethod`; a typed `getMethod` positive was added), and
   `skip_literal` (three literal includes). Each was seen to fail with its guard removed, and
   the config and entrypoint positives with their entry removed (tdd lines).
2. **The `which setsid` read and Finding 2** were wrong: the output is only tested against
   `''`. Corrected; re-checking every read's flow claim against the code also corrected
   `db_dump_data` (unescaped credential pairs and options), `exec_background` (per-OS
   escaping), `float_rrdfile` (the second command is `restore`), `cmd_realtime` (argv 2 and 3
   do not reach the command), `exec_poll_php` (its callers) and `include/global.php` (each
   source's use).
3. **`session_reset`** is now mapped sink/deserialize, as `session_start` (judgement call 3).
4. **Autoloading in reasons**: measured on PHP 8.5.12 (`docs/plans/php-map/evidence/autoload-8/probe.php`,
   `probe2.php`; each run with `$PHP_BIN -n`, exit 0, its output kept beside it as `probe.out`
   and `probe2.out`. The `get_object_vars` and `new ReflectionObject` rows are placeholders that
   call nothing: both take an object by signature, so they cannot autoload); every group-8 exclusion that runs the loaders on a class-name string now
   cites judgement call 1, whose list is widened.
5. **The engine-representation limit** (Findings 3, Limits 1): the `call_user_func` trigger is
   identified (the file's text must hold `call_user_func`), with the probes tried, and both
   hits are recorded as wrong-meaning points.
6. **`opcache_compile_file`**: the note and judgement call 17 state the departure from
   `py_compile.compile`'s file-write and its reason.
7. **Label disagreements added** as judgement calls 24-29, with costs; no label changed.

## Checks run here

- `build/validate.py maps/php.yaml`: `ok (0 errors)`; `build/fmt_map.py --check maps/php.yaml`
  exit 0.
- `make generate` (detached): real 899.09 s, exit 0; `coverage/php-coverage.json`: 6016 symbols,
  mapped 140, excluded 828, unreviewed 5048 after fix round 1 (135 and 827 of group 8, and the
  seed's 5 entries and 1 exclusion outside it). `git status` after it shows only `rules/php/`, `tests/php/generated/`
  and `coverage/php-coverage.json` among generated paths, each with its `# GENERATED` header.
- The PHP rule tests (`tools/test-rules.sh`'s loop restricted to `rules/php/`, a scratch copy,
  `--timeout 0`): `passed=10 failed=0`, every PHP rule with a positive.
- `make php-test` (detached): `Ran 119 tests … OK (skipped=2)` and `Ran 208 tests … OK
  (skipped=2)`, real 880.19 s, exit 0.
- `make regress-php` (detached, timed): above.
- The classification witness's step (1) with N=8: `unreviewed exit=0`, `mapped exit=0`,
  `excluded exit=0`; want 962; unreviewed ∩ group 8: 0; decided ∩ group 8: 962; seed exit=0
  and seed ∩ group 8: 0; mapped ∩ group 9: 0.
- The immutability check: `diff=0`, `status=0`.
- Every `<map>.yaml L<n>` a note or reason cites (176 distinct) was checked against the cited
  line by a scratch script: each names the cited api (two `X and Y, go.yaml La, Lb` pairs
  read in order).
- The backslash ids (`FFI.FFI\CData`, …) checked with `xxd`: one `0x5c` byte.
- Fix round 1: `make generate` again (real 860.04 s, exit 0); the PHP rule tests `passed=10
  failed=0`; `make php-test` `Ran 119 tests … OK (skipped=2)` and `Ran 208 tests … OK
  (skipped=2)`, real 744.82 s, exit 0; `make regress-php` exit 0, real 112.49 s, with the same
  recall totals and `source-sink` +overlay 5 and 81. The source-sink set is the same 86
  functions (a `diff` of the keyed lists before and after), so no new function needed a read; `session_reset` has 0 points on both
  corpora. The reads check finds 0 functions unread.
- Not run here, by the brief: `make check` and the witness itself.

## tdd lines

The positives' reds are the first round's runs against the seed's rule files. Fix round 1
(Major) replaced every `// ok:` line that named one rule on a call to another function, which
could never fail, with negatives that test the rule's own guard or form, and observed a red for
each: scratch rules from `scan-results/php-map/fix1/php-red.yaml` (a copy of the map with
`posix_setuid` and `pcntl_sigwaitinfo` removed and `skip_literal` dropped from the four
includes), generated by `generate.build(..., out_root=scan-results/php-map/fix1/out)`, never
into `rules/`; and one mutant role file per guard negative
(`scan-results/php-map/fix1/mut/`, written by `scratchpad/mutants.py`).

tdd: hand source fixture `tests/php/poi-source.php`, positives — red: `[00.12][ERROR]: Found rule id mismatch - file=tests/php/poi-source.php 'ruleid' annotation with no YAML rule=poi-php-source-cli-arg--standard-getopt, poi-php-source-cli-arg--superglobals-_Dargv, …` against the seed's `rules/php/poi-source.yaml` — green: `opengrep scan --test --timeout 0 --config rules/php/poi-source.yaml tests/php/poi-source.php` passed, `16/16: ✓ All tests passed`
tdd: poi-source.php `$_SERVER['HTTPS'] = 'on'` gives no `$_SERVER` point (write guard, C41) — red: the rule with its `pattern-not-inside` removed: `15/16: 1 unit tests did not pass: ✖ poi-php-source-http-request--superglobals-_D__SERVER missed lines: [], incorrect lines: [10]` — green: the poi-source.php run above passed, 16/16
tdd: poi-source.php `$argv ??= [];` gives no `$argv` point (compound-assignment guard) — red: the rule with `$L ??= $R` dropped from the guard: `15/16: … ✖ poi-php-source-cli-arg--superglobals-_Dargv missed lines: [], incorrect lines: [26]` — green: the poi-source.php run above passed, 16/16
tdd: poi-source.php `$tail = $argv_rest;` gives no `$argv` point (anchored name regex) — red: the rule with `^\$argv$` unanchored: `15/16: … ✖ poi-php-source-cli-arg--superglobals-_Dargv missed lines: [], incorrect lines: [26, 28]` — green: the poi-source.php run above passed, 16/16
tdd: hand sink fixture `tests/php/poi-sink.php`, positives — red: `[00.06][ERROR]: Found rule id mismatch - file=tests/php/poi-sink.php 'ruleid' annotation with no YAML rule=poi-php-sink-code-eval--FFI-FFI-cdef, poi-php-sink-code-eval--SPL-spl__autoload__register, …` against the seed's `rules/php/poi-sink.yaml` — green: `opengrep scan --test --timeout 0 --config rules/php/poi-sink.yaml tests/php/poi-sink.php` passed, `27/27: ✓ All tests passed`
tdd: poi-sink.php's literal includes give no point (`require_once __DIR__ . '/lib/common.php'`, `include_once 'config.php'`, `include PLUGIN_DIR . 'menu.php'`; skip_literal [0], C61, judgement call 5) — red: the scratch rules without `skip_literal`: `24/27: 3 unit tests did not pass: ✖ poi-php-sink-code-eval--language-include incorrect lines: [15]; ✖ …language-include__once incorrect lines: [13]; ✖ …language-require__once incorrect lines: [11]` — green: the poi-sink.php run above passed, 27/27
tdd: poi-sink.php `$GLOBALS['last'] = 1;` gives no `$GLOBALS` point (write guard) — red: the rule with its `pattern-not-inside` removed: `26/27: … ✖ poi-php-sink-reflection--superglobals-_DGLOBALS missed lines: [], incorrect lines: [87]` — green: the poi-sink.php run above passed, 27/27
tdd: poi-sink.php untyped receivers give no Reflection point (`$prop->setValue(…)`, `$factory->newInstanceArgs(…)`, `$router->getMethod(…)`; the typed form) — red: each rule with its `metavariable-type` removed: `✖ poi-php-sink-reflection--Reflection-ReflectionProperty-setValue incorrect lines: [75]`, `✖ …ReflectionClass-newInstanceArgs incorrect lines: [77]`, `✖ …ReflectionClass-getMethod incorrect lines: [79]`, each `26/27` — green: the poi-sink.php run above passed, 27/27
tdd: hand config fixture `tests/php/poi-config.php`, positives — red: the scratch rules without `posix_setuid`: `[00.04][ERROR]: Found rule id mismatch - file=tests/php/poi-config.php 'ruleid' annotation with no YAML rule=poi-php-config-permission--posix-posix__setuid` (the seed had no config rule file) — green: `opengrep scan --test --timeout 0 --config rules/php/poi-config.yaml tests/php/poi-config.php` passed, `5/5: ✓ All tests passed`
tdd: hand entrypoint fixture `tests/php/poi-entrypoint.php`, positives — red: the scratch rules without `pcntl_sigwaitinfo`: `[00.04][ERROR]: Found rule id mismatch - file=tests/php/poi-entrypoint.php 'ruleid' annotation with no YAML rule=poi-php-entrypoint-event--pcntl-pcntl__sigwaitinfo` (the seed had no entrypoint rule file) — green: `opengrep scan --test --timeout 0 --config rules/php/poi-entrypoint.yaml tests/php/poi-entrypoint.php` passed, `2/2: ✓ All tests passed`

## Witness of record

`bash docs/plans/php-map/evidence/witness-8.sh scan-results/php-map/w8 a`, then `… b`, run by the main agent on 2026-11-20 after fix round 1. Between the stages the main agent set this file's `- recall:`/`- time:` lines and the `regress-php` heading from stage a's logs; the `- read:` lines were engineering's and needed none added (the same 86 functions).

- Stage a, 10:08:01–10:09:52 (load 5.38 / 9.76 / 11.59 at the start):
  - (2) `make regress-php` exit=0, real 110.21 s, `uptime` after 7.88 / 9.15 / 11.10. `== freshrss` 1, `== cacti` 1, TOTAL lines 4, `oracle s:`/`scan s:` lines 4; `source-sink` map 5 and +overlay 5 (FreshRSS), map 81 and +overlay 81 (Cacti).
- Stage b, 10:10:50–12:58:14:
  - (1) `unreviewed exit=0`, `mapped exit=0`, `excluded exit=0`; want 962; unreviewed ∩ group 8: 0; decided ∩ group 8: 962; seed exit=0 and seed ∩ group 8: 0; mapped ∩ group 9: 0.
  - (3) recall lines 4; time line 1; `110.21 7.88/9.15/11.10` and its grep 1; over 0, `time-watch=0`; the recall lines match 4; no `mismatch`, `missing` or `count`; unread 0. The recall watch: 0 +overlay lines under 90%, `recall-watch=0`.
  - (4) the `### Judgement calls` heading 1.
  - The immutability check: diff=0, status=0.
  - (2) `make check` exit=0, 10:10:52–12:58:14, real 10,042.01 s: `Ran 840 tests in 6191.094s`, `OK (skipped=116)`, `--- passed=346 failed=0 no-fixture=0 ---`. Load average after: 6.92 / 10.69 / 12.76.
  - The immutability check after `make check`: diff=0, status=0.

Stage a's first run (09:25:34, before fix round 1's map changes reached the rules; 130.76 s) is kept in `scan-results/php-map/w8-pre-fix1/`; it was re-run because fix round 1 regenerated the rules. Logs of record: `scan-results/php-map/w8/` (`w8-a.txt`, `php-regress.txt`, `php-load.txt`, `w8-short.txt`, `w8-check.log`, `w8-b-stdout.txt`), uncommitted.

## Reviews

- **code-review**: the independent label review (C102), a fresh `sf-code-review` that checked every new mapped entry's labels against `schema/roles.yaml` and the earlier maps' precedent, sampled the exclusions, and read the fixtures, reads and judgement calls. The tdd lines were forwarded to it verbatim.
  - Round 1: FIX FIRST, 1 Major and 5 Minor; the labels held. The Major: hand-fixture negatives that named a rule on a call to another function could never fail, and the reds of the new role files were not observed. The Minors: the `which setsid` read (and Finding 2) misread the flow; `session_reset` excluded while `session_start` is sink/deserialize; exclusions that run the autoloaders on a class-name string not saying so; the engine-representation limit (Findings 3, Limits 1) overstated, without the `call_user_func` trigger; `opcache_compile_file`'s departure from `py_compile.compile`'s precedent unstated. Its label disagreements went in as judgement calls 24-29. All six were fixed in fix round 1 (above).
  - Re-check after fix round 1: SHIP. All six settled; its own probes confirmed the `call_user_func` trigger as engineering described it. One new Minor: 14 map reasons cited the autoload probe at a scratchpad path, which can be cleared. The main agent copied both probes into `evidence/autoload-8/`, re-ran each with `$PHP_BIN -n` (exit 0), kept their outputs beside them, and repointed the 14 reasons and this file's citations; reasons reach neither the rules nor coverage, so nothing was regenerated.
- **qa** (sf-verification): VERIFIED. It recounted group 8 from `build/coverage.py --list` and `class-groups.tsv` (135 mapped, 827 excluded, 0 unreviewed), found every id that changed decision against `60dc6d0` in group 8 and the seed entries outside it byte-identical, walked the 59 globs, re-ran stage b's light checks with output identical to `w8-short.txt`, matched the measured lines to `php-regress.txt`, re-ran both autoload probes (identical output), read all 173 cross-map citations, and spot-checked six reads against the corpus. Three Minor wording issues, fixed in prose: Deviation 4 (`autoload-8/`) was missing; Deviation 3 gave the wrong reason; judgement call 1 said the two placeholder rows "ran no loader".
