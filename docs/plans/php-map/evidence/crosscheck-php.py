#!/usr/bin/env python3
"""
The bundled PHP rules' names against the PHP map (php-map C5 (4), C30; the git
reader is express-map's crosscheck-express.py, copied, and the name reader is
on the model of java-map's crosscheck-java.py).

    .venv/bin/python -I docs/plans/php-map/evidence/crosscheck-php.py \\
        --rules ../opengrep/tests/semgrep-rules --sha <40-hex commit> \\
        --surface coverage/php-api-surface.txt --map maps/php.yaml

The rules are read from the pinned commit only, never from the working tree
(express-map C20, C60): the SHA must be 40 hex digits naming a commit of the
rules repository, and that repository's top level (its own repository, as the
real submodule is). The file list is the fixed one: every .yaml/.yml blob
under php/lang at the commit (C30; php/laravel, php/symfony,
php/wordpress-plugins and php/doctrine are framework rules, out of the map's
scope), listed with `git ls-tree -r -t`, so every tree is a record too: a
tree is counted toward MAX_ENTRIES, neither read nor skipped, and a tree of
empty trees cannot keep git walking past the cap with nothing printed. Each
blob is read by its hash with `git --no-pager cat-file blob`.
Every git call runs with an environment of exactly five keys,
GIT_CONFIG_NOSYSTEM=1, an empty global config (GIT_CONFIG_GLOBAL, HOME),
GIT_NO_LAZY_FETCH=1 and an empty GIT_ALLOW_PROTOCOL, as `env -i` would give
it, so no GIT_DIR, GIT_CONFIG_* or user config reaches it, a missing object is
not fetched from a promisor remote, and no transport is allowed (the empty list
overrides the repository's own protocol.<name>.allow, which outranks
`-c protocol.allow=never`, passed too); and with --no-replace-objects, so no
replace ref in the checkout swaps an object. Git's output is read through a
pipe and never kept past a bound: the listing stops, and git is killed, at the
record after MAX_ENTRIES, or at a record over MAX_RECORD bytes; a blob read
stops one byte past the size its object header gives; any other call stops
past MAX_GIT_OUT bytes. Every tree path must be UTF-8 and fullmatch
[A-Za-z0-9._/-]+. More than MAX_ENTRIES listed entries are refused. A blob
whose header gives over MAX_BLOB bytes is refused unread, and the headers'
sizes are summed against MAX_TOTAL before any blob is read. Each blob read must
hold exactly its header's size and re-hash to its id, so a header cannot
understate the bytes read (trees are not re-hashed). A rule whose pattern
strings and metavariable regexes are over MAX_RULE_TEXT bytes together is
refused. Text from the repository in an error is printed escaped, with no raw
control or format character: a path git prints and git's own stderr as a
Python repr, a YAML error's or alias refusal's message (it quotes the file's
line) and a rule id with ascii(). YAML is loaded with js-map's NoAliasLoader.
After the file list, `entries skipped: link L, submodule S, other O` counts the
listed tree entries not read (other: not .yaml/.yml), and `rules read R, not
PHP P, not a mapping M` counts every rule of the files read.

Pattern text is every string of a rule outside js-map's SKIP keys: `pattern`,
`patterns`, `pattern-either`, `pattern-inside`, `pattern-not`,
`pattern-not-inside`, the taint keys (`pattern-sources`, `-sinks`,
`-sanitizers`, `-propagators`) and `metavariable-pattern`'s patterns. A
negative pattern counts: it names a call the rule treats as safe, a guard or a
sanitizer the map must classify too. Not read: `message`, `metadata`, `fix`,
`pattern-regex` and `pattern-not-regex` (a regex over source text, not a
parsed name), `metavariable-comparison`. A `metavariable-regex` is read only
where its metavariable stands in a name position (below). Quoted literals are
blanked before names are read, after their stream URLs are taken, one pattern
string at a time; a string left with an unmatched quote (`// don't` in a
comment) is counted and read with that quote ignored. From the rest are read:

  - a call `name(` or `\\name(` (a function, or one of the call-like
    constructs `eval`, `include`, `include_once`, `require`, `require_once`,
    `print`, `echo`, `exit`/`die`; those are read with or without the
    parentheses, and a backtick `...` is the backtick construct); PHP
    keywords (`if`, `function`, `array`, ...) are syntax, not names, and the
    name of a declaration `function f(` is none;
  - `new C(` (the class C), and `C::m(` / `C::$p` (a static member of C);
    `C::NAME` and `C::class` are class constants, counted, not read (C4);
  - `$V->m(` / `$V->p` on a receiver the pattern binds, by `$V = new C(` or a
    typed parameter `(C $V` (C no scalar or pseudo type, such as `int`, and no
    construct, such as `print`), read as C's member (through `bases=`); on any
    other receiver read against every surface member ending in it;
  - a superglobal or predefined variable spelled as a surface id (`$_GET`);
  - a quoted literal `scheme://...`, read as the stream id that is its longest
    case-insensitive prefix (C34).

A metavariable in a name position (a call's head `$F(`, a member `->$M(`,
`::$M(`, a class `new $C(`) takes values: each `metavariable-regex` on it is
matched against the surface names of that position, and each bare name a
`metavariable-pattern` on it lists is read as written there. How a regex is
matched follows what was measured on the pinned engine (slice-16.md and its fix
rounds 1 and 2): anchored at the start only; case-sensitively, against the
names as the surface declares them, for a class, a method and a function; and a
call head's regex is given the whole callee text, receiver included (`exec`,
`$pdo->exec`, `$a->b->exec`, `PDO::exec`, a namespaced class with spaces for
its separators, `\\Uri WhatWg Url::parse`). So `$F(`'s regex is matched
against the function and construct names, and against each surface method m's
callee spellings, `$x->m`, `$this->m`, `$x?->m`, `C::m`, `NS C::m` and
`\\NS C::m` (C the declaring class); a method whose spelling it takes is read
as `$ANY->m` (the surface marks no method static). A regex naming another
receiver variable (`\\$pdo->exec`) takes none of these spellings. Python's re
stands for the engine's PCRE. Each name position with values is read once per
rule (a member once per receiver); the run's readings from values count toward
MAX_READINGS, and each rule's readings are folded into the classes as it is
read. All regex compiling and matching in a run shares MAX_MATCH_SECONDS,
enforced by an interval timer. A metavariable in a name position with no values is an
open name, dropped and counted. A member after a call's `)` is dropped and
counted, as in express-map.

Classes, one line each `<class>\\t<name>\\t<rule files>\\t<disposition>`:

  bound      a name that reaches one surface id: the id with its map state
  absent     a name no surface id takes (`esc_html`, `Html::escape`, a regex
             matching no surface name, a stream literal no id prefixes)
  ambiguous  a name with several candidate ids (a bare function in several
             modules), or `$ANY->m` / `$ANY::m`: a member of an unbound
             receiver that some surface member ends in, even with one
             candidate; its candidates with their states
  unread     `$ANY->m` / `$ANY::m` with no surface member ending in m, or a
             name-position regex Python cannot compile

The line `counts bound B unread U ambiguous A absent N` sums them. Before them,
`binding` lines give each bound receiver with its rule files, and the counts of
constants, dropped names and pattern strings with an unmatched quote. The last line is `in-scope names the map cannot
classify: N`, N counting the bound names with an unreviewed id and the
ambiguous names with an unreviewed candidate (js-map C149); an absent, unread
or ambiguous name is disposed of by hand (crosscheck-names.md).

Exit 1 on a SHA that is not 40 hex digits or not a commit, a rules path that is
not its repository's top level, a git failure, no PHP rule read or no name
read, or a map or surface that does not load. Exit 2 on:
  - the listing: more than MAX_ENTRIES entries, a record over MAX_RECORD bytes,
    a tree path that is not UTF-8 or not in [A-Za-z0-9._/-];
  - the blobs: a header over MAX_BLOB bytes, headers over MAX_TOTAL bytes in
    all, a blob that holds more or fewer bytes than its header gives, a blob
    that does not hash to its id, a blob that is not UTF-8 YAML with a `rules`
    list, a YAML alias;
  - the rules: pattern text and regexes over MAX_RULE_TEXT bytes, a
    name-position regex over MAX_REGEX bytes, nesting too deep, a rule's
    metavariable values giving over MAX_READINGS readings in the run, regex
    compiling and matching past MAX_MATCH_SECONDS;
  - any other git output over MAX_GIT_OUT bytes.
"""
import argparse, collections, hashlib, importlib.util, pathlib, re, shutil, signal, subprocess, sys, tempfile, time

