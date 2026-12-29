#!/usr/bin/env python3
"""
Recall of a map against the lint-suppression lines of a corpus: a free floor.

    python3 tools/floor.py corpus/caddy poi.jsonl [--misses]
    python3 tools/floor.py corpus/pip poi.jsonl --marker nosec --ext .py --comment '#' \\
        --same-line --label nosec-reviewed --files scan-results/pip.files --allow-empty

Every `//nolint:gosec` is a line where a security linter fired AND a maintainer
looked and wrote down a judgement. That makes them an independent, human-curated
set of security-relevant lines the map did not produce — a free recall floor.
It is biased toward what gosec checks, so it is a floor, not ground truth; the
go/types oracle (tools/recall.py) is the exact measure for mapped APIs. Python's
`# nosec` (bandit) is the same idea.

The defaults are the Go floor, formerly gosec_recall.py. `--marker` is a grep
basic regular expression, searched in files ending in `--ext` (repeatable:
`--ext .js --ext .ts`). With
`--next-line` (the default) a directive on a line of its own — the line starts
with `--comment` — applies to the next line; with `--same-line` a marker covers
only its own line (bandit reads `# nosec` only there). `--files LIST` searches
only the listed files (paths relative to <root>, one per line). A point covers a
line when it STARTS there. Some gosec rules are not about API constructs at all
(struct fields named like secrets, integer overflow, index bounds); those misses
are expected for an API map and are listed so they can be read, not hidden.

Java's floor is a span mode (java-map C36, C45, C51):

    python3 tools/floor.py corpus/remoting poi.jsonl --spans remoting.spans \\
        --keys tools/oracle/java/fsb-security-keys.txt

A floor site is a @SuppressFBWarnings declaration the Java oracle wrote to the
spans file whose keys include one in the keys file; it is covered when a point
STARTS inside the declaration's lines. Member and type declarations are counted
apart, and spans naming no listed key are counted, never dropped silently. No
corpus text is printed: `--misses` gives file:start and listed keys only.

PHP's floor is a phpcs mode (php-map C20, C58):

    python3 tools/floor.py corpus/cacti poi.jsonl --phpcs tools/oracle/php/floor-keys.txt \
        --files scan-results/cacti.files

A key line is `<code>\t<surface id>[,<surface id>...]`: a PHP_CodeSniffer code or sniff
and the built-ins it fires on; a key covers the codes beneath it on a `.` boundary. Each
listed .php/.phtml file is read as bytes, decoded with errors="replace", and split at LF.
A `phpcs:ignore <codes>` (or `@phpcs:ignore`) naming a covered code is a site covering its own line, and the
next line when it stands alone after `//`, `#` (not `#[`), `/*` or `*`; a `phpcs:disable
<codes>` naming one is a block that runs until every covered code it names is re-enabled
(a bare `phpcs:enable` re-enables all, `phpcs:enable X` the codes beneath X) or to EOF. A
site is covered when a point STARTS on one of its lines. A bare marker, one naming no
covered code, a code over 8 segments or 256 bytes (C36's bound), `phpcs:ignoreFile`, the legacy `@codingStandardsIgnore*` and `NOSONAR` are
not sites, and are counted apart. `--misses` gives file:line and the keys file's keys only.

C#'s floor is its own mode (csharp-map C23, C44):

    python3 tools/floor.py corpus/btcpay poi.jsonl --csharp tools/oracle/csharp/floor-keys.txt \
        --files scan-results/btcpay.files

A key line is `<id>\t<surface id>[,<surface id>...]` or `<id>\t-`: a CA or SCS analyzer id and
the surface names it fires on (documentation only). Each listed .cs, .cshtml and .razor file is
read as bytes, decoded with errors="replace" and lexed as feed.py lexes C# (comments and strings
skipped). A `#pragma warning disable <ids>` naming a key is a region from its line to the
`#pragma warning restore` naming that id (a bare restore restores all) or to EOF; a
`[SuppressMessage("<category>", "<id>[:<title>]", …)]` naming a key, on a member or a type, is a
span from its line to the end of the declaration it attributes (its closing `}` or `;`). A site is
covered when a point STARTS on one of its lines. A bare `disable`, one naming no key, a
SuppressMessage naming none, and an `assembly:` or `module:` SuppressMessage are not sites and are
counted apart. `--misses` gives file:line and the keys only.
"""
import argparse, bisect, collections, json, re, subprocess, sys, unicodedata

