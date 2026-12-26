#!/usr/bin/env python3
"""
Slice 8 re-measure (C60, T38): recall over the MAPPED entries of
entry-set-1.yaml, engine-measured per entry with hand rules in the C33/C62
shapes, on pip and borg, scored against the fixed oracle. Evidence only.

    .venv-oracle/bin/python docs/plans/python-map/evidence/remeasure.py
"""
import collections, json, os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, HERE)
# slice 5's engine/oracle plumbing, reused as-is (C53 evidence script)
from feasibility import (CORPORA, PLATFORMS, SCAN_FLAGS, ENGINE, VENV_PY, CORPUS_PY,  # noqa: E402
                         limited, run_oracle, merge, rule_name)

PROBES = os.path.join(HERE, "remeasure-probes")
FIXTURE = os.path.join(PROBES, "fixture")
ENTRY_SET = os.path.join(HERE, "entry-set-1.yaml")
SURFACE = os.path.join(REPO, "coverage", "python-api-surface.txt")
SCRATCH = os.path.join(REPO, "scan-results", "remeasure")
SCAN_SECONDS = 1800
MEMBER_KINDS = ("method", "attribute", "property")
WRITE_ROLES = ("config", "sink")                     # 03-program-design.md lang/python.py
RULE_BATCH = 40                                      # entries per generated rule file
CHUNK = 60                                           # branches per rule (engine timeout)

problems = []
STATS = collections.Counter()                        # constructors of another kind (skipped)


def note(msg):
    problems.append(msg)
    print(f"CHECK FAILED: {msg}")


def covers(pts, site):
    """recall.py's line-span rule: same file and start <= line <= end"""
    return any(p[0] == site[0] and p[1] <= site[1] <= p[2] for p in pts)


def entry_points(points, api, mode, pruned):
    """the points of one entry's rule for one mode: every branch, minus `import` when pruned"""
    return [p for (a, m, br), ps in points.items() if a == api and m == mode
            and not (br == "import" and api in pruned) for p in ps]


def score(labels, rows, points, groups, pruned):
    """labels: [(api, role, forms, mode)]; rows: {(id, form): {(file, line)}};
    points: {(api, mode, branch): [(file, start, end)]}; groups: recall.py's name
    groups (a point of any member covers a site of any other).
    -> [(api, role, want, covered, missed)]"""
    out = []
    for api, role, forms, mode in labels:
        want = set().union(*(rows.get((api, f), set()) for f in forms))
        pts = [p for a in groups.get(api, {api}) for p in entry_points(points, a, mode, pruned)]
        covered = {s for s in want if covers(pts, s)}
        out.append((api, role, want, covered, want - covered))
    return out


def selftest_score():
    """hand-computed (not by the function): see the comments per label"""
    rows = {("m.f", "call"): {("a.py", 1), ("a.py", 5)},
            ("m.f", "ref"): {("a.py", 7)},                 # a value use: not a call site
            ("m.C.x", "ref"): {("a.py", 3)},
            ("m.C.x", "write"): {("a.py", 4)},
            ("m.B.t", "call"): {("b.py", 2)}}
    labels = [("m.f", "sink", {"call"}, "call"),
              ("m.C.x", "source", {"ref"}, "read"),
              ("m.C.x", "sink", {"write"}, "write"),
              ("m.B.t", "sink", {"call"}, "call")]
    points = {("m.f", "call", "main"): [("a.py", 1, 1), ("a.py", 4, 6), ("b.py", 5, 5)],
              ("m.C.x", "read", "import"): [("a.py", 3, 3), ("a.py", 9, 9)],
              ("m.A.t", "call", "main"): [("b.py", 2, 2)]}
    groups = {"m.A.t": {"m.A.t", "m.B.t"}, "m.B.t": {"m.A.t", "m.B.t"}}
    # m.f 2/2 (line 5 inside span 4-6), m.C.x source 1/1 (import point), m.C.x sink 0/1,
    # m.B.t 1/1 (a group member's point) -> 4/5; with m.C.x's import pruned -> 3/5
    got = score(labels, rows, points, groups, set())
    tot = (sum(len(c) for *_, c, _m in got), sum(len(w) for *_, w, _c, _m in got))
    if tot != (4, 5):
        note(f"selftest score: expected (4, 5), got {tot}")
    got = score(labels, rows, points, groups, {"m.C.x"})
    tot = (sum(len(c) for *_, c, _m in got), sum(len(w) for *_, w, _c, _m in got))
    if tot != (3, 5):
        note(f"selftest score (m.C.x import pruned): expected (3, 5), got {tot}")
    print(f"selftest score: {'ok' if not problems else 'FAILED'}")


PRECISION_FLOOR, MIN_POINTS = 0.90, 10


