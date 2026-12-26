"""
build/overlay_php.py, the per-target PHP overlay (php-map 03 `build/overlay_php.py`; C26,
C36, C89; Test plan P49).

Each test writes a small corpus into a scratch root under scan-results/, runs the builder as
its callers do (a child process, stdout captured), and, for the engine half, scans the root
with the overlay through tools/scan.sh with SCAN_FILES, the invocation regress uses. A line
holding `// ruleid` must get a point and no other line may. The `#fact` lines are in the
oracle's own shape (slice 3: tools/oracle/php/launch.py `assemble`). The engine test needs
the pinned engine; PHP_REQUIRED=1 (make php-test) makes its absence an error.
"""
import hashlib, json, os, pathlib, re, shutil, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
try:
    import yaml
except ImportError:
    raise unittest.SkipTest("needs PyYAML: runs under make unit (.venv)")

BUILDER = ROOT / "build/overlay_php.py"
SURFACE = "coverage/php-api-surface.txt"
SCRATCH = ROOT / "scan-results" / "php-map" / "test-overlay-php"
HEAD = "#phpstan\t4b3ed7850a20b092331bd1040e4f54a1d3c0559b4cf006431073997ebcb4324b\tf690ff36686b88114a0192df2b08c74768b5eafb\t0"
PATTERN_KEYS = ("pattern", "pattern-inside", "pattern-not-inside", "pattern-not", "pattern-regex", "pattern-not-regex")


def engine():
    """the pinned engine, as tools/_common.sh resolves it, or None"""
    r = subprocess.run(["bash", "-c", "source tools/_common.sh; resolve_engine"], cwd=ROOT,
                       capture_output=True, text=True)
    path = r.stdout.strip()
    return path if r.returncode == 0 and os.access(path, os.X_OK) else None


ENGINE = engine()
if ENGINE is None and os.environ.get("PHP_REQUIRED"):
    raise RuntimeError("PHP_REQUIRED=1 and the pinned engine is absent")
needs_engine = unittest.skipUnless(ENGINE, "needs the pinned engine")

# src/A.php and src/B.php: `$this->db` is a PDO (a receiver fact in each), and in A.php `$DB`,
# whose upper-case name would be a metavariable if written into a pattern (TPH6); src/C.php the same
# text with no fact; src/M.php `new Minz_Pdo(...)`, a project class whose constructor PDO
# declares (C69, C89); src/N.php a namespaced project class; src/P.php a mysqli property
CORPUS = {
    "src/A.php": """\
<?php
class A {
    private $db;
    function f($x) {
        $this->db->query($x); // ruleid
        $this->db->QUERY($x); // ruleid
        $this->other->query($x);
        $DB->query($x); // ruleid
        $db->query($x);
        $this->db->exec($x);
    }
}
""",
    "src/B.php": """\
<?php
function g($o, $x) {
    $o->db->query($x);
    $this->db->query($x); // ruleid
}
""",
    "src/C.php": """\
<?php
class C {
    function f($x) {
        $this->db->query($x);
    }
}
""",
    "src/M.php": """\
<?php
$p = new Minz_Pdo('sqlite::memory:'); // ruleid
$q = new \\Minz_Pdo('sqlite::memory:'); // ruleid
$r = new minz_pdo('sqlite::memory:'); // ruleid
$s = new Other_Pdo('sqlite::memory:');
$t = new Minz_PdoX('sqlite::memory:');
""",
    "src/N.php": """\
<?php
namespace App\\Db;
$a = new Conn('x'); // ruleid
$b = new \\App\\Db\\Conn('x'); // ruleid
$c = new \\Other\\Conn2('x');
""",
    "src/P.php": """\
<?php
function h($m) {
    $n = $m->affected_rows; // ruleid
    $m->affected_rows = 1; // ruleid
    $k->affected_rows;
}
""",
}
FILES = sorted(CORPUS)
FACTS = [("receiver", "src/A.php", "$this->db", "PDO.PDO"),
         ("receiver", "src/B.php", "$this->db", "PDO.PDO"),
         ("receiver", "src/A.php", "$DB", "PDO.PDO"),
         ("receiver", "src/A.php", "$e", "Core.Exception"),
         ("class", "src/M.php", "Minz_Pdo", "PDO.PDO"),
         ("class", "src/N.php", "App\\Db\\Conn", "PDO.PDO"),
         ("receiver", "src/P.php", "$m", "mysqli.mysqli")]
