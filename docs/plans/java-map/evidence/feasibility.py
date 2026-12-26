#!/usr/bin/env python3
"""
java-map slice 4 feasibility (02-architecture C25; 03 C40; 04 C54, C61 (3)).
Evidence only; nothing in `make` runs this.

    feasibility.py --shapes <corpus>.shapes ... --fixtures tests/java/oracle/shapes \
        --engine-json <dir of per-fixture engine JSON> --oracle <corpus>.tsv ... \
        --surface coverage/java-api-surface.txt

Inputs:
  --shapes       the oracle's `--shapes` side files, one per corpus (the corpus
                 is the file's stem); the first line is `#shapes\t<class>,...`,
                 the C40 vocabulary, and every file must carry the same one
  --fixtures     a directory of `<name>.java` fixtures. A line marked
                 `// shape: <class> expect: hit|miss` belongs to a shape class;
                 a line marked `// probe: <name> expect: hit|miss` is an ENGINE-NOTES
                 §9b probe (C14, C22, C44), reported apart and never a class
  --engine-json  a directory holding `<name>.json` for every fixture: the
                 engine's `--json` output for that fixture under its own rule
  --oracle       the oracle TSVs, in the order of --shapes
  --surface      the API surface; its first column is the id

A class (or probe) is matched when it has at least one hit line, every hit line
is the start line of some engine result, no miss line is, and its fixture's
engine JSON holds no error of level `error` (a `warn`, such as the engine's
PartialParsing, is printed but does not disqualify: the lines it hides miss). A corpus's ceiling is the share of its shapes-file
sites whose class is matched. The annotation-use share and the ceiling without
annotation sites are printed apart, so annotation uses cannot mask other shapes.
`oracle ids outside the surface: N` counts the distinct site ids (non-`#` rows)
of the corpus's oracle TSV that are not surface ids (C25's subset check).

Exit 0 with the report; exit 1, nothing on stdout, when a class is in the shapes
vocabulary and not in the fixtures or the reverse, a shapes file lacks its
`#shapes` line or names a class outside it, a fixture lacks its engine JSON, or
any input is empty.
"""
import argparse, collections, json, pathlib, re, subprocess, sys, time

MARK = re.compile(r"//\s*(shape|probe):\s*(\S+)\s+expect:\s*(hit|miss)\b")
ANNOTATION = "annotation"


class Refused(Exception):
    pass


def read_shapes(path):
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or not lines[0].startswith("#shapes\t"):
        raise Refused(f"{path}: no #shapes line")
    vocab = lines[0].split("\t", 1)[1].split(",")
    rows = []
    for n, l in enumerate(lines[1:], 2):
        f = l.split("\t")
        if len(f) != 4:
            raise Refused(f"{path}:{n}: not id, class, file, line")
        if f[1] not in vocab:
            raise Refused(f"{path}:{n}: class {f[1]} is not in the #shapes line")
        rows.append((f[0], f[1], f[2], int(f[3])))
    if not rows:
        raise Refused(f"{path}: no sites")
    return vocab, rows


def read_fixtures(fixdir, engdir):
    """{(kind, name): {"hit": [lines], "miss": [lines], "hits": set, "errors": n}}"""
    found = {}
    files = sorted(fixdir.glob("*.java"))
    if not files:
        raise Refused(f"{fixdir}: no fixtures")
    for fx in files:
        js = engdir / (fx.stem + ".json")
        if not js.is_file():
            raise Refused(f"{js}: no engine JSON for {fx.name}")
        d = json.loads(js.read_text(encoding="utf-8"))
        starts = {r["start"]["line"] for r in d.get("results", [])}
        errors = sum(1 for e in d.get("errors", []) if e.get("level") == "error")
        warnings = len(d.get("errors", [])) - errors
        for n, l in enumerate(fx.read_text(encoding="utf-8").splitlines(), 1):
            m = MARK.search(l)
            if not m:
                continue
            e = found.setdefault((m[1], m[2]), {"hit": [], "miss": [], "lines": [], "errors": 0, "warnings": 0})
            e[m[3]].append(n)
            e["lines"].append((fx.name, n, m[3], n in starts))
            e["errors"] = max(e["errors"], errors)
            e["warnings"] = max(e["warnings"], warnings)
    return found


