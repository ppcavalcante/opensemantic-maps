<?php
// php-map slice 10, fix round 1: do PharData::extractTo and ZipArchive::extractTo keep a member
// whose stored NAME leaves the target directory inside it? phar-probe.php and files-probe.php
// stored their names through addFromString, which refuses or normalises some names before
// storing them; here the archives are written byte by byte, so the header holds the raw name.
// Run with $PHP_BIN -n from an empty scratch directory (the cwd is the work directory W; the
// probe writes only under it). Names tried, each stored as given:
//   ../evil.txt             one level up from the target
//   sub/../../evil2.txt     up through a subdirectory
//   <W>/box/abs.txt         an absolute name, built from the cwd so an escape lands inside W
// and, for the tar only, a symbolic-link member `up` -> `..` followed by a file `up/evil3.txt`.
// Each tar is opened by PharData and, named *.phar.tar, by Phar. The target is W/box/out; an escape shows as a file under W/box outside out/.
// Output names paths relative to W, with W itself printed as <W>.

$W = getcwd();
@mkdir("$W/box");
$abs = "$W/box/abs.txt";
$names = ['../evil.txt', 'sub/../../evil2.txt', $abs];
$show = fn (string $p): string => str_replace($W, '<W>', $p);
set_error_handler(function (int $no, string $msg) use ($W): bool {
    echo '  warning: ', str_replace([$W, __FILE__], ['<W>', 'extract-probe.php'], $msg), "\n";
    return true;
});

function tar_member(string $name, string $data, string $type = '0', string $link = ''): string {
    $prefix = '';
    if (strlen($name) > 100) {                       // ustar: split at a '/' into prefix and name
        $cut = strrpos(substr($name, 0, 155), '/');
        $prefix = substr($name, 0, $cut);
        $name = substr($name, $cut + 1);
    }
    $h = str_pad($name, 100, "\0")
        . str_pad('0000644', 8, "\0") . str_pad('0000000', 8, "\0") . str_pad('0000000', 8, "\0")
        . str_pad(sprintf('%011o', strlen($data)), 12, "\0")
        . str_pad(sprintf('%011o', 0), 12, "\0")
        . '        '                                   // checksum, spaces while summing
        . $type . str_pad($link, 100, "\0")
        . "ustar\0" . '00'
        . str_repeat("\0", 32) . str_repeat("\0", 32) . str_repeat("\0", 8) . str_repeat("\0", 8)
        . str_pad($prefix, 155, "\0");
    $h = str_pad($h, 512, "\0");
    $sum = array_sum(array_map('ord', str_split($h)));
    $h = substr_replace($h, sprintf("%06o\0 ", $sum), 148, 8);
    return $h . str_pad($data, (int) ceil(strlen($data) / 512) * 512, "\0");
}

function zip_bytes(array $members): string {
    $local = ''; $central = '';
    foreach ($members as $name => $data) {
        $crc = crc32($data); $n = strlen($name); $len = strlen($data); $off = strlen($local);
        $local .= pack('VvvvvvVVVvv', 0x04034b50, 20, 0, 0, 0, 0x21, $crc, $len, $len, $n, 0) . $name . $data;
        $central .= pack('VvvvvvvVVVvvvvvVV', 0x02014b50, 20, 20, 0, 0, 0, 0x21, $crc, $len, $len, $n, 0, 0, 0, 0, 0100644 << 16, $off) . $name;
    }
    return $local . $central . pack('VvvvvVVv', 0x06054b50, 0, 0, count($members), count($members), strlen($central), strlen($local), 0);
}

function listing(string $W): array {
    $out = [];
    $it = new RecursiveIteratorIterator(new RecursiveDirectoryIterator("$W/box", FilesystemIterator::SKIP_DOTS));
    foreach ($it as $f) { $out[] = str_replace($W, '<W>', substr($f->getPathname(), strlen($W) + 1)); }
    sort($out);
    return $out;
}

function reset_box(string $W): void {
    $it = new RecursiveIteratorIterator(new RecursiveDirectoryIterator("$W/box", FilesystemIterator::SKIP_DOTS), RecursiveIteratorIterator::CHILD_FIRST);
    foreach ($it as $f) { ($f->isDir() && !$f->isLink()) ? rmdir($f->getPathname()) : unlink($f->getPathname()); }
    mkdir("$W/box/out", 0777, true);
}

