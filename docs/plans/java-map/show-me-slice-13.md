## Delivered

Slice 13 classifies SQL. Every one of the 1,316 ids in its 7 packages is mapped or excluded with a reason: 99 mapped, 1,217 excluded, unreviewed 0. No tool code changed, and no C75 fix was needed. Diff from 53cfbbf to e35acf5:

```text
maps/java.yaml                      99 entries (101 labels), 114 exclusions (33 exact, 81 globs); 72 via: [typed]
rules/java/poi-{propagator,sanitizer,sink,source}.yaml   regenerated; config/crypto/entrypoint/guard byte-identical
                                    1227 rules in 8 role files; sink 84,168 -> 90,434, source 46,711 -> 70,909 lines
tests/java/generated/poi-*/0N.java  6 files regenerated; no new fixture file
coverage/java-coverage.json         50240 symbols, mapped 1101, excluded 16479, unreviewed 32660
docs/plans/java-map/04-slices.md    only row C89 (your confirmation of slice 12's calls)
```

The mapped ids by package: java.sql 88 of 794, javax.sql 3 of 152, javax.sql.rowset 7 of 198 and javax.sql.rowset.spi 1 of 36. Every id in javax.sql.rowset.serial (116), javax.transaction (3) and javax.transaction.xa (17) is excluded. By label: source/database 71; sink 21 (sql 10, net-outbound 7, log-write 1, deserialize 1, file-read 1, code-eval 1); sanitizer 8 (escape-sql 6, allowlist 2); propagator/format 1. Signatures are unchanged: `build/lang/java.py`, `tests/tools/test_lang_java.py` and the hand fixtures did not change. Go and Python generated files did not move (T26).

## Proof

```text
promise               -> witness (N=13)                      -> observed
coverage              -> (1) coverage.py per package         -> unreviewed 0; mapped + excluded 1316
CI contract           -> (2) make generate && make check     -> exit=0; passed=83 failed=0; timed out 0; Ran 323 tests OK; 1,749 s
recall/precision C75  -> (3) make regress-java               -> remoting 393/398 (0.9874), Stapler 155/158 (0.9810); precision 100.0% both
floor, time           -> (3) floor lines; /usr/bin/time      -> remoting 33/39, Stapler 8/25 (unchanged); real 432.11-478.48 s (bound 1,200 s)
Go/Python (C59)       -> (4) regress diff                    -> both exit=0; 36 TOTAL; empty diff
source-sink           -> (5) - read: lines                   -> 8 functions (remoting 7, Stapler 1), unchanged from slice 12
```

**Neither corpus uses java.sql.** remoting and Stapler use none of `java.sql`, `javax.sql` or `javax.transaction`. Neither has an oracle site or a point on a slice-13 id, so every recall number above equals slice 12's and none of them measures this slice. Only the generated fixtures and the engine probes (`scan-results/probe-13/P.java`, `Q.java`, `shadow/U.java`) check slice 13's labels. No corpus site does (Limits 10).

Label review: **SHIP** in round 1. Its five MINORs were applied as text only: three exclusion reasons changed, and the regenerated rules, fixtures and coverage are byte-identical. **qa=VERIFIED** on the second run. The first run failed on one stale count only: slice 12's sink line count, written as 84,167 instead of 84,168.

## Limits

- **Limits 1, open.** Producer chains over-match on non-JDK receivers. Examples: `h.createStatement(sql).execute()`, `h.getConnection().prepareStatement(sql)`, `h.getBlob().getBytes(1, 2)` and `h.createWebRowSet().readXml(null)` (`P.java:70`-`:83`). These are sink and source labels only, so they can create a source-sink co-location but cannot hide one.
- **Limits 1, shadowing, open.** A same-package class named `ResultSet` gets `java.sql.ResultSet.getString` (`shadow/U.java:8`). A class `r.Statement` gets sanitizer/escape-sql `java.sql.Statement.enquoteLiteral`, which can drop a function from `sink - sanitizer`. Fixing either is a generator change.
- **Limits 2, open: lambdas and `var` cost recall.** Spring's `t.query(q, (rs, i) -> rs.getString(1))` gives no source, and `t.query(con -> con.prepareStatement(q), ...)` gives no sink. `var st = c.createStatement(); st.executeQuery(q);` gives no sink/sql. A fix is a generator change outside C75's files, so routing it is a decision for the main agent.
- **Limits 3.** Through C27(3), some excluded ids still get their parent's points: `ps.executeQuery()` gets `Statement.executeQuery`'s point (call 2), and a `SerialBlob` gets `Blob.getBytes`'s (call 15).
- **Call 9 and slice 14.** `setDataSourceName` is labelled net-outbound because of its JNDI lookup. Slice 14's `InitialContext.lookup` must agree with it.
- **Limits 11, watch.** The slowest rule-test file, `poi-sink/01.java`, took 136.49 s, 45% of the 300 s limit (slice 12: 132.36 s). `poi-sink/02.java` rose from 20.02 s to 48.79 s and `poi-source/01.java` from 31.10 s to 58.36 s. `make check` took 1,749 s. Lowering `FIXTURE_BUDGET` is within C75's fix scope.
- **Limits 5, 7 and 9.** `DataSource.getConnection()` gets no point. Parameter binding gets no point. The JDBC driver is outside the JDK.
- Judgement calls 1-22 are unconfirmed (C72). render: not inspected.

