<?php
function f($x, $y) {
  print $x;                  // L3 pos: variable
  print("a$x");              // L4 pos: interpolated, parenthesised
  print "<td>$x</td>";       // L5 pos: interpolated
  print 'a' . $x;            // L6 pos: concatenation
  print 'lit';               // L7 neg: single-quoted literal
  print "lit";               // L8 neg: double-quoted literal
  print("lit");              // L9 neg: parenthesised literal
  print "a{$x}b";            // L10 pos: braced interpolation
  print <<<EOT
  h $x
  EOT;                       // L11-13 pos: heredoc with variable
  print <<<'EOT'
  plain
  EOT;                       // L14-16 neg: nowdoc
  $r = print $x;             // L17 pos: print as expression
  echo $x;                   // L18 pos
  echo "a", $x;              // L19 pos: second argument
  echo "a$x", "b";           // L20 pos: interpolated first
  echo "lit", 'lit2';        // L21 neg: all literals
  echo 'a' . $x, "b";        // L22 pos: concatenation
  echo "lit";                // L23 neg
  echo "x{$y}";              // L24 pos
  echo 'a', "b", 'c';        // L25 neg
}
