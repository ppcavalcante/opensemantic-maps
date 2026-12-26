#!/usr/bin/env python3
"""
Slice 5 feasibility (C20, C51, C53): can pattern rules reach >= 90% recall on
pip and borg? Evidence only; nothing in `make` runs this.

    .venv-oracle/bin/python docs/plans/python-map/evidence/feasibility.py [--fresh] [--scratch DIR]

Steps (04-slices.md, Slice 5; the slice-5 packet):
  0. self-test of the ceiling arithmetic on a hand-computed example
  1. T7: scan feasibility-probes/t7/ with feasibility-probes/t7-rules.yaml and
     record MATCH / NO-MATCH per `# T7 <label> <expect> <rule>` line; the
     oracle (--receiver-forms) is run on the same directory so each line's
     receiver form is the oracle's
  2. oracle on pip and borg, linux/win32/darwin, merged with LC_ALL=C sort -u;
     receiver-form shares per corpus
  3. the ctor+typed ceiling
  4. one name-plus-guard rule per member name of the guarded import-only rows,
     run over both corpora; precision per (name, corpus) against the oracle
  5. the +import ceiling and the verdict (C53(3)), computed on the rows
     recall.py would score (forms_for: call for function/class/method, ref for
     variable/alias/attribute/property); every ceiling is also printed over all
     oracle id rows ("straight") and with the oracle's f-string phantom rows
     removed. The verdict applies to C53(2)'s worst-case entry set (every
     member item), NOT to the product bar (01-product.md: mapped items only)
  6. sensitivity, information only, UPPER BOUNDS: builtins removed; unguarded
     builtins name rules; top unreached names; a security-module heuristic;
     option B (literal receivers); typed-shape annotation misses (via ast)

Cached in --scratch: oracle TSVs and scan JSONs (--fresh recomputes them).
A full run from an empty cache (--fresh) took 80-84 s on the author's machine
(10 cores; the six oracle runs dominate); a cached run about 8 s. The elapsed
time is printed at the end.
Exit 0 when every asserted T7 line and every self-check holds (whatever the
verdict); exit 1 otherwise.
"""
import argparse, ast, collections, json, os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
PROBES = os.path.join(HERE, "feasibility-probes")
T7_DIR = os.path.join(PROBES, "t7")
T7_RULES = os.path.join(PROBES, "t7-rules.yaml")
SURFACE = os.path.join(REPO, "coverage", "python-api-surface.txt")
VENV_PY = os.path.join(REPO, ".venv", "bin", "python")
ORACLE_PY = os.path.join(REPO, ".venv-oracle", "bin", "python")
LIMIT = os.path.join(REPO, "tools", "limit.py")
ORACLE = os.path.join(REPO, "tools", "oracle", "python", "oracle.py")
CORPUS_PY = os.path.join(REPO, "tools", "corpus.py")
ENGINE = os.environ.get("OPENGREP_BIN") or os.path.abspath(os.path.join(REPO, "..", "opengrep", "bin", "opengrep"))
DEFAULT_SCRATCH = os.path.join(os.environ["SCRATCH"], "feas") if os.environ.get("SCRATCH") else None
CORPORA = ("pip", "borg")
PLATFORMS = ("linux", "win32", "darwin")
SCAN_FLAGS = ["--json", "--taint-interfile", "--taint-interfile-depth=-1", "--dataflow-traces",
              "--output-enclosing-context"]
MEMBER_KINDS = ("method", "attribute", "property")
CT_FORMS = ("module", "construct", "local-ctor", "local-annotated", "parameter-annotated")
IMPORT_FORMS = ("return", "local-other", "attribute", "self", "parameter")
ALL_FORMS = CT_FORMS + IMPORT_FORMS + ("any",)
ANNOTATED = ("local-annotated", "parameter-annotated")
# 03-program-design.md tools/recall.py `forms_for` (Python kinds): the oracle form an entry is scored on
RECALL_FORMS = {"function": "call", "class": "call", "method": "call",
                "variable": "ref", "alias": "ref", "attribute": "ref", "property": "ref"}
# sensitivity (a): builtins module-level items kept (the ones a security map plausibly labels)
BUILTINS_KEEP = {"builtins." + n for n in ("open", "eval", "exec", "compile", "__import__", "input", "print")}
# module-level (non-member) rows are reached by the qualified pattern: these T7 lines must match
MODULE_LEVEL_LINES = ("L1", "L2", "L3", "L4", "L5", "L6", "L7", "X3-eval", "X4-os-path-join", "X5-asyncio-alias")
# which T7 lines stand for which receiver form under its approved shape
FORM_LINES = {
    "module": ("RF-module", "RF-module-classmethod"),
    "construct": ("L14", "L11", "X1-open-read", "X2-open-rb-read", "X6-method-ctor", "RF-construct"),
    "local-ctor": ("L8", "L9", "L12", "L17", "L18", "X6b-method-ctor-local", "RF-local-ctor"),
    "local-annotated": ("L16", "RF-local-annotated"),
    "parameter-annotated": ("L10", "RF-parameter-annotated"),
    "return": ("RF-return",),
    "local-other": ("RF-local-other",),
    "attribute": ("L13", "RF-attribute"),
    "self": ("RF-self",),
    "parameter": ("RF-parameter",),
}
PRECISION_FLOOR, MIN_POINTS, BAR = 0.90, 10, 90.0
BATCH = 150                      # rules per generated file
SCAN_SECONDS, ORACLE_SECONDS = 1800, 1800
# 6(d): coarse security-module heuristic (NOT the map); prefix match on the id's module
SECURITY_MODULES = ("subprocess", "os", "os.path", "posixpath", "ntpath", "shutil", "socket", "ssl", "http",
                    "urllib", "sqlite3", "pickle", "marshal", "json", "xml", "tarfile", "zipfile", "tempfile",
                    "hashlib", "hmac", "secrets", "logging", "io", "pathlib", "asyncio.subprocess")
