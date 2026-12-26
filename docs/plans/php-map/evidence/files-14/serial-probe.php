<?php
// php-map slice 14: what unserialize, serialize, json_decode, json_encode, json_validate and the
// JsonSerializable hook do on the pinned PHP 8.5.12. No file, no network.
// Usage: $PHP_BIN -n serial-probe.php   (serial-probe.out holds its output)
error_reporting(E_ALL);
function scrub($s) { return str_replace(__DIR__, '<dir>', (string) $s); }
set_error_handler(function ($no, $msg) { echo "  warning: ", scrub($msg), "\n"; return true; });
function run($label, $f) { echo $label, "\n"; try { $f(); } catch (Throwable $e) { echo "  ", get_class($e), ": ", $e->getMessage(), "\n"; } }
function show($what, $v) { echo "  $what: ", is_object($v) ? get_class($v) : str_replace("\n", ' ', var_export($v, true)), "\n"; }

class Hook {
    public $cmd = 'none';
    public function __wakeup() { echo "  [Hook::__wakeup ran, cmd=", $this->cmd, "]\n"; }
    public function __destruct() { echo "  [Hook::__destruct ran, cmd=", $this->cmd, "]\n"; }
}
class Hook2 {
    public $x;
    public function __unserialize(array $data): void { echo "  [Hook2::__unserialize ran with ", json_encode($data), "]\n"; $this->x = $data['x'] ?? null; }
    public function __serialize(): array { return ['x' => $this->x]; }
}
class Str { public function __toString(): string { echo "  [Str::__toString ran]\n"; return 's'; } }
class Priv { public $a = 1; protected $b = 2; private $c = 'secret'; }
class Lazy { public function __get($n) { echo "  [Lazy::__get($n) ran]\n"; return 1; } }

$hook = 'O:4:"Hook":1:{s:3:"cmd";s:6:"rm -rf";}';
$hook2 = 'O:5:"Hook2":1:{s:1:"x";s:3:"abc";}';

