<?php
function e($x) {
  print "a\n";               // L3 neg: escape only
  print "\$x";               // L4 neg: escaped dollar
  echo "a\tb", 'c';          // L5 neg: escapes only
  print "${x}";              // L6 pos: dollar-brace
  print "$x[0]";             // L7 pos: array element
  print "$x->p";             // L8 pos: property
  print 'a$x';               // L9 neg: single-quoted, no interpolation
  print 1;                   // L10 ?: integer literal
  print X_CONST;             // L11 ?: constant
}
