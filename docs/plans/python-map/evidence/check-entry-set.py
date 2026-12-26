"""T37 checker: the entry-set rule applied blind (03-program-design.md C64, T37; 04-slices.md rows 7-8).

Usage: check-entry-set.py [--since <commit>] [--ids <file>] | --self-test
Run with .venv/bin/python (PyYAML). --ids defaults to running entry-ids.py.
Prints one FAIL line per violation, `T37 ok` and exit 0 only when every check passes.
"""
import argparse, os, re, shutil, subprocess, sys, tempfile
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
EVIDENCE = "docs/plans/python-map/evidence"
ENTRY_SET = f"{EVIDENCE}/entry-set-1.yaml"
FEASIBILITY_2 = f"{EVIDENCE}/feasibility-2.md"
ROLES = "schema/roles.yaml"


# Rule 5: owners from feasibility-1.md § Sensitivity (c)/(d). A class owner `M.C` covers the
# ids under `M.C.`; a module owner `M.*` covers every id under `M.` (module-level and members).
CITED_OWNERS = ("logging.Logger", "struct.Struct", "pathlib.Path", "pathlib.PurePath", "os._Environ",
                "subprocess.Popen", "http.client.HTTPResponse", "urllib.parse.*", "json.*",
                "re.Pattern", "re.Match")
GO_CITE = re.compile(r"\bgo\.yaml L\d+")

# Rule 10: ids C59's T8 guard cases rely on (04-slices.md C59, C67): id -> the only role allowed.
C59 = {"io.BufferedIOBase.read": "source", "http.client.HTTPResponse.read": "source",
       "logging.Logger.info": "sink"}

ID_LINE = re.compile(r"[A-Za-z_][A-Za-z0-9_.]*")    # rule 6, matched with fullmatch

GVM = "general value manipulation"
VALUE_CLASSES = ("str bytes bytearray memoryview list tuple dict set frozenset int float complex "
                 "bool range slice object").split()
C64_1_MODULE = set(("abs aiter all anext any bin bool bytearray bytes callable chr classmethod dict divmod "
                    "enumerate filter frozenset function hash hex id isinstance issubclass iter len list map "
                    "max memoryview min next object oct ord pow property range reversed round set slice "
                    "sorted staticmethod sum super tuple type zip Ellipsis ellipsis NotImplemented").split())
C64_2 = {  # the only mapped builtins exceptions, C64(2): id -> (role, facet)
    "builtins.str.format": ("propagator", "format"),
    "builtins.str.format_map": ("propagator", "format"),
    "builtins.format": ("propagator", "format"),
    "builtins.str": ("propagator", "format"),
    "builtins.repr": ("propagator", "format"),
    "builtins.ascii": ("propagator", "format"),
    "builtins.bytes.fromhex": ("propagator", "copy"),
    "builtins.bytearray.fromhex": ("propagator", "copy"),
    "builtins.int": ("sanitizer", "type-coerce"),
    "builtins.float": ("sanitizer", "type-coerce"),
    "builtins.complex": ("sanitizer", "type-coerce"),
}


def owned(i):
    """True if id `i` falls under one of CITED_OWNERS."""
    for o in CITED_OWNERS:
        base = o[:-2] if o.endswith(".*") else o
        if i.startswith(base + "."):
            return True
    return False


def labels_of(entry):
    """The single role/facet form and the `roles:` list form, as in build/common.py."""
    if "roles" in entry:
        return entry["roles"] or []
    return [entry]


def value_member(i):
    """True for `builtins.<value class>.<member>`."""
    parts = i.split(".")
    return len(parts) >= 3 and parts[0] == "builtins" and parts[1] in VALUE_CLASSES


def c64_1(i):
    """True if C64(1) requires `i` to be excluded as general value manipulation."""
    if i in C64_2:
        return False
    if value_member(i):
        return True
    return i.startswith("builtins.") and i[len("builtins."):] in C64_1_MODULE


