<?php
// php-map slice 10: when does PHP 8.5 unserialize a phar's metadata? (run with $PHP_BIN -n
// -d phar.readonly=0 from any directory; it works in a fresh temporary directory it removes).
// The parent builds x.phar (an executable phar) and x.tar (a PharData), each with an archive-level
// metadata object of class Gadget and an entry a.txt whose own metadata is a Gadget too. Each
// test then runs in a FRESH child php (-n), which defines Gadget with __wakeup and __destruct
// that print a marker, and makes one call on the archive. A marker means the call unserialized
// metadata. 7.x unserialized it when the archive was opened (the PHP 8.0 RFC "Don't
// automatically unserialize Phar metadata outside getMetadata()"); this measures 8.5.12.
// It also asks whether Phar::addFromString and Phar::extractTo accept an entry name that
// leaves the target directory (zip-slip).
if (($argv[1] ?? '') === 'child') {
    class Gadget { public $n = 'g';
        function __wakeup() { echo "  WAKEUP\n"; }
        function __destruct() { echo "  DESTRUCT\n"; } }
    chdir($argv[2]);
    $what = $argv[3];
    $r = (function () use ($what) { switch ($what) {
        case 'file_exists phar://':        return file_exists('phar://x.phar/a.txt');
        case 'is_file phar://':            return is_file('phar://x.phar/a.txt');
        case 'filesize phar://':           return filesize('phar://x.phar/a.txt');
        case 'stat phar://':               return is_array(stat('phar://x.phar/a.txt'));
        case 'file_get_contents phar://':  return file_get_contents('phar://x.phar/a.txt');
        case 'fopen phar://':              return is_resource(fopen('phar://x.phar/a.txt', 'r'));
        case 'opendir phar://':            return is_resource(opendir('phar://x.phar/'));
        case 'file_exists phar:// (tar)':  return file_exists('phar://x.tar/a.txt');
        case 'new Phar':                   return (new Phar('x.phar'))->count();
        case 'new PharData':               return (new PharData('x.tar'))->count();
        case 'Phar::loadPhar':             return Phar::loadPhar('x.phar', 'xp');
        case 'new PharFileInfo':           return (new PharFileInfo('phar://x.phar/a.txt'))->getSize();
        case 'Phar::getMetadata':          return get_class((new Phar('x.phar'))->getMetadata());
        case 'PharData::getMetadata':      return get_class((new PharData('x.tar'))->getMetadata());
        case 'PharFileInfo::getMetadata':  return get_class((new Phar('x.phar'))['a.txt']->getMetadata());
        case 'Phar::getMetadata allowed_classes false':
            return get_class((new Phar('x.phar'))->getMetadata(['allowed_classes' => false]));
        case 'Phar::hasMetadata':          return (new Phar('x.phar'))->hasMetadata();
        case 'PharFileInfo::getContent':   return (new Phar('x.phar'))['a.txt']->getContent();
    } })();
    echo '  returns ', var_export($r, true), "\n";
    exit(0);
}

if (true) { class Gadget { public $n = 'g'; } }   // conditional, so not hoisted over the child's
$dir = sys_get_temp_dir() . '/phar-probe-' . getmypid();
mkdir($dir);
chdir($dir);
echo "PHP ", PHP_VERSION, ", phar.readonly=", ini_get('phar.readonly'), "\n";

$p = new Phar('x.phar');
$p->addFromString('a.txt', 'hello');
$p->setStub('<?php __HALT_COMPILER();');
$p->setMetadata(new Gadget());
$p['a.txt']->setMetadata(new Gadget());
unset($p);
$t = new PharData('x.tar');
$t->addFromString('a.txt', 'hello');
$t->setMetadata(new Gadget());
unset($t);

foreach (['file_exists phar://', 'is_file phar://', 'filesize phar://', 'stat phar://',
          'file_get_contents phar://', 'fopen phar://', 'opendir phar://', 'file_exists phar:// (tar)',
          'new Phar', 'new PharData', 'Phar::loadPhar', 'new PharFileInfo', 'Phar::hasMetadata',
          'PharFileInfo::getContent', 'Phar::getMetadata', 'PharData::getMetadata',
          'PharFileInfo::getMetadata', 'Phar::getMetadata allowed_classes false'] as $what) {
    echo "== $what\n";
    echo shell_exec(escapeshellarg(PHP_BINARY) . ' -n ' . escapeshellarg(__FILE__) . ' child '
        . escapeshellarg($dir) . ' ' . escapeshellarg($what) . ' 2>&1');
}

// zip-slip: an entry name with `..` given to addFromString, then extractTo into out/
echo "== Phar::addFromString('../evil.txt') then extractTo(out/)\n";
mkdir("$dir/out");
$s = new Phar('slip.phar');
foreach (['../evil.txt', 'sub/../../evil2.txt', '/abs.txt'] as $name) {
    try { $s->addFromString($name, 'x'); echo "  addFromString($name): accepted\n"; }
    catch (Throwable $e) { echo "  addFromString($name): ", get_class($e), ': ', $e->getMessage(), "\n"; }
}
unset($s);
$s = new Phar('slip.phar');                     // reopened from disk
foreach (['../evil.txt', 'evil.txt', '/abs.txt', 'abs.txt'] as $n) { echo "  isset(\$phar['$n']): ", var_export(isset($s[$n]), true), "\n"; }
$names = []; foreach (new RecursiveIteratorIterator($s) as $k => $f) { $names[] = substr(strstr($k, 'slip.phar'), strlen('slip.phar')); }
echo '  count ', $s->count(), ', iterated: ', implode(' ', $names), "\n";
try { $s->extractTo("$dir/out"); echo "  extractTo(out/): no exception\n"; } catch (Throwable $e) { echo '  extractTo(out/): ', get_class($e), ': ', $e->getMessage(), "\n"; }
$got = []; foreach (new RecursiveIteratorIterator(new RecursiveDirectoryIterator($dir, FilesystemIterator::SKIP_DOTS)) as $k => $f) { $got[] = substr($k, strlen($dir) + 1); }
sort($got); echo '  files under the work directory: ', implode(' ', $got), "\n";
unset($s);
$it = new RecursiveIteratorIterator(new RecursiveDirectoryIterator($dir, FilesystemIterator::SKIP_DOTS), RecursiveIteratorIterator::CHILD_FIRST);
foreach ($it as $f) { $f->isDir() ? rmdir($f) : unlink($f); }
rmdir($dir);
