#!/usr/bin/env python3
"""
Turn an Opengrep JSON scan into points-of-interest records.

    ./bin/opengrep scan --config rules/go \
        --taint-interfile --taint-interfile-depth=-1 \
        --dataflow-traces --output-enclosing-context \
        --json --quiet --output scan.json targets/caddy
    python3 feed.py scan.json --root targets/caddy > poi.jsonl
    python3 feed.py scan.json --root corpus/pm2 --anchors anchors.tsv > poi.jsonl

A JavaScript/TypeScript point is anchored by `jsmap.js anchors` output
(--anchors, required when the scan holds one): the innermost function-like span
holding it, else <module> at 1:1, with a `function_column` only these records
carry (js-map C35, C47, C56).

One record per finding: where it is, what fired, what the rule says, the code,
and whatever structural evidence Opengrep could produce. It asserts nothing
about exploitability and reaches no verdict — it marks a place worth looking.
"""
import argparse, bisect, collections, hashlib, json, os, pathlib, re, sys, unicodedata

CWE_RE = re.compile(r"CWE-(\d+)")


def listify(v):
    if v is None:
        return None
    return v if isinstance(v, list) else [v]


def flatten_trace(node, acc, depth=0):
    """dataflow_trace nests CliCall frames arbitrarily deep; flatten to ordered hops."""
    if depth > 64 or node is None:
        return
    if isinstance(node, list):
        if node and node[0] == "CliLoc" and len(node) > 1:
            loc, text = node[1][0], node[1][1]
            acc.append({"file": loc.get("path"), "line": loc.get("start", {}).get("line"),
                        "expr": (text or "").strip()[:160]})
            return
        if node and node[0] == "CliCall" and len(node) > 1:
            inner = node[1]
            if inner and isinstance(inner[0], list) and len(inner[0]) > 1:
                loc, name = inner[0][0], inner[0][1]
                acc.append({"file": loc.get("path"), "line": loc.get("start", {}).get("line"),
                            "expr": f"call {name}"})
            for part in inner[1:]:
                flatten_trace(part, acc, depth + 1)
            return
        for part in node:
            flatten_trace(part, acc, depth + 1)


_SRC = {}
_TOP = re.compile(r"^(func|var|const|type)\b")
_VAR = re.compile(r"^(?:var\s+)?\t?(\w+)(?:\s*,\s*\w+)*(?:\s+[^=]+)?\s*=")


def go_package_decl(path, line):
    """The package-level declaration enclosing `line` in a gofmt'd Go file, as
    (name, start_line), or None. Opengrep gives no enclosing context inside a
    package-level closure — `var h = withUser(func(w, r) {...})` — which is
    exactly how many Go handlers are written; without this they drop out of
    every composition query (measured: filebrowser's command handler)."""
    if path not in _SRC:
        try:
            _SRC[path] = pathlib.Path(path).read_text(errors="replace").splitlines()
        except OSError:
            _SRC[path] = []
    src = _SRC[path]
    for i in range(min(line, len(src)) - 1, -1, -1):
        text = src[i]
        if text.startswith(("var (", "const (")):
            return None                          # inside a block: handled below
        if _TOP.match(text):
            if text.startswith("var "):
                m = _VAR.match(text)
                return (m.group(1), i + 1) if m else None
            return None                          # func/type/const: not a closure var
        if text.startswith("\t") and i and _VAR.match(text) and _in_var_block(src, i):
            return _VAR.match(text).group(1), i + 1
    return None


def _in_var_block(src, i):
    for j in range(i - 1, -1, -1):
        if src[j].startswith("var ("):
            return True
        if src[j] and not src[j][0].isspace() and not src[j].startswith(("//", ")")):
            return False
        if src[j].startswith(")"):
            return False
    return False


JS_EXT = (".js", ".mjs", ".cjs", ".jsx", ".ts", ".mts", ".cts", ".tsx")   # tools/corpus.py's javascript
_JS_TEST_NAME = re.compile(r"\.(?:test|spec)\.[^/]*$")
# tools/corpus.py's php; its own tuple, never JS_EXT's: a PHP point needs no --anchors,
# takes its own test rule and anchors, and has no function_column (php-map C59, impact-2 H5)
PHP_EXT = (".php", ".phtml")
# tools/corpus.py's csharp: a view's points carry its own path once mapped from its shadow (C29, C42)
CS_EXT = (".cs", ".cshtml", ".razor")
CS_TEST_DIRS = (".Tests", ".Test", ".IntegrationTests")          # csharp-map C32


def is_test(path):
    """Test code: Go by file suffix and testdata/; Python by pytest's file names
    and a tests/ or testing/ directory; Java by a src/test/ directory (Maven's
    and Gradle's layout); JavaScript/TypeScript by a __tests__/, test/ or tests/
    directory and *.test.* / *.spec.* names (jest's and mocha's layouts); PHP by a
    tests/ or test/ directory and a *Test.php name (PHPUnit's layout, php-map C27); C# (views
    included) by a directory whose name ends in .Tests, .Test or .IntegrationTests, a test
    project's (csharp-map C32), never by Go's testdata/."""
    if path.endswith(CS_EXT):
        return any(d.endswith(CS_TEST_DIRS) for d in path.split("/")[:-1])
    if path.endswith(PHP_EXT):
        return path.endswith("Test.php") or any(d in f"/{path}" for d in ("/test/", "/tests/"))
    if path.endswith(JS_EXT):
        return (bool(_JS_TEST_NAME.search(path.rsplit("/", 1)[-1]))
                or any(d in f"/{path}" for d in ("/__tests__/", "/test/", "/tests/")))
    if path.endswith(".py"):
        base = path.rsplit("/", 1)[-1]
        return (base.startswith("test_") or base.endswith("_test.py") or base == "conftest.py"
                or any(d in f"/{path}" for d in ("/tests/", "/testing/")))
    if path.endswith(".java"):
        return "/src/test/" in f"/{path}"
    return path.endswith("_test.go") or "/testdata/" in f"/{path}"