HERE = pathlib.Path(__file__).resolve()
ROOT = HERE.parents[4]
_spec = importlib.util.spec_from_file_location(
    "crosscheck_javascript", ROOT / "docs/plans/js-map/evidence/crosscheck-javascript.py")
assert _spec is not None and _spec.loader is not None
js = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(js)                     # puts build/ on sys.path
import yaml  # noqa: E402
from common import load_map, load_surface  # noqa: E402
from coverage import dispositions  # noqa: E402

SHA = re.compile(r"[0-9a-f]{40}")
RULES_DIR = "php/lang"
MAX_BLOB = 1_000_000                   # bytes; php/lang's largest rule file at f0a382de is 8,648
MAX_ENTRIES = 500                      # listed tree entries; f0a382de lists 68 under php/lang (34 read)
MAX_TOTAL = 10_000_000                 # bytes over all blobs read
MAX_RULE_TEXT = 65_536                 # bytes of one rule's joined pattern text
MAX_RECORD = 4_096                     # bytes of one ls-tree record; f0a382de's longest is far below
MAX_GIT_OUT = 65_536                   # bytes of any other git stdout (a path, a SHA, a size)
MAX_ERR = 4_096                        # bytes of git's stderr put in a message
MAX_REGEX = 256                        # bytes of a name-position regex; php/lang's longest at f0a382de is 58
MAX_MATCH_SECONDS = 30                 # seconds of name-position regex compiling and matching over the whole run
MAX_READINGS = 20_000                  # readings the run's metavariable values give (express's js.TooMany);
                                       # f0a382de gives 74 (510 readings of all kinds); a regex taking
                                       # every function and method callee spelling gives 3,899
