<?php
// php-map slice 12: a literal https:// URL at SQLite3::open on a typed receiver (line 6) and at
// open on an untyped one (line 7); open-name.sh scans it with rules/php/poi-sink.yaml.
function reopen(SQLite3 $db, $x) {
  // SQLite opens it as a relative path (stream-probe.out (5)), not through the https wrapper
  $db->open('https://example.invalid/app.db');
  $x->open('https://example.invalid/app.db');
}
