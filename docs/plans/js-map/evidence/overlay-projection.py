#!/usr/bin/env python3
"""
js-map slice 11, C111 (8)(f) as amended by C118 (2): the diagnostic projection
of feasibility round 3.
Evidence only; nothing in `make` runs this, and nothing it prints is a verdict
(slice 8's diagnostic precedent). Slice 12's one run is the measurement.

    overlay-projection.py --corpora pm2 verdaccio [--with-built-ins] [--overlay-dir DIR]

Per corpus, its inputs (each checked to exist and be non-empty):
  scan-results/js-map/overlay/<c>.yaml   the overlay of slice 11 witness (3):
                                         every non-built-in surface id, from
  scan-results/js-map/<c>.oracle.tsv     the oracle output of witness (2b), after
                                         C117: the sites and `#framework` lines
                                         (C118 (2)); the overlay's header must
                                         record its sha256;
  scan-results/js-map/<c>.files          the files that oracle read;
  scan-results/js-map/round2/<c>.oracle.tsv  round 2's oracle output: the sites the
                                         rerun added are the ones not in it;
  scan-results/js-map/round2/<c>.sites.tsv  round 2's map-alone status per site
                                         (feasibility-2.md), the only thing read
                                         from it (a site it lacks: not admitted);
  coverage/javascript-api-surface.txt    for the added sites' ids;
  slice-9.md's `built-in-ids` block      the built-in ids (C102);
  feasibility-2.md's `<c> engine:` line  round 2's map scan seconds.

One scan of the overlay alone through tools/scan.sh (SCAN_FILES, the always-on
flags), under tools/limit.py with SCAN_SECONDS (1800). Then:
  - an overlay result in a file other than its rule's overlay_file is dropped
    and counted (`out-of-scope`, C111 (7)(c));
  - results of built-in ids are left out (C111 (8)(e)); two results of one id
    on one line are two results when their columns differ;
  - each remaining result is credited to at most one unused oracle site of the
    same id in the same file whose line the result spans, its start line first
    (C111 (7)(d), one-to-one);
  - an uncredited result is `other id` when a site of another id is on a line
    it spans, else `no site` (a surplus result on a line whose own-id sites are
    all taken is `no site`, and is also counted apart);
  - the deciding set: the oracle's sites neither on a `#framework` line nor of a
    built-in id (printed `<c> deciding sites: N`, C118 (2)); a deciding site is admitted with the overlay when round 2 admitted it or
    an overlay result is credited to it.
The projected round 3 scan time is round 2's map scan plus this overlay scan.
BLOCKED when a projection is under either C109 bar (90.0% ceiling, 95.0%
precision) or the projected scan exceeds SCAN_SECONDS.

js-map slice 14, C128 (4): `--overlay-dir DIR` reads `<DIR>/<c>.yaml` in place of
the slice 11 overlay and writes the scan and uncredited files there; the
diagnostic overlay is built over every surface id with no `--built-ins`, so
built-in ids get rules. `--with-built-ins` keeps the results of built-in ids,
puts their sites in the deciding set, and prints per corpus, per built-in id
with a deciding site, one line
    <c> built-in <id> sites <n> map <m> overlay <o>
n its deciding sites (not on a `#framework` line), m those round 2 admitted by
the map alone, o those admitted with the overlay (m, or an overlay result
credited). It sets no bar (slice 21's C126 (3) watch decides), so it ends with
`diagnostic: no bar (C128 (4))` in place of the verdict.

Exit 0 with the report; exit 1 when an input is missing or empty or the scan
fails.
"""
import argparse, collections, hashlib, json, os, pathlib, re, subprocess, sys, time

ROOT = pathlib.Path(__file__).resolve().parents[4]
EVIDENCE = ROOT / "docs/plans/js-map/evidence"
RESULTS = ROOT / "scan-results/js-map"
SCAN_SECONDS = 1800        # the Makefile's SCAN_SECONDS
CEILING_BAR, PRECISION_BAR = 90.0, 95.0      # C109


def die(msg):
    print(f"error: {msg}", file=sys.stderr)
    sys.exit(1)


def need(path):
    if not path.is_file() or path.stat().st_size == 0:
        die(f"{path}: missing or empty")
    return path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def pct(a, b):
    return f"{100 * a / b:.2f}%" if b else "n/a"


def built_in_ids():
    text = need(EVIDENCE / "slice-9.md").read_text()
    m = re.search(r"^```built-in-ids\n(.*?)^```$", text, re.M | re.S)
    ids = {x.strip() for x in (m.group(1) if m else "").splitlines() if x.strip()}
    if not ids:
        die("slice-9.md: no built-in-ids block")
    return ids


def map_scan_seconds(c):
    m = re.search(rf"^{re.escape(c)} engine: .*, ([0-9.]+) s$", need(EVIDENCE / "feasibility-2.md").read_text(), re.M)
    if not m:
        die(f"feasibility-2.md: no `{c} engine:` line")
    return float(m.group(1))


