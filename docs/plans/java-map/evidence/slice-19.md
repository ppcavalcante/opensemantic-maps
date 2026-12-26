# Slice 19: the cross-check against the bundled Opengrep Java rules

Base commit `f93707d`. sf-implement ran this on 2026-10-08. Nothing here is committed; the main agent commits after review.

**Status:** the witness passed every block on the final bytes.
- `crosscheck-java.py` exits 0 and prints `in-scope names the map cannot classify: 0`.
- `crosscheck-names.md` has 55 `- disposition:` lines (3 ambiguous + 52 absent names) and 58 `- excluded unique-jdk:` lines, equal to the script's per-name counts.
- The re-read of the 58 excluded unique-JDK names found **no wrong exclusion**, and no absent name is a JDK type missing from the surface. **The map does not change.** `maps/java.yaml` is slice 18's final map `217fce41…`, and the generated files and `coverage/java-coverage.json` are unchanged against `HEAD` (`git diff --quiet HEAD -- maps rules tests coverage build tools Makefile` exits 0).
- The re-read raised five judgement calls (below). One of them is a label gap on two mapped entries, `DirContext.search` and `InitialDirContext.search`, which this slice may not edit.
- `RULE_TEST_SECONDS=300 make check` printed `passed=92 failed=0` in 3,722.06 s. `make regress-java` gave recall 0.9838 on remoting and 0.9750 on Stapler, precision 100.0% on both, in 912.31 s. That is slice 18's recall, since the map did not change.

## Files

- `docs/plans/java-map/evidence/crosscheck-names.md` (new): the 55 hand dispositions (C28), the 58 re-reads (C80) and a label check of the 30 mapped unique-JDK names.
- `docs/plans/java-map/evidence/slice-19.md` (new; this file).
- `docs/plans/java-map/04-slices.md`: row C97 only, written by the coordinator in the working tree; this slice did not edit the file (`git diff --numstat`: `1 0`).
- Not changed: `maps/java.yaml`, `rules/java/`, `tests/java/generated/`, `coverage/java-coverage.json` (no wrong exclusion, so nothing to regenerate). No tool code changed. `../opengrep` was only read.
- Scratch files are in the session scratchpad (`s19/`, Deviations 2).

## Witness results

Run as 04-slices.md "Slice 19:", from the repository root under bash, with `PY=.venv/bin/python` and `/usr/local/go/bin` on `PATH`. The `/tmp/jm-*` files went to the scratchpad (Deviations 1).
- The long part ran from 07:29 to 08:46 on 2026-10-08 (`long.sh`, output `long.out`): `make check`, then the timed `make regress-java`, then the source-sink count.
- The cross-check and line-count blocks ran on the final `crosscheck-names.md`, after the long part.
- The `- read:` count ran on this file's final bytes.
- `maps/java.yaml`, `build/lang/java.py`, `rules/java/*.yaml`, `coverage/java-coverage.json` and every `tests/java/generated` file were hashed before the long part. `shasum -a 256 -c` found them unchanged after it (`inputs unchanged`).

| witness line | expected | observed |
|---|---|---|
| `crosscheck-java.py … \| tee jm-cc.txt; echo "exit=$?"` | exit=0 | `exit=0` |
| `grep -c '^in-scope names the map cannot classify: 0$'` | 1 | `1` |
| ambiguous + absent per-name lines (`awk … NF==4 \| wc -l`) | the names needing a disposition | `55` |
| `grep -c '^- disposition: ' crosscheck-names.md` | equals the line above | `55` |
| unique-jdk excluded per-name lines | the excluded unique-JDK names | `58` |
| `grep -c '^- excluded unique-jdk: ' crosscheck-names.md` | equals the line above | `58` |
| `make check …; echo "exit=$?"; grep -c 'failed=0'` (with `RULE_TEST_SECONDS=300`) | exit=0; 1 | `check exit=0`; `1` |
| `make regress-java …; echo "exit=$?"` | exit=0 | `regress exit=0` |
| source-sink functions on both corpora (`grep -oE … \| awk`) | the count | `11` (remoting 10, Stapler 1) |
| `grep -c '^- read: ' slice-19.md` | equals the line above | `11` |

