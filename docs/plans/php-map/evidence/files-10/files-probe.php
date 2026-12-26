<?php
// php-map slice 10: group 10's behaviours the map's notes cite (run with $PHP_BIN -n from any
// directory; it works in a fresh temporary directory it removes). Each block prints a header
// line, then results through var_export so separators and quotes stay visible.
function show($label, $v) { echo "== $label\n", var_export($v, true), "\n"; }
$dir = sys_get_temp_dir() . '/files-probe-' . getmypid();
mkdir($dir);
chdir($dir);
echo "PHP ", PHP_VERSION, "\n";

// 1. the output layer: php://output is the SAPI output, as echo (an ob_start buffer captures it);
// php://stdout is the process's file descriptor 1, which no buffer sees. Under the CLI both
// reach the terminal, so the probe tells them apart by the buffer
ob_start();
echo 'E';
$o = fopen('php://output', 'w'); fwrite($o, 'O'); fputcsv($o, ['a', '<b>'], ',', '"', ''); fclose($o);
$captured = ob_get_clean();
show('captured by ob_start from echo, then fwrite and fputcsv on php://output', $captured);
$child = shell_exec(escapeshellarg(PHP_BINARY) . ' -n -r ' . escapeshellarg(
    'ob_start(); $s = fopen("php://stdout", "w"); fwrite($s, "S"); $c = ob_get_clean(); echo "|captured=", var_export($c, true);'));
show('a child php: fwrite on php://stdout inside ob_start, then what the buffer captured', $child);

// 2. basename, dirname, pathinfo, realpath on traversal-shaped input
foreach (['../../etc/passwd', '/var/www/up/../../x.php', 'a\\..\\..\\b.php', "x.php\0.jpg", 'dir/'] as $p) {
    show("basename(" . var_export($p, true) . ")", basename($p));
}
show("pathinfo('../../etc/passwd')", pathinfo('../../etc/passwd'));
mkdir("$dir/base");
touch("$dir/base/ok.txt");
show("realpath of an existing path holding .. (relative to the work dir)", substr((string) realpath('base/../base/ok.txt'), strlen(realpath($dir))));
show('realpath of a missing path', realpath('base/missing.txt'));
show("realpath('base/../../') leaves the base directory: starts with the base?", str_starts_with((string) realpath('base/../../'), realpath('base')));

// 3. ZipArchive: an entry named ../evil.txt and /abs.txt; what getNameIndex returns, and where
// extractTo writes them
$z = new ZipArchive();
$z->open("$dir/slip.zip", ZipArchive::CREATE);
$z->addFromString('../evil.txt', 'x');
$z->addFromString('/abs.txt', 'y');
$z->close();
$z = new ZipArchive();
show('ZipArchive::open of slip.zip', $z->open("$dir/slip.zip"));
show('getNameIndex 0 and 1 (the names as stored)', [$z->getNameIndex(0), $z->getNameIndex(1)]);
mkdir("$dir/out");
show('extractTo(out/)', $z->extractTo("$dir/out"));
$z->close();
$got = [];
foreach (new RecursiveIteratorIterator(new RecursiveDirectoryIterator($dir, FilesystemIterator::SKIP_DOTS)) as $k => $f) { $got[] = substr($k, strlen($dir) + 1); }
sort($got);
show('files under the work directory after extractTo', $got);

// 4. decompression: the ratio of a block of zeros, and the max_length bound
$zeros = str_repeat("\0", 10 * 1024 * 1024);
$c = gzcompress($zeros, 9);
show('gzcompress of 10 MiB of zeros: compressed bytes', strlen($c));
show('gzuncompress: decompressed bytes', strlen(gzuncompress($c)));
show('gzuncompress with max_length 1024', @gzuncompress($c, 1024));
show('the warning it raises', error_get_last()['message'] ?? null);

// 5. tempnam and tmpfile create files; sys_get_temp_dir does not
$before = count(scandir($dir));
$t = tempnam($dir, 'pre');
show('tempnam created a file in the directory given', is_file($t) && dirname($t) === realpath($dir) && count(scandir($dir)) === $before + 1);
$h = tmpfile();
show('tmpfile returns an open stream to a file', [get_resource_type($h), stream_get_meta_data($h)['wrapper_type']]);
fclose($h);

// 6. move_uploaded_file and is_uploaded_file refuse a path that was not uploaded in this request
touch("$dir/notup.txt");
show('is_uploaded_file of a plain file', is_uploaded_file("$dir/notup.txt"));
show('move_uploaded_file of a plain file', move_uploaded_file("$dir/notup.txt", "$dir/moved.txt"));

$it = new RecursiveIteratorIterator(new RecursiveDirectoryIterator($dir, FilesystemIterator::SKIP_DOTS), RecursiveIteratorIterator::CHILD_FIRST);
foreach ($it as $f) { $f->isDir() ? rmdir($f) : unlink($f); }
rmdir($dir);
