#!/bin/bash
# Probe 3: the analysed-file lists (run once, as recorded in probe-3.md §7).
S="${SCRATCH:?}/php-probe3"
CR="${SCRATCH:?}/php-corpora"
FX="$(cd "$(dirname "$0")" && pwd -P)/fixtures"
mkdir -p $S/lists
ls $FX/main/*.php > $S/lists/main.txt
ls $FX/jail/*.php > $S/lists/jail.txt
# FreshRSS: tracked .php/.phtml minus the four libraries its phpstan.dist.neon excludes from
# analysis (read as text) and its analyseAndScan excludes; the four libraries are scanDirectories.
C=$CR/freshrss
git -C $C ls-files -z -- '*.php' '*.phtml' | tr '\0' '\n' \
  | grep -vE '^(lib/(marienfressinaud|phpgt|phpmailer|simplepie)/|extensions/(node_modules|symbolic|vendor)/|node_modules/|vendor/)' \
  | sed "s|^|$C/|" > $S/lists/freshrss.txt
printf '%s\n' $C/lib/marienfressinaud $C/lib/phpgt $C/lib/phpmailer $C/lib/simplepie > $S/lists/freshrss-scan.txt
# Cacti: tracked .php/.phtml minus what its .phpstan.neon excludes (include/vendor, plugins,
# rector.php, tests); no scanDirectories: its dependencies are absent.
C=$CR/cacti
git -C $C ls-files -z -- '*.php' '*.phtml' | tr '\0' '\n' \
  | grep -vE '^(include/vendor/|plugins/|rector\.php$|tests/)' | sed "s|^|$C/|" > $S/lists/cacti.txt
wc -l $S/lists/*.txt