def c48(labels, rows, points, groups, branch="import"):
    """one corpus -> {api: (import points, correct, below the floor)} for every entry
    whose import branch produced points. A point is correct when a site of the
    entry (or of its name group, as recall.py judges an over-match) with one of
    the label's forms lies in its line span. An entry with two modes (read and
    write labels) sums its import rules."""
    forms_of = collections.defaultdict(set)
    for api, _role, forms, mode in labels:
        forms_of[(api, mode)] |= forms
    out = {}
    for (api, mode), forms in sorted(forms_of.items()):
        pts = sorted(set(points.get((api, mode, branch), ())))
        if not pts:
            continue
        sites = set().union(*(rows.get((a, f), set()) for a in groups.get(api, {api}) for f in forms))
        ok = sum(1 for p in pts if any(p[0] == f and p[1] <= ln <= p[2] for f, ln in sites))
        n0, ok0, _ = out.get(api, (0, 0, False))
        out[api] = (n0 + len(pts), ok0 + ok, False)
    return {a: (n, ok, n >= MIN_POINTS and ok / n < PRECISION_FLOOR) for a, (n, ok, _) in out.items()}


def selftest_c48():
    """hand-computed: e.x has 12 import points, 10 on its sites -> 83.3% < 90% with >= 10
    points -> pruned; e.y has 9 import points, 0 correct -> fewer than 10, kept;
    e.z has 10 points, 9 correct -> 90.0%, kept (the floor is >= 90%)"""
    rows = {("e.x", "ref"): {("a.py", n) for n in range(1, 11)},
            ("e.x", "write"): {("a.py", 11)},              # a write is not a read site
            ("e.z", "call"): {("c.py", n) for n in range(1, 10)}}
    labels = [("e.x", "source", {"ref"}, "read"), ("e.y", "sink", {"call"}, "call"),
              ("e.z", "sink", {"call"}, "call")]
    points = {("e.x", "read", "import"): [("a.py", n, n) for n in range(1, 13)],
              ("e.y", "call", "import"): [("b.py", n, n) for n in range(1, 10)],
              ("e.z", "call", "import"): [("c.py", n, n) for n in range(1, 11)],
              ("e.z", "call", "main"): [("c.py", 50, 50)]}  # not an import point
    got = c48(labels, rows, points, {})
    want = {"e.x": (12, 10, True), "e.y": (9, 0, False), "e.z": (10, 9, False)}
    if got != want:
        note(f"selftest c48: expected {want}, got {got}")
    print(f"selftest c48: {'ok' if not problems else 'FAILED'}")


# ---------------------------------------------------------------- inputs

def public(iid):
    """no dotted segment is private (`_x`); dunders are public"""
    return not any(s.startswith("_") and not s.endswith("__") for s in iid.split("."))


class Surface:
    """coverage/python-api-surface.txt: kind and detail (aliases=, bases=,
    returns=, type=) per id; the Index.subclasses / ctors / typed_holders
    derivations of 03-program-design.md (C43, C44, C62(4))"""

    def __init__(self, path=SURFACE):
        self.kind, self.detail, self.modules = {}, {}, set()
        for line in open(path, encoding="utf-8"):
            if line.startswith("# package"):
                self.modules.add(line.split()[2])
                continue
            if line.startswith("#") or not line.strip():
                continue
            iid, kind, _since, _excl, detail = line.rstrip("\n").split("\t")
            self.kind[iid] = kind
            self.detail[iid] = {k: [x for x in v.split(",") if x]
                                for k, v in (kv.split("=", 1) for kv in detail.split(";") if "=" in kv)}
        self.children, self.returners, self.holders = (collections.defaultdict(set) for _ in range(3))
        for iid, d in self.detail.items():
            for b in d.get("bases", ()):
                self.children[b].add(iid)
            for r in d.get("returns", ()):
                self.returners[r].add(iid)
            for t in d.get("type", ()):
                self.holders[t].add(iid)

    def module_of(self, iid):
        parts = iid.split(".")
        for k in range(len(parts), 0, -1):
            if ".".join(parts[:k]) in self.modules:
                return ".".join(parts[:k])
        return None

    def spellings(self, iid):
        return [iid] + [a for a in self.detail.get(iid, {}).get("aliases", ()) if a != iid]

    def subclasses(self, t):
        """t and every public (transitive) subclass of t"""
        seen, todo = {t}, [t]
        while todo:
            for c in self.children[todo.pop()] - seen:
                seen.add(c)
                todo.append(c)
        return sorted(c for c in seen if c == t or public(c))

    def ctors(self, t):
        """C44: every function, class or method whose returns= names t or a public
        subclass of t, plus those classes themselves"""
        subs = self.subclasses(t)
        return sorted(set(subs) | {r for s in subs for r in self.returners[s]})

    def typed_holders(self, t):
        """C62(4): public module variables, attributes and properties whose type= names t or a subclass"""
        return sorted({h for s in self.subclasses(t) for h in self.holders[s]
                       if public(h) and self.kind.get(h) in ("variable", "attribute", "property")})

    def guards(self, t):
        """the import guard modules of a member of t: t's module plus its public subclasses' modules"""
        return sorted({m for s in self.subclasses(t) if (m := self.module_of(s))})


