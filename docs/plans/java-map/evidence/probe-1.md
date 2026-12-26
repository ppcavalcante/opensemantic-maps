# Probe 1: enumerating the Java API surface of releases 8–27 with the installed JDK 27 (Gate 2, C3 and C10)

Run on 2026-09-29 by a probe subagent. The probe was read-only on the repository, apart from this file and `probe-1/`. It used the Homebrew OpenJDK at `/opt/homebrew/opt/openjdk/bin`: `openjdk version "27" 2026-09-15`, `javac 27`, `lib/ct.sym` 11,395,268 bytes. The machine's load average was 115–138 on 10 cores throughout.

The sources are copied in `probe-1/`:
- `SurfaceProbe.java` is the probe.
- `analyze.py`, `analyze2.py` and `vischeck.py` made the tables below.
- `se8-spec-packages.txt` lists the 217 packages of the Java SE 8 API specification.

All outputs were written under `/tmp/java-surface-probe/` (31 MB) and not kept. No class files were written: the probe calls `JavacTask.analyze()` only, and the compile checks wrote to `cls/` directories, which were then deleted.

## What the probe counts

`SurfaceProbe.java` compiles `class P {}` through `javax.tools` / `JavacTask` with `--release N -proc:none`. It then walks the platform API that javac exposes for N from `ct.sym`:
- **Releases 9 and later:** the probe adds `--add-modules ALL-SYSTEM`. For each module in `Elements.getAllModuleElements()` it records the module's `requires` and `exports` directives. For each package the module holds, it records whether the package is exported unqualified (U), exported only to named modules (Q), or not exported (N). A second task without `--add-modules` records which modules resolve by default.
- **Release 8** has no module graph. The package list is taken from the `ct.sym` entries under a release directory whose code contains `8`. `ct.sym` groups release-8 data by the module each package later joined, and the probe keeps that group name. Each package is resolved with `Elements.getPackageElement` under `--release 8`, and all 233 resolved.
- **Types:** every `public` or `protected` class, interface, enum, record and annotation type, nested ones included (binary names, e.g. `java.util.Map$Entry`). A nested type is walked only if its enclosing type is walked.
- **Methods (C5):** the `public` and `protected` methods a type *declares*, collapsed to one name per (type, method name). The number of overloads is kept. Constructors are not listed (C6: calling a constructor counts as using the class).
- **Fields (C6):** the `public` and `protected` fields a type declares, plus enum constants. A field is a *constant* if it is `static final` and has a compile-time constant value (`VariableElement.getConstantValue() != null`). C6 leaves constants out; enum constants are not compile-time constants and are kept.
- **Flags:** `forRemoval` and `preview` are read from javac's symbol flags `DEPRECATED_REMOVAL` and `PREVIEW_API`. This needs `--add-exports jdk.compiler/com.sun.tools.javac.code=ALL-UNNAMED`. The annotation route does not work for either flag:
  - `getAnnotation(Deprecated.class).forRemoval()` throws `IncompleteAnnotationException` on release-8 data.
  - javac keeps no annotation mirror for `@PreviewFeature`.
- **Supertypes:** each type row also carries its direct supertypes, used in §3 to tell a moved declaration from a removed one.

The tables in §2 and §3 count only packages exported unqualified. In release 8 every package counts.

## Commands run

