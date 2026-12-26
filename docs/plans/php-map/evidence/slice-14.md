# Slice 14: classified — group 14, parsing, serialization and XML

Status: implemented and witnessed (Witness of record, below); qa VERIFIED. sf-implement classified group 14 on 2026-11-23, on branch `php-map` from start commit
`13272ba` (C147, the user's confirmation of slice 13's judgement calls 1-17).

## What was built

- **`maps/php.yaml`**: every one of group 14's 958 ids (`class-groups.tsv`, C97 (6)) is decided:
  **98 mapped, 860 excluded, 0 unreviewed**. Ids outside group 14 are unchanged.
  - `files-14/check14.py`, run against `git show 13272ba:maps/php.yaml`, prints each bound:
    958 ids, 0 unreviewed; the map's 105 exclusion globs each cover the ids of one group only
    (59 group 8, 19 group 10, 7 group 11, 8 group 12, 12 group 14); no id outside group 14
    changed its disposition, labels or reason; no group-14 entry has the seed marker
    (`check14.out`).
  - The seed entry `standard.unserialize` (`seed, provisional (C104)`) is re-decided: probed,
    its marker removed, its label and `args` kept (judgement call 1).
  - Exclusions: 67 lines, 55 exact ids and 12 globs. The globs are the twelve packages wholly in
    group 14 (`SimpleXML.*`, `dom.*`, `json.*`, `libxml.*`, `pcre.*`, `tidy.*`, `tokenizer.*`,
    `xml.*`, `xmlreader.*`, `xmlrpc.*`, `xmlwriter.*`, `xsl.*`), each after the package's mapped
    entries and its exact exclusions with their own reasons. `standard`'s 19 ids and
    `mbstring`'s 1 are decided by name.
  - The header comment now says slice 14 decided group 14 and group 15 stays unreviewed, and
    that the exclusion globs cover group 8, 10, 11, 12, 13 or 14.
- **Generated** by `make generate`: `rules/php/poi-{sink,source,propagator,sanitizer,config,
  entrypoint}.yaml`, `tests/php/generated/` (the same six roles), `coverage/php-coverage.json`.
- **Hand fixtures**: `tests/php/poi-sink.php`, `poi-source.php`, `poi-propagator.php`,
  `poi-sanitizer.php`, `poi-config.php` and `poi-entrypoint.php` (extended, each section headed
  `// php-map slice 14:`), the shapes a PHP program writes group 14's names in (tdd lines below).
