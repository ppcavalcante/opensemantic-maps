<?php
function s($v) {
  $_SESSION['a'] = 1;                    // L3 neg: write
  $_SESSION['a'] .= 'x';                 // L4 neg: compound write
  unset($_SESSION['a']);                 // L5 neg: unset
  $_SESSION = [];                        // L6 neg: whole write
  $_SESSION['a'] = $_SESSION['a'] + 1;   // L7 pos: read on the right
  $x = $_SESSION['a'];                   // L8 pos: read
  if (isset($_SESSION['a'])) {}          // L9 pos: isset
  foreach ($_SESSION as $k => $w) {}     // L10 pos: foreach
  $_SESSION['a']['b'] = 2;               // L11 neg: nested write
  $_SESSION[] = 3;                       // L12 neg: append write
  $_SESSION['n'] += 1;                   // L13 neg: compound arithmetic
  $_SESSION['n']++;                      // L14 ?: increment (reads and writes)
  unset($_SESSION['a'], $_SESSION['b']); // L15 neg: unset two
  unset($_SESSION);                      // L16 neg: unset whole
  g($_SESSION['a']);                     // L17 pos: argument
  $_SESSION['b'] = $_SESSION['c'] ?? 0;  // L18 pos: read on the right
  [$_SESSION['p'], $y] = [1, 2];         // L19 neg: list-destructuring write
  $_SESSION['a'] ??= 'd';                // L20 ?: null-coalescing assignment
  $r = &$_SESSION['a'];                  // L21 ?: reference
  return $_SESSION;                      // L22 pos
}