def matched(e):
    ok = all(hit for _, _, exp, hit in e["lines"] if exp == "hit")
    clean = not any(hit for _, _, exp, hit in e["lines"] if exp == "miss")
    return bool(e["hit"]) and ok and clean and e["errors"] == 0


# ---------------------------------------------------------------------------
# C64: the realistic ceiling per site. One rule per (oracle id, class), generated
# from the surface alone (kind, bases=, returns=, type=, static, the package
# header lines) in the forms of the class fixtures' hand-written rules
# (ENGINE-NOTES §9b), scanned over the corpus with the witness flags. A site
# (id, class, file, line) is found when a result of that rule spans its line.
#
# C65: each rule is split by form family, so every (id, family) pair has its own
# results. A pair's precision on a corpus is the share of its results (pooled over
# the class runs, deduplicated) whose line span holds an oracle site of the same
# id, in any class. A pair is admitted at >= 80%, and only admitted pairs credit a
# site: the admitted ceiling, which decides GO (C64 as amended by C65).
ADMIT = 0.80
OBJECT = "java.lang.Object"
OBJECT_FINAL = {"getClass", "notify", "notifyAll", "wait"}      # name-only forms: these alone

GENERICS = ("", "<$A>", "<$A, $B>", "<?>", "<? extends $A>", "<? super $A>", "<?, ?>", "<$A, ?>", "<?, $B>")
NEW_GENERICS = ("", "<>", "<$A>", "<$A, $B>")
SUPER_GENERICS = ("", "<$A>", "<$A, $B>")
FLAGS = ["--json", "--timeout", "0", "--taint-interfile", "--taint-interfile-depth=-1",
         "--dataflow-traces", "--output-enclosing-context"]
RECEIVER = ("receiver-call", "subtype-receiver-call", "typevar-receiver-call", "foreign-field-receiver",
            "project-receiver-call", "var-receiver-call")
WRITE_OPS = (" = $V", " += $V", " -= $V", "++", "--")


class Surface:
    def __init__(self, path):
        self.kind, self.bases, self.returns, self.type, self.static = {}, {}, {}, {}, set()
        self.inherited = set()
        self.packages = set()
        for l in path.read_text(encoding="utf-8").splitlines():
            if l.startswith("# package "):
                self.packages.add(l.split()[2])
            if not l or l.startswith("#"):
                continue
            f = l.split("\t")
            i = f[0]
            self.kind[i] = f[1]
            for part in f[4].split(";") if len(f) > 4 else ():
                if part.startswith("bases="):
                    self.bases[i] = set(part[6:].split(","))
                elif part.startswith("returns="):
                    self.returns[i] = set(part[8:].split(","))
                elif part.startswith("type="):
                    self.type[i] = part[5:]
                elif part == "static":
                    self.static.add(i)
                elif part == "inherited":
                    self.inherited.add(i)
        self.subs = collections.defaultdict(set)
        for t, bs in self.bases.items():
            for b in bs:
                self.subs[b].add(t)

    def is_type(self, i):
        return self.kind.get(i) in ("class", "interface", "enum", "annotation", "record")

    def package(self, t):
        parts = t.split(".")
        for k in range(len(parts) - 1, 0, -1):
            if ".".join(parts[:k]) in self.packages:
                return ".".join(parts[:k])
        return t.rsplit(".", 1)[0]

    def declares(self, t, m):
        """does type t declare member m itself (a surface id t.m not marked inherited)?"""
        return f"{t}.{m}" in self.kind and f"{t}.{m}" not in self.inherited

    def closure(self, t, words=None, member=None):
        """t and its JDK subtypes (bases= closure); with `words`, only types whose
        simple name the corpus spells somewhere (a typed form needs the name written);
        with `member`, not a subtype that declares it, nor what lies only below one
        (lookup from there reaches that declaration first: C27(3) without entries)"""
        out, todo = {t}, [t]
        while todo:
            for s in self.subs[todo.pop()]:
                if s not in out and not (member and self.declares(s, member)):
                    out.add(s)
                    todo.append(s)
        return sorted(x for x in out if words is None or x == t or x.rsplit(".", 1)[1] in words)

    def ancestors(self, t):
        out, todo = set(), [t]
        while todo:
            for b in self.bases.get(todo.pop(), ()):
                if b not in out:
                    out.add(b)
                    todo.append(b)
        return out

    def names(self, t):
        """(name, guards) for each way code writes type t: the qualified name; for
        java.lang the simple (nested) name; otherwise the simple names, each needing an
        import (single-type or on-demand) that makes it visible"""
        pkg = self.package(t)
        rest = t[len(pkg) + 1:].split(".")
        out = [(t, ())]
        if pkg == "java.lang":
            out.append((".".join(rest), ()))
            return out
        for k in range(len(rest)):
            outer = ".".join([pkg] + rest[:k + 1])
            parent = ".".join([pkg] + rest[:k])
            out.append((".".join(rest[k:]), (f"import {outer};", f"import {parent}.*;")))
        return out


