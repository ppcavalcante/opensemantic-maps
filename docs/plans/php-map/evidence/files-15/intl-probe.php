<?php
// php-map slice 15: what intl (ICU 79.1), gettext, date, bcmath, gmp and calendar functions do on the
// pinned PHP 8.5.12: whether ResourceBundle and bindtextdomain read files under a directory the
// caller gives, what the normalizers, the spoof checker, IDN and the formatters' parsers return, and
// what a timezone name can reach, and (fix round 1) what ResourceBundle::getLocales opens. Files are made in a fresh temporary directory under
// sys_get_temp_dir() (run with TMPDIR set to a scratch directory; removed at the end; printed as
// <tmp>). No network.
// Usage: TMPDIR=<scratch> $PHP_BIN -n intl-probe.php   (intl-probe.out holds its output)
error_reporting(E_ALL);
$tmp = sys_get_temp_dir() . '/intl-probe-' . getmypid();
mkdir($tmp);
$tmp = realpath($tmp);
function scrub($s) { return str_replace([$GLOBALS['tmp'], __DIR__], ['<tmp>', '<dir>'], (string) $s); }
set_error_handler(function ($no, $msg) { echo "    warning: ", scrub(trim($msg)), "\n"; return true; });
function run($label, $f) { echo $label, "\n"; try { $f(); } catch (Throwable $e) { echo "    ", get_class($e), ": ", scrub($e->getMessage()), "\n"; } }
function show($what, $v) { echo "    $what: ", is_object($v) ? get_class($v) : scrub(str_replace("\n", '\n', var_export($v, true))), "\n"; }
// a GNU .mo file with one translation (the header entry and 'hello' -> 'bonjour <b>')
function mo($pairs) {
    ksort($pairs); $n = count($pairs); $o = 28; $t = $o + 8 * $n; $s = $t + 8 * $n;
    $ot = $tt = $data = '';
    foreach (array_keys($pairs) as $k) { $ot .= pack('VV', strlen($k), $s + strlen($data)); $data .= $k . "\0"; }
    foreach ($pairs as $v) { $tt .= pack('VV', strlen($v), $s + strlen($data)); $data .= $v . "\0"; }
    return pack('VVVVVVV', 0x950412de, 0, $n, $o, $t, 0, $s) . $ot . $tt . $data;
}

