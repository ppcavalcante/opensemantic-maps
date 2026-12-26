<?php

declare(strict_types=1);

// Probe 3 (php-map): the one bootstrapFiles entry. Loads only the probe rule,
// and records what the process looks like when PHPStan runs it.
require_once __DIR__ . '/SiteRule.php';

$cfg = get_cfg_var('phpstan.restarted');
\ProbeOracle\Out::line(['#env', 'pid=' . getmypid(), 'ppid=' . (function_exists('posix_getppid') ? posix_getppid() : -1),
    'PHP_BINARY=' . PHP_BINARY,
    'ini=' . var_export(php_ini_loaded_file(), true),
    'scanned=' . var_export(php_ini_scanned_files(), true),
    'PHPRC=' . var_export(getenv('PHPRC'), true),
    'PHP_INI_SCAN_DIR=' . var_export(getenv('PHP_INI_SCAN_DIR'), true),
    'PHPSTAN_RESTART=' . var_export(getenv('PHPSTAN_RESTART'), true),
    'phpstan.restarted=' . var_export($cfg, true),
    'open_basedir=' . ini_get('open_basedir'),
    'allow_url_fopen=' . ini_get('allow_url_fopen'),
    'allow_url_include=' . ini_get('allow_url_include'),
    'phar.readonly=' . ini_get('phar.readonly'),
    'memory_limit=' . ini_get('memory_limit'),
    'opcache.enable_cli=' . ini_get('opcache.enable_cli'),
    'auto_prepend_file=' . ini_get('auto_prepend_file'),
    'extensions=' . count(get_loaded_extensions()),
    'turbo=' . (extension_loaded('phpstan_turbo') ? 'yes' : 'no'),
    'tmp=' . sys_get_temp_dir(),
    'cwd=' . getcwd(),
]);
