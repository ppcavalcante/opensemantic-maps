#!/usr/bin/env python3
"""
The bundled Express rules' names against the Express map (express-map C4 (4),
C7, C20, C47, C60; js-map's crosscheck-javascript.py is the model, and its
readers are imported, not copied).

    .venv/bin/python docs/plans/express-map/evidence/crosscheck-express.py \\
        --map maps/javascript-ext-express.yaml \\
        --surface coverage/javascript-ext-express-api-surface.txt \\
        --rules-repo ../opengrep/tests/semgrep-rules --sha <40-hex commit>

The rules are read from the pinned commit only, never from the working tree
(C20, C60): the SHA must be 40 hex digits naming a commit of the rules
repository, and that repository's top level (its own repository, as the real
submodule is). The file list is the fixed one: every .yaml/.yml blob under
javascript/express at the commit, plus the two named files, which must exist.
Each blob is read by its hash with `git --no-pager cat-file blob`. Every git
call runs with an environment of exactly five keys, GIT_CONFIG_NOSYSTEM=1, an
empty global config (GIT_CONFIG_GLOBAL, HOME), GIT_NO_LAZY_FETCH=1 and an empty
GIT_ALLOW_PROTOCOL, as `env -i` would give it, so no GIT_DIR, GIT_CONFIG_* or
user config reaches it, a missing object is not fetched from a promisor
remote, and no transport is allowed (the empty list overrides the repository's
own protocol.<name>.allow, which outranks `-c protocol.allow=never`, passed
too); and with --no-replace-objects, so no replace ref in the checkout swaps an
object. Git's output is read through a pipe and never kept past a bound: the
listing stops, and git is killed, at the record after MAX_ENTRIES, or at a
record over MAX_RECORD bytes; a blob read stops one byte past the size
its object header gives; any other call stops past MAX_GIT_OUT bytes. Every
tree path must be UTF-8 and fullmatch [A-Za-z0-9._/-]+. More than MAX_ENTRIES
listed entries are refused. A blob whose header gives over MAX_BLOB bytes is
refused unread, and the headers' sizes are summed against MAX_TOTAL before any
blob is read. Each blob read must hold exactly its header's size and re-hash to
its id, so a header cannot understate the bytes read (trees are not
re-hashed). A rule whose pattern text, joined, is over MAX_RULE_TEXT bytes is
refused. Text from the repository in an error (a path git prints, git's own
stderr) is printed as a Python repr, with no raw control byte. YAML is loaded
with js-map's NoAliasLoader.
After the file list, `entries skipped: link L, submodule S, other O` counts the
listed tree entries not read (other: not .yaml/.yml), and `rules read R, not
JS/TS J, not a mapping M` counts every rule of the files read.

Names are read as js-map's tool reads them (its CHAIN, bindings, metavariable
regex values and expansion), from Express roots only:

  - the express module: a binding of `require('express')` or `import … from
    'express'`, a named import from it, an inline `require('express')`, the
    literal `express`, or a metavariable whose regex values hold `express`;
  - a handler parameter, bound by arity (C20): in `function [name] (p, …)` and
    `(p, …) =>`, 2 parameters are req, res; 3 req, res, next; 4 err, req, res,
    next, read as express.Request, express.Response and express.NextFunction.
    A parameter list with `...` or a rest parameter has no arity and binds
    nothing; a destructured parameter takes its place but binds nothing; a
    type annotation is not read. err binds no Express type;
  - a receiver no import and no handler binds (`$APP.get`): an unbound
    metavariable, whose member is read against every Express id ending in it.

Classes, one line each `<class>\\t<name>\\t<rule files>\\t<disposition>`:

  bound      a member of a bound root that reaches surface ids: one line per
             id with its map state; an open member (`$REQ.$F`) is one name
             `<spelling>.*`, with its ids' states
  absent     a member of a bound root that no spelling takes
             (`express.Request.files`, `surface type express.Request`)
  ambiguous  `$ANY.<member>`: a member of an unbound receiver that some Express
             id ends in; its candidates with their states
  unread     `$ANY.<member>`: a member of an unbound receiver that no Express
             id ends in

The line `counts bound B unread U ambiguous A absent N` sums them: every
Express-rooted name. Before them, `binding` lines give each bound handler
parameter with its rule files, so an overbinding shows. A metavariable root
with `metavariable-regex` values is read once per value: `express` is the
module, any other value is outside. Names on another module's binding, a
literal other than express (`req.x`), a regex value other than express, a
global or an err parameter are no Express names: counted on an `outside:`
line, not read. An open member of
an unbound receiver and a member after a call's `)` are dropped and counted, as
in js-map. The last line is `in-scope names the map cannot classify: N`, N
counting the bound names with an unreviewed id and the ambiguous names with an
unreviewed candidate (js-map C149); an absent or ambiguous name is disposed of
by hand (crosscheck-names.md).

Exit 1 on a SHA that is not 40 hex digits or not a commit, a rules path that is
not its repository's top level, a missing named file, a git failure, no rule
read or no name read, or a map or surface that does not load. Exit 2 on:
  - the listing: more than MAX_ENTRIES entries, a record over MAX_RECORD bytes,
    a tree path that is not UTF-8 or not in [A-Za-z0-9._/-];
  - the blobs: a header over MAX_BLOB bytes, headers over MAX_TOTAL bytes in
    all, a blob that holds more or fewer bytes than its header gives, a blob
    that does not hash to its id, a blob that is not UTF-8 YAML with a `rules`
    list, a YAML alias;
  - the rules: pattern text over MAX_RULE_TEXT bytes, nesting too deep, too
    many readings;
  - any other git output over MAX_GIT_OUT bytes.
"""
import argparse, collections, hashlib, importlib.util, pathlib, re, shutil, subprocess, sys, tempfile

