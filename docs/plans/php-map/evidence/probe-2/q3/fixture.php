<?php
define('APP_ROOT', '/srv/app');
const LIB = '/srv/lib';
function i($f, $dir, $name) {
  include 'a.php';                       // L5 neg: literal
  require __DIR__ . '/x.php';            // L6 neg: __DIR__ concat
  include_once __FILE__;                 // L7 neg: __FILE__
  require_once dirname(__FILE__) . '/x'; // L8 neg: dirname(__FILE__)
  include APP_ROOT . '/x.php';           // L9 neg: define()d constant, same file
  require LIB . '/x.php';                // L10 neg: const, same file
  include_once OTHER_ROOT . '/x.php';    // L11 neg: constant defined elsewhere
  require_once __DIR__ . '/../' . 'y.php'; // L12 neg: longer literal chain
  include $f;                            // L13 pos
  require 'x' . $_GET['p'];              // L14 pos
  include_once $dir . '/x.php';          // L15 pos
  require_once "inc/$name.php";          // L16 pos
  include("b.php");                      // L17 neg: parenthesised literal
  require(__DIR__ . '/c.php');           // L18 neg: parenthesised
  include dirname(__DIR__, 2) . '/d.php'; // L19 neg: dirname two levels
  require self::BASE . '/e.php';         // L20 neg?: class constant (outside class: error at runtime)
  include __DIR__ . "/$name.php";        // L21 pos: interpolated after __DIR__
  require_once 'lang/' . $lang . '.php'; // L22 pos: variable in middle
  include "plain.php";                   // L23 neg: double-quoted literal
  include sprintf('%s/x.php', __DIR__);  // L24 ?: sprintf of constants
}
function j() {
  include APP_ROOT;                      // L27 neg: define()d constant alone
  include LIB;                           // L28 neg: const alone
  include OTHER_ROOT;                    // L29 neg: constant from other.php
  $p = 'x.php'; include $p;              // L30 ?: local holding a literal
  include 'a' . 'b.php';                 // L31 neg: literal . literal
  include UNDEFINED_ANYWHERE . '/x.php'; // L32 neg: never defined
  include $GLOBALS['root'] . '/x.php';   // L33 pos
  include get_root() . '/x.php';         // L34 pos: call
  include Cfg::path() . '/x.php';        // L35 pos: static call
  include $this->dir . '/x.php';         // L36 pos: property
  include \dirname(__FILE__) . '/x';     // L37 neg: \dirname
  include DIRNAME(__FILE__) . '/x';      // L38 neg: case
  include realpath(__DIR__ . '/x.php');  // L39 ?: realpath of constants
}
