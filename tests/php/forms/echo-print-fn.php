<?php
// php-map P23 (C41, C63, C81): probe-2 q1's fn.php; with constant propagation off, the only non-site is a single- or double-quoted literal without interpolation
function g($x) {
  // ruleid: poi-php-sink-html-render--language-print
  print "<td>$x</td>";       // L3 pos
  // ok: poi-php-sink-html-render--language-print
  print "lit";               // L4 neg
  // ruleid: poi-php-sink-html-render--language-echo
  echo "a$x";                // L5 pos
  // ok: poi-php-sink-html-render--language-echo
  echo "lit";                // L6 neg
  if ($x) { ?>
<!-- ruleid: poi-php-sink-html-render--language-echo -->
<b><?= $x ?></b><?= "lit" ?><?= "c$x" ?>
<?php }                      // L8: <?= var pos, lit neg, interp pos
}
