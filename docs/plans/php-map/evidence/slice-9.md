# Slice 9: classified — group 9, output

Status: implemented and witnessed (Witness of record, below). sf-implement classified group 9 on 2026-11-20, on
branch `php-map` from start commit `a58317d` (C142, the user's confirmation of slice 8's
judgement calls). The measured lines below are the witness of record's stage a
(engineering's run beside them where it differs); stage b compared them with it.

## What was built

- **`maps/php.yaml`**: every one of group 9's 51 ids (`class-groups.tsv`, C121) is decided:
  **25 mapped, 26 excluded, 0 unreviewed**. Ids outside group 9 are unchanged: a scratch
  comparison of every entry and exclusion against `HEAD` finds 51 changed, all in group 9, and
  the seed entries and their `seed, provisional (C104)` markers untouched.
  - Exclusions: 26 exact ids, no glob.
  - The header comment now says slice 9 decided group 9 and groups 10-15 stay unreviewed.
- **Generated** by `make generate`: `rules/php/poi-{sink,config,sanitizer}.yaml` (changed),
  `rules/php/poi-propagator.yaml` (new, the PHP map's first propagator rules),
  `tests/php/generated/` (the same four roles), `coverage/php-coverage.json`.
- **Hand fixtures**: `tests/php/poi-sink.php` and `poi-config.php` (extended),
  `tests/php/poi-sanitizer.php` and `poi-propagator.php` (new), the shapes a PHP program writes
  group 9's names in (tdd lines below).
- **`docs/plans/php-map/evidence/output-9/`** (new; Deviations 2): the probes and counts the
  map's notes and this file cite.
  - `probe.php`/`probe.out`: each function's output, run with `$PHP_BIN -n`, exit 0 (re-run
    after the `ENT_COMPAT` block was added; only that block's two lines changed).
  - `counts.sh`/`counts.out`: text counts over the oracle's site lines.
  - `empty-slot/`: the engine's empty-slot behaviour (Findings 2).
  - Findings 1's probe is withheld pending disclosure and kept privately.
  - `new-functions.tsv`: the 171 functions read here.
  - `header-only.py`/`.out` (judgement call 2) and `census-diff.py`/`.out` (the print-only
    comparison).
- **`docs/plans/php-map/evidence/witness-9.sh`** (new; Deviations 1).
- This file.

### Counts by package

| package | ids | mapped | excluded | mapped labels |
|---|---:|---:|---:|---|
| standard | 48 | 22 | 26 | sink/html-render 9, sink/file-read 3, sink/redirect 1, config/header 1, config/cookie 2, sanitizer/escape-html 3, propagator/format 4, propagator/copy 2 |
| language | 2 | 2 | 0 | sink/html-render 2 (`echo`, with `<?=`; `print`) |
| Core | 1 | 1 | 0 | sink/html-render 1 (`debug_print_backtrace`) |
| **total** | **51** | **25** | **26** | |

The 25 entries carry 28 labels; three entries have two (`header`, `print_r`, `var_export`):

- sink 16: html-render 12, file-read 3, redirect 1;
- config 3: cookie 2, header 1;
- sanitizer/escape-html 3;
- propagator 6: format 4, copy 2.

(Counted from `maps/php.yaml` by a scratch script over the entries whose id `class-groups.tsv`
puts in group 9; the same script found every group-9 id mapped or excluded, none both.)

### Labels by family, with the precedent each follows

- **Writing the response body.** `echo` (with `<?=`), `print`, `printf` and `vprintf` are
  sink/html-render, as `net/http.ResponseWriter.Write` (go.yaml L776) and
  `express.Response.send` (javascript-ext-express.yaml L138). PHP differs from Go and
  Python, whose `fmt.Printf` (go.yaml L417) and `print` (python.yaml L266) are log-write:
  PHP's stdout is the response under every web SAPI (judgement call 1).
  - `echo` and `print` give a point only when an operand is not a plain quoted literal, with
    constant propagation off (C41, C63, C81).
  - `fprintf`/`vfprintf` are excluded: the stream decides the effect (judgement calls 9 and
    16).
- **Dumps and diagnostics.**
  - `print_r`, `var_export`, `var_dump` and `debug_zval_dump` are sink/html-render. They
    write markup unescaped (`probe.out`), as `cgi.print_form` (python.yaml L318) writes into a
    page.
  - `print_r` and `var_export` also carry propagator/format for their return=true form
    (`pprint.pformat`, python.yaml L1664). Both labels apply whatever the second argument
    (judgement call 3).
  - `debug_print_backtrace` is html-render (`cgitb.handler`, python.yaml L323; judgement
    call 4).
  - `phpinfo` is html-render (`cgi.print_environ`, python.yaml L316, and `cgi.test`, L319).
  - `phpcredits` is excluded: a fixed list.
- **Files to the output.**
  - `readfile`, `highlight_file` and `show_source` are sink/file-read, as
    `net/http.ServeFile` (go.yaml L780) and `express.Response.sendFile`
    (javascript-ext-express.yaml L139); the path is the concern (judgement calls 6 and 15).
  - `fpassthru` is html-render, as `net/http.ServeContent` (go.yaml L779): it writes an
    already-open stream (judgement call 7).
  - `highlight_string` is html-render though it escapes (judgement call 5).
- **Headers, status and cookies.**
  - `header` is config/header, as `net/http.ResponseWriter.Header` (go.yaml L775) and
    `http.ServerResponse.setHeader` (javascript.yaml L688).
  - It is also sink/redirect (`net/http.Redirect`, go.yaml L742; `express.Response.location`,
    javascript-ext-express.yaml L135): PHP has no redirect call but
    `header('Location: …')`. This departs from every general header setter the other maps
    label, which are config/header only (judgement call 2).
  - `setcookie` and `setrawcookie` are config/cookie on all seven arguments
    (`net/http.SetCookie`, go.yaml L796; `express.Response.cookie`,
    javascript-ext-express.yaml L129).
  - `http_response_code` is excluded, as `http.ServerResponse.statusCode` (javascript.yaml
    L1862) and `express.Response.status` (javascript-ext-express.yaml L232) (judgement
    call 14).
  - `header_remove`, `headers_list`, `headers_sent` and `header_register_callback` are
    excluded: response state, or a hook whose headers go through `header`.
- **Escaping and decoding.**
  - `htmlspecialchars` and `htmlentities` are sanitizer/escape-html (`html.EscapeString`,
    go.yaml L429; `html.escape`, python.yaml L859), whatever their flags (judgement call 11).
  - `strip_tags` is sanitizer/escape-html with its caveat (judgement call 8).
  - `htmlspecialchars_decode` and `html_entity_decode` are propagator/copy
    (`html.UnescapeString`, go.yaml L430; `html.unescape`, python.yaml L860).
  - `nl2br` and `get_html_translation_table` are excluded: a transform that escapes nothing,
    and a constant table.
- **Formatting into a string.** `sprintf` and `vsprintf` are propagator/format
  (`fmt.Sprintf`, go.yaml L423; `java.lang.String.format`, java.yaml L408).
- **Output buffering and the URL rewriter.** All excluded (judgement calls 10 and 13):
  - `ob_*` and `flush`;
  - `output_add_rewrite_var` and `output_reset_rewrite_vars`.

Every Go, Python, Java and JavaScript line a group-9 note or reason cites (41 distinct after
fix round 1) was checked against the cited line by a scratch script: each names the cited api
(Checks run here).

## Measurements

### `make regress-php` (witness stage a: exit 0; real 160.37 s; load 9.01 / 8.61 / 6.97 before, `uptime` right after 18.24 / 11.70 / 8.45. Engineering's run: real 106.80 s, load 3.42 / 3.68 / 6.06 before, 6.25 / 4.34 / 6.02 after)

`scan-results/php-map/w9/` (`w9-a.txt`, `php-regress.txt`, `php-load.txt`), 2026-11-20
18:23:25–18:26:05 CET, on the rules fix round 1's `make generate` wrote (776.32 s, exit 0).
Engineering's run (`scan-results/php-map/fix9/`, 17:27–17:29) and stage a's first run (17:57,
122.10 s, before fix round 1, `scan-results/php-map/w9-pre-fix1/`) gave the same recall totals,
over-matches and `source-sink` counts.

- **FreshRSS**: oracle 26.0 s, scan 17.0 s (engineering's run: 19.1 s, 7.4 s) (`4257 findings, 9 errors`); engine errors 9 and
  partial parse 9, as in slices 7 and 8.
  - map 3227/3461, +overlay 3227/3461 (4430 points).
  - 92 over-matches, the same as slice 8: C133's 91 `Minz_Pdo` overrides and the `PDO.PDO`
    class point.
  - The misses are 233 `echo` sites and slice 8's `global $argv;` (Findings 2; Limits 1, 2).
  - Floor `0/0` and `0/0`. `source-sink` map 27, +overlay 27.
- **Cacti**: oracle 74.2 s, scan 35.7 s (engineering's run: 56.7 s, 16.7 s) (`7734 findings, 0 errors`); engine errors 0, partial
  parse 0.
  - map 7520/7522, +overlay 7521/7522.
  - The misses and the over-matches (map 2, +overlay 3) are slice 8's.
  - Floor `0/0` and `0/0`. `source-sink` map 230, +overlay 230.

- recall: freshrss map 3227/3461 93.2%
- recall: freshrss +overlay 3227/3461 93.2%
- recall: cacti map 7520/7522 100.0%
- recall: cacti +overlay 7521/7522 100.0%
- time: oracle freshrss 26.0 s, oracle cacti 74.2 s, scan freshrss 17.0 s, scan cacti 35.7 s, regress 160.37 s, load 18.24/11.70/8.45

No value is over half its limit (`ORACLE_SECONDS` 1,800; `SCAN_SECONDS` 1,800; Cacti's
`SCAN_SECONDS_cacti` 3,600), so no time watch is opened. Both +overlay lines are at or above
90.0%, so no recall watch is opened (C103). FreshRSS fell from 99.8% because group 9 added
3,029 oracle sites, 2,492 of them `echo` (Findings 2).

### The print-only count (C121, C42, C96)

A print-only function is a +overlay `source-sink` function whose sinks are all
`language.echo` or `language.print` (the witness's block, run here).

- print-only: freshrss 5 functions
- print-only: cacti 80 functions

Census-3 (`evidence/census-3.md`, a text proxy run before any classification) estimated 9 and
118. `output-9/census-diff.py` re-runs census-3's `ss3.py` logic unchanged, listing scopes
instead of counting them. It reproduces 9 and 118, and compares them scope by scope with the
measured lists (`output-9/census-diff.out`):

- **FreshRSS: 4 in both.**
  - 5 are census-only:
    - `app/layout/layout.phtml` is in `source-sink`, but with a sink the census did not count,
      `standard.call_user_func` (slice 8's judgement call 10), so it is not print-only.
    - `app/install.php`'s `printStep0` and `printStep3`, and `app/views/index/global.phtml`,
      are not in `source-sink`: they sit in partially parsed files, whose `<?=` sites give no
      point (Limits 1).
    - `tests/cli/cli-parser-test.php` is not in `source-sink`: a test file, which `feed.py`
      sets apart.
  - 1 is measured-only: `cli/health.php`. Census counted its `curl_exec(` as a sink, and its
    `getopt` is no census source.
- **Cacti: 71 in both.**
  - 47 are census-only. As FreshRSS's `layout.phtml`, each is in `source-sink`, but with a sink
    the census did not count:
    `call_user_func_array` in 41 (the script-server template; slice 8's judgement call 10)
    and `printf` in 6.
  - 9 are measured-only. Census counted an `exec(`, `shell_exec(`, `fopen(` or
    `file_put_contents(` as a sink, or an `include`/`Require` in a string, in their scope.
    Two of them (`cli/splice_rrd.php`'s `createRRDFileFromXML`, `scripts/sql.php`) had no
    census source either; their sources are exec outputs:
    - the map labels the exec family's output as source/ipc;
    - `fopen` and `file_put_contents` are group 10, unreviewed.

So the measured lists are smaller where real non-print sinks join (`call_user_func_array`,
`printf`), and the proxy's name list differs from the map's labels in both directions.

## Reads

Every +overlay `source-sink` function that no earlier `slice-*.md` read (C105): **171**,
FreshRSS 22 and Cacti 149. The +overlay lists are 27 and 230; slice 8 read 5 and 81.

- The 171 are listed in `output-9/new-functions.tsv`, keyed as the witness's reads check keys
  them: `"\(.file):\(.function_line)"` and `.function` from
  `scan-results/php-map/regress/<corpus>/source-sink-overlay.jsonl`.
- Each was read at every point line and, where a value reaches a sink, back to where it is
  set. A scratch script printed each function's point lines with their source text.
- The 73 command-line functions among Cacti's 149 (`cli/` 50, the CLI pollers 10,
  `scripts/query_*` 7, `install/cli_*` 2, `cactid.php`, `snmpagent_persist.php`,
  `scripts/aruba_instant_wlan_client.php` and `scripts/sql.php` 1 each; counted from
  `output-9/new-functions.tsv` by path after qa) were checked by `grep`: 72 include
  `include/cli_check.php`, whose `cli_only.php` refuses any other SAPI, and
  `install/cli_test.php` has its own SAPI check (lines 27-28); `cli/splice_rrd.php` includes it twice. Each read cites
  the print line that echoes an argument.
- A print-only function's read starts `print-only:` and says whether the printed value is
  escaped for its context (C121). FreshRSS has 5: 4 web, escaped or server-set, and 1 CLI
  file whose echo is a literal. Cacti has 80: 65 terminal outputs, where HTML escaping does
  not apply, and 15 web, each escaped, filtered or literal for its context. The stored or
  server values printed unescaped are named in the reads (Findings 3).

- read: freshrss app/Controllers/indexController.php:259 rssAction — `$_SERVER['QUERY_STRING']` goes through `htmlspecialchars(..., ENT_COMPAT)` into the view's `rss_url`; the only sink is a literal `Content-Type: application/rss+xml` header, labelled sink/redirect with no `Location` (judgement call 2's cost). No flow
- read: freshrss app/install.php:1 <file> — installer: literal headers (403, CSP, `Referrer-Policy`) and literal `Location: index.php` redirects; `$_GET['step']` is cast to int, `$_POST['type']` is stored in the session (line 26). No source reaches a header. The file parses partially, so its 103 `<?=` sites get no point (Findings 2)
- read: freshrss app/install.php:201 saveStep3 — installer step 3: the remote-user headers in `$_SERVER` only decide whether the connection's IP is added to `trusted_sources`; the redirect is a literal `Location: index.php?step=…` header. No flow
- read: freshrss app/install.php:56 saveLanguage — `$_POST['language']` is stored in the session; the redirect is a literal `Location`. No source reaches a header
- read: freshrss app/install.php:70 saveStep1 — `$_POST` flags are compared with `'1'`; the configuration is copied into the session; the redirect is a literal `Location`. No flow
- read: freshrss app/views/configure/system.phtml:1 <file> — print-only: `getenv('INTERNAL_HOST_ALLOWLIST')` is escaped by `Minz_Helper::htmlspecialchars_utf8` before the echo at 85; the configured allowlist was stored escaped, through `paramTextToArrayNull` without `plaintext` (`configureController.php:728`, `lib/Minz/Request.php:186`). Escaped for its HTML context
- read: freshrss app/views/entry/bookmark.phtml:1 <file> — the string-keyed `$_GET` params go into `Minz_Url::display`, which `urlencode`s keys and values (`lib/Minz/Url.php:106`) and HTML-escapes the URL (55); with `&amp;` turned back into `&`, the URL is `json_encode`d into the echo under a literal `Content-Type: application/json` header. JSON in a JSON response: escaped for its context
- read: freshrss app/views/helpers/logs_pagination.phtml:1 <file> — print-only: the string-keyed `$_GET` params go through `Minz_Url::display` (`urlencode` per key and value, then `htmlspecialchars_utf8`) into `href` attributes. Escaped for the attribute
- read: freshrss app/views/index/about.phtml:1 <file> — print-only: inside an admin-only block (`hasAccess('admin')`, line 20), line 46 echoes `$_SERVER['SERVER_SOFTWARE']` unescaped, a value the web server sets, not the client; line 50 echoes the `User-Agent` through `htmlspecialchars(..., ENT_NOQUOTES)` in element text, enough for that context; line 67 echoes the system config's `environment` unescaped, only when it is not `production`
- read: freshrss cli/health.php:1 <file> — print-only: CLI health check: a non-CLI SAPI gets a literal echo and `die(3)` (lines 5-8); `getopt` `--url` goes to `curl_init` and only into STDERR messages through `fwrite` (no point). The echo is a literal. No flow
- read: freshrss lib/http-conditional.php:200 httpConditionalRefresh — `print_r($_SESSION, true)` and `QUERY_STRING` feed the `md5` of an ETag (judgement call 3's cost: the return form is a string, not output); the `Last-Modified`/`Etag` headers carry `gmdate` and the hash. No request value reaches a header unhashed
- read: freshrss lib/http-conditional.php:82 httpConditional — as `httpConditionalRefresh`: `QUERY_STRING` and `print_r($_SESSION, true)` go into the ETag's `md5` (judgement call 3's cost); the conditional headers carry dates and the hash; `HTTP_IF_*` request headers are only compared. No request value reaches a header unhashed
- read: freshrss p/api/fever.php:1 <file> — `$_REQUEST['refresh']` is only tested with `isset`; the echo prints `$handler->wrap(...)`, a `json_encode` (line 316), under a literal `Content-Type: application/json` header. JSON in a JSON response: escaped for its context
- read: freshrss p/api/fever.php:38 debugInfo — headers, `$_SERVER`, `$_GET`, `$_POST`, `$_COOKIE` and the body pass through `sensitive_log` and are returned by `print_r($log, true)` to `Minz_Log::debug` (line 26). Nothing is output (judgement call 3's cost)
- read: freshrss p/api/greader.php:1096 parse — the API router: four literal CORS headers (1097-1100) and literal status lines, labelled sink/redirect with no `Location` (judgement call 2's cost); request values pick the handler and its arguments. No request value reaches a header
- read: freshrss p/api/greader.php:784 streamContentsItemsIds — print-only: `$_GET['client']` is compared with `'newsplus'`; the echo prints `json_encode($response, JSON_OPTIONS)`. JSON for the API's JSON response: escaped for its context
- read: freshrss p/api/greader.php:97 debugInfo — as fever's `debugInfo`: request headers, superglobals and the body through `sensitive_log`, returned by `print_r($log, true)` to `Minz_Log::debug` callers (127-168). Nothing is output (judgement call 3's cost)
- read: freshrss p/api/misc.php:1 <file> — `$_GET['ext']` or `PATH_INFO` names an extension that must be a key of `extensions_enabled` (line 55) before `callHookUnique`; every header is a literal status or `Content-Type` line (judgement call 2's cost: no `Location`). No request value reaches a header or the output here
- read: freshrss p/api/pshb.php:1 <file> — WebSub callback under literal `text/plain`, sandbox-CSP headers (8-10): `$_GET['k']` must be hex (`ctype_xdigit`, 23); `exit($_REQUEST['hub_challenge'] ?? '')` at 34, 83 and 89 prints the request value unescaped, as text/plain with `nosniff`. That print side of `exit` is unlabelled (judgement call 12), so the function is here for its literal headers only (judgement call 2's cost)
- read: freshrss p/api/query.php:1 <file> — shared user-query feed: `t` must be alphanumeric, `f` one of six formats, `user` a valid name; every header is literal or the admin's `csp.frame-ancestors` (judgement call 2's cost: no `Location`). `die('Invalid token `t`!' . $token)` at 15 prints the refused request value, under a literal `text/plain` header; `die`'s print side is unlabelled (judgement call 12). The map's source is `REQUEST_METHOD`, compared with `OPTIONS`
- read: freshrss p/ext.php:1 <file> — `urldecode($_GET['f'])`: its extension must have a MIME type, `..` and a leading `/` or `\` are refused (85), and the path from `realpath` must lie in an extension's `static/` directory (`is_valid_path_extension`, 24-49) before `readfile($absolute_filename)` (116). `$file_name` goes unescaped into `Content-Disposition: inline; filename='{$file_name}'` (102): `header()` refuses CR/LF (output-9/probe.out), but a `'` in the name ends the quoted filename early
- read: freshrss p/f.php:1 <file> — favicon server: `$_GET['h']` must match `[A-Za-z0-9_-]{1,11}`, else `'0'` (30-32), before it names `FAVICONS_DIR . $id . '.ico'` for `readfile` and the `Content-Disposition` filename. Allowlisted for both
- read: cacti aggregate_graphs.php:1020 graph_edit — `HTTP_REFERER` goes through `validate_redirect_url` (off-host, scheme, CR/LF and `..` refused, then `sanitize_uri`) into the session and the 1099 `Location`; the prints escape request values (`htmle` on the tab URL and names, `html_escape_attr` on the image URL, `(int)` on ids, `json_encode` on strings in script). No unescaped request value printed
- read: cacti aggregate_graphs.php:119 form_save — `$_POST` goes to `aggregate_validate_graph_params`/`_items`; the redirects are fixed relative pages with `gfrv('id')` (int-validated) or `gnrv('local_graph_id')` appended to the query string. `header()` refuses CR/LF (output-9/probe.out), so at most extra parameters on a same-site URL
- read: cacti aggregate_graphs.php:711 form_actions — `$_POST` is walked for `chk_<id>` keys (digits only by the regex); the redirects are literal or append `gfrv('local_graph_id')`, int-validated (759, 766). No request value reaches a header unfiltered
- read: cacti aggregate_templates.php:284 aggregate_form_actions — `$_POST` is walked for `chk_<id>` keys, each through `input_validate_input_number`; the redirect is a literal `Location: aggregate_templates.php`. No flow
- read: cacti aggregate_templates.php:68 aggregate_form_save — `$_POST` goes to the aggregate validators; the redirects append `gnrv('id')`, unfiltered in this function, to a fixed relative page's query string. `header()` refuses CR/LF (output-9/probe.out): at most extra parameters on a same-site URL
- read: cacti auth_2fa.php:1 <file> — the `<session>_otp` cookie is split and checked with `hash_equals` against an HMAC over the user name, time and `HTTP_USER_AGENT`; the prints are translations and `$message`, a literal translation (128). Print side escaped or literal; the header is a literal `Location: logout.php`
- read: cacti auth_changepassword.php:1 <file> — read; finding withheld pending disclosure.
- read: cacti auth_login.php:1 <file> — print-only: `HTTP_USER_AGENT` is stored in the session (217); the prints escape the user name (`htmle`, 301) and realm names (332); `$_COOKIE['cacti_remembers']` only picks `checked`; 365 prints the SSO provider's `realm` from the database unescaped in an attribute and URL, a stored admin value. No request value printed unescaped
- read: cacti auth_profile.php:145 auth_profile_require_post — print-only: `REQUEST_METHOD` compared with `POST`; the print is a literal `json_encode` of a 405 status. No flow
- read: cacti auth_profile.php:319 settings — print-only: `HTTP_REFERER` goes through `validate_redirect_url`; the print at 452 is the code's own tab names. Nothing request-derived is printed, so there is nothing to escape
- read: cacti auth_profile.php:526 settings_2fa — print-only: `HTTP_REFERER` is stored raw in `$_SESSION['profile_referer']` (537-546), not printed here; the prints are literal translations and a boolean. Nothing request-derived is printed
- read: cacti automation_devices.php:87 form_actions — `$_POST` is walked for `chk_<id>` keys, each through `input_validate_input_number`; the redirect is a literal `Location: automation_devices.php`. No flow
- read: cacti automation_graph_rules.php:398 automation_graph_rules_form_actions — read; finding withheld pending disclosure.
- read: cacti automation_networks.php:222 form_save — `$_POST` goes to `api_networks_save`; the redirect appends the saved id or `gnrv('id')` to a fixed relative page. `header()` refuses CR/LF (output-9/probe.out)
- read: cacti automation_networks.php:364 form_actions — read; finding withheld pending disclosure.
- read: cacti automation_snmp.php:343 form_actions — read; finding withheld pending disclosure.
- read: cacti automation_templates.php:574 form_actions — read; finding withheld pending disclosure.
- read: cacti automation_tree_rules.php:412 automation_tree_rules_form_actions — read; finding withheld pending disclosure.
- read: cacti cactid.php:244 get_options — print-only: CLI daemon option parser (`cli_check.php`): argv and `getopt`; the print echoes a bad option back to the terminal (281). Terminal output, not HTML
- read: cacti cdef.php:212 form_actions — `$_POST` is walked for `chk_<id>` keys, each through `input_validate_input_number`; the names listed go through `htmle`; the redirect is a literal `Location: cdef.php`. No flow
- read: cacti cli/add_data_query.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (148 `ERROR: Invalid Argument: ($arg)`). Terminal output, not HTML: no escaping applies
- read: cacti cli/add_datasource.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (88 `ERROR: Invalid Parameter $parameter`). Terminal output, not HTML: no escaping applies
- read: cacti cli/add_device.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (238 `ERROR: Invalid Availability Parameter: ($value)`). Terminal output, not HTML: no escaping applies
- read: cacti cli/add_graph_template.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (104 `ERROR: Invalid Argument: ($arg)`). Terminal output, not HTML: no escaping applies
- read: cacti cli/add_graphs.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (305 `ERROR: Invalid Argument: ($arg)`). Terminal output, not HTML: no escaping applies
- read: cacti cli/add_group.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (106 `ERROR: Invalid Argument: ($arg)`). Terminal output, not HTML: no escaping applies
- read: cacti cli/add_group_perms.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (80 `ERROR: Invalid Item Type: ($value)`). Terminal output, not HTML: no escaping applies
- read: cacti cli/add_perms.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (77 `ERROR: Invalid Item Type: ($value)`). Terminal output, not HTML: no escaping applies
- read: cacti cli/add_tree.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (155 `ERROR: Invalid Argument: ($arg)`). Terminal output, not HTML: no escaping applies
- read: cacti cli/analyze_database.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (72 `ERROR: Invalid Parameter $parameter`). Terminal output, not HTML: no escaping applies
- read: cacti cli/apply_automation_rules.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (99 `ERROR: Invalid Parameter $parameter`). Terminal output, not HTML: no escaping applies
- read: cacti cli/audit_database.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (110 `ERROR: Invalid Argument: ($arg)`). Terminal output, not HTML: no escaping applies
- read: cacti cli/audit_graph_template_inputs.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (30 `ERROR: Invalid Parameter $argument`). Terminal output, not HTML: no escaping applies
- read: cacti cli/change_device.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (219 `ERROR: Invalid Availability Parameter: ($value)`). Terminal output, not HTML: no escaping applies
- read: cacti cli/clone_device_template.php:1 <file> — CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (166 `ERROR: Invalid Argument: ($arg)`). Terminal output, not HTML: no escaping applies
- read: cacti cli/convert_tables.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (130 `ERROR: Invalid Parameter $parameter`). Terminal output, not HTML: no escaping applies
- read: cacti cli/copy_user.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (97 `ERROR: Invalid Argument: ($arg)`). Terminal output, not HTML: no escaping applies
- read: cacti cli/fetch_plugins.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (86 `ERROR: Invalid Argument: ($arg)`). Terminal output, not HTML: no escaping applies
- read: cacti cli/fix_mediumint.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (70 `ERROR: Invalid Parameter $parameter`). Terminal output, not HTML: no escaping applies
- read: cacti cli/float_rrdfiles.php:1 <file> — CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (145 `ERROR: Invalid Parameter $parameter`). Terminal output, not HTML: no escaping applies
- read: cacti cli/genkey.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (136 `FATAL: Invalid Argument: ($arg)`). Terminal output, not HTML: no escaping applies
- read: cacti cli/genmanifest.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (91 `ERROR: Invalid Argument: ($arg)`). Terminal output, not HTML: no escaping applies; 189 prints a `json_encode`d key list
- read: cacti cli/host_update_template.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (105 `ERROR: Invalid Parameter $parameter`). Terminal output, not HTML: no escaping applies
- read: cacti cli/import_package.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (128 `ERROR: Invalid Argument: ($arg)`). Terminal output, not HTML: no escaping applies
- read: cacti cli/import_template.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal. The bad-option message at 97 is single-quoted, so it prints a literal `($arg)`, not the option; 136 prints the file name argv gave. Terminal output, not HTML: no escaping applies
- read: cacti cli/input_whitelist.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (85 `ERROR: Invalid Parameter $parameter`). Terminal output, not HTML: no escaping applies
- read: cacti cli/install_cacti.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (194 `ERROR: Invalid Parameter $parameter`). Terminal output, not HTML: no escaping applies
- read: cacti cli/md5sum.php:1 <file> — CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (99 `ERROR: Invalid Argument: (%s)`). Terminal output, not HTML: no escaping applies
- read: cacti cli/migrate_poller.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (105 `ERROR: Invalid Argument: ($arg)`). Terminal output, not HTML: no escaping applies
- read: cacti cli/plugin_manage.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (96 `ERROR: Invalid Argument: ($arg)`). Terminal output, not HTML: no escaping applies
- read: cacti cli/poller_data_sources_reapply_names.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (94 `ERROR: Invalid Parameter $parameter`). Terminal output, not HTML: no escaping applies
- read: cacti cli/poller_graphs_reapply_names.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (84 `ERROR: Invalid Parameter $parameter`). Terminal output, not HTML: no escaping applies
- read: cacti cli/poller_output_empty.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (62 `ERROR: Invalid Parameter $parameter`). Terminal output, not HTML: no escaping applies
- read: cacti cli/poller_reindex_hosts.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (162 `ERROR: Invalid Parameter $parameter`). Terminal output, not HTML: no escaping applies
- read: cacti cli/poller_replicate.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (82 `ERROR: Invalid Parameter $parameter`). Terminal output, not HTML: no escaping applies
- read: cacti cli/rebuild_poller_cache.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (154 `ERROR: Invalid Parameter $parameter`). Terminal output, not HTML: no escaping applies
- read: cacti cli/refresh_csrf.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (58 `ERROR: Invalid Parameter $parameter`). Terminal output, not HTML: no escaping applies
- read: cacti cli/remove_device.php:1 <file> — CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (110 `ERROR: Invalid Argument: ($arg)`). Terminal output, not HTML: no escaping applies; `printf` lists device ids, host names and descriptions (190)
- read: cacti cli/remove_graphs.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (186 `ERROR: Invalid Argument: ($arg)`). Terminal output, not HTML: no escaping applies
- read: cacti cli/removespikes.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (172 `ERROR: Invalid Parameter $parameter`). Terminal output, not HTML: no escaping applies
- read: cacti cli/reorder_data_query.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (87 `ERROR: Invalid Parameter $parameter`). Terminal output, not HTML: no escaping applies
- read: cacti cli/repair_database.php:1 <file> — CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (99 `ERROR: Invalid Parameter $parameter`). Terminal output, not HTML: no escaping applies
- read: cacti cli/repair_graphs.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (110 `ERROR: Invalid Parameter $parameter`). Terminal output, not HTML: no escaping applies
- read: cacti cli/repair_templates.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (70 `ERROR: Invalid Parameter $parameter`). Terminal output, not HTML: no escaping applies
- read: cacti cli/rrdresize.php:1 <file> — CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (136 `ERROR: Invalid Argument: ($arg)`). Terminal output, not HTML: no escaping applies; `print_r($rra_timespans)` at 750 is a debug dump
- read: cacti cli/show_perms.php:1 <file> — CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (74 `ERROR: Invalid Argument: ($arg)`). Terminal output, not HTML: no escaping applies
- read: cacti cli/splice_rrd.php:917 createRRDFileFromXML — print-only: CLI (`cli_check.php`): `exec` of the `rrdtool restore` command; its output lines are printed as warnings (933) with the file names (921-930). Exec source/ipc printed to the terminal (slice 8 judgement call 4). Terminal output, not HTML: no escaping applies
- read: cacti cli/sqltable_to_php.php:1 <file> — print-only: CLI (`cli_check.php`): argv names a table; prints the PHP that `sqltable_to_php` generates from its schema (87), and a literal error (82). Terminal output, not HTML
- read: cacti cli/structure_rra_paths.php:1 <file> — CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (85 `ERROR: Invalid Argument: ($arg)`). Terminal output, not HTML: no escaping applies
- read: cacti cli/version.php:1 <file> — CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (76 `ERROR: Invalid Argument: (%s)`). Terminal output, not HTML: no escaping applies; `printf` lists setting names and values (92, 106)
- read: cacti color.php:128 form_actions — `$_POST` `chk_<id>` keys, each through `input_validate_input_number`; literal `Location: color.php`. No flow
- read: cacti color.php:73 form_save — the uploaded `$_FILES['import_file']['tmp_name']` is read with `file()` as CSV; the redirects are literal or append the saved id or `gnrv('id')`. No upload value reaches a header
- read: cacti color_templates.php:266 form_actions — `$_POST` `chk_<id>` keys, each through `input_validate_input_number`; literal `Location: color_templates.php`. No flow
- read: cacti data_debug.php:230 form_actions — `$_POST` `chk_<id>` keys, each through `input_validate_input_number`; literal `Location: data_debug.php?debug=…` redirects. No flow
- read: cacti data_input.php:199 form_actions — `$_POST` `chk_<id>` keys, each through `input_validate_input_number`; literal `Location: data_input.php`. No flow
- read: cacti data_input.php:372 field_edit — `$_REQUEST` fills the form's defaults through `inject_form_variables` (482), rendered by Cacti's form helpers; the redirect appends `gfrv('data_input_id')`, int-validated. No flow
- read: cacti data_queries.php:118 form_save — `$_POST` goes to `api_data_query_errors` and a `dsdt_<n>_<n>_check` key loop; the redirects append saved ids or `grv('id')`/`grv('snmp_query_id')` to fixed relative pages. `header()` refuses CR/LF (output-9/probe.out)
- read: cacti data_queries.php:330 form_actions — `$_POST` `chk_<id>` keys, each through `input_validate_input_number`; literal `Location: data_queries.php`. No flow
- read: cacti data_queries.php:619 data_query_item_edit — print-only: `$_REQUEST` fills form defaults through `inject_form_variables` (652); the prints escape stored names and values (`htmle`, `html_escape_url`, `(int)`), but 728 prints `data_source_name` unescaped, a stored value `data_templates.php:141` limits to `^[a-zA-Z0-9_]{1,19}$`. No request value printed
- read: cacti data_source_profiles.php:696 form_actions — read; finding withheld pending disclosure.
- read: cacti data_sources.php:405 form_actions — `$_POST` `chk_<id>` keys, each through `input_validate_input_number`; literal `Location: data_sources.php`. No flow
- read: cacti data_templates.php:382 form_actions — `$_POST` `chk_<id>` keys, each through `input_validate_input_number`; literal `Location: data_templates.php`. No flow
- read: cacti data_templates.php:655 template_edit — print-only: `$_REQUEST` fills form defaults through `inject_form_variables` (733); the prints escape names and URLs (`htmle`, `htmlspecialchars`), `$class`/`$disable` are the code's own CSS words, and the `<?=` lines are translations through `__esc` or `__`. No request value printed
- read: cacti gprint_presets.php:96 form_actions — `$_POST` `chk_<id>` keys, each through `input_validate_input_number`; literal `Location: gprint_presets.php`. No flow
- read: cacti graph_realtime.php:1 <file> — `gfrv` int-validates `local_graph_id`, `size` and `ds_step` (38-40) before they are printed (445, 454, 458) or put into the `shell_exec` command, where the binary and paths are escaped and the numbers cast (219-226). The `shell_exec` is the ipc source; its output is not read. The prints are translations, ints, `json_encode` and the base64 of the cached PNG
- read: cacti graph_templates.php:1137 form_actions — `$_POST` `chk_<id>` keys, each through `input_validate_input_number`; literal `Location: graph_templates.php`. No flow
- read: cacti graph_templates.php:1824 input_edit — print-only: `$_REQUEST` fills form defaults (1855); the label printed at 1914 is built from `__esc` and `htmle` of code tables. Escaped; no request value printed
- read: cacti graphs.php:1413 form_actions — `$_POST` goes to `aggregate_validate_graph_items` and a `chk_<id>` loop; the redirects are literal or append `$local_graph_id`, an aggregate id the code created. No request value reaches a header unfiltered
- read: cacti graphs_new.php:120 form_save — `$_POST` is copied whole into `$form_data`, stored with `cacti_js_encode` (`JSON_HEX_TAG|AMP|APOS|QUOT`, line 153); the redirects append `$host_id` or `gfrv('host_id')`. No flow to output here
- read: cacti graphs_new.php:195 host_new_graphs_save — print-only: on an error the session's `cacti_js_encode`d form data (`graphs_new.php:153`) is printed into a `<script>` (293). Escaped for script context by the hex flags
- read: cacti graphs_new.php:460 graphs — print-only: `HTTP_REFERER` goes through `validate_redirect_url` into `returnto` (1031); the query rows print through `filter_value`, which `htmle`s before highlighting `grv('filter')` (`lib/functions.php:264`); `$nav` and `$script` are built by Cacti helpers. No request value printed unescaped found
- read: cacti host.php:332 form_actions — `$_POST` goes to `api_device_change_options` and a `chk_<id>` loop; literal `Location: host.php`. No flow
- read: cacti host_templates.php:202 form_actions — the two export branches print `$selected_items` from `sanitize_unserialize_selected_items` into a `<script>`; the redirects are literal. No flow found
- read: cacti include/auth.php:1 <file> — `HTTP_USER_AGENT` is stored in the session (90, 135, 195); `HTTP_REFERER` goes through `validate_redirect_url` into a `Location` (79, also `rawurlencode`d) and into `$goBack`'s `href` (353), where `sanitize_uri` has dropped quotes and angle brackets (`lib/functions.php:5918`). The other prints are translations and `json_encode`
- read: cacti include/csrf.php:456 csrf_require_post — `REQUEST_METHOD` compared with `POST`; the only sink is the literal `Allow: POST` header, labelled sink/redirect with no `Location` (judgement call 2's cost). No flow
- read: cacti include/global_session.php:1 <file> — print-only: `REQUEST_URI` and `SCRIPT_NAME` set the refresh page through `sanitize_uri` (66-83); the script variables print `gfrv('action', regexp [-a-zA-Z0-9_\s])`, the sanitized page, config values and the CSRF token. Request-derived values are filtered for the JavaScript string context
- read: cacti include/views/index.php:1 <file> — `SCRIPT_FILENAME` is compared through `realpath` with this file to refuse direct access; the redirect is the literal `Location:../index.php`. No flow
- read: cacti install/cli_check.php:1 <file> — print-only: CLI (`include/cli_check.php`): `strtolower($argv[1])` picks which extension list to print, each as `json_encode`. Terminal output, not HTML
- read: cacti install/cli_test.php:1 <file> — print-only: CLI only (`php_sapi_name() != 'cli'` dies, line 28): prints `intval($argv[1])` squared, an int. Terminal output; no flow
- read: cacti install/install.php:1 <file> — print-only: `SERVER_SOFTWARE` only picks an Apache hint; the prints are translations, `html_escape_attr` of the locale, and helper output. No request value printed
- read: cacti install/step_json.php:1 <file> — `REQUEST_METHOD` must be `POST`, else a literal 405 JSON; the headers are literal `Allow`/`Content-Type`/`Cache-Control`/`nosniff` and the length; `print $json` prints the installer's `json_encode`d response. JSON for JSON
- read: cacti lib/auth.php:4720 auth_login_redirect — `REDIRECT_URL`, `HTTP_REFERER` or `REQUEST_URI` become the post-login target, then `validate_redirect_url($referer)` (4787) drops off-host, scheme-carrying, CR/LF and `..` targets before the 4790 `Location`; the other redirects are literal. The redirect is filtered
- read: cacti lib/csp_report_endpoint.php:1 <file> — `CONTENT_TYPE` and the `php://input` body go to the report parser; `print $result['reason']` prints one of six literal reasons (91-132) under a literal `text/plain` header. No request value printed
- read: cacti lib/functions.php:1698 cacti_log — print-only: the logger prints the log message to stdout only when `$_SERVER['argv'][0]` is set, a CLI caller (1848-1849), and the recursion warning (1715-1716). Terminal output, not HTML
- read: cacti lib/html_form.php:2053 form_save_buttons — print-only: with no cancel URL given, `parse_url(HTTP_REFERER)`'s path becomes it (2060-2062) and is `htmle`d into a JavaScript string inside an `onClick`/`onclick` attribute (2093; 2126 then 2144). That is attribute escaping, not JavaScript escaping: the HTML parser turns `&quot;` back into a quote before the script runs. A browser percent-encodes a double quote in a path, and a cross-origin referrer is cut to its origin by default, so not followed further. Button ids and the form id are callers' code
- read: cacti lib/html_graph.php:605 html_graph_new_graphs — `basename(HTTP_REFERER)` becomes `returnto` (646), printed by `form_save_button` through `htmle(sanitize_uri(...))` (`lib/html_form.php:2006`); the redirect is `$page . '?host_id=' . $host_id`, a literal page and an `int`. Filtered
- read: cacti lib/html_reports.php:257 reports_form_save — `$_POST` is copied to `$post`; the redirects are `get_reports_page()` (the literal `reports.php`), `reports_redirect_url`, which casts the id with `(int)` (2046), and `gnrv('report_id')`/`gnrv('id')` appended to a fixed page's query. `header()` refuses CR/LF (output-9/probe.out)
- read: cacti lib/html_reports.php:438 reports_form_actions — `$_POST` `chk_<type>_<id>` keys, the type checked against `reports`/`reportit`; the redirect is `get_reports_page()`, the literal `reports.php`. No flow
- read: cacti lib/html_tree.php:1999 html_tree_get_content — `REQUEST_URI` goes through `sanitize_uri` (quotes, angle brackets and parentheses dropped) into the `refreshPage` JavaScript string (2026); the other prints are numbers; the redirects are literal. Filtered for the string context
- read: cacti lib/html_validate.php:119 die_html_input_error — print-only: the variable and value are `htmle`d on the web (`trim` on the CLI) before the message is printed (136, 154); `$_REQUEST` is `json_encode`d into a backtrace log line only. Escaped for HTML
- read: cacti lib/rrd.php:2420 rrdtool_function_graph — print-only: `getenv('LANG')` is saved and restored around rrdtool; the prints are the `htmle`d command line and its length (3771-3775). Escaped for HTML; no flow
- read: cacti links.php:170 form_actions — `$_POST` `chk_<id>` keys, each through `input_validate_input_number`; literal `Location: links.php`. No flow
- read: cacti login_providers.php:113 form_actions — `$_POST` `chk_<id>` keys, each through `input_validate_input_number`; literal `Location: login_providers.php`. No flow
- read: cacti login_sso.php:1 <file> — `filter_input` reads `action`, `realm` (`FILTER_VALIDATE_INT`) and the SAML POST fields for the SSO flow; the headers are literal status and `text/xml` lines, and the print is the provider's own SP metadata. No request value printed
- read: cacti managers.php:754 form_actions — `$_POST` `chk_` keys are split into MIB and name, both `htmle`d into the list (878); the redirects are literal or append `gnrv('id')` after `gfrv('id')` validated it (780). No flow
- read: cacti package_import.php:101 form_actions — `chk_file_` keys are base64 JSON naming package files; every listed field is `htmle`d (275-325); the redirects are literal or append `$package_location = gfrv('package_location')` (116). Escaped; the files the keys name feed the import, outside this slice's sinks
- read: cacti package_import.php:482 form_save — the upload's `tmp_name` is the package to read; `chk_file_` keys (base64 JSON) pick the files to import (540-560), outside this slice's sinks; the redirects are literal. No flow into a header
- read: cacti permission_denied.php:1 <file> — print-only: `HTTP_REFERER` goes through `validate_redirect_url` into `$goBack`'s `href` (30-31), where `sanitize_uri` has dropped quotes and angle brackets; printed at 47. Filtered for the attribute
- read: cacti poller.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (143 `ERROR: Invalid Argument: ($arg)`). Terminal output, not HTML: no escaping applies
- read: cacti poller_automation.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (210 `ERROR: Invalid Parameter $parameter`). Terminal output, not HTML: no escaping applies
- read: cacti poller_boost.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (123 `ERROR: Invalid Parameter $parameter`). Terminal output, not HTML: no escaping applies
- read: cacti poller_commands.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (116 `ERROR: Invalid Argument: ($arg)`). Terminal output, not HTML: no escaping applies
- read: cacti poller_dsstats.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (116 `ERROR: Invalid Parameter $parameter`). Terminal output, not HTML: no escaping applies
- read: cacti poller_maintenance.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (89 `ERROR: Invalid Parameter $parameter`). Terminal output, not HTML: no escaping applies
- read: cacti poller_recovery.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (197 `ERROR: Invalid Parameter $parameter`). Terminal output, not HTML: no escaping applies
- read: cacti poller_reports.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (93 `ERROR: Invalid Parameter $parameter`). Terminal output, not HTML: no escaping applies
- read: cacti poller_rrdcheck.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (104 `ERROR: Invalid Parameter $parameter`). Terminal output, not HTML: no escaping applies
- read: cacti poller_spikekill.php:1 <file> — print-only: CLI (`cli_check.php`): argv options; the sinks print status and error text to the terminal, a bad option echoed back unescaped (79 `ERROR: Invalid Parameter $parameter`). Terminal output, not HTML: no escaping applies
- read: cacti pollers.php:513 form_actions — `$_POST` `chk_<id>` keys, each through `input_validate_input_number`; literal `Location: pollers.php`. No flow
- read: cacti scripts/aruba_instant_wlan_client.php:1 <file> — print-only: CLI data-query script (`cli_check.php`; `scripts/.htaccess` denies all): argv names the host, command and index (21-30); the prints are `index<delimiter>value` rows of SNMP results for the poller to parse. Terminal output, not HTML
- read: cacti scripts/query_akcp_airflow.php:1 <file> — print-only: CLI data-query script (`cli_check.php`; `scripts/.htaccess` denies all): argv names the host, SNMP credentials and command; the prints are `index<delimiter>value` rows and single SNMP values for the poller to parse. Terminal output, not HTML
- read: cacti scripts/query_akcp_fourtwenty.php:1 <file> — print-only: CLI data-query script (`cli_check.php`; `scripts/.htaccess` denies all): argv names the host, SNMP credentials and command; the prints are `index<delimiter>value` rows and single SNMP values for the poller to parse. Terminal output, not HTML
- read: cacti scripts/query_akcp_humidity.php:1 <file> — print-only: CLI data-query script (`cli_check.php`; `scripts/.htaccess` denies all): argv names the host, SNMP credentials and command; the prints are `index<delimiter>value` rows and single SNMP values for the poller to parse. Terminal output, not HTML
- read: cacti scripts/query_akcp_temperature.php:1 <file> — print-only: CLI data-query script (`cli_check.php`; `scripts/.htaccess` denies all): argv names the host, SNMP credentials and command; the prints are `index<delimiter>value` rows and single SNMP values for the poller to parse. Terminal output, not HTML
- read: cacti scripts/query_baytech_circuits.php:1 <file> — print-only: CLI data-query script (`cli_check.php`; `scripts/.htaccess` denies all): argv names the host, SNMP credentials and command; the prints are `index<delimiter>value` rows and single SNMP values for the poller to parse. Terminal output, not HTML
- read: cacti scripts/query_host_cpu.php:1 <file> — print-only: CLI data-query script (`cli_check.php`; `scripts/.htaccess` denies all): argv names the host, SNMP credentials and command; the prints are `index<delimiter>value` rows and single SNMP values for the poller to parse. Terminal output, not HTML
- read: cacti scripts/query_host_partitions.php:1 <file> — print-only: CLI data-query script (`cli_check.php`; `scripts/.htaccess` denies all): argv names the host, SNMP credentials and command; the prints are `index<delimiter>value` rows and single SNMP values for the poller to parse. Terminal output, not HTML
- read: cacti scripts/sql.php:1 <file> — print-only: CLI script (`cli_check.php`): `mysqladmin` with the database host, user and password through `cacti_escapeshellarg`; prints the output's sixth field or `U` for the poller. Terminal output, not HTML; exec source/ipc only (slice 8 judgement call 4)
- read: cacti sites.php:363 form_actions — `$_POST` `chk_<id>` keys, each through `input_validate_input_number`; literal `Location: sites.php`. No flow
- read: cacti snmpagent_persist.php:194 get_options — print-only: CLI option parser (`cli_check.php`): argv and `getopt`; the print echoes a bad option back to the terminal (231). Terminal output, not HTML
- read: cacti support.php:54 support_lockout — `REQUEST_METHOD` must be `POST`, else a literal `Location: support.php?tab=summary`; the later redirect is the same literal. No flow
- read: cacti templates_import.php:56 form_save — the upload is read from `tmp_name`; `chk_` keys (base64 JSON) give template hashes; the upload's `name` goes into a log line and `raise_message_javascript`, which `json_encode`s it under DOMPurify (`lib/functions.php:1417`); the redirects are literal. No flow into a header
- read: cacti tree.php:683 form_actions — `$_POST` `chk_<id>` keys, each through `input_validate_input_number`; literal `Location: tree.php`. No flow
- read: cacti user_admin.php:1 <file> — `REQUEST_METHOD` must be `POST` for `update_policy`, else a literal `Allow: POST` (judgement call 2's cost); `print $error` prints `secpass_check_pass`'s result only when it is `''` (75-76). No flow
- read: cacti user_admin.php:107 form_actions — `$_POST` permission keys (`chk_<id>` loops, each id through `input_validate_input_number`) feed the permission updates; the redirects append `gnrv('id')` to fixed `user_admin.php?action=user_edit&tab=…` pages. `header()` refuses CR/LF (output-9/probe.out)
- read: cacti user_admin.php:470 form_save — `$_POST` keys matching `section*` are realm grants; the redirects append `gnrv('id')` or the saved id to fixed pages. `header()` refuses CR/LF (output-9/probe.out)
- read: cacti user_group_admin.php:1 <file> — `REQUEST_METHOD` must be `POST` for `update_policy`, else a literal `Allow: POST` header (judgement call 2's cost: no `Location`). No flow
- read: cacti user_group_admin.php:282 form_actions — as `user_admin.php`'s `form_actions`: permission keys, with `gnrv('id')` appended to fixed `user_group_admin.php?action=edit&tab=…` pages. `header()` refuses CR/LF (output-9/probe.out)
- read: cacti user_group_admin.php:514 form_save — `section*` keys are realm grants; the redirects append the group id, `grv('id')` or `gnrv('id')` to fixed pages. `header()` refuses CR/LF (output-9/probe.out)

## Findings

1. **Withheld pending disclosure.** Two findings in six Cacti `form_actions` functions (`docs/BASELINES.md`,
   PHP, lists them), and one in Cacti `auth_changepassword.php`, found by the reads; their notes,
   and the probe that checked one, are kept privately until the project has them.
2. **The engine drops every `echo` point in a file that holds a list with an empty slot, with
   no error.**
   - `output-9/empty-slot/run.sh` runs the generated `rules/php/poi-sink.yaml` on three
     files. Each holds two `echo`s (one in a function, one after the list) and a `print`;
     only `slot.php` also holds a `printf` and an `exec` (`run.out`):
     - `slot.php`, `[$a, , $b] = f();`: the `print`, `printf` and `exec` points, and neither
       `echo`;
     - `lead.php`, a leading slot `[, $b] = f();`: the `print` point, and neither `echo`;
     - `noslot.php`, `[$a, $b] = f();`: both `echo`s (lines 3 and 7) and the `print`.
     - `errors` is empty in all three.
   - FreshRSS's `cli/actualize-user.php:57` holds one, which explains its 2 missed `echo`
     sites (lines 54 and 59). In a scratch copy with line 57 replaced by a comment, the same
     rules give `echo` points at 54 and 59; the unchanged copy gives none.
   - A `grep` of both corpora for `[, $` and `$x, , $` finds one more empty slot in scanned
     code, `p/ext.php:43`, a file with no `echo`.
   - The other 231 of FreshRSS's 233 missed `echo` sites are in 7 of the 9 files the engine
     parses partially (as in slices 7 and 8), each holding `<?=` templates:
     - `app/install.php` 103 and `app/layout/aside_feed.phtml` 58;
     - under `app/views/`: `subscription/index.phtml` 20, `auth/index.phtml` 17,
       `index/global.phtml` 14, `stats/idle.phtml` 12, `helpers/extension/configure.phtml` 7.
     - (A scratch join of the oracle's `echo` sites with `poi.jsonl`'s `echo` points.)
   - Cacti's `echo` (6 sites) and `print` (4,120) recall is 100%.
3. **No other print-only function prints request input unescaped for its context.**
   - Values printed unescaped are a server's or stored:
     - FreshRSS `about.phtml:46` prints `SERVER_SOFTWARE`, in an admin-only block.
     - Cacti `auth_login.php:365` prints an SSO provider's realm.
     - Cacti `data_queries.php:728` prints a data source name, limited to
       `^[a-zA-Z0-9_]{1,19}$`.
   - One is attribute-escaped where JavaScript escaping is needed: Cacti
     `lib/html_form.php:2093` and `:2144` put the referrer's path, `htmle`d, into a JavaScript
     string in an `onclick` attribute. The HTML parser decodes `&quot;` before the script
     runs. Not followed further: browsers percent-encode a double quote in a path, and a
     cross-origin referrer is cut to its origin by default.
   - Request input printed through `exit`/`die` has no point (judgement call 12):
     - FreshRSS `p/api/pshb.php:34`, `:83` and `:89` print `$_REQUEST['hub_challenge']`;
     - `p/api/query.php:15` prints a refused token.
     - Both are under a literal `text/plain` header.
4. **`header`'s redirect label puts functions in `source-sink` that hold no redirect.**
   - Of the 171 new functions, 50 are there through `header` alone: FreshRSS 9, Cacti 41
     (`output-9/header-only.out`).
   - 7 of them hold no `header` line naming `Location`:
     - FreshRSS: `rssAction`, greader's `parse`, `misc.php`, `pshb.php` and `query.php`;
     - Cacti: `csrf_require_post` and `user_group_admin.php`'s `<file>`.
   - The other 43 hold a `Location` redirect. Each target is a fixed page of the program, but
     `lib/auth.php`'s `auth_login_redirect`, whose target is the referrer after
     `validate_redirect_url` (4787). Where a request value is appended to a fixed page, it
     lands in the query string, and `header()` refuses CR/LF (`output-9/probe.out`).
     (Checked by a scratch script over each header-only function's `Location` lines.)
5. **Group 9's labels reach the corpora unevenly.** 16 of the 25 mapped ids have oracle sites
   on either corpus (`php.recall-overlay.txt`'s `oracle` column).
   - The 9 with none: `debug_print_backtrace`, `debug_zval_dump`, `var_dump`, `fpassthru`,
     `highlight_file`, `show_source`, `highlight_string`, `htmlentities`, `setrawcookie`.
   - The largest: Cacti's `print` 4,120 and `header` 553; FreshRSS's `echo` 2,492 and
     `header` 176.

### Judgement calls

Each is kept as classified until the user confirms it (C120's per-slice confirmation, as Express
C95-C98). The cost names what a query loses or gains.

1. **`echo`, `print`, `printf`, `vprintf` and the dumps are sink/html-render under every SAPI.**
   - Under a web SAPI (fpm, apache2handler, cgi) they write the response body unescaped, as Go's
     `ResponseWriter.Write` (go.yaml L776).
   - Under the CLI they write stdout. There Go's `fmt.Printf` (go.yaml L417), Python's
     `print` (python.yaml L266) and `pprint.pprint` (L1666) are log-write. A PHP call does not
     say which SAPI runs it, and no form can read that.
   - Cost: every CLI print is an html-render point. 65 of Cacti's 80 print-only functions are
     command-line scripts writing to a terminal (Reads), so `source ∩ html-render` lists argv
     echoed to a terminal, and a `log-write` query finds no PHP stdout.
2. **`header` is config/header and sink/redirect, whatever the header. The redirect label departs
   from every general header setter the other maps label.**
   - `header('Location: …')` is PHP's only redirect, sent with a 302 unless a 201 or 3xx status
     is set. No form can read the header name.
   - The precedent it breaks. A general header setter through which `Location` is set is
     config/header only in every earlier map:
     - Node `http.ServerResponse.setHeader` (javascript.yaml L688) and `writeHead` (L692),
       whose notes say "CORS, CSP, cache, cookie and Location headers are set through it";
     - Express `Response.set` (javascript-ext-express.yaml L141) and `Response.header` (L132),
       with the same words;
     - Python `http.server.BaseHTTPRequestHandler.send_header` (python.yaml L910) and
       `wsgiref.handlers.BaseHandler.start_response` (L2427);
     - Java `HttpExchange.getResponseHeaders` (java.yaml L76).
   - Only calls that do nothing but redirect are sink/redirect: Go `net/http.Redirect` and
     `RedirectHandler` (go.yaml L742-743), Express `location` and `redirect`
     (javascript-ext-express.yaml L135-136). Node core has no redirect call either, and has no
     redirect label; Python and Java have none (`grep -c 'facet: redirect'`: 0 in each).
   - The alternative is config/header only, as Node, Python and Java. PHP would then have no
     redirect point at all.
   - Cost of the label as classified:
     - every `Content-Type`, CORS, CSP or `Allow` header is a redirect point: 165 of
       FreshRSS's 176 header lines and 85 of Cacti's 553 name no `Location`
       (`output-9/counts.out`, oracle site lines with test files);
     - 50 of the 171 new `source-sink` functions are listed through `header` alone, FreshRSS 9
       and Cacti 41, 7 of them with no `Location` line (Findings 4).
   - Cost of the alternative: `source ∩ redirect` finds nothing in PHP, as it finds nothing for
     Node core, Python and Java today, although 468 of Cacti's 553 header lines and 11 of
     FreshRSS's 176 are `Location` redirects. Cacti's `auth_login_redirect` (`lib/auth.php`),
     which redirects to the referrer, would be found only as config/header.
   - The `header` entry's redirect note in `maps/php.yaml` names the same departure.
   - A `Set-Cookie` set through `header` is config/header, not config/cookie.
3. **`print_r` and `var_export` are sink/html-render and propagator/format, whatever their
   return argument.**
   - With `true` they return the dump and write nothing; no form can read that argument.
   - Counts (`counts.out`, site lines with test files):
     - FreshRSS: 4 of 5 `print_r` lines and 7 of 7 `var_export` lines pass `true`;
     - Cacti: 3 of 6 and 47 of 47.
   - Cost: most of their html-render points are not output. FreshRSS's two `debugInfo`
     functions and `http-conditional.php` are listed through `print_r(…, true)` into a log or
     a hash.
   - This departs from `pprint.pprint` (log-write, python.yaml L1666), as call 1.
4. **`debug_print_backtrace` is html-render.**
   - It prints each frame's argument values to the output (`probe.out`), as
     `cgitb.handler` (python.yaml L323) does.
   - `traceback.print_exc` (python.yaml L21136) is excluded because its output goes to stderr;
     PHP's goes into the response.
   - Cost: a CLI debug trace is a point. Neither corpus calls it.
5. **`highlight_string` is html-render though it escapes its text** (`probe.out`), as
   `cgi.print_form` (python.yaml L318), which writes escaped markup, is mapped.
   - Cost: a point that cannot inject markup. Neither corpus calls it.
6. **`readfile`, `highlight_file` and `show_source` are sink/file-read only; their write to the
   output is unlabelled.** The path is the concern, as `net/http.ServeFile` (go.yaml L780) and
   `express.Response.sendFile` (javascript-ext-express.yaml L139).
   - Cost: `source ∩ html-render` does not list a function that sends a file's bytes.
   - This is inconsistent with `fpassthru` (call 7), which writes an open stream and is
     html-render.
7. **`fpassthru` is html-render.**
   - It writes the rest of an open stream into the response, as `net/http.ServeContent`
     (go.yaml L779).
   - This departs from JavaScript, where `stream.pipe(res)` has no point; here the
     destination is always the output.
   - Cost: the file it passes is marked at its `fopen` (group 10), not here. Neither corpus
     calls it.
8. **`strip_tags` is sanitizer/escape-html.**
   - It removes tags but leaves quotes, `&` and `>`, and an allowed tag keeps its attributes,
     `onclick` included (`probe.out`).
   - It is labelled for the use programs make of it, as `html.escape` (python.yaml L859) is
     mapped with its `quote=False` caveat.
   - Cost: a `strip_tags`'d value in an attribute counts as sanitized, which can hide a
     function from `sink − sanitizer` (FreshRSS 6 sites, Cacti 7).
9. **`fprintf` and `vfprintf` are excluded, while `printf` is mapped.**
   - The stream given decides the effect: a file, STDERR, `php://output` or a socket. Java's
     `PrintStream` (java.yaml L2299) is excluded for the same reason.
   - The closer precedent is Go's `fmt.Fprintf` (go.yaml L412): mapped html-render through a
     typed override that matches only a writer typed `http.ResponseWriter`; its untyped
     siblings are excluded (L1343-1344). A PHP stream is a `resource` with no type that tells
     `php://output` from a file, so no such override exists here; whether a PHP pattern could
     tie `fprintf($h, …)` to `$h = fopen('php://output', …)` was not tried. Call 16 is what the
     exclusion then depends on.
   - Cost: `fprintf($out, …)` on a `php://output` stream writes to the response with no point
     here; its `fopen` is group 10. Under the CLI, `fprintf(STDOUT, …)` writes the terminal
     with no point at all, since `STDOUT` is a constant that no open marks.
10. **`output_add_rewrite_var` is excluded.**
    - It adds `name=value` to every link and form the page writes. The value is URL-encoded in
      links and HTML-escaped in forms (`probe.out`), so it carries no markup.
    - Cost: a token added this way is in every URL, and leaves through `Referer`, with no
      point.
11. **`htmlspecialchars` and `htmlentities` are sanitizer/escape-html, whatever their flags.**
    - `ENT_NOQUOTES` leaves both quotes, and `ENT_COMPAT`, the default before 8.1, leaves
      single quotes (`probe.out`, both run on 8.5.12 with the flag given). No form can read
      the flags.
    - FreshRSS passes `ENT_NOQUOTES` on 35 of its 87 lines and `ENT_COMPAT` on 43; Cacti on
      none of 20 (`counts.out`).
    - Cost: a `ENT_NOQUOTES` value in an attribute counts as sanitized. FreshRSS's reads found
      them in element text (`about.phtml:50`).
12. **The print side of `exit` and `die` stays unlabelled.**
    - `language.exit` is a group-8 id, excluded in slice 8 (call 6) with this slice named to
      revisit it. It is not changed here.
    - The generator's EXIT form (C139) would match every `exit` and `die`, with or without
      `(...)` (`build/lang/php.py:219-220`, probe-1 §6), since it cannot read the operand.
    - FreshRSS has 115 exit/die lines, 68 with an operand that is not an integer; Cacti 1,079
      and 56 (`counts.out`). Mapping it would add over 1,100 points, of which about 124 can
      print.
    - Cost: request input printed by `exit` gives no point. FreshRSS `pshb.php` and
      `query.php` do so, under `text/plain` (Findings 3).
    - `language.exit`'s committed reason (group 8) still says the print side was "left to
      slice 9's echo/print decision to revisit". It is not edited here. Once the user confirms
      this call, the reason is due a text-only update citing slice-9 judgement call 12; this
      slice's presentation asks for it.
13. **Output buffering is excluded.**
    - `ob_start`'s callback is an in-process hook on the program's own output, as
      `register_shutdown_function` (excluded) and `atexit.register` (python.yaml L4083).
    - `ob_get_contents`, `ob_get_clean` and `ob_get_flush` return the program's own output;
      the flushes add no data.
    - Cost: a callback that rewrites every page (Cacti's CSRF guard, `include/csrf.php:129`)
      has no point. A captured page that is later echoed is a point only at the echo.
14. **`http_response_code` is excluded.** A number carries no payload, and a redirect's target
    is its `Location` header, as Node's `statusCode` (javascript.yaml L1862) and Express's
    `status` (javascript-ext-express.yaml L232).
    - Cost: a status-only response, a 401 or 403 that a guard sends, gives no config point.
15. **`readfile`, `highlight_file` and `show_source` are sink/file-read only, though their path
    can be a URL.**
    - With `allow_url_fopen` on, `readfile($url)` fetches the URL: an outbound request whose
      response is written into the page. On is the default:
      `$PHP_BIN -n -r 'var_dump(ini_get("allow_url_fopen"));'` prints `string(1) "1"`.
    - The `stream.http://`, `https://` and `ftp://` rows (group 11) match only a constant at a
      `path=` argument (03-program-design.md, Streams, C90), so a URL built at run time reaches
      no stream row, whatever slice 11 decides for them. A `sink/net-outbound` query misses
      `readfile($url)`.
    - So this is not deferred: groups 10 and 11 cannot reach the dynamic case. The only label
      that would is sink/net-outbound on these three entries, on every call, local paths
      included. That can be added now or with group 11's network labels; it is the user's call.
    - Cost as classified: a runtime URL passed to `readfile` is a file-read point only. On the
      corpora the cost is 0: all 9 `readfile` calls (FreshRSS 8, Cacti 1; `grep` of both trees)
      read a path built from a fixed directory, the user's data directory or a temporary file,
      and neither corpus calls `highlight_file` or `show_source`.
    - Cost of the alternative: 9 net-outbound points on the corpora, none of them a network
      request.
16. **`fprintf` into the response depends on group 10.** The exclusion of call 9 is sound only if
    slice 10 labels the open of `php://output` (the `stream.php://output` row, group 10) as
    html-render, so that the stream is marked where it is opened.
    - If slice 10 does not, `fprintf($h, …)` and `fwrite($h, …)` on `php://output` give no
      point anywhere, and a function that writes request input into the response that way is
      absent from `source ∩ html-render`.
    - Like call 15, the `stream.php://output` row matches only a literal `php://output` at a
      `path=` argument; an open of a computed name gets no point either way.
    - On the corpora (`grep` of both trees): neither calls `fprintf` or `vfprintf` at all. One
      function opens `php://output`: Cacti `host.php:628` `host_export`, which writes a CSV
      download into the response with `fputcsv` on that handle (636, 652). So the same
      dependency holds for the stream writers group 10 classifies, and slice 10's decision on
      the `php://output` row decides whether `host_export`'s output has a point.
    - Kept as a separate call, not folded into call 9: it is a decision slice 10 takes, and the
      user may want to record it as a constraint on that slice.

## Limits

1. **Partial parsing hides `echo`.** 231 of FreshRSS's 2,492 `echo` sites are in 7 partially
   parsed template files and get no point. The engine reports the partial parse (9 files);
   `feed.py` has nothing to count (as Java's PartialParsing, Known limits Java (b)).
2. **The empty-slot behaviour** (Findings 2): any list with an empty slot in a file removes
   every `echo` point in it, silently. Measured on the engine pinned in `engine.yaml`; 2 sites
   on the corpora. A fix is engine-side or a generator form, outside this slice.
3. **What the forms cannot read.**
   - the SAPI (call 1);
   - the header name (call 2);
   - the return argument (call 3);
   - the escaping flags (call 11);
   - the exit operand (call 12);
   - `setcookie`'s options-array keys, a gap shared with every map (JavaScript (c)).
4. **`echo` and `print` of a variable holding a literal are points.** Constant propagation is
   off (C81), so `$label = 'Search'; echo $label;` is a point (`poi-sink.php:121`), and so is
   `echo 'a' . 'b'`. Only a plain quoted literal operand gives none.
5. **Output with no point**: `fprintf`/`fwrite` to `STDOUT` or `php://output` (call 9; `fwrite`
   is group 10, unreviewed), `exit`/`die` (call 12), output-buffer callbacks (call 13), the
   bytes `readfile` sends (call 6), and `system`/`passthru`'s output write (C121, slice 8).
6. **What recall cannot see.** 9 of the 25 mapped ids have no oracle site on either corpus
   (Findings 5). Their labels are checked by the generated and hand fixtures only.
7. **`language.exit`'s reason still names "slice 9's echo/print decision"** as to come. It is
   a group-8 id, not edited here (Deviations 4). Judgement call 12 is that decision; once the
   user confirms it, the reason is due a text-only update citing slice-9 judgement call 12,
   which this slice's presentation asks for.

## Deviations

1. **`witness-9.sh`** (new, outside row 9's file list): the witness of record in two stages,
   staged as `witness-8.sh` with N=9.
   - The slice-8-only check that group 9 has no mapped id is dropped.
   - The print-only block from 04-slices.md's slice 9 row is added. It prints each corpus's
     count, then 1 for the matching `- print-only:` line.
   - Logs go to `w9-*` files.
2. **`evidence/output-9/`** (new, outside row 9's file list): the probes, counts and listings
   that the map's notes, the reads and this file cite.
   - Each probe runs with `$PHP_BIN -n`, exit 0, its output kept beside it.
   - `probe.out` holds absolute paths of this machine in its backtrace rows.
3. **`04-slices.md` is not edited.** Row 9 lists slice 8's files, which include the C-row
   recording the user's answer on the slice before. That answer is C142, already committed in
   `ff8797f`.
4. **The brief says `language.exit` cannot be generated; it can.** `build/lang/php.py`'s EXIT
   form (C139) generates `language.exit` and `Core.exit`, matching `exit` and `die` alike;
   only `Core.die` is refused. The print side stays unlabelled for judgement call 12's reason,
   not for want of a form. `language.exit` is group 8's, and its reason is not edited.

## Fix round 1

The independent label review (C102) returned FIX FIRST: 1 Major, 3 Minor, and 3 label
disagreements for the user; no label changed.

1. **Major: judgement call 2 now names the precedent it breaks.** Every earlier map labels a
   general header setter through which `Location` is set config/header only (Node `setHeader`
   and `writeHead`, Express `set` and `header`, Python `send_header` and `start_response`, Java
   `getResponseHeaders`). Call 2 cites each line, names the alternative (config/header only, no
   PHP redirect point) and gives both sides' costs. `header`'s redirect note in
   `maps/php.yaml` names the same departure with the same lines, so `make generate` was run
   again (Checks run here).
2. **Minor: the FreshRSS census comparison** said 4 census-only; `census-diff.out` lists 5. The
   fifth, `app/layout/layout.phtml`, is in `source-sink` with `standard.call_user_func`, and is
   now listed with that case.
3. **Minor: Findings 2's probe files** hold two `echo`s each, not three, and only `slot.php`
   holds `printf` and `exec`. Each file's content and points are now stated per file, as
   `run.out` shows them.
4. **Minor: `language.exit`'s committed reason** still names slice 9's decision as to come. It
   is not edited (group 8's). Judgement call 12 and Limits 7 now say that once the user confirms
   call 12, the reason is due a text-only update citing it, which this slice's presentation
   asks for.
5. **The user's calls, added with costs:**
   - call 2's alternative is written into call 2 (item 1);
   - call 15: `readfile`, `highlight_file` and `show_source` fetch a runtime URL under
     `allow_url_fopen`, and no stream row can reach it. Not deferred: groups 10 and 11 cannot
     reach the dynamic case. Cost 0 on the corpora (all 9 `readfile` paths are local);
   - call 9 now cites Go's `fmt.Fprintf` (go.yaml L412) as the closer precedent, and call 16
     records that the exclusion depends on slice 10 labelling the `php://output` open. Kept
     as a separate call, since slice 10 takes that decision. The corpora's one `php://output`
     writer is Cacti's `host_export` (`fputcsv`). The `fprintf` and `vfprintf` reasons in
     `maps/php.yaml` cite the same Go line and call 16. Exclusion reasons reach no generated
     file.

## Checks run here

- `build/validate.py maps/php.yaml`: `ok (0 errors)`; `build/fmt_map.py --check maps/php.yaml`
  exit 0.
- `make generate` (detached): real 694.29 s, exit 0, `maps/php.yaml: 175 rules in 7 role
  files`.
  - `coverage/php-coverage.json`: 6016 symbols, mapped 165, excluded 854, unreviewed 4997
    (slice 8's 140, 828 and 5048, with group 9's 25 and 26).
  - `git status` after it shows only `rules/php/`, `tests/php/generated/` and
    `coverage/php-coverage.json` among generated paths.
- The PHP rule tests (`tools/test-rules.sh`'s loop restricted to `rules/php/`, a scratch copy,
  `--timeout 0`): `passed=13 failed=0`, every PHP rule with a positive.
  - `poi-sink.php` 43/43, `generated/poi-sink/01.php` 108/108;
  - `poi-config.php` 8/8, `poi-sanitizer.php` 3/3, `poi-propagator.php` 6/6.
  - Log: `scan-results/php-map/fix9/php-rule-tests.txt`.
- `make php-test` (detached): real 604.91 s, exit 0.
  - `Ran 119 tests … OK (skipped=2)`;
  - `Ran 208 tests … OK (skipped=2)`.
  - Log: `scan-results/php-map/fix9/php-test.txt`; load 5.67 / 5.78 / 5.49 after.
- `make regress-php` (detached, timed): above.
- The classification witness's step (1) with N=9 (a scratch copy of its lines):
  - `unreviewed exit=0`, `mapped exit=0`, `excluded exit=0`; want 51;
  - unreviewed ∩ group 9: 0; decided ∩ group 9: 51;
  - seed exit=0 and seed ∩ group 9: 0.
- The print-only block: `freshrss 5`, `cacti 80`.
- The immutability check: `diff=0`, `status=0`.
- Every `<map>.yaml L<n>` a group-9 note or reason cites (34 distinct before fix round 1; 41 after it, recounted by qa and the main agent from `maps/php.yaml`'s group-9 entries and exclusions)
  was checked against the cited line by a scratch script: each names the cited api.
- The reads check's key set: the 171 `- read:` keys above equal `new-functions.tsv`, and with
  the earlier slices' reads cover both +overlay lists (a scratch `comm`).
- Backslashes in this file checked with `xxd`: four `0x5c` bytes, each in a code span and each
  meant: two in the witness's jq key (Reads), one in `p/ext.php`'s refused leading character,
  and one in Cacti's action regex (`include/global_session.php`'s read).
- Fix round 1 (`scan-results/php-map/fix9/generate-r1.log`, `r1-load-before.txt`):
  - `build/validate.py maps/php.yaml`: `ok (0 errors)`; `build/fmt_map.py --check` exit 0.
  - `make generate` again, because a `note` is copied into the rule's metadata
    (`build/generate.py:138-139`), so `header`'s redirect note reaches
    `rules/php/poi-sink.yaml`. Real 776.32 s, exit 0; load 2.06 / 3.53 / 4.35 before, 8.98 /
    8.51 / 6.84 after. Coverage unchanged (6016: mapped 165, excluded 854, unreviewed 4997).
    The exclusion reasons reach no generated file.
  - The regenerated `poi-sink.yaml` carries the new note on
    `poi-php-sink-redirect--standard-header`. `tests/php/poi-sink.php` 43/43 and
    `tests/php/generated/poi-sink/01.php` 108/108 (`--timeout 0`).
  - No tdd line changed: no fixture or label changed.
- Not run here, by the brief: `make check`, the regress and the witness itself.

## tdd lines

The positives' reds are runs against the committed (`a58317d`) rule files, or against scratch
rules generated from a copy of the map with the labels removed:
`generate.build(..., out_root=scan-results/php-map/fix9/out)`, never into `rules/`. The guard
negatives' reds are mutant role files with the guard removed (`scan-results/php-map/fix9/mut/`).
Every green is the committed run after `make generate`.

tdd: hand sink fixture `tests/php/poi-sink.php`, group 9's positives — red: against the committed `rules/php/poi-sink.yaml`: `[00.25][ERROR]: Found rule id mismatch - file=tests/php/poi-sink.php 'ruleid' annotation with no YAML rule=poi-php-sink-file-read--standard-highlight__file, poi-php-sink-file-read--standard-readfile, poi-php-sink-file-read--standard-show__source, poi-php-sink-html-render--Core-debug__print__backtrace, poi-php-sink-html-render--language-echo, poi-php-sink-html-render--language-print, poi-php-sink-html-render--standard-debug__zval__dump, poi-php-sink-html-render--standard-fpassthru, poi-php-sink-html-render--standard-highlight__string, poi-php-sink-html-render--standard-phpinfo, poi-php-sink-html-render--standard-print__r, poi-php-sink-html-render--standard-printf, poi-php-sink-html-render--standard-var__dump, poi-php-sink-html-render--standard-var__export, poi-php-sink-html-render--standard-vprintf, poi-php-sink-redirect--standard-header` — green: `opengrep scan --test --timeout 0 --config rules/php/poi-sink.yaml tests/php/poi-sink.php` passed, `43/43: ✓ All tests passed`
tdd: poi-sink.php `echo '<tr>', "</tr>";` (114), the inline HTML after `?>` (129) and `<?= 'static' ?>` (133) give no `echo` point (the `_PLAIN` guard, C63) — red: the mutant `mut/echo-noplain.yaml`, echo's rule without its `pattern-not: '"..."'`: `42/43: 1 unit tests did not pass: ✖ poi-php-sink-html-render--language-echo missed lines: [], incorrect lines: [114, 129, 133]` — green: the poi-sink.php run above passed, 43/43
tdd: poi-sink.php `print '<hr>';` (118) gives no `print` point (the `_PLAIN` guard) — red: the mutant `mut/print-noplain.yaml`: `42/43: 1 unit tests did not pass: ✖ poi-php-sink-html-render--language-print missed lines: [], incorrect lines: [118]` — green: the poi-sink.php run above passed, 43/43
tdd: poi-sink.php `$label = 'Search'; echo $label;` (121) is an `echo` point (constant propagation off, C81) — red: the mutant `mut/echo-prop-on.yaml`, echo's rule with `constant_propagation: true`: `42/43: 1 unit tests did not pass: ✖ poi-php-sink-html-render--language-echo missed lines: [121], incorrect lines: []` — green: the poi-sink.php run above passed, 43/43
tdd: hand config fixture `tests/php/poi-config.php`, `setcookie`, `setrawcookie` and `header` positives — red: against the committed `rules/php/poi-config.yaml`: `[00.04][ERROR]: Found rule id mismatch - file=tests/php/poi-config.php 'ruleid' annotation with no YAML rule=poi-php-config-cookie--standard-setcookie, poi-php-config-cookie--standard-setrawcookie, poi-php-config-header--standard-header` — green: `opengrep scan --test --timeout 0 --config rules/php/poi-config.yaml tests/php/poi-config.php` passed, `8/8: ✓ All tests passed`
tdd: hand sanitizer fixture `tests/php/poi-sanitizer.php` (new), positives — red: against the committed `rules/php/poi-sanitizer.yaml` (`scan-results/php-map/fix9/red-sanitizer.txt`): `0/3: 3 unit tests did not pass: ✖ poi-php-sanitizer-escape-html--standard-htmlentities missed lines: [9]; ✖ poi-php-sanitizer-escape-html--standard-htmlspecialchars missed lines: [7]; ✖ poi-php-sanitizer-escape-html--standard-strip__tags missed lines: [11]` — green: `opengrep scan --test --timeout 0 --config rules/php/poi-sanitizer.yaml tests/php/poi-sanitizer.php` passed, `3/3: ✓ All tests passed`
tdd: hand propagator fixture `tests/php/poi-propagator.php` (new), positives but `var_export` — red: scratch rules from a copy of the map without the `sprintf`, `vsprintf`, both decoders and `print_r`'s propagator label (`scan-results/php-map/fix9/red-prop-a.yaml`; there was no committed propagator file): `[00.04][ERROR]: Found rule id mismatch - file=tests/php/poi-propagator.php 'ruleid' annotation with no YAML rule=poi-php-propagator-copy--standard-html__entity__decode, poi-php-propagator-copy--standard-htmlspecialchars__decode, poi-php-propagator-format--standard-print__r, poi-php-propagator-format--standard-sprintf, poi-php-propagator-format--standard-vsprintf` — green: `opengrep scan --test --timeout 0 --config rules/php/poi-propagator.yaml tests/php/poi-propagator.php` passed, `6/6: ✓ All tests passed`
tdd: poi-propagator.php `var_export($user, true)` — red: scratch rules without `var_export`'s propagator label (`red-prop-b.yaml`): `[00.04][ERROR]: Found rule id mismatch - file=tests/php/poi-propagator.php 'ruleid' annotation with no YAML rule=poi-php-propagator-format--standard-var__export` — green: the poi-propagator.php run above passed, 6/6

## Witness of record

`bash docs/plans/php-map/evidence/witness-9.sh scan-results/php-map/w9 a`, then `… b`, run by the main agent on 2026-11-20 after fix round 1. Between the stages the main agent set this file's `- time:` line, the `regress-php` heading and the per-corpus times from stage a's logs; the `- recall:`, `- print-only:` and `- read:` lines were engineering's and matched unchanged.

- Stage a, 18:23:25–18:26:05 (load 9.01 / 8.61 / 6.97 at the start):
  - (2) `make regress-php` exit=0, real 160.37 s, `uptime` after 18.24 / 11.70 / 8.45. `== freshrss` 1, `== cacti` 1, TOTAL lines 4, `oracle s:`/`scan s:` lines 4; `source-sink` map 27 and +overlay 27 (FreshRSS), map 230 and +overlay 230 (Cacti).
- Stage b, 18:26:27–21:08:33:
  - (1) `unreviewed exit=0`, `mapped exit=0`, `excluded exit=0`; want 51; unreviewed ∩ group 9: 0; decided ∩ group 9: 51; seed exit=0 and seed ∩ group 9: 0.
  - (3) recall lines 4; time line 1; `160.37 18.24/11.70/8.45` and its grep 1; over 0, `time-watch=0`; the recall lines match 4; no `mismatch`, `missing` or `count`; unread 0. The recall watch: 0 +overlay lines under 90%, `recall-watch=0`.
  - The print-only count: `freshrss 5`, then 1; `cacti 80`, then 1.
  - (4) the `### Judgement calls` heading 1.
  - The immutability check: diff=0, status=0.
  - (2) `make check` exit=0, 18:26:29–21:08:33, real 9,724.66 s: `Ran 840 tests in 5842.419s`, `OK (skipped=116)`, `--- passed=349 failed=0 no-fixture=0 ---`. Load average after: 12.92 / 11.46 / 11.85.
  - The immutability check after `make check`: diff=0, status=0.

Stage a's first run (17:57:13–17:59:15, real 122.10 s) used the rules from before fix round 1's regeneration, which changed only `poi-php-sink-redirect--standard-header`'s metadata note; it gave the same recall totals, over-matches and `source-sink` counts and is kept in `scan-results/php-map/w9-pre-fix1/`. Logs of record: `scan-results/php-map/w9/` (`w9-a.txt`, `php-regress.txt`, `php-load.txt`, `w9-short.txt`, `w9-check.log`, `w9-b-stdout.txt`), uncommitted.

## Reviews

- **code-review**: the independent label review (C102), a fresh `sf-code-review` that checked every new mapped entry's labels against `schema/roles.yaml` and the earlier maps' precedent, the 26 exclusions, the judgement calls, a sample of the reads against the corpus, Findings 1 and 2, the print-only counts and the fixtures. The tdd lines were forwarded to it verbatim.
  - Round 1: FIX FIRST, 1 Major and 3 Minor; no label was found wrong. The Major: judgement call 2 cited only redirect-only calls and left out the general header setters of Node, Express, Python and Java, all config/header only. The Minors: the FreshRSS census arithmetic (5 census-only, not 4); Findings 2's probe count (two `echo`s per file, `printf` and `exec` in `slot.php` only); `language.exit`'s committed reason going stale once call 12 is confirmed. Its three label disagreements became call 2's stated alternative and calls 15 and 16. It confirmed Findings 1 (withheld pending disclosure), the print-only counts, the cited precedent lines and that every fixture negative exercises the guard of the rule it names. All were fixed in fix round 1, text only.
  - Re-check after fix round 1: SHIP. All four settled; the 51 ids' roles, facets and `args` identical to round 1; the regenerated `rules/php/poi-sink.yaml` differs only in `header`'s metadata note, equal to the map's; call 15's `allow_url_fopen` default and 9 `readfile` sites and call 16's single `php://output` open re-checked.
- **qa** (sf-verification): NOT VERIFIED on two count claims only: "the 69 command-line functions" (the categories listed make 71, and the reads treat two more `scripts/` files as command-line, 73) and "34 distinct" / "40 after fix round 1" precedent citations (41 now). Every acceptance item, the witness of record against the logs, the print-only re-run (5 and 80), the reads (0 unread), the probes (byte-identical re-runs), no change outside group 9, and the cited precedent lines were found sound. The main agent recounted both from `new-functions.tsv` and `maps/php.yaml` (73, of which 72 include `cli_check.php`; 41) and corrected the text.
  - Re-check: VERIFIED. Both counts now agree with the reads and the map (73 command-line functions; 41 citations); every other file's sha256 unchanged since the first pass, and the witness checks re-run on the edited file still match.