def load_entries():
    """entry-set-1.yaml through the repo .venv's PyYAML (.venv-oracle has none)"""
    p = subprocess.run([VENV_PY, "-c", "import json, sys, yaml; json.dump(yaml.safe_load(open(sys.argv[1])), sys.stdout)",
                        ENTRY_SET], capture_output=True, text=True, check=True)
    doc = json.loads(p.stdout)
    return doc["entries"], doc["exclusions"]


def labels_of(ent):
    return ent["roles"] if "roles" in ent else [{"role": ent["role"], "facet": ent.get("facet")}]


def write_yaml(path, rules):
    """JSON is YAML: the generated rule files are JSON documents"""
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("# GENERATED by remeasure.py (slice 8 evidence; not product rules)\n")
        json.dump({"rules": rules}, fh, indent=1)
        fh.write("\n")


def scan(configs, targets, out_json, fresh):
    """one engine run, explicit file arguments (argv list, no shell), under limit.py"""
    if fresh or not os.path.exists(out_json):
        cmd = [ENGINE, "scan"] + SCAN_FLAGS + [x for c in configs for x in ("--config", c)] + targets
        with open(out_json, "w", encoding="utf-8") as fh:
            p = limited(SCAN_SECONDS, cmd, stdout=fh, stderr=subprocess.PIPE, text=True, cwd=REPO)
        if p.returncode not in (0, 1):
            os.remove(out_json)
            sys.exit(f"engine failed ({p.returncode}): {p.stderr.strip()[-2000:]}")
    doc = json.load(open(out_json, encoding="utf-8"))
    scanned = set(doc["paths"]["scanned"])
    missing = [t for t in targets if t not in scanned]
    if missing:
        note(f"{out_json}: {len(missing)} of {len(targets)} targets not in paths.scanned, e.g. {missing[:3]}")
    if doc.get("errors"):
        note(f"{out_json}: engine errors: {[e.get('message', '')[:300] for e in doc['errors'][:3]]}")
    return doc


# ---------------------------------------------------------------- rules (C33, C43, C44, C62)

def mode_of(kind, role):
    if kind in ("function", "class", "method"):
        return "call"
    return "write" if role in WRITE_ROLES else "read"


def expr(recv, m, mode):
    return {"call": f"{recv}.{m}(...)", "read": f"{recv}.{m}", "write": f"{recv}.{m} = $V"}[mode]


def inside(text):
    return {"pattern-inside": text}


def import_guard(mods):
    """probe-3 addendum: one `import G ...` per guard module covers every import spelling"""
    alts = [inside(f"import {g}\n...") for g in sorted(mods)]
    return alts[0] if len(alts) == 1 else {"pattern-either": alts}


def bare_builtin(core, name):
    """C62(1): a bare builtin alias `N` as two branches, inside `class $K:` with only
    the `from $M import N` exclusion; outside any class with that plus `def N`"""
    from_imp = {"pattern-not-inside": f"from $M import {name}\n..."}
    return [{"patterns": [inside("class $K:\n    ...")] + core + [from_imp]},
            {"patterns": core + [{"pattern-not-inside": "class $K:\n    ..."}, from_imp,
                                 {"pattern-not-inside": f"def {name}(...):\n    ...\n..."}]}]


def spelled_calls(surf, iid, wrap):
    """one branch list per spelling of a function/class id; wrap(sp) -> core clauses"""
    out = []
    for sp in surf.spellings(iid):
        core = wrap(sp)
        out += bare_builtin(core, sp) if "." not in sp else [core[0] if len(core) == 1 else {"patterns": core}]
    return out


