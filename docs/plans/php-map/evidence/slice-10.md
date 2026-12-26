# Slice 10: classified — group 10, files and streams

Status: implemented and witnessed (Witness of record, below); qa VERIFIED. sf-implement classified group 10 on 2026-11-21, on
branch `php-map` from start commit `4dfb5f0` (C143, the user's confirmation of slice 9's
judgement calls). The measured lines below are the witness of record's stage a
(engineering's run beside them where it differs); stage b compares them with it.

## What was built

- **`maps/php.yaml`**: every one of group 10's 590 ids (`class-groups.tsv`, C97 (2)) is decided:
  **144 mapped, 446 excluded, 0 unreviewed**. Ids outside group 10 are unchanged but for
  three excluded reasons, text only: `language.exit`'s (C143 (1); Deviations 2), and
  `standard.fprintf`'s and `standard.vfprintf`'s (fix round 1; Deviations 6).
  - `files-10/check10.py`, run against `git show 4dfb5f0:maps/php.yaml`, prints each bound:
    590 ids, 0 unreviewed; every one of the map's 78 exclusion globs covers the ids of one group
    only (59 group 8, 19 group 10); the ids outside group 10 whose disposition, labels or
    reason changed are `language.exit`, `standard.fprintf` and `standard.vfprintf`, each an
    excluded reason only; no group-10 entry has the seed marker.
  - Exclusions: 134 lines, 115 exact ids and 19 globs. The globs are whole-package remainders
    where the package is all group 10 (`io.*`, `zip.*`, `zlib.*`, `bz2.*`, `fileinfo.*`; the
    surface's per-package totals equal group 10's), or per-class member remainders (`Phar.Phar.*`,
    `SPL.SplFileObject.*`, `standard.StreamError.*`, …). No package glob sits beside a class glob
    of the same package, so the first match `fmt_map.py`'s order gives is the reason written for
    it; a mapped id wins over any glob (`build/coverage.py:27`).
  - The header comment now says slice 10 decided group 10 and groups 11-15 stay unreviewed,
    and that each exclusion glob covers one decided group's ids.
- **Generated** by `make generate`: `rules/php/poi-{sink,source,sanitizer,config,propagator,crypto}.yaml`,
  `tests/php/generated/` (the same six roles), `coverage/php-coverage.json`.
- **Hand fixtures**: `tests/php/poi-sink.php`, `poi-source.php`, `poi-sanitizer.php`,
  `poi-config.php` and `poi-propagator.php` (extended), `tests/php/poi-crypto.php` (new), the
  shapes a PHP program writes group 10's names in (tdd lines below).
- **`docs/plans/php-map/evidence/files-10/`** (new; Deviations 3): the probes, counts and checks
  the map's notes and this file cite.
  - `phar-probe.php`/`.out`: when PHP 8.5.12 unserializes a phar's metadata, and
    Phar's entry names on extraction. Run with `$PHP_BIN -n -d phar.readonly=0`, exit 0.
  - `files-probe.php`/`.out`: php://output against php://stdout under an output buffer,
    basename, pathinfo and realpath on traversal input, ZipArchive's stored names and
    extraction, the decompression ratio and `max_length`, tempnam, tmpfile and the upload
    functions. Run with `$PHP_BIN -n`, exit 0.
  - `counts.sh`/`counts.out`: text counts over the oracle's site lines.
  - `check10.py`, `cites10.py`, `tally10.py`, `forms10.py`, each with its `.out`: the map's
    bounds, its cited lines, the counts below, and the stream rows' overlap and the
    `bases=` walk.
  - `new-functions.tsv`: the functions read here.
  - Fix round 1: `extract-probe.php`/`.out` (extraction of raw `../`, absolute and
    symbolic-link member names, run with `$PHP_BIN -n`, exit 0), `stub-params.php` with its
    output `stub-params.tsv` (every parameter name the pinned stubs declare), and
    `args10.py`/`.out` (each group-10 `args` list beside those names).
- **`docs/plans/php-map/evidence/witness-10.sh`** (new; Deviations 1).
- This file.

### Counts by package

| package | ids | mapped | excluded | mapped labels |
|---|---:|---:|---:|---|
| standard | 161 | 49 | 112 | sink/file-write 17, source/file-read 14, sink/file-read 11, config/permission 7, sanitizer/path-normalize 2, sink/log-write 2, propagator/copy 1 |
| Phar | 146 | 27 | 119 | sink/file-read 13, sink/deserialize 7, sink/file-write 6, source/file-read 3, crypto/signature 2 |
| SPL | 99 | 24 | 75 | source/file-read 13, sink/file-write 6, sink/file-read 5, sanitizer/path-normalize 3, sink/html-render 1 |
| zip | 73 | 18 | 55 | source/file-read 10, sink/file-read 5, sink/deserialize 3, sink/file-write 2 |
| zlib | 35 | 15 | 20 | propagator/copy 5, source/file-read 5, sink/file-write 3, sink/file-read 2, sink/html-render 1 |
| io | 34 | 0 | 34 | |
| stream | 15 | 4 | 11 | sink/log-write 2, sink/html-render 1, source/ipc 1 |
| fileinfo | 12 | 0 | 12 | |
| bz2 | 10 | 4 | 6 | sink/file-write 2, propagator/copy 1, source/file-read 1 |
| exif | 5 | 3 | 2 | sink/file-read 3, source/file-read 3 |
| **total** | **590** | **144** | **446** | |

The 144 entries carry 163 labels; 19 entries have two (the openers that also parse or return
data: `Phar`, `PharData` and their `loadPhar`, the four directory iterators, the three EXIF
readers, `copy`, `file`, `file_get_contents`, `php_strip_whitespace`, `scandir`,
`ZipArchive.open`, `zip_open`, `gzfile`):

- source 50: file-read 49, ipc 1;
- sink 92: file-read 39, file-write 36, deserialize 10, log-write 4, html-render 3;
- config/permission 7; propagator/copy 7; sanitizer/path-normalize 5; crypto/signature 2.

(`files-10/tally10.py` over the entries whose id `class-groups.tsv` puts in group 10; its last
lines list the two-label entries and the exclusion lines.)

### Labels by family, with the precedent each follows

- **Opening and writing files.** `fopen`, `SplFileObject`, `SplFileInfo.openFile`, `gzopen`,
  `bzopen` and `ZipArchive.open` are sink/file-write on the path, whatever the mode, as
  `builtins.open` (python.yaml L265) and `fs.open` (javascript.yaml L396) (judgement call 4).
  `file_put_contents`, `rename`, `unlink`, `rmdir`, `mkdir`, `touch`, `link`, `symlink`,
  `tempnam`, `tmpfile`, `ftruncate` and `move_uploaded_file`'s destination are sink/file-write,
  each citing its Go `os` counterpart (go.yaml L913-L967) or Python's. `copy` is file-read on
  its source and file-write on its destination (`shutil.copy`, python.yaml L1838).
- **Reading files.** `file_get_contents`, `file`, `php_strip_whitespace`, `scandir`, `gzfile`
  and the EXIF readers are sink/file-read on the path and source/file-read on the result, as
  `os.ReadFile` (go.yaml L942) and `os.listdir` (python.yaml L1502). `opendir`, `dir`,
  `getdir`, `glob`, `readlink`, `iptcembed`, `readgzfile` and `SplFileInfo.getLinkTarget` are
  sink/file-read only.
- **Reading and writing an open stream.** `fread`, `fgets`, `fgetc`, `fgetss`, `fgetcsv`,
  `fscanf`, `stream_get_contents`, `stream_get_line`, `readdir`, `Directory.read`, the
  `SplFileObject` readers, `gzread` and its siblings and `bzread` are source/file-read
  (`os.File.Read`, go.yaml L922; `typing.IO.read`, python.yaml L2270). `fwrite`, `fputs`,
  `fputcsv`, their `SplFileObject` twins, `gzwrite`, `gzputs` and `bzwrite` are sink/file-write
  (`os.File.Write`, go.yaml L927). The handle decides what the stream is (judgement call 5).
  `SplFileObject.fpassthru` and `gzpassthru` are html-render, as `fpassthru` (slice-9
  judgement call 7).
- **The stream rows.** `php://output` is sink/html-render (judgement call 1), `php://stdout`
  and `php://stderr` sink/log-write (judgement call 2), `php://stdin` source/ipc
  (`os.Stdin`, go.yaml L964). The other eleven group-10 rows are excluded (judgement calls 3
  and 16).
- **Paths.** `basename`, `realpath` and `SplFileInfo.getBasename`, `getFilename` and
  `getRealPath` are sanitizer/path-normalize (`filepath.Base` and `EvalSymlinks`, go.yaml L995
  and L997; `posixpath.basename` and `realpath`, python.yaml L1654 and L1659), each with its
  caveat (judgement call 9). `dirname`, `pathinfo`, `fnmatch`, `chdir`, `getcwd` and
  `sys_get_temp_dir` are excluded, as their Go, Python and JavaScript counterparts.
- **Metadata.** The stat family (`file_exists`, the `is_*` tests, `file*time`, `fileperms`,
  `filesize`, `stat`, `lstat`, …), `fstat`, `linkinfo`, the disk-space functions and
  SplFileInfo's metadata getters are excluded (D18; `os.Stat`, go.yaml L1503) (judgement
  call 3).
