#!/usr/bin/env python3
"""
The regression corpora pinned in corpus.yaml: fetch, verify, and list scope.

    corpus.py fetch [NAME...]              clone + checkout the pin, then verify
    corpus.py verify NAME                  exit 0 only at the pin with a clean tree
    corpus.py files NAME --refused TSV     in-scope source files at the verified pin:
                                           .py, .java, the eight JS/TS extensions
                                           (never a .d.ts, .d.mts or .d.cts), .php
                                           and .phtml, or .cs, .cshtml and .razor
                                           (matched case-sensitively), by the
                                           corpus's one python, java, javascript, php
                                           or csharp lang (java-map C52, js-map C45,
                                           php-map C28, csharp-map C33)
    corpus.py express NAME                 the corpus's committed Express major (the
                                           `express:` field, 4 or 5): exit 0 printing
                                           it; exit 1 when it has none (the Node-only
                                           path); exit 3 when the `express` line of its
                                           reviewed lock (--locks DIR/NAME.lock) has
                                           another major (express-map C15, C54, C67)

The only reader of corpus.yaml. Paths and revisions reach git as argv after
`--`, never through a shell.
"""
import argparse, collections, fnmatch, os, pathlib, re, subprocess, sys
import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
LOCKS = ROOT / "tools/oracle/javascript/deps"      # the reviewed JS dependency locks

Corpus = collections.namedtuple("Corpus", "name repo commit langs paths exclude")

NAME = re.compile(r"[a-z0-9][a-z0-9-]*")
SHA = re.compile(r"[0-9a-f]{40}")
LANGS = ("go", "python", "java", "javascript", "php", "csharp")
EXPRESS_MAJORS = (4, 5)                            # express-map C15: `express4`, `express5`
# the languages `files` lists, each with its source extensions (js-map C45)
EXT = {"python": (".py",), "java": (".java",),
       "javascript": (".js", ".mjs", ".cjs", ".jsx", ".ts", ".mts", ".cts", ".tsx"),
       "php": (".php", ".phtml"),
       "csharp": (".cs", ".cshtml", ".razor")}    # views reach the oracle through its shadows (csharp-map C29, C33)
DECLARATION = (".d.ts", ".d.mts", ".d.cts")         # TypeScript declaration files: never a source


class ConfigError(Exception):
    pass


def load(config=ROOT / "corpus.yaml"):
    """corpus.yaml -> [Corpus]; an invalid field raises ConfigError naming it."""
    doc = yaml.safe_load(pathlib.Path(config).read_text())
    raw = doc.get("corpora") if isinstance(doc, dict) else None
    if not isinstance(raw, list) or not raw:
        raise ConfigError(f"{config}: no corpora")
    out = []
    for i, e in enumerate(raw):
        who = f"corpus #{i + 1}"

        def bad(field, why):
            return ConfigError(f"{config}: {who}: field {field}: {why}")
        if not isinstance(e, dict):
            raise bad("-", "not a mapping")
        name = e.get("name")
        if not isinstance(name, str) or not NAME.fullmatch(name):
            raise bad("name", f"{name!r} must match ^[a-z0-9][a-z0-9-]*$")
        who = f"corpus {name}"
        if not isinstance(e.get("repo"), str) or not e["repo"].startswith("https://"):
            raise bad("repo", f"{e.get('repo')!r} must start with https://")
        if not isinstance(e.get("commit"), str) or not SHA.fullmatch(e["commit"]):
            raise bad("commit", f"{e.get('commit')!r} must be 40 lowercase hex characters")
        langs = e.get("langs")
        if not isinstance(langs, list) or not langs or not all(l in LANGS for l in langs):
            raise bad("langs", f"{langs!r} must be a non-empty list drawn from {', '.join(LANGS)}")
        globs = {}
        for field in ("paths", "exclude"):
            v = e.get(field, [])
            if not isinstance(v, list) or not all(isinstance(g, str) and g for g in v):
                raise bad(field, "must be a list of non-empty globs")
            if any(g.startswith("/") or ".." in g.split("/") for g in v):
                raise bad(field, "globs are relative to the corpus root")
            globs[field] = v
        if "express" in e and not (type(e["express"]) is int and e["express"] in EXPRESS_MAJORS):
            raise bad("express", f"{e['express']!r} must be one of {', '.join(map(str, EXPRESS_MAJORS))}")
        if any(c.name == name for c in out):
            raise bad("name", "duplicate")
        out.append(Corpus(name, e["repo"], e["commit"], langs, globs["paths"], globs["exclude"]))
    return out


def express_major(name, config=ROOT / "corpus.yaml"):
    """the committed Express major of corpus `name` (corpus.yaml's `express:` field,
    checked by load), or None when it has none (express-map C68: Corpus is unchanged)"""
    load(config)
    doc = yaml.safe_load(pathlib.Path(config).read_text())
    for e in doc["corpora"]:
        if e["name"] == name:
            return e.get("express")
    raise ConfigError(f"{config}: corpus {name}: not in it")