SECURITY_IDS = ("builtins.open",)

problems = []                    # self-check failures: any -> exit 1


def note(msg):
    problems.append(msg)
    print(f"CHECK FAILED: {msg}")


def limited(seconds, cmd, **kw):
    return subprocess.run([VENV_PY, LIMIT, "--seconds", str(seconds), "--"] + cmd, **kw)


# ---------------------------------------------------------------- surface

class Surface:
    """coverage/python-api-surface.txt: kinds, bases, modules; guard sets as
    oracle.Guards computes them (owner's module + every public subclass's)"""

    def __init__(self, path=SURFACE):
        self.kind, self.bases, self.modules = {}, {}, set()
        for line in open(path, encoding="utf-8"):
            if line.startswith("# package"):
                self.modules.add(line.split()[2])
                continue
            if line.startswith("#") or not line.strip():
                continue
            iid, kind, _since, _excl, detail = line.rstrip("\n").split("\t")
            self.kind[iid] = kind
            d = dict(kv.split("=", 1) for kv in detail.split(";") if "=" in kv)
            self.bases[iid] = [b for b in d.get("bases", "").split(",") if b]
        self.children = collections.defaultdict(set)
        for iid, bs in self.bases.items():
            for b in bs:
                self.children[b].add(iid)
        self._guards = {}

    def module_of(self, iid):
        parts = iid.split(".")
        for k in range(len(parts), 0, -1):
            if ".".join(parts[:k]) in self.modules:
                return ".".join(parts[:k])
        return None

    def is_member(self, iid):
        return self.kind.get(iid) in MEMBER_KINDS

    def guards(self, member_id):
        owner = member_id.rpartition(".")[0]
        if owner not in self._guards:
            seen, todo = {owner}, [owner]
            while todo:
                for c in self.children[todo.pop()] - seen:
                    seen.add(c)
                    todo.append(c)
            self._guards[owner] = {m for c in seen if (m := self.module_of(c))}
        return self._guards[owner]


def prefixes(names):
    return {".".join(n.split(".")[:i]) for n in names for i in range(1, n.count(".") + 2)}


def file_imports(path):
    """the modules a file imports anywhere (absolute only), with parents: as oracle.imports + prefixes"""
    try:
        tree = ast.parse(open(path, "rb").read())
    except SyntaxError:
        return None
    out = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            out |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom) and not n.level and n.module:
            out.add(n.module)
    return prefixes(out)


class SourceIndex:
    """What Python's own `ast` says about one corpus file, independent of mypy:
    attribute names per line, f-string lines, each attribute's receiver node, and
    the annotation a name carries in its innermost enclosing scope."""

    def __init__(self, path):
        tree = ast.parse(open(path, "rb").read())
        self.attrs = collections.defaultdict(set)      # attr name -> {line}
        self.recv = collections.defaultdict(list)      # (line, attr) -> [receiver node]
        self.fstr = set()                              # lines inside an f-string
        self.scopes = [(1, float("inf"), {})]          # (start, end, {name: annotation})
        for n in ast.walk(tree):
            if isinstance(n, ast.Attribute):
                self.attrs[n.attr].add(n.lineno)
                self.recv[(n.lineno, n.attr)].append(n.value)
            elif isinstance(n, ast.JoinedStr):
                self.fstr.update(range(n.lineno, n.end_lineno + 1))
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                ann = {}
                args = n.args
                for x in args.posonlyargs + args.args + args.kwonlyargs + [args.vararg, args.kwarg]:
                    if x is not None:
                        ann[x.arg] = getattr(x, "annotation", None)
                for m in ast.walk(n):
                    if isinstance(m, ast.AnnAssign) and isinstance(m.target, ast.Name):
                        ann.setdefault(m.target.id, m.annotation)
                self.scopes.append((n.lineno, n.end_lineno, ann))
        for m in tree.body:
            if isinstance(m, ast.AnnAssign) and isinstance(m.target, ast.Name):
                self.scopes[0][2][m.target.id] = m.annotation

    def annotation(self, line, name):
        best = None
        for start, end, ann in self.scopes:
            if start <= line <= end and ann.get(name) is not None:
                if best is None or start >= best[0]:
                    best = (start, ann[name])
        return best[1] if best else None

    def receivers(self, line, attr):
        return self.recv.get((line, attr), [])


def annotation_kind(node):
    """plain (Name / dotted name) | string | generic (X[...], Optional[...]) | union (A | B) | other | none"""
    if node is None:
        return "none"
    if isinstance(node, (ast.Name, ast.Attribute)):
        while isinstance(node, ast.Attribute):
            node = node.value
        return "plain" if isinstance(node, ast.Name) else "other"
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return "string"
    if isinstance(node, ast.Subscript):
        return "generic"
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        return "union"
    return "other"


# ---------------------------------------------------------------- oracle

def read_oracle(tsv, forms_tsv):
    rows, counts, checked = [], collections.Counter(), set()
    for line in open(tsv, encoding="utf-8"):
        a = line.rstrip("\n").split("\t")
        if a[0] == "#file":
            checked.add(a[2])
        elif a[0] == "#count":
            counts[a[1]] += 1
        else:
            rows.append((a[0], a[1], a[2], int(a[3])))
    forms = []
    for line in open(forms_tsv, encoding="utf-8"):
        a = line.rstrip("\n").split("\t")
        forms.append((a[0], a[1], a[2], int(a[3]), a[4]))
    return rows, counts, checked, forms