# A JLS 3.3 unicode escape: a backslash preceded by an even number of
# backslashes, then `u`. Counted anywhere in the file, with no literal tracking:
# `"\u0022 + exec(c) + \u0022"` closes and reopens the literal (java-map C47).
_JLS_ESCAPE = re.compile(r"(?<!\\)(?:\\\\)*\\u")
_BIDI = re.compile("[\u202a-\u202e\u2066-\u2069]")


def java_escapes(path):
    """does the .java file at `path` hold a JLS unicode escape? None when it
    cannot be read: an unreadable file is never reported clean"""
    try:
        text = pathlib.Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    return bool(_JLS_ESCAPE.search(text))


def hidden(c):
    return unicodedata.category(c) in ("Cf", "Cc") and c not in "\t\r"   # CR: a CRLF file is clean


_JAVA_SRC = {}


def declaration_hides(path, fname, fline, line):
    """does any line from `fline` (where the engine starts the method, annotations
    included) through `line` (the hit) hold a format or control character? The
    engine cuts a name at one (`audit\u202eLog` is `audit`), so the name alone
    cannot show it (TJ15(b)). No attempt is made to find the declaration line:
    every line in the range counts, body lines included. That over-counts, which
    C47 accepts: the counter means "look here". `fname` is unused."""
    if path not in _JAVA_SRC:
        # lines numbered as the engine numbers them: by LF only. A lone CR ends no
        # engine line (a CR-only file is one line), and str.splitlines() would also
        # break at \x0b \x0c \x1c-\x1e \x85 \u2028 \u2029, hiding those characters
        # and shifting every later line number
        try:
            with open(path, encoding="utf-8", errors="replace", newline="") as f:
                _JAVA_SRC[path] = f.read().split("\n")
        except OSError:
            _JAVA_SRC[path] = []
    src = _JAVA_SRC[path]
    return any(hidden(c) for i in range(max(fline, 1) - 1, min(line, len(src))) for c in src[i])


def visible(name):
    """`name` with every Cf, C0 and C1 character written as \\uXXXX (C47)"""
    return "".join(f"\\u{ord(c):04x}" if unicodedata.category(c) in ("Cf", "Cc") else c for c in name)


_POSITION = re.compile(r"[1-9][0-9]*")
NAME_CAP = 200
CUT_MARK = "\\u2026"                 # jsmap.js's marker: escaping never produces U+2026
_NAME_UNIT = re.compile(r"\\u[0-9a-fA-F]{4}|\\.|.", re.S)
_HIGH = re.compile(r"\\u[dD][89abAB]")
_LOW = re.compile(r"\\u[dD][c-fC-F]")


def load_anchors(path):
    """jsmap.js anchors output -> ({file: [(start line, start col, end line, end col,
    kind, name)]}, {files whose parse failed}). A line that is neither a 7-field span
    with positive integer positions and a name nor `#count\tanchor-failure\t<file>\t<n>`
    exits 2 (js-map C71). Lines end at LF only, as the lister writes them."""
    spans, failed = collections.defaultdict(list), set()
    with open(path, encoding="utf-8", errors="replace", newline="") as f:
        lines = f.read().split("\n")
    if lines[-1] == "":
        lines.pop()
    for n, line in enumerate(lines, 1):
        f = line.split("\t")
        if len(f) == 4 and f[:2] == ["#count", "anchor-failure"] and f[2] and _POSITION.fullmatch(f[3]):
            failed.add(f[2])
        elif len(f) == 7 and f[0] and f[5] and f[6] and all(_POSITION.fullmatch(x) for x in f[1:5]):
            spans[f[0]].append((int(f[1]), int(f[2]), int(f[3]), int(f[4]), f[5], f[6]))
        else:
            print(f"feed: --anchors line {n}: neither a span (7 fields, positive integer positions, "
                  "a kind and a name) nor an anchor-failure count", file=sys.stderr)
            sys.exit(2)
    return spans, failed


def js_name(name):
    """an anchor name as a JS record carries it (js-map C28, C56): every raw Cc, Cf,
    Cs, Zl or Zp character as \\uXXXX (UTF-16 units, as JSON writes them), then cut
    at NAME_CAP characters (an escape counts as one, as jsmap.js counts them) with
    CUT_MARK, never between the escapes of a surrogate pair. The lister has already
    escaped and cut, so its names pass unchanged; this holds for any --anchors file"""
    shown = "".join("".join(f"\\u{u:04x}" for u in _utf16(c))
                    if unicodedata.category(c) in ("Cc", "Cf", "Cs", "Zl", "Zp") else c for c in name)
    units = _NAME_UNIT.findall(shown)
    cut = units[-1:] == [CUT_MARK]
    if cut:
        units.pop()
    if len(units) > NAME_CAP:
        # never between the two escapes of a surrogate pair: jsmap.js cuts the same way
        keep = NAME_CAP - 1 if _HIGH.match(units[NAME_CAP - 1]) and _LOW.match(units[NAME_CAP]) else NAME_CAP
        units, cut = units[:keep], True
    return "".join(units) + (CUT_MARK if cut else "")