- The cross-check output (`jm-cc.txt`) is byte-identical to the dispatcher's preview run on the same map (`cmp` with `cc0.txt`).
- Per-bucket name sets: the names on the `- disposition:` lines equal the script's ambiguous and absent names, and those on the `- excluded unique-jdk:` lines equal its excluded unique-jdk names (`diff` of the sorted lists prints nothing for each).
- `make check`: `Ran 329 tests in 1968.639s`, `OK (skipped=113)`; twenty-two `ok java/` lines; `grep -c 'timed out'` prints 0; `--- passed=92 failed=0 no-fixture=0 ---`.
- `make regress-java`: `grep -c '^TOTAL'` prints 2, and `grep -c 'error-file=[1-9]'` prints 0.

## Recall, floor and regress time

- recall: remoting found/sites 729/741 = 0.9838; precision 741 points, over-match 0 = 100.0%; floor fsb-reviewed lines covered 34/39 (87%), fsb-reviewed types covered 3/7 (43%), fsb spans with no listed key 50
- recall: stapler found/sites 234/240 = 0.9750; precision 234 points, over-match 0 = 100.0%; floor fsb-reviewed lines covered 10/25 (40%), fsb-reviewed types covered 0/2 (0%), fsb spans with no listed key 29

These equal slice 18's. A `diff` of this run's `jm-regress-java.txt` against the slice-18 implementer's (`s18/jm-regress-java.txt`, map `15027f38…`, whose generated files equal those of `217fce41…`), with the `real`/`user`/`sys` lines left out, prints nothing (`regress-vs-s18.txt`, 0 lines). Every row, TOTAL line, floor line and `source-sink` block is the same.

## Regress and make check times

- **`make regress-java`:** `real 912.31` (`/usr/bin/time -p`), 76.0% of C75's 1,200 s bound. Slice 18's runs took 908.07 s (implementer) and 808.84 s (main agent).
- **`RULE_TEST_SECONDS=300 make check`:** `real 3722.06`. This slice runs no `make generate`, so no generate time is included; slice 18's 4,028 s included one.
- **Load (`uptime`):** before `make check`, 07:29, load averages 3.85 4.71 3.94; after it and before the regress, 08:31, 2.02 3.53 4.63; after the regress, 08:46, 6.35 11.33 9.96. The load rose during the regress.

## The cross-check

`crosscheck-java.py` on map `217fce41…`, surface `dff4d054…` and the rules at `../opengrep/tests/semgrep-rules` `f0a382de` (engine `43622ac0b`):

