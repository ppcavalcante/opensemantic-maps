#!/usr/bin/env python3
"""
Enumerate the Go standard library API surface from $GOROOT/api/go1*.txt.

Those files are Go's own API-compatibility record: every exported func, method,
type, struct field, interface method and var, with its signature, one feature
per line, append-only per release. Using them rather than parsing source means
the surface is the one the Go team maintains, `since` comes for free, and a Go
bump shows up as new lines -> new `unreviewed` symbols.

    python3 build/surface_go.py [--goroot DIR] > coverage/go-api-surface.txt

Output: a header, then one TSV line per symbol, sorted:

    symbol  kind  since  deprecated  detail

    symbol      canonical id: <pkgpath>.<Name> | <pkgpath>.<Type>.<Member>
    kind        func | method | field | type | imethod | var
    since       first go1.N file that lists it
    deprecated  go1.N where it was marked deprecated, or "-"
    detail      the signature text from the api file (receiver, params, results)

Constants are deliberately excluded (128k of 156k lines, mostly syscall
numbers); they are values, not constructs. Security-relevant constant choices
(tls.VersionTLS10) are reached through the field they are assigned to.
"""
import argparse, glob, os, re, subprocess, sys

LINE = re.compile(r"^pkg (?P<pkg>[^ ,]+)(?: \((?P<plat>[^)]+)\))?, (?P<rest>.*)$")


def vkey(name):
    """go1.txt -> (1, 0); go1.25.txt -> (1, 25)."""
    m = re.match(r"go(\d+)(?:\.(\d+))?\.txt$", name)
    assert m, name
    return (int(m.group(1)), int(m.group(2) or 0))


def vname(key):
    return f"go{key[0]}" if key[1] == 0 else f"go{key[0]}.{key[1]}"


def parse(rest):
    """Return (kind, name, detail) or None for features we do not enumerate."""
    rest = re.sub(r"\s*#\d+$", "", rest)             # proposal-issue suffix
    if rest.startswith("const "):
        return None
    m = re.match(r"func (\w+)(.*)$", rest)
    if m:
        return "func", m.group(1), m.group(2)
    m = re.match(r"method \((\*?)(\w+)(?:\[[^\]]*\])?\) (\w+)(.*)$", rest)
    if m:
        star, recv, meth, sig = m.groups()
        return "method", f"{recv}.{meth}", f"({star}{recv}){sig}"
    m = re.match(r"var (\w+) (.*)$", rest)
    if m:
        return "var", m.group(1), m.group(2)
    if re.match(r"type \w+(?:\[[^\]]*\])? struct, embedded ", rest):
        return None                                   # embedding is not a member name
    m = re.match(r"type (\w+)(?:\[[^\]]*\])? struct, (\w+) (.*)$", rest)
    if m:                                             # named field
        return "field", f"{m.group(1)}.{m.group(2)}", m.group(3)
    m = re.match(r"type (\w+)(?:\[[^\]]*\])? interface, (\w+)(.*)$", rest)
    if m:
        if m.group(2) == "unexported":
            return None
        return "imethod", f"{m.group(1)}.{m.group(2)}", m.group(3)
    m = re.match(r"type (\w+)(?:\[[^\]]*\])? interface, (.*)$", rest)
    if m:
        return None                                   # embedded interface
    m = re.match(r"type (\w+)(?:\[[^\]]*\])? (.*)$", rest)
    if m:
        return "type", m.group(1), m.group(2)
    return None


def deprecated_name(rest):
    """Symbol name from a deprecation line, which omits types and signatures."""
    for pat, fmt in ((r"type (\w+)(?:\[[^\]]*\])? struct, (\w+)$", "{0}.{1}"),
                     (r"type (\w+)(?:\[[^\]]*\])? interface, (\w+)", "{0}.{1}"),
                     (r"type (\w+)", "{0}"),
                     (r"method \(\*?(\w+)(?:\[[^\]]*\])?\) (\w+)", "{0}.{1}"),
                     (r"(?:func|var) (\w+)", "{0}")):
        m = re.match(pat, rest)
        if m:
            return fmt.format(*m.groups())
    return None                                       # const, or unknown shape


# Package unsafe is implemented by the compiler and absent from $GOROOT/api.
# Its surface is small, stable and documented at pkg.go.dev/unsafe; it is
# supplemented here by hand so it can be classified like everything else.
UNSAFE = [
    ("unsafe.Pointer", "type", "go1", "*ArbitraryType"),
    ("unsafe.Sizeof", "func", "go1", "(ArbitraryType) uintptr"),
    ("unsafe.Offsetof", "func", "go1", "(ArbitraryType) uintptr"),
    ("unsafe.Alignof", "func", "go1", "(ArbitraryType) uintptr"),
    ("unsafe.Add", "func", "go1.17", "(Pointer, IntegerType) Pointer"),
    ("unsafe.Slice", "func", "go1.17", "(*ArbitraryType, IntegerType) []ArbitraryType"),
    ("unsafe.SliceData", "func", "go1.20", "([]ArbitraryType) *ArbitraryType"),
    ("unsafe.String", "func", "go1.20", "(*uint8, IntegerType) string"),
    ("unsafe.StringData", "func", "go1.20", "(string) *uint8"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--goroot")
    a = ap.parse_args()
    goroot = a.goroot or subprocess.check_output(["go", "env", "GOROOT"], text=True).strip()
    files = sorted(glob.glob(os.path.join(goroot, "api", "go1*.txt")),
                   key=lambda p: vkey(os.path.basename(p)))
    if not files:
        sys.exit(f"error: no api/go1*.txt under {goroot}")
    latest = vname(vkey(os.path.basename(files[-1])))

    syms = {}      # symbol -> [kind, since, deprecated, detail]
    unparsed = 0
    for path in files:
        ver = vname(vkey(os.path.basename(path)))
        for raw in open(path, encoding="utf-8"):
            raw = raw.rstrip("\n")
            m = LINE.match(raw)
            if not m:
                continue
            pkg, rest = m.group("pkg"), m.group("rest")
            if "internal" in pkg.split("/"):
                continue
            if rest.endswith("//deprecated"):
                # Deprecation lines drop the type: "type Config struct, F //deprecated".
                name = deprecated_name(rest[: -len("//deprecated")].strip())
                sym = f"{pkg}.{name}" if name else None
                if sym in syms and syms[sym][2] == "-":
                    syms[sym][2] = ver
                continue
            p = parse(rest)
            if p is None:
                if not rest.startswith(("const ", "type ")):
                    unparsed += 1
                continue
            kind, name, detail = p
            sym = f"{pkg}.{name}"
            if sym not in syms:
                syms[sym] = [kind, ver, "-", detail.strip()]

    for sid, kind, since, detail in UNSAFE:
        syms.setdefault(sid, [kind, since, "-", detail])

    print(f"# Go standard library API surface — GENERATED by build/surface_go.py, do not edit")
    print(f"# source: $GOROOT/api/go1*.txt, through {latest}; package unsafe added by hand")
    print(f"# symbols: {len(syms)} (constants excluded)")
    print("# symbol\tkind\tsince\tdeprecated\tdetail")
    for sym in sorted(syms):
        k, since, dep, detail = syms[sym]
        print(f"{sym}\t{k}\t{since}\t{dep}\t{detail}")
    if unparsed:
        print(f"warning: {unparsed} api lines not parsed", file=sys.stderr)


if __name__ == "__main__":
    main()
