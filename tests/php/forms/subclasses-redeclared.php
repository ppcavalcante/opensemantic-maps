<?php
// php-map P33b (C84): over tests/tools/fixtures/php-map/spl-surface.txt, where SplTempFileObject redeclares fgets, the walk stops there
// ok: poi-php-source-file-read--SPL-SplFileObject-fgets
function a(SplTempFileObject $f) { return $f->fgets(); }
// ruleid: poi-php-source-file-read--SPL-SplFileObject-fgets
function b(SplFileObject $f) { return $f->fgets(); }
// ok: poi-php-source-file-read--SPL-SplFileObject-fgets
function c() { return (new SplTempFileObject())->fgets(); }
// ruleid: poi-php-source-file-read--SPL-SplFileObject-fgets
function d() { return (new SplFileObject('x'))->fgets(); }
