<?php
// php-map slice 12: what PDO's calls do on the pinned PHP 8.5.12, with the pdo_sqlite driver in a
// fresh temporary directory (removed at the end; printed as <tmp>). No network, no server.
// Usage: $PHP_BIN -n pdo-probe.php   (pdo-probe.out holds its output)
error_reporting(E_ALL);
set_error_handler(function ($no, $msg) { echo "  warning: ", str_replace($GLOBALS['tmp'], '<tmp>', $msg), "\n"; return true; });
$tmp = sys_get_temp_dir() . '/pdo-probe-' . getmypid();
mkdir($tmp);
$tmp = realpath($tmp);   // macOS: the temporary directory is reached through a symbolic link
function run($label, $f) { echo $label, "\n"; try { $f(); } catch (Throwable $e) { echo "  ", get_class($e), ": ", str_replace($GLOBALS['tmp'], '<tmp>', $e->getMessage()), "\n"; } }

echo "php ", PHP_VERSION, ", drivers ", implode(' ', PDO::getAvailableDrivers()), "\n";

run("(1) new PDO('sqlite:path') creates the file; PDO::connect and the 8.4 driver classes", function () use ($tmp) {
    $p = "$tmp/a.db";
    echo "  exists before: ", var_export(file_exists($p), true), "\n";
    $db = new PDO("sqlite:$p");
    echo "  exists after: ", var_export(file_exists($p), true), "; new PDO gives ", get_class($db), "\n";
    echo "  PDO::connect('sqlite::memory:') gives ", get_class(PDO::connect('sqlite::memory:')), "\n";
    echo "  new Pdo\\Sqlite('sqlite::memory:') gives ", get_class(new Pdo\Sqlite('sqlite::memory:')), "\n";
    new Pdo\Mysql('sqlite::memory:');
});

$db = new PDO("sqlite:$tmp/b.db");
$db->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);
run("(2) exec runs every ;-separated statement; query and prepare compile the first", function () use ($db) {
    $db->exec("CREATE TABLE t(a, b); INSERT INTO t VALUES('one', 1); INSERT INTO t VALUES('two', 2)");
    echo "  rows after exec of three statements: ", $db->query("SELECT count(*) FROM t")->fetchColumn(), "\n";
    $db->query("INSERT INTO t VALUES('three', 3); INSERT INTO t VALUES('x', 0)");
    echo "  rows after query(two inserts): ", $db->query("SELECT count(*) FROM t")->fetchColumn(), "\n";
    $db->prepare("INSERT INTO t VALUES('four', 4); INSERT INTO t VALUES('y', 0)")->execute();
    echo "  rows after prepare(two inserts)->execute(): ", $db->query("SELECT count(*) FROM t")->fetchColumn(), "\n";
});
run("(3) quote adds the quotes and doubles the inner ones", function () use ($db) {
    echo "  ", $db->quote("it's"), "\n";
});
run("(4) a bound value is data: execute with an injection string matches no row", function () use ($db) {
    $s = $db->prepare("SELECT a FROM t WHERE a = ?");
    $s->execute(["two' OR '1'='1"]);
    echo "  rows: ", count($s->fetchAll()), "\n";
});

class Probe { public $a; public $b; public function __construct() { echo "  Probe::__construct sees a=", var_export($this->a, true), "\n"; }
    public function __set($k, $v) { echo "  Probe::__set($k)\n"; } }
class Gadget { public function __construct() { echo "  Gadget::__construct ran\n"; } public function __destruct() { echo "  Gadget::__destruct ran\n"; } }
spl_autoload_register(function ($c) { echo "  autoload asked for class ", var_export($c, true), "\n"; });
run("(5) fetchObject(class): the row's columns are set as properties BEFORE the constructor runs; an unknown column goes to __set", function () use ($db) {
    $o = $db->query("SELECT a, b, 'c' AS extra FROM t ORDER BY rowid LIMIT 1")->fetchObject('Probe');
    echo "  got ", get_class($o), " a=", $o->a, "\n";
});
run("(5b) FETCH_PROPS_LATE: the constructor first", function () use ($db) {
    $s = $db->query("SELECT a, b FROM t ORDER BY rowid LIMIT 1");
    $s->setFetchMode(PDO::FETCH_CLASS | PDO::FETCH_PROPS_LATE, 'Probe');
    $s->fetch();
});
run("(6) FETCH_CLASS | FETCH_CLASSTYPE: the row's FIRST column names the class; an unknown name reaches the autoloader", function () use ($db) {
    foreach (["'Gadget'", "'Probe'", "'App\\\\Model\\\\FromRow'"] as $c) {
        $o = $db->query("SELECT $c AS cls, 'v' AS a")->fetch(PDO::FETCH_CLASS | PDO::FETCH_CLASSTYPE);
        echo "  first column $c gave ", get_class($o), "\n";
        unset($o);
    }
});
class Ser implements Serializable { public $got;
    public function serialize() { return ''; }
    public function unserialize($data) { echo "  Ser::unserialize got ", var_export($data, true), "\n"; }
    public function __serialize(): array { return []; } public function __unserialize(array $d): void {} }
