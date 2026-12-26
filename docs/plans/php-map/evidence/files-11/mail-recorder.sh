#!/bin/sh
# php-map slice 11: stands in for sendmail in mail-probe.php. Appends its argv, one [word] each,
# and the message it reads on stdin to the file $MAIL_PROBE_LOG. Sends nothing anywhere.
{
  printf 'argv:'
  for a in "$@"; do printf ' [%s]' "$a"; done
  printf '\n'
  sed 's/^/  stdin: /'
  printf -- '--\n'
} >> "$MAIL_PROBE_LOG"
