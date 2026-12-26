#!/usr/bin/env python3
"""
js-map feasibility: slice 6 (02 C20, C37, C38; 03 C64, C66, D17; 04 C82, C93),
round 2 in slice 9 (04 C96 (3), C97, C99 (4), C102), round 3 in slice 12 (04
C109, C111 (4), (7), (8)). Evidence only; nothing in `make` runs this.

    feasibility-js.py --corpora pm2 verdaccio --surface coverage/javascript-api-surface.txt \
        --out scan-results/js-map/feasibility
    feasibility-js.py --built-ins-only --surface coverage/javascript-api-surface.txt \
        --out scan-results/js-map/feasibility

First, both forms: the language built-in ids (C102) from `jsmap.js builtins`, a
checker over the tool's own program with no corpus file, written to
<out>/built-in-ids.txt. `--built-ins-only` stops there and prints
`built-in ids: N`.

Then rules are generated for every surface id (both variants) to find shape
defects, and the engine parses every one of them against an empty target
(C99 (4)). For each corpus, in order:
  1. its files: `tools/corpus.py files <corpus>` at the verified pin;
  2. the oracle: `jsmap.js oracle` over those files, with the corpus's deps
     (`<deps-dir>/<corpus>`) and, when `<paths-dir>/<corpus>.json` exists, its
     paths file (verdaccio, C93);
  3. the rules: every id the oracle reports, in every form its kind has (C36 (2):
     read, and write where the generator's write form differs), split into the
     shape forms of build/lang/javascript.py: the spelling forms (global, named,
     named-as, destr, destr-ns, ns, inline) and the receiver forms (import, typed,
     var). Each (id, shape form) pair is one rule; the pairs of one id are checked
     to be exactly the generator's `shapes` for it;
  4. the scan: `tools/scan.sh` (the always-on flags) over the same files;
  5. the overlay (round 3, C111 (4), (8)(b), (8)(e)): build/overlay_javascript.py's
     `build`, called in-process on the oracle output of step 2 with
     `--entries surface` over every surface id not in the built-in list, its
     rules (json.dumps of the builder's dicts) scanned like step 4's, in chunks
     of their own after the map rules, and kept as <out>/<corpus>.overlay.yaml;
  6. the score (C37, fixed in advance): a pair is admitted when at least
     ADMIT_PERCENT (80) % of its results (deduplicated by file and line span)
     span a line holding an oracle site of the same id; a site is credited when
     an admitted pair of its id has a result spanning its line. Overlay results
     never enter the pairs or this admission (TJS28);
  7. the overlay's credit: a result in a file other than its rule's
     `overlay_file` is dropped and counted (C111 (7)(c)); every other result,
     in sorted order, is credited to at most one unused oracle site of its id in
     its file on a line it spans, its start line first (C111 (7)(d), TJS27; as
     slice 11's overlay-projection.py), and is not filtered by the 80% rule. An
     uncredited result is `other id` when a site of another id lies on a line
     it spans, else `no site`.
After them, `tools/test-rules.sh` is timed per role on the committed generated
fixtures (C66).

Printed per corpus, first the deciding ceiling: admitted sites over the sites
that are neither a built-in id's nor a `#framework` site, whatever its id
(C99 (4)); it is the map alone, as in round 2. Then round 3's lines: `deciding
ceiling with overlay` (the same denominator, a site admitted when the map admits
it or an overlay result is credited to it), `overlay precision` (credited
overlay results over the in-scope overlay results, all of non-built-in ids),
`overlay uncredited: no site N, other id M`, `overlay out-of-scope: N`,
`deciding sites admitted only by the overlay: N`, `overlay rules: N` and
`overlay scan s: T`. Then the admitted ceiling, with and without the built-in ids, the
outside-surface ids (oracle ids that are no surface id), the framework share
(C38 `#framework` sites), the semantic-file share (C64), the share per site
class (`form`: the two C37 forms first) and per shape form (`shape`), the sites
per oracle form, the ids that lose the most sites, and one `overlay-only id:`
line per id with a deciding site only the overlay admits (C111 (7)(d)); every
in-scope overlay result's credit is kept in <out>/<corpus>.overlay.tsv. Then the
rule-test times, `built-in ids: N`, `shape defects: N` (one per id, each named
on a `shape defect:` line; an overlay rule the engine refuses is one), and one
line, GO or STOP (C109): GO only when every corpus's deciding ceiling with
overlay is >= GO_PERCENT (90.0) % and its overlay precision >= PRECISION_PERCENT
(95.0) %, no corpus has an outside-surface id, and no id has a shape defect. The
map-alone deciding ceiling no longer decides. An overlay with no rule (a corpus
with no fact) has precision `n/a (0/0)`, which does not fail the bar; an overlay
with rules and no result fails it (C120 (4)). The three percentages are constants: no argument or environment variable changes
them.

A shape defect is an id whose rule the generator cannot write, or whose rule the
engine refuses with a rule parse error. An engine run that fails naming no rule
parse error is no refusal: the script exits 1.

Every child gets an environment built from an allowlist (D17): node runs by
absolute path with PATH, a scratch HOME and LANG only (C55); the other children
get PATH, HOME and LANG plus the variable they are driven by (SCAN_FILES,
OPENGREP_BIN, RULE_TEST_SECONDS).

Exit 0 with the report; exit 1, nothing on stdout, when an input is missing or
empty (no files, no oracle site, no scanned file, no rule to test, no built-in
id), an oracle line has the wrong column count (a `#fact` or `#literal` line 5,
any other 4), the overlay builder refuses the oracle's facts, or a child fails.
"""
import argparse, collections, json, os, pathlib, re, shutil, subprocess, sys, tempfile, time

ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "build"))
from common import load_surface  # noqa: E402
from lang import javascript as js  # noqa: E402
import overlay_javascript as ov  # noqa: E402

