<?php
// php-map P24, P25 (C24 (3); slice-2 adversarial B4): a fully qualified class name in another letter case
namespace App\Import;
// ruleid: poi-php-sink-deserialize--dom-DOMDocument
function a() { return new \DomDocument(); }
// ruleid: poi-php-sink-deserialize--dom-DOMDocument, poi-php-sink-deserialize--dom-DOMDocument-loadXML
function b(string $x) { $doc = new \domdocument(); $doc->loadXML($x); }
// ruleid: poi-php-sink-deserialize--dom-DOMDocument-loadXML
function c(\DomDocument $doc, string $x) { $doc->loadXML($x); }
// ruleid: poi-php-sink-deserialize--dom-DOMDocument-loadXML
class R { function m(\DomDocument $doc, $x) { $doc->loadXML($x); } }
// ruleid: poi-php-sink-deserialize--dom-DOMDocument-loadXML
function i(?\DomDocument $doc, $x) { $doc->loadXML($x); }
// ruleid: poi-php-source-env--PDO-PDO-getAvailableDrivers
function d() { return \Pdo::getAvailableDrivers(); }
// ruleid: poi-php-sink-sql--PDO-PDO-query
function e($d, $s) { return (new \Pdo($d))->query($s); }
// ruleid: poi-php-sink-sql--PDO-PDO-query
function f($d, $s) { $db = new \pDO($d); return $db->query($s); }
// ruleid: poi-php-source-database--PDO-PDOException-errorInfo
function g() { try { x(); } catch (\PdoException $e) { return $e->errorInfo; } }
// ruleid: poi-php-sink-sql--PDO-PDO-query
class K extends \Pdo { function q($s) { return parent::query($s); } }
// ruleid: poi-php-sink-deserialize--dom-DOMDocument
function h() { return new class extends \DomDocument {}; }
// ok: poi-php-sink-deserialize--dom-DOMDocument-loadXML
function j(\DomDocumentX $doc, $x) { $doc->loadXML($x); }
// ok: poi-php-source-env--PDO-PDO-getAvailableDrivers
function k() { return \Pdox::getAvailableDrivers(); }
// ok: poi-php-sink-deserialize--dom-DOMDocument
function l() { return new \DomDocuments(); }
// ok: poi-php-sink-sql--PDO-PDO-query
function m2($d, $s) { return (new \App\Pdo($d))->query($s); }
// ruleid: poi-php-sink-deserialize--dom-DOMDocument-loadXML
$f = function (\DomDocument $d, $x) { $d->loadXML($x); };
// ruleid: poi-php-sink-deserialize--dom-DOMDocument-loadXML
$g = fn(\DomDocument $d) => $d->loadXML('x');
// ruleid: poi-php-sink-deserialize--dom-DOMDocument-loadXML
function p(\DomDocument|null $d) { $d->loadXML('x'); }
// ruleid: poi-php-sink-sql--PDO-PDO-query
function q10(\Pdo &$d, $s) { return $d->query($s); }
