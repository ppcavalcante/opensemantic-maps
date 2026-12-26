#!/usr/bin/env python3
"""
The Java API surface of releases 8-27 (java-map C10), from `JavaMap.java surface`
run once per release on the pinned JDK:

    make surface-java
    make java-fingerprint
    build/surface_java.py --java-home DIR --expect-fingerprint STR \\
        [--previous coverage/java-api-surface.txt] [--keep coverage/java-api-surface.txt]
    build/surface_java.py --java-home DIR --print-fingerprint

Each release runs under tools/limit.py --seconds $SURFACE_SECONDS (default 300)
with -Xmx4g -Xss8m -XX:+ExitOnOutOfMemoryError (C48), in a child environment
built from an allowlist (PATH=/usr/bin:/bin, HOME, TMPDIR, LANG=C.UTF-8) with an
empty scratch directory as the launcher class path (C41).

Merge (C10, C26, C30, C31): a name present in some release is an item; its
kind and details come from the newest release that has it (a kind change is
counted on stderr); `added=N` is its first release when after 8, `removed=N` its
last release plus one when before 27, `preview=N,...` the releases in which it
was a preview API. Each package line carries the module of the newest release
that has the package (`-` for a release-8-only package).

Output (stdout), written once after every check: `# Java API surface: releases
8-27, OpenJDK <version>`, `# jdk-fingerprint: <canonical>`, `# split: module`,
one `# package <package> <module or ->` per package, `# symbol kind since
deprecated detail`, then one TSV line per item sorted by id. `since` is jdk27,
or the value --previous carries for the id (C31); `deprecated` is `jdkN` for the
first release marking the name for removal, else `-`; `detail` is `;`-joined
added= removed= bases= returns= type= static (every overload static) or
static-mixed (some, C66) preview= inherited, `-` if empty.

--print-fingerprint runs release 27 and prints the canonical fingerprint of the
JDK at --java-home (C20, T42).

Exit 1 with nothing on stdout when a release run fails or prints a malformed
line, two releases report different fingerprints, the fingerprint differs from
--expect-fingerprint, a release lists no package or no row, an id is in two packages, `split_api(id, packages)[0]`
differs from the id's package, a --keep id is missing, or no item is found.
"""
import argparse, collections, concurrent.futures, os, pathlib, subprocess, sys, tempfile

BUILD = pathlib.Path(__file__).resolve().parent
ROOT = BUILD.parent
sys.path.insert(0, str(BUILD))
from common import split_api  # noqa: E402
from lang.java import canonical_fingerprint  # noqa: E402

JAVAMAP = ROOT / "tools" / "oracle" / "java" / "JavaMap.java"
LIMIT = ROOT / "tools" / "limit.py"
RELEASES = tuple(range(8, 28))
FIRST, NEWEST = RELEASES[0], RELEASES[-1]
SINCE = f"jdk{NEWEST}"
KINDS = frozenset(("class", "interface", "enum", "record", "annotation", "method", "field", "enum-constant"))
VALUES = ("bases", "returns", "type")                   # detail keys with a value, in output order
FLAGS = frozenset(("static", "static-mixed", "removal", "preview", "inherited"))
JVM_FLAGS = ("-Xmx4g", "-Xss8m", "-XX:+ExitOnOutOfMemoryError")
ADD_EXPORTS = "jdk.compiler/com.sun.tools.javac.code=ALL-UNNAMED"
JOBS = 4                                                # concurrent release runs (~260 MB each, probe-1 §2)


class Refused(Exception):
    """a check failed: the surface is not written"""


def log(msg):
    print(f"surface_java: {msg}", file=sys.stderr)


def child_env():
    """the C41 allowlist: nothing else of this process's environment reaches the JVM"""
    env = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"}
    for k in ("HOME", "TMPDIR"):
        if k in os.environ:
            env[k] = os.environ[k]
    return env


