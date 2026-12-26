<?php
// php-map P28 (C61, C83): probe-2 q3's operands; with skip_literal [0], an include is a point only when its operand holds a variable, a call other than dirname, or a static or method call
define('APP_ROOT', '/srv/app');
const LIB = '/srv/lib';
function i($f, $dir, $name) {
  // ok: poi-php-sink-code-eval--language-include
  include 'a.php';                       // L5 neg: literal
  // ok: poi-php-sink-code-eval--language-require
  require __DIR__ . '/x.php';            // L6 neg: __DIR__ concat
  // ok: poi-php-sink-code-eval--language-include__once
  include_once __FILE__;                 // L7 neg: __FILE__
  // ok: poi-php-sink-code-eval--language-require__once
  require_once dirname(__FILE__) . '/x'; // L8 neg: dirname(__FILE__)
  // ok: poi-php-sink-code-eval--language-include
  include APP_ROOT . '/x.php';           // L9 neg: define()d constant, same file
  // ok: poi-php-sink-code-eval--language-require
  require LIB . '/x.php';                // L10 neg: const, same file
  // ok: poi-php-sink-code-eval--language-include__once
  include_once OTHER_ROOT . '/x.php';    // L11 neg: constant defined elsewhere
  // ok: poi-php-sink-code-eval--language-require__once
  require_once __DIR__ . '/../' . 'y.php'; // L12 neg: longer literal chain
  // ruleid: poi-php-sink-code-eval--language-include
  include $f;                            // L13 pos
  // ruleid: poi-php-sink-code-eval--language-require
  require 'x' . $_GET['p'];              // L14 pos
  // ruleid: poi-php-sink-code-eval--language-include__once
  include_once $dir . '/x.php';          // L15 pos
  // ruleid: poi-php-sink-code-eval--language-require__once
  require_once "inc/$name.php";          // L16 pos
  // ok: poi-php-sink-code-eval--language-include
  include("b.php");                      // L17 neg: parenthesised literal
  // ok: poi-php-sink-code-eval--language-require
  require(__DIR__ . '/c.php');           // L18 neg: parenthesised
  // ok: poi-php-sink-code-eval--language-include
  include dirname(__DIR__, 2) . '/d.php'; // L19 neg: dirname two levels
  // ok: poi-php-sink-code-eval--language-require
  require self::BASE . '/e.php';         // L20 neg?: class constant (outside class: error at runtime)
  // ruleid: poi-php-sink-code-eval--language-include
  include __DIR__ . "/$name.php";        // L21 pos: interpolated after __DIR__
  // ruleid: poi-php-sink-code-eval--language-require__once
  require_once 'lang/' . $lang . '.php'; // L22 pos: variable in middle
  // ok: poi-php-sink-code-eval--language-include
  include "plain.php";                   // L23 neg: double-quoted literal
  // ruleid: poi-php-sink-code-eval--language-include
  include sprintf('%s/x.php', __DIR__);  // L24 ?: sprintf of constants
}
function j() {
  // ok: poi-php-sink-code-eval--language-include
  include APP_ROOT;                      // L27 neg: define()d constant alone
  // ok: poi-php-sink-code-eval--language-include
  include LIB;                           // L28 neg: const alone
  // ok: poi-php-sink-code-eval--language-include
  include OTHER_ROOT;                    // L29 neg: constant from other.php
  // ruleid: poi-php-sink-code-eval--language-include
  $p = 'x.php'; include $p;              // L30 ?: local holding a literal
  // ok: poi-php-sink-code-eval--language-include
  include 'a' . 'b.php';                 // L31 neg: literal . literal
  // ok: poi-php-sink-code-eval--language-include
  include UNDEFINED_ANYWHERE . '/x.php'; // L32 neg: never defined
  // ruleid: poi-php-sink-code-eval--language-include
  include $GLOBALS['root'] . '/x.php';   // L33 pos
  // ruleid: poi-php-sink-code-eval--language-include
  include get_root() . '/x.php';         // L34 pos: call
  // ruleid: poi-php-sink-code-eval--language-include
  include Cfg::path() . '/x.php';        // L35 pos: static call
  // ruleid: poi-php-sink-code-eval--language-include
  include $this->dir . '/x.php';         // L36 pos: property
  // ok: poi-php-sink-code-eval--language-include
  include \dirname(__FILE__) . '/x';     // L37 neg: \dirname
  // ok: poi-php-sink-code-eval--language-include
  include DIRNAME(__FILE__) . '/x';      // L38 neg: case
  // ruleid: poi-php-sink-code-eval--language-include
  include realpath(__DIR__ . '/x.php');  // L39 ?: realpath of constants
  // ok: poi-php-sink-code-eval--language-include
  include Cfg::DIR . '/x.php';              // C83 neg: class constant
  // ok: poi-php-sink-code-eval--language-require
  require dirname(__DIR__, 2) . '/d.php';   // C83 neg: dirname two levels
  // ok: poi-php-sink-code-eval--language-include__once
  include_once C1 ? A : B;                  // C83 neg: ternary of constants
}
