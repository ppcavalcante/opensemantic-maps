<?php
// php-map slice 9: what group 9's output functions write, and where (run with $PHP_BIN -n).
// Each block prints a header line, then what the function wrote to the output (captured
// with ob_start) or returned, through var_export so markup and quotes stay visible.
function cap(callable $f) { ob_start(); $r = $f(); $o = ob_get_clean(); return [$o, $r]; }
function show($label, $v) { echo "== $label\n"; echo var_export($v, true), "\n"; }

// 1. output_add_rewrite_var: is the value escaped where the rewriter puts it? The rewriter is
// an output handler, so the page is run in a child php and its whole output read back
show('output_add_rewrite_var', shell_exec(escapeshellarg(PHP_BINARY) . ' -n -r '
    . escapeshellarg('ini_set("url_rewriter.tags", "a=href,form="); output_add_rewrite_var("k", "\"><script>x</script>"); echo "<a href=\"page.php\">l</a><form action=\"f.php\"></form>";')));

// 2. print_r / var_export / var_dump / debug_zval_dump: markup written as is?
$v = ['<b>x</b>' => "a'\"<i>"];
show('print_r writes', cap(fn () => print_r($v))[0]);
show('print_r return=true writes nothing, returns', cap(fn () => print_r($v, true)));
show('var_export writes', cap(fn () => var_export($v))[0]);
show('var_dump writes', cap(fn () => var_dump($v))[0]);
show('debug_zval_dump writes', cap(fn () => debug_zval_dump($v))[0]);

// 3. debug_print_backtrace: to the output (captured by ob), with the arguments?
function inner($secret) { debug_print_backtrace(); }
show('debug_print_backtrace writes', cap(fn () => inner('pa$$word'))[0]);

// 4. printf / vprintf write; fprintf to php://output writes; sprintf returns
show('printf writes', cap(fn () => printf('<%s>', '<b>'))[0]);
show('vprintf writes', cap(fn () => vprintf('<%s>', ['<b>']))[0]);
show('fprintf php://output writes', cap(function () { $h = fopen('php://output', 'w'); fprintf($h, '<%s>', '<b>'); fclose($h); })[0]);
show('sprintf writes nothing, returns', cap(fn () => sprintf('<%s>', '<b>')));

// 5. highlight_string: the code escaped in the markup it writes
show('highlight_string writes', cap(fn () => highlight_string('<?php echo "<script>"; ?>'))[0]);

// 6. the HTML escapes and decodes, with 8.1's default flags
show('htmlspecialchars default', htmlspecialchars("<a href='x' title=\"y\">&amp;"));
show('htmlspecialchars ENT_NOQUOTES', htmlspecialchars("<a href='x'>", ENT_NOQUOTES));
show('htmlspecialchars ENT_COMPAT (the default before 8.1)', htmlspecialchars("<a href='x' title=\"y\">", ENT_COMPAT));
show('htmlentities', htmlentities("<é '\">"));
show('html_entity_decode', html_entity_decode('&lt;script&gt;&#39;'));
show('htmlspecialchars_decode', htmlspecialchars_decode('&lt;script&gt;'));
show('strip_tags text', strip_tags('a<script>x</script>b<img src=x onerror=y>c'));
show('strip_tags keeps quotes and >', strip_tags('" onmouseover="x" > & <'));
show('strip_tags allowed tag keeps attributes', strip_tags('<b onclick="x">t</b>', '<b>'));
show('nl2br escapes nothing', nl2br("<i>a\nb"));

// 7. exit/die with a string prints it before ending (slice 8 call 6)
show('exit string', shell_exec(escapeshellarg(PHP_BINARY) . ' -n -r ' . escapeshellarg('exit("<b>bye</b>");')));
show('exit int', shell_exec(escapeshellarg(PHP_BINARY) . ' -n -r ' . escapeshellarg('exit(3);')));

// 8. header refuses a second header line (CRLF) since 5.1.2: warning text, under the CLI too
show('header CRLF', shell_exec(escapeshellarg(PHP_BINARY) . ' -n -d display_errors=stdout -r ' . escapeshellarg('header("Location: /a\r\nSet-Cookie: x=1"); echo "after";')));