## Judgement calls (C72: confirm or correct each before slice 14)

Decided by rule or precedent, listed for completeness:

- **1** `Statement.execute`/`executeUpdate`/`executeLargeUpdate`/`executeQuery` and `Connection.prepareStatement`/`prepareCall` are sink/sql. `DriverManager.getConnection` and `Driver.connect` are sink/net-outbound. `createStatement` is excluded (go.yaml L274-L282, python.yaml L1962).
- **2 (flagged)** `PreparedStatement`'s and `CallableStatement`'s execution, batch and `set*` members are excluded, following Go's Stmt remainder (go.yaml L1293).
  - A consequence, not a choice: a receiver typed `PreparedStatement` still gets `Statement`'s sink/sql by inheritance. `ps.executeQuery()` and `ps.addBatch()` both give a point (`Q.java:26`, `:27`).
  - Alternative: map the five `PreparedStatement` ids sink/sql under their own ids.
- **7, decided part.** `ResultSet`'s 21 value getters are source/database (go.yaml L284). The locator getters and `getRowId` are excluded.
- **8, decided part.** `Blob.getBytes`/`getBinaryStream` are source/database (python.yaml L1951).
- **11, decided part.** `writeXml` is propagator/format (go.yaml L351).
- **13, decided part.** `DriverManager.println` is sink/log-write (go.yaml L514).
- **17, decided part.** The `DatabaseMetaData` metadata methods are excluded (go.yaml L1292).
- **18** `nativeSQL`, `Date`/`Time`/`Timestamp.valueOf`, the exceptions, the savepoints and the remaining members are excluded.
- **21** The 4 enum types are excluded with their constants (C69).

Open (choice -> alternative). **Bold** = flagged:

