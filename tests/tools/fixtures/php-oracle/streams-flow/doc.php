<?php
// php-map slice 3 fix round 7 (P42, C128): indented heredoc and nowdoc, a const naming one in its own statement, a const over two lines, each measured first
function s_HI() {
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return fopen(<<<EOT
    php://input
    EOT, 'r');
}
function s_NI() {
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return fopen(<<<'EOT'
    php://input
    EOT, 'r');
}
function s_HN() {
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return fopen(<<<EOT
php://input
EOT, 'r');
}
const MA = 'php://input', MB = MA;
function s_MB() { // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents(MB);
}
function s_MA() {
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  return file_get_contents(MA);
}
const ML =
  'php://input';
// ruleid: poi-php-source-http-request--stream-php_c_s_sinput
echo file_get_contents(ML);
const ML2 = // oracle: wider
  // ruleid: poi-php-source-http-request--stream-php_c_s_sinput
  'php://input'; echo file_get_contents(ML2);