ENTRIES = [("PDO.PDO.query", "sink", "sql", ""), ("PDO.PDO", "sink", "sql", ""),
           ("mysqli.mysqli.affected_rows", "source", "database", ""),
           ("Core.Exception.getMessage", "source", "network", ", via: [typed]")]


def tsv_text(facts, files):
    return "".join(l + "\n" for l in [HEAD, *(f"#file\t-\t{f}\t1" for f in files),
                                      *("\t".join(("#fact", *f)) for f in facts)])


def write_map(d, rows):
    m = pathlib.Path(d) / "map.yaml"
    m.write_text(f"lang: php\nsurface: {SURFACE}\nentries:\n" + "".join(
        f"  - {{api: '{a}', role: {r}, facet: {f}{x}}}\n" for a, r, f, x in rows))
    return m


def scratch():
    SCRATCH.mkdir(parents=True, exist_ok=True)
    d = pathlib.Path(tempfile.mkdtemp(prefix="ov", dir=SCRATCH))
    root = d / "corpus"
    for rel, text in CORPUS.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text)
    return d, root


def tearDownModule():
    shutil.rmtree(SCRATCH, ignore_errors=True)


def build(root, tsv, entries):
    return subprocess.run([sys.executable, str(BUILDER), "--root", str(root), "--surface", SURFACE,
                           "--entries", str(entries), str(tsv)], cwd=ROOT, capture_output=True, text=True, timeout=600)


def walk(node):
    """every (key, string) inside a rule body, depth first"""
    if isinstance(node, dict):
        for k, v in node.items():
            if isinstance(v, str):
                yield k, v
            else:
                yield from walk(v)
    elif isinstance(node, list):
        for v in node:
            if isinstance(v, str):
                yield None, v
            else:
                yield from walk(v)


def scan(root, overlay, files):
    """tools/scan.sh over `files` under SCAN_FILES with the overlay -> sorted [(file, line, api)];
    an engine error fails"""
    listing = root.parent / "files"
    listing.write_text("".join(f + "\n" for f in files))
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": os.environ.get("HOME", "/tmp"),
           "LANG": "C.UTF-8", "SCAN_FILES": str(listing)}
    if os.environ.get("OPENGREP_BIN"):
        env["OPENGREP_BIN"] = os.environ["OPENGREP_BIN"]
    name = root.parent.name                       # tools/scan.sh names its output by the target's basename
    target = root.parent / name
    root.rename(target)
    res, err = ROOT / "scan-results" / f"{name}.json", ROOT / "scan-results" / f"{name}.err"
    try:
        p = subprocess.run(["bash", str(ROOT / "tools/scan.sh"), str(target), str(overlay)], cwd=ROOT, env=env,
                           capture_output=True, text=True, timeout=900)
        if p.returncode:
            raise AssertionError(f"scan.sh exit {p.returncode}: {p.stderr[-2000:]}")
        d = json.loads(res.read_text())
    finally:
        res.unlink(missing_ok=True)
        err.unlink(missing_ok=True)
        target.rename(root)
    if d["errors"]:
        raise AssertionError(d["errors"])
    prefix = str(target) + "/"
    return sorted((r["path"][len(prefix):], r["start"]["line"], r["extra"]["metadata"]["api"]) for r in d["results"])


