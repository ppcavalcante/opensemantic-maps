**Status: witnessed** (stage a and stage b in `scan-results/php-map/w7/`; see Witness of record). Evidence only: no file under `maps/`, `build/`, `tools/`,
`rules/`, `tests/` or the Makefile changed. The measured lines below are the witness of record's stage a (engineering's run beside them
where it differs); stage b compared them with that run. The recommendation is GO (`feasibility-1.md`); the decision is yours (C98).

## What was built

Slice 7 reports, before any classification, whether the bars look reachable with the seed map
and the committed forms (C98, C115), and fixes which classification slice decides each surface
id (C97, C121).

- **`docs/plans/php-map/evidence/feasibility.py`** (new; C98, C115).
  - Prints, per corpus (freshrss, then cacti), `feasibility <corpus> map F/T (P%)`,
    `… +overlay F/T (P%)`, `… claimed-shape share F/T (P%)` and `… partial-parse N`, then
    `feasibility forms V`.
  - map and +overlay are the `TOTAL` lines of the regress's
    `scan-results/php-map/regress/<corpus>/php.recall-map.txt` and `php.recall-overlay.txt`,
    the lines `make regress-php` echoes (C108).
  - The claimed-shape share is slice-6.md's `- synthetic recall: <corpus> map F/T P%` line
    (C115), taken only if the `- synthetic:` line beside it names the committed `FORMS`.
    Slice 6's witness log (`scan-results/php-map/w6b/php-synth.txt`) must hold the same line,
    and its `oracle sha256` must equal this regress's `oracle.tsv`: the share was scored
    against the same oracle. Since fix round 1 (code review Minor 1), also:
    - the log's `synthetic detail:` line for the corpus says `scan exit 0` and ends
      `rule parse errors 0` (a finished scan that loaded every rule, C139);
    - each digest of `build/` and the surface in `scan-results/php-map/synthetic/rules.manifest`
      equals the file now (the rules came from today's generator);
    - the recall file the scan of those rules wrote, `synthetic/<corpus>/recall-map.txt`, is
      newer than the manifest and holds the same TOTAL F/T.

    So slice-6.md's earlier runs no longer pass: the pre-C139 first witness (same FORMS and
    oracle, 7108/7872; its own log with slice-6.md's lines set to it is refused on the TOTAL),
    and the runs with `scan exit 2` and `rule parse errors 3`.
  - **partial-parse, defined**: the number of distinct `path` values among `scan.json`'s error
    records whose `type` is `PartialParsing` (the engine's `["PartialParsing", spans]` or the
    bare string): files the engine parsed only in part. One record per file today, so it equals
    feed's `partial parse:` line; the distinct count does not rely on that.
  - **forms**: `php.FORMS` as `<function>/<method>/guards-<on|off>`.
  - **Stale outputs are refused** (CLAUDE.md, "Regenerate every input before comparing"). The
    regress records no digest of the rules it ran, and slice 5's outputs were made by the regex
    forms before C135 regenerated `rules/php/`. So `--stamp`, run right before
    `make regress-php`, writes `scan-results/php-map/regress/feasibility-inputs.sha256`: the
    sha256 of each of the 53 tracked inputs the numbers depend on, as `git ls-files` lists them (`rules/php/`,
    `maps/php.yaml`, the surface, the Makefile, `engine.yaml`, `corpus.yaml`, `build/`, and
    `tools/recall.py`, `feed.py`, `compose.py`, `scan.sh`, `corpus.py`, `limit.py`,
    `phpdeps.py`, `oracle/php/`). Without `--stamp` the script refuses unless:
    1. `rules/php/` and `maps/php.yaml` are the committed ones (`git status --porcelain`
       empty, untracked files included);
    2. the inputs' paths and digests equal the stamp's;
    3. no input's mtime is later than the stamp's (no change and change back in between);
    4. every output it reads (`files`, `scan.json`, `feed.json`, `oracle.tsv` and both recall
       files, per corpus) is newer than the stamp. The regress removes each corpus directory
       first, so these were written by a run on the stamped inputs.

    What it cannot see is an mtime set back by hand (`touch -t`, `cp -p` of an old tree), or
    a change to an untracked input (Limits 1).
  - It exits 1 with nothing on stdout on any missing, empty, stale or malformed input: every
    check runs before the first line is printed. A recall file with 0 oracle sites, a scan
    with no scanned paths or a path count unlike the regress's `files` list, and an empty stamp
    are refused.
- **`docs/plans/php-map/evidence/feasibility-1.md`** (new): the lines verbatim, what each
  number is and the bars it bears on, the misses read per corpus, the C46 fallback, the
  partially parsed files named, and `## Recommendation` with `verdict: GO`.
- **`docs/plans/php-map/evidence/class-groups.py`** (new; C97, C121) and its output
  **`class-groups.tsv`** (new): `<group>\t<id>` for each of the 6,016 surface ids, groups 8-15,
  sorted by group, then by id in code-point order.
  - An id's package is its first dot-separated segment, one of the surface's 73. 66 go whole to one group
    (`PACKAGES`); 7 mixed ones are split by named rules (`MIXED`), each ending in an explicit
    default: `language`, `stream`, `Core`, `SPL`, `mbstring`, `gmp` and `standard`. The rules
    and their reasons are in the script's comments, and the borderline ones below.
  - It exits 1 on an id whose package is in neither table, a table package or rule name not in
    the surface (a typo would silently move ids to a default), a name in two rules, an empty
    group, or an empty surface.
  - The surface's 6,016 rows hold 6,016 distinct ids (`grep -v '^#' … | cut -f1 | sort -u |
    wc -l`). The script prints each id once regardless.
- **`docs/plans/php-map/evidence/witness-7.sh`** (new; Deviations 1-2), staged like witness-5.sh.

## Measurements

### `make regress-php` (witness: exit 0; real 136.09 s; load 5.94 / 7.02 / 6.58 before, `uptime` right after 28.02 / 14.17 / 9.39. Engineering's run: real 109.47 s, load 13.80 / 9.43 / 6.17 after)

`scan-results/php-map/w7/` (`w7-a.txt`, `php-regress.txt`, `php-load.txt`), 2026-11-20
04:44:23–04:46:39 CET (engineering's: `scan-results/php-map/w7-eng/`, 04:31:44–04:33:33), after `feasibility.py --stamp`, on HEAD 08774d0's rules (`literal/literal/
guards-off`).

- FreshRSS: oracle 21.8 s, scan 1.9 s (engineering's run: 23.1 s, 2.2 s) (`299 findings, 9 errors`); engine errors 9, partial
  parse 9. map 149/149, +overlay 149/149 (293 points, 92 over-matches, C133's as in slice 5).
  Floor `0/0` and `0/0`; 1 phpcs marker with no listed code. `source-sink` map 0, +overlay 0.
- Cacti: oracle 98.9 s, scan 7.9 s (engineering's run: 71.8 s, 7.0 s) (`176 findings, 0 errors`); engine errors 0, partial parse
  0. map 172/173 (the miss is `lib/database.php:1450`, as in slice 5), +overlay 173/173. Floor
  `0/0` and `0/0`. `source-sink` map 0, +overlay 0.

- recall: freshrss map 149/149 100.0%
- recall: freshrss +overlay 149/149 100.0%
- recall: cacti map 172/173 99.4%
- recall: cacti +overlay 173/173 100.0%
- time: oracle freshrss 21.8 s, oracle cacti 98.9 s, scan freshrss 1.9 s, scan cacti 7.9 s, regress 136.09 s, load 28.02/14.17/9.39

No value is over half its limit (`ORACLE_SECONDS` 1,800; `SCAN_SECONDS` 1,800; Cacti's
`SCAN_SECONDS_cacti` 3,600), so no time watch is opened. The recall watch starts in slice 8
(C103).

### The feasibility lines

`.venv/bin/python docs/plans/php-map/evidence/feasibility.py`, exit 0, on the run above:

```
feasibility freshrss map 149/149 (100.0%)
feasibility freshrss +overlay 149/149 (100.0%)
feasibility freshrss claimed-shape share 7133/7872 (90.6%)
feasibility freshrss partial-parse 9
feasibility cacti map 172/173 (99.4%)
feasibility cacti +overlay 173/173 (100.0%)
feasibility cacti claimed-shape share 19788/19865 (99.6%)
feasibility cacti partial-parse 0
feasibility forms literal/literal/guards-off
```

Before the regress, on slice 5's outputs, it exited 1: first `no stamp`, then, once stamped,
`…/regress/freshrss/files: written before the stamp (a stale regress output)`.

### The class groups

`class-groups.py` twice, `cmp` of the two outputs 0 (again after fix round 1 moved
`standard.readfile`, `highlight_file` and `show_source` from 10 to 9); the step (3) checks: `cmp` with the
committed TSV exit 0, 0 ids twice, the diff against the surface's `sort -u` ids empty, groups
`8 9 10 11 12 13 14 15`, and 0 mapped seed ids in group 9 (C104).

| Group | Ids | Packages |
|---|---|---|
| 8 request input and process | 962 | Reflection 344, Core 220, standard 75, com_dotnet 48, session 44, FFI 43, posix 41, pcntl 33, readline 13, superglobals 13, phpdbg 11, apache 10, filter 9, sysvmsg 9, sysvshm 9, opcache 8, language 7, shmop 7, SPL 6, sysvsem 6, litespeed 3, fpm 2, stream 1 |
| 9 output | 51 | standard 48, language 2, Core 1 |
| 10 files and streams | 590 | standard 161, Phar 146, SPL 99, zip 73, zlib 35, io 34, stream 15, fileinfo 12, bz2 10, exif 5 |
| 11 network and URLs | 544 | uri 121, imap 81, soap 67, snmp 65, curl 59, standard 54, sockets 44, ftp 37, stream 15, mbstring 1 |
| 12 databases | 802 | mysqli 241, oci8 168, pgsql 126, PDO 88, ldap 64, odbc 50, sqlite3 49, dba 16 |
| 13 crypto and randomness | 341 | sodium 154, openssl 88, random 55, hash 25, standard 15, gmp 4 |
| 14 parsing, serialization and XML | 958 | dom 588, xmlwriter 88, tidy 69, xmlreader 43, SimpleXML 41, xml 23, standard 19, xsl 18, json 15, libxml 15, xmlrpc 14, tokenizer 13, pcre 11, mbstring 1 |
| 15 everything else | 1,768 | intl 542, SPL 384, standard 276, date 188, gd 115, mbstring 77, gmp 54, bcmath 34, enchant 27, pspell 21, calendar 18, ctype 11, iconv 11, gettext 10 |

The 6,016 sum to the surface. The mixed packages' splits: `standard` 8:75, 9:48, 10:161,
11:54, 13:15, 14:19, 15:276; `Core` 8:220, 9:1; `SPL` 8:6, 10:99, 15:384; `language` 8:7,
9:2; `stream` 8:1, 10:15, 11:15; `mbstring` 11:1, 14:1, 15:77; `gmp` 13:4, 15:54.

The 13 mapped seed ids fall in groups 8 (`language.backtick`, `language.eval`,
`standard.exec`, `stream.php://input`, the four superglobals), 12 (the four `PDO` ids) and 14
(`standard.unserialize`); the seed exclusion `standard.abs` in 15. None is in 9.

The synthetic map's recall by group, from slice 6's `synthetic/<corpus>/recall-map.txt` rows
(FreshRSS, Cacti): 8 97.2%, 99.7%; 9 91.9%, 100.0%; 10 98.0%, 99.5%; 11 100.0%, 99.1%;
12 1.4%, 89.0%; 13 100.0%, 100.0%; 14 91.4%, 96.9%; 15 99.2%, 99.8% (counts in
feasibility-1.md).

### Reads

`source-sink` +overlay is 0 functions on both corpora, as in slice 5, so no function is new and
there is no `- read:` line. Checked from the records too: no non-test function in either
`poi.jsonl` (299 and 176 points) holds both a source and a sink point. The reads check
(`comm -23`) prints 0.

## Findings

1. **The literal forms change nothing on the seed's ids.** All four recall lines and both
   `source-sink` counts equal slice 5's, made under the regex forms. The points are 202/293
   and 174/176, as there.
2. **FreshRSS's 9 partially parsed files hide 231 `echo` sites** from any rule, map or overlay.
   Seven files use a multi-argument short echo (`<?= $a, $b ?>`, probe-2 §1). The others are
   `final readonly class` (`ViewMode.php:7`) and a `match` arm with a trailing comma
   (`Themes.php:191`). `echo` alone is 2259/2492 (90.6%) in the synthetic map
   (feasibility-1.md).
3. **FreshRSS's database calls are a map-alone blind spot.** Group 12 is 6/414 (1.4%) map
   alone: the receivers are `$this->pdo`, a `Minz_Pdo` property, and the statements it
   prepares. The seed's +overlay already reached the three `PDO` methods. For 498 of the 507
   non-echo synthetic misses, the oracle has the receiver fact the overlay builds from; whether
   the rules match is measured in slice 12.

## Limits

1. **The stamp covers the tracked inputs only, and trusts mtimes.**
   - Only the git-tracked inputs are hashed. Not checked: the engine binary in `../opengrep`
     (`engine.yaml` is hashed, not the build it names), `PHP_BIN`, `.php-tool/phpstan.phar`
     (`phar.lock` is hashed), `.php-deps/` and the `corpus/` checkouts. The regress verifies
     the deps and the corpora itself (`phpdeps verify`, `corpus.py verify`).
   - Checks 3 and 4 compare modification times; an mtime set back by hand defeats them. Check
     2's digests still catch any content change to a tracked input since the stamp.
2. **The claimed-shape share reads slice 6's uncommitted outputs**: its log
   (`scan-results/php-map/w6b/php-synth.txt`) for the detail line, and
   `scan-results/php-map/synthetic/` for the manifest and the recall files. Without them the
   script exits 1. slice-6.md's code blocks keep earlier runs' detail lines, not the witness of
   record's.
3. **The overlay's reach on the synthetic misses is estimated from the oracle's facts**, not
   measured by rules (feasibility-1.md).
4. **partial-parse counts files, not sites.** Which sites a partial file loses depends on where
   the parser stops; the 231 `echo` sites were found by joining the synthetic points with the
   oracle.
5. **A later surface's new `standard` ids fall to group 15 silently**, by the explicit default.
   New packages, and rule names that leave the surface, make the script exit 1.
6. **`Core.die`**: the generator refuses it (C139), so group 8's slice decides it as an
   exclusion or beside `language.exit`, not as a rule.

## Deviations

1. **Witness order and the stamp.** The Slice 7 block lists step (1), feasibility, before step
   (4), the regress, but feasibility reads the regress's outputs and refuses ones older than
   its stamp. So `witness-7.sh` stage a runs `feasibility.py --stamp`, then step (4)'s timed
   regress and `uptime`, then step (1). The plan's step (1) call is unchanged. Stage b runs the
   script again on the same outputs and compares it with stage a's lines (`cmp`), and adds one
   grep: `feasibility-1.md` quotes each printed line verbatim (prints 9).
2. **Files outside row 7's list**: `witness-7.sh`, as slices 5 and 6 added theirs; and
   `scan-results/php-map/regress/feasibility-inputs.sha256`, the stamp, uncommitted beside the
   regress outputs.
3. **`feasibility.py` has a `--stamp` mode and four path options** (`--regress`, `--slice6`,
   `--synth-log`, `--manifest`, defaulting to the plan's paths), beyond the witness's
   no-argument call.
4. **No `tdd-slice-7.md`.** The slice is evidence scripts; the tdd lines are below only.

## Judgement calls to confirm

The group assignment (C97, C121). The script's comments hold every rule; these are the calls
the plan does not settle.

1. **`standard`, by name** (C97: "`standard` mixes effects").
   - Group 8 (75): exec and its shell escapes; the environment, ini settings and the include
     path; the process's identity and lifetime; the request's headers and body
     (`getallheaders`, `apache_request_headers`, `request_parse_body`, `get_browser`,
     `connection_*`); dynamic code (`call_user_func*`, `forward_static_call*`, `extract`,
     `constant`, `assert`, `dl`, the tick and shutdown functions); error state; `ftok`; and
     the stubs' `PS_UNRESERVE_PREFIX_eval`, `_exit`, `_die`, `___halt_compiler`.
   - Group 9 (48): the printf family whole. `sprintf` and `vsprintf` return a string, and
     `fprintf` and `vfprintf` write to a stream; they are decided with `printf`. Also the
     dumpers, output buffering and `flush`; the functions that write a stream's or a file's bytes
     to the output, `fpassthru`, `readfile`, `highlight_file` and `show_source` (moved from 10 in
     fix round 1, C121's wording: their file read is decided with their output write);
     `phpinfo`, `phpcredits` and `highlight_string`; the response's status, headers and cookies (`header*`,
     `http_response_code`, `setcookie`, `setrawcookie`); and the HTML encoders that guard
     output (`htmlspecialchars` and kin, `strip_tags`, `nl2br`), as `escapeshellarg` sits with
     `exec`.
   - Group 10 (161): paths, files, directories, local streams and stream filters. Among them,
     the functions that take a path and parse its file (`php_strip_whitespace`,
     `getimagesize`, `iptcembed`); the upload checks
     `is_uploaded_file`, `move_uploaded_file`; and the loggers `error_log`, `syslog`,
     `openlog`, `closelog`.
   - Group 11 (54): DNS, sockets, `mail`, `get_headers`, `get_meta_tags`, URL encoding and
     `parse_url`, and the stream contexts (where TLS verification and HTTP options are set).
   - Group 13 (15): `crypt`, `password_*`, `md5`, `sha1`, `crc32`, `md5_file`, `sha1_file`,
     `uniqid`, `array_rand`, `shuffle`, `str_shuffle`.
   - Group 14 (19): `serialize`, `unserialize` and `__PHP_Incomplete_Class`, base64, hex,
     uuencode, quoted-printable, `pack`/`unpack`, `parse_ini_file` (with `parse_ini_string`),
     `parse_str`, `str_getcsv`, `iptcparse`.
   - Group 15 (276, the default): strings, arrays, sorting, math, types, sleep and memory,
     `Generator`, the enums and the stubs' other helpers. `addslashes`, `quotemeta` and
     `intval`, used as escapers, stay here, as do the callback-taking array functions
     (`array_map`, `usort`).
   - `system` and `passthru` print the command's output, but stay in 8 with the exec family,
     as `exit`/`die` (call 2) do.
   - `getimagesize` (10) and `getimagesizefromstring` (15) are one family split by its input:
     a path, or a string in memory.
2. **Core** stays in 8 (C97) but for `debug_print_backtrace`, in 9: it writes to the output,
   C121's effect. `Core.exit`/`die` and `language.exit`, which print a status string, stay in 8.
3. **Streams**: `php://input` is in 8, the request body beside the superglobals; the 15
   network schemes are in 11; `php://stdin`, `stdout`, `stderr` and `output` stay in 10 with
   the other wrappers. `php://output` writes to the output, C121's effect, but stays out of 9
   for the reason call 5's last list gives: C121 names `standard`'s functions.
4. **SPL**: the 7 file and directory classes are in 10; the 6 `spl_autoload*` functions in 8,
   since they load code as `include` does; the rest in 15.
5. **Packages C97 does not name**: `readline`, `com_dotnet`, `opcache`, `shmop` and the three
   `sysv*` in 8; `io`, `exif`, `fileinfo`, `Phar`, `zip`, `bz2` and `zlib` in 10; `uri` in
   11; `ldap` and `dba` in 12; `pcre`, `tokenizer`, `tidy` and `xmlrpc` in 14; `gd` and `intl`
   in 15. `mbstring` goes to 15 but for `mb_send_mail` (11) and `mb_parse_str` (14); `gmp` to
   15 but for its 4 `gmp_random*` (13). Splitting by package leaves these effects across
   groups, for you to confirm:
   - **The unserialize hooks** follow their class's group: the 50 `unserialize`,
     `__unserialize` and `__wakeup` ids spread over groups 8 and 10-15 (8: 3, 10: 2, 11: 3,
     12: 2, 13: 6, 14: 4, 15: 30; `awk` over class-groups.tsv). Among them are
     `Core.Serializable.unserialize` (8), `SPL.SplFileInfo.__wakeup` and
     `zip.ZipArchive.__unserialize` (10), `curl.CURLFile.__wakeup` and the `uri` ones (11),
     `PDO.PDO.__wakeup`/`PDOStatement.__wakeup` (12), the 4 `random` ones, `HashContext` and
     `Openssl\Session` (13), `dom`'s (14), and `SPL.ArrayObject`/`ArrayIterator`/
     `SplObjectStorage.unserialize` with the stubs' `standard.___PHPSTORM_HELPERS\object.__wakeup`
     and `__unserialize` (15). The deserializers themselves are `standard.unserialize` (14) and
     `session.session_decode` (8, a session-format deserializer).
   - **Regular expressions**: the 25 `mbstring.mb_ereg*`/`mbereg*` functions and the 11
     `SPL.RegexIterator` ids are in 15, `pcre` in 14.
   - **gd's file readers and writers** (the 14 `imagecreatefrom*`, and `imagepng($im, $path)`
     and the other `image<format>` writers) are in 15, while `exif` and `fileinfo`, which also
     read image files, are in 10.
   - **Functions that print outside `standard`**: zlib's `gzpassthru` and `readgzfile` (10),
     `com_dotnet.com_print_typeinfo` (8) and gd's `image<format>` writers without a file name
     (15) write to the output, and the output-buffer handlers `zlib.ob_gzhandler` (10),
     `tidy.ob_tidyhandler` (14), `iconv.ob_iconv_handler`, `mbstring.mb_output_handler` and
     `mbstring.mb_http_output` (15), siblings of `standard.ob_*` (9), filter it. They all stay outside 9, since C121 names only `standard`'s functions
     (and `debug_print_backtrace`, call 2).

## Checks run here

- `feasibility.py` before the regress: exit 1 (`no stamp`), and after `--stamp` exit 1 on slice
  5's outputs (stale). `--stamp`: 53 inputs. After the regress: exit 0, the 9 lines above.
- Refusals on a scratch copy of the regress directory (`cp -Rp`), each exit 1 with nothing on
  stdout: a wrong digest in the stamp, an empty stamp, a stamp older than the inputs, no
  `TOTAL` line, 0 oracle sites, malformed `scan.json`, no scanned paths, a missing
  `feed.json`, an `oracle.tsv` older than the stamp, slice-6 lines naming other forms, a
  slice-6 recall line not in the log, another oracle sha256. The unchanged copy exits 0.
- `make regress-php` once, detached and timed (above).
- Fix round 1 (the witness's `make check` running detached; no make, regress or `--stamp` run):
  - `feasibility.py`'s new checks, red by mutation, each exit 1 with nothing on stdout: the
    Cacti detail line with `scan exit 2`; the FreshRSS one with `rule parse errors 3`; the
    FreshRSS one without the `rule parse errors` field (the form of runs 1-2); the manifest's
    `build/generate.py` digest changed; its surface digest changed; its `build/` lines removed;
    and the pre-C139 first witness's log (`scan-results/php-map/w6/php-synth.txt`) with
    slice-6.md's recall lines set to its 7108/7872 and 19779/19865 (refused on
    `synthetic/freshrss/recall-map.txt`'s TOTAL). Green on the real inputs: exit 0, the same
    9 lines, `cmp` equal to `scan-results/php-map/w7/php-feas.txt`.
  - The step (1)-(3) checks: (1) exit 0, the greps 2, 2, 2, 2, 1; (2) 1; (3) `cmp` exit 0, 0
    ids twice, the diff empty, `8 9 10 11 12 13 14 15`, 0 mapped seed ids in group 9.
  - Engineering's feasibility output, first written to a scratch file, is now kept as
    `scan-results/php-map/w7-eng/php-feas.txt` (`cmp` equal to the witness's).
- `class-groups.py` twice and the step (3) checks (above). Refusals through the module with one
  table changed, each exit 1 with nothing on stdout: a package left out, a typo in a
  `standard` rule, a package not in the surface, a name in two rules, an empty group 13, and a
  surface with no ids.
- The step (4) regress-lines and reads checks against engineering's logs, with `S` this file:
  recall lines 4, time line 1, the regress-seconds-and-load grep 1, over 0 and `time-watch=0`,
  the recall lines match 4, no `mismatch`, no `missing` or `count`, unread 0.
- The immutability check: diff=0, status=0.
- `bash -n witness-7.sh`: 0.
- Not run, as asked: `make check` and the witness itself.

## tdd lines

tdd: feasibility.py refuses stale regress outputs (CLAUDE.md, "Regenerate every input before comparing") — red: on slice 5's regex-form outputs, before the regress, `.venv/bin/python docs/plans/php-map/evidence/feasibility.py` exit 1, `…/regress/feasibility-inputs.sha256: no stamp (run --stamp right before make regress-php)`, and after `--stamp`, exit 1, `…/regress/freshrss/files: written before the stamp (a stale regress output)`, nothing on stdout. Red not observed before the code: the script was written with the check, and the red is its refusal of the real stale outputs — green: after `make regress-php`, exit 0 and the 9 lines
tdd: feasibility.py refuses missing, empty and malformed inputs — red not observed before the code: written with the checks. Seen by mutation of a `cp -Rp` copy of the regress directory: 12 cases each exit 1 with nothing on stdout (Checks run here) — green: the unchanged copy exit 0
tdd: feasibility.py ties the claimed-shape share to a scan of today's generator that exited 0 with 0 rule parse errors (code review fix round 1, Minor 1) — red: on scratch copies, `--synth-log` with Cacti's detail line at `scan exit 2`: exit 1, `cacti's synthetic scan did not exit 0 with 0 rule parse errors: …`; with FreshRSS's at `rule parse errors 3`: exit 1, the same message; `--manifest` with the `build/generate.py` digest changed: exit 1, `build/generate.py differs from the file the synthetic rules were generated with`; the pre-C139 log `w6/php-synth.txt` with slice-6.md's lines set to 7108/7872: exit 1, `synthetic/freshrss/recall-map.txt: TOTAL [('7872', '7133', '90.6')] is not 7108/7872`; nothing on stdout in each. Red not observed on the code before the change: the mutations were run after it — green: on the real inputs, exit 0 and the same 9 lines, `cmp` equal to `scan-results/php-map/w7/php-feas.txt`
tdd: class-groups.py places every surface id once or exits 1 — red not observed before the code: written with the checks. Seen by changing one table through the module: 6 cases each exit 1 with nothing on stdout (Checks run here) — green: two runs, `cmp` 0; the witness's step (3) checks pass on the committed TSV

## Witness of record

`bash docs/plans/php-map/evidence/witness-7.sh scan-results/php-map/w7 a`, then `… b`, run by the main agent on 2026-11-20. Stage a's regress is the one feasibility reads (Deviations 1). Between the stages the main agent set this file's `- recall:`/`- time:` lines and `regress-php` heading, and feasibility-1.md's run figures, from stage a's logs.

- Stage a, 04:44:23–04:46:39 (load 5.94 / 7.02 / 6.58 at the start):
  - `feasibility.py --stamp`: 53 inputs, stamp exit=0.
  - `make regress-php` exit=0, real 136.09 s, `uptime` after 28.02 / 14.17 / 9.39. `== freshrss` 1, `== cacti` 1, TOTAL lines 4, `oracle s:`/`scan s:` lines 4.
  - (1) `feasibility.py` exit=0, the 9 lines (identical to engineering's run, `w7-eng/php-feas.txt`).
- Stage b, from 04:47:09:
  - (1) `feasibility.py` again exit=0, `cmp` with stage a's lines printed nothing; the greps 2, 2, 2, 2, 1; feasibility-1.md quotes all 9 lines (9).
  - (2) the verdict line 1.
  - (3) `class-groups.py` `cmp` exit=0; 0 ids twice; the diff against the surface empty; groups `8 9 10 11 12 13 14 15`; 0 mapped seed ids in group 9.
  - (4) recall lines 4; time line 1; `136.09 28.02/14.17/9.39` and its grep 1; over 0, `time-watch=0`; the recall lines match 4; no `mismatch`, `missing` or `count`; unread 0.
  - The immutability check: diff=0, status=0.
  - `make check` exit=0, 04:47:10–07:36:36, real 10,166.02 s: `Ran 840 tests in 5831.946s`, `OK (skipped=116)`, `--- passed=338 failed=0 no-fixture=0 ---`. Load average after: 18.35 / 19.21 / 17.74.
  - The immutability check after `make check`: diff=0, status=0. This and `check exit=0` are on the script's stdout, kept as `w7-b-stdout.txt`.
- Fix round 1 (code review's four Minors; `feasibility.py`, `class-groups.py`/`.tsv`, feasibility-1.md, this file) ran at 04:56–04:58, after stage b's short checks and while `make check` ran; `make check` reads none of these files. So stage b's short-check function was re-run alone on the fixed files after `make check`, at 07:36:47, into `w7-short-fix1.txt`: every line prints the same value as `w7-short.txt`, the timestamps aside.
- Verification's documentation gaps (this file's status line, these two sections, the judgement calls 1, 3 and 5 additions, and feasibility-1.md's "every row with a generator form") were fixed after it, in prose only.

Logs of record: `scan-results/php-map/w7/` (`w7-a.txt`, `php-regress.txt`, `php-load.txt`, `php-feas.txt`, `w7-short.txt`, `w7-short-fix1.txt`, `w7-check.log`, `w7-b-stdout.txt`), uncommitted; engineering's run in `scan-results/php-map/w7-eng/`.

## Reviews

- **code-review** (the slice's only review, row 7).
  - Round 1: SHIP, with 4 Minor, all fixed in fix round 1:
    1. The claimed-shape share was tied to the generator only by the FORMS name and the oracle sha256, so slice-6.md's pre-C139 run or a scan with rule parse errors could have passed. `feasibility.py` now requires `scan exit 0` and `rule parse errors 0`, the synthetic `rules.manifest`'s `build/` and surface digests equal to today's files, and `recall-map.txt` newer than the manifest with the same TOTAL (tdd line 3).
    2. `standard.readfile`, `highlight_file` and `show_source` were in group 10 while `fpassthru`, the same effect, was in 9 against C121's wording. They moved to 9, and the cross-group splits went to judgement call 5.
    3. feasibility-1.md's wording: the `actualize-user.php` echoes are one line; the share is an average over all ids, not a bound for a subset; its denominator is recall's.
    4. The stamp's docstring and Limits 1 claimed more than the tracked inputs.

    And one convention item: engineering's feasibility output was not kept; it is now `w7-eng/php-feas.txt`.
  - Re-check after fix round 1: SHIP. Eight further mutations of the new checks each exit 1 with nothing on stdout; exactly three ids moved; the per-group rows recomputed.
- **qa** (sf-verification): NOT VERIFIED on documentation only: the status line, these two sections, five group splits missing from the judgement calls, and "every id mapped" in feasibility-1.md. Each acceptance item was found delivered and backed by the logs; its independent join reproduced the 498/507 and 65/82 receiver-fact counts. All were fixed in prose.
  - Re-check: NOT VERIFIED on one gap, call 5's unserialize bullet naming three groups where class-groups.tsv has seven; the bullet was rewritten from the TSV. Its other checks passed, the Witness of record against the logs included (`w7-b-stdout.txt` is stage b's terminal output, saved at 07:42).
  - Second re-check: VERIFIED. The bullet's 50 ids and per-group counts match the TSV; the other five files unchanged since the first re-check.
