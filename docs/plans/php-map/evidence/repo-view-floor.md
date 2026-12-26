# repo-view: tools/floor.py (Gate 3 grounding)
<!-- sf-repo-view result, 2026-11-11, HEAD 4fb96b6, manual tier (SMTC unhealthy); saved by the main agent from the returned report -->

**Tier:** manual (SMTC unhealthy, as the caller reported; no smtc leg ran). File: <repo>/tools/floor.py (218 lines).

## Declarations

| Declaration | Lines | Purpose | Callers |
|---|---|---|---|
| docstring | 2-36 | Grep mode at 16-25: `--marker` BRE, `--ext`, `--next-line`/`--same-line`, `--files`. Span mode at 27-36 | — |
| `MARKER` | 40 | `nolint:.*gosec` (Go default) | `main` 143, 164, 207 |
| `SPANS_HEADER` | 41 | `#spans\t1` | `read_spans` 62 |
| `KEY` | 42 | `[A-Z][A-Z0-9_]*` (FindSecBugs keys) | `read_spans` 71, `span_floor` 101 |
| `digits(v)` | 45-47 | ASCII digits, at most 9 | `read_spans` 69, 72 |
| `read_spans(path)` | 50-84 | parses the Java oracle's spans file (6 tab fields), dedupes declarations, exits 2 on a malformed line | `span_floor` 108 |
| `span_floor(a, starts)` | 87-135 | Keys file: a blank line, a `#` comment or one KEY per line; empty is refused. A site is covered when a point STARTS in `[start, end]`. Prints a member and a type line plus the unlisted count. `--misses` prints `file:start keys` only | `main` 176 |
| `main()` | 138-214 | argparse at 139-157 (`--spans` excludes the grep flags, 159-163); defaults at 164-168 (`.go`, `//`, same_line False = next-line); `starts` from records 171-174 | `__main__` 218; Makefile:303 (Go), :333 (Python), :391 (Java spans), :499-500 (JS, loop at :498); test_floor.py:16 |

**Grep mode, in detail (180-214):**
- Without `--files`: `grep -rn --include=*<ext> MARKER root` (181-183).
- With `--files`: batches of 500 run `grep -nH --null -- MARKER files` (185-195). Exit status above 1 is an error.
- Each hit gives one row `(file, line, code)`:
  - `--same-line`: the hit's own line.
  - `--next-line` (the default): if the hit line **starts with** `--comment` it becomes line+1, re-read with `open(path).read().splitlines()[ln-1]` (199-201). Otherwise it stays on its own line.
  - So the next-line mode means "a trailing marker covers its own line, a stand-alone marker covers only the next line". It is one line per site, never both.
- Output is `"{label} lines covered: h/n (p%)"`. With `--allow-empty` and no rows, it prints `0/0 (no markers in scope)` (203-205); otherwise no rows exits 1 (206-208).
- `--misses` **prints `code[:100]`, which is corpus text** (212-214).

## What the PHP map changes (C20, C38; 02-architecture.md row at :79)

C20 asks for a site to cover its own line plus the next line when the marker stands alone, plus `phpcs:disable`…`phpcs:enable` blocks, and only for codes from a reviewed key list. Neither existing mode fits:
- the grep mode has a single line per site, a mutually exclusive same-line/next-line choice (147-151), no key parsing (the BRE only) and no block state;
- the span mode reads the Java oracle's file, not the source.

A `phpcs` mode would have to add the following.

1. **A mode switch,** `--phpcs --keys tools/oracle/php/floor-keys.txt`, kept apart from both the grep flags and `--spans` (extend the guard at 159-163).
2. **A new keys grammar.**
   - `KEY` (42) refuses PHPCS codes, which are dotted `Standard.Category.Sniff[.Code]` with C20's `.*` families.
   - The C20 key file maps each key to built-ins, so a line holds a key plus names. `span_floor`'s reader (95-107) refuses that.
   - It needs its own reader. Keep the "empty list is refused" rule (105-107).
   - Matching is by prefix: a sniff or category key covers the codes beneath it, as C20's `WordPress.WP.AlternativeFunctions.*` implies.
3. **A per-file reader in Python instead of grep.** Block state needs sequential reading of each `--files` entry with `.php` or `.phtml` extensions. Decode explicitly (bytes or `errors="replace"`): the grep mode's `open(path)` (201) uses the locale encoding and can crash on non-UTF-8.
4. **Directive parsing.**
   - Recognise `phpcs:ignore`, `phpcs:disable` and `phpcs:enable`, followed by a comma-separated code list and an optional ` -- note`.
   - **A bare `phpcs:ignore` or `disable` is not a site.** Count it apart, as the span mode's "spans with no listed key" (131) does.
   - Codes that are not listed are counted, not dropped.
   - PHP comment forms are `//`, `#`, `/* … */` and docblock `*` lines. `#[` is a PHP 8 attribute, not a comment.
   - `--comment` is one prefix today (199), so stand-alone detection needs a set of prefixes.
   - The current test `code.strip().startswith(comment)` also treats `/* phpcs:ignore */ code();` as stand-alone.
5. **Sites as line sets or spans,** not single lines.
   - An `ignore` site is {own line}, plus {next line} when it stands alone.
   - A `disable` site is `[disable line, matching enable line or EOF]`. A bare `enable` closes every open code; `enable X` closes X only.
   - Coverage is span-mode style (`any(start <= ln <= end)`, 119), keyed by `(file, line)` from `starts` (171-174).
6. **Output.**
   - Separate lines for ignore lines and disable blocks, in the shape of span mode's member/type split (124-130), each with `0/0 (no … in scope)` under `--allow-empty`. FreshRSS and Cacti read 0/0 (C20).
   - **`--misses` must print `file:line` and keys only, never code (C38).** The grep mode's line 214 does not satisfy this; follow 132-135.
7. **The next line at EOF.** The grep mode's `[ln-1]` (201) raises IndexError when a stand-alone marker is the last line; the new mode must handle that case.

The Go, Python, Java and JS modes stay as they are, and their output must stay byte-identical (test_floor.py GoDefaults and JavaScript T46).

## Gate 2 grounding (§6) checked at HEAD

| Citation | Status |
|---|---|
| floor grep mode docstring `:16-24` | **`:16-25`** |
| args `:138-157`, MARKER `:40`, ext default `:166`, label default `:178` | correct |
| span mode `:26-36` | **`:27-36`** |
| Makefile floor calls `:303`, `:333`, `:391`, `:431-432`, `:498-500` | correct |
| tools/scan.sh `:20-22`, `:32-46`, `:42` | correct; the no-`SCAN_FILES` path is `:48-79` (echo 48, scan 49, Markdown ends 79), cited as `:49-79` |
| tools/_common.sh `:8-18` | correct |
| Makefile `SCAN_FILES` `:327`, `:382`, `:479` | correct |
| tools/test-rules.sh `:41`, `:18`, `:21-23`, `:14`, `:29-33`, `:45-51`, `:54-57` | correct |
| tools/feed.py `is_test` `:101-115`, `JS_EXT` `:97`, Go `:325-328`, `.py` `:329-330`, package `:331-332`, origin `:385` | correct |
| feed.py JS anchor `:313-323` | **`:313-324`** (`js =` 313, branch 314-324) |
| feed.py Java anchor `:333-345` | **`:333-347`** (the `_BIDI` count is at 346-347) |
| tools/compose.py `:12-14`, `:48`, `:56`, `:64-73`, `:116-124`, `:166-175`, `:169`, `:208-211` | correct |
| tools/limit.py `:1-11` | correct |

---
