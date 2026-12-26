# Research 1: Java release support (Gate 1, C4)

Asked by the main agent on 2026-09-29 (sf-research, read/fetch only; saved by the main agent).
Decision: which Java SE releases the Java map covers (C4).

## Q1. Which releases are still updated on 2026-09-29, and until when

8, 11, 17, 21 and 25 all still get updates from both Eclipse Temurin and Amazon Corretto; 27 is the current non-LTS feature release.

| Release | Temurin ("at least") | Corretto end of life |
|---|---|---|
| 8 | Dec 2030 | Dec 2030 |
| 11 | Oct 2027 | Jan 2032 |
| 17 | Oct 2027 | Oct 2029 |
| 21 | Dec 2029 | Oct 2030 |
| 25 | Sep 2031 | Oct 2032 |

26: Temurin support ended Sep 2026.

Sources: https://adoptium.net/support/ and https://aws.amazon.com/corretto/faqs/, fetched 2026-09-29 (no page date shown). The two vendors' end dates differ for 11 and 17; both still update both on 2026-09-29, so the difference does not change C4.

Oracle's Premier/Extended dates are UNCONFIRMED: https://www.oracle.com/java/technologies/java-se-support-roadmap.html (and mirrors, and the lifetime-support PDF) returned HTTP 403. Search-engine summaries only (secondary): Extended Support to Dec 2030 for 8, Jan 2032 for 11; next LTS planned as 29 in Sep 2027.

Consequence: the earlier Q2 rationale ("17, 21 and 25 are every supported long-term release") is wrong.

## Q2. Which releases are LTS; newest GA

LTS: 8, 11, 17, 21, 25 (Temurin). JDK 27 reached General Availability on 15 September 2026 (https://openjdk.org/projects/jdk/27/) and is not LTS; it is the newest GA release.

## Q3. When JAXB and the Java EE / CORBA modules left the JDK

JEP 320, "Remove the Java EE and CORBA Modules" (Closed / Delivered), removed them in Java SE 11 (https://openjdk.org/jeps/320): `java.xml.ws`, `java.xml.bind`, `java.activation`, `java.xml.ws.annotation`, `java.corba`, `java.transaction`, `java.se.ee`, `jdk.xml.ws`, `jdk.xml.bind`.

## Local measurement (main agent, OpenJDK 27 at /opt/homebrew/opt/openjdk)

- `javac --release N` compiles an empty class for N = 8, 9, 10, 11, 17, 21, 25, 27 (exit 0; 8 warns "obsolete and will be removed in a future release"). So the installed JDK carries API records back to 8.
- A file using `javax.xml.bind.JAXBContext` and `org.omg.CORBA.ORB` compiles with `--release 8` (0 errors) and fails with `--release 11` (3 errors), matching JEP 320.
