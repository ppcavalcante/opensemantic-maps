<?php
// php-map slice 3 fix round 1: a class using trait T (sorted before t.php, so analysed first)
class C { use T; }