- **Permissions.** `chmod`, `chown`, `chgrp`, `lchown`, `lchgrp`, `umask` and `chroot` are
  config/permission (`os.Chmod`, go.yaml L911; `syscall.Umask`, go.yaml L1186; `os.chroot`,
  python.yaml L1475).
- **Directory listings.** `DirectoryIterator`, `FilesystemIterator`,
  `RecursiveDirectoryIterator` and `GlobIterator` are sink/file-read and source/file-read at
  `new` (`os.ReadDir`, go.yaml L941; `java.io.File.list`, java.yaml L237) (judgement call 15);
  their iteration methods are excluded.
- **Archives.** `Phar`, `PharData` and `ZipArchive.open` are sink/file-write and
  sink/deserialize (`zipfile.ZipFile`, python.yaml L2591; `java.util.zip.ZipFile`, java.yaml
  L1188); `zip_open` is sink/file-read and sink/deserialize (`archive/zip.OpenReader`, go.yaml
  L30); `ZipArchive.openString` is sink/deserialize (`archive/zip.NewReader`, go.yaml L29).
  - The `getMetadata` methods are sink/deserialize: they unserialize (judgement call 3).
  - `extractTo` is sink/file-write (`zipfile.ZipFile.extractall`, python.yaml L2594). On
    8.5.12 no raw `../`, absolute or symbolic-link member name written by hand left the target
    directory (`files-10/extract-probe.out`; Fix round 1, 4).
  - The members' content and names are source/file-read (`archive/zip.File.Open` and
    `FileHeader.Name`, go.yaml L27-L28).
  - Adding a file from disk is sink/file-read (`zipfile.ZipFile.write`, python.yaml L2601);
    other changes to an open archive are excluded (`zipfile.ZipFile.writestr`, python.yaml
    L24030) (judgement call 10).
  - `Phar.setSignatureAlgorithm` is crypto/signature and `Phar.webPhar` sink/file-read
    (judgement call 13).
- **Compression.** The decompressors (`gzuncompress`, `gzinflate`, `gzdecode`, `zlib_decode`,
  `inflate_add`, `bzdecompress`) are propagator/copy with the bomb in their note
  (`compress/gzip.NewReader`, go.yaml L36; `zlib.decompress`, python.yaml L2613) (judgement
  call 11); the compressors are excluded (`gzip.compress`, python.yaml L10929).
- **Logging.** `error_log` and `syslog` are sink/log-write (`log.Printf`, go.yaml L513;
  `syslog.syslog`, python.yaml L2080) (judgement call 12); `openlog` and `closelog` are
  excluded.
- **Copying between streams.** `stream_copy_to_stream` is propagator/copy (`io.Copy`, go.yaml
  L469).
- **Excluded as format probes**: `getimagesize`, `exif_imagetype` and fileinfo (judgement
  call 7). **Excluded as in-process hooks**: stream filters, wrapper registration and
  `php_user_filter` (judgement call 14). **Excluded as housekeeping**: closing, seeking,
  flushing and locking handles, the stream buffer and timeout setters, 8.6's stream errors and
  io polling.

