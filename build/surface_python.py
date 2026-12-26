#!/usr/bin/env python3
"""
The Python standard-library API surface, enumerated from the typeshed stubs
bundled in the pinned mypy (C17, C18; python-surface-gaps C5, C12-C22). Run with
the .venv-oracle Python:

    make surface-python
    .venv-oracle/bin/python build/surface_python.py [--previous coverage/python-api-surface.txt] \\
        [--keep coverage/python-api-surface.txt] > coverage/python-api-surface.txt

What is enumerated: the union of Python 3.10-3.15 (VERSIONS) on linux, win32
and darwin, 18 builds.
  - each version builds every public module (no `_`-prefixed part) whose
    stdlib/VERSIONS range covers it, packages expanded to the submodules on
    disk, each governed by its longest VERSIONS prefix, with resolve.build once
    per platform (C24), walked with Resolver.items (C18, C28, C43, C44; the
    private module-level functions and variables of C14 included);
  - the private classes a public item's return or declared type reaches (Q17,
    Resolver.items), under their own fullname (`os._Environ`), with a
    `# package` line for their module (`_hashlib` for `_hashlib.HASH`);
  - merge_versions folds an id another build spells differently into one
    survivor (C18), and gives each item `added=`/`removed=` from the versions
    its object exists in under any spelling (C20), its details from the 3.14
    builds or else from the newest version that has it (C10, C21), and the
    spellings of every build (`aliases=`).

Output (stdout): four header lines, one `# package <module> <module>` line per
module, then `# symbol kind since deprecated detail` and one TSV line per item,
sorted by id. `since` is `mypy<version>`, carried forward from `--previous`
for an id it lists (C27); a --previous path that does not exist is empty
history (one note on stderr). `deprecated` is `yes` when the stub marks the
definition `@deprecated`, else `-`. `detail` is `;`-joined platforms / added /
removed / aliases / bases / returns / type (C17; empty fields left out).
`--keep` names a surface whose every id must stay an item (C9, C12).

The stubs are analysed, never imported; nothing here imports mypy's CLI entry
points (invariant I2). Exit 2: resolve.check_pins failed. Exit 1: a blocking
error in any build (C16), a fold the builds cannot settle (MergeError), no
items, an item outside every listed module, or a --keep id missing from the
result (unless in KEEP_EXEMPT). On every failure stdout is empty.
"""
import argparse, collections, dataclasses, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "tools", "oracle", "python"))
import resolve  # noqa: E402
from mypy.errors import CompileError  # noqa: E402
from mypy.modulefinder import BuildSource  # noqa: E402

SINCE = f"mypy{resolve.MYPY_VERSION}"
CALLABLE_KINDS = ("function", "class")    # preferred over variable/alias when platforms differ


def log(msg):
    print(f"surface_python: {msg}", file=sys.stderr)


read_versions = resolve.read_versions     # stdlib/VERSIONS -> {module: (first, last or None)}


def _private(mod):
    return any(p.startswith("_") for p in mod.split("."))


def stub_modules(versions):
    """every public module with a stub on disk -> the VERSIONS entry governing it
    (its longest prefix)"""
    mods = set()
    for entry in versions:
        if _private(entry):
            continue
        path = os.path.join(resolve.STDLIB, *entry.split("."))
        if os.path.isdir(path):
            for d, _, names in os.walk(path):
                for n in names:
                    if n.endswith(".pyi"):
                        rel = os.path.relpath(os.path.join(d, n[:-4]), resolve.STDLIB).replace(os.sep, ".")
                        mods.add(rel[:-len(".__init__")] if rel.endswith(".__init__") else rel)
        elif os.path.isfile(path + ".pyi"):
            mods.add(entry)
    out = {}
    for m in mods:
        if _private(m):
            continue
        parts = m.split(".")
        out[m] = next(".".join(parts[:i]) for i in range(len(parts), 0, -1) if ".".join(parts[:i]) in versions)
    return out


def build_items(mods, platform, version):
    """build `mods` together -> ({id: Item}, [modules not loaded], not-items Counter,
    {reachable private class: its module} (Q17))"""
    src = "".join(f"import {m}\n" for m in sorted(mods))
    res = resolve.build([BuildSource(None, "__surface__", src)], platform, version)
    r = resolve.Resolver(res.files)
    items = {i.id: i for i in r.items(mods)}
    reach = {c: owning_module(c, res.files) for c in r.reachable}
    return items, sorted(set(mods) - res.files.keys()), r.not_items, reach


VERSIONS = ((3, 10), (3, 11), (3, 12), (3, 13), (3, 14), (3, 15))
DETAIL_VERSION = (3, 14)
# committed ids allowed to leave the surface (C9, C22): empty; a non-empty value
# needs the user's approval
KEEP_EXEMPT = frozenset()


class MergeError(Exception):
    """a fold the builds cannot settle (C18): `reason` is two-survivors, chain or tie"""

    def __init__(self, reason, ids):
        super().__init__(f"{reason}: {', '.join(ids)}")
        self.reason, self.ids = reason, tuple(ids)


