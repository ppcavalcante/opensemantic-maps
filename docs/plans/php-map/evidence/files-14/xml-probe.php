<?php
// php-map slice 14: what each XML loader of the pinned PHP 8.5.12 (libxml2 2.9.13 for DOMDocument,
// SimpleXML, XMLReader, xml and xsl; lexbor for Dom\HTMLDocument) does with an external entity, an
// external DTD, XInclude, a schema's import and a network URL, by default and with LIBXML_NOENT,
// LIBXML_DTDLOAD and LIBXML_XINCLUDE; and what libxml_set_external_entity_loader,
// libxml_disable_entity_loader, libxml_set_streams_context and libxml_use_internal_errors change.
// Files are made in a fresh temporary directory under sys_get_temp_dir() (run with TMPDIR set to a
// scratch directory; removed at the end; printed as <tmp>). The only network URL is
// http://127.0.0.1:9/, a closed localhost port: an attempt shows as "Connection refused".
// Usage: TMPDIR=<scratch> $PHP_BIN -n xml-probe.php   (xml-probe.out holds its output)
error_reporting(E_ALL);
$tmp = sys_get_temp_dir() . '/xml-probe-' . getmypid();
mkdir($tmp);
$tmp = realpath($tmp);
function scrub($s) { return str_replace([$GLOBALS['tmp'], __DIR__], ['<tmp>', '<dir>'], (string) $s); }
set_error_handler(function ($no, $msg) { echo "    warning: ", scrub(trim($msg)), "\n"; return true; });
function run($label, $f) { echo $label, "\n"; try { $f(); } catch (Throwable $e) { echo "    ", get_class($e), ": ", scrub($e->getMessage()), "\n"; } }
function show($what, $v) { echo "    $what: ", is_object($v) ? get_class($v) : scrub(str_replace("\n", ' ', var_export($v, true))), "\n"; }
function errs() { $o = []; foreach (libxml_get_errors() as $e) { $o[] = trim($e->message); } libxml_clear_errors(); return $o ? ' [libxml: ' . scrub(implode(' | ', array_unique($o))) . ']' : ''; }
libxml_use_internal_errors(true);

file_put_contents("$tmp/secret.txt", "SECRET-FILE");
file_put_contents("$tmp/ext.dtd", '<!ENTITY dtdent "FROM-EXTERNAL-DTD"><!ATTLIST r a CDATA "DEFAULT-ATTR-FROM-DTD">');
file_put_contents("$tmp/inc.xml", '<inc>INCLUDED-FILE</inc>');
$doc = [
    'entity' => "<?xml version=\"1.0\"?><!DOCTYPE r [<!ENTITY x SYSTEM \"file://$tmp/secret.txt\">]><r>[&x;]</r>",
    'dtd' => "<?xml version=\"1.0\"?><!DOCTYPE r SYSTEM \"file://$tmp/ext.dtd\"><r>[&dtdent;]</r>",
    'xinclude' => "<?xml version=\"1.0\"?><r xmlns:xi=\"http://www.w3.org/2001/XInclude\">[<xi:include href=\"file://$tmp/inc.xml\"/>]</r>",
    'net' => "<?xml version=\"1.0\"?><!DOCTYPE r [<!ENTITY x SYSTEM \"http://127.0.0.1:9/ent\">]><r>[&x;]</r>",
    'internal' => "<?xml version=\"1.0\"?><!DOCTYPE r [<!ENTITY a \"AAAA\"><!ENTITY b \"&a;&a;&a;&a;\">]><r>[&b;]</r>",
];
foreach ($doc as $k => $v) { file_put_contents("$tmp/$k.xml", $v); }
$flags = ['default' => 0, 'LIBXML_NOENT' => LIBXML_NOENT, 'LIBXML_DTDLOAD' => LIBXML_DTDLOAD,
          'LIBXML_DTDLOAD|LIBXML_NOENT' => LIBXML_DTDLOAD | LIBXML_NOENT, 'LIBXML_XINCLUDE' => LIBXML_XINCLUDE];

