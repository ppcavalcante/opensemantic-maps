<?php
// Hand-written (php-map slice 9): group 9's propagators: the string formatters, the dumps'
// return=true form (judgement call 3), and the entity decoders. Slice 10 added group 10's:
// the decompressors with and without a length bound, and a stream copy (judgement call 11).
// Slice 11 added group 11's: the URL decoders, base64 from IMAP, and the 8.5 URI classes'
// parsing with a base and resolution, through `new`, the static parse and a typed parameter,
// but not an untyped receiver (judgement call 11). Slice 12 added group 12's bytea decoder
// (judgement call 4).
function line($user, $n) {
  // ruleid: poi-php-propagator-format--standard-sprintf
  $s = sprintf('%s has %d items', $user, $n);
  // ruleid: poi-php-propagator-format--standard-vsprintf
  $t = vsprintf('%s/%s', [$user, $n]);
  // ruleid: poi-php-propagator-format--standard-print__r
  $u = print_r($user, true);
  // ruleid: poi-php-propagator-format--standard-var__export
  $w = var_export($user, true);
  // ruleid: poi-php-propagator-copy--standard-html__entity__decode
  $x = html_entity_decode($user);
  // ruleid: poi-php-propagator-copy--standard-htmlspecialchars__decode
  $y = htmlspecialchars_decode($user);
  return [$s, $t, $u, $w, $x, $y];
}

function inflate($blob, $in, $out) {
  // ruleid: poi-php-propagator-copy--zlib-gzuncompress
  $raw = gzuncompress($blob);
  // ruleid: poi-php-propagator-copy--zlib-gzinflate
  $raw2 = gzinflate($blob, 1048576);
  // ruleid: poi-php-propagator-copy--standard-stream__copy__to__stream
  stream_copy_to_stream($in, $out);
  return [$raw, $raw2];
}

function url_parts($q, $seg, $ch, $b64, $input, $base, Uri\WhatWg\Url $typed, $other) {
  // ruleid: poi-php-propagator-copy--standard-urldecode
  $a = urldecode($q);
  // ruleid: poi-php-propagator-copy--standard-rawurldecode
  $b = rawurldecode($seg);
  // ruleid: poi-php-propagator-copy--curl-curl__unescape
  $c = curl_unescape($ch, $q);
  // ruleid: poi-php-propagator-copy--imap-imap__base64
  $d = imap_base64($b64);
  // ruleid: poi-php-propagator-concat--uri-Uri_x5c_WhatWg_x5c_Url
  $u = new \Uri\WhatWg\Url($input, $base);
  // ruleid: poi-php-propagator-concat--uri-Uri_x5c_WhatWg_x5c_Url-resolve
  $r = $typed->resolve($input);
  // ruleid: poi-php-propagator-concat--uri-Uri_x5c_Rfc3986_x5c_Uri-parse
  $p = \Uri\Rfc3986\Uri::parse($input);
  // ok: poi-php-propagator-concat--uri-Uri_x5c_WhatWg_x5c_Url-resolve
  $o = $other->resolve($input);
  return [$a, $b, $c, $d, $u, $r, $p, $o];
}

function bytea_value($raw) {
  // ruleid: poi-php-propagator-copy--pgsql-pg__unescape__bytea
  return pg_unescape_bytea($raw);
}

// php-map slice 13: sodium's decoders undo hex and base64 as the standard ones do.
function sodium_decode($hex, $b64) {
  // ruleid: poi-php-propagator-copy--sodium-sodium__hex2bin
  $a = sodium_hex2bin($hex);
  // ruleid: poi-php-propagator-copy--sodium-sodium__base642bin
  $b = sodium_base642bin($b64, SODIUM_BASE64_VARIANT_ORIGINAL);
  return [$a, $b];
}

// php-map slice 14: the base64, hex and uuencode decoders (judgement call 14), the serializers,
// a document's and a memory writer's text (judgement call 17), and tidy's repair (judgement call 16).
function encode_decode($b64, $hex, $uu, $v, DOMDocument $d, $html, XMLWriter $w) {
  // ruleid: poi-php-propagator-copy--standard-base64__decode
  $a = base64_decode($b64, true);
  // ruleid: poi-php-propagator-copy--standard-hex2bin
  $b = hex2bin($hex);
  // ruleid: poi-php-propagator-copy--standard-convert__uudecode
  $c = convert_uudecode($uu);
  // ruleid: poi-php-propagator-format--standard-serialize
  $e = serialize($v);
  // ruleid: poi-php-propagator-format--json-json__encode
  $f = json_encode($v);
  // ruleid: poi-php-propagator-format--dom-DOMDocument-saveXML
  $g = $d->saveXML();
  // ruleid: poi-php-propagator-format--xmlwriter-XMLWriter-outputMemory
  $h = $w->outputMemory();
  // ruleid: poi-php-propagator-format--tidy-tidy__repair__string
  $i = tidy_repair_string($html);
  return [$a, $b, $c, $e, $f, $g, $h, $i];
}

// php-map slice 15: strval, sscanf, the slash removers (judgement calls 2, 3), the SPL containers'
// serialize (judgement call 11), mb_decode_numericentity and idn_to_utf8 (judgement call 14), and
// MessageFormatter (judgement call 16). Case and trimming carry no point (judgement call 2).
function slice15_propagators($v, $s, ArrayObject $ao, $pattern, $args, $host) {
  // ruleid: poi-php-propagator-format--standard-strval
  $a = strval($v);
  // ruleid: poi-php-propagator-copy--standard-sscanf
  $b = sscanf($s, '%d-%s');
  // ruleid: poi-php-propagator-copy--standard-stripslashes
  $c = stripslashes($s);
  // ruleid: poi-php-propagator-copy--standard-stripcslashes
  $d = stripcslashes($s);
  // ruleid: poi-php-propagator-format--SPL-ArrayObject-serialize
  $e = $ao->serialize();
  // ruleid: poi-php-propagator-copy--mbstring-mb__decode__numericentity
  $f = mb_decode_numericentity($s, [0x0, 0x10ffff, 0, 0x1fffff], 'UTF-8');
  // ruleid: poi-php-propagator-copy--intl-idn__to__utf8
  $g = idn_to_utf8($host);
  // ruleid: poi-php-propagator-format--intl-MessageFormatter-formatMessage
  $h = MessageFormatter::formatMessage('en_US', $pattern, $args);
  $mf = new MessageFormatter('en_US', $pattern);
  // ruleid: poi-php-propagator-format--intl-MessageFormatter-format
  $i = $mf->format($args);
  // ruleid: poi-php-propagator-format--intl-msgfmt__format__message
  $j = msgfmt_format_message('en_US', $pattern, $args);
  // ok: poi-php-propagator-copy--standard-stripslashes
  $k = strtolower($s); // a different name: checks the engine's name matching only, no guard of the copy rule
  return [$a, $b, $c, $d, $e, $f, $g, $h, $i, $j, $k];
}
