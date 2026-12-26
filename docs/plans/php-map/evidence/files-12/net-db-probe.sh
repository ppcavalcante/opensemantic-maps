#!/usr/bin/env bash
# php-map slice 12: runs net-db-probe.php with the pinned PHP, bounded to 120 s (perl's alarm),
# from the repository root: bash docs/plans/php-map/evidence/files-12/net-db-probe.sh
set -o pipefail
cd "$(dirname "$0")/../../../../.." || exit 2
PHP_BIN=$(sed -n 's/^PHP_BIN := //p' Makefile)
perl -e 'alarm 120; exec @ARGV' "$PHP_BIN" -n docs/plans/php-map/evidence/files-12/net-db-probe.php