```sh
J=/opt/homebrew/opt/openjdk/bin
cd /tmp/java-surface-probe
# item 2: full enumeration, six releases
for r in 8 11 17 21 25 27; do
  /usr/bin/time -l $J/java --add-exports jdk.compiler/com.sun.tools.javac.code=ALL-UNNAMED \
    src/SurfaceProbe.java $r out/r$r.tsv 2> out/r$r.err
done
# items 3-4: tables
python3 analyze.py  > out/analyze.txt     # per-release table, unions, removed/added, item-4 lists
python3 analyze2.py > out/analyze2.txt    # removed-name classes; module timeline 9..27
python3 vischeck.py > out/vis.txt         # javac --release N (no --add-modules) sees each module?
# item 4 input: Java SE 8 spec package list
curl -sS https://docs.oracle.com/javase/8/docs/api/overview-frame.html -o se8-overview-frame.html
grep -o 'package-frame.html" target="packageFrame">[^<]*' se8-overview-frame.html | sed 's/.*>//' | sort -u > se8-spec-packages.txt
# item 5: modules and packages only, intermediate releases
for r in 9 10 12 13 14 15 16 18 19 20 22 23 24 26; do
  $J/java --add-exports jdk.compiler/com.sun.tools.javac.code=ALL-UNNAMED \
    src/SurfaceProbe.java $r out/mods/m$r.tsv --modules-only
done
unzip -Z1 $JAVA_HOME/lib/ct.sym | cut -d/ -f1 | sort | uniq -c   # release codes in ct.sym
# item 5: one symbol per intermediate release, compiled at N and at N-1
printf 'class C { void m() throws Exception { Object o = %s; } }\n' "$expr" > C.java
$J/javac --release $N -Xlint:-options -d cls C.java; $J/javac --release $((N-1)) -Xlint:-options -d cls C.java
```

## 2. Per release

| release | modules seen (ALL-SYSTEM) | modules with ≥1 unqualified export | java.se closure (incl. java.se, java.base) | packages exported unqualified | types | method names (C5) | method declarations (overloads) | fields, non-constant | enum constants | fields, constant (left out by C6) | forRemoval types / methods / fields | preview types / all preview-flagged | wall time | max RSS | peak footprint |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|---|---:|---:|---:|
| 8 | – | – | – | 233 | 4,651 | 31,942 | 35,892 | 3,407 | 658 | 2,813 | 0 / 0 / 0 | 0 / 0 | 1.91 s | 258 MB | 226 MB |
| 11 | 64 | 42 | 21 | 226 | 4,694 | 33,286 | 37,457 | 3,284 | 1,171 | 3,160 | 122 / 10 / 13 | 0 / 0 | 2.23 s | 259 MB | 227 MB |
| 17 | 65 | 44 | 21 | 227 | 4,672 | 33,769 | 38,552 | 3,545 | 1,128 | 3,139 | 30 / 32 / 13 | 5 / 18 | 2.06 s | 269 MB | 237 MB |
| 21 | 64 | 43 | 21 | 226 | 4,727 | 34,122 | 38,957 | 3,555 | 1,207 | 3,150 | 38 / 49 / 1 | 40 / 64 | 2.03 s | 261 MB | 229 MB |
| 25 | 64 | 43 | 21 | 232 | 4,986 | 35,291 | 40,391 | 3,601 | 1,543 | 3,319 | 84 / 117 / 20 | 22 / 24 | 1.84 s | 240 MB | 211 MB |
| 27 | 63 | 42 | 21 | 230 | 4,989 | 35,283 | 40,397 | 3,608 | 1,564 | 3,339 | 77 / 110 / 20 | 22 / 28 | 2.32 s | 262 MB | 230 MB |

- **Times and memory:** each figure comes from `/usr/bin/time -l` for the last full run of each release. Earlier runs of the same program took 1.9–3.8 s. A whole release is enumerated in about 2 s, and the six take about 12 s.
- **Type kinds in 27:** 3,159 classes, 1,610 interfaces, 166 enums, 50 annotation types and 4 records. 843 types are nested and 166 are `protected`.
- **Records:** there are 0 in 8 and 11, 1 in 17, 2 in 21, and 4 in 25 and 27.
- **Packages not exported unqualified**, which the counts above leave out. `ct.sym` holds almost no other packages:
  - `jdk.internal.event` (qualified to `jdk.jfr`) and `jdk.internal.vm.vector` (to `jdk.incubator.vector`) in 17–27;
  - `jdk.internal.access.foreign` and `jdk.internal.misc` (to `jdk.incubator.foreign`) in 17;
  - `sun.print` (not exported) in 25 and 27.