def guarded(guards, pats):
    """a pattern-either of `pats`, under one of the import guards when there are any"""
    body = {"pattern-either": [p if isinstance(p, dict) else {"pattern": p} for p in pats]}
    if not guards:
        return body["pattern-either"]
    return [{"patterns": [{"pattern-either": [{"pattern-inside": f"{g}\n...\n"} for g in guards]}, body]}]


class Generator:
    def __init__(self, surface, words):
        self.s, self.words = surface, words

    def typed(self, types, member):
        """`member` ("m(...)", "f", "f = $V") on a receiver typed as any of `types`"""
        out = []
        for t in types:
            throwable = t == "java.lang.Throwable" or "java.lang.Throwable" in self.s.ancestors(t)
            for n, g in self.s.names(t):
                pats = [f"({n}{gen} $X).{member}" for gen in GENERICS]
                pats += [f"({n}[] $A)[$I].{member}", f"({n}<?>[] $A)[$I].{member}"]
                if not g:
                    pats += [{"patterns": [{"pattern-inside": f"for ({n}{gen} $X = $E; ...;{upd}) ...\n"},
                                           {"pattern": f"$X.{member}"}]} for gen in GENERICS[:4] for upd in (" ...", "")]
                    if throwable:
                        pats.append({"patterns": [{"pattern-inside": f"catch ({n} $X) {{ ... }}\n"},
                                                  {"pattern": f"$X.{member}"}]})
                out += guarded(g, pats)
        return out

    def receivers(self, owner, m, member, var=False):
        """families of a typed receiver: `typed`, and `objname` ($X.m) for Object's final methods"""
        out = self.typed(self.s.closure(owner, self.words, m), member)
        if owner == "java.lang.Class":
            out.append({"pattern": f"$T.class.{member}"})
        if var:
            for n, g in self.s.names(owner):
                out += guarded(g, [{"patterns": [{"pattern-inside": f"var $X = new {n}{gen}(...);\n...\n"},
                                                 {"pattern": f"$X.{member}"}]} for gen in NEW_GENERICS])
        fams = {"typed": out}
        if owner == OBJECT and m in OBJECT_FINAL:
            fams["objname"] = [{"pattern": f"$X.{member}"}]
        return fams

    def producers(self, t):
        if t == OBJECT:
            return None
        targets = set(self.s.closure(t))
        return sorted({p.rsplit(".", 1)[1] for p, r in self.s.returns.items() if r & targets})

    def chain(self, owner, m):
        prods = self.producers(owner)
        if prods == [] or prods is None and m not in OBJECT_FINAL:
            return []
        rx = ".*" if prods is None else "^(" + "|".join(re.escape(p) for p in prods) + ")$"
        return [{"patterns": [{"pattern": f}, {"metavariable-regex": {"metavariable": "$P", "regex": rx}}]}
                for f in (f"$X.$P(...).{m}(...)", f"$P(...).{m}(...)")]

    def plain(self, t):
        """the names an expression pattern needs: qualified (it resolves imports), and
        the simple name for java.lang (implicit import)"""
        return [n for n, g in self.s.names(t) if not g]

    def inside_subclass(self, d, pats, member=None):
        scopes = []
        for sub in self.s.closure(d, self.words, member):
            for n in self.plain(sub):
                for gen in SUPER_GENERICS:
                    kw = "implements" if self.s.kind.get(sub) == "interface" else "extends"
                    scopes.append({"pattern-inside": f"class $C {kw} {n}{gen} {{ ... }}\n"})
                    if kw == "implements":
                        scopes.append({"pattern-inside": f"class $C extends {n}{gen} {{ ... }}\n"})
                for gen in ("", "<$A>", "<>"):
                    scopes.append({"pattern-inside": f"new {n}{gen}(...) {{ ... }}\n"})
        return [{"patterns": [{"pattern-either": scopes}, {"pattern-either": pats}]}] if scopes else []

    def own_or_super(self, d, m):
        """this-call: super.m / C.this.m always; m and this.m unless the class declares m"""
        free = [{"pattern": f"super.{m}(...)"}, {"pattern": f"$C.this.{m}(...)"}]
        bare = {"patterns": [{"pattern-not-inside": f"class $D {{ ... $R {m}(...) {{ ... }} ... }}\n"},
                             {"pattern-either": [{"pattern": f"{m}(...)"}, {"pattern": f"this.{m}(...)"}]}]}
        if d == OBJECT:
            return free + [bare] if m in OBJECT_FINAL else []
        return self.inside_subclass(d, free + [bare], m)

    def inherited_field(self, d, f, ops=("",)):
        pats = []
        for op in ops:
            pats += [{"pattern": f"this.{f}{op}"}, {"pattern": f"super.{f}{op}"},
                     {"patterns": [{"pattern": f"{f}{op}"},
                                   {"pattern-not-inside": f"$R $M(..., $T {f}, ...) {{ ... }}\n"},
                                   {"pattern-not-inside": f"$T {f} = $V;\n...\n"}]}]
        return self.inside_subclass(d, pats, f)

    def holders(self, owner, m):
        out, targets = [], set(self.s.closure(owner))
        for fid, ty in self.s.type.items():
            if ty not in targets or self.s.kind.get(fid) not in ("field", "enum-constant"):
                continue
            d, fn = fid.rsplit(".", 1)
            if fn not in self.words or d.rsplit(".", 1)[1] not in self.words:
                continue
            if fid in self.s.static:
                out += [{"pattern": f"{n}.{fn}.{m}(...)"} for n in self.plain(d)]
            else:
                out += self.inside_subclass(d, [{"pattern": f"{x}{fn}.{m}(...)"} for x in ("", "this.", "super.")])
        return out

    def reference(self, t, m):
        """`T::m`: no `::` pattern matches (§9b), so the reference expression's text,
        in each name of T (a simple name under its import guard)"""
        out = []
        for n, g in self.s.names(t):
            rx = "^" + re.escape(n) + "::" + re.escape(m) + "$"
            out += guarded(g, [{"patterns": [{"pattern": "$R"}, {"metavariable-regex": {"metavariable": "$R", "regex": rx}}]}])
        return out

    def rule(self, i, cls):
        """{form family: patterns} for one (id, class); C65 scores each family apart"""
        s = self.s
        if cls in ("annotation",):
            return {"typed": [{"pattern": f"@{n}(...)"} for n in self.plain(i)]}
        if cls in ("new", "anonymous-new"):
            body = " { ... }" if cls == "anonymous-new" else ""
            return {"typed": [{"pattern": f"new {n}{gen}(...){body}"} for n in self.plain(i) for gen in NEW_GENERICS]}
        if cls == "ctor-chain":
            scopes = [{"pattern-inside": f"class $C extends {n}{gen} {{ ... }}\n"} for n in self.plain(i) for gen in SUPER_GENERICS]
            return {"typed": [{"patterns": [{"pattern-either": scopes}, {"pattern-inside": "$C(...) { ... }\n"},
                                            {"pattern": "super(...);"}]}]}
        if cls == "ctor-ref":
            return {"ref": self.reference(i, "new")}
        owner, m = i.rsplit(".", 1)
        field = s.kind.get(i) in ("field", "enum-constant")
        if cls == "method-ref":
            return {"ref": self.reference(owner, m)}
        if cls in ("static-call", "static-import-call"):
            return {"typed": [{"pattern": f"{n}.{m}(...)"} for n in self.plain(owner)]}
        if cls == "static-field-ref":
            out = [{"pattern": f"{n}.{m}"} for n in self.plain(owner)]
            if s.kind.get(i) == "enum-constant":
                sels = [f"switch (({n} $X)) {{ case $L: ... }}\n" for n, g in s.names(owner) if not g]
                prods = self.producers(owner) or []
                if prods:
                    sels.append(f"switch ($E.$P(...)) {{ case $L: ... }}\n")
                for sel in sels:
                    pats = [{"pattern": sel}, {"metavariable-regex": {"metavariable": "$L", "regex": f"^{m}$"}}]
                    if "$P" in sel:
                        pats.append({"metavariable-regex": {"metavariable": "$P", "regex": "^(" + "|".join(prods) + ")$"}})
                    out.append({"patterns": pats + [{"focus-metavariable": "$L"}]})
            return {"typed": out, "inhfield": self.inherited_field(owner, m)}
        if cls in ("instance-field-ref", "field-write") or (cls in RECEIVER + ("project-super-member",) and field):
            ops = WRITE_OPS if cls == "field-write" else ("",)
            fams = collections.defaultdict(list)
            for op in ops:
                for k, v in self.receivers(owner, m, f"{m}{op}").items():
                    fams[k] += v
            fams["inhfield"] = self.inherited_field(owner, m, ops)
            return dict(fams)
        call = f"{m}(...)"
        chain = {("chain-any" if owner == OBJECT else "chain"): self.chain(owner, m)}
        if cls in RECEIVER:
            return self.receivers(owner, m, call, var=cls == "var-receiver-call")
        if cls == "chain-call":
            return chain
        if cls == "untyped-chain-call":
            return {**chain, **self.receivers(owner, m, call)}
        if cls == "holder-call":
            return {"holder": self.holders(owner, m)}
        if cls == "this-call":
            return {"this": self.own_or_super(owner, m)}
        if cls == "project-super-member":
            return {"this": self.own_or_super(owner, m), "holder": self.holders(owner, m)}
        raise Refused(f"no generator for class {cls}")


