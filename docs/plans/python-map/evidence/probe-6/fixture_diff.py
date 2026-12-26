"""probe-6: for each hand-written Python fixture, the `# ruleid:` annotations the
current rules/python no longer satisfy (missing) and the findings no annotation
expects (unexpected). Engine run with --timeout 0, as regress scans.

    .venv/bin/python probe6/fixture_diff.py
"""
import collections, json, os, pathlib, re, subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
OG = os.environ.get("OPENGREP_BIN", str(pathlib.Path(__file__).resolve().parents[5].parent / "opengrep" / "bin" / "opengrep"))
for fx in sorted((ROOT / "tests/python").glob("poi-*.py")):
    role = fx.name.split(".")[0]
    rules = ROOT / "rules/python" / f"{role}.yaml"
    want = collections.defaultdict(set)
    pending = set()
    for n, line in enumerate(fx.read_text().splitlines(), 1):
        s = line.strip()
        m = re.match(r"#\s*ruleid:\s*(.*)", s)
        if m:
            pending |= {x.strip() for x in m.group(1).split(",")}
            continue
        if s.startswith("#") or not s:
            continue
        for r in pending:
            want[n].add(r)
        pending = set()
    p = subprocess.run([OG, "scan", "--json", "--quiet", "--timeout", "0", "--config", str(rules), str(fx)],
                       capture_output=True, text=True, cwd=ROOT)
    out = json.loads(p.stdout)
    got = collections.defaultdict(set)
    for r in out["results"]:
        got[r["start"]["line"]].add(r["check_id"].rsplit(".", 1)[-1])
    print(f"== {fx.name} (errors {len(out['errors'])})")
    for n in sorted(set(want) | set(got)):
        miss, extra = want[n] - got[n], got[n] - want[n]
        if miss or extra:
            src = fx.read_text().splitlines()[n - 1].strip()
            print(f"  L{n}: {src}")
            for r in sorted(miss):
                print(f"      missing    {r}")
            for r in sorted(extra):
                print(f"      unexpected {r}")