HERE = pathlib.Path(__file__).resolve()
ROOT = HERE.parents[4]
_spec = importlib.util.spec_from_file_location(
    "crosscheck_javascript", ROOT / "docs/plans/js-map/evidence/crosscheck-javascript.py")
assert _spec is not None and _spec.loader is not None
js = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(js)                     # puts build/ on sys.path
import yaml  # noqa: E402
from common import load_map, load_surface, surface_header  # noqa: E402
from coverage import dispositions  # noqa: E402

SHA = re.compile(r"[0-9a-f]{40}")
EXPRESS_DIR = "javascript/express"
NAMED = ("javascript/lang/security/detect-no-csrf-before-method-override.yaml",
         "javascript/sequelize/security/audit/sequelize-injection-express.yaml")
MAX_BLOB = 1_000_000                   # bytes; the largest rule file at f0a382de is far below
MAX_ENTRIES = 500                      # listed tree entries; f0a382de lists 92 (47 read)
MAX_TOTAL = 10_000_000                 # bytes over all blobs read
MAX_RULE_TEXT = 65_536                 # bytes of one rule's joined pattern text
MAX_RECORD = 4_096                     # bytes of one ls-tree record; f0a382de's longest is far below
MAX_GIT_OUT = 65_536                   # bytes of any other git stdout (a path, a SHA, a size)
MAX_ERR = 4_096                        # bytes of git's stderr put in a message
PATH = re.compile(r"[A-Za-z0-9._/-]+")
CLASSES = ("bound", "absent", "ambiguous", "unread")
MODULE = "express"
# a handler's parameters by arity (C20); None is err, which is no Express type
ARITY = {2: ("Request", "Response"), 3: ("Request", "Response", "NextFunction"),
         4: (None, "Request", "Response", "NextFunction")}
# `function [name|...] (params)` and `(params) [: T] =>`; params hold no parentheses
FUNCTION = re.compile(r"\bfunction\b\s*\*?\s*(?:\.\.\.|\$?[A-Za-z_]\w*)?\s*\(([^()]*)\)")
ARROW = re.compile(r"\(([^()]*)\)\s*(?::\s*[^=;{}()]*?)?=>")
PARAM = re.compile(r"(\$?[A-Za-z_]\w*)\s*(?:\?\s*)?(?:[:=].*)?", re.S)


class Refused(Exception):
    """exit 1: the input is not the pinned rules as C60 states them"""


class Unsafe(Exception):
    """exit 2: a blob the reader will not load"""


class Over(Unsafe):
    """exit 2: git's output passed a bound (`kind`: "bytes" or "record") and git was killed"""

    def __init__(self, message, kind):
        super().__init__(message)
        self.kind = kind