def per_site(name, rows, surface, files, corpus_dir, engine, scratch):
    """per class (admitted, unfiltered, total, pairs dropped, pairs, warnings) and the
    sites no admitted pair credits, for one corpus; writes <name>.pairs.tsv"""
    rels = [l for l in files.read_text(encoding="utf-8").splitlines() if l]
    if not rels:
        raise Refused(f"{files}: no files")
    words = set()
    for r in rels:
        words |= set(re.findall(r"[A-Za-z_$][\w$]*", (corpus_dir / r).read_text(encoding="utf-8", errors="replace")))
    g = Generator(surface, words)
    by_class = collections.defaultdict(lambda: collections.defaultdict(set))
    oracle = collections.defaultdict(set)                # id -> {(file, line)}, any class
    for i, c, f, n in rows:
        by_class[c][i].add((f, n))
        oracle[i].add((f, n))
    scratch.mkdir(parents=True, exist_ok=True)
    runs, warns = {}, {}                                 # class -> {(id, family): {(path, start, end)}}
    pooled = collections.defaultdict(set)
    for c in sorted(by_class):
        rules, key = [], {}
        for k, i in enumerate(sorted(by_class[c])):
            for fam, pats in sorted(g.rule(i, c).items()):
                if pats:
                    key[f"r{k}__{fam}"] = (i, fam)
                    rules.append({"id": f"r{k}__{fam}", "languages": ["java"], "severity": "INFO", "message": i,
                                  "pattern-either": pats})
        res = collections.defaultdict(set)
        warns[c] = 0
        if rules:
            cfg = scratch / f"{name}.{c}.yaml"
            cfg.write_text(json.dumps({"rules": rules}), encoding="utf-8")   # YAML 1.2 reads JSON
            t0 = time.time()
            p = subprocess.run([str(engine), "scan", *FLAGS, "--config", str(cfg.resolve()), *rels],
                               cwd=corpus_dir, capture_output=True, text=True)
            d = json.loads(p.stdout)
            errs = [e for e in d.get("errors", []) if e.get("level") == "error"]
            warns[c] = len(d.get("errors", [])) - len(errs)
            if errs or len(d["paths"]["scanned"]) != len(rels):
                raise Refused(f"{name} {c}: engine errors {len(errs)}, scanned {len(d['paths']['scanned'])}/{len(rels)}: "
                              + json.dumps(errs[:1])[:300])
            (scratch / f"{name}.{c}.json").write_text(p.stdout, encoding="utf-8")
            for x in d["results"]:
                pair = key[x["check_id"].rsplit(".", 1)[-1]]
                hit = (x["path"], x["start"]["line"], x["end"]["line"])
                res[pair].add(hit)
                pooled[pair].add(hit)
            print(f"  [{name} {c}: {len(rules)} rules, {time.time() - t0:.1f}s, {warns[c]} warnings]", file=sys.stderr)
        runs[c] = res
    prec = {}
    for (i, fam), hits in pooled.items():
        tp = sum(1 for p, a, b in hits if any((p, l) in oracle[i] for l in range(a, b + 1)))
        prec[(i, fam)] = (tp, len(hits))
    admitted = {k for k, (tp, n) in prec.items() if tp >= ADMIT * n}
    (scratch / f"{name}.pairs.tsv").write_text("".join(
        f"{i}\t{fam}\t{tp}\t{n}\t{pct(tp, n)}\t{'admitted' if (i, fam) in admitted else 'dropped'}\n"
        for (i, fam), (tp, n) in sorted(prec.items())), encoding="utf-8")
    stats, missed = {}, []
    for c in sorted(by_class):
        res = runs[c]
        h = u = t = 0
        for i, sites in by_class[c].items():
            for site in sorted(sites):
                t += 1
                by = {pair for pair, hits in res.items() if pair[0] == i
                      and any(p == site[0] and a <= site[1] <= b for p, a, b in hits)}
                u += bool(by)
                if by & admitted:
                    h += 1
                else:
                    missed.append(f"{i} {c} {site[0]}:{site[1]}")
        pairs = set(res)
        stats[c] = (h, u, t, len(pairs - admitted), len(pairs), warns[c])
    return stats, sorted(missed)