def _text(v):
    return f"{v[0]}.{v[1]}"


def _platform_order(p):
    return (resolve.PLATFORMS.index(p) if p in resolve.PLATFORMS else len(resolve.PLATFORMS), p)


def _fold(item_versions, links):
    """C18 (2)-(4): {folded id: its survivor}, or MergeError"""
    into = collections.defaultdict(set)
    for x, y in sorted(links):
        at_x, at_y = DETAIL_VERSION in item_versions[x], DETAIL_VERSION in item_versions[y]
        if at_x and at_y:                         # both items at 3.14: both stay (C9)
            continue
        if at_x or at_y:
            survivor, gone = (x, y) if at_x else (y, x)
        else:
            nx, ny = max(item_versions[x]), max(item_versions[y])
            if nx == ny:                          # both items in the newest version: never guessed
                raise MergeError("tie", (x, y))
            survivor, gone = (x, y) if nx > ny else (y, x)
        into[gone].add(survivor)
    for gone in sorted(into):
        if len(into[gone]) > 1:
            raise MergeError("two-survivors", (gone, *sorted(into[gone])))
    fold = {g: next(iter(s)) for g, s in into.items()}
    for gone in sorted(fold):
        if fold[gone] in fold:                    # a survivor that is itself folded
            raise MergeError("chain", (gone, fold[gone], fold[fold[gone]]))
    return fold


def merge_versions(obs):
    """every (version, platform) build's items -> the merged items, sorted by id
    (C10, C18, C20, C21). Decided from the builds alone."""
    item_versions = collections.defaultdict(set)
    for (v, _), items in obs.items():
        for it in items:
            item_versions[it.id].add(v)
    # (1) links: one id lists the other among its spellings, both items somewhere
    links = {tuple(sorted((it.id, a))) for items in obs.values() for it in items
             for a in it.aliases if a != it.id and a in item_versions}
    fold = _fold(item_versions, links)

    def rename(iid):                              # a folded id and its members
        parts = iid.split(".")
        for k in range(len(parts), 0, -1):
            if (pre := ".".join(parts[:k])) in fold:
                return fold[pre] + iid[len(pre):]
        return iid

    # the observations under their merged ids: {id: {version: [(platform, Item)]}}
    seen = collections.defaultdict(lambda: collections.defaultdict(list))
    spelled = collections.defaultdict(lambda: collections.defaultdict(set))   # v -> spelling -> ids
    aliases = collections.defaultdict(set)
    for (v, p), items in obs.items():
        for it in items:
            iid = rename(it.id)
            seen[iid][v].append((p, it))
            own = set(it.aliases) | ({it.id} if iid != it.id and it.id in fold else set())
            aliases[iid] |= own
            for a in own:
                spelled[v][a].add(iid)

    def present(iid, v):
        """C20: an item at v, or spelled at v through an item listing it or its owner"""
        if v in seen[iid]:
            return True
        parts = iid.split(".")
        for k in range(len(parts), 0, -1):
            pre = ".".join(parts[:k])
            rest = iid[len(pre):]
            if any(v in seen.get(owner + rest, ()) for owner in spelled[v].get(pre, ())):
                return True
        return False

    out, conflicts, dropped = [], 0, 0
    for iid in sorted(seen):
        present_in = [v for v in VERSIONS if present(iid, v)]
        dv = DETAIL_VERSION if DETAIL_VERSION in seen[iid] else max(seen[iid])
        merged = None
        for p, it in sorted(seen[iid][dv], key=lambda pi: _platform_order(pi[0])):
            if merged is None:
                merged = dataclasses.replace(it, platforms=frozenset({p}))
                continue
            conflicts += merged.kind != it.kind
            # `realpath = abspath` on one platform, `def realpath` on another: the
            # callable kind wins; otherwise the first platform's kind is kept
            kind = it.kind if it.kind in CALLABLE_KINDS and merged.kind not in CALLABLE_KINDS else merged.kind
            merged = dataclasses.replace(
                merged, kind=kind, platforms=merged.platforms | {p},
                bases=merged.bases + tuple(b for b in it.bases if b not in merged.bases),
                returns=tuple(sorted(set(merged.returns) | set(it.returns))),
                type=tuple(sorted(set(merged.type) | set(it.type))),
                deprecated=merged.deprecated or it.deprecated)
        # C18(3), extended at slice 2 review: a folded id is a spelling of its
        # survivor, so a reference to it names the survivor (order kept, repeats
        # and a self-reference dropped)
        def refs(ids):
            return tuple(dict.fromkeys(r for r in map(rename, ids) if r != iid))
        merged = dataclasses.replace(merged, bases=refs(merged.bases),
                                     returns=tuple(sorted(refs(merged.returns))), type=tuple(sorted(refs(merged.type))))
        first, last = present_in[0], present_in[-1]
        dropped += sum(1 for a in aliases[iid] if a in seen)
        out.append(dataclasses.replace(
            merged, id=iid,
            added=_text(first) if first > VERSIONS[0] else None,
            removed=_text((last[0], last[1] + 1)) if last < VERSIONS[-1] else None,
            aliases=tuple(sorted(a for a in aliases[iid] if a not in seen))))
    reowned = sum(1 for i in seen if i not in item_versions)
    log(f"merge: {len(fold)} ids folded into another ({len(links)} links), {reowned} members re-owned, "
        f"{dropped} aliases dropped as item ids (C9), kind differs across platforms: {conflicts}")
    return out