def run_release(java_home, n):
    """`JavaMap.java surface --release n` on the JDK at java_home -> (exit code, stdout)"""
    seconds = os.environ.get("SURFACE_SECONDS", "300")
    with tempfile.TemporaryDirectory(prefix="surface-java-") as empty:
        p = subprocess.run(
            [sys.executable, str(LIMIT), "--seconds", seconds, "--",
             str(pathlib.Path(java_home, "bin", "java")), *JVM_FLAGS, "--class-path", empty,
             "--add-exports", ADD_EXPORTS, str(JAVAMAP), "surface", "--release", str(n)],
            env=child_env(), cwd=empty, stdout=subprocess.PIPE, encoding="utf-8")
    return p.returncode, p.stdout


Row = collections.namedtuple("Row", "kind pkg values flags")      # values: {key: value}; flags: set
Release = collections.namedtuple("Release", "fingerprint packages rows")


def parse_release(n, text):
    """one JavaMap surface output -> Release; Refused on any malformed line"""
    lines = text.split("\n")
    if not text or lines[-1] != "":
        raise Refused(f"release {n}: output does not end with a newline")
    fp = lines[0].split("\t")
    if fp[0] != "#fingerprint" or len(fp) != 5:
        raise Refused(f"release {n}: no #fingerprint first line")
    packages, rows = {}, {}
    for i, line in enumerate(lines[1:-1], 2):
        f = line.split("\t")
        if f[0] == "#package" and len(f) == 3 and not rows:
            packages[f[1]] = f[2]
            continue
        if len(f) != 5 or f[1] not in KINDS or f[0] in rows or f[2] not in packages or packages[f[2]] != f[3]:
            raise Refused(f"release {n}: line {i} is malformed")
        values, flags = {}, set()
        for part in ([] if f[4] == "-" else f[4].split(";")):
            k, eq, v = part.partition("=")
            if eq and k in VALUES and v and k not in values:
                values[k] = v
            elif not eq and k in FLAGS:
                flags.add(k)
            else:
                raise Refused(f"release {n}: line {i} has an unknown detail field")
        rows[f[0]] = Row(f[1], f[2], values, flags)
    if not packages or not rows:                # zero work is a failure, not an empty release
        raise Refused(f"release {n}: no packages or no rows")
    return Release(tuple(fp[1:]), packages, rows)


def run_all(java_home, releases, expect=None):
    """every release run and parsed -> {n: Release}. Every release must report the
    first release's fingerprint and, with `expect`, a canonical fingerprint equal
    to it; the first result that differs stops the build."""
    results = {}
    ex = concurrent.futures.ThreadPoolExecutor(min(JOBS, len(releases)))
    try:
        futures = {n: ex.submit(run_release, java_home, n) for n in releases}
        for n in releases:
            code, out = futures[n].result()
            if code != 0:
                raise Refused(f"release {n}: JavaMap exited {code}")
            results[n] = parse_release(n, out)
            if results[n].fingerprint != results[releases[0]].fingerprint:
                raise Refused(f"release {n} reports a different JDK fingerprint from release {releases[0]}")
            if expect is not None and canonical_fingerprint(*results[n].fingerprint) != expect:
                raise Refused(f"release {n}: the JDK fingerprint differs from --expect-fingerprint")
    finally:
        ex.shutdown(wait=True, cancel_futures=True)
    return results


