<?php
// php-map slice 15: what gd's loaders, writers and font functions do with a path, a stream URL
// (php://, phar://) and with bytes on the pinned PHP 8.5.12 (GD 2.3.3, bundled). Files are made in
// a fresh temporary directory under sys_get_temp_dir() (run with TMPDIR set to a scratch directory;
// removed at the end; printed as <tmp>). A system font is read if one is found (printed as <font>).
// No network.
// Usage: TMPDIR=<scratch> $PHP_BIN -n gd-probe.php   (gd-probe.out holds its output)
error_reporting(E_ALL);
$tmp = sys_get_temp_dir() . '/gd-probe-' . getmypid();
mkdir($tmp);
$tmp = realpath($tmp);
$font = (glob('/System/Library/Fonts/Supplemental/*.ttf') ?: glob('/usr/share/fonts/truetype/*/*.ttf') ?: [null])[0];
function scrub($s) { $r = [$GLOBALS['tmp'] => '<tmp>', __DIR__ => '<dir>']; if ($GLOBALS['font']) { $r[$GLOBALS['font']] = '<font>'; } return strtr((string) $s, $r); }
set_error_handler(function ($no, $msg) { echo "    warning: ", scrub(trim($msg)), "\n"; return true; });
function run($label, $f) { echo $label, "\n"; try { $f(); } catch (Throwable $e) { echo "    ", get_class($e), ": ", scrub($e->getMessage()), "\n"; } }
function show($what, $v) { echo "    $what: ", is_object($v) ? get_class($v) : scrub(str_replace("\n", ' ', var_export($v, true))), "\n"; }
function made($p) { clearstatcache(); return file_exists($p) ? 'written, ' . filesize($p) . ' bytes' : 'not written'; }

$im = imagecreatetruecolor(4, 4);
run("(1) the writers write the image to the path given; with no path or null they write it to the output", function () use ($im, $tmp) {
    foreach (['imagepng', 'imagejpeg', 'imagegif', 'imagewebp', 'imagebmp', 'imagewbmp', 'imagegd', 'imagegd2', 'imageavif'] as $w) {
        $p = "$tmp/out.$w"; $w($im, $p); show("$w(\$im, <tmp>/out.$w)", made($p));
    }
    $p = "$tmp/out.xbm"; imagexbm($im, $p); show('imagexbm($im, <tmp>/out.xbm)', made($p));
    ob_start(); imagepng($im); $o = ob_get_clean(); show('imagepng($im): bytes to the output', strlen($o) . ' bytes, starting ' . bin2hex(substr($o, 0, 4)));
    ob_start(); imagepng($im, null); $o = ob_get_clean(); show('imagepng($im, null): bytes to the output', strlen($o) . ' bytes');
});
run("(2) a writer's path goes through the stream layer: a php://filter URL and an open stream are accepted", function () use ($im, $tmp) {
    imagepng($im, "php://filter/write=string.rot13/resource=$tmp/filtered.png"); show('php://filter write', made("$tmp/filtered.png"));
    $h = fopen("$tmp/stream.png", 'w'); imagepng($im, $h); fclose($h); show('an open stream', made("$tmp/stream.png"));
});
run("(3) the loaders read and decode the file at the path given, a stream URL included", function () use ($tmp) {
    show('imagecreatefrompng(<tmp>/out.imagepng)', imagecreatefrompng("$tmp/out.imagepng"));
    file_put_contents("$tmp/b64.txt", base64_encode(file_get_contents("$tmp/out.imagepng")));
    show('imagecreatefrompng(php://filter base64-decode)', imagecreatefrompng("php://filter/read=convert.base64-decode/resource=$tmp/b64.txt"));
    $t = new PharData("$tmp/a.tar"); $t->addFile("$tmp/out.imagepng", 'in.png');
    show('imagecreatefrompng(phar://<tmp>/a.tar/in.png)', imagecreatefrompng("phar://$tmp/a.tar/in.png"));
    show('imagecreatefromgif of a png', imagecreatefromgif("$tmp/out.imagepng"));
    show('imagecreatefrompng of a missing file', imagecreatefrompng("$tmp/missing.png"));
    show('imagecreatefromgd2part', imagecreatefromgd2part("$tmp/out.imagegd2", 0, 0, 2, 2));
    show('imagecreatefromtga of a garbage file', (file_put_contents("$tmp/g.tga", 'garbage') && false) ?: imagecreatefromtga("$tmp/g.tga"));
});
run("(4) imagecreatefromstring and getimagesizefromstring decode bytes in hand; the format is the bytes' own", function () use ($tmp) {
    $b = file_get_contents("$tmp/out.imagepng");
    show('imagecreatefromstring(png bytes)', imagecreatefromstring($b));
    show('imagecreatefromstring(garbage)', imagecreatefromstring('garbage bytes'));
    show('getimagesize(<tmp>/out.imagepng), a path', getimagesize("$tmp/out.imagepng")['mime']);
});
run("(5) imageloadfont reads a gd font file at the path given", function () use ($tmp) {
    file_put_contents("$tmp/font.gdf", 'garbage');
    show('imageloadfont(garbage file)', imageloadfont("$tmp/font.gdf"));
    $h = pack('VVVV', 1, 32, 1, 1) . "\x01"; file_put_contents("$tmp/ok.gdf", $h);
    show('imageloadfont(a one-glyph font)', imageloadfont("$tmp/ok.gdf"));
    show('imageloadfont(missing)', imageloadfont("$tmp/missing.gdf"));
});
run("(6) imagettfbbox, imageftbbox, imagettftext and imagefttext open the font file at the path given; a stream URL is not opened", function () use ($tmp, $font, $im) {
    show('imagettfbbox(<font>)', $font ? count(imagettfbbox(12, 0, $font, 'x')) . ' coordinates' : 'no system font found');
    show('imageftbbox(<font>)', $font ? count(imageftbbox(12, 0, $font, 'x')) . ' coordinates' : 'no system font found');
    show('imagettftext(<font>)', $font ? count(imagettftext($im, 12, 0, 0, 0, 0, $font, 'x')) . ' coordinates' : 'no system font found');
    show('imagettfbbox(missing)', imagettfbbox(12, 0, "$tmp/missing.ttf", 'x'));
    show('imagettfbbox(garbage file)', (file_put_contents("$tmp/g.ttf", 'garbage') && false) ?: imagettfbbox(12, 0, "$tmp/g.ttf", 'x'));
    if ($font) { copy($font, "$tmp/f.ttf"); }
    show('imagettfbbox(php://filter of a font)', $font ? imagettfbbox(12, 0, "php://filter/resource=$tmp/f.ttf", 'x') : 'no system font found');
});
run("(7) image2wbmp, jpeg2wbmp, png2wbmp, imagecreatefromxpm, imagegrabscreen and imagegrabwindow on this build", function () {
    foreach (['image2wbmp', 'jpeg2wbmp', 'png2wbmp', 'imagecreatefromxpm', 'imagegrabscreen', 'imagegrabwindow'] as $f) { show($f, function_exists($f) ? 'defined' : 'not defined'); }
});
run("(8) the drawing and colour functions change the image in memory only", function () use ($im) {
    show('imagecolorallocate', imagecolorallocate($im, 1, 2, 3));
    show('imagestring', imagestring($im, 1, 0, 0, '<x>', 0));
    show('imagefilledrectangle', imagefilledrectangle($im, 0, 0, 1, 1, 0));
});
foreach (glob("$tmp/*") as $f) { unlink($f); }
rmdir($tmp);