| bucket | names | handled |
|---|---:|---|
| unique-jdk | 88 | 30 mapped (label check in crosscheck-names.md: none wrong); 58 excluded, each re-read (C80): 58 hold, 0 wrong |
| ambiguous | 3 | 3 dispositions: `OutputStream` → `java.io.OutputStream`, `Statement` → `java.sql.Statement`, `URL` → `java.net.URL`; each classified (crosscheck-names.md) |
| absent | 52 | 52 dispositions: 49 non-JDK library names (Servlet API, Spring, JPA, JDO, JMS, JAX-RS, Jackson, Auth0 java-jwt, JJWT, MongoDB driver, Commons IO/Lang/Email, HttpClient 4, Hibernate, Groovy, SnakeYAML, OWASP Encoder/AntiSamy/ESAPI, JBoss Seam, AWS Lambda core, org.json/json-simple) and 3 rule defects: `crypto.Cipher` and `crypto.Cipher.getInstance` (a partial name meaning `javax.crypto.Cipher`), `javax.xml.transform.StreamSource` (a wrong package: the JDK class is `javax.xml.transform.stream.StreamSource`); `JSoup` is a misspelling of a library name (jsoup's `Jsoup`) and is counted among the 49 |
| constant | 6 | out of scope (C6); not disposed |
| member-only | 97 | no id to classify; not disposed |
| **cannot classify** | **0** | C7 (4) holds |

- **Surface gaps: none.** Every absent qualified `javax.*` name was checked with the pinned JDK's `javac --release N -Xprint` at N = 8, 10 and 27, and none was found (24 of 24 lookups, `javac-absent.txt`). Every absent simple name is by construction the simple name of no surface type in releases 8–27.
- **Wrong exclusions: none.** The candidates the rules' intent pointed at were each read against the pinned JDK source, and four against fetched GitHub sources:
  - `SearchControls`, `ObjectInputStream`, `XMLDecoder`, `StreamSource`, `File`/`Paths` and `PrintWriter`: the rule names a constructor, and the map labels the call that performs the effect.
  - `AccessController.doPrivileged`.
  - The XXE factories and the `PosixFilePermission` bits.
  - In every case the effect the rule cares about is either labelled at another mapped id or has been excluded under a confirmed call. Calls 1–5 below say which.
- **Mis-bucketed by the script (a Limit, not a disposition):** `PolicyFactory` (unique-jdk) is the OWASP sanitizer's `org.owasp.html.PolicyFactory`, not the CORBA interface the script resolved. `MediaType.WILDCARD_TYPE` (constant; `jax-rs/security/insecure-resteasy.yaml:38`) is JAX-RS's `javax.ws.rs.core.MediaType`, not `java.awt.PageAttributes.MediaType`.

### Judgement calls

The cross-check re-read found no wrong exclusion and no unclassified name, so **this slice changes no label and no exclusion: the map is slice 18's final map `217fce41…`, byte for byte.** The calls below are what the re-read raised again for the user. Each says whether a confirmed row decides it, and none is applied. C84–C97 confirmed earlier slices' calls for their own ids; this slice claims no new confirmation for any of them.

**Departures.** This slice decides nothing new, so it departs from no precedent. Two of the re-reads rest on earlier confirmed calls whose ids still carry a cost:

- Call 3 rests on slice-8.md call 4 (C84). The map's own `java.util.Formatter` reason (L3276) calls it a departure from the collapsed-overload rule.
- Call 1 shows that two mapped entries disagree with slice-14.md call 12 (C91) on what an LDAP-provider decode is. That is an inconsistency between confirmed calls, not a departure this slice makes.

1. **Flagged: `DirContext.search` and `InitialDirContext.search` lack sink/deserialize, while `Context.lookup` carries it for the same LDAP decode.** Not decided by any row: C91 confirmed slice-14.md call 12 (lookup: net-outbound and deserialize), call 13 (search: net-outbound and source/network) and call 20 (`SearchControls` excluded), each for its own ids, and none compared search with lookup.
   - Raised by: `lang/security/audit/ldap-entry-poisoning.yaml:34,36`, which flags `new SearchControls(…, true, …)` and `setReturningObjFlag(true)`.
   - In the pinned JDK, `LdapSearchEnumeration.java` lines 111–116 call `Obj.decodeObject(attrs)` for each result when the returning-object flag is set. That is the decoder `lookup` reaches (`LdapCtx.java:1081`, in `c_lookup`).
   - `decodeObject` deserializes `javaSerializedData`. In jdk-11-ga it does so with no gate, through a class loader built from the entry's `javaCodeBase` (`Obj.java` lines 235–237, fetched). In the pinned JDK it does so only when `com.sun.jndi.ldap.object.trustSerialData=true`, through the context class loader (`Obj.java` lines 69–71, 247–251). References are rebuilt through `getDirObjectInstance` with the LDAP factory filter.
   - So search with the flag set deserializes what an LDAP server returns, in the releases where lookup does.
   - The choice kept: search stays sink/net-outbound and source/network, and the `SearchControls` exclusion holds. The effect happens at search, not where the flag is set (effect-not-constructor).
   - Alternative: add sink/deserialize to `DirContext.search` and `InitialDirContext.search` (L1353, L1360), following slice-14.md call 12. By the collapsed-overload rule (slice-8.md call 5) the label would cover every overload, including those that take no controls. This slice may not make that edit: its map scope is names the re-read shows wrongly excluded or unclassified, and search is neither.
   - Cost today: an LDAP search that returns objects is not in `source ∩ sink(deserialize)`. Neither corpus touches JNDI: `grep -rl 'javax\.naming' --include='*.java'` over `corpus/remoting` and `corpus/stapler` lists 0 files, and every `DirContext.search`/`InitialDirContext.search` row in `jm-regress-java.txt` reads 0 sites and 0 points.
2. **Flagged; decided by slice-11.md call 36, confirmed in C88 for this id: `AccessController.doPrivileged` stays excluded.** Raised by `lang/security/do-privileged-use.yaml:33`.
   - The pinned JDK's `doPrivileged` only runs the action (`AccessController.java` lines 73–75, identical to jdk-24-ga). jdk-23-ga still calls `executePrivileged` (line 319, fetched).
   - So the privilege the rule flags exists only in releases 8–23, with a Security Manager installed.
   - The confirmed alternative remains config/permission.
3. **Flagged; decided by slice-8.md call 4, confirmed in C84 for these ids (a confirmed departure, see above): the `PrintWriter`/`PrintStream` constructors stay excluded.** Raised by `lang/security/audit/xss/no-direct-response-writer.yaml:55,57`.
   - The rule's own concern, writes to a servlet response, is not the JDK's: the response accessor is outside the surface, and the JDK server's `HttpExchange.getResponseBody` is mapped html-render.
   - The cost slice 8 recorded is unchanged: `new PrintWriter(userPath)` creates a file with no point.
4. **Flagged; decided by slice-12.md call 2, confirmed in C89 for these ids: the XML factories' `newInstance`/`newFactory` and their XXE switches stay excluded.** Raised by five rules: the three `xxe/*-missing`/`*-not-disabled` rules and the two `xmlinputfactory-*` rules.
   - Each rule asks `factory − hardening`, which the map cannot answer: the switches carry no label, and no closed facet fits ("config" lists tls, cors, cookie, header, permission).
   - The parse carries the XXE labels (`DocumentBuilder.parse`, `SAXParser.parse`, `createXMLStreamReader`, `Transformer.transform`), so every parse of such a factory is a point.
5. **Flagged; decided by slice-8.md call 14, confirmed in C84 for these ids: of the nine `PosixFilePermission` constants, only `OTHERS_WRITE` is mapped.** Raised by `lang/security/audit/overly-permissive-file-permission.yaml:38,42,46`, which treats `OTHERS_READ`, `OTHERS_WRITE` and `OTHERS_EXECUTE` alike.
   - Every setter that applies a set (`Files.setPosixFilePermissions` L685, `PosixFilePermissions.asFileAttribute` L711) is config/permission, so a world-readable file is still made at a point.
   - Python excludes all of `stat.S_I*OTH`.

### source-sink hits read

On the final bytes, remoting lists ten functions (`10 functions (source-sink; 322 functions with points)`) and Stapler one (`1 functions (source-sink; 142 functions with points)`). They are slice 18's eleven, with the same rows, since the map is unchanged. I read each function again at the pinned commits: remoting `a37faa305d6d`, Stapler `794e4799238d` (`git rev-parse HEAD` in `corpus/`). The line in each `- read:` line is the anchor the regress prints; the anchor is the first line of the declaration, annotations included.

- read: src/main/java/hudson/remoting/ChannelBuilder.java:41 ChannelBuilder.<type> — real flow, no defect claimed. The static initializer reads the `…specificCallablesCanIgnoreRoleChecker` property (55), splits it on commas into class names and logs them at INFO (59–62) before adding them to the callables that may bypass the role check (63). The field initializer at 49 reads the global bypass flag with `Boolean.getBoolean`. This is operator configuration, read and logged at JVM start.
- read: src/main/java/hudson/remoting/ClassFilter.java:202 loadPatternOverride — real co-location, no defect claimed. The property at 204 names an override file, which is logged at FINE (209), checked through `new File(prop)` (210, an excluded constructor), and opened at 218 (`new FileInputStream(prop)`, sink/file-read). Each line read is compiled as a regex and kept as a blacklist pattern; 241 logs a failed close with a constant message. The path and the patterns come from the operator.
- read: src/main/java/hudson/remoting/Engine.java:1192 getCacertsKeyStore — real flow, no defect claimed. The `javax.net.ssl.trustStore*` properties and `java.home` (1197–1201) choose the trust-store file, its type and its provider. The file's path, type and provider are logged at FINE (1232–1234), and 1237 logs a constant. The password property reaches only `keystore.load` as a char array, which is zeroed after the load (1246–1253).
- read: src/main/java/hudson/remoting/Launcher.java:1019 main — co-location, no flow between labelled points. Lines 1036 and 1039 read the ping properties into `Long.parseLong`; 1033 and 1067 print constant strings to `System.err`. The parsed values are logged at 1042–1045 through `Logger.getLogger(…).log(…)`, a chain that carries no point here, and the ping thread's `onDead` prints constants (1051, 1060).
- read: src/main/java/hudson/remoting/Launcher.java:933 runWithStdinStdout — co-location, no flow. `System.setOut(System.err)` at 972 and `System.in` at 977, passed to `main` as the channel's input. The discarded `new SecureRandom().nextBoolean()` at 966 loads the crypto DLL early on Windows.
- read: src/main/java/hudson/remoting/RemoteClassLoader.java:1001 fetchJar — real co-location, no defect claimed. With no `JarURLValidator` on the channel, the `DISABLE_JAR_URL_VALIDATOR` flag (1008, logged at FINE with the URL at 1009) decides whether `url.openStream()` (1023) runs or the call is refused. With a validator, `validate(url)` runs first (1018). The URL is the method's argument; the source is the operator's flag.
- read: src/main/java/hudson/remoting/RemoteInvocationHandler.java:590 secSysPropAsNanos — real flow, no defect claimed. The named property's value (591) is logged in a WARNING with the property name when it does not parse as a double (596–599). This is operator configuration.
- read: src/main/java/hudson/remoting/UserRequest.java:141 perform — real flow, no defect claimed. The `RemoteClassLoader.force` property (150) names a class that `Class.forName(clazz, true, cl)` loads and initializes once, through the channel's imported class loader (161). The class name is logged with the loader at 170. Line 215 logs a `LinkageError` with `this` (the message at 217).
- read: src/main/java/org/jenkinsci/remoting/engine/JnlpAgentEndpointResolver.java:487 getResolvedHttpProxyAddress — real flow, no defect claimed. `ProxySelector.select` (496) gives the proxies for the target. `http.nonProxyHosts` (517) is turned into patterns, and an entry with two wildcards is logged (535). An HTTP proxy with an unresolved address is resolved at 562 (`getHostName`, a DNS lookup). Without one, the `http_proxy` variable (568) becomes the address, and an invalid value is logged with a constant message (574). Line 554 logs an unsupported address type.
- read: src/main/java/org/jenkinsci/remoting/engine/JnlpAgentEndpointResolver.java:587 openURLConnection — real flow, no defect claimed. When `http.proxyHost` is unset (601), `http_proxy` (602) becomes the proxy of `url.openConnection(proxy)` (610). Line 612 logs an invalid value with a constant message, and 613 and 616 open without a proxy.
- read: core/src/main/java/org/kohsuke/stapler/MetaClassLoader.java:75 createDebugLoader — real flow, no defect claimed. The `stapler.resourcePath` property (77) is split on `;` into paths, each turned into a `file:` URL through `new File(…).toURI().toURL()` (82), and `new URLClassLoader(urls)` (84) loads classes from them. It is a debug loader that operator configuration enables.

### Label review

One round of `sf-code-review`. Recorded by the main agent.

- **Round 1: SHIP** (map `217fce41…`, unchanged; crosscheck-names.md `447ed099…`). The reviewer re-ran the cross-check: exit 0 and `cannot classify: 0`; the buckets were 88 unique-jdk (30 mapped, 58 excluded), 3 ambiguous, 52 absent, 6 constant and 97 member-only; the name sets in crosscheck-names.md equal the script's.
  - To test the 58 exclusions on the rules' own code shapes, it wrote an import-bearing probe and scanned it with all 1,984 generated rules. Every "labelled elsewhere" entry fires on the variable, try-with-resources and chained shapes tried. Only `doPrivileged` gives no point (C88). The probe covered `ObjectInputStream`/`XMLDecoder.readObject`, the XML parser chains, `Transformer.transform`, the JDBC and XPath chains, `Runtime.exec`/`loadLibrary`, `URL.openConnection`, `Files.*` on `Paths.get`, `Cipher.init`, `KeyGenerator.init` and `setPosixFilePermissions`.
  - About 70 cited map line numbers check out. No wrong exclusion and no wrong label was found. The 3 rule defects and the 3 ambiguous resolutions are real.
  - Call 1 is confirmed from source. `LdapSearchEnumeration.java:111-116` and `LdapCtx.java:1081` call the same `Obj.decodeObject`, gated alike (`Obj.java:69-71, 247-251`; ungated in jdk-11-ga). It is routed to the user, as two of C91's confirmed labels are inconsistent.
  - Calls 2–5 cite the right rows. The two `- read:` corrections are true at the pinned corpus commits.
  - Non-blocking notes, both applied as text by the main agent: Limits 8 now records the `getResourceAsStream`/`getResource` asymmetry; crosscheck-names.md's method line says release 8 covers the Java EE and CORBA packages (release 10 sees them only with `--add-modules`).

## Deviations

1. **The witness's `/tmp/jm-*` files went to the session scratchpad**, as in slices 17 and 18: the dispatcher asked that scratch files not be written elsewhere. The commands are otherwise as written. `long.sh` ran the `make check` and `make regress-java` lines, with `/usr/bin/time -p` and `uptime` added. The cross-check and count lines ran after `crosscheck-names.md` was final, and the `- read:` count after this file was.
2. **Scratch files** (session scratchpad, `s19/`):
   - the cross-check runs: `cc0.txt` (preview) and `jm-cc.txt` (witness);
   - per-name extraction: `byfile.py`/`byfile.txt` (rule files per name) and `lines.py`/`lines.txt` (pattern line numbers outside `message`/`metadata`/`fix`);
   - the map side: `disp.py`/`disp.txt` (each excluded name's exclusion reason and mapped members), `exline.py`/`exline.txt` (map line numbers), `ids.py` (candidate dispositions) and `mapped.py` (mapped labels);
   - library resolution: `jarindex.tsv` (class index of the local jars), `maven2.txt` (Maven Central lookups) and `javac-absent.txt`;
   - JDK sources: `src/` (extracted from the pinned `src.zip`) and `gh/` (fetched from GitHub), with `gh-sha256.txt`;
   - the witness: `long.sh`, `long.out`, `long-inputs.sha`, `jm-check.txt`, `jm-regress-java.txt` and `regress-vs-s18.txt`;
   - text drafts: `head19.md`, `calls19.md` and `tail19.md`.
3. `docs/plans/java-map/00-status.md` and row C97 of `04-slices.md` were written by others in the working tree; this slice did not touch either file.
4. The first run of the Maven Central lookups was throttled: some queries returned no JSON. They were retried one at a time (`maven2.txt`). `org.jboss.seam.log.Log` got no answer there and was resolved on GitHub instead.

## tdd

No code, map or generated file changed, so there is no red-green on code. The lines record the evidence checks and the witness, on the final bytes.

- tdd: C28 hand dispositions (evidence) — red: not run as a separate step; 04-slices.md row 19 records that crosscheck-names.md "does not exist today", so witness (2) had no file to count — green: 55 `- disposition:` lines = 55 ambiguous + absent per-name lines; the name sets are equal (sorted `diff` empty)
- tdd: C80 excluded unique-JDK re-read (evidence) — red: not run as a separate step (the file did not exist) — green: 58 `- excluded unique-jdk:` lines = 58 excluded unique-jdk per-name lines; name sets equal; verdicts: 58 "exclusion holds", 0 "wrong exclusion"
- tdd: surface gap check (evidence) — red: none expected — green: 24 of 24 `javac --release {8,10,27} -Xprint` lookups of the absent qualified `javax.*` names print `Could not find class file` (`javac-absent.txt`)
- tdd: cross-check (witness) — red: none expected (the dispatcher's preview printed 0) — green: `exit=0`, `in-scope names the map cannot classify: 0`, output byte-identical to the preview
- tdd: make check (witness) — red: none expected — green: `check exit=0`, `--- passed=92 failed=0 no-fixture=0 ---`, `Ran 329 tests`, `OK (skipped=113)`, 0 `timed out`, 3,722.06 s
- tdd: regress-java (witness) — red: none expected — green: `regress exit=0`, recall 0.9838 and 0.9750, precision 100.0%, 912.31 s; identical to slice 18's run except the time lines
- tdd: source-sink reads (C7 (3)) — red: none expected — green: 11 source-sink functions (10 + 1) = 11 `- read:` lines

## Limits

1. **The script's extraction is pattern-shaped.** It reads typed metavariables, `new X(`, `X.m` and qualified names. Types after `extends`/`implements` (`Remote` in the RMI rule, `MessageListener`, `PrivilegedAction`), annotation types and import patterns are not extracted, unless they happen to match a qualified-name regex (`org.apache.http.conn.ssl.NoopHostnameVerifier` was caught that way). The 97 member-only names (e.g. `$CLASS.getResourceAsStream`, `$CTX.search`, `$OM.readValue`) were neither resolved nor re-read; C28 does not ask for them.
2. **The unique-jdk and constant buckets can hold non-JDK names.** A simple name that exactly one JDK type shares is resolved to that type: `PolicyFactory` (OWASP sanitizer) and `MediaType.WILDCARD_TYPE` (JAX-RS). The re-read caught `PolicyFactory`. The constant bucket is not disposed by C28.
3. **Library versions are where a jar or a listing was seen, not where the rule pins one.** The rules name no version. Each disposition names the library, the version of a local jar or Maven Central listing that holds the class where one was found, and otherwise the library alone.
4. **The release-specific claims of calls 1 and 2 rest on fetched sources** (`jdk-11-ga`, `jdk-22-ga` `Obj.java`; `jdk-23-ga`, `jdk-24-ga` `AccessController.java`). No JDK other than the pinned 27 is installed, so nothing was run on those releases.
5. **Recall does not measure this slice.** The map did not change, so recall cannot move. Neither corpus uses JNDI (call 1): `grep -rl 'javax\.naming'` over both corpora lists 0 files.
6. **Judgement calls 1–5 are unconfirmed** until the user answers them (C72). Call 1 proposes a label change that this slice's file scope does not allow; if the user wants it, a later slice or a routing Gate 4 update must make it.
7. **Load:** the load rose during the regress: `uptime` after it read load averages 6.35 (1 min), 11.33 (5 min) and 9.96 (15 min). So its 912.31 s is not a quiet-machine time.
8. **A member-only name with a confirmed exclusion that a bundled rule treats as a sink** (label review): `spring/security/injection/tainted-file-path.yaml` lines 61–64 name `getResourceAsStream`/`getResource` as a path-traversal sink. The map excludes the `Class`, `ClassLoader` and `Module` resource lookups as the program's packaged data (slice-9.md call 24, C85), while Python maps `pkgutil.get_data` (python.yaml L1629) and `importlib.resources.read_text`/`open_binary` (L1022–1026) as sink/file-read and Go maps `io/fs.FS.Open` (go.yaml L480). The pinned JDK confines `..` for directory classpath entries (`URLClassPath.java` lines 944–952). The script puts the name in the member-only bucket, so C28 did not require its re-read (Limits 1). No map change in this slice; the asymmetry is recorded for the user.

## Hashes (SHA-256)

SHA-256 from `shasum -a 256` of the final bytes. The map is unchanged from slice 18 and `HEAD` (`217fce41…`); no generated file changed (`git diff --quiet HEAD -- maps rules tests coverage build tools Makefile` exits 0), so slice-18.md's hashes of `rules/java/` and `tests/java/generated/` still hold.

- sha256 `217fce4163b98f31f0911540fff4aa7ebd789c0838e15dbb9ff83143d378ac20` maps/java.yaml
- sha256 `20397123b5919d219edc339314a5617047c7472dd4dd3d045bac08d7aa06e0a0` coverage/java-coverage.json
- sha256 `05d8a14662571f89c652dc48d0e1c94b32dc58386bcb3d3cfe8b6aa19c23282a` build/lang/java.py
- sha256 `dff4d05459cdfe12be3b447469bbafc12350490acda37af4789f979656cdf62c` coverage/java-api-surface.txt
- sha256 `c0e6e92b759ace6fbfc2f7cd303638fbacecd4263371491570db393a68e503ca` docs/plans/java-map/evidence/crosscheck-java.py
- sha256 `91e34792a0029679607013b895ecf2a30d8a427c6a0a4ebb66657224bc9941ae` the `shasum -a 256 rules/java/*.yaml` listing, hashed (`shasum -a 256 rules/java/*.yaml | shasum -a 256`)
- sha256 `fffe7cf33989117da5700c7a589901ef2f9401e9f00163bff68838ab224245b8` docs/plans/java-map/evidence/crosscheck-names.md (after the label review's one-line method fix; the implementer's version was `447ed099…`; both predate release slice 7's C4 rewrite of the file)
- sha256 `1e2d56ecc2d9e15a971212443b07c3bab6893069b2762b5b91b20cdd2d66d788` docs/plans/java-map/04-slices.md (with row C97, as written by the coordinator)

Witness outputs (scratchpad `s19/`):

- sha256 `926f415927d9adc85c4d88d4a71451088b44f652fdec378b9f1a7546bd91c461` jm-cc.txt
- sha256 `76a09647d971a48c79b5fde21565c0b42b0826a06520f45142889089ed9e40f3` jm-check.txt
- sha256 `563f4405f9a1b2d89ecfae3f347cc7dedde0e5d86f4257b830808e095af137b0` jm-regress-java.txt
- sha256 `eb30ed2c6c7fd7cd54d8cc61fda06de449b01e3354fb9ca440228452676b2917` javac-absent.txt

Sources a claim cites (pinned `src.zip`, extracted; `github.com/openjdk/jdk` at the tag named):

- sha256 `dbffb396b881f5993e9747b1f35529ec0034316b81be6ed143ec5528dd8da61c` pinned java.naming/com/sun/jndi/ldap/Obj.java
- sha256 `50b4c52d760dff670a3a29ed80244ce6e4f5dd14189515844bf968ab51258081` pinned java.naming/com/sun/jndi/ldap/LdapSearchEnumeration.java
- sha256 `dfb4184786a9ed38d026a6afcdab625703b40fbe755c8a3b55a7d2f46e79a6c8` pinned java.naming/com/sun/jndi/ldap/LdapCtx.java
- sha256 `ac0faa1b1f79d0664a522110c87eb6727751b20921efb5830b95eb1514891924` pinned java.base/java/security/AccessController.java (byte-identical to jdk-24-ga's)
- sha256 `951ba5961dfcf7fbf56a14eb4eaec8fa6cd4f5f6fa2e5499a27c5767b8dde4b2` pinned java.xml/javax/xml/stream/XMLInputFactory.java
- sha256 `3031aaae3c71bc796d19b6ea114ac44d957bdafd6be93989f55779b0bd72d676` jdk-11-ga Obj.java
- sha256 `a756c8ad4f1754399cf462cba352e04cf8413c2a49b80a86a1823d3224160962` jdk-22-ga Obj.java
- sha256 `5cc4ac0ca1062f3771e45abe64fe8b27abbaae8ccaacac6e6e8ad823e5d8dd14` jdk-23-ga AccessController.java
- sha256 `ac0faa1b1f79d0664a522110c87eb6727751b20921efb5830b95eb1514891924` jdk-24-ga AccessController.java

This file's own hash is not listed here (it would change the file); the main agent records it.

## Direct witness (main agent)

The slice 19 witness of 04-slices.md, run under bash on map `217fce41…` (unchanged by this slice), with `RULE_TEST_SECONDS=300` on `make check`. The disposition and excluded counts were taken on crosscheck-names.md `447ed099…`; the later one-line method edit changes no `- disposition:` or `- excluded unique-jdk:` line.

| step | observed |
|---|---|
| cross-check | `exit=0`; `in-scope names the map cannot classify: 0` printed once |
| dispositions | 55 ambiguous + absent per-name lines; 55 `- disposition:` lines |
| excluded unique-jdk | 58 per-name lines; 58 `- excluded unique-jdk:` lines |
| `make check` | `exit=0`; `failed=0` once; `timed out` 0; `passed=92 failed=0`; `Ran 329 tests`, `OK (skipped=113)` |
| `make regress-java` | `exit=0`; remoting 729/741 (98.4%), 741 points, precision 100.0%; Stapler 234/240 (97.5%), 234 points, precision 100.0%; `real 1079.72` |
| source-sink | 11 functions; 11 `- read:` lines |

Load averages by `uptime`: 1.62 5.17 7.47 before `make check`, 8.12 8.32 6.79 between the two runs, and 9.34 17.01 16.07 after the regress. The regress took 1,079.72 s, 90% of C75's 1,200 s bound, under heavy load.

## Reviews and verdicts (main agent)

- **Code review (the C81 review of the cross-check): SHIP** in round 1 (see `### Label review`). No map change.
- Judgement calls 1–5 await the user's confirmation before slice 20 (C72). Call 1 (`DirContext.search`/`InitialDirContext.search` lack the sink/deserialize that `Context.lookup` carries for the same decode) is confirmed by the reviewer from source. It needs a map change outside this slice's file scope, so it is the user's to route.