def git(repo, *args, empty, limit=MAX_GIT_OUT, records=None, record_max=None):
    """run git on `repo` with only GIT_CONFIG_NOSYSTEM=1, an empty global
    config, an empty HOME, GIT_NO_LAZY_FETCH=1 and an empty GIT_ALLOW_PROTOCOL
    in its environment, with protocol.allow=never (a promisor remote in the
    repository's config would otherwise run a transport for a missing object;
    its protocol.<name>.allow=always outranks the -c, not the empty list), and
    no replace refs (a `git replace` in the checkout would hand out other
    objects).

    stdout is read through a pipe and never kept past a bound. Past `limit`
    bytes, or with `records` set at a record (ended or not) over `record_max`
    bytes, git is killed and Over raised. With `records` set, the read stops (and git
    is killed) once that many NUL-ended records are read, and those records are
    returned. Refused on a nonzero exit of a git that was not stopped, with the
    first MAX_ERR bytes of its stderr as a repr"""
    exe = shutil.which("git")
    if not exe:
        raise Refused("git not found")
    env = {"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": str(empty / "gitconfig"), "HOME": str(empty),
           "GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": ""}
    argv = [exe, "-c", "protocol.allow=never", "--no-pager", "--no-replace-objects", "-C", str(repo), *args]
    out = bytearray()
    ends = start = 0                     # NUL-ended records read; where the open record starts
    stopped = over = None
    with tempfile.TemporaryFile() as err:
        proc = subprocess.Popen(argv, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=err)
        assert proc.stdout is not None
        try:
            while stopped is None:
                chunk = proc.stdout.read1(65_536)
                if not chunk:
                    break
                at = len(out)
                out += chunk
                if records is not None:
                    i = out.find(b"\0", at)
                    while i != -1 and ends < records and over is None:
                        if record_max is not None and i - start > record_max:
                            over = "record"
                        ends, start = ends + 1, i + 1
                        i = out.find(b"\0", start)
                    if over is None and ends == records:
                        del out[start:]
                        stopped = "records"
                    elif over is None and record_max is not None and len(out) - start > record_max:
                        over = "record"
                    if over is not None:
                        stopped = over
                if stopped is None and len(out) > limit:
                    stopped = over = "bytes"
        finally:
            if stopped is not None:
                proc.kill()
            proc.stdout.close()
            proc.wait()
        if over == "record":
            raise Over(f"git {args[0]}: a record over the {record_max}-byte bound", over)
        if over == "bytes":
            raise Over(f"git {args[0]}: output over the {limit}-byte bound", over)
        if proc.returncode and stopped is None:
            err.seek(0)
            raise Refused(f"git {' '.join(args)}: {err.read(MAX_ERR).decode(errors='replace').strip()!r}")
    return bytes(out)