def decide(ids, doc):
    """id -> ('mapped', entry) | ('excluded', exclusion) | None, plus FAIL lines.

    Match semantics: an exclusion covers exactly the id its `match` names. A `match`
    containing `*` is a rule 9 FAIL and covers nothing: roles.yaml `remainder-exclusion`
    and D18.5 require every symbol under a glob to have been read, and this file reads
    only the ids pip and borg use. An id with an entry AND an exclusion, two entries,
    or two exclusions is a rule 1 FAIL."""
    fails, out = [], {}
    by_api, exact = {}, {}
    for e in doc.get("entries") or []:
        by_api.setdefault(e.get("api"), []).append(e)
    for x in doc.get("exclusions") or []:
        m = x.get("match", "")
        if "*" in m:
            fails.append(f"FAIL [rule 9] exclusion match {m!r}: a glob; only the ids read may be excluded")
            continue
        exact.setdefault(m, []).append(x)
    for i in ids:
        ents, exs = by_api.get(i, []), exact.get(i, [])
        if len(ents) > 1:
            fails.append(f"FAIL [rule 1] {i}: {len(ents)} entries")
        if len(exs) > 1:
            fails.append(f"FAIL [rule 1] {i}: {len(exs)} exclusions")
        if ents and exs:
            fails.append(f"FAIL [rule 1] {i}: both mapped and excluded")
        if ents:
            out[i] = ("mapped", ents[0])
        elif exs:
            out[i] = ("excluded", exs[0])
        else:
            fails.append(f"FAIL [rule 1] {i}: not classified (no entry, no exact exclusion)")
            out[i] = None
    return out, fails


def check(root, ids_lines, since=None):
    """All checks against the repository at `root`. Returns (fails, notes)."""
    fails, notes = [], []
    ids = []
    for n, line in enumerate(ids_lines, 1):                     # rule 6: ids only
        if ID_LINE.fullmatch(line):
            ids.append(line)
        else:
            fails.append(f"FAIL [rule 6] id list line {n}: {line!r} is not a bare id")
    if not ids:
        return fails + ["FAIL [rule 6] the id list holds no ids"], notes
    path = os.path.join(root, ENTRY_SET)
    if not os.path.exists(path):
        return fails + [f"FAIL [rule 1] {ENTRY_SET} does not exist; no id is classified"], notes
    doc = yaml.safe_load(open(path, encoding="utf-8")) or {}
    decided, f = decide(ids, doc)
    fails += f
    for i in ids:                                               # rule 2: C64(1)
        d = decided.get(i)
        if not c64_1(i) or d is None:
            continue
        if d[0] != "excluded":
            fails.append(f"FAIL [rule 2] {i}: C64(1) item is mapped; it must be excluded ({GVM})")
        elif GVM not in (d[1].get("reason") or ""):
            fails.append(f"FAIL [rule 2] {i}: excluded by {d[1]['match']!r} without the C64 reason ({GVM!r})")
    for i in ids:                                               # rule 3: C64(2)
        d = decided.get(i)
        if i not in C64_2 or d is None:
            continue
        want = C64_2[i]
        if d[0] != "mapped":
            fails.append(f"FAIL [rule 3] {i}: C64(2) item is excluded; it must be mapped {want[0]}/{want[1]}")
            continue
        got = [(l.get("role"), l.get("facet")) for l in labels_of(d[1])]
        if got != [want]:
            fails.append(f"FAIL [rule 3] {i}: labels {got}, C64(2) requires exactly [{want}]")
    for e in doc.get("entries") or []:
        api = e.get("api", "")
        if value_member(api) and api not in C64_2:
            fails.append(f"FAIL [rule 3] {api}: a builtins value-class member outside C64(2) is mapped")
    roles = yaml.safe_load(open(os.path.join(root, ROLES), encoding="utf-8"))   # rule 4
    vocab = {(r, f) for r, spec in roles["roles"].items() for f in spec["facets"]}
    for e in doc.get("entries") or []:
        for l in labels_of(e):
            pair = (l.get("role"), l.get("facet"))
            if pair not in vocab:
                fails.append(f"FAIL [rule 4] {e.get('api')}: {pair[0]}/{pair[1]} is not in {ROLES}")
    rule_ids = [c["id"] for c in roles.get("classification") or []]                  # rule 5
    cites = lambda text: bool(GO_CITE.search(text)) or any(
        re.search(rf"(?<![\w-]){re.escape(r)}(?![\w-])", text) for r in rule_ids)
    todo = {}   # id(decision) -> (kind, key, text): every decision on an owned id, listed or declared
    for i in ids:
        d = decided.get(i)
        if d and owned(i):
            todo[id(d[1])] = (d[0], d[1])
    for e in doc.get("entries") or []:
        if owned(e.get("api", "")):
            todo[id(e)] = ("mapped", e)
    for x in doc.get("exclusions") or []:
        if owned(x.get("match", "")):
            todo[id(x)] = ("excluded", x)
    for kind, d in todo.values():
        if kind == "mapped":
            text = " ".join([d.get("note") or ""] + [l.get("note") or "" for l in labels_of(d) if l is not d])
            key = d.get("api")
        else:
            text, key = d.get("reason") or "", d.get("match")
        if not cites(text):
            fails.append(f"FAIL [rule 5] {key}: decision on a cited owner lacks a `go.yaml L<n>` "
                         f"or {ROLES} rule-id citation")
    if since is not None:                                       # rule 7
        p = subprocess.run(["git", "-C", root, "diff", "--quiet", since, "--", ENTRY_SET],
                           capture_output=True, text=True)
        if p.returncode != 0:
            why = "changed" if p.returncode == 1 else f"git diff failed: {p.stderr.strip()}"
            fails.append(f"FAIL [rule 7] {ENTRY_SET} since {since}: {why}")
    fails += ordering(root, notes)                              # rule 8
    for i, want in C59.items():                                 # rule 10: C59 / C67
        if i not in ids:
            continue
        d = decided.get(i)
        if d is None:
            fails.append(f"FAIL [rule 10] {i}: C59 id has no decision; it must be mapped {want}")
        elif d[0] != "mapped":
            fails.append(f"FAIL [rule 10] {i}: C59 id is excluded; it must be mapped {want} (C67 stops slice 10)")
        else:
            got = sorted({l.get("role") for l in labels_of(d[1])})
            if got != [want]:
                fails.append(f"FAIL [rule 10] {i}: roles {got}; C59 requires {want} (C67 stops slice 10)")
    return fails, notes


