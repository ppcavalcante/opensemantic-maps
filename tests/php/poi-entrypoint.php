<?php
// Hand-written (php-map slice 8): group 8's entry points: a signal handler and a
// wait for one. Slice 11 added group 11's: the socket listeners and binds, and a SOAP server
// with its registrations, through `new` and a typed parameter but not an untyped receiver
// (judgement calls 5, 7 and 13).
function daemon() {
  // ruleid: poi-php-entrypoint-event--pcntl-pcntl__signal
  pcntl_signal(SIGTERM, function ($sig) { exit(0); });
  register_shutdown_function('cleanup');
  // ruleid: poi-php-entrypoint-event--pcntl-pcntl__sigwaitinfo
  $sig = pcntl_sigwaitinfo([SIGHUP], $info);
  return $sig;
}

function serve($addr, $port, SoapServer $typed, $router, $req) {
  $s = socket_create(AF_INET, SOCK_STREAM, SOL_TCP);
  // ruleid: poi-php-entrypoint-event--sockets-socket__bind
  socket_bind($s, $addr, $port);
  // ruleid: poi-php-entrypoint-event--sockets-socket__listen
  socket_listen($s, 16);
  $peer = socket_accept($s);
  // ruleid: poi-php-entrypoint-event--sockets-socket__create__listen
  $l = socket_create_listen($port);
  // ruleid: poi-php-entrypoint-event--standard-stream__socket__server
  $srv = stream_socket_server('tcp://0.0.0.0:' . $port, $errno, $errstr);
  $conn = stream_socket_accept($srv);
  // ruleid: poi-php-entrypoint-rpc--soap-SoapServer
  $soap = new SoapServer(null, ['uri' => 'urn:svc']);
  // ruleid: poi-php-entrypoint-rpc--soap-SoapServer-setClass
  $soap->setClass('Service');
  // ruleid: poi-php-entrypoint-rpc--soap-SoapServer-addFunction
  $typed->addFunction('ping');
  // ruleid: poi-php-entrypoint-rpc--soap-SoapServer-handle
  $soap->handle();
  // ok: poi-php-entrypoint-rpc--soap-SoapServer-handle
  $router->handle($req);
}

// php-map slice 14: xmlrpc's method registration and dispatch (removed in 8.0; the stub's
// documentation).
function rpc_server($request) {
  $s = xmlrpc_server_create();
  // ruleid: poi-php-entrypoint-rpc--xmlrpc-xmlrpc__server__register__method
  xmlrpc_server_register_method($s, 'ping', 'ping');
  // ruleid: poi-php-entrypoint-rpc--xmlrpc-xmlrpc__server__call__method
  return xmlrpc_server_call_method($s, $request, null);
}
