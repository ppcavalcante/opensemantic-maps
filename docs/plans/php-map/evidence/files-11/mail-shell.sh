#!/usr/bin/env bash
# php-map slice 11: whether PHP 8.5.12 runs sendmail_path through a shell (judgement call 9). The
# path holds `x$((1+1))` and `a'b'`, which only a shell turns into `x2` and `ab`. mail-recorder.sh
# appends its argv to $MAIL_PROBE_LOG; no network. Run from the repository root:
#   bash docs/plans/php-map/evidence/files-11/mail-shell.sh > docs/plans/php-map/evidence/files-11/mail-shell.out
set -o pipefail; export LC_ALL=C
E=$PWD/docs/plans/php-map/evidence/files-11
PHP_BIN=$(sed -n 's/^PHP_BIN := //p' Makefile)
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
MAIL_PROBE_LOG=$T/mail.log "$PHP_BIN" -n -d "sendmail_path=$E/mail-recorder.sh x\$((1+1)) a'b'" \
  -r 'echo "sendmail_path: ", ini_get("sendmail_path"), "\n"; echo "mail() returned ", var_export(mail("a@example.invalid", "S", "B"), true), "\n";' \
  | sed "s|$E|<files-11>|"
grep '^argv' "$T/mail.log"