def php_name(name):
    """a name from the engine as a PHP record carries it (php-map C38, C59): js_name's
    escaping and cap, then a leading `<` written as \\u003c, so a name can never read as
    feed's own <file> or K.<type> anchor (PHP cannot spell `<` in a name, the engine might)"""
    shown = js_name(name)
    return "\\u003c" + shown[1:] if shown.startswith("<") else shown


def _utf16(c):
    n = ord(c)
    if n < 0x10000:
        return [n]
    n -= 0x10000
    return [0xD800 + (n >> 10), 0xDC00 + (n & 0x3FF)]


# ── C#: C80's lexer pass, for the name token's line of a body point's function ──────────
# A token is (line, col, text, depth): an identifier or keyword (`@` and `\uXXXX` escapes kept
# as written, any non-ASCII character a part of one) or one punctuation character (`=>` one
# token), its depth the number of (), [] and {} open around it (an unmatched closer is ignored).
# Comments, strings of every form, char literals, numbers, preprocessor lines and the lines of
# a `#if false` block give no token. Lines are numbered as the engine numbers them: by LF only.
CS_NAME_LINES = 64                                     # C70 (2), C80: the search's reach
CS_ACCESSORS = ("get_", "set_", "init_", "add_", "remove_")
CS_FOLLOW = ("(", "<", "{", "=>")
_CS_IDENT = re.compile(r"@?(?:[A-Za-z_0-9]|\\u[0-9A-Fa-f]{4}|\\U[0-9A-Fa-f]{8}|[^\x00-\x7f])+")
_CS_NUMBER = re.compile(r"[0-9](?:[A-Za-z0-9_]|\.[0-9])*")
_CS_CHAR = re.compile(r"'(?:\\[^\n]|[^'\\\n])[^'\n]{0,9}'")
_CS_DIRECTIVE = re.compile(r"[ \t]*#[ \t]*([a-z]*)(.*)")
_CS_STRING_PREFIX = re.compile(r"[$@]{1,12}\"")
_CS_TYPE_WORDS = ("class", "struct", "interface", "record", "enum")


def _cs_string(text, i):
    """the index just past the string literal starting at text[i] (a `"`, after any `$` and `@`
    prefix the caller skipped), or None when text[i] starts none. `prefix` is read back from the
    text: `$`s give interpolation holes, `@` a verbatim body."""
    j = i
    while j > 0 and text[j - 1] in "$@":
        j -= 1
    prefix = text[j:i]
    n = len(text)
    quotes = 0
    while i + quotes < n and text[i + quotes] == '"':
        quotes += 1
    dollars, verbatim = prefix.count("$"), "@" in prefix
    if quotes >= 3 and not verbatim:
        # a raw string ends at the same run of quotes; after an `@`, `"""` opens a verbatim
        # string whose body starts with an escaped quote (`@"""C:\Users…"`, review round 1)
        end = text.find('"' * quotes, i + quotes)
        return n if end < 0 else end + quotes
    k = i + 1
    while k < n:
        c = text[k]
        if c == '"':
            if verbatim and text.startswith('""', k):
                k += 2
                continue
            return k + 1
        if c == "\\" and not verbatim:
            k += 2
            continue
        if c == "\n" and not verbatim:
            return k                                   # an unterminated regular string ends its line
        if dollars and c == "{":
            if text.startswith("{{", k):
                k += 2
                continue
            k = _cs_hole(text, k + 1)
            continue
        k += 1
    return n


def _cs_hole(text, k):
    """the index just past an interpolation hole's closing `}`, nested strings and braces skipped"""
    depth, n = 0, len(text)
    while k < n:
        c = text[k]
        if c == '"':
            k = _cs_string(text, k)
            continue
        if c == "'" and (m := _CS_CHAR.match(text, k)):
            k = m.end()
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            if depth == 0:
                return k + 1
            depth -= 1
        k += 1
    return n


def cs_tokens(text, directives=None):
    """C80's lexer over one file's text -> [(line, col, text, depth)]; each live preprocessor line
    (none inside a comment, a string or a `#if false` block) is appended to `directives`, a list,
    as (line, its text from the `#`)"""
    out, depth, line, bol, i, n = [], 0, 1, 0, 0, len(text)
    skipping = 0                                       # #if nesting inside a `#if false` block

    def eol(k):
        e = text.find("\n", k)
        return n if e < 0 else e

    while i < n:
        c = text[i]
        if c == "\n":
            line, bol, i = line + 1, i + 1, i + 1
            continue
        if skipping:                                   # a `#if false` block: whole lines, directives read
            end = eol(i)
            m = _CS_DIRECTIVE.match(text[i:end])
            if m and m.group(1) == "if":
                skipping += 1
            elif m and (m.group(1) == "endif" or m.group(1) in ("else", "elif") and skipping == 1):
                skipping -= 1
            i = end
            continue
        if c == "#" and not text[bol:i].strip():       # a preprocessor line
            end = eol(i)
            m = _CS_DIRECTIVE.match(text[i:end])
            if m and m.group(1) == "if" and m.group(2).split("//", 1)[0].strip() == "false":
                skipping = 1
            if directives is not None:
                directives.append((line, text[i:end]))
            i = end
            continue
        if c in " \t\r\f\v":
            i += 1
            continue
        if text.startswith("//", i):
            i = eol(i)
            continue
        if text.startswith("/*", i):
            end = text.find("*/", i + 2)
            end = n if end < 0 else end + 2
        elif c == '"' or c in "$@" and (m := _CS_STRING_PREFIX.match(text, i)):
            end = _cs_string(text, i if c == '"' else m.end() - 1)
        elif c == "'" and (m := _CS_CHAR.match(text, i)):
            end = m.end()
        elif c.isdigit():
            end = _CS_NUMBER.match(text, i).end()
        else:
            end = None
        if end is not None:                            # no token; a multi-line one moves the line
            if "\n" in text[i:end]:
                line += text.count("\n", i, end)
                bol = text.rfind("\n", i, end) + 1
            i = end
            continue
        m = _CS_IDENT.match(text, i)
        if m:
            out.append((line, i - bol + 1, m.group(0), depth))
            i = m.end()
        elif text.startswith("=>", i):
            out.append((line, i - bol + 1, "=>", depth))
            i += 2
        else:
            if c in ")]}":
                depth = max(depth - 1, 0)
            out.append((line, i - bol + 1, c, depth))
            if c in "([{":
                depth += 1
            i += 1
    return out


