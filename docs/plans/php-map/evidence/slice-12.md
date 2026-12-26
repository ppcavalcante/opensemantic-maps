# Slice 12: classified — group 12, databases

Status: implemented and witnessed (Witness of record, below); qa VERIFIED. sf-implement classified group 12 on
2026-11-22, on branch `php-map` from start commit `654811a` (C145, the user's confirmation of
slice 11's judgement calls 1-20).

## What was built

- **`maps/php.yaml`**: every one of group 12's 802 ids (`class-groups.tsv`, C97 (4)) is decided:
  **218 mapped, 584 excluded, 0 unreviewed** (after fix round 1; the first run's 215 and 587).
  Ids outside group 12 are unchanged.
  - `files-12/check12.py`, run against `git show 654811a:maps/php.yaml`, prints each bound:
    802 ids, 0 unreviewed; every one of the map's 93 exclusion globs covers the ids of one group
    only (59 group 8, 19 group 10, 7 group 11, 8 group 12); no id outside group 12 changed its
    disposition, labels or reason; no group-12 entry has the seed marker (`check12.out`).
  - Exclusions: 99 lines, 91 exact ids and 8 globs. The globs are whole-package remainders
    where the package is all group 12 (`PDO.*`, `dba.*`, `ldap.*`, `mysqli.*`, `oci8.*`,
    `odbc.*`, `pgsql.*`, `sqlite3.*`; the surface's per-package totals equal group 12's). No
    package glob sits beside a class glob of the same package; a mapped id wins over any glob
    (`build/coverage.py:27`).
  - **The four seed entries are re-decided** (C104): `PDO.PDO` sink/net-outbound on the DSN, and
    `PDO.PDO.exec`, `prepare` and `query` sink/sql on the SQL text, the labels the seed had; each
    note is rewritten from the probes and cites its precedent, and none keeps the marker
    (judgement calls 1 and 3).
  - The header comment now says slice 12 decided group 12 and groups 13-15 stay unreviewed,
    and that the exclusion globs cover group 8, 10, 11 or 12 (`files-12/check12.py`).
- **Generated** by `make generate`: `rules/php/poi-{sink,source,sanitizer,config,propagator}.yaml`
  and the new `rules/php/poi-guard.yaml`, `tests/php/generated/` (the same six roles),
  `coverage/php-coverage.json`.
- **Hand fixtures**: `tests/php/poi-sink.php`, `poi-source.php`, `poi-sanitizer.php`,
  `poi-propagator.php` and `poi-config.php` (extended), and `tests/php/poi-guard.php` (new), the
  shapes a PHP program writes group 12's names in (tdd lines below); fix round 1 added the dba
  writes and `ssl_set`'s paths to `poi-sink.php`.
- **`docs/plans/php-map/evidence/files-12/`** (new; Deviations 2): the probes, counts and checks
  the map's notes and this file cite. Each probe runs with `$PHP_BIN -n`, exit 0, its output kept
  beside it with no machine path in it. No probe starts a database or LDAP server or reaches the
  internet.
  - `sqlite-probe.php` / `.out`: SQLite3 in a temporary directory: the file an open creates,
    `exec` and `query` over several statements, `querySingle`, a bound injection string,
    `getSQL`, the private result and statement constructors, `escapeString`, `loadExtension`
    with and without `sqlite3.extension_dir` (a child `php -n`), SQL's `load_extension()`,
    `openBlob`, `setAuthorizer`, `createFunction`, ATTACH and VACUUM INTO, `backup`, the fetches.
  - `pdo-probe.php` / `.out`: PDO with the sqlite driver: the drivers, the file a DSN creates,
    `PDO::connect` and the 8.4 driver classes, `exec`, `query` and `prepare` over several
    statements, `quote`, a bound injection string, `fetchObject`, `FETCH_PROPS_LATE`,
    `FETCH_CLASSTYPE`, `FETCH_SERIALIZE`, `debugDumpParams`, `Pdo\Sqlite`'s `loadExtension`,
    `openBlob` and `setAuthorizer`, `sqliteCreateFunction`, the statement's iterator and
    `queryString`.
  - `dba-probe.php` / `.out`: the handlers, the file `dba_open` creates, the stored keys and
    values, the inifile handler on an ordinary ini file, `dba_key_split`, `dba_list`, and (fix
    round 1) the value in the file after `dba_insert` before close and the key gone after
    `dba_delete`.
  - `ssl-set-probe.php` / `.out` (fix round 1): `mysqli::ssl_set` and `mysqli_ssl_set` given
    paths that do not exist, with no connection.
  - `net-db-probe.php` (run by `net-db-probe.sh`, bounded to 120 s) / `.out`: what `ldap_connect`,
    `ldap_bind`, `pg_connect`, `mysqli_init`, `mysqli_real_connect` and `new PDO('mysql:…')`
    send to a TCP recorder the script opens on 127.0.0.1 and that never answers; the pgsql
    escapes with no connection; `ldap_escape`'s modes; `ldap_explode_dn` and `ldap_dn2ufn`; the
    ODBC connection-string quoting; `mysqli_debug`.
  - `stream-probe.php` / `.out`: whether `new SQLite3`, a `sqlite:` DSN and `dba_open` open a
    `compress.zlib://` or `https://` name through PHP's stream wrappers.
  - `open-name.php`, `.sh`, `.out`: the sink points a literal `https://` URL at `open` gets from
    the regenerated rules (Limits 7).
  - `counts.sh`/`.out`: the oracle's site lines per group-12 name, a text count of the PDO
    method names on any receiver, the procedural prefixes and `new` lines, and the
    class-instantiating fetch modes.
  - `check12.py`, `cites12.py`, `tally12.py`, `args12.py`, `recall12.py`, each with its `.out`:
    the map's bounds, its cited lines, the counts below, each `args` list beside the stub's
    parameter names, and group 12's rows of the recall tables.
  - `stub-params.php` (slice 11's, with one fix; Deviations 3) and its output `stub-params.tsv`.
  - Fix round 1: `guard-entry12.py` / `.out` (what the binds' guard/authn changes in
    `entrypoint-guard`), `sql-sanitizer12.py` / `.out` with `binds12.yaml` and `binds12.sh`
    (the sink/sql functions on `sink − sanitizer`, and which hold a bound value).
  - `new-functions.tsv`: the functions read here.
- **`docs/plans/php-map/evidence/witness-12.sh`** (new; Deviations 1).
- This file.

### Counts by package

| package | ids | mapped | excluded | mapped labels |
|---|---:|---:|---:|---|
| mysqli | 241 | 41 | 200 | source/database 15, sink/sql 13, sanitizer/escape-sql 6, sink/net-outbound 5, config/tls 2, sink/file-read 2 |
| oci8 | 168 | 37 | 131 | source/database 19, sink/net-outbound 6, sink/file-read 5, sink/file-write 5, sink/sql 2 |
| pgsql | 126 | 39 | 87 | source/database 15, sink/sql 13, sanitizer/escape-sql 5, sink/file-write 3, sink/file-read 2, sink/net-outbound 2, propagator/copy 1 |
| PDO | 88 | 34 | 54 | source/database 12, sink/sql 11, sink/net-outbound 7, sink/file-write 3, sanitizer/escape-sql 2, sink/file-read 2, guard/authz 1, sink/code-eval 1, sink/html-render 1 |
| ldap | 64 | 37 | 27 | sink/net-outbound 27, source/network 11, guard/authn 3, config/tls 1 |
| odbc | 50 | 10 | 40 | source/database 5, sink/sql 3, sink/net-outbound 2, sink/html-render 1 |
| sqlite3 | 49 | 12 | 37 | sink/sql 4, source/database 4, sink/file-write 2, guard/authz 1, sanitizer/escape-sql 1, sink/code-eval 1 |
| dba | 16 | 8 | 8 | sink/file-write 5, source/file-read 3 |
| **total** | **802** | **218** | **584** | |

The 218 entries carry 235 labels; 17 entries have two (the requests that also return data:
`SQLite3::querySingle`, `pg_select`, `pg_copy_to`, `PDO::pgsqlCopyToArray` and its
`Pdo\Pgsql` name, `ldap_exop_whoami`, `ldap_exop_passwd`, `odbc_result_all`; the COPY calls
that also touch a client file: `pgsqlCopyFromFile`, `pgsqlCopyToFile` and their `Pdo\Pgsql`
names; the three binds, net-outbound and guard/authn; and `mysqli::ssl_set` and
`mysqli_ssl_set`, config/tls and sink/file-read):

- sink 128: net-outbound 49, sql 46, file-write 18, file-read 11, code-eval 2, html-render 2;
- source 84: database 70, network 11, file-read 3;
- sanitizer/escape-sql 14; guard 5: authn 3, authz 2; config/tls 3; propagator/copy 1.

(`files-12/tally12.py` over the entries whose id `class-groups.tsv` puts in group 12; its last
lines list the multi-label entries and the exclusion lines.)

### Labels by family, with the precedent each follows

- **SQL text.** The calls that compile or run SQL text are sink/sql on it; the prepared
  statement's execute and every bind are excluded (judgement calls 1 and 23; `database/sql.DB.Exec`,
  `Prepare`, `Query`, go.yaml L274, L276, L278; `database/sql.Stmt.*`, go.yaml L1293). The
  pgsql builders `pg_insert`, `pg_update`, `pg_delete`, `pg_select` and the COPY calls are
  sink/sql on the table (judgement calls 8 and 14; `gorm.io/gorm.DB.Table`, go-ext-gorm.yaml L46).
- **Rows.** The fetches are source/database (judgement call 2; `database/sql.Rows.Scan`, go.yaml
  L284); so are the BLOB and large-object reads (call 15) and a NOTIFY payload (call 17).
  `fetchObject` and the class-instantiating fetch modes carry no other label (call 5).
- **Connections.** The network clients' connects are sink/net-outbound on the DSN, host or URI
  (judgement call 3; `database/sql.Open`, go.yaml L282); SQLite's and dba's opens sink/file-write
  (calls 3 and 13; `sqlite3.connect`, python.yaml L1968; `dbm.open`, python.yaml L449); dba's
  insert, replace and delete sink/file-write on the key and value, as `fwrite` (call 13;
  `os.File.Write`, go.yaml L927); `dba_fetch` and the key walk source/file-read (call 13).
- **Escapes.** The SQL escapes are sanitizer/escape-sql (judgement call 4;
  `java.sql.Connection.enquoteLiteral`, java.yaml L890); `ldap_escape` and the ODBC
  connection-string quoting are excluded; `pg_unescape_bytea` is propagator/copy.
- **TLS.** `mysqli::ssl_set`, `mysqli_ssl_set` and `ldap_start_tls` are config/tls, the two
  `ssl_set` also sink/file-read on the key, certificate and CA paths
  (`ssl.SSLContext.load_verify_locations`, python.yaml L1982); the option setters are excluded
  (judgement calls 6 and 7).
- **SQLite's hooks.** `loadExtension` is sink/code-eval (call 9), `setAuthorizer` guard/authz,
  the function registrations excluded (call 10).
- **LDAP.** Every request is sink/net-outbound, the entries and attributes the directory returns
  source/network (call 11), the binds also guard/authn (call 12).
- **Debug output.** `debugDumpParams` and `odbc_result_all` are sink/html-render, `pg_trace`
  sink/file-write (call 16).
- **File transfers.** `pg_lo_import`, `OCILob::import` and the `*FromFile` COPY calls are
  sink/file-read, `pg_lo_export`, `OCILob::export` and the `*ToFile` ones sink/file-write on the
  client path (call 8).
- **Excluded** besides: transactions, errors and diagnostics, counts and insert ids, metadata
  and catalogue calls (call 20), lifecycle and handle types, session settings, password changes
  (call 21), the classes the library makes (call 19), and oci8's other members (call 18).

## Measurements

### `make regress-php` (witness stage a: exit 0; real 255.84 s; load 11.51 / 10.15 / 11.60 before, `uptime` right after 19.89 / 15.66 / 13.68. Engineering's fix round 1 run: real 245.16 s; load 8.90 / 10.35 / 10.24 before, 23.66 / 15.34 / 12.28 after. Its first run: real 258.91 s; 6.74 / 6.90 / 6.66 before, 19.27 / 13.20 / 9.46 after)

The measured lines below are the witness of record's stage a, `scan-results/php-map/w12/`, 2026-11-22 11:16:46–11:21:02 CET, on the rules regenerated after the review's re-check changed two notes (`dba_insert`, `dba_replace`: "after dba_sync, before close"; rule metadata only, `scan-results/php-map/fix12/note/generate.log`, exit 0). Its totals, points, over-matches and `source-sink` counts equal engineering's runs (the `TOTAL` lines are identical to stage a's run on the rules before the note, `scan-results/php-map/w12-pre-note/`). Engineering's times are beside the witness's where they differ.

Engineering's run of fix round 1: `scan-results/php-map/fix12/r1/` (`php-regress.txt`,
`regress-load-before.txt`), 2026-11-22 10:45-10:49 by `uptime`'s clock, on the rules fix round
1's `make generate` wrote (778). Every recall, point, over-match, floor and `source-sink` value
below is the first run's exactly (`fix12/php-regress.txt`, 773 rules): the five labels the
round added have no oracle site on either corpus (`files-12/recall12.out`, `ss-group12.out` and
`counts.out` byte-identical to the first run's). Only the times moved.

- **FreshRSS**: oracle 27.1 s, scan 55.4 s (engineering's fix round 1 run: 22.3 s, 44.3 s) (`4738 findings, 9 errors`); engine errors 9 and
  partial parse 9, as in slices 7-11.
  - map 3593/3853, +overlay 3619/3853 (4720 and 4838 points).
  - Group 12 added 23 oracle sites (3830 → 3853), the `PDOStatement` `fetchAll` (16) and
    `fetch` (7) lines (`files-12/recall12.out`). Map alone found none of them: each statement
    comes from `$this->pdo->prepare(…)` or `query(…)` on FreshRSS's `Minz_Pdo`, a project
    subclass the producer form does not follow (Limits 5). The overlay found all 23. The seed's
    `PDO::exec`, `prepare` and `query` sites (1 each) are found both ways, as before.
  - Over-matches: map 1, +overlay 92, as slice 11.
  - Floor `0/0` and `0/0`. `source-sink` map 33, +overlay 33.
- **Cacti**: oracle 70.9 s, scan 92.9 s (engineering's fix round 1 run: 68.5 s, 100.1 s) (`8682 findings, 0 errors`); engine errors 0, partial
  parse 0.
  - map 8436/8444, +overlay 8443/8444.
  - Group 12 added 41 sites (8403 → 8444). The map found 40: the LDAP calls (30), `SQLite3` and its
    `exec` (6), the fetches (3) and `ldap_start_tls` (1) (`files-12/recall12.out`); `new PDO`'s 2
    sites are the seed's, already in slice 11's 8403. It missed `PDO::quote`
    (`lib/database.php:2476`), whose receiver is a `mixed` parameter the oracle narrows to `PDO`;
    the overlay finds it. The seed's entry, unchanged in form, still misses `PDO::prepare` at `lib/database.php:1450`
    (`$db_conn`, a `mixed` parameter).
  - Over-matches: map 3, as slice 11; +overlay 11 (slice 11: 4). The 7 new are `SQLite3::exec`
    (4) and `SQLite3::prepare` (3), each read: `cli/splice_rrd.php:1068`, `:1083`, `:1094` and
    `:472`, `lib/package.php:72` and `:174`. Each receiver is a `SQLite3` at run time
    (`loadTable(object $db, …)` gets `createTable()`'s `new SQLite3(':memory:')`, 347-349 and
    1041; `getOldRRDValue`'s `global $db` is the same object; `$cnn` is
    `open_packager_metadata_table()`'s `new SQLite3($db_file)`, `lib/package.php:156`, declared
    `mixed`). The oracle types them `object` or `mixed` and records no site; the overlay's
    per-file fact on the name reaches them. Right meaning, scored as over-match. The 4th exec
    line is not in the report's first-3 list.
  - Floor `0/0` and `0/0`. `source-sink` map 243, +overlay 243.

(The per-api misses are the `misses / over-matches` blocks of
`scan-results/php-map/regress/<corpus>/php.recall-{map,overlay}.txt`.)

- recall: freshrss map 3593/3853 93.3%
- recall: freshrss +overlay 3619/3853 93.9%
- recall: cacti map 8436/8444 99.9%
- recall: cacti +overlay 8443/8444 100.0%
- time: oracle freshrss 27.1 s, oracle cacti 70.9 s, scan freshrss 55.4 s, scan cacti 92.9 s, regress 255.84 s, load 19.89/15.66/13.68

No value is over half its limit (`ORACLE_SECONDS` 1,800; `SCAN_SECONDS` 1,800; Cacti's
`SCAN_SECONDS_cacti` 3,600; `make -pn regress-php`), so no time watch is opened. Both
+overlay lines are above 90.0%, so no recall watch is opened (C103). The scans took longer than
slice 11's (FreshRSS 20.1 → 44.3 s, Cacti 35.5 → 100.1 s; the first run 56.1 and 99.4 s) with
231 more rules (`rules/php/` 547 → 778, `grep -c '^- id:'` over its files at `HEAD` and now)
and a load that rose to 23.66 during the run; the two are not separated.

## Reads

Every +overlay `source-sink` function that no earlier `slice-*.md` read (C105): **1**, in
Cacti. The +overlay lists are 33 and 243; slice 11's were 33 and 242, and every function on them
is still listed.

- The 1 is listed in `files-12/new-functions.tsv`, keyed as the witness's reads check keys
  it: `"\(.file):\(.function_line)"` and `.function` from
  `scan-results/php-map/regress/<corpus>/source-sink-overlay.jsonl`, less the keys of every
  earlier slice's `- read:` lines (a scratch script that also printed each point's line).
- Only 2 functions on either +overlay list hold a group-12 point (`files-12/ss-group12.out`):
  this one and `db_connect_real` (`lib/database.php:46`, read in slice 8), whose `new PDO`
  points are the seed's, unchanged in label. No function on either list holds a group-12
  sink/sql, source/database or sanitizer point.
- It was read at every point line and back to where the sink's values are set.

- read: cacti lib/ldap.php:522 Connect — the env sources are `getenv('TLS_CERT')`, `TLS_CACERT`, `TLS_KEY` and `TLS_CACERTDIR` (552-569), the process environment's client certificate, CA and key paths, each passed only to `ldap_set_option(null, LDAP_OPT_X_TLS_*, …)` (excluded, judgement call 6) and to `cacti_log`; the sinks are `ldap_connect('ldaps://' . $this->host . ':' . $this->port_ssl)` (614) and `ldap_connect($this->host, $this->port)` (617), on the object's host and ports, which `LdapLoginProvider::buildLdap()` sets from the stored login-provider parameters (the constructor's comment, 481-484) or `cacti_ldap_auth`'s arguments. No env value reaches the host, and no request value is in the function. The certificate check is `$this->tls_certificate`, default `LDAP_OPT_X_TLS_DEMAND` (`lib/Auth/LdapLoginProvider.php:240`). No flow

## Findings

1. **Group 12 adds no `source ∩ sink` pair on either corpus.** Only `Connect` is new (Reads),
   an env value beside a connection it does not reach. No function on either +overlay list
   holds a group-12 SQL, row or escape point (`ss-group12.out`): both corpora run their SQL
   through helpers whose SQL text is a parameter (Cacti's `db_execute_prepared` and kin in `lib/database.php`; FreshRSS's DAO methods call
   `Minz_Pdo`, whose overrides pass their parameter to `parent::prepare`, `query` and `exec`), so a request value meets the
   sink/sql point only across a call, which a function-level join does not see. A
   source/database point joins no default pair (judgement call 2's cost).
2. **Cacti's LDAP binds are mostly service-account binds.** Of the 5 `ldap_bind` sites, 1
   checks the user's password (`Authenticate`, `lib/ldap.php:752`); 4 bind the configured
   search account or anonymously (901, 903, 1199, 1322), and all 5 carry guard/authn
   (judgement call 12's cost). Every user-supplied value is escaped where it enters a DN or
   filter: `ldap_escape` with `LDAP_ESCAPE_DN` at 739, 1165 and 1285, with
   `LDAP_ESCAPE_FILTER` at 766, 913, 915, 1080, 1092, 1192, 1315 and in `cacti_ldap_filter`
   (1434), 11 site lines; the map gives them no point (judgement call 4).
3. **Both of Cacti's certificate checks are set by constant, with no point.** The LDAP one is
   `ldap_set_option(null, LDAP_OPT_X_TLS_REQUIRE_CERT, $cert)` (`lib/ldap.php:608`), `$cert`
   from the login provider's `tls_certificate` (default `LDAP_OPT_X_TLS_DEMAND`); the branch
   `if ($cert === '') { $cert = LDAP_OPT_X_TLS_NEVER; }` (575-577) cannot run, the property
   being an `int`. The MySQL one is `$flags[PDO::MYSQL_ATTR_SSL_VERIFY_SERVER_CERT]` in
   `new PDO`'s options array (`lib/database.php:108-109`), set only when the configured
   `$db_ssl_verify_server_cert` is truthy. A query for TLS settings sees neither (judgement
   call 6; Limits 3).
4. **Cacti's `splice_rrd.php` writes values into SQLite SQL text.** `loadTable` (1067) builds
   `INSERT … VALUES $sql` from the flattened `rrdtool dump` records of the RRD file the CLI's
   arguments name (`$oldrrd`, 127), and `getOldRRDValue` (468) interpolates `$cf` and `$dsnum` into a `SELECT`, both on
   an in-memory database (`new SQLite3(':memory:')`, 1041). The points are the overlay's
   (Measurements); the data is a local file's dump, not a request. Not followed further.
5. **FreshRSS lets SQL text call `preg_match`.** `EntryDAOSQLite::registerSqlFunctions`
   (`app/Models/EntryDAOSQLite.php:49`) registers `regexp` with `createFunction` or
   `sqliteCreateFunction` when the SQL holds ` REGEXP `; its callable runs
   `preg_match($pattern, $text)` with the pattern the query binds. Registrations are excluded
   (judgement call 10), so no point links the search's pattern to the regular expression run.
   Not followed further.

### Judgement calls

Each is kept as classified until the user confirms it (C97's per-slice confirmation, recorded
in `04-slices.md` as C120 says, as slices 8-11). The cost names what a query loses or gains;
`tools/compose.py`'s default sources are http-request, cli-arg, env and ipc (L48), so a source/database or source/network point joins
no default `source-sink` pair, and a source and a sink with the same line and api are one call
(`point()` L79-L80, L91).

1. **SQL TEXT is the sink; a bound value is not.** The calls that take SQL text are
   sink/sql on it: `PDO::exec`, `query` and `prepare`; mysqli's `query`, `real_query`,
   `multi_query`, `prepare`, `execute_query` and their functions, `mysqli_stmt::prepare`,
   `mysqli_stmt_prepare` and `new mysqli_stmt($link, $sql)`; `pg_query`, `pg_exec`,
   `pg_query_params`, `pg_prepare` and the `pg_send_*` forms; `oci_parse`; `odbc_exec`,
   `odbc_do` and `odbc_prepare`; SQLite3's `exec`, `query`, `querySingle` and `prepare`. The
   executes of a prepared statement and every bind are excluded: `PDOStatement::execute`,
   `bindValue`, `bindParam`, mysqli's `execute`, `bind_param` and `send_long_data`,
   `pg_execute`, `pg_send_execute`, `oci_execute`, `oci_bind_by_name`, `odbc_execute`,
   `SQLite3Stmt::execute`, `bindValue`, `bindParam`.
   - Measured: with PDO's sqlite driver and with SQLite3, a value bound through `execute` or
     `bindValue` matched no row as the injection string `two' OR '1'='1`
     (`files-12/pdo-probe.out` (4), `sqlite-probe.out` (4)). `PDO::exec` and `SQLite3::exec`
     ran every `;`-separated statement; `PDO::query` and `prepare` the first only; `SQLite3::query`
     the first when its result was kept and every one when it was not (`pdo-probe.out` (2),
     `sqlite-probe.out` (2)). mysqli, pgsql, oci8 and odbc need a server or a driver and are
     not probed; their labels rest on the stubs and the precedent.
   - The args name the SQL text, never the connection or statement handle. pg_query,
     pg_exec, pg_query_params, pg_escape_* and pg_lo_import take the connection first and,
     in the deprecated form, none: the args list gives the position with the connection
     (`[1]`), and the note says the SQL is argument 0 without it. The form matches every call of
     the function whatever its argument count, so `pg_query($sql)` gets the point too (the
     sink fixture holds both).
   - Precedent: `database/sql.DB.Exec`, `Prepare`, `Query` (go.yaml L274, L276, L278) and
     `java.sql.Connection.prepareStatement` (java.yaml L894) are sink/sql;
     `database/sql.Stmt.*` (go.yaml L1293), `java.sql.PreparedStatement.*` (java.yaml L3174) and
     `sqlite.StatementSync.run` (javascript.yaml L2099) are excluded, the values being bound.
   - On the corpora: FreshRSS's 122 `bindValue` and 58 `execute` oracle site lines, and
     Cacti's 1 `execute`, get no point (`files-12/counts.out` (a)).
   - Cost as classified: `source-sink` pairs a request value with the call that compiles the
     statement, wherever the value goes; a value that reaches only a bind still lists the
     function if the same function holds a sink/sql. `tools/compose.py`'s `sink-sanitizer`
     query (`q_sink_sanitizer`, L98-L104) clears a function only for a sanitizer point, of any
     facet, and the binds carry none, so every function that prepares SQL and binds its values
     is on `sink − sanitizer` as classified: +overlay, FreshRSS 79 of its 79 sink/sql functions
     (52 of them hold a `PDO.PDO.prepare` point, 58 points in all, `files-12/recall12.out`: 1 found and 57 extra) and Cacti 8 of 8; map alone,
     3 of 3 and 2 of 2 (`files-12/sql-sanitizer12.out`). The list does not tell a
     parameterized statement from a concatenated one. Cost of the alternative (execute and the binds sink/sql): every
     parameterized query would be a second SQL sink on its data, and `sink − sanitizer` would
     list the same functions with one more point each. The alternative of labelling the binds
     sanitizer/escape-sql is judgement call 23.

2. **The rows read back are source/database; a cursor move, a bind of a result variable and
   column metadata are not.** `PDOStatement::fetch`, `fetchAll`, `fetchColumn`, `fetchObject`
   and `getIterator`; `mysqli_result`'s `fetch_*` and `getIterator`, the `mysqli_fetch_*`
   functions, `mysqli_stmt::fetch` and `mysqli_stmt_fetch`; `pg_fetch_*`, `pg_result`;
   `oci_fetch*`, `oci_result` and the old aliases; `odbc_fetch_array`, `odbc_fetch_object`,
   `odbc_fetch_into`, `odbc_result`; `SQLite3Result::fetchArray` and `fetchAll`;
   `SQLite3::querySingle` and `pg_select` and `pg_copy_to` (each also sink/sql).
   - Excluded: `PDOStatement::bindColumn`, `mysqli_stmt::bind_result`, `oci_define_by_name`
     (the fetch fills the bound variable: the fetch is the point); `odbc_fetch_row` (a cursor
     move; `odbc_result` reads); field and column metadata.
   - Precedent: `database/sql.Rows.Scan` (go.yaml L284), `sqlite3.Cursor.fetchone` (python.yaml
     L1967), `sqlite.StatementSync.all` (javascript.yaml L875), and for a call that runs SQL and
     returns rows, `github.com/jmoiron/sqlx.DB.Get` (go-ext-sqlx.yaml L16) with both labels.
   - A `foreach` over a `PDOStatement` or `mysqli_result` yields the rows with no call to match:
     it gets no point (Limits).
   - On the corpora: FreshRSS's 16 `fetchAll` and 7 `fetch` site lines and Cacti's 2 and 1 get a
     point with the overlay; map alone Cacti's 3 do and FreshRSS's 23 do not, each on a
     statement its `Minz_Pdo` made (`files-12/recall12.out`; Limits 5).
   - Cost as classified: source/database is not in compose.py's EXTERNAL (L48), so a stored
     value reaching a sink (second-order injection) is not on `source-sink` by default; it is
     with `--all-sources`. Cost of the alternative (the binds and `odbc_fetch_row` labelled
     too): a second point per row read, on a call that returns no data.

3. **Connections: the network clients are sink/net-outbound on the destination; SQLite's and
   dba's opens are sink/file-write on the path; a connection object with no destination is no
   point.**
   - sink/net-outbound: `new PDO`, `PDO::connect` and the 8.4 driver classes `Pdo\Mysql`,
     `Pgsql`, `Dblib`, `Firebird`, `Odbc` on the DSN; `new mysqli`, `mysqli::connect`,
     `real_connect`, `mysqli_connect`, `mysqli_real_connect` on host, port and socket;
     `pg_connect`, `pg_pconnect` on the connection string; `oci_connect`, `oci_pconnect`,
     `oci_new_connect` and the old aliases on the connection string; `odbc_connect`,
     `odbc_pconnect` on the DSN; `ldap_connect` on the URI and port.
   - sink/file-write: `new SQLite3`, `SQLite3::open`, `new Pdo\Sqlite` on the path or DSN,
     `dba_open` and `dba_popen` (judgement call 13).
   - Excluded: `mysqli_init` and the deprecated `mysqli::init`, whose object has no
     destination yet.
   - Measured against a TCP recorder on 127.0.0.1 that never answers (`files-12/net-db-probe.out`):
     `mysqli_init` sent nothing and `mysqli_real_connect` connected (3); `pg_connect` connected
     at the call and sent the user and database name (2); `new PDO('mysql:…')` connected in the
     constructor (4); `ldap_connect` sent nothing, and the first operation, `ldap_bind`,
     connected (1). `new PDO('sqlite:path')` and `new SQLite3(path)` created the file
     (`pdo-probe.out` (1), `sqlite-probe.out` (1)). oci8 and odbc are not probed.
   - `ldap_connect` is mapped though it sends nothing, as `curl_init` (this map, slice 11
     judgement call 3), because it is where the destination is chosen; `mysqli_init` names
     none.
   - Precedent: `database/sql.Open` (go.yaml L282) and `java.sql.DriverManager.getConnection`
     (java.yaml L896) are sink/net-outbound on the DSN; `sqlite3.connect` (python.yaml L1968)
     and `sqlite.DatabaseSync` (javascript.yaml L859) are sink/file-write.
   - **`new PDO` departs from `sqlite3.connect` for a sqlite DSN**: it is net-outbound whatever
     the driver, so `new PDO('sqlite:' . $path)` is a net-outbound point on a file. On the
     corpora no sqlite DSN reaches the label: Cacti's two `new PDO` lines are MySQL DSNs, a unix
     socket and a host (`lib/database.php:127`, `:129`), and FreshRSS opens its PDO through its
     subclass `Minz_Pdo`, whose `extends PDO` line carries the class point and whose
     `parent::__construct` gets none (the `__construct` row is excluded).
   - Cost as classified: a sqlite DSN is a network point and no file point, so `sink/file-write`
     misses it; `sink/net-outbound` lists it. Cost of the alternative (`PDO` both net-outbound
     and file-write): every PDO connection would carry a file-write point too, a false file
     sink on every MySQL and PostgreSQL connection.

4. **The SQL escapes are sanitizer/escape-sql; the LDAP and ODBC-DSN escapes are excluded;
   `pg_unescape_bytea` is propagator/copy.**
   - sanitizer/escape-sql: `PDO::quote`, mysqli's `real_escape_string`, `escape_string`,
     `quote_string` (8.6) and their functions, `pg_escape_string`, `pg_escape_literal`,
     `pg_escape_identifier`, `pg_escape_bytea`, `SQLite3::escapeString`,
     `Pdo\Pgsql::escapeIdentifier`, and `pg_convert` (judgement call 14).
   - Measured: `PDO::quote("it's")` gave `'it''s'` with its quotes, `SQLite3::escapeString`
     `it''s` with none (`pdo-probe.out` (3), `sqlite-probe.out` (5)); `pg_escape_string` gave
     `it''s` with no connection open (deprecated), and `pg_escape_literal` refused
     (`net-db-probe.out` (5)). The others need a server.
   - Precedent: `java.sql.Connection.enquoteLiteral` and `enquoteIdentifier` (java.yaml L890,
     L889).
   - `ldap_escape` (Cacti 11 site lines) is excluded: no closed facet names an LDAP filter or DN,
     escape-sql is another context, and a new facet needs two languages (CLAUDE.md;
     `javax.naming.ldap.Rdn*`, java.yaml L3817, excluded for the same reason). Its three modes
     were measured (`net-db-probe.out` (6)). `odbc_connection_string_quote`,
     `_should_quote` and `_is_quoted` are excluded likewise (`net-db-probe.out` (8)).
   - Cost as classified: an escape that returns no quotes (mysqli, `escapeString`,
     `pg_escape_string`) is a sanitizer point whether or not the caller quotes it; LDAP
     injection has no sanitizer point, so `sink − sanitizer` lists every `ldap_search` whatever
     escapes its filter (Cacti's `ldap_escape` calls). Cost of the alternative (ldap_escape as
     escape-sql): a SQL sanitizer that guards no SQL, joining `sink/sql − sanitizer` wrongly.

5. **`fetchObject`, `FETCH_CLASS` and `FETCH_CLASSTYPE` are source/database only: no
   deserialize or reflection point.**
   - Measured (`pdo-probe.out` (5)-(7)): `fetchObject('Probe')` set the row's columns as
     properties before the constructor ran, and an undeclared one through `__set`;
     `FETCH_PROPS_LATE` ran the constructor first. With `FETCH_CLASS | FETCH_CLASSTYPE` the row's
     first column named the class: a class name the program defines was constructed and
     destructed, and an unknown name reached the autoloader, then gave `stdClass`.
     `FETCH_SERIALIZE` (deprecated) passed the column to the class's own
     `Serializable::unserialize`. The mode is a constant no generated form reads, as
     `curl_setopt`'s (slice 11 judgement call 2).
   - Precedent: `java.sql.ResultSet.getObject` (java.yaml L913) is source/database only.
   - On the corpora: no `fetchObject`, `setFetchMode`, `FETCH_CLASS` or `FETCH_SERIALIZE` line
     in either (`counts.out` (b) and (d)).
   - Cost as classified: a row whose first column names a class, read with `FETCH_CLASSTYPE`,
     has no sink/deserialize or reflection point, so `sink/deserialize` misses it. Cost of the
     alternative (sink/deserialize on every fetch): every row read would be a deserialize
     sink, burying the real ones.

6. **The option setters are excluded; mysqli's `ssl_set` is config/tls and sink/file-read.**
   `PDO::setAttribute`, `mysqli::options` and `set_opt` and their functions,
   `ldap_set_option` and `odbc_setoption` set one option chosen by a constant: TLS checks
   (`PDO::MYSQL_ATTR_SSL_VERIFY_SERVER_CERT`, `MYSQLI_OPT_SSL_VERIFY_SERVER_CERT`,
   `LDAP_OPT_X_TLS_REQUIRE_CERT`), `MYSQLI_OPT_LOCAL_INFILE`, an init command, timeouts, the error
   mode. No generated form reads the constant, as `curl_setopt` (this map, slice 11 judgement
   call 2, excluded). `mysqli::ssl_set` and `mysqli_ssl_set` name the client key, certificate,
   CA file, CA directory and cipher list of the next connect: config/tls on all five, and
   sink/file-read on the four paths (`args` 0-3 on the method, 1-4 on the function, the stub's
   `$key`, `$certificate`, `$ca_certificate`, `$ca_path`; `args12.out`).
   - Precedent: `ssl.SSLContext.load_verify_locations` (python.yaml L1982) is config/tls and
     sink/file-read on its `cafile` and `capath`; `load_cert_chain` (L1980) sink/file-read and
     crypto/key-material; `crypto/tls.LoadX509KeyPair` (go.yaml L220) the same two; `set_ciphers`
     (L1988) config/tls.
   - `ssl_set` returned `true` for four paths that do not exist (`files-12/ssl-set-probe.out`):
     a missing file made no difference at the call, so the files are read at the connect, as
     the stub's documentation says they are used for it. The file-read point is where the
     path is chosen, as `dba_open`'s file-write point is the open's (call 13).
   - **No crypto/key-material** on the key path: the facet is "generates, parses or exports a
     key" (`schema/roles.yaml` L98), and `ssl_set` parsed no key (the probe: a missing key file
     made no difference); the key is parsed
     at the connect, a sink/net-outbound point. `load_cert_chain` and `LoadX509KeyPair` load the
     key at the call. `http.server.HTTPSServer.keyfile` (python.yaml L917), a key path kept for
     a later load, is config/tls only.
   - On the corpora: FreshRSS 4 and Cacti 2 `PDO::setAttribute` site lines, Cacti 10
     `ldap_set_option` (`counts.out` (a)); neither corpus holds `ssl_set` (`grep -rl` over both: 0
     files). Cacti sets the LDAP certificate check
     with `ldap_set_option(null, LDAP_OPT_X_TLS_REQUIRE_CERT, $cert)` (`lib/ldap.php:608`) and
     the MySQL one as an options-array key to `new PDO` (`lib/database.php:108-109`): neither has
     a point (Findings 3).
   - Cost as classified: `ldap_set_option($l, LDAP_OPT_X_TLS_REQUIRE_CERT, LDAP_OPT_X_TLS_NEVER)`
     has no config/tls point, so a query for TLS settings misses a disabled check. Cost of the
     alternative (the setters config/tls): every error-mode and timeout setting a TLS point.
     A D18.8 entry (`tricky: true` with a `match:`) could read the constant with no generator
     change, as slice 11 measured for curl; none is written.
   - `ssl_set`'s labels: cost as classified, a key path from input is a file-read point, not a
     key-material one, so a key-material query misses where a MySQL client key is chosen. Cost
     of the alternative (config/tls only, the first run's choice, as `HTTPSServer.keyfile`): a
     CA or key path from input has no file-read point, against `load_verify_locations`, the
     precedent the notes cite. Cost of the other alternative (crypto/key-material as well, as
     `load_cert_chain`): a key-material point at a call that parses no key.

7. **`ldap_start_tls` is config/tls**, as `stream_socket_enable_crypto` (this map) and
   `smtplib.SMTP.starttls` (python.yaml L1891). It **departs from
   `javax.naming.ldap.StartTlsResponse.*`** (java.yaml L3820), whose `negotiate` is excluded.
   Cacti calls it once (`counts.out` (a)). Cost as classified: a config/tls point where the
   connection is upgraded; with the peer check set by `ldap_set_option` (call 6), the point
   does not say whether the certificate is checked. Cost of the alternative: no point marks
   where an LDAP connection gets TLS.

8. **The COPY and large-object transfers: the table and column names are sink/sql, a client
   file path sink/file-read or file-write, the rows sent are data.**
   - `pg_copy_from` sink/sql on the table; `pg_copy_to` sink/sql and source/database;
     `PDO::pgsqlCopyFromArray`, `pgsqlCopyToArray` and their `Pdo\Pgsql` names sink/sql on
     the table and fields, the `*ToArray` ones also source/database; the `*FromFile` and
     `*ToFile` ones also sink/file-read or file-write on the file.
   - `pg_lo_import` (and `pg_loimport`) sink/file-read, `pg_lo_export` (and `pg_loexport`)
     sink/file-write on the client path; `OCILob::import`, `saveFile`, `ociSaveLobFile`
     sink/file-read, `export`, `writeToFile`, `ociWriteLobToFile` sink/file-write.
   - Excluded: `pg_lo_write`, `pg_put_line`, `pg_put_copy_data` (bytes stored, never parsed as
     SQL; `sqlite3.Blob.write`, python.yaml L17614).
   - Precedent: `gorm.io/gorm.DB.Table` (go-ext-gorm.yaml L46) is sink/sql on a table name;
     `os.ReadFile` and `os.Create` (go.yaml L942, L915).
   - Not probed (each needs a server); the stubs' documentation says the file is on the
     client. Whether the path goes through PHP's stream layer is judgement call 24.
   - Cost as classified: a table name from a request is a SQL sink; the rows are not. Cost of
     the alternative (the COPY calls excluded): a table name composed from input has no point.

9. **`loadExtension` is sink/code-eval**, on `SQLite3` and `Pdo\Sqlite` (`sqlite3.Connection.load_extension`,
   python.yaml L1958; `sqlite.DatabaseSync.loadExtension`, javascript.yaml L865; `plugin.Open`,
   go.yaml L1007). Measured on 8.5.12: `SQLite3::loadExtension` refused under `-n` with
   `sqlite3.extension_dir` unset, and with it set loaded only from that directory, refusing a
   `../` name (`sqlite-probe.out` (6), (6b)); `Pdo\Sqlite::loadExtension` handed an absolute
   path to the loader with no directory setting (`pdo-probe.out` (9)). Neither corpus calls
   either. Cost as classified: a sink on a call that a default configuration refuses
   (SQLite3's). Cost of the alternative (only `Pdo\Sqlite`'s): the label would depend on an
   ini setting no pattern reads.

10. **SQLite's authorizer is guard/authz; the function, aggregate and collation registrations,
    the notice callback and the LDAP rebind callback are excluded.**
    - `SQLite3::setAuthorizer` and `Pdo\Sqlite::setAuthorizer`: a DENY for a read refused the
      query (`sqlite-probe.out` (9), `pdo-probe.out` (11)) (`sqlite3.Connection.set_authorizer`,
      python.yaml L1959; `sqlite.DatabaseSync.setAuthorizer`, javascript.yaml L867).
    - `createFunction`, `createAggregate`, `createCollation` and the `sqliteCreate*` forms
      register a PHP callable SQL can call by name (`sqlite-probe.out` (10), `pdo-probe.out`
      (12)): excluded as `sqlite3.Connection.create_function` (python.yaml L17632) and
      `sqlite.DatabaseSync.function` (javascript.yaml L2084). FreshRSS registers one,
      `regexp`, with `Pdo\Sqlite::createFunction` or `sqliteCreateFunction`
      (`app/Models/EntryDAOSQLite.php:56`, `:63`; the oracle typed the second, 1 site line): its
      callable runs `preg_match` on the pattern the SQL's `REGEXP` operand supplies.
    - Cost as classified: the authorizer is a guard point; a callable SQL text can reach has no
      point, so nothing links FreshRSS's SQL `REGEXP` to the `preg_match` its callable runs. Cost
      of the alternative (the registrations code-eval): a code-eval sink on a call whose
      argument is the program's own callable.

11. **LDAP: every request is sink/net-outbound on the DN, filter and values; what the
    directory returns is source/network.**
    - sink/net-outbound: `ldap_search`, `ldap_list`, `ldap_read` (base and filter), `ldap_add`,
      `ldap_modify`, `ldap_modify_batch`, the `ldap_mod_*` forms, `ldap_delete`,
      `ldap_rename`, their `_ext` forms, `ldap_compare`, `ldap_exop`, `ldap_exop_sync`,
      `ldap_exop_refresh`, `ldap_exop_passwd`, `ldap_exop_whoami`, the binds (call 12).
    - source/network: `ldap_get_entries`, `ldap_get_attributes`, `ldap_get_values`,
      `ldap_get_values_len`, `ldap_get_dn`, `ldap_first_attribute`, `ldap_next_attribute`,
      `ldap_parse_reference`, `ldap_parse_exop`, and the replies of `ldap_exop_whoami` and
      `ldap_exop_passwd` (each also net-outbound).
    - Excluded: the entry and reference cursor (`ldap_first_entry`, `next_entry`, …),
      `ldap_parse_result` (diagnostics), errors, close and unbind, `ldap_explode_dn` and
      `ldap_dn2ufn` (a DN parser, `net-db-probe.out` (7)), the removed paged-result controls
      and `ldap_sort`, and the T.61 conversions.
    - Precedent: `javax.naming.directory.DirContext.search` (java.yaml L1353) is net-outbound
      and source/network on the call (its third label, sink/deserialize, is the JNDI
      returning-object decode of Java objects, java-map C98); `getAttributes` (L1350), `modifyAttributes` (L1351),
      `InitialLdapContext.extendedOperation` (L1368). The search filter is the
      LDAP-injection concern and no closed facet names it, as java.yaml's note says.
    - **Departs from java.yaml L1353 in one way**: the search's source/network is on the
      readers (`ldap_get_entries`), not on `ldap_search`, which returns a result handle.
    - Cost as classified: a filter from a request on `ldap_search` is a net-outbound sink,
      not an injection-specific one, and source/network joins no default pair. Cost of the
      alternative (source/network on `ldap_search` too): a source on a handle, beside the
      readers' points.

12. **`ldap_bind`, `ldap_bind_ext` and `ldap_sasl_bind` are guard/authn as well as
    sink/net-outbound.** The bind sends the DN and password (in clear on `ldap://`: the
    recorder read both, `net-db-probe.out` (1)), and the directory's answer is how PHP
    programs authenticate a user against LDAP; Cacti's `lib/ldap.php` does (Reads).
    `ldap_sasl_bind`'s `args` are the DN, password, mechanism, realm and the two identities
    for net-outbound (all sent; its `props` are local SASL options) and the same less the
    mechanism for the guard: the mechanism names how the server checks, and is no credential.
    - **Supporting precedent**: `com.sun.security.auth.module.LdapLoginModule.login` and
      `Krb5LoginModule.login` (java.yaml L118, L117) are guard/authn, a login against a
      directory; `crypto/subtle.ConstantTimeCompare` (go.yaml L184) and `hmac.compare_digest`
      (python.yaml L855) are guard/authn as a check's primitive.
    - **Contrary precedent**: `javax.naming.InitialContext`, `directory.InitialDirContext` and
      `ldap.InitialLdapContext` (java.yaml L1331, L1354, L1367) bind with the credentials in
      their environment and are sink/net-outbound only; `InitialLdapContext.reconnect` is
      excluded (L3812, the class's glob). So are `ftp.ftp_login` (this map), `ftplib.FTP.login`
      (python.yaml L10713), `imaplib.IMAP4.login` (python.yaml L11391) and `smtplib.SMTP.login`
      (python.yaml L16875), excluded as the program's own login. A bind is used both ways: as
      the program's service account (no guard) and with the user's own DN and password (a
      guard). The label cannot tell them apart.
    - On Cacti the label is right on 1 of its 5 bind sites (`counts.out` (a); each read):
      `Authenticate` binds with the user's DN and password (`lib/ldap.php:752`); the other four
      bind the configured service account (`:901`, `:1199`, `:1322`) or anonymously (`:903`)
      to search.
    - Cost as classified, measured (`files-12/guard-entry12.out`): `tools/compose.py`'s one
      guard query is `entrypoint-guard` (`q_entrypoint_guard`, L107-L113), and the PHP map's
      15 entrypoint entries are signal, SOAP, socket, console-event and COM-event registrations. On Cacti
      the 5 bind sites are in 4 functions (`Authenticate`, `ResolveGroupMemberships`, `Search`,
      `Getcn`), none of which holds an entrypoint: its 16 entrypoint functions each hold
      `pcntl_signal` (15 script files and `LegacyScriptCommand::__construct`). FreshRSS has
      neither a bind nor an entrypoint. So no PHP query result changes today, +overlay or map
      alone: `entrypoint-guard` lists 16 Cacti functions with the binds as guards and 16
      without. What does change is the guard list a reader reads: 4 of Cacti's 5 guard/authn
      points are service-account or anonymous binds, not a user's login.
    - Cost of the alternative (net-outbound only, as `InitialDirContext`): no query result
      changes today either; a reader of the guard points sees none at a PHP program's LDAP
      login (`Authenticate`'s `:752`, the call that checks the user's directory password), and
      `entrypoint − guard` would list such a function if an entrypoint ever shared it.

13. **dba: `dba_open` and `dba_popen` are sink/file-write on the path; `dba_insert`,
    `dba_replace` and `dba_delete` sink/file-write on the key and value; `dba_fetch`,
    `dba_firstkey` and `dba_nextkey` source/file-read.** `dba_open(…, 'c')` created the file,
    and its keys and values were in it (`dba-probe.out` (2)); after `dba_insert` and
    `dba_sync`, before close, the file held the value, and after `dba_delete` a reopened file
    no longer returned the key, though the flatfile handler left its bytes (6); the inifile
    handler opened an ordinary ini file read-only and returned `[db]password` (3). The open's
    mode decides read or write; the open's label takes write, the consequential case, as
    `dbm.open` (python.yaml L449) and `os.OpenFile` (go.yaml L938). `dba_open` goes through
    PHP's stream layer but needs a stream it can cast to a file descriptor: `compress.zlib://`
    failed both ways (`stream-probe.out` (3), (4)). Neither corpus calls dba.
    - The writes follow this map's writes to an open handle: `standard.fwrite`, `fputs` and
      `fputcsv` (maps/php.yaml L600, L595, L594) and `SPL.SplFileObject.fwrite`
      (L162) are each sink/file-write with their own `args`, as `os.File.Write`
      (go.yaml L927) and `typing.IO.write` (python.yaml L2274). `args`: the key and value for
      `dba_insert` and `dba_replace` (`[0, 1]`, the stub's `$key`, `$value`), the key for
      `dba_delete` (`[0]`); the handle is last (`args12.out`).
    - Cost as classified: a read-only open is a file-write point, and every store is a
      file-write point of its own, beside the open's. Cost of the alternative for the open
      (file-read): a create or truncate has no write point.
    - **The excluded alternative for the writes** (the first run's choice: excluded, the point
      being the open's): a key or value from input stored in a dba file has no point where it
      is written, only at the open, which may be in another function; `source ∩ sink` would
      miss a function that only stores. That choice cited `fwrite` as if its point were the
      open's; it is not (the lines above), and `dbm` writes by subscript, which has no item to
      cite (`dbm.open`'s object, python.yaml L449).

14. **`pg_insert`, `pg_update`, `pg_delete` and `pg_select` are sink/sql on the table;
    `pg_select` also source/database; `pg_convert` sanitizer/escape-sql on the values.** They
    build the statement from the table name and the array's keys as column names; the stubs'
    documentation says the values are converted for the column types unless
    `PGSQL_DML_NO_CONV` is given, and `PGSQL_DML_STRING` returns the statement instead.
    Precedent: `gorm.io/gorm.DB.Table` (go-ext-gorm.yaml L46) sink/sql on the table, while
    gorm's `Updates` and `Create*` (go-ext-gorm.yaml L68, L71) are excluded as values.
    Not probed (a server is needed). Cost as classified: the keys of a request array passed
    whole (`pg_insert($c, 't', $_POST)`) are column names in the statement, which the args
    (`[1]`, the table) do not name; the point is on the call. Cost of the alternative
    (excluded, as gorm's `Create`): a table name from input has no point.

15. **Large objects and BLOB streams are source/database.** `SQLite3::openBlob`,
    `Pdo\Sqlite::openBlob`, `PDO::pgsqlLOBOpen`, `Pdo\Pgsql::lobOpen`, `pg_lo_read`,
    `pg_lo_read_all` and the old aliases, `OCILob::read` and `load`, `ociLoadLob`.
    `openBlob` returned a stream whose `fread` read the cell's bytes (`sqlite-probe.out` (8),
    `pdo-probe.out` (10)). Precedent: `sqlite3.Blob.read` (python.yaml L1951). **Departs from
    `sqlite3.Connection.blobopen`** (python.yaml L17627), excluded: PHP's open returns a
    stream whose reads are `fread`, which carries only its own generic point (slice 10), so
    the open is the only place to mark. Cost as classified: a source on an open whose stream
    may only be written. Cost of the alternative: a BLOB read has no database point.

16. **Debug writers: `PDOStatement::debugDumpParams` and `odbc_result_all` are
    sink/html-render; `pg_trace` sink/file-write; `mysqli_debug` excluded.**
    `debugDumpParams` wrote the SQL text and the parameters' names and types to the output
    (`pdo-probe.out` (8)), as `debug_print_backtrace` (this map, slice 9) and
    `cgitb.handler` (python.yaml L323). `odbc_result_all` (deprecated in 8.1) prints the rows
    as an HTML table; it is also source/database; the escaping is not documented and not probed
    (no driver). `pg_trace` writes the protocol trace to the path (stubs; not probed).
    `mysqli_debug` returned true and wrote no file for an `o,<file>` option on this build
    (`net-db-probe.out` (9)), so it is excluded on what was measured. Cost as classified: an
    information disclosure only through the output; a trace to a file is a file-write.

17. **A NOTIFY payload is source/database**: `pg_get_notify`, `PDO::pgsqlGetNotify` and
    `Pdo\Pgsql::getNotify` return what another database session sent with `NOTIFY` (stubs;
    not probed). Cost: it joins no default pair, as call 2. Alternative (source/ipc): it would
    join `source-sink` by default; another session of the same database is not a local
    process.

18. **oci8 is classified from the stubs only.** It was removed from core in 8.4 and is not
    in the pinned 8.5.12, so no oci8 label is probed; the labels follow the other drivers
    (calls 1-3, 8, 15), and `oci_password_change` follows call 21.

19. **Class rows.** `SQLite3Stmt` and `SQLite3Result` are excluded: their constructors are
    private on 8.5.12, `new SQLite3Stmt` threw (`sqlite-probe.out` (4)). `mysqli_result`,
    `PDOStatement`, `PDORow` and `OCILob` are excluded as made by the library. `mysqli_stmt` is
    sink/sql: `new mysqli_stmt($link, $query)` prepares its SQL (stubs; not probed).

20. **Metadata and catalogue calls are excluded**: `pg_meta_data`, the odbc catalogue
    functions (`odbc_tables`, `odbc_columns`, …), the field and column metadata, as
    `java.sql.DatabaseMetaData*` (java.yaml L3166). Their arguments are patterns for the
    driver's catalogue calls, not SQL text. Cost: a table-name pattern from a request has no
    point.

21. **Password changes and re-authentication are excluded**: `mysqli::change_user`,
    `mysqli_change_user`, `pg_change_password` (8.4), `oci_password_change` and
    `ocipasswordchange`, as `ftp.ftp_login` (this map) and `ftplib.FTP.login` (python.yaml
    L10713): the program's own credentials, and the server decides. `oci_password_change`
    given a database name also connects there; that form has no point (oci8 unprobed). Cost:
    a password-change endpoint has no point marking the change; it differs from
    `ldap_exop_passwd`, mapped as a directory request (call 11).

22. **`ldap_compare` is sink/net-outbound only, not guard/authz** (the label review's
    disagreement a). It asks the directory whether an entry's attribute holds a value and
    returns `true`, `false` or `-1`; its `args` are the DN, attribute and value (`[1, 2, 3]`).
    - On the corpora: Cacti's 3 sites, each read (`lib/ldap.php:760`, `:773`, `:775`), are in
      `Authenticate`, after the user's bind at `:752`: with `group_require` set, each asks
      whether the configured group's member attribute holds the user's DN (`:760`, `:773`) or
      user name (`:775`), and a `false` refuses the login (`InsufficientAccess`, `:782-789`).
      That is an access decision. The same function's fallback, `isUserInLDAPGroup`
      (`:1400-1418`), makes the same decision with `ldap_search` and a `memberOf` filter.
      FreshRSS has none.
    - Precedent for guard/authz: `java.security.AccessController.checkPermission` (java.yaml
      L773) and `globalThis.NodeJS.ProcessPermission.has` (javascript.yaml L576), checks of a
      permission; `javax.xml.ws.WebServiceContext.isUserInRole` (java.yaml L1665), a role-membership
      check whose boolean gates control flow, the closest to Cacti's group gate, and
      `java.security.acl.Acl.checkPermission` (L817); `crypto/subtle.ConstantTimeCompare` (go.yaml L184), a primitive labelled by
      the decision it serves. Against: `javax.naming.directory.DirContext.search` (java.yaml
      L1353), a directory query used the same way, carries no guard label (it is
      sink/net-outbound, sink/deserialize and source/network), and `ldap_search` here carries
      none either (call 11).
    - Cost as classified: a query for authz guards misses Cacti's group gate, 3 sites in 1
      function. `entrypoint-guard`, the one guard query, does not change: `Authenticate` holds
      no entrypoint, and already holds a guard (the bind at `:752`; `guard-entry12.out`).
    - Cost of the alternative (guard/authz as well): every compare is an authz point, a compare
      of any attribute for any purpose included, and the membership check written with
      `ldap_search` (`isUserInLDAPGroup`) still has none, so the label would mark one of the
      two ways a PHP program checks a group.

23. **The bound values are not sanitizer/escape-sql** (the label review's disagreement b; call
    1). `schema/roles.yaml` L55 defines escape-sql as "escapes or parameterizes for SQL", so a
    bind (`PDOStatement::bindValue`, `bindParam`, `mysqli_stmt::bind_param`,
    `SQLite3Stmt::bindValue`, `oci_bind_by_name`), an `execute` given the values, and the
    values of `pg_query_params` and `pg_execute` could be sanitizer points on the value.
    - Precedent that excludes them: `database/sql.Stmt.*` (go.yaml L1293) and
      `java.sql.PreparedStatement.*` (java.yaml L3174), the values bound as data; no earlier
      map labels a bind a sanitizer. They stay excluded, the user's call.
    - Measured (`files-12/sql-sanitizer12.out`, from a name-only scan of the bind calls,
      `binds12.yaml`, kept only on an oracle site of a bind id): FreshRSS has 179 oracle bind
      site lines (`bindValue` and `execute`; 140 match the name-only pattern, the other 39
      being `execute()` with no values) and Cacti 1 (an `execute()` with none).
    - Cost as classified: `sink − sanitizer` lists every function that prepares and binds
      (call 1): +overlay, FreshRSS 79 of 79 sink/sql functions and Cacti 8 of 8.
    - Cost of the alternative: 49 of FreshRSS's 79 would leave the list (+overlay), and of
      Cacti's 8, 0 by the oracle's type and 3 by name: `db_execute_prepared`
      (`lib/database.php:576`), whose `$query->execute($params)` (`:662`) is on a statement
      from a `mixed` parameter's `prepare` (`:650`), and `save_packager_metadata` and
      `get_packager_metadata` (`lib/package.php:68`, `:170`), whose `SQLite3Stmt::bindValue`
      lines (`:75-85`, `:176`) are on the statement `$cnn->prepare(…)` returns, `$cnn` being
      a `SQLite3` the oracle types `mixed` (Measurements). The first is the helper that
      prepares the SQL text its callers pass (`:650`), so its leaving hides a sink/sql point
      on caller-supplied text. `q_sink_sanitizer` (`tools/compose.py` L98-L104) clears a
      function for any sanitizer point, not one on the sink's argument, so a function that
      binds one value and concatenates another into the text leaves too. A bind would also
      be a sanitizer whose `args` name the value, never the SQL text the sink takes.

24. **No `path=` rows are added for the client-file database calls** (the label review's
    disagreement e). `PDO::pgsqlCopyFromFile` and `pgsqlCopyToFile` (and their `Pdo\Pgsql`
    names), `pg_trace`, `pg_lo_import`, `pg_lo_export` and `OCILob::export`/`import` take a
    client path. The review recalls from php-src that some open it through PHP's stream layer,
    so a `https://` or `phar://` name would be fetched or parsed with no stream point.
    - Not measured: the pinned 8.5.12 has `pgsql` and `pdo_pgsql` (`php -n -m`), but each call
      needs a connection to a server, which the brief does not allow; `oci8` is not in the build
      (call 18); php-src is not in the repository or the machine. `pg_lo_import` and `pg_trace`
      run after a connect too.
    - A `path=` row is not a map field: `build/lang/php.py` L507-L559 (`_stream`) reads the
      argument indexes from the surface's `path=` detail, which `build/surface_php.py` takes
      from the hash-pinned `tools/oracle/php/paths.tsv` (C18, C45, C49, C93). Adding one is a
      `tools/` edit and a surface change, outside this slice's files.
    - Cost as classified: a stream URL literal at one of these calls gets no stream point; the
      call keeps its own sink/file-read or sink/file-write point on the path (call 8). Cost of
      the alternative (rows in `paths.tsv`): each row puts every stream row's literal at that
      argument, so if a call does not go through the stream layer (as `new SQLite3` does not,
      `stream-probe.out` (1)) the point is false; unmeasured either way. Limits 7.

## Limits

1. **Most group-12 labels have 0 corpus sites.** Neither corpus uses mysqli, pgsql's functions,
   oci8, odbc or dba (`counts.out` (c): FreshRSS's 7 `pg_` lines are SQL text inside its
   PostgreSQL queries, `pg_total_relation_size` and `pg_database_size`, and its 1 `sqlite_`
   line `sqlite_version()` in SQL). FreshRSS uses PDO, Cacti PDO, SQLite3 and LDAP
   (`counts.out` (a)). The rest is checked by fixtures and probes only.
2. **mysqli, pgsql, oci8, odbc and the LDAP operations other than connect and bind were not
   run.** Each needs a server or a driver, and the brief allows none; oci8 is not in the pinned
   8.5.12 (judgement call 18). Their labels rest on the stubs' documentation and the precedent;
   each note that says so names it.
3. **What the generated forms do not read**, each a call with no point or one whose point does
   not tell the case:
   - an option or attribute constant (`PDO::setAttribute`, `mysqli_options`,
     `ldap_set_option`; judgement call 6), and an options array's keys (Cacti's
     `PDO::MYSQL_ATTR_SSL_VERIFY_SERVER_CERT` in `new PDO`'s fourth argument, Findings 3);
   - a fetch mode (`FETCH_CLASS | FETCH_CLASSTYPE`, `FETCH_SERIALIZE`; judgement call 5);
   - a DSN's driver prefix (`new PDO('sqlite:…')` is net-outbound, judgement call 3);
   - `dba_open`'s mode (judgement call 13) and `pg_insert`'s flags (judgement call 14).

   A D18.8 entry (`tricky: true` with a `match:`) could read a literal constant with no
   generator change, as slice 11 measured for curl; none is written.
4. **Rows read without a call get no point**: `foreach ($stmt as $row)` over a
   `PDOStatement` or `mysqli_result`, and an OUT bind's variable after `oci_execute`
   (judgement call 2).
5. **A project's own database wrapper is reached only through the overlay.** FreshRSS's
   `Minz_Pdo extends PDO` overrides `prepare`, `query` and `exec`; a call on a receiver typed
   as the subclass gets no map-alone point (the generator's `bases=` walk follows the surface's
   classes only, slice 11 Limits 4), and the `extends PDO` line carries `PDO.PDO`'s class
   point. FreshRSS's 23 fetch sites are map-alone misses for this reason (Measurements).
6. **LDAP injection and LDAP escaping have no facet**: `ldap_search`'s filter is a
   net-outbound sink, and `ldap_escape` no sanitizer (judgement calls 4 and 11).
7. **Group 12 has no `path=` row, and the stream form's method names match any receiver.**
   - A stream literal at a database call's path gets no stream point. SQLite opens its file
     itself (`new SQLite3('compress.zlib://…')` and a `sqlite:` DSN with it failed to open,
     `stream-probe.out` (1), (2)), and `dba_open` needs a stream it can cast to a file
     descriptor (`compress.zlib://` failed, (3), (4)); other wrappers were not tried. The COPY,
     trace and large-object calls that take a client path are not measured (judgement call 24):
     if one opens it through the stream layer, a `https://` or `phar://` name there gets no
     stream point.
   - The other way round: slice 10's stream rule (`build/lang/php.py` L507-L559, `_stream`)
     takes its method forms from the surface's non-constructor `path=` rows, by member name
     only, as `$X->$M(…)` or `$K::$M(…)` on any receiver or class. The names are `open`
     (`XMLReader`, `ZipArchive`), `load` and `loadHTMLFile` (`DOMDocument`), `createFromFile`
     (`Dom\HTMLDocument`, `Dom\XMLDocument`), `file` (`finfo`) and `openUri` (`XMLWriter`), each
     at argument 0 (`coverage/php-api-surface.txt`). So any method with one of these names
     gets a stream point for a literal URL as its first argument: `SQLite3::open('https://…')`
     gets the `https://` row's net-outbound point though SQLite opens a relative path
     (`files-12/open-name.out`: lines 6 and 7, typed and untyped; `stream-probe.out` (5)), and
     so would a project's own `$cache->load('https://…')`. The constructor forms are by class:
     `new $K(…)` for the `path=` constructors' classes (`Phar`, `PharData`, the SPL directory
     iterators and `SplFileObject`) and their surface subclasses. The function forms are by
     name.
   - On the corpora: none of the 5 stream points on FreshRSS or the 5 on Cacti is on a
     method with one of these names; each is `file_get_contents` or `fopen` on a `php://`
     row (`files-12/stream-methods12.out`).
8. **Functions read before are not re-read** (C105), as slice 11 Limits 6.

## Deviations

1. **`witness-12.sh`** (new, outside row 12's file list): `witness-11.sh` with N=12, the logs
   named `w12-*`, `witness-12.sh` and `slice-12.md` in its comments and usage, and step (1)'s
   expected count 802. Nothing else changed (`diff` of the two: 15 lines, each one of these).
2. **`evidence/files-12/`** (new, outside row 12's file list): the probes, counts and checks the
   map's notes, the reads and this file cite. Each probe runs with `$PHP_BIN -n`, exit 0, its
   output kept beside it, with no machine path in it (a grep for `Users`, `/private` and `/var/`
   over the `.out` files printed 0 each). `net-db-probe.php` talks only to a TCP listener it
   opens on 127.0.0.1 and closes; its "password" is the probe's own string.
3. **`files-12/stub-params.php` fixes slice 11's parser**: a `function` token not followed by a
   name, as sqlite3's `const FUNCTION = 31;` (`sqlite3.stub` line 122), printed
   `SQLite3.open` as `SQLite3.=`; such a token is now skipped. **`args12.py` differs from
   `args11.py` twice**: a parameter the stub declares once per PHP version range (48 lines of
   `stub-params.tsv` repeat a name, e.g. `pg_query $connection,$connection,$query`) counts once,
   at its first position, and a class that declares no constructor (the 8.4 `Pdo\…` driver
   classes) takes its first base's, from `bases=` in the surface.
4. **The map changed after `make generate` by one exclusion reason.** `PDO.PDO.lastInsertId`'s
   reason had cited go.yaml L1292 as if its reason named `Result.LastInsertId`; it now says the
   id falls under that glob. No rule, fixture or coverage field carries an exclusion's reason:
   `build/generate.py --check maps/php.yaml` printed `generated output matches maps/`
   (`scan-results/php-map/fix12/drift-php.txt`), and the regress, the rule tests and `make
   php-test` ran on rules identical to the current map's.
5. **The stream-row fixtures** (the brief's "positives at a `path=` argument and a negative off
   it"): group 12 has no `path=` row (0 of its 802 surface rows), so no group-12 call is a
   stream row's argument. The pair is written at a database opener instead: a literal
   `https://` URL at `new SQLite3(…)` gets no stream point, and at `file_get_contents`'s
   `path=` it does (tdd lines). `compress.zlib://`, the probe's wrapper, has no rule (slice 10
   excluded it), so the fixture uses `https://`.
6. **`tests/php/poi-guard.php`** is a new hand fixture: group 12 is the first PHP group with a
   guard entry, and `make generate` wrote the new `rules/php/poi-guard.yaml` and
   `tests/php/generated/poi-guard/`.
7. **`04-slices.md` is not edited** (the brief's file list excludes it), as slices 10 and 11.
   `docs/plans/express-map/.gate-3-review.json` is modified in the working tree and untouched
   by this slice.

## Checks run here

The first run's checks, kept as its record; fix round 1's are in `### Checks run here (fix
round 1)` below.

- `build/validate.py maps/php.yaml`: `ok (0 errors)`; `build/fmt_map.py --check maps/php.yaml`
  exit 0 (before `make generate` and again after the reason change, Deviations 4).
- `files-12/check12.py` against `git show 654811a:maps/php.yaml` (`check12.out`): (1) 802 ids,
  mapped 215, excluded 587, unreviewed 0; (2) 93 globs, 59 covering group 8, 19 group 10, 7
  group 11 and 8 group 12, none two groups; (3) no id outside group 12 changed; (4) 0 seed
  markers in group 12. Exit 0.
- `files-12/args12.py` (`args12.out`; the count line is its stderr): `checked 148 args lists,
  0 missing`, exit 0. Its first run printed `NOSIG` for the six 8.4 driver classes, which
  declare no constructor (Deviations 3). Every list was read beside the stub's names: each
  names the SQL text, the DSN, host, port or URI, a path, a DN, filter or value, or the data
  escaped, never a connection, statement or result handle, a mode or a flag. The `oci8`
  password-change entries had `[0]`, the connection handle in the common form; they are now
  excluded (judgement call 21).
- `files-12/cites12.py` (`cites12.out`): 64 distinct citations, 58 naming the cited api and 6
  read by hand, each a parse of a word before the name (`departs`, `and`, `under`, `DATA`)
  whose cited line is the api the note names (`sqlite3.connect`, `sqlite3.Connection.blobopen`,
  `smtplib.SMTP.login`, `javax.naming.ldap.StartTlsResponse.*`, `database/sql.*`,
  `sqlite3.Blob.write`): all right. The citations in this file were checked the same way (a
  scratch run of its regular expression over this file), and the "this map" ones by a grep of
  each id in `maps/php.yaml`.
- `make generate` (detached): 750.90 s (zsh `time`: 12:30.90 total), exit 0; load 8.81 / 7.64 /
  6.22 during it (no reading was taken before it started), 5.49 / 6.23 / 6.22 after
  (`scan-results/php-map/fix12/generate.log`, `generate-load-during.txt`,
  `generate-load-after.txt`).
  - `coverage/php-coverage.json`: 6016 symbols, mapped 693, excluded 2258, unreviewed 3065
    (slice 11's 482, 1671 and 3863, with group 12's 215 and 587, less the 4 seed entries
    already mapped).
  - `rules/php/`: 773 rules in 8 role files (547 at `HEAD`).
  - `git status` after it shows only `rules/php/`, `tests/php/generated/` and
    `coverage/php-coverage.json` among generated paths changed, `poi-guard` new in both.
- The hand fixtures, each `opengrep scan --test --timeout 0` on its regenerated role file:
  `poi-sink.php` 161/161, `poi-source.php` 63/63, `poi-sanitizer.php` 19/19,
  `poi-propagator.php` 17/17, `poi-config.php` 21/21, `poi-guard.php` 4/4,
  `poi-entrypoint.php` 10/10, `poi-crypto.php` 2/2 (`fix12/green-<role>.txt`).
- The positives' reds cover every group-12 id a hand fixture annotates (71 of group 12's 230
  rule ids, the four seed ids among them; the generated fixtures carry every one): each red's list equals the fixture's group-12
  `ruleid` ids (tdd lines).
- The PHP rule tests (`tools/test-rules.sh`'s loop restricted to `rules/php/`, a scratch copy,
  `--timeout 0`): `passed=16 failed=0 no-fixture=0`, every PHP rule with a positive, 12.87 s
  (`fix12/php-rule-tests.txt`).
- `make php-test` (detached): 689.44 s (zsh `time`: 11:29.44 total), exit 0; `Ran 119 tests …
  OK (skipped=2)` and `Ran 208 tests … OK (skipped=2)`; load 5.29 / 5.94 / 6.10 before, 6.31 /
  6.83 / 6.63 after (`fix12/php-test.txt`, `php-test-load-before.txt`).
- `make regress-php` (detached, timed): above.
- The probes, each rerun after its last edit: `sqlite-probe.php`, `pdo-probe.php`,
  `dba-probe.php`, `stream-probe.php` and `net-db-probe.sh` exit 0 (`net-db-probe.sh` 7.7 s
  wall); `counts.sh`, `open-name.sh`, `ss-group12.py` exit 0, and `counts.out` was identical
  before and after the regress.
- The classification witness's step (1) with N=12 (a scratch copy of its lines,
  `fix12/step1.txt`): `unreviewed exit=0`, `mapped exit=0`, `excluded exit=0`; want 802;
  unreviewed ∩ group 12: 0; decided ∩ group 12: 802; seed exit=0 and seed ∩ group 12: 0.
- The immutability check (the same copy, `fix12/step1.txt`): `diff=0`, `status=0`.
- The reads' key set: the 1 `- read:` key above equals `files-12/new-functions.tsv`, and with
  the earlier slices' reads covers both +overlay lists.
- Not run here, by the brief: `make check` and the witness itself.

## tdd lines

The positives' reds are runs against scratch rules built by `generate.build(...,
out_root=scan-results/php-map/fix12/r1/out)` from a copy of `maps/php.yaml` without group 12's
218 entries (fix round 1's re-run, `scan-results/php-map/fix12/r1/red-<role>.txt`; the first
run's, without 215, are `fix12/red-<role>.txt`; the copy has no guard role, so the guard red ran
on a file holding `rules: []`). Four of the sink red's ids are the seed's (C104):
`poi-php-sink-net-outbound--PDO-PDO` and `poi-php-sink-sql--PDO-PDO-exec`, `-prepare` and
`-query` were rules at `654811a`, and the red build deletes them with the rest of group 12's
entries, so their red shows that the fixture lines need those rules, not that the rules are
new. The negatives' reds are mutant role files, each the
regenerated role file with one rule's guard removed (`scan-results/php-map/fix12/mut/<name>.yaml`,
made by a scratch script; outputs `mut/red-<name>.txt`; fix round 1 rebuilt each from the
regenerated role files under `fix12/r1/mut/`). Every green is the run on the rules fix round 1's
`make generate` wrote (`fix12/r1/green-<role>.txt`), `opengrep scan --test --timeout 0 --config
rules/php/poi-<role>.yaml tests/php/poi-<role>.php`. Each red's "no YAML rule" list, or for the
guard its failing rule ids, equals the fixture's group-12 `ruleid` ids (sink 45, source 16,
sanitizer 7, propagator 1, config 3, guard 4; a scratch comparison).

tdd: hand sink fixture `tests/php/poi-sink.php`, group 12's positives (414-549: `new PDO`, `PDO::connect`, `new Pdo\Mysql` and its inherited `query`, `new Pdo\Sqlite` and `loadExtension`, `exec`, `query` and `prepare` through `new`, a typed parameter and a subclass, `debugDumpParams` on a producer's statement, `pgsqlCopyFromFile`'s two labels, `new SQLite3`, `exec`, `querySingle` and `loadExtension` on a typed parameter, mysqli through `new`, a typed parameter and the functions, `new mysqli_stmt`, `pg_connect`, `pg_query` with and without its connection, `pg_prepare`, `pg_insert`, the large-object import and export, `pg_trace`, oci8's connect and parse, odbc's connect, exec and `odbc_result_all`, `dba_open`, `dba_insert`, `dba_replace` and `dba_delete`, `mysqli::ssl_set` on a typed parameter and `mysqli_ssl_set` (sink/file-read), and LDAP's connect, bind, search, modify and whoami) — red: against scratch rules from the map without group 12's entries (`scan-results/php-map/fix12/r1/out/`): `[00.68][ERROR]: Found rule id mismatch - file=tests/php/poi-sink.php 'ruleid' annotation with no YAML rule=poi-php-sink-code-eval--PDO-Pdo_x5c_Sqlite-loadExtension, poi-php-sink-code-eval--sqlite3-SQLite3-loadExtension, poi-php-sink-file-read--PDO-PDO-pgsqlCopyFromFile, poi-php-sink-file-read--mysqli-mysqli-ssl__set, poi-php-sink-file-read--mysqli-mysqli__ssl__set, poi-php-sink-file-read--pgsql-pg__lo__import, poi-php-sink-file-write--PDO-Pdo_x5c_Sqlite, poi-php-sink-file-write--dba-dba__delete, poi-php-sink-file-write--dba-dba__insert, poi-php-sink-file-write--dba-dba__open, poi-php-sink-file-write--dba-dba__replace, poi-php-sink-file-write--pgsql-pg__lo__export, poi-php-sink-file-write--pgsql-pg__trace, poi-php-sink-file-write--sqlite3-SQLite3, poi-php-sink-html-render--PDO-PDOStatement-debugDumpParams, poi-php-sink-html-render--odbc-odbc__result__all, poi-php-sink-net-outbound--PDO-PDO, poi-php-sink-net-outbound--PDO-PDO-connect, poi-php-sink-net-outbound--PDO-Pdo_x5c_Mysql, poi-php-sink-net-outbound--ldap-ldap__bind, poi-php-sink-net-outbound--ldap-ldap__connect, poi-php-sink-net-outbound--ldap-ldap__exop__whoami, poi-php-sink-net-outbound--ldap-ldap__modify, poi-php-sink-net-outbound--ldap-ldap__search, poi-php-sink-net-outbound--mysqli-mysqli, poi-php-sink-net-outbound--mysqli-mysqli__connect, poi-php-sink-net-outbound--mysqli-mysqli__real__connect, poi-php-sink-net-outbound--oci8-oci__connect, poi-php-sink-net-outbound--odbc-odbc__connect, poi-php-sink-net-outbound--pgsql-pg__connect, poi-php-sink-sql--PDO-PDO-exec, poi-php-sink-sql--PDO-PDO-pgsqlCopyFromFile, poi-php-sink-sql--PDO-PDO-prepare, poi-php-sink-sql--PDO-PDO-query, poi-php-sink-sql--mysqli-mysqli-multi__query, poi-php-sink-sql--mysqli-mysqli-query, poi-php-sink-sql--mysqli-mysqli__query, poi-php-sink-sql--mysqli-mysqli__stmt, poi-php-sink-sql--oci8-oci__parse, poi-php-sink-sql--odbc-odbc__exec, poi-php-sink-sql--pgsql-pg__insert, poi-php-sink-sql--pgsql-pg__prepare, poi-php-sink-sql--pgsql-pg__query, poi-php-sink-sql--sqlite3-SQLite3-exec, poi-php-sink-sql--sqlite3-SQLite3-querySingle` — green: `166/166: ✓ All tests passed`
tdd: poi-sink.php `$q = $other->query($sql);` (429) on an untyped receiver, as a project's own PDO wrapper, gives no `PDO.query` point — red: the mutant `r1/mut/pdoquery-untyped.yaml`, the rule as `$X->query(...)`: `165/166: 1 unit tests did not pass: ✖ poi-php-sink-sql--PDO-PDO-query missed lines: [], incorrect lines: [429, 471]` (471 is mysqli's `$m->query(…)`, which the typed rule also leaves alone) — green: the poi-sink.php run above, 166/166
tdd: poi-sink.php `$other->exec($sql);` (455) on an untyped receiver gives no `SQLite3.exec` point — red: the mutant `r1/mut/sqliteexec-untyped.yaml`, the rule as `$X->exec(...)`: `165/166: 1 unit tests did not pass: ✖ poi-php-sink-sql--sqlite3-SQLite3-exec missed lines: [], incorrect lines: [420, 455]` (420 is `PDO::exec` on a `PDO`) — green: the poi-sink.php run above, 166/166
tdd: poi-sink.php `$remote = new SQLite3('https://example.invalid/app.db');` (460) gives no `https://` stream point, the literal being at no `path=` argument, while its own `SQLite3` file-write point stays and `file_get_contents('https://example.invalid/app.sql')` (463) gets the row's point — red: the mutant `r1/mut/https-anycall.yaml`, the row's rule matching the literal at any argument of any call or `new`: `165/166: 1 unit tests did not pass: ✖ poi-php-sink-net-outbound--stream-https_c_s_s missed lines: [], incorrect lines: [285, 460]` (285 is slice 11's `file_put_contents` negative) — green: the poi-sink.php run above, 166/166
tdd: fix round 1's sink positives in `tests/php/poi-sink.php`: `dba_insert`, `dba_replace` and `dba_delete` (519-524) and `mysqli::ssl_set` on a typed parameter and `mysqli_ssl_set` (529-532) as sink/file-read — red: against the first run's rules, regenerated from the first run's map (`scan-results/php-map/fix12/r1/out0/`, 773 rules, the count the first run's `make generate` wrote): `[01.09][ERROR]: Found rule id mismatch - file=tests/php/poi-sink.php 'ruleid' annotation with no YAML rule=poi-php-sink-file-read--mysqli-mysqli-ssl__set, poi-php-sink-file-read--mysqli-mysqli__ssl__set, poi-php-sink-file-write--dba-dba__delete, poi-php-sink-file-write--dba-dba__insert, poi-php-sink-file-write--dba-dba__replace` — green: the poi-sink.php run above, 166/166
tdd: poi-sink.php `$other->ssl_set($key, $cert, $ca, null, null);` (534) on an untyped receiver gives no `mysqli.ssl_set` file-read point (fix round 1) — red: the mutant `r1/mut/sslset-untyped.yaml`, the rule as `$X->ssl_set(...)`: `165/166: 1 unit tests did not pass: ✖ poi-php-sink-file-read--mysqli-mysqli-ssl__set missed lines: [], incorrect lines: [534]` — green: the poi-sink.php run above, 166/166
tdd: hand source fixture `tests/php/poi-source.php`, group 12's positives (179-223: `fetchAll` on a producer's statement, `fetch` and `fetchObject` on a typed parameter, mysqli's result through a typed parameter and a producer, `mysqli_fetch_assoc`, `pg_fetch_all`, `pg_get_notify`, `fetchArray` on a producer's result, `querySingle`, `openBlob`, `oci_fetch_array`, `odbc_fetch_array`, `ldap_get_entries`, `ldap_exop_whoami`, `dba_fetch`) — red: against the scratch rules: `[00.26][ERROR]: Found rule id mismatch - file=tests/php/poi-source.php 'ruleid' annotation with no YAML rule=poi-php-source-database--PDO-PDOStatement-fetch, poi-php-source-database--PDO-PDOStatement-fetchAll, poi-php-source-database--PDO-PDOStatement-fetchObject, poi-php-source-database--mysqli-mysqli__fetch__assoc, poi-php-source-database--mysqli-mysqli__result-fetch__assoc, poi-php-source-database--mysqli-mysqli__result-fetch__row, poi-php-source-database--oci8-oci__fetch__array, poi-php-source-database--odbc-odbc__fetch__array, poi-php-source-database--pgsql-pg__fetch__all, poi-php-source-database--pgsql-pg__get__notify, poi-php-source-database--sqlite3-SQLite3-openBlob, poi-php-source-database--sqlite3-SQLite3-querySingle, poi-php-source-database--sqlite3-SQLite3Result-fetchArray, poi-php-source-file-read--dba-dba__fetch, poi-php-source-network--ldap-ldap__exop__whoami, poi-php-source-network--ldap-ldap__get__entries` — green: `63/63: ✓ All tests passed`
tdd: poi-source.php `$x = $other->fetch();` (189) on an untyped receiver gives no `PDOStatement.fetch` point — red: the mutant `r1/mut/fetch-untyped.yaml`, the rule as `$X->fetch(...)`: `62/63: 1 unit tests did not pass: ✖ poi-php-source-database--PDO-PDOStatement-fetch missed lines: [], incorrect lines: [189]` — green: the poi-source.php run above, 63/63
tdd: hand sanitizer fixture `tests/php/poi-sanitizer.php`, group 12's SQL escapes (54-75: `PDO::quote` and `mysqli::real_escape_string` on typed parameters, `mysqli_real_escape_string`, `pg_escape_literal`, `pg_escape_identifier`, the static `SQLite3::escapeString`, `pg_convert`) — red: against the scratch rules: `[00.08][ERROR]: Found rule id mismatch - file=tests/php/poi-sanitizer.php 'ruleid' annotation with no YAML rule=poi-php-sanitizer-escape-sql--PDO-PDO-quote, poi-php-sanitizer-escape-sql--mysqli-mysqli-real__escape__string, poi-php-sanitizer-escape-sql--mysqli-mysqli__real__escape__string, poi-php-sanitizer-escape-sql--pgsql-pg__convert, poi-php-sanitizer-escape-sql--pgsql-pg__escape__identifier, poi-php-sanitizer-escape-sql--pgsql-pg__escape__literal, poi-php-sanitizer-escape-sql--sqlite3-SQLite3-escapeString` — green: `19/19: ✓ All tests passed`
tdd: poi-sanitizer.php `$h = $other->quote($s);` (71) on an untyped receiver gives no `PDO.quote` point — red: the mutant `r1/mut/quote-untyped.yaml`, the rule as `$X->quote(...)`: `18/19: 1 unit tests did not pass: ✖ poi-php-sanitizer-escape-sql--PDO-PDO-quote missed lines: [], incorrect lines: [71]` — green: the poi-sanitizer.php run above, 19/19
tdd: hand propagator fixture `tests/php/poi-propagator.php`, `pg_unescape_bytea` (55-58) — red: against the scratch rules: `[00.08][ERROR]: Found rule id mismatch - file=tests/php/poi-propagator.php 'ruleid' annotation with no YAML rule=poi-php-propagator-copy--pgsql-pg__unescape__bytea` — green: `17/17: ✓ All tests passed`
tdd: hand config fixture `tests/php/poi-config.php`, `mysqli::ssl_set` on a typed parameter, `mysqli_ssl_set` and `ldap_start_tls` (73-82) — red: against the scratch rules: `[00.07][ERROR]: Found rule id mismatch - file=tests/php/poi-config.php 'ruleid' annotation with no YAML rule=poi-php-config-tls--ldap-ldap__start__tls, poi-php-config-tls--mysqli-mysqli-ssl__set, poi-php-config-tls--mysqli-mysqli__ssl__set` — green: `21/21: ✓ All tests passed`
tdd: hand guard fixture `tests/php/poi-guard.php` (new), `ldap_bind`, `ldap_sasl_bind`, and `setAuthorizer` on a typed `SQLite3` and through `new Pdo\Sqlite` (6-23) — red: against the scratch rules, with no guard rule: `0/4: 4 unit tests did not pass: ✖ poi-php-guard-authn--ldap-ldap__bind missed lines: [8], incorrect lines: [] ✖ poi-php-guard-authn--ldap-ldap__sasl__bind missed lines: [10], incorrect lines: [] ✖ poi-php-guard-authz--PDO-Pdo_x5c_Sqlite-setAuthorizer missed lines: [20], incorrect lines: [] ✖ poi-php-guard-authz--sqlite3-SQLite3-setAuthorizer missed lines: [17], incorrect lines: []` — green: `4/4: ✓ All tests passed`
tdd: poi-guard.php `$other->setAuthorizer($policy);` (22) on an untyped receiver gives no `SQLite3.setAuthorizer` point — red: the mutant `r1/mut/setauthorizer-untyped.yaml`, the rule as `$X->setAuthorizer(...)`: `3/4: 1 unit tests did not pass: ✖ poi-php-guard-authz--sqlite3-SQLite3-setAuthorizer missed lines: [], incorrect lines: [20, 22]` (20 is `Pdo\Sqlite`'s own, which the typed rule leaves to its own rule) — green: the poi-guard.php run above, 4/4

## Fix round 1

The independent label review returned FIX FIRST: 3 Major and 2 Minor defects, four omitted
minors, and five label disagreements for the user. Five labels were added: `dba_insert`,
`dba_replace` and `dba_delete` are now sink/file-write, and `mysqli::ssl_set` and
`mysqli_ssl_set` sink/file-read as well as config/tls. One `args` list changed
(`ldap_sasl_bind`). The calls now number 24.

1. **Major: the dba writes departed from precedent with a false reason.** Their reasons said
   the point is the open's, "as fwrite's". It is not: this map's `standard.fwrite`, `fputs`
   and `fputcsv` (maps/php.yaml L600, L595, L594) and `SPL.SplFileObject.fwrite` (L162) are
   each sink/file-write with their own `args`, as `os.File.Write` (go.yaml L927) and
   `typing.IO.write` (python.yaml L2274). Fixed:
   - `dba_insert` and `dba_replace` are sink/file-write on `[0, 1]`, the key and value, and
     `dba_delete` on `[0]`, the key (the stub's `$key, $value, $dba` and `$key, $dba`,
     `files-12/stub-params.tsv`; `args12.out`).
   - `dba-probe.php` gained (6): after `dba_insert` and `dba_sync`, before close, the file held
     the value; after `dba_delete`, a reopened file no longer returned the key, though the
     flatfile handler left its bytes.
   - Call 13 is rewritten with these lines, and states the excluded alternative (the first
     run's) with its cost. Counts: dba 8 mapped, 8 excluded (5 and 11 before).
   - Fixture lines 519-524 of `tests/php/poi-sink.php`, with reds (tdd lines).
2. **Major: call 12's two costs were false against `tools/compose.py`.** The only guard query
   is `entrypoint-guard` (`q_entrypoint_guard`, L107-L113). `files-12/guard-entry12.py`
   measured it on both corpora's `poi.jsonl`: Cacti's 5 bind sites are in 4 functions, its 16
   entrypoint functions each hold `pcntl_signal`, no function holds both, and
   `entrypoint-guard` lists 16 functions with the binds' guard points and 16 without, +overlay
   and map alone; FreshRSS has neither. So no PHP query result changes today. Call 12 now
   states that cost as measured, cites the contrary Java precedent (`javax.naming.InitialContext`,
   `directory.InitialDirContext`, `ldap.InitialLdapContext`, java.yaml L1331, L1354, L1367, all
   sink/net-outbound only though they bind with credentials; `reconnect` excluded under the
   class's glob, L3812) and the supporting one (`LdapLoginModule.login` and
   `Krb5LoginModule.login`, L118 and L117, guard/authn). Each line was read before citing.
   The PHP map has 15 entrypoint entries, signal, SOAP, socket, console-event and COM-event
   registrations (`grep -c 'role: entrypoint' maps/php.yaml`; 15 rules in
   `rules/php/poi-entrypoint.yaml`); the review's 16 is the number of Cacti's entrypoint
   functions.
3. **Major: call 1's alternative cost described the present state.** `q_sink_sanitizer`
   (L98-L104) clears a function for a sanitizer of any facet, and the binds carry none, so
   every function that prepares SQL and binds is already on `sink − sanitizer`.
   `files-12/sql-sanitizer12.py` (with `binds12.yaml` and `binds12.sh`) counts it on the round's
   regress: +overlay, FreshRSS 79 of 79 sink/sql functions, 52 holding a `PDO.PDO.prepare`
   point (58 points, `files-12/recall12.out`: 1 found and 57 extra; the review's 58 counts points), and Cacti 8 of 8. Call 1's cost is
   corrected; the bind alternative the review names (`schema/roles.yaml` L55, "escapes or parameterizes for SQL") is the new call 23, with its
   cost measured and the precedent that excludes the binds (`database/sql.Stmt.*`, go.yaml
   L1293; `java.sql.PreparedStatement.*`, java.yaml L3174). The binds stay excluded.
4. **Minor: `ssl_set` cited `load_verify_locations` without its file-read.** Both forms now
   carry sink/file-read on the key, certificate, CA file and CA directory (`[0, 1, 2, 3]` on
   the method, `[1, 2, 3, 4]` on the function; `args12.out`). No crypto/key-material: `ssl_set`
   returned `true` for four paths that do not exist (`files-12/ssl-set-probe.out`), so it
   parses no key at the call, and the facet is "generates, parses or exports a key"
   (`schema/roles.yaml` L98). Call 6 states the decision, the config/tls-only alternative (the
   first run's) and the key-material one, each with its cost. Fixture lines 529-534, with a
   red for each positive and a mutant for the untyped negative.
5. **Minor: the C-row references.** Line 9 cited C97 (3) for group 12; group 12 is C97 (4)
   (`04-slices.md` C145: "Slice 12 (group 12, databases, C97 (4))"). Every other C-row this
   file cites was read again: C103 (the recall and time lines), C104 (the seed entries,
   re-decided in their slice), C105 (the reads), C145 (slice 11's confirmation) are right; the
   judgement calls' preamble cited "C120's per-slice confirmation", and the confirmation is
   C97's ("Each slice ends with the user confirming its judgement calls"), recorded where C120
   says; it now says so. C18, C45, C49 and C93 (call 24) are the `paths.tsv` header's.
6. **The omitted minors.**
   - `fetchColumn`'s note claimed the FETCH_CLASS modes, which it does not take; its note is
     now its own ("one column of the next row"), and `fetch` and `fetchAll` keep theirs.
   - `ldap_sasl_bind`'s `args` omitted the mechanism and the realm. The mechanism is data sent
     in the bind request, so net-outbound now names `[1, 2, 3, 4, 5, 6]` (the DN, password,
     mechanism, realm and both identities; the `props` are local SASL options). It names how
     the server checks, not a credential, so the guard's `args` are `[1, 2, 4, 5, 6]`. Call 12
     says so.
   - The four seed ids' reds came from deleting rules that existed at `654811a`; the tdd
     preamble now says so.
   - `mysqli_real_connect`'s note now carries the flags remark `mysqli::real_connect`'s has.
7. **The label disagreements.**
   - a: `ldap_compare` stays sink/net-outbound only; the new call 22 gives the guard/authz
     alternative, with Cacti's 3 sites read.
   - b: the binds and execute as sanitizer/escape-sql: call 23, measured.
   - c: the dba writes now follow precedent (item 1); the excluded alternative is in call 13.
   - d: `ssl_set` now follows precedent (item 4); the config/tls-only alternative is in call 6.
   - e: `path=` rows for the client-file calls: call 24. The pinned 8.5.12 has `pgsql` and
     `pdo_pgsql` but each call needs a server; `oci8` is absent; so whether they open the path
     through the stream layer is unmeasured. A `path=` row is a `tools/oracle/php/paths.tsv`
     row, outside this slice's files.
8. **Limits 7 is widened**: the stream form's method names, read from `build/lang/php.py`
   L507-L559 and the surface's `path=` rows, are `open`, `load`, `loadHTMLFile`,
   `createFromFile`, `file` and `openUri`, matched on any receiver or class; the constructors
   are by class. No stream point on either corpus is on such a method
   (`files-12/stream-methods12.py`).

The other numbers this round makes stale were updated in place: What was built, Counts by
package, the label totals, Labels by family, calls 1, 6, 8, 12 and 13, Limits 7, the
Measurements and the tdd lines. The first run's `### Checks run here` is kept as that run's
record.

### Checks run here (fix round 1)

- `build/validate.py maps/php.yaml`: `ok (0 errors)`; `build/fmt_map.py --check maps/php.yaml`
  exit 0. The map was rebuilt from the scratch build script on the first run's base, as the
  first run's was.
- `files-12/check12.py` against `git show 654811a:maps/php.yaml` (`check12.out`), exit 0: (1) 802
  ids, mapped 218, excluded 584, unreviewed 0; (2)-(4) as the first run (93 globs, none two
  groups; no id outside group 12 changed; 0 seed markers in group 12). Only line (1) differs
  from the first run's output.
- `files-12/args12.py` (`args12.out`): `checked 153 args lists, 0 missing`, exit 0 (148 before:
  the three dba writes and the two `ssl_set` file-read lists). The new and changed lists, read
  beside the stub's names: `dba_insert`/`dba_replace` `0=$key 1=$value`, `dba_delete`
  `0=$key`, `mysqli.ssl_set` file-read `0=$key 1=$certificate 2=$ca_certificate 3=$ca_path`,
  `mysqli_ssl_set` `1=…4=` the same, `ldap_sasl_bind` net-outbound `1=$dn 2=$password 3=$mech
  4=$realm 5=$authc_id 6=$authz_id` and guard `1=$dn 2=$password 4=$realm 5=$authc_id
  6=$authz_id`.
- `files-12/cites12.py` (`cites12.out`), exit 0: 67 distinct citations (64 before, with
  `os.File.Write` go.yaml L927, `typing.IO.write` python.yaml L2274 and
  `ssl.SSLContext.load_cert_chain` python.yaml L1980), each naming the cited api; the same 6
  read by hand. The `<map>.yaml L<n>` citations this round added to this file were listed by a
  scratch script with the api on each cited line (go.yaml L184, L220, L927, L1293; python.yaml
  L855, L917, L1980, L1982, L1988, L2274; java.yaml L117, L118, L773, L1331, L1353, L1354,
  L1367, L3174, L3812; javascript.yaml L576; maps/php.yaml L162, L594, L595, L600), and each is
  the api cited. `schema/roles.yaml` L55 and L98 and `tools/compose.py` L48, L98-L104 and
  L107-L113 were read.
- `files-12/tally12.py` (`tally12.out`): the counts in `### Counts by package`.
- The probes, each with `$PHP_BIN -n`, exit 0, no network: `dba-probe.php` (with (6)) and
  `ssl-set-probe.php`. `grep` for the home and temporary prefixes over `files-12/*.out`: 0 files.
- `make generate` (detached): real 886.10 s, exit 0; load 6.57 / 6.53 / 7.92 before, 10.25 /
  9.72 / 8.93 after (`scan-results/php-map/fix12/r1/generate.log`, `generate-load-before.txt`).
  - `maps/php.yaml: 778 rules in 8 role files; 8 fixture files` (773 in the first run: the
    three dba rules and the two `ssl_set` file-read rules).
  - `coverage/php-coverage.json`: 6016 symbols, mapped 696, excluded 2255, unreviewed 3065
    (693, 2258 and 3065 in the first run).
  - `git status` after it shows only `rules/php/`, `tests/php/generated/` and
    `coverage/php-coverage.json` among generated paths changed, `poi-guard` new in both.
- The hand fixtures, each `opengrep scan --test --timeout 0` on its regenerated role file
  (`fix12/r1/green-<role>.txt`): `poi-sink.php` 166/166, `poi-source.php` 63/63,
  `poi-sanitizer.php` 19/19, `poi-propagator.php` 17/17, `poi-config.php` 21/21,
  `poi-guard.php` 4/4, `poi-entrypoint.php` 10/10, `poi-crypto.php` 2/2.
- The new positives' red, before `make generate`, on the rules the first run wrote: the five
  new ids, rc=2. That run's output was overwritten in the scratch directory; it was re-run on
  rules regenerated from the first run's map into `fix12/r1/out0/` (773 rules, rc=2, the same
  five ids; `fix12/r1/red0-sink.txt`).
- The positives' reds, from a copy of the map without group 12's 218 entries (`redbuild.log`:
  `dropped 218 group-12 entries`, `543 rules`), rc=2 each and rc=1 for the guard's empty file.
  Each list equals the fixture's group-12 `ruleid` ids: sink 45, source 16, sanitizer 7,
  propagator 1, config 3, guard 4 (a scratch comparison); source's, sanitizer's, propagator's
  and config's lists are the first run's.
- The negatives' 7 mutants, rebuilt from the regenerated role files (`fix12/r1/mut/`): the 6 of
  the first run give its `missed lines: [], incorrect lines: [...]` line, the sink ones each
  line number one higher (the fixture's header grew one line); the new `sslset-untyped` gives
  `incorrect lines: [534]`.
- The PHP rule tests (the scratch copy of `tools/test-rules.sh`'s loop over `rules/php/`,
  `--timeout 0`): `passed=16 failed=0 no-fixture=0`, exit 0, real 16.52 s
  (`fix12/r1/php-rule-tests.txt`).
- `make php-test` (detached): real 831.84 s, exit 0; `Ran 119 tests … OK (skipped=2)` and
  `Ran 208 tests … OK (skipped=2)`; load 9.55 / 9.57 / 8.94 before, 9.96 / 10.60 / 10.33 after
  (`fix12/r1/php-test.txt`, `php-test-load-before.txt`).
- `make regress-php` (detached, timed): Measurements. Every output line but the times equals
  the first run's (`diff` of the two `php-regress.txt` without the time and load lines: empty).
- `files-12/recall12.py`, `ss-group12.py` and `counts.sh` re-run after it: each output
  byte-identical to the first run's. `files-12/stream-methods12.py`, `guard-entry12.py`,
  `binds12.sh` (1.54 s) and `sql-sanitizer12.py`: exit 0, outputs beside them.
- The reads: the +overlay lists are 33 and 243, as the first run; the scratch listing wrote
  `new-functions.tsv` unchanged (1 function, read above). The round adds no read.
- The classification witness's step (1) with N=12 (the scratch copy, `fix12/r1/step1.txt`):
  `unreviewed exit=0`, `mapped exit=0`, `excluded exit=0`; want 802; unreviewed ∩ group 12: 0;
  decided ∩ group 12: 802; seed `exit=0` and seed ∩ group 12: 0.
- The immutability check (the same copy): `diff=0`, `status=0`.
- `build/generate.py --check maps/php.yaml` after every edit: `generated output matches maps/`,
  exit 0 (`fix12/r1/drift-php.txt`).
- Not run here, by the brief: `make check` and the witness itself.

## Witness of record

`bash docs/plans/php-map/evidence/witness-12.sh scan-results/php-map/w12 a`, then `… b`, run by the main agent on 2026-11-22 after fix round 1 and the re-check's note change. Between the stages the main agent set this file's `- time:` line, the `regress-php` heading and the per-corpus times from stage a's logs; the `- recall:` and `- read:` lines were engineering's and matched unchanged.

- Stage a, 11:16:46–11:21:02 (load 11.51 / 10.15 / 11.60 at the start):
  - (2) `make regress-php` exit=0, real 255.84 s, `uptime` after 19.89 / 15.66 / 13.68. `== freshrss` 1, `== cacti` 1; `source-sink` map 33 and +overlay 33 (FreshRSS), map 243 and +overlay 243 (Cacti).
- Stage b, 11:21:28–13:48:26 (load 15.14 / 14.88 / 13.45 at the start of `make check`):
  - (1) `unreviewed exit=0`, `mapped exit=0`, `excluded exit=0`; want 802; unreviewed ∩ group 12: 0; decided ∩ group 12: 802; seed exit=0 and seed ∩ group 12: 0.
  - (3) recall lines 4; time line 1; `255.84 19.89/15.66/13.68` and its grep 1; over 0, `time-watch=0`; the recall lines match 4; no `mismatch`, `missing` or `count`; unread 0. The recall watch: 0 +overlay lines under 90%, `recall-watch=0`.
  - (4) the `### Judgement calls` heading 1.
  - The immutability check: diff=0, status=0.
  - (2) `make check` exit=0, 11:21:29–13:48:26, real 8,817.20 s: `Ran 840 tests in 4801.181s`, `OK (skipped=116)`, `--- passed=352 failed=0 no-fixture=0 ---` (350 in slice 11; the two new pairs are `poi-guard`'s hand and generated fixtures). Load average after: 8.59 / 18.23 / 26.58.
  - The immutability check after `make check`: diff=0, status=0.

Two earlier stage a runs are kept, each with the same `source-sink` counts (33, 33, 243, 243):
- `scan-results/php-map/w12-pre-fix1/`, 09:59:57, real 235.57 s, on the first run's rules, before fix round 1's five new rules;
- `scan-results/php-map/w12-pre-note/`, 10:56:53, real 383.90 s, on fix round 1's rules, before the note change. Its `TOTAL` lines are identical to the run of record's.

Logs of record: `scan-results/php-map/w12/` (`w12-a.txt`, `php-regress.txt`, `php-load.txt`, `witness-12a.log`, `w12-short.txt`, `w12-check.log`, `w12-b-stdout.txt`), uncommitted.

## Reviews

- **code-review**: the independent label review (C102), a fresh `sf-code-review` that checked every new mapped entry's labels against `schema/roles.yaml` and the earlier maps' precedent, the exclusions and globs, the judgement calls, the reads, the probes and the fixtures. The tdd lines were forwarded to it verbatim.
  - Round 1: FIX FIRST, 3 Major, 2 Minor, four omitted minors and five label disagreements for the user. Every item and its fix is in Fix round 1 above:
    - the dba writes made sink/file-write on `fwrite`'s precedent;
    - call 12's guard costs measured against `q_entrypoint_guard`;
    - call 1's alternative cost corrected and the bind alternative made call 23;
    - `ssl_set` given sink/file-read;
    - the C97 (4) reference;
    - calls 22-24 added for the disagreements.
  - Re-check after fix round 1: SHIP. It found all five findings fixed, re-ran `dba-probe.php` and `ssl-set-probe.php` (identical output), recomputed the counts (218 mapped, 584 excluded, 778 rules, coverage 696/2255/3065) and compared the rules with the first run's (5 added, 4 with metadata alone changed, none removed). It left 3 Minor items, which the main agent fixed:
    - call 22 now cites the closest guard/authz precedent, `javax.xml.ws.WebServiceContext.isUserInRole` (java.yaml L1665) and `java.security.acl.Acl.checkPermission` (L817), each line read;
    - the entrypoint summary, in two places, now reads "signal, SOAP, socket, console-event and COM-event registrations" (`com_dotnet.com_event_sink` was left out; the count of 15 was right);
    - the `dba_insert` and `dba_replace` notes now say the file held the value "after dba_sync, before close". This changed rule metadata only; `make generate` re-ran (`scan-results/php-map/fix12/note/generate.log`, real 791.33 s, exit 0), and the witness of record ran on those rules.

    No further review round ran after these three fixes; the qa pass below checked them.
- **qa** (sf-verification): NOT VERIFIED on two passages and four smaller text slips.
  - Call 22 said `DirContext.search` (java.yaml L1353) "is net-outbound only"; L1353 carries sink/net-outbound, sink/deserialize and source/network. Call 22 now says it carries no guard label and names the three; call 11's precedent line names the third label too (java-map C98).
  - The Cacti recall passage put `new PDO` among the 40 sites the map found; its 2 sites are the seed's, already in slice 11's 8403. The 40 are now listed from `files-12/recall12.out`: the LDAP calls (30), `SQLite3` and its `exec` (6), the fetches (3) and `ldap_start_tls` (1).
  - Smaller: four tdd red quotes carried the first run's timestamps, not the `fix12/r1/` re-runs' the preamble names; three cites of `build/lang/php.py` read L505, where `_stream` starts at L507; the "58 points" was cited to `sql-sanitizer12.out` and comes from `recall12.out` (1 found and 57 extra); and this qa entry was missing.

  It found sound:
  - every acceptance item, recounted with `build/coverage.py --list` (802 ids, 218 mapped, 584 excluded, 0 unreviewed; totals 6016 = 696 + 2255 + 3065; 99 exclusion lines, 91 exact and 8 globs, each glob's package all group 12; 778 rules; `validate.py` ok and `generate.py --check` clean);
  - no id outside group 12 changed against 654811a, and the immutability check re-run (diff=0, status=0);
  - the witness of record against the logs, the three stage a runs' `TOTAL` lines identical;
  - `check12`, `cites12`, `tally12`, `recall12`, `ss-group12`, `stream-methods12`, `args12`, `guard-entry12`, `sql-sanitizer12` and `counts.sh` re-run, identical to their `.out` files, and the `dba-probe` and `ssl-set-probe` re-runs identical;
  - the reads (0 unread; the 1 new function read; spot-checks against both corpora);
  - about 70 cited lines, among them call 22's L1665 and L817;
  - the tdd evidence, and the six hand fixtures re-run (166/166, 63/63, 19/19, 17/17, 21/21, 4/4);
  - all 235 group-12 labels in the closed vocabulary, none contradicting its note;
  - the three fixes made after the label review's re-check.

  The main agent corrected the text; no map, rule or fixture changed.
  - Re-check: VERIFIED. The fixes hold, no other passage repeats either error, and `maps/php.yaml`'s sha256 is unchanged.
