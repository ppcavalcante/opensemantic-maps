#!/usr/bin/env python3
"""
The PHP feasibility lines (php-map slice 7; C98, C115): what the seed map's regress and slice 6's
synthetic scan say about the bars, before any classification.

    .venv/bin/python docs/plans/php-map/evidence/feasibility.py --stamp   # right before make regress-php
    make regress-php
    .venv/bin/python docs/plans/php-map/evidence/feasibility.py           # the lines

Printed, per corpus (freshrss, then cacti), then once:

    feasibility <corpus> map F/T (P%)                  recall.py's `TOTAL` line, map alone
    feasibility <corpus> +overlay F/T (P%)             recall.py's `TOTAL` line, with the overlay
    feasibility <corpus> claimed-shape share F/T (P%)  slice-6.md's `- synthetic recall:` line (C115)
    feasibility <corpus> partial-parse N
    feasibility forms V                                build/lang/php.py's FORMS, as the witness spells it

The inputs:
- map, +overlay: `scan-results/php-map/regress/<corpus>/php.recall-map.txt` and
  `php.recall-overlay.txt`, which `make regress-php` writes and whose `TOTAL` lines it echoes after
  `    map      ` and `    +overlay ` (C108). F is `found`, T is `oracle sites`, P recall's own
  percentage.
- claimed-shape share (C115): the oracle sites slice 6's synthetic map (every surface row mapped)
  finds map alone, over all oracle sites: the `- synthetic recall: <corpus> map F/T P%` line of
  `evidence/slice-6.md`, taken only if the `- synthetic: <corpus> …, forms V` line beside it names
  the committed FORMS value. Slice 6's witness log (`scan-results/php-map/w6b/php-synth.txt`, or
  `--synth-log`) must print the same recall lines, and its `oracle sha256` must equal the sha256
  of the regress's own `oracle.tsv`: the share was scored against the oracle this regress made.
  Its `synthetic detail:` line must say `scan exit 0` and end `rule parse errors 0` (a scan that
  loaded every rule, C139), and each digest of `build/` and the surface in the synthetic rules'
  manifest (`scan-results/php-map/synthetic/rules.manifest`, or `--manifest`) must equal the
  file now: the rules came from today's generator. The recall file the scan of those rules wrote
  (`synthetic/<corpus>/recall-map.txt`, newer than the manifest) must hold the same TOTAL F/T.
  slice-6.md's earlier runs (the pre-C139 run with the same FORMS and oracle, 7108/7872, and the
  runs with rule parse errors) fail these checks.
- partial-parse (the definition): the number of distinct `path` values among the error records
  of the regress's `scan.json` whose `type` is `PartialParsing` (the engine's `["PartialParsing",
  spans]` form or the bare string), each a file the engine parsed only in part. The engine writes
  one such record per file, so this equals feed.py's `partial_parse` count today; the distinct
  count does not rely on that.
- forms: `php.FORMS` read from build/lang/php.py as `<function>/<method>/guards-<on|off>`.

Stale outputs are refused (CLAUDE.md: "Regenerate every input before comparing"). The regress
records no digest of the rules it ran, so `--stamp` writes one, right before `make regress-php`:
`<regress dir>/feasibility-inputs.sha256`, the sha256 of the tracked inputs (INPUTS, as
`git ls-files` lists them: the generated `rules/php/`, the map, the surface, the Makefile, the
engine and corpus pins, `build/` and the recall, feed, scan and PHP oracle code). Untracked
inputs are not hashed or checked: the engine binary in `../opengrep`, `PHP_BIN`,
`.php-tool/phpstan.phar`, `.php-deps/` and the `corpus/` checkouts. The regress itself verifies
the deps and the corpora (`phpdeps verify`, `corpus.py verify`); the stamp holds `engine.yaml`
and `phar.lock`, not the binaries they name. Without `--stamp`
the script refuses unless all of these hold:
  1. `rules/php/` and `maps/php.yaml` are the committed ones (`git status --porcelain` empty);
  2. the stamp exists, and the inputs' paths and digests now equal the stamp's;
  3. no input was modified after the stamp (mtime), so none changed and changed back in between;
  4. every output read here was written after the stamp (mtime): the regress ran on those inputs.
Each output is rewritten by every regress run (it removes the corpus directory first), so 2–4
mean the numbers come from the tracked inputs as they are now. What this cannot see is an mtime
set back by hand (`touch -t`, `cp -p` of an old tree), or a change to the untracked inputs above.

Exit 1, with nothing on stdout, on any missing, empty, stale or malformed input: every check
runs before the first line is printed.
"""
import argparse, hashlib, json, os, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[4]
CORPORA = ("freshrss", "cacti")
MAP = "php"                                   # the map's basename: php.recall-map.txt
STAMP = "feasibility-inputs.sha256"
SURFACE = "coverage/php-api-surface.txt"
COMMITTED = ("rules/php", "maps/php.yaml")    # check 1
INPUTS = ("rules/php", "maps/php.yaml", "coverage/php-api-surface.txt", "Makefile", "engine.yaml",
          "corpus.yaml", "build", "tools/recall.py", "tools/feed.py", "tools/compose.py",
          "tools/scan.sh", "tools/corpus.py", "tools/limit.py", "tools/phpdeps.py", "tools/oracle/php")
