<?php
// php-map P29 (C18, C45; slice-2 adversarial B3): a named argument holding a stream on a path= callee; paths.tsv has no parameter names, so any name counts (n8 is an over-report)
// ruleid: poi-php-source-http-request--stream-php_c_s_sinput
function n1() { return file_get_contents(filename: 'php://input'); }
// ruleid: poi-php-source-http-request--stream-php_c_s_sinput
function n2() { return fopen(filename: 'php://input', mode: 'rb'); }
// ruleid: poi-php-source-http-request--stream-php_c_s_sinput
function n3() { return new SplFileObject(filename: 'php://input'); }
// ruleid: poi-php-source-http-request--stream-php_c_s_sinput
function n4(ZipArchive $z) { return $z->open(filename: 'php://input'); }
// ruleid: poi-php-source-ipc--stream-php_c_s_s
function n5() { return fopen(mode: 'rb', filename: 'php://memory'); }
// ok: poi-php-source-http-request--stream-php_c_s_sinput, poi-php-source-ipc--stream-php_c_s_s
function n6() { return strlen(string: 'php://input'); }
// ok: poi-php-source-http-request--stream-php_c_s_sinput, poi-php-source-ipc--stream-php_c_s_s
function n7() { return file_get_contents(filename: 'lib/x.php'); }
// ruleid: poi-php-source-http-request--stream-php_c_s_sinput
function n8() { return hash_file(algo: 'php://input', filename: 'x'); }