MARKER = "nolint:.*gosec"
SPANS_HEADER = "#spans\t1"
KEY = re.compile(r"[A-Z][A-Z0-9_]*")


def digits(v):
    """a count or 1-based line: ASCII digits, at most 9 (int() refuses past 4,300)"""
    return v.isascii() and v.isdigit() and len(v) <= 9


def read_spans(path):
    """[(file, start, end, level, keys)] of a C51 spans file; exits 2 naming the
    file on a missing file or any malformed line (TJ13: a forged line is refused)"""
    def bad(why):
        print(f"error: {path}: {why}", file=sys.stderr)
        sys.exit(2)
    try:
        lines = open(path, encoding="utf-8", newline="\n").read().split("\n")
    except (OSError, UnicodeDecodeError) as e:
        bad(f"unreadable spans file ({type(e).__name__})")
    if lines[-1] == "":
        lines.pop()
    if not lines or lines[0] != SPANS_HEADER:
        bad("no #spans header line")
    spans, seen = [], set()
    for n, line in enumerate(lines[1:], 2):
        row = line.split("\t")
        # a file is printed by --misses: printable only; lines are 1-based (C51)
        if (len(row) != 6 or not row[0] or not row[0].isprintable()
                or not digits(row[1]) or not digits(row[2])
                or not 1 <= int(row[1]) <= int(row[2]) or row[3] not in ("type", "member")
                or not (row[4] == "-" or all(KEY.fullmatch(k) for k in row[4].split(",")))
                or not digits(row[5])):
            bad(f"line {n}: malformed spans line")
        keys = () if row[4] == "-" else tuple(row[4].split(","))
        # One declaration is one span. The oracle writes a line per javac
        # declaration node, so `@A static String a = .., b = ..;` (one shared
        # modifiers node) or two annotated methods on one line repeat a line;
        # the same span with its keys in another order is the same declaration.
        # `other` is not compared: floor prints no `other` count.
        span = (row[0], int(row[1]), int(row[2]), row[3], tuple(sorted(set(keys))))
        if span not in seen:
            seen.add(span)
            spans.append(span)
    return spans


def span_floor(a, starts):
    # an empty key list measures nothing: refused even with --allow-empty, which
    # regress-java passes (that flag is about a corpus with no spans)
    try:
        lines = open(a.keys, encoding="utf-8", newline="\n").read().split("\n")
    except (OSError, UnicodeDecodeError) as e:
        print(f"error: {a.keys}: unreadable keys file ({type(e).__name__})", file=sys.stderr)
        sys.exit(2)
    # a line is blank, a comment starting in column 1, or exactly one key: a BOM,
    # an indented or inline comment, or a lowercase key would silently drop a key
    listed = set()
    for n, line in enumerate(lines, 1):
        if not line.strip() or line.startswith("#"):
            continue
        if not KEY.fullmatch(line):
            print(f"error: {a.keys}: line {n}: not a key (one [A-Z][A-Z0-9_]* per line)", file=sys.stderr)
            sys.exit(2)
        listed.add(line)
    if not listed:
        print(f"error: {a.keys}: no key — nothing to measure", file=sys.stderr)
        sys.exit(2)
    spans = read_spans(a.spans)
    by_file = collections.defaultdict(list)
    for f, ln in starts:
        by_file[f].append(ln)
    sites = {"member": [], "type": []}
    unlisted = 0
    for f, start, end, level, keys in spans:
        mine = [k for k in keys if k in listed]
        if not mine:
            unlisted += 1
            continue
        hit = any(start <= ln <= end for ln in by_file.get(f, ()))
        sites[level].append((f, start, mine, hit))
    if not sites["member"] and not sites["type"] and not a.allow_empty:
        raise SystemExit(f"error: no @SuppressFBWarnings span with a listed key in {a.spans} — nothing measured")
    label = a.label or "fsb-reviewed"
    for level, word in (("member", "lines"), ("type", "types")):
        rows = sites[level]
        if rows:
            h = sum(1 for r in rows if r[3])
            print(f"{label} {word} covered: {h}/{len(rows)} ({100 * h / len(rows):.0f}%)")
        else:
            print(f"{label} {word} covered: 0/0 (no spans in scope)")
    print(f"fsb spans with no listed key: {unlisted}")
    if a.misses:
        for f, start, mine, hit in sites["member"] + sites["type"]:
            if not hit:
                print(f"  miss {f}:{start} {','.join(mine)}")