def merge(results):
    """{n: Release} for every release -> (items sorted by id, {package: module}).
    An item is (id, kind, deprecated, detail)."""
    module_of = {}
    seen = collections.defaultdict(list)                   # id -> [(n, Row)], releases ascending
    for n in sorted(results):
        module_of.update(results[n].packages)              # the newest release that has it wins
        for sid, row in results[n].rows.items():
            seen[sid].append((n, row))
    packages = frozenset(module_of)
    items, kind_changes, both = [], 0, 0
    for sid in sorted(seen):
        obs = seen[sid]
        if len({row.pkg for _, row in obs}) != 1:
            raise Refused(f"{sid} is in two packages")
        newest = obs[-1][1]
        try:
            split_pkg = split_api(sid, packages)[0]
        except ValueError:
            split_pkg = None
        if split_pkg != newest.pkg:
            raise Refused(f"{sid}: split_api gives package {split_pkg}, not {newest.pkg}")
        kind_changes += len({row.kind for _, row in obs}) > 1
        both += "returns" in newest.values and "type" in newest.values
        first, last = obs[0][0], obs[-1][0]
        removal = next((n for n, row in obs if "removal" in row.flags), None)
        preview = [str(n) for n, row in obs if "preview" in row.flags]
        parts = ([f"added={first}"] if first > FIRST else []) + ([f"removed={last + 1}"] if last < NEWEST else [])
        parts += [f"{k}={newest.values[k]}" for k in VALUES if k in newest.values]
        parts += [f for f in ("static", "static-mixed") if f in newest.flags]       # C66
        parts += [f"preview={','.join(preview)}"] if preview else []
        parts += ["inherited"] if "inherited" in newest.flags else []
        items.append((sid, newest.kind, f"jdk{removal}" if removal else "-", ";".join(parts) or "-"))
    log(f"kind changed across releases: {kind_changes}; method rows that also carry a field's type=: {both}")
    return items, module_of


def read_previous(path):
    """--previous -> {id: since}; a missing file is empty history"""
    if not os.path.exists(path):
        log(f"no previous surface; since starts at {SINCE}")
        return {}
    since = {}
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if line.startswith("#") or not line.strip():
                continue
            fields = line.rstrip("\n").split("\t")
            if len(fields) < 5:
                raise Refused(f"--previous: line {n} is malformed")
            since[fields[0]] = fields[2]
    return since


def read_ids(path):
    """--keep -> the ids the surface at `path` lists"""
    with open(path, encoding="utf-8") as f:
        return {line.split("\t", 1)[0] for line in f if line.strip() and not line.startswith("#")}


def build(args):
    """the surface text, or Refused"""
    previous = read_previous(args.previous) if args.previous else {}
    keep = read_ids(args.keep) if args.keep else set()
    if args.keep and not keep:                  # an empty or truncated file would check nothing
        raise Refused(f"--keep: {args.keep} lists no id")
    results = run_all(args.java_home, RELEASES, args.expect_fingerprint)
    items, module_of = merge(results)
    if not items:
        raise Refused("no items")
    gone = sorted(keep - {it[0] for it in items})
    if gone:
        raise Refused(f"{len(gone)} ids of {args.keep} are not items: {', '.join(gone)}")
    fingerprint = results[NEWEST].fingerprint
    out = [f"# Java API surface: releases {FIRST}-{NEWEST}, OpenJDK {fingerprint[1]}",
           f"# jdk-fingerprint: {canonical_fingerprint(*fingerprint)}",
           "# split: module"]
    out += [f"# package {p} {m}" for p, m in sorted(module_of.items())]
    out.append("# symbol\tkind\tsince\tdeprecated\tdetail")
    out += [f"{sid}\t{kind}\t{previous.get(sid, SINCE)}\t{dep}\t{detail}" for sid, kind, dep, detail in items]
    per = collections.Counter(it[1] for it in items)
    log(f"{len(items)} items ({', '.join(f'{k} {per[k]}' for k in sorted(per))}); {len(module_of)} packages")
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("--java-home", required=True, help="the pinned JDK (the Makefile's JAVA_HOME)")
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--expect-fingerprint", help="the pinned canonical fingerprint (JAVA_FINGERPRINT)")
    mode.add_argument("--print-fingerprint", action="store_true", help="print the JDK's canonical fingerprint")
    ap.add_argument("--previous", default="", help="the surface this one replaces (since carry-forward)")
    ap.add_argument("--keep", default="", help="a surface whose every id must stay an item")
    args = ap.parse_args(argv)
    if args.print_fingerprint and (args.previous or args.keep):
        ap.error("--previous and --keep go with --expect-fingerprint")
    try:
        if args.print_fingerprint:
            text = canonical_fingerprint(*run_all(args.java_home, (NEWEST,))[NEWEST].fingerprint) + "\n"
        else:
            text = build(args)
    except (Refused, ValueError, OSError) as e:
        log(str(e))
        return 1
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
