<?php
// php-map slice 15: what mbstring's regex functions, numeric-entity and MIME-header decoders,
// encoding conversions and checks, and iconv do on the pinned PHP 8.5.12. No file, no network.
// Usage: $PHP_BIN -n mb-probe.php   (mb-probe.out holds its output)
error_reporting(E_ALL);
function scrub($s) { return str_replace(__DIR__, '<dir>', (string) $s); }
set_error_handler(function ($no, $msg) { echo "    warning: ", scrub(trim($msg)), "\n"; return true; });
function run($label, $f) { echo $label, "\n"; try { $f(); } catch (Throwable $e) { echo "    ", get_class($e), ": ", scrub($e->getMessage()), "\n"; } }
function show($what, $v) { echo "    $what: ", is_object($v) ? get_class($v) : scrub(str_replace("\n", '\n', var_export($v, true))), "\n"; }

run("(1) mb_ereg_replace's e option: refused on 8.5.12 (removed in 8.0)", function () {
    show("mb_ereg_replace('a', 'strtoupper(\"x\")', 'a', 'e')", mb_ereg_replace('a', 'strtoupper("x")', 'a', 'e'));
});
run("(1b) mb_eregi_replace's e option", function () {
    show("mb_eregi_replace('a', 'strtoupper(\"x\")', 'a', 'e')", mb_eregi_replace('a', 'strtoupper("x")', 'a', 'e'));
});
run("(1c) mb_regex_set_options('e')", function () {
    show("mb_regex_set_options('e')", mb_regex_set_options('e'));
    show("then mb_ereg_replace('a', 'strtoupper(\"x\")', 'a')", mb_ereg_replace('a', 'strtoupper("x")', 'a'));
});
run("(2) mb_ereg, mb_eregi and mb_ereg_match test a pattern and return a bool (mb_ereg fills a third argument with the captures)", function () {
    show("mb_ereg('^[0-9]+$', \"12\\n\")", mb_ereg('^[0-9]+$', "12\n"));
    show("preg_match('/^[0-9]+$/', \"12\\n\")", preg_match('/^[0-9]+$/', "12\n"));
    show("mb_ereg('^[0-9]+$', \"12\\nabc\")", mb_ereg('^[0-9]+$', "12\nabc"));
    show("preg_match('/^[0-9]+$/', \"12\\nabc\")", preg_match('/^[0-9]+$/', "12\nabc"));
    show("mb_ereg('\\A[0-9]+\\z', \"12\\nabc\")", mb_ereg('\A[0-9]+\z', "12\nabc"));
    show("mb_ereg('^[0-9]+$', '12')", mb_ereg('^[0-9]+$', '12'));
    show("mb_eregi('^ABC$', 'abc')", mb_eregi('^ABC$', 'abc'));
    show("mb_ereg_match('[0-9]+', '12abc') (anchored at the start only)", mb_ereg_match('[0-9]+', '12abc'));
    show("mb_ereg_match('[0-9]+', 'abc12')", mb_ereg_match('[0-9]+', 'abc12'));
    show("mb_ereg with a capture array", (function () { mb_ereg('([a-z]+)', 'x1 abc', $m); return $m; })());
});
run("(3) mb_ereg_search, mb_split and mb_ereg_replace_callback search, split and replace", function () {
    mb_ereg_search_init('a1b2'); show('mb_ereg_search_regs [0-9]', mb_ereg_search_regs('[0-9]'));
    show("mb_split(',', 'a,b')", mb_split(',', 'a,b'));
    show('mb_ereg_replace_callback', mb_ereg_replace_callback('[0-9]', fn($m) => '#', 'a1'));
});
run("(4) mb_decode_numericentity turns numeric entities back into characters, markup included; mb_encode_numericentity the reverse", function () {
    show('mb_decode_numericentity', mb_decode_numericentity('&#60;script&#62;', [0x0, 0x10ffff, 0, 0x1fffff], 'UTF-8'));
    show('mb_encode_numericentity', mb_encode_numericentity('<é>', [0x80, 0x10ffff, 0, 0x1fffff], 'UTF-8'));
});
run("(5) mb_decode_mimeheader and iconv_mime_decode decode an RFC 2047 encoded word; mb_encode_mimeheader and iconv_mime_encode the reverse", function () {
    $w = '=?UTF-8?B?' . base64_encode('<b>x</b>') . '?=';
    show('mb_decode_mimeheader', mb_decode_mimeheader($w));
    show('iconv_mime_decode', iconv_mime_decode("Subject: $w"));
    show('iconv_mime_decode_headers', iconv_mime_decode_headers("Subject: $w\r\nX: y"));
    show('mb_encode_mimeheader', mb_encode_mimeheader('<é>'));
});
run("(6) mb_convert_encoding, iconv and UConverter convert between charsets; the text's meaning is kept, nothing is escaped", function () {
    show("mb_convert_encoding('<é>', 'ISO-8859-1', 'UTF-8')", bin2hex(mb_convert_encoding('<é>', 'ISO-8859-1', 'UTF-8')));
    show("iconv('UTF-8', 'ASCII//TRANSLIT', '<é>')", iconv('UTF-8', 'ASCII//TRANSLIT', '<é>'));
    show("iconv('UTF-8', 'ASCII//IGNORE', '<é>')", iconv('UTF-8', 'ASCII//IGNORE', '<é>'));
    show("UConverter::transcode('<é>', 'ISO-8859-1', 'UTF-8')", bin2hex(UConverter::transcode('<é>', 'ISO-8859-1', 'UTF-8')));
    show("mb_convert_encoding of fullwidth '＜' to ASCII", mb_convert_encoding('＜', 'ASCII', 'UTF-8'));
    show("mb_convert_kana('＜', 'a')", mb_convert_kana('＜', 'a'));
});
run("(7) mb_check_encoding, mb_detect_encoding and iconv_strlen return facts about the bytes; the string is unchanged", function () {
    show("mb_check_encoding(\"\\xff\", 'UTF-8')", mb_check_encoding("\xff", 'UTF-8'));
    show("mb_check_encoding('<script>', 'UTF-8')", mb_check_encoding('<script>', 'UTF-8'));
    show("mb_detect_encoding('é', ['ASCII', 'UTF-8'])", mb_detect_encoding('é', ['ASCII', 'UTF-8']));
    show("mb_scrub(\"a\\xffb\")", mb_scrub("a\xffb"));
});
run("(8) mb_strtolower and mb_strtoupper convert case by Unicode rules; strtolower by ASCII only", function () {
    show("mb_strtoupper('été')", mb_strtoupper('été'));
    show("strtoupper('été')", strtoupper('été'));
    show("mb_strtolower('İ')", bin2hex(mb_strtolower('İ')));
});
run("(9) mb_http_input, mb_http_output, mb_internal_encoding and mb_substitute_character get or set encoding names, not data", function () {
    show('mb_http_input()', mb_http_input());
    show('mb_http_output()', mb_http_output());
    show('mb_internal_encoding()', mb_internal_encoding());
    show('mb_substitute_character()', mb_substitute_character());
});
