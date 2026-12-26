<?php
// php-map slice 15, fix round 1: counts cast tokens and coercion calls in the files named on stdin (one per line),
// by PHP's own tokenizer, so comments and strings are not counted. Run by casts-r1.py.
$n = ['T_INT_CAST' => 0, 'T_DOUBLE_CAST' => 0, 'T_BOOL_CAST' => 0, 'T_STRING_CAST' => 0, 'intval' => 0, 'floatval' => 0, 'doubleval' => 0];
foreach (array_filter(explode("\n", stream_get_contents(STDIN))) as $f) {
    $t = token_get_all(file_get_contents($f));
    foreach ($t as $i => $tok) {
        if (!is_array($tok)) continue;
        $name = token_name($tok[0]);
        if (isset($n[$name])) { $n[$name]++; continue; }
        if ($tok[0] === T_STRING && isset($n[strtolower($tok[1])])) {
            $prev = null;
            for ($j = $i - 1; $j >= 0; $j--) { if (is_array($t[$j]) && $t[$j][0] === T_WHITESPACE) continue; $prev = $t[$j]; break; }
            if (is_array($prev) && in_array($prev[0], [T_OBJECT_OPERATOR, T_NULLSAFE_OBJECT_OPERATOR, T_DOUBLE_COLON, T_FUNCTION], true)) continue;
            for ($j = $i + 1; $j < count($t); $j++) { if (is_array($t[$j]) && $t[$j][0] === T_WHITESPACE) continue; if ($t[$j] === '(') $n[strtolower($tok[1])]++; break; }
        }
    }
}
echo json_encode($n), "\n";
