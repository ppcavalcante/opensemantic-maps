<?php
// php-map slice 3 fix rounds 2-5 (P42): stream operands, each shape measured on the pinned engine first
// (ruleid: the engine gives a point; ok: it gives none). C128: the oracle gives a site only on a direct
// operand (a literal, heredoc or nowdoc, a top-level const, self::C, `.` of these). A use of a local is
// `oracle: wider` (counted stream-wider) or `oracle: gap` (PHPStan gives it no single value: no row).
// Never a site on an ok: line.
define('IN', 'php://input');
function s_A($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; return file_get_contents($u);
}
function s_B($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  if ($c) { $u = 'php://input'; } return file_get_contents($u);
}
function s_C($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  foreach ($a as $s) { $u = 'php://input'; } return file_get_contents($u);
}
function s_D($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $f = fn() => file_get_contents($u); return $f;
}
function s_E($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $f = function () use ($u) { return file_get_contents($u); }; return $f;
}
function s_F($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $r = &$u; return file_get_contents($u);
}
function s_G($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; return file_get_contents("$u");
}
function s_H($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents($c ? 'php://input' : 'php://input');
}
function s_I($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://'; $u .= $c ? 'input' : 'input'; return file_get_contents($u);
}
function s_J($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; extract($a); return file_get_contents($u);
}
function s_K($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  if ($c) { $u = IN; } else { $u = 'php://input'; } return fopen($u, 'r');
}
function s_L($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  if ($c) { $u = 'php://input'; } else { $u = 'php://input'; } return file_get_contents($u);
}
function s_M($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; if ($c) { $u = 'php://input'; } return file_get_contents($u);
}
function s_N($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; while ($c) { $c = file_get_contents($u); } return $c;
}
function s_O($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $v = $u; return file_get_contents($v);
}
function s_P($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $u = $u; return file_get_contents($u);
}
function s_Q($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; unset($a[$u]); return file_get_contents($u);
}
function s_S($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $a[0] = 1; return file_get_contents($u);
}
function s_T($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $f = function () use (&$u) { $u = 'x'; }; return file_get_contents($u);
}
function s_U($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $g = static fn() => 1; return file_get_contents($u);
}
function s_V($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; try { $c = 1; } catch (Exception $u) { } return file_get_contents($u);
}
function s_W($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; while ($c) { $u = 'php://input'; } return file_get_contents($u);
}
function s_X($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; try { $u = 'php://input'; } catch (Exception $e) { } return file_get_contents($u);
}
function s_Y($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = $c ?: 'php://input'; return file_get_contents($u);
}
function s_Z($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; switch ($c) { case 1: $u = 'php://input'; break; } return file_get_contents($u);
}
function s_AA($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $c && $u = 'php://input'; return file_get_contents($u);
}
function s_AB($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $v = 'input'; return file_get_contents("php://$v");
}
function s_AC($c, $a, $x) {
  $v = 'input'; $w = <<<EOT
php://$v
EOT; // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents($w);
}
function s_AD($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; foreach ($a as $s) { $f = fn() => file_get_contents($u); } return $f;
}
function s_AE($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $f = fn() => fn() => file_get_contents($u); return $f;
}
function s_AF($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $f = function () use ($u) { return file_get_contents($u); }; $u = $x; return $f;
}
function s_AG($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $f = fn() => file_get_contents($u); $u = $x; return $f;
}
function s_AH($c, $a, $x) { // oracle: gap
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; extract(['u' => 'x']); return file_get_contents($u);
}
function s_AL($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  do { $u = 'php://input'; } while ($c); return file_get_contents($u);
}
function s_AM($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  if ($c) { $u = 'php://input'; return file_get_contents($u); } return 1;
}
function s_AN($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; if ($c) { return file_get_contents($u); } return 1;
}
function s_AO($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  foreach ($a as $s) { $u = 'php://input'; $c = file_get_contents($u); } return $c;
}
function s_AP($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $g = function () { return 1; }; return file_get_contents($u);
}
function s_AQ($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $f = function () { $u = 'php://input'; return file_get_contents($u); }; return $f;
}
function s_AR($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $f = function () use ($u) { $u = $u . ''; return file_get_contents($u); }; return $f;
}
function s_AS($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $w = $c ? $u : $u; return file_get_contents($w);
}
function s_AT($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; return file_get_contents($c ? $u : 'php://input');
}
function s_AU($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $c ??= 1; return file_get_contents($u);
}
function s_AV($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; if ($c) { $u .= ''; } return file_get_contents($u);
}
function s_AW($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; while ($c) { $x = 1; } return file_get_contents($u);
}
function s_AX($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; while ($c) { $u = 'php://input'; break; } return file_get_contents($u);
}
function s_AY($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; while ($c) { if ($x) { $u = $x; break; } } return file_get_contents($u);
}
function s_AZ($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; switch ($c) { case 1: $u = $x; case 2: $u = 'php://input'; break; } return file_get_contents($u);
}
function s_BA($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; if ($c) { $u = $x; return 1; } return file_get_contents($u);
}
function s_BB($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; goto l; l: return file_get_contents($u);
}
function s_BC($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  if ($c) { $u = 'php://input'; } else { throw new Exception(); } return file_get_contents($u);
}
function s_BD($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $c = $c ?: 1; return file_get_contents($u);
}
function s_BE($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $r = match ($c) { 1 => $u = 'php://input', default => 2 }; return file_get_contents($u);
}
function s_BF($c, $a, $x) { // oracle: gap
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  static $u = 'php://input'; return file_get_contents($u);
}
function s_BG($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; list($u) = $a; return file_get_contents($u);
}
function s_BH($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; for ($i = 0; $i < 1; $i++) { } return file_get_contents($u);
}
function s_BI($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; if ($c) { $y = 1; } elseif ($x) { $u = 'php://input'; } else { $y = 2; } return file_get_contents($u);
}
function s_BJ($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $f = function () use (&$u) { }; return file_get_contents($u);
}
function s_BK($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; try { $u = IN; $c = $x(); $u = 'php://input'; } catch (Exception $e) { } return file_get_contents($u);
}
function s_BL($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; while ($c) { $u = IN; break; } return file_get_contents($u);
}
function s_BM($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; switch ($c) { case 1: $u = IN; break; } return file_get_contents($u);
}
function s_BN($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  switch ($c) { case 1: $u = 'php://input'; break; } return file_get_contents($u);
}
function s_BO($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  switch ($c) { case 1: $u = 'php://input'; break; default: $u = 'php://input'; } return file_get_contents($u);
}
function s_BP($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $f = function () use (&$u) { $u = IN; }; return file_get_contents($u);
}
function s_BQ($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $c && $u = 'php://input'; return file_get_contents($u);
}
function s_BR($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = IN; $c || $u = 'php://input'; return file_get_contents($u);
}
function s_BS($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $c ? $u = 'php://input' : 0; return file_get_contents($u);
}
function s_BT($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $c ?? ($u = 'php://input'); return file_get_contents($u);
}
function s_BU($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = IN; $c and $u = 'php://input'; return file_get_contents($u);
}
function s_BV($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = IN; $c ?: $u = 'php://input'; return file_get_contents($u);
}
function s_BW($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = IN; $c ?? $u = 'php://input'; return file_get_contents($u);
}
function s_BX($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u ??= 'php://input'; return file_get_contents($u);
}
function s_BY($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = IN; $u ??= 'php://input'; return file_get_contents($u);
}
function s_BZ($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $u ??= IN; return file_get_contents($u);
}
function s_E1($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  if ($c) { $u = 'php://input'; } else { exit; } return file_get_contents($u);
}
function s_E2($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  if ($c) { $u = 'php://input'; } else { die('x'); } return file_get_contents($u);
}
function s_E3($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  if ($c) { $u = 'php://input'; } else { g(); exit(); } return file_get_contents($u);
}
function s_E4($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; if (!$c) { $u = $x; exit('bad'); } return file_get_contents($u);
}
function s_E5($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; if (!$c) { $u = $x; exit; } return fopen($u, 'r');
}
function s_E6($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $c or die('x'); return file_get_contents($u);
}
function s_E7($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; if (!$c) { $u = $x; throw new Exception(); } return file_get_contents($u);
}
function s_E8($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  if ($c) { $u = 'php://input'; } else { return 1; } return file_get_contents($u);
}
function s_F2($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $r = &$u; return file_get_contents($r);
}
function s_G1($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; goto l; $u = $x; l: return file_get_contents($u);
}
function s_G2($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; if ($c) { $u = $x; goto l; } l: return file_get_contents($u);
}
function s_G3($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; l: $c = g($c); if ($c) { $u = $x; goto l; } return file_get_contents($u);
}
function s_G4($c, $a, $x) { // oracle: gap
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = $x; goto l; m: return file_get_contents($u); l: $u = 'php://input'; goto m;
}
function s_G5($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; l: $c = g($c); if ($c) { $u = IN; goto l; } return file_get_contents($u);
}
function s_G6($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; goto m; l: $u = IN; m: $c = g($c); if ($c) { goto l; } return file_get_contents($u);
}
function s_I1($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; include $x; return file_get_contents($u);
}
function s_I2($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; eval($x); return file_get_contents($u);
}
function s_M1($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  match ($c) { 1 => $u = 'php://input', }; return file_get_contents($u);
}
function s_M2($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  match ($c) { 1 => $u = 'php://input', default => $u = 'php://input' }; return file_get_contents($u);
}
function s_M3($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = match ($c) { 1 => 'php://input', default => 'php://input' }; return file_get_contents($u);
}
function s_M4($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = match ($c) { 1 => 'php://input' }; return file_get_contents($u);
}
function s_M5($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents(match ($c) { 1 => 'php://input', default => 'php://input' });
}
function s_N1($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  g($u = 'php://input'); return file_get_contents($u);
}
function s_N2($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; while ($c) { file_get_contents($u); } return $c;
}
function s_N3($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; foreach ($a as $s) { $c = file_get_contents($u); } return $c;
}
function s_N4($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; foreach ($a as $s) { file_get_contents($u); } return 1;
}
function s_N5($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; while ($x) { $y = file_get_contents($u); } return 1;
}
function s_N6($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; for ($i = 0; $i < 3; $i++) { file_get_contents($u); } return 1;
}
function s_N7($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; while ($x) { $u = 'php://input'; file_get_contents($u); } return 1;
}
function s_N8($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; while ($x) { file_get_contents($u); $u = $x; } return 1;
}
function s_QC($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $y = compact('u'); return file_get_contents($u);
}
function s_QF($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; for (; $c;) { $u = 'php://input'; } return file_get_contents($u);
}
function s_QG($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  global $u; $u = 'php://input'; return file_get_contents($u);
}
function s_QL($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; l: return file_get_contents($u);
}
function s_QM($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $y = match ($c) { 1 => 2, default => 3 }; return file_get_contents($u);
}
function s_QP($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; parse_str($x, $o); return file_get_contents($u);
}
function s_QR($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $y = [&$u]; return file_get_contents($u);
}
function s_QS($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  static $u; $u = 'php://input'; return file_get_contents($u);
}
function s_QT($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $y = $c ? 1 : 2; declare(ticks=1); return file_get_contents($u);
}
function s_QV($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $w = 'k'; $y = $$w; return file_get_contents($u);
}
function s_QW($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; ${'w'} = $x; return file_get_contents($u);
}
function s_R1($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  if ($c && ($u = 'php://input')) { return file_get_contents($u); } return 1;
}
function s_R2($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  if ($c || ($u = 'php://input')) { return file_get_contents($u); } return 1;
}
function s_R3($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  if ($c and ($u = 'php://input')) { return file_get_contents($u); } return 1;
}
function s_R4($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  if ($x) { return 1; } elseif ($c && ($u = 'php://input')) { return file_get_contents($u); } return 1;
}
function s_R5($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  return ($c && ($u = 'php://input')) ? file_get_contents($u) : 1;
}
function s_R6($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  if ($c && ($u = 'php://input')) { $y = 1; } return file_get_contents($u);
}
function s_R7($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $c && ($u = 'php://input'); return file_get_contents($u);
}
function s_R8($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  if (($u = 'php://input') && $c) { return file_get_contents($u); } return 1;
}
function s_R9($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  if ($u = 'php://input') { return file_get_contents($u); } return 1;
}
function s_S1($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  switch ($c) { default: $u = $x; case 1: $u = 'php://input'; } return file_get_contents($u);
}
function s_S2($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  switch ($c) { case 1: $u = $x; default: $u = 'php://input'; } return file_get_contents($u);
}
function s_S3($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  switch ($c) { case 1: $u = 'php://input'; break; default: $u = 'php://input'; break; case 2: $u = 'php://input'; } return file_get_contents($u);
}
function s_T1($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = $x; try { $u = 'php://input'; g(); } catch (Exception $e) {} return file_get_contents($u);
}
function s_T2($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = $x; try { $u = 'php://input'; return g(); } catch (Exception $e) {} return file_get_contents($u);
}
function s_T3($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; try { g(); } finally { $c = 1; } return file_get_contents($u);
}
function s_T4($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; try { $u = $x; } finally { $u = 'php://input'; } return file_get_contents($u);
}
function s_V1($c, $a, $x) { // oracle: gap
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $$x = $a; return file_get_contents($u);
}
function s_V2($c, $a, $x) { // oracle: gap
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; ${'u'} = $x; return file_get_contents($u);
}
function s_V3($c, $a, $x) { // oracle: gap
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $r = &$u; $r = $x; return file_get_contents($u);
}
function s_V4($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $f = function () use (&$u) { g($u); }; $f(); return file_get_contents($u);
}
function s_V5($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; g($u); return file_get_contents($u);
}
function s_W1($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; while ($c) { if ($x) { break; } } return file_get_contents($u);
}
function s_W2($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; foreach ($a as $s) { switch ($s) { case 1: continue 2; } } return file_get_contents($u);
}
function s_X2($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  try { $u = 'php://input'; } catch (Exception $e) { $u = 'php://input'; } return file_get_contents($u);
}
function s_X3($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  try { $u = 'php://input'; return file_get_contents($u); } catch (Exception $e) { }
}
function s_Y1($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; yield 1; return file_get_contents($u);
}
function s_AC2($c, $a, $x) {
  $w = <<<EOT
php://input
EOT; // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents($w);
}
function s_AW2($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; foreach ($a as $s) { $x = 1; } return file_get_contents($u);
}
function s_AW3($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; do { $x = 1; } while ($c); return file_get_contents($u);
}
function s_CB1($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $r = function () use ($u, $x) { $u = $x; return $u; }; return file_get_contents($u);
}
function s_CB2($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $r = static function () use ($u, $x) { $u .= $x; }; return file_get_contents($u);
}
function s_CB3($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $r = function () use ($u) { foreach ([1] as $u) { } }; return file_get_contents($u);
}
function s_CB4($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $r = function () use ($u, $x) { $g = function () use (&$u, $x) { $u = $x; }; }; return file_get_contents($u);
}
function s_CB5($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $r = fn() => $u . $x; return file_get_contents($u);
}
function s_NA2($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  if ($u = 'php://input') { g(); } return file_get_contents($u);
}
function s_NA3($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $v = [$u = 'php://input']; return file_get_contents($u);
}
function s_NA4($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $v = $u = 'php://input'; return file_get_contents($u);
}
function s_NA5($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $v = $u = 'php://input'; return file_get_contents($v);
}
function s_NA6($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $c = (function () use (&$u) { $u = $x; })(); return file_get_contents($u);
}
function s_OD1($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; declare(ticks=1) { $c = 1; } return file_get_contents($u);
}
function s_OD2($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  if ($c) { $u = 'php://input'; } else { declare(ticks=1) { return 1; } } return file_get_contents($u);
}
function s_OT1($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  if ($c) { $u = 'php://input'; } else { $x ?? throw new Exception(); } return file_get_contents($u);
}
function s_OT2($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  if ($c) { $u = 'php://input'; } else { $x or throw new Exception(); } return file_get_contents($u);
}
function s_OT3($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; $x ?? throw new Exception(); return file_get_contents($u);
}
function s_R10($c, $a, $x) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  if ($c ?? ($u = 'php://input')) { return file_get_contents($u); } return 1;
}
function s_TA1($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; try { foreach ($a as $p) { g($p); } } catch (Exception $e) { return file_get_contents($u); } return 1;
}
function s_TA2($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; try { for ($i = 0; $i < $c; $i++) { g($i); } } catch (Exception $e) { return file_get_contents($u); } return 1;
}
function s_TA3($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; try { do { g(); } while ($c); } catch (Exception $e) { return file_get_contents($u); } return 1;
}
function s_TA4($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; try { foreach ($a as $p) { $u = $p; $u = 'php://input'; } } catch (Exception $e) { return file_get_contents($u); } return 1;
}
function s_TA5($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; try { l: $c = g($c); if ($c) { goto l; } } catch (Exception $e) { return file_get_contents($u); } return 1;
}
function s_TA6($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; try { try { foreach ($a as $p) { g($p); } } finally { g(); } } catch (Exception $e) { return file_get_contents($u); } return 1;
}
function s_TA7($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; try { $f = function () { while (1) { } }; } catch (Exception $e) { return file_get_contents($u); } return 1;
}
function s_TA8($c, $a, $x) {
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  $u = 'php://input'; try { while ($c) { $c = g(); } } catch (Exception $e) { return file_get_contents($u); } return 1;
}
