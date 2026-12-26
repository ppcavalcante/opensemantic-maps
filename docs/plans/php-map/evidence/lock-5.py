#!/usr/bin/env python3
"""
php-map slice 5: the review of Cacti's dependency lock (C35, C60; 03 `tools/phpdeps.py`).

    .venv/bin/python -I docs/plans/php-map/evidence/lock-5.py COMPOSER_LOCK OUTDIR > LOCK 2> REVIEW

Reads COMPOSER_LOCK (the corpus's composer.lock, data only: json.load under a size cap) and
takes its `packages` only, never `packages-dev`. Each package must be a `library` (no
`composer-plugin`), with a `zip` dist at exactly
`https://api.github.com/repos/<owner>/<repo>/zipball/<ref>`, `<ref>` 40 hex equal to the
dist's and the source's `reference`, and a git source `https://github.com/<owner>/<repo>.git`
naming the same repository. It then fetches each zipball once through tools/phpdeps.py's own
`_get` (api.github.com, one 302 to codeload.github.com, `User-Agent: phpdeps`, no credentials),
keeps it under OUTDIR, checks that it extracts under phpdeps's refusals, and prints:
- on stdout, the lock: one `<name>\\t<version>\\t<url>\\t<sha256>` line per package, in the
  composer.lock's order; phpdeps.parse_lock reads it back before anything is printed;
- on stderr, one review line per package: name, version, source, ref, sha256, zip bytes,
  extracted files and bytes, and the highest inflate ratio of an entry over 64 KiB.
Exit 1 on the first package that fails any check, with nothing on stdout.
"""
import json, os, pathlib, re, ssl, sys, tempfile, zipfile

ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools"))
import phpdeps  # noqa: E402

MAX_LOCK = 8 << 20


def main(src, outdir):
    if os.path.getsize(src) > MAX_LOCK:
        sys.exit("error: composer.lock over the size cap")
    with open(src, "rb") as f:
        doc = json.load(f)
    pkgs = doc.get("packages")
    if not isinstance(pkgs, list) or not pkgs:
        sys.exit("error: no packages")
    out, review = [], []
    ctx = ssl.create_default_context()
    os.makedirs(outdir, exist_ok=True)
    for p in pkgs:
        name, version = p.get("name"), p.get("version")
        dist, source = p.get("dist") or {}, p.get("source") or {}
        where = f"{name}@{version}"
        if p.get("type") != "library":
            sys.exit(f"error: {where}: type {p.get('type')!r}, not library")
        if dist.get("type") != "zip" or source.get("type") != "git":
            sys.exit(f"error: {where}: dist {dist.get('type')!r}, source {source.get('type')!r}")
        m = phpdeps.url_re().fullmatch(dist.get("url") or "")
        if not m:
            sys.exit(f"error: {where}: dist url is not an api.github.com zipball URL")
        owner, repo, ref = m.groups()
        if not (ref == dist.get("reference") == source.get("reference")):
            sys.exit(f"error: {where}: the url's ref, dist.reference and source.reference differ")
        s = re.fullmatch(r"https://github\.com/([^/]+)/([^/]+?)\.git", source.get("url") or "")
        if not s or (s.group(1).lower(), s.group(2).lower()) != (owner.lower(), repo.lower()):
            sys.exit(f"error: {where}: the source repository differs from the dist's")
        if phpdeps.REFUSED.fullmatch(name):
            sys.exit(f"error: {where}: a C34 name")
        zpath = os.path.join(outdir, f"{name.replace('/', '__')}-{ref}.zip")
        with open(zpath + ".tmp", "wb") as z:
            sha = phpdeps._get(dist["url"], ctx, phpdeps.MAX_BODY, z)
        os.replace(zpath + ".tmp", zpath)
        with tempfile.TemporaryDirectory(dir=outdir) as t:
            phpdeps._extract(zpath, os.path.join(t, "pkg"), ref)
        with zipfile.ZipFile(zpath) as z:
            files = [i for i in z.infolist() if not i.filename.endswith("/")]
            ratio = max([i.file_size / max(i.compress_size, 1) for i in files if i.file_size > 65536] or [0])
            size = sum(i.file_size for i in files)
        out.append("\t".join((name, version, dist["url"], sha)) + "\n")
        review.append(f"{name}\t{version}\thttps://github.com/{owner}/{repo}\t{ref}\t{sha}\t"
                      f"{os.path.getsize(zpath)}\t{len(files)}\t{size}\t{ratio:.1f}")
        print(review[-1], file=sys.stderr, flush=True)
    lock = os.path.join(outdir, "lock.tmp")
    with open(lock, "w", encoding="ascii") as f:
        f.writelines(out)
    if len(phpdeps.parse_lock(lock)) != len(pkgs):
        sys.exit("error: the lock does not read back")
    sys.stdout.writelines(out)


if __name__ == "__main__":
    main(*sys.argv[1:3])