class Overlay(unittest.TestCase):

    def setUp(self):
        self.d, self.root = scratch()
        self.map = write_map(self.d, ENTRIES)
        self.tsv = self.d / "oracle.tsv"
        self.tsv.write_text(tsv_text(FACTS, FILES))

    def built(self):
        p = build(self.root, self.tsv, self.map)
        self.assertEqual(p.returncode, 0, p.stderr[-2000:])
        return p.stdout, yaml.safe_load(p.stdout)["rules"]

    def assertRefused(self, p, why=""):
        self.assertEqual(p.returncode, 2, p.stderr)
        self.assertEqual(p.stdout, "")
        self.assertIn(why, p.stderr)

    def test_PHP_P49_one_rule_per_file_entry_and_label_with_its_scope_and_escaped_names(self):
        text, rules = self.built()
        self.assertTrue(text.startswith("# GENERATED by build/overlay_php.py"), text[:200])
        self.assertIn(f"# tsv-sha256: {hashlib.sha256(self.tsv.read_bytes()).hexdigest()}\n", text)
        got = {(r["metadata"]["overlay_file"], r["metadata"]["api"]) for r in rules}
        # the typed-only entry gets none (D21): `$e`'s Core.Exception fact selects only it
        self.assertEqual(got, {("src/A.php", "PDO.PDO.query"), ("src/B.php", "PDO.PDO.query"),
                               ("src/M.php", "PDO.PDO"), ("src/N.php", "PDO.PDO"),
                               ("src/P.php", "mysqli.mysqli.affected_rows")})
        self.assertEqual(len(rules), len(got))
        self.assertEqual(len(rules), len(re.findall(r"^- id: ", text, re.M)))          # reloads to its count
        for r in rules:
            f = r["metadata"]["overlay_file"]
            self.assertIs(r["metadata"]["overlay"], True)
            self.assertEqual(r["paths"], {"include": [f"/{f}"]})
            self.assertEqual(r["languages"], ["php"])
            self.assertRegex(r["id"], r"^overlay-poi-php-[a-z-]+--[A-Za-z0-9_-]+--[A-Za-z0-9_-]+$")
            self.assertRegex(r["id"], r"^[A-Za-z0-9._-]+$")
            for key, v in walk(r):
                if key in PATTERN_KEYS or key is None:
                    # C36: no fact text in pattern text, and no `namespace` pattern element (C24)
                    self.assertNotRegex(v, r"(?i)\bnamespace\b", r["id"])
                    self.assertNotIn("$this", v)
                    self.assertNotIn("$DB", v)
                    self.assertNotIn("Minz", v)
        regexes = {r["metadata"]["overlay_file"]: [v for k, v in walk(r) if k == "regex"] for r in rules}
        self.assertIn("^(?:\\$DB|\\$this\\->db)$", regexes["src/A.php"])     # TPH6: `$DB` only as regex text
        self.assertIn("^\\$this\\->db$", regexes["src/B.php"])
        self.assertIn("^\\$m$", regexes["src/P.php"])
        self.assertIn("(?i)^\\\\?Minz_Pdo$", regexes["src/M.php"])
        self.assertIn("(?i)^(?:Conn|\\\\?App\\\\Db\\\\Conn)$", regexes["src/N.php"])

    @needs_engine
    def test_PHP_P49_the_overlay_reloads_in_the_engine_and_marks_exactly_the_ruleid_lines(self):
        text, rules = self.built()
        out = self.d / "overlay.yaml"
        out.write_text(text)
        want = sorted((f, n, api) for f, body in CORPUS.items() for n, line in enumerate(body.splitlines(), 1)
                      if line.endswith("// ruleid")
                      for api in [{"src/M.php": "PDO.PDO", "src/N.php": "PDO.PDO",
                                   "src/P.php": "mysqli.mysqli.affected_rows"}.get(f, "PDO.PDO.query")])
        self.assertEqual(scan(self.root, out, FILES), want)

    def test_PHP_P49_forged_unlisted_and_glob_facts_are_refused_and_no_fact_is_empty(self):
        grammar, kinds = "outside the PHP fact grammar", "is not a surface class, interface, trait or enum"
        refused = {   # what: (facts, the refusal's text)
            "a name that is no receiver chain": ([("receiver", "src/A.php", "$this->db->", "PDO.PDO")], grammar),
            "a pattern in the name": ([("receiver", "src/A.php", "$a|.*", "PDO.PDO")], grammar),
            "a static receiver": ([("receiver", "src/A.php", "self::$db", "PDO.PDO")], grammar),
            "a non-ASCII name": ([("receiver", "src/A.php", "$dé", "PDO.PDO")], grammar),
            "nine segments": ([("receiver", "src/A.php", "$a" + "->b" * 8, "PDO.PDO")], "over 8 segments"),
            "an id in no surface": ([("receiver", "src/A.php", "$this->db", "PDO.Nope")], kinds),
            "a member id for a receiver": ([("receiver", "src/A.php", "$this->db", "PDO.PDO.query")], kinds),
            "a class fact naming a method": ([("class", "src/M.php", "Minz_Pdo", "PDO.PDO.query")],
                                             "is not a surface class"),
            "a class fact that is no class name": ([("class", "src/M.php", "Minz$Pdo", "PDO.PDO")], grammar),
            # a name valid for the class grammar, so only the kind check can refuse it
            "an unknown kind": ([("call", "src/M.php", "Minz_Pdo", "PDO.PDO")], "<receiver|class>"),
            "a fact twice": ([FACTS[0], FACTS[0]], "a second receiver fact"),
        }
        for what, (facts, why) in refused.items():
            with self.subTest(what):
                self.tsv.write_text(tsv_text(facts, FILES))
                self.assertRefused(build(self.root, self.tsv, self.map), why)
        with self.subTest("a fact whose file has no #file line"):
            self.tsv.write_text(tsv_text(FACTS, [f for f in FILES if f != "src/B.php"]))
            self.assertRefused(build(self.root, self.tsv, self.map), "#file")
        with self.subTest("a glob character in the path"):
            (self.root / "src/a*.php").write_text("<?php\n")
            self.tsv.write_text(tsv_text([("receiver", "src/a*.php", "$this->db", "PDO.PDO")], FILES + ["src/a*.php"]))
            self.assertRefused(build(self.root, self.tsv, self.map), "glob")
        for ch in ("\u202e", "\u2028", "\u2029", "\u200b", "\x85"):
            with self.subTest("a format or separator character in the path", ch=hex(ord(ch))):
                bad = f"src/a{ch}.php"
                self.tsv.write_text(tsv_text([("receiver", bad, "$this->db", "PDO.PDO")], FILES + [bad]))
                p = build(self.root, self.tsv, self.map)
                self.assertRefused(p, f"src/a\\u{ord(ch):04x}.php" if ord(ch) > 0xff else "src/a\\x85.php")
                self.assertNotIn(ch, p.stderr)                  # the path is printed by repr, never raw
        with self.subTest("a fact line of another shape"):
            self.tsv.write_text(tsv_text(FACTS, FILES) + "#fact\treceiver\tsrc/A.php\t$x\n")
            self.assertRefused(build(self.root, self.tsv, self.map))
        with self.subTest("not UTF-8"):
            self.tsv.write_bytes(tsv_text(FACTS, FILES).encode() + b"#file\t-\tsrc/\xff.php\t1\n")
            self.assertRefused(build(self.root, self.tsv, self.map), "UTF-8")
        with self.subTest("no fact"):
            self.tsv.write_text(tsv_text([], FILES))
            p = build(self.root, self.tsv, self.map)
            self.assertEqual((p.returncode, p.stdout), (1, ""), p.stderr)

    def test_PHP_P49_the_builder_refuses_a_namespace_pattern_and_a_rule_count_that_does_not_reload(self):
        # the backstops after rendering (03 Rejects): no rule the builder writes may hold a
        # `namespace` pattern element, and the YAML must reload to its rule count
        sys.path.insert(0, str(ROOT / "build"))
        import overlay_php
        ok = [{"id": "overlay-x", "patterns": [{"pattern": "new $C(...)"},
                                              {"metavariable-regex": {"metavariable": "$C", "regex": "(?i)^namespace$"}}]}]
        self.assertEqual(overlay_php.checked(ok, "rules:\n- id: overlay-x\n"), ok)
        for body in ({"pattern": "namespace $N;"}, {"pattern-inside": "namespace App { ... }"},
                     {"pattern-either": [{"pattern": "NAMESPACE $N;"}]}):
            with self.subTest(body):
                with self.assertRaises(overlay_php.Refused):
                    overlay_php.checked([{"id": "overlay-x", **body}], "rules:\n- id: overlay-x\n")
        with self.assertRaises(overlay_php.Refused):
            overlay_php.checked(ok, "rules: []\n")


if __name__ == "__main__":
    unittest.main()