PATH = re.compile(r"[A-Za-z0-9._/-]+")
CLASSES = ("bound", "absent", "ambiguous", "unread")

# the call-like constructs (C4; tools/oracle/php/constructs.tsv); `die` is exit's other spelling
CONSTRUCTS = {"eval": "eval", "include": "include", "include_once": "include_once", "require": "require",
              "require_once": "require_once", "print": "print", "echo": "echo", "exit": "exit", "die": "exit"}
# PHP keywords that take parentheses or stand before a name: syntax, not API names
SYNTAX = {"abstract", "and", "array", "as", "break", "callable", "case", "catch", "class", "clone", "const",
          "continue", "declare", "default", "do", "else", "elseif", "enddeclare", "endfor", "endforeach",
          "endif", "endswitch", "endwhile", "enum", "extends", "final", "finally", "fn", "for", "foreach",
          "function", "global", "goto", "if", "implements", "instanceof", "insteadof", "interface", "list",
          "match", "namespace", "new", "or", "parent", "private", "protected", "public", "readonly", "return",
          "self", "static", "switch", "throw", "trait", "try", "use", "var", "while", "xor", "yield",
          "true", "false", "null"}
QUOTED = re.compile(r"""'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*\"""", re.S)
# a stream URL literal: printable ASCII but quotes and backticks, so a name never holds a raw control byte
STREAM = re.compile(r"[A-Za-z][A-Za-z0-9.+-]*://[!#-&(-_a-~]{0,200}")
IDENT = re.compile(r"\\?[A-Za-z_][\w\\]*")
# one token at a time, in this order of preference at each position
TOKEN = re.compile(r"""
    (?P<arrow>(?:\?->|->|::)\s*(?P<mname>\$?[A-Za-z_]\w*)(?P<mcall>\s*\()?)
  | (?P<new>\bnew\s+(?P<nclass>\\?[A-Za-z_][\w\\]*|\$[A-Za-z_]\w*))
  | (?P<var>\$[A-Za-z_]\w*)(?P<vcall>\s*\()?
  | (?P<name>\\?[A-Za-z_][\w\\]*)(?P<call>\s*\()?
  | (?P<close>[)\]])
""", re.X)
BIND_NEW = re.compile(r"(\$[A-Za-z_]\w*)\s*=\s*new\s+(\\?[A-Za-z_][\w\\]*)")
BIND_TYPED = re.compile(r"[(,]\s*\??(\\?[A-Za-z_][\w\\]*)\s+&?(?:\.\.\.)?(\$[A-Za-z_]\w*)")
CLASS_KINDS = ("class", "interface", "trait", "enum")
BS = chr(92)                                       # the namespace separator
# words before a `$v` that are no class: scalar and pseudo types, and the constructs (`(print $X`)
NOT_A_CLASS = {"int", "string", "bool", "float", "mixed", "iterable", "object", "void", "never", "array",
               "callable", "self", "static", "parent", "null", "false", "true", *CONSTRUCTS}