LIMIT = ROOT / "tools/limit.py"
# Fixed before the run (C37, C99 (4)); no argument or environment changes them
ADMIT_PERCENT = 80        # a pair is admitted when >= 80% of its results land on a site of its id
GO_PERCENT = 90.0         # GO needs every corpus's deciding ceiling with overlay >= 90.0% (C109)
PRECISION_PERCENT = 95.0  # ... and every corpus's overlay precision >= 95.0% (C109)
JSMAP = ROOT / "tools/oracle/javascript/jsmap.js"
SPELLINGS = ("global", "named", "named-as", "destr", "destr-ns", "ns", "inline")
SHAPES = SPELLINGS + js.VIA
CLASSES = ("framework", "inherited-unimported", "event", "builtin", "global", "es-import", "require",
           "no-import", "receiver-producer-imported", "receiver-no-producer", "outside")
ORACLE_FORMS = ("call", "new", "read", "write", "event")
C79 = "with no call, new or read form (C79)"
ES_IMPORT = re.compile(r"""(?:\bfrom\s*|\bimport\s*\(?\s*)(['"`])(?:node:)?([^'"`\n]+)\1""")
CJS_REQUIRE = re.compile(r"""\brequire\s*\(\s*(['"`])(?:node:)?([^'"`\n]+)\1\s*\)""")


class Refused(Exception):
    pass


def pct(a, b):
    return f"{100 * a / b:.2f}%" if b else "n/a"


# ── children, each with an allowlisted environment (D17, C55) ─────────────────

def node_bin():
    m = re.search(r"^NODE_BIN := (\S+)\s*$", (ROOT / "Makefile").read_text(), re.M)
    if not m or not (pathlib.Path(m.group(1)) / "node").is_file():
        raise Refused("no pinned node: the Makefile's NODE_BIN holds no node")
    return pathlib.Path(m.group(1))


class Env:
    """the environments every child gets; nothing of the parent's passes but
    OPENGREP_BIN and RULE_TEST_SECONDS, which the tools document as overrides"""

    def __init__(self, home):
        self.home = str(home)
        self.node = node_bin()
        self.engine = None

    def for_node(self):
        return {"PATH": f"{self.node}:/usr/bin:/bin", "HOME": self.home, "LANG": "C.UTF-8"}

    def for_tools(self, **extra):
        env = {"PATH": f"{pathlib.Path(sys.executable).parent}:/usr/bin:/bin", "HOME": self.home,
               "LANG": "C.UTF-8"}
        if self.engine:
            env["OPENGREP_BIN"] = self.engine
        env.update(extra)
        return env

    def resolve_engine(self):
        extra = {"OPENGREP_BIN": os.environ["OPENGREP_BIN"]} if os.environ.get("OPENGREP_BIN") else {}
        p = subprocess.run(["bash", "-c", "source tools/_common.sh; resolve_engine"], cwd=ROOT,
                           env=self.for_tools(**extra), capture_output=True, text=True)
        path = p.stdout.strip()
        if p.returncode or not os.access(path, os.X_OK):
            raise Refused(f"no engine: {p.stderr.strip()}")
        self.engine = path


def log(msg):
    print(msg, file=sys.stderr, flush=True)


# ── inputs ───────────────────────────────────────────────────────────────────

def built_in_ids(a, surface, out, env):
    """C102: `jsmap.js builtins` over the tool's program alone (no corpus file) ->
    the language built-in ids, written to <out>/built-in-ids.txt, one per line,
    sorted; the file is renamed into place only on exit 0 (C29)"""
    p = subprocess.run([sys.executable, str(LIMIT), "--seconds", str(a.oracle_seconds), "--",
                        str(env.node / "node"), str(JSMAP), "builtins", "--tool", str(a.tool),
                        "--surface", str(a.surface)],
                       cwd=ROOT, env=env.for_node(), capture_output=True)
    if p.returncode:
        raise Refused(f"jsmap.js builtins exit {p.returncode}: {p.stderr.decode(errors='replace')[-2000:]}")
    ids = p.stdout.decode().splitlines()
    if not ids:
        raise Refused("jsmap.js builtins listed no id")
    bad = [i for i in ids if i not in surface or not i.startswith(js.GLOBAL + ".")]
    if bad or len(set(ids)) != len(ids):
        raise Refused(f"jsmap.js builtins listed a repeated id or one no globalThis surface id: {bad[:5]}")
    with tempfile.NamedTemporaryFile("w", dir=out, delete=False, encoding="utf-8") as tmp:
        tmp.write("".join(f"{i}\n" for i in sorted(ids)))
    os.replace(tmp.name, out / "built-in-ids.txt")
    return set(ids)


def corpus_files(a, name, out, env):
    files = out / f"{name}.files"
    p = subprocess.run([sys.executable, str(ROOT / "tools/corpus.py"), "--config", str(a.config),
                        "--corpus-dir", str(a.corpus_dir), "files", name, "--refused",
                        str(out / f"{name}.refused.tsv")],
                       cwd=ROOT, env=env.for_tools(), capture_output=True)
    if p.returncode:
        raise Refused(f"{name}: corpus.py files exit {p.returncode}: {p.stderr.decode(errors='replace').strip()}")
    rels = [l for l in p.stdout.decode().splitlines() if l]
    if not rels:
        raise Refused(f"{name}: no files")
    files.write_bytes(p.stdout)
    return files, rels


