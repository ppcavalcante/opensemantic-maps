"""Write a per-run PHPStan neon from fixed values (probe-3, C31/C47 (1) model).

Usage: python3 -I gen_neon.py <out.neon> <tmpDir> <bootstrap.php|-> <level> <phpVersion> \
           <paths-file> [<scanDirectories-file>|-] [maxProcesses|-]
Every path is absolute and passed through emit(), which refuses %, @, quotes,
backslashes, control characters and a leading '-', and writes it single-quoted.
No includes, no %env.*%.
"""
import os
import re
import sys

BAD = re.compile(r"[%@'\"\\\x00-\x1f\x7f]")


def emit(p):
    if not os.path.isabs(p) or BAD.search(p) or p.startswith('-'):
        sys.exit(f"gen_neon: refused path {p!r}")
    return "'" + p + "'"


def read_list(f):
    with open(f, encoding='utf-8') as fh:
        return [ln.rstrip('\n') for ln in fh if ln.strip()]


def main():
    out, tmp, boot, level, phpver, pathsf = sys.argv[1:7]
    scanf = sys.argv[7] if len(sys.argv) > 7 else '-'
    maxproc = sys.argv[8] if len(sys.argv) > 8 else '-'
    paths = read_list(pathsf)
    if not paths:
        sys.exit("gen_neon: no paths")
    lines = ["parameters:",
             f"\tlevel: {int(level)}" if level != 'custom' else "\tcustomRulesetUsed: true",
             f"\tphpVersion: {int(phpver)}",
             f"\ttmpDir: {emit(tmp)}",
             "\tfileExtensions: [php, phtml]",
             "\tinternalErrorsCountLimit: 1000000",
             "\treportUnmatchedIgnoredErrors: false",
             "\tpaths:"]
    if boot != '-':
        lines[5:5] = [f"\tbootstrapFiles:\n\t\t- {emit(boot)}"]
    lines += [f"\t\t- {emit(p)}" for p in paths]
    if scanf != '-':
        sd = read_list(scanf)
        if sd:
            lines.append("\tscanDirectories:")
            lines += [f"\t\t- {emit(p)}" for p in sd]
    if maxproc != '-':
        lines.append(f"\tparallel:\n\t\tmaximumNumberOfProcesses: {int(maxproc)}")
    lines += ["rules:", "\t- ProbeOracle\\SiteRule", ""]
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write("\n".join(lines))


main()