echo "PHP ", PHP_VERSION, "; libzip ", (defined('ZipArchive::LIBZIP_VERSION') ? ZipArchive::LIBZIP_VERSION : '?'), "\n";

// --- tar through PharData and through Phar (a tar-based phar), one archive per name and class
// so one refusal does not hide the others
foreach (['PharData' => 'tar', 'Phar' => 'phar.tar'] as $cls => $ext) {
    foreach ($names as $i => $name) {
        reset_box($W);
        $tar = "$W/t$i.$ext";
        $stub = $cls === 'Phar' ? tar_member('.phar/stub.php', "<?php __HALT_COMPILER(); ?>\r\n") : '';
        $body = $stub . tar_member($name, "payload $i\n");
        if ($stub) {   // phar.require_hash: a tar-based phar needs .phar/signature.bin, SHA-256 (flag 3) over the bytes before it
            $h = hash('sha256', $body, true);
            $body .= tar_member('.phar/signature.bin', pack('VV', 3, strlen($h)) . $h);
        }
        file_put_contents($tar, $body . str_repeat("\0", 1024));
        echo "== $cls tar", ($stub ? ' (with .phar/stub.php and .phar/signature.bin members)' : ''), ", member name ", $show($name), "\n";
        try {
            $p = new $cls($tar);
            echo "  open: ok; count() ", count($p), "; offsetExists(stored name): ", var_export(isset($p[$name]), true), "\n";
            try { $p->extractTo("$W/box/out", null, true); echo "  extractTo(box/out): no exception\n"; }
            catch (Throwable $e) { echo "  extractTo(box/out): ", get_class($e), ": ", $show($e->getMessage()), "\n"; }
        } catch (Throwable $e) {
            echo "  open: ", get_class($e), ": ", $show($e->getMessage()), "\n";
        }
        echo "  files under box/: ", json_encode(listing($W)), "\n";
        unset($p);
        unlink($tar);
    }
}

// --- tar through PharData: a symbolic link to the parent, then a file through it
reset_box($W);
$tar = "$W/tl.tar";
file_put_contents($tar, tar_member('up', '', '2', '..') . tar_member('up/evil3.txt', "payload l\n") . str_repeat("\0", 1024));
echo "== PharData tar, symlink member up -> .. then up/evil3.txt\n";
try {
    $p = new PharData($tar);
    echo "  open: ok; count() ", count($p), "\n";
    try { $p->extractTo("$W/box/out", null, true); echo "  extractTo(box/out): no exception\n"; }
    catch (Throwable $e) { echo "  extractTo(box/out): ", get_class($e), ": ", $show($e->getMessage()), "\n"; }
} catch (Throwable $e) {
    echo "  open: ", get_class($e), ": ", $show($e->getMessage()), "\n";
}
echo "  files under box/ (links listed as files): ", json_encode(listing($W)), "\n";
foreach (['box/out/up', 'box/evil3.txt'] as $q) { echo "  $q: ", is_link("$W/$q") ? 'symlink -> ' . readlink("$W/$q") : (file_exists("$W/$q") ? 'file' : 'absent'), "\n"; }
unset($p);
unlink($tar);

// --- zip through ZipArchive, one archive per name
foreach ($names as $i => $name) {
    reset_box($W);
    $zip = "$W/z$i.zip";
    file_put_contents($zip, zip_bytes([$name => "payload $i\n"]));
    echo "== ZipArchive zip, member name ", $show($name), "\n";
    $z = new ZipArchive();
    $r = $z->open($zip);
    if ($r !== true) { echo "  open: error $r\n"; }
    else {
        echo "  open: ok; getNameIndex(0): ", json_encode($show((string) $z->getNameIndex(0))), "\n";
        $ok = @$z->extractTo("$W/box/out");
        echo "  extractTo(box/out): ", var_export($ok, true), ($ok ? '' : ' (' . $z->getStatusString() . ')'), "\n";
        $z->close();
    }
    echo "  files under box/: ", json_encode(listing($W)), "\n";
    unlink($zip);
}
reset_box($W);
rmdir("$W/box/out"); rmdir("$W/box");