OUTPUTS = ("files", "scan.json", "feed.json", "oracle.tsv", f"{MAP}.recall-map.txt", f"{MAP}.recall-overlay.txt")
TOTAL = re.compile(r"^TOTAL oracle sites ([0-9]+), found ([0-9]+) -> recall ([0-9.]+)%;", re.M)


def die(msg):
    sys.exit(f"feasibility: error: {msg}")


def git(*args):
    r = subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)
    if r.returncode != 0:
        die(f"git {' '.join(args)} failed: {r.stderr.strip()}")
    return r.stdout


def inputs():
    """{path: sha256} of every tracked input file; refuses an empty list or a missing file."""
    paths = sorted(set(git("ls-files", "-z", "--", *INPUTS).split("\0")) - {""})
    if not paths:
        die("no input files tracked under " + " ".join(INPUTS))
    out = {}
    for p in paths:
        f = ROOT / p
        if not f.is_file():
            die(f"{p}: tracked input missing from the working tree")
        out[p] = hashlib.sha256(f.read_bytes()).hexdigest()
    return out


def committed():
    s = git("status", "--porcelain", "--untracked-files=all", "--", *COMMITTED)
    if s.strip():
        die("rules/php or maps/php.yaml differ from the commit (regenerate and commit first):\n" + s)


def forms():
    sys.path.insert(0, str(ROOT / "build"))
    from lang import php
    f = php.FORMS
    if f.get("function") not in ("regex", "literal") or f.get("method") not in ("regex", "literal") \
            or not isinstance(f.get("guards"), bool):
        die(f"build/lang/php.py: FORMS malformed: {f!r}")
    return "%s/%s/guards-%s" % (f["function"], f["method"], "on" if f["guards"] else "off")


def stamp(regress):
    committed()
    digests = inputs()
    regress.mkdir(parents=True, exist_ok=True)
    tmp = regress / (STAMP + ".tmp")
    tmp.write_text("".join(f"{d}  {p}\n" for p, d in sorted(digests.items())), encoding="utf-8")
    os.replace(tmp, regress / STAMP)
    print(f"feasibility stamp: {len(digests)} inputs -> {regress / STAMP}", file=sys.stderr)


