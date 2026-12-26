<?php
// php-map slice 11, fix round 1: what SOAP decoding builds from a peer's XML (judgement call 17).
// Usage: $PHP_BIN -n soap-probe.php. No network: SoapServer::handle() takes the request as a
// string, and the client is a SoapClient subclass whose __doRequest returns the reply text; the
// WSDL is the local soap-probe.wsdl, whose operation op declares its argument and return
// xsd:string. The classmap names the class Probe for the WSDL type Foo; Other is a class in the
// script that no classmap names. WSDL caching is off. Each case runs in its own `$PHP_BIN -n`
// child (a server fault ends the script); output written inside handle() goes past its buffer.
$cases = [];
foreach (['non-WSDL' => null, 'WSDL' => __DIR__ . '/soap-probe.wsdl'] as $mode => $w) {
    foreach (['ns:Foo', 'ns:Other'] as $type) { $cases[] = ['server', $mode, $w, $type]; }
    foreach (['ns:Foo', 'ns:Other'] as $type) { $cases[] = ['client', $mode, $w, $type]; }
}
$cases[] = ['doctype', 'WSDL', __DIR__ . '/soap-probe.wsdl', ''];
if ($argc < 2) {
    foreach ($cases as $i => [$side, $mode, , $type]) {
        echo "== ($i) ", $side === 'server' ? 'SoapServer::handle, a request whose argument has' : ($side === 'client' ? 'SoapClient::__soapCall, a reply whose return has' : 'SoapClient::__soapCall, a reply with a DOCTYPE'),
            $type ? " xsi:type $type" : '', ", $mode mode\n";
        $p = proc_open([PHP_BINARY, '-n', __FILE__, (string) $i], [1 => ['pipe', 'w'], 2 => ['pipe', 'w']], $pipes);
        $out = stream_get_contents($pipes[1]) . stream_get_contents($pipes[2]);
        echo $out, '  exit ', proc_close($p), "\n";
    }
    exit(0);
}
[$side, $mode, $w, $type] = $cases[(int) $argv[1]];
ini_set('soap.wsdl_cache_enabled', '0');
function say($s) { fwrite(STDOUT, "  $s\n"); }
class Probe {
    public $cmd;
    public function __construct() { say('Probe::__construct ran'); }
    public function __wakeup() { say('Probe::__wakeup ran'); }
    public function __destruct() { say('Probe::__destruct ran, cmd=' . var_export($this->cmd, true)); }
}
class Other { public $cmd; public function __destruct() { say('Other::__destruct ran'); } }
function op($a) { say('op received: ' . (is_object($a) ? get_class($a) : gettype($a)) . ' cmd=' . var_export(is_object($a) ? ($a->cmd ?? null) : $a, true)); return 'ok'; }
$env = fn ($body) => '<?xml version="1.0"?><SOAP-ENV:Envelope xmlns:SOAP-ENV="http://schemas.xmlsoap.org/soap/envelope/"'
    . ' xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns:xsd="http://www.w3.org/2001/XMLSchema" xmlns:ns="urn:x">'
    . "<SOAP-ENV:Body>$body</SOAP-ENV:Body></SOAP-ENV:Envelope>";
$val = fn ($tag, $type) => "<$tag xsi:type=\"$type\"><cmd xsi:type=\"xsd:string\">touch /tmp/x</cmd></$tag>";
$opts = ['classmap' => ['Foo' => 'Probe'], 'cache_wsdl' => WSDL_CACHE_NONE] + ($w ? [] : ['uri' => 'urn:x']);
if ($side === 'server') {
    $s = new SoapServer($w, $opts);
    $s->addFunction('op');
    ob_start(); $s->handle($env('<ns:op>' . $val('a', $type) . '</ns:op>')); $resp = ob_get_clean();
    say('response is a fault: ' . var_export(str_contains($resp, 'Fault>'), true));
    exit(0);
}
$c = new class ($w, $opts + ($w ? [] : ['location' => 'http://127.0.0.1:9/'])) extends SoapClient {
    public $reply;
    public function __doRequest($request, $location, $action, $version, $oneWay = false, ?string $uriParserClass = null): ?string { return $this->reply; }
};
$c->reply = $side === 'client'
    ? $env('<ns:opResponse>' . $val('return', $type) . '</ns:opResponse>')
    : '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY e "boom">]>' . substr($env('<ns:opResponse><return>&e;</return></ns:opResponse>'), 21);
try {
    $r = $c->__soapCall('op', ['x']);
    say('__soapCall returned: ' . (is_object($r) ? get_class($r) : gettype($r)));
    unset($r);
} catch (SoapFault $f) { say('SoapFault: ' . $f->getMessage()); }
