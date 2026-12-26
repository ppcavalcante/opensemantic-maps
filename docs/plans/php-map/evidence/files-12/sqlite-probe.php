<?php
// php-map slice 12: what the sqlite3 extension's calls do on the pinned PHP 8.5.12, in a fresh
// temporary directory (removed at the end; printed as <tmp>). No network, no server.
// Usage: $PHP_BIN -n sqlite-probe.php   (sqlite-probe.out holds its output)
error_reporting(E_ALL);
set_error_handler(function ($no, $msg) { echo "  warning: ", str_replace($GLOBALS['tmp'], '<tmp>', $msg), "\n"; return true; });
$tmp = sys_get_temp_dir() . '/sqlite-probe-' . getmypid();
mkdir($tmp);
$tmp = realpath($tmp);   // macOS: the temporary directory is reached through a symbolic link
$t = fn($s) => str_replace($tmp, '<tmp>', (string) $s);
function run($label, $f) { echo $label, "\n"; try { $f(); } catch (Throwable $e) { echo "  ", get_class($e), ": ", str_replace($GLOBALS['tmp'], '<tmp>', $e->getMessage()), "\n"; } }

echo "php ", PHP_VERSION, ", sqlite ", SQLite3::version()['versionString'], "\n";

run("(1) new SQLite3(path) creates the file; SQLITE3_OPEN_READONLY on a missing file refuses", function () use ($tmp) {
    $p = "$tmp/a.db";
    echo "  exists before: ", var_export(file_exists($p), true), "\n";
    $db = new SQLite3($p);
    echo "  exists after: ", var_export(file_exists($p), true), "\n";
    $db->close();
    new SQLite3("$tmp/missing.db", SQLITE3_OPEN_READONLY);
});

