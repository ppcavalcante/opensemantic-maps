<?php
// php-map P29 (C18, C45, C62, C90): a stream URL at a path= argument or an include/require operand, through the engine's constant propagation; the longest stream row wins
const U = 'php://input';
// ruleid: poi-php-source-http-request--stream-php_c_s_sinput
class K { const U = 'php://input'; function f() { return file_get_contents(self::U); } }
// ruleid: poi-php-source-http-request--stream-php_c_s_sinput
function s1() { return file_get_contents('php://input'); }
// ruleid: poi-php-source-http-request--stream-php_c_s_sinput
function s2() { return file_get_contents('PHP://INPUT'); }
// ruleid: poi-php-source-http-request--stream-php_c_s_sinput
function s3() { return fopen(U, 'r'); }
define('D', 'php://input');
// ok: poi-php-source-http-request--stream-php_c_s_sinput
function s4() { return fopen(D, 'r'); }
// ruleid: poi-php-source-http-request--stream-php_c_s_sinput
function s5() { return fopen('php://' . 'input', 'r'); }
// ruleid: poi-php-source-http-request--stream-php_c_s_sinput
function s6() { return fopen(<<<'EOT'
php://input
EOT, 'r'); }
// ruleid: poi-php-source-http-request--stream-php_c_s_sinput
function s7() { $u = 'php://input'; return fopen($u, 'r'); }
// ruleid: poi-php-source-ipc--stream-php_c_s_s
function s8() { return fopen('php://memory', 'r'); }
// ok: poi-php-source-http-request--stream-php_c_s_sinput
function s9() { return strlen('php://input'); }
// ruleid: poi-php-source-http-request--stream-php_c_s_sinput
function s10($x) { return copy($x, 'php://input'); }
// ruleid: poi-php-source-http-request--stream-php_c_s_sinput
function s11($x) { return hash_file('md5', 'php://input'); }
// ok: poi-php-source-http-request--stream-php_c_s_sinput
function s12() { return hash_file('php://input', 'x'); }
// ruleid: poi-php-source-http-request--stream-php_c_s_sinput
function s13() { return new SplFileObject('php://input'); }
// ruleid: poi-php-source-http-request--stream-php_c_s_sinput
function s14(ZipArchive $z) { return $z->open('php://input'); }
// ruleid: poi-php-source-http-request--stream-php_c_s_sinput
function s15() { return fopen('php://inputs', 'r'); }
// ok: poi-php-source-http-request--stream-php_c_s_sinput
function s16($p) { return fopen($p, 'r'); }
// ruleid: poi-php-source-http-request--stream-php_c_s_sinput
function s17() { include 'php://input'; }
// ruleid: poi-php-source-ipc--stream-php_c_s_s
function s18() { require_once('PHP://memory'); }
// ok: poi-php-source-http-request--stream-php_c_s_sinput, poi-php-source-ipc--stream-php_c_s_s
function s19() { include 'lib/x.php'; }
// ruleid: poi-php-source-http-request--stream-php_c_s_sinput
function s20() { require U; }