def git_out(root, *args):
    p = subprocess.run(["git", "-C", root, *args], capture_output=True, text=True)
    return p.returncode, p.stdout.strip()


def ordering(root, notes):
    """Rule 8: the first commit adding feasibility-2.md comes after the last commit touching
    entry-set-1.yaml (a strict descendant of it)."""
    rc, _ = git_out(root, "ls-files", "--error-unmatch", FEASIBILITY_2)
    if rc != 0:
        notes.append("ordering: pending (feasibility-2.md not committed)")
        return []
    _, added = git_out(root, "log", "--format=%H", "--diff-filter=A", "--", FEASIBILITY_2)
    _, last_es = git_out(root, "log", "-1", "--format=%H", "--", ENTRY_SET)
    if not added:
        return [f"FAIL [rule 8] {FEASIBILITY_2} is tracked but no commit adds it"]
    first_add = added.splitlines()[-1]
    if not last_es:
        return [f"FAIL [rule 8] {FEASIBILITY_2} is committed but {ENTRY_SET} never was"]
    rc, _ = git_out(root, "merge-base", "--is-ancestor", last_es, first_add)
    if rc != 0 or first_add == last_es:
        return [f"FAIL [rule 8] {FEASIBILITY_2} first added in {first_add[:12]}, not after the last "
                f"{ENTRY_SET} commit {last_es[:12]}"]
    notes.append(f"ordering: ok ({ENTRY_SET} {last_es[:12]} before {FEASIBILITY_2} {first_add[:12]})")
    return []


# ---------------------------------------------------------------- self-test

