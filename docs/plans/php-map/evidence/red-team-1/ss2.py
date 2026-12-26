"""Rough source-sink function census (text only). Functions found by `function name(...)` + brace matching; the rest of a file is <file>."""
import os, re, sys, subprocess, collections
sys.path.insert(0, '.')
import mhelp
root = sys.argv[1]; excl = re.compile(sys.argv[2])
SRC = re.compile(r"\$_(GET|POST|REQUEST|COOKIE|SERVER|FILES|ENV)\b|\$argv\b|(?<![\w>:$])getenv\s*\(|php://input|(?<![\w>:$])getallheaders\s*\(", re.I)
PRINT = re.compile(r"(?<![\w$>:])(echo|print)\b|<\?=", re.I)
OTHER = re.compile(r"(?<![\w$>:])\\?(exec|shell_exec|system|passthru|proc_open|popen|header|setcookie|file_put_contents|fopen|unlink|eval|unserialize|curl_exec|mysqli_query|move_uploaded_file|mail)\s*\(|->(query|prepare|exec)\s*\(|(?<![\w$>:])(include|require)(_once)?\b[^;]*\$", re.I)
FN = re.compile(r"\bfunction\s+&?\s*([A-Za-z_]\w*)\s*\([^{;]*?\)\s*(?::\s*[^{;]+)?\{", re.S)
files = subprocess.run(['git', '-C', root, 'ls-files', '*.php', '*.phtml'], capture_output=True, text=True).stdout.split('\n')
res = collections.Counter(); top = collections.Counter()
for f in files:
    if not f or excl.search(f): continue
    p = os.path.join(root, f)
    if os.path.islink(p) or not os.path.isfile(p): continue
    t = mhelp.strip_comments(open(p, encoding='utf-8', errors='replace').read())
    spans = []; i = 0
    while True:
        m = FN.search(t, i)
        if not m: break
        d = 0; j = m.end() - 1
        while j < len(t):
            if t[j] == '{': d += 1
            elif t[j] == '}':
                d -= 1
                if d == 0: break
            j += 1
        spans.append((m.start(), j)); i = j + 1
    bodies = [t[a:b] for a, b in spans]
    rest = t; 
    for a, b in reversed(spans): rest = rest[:a] + rest[b:]
    for name, body in [('fn', b) for b in bodies] + [('<file>', rest)]:
        s = bool(SRC.search(body)); pr = bool(PRINT.search(body)); o = bool(OTHER.search(body))
        if s and (pr or o): res[name + (' any-sink')] += 1
        if s and o: res[name + ' non-print-sink'] += 1
        if s and pr and not o: res[name + ' print-only-sink'] += 1
        res[name + ' total'] += 1
print(dict(res))
