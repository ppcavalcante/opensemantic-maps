<?php
// php-map P23 (C41, C63, C81): probe-6 echo2/'s lines: plain heredocs and nowdocs are sites; with constant propagation off, the only non-site is a single- or double-quoted literal without interpolation
// ruleid: poi-php-sink-html-render--language-print
print <<<EOT
plain heredoc
EOT;
// ruleid: poi-php-sink-html-render--language-print
print <<<'EOT'
plain nowdoc
EOT;
// ruleid: poi-php-sink-html-render--language-echo
echo <<<'EOT'
nowdoc echo
EOT;
// ruleid: poi-php-sink-html-render--language-echo
echo <<<EOT
heredoc echo
EOT;
// ok: poi-php-sink-html-render--language-print
print 'x';
// ok: poi-php-sink-html-render--language-echo
echo "y";
