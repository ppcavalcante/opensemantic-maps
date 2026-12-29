#!/usr/bin/env python3
"""
Make a C# corpus's dependency lock at pin time (csharp-map 03 `make-lock.py`; C33, C38, C45, C50,
C66, C79, C84, C94 (4)). Run it by hand with `python3 -I`, never from `make regress-csharp`:

    make-lock.py <corpus> [--dotnet D]

The corpus must be fetched and verified at its pin (`tools/corpus.py verify`). Its in-scope
`.csproj` files are listed from git (regular files only, by mode, in C84's path grammar; a link or
a refused name is counted, never read) and read by our tool's one project reader, `launch.py
projects` (C84 (1)); this script reads only the TSV that writes. Each PackageReference the reader
refused is printed escaped, at most 50 (C84 (3)).

Then, per project of the TSV in its order, index n from 1, that has packages: a generated project
`p<n>/gen.csproj`, written by xml.etree with only `Sdk="Microsoft.NET.Sdk"`, `TargetFramework`
net10.0 and the checked items of the project and its in-root ProjectReference closure (the
project's own version of an id wins, else the highest), is restored by `launch.py restore` in its
own fresh run directory (C38, C66, C79). From each `project.assets.json`: every package library's
id, version and net10.0 compile paths, and the NU1603 and NU1608 warnings (C45); from the
restore's package folder, each package's `.nupkg` sha512 as downloaded (the assets file's sha512
is NuGet's content hash, which differs for a signed package, and fetch compares the file).

The packages are merged by (id, version), with the union of their project sets, into
`deps/<corpus>.lock` (`<id> <version> <sha512> <project>,... <compile path>...`, C39), with
`deps/<corpus>.projects`, the TSV the lock was made from (C94 (4)), and `deps/<corpus>.warnings`
(`<code> <project index> <id> <version>`, C84 (3)). The three are written to temporary names
and renamed only after the lock passes `csdeps.py check-lock` against the TSV, so a failed run
leaves the earlier files as they were; the lock is renamed last, so a failed rename never leaves
a new lock beside an earlier run's TSV. It can leave a new TSV beside the earlier lock, and
`check-lock` matches packages by id only: a drift in versions alone between `.projects` and
`.lock` is not detected (rerun this script after any failure).

Exit: 0 written; 1 a restore, the reader or a check failed; 2 a usage error or a corpus that is
not fetched at its pin.
"""
import argparse, collections, json, os, pathlib, re, shutil, subprocess, sys
import xml.etree.ElementTree as ET

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import corpus  # noqa: E402
import csdeps  # noqa: E402

LAUNCH = HERE.parent / "launch.py"
DOTNET = "/usr/local/share/dotnet/dotnet"
WORK = ROOT / "scan-results" / "csharp-map" / "locks"
FRAMEWORK = "net10.0"
WARNINGS = ("NU1603", "NU1608")
SHOWN = 50
ASSETS_VERSIONS = (3, 4)          # SDK 11.0.101 writes 4 (measured), with the same targets and libraries


class Failed(Exception):
    pass


def say(text):
    print(f"make-lock.py: {text}", file=sys.stderr)


def version_key(v):
    """NuGet's order of two versions in C38's grammar: the release numbers, then a release above
    any prerelease, then the labels part by part (a number below a word, words case-insensitive)"""
    release, _, pre = v.partition("-")
    nums = tuple(int(n) for n in release.split(".")) + (0,) * (4 - release.count(".") - 1)
    labels = tuple((0, int(p), "") if p.isdigit() else (1, 0, p.lower()) for p in pre.split(".")) if pre else ()
    return nums, not pre, labels


def listed_projects(c, tree):
    """the in-scope .csproj files git lists as regular files with a name in C84's grammar ->
    ([path], {reason: n}) of those left out"""
    p = corpus.git(tree, "ls-files", "-s", "-z", capture_output=True)
    if p.returncode:
        raise Failed("git ls-files failed in the corpus")
    keep, skipped = [], collections.Counter()
    for entry in p.stdout.split(b"\0"):
        if not entry:
            continue
        meta, _, raw = entry.partition(b"\t")
        if not raw.lower().endswith(b".csproj"):
            continue
        if corpus.refused_name(raw):
            skipped["refused-name"] += 1
            continue
        rel = raw.decode("utf-8")
        if not corpus.in_scope(rel, c):
            continue
        if meta.split(b" ")[0] not in (b"100644", b"100755"):
            skipped["not-regular"] += 1
        elif not csdeps.project_path(rel):
            skipped["path-grammar"] += 1
        else:
            keep.append(rel)
    return sorted(keep), skipped


