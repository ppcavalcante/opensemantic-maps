<?php
// php-map slice 14: what the validators, XSLT profiling, the 8.4 HTML setters and XMLReader's schema
// setters of the pinned PHP 8.5.12 open. Files are made in a fresh temporary directory under
// sys_get_temp_dir() (run with TMPDIR set to a scratch directory; removed at the end; printed as
// <tmp>). The only network address used is a closed localhost port (127.0.0.1:9).
// Usage: TMPDIR=<scratch> $PHP_BIN -n schema-probe.php   (schema-probe.out holds its output)
error_reporting(E_ALL);
$tmp = sys_get_temp_dir() . '/schema-probe-' . getmypid();
mkdir($tmp);
$tmp = realpath($tmp);
function scrub($s) { return str_replace([$GLOBALS['tmp'], __DIR__], ['<tmp>', '<dir>'], (string) $s); }
set_error_handler(function ($no, $msg) { echo "    warning: ", scrub(trim($msg)), "\n"; return true; });
function run($label, $f) { echo $label, "\n"; libxml_use_internal_errors(true); try { $f(); } catch (Throwable $e) { echo "    ", get_class($e), ": ", scrub($e->getMessage()), "\n"; }
    foreach (libxml_get_errors() as $e) { echo "    [libxml: ", scrub(trim($e->message)), "]\n"; } libxml_clear_errors(); libxml_use_internal_errors(false); }
function show($what, $v) { echo "    $what: ", is_object($v) ? get_class($v) : scrub(str_replace("\n", ' ', var_export($v, true))), "\n"; }
// a loader that reports each external load libxml asks for, then refuses it
function spy() { libxml_set_external_entity_loader(function ($pub, $sys, $ctx) { echo "    [load asked: ", scrub($sys), "]\n"; return null; }); }
function unspy() { libxml_set_external_entity_loader(null); }
$rng = '<grammar xmlns="http://relaxng.org/ns/structure/1.0"><include href="file://%s/inc.rng"/></grammar>';
file_put_contents("$tmp/inc.rng", '<grammar xmlns="http://relaxng.org/ns/structure/1.0"><start><element name="r"><text/></element></start></grammar>');
file_put_contents("$tmp/s.dtd", '<!ELEMENT r (#PCDATA)>');

run("(1) relaxNGValidateSource: a RELAX NG include the schema text names is loaded", function () use ($rng, $tmp) {
    $d = new DOMDocument(); $d->loadXML('<r>x</r>'); spy();
    show('relaxNGValidateSource with a refused include', $d->relaxNGValidateSource(sprintf($rng, $tmp))); unspy();
    show('relaxNGValidateSource with the include read', $d->relaxNGValidateSource(sprintf($rng, $tmp)));
    show('Dom\\XMLDocument relaxNgValidateSource', Dom\XMLDocument::createFromString('<r>x</r>')->relaxNgValidateSource(sprintf($rng, $tmp)));
});
run("(2) validate() loads the external DTD the DOCTYPE names, though the load itself did not", function () use ($tmp) {
    $x = "<!DOCTYPE r SYSTEM \"file://$tmp/s.dtd\"><r>x</r>";
    $d = new DOMDocument(); $d->loadXML($x); spy(); show('DOMDocument::validate with the load refused', $d->validate()); unspy();
    $d = new DOMDocument(); $d->loadXML($x); show('DOMDocument::validate', $d->validate());
    $n = Dom\XMLDocument::createFromString($x); spy(); show('Dom\\XMLDocument::validate with the load refused', $n->validate()); unspy();
    $d = new DOMDocument(); $d->loadXML("<!DOCTYPE r SYSTEM \"http://127.0.0.1:9/s.dtd\"><r>x</r>");
    show('DOMDocument::validate with an http:// DTD (a closed port)', $d->validate());
    $d->validateOnParse = true; show('validateOnParse then loadXML', $d->loadXML("<!DOCTYPE r SYSTEM \"file://$tmp/s.dtd\"><r>x</r>"));
});
run("(3) XMLReader's schema setters open the path given; setRelaxNGSchemaSource loads the includes the text names", function () use ($rng, $tmp) {
    file_put_contents("$tmp/s.xsd", '<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema"><xs:element name="r" type="xs:string"/></xs:schema>');
    $r = XMLReader::XML('<r>x</r>'); spy(); show('setSchema(path)', $r->setSchema("$tmp/s.xsd")); unspy();
    $r = XMLReader::XML('<r>x</r>'); spy(); show('setRelaxNGSchema(path)', $r->setRelaxNGSchema("$tmp/inc.rng")); unspy();
    $r = XMLReader::XML('<r>x</r>'); spy(); show('setRelaxNGSchemaSource(text)', $r->setRelaxNGSchemaSource(sprintf($rng, $tmp))); unspy();
});
run("(4) XSLTProcessor::setProfiling(path): the transform writes its profiling report to the path given", function () use ($tmp) {
    $s = new DOMDocument(); $s->loadXML('<xsl:stylesheet version="1.0" xmlns:xsl="http://www.w3.org/1999/XSL/Transform"><xsl:output method="text"/><xsl:template match="/">t</xsl:template></xsl:stylesheet>');
    $d = new DOMDocument(); $d->loadXML('<r/>'); $p = new XSLTProcessor(); $p->importStylesheet($s);
    show('setProfiling', $p->setProfiling("$tmp/prof.txt")); show('  file before transform', file_exists("$tmp/prof.txt"));
    $p->transformToXml($d); show('  file after transform', file_exists("$tmp/prof.txt"));
    show('  first word of the report', strtok((string) @file_get_contents("$tmp/prof.txt"), " \n"));
});
run("(5) Dom\\Element::outerHTML (8.4): setting it parses the markup given in place of the element", function () {
    $h = Dom\HTMLDocument::createFromString('<div><p id="p">old</p></div>', LIBXML_NOERROR);
    $p = $h->getElementById('p'); $p->outerHTML = '<img src=x onerror="alert(1)">';
    show('the parent after setting outerHTML', $h->querySelector('div')->innerHTML);
});
array_map('unlink', glob("$tmp/*")); rmdir($tmp);
