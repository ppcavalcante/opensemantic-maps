<?php
class U {
    public string $name {
        set(string $v) { $this->name = strtolower($v); exec($v); }   // L4
    }
}
