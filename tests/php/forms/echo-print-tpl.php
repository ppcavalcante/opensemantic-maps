<!-- ok: poi-php-sink-html-render--language-echo -->
<html><body>
<?php // php-map P23 (C41, C63, C81): probe-2 q1's tpl.php; InlineHTML is never a site; with constant propagation off, the only non-site is a single- or double-quoted literal without interpolation ?>
<!-- ruleid: poi-php-sink-html-render--language-echo -->
<?= $x ?>
<!-- ok: poi-php-sink-html-render--language-echo -->
<?= "lit" ?>
<!-- ruleid: poi-php-sink-html-render--language-echo -->
<?= "a$x" ?>
<!-- ruleid: poi-php-sink-html-render--language-echo -->
<?= 'a' . $x ?>
<!-- ruleid: poi-php-sink-html-render--language-print -->
<?php print "<p>$x</p>"; ?>
<!-- ok: poi-php-sink-html-render--language-print -->
<?php print '<p>lit</p>'; ?>
<!-- ok: poi-php-sink-html-render--language-echo -->
<p>static html</p>
<!-- ruleid: poi-php-sink-html-render--language-echo -->
<?= "<b>{$x}</b>" ?>