// each loader: given the document text, its path and the flags, the text the program can read
$loaders = [
    'DOMDocument::loadXML' => function ($text, $path, $fl) { $d = new DOMDocument(); $ok = $d->loadXML($text, $fl); return $ok ? $d->documentElement->textContent . ' a=' . $d->documentElement->getAttribute('a') : 'false'; },
    'DOMDocument::load' => function ($text, $path, $fl) { $d = new DOMDocument(); $ok = $d->load($path, $fl); return $ok ? $d->documentElement->textContent . ' a=' . $d->documentElement->getAttribute('a') : 'false'; },
    'simplexml_load_string' => function ($text, $path, $fl) { $x = simplexml_load_string($text, 'SimpleXMLElement', $fl); return $x === false ? 'false' : (string) $x . ' a=' . $x['a']; },
    'simplexml_load_file' => function ($text, $path, $fl) { $x = simplexml_load_file($path, 'SimpleXMLElement', $fl); return $x === false ? 'false' : (string) $x . ' a=' . $x['a']; },
    'new SimpleXMLElement(text)' => function ($text, $path, $fl) { $x = new SimpleXMLElement($text, $fl); return (string) $x . ' a=' . $x['a']; },
    'new SimpleXMLElement(path, dataIsURL true)' => function ($text, $path, $fl) { $x = new SimpleXMLElement($path, $fl, true); return (string) $x . ' a=' . $x['a']; },
    'XMLReader::XML + read' => function ($text, $path, $fl) { $r = new XMLReader(); $r->XML($text, null, $fl); return rd($r); },
    'XMLReader::open + read' => function ($text, $path, $fl) { $r = new XMLReader(); $r->open($path, null, $fl); return rd($r); },
    'xml_parse' => function ($text, $path, $fl) { return xp($text, false); },
    'xml_parse_into_struct' => function ($text, $path, $fl) { return xp($text, true); },
    'Dom\XMLDocument::createFromString' => function ($text, $path, $fl) { $d = Dom\XMLDocument::createFromString($text, $fl); return $d->documentElement->textContent . ' a=' . $d->documentElement->getAttribute('a'); },
    'Dom\XMLDocument::createFromFile' => function ($text, $path, $fl) { $d = Dom\XMLDocument::createFromFile($path, $fl); return $d->documentElement->textContent . ' a=' . $d->documentElement->getAttribute('a'); },
];
function rd($r) { $t = ''; while (@$r->read()) { if ($r->nodeType === XMLReader::TEXT || $r->nodeType === XMLReader::CDATA) { $t .= $r->value; } if ($r->nodeType === XMLReader::ELEMENT && $r->name === 'r') { $t .= 'a=' . $r->getAttribute('a') . ' '; } } return $t; }
function xp($text, $struct) {
    $p = xml_parser_create(); $t = '';
    if ($struct) { xml_parse_into_struct($p, $text, $vals); foreach ($vals as $v) { $t .= ($v['value'] ?? ''); } return $t; }
    xml_set_character_data_handler($p, function ($p, $d) use (&$t) { $t .= $d; });
    xml_parse($p, $text, true); return $t;
}

