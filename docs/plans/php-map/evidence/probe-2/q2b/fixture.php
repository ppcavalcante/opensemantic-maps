<?php
function t($v) {
  $_SESSION['a'] -= 1;                   // L3 neg
  $_SESSION['a'] *= 2;                   // L4 neg
  $_SESSION['a'] |= 2;                   // L5 neg
  $_SESSION['a'] <<= 2;                  // L6 neg
  $_SESSION['a'] **= 2;                  // L7 neg
  list($_SESSION['p'], $y) = [1, 2];     // L8 neg: list() write
  $_SESSION['r'] = &$v;                  // L9 neg: reference assignment
  $_GET['x'] = $_POST['y'];              // L10 pos POST, neg GET
  $GLOBALS['g'] = $GLOBALS['h'];         // L11 pos h, neg g
  $_COOKIE['c'] .= $_SERVER['QUERY_STRING']; // L12 pos SERVER, neg COOKIE
  unset($_FILES['f']);                   // L13 neg
  --$_SESSION['n'];                      // L14 ?: pre-decrement
  $a = $_SESSION['a'] = 5;               // L15 neg: chained assignment target
  $_REQUEST = $_GET + $_POST;            // L16 pos GET, POST; neg REQUEST
}