def run_oracle(root, files, platform, out_tsv, out_forms):
    with open(out_tsv, "w", encoding="utf-8") as fh:
        p = limited(ORACLE_SECONDS, [ORACLE_PY, ORACLE, "--root", root, "--files", files, "--platform", platform,
                                     "--receiver-forms", out_forms], stdout=fh, stderr=subprocess.PIPE, text=True)
    if p.returncode != 0:
        sys.exit(f"oracle failed ({p.returncode}) on {root} {platform}: {p.stderr.strip()}")


def merge(paths, out):
    with open(out, "w", encoding="utf-8") as fh:
        subprocess.run(["sort", "-u"] + paths, stdout=fh, check=True, env={**os.environ, "LC_ALL": "C"})


# ---------------------------------------------------------------- engine

def scan(configs, targets, out_json, fresh):
    """one engine run, explicit file arguments (argv list, no shell); returns the JSON"""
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
        note(f"{out_json}: engine errors: {[e.get('message', '')[:200] for e in doc['errors'][:3]]}")
    return doc


def rule_name(check_id):
    return check_id.rsplit(".", 1)[-1]


# ---------------------------------------------------------------- step 0

def ceilings(rows, forms_by_key, form_ok, mod_ok, cleared, is_member, import_ok,
             typed_miss=frozenset(), extra=frozenset()):
    """-> (ctor+typed numerator, +import numerator, denominator). `rows` are
    oracle id rows (id, form, file, line); a member row (it has receiver-form
    rows at (id, file, line)) is reached when ANY of its receiver forms is:
    a CT form whose T7 lines matched, or (for +import) a guarded import-only
    form whose T7 lines matched and whose member name clears C48."""
    ct = imp = 0
    for iid, _form, f, line in rows:
        fr = forms_by_key.get((iid, f, line))
        if (iid, f, line) in extra:
            r_ct = r_imp = True
        elif not fr or not is_member(iid):
            r_ct = mod_ok
            r_imp = r_ct
        else:
            miss = (iid, f, line) in typed_miss
            r_ct = any(fm in CT_FORMS and form_ok.get(fm) and not (miss and fm in ANNOTATED)
                       for fm, _g in fr)
            name = iid.rpartition(".")[2]
            r_imp = r_ct or any(fm in IMPORT_FORMS and g == "guarded" and import_ok.get(fm) and name in cleared
                                for fm, g in fr)
        ct += r_ct
        imp += r_imp
    return ct, imp, len(rows)


def selftest():
    """hand-computed example (worked by hand, not by the function):
    6 rows: a module function (reached), a local-ctor member (reached), an
    attribute member named execute (reached by +import only when execute
    clears), an unguarded local-other (never), a guarded return member whose
    name fetchall does not clear (never), an UNGUARDED attribute member named
    execute (never, although execute clears). ctor+typed = 2/6, +import = 3/6;
    with local-ctor failing T7: 1/6 and 2/6."""
    rows = [("subprocess.run", "call", "a.py", 1), ("sqlite3.Connection.execute", "call", "a.py", 2),
            ("sqlite3.Connection.execute", "call", "a.py", 3), ("builtins.str.split", "call", "a.py", 4),
            ("sqlite3.Cursor.fetchall", "call", "a.py", 5), ("sqlite3.Connection.execute", "call", "a.py", 6)]
    fk = {("sqlite3.Connection.execute", "a.py", 2): {("local-ctor", "guarded")},
          ("sqlite3.Connection.execute", "a.py", 3): {("attribute", "guarded")},
          ("builtins.str.split", "a.py", 4): {("local-other", "unguarded")},
          ("sqlite3.Cursor.fetchall", "a.py", 5): {("return", "guarded")},
          ("sqlite3.Connection.execute", "a.py", 6): {("attribute", "unguarded")}}
    ok = {f: True for f in ALL_FORMS}
    member = lambda i: i != "subprocess.run"  # noqa: E731
    got = ceilings(rows, fk, ok, True, {"execute"}, member, ok)
    if got != (2, 3, 6):
        note(f"selftest: expected (2, 3, 6), got {got}")
    got = ceilings(rows, fk, {**ok, "local-ctor": False}, True, {"execute"}, member, ok)
    if got != (1, 2, 6):
        note(f"selftest (local-ctor off): expected (1, 2, 6), got {got}")
    print(f"selftest: {'ok' if not problems else 'FAILED'}")


# ---------------------------------------------------------------- step 1

T7_TAG = re.compile(r"# T7 (\S+) (MATCH|NO-MATCH|\?) (\S+)\s*$")


def t7(scratch, fresh):
    files = sorted(f for f in os.listdir(T7_DIR) if f.endswith(".py"))
    listf = os.path.join(scratch, "t7.files")
    open(listf, "w").write("".join(f + "\n" for f in files))
    otsv, oforms = os.path.join(scratch, "t7.oracle.tsv"), os.path.join(scratch, "t7.forms.tsv")
    run_oracle(T7_DIR, listf, "linux", otsv, oforms)
    form_at = collections.defaultdict(set)
    for iid, form, f, line, _g in read_oracle(otsv, oforms)[3]:
        form_at[(f, line)].add(form)
    rel = os.path.relpath(T7_DIR, REPO)
    doc = scan([T7_RULES], [os.path.join(rel, f) for f in files], os.path.join(scratch, "t7.scan.json"), True)
    hits = {(os.path.basename(r["path"]), r["start"]["line"], rule_name(r["check_id"])) for r in doc["results"]}
    results = []
    for f in files:
        for n, text in enumerate(open(os.path.join(T7_DIR, f), encoding="utf-8"), 1):
            m = T7_TAG.search(text)
            if not m:
                continue
            label, expect, rule = m.groups()
            got = "MATCH" if (f, n, rule) in hits else "NO-MATCH"
            form = ",".join(sorted(form_at.get((f, n), ()))) or "(non-member)"
            ok = expect == "?" or got == expect
            if not ok:
                note(f"T7 {label}: expected {expect}, got {got}")
            code = text.split("#")[0].strip()
            results.append(dict(label=label, file=f, line=n, code=code, form=form, rule=rule, expect=expect,
                                got=got, ok=ok))
            print(f"T7 {label:26} {form:22} {rule:52} {got}{'' if ok else '  <-- expected ' + expect}")
    by = {r["label"]: r for r in results}
    for lab in [x for v in FORM_LINES.values() for x in v] + list(MODULE_LEVEL_LINES):
        if lab not in by:
            note(f"T7 line {lab} missing from the fixture")
    mod_ok = all(by[x]["got"] == "MATCH" for x in MODULE_LEVEL_LINES if x in by)
    form_ok = {fm: all(by[x]["got"] == "MATCH" for x in labs if x in by) for fm, labs in FORM_LINES.items()}
    return results, mod_ok, form_ok


