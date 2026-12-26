#!/usr/bin/env python3
"""php-map slice 15, fix round 1 (Limits 3; judgement call 5): the numeric casts, which get no point, beside the
coercion calls, which are sanitizer/type-coerce points, in each corpus's regress scope (the file list
`make regress-php` scans, scan-results/php-map/regress/<corpus>/files). Counts, outside comments and strings
(PHP's own tokenizer, run by the pinned php -n): the cast tokens (int)/(integer), (float)/(double)/(real),
(bool)/(boolean) and (string) as one set each, and the calls intval(, floatval(, doubleval( by name.
Usage (from the repository root): <php> files-15/casts-r1.php is the counter; this script runs it per corpus:
python3 casts-r1.py <php> <name> <files list> <corpus root> [...]"""
import json, os, subprocess, sys

p = sys.argv[1:]
if len(p) < 4 or (len(p) - 1) % 3:
    sys.exit(__doc__)
php, rest = p[0], p[1:]
here = os.path.dirname(os.path.abspath(__file__))
for i in range(0, len(rest), 3):
    name, lst, root = rest[i:i + 3]
    files = [os.path.join(root, l.strip()) for l in open(lst) if l.strip()]
    if not files:
        sys.exit(f"error: {lst}: no file")
    out = subprocess.run([php, "-n", os.path.join(here, "casts-r1.php")], input="\n".join(files), capture_output=True, text=True, check=True).stdout
    c = json.loads(out)
    print(f"{name}: {len(files)} files; casts: int {c['T_INT_CAST']}, float {c['T_DOUBLE_CAST']}, bool {c['T_BOOL_CAST']}, string {c['T_STRING_CAST']}; "
          f"calls: intval {c['intval']}, floatval {c['floatval']}, doubleval {c['doubleval']}")