def _git(root, *args):
    subprocess.run(["git", "-C", root, *args], check=True, capture_output=True, text=True,
                   env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
                        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"})


def _fixture(tmp, entries=None, exclusions=None, ids=None):
    """A synthetic repo: the real roles.yaml and a valid entry-set over a small id list."""
    os.makedirs(os.path.join(tmp, "schema"))
    shutil.copy(os.path.join(REPO, ROLES), os.path.join(tmp, ROLES))
    os.makedirs(os.path.join(tmp, EVIDENCE))
    gvm = "general value manipulation (Go precedent: strings/bytes/slices/maps/math excluded; strconv remainder)"
    doc = {
        "entries": entries if entries is not None else [
            {"api": "builtins.str.format", "role": "propagator", "facet": "format", "note": "fmt.Sprintf go.yaml L423"},
            {"api": "builtins.open", "role": "sink", "facet": "file-read"},
            {"api": "os.system", "role": "sink", "facet": "process-exec"},
        ],
        "exclusions": exclusions if exclusions is not None else [
            {"match": "builtins.len", "as_of": "3.12", "reason": gvm},
            {"match": "builtins.str.lower", "as_of": "3.12", "reason": gvm},
        ],
    }
    with open(os.path.join(tmp, ENTRY_SET), "w") as fh:
        yaml.safe_dump(doc, fh, sort_keys=False)
    return ids if ids is not None else [
        "builtins.len", "builtins.open", "builtins.str.format", "builtins.str.lower", "os.system"]


def _rule_fails(fails, rule):
    return [f for f in fails if f.startswith(f"FAIL [rule {rule}]")]


CASES = []   # (name, rule, expect_fail, want_note, build(tmp) -> (ids_lines, since))


def case(name, rule, expect_fail, want_note=None):
    def deco(fn):
        CASES.append((name, rule, expect_fail, want_note, fn))
        return fn
    return deco


@case("rule 1 pass: every id covered once (exact exclusion or entry)", 1, False)
def _(tmp):
    return _fixture(tmp), None


@case("rule 1 fail: an id covered by nothing", 1, True)
def _(tmp):
    return _fixture(tmp) + ["subprocess.run"], None


@case("rule 1 fail: an id both mapped and exactly excluded", 1, True)
def _(tmp):
    return _fixture(tmp, exclusions=[
        {"match": "builtins.len", "as_of": "3.12", "reason": "general value manipulation"},
        {"match": "builtins.str.lower", "as_of": "3.12", "reason": "general value manipulation"},
        {"match": "os.system", "as_of": "3.12", "reason": "x"}]), None


@case("rule 2 pass: C64(1) items in the list excluded with the C64 reason", 2, False)
def _(tmp):
    ids = _fixture(tmp)
    _append_exclusion(tmp, {"match": "builtins.dict.get", "as_of": "3.12", "reason": "general value manipulation"})
    return ids + ["builtins.dict.get"], None


@case("rule 2 fail: a C64(1) module-level item excluded with another reason", 2, True)
def _(tmp):
    ids = _fixture(tmp)
    _append_exclusion(tmp, {"match": "builtins.sorted", "as_of": "3.12", "reason": "no role"})
    return ids + ["builtins.sorted"], None


@case("rule 2 fail: a C64(1) member mapped", 2, True)
def _(tmp):
    ids = _fixture(tmp)
    _append_entry(tmp, {"api": "builtins.dict.get", "role": "propagator", "facet": "collection"})
    return ids + ["builtins.dict.get"], None


@case("rule 3 pass: C64(2) items mapped with their labels", 3, False)
def _(tmp):
    ids = _fixture(tmp)
    _append_entry(tmp, {"api": "builtins.int", "role": "sanitizer", "facet": "type-coerce",
                        "note": "strconv.ParseInt go.yaml L1047"})
    return ids + ["builtins.int"], None


@case("rule 3 fail: a C64(2) item mapped with another label", 3, True)
def _(tmp):
    ids = _fixture(tmp, entries=[
        {"api": "builtins.str.format", "role": "propagator", "facet": "concat"},
        {"api": "builtins.open", "role": "sink", "facet": "file-read"},
        {"api": "os.system", "role": "sink", "facet": "process-exec"}])
    return ids, None


@case("rule 3 fail: a C64(2) item in the list excluded", 3, True)
def _(tmp):
    ids = _fixture(tmp)
    _append_exclusion(tmp, {"match": "builtins.repr", "as_of": "3.12", "reason": "debug output"})
    return ids + ["builtins.repr"], None


@case("rule 3 fail: another value-class member mapped, even outside the list", 3, True)
def _(tmp):
    ids = _fixture(tmp)
    _append_entry(tmp, {"api": "builtins.list.append", "role": "propagator", "facet": "collection"})
    return ids, None


@case("rule 4 pass: role/facet pairs from the closed vocabulary, both entry forms", 4, False)
def _(tmp):
    ids = _fixture(tmp)
    _append_entry(tmp, {"api": "io.open", "roles": [
        {"role": "sink", "facet": "file-read", "args": [0]},
        {"role": "source", "facet": "file-read", "returns": [0]}]})
    return ids + ["io.open"], None


@case("rule 4 fail: a facet that is not in its role", 4, True)
def _(tmp):
    ids = _fixture(tmp)
    _append_entry(tmp, {"api": "io.open", "roles": [
        {"role": "sink", "facet": "file-read"}, {"role": "source", "facet": "format"}]})
    return ids + ["io.open"], None


@case("rule 5 pass: decisions on listed owners cite a go.yaml line or a roles.yaml rule id", 5, False)
def _(tmp):
    ids = _fixture(tmp)
    _append_entry(tmp, {"api": "logging.Logger.debug", "role": "sink", "facet": "log-write",
                        "note": "log.Logger.Print*, go.yaml L498-L507"})
    _append_exclusion(tmp, {"match": "urllib.parse.urlparse", "as_of": "3.12",
                            "reason": "small-grammar parser over a mapped input (roles.yaml parsers)"})
    return ids + ["logging.Logger.debug", "urllib.parse.urlparse"], None


@case("rule 5 fail: an entry on a listed owner without a citation", 5, True)
def _(tmp):
    ids = _fixture(tmp)
    _append_entry(tmp, {"api": "logging.Logger.debug", "role": "sink", "facet": "log-write", "note": "logs"})
    return ids + ["logging.Logger.debug"], None


@case("rule 5 fail: an exclusion on a listed module without a citation", 5, True)
def _(tmp):
    ids = _fixture(tmp)
    _append_exclusion(tmp, {"match": "json.dumps", "as_of": "3.12", "reason": "encoders, no role"})
    return ids, None      # checked as declared, even with no listed json id


@case("rule 6 pass: the id list holds bare ids only", 6, False)
def _(tmp):
    return _fixture(tmp), None


@case("rule 6 fail: a line carries a count column", 6, True)
def _(tmp):
    return [i + "\t3" if i == "builtins.len" else i for i in _fixture(tmp)], None


@case("rule 6 fail: a header line", 6, True)
def _(tmp):
    return ["# id"] + _fixture(tmp), None


def _commit(tmp, msg):
    if not os.path.isdir(os.path.join(tmp, ".git")):
        _git(tmp, "init", "-q")
    _git(tmp, "add", "-A")
    _git(tmp, "commit", "-q", "--allow-empty", "-m", msg)
    return subprocess.run(["git", "-C", tmp, "rev-parse", "HEAD"], capture_output=True, text=True,
                          check=True).stdout.strip()


@case("rule 7 pass: entry-set unchanged since the given commit", 7, False)
def _(tmp):
    ids = _fixture(tmp)
    return ids, _commit(tmp, "slice 7")


@case("rule 7 fail: entry-set edited after the given commit", 7, True)
def _(tmp):
    ids = _fixture(tmp)
    c = _commit(tmp, "slice 7")
    _append_exclusion(tmp, {"match": "os.getcwd", "as_of": "3.12", "reason": "x"})
    return ids, c


def _write(tmp, rel, text):
    with open(os.path.join(tmp, rel), "w") as fh:
        fh.write(text)


@case("rule 8 pass: feasibility-2.md untracked -> ordering pending", 8, False, want_note="ordering: pending")
def _(tmp):
    ids = _fixture(tmp)
    _commit(tmp, "slice 7")
    _write(tmp, FEASIBILITY_2, "Verdict: GO\n")     # present on disk, not committed
    return ids, None


@case("rule 8 pass: feasibility-2.md added after the last entry-set commit", 8, False)
def _(tmp):
    ids = _fixture(tmp)
    _commit(tmp, "slice 7")
    _write(tmp, FEASIBILITY_2, "Verdict: GO\n")
    _commit(tmp, "slice 8")
    _write(tmp, FEASIBILITY_2, "Verdict: GO (edited)\n")
    _commit(tmp, "slice 8 edit")
    return ids, None


@case("rule 8 fail: entry-set changed after feasibility-2.md was added", 8, True)
def _(tmp):
    ids = _fixture(tmp)
    _commit(tmp, "slice 7")
    _write(tmp, FEASIBILITY_2, "Verdict: STOP\n")
    _commit(tmp, "slice 8")
    _append_exclusion(tmp, {"match": "os.getcwd", "as_of": "3.12", "reason": "x"})
    _commit(tmp, "reclassify after seeing the figure")
    return ids, None


@case("rule 8 fail: feasibility-2.md added in the same commit as the entry-set", 8, True)
def _(tmp):
    ids = _fixture(tmp)
    _write(tmp, FEASIBILITY_2, "Verdict: GO\n")
    _commit(tmp, "both at once")
    return ids, None


@case("rule 9 pass: every exclusion names an exact id", 9, False)
def _(tmp):
    return _fixture(tmp), None


@case("rule 9 fail: a remainder glob exclusion", 9, True)
def _(tmp):
    ids = _fixture(tmp)
    _append_exclusion(tmp, {"match": "builtins.dict.*", "as_of": "3.12", "reason": "general value manipulation"})
    return ids + ["builtins.dict.get"], None


@case("rule 9 fail: a glob covers no id (rule 1 accepts exact ids only)", 1, True)
def _(tmp):
    ids = _fixture(tmp)
    _append_exclusion(tmp, {"match": "builtins.dict.*", "as_of": "3.12", "reason": "general value manipulation"})
    return ids + ["builtins.dict.get"], None


@case("rule 10 pass: the C59 ids mapped with their roles", 10, False)
def _(tmp):
    ids = _fixture(tmp)
    _append_entry(tmp, {"api": "io.BufferedIOBase.read", "role": "source", "facet": "file-read"})
    _append_entry(tmp, {"api": "http.client.HTTPResponse.read", "role": "source", "facet": "network",
                        "note": "roles.yaml response-is-network"})
    _append_entry(tmp, {"api": "logging.Logger.info", "role": "sink", "facet": "log-write",
                        "note": "log.Logger.Print*, go.yaml L498-L507"})
    return ids + ["http.client.HTTPResponse.read", "io.BufferedIOBase.read", "logging.Logger.info"], None


@case("rule 10 fail: a C59 id excluded", 10, True)
def _(tmp):
    ids = _fixture(tmp)
    _append_exclusion(tmp, {"match": "io.BufferedIOBase.read", "as_of": "3.12", "reason": "abstract base"})
    return ids + ["io.BufferedIOBase.read"], None


@case("rule 10 fail: a C59 id mapped with another role", 10, True)
def _(tmp):
    ids = _fixture(tmp)
    _append_entry(tmp, {"api": "logging.Logger.info", "role": "propagator", "facet": "format",
                        "note": "go.yaml L423"})
    return ids + ["logging.Logger.info"], None


@case("rule 10 fail: a C59 id in the list with no decision", 10, True)
def _(tmp):
    return _fixture(tmp) + ["http.client.HTTPResponse.read"], None


def _edit(tmp, key, item):
    p = os.path.join(tmp, ENTRY_SET)
    doc = yaml.safe_load(open(p))
    doc[key].insert(0, item)
    with open(p, "w") as fh:
        yaml.safe_dump(doc, fh, sort_keys=False)


def _append_exclusion(tmp, x):
    _edit(tmp, "exclusions", x)


def _append_entry(tmp, e):
    _edit(tmp, "entries", e)


def self_test():
    bad = 0
    for name, rule, expect_fail, want_note, build in CASES:
        tmp = tempfile.mkdtemp(prefix="t37-")
        try:
            ids, since = build(tmp)
            fails, notes = check(tmp, ids, since)
            got = _rule_fails(fails, rule)
            ok = bool(got) if expect_fail else not fails
            if want_note and not any(want_note in n for n in notes):
                ok, fails = False, fails + [f"no note {want_note!r}"]
            print(f"{'ok  ' if ok else 'BAD '} {name}" + ("" if ok else f" -> {fails or 'no FAIL line'}"))
            bad += not ok
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    if not CASES:
        print("self-test: no cases")
        return 1
    print(f"self-test: {len(CASES) - bad}/{len(CASES)} ok")
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--since")
    ap.add_argument("--ids")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        sys.exit(self_test())
    if a.ids:
        with open(a.ids, encoding="utf-8") as fh:
            lines = fh.read().splitlines()
    else:
        p = subprocess.run([os.path.join(REPO, ".venv-oracle", "bin", "python"), os.path.join(HERE, "entry-ids.py")],
                           cwd=REPO, capture_output=True, text=True)
        if p.returncode != 0:
            print(f"FAIL entry-ids.py exited {p.returncode}: {p.stderr.strip()[-2000:]}")
            sys.exit(1)
        lines = p.stdout.splitlines()
    fails, notes = check(REPO, lines, a.since)
    for line in fails + notes:
        print(line)
    if fails:
        sys.exit(1)
    print("T37 ok")


if __name__ == "__main__":
    main()
