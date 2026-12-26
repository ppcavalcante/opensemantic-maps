<?php
// php-map slice 8 fix round 1: which group-8 calls run the registered autoloaders on a class-name string
$hit = [];
spl_autoload_register(function ($c) use (&$hit) { $hit[] = $c; });
$cases = [
  'class_exists'      => fn() => class_exists('P1'),
  'interface_exists'  => fn() => interface_exists('P2'),
  'trait_exists'      => fn() => trait_exists('P3'),
  'enum_exists'       => fn() => enum_exists('P4'),
  'method_exists'     => fn() => method_exists('P5', 'm'),
  'property_exists'   => fn() => property_exists('P6', 'p'),
  'is_a(allow_string)'=> fn() => is_a('P7', 'Q7', true),
  'is_a(no allow_string)' => fn() => is_a('P7b', 'Q7b'),
  'is_subclass_of'    => fn() => is_subclass_of('P8', 'Q8'),
  'get_class_methods' => fn() => get_class_methods('P9'),
  'get_parent_class'  => fn() => get_parent_class('P10'),
  'get_class_vars'    => fn() => get_class_vars('P11'),
  'class_alias'       => fn() => class_alias('P12', 'A12'),
  'defined(Class::C)' => fn() => defined('P13::C'),
  'get_object_vars'   => fn() => 0,
  'new ReflectionClass' => fn() => new ReflectionClass('P14'),
  'new ReflectionEnum' => fn() => new ReflectionEnum('P15'),
  'new ReflectionEnumUnitCase' => fn() => new ReflectionEnumUnitCase('P16', 'X'),
  'new ReflectionEnumBackedCase' => fn() => new ReflectionEnumBackedCase('P17', 'X'),
  'new ReflectionParameter' => fn() => new ReflectionParameter(['P18', 'm'], 0),
  'new ReflectionObject' => fn() => 0,
];
foreach ($cases as $name => $f) {
  $hit = [];
  try { @$f(); } catch (Throwable $e) {}
  printf("%-30s %s\n", $name, $hit ? 'autoload ' . implode(',', $hit) : 'no autoload');
}
