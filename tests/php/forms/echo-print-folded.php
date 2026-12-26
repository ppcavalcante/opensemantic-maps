<?php
// php-map P23 (C41, C63, C81): probe-6 echo/'s lines: a folded variable, constant or concatenation is a site; with constant propagation off, the only non-site is a single- or double-quoted literal without interpolation
$s = 'lit';
// ruleid: poi-php-sink-html-render--language-echo
echo $s;
// ruleid: poi-php-sink-html-render--language-echo
echo 'a' . 'b';
const C = 'x';
// ruleid: poi-php-sink-html-render--language-print
print C;
// ruleid: poi-php-sink-html-render--language-print
print X_UNDEFINED;
// ok: poi-php-sink-html-render--language-echo
echo "lit";
// ruleid: poi-php-sink-html-render--language-echo
echo $_GET['q'];
// ruleid: poi-php-sink-html-render--language-echo
echo "a$s";
// ruleid: poi-php-sink-html-render--language-print
print $s;
$t = f();
// ruleid: poi-php-sink-html-render--language-echo
echo $t;
