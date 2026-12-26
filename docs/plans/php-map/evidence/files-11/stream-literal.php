<?php
// php-map slice 11: judgement call 1's shapes (stream-literal.sh).
function fetch($url, $path, $page, $host) {
  $a = file_get_contents('https://example.invalid/feed.xml');
  $b = fopen('http://example.invalid/data.csv', 'r');
  $c = file_get_contents($url);
  $d = file_get_contents('https://docs.example.invalid/' . $page);
  file_put_contents($path, 'https://example.invalid/');
  $e = fsockopen("udp://$host", 53);
  $f = stream_socket_client('tls://example.invalid:443');
  $g = stream_socket_server('tcp://0.0.0.0:8080');
}
