<?php
print <<<EOT
plain heredoc
EOT;
print <<<'EOT'
plain nowdoc
EOT;
echo <<<'EOT'
nowdoc echo
EOT;
echo <<<EOT
heredoc echo
EOT;
print 'x';
echo "y";
