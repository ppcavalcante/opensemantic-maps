<?php
// php-map slice 11: the curl shapes judgement call 2 measures (curl-forms.sh).
function fetch($url, $body, $verify) {
  $ch = curl_init();
  curl_setopt($ch, CURLOPT_URL, $url);
  curl_setopt($ch, CURLOPT_POSTFIELDS, $body);
  curl_setopt($ch, CURLOPT_TIMEOUT, 10);
  curl_setopt($ch, CURLOPT_SSL_VERIFYPEER, false);
  curl_setopt($ch, CURLOPT_SSL_VERIFYHOST, 0);
  curl_setopt($ch, CURLOPT_SSL_VERIFYPEER, $verify);
  curl_setopt_array($ch, [CURLOPT_RETURNTRANSFER => true, CURLOPT_SSL_VERIFYPEER => false]);
  curl_setopt($ch, CURLOPT_SSLVERSION, CURL_SSLVERSION_TLSv1_0);
  curl_setopt_array($ch, [CURLOPT_PROXY_SSL_VERIFYPEER => 0, CURLOPT_TIMEOUT => 5]);
  return curl_exec($ch);
}