$db = new SQLite3("$tmp/b.db");
$db->enableExceptions(true);
run("(2) exec runs every ;-separated statement; query, its result used, runs the first only, and its result unused, every one", function () use ($db) {
    $db->exec("CREATE TABLE t(a); INSERT INTO t VALUES('one'); INSERT INTO t VALUES('two')");
    echo "  rows after exec of three statements: ", $db->querySingle("SELECT count(*) FROM t"), "\n";
    $r = $db->query("INSERT INTO t VALUES('three'); INSERT INTO t VALUES('x')");
    echo "  rows after \$r = query(two inserts): ", $db->querySingle("SELECT count(*) FROM t"), "\n";
    $db->query("INSERT INTO t VALUES('four'); INSERT INTO t VALUES('y')");
    echo "  rows after query(two inserts), result unused: ", $db->querySingle("SELECT count(*) FROM t"), "\n";
    $db->exec("DELETE FROM t WHERE a = 'y'");
});
run("(3) querySingle returns the first column's value, or the whole row with entireRow true", function () use ($db) {
    echo "  ", var_export($db->querySingle("SELECT a FROM t ORDER BY rowid"), true), " ", json_encode($db->querySingle("SELECT a, rowid FROM t ORDER BY rowid", true)), "\n";
});
run("(4) prepare, bind and execute; getSQL(true) with the bound value; new SQLite3Stmt and new SQLite3Result", function () use ($db) {
    $s = $db->prepare("SELECT a FROM t WHERE a = :a");
    $s->bindValue(':a', "two' OR '1'='1");
    echo "  getSQL(true): ", $s->getSQL(true), "\n";
    $r = $s->execute();
    echo "  rows for a bound injection string: ", count($r->fetchAll() ?: []), "\n";
    foreach (['SQLite3Stmt', 'SQLite3Result'] as $c) {
        echo "  $c::__construct is ", (new ReflectionMethod($c, '__construct'))->isPrivate() ? 'private' : 'not private', "\n";
    }
    new SQLite3Stmt($db, "SELECT 1");
});
run("(5) escapeString doubles quotes and adds none", function () use ($db) {
    echo "  ", SQLite3::escapeString("it's"), "\n";
});
run("(6) loadExtension under -n (sqlite3.extension_dir unset)", function () use ($db) {
    var_dump($db->loadExtension('probe_ext'));
});
run("(6b) loadExtension with sqlite3.extension_dir set: a missing name, a file inside it, a ../ name of a file outside it, an absolute path (child php)", function () use ($tmp) {
    mkdir("$tmp/ext");
    file_put_contents("$tmp/ext/inside_ext", "not a library");
    file_put_contents("$tmp/outside_ext", "not a library");
    $code = 'set_error_handler(function($n,$m){echo "  warning: ", preg_replace("/ tried: .*/", " tried: (the dyld search list, cut)", $m), "\n"; return true;}); $d = new SQLite3(":memory:");'
          . ' foreach (["probe_ext", "inside_ext", "../outside_ext", "/nonexistent/probe_ext"] as $n) { echo "  $n: "; var_dump($d->loadExtension($n)); }';
    $out = shell_exec(escapeshellarg(PHP_BINARY) . ' -n -d sqlite3.extension_dir=' . escapeshellarg("$tmp/ext") . ' -r ' . escapeshellarg($code) . ' 2>&1');
    echo str_replace($tmp, '<tmp>', $out);
});
run("(7) the SQL function load_extension() is refused", function () use ($db) {
    $db->querySingle("SELECT load_extension('probe_ext')");
});
run("(8) openBlob returns a stream over the cell; fread reads its bytes", function () use ($db) {
    $db->exec("CREATE TABLE b(d BLOB); INSERT INTO b VALUES(zeroblob(4)); UPDATE b SET d = x'41424344'");
    $h = $db->openBlob('b', 'd', 1);
    echo "  ", get_debug_type($h), " ", stream_get_meta_data($h)['stream_type'], " read: ", fread($h, 10), "\n";
});
run("(9) setAuthorizer: a callback returning SQLite3::DENY for a read refuses the query", function () use ($db) {
    $db->setAuthorizer(fn($action, ...$args) => $action === SQLite3::READ ? SQLite3::DENY : SQLite3::OK);
    try { $db->querySingle("SELECT a FROM t"); } finally { $db->setAuthorizer(null); }
});
run("(10) createFunction: SQL text calls the PHP callable by the name given", function () use ($db) {
    $db->createFunction('php_probe', fn($x) => "php saw $x");
    echo "  ", $db->querySingle("SELECT php_probe(a) FROM t ORDER BY rowid"), "\n";
});
run("(11) SQL text opens and creates other database files: ATTACH and VACUUM INTO", function () use ($db, $tmp) {
    $db->exec("ATTACH DATABASE '$tmp/attached.db' AS o; CREATE TABLE o.x(a)");
    echo "  attached.db exists: ", var_export(file_exists("$tmp/attached.db"), true), "\n";
    $db->exec("VACUUM main INTO '$tmp/copy.db'");
    echo "  copy.db exists: ", var_export(file_exists("$tmp/copy.db"), true), "\n";
});
run("(12) backup copies this database into another open connection", function () use ($db, $tmp) {
    $dst = new SQLite3("$tmp/dst.db");
    var_dump($db->backup($dst));
    echo "  rows in the copy: ", $dst->querySingle("SELECT count(*) FROM t"), "\n";
});
run("(13) fetchArray and fetchAll (8.5) return the rows", function () use ($db) {
    $r = $db->query("SELECT a FROM t ORDER BY rowid");
    echo "  fetchArray: ", json_encode($r->fetchArray(SQLITE3_ASSOC)), "\n";
    $r->reset();
    echo "  fetchAll: ", json_encode($r->fetchAll(SQLITE3_NUM)), "\n";
});
$db->close();
foreach (new RecursiveIteratorIterator(new RecursiveDirectoryIterator($tmp, FilesystemIterator::SKIP_DOTS), RecursiveIteratorIterator::CHILD_FIRST) as $f) { $f->isDir() ? rmdir($f) : unlink($f); }
rmdir($tmp);
echo "done\n";
