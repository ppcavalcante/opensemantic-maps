<?php
define('IN', 'php://input');
const IN2 = 'php://input';
function t1() { return file_get_contents(IN); }      // L4: define()d constant
function t2() { return file_get_contents(IN2); }     // L5: const
function t3() { return file_get_contents(IN3); }     // L6: define()d below
define('IN3', 'php://input');
function t4() { return file_get_contents(\IN2); }    // L8: qualified const
class K {
  const U = 'php://input';
  function r() { return file_get_contents(self::U); } // L11 class const
  function s() { include self::BASE . '/x.php'; }     // L12 class const concat (BASE undefined)
  const BASE = '/srv';
  function u() { include static::BASE . '/y.php'; }   // L14 static:: const concat
}
