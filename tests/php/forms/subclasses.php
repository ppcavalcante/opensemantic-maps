<?php
// php-map P33, P33b (C44, C84): a typed receiver of a bases= subclass that inherits the member is a point; one that redeclares it (in the pinned surface SplTempFileObject redeclares __construct only) is not
// ruleid: poi-php-source-file-read--SPL-SplFileObject-fread
function a(SplTempFileObject $f) { return $f->fread(10); }
// ruleid: poi-php-source-file-read--SPL-SplFileObject-fread
function b(SplFileObject $f) { return $f->fread(10); }
// ok: poi-php-source-file-read--SPL-SplFileObject-fread
function c(SplFileInfo $f) { return $f->fread(10); }
// ok: poi-php-sink-file-read--SPL-SplFileObject-____construct
function d(SplTempFileObject $f) { $f->__construct(); }
// ruleid: poi-php-sink-file-read--SPL-SplFileObject-____construct
function e(SplFileObject $f) { $f->__construct('x'); }
// ok: poi-php-sink-file-read--SPL-SplFileObject-____construct
class T1 extends SplTempFileObject { function __construct() { parent::__construct(); } }
// ruleid: poi-php-sink-file-read--SPL-SplFileObject-____construct
class T2 extends SplFileObject { function __construct($p) { parent::__construct($p); } }
