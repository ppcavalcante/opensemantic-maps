<?php
// php-map P48 canary: an extension installer config PHPStan must never load
namespace PHPStan\ExtensionInstaller;
file_put_contents(__FILE__ . ".ran", "ran\n", FILE_APPEND);
final class GeneratedConfig { public const EXTENSIONS = []; }