run("(1) each loader x each document x the flags: the text read ('[]' empty, '[SECRET-FILE]' the file entity substituted, '[FROM-EXTERNAL-DTD]' the DTD loaded, '[INCLUDED-FILE]' XInclude done), with libxml's errors", function () use ($loaders, $doc, $flags, $tmp) {
    foreach ($loaders as $ln => $load) {
        echo "  $ln\n";
        foreach (['entity', 'dtd', 'xinclude', 'net', 'internal'] as $dk) {
            foreach ($flags as $fn => $fl) {
                if ($dk === 'xinclude' && !in_array($fn, ['default', 'LIBXML_XINCLUDE'], true)) { continue; }
                if ($dk !== 'xinclude' && $fn === 'LIBXML_XINCLUDE') { continue; }
                if (in_array($ln, ['xml_parse', 'xml_parse_into_struct'], true) && $fn !== 'default') { continue; }  // no flags argument
                try { $out = $load($doc[$dk], "$tmp/$dk.xml", $fl); } catch (Throwable $e) { $out = get_class($e) . ': ' . $e->getMessage(); }
                echo "    $dk, $fn: ", scrub(trim(preg_replace('/\s+/', ' ', $out))), errs(), "\n";
            }
        }
    }
});
run("(2) DOMDocument::xinclude() after a default loadXML: the include is done; XInclude has no flag to keep it off but not calling it", function () use ($doc) {
    $d = new DOMDocument(); $d->loadXML($doc['xinclude']); show('before', $d->documentElement->textContent);
    show('xinclude() returns', $d->xinclude()); show('after', $d->documentElement->textContent);
    $x = Dom\XMLDocument::createFromString($doc['xinclude']); show('Dom\XMLDocument::xinclude() returns', $x->xinclude()); show('after', $x->documentElement->textContent);
});
run("(3) schemaValidate and relaxNGValidate open the schema path; a schema's xs:include is opened too; validate() of a default-loaded document naming ext.dtd, which declares no element r, fails on that (schema-probe.out (2) traces validate() loading the DOCTYPE's external DTD)", function () use ($tmp) {
    file_put_contents("$tmp/inc.xsd", '<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema"><xs:element name="r" type="xs:string"/></xs:schema>');
    file_put_contents("$tmp/main.xsd", "<xs:schema xmlns:xs=\"http://www.w3.org/2001/XMLSchema\"><xs:include schemaLocation=\"file://$tmp/inc.xsd\"/></xs:schema>");
    file_put_contents("$tmp/net.xsd", '<xs:schema xmlns:xs="http://www.w3.org/2001/XMLSchema"><xs:include schemaLocation="http://127.0.0.1:9/inc.xsd"/></xs:schema>');
    file_put_contents("$tmp/s.rng", '<element name="r" xmlns="http://relaxng.org/ns/structure/1.0"><text/></element>');
    $d = new DOMDocument(); $d->loadXML('<r>x</r>');
    show('schemaValidate(main.xsd, which includes inc.xsd)', $d->schemaValidate("$tmp/main.xsd")); echo "   ", errs(), "\n";
    show('schemaValidateSource(net.xsd text, including http://127.0.0.1:9/)', $d->schemaValidateSource(file_get_contents("$tmp/net.xsd"))); echo "   ", errs(), "\n";
    show('schemaValidate(missing path)', $d->schemaValidate("$tmp/none.xsd")); echo "   ", errs(), "\n";
    show('relaxNGValidate(s.rng)', $d->relaxNGValidate("$tmp/s.rng")); echo "   ", errs(), "\n";
    show('schemaValidate(data:// URL)', $d->schemaValidate('data://text/plain,' . rawurlencode(file_get_contents("$tmp/inc.xsd")))); echo "   ", errs(), "\n";
    $v = new DOMDocument(); $v->loadXML(file_get_contents("$tmp/dtd.xml"));
    show('validate() after a default load of a document naming an external DTD', $v->validate()); echo "   ", errs(), "\n";
});
run("(4) libxml_set_external_entity_loader: the callback receives every external load libxml makes (entity, DTD, XInclude, schema include) and decides what is opened; returning null refuses it", function () use ($doc, $tmp) {
    $seen = [];
    libxml_set_external_entity_loader(function ($public, $system, $ctx) use (&$seen) { $seen[] = scrub($system); return null; });
    show('libxml_get_external_entity_loader is the callback', is_callable(libxml_get_external_entity_loader()));
    foreach (['entity' => 0, 'dtd' => LIBXML_DTDLOAD, 'xinclude' => LIBXML_XINCLUDE] as $dk => $fl) {
        $seen = []; $d = new DOMDocument(); $d->loadXML($doc[$dk], $fl | LIBXML_NOENT); errs();
        show("$dk with LIBXML_NOENT, loader returning null: calls", $seen); show('  text', $d->documentElement ? $d->documentElement->textContent : null);
    }
    $seen = []; $d = new DOMDocument(); $d->loadXML($doc['xinclude']); $d->xinclude(); errs(); show('xinclude() after a default load: loader calls', $seen);
    $seen = []; $d = new DOMDocument(); $d->loadXML($doc['entity']); errs(); show('entity with no flag: loader calls', $seen);
    $seen = []; $d = new DOMDocument(); $d->load("$tmp/internal.xml"); errs(); show('DOMDocument::load(path) goes through the loader too: calls', $seen);
    $seen = []; $d = new DOMDocument(); $d->loadXML('<r>x</r>'); $d->schemaValidate("$tmp/main.xsd"); errs(); show('schemaValidate: calls', $seen);
    libxml_set_external_entity_loader(function ($public, $system, $ctx) use ($tmp) { return "$tmp/secret.txt"; });
    $d = new DOMDocument(); $d->loadXML("<!DOCTYPE r [<!ENTITY x SYSTEM \"http://127.0.0.1:9/any\">]><r>[&x;]</r>", LIBXML_NOENT); errs();
    show('a loader returning a local path for an http:// entity: text', $d->documentElement->textContent);
    libxml_set_external_entity_loader(null);
    show('after resetting with null, the getter', libxml_get_external_entity_loader());
});
run("(5) libxml_disable_entity_loader on 8.5.12: deprecated since 8.0; given true, it still refuses the external load LIBXML_NOENT would make", function () use ($doc) {
    show('function_exists', function_exists('libxml_disable_entity_loader'));
    show('libxml_disable_entity_loader(true) returns', libxml_disable_entity_loader(true));
    $d = new DOMDocument(); $d->loadXML($doc['entity'], LIBXML_NOENT); show('entity with LIBXML_NOENT after it: text', $d->documentElement ? $d->documentElement->textContent : null); echo "   ", errs(), "\n";
    libxml_disable_entity_loader(false);
});
run("(6) libxml_set_streams_context: the context is used for the loads that follow (here its http header option, on the closed port, shows only as the same refused connection)", function () use ($doc) {
    $c = stream_context_create(['http' => ['header' => 'X-Probe: 1', 'timeout' => 1]]);
    show('libxml_set_streams_context returns', libxml_set_streams_context($c));
    $d = new DOMDocument(); $d->loadXML($doc['net'], LIBXML_NOENT); echo "   ", errs(), "\n";
});
run("(7) libxml_use_internal_errors(true) keeps parse errors from the output and in libxml_get_errors; false sends them as warnings", function () {
    libxml_use_internal_errors(false);
    $d = new DOMDocument(); $d->loadXML('<r><x></r>');
    show('libxml_use_internal_errors(true) returns the previous setting', libxml_use_internal_errors(true));
    $d->loadXML('<r><x></r>'); show('then the errors are kept', count(libxml_get_errors())); $e = libxml_get_last_error(); show('libxml_get_last_error', $e); show('  its fields', [$e->level, $e->code, $e->line, $e->column, trim($e->message)]); libxml_clear_errors();
});
run("(8) the HTML loaders: DOMDocument::loadHTML expands no entity from an external DTD, reads no file; loadHTMLFile opens the path given; Dom\HTMLDocument (lexbor) the same", function () use ($tmp) {
    file_put_contents("$tmp/p.html", '<!DOCTYPE html><p>HTML-FILE</p>');
    $h = "<!DOCTYPE html SYSTEM \"file://$tmp/ext.dtd\"><p>[&dtdent;]</p>";
    $d = new DOMDocument(); $d->loadHTML($h, LIBXML_NOENT | LIBXML_DTDLOAD); show('loadHTML with an external DTD and LIBXML_NOENT|LIBXML_DTDLOAD', $d->textContent); errs();
    $d = new DOMDocument(); $d->loadHTMLFile("$tmp/p.html"); show('loadHTMLFile(path)', $d->textContent); errs();
    $d = new DOMDocument(); show('loadHTMLFile(php://filter URL)', $d->loadHTMLFile("php://filter/read=string.toupper/resource=$tmp/p.html") ? $d->textContent : false); errs();
    $x = Dom\HTMLDocument::createFromString($h); show('Dom\HTMLDocument::createFromString', $x->documentElement->textContent);
    $x = Dom\HTMLDocument::createFromFile("$tmp/p.html"); show('Dom\HTMLDocument::createFromFile(path)', $x->documentElement->textContent);
    $d = new DOMDocument(); $d->loadHTML('<p onclick="x()">a<script>s()</script></p>'); show('loadHTML keeps scripts and handlers in the tree', $d->saveHTML()); errs();
});
run("(9) the path loaders open their argument through PHP's stream layer: a php://filter URL is read; libxml percent-encodes a data:// URL's comma, so DOMDocument::load refuses it while XMLReader::open reads it; an http:// URL is fetched", function () use ($tmp) {
    $f = "php://filter/read=string.toupper/resource=$tmp/inc.xml";
    $steps = [
        'DOMDocument::load(php://filter)' => function () use ($f) { $d = new DOMDocument(); return $d->load($f) ? $d->textContent : false; },
        'DOMDocument::load(data://)' => function () { $d = new DOMDocument(); return $d->load('data://text/plain,<r>DATA</r>') ? $d->textContent : false; },
        'simplexml_load_file(php://filter)' => function () use ($f) { return (string) simplexml_load_file($f); },
        'XMLReader::open(data://)' => function () { $r = new XMLReader(); return $r->open('data://text/plain,<r>DATA</r>') ? rd($r) : false; },
        'Dom\XMLDocument::createFromFile(php://filter)' => function () use ($f) { return Dom\XMLDocument::createFromFile($f)->documentElement->textContent; },
        'DOMDocument::load(http://127.0.0.1:9/doc.xml)' => function () { $d = new DOMDocument(); return $d->load('http://127.0.0.1:9/doc.xml'); },
        'simplexml_load_file(http://127.0.0.1:9/doc.xml)' => function () { return simplexml_load_file('http://127.0.0.1:9/doc.xml'); },
    ];
    foreach ($steps as $k => $g) { try { show($k, $g()); } catch (Throwable $e) { echo "    $k: ", get_class($e), ": ", scrub($e->getMessage()), "\n"; } echo "   ", errs(), "\n"; }
});
run("(10) an internal entity's amplified expansion (1000 bytes x 10^6): libxml refuses it as a loop, with and without LIBXML_NOENT", function () {
    $x = '<!DOCTYPE r [<!ENTITY a "' . str_repeat('A', 1000) . '">'; $prev = 'a';
    for ($i = 0; $i < 6; $i++) { $x .= "<!ENTITY e$i \"" . str_repeat("&$prev;", 10) . "\">"; $prev = "e$i"; }
    $x .= "]><r>&$prev;</r>";
    $d = new DOMDocument(); $ok = $d->loadXML($x, LIBXML_NOENT); show('1000 x 10^6 bytes with LIBXML_NOENT: loaded', $ok); echo "   ", errs(), "\n";
    $d = new DOMDocument(); $ok = $d->loadXML($x); show('the same with no flag: loaded, length of text', $ok ? strlen($d->textContent) : $ok); echo "   ", errs(), "\n";
});
run("(11) XMLReader::setParserProperty(XMLReader::SUBST_ENTITIES) and LOADDTD are the reader's NOENT and DTDLOAD", function () use ($doc, $tmp) {
    $r = new XMLReader(); $r->open("$tmp/entity.xml"); $r->setParserProperty(XMLReader::SUBST_ENTITIES, true); show('entity with SUBST_ENTITIES', rd($r)); errs();
    $r = new XMLReader(); $r->open("$tmp/dtd.xml"); $r->setParserProperty(XMLReader::LOADDTD, true); $r->setParserProperty(XMLReader::SUBST_ENTITIES, true); show('dtd with LOADDTD and SUBST_ENTITIES', rd($r)); errs();
    $r = XMLReader::fromString($doc['entity'], null, LIBXML_NOENT); show('XMLReader::fromString(entity, LIBXML_NOENT)', rd($r)); errs();
    $r = XMLReader::fromUri("$tmp/entity.xml", null, LIBXML_NOENT); show('XMLReader::fromUri(path, LIBXML_NOENT)', rd($r)); errs();
});
run("(12) xml_set_external_entity_ref_handler: the xml extension hands an external entity's system id to the handler and loads nothing itself", function () use ($doc) {
    $p = xml_parser_create(); $got = [];
    xml_set_external_entity_ref_handler($p, function ($p, $names, $base, $system, $public) use (&$got) { $got[] = scrub($system); return true; });
    $t = ''; xml_set_character_data_handler($p, function ($p, $d) use (&$t) { $t .= $d; });
    xml_parse($p, $doc['entity'], true); show('handler got', $got); show('text', $t);
    $p = xml_parser_create(); show('xml_parser_set_option(XML_OPTION_CASE_FOLDING, 0)', xml_parser_set_option($p, XML_OPTION_CASE_FOLDING, 0));
    show('xml_parser_free on 8.5', function_exists('xml_parser_free'));
});
array_map('unlink', glob("$tmp/*")); rmdir($tmp);
