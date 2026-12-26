<?php
// php-map slice 12: what dba's calls do on the pinned PHP 8.5.12, in a fresh temporary directory
// (removed at the end; printed as <tmp>). No network.
// Usage: $PHP_BIN -n dba-probe.php   (dba-probe.out holds its output)
error_reporting(E_ALL);
set_error_handler(function ($no, $msg) { echo "  warning: ", str_replace($GLOBALS['tmp'], '<tmp>', $msg), "\n"; return true; });
$tmp = sys_get_temp_dir() . '/dba-probe-' . getmypid();
mkdir($tmp);
$tmp = realpath($tmp);
function run($label, $f) { echo $label, "\n"; try { $f(); } catch (Throwable $e) { echo "  ", get_class($e), ": ", str_replace($GLOBALS['tmp'], '<tmp>', $e->getMessage()), "\n"; } }

run("(1) the handlers this build has", function () { echo "  ", implode(' ', dba_handlers()), "\n"; });
run("(2) dba_open(path, 'c') creates the file; insert, fetch, firstkey and nextkey read the stored keys and values", function () use ($tmp) {
    $h = 'flatfile';
    echo "  handler $h; exists before: ", var_export(file_exists("$tmp/a.db"), true), "\n";
    $d = dba_open("$tmp/a.db", 'c', $h);
    echo "  exists after: ", var_export(file_exists("$tmp/a.db"), true), "; ", get_debug_type($d), "\n";
    dba_insert('k1', 'stored one', $d); dba_replace('k2', 'stored two', $d);
    echo "  fetch k1: ", dba_fetch('k1', $d), "\n";
    for ($k = dba_firstkey($d); $k !== false; $k = dba_nextkey($d)) { echo "  key: $k\n"; }
    dba_close($d);
    echo "  file content holds the values: ", var_export(str_contains(file_get_contents("$tmp/a.db"), 'stored one'), true), "\n";
});
run("(3) the inifile handler opens any ini file read-only, keys as [section]name", function () use ($tmp) {
    file_put_contents("$tmp/app.ini", "[db]\npassword=hunter2\n");
    $d = dba_open("$tmp/app.ini", 'r', 'inifile');
    echo "  [db]password: ", dba_fetch('[db]password', $d), "\n";
    dba_close($d);
});
run("(4) dba_key_split splits an inifile key", function () { echo "  ", json_encode(dba_key_split('[db]password')), "\n"; });
run("(5) dba_list lists this request's open handles by path", function () use ($tmp) {
    $d = dba_open("$tmp/b.db", 'c', 'flatfile');
    echo "  ", str_replace($GLOBALS['tmp'], '<tmp>', json_encode(dba_list(), JSON_UNESCAPED_SLASHES)), "\n";
    dba_close($d);
});
run("(6) dba_insert writes the value to the file before close; dba_delete then removes the key from what the file returns", function () use ($tmp) {
    $d = dba_open("$tmp/c.db", 'c', 'flatfile');
    dba_insert('k1', 'stored one', $d); dba_insert('k2', 'stored two', $d);
    dba_sync($d);
    echo "  after insert, before close, the file holds k1's value: ", var_export(str_contains(file_get_contents("$tmp/c.db"), 'stored one'), true), "\n";
    dba_delete('k1', $d);
    dba_close($d);
    $d = dba_open("$tmp/c.db", 'r', 'flatfile');
    echo "  reopened, fetch k1: ", var_export(dba_fetch('k1', $d), true), "; fetch k2: ", var_export(dba_fetch('k2', $d), true), "\n";
    dba_close($d);
    echo "  after delete, the file holds k1's value: ", var_export(str_contains(file_get_contents("$tmp/c.db"), 'stored one'), true), "; k2's: ", var_export(str_contains(file_get_contents("$tmp/c.db"), 'stored two'), true), "\n";
});
foreach (new RecursiveIteratorIterator(new RecursiveDirectoryIterator($tmp, FilesystemIterator::SKIP_DOTS), RecursiveIteratorIterator::CHILD_FIRST) as $f) { $f->isDir() ? rmdir($f) : unlink($f); }
rmdir($tmp);
echo "done\n";
