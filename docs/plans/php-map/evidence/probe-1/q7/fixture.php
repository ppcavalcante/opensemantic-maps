<?php
namespace App\Svc;
exec('top');                                  // L3 top-level
function fn1($c) { exec($c); }                // L4 function
class K {
    public function m($c) { exec($c); }       // L6 method
    public static function s($c) {
        $cl = function () use ($c) { exec($c); };   // L8 closure in static method
        $ar = fn($x) => exec($x);                   // L9 arrow fn
    }
    public $p = 1;
}
$top = function ($c) { exec($c); };           // L13 top-level closure
$af = fn($c) => exec($c);                     // L14 top-level arrow
interface I { }
trait T { function t($c) { exec($c); } }      // L16 trait method
enum E: string { case A = 'a'; public function e($c) { exec($c); } }  // L17 enum method
$o = new class { function an($c) { exec($c); } };  // L18 anonymous class method
function outer($c) { function inner($c) { exec($c); } }  // L19 nested function decl
if (true) { exec('in-if'); }                  // L20 top-level block
