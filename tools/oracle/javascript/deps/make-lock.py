#!/usr/bin/env python3
"""
Make a corpus's reviewed dependency lock, once per corpus pin (js-map C22, C26,
C39, C50, C51, C93). No package manager ever runs on a corpus.

    make-lock.py npm PACKAGE_LOCK --scope KEY...     a package-lock.json (v2/v3)
    make-lock.py pnpm PNPM_LOCK --scope GLOB...      a pnpm-lock.yaml (v9)
    make-lock.py npm-resolve PACKAGE_JSON OUTDIR     write OUTDIR/package-lock.json

`npm` and `pnpm` print the lock (tools/jsdeps.py's format, sorted by name) on
stdout: the production closure (dependencies, optionalDependencies and the
peers present in the lock) of the scoped packages, plus the `@types/*` they
need, which are the `@types/*` direct dependencies of any kind of each scoped
package and of the workspace packages above it (Node's resolution walks up to
them). A scope is a package-lock key (`.` the root) or a glob over the
pnpm-lock importers. A workspace package reached by a `link:` is left out of
the lock and its dependencies followed (C93); a link outside the workspace is
refused. @types/node and typescript are dropped and each dropped line listed on
stderr (C39); so is each duplicate version dropped (one version per name, C49:
the shallowest, then the highest). Each package of the pinned Express typing
closure (jsdeps.PINNED_CLOSURE) is dropped, its own dependencies followed, and
listed on stderr as `dropped (C14) <name> <version>` (express-map C14, C48). In
pnpm mode a package whose entry declares `cpu` (a native build for one platform,
required or optional) is dropped, its dependencies not followed, and listed as
`dropped (platform) <name> <version>` (express-map slice 5). Refused, exit 2: a git, http, file: or
other non-registry source, an npm: alias, an entry without a sha512, a name or
version the lock format refuses, a YAML tag (safe_load), a dependency missing
from the lock.

`npm-resolve` (C50) writes a reduced copy of PACKAGE_JSON (name, version,
dependencies, optionalDependencies; every spec a semver range, else exit 2
before any process starts) into OUTDIR, which must be empty or absent and not
under corpus/, and runs the pinned npm there by absolute path with an
allowlisted environment, empty user and global configs, the public registry,
`--ignore-scripts --package-lock-only --before=2026-08-24 --no-audit --no-fund`.
npm's stdout and stderr pass through (plan evidence).
"""
import argparse, fnmatch, json, os, pathlib, posixpath, re, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools"))
import jsdeps  # noqa: E402  (the lock format has one owner)

DROP = ("@types/node", "typescript")          # the oracle's pinned copies (C39)
MAX_LOCK = 64 << 20


class Refused(Exception):
    pass


def shown(text):
    """corpus text for a message: printable ASCII, anything else as \\uXXXX"""
    return re.sub(r"[^\x20-\x7e]", lambda m: f"\\u{ord(m.group()):04x}", str(text))


def semver_key(v):
    m = re.match(r"(\d+)\.(\d+)\.(\d+)(-[^+]*)?", v)
    return (int(m[1]), int(m[2]), int(m[3]), 0 if m[4] else 1, m[4] or "")