class Refused(Exception):
    """exit 1: the input is not the pinned rules as C60 states them"""


class Unsafe(Exception):
    """exit 2: a blob the reader will not load"""


class Slow(Unsafe):
    """exit 2: name-position regex matching ran past MAX_MATCH_SECONDS"""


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
        try:
            # -t lists each tree too, so a tree of empty trees fills the record cap and git is killed
            listing = git(repo, "ls-tree", "-r", "-t", "-z", "--full-tree", sha, "--", RULES_DIR, empty=empty,
                          records=MAX_ENTRIES + 1, record_max=MAX_RECORD,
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
            if kind == "tree":
                continue                             # a directory: listed (and capped), not an entry skipped
            if path.endswith((".yaml", ".yml")) and kind == "blob" and mode in ("100644", "100755"):
                entries[path] = obj
            else:
                skipped["link" if mode == "120000" else "submodule" if mode == "160000" else "other"] += 1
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
    """([(path, rule)] of every PHP rule, the count of rules with no PHP
    language, the count of rules that are no mapping); Unsafe on a blob that
    does not load as a rules document"""
    out, not_php, not_mapping = [], 0, 0
    for path, _, text in blobs:
        try:
            doc = yaml.load(text, Loader=js.NoAliasLoader)
        except RecursionError:
            raise js.TooDeep(path) from None
        except js.AliasRefused as e:                 # its message and YAML's quote the file's line: ascii()
            raise js.AliasRefused(f"{path}: {ascii(str(e))}") from None
        except yaml.YAMLError as e:
            raise Unsafe(f"{path}: not YAML: {ascii(str(e))}") from None
        if not isinstance(doc, dict) or not isinstance(doc.get("rules"), list):
            raise Unsafe(f"{path}: no `rules` list")
        for r in doc["rules"]:
            if not isinstance(r, dict):
                not_mapping += 1
                continue
            langs = r.get("languages")
            langs = [langs] if isinstance(langs, str) else langs
            if isinstance(langs, list) and "php" in {str(l).lower() for l in langs}:
                out.append((path, r))
            else:
                not_php += 1
    return out, not_php, not_mapping


class Index:
    """the surface's names by the position a rule writes them in, lower-cased
    where PHP compares them case-insensitively (functions, classes, members)"""

    def __init__(self, surface):
        self.surface = surface
        self.functions = collections.defaultdict(set)   # name -> function and construct ids
        self.classes = collections.defaultdict(set)     # Class (namespace kept) -> class-like ids
        self.methods = collections.defaultdict(set)     # member -> method ids
        self.properties = collections.defaultdict(set)  # member -> property ids (and methods with also=property)
        self.variables = {}                             # $_GET -> superglobals.$_GET
        self.streams = []                               # (url, id)
        self.matched = {}                               # (regex, position) -> the names it takes
        self.taken = 0                                  # readings from metavariable values so far, in the run
        self.spent = 0.0                                # seconds of regex matching so far
        # the names as the surface declares them, by position: a name-position
        # regex is matched against these, case-sensitively, as the engine matches
        # the name as written (slice-16.md, fix round 1)
        self.spelled = {"function": set(CONSTRUCTS), "class": set(), "method": set()}
        # a method's callee spellings, as the engine gives a call head's regex the
        # whole callee text (slice-16.md, fix round 2): `$x->m`, `$this->m`,
        # `$x?->m`, and `C::m` with C short, in full with spaces for the namespace
        # separators, and that with a leading backslash -> the method names
        self.callee = collections.defaultdict(set)
        for sid, s in surface.items():
            if s.kind == "function":
                self.functions[s.name.lower()].add(sid)
                self.spelled["function"].add(s.name)
            elif s.kind in CLASS_KINDS:
                self.classes[s.name.lower()].add(sid)
                self.spelled["class"].add(s.name)
            elif s.kind in ("method", "property"):
                tail = s.member.lower()
                if s.kind == "method":
                    self.methods[tail].add(sid)
                    self.spelled["method"].add(s.member)
                    cls = sid[:-len(s.member) - 1].split(".", 1)[1]
                    full = cls.replace(BS, " ")
                    for spelling in (f"$x->{s.member}", f"$this->{s.member}", f"$x?->{s.member}",
                                     f"{cls.rpartition(BS)[2]}::{s.member}", f"{full}::{s.member}",
                                     f"{BS}{full}::{s.member}"):
                        self.callee[spelling].add(s.member)
                if s.kind == "property" or "also=property" in s.detail:
                    self.properties[tail].add(sid)
            elif s.kind == "variable":
                self.variables[s.name] = sid
            elif s.kind == "stream":
                self.streams.append((s.name.lower(), sid))
        for spelling, construct in CONSTRUCTS.items():
            if f"language.{construct}" in surface:
                self.functions[spelling].add(f"language.{construct}")

    def bases(self, cid):
        """`cid` and every class-like its `bases=` reach"""
        seen, todo = [], [cid]
        while todo:
            c = todo.pop(0)
            if c in seen or c not in self.surface:
                continue
            seen.append(c)
            for part in self.surface[c].detail.split(";"):
                if part.startswith("bases="):
                    todo += part[len("bases="):].split(",")
        return seen

    def member(self, cid, name, call):
        """the id of `name` on the class-like `cid` or a base, or None"""
        for c in self.bases(cid):
            for sid in self.methods.get(name.lower(), ()) if call else self.properties.get(name.lower(), ()):
                if sid.rpartition(".")[0] == c:
                    return sid
        return None

    def stream(self, literal):
        """the stream id that is the literal's longest case-insensitive prefix, or None"""
        hits = [(len(url), sid) for url, sid in self.streams if literal.lower().startswith(url)]
        return max(hits)[1] if hits else None


def function(ix, name):
    n = name.lstrip("\\")
    ids = ix.functions.get(n.lower(), set())
    if len(ids) == 1:
        return [("ids", frozenset(ids))]
    if ids:
        return [("ambiguous", n, frozenset(ids))]
    return [("absent", n, "no surface function or construct")]


def klass(ix, name):
    """(the class-like ids of `name`, the readings)"""
    n = name.lstrip("\\")
    ids = ix.classes.get(n.lower(), set())
    if len(ids) == 1:
        return ids, [("ids", frozenset(ids))]
    if ids:
        return ids, [("ambiguous", n, frozenset(ids))]
    return ids, [("absent", n, "no surface class")]


def values_of(x, regexes, names):
    """every metavariable-regex's regex into `regexes` and every bare name a
    metavariable-pattern lists into `names`, by metavariable"""
    if isinstance(x, list):
        for i in x:
            values_of(i, regexes, names)
    elif isinstance(x, dict):
        for k, v in x.items():
            if k == "metavariable-regex" and isinstance(v, dict):
                regexes[str(v.get("metavariable"))].append(str(v.get("regex", "")))
            elif k == "metavariable-pattern" and isinstance(v, dict):
                code = []
                js.strings(v, code)
                names[str(v.get("metavariable"))] += [s.strip() for s in code if IDENT.fullmatch(s.strip())]
                values_of(v, regexes, names)
            else:
                values_of(v, regexes, names)


def shown(text):
    """rule text as a name: as written when it is printable ASCII with no
    backtick, else its ascii() repr with the backtick as \\x60, so it cannot
    split a tab-separated line or a disposition's code span"""
    if all(" " <= ch <= "~" and ch != "`" for ch in text):
        return text
    return ascii(text).replace("`", "\\x60")


def expand(mv, universe, values, where):
    """the names metavariable `mv` takes in a name position, as (name, None),
    or (None, reading) for a regex that takes none or does not compile; None
    for a metavariable with no values (an open name)"""
    regexes, names = values
    if mv not in regexes and mv not in names:
        return None
    out = [(n, None) for n in names.get(mv, ())]
    for rx in regexes.get(mv, ()):
        if len(rx.encode()) > MAX_REGEX:
            raise Unsafe(f"{where}: {mv}: a name-position regex over the {MAX_REGEX}-byte cap")
        try:
            hits = matching(rx, universe, f"{where}: {mv}")
        except (re.error, OverflowError, RecursionError) as e:   # a PCRE form Python lacks, a repeat past its bound
            out.append((None, ("unread", f"{mv}~{shown(rx)}", f"a regex Python's re cannot compile ({type(e).__name__})")))
            continue
        out += [(n, None) for n in hits] or [(None, ("absent", f"{mv}~{shown(rx)}", universe.what))]
    return out


class Universe(list):
    """the surface names of one position, with what a regex matching none of
    them is called, and the index whose match cache and time budget it uses"""

    def __init__(self, ix, names, what):
        super().__init__(names)
        self.ix, self.what = ix, what


def matching(rx, universe, where):
    """the names of `universe` the regex `rx` takes, anchored at the start
    only, as the engine anchors it; each regex is compiled and matched once per
    position. Slow once the run's compiling and matching pass
    MAX_MATCH_SECONDS: an interval timer interrupts a compile that runs long or
    a regex that backtracks (re checks signals). A regex that does not compile
    raises re's error"""
    ix = universe.ix
    key = (rx, universe.what)
    if key in ix.matched:
        return ix.matched[key]
    left = MAX_MATCH_SECONDS - ix.spent
    message = f"{where}: over the {MAX_MATCH_SECONDS}-second regex matching budget"
    if left <= 0:
        raise Slow(message)

    def ring(signum, frame):
        raise Slow(message)
    old = signal.signal(signal.SIGALRM, ring)
    start = time.monotonic()
    signal.setitimer(signal.ITIMER_REAL, left)
    try:
        c = re.compile(rx)
        hits = ix.matched[key] = sorted(n for n in universe if c.match(n))
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, old)
        ix.spent += time.monotonic() - start
    return hits


