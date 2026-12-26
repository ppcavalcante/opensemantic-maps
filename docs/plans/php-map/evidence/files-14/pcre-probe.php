<?php
// php-map slice 14: what the preg_* functions of the pinned PHP 8.5.12 (PCRE2 10.49) do: matching
// anchored and unanchored, the /e modifier, callbacks, preg_quote, a pattern built from input, and
// the backtracking limit. No file, no network.
// Usage: $PHP_BIN -n pcre-probe.php   (pcre-probe.out holds its output)
error_reporting(E_ALL);
set_error_handler(function ($no, $msg) { echo "    warning: ", trim($msg), "\n"; return true; });
function run($label, $f) { echo $label, "\n"; try { $f(); } catch (Throwable $e) { echo "    ", get_class($e), ": ", $e->getMessage(), "\n"; } }
function show($what, $v) { echo "    $what: ", is_object($v) ? get_class($v) : str_replace("\n", ' ', var_export($v, true)), "\n"; }

run("(1) preg_match returns 1 when the pattern matches anywhere in the subject, 0 otherwise; anchored with ^...\$ (or \\A...\\z) it checks the whole subject; \$ also matches before a final newline", function () {
    show("preg_match('/[a-z]+/', '../etc')", preg_match('/[a-z]+/', '../etc'));
    show("preg_match('/^[a-z]+\$/', '../etc')", preg_match('/^[a-z]+$/', '../etc'));
    show("preg_match('/^[a-z]+\$/', \"abc\\n\")", preg_match('/^[a-z]+$/', "abc\n"));
    show("preg_match('/\\A[a-z]+\\z/', \"abc\\n\")", preg_match('/\A[a-z]+\z/', "abc\n"));
    show("preg_match('/^[a-z]+\$/D', \"abc\\n\")", preg_match('/^[a-z]+$/D', "abc\n"));
    preg_match('/(\d+)-(\w+)/', 'id 12-ab', $m); show('the captures preg_match fills', $m);
});
run("(2) preg_match_all returns the number of matches and fills every capture: extraction", function () {
    show('count', preg_match_all('/\d/', 'a1b2c3', $m)); show('matches', $m);
});
run("(3) preg_grep returns the array's elements that match (with PREG_GREP_INVERT, those that do not)", function () {
    show('preg_grep', preg_grep('/^\d+$/', ['1', 'x', '22'])); show('PREG_GREP_INVERT', preg_grep('/^\d+$/', ['1', 'x'], PREG_GREP_INVERT));
});
run("(4) the /e modifier was removed in 7.0: preg_replace with it fails and evaluates nothing", function () {
    show("preg_replace('/x/e', 'strtoupper(\"y\")', 'x')", preg_replace('/x/e', 'strtoupper("y")', 'x'));
    show('preg_last_error_msg', preg_last_error_msg());
});
run("(5) preg_replace and preg_filter rewrite the subject; a replacement holds \$n backreferences only", function () {
    show('preg_replace', preg_replace('/(a)(b)/', '[$2$1]', 'xaby'));
    show('preg_filter (null when nothing matched)', preg_filter('/z/', 'Z', 'abc'));
    show('preg_replace removing ../ once', preg_replace('#\.\./#', '', '....//etc'));
});
run("(6) preg_replace_callback and preg_replace_callback_array call the program's callable with each match; preg_split splits", function () {
    show('preg_replace_callback', preg_replace_callback('/\d/', fn($m) => $m[0] * 2, 'a1b2'));
    show('preg_replace_callback with a function name string (implode)', preg_replace_callback('/[a-z]+/', 'implode', 'ab1'));
    show('preg_replace_callback_array', preg_replace_callback_array(['/\d/' => fn($m) => 'N', '/[a-z]/' => fn($m) => 'L'], 'a1'));
    show('preg_split', preg_split('/[\s,]+/', "a, b  c"));
});
run("(7) preg_quote escapes the regex metacharacters of a string (and the delimiter given), so a value spliced into a pattern matches literally", function () {
    $in = "a.b*c/(d)";
    show('preg_quote', preg_quote($in, '/'));
    show('unquoted value in a pattern matches other text', preg_match('/^' . 'a.b' . '$/', 'axb'));
    show('quoted value in a pattern', preg_match('/^' . preg_quote('a.b', '/') . '$/', 'axb'));
});
run("(8) a pattern taken from input: its delimiter and modifiers are the input's to choose; a catastrophic pattern hits pcre.backtrack_limit and returns false (ReDoS bounded, not prevented)", function () {
    $user = '/x/i';
    show("preg_match(\$user = '/x/i', 'X') (the input chose /i)", preg_match($user, 'X'));
    show("preg_match('/' . 'x/' . '/', 'X') (the input closed the pattern early)", preg_match('/' . 'x/' . '/', 'X'));
    show('pcre.backtrack_limit', ini_get('pcre.backtrack_limit')); show('pcre.jit', ini_get('pcre.jit'));
    ini_set('pcre.jit', '0');
    $t = microtime(true); $r = preg_match('/(a+)+$/', str_repeat('a', 40) . 'b'); $dt = microtime(true) - $t;
    show('nested quantifier on 40 a + b, jit off', $r); show('preg_last_error_msg', preg_last_error_msg()); show('under 5 s', $dt < 5);
    show('an invalid pattern', preg_match('/(/', 'x')); show('preg_last_error', preg_last_error());
});
