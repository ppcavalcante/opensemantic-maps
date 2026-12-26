#!/bin/bash
S="${SCRATCH:?}/php-probe3"
cd "$(dirname "$0")"; FX=$PWD/fixtures
ls $FX/shadow-class/*.php > $S/lists/shadow-class.txt; ls $FX/shadow-func/*.php > $S/lists/shadow-func.txt; echo $FX/shadow-func > $S/lists/shadow-func-scan.txt
common="AUTOLOAD=1 NORESTART=1 OBD=1 LEVEL=0 LIMIT=120"
show() { R=$(ls -d $S/runs/$1-2* | tail -1); echo "=== $1"; grep -v 'Turbo\|^ !\|^$' $R/stderr.txt | cut -c1-200 | head -5
  grep '^{' $R/stdout.json | python3 -I -c 'import json,sys; d=json.load(sys.stdin); print(d["totals"]); [print(" ", f.split("/")[-1], m["line"], m.get("identifier"), m["message"][:150]) for f,v in d["files"].items() for m in v["messages"]]'
  awk -F'\t' '$1=="call"||$1=="unres"{print " ", $1, $2, $3 ~ /calls.php/ ? "calls.php" : $3, $4, $5, "->", $6, "builtin="$7, "decl="$8, "map="$9; if ($1=="call") print "     ", substr($10,1,260)}' $R/tmp/probe-sites.tsv | sed "s|$FX/||g" | grep -v 'calls.php [0-9]* \(\\\\\?exec\|EXEC\|file_get\|fopen\|define\|apcu\|call_user\|count\)' ; }
env $common NAME=q4-shadow-class ROOT=$FX/shadow-class FILES=$S/lists/shadow-class.txt ./run.sh >/dev/null; show q4-shadow-class
env $common NAME=q4-shadow-func ROOT=$FX/shadow-func FILES=$S/lists/shadow-func.txt ./run.sh >/dev/null; show q4-shadow-func
env $common NAME=q4-polyfill-scanned ROOT=$FX FILES=$S/lists/main.txt SCANDIRS=$S/lists/shadow-func-scan.txt ./run.sh >/dev/null; show q4-polyfill-scanned
