<?php
function g($x) {
  print "<td>$x</td>";       // L3 pos
  print "lit";               // L4 neg
  echo "a$x";                // L5 pos
  echo "lit";                // L6 neg
  if ($x) { ?>
<b><?= $x ?></b><?= "lit" ?><?= "c$x" ?>
<?php }                      // L8: <?= var pos, lit neg, interp pos
}
