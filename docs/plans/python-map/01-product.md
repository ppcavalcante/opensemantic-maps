# Product: Python semantic map
## Clarifications and decisions
| ID | Class | Status | Owning Gate | Target Gate | Question or disposition | Selected value or policy | Decision source |
|---|---|---|---|---|---|---|---|
| C1 | user clarification | resolved | Gate 1 | none | Scope: the standard library alone, or the standard library plus web frameworks | Standard library only; framework maps (Flask, Django, FastAPI) are later, separate follow-ups | user answer, Gate 1 grilling Q1 |
| C2 | user clarification | resolved | Gate 1 | none | Success bar: what proves the Python map is done | Every standard-library symbol classified (0 unreviewed), and recall >= 90% on EACH of two real Python projects (C9), measured against an exact, independent ground truth; `# nosec` coverage reported beside it | user answer, Gate 1 grilling Q2 |
| C3 | user clarification | deferred | Gate 1 | Gate 2 | How to build the exact, independent ground truth for Python recall (Go uses a go/types oracle) |  |  |
| C4 | user clarification | resolved | Gate 1 | none | Which Python release the standard-library map covers | Python 3.14 (newest stable line on 2026-09-23: 3.14.7, evidence/research-1.md Q3); a later release is reviewed as a diff of new items | user answer, Gate 1 grilling Q3 |
| C5 | user clarification | resolved | Gate 1 | none | Which modules removed before 3.14 the map also covers (evidence/research-1.md Q1, Q2 and the 3.12 note) | 26 modules, each marked with the release that removed it: the 21 removed in 3.13 (PEP 594's aifc, audioop, cgi, cgitb, chunk, crypt, imghdr, mailcap, msilib, nis, nntplib, ossaudiodev, pipes, sndhdr, spwd, sunau, telnetlib, uu, xdrlib; plus lib2to3 and tkinter.tix) and the 5 removed in 3.12 (distutils, imp, asynchat, asyncore, smtpd); nothing removed before 3.12 | user answer, Gate 1 grilling Q4 and Q6 |
| C6 | user clarification | deferred | Gate 1 | Gate 2 | Which two real Python projects the recall is measured on (Go used caddy and filebrowser, pinned by commit) |  |  |
| C7 | user clarification | deferred | Gate 1 | Gate 2 | What counts as one standard-library item to classify (Go's list comes from Go's own API record, D12; Python has no equivalent record) |  |  |
| C8 | user clarification | resolved | Gate 1 | none | Python 3.15.0 final ships 2026-10-01 (evidence/research-1.md Q3): pin to 3.14 or wait for 3.15 | Keep 3.14; review 3.15 as a diff of new items once it ships | user answer, Gate 1 grilling Q5 |
| C9 | user clarification | resolved | Gate 1 | none | Is the 90% recall bar per project or the two projects combined | Per project: each of the two projects must reach 90% on its own, reported separately (as the Go baselines are) | user answer, Gate 1 grilling Q7 |
## Problem
Someone reviewing an unfamiliar Python codebase for security has to answer: where does untrusted data enter, where does the program do something irreversible (run a command, write a file, query a database, render a page), and where are the checks. Today they can do that for Go in seconds, with a stated coverage guarantee, but for Python they fall back to rule packs that only flag suspected bugs and never say what they did not look at.
## Success metric
Recall of at least 90% on each of two real Python projects, each measured and reported on its own, measured against an exact, independent ground truth: the share of every real use of a mapped standard-library item in those projects that the map finds. It is reported beside a second, weaker floor (the lines maintainers marked `# nosec`), and it counts only once the coverage report shows every standard-library item of Python 3.14, plus the 26 modules removed in 3.12 and 3.13 (C5), classified, with zero left unreviewed.
## Non-goals
- Web frameworks and third-party libraries (Flask, Django, FastAPI, requests, SQLAlchemy): later follow-ups on the same machinery (C1).
- Deciding whether any finding is a vulnerability: the map marks places to look and reaches no verdict, as for Go.
- Python releases older than 3.14, beyond the 26 removed modules of C5; modules removed before 3.12.
- Changes to the Go map or its results.
## Announcement — the blog post before the feature
Point the semantic map at any Python repository and in seconds get every place it uses Python's standard library to take in untrusted data, do something consequential (run a command, write a file, open a connection, deserialize, render a template) or check something, each labelled from the same fixed vocabulary as Go and anchored to its enclosing function. Every item in Python 3.14's standard library, plus the 26 old modules removed in 3.12 and 3.13, has been reviewed: mapped with a role, or excluded with a written reason, with none left unreviewed. We measured how much it finds against an exact ground truth on two real projects, and we publish each project's number separately. Requests, database access and auth checks that go through a web framework or an ORM (Flask, Django, FastAPI, SQLAlchemy) are not covered yet: those maps come next, on the same machinery, as they did for Go.
## Screens
No UI.
sf-red-team: not triggered — Gate 1 has no plan to challenge