def pinned_blobs(repo, sha):
    """([(path, blob hash, text)] of the fixed list at `sha`, sorted by path;
    the listed entries not read, by kind: link, submodule, other)"""
    if not SHA.fullmatch(sha):
        raise Refused(f"--sha {sha!r}: not a full 40-hex commit SHA")
    with tempfile.TemporaryDirectory() as d:
        empty = pathlib.Path(d)
        (empty / "gitconfig").write_text("")
        top = git(repo, "rev-parse", "--show-toplevel", empty=empty).decode(errors="surrogateescape").strip()
        if pathlib.Path(top).resolve() != pathlib.Path(repo).resolve():
            raise Refused(f"{repo}: not the top level of its repository ({top!r})")
        got = git(repo, "rev-parse", "--verify", "--end-of-options", f"{sha}^{{commit}}", empty=empty).decode().strip()
        if got != sha:
            raise Refused(f"--sha {sha}: names commit {got}")
        entries = {}
        skipped = collections.Counter({"link": 0, "submodule": 0, "other": 0})
        listed = 0                                  # every tree entry listed, read or skipped
        for spec in (EXPRESS_DIR, *NAMED):
            try:
                listing = git(repo, "ls-tree", "-r", "-z", "--full-tree", sha, "--", spec, empty=empty,
                              records=MAX_ENTRIES - listed + 1, record_max=MAX_RECORD,
                              limit=(MAX_ENTRIES + 1) * (MAX_RECORD + 1))
            except Over as e:
                raise Unsafe(f"{sha}: a tree record over the {MAX_RECORD}-byte bound" if e.kind == "record"
                             else f"{sha}: {e}") from None
            for item in listing.split(b"\0"):
                if not item:
                    continue
                listed += 1
                if listed > MAX_ENTRIES:
                    raise Unsafe(f"{sha}: {listed} entries, over the {MAX_ENTRIES}-entry cap")
                try:
                    meta, _, path = item.decode().partition("\t")
                except UnicodeDecodeError:
                    raise Unsafe(f"a tree path that is not UTF-8: {item!r}") from None
                if not PATH.fullmatch(path):
                    raise Unsafe(f"a tree path outside [A-Za-z0-9._/-]: {path!r}")
                mode, kind, obj = meta.split()
                if path.endswith((".yaml", ".yml")) and kind == "blob" and mode in ("100644", "100755"):
                    entries[path] = obj
                else:
                    skipped["link" if mode == "120000" else "submodule" if mode == "160000" else "other"] += 1
        missing = [p for p in NAMED if p not in entries]
        if missing:
            raise Refused(f"{sha}: no blob {', '.join(missing)}")
        total, sizes = 0, {}
        for path, obj in sorted(entries.items()):
            size = sizes[path] = int(git(repo, "cat-file", "-s", obj, empty=empty))
            if size > MAX_BLOB:
                raise Unsafe(f"{path}: {size} bytes, over the {MAX_BLOB}-byte cap")
            total += size
            if total > MAX_TOTAL:
                raise Unsafe(f"{sha}: over the {MAX_TOTAL}-byte total cap at {path}")
        out = []
        for path, obj in sorted(entries.items()):
            try:
                data = git(repo, "cat-file", "blob", obj, empty=empty, limit=sizes[path])
            except Over:
                raise Unsafe(f"{path}: blob {obj} holds more than the {sizes[path]} bytes its header gives") from None
            if len(data) != sizes[path]:
                raise Unsafe(f"{path}: blob {obj} holds {len(data)} bytes, not the {sizes[path]} its header gives")
            if hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest() != obj:
                raise Unsafe(f"{path}: blob {obj} does not hash to its id")
            try:
                out.append((path, obj, data.decode("utf-8")))
            except UnicodeDecodeError:
                raise Unsafe(f"{path}: not UTF-8") from None
        return out, skipped


def rules_of(blobs):
    """([(path, rule)] of every JavaScript or TypeScript rule, the count of
    rules with no JavaScript or TypeScript language, the count of rules that
    are no mapping); Unsafe on a blob that does not load as a rules document"""
    out, not_js, not_mapping = [], 0, 0
    for path, _, text in blobs:
        try:
            doc = yaml.load(text, Loader=js.NoAliasLoader)
        except RecursionError:
            raise js.TooDeep(path) from None
        except js.AliasRefused as e:
            raise js.AliasRefused(f"{path}: {e}") from None
        except yaml.YAMLError as e:
            raise Unsafe(f"{path}: not YAML: {e}") from None
        if not isinstance(doc, dict) or not isinstance(doc.get("rules"), list):
            raise Unsafe(f"{path}: no `rules` list")
        for r in doc["rules"]:
            if not isinstance(r, dict):
                not_mapping += 1
                continue
            langs = r.get("languages")
            langs = [langs] if isinstance(langs, str) else langs
            if isinstance(langs, list) and js.JS_LANGS & {str(l).lower() for l in langs}:
                out.append((path, r))
            else:
                not_js += 1
    return out, not_js, not_mapping


def params(text):
    """a parameter list split at its top-level commas"""
    out, depth, cur = [], 0, ""
    for ch in text:
        depth += ch in "{[<" and 1 or ch in "}]>" and -1 or 0
        if ch == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    return out + [cur.strip()] if cur.strip() or out else out


def handlers(plain):
    """[(parameter, Express type or None for err)] of every handler with an
    arity C20 binds: no `...` or rest parameter; a destructured one takes its
    place and binds nothing"""
    out = []
    for rx in (FUNCTION, ARROW):
        for text in rx.findall(plain):
            ps = params(text)
            if len(ps) not in ARITY or any(p.startswith("...") for p in ps):
                continue
            for p, role in zip(ps, ARITY[len(ps)]):
                m = PARAM.fullmatch(p)
                if m:
                    out.append((m.group(1), role))
    return out


