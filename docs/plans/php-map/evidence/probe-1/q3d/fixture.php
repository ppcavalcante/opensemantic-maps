<?php
function a(PDO $db, $q, PDOStatement $t) {
    $st = $db->prepare($q); $st->execute();   // L3 method result
    $t->execute();                            // L4 typed param
    $db->prepare($q)->execute();              // L5 chain
}
function b(SplFileObject $f, SplFileInfo $i) {
    $f->getRealPath();                        // L8 subtype receiver
    $i->getRealPath();                        // L9 exact
}