def fresh(regress):
    """Checks 1-4; returns the stamp's mtime (ns)."""
    committed()
    st = regress / STAMP
    if not st.is_file():
        die(f"{st}: no stamp (run --stamp right before make regress-php)")
    rec = {}
    for n, line in enumerate(st.read_text(encoding="utf-8").splitlines(), 1):
        m = re.fullmatch(r"([0-9a-f]{64})  (\S.*)", line)
        if not m:
            die(f"{st}:{n}: malformed stamp line")
        rec[m.group(2)] = m.group(1)
    if not rec:
        die(f"{st}: empty stamp")
    now = inputs()
    if now != rec:
        changed = sorted(p for p in set(now) | set(rec) if now.get(p) != rec.get(p))
        die(f"inputs changed since the stamp ({len(changed)}: {', '.join(changed[:5])}); re-run the regress")
    t0 = st.stat().st_mtime_ns
    late = [p for p in now if (ROOT / p).stat().st_mtime_ns > t0]
    if late:
        die(f"inputs modified after the stamp ({', '.join(late[:5])}); re-run the regress")
    return t0


def total(path):
    if not path.is_file() or path.stat().st_size == 0:
        die(f"{path}: missing or empty")
    m = TOTAL.findall(path.read_text(encoding="utf-8"))
    if len(m) != 1:
        die(f"{path}: {len(m)} TOTAL lines, want 1")
    t, f, p = m[0]
    if int(t) == 0:
        die(f"{path}: 0 oracle sites (nothing to measure)")
    if int(f) > int(t):
        die(f"{path}: found {f} over {t} sites")
    return f"{f}/{t} ({p}%)"


def partial(path, files):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        die(f"{path}: unreadable JSON ({e})")
    if not isinstance(data, dict) or not isinstance(data.get("errors"), list) \
            or not isinstance(data.get("results"), list):
        die(f"{path}: no errors and results lists")
    scanned = (data.get("paths") or {}).get("scanned") or []
    if not scanned:
        die(f"{path}: no scanned paths (an empty scan)")
    if len(scanned) != len(files):
        die(f"{path}: {len(scanned)} scanned paths against {len(files)} in the regress's files list")
    paths = set()
    for e in data["errors"]:
        if not isinstance(e, dict):
            die(f"{path}: an error record is not an object")
        t = e.get("type")
        if t == "PartialParsing" or isinstance(t, list) and t[:1] == ["PartialParsing"]:
            if not isinstance(e.get("path"), str):
                die(f"{path}: a PartialParsing record has no path")
            paths.add(e["path"])
    return paths


def generator(man):
    """The synthetic rules came from today's generator and surface: rules.manifest's digests of
    `build/` and the surface equal the files now."""
    if not man.is_file():
        die(f"{man}: missing")
    rec = {}
    for n, line in enumerate(man.read_text(encoding="utf-8").splitlines(), 1):
        m = re.fullmatch(r"([0-9a-f]{64})  (\S.*)", line)
        if not m:
            die(f"{man}:{n}: malformed manifest line")
        rec[m.group(2)] = m.group(1)
    mine = {p: d for p, d in rec.items() if p.startswith("build/") or p == SURFACE}
    if SURFACE not in mine or not any(p.startswith("build/") for p in mine):
        die(f"{man}: no digest of {SURFACE} or of build/")
    for p, d in sorted(mine.items()):
        f = ROOT / p
        if not f.is_file() or hashlib.sha256(f.read_bytes()).hexdigest() != d:
            die(f"{man}: {p} differs from the file the synthetic rules were generated with")


