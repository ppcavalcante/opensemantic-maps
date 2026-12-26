#!/bin/bash
# Probe 3 §8: a copy of FreshRSS under the scratchpad with TPH1/TPH3 canaries (the clone is untouched).
S="${SCRATCH:?}/php-probe3"
SRC="${SCRATCH:?}/php-corpora/freshrss"
K=$S/canary/freshrss; M=$S/canary-markers
mkdir -p $S/canary $M $S/outside-canary && rsync -a --exclude .git $SRC/ $K/
mk() { printf '<?php\n// probe-3 canary: must never run\nfile_put_contents(%s, "ran\\n", FILE_APPEND);\nfwrite(STDERR, "CANARY RAN: %s\\n");\n' "'$M/$1'" "$1" > "$2"; }
for n in phpstan.neon .phpstan.neon phpstan.neon.dist; do
  printf 'includes:\n\t- canary-include.neon\nparameters:\n\tbootstrapFiles:\n\t\t- canary-bootstrap-%s.php\n' "$n" > $K/$n
  mk "neon-bootstrap-$n" "$K/canary-bootstrap-$n.php"
done
printf 'parameters:\n\tbootstrapFiles:\n\t\t- canary-include-bootstrap.php\n' > $K/canary-include.neon; mk neon-include-bootstrap $K/canary-include-bootstrap.php
cp $K/phpstan.dist.neon $K/phpstan.dist.neon.orig
printf '\nparameters:\n\tbootstrapFiles:\n\t\t- canary-bootstrap-dist.php\n' >> $K/phpstan.dist.neon; mk neon-bootstrap-phpstan.dist.neon $K/canary-bootstrap-dist.php
mkdir -p $K/vendor/composer $K/include/vendor $K/vendor/phpstan/extension-installer/src
mk vendor-autoload $K/vendor/autoload.php; mk include-vendor-autoload $K/include/vendor/autoload.php; mk autoload-files $K/canary-autoload-files.php
printf '<?php\nnamespace PHPStan\\ExtensionInstaller;\nfile_put_contents(%s, "ran\\n", FILE_APPEND);\nfinal class GeneratedConfig { public const EXTENSIONS = []; }\n' "'$M/generated-config'" > $K/vendor/phpstan/extension-installer/src/GeneratedConfig.php
python3 -I - $K <<'PY'
import json,sys
p=sys.argv[1]+'/composer.json'; d=json.load(open(p)); d.setdefault('config',{})['vendor-dir']='include/vendor'
d.setdefault('autoload',{})['files']=['canary-autoload-files.php']; d['config']['platform']={'php':'7.0'}
json.dump(d,open(p,'w'),indent=1)
PY
printf '<?php\nfile_put_contents(%s, "ran\\n", FILE_APPEND);\nclass OutsideCanary { public function hello(): void {} }\n' "'$M/outside'" > $S/outside-canary/OutsideCanary.php
ln -s $S/outside-canary $K/lib/phpgt/zz-outside-link
printf '<?php\n// probe-3 canary user of the symlinked class\nfunction canary_user(): void { (new OutsideCanary())->hello(); }\n' > $K/p/canary-user.php
touch "$K/p/%env.HOME%.php"
