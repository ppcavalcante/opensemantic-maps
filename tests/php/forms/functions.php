<?php
// php-map P21 (C24 (1), C41): probe-2 q5's lines; a dynamic or string callee is never a site
function d($c, $name) {
  // ruleid: poi-php-sink-process-exec--standard-exec
  exec($c);                              // L3 pos: direct
  // ruleid: poi-php-sink-process-exec--standard-exec
  \exec($c);                             // L4 pos: qualified
  // ok: poi-php-sink-process-exec--standard-exec
  $e = 'exec'; $e($c);                   // L5 neg (C41): variable callee holding 'exec'
  // ok: poi-php-sink-process-exec--standard-exec
  call_user_func('exec', $c);            // L6 neg (C41): string callable
  // ok: poi-php-sink-process-exec--standard-exec
  ('exec')($c);                          // L7 neg (C41): parenthesised string callee
  // ok: poi-php-sink-process-exec--standard-exec
  'exec'($c);                            // L8 neg (C41): string literal callee
  // ok: poi-php-sink-process-exec--standard-exec
  $f = $name; $f($c);                    // L9 neg: unknown variable callee
  // ok: poi-php-sink-process-exec--standard-exec
  call_user_func_array('exec', [$c]);    // L10 neg (C41)
  // ok: poi-php-sink-process-exec--standard-exec
  $g = '\exec'; $g($c);                  // L11 neg (C41): qualified string
  // ruleid: poi-php-sink-process-exec--standard-exec
  EXEC($c);                              // L12 pos: case
}
const CB = 'exec';
// ok: poi-php-sink-process-exec--standard-exec
function d2($c) { $h = CB; $h($c); }     // L15 neg (C41): const-propagated callee