def oracle_sites(path):
    """({(id, form, file, line)} of an oracle TSV's site lines, {(id, file, line)} of
    its `#framework` lines)"""
    sites, fw = set(), set()
    for line in need(path).read_text().splitlines():
        cols = line.split("\t")
        if line.startswith("#framework\t"):
            fw.add((cols[1], cols[2], cols[3]))
        elif not line.startswith("#"):
            sites.add(tuple(cols))
    if not sites:
        die(f"{path}: no site")
    return sites, fw


def read_sites(tsv, round2_tsv, round2_status):
    """[(id, file, line, class, status)] of the oracle TSV's sites (C118 (2)): class
    `framework` when a `#framework` line names its id, file and line, status
    round 2's map-alone status (feasibility-2.md's sites.tsv), `-` for a site that
    run did not have; and the sites not in round 2's oracle output"""
    sites, fw = oracle_sites(tsv)
    status = {}
    for line in need(round2_status).read_text().splitlines():
        sid, form, f, n, _, st = line.split("\t")[:6]
        status[(sid, form, f, n)] = st
    out = [(sid, f, int(n), "framework" if (sid, f, n) in fw else "-", status.get((sid, form, f, n), "-"))
           for sid, form, f, n in sorted(sites)]
    return out, sites - oracle_sites(round2_tsv)[0]


def scan(c, root, overlay, files, overlay_dir):
    """tools/scan.sh with the overlay -> (results, seconds); the results are kept
    in `overlay_dir`"""
    res, err = ROOT / "scan-results" / f"{root.name}.json", ROOT / "scan-results" / f"{root.name}.err"
    res.unlink(missing_ok=True)
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": os.environ.get("HOME", "/tmp"),
           "LANG": "C.UTF-8", "SCAN_FILES": str(files)}
    if os.environ.get("OPENGREP_BIN"):
        env["OPENGREP_BIN"] = os.environ["OPENGREP_BIN"]
    t0 = time.time()
    p = subprocess.run([sys.executable, str(ROOT / "tools/limit.py"), "--seconds", str(SCAN_SECONDS), "--",
                        "bash", str(ROOT / "tools/scan.sh"), str(root), str(overlay)],
                       cwd=ROOT, env=env, capture_output=True, text=True)
    seconds = time.time() - t0
    if p.returncode:
        die(f"{c}: scan exit {p.returncode}: {p.stderr[-2000:]}")
    d = json.loads(res.read_text())
    (overlay_dir / f"{c}.scan.json").write_text(res.read_text())
    refused = [e for e in d.get("errors", []) if e.get("type") == "Rule parse error"]
    if refused:
        die(f"{c}: the engine refused {len(refused)} overlay rules")
    return d, seconds