def _cs_spelled(token, name):
    """does a token spell `name` as the engine names it: the same text, or, for a name with a
    `\\u` escape, the text before it (the engine stops a name at the escape, as measured)"""
    return token == name or ("\\" in token and token.split("\\", 1)[0] == name)


class CsSource:
    """one C# file's text and tokens, read once (C80's per-file source cache)"""
    _cache: dict = {}

    def __init__(self, path):
        try:
            with open(path, encoding="utf-8", errors="replace", newline="") as f:
                self.text = f.read()
        except OSError:
            self.text = None
        self._tokens = None

    @classmethod
    def of(cls, path):
        if path not in cls._cache:
            cls._cache[path] = cls(path)
        return cls._cache[path]

    @property
    def tokens(self):
        if self._tokens is None:
            self._tokens = cs_tokens(self.text) if self.text is not None else []
        return self._tokens

    def _start(self, line, col):
        """the index of the first token at or after (line, col), backed over an opening `[`
        (the engine starts an attributed declaration at its first attribute's name)"""
        toks = self.tokens
        k = bisect.bisect_left(toks, (line, col))
        if k > 0 and toks[k - 1][2] == "[" and toks[k - 1][0] == line:
            k -= 1
        return k

    def _follows(self, k):
        """is token k followed by `(`, `<`, `{`, `=>` or the end of its line (C70 (2))"""
        toks = self.tokens
        return k + 1 >= len(toks) or toks[k + 1][0] > toks[k][0] or toks[k + 1][2] in CS_FOLLOW

    def name_line(self, name, line, col):
        """(the function's name, (line, col) of its name token) for a function the engine starts
        at (line, col), else (name, None): the first token spelling one of the names at the
        start's depth and followed by `(`, `<`, `{`, `=>` or the end of its line, within
        CS_NAME_LINES lines (C80). An accessor (the engine's `get_P`) is named `P`, at the
        property's or event's name token, found back from the accessor at one depth less; an
        indexer's is `this` before `[`; an operator's (the engine's `+` or `op_Implicit`) the
        `operator` keyword; a finalizer's (`Finalize`) the class name after `~`."""
        toks = self.tokens
        k = self._start(line, col)
        if k >= len(toks):
            return name, None
        base = toks[k][3]
        prefix = next((p for p in CS_ACCESSORS if name.startswith(p) and len(name) > len(p)), None)
        short = name[len(prefix):] if prefix else name
        # an accessor's context starts at its keyword (after its attributes and modifiers)
        j = k
        while j < len(toks) and (toks[j][2] in ("private", "protected", "internal", "public", "readonly")
                                 or toks[j][2] == "[" and toks[j][3] == base):
            if toks[j][2] == "[":
                while j + 1 < len(toks) and toks[j + 1][3] > base:
                    j += 1
            j += 1
        if prefix and j < len(toks) and toks[j][2] == prefix[:-1]:
            for b in range(j - 1, -1, -1):
                if toks[b][0] < toks[j][0] - CS_NAME_LINES:
                    break
                if toks[b][3] == base - 1 and (
                        (short == "Item" and toks[b][2] == "this" and b + 1 < len(toks) and toks[b + 1][2] == "[")
                        or _cs_spelled(toks[b][2], short) and self._follows(b)):
                    return short, toks[b][:2]
            return short, None
        operator = not re.fullmatch(r"@?[A-Za-z_][A-Za-z0-9_]*", name) or name.startswith("op_")
        for i in range(k, len(toks)):
            t = toks[i]
            if t[0] >= toks[k][0] + CS_NAME_LINES:
                break
            if t[3] != base:
                continue
            if _cs_spelled(t[2], name) and self._follows(i):
                return name, t[:2]
            if prefix and _cs_spelled(t[2], short) and self._follows(i):
                return short, t[:2]
            if short == "Item" and prefix and t[2] == "this" and i + 1 < len(toks) and toks[i + 1][2] == "[":
                return short, t[:2]
            if operator and t[2] == "operator":
                return name, t[:2]
            if name == "Finalize" and t[2] == "~" and i + 1 < len(toks) and self._follows(i + 1):
                return name, toks[i + 1][:2]
        return (short if prefix else name), None

    def class_line(self, name, line, col):
        """(line, col) of a class, struct, interface or record's name token, for a class context
        the engine starts at (line, col) (its first attribute's, C80), or None"""
        toks = self.tokens
        k = self._start(line, col)
        for i in range(k, len(toks)):
            t = toks[i]
            if k < len(toks) and t[0] >= toks[k][0] + CS_NAME_LINES:
                break
            if i > 0 and toks[i - 1][2] in _CS_TYPE_WORDS and _cs_spelled(t[2], name):
                return t[:2]
        return None


