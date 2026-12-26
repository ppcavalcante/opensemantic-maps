#!/bin/bash
S="${SCRATCH:?}/php-probe3"
cd "$(dirname "$0")"; FX=$PWD/fixtures
for v in "q2-jail-noobd 0 0" "q2-jail-obd 1 0" "q2-jail-obd-custom 1 custom"; do set -- $v
NAME=$1 OBD=$2 LEVEL=$3 AUTOLOAD=1 DEBUG=1 NORESTART=1 ROOT=$FX/jail FILES=$S/lists/jail.txt LIMIT=120 ./run.sh | head -1
R=$(ls -d $S/runs/$1-2* | tail -1)
echo "--- $1 obd=$(grep -o 'open_basedir=[^ ]*' $R/launch.txt | cut -c1-40) stderr:"
grep -iv 'turbo\|^ !\|^$\|fixtures/jail/inc.php$' $R/stderr.txt | cut -c1-250 | head
echo "--- json:"; grep '^{' $R/stdout.json | python3 -I -c 'import json,sys; d=json.load(sys.stdin); print(d["totals"]); [print(m["line"], m.get("identifier"), m["message"][:120]) for v in d["files"].values() for m in v["messages"]]'
grep -c '^construct' $R/tmp/probe-sites.tsv
done