def project(c, builtin, overlay_dir=None, with_built_ins=False):
    """the report lines of one corpus, and whether it is BLOCKED; with
    `with_built_ins`, built-in ids are kept and get a reach line each"""
    root = (ROOT / "corpus" / c).resolve()
    overlay_dir = overlay_dir or RESULTS / "overlay"
    overlay, tsv = need(overlay_dir / f"{c}.yaml"), need(RESULTS / f"{c}.oracle.tsv")
    dropped = set() if with_built_ins else builtin
    files, sites_path = need(RESULTS / f"{c}.files"), RESULTS / "round2" / f"{c}.sites.tsv"
    round2_tsv = RESULTS / "round2" / f"{c}.oracle.tsv"
    head = overlay.read_text(encoding="utf-8").split("\nrules:", 1)[0]
    if f"# tsv-sha256: {sha(tsv)}" not in head.splitlines():
        die(f"{overlay}: its header does not record {tsv}'s sha256")
    sites, added = read_sites(tsv, round2_tsv, sites_path)
    surface = {x.split("\t")[0] for x in need(ROOT / "coverage/javascript-api-surface.txt").read_text().splitlines()
               if x and not x.startswith("#")}
    n_rules = len(re.findall(r"^- id: ", overlay.read_text(encoding="utf-8"), re.M))
    lines = [f"{c} inputs: overlay sha256 {sha(overlay)}, oracle TSV sha256 {sha(tsv)} (the overlay header's), "
             f"round 2 oracle sha256 {sha(round2_tsv)}, round 2 sites sha256 {sha(sites_path)}"]

    d, seconds = scan(c, root, overlay, files, overlay_dir)
    prefix = str(root) + "/"
    results, out_of_scope, of_builtin = set(), 0, 0
    for r in d["results"]:
        meta = r["extra"]["metadata"]
        path = r["path"][len(prefix):] if r["path"].startswith(prefix) else r["path"]
        if path != meta["overlay_file"]:
            out_of_scope += 1
            continue
        if meta["api"] in dropped:
            of_builtin += 1
            continue
        results.add((meta["api"], path, r["start"]["line"], r["end"]["line"], r["start"]["col"], r["end"]["col"]))

    by_line = collections.defaultdict(list)          # (file, line) -> [site index]
    for i, (sid, f, n, _, _) in enumerate(sites):
        by_line[(f, n)].append(i)
    used, credited, uncredited = set(), {}, []
    for res in sorted(results):
        sid, f, s, e = res[:4]
        span = list(range(s, e + 1))              # its start line first
        hit = next((i for n in span for i in by_line.get((f, n), ()) if sites[i][0] == sid and i not in used), None)
        if hit is not None:
            used.add(hit)
            credited[res] = hit
            continue
        others = sorted({sites[i][0] for n in span for i in by_line.get((f, n), ()) if sites[i][0] != sid})
        own = any(sites[i][0] == sid for n in span for i in by_line.get((f, n), ()))
        uncredited.append((res, others, own))
    other = sum(1 for _, o, _ in uncredited if o)
    nosite = len(uncredited) - other
    surplus = sum(1 for _, o, own in uncredited if not o and own)

    deciding = [i for i, x in enumerate(sites) if x[3] != "framework" and x[0] not in dropped]
    by_map = {i for i in deciding if sites[i][4] == "admitted"}
    with_overlay = by_map | (set(deciding) & used)
    ceiling = 100 * len(with_overlay) / len(deciding)
    precision = 100 * len(credited) / len(results) if results else 0.0
    projected_s = map_scan_seconds(c) + seconds
    lines += [
        f"{c} deciding sites: {len(deciding)}",
        f"{c} added sites: {len(added)}",
        f"{c} added-site ids outside the surface: {sum(a[0] not in surface for a in added)}",
        f"{c} overlay rules: {n_rules}",
        f"{c} overlay scan: {len(d['results'])} results, out-of-scope {out_of_scope}, built-in ids {of_builtin}, "
        f"kept {len(results)}, {seconds:.1f} s",
        f"{c} deciding: {len(deciding)} sites, {len(by_map)} admitted by the map alone (round 2's status), "
        f"{len(with_overlay)} with the overlay",
        f"{c} deciding sites admitted only by the overlay: {len(with_overlay - by_map)}",
        f"{c} projected: deciding ceiling with overlay {ceiling:.2f}%, overlay precision {precision:.2f}%, "
        f"uncredited no site {nosite} other id {other}",
        f"{c} uncredited detail: credited {len(credited)}/{len(results)}; no site {nosite} "
        f"(of which a surplus on a line whose own-id sites are taken: {surplus}); other id {other}",
        f"{c} projected round 3 scan s: {projected_s:.1f} of SCAN_SECONDS {SCAN_SECONDS}",
    ]
    by_id = collections.Counter(res[0] for res, _, _ in uncredited)
    for sid, k in by_id.most_common(15):
        eg = [f"{res[1]}:{res[2]}" + (f" (other id: {','.join(o)})" if o else "")
              for res, o, _ in uncredited if res[0] == sid][:3]
        lines.append(f"{c} uncredited id: {sid} {k} e.g. {'; '.join(eg)}")
    if with_built_ins:
        reach = collections.defaultdict(lambda: [0, 0, 0])
        for i in deciding:
            if sites[i][0] in builtin:
                r = reach[sites[i][0]]
                r[0] += 1
                r[1] += i in by_map
                r[2] += i in with_overlay
        lines += [f"{c} built-in {sid} sites {n} map {m} overlay {o}" for sid, (n, m, o) in sorted(reach.items())]
    (overlay_dir / f"{c}.uncredited.tsv").write_text("".join(
        f"{res[0]}\t{res[1]}\t{res[2]}\t{','.join(o) or '-'}\n" for res, o, _ in uncredited))
    blocked = ceiling < CEILING_BAR or precision < PRECISION_BAR or projected_s > SCAN_SECONDS
    return lines, blocked


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--corpora", nargs="+", required=True)
    ap.add_argument("--with-built-ins", action="store_true",
                    help="keep built-in ids and print each one's reach (C128 (4)); no verdict")
    ap.add_argument("--overlay-dir", type=pathlib.Path, default=RESULTS / "overlay",
                    help="the directory holding <c>.yaml; the scan and uncredited files go there too")
    a = ap.parse_args(argv)
    builtin = built_in_ids()
    blocked = False
    print(f"built-in ids: {len(builtin)}")
    for c in a.corpora:
        lines, b = project(c, builtin, a.overlay_dir.resolve(), a.with_built_ins)
        blocked |= b
        print("\n".join(lines), flush=True)
    if a.with_built_ins:
        print("diagnostic: no bar (C128 (4))")
    else:
        print("BLOCKED" if blocked else "projection clears both C109 bars and SCAN_SECONDS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