def ctor_branches(surf, t, m, mode, stats):
    """C44: `$X.m` inside `$X = C(...)` / `with C(...) as $X:`, plus the chained
    `C(...).m`; a method constructor is `$R.n(...)` and carries its module's guard"""
    out, qual, by_guard = [], [], collections.defaultdict(list)
    for c in surf.ctors(t):
        k = surf.kind.get(c)
        if k == "method":
            n = c.rpartition(".")[2]
            by_guard[surf.module_of(c)].append(n)
        elif k in ("function", "class"):
            for sp in surf.spellings(c):
                ins = [inside(f"$X = {sp}(...)\n..."), inside(f"with {sp}(...) as $X:\n    ...")]
                if "." in sp:
                    qual += ins
                    out.append({"pattern": expr(f"{sp}(...)", m, mode)})
                else:
                    out += bare_builtin([{"pattern": expr("$X", m, mode)}, {"pattern-either": ins}], sp)
                    out += bare_builtin([{"pattern": expr(f"{sp}(...)", m, mode)}], sp)
        else:
            stats["ctor-other-kind"] += 1
    if qual:
        out.insert(0, {"patterns": [{"pattern": expr("$X", m, mode)}, {"pattern-either": qual}]})
    for g, names in sorted(by_guard.items()):
        ins = [x for n in sorted(set(names)) for x in (inside(f"$X = $R.{n}(...)\n..."),
                                                       inside(f"with $R.{n}(...) as $X:\n    ..."))]
        out.append({"patterns": [{"pattern": expr("$X", m, mode)}, {"pattern-either": ins}, import_guard([g])]})
        out.append({"patterns": [{"pattern-either": [{"pattern": expr(f"$R.{n}(...)", m, mode)}
                                                     for n in sorted(set(names))]}, import_guard([g])]})
    return out


def short(t):
    """C62(2): a builtins owner is written by its short name"""
    return t[len("builtins."):] if t.startswith("builtins.") else t


def member_branches(surf, api, mode, stats):
    t, _, m = api.rpartition(".")
    out = ctor_branches(surf, t, m, mode, stats)
    out += [{"patterns": [{"pattern": expr("$X", m, mode)},
                          {"metavariable-type": {"metavariable": "$X", "type": short(s)}}]}
            for s in surf.subclasses(t)]                                     # typed
    out += [{"pattern": expr(sp, m, mode)} for h in surf.typed_holders(t) for sp in surf.spellings(h)]  # C62(4) M.v.m
    out += [{"pattern": expr(sp, m, mode)} for sp in surf.spellings(t)]     # C62(4) M.T.m
    if t in ("builtins.str", "builtins.bytes"):
        out.append({"pattern": expr('"..."', m, mode)})                      # C62(3)
    return out


def not_assigned(branches, m):
    """03-program-design.md lang/python.py: an attribute READ is not the same
    attribute ASSIGNED (Go's lang/go.py not_assigned): exclude the assignment,
    then restore reads on its right-hand side"""
    either = branches[0] if len(branches) == 1 else {"pattern-either": branches}
    return {"pattern-either": [
        {"patterns": [either, {"pattern-not-inside": f"$GX.{m} = $GV"}]},
        {"patterns": [{"pattern": f"$GY.{m} = $GR"},
                      {"metavariable-pattern": {"metavariable": "$GR", **either}},
                      {"focus-metavariable": "$GR"}]}]}


def entry_modes(ent, surf):
    kind = surf.kind[ent["api"]]
    return sorted({mode_of(kind, lab["role"]) for lab in labels_of(ent)})


def build_rules(entries, surf):
    """-> (rules, {rule id: (api, mode, branch)}), one rule per (entry, mode, branch);
    branch `main` holds every shape but `import`"""
    rules, meta, stats = [], {}, STATS
    for idx, ent in enumerate(entries):
        api, kind = ent["api"], surf.kind[ent["api"]]
        for mode in entry_modes(ent, surf):
            groups = {}
            if kind in ("function", "class"):
                groups["main"] = spelled_calls(surf, api, lambda sp: [{"pattern": f"{sp}(...)"}])
            elif kind in ("variable", "alias"):
                groups["main"] = [{"pattern": sp if mode == "read" else f"{sp} = $V"} for sp in surf.spellings(api)]
            elif kind in MEMBER_KINDS:
                t, _, m = api.rpartition(".")
                groups["main"] = member_branches(surf, api, mode, stats)
                if "import" in ent.get("via", ()):
                    groups["import"] = [{"patterns": [{"pattern": expr("$X", m, mode)}]}]
            else:
                raise ValueError(f"{api}: kind {kind}")
            for branch, alts in groups.items():
                # a rule's pattern-either split across several rule ids of the same
                # (entry, mode, branch): the same union, but no single rule is big
                # enough to hit the engine's per-rule timeout (builtins.str.format)
                for k in range(0, len(alts), CHUNK):
                    part = alts[k:k + CHUNK]
                    body = part[0] if len(part) == 1 else {"pattern-either": part}
                    if kind in MEMBER_KINDS and kind != "method" and mode == "read":
                        body = not_assigned([body], m)
                    if branch == "import":
                        body = {"patterns": [body, import_guard(surf.guards(t))]}
                    rid = f"e{idx}{mode[0]}{branch[0]}{k // CHUNK}"
                    rules.append({"id": rid, "languages": ["python"], "severity": "INFO", "message": api, **body})
                    meta[rid] = (api, mode, branch)
    return rules, meta


EXPECT = re.compile(r"# EXPECT (\S+) (call|read|write) (main|import) (MATCH|NO-MATCH)\s*$")


