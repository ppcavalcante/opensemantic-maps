<?php
// php-map slice 14: what XMLWriter, the DOM and SimpleXML serializers, tidy and the DOM's markup
// parsers of fragments do on the pinned PHP 8.5.12: which calls write a file, which return a
// string, what is escaped, and what tidy reads. Files are made in a fresh temporary directory under
// sys_get_temp_dir() (run with TMPDIR set to a scratch directory; removed at the end; printed as
// <tmp>). No network.
// Usage: TMPDIR=<scratch> $PHP_BIN -n writers-probe.php   (writers-probe.out holds its output)
error_reporting(E_ALL);
$tmp = sys_get_temp_dir() . '/writers-probe-' . getmypid();
mkdir($tmp);
$tmp = realpath($tmp);
function scrub($s) { return str_replace([$GLOBALS['tmp'], __DIR__], ['<tmp>', '<dir>'], (string) $s); }
set_error_handler(function ($no, $msg) { echo "    warning: ", scrub(trim($msg)), "\n"; return true; });
function run($label, $f) { echo $label, "\n"; try { $f(); } catch (Throwable $e) { echo "    ", get_class($e), ": ", scrub($e->getMessage()), "\n"; } }
function show($what, $v) { echo "    $what: ", is_object($v) ? get_class($v) : scrub(str_replace("\n", ' ', var_export($v, true))), "\n"; }
function f($p) { return file_exists($p) ? file_get_contents($p) : '(no file)'; }

