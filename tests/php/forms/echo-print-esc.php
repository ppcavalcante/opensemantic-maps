<?php
// php-map P23 (C41, C63, C81): probe-2 q1's esc.php; with constant propagation off, the only non-site is a single- or double-quoted literal without interpolation
function e($x) {
  // ok: poi-php-sink-html-render--language-print
  print "a\n";               // L3 neg: escape only
  // ok: poi-php-sink-html-render--language-print
  print "\$x";               // L4 neg: escaped dollar
  echo "a\tb", 'c';          // L5 neg: escapes only
  // ruleid: poi-php-sink-html-render--language-print
  print "${x}";              // L6 pos: dollar-brace
  // ruleid: poi-php-sink-html-render--language-print
  print "$x[0]";             // L7 pos: array element
  // ruleid: poi-php-sink-html-render--language-print
  print "$x->p";             // L8 pos: property
  // ok: poi-php-sink-html-render--language-print
  print 'a$x';               // L9 neg: single-quoted, no interpolation
  // ruleid: poi-php-sink-html-render--language-print
  print 1;                   // L10 ?: integer literal
  // ruleid: poi-php-sink-html-render--language-print
  print X_CONST;             // L11 ?: constant
}