# php-map C58: a PHP_CodeSniffer code (`Standard.Category.Sniff[.Code]`, or a prefix of one)
# and a surface id (no blank, no comma)
PHPCS_CODE = re.compile(r"[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z0-9_]+)*")
PHPCS_MAX_SEGMENTS, PHPCS_MAX_BYTES = 8, 256      # php-map C36's bound on a name, for a marker's code
PHPCS_ID = re.compile(r"[^\s,]+")
PHP_EXT = (".php", ".phtml")              # tools/corpus.py's php
# a directive after a PHP comment opener: `//`, `#` (never `#[`, an attribute), `/*`, or a
# docblock line's leading `*`; PHPCS reads the `phpcs:` word in any letter case, and an `@` before it
# (`@phpcs:ignore`) is read as the same marker, never dropped uncounted; PHPCS's own handling of it is unchecked
PHPCS_MARK = re.compile(r"(?:^\s*\*|//|#(?!\[)|/\*+)\s*@?phpcs:(ignoreFile|ignore|disable|enable)(?![A-Za-z])(.*)", re.I)
PHPCS_CODES = re.compile(r"\s*([A-Za-z0-9_.]+(?:\s*,\s*[A-Za-z0-9_.]+)*)?")
PHPCS_OTHER = re.compile(r"@codingStandardsIgnore|NOSONAR")


def read_phpcs_keys(path):
    """{code: (surface id, ...)} of a C58 keys file; exits 2 naming the file on a missing
    or empty file, or a line that is neither blank, a column-1 comment nor `<code>\t<ids>`"""
    def bad(why):
        print(f"error: {path}: {why}", file=sys.stderr)
        sys.exit(2)
    try:
        lines = open(path, encoding="utf-8", newline="\n").read().split("\n")
    except (OSError, UnicodeDecodeError) as e:
        bad(f"unreadable keys file ({type(e).__name__})")
    keys = {}
    for n, line in enumerate(lines, 1):
        if not line.strip() or line.startswith("#"):
            continue
        row = line.split("\t")
        if (len(row) != 2 or not PHPCS_CODE.fullmatch(row[0]) or row[0] in keys
                or not all(PHPCS_ID.fullmatch(i) for i in row[1].split(","))):
            bad(f"line {n}: not `<code>\\t<surface id>[,<surface id>...]`, or a code twice")
        keys[row[0]] = tuple(row[1].split(","))
    if not keys:
        bad("no key — nothing to measure")
    return keys


def beneath_key(code, key):
    """does `key` cover `code`: the same, or a prefix of it on a `.` boundary (C58)"""
    return code == key or code.startswith(key + ".")


def printable(path):
    """a path as --misses prints it: every Cc, Cf, Cs, Zl or Zp character as \\uXXXX (C38)"""
    return "".join(f"\\u{ord(c):04x}" if unicodedata.category(c) in ("Cc", "Cf", "Cs", "Zl", "Zp") else c
                   for c in path)