// root.res: genrb (ICU 79.1) output for `root { greeting { "hello from the file" } }`, base64
$rootRes = 'IADaJxQAAAAAAAIAUmVzQgIAAAABBAAAAAAAAAAAAAAVAABQBwAAAAsAAAAXAAAAFwAAAAEAAAAAAAAAFwAAAGdyZWV0aW5nAKqqqgAAaABlAGwAbABvACAAZgByAG8AbQAgAHQAaABlACAAZgBpAGwAZQAAAAEAIAABAA==';
run("(1) ResourceBundle::create opens <dir>/<locale>.res under the directory given and reads its resources", function () use ($tmp, $rootRes) {
    mkdir("$tmp/rb"); mkdir("$tmp/empty");
    $r = ResourceBundle::create('root', "$tmp/empty", false); show('a directory with no root.res', $r); show('error', intl_get_error_message());
    file_put_contents("$tmp/rb/root.res", base64_decode($rootRes));
    $r = ResourceBundle::create('root', "$tmp/rb", false); show('<tmp>/rb/root.res written', $r); show('greeting', $r ? $r->get('greeting') : null);
    $r = resourcebundle_create('root', "$tmp/rb", false); show('resourcebundle_create, the same', $r ? $r->get('greeting') : null);
    mkdir("$tmp/other"); file_put_contents("$tmp/other/x.res", base64_decode($rootRes));
    $r = ResourceBundle::create('../other/x', "$tmp/rb", false); show("a locale name '../other/x' reads <tmp>/other/x.res", $r ? $r->get('greeting') : intl_get_error_message());
    $r = ResourceBundle::create('en', null); show('the ICU data (bundle null)', $r);
});
run("(2) bindtextdomain sets the directory the domain's .mo files are read from; gettext then returns the file's translation", function () use ($tmp) {
    foreach (['en_US.UTF-8', 'en_US', 'en'] as $l) { @mkdir("$tmp/locale/$l/LC_MESSAGES", 0777, true); file_put_contents("$tmp/locale/$l/LC_MESSAGES/probe.mo", mo(['' => "Content-Type: text/plain; charset=UTF-8\n", 'hello' => 'bonjour <b>'])); }
    putenv('LANGUAGE=en_US'); show('setlocale', setlocale(LC_ALL, 'en_US.UTF-8'));
    show('gettext before bindtextdomain', dgettext('probe', 'hello'));
    show('bindtextdomain', bindtextdomain('probe', "$tmp/locale"));
    show('textdomain', textdomain('probe'));
    show('gettext after', gettext('hello'));
    show('_ after', _('hello'));
    show('dgettext after', dgettext('probe', 'hello'));
    show('an id with no translation is returned as given', gettext('<x>'));
    setlocale(LC_ALL, 'C');
});
run("(3) Normalizer::normalize and Transliterator::transliterate rewrite text: NFKC turns a fullwidth < into <", function () {
    show("Normalizer::normalize('＜script＞', NFKC)", Normalizer::normalize('＜script＞', Normalizer::FORM_KC));
    show('Transliterator Any-Latin; Latin-ASCII', Transliterator::create('Any-Latin; Latin-ASCII')->transliterate('Привет ＜b＞'));
    show('Transliterator::createFromRules', Transliterator::createFromRules('a > \'<\';')->transliterate('a'));
});
run("(4) Spoofchecker::isSuspicious and areConfusable return a bool about the text", function () {
    $s = new Spoofchecker();
    show("isSuspicious('paypal')", $s->isSuspicious('paypal'));
    show("isSuspicious('p\u{0430}ypal') (Cyrillic a)", $s->isSuspicious("p\u{0430}ypal"));
    show("areConfusable('paypal', 'p\u{0430}ypal')", $s->areConfusable('paypal', "p\u{0430}ypal"));
});
run("(5) idn_to_ascii encodes a domain to punycode; idn_to_utf8 decodes it", function () {
    show("idn_to_ascii('bücher.example')", idn_to_ascii('bücher.example'));
    show("idn_to_utf8('xn--bcher-kva.example')", idn_to_utf8('xn--bcher-kva.example'));
    show("idn_to_ascii('a/b.example')", idn_to_ascii('a/b.example'));
    show("idn_to_ascii('\u{FF0F}.example') (fullwidth solidus)", idn_to_ascii("\u{FF0F}.example"));
});
run("(6) NumberFormatter::parse and numfmt_parse return a number read from the text's start", function () {
    $f = new NumberFormatter('en_US', NumberFormatter::DECIMAL);
    show("parse('1,234abc')", $f->parse('1,234abc'));
    show("parse('abc')", $f->parse('abc'));
    show("parse(' 42')", $f->parse(' 42'));
    show("numfmt_parse('1e3')", numfmt_parse($f, '1e3'));
    show("parseCurrency('\$1,234.50')", (new NumberFormatter('en_US', NumberFormatter::CURRENCY))->parseCurrency('$1,234.50', $cur));
    show('format(1234.5)', $f->format(1234.5));
});
run("(7) MessageFormatter formats the values given into the pattern; parse reads values back", function () {
    show('formatMessage', MessageFormatter::formatMessage('en_US', '{0} has {1, number} items', ['<b>', 3]));
    show('parseMessage', MessageFormatter::parseMessage('en_US', '{0} has {1, number} items', 'x has 3 items'));
});
run("(8) IntlDateFormatter::parse and DateTime::createFromFormat read a date from the text by a pattern; strtotime by its own grammar", function () {
    $d = new IntlDateFormatter('en_US', IntlDateFormatter::SHORT, IntlDateFormatter::NONE, 'UTC');
    show("IntlDateFormatter parse('1/2/24')", $d->parse('1/2/24'));
    show("createFromFormat('Y-m-d', '2024-01-02x')", DateTime::createFromFormat('Y-m-d', '2024-01-02x'));
    show("strtotime('2024-01-02 +1 day') - strtotime('2024-01-02')", strtotime('2024-01-02 +1 day', 0) - strtotime('2024-01-02', 0));
});
run("(9) a timezone name is looked up in the built-in database, never as a path", function () {
    show("new DateTimeZone('Europe/Paris')", (new DateTimeZone('Europe/Paris'))->getName());
    try { new DateTimeZone('../../../../etc/passwd'); } catch (Throwable $e) { echo "    new DateTimeZone('../../../../etc/passwd'): ", get_class($e), ": ", $e->getMessage(), "\n"; }
    show("date_default_timezone_set('../../etc/passwd')", date_default_timezone_set('../../etc/passwd'));
    show("IntlTimeZone::createTimeZone('../../etc/passwd')", IntlTimeZone::createTimeZone('../../etc/passwd')->getID());
    show('timezone_version_get', timezone_version_get());
});
run("(10) Locale::acceptFromHttp and locale_accept_from_http parse the Accept-Language value given; they read no header themselves", function () {
    show("acceptFromHttp('fr-CH, fr;q=0.9')", Locale::acceptFromHttp('fr-CH, fr;q=0.9'));
    show('acceptFromHttp() with no argument', (function () { return Locale::acceptFromHttp(); })());
});
run("(11) bcmath: bcscale sets the default scale for later calls, process-wide; BcMath\\Number reads a decimal string", function () {
    show("bcadd('1', '2.555')", bcadd('1', '2.555'));
    bcscale(2); show("after bcscale(2), bcadd('1', '2.555')", bcadd('1', '2.555')); bcscale(0);
    show("new BcMath\\Number('1.50')", (string) new BcMath\Number('1.50'));
    try { new BcMath\Number('1e3'); } catch (Throwable $e) { echo "    new BcMath\\Number('1e3'): ", get_class($e), ": ", $e->getMessage(), "\n"; }
    try { bcadd('1x', '2'); } catch (Throwable $e) { echo "    bcadd('1x', '2'): ", get_class($e), ": ", $e->getMessage(), "\n"; }
});
run("(12) gmp: gmp_init and new GMP read an integer string in a base; gmp_import and gmp_export convert bytes and numbers", function () {
    show("gmp_strval(gmp_init('0x1A'))", gmp_strval(gmp_init('0x1A')));
    try { show("gmp_strval(gmp_init(' 42'))", gmp_strval(gmp_init(' 42'))); } catch (Throwable $e) { echo "    gmp_init(' 42'): ", get_class($e), ": ", $e->getMessage(), "\n"; }
    show("gmp_strval(new GMP('0x1A', 0))", gmp_strval(new GMP('0x1A', 0)));
    foreach (['4 2', '42abc'] as $s) { try { show("gmp_strval(new GMP('$s'))", gmp_strval(new GMP($s))); } catch (Throwable $e) { echo "    new GMP('$s'): ", get_class($e), ": ", $e->getMessage(), "\n"; } }
    show("gmp_strval(gmp_import('\\x01\\x00'))", gmp_strval(gmp_import("\x01\x00")));
    show('bin2hex(gmp_export(256))', bin2hex(gmp_export(256)));
});
run("(13) calendar: conversions between day counts and calendars", function () {
    show('gregoriantojd(1, 2, 2024)', gregoriantojd(1, 2, 2024));
    show("cal_days_in_month(CAL_GREGORIAN, 2, 2024)", cal_days_in_month(CAL_GREGORIAN, 2, 2024));
});
// res_index.res: genrb (ICU 79.1) output for `res_index:table(nofallback) { InstalledLocales { root {""} xx_probe {""} } }`, base64
$indexRes = 'IADaJxQAAAAAAAIAUmVzQgIAAAABBAAAAAAAAAAAAAATAAAgBwAAABAAAAAVAAAAFQAAAAIAAAABAAAAEwAAAEluc3RhbGxlZExvY2FsZXMAcm9vdAB4eF9wcm9iZQCqAAACADEANgAAAAAAAQAgAAEAAFA=';
run("(14) ResourceBundle::getLocales and resourcebundle_locales open <bundle directory>/res_index.res and return its InstalledLocales", function () use ($tmp, $indexRes) {
    mkdir("$tmp/rbi"); mkdir("$tmp/rbi-empty");
    show('a directory with no res_index.res', ResourceBundle::getLocales("$tmp/rbi-empty"));
    file_put_contents("$tmp/rbi/res_index.res", base64_decode($indexRes));
    show('<tmp>/rbi/res_index.res written', ResourceBundle::getLocales("$tmp/rbi"));
    show('resourcebundle_locales, the same', resourcebundle_locales("$tmp/rbi"));
    show("through '<tmp>/rb/../rbi'", ResourceBundle::getLocales("$tmp/rb/../rbi"));
    show("php://filter/resource=<tmp>/rbi", ResourceBundle::getLocales("php://filter/resource=$tmp/rbi"));
    show("the ICU data (bundle '')", is_array(ResourceBundle::getLocales('')) ? 'an array of ' . (count(ResourceBundle::getLocales('')) > 100 ? 'over 100' : 'under 100') . ' locales' : ResourceBundle::getLocales(''));
});
function rm($d) { foreach (glob("$d/*") as $f) { is_dir($f) ? rm($f) : unlink($f); } rmdir($d); }
rm($tmp);
