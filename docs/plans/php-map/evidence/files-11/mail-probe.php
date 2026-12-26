<?php
// php-map slice 11: what mail() and mb_send_mail() hand the mail program on PHP 8.5.12.
// Usage, from an empty scratch directory D (the recorder writes D/mail.log, and a `touch` that
// ran would create D/PWNED):
//   MAIL_PROBE_LOG=D/mail.log $PHP_BIN -n \
//     -d sendmail_path='<abs path>/mail-recorder.sh "two words"' mail-probe.php D
// No network: sendmail_path is the recorder, which only appends to D/mail.log.
// PHP's ini parser drops the double quotes, so the recorder sees `two` and `words`; whether a
// shell runs sendmail_path is mail-shell.sh's measurement.
$dir = $argv[1];
$log = "$dir/mail.log";
$cases = [
    'plain'              => ['a@example.invalid', 'S', 'B', 'X-A: 1', ''],
    'params -f -X -oQ'   => ['a@example.invalid', 'S', 'B', '', '-fme@example.invalid -X/var/x.log -oQ/var/q'],
    'params ; touch'     => ['a@example.invalid', 'S', 'B', '', "-fme@example.invalid ; touch $dir/PWNED"],
    'params $(…) |'      => ['a@example.invalid', 'S', 'B', '', '-f$(id) | cat'],
    'headers CR LF Bcc'  => ['a@example.invalid', 'S', 'B', "X-A: 1\r\nBcc: b@example.invalid", ''],
    'subject CR LF Bcc'  => ['a@example.invalid', "S\r\nBcc: b@example.invalid", 'B', '', ''],
    'to CR LF Bcc'       => ["a@example.invalid\r\nBcc: b@example.invalid", 'S', 'B', '', ''],
];
foreach ($cases as $name => [$to, $subject, $body, $headers, $params]) {
    @unlink($log);
    try {
        $r = mail($to, $subject, $body, $headers, $params);
        $res = var_export($r, true);
    } catch (Throwable $e) {
        $res = get_class($e) . ': ' . $e->getMessage();
    }
    echo "== $name: mail() returned $res\n";
    $rec = is_file($log) ? file_get_contents($log) : "(the recorder did not run)\n";
    echo str_replace([$dir, __DIR__], ['<D>', '<files-11>'], $rec);
}
@unlink($log);
echo "== mb_send_mail params -f -X: mb_send_mail() returned ", var_export(mb_send_mail('a@example.invalid', 'S', 'B', "X-A: 1\r\nBcc: b@example.invalid", '-fme@example.invalid -X/var/x.log'), true), "\n";
echo str_replace([$dir, __DIR__], ['<D>', '<files-11>'], is_file($log) ? file_get_contents($log) : "(the recorder did not run)\n");
echo "PWNED exists: ", var_export(file_exists("$dir/PWNED"), true), "\n";
