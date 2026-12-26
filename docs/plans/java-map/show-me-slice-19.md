## Delivered

**The cross-check against the bundled Opengrep Java rules (`../opengrep/tests/semgrep-rules/java`) is clean: `in-scope names the map cannot classify: 0`. It found no wrong exclusion and no surface gap, so the map does not change.** Diff from f93707d to 9c70485:

```text
docs/plans/java-map/evidence/crosscheck-names.md   new: 55 hand dispositions (C28), 58 re-reads (C80), label check of the 30 mapped names
docs/plans/java-map/evidence/slice-19.md           new: summary, judgement calls 1-5, reads, label review, limits 1-8
docs/plans/java-map/04-slices.md                   row C97 (your confirmation of slice 18's calls)
maps/java.yaml, rules/java/, tests/java/generated/, coverage/java-coverage.json   unchanged (map 217fce41...)
```

| bucket | names | handled |
|---|---:|---|
| unique-jdk | 88 | 30 mapped (labels checked, none wrong); 58 excluded, each re-read: 58 hold, 0 wrong |
| ambiguous | 3 | resolved to `java.io.OutputStream`, `java.sql.Statement`, `java.net.URL`; each classified |
| absent | 52 | 49 non-JDK library names (Servlet, Spring, JPA, Jackson, JWT, MongoDB, Commons, Hibernate, ...; `JSoup` misspells jsoup's `Jsoup`); 3 rule defects: `crypto.Cipher`, `crypto.Cipher.getInstance` (partial spellings), `javax.xml.transform.StreamSource` (wrong package) |
| constant / member-only | 6 / 97 | out of scope (C6) / no id to classify; not disposed |

**No surface gap:** `javac --release` 8, 10 and 27 found none of the absent qualified `javax.*` names (24 of 24 lookups).

## Proof

```text
promise               -> witness                               -> observed
C7 (4)                -> crosscheck-java.py                    -> exit=0; cannot classify: 0
C28 dispositions      -> - disposition: lines vs script        -> 55 = 55; name sets equal
C80 re-reads          -> - excluded unique-jdk: lines          -> 58 = 58; 58 hold, 0 wrong
CI contract           -> make check (RULE_TEST_SECONDS=300)    -> exit=0; passed=92 failed=0; Ran 329 tests, OK (skipped=113)
recall/precision C75  -> make regress-java                     -> remoting 729/741 (0.9838), Stapler 234/240 (0.9750); precision 100.0% both
regress time C75      -> /usr/bin/time                         -> 1079.72 s main agent (90% of 1,200 s; load 9.34 17.01 16.07); 912.31 s implementer
source-sink           -> - read: lines                         -> 11 functions (remoting 10, Stapler 1), 11 read lines
```

**Recall is slice 18's and says nothing about this slice**, since the map did not change. The 11 source-sink functions are slice 18's and were each read again. Two of slice 18's readings were corrected; no defect is claimed.

**Reviews.** C81 review: **SHIP** in round 1. The reviewer wrote an import-bearing probe and scanned it with all 1,984 rules. Every "labelled elsewhere" entry fires on the rules' code shapes; only `doPrivileged` gives no point (C88). The reviewer confirmed call 1 from source. **qa=VERIFIED** on the first run.

## Limits

- **Limits 1:** the script extracts only typed metavariables, `new X(`, `X.m` and qualified names. `extends`/`implements` targets and annotations are not checked, and the 97 member-only names were not re-read.
- **Limits 2:** the unique-jdk bucket can hold non-JDK names (`PolicyFactory` is OWASP's; the re-read caught it).
- **Limits 4:** the release-specific claims of calls 1 and 2 rest on fetched sources (jdk-11/22-ga `Obj.java`, jdk-23/24-ga `AccessController.java`).
- **Limits 8 (recorded, no change):** `getResourceAsStream`/`getResource` are excluded (slice-9 call 24, C85), yet a bundled Spring rule treats them as a path-traversal sink. Python maps `pkgutil.get_data`/`importlib.resources` as sink/file-read, and Go maps `io/fs.FS.Open`. The pinned JDK confines `..` for directory classpath entries.
- Judgement calls 1-5 are unconfirmed (C72).

## Judgement calls (C72: confirm or correct each before slice 20)

**1 (flagged, needs your routing).** `DirContext.search` and `InitialDirContext.search` lack the sink/deserialize label that `Context.lookup` carries. With the returning-object flag set, search decodes each result through the same `Obj.decodeObject` (`LdapSearchEnumeration.java:111-116`, `LdapCtx.java:1081`). That decode is gated the same way in both: `trustSerialData` in the pinned JDK, no gate in jdk-11. Both are slice 14 labels confirmed in C91, and they disagree.
- **Fix:** add sink/deserialize to both `search` ids (L1353, L1360). By the collapsed-overload rule, this covers every overload. Slice 19 may not make this edit, and slice 20 may edit the map only for a carried C75 shortfall or a `seed:` note. So it needs a light routing Gate 4 update that lets slice 20 make it.
- **Or keep:** record it as a known limit. An LDAP search that returns objects then stays out of `source ∩ sink(deserialize)`.
- Neither corpus uses `javax.naming`, so recall does not move either way.

Calls 2-5 keep confirmed exclusions, with their costs:
- **2** `AccessController.doPrivileged` stays excluded (C88). The privilege it grants exists only in releases 8-23, with a Security Manager installed.
- **3** The `PrintWriter`/`PrintStream` constructors stay excluded (C84). `new PrintWriter(userPath)` creates a file with no point.
- **4** The XML factories and their XXE switches stay excluded (C89). "Factory minus hardening" is not queryable; every parse is still a point.
- **5** Only `OTHERS_WRITE` of the 9 `PosixFilePermission` constants is mapped (C84). The setters are config/permission.

## Next

Slice 20, the last slice, completes and documents the map:
- 0 unreviewed;
- map-alone found/sites >= 0.900 on remoting and Stapler, with the floor beside it;
- no `seed:` note left;
- a `## Java` section in `docs/BASELINES.md`;
- CLAUDE.md: Current state, repo layout and a Java Known limits entry;
- `docs/DECISIONS.md`, `docs/TOOLING.md` and `docs/ENGINE-NOTES.md`;
- the stale `tests/tools/test_feed.py` comment.

## Recommendation

Continue to slice 20 once you have answered call 1: either a routing update that lets slice 20 add the label, or a recorded known limit. Calls 2-5 restate costs that you have already confirmed.

Slice 19 is complete: completion commit 9c70485 and proof-line commit 0bfe2ed, both pushed. The commit also carries C97, your confirmation of slice 18's calls. The map is unchanged, so recall, the rules and the 11 source-sink functions are unchanged too.
Sources: evidence/crosscheck-names.md; evidence/slice-19.md (cross-check, Judgement calls 1-5, source-sink hits read, Label review, Limits 1-8, Direct witness, Reviews); 02-architecture.md C28; 04-slices.md slice 19-20 rows, C75, C80, C97; 00-status.md proof line.
Confirm slice 19's judgement calls as listed, or say which to change?
