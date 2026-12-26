# Census 3: the `source-sink` proxy census re-run with the final include rule (C42, C95)

2026-11-11, run by the main agent. C42 (Gate 2) requires red-team-1 F2's census to be re-run on Cacti before Gate 3 closes, with the include rule as finally decided (C61 as amended by C83). Gate 3 QA round 1 (gate-3-qa.md G3Q-2) found that it had not been run.

## Method

- **Scripts.** red-team-1's `ss.py` (every include is a sink) and `ss2.py` (an include with `$` in its path is a sink) are rerun unchanged, so the numbers can be compared. `census-3/ss3.py` is `ss2.py` with one change: the include trigger is C83's complement. An include is a sink when its operand holds a `$`-variable, a `->` or `?->` call, a `::` static call, or a call to a function other than `dirname`. `diff` shows only that line, the docstring and the `mhelp` import path.
- **How the census counts.**
  - Function bodies are found by `function name(...)` and brace matching. The rest of each file is `<file>`.
  - A scope counts when it holds a raw source (a superglobal, `$argv`, `getenv(`, `php://input`, `getallheaders(`) and a sink.
  - "print-only" means the only sink in the scope is `echo`/`print`/`<?=`.
- **Corpora.** The pinned checkouts are Cacti `42a8591b78c588f9060c7f6a36e1101341665d65` and FreshRSS `6af8ebcbff9f10ec8fc7573879aa6151bc68ac56`, as `git rev-parse HEAD` printed them.
- **Scopes.**
  - Cacti excludes `^(include/vendor/|plugins/|tests/|rector\.php$)`.
  - FreshRSS excludes `^(lib/(marienfressinaud|phpgt|phpmailer|simplepie)/|extensions/(node_modules|symbolic|vendor)/|node_modules/|vendor/)`, as probe-3's `lists.sh` does.
- **Command.** `cd <dir of script> && python3 <script> <corpus> '<exclude regex>'`.

## Results

| Corpus | Script | fn: source + non-print sink | `<file>`: source + non-print sink | fn: print-only | `<file>`: print-only | Scopes (fn / `<file>`) |
|---|---|---|---|---|---|---|
| Cacti | ss.py (every include) | 65 | 138 | 11 | 2 | 3,043 / 459 |
| Cacti | ss2.py (`$` in the path) | 62 | 30 | 13 | 106 | 3,043 / 459 |
| Cacti | **ss3.py (C83)** | **63** | **30** | **12** | **106** | 3,043 / 459 |
| FreshRSS | ss.py | 10 | 11 | 3 | 5 | 1,968 / 641 |
| FreshRSS | ss2.py | 10 | 9 | 3 | 6 | 1,968 / 641 |
| FreshRSS | **ss3.py (C83)** | **10** | **9** | **3** | **6** | 1,968 / 641 |

The ss.py row for Cacti reproduces red-team-1's figures (76 functions, 140 `<file>` scopes with any sink).

## Reading

- Under C83, Cacti's non-print `source-sink` list is about 93 scopes (63 functions, 30 `<file>`), down from 203.
- Another 118 (12 functions, 106 `<file>`) join a source with `echo`/`print` alone. They enter the list only if the `echo`/`print` construct is mapped as a sink. C42 shows that count to the user when the label is classified.
- FreshRSS's lists are 19 non-print and 9 print-only.
- For comparison, the largest earlier lists were 66 functions (pm2) and 40 (growthbook).

## Limits

- **A text proxy.** It works from regexes over comment-stripped source with strings kept. It counts any `header(`, `fopen(` or `->query(` as a sink, and any `$_SERVER` as a source. It also counts scopes, not the map's eventual labels, so it over-counts against the real `source-sink` list.
- **No real run.** No engine or oracle was run. The real list is measured at the deciding regress (P75).