def fixture_check(surf, entries, scratch):
    """every `# EXPECT` line of remeasure-probes/fixture/ against the generated rules"""
    files = sorted(f for f in os.listdir(FIXTURE) if f.endswith(".py"))
    want = []
    for f in files:
        for n, text in enumerate(open(os.path.join(FIXTURE, f), encoding="utf-8"), 1):
            m = EXPECT.search(text)
            if m:
                want.append((f, n) + m.groups())
    apis = {w[2] for w in want}
    rules, meta = build_rules([e for e in entries if e["api"] in apis], surf)
    path = os.path.join(PROBES, "fixture-rules.yaml")
    write_yaml(path, rules)
    rel = os.path.relpath(FIXTURE, REPO)
    doc = scan([path], [os.path.join(rel, f) for f in files], os.path.join(scratch, "fixture.scan.json"), True)
    hits = {(os.path.basename(r["path"]), r["start"]["line"]) + meta[rule_name(r["check_id"])]
            for r in doc["results"]}
    bad = 0
    for f, n, api, mode, branch, expect in want:
        got = "MATCH" if (f, n, api, mode, branch) in hits else "NO-MATCH"
        if got != expect:
            bad += 1
            note(f"fixture {f}:{n} {api} {mode} {branch}: expected {expect}, got {got}")
    print(f"fixture: {len(want) - bad}/{len(want)} EXPECT lines hold")
    return want


# ---------------------------------------------------------------- corpora