# csharp-map C49 (b): a bound property's read, inside a function of its class, is join-only
CS_BOUND_PROPERTY = ("Microsoft.AspNetCore.Mvc.BindPropertyAttribute",
                     "Microsoft.AspNetCore.Components.SupplyParameterFromQueryAttribute",
                     "Microsoft.AspNetCore.Components.SupplyParameterFromFormAttribute")


def cs_join_only(meta, contexts):
    """is a C# point a bound property's read (C49 (b)): a source point of a bound-property
    entry whose innermost context is a function; the declaration's context is the class or empty"""
    return ((meta.get("role") or meta.get("poi")) == "source" and meta.get("api") in CS_BOUND_PROPERTY
            and bool(contexts) and contexts[0].get("kind") == "function")


class Shadows:
    """C42's manifest (`shadows/manifest.tsv`): per shadow `view <n>.cs <view path> <line count>`,
    then `span <n>.cs <line> <col> <end line> <end col> <kind>`, columns 1-based, the end
    exclusive. Its sha256 must be `sha256`, the TSV's #shadows line (C81); a malformed line or
    a mismatch exits 2. A shadow keeps its view's text at its own lines (C29), so a view line is
    its shadow's line; a position maps only inside a recorded span and the view's line count."""

    def __init__(self, manifest, sha256, who):
        def bad(why):
            print(f"{who}: --shadows {manifest}: {why}", file=sys.stderr)
            sys.exit(2)
        try:
            data = pathlib.Path(manifest).read_bytes()
        except OSError as e:
            bad(f"unreadable ({type(e).__name__})")
        have = hashlib.sha256(data).hexdigest()
        if have != sha256:
            bad(f"sha256 {have} is not --shadows-sha256 {sha256}: the manifest is not the oracle run's (C81)")
        self.dir = os.path.abspath(os.path.dirname(manifest))
        self.views, spans = {}, collections.defaultdict(list)
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            bad("not UTF-8")
        lines = text.split("\n")
        if lines[-1] == "":
            lines.pop()
        for n, line in enumerate(lines, 1):
            row = line.split("\t")
            if (len(row) == 4 and row[0] == "view" and re.fullmatch(r"[0-9]+\.cs", row[1]) and _view_path(row[2])
                    and _POSITION.fullmatch(row[3]) and row[1] not in self.views):
                self.views[row[1]] = (row[2], int(row[3]))
            elif (len(row) == 7 and row[0] == "span" and row[1] in self.views and row[6]
                  and all(_POSITION.fullmatch(x) for x in row[2:6])):
                spans[row[1]].append((*(int(x) for x in row[2:6]), row[6]))
            else:
                bad(f"line {n}: neither a view nor a span line of a listed shadow")
        self.spans = dict(spans)

    def _key(self, path):
        """a scanned path, normalised (C88), -> its shadow's name, or None"""
        p = os.path.abspath(path)
        return os.path.basename(p) if os.path.dirname(p) == self.dir and os.path.basename(p) in self.views else None

    def inside(self, path):
        """is a normalised path in the shadows' directory (C88)"""
        p = os.path.abspath(path)
        return p == self.dir or p.startswith(self.dir + os.sep)

    def view_of(self, path):
        """the view path a shadow stands for, or None"""
        k = self._key(path)
        return self.views[k][0] if k else None

    def covers(self, path, line, col, end=None):
        """is (line, col) of a shadow inside one of its recorded spans and its view's lines; and
        `end`, a point's exclusive end (line, col or None) when given, in that same span or in
        any `code` span of the shadow. The writer (Razor.cs) records one span per
        painted run on each line, so a point over two lines ends in another span; an end in
        header or directive text, past every span or past the view's lines is refused"""
        k = self._key(path)
        if k is None or not isinstance(line, int) or not 1 <= line <= self.views[k][1]:
            return False
        spans = self.spans.get(k, ())
        starts = [s for s in spans if (s[0], s[1]) <= (line, col) < (s[2], s[3])]
        if not starts or end is None:
            return bool(starts)
        el, ec = end
        if not isinstance(el, int) or not (ec is None or isinstance(ec, int)) or not line <= el <= self.views[k][1]:
            return False

        def holds(s):                                  # the end exclusive: its last character in s
            return s[0] <= el <= s[2] if ec is None else (s[0], s[1]) < (el, ec) <= (s[2], s[3])
        return any(holds(s) for s in starts) or any(s[4] == "code" and holds(s) for s in spans)


def _view_path(view):
    """is a manifest's view path a normalised relative .cshtml or .razor path, with no character
    C44's writer refuses (Cc, Cf, Zl, Zp, Zs other than U+0020, Co, Cn, Cs: str.isprintable()'s set,
    which Tsv.Clean mirrors) (review round 1, item 6)"""
    return (bool(view) and view.isprintable() and os.path.normpath(view) == view and not view.startswith("/")
            and ".." not in view.split("/") and view.endswith((".cshtml", ".razor")))


