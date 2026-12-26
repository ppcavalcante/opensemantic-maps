#!/usr/bin/env python3
"""
Slice 6 (C61, T34): the oracle's f-string fix removes exactly the phantom rows.
Evidence only; nothing in `make` runs this.

    .venv-oracle/bin/python docs/plans/python-map/evidence/fstring-check.py BEFORE_DIR AFTER_DIR

Each directory holds `<corpus>.tsv`, the oracle's stdout for corpus/<corpus>
(one platform), from before and after the change. For each corpus it prints

    <corpus> removed=<n> join=<j> format=<f> other-changes=<k>

A removed row is accounted for when its id is `builtins.str.join` or
`builtins.str.format` and its (file, line) lies on an `ast.JoinedStr` of the
corpus source (between its lineno and end_lineno), re-parsed here with `ast`.
other-changes counts every other removed row and every added row (a changed
row is one of each). Exit 0 only when other-changes is 0 for every corpus and
each corpus lost at least one row; exit 2 on no input or mismatched corpora.
"""
import ast, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[4]
PHANTOM_IDS = {"builtins.str.join": "join", "builtins.str.format": "format"}


def rows(path):
    return {tuple(line.split("\t")) for line in path.read_text(encoding="utf-8").splitlines() if line}


def fstring_lines(path, cache={}):
    """the lines an ast.JoinedStr of the file spans"""
    if path not in cache:
        tree = ast.parse(path.read_bytes(), str(path))
        cache[path] = {n for j in ast.walk(tree) if isinstance(j, ast.JoinedStr)
                       for n in range(j.lineno, j.end_lineno + 1)}
    return cache[path]


def check(corpus, before, after):
    removed, added = before - after, after - before
    kinds, other = {"join": 0, "format": 0}, len(added)
    for sid, _form, rel, line in removed:
        kind = PHANTOM_IDS.get(sid)
        if kind and int(line) in fstring_lines(ROOT / "corpus" / corpus / rel):
            kinds[kind] += 1
        else:
            other += 1
            print(f"  unexpected removal: {sid} {_form} {rel}:{line}", file=sys.stderr)
    for row in sorted(added):
        print(f"  unexpected addition: {' '.join(row)}", file=sys.stderr)
    print(f"{corpus} removed={len(removed)} join={kinds['join']} format={kinds['format']} other-changes={other}")
    return other == 0 and len(removed) > 0


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__.split("\n\n")[1])
    before_dir, after_dir = map(pathlib.Path, sys.argv[1:])
    corpora = sorted(p.stem for p in before_dir.glob("*.tsv"))
    if not corpora:
        print(f"fstring-check: no .tsv in {before_dir}", file=sys.stderr)
        sys.exit(2)
    if corpora != sorted(p.stem for p in after_dir.glob("*.tsv")):
        print(f"fstring-check: {before_dir} and {after_dir} hold different corpora", file=sys.stderr)
        sys.exit(2)
    ok = True
    for c in corpora:
        before = rows(before_dir / f"{c}.tsv")
        if not before:
            print(f"fstring-check: {before_dir / c}.tsv is empty", file=sys.stderr)
            sys.exit(2)
        ok &= check(c, before, rows(after_dir / f"{c}.tsv"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
