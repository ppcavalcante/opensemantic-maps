<?php
// php-map slice 14: what the query, config, CSV, IPTC, binary, base64/hex/quoted-printable/uuencode
// and tokenizer functions of the pinned PHP 8.5.12 do. Files are made in a fresh temporary
// directory under sys_get_temp_dir() (run with TMPDIR set to a scratch directory; removed at the
// end; printed as <tmp>). No network.
// Usage: TMPDIR=<scratch> PROBE_ENV=from-env $PHP_BIN -n parse-probe.php   (parse-probe.out holds its output)
error_reporting(E_ALL);
$tmp = sys_get_temp_dir() . '/parse-probe-' . getmypid();
mkdir($tmp);
$tmp = realpath($tmp);
function scrub($s) { return str_replace([$GLOBALS['tmp'], __DIR__], ['<tmp>', '<dir>'], (string) $s); }
set_error_handler(function ($no, $msg) { echo "    warning: ", scrub(trim($msg)), "\n"; return true; });
function run($label, $f) { echo $label, "\n"; try { $f(); } catch (Throwable $e) { echo "    ", get_class($e), ": ", scrub($e->getMessage()), "\n"; } }
function show($what, $v) { echo "    $what: ", is_object($v) ? get_class($v) : scrub(str_replace("\n", ' ', var_export($v, true))), "\n"; }

run("(1) parse_str decodes a query string into the array given: brackets make nested arrays, keys are percent-decoded, '.' and ' ' in a key become '_'", function () {
    parse_str('a[b]=c&a[]=d&x=1&e%5Bf%5D=%3Cg%3E&k.y=1&k z=2', $out); show('parse_str', $out);
    parse_str(str_repeat('a[', 5) . ']=deep', $o2); show('nested five levels', $o2);
    try { parse_str('x=1'); } catch (Throwable $e) { echo "    one argument: ", get_class($e), ": ", $e->getMessage(), "\n"; }
});
run("(2) mb_parse_str does the same with the internal encoding", function () {
    mb_parse_str('a[b]=c&x=%E2%82%AC', $out); show('mb_parse_str', $out);
});
run("(3) parse_ini_string expands \${VAR} from the environment and a bare constant name; INI_SCANNER_RAW expands nothing; INI_SCANNER_TYPED gives typed values", function () {
    $ini = "[s]\nenv = \${PROBE_ENV}\nconst = PHP_VERSION\nnum = 42\nflag = yes\nlist[] = a\nlist[] = b\n";
    show('default', parse_ini_string($ini, true));
    show('INI_SCANNER_RAW', parse_ini_string($ini, true, INI_SCANNER_RAW));
    show('INI_SCANNER_TYPED', parse_ini_string($ini, true, INI_SCANNER_TYPED));
});
run("(4) parse_ini_file opens the path given through PHP's stream layer (a php://filter URL is read) and parses it as parse_ini_string does", function () use ($tmp) {
    file_put_contents("$tmp/c.ini", "k = v\nenv = \${PROBE_ENV}\n");
    show('parse_ini_file(path)', parse_ini_file("$tmp/c.ini"));
    show('parse_ini_file(php://filter URL)', parse_ini_file("php://filter/read=string.toupper/resource=$tmp/c.ini"));
    show('parse_ini_file(missing path)', parse_ini_file("$tmp/none.ini"));
});
run("(5) str_getcsv splits one CSV record into fields; a field starting with = is kept as is", function () {
    show('str_getcsv', str_getcsv('a,"b,c",=HYPERLINK("x"),"d""e"', ',', '"', '\\'));
});
run("(6) iptcparse decodes an IPTC block into an array of its records", function () {
    $rec = "\x1c\x02\x05\x00\x05TITLE" . "\x1c\x02\x78\x00\x07CAPTION";
    show('iptcparse', iptcparse($rec));
    show('iptcparse(not IPTC)', iptcparse('hello'));
});
run("(7) pack and unpack: fixed-layout binary records by a format string; unpack's format names the fields", function () {
    $b = pack('NnC', 1, 2, 3); show('pack(NnC, 1, 2, 3) hex', bin2hex($b));
    show('unpack(Nlen/nport/Cflag)', unpack('Nlen/nport/Cflag', $b));
    show('unpack(N, short data)', unpack('N', "\x00"));
});
run("(8) base64_decode, hex2bin, quoted_printable_decode and convert_uudecode undo their encodings: a validated encoded string decodes to markup or a traversal", function () {
    show('base64_decode', base64_decode(base64_encode('<script>../../etc')));
    show('base64_decode non-strict skips bad characters', base64_decode('PHNj*cmlwdD4='));
    show('base64_decode strict refuses them', base64_decode('PHNj*cmlwdD4=', true));
    show('hex2bin', hex2bin(bin2hex('<script>')));
    show('hex2bin odd length', hex2bin('abc'));
    show('quoted_printable_decode', quoted_printable_decode('=3Cscript=3E'));
    show('convert_uudecode', convert_uudecode(convert_uuencode('<script>')));
    show('base64_encode', base64_encode('<a>')); show('bin2hex', bin2hex('<a>'));
    show('quoted_printable_encode', quoted_printable_encode('<a>=')); show('convert_uuencode', convert_uuencode('<a>'));
});
run("(9) token_get_all and PhpToken::tokenize split PHP source into tokens and run none of it", function () {
    $src = '<?php echo "TOKENIZED-NOT-RUN"; exit(7);';
    $t = token_get_all($src); show('token_get_all count', count($t)); show('token 1', [token_name($t[1][0]), $t[1][1]]);
    $p = PhpToken::tokenize($src); show('PhpToken::tokenize count', count($p)); show('PhpToken 1', [$p[1]->getTokenName(), $p[1]->text, $p[1]->line, $p[1]->pos]);
    show('TOKEN_PARSE on invalid code', null); token_get_all('<?php if (', TOKEN_PARSE);
});
array_map('unlink', glob("$tmp/*")); rmdir($tmp);
