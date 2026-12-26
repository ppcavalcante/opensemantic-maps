## What problem do we have?
The Python map is meant to label every standard-library call a program can
make, whichever Python it targets. A cross-check against Opengrep's own Python
rules found calls it cannot label at all, so a reader who trusts
"0 unreviewed" is told the map is complete while these stay invisible:

```text
removed from a live module   ssl.wrap_socket (gone in 3.12)
                             urllib.request.URLopener (gone in 3.14)
private, called on purpose   ssl._create_unverified_context
not known at all             what Python 3.15 adds
```

## How will we solve it?
Widen what the map covers to the versions the pinned stub library describes,
and to the private names programs call on purpose.

```text
scan code for any Python 3.10-3.15 -> that version's public stdlib is labelled,
                                      names removed since 3.10 and added in
                                      3.15 included (C1, C4)
call ssl._create_unverified_context -> classified: every private module-level
                                      function and variable in a public module,
                                      about 112 (C2)
call _pickle.load via pickle       -> resolves to its public name pickle.load
                                      (C5; how is decided at Gate 2)
read the completeness figure       -> still 0 unreviewed
```

Stays outside: Python 3.9 and older, and Python 2; private modules such as
`_thread` (45 top-level, 51 with submodules), so `_thread.start_new_thread(...)`
is still not labelled; new labels for the denial-of-service (`re.compile`) and
shell-escape (`shlex.quote`) gaps; Flask, Django, requests; and any change to
names already classified.

**Announcement:** "The Python map now covers every Python version from 3.10 to
3.15, not just 3.14. Calls to functions that Python removed after 3.10, such as
`ssl.wrap_socket`, and to what 3.15 adds are labelled like any other call [...]
`ssl._create_unverified_context`, the usual way to switch off certificate
checks, now shows up as the configuration point it is. Every stdlib call
Opengrep's own Python rules look for that exists in 3.10 to 3.15 is now
something the map has classified [...] The completeness figure still reads
0 unreviewed."

## How will we confirm it is solved?
All planned; nothing is measured yet (C3).

```text
re-run the 2026-09-27 cross-check -> in-scope names missing: 8 -> 0
widened list of names             -> 0 unreviewed
pip and borg                      -> recall >= 90% on each
every new source-sink hit         -> read by hand
```

The 8: `ssl.wrap_socket`, `urllib.request.URLopener`,
`urllib.request.FancyURLopener`, `importlib.abc.ResourceReader`,
`ssl._create_unverified_context`, `ssl._create_default_https_context`,
`_pickle.load`, `_pickle.loads`. The other 19 of the 27 are out of the count:
4 already classified, 5 spellings that name no stdlib object, 2 module names,
8 Python 2 or removed before 3.10.

Recommendation: approve Gate 1. Scope and measure come from your answers C1-C4; the only open item, C5, is how the surface is built, which is Gate 2's decision.
Limits: C2's "about 112" is pinned at Gate 2; the 45/51 private-module counts and version-guard checks are manual-tier and cite the QA report, not an evidence file (N2, non-blocking); the cross-check cannot see rules that match by method name alone (`$X.load(...)`).
Status: Gate 1 in progress; Gate QA READY on round 4. Next: Gate 2 (Architecture) resolves C5: how the multi-version surface and the private names are built and checked.
Sources: `01-product.md` (C1-C5, Problem, Success metric, Non-goals, Announcement); `evidence/crosscheck-names.md`; `gate-1-qa.md`; `docs/BASELINES.md` "Against the bundled Python rules (2026-09-27)".
Approve Gate 1, or what should change?