run("(7) FETCH_SERIALIZE (deprecated): the column is passed to the class's own Serializable::unserialize", function () use ($db) {
    $s = $db->query("SELECT 'O:6:\"Gadget\":0:{}' AS data");
    $s->fetchAll(PDO::FETCH_CLASS | PDO::FETCH_SERIALIZE, 'Ser');
});
run("(8) debugDumpParams writes the SQL text and the bound parameters to the output", function () use ($db) {
    $s = $db->prepare("SELECT a FROM t WHERE a = :name");
    $s->bindValue(':name', "secret-value");
    $s->execute();
    ob_start(); $s->debugDumpParams(); $o = ob_get_clean();
    echo "  ", str_replace("\n", "\n  ", rtrim($o)), "\n";
});
run("(9) Pdo\\Sqlite::loadExtension under -n, with sqlite3.extension_dir unset: an absolute path is dlopen'ed", function () use ($tmp) {
    file_put_contents("$tmp/junk_ext", "not a library");
    $d = new Pdo\Sqlite('sqlite::memory:');
    try { $d->loadExtension("$tmp/junk_ext"); }
    catch (PDOException $e) { echo "  PDOException: ", preg_replace("/ tried: .*/", " tried: (the dyld search list, cut)", str_replace($GLOBALS['tmp'], '<tmp>', $e->getMessage())), "\n"; }
});
run("(10) Pdo\\Sqlite::openBlob returns a stream over the cell", function () use ($tmp) {
    $d = new Pdo\Sqlite("sqlite:$tmp/c.db");
    $d->exec("CREATE TABLE b(d BLOB); INSERT INTO b VALUES(x'41424344')");
    $h = $d->openBlob('b', 'd', 1);
    echo "  ", get_debug_type($h), " read: ", fread($h, 10), "\n";
});
run("(11) Pdo\\Sqlite::setAuthorizer: DENY on a read refuses the query", function () {
    $d = new Pdo\Sqlite('sqlite::memory:');
    $d->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);
    $d->exec("CREATE TABLE t(a)");
    $d->setAuthorizer(fn($action, ...$args) => $action === 20 ? Pdo\Sqlite::DENY : Pdo\Sqlite::OK);   // 20: SQLITE_READ (no PHP constant)
    $d->query("SELECT a FROM t");
});
run("(12) sqliteCreateFunction (deprecated in 8.5) and Pdo\\Sqlite::createFunction: SQL calls the PHP callable", function () use ($db) {
    $db->sqliteCreateFunction('php_probe', fn($x) => "php saw $x");
    echo "  ", $db->query("SELECT php_probe(a) FROM t ORDER BY rowid LIMIT 1")->fetchColumn(), "\n";
});
run("(13) PDOStatement has no connect method; foreach over a statement yields its rows; getIterator", function () use ($db) {
    echo "  method_exists(PDOStatement, connect): ", var_export(method_exists('PDOStatement', 'connect'), true), "\n";
    foreach ($db->query("SELECT a FROM t ORDER BY rowid LIMIT 2", PDO::FETCH_NUM) as $row) { echo "  foreach row: ", json_encode($row), "\n"; }
    echo "  getIterator gives ", get_class($db->query("SELECT 1")->getIterator()), "\n";
});
run("(14) the statement's queryString is the SQL text it was prepared from", function () use ($db) {
    echo "  ", $db->prepare("SELECT a FROM t WHERE b = ?")->queryString, "\n";
});
unset($db);
foreach (new RecursiveIteratorIterator(new RecursiveDirectoryIterator($tmp, FilesystemIterator::SKIP_DOTS), RecursiveIteratorIterator::CHILD_FIRST) as $f) { $f->isDir() ? rmdir($f) : unlink($f); }
rmdir($tmp);
echo "done\n";
