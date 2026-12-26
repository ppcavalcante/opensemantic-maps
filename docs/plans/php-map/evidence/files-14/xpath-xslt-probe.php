<?php
// php-map slice 14: what DOMXPath, Dom\XPath and XSLTProcessor do on the pinned PHP 8.5.12 (libxslt
// in its xsl extension): which PHP functions an XPath expression or a stylesheet can call, what a
// stylesheet reads and writes under the default security preferences, and what the transforms
// return or write. Files are made in a fresh temporary directory under sys_get_temp_dir() (run with
// TMPDIR set to a scratch directory; removed at the end; printed as <tmp>). No network.
// Usage: TMPDIR=<scratch> $PHP_BIN -n xpath-xslt-probe.php   (xpath-xslt-probe.out holds its output)
error_reporting(E_ALL);
$tmp = sys_get_temp_dir() . '/xpath-xslt-probe-' . getmypid();
mkdir($tmp);
$tmp = realpath($tmp);
function scrub($s) { return str_replace([$GLOBALS['tmp'], __DIR__], ['<tmp>', '<dir>'], (string) $s); }
set_error_handler(function ($no, $msg) { echo "    warning: ", scrub(trim($msg)), "\n"; return true; });
function run($label, $f) { echo $label, "\n"; try { $f(); } catch (Throwable $e) { echo "    ", get_class($e), ": ", scrub($e->getMessage()), "\n"; } }
function show($what, $v) { echo "    $what: ", is_object($v) ? get_class($v) : scrub(str_replace("\n", ' ', var_export($v, true))), "\n"; }
function probe_called($s) { echo "    [probe_called ran with ", scrub($s), "]\n"; return "P:$s"; }
file_put_contents("$tmp/secret.txt", "SECRET-FILE");
file_put_contents("$tmp/other.xml", "<o>OTHER-DOC</o>");
$xml = '<users><u name="alice" pw="a1"/><u name="bob" pw="b2"/></users>';
$d = new DOMDocument(); $d->loadXML($xml);