class Closure:
    """the packages reached from the scope: name -> {version: (depth, url, integrity)}"""

    def __init__(self):
        self.found = {}
        self.dropped = []
        self.closure = set()           # (name, version) of the pinned Express typing closure (C14)
        self.platform = set()          # (name, version) of a native platform build (pnpm `cpu`)
        self.workspaces = []

    def package(self, name, version, depth, integrity_field, resolved=None):
        """a registry package reached at `depth`; -> True when its dependencies are followed"""
        if not (isinstance(name, str) and jsdeps.NAME.fullmatch(name)):
            raise Refused(f"a package name the lock format refuses: {shown(name)}")
        if not (isinstance(version, str) and jsdeps.SEMVER.fullmatch(version)):
            raise Refused(f"{name}: a version the lock format refuses: {shown(version)}")
        if name in DROP:
            self.dropped.append(f"{name}\t{version}")
            return False
        if name in jsdeps.PINNED_CLOSURE:
            # express-map C14, C48: the oracle loads the closure from the tool package only;
            # dropped from the lock, its dependencies still followed
            first = (name, version) not in self.closure
            self.closure.add((name, version))
            return first
        link = jsdeps.tarball_url(name, version)
        if resolved is not None and resolved != link:
            raise Refused(f"{name}@{version}: not the registry tarball (git, http, file: or another URL)")
        sha512 = [x for x in str(integrity_field or "").split() if x.startswith("sha512-")]
        if len(sha512) != 1 or not jsdeps.INTEGRITY.fullmatch(sha512[0]):
            raise Refused(f"{name}@{version}: no sha512 integrity")
        seen = self.found.setdefault(name, {})
        first = version not in seen
        if first or depth < seen[version][0]:
            seen[version] = (depth, link, sha512[0])
        return first

    def lines(self):
        """-> (lock text, stderr notes)"""
        out, notes = [], [f"dropped: {d} (the oracle's pinned copy, C39)" for d in sorted(set(self.dropped))]
        notes += [f"dropped (C14) {n} {v}" for n, v in sorted(self.closure)]
        notes += [f"dropped (platform) {n} {v}" for n, v in sorted(self.platform)]
        notes += [f"workspace: {w} (left out, its dependencies followed, C93)" for w in sorted(set(self.workspaces))]
        for name in sorted(self.found):
            versions = self.found[name]
            keep = min(versions, key=lambda v: (versions[v][0], tuple(-x if isinstance(x, int) else 0
                                                                         for x in semver_key(v))))
            for v in sorted(versions):
                if v != keep:
                    notes.append(f"dropped duplicate: {name}\t{v} (kept {keep})")
            if name in jsdeps.TOOL_NAMES:
                raise Refused(f"{name}: a name the oracle takes from the tool root only")
            _, link, integrity = versions[keep]
            out.append(f"{name}\t{keep}\t{link}\t{integrity}\n")
        if not out:
            raise Refused("the closure is empty")
        return "".join(out), notes


def read_text(path):
    with open(path, "rb") as f:
        data = f.read(MAX_LOCK + 1)
    if len(data) > MAX_LOCK:
        raise Refused(f"{path}: over {MAX_LOCK >> 20} MiB")
    return data.decode("utf-8")


def is_types(name):
    return isinstance(name, str) and name.startswith("@types/")


