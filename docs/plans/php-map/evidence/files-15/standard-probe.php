<?php
// php-map slice 15: what group 15's standard functions do on the pinned PHP 8.5.12: callables through
// the array functions, is_callable and compact, the coercions and type checks, loose membership,
// setlocale, the escapes and their undoing, and a few process facts. A SQLite3 database in memory;
// no file, no network. The commands given to system() are `echo` lines.
// Usage: $PHP_BIN -n standard-probe.php   (standard-probe.out holds its output)
error_reporting(E_ALL);
function scrub($s) { return str_replace(__DIR__, '<dir>', (string) $s); }
set_error_handler(function ($no, $msg) { echo "    warning: ", scrub(trim($msg)), "\n"; return true; });
function run($label, $f) { echo $label, "\n"; try { $f(); } catch (Throwable $e) { echo "    ", get_class($e), ": ", scrub($e->getMessage()), "\n"; } }
function show($what, $v) { echo "    $what: ", is_object($v) ? get_class($v) : scrub(str_replace("\n", ' ', var_export($v, true))), "\n"; }
spl_autoload_register(function ($c) { echo "    [autoloader ran for ", $c, "]\n"; });
class Probe { public static function stat($x) { echo "    [Probe::stat ran with ", json_encode($x), "]\n"; return $x; }
              private static function hidden($x) { echo "    [Probe::hidden ran]\n"; return $x; } }