def lock_major(name, locks=LOCKS):
    """the major of the `express` line of corpus `name`'s reviewed lock, or None (C54):
    a reviewed artifact, never a corpus file"""
    if str(ROOT / "tools") not in sys.path:
        sys.path.insert(0, str(ROOT / "tools"))
    import jsdeps
    for entry in jsdeps.parse_lock(str(pathlib.Path(locks) / f"{name}.lock")):
        if entry.name == "express":
            return int(entry.version.split(".")[0])
    return None


# The corpus is untrusted: no inherited GIT_* (GIT_DIR would point every call
# at another repo), and no repo-local fsmonitor command or hook. Repo-local
# filter drivers can still run inside `git status`; what guards the listed
# content is files() comparing each file's raw bytes with its index blob.
GIT = ["git", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null"]
GIT_ENV = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
GIT_ENV["GIT_LFS_SKIP_SMUDGE"] = "1"


def git(tree, *args, **kw):
    return subprocess.run([*GIT, "-C", str(tree), *args], env=GIT_ENV, **kw)


def verify(c, tree):
    """None when tree is a checkout of exactly c.commit with no local changes, else why not"""
    if tree.is_symlink():
        return f"corpus {c.name}: is a symlink"
    if not tree.is_dir():
        return f"corpus {c.name}: not fetched ({tree})"
    top = git(tree, "rev-parse", "--show-toplevel", capture_output=True)
    if top.returncode or pathlib.Path(os.fsdecode(top.stdout.strip())).resolve() != tree.resolve():
        return f"corpus {c.name}: not a git checkout ({tree})"
    head = git(tree, "rev-parse", "--verify", "HEAD", capture_output=True).stdout.decode().strip()
    if head != c.commit:
        return f"corpus {c.name}: HEAD {head or '?'} != pin {c.commit}"
    st = git(tree, "status", "--porcelain", "--untracked-files=all", capture_output=True)
    # status hides changes under skip-worktree (sparse checkout too) and
    # assume-unchanged; ls-files -v tags every such entry with other than "H"
    tags = git(tree, "ls-files", "-v", "-z", capture_output=True)
    if (st.returncode or st.stdout or tags.returncode
            or any(e[:2] != b"H " for e in tags.stdout.split(b"\0") if e)):
        return f"corpus {c.name}: has local changes"
    return None


def in_scope(rel, c):
    def hit(g):
        return rel.startswith(g) if g.endswith("/") else fnmatch.fnmatchcase(rel, g)
    return (not c.paths or any(map(hit, c.paths))) and not any(map(hit, c.exclude))


def refused_name(raw):
    """a name that could forge or break a line downstream: not strict UTF-8,
    not printable (tab, newline, ESC, U+2028, ...), or read as a # line"""
    try:
        rel = raw.decode("utf-8")
    except UnicodeDecodeError:
        return True
    return rel.startswith("#") or not rel.isprintable()


def neon_unsafe():
    """the PHP launcher's NEON_UNSAFE (php-map C57): the one character set both refuse,
    read from tools/oracle/php/launch.py, which imports the standard library only"""
    import importlib.util
    spec = importlib.util.spec_from_file_location("php_launch", ROOT / "tools/oracle/php/launch.py")
    mod = importlib.util.module_from_spec(spec)
    keep, sys.dont_write_bytecode = sys.dont_write_bytecode, True     # no __pycache__ beside the launcher
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = keep
    return frozenset(mod.NEON_UNSAFE)


def neon_refused(rel, unsafe):
    """php-map C57: a name the PHP oracle's NEON emitter would refuse, which a `php` corpus
    refuses and counts: a character of `unsafe` (`%`, `@`, a quote, a backslash), or a path
    component starting with `-`"""
    return any(ch in unsafe for ch in rel) or any(part.startswith("-") for part in rel.split("/"))


def extension(c):
    """the source extensions `files` lists for c (a tuple): its one python, java,
    javascript, php or csharp lang"""
    exts = [EXT[l] for l in c.langs if l in EXT]
    if len(exts) != 1:
        raise ConfigError(f"corpus {c.name}: files needs exactly one of python, java, javascript, php or csharp in langs")
    return exts[0]


def shown(exts):
    """an extension tuple for a message: `.py`, `.js/.mjs/…`"""
    return "/".join(exts)


def is_source(rel, exts):
    return rel.endswith(exts) and not rel.endswith(DECLARATION)


def files(c, tree):
    """(sorted in-scope source paths, refused count) from git ls-files at the pin"""
    ext = extension(c)
    ls = git(tree, "ls-files", "-s", "-z", capture_output=True)
    if ls.returncode:
        raise SystemExit(f"error: corpus {c.name}: git ls-files failed")
    root = os.path.realpath(tree)
    unsafe = neon_unsafe() if ext == EXT["php"] else None
    keep, refused = {}, 0
    for entry in ls.stdout.split(b"\0"):
        if not entry:
            continue
        meta, raw = entry.split(b"\t", 1)          # "<mode> <oid> <stage>\t<path>"
        rel = raw.decode("utf-8", "surrogateescape")
        if not (is_source(rel, ext) and in_scope(rel, c)):
            continue
        mode, oid = meta.split()[:2]
        p = os.path.join(os.fsencode(tree), raw)
        if (mode not in (b"100644", b"100755")    # index: symlink 120000, gitlink 160000
                or refused_name(raw) or (unsafe is not None and neon_refused(rel, unsafe))
                or os.path.islink(p) or not os.path.isfile(p)
                or os.path.commonpath([os.fsencode(root), os.path.realpath(p)]) != os.fsencode(root)):
            refused += 1
        else:
            keep[raw] = oid
    if keep:
        # raw bytes vs index blob, no filters: a clean filter cannot launder an edit.
        # Newline-separated names are safe (non-printable names were refused above);
        # the "./" prefix stops --stdin-paths C-unquoting a name that starts with '"'.
        names = list(keep)
        h = git(tree, "hash-object", "--no-filters", "--stdin-paths",
                input=b"".join(b"./" + n + b"\n" for n in names), capture_output=True)
        oids = h.stdout.split()
        if h.returncode or len(oids) != len(names):
            raise SystemExit(f"error: corpus {c.name}: git hash-object failed")
        for n, oid in zip(names, oids):
            if oid != keep[n]:
                del keep[n]
                refused += 1
    return sorted(keep), refused


def fetch(corpora, cdir):
    """clone + checkout each missing corpus; verify every one, present or new"""
    cdir.mkdir(parents=True, exist_ok=True)
    failed = 0
    for c in corpora:
        tree = cdir / c.name
        if not (tree.is_symlink() or tree.exists()):
            print(f"  {c.name}: cloning {c.repo}", file=sys.stderr)
            if not subprocess.run([*GIT, "clone", "--no-recurse-submodules", "--quiet", "--",
                                   c.repo, str(tree)], env=GIT_ENV).returncode:
                git(tree, "checkout", "--quiet", c.commit, "--")
        why = verify(c, tree)
        if why:
            print(why, file=sys.stderr)
            failed += 1
        else:
            print(f"  {c.name}: verified at {c.commit}", file=sys.stderr)
    return 1 if failed else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("--config", default=str(ROOT / "corpus.yaml"))
    ap.add_argument("--corpus-dir", default=str(ROOT / "corpus"))
    ap.add_argument("--locks", default=str(LOCKS))
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("fetch").add_argument("names", nargs="*")
    sub.add_parser("verify").add_argument("name")
    f = sub.add_parser("files")
    f.add_argument("name")
    f.add_argument("--refused", required=True)
    sub.add_parser("express").add_argument("name")
    a = ap.parse_args(argv)
    try:
        corpora = load(a.config)
    except ConfigError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    by_name = {c.name: c for c in corpora}
    cdir = pathlib.Path(a.corpus_dir)
    names = a.names if a.cmd == "fetch" else [a.name]
    for n in names:
        if n not in by_name:
            print(f"error: corpus {n}: not in {a.config}", file=sys.stderr)
            return 2
    if a.cmd == "express":
        major = express_major(a.name, a.config)
        if major is None:
            return 1
        import jsdeps
        try:
            locked = lock_major(a.name, a.locks)
        except (OSError, jsdeps.LockError) as e:
            locked = f"no express major ({e})"
        if locked != major:
            print(f"error: corpus {a.name}: express {major} in {a.config}, but its lock "
                  f"{pathlib.Path(a.locks) / (a.name + '.lock')} gives {locked}", file=sys.stderr)
            return 3
        print(major)
        return 0
    if a.cmd == "verify":
        why = verify(by_name[a.name], cdir / a.name)
        if why:
            print(why, file=sys.stderr)
            return 1
        return 0
    if a.cmd == "files":
        c = by_name[a.name]
        try:
            ext = extension(c)
        except ConfigError as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
        why = verify(c, cdir / a.name)
        if why:
            print(why, file=sys.stderr)
            return 1
        keep, refused = files(c, cdir / a.name)
        with open(a.refused, "w") as out:
            for n in range(1, refused + 1):
                out.write(f"#count\trefused-path\t-\t{n}\n")
        if not keep:
            print(f"error: corpus {c.name}: no in-scope {shown(ext)} files", file=sys.stderr)
            return 1
        sys.stdout.buffer.write(b"".join(k + b"\n" for k in keep))
        return 0
    return fetch([by_name[n] for n in names] or corpora, cdir)


if __name__ == "__main__":
    sys.exit(main())
