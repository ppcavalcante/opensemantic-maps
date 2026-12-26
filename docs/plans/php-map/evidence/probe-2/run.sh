#!/bin/bash
# usage: [RULE=name.yaml] [OUT=name] run.sh <dir> [targets...]  (rule.yaml + fixture files; target = remaining args or fixture.php)
d=$(cd "$1" && pwd); shift; t=(); for a in "$@"; do t+=("$(cd "$(dirname "$a")" && pwd)/$(basename "$a")"); done; set -- "${t[@]}"
rule=${RULE:-rule.yaml}; out=${OUT:-out}
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
unset NODE_OPTIONS
targets=("$@"); [ ${#targets[@]} -eq 0 ] && targets=("$d/fixture.php")
../opengrep/bin/opengrep scan --config "$d/$rule" --json --timeout 0 --taint-interfile --taint-interfile-depth=-1 --dataflow-traces --output-enclosing-context "${targets[@]}" > "$d/$out.json" 2> "$d/$out.err.txt"
echo "rc=$?"
python3 -I "${SCRATCH:?}/php-probe2/summ.py" "$d/$out.json" $SUMM