def phpcs_sites(text, keys):
    """-> ([(line, (lines covered), keys)] ignore sites, [(start, end, keys)] disable blocks,
    markers that name no listed code) of one file's text"""
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()
    # an open block is [start, {code: key}, codes still open, last enable line]; `beneath` indexes
    # each open (block, code) under every `.`-prefix of its code, so an `enable X` costs only the
    # entries filed under X, and each entry is popped once (security round 1, Minor 1)
    ignores, blocks, other, open_, beneath = [], [], 0, {}, collections.defaultdict(list)

    def close(b, code, n):
        blk = open_.get(b)
        if blk is None or code not in blk[2]:
            return                                     # closed already, under another prefix
        blk[2].discard(code)
        blk[3] = n
        if not blk[2]:
            blocks.append((blk[0], n, sorted(set(blk[1].values()))))
            del open_[b]
    for n, line in enumerate(lines, 1):
        m = PHPCS_MARK.search(line)
        if m is None:
            other += len(PHPCS_OTHER.findall(line))
            continue
        word = m.group(1).lower()
        # the comma-separated codes that follow; a note (` -- …`), `*/` or `?>` ends the list
        codes = [c.strip() for c in (PHPCS_CODES.match(m.group(2)).group(1) or "").split(",") if c.strip()]
        if word == "enable":
            if not codes:                              # a bare enable re-enables every code
                for b in list(open_):
                    for code in list(open_[b][2]):
                        close(b, code, n)
                beneath.clear()
            for x in codes:
                for b, code in beneath.pop(x, ()):
                    close(b, code, n)
            continue
        # C36's bound on a fact name, applied to a code (security round 2): one over 8 segments or
        # 256 bytes is counted apart and never indexed, whose `.`-prefixes would cost its square
        # (real PHPCS codes have at most 4 segments)
        if word == "ignorefile":
            other += 1
            continue
        wide = {c for c in codes if c.count(".") >= PHPCS_MAX_SEGMENTS or len(c.encode()) > PHPCS_MAX_BYTES}
        listed = {c: next(k for k in keys if beneath_key(c, k)) for c in codes
                  if c not in wide and any(beneath_key(c, k) for k in keys)}
        # each over-bound code is one count; a marker naming no listed code and none over the
        # bound is one count, as before
        other += len(wide) or (0 if listed else 1)
        if not listed:
            continue
        if word == "ignore":
            head = line.lstrip()
            alone = (head.startswith(("//", "*")) or head.startswith("#") and not head.startswith("#[")
                     or head.startswith("/*") and ("*/" not in head or not head.split("*/", 1)[1].strip()))
            ignores.append((n, (n, n + 1) if alone and n < len(lines) else (n,), sorted(set(listed.values()))))
        else:
            open_[n] = [n, listed, set(listed), None]
            for code in listed:
                parts = code.split(".")
                for i in range(1, len(parts) + 1):
                    beneath[".".join(parts[:i])].append((n, code))
    for blk in open_.values():                         # unclosed: to EOF
        blocks.append((blk[0], max(len(lines), blk[0]), sorted(set(blk[1].values()))))
    return ignores, sorted(blocks), other


def phpcs_floor(a, starts):
    keys = read_phpcs_keys(a.phpcs)
    root = a.root.rstrip("/")
    try:
        listed = [f for f in open(a.files, encoding="utf-8").read().splitlines() if f.endswith(PHP_EXT)]
    except (OSError, UnicodeDecodeError) as e:
        print(f"error: {a.files}: unreadable --files list ({type(e).__name__})", file=sys.stderr)
        sys.exit(2)
    ignores, blocks, other = [], [], 0
    at = collections.defaultdict(list)                  # file -> its points' start lines, sorted
    for g, ln in sorted(starts):
        at[g].append(ln)
    for f in listed:
        with open(f"{root}/{f}", "rb") as fh:
            i, b, o = phpcs_sites(fh.read().decode("utf-8", errors="replace"), keys)
        ignores += [(f, n, cov, ks, any((f, ln) in starts for ln in cov)) for n, cov, ks in i]
        # a block is covered when a point starts in [s, e]: one bisect into the file's sorted
        # starts, not a walk over its lines (a block may run to EOF)
        blocks += [(f, s, ks, bisect.bisect_left(at[f], s) < bisect.bisect_right(at[f], e)) for s, e, ks in b]
        other += o
    if not ignores and not blocks and not a.allow_empty:
        raise SystemExit(f"error: no phpcs marker naming a listed code in {a.files} — nothing measured")
    for rows, what, empty in ((ignores, "ignore lines", "markers"), (blocks, "disable blocks", "blocks")):
        if rows:
            h = sum(1 for r in rows if r[-1])
            print(f"phpcs-reviewed {what} covered: {h}/{len(rows)} ({100 * h / len(rows):.0f}%)")
        else:
            print(f"phpcs-reviewed {what} covered: 0/0 (no {empty} in scope)")
    print(f"phpcs markers with no listed code: {other}")
    if a.misses:
        for f, n, *rest in ignores + [(f, s, None, ks, hit) for f, s, ks, hit in blocks]:
            if not rest[-1]:
                print(f"  miss {printable(f)}:{n} {','.join(rest[-2])}")


