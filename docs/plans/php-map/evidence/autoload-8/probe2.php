<?php
$hit = [];
spl_autoload_register(function ($c) use (&$hit) { $hit[] = $c; });
$cases = [
  'new ReflectionMethod' => fn() => new ReflectionMethod('M1', 'm'),
  'constant(C::X)'       => fn() => constant('M2::X'),
  'call_user_func(C::m)' => fn() => call_user_func('M3::m'),
];
foreach ($cases as $name => $f) { $hit = []; try { @$f(); } catch (Throwable $e) {} printf("%-24s %s\n", $name, $hit ? 'autoload ' . implode(',', $hit) : 'no autoload'); }