- **`docs/plans/php-map/evidence/files-14/`** (new; Deviations 2): the probes, counts and checks
  the map's notes and this file cite. Each probe runs with `$PHP_BIN -n`, exit 0, its output
  kept beside it with no machine path in it. No probe reaches the internet or starts a server:
  the XML external references point at `file://` paths in a temporary directory the probe makes
  and removes, or at the closed port `127.0.0.1:9`.
  - `serial-probe.php` / `.out`, sections (1)-(15): `unserialize` with no options, with
    `allowed_classes` false and a list, `max_depth`, a built-in class, `__PHP_Incomplete_Class`,
    the autoloader; `serialize`; `json_decode`, `json_encode` and its flags, `json_validate`;
    `JsonIncrementalParser` on 8.5.12.
  - `xml-probe.php` / `.out`, sections (1)-(12): each loader (DOM, `Dom\`, SimpleXML, XMLReader)
    on each document (file entity, `http://` entity, external DTD) with no option, LIBXML_NOENT
    and LIBXML_DTDLOAD; `xinclude`; the schema validators; the entity loader and its deprecated
    switch; `libxml_set_streams_context`; internal errors; the HTML loaders; the path loaders
    through the stream layer; an amplified internal entity; XMLReader's parser properties; the
    xml extension's external entity handler.
  - `xpath-xslt-probe.php` / `.out`, sections (1)-(12): XPath injection and `DOMXPath::quote`;
    `registerPhpFunctions` with no argument and with a list, `registerPhpFunctionNS`,
    `Dom\XPath`; XSLT's compile and transform, `registerPHPFunctions`, the default security
    preferences' reads, `exsl:document`'s write, `transformToUri`, `setParameter`, the 8.4
    properties (section (12) rewritten in fix round 1, with a control and a `document()` case).
  - `schema-probe.php` / `.out`, sections (1)-(5): `relaxNGValidateSource`'s include,
    `validate()`'s external DTD, XMLReader's schema setters, `setProfiling`'s report,
    `outerHTML`'s parse.
  - `parse-probe.php` / `.out`, sections (1)-(9): `parse_str`, `mb_parse_str`, the INI parsers'
    scanner modes and expansions, `str_getcsv`, `iptcparse`, `pack` and `unpack`, the decoders
    and encoders, the tokenizer. Run under `env -i` with one variable set, so (3)'s `${VAR}` is
    the probe's own.
  - `pcre-probe.php` / `.out`, sections (1)-(8): `preg_match` anchored and not,
    `preg_match_all`, `preg_grep`, the removed `/e`, `preg_replace`, the callbacks, `preg_quote`,
    a pattern taken from input.
  - `writers-probe.php` / `.out`, sections (1)-(9): XMLWriter's URI and memory targets and its
    escaping, the DOM and `Dom\` serializers, SimpleXML's `asXML`, the DOM builders,
    `innerHTML` and `insertAdjacentHTML`, tidy; (9), added in fix round 1, the repairs' config
    path.
  - `exists14.php` / `.out` with `exists14-functions.txt` (152) and `exists14-classes.txt` (75):
    which group-14 functions and classes the pinned 8.5.12 defines (judgement call 18).
  - `counts14.sh` / `.out`: the oracle's site lines per group-14 name on both corpora.
  - `check14.py`, `cites14.py`, `tally14.py`, `args14.py`, `unprobed14.py`, `recall14.py`,
    `ss-group14.py`, `sinks14.py`, `sanitizer14.py`, each with its `.out` (`args14.err` holds its
    count line): the map's bounds, its cited lines, the counts below, each `args` list beside the
    stub's parameter names, the notes that cite no probe, group 14's rows of the recall tables,
    the `source-sink` functions holding a group-14 point, and what group 14's sink and sanitizer
    points change in `tools/compose.py`'s queries.
  - Fix round 1: `loaders14.py` / `.out` (judgement call 20); `preg-cleared14.py` with
    `preg-cleared14.out` and `preg-java14.out`, and `preg-classes14.tsv` (the hand
    classification) with `preg-classes14.py` / `.out` (judgement call 7).
  - `stub-params.php` (slice 13's; Deviations 3) and its output `stub-params.tsv`.
  - `new-functions.tsv`: the functions read here (Reads).
- **`docs/plans/php-map/evidence/witness-14.sh`** (Deviations 1).
- This file.

### Counts by package

| package | ids | mapped | excluded | mapped labels |
|---|---:|---:|---:|---|
| dom | 588 | 41 | 547 | sink/file-read 16, sink/deserialize 13, propagator/format 9, sink/file-write 7, source/file-read 6, sink/reflection 2 |
| xmlwriter | 88 | 5 | 83 | sink/file-write 3, propagator/format 2 |
| tidy | 69 | 10 | 59 | sink/deserialize 5, sink/file-read 5, source/file-read 5, propagator/format 3 |
| xmlreader | 43 | 8 | 35 | sink/deserialize 5, sink/file-read 5, source/file-read 2 |
| SimpleXML | 41 | 6 | 35 | sink/deserialize 4, sink/file-read 3, source/file-read 3, propagator/format 2, sink/file-write 2 |
| xml | 23 | 2 | 21 | sink/deserialize 2 |
| standard | 19 | 7 | 12 | propagator/copy 3, sink/deserialize 2, propagator/format 1, sink/file-read 1, source/file-read 1 |
| xsl | 18 | 7 | 11 | sink/file-read 4, sink/template-render 3, sink/file-write 2, config/permission 1, sink/code-eval 1, sink/reflection 1 |
| json | 15 | 5 | 10 | sink/deserialize 3, propagator/format 1, sanitizer/allowlist 1, sink/file-read 1, source/file-read 1 |
| libxml | 15 | 0 | 15 | |
| xmlrpc | 14 | 6 | 8 | entrypoint/rpc 2, propagator/format 2, sink/deserialize 2 |
| tokenizer | 13 | 0 | 13 | |
| pcre | 11 | 1 | 10 | sanitizer/allowlist 1 |
| mbstring | 1 | 0 | 1 | |
| **total** | **958** | **98** | **860** | |

The 98 entries carry 138 labels (after fix round 1; the first run's 125). 26 entries carry more
than one: 14 carry three and 12 carry two. The first run said "26 entries carry two, none more",
but its `transformToUri` already carried three, so its count was 25 with two and 1 with three:

- sink 92: deserialize 36, file-read 35, file-write 14, reflection 3, template-render 3, code-eval 1;
- propagator 23: format 20, copy 3;
- source/file-read 18 (5 in the first run; judgement call 20); sanitizer/allowlist 2; entrypoint/rpc 2;
  config/permission 1.

(`files-14/tally14.py` over the entries whose id `class-groups.tsv` puts in group 14; its last
lines list the entries with more than one label, under the heading "two labels", and the
exclusion lines.) Fix round 1's `make generate` wrote 1,170 rules (the first run's 1,157; 1,033 at
`13272ba`; `grep -c '^- id:'` over `rules/php/*.yaml`): 137 more than `13272ba`, the 138 labels
less the seed `unserialize` rule, which was there before.

By role file: sink 465 → 556, propagator 26 → 49, source 227 → 245 (232 in the first run), sanitizer 30 → 32,
entrypoint 15 → 17, config 42 → 43; crypto and guard unchanged.

### Labels by family, with the precedent each follows

- **Native serialization** (judgement calls 1, 2 and 15). `unserialize` is sink/deserialize at
  the bytes (the seed's label, probed); `unpack` sink/deserialize at the data
  (`encoding/binary.Read`, go.yaml L318; `struct.unpack`, python.yaml L2038); `serialize`
  propagator/format (`pickle.dumps`, python.yaml L1616). Excluded: `pack` (python.yaml L18544),
  `__PHP_Incomplete_Class` and its property (what a refused class becomes, `serial-probe.out`
  (3), (8)).
- **JSON** (judgement calls 3 and 4). `json_decode` and `JsonIncrementalParser::parse` are
  sink/deserialize, `parseFile` also sink/file-read and, since fix round 1, source/file-read
  (judgement call 20) (`encoding/json.Unmarshal`, go.yaml L340;
  `json.loads`, python.yaml L1134; `globalThis.JSON.parse`, javascript.yaml L518);
  `json_encode` propagator/format (`encoding/json.Marshal`, go.yaml L338; `json.dumps`,
  python.yaml L1132); `json_validate` sanitizer/allowlist (`encoding/json.Valid`, go.yaml L341).
  Excluded: `jsonSerialize` (the program's own hook), `JsonIncrementalParser::get`, the errors
  and constants.
- **XML and HTML loaders** (judgement calls 5, 12, 19 and 20). Every loader is sink/deserialize at
  its text or path, with sink/file-read where it takes a path, and since fix round 1
  source/file-read on its result where it reads a path (call 20): `DOMDocument::loadXML`,
  `loadHTML`, `load`, `loadHTMLFile`, `DOMDocumentFragment::appendXML`, the `Dom\` documents'
  `createFromString` and `createFromFile`, `Dom\DocumentFragment::appendXml`,
  `Dom\Element::insertAdjacentHTML`, `innerHTML` and `outerHTML`, `simplexml_load_string`,
  `simplexml_load_file`, `new SimpleXMLElement`/`SimpleXMLIterator`, XMLReader's `open`,
  `fromUri`, `XML`, `fromString` and `fromStream`, `xml_parse` and `xml_parse_into_struct`
  (`xml.etree.ElementTree.fromstring`, python.yaml L2520;
  `javax.xml.parsers.DocumentBuilder.parse`, java.yaml L1631). `xinclude` and the validators
  (`schemaValidate*`, `relaxNGValidate*`, `validate`, XMLReader's three schema setters) are
  sink/file-read (`xml.etree.ElementInclude.include`, python.yaml L2507;
  `org.w3c.dom.Document.normalizeDocument`, java.yaml L1844); `xinclude` also source/file-read,
  the included content entering the document. Excluded: the parser switches
  (`substituteEntities`, `resolveExternals`, `validateOnParse`, `XMLReader::setParserProperty`),
  `xml_parser_create*`, `xml_set_external_entity_ref_handler`, the node API.
- **libxml settings** (judgement call 6). All 15 excluded: `libxml_disable_entity_loader` and
  `libxml_set_external_entity_loader` with their own reasons (python.yaml L23814; java.yaml
  L4336), `libxml_set_streams_context` with its own, the error functions under `libxml.*`.
- **Writers** (judgement calls 12 and 17). The file writers are sink/file-write at the path:
  `DOMDocument::save`, `saveHTMLFile`, `DOMNode::C14NFile`, the `Dom\` `saveXmlFile` and
  `saveHtmlFile`, `SimpleXMLElement::asXML`/`saveXML` (with propagator/format), XMLWriter's
  `openUri`, `xmlwriter_open_uri` and `toUri` (`os.WriteFile`, go.yaml L967; the opener steers the
  write). The string serializers are propagator/format: `saveXML`, `saveHTML`, `C14N`, the
  `Dom\` `saveXml`/`saveHtml`, XMLWriter's `outputMemory` (`encoding/xml.Marshal`, go.yaml
  L354). Excluded: the builders, `writeRaw` (call 17), `flush`, `toStream`.
- **XPath and XSLT** (judgement calls 9, 10 and 11). `DOMXPath::registerPhpFunctions`,
  `Dom\XPath::registerPhpFunctions` and `XSLTProcessor::registerPHPFunctions` are
  sink/reflection (`operator.methodcaller`, python.yaml L1452); `importStylesheet`
  sink/code-eval and sink/file-read (`TransformerFactory.newTransformer`, java.yaml L1647);
  `transformToXml`, `transformToDoc` and `transformToUri` sink/template-render and
  sink/file-read, `transformToUri` also sink/file-write (`Transformer.transform`, java.yaml
  L1644); `setProfiling` sink/file-write; `setSecurityPrefs` config/permission
  (`ObjectInputStream.setObjectInputFilter`, java.yaml L286). Excluded: `query`, `evaluate`,
  `quote`, the `NS` registrations, `setParameter`, `doXInclude` (a switch for `document()`'s
  XInclude, call 6), `registerNodeClass`.
- **tidy** (judgement calls 16, 20 and 21). The parsers are sink/deserialize, the file forms also
  sink/file-read at the path and the config path and, since fix round 1, source/file-read;
  `tidy_repair_file`/`repairFile` sink/file-read and source/file-read; the string repairs and
  `tidy_get_output` propagator/format. Excluded: the node
  API, the configuration getters, `ob_tidyhandler` (not on 8.5.12).
- **Encoders and decoders** (judgement call 14). `base64_decode`, `hex2bin` and
  `convert_uudecode` are propagator/copy (`base64.b64decode`, python.yaml L222; slice 13's
  `sodium_hex2bin`); the encoders and `quoted_printable_decode` are excluded.
- **Small-grammar parsers** (judgement calls 13 and 15). `parse_ini_file` is sink/file-read and
  source/file-read (`configparser.RawConfigParser.read`, python.yaml L388). Excluded:
  `parse_str`, `mb_parse_str`, `parse_ini_string`, `str_getcsv`, `iptcparse`.
- **pcre** (judgement calls 7 and 8). `preg_match` is sanitizer/allowlist at the subject
  (`regexp.MatchString`, go.yaml L1034; `re.search`, python.yaml L1798;
  `Matcher.matches`, java.yaml L1178; `RegExp.test`, javascript.yaml L597). Excluded:
  `preg_match_all`, `preg_grep`, `preg_replace*`, `preg_split`, `preg_quote`, the error
  functions.
- **xmlrpc** (judgement call 18). `xmlrpc_decode` and `xmlrpc_decode_request` sink/deserialize;
  `xmlrpc_encode` and `xmlrpc_encode_request` propagator/format; `xmlrpc_server_register_method`
  and `xmlrpc_server_call_method` entrypoint/rpc (slice 11's soap). The rest excluded.
- **tokenizer**: all 13 excluded: it splits PHP source into tokens and runs none of it
  (`parse-probe.out` (9); `go/scanner.*`, go.yaml L1367).

## Measurements

### `make regress-php` (witness stage a: exit 0; real 707.37 s; load 14.05 / 18.96 / 27.58 before, `uptime` right after 26.20 / 27.10 / 27.67. Engineering's fix round 1 run: real 975.14 s; load 30.13 / 34.67 / 41.23 before, `uptime` right after 31.97 / 34.19 / 37.00. The first run: real 1067.68 s; load 53.62 / 44.62 / 49.46 before, 45.25 / 68.80 / 60.58 after)

The measured lines below are the witness of record's stage a, `scan-results/php-map/w14/`, 2026-11-23 20:27:04-20:38:51 CET, on the 1,170 rules fix round 1's `make generate` wrote. Its totals, points, over-matches and `source-sink` counts equal engineering's fix round 1 run (a `diff` of the `TOTAL`, `over-match` and `source-sink` lines of the two `php-regress.txt`: empty). Engineering's times are beside the witness's where they differ. A first stage a, started on the first run's rules, was stopped by the main agent when the label review asked for a fix round; its partial logs are in `scan-results/php-map/w14-stopped-pre-fix1/`.

Fix round 1's run: `scan-results/php-map/fix14/r1/` (`php-regress.txt`, `regress-load-before.txt`,
`regress-load-after.txt`, `regress-date.txt`), 2026-11-23 20:02:31-20:18:46 CET by `date`, on the
1,170 rules fix round 1's `make generate` wrote. Its totals, points, over-matches, floors and
`source-sink` counts equal the first run's (a `diff` of the `TOTAL`, `source-sink`, floor,
findings and `by-origin` lines of the two `php-regress.txt`: empty); only the times differ, and
the first run's are beside them. The first run: `scan-results/php-map/fix14/`, 2026-11-23
18:40:59-18:58:47 CET, on the 1,157 rules its `make generate` wrote.

- **FreshRSS**: oracle 39.8 s, scan 200.9 s (engineering's fix round 1 run: 84.5 s, 305.0 s; its first run: 93.5 s, 357.7 s) (`5110 findings, 9 errors`); engine errors 9, as in
  slices 7-13.
  - map 3929/4189, +overlay 3955/4189 (5058 and 5176 points).
  - Group 14 added 257 oracle sites (3932 → 4189), and the map found all 257, map alone and
    with the overlay, with no over-match (`files-14/recall14.out`): `json_encode` 127,
    `preg_match` 88, `json_decode` 21, `loadHTML` 8, `saveHTML` 6, `base64_decode` 3, `hex2bin`
    2, `simplexml_load_string` and `loadXML` 1 each. FreshRSS's 3 `unserialize` sites are in
    `tests/`, which the recall sets apart as test-file sites.
  - Over-matches: map 1, +overlay 92, as slice 13.
  - Floor `0/0` and `0/0`. `source-sink` map 34, +overlay 34 (33 in slice 13).
- **Cacti**: oracle 157.6 s, scan 290.2 s (engineering's fix round 1 run: 152.2 s, 412.8 s; its first run: 155.8 s, 430.3 s) (`9589 findings, 0 errors`); engine errors 0.
  - map 9323/9334, +overlay 9333/9334 (10481 and 10500 points).
  - Group 14 holds 744 oracle sites, 739 of them new (8595 → 9334): `unserialize`'s 5 were
    counted under the seed entry before. The map found 741 alone and 744 with the overlay, with
    no over-match (`recall14.out`): `preg_match` 386, `json_encode` 187, `json_decode` 71,
    `base64_decode` 38, `serialize` 15, `parse_ini_file` 9 (sink and source), `unpack` 7,
    `simplexml_load_string` 5, `unserialize` 5, `loadXML` 3, `loadHTML` 2,
    `xml_parse_into_struct` 2, `save` 1, `json_validate` 1, and `DOMDocument::saveXML` 3, the
    3 map-alone misses: `lib/rrd.php:5139`, `5184` and `5230`, each on the `$dom` that
    `rrdtool_dump_document` returns (`lib/rrd.php:5109`), a project function's result, which
    no generator form reaches (Limits 2); the overlay finds them.
  - Over-matches: map 3, +overlay 11, as slice 13.
  - Floor `0/0` and `0/0`. `source-sink` map 247, +overlay 247 (243 in slice 13).

(The per-api misses are the `misses / over-matches` blocks of
`scan-results/php-map/regress/<corpus>/php.recall-{map,overlay}.txt`.)

- recall: freshrss map 3929/4189 93.8%
- recall: freshrss +overlay 3955/4189 94.4%
- recall: cacti map 9323/9334 99.9%
- recall: cacti +overlay 9333/9334 100.0%
- time: oracle freshrss 39.8 s, oracle cacti 157.6 s, scan freshrss 200.9 s, scan cacti 290.2 s, regress 707.37 s, load 26.20/27.10/27.67

No value is over half its limit (`ORACLE_SECONDS` 1,800; `SCAN_SECONDS` 1,800; Cacti's
`SCAN_SECONDS_cacti` 3,600; `make -pn regress-php`), so no time watch is opened. Both +overlay
lines are above 90.0%, so no recall watch is opened (C103). The largest value, FreshRSS's scan,
is 11.2% of `SCAN_SECONDS` in the witness's stage a (200.9 s; 16.9%, 305.0 s, in fix round 1's run; 19.9%, 357.7 s, in the first run). Every
time is longer than slice 13's witness. The first run's scans went 113.1 → 357.7 s and
80.4 → 430.3 s with 124 more rules, at a load of 53.62 before and 45.25 / 68.80 / 60.58 after,
against 26.90 and 20.06 / 29.79 / 22.33 there. Fix round 1's, with 137 more rules, went to
305.0 s and 412.8 s, at 30.13 and 31.97 / 34.19 / 37.00. The rules and the load are not
separated.
The machine was shared throughout: `make generate`'s load went from 21.77 to 146.77 during its
run (below).

### Group 14's names on the corpora, before classifying

`files-14/counts14.out` (the oracle's site lines per group-14 name, mapped or not) was counted
on slice 13's regress oracle before the entries were written, and is kept as rerun on this
regress's oracle; the oracle does not read the map. The
corpus lines that gain a point are the mapped names' rows above. Names with sites and no point,
each excluded: FreshRSS's `preg_match_all` 69, `preg_replace` 37, `preg_split` 14, the DOM node
API (`DOMXPath` 9, `query` 11, `evaluate` 7, `getAttribute` 10 and the rest), `base64_encode` 7,
`bin2hex` 5, `preg_replace_callback` 5, `preg_grep` 2, `parse_str` 2, `json_last_error` 2,
`preg_quote` 1; Cacti's `preg_replace` 97, `base64_encode` 49, `preg_split` 30, `preg_match_all`
12, `bin2hex` 12, `preg_quote` 9, `xml_parser_set_option` 5, `pack` 4, `parse_str` 3,
`preg_replace_callback` 2 and `_array` 1, `str_getcsv` 2, `xml_parser_create` 2, the DOM node
API and the libxml error functions. The oracle lists every surface name's typed uses, so excluded
names stay out of the recall's denominator.

### What group 14's points change in the queries

- `files-14/sinks14.out` (judgement calls 2 and 3): group 14's sink points are 31 in 25
  FreshRSS functions (21 of them `json_decode`'s) and 105 in 91 Cacti functions (71). Without
  them, +overlay: `source-sink` 34 → 33 and 247 → 243; `sink-sanitizer` 326 → 314 and
  1,045 → 1,014. Without `json_decode`'s alone: `source-sink` 33 and 244, `sink-sanitizer` 321
  and 1,030. Map alone the same for `source-sink`; `sink-sanitizer` 258 → 245 and
  1,041 → 1,010.
- `files-14/sanitizer14.out` (judgement calls 4 and 7): `preg_match` has 90 FreshRSS points in
  58 functions and 394 Cacti points in 216; `json_validate` 0 and 1. `sink-sanitizer`, +overlay:
  FreshRSS 326 as classified, 336 without `preg_match`'s points, 336 without both; Cacti 1,045,
  1,115 and 1,116. Map alone: 258, 268, 268 and 1,041, 1,112, 1,113. The functions `preg_match`
  alone clears are listed there (10 and 70, +overlay).
- `files-14/ss-group14.out`: 22 +overlay `source-sink` functions hold a group-14 point (3
  FreshRSS, 19 Cacti); 5 of them are on the list only through it (Reads).

## Reads

Every +overlay `source-sink` function that no earlier `slice-*.md` read (C105): **5**, 1
FreshRSS and 4 Cacti, each on the list only through a group-14 sink point
(`files-14/sinks14.out`, "only through them"). The set was computed as the witness's reads check
keys it: `"\(.file):\(.function_line)"` and `.function` from
`scan-results/php-map/regress/<corpus>/source-sink-overlay.jsonl`, less the keys of every
earlier slice's `- read:` lines (a scratch script; it wrote `files-14/new-functions.tsv`, 5
lines). The other 17 functions holding a group-14 point (`files-14/ss-group14.out`) were read
in earlier slices and were on the list before group 14 for their other sinks; they were re-read
at the new lines only.

- read: freshrss app/Controllers/subscriptionController.php:96 feedAction — the feed settings form's POST handler; the new sink is `json_decode($request_fields, true)` (209), whose only use is to add a `Content-Type: application/json` header when the feed's `curl_fields` setting the user posts (`Minz_Request::paramString('curl_fields')`, 180, a project wrapper with no source point) parses as JSON; the decoded value is dropped. The sources the pair names are `$_FILES['newFavicon']['tmp_name']` and `['size']` (331, 333), the favicon upload, which never reaches the decode. No flow from an input to the decode but the user's own feed setting.
- read: cacti lib/cache.php:277 read — the shared-memory cache backend: `shmop_read` of the segment (292, source/ipc) and `unpack('N', substr($blob, 0, 4))` (299), the 4-byte payload length of Cacti's own 68-byte header (`write`, 242); the payload is cut to that length and returned only when the lengths agree (300-302). The segment's key is `ftok` of a 0600 token file (224-232); its bytes are Cacti's own writes, and the payload goes to `decode` (472, 478), which unserializes with `allowed_classes => false` (577, Findings 1). No flow from an outside input.
- read: cacti lib/utility.php:2317 utility_php_extensions — runs the configured PHP binary (`path_php_binary`, through `cacti_escapeshellcmd`) on Cacti's own `cli_check.php extensions` with `shell_exec` (2320, source/ipc) and `json_decode`s its output (2325) into the extension table the install and support pages show. The JSON is the child's own output; the command is the admin's `path_php_binary` setting. The `shell_exec` is a source and a process-exec sink on one line, one call (`tools/compose.py` L79-L80, L91), so the function joined the list only through the decode. No flow from an outside input.
- read: cacti lib/utility.php:2378 utility_php_recommends — as `utility_php_extensions`, for `cli_check.php recommends` (2381, decoded at 2383). No new flow.
- read: cacti lib/utility.php:2509 utility_php_optionals — as `utility_php_extensions`, for `cli_check.php optionals` (2512, decoded at 2516). No new flow.

## Findings

The brief's four lists, and the XPath sites judgement call 11 names, each read in the code. "Site" is an oracle site line (`counts14.out`);
the scope is each corpus's regress scope (`corpus.yaml`).

1. **`unserialize`.** All 5 of Cacti's sites pass `['allowed_classes' => false]`, so no
   object of a class is built and no hook runs (`serial-probe.out` (3), (15)).
   - Request bytes: `sanitize_unserialize_selected_items` and
     `sanitize_unserialize_selected_graphs` (`lib/functions.php:6051`, `6091`) and
     `reports_unserialize_selected_items` (`lib/reports.php:49`) take a posted string and
     require `^a:[0-9]+:{` and no `O:` token with `preg_match` first.
   - Stored bytes: `cacti_unserialize` on a database row's `info` (`data_debug.php:533`, `626`,
     from the query at 502; `lib/dsdebug.php:139`, `178`, `357`, not followed to their query),
     on `rewrite_snmp_enum_value`'s `$map` (`lib/data_query.php:1997`, a data query's
     definition, not followed further), and the cache's `decode`
     (`lib/cache.php:577`) on its own files (mode 0600 in a 0770 directory, 103-126) or
     shared-memory segment, decrypted first when the cache is encrypted.
   - FreshRSS's 3 sites are in `tests/cli/`: each unserializes the output of its own test
     script run with `shell_exec`, one limited to the test's class.
2. **XML loads with LIBXML_NOENT, LIBXML_DTDLOAD or an entity loader: none.** A grep of both
   scopes for `LIBXML_NOENT`, `LIBXML_DTDLOAD`, `LIBXML_DTDATTR`, `LIBXML_XINCLUDE`,
   `substituteEntities`, `resolveExternals`, `validateOnParse`,
   `libxml_set_external_entity_loader`, `libxml_disable_entity_loader`, `xinclude(`,
   `schemaValidate`, `relaxNG`, `XMLReader` and `XSLTProcessor` printed nothing. Every load
   passes no flag or `LIBXML_NONET` (with `NOERROR`/`NOWARNING`, or FreshRSS's
   `NOBLANKS | NOCDATA` at `importExportController.php:351`), which loads no external entity or
   DTD (`xml-probe.out` (1)). Cacti's `simplexml_load_string` on an imported package or template
   (`lib/import.php:448`, the package file `package_import.php:1076` passes; `651`;
   `install/functions.php:994`) is the one whose text can come from outside; with no flag it
   substitutes no external entity. Cacti's `xml_parse_into_struct`
   (`lib/xml.php:44`, `139`) sets no external entity handler, so the xml extension loads
   nothing (`xml-probe.out` (12)).
3. **`registerPhpFunctions`: none.** No `registerPhpFunctions`, `registerPHPFunctions` or
   `XSLTProcessor` in either scope (the grep above).
4. **`preg_*` calls with a pattern built from input.** A grep for a `preg_*` call whose first
   argument is a variable, a call or a concatenation printed 76 lines (both scopes; `preg_quote`
   lines left out). Most patterns are constants or the program's own definitions; the ones an
   outside value reaches:
   - FreshRSS's search: `intitle:/…/`, `intext:`, `inurl:`, `author:` and `#tag` regexes
     (`app/Models/Entry.php:738`-`880`) and the SQLite `REGEXP` function
     (`app/Models/EntryDAOSQLite.php:58`, `65`) run the user's own pattern over their own
     entries. The parser keeps the pattern's delimiters and allows only the `i` and `m`
     modifiers (`app/Models/Search.php:1073`), so no modifier beyond those is chosen; a
     catastrophic pattern stops at `pcre.backtrack_limit` and returns false
     (`pcre-probe.out` (8)).
   - Cacti's log viewer: `rfilter` reaches `preg_match('/' . $filter . '/i', $line)`
     (`lib/functions.php:2154`, `2161`) after the request filter `FILTER_VALIDATE_IS_REGEX`
     (`lib/clog_webapi.php:729`) accepted it with `validate_is_regex(...) === true`
     (`lib/html_utility.php:901`-`903`): at most 50 bytes, no `;`, and compiling with `'`
     as the delimiter. The use's delimiter is `/`, so a `/` in the filter ends the pattern
     early: PHP warns about the rest and the match returns false (`pcre-probe.out` (8)), and
     nothing else is reached.
   - **`validate_is_regex` returns a message string, which is truthy, when it refuses**
     (`lib/html_utility.php:1716`-`1765`: over 50 bytes, a `;`, or a pattern that fails to
     compile). Callers in five files test it as a boolean:
     `lib/functions.php:2154`/`2161` (after the `=== true` intake above),
     `lib/clog_webapi.php:406` (the admin's `clog_exclude` setting, so an over-long or `;`
     pattern is used anyway), and `cli/add_graphs.php:174`, `212`, `cli/remove_graphs.php:100`
     and `cli/apply_automation_rules.php:134`, `149` (operator CLI arguments: the `!` tests never
     fire on a refusal, and `apply_automation_rules` puts a refused pattern in an SQL `RLIKE`,
     quoted with `db_qstr` (136, 151), the case the 50-byte limit's comment names). The other
     callers compare with `=== true`. Not followed further.
   - Cacti's data queries and automation rules: patterns from a data query's XML definition
     (`lib/data_query.php:1185`-`1684`, `2025`), an automation rule's search
     (`lib/api_automation.php:2442`), a device field rule (`lib/api_device.php:1569`), the
     database's own `GRANT` lines (`lib/database.php:2867`), and CLI options
     (`cli/add_site.php:322`-`373`). All are administrator or operator input.
5. **XPath expressions (judgement call 11), read for the same question.** Of FreshRSS's 18
   `DOMXPath::query` and `evaluate` site lines, 9 run a constant expression
   (`Entry.php:335`, `359`, `964`, `976`; `httpUtil.php:243`, `251`; `favicons.php:41`, `48`;
   `tests/app/Views/headerTest.php:42`). The other 9 run an expression from the feed's own
   settings: the HTML+XPath feed's item, content and category expressions
   (`Feed.php:1037`, `1162`, `1169`, `1183`, `1214`) and the CSS selectors and XPath filter the
   user sets for full-content fetching (`Entry.php:988`, `998`, `1041`, `1119`, CSS through
   `GT\CssXPath\Translator`). They run over the feed's fetched document, with no
   `registerPhpFunctions`, so an expression cannot call PHP (`xpath-xslt-probe.out` (2)).
   Cacti calls no XPath.
6. **Withheld pending disclosure.** A finding in Cacti `cacti_unserialize`
   (`lib/functions.php`); its note is kept privately until the project has it.

### Judgement calls

Each is kept as classified until the user confirms it (C97's per-slice confirmation, as slices
8-13). Slices 8-13's calls stand, and slice 13 call 13 (sodium's decoders copy, its encoders
excluded) is applied to `standard`'s (call 14). The cost names what a query loses or gains;
`tools/compose.py`'s default sources are http-request, cli-arg, env and ipc (L48); a source and a
sink with the same line and api are one call (`point()` L79-L80, L91); `q_sink_sanitizer`
(L98-L104) lists a function with a sink and no sanitizer point of any facet.

1. **`unserialize` re-decided: sink/deserialize at the bytes, as the seed had it.** The seed
   entry (`seed, provisional (C104)`, sink/deserialize, `args: [0]`) asserted what
   `files-14/serial-probe.out` now measures: with no options, an object of any class the bytes
   name is built, its `__wakeup` or `__unserialize` runs at once and its `__destruct` when it is
   freed, and a class not yet loaded goes to the autoloader ((1), (2), (15));
   `allowed_classes` limits the classes, never the shape of arrays and scalars ((3)-(5)). What
   changed: the marker is gone, the note cites the probe, and the label and `args` are the
   seed's. It agrees with the Phar `getMetadata` entries (slice 10 call 3), which cite it. A
   point cannot tell `['allowed_classes' => false]` from no options. Cost: a restricted
   `unserialize` is as much a sink point as an open one; all 5 of Cacti's sites are restricted
   (Findings 1), so each of its 5 points is one. Alternative: a D18.8 `match:` entry that
   leaves out the restricted form; not taken, as that form still decodes values of any shape the
   bytes choose ((5)), and D18.8 entries are a stated exception this map has not used.
2. **The decoders carry the sink half only, as this map's earlier decoders do.** Every
   deserialize entry slices 8-11 decided is sink-only: `session_decode`, `session_start`,
   `session_reset` (slice 8 call 24, kept by the user), the Phar and zip openers and
   `getMetadata` (slice 10), `imap_rfc822_parse_headers` (slice 11); `msg_receive` and
   `shm_get_var` add source/ipc for the transport, not source/deserialized. Group 14 follows:
   `unserialize`, `json_decode`, `unpack`, the XML loaders and readers, `xml_parse*`, tidy's
   parsers and `xmlrpc_decode*` carry no source/deserialized. This departs from the Go, Python, Java and JavaScript base maps:
   encoding/json.Unmarshal (go.yaml L340), json.loads (python.yaml L1134), globalThis.JSON.parse
   (javascript.yaml L518), struct.unpack (python.yaml L2038) and
   javax.xml.parsers.DocumentBuilder.parse (java.yaml L1631) carry both. So do the tree
   accessors' exclusions this map's globs cite (fix round 1): xml.etree.ElementTree.Element.find
   (python.yaml L23537) and org.w3c.dom.* (java.yaml L4825) are excluded on the ground that "the
   parse call carries source/deserialized", which here it does not; the glob reasons now say so.
   Supporting precedent (fix round 1, label question A): Express's `express.json` and
   `express.urlencoded` (javascript-ext-express.yaml L150, L152) are sink/deserialize only (D27),
   the decoded value reaching the program as `express.Request.body`, source/http-request
   (L95), not as a deserialized source. A decoder whose input is already a source needs no second
   source on its output, which is the case for most of group 14's decoders here. Since fix round 1
   the path loaders carry source/file-read for the content they read (judgement call 20), not
   source/deserialized. Cost: an `--all-sources`
   `source-sink` query never pairs a value decoded from text with a sink in PHP; the default query counts no
   `deserialized` source at all (`EXTERNAL`, `tools/compose.py` L48), so it is unchanged.
   Alternative: both halves on group 14's decoders (29 more rules, the count of this slice's
   first draft, which had them; Deviations 4); not taken, as it would leave PHP's own decoders
   split in two kinds by slice.
3. **`json_decode` is sink/deserialize** although it builds no class of the program and runs no
   hook (`serial-probe.out` (10)): the classification's parsers rule names JSON a general
   decoder, and every map labels it so (go.yaml L340, python.yaml L1134, javascript.yaml L518).
   Cost (`files-14/sinks14.out`, +overlay; map alone the same): `json_decode` is 21 of
   FreshRSS's 31 group-14 sink points and 71 of Cacti's 105. Without its points, `source-sink`
   loses 1 FreshRSS function and 3 Cacti ones (34 → 33, 247 → 244), and `sink-sanitizer` 5 and
   15 (326 → 321, 1045 → 1030). The 4 are read under Reads: none pairs the decoded text with
   input (FreshRSS's pairs a `$_FILES` upload with a JSON test of a setting; Cacti's 3 decode
   their own CLI child's output). Alternative: excluded as a decoder of plain data; cost: the
   request-body decode of a JSON API gets no point, and PHP would differ from Go, Python and
   JavaScript.
4. **`json_validate` is sanitizer/allowlist** (encoding/json.Valid, go.yaml L341), though it
   checks syntax only: true for a string holding `<script>` (`serial-probe.out` (12)). Cost: a
   function holding one leaves `sink-sanitizer` whatever its sink is: measured
   (`files-14/sanitizer14.out`), 1 Cacti function (1 site) leaves it through `json_validate`
   alone (+overlay 1115 → 1116 without both, against without `preg_match`'s points), FreshRSS
   none (0 sites).
   Alternative: excluded, as no other map has such a check (Python and JavaScript have none).
5. **The XML loaders are sink/deserialize, with sink/file-read only where they take a path; no
   point reads their options.** Loaded with no options, libxml 2.9.13 under PHP 8.5.12 loads no
   external entity and no external DTD; LIBXML_NOENT reads a `file://` entity in and fetches an
   `http://` one, LIBXML_DTDLOAD loads the external DTD (`xml-probe.out` (1)), and XMLReader's
   SUBST_ENTITIES and LOADDTD do the same ((11)). Java's DocumentBuilder.parse carries
   sink/file-read and sink/net-outbound on every parse (java.yaml L1631) because the JDK resolves
   them by default; Python's ElementTree loaders carry no file-read or net-outbound
   (xml.etree.ElementTree.fromstring, python.yaml L2520), expat fetching nothing. PHP sits with
   Python on the default. Cost: a `loadXML($x, LIBXML_NOENT)`
   (XXE) is the same point as a safe load; Findings lists every flag use in the corpora by hand.
   Alternative: file-read and net-outbound on every loader, as Java; cost: every default load
   would claim a fetch the probe shows it does not make.
6. **The XXE switches are excluded, as Java's C89; XSLT's security preferences are
   config/permission.** `libxml_disable_entity_loader` (deprecated, and with nothing to refuse
   by default, `xml-probe.out` (5)), `DOMDocument`'s `substituteEntities`, `resolveExternals` and
   `validateOnParse`, and `XMLReader::setParserProperty` are excluded: no config facet fits a
   parser switch (javax.xml.parsers.DocumentBuilderFactory*, java.yaml L4288;
   xml.sax.xmlreader.XMLReader.setFeature, python.yaml L23816). `libxml_set_external_entity_loader`
   is excluded as the resolvers are (python.yaml L23814; java.yaml L4336).
   `XSLTProcessor::setSecurityPrefs` is mapped config/permission: XSL_SECPREF_NONE lets the
   stylesheet write files, refused by default (`xpath-xslt-probe.out` (9)), the setting being a
   file permission the program grants, as java.io.ObjectInputStream.setObjectInputFilter
   (java.yaml L286) is a deserialization policy. `XSLTProcessor::doXInclude` (8.4, default false)
   is excluded with the parser switches. It makes libxslt apply XInclude to the documents the
   stylesheet's `document()` loads. The source document given to the transform is not XIncluded
   either way: in `xpath-xslt-probe.out` (12), a control prints the root's name in all runs,
   and `document()`'s `//f` is `D[]` with the switch off and `D[XINCLUDED]` with it on. The first
   run said it "did nothing". That probe had the `xi:include` only in the source document and no
   control, so it measured the wrong thing (fix round 1, Major 1). The reads the switch enables
   happen inside the transforms, whose sink/file-read already covers `document()` (call 10).
   Cost: `parse − hardening` cannot be asked, and a transform with `doXInclude` on is the same
   point as one with it off. Alternative:
   setSecurityPrefs excluded too, as a switch; cost: a stylesheet allowed to write gives no point.
7. **`preg_match` is sanitizer/allowlist, anchored or not** (regexp.MatchString, go.yaml L1034;
   re.search, python.yaml L1798; globalThis.RegExp.test, javascript.yaml L597). Unanchored it
   matches anywhere, and `$` matches before a final newline; only `^…$` with `D`, or `\A…\z`,
   checks the whole subject (`pcre-probe.out` (1)); a point cannot tell the pattern.
   `preg_match_all` (extraction) and `preg_grep` (a filter over a list) are excluded
   (re.findall, python.yaml L16340; java.util.regex.Matcher.find, java.yaml L3479).
   Contrary (fix round 1, Major 3): Java maps `Matcher.matches` (java.yaml L1178), which tests
   the whole region, and excludes the unanchored `Matcher.find` (L3479) because a sanitizer
   label "would mark every extraction loop and could hide unguarded sinks". That is exactly
   an unanchored `preg_match($p, $s)` and the capture form `preg_match($p, $s, $m)`, which
   Java's reasoning would leave out. The first run cited L3479 for `preg_match_all` only.
   Cost, measured both ways (`files-14/sanitizer14.out`, +overlay): `sink-sanitizer` lists
   FreshRSS 326 and Cacti 1,045 functions as classified, and 336 and 1,115 without
   `preg_match`'s points. So 10 and 70 functions leave it through `preg_match` alone (map
   alone: 258 → 268 and 1,041 → 1,112; 10 and 71).
   Each of the 80 was read (fix round 1): `files-14/preg-cleared14.py` lists them with their
   `preg_match` and sink lines (`preg-cleared14.out`), and `preg-classes14.tsv` holds the class
   and the reason for each. `preg-classes14.py` checks the two against each other and counts
   (`preg-classes14.out`):
   - **key-name**: tests a posted field's name or an action value. FreshRSS 0, Cacti 35. Of
     Cacti's 35, 26 test only `^chk_…` (the list's selected-row checkboxes). The first run took
     that count from a scratch script; `preg-classes14.py` now counts it. The sinks are
     `header()` redirects and `print`, which the regex does not reach.
   - **extraction**: extracts from or dispatches on data. FreshRSS 6, Cacti 21. Among Cacti's 21
     are command output, such as `get_installed_rrdtool_version`
     (`lib/functions.php:9219`): `preg_match('/^RRDtool ([0-9.]+) /', $shell, $matches)` reads
     the version out of `shell_exec` output, and the function leaves the list on that alone.
     Another is `graph_realtime.php`, whose `shell_exec` (226) is cleared by
     `preg_match('/^ERROR/', $graph_contents)` (244) and a test of `$output` (252).
   - **sink-input**: checks the value a listed sink of the function receives. FreshRSS 2: the
     favicon hash in `faviconDelete` and `p/f.php`, before `unlink` and `readfile`. Cacti 5: the
     three `unserialize` pre-checks, and `poller_realtime.php`'s and `poll_for_data`'s
     poller ids before `shell_exec` and `proc_open` (escaped there too).
   - **other-check**: checks a value that no listed sink receives, or checks a value after the
     sink. FreshRSS 2, Cacti 7.
   - **input-pattern**: the pattern comes from the CLI's arguments. Cacti 2.

   So 7 of the 80 functions leave `sink-sanitizer` for a check of what reaches the sink; the
   other 73 leave on a regex that says nothing about the sinks listed.
   Alternative 1: `preg_match` excluded. Cost: every function that validates with a regex stays
   on `sink-sanitizer`, which then lists those 10 and 70 more. Among them are the 7 real checks,
   for example Cacti's `sanitize_unserialize_selected_items`, whose `preg_match` is the check
   before its `unserialize` (Findings 1).
   Alternative 2, Java's `find` split (fix round 1, label question B): only a pattern anchored
   at both ends is a sanitizer. No form the generator writes reads the pattern, so the rules
   cannot tell `^…$` from an unanchored or capture form. A D18.8 `match:` entry could read a
   literal pattern, but not one held in a variable or a constant (FreshRSS 22 of 90
   `preg_match` points, Cacti 27 of 394, are non-literal, `preg-java14.out`). Measured with a
   text test of each point's literal (`preg-cleared14.py java`: anchored when it starts at `^`
   or `\A` and ends at `$`, `\z` or `\Z`; `$` without `D` is counted as anchored):
   - FreshRSS has 32 anchored, 36 unanchored and 22 non-literal points; `sink-sanitizer` goes
     326 → 328.
   - Cacti has 140, 227 and 27; it goes 1,045 → 1,073.
   - The functions put back are FreshRSS 2 (both extraction) and Cacti 28: key-name 4,
     extraction 17, sink-input 3, other-check 2, input-pattern 2 (`preg-classes14.out`).
   - Cacti's 3 sink-input functions are the `unserialize` pre-checks, whose `^a:[0-9]+:{` is a
     prefix test that this split would no longer count.
   The label stays as classified; the user decides.
8. **`preg_replace_callback` and `preg_replace_callback_array` are excluded**, though a
   function-name string as the callback is dispatch by name (`pcre-probe.out` (6)), which
   `call_user_func`'s entry labels sink/reflection. The callback is the program's own at every
   corpus site (FreshRSS 5, Cacti 3, `counts14.out`, each read): a closure, or a function name
   the program writes (Cacti `lib/functions.php:10460` `'text_regex_parser'`,
   `include/themes/midwinter/update_hash.php:57` `'file_hash'`). Cost: a callback name taken from
   input gives no point. Alternative: sink/reflection at the callback; cost: 8 points, none on a
   name from input.
9. **`registerPhpFunctions` and `registerPHPFunctions` are sink/reflection; the `NS` variants
   are excluded.** With no argument, the XPath expression or stylesheet can call ANY PHP function
   by name, `file_get_contents` included; with a list, only those (`xpath-xslt-probe.out` (3),
   (5), (7)) — dispatch by a name the document holds, as `call_user_func` (this map;
   operator.methodcaller, python.yaml L1452). `registerPhpFunctionNS` registers one callable the
   program names ((4)), as `sqlite3.SQLite3.createFunction`, excluded (this map; slice 12). Cost:
   the restricted form `registerPhpFunctions(['strtoupper'])` is the same point. Alternative: all
   excluded, as SQLite's registrations; cost: the one switch that hands an attacker-written
   stylesheet `file_get_contents` gives no point.
10. **XSLT: `importStylesheet` is sink/code-eval and sink/file-read; the transforms are
    sink/template-render and sink/file-read; `transformToUri` and `setProfiling` add
    sink/file-write.** As java.yaml's TransformerFactory.newTransformer (L1647) and
    Transformer.transform (L1644): a stylesheet is a program (`xpath-xslt-probe.out` (6)), its
    `xsl:include` is read at import and `document()` at transform under the default preferences
    ((8)). No net-outbound: a URL there is a path, as slice 10's judgement call 6 decided for
    `file_get_contents`. Contrary: both Java lines carry sink/net-outbound beside file-read, the
    JDK resolving URLs as PHP's stream layer does. Cost: a stylesheet the program ships is a
    code-eval point, and a stylesheet's `http://` include is a file-read point only. Alternative: importStylesheet
    template-render only; cost: untrusted stylesheet text, which runs `document()` and, with
    registration, PHP, would read as a template.
11. **XPath evaluation is excluded: no closed facet names XPath injection.** `DOMXPath::query`,
    `evaluate`, `Dom\XPath`'s and `SimpleXMLElement::xpath`: an expression built from input selects
    other nodes (`xpath-xslt-probe.out` (1)); they parse no document. Java's XPath.evaluate is
    mapped only for its InputSource parse (java.yaml L1673); xml.etree's find is excluded
    (python.yaml L23537). `DOMXPath::quote` (8.4) is excluded with them: it escapes for a context
    no facet names. Cost: FreshRSS's 11 `query` and 7 `evaluate` sites give no point; Findings 5
    reads each for an input-built expression. Alternative: a sink with the nearest facet
    (sink/sql); not taken, a closed facet's meaning is not stretched.
12. **One id, two effects, both labelled where a point cannot tell them apart.**
    `new SimpleXMLElement($data, $o, $dataIsURL)` and `new SimpleXMLIterator` are
    sink/deserialize and sink/file-read at argument 0, the read happening only when
    `dataIsURL` is true; `SimpleXMLElement::asXML`/`saveXML` are sink/file-write and
    propagator/format, the write happening only with a file name (`writers-probe.out` (5));
    `new tidy($f)` is file-read only with a file name; `Dom\Element::innerHTML`/`outerHTML` are
    sink/deserialize and propagator/format, the property form matching a read as well as the
    write that parses (`writers-probe.out` (7), `schema-probe.out` (5)). As slice 13 call 15
    (`openssl_pkcs7_verify`'s two-argument form). Cost: the text form, a no-argument `asXML()`,
    `new tidy()` and an `innerHTML` read carry a point for an effect they do not have. Since fix
    round 1 (judgement call 20) `new SimpleXMLElement`, `new SimpleXMLIterator` and `new tidy`
    also carry source/file-read, which the text form and `new tidy()` get as well though they read
    no file: under `--all-sources` such a function can pair that false file source with any sink.
    Corpus sites: 0 (none of these names has an oracle site on either corpus, `counts14.out`; 0
    loader source points, `loaders14.out`). Alternative: one role each, losing the path read, the file write and the parse.
13. **`parse_str` and `mb_parse_str` are excluded as small-grammar parsers; `parse_ini_string` is
    excluded; `parse_ini_file` is sink/file-read and source/file-read.** `parse_str` builds nested
    arrays from brackets (`parse-probe.out` (1)), but over a value already mapped as input
    (urllib.parse.parse_qs, python.yaml L22262; net/url.ParseQuery, go.yaml L1495;
    querystring.parse, javascript.yaml L2031; `parse_url`, slice 11 call 11). `parse_ini_string`
    parses text already in hand (configparser read_string, python.yaml L5459), though it expands
    `${VAR}` from the environment and bare constant names ((3)), as posixpath.expandvars, which
    Python maps source/env (python.yaml L1656). `parse_ini_file` reads like
    configparser.RawConfigParser.read (python.yaml L388). Cost: an INI text's `${VAR}` reads the
    environment with no env point; FreshRSS's 2 and Cacti's 3 `parse_str` sites give no point.
    Alternative: source/env on both INI parsers; cost: every config read would be an env read.
14. **The decoders `base64_decode`, `hex2bin` and `convert_uudecode` are propagator/copy; every
    encoder and `quoted_printable_decode` are excluded**, as slice 13 call 13 decided for sodium's
    (`sodium_base642bin`, `sodium_hex2bin` copy; `sodium_bin2base64`, `sodium_bin2hex` excluded)
    and slice 11 for imap (`imap_base64` copy, `imap_qprint` excluded). The quoted-printable split
    follows imap_qprint, quopri.decodestring (python.yaml L16258) and Go's
    mime/quotedprintable (go.yaml L1437). Cost: a QP-decoded value carries no propagator point.
15. **`unpack` is sink/deserialize** (struct.unpack, python.yaml L2038; encoding/binary.Read,
    go.yaml L318); `pack` is excluded (python.yaml L18544); `str_getcsv` and `iptcparse` are
    excluded as small grammars over values in hand, where `fgetcsv`, which reads, is mapped.
    Departure: csv.reader (python.yaml L399) and encoding/csv.Reader.Read (go.yaml L320) are
    source/deserialized, being readers. Cost: Cacti's 7 `unpack` sites are deserialize points,
    each read: 5 over network replies (a reverse-DNS reply in `lib/api_automation.php:4390`,
    `4405` and `lib/functions.php:7351`, `7366`; an ICMP reply in `lib/ping.php:115`), one over
    its shared-memory cache header (`lib/cache.php:299`), one over an OID's hex string
    (`lib/data_query.php:1552`); Cacti's 2 `str_getcsv` sites give none.
16. **tidy's parsers are sink/deserialize; its repairs are propagator/format, not sanitizers.**
    `tidy_parse_*`/`parseString`/`parseFile` build a node tree from HTML, as `loadHTML`;
    `tidy_repair_*`/`repairString` and `tidy_get_output` return the markup repaired with scripts,
    handlers and `javascript:` URLs kept (`writers-probe.out` (8)). A string config argument is a
    config file path, read (8): labelled file-read at argument 1 on the file forms only. The repairs
    read it too, the string forms included (`writers-probe.out` (9), fix round 1: `show-body-only`
    from the file takes effect in `tidy_repair_string`, `tidy::repairString` and
    `tidy_repair_file`, and a missing path is a warning). Cost: a config path on
    `tidy_parse_string`, `tidy::parseString`, `tidy_repair_string` or `tidy::repairString` gives
    no point (judgement call 21). Alternative: tidy repair as escape-html;
    not taken, the probe shows it removes nothing.
17. **XMLWriter: the URI openers are sink/file-write; `outputMemory` is propagator/format;
    `writeRaw` and the builders are excluded.** `openUri` creates the file at once and `flush`
    writes there (`writers-probe.out` (1)), so the opener steers the write
    (classification effect-not-constructor: the writer has one fate). `writeRaw` puts markup in
    unescaped ((2)): XML injection into the document being built, which no facet names. Cost: a
    raw write of input gives no point; where the document goes does.
18. **Ids absent from 8.5.12 are labelled from the stub's documentation**: `JsonIncrementalParser`
    (not in 8.5.12, `serial-probe.out` (13); the stub declares `parse($json)`,
    `parseFile($filename)`, `get()` and nothing else), the 14 `xmlrpc_*` functions (removed in
    8.0) and `ob_tidyhandler` (`exists14.out`). xmlrpc's server registration and dispatch are
    entrypoint/rpc as soap's (this map, slice 11 call 13); `xmlrpc_server_register_introspection_callback`
    and `add_introspection_data` are excluded, departing from Python's
    register_introspection_functions (python.yaml L2571), which exposes the system.* methods.
19. **XInclude and the validators are sink/file-read, with no net-outbound.** `xinclude()` does
    the include the document names, even after a default load (`xml-probe.out` (2));
    `validate()` loads the DOCTYPE's external DTD at the call (`schema-probe.out` (2)); the schema
    validators open their path and the includes the schema names, `http://` ones fetched
    (`xml-probe.out` (3); `schema-probe.out` (1), (3)). As xml.etree.ElementInclude.include
    (python.yaml L2507, file-read only) and org.w3c.dom.Document.normalizeDocument (java.yaml
    L1844) for the read; that Java line also carries sink/net-outbound, which this map leaves to
    the path, as slice 10's judgement call 6. Cost: an `http://` schema include is a file-read
    point, not net-outbound.
20. **The path loaders' result is source/file-read** (fix round 1, Major 2). Before the round,
    `parse_ini_file`, `tidy_repair_file` and `xinclude` carried source/file-read for the content
    they read, as `exif_read_data` (php.yaml L257) and `fgetcsv` (L859) did. The loaders that read
    a document from a path carried no source, and the accessor globs excluded every reader of the
    tree, so a document `simplexml_load_file($url)` read was no source of any facet. Now these 13
    entries carry source/file-read on their result, with no `args`, as `parse_ini_file`'s:
    `DOMDocument::load`, `loadHTMLFile`, `simplexml_load_file`, `new SimpleXMLElement` and
    `new SimpleXMLIterator` (the read happens with `dataIsURL`, call 12), `Dom\XMLDocument` and
    `Dom\HTMLDocument::createFromFile`, `XMLReader::open` and `fromUri`, `new tidy` (with a
    file, call 12), `tidy::parseFile`, `tidy_parse_file`, and `JsonIncrementalParser::parseFile`
    (per the stub, call 18). Precedent: this map's own five. Python's and Java's loaders carry
    source/deserialized instead (xml.etree.ElementTree.parse, python.yaml L2523;
    DocumentBuilder.parse, java.yaml L1631), which call 2 leaves out here. The glob reasons that
    cite python.yaml L23537 and java.yaml L4825 now say that those lines rest on a
    source/deserialized parse that this map lacks.
    Cost: file-read is not a default source (`EXTERNAL`, `tools/compose.py` L48), so the default
    `source-sink` is unchanged. Measured with `files-14/loaders14.py` on fix round 1's regress
    (`loaders14.out`, each corpus +overlay and map alone): 0 loader source points on either
    corpus. `source-sink`, without and with them, is FreshRSS 34 → 34 (default) and 81 → 81
    (`--all-sources`), map alone 34 → 34 and 61 → 61; Cacti 247 → 247 and 326 → 326 both ways.
    The corpora call no path loader (Limits 1), so the cost shows only where a project does.
    There an `--all-sources` query pairs a document read from a path with any sink in the same
    function. A point does not pair with the loader's own sink halves, because
    `compose.py`'s `point()` takes a source and a sink on one line and one api for one call.
    The text loaders (`loadXML`, `simplexml_load_string`, `createFromString`) still carry
    none, as call 2. Alternative: no source on any loader, and `parse_ini_file`'s, `xinclude`'s and
    `tidy_repair_file`'s source removed, so the decoders agree; cost: a file's settings or
    included content is no source either, against Python's configparser read
    (python.yaml L388).
21. **tidy's string repairs stay propagator/format, and the string forms' config path stays
    unlabelled** (fix round 1, label question C). `tidy_repair_string` and `tidy::repairString`
    parse the HTML given as `tidy_parse_string` does. But they return a string, the markup
    re-serialized with scripts and handlers kept (`writers-probe.out` (8)). That is a format,
    as `saveXML`'s, not a tree the program walks. So their label is the value's fate, as the
    classification's effect-not-constructor rule asks. All four string forms read their config
    argument as a path: `tidy_parse_string`, `tidy::parseString`, `tidy_repair_string` and
    `tidy::repairString` (`writers-probe.out` (8), (9)). They are treated alike, with no
    file-read point, while the three file forms carry file-read at [0, 1]. Cost: a config path
    taken from input on a string form gives no point; tidy has 0 sites on either corpus
    (`counts14.out`). Alternatives: sink/file-read at argument 1 on the four string forms (4
    rules), whose point would also fire on the array form of the config, which a point cannot
    tell apart; and sink/deserialize on the two repairs (2 rules), whose parse would then be a
    sink beside their format.

## Limits

1. **Most group-14 labels have 0 corpus sites.** Neither corpus calls XSLT, XMLReader, XMLWriter,
   tidy, xmlrpc, the `Dom\` classes (8.4), the validators, `xinclude`, `registerPhpFunctions`, the
   path loaders or the file writers but Cacti's one `save` (`files-14/counts14.out`). Those labels
   are checked by fixtures and probes only.
2. **A static factory's result is not a producer** (quantified in fix round 1, Minor 1). The
   method rules' producer form matches `$x = $d->createFromString(…)` on a typed `$d`, not the
   static call `Dom\XMLDocument::createFromString(…)` the 8.4 API is written with, even though
   the surface records the factory's `returns=`. So
   `$n = Dom\XMLDocument::createFromString($xml); $n->xinclude();` gives no `xinclude` point
   (`scan-results/php-map/fix14/static-producer/`: the regenerated rule on a three-line file
   matched only the typed parameter's line 7, not lines 4 and 6). The hand fixture's
   `xinclude` positive is on a typed parameter instead. 18 mapped entries are reached only
   through a typed parameter or property when their object comes from a static factory:
   - 14 on the `Dom\` documents: `Dom\XMLDocument`'s `saveXml`, `saveXmlFile`, `validate` and
     `xinclude`; `Dom\HTMLDocument`'s `saveHtml`, `saveHtmlFile`, `saveXml` and `saveXmlFile`;
     `Dom\Document`'s `schemaValidate`, `schemaValidateSource`, `relaxNgValidate` and
     `relaxNgValidateSource`; `Dom\Node`'s `C14N` and `C14NFile`;
   - XMLReader's 3 schema setters after `fromString`, `fromUri` or `fromStream`;
   - `outputMemory` after `XMLWriter::toMemory()`.

   Neither corpus calls these factories, so recall does not move. Cacti's 3 `saveXML` map-alone
   misses (Measurements) have a different cause. They are on a project function's result, which
   no generator form follows, and the overlay finds them. Generator-form candidate for the user:
   a producer form for a static call whose surface row has `returns=` (`## Fix round 1`).
3. **No point reads an argument's value**, so these are one point each:
   - a loader with LIBXML_NOENT or LIBXML_DTDLOAD and one with no option (judgement call 5);
   - `unserialize` with `allowed_classes => false` and with none (judgement call 1);
   - `preg_match` anchored and not, and on the value checked or another (judgement call 7);
   - `registerPhpFunctions()` and `registerPhpFunctions(['strtoupper'])` (judgement call 9);
   - `new SimpleXMLElement($s)` and `new SimpleXMLElement($path, 0, true)`, `asXML()` and
     `asXML($path)` (judgement call 12).
   A D18.8 entry (`tricky: true` with a `match:`) could read a literal; none is written.
4. **The decoders carry no source** (judgement call 2): `--all-sources` never pairs a value
   decoded from text with a sink in PHP. Since fix round 1 the path loaders carry
   source/file-read for what they read (judgement call 20), not source/deserialized.
5. **XPath injection, XML injection through `writeRaw`, and a regex built from input have no
   facet** (judgement calls 11 and 17; Findings 4 lists the corpora's input-built patterns by
   hand).
6. **The ids absent from 8.5.12 rest on the stub's documentation** (judgement call 18): the 14
   xmlrpc functions, `ob_tidyhandler`, `JsonIncrementalParser` and 11 DOM level-3 classes
   (`exists14.out`).
7. **Functions read before are not re-read** (C105), as slice 13 Limits 6.
8. **The `Dom\Element::innerHTML`/`outerHTML` property form matches a read as well as a write**
   (judgement call 12): a read gets a sink/deserialize point it does not have.

## Deviations

1. **`witness-14.sh`** (new, outside row 14's file list; staged for this slice, as the brief
   says, and untracked in git, as every file this slice adds) was written at 16:21:39, after
   the start commit `13272ba` (16:19:02; the file's mtime and the commit's date), and is
   `witness-13.sh` with N=14 (`diff` of the two: 30 changed lines, 15 each side).
2. **`evidence/files-14/`** (new, outside row 14's file list): the probes, counts and checks the
   map's notes, the reads and this file cite. Each probe runs with `$PHP_BIN -n`, exit 0, its
   output kept beside it with no machine path in it; `xpath-xslt-probe.php` is run from its own
   directory, as its usage line says, since libxml names the current directory in its
   warnings. The XML probes make their files in a temporary directory they remove; the only
   network address any of them names is the closed `127.0.0.1:9`.
3. **`files-14/stub-params.php` is slice 13's with its comment changed** (the slice number and
   the stub directories read; `diff` of the two: 2 lines). `args14.py` is `args13.py` with the
   group changed and one fix: a class's constructor is looked up on the first base that
   declares one, so `SimpleXMLIterator` resolves to `SimpleXMLElement`'s, not `Countable`'s
   (`diff`: 20 lines).
4. **A first draft was generated and replaced.** The map was first edited with
   source/deserialized beside 29 of group 14's decoders, as Go, Python, Java and JavaScript
   do, and `make generate` ran on it (16:41-17:05, 1,453.86 s, engineering's record; no log of that run was kept). Read against
   this map's earlier deserialize entries, all sink-only (slice 8 call 24, the user's call), the
   source half was dropped (judgement call 2). The map was restored from `13272ba` and the
   decisions applied again by one scratch script, then generated again; only that second state
   is measured here.
5. **`04-slices.md` is not edited** (the brief's file list excludes it), as slices 10-13.
   `docs/plans/express-map/.gate-3-review.json` is modified in the working tree and untouched
   by this slice.
6. **`make php-test` exited 2**: 3 errors, all `tests.tools.test_feed.Java.test_T31` subtests,
   each a 300 s `subprocess` timeout of an `opengrep scan --config rules/java` (Checks run here).
   Nothing that test reads changed (`git diff 13272ba -- rules/java tests/tools/test_feed.py
   tools/feed.py`: 0 lines); T31 alone then passed. Not fixed: the cause is the machine's load,
   not this slice's bytes. The witness's `make check` (Witness of record) ran T31 with the rest of
   `unit` and passed: `Ran 840 tests`, `OK (skipped=116)`.

## Checks run here

The first run's checks, kept as its record; fix round 1's are in `### Checks run here (fix
round 1)`.

- `build/validate.py maps/php.yaml`: `maps/php.yaml: ok (0 errors)`;
  `build/fmt_map.py --check maps/php.yaml` exit 0 (`scan-results/php-map/fix14/validate.txt`,
  `fmt.txt`; also run before `make generate`). One backslash per `Dom\` name,
  checked with `xxd`; no `\\` in the file.
- `files-14/check14.py` against `git show 13272ba:maps/php.yaml` (`check14.out`): (1) 958 ids,
  mapped 98, excluded 860, unreviewed 0; (2) 105 globs, 59 covering group 8, 19 group 10, 7
  group 11, 8 group 12 and 12 group 14, none two groups; (3) no id outside group 14 changed;
  (4) 0 seed markers in group 14. Exit 0.
- `files-14/args14.py` (`args14.out`; its count line is its stderr, `args14.err`): `checked 101
  args lists, 0 missing`, exit 0. Every list was read beside the stub's names: each names the
  text, bytes or document parsed, a path or URI, the subject a pattern is matched against, the
  value encoded or decoded, or a callable list; never an options or flags integer, an encoding
  name, a class name or a depth.
- `files-14/unprobed14.py` (`unprobed14.out`): `0 notes cite no files-14 output and do not say
  they rest on the stub`.
- `files-14/cites14.py` (`cites14.out`): `79 distinct citations, 0 to read by hand`. The
  citations in this file were checked by a scratch script that prints the api on each cited
  line (`fix14/cites-slice14.txt`: 70 citations, 45 distinct lines): each names the api the
  text names. The 7 bare citations, whose text does not name the api, were read by hand:
  python.yaml L23814 (`XMLReader.setEntityResolver`) and java.yaml L4336 (`XMLResolver*`) are
  the resolvers call 6 means, and go.yaml L340, python.yaml L1134 and javascript.yaml L518 the
  JSON decoders call 3 means. The "this map" ones were checked by a grep of each id in
  `maps/php.yaml`.
- `files-14/exists14.php` (`exists14.out`): `checked 152 functions and 75 classes`; 15 `nofunc`
  and 12 `noclass` lines (judgement call 18).
- The probes, each rerun after its last edit, exit 0, each output identical to the kept `.out`
  (`cmp`): `serial-probe.php`, `xml-probe.php`, `xpath-xslt-probe.php` (from its own directory,
  Deviations 2), `schema-probe.php`, `parse-probe.php` (under `env -i`), `pcre-probe.php`,
  `writers-probe.php`, `exists14.php`. A grep for `Users`, `/private` and `/var/` over the `.out`
  files printed nothing. Their temporary directory was empty afterwards.
- `make generate` (detached, `/usr/bin/time -p`): started 17:06 at load 21.77 / 36.72 / 34.16,
  real 1950.65 s, `exit=0`, load 146.77 / 109.35 / 74.19 after (`fix14/generate.log`,
  `generate-load-before.txt`, `generate-load-after.txt`). Its log ends with each map's coverage
  line, and `build/generate.py --check maps/php.yaml` afterwards printed `maps/php.yaml: 1157
  rules in 8 role files; 8 fixture files` and `generated output matches maps/`, exit 0
  (`fix14/drift-php.txt`).
  - `coverage/php-coverage.json`: 6016 symbols, mapped 1008, excluded 3241, unreviewed 1767
    (slice 13's 911, 2381 and 2724, with group 14's 98 and 860, the seed `unserialize` already
    mapped).
  - `rules/php/`: 1157 rules in 8 role files (1033 at `13272ba`).
- The hand fixtures, each `opengrep scan --test --timeout 0` on its regenerated role file
  (`fix14/green-<role>.txt`): `poi-sink.php` 224/224, `poi-source.php` 66/66,
  `poi-propagator.php` 27/27, `poi-sanitizer.php` 21/21, `poi-config.php` 22/22,
  `poi-entrypoint.php` 12/12, and the unchanged `poi-crypto.php` 79/79 and `poi-guard.php`
  12/12.
- The positives' reds cover every group-14 id a hand fixture annotates (58 of group 14's 125
  rule ids; the generated fixtures carry every one): each red's list equals the fixture's
  new `ruleid` ids (`fix14/redcmp.txt`).
- `make php-test` (detached, `/usr/bin/time -p`): real 2613.79 s, **exit 2**; `Ran 119 tests in
  465.284s`, `OK (skipped=2)`; `Ran 208 tests in 2146.868s`, `FAILED (errors=3, skipped=2)`; load
  158.23 / 135.53 / 93.44 before, 58.03 / 62.64 / 63.14 after (`fix14/php-test.txt`,
  `php-test-load-before.txt`, `php-test-load-after.txt`). The 3 errors are
  `tests.tools.test_feed.Java.test_T31_feed_numbers_lines_as_the_engine_does`'s CR-only, clean
  CRLF and clean CR-only subtests, each `subprocess.TimeoutExpired` on its 300 s `opengrep scan
  --config rules/java` (`test_feed.py` L180). No P-row is skipped but P46b, P54 and P69
  (`PHP_MEASURE unset`), and none fails. Debugged (sf-debugging; SMTC unhealthy, so native reads
  only): `git diff 13272ba -- rules/java tests/tools/test_feed.py tools/feed.py` printed 0 lines,
  and T31 alone then passed (`Ran 1 test in 805.247s`, `OK`; load 52.51 before, engineering's record, not kept in a file; 55.18 / 44.61 /
  49.51 after; `fix14/t31-alone.txt`). Verdict: not reproduced on the current bytes; a
  load-induced timeout; no patch (Deviations 6).
- `make regress-php` (detached, timed): above, exit 0.
- `counts14.sh`, `recall14.py`, `ss-group14.py`, `sinks14.py` and `sanitizer14.py` exit 0 on this
  regress's records.
- The classification witness's step (1) with N=14 (a scratch copy of its lines,
  `fix14/step1.txt`): `unreviewed exit=0`, `mapped exit=0`, `excluded exit=0`; want 958;
  unreviewed ∩ group 14: 0; decided ∩ group 14: 958; `seed exit=0` and seed ∩ group 14: 0.
- The immutability check (the same copy, `fix14/step1.txt`): `diff=0`, `status=0`.
- The reads' key set: 5 `- read:` lines, one per function of `files-14/new-functions.tsv`.
- Not run here, by the brief: `make check` and the witness itself.

## tdd lines

The positives' reds are runs against scratch rules built by `generate.build(...,
out_root=scan-results/php-map/fix14/out)` from a copy of `maps/php.yaml` without group 14's 98
entries, the seed `unserialize` among them (`fix14/redbuild.log`: `dropped 98 group-14
entries`, 1,032 rules in 8 role files; outputs `fix14/red-<role>.txt`). The negatives' reds are
mutant role files, each the regenerated role file with one rule's body replaced
(`scan-results/php-map/fix14/mut/<name>.yaml`, made by a scratch script; outputs
`mut/red-<name>.txt`). Every green is the run on the rules this slice's `make generate` wrote
(`fix14/green-<role>.txt`), `opengrep scan --test --timeout 0 --config
rules/php/poi-<role>.yaml tests/php/poi-<role>.php`. Each red's "no YAML rule" list equals the
fixture's new `ruleid` ids (`fix14/redcmp.txt`: sink 42, source 3, propagator 8, sanitizer 2,
config 1, entrypoint 2, each `equal True`). The `https://` stream points at `$d->load(…)` and
`simplexml_load_file(…)` (poi-sink.php 623, 640) have no red: the stream rows already list every
`path=` function and method of the surface, mapped or not, so the row's rule matched those lines
before this slice (as slice 13 Deviations 4): the scratch rules' row alone, run on this
fixture, matches lines 280, 463, 581, 623 and 640 (`fix14/stream-row-before.txt`). The loaders'
own points beside them are new and have their reds.

tdd: hand sink fixture `tests/php/poi-sink.php`, group 14's positives (600-698: `unserialize`, `json_decode` and `unpack`; the DOM loaders through `new`, the path loaders with a variable and a literal URL, `xinclude`, `schemaValidate`, `validate` and `save`; SimpleXML's loaders, constructor with `dataIsURL` and `asXML`; the `Dom\` factories through a static call and a qualified name, `xinclude` on a typed parameter; `XMLReader::open`; `innerHTML`, `insertAdjacentHTML` and `appendXml` on typed parameters; XSLT's registration, import, profiling and transforms and `DOMXPath::registerPhpFunctions` through `new`; `xml_parse`, tidy's file parser and constructor, `parse_ini_file` and `XMLWriter::openUri`) — red: against the scratch rules: `[06.97][ERROR]: Found rule id mismatch - file=tests/php/poi-sink.php 'ruleid' annotation with no YAML rule=poi-php-sink-code-eval--xsl-XSLTProcessor-importStylesheet, poi-php-sink-deserialize--SimpleXML-SimpleXMLElement, poi-php-sink-deserialize--SimpleXML-simplexml__load__file, poi-php-sink-deserialize--SimpleXML-simplexml__load__string, poi-php-sink-deserialize--dom-DOMDocument-load, poi-php-sink-deserialize--dom-DOMDocument-loadXML, poi-php-sink-deserialize--dom-Dom_x5c_DocumentFragment-appendXml, poi-php-sink-deserialize--dom-Dom_x5c_Element-innerHTML, poi-php-sink-deserialize--dom-Dom_x5c_Element-insertAdjacentHTML, poi-php-sink-deserialize--dom-Dom_x5c_HTMLDocument-createFromFile, poi-php-sink-deserialize--dom-Dom_x5c_XMLDocument-createFromString, poi-php-sink-deserialize--json-json__decode, poi-php-sink-deserialize--standard-unpack, poi-php-sink-deserialize--standard-unserialize, poi-php-sink-deserialize--tidy-tidy, poi-php-sink-deserialize--tidy-tidy__parse__file, poi-php-sink-deserialize--xml-xml__parse, poi-php-sink-deserialize--xmlreader-XMLReader-open, poi-php-sink-file-read--SimpleXML-SimpleXMLElement, poi-php-sink-file-read--SimpleXML-simplexml__load__file, poi-php-sink-file-read--dom-DOMDocument-load, poi-php-sink-file-read--dom-DOMDocument-schemaValidate, poi-php-sink-file-read--dom-DOMDocument-validate, poi-php-sink-file-read--dom-DOMDocument-xinclude, poi-php-sink-file-read--dom-Dom_x5c_HTMLDocument-createFromFile, poi-php-sink-file-read--dom-Dom_x5c_XMLDocument-xinclude, poi-php-sink-file-read--standard-parse__ini__file, poi-php-sink-file-read--tidy-tidy, poi-php-sink-file-read--tidy-tidy__parse__file, poi-php-sink-file-read--xmlreader-XMLReader-open, poi-php-sink-file-read--xsl-XSLTProcessor-importStylesheet, poi-php-sink-file-read--xsl-XSLTProcessor-transformToUri, poi-php-sink-file-read--xsl-XSLTProcessor-transformToXml, poi-php-sink-file-write--SimpleXML-SimpleXMLElement-asXML, poi-php-sink-file-write--dom-DOMDocument-save, poi-php-sink-file-write--xmlwriter-XMLWriter-openUri, poi-php-sink-file-write--xsl-XSLTProcessor-setProfiling, poi-php-sink-file-write--xsl-XSLTProcessor-transformToUri, poi-php-sink-reflection--dom-DOMXPath-registerPhpFunctions, poi-php-sink-reflection--xsl-XSLTProcessor-registerPHPFunctions, poi-php-sink-template-render--xsl-XSLTProcessor-transformToUri, poi-php-sink-template-render--xsl-XSLTProcessor-transformToXml` — green: `224/224: ✓ All tests passed`
tdd: poi-sink.php `$other->loadXML($xml);` (636) on an untyped receiver gives no `loadXML` point (the typed, ctor and static forms; a project method of the same name on an untyped receiver gets no point) — red: the mutant `fix14/mut/loadxml-untyped.yaml`, the rule as `$X->loadXML(...)`: `223/224: 1 unit tests did not pass: ✖ poi-php-sink-deserialize--dom-DOMDocument-loadXML missed lines: [], incorrect lines: [636]` — green: the poi-sink.php run above, 224/224
tdd: poi-sink.php `$any->registerPhpFunctions();` (679) on an untyped receiver gives no `DOMXPath::registerPhpFunctions` point, while `$x = new DOMXPath($doc); $x->registerPhpFunctions();` (676) gets one — red: the mutant `fix14/mut/registerphp-untyped.yaml`, the rule as `$X->registerPhpFunctions(...)`: `223/224: 1 unit tests did not pass: ✖ poi-php-sink-reflection--dom-DOMXPath-registerPhpFunctions missed lines: [], incorrect lines: [679]` — green: the poi-sink.php run above, 224/224
tdd: poi-sink.php `$d->loadXML('https://example.invalid/feed.xml');` (625) gives no `https://` stream point, the literal being `loadXML`'s XML text, not a `path=` argument, while `$d->load('https://…')` (623) gets the row's point — red: the mutant `fix14/mut/https-anycall.yaml`, the row's rule matching the literal at any argument of any function, `new` or method call: `223/224: 1 unit tests did not pass: ✖ poi-php-sink-net-outbound--stream-https_c_s_s missed lines: [], incorrect lines: [285, 460, 583, 625]` (285, 460 and 583 are slices 11's, 12's and 13's negatives) — green: the poi-sink.php run above, 224/224
tdd: hand source fixture `tests/php/poi-source.php`, group 14's positives (225-236: `xinclude`'s, `parse_ini_file`'s and `tidy_repair_file`'s source/file-read; the decoders carry none, judgement call 2) — red: against the scratch rules: `[02.84][ERROR]: Found rule id mismatch - file=tests/php/poi-source.php 'ruleid' annotation with no YAML rule=poi-php-source-file-read--dom-DOMDocument-xinclude, poi-php-source-file-read--standard-parse__ini__file, poi-php-source-file-read--tidy-tidy__repair__file` — green: `66/66: ✓ All tests passed`
tdd: hand propagator fixture `tests/php/poi-propagator.php`, group 14's positives (69-89: `base64_decode`, `hex2bin`, `convert_uudecode` as copy; `serialize`, `json_encode`, `saveXML` on a typed `DOMDocument`, `outputMemory` on a typed `XMLWriter`, `tidy_repair_string` as format) — red: against the scratch rules: `[00.22][ERROR]: Found rule id mismatch - file=tests/php/poi-propagator.php 'ruleid' annotation with no YAML rule=poi-php-propagator-copy--standard-base64__decode, poi-php-propagator-copy--standard-convert__uudecode, poi-php-propagator-copy--standard-hex2bin, poi-php-propagator-format--dom-DOMDocument-saveXML, poi-php-propagator-format--json-json__encode, poi-php-propagator-format--standard-serialize, poi-php-propagator-format--tidy-tidy__repair__string, poi-php-propagator-format--xmlwriter-XMLWriter-outputMemory` — green: `27/27: ✓ All tests passed`
tdd: hand sanitizer fixture `tests/php/poi-sanitizer.php`, group 14's positives (77-87: `preg_match` anchored and unanchored, `json_validate`) — red: against the scratch rules: `[00.45][ERROR]: Found rule id mismatch - file=tests/php/poi-sanitizer.php 'ruleid' annotation with no YAML rule=poi-php-sanitizer-allowlist--json-json__validate, poi-php-sanitizer-allowlist--pcre-preg__match` — green: `21/21: ✓ All tests passed`
tdd: hand config fixture `tests/php/poi-config.php`, group 14's positive (84-89: `setSecurityPrefs` on a typed `XSLTProcessor`) — red: against the scratch rules: `[00.34][ERROR]: Found rule id mismatch - file=tests/php/poi-config.php 'ruleid' annotation with no YAML rule=poi-php-config-permission--xsl-XSLTProcessor-setSecurityPrefs` — green: `22/22: ✓ All tests passed`
tdd: hand entrypoint fixture `tests/php/poi-entrypoint.php`, group 14's positives (39-47: `xmlrpc_server_register_method`, `xmlrpc_server_call_method`) — red: against the scratch rules: `[00.23][ERROR]: Found rule id mismatch - file=tests/php/poi-entrypoint.php 'ruleid' annotation with no YAML rule=poi-php-entrypoint-rpc--xmlrpc-xmlrpc__server__call__method, poi-php-entrypoint-rpc--xmlrpc-xmlrpc__server__register__method` — green: `12/12: ✓ All tests passed`
tdd: fix round 1's source positives in `tests/php/poi-source.php` (238-282, `loaded_files`): source/file-read on `DOMDocument::load` and `loadHTMLFile`, `simplexml_load_file`, `new SimpleXMLElement`/`SimpleXMLIterator` with `dataIsURL`, `Dom\XMLDocument` and `\Dom\HTMLDocument::createFromFile`, `XMLReader::open` and `fromUri`, `new tidy($path)` and `new tidy()` (call 12's cost), `tidy::parseFile` on a made object, `tidy_parse_file` and `JsonIncrementalParser::parseFile` (judgement call 20); `loadXML`, an untyped receiver's `load`, `simplexml_load_string` and `createFromString` give none — red: against the first run's rules, regenerated from the first run's map (`scan-results/php-map/fix14/r1/out0/`, 1157 rules): `[01.12][ERROR]: Found rule id mismatch - file=tests/php/poi-source.php 'ruleid' annotation with no YAML rule=poi-php-source-file-read--SimpleXML-SimpleXMLElement, poi-php-source-file-read--SimpleXML-SimpleXMLIterator, poi-php-source-file-read--SimpleXML-simplexml__load__file, poi-php-source-file-read--dom-DOMDocument-load, poi-php-source-file-read--dom-DOMDocument-loadHTMLFile, poi-php-source-file-read--dom-Dom_x5c_HTMLDocument-createFromFile, poi-php-source-file-read--dom-Dom_x5c_XMLDocument-createFromFile, poi-php-source-file-read--json-JsonIncrementalParser-parseFile, poi-php-source-file-read--tidy-tidy, poi-php-source-file-read--tidy-tidy-parseFile, poi-php-source-file-read--tidy-tidy__parse__file, poi-php-source-file-read--xmlreader-XMLReader-fromUri, poi-php-source-file-read--xmlreader-XMLReader-open` (exit 2; its list equals the fixture's 13 new ids, `r1/redcmp.txt`) — green: `79/79: ✓ All tests passed` (`r1/green-source-hand.txt`)

## Fix round 1

The independent label review (C102) returned FIX FIRST: 3 Major, 2 Minor, 4 label questions and a
nit. Each item and what changed is below. The changes are in `maps/php.yaml` (`$S/fix14r1.py`, a
scratch script that edits the entries and lays the file out with `build/fmt_map.py`'s render),
in the hand source fixture, in two probes, and in this file. This round's runs are under
`scan-results/php-map/fix14/r1/`. The first run's evidence stays in `scan-results/php-map/fix14/`.
Its map is kept as `r1/map-r0.yaml`, and the first run's rules were regenerated from it into
`r1/out0/` (`r1/redbuild.log`: 1157 rules, the count the first run's `make generate` wrote).
This round's reds ran against those rules. The first run's outputs of the `files-14` scripts
this round re-ran are kept in `r1/out-r0/`, and the two probes' first outputs in
`r1/xpath-xslt-probe-r0.out` and `r1/writers-probe-r0.out`.

### Major 1: `doXInclude`, measured with a control

Probe (12) of `files-14/xpath-xslt-probe.php` measured the wrong thing. It had the `xi:include`
in the source document only and no positive control, and both runs gave NULL. It now has three
cases, each run with `doXInclude` false and then true, and a run of the probe from `files-14/`
gives (`xpath-xslt-probe.out` (12)):

- a control that prints the source root's name: `'CTL[r]'` both ways, so the transform runs;
- the source document's `//f`: `'S[]'` both ways, so the source document is not XIncluded;
- `document()` of the same file, its `//f`: `'D[]'` with false, `'D[XINCLUDED]'` with true.

`doXInclude` (8.4, default false) is a switch that makes libxslt apply XInclude to the documents
the stylesheet's `document()` loads. These are the lines the review reported from its own probe (its `xi-probe.php` in the session's
scratch directory, read as data and not run here). The other 11 sections' output is unchanged
(`diff` against `r1/xpath-xslt-probe-r0.out`: only (12)'s lines differ).

Decision: it stays excluded, as a parser switch under call 6. Its reason now says what it does.
The reads it enables happen inside the transform, and the transforms already carry
sink/file-read for `document()`. Call 6 is corrected below.

### Major 2: the path loaders' content

Judgement call 20 now records this. The 13 path loaders carry source/file-read on their result
(13 rules, source 232 → 245). Before the round only `parse_ini_file`, `tidy_repair_file` and
`xinclude` carried it, and so a document read from a path was no source of any facet. The cost
was measured with the new `files-14/loaders14.py`: 0 points on either corpus, so `source-sink`
is unchanged by default and with `--all-sources`. Call 2 now cites python.yaml L23537 and
java.yaml L4825 as contrary precedent, and the 10 exclusion reasons that cite them say that both
rest on a source/deserialized parse this map lacks. The `xmlwriter.*` reason no longer cites
L23537: the builders it excludes do not navigate a parsed tree, so the citation did not fit.

### Major 3: `preg_match`'s cost, read function by function

Judgement call 7 is rewritten. Java's L3479 is cited as contrary for the unanchored and capture
forms, and every one of the 80 functions `preg_match` alone clears was read and classed
(`preg-cleared14.py`, `preg-classes14.tsv`, `preg-classes14.py`). Of the 80, 7 are cleared by a
check of what reaches the sink. The other 73 are cleared by a key-name test (35), an extraction
or dispatch (27), a check of a value no listed sink receives (9) or a pattern from input (2).
Among them are Cacti's `get_installed_rrdtool_version` and `graph_realtime.php`, whose
`shell_exec` output a regex reads. The Java `find` split is added as alternative 2 with its
measured cost (FreshRSS 326 → 328, Cacti 1,045 → 1,073). No generated form can tell the
pattern apart, which the call states. The label stays as classified.

### Minor 1: what a static factory's result loses, counted

The method rules' producer form is `$x = $d->m(…)` with `$d` typed. A static call's result is
not a producer, even where the surface records the factory's `returns=`. So a mapped method on
an object that only a static factory made gets a point only through a typed parameter or a
typed property. The count below reads the map's mapped entries against the surface's `returns=`
on the factories (`grep returns= coverage/php-api-surface.txt` for each factory; the
`static-producer/` run of the first round shows the form's behaviour):

- `Dom\XMLDocument::createFromString`/`createFromFile` and `Dom\HTMLDocument`'s, 14 entries:
  - `Dom\XMLDocument`: `saveXml`, `saveXmlFile`, `validate`, `xinclude`;
  - `Dom\HTMLDocument`: `saveHtml`, `saveHtmlFile`, `saveXml`, `saveXmlFile`;
  - inherited from `Dom\Document`: `schemaValidate`, `schemaValidateSource`,
    `relaxNgValidate`, `relaxNgValidateSource`;
  - inherited from `Dom\Node`: `C14N`, `C14NFile`.
- `XMLReader::fromString`/`fromUri`/`fromStream` (`returns=xmlreader.XMLReader`), 3 entries:
  `setSchema`, `setRelaxNGSchema`, `setRelaxNGSchemaSource`. The older static `XMLReader::open`
  has no `returns=` on the surface (L5854), so a returns-based form would not reach its result
  either.
- `XMLWriter::toMemory` (`returns=xmlwriter.XMLWriter`), 1 entry: `outputMemory`.

That is 18 mapped entries in all. Neither corpus calls any of these factories (a `grep -rlE` for
`createFromFile|createFromString|XMLWriter::toMemory|XMLReader::(fromUri|fromString|fromStream)`
over both corpora finds no file), so recall does not move. Cacti's 3 `saveXML` map-alone misses
(`lib/rrd.php:5139`, `5184`, `5230`) have a different cause. They are on the `$dom` that a
project function, `rrdtool_dump_document`, returns, and no generator form follows a project
function's result. The overlay finds them. Limits 2 now keeps the two causes apart.

Generator-form candidate for the user: a producer form for a static call whose surface row has
`returns=`, i.e. `$x = T::m(…)` → `$x` typed `returns`. It changes `build/lang/php.py`'s measured
forms, so it is not done here.

### Minor 2: `args`

- The three `registerPhpFunctions` entries lose `args: [0]`. Argument 0 is the restriction list,
  and the dangerous form passes none. The notes say the point sits on the call and names no
  argument.
- `importStylesheet`'s file-read keeps `args: [0]`, because the stylesheet document it is given
  names the files it reads; the note now says so. The transforms' file-read keeps no `args`.
  Their reads are `document()` paths, which come from the imported stylesheet or the document's
  data, not from an argument of the call; their notes say so.
- The `chk_` count is now kept, folded into Major 3's classification
  (`files-14/preg-cleared14.py`, `preg-classes14.tsv`).

### Label questions

- **A** is in call 2: Express's `express.json` and `express.urlencoded` (D27,
  javascript-ext-express.yaml L150, L152) are cited as supporting precedent for sink-only
  decoders.
- **B** is call 7's alternative 2 (Major 3).
- **C** is judgement call 21. A probe section, `writers-probe.out` (9), shows that the repairs
  read a string config argument as a path, the string forms included. The four string forms
  are decided alike: no config file-read point, and the repairs stay propagator/format. Their
  notes say so, and call 16's cost now names all four.
- **D**: call 4 is unchanged. The review found `json_validate` consistent with D18.6's
  `json.Valid`.

### Also corrected

- `XMLReader::open`'s and `fromUri`'s deserialize notes said "sets the XML text given"; both take
  a URI, and the notes now say "opens the URI given".
- The first run's "26 entries carry two, none more" (Counts by package) was wrong: its
  `transformToUri` carried three labels.
- Findings 1: the withheld item, re-read at its line (the review's nit).

Group 14 after the round: **98 mapped, 860 excluded, 0 unreviewed** (`check14.out`, unchanged).
The round added 13 labels on 13 entries and removed 3 `args` lists. It changed 11 notes and 11
exclusion reasons: the 10 that cite L23537 or L4825, and `doXInclude`'s. No disposition
changed, and no id outside group 14 changed (`check14.py` (3)).

### Checks run here (fix round 1)

- `build/validate.py maps/php.yaml`: `maps/php.yaml: ok (0 errors)`, exit 0. `build/fmt_map.py
  --check maps/php.yaml`: exit 0 (`r1/validate.txt`, `fmt.txt`). Before the edit, the scratch
  script's render of the unedited map was byte-identical to the file.
- A scratch comparison of `r1/map-r0.yaml` with this map, per id and label: the same entry and
  exclusion ids; 13 source/file-read labels added on 13 entries; `args` removed from the 3
  `registerPhpFunctions` entries; 11 notes changed (those 3, the 2 string repairs, XMLReader's
  `open` and `fromUri` deserialize, `importStylesheet`'s file-read and the 3 transforms'
  file-read); 11 exclusion reasons changed (`SimpleXML.SimpleXMLElement.xpath`, `SimpleXML.*`,
  the 4 XPath `query`/`evaluate`, `dom.*`, `tidy.*`, `xmlreader.*`, `xmlwriter.*`,
  `xsl.XSLTProcessor.doXInclude`).
- The probes, each run with `$PHP_BIN -n` from `files-14/` with `TMPDIR` in the scratch
  directory, exit 0, the temporary directory empty afterwards. `xpath-xslt-probe.out`: only
  section (12)'s lines differ from `r1/xpath-xslt-probe-r0.out`. `writers-probe.out`: no line of
  `r1/writers-probe-r0.out` is removed, and section (9) is added.
- `make generate` (detached, `/usr/bin/time -p`): real 2199.53 s, exit 0 (`r1/generate.log`).
  Load was 57.32 / 67.73 / 65.60 at 19:23 before and 28.99 / 37.32 / 43.25 at 20:00 after
  (`generate-load-before.txt`, `generate-load-after.txt`).
  - `coverage/php-coverage.json`: 6016 symbols, mapped 1008, excluded 3241, unreviewed 1767, as
    the first run.
  - `rules/php/`: 1170 rules in 8 role files (the first run's 1157); source 232 → 245.
  - Against `r1/out0/`'s first-run rules, with the generated-from line and the `map:` metadata
    set aside: crypto, guard, config, sanitizer and entrypoint are identical. `poi-sink.yaml`
    differs in 45 lines: 3 `args` lists and notes, no pattern. `poi-propagator.yaml` differs in
    10 lines: 2 notes. `poi-source.yaml` has the 13 new rules. Of `tests/php/generated/`, only
    `poi-source/01.php` changed.
  - `build/generate.py --check maps/php.yaml` afterwards: `maps/php.yaml: 1170 rules in 8 role
    files; 8 fixture files`, `generated output matches maps/`, exit 0; `build/coverage.py
    maps/php.yaml --check`: `coverage/php-coverage.json matches maps/`, exit 0
    (`r1/drift-php.txt`).
- The rule tests on the regenerated role files that changed (`r1/green-<role>-{hand,gen}.txt`,
  `opengrep scan --test --timeout 0` under `tools/limit.py --seconds 1800`), each exit 0:
  - `poi-source.php` 79/79 and `generated/poi-source/01.php` 245/245;
  - `poi-sink.php` 224/224 and `generated/poi-sink/01.php` 556/556;
  - `poi-propagator.php` 27/27 and `generated/poi-propagator/01.php` 49/49.

  The source fixture's first green run (`r1/green-source-hand-1.txt`) was 78/79. It reported
  `incorrect lines: [271]`: `$u = new tidy();`, which the fixture had left unannotated, got the
  ctor's source point. Call 12 already states this cost (`new tidy()` with no file carries the
  point), so the fixture was wrong, not the rule. The line is now annotated `ruleid`, with a
  comment that names the cost, and the rerun was 79/79. The other role files' rules equal the
  first run's, whose greens stand.
- The red: `tests/php/poi-source.php` against `r1/out0/rules/php/poi-source.yaml`, exit 2
  (`r1/red-source.txt`). Its "no YAML rule" list equals the fixture's 13 new `ruleid` ids
  (`r1/redcmp.txt`: `equal True`). No other fixture changed.
- `make php-test`: not run. Nothing under `tests/tools/` changed, and the fixtures and generated
  files this round changed are the ones the rule tests above ran. The first run's `make
  php-test` exit 2 (Deviations 6) is unchanged.
- `make regress-php` (detached, `/usr/bin/time -p`): real 975.14 s, exit 0. Load was 30.13 /
  34.67 / 41.23 at 20:02 before and 31.97 / 34.19 / 37.00 at 20:18 after (`r1/php-regress.txt`,
  `regress-load-before.txt`, `regress-load-after.txt`, `regress-date.txt`). Its measured lines
  equal the first run's (Measurements). The records it wrote to
  `scan-results/php-map/regress/` are copied to `r1/regress/`.
  - The first run's records there had been overwritten before this round: the Cacti directory
    held no `poi.jsonl`, after the stopped witness stage. So this round's scripts ran on this
    regress.
- On this regress's records, each exit 0, against the first run's outputs in `r1/out-r0/`:
  - `check14.py` (against `13272ba`'s map), `cites14.py`, `recall14.py`, `ss-group14.py`,
    `unprobed14.py`, `sinks14.py` and `counts14.sh`: identical outputs.
  - `sanitizer14.py`: the counts are identical; two lines list the same points on one source
    line in another order.
  - `tally14.py`: the dom, tidy, xmlreader, SimpleXML and json rows and the label line
    (125 → 138).
  - `args14.py`: `checked 98 args lists, 0 missing` (101 before: the 3 removed lists).
- New this round:
  - `loaders14.py` (`loaders14.out`) and `preg-cleared14.py` (`preg-cleared14.out`, 10 and 70
    functions; `preg-java14.out`);
  - `preg-classes14.py` (`preg-classes14.out`), which refuses a function classed and not
    cleared, or cleared and not classed;
  - the reads' key set: `source-sink` is the first run's (34, 247), and the scratch line check
    found 0 missing reads.
- The witness line checks (the scratch `s14lines` script, pointed at `r1/`): 4 recall lines, 1
  time line, the time line matching `r1/php-regress.txt` and `r1/regress-load-after.txt`, 4
  recall lines exact, no oracle or scan time mismatch, 0 missing reads, 0 low, 1
  `### Judgement calls` header.
- The classification witness's step (1) with N=14 (`r1/step1.txt`): `unreviewed exit=0`,
  `mapped exit=0`, `excluded exit=0`; want 958; unreviewed ∩ group 14: 0; decided ∩ group 14:
  958; seed exit=0 and seed ∩ group 14: 0. The immutability check: `diff=0`, `status=0`.
- Every citation this round added to this file and the map was checked against the cited line
  by a scratch loop that prints the api or match on each: python.yaml L388, L2523, L16340,
  L23537; java.yaml L1178, L1631, L3479 (with its quoted reason), L4825;
  javascript-ext-express.yaml L95, L150, L152; php.yaml L257, L859 (the same lines after the
  round's edits).
- The negatives in `loaded_files` have no red of their own. The source rules are written in the
  same generated forms as the sink rules, and the first run's `loadxml-untyped` mutant pinned
  the untyped-receiver guard of those forms (tdd lines).
- Every number and phrase this round changed was grepped for in this file: 125, 1157 and 1,157,
  232, "none more", 101, "did nothing"/"do nothing"/"saw no", "source/file-read 5", 1067.68, 93.5,
  357.7, 155.8, 430.3, 45.25, 19.9%, "sets the XML text", "26 of" and "scratch count", L3479.
  The remaining hits are of these kinds:
  - the first run's record, each named as the first run's: the Measurements heading and times,
    the first run's Checks and tdd lines, and the time-watch paragraph's first-run values;
  - this section's own record of the old values;
  - unrelated: line numbers in the Reads (291, 292).
- Not run here, by the brief: `make check` and the witness itself.

## Witness of record

`bash docs/plans/php-map/evidence/witness-14.sh scan-results/php-map/w14 a`, then `… b`, run by the main agent on 2026-11-23 and 24, after fix round 1 and the two fixes made after the re-check (Reviews). Between the stages the main agent set this file's `- time:` line, the `regress-php` heading, the witness paragraph and the per-corpus times from stage a's logs; the `- recall:` and `- read:` lines were engineering's and matched unchanged.

- Stage a, 20:27:04–20:38:51 (load 14.05 / 18.96 / 27.58 at the start):
  - (2) `make regress-php` exit=0, real 707.37 s, `uptime` after 26.20 / 27.10 / 27.67. `== freshrss` 1, `== cacti` 1; `source-sink` map 34 and +overlay 34 (FreshRSS), map 247 and +overlay 247 (Cacti).
- Stage b, 20:39:52 on 2026-11-23 to 00:39:32 on 2026-11-24 (load 18.10 / 24.57 / 26.68 at the start of `make check`):
  - (1) `unreviewed exit=0`, `mapped exit=0`, `excluded exit=0`; want 958; unreviewed ∩ group 14: 0; decided ∩ group 14: 958; seed exit=0 and seed ∩ group 14: 0 (`standard.unserialize`'s marker is removed; judgement call 1).
  - (3) recall lines 4; time line 1; `707.37 26.20/27.10/27.67` and its grep 1; over 0, `time-watch=0`; the recall lines match 4; no `mismatch`, `missing` or `count`; unread 0. The recall watch: 0 +overlay lines under 90%, `recall-watch=0`.
  - (4) the `### Judgement calls` heading 1.
  - The immutability check: diff=0, status=0.
  - (2) `make check` exit=0, real 14,379.94 s: `Ran 840 tests in 9146.963s`, `OK (skipped=116)` (T31 among them; Deviation 6), `--- passed=352 failed=0 no-fixture=0 ---` (352 in slice 13; this slice added no fixture pair). Load average after: 18.70 / 16.00 / 16.38.
  - The immutability check after `make check`: diff=0, status=0.

The first stage a is kept in `scan-results/php-map/w14-stopped-pre-fix1/`: started 19:09:07 (load 21.22 / 32.49 / 44.31) on the first run's 1,157 rules, and stopped by the main agent during Cacti's scan, when the label review returned FIX FIRST. It completed FreshRSS only (oracle 39.6 s, scan 294.0 s, map 3929/4189, +overlay 3955/4189, `source-sink` 34 and 34) and Cacti's oracle (118.7 s); `witness-14a.log` is empty. None of its values is used here; its partial records in `scan-results/php-map/regress/` were overwritten by fix round 1's regress (Checks run here (fix round 1)).

Logs of record: `scan-results/php-map/w14/` (`w14-a.txt`, `php-regress.txt`, `php-load.txt`, `witness-14a.log`, `w14-short.txt`, `w14-check.log`, `w14-b-stdout.txt`, `green-source-after-recheck.txt`), uncommitted.

## Reviews

- **code-review**: the independent label review (C102), a fresh `sf-code-review` that checked every new mapped entry's labels against `schema/roles.yaml` and the earlier maps' precedent, the exclusions, the judgement calls, the reads, the probes and the fixtures. The tdd lines were forwarded to it verbatim.
  - Round 1: FIX FIRST, 3 Major, 2 Minor, label questions A–D and a nit. Every item and its fix is in Fix round 1 above. The Majors: probe (12) measured the wrong thing for `doXInclude`, with no positive control (it now has one, and the entry stays excluded under call 6); the 13 path loaders read a document from a path and carried no source (now source/file-read, judgement call 20); call 7 omitted Java's contrary precedent (java.yaml L3479), and its cost is now read function by function (7 of the 80 functions `preg_match` alone clears are a check of what reaches the sink).
  - Re-check after fix round 1: SHIP. It found the three Majors, the two Minors, questions A–D and the nit fixed or honestly handled. It left 2 Minor items, which the main agent fixed; no map, rule or generated file changed:
    - call 12's cost now names the source half: `new SimpleXMLElement`, `new SimpleXMLIterator` and `new tidy` with no file carry a false source/file-read point under `--all-sources`, with 0 such points on either corpus (`loaders14.out`);
    - three name-only negatives in `tests/php/poi-source.php` (L248, L254, L264) now say in a trailing comment that they check the engine's name matching only, not a guard of the load rule. The source fixture re-ran 79/79 (`scan-results/php-map/w14/green-source-after-recheck.txt`).

    No further review round ran after these two fixes; the qa pass checks them.
- **qa** (sf-verification): first pass NOT VERIFIED, on five wording gaps in this file; no map, rule, fixture or log was wrong. The main agent fixed them, and a re-check by the same verifier returned VERIFIED:
  - the stage b seed line named judgement call 2 for `standard.unserialize`'s marker; it is call 1;
  - the stopped first stage a was said to have recorded no measured line; it completed FreshRSS (oracle 39.6 s, scan 294.0 s, recall and `source-sink` as the stage a of record) and Cacti's oracle (118.7 s), and the paragraph now says so and that none of its values is used;
  - call 2 said it "departs from every other map" while citing Express's sink-only `json`/`urlencoded` as support; it now says the Go, Python, Java and JavaScript base maps;
  - Deviation 4's draft `make generate` time (1,453.86 s) and T31's "load 52.51 before" have no kept log; each now says it is engineering's record;
  - a tdd line cited call 5 for a same-named project method; it now says what the test checks.

  It found sound:
  - every acceptance item, recounted with `build/coverage.py --list` and its own parse (958 ids, 98 mapped, 860 excluded, 0 unreviewed; totals 1008 / 3241 / 1767 of 6016; 67 exclusion lines, 55 exact and 12 globs; 1170 rules; 138 labels, 72 entries with one label, 12 with two, 14 with three; every per-package row; `validate.py` 0 errors);
  - no id outside group 14 changed against 13272ba, and `standard.unserialize` keeps sink/deserialize with its seed marker gone (C104);
  - the witness of record against the logs, the stopped first stage a included, and the 11.2% figure (200.9 / 1800);
  - all 13 `files-14` scripts re-run and matching their outputs (`sanitizer14.py` reorders 3 lines of points sharing a source line, counts unchanged), and `xpath-xslt-probe.php`, `writers-probe.php`, `serial-probe.php` and `pcre-probe.php` re-run identical;
  - the reads: `new-functions.tsv`'s 5 rows recomputed from the regress records, each read; corpus spot-checks including the two lines of Findings 1's withheld item;
  - all 52 precedent citations in this file and `tools/compose.py`'s cited lines;
  - the tdd evidence, and `poi-source.php` (79/79) and `poi-sanitizer.php` (21/21) re-run;
  - the labels, all in the closed vocabulary, none contradicting its note; calls 2, 7, 20 and 21 as stated;
  - the two fixes made after the label review's re-check;
  - Deviation 6: the T31 inputs unchanged since 13272ba, and the witness's unit suite passed.