CS_KEY = re.compile(r"(?:CA|SCS)[0-9]{4}")           # C23: a Microsoft CA or a Security Code Scan id
CS_SURFACE_ID = re.compile(r"[A-Za-z_][A-Za-z0-9_`.]*")
CS_EXT = (".cs", ".cshtml", ".razor")                  # tools/corpus.py's csharp
CS_PRAGMA = re.compile(r"[ \t]*#[ \t]*pragma[ \t]+warning[ \t]+(disable|restore)\b([^\n]*)")
CS_SUPPRESS = ("SuppressMessage", "SuppressMessageAttribute")


def read_csharp_keys(path):
    """{id: (surface id, ...) or ()} of a C23 keys file; exits 2 naming the file on a missing or
    empty file, or a line that is neither blank, a column-1 comment nor `<id>\t<ids or ->`"""
    def bad(why):
        print(f"error: {path}: {why}", file=sys.stderr)
        sys.exit(2)
    try:
        lines = open(path, encoding="utf-8", newline="\n").read().split("\n")
    except (OSError, UnicodeDecodeError) as e:
        bad(f"unreadable keys file ({type(e).__name__})")
    keys = {}
    for n, line in enumerate(lines, 1):
        if not line.strip() or line.startswith("#"):
            continue
        row = line.split("\t")
        if (len(row) != 2 or not CS_KEY.fullmatch(row[0]) or row[0] in keys
                or row[1] != "-" and not all(CS_SURFACE_ID.fullmatch(i) for i in row[1].split(","))):
            bad(f"line {n}: not `<CA or SCS id>\\t<surface id>[,<surface id>...]` or `<id>\\t-`, or an id twice")
        keys[row[0]] = () if row[1] == "-" else tuple(row[1].split(","))
    if not keys:
        bad("no key — nothing to measure")
    return keys