- **The java.se closure** is 19 modules in 9 and 10. It lacks `java.net.http` and `java.transaction.xa`, which are in it from 11. From 11 on it is 21 modules, `java.se` itself and `java.base` included. `java.se` lists `java.base` as `requires transitive` only from 24 (`requires java.base`, not transitive, in 9–23), so the script adds `java.base` explicitly.
- **Preview APIs are in the data.** In 27 the 22 preview types are:
  - `StructuredTaskScope` (with its 5 nested types) and `StructureViolationException`;
  - `LazyConstant`;
  - `PEMEncoder`, `PEMDecoder`, `PEM`, `BinaryEncodable` and `javax.crypto.CryptoException`;
  - 9 `javax.lang.model.util.*Preview` visitors.

  In 21 they are the whole `java.lang.foreign` package, plus `ScopedValue`, `StringTemplate`, `FormatProcessor` and `TemplateRuntime`, `StructuredTaskScope` and 2 `com.sun.source.tree` types.
- **Two names change kind between releases.** `java.nio.ByteOrder` is a class through 25 and an enum in 27. `StructuredTaskScope` is a class in 21 and an interface from 25.
- **Module moves:** 3 types change module (or release-8 group): the `java.transaction.xa` types are grouped under `java.sql` in release 8.

## 3. Union across 8, 11, 17, 21, 25, 27

