<?php
// php-map slice 12: whether the file-opening database calls of the pinned PHP 8.5.12 go through
// PHP's stream wrappers, tried with compress.zlib:// (a local wrapper, no network) in a fresh
// temporary directory (removed at the end; printed as <tmp>). Group 12 has no `path=` row, so a
// stream literal at these arguments gets no stream point; this measures what that misses.
// Usage: $PHP_BIN -n stream-probe.php   (stream-probe.out holds its output)
error_reporting(E_ALL);
set_error_handler(function ($no, $msg) { echo "  warning: ", str_replace($GLOBALS['tmp'], '<tmp>', $msg), "\n"; return true; });
$tmp = sys_get_temp_dir() . '/stream-probe-' . getmypid();
mkdir($tmp);
$tmp = realpath($tmp);
function run($label, $f) { echo $label, "\n"; try { $f(); } catch (Throwable $e) { echo "  ", get_class($e), ": ", str_replace($GLOBALS['tmp'], '<tmp>', $e->getMessage()), "\n"; } }
function listing($tmp) {
    $l = [];
    foreach (new RecursiveIteratorIterator(new RecursiveDirectoryIterator($tmp, FilesystemIterator::SKIP_DOTS)) as $f) { $l[] = substr($f, strlen($tmp) + 1); }
    sort($l);
    echo "  files now: ", json_encode($l, JSON_UNESCAPED_SLASHES), "\n";
}
run("(1) new SQLite3('compress.zlib://<tmp>/s.db')", function () use ($tmp) { try { new SQLite3("compress.zlib://$tmp/s.db"); } finally { listing($tmp); } });
run("(2) new PDO('sqlite:compress.zlib://<tmp>/p.db')", function () use ($tmp) { try { new PDO("sqlite:compress.zlib://$tmp/p.db"); } finally { listing($tmp); } });
run("(3) dba_open('compress.zlib://<tmp>/d.db', 'c', 'flatfile'): a writable mode", function () use ($tmp) {
    var_dump(dba_open("compress.zlib://$tmp/d.db", 'c', 'flatfile'));
    listing($tmp);
});
run("(4) dba_open('compress.zlib://<tmp>/app.ini.gz', 'r', 'inifile') on a gzip file written first", function () use ($tmp) {
    file_put_contents("$tmp/app.ini.gz", gzencode("[db]\npassword=hunter2\n"));
    $d = dba_open("compress.zlib://$tmp/app.ini.gz", 'r', 'inifile');
    echo "  dba_open gave ", get_debug_type($d), "; [db]password: ", $d ? dba_fetch('[db]password', $d) : '-', "\n";
});
run("(5) new SQLite3('https://example.invalid/h.db') and new PDO('sqlite:https://example.invalid/p.db'), the working directory <tmp>: SQLite takes the URL as a relative path (no wrapper; .invalid never resolves)", function () use ($tmp) {
    chdir($tmp);
    foreach (["new SQLite3" => fn() => new SQLite3("https://example.invalid/h.db"), "new PDO" => fn() => new PDO("sqlite:https://example.invalid/p.db")] as $k => $f) {
        try { $f(); echo "  $k opened\n"; } catch (Throwable $e) { echo "  $k: ", get_class($e), ": ", $e->getMessage(), "\n"; }
        listing($GLOBALS['tmp']);
    }
    mkdir("$tmp/https:/example.invalid", 0777, true);
    try { new SQLite3("https://example.invalid/h.db"); echo "  with <tmp>/https:/example.invalid/ made first, new SQLite3 opened\n"; } catch (Throwable $e) { echo "  ", $e->getMessage(), "\n"; }
    listing($GLOBALS['tmp']);
    chdir('/');
});
foreach (new RecursiveIteratorIterator(new RecursiveDirectoryIterator($tmp, FilesystemIterator::SKIP_DOTS), RecursiveIteratorIterator::CHILD_FIRST) as $f) { $f->isDir() ? rmdir($f) : unlink($f); }
rmdir($tmp);
echo "done\n";