run("(1) DOMXPath::query and evaluate run the expression the program passes; built from input, it selects other nodes (XPath injection)", function () use ($d) {
    $x = new DOMXPath($d);
    $name = "x' or '1'='1";
    show("query(//u[@name='$name']) count", $x->query("//u[@name='$name']")->length);
    show("evaluate(count(//u))", $x->evaluate('count(//u)'));
    show("evaluate(string(//u[2]/@pw))", $x->evaluate('string(//u[2]/@pw)'));
    show("DOMXPath::quote(\$name) (8.4)", DOMXPath::quote($name));
    show("query with the quoted literal, count", $x->query('//u[@name=' . DOMXPath::quote($name) . ']')->length);
});
run("(2) without registerPhpFunctions an expression cannot call PHP: php:function fails", function () use ($d) {
    $x = new DOMXPath($d); $x->registerNamespace('php', 'http://php.net/xpath');
    show('php:functionString(\'strtoupper\', \'a\')', $x->evaluate("php:functionString('strtoupper', 'a')"));
});
run("(3) registerPhpFunctions() with no argument: the expression can call ANY PHP function by name, file_get_contents included; with a list, only those", function () use ($d, $tmp) {
    $x = new DOMXPath($d); $x->registerNamespace('php', 'http://php.net/xpath'); $x->registerPhpFunctions();
    show('php:functionString(\'strtoupper\', \'a\')', $x->evaluate("php:functionString('strtoupper', 'a')"));
    show('php:functionString(\'file_get_contents\', path)', $x->evaluate("php:functionString('file_get_contents', '$tmp/secret.txt')"));
    show('php:functionString(\'probe_called\', //u[1]/@name): the callback runs with document data', $x->evaluate("php:functionString('probe_called', //u[1]/@name)"));
    $y = new DOMXPath($d); $y->registerNamespace('php', 'http://php.net/xpath'); $y->registerPhpFunctions(['strtoupper']);
    show('registerPhpFunctions([strtoupper]) then strtoupper', $y->evaluate("php:functionString('strtoupper', 'a')"));
    show('registerPhpFunctions([strtoupper]) then file_get_contents', $y->evaluate("php:functionString('file_get_contents', '$tmp/secret.txt')"));
});
run("(4) registerPhpFunctionNS (8.4): a callable under a namespaced name the expression calls", function () use ($d) {
    $x = new DOMXPath($d); $x->registerNamespace('my', 'urn:my'); $x->registerPhpFunctionNS('urn:my', 'up', fn($s) => strtoupper((string) $s));
    show('my:up(\'a\')', $x->evaluate("my:up('a')"));
});
run("(5) Dom\\XPath (8.4) behaves as DOMXPath", function () use ($xml, $tmp) {
    $nd = Dom\XMLDocument::createFromString($xml); $x = new Dom\XPath($nd);
    show('evaluate(count(//u))', $x->evaluate('count(//u)'));
    $x->registerNamespace('php', 'http://php.net/xpath'); $x->registerPhpFunctions();
    show('registerPhpFunctions() then file_get_contents', $x->evaluate("php:functionString('file_get_contents', '$tmp/secret.txt')"));
});
$xsl = function ($body, $ns = '') { return "<xsl:stylesheet version=\"1.0\" xmlns:xsl=\"http://www.w3.org/1999/XSL/Transform\" xmlns:php=\"http://php.net/xsl\" xmlns:exsl=\"http://exslt.org/common\" extension-element-prefixes=\"exsl\" $ns><xsl:output method=\"text\"/><xsl:template match=\"/\">$body</xsl:template></xsl:stylesheet>"; };
$tr = function ($sheet, $prep = null) use ($d) {
    $s = new DOMDocument(); $s->loadXML($sheet); $p = new XSLTProcessor(); if ($prep) { $prep($p); } $p->importStylesheet($s);
    $r = $p->transformToXml($d); return $r;
};
run("(6) a stylesheet is a program: importStylesheet compiles it, transformToXml runs it over the document and returns the result as a string", function () use ($xsl, $tr) {
    show('for-each over //u', $tr($xsl('<xsl:for-each select="//u"><xsl:value-of select="@name"/>,</xsl:for-each>')));
});
run("(7) without registerPHPFunctions a stylesheet cannot call PHP; with it (no list), php:function calls ANY PHP function the stylesheet names", function () use ($xsl, $tr, $tmp) {
    $sheet = $xsl("<xsl:value-of select=\"php:function('file_get_contents', '$tmp/secret.txt')\"/>");
    foreach (['not registered' => null, 'registerPHPFunctions()' => fn($p) => $p->registerPHPFunctions(),
              'registerPHPFunctions([strtoupper])' => fn($p) => $p->registerPHPFunctions(['strtoupper'])] as $k => $prep) {
        try { show($k, $tr($sheet, $prep)); } catch (Throwable $e) { echo "    $k: ", get_class($e), ": ", scrub($e->getMessage()), "\n"; }
    }
    show('registerPHPFunctions(), a function of the program called with document data', $tr($xsl("<xsl:value-of select=\"php:function('probe_called', string(//u[2]/@name))\"/>"), fn($p) => $p->registerPHPFunctions()));
});
run("(8) under the default security preferences a stylesheet reads files: document() and xsl:include open the path it names", function () use ($xsl, $tr, $tmp) {
    show('getSecurityPrefs() === XSL_SECPREF_DEFAULT', (new XSLTProcessor())->getSecurityPrefs() === XSL_SECPREF_DEFAULT);
    show('document(file://other.xml)', $tr($xsl("<xsl:value-of select=\"document('file://$tmp/other.xml')/o\"/>")));
    file_put_contents("$tmp/inc.xsl", '<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform"><xsl:template name="t">INCLUDED-XSL</xsl:template></xsl:stylesheet>');
    $sheet = "<xsl:stylesheet version=\"1.0\" xmlns:xsl=\"http://www.w3.org/1999/XSL/Transform\"><xsl:include href=\"file://$tmp/inc.xsl\"/><xsl:output method=\"text\"/><xsl:template match=\"/\"><xsl:call-template name=\"t\"/></xsl:template></xsl:stylesheet>";
    show('xsl:include', $tr($sheet));
});
run("(9) exsl:document writes a file only when the preferences allow it: refused by default, written with XSL_SECPREF_NONE", function () use ($xsl, $tr, $tmp) {
    $sheet = $xsl("<exsl:document href=\"file://$tmp/written.txt\" method=\"text\">WRITTEN-BY-STYLESHEET</exsl:document>");
    show('default: result', $tr($sheet)); show('  file exists', file_exists("$tmp/written.txt"));
    show('setSecurityPrefs(XSL_SECPREF_NONE) returns the old value', (new XSLTProcessor())->setSecurityPrefs(XSL_SECPREF_NONE));
    show('XSL_SECPREF_NONE: result', $tr($sheet, fn($p) => $p->setSecurityPrefs(XSL_SECPREF_NONE))); show('  file exists', file_exists("$tmp/written.txt"));
    show('XSL_SECPREF_READ_FILE set: document() refused', $tr($xsl("<xsl:value-of select=\"document('file://$tmp/other.xml')/o\"/>"), fn($p) => $p->setSecurityPrefs(XSL_SECPREF_DEFAULT | XSL_SECPREF_READ_FILE)));
});
run("(10) transformToUri writes the result to the path given; transformToDoc returns a document", function () use ($xsl, $d, $tmp) {
    $s = new DOMDocument(); $s->loadXML($xsl('out')); $p = new XSLTProcessor(); $p->importStylesheet($s);
    show('transformToUri bytes', $p->transformToUri($d, "$tmp/out.txt")); show('  file content', file_get_contents("$tmp/out.txt"));
    show('transformToUri(php://filter write URL)', $p->transformToUri($d, "php://filter/write=string.toupper/resource=$tmp/out2.txt")); show('  file content', @file_get_contents("$tmp/out2.txt"));
    show('transformToDoc', $p->transformToDoc($d));
});
run('(11) setParameter: a value the stylesheet reads as a parameter; a string is a string, not an expression', function () use ($d) {
    $s = new DOMDocument(); $s->loadXML('<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform"><xsl:param name="n"/><xsl:output method="text"/><xsl:template match="/"><xsl:value-of select="count(//u[@name=$n])"/></xsl:template></xsl:stylesheet>');
    $p = new XSLTProcessor(); $p->importStylesheet($s); $p->setParameter('', 'n', "x' or '1'='1");
    show('count with an injected-looking parameter', $p->transformToXml($d));
    show('getParameter', $p->getParameter('', 'n')); show('hasExsltSupport', $p->hasExsltSupport());
});
run("(12) doXInclude (8.4, default false) makes libxslt apply XInclude to the documents the stylesheet's document() loads; the source document given to the transform is not XIncluded either way (fix round 1: a control prints the root's name, so an empty result is told from a failed transform)", function () use ($tmp) {
    file_put_contents("$tmp/frag.xml", '<f>XINCLUDED</f>');
    file_put_contents("$tmp/inc.xml", "<r xmlns:xi=\"http://www.w3.org/2001/XInclude\"><xi:include href=\"file://$tmp/frag.xml\"/></r>");
    $text = fn($body) => '<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform"><xsl:output method="text"/><xsl:template match="/">' . $body . '</xsl:template></xsl:stylesheet>';
    $src = new DOMDocument(); $src->loadXML(file_get_contents("$tmp/inc.xml"));
    $cases = ['control, the source root\'s name' => 'CTL[<xsl:value-of select="name(/*)"/>]',
              'the source document\'s //f' => 'S[<xsl:value-of select="//f"/>]',
              'document() of the same file, its //f' => 'D[<xsl:value-of select="document(\'file://' . $tmp . '/inc.xml\')//f"/>]'];
    foreach ($cases as $k => $body) {
        foreach ([false, true] as $on) {
            $s = new DOMDocument(); $s->loadXML($text($body)); $p = new XSLTProcessor(); $p->doXInclude = $on; $p->importStylesheet($s);
            show("$k, doXInclude " . var_export($on, true), $p->transformToXml($src));
        }
    }
    show('doXInclude default', (new XSLTProcessor())->doXInclude);
    show('maxTemplateDepth default', (new XSLTProcessor())->maxTemplateDepth);
});
array_map('unlink', glob("$tmp/*")); rmdir($tmp);
