#!/bin/bash
# usage: bench.sh <rule.yaml> <tag>; one engine process; prints results, wall, maxrss, sum of match_times, parse_time
d=$(cd "$(dirname "$0")" && pwd); cd "$(git -C "$d" rev-parse --show-toplevel)"; unset NODE_OPTIONS
/usr/bin/time -l ../opengrep/bin/opengrep scan --config "$d/$1" --json --time --timeout 0 --taint-interfile --taint-interfile-depth=-1 --dataflow-traces --output-enclosing-context "$d/fixture.php" > "$d/$2.json" 2> "$d/$2.err"
python3 -I - "$d/$2.json" "$d/$2.err" <<'PY'
import json,sys,re
j=json.load(open(sys.argv[1])); e=open(sys.argv[2]).read()
t=j.get('time',{}); tg=t.get('targets',[])
mt=sum(m[1] for x in tg for m in x.get('match_times',[])); pt=sum(x.get('parse_time',0) for x in tg); rt=sum(x.get('run_time',0) for x in tg)
wall=re.search(r'([\d.]+) real',e); rss=re.search(r'(\d+)\s+maximum resident',e)
print(f"results={len(j['results'])} errors={len(j['errors'])} wall={wall.group(1) if wall else '?'} maxrss_MB={int(rss.group(1))//1048576 if rss else '?'} match_times={mt:.4f} parse_time={pt:.4f} run_time={rt:.4f}")
PY