run("(1) XMLWriter::openUri and xmlwriter_open_uri create the file at once; the content is written at flush; openMemory writes nothing and outputMemory returns the text", function () use ($tmp) {
    $w = new XMLWriter(); show('openUri', $w->openUri("$tmp/w1.xml")); show('  file after openUri', f("$tmp/w1.xml"));
    $w->startDocument(); $w->writeElement('a', '<x>&'); show('  file before flush', f("$tmp/w1.xml"));
    $w->flush(); show('  file after flush', f("$tmp/w1.xml"));
    $x = xmlwriter_open_uri("$tmp/w2.xml"); xmlwriter_write_element($x, 'b', 'c'); xmlwriter_flush($x); show('xmlwriter_open_uri then flush', f("$tmp/w2.xml"));
    $m = new XMLWriter(); $m->openMemory(); $m->writeElement('a', '<x>'); show('openMemory + outputMemory', $m->outputMemory());
    $u = XMLWriter::toUri("$tmp/w3.xml"); $u->writeElement('t', 'u'); $u->flush(); show('XMLWriter::toUri (8.4) then flush', f("$tmp/w3.xml"));
    $s = fopen("$tmp/w4.xml", 'w'); $v = XMLWriter::toStream($s); $v->writeElement('s', 'v'); $v->flush(); show('XMLWriter::toStream on a stream the program opened', f("$tmp/w4.xml"));
    $p = new XMLWriter(); $p->openUri("php://filter/write=string.toupper/resource=$tmp/w5.xml"); $p->writeElement('f', 'g'); $p->flush(); show('openUri(php://filter write URL)', f("$tmp/w5.xml"));
});
run("(2) XMLWriter escapes text and attribute values; writeRaw and writeCdata do not escape markup", function () {
    $m = new XMLWriter(); $m->openMemory(); $m->startElement('a'); $m->writeAttribute('h', '"><script>'); $m->text('<b>&');
    $m->writeRaw('<raw onclick="x()">'); $m->writeCdata('<cdata>'); $m->endElement(); show('output', $m->outputMemory());
});
run("(3) DOMDocument::save and saveHTMLFile write the path given (through PHP's stream layer); saveXML and saveHTML return the text", function () use ($tmp) {
    $d = new DOMDocument(); $d->loadXML('<r><x>1</x></r>');
    show('save bytes', $d->save("$tmp/d1.xml")); show('  file', f("$tmp/d1.xml"));
    show('saveHTMLFile bytes', $d->saveHTMLFile("$tmp/d2.html")); show('  file', f("$tmp/d2.html"));
    show('save(php://filter write URL)', $d->save("php://filter/write=string.toupper/resource=$tmp/d3.xml")); show('  file', f("$tmp/d3.xml"));
    show('saveXML()', $d->saveXML()); show('saveXML(node)', $d->saveXML($d->documentElement->firstChild)); show('saveHTML()', $d->saveHTML());
    show('C14N()', $d->C14N()); show('C14NFile bytes', $d->C14NFile("$tmp/d4.xml")); show('  file', f("$tmp/d4.xml"));
});
run("(4) the Dom\\ documents (8.4): saveXmlFile and saveHtmlFile write the path; saveXml and saveHtml return the text", function () use ($tmp) {
    $x = Dom\XMLDocument::createFromString('<r>1</r>'); show('saveXmlFile bytes', $x->saveXmlFile("$tmp/n1.xml")); show('  file', f("$tmp/n1.xml")); show('saveXml', $x->saveXml());
    $h = Dom\HTMLDocument::createFromString('<p>1</p>', LIBXML_NOERROR); show('saveHtmlFile bytes', $h->saveHtmlFile("$tmp/n2.html")); show('  file', f("$tmp/n2.html")); show('saveHtml', $h->saveHtml());
    show('HTMLDocument::saveXmlFile bytes', $h->saveXmlFile("$tmp/n3.xml"));
});
run("(5) SimpleXMLElement::asXML() returns the text; asXML(path) and saveXML(path) write the path given and return true", function () use ($tmp) {
    $s = simplexml_load_string('<r><x>1</x></r>');
    show('asXML()', $s->asXML()); show('asXML(path)', $s->asXML("$tmp/s1.xml")); show('  file', f("$tmp/s1.xml"));
    show('saveXML(path)', $s->saveXML("$tmp/s2.xml")); show('  file', f("$tmp/s2.xml"));
});
run("(6) the DOM builders: createElement's value becomes text, though an & in it starts an entity reference; createTextNode and setAttribute escape; appendXML parses the XML text given into the fragment", function () {
    $d = new DOMDocument(); $r = $d->appendChild($d->createElement('r'));
    $r->appendChild($d->createElement('a', '<b>'));
    $r->appendChild($d->createElement('a2', 'x &amp; y'));
    $r->appendChild($d->createTextNode('<c>&'));
    $e = $r->appendChild($d->createElement('e')); $e->setAttribute('h', '"><script>');
    $f = $d->createDocumentFragment(); show('appendXML returns', $f->appendXML('<frag onclick="x()">F</frag>')); $r->appendChild($f);
    show('saveXML', $d->saveXML($r));
});
run("(7) Dom\\Element::innerHTML (8.4): setting it parses the markup given into children; reading it serializes them; insertAdjacentHTML (8.5) parses too", function () {
    $h = Dom\HTMLDocument::createFromString('<div id="d"></div>', LIBXML_NOERROR); $div = $h->getElementById('d');
    $div->innerHTML = '<img src=x onerror="alert(1)"><b>B</b>'; show('children after setting innerHTML', $div->childNodes->length);
    show('innerHTML read', $div->innerHTML); show('outerHTML read', $div->outerHTML);
    $div->insertAdjacentHTML(Dom\AdjacentPosition::BeforeEnd, '<i>I</i>'); show('after insertAdjacentHTML', $div->innerHTML);
    $x = Dom\XMLDocument::createFromString('<r/>'); $x->documentElement->innerHTML = '<a>1</a>'; show('XMLDocument innerHTML set', $x->saveXml());
});
run("(8) tidy reads the file given to tidy_parse_file, tidy_repair_file and tidy::parseFile through PHP's stream layer; a config argument that is a string is a path to a config file, read too", function () use ($tmp) {
    file_put_contents("$tmp/t.html", '<p>TIDY-FILE<script>s()</script>');
    file_put_contents("$tmp/t.cfg", "show-body-only: yes\n");
    show('tidy_parse_file', (string) tidy_parse_file("$tmp/t.html"));
    show('tidy_parse_file with the config path', (string) tidy_parse_file("$tmp/t.html", "$tmp/t.cfg"));
    show('tidy_parse_string with the config path', (string) tidy_parse_string('<p>S', "$tmp/t.cfg"));
    show('tidy_parse_string with a missing config path', (string) tidy_parse_string('<p>S', "$tmp/none.cfg"));
    show('tidy_repair_file', tidy_repair_file("$tmp/t.html", ['show-body-only' => true]));
    show('tidy_repair_string keeps the script', tidy_repair_string('<p onclick="x()">R<script>s()</script>', ['show-body-only' => true]));
    $t = new tidy(); show('tidy::parseFile', $t->parseFile("$tmp/t.html")); show('  tidy_get_output', tidy_get_output($t));
    $t2 = new tidy("$tmp/t.html", ['show-body-only' => true]); show('new tidy(path)', (string) $t2);
    show('tidy_parse_file(php://filter URL)', (string) tidy_parse_file("php://filter/read=string.toupper/resource=$tmp/t.html", ['show-body-only' => true]));
    show('tidy::repairString keeps the handler', (new tidy())->repairString('<a href="javascript:x()">j</a>', ['show-body-only' => true]));
    show('tidy body node value', tidy_get_body(tidy_parse_string('<p>N</p>'))->value);
    show('ob_tidyhandler on 8.5.12', function_exists('ob_tidyhandler'));
});
run("(9) fix round 1: the repair functions given a config argument that is a string read it as a config file path, as the parsers do, the string forms included; the markup they return is parsed and re-serialized", function () use ($tmp) {
    file_put_contents("$tmp/r.cfg", "show-body-only: yes\n");
    show('tidy_repair_string with no config', tidy_repair_string('<p>R'));
    show('tidy_repair_string with the config path', tidy_repair_string('<p>R', "$tmp/r.cfg"));
    show('tidy_repair_string with a missing config path', tidy_repair_string('<p>R', "$tmp/none.cfg"));
    show('tidy::repairString with the config path', (new tidy())->repairString('<p>R', "$tmp/r.cfg"));
    file_put_contents("$tmp/r.html", '<p>F');
    show('tidy_repair_file with the config path', tidy_repair_file("$tmp/r.html", "$tmp/r.cfg"));
    show('tidy_repair_string of an unclosed nested table', tidy_repair_string('<table><tr><td><b>x', ['show-body-only' => true]));
});
array_map('unlink', glob("$tmp/*")); rmdir($tmp);
