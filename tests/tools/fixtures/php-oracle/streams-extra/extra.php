<?php
// php-map P42 (C76 (4)): a filter URL takes the longest stream row, stream.php://filter/
function f1() { return fopen('php://filter/read=x/resource=y', 'r'); }
