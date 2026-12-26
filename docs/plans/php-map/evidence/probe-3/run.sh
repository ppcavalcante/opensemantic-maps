#!/bin/bash
# Probe 3 (php-map): run PHPStan 2.3.5 once, jailed as C31-C33 decide.
#
#   NAME=<run> ROOT=<corpus root> FILES=<paths list> [SCANDIRS=<list>] \
#   [OBD=1] [NORESTART=1] [DEBUG=1] [MAXPROC=n] [LEVEL=0] [PHPVER=80600] \
#   [AUTOLOAD=1] [EXTRA_D=k=v] [LIMIT=600] [MEM=4G] [XARGS='...'] run.sh
#
# Every run gets a fresh 0700 directory RUN under $S/runs/ holding:
#   cwd/ (empty, the process cwd), tmp/ (TMPDIR; tmp/phpstan is tmpDir),
#   home/, phpstan.neon, stdout.json, stderr.txt, time.txt, procs.txt, net.txt.
# The extension writes tmp/probe-sites.tsv.
set -u -o pipefail

S="${SCRATCH:?}/php-probe3"
HERE="$(cd "$(dirname "$0")" && pwd -P)"
EXT="$HERE/ext"
PHAR="$S/phar/phpstan.phar"
PHAR_SHA=4b3ed7850a20b092331bd1040e4f54a1d3c0559b4cf006431073997ebcb4324b
PHP=/opt/homebrew/Cellar/php/8.5.12_1/bin/php
TIMEOUT=/opt/homebrew/bin/timeout

: "${NAME:?}" "${ROOT:?}" "${FILES:?}"
LEVEL=${LEVEL:-0}; PHPVER=${PHPVER:-80600}; SECONDS_LIMIT=${LIMIT:-600}; MEM=${MEM:-4G}

die() { echo "run.sh: $*" >&2; exit 2; }

# C32: refuse to start when the host environment could reach php.
[ -z "${PHPRC+x}" ] || die "PHPRC is set"
[ -z "${PHP_INI_SCAN_DIR:-}" ] || die "PHP_INI_SCAN_DIR is set"
env | grep -q '^XDEBUG_' && die "XDEBUG_* is set"

# C17/C32: pinned binary and phar.
[ "$(shasum -a 256 "$PHAR" | cut -d' ' -f1)" = "$PHAR_SHA" ] || die "phar sha256 differs"
"$PHP" -n -r 'exit(PHP_VERSION === "8.5.12" ? 0 : 1);' || die "php is not 8.5.12"

# C31: nothing an autoloader search could find next to the phar.
PD="$(dirname "$PHAR")"
for d in "$PD" "$(dirname "$PD")" "$(dirname "$(dirname "$PD")")"; do
  for x in vendor autoload.php composer.json; do [ ! -e "$d/$x" ] || die "$d/$x exists"; done
done
[ ! -e "$PD/turbo-ext" ] || die "$PD/turbo-ext exists (a native extension PHPStan would load)"

RUN="$S/runs/$NAME-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$S/runs" && mkdir -m 0700 "$RUN" "$RUN/cwd" "$RUN/tmp" "$RUN/home" || die "mkdir"
[ -z "$(ls -A "$RUN/cwd")" ] || die "cwd not empty"

BOOT="$EXT/bootstrap.php"; [ "${AUTOLOAD:-0}" = 1 ] && BOOT=-
python3 -I "$HERE/gen_neon.py" "$RUN/phpstan.neon" "$RUN/tmp/phpstan" "$BOOT" \
  "$LEVEL" "$PHPVER" "$FILES" "${SCANDIRS:--}" "${MAXPROC:--}" || die "neon"

INI=(-n -d allow_url_fopen=0 -d allow_url_include=0 -d phar.readonly=1 -d "memory_limit=$MEM"
     -d auto_prepend_file= -d auto_append_file= -d display_errors=stderr)
if [ "${OBD:-0}" = 1 ]; then
  INI+=(-d "open_basedir=$ROOT:$PHAR:$EXT:$RUN")
fi
[ "${NORESTART:-0}" = 1 ] && INI+=(-d phpstan.restarted=1)
[ -n "${EXTRA_D:-}" ] && INI+=(-d "$EXTRA_D")
ARGS=(analyse -c "$RUN/phpstan.neon" --error-format=json --no-progress --no-interaction)
[ "${DEBUG:-0}" = 1 ] && ARGS+=(--debug)
# AUTOLOAD=1: load the extension with --autoload-file instead of bootstrapFiles
# (2.3.5's analyse defers bootstrapFiles until after the container is built).
[ "${AUTOLOAD:-0}" = 1 ] && ARGS+=(-a "$EXT/bootstrap.php")
# shellcheck disable=SC2206
[ -n "${XARGS:-}" ] && ARGS+=(${XARGS})

{
  echo "php: $PHP $(shasum -a 256 "$PHP" | cut -d' ' -f1)"
  echo "phar: $PHAR $PHAR_SHA"
  echo "argv: ${INI[*]} $PHAR ${ARGS[*]}"
  echo "env: PATH=$(dirname "$PHP") HOME=$RUN/home LANG=C TMPDIR=$RUN/tmp"
} > "$RUN/launch.txt"

cd "$RUN/cwd" || die "cd"
START=$(python3 -I -c 'import time; print(time.time())')
/usr/bin/time -l -o "$RUN/time.txt" "$TIMEOUT" -k 10 "$SECONDS_LIMIT" \
  env -i PATH="$(dirname "$PHP")" HOME="$RUN/home" LANG=C TMPDIR="$RUN/tmp" \
  "$PHP" "${INI[@]}" "$PHAR" "${ARGS[@]}" > "$RUN/stdout.json" 2> "$RUN/stderr.txt" &
TPID=$!
# The timeout process (a child of time) leads its own process group.
sleep 0.3
TO=$(pgrep -P "$TPID" | head -1)
: > "$RUN/procs.txt"; : > "$RUN/net.txt"; MAXP=0
while kill -0 "$TPID" 2>/dev/null; do
  P=$(ps -A -o pid=,ppid=,pgid=,rss=,command= | awk -v g="$TO" '$3 == g && $5 !~ /timeout/')
  N=$(printf '%s\n' "$P" | grep -c . || true)
  [ "$N" -gt "$MAXP" ] && { MAXP=$N; { date +%T; printf '%s\n' "$P" | cut -c1-200; } >> "$RUN/procs.txt"; }
  for pid in $(printf '%s\n' "$P" | awk '{print $1}'); do
    lsof -nP -a -p "$pid" -i 2>/dev/null | tail -n +2 >> "$RUN/net.txt"
  done
  sleep 0.2
done
wait "$TPID"; RC=$?
END=$(python3 -I -c 'import time; print(time.time())')
{
  echo "exit=$RC"
  python3 -I -c "print('wall=%.1f s' % ($END - $START))"
  echo "max_processes_in_group=$MAXP"
  echo "net_lines=$(sort -u "$RUN/net.txt" | grep -c . || true)"
  echo "cwd_after=$(ls -A "$RUN/cwd" | tr '\n' ' ')"
  grep -E 'maximum resident set size|real' "$RUN/time.txt" | tr -s ' '
} | tee "$RUN/summary.txt"
echo "RUN=$RUN"
