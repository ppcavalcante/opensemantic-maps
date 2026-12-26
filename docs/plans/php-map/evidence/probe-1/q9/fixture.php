<?php
namespace Bench;
use PDO;
class C0 {
    private $p0;
    public function m0(PDO $o, $a, $b) {
        $x = curl_exec($a, $b);
        $y = $o->prepare($a);
        $z = new ZipArchive($b);
        if ($x && strlen($a) > 0) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p0[$k] = htmlspecialchars($v); }
        return $this->helper0($x, $y, $z);
    }
    private function helper0($x, $y, $z) { return [$x, $y, $z]; }
}
class C1 {
    private $p1;
    public function m1(ZipArchive $o, $a, $b) {
        $x = shell_exec($a, $b);
        $y = $o->extractTo($a);
        $z = new SimpleXMLElement($b);
        if ($x && strlen($a) > 1) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p1[$k] = htmlspecialchars($v); }
        return $this->helper1($x, $y, $z);
    }
    private function helper1($x, $y, $z) { return [$x, $y, $z]; }
}
class C2 {
    private $p2;
    public function m2(SoapClient $o, $a, $b) {
        $x = md5($a, $b);
        $y = $o->__call($a);
        $z = new DOMDocument($b);
        if ($x && strlen($a) > 2) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p2[$k] = htmlspecialchars($v); }
        return $this->helper2($x, $y, $z);
    }
    private function helper2($x, $y, $z) { return [$x, $y, $z]; }
}
class C3 {
    private $p3;
    public function m3(mysqli $o, $a, $b) {
        $x = shell_exec($a, $b);
        $y = $o->query($a);
        $z = new SimpleXMLElement($b);
        if ($x && strlen($a) > 3) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p3[$k] = htmlspecialchars($v); }
        return $this->helper3($x, $y, $z);
    }
    private function helper3($x, $y, $z) { return [$x, $y, $z]; }
}
class C4 {
    private $p4;
    public function m4(PDO $o, $a, $b) {
        $x = preg_replace($a, $b);
        $y = $o->query($a);
        $z = new DOMDocument($b);
        if ($x && strlen($a) > 4) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p4[$k] = htmlspecialchars($v); }
        return $this->helper4($x, $y, $z);
    }
    private function helper4($x, $y, $z) { return [$x, $y, $z]; }
}
class C5 {
    private $p5;
    public function m5(DOMDocument $o, $a, $b) {
        $x = curl_init($a, $b);
        $y = $o->loadXML($a);
        $z = new PDO($b);
        if ($x && strlen($a) > 5) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p5[$k] = htmlspecialchars($v); }
        return $this->helper5($x, $y, $z);
    }
    private function helper5($x, $y, $z) { return [$x, $y, $z]; }
}
class C6 {
    private $p6;
    public function m6(SoapClient $o, $a, $b) {
        $x = fopen($a, $b);
        $y = $o->__call($a);
        $z = new DateTime($b);
        if ($x && strlen($a) > 6) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p6[$k] = htmlspecialchars($v); }
        return $this->helper6($x, $y, $z);
    }
    private function helper6($x, $y, $z) { return [$x, $y, $z]; }
}
class C7 {
    private $p7;
    public function m7(PharData $o, $a, $b) {
        $x = shell_exec($a, $b);
        $y = $o->extractTo($a);
        $z = new SoapClient($b);
        if ($x && strlen($a) > 7) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p7[$k] = htmlspecialchars($v); }
        return $this->helper7($x, $y, $z);
    }
    private function helper7($x, $y, $z) { return [$x, $y, $z]; }
}
class C8 {
    private $p8;
    public function m8(PDO $o, $a, $b) {
        $x = exec($a, $b);
        $y = $o->query($a);
        $z = new PDO($b);
        if ($x && strlen($a) > 8) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p8[$k] = htmlspecialchars($v); }
        return $this->helper8($x, $y, $z);
    }
    private function helper8($x, $y, $z) { return [$x, $y, $z]; }
}
class C9 {
    private $p9;
    public function m9(ReflectionClass $o, $a, $b) {
        $x = exec($a, $b);
        $y = $o->newInstance($a);
        $z = new DOMDocument($b);
        if ($x && strlen($a) > 9) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p9[$k] = htmlspecialchars($v); }
        return $this->helper9($x, $y, $z);
    }
    private function helper9($x, $y, $z) { return [$x, $y, $z]; }
}
class C10 {
    private $p10;
    public function m10(mysqli $o, $a, $b) {
        $x = rmdir($a, $b);
        $y = $o->query($a);
        $z = new PDO($b);
        if ($x && strlen($a) > 10) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p10[$k] = htmlspecialchars($v); }
        return $this->helper10($x, $y, $z);
    }
    private function helper10($x, $y, $z) { return [$x, $y, $z]; }
}
class C11 {
    private $p11;
    public function m11(ReflectionClass $o, $a, $b) {
        $x = file_put_contents($a, $b);
        $y = $o->newInstance($a);
        $z = new SimpleXMLElement($b);
        if ($x && strlen($a) > 11) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p11[$k] = htmlspecialchars($v); }
        return $this->helper11($x, $y, $z);
    }
    private function helper11($x, $y, $z) { return [$x, $y, $z]; }
}
class C12 {
    private $p12;
    public function m12(SoapClient $o, $a, $b) {
        $x = base64_decode($a, $b);
        $y = $o->__call($a);
        $z = new DateTime($b);
        if ($x && strlen($a) > 12) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p12[$k] = htmlspecialchars($v); }
        return $this->helper12($x, $y, $z);
    }
    private function helper12($x, $y, $z) { return [$x, $y, $z]; }
}
class C13 {
    private $p13;
    public function m13(SplFileObject $o, $a, $b) {
        $x = file_put_contents($a, $b);
        $y = $o->fwrite($a);
        $z = new DateTime($b);
        if ($x && strlen($a) > 13) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p13[$k] = htmlspecialchars($v); }
        return $this->helper13($x, $y, $z);
    }
    private function helper13($x, $y, $z) { return [$x, $y, $z]; }
}
class C14 {
    private $p14;
    public function m14(SoapClient $o, $a, $b) {
        $x = unlink($a, $b);
        $y = $o->__call($a);
        $z = new PDO($b);
        if ($x && strlen($a) > 14) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p14[$k] = htmlspecialchars($v); }
        return $this->helper14($x, $y, $z);
    }
    private function helper14($x, $y, $z) { return [$x, $y, $z]; }
}
class C15 {
    private $p15;
    public function m15(DOMDocument $o, $a, $b) {
        $x = parse_str($a, $b);
        $y = $o->loadXML($a);
        $z = new ReflectionClass($b);
        if ($x && strlen($a) > 15) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p15[$k] = htmlspecialchars($v); }
        return $this->helper15($x, $y, $z);
    }
    private function helper15($x, $y, $z) { return [$x, $y, $z]; }
}
class C16 {
    private $p16;
    public function m16(PDO $o, $a, $b) {
        $x = proc_open($a, $b);
        $y = $o->exec($a);
        $z = new mysqli($b);
        if ($x && strlen($a) > 16) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p16[$k] = htmlspecialchars($v); }
        return $this->helper16($x, $y, $z);
    }
    private function helper16($x, $y, $z) { return [$x, $y, $z]; }
}
class C17 {
    private $p17;
    public function m17(PDO $o, $a, $b) {
        $x = move_uploaded_file($a, $b);
        $y = $o->exec($a);
        $z = new SoapClient($b);
        if ($x && strlen($a) > 17) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p17[$k] = htmlspecialchars($v); }
        return $this->helper17($x, $y, $z);
    }
    private function helper17($x, $y, $z) { return [$x, $y, $z]; }
}
class C18 {
    private $p18;
    public function m18(ReflectionClass $o, $a, $b) {
        $x = assert($a, $b);
        $y = $o->newInstance($a);
        $z = new DOMDocument($b);
        if ($x && strlen($a) > 18) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p18[$k] = htmlspecialchars($v); }
        return $this->helper18($x, $y, $z);
    }
    private function helper18($x, $y, $z) { return [$x, $y, $z]; }
}
class C19 {
    private $p19;
    public function m19(ReflectionClass $o, $a, $b) {
        $x = parse_str($a, $b);
        $y = $o->newInstance($a);
        $z = new DateTime($b);
        if ($x && strlen($a) > 19) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p19[$k] = htmlspecialchars($v); }
        return $this->helper19($x, $y, $z);
    }
    private function helper19($x, $y, $z) { return [$x, $y, $z]; }
}
class C20 {
    private $p20;
    public function m20(ZipArchive $o, $a, $b) {
        $x = unlink($a, $b);
        $y = $o->extractTo($a);
        $z = new PharData($b);
        if ($x && strlen($a) > 20) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p20[$k] = htmlspecialchars($v); }
        return $this->helper20($x, $y, $z);
    }
    private function helper20($x, $y, $z) { return [$x, $y, $z]; }
}
class C21 {
    private $p21;
    public function m21(SoapClient $o, $a, $b) {
        $x = extract($a, $b);
        $y = $o->__call($a);
        $z = new ReflectionClass($b);
        if ($x && strlen($a) > 21) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p21[$k] = htmlspecialchars($v); }
        return $this->helper21($x, $y, $z);
    }
    private function helper21($x, $y, $z) { return [$x, $y, $z]; }
}
class C22 {
    private $p22;
    public function m22(DOMDocument $o, $a, $b) {
        $x = curl_exec($a, $b);
        $y = $o->loadXML($a);
        $z = new PDO($b);
        if ($x && strlen($a) > 22) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p22[$k] = htmlspecialchars($v); }
        return $this->helper22($x, $y, $z);
    }
    private function helper22($x, $y, $z) { return [$x, $y, $z]; }
}
class C23 {
    private $p23;
    public function m23(SoapClient $o, $a, $b) {
        $x = file_put_contents($a, $b);
        $y = $o->__call($a);
        $z = new DOMDocument($b);
        if ($x && strlen($a) > 23) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p23[$k] = htmlspecialchars($v); }
        return $this->helper23($x, $y, $z);
    }
    private function helper23($x, $y, $z) { return [$x, $y, $z]; }
}
class C24 {
    private $p24;
    public function m24(DOMDocument $o, $a, $b) {
        $x = header($a, $b);
        $y = $o->loadXML($a);
        $z = new SplFileObject($b);
        if ($x && strlen($a) > 24) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p24[$k] = htmlspecialchars($v); }
        return $this->helper24($x, $y, $z);
    }
    private function helper24($x, $y, $z) { return [$x, $y, $z]; }
}
class C25 {
    private $p25;
    public function m25(SplFileObject $o, $a, $b) {
        $x = base64_decode($a, $b);
        $y = $o->fwrite($a);
        $z = new SoapClient($b);
        if ($x && strlen($a) > 25) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p25[$k] = htmlspecialchars($v); }
        return $this->helper25($x, $y, $z);
    }
    private function helper25($x, $y, $z) { return [$x, $y, $z]; }
}
class C26 {
    private $p26;
    public function m26(PDO $o, $a, $b) {
        $x = unserialize($a, $b);
        $y = $o->exec($a);
        $z = new ReflectionClass($b);
        if ($x && strlen($a) > 26) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p26[$k] = htmlspecialchars($v); }
        return $this->helper26($x, $y, $z);
    }
    private function helper26($x, $y, $z) { return [$x, $y, $z]; }
}
class C27 {
    private $p27;
    public function m27(PDO $o, $a, $b) {
        $x = readfile($a, $b);
        $y = $o->exec($a);
        $z = new SplFileObject($b);
        if ($x && strlen($a) > 27) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p27[$k] = htmlspecialchars($v); }
        return $this->helper27($x, $y, $z);
    }
    private function helper27($x, $y, $z) { return [$x, $y, $z]; }
}
class C28 {
    private $p28;
    public function m28(ReflectionClass $o, $a, $b) {
        $x = parse_str($a, $b);
        $y = $o->newInstance($a);
        $z = new DOMDocument($b);
        if ($x && strlen($a) > 28) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p28[$k] = htmlspecialchars($v); }
        return $this->helper28($x, $y, $z);
    }
    private function helper28($x, $y, $z) { return [$x, $y, $z]; }
}
class C29 {
    private $p29;
    public function m29(SplFileObject $o, $a, $b) {
        $x = md5($a, $b);
        $y = $o->fwrite($a);
        $z = new PDO($b);
        if ($x && strlen($a) > 29) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p29[$k] = htmlspecialchars($v); }
        return $this->helper29($x, $y, $z);
    }
    private function helper29($x, $y, $z) { return [$x, $y, $z]; }
}
class C30 {
    private $p30;
    public function m30(SoapClient $o, $a, $b) {
        $x = system($a, $b);
        $y = $o->__call($a);
        $z = new mysqli($b);
        if ($x && strlen($a) > 30) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p30[$k] = htmlspecialchars($v); }
        return $this->helper30($x, $y, $z);
    }
    private function helper30($x, $y, $z) { return [$x, $y, $z]; }
}
class C31 {
    private $p31;
    public function m31(PharData $o, $a, $b) {
        $x = curl_exec($a, $b);
        $y = $o->extractTo($a);
        $z = new PharData($b);
        if ($x && strlen($a) > 31) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p31[$k] = htmlspecialchars($v); }
        return $this->helper31($x, $y, $z);
    }
    private function helper31($x, $y, $z) { return [$x, $y, $z]; }
}
class C32 {
    private $p32;
    public function m32(DOMDocument $o, $a, $b) {
        $x = mail($a, $b);
        $y = $o->loadXML($a);
        $z = new SplFileObject($b);
        if ($x && strlen($a) > 32) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p32[$k] = htmlspecialchars($v); }
        return $this->helper32($x, $y, $z);
    }
    private function helper32($x, $y, $z) { return [$x, $y, $z]; }
}
class C33 {
    private $p33;
    public function m33(PDO $o, $a, $b) {
        $x = sha1($a, $b);
        $y = $o->prepare($a);
        $z = new DateTime($b);
        if ($x && strlen($a) > 33) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p33[$k] = htmlspecialchars($v); }
        return $this->helper33($x, $y, $z);
    }
    private function helper33($x, $y, $z) { return [$x, $y, $z]; }
}
class C34 {
    private $p34;
    public function m34(PDO $o, $a, $b) {
        $x = readfile($a, $b);
        $y = $o->query($a);
        $z = new DateTime($b);
        if ($x && strlen($a) > 34) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p34[$k] = htmlspecialchars($v); }
        return $this->helper34($x, $y, $z);
    }
    private function helper34($x, $y, $z) { return [$x, $y, $z]; }
}
class C35 {
    private $p35;
    public function m35(ReflectionClass $o, $a, $b) {
        $x = assert($a, $b);
        $y = $o->newInstance($a);
        $z = new ReflectionClass($b);
        if ($x && strlen($a) > 35) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p35[$k] = htmlspecialchars($v); }
        return $this->helper35($x, $y, $z);
    }
    private function helper35($x, $y, $z) { return [$x, $y, $z]; }
}
class C36 {
    private $p36;
    public function m36(mysqli $o, $a, $b) {
        $x = mkdir($a, $b);
        $y = $o->query($a);
        $z = new ReflectionClass($b);
        if ($x && strlen($a) > 36) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p36[$k] = htmlspecialchars($v); }
        return $this->helper36($x, $y, $z);
    }
    private function helper36($x, $y, $z) { return [$x, $y, $z]; }
}
class C37 {
    private $p37;
    public function m37(SplFileObject $o, $a, $b) {
        $x = extract($a, $b);
        $y = $o->fwrite($a);
        $z = new PharData($b);
        if ($x && strlen($a) > 37) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p37[$k] = htmlspecialchars($v); }
        return $this->helper37($x, $y, $z);
    }
    private function helper37($x, $y, $z) { return [$x, $y, $z]; }
}
class C38 {
    private $p38;
    public function m38(SplFileObject $o, $a, $b) {
        $x = unserialize($a, $b);
        $y = $o->fwrite($a);
        $z = new mysqli($b);
        if ($x && strlen($a) > 38) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p38[$k] = htmlspecialchars($v); }
        return $this->helper38($x, $y, $z);
    }
    private function helper38($x, $y, $z) { return [$x, $y, $z]; }
}
class C39 {
    private $p39;
    public function m39(ReflectionClass $o, $a, $b) {
        $x = curl_init($a, $b);
        $y = $o->newInstance($a);
        $z = new PDO($b);
        if ($x && strlen($a) > 39) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p39[$k] = htmlspecialchars($v); }
        return $this->helper39($x, $y, $z);
    }
    private function helper39($x, $y, $z) { return [$x, $y, $z]; }
}
class C40 {
    private $p40;
    public function m40(DOMDocument $o, $a, $b) {
        $x = include_path($a, $b);
        $y = $o->loadXML($a);
        $z = new ReflectionClass($b);
        if ($x && strlen($a) > 40) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p40[$k] = htmlspecialchars($v); }
        return $this->helper40($x, $y, $z);
    }
    private function helper40($x, $y, $z) { return [$x, $y, $z]; }
}
class C41 {
    private $p41;
    public function m41(PDO $o, $a, $b) {
        $x = sha1($a, $b);
        $y = $o->prepare($a);
        $z = new ReflectionClass($b);
        if ($x && strlen($a) > 41) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p41[$k] = htmlspecialchars($v); }
        return $this->helper41($x, $y, $z);
    }
    private function helper41($x, $y, $z) { return [$x, $y, $z]; }
}
class C42 {
    private $p42;
    public function m42(mysqli $o, $a, $b) {
        $x = rmdir($a, $b);
        $y = $o->query($a);
        $z = new PDO($b);
        if ($x && strlen($a) > 42) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p42[$k] = htmlspecialchars($v); }
        return $this->helper42($x, $y, $z);
    }
    private function helper42($x, $y, $z) { return [$x, $y, $z]; }
}
class C43 {
    private $p43;
    public function m43(SoapClient $o, $a, $b) {
        $x = extract($a, $b);
        $y = $o->__call($a);
        $z = new SoapClient($b);
        if ($x && strlen($a) > 43) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p43[$k] = htmlspecialchars($v); }
        return $this->helper43($x, $y, $z);
    }
    private function helper43($x, $y, $z) { return [$x, $y, $z]; }
}
class C44 {
    private $p44;
    public function m44(PharData $o, $a, $b) {
        $x = base64_decode($a, $b);
        $y = $o->extractTo($a);
        $z = new DateTime($b);
        if ($x && strlen($a) > 44) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p44[$k] = htmlspecialchars($v); }
        return $this->helper44($x, $y, $z);
    }
    private function helper44($x, $y, $z) { return [$x, $y, $z]; }
}
class C45 {
    private $p45;
    public function m45(ReflectionClass $o, $a, $b) {
        $x = rmdir($a, $b);
        $y = $o->newInstance($a);
        $z = new SimpleXMLElement($b);
        if ($x && strlen($a) > 45) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p45[$k] = htmlspecialchars($v); }
        return $this->helper45($x, $y, $z);
    }
    private function helper45($x, $y, $z) { return [$x, $y, $z]; }
}
class C46 {
    private $p46;
    public function m46(SplFileObject $o, $a, $b) {
        $x = rmdir($a, $b);
        $y = $o->fwrite($a);
        $z = new SoapClient($b);
        if ($x && strlen($a) > 46) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p46[$k] = htmlspecialchars($v); }
        return $this->helper46($x, $y, $z);
    }
    private function helper46($x, $y, $z) { return [$x, $y, $z]; }
}
class C47 {
    private $p47;
    public function m47(PDO $o, $a, $b) {
        $x = base64_decode($a, $b);
        $y = $o->query($a);
        $z = new ReflectionClass($b);
        if ($x && strlen($a) > 47) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p47[$k] = htmlspecialchars($v); }
        return $this->helper47($x, $y, $z);
    }
    private function helper47($x, $y, $z) { return [$x, $y, $z]; }
}
class C48 {
    private $p48;
    public function m48(PharData $o, $a, $b) {
        $x = include_path($a, $b);
        $y = $o->extractTo($a);
        $z = new PharData($b);
        if ($x && strlen($a) > 48) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p48[$k] = htmlspecialchars($v); }
        return $this->helper48($x, $y, $z);
    }
    private function helper48($x, $y, $z) { return [$x, $y, $z]; }
}
class C49 {
    private $p49;
    public function m49(SplFileObject $o, $a, $b) {
        $x = unserialize($a, $b);
        $y = $o->fwrite($a);
        $z = new PharData($b);
        if ($x && strlen($a) > 49) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p49[$k] = htmlspecialchars($v); }
        return $this->helper49($x, $y, $z);
    }
    private function helper49($x, $y, $z) { return [$x, $y, $z]; }
}
class C50 {
    private $p50;
    public function m50(PDO $o, $a, $b) {
        $x = include_path($a, $b);
        $y = $o->query($a);
        $z = new DateTime($b);
        if ($x && strlen($a) > 50) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p50[$k] = htmlspecialchars($v); }
        return $this->helper50($x, $y, $z);
    }
    private function helper50($x, $y, $z) { return [$x, $y, $z]; }
}
class C51 {
    private $p51;
    public function m51(PDO $o, $a, $b) {
        $x = base64_decode($a, $b);
        $y = $o->prepare($a);
        $z = new PharData($b);
        if ($x && strlen($a) > 51) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p51[$k] = htmlspecialchars($v); }
        return $this->helper51($x, $y, $z);
    }
    private function helper51($x, $y, $z) { return [$x, $y, $z]; }
}
class C52 {
    private $p52;
    public function m52(PDO $o, $a, $b) {
        $x = extract($a, $b);
        $y = $o->prepare($a);
        $z = new ZipArchive($b);
        if ($x && strlen($a) > 52) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p52[$k] = htmlspecialchars($v); }
        return $this->helper52($x, $y, $z);
    }
    private function helper52($x, $y, $z) { return [$x, $y, $z]; }
}
class C53 {
    private $p53;
    public function m53(ReflectionClass $o, $a, $b) {
        $x = include_path($a, $b);
        $y = $o->newInstance($a);
        $z = new mysqli($b);
        if ($x && strlen($a) > 53) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p53[$k] = htmlspecialchars($v); }
        return $this->helper53($x, $y, $z);
    }
    private function helper53($x, $y, $z) { return [$x, $y, $z]; }
}
class C54 {
    private $p54;
    public function m54(PDO $o, $a, $b) {
        $x = parse_str($a, $b);
        $y = $o->query($a);
        $z = new ZipArchive($b);
        if ($x && strlen($a) > 54) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p54[$k] = htmlspecialchars($v); }
        return $this->helper54($x, $y, $z);
    }
    private function helper54($x, $y, $z) { return [$x, $y, $z]; }
}
class C55 {
    private $p55;
    public function m55(PDO $o, $a, $b) {
        $x = extract($a, $b);
        $y = $o->exec($a);
        $z = new PDO($b);
        if ($x && strlen($a) > 55) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p55[$k] = htmlspecialchars($v); }
        return $this->helper55($x, $y, $z);
    }
    private function helper55($x, $y, $z) { return [$x, $y, $z]; }
}
class C56 {
    private $p56;
    public function m56(SoapClient $o, $a, $b) {
        $x = exec($a, $b);
        $y = $o->__call($a);
        $z = new mysqli($b);
        if ($x && strlen($a) > 56) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p56[$k] = htmlspecialchars($v); }
        return $this->helper56($x, $y, $z);
    }
    private function helper56($x, $y, $z) { return [$x, $y, $z]; }
}
class C57 {
    private $p57;
    public function m57(mysqli $o, $a, $b) {
        $x = fopen($a, $b);
        $y = $o->query($a);
        $z = new ZipArchive($b);
        if ($x && strlen($a) > 57) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p57[$k] = htmlspecialchars($v); }
        return $this->helper57($x, $y, $z);
    }
    private function helper57($x, $y, $z) { return [$x, $y, $z]; }
}
class C58 {
    private $p58;
    public function m58(PharData $o, $a, $b) {
        $x = proc_open($a, $b);
        $y = $o->extractTo($a);
        $z = new SoapClient($b);
        if ($x && strlen($a) > 58) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p58[$k] = htmlspecialchars($v); }
        return $this->helper58($x, $y, $z);
    }
    private function helper58($x, $y, $z) { return [$x, $y, $z]; }
}
class C59 {
    private $p59;
    public function m59(ZipArchive $o, $a, $b) {
        $x = passthru($a, $b);
        $y = $o->extractTo($a);
        $z = new SplFileObject($b);
        if ($x && strlen($a) > 59) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p59[$k] = htmlspecialchars($v); }
        return $this->helper59($x, $y, $z);
    }
    private function helper59($x, $y, $z) { return [$x, $y, $z]; }
}
class C60 {
    private $p60;
    public function m60(PDO $o, $a, $b) {
        $x = fopen($a, $b);
        $y = $o->prepare($a);
        $z = new ReflectionClass($b);
        if ($x && strlen($a) > 60) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p60[$k] = htmlspecialchars($v); }
        return $this->helper60($x, $y, $z);
    }
    private function helper60($x, $y, $z) { return [$x, $y, $z]; }
}
class C61 {
    private $p61;
    public function m61(PDO $o, $a, $b) {
        $x = header($a, $b);
        $y = $o->prepare($a);
        $z = new mysqli($b);
        if ($x && strlen($a) > 61) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p61[$k] = htmlspecialchars($v); }
        return $this->helper61($x, $y, $z);
    }
    private function helper61($x, $y, $z) { return [$x, $y, $z]; }
}
class C62 {
    private $p62;
    public function m62(ZipArchive $o, $a, $b) {
        $x = unserialize($a, $b);
        $y = $o->extractTo($a);
        $z = new SoapClient($b);
        if ($x && strlen($a) > 62) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p62[$k] = htmlspecialchars($v); }
        return $this->helper62($x, $y, $z);
    }
    private function helper62($x, $y, $z) { return [$x, $y, $z]; }
}
class C63 {
    private $p63;
    public function m63(SoapClient $o, $a, $b) {
        $x = md5($a, $b);
        $y = $o->__call($a);
        $z = new ZipArchive($b);
        if ($x && strlen($a) > 63) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p63[$k] = htmlspecialchars($v); }
        return $this->helper63($x, $y, $z);
    }
    private function helper63($x, $y, $z) { return [$x, $y, $z]; }
}
class C64 {
    private $p64;
    public function m64(PDO $o, $a, $b) {
        $x = unlink($a, $b);
        $y = $o->query($a);
        $z = new DOMDocument($b);
        if ($x && strlen($a) > 64) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p64[$k] = htmlspecialchars($v); }
        return $this->helper64($x, $y, $z);
    }
    private function helper64($x, $y, $z) { return [$x, $y, $z]; }
}
class C65 {
    private $p65;
    public function m65(SplFileObject $o, $a, $b) {
        $x = rmdir($a, $b);
        $y = $o->fwrite($a);
        $z = new DateTime($b);
        if ($x && strlen($a) > 65) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p65[$k] = htmlspecialchars($v); }
        return $this->helper65($x, $y, $z);
    }
    private function helper65($x, $y, $z) { return [$x, $y, $z]; }
}
class C66 {
    private $p66;
    public function m66(ZipArchive $o, $a, $b) {
        $x = shell_exec($a, $b);
        $y = $o->extractTo($a);
        $z = new mysqli($b);
        if ($x && strlen($a) > 66) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p66[$k] = htmlspecialchars($v); }
        return $this->helper66($x, $y, $z);
    }
    private function helper66($x, $y, $z) { return [$x, $y, $z]; }
}
class C67 {
    private $p67;
    public function m67(ReflectionClass $o, $a, $b) {
        $x = file_get_contents($a, $b);
        $y = $o->newInstance($a);
        $z = new PharData($b);
        if ($x && strlen($a) > 67) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p67[$k] = htmlspecialchars($v); }
        return $this->helper67($x, $y, $z);
    }
    private function helper67($x, $y, $z) { return [$x, $y, $z]; }
}
class C68 {
    private $p68;
    public function m68(DOMDocument $o, $a, $b) {
        $x = parse_str($a, $b);
        $y = $o->loadXML($a);
        $z = new PDO($b);
        if ($x && strlen($a) > 68) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p68[$k] = htmlspecialchars($v); }
        return $this->helper68($x, $y, $z);
    }
    private function helper68($x, $y, $z) { return [$x, $y, $z]; }
}
class C69 {
    private $p69;
    public function m69(mysqli $o, $a, $b) {
        $x = exec($a, $b);
        $y = $o->query($a);
        $z = new DOMDocument($b);
        if ($x && strlen($a) > 69) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p69[$k] = htmlspecialchars($v); }
        return $this->helper69($x, $y, $z);
    }
    private function helper69($x, $y, $z) { return [$x, $y, $z]; }
}
class C70 {
    private $p70;
    public function m70(PDO $o, $a, $b) {
        $x = system($a, $b);
        $y = $o->prepare($a);
        $z = new SplFileObject($b);
        if ($x && strlen($a) > 70) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p70[$k] = htmlspecialchars($v); }
        return $this->helper70($x, $y, $z);
    }
    private function helper70($x, $y, $z) { return [$x, $y, $z]; }
}
class C71 {
    private $p71;
    public function m71(SoapClient $o, $a, $b) {
        $x = setcookie($a, $b);
        $y = $o->__call($a);
        $z = new ReflectionClass($b);
        if ($x && strlen($a) > 71) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p71[$k] = htmlspecialchars($v); }
        return $this->helper71($x, $y, $z);
    }
    private function helper71($x, $y, $z) { return [$x, $y, $z]; }
}
class C72 {
    private $p72;
    public function m72(DOMDocument $o, $a, $b) {
        $x = base64_decode($a, $b);
        $y = $o->loadXML($a);
        $z = new DateTime($b);
        if ($x && strlen($a) > 72) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p72[$k] = htmlspecialchars($v); }
        return $this->helper72($x, $y, $z);
    }
    private function helper72($x, $y, $z) { return [$x, $y, $z]; }
}
class C73 {
    private $p73;
    public function m73(ReflectionClass $o, $a, $b) {
        $x = unserialize($a, $b);
        $y = $o->newInstance($a);
        $z = new DateTime($b);
        if ($x && strlen($a) > 73) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p73[$k] = htmlspecialchars($v); }
        return $this->helper73($x, $y, $z);
    }
    private function helper73($x, $y, $z) { return [$x, $y, $z]; }
}
class C74 {
    private $p74;
    public function m74(ReflectionClass $o, $a, $b) {
        $x = mail($a, $b);
        $y = $o->newInstance($a);
        $z = new PDO($b);
        if ($x && strlen($a) > 74) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p74[$k] = htmlspecialchars($v); }
        return $this->helper74($x, $y, $z);
    }
    private function helper74($x, $y, $z) { return [$x, $y, $z]; }
}
class C75 {
    private $p75;
    public function m75(DOMDocument $o, $a, $b) {
        $x = header($a, $b);
        $y = $o->loadXML($a);
        $z = new PharData($b);
        if ($x && strlen($a) > 75) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p75[$k] = htmlspecialchars($v); }
        return $this->helper75($x, $y, $z);
    }
    private function helper75($x, $y, $z) { return [$x, $y, $z]; }
}
class C76 {
    private $p76;
    public function m76(SplFileObject $o, $a, $b) {
        $x = header($a, $b);
        $y = $o->fwrite($a);
        $z = new DOMDocument($b);
        if ($x && strlen($a) > 76) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p76[$k] = htmlspecialchars($v); }
        return $this->helper76($x, $y, $z);
    }
    private function helper76($x, $y, $z) { return [$x, $y, $z]; }
}
class C77 {
    private $p77;
    public function m77(PDO $o, $a, $b) {
        $x = move_uploaded_file($a, $b);
        $y = $o->query($a);
        $z = new mysqli($b);
        if ($x && strlen($a) > 77) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p77[$k] = htmlspecialchars($v); }
        return $this->helper77($x, $y, $z);
    }
    private function helper77($x, $y, $z) { return [$x, $y, $z]; }
}
class C78 {
    private $p78;
    public function m78(PDO $o, $a, $b) {
        $x = file_get_contents($a, $b);
        $y = $o->prepare($a);
        $z = new PDO($b);
        if ($x && strlen($a) > 78) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p78[$k] = htmlspecialchars($v); }
        return $this->helper78($x, $y, $z);
    }
    private function helper78($x, $y, $z) { return [$x, $y, $z]; }
}
class C79 {
    private $p79;
    public function m79(ZipArchive $o, $a, $b) {
        $x = passthru($a, $b);
        $y = $o->extractTo($a);
        $z = new ZipArchive($b);
        if ($x && strlen($a) > 79) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p79[$k] = htmlspecialchars($v); }
        return $this->helper79($x, $y, $z);
    }
    private function helper79($x, $y, $z) { return [$x, $y, $z]; }
}
class C80 {
    private $p80;
    public function m80(ZipArchive $o, $a, $b) {
        $x = assert($a, $b);
        $y = $o->extractTo($a);
        $z = new mysqli($b);
        if ($x && strlen($a) > 80) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p80[$k] = htmlspecialchars($v); }
        return $this->helper80($x, $y, $z);
    }
    private function helper80($x, $y, $z) { return [$x, $y, $z]; }
}
class C81 {
    private $p81;
    public function m81(PDO $o, $a, $b) {
        $x = rmdir($a, $b);
        $y = $o->prepare($a);
        $z = new PharData($b);
        if ($x && strlen($a) > 81) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p81[$k] = htmlspecialchars($v); }
        return $this->helper81($x, $y, $z);
    }
    private function helper81($x, $y, $z) { return [$x, $y, $z]; }
}
class C82 {
    private $p82;
    public function m82(ZipArchive $o, $a, $b) {
        $x = popen($a, $b);
        $y = $o->extractTo($a);
        $z = new PDO($b);
        if ($x && strlen($a) > 82) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p82[$k] = htmlspecialchars($v); }
        return $this->helper82($x, $y, $z);
    }
    private function helper82($x, $y, $z) { return [$x, $y, $z]; }
}
class C83 {
    private $p83;
    public function m83(ReflectionClass $o, $a, $b) {
        $x = preg_replace($a, $b);
        $y = $o->newInstance($a);
        $z = new PDO($b);
        if ($x && strlen($a) > 83) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p83[$k] = htmlspecialchars($v); }
        return $this->helper83($x, $y, $z);
    }
    private function helper83($x, $y, $z) { return [$x, $y, $z]; }
}
class C84 {
    private $p84;
    public function m84(PharData $o, $a, $b) {
        $x = parse_str($a, $b);
        $y = $o->extractTo($a);
        $z = new DateTime($b);
        if ($x && strlen($a) > 84) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p84[$k] = htmlspecialchars($v); }
        return $this->helper84($x, $y, $z);
    }
    private function helper84($x, $y, $z) { return [$x, $y, $z]; }
}
class C85 {
    private $p85;
    public function m85(PharData $o, $a, $b) {
        $x = unserialize($a, $b);
        $y = $o->extractTo($a);
        $z = new SplFileObject($b);
        if ($x && strlen($a) > 85) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p85[$k] = htmlspecialchars($v); }
        return $this->helper85($x, $y, $z);
    }
    private function helper85($x, $y, $z) { return [$x, $y, $z]; }
}
class C86 {
    private $p86;
    public function m86(PharData $o, $a, $b) {
        $x = sha1($a, $b);
        $y = $o->extractTo($a);
        $z = new PDO($b);
        if ($x && strlen($a) > 86) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p86[$k] = htmlspecialchars($v); }
        return $this->helper86($x, $y, $z);
    }
    private function helper86($x, $y, $z) { return [$x, $y, $z]; }
}
class C87 {
    private $p87;
    public function m87(DOMDocument $o, $a, $b) {
        $x = file_get_contents($a, $b);
        $y = $o->loadXML($a);
        $z = new SoapClient($b);
        if ($x && strlen($a) > 87) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p87[$k] = htmlspecialchars($v); }
        return $this->helper87($x, $y, $z);
    }
    private function helper87($x, $y, $z) { return [$x, $y, $z]; }
}
class C88 {
    private $p88;
    public function m88(PDO $o, $a, $b) {
        $x = file_get_contents($a, $b);
        $y = $o->exec($a);
        $z = new PharData($b);
        if ($x && strlen($a) > 88) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p88[$k] = htmlspecialchars($v); }
        return $this->helper88($x, $y, $z);
    }
    private function helper88($x, $y, $z) { return [$x, $y, $z]; }
}
class C89 {
    private $p89;
    public function m89(DOMDocument $o, $a, $b) {
        $x = curl_exec($a, $b);
        $y = $o->loadXML($a);
        $z = new DateTime($b);
        if ($x && strlen($a) > 89) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p89[$k] = htmlspecialchars($v); }
        return $this->helper89($x, $y, $z);
    }
    private function helper89($x, $y, $z) { return [$x, $y, $z]; }
}
class C90 {
    private $p90;
    public function m90(SoapClient $o, $a, $b) {
        $x = shell_exec($a, $b);
        $y = $o->__call($a);
        $z = new DOMDocument($b);
        if ($x && strlen($a) > 90) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p90[$k] = htmlspecialchars($v); }
        return $this->helper90($x, $y, $z);
    }
    private function helper90($x, $y, $z) { return [$x, $y, $z]; }
}
class C91 {
    private $p91;
    public function m91(ZipArchive $o, $a, $b) {
        $x = sha1($a, $b);
        $y = $o->extractTo($a);
        $z = new SimpleXMLElement($b);
        if ($x && strlen($a) > 91) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p91[$k] = htmlspecialchars($v); }
        return $this->helper91($x, $y, $z);
    }
    private function helper91($x, $y, $z) { return [$x, $y, $z]; }
}
class C92 {
    private $p92;
    public function m92(PDO $o, $a, $b) {
        $x = rename($a, $b);
        $y = $o->query($a);
        $z = new PharData($b);
        if ($x && strlen($a) > 92) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p92[$k] = htmlspecialchars($v); }
        return $this->helper92($x, $y, $z);
    }
    private function helper92($x, $y, $z) { return [$x, $y, $z]; }
}
class C93 {
    private $p93;
    public function m93(DOMDocument $o, $a, $b) {
        $x = preg_replace($a, $b);
        $y = $o->loadXML($a);
        $z = new mysqli($b);
        if ($x && strlen($a) > 93) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p93[$k] = htmlspecialchars($v); }
        return $this->helper93($x, $y, $z);
    }
    private function helper93($x, $y, $z) { return [$x, $y, $z]; }
}
class C94 {
    private $p94;
    public function m94(PDO $o, $a, $b) {
        $x = proc_open($a, $b);
        $y = $o->query($a);
        $z = new DateTime($b);
        if ($x && strlen($a) > 94) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p94[$k] = htmlspecialchars($v); }
        return $this->helper94($x, $y, $z);
    }
    private function helper94($x, $y, $z) { return [$x, $y, $z]; }
}
class C95 {
    private $p95;
    public function m95(SplFileObject $o, $a, $b) {
        $x = include_path($a, $b);
        $y = $o->fwrite($a);
        $z = new PharData($b);
        if ($x && strlen($a) > 95) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p95[$k] = htmlspecialchars($v); }
        return $this->helper95($x, $y, $z);
    }
    private function helper95($x, $y, $z) { return [$x, $y, $z]; }
}
class C96 {
    private $p96;
    public function m96(PDO $o, $a, $b) {
        $x = rename($a, $b);
        $y = $o->prepare($a);
        $z = new DOMDocument($b);
        if ($x && strlen($a) > 96) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p96[$k] = htmlspecialchars($v); }
        return $this->helper96($x, $y, $z);
    }
    private function helper96($x, $y, $z) { return [$x, $y, $z]; }
}
class C97 {
    private $p97;
    public function m97(mysqli $o, $a, $b) {
        $x = fopen($a, $b);
        $y = $o->query($a);
        $z = new ZipArchive($b);
        if ($x && strlen($a) > 97) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p97[$k] = htmlspecialchars($v); }
        return $this->helper97($x, $y, $z);
    }
    private function helper97($x, $y, $z) { return [$x, $y, $z]; }
}
class C98 {
    private $p98;
    public function m98(DOMDocument $o, $a, $b) {
        $x = assert($a, $b);
        $y = $o->loadXML($a);
        $z = new ReflectionClass($b);
        if ($x && strlen($a) > 98) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p98[$k] = htmlspecialchars($v); }
        return $this->helper98($x, $y, $z);
    }
    private function helper98($x, $y, $z) { return [$x, $y, $z]; }
}
class C99 {
    private $p99;
    public function m99(SplFileObject $o, $a, $b) {
        $x = assert($a, $b);
        $y = $o->fwrite($a);
        $z = new ReflectionClass($b);
        if ($x && strlen($a) > 99) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p99[$k] = htmlspecialchars($v); }
        return $this->helper99($x, $y, $z);
    }
    private function helper99($x, $y, $z) { return [$x, $y, $z]; }
}
class C100 {
    private $p100;
    public function m100(SoapClient $o, $a, $b) {
        $x = readfile($a, $b);
        $y = $o->__call($a);
        $z = new ReflectionClass($b);
        if ($x && strlen($a) > 100) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p100[$k] = htmlspecialchars($v); }
        return $this->helper100($x, $y, $z);
    }
    private function helper100($x, $y, $z) { return [$x, $y, $z]; }
}
class C101 {
    private $p101;
    public function m101(mysqli $o, $a, $b) {
        $x = passthru($a, $b);
        $y = $o->query($a);
        $z = new PDO($b);
        if ($x && strlen($a) > 101) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p101[$k] = htmlspecialchars($v); }
        return $this->helper101($x, $y, $z);
    }
    private function helper101($x, $y, $z) { return [$x, $y, $z]; }
}
class C102 {
    private $p102;
    public function m102(PDO $o, $a, $b) {
        $x = popen($a, $b);
        $y = $o->exec($a);
        $z = new SplFileObject($b);
        if ($x && strlen($a) > 102) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p102[$k] = htmlspecialchars($v); }
        return $this->helper102($x, $y, $z);
    }
    private function helper102($x, $y, $z) { return [$x, $y, $z]; }
}
class C103 {
    private $p103;
    public function m103(PDO $o, $a, $b) {
        $x = assert($a, $b);
        $y = $o->prepare($a);
        $z = new ReflectionClass($b);
        if ($x && strlen($a) > 103) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p103[$k] = htmlspecialchars($v); }
        return $this->helper103($x, $y, $z);
    }
    private function helper103($x, $y, $z) { return [$x, $y, $z]; }
}
class C104 {
    private $p104;
    public function m104(mysqli $o, $a, $b) {
        $x = fopen($a, $b);
        $y = $o->query($a);
        $z = new SoapClient($b);
        if ($x && strlen($a) > 104) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p104[$k] = htmlspecialchars($v); }
        return $this->helper104($x, $y, $z);
    }
    private function helper104($x, $y, $z) { return [$x, $y, $z]; }
}
class C105 {
    private $p105;
    public function m105(PharData $o, $a, $b) {
        $x = sha1($a, $b);
        $y = $o->extractTo($a);
        $z = new mysqli($b);
        if ($x && strlen($a) > 105) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p105[$k] = htmlspecialchars($v); }
        return $this->helper105($x, $y, $z);
    }
    private function helper105($x, $y, $z) { return [$x, $y, $z]; }
}
class C106 {
    private $p106;
    public function m106(SplFileObject $o, $a, $b) {
        $x = rename($a, $b);
        $y = $o->fwrite($a);
        $z = new SoapClient($b);
        if ($x && strlen($a) > 106) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p106[$k] = htmlspecialchars($v); }
        return $this->helper106($x, $y, $z);
    }
    private function helper106($x, $y, $z) { return [$x, $y, $z]; }
}
class C107 {
    private $p107;
    public function m107(PDO $o, $a, $b) {
        $x = unlink($a, $b);
        $y = $o->exec($a);
        $z = new DateTime($b);
        if ($x && strlen($a) > 107) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p107[$k] = htmlspecialchars($v); }
        return $this->helper107($x, $y, $z);
    }
    private function helper107($x, $y, $z) { return [$x, $y, $z]; }
}
class C108 {
    private $p108;
    public function m108(PharData $o, $a, $b) {
        $x = readfile($a, $b);
        $y = $o->extractTo($a);
        $z = new SimpleXMLElement($b);
        if ($x && strlen($a) > 108) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p108[$k] = htmlspecialchars($v); }
        return $this->helper108($x, $y, $z);
    }
    private function helper108($x, $y, $z) { return [$x, $y, $z]; }
}
class C109 {
    private $p109;
    public function m109(PDO $o, $a, $b) {
        $x = curl_exec($a, $b);
        $y = $o->prepare($a);
        $z = new ReflectionClass($b);
        if ($x && strlen($a) > 109) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p109[$k] = htmlspecialchars($v); }
        return $this->helper109($x, $y, $z);
    }
    private function helper109($x, $y, $z) { return [$x, $y, $z]; }
}
class C110 {
    private $p110;
    public function m110(PDO $o, $a, $b) {
        $x = rename($a, $b);
        $y = $o->exec($a);
        $z = new PDO($b);
        if ($x && strlen($a) > 110) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p110[$k] = htmlspecialchars($v); }
        return $this->helper110($x, $y, $z);
    }
    private function helper110($x, $y, $z) { return [$x, $y, $z]; }
}
class C111 {
    private $p111;
    public function m111(DOMDocument $o, $a, $b) {
        $x = passthru($a, $b);
        $y = $o->loadXML($a);
        $z = new DOMDocument($b);
        if ($x && strlen($a) > 111) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p111[$k] = htmlspecialchars($v); }
        return $this->helper111($x, $y, $z);
    }
    private function helper111($x, $y, $z) { return [$x, $y, $z]; }
}
class C112 {
    private $p112;
    public function m112(PDO $o, $a, $b) {
        $x = parse_str($a, $b);
        $y = $o->prepare($a);
        $z = new SplFileObject($b);
        if ($x && strlen($a) > 112) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p112[$k] = htmlspecialchars($v); }
        return $this->helper112($x, $y, $z);
    }
    private function helper112($x, $y, $z) { return [$x, $y, $z]; }
}
class C113 {
    private $p113;
    public function m113(SplFileObject $o, $a, $b) {
        $x = shell_exec($a, $b);
        $y = $o->fwrite($a);
        $z = new PharData($b);
        if ($x && strlen($a) > 113) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p113[$k] = htmlspecialchars($v); }
        return $this->helper113($x, $y, $z);
    }
    private function helper113($x, $y, $z) { return [$x, $y, $z]; }
}
class C114 {
    private $p114;
    public function m114(PharData $o, $a, $b) {
        $x = include_path($a, $b);
        $y = $o->extractTo($a);
        $z = new DOMDocument($b);
        if ($x && strlen($a) > 114) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p114[$k] = htmlspecialchars($v); }
        return $this->helper114($x, $y, $z);
    }
    private function helper114($x, $y, $z) { return [$x, $y, $z]; }
}
class C115 {
    private $p115;
    public function m115(PDO $o, $a, $b) {
        $x = curl_exec($a, $b);
        $y = $o->exec($a);
        $z = new ReflectionClass($b);
        if ($x && strlen($a) > 115) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p115[$k] = htmlspecialchars($v); }
        return $this->helper115($x, $y, $z);
    }
    private function helper115($x, $y, $z) { return [$x, $y, $z]; }
}
class C116 {
    private $p116;
    public function m116(mysqli $o, $a, $b) {
        $x = curl_exec($a, $b);
        $y = $o->query($a);
        $z = new ZipArchive($b);
        if ($x && strlen($a) > 116) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p116[$k] = htmlspecialchars($v); }
        return $this->helper116($x, $y, $z);
    }
    private function helper116($x, $y, $z) { return [$x, $y, $z]; }
}
class C117 {
    private $p117;
    public function m117(ZipArchive $o, $a, $b) {
        $x = copy($a, $b);
        $y = $o->extractTo($a);
        $z = new mysqli($b);
        if ($x && strlen($a) > 117) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p117[$k] = htmlspecialchars($v); }
        return $this->helper117($x, $y, $z);
    }
    private function helper117($x, $y, $z) { return [$x, $y, $z]; }
}
class C118 {
    private $p118;
    public function m118(PharData $o, $a, $b) {
        $x = base64_decode($a, $b);
        $y = $o->extractTo($a);
        $z = new ZipArchive($b);
        if ($x && strlen($a) > 118) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p118[$k] = htmlspecialchars($v); }
        return $this->helper118($x, $y, $z);
    }
    private function helper118($x, $y, $z) { return [$x, $y, $z]; }
}
class C119 {
    private $p119;
    public function m119(SoapClient $o, $a, $b) {
        $x = preg_replace($a, $b);
        $y = $o->__call($a);
        $z = new mysqli($b);
        if ($x && strlen($a) > 119) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p119[$k] = htmlspecialchars($v); }
        return $this->helper119($x, $y, $z);
    }
    private function helper119($x, $y, $z) { return [$x, $y, $z]; }
}
class C120 {
    private $p120;
    public function m120(PDO $o, $a, $b) {
        $x = include_path($a, $b);
        $y = $o->exec($a);
        $z = new PDO($b);
        if ($x && strlen($a) > 120) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p120[$k] = htmlspecialchars($v); }
        return $this->helper120($x, $y, $z);
    }
    private function helper120($x, $y, $z) { return [$x, $y, $z]; }
}
class C121 {
    private $p121;
    public function m121(ZipArchive $o, $a, $b) {
        $x = exec($a, $b);
        $y = $o->extractTo($a);
        $z = new PharData($b);
        if ($x && strlen($a) > 121) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p121[$k] = htmlspecialchars($v); }
        return $this->helper121($x, $y, $z);
    }
    private function helper121($x, $y, $z) { return [$x, $y, $z]; }
}
class C122 {
    private $p122;
    public function m122(PDO $o, $a, $b) {
        $x = passthru($a, $b);
        $y = $o->query($a);
        $z = new DOMDocument($b);
        if ($x && strlen($a) > 122) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p122[$k] = htmlspecialchars($v); }
        return $this->helper122($x, $y, $z);
    }
    private function helper122($x, $y, $z) { return [$x, $y, $z]; }
}
class C123 {
    private $p123;
    public function m123(PDO $o, $a, $b) {
        $x = parse_str($a, $b);
        $y = $o->exec($a);
        $z = new PDO($b);
        if ($x && strlen($a) > 123) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p123[$k] = htmlspecialchars($v); }
        return $this->helper123($x, $y, $z);
    }
    private function helper123($x, $y, $z) { return [$x, $y, $z]; }
}
class C124 {
    private $p124;
    public function m124(mysqli $o, $a, $b) {
        $x = file_put_contents($a, $b);
        $y = $o->query($a);
        $z = new PharData($b);
        if ($x && strlen($a) > 124) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p124[$k] = htmlspecialchars($v); }
        return $this->helper124($x, $y, $z);
    }
    private function helper124($x, $y, $z) { return [$x, $y, $z]; }
}
class C125 {
    private $p125;
    public function m125(DOMDocument $o, $a, $b) {
        $x = proc_open($a, $b);
        $y = $o->loadXML($a);
        $z = new ZipArchive($b);
        if ($x && strlen($a) > 125) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p125[$k] = htmlspecialchars($v); }
        return $this->helper125($x, $y, $z);
    }
    private function helper125($x, $y, $z) { return [$x, $y, $z]; }
}
class C126 {
    private $p126;
    public function m126(SoapClient $o, $a, $b) {
        $x = proc_open($a, $b);
        $y = $o->__call($a);
        $z = new DateTime($b);
        if ($x && strlen($a) > 126) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p126[$k] = htmlspecialchars($v); }
        return $this->helper126($x, $y, $z);
    }
    private function helper126($x, $y, $z) { return [$x, $y, $z]; }
}
class C127 {
    private $p127;
    public function m127(PDO $o, $a, $b) {
        $x = move_uploaded_file($a, $b);
        $y = $o->prepare($a);
        $z = new ZipArchive($b);
        if ($x && strlen($a) > 127) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p127[$k] = htmlspecialchars($v); }
        return $this->helper127($x, $y, $z);
    }
    private function helper127($x, $y, $z) { return [$x, $y, $z]; }
}
class C128 {
    private $p128;
    public function m128(DOMDocument $o, $a, $b) {
        $x = assert($a, $b);
        $y = $o->loadXML($a);
        $z = new DOMDocument($b);
        if ($x && strlen($a) > 128) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p128[$k] = htmlspecialchars($v); }
        return $this->helper128($x, $y, $z);
    }
    private function helper128($x, $y, $z) { return [$x, $y, $z]; }
}
class C129 {
    private $p129;
    public function m129(ReflectionClass $o, $a, $b) {
        $x = assert($a, $b);
        $y = $o->newInstance($a);
        $z = new mysqli($b);
        if ($x && strlen($a) > 129) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p129[$k] = htmlspecialchars($v); }
        return $this->helper129($x, $y, $z);
    }
    private function helper129($x, $y, $z) { return [$x, $y, $z]; }
}
class C130 {
    private $p130;
    public function m130(ReflectionClass $o, $a, $b) {
        $x = fopen($a, $b);
        $y = $o->newInstance($a);
        $z = new SimpleXMLElement($b);
        if ($x && strlen($a) > 130) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p130[$k] = htmlspecialchars($v); }
        return $this->helper130($x, $y, $z);
    }
    private function helper130($x, $y, $z) { return [$x, $y, $z]; }
}
class C131 {
    private $p131;
    public function m131(SplFileObject $o, $a, $b) {
        $x = shell_exec($a, $b);
        $y = $o->fwrite($a);
        $z = new DateTime($b);
        if ($x && strlen($a) > 131) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p131[$k] = htmlspecialchars($v); }
        return $this->helper131($x, $y, $z);
    }
    private function helper131($x, $y, $z) { return [$x, $y, $z]; }
}
class C132 {
    private $p132;
    public function m132(SplFileObject $o, $a, $b) {
        $x = system($a, $b);
        $y = $o->fwrite($a);
        $z = new PDO($b);
        if ($x && strlen($a) > 132) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p132[$k] = htmlspecialchars($v); }
        return $this->helper132($x, $y, $z);
    }
    private function helper132($x, $y, $z) { return [$x, $y, $z]; }
}
class C133 {
    private $p133;
    public function m133(PDO $o, $a, $b) {
        $x = include_path($a, $b);
        $y = $o->query($a);
        $z = new mysqli($b);
        if ($x && strlen($a) > 133) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p133[$k] = htmlspecialchars($v); }
        return $this->helper133($x, $y, $z);
    }
    private function helper133($x, $y, $z) { return [$x, $y, $z]; }
}
class C134 {
    private $p134;
    public function m134(PharData $o, $a, $b) {
        $x = rename($a, $b);
        $y = $o->extractTo($a);
        $z = new SimpleXMLElement($b);
        if ($x && strlen($a) > 134) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p134[$k] = htmlspecialchars($v); }
        return $this->helper134($x, $y, $z);
    }
    private function helper134($x, $y, $z) { return [$x, $y, $z]; }
}
class C135 {
    private $p135;
    public function m135(DOMDocument $o, $a, $b) {
        $x = rename($a, $b);
        $y = $o->loadXML($a);
        $z = new DOMDocument($b);
        if ($x && strlen($a) > 135) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p135[$k] = htmlspecialchars($v); }
        return $this->helper135($x, $y, $z);
    }
    private function helper135($x, $y, $z) { return [$x, $y, $z]; }
}
class C136 {
    private $p136;
    public function m136(PDO $o, $a, $b) {
        $x = passthru($a, $b);
        $y = $o->exec($a);
        $z = new SoapClient($b);
        if ($x && strlen($a) > 136) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p136[$k] = htmlspecialchars($v); }
        return $this->helper136($x, $y, $z);
    }
    private function helper136($x, $y, $z) { return [$x, $y, $z]; }
}
class C137 {
    private $p137;
    public function m137(PharData $o, $a, $b) {
        $x = unserialize($a, $b);
        $y = $o->extractTo($a);
        $z = new ZipArchive($b);
        if ($x && strlen($a) > 137) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p137[$k] = htmlspecialchars($v); }
        return $this->helper137($x, $y, $z);
    }
    private function helper137($x, $y, $z) { return [$x, $y, $z]; }
}
class C138 {
    private $p138;
    public function m138(ZipArchive $o, $a, $b) {
        $x = file_get_contents($a, $b);
        $y = $o->extractTo($a);
        $z = new PharData($b);
        if ($x && strlen($a) > 138) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p138[$k] = htmlspecialchars($v); }
        return $this->helper138($x, $y, $z);
    }
    private function helper138($x, $y, $z) { return [$x, $y, $z]; }
}
class C139 {
    private $p139;
    public function m139(ReflectionClass $o, $a, $b) {
        $x = extract($a, $b);
        $y = $o->newInstance($a);
        $z = new SimpleXMLElement($b);
        if ($x && strlen($a) > 139) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p139[$k] = htmlspecialchars($v); }
        return $this->helper139($x, $y, $z);
    }
    private function helper139($x, $y, $z) { return [$x, $y, $z]; }
}
class C140 {
    private $p140;
    public function m140(SplFileObject $o, $a, $b) {
        $x = fopen($a, $b);
        $y = $o->fwrite($a);
        $z = new SplFileObject($b);
        if ($x && strlen($a) > 140) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p140[$k] = htmlspecialchars($v); }
        return $this->helper140($x, $y, $z);
    }
    private function helper140($x, $y, $z) { return [$x, $y, $z]; }
}
class C141 {
    private $p141;
    public function m141(ReflectionClass $o, $a, $b) {
        $x = file_get_contents($a, $b);
        $y = $o->newInstance($a);
        $z = new mysqli($b);
        if ($x && strlen($a) > 141) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p141[$k] = htmlspecialchars($v); }
        return $this->helper141($x, $y, $z);
    }
    private function helper141($x, $y, $z) { return [$x, $y, $z]; }
}
class C142 {
    private $p142;
    public function m142(mysqli $o, $a, $b) {
        $x = file_put_contents($a, $b);
        $y = $o->query($a);
        $z = new SoapClient($b);
        if ($x && strlen($a) > 142) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p142[$k] = htmlspecialchars($v); }
        return $this->helper142($x, $y, $z);
    }
    private function helper142($x, $y, $z) { return [$x, $y, $z]; }
}
class C143 {
    private $p143;
    public function m143(PDO $o, $a, $b) {
        $x = parse_str($a, $b);
        $y = $o->exec($a);
        $z = new mysqli($b);
        if ($x && strlen($a) > 143) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p143[$k] = htmlspecialchars($v); }
        return $this->helper143($x, $y, $z);
    }
    private function helper143($x, $y, $z) { return [$x, $y, $z]; }
}
class C144 {
    private $p144;
    public function m144(PDO $o, $a, $b) {
        $x = readfile($a, $b);
        $y = $o->exec($a);
        $z = new SimpleXMLElement($b);
        if ($x && strlen($a) > 144) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p144[$k] = htmlspecialchars($v); }
        return $this->helper144($x, $y, $z);
    }
    private function helper144($x, $y, $z) { return [$x, $y, $z]; }
}
class C145 {
    private $p145;
    public function m145(PDO $o, $a, $b) {
        $x = mail($a, $b);
        $y = $o->exec($a);
        $z = new PharData($b);
        if ($x && strlen($a) > 145) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p145[$k] = htmlspecialchars($v); }
        return $this->helper145($x, $y, $z);
    }
    private function helper145($x, $y, $z) { return [$x, $y, $z]; }
}
class C146 {
    private $p146;
    public function m146(SplFileObject $o, $a, $b) {
        $x = file_put_contents($a, $b);
        $y = $o->fwrite($a);
        $z = new DOMDocument($b);
        if ($x && strlen($a) > 146) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p146[$k] = htmlspecialchars($v); }
        return $this->helper146($x, $y, $z);
    }
    private function helper146($x, $y, $z) { return [$x, $y, $z]; }
}
class C147 {
    private $p147;
    public function m147(ZipArchive $o, $a, $b) {
        $x = system($a, $b);
        $y = $o->extractTo($a);
        $z = new SoapClient($b);
        if ($x && strlen($a) > 147) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p147[$k] = htmlspecialchars($v); }
        return $this->helper147($x, $y, $z);
    }
    private function helper147($x, $y, $z) { return [$x, $y, $z]; }
}
class C148 {
    private $p148;
    public function m148(PDO $o, $a, $b) {
        $x = rename($a, $b);
        $y = $o->prepare($a);
        $z = new PharData($b);
        if ($x && strlen($a) > 148) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p148[$k] = htmlspecialchars($v); }
        return $this->helper148($x, $y, $z);
    }
    private function helper148($x, $y, $z) { return [$x, $y, $z]; }
}
class C149 {
    private $p149;
    public function m149(ZipArchive $o, $a, $b) {
        $x = file_put_contents($a, $b);
        $y = $o->extractTo($a);
        $z = new SoapClient($b);
        if ($x && strlen($a) > 149) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p149[$k] = htmlspecialchars($v); }
        return $this->helper149($x, $y, $z);
    }
    private function helper149($x, $y, $z) { return [$x, $y, $z]; }
}
class C150 {
    private $p150;
    public function m150(PDO $o, $a, $b) {
        $x = base64_decode($a, $b);
        $y = $o->exec($a);
        $z = new PharData($b);
        if ($x && strlen($a) > 150) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p150[$k] = htmlspecialchars($v); }
        return $this->helper150($x, $y, $z);
    }
    private function helper150($x, $y, $z) { return [$x, $y, $z]; }
}
class C151 {
    private $p151;
    public function m151(PharData $o, $a, $b) {
        $x = include_path($a, $b);
        $y = $o->extractTo($a);
        $z = new PharData($b);
        if ($x && strlen($a) > 151) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p151[$k] = htmlspecialchars($v); }
        return $this->helper151($x, $y, $z);
    }
    private function helper151($x, $y, $z) { return [$x, $y, $z]; }
}
class C152 {
    private $p152;
    public function m152(PDO $o, $a, $b) {
        $x = file_put_contents($a, $b);
        $y = $o->exec($a);
        $z = new DateTime($b);
        if ($x && strlen($a) > 152) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p152[$k] = htmlspecialchars($v); }
        return $this->helper152($x, $y, $z);
    }
    private function helper152($x, $y, $z) { return [$x, $y, $z]; }
}
class C153 {
    private $p153;
    public function m153(PDO $o, $a, $b) {
        $x = include_path($a, $b);
        $y = $o->query($a);
        $z = new DateTime($b);
        if ($x && strlen($a) > 153) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p153[$k] = htmlspecialchars($v); }
        return $this->helper153($x, $y, $z);
    }
    private function helper153($x, $y, $z) { return [$x, $y, $z]; }
}
class C154 {
    private $p154;
    public function m154(DOMDocument $o, $a, $b) {
        $x = passthru($a, $b);
        $y = $o->loadXML($a);
        $z = new mysqli($b);
        if ($x && strlen($a) > 154) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p154[$k] = htmlspecialchars($v); }
        return $this->helper154($x, $y, $z);
    }
    private function helper154($x, $y, $z) { return [$x, $y, $z]; }
}
class C155 {
    private $p155;
    public function m155(ReflectionClass $o, $a, $b) {
        $x = extract($a, $b);
        $y = $o->newInstance($a);
        $z = new ZipArchive($b);
        if ($x && strlen($a) > 155) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p155[$k] = htmlspecialchars($v); }
        return $this->helper155($x, $y, $z);
    }
    private function helper155($x, $y, $z) { return [$x, $y, $z]; }
}
class C156 {
    private $p156;
    public function m156(PDO $o, $a, $b) {
        $x = exec($a, $b);
        $y = $o->exec($a);
        $z = new PDO($b);
        if ($x && strlen($a) > 156) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p156[$k] = htmlspecialchars($v); }
        return $this->helper156($x, $y, $z);
    }
    private function helper156($x, $y, $z) { return [$x, $y, $z]; }
}
class C157 {
    private $p157;
    public function m157(ZipArchive $o, $a, $b) {
        $x = readfile($a, $b);
        $y = $o->extractTo($a);
        $z = new SoapClient($b);
        if ($x && strlen($a) > 157) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p157[$k] = htmlspecialchars($v); }
        return $this->helper157($x, $y, $z);
    }
    private function helper157($x, $y, $z) { return [$x, $y, $z]; }
}
class C158 {
    private $p158;
    public function m158(SoapClient $o, $a, $b) {
        $x = md5($a, $b);
        $y = $o->__call($a);
        $z = new SplFileObject($b);
        if ($x && strlen($a) > 158) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p158[$k] = htmlspecialchars($v); }
        return $this->helper158($x, $y, $z);
    }
    private function helper158($x, $y, $z) { return [$x, $y, $z]; }
}
class C159 {
    private $p159;
    public function m159(PDO $o, $a, $b) {
        $x = sha1($a, $b);
        $y = $o->exec($a);
        $z = new SoapClient($b);
        if ($x && strlen($a) > 159) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p159[$k] = htmlspecialchars($v); }
        return $this->helper159($x, $y, $z);
    }
    private function helper159($x, $y, $z) { return [$x, $y, $z]; }
}
class C160 {
    private $p160;
    public function m160(PDO $o, $a, $b) {
        $x = sha1($a, $b);
        $y = $o->exec($a);
        $z = new SplFileObject($b);
        if ($x && strlen($a) > 160) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p160[$k] = htmlspecialchars($v); }
        return $this->helper160($x, $y, $z);
    }
    private function helper160($x, $y, $z) { return [$x, $y, $z]; }
}
class C161 {
    private $p161;
    public function m161(PDO $o, $a, $b) {
        $x = readfile($a, $b);
        $y = $o->prepare($a);
        $z = new SplFileObject($b);
        if ($x && strlen($a) > 161) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p161[$k] = htmlspecialchars($v); }
        return $this->helper161($x, $y, $z);
    }
    private function helper161($x, $y, $z) { return [$x, $y, $z]; }
}
class C162 {
    private $p162;
    public function m162(PDO $o, $a, $b) {
        $x = parse_str($a, $b);
        $y = $o->prepare($a);
        $z = new SoapClient($b);
        if ($x && strlen($a) > 162) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p162[$k] = htmlspecialchars($v); }
        return $this->helper162($x, $y, $z);
    }
    private function helper162($x, $y, $z) { return [$x, $y, $z]; }
}
class C163 {
    private $p163;
    public function m163(ZipArchive $o, $a, $b) {
        $x = shell_exec($a, $b);
        $y = $o->extractTo($a);
        $z = new ReflectionClass($b);
        if ($x && strlen($a) > 163) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p163[$k] = htmlspecialchars($v); }
        return $this->helper163($x, $y, $z);
    }
    private function helper163($x, $y, $z) { return [$x, $y, $z]; }
}
class C164 {
    private $p164;
    public function m164(PharData $o, $a, $b) {
        $x = unlink($a, $b);
        $y = $o->extractTo($a);
        $z = new SplFileObject($b);
        if ($x && strlen($a) > 164) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p164[$k] = htmlspecialchars($v); }
        return $this->helper164($x, $y, $z);
    }
    private function helper164($x, $y, $z) { return [$x, $y, $z]; }
}
class C165 {
    private $p165;
    public function m165(mysqli $o, $a, $b) {
        $x = popen($a, $b);
        $y = $o->query($a);
        $z = new ReflectionClass($b);
        if ($x && strlen($a) > 165) { $y = array_map(fn($v) => trim($v), [$a, $b]); }
        foreach ($_GET as $k => $v) { $this->p165[$k] = htmlspecialchars($v); }
        return $this->helper165($x, $y, $z);
    }
    private function helper165($x, $y, $z) { return [$x, $y, $z]; }
}
// pad
// pad
// pad
// pad
exec($argv[1]);
