<?php
function d($c, $name) {
  exec($c);                              // L3 pos: direct
  \exec($c);                             // L4 pos: qualified
  $e = 'exec'; $e($c);                   // L5 neg (C41): variable callee holding 'exec'
  call_user_func('exec', $c);            // L6 neg (C41): string callable
  ('exec')($c);                          // L7 neg (C41): parenthesised string callee
  'exec'($c);                            // L8 neg (C41): string literal callee
  $f = $name; $f($c);                    // L9 neg: unknown variable callee
  call_user_func_array('exec', [$c]);    // L10 neg (C41)
  $g = '\exec'; $g($c);                  // L11 neg (C41): qualified string
  EXEC($c);                              // L12 pos: case
}
const CB = 'exec';
function d2($c) { $h = CB; $h($c); }     // L15 neg (C41): const-propagated callee
