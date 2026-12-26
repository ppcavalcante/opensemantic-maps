<?php
// The one TSV writer of the PHP oracle's extension and of the stub reader stubs.php (php-map
// C36, C74). Every row is its fields joined by a tab; a field holding a tab, CR, LF or another
// control character stops the process, exit 2, naming no field.

declare(strict_types=1);

namespace PhpMapOracle;

final class Tsv
{
    /** @var resource */
    private $fh;

    /** a new file at `$path` (it must not exist); `$who` prefixes every message */
    public function __construct(string $path, private string $who)
    {
        $fh = @fopen($path, 'xb');
        if ($fh === false) {
            self::stop($who, 'cannot create the output');
        }
        $this->fh = $fh;
    }

    /** whether `$field` may be written: no tab, CR, LF or other control character */
    public static function clean(string $field): bool
    {
        return preg_match('/[\x00-\x1f\x7f]/', $field) !== 1;
    }

    /** @param list<string> $fields */
    public function row(array $fields): void
    {
        foreach ($fields as $f) {
            if (!self::clean($f)) {
                self::stop($this->who, 'a field holds a tab, CR, LF or control character');
            }
        }
        if (fwrite($this->fh, implode("\t", $fields) . "\n") === false) {
            self::stop($this->who, 'cannot write the output');
        }
    }

    public function close(): void
    {
        if (!fclose($this->fh)) {
            self::stop($this->who, 'cannot write the output');
        }
    }

    public static function stop(string $who, string $message): never
    {
        fwrite(STDERR, "$who: $message\n");
        exit(2);
    }
}
