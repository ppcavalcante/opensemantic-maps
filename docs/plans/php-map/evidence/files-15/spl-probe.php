<?php
// php-map slice 15: what SPL's containers' unserialize methods build from bytes, what RegexIterator,
// CallbackFilterIterator and iterator_apply do with a pattern or a callable, and which SPL functions
// run the autoloaders, on the pinned PHP 8.5.12. No file, no network. The command given to system()
// is an `echo` line.
// Usage: $PHP_BIN -n spl-probe.php   (spl-probe.out holds its output)
error_reporting(E_ALL);
function scrub($s) { return str_replace(__DIR__, '<dir>', (string) $s); }
set_error_handler(function ($no, $msg) { echo "    warning: ", scrub(trim($msg)), "\n"; return true; });
function run($label, $f) { echo $label, "\n"; try { $f(); } catch (Throwable $e) { echo "    ", get_class($e), ": ", scrub($e->getMessage()), "\n"; } }
function show($what, $v) { echo "    $what: ", is_object($v) ? get_class($v) : scrub(str_replace("\n", ' ', var_export($v, true))), "\n"; }
spl_autoload_register(function ($c) { echo "    [autoloader ran for ", $c, "]\n"; });
class Hook {
    public $cmd = 'none';
    public function __wakeup() { echo "    [Hook::__wakeup ran, cmd=", $this->cmd, "]\n"; }
    public function __destruct() { echo "    [Hook::__destruct ran, cmd=", $this->cmd, "]\n"; }
}
$hookObj = 'O:4:"Hook":1:{s:3:"cmd";s:6:"rm -rf";}';

run("(1) ArrayObject::serialize writes its storage in PHP's serialized form", function () {
    show('serialize', (new ArrayObject(['k' => 'v']))->serialize());
});
run("(2) ArrayObject::unserialize decodes the bytes given: an object of the class the bytes name is built and its __wakeup runs, __destruct when freed", function () use ($hookObj) {
    $a = new ArrayObject(); $a->unserialize('x:i:0;a:1:{i:0;' . $hookObj . '};m:a:0:{}');
    show('element 0', $a[0]); unset($a); echo "    (freed)\n";
});
run("(3) ArrayIterator::unserialize: the same", function () use ($hookObj) {
    $a = new ArrayIterator(); $a->unserialize('x:i:0;a:1:{i:0;' . $hookObj . '};m:a:0:{}');
    show('element 0', $a[0]); unset($a); echo "    (freed)\n";
});
run("(4) SplDoublyLinkedList::unserialize (and SplQueue, SplStack): the same", function () use ($hookObj) {
    $l = new SplDoublyLinkedList(); show('serialize', (new SplDoublyLinkedList())->serialize());
    $l->unserialize('i:0;:' . $hookObj);
    show('element 0', $l[0]); unset($l); echo "    (freed)\n";
});
run("(5) SplObjectStorage::unserialize: the same, the stored objects and their data", function () use ($hookObj) {
    $s = new SplObjectStorage(); $s[new stdClass()] = 'd'; show('serialize', $s->serialize());
    $t = new SplObjectStorage(); $t->unserialize('x:i:1;' . $hookObj . ',s:1:"d";;m:a:0:{}');
    show('count', count($t)); unset($t); echo "    (freed)\n";
});
run("(6) an unknown class in the bytes runs the autoloaders", function () {
    $a = new ArrayObject(); $a->unserialize('x:i:0;a:1:{i:0;O:9:"Unknown15":0:{}};m:a:0:{}');
    show('element 0', $a[0]);
});
run("(7) __unserialize takes an array already decoded, not bytes; __serialize returns one", function () {
    $a = new ArrayObject(); $a->__unserialize([0, ['k' => 'v'], []]); show('k', $a['k']);
    show('__serialize', (new ArrayObject(['k' => 'v']))->__serialize());
});
run("(8) ArrayObject and SplObjectStorage implement Serializable, whose unserialize these are", function () {
    show('ArrayObject implements Serializable', (new ArrayObject()) instanceof Serializable);
    show('SplObjectStorage implements Serializable', (new SplObjectStorage()) instanceof Serializable);
});
run("(9) RegexIterator filters, matches, splits or replaces with preg's patterns; REPLACE mode uses preg_replace's replacement", function () {
    $i = new ArrayIterator(['a1', 'b2', "12\nx", '33']);
    show('MATCH ^[0-9]+$', iterator_to_array(new RegexIterator($i, '/^[0-9]+$/')));
    show('GET_MATCH', iterator_to_array(new RegexIterator($i, '/(\d)/', RegexIterator::GET_MATCH)));
    $r = new RegexIterator($i, '/\d/', RegexIterator::REPLACE); $r->replacement = '#';
    show('REPLACE', iterator_to_array($r));
    show('the e modifier', iterator_to_array(new RegexIterator($i, '/\d/e')));
});
$fromInput = 'system';   // as if from $_GET
function probe_cmd(...$a) { echo "    [probe_cmd ran with ", json_encode($a[0]), "]\n"; return true; }
run("(10) CallbackFilterIterator calls the callable by name with (current, key, iterator): a user function named by input runs; system() refuses three arguments", function () use ($fromInput) {
    show('CallbackFilterIterator probe_cmd', iterator_to_array(new CallbackFilterIterator(new ArrayIterator(['x']), 'probe_cmd')));
    show('CallbackFilterIterator system', iterator_to_array(new CallbackFilterIterator(new ArrayIterator(['echo ran-through-CallbackFilterIterator']), $fromInput)));
});
run("(10b) iterator_apply calls the callable by name with the arguments array given, once per element", function () use ($fromInput) {
    show('iterator_apply', iterator_apply(new ArrayIterator(['x']), $fromInput, ['echo ran-through-iterator_apply']));
});
run("(11) class_implements, class_parents and class_uses run the autoloaders on an unknown name (autoload defaults to true)", function () {
    show('class_implements', class_implements('Unknown15b'));
    show('class_parents', class_parents('Unknown15c'));
    show('class_uses', class_uses('Unknown15d'));
    show('class_implements, autoload false', class_implements('Unknown15e', false));
});
run("(12) spl_object_id and spl_object_hash identify an object the program holds", function () {
    $o = new stdClass(); show('spl_object_id', gettype(spl_object_id($o))); show('spl_object_hash length', strlen(spl_object_hash($o)));
});