def read_previous(path):
    """--previous -> {id: since}; a missing file is empty history"""
    if not os.path.exists(path):
        print(f"no previous surface; since starts at {SINCE}", file=sys.stderr)
        return {}
    since = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.startswith("#") or not line.strip():
                continue
            fields = line.rstrip("\n").split("\t")
            since[fields[0]] = fields[2]
    return since


def read_ids(path):
    """--keep -> the ids the surface at `path` lists"""
    with open(path, encoding="utf-8") as f:
        return {line.rstrip("\r\n").split("\t", 1)[0] for line in f if line.strip() and not line.startswith("#")}


def detail(it):
    fields = [("platforms", ",".join(p for p in resolve.PLATFORMS if p in it.platforms)),
              ("added", it.added or ""), ("removed", it.removed or ""), ("aliases", ",".join(it.aliases)),
              ("bases", ",".join(it.bases)), ("returns", ",".join(it.returns)),
              ("type", ",".join(it.type))]
    return ";".join(f"{k}={v}" for k, v in fields if v) or "-"


def owning_module(iid, modules):
    parts = iid.split(".")
    return next((".".join(parts[:i]) for i in range(len(parts) - 1, 0, -1) if ".".join(parts[:i]) in modules), None)


def live(governed, versions, v):
    """the public modules whose VERSIONS entry covers version v"""
    return sorted(m for m, e in governed.items()
                  if versions[e][0] <= v and (versions[e][1] is None or versions[e][1] >= v))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--previous", default="", help="the surface this one replaces (since carry-forward)")
    ap.add_argument("--keep", default="", help="a surface whose every id must stay an item (C9)")
    args = ap.parse_args(argv)
    try:
        resolve.check_pins()
    except resolve.PinError as e:
        log(f"pin mismatch: {e}")
        return 2
    previous = read_previous(args.previous)
    try:
        keep = read_ids(args.keep) if args.keep else set()
    except OSError as e:
        log(f"--keep: {e}")
        return 1
    if args.keep and not keep:                  # an empty or truncated file would check nothing
        log(f"--keep: {args.keep} lists no id")
        return 1

    versions = read_versions()
    governed = stub_modules(versions)
    obs, loaded, reach, not_items = {}, set(), {}, collections.Counter()
    for v in VERSIONS:
        mods = live(governed, versions, v)
        for p in resolve.PLATFORMS:
            try:
                items, missing, skipped, reached = build_items(mods, p, v)
            except CompileError as e:           # C16: no fallback, no partial surface
                log(f"blocking error building the {_text(v)} stubs on {p}: {e.messages[:1]}")
                return 1
            for m in missing:
                log(f"{m} not loaded at {_text(v)} on {p}")
            loaded |= set(mods) - set(missing)
            reach.update(reached)
            not_items += skipped
            obs[(v, p)] = list(items.values())
            log(f"{p}: {len(items)} items at {_text(v)}")

    try:
        merged = merge_versions(obs)
    except MergeError as e:
        log(f"{e.reason}: {', '.join(e.ids)}")
        return 1
    if not merged:
        log("no items")
        return 1
    ids = {it.id for it in merged}
    gone = sorted(keep - ids - KEEP_EXEMPT)
    if gone:
        log(f"{len(gone)} ids of {args.keep} are not items: {', '.join(gone)}")
        return 1
    loaded |= {m for c, m in reach.items() if c in ids and m}     # `_hashlib` for `_hashlib.HASH` (Q17)
    orphans = sorted(i for i in ids if owning_module(i, loaded) is None)
    if orphans:
        log(f"{len(orphans)} items outside every listed module, e.g. {orphans[:3]}")
        return 1

    out = [f"# Python stdlib API surface — GENERATED by build/surface_python.py, do not edit",
           f"# source: typeshed bundled in mypy {resolve.MYPY_VERSION}",
           f"# typeshed-sha256: {resolve.TYPESHED_SHA256}",
           "# split: module"]
    out += [f"# package {m} {m}" for m in sorted(loaded)]
    out.append("# symbol\tkind\tsince\tdeprecated\tdetail")
    for it in merged:
        out.append(f"{it.id}\t{it.kind}\t{previous.get(it.id, SINCE)}\t{'yes' if it.deprecated else '-'}\t{detail(it)}")
    sys.stdout.write("\n".join(out) + "\n")

    per = collections.Counter(p for it in merged for p in it.platforms)
    log(f"{len(merged)} items ({', '.join(f'{p} {per[p]}' for p in resolve.PLATFORMS)}); "
        f"added= {sum(1 for it in merged if it.added)}, removed= {sum(1 for it in merged if it.removed)}")
    log("not items: " + (", ".join(f"{k} {v}" for k, v in sorted(not_items.items())) or "none"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