def pct(a, b):
    return f"{100 * a / b:.2f}%" if b else "n/a"


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--shapes", nargs="+", required=True, type=pathlib.Path)
    ap.add_argument("--fixtures", required=True, type=pathlib.Path)
    ap.add_argument("--engine-json", required=True, type=pathlib.Path)
    ap.add_argument("--oracle", nargs="+", required=True, type=pathlib.Path)
    ap.add_argument("--surface", required=True, type=pathlib.Path)
    ap.add_argument("--per-site", action="store_true", help="C64: also score every site against generated rules")
    ap.add_argument("--files", nargs="+", type=pathlib.Path, help="per corpus, the oracle's file list")
    ap.add_argument("--corpora", type=pathlib.Path, help="the directory holding <corpus>/")
    ap.add_argument("--engine", type=pathlib.Path)
    ap.add_argument("--scratch", type=pathlib.Path, help="where the generated rules and engine JSON go")
    a = ap.parse_args(argv)
    if a.per_site:
        if not (a.files and a.corpora and a.engine and a.scratch):
            raise Refused("--per-site needs --files, --corpora, --engine and --scratch")
        if [f.stem for f in a.files] != [s.stem for s in a.shapes]:
            raise Refused("--files must name the corpora of --shapes, in order")
    if len(a.shapes) != len(a.oracle):
        raise Refused("--shapes and --oracle differ in count")
    for s, o in zip(a.shapes, a.oracle):
        if s.stem != o.stem:
            raise Refused(f"--shapes {s.name} and --oracle {o.name} are not one corpus (their stems differ)")

    corpora = [(p.stem, *read_shapes(p)) for p in a.shapes]
    vocab = corpora[0][1]
    for name, v, _ in corpora:
        if v != vocab:
            raise Refused(f"{name}: its #shapes line differs from {corpora[0][0]}'s")
    fx = read_fixtures(a.fixtures, a.engine_json)
    classes = {name for kind, name in fx if kind == "shape"}
    if set(vocab) != classes:
        missing, extra = sorted(set(vocab) - classes), sorted(classes - set(vocab))
        raise Refused(f"class sets differ: in shapes only {missing}; in fixtures only {extra}")

    surface = set()
    for l in a.surface.read_text(encoding="utf-8").splitlines():
        if l and not l.startswith("#"):
            surface.add(l.split("\t", 1)[0])
    if not surface:
        raise Refused(f"{a.surface}: no ids")
    outside = []
    for p in a.oracle:
        ids = {l.split("\t", 1)[0] for l in p.read_text(encoding="utf-8").splitlines() if l and not l.startswith("#")}
        if not ids:
            raise Refused(f"{p}: no sites")
        outside.append(sorted(ids - surface))

    ok = {c for c in vocab if matched(fx[("shape", c)])}
    out = ["fixtures:"]
    for kind in ("shape", "probe"):
        for (k, name), e in sorted(fx.items()):
            if k != kind:
                continue
            bad = [f"{f}:{n} {exp}" for f, n, exp, hit in e["lines"] if hit != (exp == "hit")]
            err = (f" engine-errors={e['errors']}" if e["errors"] else "") + \
                  (f" engine-warnings={e['warnings']}" if e["warnings"] else "")
            out.append(f"  {kind} {name}: {'matched' if matched(e) else 'miss'}"
                       f" (hit lines {len(e['hit'])}, miss lines {len(e['miss'])}){err}"
                       + (f" wrong: {', '.join(bad)}" if bad else ""))
    out.append("matched classes: " + ",".join(c for c in vocab if c in ok))
    out.append("unmatched classes: " + ",".join(c for c in vocab if c not in ok))
    surf = Surface(a.surface) if a.per_site else None
    for ci, ((name, _, sites), off) in enumerate(zip(corpora, outside)):
        rows = [c for _, c, _, _ in sites]
        n = len(rows)
        out.append(f"== {name}")
        out.append(f"sites: {n}")
        for c in vocab:
            k = rows.count(c)
            out.append(f"  {c}\t{k}\t{pct(k, n)}\t{'matched' if c in ok else 'miss'}")
        ann = rows.count(ANNOTATION)
        hit = sum(1 for c in rows if c in ok)
        hit_na = sum(1 for c in rows if c in ok and c != ANNOTATION)
        out.append(f"annotation share: {pct(ann, n)} ({ann}/{n})")
        out.append(f"ceiling: {pct(hit, n)} ({hit}/{n})")
        out.append(f"ceiling without annotation: {pct(hit_na, n - ann)} ({hit_na}/{n - ann})")
        out.append(f"oracle ids outside the surface: {len(off)}")
        out.extend(f"  outside: {i}" for i in off)
        if a.per_site:
            stats, missed = per_site(name, sites, surf, a.files[ci], a.corpora / name, a.engine, a.scratch)
            for c in vocab:
                if c in stats:
                    h, u, t, dr, np_, w = stats[c]
                    out.append(f"  per-site {c}\tadmitted {h}/{t}\tunfiltered {u}/{t}\tpairs dropped {dr}/{np_}\twarnings {w}")
            for label, k in (("unfiltered realistic ceiling", 1), ("admitted ceiling", 0)):
                h = sum(v[k] for v in stats.values())
                h_na = sum(v[k] for c, v in stats.items() if c != ANNOTATION)
                out.append(f"{label}: {pct(h, n)} ({h}/{n})")
                out.append(f"{label} without annotation: {pct(h_na, n - ann)} ({h_na}/{n - ann})")
            out.append(f"missed sites (no admitted pair): {len(missed)} (listed in {a.scratch / (name + '.missed')}; "
                       f"pair precision in {a.scratch / (name + '.pairs.tsv')})")
            (a.scratch / f"{name}.missed").write_text("".join(m + "\n" for m in missed), encoding="utf-8")
            if len(missed) <= 20:
                out.extend(f"  missed: {m}" for m in missed)
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (Refused, OSError, ValueError, KeyError) as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(1)