# ---- npm: package-lock.json v2/v3 ------------------------------------------------
def npm_closure(path, scopes):
    doc = json.loads(read_text(path))
    if not isinstance(doc, dict) or doc.get("lockfileVersion") not in (2, 3) or not isinstance(doc.get("packages"), dict):
        raise Refused(f"{path}: not a package-lock.json v2 or v3")
    packages = doc["packages"]
    root = packages.get("", {})
    globs = root.get("workspaces") or []
    if isinstance(globs, dict):
        globs = globs.get("packages") or []
    workspace = {k for k in packages if k and not k.startswith("../") and not k.startswith("node_modules/")
                 and "/node_modules/" not in k and any(fnmatch.fnmatchcase(k, g) for g in globs)}
    workspace.add("")
    c = Closure()

    def keyname(key):
        return key.rsplit("node_modules/", 1)[-1]

    def resolve(name, frm):
        base = frm
        while True:
            cand = (base + "/" if base else "") + "node_modules/" + name
            if cand in packages:
                return cand
            if not base:
                return None
            i = base.rfind("/node_modules/")
            base = base[:i] if i >= 0 else ""

    def edges(key, entry, own):
        """(name, optional) of the entry's dependencies to follow"""
        out = []
        for kind, optional in (("dependencies", False), ("optionalDependencies", True), ("peerDependencies", True)):
            for n in sorted(entry.get(kind) or {}):
                meta = (entry.get("peerDependenciesMeta") or {}).get(n) or {}
                out.append((n, optional or meta.get("optional", False)))
        if own:
            out += [(n, False) for n in sorted(entry.get("devDependencies") or {}) if is_types(n)]
        return out

    def owners_above(key):
        """the workspace packages at or above key (the root included)"""
        return [w for w in sorted(workspace) if w == "" or key == w or key.startswith(w + "/")]

    queue, seen = [], set()
    for s in scopes:
        key = "" if s == "." else s
        if key not in packages or key not in workspace:
            raise Refused(f"--scope {shown(s)}: not the root or a workspace package of {path}")
        queue.append((key, 0, True))
    while queue:
        key, depth, own = queue.pop(0)
        if (key, own) in seen:
            continue
        seen.add((key, own))
        entry = packages[key]
        follow = []
        if own:
            c.workspaces.append(key or ".")
            follow = edges(key, entry, True)
            for w in owners_above(key):
                follow += [(n, False) for kind in ("dependencies", "devDependencies", "optionalDependencies")
                           for n in sorted(packages[w].get(kind) or {}) if is_types(n)]
        else:
            follow = edges(key, entry, False)
        for name, optional in follow:
            target = resolve(name, key)
            if target is None:
                if optional:
                    continue
                raise Refused(f"{shown(name)}: a dependency missing from {path}")
            t = packages[target]
            if t.get("link"):
                real = t.get("resolved")
                if real not in workspace:
                    raise Refused(f"{shown(name)}: a link outside the workspace ({shown(real)})")
                queue.append((real, depth + 1, True))
                continue
            if t.get("inBundle"):
                continue                       # inside its parent's tarball
            if "name" in t and t["name"] != keyname(target):
                raise Refused(f"{shown(keyname(target))}: an npm: alias of {shown(t['name'])}")
            if c.package(keyname(target), t.get("version"), depth + 1, t.get("integrity"), t.get("resolved", "")):
                queue.append((target, depth + 1, False))
    return c


# ---- pnpm: pnpm-lock.yaml v9 -----------------------------------------------------
PEERS = re.compile(r"\(.*\)$")


def pnpm_closure(path, scopes):
    import yaml
    try:
        docs = [d for d in yaml.safe_load_all(read_text(path)) if isinstance(d, dict) and "importers" in d]
    except yaml.YAMLError as e:
        raise Refused(f"{path}: not safe YAML ({type(e).__name__})") from None
    # pnpm 11+ writes a first document for its own packageManagerDependencies
    env_only = {"configDependencies", "packageManagerDependencies"}
    docs = [d for d in docs if not all(isinstance(v, dict) and set(v) <= env_only for v in (d["importers"] or {}).values())]
    if len(docs) != 1:
        raise Refused(f"{path}: {len(docs)} lockfile documents with importers, not one")
    doc = docs[0]
    if doc.get("lockfileVersion") != "9.0":
        raise Refused(f"{path}: lockfileVersion is not '9.0'")
    importers = doc.get("importers") or {}
    snapshots = doc.get("snapshots") or {}
    packages = doc.get("packages") or {}
    c = Closure()

    def target_of(version, frm):
        """a dependency's version string -> ("importer", path) | ("registry", snapshot key);
        an importer's link is relative to the importer, a registry snapshot's (a root
        `workspace:` override, express-map slice 5) to the lockfile root"""
        if not isinstance(version, str):
            raise Refused(f"{path}: a dependency without a version string")
        if version.startswith("link:"):
            t = posixpath.normpath(posixpath.join(frm if frm is not None else ".", version[5:]))
            if t not in importers:
                raise Refused(f"a link outside the workspace ({shown(version)})")
            return ("importer", t)
        if re.match(r"\d", version):
            return ("registry", version)
        raise Refused(f"not a registry version (an npm: alias, git, http, file: or workspace: source): {shown(version)}")

    def deps_of(block, own):
        out = []
        for kind, optional in (("dependencies", False), ("optionalDependencies", True), ("devDependencies", False)):
            for n, v in sorted(((block or {}).get(kind) or {}).items()):
                if kind == "devDependencies" and not (own and is_types(n)):
                    continue
                out.append((n, v.get("version") if isinstance(v, dict) else v, optional))
        return out

    def above(imp):
        return [i for i in sorted(importers) if i == "." or imp == i or imp.startswith(i + "/")]

    queue, seen = [], set()
    for g in scopes:
        hits = [i for i in sorted(importers) if fnmatch.fnmatchcase(i, g)]
        if not hits:
            raise Refused(f"--scope {shown(g)}: no importer of {path}")
        queue += [("importer", i, 0) for i in hits]
    while queue:
        kind, key, depth = queue.pop(0)
        if (kind, key) in seen:
            continue
        seen.add((kind, key))
        if kind == "importer":
            c.workspaces.append(key)
            follow = deps_of(importers[key], True)
            for i in above(key):
                follow += [(n, v, o) for n, v, o in deps_of(importers[i], True) if is_types(n)]
            frm = key
        else:
            follow = deps_of(snapshots.get(key), False)
            frm = None
        for name, version, optional in follow:
            tkind, t = target_of(version, frm)
            if tkind == "importer":
                queue.append(("importer", t, depth + 1))
                continue
            snap = f"{name}@{t}"
            pkgkey = f"{name}@{PEERS.sub('', t)}"
            entry = packages.get(pkgkey)
            if entry is None or snap not in snapshots:
                if optional:
                    continue
                raise Refused(f"{shown(name)}@{shown(t)}: missing from {path}")
            res = entry.get("resolution") if isinstance(entry, dict) else None
            if not isinstance(res, dict) or not set(res) <= {"integrity", "tarball"}:
                raise Refused(f"{shown(pkgkey)}: not a registry resolution (git, directory or another type)")
            ver = PEERS.sub("", t)
            if "cpu" in entry:
                # a native build for one platform (express-map slice 5): a binary, no typings,
                # and pnpm installs it only on that cpu; dropped, its dependencies not followed
                c.platform.add((name, ver))
                continue
            if c.package(name, ver, depth + 1, res.get("integrity"), res.get("tarball")):
                queue.append(("registry", snap, depth + 1))
    return c