def corpus_data(c, fresh):
    """the fixed oracle (slice 6) on one corpus, three platforms merged with LC_ALL=C sort -u"""
    p = subprocess.run([VENV_PY, CORPUS_PY, "verify", c], cwd=REPO, capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit(f"corpus.py verify {c} failed: {p.stderr.strip()}")
    listf, refused = os.path.join(SCRATCH, f"{c}.files"), os.path.join(SCRATCH, f"{c}.refused")
    with open(listf, "w") as fh:
        subprocess.run([VENV_PY, CORPUS_PY, "files", c, "--refused", refused], cwd=REPO, stdout=fh, check=True)
    files = [x.rstrip("\n") for x in open(listf) if x.strip()]
    if not files:
        sys.exit(f"{c}: corpus.py files listed nothing")
    tsvs, ftsvs = [], []
    for plat in PLATFORMS:
        t, ft = os.path.join(SCRATCH, f"{c}.{plat}.tsv"), os.path.join(SCRATCH, f"{c}.{plat}.forms.tsv")
        if fresh or not (os.path.exists(t) and os.path.exists(ft)):
            run_oracle(os.path.join(REPO, "corpus", c), listf, plat, t, ft)
        tsvs.append(t)
        ftsvs.append(ft)
    mt, mft = os.path.join(SCRATCH, f"{c}.merged.tsv"), os.path.join(SCRATCH, f"{c}.merged.forms.tsv")
    merge(tsvs, mt)
    merge(ftsvs, mft)
    rows, checked, counts = collections.defaultdict(set), set(), collections.Counter()
    for n, line in enumerate(open(mt, encoding="utf-8"), 1):
        a = line.rstrip("\n").split("\t")
        if a[0] == "#file":
            checked.add(a[2])
        elif a[0] == "#count":
            counts[a[1]] += 1
        elif a[0].startswith("#"):
            continue                                   # call edges, facts: not sites (recall.py)
        elif len(a) == 4 and a[3].isdigit():
            rows[(a[0], a[1])].add((a[2], int(a[3])))
        else:
            sys.exit(f"{mt}:{n}: malformed oracle line")
    rforms = collections.defaultdict(set)
    for line in open(mft, encoding="utf-8"):
        a = line.rstrip("\n").split("\t")
        if len(a) == 5 and a[0] != "-":
            rforms[(a[0], a[2], int(a[3]))].add(a[1])
    if not rows:
        sys.exit(f"{c}: the oracle produced no id rows")
    return dict(files=files, rows=rows, checked=checked, counts=counts, rforms=rforms)


def name_groups(entries, surf):
    """recall.py / common.py name_groups for Python: `via: import` members sharing
    (owner module, member, role, facet); a point of any covers a site of any other"""
    g = collections.defaultdict(set)
    for ent in entries:
        api = ent["api"]
        if "import" in ent.get("via", ()) and surf.kind[api] in MEMBER_KINDS:
            t, _, m = api.rpartition(".")
            for lab in labels_of(ent):
                g[(surf.module_of(t), m, lab["role"], lab.get("facet"))].add(api)
    out = {}
    for members in g.values():
        if len(members) > 1:
            for a in members:
                out.setdefault(a, set()).update(members)
    return out


def labels_for(entries, surf):
    """[(api, role, forms, mode)] with 03-program-design.md's Python forms_for"""
    out = []
    for ent in entries:
        kind = surf.kind[ent["api"]]
        for lab in labels_of(ent):
            mode = mode_of(kind, lab["role"])
            out.append((ent["api"], lab["role"], {"call": {"call"}, "read": {"ref"}, "write": {"write"}}[mode], mode))
    return out


def pct(a, b):
    return 100.0 * a / b if b else 0.0


def totals(scored):
    return sum(len(c) for _a, _r, _w, c, _m in scored), sum(len(w) for _a, _r, w, _c, _m in scored)


def src(c, f, ln):
    try:
        return open(os.path.join(REPO, "corpus", c, f), encoding="utf-8", errors="replace").read().splitlines()[ln - 1].strip()
    except (OSError, IndexError):
        return "?"


def write_tables(res, entries, surf, pruned, out):
    """the per-entry table, the member shortfall list and the hand-read candidates, as markdown"""
    L = ["| entry | kind | " + " | ".join(f"{c} rows | {c} matched | {c} recall" for c in CORPORA) + " | missed |",
         "|---|---|" + "---:|" * (3 * len(CORPORA) + 1)]
    agg = {}
    for c, d in res.items():
        for a, _r, w, cv, _m in d["final"]:
            x = agg.setdefault(a, {k: [0, 0] for k in CORPORA})
            x[c][0] += len(w)
            x[c][1] += len(cv)
    order = sorted(agg, key=lambda a: (-sum(v[0] - v[1] for v in agg[a].values()), a))
    for a in order:
        cells = [f"{agg[a][c][0]} | {agg[a][c][1]} | {(f'{pct(agg[a][c][1], agg[a][c][0]):.0f}%' if agg[a][c][0] else '-')}"
                 for c in CORPORA]
        L.append(f"| `{a}`{' (C48 pruned)' if a in pruned else ''} | {surf.kind[a]} | " + " | ".join(cells)
                 + f" | {sum(v[0] - v[1] for v in agg[a].values())} |")
    L += ["", "MEMBER SHORTFALL", "",
          "| member entry | " + " | ".join(f"{c} missed/rows" for c in CORPORA) + " | receiver forms of the missed sites (oracle --receiver-forms) |",
          "|---|" + "---:|" * len(CORPORA) + "---|"]
    for a in order:
        if surf.kind[a] not in MEMBER_KINDS or not sum(v[0] - v[1] for v in agg[a].values()):
            continue
        forms = collections.Counter()
        for c, d in res.items():
            for a2, _r, _w, _cv, miss in d["final"]:
                if a2 == a:
                    for f, ln in miss:
                        forms.update(d["rforms"].get((a, f, ln), {"(none)"}))
        L.append(f"| `{a}` | " + " | ".join(f"{agg[a][c][0] - agg[a][c][1]}/{agg[a][c][0]}" for c in CORPORA)
                 + " | " + ", ".join(f"{k} {v}" for k, v in forms.most_common()) + " |")
    L += ["", "C48 ALL VIA-IMPORT ENTRIES", "",
          "| entry | " + " | ".join(f"{c} import points | {c} correct" for c in CORPORA) + " | floor applies |",
          "|---|" + "---:|" * (2 * len(CORPORA)) + "---|"]
    for ent in entries:
        a = ent["api"]
        if "import" not in ent.get("via", ()) or surf.kind[a] not in MEMBER_KINDS:
            continue
        cells = [res[c]["c48"].get(a, (0, 0, False)) for c in CORPORA]
        applies = any(n >= MIN_POINTS for n, _ok, _l in cells)
        L.append(f"| `{a}` | " + " | ".join(f"{n} | {ok}" for n, ok, _l in cells) + " | "
                 + (("FAIL, pruned" if a in pruned else "pass") if applies else "no (< 10 points on both)") + " |")
    L += ["", "TOP MISSED PER CORPUS", ""]
    for c in CORPORA:
        top = sorted(agg, key=lambda a: (-(agg[a][c][0] - agg[a][c][1]), a))[:10]
        L.append(f"- {c}: " + "; ".join(f"`{a}` {agg[a][c][0] - agg[a][c][1]}/{agg[a][c][0]}" for a in top))
    L += ["", "CANDIDATES (first missed and first matched site per entry)", ""]
    for c, d in res.items():
        seen_m, seen_h = set(), set()
        for a, _r, w, cv, miss in sorted(d["final"], key=lambda x: -len(x[4])):
            if miss and a not in seen_m:
                seen_m.add(a)
                f, ln = sorted(miss)[0]
                L.append(f"MISS {c} {a} {f}:{ln} [{','.join(sorted(d['rforms'].get((a, f, ln), ())))}] {src(c, f, ln)}")
        for a, _r, w, cv, miss in d["final"]:
            if cv and a not in seen_h:
                seen_h.add(a)
                f, ln = sorted(cv)[len(cv) // 2]
                br = sorted({b for (a2, _mo, b), ps in d["points"].items() if a2 == a
                             and not (b == "import" and a in pruned) and any(p[0] == f and p[1] <= ln <= p[2] for p in ps)})
                L.append(f"HIT {c} {a} {f}:{ln} ({'/'.join(br)}) {src(c, f, ln)}")
    open(out, "w", encoding="utf-8").write("\n".join(L) + "\n")


def main():
    t0 = time.time()
    fresh = "--fresh" in sys.argv[1:]
    selftest_score()
    selftest_c48()
    surf = Surface()
    entries, exclusions = load_entries()
    if len(entries) != 242 or len(exclusions) != 850:
        note(f"entry-set-1.yaml: expected 242 entries / 850 exclusions, got {len(entries)} / {len(exclusions)}")
    os.makedirs(SCRATCH, exist_ok=True)
    fixture_check(surf, entries, SCRATCH)
    if problems:
        print(f"self-check failures: {len(problems)}; no corpus run")
        return 1

    # the rules: one per (entry, mode, branch), in batches
    for old in os.listdir(PROBES):
        if old.startswith("rules-") and old.endswith(".yaml"):
            os.remove(os.path.join(PROBES, old))
    rules, meta = build_rules(entries, surf)
    paths = []
    by_entry = collections.defaultdict(list)
    for r in rules:
        by_entry[meta[r["id"]][0]].append(r)
    apis = [e["api"] for e in entries]
    for i in range(0, len(apis), RULE_BATCH):
        path = os.path.join(PROBES, f"rules-{i // RULE_BATCH + 1}.yaml")
        write_yaml(path, [r for a in apis[i:i + RULE_BATCH] for r in by_entry[a]])
        paths.append(path)
    shapes = collections.Counter(b for _a, _m, b in meta.values())
    print(f"rules: {len(rules)} ({dict(shapes)}) for {len(entries)} entries in {len(paths)} files; "
          f"constructors of another kind skipped: {STATS['ctor-other-kind']}")

    labels = labels_for(entries, surf)
    member_labels = [l for l in labels if surf.kind[l[0]] in MEMBER_KINDS]
    groups = name_groups(entries, surf)
    mapped = {e["api"] for e in entries}
    excluded = {x["match"] for x in exclusions}
    res = {}
    for c in CORPORA:
        d = corpus_data(c, fresh)
        targets = [f"corpus/{c}/{f}" for f in d["files"]]
        doc = scan(paths, targets, os.path.join(SCRATCH, f"{c}.scan.json"), fresh)
        points, root = collections.defaultdict(list), f"corpus/{c}/"
        for r in doc["results"]:
            f = r["path"][len(root):] if r["path"].startswith(root) else r["path"]
            if f in d["checked"]:
                points[meta[rule_name(r["check_id"])]].append((f, r["start"]["line"], r["end"]["line"]))
        if not points:
            note(f"{c}: the scan produced no points")
        id_rows = sum(len(v) for v in d["rows"].values())
        ids = {i for i, _f in d["rows"]}
        unclassified = sorted(ids - mapped - excluded)
        if unclassified:
            note(f"{c}: {len(unclassified)} oracle ids neither mapped nor excluded, e.g. {unclassified[:5]}")
        exc_rows = sum(len(v) for (i, _f), v in d["rows"].items() if i in excluded)
        d.update(points=points, c48=c48(labels, d["rows"], points, groups),
                 id_rows=id_rows, exc_rows=exc_rows, scanned=len(doc["paths"]["scanned"]))
        res[c] = d

    pruned = sorted({a for d in res.values() for a, (_n, _ok, low) in d["c48"].items() if low})
    for c, d in res.items():
        d["final"] = score(labels, d["rows"], d["points"], groups, set(pruned))
        d["members"] = score(member_labels, d["rows"], d["points"], groups, set(pruned))
        d["strict"] = score(labels, d["rows"], d["points"], {}, set(pruned))   # no name groups
        cov, want = totals(d["final"])
        mcov, mwant = totals(d["members"])
        print(f"{c} mapped={pct(cov, want):.1f}% members={pct(mcov, mwant):.1f}% "
              f"excluded-rows={d['exc_rows']} ({pct(d['exc_rows'], d['id_rows']):.1f}%)")
        fc, fw = totals(score(labels, d["rows"], d["points"], groups, set()))
        sc, sw = totals(d["strict"])
        dw = {(a, f, ln) for a, _r, w, _c, _m in d["final"] for f, ln in w}
        dc = {(a, f, ln) for a, _r, _w, cv, _m in d["final"] for f, ln in cv}
        scored = {(a, fm) for a, _r, forms, _mo in labels for fm in forms}
        unscored = collections.Counter(i for (i, fm), v in d["rows"].items() if i in mapped and (i, fm) not in scored
                                       for _ in v)
        print(f"  distinct sites (a two-label entry counted once): {len(dc)}/{len(dw)} ({pct(len(dc), len(dw)):.1f}%); "
              f"rows of mapped ids in a form no label scores: {sum(unscored.values())} "
              f"(top: {', '.join(f'{i} {n}' for i, n in unscored.most_common(6))})")
        extra = [(i, s) for (i, fm), v in d["rows"].items() if i in mapped and (i, fm) not in scored for s in v]
        ecov = sum(1 for i, site in extra if covers([p for (a, _mo, b), ps in d["points"].items() if a == i
                                                     and not (b == "import" and i in pruned) for p in ps], site))
        tref = [(i, st) for i, st in extra if i in ("builtins.str", "builtins.int", "builtins.float")]
        tcov = sum(1 for i, site in tref if covers([p for (a, _mo, b), ps in d["points"].items() if a == i
                                                    for p in ps], site))
        print(f"  sensitivity (information): with those rows also scored against the same points, "
              f"{cov + ecov}/{want + len(extra)} ({pct(cov + ecov, want + len(extra)):.1f}%); without the "
              f"{len(tref)} builtins str/int/float class references among them, "
              f"{cov + ecov - tcov}/{want + len(extra) - len(tref)} "
              f"({pct(cov + ecov - tcov, want + len(extra) - len(tref)):.1f}%)")
        mp = c48(labels, d["rows"], d["points"], groups, "main")
        mn, mok = sum(v[0] for v in mp.values()), sum(v[1] for v in mp.values())
        print(f"  main-branch points {mn}, on a site of their entry {mok} ({pct(mok, mn):.1f}%; information, not a criterion)")
        print(f"  detail: matched {cov}/{want} after C48 ({fc}/{fw} before); without name groups {sc}/{sw}; "
              f"members {mcov}/{mwant}; oracle id rows {d['id_rows']}; files {len(d['files'])} "
              f"(scanned {d['scanned']}, oracle-checked {len(d['checked'])}); #count {dict(sorted(d['counts'].items()))}")

    for d in res.values():
        d["full"] = score(labels, d["rows"], d["points"], groups, set())
    print("\nC48 (entries with >= 10 import points on a corpus). recall lost: for a FAIL entry, its own rows")
    print("matched before and not after pruning every FAIL entry (name groups make that more than the sum of")
    print("single prunings); for a pass entry, what pruning it alone would cost")
    print(f"  {'entry':52} " + " ".join(f"{c + ' pts':>9} {c + ' prec':>10}" for c in CORPORA) + "  floor  recall lost")
    c48_rows = []
    for a in sorted({a for d in res.values() for a, (n, _ok, _l) in d["c48"].items() if n >= MIN_POINTS}):
        cells, lost, low = [], [], a in pruned
        for c, d in res.items():
            n, ok, _low = d["c48"].get(a, (0, 0, False))
            cells.append(f"{n:9} {(f'{pct(ok, n):.1f}%' if n else '-'):>10}")
            before = sum(len(x[3]) for x in d["full"] if x[0] == a)
            after = sum(len(x[3]) for x in (d["final"] if low else score(
                [l for l in labels if l[0] == a], d["rows"], d["points"], groups, {a})) if x[0] == a)
            want = sum(len(x[2]) for x in d["full"] if x[0] == a)
            lost.append(f"{c} -{before - after}/{want}")
        c48_rows.append((a, low))
        print(f"  {a:52} " + " ".join(cells) + f"  {'FAIL' if low else 'pass':5}  "
              + ", ".join(lost) + ("" if low else " (if pruned)"))
    verdict = "GO" if all(pct(*totals(d["final"])) >= 90.0 for d in res.values()) else "STOP"
    json.dump({c: dict(final=[(a, r, sorted(w), sorted(cv), sorted(m)) for a, r, w, cv, m in d["final"]],
                       full=[(a, r, len(w), len(cv)) for a, r, w, cv, _m in d["full"]],
                       c48={a: list(v) for a, v in d["c48"].items()}, exc_rows=d["exc_rows"],
                       id_rows=d["id_rows"], rforms={f"{k[0]}\t{k[1]}\t{k[2]}": sorted(v) for k, v in d["rforms"].items()},
                       points={"\t".join(k): v for k, v in d["points"].items()})
               for c, d in res.items()} | {"pruned": pruned},
              open(os.path.join(SCRATCH, "summary.json"), "w"))
    write_tables(res, entries, surf, pruned, os.path.join(SCRATCH, "tables.md"))
    print(f"\nC48 pruned: {pruned or 'none'}")
    print(f"self-check failures: {len(problems)}; elapsed {time.time() - t0:.0f} s")
    print(f"Verdict: {verdict}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