A surface name here is a type, a method name (type#name), a non-constant field or an enum constant, keyed by the declaring type's binary name.

| set | union | types | method names | fields + enum constants | in some release but not in 27 | in 27 but not in 8 |
|---|---:|---:|---:|---:|---:|---:|
| all packages exported unqualified (tool modules included) | 51,548 | 5,980 | 39,950 | 5,618 | 6,104 | 9,790 |
| without the 7 tool modules (§4) | 49,198 | 5,578 | 38,251 | 5,369 | 5,859 | 7,685 |

- **Per release (all exported):** 8 has 40,658 names, 11 has 42,435, 17 has 43,114, 21 has 43,611, 25 has 45,421 and 27 has 45,444.
- **Removed names by the last release they appear in (all exported):** 8: 4,554; 11: 936; 17: 366; 21: 116; 25: 132.
- **The largest removed groups** are `org.omg.CORBA` (1,235), `org.omg.DynamicAny` (747), `jdk.nashorn.api` (573), `javax.xml.bind` (433), `org.omg.CosNaming` (315), `org.omg.PortableServer` (314), `jdk.incubator.foreign` (280), `javax.xml.ws` (256), `com.sun.javadoc` (208), `javax.xml.soap` (204) and `java.awt.peer` (187).
- **1,100 removed names came and went inside 11–25** and are absent in 8, e.g. `com.sun.jarsigner.*` and the `StringTemplate`/`FormatProcessor` preview of 21.

**What "removed" means for the 5,859 names outside tool modules**:

| kind | class | names |
|---|---|---:|
| type | the type is gone from 27 | 955 |
| method | its type is gone | 4,305 |
| field | its type is gone | 417 |
| method | the type is still in 27; the method is gone | 121 |
| field | the type is still in 27; the field is gone | 24 |
| method | the type still has the method in 27, declared in a supertype (only the override or declaration moved) | 37 |

The last row comes from keying a name on its declaring type. It makes a method look removed when only its declaration moved: a call `x.m()` still compiles.
- `java.io.FileInputStream#finalize` and `java.awt.image.ColorModel#finalize` are now declared only in `java.lang.Object`.
- `com.sun.management.ThreadMXBean#dumpAllThreads` and `#getThreadInfo` are now declared only in `java.lang.management.ThreadMXBean`.

C10 has to decide whether a name records where it is declared or which types have it as a member.

**Ten removed names (examples):**

| name | kind | present in (of 8/11/17/21/25/27) |
|---|---|---|
| `javax.xml.bind.JAXBContext` | type | 8 |
| `org.omg.CORBA.ORB` | type | 8 |
| `java.lang.Runtime#runFinalizersOnExit` | method | 8 |
| `jdk.nashorn.api.scripting.NashornScriptEngineFactory` | type | 8, 11 |
| `java.util.jar.Pack200` | type | 8, 11 |
| `java.security.acl.Acl` | type | 8, 11 |
| `java.rmi.activation.Activatable` | type | 8, 11 |
| `java.lang.Compiler` | type | 8, 11, 17 |
| `java.applet.Applet` | type | 8–25 |
| `java.lang.Thread#stop` | method | 8–25 (forRemoval in 25; `Thread` is still in 27) |

Two more cases stand out:
- `sun.misc.Unsafe#defineAnonymousClass` is present in 11 only. `sun.misc` is not in the release-8 data at all (§4).
- `java.lang.SecurityManager` and `System#getSecurityManager` are **not** removed: they are present in all six releases.

## 4. Modules and packages outside `java.se`

**Releases 9–27.** The table lists every module outside the java.se closure that exports at least one package unqualified, in any release from 9 to 27.
- The data comes from the six full runs and the 13 modules-only runs of §5.
- "not resolved by default" means javac without `--add-modules` does not put the module in an unnamed-module program's graph. `vischeck.py` confirmed this for the six full releases by compiling one reference to each module.
- Name counts are the union over 11–27, from the full runs only.

| class | module | releases with an unqualified export | not resolved by default | names (union 11–27) | exported packages |
|---|---|---|---|---:|---|
| tool | jdk.compiler | 9–27 | – | 1,046 | com.sun.source.doctree, com.sun.source.tree, com.sun.source.util, com.sun.tools.javac |
| tool | jdk.javadoc | 9–27 | – | 276 | com.sun.javadoc, com.sun.tools.doclets, com.sun.tools.doclets.standard, com.sun.tools.javadoc, jdk.javadoc.doclet |
| tool | jdk.jshell | 9–27 | – | 353 | jdk.jshell, jdk.jshell.execution, jdk.jshell.spi, jdk.jshell.tool |
| tool | jdk.jdi | 9–27 | – | 590 | com.sun.jdi, com.sun.jdi.connect, com.sun.jdi.connect.spi, com.sun.jdi.event, com.sun.jdi.request |
| tool | jdk.attach | 9–27 | – | 35 | com.sun.tools.attach, com.sun.tools.attach.spi |
| tool | jdk.jconsole | 9–27 | – | 19 | com.sun.tools.jconsole |
| tool (borderline) | jdk.jartool | 9–27 | – | 31 | com.sun.jarsigner (a jarsigner plugin API, gone after 17), jdk.security.jarsigner (a JarSigner API that applications can call) |
| application | jdk.httpserver | 9–27 | – | 132 | com.sun.net.httpserver, com.sun.net.httpserver.spi |
| application | jdk.net | 9–27 | – | 42 | jdk.net, jdk.nio |
| application | jdk.sctp | 9–27 | – | 126 | com.sun.nio.sctp |
| application | jdk.security.auth | 9–27 | – | 122 | com.sun.security.auth, .callback, .login, .module |
| application | jdk.security.jgss | 9–27 | – | 22 | com.sun.security.jgss |
| application | jdk.management | 9–27 | – | 89 | com.sun.management, jdk.management |
| application | jdk.jfr | 11–27 | – | 284 | jdk.jfr, jdk.jfr.consumer |
| application | jdk.management.jfr | 11–27 | – | 85 | jdk.management.jfr |
| application | jdk.nio.mapmode | 15–27 | – | 3 | jdk.nio.mapmode |
| borderline | java.smartcardio | 9–27 | 9–10 | 77 | javax.smartcardio |
| borderline | jdk.unsupported | 9–27 | – | 143 | com.sun.nio.file, sun.misc, sun.reflect |
| borderline | jdk.scripting.nashorn | 9–14 | – | 572 | jdk.nashorn.api.scripting, jdk.nashorn.api.tree |
| borderline | jdk.jsobject | 9–25 | – | 10 | netscape.javascript (forRemoval in 25; gone in 26) |
| borderline | jdk.xml.dom | 9–27 | – | 1,012 | org.w3c.dom.css, org.w3c.dom.html, org.w3c.dom.stylesheets, org.w3c.dom.xpath |
| borderline | jdk.accessibility | 9–27 | – | 152 | com.sun.java.accessibility.util |
| borderline | jdk.dynalink | 9–27 | – | 192 | jdk.dynalink, .beans, .linker, .linker.support, .support |
| borderline (incubator) | jdk.incubator.httpclient | 9–10 | 9–10 | – | jdk.incubator.http |
| borderline (incubator) | jdk.incubator.foreign | 14–18 | 14–18 | 280 | jdk.incubator.foreign |
| borderline (incubator) | jdk.incubator.concurrent | 19–20 | 19–20 | – | jdk.incubator.concurrent |
| borderline (incubator) | jdk.incubator.vector | 16–27 | 16–26 (see note) | 680 | jdk.incubator.vector |
| SE 8 API, outside java.se in 9–10 | java.activation, java.corba, java.transaction, java.xml.bind, java.xml.ws, java.xml.ws.annotation | 9–10 (then removed, JEP 320) | 9–10 | (in the release-8 counts) | javax.activation; javax.activity, javax.rmi, javax.rmi.CORBA, org.omg.* (27 packages); javax.transaction; javax.xml.bind.*; javax.jws, javax.jws.soap, javax.xml.soap, javax.xml.ws.*; javax.annotation |

- **`jdk.crypto.*`:** `jdk.crypto.cryptoki` (9–27) and `jdk.crypto.ec` (9–21) are in the module list but export no package in any release. In the 19 module-aware releases, these modules export nothing unqualified in any release: `java.se`, `java.se.ee` (9–10), `jdk.charsets`, `jdk.crypto.cryptoki`, `jdk.crypto.ec`, `jdk.editpad`, `jdk.hotspot.agent`, `jdk.incubator.jpackage`, `jdk.internal.ed`, `jdk.internal.jvmstat`, `jdk.internal.le`, `jdk.internal.md`, `jdk.internal.opt`, `jdk.jcmd`, `jdk.jdeps`, `jdk.jdwp.agent`, `jdk.jlink`, `jdk.jpackage`, `jdk.jstatd`, `jdk.localedata`, `jdk.management.agent`, `jdk.naming.dns`, `jdk.naming.rmi`, `jdk.pack`, `jdk.policytool`, `jdk.rmic` and `jdk.zipfs`.
- **The `jdk.incubator.vector` note (a finding about the tooling):** under `--release 27`, javac resolves `jdk.incubator.vector` by default, and `jdk.incubator.vector.VectorSpecies.class` compiles. Plain `javac` 27 without `--release` rejects the same file with "package jdk.incubator.vector is not visible", and so does `--release 26`. The current release's `ct.sym` data therefore does not reproduce the running JDK's incubator rule. This was measured on this Homebrew build only.
- **Removal warnings:** in 25 and 27, javac warns `[removal]` on `jdk.net.NetworkPermission`, `com.sun.security.jgss.InquireSecContextPermission`, `com.sun.jdi.JDIPermission` and `com.sun.tools.attach.AttachPermission`, and in 25 on `netscape.javascript.JSObject`. These are the permission classes left over from the Security Manager.
- **"Internal proprietary API" warnings:** javac warns on `com.sun.nio.file` from `jdk.unsupported` in 11–27, as it does on `java.awt.peer` in 8.

**Release 8.** It exposes 233 packages. All 217 packages of the Java SE 8 specification are among them (0 missing), and 16 are outside it. Each is given with its `ct.sym` group, its type count and whether `javac --release 8` compiles a reference to it. The 16 hold 856 surface names.

| package | ct.sym group (later module) | types | `--release 8` |
|---|---|---:|---|
| com.sun.management | jdk.management | 10 | compiles |
| com.sun.net.httpserver | jdk.httpserver | 18 | compiles |
| com.sun.net.httpserver.spi | jdk.httpserver | 1 | compiles |
| com.sun.nio.sctp | jdk.sctp | 21 | compiles |
| com.sun.security.auth | jdk.security.auth | 14 | compiles |
| com.sun.security.auth.callback | jdk.security.auth | 1 | compiles |
| com.sun.security.auth.login | jdk.security.auth | 1 | compiles |
| com.sun.security.auth.module | jdk.security.auth | 4 | compiles |
| com.sun.security.jgss | jdk.security.jgss | 6 | compiles |
| jdk.net | jdk.net | 5 | compiles |
| jdk.nashorn.api.scripting | jdk.scripting.nashorn | 9 | compiles |
| jdk (`jdk.Exported`) | java.base | 1 | compiles |
| org.w3c.dom.ranges | java.xml | 3 | compiles |
| org.w3c.dom.traversal | java.xml | 4 | compiles |
| java.awt.peer | java.base (sic) | 32 | compiles, warning "internal proprietary API" |
| java.awt.dnd.peer | java.base (sic) | 3 | compiles, warning "internal proprietary API" |

**`sun.misc`, `sun.reflect` and `com.sun.nio.file` are not in the release-8 data.** `javac --release 8` rejects `sun.misc.Unsafe`, `sun.misc.BASE64Encoder`, `sun.reflect.Reflection` and `com.sun.nio.file.SensitivityWatchEventModifier` with "package … does not exist". Under C2's release-8 rule, `jdk.unsupported`'s names therefore enter the surface from 9 only. `jdk.nashorn.api.tree` is also absent in 8; it arrived in 9.

## 5. Deprecation flags and intermediate releases

- **forRemoval:** yes. `ct.sym` carries `@Deprecated(forRemoval=true)`, which javac exposes as the `DEPRECATED_REMOVAL` symbol flag (counts in §2; release 8 is 0, since the element was added in 9). The value is per release: `Thread#stop` is flagged in 25. javac also emits `[removal]` warnings from this data under `--release N` (§4). The `since` element was not examined.
- **Preview:** yes, through the `PREVIEW_API` flag (§2). Under `--release 14`, `"".formatted()` fails with "formatted(Object...) is a preview API and is disabled by default".
- **Intermediate releases:** every release from 8 to 27 has its own data. `ct.sym`'s directory codes use all of `8`, `9` and `A`–`R` (10–27). `javac --help` lists 8 through 27. The modules-only runs (19.8 s for all 14) and a one-symbol compile check agree:

| release | modules seen | packages exported unqualified | symbol new in N | compiles at N | at N−1 |
|---|---:|---:|---|---|---|
| 9 | 69 | 275 | `java.util.List.of()` | yes | no |
| 10 | 68 | 273 | `List.copyOf(...)` | yes | no |
| 12 | 64 | 228 | `"".indent(1)` | yes | no |
| 13 | 64 | 226 | `ByteBuffer.slice(int,int)` | yes | no |
| 14 | 65 | 227 | `java.io.Serial` | yes | no |
| 15 | 64 | 226 | `"".formatted()` | yes | no (a preview API in 14) |
| 16 | 65 | 227 | `Stream.toList()` | yes | no |
| 18 | 65 | 227 | `java.net.spi.InetAddressResolver` | yes | no |
| 19 | 65 | 228 | `Thread.threadId()` | yes | no |
| 20 | 65 | 228 | `Class.accessFlags()` | yes | no |
| 22 | 63 | 231 | `Console.isTerminal()` | yes | no |
| 23 | 64 | 231 | `NumberFormat.isStrict()` | yes | no |
| 24 | 64 | 231 | `java.util.stream.Gatherers` | yes | no |
| 26 | 63 | 230 | `java.net.http.HttpOption` | yes | no |

Only two error texts were read. The 15 row fails at 14 as a disabled preview API, and the 22 row fails at 21 with "cannot find symbol". For the other rows only the exit status was checked.

## Consequences for Gate 2

1. **C10:** the installed JDK alone can produce the surface for all 20 releases, with each name's first and last release. A full enumeration takes about 2 s and about 260 MB per release, so all 20 would take roughly 40 s. No other JDKs need to be downloaded.
2. **C10 must choose the naming key** (§3): by declaring type (as measured here: 37 false removals, all override or declaration moves) or by member of type.
3. **C3's candidate set is 33 modules** (§4 table). Seven are clear tool modules, with 2,350 names in the union. The borderline group is where the decision lies:
   - the incubators, 960 names, which are not resolved by default except under `--release 27`, see the note;
   - `jdk.xml.dom`, 1,012 names;
   - `jdk.scripting.nashorn`, 572;
   - `jdk.dynalink`, 192;
   - `jdk.accessibility`, 152;
   - `jdk.unsupported`, 143 names, and none in 8;
   - `java.smartcardio`, 77;
   - `jdk.jsobject`, 10.
4. **Release 8 adds nothing outside SE 8 that 9+ lacks,** except `java.awt.peer`/`java.awt.dnd.peer` (35 types, gone from 9) and `jdk.Exported`. The other 13 non-spec packages all map to a later module in the table above.