Every Go, Python, Java and JavaScript line a group-10 note or reason cites (132 distinct
citations) was checked against the cited line by `files-10/cites10.py`: each names the cited
api, but the three a remainder or a label precedes, read by hand (`the os remainder` at
go.yaml L1509 `os.*`, `the filepath remainder` at L1521 `path/filepath.*`, and
`image.DecodeConfig`'s label at L457).

## Measurements

### `make regress-php` (witness stage a: exit 0; real 139.43 s; load 4.69 / 5.34 / 5.64 before, `uptime` right after 13.81 / 8.07 / 6.65. Engineering's run: real 126.35 s, load 3.16 / 4.57 / 5.53 before, 8.79 / 5.75 / 5.83 after)

`scan-results/php-map/w10/` (`w10-a.txt`, `php-regress.txt`, `php-load.txt`), 2026-11-21
19:49:46–19:52:05 CET, on the rules fix round 1's last `make generate` wrote (12:00.79, exit 0).
Engineering's run (`scan-results/php-map/fix10/`, 18:57:39–18:59:45) and stage a's first run
(19:06:10, 145.54 s, before fix round 1, `scan-results/php-map/w10-pre-fix1/`) gave the same
recall totals, over-matches and `source-sink` counts.

- **FreshRSS**: oracle 20.1 s, scan 17.6 s (engineering's run: 19.3 s, 15.0 s) (`4663 findings, 9 errors`); engine errors 9 and
  partial parse 9, as in slices 7-9.
  - map 3542/3779, +overlay 3545/3779 (4668 and 4763 points).
  - Group 10 added 318 oracle sites (3461 → 3779) and the map found 315 of them. The 3 it
    missed are SplFileInfo calls on a `foreach` value, `cli/i18n/I18nFile.php:36` and `:40`
    (`getFilename`, `getBasename`), which the overlay finds (Findings 3).
  - Over-matches: map 1, +overlay 92, as slice 9 (C133's `Minz_Pdo` overrides and the
    `PDO.PDO` class point).
  - Floor `0/0` and `0/0`. `source-sink` map 32, +overlay 32.
- **Cacti**: oracle 59.8 s, scan 34.7 s (engineering's run: 56.3 s, 28.9 s) (`8520 findings, 0 errors`); engine errors 0, partial
  parse 0.
  - map 8293/8299, +overlay 8298/8299.
  - Group 10 added 777 sites (7522 → 8299). The map missed 4: `getFilename` on a `foreach`
    value at `lib/CactiMd5FileFinder.php:50` and `:59` and `poller_maintenance.php:567`, and
    `getRealPath` at `poller_maintenance.php:569`; the overlay finds all 4 (Findings 3). The
    other misses and the over-matches (map 2, +overlay 3) are slice 8's.
  - Floor `0/0` and `0/0`. `source-sink` map 238, +overlay 238.

(The per-api misses are the `misses / over-matches` blocks of
`scan-results/php-map/regress/<corpus>/php.recall-{map,overlay}.txt`.)

- recall: freshrss map 3542/3779 93.7%
- recall: freshrss +overlay 3545/3779 93.8%
- recall: cacti map 8293/8299 99.9%
- recall: cacti +overlay 8298/8299 100.0%
- time: oracle freshrss 20.1 s, oracle cacti 59.8 s, scan freshrss 17.6 s, scan cacti 34.7 s, regress 139.43 s, load 13.81/8.07/6.65

No value is over half its limit (`ORACLE_SECONDS` 1,800; `SCAN_SECONDS` 1,800; Cacti's
`SCAN_SECONDS_cacti` 3,600; `make -pn regress-php`), so no time watch is opened. Both
+overlay lines are above 90.0%, so no recall watch is opened (C103).

## Reads

Every +overlay `source-sink` function that no earlier `slice-*.md` read (C105): **13**,
FreshRSS 5 and Cacti 8. The +overlay lists are 32 and 238; slice 9's were 27 and 230, and every
function on them is still listed.

- The 13 are listed in `files-10/new-functions.tsv`, keyed as the witness's reads check keys
  them: `"\(.file):\(.function_line)"` and `.function` from
  `scan-results/php-map/regress/<corpus>/source-sink-overlay.jsonl`, less the keys of every
  earlier slice's `- read:` lines (a scratch script that also printed each point's line).
- Each was read at every point line and, where a value reaches a sink, back to where it is set.
  For a file sink the read says whether a request value reaches the path and what bounds it.
- Functions read in earlier slices that group 10 gave new file points are not re-read (C105
  asks for the new functions only).

- read: freshrss cli/_cli.php:53 done — CLI helper: on failure writes `basename($_SERVER['argv'][0])` and a literal to the `STDERR` constant with `fwrite` (file-write, call 5; no log-write, since `STDERR` is no surface id, call 2's cost). The value is the script's own name; no path is written. No flow to a file
- read: freshrss lib/Minz/Log.php:39 record — the only source is `getenv('FRESHRSS_ENV')`, which picks the log level; the message has CR and LF replaced by spaces and goes to `syslog` (when `COPY_LOG_TO_SYSLOG`) and to `file_put_contents` at the caller's `$file_name` or `USERS_PATH/<user>/LOG_FILENAME`, the user name being the session's `Minz_User::name()`. No request value reaches the path. No flow
- read: freshrss lib/Minz/Request.php:568 initJSON — `file_get_contents('php://input', …, 1048576)` is both the source (`php://input`) and the new file-read sink on one line: the path is the literal stream, bounded to 1 MiB. The decoded JSON fills only `$_POST` keys not already set (581). No path from input. Listed only because the request-body read is now also a file-read point (Findings 1)
- read: freshrss lib/lib_install.php:24 checkRequirements — the `touch` calls (60-65) write `index.html` under the fixed `DATA_PATH`, `CACHE_PATH` and `USERS_PATH`; `$_SERVER['DOCUMENT_ROOT']` (68) is only `realpath`ed and compared with `PUBLIC_PATH`. No request value reaches a path. No flow
- read: freshrss p/api/fever.php:169 authenticate — read; finding withheld pending disclosure.
- read: cacti data_source_profiles.php:428 profile_validate_upload — `file_get_contents($_FILES['import_file']['tmp_name'])` (476) reads the upload's temporary file, which PHP names, after an upload-error check and a client-sent `type` check; the body is `json_decode`d. `tmp_name` is PHP's, not the client's; nothing confirms it with `is_uploaded_file`, which is safe only while `$_FILES` cannot be written by the request. No traversal
- read: cacti install/functions.php:942 install_setup_get_templates — `file_get_contents("compress.zlib://$path/$xmlfile")` (988) over a fixed list of template names under `CACTI_PATH_INSTALL/templates`; the `shell_exec` output (1018) is the ipc source, JSON-decoded into the template info. No request value reaches a path. No flow
- read: cacti lib/api_automation.php:5475 automation_validate_upload — as `profile_validate_upload`: `file_get_contents` of the upload's `tmp_name` (5523) after the error and client `type` checks, then `json_decode`. No traversal
- read: cacti lib/auth.php:378 get_basic_auth_username — the web-server or (from a trusted proxy) forwarded user name is read from `$_SERVER`; the only file sink is `file($mapfile)` (421), whose path is the admin setting `path_basic_mapfile`, not the request. The user name is only compared with the map's entries. No flow to a path
- read: cacti lib/package.php:550 package_template — the env source is `getenv('TEMP')`, the temporary directory on Windows only (568); the files written are `<tmpdir>/<basename(clean_up_name(name))>.xml` and `.xml.gz` (574, 750), the name from the stored template's info. `file_get_contents($name)` (700) reads the template's dependency files from the package list. The server's environment picks the directory; no request value reaches a path
- read: cacti lib/poller.php:1706 resource_cache_out — read; finding withheld pending disclosure.
- read: cacti lib/spikekill.php:378 remove_spikes — the ipc source is the `rrdtool dump` exec's captured stderr (450), which only reaches a log line; the files are `tempdir/<basename(rrdfile)>.dump.<seed>` and `.backup.<seed>.rrd` (401-406), and `rrdfile` is the object's, set from the data source path a `local_graph_id` (`gfrv`, int-filtered) selects in `spikekill.php:48` or from the CLI. Bounded by `basename`; no request value reaches a path
- read: cacti scripts/cacti_user_stats.php:169 get_session_save_path — the env branch (180) is reached only without `sys_get_temp_dir`, which every PHP since 5.2.1 has; it combines the three `getenv` values with a bitwise `|`, not `||`. `tempnam(__FILE__, '')` and `unlink` act on a temporary file. No request input; dead code on any supported PHP

## Findings

1. **The request-body read is now a source and a sink on one line.** `file_get_contents('php://input')`
   carries `stream.php://input` source/http-request and the new `file_get_contents`
   sink/file-read. `tools/compose.py` drops a pair only when line, end line and api are all the
   same (`point()`, compose.py L80, L89-L91): a source nested in a sink's arguments is kept, so
   the pair joins. FreshRSS `lib/Minz/Request.php:568` `initJSON` is new on the list that way:
   its points are the two at 572 and the `$_POST` source at 581. The other
   `php://input` reads (FreshRSS `fever.php:36`, `greader.php:1148`, `pshb.php:12`, and Cacti's
   `fopen` in `lib/csp_report_endpoint.php:166`, `counts.out`) are in functions earlier slices
   read. The cost is a listed function per request-body read; no label was changed for it
   (judgement call 23).
2. **Withheld pending disclosure.** A finding in Cacti's `resource_cache_out` (`lib/poller.php`), found by
   the reads; its note is kept privately until the project has it.
3. **SplFileInfo calls on a `foreach` value get no point map alone.** The 7 map-alone misses of
   group 10 (FreshRSS 3, Cacti 4) are `getFilename`, `getBasename` and `getRealPath` on the
   value of a `foreach` over a `DirectoryIterator` (FreshRSS `cli/i18n/I18nFile.php:32`, Cacti
   `poller_maintenance.php:561`) or over a Symfony `Finder` (Cacti
   `lib/CactiMd5FileFinder.php:45`): the engine gives the loop variable no type, and the generator has no `foreach` form. The overlay finds
   all 7. For `DirectoryIterator` the listing has its points at `new` (judgement call 15).
4. **`host_export`'s CSV download has its html-render point and is not in `source-sink`.**
   Cacti `host.php:621`: the `php://output` open at 628 carries sink/html-render and
   sink/file-write, and the two `fputcsv` calls (636, 652) file-write (`poi.jsonl`). Its rows
   come from `get_device_records` (`host.php:1496`), which reads the request filter
   (`grv('filter')`) in its own function, so no source is in `host_export`.

### Judgement calls

Each is kept as classified until the user confirms it (C120's per-slice confirmation, as
slices 8 and 9). The cost names what a query loses or gains.

1. **`php://output` is sink/html-render** (C143 (2), slice-9 judgement call 16).
   - It is the SAPI's output, the same as `echo`: an output buffer captures `fwrite` and
     `fputcsv` on it beside `echo` (`files-10/files-probe.out`, block 1), and under a web SAPI
     it is the response body, as `net/http.ResponseWriter.Write` (go.yaml L776).
   - The label sits on the open, the only place a form can see the stream: the row matches a
     literal `php://output` at a `path=` argument (`fopen`, `file_put_contents`,
     `new SplFileObject`, …). The writes on the handle are `fwrite`/`fputcsv` file-write
     points (call 5), and `fprintf`/`vfprintf` stay excluded (slice-9 call 9). So a function
     that opens `php://output` and writes request input to it is in `source ∩ html-render`
     through its open; one that writes to a handle it was passed is not.
   - On the corpora: Cacti `host.php:628` `host_export` opens it and writes a CSV download
     with `fputcsv` (`files-10/counts.out`); FreshRSS has no use. On the regress the open has
     its html-render point and the two `fputcsv` calls file-write points; the function is not
     in `source ∩ sink`, since its request filter is read in another function (Findings 4).
   - Cost: a `php://output` handle opened in one function and written in another gives the
     html-render point to the opener only; a `php://output` name built at run time gives none.
2. **`php://stdout` and `php://stderr` are sink/log-write; `php://stdin` is source/ipc.**
   - stdout is the process's file descriptor 1, which no output buffer sees
     (`files-probe.out`, block 1): under a web SAPI it is the worker's log, under the CLI the
     terminal. Java labels `System.out` and `System.err` log-write (java.yaml L422, L414), and
     JavaScript `console.log`/`console.error` (javascript.yaml L86, L82).
   - Departs from Python, which excludes `sys.stdout`/`sys.stderr` (python.yaml L18908,
     L18906) because their `.write` reaches the mapped `typing.IO.write`, and from Go, whose
     `os.Stdout` is in the `os` remainder (go.yaml L1509). Here the write on the handle is a
     file-write point too, so a write to stdout carries both.
   - `php://stdin` follows `os.Stdin` (go.yaml L964), `sys.stdin` (python.yaml L2078) and
     `System.in` (java.yaml L418).
   - Cost: the `STDOUT`, `STDERR` and `STDIN` constants the CLI defines are not surface ids,
     so `fwrite(STDERR, …)` gives a file-write point and no log-write one. On the corpora:
     Cacti opens `php://stdout` once (`script_server.php:51`) and `php://stdin` twice;
     FreshRSS `php://stderr` once (`counts.out`).
3. **Phar: only `getMetadata` unserializes on 8.5; `stream.phar://` and the stat family are
   excluded.**
   - The probe (`files-10/phar-probe.out`) builds a phar and a tar whose archive and member
     metadata are objects of a class with `__wakeup` and `__destruct`, then makes one call per
     fresh `php -n` child. On 8.5.12, `file_exists`, `is_file`, `filesize`, `stat`,
     `file_get_contents`, `fopen` and `opendir` on a `phar://` path, `new Phar`, `new PharData`,
     `Phar::loadPhar`, `new PharFileInfo`, `hasMetadata` and `getContent` run neither hook;
     `getMetadata` on `Phar`, `PharData` and `PharFileInfo` runs both, and with
     `allowed_classes => false` gives `__PHP_Incomplete_Class`.
   - So `getMetadata` is sink/deserialize, as `unserialize` (`pickle.loads`, python.yaml
     L1618). The archive classes and `loadPhar` are sink/deserialize as archive parsers
     (`archive/zip.NewReader`, go.yaml L29), not for metadata.
   - PHP 7.x unserialized the metadata when it opened the archive (the 8.0 change the
     brief names), so on 7.4 a `phar://` path from input in any stat or open call was a
     deserialization sink. 7.4 is in the surface's range but not installed; that behaviour
     is from the PHP 8.0 change, not run here (Limits 2).
   - The stat family stays excluded as metadata (D18; `os.Stat`, go.yaml L1503), and
     `stream.phar://` is excluded: a literal `phar://` names the program's own archive, and a
     path built at run time reaches no stream row (C90).
   - Cost: on 7.4, `file_exists($_GET['f'])` with `phar://` is a deserialization sink with no
     point. The excluded metadata calls are 159 FreshRSS and 508 Cacti site lines
     (`counts.out`). Cacti's `lib/plugins.php:1678` reads `phar://my.tgz…` after
     `Phar::loadPhar` (1668) on an uploaded archive; it has the `loadPhar` points.
4. **The openers are sink/file-write whatever their mode.**
   - `fopen($p, 'r')` cannot be told from `fopen($p, 'w')` by a form that reads no argument
     value; Python's `open` (python.yaml L265) and Node's `fs.open` (javascript.yaml L396)
     are file-write for the same reason. Go's `os.Open` (go.yaml L937) is file-read because
     Go has a separate read-only call.
   - Cost: a read-only open is a file-write point. `fopen` lines with a literal mode starting
     `r`: FreshRSS 2 of 10, Cacti 12 of 36 (`counts.out`).
5. **The handle readers are source/file-read and the writers sink/file-write, whatever the
   handle.**
   - `fread`, `fgets`, `fwrite` and the rest take a resource the program opened; the open
     decides whether it is a file, a socket (`fsockopen`, `stream_socket_client`, group 11),
     a pipe (`popen`, `proc_open`, group 8) or `php://output`. No form can follow the handle
     from its open.
   - Cost: a socket's or a pipe's bytes are source/file-read, not source/network or
     source/ipc, at the read. For a pipe no point carries ipc at all: `standard.popen` and
     `standard.proc_open` (maps/php.yaml L265, L268) are sink/process-exec only, and their notes
     leave the pipe's reads to group 10. `tools/compose.py` counts only http-request, cli-arg,
     env and ipc as sources by default (L48), so a child's output read through a `popen` or
     `proc_open` pipe never joins a sink in `source-sink`, while `exec` and `shell_exec` output
     does (source/ipc, slice-8 call 4). Judgement call 17 is that choice. A function that reads
     a socket it was passed gives only file-read points; for a socket the open's label is
     group 11's.
6. **`file_get_contents`, `fopen`, `file` and `copy` are file-read or file-write only, though
   their path can be a URL** (as slice-9 call 15 for `readfile`).
   - With `allow_url_fopen` on, the default, each fetches a URL. The `http://` rows (group 11)
     match a literal URL only, so `file_get_contents($url)` is a file point and no
     net-outbound one. The counter-precedent is `javax.imageio.ImageIO.read` (java.yaml L1249),
     sink/file-read and sink/net-outbound for its URL overload; Java's overload is typed, PHP's
     is not.
   - On the corpora: 2 Cacti lines pass a URL or a `$url` (`help.php:66`,
     `scripts/ss_apache_stats.php:39`), FreshRSS none (`counts.out`).
   - Cost: `sink/net-outbound` misses a fetch through these functions with a runtime URL.
     Cost of the alternative: every local read of 105 `file_get_contents` lines would be a
     net-outbound point.
7. **`getimagesize`, `exif_imagetype` and fileinfo are excluded as format probes.**
   - They read a file's leading bytes to name its type, as `imghdr.what` (python.yaml L11440)
     and `ImageIO.getImageReaders` (java.yaml L3591), both excluded.
   - Departs from Go's `image.DecodeConfig` (sanitizer/allowlist, go.yaml L457) and from
     reading them as file reads: `getimagesize` and `finfo_file` open the path given.
   - Cost: an upload check by `getimagesize` or `finfo_file` gives no sanitizer point, so
     `sink − sanitizer` lists the upload's write; a traversal into `getimagesize($path)` has no
     file-read point.
8. **`move_uploaded_file` is sink/file-write on its destination; `is_uploaded_file` is
   excluded.**
   - Both refuse a path that is not an upload of this request (`files-probe.out`, block 6),
     so the source is guarded; the destination and its extension are the concern.
   - As a sanitizer `is_uploaded_file` would mark a function that checks the source and then
     writes anywhere.
   - On the corpora: FreshRSS `app/Models/Feed.php:219` (`counts.out`); Cacti none.
9. **`basename`, `realpath` and SplFileInfo's three path getters are sanitizer/path-normalize,
   with their caveats.**
   - `basename('../../etc/passwd')` is `passwd`, but on Linux `a\..\..\b.php` comes back
     whole: only `/` separates (`files-probe.out`, block 2). `realpath` resolves `..` and
     symlinks but does not confine: `base/../../` resolves outside `base` (block 2), so a
     prefix check must follow (D18's non-confining rule, as `filepath.EvalSymlinks`, go.yaml
     L997).
   - Cost: a `realpath` with no prefix check counts as sanitized and can drop a function from
     `sink − sanitizer`. `getFilename` on a directory iterator's entry returns a name read from
     the directory; it is labelled as a sanitizer, not a source.
10. **Changes to an open archive are excluded, the open and the extraction are the points.**
    - `addFromString`, `setStub`, `setMetadata`, `delete`, `rename*`, the comment and
      attribute setters and the conversions change the archive the class or `open` opened,
      as `zipfile.ZipFile.writestr` (python.yaml L24030). `setPassword` and the encryption
      setters are excluded too (`zipfile.ZipFile.setpassword`, python.yaml L24027).
    - Cost: `Phar::setStub($code)` writes PHP code that runs when the phar runs, with no
      code-eval point; the archive's open has the file-write point. A ZIP encrypted with a
      weak method gives no crypto point.
11. **The decompressors are propagator/copy; `gzopen` is file-write only.**
    - 10,196 compressed bytes gave 10 MiB, and a `max_length` of 1024 refused it
      (`files-probe.out`, block 4); the bomb and the bound are in the note, as Go's
      `compress/gzip.NewReader` (go.yaml L36).
    - Python's `gzip.open` (python.yaml L833) also carries propagator/copy; here the
      decompressed bytes are the `gzread`/`gzgets` sources, so the open carries file-write only.
    - Cost: a bomb is a note, not a label; `bzdecompress` has no length bound at all.
12. **`error_log` is sink/log-write whatever its type.** `message_type` 1 mails the message to
    argument 2, and 3 appends it to the file argument 2 names; no form reads the type. Cost: an
    `error_log($m, 3, $path)` with a path from input gives no file-write point. Cacti calls it
    on 13 site lines, FreshRSS none (`counts.out`).
13. **`Phar.setSignatureAlgorithm` is crypto/signature, and `Phar.webPhar` is sink/file-read.**
    - The algorithm chooses the archive's signature (MD5, SHA1, SHA256, SHA512 or OpenSSL),
      as `crypto/ed25519.Sign` (go.yaml L97) and `java.security.Signature.sign` (java.yaml L811)
      sign.
    - `webPhar` serves the member the request URI names, running PHP members, as
      `express.static` (javascript-ext-express.yaml L151) serves a file the request names. It
      is not an entrypoint: Express's `use` is (D27), but `webPhar` registers no handler the
      program writes.
    - The alternative is code-eval beside file-read: `webPhar` runs the PHP member the request
      URI picks, and this map labels `include`, which runs the PHP file its operand names,
      sink/code-eval (maps/php.yaml L163). Kept file-read only because the members are the
      archive's own code, as `include` of a literal is no point (C61); the cost is that a
      `webPhar` front controller is in no `code-eval` query, though the request chooses which
      PHP runs.
    - Neither corpus calls either; fixtures only.
14. **Stream filters, wrapper registration and `php_user_filter` are excluded as in-process
    hooks**, as `ob_start` (slice-9 judgement call 13).
    - Cost: a user wrapper class that `fopen('foo://…')` reaches has no point at its
      registration. FreshRSS `lib/lib_rss.php:55` `unregister_unsafe_protocols` removes every
      wrapper but `file` and `php` (`phar`, `zip`, `http`, …), a hardening call with no point.
15. **The directory iterators are sink/file-read and source/file-read at `new`.** The entry
    names come from the directory, as `os.listdir` (python.yaml L1502) and `java.io.File.list`
    (java.yaml L237); the iteration is `foreach`, which no form sees, so the source label sits
    on the constructor. Cost: one line carries both. A listing built by
    `opendir()`/`readdir()` has its source at `readdir` instead, and one built by `glob()` has
    no source at all: `glob` reads no `readdir`, and is sink/file-read only, while `scandir`
    and `GlobIterator` carry source/file-read (judgement call 19).
16. **Eleven stream rows are excluded.** `php://memory` and `php://temp` are in-memory buffers
    (`io.BytesIO`, python.yaml L11935); `php://filter/`, `php://fd/`, `file://`, `glob://`,
    `zip://`, `compress.zlib://` and `compress.bzip2://` pass to a resource whose opening
    function carries the label; `data://` is inline data; `phar://` is call 3's.
    - Cost: `php://filter/convert.base64-encode/resource=…` in a literal gives no point of its
      own; with a runtime value it reaches no row at all (C90).
17. **A child's output read through a `popen` or `proc_open` pipe is source/file-read, not
    source/ipc** (fix round 1; call 5's cost).
    - `standard.popen` (maps/php.yaml L265) and `standard.proc_open` (L268) are
      sink/process-exec only, group-8 ids confirmed under C142; group 10 labels the reads on
      their pipes source/file-read, like any handle (call 5).
    - Contrary precedent, each source/ipc on the pipe: `subprocess.Popen.stdout` (python.yaml
      L2050), `os/exec.Cmd.StdoutPipe` (go.yaml L980), `child_process.ChildProcess.stdout`
      (javascript.yaml L42). Agreeing: `os.popen` (python.yaml L1508), sink/process-exec only.
    - The alternative is source/ipc on `popen` and `proc_open` themselves (the only place a form
      sees the pipe): a later change to group-8 entries, not made here.
    - Cost as classified: the output of a command run with `popen` or `proc_open` is no default
      source, so a function that passes it to a sink is not in `source-sink` by it, unlike the
      same function with `exec` or `shell_exec`. Cost of the alternative: the ipc source and the process-exec sink would
      sit on the same call with the same api, and `compose.py` drops such a pair (`point()` is
      line, end line and api, L79-L80; L91 keeps only unequal points), as it does for
      `shell_exec`'s identical source and sink rules today. So a `popen`/`proc_open` function
      is listed only when the output, or anything else, also reaches another sink, exactly as
      an `exec` function is. On the corpora:
      Cacti 6 `popen` and 10 `proc_open` lines, FreshRSS none (`counts.out`).
18. **`fprintf` and `vfprintf` stay excluded while `fwrite`, `fputs` and `fputcsv` are
    sink/file-write** (fix round 1).
    - Group 9 excluded them because the stream decides the effect (slice-9 call 9); group 10
      then labelled the other handle writers file-write whatever the stream (call 5). So
      `fprintf($fh, $d)` to a file gives no point where `fwrite($fh, $d)` gives file-write.
      Their reasons (maps/php.yaml, `standard.fprintf` and `standard.vfprintf`) now say so
      (Deviations 6).
    - Mapping them file-write is a change to group-9 ids, the user's call.
    - Cost as classified: a formatted write to a file is in no `file-write` query. Cost of the
      alternative: a file-write point on every formatted write, to STDERR or a socket too, as
      `fwrite` has (call 5). Neither
      corpus calls either (`counts.out`).
19. **`glob` is sink/file-read only; its names carry no source** (fix round 1; call 15's
    cost).
    - Agreeing precedent: `path/filepath.Glob` (go.yaml L998) and `glob.glob` (python.yaml
      L819), sink/file-read only. Disagreeing: `os.listdir` (python.yaml L1502) and
      `fs.readdirSync` (javascript.yaml L411), whose names are source/file-read, as are this
      map's `scandir` and `GlobIterator`.
    - Cost as classified: names from `glob()` that reach a sink give no source; on the corpora
      FreshRSS 9 and Cacti 6 `glob` lines (`counts.out`). Cost of the alternative: each of those
      lines would carry a file-read source and sink on one api; a source/file-read is not a
      default source of `compose.py` (L48), so no function joins `source-sink` by it.
20. **`php://temp` is excluded while `SplTempFileObject` and `tmpfile` are sink/file-write**
    (fix round 1).
    - The `stream.php://temp` reason cites `io.BytesIO` (python.yaml L11935): an in-memory
      buffer. But `SplTempFileObject` opens exactly `php://temp` (or `php://memory`) and is
      file-write (`tempfile.TemporaryFile`, python.yaml L2154), and the closer precedent for a
      buffer that spills to disk is `tempfile.SpooledTemporaryFile`, file-write (python.yaml
      L2143).
    - `tmpfile()` and `new SplTempFileObject()` take no argument that steers the file (only a
      memory limit for the latter), so every call is a file-write point, and any function
      that also holds a default source is in `source-sink` by it.
    - Cost as classified: a literal `php://temp` open gives no point, while the class that opens
      it does. Cost of the alternative (file-write on the row): each such open is a point that
      no input steers. On the corpora: Cacti 1 `tmpfile` line, no `SplTempFileObject`
      (`counts.out`).
21. **ZipArchive's comments and external attributes read back are excluded** (fix round 1).
    - `getArchiveComment`, `getCommentIndex`/`getCommentName` and
      `getExternalAttributesIndex`/`getExternalAttributesName` fall in the `zip.*` remainder,
      while member names, `statIndex`/`statName` and EXIF's comment are source/file-read.
    - Contrary precedent: `archive/tar.Header.Mode` and `Header.Linkname`, source/file-read
      (go.yaml L19-L20), and `zipfile.ZipInfo.external_attr`, source/file-read (python.yaml
      L2602), whose note names the symlink flag and setuid bits. Agreeing: Go's `archive/zip.*`
      remainder (go.yaml L1230) and `zipfile.ZipFile.comment` (python.yaml L24017), excluded.
    - Cost as classified: a zip member's mode bits or symlink flag, read back to restore them,
      give no source. Cost of the alternative: comment reads, display text, become sources.
      Neither corpus calls them (the oracle lists no site for any of the five, by `grep` over
      `scan-results/php-map/regress/<corpus>/oracle.tsv`).
22. **ZipArchive's `setEncryptionName`/`setEncryptionIndex` are excluded while
    `Phar.setSignatureAlgorithm` is crypto/signature** (fix round 1; call 10 excludes the
    first, call 13 maps the second).
    - Both choose an archive's cryptography: the zip's cipher (`ZipArchive::EM_AES_128`, `192`,
      `256`, or the weak `EM_TRAD_PKWARE`; `EM_AES_256` and `EM_TRAD_PKWARE` are defined on
      8.5.12, by `defined()`) and the phar's signature algorithm (MD5, SHA1, …).
    - Cost as classified: a zip encrypted with the traditional method gives no crypto point, so
      a weak-cipher query misses it; the phar's MD5 signature does not. Cost of the alternative:
      crypto/cipher points on archive setters. Neither corpus calls any of the four (the
      oracle lists no site).
23. **A literal `php://input` or `php://stdin` open puts a source and a sink with different
    apis on one line** (Findings 1, as a call).
    - `file_get_contents('php://input')` carries `stream.php://input` source/http-request and
      `standard.file_get_contents` sink/file-read; `fopen('php://stdin', 'r')` carries
      source/ipc and `standard.fopen` sink/file-write. `tools/compose.py` drops a pair only when
      line, end line and api all match (L80, L89-L91), so every function that reads the
      request body or stdin through a literal open is listed in `source-sink` by construction.
    - Cost: each such function is a listed function whose only sink may be the read itself, as
      FreshRSS `initJSON` (Reads). The alternative, a stream row's own literal exempting its
      opener's sink label, needs a generator form; none exists. On the corpora: FreshRSS 4
      `php://input` lines, Cacti 1 `php://input` and 2 `php://stdin` (`counts.out`).

## Limits

1. **No two stream rows overlap, so C90's negative lookahead is empty.** No row of the
   surface's 31 is a prefix of another (`files-10/forms10.out`, (1), over `Index.stream_names()`). The brief's
   fixture for the lookahead between overlapping rows cannot be written; the hand fixture
   checks the `path=` position instead (Deviations 4).
2. **PHP 7.4's phar behaviour is not measured.** Only 8.5.12 is installed; call 3's 7.x
   statement rests on the PHP 8.0 change, not on a run.
3. **What the forms cannot read**: the open mode (call 4), the handle's stream (call 5), a
   runtime URL (call 6), `error_log`'s type (call 12), and the `STDIN`/`STDOUT`/`STDERR`
   constants (call 2).
4. **Inherited methods reach every subclass.** `SplFileInfo.getRealPath`, `getBasename`,
   `getFilename`, `getLinkTarget` and `openFile` are reached on a receiver typed as any of
   its nine subclasses, none with its own row for them (the four directory iterators,
   `SplFileObject`, `SplTempFileObject`, `Phar`, `PharData`, `PharFileInfo`), by the generator's
   `bases=` walk (`Index.subclasses`; `files-10/forms10.out`, (2)).
5. **`PharData` has no `bases=` to `Phar`** in the surface, so each carries its own rows; the
   labels are the same, written twice.
6. **A `foreach` value is untyped.** SplFileInfo's methods on the loop variable of a
   `DirectoryIterator` or a Symfony `Finder` get no point map alone; the overlay reaches them
   (Findings 3: 7 sites).
7. **Functions read before are not re-read.** Group 10 added file points to functions earlier
   slices read (C105 asks for the new functions only); a new file flow in one of them is not
   in this file's reads.
8. **`Phar.offsetGet` and `PharFileInfo.getContent` are effectively unreachable.** A member is
   read as `$phar['x']`, array access, which no method form sees; `$phar['x']->getContent()`
   has a receiver with no type. Their source/file-read points come only from an explicit
   `$phar->offsetGet('x')` and a `PharFileInfo`-typed parameter or `new PharFileInfo`
   (fixture shapes); neither corpus has either.

## Deviations

1. **`witness-10.sh`** (new, outside row 10's file list): the witness of record in two
   stages, staged as `witness-8.sh` with N=10.
   - The slice-8-only check that group 9 has no mapped id is dropped, and slice 9's
     print-only block is not carried.
   - Logs go to `w10-*` files.
2. **`language.exit`'s reason, a group-8 id, is edited** (C143 (1)): its "left to slice 9's
   echo/print decision to revisit" now reads that the print side is left unlabelled because
   the EXIT form cannot read the operand, citing slice-9 judgement call 12. No label changed,
   and an exclusion reason reaches no generated file. `check10.py`'s (3) lists it with
   `standard.fprintf` and `standard.vfprintf`, whose reasons fix round 1 changed (Deviations 6).
3. **`evidence/files-10/`** (new, outside row 10's file list): the probes, counts and checks the
   map's notes, the reads and this file cite. Each probe runs with `$PHP_BIN -n`, exit 0, its
   output kept beside it, with no machine path in it.
4. **The plan disagrees with the surface on C90** (Limits 1): 03-program-design.md's stream form
   writes a negative lookahead for each longer stream row, and the brief asks for a fixture on
   it, but no surface row is a prefix of another. Not edited here; reported.
5. **`04-slices.md` is not edited.** Row 10 lists slice 8's files, which include the C-row
   recording the user's answer on the slice before. That answer is C143, already committed.
6. **`standard.fprintf`'s and `standard.vfprintf`'s reasons, group-9 ids, are edited** (fix
   round 1): they said the stream's open is the point, which group 10's file-write `fwrite`
   makes untrue. Text only: both stay excluded. `check10.py`'s (3) now allows exactly
   `language.exit`, `standard.fprintf` and `standard.vfprintf` to change, and only as excluded
   reasons.

## Checks run here

- `build/validate.py maps/php.yaml`: `ok (0 errors)`; `build/fmt_map.py --check maps/php.yaml`
  exit 0 (after the map change and again after `language.exit`'s reason and the header).
- `files-10/check10.py` against `git show 4dfb5f0:maps/php.yaml` (`check10.out`): (1) 590 ids,
  mapped 144, excluded 446, unreviewed 0; (2) 78 globs, 59 covering group 8 and 19 group 10,
  none two groups; (3) only `language.exit` changed outside group 10 (superseded by fix round 1: the current
  `check10.out` lists `language.exit`, `standard.fprintf` and `standard.vfprintf`, the last two
  reason text only); (4) 0 seed markers in group 10. Exit 0.
- `files-10/cites10.py` (`cites10.out`): 132 distinct citations, each naming the cited api but
  the 3 read by hand (What was built).
- `make generate` (detached): real 736.98 s, exit 0; load 6.55 / 7.26 / 7.04 before, 4.42 /
  5.96 / 6.63 after (`scan-results/php-map/fix10/generate.log`, `generate-load-before.txt`).
  - `coverage/php-coverage.json`: 6016 symbols, mapped 309, excluded 1300, unreviewed 4407
    (slice 9's 165, 854 and 4997, with group 10's 144 and 446).
  - `git status` after it shows only `rules/php/`, `tests/php/generated/` and
    `coverage/php-coverage.json` among generated paths.
- The hand fixtures, each `opengrep scan --test --timeout 0` on its regenerated role file:
  `poi-sink.php` 74/74, `poi-source.php` 28/28, `poi-sanitizer.php` 7/7, `poi-propagator.php`
  9/9, `poi-config.php` 11/11, `poi-crypto.php` 2/2 (`fix10/green-<role>.txt`).
- The PHP rule tests (`tools/test-rules.sh`'s loop restricted to `rules/php/`, a scratch copy,
  `--timeout 0`): `passed=14 failed=0 no-fixture=0`, every PHP rule with a positive
  (`fix10/php-rule-tests.txt`).
- `make php-test` (detached): real 594.83 s, exit 0; `Ran 119 tests … OK (skipped=2)` and
  `Ran 208 tests … OK (skipped=2)`; load 4.38 / 5.82 / 6.56 before, 4.44 / 4.95 / 5.70 after
  (`fix10/php-test.txt`).
- `make regress-php` (detached, timed): above.
- The classification witness's step (1) with N=10 (a scratch copy of its lines,
  `fix10/step1.txt`): `unreviewed exit=0`, `mapped exit=0`, `excluded exit=0`; want 590;
  unreviewed ∩ group 10: 0; decided ∩ group 10: 590; seed exit=0 and seed ∩ group 10: 0.
- The immutability check: `diff=0`, `status=0`.
- The reads' key set: the 13 `- read:` keys above equal `files-10/new-functions.tsv`, and with
  the earlier slices' reads cover both +overlay lists (the witness's reads check, run as a
  scratch copy).
- Backslashes checked with `xxd`: this file holds ten `0x5c` bytes, each in a code span and
  meant: two in the witness's jq key (Reads), three in `basename`'s `a\..\..\b.php`
  (judgement call 9), and the five quoted on this line. The map's added lines hold five: three
  in the same path in `basename`'s note and two in `io.*`'s `Io\Poll\Context`.
- Not run here, by the brief: `make check` and the witness itself.

## tdd lines

The positives' reds are runs against the committed (`4dfb5f0`) rule files, which hold no
group-10 rule (`scan-results/php-map/fix10/red-<role>.txt`). The negatives' reds are mutant role
files, each the regenerated role file with one rule's guard removed
(`scan-results/php-map/fix10/mut/<name>.yaml`, outputs `mut/red-<name>.txt`). Every green is the
run on the rules `make generate` wrote (`green-<role>.txt`), `opengrep scan --test --timeout 0
--config rules/php/poi-<role>.yaml tests/php/poi-<role>.php`.

tdd: hand sink fixture `tests/php/poi-sink.php`, group 10's positives (176-263: the file writers, `php://output`, `php://stderr` and `php://stdout` at `path=`, positional and named, copy, the upload move, PharData and ZipArchive through `new`, the SPL classes through `new` and typed parameters, `getLinkTarget` on a subclass-typed parameter, `readgzfile`, `error_log`, `syslog`) — red: against the committed `rules/php/poi-sink.yaml`: `[00.26][ERROR]: Found rule id mismatch - file=tests/php/poi-sink.php 'ruleid' annotation with no YAML rule=poi-php-sink-deserialize--Phar-PharData, poi-php-sink-deserialize--Phar-PharData-getMetadata, poi-php-sink-deserialize--zip-ZipArchive-open, poi-php-sink-file-read--SPL-DirectoryIterator, poi-php-sink-file-read--SPL-SplFileInfo-getLinkTarget, poi-php-sink-file-read--standard-copy, poi-php-sink-file-read--standard-glob, poi-php-sink-file-read--standard-scandir, poi-php-sink-file-read--zlib-readgzfile, poi-php-sink-file-write--Phar-PharData, poi-php-sink-file-write--Phar-PharData-extractTo, poi-php-sink-file-write--SPL-SplFileObject, poi-php-sink-file-write--SPL-SplFileObject-fwrite, poi-php-sink-file-write--standard-copy, poi-php-sink-file-write--standard-file__put__contents, poi-php-sink-file-write--standard-fopen, poi-php-sink-file-write--standard-fputcsv, poi-php-sink-file-write--standard-fwrite, poi-php-sink-file-write--standard-mkdir, poi-php-sink-file-write--standard-move__uploaded__file, poi-php-sink-file-write--standard-rename, poi-php-sink-file-write--standard-tempnam, poi-php-sink-file-write--standard-unlink, poi-php-sink-file-write--zip-ZipArchive-extractTo, poi-php-sink-file-write--zip-ZipArchive-open, poi-php-sink-html-render--SPL-SplFileObject-fpassthru, poi-php-sink-html-render--stream-php_c_s_soutput, poi-php-sink-log-write--standard-error__log, poi-php-sink-log-write--standard-syslog, poi-php-sink-log-write--stream-php_c_s_sstderr, poi-php-sink-log-write--stream-php_c_s_sstdout` — green: `74/74: ✓ All tests passed`
tdd: poi-sink.php `file_put_contents($path, 'php://output');` (187) gives no `php://output` point: the stream row matches only at a `path=` argument — red: the mutant `mut/output-anyarg.yaml`, the row's rule matching a literal at any argument of `fopen` or `file_put_contents`: `73/74: 1 unit tests did not pass: ✖ poi-php-sink-html-render--stream-php_c_s_soutput missed lines: [], incorrect lines: [187]` — green: the poi-sink.php run above, 74/74
tdd: poi-sink.php `$db->open($dsn);` (232) on an untyped receiver gives no `ZipArchive.open` point — red: the mutant `mut/zipopen-untyped.yaml`, the rule as `$X->open(...)`: `73/74: 1 unit tests did not pass: ✖ poi-php-sink-file-write--zip-ZipArchive-open missed lines: [], incorrect lines: [232]` — green: the poi-sink.php run above, 74/74
tdd: poi-sink.php `$o->fwrite('x');` (255) on an untyped receiver gives no `SplFileObject.fwrite` point — red: the mutant `mut/splfwrite-untyped.yaml`, the rule as `$X->fwrite(...)`: `73/74: 1 unit tests did not pass: ✖ poi-php-sink-file-write--SPL-SplFileObject-fwrite missed lines: [], incorrect lines: [255]` — green: the poi-sink.php run above, 74/74
tdd: hand source fixture `tests/php/poi-source.php`, group 10's positives (the stream and file readers, `php://stdin`, the listing, ZipArchive's names and content, a chained `SplFileObject`, EXIF), and `file_get_contents`'s new source label on the slice-8 lines 21 and 56 — red: against the committed `rules/php/poi-source.yaml`: `[00.06][ERROR]: Found rule id mismatch - file=tests/php/poi-source.php 'ruleid' annotation with no YAML rule=poi-php-source-file-read--SPL-DirectoryIterator, poi-php-source-file-read--SPL-SplFileObject-fgets, poi-php-source-file-read--exif-exif__read__data, poi-php-source-file-read--standard-fgetcsv, poi-php-source-file-read--standard-fgets, poi-php-source-file-read--standard-file__get__contents, poi-php-source-file-read--standard-fread, poi-php-source-file-read--standard-scandir, poi-php-source-file-read--standard-stream__get__contents, poi-php-source-file-read--zip-ZipArchive-getFromName, poi-php-source-file-read--zip-ZipArchive-getNameIndex, poi-php-source-ipc--stream-php_c_s_sstdin` — green: `28/28: ✓ All tests passed`
tdd: poi-source.php `return $o->getFromName('x');` (101) on an untyped receiver gives no `ZipArchive.getFromName` point — red: the mutant `mut/getfromname-untyped.yaml`: `27/28: 1 unit tests did not pass: ✖ poi-php-source-file-read--zip-ZipArchive-getFromName missed lines: [], incorrect lines: [101]` — green: the poi-source.php run above, 28/28
tdd: hand sanitizer fixture `tests/php/poi-sanitizer.php`, group 10's positives (`basename`, `realpath`, `getRealPath` through `new SplFileInfo`, `getFilename` on a `DirectoryIterator` parameter) — red: against the committed `rules/php/poi-sanitizer.yaml`: `[00.05][ERROR]: Found rule id mismatch - file=tests/php/poi-sanitizer.php 'ruleid' annotation with no YAML rule=poi-php-sanitizer-path-normalize--SPL-SplFileInfo-getFilename, poi-php-sanitizer-path-normalize--SPL-SplFileInfo-getRealPath, poi-php-sanitizer-path-normalize--standard-basename, poi-php-sanitizer-path-normalize--standard-realpath` — green: `7/7: ✓ All tests passed`
tdd: poi-sanitizer.php `return $o->getFilename();` (34) on an untyped receiver gives no `SplFileInfo.getFilename` point — red: the mutant `mut/getfilename-untyped.yaml`: `6/7: 1 unit tests did not pass: ✖ poi-php-sanitizer-path-normalize--SPL-SplFileInfo-getFilename missed lines: [], incorrect lines: [34]` — green: the poi-sanitizer.php run above, 7/7
tdd: hand propagator fixture `tests/php/poi-propagator.php`, the decompressors and `stream_copy_to_stream` — red: against the committed `rules/php/poi-propagator.yaml`: `[00.05][ERROR]: Found rule id mismatch - file=tests/php/poi-propagator.php 'ruleid' annotation with no YAML rule=poi-php-propagator-copy--standard-stream__copy__to__stream, poi-php-propagator-copy--zlib-gzinflate, poi-php-propagator-copy--zlib-gzuncompress` — green: `9/9: ✓ All tests passed`
tdd: hand config fixture `tests/php/poi-config.php`, `umask`, `chmod`, `chown` — red: against the committed `rules/php/poi-config.yaml`: `[00.05][ERROR]: Found rule id mismatch - file=tests/php/poi-config.php 'ruleid' annotation with no YAML rule=poi-php-config-permission--standard-chmod, poi-php-config-permission--standard-chown, poi-php-config-permission--standard-umask` — green: `11/11: ✓ All tests passed`
tdd: hand crypto fixture `tests/php/poi-crypto.php` (new), `setSignatureAlgorithm` through `new Phar` and a `PharData` parameter — red: against the committed `rules/php/poi-crypto.yaml`: `0/2: 2 unit tests did not pass: ✖ poi-php-crypto-signature--Phar-Phar-setSignatureAlgorithm ✖ poi-php-crypto-signature--Phar-PharData-setSignatureAlgorithm` — green: `2/2: ✓ All tests passed`

## Fix round 1

The independent label review (C102) returned FIX FIRST: 1 Major, 6 Minor, and 5 label
disagreements for the user. No label changed; the disagreements are judgement calls 17-23,
with call 13 extended, so the calls now number 23.

1. **Major: judgement call 5's cost was false for pipes.** It said the open carries the right
   label; `standard.popen` and `standard.proc_open` (maps/php.yaml L265, L268) carry
   sink/process-exec only, so no point marks a child's output as ipc, and `compose.py`'s
   default sources (L48) never join it to a sink. Call 5's cost now says so, and judgement call
   17 offers source/ipc on both, citing `subprocess.Popen.stdout` (python.yaml L2050),
   `os/exec.Cmd.StdoutPipe` (go.yaml L980), `child_process.ChildProcess.stdout`
   (javascript.yaml L42) and the agreeing `os.popen` (python.yaml L1508), with Cacti's 6
   `popen` and 10 `proc_open` lines. The two group-8 entries are unchanged.
2. **Minor: the `fprintf`/`vfprintf` reasons and the `php://output` note** said the open is
   the point and `fwrite`/`fputcsv` on the handle need no label. Both reasons and the note now
   state the asymmetry (Deviations 6); judgement call 18 offers file-write on `fprintf` and
   `vfprintf`.
3. **Minor: call 15's cost** said a `glob()` listing has its source at `readdir`; `glob` reads
   none, and its names have no source. Corrected, and judgement call 19 states the choice with
   its agreeing (`filepath.Glob`, `glob.glob`) and disagreeing (`os.listdir`,
   `fs.readdirSync`) precedent.
4. **Minor: wrong `args`.** `zlib.inflate_add` [0] → [1] (argument 0 is the
   `InflateContext`) and `zip.ZipArchive.addFile` [0, 1] → [0] (argument 1 is the entry name
   in the archive). `files-10/args10.py` then put every group-10 `args` list beside the stub
   parameter names (`stub-params.php` over the pinned phar's phpstorm-stubs, the surface's own
   source): **101 lists checked** before this round, 100 after (`args10.out`, 0 indexes past a
   signature). By the same rule, seven more were changed, nine lists in all:
   - `Phar.extractTo`, `PharData.extractTo` and `ZipArchive.extractTo` [0, 1] → [0]: argument 1
     is `$files`, member names inside the archive;
   - `Phar.buildFromIterator` and `PharData.buildFromIterator` [0, 1] → [0]: argument 1 is
     `$baseDirectory`, a prefix stripped from the names stored, not a path read;
   - `SplFileInfo.openFile` [0] → none: argument 0 is `$mode`; the path is the receiver's, as
     `pathlib.Path.open` (python.yaml L1577) has no `args`, and `fopen`'s mode is not in its
     `args`;
   - `standard.ftruncate` [0, 1] → [1]: argument 0 is the stream handle, which `fwrite` [1] and
     `SplFileObject.ftruncate` [0] (`$size`) leave out.

   The other 92 lists name the parameter their note describes.
5. **Minor: the `extractTo` notes claimed confinement the probe had not measured**: every name
   went through `addFromString`. `files-10/extract-probe.php` writes the archives byte by byte
   (`$PHP_BIN -n`, exit 0, `extract-probe.out`), on 8.5.12 with libzip 1.12.1:
   - a tar opened by `PharData`, and the same names in a signed tar-based phar with a stub
     opened by `Phar`: `../evil.txt` and `sub/../../evil2.txt` were written inside the target
     as `evil.txt` and `evil2.txt`, and an absolute name under the target with its whole path;
   - a zip opened by `ZipArchive`: the same three results, with `getNameIndex` returning the
     raw names;
   - a `PharData` tar with a symbolic-link member `up` → `..` and then `up/evil3.txt`: `up`
     was written as a plain file, and `up/evil3.txt` failed with a `PharException`;
   - no write left the target. Hard links and a symbolic link already on disk under the target
     were not probed.

   The three `extractTo` notes now say this; the labels are unchanged. Nothing escaped, so
   there is no new Findings item.
6. **Minor: `Phar.offsetGet` and `PharFileInfo.getContent` are effectively unreachable** (array
   access, and an untyped receiver after it): Limits 8.
7. **Minor: `standard.closedir` and `rewinddir`'s reasons** read "…; it an open stream"; now
   "…, an open stream: no data in or out".
8. **The user's calls, added with costs**: 17 (pipes, item 1), 18 (`fprintf`, item 2), 19
   (`glob`, item 3), 20 (`php://temp` against `SplTempFileObject` and
   `tempfile.SpooledTemporaryFile`, and the unsteered `tmpfile`), 21 (ZipArchive's comments and
   external attributes against `archive/tar.Header.Mode`/`Linkname` and
   `zipfile.ZipInfo.external_attr`), 22 (`setEncryptionName`/`Index` against
   `setSignatureAlgorithm`), 23 (Findings 1: a literal `php://input` or `php://stdin` open
   lists its function in `source-sink` by construction); call 13 now offers `webPhar` as
   code-eval, as `include` (maps/php.yaml L163).

No rule's pattern changed (notes and `args` are rule metadata), so no fixture changed and no
tdd line changed; the regenerated rules pass the same rule tests.

### Checks run here (fix round 1)

- `build/validate.py maps/php.yaml`: `ok (0 errors)`; `build/fmt_map.py --check maps/php.yaml`
  exit 0.
- `files-10/check10.py` against `git show 4dfb5f0:maps/php.yaml` (`check10.out`): (1) 590 ids,
  mapped 144, excluded 446, unreviewed 0; (2) 78 globs, 59 group 8 and 19 group 10; (3) the ids
  outside group 10 that changed are `language.exit`, `standard.fprintf` and
  `standard.vfprintf`, each an excluded reason; (4) 0 seed markers. Exit 0.
- `files-10/cites10.py`: unchanged, 132 distinct citations, 3 read by hand (it reads group 10's
  notes and `language.exit`'s; the `fprintf` reasons cite the same two lines as before).
- `files-10/args10.py` (`args10.out`): 100 `args` lists, 0 indexes past a signature, exit 0.
- `files-10/extract-probe.php`: `$PHP_BIN -n` in an empty scratch directory, exit 0; the output
  holds no machine path (`grep` for the home and temporary prefixes: 0).
- `files-10/counts.sh` re-run with its section (e): exit 0; the lines before (e) are identical
  to the earlier `counts.out` (`diff`).
- `make generate` (detached): `11:59.17 total`, exit 0; load 4.27 / 5.45 / 5.62 before, 8.02 /
  6.39 / 5.79 after; `maps/php.yaml: 338 rules in 7 role files; 7 fixture files`
  (`scan-results/php-map/fix10r1/generate.log`, `generate-load-before.txt`).
  - `coverage/php-coverage.json`: 6016 symbols, mapped 309, excluded 1300, unreviewed 4407,
    as before the round.
- The PHP rule tests (the same scratch copy of `tools/test-rules.sh`'s loop over `rules/php/`,
  `--timeout 0`): `passed=14 failed=0 no-fixture=0`, exit 0 (`fix10r1/php-rule-tests.txt`).
- An interrupted regeneration: after the rule tests, a shell command of mine expanded backquoted
  text as commands and started a second `make generate`, which I stopped by PID about two
  minutes in. It had deleted 112 files under `tests/javascript/generated/`. A third `make
  generate` was run to completion to restore the tree: `12:00.79 total`, exit 0, load 7.96 /
  6.69 / 6.01 before and 5.44 / 5.55 / 5.73 after (`fix10r1/generate2.log`), the same `338 rules
  in 7 role files` and coverage line. After it, `git status` shows no generated path changed
  outside `rules/php/`, `tests/php/generated/` and `coverage/php-coverage.json`; the
  immutability check gives `diff=0`, `status=0` (`fix10r1/immutability.txt`); and the PHP rule
  tests, re-run on its output, give `passed=14 failed=0 no-fixture=0`, exit 0
  (`fix10r1/php-rule-tests-2.txt`).
- Backslashes: the round added none to this file or to the map (`grep -o` counts 10 and 5, as
  before).
- Not run here, by the brief: the regress, `make check` and the witness.

## Witness of record

`bash docs/plans/php-map/evidence/witness-10.sh scan-results/php-map/w10 a`, then `… b`, run by the main agent on 2026-11-21 after fix round 1. Between the stages the main agent set this file's `- time:` line, the `regress-php` heading and the per-corpus times from stage a's logs; the `- recall:` and `- read:` lines were engineering's and matched unchanged.

- Stage a, 19:49:46–19:52:05 (load 4.69 / 5.34 / 5.64 at the start):
  - (2) `make regress-php` exit=0, real 139.43 s, `uptime` after 13.81 / 8.07 / 6.65. `== freshrss` 1, `== cacti` 1; `source-sink` map 32 and +overlay 32 (FreshRSS), map 238 and +overlay 238 (Cacti).
- Stage b, 19:53:20–22:06:19 (load 8.61 / 7.73 / 6.63 at the start):
  - (1) `unreviewed exit=0`, `mapped exit=0`, `excluded exit=0`; want 590; unreviewed ∩ group 10: 0; decided ∩ group 10: 590; seed exit=0 and seed ∩ group 10: 0.
  - (3) recall lines 4; time line 1; `139.43 13.81/8.07/6.65` and its grep 1; over 0, `time-watch=0`; the recall lines match 4; no `mismatch`, `missing` or `count`; unread 0. The recall watch: 0 +overlay lines under 90%, `recall-watch=0`.
  - (4) the `### Judgement calls` heading 1.
  - The immutability check: diff=0, status=0.
  - (2) `make check` exit=0, 19:53:20–22:06:19, real 7,979.19 s: `Ran 840 tests in 4824.189s`, `OK (skipped=116)`, `--- passed=350 failed=0 no-fixture=0 ---`. Load average after: 2.56 / 2.48 / 2.83.
  - The immutability check after `make check`: diff=0, status=0.

Stage a's first run (from 19:06:10, real 145.54 s) used the rules from before fix round 1's regeneration, which changed only rule metadata (notes and `args`); it is kept in `scan-results/php-map/w10-pre-fix1/`. Logs of record: `scan-results/php-map/w10/` (`w10-a.txt`, `php-regress.txt`, `php-load.txt`, `w10-short.txt`, `w10-check.log`, `w10-b-stdout.txt`), uncommitted.

## Reviews

- **code-review**: the independent label review (C102), a fresh `sf-code-review` that checked every new mapped entry's labels against `schema/roles.yaml` and the earlier maps' precedent, the exclusions and globs, the judgement calls, the reads, the probes and the fixtures. The tdd lines were forwarded to it verbatim.
  - Round 1: FIX FIRST, 1 Major, 6 Minor and 5 label disagreements; no label was found wrong. Every item and its fix is in Fix round 1 above; the disagreements became judgement calls 17–23 and call 13's `webPhar` alternative.
  - Re-check after fix round 1: FIX FIRST, 1 Major and 1 Minor, both text. The Major: judgement call 17's alternative cost misstated `compose.py`, which drops a second point with the same line and the same api (`point()` L79–L80, L91), so a source/ipc label on `popen`/`proc_open` would be dropped at the open as `shell_exec`'s is. The Minor: two counts left stale by the round (Fix round 1 item 4's changed lists, now "seven more were changed, nine lists in all", and the Checks bullet for `check10.py` (3), now marked superseded). The main agent corrected the text; no map, rule or fixture changed.
  - Second re-check: SHIP. Both findings fixed, and nothing else changed.
- **qa** (sf-verification): NOT VERIFIED on one stale claim only. Three passages (What was built's first bullet and its `check10.py` sub-bullet, and Deviations 2) still said `language.exit` was the only id outside group 10 that changed, while `check10.out`'s (3) and Deviations 6 list `standard.fprintf` and `standard.vfprintf` too, both excluded reasons only. It found the map correct (no disposition or label changed outside group 10) and found sound: every acceptance item, recounted with `build/coverage.py` (590 ids, 144 mapped, 446 excluded, 0 unreviewed; totals 6016 = 309 + 1300 + 4407); C143 (1) and (2); the witness of record against the logs; the counts, with `counts.sh`, `check10.py`, `cites10.py`, `args10.py`, `tally10.py` and `forms10.py` re-run and identical to their `.out` files; the reads (13 new functions, 0 unread, four spot-checked against the corpus); every cited precedent line; the tdd outputs; and the six hand fixtures re-run (74/74, 28/28, 7/7, 9/9, 11/11, 2/2). The main agent corrected the three passages.
  - Re-check: VERIFIED. The three passages now name all three ids; no passage says `language.exit` is the only change; `maps/php.yaml`'s sha256 unchanged; the witness's checks on this file still match.
