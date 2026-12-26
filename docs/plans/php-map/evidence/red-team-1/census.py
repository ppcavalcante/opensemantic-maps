"""Read-only syntax census of a PHP clone for php-map red-team-1. Text only; nothing from the clone runs."""
import os, re, sys, json, collections

import mhelp as measure
ROOT = os.path.abspath(sys.argv[1])
C = collections.Counter(); EX = collections.defaultdict(list)
def ex(k, f, line):
    if len(EX[k]) < 4: EX[k].append(f"{os.path.relpath(f, ROOT)}:{line}")
SCHEMES = r"(?:php|file|https?|ftps?|data|glob|phar|zip|compress\.zlib|compress\.bzip2|ogg|rar|expect|ssh2\.\w+)://"
pats = {
 "echo_stmt": re.compile(r"(?<![\w$>:])echo\b", re.I),
 "print_stmt": re.compile(r"(?<![\w$>:])print\b(?!_r|f)", re.I),
 "shorttag_echo": re.compile(r"<\?="),
 "include_req": re.compile(r"(?<![\w$>:])(?:include|require)(?:_once)?\b", re.I),
 "fcc": re.compile(r"(?<![\w$>:])\\?[A-Za-z_]\w*\(\.\.\.\)"),
 "parent_call": re.compile(r"\bparent::\w+\s*\("),
 "self_static_call": re.compile(r"\b(?:self|static)::\w+\s*\("),
 "chain_call": re.compile(r"\)\s*(?:\?->|->)\s*\w+\s*\("),
 "chain_prop": re.compile(r"\)\s*(?:\?->|->)\s*\w+\b(?!\s*\()"),
 "arr_recv_call": re.compile(r"\]\s*(?:\?->|->)\s*\w+\s*\("),
 "static_prop_recv": re.compile(r"::\$\w+\s*(?:\?->|->)\s*\w+"),
 "dyn_call": re.compile(r"(?<![\w>:])\$\w+\s*\("),
 "call_user_func": re.compile(r"(?<![\w$>:])call_user_func(?:_array)?\s*\(", re.I),
 "string_callable_arg": re.compile(r"(?<![\w$>:])(?:array_map|array_filter|usort|uasort|uksort|array_walk|is_callable|function_exists)\s*\(\s*['\"]\w+['\"]", re.I),
 "global_stmt": re.compile(r"(?<![\w$>:])global\s+\$"),
 "GLOBALS": re.compile(r"\$GLOBALS\b"),
 "nullsafe": re.compile(r"\?->"),
 "stream_literal": re.compile(r"['\"]" + SCHEMES, re.I),
 "new_dynamic": re.compile(r"\bnew\s+\$"),
}
echo_lit = re.compile(r"(?<![\w$>:])(?:echo|print)\s*\(?\s*'[^'\\]*(?:\\.[^'\\]*)*'\s*\)?\s*;", re.I)
echo_interp = re.compile(r"(?<![\w$>:])(?:echo|print)\s*\(?\s*\"[^\"]*\$[^\"]*\"\s*\)?\s*;", re.I)
echo_dq_plain = re.compile(r"(?<![\w$>:])(?:echo|print)\s*\(?\s*\"[^\"$]*\"\s*\)?\s*;", re.I)
stream_ctx = collections.Counter()
streamarg = re.compile(r"(\\?[\w:>-]+)\s*\(\s*['\"](" + SCHEMES + r"[^'\"]*)", re.I)
files = list(measure.php_files(ROOT))
for f in files:
    src = open(f, encoding="utf-8", errors="replace").read()
    s = measure.strip_comments(src)
    for k, p in pats.items():
        for m in p.finditer(s):
            C[k] += 1; ex(k, f, s.count("\n", 0, m.start()) + 1)
    for k, p in (("echo_only_sq_literal", echo_lit), ("echo_only_interp_dq", echo_interp), ("echo_only_plain_dq", echo_dq_plain)):
        for m in p.finditer(s):
            C[k] += 1; ex(k, f, s.count("\n", 0, m.start()) + 1)
    for m in streamarg.finditer(s):
        stream_ctx[(m.group(1).lower(), m.group(2)[:16].lower())] += 1
    if re.search(r"^\s*<", src) or "?>" in src: C["files_with_html_or_close_tag"] += 1
C["files"] = len(files)
print(json.dumps({"counts": C, "examples": EX, "stream_args": sorted(((f"{k[0]} {k[1]}", v) for k, v in stream_ctx.items()), key=lambda x: -x[1])[:40]}, indent=1))