run("(1) unserialize with no options builds an object of the class the bytes name: __wakeup runs at once, __destruct when it is freed", function () use ($hook) {
    $v = unserialize($hook); show('class', $v); unset($v); echo "  (freed)\n";
});
run("(2) __unserialize runs with the decoded array", function () use ($hook2) {
    $v = unserialize($hook2); show('class', $v); show('x', $v->x);
});
run("(3) allowed_classes => false: the object becomes __PHP_Incomplete_Class; no hook runs", function () use ($hook) {
    $v = unserialize($hook, ['allowed_classes' => false]); show('class', $v);
    show('its properties, read as an array', (array) $v);
    unset($v); echo "  (freed)\n";
});
run("(4) allowed_classes => ['Hook2']: Hook2 is built, Hook is not", function () use ($hook, $hook2) {
    show('Hook2 allowed', unserialize($hook2, ['allowed_classes' => ['Hook2']]));
    show('Hook not allowed', unserialize($hook, ['allowed_classes' => ['Hook2']]));
});
run("(5) arrays, scalars and nested values with allowed_classes => false: values of any shape", function () {
    show('array', unserialize('a:2:{s:1:"a";i:1;s:1:"b";a:1:{i:0;d:1.5;}}', ['allowed_classes' => false]));
    show('a reference (R:) to an earlier value', unserialize('a:2:{i:0;s:1:"x";i:1;R:2;}', ['allowed_classes' => false]));
});
run("(6) a built-in class: ArrayObject's state is restored from the bytes", function () {
    $v = unserialize('O:11:"ArrayObject":4:{i:0;i:0;i:1;a:1:{s:1:"k";s:1:"v";}i:2;a:0:{}i:3;N;}');
    show('class', $v); show('k', $v['k'] ?? null);
});
run("(7) the max_depth option refuses deeper nesting", function () {
    show('depth 3 with max_depth 2', unserialize('a:1:{i:0;a:1:{i:0;a:1:{i:0;i:1;}}}', ['max_depth' => 2]));
});
run("(8) __PHP_Incomplete_Class: a method call on it fails; serialize gives back the original class name", function () use ($hook) {
    $v = unserialize($hook, ['allowed_classes' => false]);
    show('serialize(incomplete)', serialize($v));
    try { $v->foo(); } catch (Throwable $e) { echo "  ", get_class($e), ": ", $e->getMessage(), "\n"; }
    $n = new __PHP_Incomplete_Class(); show('new __PHP_Incomplete_Class()', $n);
});
run("(9) serialize writes every property, private and protected ones included, with the class name", function () {
    $s = serialize(new Hook2()); show('serialize(Hook2) calls __serialize', $s);
    show('serialize(Priv), NUL bytes shown as \\0', str_replace("\0", '\\0', serialize(new Priv())));
    show('serialize(array)', serialize(['a' => 1, 'b' => "x"]));
});
run("(10) json_decode builds arrays, stdClass objects and scalars only: no class of the program is built, no hook runs", function () {
    $v = json_decode('{"__class":"Hook","cmd":"rm -rf","O:4:\"Hook\"":1}');
    show('class', $v); show('cmd', $v->cmd);
    show('as array', json_decode('{"a":{"b":[1,2,{"c":null}]}}', true));
    show('a big integer, default', json_decode('12345678901234567890'));
    show('a big integer, JSON_BIGINT_AS_STRING', json_decode('12345678901234567890', false, 512, JSON_BIGINT_AS_STRING));
    show('depth 2 for a depth-3 document', json_decode('[[[1]]]', true, 2)); show('json_last_error_msg', json_last_error_msg());
    show('an empty key on an object', json_decode('{"":1}'));
    show('a key of digits on an object', json_decode('{"0":1}'));
    show('invalid text', json_decode('{a:1}')); show('json_last_error', json_last_error());
    show('JSON_THROW_ON_ERROR on invalid text', null); json_decode('{a', false, 512, JSON_THROW_ON_ERROR);
});
run("(11) json_encode: a JsonSerializable's jsonSerialize runs; public properties only; < > & ' pass through unless the JSON_HEX_* flags; / is escaped by default", function () {
    $j = new class implements JsonSerializable { public function jsonSerialize(): mixed { echo "  [jsonSerialize ran]\n"; return ['x' => 1]; } };
    show('JsonSerializable', json_encode($j));
    $o = new class { public $a = '<script>&\''; protected $b = 2; private $c = 'secret'; };
    show('object', json_encode($o));
    show('JSON_HEX_TAG|JSON_HEX_AMP|JSON_HEX_APOS|JSON_HEX_QUOT', json_encode('<script>&\'"', JSON_HEX_TAG | JSON_HEX_AMP | JSON_HEX_APOS | JSON_HEX_QUOT));
    show('a slash', json_encode('</script>')); show('JSON_UNESCAPED_SLASHES', json_encode('</script>', JSON_UNESCAPED_SLASHES));
    show('a Str (only public properties; __toString not called)', json_encode(new Str()));
    show('invalid UTF-8', json_encode("\xff")); show('json_last_error_msg', json_last_error_msg());
});
run("(12) json_validate: true for any well-formed JSON text, whatever it holds; false otherwise; it builds no value", function () {
    show('{"a":1}', json_validate('{"a":1}')); show('"<script>"', json_validate('"<script>"'));
    show('{a:1}', json_validate('{a:1}')); show('[[1]] at depth 1', json_validate('[[1]]', 1));
});
run("(13) JsonIncrementalParser and JsonException on 8.5.12", function () {
    show('class_exists JsonIncrementalParser', class_exists('JsonIncrementalParser'));
    show('class_exists JsonException', class_exists('JsonException'));
});
run("(14) serialize then unserialize: objects round-trip with their class; Closure refuses", function () {
    show('round trip of Hook2', unserialize(serialize(new Hook2())));
    serialize(function () {});
});
run("(15) unserialize hands an unknown class name the bytes give to the autoloader; with allowed_classes => false it does not", function () {
    spl_autoload_register($al = function ($c) { echo "  [autoloader called for ", $c, "]\n"; });
    show('default', unserialize('O:8:"NotThere":0:{}'));
    show('allowed_classes => false', unserialize('O:9:"NotThere2":0:{}', ['allowed_classes' => false]));
    spl_autoload_unregister($al);
});