def member_names(ix, mo, prev, binds, bound, values, where):
    """the readings of one `->m` / `::m` (`prev`: the token right before it, or None)"""
    static = mo.group("arrow").startswith("::")
    sep = "::" if static else "->"
    member, call = mo.group("mname"), bool(mo.group("mcall"))
    if prev and prev[1] == ")":
        return [("dropped-call", f"){sep}{member}")]
    if member.startswith("$") and call:
        universe = Universe(ix, sorted(ix.spelled["method"]), "no surface method matches")
        got = expand(member, universe, values, where)
        if got is None and static and prev and prev[0] == "name" and prev[1].lower() not in SYNTAX:
            return klass(ix, prev[1])[1]                 # C::$M(...): no member to read, the class C is the name
        if got is None:
            return [("dropped-open", f"{sep}{member}")]
        return [r for n, reading in got
                for r in ([reading] if reading else one_member(ix, n, True, static, sep, prev, binds, bound))]
    if static and not call and not member.startswith("$"):
        return [("constant", f"{prev[1] if prev else '?'}::{member}")]      # C::NAME, C::class (C4)
    if static and not call:
        member, call = member[1:], False                                   # C::$p, a static property
    if member.startswith("$"):
        return [("dropped-open", f"{sep}{member}")]
    return one_member(ix, member, call, static, sep, prev, binds, bound)