# ---------------------------------------------------------------- steps 2-6

def corpus_data(c, scratch, fresh):
    for cmd in ([VENV_PY, CORPUS_PY, "verify", c],):
        p = subprocess.run(cmd, cwd=REPO, capture_output=True, text=True)
        if p.returncode != 0:
            sys.exit(f"corpus.py verify {c} failed: {p.stderr.strip()}")
    listf, refused = os.path.join(scratch, f"{c}.files"), os.path.join(scratch, f"{c}.refused")
    with open(listf, "w") as fh:
        subprocess.run([VENV_PY, CORPUS_PY, "files", c, "--refused", refused], cwd=REPO, stdout=fh, check=True)
    files = [x.rstrip("\n") for x in open(listf) if x.strip()]
    odir = os.path.join(scratch, "oracle")
    os.makedirs(odir, exist_ok=True)
    tsvs, ftsvs = [], []
    for p in PLATFORMS:
        t, ft = os.path.join(odir, f"{c}.{p}.tsv"), os.path.join(odir, f"{c}.{p}.forms.tsv")
        if fresh or not (os.path.exists(t) and os.path.exists(ft)):
            run_oracle(os.path.join(REPO, "corpus", c), listf, p, t, ft)
        tsvs.append(t)
        ftsvs.append(ft)
    mt, mft = os.path.join(odir, f"{c}.merged.tsv"), os.path.join(odir, f"{c}.merged.forms.tsv")
    merge(tsvs, mt)
    merge(ftsvs, mft)
    rows, counts, checked, forms = read_oracle(mt, mft)
    return dict(files=files, rows=rows, counts=counts, checked=checked, forms=forms,
                refused=sum(1 for _ in open(refused)))


def name_rules(groups, prefix, guarded):
    """groups: {(name, shape): guard modules} -> [yaml text per batch]"""
    out, items = [], sorted(groups.items())
    for i in range(0, len(items), BATCH):
        lines = [f"# GENERATED by feasibility.py (slice 5 evidence; not product rules)", "rules:"]
        for (name, shape), gmods in items[i:i + BATCH]:
            pat = f"$X.{name}(...)" if shape == "call" else f"$X.{name}"
            lines += [f"- id: {prefix}-{shape}-{name}", "  languages: [python]", "  severity: INFO",
                      "  message: m", "  patterns:", f"  - pattern: {pat}"]
            if guarded:
                lines.append("  - pattern-either:")
                for g in sorted(gmods):
                    lines += ["    - pattern-inside: |", f"        import {g}", "        ..."]
        out.append("\n".join(lines) + "\n")
    return out


def write_rules(texts, stem):
    for old in os.listdir(PROBES):
        if old.startswith(stem + "-") and old.endswith(".yaml"):
            os.remove(os.path.join(PROBES, old))
    paths = []
    for i, t in enumerate(texts, 1):
        p = os.path.join(PROBES, f"{stem}-{i}.yaml")
        open(p, "w").write(t)
        paths.append(p)
    return paths


def points_of(docs, c, prefix):
    pts = collections.defaultdict(list)      # (name, shape) -> [(file, start, end, code)]
    root = f"corpus/{c}/"
    for doc in docs:
        for r in doc["results"]:
            rid = rule_name(r["check_id"])
            if not rid.startswith(prefix + "-"):
                continue
            _, shape, name = rid.split("-", 2)
            f = r["path"][len(root):] if r["path"].startswith(root) else r["path"]
            pts[(name, shape)].append((f, r["start"]["line"], r["end"]["line"], r["extra"].get("lines", "")))
    return pts


def score(pts, rows_at, accept):
    """-> {(name, shape): (points, correct, [(point, correct?)])}; a point is
    correct when an oracle row lies in its line span (recall.py's rule) whose
    id is accepted by accept(name, id)"""
    out = {}
    for key, ps in pts.items():
        name = key[0]
        judged = []
        for p in ps:
            ok = any(accept(key, iid) for ln in range(p[1], p[2] + 1) for iid in rows_at.get((p[0], ln), ()))
            judged.append((p, ok))
        out[key] = (len(ps), sum(ok for _, ok in judged), judged)
    return out


def pct(a, b):
    return 100.0 * a / b if b else 0.0


