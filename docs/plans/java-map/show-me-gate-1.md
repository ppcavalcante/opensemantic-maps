## What problem do we have?

Go and Python have a complete, labelled map of their security-relevant API; Java does not. Opengrep's bundled Java rules fire only when they judge something wrong: on Jenkins Stapler, 122 Java rules gave 81 findings, 80 self-labelled low confidence and 1 with no confidence field. A reader of a Java codebase still cannot ask "where does untrusted data enter, and where does it reach something irreversible?" and trust that the answer is complete. (A hypothesis, not a measurement: Java may suit pattern matching better than Python did, because typed metavariables were measured to work in Java and not in Python.)

## How will we solve it?

A map of the JDK only, with every name on its surface decided.

```text
point the tools at a Java codebase -> in seconds, a labelled map of where it
                                      reads untrusted input, runs commands, opens
                                      files, deserializes data, builds SQL and
                                      configures TLS
ask what was looked at             -> a coverage figure you can decompose: every
                                      name labelled, or excluded with a reason
use any JDK API from Java 8 to 27  -> it is on the surface, including the Java
                                      EE and CORBA names removed in 11 (JEP 320)
read a hit                         -> no defect asserted; it shows where to look
```

What counts:

- **C1** The JDK only. Framework maps (Servlet, Spring, Jakarta EE) come later, as Go's followed its stdlib map.
- **C2** Java SE (the 20 `java.*` modules `java.se` requires, 21 with `java.se`) plus every other JDK module whose exported packages ordinary programs import at run time (e.g. `com.sun.net.httpserver`, `jdk.net`, `jdk.security.auth`); not the tool modules. Java 8, which has no modules: the packages `javac --release 8` lets application code use.
- **C4** Java 8 through 27: every release Temurin and Corretto still update on 2026-09-29 (LTS 8, 11, 17, 21, 25) plus the newest GA release, 27. Oracle's dates are unconfirmed.
- **C5** One name per method, decided once for all its overloads.
- **C6** Classes, interfaces, enums and records; `public` and `protected` methods and fields. Fixed-value constants (`static final` numbers and strings) are left out.

Not in scope: frameworks and third-party libraries; JDK tool modules and `jdk.internal.*`; releases before 8; per-overload decisions; Kotlin, Scala, Groovy and Android's `android.*`; any vocabulary change beyond its own rule (a new facet needs two languages, roles stay at eight). Screens: no UI.

Deferred to Gate 2, under their IDs: **C3** the exact module list across 8-27 and where Java 8's packages go (incl. `java.smartcardio`, `jdk.unsupported`, `jdk.scripting.nashorn`); **C8** the two corpora; **C9** the Java type-checking oracle; **C10** how the per-release surface is produced; **C11** the lint-suppression marker the floor counts.

## How will we confirm it is solved?

All four checks (C7) are planned; none has run.

```text
whole Java surface         -> 0 unreviewed                  -> coverage report
two pinned Java projects   -> map alone finds >= 90% of the -> recall tool, floor
                              oracle's uses of mapped names    reported beside it
every new source-sink fn   -> read by hand before quoting   -> hand read
bundled Java rules vs map  -> 0 in-scope names unclassified -> cross-check
```

Recommendation: approve. The scope and the bar are the ones Go and Python were held to, and every open technical choice is held under its own ID for Gate 2.

Limits: C3's module boundary, the corpora, the oracle and the floor's marker are not yet chosen, so recall cannot be estimated now. Oracle's support dates are unconfirmed (HTTP 403). QA note N1 (non-blocking): read C4's "those releases" as every release from 8 to 27. No grilling transcript exists; the decision rows are the record of your answers. Only OpenJDK 27 is installed; releases 8-26 were probed by single-name compiles.

Status: Gate 1 QA is READY on round 3 (round 1 UNKNOWN: C4's LTS claim had no source; round 2 REVISE: F13, F14). You answered Q1-Q5 "agree". C4 was re-asked as Q6 after the research showed Java 8 and 11 still updated by Temurin and Corretto, and you chose 8 through 27. One addition to flag: C7 reports a floor beside recall (the lines maintainers marked to silence a security linter, as Python's `# nosec` floor was). That is the one place the document adds to what the Q5 text listed. You agreed to "the bar unchanged from Python", and the floor was part of that bar.

Sources: product document `docs/plans/java-map/01-product.md` (C1-C11, Problem, Success metric, Non-goals, Announcement, Screens); release research Q1-Q3; Gate 1 QA round 3.

Approve Gate 1, or what should change?