def one_member(ix, member, call, static, sep, prev, binds, bound):
    """the readings of the member `member` written after `prev`"""
    cid = None
    if prev and prev[0] == "name" and static and prev[1].lower() not in ("self", "static", "parent"):
        cname = prev[1].lstrip("\\")
        ids, got = klass(ix, cname)
        if len(ids) != 1:
            return [("absent", f"{cname}::{member}", "no surface class")] if not ids else \
                [("ambiguous", f"{cname}::{member}", frozenset(filter(None, (ix.member(c, member, call) for c in ids)))
                  or frozenset(ids))]
        cid, written = next(iter(ids)), f"{cname}::{member}"
    elif prev and prev[0] == "var" and prev[1] in binds:
        if not bound[prev[1]]:
            return [("absent", f"{binds[prev[1]]}{sep}{member}", "no surface class")]
        cid, written = bound[prev[1]], f"{binds[prev[1]]}{sep}{member}"
    if cid:
        sid = ix.member(cid, member, call)
        return [("ids", frozenset([sid]))] if sid else [("absent", written, f"surface class {cid} has no member")]
    ids = (ix.methods if call else ix.properties).get(member.lower(), set())
    name = f"$ANY{sep}{member}"
    if ids:
        return [("ambiguous", name, frozenset(ids))]
    return [("unread", name, f"no surface {'method' if call else 'property'} ends in it")]


def head_names(ix, n, binds, bound):
    """the readings of a call head's value `n`: for a method's callee spelling
    (`$x->m`, `PDO::m`; Index.callee), `$ANY->m`, ambiguous over every method
    named m (the surface marks no method static); for any other value, the
    function or construct of that name"""
    if n in ix.callee:
        return [r for m in sorted(ix.callee[n]) for r in one_member(ix, m, True, False, "->", None, binds, bound)]
    return function(ix, n)