def cs_place(path, root, shadows):
    """(the shadow's path or None, the record's file) of a C# path as the engine reports it
    (C88): normalised (`..` included, as tools/scan.sh lists a shadow); a shadow is its view,
    any other path is relative to the corpus root. A path in the shadows' directory with no
    manifest entry, or outside both the root and that directory, exits 2"""
    if shadows and (view := shadows.view_of(path)):
        return os.path.abspath(path), view
    if shadows and shadows.inside(path):
        print(f"feed: {path!r} is in the shadows' directory but not in the manifest (C42)", file=sys.stderr)
        sys.exit(2)
    p, r = os.path.abspath(path), os.path.abspath(root)
    if not p.startswith(r + os.sep):
        print(f"feed: {path!r} normalises outside the corpus root {root!r}"
              + (" and the shadows' directory (C88)" if shadows else " (C88)"), file=sys.stderr)
        sys.exit(2)
    return None, os.path.relpath(p, r)


def cs_chain(contexts, binds):
    """the class chain of a C# point, outer to inner: the engine's class contexts, or `$C`
    alone when it gives none (C70; C93 (iii)). A class attribute of a nested class lies
    outside it: the engine's innermost class is the enclosing one (measured, slice 5), so a
    bound `$C` declared inside that class, under another name, is appended"""
    classes = [c for c in contexts if c.get("kind") == "class"]
    types = [c.get("name") or "" for c in reversed(classes)]
    if "$C" not in binds:
        return types
    c = binds["$C"]
    name, line = c.get("abstract_content") or "", (c.get("start") or {}).get("line") or 0
    if not classes or (name != types[-1] and line >= ((classes[0].get("start") or {}).get("line") or 0)):
        types.append(name)
    return types


def cs_anchor(contexts, binds, src, stats):
    """(function, function_line, scope, name position or None) of a C# point (csharp-map C48,
    C70, C80, C93): `contexts` the engine's enclosing contexts, innermost first; `binds` its
    metavariables; `src` the file's CsSource (a shadow's own text for a view's point). The
    position is where the anchor's name token is, for a shadow's manifest check (C80); None for
    <top-level>, which is no token.
      - inside a function: the outermost function below the innermost class (C93 (i)), named
        as the engine names it (an accessor's prefix dropped, C93 (iv)), at its name token's
        line, which C80's lexer pass finds (CsSource.name_line);
      - else, with `$M` bound: `$M`'s name and line (C48);
      - else with `$C` bound: <chain>.<type> at `$C`'s line (C93 (ii));
      - else in a class: <chain>.<type> at the class name's line (C80);
      - else: <top-level> at line 1 (C32)."""
    chain = [php_name(t) for t in cs_chain(contexts, binds)]
    fns = []
    for c in contexts:
        if c.get("kind") == "class":
            break
        if c.get("kind") == "function":
            fns.append(c)
    if fns:
        fn = fns[-1]
        start = fn.get("start") or {}
        name, pos = src.name_line(fn.get("name") or "", start.get("line") or 1, start.get("col") or 1)
        if pos is None:
            stats["csharp_name_line_fallback"] += 1
            pos = (start.get("line") or 1, start.get("col") or 1)
        return ".".join([*chain, php_name(name)]), pos[0], "function", pos
    if "$M" in binds:
        m = binds["$M"]
        pos = ((m.get("start") or {}).get("line"), (m.get("start") or {}).get("col") or 1)
        return ".".join([*chain, php_name(m.get("abstract_content") or "")]), pos[0], "function", pos
    if "$C" in binds:
        c = binds["$C"]
        pos = ((c.get("start") or {}).get("line"), (c.get("start") or {}).get("col") or 1)
        return ".".join([*chain, "<type>"]), pos[0], "class", pos
    if chain:
        cls = next(c for c in contexts if c.get("kind") == "class")
        start = cls.get("start") or {}
        pos = src.class_line(cls.get("name") or "", start.get("line") or 1, start.get("col") or 1)
        if pos is None:
            stats["csharp_name_line_fallback"] += 1
            pos = (start.get("line") or 1, start.get("col") or 1)
        return ".".join([*chain, "<type>"]), pos[0], "class", pos
    return "<top-level>", 1, "top-level", None