def run_projects(tree, rels, work, dotnet):
    """`launch.py projects` on the listed files -> the TSV's path"""
    listing, out = work / "projects.list", work / "projects.tsv"
    listing.write_text("".join(f"{r}\n" for r in rels), encoding="ascii")
    p = subprocess.run([sys.executable, "-I", str(LAUNCH), "projects", "--dotnet", dotnet, "--root",
                        os.path.realpath(tree), "--projects", str(listing), "--out", str(out)],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace")
    sys.stderr.write(p.stderr)
    if p.returncode:
        raise Failed(f"launch.py projects exited {p.returncode}")
    return out


def launch_restore(dotnet):
    """the default restore: `launch.py restore` -> fn(gen.csproj, index, assets out, hashes out)"""
    def restore(gen, index, out, hashes):
        p = subprocess.run([sys.executable, "-I", str(LAUNCH), "restore", "--dotnet", dotnet, "--project", str(gen),
                            "--index", str(index), "--out", str(out), "--hashes", str(hashes)],
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, errors="replace")
        sys.stderr.write(p.stderr)
        if p.returncode:
            raise Failed(f"launch.py restore of p{index} exited {p.returncode}")
    return restore


def generated(path, items):
    """C38: the generated project, written by xml.etree with only the SDK, the framework and items"""
    proj = ET.Element("Project", {"Sdk": "Microsoft.NET.Sdk"})
    ET.SubElement(ET.SubElement(proj, "PropertyGroup"), "TargetFramework").text = FRAMEWORK
    if items:
        group = ET.SubElement(proj, "ItemGroup")
        for pid, v in items:
            ET.SubElement(group, "PackageReference", {"Include": pid, "Version": v})
    ET.indent(proj)
    path.parent.mkdir(mode=0o700)
    with open(path, "xb") as f:
        f.write(ET.tostring(proj) + b"\n")


def closure_items(tsv, project):
    """the project's own checked packages, then its closure's: its own version of an id wins, else
    the highest -> [(id, version)] sorted by id"""
    own = {i.lower(): (i, v) for i, v in tsv.packages[project]}
    other = {}
    for ref in tsv.references[project]:
        for i, v in tsv.packages[ref]:
            k = i.lower()
            if k not in own and (k not in other or version_key(v) > version_key(other[k][1])):
                other[k] = (i, v)
    return [x for _, x in sorted({**other, **own}.items())]


def read_hashes(path, index):
    """launch.py restore's stored-package TSV -> {(id lower, version lower): sha512}"""
    out = {}
    for line in pathlib.Path(path).read_text(encoding="ascii").splitlines():
        key, _, sha = line.partition("\t")
        pid, _, v = key.partition("/")
        if not (csdeps.DEP_ID.fullmatch(pid) and csdeps.DEP_VERSION.fullmatch(v) and re.fullmatch(csdeps.SHA512, sha)):
            raise Failed(f"p{index}: a stored-package line outside its grammar")
        out[pid.lower(), v.lower()] = sha
    return out


def read_assets(path, index, hashes):
    """project.assets.json, with the stored packages' sha512 (`hashes`) ->
    ([(id, version, sha512, compile paths)], [(code, index, id, version)]); the lock takes the
    stored .nupkg's sha512, which fetch compares, not the assets file's NuGet content hash"""
    data = json.loads(pathlib.Path(path).read_bytes().decode("utf-8"))
    if data.get("version") not in ASSETS_VERSIONS or FRAMEWORK not in data.get("targets", {}):
        seen = ", ".join(csdeps.shown(str(t), 40) for t in list(data.get("targets", {}))[:4])
        raise Failed(f"p{index}: project.assets.json is not version {'/'.join(map(str, ASSETS_VERSIONS))} with a "
                     f"{FRAMEWORK} target (version {csdeps.shown(str(data.get('version')), 8)}, targets {seen})")
    target, out, resolved = data["targets"][FRAMEWORK], [], {}
    for key, lib in sorted(data.get("libraries", {}).items()):
        if lib.get("type") != "package":
            continue
        pid, _, version = key.partition("/")
        compile_ = target.get(key, {}).get("compile", {})
        paths = sorted(p for p in compile_ if not p.endswith("/_._"))
        if not (csdeps.DEP_ID.fullmatch(pid) and csdeps.DEP_VERSION.fullmatch(version)
                and all(csdeps.compile_path(p) for p in paths)):
            raise Failed(f"p{index}: a library outside the lock grammar: {csdeps.shown(key)}")
        sha = hashes.get((pid.lower(), version.lower()))
        if sha is None:
            raise Failed(f"p{index}: {pid} {version}: no stored .nupkg in the restore's package folder")
        out.append((pid, version, sha, paths))
        resolved[pid.lower()] = version
    warnings, others = [], collections.Counter()
    for log in data.get("logs", []):
        code = log.get("code", "")
        if code in WARNINGS:
            pid = log.get("libraryId", "")
            v = resolved.get(pid.lower(), "")
            if not (csdeps.DEP_ID.fullmatch(pid) and csdeps.DEP_VERSION.fullmatch(v)):
                raise Failed(f"p{index}: a {code} warning outside the review grammar: {csdeps.shown(pid)}")
            warnings.append((code, index, pid, v))
        else:
            others[csdeps.shown(code, 16)] += 1
    for code, n in sorted(others.items()):
        say(f"p{index}: {n} {code} log message(s), not reviewed (C45 names NU1603 and NU1608)")
    return out, warnings


def make_lock(c, tree, out_dir, work, dotnet=DOTNET, restore=None):
    """make deps/<c>.lock, .projects and .warnings under out_dir (module docstring) -> exit status"""
    restore = restore or launch_restore(dotnet)
    try:
        if os.path.lexists(work):
            shutil.rmtree(work)
        work.mkdir(parents=True, mode=0o700)
        rels, skipped = listed_projects(c, tree)
        for reason, n in sorted(skipped.items()):
            say(f"{n} .csproj file(s) left out: {reason}")
        if not rels:
            raise Failed("no in-scope .csproj file")
        tsv_path = run_projects(tree, rels, work, dotnet)
        tsv = csdeps.parse_projects(tsv_path)
        for proj, pid, v in tsv.refused[:SHOWN]:
            say(f"refused PackageReference {csdeps.shown(pid)} {csdeps.shown(v)} in {csdeps.shown(proj)}")
        say(f"{len(tsv.refused)} PackageReference item(s) refused (C38), at most {SHOWN} shown")
        for name, path, n in tsv.counts:
            say(f"#count {name} {csdeps.shown(path)} {n}")
        merged, warnings = {}, []
        for index, project in enumerate(tsv.sdk, 1):
            items = closure_items(tsv, project)
            if not items:
                continue
            gen = work / f"p{index}" / "gen.csproj"
            generated(gen, items)
            assets, hashes = work / f"p{index}.assets.json", work / f"p{index}.nupkg-sha512.tsv"
            restore(gen, index, assets, hashes)
            libs, warns = read_assets(assets, index, read_hashes(hashes, index))
            warnings += warns
            for pid, v, sha, paths in libs:
                d = merged.setdefault((pid.lower(), v.lower()), {"id": pid, "version": v, "sha512": sha,
                                                                 "projects": set(), "paths": paths})
                if d["sha512"] != sha or d["paths"] != paths:
                    raise Failed(f"{pid} {v}: two restores disagree on its sha512 or compile paths")
                d["projects"].add(project)
        if not merged:
            raise Failed("no package restored")
        lines = [" ".join([d["id"], d["version"], d["sha512"], ",".join(sorted(d["projects"])), *d["paths"]])
                 for _, d in sorted(merged.items(), key=lambda kv: (kv[0][0], version_key(kv[1]["version"])))]
        stem = out_dir / c.name
        # renamed in this order, the lock last: a failed rename never leaves a new lock beside the
        # .projects TSV of an earlier run. It can leave a new TSV beside the old lock, which
        # check-lock does not catch when only versions differ (it matches packages by id)
        files = {stem.with_suffix(".projects"): tsv_path.read_bytes(),
                 stem.with_suffix(".warnings"): "".join(f"{a} {b} {i} {v}\n" for a, b, i, v in sorted(set(warnings)))
                 .encode("ascii"),
                 stem.with_suffix(".lock"): "".join(f"{x}\n" for x in lines).encode("ascii")}
        tmps = {}
        try:
            for path, data in files.items():
                tmp = path.with_name(path.name + ".tmp")
                with open(tmp, "xb") as f:
                    f.write(data)
                tmps[path] = tmp
            csdeps.check_lock(str(tmps[stem.with_suffix(".lock")]), str(tmps[stem.with_suffix(".projects")]))
            for path, tmp in tmps.items():
                os.replace(tmp, path)
        finally:
            for tmp in tmps.values():
                if os.path.lexists(tmp):
                    os.unlink(tmp)
        say(f"{c.name}: {len(lines)} packages locked for {len(tsv.sdk)} projects, {len(set(warnings))} "
            f"NU1603/NU1608 warning(s)")
        return 0
    except (Failed, csdeps.LockError, OSError, ValueError, KeyError) as e:
        say(f"error: {e}")
        return 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("corpus")
    ap.add_argument("--dotnet", default=DOTNET)
    a = ap.parse_args(argv)
    try:
        c = {x.name: x for x in corpus.load()}[a.corpus]
    except KeyError:
        say(f"error: no corpus {csdeps.shown(a.corpus)} in corpus.yaml")
        return 2
    if "csharp" not in c.langs:
        say(f"error: corpus {c.name} is not a C# corpus")
        return 2
    tree = ROOT / "corpus" / c.name
    why = corpus.verify(c, tree)
    if why:
        say(f"error: {why}")
        return 2
    return make_lock(c, tree, HERE, WORK / c.name, a.dotnet)


if __name__ == "__main__":
    sys.exit(main())
