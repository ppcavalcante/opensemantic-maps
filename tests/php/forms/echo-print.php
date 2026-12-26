<?php
// php-map P23 (C41, C63, C81): probe-2 q1's fixture lines (the nowdoc, line 14 there, is a site: probe-6 §1); with constant propagation off, the only non-site is a single- or double-quoted literal without interpolation
function f($x, $y) {
  // ruleid: poi-php-sink-html-render--language-print
  print $x;                  // L3 pos: variable
  // ruleid: poi-php-sink-html-render--language-print
  print("a$x");              // L4 pos: interpolated, parenthesised
  // ruleid: poi-php-sink-html-render--language-print
  print "<td>$x</td>";       // L5 pos: interpolated
  // ruleid: poi-php-sink-html-render--language-print
  print 'a' . $x;            // L6 pos: concatenation
  // ok: poi-php-sink-html-render--language-print
  print 'lit';               // L7 neg: single-quoted literal
  // ok: poi-php-sink-html-render--language-print
  print "lit";               // L8 neg: double-quoted literal
  // ok: poi-php-sink-html-render--language-print
  print("lit");              // L9 neg: parenthesised literal
  // ruleid: poi-php-sink-html-render--language-print
  print "a{$x}b";            // L10 pos: braced interpolation
  // ruleid: poi-php-sink-html-render--language-print
  print <<<EOT
  h $x
  EOT;                       // L11-13 pos: heredoc with variable
  // ruleid: poi-php-sink-html-render--language-print
  print <<<'EOT'
  plain
  EOT;                       // L14-16 neg: nowdoc
  // ruleid: poi-php-sink-html-render--language-print
  $r = print $x;             // L17 pos: print as expression
  // ruleid: poi-php-sink-html-render--language-echo
  echo $x;                   // L18 pos
  // ruleid: poi-php-sink-html-render--language-echo
  echo "a", $x;              // L19 pos: second argument
  // ruleid: poi-php-sink-html-render--language-echo
  echo "a$x", "b";           // L20 pos: interpolated first
  // ok: poi-php-sink-html-render--language-echo
  echo "lit", 'lit2';        // L21 neg: all literals
  // ruleid: poi-php-sink-html-render--language-echo
  echo 'a' . $x, "b";        // L22 pos: concatenation
  // ok: poi-php-sink-html-render--language-echo
  echo "lit";                // L23 neg
  // ruleid: poi-php-sink-html-render--language-echo
  echo "x{$y}";              // L24 pos
  // ok: poi-php-sink-html-render--language-echo
  echo 'a', "b", 'c';        // L25 neg
}