def js_anchor(spans, line, col):
    """(function, function_line, function_column, scope) of the innermost span holding
    (line, col), the end exclusive (js-map C35, C47), else <module> at 1:1 (C56)"""
    holding = [s for s in spans if (s[0], s[1]) <= (line, col) < (s[2], s[3])]
    if not holding:
        return "<module>", 1, 1, "module"
    s = max(holding, key=lambda s: ((s[0], s[1]), (-s[2], -s[3])))
    return js_name(s[5]), s[0], s[1], s[4]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("scan_json")
    ap.add_argument("--root", required=True)
    ap.add_argument("--kind", choices=["audit", "vuln", "all"], default="all",
                    help="audit = places to review (high recall); vuln = asserted defects")
    ap.add_argument("--min-severity", choices=["INFO", "WARNING", "ERROR"])
    ap.add_argument("--anchors", help="jsmap.js anchors output: decides every .js/.ts point's anchor (js-map C47)")
    ap.add_argument("--shadows", help="C#: the oracle's shadows/manifest.tsv, mapping each shadow to its view (C42)")
    ap.add_argument("--shadows-sha256", help="C#: the manifest's sha256, the TSV's #shadows line (C81)")
    a = ap.parse_args()
    anchors = load_anchors(a.anchors) if a.anchors else None
    if bool(a.shadows) != bool(a.shadows_sha256):
        ap.error("--shadows and --shadows-sha256 go together")
    shadows = Shadows(a.shadows, a.shadows_sha256, "feed") if a.shadows else None

    SEV = {"INFO": 0, "WARNING": 1, "ERROR": 2}
    data = json.loads(pathlib.Path(a.scan_json).read_text())
    stats = collections.Counter()
    if anchors and anchors[1]:
        stats["js_anchor_failure"] = len(anchors[1])

    # Every .java file the engine read, point or not: escapes can hide a file's
    # only sink from the engine (TJ15(a)). Paths are as the engine printed them,
    # so feed runs from the directory the scan ran in.
    for path in sorted({p for p in (data.get("paths") or {}).get("scanned") or [] if p.endswith(".java")}):
        found = java_escapes(path)
        if found is None:
            stats["unreadable_java"] += 1
        elif found:
            stats["unicode_escape_files"] += 1

    # The engine's per-file errors on PHP files (php-map C37, C59): a PartialParsing file can
    # give 0 points with only a warning. Counted for PHP paths only, and written only when
    # non-zero, so no other language's stats gain a key (impact-2 H2)
    php_errors = [e for e in data.get("errors") or [] if isinstance(e, dict)
                  and isinstance(e.get("path"), str) and e["path"].endswith(PHP_EXT)]
    partial = sum(1 for e in php_errors if e.get("type") == "PartialParsing"
                  or isinstance(e.get("type"), list) and e["type"][:1] == ["PartialParsing"])
    # ... and on C# files and shadows (csharp-map C45, C113): a shadow's apart, as
    # shadow_engine_errors; each key written only when non-zero
    cs_errors = [e for e in data.get("errors") or [] if isinstance(e, dict)
                 and isinstance(e.get("path"), str) and e["path"].endswith(".cs")]
    in_shadow = [e for e in cs_errors if shadows and shadows.view_of(e["path"])]
    cs_errors = [e for e in cs_errors if e not in in_shadow]
    partial += sum(1 for e in cs_errors if e.get("type") == "PartialParsing"
                   or isinstance(e.get("type"), list) and e["type"][:1] == ["PartialParsing"])
    if php_errors or cs_errors:
        stats["engine_errors"] = len(php_errors) + len(cs_errors)
    if partial:
        stats["partial_parse"] = partial
    if in_shadow:
        stats["shadow_engine_errors"] = len(in_shadow)

    records = []
    for r in data.get("results", []):
        stats["total"] += 1
        if any(c in r["path"] for c in "\t\r\n"):
            stats["refused_path"] += 1              # would break every TSV/line join downstream
            continue
        extra = r.get("extra", {})
        meta = extra.get("metadata", {})

        subs = [s.lower() for s in (listify(meta.get("subcategory")) or [])]
        kind = "vuln" if "vuln" in subs else ("audit" if "audit" in subs else "unlabelled")
        stats[kind] += 1
        if a.kind != "all" and kind != a.kind:
            continue
        sev = extra.get("severity", "INFO")
        if a.min_severity and SEV.get(sev, 0) < SEV[a.min_severity]:
            continue

        enc = (extra.get("enclosing_context") or [{}])[0]
        hops = []
        if extra.get("dataflow_trace"):
            stats["with_trace"] += 1
            t = extra["dataflow_trace"]
            flatten_trace(t.get("taint_source"), hops)
            for iv in t.get("intermediate_vars") or []:
                loc = iv.get("location", {})
                hops.append({"file": loc.get("path"), "line": loc.get("start", {}).get("line"),
                             "expr": iv.get("content")})
            flatten_trace(t.get("taint_sink"), hops)

        path = r["path"]
        cs = path.endswith(CS_EXT)
        if cs:
            # C42, C88: a C# path normalised, a shadow mapped to its view before the root-relative
            # step and the overlay-scope check (C78); a point outside the shadow's recorded spans
            # is dropped and counted
            shadow, path = cs_place(path, a.root, shadows)
            src = CsSource.of(shadow or r["path"])
            end = r.get("end") or {}
            if shadow and not shadows.covers(shadow, r["start"]["line"], r["start"].get("col") or 1,
                                             (end.get("line", r["start"]["line"]), end.get("col"))):
                stats["shadow_unmapped"] += 1
                continue
        elif path.startswith(a.root):
            path = path[len(a.root):].lstrip("/")
        if "overlay_file" in meta and path != meta["overlay_file"]:
            # an overlay rule describes one file, but its `paths:` include matches
            # by suffix (js-map C111 (7)(c), (8)(d)): a point in another file is
            # dropped and counted, never a record
            stats["overlay_out_of_scope"] += 1
            continue

        cwes = sorted({int(x) for s in (listify(meta.get("cwe")) or [])
                       for x in CWE_RE.findall(str(s))})

        # The join key for composition is (file, function, function_line): a bare
        # name collides (two ServeHTTP methods in one file). A match that IS a
        # declaration (an entrypoint signature) has no enclosing context; its own
        # $F binding names it (Go only: a JS `function` line is the lister's, js-map
        # C47). No context and no $F means package level.
        binds = extra.get("metavars") or {}
        fname, fline, scope = enc.get("name"), (enc.get("start") or {}).get("line"), enc.get("kind")
        js = r["path"].endswith(JS_EXT)
        if js:
            # The anchor lister decides every .js/.ts anchor; the engine's innermost
            # context, when it gives one, is a counted cross-check (js-map C35, C47)
            if anchors is None:
                print(f"feed: {r['path']!r} is JavaScript/TypeScript: give --anchors (jsmap.js anchors)",
                      file=sys.stderr)
                sys.exit(2)
            fname, fline, fcol, scope = js_anchor(anchors[0].get(path, ()), r["start"]["line"], r["start"].get("col", 1))
            start = enc.get("start") or {}
            if enc and (scope == "module" or (start.get("line"), start.get("col")) != (fline, fcol)):
                stats["js_anchor_mismatch"] += 1
        elif cs:
            contexts = extra.get("enclosing_context") or []
            fname, fline, scope, pos = cs_anchor(contexts, binds, src, stats)
            if shadow and pos is not None and not shadows.covers(shadow, *pos):
                stats["shadow_header_unmapped"] += 1     # C80: a header with no span
                continue
        elif not fname and r["path"].endswith(".go") and "$F" in binds and extra.get("lines", "").lstrip().startswith("func"):
            fname, fline, scope = binds["$F"].get("abstract_content"), r["start"]["line"], "function"
        elif not fname and r["path"].endswith(".go") and (decl := go_package_decl(r["path"], r["start"]["line"])):
            fname, fline, scope = decl[0], decl[1], "package-var"
        elif not fname and r["path"].endswith(".py"):
            fname, fline, scope = "<module>", 1, "module"   # module level: the file is the anchor
        elif not fname and r["path"].endswith(PHP_EXT):
            # top-level script code, a template or a top-level closure: the engine gives no
            # context, and the file is the anchor (php-map C27, C59)
            fname, fline, scope = "<file>", 1, "file"
        elif not fname:
            scope = "package"
        if r["path"].endswith(PHP_EXT) and scope == "class":
            # a class constant or property initialiser: the class is the innermost context, and
            # the type is the anchor, as Java's; gated on PHP_EXT, so a Python point whose
            # innermost context is a class keeps it (php-map C59, impact-2 H1: pip's LinkHash)
            types = [c.get("name") or "" for c in (extra.get("enclosing_context") or []) if c.get("kind") == "class"]
            fname, scope = ".".join([*(php_name(t) for t in reversed(types)), "<type>"]), "type"
        elif r["path"].endswith(PHP_EXT) and scope != "file":
            fname = php_name(fname)                     # the engine's name, escaped (C38, C59)
        if r["path"].endswith(".java"):
            # Outside a method (a field initialiser, static {}, an enum constant's
            # argument) the engine's innermost context is a class: the type is the
            # anchor, named by the engine's class chain, never parsed here (C44)
            types = [c.get("name") or "" for c in (extra.get("enclosing_context") or []) if c.get("kind") == "class"]
            if scope == "class" or not fname:
                fname, scope = ".".join([*reversed(types), "<type>"]), "type"
                fline = fline if types else 1
            shown = visible(fname)
            if shown != fname or (scope == "function" and isinstance(fline, int)
                                  and declaration_hides(r["path"], fname, fline, r["start"]["line"])):
                stats["invisible_names"] += 1
            fname = shown
            if _BIDI.search(extra.get("lines") or ""):
                stats["bidi_lines"] += 1

        where = {
            "file": path,
            "line": r["start"]["line"],
            "end_line": r.get("end", {}).get("line"),
            "function": fname,
            "function_line": fline,
        }
        if js:
            where["function_column"] = fcol             # JS only: Go/Python/Java records stay byte-identical
        where.update(scope=scope, test=is_test(path))
        records.append({
            "id": extra.get("fingerprint"),
            "kind": kind,
            "rule": r["check_id"].split(".")[-1],
            "says": (extra.get("message") or "").strip(),
            "where": where,
            "code": (extra.get("lines") or "").strip()[:400],
            "bindings": {k: v.get("abstract_content")
                         for k, v in (extra.get("metavars") or {}).items()} or None,
            "flow": hops or None,
            "labels": {
                # The composition keys. Generated rules carry role/facet/api in
                # metadata; seed rules used `poi:` for the role. Without these
                # every source ∩ sink query silently returns nothing.
                "role": meta.get("role") or meta.get("poi"),
                "facet": meta.get("facet"),
                "api": meta.get("api"),
                "severity": sev,
                "category": meta.get("category"),
                "technology": listify(meta.get("technology")),
                "cwe": cwes or None,
                "owasp": listify(meta.get("owasp")),
                "confidence": meta.get("confidence"),
                "likelihood": meta.get("likelihood"),
                "impact": meta.get("impact"),
                # "overlay": from a per-project rule (build/overlay.py), else "map"
                "origin": "overlay" if meta.get("overlay") else "map",
            },
            "fix": extra.get("fix"),
        })
        if cs and cs_join_only(meta, extra.get("enclosing_context") or []):
            records[-1]["labels"]["join_only"] = True   # C49 (b): a bound property's read

    # A per-project overlay rule re-finds many sites a map rule already found
    # (a typed parameter also has a uniform name). One site is one point: keep
    # the map's record and drop the overlay duplicate.
    have = {(r["where"]["file"], r["where"]["line"], r["where"]["end_line"],
             r["labels"]["api"], r["labels"]["role"])
            for r in records if r["labels"]["origin"] == "map"}
    for rec in records:
        k = (rec["where"]["file"], rec["where"]["line"], rec["where"]["end_line"],
             rec["labels"]["api"], rec["labels"]["role"])
        if rec["labels"]["origin"] == "overlay" and k in have:
            stats["overlay_duplicate"] += 1
            continue
        stats["emitted"] += 1
        print(json.dumps(rec, separators=(",", ":")))

    print(json.dumps(dict(stats), separators=(",", ":")), file=sys.stderr)


if __name__ == "__main__":
    main()