def run_oracle(a, name, root, files, out, env):
    deps = a.deps_dir / name
    if not deps.is_dir():
        raise Refused(f"{name}: no deps directory {deps}")
    paths = a.paths_dir / f"{name}.json"
    cmd = [sys.executable, str(LIMIT), "--seconds", str(a.oracle_seconds), "--",
           str(env.node / "node"), "--max-old-space-size=4096", "--stack-size=4000",
           str(ROOT / "tools/oracle/javascript/jsmap.js"), "oracle", "--tool", str(a.tool),
           "--surface", str(a.surface), "--root", str(root), "--files", str(files), "--deps", str(deps)]
    if paths.is_file():
        cmd += ["--paths", str(paths)]
    tsv = out / f"{name}.oracle.tsv"
    with tempfile.NamedTemporaryFile("wb", dir=out, delete=False) as tmp:
        p = subprocess.run(cmd, cwd=ROOT, env=env.for_node(), stdout=tmp, stderr=subprocess.PIPE)
    if p.returncode:
        os.unlink(tmp.name)
        raise Refused(f"{name}: oracle exit {p.returncode}: {p.stderr.decode(errors='replace')[-2000:]}")
    os.replace(tmp.name, tsv)                 # renamed only on exit 0 (C29)
    return tsv, paths.is_file()


Oracle = collections.namedtuple("Oracle", "sites framework files semantic counts unresolved")


def read_oracle(name, tsv):
    sites, framework, files, semantic = [], set(), [], set()
    counts, unresolved = collections.Counter(), 0
    for line in tsv.read_text(encoding="utf-8").splitlines():
        f = line.split("\t")
        if f[0] == "#fact":                  # the overlay's input (C111 (2)): no site, no count
            if len(f) != 5:
                raise Refused(f"{tsv}: not a 5-column `#fact` line: {line!r}")
            continue
        if f[0] == "#literal":               # recall's input (C128 (2)): no site, no count
            if len(f) != 5:
                raise Refused(f"{tsv}: not a 5-column `#literal` line: {line!r}")
            continue
        if len(f) != 4:
            raise Refused(f"{tsv}: not a 4-column line: {line!r}")
        if f[0] == "#file":
            files.append(f[2])
        elif f[0] == "#framework":
            framework.add((f[1], f[2], int(f[3])))
        elif f[0] == "#count":
            counts[f[1]] += 1
            if f[1] == "semantic-file":
                semantic.add(f[2])
        elif f[0] == "#unresolved":
            unresolved += 1
        elif not f[0].startswith("#"):
            sites.append((f[0], f[1], f[2], int(f[3])))
    if not files or not sites:
        raise Refused(f"{name}: the oracle listed {len(files)} files and {len(sites)} sites")
    return Oracle(sorted(set(sites)), framework, files, semantic, counts, unresolved)


# ── the generator's shapes, split per shape form ─────────────────────────────

class SplitIndex(js.Index):
    """build/lang/javascript.py's Index, with the spelling forms `shapes` may
    use narrowed to `only` (None: all of them)"""
    only = None

    def module_spellings(self, module, path):
        out = super().module_spellings(module, path)
        return out if self.only is None else [s for s in out if s.form in self.only]


def variants(sym, idx):
    """[(suffix, labels)]: the read form, and the write form where the generator's
    differs (a property or variable in a WRITE role, C36 (2))"""
    out = [("", {"role": "source"})]
    if [f for f, _ in js.uses(sym, idx, True)] != [f for f, _ in js.uses(sym, idx, False)]:
        out.append(("+w", {"role": js.WRITE_ROLES[-1]}))
    return out


def every_id(idx):
    """every surface id through `shapes`, in each variant -> (ids with a form,
    branches, ids with no form (C79), [(id, error)] shape defects, the rules: one
    per id and variant, its message the id)"""
    ok, branches, noform, defects, rules = 0, 0, set(), [], []
    for sid, sym in sorted(idx.surface.items()):
        try:
            made = [js.shapes(sym, lab, idx) for _, lab in variants(sym, idx)]
        except ValueError as e:
            (noform.add(sid) if C79 in str(e) else defects.append((sid, str(e))))
            continue
        ok += 1
        for b in made:
            branches += len(b)
            if b:
                rules.append({"id": f"p{len(rules)}", "languages": js.LANGUAGES, "severity": "INFO",
                              "message": sid, "pattern-either": b})
    return ok, branches, noform, defects, rules


def families(sym, idx):
    """{shape form[+w]: [branches]} of one id; their union is `shapes` exactly"""
    key = lambda b: json.dumps(b, sort_keys=True)  # noqa: E731
    fams = {}
    try:
        for suffix, lab in variants(sym, idx):
            whole, parts = js.shapes(sym, lab, idx), []
            for form in SPELLINGS:
                idx.only = {form}
                b = js.shapes(sym, lab, idx, via=())
                if b:
                    fams[form + suffix] = b
                    parts += b
            idx.only = frozenset()
            for via in js.VIA:
                b = js.shapes(sym, lab, idx, via=(via,))
                if b:
                    fams[via + suffix] = b
                    parts += b
            idx.only = None
            if sorted(map(key, parts)) != sorted(map(key, whole)):
                raise Refused(f"{sym.id}: the shape forms do not add up to the generator's shapes")
    finally:
        idx.only = None
    return fams


# ── the engine ───────────────────────────────────────────────────────────────

