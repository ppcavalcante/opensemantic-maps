<?php
function g($u) {
  echo "a $u";
  print $u;
  printf("%s", $u);
  exec($u);
}
[$a, , $b] = f();
echo "x $a";
