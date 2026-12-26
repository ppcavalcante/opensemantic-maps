<?php
// php-map slice 3 fix rounds 2-5 (P42): stream operands, each shape measured on the pinned engine first
// (ruleid: the engine gives a point; ok: it gives none). C128: the oracle gives a site only on a direct
// operand (a literal, heredoc or nowdoc, a top-level const, self::C, `.` of these). A use of a local is
// `oracle: wider` (counted stream-wider) or `oracle: gap` (PHPStan gives it no single value: no row).
// Never a site on an ok: line.
function s_DC() {
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents('php://' . 'input'); }
function s_DH() {
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents(<<<EOT
php://input
EOT
  ); }
function s_DL() {
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents('php://input'); }
function s_DN() {
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents(<<<'EOT'
php://input
EOT
  ); }
function s_DQ() {
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return fopen("php://input", 'r'); }
function s_DT($c) { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents($c ? 'php://input' : 'php://input'); }
enum EE { const EIN = 'php://input'; function f() {
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents(self::EIN); } }
class H1 { public string $p { get { $u = 'php://input'; // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents($u); } } }
class K3 { const IN = 'php://input'; function f() { $u = self::IN . '';
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents($u); } }
class K1 { const IN = 'php://input'; function f() {
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents(self::IN); } }
const TOP = 'php://input'; function s_KT() { $u = TOP; // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents($u); }
class K2 { const IN = 'php://input'; function f() { $u = self::IN;
  // ok: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents($u); } }
function s_QD($c, &$u) { $u = 'php://input'; // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents($u); }
trait TT { const TIN = 'php://input'; function f() {
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents(self::TIN); } } class UT { use TT; }
const TOP2 = 'php://input'; function s_DTC() {
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents(TOP2 . ''); }
class H2 { public string $p { get {
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents('php://input'); } } }
class K4 { const IN = 'php://input'; function f() {
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents(self::IN . ''); } }
function s_KTC() { $u = TOP . ''; // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents($u); }
function s_KTD() {
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents(TOP); }