# ---- npm-resolve (C50) -----------------------------------------------------------
_PART = r"(?:0|[1-9][0-9]*|[xX*])"
_ID = r"[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*"
_PARTIAL = rf"v?{_PART}(?:\.{_PART}(?:\.{_PART}(?:-{_ID})?(?:\+{_ID})?)?)?"
COMPARATOR = re.compile(rf"(?:\^|~>?|[<>]=?|=)?\s*{_PARTIAL}")
HYPHEN = re.compile(rf"{_PARTIAL}\s+-\s+{_PARTIAL}")
BEFORE = "2026-08-24"                     # pm2 v7.0.4's release date (C22)
NPM_FLAGS = ["--package-lock-only", "--ignore-scripts", f"--before={BEFORE}", "--no-audit", "--no-fund",
             "--no-update-notifier", "--registry=https://registry.npmjs.org/",
             # the top-level ranges are checked above; below them, npm follows no git, URL,
             # file or directory dependency either (security review)
             "--allow-git=none", "--allow-remote=none", "--allow-file=none", "--allow-directory=none"]


def is_range(spec):
    """True for a semver range (node-semver's grammar: `||` alternatives of hyphen
    ranges or space-separated comparators, `*` and `` included); False for a tag, an
    alias, a URL, a path or a GitHub shorthand"""
    if not isinstance(spec, str):
        return False
    for alt in spec.split("||"):
        alt = alt.strip()
        if not alt or HYPHEN.fullmatch(alt):
            continue
        if not all(COMPARATOR.fullmatch(c) for c in re.sub(r"([<>]=?|=|\^|~>?)\s+", r"\1", alt).split()):
            return False
    return True


def makefile_value(name):
    m = re.search(rf"^{name} := (\S+)\s*$", (ROOT / "Makefile").read_text(), re.M)
    if not m:
        raise Refused(f"no {name} in the Makefile")
    return m.group(1)


