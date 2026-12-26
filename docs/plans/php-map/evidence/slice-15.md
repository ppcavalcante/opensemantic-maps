# Slice 15: classified — group 15, everything else

Status: implemented, witnessed (Witness of record, below) and qa VERIFIED (Reviews). sf-implement classified group 15 on
2026-11-27, on branch `php-map` from start commit `221110b` (C148, the user's confirmation of
slice 14's judgement calls 1-21).

## What was built

- **`maps/php.yaml`**: every one of group 15's 1,768 ids (`class-groups.tsv`, C97 (7)) is
  decided: **91 mapped, 1,677 excluded, 0 unreviewed** (89 and 1,679 before fix round 1, which mapped `ResourceBundle::getLocales` and `resourcebundle_locales`). Group 15 is the last group, so
  `build/coverage.py maps/php.yaml --list unreviewed` prints 0 lines: every one of the 6,016
  surface ids is decided. Ids outside group 15 are unchanged.
  - `files-15/check15.py`, run against `git show 221110b:maps/php.yaml`, prints each bound
    (`check15.out`): (1) 1,768 ids, 91 mapped, 1,677 excluded, 0 unreviewed; (2) the map's 148
    exclusion globs each cover the ids of one group only (59 group 8, 19 group 10, 7 group 11,
    8 group 12, 12 group 14, 43 group 15), each walked over the whole surface; (3) no id outside
    group 15 changed its disposition, labels or reason; (4) no entry or exclusion of any group
    has the seed marker; (5) 0 of the 6,016 surface ids unreviewed.
  - The seed exclusion `standard.abs` (`seed, provisional (C104)`, excluded as arithmetic) is
    re-decided: its reason now cites its precedent and the marker is gone (judgement call 1).
    `grep -c 'seed, provisional' maps/php.yaml` prints 0.
  - Exclusions: 549 lines, 506 exact ids and 43 globs. 10 globs are packages wholly in group 15
    (`bcmath.*`, `calendar.*`, `ctype.*`, `date.*`, `enchant.*`, `gd.*`, `gettext.*`,
    `iconv.*`, `intl.*`, `pspell.*`), each after the package's mapped entries and its exact
    exclusions with their own reasons. 33 are SPL class globs (`SPL.ArrayObject.*`, the
    iterators, the heaps and queues), each after the class's own row and its mapped or
    separately reasoned members. `standard`'s, `mbstring`'s, `gmp`'s and SPL's functions are
    decided by exact id.
  - The header comment now says slice 15 decided group 15 and every surface id is decided, and
    that the exclusion globs cover group 8, 10, 11, 12, 14 or 15 (Deviations 4; fix round 1 dropped the 13 the first run wrote, as `check15.out` (2) shows no group-13 glob).
- **Generated** by `make generate`: `rules/php/poi-{sink,source,propagator,sanitizer}.yaml`,
  `tests/php/generated/` (the same four roles), `coverage/php-coverage.json`.
- **Hand fixtures**: `tests/php/poi-sink.php`, `poi-source.php`, `poi-propagator.php` and
  `poi-sanitizer.php` (extended, each section headed `// php-map slice 15:`), the shapes a PHP
  program writes group 15's names in (tdd lines below).
- **`docs/plans/php-map/evidence/files-15/`** (new; Deviations 2): the probes, counts and checks
  the map's notes and this file cite. Each probe runs with `$PHP_BIN -n` and `TMPDIR` in the
  scratch directory, exit 0, its output kept beside it with no machine path in it. No probe
  reaches the network or starts a server; the files they make are in a temporary directory they
  remove.
  - `standard-probe.php` / `.out`, sections (1)-(17): the array callbacks with a function name
    (`system` among them), a `Class::method` string, `is_callable`'s autoload, `compact` by a
    computed name, the numeric coercions and `hexdec`/`octdec`/`bindec`, `settype`, the type and
    `ctype_*` predicates, loose `in_array`/`array_search`/`array_keys`, `setlocale`,
    `addslashes` on SQLite and in GBK, the slash removers, `quotemeta`, `addcslashes`,
    `str_rot13`, `strval`/`sscanf`/`number_format`/`utf8_decode`, `Generator::send`, the
    process facts, `getimagesizefromstring`.
  - `spl-probe.php` / `.out`, sections (1)-(12): the containers' `serialize`, the four
    containers' `unserialize` with a class whose `__wakeup` and `__destruct` print, an unknown
    class and the autoloader, `__unserialize`, `RegexIterator`'s modes,
    `CallbackFilterIterator` and `iterator_apply` with function names, `class_implements` and
    its siblings' autoload, `spl_object_id`/`hash`.
  - `gd-probe.php` / `.out`, sections (1)-(8): each writer to a path, `php://filter`, an open
    stream, null and no path; each loader from a path, `php://filter` and `phar://`;
    `imagecreatefromstring`; `imageloadfont`; the FreeType functions on a path, `php://filter`
    and a garbage font; which gd functions 8.5.12 lacks; drawing.
  - `mb-probe.php` / `.out`, sections (1)-(9): the `e` option of `mb_ereg_replace`,
    `mb_eregi_replace` and `mb_regex_set_options`; `mb_ereg`, `mb_eregi` and `mb_ereg_match`
    beside `preg_match`; search, split and the callback; `mb_decode_numericentity`; the MIME
    header decoders; the charset, width and case conversions; the checks; the encoding settings.
  - `intl-probe.php` / `.out`, sections (1)-(13): `ResourceBundle` on a genrb-built `.res`
    (embedded as base64) and a locale with `../`; `bindtextdomain` with a `.mo` the probe writes;
    `Normalizer` and `Transliterator`; `Spoofchecker`; IDN; `NumberFormatter::parse`;
    `MessageFormatter`; the date parsers; a timezone name with `../`; `acceptFromHttp`;
    `bcscale` and `BcMath\Number`; `gmp_init`, `new GMP`, `gmp_import`/`export`; calendar;
    and (14, fix round 1) `ResourceBundle::getLocales` and `resourcebundle_locales` on a
    genrb-built `res_index.res`.
  - `exists15.php` / `.out` with `exists15-functions.txt` and `exists15-classes.txt`: which
    group-15 functions and classes the pinned 8.5.12 defines (judgement calls 22, 25).
  - `counts15.sh` / `.out`: the oracle's site lines per group-15 name on both corpora.
  - `alt15.py`: the alternatives measured both ways (judgement calls 5-8), as scratch entries.
  - `cost15.py` / `.out`, `cleared15.py` / `.out`, `sites15.py` / `.out`: what group 15's labels
    and the alternatives change in `tools/compose.py`'s queries, the functions each sanitizer set
    alone clears, and the corpora's callback and membership sites with the argument that decides
    each.
  - `check15.py`, `cites15.py`, `tally15.py`, `args15.py`, `unprobed15.py`, `recall15.py`,
    `ss-group15.py`, `sinks15.py`, each with its `.out` (`args15.err` holds its count line): the
    map's bounds, its cited lines, the counts below, each `args` list beside the stub's parameter
    names, the notes that cite no probe, group 15's rows of the recall tables, the `source-sink`
    functions holding a group-15 point, and what group 15's sink points change in
    `tools/compose.py`'s queries.
  - `stub-params.php` (slice 14's; Deviations 3) and its output `stub-params.tsv`.
  - Fix round 1: `coerce-classes15.tsv` with its checker `coerce-classes15.py` / `.out` (the 61
    functions the coercions alone clear, read and classed); `alts-r1.py` / `.out` (the D18.8
    forms and `ctype_*` alone, measured on this round's regress records); `casts-r1.py` and
    its tokenizer `casts-r1.php` / `casts-r1.out` (the numeric casts beside the coercion
    calls).
- **`docs/plans/php-map/evidence/witness-15.sh`** (Deviations 1).
- This file.

### Counts by package

| package | ids | mapped | excluded | mapped labels |
|---|---:|---:|---:|---|
| intl | 542 | 15 | 527 | sink/file-read 5, source/file-read 5, propagator/format 4, sanitizer/type-coerce 4, propagator/copy 1, sanitizer/allowlist 1 |
| SPL | 384 | 8 | 376 | propagator/format 4, sink/deserialize 4 |
| standard | 276 | 13 | 263 | sanitizer/type-coerce 7, propagator/copy 3, propagator/format 1, sanitizer/escape-sql 1, sink/reflection 1 |
| date | 188 | 0 | 188 | |
| gd | 115 | 32 | 83 | sink/deserialize 21, sink/file-read 20, sink/file-write 13, source/file-read 13 |
| mbstring | 77 | 11 | 66 | sanitizer/allowlist 6, sink/code-eval 4, propagator/copy 1 |
| gmp | 54 | 2 | 52 | sanitizer/type-coerce 2 |
| bcmath | 34 | 1 | 33 | sanitizer/type-coerce 1 |
| enchant | 27 | 2 | 25 | sink/file-read 2, sink/file-write 1 |
| pspell | 21 | 6 | 15 | sink/file-read 5, sink/file-write 4 |
| calendar | 18 | 0 | 18 | |
| ctype | 11 | 0 | 11 | |
| iconv | 11 | 0 | 11 | |
| gettext | 10 | 1 | 9 | sink/file-read 1 |
| **total** | **1768** | **91** | **1677** | |

The 91 entries carry 135 labels; 29 carry two or three (the 13 path loaders, `jpeg2wbmp` and
`png2wbmp` carry three; the fonts, `imageloadfont`, the five `ResourceBundle` entries,
`enchant_broker_request_pwl_dict`, `pspell_config_personal`, `pspell_config_repl` and
`pspell_new_personal` two):

- sink 81: file-read 33, deserialize 25, file-write 18, code-eval 4, reflection 1;
- sanitizer 22: type-coerce 14, allowlist 7, escape-sql 1;
- source/file-read 18; propagator 14: format 9, copy 5.

(Before fix round 1: 89 entries, 127 labels, 23 with two or three; sink 75, file-read 28 and
file-write 17; source/file-read 16.)

(`files-15/tally15.py` over the entries whose id `class-groups.tsv` puts in group 15; its last
lines list the entries with more than one label, under the heading "two labels", and the
exclusion lines.) Fix round 1's `make generate` wrote 1,305 rules (1,170 at `221110b`, 1,297
after the first run; `grep -c '^- id:'` over `rules/php/*.yaml`): 135 more than the start, one
per label.

By role file: sink 556 → 637, source 245 → 263, propagator 49 → 63, sanitizer 32 → 54 (the
first run's sink 631 and source 261); config, crypto, entrypoint and guard unchanged.

### Labels by family, with the precedent each follows

Every cited line was checked by `files-15/cites15.py` (`cites15.out`) and by hand (Checks run
here). "This map" names an earlier slice's entry or exclusion.

- **Coercion to a number** (judgement calls 5, 16, 23). `intval`, `floatval`, `doubleval`,
  `settype`, `hexdec`, `octdec`, `bindec`, `gmp_init`, `new GMP`, `new BcMath\Number`,
  `NumberFormatter::parse`/`parseCurrency` and `numfmt_parse`/`_currency` are
  sanitizer/type-coerce (`strconv.Atoi`, go.yaml L1043; `strconv.ParseInt`, go.yaml L1047;
  `builtins.int`, python.yaml L264; `globalThis.parseInt`, javascript.yaml L647;
  `java.text.NumberFormat.parse`, java.yaml L958; `java.math.BigInteger` and `BigDecimal`,
  java.yaml L524, L523; `decimal.Decimal`, python.yaml L462). Excluded: `boolval` (truthiness,
  `builtins.bool`, python.yaml L4392, `globalThis.Boolean`, javascript.yaml L1325; contrary:
  `java.lang.Boolean.parseBoolean`, java.yaml L321, which parses `'true'`), `base_convert`,
  `number_format` and the formatters (formatting of a value already typed, `strconv.*`
  remainder, go.yaml L1549).
- **SQL escape** (judgement call 4). `addslashes` is sanitizer/escape-sql, labelled for the use
  programs make of it, as `strip_tags` (this map), with its weakness in the note. No other map
  has a backslash escape of its own.
- **Copies and formats** (judgement calls 2, 3, 14, 16). `strval` propagator/format
  (`builtins.str`, python.yaml L269; `globalThis.String`, javascript.yaml L600;
  `java.lang.String.valueOf`, java.yaml L412); `sscanf` propagator/copy (`fmt.Sscanf`, go.yaml
  L426); `stripslashes`, `stripcslashes` propagator/copy (`strconv.Unquote`, go.yaml L1049);
  `mb_decode_numericentity` propagator/copy (`html.UnescapeString`, go.yaml L430;
  `html_entity_decode`, this map); `idn_to_utf8` propagator/copy (`encodings.idna.ToUnicode`,
  python.yaml L672); `MessageFormatter::format`, `formatMessage`, `msgfmt_format` and
  `msgfmt_format_message` propagator/format (`java.text.MessageFormat.format`, java.yaml L957).
  Excluded: the general string, case and array functions (`strings.*`, go.yaml L1551;
  `builtins.str.join`/`replace`, python.yaml L4653, L4661; `java.lang.String.*`, java.yaml
  L2439; `globalThis.String.*`, javascript.yaml L1814; `slices.*` and `maps.*`, go.yaml L1545,
  L1419), `idn_to_ascii` (`encodings.idna.ToASCII`, python.yaml L9260), `Normalizer` and
  `Transliterator` (`unicodedata.normalize`, python.yaml L21808; `java.text.Normalizer*`,
  java.yaml L3221), `quotemeta` and `addcslashes` (`re.escape`, python.yaml L16339;
  `globalThis.RegExp.escape`, javascript.yaml L1627), the charset conversions
  (`unicode/utf8.*`, go.yaml L1589), the MIME header decoders (`imap_mime_header_decode`, this
  map; `email.header.decode_header`, python.yaml L8037).
- **Checks** (judgement calls 6, 7, 13, 16). `mb_ereg`, `mb_eregi`, `mb_ereg_match` and their
  three aliases are sanitizer/allowlist (`preg_match`, this map, slice-14 judgement call 7;
  `regexp.MatchString`, go.yaml L1034); `Spoofchecker::isSuspicious` sanitizer/allowlist (a
  dedicated validator, D18.6). Excluded: `is_*`, `ctype_*`, `mb_check_encoding` (D18.6;
  `unicode.*`, go.yaml L1585; `builtins.isinstance`, `builtins.str.isdigit`, python.yaml L4548,
  L4645; `globalThis.Number.*`, javascript.yaml L1780; `buffer.isUtf8`, javascript.yaml L1043),
  `in_array`, `array_search`, `array_key_exists`, `key_exists`, `array_keys` (the contains the
  maps label are IP-range checks: `net.IPNet.Contains`, go.yaml L655; `net/netip.Prefix.Contains`,
  go.yaml L845; `net.BlockList.check`, javascript.yaml L805; a container's is not),
  `Spoofchecker::areConfusable` (a comparison, `strcmp`, this map).
- **Deserialization** (judgement call 11). The four containers' `unserialize`
  (`ArrayObject`, `ArrayIterator`, `SplDoublyLinkedList`, `SplObjectStorage`) are
  sink/deserialize, sink-only as slice-14 judgement call 2 (`standard.unserialize`, this map;
  `pickle.loads`, python.yaml L1618, which also carries source/deserialized); their `serialize`
  propagator/format (`standard.serialize`, this map). Excluded: the `__serialize`,
  `__unserialize` and `__wakeup` hooks (`Core.Serializable.unserialize`, this map), the
  containers' other members (`container/*`, go.yaml L1248; `java.util.Collection.*`, java.yaml
  L3346).
- **Reflection** (judgement calls 8-10). `compact` is sink/reflection (`standard.constant`,
  `standard.extract`, this map; `builtins.vars`, python.yaml L272). Excluded: the array and
  iterator callbacks and `mb_ereg_replace_callback` (`preg_replace_callback`, this map;
  contrary: slice-8 judgement call 10, which labels `call_user_func` because a PHP callable is a
  name, not a held function value, and `globalThis.setTimeout`, javascript.yaml L1675, excluded
  as an in-process timer with no control from outside, and because node refuses a string callback), `is_callable` and `class_implements`/`parents`/`uses`
  (`Core.class_exists`, this map), `get_debug_type` (`builtins.type`, python.yaml L4682).
- **Code evaluation** (judgement call 13). `mb_ereg_replace`, `mb_eregi_replace` and their two
  aliases are sink/code-eval at the replacement and the subject (`args: [1, 2]` since fix round
  1), for the `e` option through 7.4, which pastes the subject's matched text unescaped into the
  evaluated code (`assert` and `Core.create_function`, this map). Excluded: `mb_regex_set_options`.
- **Files** (judgement calls 17-22). `bindtextdomain` sink/file-read (`gettext.translation`,
  python.yaml L817; contrary: `gettext.bindtextdomain`, python.yaml L10860, excluded as an
  in-memory setting); `ResourceBundle`, `ResourceBundle::create`, `resourcebundle_create`,
  `ResourceBundle::getLocales` and `resourcebundle_locales` sink/file-read and source/file-read (`gettext.translation`; contrary:
  `java.util.ResourceBundle`, java.yaml L3311, excluded, its lookup on the class path);
  gd's 13 path loaders sink/file-read, sink/deserialize and source/file-read
  (`javax.imageio.ImageIO.read`, java.yaml L1249, which also carries net-outbound for its URL
  form; `tkinter.PhotoImage.read`, python.yaml L2181; `image.Decode`, go.yaml L456; the
  source as slice-14 judgement call 20); `imagecreatefromstring` sink/deserialize
  (`image.Decode`); the 11 writers sink/file-write (`javax.imageio.ImageIO.write`, java.yaml
  L1251; `tkinter.PhotoImage.write`, python.yaml L2182); `jpeg2wbmp`, `png2wbmp` all three;
  `imageloadfont` and the four FreeType functions sink/file-read and sink/deserialize
  (`java.awt.Font.createFont`, java.yaml L144); enchant's dictionary path sink/file-read
  (`os.Open`, go.yaml L937); the word-list files, enchant's and pspell's, sink/file-read and
  sink/file-write (`os.Open`; `os.OpenFile`, go.yaml L938), `pspell_save_wordlist`
  sink/file-write, and pspell's directories sink/file-read. Excluded: gd's drawing and
  the rest (`image.*`, go.yaml L1389; `java.awt.image.*`, java.yaml L2123),
  `getimagesizefromstring` (contrary: `image.DecodeConfig`, go.yaml L457, sanitizer/allowlist),
  the message lookups (`gettext.gettext`, python.yaml L10867), `textdomain` and
  `bind_textdomain_codeset` (python.yaml L10875, L10859).
- **Time, locale, arithmetic and process facts** (judgement calls 15, 23, 24): all excluded
  (`time.*`, go.yaml L1583; `time.sleep`, `time.time`, python.yaml L19635, L19655;
  `globalThis.Date`, javascript.yaml L1484; `locale.setlocale`, python.yaml L12959;
  `java.text.DateFormat*`, `Collator*`, `Locale`, java.yaml L3214, L3212, L3290;
  `globalThis.Intl.*`, javascript.yaml L1738; `math.*`, `math/big.*`, go.yaml L1421, L1423;
  `java.lang.Math`, java.yaml L2337; `globalThis.Math`, javascript.yaml L1513;
  `resource.getrusage`, `os.getloadavg`, python.yaml L16424, L14978).
- **The rest**: SPL's iterators (`iter.*`, go.yaml L1411; `java.util.stream.*`, java.yaml
  L3493), its exceptions (`java.lang.Throwable`, java.yaml L2389), the observer interfaces,
  `Generator`'s protocol (`globalThis.Function.*`, javascript.yaml L1727), the enums, and the
  phpstorm-stubs artifacts (judgement call 25).

## Measurements

### `make regress-php` (witness stage a: exit 0; real 203.54 s; load 2.78 / 3.07 / 2.96 before, `uptime` right after 10.92 / 6.70 / 4.51. The stage a before the qa fix: real 210.71 s; load 2.62 / 4.59 / 4.86 before, 11.45 / 7.71 / 6.09 after. The first stage a, before fix round 1: real 284.18 s; load 4.84 / 9.79 / 8.76 before, 18.79 / 14.36 / 10.96 after. Engineering's run: real 355.11 s; load 5.22 / 5.53 / 5.80 before, `uptime` right after 18.58 / 14.13 / 9.76. Engineering's fix round 1 run: real 208.85 s; load 2.48 / 3.04 / 4.17 before, `uptime` right after 10.74 / 7.00 / 5.60)

`scan-results/php-map/fix15/` (`php-regress.txt`, `regress-load-before.txt`,
`regress-load-after.txt`, `regress-date.txt`), 2026-11-27 13:16:13-13:22:08 CET by `date`, on the
1,297 rules the slice's second `make generate` wrote (Deviations 5). Engineering's fix round 1
run: `scan-results/php-map/fix15/r1/` (the same four files), 14:03:49-14:07:18 CET, on the
1,305 rules fix round 1's `make generate` wrote; its `TOTAL`, `over-match` and `source-sink`
lines equal the witness's and the first run's (`diff`: empty), as the 8 new rules have no
corpus site.

The measured lines below are the witness of record's stage a, `scan-results/php-map/w15/`, 2026-11-27 16:50:33-16:53:57 CET, on the 1,305 rules the qa fix's `make generate` wrote (fix round 1's rules with two sanitizer notes reworded; Reviews). Its totals, points, over-matches and `source-sink` counts equal engineering's fix round 1 run (a `diff` of the `TOTAL`, `over-match` and `source-sink` lines of the two `php-regress.txt`: empty). A stage a on fix round 1's rules, before the qa fix (14:11:10-14:14:41), gave the same lines; it is kept in `scan-results/php-map/w15-pre-qa1/`. The other runs' times are beside the witness's. A first stage a ran on the first run's 1,297 rules (13:25:03-13:29:47) before fix round 1, with the same totals, points and `source-sink` counts; it is kept in `scan-results/php-map/w15-pre-fix1/`.

- **FreshRSS**: oracle 18.6 s, scan 46.1 s (the stage a before the qa fix: 18.3 s and 45.8 s; the first stage a: 19.8 s and 55.1 s; engineering's run: 21.0 s and 90.0 s; fix round 1: 18.7 s and 45.9 s; `5140 findings, 9 errors`); engine errors 9, as in
  slices 7-14.
  - map 3956/4216, +overlay 3982/4216 (5088 and 5206 points; 5058 and 5176 in slice 14).
  - Group 15 added 27 oracle sites (4189 → 4216), and the map found all 27, map alone and with
    the overlay, with no over-match (`files-15/recall15.out`): `intval` 18, `gmp_init` 3,
    `stripslashes` 2, `strval` 2, `hexdec` 1, `sscanf` 1.
  - Over-matches: map 1, +overlay 92, as slice 14.
  - Floor `0/0` and `0/0`. `source-sink` map 34, +overlay 34, as slice 14.
- **Cacti**: oracle 54.9 s, scan 75.4 s (the stage a before the qa fix: 54.8 s and 83.6 s; the first stage a: 59.3 s and 140.5 s; engineering's run: 69.0 s and 165.0 s; fix round 1: 54.7 s and 80.9 s; `9992 findings, 0 errors`); engine errors 0.
  - map 9700/9711, +overlay 9710/9711 (10896 and 10915 points; 10481 and 10500 in slice 14).
  - Group 15 added 377 oracle sites (9334 → 9711), and the map found all 377, map alone and
    with the overlay, with no over-match (`recall15.out`): `intval` 289, `hexdec` 20, `strval`
    15, `gmp_init` 8, `floatval` 6, `stripslashes` 6, `bindec` 5, `sscanf` 4, `addslashes` 2,
    `octdec` 1, and gd's `imagecreatefromstring` 2, `imagegif` 2, `imagepng` 2, `imagettfbbox`
    2, `imagettftext` 2, `imagecreatefromgif` 1, `imagecreatefrompng` 1, `imagejpeg` 1 (each
    label of a two-label loader or font is its own row there).
  - Over-matches: map 3, +overlay 11, as slice 14. The 11 map-alone misses are slice 14's.
  - Floor `0/0` and `0/0`. `source-sink` map 248, +overlay 248 (247 in slice 14).

(The per-api misses are the `misses / over-matches` blocks of
`scan-results/php-map/regress/<corpus>/php.recall-{map,overlay}.txt`.)

- recall: freshrss map 3956/4216 93.8%
- recall: freshrss +overlay 3982/4216 94.4%
- recall: cacti map 9700/9711 99.9%
- recall: cacti +overlay 9710/9711 100.0%
- time: oracle freshrss 18.6 s, oracle cacti 54.9 s, scan freshrss 46.1 s, scan cacti 75.4 s, regress 203.54 s, load 10.92/6.70/4.51

No value is over half its limit (`ORACLE_SECONDS` 1,800; `SCAN_SECONDS` 1,800; Cacti's
`SCAN_SECONDS_cacti` 3,600; `make -pn regress-php`), so no time watch is opened. Both +overlay
lines are above 90.0%, so no recall watch is opened (C103). The largest share, Cacti's oracle,
is 3.1% of `ORACLE_SECONDS` (54.9 s); FreshRSS's scan is 2.6% of `SCAN_SECONDS` (46.1 s) and Cacti's 2.1% of its 3,600 s (75.4 s) (the stage a before the qa fix: 3.0%, 2.5% and 2.3%; the first stage a: Cacti's scan 3.9%, FreshRSS's 3.1%; engineering's run: FreshRSS's scan 5.0%, Cacti's 4.6%; fix round 1: 2.55% and 2.2%). Every time is shorter than
slice 14's witness (200.9 s and 290.2 s scans) with 135 more rules (127 before fix round 1), at a load of 2.78 before
(the stage a before the qa fix: 2.62; the first stage a: 4.84; engineering's run: 5.22) against 14.05 there; the rules and the load are not separated. Measured both ways before
deciding, group 15's 171 candidate rules alone (the 127 kept and the alternatives) scanned in
2.5 s and 5.2 s (Group 15's points below), so no choice here could take a scan past half its
limit.

### Group 15's sink points on this regress

`files-15/sinks15.out` (judgement calls 18-20): group 15's sink points are 0 on FreshRSS and 19
in 4 Cacti functions, all gd's. Without them, +overlay: `source-sink` 248 → 247 (FreshRSS 34 →
34); `sink-sanitizer` 987 → 985 (FreshRSS 324 → 324). Map alone the same for `source-sink`;
`sink-sanitizer` 983 → 981. On `source-sink` only through them: `get_classic_tabimage` (Reads);
on `sink-sanitizer` only through them: `png2jpeg` and `png2gif` (Findings 4).
`files-15/ss-group15.out`: 1 +overlay `source-sink` function holds a group-15 point, the same
one.

### Group 15's names on the corpora, before classifying

`files-15/counts15.out` (the oracle's site lines per group-15 name, mapped or not) was counted
on slice 14's regress oracle before the entries were written, and is kept as rerun on this
regress's oracle; the oracle does not read the map. Most of group 15's sites are names this
slice excludes: FreshRSS's `is_string` 362, `is_array` 188, `trim` 172, `count` 124,
`in_array` 124, `strtotime` 104, `substr` 102, `array_merge` 90 and down; Cacti's likewise
`trim` 590, `str_replace` 537, `explode` 485, `is_array` 467, `implode` 304, `is_numeric`
277, `date` 244 and down. The mapped names with sites: FreshRSS `intval` 18, `gmp_init` 3,
`stripslashes` 2, `strval` 2, `hexdec` 1, `sscanf` 1; Cacti `intval` 289, `hexdec` 20,
`strval` 15, `gmp_init` 8, `floatval` 6, `stripslashes` 6, `bindec` 5, `sscanf` 4, `addslashes`
2, `imagecreatefromstring` 2, `imagegif` 2, `imagepng` 2, `imagettfbbox` 2, `imagettftext` 2,
`imagecreatefromgif` 1, `imagecreatefrompng` 1, `imagejpeg` 1, `octdec` 1. No other mapped
group-15 name has a site on either corpus. The oracle lists every surface name's typed uses, so
excluded names stay out of the recall's denominator.

### What group 15's points change in the queries

Measured before deciding, both ways, on slice 14's witness regress records plus one scan of a
scratch map holding group 15's entries and the alternatives not taken
(`scan-results/php-map/fix15/alt/`, from `files-15/alt15.py`; `files-15/cost15.py`,
`cost15.out`). The scratch scan of its 171 rules took 2.5 s on FreshRSS and 5.2 s on Cacti
(load 5.55 / 5.87 / 6.18), so group 15 cannot take a scan past half its limit.

| set (points FreshRSS / Cacti) | `sink-sanitizer` FreshRSS | Cacti | `source-sink` FreshRSS | Cacti |
|---|---|---|---|---|
| slice 14's map | 326 (map 258) | 1,045 (1,041) | 34 | 247 |
| group 15 as classified | 324 (256) | 987 (983) | 34 | 248 |
| without the coercions (23 / 352) | 326 (258) | 1,046 (1,042) | | |
| without `addslashes` (0 / 2) | 324 (256) | 988 (984) | | |
| without any group-15 sanitizer | 326 (258) | 1,048 (1,044) | | |
| without group-15 sinks (0 / 19) | | | 34 | 247 |
| + `is_*`, `ctype_*`, `mb_check_encoding` as allowlist (768 / 899) | 227 (181) | 864 (862) | | |
| + `in_array` and the membership tests as allowlist (177 / 402) | 306 (241) | 913 (909) | | |
| + both | 218 (172) | 819 (817) | | |
| + `boolval` as type-coerce (0 / 0) | 324 (256) | 987 (983) | | |
| + the callbacks as sink/reflection (117 / 97) | | | 43 | 250 |

(+overlay, map alone in parentheses where it differs; `source-sink` is the same both ways.) The
coercions alone clear 2 FreshRSS functions and 59 Cacti ones, `addslashes` 1 Cacti function
(`cleared15.out` lists each with its coerce and sink lines); the type checks would clear 97 and
123 more, the membership tests 18 and 74 (`cost15.out`, "cleared by"). The callbacks would add
9 FreshRSS and 2 Cacti functions to `source-sink`; `sites15.out` reads all 214 callback sites:
76 + 26 closures, 41 + 66 literal function names, 2 `__FUNCTION__`, 1 first-class callable and
2 `array_filter` calls with none, and no callable whose value the line does not show. Group 15's
sink points add 1 Cacti `source-sink` function (`get_classic_tabimage`, Reads) and none on
FreshRSS. `files-15/sinks15.out` and `ss-group15.out` repeat this on the slice's own regress
(Measurements).

## Reads

Every +overlay `source-sink` function that no earlier `slice-*.md` read (C105): **1**, on
Cacti, on the list only through group 15's gd points (`files-15/sinks15.out`, "only through
them"). The set was computed as the witness's reads check keys it: `"\(.file):\(.function_line)"`
and `.function` from `scan-results/php-map/regress/<corpus>/source-sink-overlay.jsonl`, less the
keys of every earlier slice's `- read:` lines (a scratch script; it wrote
`files-15/new-functions.tsv`, 1 line).

- read: cacti lib/functions.php:7673 get_classic_tabimage — renders a tab label as a GIF data URI; the pair's source is `getenv('GDFONTPATH')` (7712, source/env), saved only to be restored with `putenv` after drawing (7835); the sinks are `imagecreatefromgif` of one of two constant template paths under `CACTI_PATH_IMAGES` (7718), `imagettfbbox`/`imagettftext` with font names from the function's own `$possibles` list (7757, 7774, 7829), looked up under a `GDFONTPATH` set from the configured `$dejavu_paths` (7703-7716), and `imagegif($tab)` into an output buffer (7841). The text drawn is the caller's `$text`, lower-cased. The environment value reaches no sink; no flow from an outside input to a path.

## Findings

The brief's five lists, each read in the code. The scope is each corpus's regress scope
(`corpus.yaml`).

1. **A callable from input reaching an array or SPL function: none.** `files-15/sites15.out`
   reads the callable of every call of `array_map`, `array_filter`, `array_walk(_recursive)`,
   `array_reduce`, `usort`, `uasort`, `uksort`, `array_find(_key)`, `array_any`, `array_all`,
   `iterator_apply` and `new (Recursive)CallbackFilterIterator` the scratch scan matched (117
   FreshRSS, 97 Cacti): FreshRSS 76 closures and 41 literal function names; Cacti 26 closures,
   66 literal names, 2 `__FUNCTION__` (recursion in `install/functions.php:1090` and
   `lib/import.php:3270`), 1 first-class callable and 2 `array_filter` calls with no callable.
   None is a value the line does not show, so no request value names the function called.
2. **A non-strict `in_array` or `array_search` used as a check: one, on a value the program
   computes.** Of the 124 FreshRSS and 204 Cacti calls (`sites15.out`), all but one pass
   `true` as the third argument (FreshRSS's `subscriptionController.php:127` by the named
   argument `strict: true`). The exception is Cacti's `lib/api_scheduler.php:487`,
   `array_search($cur_day, $days, false)`: `$cur_day` is `date('w', $target) + 1`, an integer,
   and `$days` the schedule's stored `day_of_week` split on commas (472); a loose comparison of
   an integer with digit strings decides which weekday the next run falls on, and an empty or
   odd stored value only moves the date. The one membership call on request input is
   `lib/rrd.php:3986`, `in_array($_COOKIE['CactiColorMode'], ['dark', 'light', 'dark-dimmed'],
   true)`: strict.
3. **`ArrayObject` or `SplObjectStorage` `unserialize`: none.** A grep of both scopes for
   `->unserialize(`, `new ArrayObject`, `new ArrayIterator`, `new SplObjectStorage`,
   `new SplDoublyLinkedList`, `SplQueue` and `SplStack` printed one line,
   `tests/Unit/Security/SqlInjection/AutomationPreparedInClauseTest.php:32` in Cacti (a test
   that counts `new ArrayObject([1])`), and the scratch scan gave no SPL point.
4. **A gd path from input: none.** Cacti's 19 gd points are in four functions, read in full:
   - `get_classic_tabimage` (`lib/functions.php:7673`): `imagecreatefromgif` of
     `CACTI_PATH_IMAGES . '/' . $images[$down]`, one of two constant names (7718); the fonts of
     `imagettfbbox`/`imagettftext` are names from the function's own `$possibles` list (7757,
     7774, 7829), resolved under `GDFONTPATH`, which it sets from the first existing directory
     of the configured `$dejavu_paths` and restores (7703-7716, 7835); `imagegif($tab)` writes
     to an output buffer (7841).
   - `rrdtool_create_error_image` (`lib/rrd.php:5669`): `imagecreatefrompng` of the constant
     `CACTI_PATH_IMAGES . '/cacti_error_image.png'` (5770); the font is
     `$dejavupath . '/DejaVuSans.ttf'` from `$dejavu_paths` (`include/global_arrays.php:3109`,
     `3117`), checked with `file_exists` and `is_readable` (5814); `imagepng($image)` writes to
     the output buffer (5839, 5842). The error text drawn is RRDtool's message.
   - `png2jpeg` and `png2gif` (`lib/reports.php:1887`, `1928`): `imagecreatefromstring` of
     RRDtool's graph bytes, only when they begin with the PNG signature (1886, 1927);
     `imagejpeg($im)` and `imagegif($im)` write to an output buffer (1900, 1941).
   FreshRSS calls no gd function.
5. **An `addslashes` result reaching SQL: none.** Cacti's 2 sites: `poller.php:616` escapes the
   web root (`__DIR__`, its drive letter lower-cased and `\` turned to `/` on Windows) and
   stores it with `set_config_option('path_webroot', …)` (623), which binds it as a prepared
   statement's value (`lib/functions.php:616`-`619`), so the added backslashes are stored, not
   read as escapes; the value is read back as a directory and `chdir`ed to (`poller.php:996`-
   `999`). `cli/poller_data_sources_reapply_names.php:168` escapes a data source's title for a
   `debug()` message, printed to the CLI (186-191). FreshRSS calls no `addslashes`.

### Judgement calls

Each is kept as classified until the user confirms it (C97's per-slice confirmation, as slices
8-14). Slices 8-14's calls stand. The cost names what a query loses or gains;
`tools/compose.py`'s default sources are http-request, cli-arg, env and ipc (L48); a source and a
sink with the same line and api are one call (`point()` L79-L80, L91); `q_sink_sanitizer`
(L98-L104) lists a function with a sink and no sanitizer point of any facet (L102). The counts
are `cost15.out`'s and, for what fix round 1 measured, `files-15/alts-r1.out`'s (on this
round's regress records), +overlay with map alone in parentheses where it differs. Each call
marked **User's call (fix round 1)** is a label disagreement the C102 review left to the user.

1. **The seed `standard.abs` re-decided: excluded, as the seed had it.** The seed exclusion
   (`seed, provisional (C104)`, "the absolute value of a number: arithmetic with no effect and
   no external data") is kept, its marker removed, its reason now citing `math.*` (go.yaml
   L1421), `builtins.abs` (python.yaml L4386), `java.lang.Math` (java.yaml L2337) and
   `globalThis.Math` (javascript.yaml L1513), each excluded. No probe: `abs` returns a number
   and has no effect. Cost: none; no query reads arithmetic. Alternative: none considered.
2. **Strings and arrays are excluded, but `strval` is propagator/format and `sscanf`
   propagator/copy.** The general string, case, trim, split, join, pad, compare and array
   functions are excluded as D18.6 has it (`strings.*`, go.yaml L1551; python.yaml L4653,
   L4661; java.yaml L2439; javascript.yaml L1814; `slices.*`, `maps.*`, go.yaml L1545, L1419;
   `builtins.list`, `builtins.dict`, python.yaml L4553, L4494; `java.util.Collections`,
   java.yaml L3263; `globalThis.Array.*`, javascript.yaml L1681). `strval` follows `builtins.str`
   (python.yaml L269), `globalThis.String` (javascript.yaml L600) and
   `java.lang.String.valueOf` (java.yaml L412); `sscanf` follows `fmt.Sscanf` (go.yaml L426),
   since its fields are the input's text (`standard-probe.out` (14)). Cost: none in a query
   (propagators affect none); FreshRSS 7 and Cacti 28 propagator points of group 15 in total.
   Alternative: `trim`, `substr` and `str_replace` as propagators; not taken, as no map labels
   them and they would add hundreds of points (`counts15.out`: FreshRSS `trim` 172, `substr`
   102) with no query reading them.
3. **`stripslashes` and `stripcslashes` are propagator/copy; `quotemeta` and `addcslashes`
   excluded.** The removers undo an escape (`"x\' OR 1=1"` became `"x' OR 1=1"`,
   `'\x3cscript\x3e'` `<script>`: `standard-probe.out` (12)), as `strconv.Unquote` (go.yaml
   L1049) and `htmlspecialchars_decode` (this map). `quotemeta` escapes for a regular
   expression and `addcslashes` for the characters the caller lists ((13)); no facet names
   either context (`re.escape`, python.yaml L16339, and `globalThis.RegExp.escape`,
   javascript.yaml L1627, are excluded). Cost: none in a query. Alternative: `quotemeta` as
   escape-sql, the nearest escaping facet in `schema/roles.yaml` (whose sanitizer facets name no
   shell or regex escape, slice-8 judgement call 11); not taken, its set is regex
   metacharacters and holds no quote.
4. **`addslashes` is sanitizer/escape-sql, with its weakness in the note.** It puts a backslash
   before `'`, `"`, `\` and NUL ((10)), which escapes a MySQL string literal in a single-byte
   charset; programs use it so, and the map labels by that use, as `strip_tags` is
   escape-html (this map). It is not an escape where the backslash is a plain character: on
   SQLite, `x' OR 1=1 -- ` through it matched every row, through `SQLite3::escapeString` none
   ((10)); in GBK, 0xBF before a quote becomes the character 0xBF 0x5C and the quote stands
   bare ((11)). Cost: 2 Cacti points, which clear 1 function from `sink-sanitizer` (988 → 987,
   map 984 → 983): `cli/poller_data_sources_reapply_names.php`'s file scope, whose
   `addslashes` builds a `debug()` message, not SQL (Findings 5); FreshRSS has none.
   Alternative: exclude it as an unreliable escape; not taken, as the label says where the
   program escapes, and `sink − sanitizer` is about the escape's presence, the note about its
   strength. A sanitizer of any facet clears a function (L102), so the clearing is by presence,
   not by context: here the cleared function's sinks are prints, which `addslashes` does not
   guard.
5. **The numeric coercions are sanitizer/type-coerce; `boolval` is excluded.** `intval`,
   `floatval`, `doubleval` and `settype` turn a string into its leading number (`' 42'`,
   `"42\n"` and `'42abc'` gave 42, `'1e3'` 1000, `'0x1A'` 0: `standard-probe.out` (5), (6));
   `hexdec`, `octdec` and `bindec` keep only their base's digits, with a deprecation warning
   (`hexdec('1A; rm -rf /')` 431: (5b)). The result is a number whatever came in, as
   `strconv.Atoi`/`ParseInt` (go.yaml L1043, L1047), `builtins.int` (python.yaml L264) and
   `globalThis.parseInt` (javascript.yaml L647). Trailing text is dropped, not refused, which
   the notes say. `settype($x, 'string')` is the same point as `settype($x, 'integer')`.
   `boolval` turns every non-empty string true (`'abc'` and `' '` too: (5)), so it parses
   nothing (`builtins.bool`, python.yaml L4392; `globalThis.Boolean`, javascript.yaml L1325);
   contrary: `java.lang.Boolean.parseBoolean` (java.yaml L321) is type-coerce, as it parses
   `'true'`. Cost: the coercions are 23 FreshRSS and 352 Cacti points; they clear 2 and 59
   functions from `sink-sanitizer` (326 → 324, 1,046 → 987; map 258 → 256, 1,042 → 983).
   `cleared15.out` lists each function with its coerce and sink lines. Fix round 1 read each
   of the 61 and classed it (`files-15/coerce-classes15.tsv`, checked against `cleared15.out`
   by `coerce-classes15.py`, `coerce-classes15.out`):
   - **Cacti, 59**: in 18 the coerced value, or one computed from it, is in a labelled argument
     of a sink of the function (an id printed in a CLI message, a timestamp in a log `fwrite`,
     the port `file_put_contents` writes); in 2 it is only an unlabelled argument of a sink call
     (`imagettftext`'s x and y, whose labelled argument is the font path); in 39 it reaches no
     sink of the function (a time limit, a prepared-query parameter, SNMP settings whose
     response is what is printed, the return value, or the parsed output of an `exec`).
   - **FreshRSS, 2**: 2 of 2, an `intval` printed in a view.
   - 7 of the 59 Cacti functions have a process-exec sink. In none does the coerced value reach
     the command (in 2 it reaches another sink, a `printf` and a log `fwrite`);
     `detect_cpu_cores`, `utilities_get_system_memory` and `ss_netsnmp_lmsensors_is_vhost`
     coerce a command's output after it ran.

   So 39 of the 59 Cacti functions leave `sink − sanitizer` on a coercion that guards none of
   their sinks. That is how a function-level sanitizer reads (L102), not a group-15 property.
   Casts get no point: `(int)` and `(float)` are not calls and no generated form matches one.
   In the regress scope FreshRSS has 125 `(int)` and 2 `(float)` casts against 19 `intval`
   and 0 `floatval` calls, Cacti 485 and 38 against 310 and 6 (PHP's tokenizer over the files
   `make regress-php` scans, `files-15/casts-r1.py`, `casts-r1.out`), so most of either
   program's coercions are invisible to `sink − sanitizer` (Limits 3). `boolval` has 0 points
   on either corpus, so the alternative changes nothing.
   Alternative: the coercions excluded; not taken, as every base map labels them.
6. **The type and character-class predicates are excluded** (`is_*`, `ctype_*`,
   `mb_check_encoding`). Each returns a bool and leaves the value as it was; `is_numeric`
   accepts `' 42'`, `"42\n"` and `'1e3'`, `ctype_digit` refuses `' 42'` and `"42\n"`
   (`standard-probe.out` (7)). D18.6 labels dedicated validators only; the base maps exclude
   `builtins.isinstance` and `str.isdigit` (python.yaml L4548, L4645), `unicode.*` (go.yaml
   L1585) and `globalThis.Number.*` (javascript.yaml L1780). Cost: as allowlist they would be
   768 FreshRSS and 899 Cacti points and clear 97 and 123 more functions from `sink-sanitizer`
   (324 → 227, 987 → 864; map 256 → 181, 983 → 862). Most `is_string` and `is_array` calls
   pick a branch by type, not guard a sink, so the list would lose functions no check guards.
   Contrary: the maps label strict-grammar predicates allowlist, `net.isIP` (javascript.yaml
   L815), `java.sql.Statement.isSimpleIdentifier` (java.yaml L951) and `xml.utils.is_valid_name`
   (python.yaml L2543), and `ctype_digit` is a full-string grammar of that kind (`' 42'` and
   `"42\n"` refused: (7)). Alternative: `ctype_*` alone as allowlist, measured in fix round 1
   (`alts-r1.out`, ctype): 55 FreshRSS and 30 Cacti points, clearing 9 and 4 functions
   (324 → 315, 987 → 983; map 256 → 248, 983 → 979); not taken in this round, the user's call
   below. **User's call (fix round 1):** `ctype_digit`, a strict full-string grammar, is
   excluded while unanchored `preg_match`, which matches inside the subject, is allowlist
   (slice-14 judgement call 7); labelling `ctype_*` would make the two consistent at the cost
   above.
7. **The membership tests are excluded** (`in_array`, `array_search`, `array_key_exists`,
   `key_exists`, `array_keys`). They compare loosely unless strict is given (`in_array('1e1',
   ['10'])` and `in_array('abc', [true])` are true: (8)), and no generated form reads the flag. The
   contains the base maps label are IP-range checks (go.yaml L655, L845; javascript.yaml L805),
   not a container's. Cost: as allowlist, 177 and 402 points, clearing 18 and 74 more functions
   (324 → 306, 987 → 913; map 256 → 241, 983 → 909); both 6 and 7: 218 and 819. Findings 2
   reads the corpora's calls: all strict but one. Alternative: a D18.8 `match:` entry labelling
   `in_array` and `array_search` allowlist only with a literal `true` third argument or `strict:
   true`, measured in fix round 1 (`alts-r1.out`, strict): 124 FreshRSS and 203 Cacti points,
   every corpus call but Cacti's one loose `array_search` (`lib/api_scheduler.php:487`), clearing
   17 and 42 functions (324 → 307, 987 → 945; map 256 → 242, 983 → 941). Not taken in this
   round: a strict test over a list the program holds is still a container's contains, which no
   map labels, and the 59 functions it would clear were not read one by one; the user's call.
8. **The callback functions are excluded** (the array callbacks, `iterator_apply`, the callback
   filter iterators, `mb_ereg_replace_callback`). A string names the function called, `system`
   included (`standard-probe.out` (1); `spl-probe.out` (10), (10b)), so a function-name string
   from input is dispatch by name, which `call_user_func`'s entry (this map) labels; in practice
   the callable is the program's own (Findings 1: 214 of 214 sites). `preg_replace_callback`
   (this map) is excluded. Contrary: slice-8 judgement call 10 labels `call_user_func`
   sink/reflection because a PHP callable is a name, not a held function value, and rejected
   the comparison with JavaScript's `Function.prototype.call`; `globalThis.setTimeout`
   (javascript.yaml L1675) is excluded as an in-process timer with no control from outside, and because node refuses a
   string callback. Python's
   `builtins.map` and `filter` (python.yaml L4564, L4507) and JavaScript's `globalThis.Array.*`
   (L1681) take a function value, so by call 10's reasoning they are no precedent here. Cost:
   as sink/reflection they would be 117 and 97 points and add 9 FreshRSS and 2 Cacti functions
   to `source-sink` (34 → 43, 248 → 250), each a closure or literal name. Alternative: a D18.8
   `match:` entry labelling a call only when its callable is not a closure, a literal name or
   `[class, 'method']` pair, a first-class callable or `__FUNCTION__`: 0 points on either corpus
   (`alts-r1.out`, cb-other; every one of the 214 sites is one of those, `sites15.out`), so no
   query change; not taken in this round, as it needs a hand-written match and fixture for each
   callback function. **User's call (fix round 1):** `compact` (call 10) is labelled with 0
   sites while the callbacks are excluded; the D18.8 form would make the two consistent at no
   corpus cost.
9. **`is_callable` and `class_implements`/`parents`/`uses` are excluded.** With autoload on, an
   unknown class name runs the registered autoloaders (`spl-probe.out` (11); `standard-probe.out`
   (3)), as `Core.class_exists`, excluded in slice 8 with the loaders labelled at
   `spl_autoload_register` and `spl_autoload_call`. Cost: none on either corpus measured; the
   autoloader stays the point. Alternative: sink/reflection; not taken, as slice 8 did not for
   `class_exists`.
10. **`compact` is sink/reflection.** It reads the local variables its strings name, so a name
    from input returns whichever local it names (`standard-probe.out` (4)), as `extract` and
    `constant` (this map) and `builtins.vars` (python.yaml L272). Cost: 0 sites on either corpus.
    Alternative: excluded as the program's own names; not taken, as `extract` is labelled.
11. **The SPL containers' `unserialize` is sink/deserialize, their `serialize`
    propagator/format; the rest of the containers excluded.** `ArrayObject`, `ArrayIterator`,
    `SplDoublyLinkedList` and `SplObjectStorage::unserialize` built an object of the class the
    bytes named, running its `__wakeup` and `__destruct`, and an unknown class went to the
    autoloader (`spl-probe.out` (2)-(6)), with no `allowed_classes` option. Sink-only, as
    slice-14 judgement call 2. The `__serialize`/`__unserialize` hooks take an array already
    decoded ((7)) and `SplFixedArray::__wakeup` (removed in 8.4, rests on the stub) runs after
    the decode, so they are excluded. Cost: 0 sites on either corpus (Findings 3).
    Alternative: the containers' constructors as propagators; not taken (`container/*`, go.yaml
    L1248; `java.util.Collection.*`, java.yaml L3346).
12. **`RegexIterator` and `RecursiveRegexIterator` are excluded.** They filter, match, split or
    replace an iterator's elements by a preg pattern (`spl-probe.out` (9)); 8.5.12 refuses an
    `e` modifier. A filter over a list, as `preg_grep` (this map), cannot be tied to the value a
    sink uses at the function level. Cost: 0 sites on either corpus. Alternative:
    sanitizer/allowlist as `preg_match`; not taken, since a filtered list is not a checked value.
13. **mb regex: the tests are sanitizer/allowlist, the replaces sink/code-eval.** `mb_ereg`,
    `mb_eregi`, `mb_ereg_match` and the aliases `mbereg`, `mberegi`, `mbereg_match` follow
    `preg_match` (this map, slice-14 judgement call 7) and `regexp.MatchString` (go.yaml L1034);
    `$` matched before a final newline, as in preg (`mb-probe.out` (2)). `mb_ereg_replace`,
    `mb_eregi_replace` and the aliases evaluated the replacement as PHP with the `e` option
    through 7.4 (the stub's documentation; deprecated in 7.1); 8.5.12 refuses the option ((1),
    (1b), (1c)), and no generated form reads the options, so every replace is a code-eval point,
    as `assert` and `create_function` (this map) are for their removed forms. Fix round 1 labels
    the subject too (`args: [1, 2]`): with `e`, PHP 7.4 pastes the subject's matched text into
    the replacement at its backreferences, unescaped, before evaluating it (php-src's PHP-7.4
    `ext/mbstring/php_mbregex.c`, where `mb_regex_substitute` fills the buffer
    `zend_eval_stringl` evaluates, and the PHP manual's "No automatic escaping will happen"; read
    on 2026-11-27 through a fetch, not probed, as 8.5.12 refuses the option). `mb_regex_set_options`
    is excluded: whether 7.4 took `e` there is neither in the stub nor probed. The search and
    split functions are excluded as `preg_match_all` and `preg_split` (this map). Cost: 0 sites
    of any mapped mb regex name on either corpus. Alternative 1: the replaces excluded as 8.0
    removed the option; not taken, as the map covers 7.4 (the surface's range). Alternative 2: a
    D18.8 `match:` entry labelling only a call with a fourth (options) argument, since a
    three-argument call cannot take `e`: 0 sites either way (`alts-r1.out`, mb-4); not taken in
    this round, as it needs a hand-written match and fixture. **User's call (fix round 1):** on
    8.x every replace is a code-eval point that evaluates nothing, as `assert` (slice-8
    judgement call 8).
14. **Decoders of escapes are propagator/copy; encodings, normalization and IDN encoding are
    excluded.** `mb_decode_numericentity` turned `&#60;script&#62;` into `<script>`
    (`mb-probe.out` (4)), as `html_entity_decode` (this map) and `html.UnescapeString` (go.yaml
    L430); `idn_to_utf8` decodes punycode (`intl-probe.out` (5)), as `encodings.idna.ToUnicode`
    (python.yaml L672). Excluded: `mb_encode_numericentity` (the caller's code ranges decide
    what it escapes), `idn_to_ascii` (`encodings.idna.ToASCII`, python.yaml L9260, excluded; a
    fullwidth solidus became `/`), `Normalizer` and `Transliterator` (NFKC turned `＜script＞`
    into `<script>`: (3); `unicodedata.normalize`, python.yaml L21808; `java.text.Normalizer*`,
    java.yaml L3221), the charset and width conversions (`mb_convert_kana('＜', 'a')` gave `<`:
    `mb-probe.out` (6)), `utf8_decode`, `mb_check_encoding`, and the MIME header decoders
    (`imap_mime_header_decode`, this map; `email.header.decode_header`, python.yaml L8037).
    Cost: none in a query. The normalizations that can make markup after an escape have no
    facet (Limits 4). **User's call (fix round 1):** `Normalizer`, `mb_convert_kana` and
    `Transliterator` are excluded though they turn a fullwidth `＜` into `<` after an escape,
    the effect `mb_decode_numericentity` is propagator/copy for; as propagator/copy they would
    cost nothing in a query (propagators affect none).
15. **Locale and time are excluded.** `setlocale` is process-wide: `sprintf('%.1f', 1.5)` gave
    `'1,5'` under `de_DE`, `(string) 1.5` and `strtoupper` did not change (`standard-probe.out`
    (9)); no facet names a locale (`locale.setlocale`, python.yaml L12959). A timezone name is
    never a path (`new DateTimeZone('../../../../etc/passwd')` threw, `date_default_timezone_set`
    refused it: `intl-probe.out` (9)). `date.*`, `sleep`, `strptime` and the clocks follow
    `time.*` (go.yaml L1583) and python.yaml L19635, L19655. Cost: none.
16. **intl: `MessageFormatter` formats, the number parsers coerce, `isSuspicious` checks; the
    rest excluded.** `MessageFormatter::format`, `formatMessage` and their functions put the
    values into the pattern (`intl-probe.out` (7)), propagator/format as
    `java.text.MessageFormat.format` (java.yaml L957); `NumberFormatter::parse` read `1,234abc`
    as 1234.0 ((6)), type-coerce as `java.text.NumberFormat.parse` (java.yaml L958);
    `Spoofchecker::isSuspicious` returned true for a Cyrillic `a` in `paypal` ((4)), a dedicated
    validator (D18.6). Excluded: `MessageFormatter::parse` and `IntlDateFormatter`'s parsers
    (small-grammar parsers; `java.text.MessageFormat.*`, `DateFormat*`, java.yaml L3220, L3214),
    `areConfusable`, `Locale::acceptFromHttp` (it parses the value given and reads no header:
    (10)), Collator (java.yaml L3212), and the formatters' format of typed values. Cost: 0 sites
    of any mapped intl name on either corpus; Cacti's 3 `numfmt_*` sites are `create`, `format`
    and `set_attribute`, excluded.
17. **`ResourceBundle` reads a file: sink/file-read and source/file-read.** `create` opened
    `<directory>/<locale>.res`, and the locale `'../other/x'` read a file outside the directory
    given (`intl-probe.out` (1)), so both arguments decide the path (`args: [0, 1]`); the
    resources are the file's content (source, as slice-14 judgement call 20). Precedent:
    `gettext.translation` (python.yaml L817); contrary: `java.util.ResourceBundle` (java.yaml
    L3311) is excluded, as Java's lookup is on the class path, not a directory the caller names.
    With `bundle` null it reads ICU's data, which no generated form tells apart. Cost: 0 sites.
    Fix round 1 maps `ResourceBundle::getLocales` and `resourcebundle_locales`, excluded before
    under `intl.*` as accessors, the same way at the bundle directory (`args: [0]`): each opened
    `<directory>/res_index.res` and returned its `InstalledLocales` (`['root', 'xx_probe']` from
    a genrb-built index), through `<dir>/rb/../rbi` too, and false for a directory with none
    (`intl-probe.out` (14)); the names returned are the file's content (source). Cost: 0
    sites.
18. **gd's loaders read and decode a file: sink/file-read, sink/deserialize and
    source/file-read; `imagecreatefromstring` sink/deserialize.** The 13 path loaders opened a
    path, a `php://filter` URL and a `phar://` member (`gd-probe.out` (3)) and refused a
    malformed file; `imagecreatefromstring` decoded PNG bytes and refused garbage ((4)).
    Precedent: `javax.imageio.ImageIO.read` (java.yaml L1249), `tkinter.PhotoImage.read`
    (python.yaml L2181), `image.Decode` (go.yaml L456); the source as slice-14 judgement call
    20. `imagecreatefromxpm` is mapped although 8.5.12 lacks XPM (`exists15.out`), on the stub.
    `getimagesizefromstring` (a format probe, `standard-probe.out` (17)) is excluded, as
    `getimagesize` (this map); contrary: `image.DecodeConfig` (go.yaml L457) is
    sanitizer/allowlist. Cost: Cacti's 4 loader calls (`imagecreatefromgif`,
    `imagecreatefrompng`, two `imagecreatefromstring`; 6 points; Findings 4), FreshRSS none.
19. **gd's writers are sink/file-write at the path argument.** Each wrote to a path, a
    `php://filter` URL and an open stream; with no path or null it writes to the output instead
    (`gd-probe.out` (1), (2)); no generated form tells the two apart, so `imagegif($im)` into
    an output buffer is a file-write point (Limits 2). `imagegd` and `imagegd2` opened and left
    the path empty, as GD format support is disabled in the pinned build. `image2wbmp`,
    `jpeg2wbmp` and `png2wbmp` were removed in 8.0 and rest on the stub. Precedent:
    `javax.imageio.ImageIO.write` (java.yaml L1251), `tkinter.PhotoImage.write` (python.yaml
    L2182). Contrary: slice-9 judgement call 6 leaves `readfile`'s write to the output
    unlabelled, the path being the concern, which argues against labelling the output form
    file-write. Cost: Cacti's 5 writer points (Findings 4), each an output-buffer write with no
    path. They change neither query: without them `sink − sanitizer` stays 987 and `source-sink`
    248 (`alts-r1.out`, gd-path). `png2jpeg` and `png2gif` stay on `sink − sanitizer` through
    their `imagecreatefromstring` deserialize points; `sinks15.out`'s "only through them" drops
    all of group 15's sink points, not the writers alone. Alternative 1: a D18.8 `match:` entry
    labelling a writer only with a second argument that is not null, which would drop the 5
    points at no query cost; not taken in this round, as it needs a hand-written match and
    fixture for each of the 11 writers. Alternative 2: html-render for the output form; not
    taken, as an image is not markup. **User's call (fix round 1):** a gd writer with no path
    stays a file-write point, against slice-9 judgement call 6.
20. **gd's fonts: sink/file-read and sink/deserialize.** `imageloadfont` opened its file through
    the stream layer and refused a truncated one ((5)); the four FreeType functions open the font
    by the file system only (a `php://filter` URL was not opened) and refused a garbage file
    ((6)). Precedent: `java.awt.Font.createFont` (java.yaml L144). Cost: Cacti's 4 FreeType
    calls, 8 points (Findings 4), each a font of the program's own list or configured directory.
21. **`bindtextdomain` is sink/file-read; the lookups are excluded.** After `bindtextdomain`,
    `gettext` returned the translation in `<directory>/<locale>/LC_MESSAGES/<domain>.mo`
    (`intl-probe.out` (2)), so the directory and the domain decide the file (`args: [0, 1]`;
    `gettext.translation`, python.yaml L817). The lookups return the catalog's text for the
    program's own message id (`gettext.gettext`, python.yaml L10867, excluded); `textdomain` and
    `bind_textdomain_codeset` set names (python.yaml L10875, L10859). Contrary:
    `gettext.bindtextdomain` (python.yaml L10860) is excluded, "in-memory settings; the open
    happens in translation()". PHP has no `translation()`: the catalog is opened inside the
    lookups, which this map excludes as the program's own message ids, so the setting is the
    one place the directory shows. Cost: 0 sites of `bindtextdomain`; Cacti's 1 `_` site is
    excluded. **User's call (fix round 1):** PHP labels the setting where Python labels the open.
    The `enchant_broker_set_dict_path` and pspell directory notes, which cite `bindtextdomain`,
    cite L10860 as contrary too.
22. **enchant and pspell: the file-path settings are sinks, the rest excluded; neither is in
    the pinned build.** `enchant_broker_set_dict_path`, `pspell_config_dict_dir` and
    `_data_dir` sink/file-read; the word-list files, `enchant_broker_request_pwl_dict`,
    `pspell_config_personal`, `pspell_config_repl` and `pspell_new_personal`, sink/file-read and
    sink/file-write; `pspell_save_wordlist` sink/file-write. Fix round 1 gave the four list
    files both labels: the first run had the enchant list file-read only and the pspell ones
    file-write only, though by the stub each is both loaded and written (`enchant_dict_add` adds
    to the list `enchant_broker_request_pwl_dict` opened; `pspell_config_personal`'s file is the
    word list, created if missing; `pspell_new_personal` loads the list whose added words it
    stores; `pspell_config_repl`'s file holds the pairs `pspell_store_replacement` stores). The
    `enchant.*` and `pspell.*` reasons now say the additions go to those files. Every enchant
    and pspell function is undefined on 8.5.12 (`exists15.out`), so each label rests on the
    stub's documentation and is unprobed (`os.Open`, go.yaml L937; `os.OpenFile`, go.yaml L938;
    `bindtextdomain`, this map, with python.yaml L10860 contrary, call 21). Cost: 0 sites.
23. **Arbitrary-precision numbers: the constructors coerce, the arithmetic is excluded.**
    `gmp_init` and `new GMP` read an integer string (`'0x1A'` with base 0 gave 26; `new
    GMP('42abc')` was refused: `intl-probe.out` (12)); `new BcMath\Number` refused `'1e3'`
    ((11)); type-coerce as `java.math.BigInteger`/`BigDecimal` (java.yaml L524, L523) and
    `decimal.Decimal` (python.yaml L462). The arithmetic, `bcscale` (process-wide, (11)),
    `gmp_import`/`export` and calendar are excluded (`math/big.*`, go.yaml L1423). Cost: 3
    FreshRSS and 8 Cacti `gmp_init` points, within judgement call 5's coerce counts.
24. **Process facts are excluded.** `getrusage`, `memory_get_usage`, `sys_getloadavg`,
    `gettimeofday`, `microtime` and `hrtime` return numbers about the process or host
    (`standard-probe.out` (16)) (`resource.getrusage`, `os.getloadavg`, python.yaml L16424,
    L14978). Cost: none.
25. **phpstorm-stubs artifacts are excluded.** `PS_UNRESERVE_PREFIX_*` functions and
    `___PHPSTORM_HELPERS\*` are names no PHP program can call (`exists15.out`), as
    `standard.PS_UNRESERVE_PREFIX_eval` (this map). Cost: none.

## Limits

1. **Most group-15 labels have 0 corpus sites.** Neither corpus calls `compact`, the SPL
   containers' `unserialize`, the mb regex functions, `bindtextdomain`, `ResourceBundle`,
   `MessageFormatter`, `NumberFormatter::parse`, `isSuspicious`, `BcMath\Number`, enchant or
   pspell (`files-15/counts15.out`). Those labels are checked by fixtures and probes only.
2. **No generated form reads an argument's value**, so these are one point each (a D18.8
   `match:` entry could read some; calls 7, 8, 13 and 19 name it with its measured cost): a gd
   writer with a path and with none (judgement call 19); `settype` to a number and to a string
   (call 5); `in_array` strict and loose (call 7); `mb_ereg_replace` with and without `e`
   (call 13); `ResourceBundle` with a directory and with null (call 17); `addslashes` before a
   MySQL query and before anything else (call 4).
3. **A function-level sanitizer clears by presence** (L102), and a cast is no point. The
   coercions clear 59 Cacti and 2 FreshRSS functions. Read one by one, the coerced value reaches
   a labelled sink argument in 18 of the 59 and 2 of the 2, only an unlabelled argument of a
   sink call in 2 of the 59, and no sink of the function in 39 of the 59 (judgement call 5,
   `files-15/coerce-classes15.out`). `(int)` and `(float)` casts get no point: 127 FreshRSS and
   523 Cacti numeric casts in the regress scope, against 19 and 316 `intval` and `floatval`
   calls (`files-15/casts-r1.out`), so a function a cast guards stays on `sink − sanitizer`.
4. **The type checks, membership tests and normalizations have no point** (judgement calls 6, 7,
   14): `sink − sanitizer` lists functions an `is_numeric`, a `ctype_digit` or a strict
   `in_array` guards (Cacti's `lib/rrd.php:3986` cookie check among them), and a normalization
   that makes markup after an escape gets no propagator point.
5. **No stream row covers gd, intl or gettext.** The surface's `path=` rows (77) list none of
   the gd loaders, writers or fonts, `ResourceBundle` or `bindtextdomain`, so a literal
   `php://filter` or `phar://` URL at their path argument gets no stream point beside the
   entry's own (`grep -o 'path=…' coverage/php-api-surface.txt`).
6. **The ids absent from 8.5.12 rest on the stub's documentation** (judgement calls 13, 18, 19,
   22): every enchant and pspell function, `image2wbmp`, `jpeg2wbmp`, `png2wbmp`,
   `imagecreatefromxpm` (no XPM in the build), the `mbereg*` aliases, `SplFixedArray::__wakeup`
   (`exists15.out`).
7. **Functions read before are not re-read** (C105), as slice 14 Limits 7.

## Deviations

1. **`witness-15.sh`** (new, outside row 15's file list; staged for this slice, as the brief
   says, and untracked in git, as every file this slice adds) was written at 12:40:06, after the
   start commit `221110b` (12:04:23; the file's mtime and the commit's date). It is
   `witness-14.sh` with N=15, the logs named `w15-*`, the expected count 1768, and one added
   check in step (1): `grep -c . /tmp/php-ids-unreviewed.txt` prints 0, since group 15 is the
   last group (`diff` of the two: 34 changed lines).
2. **`evidence/files-15/`** (new, outside row 15's file list): the probes, counts and checks the
   map's notes, the reads and this file cite. Each probe runs with `$PHP_BIN -n` and `TMPDIR`
   in the scratch directory, exit 0, its output kept beside it with no machine path in it.
   `intl-probe.php` embeds a 124-byte `.res` built by ICU 79.1's `genrb` from a one-line source
   (its comment holds the source), since a hand-made file cannot be told from a missing one.
3. **Copied scripts.** `files-15/stub-params.php` is slice 14's with its comment changed (`diff`:
   2 lines). `args15.py`, `unprobed15.py`, `tally15.py`, `recall15.py` and `ss-group15.py` are
   their files-14 versions with the group changed. `cites15.py` also takes a class glob
   (`SPL.ArrayObject.*`) whose class row is in group 15. `check15.py` extends check (4) to
   exclusions of any group and adds check (5), 0 unreviewed over the surface. `sinks15.py`
   splits gd's points out where `sinks14.py` split `json_decode`'s.
4. **The map's header comment is rewritten outside group 15.** Its sentences on the seed entries
   ("Every seed entry's note holds `seed, provisional (C104)`; …", and the group-9 output note
   with C121) are replaced by one saying each seed entry was re-decided in its group's slice and
   none keeps its marker, since the brief requires `grep -c 'seed, provisional' maps/php.yaml`
   to print 0 and the old sentence held the string. The glob sentence now names group 15 and
   `check15.py`. Text only; no entry or exclusion outside group 15 changed (`check15.out` (3)).
5. **`make generate` ran twice.** The first run (12:36-12:52, real 947.87 s, exit 0;
   `fix15/first-generate.log`, load 9.72 / 7.42 / 6.70 before and 6.16 / 8.94 / 9.32 after)
   was on a map whose `octdec` and `bindec` notes cited `hexdec`'s probe value and whose
   `SplFixedArray::__wakeup` reason called it an array hook. Those three texts were corrected
   (`fix15/map-first-generate.yaml` is the first state; `diff` with the map the second `make generate` read,
   `fix15/r1/map-r0.yaml`: those 3 lines; fix round 1 changed the map after it)
   and `make generate` ran again; only the second state is measured.
6. **`04-slices.md` is not edited** (the brief's file list excludes it), as slices 10-14.
   `docs/plans/express-map/.gate-3-review.json` is modified in the working tree and untouched
   by this slice.

## Checks run here

- `build/validate.py maps/php.yaml`: `maps/php.yaml: ok (0 errors)`; `build/fmt_map.py --check
  maps/php.yaml` exit 0 (`scan-results/php-map/fix15/validate.txt`, `fmt.txt`; also run before
  each `make generate`). The backslashes of `bcmath.BcMath\Number` and the stub artifacts'
  `___PHPSTORM_HELPERS\` names are one byte each (`xxd`: `5c`); no `\\` in an added line
  (`git diff maps/php.yaml | grep '^+' | grep -c '\\\\'`: 0).
- `files-15/check15.py` against `git show 221110b:maps/php.yaml` (`check15.out`): the five bounds
  above, exit 0. `grep -c 'seed, provisional' maps/php.yaml`: 0. `build/coverage.py maps/php.yaml
  --list unreviewed | wc -l`: 0.
- `files-15/args15.py` (`args15.out`; its count line is its stderr, `args15.err`): `checked 102
  args lists, 0 missing`, exit 0. Every list was read beside the stub's names: each names the
  value coerced, matched or decoded, a path, directory, font or word-list file, the bytes
  unserialized, the replacement evaluated or the variable name `compact` reads; never a flags
  integer, a base, a size or a locale's options.
- `files-15/unprobed15.py` (`unprobed15.out`): `0 notes cite no files-15 output and do not say
  they rest on the stub`.
- `files-15/cites15.py` (`cites15.out`): `84 distinct citations, 1 to read by hand`: java.yaml
  L321 (`java.lang.Boolean.parseBoolean`), cited as the contrary precedent "against" it, which
  its line is. A scratch script printing the api on each cited line of group 15's notes and
  reasons (93 lines) was read by hand; it caught one wrong citation, `java.text.NumberFormat`'s
  "L3196-L3233 remainder" in `number_format`'s reason, now `java.text.NumberFormat.*`, java.yaml
  L3222. The "this map" citations were checked by a grep of each id in `maps/php.yaml`.
- `files-15/exists15.php` (`exists15.out`): which group-15 functions and classes 8.5.12 defines
  (judgement calls 22, 25).
- The probes, each rerun after its last edit, exit 0: `standard-probe.php`, `spl-probe.php`,
  `gd-probe.php`, `mb-probe.php`, `intl-probe.php`, `exists15.php`. A grep for `Users`,
  `/private` and `/var/` over the `.out` files printed nothing. The temporary directory was
  empty afterwards.
- `make generate` (detached, `/usr/bin/time -p`), the second run: real 713.84 s, `exit=0`, load
  5.64 / 8.56 / 9.17 before (12:52) and 3.42 / 4.11 / 6.13 after (13:04) (`fix15/generate.log`,
  `generate-load-before.txt`, `generate-load-after.txt`). `build/generate.py --check
  maps/php.yaml` afterwards: `maps/php.yaml: 1297 rules in 8 role files; 8 fixture files` and
  `generated output matches maps/`, exit 0 (`fix15/drift-php.txt`).
  - `coverage/php-coverage.json`: 6016 symbols, mapped 1097, excluded 4919, unreviewed 0
    (100.0% reviewed; slice 14's 1008, 3241 and 1767, with group 15's 89 and 1679; the seed
    `abs` was already excluded).
- The hand fixtures, each `opengrep scan --test --timeout 0` on its regenerated role file
  (`fix15/green-<role>.txt`): `poi-sink.php` 253/253, `poi-source.php` 83/83,
  `poi-propagator.php` 37/37, `poi-sanitizer.php` 34/34, and the unchanged `poi-config.php`
  22/22, `poi-entrypoint.php` 12/12, `poi-crypto.php` 79/79 and `poi-guard.php` 12/12.
- `make php-test` (detached, `/usr/bin/time -p`): real 608.65 s, `exit=0`; `Ran 119 tests in
  106.887s`, `OK (skipped=2)`; `Ran 208 tests in 501.367s`, `OK (skipped=2)`. The skips are the
  APFS non-UTF-8 name test and P46b, P54 and P69 (`PHP_MEASURE unset`). Load 2.79 / 3.79 / 5.85
  before, 5.54 / 5.60 / 5.82 after (`fix15/php-test.txt`, `php-test-load-before.txt`,
  `php-test-load-after.txt`).
- `make regress-php` (detached, timed): above, exit 0.
- `counts15.sh` rerun on this regress's oracle: byte-identical to the kept `counts15.out`
  (`cmp`). `recall15.py`, `ss-group15.py` and `sinks15.py` exit 0 on this regress's records.
- The classification witness's step (1) with N=15 (a scratch copy of its lines,
  `fix15/step1.txt`): `unreviewed exit=0`, `mapped exit=0`, `excluded exit=0`; want 1768;
  unreviewed ∩ group 15: 0; decided ∩ group 15: 1768; `seed exit=0` and seed ∩ group 15: 0; the
  added check, unreviewed over the surface: 0. The copy's two `cp $SP/…` lines, for stage b's
  logs, printed `No such file` and touched nothing the step reads.
- The immutability check (the same copy, `fix15/step1.txt`): `diff=0`, `status=0`.
- The reads' key set: 1 `- read:` line, the function of `files-15/new-functions.tsv`.
- Not run here, by the brief: `make check` and the witness itself.

## tdd lines

The positives' reds are runs against scratch rules built by `generate.build(...,
out_root=scan-results/php-map/fix15/out)` from a copy of `maps/php.yaml` without group 15's 89
entries (`fix15/redbuild.log`: `dropped 89 group-15 entries`, 1,170 rules in 8 role files, the
start commit's count; outputs `fix15/red-<role>.txt`). The negatives' reds are mutant role files,
each the regenerated role file with one rule's body replaced
(`scan-results/php-map/fix15/mut/<name>.yaml`, made by a scratch script; outputs
`mut/red-<name>.txt`). Every green is the run on the rules this slice's second `make generate`
wrote (`fix15/green-<role>.txt`), `opengrep scan --test --timeout 0 --config
rules/php/poi-<role>.yaml tests/php/poi-<role>.php`. Each red's "no YAML rule" list equals the
fixture's new `ruleid` ids (`fix15/redcmp.txt`: sink 29, source 4, propagator 10, sanitizer 13,
each `equal True`).

tdd: red sink — scratch rules without group 15: `'ruleid' annotation with no YAML rule=` the 29 new ids (compact, the four SPL unserialize, mb_ereg_replace, mb_eregi_replace, bindtextdomain, the three ResourceBundle, imagecreatefrompng and imagecreatefromjpeg file-read and deserialize, imagecreatefromstring, imagepng, imagejpeg, imagettftext and imageftbbox file-read and deserialize, imageloadfont file-read and deserialize, the two enchant and three pspell sinks) (fix15/red-sink.txt)
tdd: green sink — 253/253: All tests passed (fix15/green-sink.txt)
tdd: red source — scratch rules: no YAML rule= the 4 new ids (ResourceBundle, ResourceBundle-create, imagecreatefromgif, imagecreatefromwebp) (fix15/red-source.txt)
tdd: green source — 83/83: All tests passed (fix15/green-source.txt)
tdd: red propagator — scratch rules: no YAML rule= the 10 new ids (strval, sscanf, stripslashes, stripcslashes, ArrayObject serialize, mb_decode_numericentity, idn_to_utf8, MessageFormatter formatMessage and format, msgfmt_format_message) (fix15/red-propagator.txt)
tdd: green propagator — 37/37: All tests passed (fix15/green-propagator.txt)
tdd: red sanitizer — scratch rules: no YAML rule= the 13 new ids (addslashes, intval, floatval, settype, hexdec, gmp_init, GMP, BcMath\Number, NumberFormatter parse, numfmt_parse, mb_ereg, mb_ereg_match, Spoofchecker isSuspicious) (fix15/red-sanitizer.txt)
tdd: green sanitizer — 34/34: All tests passed (fix15/green-sanitizer.txt)
tdd: red negative spl-untyped — ArrayObject unserialize as `$X->unserialize(...)`: incorrect lines [711, 714, 717, 720], 720 the untyped `$other->unserialize($data)` ok line (mut/red-spl-untyped.txt); green: sink 253/253
tdd: poi-sink.php `imagestring($im, 1, 5, 5, $s, 0);` (756 after fix round 1; 751 in the first run) gives no `imagepng` point. This exercises no guard or form of the generated rule, a bare `imagepng(...)`: it pins the engine's exact-name matching against an invented `image*` pattern (fix round 1, Minor 2) — red: the mutant `fix15/r1/mut/gd-anycall.yaml`, the rule as any `image*($IM, ...)` call: `260/261: 1 unit tests did not pass: ✖ poi-php-sink-file-write--gd-imagepng missed lines: [], incorrect lines: [740, 742, 744, 748, 750, 752, 754, 756]` — green: sink 261/261 (fix15/r1/green-sink.txt)
tdd: poi-source.php `$t = imagecreatetruecolor(10, 10);` (300; 297 in the first run) gives no `imagecreatefromgif` point. This exercises no guard or form of the generated rule, a bare `imagecreatefromgif(...)`: it pins the engine's exact-name matching against an invented `imagecreate*` pattern (fix round 1, Minor 2) — red: the mutant `fix15/r1/mut/gd-anycreate.yaml`: `84/85: 1 unit tests did not pass: ✖ poi-php-source-file-read--gd-imagecreatefromgif missed lines: [], incorrect lines: [298, 300]` — green: source 85/85 (fix15/r1/green-source.txt)
tdd: poi-propagator.php `$k = strtolower($s);` (117) gives no `stripslashes` point. This exercises no guard or form of the generated rule, a bare `stripslashes(...)`: it pins the engine's exact-name matching against an invented `stripslashes|strtolower` pattern (fix round 1, Minor 2) — red: the mutant `fix15/r1/mut/case-copy.yaml`: `36/37: 1 unit tests did not pass: ✖ poi-php-propagator-copy--standard-stripslashes missed lines: [], incorrect lines: [117]` — green: propagator 37/37 (fix15/r1/green-propagator.txt)
tdd: poi-sanitizer.php `$m = (int) $n;` (121) gives no `intval` point. This exercises no guard or form of the generated rule, a bare `intval(...)`: it pins that no generated form matches a cast (Limits 3), against an invented `(int) $X` form (fix round 1, Minor 2) — red: the mutant `fix15/r1/mut/intval-cast.yaml`, the rule with `(int) $X` added: `33/34: 1 unit tests did not pass: ✖ poi-php-sanitizer-type-coerce--standard-intval missed lines: [], incorrect lines: [121]` — green: sanitizer 34/34 (fix15/r1/green-sanitizer.txt)
tdd: poi-sanitizer.php `$o = $other->intval($n);` (123), a method named `intval`, gives no `intval` point. This exercises no guard or form of the generated rule, a bare `intval(...)`: it pins that the engine's function pattern does not match a method call, against an invented method form (fix round 1, Minor 2) — red: the mutant `fix15/r1/mut/intval-method.yaml`, the rule with `$O->intval(...)` added: `33/34: 1 unit tests did not pass: ✖ poi-php-sanitizer-type-coerce--standard-intval missed lines: [], incorrect lines: [123]` — green: sanitizer 34/34 (fix15/r1/green-sanitizer.txt)
tdd: red sink (fix round 1) — the first run's rules (`fix15/r1/out0/`): `'ruleid' annotation with no YAML rule=poi-php-sink-file-read--intl-ResourceBundle-getLocales, poi-php-sink-file-read--intl-resourcebundle__locales, poi-php-sink-file-read--pspell-pspell__config__personal, poi-php-sink-file-read--pspell-pspell__config__repl, poi-php-sink-file-read--pspell-pspell__new__personal, poi-php-sink-file-write--enchant-enchant__broker__request__pwl__dict` (fix15/r1/red-sink.txt)
tdd: green sink (fix round 1) — 261/261: All tests passed (fix15/r1/green-sink.txt)
tdd: red source (fix round 1) — the first run's rules: `no YAML rule=poi-php-source-file-read--intl-ResourceBundle-getLocales, poi-php-source-file-read--intl-resourcebundle__locales` (fix15/r1/red-source.txt)
tdd: green source (fix round 1) — 85/85: All tests passed (fix15/r1/green-source.txt)
tdd: red negative spl-untyped (fix round 1, rerun on this round's rules) — `260/261: ✖ poi-php-sink-deserialize--SPL-ArrayObject-unserialize missed lines: [], incorrect lines: [713, 716, 719, 722]`, 722 the untyped `$other->unserialize($data)` ok line (fix15/r1/mut/red-spl-untyped.txt); green: sink 261/261

## Fix round 1

The independent label review (C102) returned FIX FIRST: 3 Major, 2 Minor, further minors, three
nits and six label disagreements left to the user. Each item and what changed is below. The map
changes are made by the slice's scratch edit script (`$S/edit15.py`, rerun from `git show
221110b:maps/php.yaml` and laid out with `build/fmt_map.py`); the fixtures, `intl-probe.php`
and this file are edited by hand or by scratch scripts. This round's runs are under
`scan-results/php-map/fix15/r1/`. The first run's map is `r1/map-r0.yaml`, its rules
`r1/out0/rules/php/` (a copy of `rules/php/` taken before any edit, 1,297 rules), this file's
first state `r1/slice-15-r0.md`, the four hand fixtures' first state `r1/poi-<role>.php`, and
the first outputs of the `files-15` scripts this round reran `r1/<script>-r0.out`. The edit
script also rewrites the alternatives' scratch map (`fix15/alt/maps/php.yaml`); it was
restored to the first run's state, which produced `fix15/alt/<corpus>.poi.jsonl`, by rerunning
the first run's edit script (its `maps/php.yaml` output was `cmp`-equal to `r1/map-r0.yaml`);
this round's version is `r1/alt-map-r1.yaml`, not scanned.

Counts, before → after: rules 1,297 → 1,305 (sink 631 → 637, source 261 → 263); group 15's
labels 127 → 135, mapped 89 → 91, excluded 1,679 → 1,677; `coverage/php-coverage.json`
mapped 1,097 → 1,099, excluded 4,919 → 4,917, unreviewed 0. `sink − sanitizer` and
`source-sink` do not change: FreshRSS 324 (map 256) and 34, Cacti 987 (map 983) and 248
(`alts-r1.out`, "as classified"; the regress's `source-sink` lines). The 8 new rules have no
corpus site.

### Major 1: the D18.8 alternative, and "cannot tell apart"

A D18.8 `match:` entry (DECISIONS.md D18 item 8; `fmt.Fprintf`, go.yaml L412; `curl_setopt`'s
reason in this map) can read an argument, so "a point cannot" was wrong. Calls 7, 8, 13 and 19
now name that alternative with its measured cost (`files-15/alts-r1.py` over this round's
regress records, `alts-r1.out`):

- **gd writers with a path only** (call 19): Cacti's 5 writer points all have no path; without
  them `sink − sanitizer` stays 987 (map 983) and `source-sink` 248. The review's "png2jpeg and
  png2gif are on `sink − sanitizer` only through those points" does not hold:
  `sinks15.out`'s "only through them" drops all of group 15's sink points, and both functions
  keep their `imagecreatefromstring` deserialize point. Call 19 also cites slice-9 judgement
  call 6 as contrary.
- **callbacks with a callable other than a closure, a literal name or pair, a first-class
  callable or `__FUNCTION__`** (call 8): 0 points on either corpus.
- **`in_array`/`array_search` with a literal `true` or `strict: true`** (call 7): 124 and 203
  points, clearing 17 and 42 functions (324 → 307, 987 → 945; map 256 → 242, 983 → 941).
- **`mb_ereg_replace` with a fourth argument** (call 13): 0 sites either way.

None is taken in this round; each needs a hand-written match and fixture, and calls 8, 13 and 19
leave the label to the user. "A point cannot" is now "no generated form can" in Limits 2, in
calls 7, 13, 17 and 19, and in the gd writer, `mb_ereg_replace`, `mb_ereg` allowlist and
`settype` notes; the gd writer, `mb_ereg_replace` and callback notes and reasons name the D18.8
alternative and the call that leaves it to the user.

### Major 2: contrary precedent

- Call 21 cites `gettext.bindtextdomain` (python.yaml L10860, excluded: "in-memory settings;
  the open happens in translation()") as contrary, and says why PHP differs: it has no
  `translation()`, and the lookups that open the catalog are excluded. The notes of
  `bindtextdomain`, `enchant_broker_set_dict_path`, `pspell_config_dict_dir` and
  `pspell_config_data_dir` cite L10860 as contrary too.
- Call 8 and the callback exclusions' reasons (the array callbacks, `iterator_apply`, the
  callback filter iterators and their members, `mb_ereg_replace_callback`) no longer cite
  `builtins.map`/`filter` (python.yaml L4564, L4507) and `globalThis.Array.*` (javascript.yaml
  L1681) as agreeing. They cite slice-8 judgement call 10 (C142: "there the callee is a held
  function value, here it is a name") and `globalThis.setTimeout` (javascript.yaml L1675,
  excluded as an in-process timer with no control from outside, and because node refuses a
  string callback) as contrary. Call 8 keeps the Python
  and JavaScript names, qualified as no precedent by call 10's reasoning. The Labels by family
  "Reflection" line says the same.

### Major 3: the coercions' clearing, read function by function

Each of the 61 functions in `cleared15.out`'s `coerce` blocks was read at its coerce and sink
lines and classed in `files-15/coerce-classes15.tsv` (corpus, function, class, reason).
`coerce-classes15.py` joins it to `cleared15.out`, refuses a function in one and not the other
or an unknown class (each refusal run once: a dropped row, a misspelled class and an empty
blocks file each exit 1), and counts (`coerce-classes15.out`):

- Cacti 59: reaches 18, call-only 2, none 39; with a process-exec sink: reaches 2, none 5.
- FreshRSS 2: reaches 2.

"Reaches" means the coerced value, or one computed from it, is in a labelled argument of a sink
of the function; "call-only" an unlabelled argument of a sink call; "none" no sink of the
function. Call 5 and Limits 3 state 18, 2 and 39 of 59 and 2 of 2. The review's "a coercion on
a sink's line in only 7 of 59" counted same-line pairs; reading through assignments, 18 reach
a sink. Of the 7 process-exec functions none passes the coerced value to the command.

### Minor 1: `ResourceBundle::getLocales` and `resourcebundle_locales`

Probed (`intl-probe.php` (14), a 116-byte `res_index.res` built by ICU 79.1's `genrb` from the
source the probe's comment holds, embedded as base64): each returned `['root',
'xx_probe']` for the directory holding it, the same through `<dir>/rb/../rbi`, false for a
directory without one and for a `php://filter` URL, and over 100 locales for `''` (ICU's own
data). Both are now sink/file-read at `args: [0]` and source/file-read, as the constructor
(call 17). Fixtures: a sink and a source line each.

### Minor 2: five negatives that guard nothing

The `imagestring`, `imagecreatetruecolor`, `strtolower`, `(int) $n` and `$other->intval($n)`
lines exercise no guard or form of their generated rule, each a bare `name(...)`. Their tdd
lines are reworded as slice-13.md's fix round 1 did (each says what it pins, against which
invented pattern), and their fixture comments now say so on the line, as slice 14's re-check
fix did for `poi-source.php`. The mutants were rebuilt on this round's rules (`r1/mut/`), as
the fixture lines moved.

### Further minors

- **enchant and pspell made consistent** (call 22): `enchant_broker_request_pwl_dict`,
  `pspell_config_personal`, `pspell_config_repl` and `pspell_new_personal` carry sink/file-read
  and sink/file-write, as the stub has each list both loaded and written (`os.Open`, go.yaml
  L937; `os.OpenFile`, go.yaml L938, replacing `os.Create`). The `enchant.*` and `pspell.*`
  reasons now say the additions go to those files.
- **`mb_ereg_replace` `args: [1, 2]`** (call 13), for the four replace ids: with `e`, PHP 7.4
  pastes the subject's matched text, unescaped, into the code it evaluates. The note rests on
  php-src's PHP-7.4 `ext/mbstring/php_mbregex.c` (`mb_regex_substitute` fills the buffer
  `zend_eval_stringl` evaluates) and the PHP manual ("No automatic escaping will happen"),
  both read on 2026-11-27 through a fetch; no line number or commit was pinned, and it is not
  probed (8.5.12 refuses the option).
- **Casts** (call 5, Limits 3): `(int)`/`(float)` get no point. In the files `make
  regress-php` scans, PHP's tokenizer counts FreshRSS 125 `(int)`, 2 `(float)`, 19 `intval(`,
  0 `floatval(`; Cacti 485, 38, 310 and 6 (`files-15/casts-r1.py`, `casts-r1.out`; the
  `intval` counts equal the regress's `standard.intval` points, 19 and 310, by `grep -c`).
- **Call 6**: `ctype_*` alone as allowlist measured (55 and 30 points, clearing 9 and 4
  functions: 324 → 315, 987 → 983; map 256 → 248, 983 → 979), and `net.isIP`
  (javascript.yaml L815), `Statement.isSimpleIdentifier` (java.yaml L951) and
  `xml.utils.is_valid_name` (python.yaml L2543) cited as contrary.

### Nits

- Call 3's alternative names `escape-sql`, a `schema/roles.yaml` facet, in place of
  "escape-shell", which is none.
- The map header's glob sentence and this file's "What was built" now name groups 8, 10, 11,
  12, 14 and 15 (`check15.out` (2) shows no group-13 glob).
- The Reads line and Findings 4 cite 7703-7716 for the `GDFONTPATH` choice (the template check at
  7703 and the `$dejavu_paths` loop in it at 7704-7710, `getenv` at 7712, `putenv` at 7714-7716), not 7709-7711 and 7709-7712.

### Label disagreements left to the user

Each is in its judgement call, marked **User's call (fix round 1)**, with its cost and
alternative: callbacks against `compact` (call 8); `ctype_digit` against unanchored `preg_match`
(call 6); gd writers with no path against slice-9 judgement call 6 (call 19); `bindtextdomain`,
the setting where Python labels the open (call 21); the normalizations against
`mb_decode_numericentity` (call 14); `mb_ereg_replace` on 8.x (call 13). No label changed for
these.

### Checks run here (fix round 1)

- `$S/edit15.py`, then `build/fmt_map.py maps/php.yaml`: `group 15: 91 mapped ids, 506 exact
  exclusions, 43 globs`. `build/validate.py maps/php.yaml`: `ok (0 errors)`; `fmt_map.py
  --check`: exit 0. `grep -c 'seed, provisional' maps/php.yaml`: 0. No added map or fixture
  line holds a backslash (`diff` against `r1/map-r0.yaml` and the `r1/poi-<role>.php` copies,
  `grep -c '\\'`: 0 each).
- `check15.py` against the start map (`check15.out`): (1) 1,768 ids, 91 mapped, 1,677
  excluded, 0 unreviewed; (2) the same 148 globs and groups; (3) `[]`; (4) 0; (5) 0 of 6,016.
  `unprobed15.py`: 0. `args15.py`: `checked 108 args lists, 0 missing` (102 before; the 8 new
  labels less 2 sources, which carry no `args`). `tally15.py`: 135 labels, 29 entries with two.
  `cites15.py`: `85 distinct citations, 3 to read by hand`; the three are java.yaml L321 (as
  before), python.yaml L10860 (`gettext.bindtextdomain`, cited as contrary) and javascript.yaml
  L1675 (`globalThis.setTimeout`, cited as contrary), each read and correct. go.yaml L938 is
  `os.OpenFile`.
- `intl-probe.php` rerun from `files-15/` with `TMPDIR` in the scratch directory: exit 0; the
  `diff` against the first output adds only section (14). No `.out` file holds `Users`,
  `/private` or `/var/`; the temporary directory was empty afterwards.
- `make generate` (detached, `/usr/bin/time -p`): real 691.63 s, `exit=0`; load 3.08 / 4.16 /
  5.71 before (13:51), 2.81 / 3.20 / 4.29 after (14:02) (`r1/generate.log`,
  `generate-load-before.txt`, `generate-load-after.txt`). `build/generate.py --check
  maps/php.yaml`: `1305 rules in 8 role files; 8 fixture files`, `generated output matches
  maps/` (`r1/drift-php.txt`). `coverage/php-coverage.json`: 6016 symbols, mapped 1099,
  excluded 4917, unreviewed 0.
- Reds on the first run's rules (`r1/red-sink.txt`, `r1/red-source.txt`): each lists exactly
  the round's new `ruleid` ids, 6 and 2. Greens on the regenerated role files: sink 261/261,
  source 85/85, propagator 37/37, sanitizer 34/34 (`r1/green-<role>.txt`). The six mutants,
  rebuilt on this round's rules by a copy of the first run's script (`r1/mut/mut15r1.py`),
  each fails on its `ok` line, with the other lines its tdd line lists (`r1/mut/red-<name>.txt`; tdd lines).
- `make regress-php` (detached, timed): real 208.85 s, `exit=0` (Measurements). `recall15.py`
  and `ss-group15.py` outputs are byte-identical to the first run's (`cmp`); `sinks15.out`
  holds the same points, two same-line labels of `get_classic_tabimage` listed in the other
  order (`diff` of the sorted point lists: empty). Same-line findings come in no fixed order from
  one scan to the next: the qa pass re-ran `sinks15.py` on the witness's records and got the same
  points with the same-line labels of `get_classic_tabimage` and `rrdtool_create_error_image` in
  another order (sorted, identical); `sinks15.out` keeps one run's order. `alts-r1.py` on this regress equals its run on
  the witness's records before any edit (`r1/alts-r1-pre.out`; `diff`: empty).
- The classification witness's step (1) with N=15 and the immutability check (a scratch copy
  without the two stage-b `cp` lines, `r1/step1.txt`): `unreviewed exit=0`, `mapped exit=0`,
  `excluded exit=0`; want 1768; unreviewed ∩ group 15: 0; decided ∩ group 15: 1768; seed
  `exit=0`, 0; unreviewed over the surface: 0; `diff=0`, `status=0`.
- Not run: `make php-test` (nothing under `tests/tools` or `tools/` changed), `make check` and
  the witness itself (the brief).

## Witness of record

`bash docs/plans/php-map/evidence/witness-15.sh scan-results/php-map/w15 a`, then `… b`, run by the main agent on 2026-11-27, after fix round 1, the one fix made after the re-check and the qa fix (Reviews). Between the stages the main agent set this file's `- time:` line, the `regress-php` heading, the witness paragraph and the per-corpus times from stage a's logs; the `- recall:` and `- read:` lines were engineering's and matched unchanged.

- Stage a, 16:50:33–16:53:57 (load 2.78 / 3.07 / 2.96 at the start), on the qa fix's 1,305 rules:
  - (2) `make regress-php` exit=0, real 203.54 s, `uptime` after 10.92 / 6.70 / 4.51. `== freshrss` 1, `== cacti` 1; `source-sink` map 34 and +overlay 34 (FreshRSS), map 248 and +overlay 248 (Cacti).
- Stage b, 16:54:27–19:04:30 (load 7.48 / 6.30 / 4.45 at the start of `make check`):
  - (1) `unreviewed exit=0`, `mapped exit=0`, `excluded exit=0`; want 1768; unreviewed ∩ group 15: 0; decided ∩ group 15: 1768; seed exit=0 and seed ∩ group 15: 0 (`standard.abs`'s marker is removed); unreviewed over the whole surface: 0.
  - (3) recall lines 4; time line 1; `203.54 10.92/6.70/4.51` and its grep 1; over 0, `time-watch=0`; the recall lines match 4; unread 0. The recall watch: 0 +overlay lines under 90%, `recall-watch=0`.
  - (4) the `### Judgement calls` heading 1.
  - The immutability check: diff=0, status=0.
  - (2) `make check` exit=0, real 7,802.52 s: `Ran 840 tests in 4658.044s`, `OK (skipped=116)`, `--- passed=352 failed=0 no-fixture=0 ---` (352 in slice 14; this slice added no fixture pair). Load average after: 2.99 / 3.25 / 3.09.
  - The immutability check after `make check`: diff=0, status=0.

Two earlier witness runs are kept; their lines are not the measured ones:
- `scan-results/php-map/w15-pre-qa1/`: both stages on fix round 1's rules, before the qa fix. Stage a 14:11:10–14:14:41 (load 2.62 / 4.59 / 4.86 at the start), exit=0, real 210.71 s, `uptime` after 11.45 / 7.71 / 6.09, with the same totals, points and `source-sink` counts. Stage b 14:15:11–16:25:26: every step (1), (3), (4) line as above with `210.71 11.45/7.71/6.09`; `make check` exit=0, real 7,814.94 s, `Ran 840 tests in 4662.017s`, `OK (skipped=116)`, passed=352 failed=0; immutability diff=0, status=0 before and after.
- `scan-results/php-map/w15-pre-fix1/`: a first stage a, 13:25:03–13:29:47 (load 4.84 / 9.79 / 8.76 at the start), on the first run's 1,297 rules, before fix round 1. It ran to the end, exit=0, real 284.18 s, `uptime` after 18.79 / 14.36 / 10.96, with the same totals, points and `source-sink` counts (34 and 248). No stage b followed it.

Logs of record: `scan-results/php-map/w15/` (`w15-a.txt`, `php-regress.txt`, `php-load.txt`, `witness-15a.log`, `w15-short.txt`, `w15-check.log`, `w15-b-stdout.txt`), uncommitted.

## Reviews

- **code-review**: the independent label review (C102), a fresh `sf-code-review` that checked every new mapped entry's labels against `schema/roles.yaml` and the earlier maps' precedent, the exclusions, the judgement calls, the reads, the probes and the fixtures. The tdd lines were forwarded to it verbatim.
  - Round 1: FIX FIRST, 3 Major, 2 Minor, further minors, three nits and six label disagreements left to the user. Every item and its fix is in Fix round 1 above. The Majors: the D18.8 alternatives were not measured (now measured, none taken, Major 1); contrary precedent was omitted (python.yaml L10860; slice 8 call 10 and javascript.yaml L1675, Major 2); call 5's clearing was not read function by function (now read: Cacti 18 of 59 clearances reach a sink, FreshRSS 2 of 2, Major 3). The review's claim that `png2jpeg` and `png2gif` are on `sink − sanitizer` only through group 15's points was measured wrong (both keep their `imagecreatefromstring` deserialize point; Major 1), and the re-check accepted that.
  - Re-check after fix round 1: SHIP. It found the three Majors, the Minors and the nits fixed or honestly handled, and the six disagreements recorded in their calls (6, 8, 13, 14, 19, 21) for the user. It left one nit, which the main agent fixed; no map, rule or generated file changed: the mutants' line in Checks run here (fix round 1) now says each mutant fails on its `ok` line, with the other lines its tdd line lists.

    No further review round ran after this fix; the qa pass checks it.
- **qa** (`sf-verification`, the qa brief: acceptance items recounted, the witness against its logs, the `files-15` scripts and three probes re-run, the reads, the cited precedent lines, the tdd outputs and two hand fixtures re-run, internal consistency, labels, the post-re-check fix, Deviations 4 and 5).
  - Pass 1: NOT VERIFIED, five gaps and one optional minor; everything else held (counts, no change outside group 15, the witness, every re-run script byte-identical, the probes, the reads, the precedent lines, the fixtures 85/85 and 34/34, the mutants). The main agent fixed each (the state before: `scan-results/php-map/fix15/qa1/map-pre.yaml`, `rules-pre/`, `slice-15-pre.md`):
    1. The `mb_ereg_match` and `mbereg_match` notes said "Unanchored it matches inside the subject", which `mb-probe.out` (2) contradicts (`'[0-9]+'` matched `'12abc'`, not `'abc12'`). Both now say the match is anchored at the start but not the end. The notes are generated into `rules/php/poi-sanitizer.yaml`, so `make generate` ran again (real 688.61 s, `exit=0`, load 2.27 / 2.41 / 2.66 before and 3.02 / 3.13 / 2.98 after; `fix15/qa1/generate.log`). Only `poi-sanitizer.yaml` changed, in those two notes (17 `diff` lines against `qa1/rules-pre/`; every other role file 0); neither the generated fixtures nor `coverage/php-coverage.json` hold notes. `build/generate.py --check maps/php.yaml`: `1305 rules in 8 role files; 8 fixture files`, `generated output matches maps/` (`qa1/drift-php.txt`). The witness was then re-run on these bytes (Witness of record); the run before is `w15-pre-qa1/`.
    2. Call 2 said Cacti has 30 propagator points of group 15; it has 28 (`strval` 18, `stripslashes` 6, `sscanf` 4). Now 28.
    3. The `- read:` line and Findings 4 cited 7834 for the `putenv` restore; it is on 7835. Now 7835.
    4. `files-15/coerce-classes15.tsv` cited `file_put_contents`' data at 222 for `cli/audit_database.php:190`; it is at 223. Now 223; `coerce-classes15.py` re-ran byte-identical to its `.out`.
    5. `sinks15.py` re-run on the witness's records lists the same points with some same-line labels in another order, which the record did not say. Checks run here (fix round 1) now says so.
    - Minor, taken: the record and 28 callback exclusion reasons said `globalThis.setTimeout` (javascript.yaml L1675) is excluded "only because node refuses a string callback"; that line also gives "an in-process timer, no control from outside". The record's three places and the 28 reasons now give both (exclusion reasons are not generated into any file).
  - Pass 2 (the same agent, re-checking): NOT VERIFIED on one gap. All five fixes, the minor, the new witness against `w15/` line by line, the Measurements numbers and this entry held; the map differs from `qa1/map-pre.yaml` in exactly the 2 notes and 28 reasons. The gap: `files-15/args15.out` line 79 kept the old `mb_ereg_match` note text, since `args15.py` prints each note, cut short when it is long (`mbereg_match`'s line 84 is cut before the changed words). The main agent re-ran `args15.py` on the current map: `args15.out` differs from the kept one (`fix15/qa1/args15-pre.out`) on that line only, and `args15.err` is unchanged (`checked 108 args lists, 0 missing`).
  - Pass 3 (the same agent): VERIFIED, no gaps. `args15.py` re-ran byte-identical to `args15.out` and `args15.err`; the Pass 2 entry is accurate; nothing else changed since pass 2 (the map's 2 notes and 28 reasons, the four changed role files', coverage's and the eight hand fixtures' hashes, and every other `files-15` output older than the witness logs). Its one wording note, that `args15.py` cuts long notes short, is now in the Pass 2 entry.
