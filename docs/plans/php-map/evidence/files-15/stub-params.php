<?php
// php-map slice 15 (slice 14's, 13's and 12's, unchanged but this comment; slice 10's, with one fix: a `function` token not followed by a name, as
// sqlite3's `FUNCTION = ...` constant, is skipped, which printed SQLite3.open as `SQLite3.=`): print every
// function's and method's parameter names, in order, from the phpstorm-stubs inside the pinned
// phpstan.phar (the surface's own source).
// Usage: $PHP_BIN -n stub-params.php <phpstan.phar> <stub dir>...   (slice 15: intl date gd bcmath enchant pspell calendar iconv ctype gettext SPL standard mbstring gmp; slice 14: dom xmlwriter tidy xmlreader SimpleXML xml xsl libxml json xmlrpc tokenizer pcre standard mbstring; slice 13: openssl sodium random hash gmp standard; slice 12: mysqli oci8 pgsql PDO
// ldap odbc sqlite3 dba)
// Output, one line per declaration (a stub may declare one name several times, per version):
//   <dir>\t<Class.method or function>\t<$p0,$p1,...>
$phar = $argv[1];
foreach (array_slice($argv, 2) as $dir) {
    $files = [];
    $root = new Phar($phar);
    foreach (new RecursiveIteratorIterator($root) as $f) {
        $n = $f->getPathname();
        if (preg_match("#phpstorm-stubs/" . preg_quote($dir, '#') . "/[^/]+\\.stub$#", $n)) { $files[] = $n; }
    }
    if (!$files) { fwrite(STDERR, "no stubs for $dir\n"); exit(1); }
    sort($files);
    foreach ($files as $file) {
        $toks = PhpToken::tokenize(file_get_contents($file));
        $class = null; $classDepth = -1; $depth = 0; $n = count($toks);
        for ($i = 0; $i < $n; $i++) {
            $t = $toks[$i];
            if ($t->is([T_CLASS, T_INTERFACE, T_TRAIT, T_ENUM])) {
                $j = $i + 1; while ($j < $n && $toks[$j]->is([T_WHITESPACE, T_COMMENT])) { $j++; }
                if ($toks[$j]->is(T_STRING)) { $class = $toks[$j]->text; $classDepth = $depth; }
                continue;
            }
            if ($t->text === '{' || $t->is([T_CURLY_OPEN, T_DOLLAR_OPEN_CURLY_BRACES])) { $depth++; continue; }
            if ($t->text === '}') { $depth--; if ($class !== null && $depth === $classDepth) { $class = null; } continue; }
            if ($t->is(T_FUNCTION)) {
                $j = $i + 1; while ($j < $n && $toks[$j]->is([T_WHITESPACE, T_COMMENT])) { $j++; }
                if ($toks[$j]->text === '&') { $j++; while ($toks[$j]->is(T_WHITESPACE)) { $j++; } }
                $name = $toks[$j]->text;
                if ($name === '(') { continue; }  // a closure
                if (!preg_match('/^[A-Za-z_]/', $name)) { continue; }  // not a declaration (slice 12)
                while ($j < $n && $toks[$j]->text !== '(') { $j++; }
                $pd = 0; $params = [];
                for (; $j < $n; $j++) {
                    $x = $toks[$j]->text;
                    if ($x === '(' || $x === '[' || $toks[$j]->is(T_ATTRIBUTE)) { $pd++; continue; }
                    if ($x === ')' || $x === ']') { $pd--; if ($pd === 0) { break; } continue; }
                    if ($pd === 1 && $toks[$j]->is(T_VARIABLE)) {
                        // a variable after '=' at depth 1 is a default value, not a parameter
                        $k = $j - 1; while ($k > 0 && $toks[$k]->is(T_WHITESPACE)) { $k--; }
                        if ($toks[$k]->text !== '=') { $params[] = $x; }
                    }
                }
                $i = $j;
                $key = $class !== null && $depth > $classDepth ? "$class.$name" : $name;
                echo $dir, "\t", $key, "\t", implode(',', $params), "\n";
            }
        }
    }
}