def rule_names(rule, ix, where="?"):
    """the readings of one rule's PHP names: ("ids", ids), ("absent", name,
    where), ("ambiguous", name, ids), ("unread", name, why), ("binding",
    receiver, class), ("constant", text), ("dropped-open", text),
    ("dropped-call", text) or ("unbalanced", strings)"""
    code = []
    js.strings(rule, code)
    values = (collections.defaultdict(list), collections.defaultdict(list))
    values_of(rule, *values)
    size = sum(len(s.encode()) + 1 for s in code) + sum(len(rx.encode()) for rxs in values[0].values() for rx in rxs)
    if size > MAX_RULE_TEXT:
        raise Unsafe(f"{where}: rule {rule.get('id')!a}: pattern text and metavariable regexes over the "
                     f"{MAX_RULE_TEXT}-byte cap")
    out = []
    done = set()                                     # name positions with values already read

    def valued(key, readings):
        """the readings of a name position whose metavariable has values; none
        for a position already read; TooMany once the run's readings from
        values (Index.taken, over every rule) pass MAX_READINGS"""
        if key in done:
            return []
        done.add(key)
        ix.taken += len(readings)
        if ix.taken > MAX_READINGS:
            raise js.TooMany(f"{where}: rule {rule.get('id')!a}: over {MAX_READINGS} readings from metavariable "
                             "values in the run")
        return readings

    def literal(mo):
        body = mo.group(0)[1:-1]
        if STREAM.fullmatch(body):
            sid = ix.stream(body)
            out.append(("ids", frozenset([sid])) if sid else ("absent", body, "no surface stream id is a prefix"))
        return "0"
    # each string blanked on its own, so a quote one string leaves open does not
    # pair with a later string's; a string left with a quote is counted and read
    # with the quote ignored (`// don't` in a pattern's comment)
    parts, unbalanced = [], 0
    for s in code:
        part = QUOTED.sub(literal, s)
        if "'" in part or '"' in part:
            unbalanced += 1
            part = part.replace("'", " ").replace('"', " ")
        parts.append(part)
    plain = "\n".join(parts)
    if unbalanced:
        out.append(("unbalanced", unbalanced))
    calls = Universe(ix, sorted(ix.spelled["function"] | set(ix.callee)),
                     "no surface function, construct or method matches")
    binds = {}
    for v, c in BIND_NEW.findall(plain):
        binds[v] = c.lstrip("\\")
    for c, v in BIND_TYPED.findall(plain):
        if c.lower() not in SYNTAX and c.lower() not in NOT_A_CLASS:
            binds.setdefault(v, c.lstrip("\\"))
    bound = {}
    for v, c in binds.items():
        ids, _ = klass(ix, c)
        bound[v] = sorted(ids)[0] if len(ids) == 1 else None
        out.append(("binding", v, bound[v] or c))
    prev = None                                      # (kind, value, end) of the token before
    for mo in TOKEN.finditer(plain):
        if mo.group("arrow"):
            kind = "arrow"
        elif mo.group("new"):
            kind = "new"
        elif mo.group("var"):
            kind = "var"
        elif mo.group("name"):
            kind = "name"
        else:
            kind = "close"
        adjacent = prev is not None and not plain[prev[2]:mo.start()].strip()
        if kind == "arrow":
            before = prev if adjacent else None
            key = ("member", mo.group("arrow")[:2], mo.group("mname"), before and before[:2])
            if not (mo.group("mname").startswith("$") and mo.group("mcall")):
                out += member_names(ix, mo, before, binds, bound, values, where)
            elif key not in done:                         # ->$M( / ::$M(: its values, read once per receiver
                out += valued(key, member_names(ix, mo, before, binds, bound, values, where))
        elif kind == "new":
            c = mo.group("nclass")
            if not c.startswith("$"):
                out += klass(ix, c)[1]
            elif ("new", c) not in done:
                got = expand(c, Universe(ix, sorted(ix.spelled["class"]), "no surface class matches"), values, where)
                out += [("dropped-open", f"new {c}")] if got is None else valued(
                    ("new", c), [r for n, reading in got for r in ([reading] if reading else klass(ix, n)[1])])
        elif kind == "var":
            v = mo.group("var")
            if v in ix.variables:
                out.append(("ids", frozenset([ix.variables[v]])))
            elif mo.group("vcall") and ("call", v) not in done:   # $F(...): a call's head, read once
                got = expand(v, calls, values, where)
                out += [("dropped-open", f"{v}(")] if got is None else valued(
                    ("call", v), list(dict.fromkeys(r for n, reading in got for r in ([reading] if reading else
                                                                                      head_names(ix, n, binds, bound)))))
        elif kind == "name":
            n = mo.group("name")
            nxt = plain[mo.end():].lstrip()
            if n.lower() in CONSTRUCTS and not nxt.startswith(("::", "->")):
                out += function(ix, n)                # echo $X; include $F; print($X): with or without ()
            elif n.lower() in SYNTAX:
                pass
            elif adjacent and prev[0] == "name" and prev[1].lower() == "function":
                pass                                  # function f(...): a declaration names no API
            elif mo.group("call"):
                out += function(ix, n)
        prev = (kind, mo.group(kind) if kind in ("var", "name") else mo.group(0).strip(), mo.end())
    if "`" in plain and "language.backtick" in ix.surface:
        out.append(("ids", frozenset(["language.backtick"])))   # the shell-execution operator
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("--rules", required=True)
    ap.add_argument("--sha", required=True)
    ap.add_argument("--surface", required=True)
    ap.add_argument("--map", required=True)
    a = ap.parse_args(argv)
    try:
        doc = load_map(a.map)
        surface = load_surface(a.surface)
        disp = dispositions(doc, surface)
        ix = Index(surface)
    except (OSError, ValueError, KeyError, TypeError, yaml.YAMLError) as e:
        print(f"error: the map or surface does not load: {type(e).__name__}: {e}", file=sys.stderr)
        return 1
    found = collections.defaultdict(set)              # (class, name, disposition) -> rule files
    bindings = collections.defaultdict(set)           # (receiver, class) -> rule files
    constants, dropped_open, dropped_call = set(), set(), set()
    unbalanced = [0]
    open_ = set()

    def fold(path, got):
        """one rule's readings into the classes and counts"""
        for reading in got:
            if reading[0] == "binding":
                bindings[reading[1:]].add(path)
            elif reading[0] == "ids":
                for sid in reading[1]:
                    found[("bound", sid, disp[sid][0])].add(path)
                    if disp[sid][0] == "unreviewed":
                        open_.add(("bound", sid))
            elif reading[0] == "absent":
                found[("absent", reading[1], reading[2])].add(path)
            elif reading[0] == "ambiguous":
                _, name, ids = reading
                found[("ambiguous", name, ",".join(f"{i}={disp[i][0]}" for i in sorted(ids)))].add(path)
                if any(disp[i][0] == "unreviewed" for i in ids):
                    open_.add(("ambiguous", name))
            elif reading[0] == "unread":
                found[("unread", reading[1], reading[2])].add(path)
            elif reading[0] == "constant":
                constants.add(reading[1])
            elif reading[0] == "dropped-open":
                dropped_open.add(reading[1])
            elif reading[0] == "dropped-call":
                dropped_call.add(reading[1])
            elif reading[0] == "unbalanced":
                unbalanced[0] += reading[1]

    try:
        blobs, skipped = pinned_blobs(a.rules, a.sha)
        rules, not_php, not_mapping = rules_of(blobs)
        for path, r in rules:                     # each rule folded in as read: no list of every reading
            fold(path, rule_names(r, ix, path))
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
        print(f"error: {a.sha}: no PHP rule in {RULES_DIR}", file=sys.stderr)
        return 1
    if not found:
        print(f"error: {a.sha}: {len(rules)} rules, but no PHP name read — nothing was cross-checked",
              file=sys.stderr)
        return 1
    print(f"rules {a.sha}")
    for path, obj, _ in blobs:
        print(f"file\t{obj}\t{path}")
    print(f"files {len(blobs)}")
    print(f"entries skipped: link {skipped['link']}, submodule {skipped['submodule']}, other {skipped['other']}")
    print(f"rules read {len(rules)}, not PHP {not_php}, not a mapping {not_mapping}")
    for v, c in sorted(bindings):
        print(f"binding\t{v}\t{c}\t{','.join(sorted(bindings[(v, c)]))}")
    print(f"constants: class constants, not surface names (C4)\t{len(constants)}")
    print(f"dropped: open names (a metavariable with no values)\t{len(dropped_open)}")
    print(f"dropped: members after a call result\t{len(dropped_call)}")
    print(f"unbalanced: pattern strings with an unmatched quote, read with it ignored\t{unbalanced[0]}")
    for c, name, state in sorted(found, key=lambda k: (CLASSES.index(k[0]), k[1])):
        print(f"{c}\t{name}\t{','.join(sorted(found[(c, name, state)]))}\t{state}")
    n = collections.Counter(k[0] for k in found)
    print(f"counts bound {n['bound']} unread {n['unread']} ambiguous {n['ambiguous']} absent {n['absent']}")
    print(f"in-scope names the map cannot classify: {len(open_)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
