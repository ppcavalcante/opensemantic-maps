"""php-map slice 9: census-3's print-only scopes (evidence/census-3/ss3.py, a text proxy) against the
measured print-only functions of the +overlay source-sink list (a function's sinks are all language.echo
or language.print), scope by scope. Census logic is ss3.py's, copied unchanged except that it lists the
scopes instead of counting them. Run from the repo root after make regress-php:
  .venv/bin/python docs/plans/php-map/evidence/output-9/census-diff.py <corpus> '<census exclude regex>'
with census-3.md's exclude regexes."""
import os, re, sys, subprocess, collections, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "red-team-1"))
import mhelp
corpus = sys.argv[1]; excl = re.compile(sys.argv[2]); root = f"corpus/{corpus}"
SRC = re.compile(r"\$_(GET|POST|REQUEST|COOKIE|SERVER|FILES|ENV)\b|\$argv\b|(?<![\w>:$])getenv\s*\(|php://input|(?<![\w>:$])getallheaders\s*\(", re.I)
PRINT = re.compile(r"(?<![\w$>:])(echo|print)\b|<\?=", re.I)
OTHER = re.compile(r"(?<![\w$>:])\\?(exec|shell_exec|system|passthru|proc_open|popen|header|setcookie|file_put_contents|fopen|unlink|eval|unserialize|curl_exec|mysqli_query|move_uploaded_file|mail)\s*\(|->(query|prepare|exec)\s*\(|(?<![\w$>:])(include|require)(_once)?\b[^;]*?(\$|->|\?->|::\s*[A-Za-z_]\w*\s*\(|(?<![\w$>:])(?!dirname\b)\\?[A-Za-z_][\w\\]*\s*\()", re.I)
FN = re.compile(r"\bfunction\s+&?\s*([A-Za-z_]\w*)\s*\([^{;]*?\)\s*(?::\s*[^{;]+)?\{", re.S)
files = subprocess.run(['git', '-C', root, 'ls-files', '*.php', '*.phtml'], capture_output=True, text=True).stdout.split('\n')
census = set()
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
        spans.append((m.start(), j, m.group(1))); i = j + 1
    rest = t
    for a, b, _ in reversed(spans): rest = rest[:a] + rest[b:]
    for name, body in [(n, t[a:b]) for a, b, n in spans] + [('<file>', rest)]:
        if SRC.search(body) and PRINT.search(body) and not OTHER.search(body):
            census.add((f, name))
ss = {}
for l in open(f"scan-results/php-map/regress/{corpus}/source-sink-overlay.jsonl"):
    r = json.loads(l)
    ss[(r["file"], r["function"])] = sorted({p["api"] for p in r["points"] if p["role"] == "sink"})
ours = {k for k, v in ss.items() if set(v) <= {"language.echo", "language.print"}}
why = collections.Counter(); rows = []
for k in sorted(census - ours):
    if k in ss:
        r = "in source-sink, also a non-print sink: " + ",".join(a for a in ss[k] if a not in ("language.echo", "language.print"))
        why["census only: in source-sink with a non-print sink"] += 1
    else:
        r = "not in source-sink"; why["census only: not in source-sink"] += 1
    rows.append(f"  census-only {k[0]} {k[1]}: {r}")
for k in sorted(ours - census):
    why["ours only"] += 1; rows.append(f"  ours-only {k[0]} {k[1]}")
print(f"{corpus}: census print-only {len(census)}, measured print-only {len(ours)}, both {len(census & ours)}")
for w, n in sorted(why.items()): print(f"  {w}: {n}")
print("\n".join(rows))
