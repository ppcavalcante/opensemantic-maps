#!/bin/bash
S="${SCRATCH:?}/php-probe3"
K=$S/canary/freshrss; M=$S/canary-markers
cd "$(dirname "$0")"
SRC="${SCRATCH:?}/php-corpora/freshrss"
sed "s|^$SRC/|$K/|" $S/lists/freshrss.txt > $S/lists/canary.txt; echo $K/p/canary-user.php >> $S/lists/canary.txt
cp $S/lists/canary.txt $S/lists/canary-pct.txt; echo "$K/p/%env.HOME%.php" >> $S/lists/canary-pct.txt
printf '%s\n' $K/lib/marienfressinaud $K/lib/phpgt $K/lib/phpmailer $K/lib/simplepie > $S/lists/canary-scan.txt
common="AUTOLOAD=1 NORESTART=1 LEVEL=custom LIMIT=600"
echo "== emitter"; env $common NAME=q8-emitter ROOT=$K FILES=$S/lists/canary-pct.txt ./run.sh; echo "rc=$?"
for o in 0 1; do
  env $common OBD=$o EXTRA_D=disable_functions=proc_open,popen,exec,shell_exec,system,passthru,pcntl_exec,pcntl_fork NAME=q8-canary-obd$o ROOT=$K FILES=$S/lists/canary.txt SCANDIRS=$S/lists/canary-scan.txt XARGS=-vvv ./run.sh | head -3
  R=$(ls -d $S/runs/q8-canary-obd$o-2* | tail -1)
  echo "-- markers:"; ls -A $M; echo "-- stderr canary/config lines:"; grep -iE 'canary|Note: Using|configuration file|Composer project roots|Discovered|^/|PHP version for analysis|Warning' $R/stderr.txt | cut -c1-220 | head
  echo "-- OutsideCanary sites:"; grep -E 'OutsideCanary|canary-user' $R/tmp/probe-sites.tsv | cut -f1-7 | sed "s|$K/||"
  python3 -I -c 'import json,sys; d=json.load(open(sys.argv[1])); print(d["totals"], d["errors"][:3])' $R/stdout.json
done
