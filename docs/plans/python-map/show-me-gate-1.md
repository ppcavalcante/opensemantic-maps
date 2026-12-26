## What problem do we have?

Someone reviewing an unfamiliar Python codebase for security has to answer:
where does untrusted data enter, where does the program do something
irreversible (run a command, write a file, query a database, render a page),
and where are the checks. For Go they get that in seconds with a stated
coverage guarantee; for Python they fall back to rule packs that only flag
suspected bugs and never say what they did not look at.

## How will we solve it?

A Python semantic map: point it at any Python repository and get every place
it uses Python's standard library to take in untrusted data, do something
consequential, or check something, labelled from the same fixed vocabulary as
Go and anchored to its enclosing function.

```text
point the map at a Python repo   -> in seconds, every standard-library place
                                    that takes in untrusted data, does
                                    something consequential (run a command,
                                    write a file, open a connection,
                                    deserialize, render a template) or checks
                                    something
read one point                   -> its label (same fixed vocabulary as Go)
                                    and its enclosing function
ask "what was not looked at?"    -> every standard-library item is mapped
                                    with a role or excluded with a written
                                    reason; none left unreviewed
ask "how much does it find?"     -> a recall number for each of two real
                                    projects, published separately
look for framework / ORM usage   -> not covered yet (Flask, Django, FastAPI,
                                    SQLAlchemy): later maps on the same
                                    machinery
```

Scope decided at this Gate:

- In: Python 3.14's standard library (newest stable line on 2026-09-23:
  3.14.7) (C4), plus 26 removed modules, each marked with the release that
  removed it (C5):
  - 21 removed in 3.13: aifc, audioop, cgi, cgitb, chunk, crypt, imghdr,
    mailcap, msilib, nis, nntplib, ossaudiodev, pipes, sndhdr, spwd, sunau,
    telnetlib, uu, xdrlib, lib2to3, tkinter.tix
  - 5 removed in 3.12: distutils, imp, asynchat, asyncore, smtpd
- Python 3.15 ships 2026-10-01; we keep 3.14 and review 3.15 later as a diff
  of new items (C8).
- Out (non-goals): web frameworks and third-party libraries (Flask, Django,
  FastAPI, requests, SQLAlchemy) (C1); deciding whether anything is a
  vulnerability; releases older than 3.14 beyond the 26 modules, and anything
  removed before 3.12; any change to the Go map or its results.
- Screens: no UI.

## How will we confirm it is solved?

All checks below are planned, not yet run.

```text
coverage report over 3.14 + 26 modules -> 0 unreviewed       -> precondition
project A, exact independent truth     -> recall >= 90%      -> reported alone
project B, exact independent truth     -> recall >= 90%      -> reported alone
lines maintainers marked `# nosec`     -> weaker floor        -> reported beside
```

Recall is the share of every real use of a mapped standard-library item in a
project that the map finds (C2, C9). It counts only once the coverage report
shows zero unreviewed.

Decided later, at Gate 2: how to build the exact ground truth (C3), which two
projects (C6), and what counts as one standard-library item (C7).

Recommendation: Approve. Scope, success bar and non-goals are each settled by
your answers (C1, C2, C4, C5, C8, C9), and the three open choices are
technical ones correctly deferred to Gate 2.

Limits: If an exact, independent Python ground truth (C3) proves infeasible at
Gate 2, the success metric reopens here at Gate 1. If the chosen projects (C6)
have few `# nosec` lines, that floor is weak. Removals before 3.12 were not
surveyed; they are out of scope by your decision. The version facts come from
summarised pages, not exact quotes.

Status: Gate 1 (Product) QA is READY; awaiting your decision.

Sources: docs/plans/python-map/01-product.md (C1-C9, Problem, Success metric,
Non-goals, Announcement, Screens); evidence/research-1.md (Q1-Q3);
gate-1-qa.md (Limitations).

Approve Gate 1, or what should change?
