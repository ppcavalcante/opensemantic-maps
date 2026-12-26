<?php
function f($c) { exec(command: $c); htmlspecialchars($c, double_encode: false); exec($c); }   // L2
