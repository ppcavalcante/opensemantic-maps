# Probe 5: native-code and write escapes from the jail (Gate 3, TPH11)

2026-11-11, measured by the main agent on the pinned php, `/opt/homebrew/Cellar/php/8.5.12_1/bin/php` (sha256 `c765f879…`, evidence/probe-3.md). This settles the threat-model-2 TPH11 limitations "whether FFI is among Homebrew php's 66 modules, and the `ffi.enable=preload` CLI behaviour" and "`open_basedir` allowing writes inside listed roots".

## Commands and results

1. `php -n -m`: the list includes `FFI`, `pcntl`, `posix`, `sockets` and `curl`.
2. `php -n -r 'var_dump(extension_loaded("ffi"), ini_get("ffi.enable"), ini_get("enable_dl"), class_exists("FFI"), function_exists("dl"), function_exists("mail"), ini_get("sendmail_path"));'` printed `true`, `"preload"`, `"1"`, `true`, `true`, `true`, `"/usr/sbin/sendmail -t -i"`.
3. `php -n -d open_basedir=<scratch> -r 'FFI::cdef("int getpid(void);")->getpid();'` **succeeded**: with the default `ffi.enable=preload`, the CLI can call into libc under `open_basedir`.
4. The same call with `-d ffi.enable=0` threw `FFI\Exception: FFI API is restricted by "ffi.enable" configuration directive`.
5. With `-d open_basedir=<jail>`, `file_put_contents("<jail>/anchor.txt", "rewritten")` returned `int(9)`, and the file read `rewritten`. **`open_basedir` permits writes inside its roots.**
6. With `-d disable_functions=dl,mail,mb_send_mail,putenv -d enable_dl=0`, the calls `dl("x")`, `mail("x")` and `putenv("x")` each threw `Error: Call to undefined function …()`.

## Findings

- TPH11 (b) holds on the pinned binary: without `ffi.enable=0`, PHP code in the jail reaches native code past both `open_basedir` and `disable_functions`. C73 adds `-d ffi.enable=0`.
- TPH11 (a) holds: any root in `open_basedir` is writable, so the trust anchors must not be under one. C73 moves the extension into the run directory.
- `dl`, `mail` and `putenv` are refused once listed in `disable_functions`.

## Limits

Each was one run on the CLI SAPI, with no PHPStan in the process. P80 repeats them through `launch.py`.