def engine_report(res, rc, stderr, what, ids):
    """the engine's JSON report of one run -> (report, {rule id: why} for the rules
    it refused). The engine names a refused rule in the report's `errors`, type
    `Rule parse error`, with its rule id; its stderr stays empty under --quiet
    (slice-9.md deviation 1). A failure naming no rule parse error is no
    refusal: the run stops, exit 1 (C99 (4))"""
    if rc == 124:
        raise Refused(f"{what}: the engine timed out")
    try:
        d = json.loads(res.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = None
    if not isinstance(d, dict) or not isinstance(d.get("results"), list):
        raise Refused(f"{what}: engine exit {rc} with no report: {stderr.strip()[-1000:]}")
    refused = {}
    for e in d.get("errors", []):
        if e.get("type") == "Rule parse error":
            msg = e.get("message", "").split("\n")
            why = " ".join(x.strip() for x in msg[1:2] + msg[3:4] if x.strip())
            refused[str(e.get("rule_id", "")).rsplit(".", 1)[-1]] = f"Rule parse error: {why}"
    if rc and not refused:
        raise Refused(f"{what}: engine exit {rc}, naming no rule parse error: {stderr.strip()[-1000:]}")
    if set(refused) - ids:
        raise Refused(f"{what}: the engine refused rules it was not given: {sorted(set(refused) - ids)[:5]}")
    return d, refused


def engine_parse(a, rules, out, env):
    """C99 (4): every generated rule parsed by the engine against an empty target
    -> {surface id: why} for the ids whose rule it refused; no rule to parse is
    refused (a parse of nothing is no parse)"""
    if not rules:
        raise Refused("empty-target parse: no rule to parse")
    empty = out / "empty-target"
    shutil.rmtree(empty, ignore_errors=True)
    empty.mkdir()
    refused = {}
    for n, i in enumerate(range(0, len(rules), a.chunk)):
        chunk = rules[i:i + a.chunk]
        cfg, res = out / f"parse-{n}.json", out / f"parse-{n}.report.json"
        cfg.write_text(json.dumps({"rules": chunk}), encoding="utf-8")
        res.unlink(missing_ok=True)
        t0 = time.time()
        p = subprocess.run([sys.executable, str(LIMIT), "--seconds", str(a.scan_seconds), "--", env.engine, "scan",
                            "--config", str(cfg), "--json", "--quiet", "--timeout", "0", "--output", str(res),
                            str(empty)], cwd=ROOT, env=env.for_tools(), capture_output=True, text=True)
        _, bad = engine_report(res, p.returncode, p.stderr, f"empty-target parse {n}", {r["id"] for r in chunk})
        sid = {r["id"]: r["message"] for r in chunk}
        for rid, why in bad.items():
            refused.setdefault(sid[rid], why)
        log(f"  [empty-target parse {n}: {len(chunk)} rules, {len(bad)} refused, {time.time() - t0:.1f} s]")
    return refused


# ── the scan ─────────────────────────────────────────────────────────────────

def scan(a, name, root, files, rels, rules, out, env, tag="rules"):
    """tools/scan.sh over the files with `rules` in chunks ->
    ({rule id: {(file, start line, end line, start col, end col)}}, stats,
    {rule id the engine refused: why}); a chunk with refused rules is scanned
    again without them. `tag` names the chunk files (`<name>.<tag>-<n>.json`)"""
    hits, refused = collections.defaultdict(set), {}
    stats = collections.Counter()
    scanned, n = set(), [0]
    prefix = str(root) + "/"

    def one(chunk):
        n[0] += 1
        cfg = out / f"{name}.{tag}-{n[0]}.json"
        cfg.write_text(json.dumps({"rules": chunk}), encoding="utf-8")      # YAML 1.2 reads JSON
        res, err = ROOT / "scan-results" / f"{root.name}.json", ROOT / "scan-results" / f"{root.name}.err"
        before = err.stat().st_size if err.exists() else 0       # scan.sh appends the engine's stderr here
        t0 = time.time()
        p = subprocess.run([sys.executable, str(LIMIT), "--seconds", str(a.scan_seconds), "--", "bash",
                            str(ROOT / "tools/scan.sh"), str(root), str(cfg)],
                           cwd=ROOT, env=env.for_tools(SCAN_FILES=str(files)), capture_output=True, text=True)
        stats["seconds"] += time.time() - t0
        stats["scans"] += 1
        engine_err = err.read_bytes()[before:].decode(errors="replace") if err.exists() else ""
        d, bad = engine_report(res, p.returncode, p.stderr + engine_err, f"{name}: scan {n[0]}",
                               {r["id"] for r in chunk})
        if bad:
            for r in chunk:
                if r["id"] in bad:
                    refused[r["id"]] = bad[r["id"]]
                    log(f"  [{name}: the engine refused rule {r['message']}: {bad[r['id']]}]")
            rest = [r for r in chunk if r["id"] not in bad]
            if rest:
                one(rest)
            return
        shutil.copyfile(res, out / f"{name}.{'scan' if tag == 'rules' else tag + '-scan'}-{n[0]}.json")
        scanned.update(d.get("paths", {}).get("scanned", []))
        for e in d.get("errors", []):
            if e.get("level") == "error":       # C120 (4): an engine error is no measurement
                raise Refused(f"{name}: {tag} scan {n[0]}: engine error {e.get('type', '')}: "
                              f"{str(e.get('message', ''))[:1000]}")
            stats["warnings"] += 1
        for r in d["results"]:
            path = r["path"][len(prefix):] if r["path"].startswith(prefix) else r["path"]
            hits[r["check_id"].rsplit(".", 1)[-1]].add((path, r["start"]["line"], r["end"]["line"],
                                                        r["start"]["col"], r["end"]["col"]))
        log(f"  [{name}: {tag} scan {n[0]}, {len(chunk)} rules, {len(d['results'])} results, "
            f"{time.time() - t0:.1f} s]")

    for i in range(0, len(rules), a.chunk):
        one(rules[i:i + a.chunk])
    stats["scanned"] = len(scanned)
    # every rule refused leaves no chunk to scan: each refusal is a shape defect and
    # the verdict STOP, not an exit 1 (C120 (4)); a scan of any rule that scanned no
    # file still is
    if not scanned and len(refused) < len(rules):
        raise Refused(f"{name}: the engine scanned no file")
    return hits, stats, refused


# ── round 3: the overlay (C109, C111 (4), (7), (8)) ──────────────────────────

Overlay = collections.namedtuple("Overlay", "rules results out_of_scope seconds refused")


def overlay(a, name, root, files, rels, tsv, built_ins, out, env):
    """the overlay of the run's own oracle facts over every non-built-in surface id
    (C111 (8)(e)), built in-process by build/overlay_javascript.py and scanned
    with the corpus's files after the map rules -> Overlay: its rule count, its
    results {(id, file, start line, end line, start col, end col)} in their own
    overlay_file, the count of results dropped for lying in another file
    (C111 (7)(c)), the scan's seconds, and {id: why} for its rules the engine
    refused. Its results never reach the map's pair or admission tables (TJS28)"""
    try:
        built = ov.build(tsv, root, a.surface, "surface", frozenset(built_ins))
    except ov.Refused as e:
        raise Refused(f"{name}: the overlay builder refused the oracle's facts: {e}") from None
    if built.rules:                               # kept for reading; per target, never committed (C111 (3))
        with tempfile.NamedTemporaryFile("w", dir=out, delete=False, encoding="utf-8") as tmp:
            tmp.write(ov.render(built))
        os.replace(tmp.name, out / f"{name}.overlay.yaml")
    else:
        (out / f"{name}.overlay.yaml").unlink(missing_ok=True)
    meta = {r["id"]: r["metadata"] for r in built.rules}
    if len(meta) != len(built.rules):
        raise Refused(f"{name}: the overlay repeats a rule id")
    results, out_of_scope, seconds, refused = set(), 0, 0.0, {}
    if built.rules:
        raw, stats, bad = scan(a, name, root, files, rels, built.rules, out, env, tag="overlay")
        seconds = stats["seconds"]
        refused = {meta[r]["api"]: why for r, why in sorted(bad.items())}
        for rid, hits in raw.items():
            m = meta[rid]
            for f, s, e, sc, ec in hits:
                if f != m["overlay_file"]:
                    out_of_scope += 1                 # the `paths:` suffix match (C111 (8)(d)): never credited
                else:
                    results.add((m["api"], f, s, e, sc, ec))
    return Overlay(len(built.rules), results, out_of_scope, seconds, refused)


def credit(sites, results):
    """one-to-one credit (C111 (7)(d), TJS27; slice 11's overlay-projection.py):
    each result, in sorted order, takes the first unused oracle site of its id in
    its file on a line it spans, its start line first -> ({result: site index},
    [(result, sorted ids of the other sites on the lines it spans)] for the
    uncredited ones: `other id` when that list is not empty, else `no site`)"""
    by_line = collections.defaultdict(list)       # (file, line) -> [site index]
    for i, (_, _, f, n) in enumerate(sites):
        by_line[(f, n)].append(i)
    used, credited, uncredited = set(), {}, []
    for res in sorted(results):
        sid, f, s, e = res[:4]
        on = [i for n in range(s, e + 1) for i in by_line.get((f, n), ())]
        hit = next((i for i in on if sites[i][0] == sid and i not in used), None)
        if hit is None:
            uncredited.append((res, sorted({sites[i][0] for i in on if sites[i][0] != sid})))
        else:
            used.add(hit)
            credited[res] = hit
    return credited, uncredited


# ── the score ────────────────────────────────────────────────────────────────

def imports_of(text):
    """the module specifiers a file imports (ES or CommonJS), `node:` dropped"""
    return {m[1] for m in ES_IMPORT.findall(text)}, {m[1] for m in CJS_REQUIRE.findall(text)}


def declaring_module(idx, sid):
    """the module of the nearest ancestor that declares an inherited member itself"""
    t, _, m = sid.rpartition(".")
    for anc in idx.ancestors(t)[1:]:
        r = f"{anc}.{m}"
        if r in idx.surface and "inherited" not in idx.flags(r):
            return idx.module_of(r)
    return None


def id_modules(idx, sid):
    """the modules an id is written through: its own and its aliases' (and its owner's)"""
    mods = {idx.module_of(sid)}
    for s in (sid, idx.owner(sid)):
        if s in idx.surface:
            mods |= {idx.split_alias(x)[0] for x in idx.values(s).get("aliases", ())}
    return mods


def site_class(site, idx, framework, imports, builtin):
    sid, form, file, line = site
    if (sid, file, line) in framework:
        return "framework"
    if sid not in idx.surface:
        return "outside"
    es, cjs = imports[file]
    imported = es | cjs
    if "inherited" in idx.flags(sid):
        d = declaring_module(idx, sid)
        if d and d != js.GLOBAL and d not in imported:
            return "inherited-unimported"
    if form == "event":
        return "event"
    if idx.module_of(sid) == js.GLOBAL:
        return "builtin" if builtin(sid) else "global"
    sym, owner = idx.surface[sid], idx.owner(sid)
    if sym.kind in js.MEMBER_KINDS and owner in idx.surface and idx.has_instances(owner):
        prods = set(idx.producers(owner, sym.member))
        return "receiver-producer-imported" if prods & imported else "receiver-no-producer"
    mods = id_modules(idx, sid)
    return "es-import" if mods & es else "require" if mods & cjs else "no-import"


def measure(a, name, idx, built_ins, out, env):
    builtin = built_ins.__contains__
    root = (a.corpus_dir / name).resolve()
    t0 = time.time()
    files, rels = corpus_files(a, name, out, env)
    tsv, with_paths = run_oracle(a, name, root, files, out, env)
    o = read_oracle(name, tsv)
    t_oracle = time.time() - t0
    log(f"  [{name}: {len(rels)} files, {len(o.sites)} sites, oracle {t_oracle:.1f} s]")
    ids = sorted({s[0] for s in o.sites})
    outside = [i for i in ids if i not in idx.surface]
    rules, key = [], {}
    noform = 0
    for sid in ids:
        if sid in outside:
            continue
        try:
            fams = families(idx.surface[sid], idx)
        except ValueError:                      # C79: no call, new or read form; its sites miss
            noform += 1
            continue
        for fam, branches in sorted(fams.items()):
            rid = f"r{len(rules)}"
            key[rid] = (sid, fam)
            rules.append({"id": rid, "languages": js.LANGUAGES, "severity": "INFO",
                          "message": f"{sid} {fam}", "pattern-either": branches})
    if not rules:
        raise Refused(f"{name}: no rules for the oracle's ids")
    (out / f"{name}.rulekey.tsv").write_text("".join(f"{r}\t{i}\t{f}\n" for r, (i, f) in key.items()))
    raw, stats, engine_refused = scan(a, name, root, files, rels, rules, out, env)
    olay = overlay(a, name, root, files, rels, tsv, built_ins, out, env)

    oracle_lines = collections.defaultdict(set)
    for sid, _, f, l in o.sites:
        oracle_lines[sid].add((f, l))
    pairs = {}                                  # (id, fam) -> {(file, start, end)}
    for rid, h in raw.items():
        pairs[key[rid]] = {x[:3] for x in h}       # one result per file and line span (C37)
    prec, admitted = {}, set()
    for (sid, fam), h in pairs.items():
        tp = sum(1 for f, s, e in h if any((f, l) in oracle_lines[sid] for l in range(s, e + 1)))
        prec[(sid, fam)] = (tp, len(h))
        if 100 * tp >= ADMIT_PERCENT * len(h):
            admitted.add((sid, fam))
    by_id = collections.defaultdict(list)
    for (sid, fam), h in pairs.items():
        spans = collections.defaultdict(list)
        for f, s, e in h:
            spans[f].append((s, e))
        by_id[sid].append((fam, spans))

    texts = {r: (root / r).read_text(encoding="utf-8", errors="replace") for r in rels}
    imports = {r: imports_of(t) for r, t in texts.items()}
    rows = []                                   # (site, class, status, crediting forms)
    for site in o.sites:
        sid, _, f, l = site
        covering = {fam for fam, spans in by_id.get(sid, ()) if any(s <= l <= e for s, e in spans.get(f, ()))}
        good = {fam for fam in covering if (sid, fam) in admitted}
        status = "admitted" if good else "dropped" if covering else "no-result"
        rows.append((site, site_class(site, idx, o.framework, imports, builtin), status, good))
    (out / f"{name}.sites.tsv").write_text("".join(
        f"{s[0]}\t{s[1]}\t{s[2]}\t{s[3]}\t{c}\t{st}\t{','.join(sorted(g))}\n" for s, c, st, g in rows))
    (out / f"{name}.pairs.tsv").write_text("".join(
        f"{i}\t{fam}\t{tp}\t{n}\t{pct(tp, n)}\t{'admitted' if (i, fam) in admitted else 'dropped'}\n"
        for (i, fam), (tp, n) in sorted(prec.items())))

    n = len(rows)
    # C99 (4), C96 (3), C97: the deciding denominator leaves out the built-in ids' sites
    # (C102) and every #framework site, whatever its id
    deciding = [r for r in rows if r[1] != "framework" and not builtin(r[0][0])]
    hit_d = sum(st == "admitted" for _, _, st, _ in deciding)
    lines = [f"{name} deciding ceiling: {pct(hit_d, len(deciding))} ({hit_d}/{len(deciding)})"]
    # C109: a deciding site is admitted with the overlay when the map admitted it or an
    # overlay result is credited to it; rows are in o.sites's order, so a row's index
    # is its site's
    credited, uncredited = credit(o.sites, olay.results)
    other = sum(1 for _, ids in uncredited if ids)
    by_overlay = set(credited.values())
    dec = [i for i, r in enumerate(rows) if r[1] != "framework" and not builtin(r[0][0])]
    only = [i for i in dec if rows[i][2] != "admitted" and i in by_overlay]
    hit_o = hit_d + len(only)
    lines.append(f"{name} deciding ceiling with overlay: {pct(hit_o, len(dec))} ({hit_o}/{len(dec)})")
    lines.append(f"{name} overlay precision: {pct(len(credited), len(olay.results))} "
                 f"({len(credited)}/{len(olay.results)})")
    lines.append(f"{name} overlay uncredited: no site {len(uncredited) - other}, other id {other}")
    lines.append(f"{name} overlay out-of-scope: {olay.out_of_scope}")
    lines.append(f"{name} deciding sites admitted only by the overlay: {len(only)}")
    lines.append(f"{name} overlay rules: {olay.rules}")
    lines.append(f"{name} overlay scan s: {olay.seconds:.1f}")
    hit = sum(st == "admitted" for _, _, st, _ in rows)
    unf = sum(st != "no-result" for _, _, st, _ in rows)
    nb = [r for r in rows if not builtin(r[0][0])]
    hit_nb = sum(st == "admitted" for _, _, st, _ in nb)
    fw = [r for r in rows if r[1] == "framework"]
    lines.append(f"{name} sites: {n} in {len(o.files)} files, {len(ids)} ids ({noform} with no form); "
                 f"oracle {t_oracle:.1f} s"
                 f"{' (with its paths file)' if with_paths else ''}")
    # C99 (2)(e): lib-reference and qualifier-read are printed, and enter no denominator
    lines.append(f"{name} oracle counts: not-in-surface {o.counts['not-in-surface']}, error-file "
                 f"{o.counts['error-file']}, event-generic {o.counts['event-generic']}, unresolved {o.unresolved}, "
                 f"lib-reference {o.counts['lib-reference']}, qualifier-read {o.counts['qualifier-read']}")
    lines.append(f"{name} engine: {len(rules)} rules in {stats['scans']} scans, {stats['scanned']}/{len(rels)} files "
                 f"scanned, errors {stats['errors']}, warnings {stats['warnings']}, rules refused "
                 f"{len(engine_refused)}, {stats['seconds']:.1f} s")
    for c in CLASSES:
        k = [r for r in rows if r[1] == c]
        h = sum(st == "admitted" for _, _, st, _ in k)
        lines.append(f"{name} form {c}: sites {len(k)}, admitted {h}, ceiling {pct(h, len(k))}")
    for form in ORACLE_FORMS:
        k = [r for r in rows if r[0][1] == form]
        h = sum(st == "admitted" for _, _, st, _ in k)
        lines.append(f"{name} site-form {form}: sites {len(k)}, admitted {h}, ceiling {pct(h, len(k))}")
    for shape in [s + v for v in ("", "+w") for s in SHAPES]:
        ps = [p for p in pairs if p[1] == shape]
        if not ps:
            continue
        res = sum(prec[p][1] for p in ps)
        on = sum(prec[p][0] for p in ps)
        cred = sum(shape in g for _, _, _, g in rows)
        lines.append(f"{name} shape {shape}: pairs {len(ps)}, admitted {sum(p in admitted for p in ps)}, "
                     f"results {res}, on a site {on}, sites credited {cred}")
    lines.append(f"{name} unfiltered ceiling: {pct(unf, n)} ({unf}/{n})")
    lines.append(f"{name} admitted ceiling: {pct(hit, n)} ({hit}/{n})")
    lines.append(f"{name} admitted ceiling without built-ins: {pct(hit_nb, len(nb))} ({hit_nb}/{len(nb)})")
    lines.append(f"{name} outside-surface ids: {len(outside)}")
    lines += [f"{name} outside: {i} ({sum(s[0] == i for s in o.sites)} sites)" for i in outside]
    fw_hit = sum(st == "admitted" for _, _, st, _ in fw)
    lines.append(f"{name} framework share: {pct(len(fw), n)} ({len(fw)}/{n} sites; admitted {fw_hit})")
    lines.append(f"{name} semantic-file share: {pct(len(o.semantic), len(o.files))} "
                 f"({len(o.semantic)}/{len(o.files)} files)")
    missed = collections.defaultdict(list)
    for site, c, st, _ in rows:
        if st != "admitted":
            missed[site[0]].append((site, c, st))
    total = collections.Counter(s[0] for s in o.sites)
    for sid in sorted(missed, key=lambda i: (-len(missed[i]), i))[:a.losses]:
        m = missed[sid]
        classes = ",".join(sorted({c for _, c, _ in m}))
        mine = sorted(((tp / k, fam, tp, k) for (i, fam), (tp, k) in prec.items() if i == sid), reverse=True)
        best = f"{mine[0][1]} {pct(mine[0][2], mine[0][3])} ({mine[0][2]}/{mine[0][3]})" if mine else "-"
        eg = ", ".join(f"{s[2]}:{s[3]}" for s, _, _ in m[:3])
        lines.append(f"{name} loss: {sid} missed {len(m)}/{total[sid]} ({classes}; no result "
                     f"{sum(st == 'no-result' for _, _, st in m)}, dropped {sum(st == 'dropped' for _, _, st in m)}; "
                     f"best {best}) e.g. {eg}")
    # C111 (7)(d): each id with a deciding site only the overlay admits, with its first
    # site, for slice-12.md's reading; and every in-scope overlay result's credit
    only_ids = collections.defaultdict(list)
    for i in only:
        only_ids[o.sites[i][0]].append(o.sites[i])
    lines += [f"{name} overlay-only id: {sid} {len(s)} e.g. {s[0][2]}:{s[0][3]}" for sid, s in sorted(only_ids.items())]
    (out / f"{name}.overlay.tsv").write_text(
        "".join(f"{r[0]}\t{r[1]}\t{r[2]}\t{r[3]}\t{r[4]}\t{r[5]}\tcredited\t-\n" for r in sorted(credited))
        + "".join(f"{r[0]}\t{r[1]}\t{r[2]}\t{r[3]}\t{r[4]}\t{r[5]}\t{'other id' if ids else 'no site'}\t"
                  f"{','.join(ids) or '-'}\n" for r, ids in uncredited))
    # C109 (C111 (4)): the map-alone ceiling is printed and no longer decides. A
    # precision of `n/a (0/0)` passes the bar only for an overlay with no rule (a
    # corpus with no fact); an overlay with rules and no result fails it (C120 (4))
    precise = (100 * len(credited) >= PRECISION_PERCENT * len(olay.results) if olay.results
               else olay.rules == 0)
    ok = bool(dec) and 100 * hit_o >= GO_PERCENT * len(dec) and not outside and precise
    refused = {key[r][0]: f"the engine refused its {name} rule: {why}" for r, why in sorted(engine_refused.items())}
    for sid, why in olay.refused.items():
        refused.setdefault(sid, f"the engine refused its {name} overlay rule: {why}")
    return lines, ok, refused


# ── C66: rule-test time per role ─────────────────────────────────────────────

def rule_tests(out, env):
    roles = sorted((ROOT / "rules/javascript").glob("poi-*.yaml"))
    if not roles:
        raise Refused("rules/javascript: no role file to time")
    lines = []
    for rule in roles:
        role = rule.stem
        tree = out / "rule-tests" / role
        shutil.rmtree(tree, ignore_errors=True)
        (tree / "tools").mkdir(parents=True)
        for t in ("test-rules.sh", "_common.sh", "limit.py"):
            (tree / "tools" / t).symlink_to(ROOT / "tools" / t)
        (tree / "rules/javascript").mkdir(parents=True)
        shutil.copyfile(rule, tree / "rules/javascript" / rule.name)
        gen = ROOT / "tests/javascript/generated" / role
        shutil.copytree(gen, tree / "tests/javascript/generated" / role)
        fixtures = sorted(gen.iterdir())
        for hand in sorted((ROOT / "tests/javascript").glob(f"{role}.*")):
            shutil.copyfile(hand, tree / "tests/javascript" / hand.name)
            fixtures.append(hand)
        extra = {"RULE_TEST_SECONDS": os.environ["RULE_TEST_SECONDS"]} if os.environ.get("RULE_TEST_SECONDS") else {}
        t0 = time.time()
        p = subprocess.run(["bash", str(tree / "tools/test-rules.sh")], cwd=ROOT, env=env.for_tools(**extra),
                           capture_output=True, text=True)
        dt = time.time() - t0
        m = re.search(r"--- passed=(\d+) failed=(\d+)", p.stdout)
        if p.returncode == 2 or not m:
            raise Refused(f"{role}: test-rules.sh tested nothing: {p.stdout[-500:]}{p.stderr[-500:]}")
        (out / f"rule-test-{role}.txt").write_text(p.stdout + p.stderr)
        entries = len(re.findall(r"^- id: ", rule.read_text(), re.M))
        lines.append(f"rule-test {role}: {dt:.2f} s, passed {m[1]}, failed {m[2]}")
        lines.append(f"rule-test {role} size: {entries} rules, {len(fixtures)} fixture files")
    return lines


# ── main ─────────────────────────────────────────────────────────────────────

def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("--corpora", nargs="+")
    ap.add_argument("--built-ins-only", action="store_true",
                    help="only write <out>/built-in-ids.txt (C102), and print its count")
    ap.add_argument("--surface", required=True, type=pathlib.Path)
    ap.add_argument("--out", required=True, type=pathlib.Path)
    ap.add_argument("--config", type=pathlib.Path, default=ROOT / "corpus.yaml")
    ap.add_argument("--corpus-dir", type=pathlib.Path, default=ROOT / "corpus")
    ap.add_argument("--deps-dir", type=pathlib.Path, default=ROOT / ".js-deps")
    ap.add_argument("--paths-dir", type=pathlib.Path, default=ROOT / "tools/oracle/javascript/paths")
    ap.add_argument("--tool", type=pathlib.Path, default=ROOT / "tools/oracle/javascript")
    ap.add_argument("--chunk", type=int, default=3000, help="rules per engine scan")
    ap.add_argument("--losses", type=int, default=15, help="ids listed per corpus as `loss:`")
    ap.add_argument("--oracle-seconds", type=int, default=1800)
    ap.add_argument("--scan-seconds", type=int, default=5400)
    ap.add_argument("--no-rule-test-timing", action="store_true",
                    help="test only (C144): skip the per-role rule-test timing; the verdict does not read it")
    a = ap.parse_args(argv)
    if a.built_ins_only == bool(a.corpora):
        ap.error("give exactly one of --corpora and --built-ins-only")
    for f in ("surface", "config", "corpus_dir", "deps_dir", "paths_dir", "tool"):
        setattr(a, f, (ROOT / getattr(a, f)).resolve())
    if a.corpora and len(set(a.corpora)) != len(a.corpora):
        raise Refused("--corpora names a corpus twice")
    out = (ROOT / a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    home = out / "home"
    shutil.rmtree(home, ignore_errors=True)
    home.mkdir()
    env = Env(home)
    t0 = time.time()
    surface = load_surface(a.surface)
    if not surface:
        raise Refused(f"{a.surface}: no ids")
    if a.built_ins_only:
        print(f"built-in ids: {len(built_in_ids(a, surface, out, env))}")
        return 0
    env.resolve_engine()
    idx = SplitIndex(surface)
    idx.bind_entries([])
    built_ins = built_in_ids(a, surface, out, env)
    ok_ids, branches, noform, generator_defects, every_rule = every_id(idx)
    defects = dict(generator_defects)           # id -> why: one count per id
    report = [f"generated: {ok_ids} of {len(surface)} surface ids, {branches} branches (read and write forms); "
              f"no form (C79): {len(noform)} ids; {time.time() - t0:.1f} s"]
    for sid, why in engine_parse(a, every_rule, out, env).items():
        defects.setdefault(sid, f"the engine refused its rule: {why}")
    verdict = []
    for name in a.corpora:
        log(f"== {name}")
        lines, ok, engine_refused = measure(a, name, idx, built_ins, out, env)
        report += lines
        for sid, why in engine_refused.items():
            defects.setdefault(sid, why)
        if not ok:
            verdict.append(name)
    if a.no_rule_test_timing:
        report.append("rule-test timing: skipped (C144)")
    else:
        report += rule_tests(out, env)
    report.append(f"built-in ids: {len(built_ins)}")
    report.append(f"shape defects: {len(defects)}")
    report += [f"shape defect: {i}: {e}" for i, e in sorted(defects.items())]
    report.append("GO" if not verdict and not defects else "STOP")
    print("\n".join(report))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (Refused, OSError, ValueError, KeyError) as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(1)