def share(slice6, synth_log, oracle_sha, v, man):
    """The C115 line per corpus from slice-6.md, checked against slice 6's log, this oracle and the
    synthetic recall written after the manifest's generation."""
    text = slice6.read_text(encoding="utf-8")
    log = synth_log.read_text(encoding="utf-8") if synth_log.is_file() else die(f"{synth_log}: missing")
    out = {}
    for c in CORPORA:
        hd = re.findall(rf"^- synthetic: {c} [0-9.]+ s, [0-9]+ rules, forms (\S+)$", text, re.M)
        rc = re.findall(rf"^- synthetic recall: {c} map ([0-9]+)/([0-9]+) ([0-9.]+)%$", text, re.M)
        if len(hd) != 1 or len(rc) != 1:
            die(f"{slice6}: {len(hd)} `- synthetic: {c}` and {len(rc)} `- synthetic recall: {c}` lines, want 1 each")
        if hd[0] != v:
            die(f"{slice6}: {c}'s synthetic scan ran forms {hd[0]}, the committed FORMS is {v}")
        f, t, p = rc[0]
        if int(t) == 0 or int(f) > int(t):
            die(f"{slice6}: {c}: synthetic recall {f}/{t} is not a measurement")
        if f"synthetic recall: {c} map {f}/{t} {p}%" not in log.splitlines():
            die(f"{synth_log}: no `synthetic recall: {c} map {f}/{t} {p}%` line (not slice 6's witness log)")
        dl = re.findall(rf"^synthetic detail: {c} .*$", log, re.M)
        if len(dl) != 1:
            die(f"{synth_log}: {len(dl)} `synthetic detail: {c}` lines, want 1")
        sh = re.search(r", oracle sha256 ([0-9a-f]{64}),", dl[0])
        if not sh:
            die(f"{synth_log}: {c}'s detail line has no oracle sha256")
        if sh.group(1) != oracle_sha[c]:
            die(f"{c}: slice 6 scored against oracle {sh.group(1)[:12]}…, this regress's oracle.tsv is {oracle_sha[c][:12]}…")
        # a scan the engine finished and that loaded every rule (C139): an exit 2 with rule parse
        # errors was scored too (slice-6.md runs 3-4), with rules missing from the map
        if ", scan exit 0," not in dl[0] or not dl[0].endswith(", rule parse errors 0"):
            die(f"{synth_log}: {c}'s synthetic scan did not exit 0 with 0 rule parse errors: {dl[0]}")
        # the recall file the synthetic scan of these rules wrote: the same TOTAL, after the manifest
        rf = man.parent / c / "recall-map.txt"
        if not rf.is_file() or rf.stat().st_mtime_ns < man.stat().st_mtime_ns:
            die(f"{rf}: missing, or written before {man.name} (not a scan of these rules)")
        tot = TOTAL.findall(rf.read_text(encoding="utf-8"))
        if [(x, y) for x, y, _ in tot] != [(t, f)]:
            die(f"{rf}: TOTAL {tot} is not {f}/{t}")
        out[c] = f"{f}/{t} ({p}%)"
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--stamp", action="store_true", help="record the inputs' digests before make regress-php")
    ap.add_argument("--regress", default="scan-results/php-map/regress")
    ap.add_argument("--slice6", default="docs/plans/php-map/evidence/slice-6.md")
    ap.add_argument("--synth-log", default="scan-results/php-map/w6b/php-synth.txt")
    ap.add_argument("--manifest", default="scan-results/php-map/synthetic/rules.manifest")
    a = ap.parse_args()
    regress = ROOT / a.regress
    if a.stamp:
        return stamp(regress)
    t0 = fresh(regress)
    v = forms()
    rows, sha = {}, {}
    for c in CORPORA:
        d = regress / c
        for o in OUTPUTS:
            p = d / o
            if not p.is_file() or p.stat().st_size == 0:
                die(f"{p}: missing or empty")
            if p.stat().st_mtime_ns < t0:
                die(f"{p}: written before the stamp (a stale regress output)")
        files = [l for l in (d / "files").read_text(encoding="utf-8").splitlines() if l]
        sha[c] = hashlib.sha256((d / "oracle.tsv").read_bytes()).hexdigest()
        rows[c] = (total(d / f"{MAP}.recall-map.txt"), total(d / f"{MAP}.recall-overlay.txt"),
                   len(partial(d / "scan.json", files)))
    generator(ROOT / a.manifest)
    claimed = share(ROOT / a.slice6, ROOT / a.synth_log, sha, v, ROOT / a.manifest)
    for c in CORPORA:
        m, o, n = rows[c]
        print(f"feasibility {c} map {m}")
        print(f"feasibility {c} +overlay {o}")
        print(f"feasibility {c} claimed-shape share {claimed[c]}")
        print(f"feasibility {c} partial-parse {n}")
    print(f"feasibility forms {v}")


if __name__ == "__main__":
    main()