def read(res, head, members):
    """the reading of `members` below the Express spelling `head` (() for the
    module, ("Request",) for a handler's req)"""
    if members == [js.WILD]:
        return res.wild(MODULE, list(head))
    if members[-1] == js.WILD:                      # an open member below a named one
        members = members[:-1]
    n, ids = res.longest(MODULE, list(head) + members)
    if n > len(head):
        return [("ids", frozenset(ids))]
    where = f"surface type {MODULE}.{'.'.join(head)}" if head else f"surface module {MODULE}"
    return [("absent", ".".join([MODULE, *head, members[0]]), where)]


def rule_names(rule, res, tails, where="?"):
    """the readings of one rule's Express names: ("ids", ids), ("wild", name,
    ids), ("absent", name, where), ("ambiguous", name, ids), ("unread", name),
    ("binding", parameter, type), ("outside", chain), ("dropped-open", chain)
    or ("dropped-call", chain)"""
    code = []
    js.strings(rule, code)
    text = "\n".join(code)
    if len(text.encode()) > MAX_RULE_TEXT:
        raise Unsafe(f"{where}: rule {rule.get('id')}: pattern text over the {MAX_RULE_TEXT}-byte cap")
    values = js.regex_values(rule, {})

    def modules(m):
        return [js.module_name(v) for v in values.get(m, ())] if js.is_mv(m) else [js.module_name(m)]
    binds = collections.defaultdict(set)            # a root -> {Express spelling below the module}
    other = set()                                   # roots bound to another module
    out = []
    for rx in (js.BIND_REQUIRE, js.BIND_IMPORT):
        for v, m in rx.findall(text):
            for x in modules(m):
                (binds[v].add(()) if x == MODULE else other.add(v))
    for rx, sep in ((js.NAMED_IMPORT, " as "), (js.NAMED_REQUIRE, ":")):
        for items, m in rx.findall(text):
            for item in filter(None, (i.strip() for i in items.split(","))):
                member, _, local = (x.strip() for x in item.partition(sep))
                if not re.fullmatch(r"[A-Za-z_]\w*", member):
                    continue
                for x in modules(m):
                    if x == MODULE:
                        binds[local or member].add((member,))
                        out += read(res, (), [member])
                    else:
                        other.add(local or member)
    inline = []

    def placeholder(mo):
        inline.append(mo.group(1))
        root = f"__require{len(inline) - 1}__"
        for x in modules(inline[-1]):
            (binds[root].add(()) if x == MODULE else other.add(root))
        return root
    plain = re.sub(js.QUOTED, '""', js.REQUIRE.sub(placeholder, text))
    errs = set()
    for p, role in handlers(plain):
        out.append(("binding", p, f"{MODULE}.{role}" if role else "-"))
        (binds[p].add((role,)) if role else errs.add(p))
    for chain in js.AFTER_CALL.findall(plain):
        out.append(("dropped-call", ".".join(x for x in re.sub(r"\s+", "", chain).split(".") if x)))
    for root, rest in js.CHAIN.findall(plain):
        raw = [x for x in re.sub(r"\s+", "", rest).split(".") if x]
        if not raw:
            continue
        if root == MODULE and not js.is_mv(root) and root not in other:
            binds[root].add(())
        if root in binds:
            for members in js.expand(raw, values, len(binds[root])):
                got = [x for head in sorted(binds[root]) for x in read(res, head, members)]
                out += [x for x in got if x[0] != "absent"] or got
        elif js.is_mv(root) and root in values:
            # a root that takes regex values: each value is a written root, the
            # module when it is `express` (js-map's `written`), else outside
            for v in values[root]:
                if v == MODULE:
                    out += [x for members in js.expand(raw, values) for x in read(res, (), members)]
                else:
                    out.append(("outside", f"{v}.{raw[0]}"))
        elif js.is_mv(root) and not ({root} & (other | errs)):
            if js.is_mv(raw[0]) and raw[0] not in values:
                out.append(("dropped-open", f"{root}.{raw[0]}"))   # nothing to read on either side
                continue
            for members in js.expand(raw, values):
                ids = tails.get(members[0], frozenset())
                out.append(("ambiguous", f"$ANY.{members[0]}", ids) if ids else ("unread", f"$ANY.{members[0]}"))
        else:
            out.append(("outside", f"{root}.{raw[0]}"))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("--map", required=True)
    ap.add_argument("--surface", required=True)
    ap.add_argument("--rules-repo", required=True)
    ap.add_argument("--sha", required=True)
    a = ap.parse_args(argv)
    try:
        doc = load_map(a.map)
        surface = load_surface(a.surface)
        disp = dispositions(doc, surface)
        res = js.Resolver(surface, surface_header(a.surface)[1])
        tails = collections.defaultdict(set)          # a member -> the Express ids ending in it
        for sid in surface:
            tails[sid.rpartition(".")[2]].add(sid)
    except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError) as e:
        print(f"error: the map or surface does not load: {type(e).__name__}: {e}", file=sys.stderr)
        return 1
    try:
        blobs, skipped = pinned_blobs(a.rules_repo, a.sha)
        rules, not_js, not_mapping = rules_of(blobs)
        readings = [(path, rule_names(r, res, tails, path)) for path, r in rules]
    except Refused as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    except Unsafe as e:
        print(f"error: {e}: refused", file=sys.stderr)
        return 2
    except (js.TooDeep, RecursionError) as e:
        print(f"error: {e}: nesting too deep to read", file=sys.stderr)
        return 2
    except js.TooMany as e:
        print(f"error: {e}: too many readings", file=sys.stderr)
        return 2
    except js.AliasRefused as e:
        print(f"error: {e}: a YAML alias is refused", file=sys.stderr)
        return 2
    if not rules:
        print(f"error: {a.sha}: no JavaScript or TypeScript rule in the fixed list", file=sys.stderr)
        return 1
    found = collections.defaultdict(set)              # (class, name, disposition) -> rule files
    bindings = collections.defaultdict(set)           # (parameter, type) -> rule files
    outside, dropped_open, dropped_call = set(), set(), set()
    open_ = set()
    for path, got in readings:
        for reading in got:
            if reading[0] == "binding":
                bindings[reading[1:]].add(path)
            elif reading[0] == "ids":
                for sid in reading[1]:
                    found[("bound", sid, disp[sid][0])].add(path)
                    if disp[sid][0] == "unreviewed":
                        open_.add(("bound", sid))
            elif reading[0] == "wild":
                _, name, ids = reading
                states = collections.Counter(disp[i][0] for i in ids)
                found[("bound", name, f"{len(ids)} ids: mapped {states['mapped']}, "
                       f"excluded {states['excluded']}, unreviewed {states['unreviewed']}")].add(path)
                if states["unreviewed"]:
                    open_.add(("bound", name))
            elif reading[0] == "absent":
                found[("absent", reading[1], reading[2])].add(path)
            elif reading[0] == "ambiguous":
                _, name, ids = reading
                found[("ambiguous", name, ",".join(f"{i}={disp[i][0]}" for i in sorted(ids)))].add(path)
                if any(disp[i][0] == "unreviewed" for i in ids):
                    open_.add(("ambiguous", name))
            elif reading[0] == "unread":
                found[("unread", reading[1], "no Express id ends in it")].add(path)
            elif reading[0] == "outside":
                outside.add(reading[1])
            elif reading[0] == "dropped-open":
                dropped_open.add(reading[1])
            elif reading[0] == "dropped-call":
                dropped_call.add(reading[1])
    if not found:
        print(f"error: {a.sha}: {len(rules)} rules, but no Express name read — nothing was cross-checked",
              file=sys.stderr)
        return 1
    print(f"rules {a.sha}")
    for path, obj, _ in blobs:
        print(f"file\t{obj}\t{path}")
    print(f"files {len(blobs)}")
    print(f"entries skipped: link {skipped['link']}, submodule {skipped['submodule']}, other {skipped['other']}")
    print(f"rules read {len(rules)}, not JS/TS {not_js}, not a mapping {not_mapping}")
    for p, t in sorted(bindings):
        print(f"binding\t{p}\t{t}\t{','.join(sorted(bindings[(p, t)]))}")
    print(f"outside: names on another module, a literal, a global or an err parameter\t{len(outside)}")
    print(f"dropped: open members of an unbound receiver\t{len(dropped_open)}")
    print(f"dropped: members after a call result\t{len(dropped_call)}")
    for c, name, state in sorted(found, key=lambda k: (CLASSES.index(k[0]), k[1])):
        print(f"{c}\t{name}\t{','.join(sorted(found[(c, name, state)]))}\t{state}")
    n = collections.Counter(k[0] for k in found)
    print(f"counts bound {n['bound']} unread {n['unread']} ambiguous {n['ambiguous']} absent {n['absent']}")
    print(f"in-scope names the map cannot classify: {len(open_)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
