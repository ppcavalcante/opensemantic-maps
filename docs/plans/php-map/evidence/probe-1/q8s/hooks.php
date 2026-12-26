<?php
class U {
    public string $name {
        set(string $v) { $this->name = strtolower($v); }
        get => strtoupper($this->name);
    }
    public private(set) int $n = 0;
}
function f($c) { exec($c); }   // L9