def main():
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("--fresh", action="store_true", help="recompute cached oracle TSVs and scans")
    ap.add_argument("--scratch", default=DEFAULT_SCRATCH, required=DEFAULT_SCRATCH is None,
                    help="the scratch directory (default: $SCRATCH/feas)")
    ap.add_argument("--t7-only", action="store_true", help="stop after the self-test and T7")
    a = ap.parse_args()
    t0 = time.time()
    os.makedirs(a.scratch, exist_ok=True)
    selftest()

    t7res, mod_ok, form_ok = t7(a.scratch, a.fresh)
    print(f"T7 module-level lines all MATCH: {mod_ok}")
    for fm in CT_FORMS + IMPORT_FORMS:
        print(f"T7 form {fm:20} lines {'all MATCH' if form_ok[fm] else 'NOT all MATCH -> leaves the ceiling'}")
    if a.t7_only:
        print(f"self-check failures: {len(problems)}")
        return 1 if problems else 0

    surf = Surface()
    data = {c: corpus_data(c, a.scratch, a.fresh) for c in CORPORA}
    summary = dict(t7=t7res, mod_ok=mod_ok, form_ok=form_ok, corpora={})

    # step 2: joins, shares, guard cross-check
    for c, d in data.items():
        fk = collections.defaultdict(set)
        for iid, fm, f, line, g in d["forms"]:
            if iid != "-":
                fk[(iid, f, line)].add((fm, g))
        d["fk"] = fk
        keys = {(i, f, ln) for i, _, f, ln in d["rows"]}
        orphan = [k for k in fk if k not in keys]
        if orphan:
            note(f"{c}: {len(orphan)} receiver-form keys have no oracle id row, e.g. {orphan[:3]}")
        nonmember_with_forms = [r for r in d["rows"] if (r[0], r[2], r[3]) in fk and not surf.is_member(r[0])]
        if nonmember_with_forms:
            note(f"{c}: {len(nonmember_with_forms)} receiver-form rows on non-member ids, e.g. {nonmember_with_forms[:3]}")
        member_rows = [r for r in d["rows"] if (r[0], r[2], r[3]) in fk]
        unformed_members = [r for r in d["rows"] if surf.is_member(r[0]) and (r[0], r[2], r[3]) not in fk]
        d["member_rows"], d["unformed_members"] = member_rows, unformed_members
        d["multi"] = sum(1 for r in member_rows if len({fm for fm, _ in fk[(r[0], r[2], r[3])]}) > 1)
        # guard cross-check: recompute guarded from the surface and the file's imports
        imps = {f: file_imports(os.path.join(REPO, "corpus", c, f)) for f in d["files"]}
        mism = [(i, fm, f, ln, g) for i, fm, f, ln, g in d["forms"] if i != "-"
                and ("guarded" if surf.guards(i) & (imps[f] or set()) else "unguarded") != g]
        d["guard_mismatch"] = mism
        if mism:
            note(f"{c}: {len(mism)} receiver-form rows whose guarded column differs from the surface recomputation, e.g. {mism[:3]}")
        share = collections.Counter((fm, g) for i, fm, f, ln, g in d["forms"])
        d["share"] = share
        print(f"{c}: id rows {len(d['rows'])}; member rows {len(member_rows)} (with >1 form: {d['multi']}); "
              f"member ids without a form row {len(unformed_members)}; any {share[('any', 'unguarded')]}; "
              f"#count {dict(sorted(d['counts'].items()))}; guard mismatches {len(mism)}")

    # step 4: name-plus-guard rules over the guarded import-only rows
    groups = collections.defaultdict(set)
    for c, d in data.items():
        for i, fm, f, ln, g in d["forms"]:
            if fm in IMPORT_FORMS and g == "guarded":
                shape = "call" if surf.kind[i] == "method" else "attr"
                groups[(i.rpartition(".")[2], shape)] |= surf.guards(i)
    imp_paths = write_rules(name_rules(groups, "imp", True), "import-names")
    bgroups = {}
    for c, d in data.items():
        for i, fm, f, ln, g in d["forms"]:
            if fm in IMPORT_FORMS and surf.module_of(i.rpartition(".")[0]) == "builtins":
                bgroups[(i.rpartition(".")[2], "call" if surf.kind[i] == "method" else "attr")] = set()
    bi_paths = write_rules(name_rules(bgroups, "bi", False), "builtins-names")
    print(f"step 4: {len(groups)} import name rules in {len(imp_paths)} files; "
          f"step 6b: {len(bgroups)} builtins name rules in {len(bi_paths)} files")

    prec = {}
    for c, d in data.items():
        targets = [f"corpus/{c}/{f}" for f in d["files"]]
        docs = [scan([p], targets, os.path.join(a.scratch, f"{c}.{os.path.basename(p)}.json"), a.fresh)
                for p in imp_paths + bi_paths]
        d["any_lines"] = set()
        for line in open(os.path.join(a.scratch, "oracle", f"{c}.merged.tsv"), encoding="utf-8"):
            x = line.rstrip("\n").split("\t")
            if x[0] == "#count" and x[1] == "any":
                d["any_lines"].add((x[2], int(x[3])))
        rows_at = collections.defaultdict(set)
        for i, _fm, f, ln in d["rows"]:
            rows_at[(f, ln)].add(i)
        unchecked_pts = 0
        ipts, bpts = points_of(docs, c, "imp"), points_of(docs, c, "bi")
        for pts in (ipts, bpts):
            for k in pts:
                keep = [p for p in pts[k] if p[0] in d["checked"]]
                unchecked_pts += len(pts[k]) - len(keep)
                pts[k] = keep
        d["unchecked_points"] = unchecked_pts

        def acc_imp(key, iid, groups=groups):
            return surf.is_member(iid) and iid.rpartition(".")[2] == key[0] and bool(surf.guards(iid) & groups[key])

        def acc_bi(key, iid):
            return surf.is_member(iid) and iid.rpartition(".")[2] == key[0] \
                and surf.module_of(iid.rpartition(".")[0]) == "builtins"
        d["iscore"] = score(ipts, rows_at, acc_imp)
        d["bscore"] = score(bpts, rows_at, acc_bi)
        prec[c] = d

    def cleared_names(key_of_score, keys):
        ok = set()
        for k in keys:
            fine = True
            for c in CORPORA:
                n, good, _ = data[c][key_of_score].get(k, (0, 0, []))
                if n >= MIN_POINTS and good / n < PRECISION_FLOOR:
                    fine = False
            if fine:
                ok.add(k)
        return ok
    cleared_keys = cleared_names("iscore", groups)
    cleared = {k[0] for k in cleared_keys}
    # a name clears only if every (name, shape) of it clears
    cleared -= {k[0] for k in groups if k not in cleared_keys}
    bcleared_keys = cleared_names("bscore", bgroups)
    bcleared = {k[0] for k in bgroups if k in bcleared_keys} - {k[0] for k in bgroups if k not in bcleared_keys}
    import_ok = {fm: form_ok[fm] for fm in IMPORT_FORMS}


    print("C48 precision per probed name (points >= 10 on some corpus; name/shape: corpus correct/points = %):")
    for k in sorted(groups):
        cells = []
        for c in CORPORA:
            n, good, _ = data[c]["iscore"].get(k, (0, 0, []))
            cells.append(f"{c} {good}/{n}" + (f" = {pct(good, n):.1f}%" if n else ""))
        big = any(data[c]["iscore"].get(k, (0,))[0] >= MIN_POINTS for c in CORPORA)
        if big:
            print(f"  {k[0]}/{k[1]:5} {'PASS' if k in cleared_keys else 'FAIL'}  " + "; ".join(cells))
    print(f"names probed: {len({k[0] for k in groups})}; clearing C48: {len(cleared)} "
          f"(of which with < {MIN_POINTS} points on both corpora: "
          f"{len({k[0] for k in groups if k in cleared_keys and all(data[c]['iscore'].get(k, (0,))[0] < MIN_POINTS for c in CORPORA)} & cleared)})")

    # ---- the figures (red-team revision 1): every ceiling twice, over ALL oracle id rows
    # ("straight") and over the rows recall.py would score ("recall": forms_for, 03-program-design.md
    # tools/recall.py: call for function/class/method, ref for variable/alias/attribute/property;
    # value and write rows and non-matching forms dropped from numerator AND denominator)
    all_names = {k[0] for k in groups}
    for c, d in data.items():
        anyl = d["any_lines"]
        d["iscore_opt"] = {k: (n, sum(1 for p, ok in judged if ok or any((p[0], ln) in anyl for ln in range(p[1], p[2] + 1))))
                           for k, (n, good, judged) in d["iscore"].items()}
    opt_keys = {k for k in groups if all(not (data[c]["iscore_opt"].get(k, (0, 0))[0] >= MIN_POINTS and
                                              data[c]["iscore_opt"][k][1] / data[c]["iscore_opt"][k][0] < PRECISION_FLOOR)
                                         for c in CORPORA)}
    opt_cleared = {k[0] for k in opt_keys} - {k[0] for k in groups if k not in opt_keys}

    def recall_row(r):
        return RECALL_FORMS.get(surf.kind.get(r[0])) == r[1]

    def is_b_member(i):
        return surf.is_member(i) and surf.module_of(i.rpartition(".")[0]) == "builtins"

    def sec(i):
        owner = i.rpartition(".")[0] if surf.is_member(i) else i
        m = surf.module_of(owner) or ""
        return i in SECURITY_IDS or any(m == x or m.startswith(x + ".") for x in SECURITY_MODULES)

    FIG = {}
    for c, d in data.items():
        fk = d["fk"]
        src = {f: SourceIndex(os.path.join(REPO, "corpus", c, f)) for f in d["files"]}
        # f-string phantom rows: a member row whose name is no ast.Attribute at that line
        phantom = {r for r in d["member_rows"] if r[3] not in src[r[2]].attrs.get(r[0].rpartition(".")[2], ())}
        d["phantom"] = collections.Counter(r[0] for r in phantom)
        names_fs = {"builtins.str.join", "builtins.str.format", "builtins.bytes.join"}
        d["phantom_unremovable"] = sorted(r for r in d["member_rows"] if r not in phantom and r[0] in names_fs
                                          and r[3] in src[r[2]].fstr)
        d["phantom_reached"] = collections.Counter(
            r[0] for r in phantom if ceilings([r], fk, form_ok, mod_ok, cleared, surf.is_member, import_ok)[1])
        # typed misses: an annotated receiver whose annotation the approved FQN `typed` shape
        # does not match on the engine (T7 B1, B3, B6-B9): string, generic, union; and a builtins
        # owner (the FQN builtins.str misses `s: str`, B1)
        typed_miss, ann_kinds, lit, nonplain = set(), collections.Counter(), set(), set()
        for r in d["member_rows"]:
            key, name = (r[0], r[2], r[3]), r[0].rpartition(".")[2]
            recv = src[r[2]].receivers(r[3], name)
            if any(fm in ANNOTATED for fm, _ in fk[key]):
                kinds = {annotation_kind(src[r[2]].annotation(r[3], v.id)) for v in recv if isinstance(v, ast.Name)}
                kind = "plain" if "plain" in kinds else (sorted(kinds)[0] if kinds else "unresolved")
                ann_kinds[(("builtins" if is_b_member(r[0]) else "other"), kind)] += 1
                if kind not in ("plain", "unresolved") or is_b_member(r[0]):
                    typed_miss.add(key)
                if kind not in ("plain", "unresolved"):
                    nonplain.add(key)
            if is_b_member(r[0]) and any(isinstance(v, ast.JoinedStr) or (isinstance(v, ast.Constant) and
                                         isinstance(v.value, (str, bytes))) for v in recv):
                lit.add(key)
        d["ann_kinds"], d["typed_miss"], d["literal"] = ann_kinds, typed_miss, lit
        d["typed_miss_nonb"] = sum(1 for k in typed_miss if not is_b_member(k[0]))

        def f3(rows, names=cleared, **kw):
            return ceilings(rows, fk, form_ok, mod_ok, names, surf.is_member, import_ok, **kw)
        rows_all = d["rows"]
        rows_rec = [r for r in rows_all if recall_row(r)]
        F = {}
        for tag, rows in (("straight", rows_all), ("recall", rows_rec)):
            nph = [r for r in rows if r not in phantom]
            F[tag] = f3(rows)
            F[tag + "/every-name"] = f3(rows, all_names)
            F[tag + "/any-ok"] = f3(rows, opt_cleared)
            F[tag + "/nophantom"] = f3(nph)
            F[tag + "/nophantom/every-name"] = f3(nph, all_names)
            F[tag + "/nophantom/typed-miss"] = f3(nph, typed_miss=typed_miss)
            # (a-old) builtins members removed
            F[tag + "/a-members"] = f3([r for r in rows if not is_b_member(r[0])])
            # (a) builtins members AND builtins module-level items removed, BUILTINS_KEEP kept
            rows_a = [r for r in rows if not is_b_member(r[0]) and not (
                surf.module_of(r[0]) == "builtins" and not surf.is_member(r[0]) and r[0] not in BUILTINS_KEEP)]
            F[tag + "/a"] = f3(rows_a)
            F[tag + "/a/typed-miss"] = f3(rows_a, typed_miss=typed_miss)
            # (d) security heuristic
            F[tag + "/d-mod+secmembers"] = f3([r for r in rows if not surf.is_member(r[0]) or sec(r[0])])
            F[tag + "/d-sec"] = f3([r for r in rows if sec(r[0])])
            sm = [r for r in rows if surf.is_member(r[0]) and sec(r[0])]
            F[tag + "/d-secmembers"] = f3(sm)
            F[tag + "/d-secmembers/typed-miss"] = f3(sm, typed_miss=typed_miss)
            # option B: literal receivers + short-name typed for builtins (no builtins typed miss)
            nonb_miss = {k for k in typed_miss if not is_b_member(k[0])}
            F[tag + "/B"] = f3(nph, extra=lit)
            F[tag + "/B/typed-miss"] = f3(nph, extra=lit, typed_miss=nonb_miss)
            # ... and a short-name `typed` still misses builtins generic/union annotations (T7 B3b)
            F[tag + "/B/typed-miss-nonplain"] = f3(nph, extra=lit, typed_miss=nonplain)
            # (b) unguarded builtins name rules, names clearing 90%
            ext_b, ext_all = set(), set()
            for r in rows:
                key = (r[0], r[2], r[3])
                fr = fk.get(key)
                if not fr or not is_b_member(r[0]) or f3([r])[1]:
                    continue
                if any(fm in IMPORT_FORMS for fm, _ in fr):
                    ext_all.add(key)
                    if r[0].rpartition(".")[2] in bcleared:
                        ext_b.add(key)
            F[tag + "/b"] = f3(rows, extra=ext_b)
            F[tag + "/b/every-name"] = f3(rows, extra=ext_all)
            if tag == "recall":
                d["sec_short"] = collections.Counter(
                    r[0].rpartition(".")[0] for r in sm if not f3([r])[1])
                d["sec_short_tm"] = collections.Counter(
                    r[0].rpartition(".")[0] for r in sm if not f3([r], typed_miss=typed_miss)[1])
                # (c) top unreached member names (recall forms, phantom rows removed)
                unreached = collections.defaultdict(lambda: [0, collections.Counter(), collections.Counter()])
                for r in nph:
                    key = (r[0], r[2], r[3])
                    if key not in fk or f3([r])[1]:
                        continue
                    u = unreached[r[0].rpartition(".")[2]]
                    u[0] += 1
                    u[1][r[0].rpartition(".")[0]] += 1
                    for fm, g in fk[key]:
                        u[2][f"{fm}/{g[0]}"] += 1
                d["top"] = [(n, v[0], v[1].most_common(4), v[2].most_common(4))
                            for n, v in sorted(unreached.items(), key=lambda kv: (-kv[1][0], kv[0]))[:20]]
        FIG[c] = F
        d["ceil"] = F["recall"]

    def show(label, key):
        print(f"{label:62} " + "   ".join(f"{c} {pct(FIG[c][key][1], FIG[c][key][2]):5.1f}% "
                                          f"({FIG[c][key][1]}/{FIG[c][key][2]})" for c in CORPORA))

    def show_ct(label, key):
        print(f"{label:62} " + "   ".join(f"{c} ctor+typed={pct(FIG[c][key][0], FIG[c][key][2]):.1f}% "
                                          f"+import={pct(FIG[c][key][1], FIG[c][key][2]):.1f}% ({FIG[c][key][2]} rows)"
                                          for c in CORPORA))
    print("== headline (C53(2) worst-case entry set: every member item) ==")
    show_ct("straight: every oracle id row", "straight")
    show_ct("recall forms (forms_for)", "recall")
    show_ct("straight, f-string phantom rows removed", "straight/nophantom")
    show_ct("recall forms, f-string phantom rows removed", "recall/nophantom")
    print("== robustness (+import) ==")
    for tag in ("straight", "recall"):
        show(f"{tag}: every probed name cleared", f"{tag}/every-name")
        show(f"{tag}: Any-line points counted correct ({len(opt_cleared)} names clear)", f"{tag}/any-ok")
        show(f"{tag}: phantom removed, every probed name cleared", f"{tag}/nophantom/every-name")
        show(f"{tag}: phantom removed, typed misses counted", f"{tag}/nophantom/typed-miss")
    for c, d in data.items():
        print(f"phantom {c}: removed {sum(d['phantom'].values())} {dict(d['phantom'])}; counted reached in the "
              f"straight verdict figure {dict(d['phantom_reached'])}; unremovable (a real .join/.format "
              f"on an f-string line) {len(d['phantom_unremovable'])}")
        print(f"annotations {c}: {dict(sorted(d['ann_kinds'].items()))}; typed misses {len(d['typed_miss'])} "
              f"(non-builtins {d['typed_miss_nonb']}); literal receivers {len(d['literal'])}")
    print("== sensitivity (information only; UPPER BOUNDS) ==")
    for tag in ("straight", "recall"):
        show_ct(f"{tag} (a-old) builtins members removed", f"{tag}/a-members")
        show_ct(f"{tag} (a) builtins members + builtins module items removed", f"{tag}/a")
        show_ct(f"{tag} (a) ... typed misses counted", f"{tag}/a/typed-miss")
        show(f"{tag} (b) + builtins name rules clearing 90%", f"{tag}/b")
        show(f"{tag} (b) + every builtins name rule", f"{tag}/b/every-name")
        show_ct(f"{tag} (d) module-level + security members", f"{tag}/d-mod+secmembers")
        show_ct(f"{tag} (d) security rows only", f"{tag}/d-sec")
        show_ct(f"{tag} (d) security members only", f"{tag}/d-secmembers")
        show_ct(f"{tag} (d) security members only, typed misses counted", f"{tag}/d-secmembers/typed-miss")
        show(f"{tag} option B: phantom removed + literal receivers", f"{tag}/B")
        show(f"{tag} option B, non-builtins typed misses counted", f"{tag}/B/typed-miss")
        show(f"{tag} option B, every non-plain annotation a miss", f"{tag}/B/typed-miss-nonplain")
    for c, d in data.items():
        print(f"security-member shortfall {c} (recall forms): {d['sec_short'].most_common(6)}")
    print(f"builtins name rules probed: {len({k[0] for k in bgroups})}; clearing 90%: {len(bcleared)} {sorted(bcleared)}")
    sens = {c: dict(top=data[c]["top"]) for c in CORPORA}

    verdict = "GO" if all(pct(d["ceil"][1], d["ceil"][2]) >= BAR for d in data.values()) else "STOP"
    others = {k: ("GO" if all(pct(FIG[c][k][1], FIG[c][k][2]) >= BAR for c in CORPORA) else "STOP")
              for k in ("straight", "straight/nophantom", "recall/nophantom")}
    print(f"verdict by the same rule on the other headline figures: {others}")

    # persist for the report
    def ser_score(sc):
        return {f"{k[0]}/{k[1]}": dict(points=n, correct=g,
                                       sample=[dict(file=p[0], line=p[1], code=p[3].strip()[:160], ok=ok)
                                               for p, ok in j[:40]] + [dict(file=p[0], line=p[1], code=p[3].strip()[:160], ok=ok)
                                                                       for p, ok in j if not ok][:40])
                for k, (n, g, j) in sc.items()}
    for c, d in data.items():
        summary["corpora"][c] = dict(
            rows=len(d["rows"]), member_rows=len(d["member_rows"]), multi=d["multi"],
            unformed_members=len(d["unformed_members"]), counts=dict(d["counts"]), refused=d["refused"],
            files=len(d["files"]), checked=len(d["checked"]), share={f"{k[0]}|{k[1]}": v for k, v in d["share"].items()},
            ceil=d["ceil"], fig=FIG[c], phantom=dict(d["phantom"]), phantom_reached=dict(d["phantom_reached"]),
            phantom_unremovable=d["phantom_unremovable"], ann_kinds={f"{k[0]}|{k[1]}": v for k, v in d["ann_kinds"].items()},
            typed_miss=len(d["typed_miss"]), typed_miss_nonb=d["typed_miss_nonb"], literal=len(d["literal"]),
            sec_short=d["sec_short"].most_common(10), sec_short_tm=d["sec_short_tm"].most_common(10), unchecked_points=d["unchecked_points"], guard_mismatch=len(d["guard_mismatch"]),
            iscore=ser_score(d["iscore"]), bscore=ser_score(d["bscore"]), sens=sens[c],
            member_forms_rows={f"{fm}|{g}": n for (fm, g), n in collections.Counter(
                (fm, g) for i, fm, f, ln, g in d["forms"] if i != "-").items()},
            builtins_forms={f"{fm}|{g}": n for (fm, g), n in collections.Counter(
                (fm, g) for i, fm, f, ln, g in d["forms"]
                if i != "-" and surf.module_of(i.rpartition(".")[0]) == "builtins").items()})
    summary.update(verdict=verdict, cleared=sorted(cleared), bcleared=sorted(bcleared),
                   groups={f"{k[0]}/{k[1]}": sorted(v) for k, v in groups.items()},
                   cleared_keys=sorted(f"{k[0]}/{k[1]}" for k in cleared_keys),
                   bgroups=sorted(f"{k[0]}/{k[1]}" for k in bgroups),
                   bcleared_keys=sorted(f"{k[0]}/{k[1]}" for k in bcleared_keys),
                   rule_files=[os.path.relpath(p, REPO) for p in imp_paths + bi_paths])
    json.dump(summary, open(os.path.join(a.scratch, "summary.json"), "w"), indent=1, default=list)
    print("C53(3) on the recall-form figure (C53(2) worst-case entry set; not a measurement of the product bar):")
    for c, d in data.items():
        print(f"{c} ctor+typed={pct(d['ceil'][0], d['ceil'][2]):.1f}% +import={pct(d['ceil'][1], d['ceil'][2]):.1f}%")
    print(f"Verdict: {verdict}")
    print(f"elapsed {time.time() - t0:.0f}s; self-check failures: {len(problems)}")
    for m in problems:
        print(f"  failed: {m}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
