# Research 1: Python stdlib modules removed before and in 3.14, and the current stable line

Date: 2026-09-23
Verdict: ANSWERED
Decision: Gate 1 row C5 of docs/plans/python-map/01-product.md: which standard-library modules the Python semantic map covers beyond Python 3.14's own library.

## Q1. Standard-library modules removed in Python 3.13

Source: "What's New In Python 3.13", https://docs.python.org/3/whatsnew/3.13.html (served as Python 3.14.7 documentation, fetched 2026-09-23). Python 3.13 itself was released 2024-10-07.

### (a) PEP 594 dead batteries: 19 modules
Section: "Removed Modules And APIs" > "PEP 594: Remove "dead batteries" from the standard library"

aifc, audioop, cgi, cgitb, chunk, crypt, imghdr, mailcap, msilib, nis, nntplib, ossaudiodev, pipes, sndhdr, spwd, sunau, telnetlib, uu, xdrlib

Cross-check: PEP 594, https://peps.python.org/pep-0594/, Status: Final, section "Deprecated modules". Its table gives removal version 3.13 for exactly these 19 modules. (method: documented)

### (b) Other modules or subpackages removed in 3.13
Section: "Removed Modules And APIs" > "2to3"
- `lib2to3` (module) and the `2to3` program. Deprecated in 3.11.

Section: "Removed Modules And APIs" > "tkinter.tix"
- `tkinter.tix` (submodule). Deprecated in 3.6.

PEP 594 does not cover either of these. The other subsections under "Removed Modules And APIs" (builtins, configparser, importlib.metadata, locale, opcode, optparse, pathlib, re, turtle, typing, unittest, urllib, webbrowser) remove APIs inside modules that still exist, not whole modules. One edge case is under "typing": it removes the `typing.io` and `typing.re` namespaces. These were pseudo-submodule namespaces inside `typing`, not importable stdlib modules. (method: documented)

**QA1/QA2 is confirmed:** Python 3.13 removed 21 modules in total: the 19 from PEP 594, plus `lib2to3` and `tkinter.tix`.

## Q2. Were any whole modules removed in Python 3.14?

No. Source: "What's new in Python 3.14", https://docs.python.org/3/whatsnew/3.14.html (Python 3.14.7 documentation). The "Removed" section has entries for argparse, ast, asyncio, email, importlib.abc, itertools, pathlib, pkgutil, pty, sqlite3 and urllib. Each one removes an API inside a module that still exists. None removes a whole module. (method: documented)

## Q3. Is 3.14 the newest stable CPython line as of 2026-09-23?

Yes. The latest patch release is **3.14.7, released 2026-08-05**.

- PEP 745, "Python 3.14 Release Schedule", https://peps.python.org/pep-0745/ (last modified 2026-08-06), section "Release schedule": 3.14.0 final on 2025-10-07, and "3.14.7: Wednesday, 2026-08-05". The next expected release is 3.14.8 on 2026-10-06. (documented)
- PEP 790, "Python 3.15 Release Schedule", https://peps.python.org/pep-0790/ (last modified 2026-09-01): the latest actual release is "3.15.0 candidate 2: Tuesday, 2026-09-01", and "3.15.0 final: Thursday, 2026-10-01" is still expected. 3.15 is therefore a prerelease on 2026-09-23. (documented)
- python.org Downloads, https://www.python.org/downloads/, "Active Python Releases": 3.15 is listed as "pre-release" (planned for 2026-10-01) and 3.14 as "bugfix". The newest release listed is Python 3.14.7 (Aug. 5, 2026). (observed)

**Time-sensitivity:** 3.15.0 final is due 2026-10-01, eight days after this research. After that date, 3.14 will no longer be the newest stable line.

## Conflicts and alternatives relevant to C5

- **The current wording is too narrow.** "The 19 modules Python 3.13 removed (PEP 594)" misses `lib2to3` and `tkinter.tix`, which 3.13 also removed.
- **"Removed before 3.14" also includes 3.12.** "What's New In Python 3.12" (https://docs.python.org/3/whatsnew/3.12.html, "Removed" section) removed the whole modules `distutils` (PEP 632), `imp`, `asynchat`, `asyncore` and `smtpd`. The last three are also PEP 594 modules with removal version 3.12 (PEP 594, "Deprecated modules"). So PEP 594 lists 22 modules in total, not 19.
- **Removals in earlier releases were not surveyed.** This covers only 3.12 and 3.13; releases before 3.12 were not checked.
- **Recommendation.** Scope C5 by the removal release rather than by PEP. For example: "modules removed in 3.13: the 19 from PEP 594 plus lib2to3 and tkinter.tix". Then decide explicitly whether the modules removed in 3.12 are also in scope.
- **Consider the 3.15 timing.** With 3.15.0 due on 2026-10-01, decide whether the map is pinned to 3.14.

## Limitations

- These are summaries of the fetched pages made by the fetch tool, not character-exact quotes. The URLs and section headings are the authority.
- docs.python.org/3/ is currently served as the 3.14.7 docs. After 3.15 ships, these URLs will serve the 3.15 docs. For durable citations, use https://docs.python.org/3.14/whatsnew/3.13.html and https://docs.python.org/3.14/whatsnew/3.14.html.