def npm_resolve(package_json, outdir, node_bin):
    """write the reduced package.json into OUTDIR and run the pinned npm there (C50)"""
    with open(package_json, "rb") as f:
        doc = json.loads(f.read(1 << 20))
    if not isinstance(doc, dict):
        raise Refused(f"{package_json}: not a JSON object")
    reduced = {k: doc[k] for k in ("name", "version", "dependencies", "optionalDependencies") if k in doc}
    if not (isinstance(reduced.get("name"), str) and jsdeps.NAME.fullmatch(reduced["name"])
            and isinstance(reduced.get("version"), str) and jsdeps.SEMVER.fullmatch(reduced["version"])):
        raise Refused(f"{package_json}: no valid name and version")
    for kind in ("dependencies", "optionalDependencies"):
        deps = reduced.get(kind, {})
        if not isinstance(deps, dict):
            raise Refused(f"{package_json}: {kind} is not an object")
        for name, spec in deps.items():
            if not jsdeps.NAME.fullmatch(name) or not is_range(spec):
                raise Refused(f"{package_json}: {kind} {shown(name)}: not a semver range ({shown(spec)})")
    out = os.path.abspath(outdir)
    corpus = os.path.realpath(ROOT / "corpus")
    real = os.path.realpath(out)
    if real == corpus or real.startswith(corpus + os.sep):
        raise Refused(f"{outdir}: under corpus/ (C22)")
    if os.path.lexists(out) and (not os.path.isdir(out) or os.path.islink(out) or os.listdir(out)):
        raise Refused(f"{outdir}: not an empty directory")
    node, npm = os.path.join(node_bin, "node"), os.path.join(node_bin, "npm")
    with tempfile.TemporaryDirectory() as scratch:
        home, user, glob = (os.path.join(scratch, x) for x in ("home", "user", "global"))
        os.mkdir(home)
        for cfg in (user, glob):
            open(cfg, "w").close()
        env = {"PATH": f"{node_bin}:/usr/bin:/bin", "HOME": home, "LANG": "C.UTF-8"}
        run = lambda argv, **kw: subprocess.run(argv, env=env, cwd=scratch, **kw)
        v = run([node, "--version"], capture_output=True, text=True).stdout.strip()
        if v != "v26.7.0":
            raise Refused(f"{node} is {shown(v)}, not v26.7.0")
        v = run([node, npm, "--version"], capture_output=True, text=True).stdout.strip()
        if v != makefile_value("NPM_VERSION"):
            raise Refused(f"{npm} is {shown(v)}, not the Makefile's NPM_VERSION")
        os.makedirs(out, exist_ok=True)
        with open(os.path.join(out, "package.json"), "w") as f:
            json.dump(reduced, f, indent=2)
            f.write("\n")
        sys.stdout.flush()
        r = subprocess.run([node, npm, "install", *NPM_FLAGS, "--userconfig", user, "--globalconfig", glob],
                           env=env, cwd=out)
    if r.returncode or not os.path.isfile(os.path.join(out, "package-lock.json")):
        print(f"error: npm exited {r.returncode} or wrote no package-lock.json", file=sys.stderr)
        return 1
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for cmd in ("npm", "pnpm"):
        s = sub.add_parser(cmd)
        s.add_argument("lock")
        s.add_argument("--scope", nargs="+", required=True)
    r = sub.add_parser("npm-resolve")
    r.add_argument("package_json")
    r.add_argument("outdir")
    r.add_argument("--node-bin", help="the pinned node directory (default: the Makefile's NODE_BIN)")
    a = ap.parse_args(argv)
    if a.cmd == "npm-resolve":
        try:
            return npm_resolve(a.package_json, a.outdir, a.node_bin or makefile_value("NODE_BIN"))
        except (Refused, ValueError, OSError) as e:
            print(f"error: {shown(e)}", file=sys.stderr)
            return 2
    try:
        c = (npm_closure if a.cmd == "npm" else pnpm_closure)(a.lock, a.scope)
        text, notes = c.lines()
    except (Refused, ValueError, OSError) as e:
        print(f"error: {shown(e)}", file=sys.stderr)
        return 2
    for n in notes:
        print(n, file=sys.stderr)
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
