<?php
enum Suit: string {
    case H = "h";
    const X = self::H;
    public function run($c) { exec($c); }   // L5
}
function g($c) { exec($c); }   // L7