def _feed():
    """tools/feed.py beside this file, for its C# lexer (never from sys.path: `python -I` too)"""
    import importlib.util, pathlib
    spec = importlib.util.spec_from_file_location("feed", pathlib.Path(__file__).resolve().parent / "feed.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _cs_string_value(tok_text):
    """a regular or verbatim string literal's text between its quotes, or None"""
    m = re.fullmatch(r'@?"((?:[^"\\]|\\.|"")*)"', tok_text)
    return m.group(1) if m else None


CS_STRING_BODY = re.compile(r'(?:[^"\\\n]|\\.)*+')       # a regular string's body, possessive: no backtracking
CS_VERBATIM_BODY = re.compile(r'(?:[^"]|"")*+')


def _cs_strings(args, limit):
    """the first `limit` string literals (regular or verbatim) in `args`, one forward pass: an
    unterminated one is skipped from its end, never rescanned (review round 1, item 7)"""
    out, i, n = [], 0, len(args)
    while len(out) < limit:
        q = args.find('"', i)
        if q < 0:
            break
        verbatim = q > 0 and args[q - 1] == "@"
        e = (CS_VERBATIM_BODY if verbatim else CS_STRING_BODY).match(args, q + 1).end()
        if e < n and args[e] == '"':
            out.append(args[q - verbatim:e + 1])
            i = e + 1
        else:
            i = e + 1                                  # past its newline or the end
    return out


def _cs_match(toks):
    """{an opener's index: the first later `)`, `]` or `}` closing it at its depth}, one pass"""
    pending, match = collections.defaultdict(list), {}
    for i, t in enumerate(toks):
        if t[2] in ")]}":
            for o in pending.pop((t[2], t[3]), ()):
                match[o] = i
        elif t[2] in "([{":
            pending[(")]}"["([{".index(t[2])], t[3])].append(i)
    return match


def csharp_sites(text, keys, lex):
    """-> ([(start, end, keys)] pragma regions, [(start, end, keys)] SuppressMessage spans, markers
    naming no key) of one file's text; `lex` is feed.cs_tokens. Every pass is linear: brackets
    are matched once, strings scanned forward, and one declaration's end found once for all its
    attribute lists (review round 1, item 7)"""
    lines = text.split("\n")
    if lines[-1] == "":
        lines.pop()
    directives = []
    toks = lex(text, directives)                       # the live `#` lines only (item 8)
    regions, other, open_ = [], 0, {}                  # open_: id -> the line its region starts
    for n, line in directives:
        m = CS_PRAGMA.match(line)
        if not m:
            continue
        ids = [x.strip() for x in m.group(2).split("//", 1)[0].split(",") if x.strip()]
        if m.group(1) == "restore":
            for x in ids or list(open_):
                if x in open_:
                    regions.append((open_.pop(x), n, [x]))
            continue
        listed = [x for x in ids if x in keys]
        if not listed:
            other += 1                                 # bare, or naming no key
        for x in listed:
            open_.setdefault(x, n)
    regions += [(s, max(len(lines), s), [x]) for x, s in open_.items()]
    # merge the regions one disable opened for several ids, each restored on its own line
    by_start = collections.defaultdict(list)
    for s, e, ks in regions:
        by_start[s].append((e, ks))
    regions = sorted((s, max(e for e, _ in v), sorted({k for _, ks in v for k in ks})) for s, v in by_start.items())
    spans = []
    match = _cs_match(toks)
    # the strings the lexer skips are absent from its tokens: read the attribute's arguments
    # from the text between its `(` and `)`, whose positions the tokens give
    offsets = [0]
    for ln in lines:
        offsets.append(offsets[-1] + len(ln) + 1)

    def at(t):
        return offsets[t[0] - 1] + t[1] - 1
    decl_end = {}                                      # an attribute list's `[` -> its declaration's end line

    def declaration_end(i):
        # past this and any further attribute lists at the `[`'s depth, to the `}` closing its
        # first `{`, or its `;` when one comes first; groups at that depth are jumped over
        depth, k, seen, end = toks[i][3], match[i] + 1, [i], None
        while k < len(toks):
            x = toks[k]
            if x[3] < depth or x[3] == depth and x[2] == "}":
                break
            if x[3] == depth and x[2] == ";":
                end = x[0]
                break
            if x[3] == depth and x[2] == "{":
                end = toks[match[k]][0] if k in match else len(lines)
                break
            if x[3] == depth and x[2] in "([":
                if x[2] == "[" and k in decl_end:
                    end = decl_end[k]
                    break
                if k not in match:
                    break
                if x[2] == "[":
                    seen.append(k)
                k = match[k] + 1
                continue
            k += 1
        for s in seen:
            decl_end[s] = end
        return end
    for i, t in enumerate(toks):
        if t[2] != "[" or i not in match:
            continue
        j, target, close = i + 1, None, match[i]
        if j + 1 < close and toks[j][2] in ("assembly", "module") and toks[j + 1][2] == ":":
            target, j = toks[j][2], j + 2
        while j < close:                               # each attribute of the list (item 8)
            # the attribute's name: a dotted name whose last part is SuppressMessage[Attribute]
            while j + 2 < close and toks[j + 1][2] == "." and toks[j][3] == t[3] + 1:
                j += 2
            name, j = toks[j][2], j + 1
            args = None
            if j < close and toks[j][2] == "(":
                if j not in match or match[j] > close:
                    break
                args, j = (j, match[j]), match[j] + 1
            if name in CS_SUPPRESS and args:
                strings = _cs_strings(text[at(toks[args[0]]) + 1:at(toks[args[1]])], 2)
                sid = (_cs_string_value(strings[1]) or "").split(":", 1)[0].strip() if len(strings) > 1 else ""
                if target or sid not in keys:
                    other += 1                         # global, or naming no key
                else:
                    end = decl_end[i] if i in decl_end else declaration_end(i)
                    spans.append((t[0], end or t[0], [sid]))
            if j < close and toks[j][2] == ",":
                j += 1
            else:
                break
    return regions, spans, other


def csharp_floor(a, starts):
    keys = read_csharp_keys(a.csharp)
    lex = _feed().cs_tokens
    root = a.root.rstrip("/")
    try:
        listed = [f for f in open(a.files, encoding="utf-8").read().splitlines() if f.endswith(CS_EXT)]
    except (OSError, UnicodeDecodeError) as e:
        print(f"error: {a.files}: unreadable --files list ({type(e).__name__})", file=sys.stderr)
        sys.exit(2)
    at = collections.defaultdict(list)                  # file -> its points' start lines, sorted
    for g, ln in sorted(starts):
        at[g].append(ln)
    regions, spans, other = [], [], 0
    for f in listed:
        with open(f"{root}/{f}", "rb") as fh:
            r, sp, o = csharp_sites(fh.read().decode("utf-8", errors="replace"), keys, lex)
        regions += [(f, s, ks, bisect.bisect_left(at[f], s) < bisect.bisect_right(at[f], e)) for s, e, ks in r]
        spans += [(f, s, ks, bisect.bisect_left(at[f], s) < bisect.bisect_right(at[f], e)) for s, e, ks in sp]
        other += o
    if not regions and not spans and not a.allow_empty:
        raise SystemExit(f"error: no #pragma or SuppressMessage naming a listed id in {a.files} — nothing measured")
    for rows, what, empty in ((regions, "pragma regions", "regions"), (spans, "SuppressMessage spans", "spans")):
        if rows:
            h = sum(1 for r in rows if r[-1])
            print(f"csharp-reviewed {what} covered: {h}/{len(rows)} ({100 * h / len(rows):.0f}%)")
        else:
            print(f"csharp-reviewed {what} covered: 0/0 (no {empty} in scope)")
    print(f"csharp markers with no listed id: {other}")
    if a.misses:
        for f, n, ks, hit in regions + spans:
            if not hit:
                print(f"  miss {printable(f)}:{n} {','.join(ks)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("records")
    ap.add_argument("--misses", action="store_true", help="list uncovered lines")
    ap.add_argument("--marker", help=f"grep basic regex of a reviewed line (default {MARKER})")
    ap.add_argument("--ext", action="append",
                    help="search files ending in this; repeat for several (default .go)")
    ap.add_argument("--comment", help="line-comment prefix (for --next-line; default //)")
    where = ap.add_mutually_exclusive_group()
    where.add_argument("--next-line", dest="same_line", action="store_false", default=None,
                       help="a directive on a line of its own applies to the next line (default)")
    where.add_argument("--same-line", dest="same_line", action="store_true", default=None,
                       help="a marker covers only its own line")
    ap.add_argument("--label", help="names the lines in the output (default gosec-reviewed; fsb-reviewed with --spans)")
    ap.add_argument("--files", help="search only these files (relative to root, one per line)")
    ap.add_argument("--allow-empty", action="store_true",
                    help="no marker in scope prints 0/0 and exits 0 (else: exit 1)")
    ap.add_argument("--spans", help="Java: the oracle's @SuppressFBWarnings spans file (C51)")
    ap.add_argument("--keys", help="Java: the security keys a span must name (one per line)")
    ap.add_argument("--phpcs", metavar="KEYS", help="PHP: the phpcs codes and the built-ins they fire on (C58)")
    ap.add_argument("--csharp", metavar="KEYS", help="C#: the CA and SCS ids and the surface names they fire on (C23)")
    a = ap.parse_args()
    if a.csharp:
        if a.files is None:
            ap.error("--csharp needs --files")
        if (a.spans or a.keys or a.phpcs
                or any(v is not None for v in (a.marker, a.ext, a.comment, a.same_line, a.label))):
            ap.error("--csharp excludes --phpcs, --spans, --keys, --marker, --ext, --comment, --next-line, "
                     "--same-line and --label")
    if a.phpcs:
        if a.files is None:
            ap.error("--phpcs needs --files")
        if (a.spans or a.keys or a.csharp
                or any(v is not None for v in (a.marker, a.ext, a.comment, a.same_line, a.label))):
            ap.error("--phpcs excludes --csharp, --spans, --keys, --marker, --ext, --comment, --next-line, "
                     "--same-line and --label")
    if a.spans or a.keys:
        if not (a.spans and a.keys):
            ap.error("--spans and --keys go together")
        if any(v is not None for v in (a.marker, a.ext, a.comment, a.same_line, a.files)):
            ap.error("--spans excludes --marker, --ext, --comment, --next-line, --same-line and --files")
    a.marker = MARKER if a.marker is None else a.marker
    # C69: None until here, so the --spans guard above sees an absent --ext
    a.ext = [".go"] if a.ext is None else a.ext
    a.comment = "//" if a.comment is None else a.comment
    a.same_line = bool(a.same_line)
    root = a.root.rstrip("/")

    starts = collections.defaultdict(list)
    for line in open(a.records):
        r = json.loads(line)
        starts[(r["where"]["file"], r["where"]["line"])].append(r["labels"].get("api"))
    if a.spans:
        span_floor(a, starts)
        return
    if a.phpcs:
        phpcs_floor(a, starts)
        return
    if a.csharp:
        csharp_floor(a, starts)
        return
    a.label = a.label or "gosec-reviewed"

    if a.files is None:
        out = subprocess.run(["grep", "-rn", *(f"--include=*{e}" for e in a.ext), a.marker, root],
                             capture_output=True, text=True).stdout
        found = [l.split(":", 2) for l in out.splitlines()]
    else:
        listed = [f"{root}/{f}" for f in open(a.files).read().splitlines() if f.endswith(tuple(a.ext))]
        found = []
        for i in range(0, len(listed), 500):          # bounded argv, never E2BIG
            # --null ends the name with NUL: a listed name may contain ':'
            g = subprocess.run(["grep", "-nH", "--null", "--", a.marker, *listed[i:i + 500]],
                               capture_output=True, text=True)
            if g.returncode > 1:                       # 1 is "no match"; 2 an unreadable file
                raise SystemExit(f"error: grep failed on --files: {g.stderr.strip()}")
            for l in g.stdout.splitlines():
                path, rest = l.split("\0", 1)
                found.append([path, *rest.split(":", 1)])
    rows = []
    for path, ln, code in found:
        f, ln = path[len(root):].lstrip("/"), int(ln)
        if not a.same_line and code.strip().startswith(a.comment):
            ln += 1
            code = open(path).read().splitlines()[ln - 1]
        rows.append((f, ln, code.strip()))
    if not rows and a.allow_empty:
        print(f"{a.label} lines covered: 0/0 (no markers in scope)")
        return
    if not rows:
        what = "//nolint:gosec" if a.marker == MARKER else a.marker
        raise SystemExit(f"error: no {what} lines under {root} — nothing measured")
    hit = [r for r in rows if starts.get(r[:2])]
    print(f"{a.label} lines covered: {len(hit)}/{len(rows)} ({100 * len(hit) / len(rows):.0f}%)")
    if a.misses:
        for f, ln, code in rows:
            if not starts.get((f, ln)):
                print(f"  miss {f}:{ln}  {code[:100]}")


if __name__ == "__main__":
    main()