$fromInput = 'system';   // as if from $_GET: a string callable
run("(1) array_map, array_filter, array_walk, usort, uasort, array_reduce and array_find call a string callable by its name: a name from input runs that function, system() included", function () use ($fromInput) {
    show('array_map', array_map($fromInput, ['echo ran-through-array_map']));
    show('array_filter', array_filter(['echo ran-through-array_filter'], $fromInput));
    $a = ['echo ran-through-array_walk']; show('array_walk', array_walk($a, $fromInput));
    $u = ['echo ran-through-usort-1', 'echo ran-through-usort-2']; show('usort', usort($u, $fromInput));
    $v = ['b' => 'echo ran-through-uasort-1', 'a' => 'echo ran-through-uasort-2']; show('uasort', uasort($v, $fromInput));
    show('array_reduce (the carry is the first argument)', array_reduce(['x'], $fromInput, 'echo ran-through-array_reduce'));
    show('array_find', array_find(['echo ran-through-array_find'], $fromInput));
});
run("(2) 'Class::method' strings and [class, method] arrays call a static method by name; a private one is refused from outside its class", function () {
    show('array_map Class::method', array_map('Probe::stat', [1]));
    show('array_map [Class, method]', array_map(['Probe', 'stat'], [2]));
    show('array_map private', array_map('Probe::hidden', [3]));
});
run("(3) is_callable: a name test; a 'Class::method' string with an unknown class runs the registered autoloaders", function () {
    show('is_callable system', is_callable('system'));
    show('is_callable Unknown15::m', is_callable('Unknown15::m'));
    show('is_callable no such function', is_callable('no_such_function_15'));
});
run("(4) compact reads the local variables named by its strings, whatever name it is given", function () {
    $secret = 's3cr3t'; $title = 't';
    $name = 'secret';    // as if from input
    show('compact($name)', compact($name));
    show('compact(array of names)', compact(['title', 'secret']));
    show('compact(unknown)', compact('nope'));
});
$inputs = [' 42', '42 ', "42\n", '1e3', '0x1A', '012', '4 2', '42abc', '', '-1', '+1', '1.5', ' ', 'abc', '9999999999999999999999'];
run("(5) intval, floatval, boolval and (int) on strings: each returns a number or a bool, never the input", function () use ($inputs) {
    foreach ($inputs as $s) { echo "    ", str_pad(json_encode($s), 26), " intval ", var_export(intval($s), true), "  floatval ", var_export(floatval($s), true), "  boolval ", var_export(boolval($s), true), "  intval(s, 0) ", var_export(intval($s, 0), true), "\n"; }
});
run("(5b) hexdec, octdec and bindec read the digits of their base and skip any other character, with a deprecation warning (counted); base_convert returns a string", function () {
    foreach (['1A', '0x1A', 'zz1A', '1A; rm -rf /', '', 'ffffffffffffffffff'] as $s) {
        $w = 0; set_error_handler(function () use (&$w) { $w++; return true; });
        $h = hexdec($s); $o = octdec($s); $b = bindec($s); restore_error_handler();
        echo "    ", str_pad(json_encode($s), 22), " hexdec ", var_export($h, true), "  octdec ", var_export($o, true), "  bindec ", var_export($b, true), "  warnings $w\n";
    }
    show("base_convert('1A', 16, 2)", base_convert('1A', 16, 2));
});
run("(6) settype converts the variable in place to the type named by the string", function () {
    $a = '42abc'; settype($a, 'integer'); show('settype 42abc integer', $a);
    $b = '1'; settype($b, 'array'); show('settype 1 array', $b);
    $c = 'x'; show('settype unknown type', settype($c, 'nope'));
});
run("(7) is_numeric, is_int, ctype_digit, ctype_alnum and ctype_xdigit return a bool and leave the string as it was", function () use ($inputs) {
    foreach ($inputs as $s) { echo "    ", str_pad(json_encode($s), 26), " is_numeric ", var_export(is_numeric($s), true), "  is_int ", var_export(is_int($s), true), "  ctype_digit ", var_export(ctype_digit($s), true), "  ctype_alnum ", var_export(ctype_alnum($s), true), "  ctype_xdigit ", var_export(ctype_xdigit($s), true), "\n"; }
    show('ctype_digit(42) (an int is read as a character code before 8.1; deprecated)', ctype_digit(42));
});
run("(8) in_array, array_search and array_keys compare loosely unless strict is given", function () {
    show("in_array('abc', [0])", in_array('abc', [0]));
    show("in_array('1e1', ['10'])", in_array('1e1', ['10']));
    show("in_array('1e1', ['10'], true)", in_array('1e1', ['10'], true));
    show("in_array('0x1A', ['26'])", in_array('0x1A', ['26']));
    show("in_array(' 1', ['1'])", in_array(' 1', ['1']));
    show("in_array('1 ', ['1'])", in_array('1 ', ['1']));
    show("in_array(null, [''])", in_array(null, ['']));
    show("in_array('abc', [true])", in_array('abc', [true]));
    show("in_array(0, ['a'])", in_array(0, ['a']));
    show("in_array('admin', ['admin'])", in_array('admin', ['admin']));
    show("array_search('1e1', ['a' => '10'])", array_search('1e1', ['a' => '10']));
    show("array_keys(['a' => '10', 'b' => 'x'], '1e1')", array_keys(['a' => '10', 'b' => 'x'], '1e1'));
    show("array_key_exists('1', [1 => 'x'])", array_key_exists('1', [1 => 'x']));
    show("array_key_exists('01', [1 => 'x'])", array_key_exists('01', [1 => 'x']));
    show("version_compare('1.0', '1.0.0')", version_compare('1.0', '1.0.0'));
});
run("(9) setlocale is process-wide: later locale-aware formatting follows it; (string) of a float and strtolower do not", function () {
    $old = setlocale(LC_ALL, '0'); show('current', $old);
    $de = setlocale(LC_ALL, 'de_DE.UTF-8', 'de_DE'); show('setlocale de_DE', $de);
    show("sprintf('%.1f', 1.5)", sprintf('%.1f', 1.5));
    show("sprintf('%.1F', 1.5)", sprintf('%.1F', 1.5));
    show('(string) 1.5', (string) 1.5);
    show("strtoupper('\xc3\xa9t\xc3\xa9')", strtoupper("\xc3\xa9t\xc3\xa9"));
    show('localeconv decimal_point', localeconv()['decimal_point']);
    show('setlocale unknown', setlocale(LC_ALL, 'xx_NOPE'));
    setlocale(LC_ALL, 'C');
});
run("(10) addslashes puts a backslash before ' \" \\ and NUL; SQLite (standard SQL) does not read a backslash as an escape", function () {
    show('addslashes', addslashes("O'Re\"il\\ly\0"));
    $db = new SQLite3(':memory:'); $db->exec("CREATE TABLE t(name TEXT); INSERT INTO t VALUES ('alice'), ('bob')");
    $in = "x\\' OR 1=1 -- ";
    $q1 = "SELECT count(*) FROM t WHERE name = '" . addslashes("x' OR 1=1 -- ") . "'"; show('query with addslashes', $q1); show('rows', $db->querySingle($q1));
    $q2 = "SELECT count(*) FROM t WHERE name = '" . SQLite3::escapeString("x' OR 1=1 -- ") . "'"; show('query with SQLite3::escapeString', $q2); show('rows', $db->querySingle($q2));
});
run("(11) addslashes works on bytes: in GBK, 0xBF 0x27 becomes 0xBF 0x5C 0x27, and 0xBF 0x5C is one character, so the quote stands bare", function () {
    $r = addslashes("\xbf\x27 OR 1=1"); show('bytes', bin2hex($r));
    show('the GBK characters', array_map('bin2hex', mb_str_split($r, 1, 'GBK')));
    show('mysqli_real_escape_string', 'unprobed: needs a server');
});
run("(12) stripslashes and stripcslashes undo escapes: a backslash-quote becomes a bare quote, C escapes become their bytes", function () {
    show("stripslashes(\"x\\\\' OR 1=1\")", stripslashes("x\\' OR 1=1"));
    show("stripcslashes('\\\\x3cscript\\\\x3e')", stripcslashes('\x3cscript\x3e'));
    show("stripcslashes('\\\\047')", stripcslashes('\047'));
});
run("(13) quotemeta, addcslashes and str_rot13", function () {
    show('quotemeta', quotemeta('1+1=2? (a.b)*[c]^$\\'));
    show("addcslashes(\"foo[BAR]\\n\", 'A..Z')", addcslashes("foo[BAR]\n", 'A..Z'));
    show("addcslashes(\"a'b\", \"'\")", addcslashes("a'b", "'"));
    show('str_rot13', str_rot13('<script>'));
});
run("(14) strval and the string functions return the input's text, changed or not", function () {
    show('strval 1.5', strval(1.5));
    show('str_replace', str_replace('<', '&lt;', '<b>'));
    show('trim', trim("  <x>\n"));
    show('implode', implode(',', ['a', '<b>']));
    show('sscanf', sscanf('age: 42 name: bob', 'age: %d name: %s'));
    show('number_format', number_format(1234.5, 2));
    show('utf8_decode of a non-Latin-1 character', utf8_decode("\xe2\x82\xac"));
    show('utf8_encode', bin2hex(utf8_encode("\xe9")));
});
run("(15) Generator::send and throw resume the generator the program wrote, with the value given", function () {
    $g = (function () { $x = yield 1; echo "    [generator got ", json_encode($x), "]\n"; yield 2; })();
    $g->current(); show('send', $g->send('v'));
});
run("(16) process facts: getrusage, memory_get_usage, sys_getloadavg, gettimeofday, microtime, hrtime return numbers about this process or host", function () {
    show('getrusage keys', count(getrusage()) > 0 ? 'array of ' . count(getrusage()) . ' counters' : 'none');
    show('memory_get_usage type', gettype(memory_get_usage()));
    show('sys_getloadavg', is_array(sys_getloadavg()) ? count(sys_getloadavg()) . ' floats' : sys_getloadavg());
    show('gettimeofday keys', array_keys(gettimeofday()));
    show('microtime(true) type', gettype(microtime(true)));
    show('hrtime(true) type', gettype(hrtime(true)));
});
run("(17) getimagesizefromstring reads the image header from bytes; image_type_to_mime_type maps a constant", function () {
    $png = base64_decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==');
    show('getimagesizefromstring', getimagesizefromstring($png));
    show('getimagesizefromstring garbage', getimagesizefromstring('not an image'));
    show('image_type_to_mime_type', image_type_to_mime_type(IMAGETYPE_PNG));
});