| # | API(s) | choice | alternative |
|---|---|---|---|
| 1 | embedded-database URL (`jdbc:h2:file:`, `jdbc:sqlite:`) in `getConnection`/`Driver.connect` | net-outbound only | add sink/file-write, as `sqlite3.connect` has |
| 3 | `Statement.addBatch`; `executeBatch`/`executeLargeBatch` | `addBatch` sink/sql; batch execution excluded | label `executeBatch` as well, or instead |
| **4** | `DataSource.getConnection`, pool/XA factories, `ConnectionBuilder` | **excluded** (no DSN argument); `ds.getConnection()` gets no net-outbound | sink/net-outbound on `DataSource.getConnection` and `ConnectionBuilder.build` |
| **5** | `Connection.setCatalog`, `setSchema` | **excluded** as session settings | sink/sql, typed-only |
| **6** | `enquoteLiteral`, `enquoteNCharLiteral`, `enquoteIdentifier` (`Statement`, `Connection`); `isSimpleIdentifier` | **sanitizer/escape-sql, typed-only.** The default doubles single quotes but does NOT escape backslashes; each note warns of this. `isSimpleIdentifier` is allowlist | exclude the literal helpers; exclude `isSimpleIdentifier` |
| 7 | `CallableStatement` 18 OUT getters, `SQLInput` 19 readers, `SyncResolver.getConflictValue` | source/database, typed-only | only the text, byte, stream and object getters |
| 8 | `Clob`/`SQLXML`/`Array`/`Struct`/`Ref` content getters; `SQLXML.getSource` | source/database with chain forms kept (`Ref.getObject` typed-only); `getSource` source only | add sink/deserialize to `getSource` |
| **9** | `RowSet.setCommand`; `setUrl`, `setDataSourceName`; `execute`, `JdbcRowSet.setAutoCommit` | **`setCommand` sink/sql; `setUrl`/`setDataSourceName` sink/net-outbound (typed-only); `execute` and `setAutoCommit` excluded** | label `execute` (sql + net-outbound) instead; or sink/code-eval on `setDataSourceName` (JNDI reference loading) |
| **10** | `CachedRowSet.setTableName`; `RowSetMetaData` name setters | **sink/sql, typed-only** (`CachedRowSetWriter` concatenates the name, unquoted, into its SQL); the metadata setters are excluded | sink/sql on `setColumnName`/`setTableName`/`setCatalogName`/`setSchemaName` too; or exclude `setTableName` |
| **11** | `WebRowSet.readXml`; SPI `XmlReader.readXML`/`XmlWriter.writeXML` | **sink/deserialize + file-read + net-outbound, no source/deserialized** (follows slice-12 call 1: the validating parser fetches DTDs, and `<map>` entries reach `Class.forName`); SPI hooks excluded | none stated. Cost: rows read afterwards are labelled source/database |
| **12** | `RowSetProvider.newFactory` | **sink/code-eval. Follows the C84/C85 collapsed-overload rule, NOT slice-12 call 3.** Call 3's main reason applies here too: the point lands on every no-argument call, and the class name is operator configuration. Its subtype-check reason does not: `newInstance()` runs before the cast (`RowSetProvider.java:197`-`:199`) | exclude, as call 3 did |
| 12 (rest) | `SyncFactory.getInstance`/`registerProvider`/`setJNDIContext`, `CachedRowSet.setSyncProvider` | excluded | sink/code-eval on `registerProvider` and `getInstance` |
| 13 | `setLogWriter`, `setLogStream` | excluded, as slice 10's `System.setOut` | sink/log-write |
| **14** | statement limits (`setQueryTimeout`, `setMaxRows`, `setLargeMaxRows`, `setMaxFieldSize`, `setFetchSize`, `setEscapeProcessing`, `setCursorName`) | **excluded** | config/header on `setQueryTimeout` and `setMaxRows` |
| 15 | `Serial*` copies, `SQLInputImpl` | excluded (they inherit the java.sql points through C27(3)) | map their getters with the java.sql labels |
| **16** | `set*` binding (`PreparedStatement`, `CallableStatement`, `RowSet`, `BaseRowSet`), `SQLOutput` writers, `ResultSet` `update*`, LOB setters | **not labelled. DEPARTS from roles.yaml's escape-sql wording "escapes or parameterizes"** and follows Go/Python, which label no binding call. A sanitizer here would let `sink - sanitizer` drop a function that binds one value and concatenates another into the text | sanitizer/escape-sql on `set*`, typed-only |
| **17** | `DatabaseMetaData` catalog listings (`getTables`, `getColumns`, ...) | **excluded** | sink/sql, typed-only |
| 19 | `SerialJavaObject` | excluded (`getObject` decodes nothing) | none found |
| 20 | pool/XA/JTA plumbing, listeners, provider hooks, `SQLData.readSQL` | excluded | entrypoint/event on `RowSetListener` and `SQLData.readSQL` |
| 22 | typed-only line (72 entries) | the other 27 keep chain forms (Limits 1) | typed-only for every entry with a generic producer |

## Next

Slice 14 classifies CORBA, RMI and naming (4,098 ids). Under C72 it starts after your answer on calls 1-22. Each answer becomes a row in 04-slices.md, and any correction is applied before slice 14. Slice 14's `InitialContext.lookup` must agree with call 9.

## Recommendation

Continue, and decide the flagged calls explicitly:

- Call 12 follows the collapsed-overload rule rather than slice-12 call 3. Call 16 departs from roles.yaml's wording.
- Call 2's inherited points and call 6's backslash gap are behaviours you accept if you confirm.
- Calls 9-11 rest on reading the pinned JDK's source. No corpus site exercises them.
- Calls 4, 5, 14 and 17 have live alternatives.

All five witness blocks passed, the label review shipped in round 1, and QA verified. None of this is corpus-measured, because neither corpus uses java.sql.

Slice 13 is complete. The completion commit is e35acf5, which also carries row C89; the proof-line commit ad57862 has been pushed.

Sources: evidence/slice-13.md (Files, Counts, Witness results, Recall/floor/regress, typed-only line and probe, Judgement calls 1-22, source-sink hits read, Label review, Deviations, tdd, Limits, Hashes, Direct witness, Reviews); 04-slices.md (slice 13 and 14 rows, C89).

Confirm slice 13's judgement calls as listed, or say which to change?
