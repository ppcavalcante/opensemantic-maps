"""
docs/plans/php-map/evidence/crosscheck-php.py (php-map P76; C5 (4), C30): the
PHP names Opengrep's bundled `php/lang` rules use, read from the pinned rules
commit as git blobs, against the PHP surface and map.

Each test builds a fixture rules repository in a temporary directory that
mirrors the real layout: an outer repository with the rules repository at
tests/semgrep-rules, a submodule whose `.git` is a file pointing into the outer
repository's .git/modules. The script runs through its command line, as the
witness runs it, with the committed PHP surface and a fixed scratch map
(MAP_TEXT), so the expected states do not move with maps/php.yaml. Every
expected id and state below was read by hand from coverage/php-api-surface.txt
and MAP_TEXT; every expected blob hash is git's object hash of the committed
text, computed here with hashlib, not by the script's git read.

The script needs neither php nor the engine; PHP_REQUIRED=1 changes nothing here.
"""
import hashlib, importlib.util, os, pathlib, shutil, signal, subprocess, sys, tempfile, time, unittest
import unittest.mock

ROOT = pathlib.Path(__file__).resolve().parents[2]
try:
    import yaml  # noqa: F401
    HAVE_YAML = True
except ImportError:
    HAVE_YAML = False
# These tests import build/ or tools/ code that needs PyYAML; .venv-oracle (make oracle-test)
# has none and must not get it (C41). make unit runs them with the repo's .venv (release C74).
needs_yaml = unittest.skipUnless(HAVE_YAML, "needs PyYAML: runs under make unit (.venv)")
SCRIPT = ROOT / "docs/plans/php-map/evidence/crosscheck-php.py"
PY = str(ROOT / ".venv/bin/python") if (ROOT / ".venv/bin/python").exists() else sys.executable
SURFACE = "coverage/php-api-surface.txt"
GIT = shutil.which("git")
assert GIT, "git not on PATH"

# mapped: standard.exec, superglobals.$_GET, stream.php://input; excluded:
# PDO.PDO.query; everything else unreviewed
MAP_TEXT = """\
lang: php
surface: coverage/php-api-surface.txt
entries:
  - {api: standard.exec, role: sink, facet: process-exec}
  - {api: superglobals.$_GET, role: source, facet: http-request}
  - {api: stream.php://input, role: source, facet: http-request}
exclusions:
  - {match: PDO.PDO.query, reason: test}
"""
_MAP: dict = {}


def setUpModule():
    _MAP["dir"] = tempfile.TemporaryDirectory()
    _MAP["path"] = pathlib.Path(_MAP["dir"].name) / "php.yaml"
    _MAP["path"].write_text(MAP_TEXT)


def tearDownModule():
    _MAP.pop("dir").cleanup()


def rule(body, rid="r", langs="[php]"):
    """one rule file's text: `body` is the rule's pattern keys, indented under the rule"""
    head = (f"rules:\n  - id: {rid}\n    languages: {langs}\n    severity: INFO\n"
            "    message: system($x) and $_POST are never read from a message\n")
    return head + "".join(f"    {l}\n" for l in body.splitlines())


def blob(text):
    """git's object hash of a blob holding `text`"""
    data = text.encode()
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


class Rules:
    """a fixture rules repository at <tmp>/outer/tests/semgrep-rules, its git
    directory at <tmp>/outer/.git/modules/tests/semgrep-rules (a submodule's
    layout); the fixture's own git calls use no user or system config"""

    def __init__(self, tmp):
        self.tmp = pathlib.Path(tmp)
        self.outer = self.tmp / "outer"
        self.path = self.outer / "tests/semgrep-rules"
        self.env = {"PATH": os.environ.get("PATH", ""), "HOME": str(self.tmp), "GIT_CONFIG_NOSYSTEM": "1",
                    "GIT_CONFIG_GLOBAL": os.devnull}
        self.outer.mkdir()
        self.git(self.outer, "init", "-q")
        self.path.parent.mkdir(parents=True)
        (self.outer / ".git/modules/tests").mkdir(parents=True)
        self.git(self.outer, "init", "-q", "--separate-git-dir",
                 str(self.outer / ".git/modules/tests/semgrep-rules"), str(self.path))

    def git(self, where, *args):
        return subprocess.run([GIT, "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                               "-c", "commit.gpgsign=false", *args], cwd=where, env=self.env,
                              capture_output=True, text=True, check=True).stdout.strip()

    def write(self, files):
        for rel, text in files.items():
            (self.path / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.path / rel).write_text(text)

    def commit(self, files):
        """commit `files` and return the commit's full SHA"""
        self.write(files)
        self.git(self.path, "add", "-A")
        self.git(self.path, "commit", "-q", "-m", "fixture")
        return self.git(self.path, "rev-parse", "HEAD")


def run(rules_repo, sha, env=None):
    # the witness's argument order (04-slices.md, Slice 16 (1))
    return subprocess.run([PY, "-I", str(SCRIPT), "--rules", str(rules_repo), "--sha", sha,
                           "--surface", SURFACE, "--map", str(_MAP["path"])],
                          capture_output=True, text=True, cwd=ROOT, timeout=300, env=env)


def lines(r, head):
    """the output lines that start with `head` and a tab"""
    return [l for l in r.stdout.splitlines() if l.startswith(head + "\t")]


def names(r):
    """the per-name lines of the four classes"""
    return [l for l in r.stdout.splitlines() if l.split("\t")[0] in ("bound", "absent", "ambiguous", "unread")]


def check(files):
    """the script's run on one fixture commit of `files`; exit 0 asserted by the caller"""
    with tempfile.TemporaryDirectory() as d:
        repo = Rules(d)
        return run(repo.path, repo.commit(files))


def _module():
    """the script, imported in process (for the tests that call its reader or watch its git reads)"""
    spec = importlib.util.spec_from_file_location("crosscheck_php", SCRIPT)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _hash(repo, text):
    """write `text` as a blob into the fixture repository; its id"""
    return subprocess.run([GIT, "hash-object", "-w", "--stdin"], cwd=repo.path, env=repo.env, input=text.encode(),
                          capture_output=True, check=True).stdout.decode().strip()


def _mktree(repo, entries):
    """a tree object of `entries` (mktree lines) in the fixture repository; its id"""
    return subprocess.run([GIT, "mktree", "--missing"], cwd=repo.path, env=repo.env,
                          input="".join(e + "\n" for e in entries).encode(),
                          capture_output=True, check=True).stdout.decode().strip()


def _commit_tree(repo, lang):
    """a commit whose tree holds `lang` at php/lang; its full SHA"""
    top = _mktree(repo, [f"040000 tree {_mktree(repo, [f'040000 tree {lang}' + chr(9) + 'lang'])}\tphp"])
    return subprocess.run([GIT, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit-tree", top,
                           "-m", "fixture"], cwd=repo.path, env=repo.env, capture_output=True,
                          check=True).stdout.decode().strip()


def _counting(seen):
    """a Popen that counts the bytes read from each child's stdout, and records (argv, process) in `seen`"""
    real = subprocess.Popen

    class Counting(real):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            self.read_bytes = 0
            inner = self.stdout

            class Reader:
                def read1(_, n=-1):
                    b = inner.read1(n)
                    self.read_bytes += len(b)
                    return b

                def read(_, n=-1):
                    b = inner.read(n)
                    self.read_bytes += len(b)
                    return b

                def __getattr__(_, name):
                    return getattr(inner, name)
            self.stdout = Reader()
            seen.append((a[0], self))
    return Counting


A = "php/lang/security/a.yaml"


class PinnedBlobs(unittest.TestCase):

    def test_PHP_P76_only_php_lang_is_read_from_the_pinned_commit_and_an_untracked_file_is_not(self):
        # committed: two rule files under php/lang (one nested .yml), a .php
        # fixture beside them, and a laravel rule outside php/lang. The working
        # tree then gets a planted untracked rule under php/lang and a changed
        # a.yaml: neither is read, so shell_exec and popen are no names, nor is
        # the laravel rule's passthru
        with tempfile.TemporaryDirectory() as d:
            repo = Rules(d)
            files = {A: rule("pattern: exec($CMD)\n"),
                     "php/lang/audit/b.yml": rule("pattern: $_GET\n"),
                     "php/lang/security/a.php": "<?php\nsystem($x);\n",
                     "php/laravel/security/x.yaml": rule("pattern: passthru($X)\n")}
            sha = repo.commit(files)
            repo.write({"php/lang/security/planted.yaml": rule("pattern: shell_exec($X)\n"),
                        A: rule("pattern: popen($X, $M)\n")})
            r = run(repo.path, sha)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = r.stdout.splitlines()
        self.assertIn(f"rules {sha}", out)
        self.assertEqual(lines(r, "file"), [
            f"file\t{blob(files['php/lang/audit/b.yml'])}\tphp/lang/audit/b.yml",
            f"file\t{blob(files[A])}\t{A}",
        ])
        self.assertIn("files 2", out)
        self.assertIn("entries skipped: link 0, submodule 0, other 1", out)
        self.assertIn("rules read 2, not PHP 0, not a mapping 0", out)
        self.assertEqual(names(r), [
            f"bound\tstandard.exec\t{A}\tmapped",
            "bound\tsuperglobals.$_GET\tphp/lang/audit/b.yml\tmapped",
        ])
        for word in ("shell_exec", "popen", "passthru", "system"):
            self.assertNotIn(word, r.stdout)
        self.assertEqual(out[-2:], ["counts bound 2 unread 0 ambiguous 0 absent 0",
                                    "in-scope names the map cannot classify: 0"])

    def test_PHP_P76_an_alias_blob_is_refused(self):
        # two commits of one repository, each read by its SHA: the first reads;
        # the second adds a blob with a YAML alias, refused with exit 2 and
        # nothing on stdout
        with tempfile.TemporaryDirectory() as d:
            repo = Rules(d)
            first = repo.commit({A: rule("pattern: exec($CMD)\n")})
            alias = repo.commit({"php/lang/security/l.yaml": (
                "x: &x [eval($X)]\nrules:\n  - id: l\n    languages: [php]\n    pattern-either: *x\n")})
            ok, refused = run(repo.path, first), run(repo.path, alias)
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertEqual((refused.returncode, refused.stdout), (2, ""), refused.stderr)
        self.assertIn("php/lang/security/l.yaml", refused.stderr)
        self.assertIn("a YAML alias is refused", refused.stderr)

    def test_PHP_P76_a_bad_sha_a_directory_inside_another_repository_and_the_callers_git_env_are_refused_or_ignored(self):
        # a SHA cut to 12 digits and a 40-hex blob hash are refused (exit 1);
        # rules/ committed as a plain directory of the outer repository is not
        # its repository's top level (exit 1). The caller's environment naming a
        # decoy repository (GIT_DIR), a broken global config and core.bare=true
        # does not reach the git calls: the run equals the plain one. A replace
        # ref swapping a.yaml's blob for one naming system() changes nothing
        with tempfile.TemporaryDirectory() as d:
            repo = Rules(d)
            text = rule("pattern: exec($CMD)\n")
            sha = repo.commit({A: text})
            plain_dir = repo.outer / "rules/php/lang/security"
            plain_dir.mkdir(parents=True)
            (plain_dir / "a.yaml").write_text(text)
            repo.git(repo.outer, "add", "rules")
            repo.git(repo.outer, "commit", "-q", "-m", "outer")
            outer_sha = repo.git(repo.outer, "rev-parse", "HEAD")
            decoy = pathlib.Path(d) / "decoy"
            decoy.mkdir()
            repo.git(decoy, "init", "-q")
            home = pathlib.Path(d) / "home"
            home.mkdir()
            (home / ".gitconfig").write_text("[broken\n")
            plain = run(repo.path, sha)
            hostile = run(repo.path, sha, env={
                **os.environ, "GIT_DIR": str(decoy / ".git"), "GIT_WORK_TREE": str(decoy),
                "GIT_CONFIG_GLOBAL": str(home / ".gitconfig"), "HOME": str(home),
                "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "core.bare", "GIT_CONFIG_VALUE_0": "true"})
            got = {"short": run(repo.path, sha[:12]), "blob": run(repo.path, blob(text)),
                   "subdirectory": run(repo.outer / "rules", outer_sha)}
            (pathlib.Path(d) / "other.yaml").write_text(rule("pattern: system($X)\n"))
            other = repo.git(repo.path, "hash-object", "-w", str(pathlib.Path(d) / "other.yaml"))
            repo.git(repo.path, "replace", blob(text), other)
            replaced = run(repo.path, sha)
            top = str(repo.outer.resolve())
        for what, r in got.items():
            self.assertEqual((r.returncode, r.stdout), (1, ""), f"{what}: {r.stderr}")
        self.assertIn(f"--sha '{sha[:12]}': not a full 40-hex commit SHA", got["short"].stderr)
        self.assertIn("rev-parse --verify", got["blob"].stderr)
        self.assertIn(f"rules: not the top level of its repository ({top!r})", got["subdirectory"].stderr)
        self.assertEqual(plain.returncode, 0, plain.stderr)
        self.assertEqual((hostile.returncode, hostile.stdout), (0, plain.stdout), hostile.stderr)
        self.assertEqual((replaced.returncode, replaced.stdout), (0, plain.stdout), replaced.stderr)
        self.assertIn(f"bound\tstandard.exec\t{A}\tmapped", plain.stdout.splitlines())

    @needs_yaml
    def test_PHP_P76_a_tree_bomb_is_cut_at_the_entry_cap_and_a_long_record_is_refused(self):
        # (express-map E46's case, ported: the PHP listing is one call.) Four
        # levels of 16 subtrees over one blob list 65,536 entries from six
        # objects; three levels of 100 references to the empty tree list no
        # entry under `ls-tree -r` alone, however many it walks. Listed with its trees
        # (-t), each listing is cut at the 501st record: git is killed (SIGKILL)
        # after a small part of the whole. An entry name of 5,000 characters is
        # over the record bound. Each exits 2. Run in process, with Popen
        # wrapped to count the bytes read from git's stdout
        cx = _module()
        with tempfile.TemporaryDirectory() as d:
            repo = Rules(d)
            oid = _hash(repo, rule("pattern: exec($X)\n"))
            tree = _mktree(repo, [f"100644 blob {oid}\tf{i:x}.yaml" for i in range(16)])
            for _ in range(3):
                tree = _mktree(repo, [f"040000 tree {tree}\td{i:x}" for i in range(16)])
            blobs = _commit_tree(repo, tree)
            tree = _mktree(repo, [])
            for _ in range(3):
                tree = _mktree(repo, [f"040000 tree {tree}\td{i:02x}" for i in range(100)])
            empties = _commit_tree(repo, tree)
            full = subprocess.run([GIT, "ls-tree", "-r", "-z", "--full-tree", blobs, "--", "php/lang"],
                                  cwd=repo.path, env=repo.env, capture_output=True, check=True).stdout
            got = {}
            for what, sha in (("blobs", blobs), ("empty trees", empties)):
                seen = []
                with unittest.mock.patch.object(cx.subprocess, "Popen", _counting(seen)):
                    with self.assertRaises(cx.Unsafe, msg=what) as bomb:
                        cx.pinned_blobs(repo.path, sha)
                got[what] = (sha, str(bomb.exception), [p for argv, p in seen if "ls-tree" in argv])
            long_sha = _commit_tree(repo, _mktree(repo, [f"100644 blob {oid}\t{'a' * 5000}.yaml"]))
            r = run(repo.path, long_sha)
        self.assertEqual(full.count(b"\0"), 65_536)
        for what, (sha, message, listing) in got.items():
            self.assertIn(f"{sha}: 501 entries, over the 500-entry cap", message, what)
            self.assertEqual(len(listing), 1, what)
            self.assertEqual(listing[0].returncode, -signal.SIGKILL, what)
            self.assertLess(listing[0].read_bytes, len(full) // 10, what)
        self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr)
        self.assertIn(f"{long_sha}: a tree record over the 4096-byte bound", r.stderr)


    def test_PHP_P76_repository_text_in_an_error_is_printed_escaped(self):
        # (express-map E46's case, ported, with the YAML cases added.) The rules
        # repository's config can put a newline, a forged last line and a
        # terminal escape into an error: core.worktree into the top-level
        # check's message, an include.path naming a broken file into git's own
        # stderr. A rule file can put a right-to-left override (U+202E), which
        # PyYAML accepts, into the line a YAML error or an alias refusal quotes,
        # and into a rule id the text cap names. Each exits non-zero with
        # nothing on stdout, and stderr holds no ESC byte, no U+202E and no
        # line equal to the forged one
        forged = "in-scope names the map cannot classify: 0"
        rlo = chr(0x202E)
        got = {}
        for what in ("worktree", "stderr"):
            with tempfile.TemporaryDirectory() as d:
                repo = Rules(d)
                sha = repo.commit({A: rule("pattern: exec($X)\n")})
                bad = str(pathlib.Path(d) / f"x\n{forged}\n\x1b]0;TITLE\x07")
                if what == "stderr":
                    bad = str(pathlib.Path(d) / f"bad\n{forged}\n\x1b]0;T\x07")
                    pathlib.Path(bad).write_text("[[[")
                repo.git(repo.path, "config", "core.worktree" if what == "worktree" else "include.path", bad)
                got[what] = run(repo.path, sha)
        got["yaml"] = check({A: rule("pattern: exec($X)\n") + f"    bad: [ x{rlo}y\n"})
        got["alias"] = check({A: f"x: &x [exec($X)]\nrules:\n  - id: l\n    languages: [php]\n"
                                 f"    pattern-either: *x # {rlo}\n"})
        got["rule id"] = check({A: rule(f"pattern: '{'x' * 70_000}'\n", rid=f"r{rlo}x")})
        for what, r in got.items():
            self.assertNotEqual(r.returncode, 0, f"{what}: {r.stdout}")
            self.assertEqual(r.stdout, "", what)
            self.assertNotIn("\x1b", r.stderr, what)
            self.assertNotIn(rlo, r.stderr, what)
            self.assertNotIn(forged, r.stderr.splitlines(), what)
        self.assertIn("not the top level of its repository", got["worktree"].stderr)
        self.assertIn("bad config line 1", got["stderr"].stderr)
        self.assertIn("not YAML", got["yaml"].stderr)
        self.assertIn("\\u202e", got["yaml"].stderr)
        self.assertIn("a YAML alias is refused", got["alias"].stderr)
        self.assertIn("rule 'r\\u202ex'", got["rule id"].stderr)



class Names(unittest.TestCase):

    def ok(self, files):
        r = check(files)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r

    def test_PHP_P76_exec_get_pdo_query_and_php_input_each_bind_and_the_counts_sum_to_the_names_read(self):
        # exec is a free function, $_GET a superglobal, $DB a receiver the
        # pattern binds to PDO with `new` (so PDO itself is a name too), and
        # 'php://input' a stream literal at file_get_contents's path
        r = self.ok({A: rule(
            "pattern-either:\n"
            "  - pattern: exec($CMD)\n"
            "  - pattern: $_GET\n"
            "  - pattern: |\n"
            "      $DB = new PDO($DSN);\n"
            "      ...\n"
            "      $DB->query($Q);\n"
            "  - pattern: file_get_contents('php://input')\n")})
        self.assertEqual(names(r), [
            f"bound\tPDO.PDO\t{A}\tunreviewed",
            f"bound\tPDO.PDO.query\t{A}\texcluded",
            f"bound\tstandard.exec\t{A}\tmapped",
            f"bound\tstandard.file_get_contents\t{A}\tunreviewed",
            f"bound\tstream.php://input\t{A}\tmapped",
            f"bound\tsuperglobals.$_GET\t{A}\tmapped",
        ])
        self.assertEqual(lines(r, "binding"), [f"binding\t$DB\tPDO.PDO\t{A}"])
        out = r.stdout.splitlines()
        self.assertEqual(out[-2:], ["counts bound 6 unread 0 ambiguous 0 absent 0",
                                    "in-scope names the map cannot classify: 2"])
        self.assertEqual(len(names(r)), 6)

    def test_PHP_P76_static_calls_new_unbound_members_constructs_and_absent_names(self):
        # Closure::fromCallable and IntlChar::enumCharTypes are static methods of
        # surface classes; Html::escape's class is no surface class (absent);
        # PDO::FETCH_FUNC is a class constant (C4: no constants), counted, not
        # read. new SplFileObject binds the class; EvCheck is no surface class.
        # $S->createCollation is read against every method of that name
        # (ambiguous, two candidates); no surface method is setClientCallback
        # (unread). esc_html and isset are no surface function or construct.
        # eval, echo and the backtick operator are constructs; die is both the
        # construct (exit's other spelling) and 8.4's function Core.die, so it
        # is ambiguous. `if (...)` is syntax, not a name
        r = self.ok({A: rule(
            "pattern-either:\n"
            "  - pattern: Closure::fromCallable($C)\n"
            "  - pattern: \\IntlChar::enumCharTypes($C)\n"
            "  - pattern: Html::escape($X)\n"
            "  - pattern: $ST->fetch(PDO::FETCH_FUNC)\n"
            "  - pattern: new SplFileObject($F)\n"
            "  - pattern: new EvCheck($C)\n"
            "  - pattern: $S->createCollation($N, $C)\n"
            "  - pattern: $G->setClientCallback($C)\n"
            "  - pattern: esc_html($X)\n"
            "  - pattern: isset($X)\n"
            "  - pattern: eval($X)\n"
            "  - pattern: echo $X;\n"
            "  - pattern: '`...`'\n"
            "  - pattern: die($X)\n"
            "  - pattern: if ($X) { $Y; }\n")})
        self.assertEqual(names(r), [
            f"bound\tCore.Closure.fromCallable\t{A}\tunreviewed",
            f"bound\tSPL.SplFileObject\t{A}\tunreviewed",
            f"bound\tintl.IntlChar.enumCharTypes\t{A}\tunreviewed",
            f"bound\tlanguage.backtick\t{A}\tunreviewed",
            f"bound\tlanguage.echo\t{A}\tunreviewed",
            f"bound\tlanguage.eval\t{A}\tunreviewed",
            f"absent\tEvCheck\t{A}\tno surface class",
            f"absent\tHtml::escape\t{A}\tno surface class",
            f"absent\tesc_html\t{A}\tno surface function or construct",
            f"absent\tisset\t{A}\tno surface function or construct",
            f"ambiguous\t$ANY->createCollation\t{A}\tPDO.Pdo\\Sqlite.createCollation=unreviewed,"
            "sqlite3.SQLite3.createCollation=unreviewed",
            f"ambiguous\t$ANY->fetch\t{A}\tPDO.PDOStatement.fetch=unreviewed,mysqli.mysqli_stmt.fetch=unreviewed",
            f"ambiguous\tdie\t{A}\tCore.die=unreviewed,language.exit=unreviewed",
            f"unread\t$ANY->setClientCallback\t{A}\tno surface method ends in it",
        ])
        out = r.stdout.splitlines()
        self.assertIn("constants: class constants, not surface names (C4)\t1", out)
        self.assertEqual(out[-2:], ["counts bound 6 unread 1 ambiguous 3 absent 4",
                                    "in-scope names the map cannot classify: 9"])

    def test_PHP_P76_metavariable_values_in_a_name_position_and_stream_literals(self):
        # $FUNC's regex is matched as the engine matches it, anchored at the
        # start only: exec|system takes exec and system, not shell_exec. It takes
        # no method: the engine matches it against the whole callee text, so a
        # method call's `$pdo->exec` or `PDO::exec` does not start with exec.
        # (old_crypt_|old_decrypt_).+ takes no surface function: absent. $V's regex
        # is no name (its metavariable is an argument). $FUNCS takes the bare
        # names its metavariable-pattern lists. new $CLASS has no values: an open
        # name, dropped and counted. A php://filter/ URL binds its prefix id; a
        # gopher:// URL is no surface stream
        r = self.ok({A: rule(
            "pattern-either:\n"
            "  - patterns:\n"
            "    - pattern: $NAMED(...)\n"
            "    - metavariable-regex: {metavariable: $NAMED, regex: exec|system}\n"
            "  - patterns:\n"
            "    - pattern: $NONE(...)\n"
            "    - metavariable-regex: {metavariable: $NONE, regex: (old_crypt_|old_decrypt_).+}\n"
            "  - patterns:\n"
            "    - pattern: curl_setopt($H, CURLOPT_SSL_VERIFYPEER, $V)\n"
            "    - metavariable-regex: {metavariable: $V, regex: 0|false}\n"
            "  - patterns:\n"
            "    - pattern: $FUNCS($D)\n"
            "    - metavariable-pattern:\n"
            "        metavariable: $FUNCS\n"
            "        patterns:\n"
            "          - pattern-either:\n"
            "              - pattern: readfile\n"
            "              - pattern: curl_init\n"
            "  - pattern: new $CLASS(...)\n"
            "  - pattern: fopen('php://filter/read=x/resource=y', $M)\n"
            "  - pattern: fopen(\"gopher://h/x\", $M)\n")})
        self.assertEqual(names(r), [
            f"bound\tcurl.curl_init\t{A}\tunreviewed",
            f"bound\tcurl.curl_setopt\t{A}\tunreviewed",
            f"bound\tstandard.exec\t{A}\tmapped",
            f"bound\tstandard.fopen\t{A}\tunreviewed",
            f"bound\tstandard.readfile\t{A}\tunreviewed",
            f"bound\tstandard.system\t{A}\tunreviewed",
            f"bound\tstream.php://filter/\t{A}\tunreviewed",
            f"absent\t$NONE~(old_crypt_|old_decrypt_).+\t{A}\tno surface function, construct or method matches",
            f"absent\tgopher://h/x\t{A}\tno surface stream id is a prefix",
        ])
        out = r.stdout.splitlines()
        self.assertIn("dropped: open names (a metavariable with no values)\t1", out)
        self.assertEqual(out[-2:], ["counts bound 7 unread 0 ambiguous 0 absent 2",
                                    "in-scope names the map cannot classify: 6"])

    def test_PHP_P76_a_name_position_regex_python_cannot_compile_is_unread_not_a_crash(self):
        # PCRE takes a global flag mid-pattern, Python's re refuses it
        # (re.error); a repeat count past Python's bound raises OverflowError.
        # Each is an unread name, and the run goes on to read exec
        r = self.ok({A: rule(
            "pattern-either:\n"
            "  - patterns:\n"
            "    - pattern: $F(...)\n"
            "    - metavariable-regex: {metavariable: $F, regex: '.*\\b(?i)exec'}\n"
            "  - patterns:\n"
            "    - pattern: $G(...)\n"
            "    - metavariable-regex: {metavariable: $G, regex: 'a{99999999999}'}\n"
            "  - pattern: exec($X)\n")})
        got = names(r)
        self.assertEqual([l.split("\t")[:3] for l in got], [
            ["bound", "standard.exec", A],
            ["unread", "$F~.*\\b(?i)exec", A],
            ["unread", "$G~a{99999999999}", A],
        ])
        for l in got[1:]:
            self.assertTrue(l.split("\t")[3].startswith("a regex Python's re cannot compile"), l)
        self.assertEqual(r.stdout.splitlines()[-2], "counts bound 1 unread 2 ambiguous 0 absent 0")

    def test_PHP_P76_rule_text_in_a_name_is_printed_escaped(self):
        # a regex holding a tab or a backtick would split the tab-separated
        # line or the disposition's code span: it is printed as its ascii()
        # repr with the backtick as \x60. A stream literal holding a control
        # byte is no stream URL (not read)
        r = self.ok({A: rule(
            "pattern-either:\n"
            "  - patterns:\n"
            "    - pattern: $F(...)\n"
            "    - metavariable-regex: {metavariable: $F, regex: \"zz\\tq\"}\n"
            "  - patterns:\n"
            "    - pattern: $G(...)\n"
            "    - metavariable-regex: {metavariable: $G, regex: \"zz`q\"}\n"
            "  - pattern: \"fopen('gopher://h/\\x01x', $M)\"\n")})   # a YAML escape: a real 0x01 byte
        self.assertEqual(names(r), [
            f"bound\tstandard.fopen\t{A}\tunreviewed",
            f"absent\t$F~'zz\\tq'\t{A}\tno surface function, construct or method matches",
            f"absent\t$G~'zz\\x60q'\t{A}\tno surface function, construct or method matches",
        ])

    def test_PHP_P76_a_call_head_regex_also_takes_the_methods_it_matches(self):
        # the engine matches a call head's regex against a method call's and a
        # static call's name too (slice-16.md, fix round 1, the probe:
        # md5-used-as-password's sink matched `$zip->setPassword(...)`,
        # `$url->withPassword(...)` and `Foo::setPassword(...)`). So the eight
        # surface functions with `password` in their name bind, and each
        # surface method with it is `$ANY->m`, ambiguous over every method of
        # that name (grep over coverage/php-api-surface.txt)
        r = self.ok({A: rule(
            "patterns:\n"
            "  - pattern: $HEAD(...)\n"
            "  - metavariable-regex: {metavariable: $HEAD, regex: '(?i).*password.*'}\n")})
        self.assertEqual(names(r), [
            f"bound\toci8.oci_password_change\t{A}\tunreviewed",
            f"bound\toci8.ocipasswordchange\t{A}\tunreviewed",
            f"bound\tpgsql.pg_change_password\t{A}\tunreviewed",
            f"bound\tstandard.password_algos\t{A}\tunreviewed",
            f"bound\tstandard.password_get_info\t{A}\tunreviewed",
            f"bound\tstandard.password_hash\t{A}\tunreviewed",
            f"bound\tstandard.password_needs_rehash\t{A}\tunreviewed",
            f"bound\tstandard.password_verify\t{A}\tunreviewed",
            f"ambiguous\t$ANY->getPassword\t{A}\turi.Uri\\Rfc3986\\Uri.getPassword=unreviewed,"
            "uri.Uri\\WhatWg\\Url.getPassword=unreviewed",
            f"ambiguous\t$ANY->getRawPassword\t{A}\turi.Uri\\Rfc3986\\Uri.getRawPassword=unreviewed",
            f"ambiguous\t$ANY->setPassword\t{A}\turi.Uri\\WhatWg\\UrlBuilder.setPassword=unreviewed,"
            "zip.ZipArchive.setPassword=unreviewed",
            f"ambiguous\t$ANY->withPassword\t{A}\turi.Uri\\WhatWg\\Url.withPassword=unreviewed",
        ])
        self.assertEqual(r.stdout.splitlines()[-2:], ["counts bound 8 unread 0 ambiguous 4 absent 0",
                                                      "in-scope names the map cannot classify: 12"])

    def test_PHP_P76_a_call_head_regex_takes_a_method_only_through_the_callee_text_the_engine_gives(self):
        # the engine gives a call head's regex the whole callee: `$pdo->exec`,
        # `PDO::exec`, `$this->exec`, `\Uri WhatWg Url::parse` (slice-16.md, fix
        # round 2, the probe). exec-use's seven names, here in another order,
        # take the seven functions and no method (on the engine it matched
        # `exec($c);`, not `$pdo->exec($q);`, `$stmt->execute($a);`,
        # `PDO::exec($q);` or `$m->execute_query($q);`). A regex written with a class takes that
        # spelling's methods: `PDO::exec` reads `$ANY->exec`. A regex naming a
        # project's variable, `\$pdo->exec`, matches none of the receiver
        # spellings read (`$x`, `$this`): absent (slice-16.md Limits)
        r = self.ok({A: rule(
            "pattern-either:\n"
            "  - patterns:\n"
            "    - pattern: $RUN(...);\n"
            "    - pattern-not: $RUN(\"...\");\n"
            "    - metavariable-regex: {metavariable: $RUN, regex: system|shell_exec|proc_open|popen|pcntl_exec|passthru|exec}\n"
            "  - patterns:\n"
            "    - pattern: $G(...)\n"
            "    - metavariable-regex: {metavariable: $G, regex: 'PDO::exec'}\n"
            "  - patterns:\n"
            "    - pattern: $H(...)\n"
            "    - metavariable-regex: {metavariable: $H, regex: '\\$pdo->exec'}\n")})
        self.assertEqual(names(r), [
            f"bound\tpcntl.pcntl_exec\t{A}\tunreviewed",
            f"bound\tstandard.exec\t{A}\tmapped",
            f"bound\tstandard.passthru\t{A}\tunreviewed",
            f"bound\tstandard.popen\t{A}\tunreviewed",
            f"bound\tstandard.proc_open\t{A}\tunreviewed",
            f"bound\tstandard.shell_exec\t{A}\tunreviewed",
            f"bound\tstandard.system\t{A}\tunreviewed",
            f"absent\t$H~\\$pdo->exec\t{A}\tno surface function, construct or method matches",
            f"ambiguous\t$ANY->exec\t{A}\tPDO.PDO.exec=unreviewed,sqlite3.SQLite3.exec=unreviewed",
        ])

    def test_PHP_P76_a_name_regex_is_matched_case_sensitively_against_the_declared_spellings(self):
        # the engine matched `new SplFileObject`, not `new splfileobject`, for
        # the regex ^SplFileObject$, and likewise for a method and a function
        # name (slice-16.md, fix round 1, the probe). So a class, method or
        # function regex is matched against the surface's declared spellings:
        # ^SplFileObject$ and ^setPassword$ take their names, ^splfileobject$
        # and ^EXEC$ take none
        r = self.ok({A: rule(
            "pattern-either:\n"
            "  - patterns:\n"
            "    - pattern: new $C(...)\n"
            "    - metavariable-regex: {metavariable: $C, regex: ^SplFileObject$}\n"
            "  - patterns:\n"
            "    - pattern: new $D(...)\n"
            "    - metavariable-regex: {metavariable: $D, regex: ^splfileobject$}\n"
            "  - patterns:\n"
            "    - pattern: $O->$M(...)\n"
            "    - metavariable-regex: {metavariable: $M, regex: ^setPassword$}\n"
            "  - patterns:\n"
            "    - pattern: $F(...)\n"
            "    - metavariable-regex: {metavariable: $F, regex: ^EXEC$}\n")})
        self.assertEqual(names(r), [
            f"bound\tSPL.SplFileObject\t{A}\tunreviewed",
            f"absent\t$D~^splfileobject$\t{A}\tno surface class matches",
            f"absent\t$F~^EXEC$\t{A}\tno surface function, construct or method matches",
            f"ambiguous\t$ANY->setPassword\t{A}\turi.Uri\\WhatWg\\UrlBuilder.setPassword=unreviewed,"
            "zip.ZipArchive.setPassword=unreviewed",
        ])

    def test_PHP_P76_an_unmatched_quote_in_one_pattern_string_does_not_blank_the_others(self):
        # literals are blanked string by string: the apostrophe in the first
        # pattern's comment pairs with no quote of the next patterns, so exec
        # and system are read; the string is counted, and read with its stray
        # quote ignored (foo, no surface function)
        r = self.ok({A: rule(
            "pattern-either:\n"
            "  - pattern: \"// don't\\nfoo($X)\"\n"
            "  - pattern: exec($X)\n"
            "  - pattern: system('x')\n")})
        self.assertEqual(names(r), [
            f"bound\tstandard.exec\t{A}\tmapped",
            f"bound\tstandard.system\t{A}\tunreviewed",
            f"absent\tfoo\t{A}\tno surface function or construct",
        ])
        self.assertIn("unbalanced: pattern strings with an unmatched quote, read with it ignored\t1",
                      r.stdout.splitlines())

    def test_PHP_P76_a_scalar_type_or_a_construct_before_a_variable_binds_no_receiver(self):
        # `(int $x` and `(print $y` are no typed parameters of a class: no
        # binding line, and their members are read as on any unbound receiver
        # (setClientCallback: no surface method; fetchAll: PDOStatement's and
        # SQLite3Result's)
        r = self.ok({A: rule(
            "pattern-either:\n"
            "  - pattern: function f(int $x) { $x->setClientCallback(); }\n"
            "  - pattern: g(print $y, string $z); $y->fetchAll(); $z->fetchAll()\n")})
        self.assertEqual(lines(r, "binding"), [])
        self.assertEqual(names(r), [
            f"bound\tlanguage.print\t{A}\tunreviewed",
            f"absent\tg\t{A}\tno surface function or construct",
            f"ambiguous\t$ANY->fetchAll\t{A}\tPDO.PDOStatement.fetchAll=unreviewed,"
            "sqlite3.SQLite3Result.fetchAll=unreviewed",
            f"unread\t$ANY->setClientCallback\t{A}\tno surface method ends in it",
        ])

    def test_PHP_P76_a_regex_is_anchored_at_the_start_only_and_one_candidate_stays_ambiguous(self):
        # the engine anchors a metavariable-regex at the start only
        # (slice-16.md): `shell` takes shell_exec, and not escapeshellarg or
        # escapeshellcmd, which hold it later. A member of an unbound receiver
        # is ambiguous even when one surface method has its name
        r = self.ok({A: rule(
            "pattern-either:\n"
            "  - patterns:\n"
            "    - pattern: $F(...)\n"
            "    - metavariable-regex: {metavariable: $F, regex: shell}\n"
            "  - pattern: $Z->registerCancelCallback($C)\n")})
        self.assertEqual(names(r), [
            f"bound\tstandard.shell_exec\t{A}\tunreviewed",
            f"ambiguous\t$ANY->registerCancelCallback\t{A}\tzip.ZipArchive.registerCancelCallback=unreviewed",
        ])

    @needs_yaml
    def test_PHP_P76_a_repeated_name_position_is_read_once_and_readings_past_the_cap_are_refused(self):
        # a regex '' takes every function and method name. Written 3,000 times
        # on one head, `$F($X)` gives the readings of one; on 300 receivers,
        # `$On->$M()` multiplies past MAX_READINGS and is refused (exit 2)
        cx = _module()
        ix = cx.Index(cx.load_surface(str(ROOT / SURFACE)))
        rx = [{"metavariable-regex": {"metavariable": "$F", "regex": ""}}]
        one = cx.rule_names({"id": "r", "patterns": [{"pattern": "$F($X);"}, *rx]}, ix)
        many = cx.rule_names({"id": "r", "patterns": [{"pattern": "$F($X);\n" * 3000}, *rx]}, ix)
        self.assertGreater(len(one), 2000)
        self.assertEqual(len(many), len(one))
        r = check({A: rule(
            "patterns:\n"
            f"  - pattern: '{' '.join(f'$O{i}->$M();' for i in range(300))}'\n"
            "  - metavariable-regex: {metavariable: $M, regex: ''}\n")})
        self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr)
        self.assertIn("too many readings", r.stderr)

    def test_PHP_P76_readings_are_capped_over_the_run_not_per_rule(self):
        # ten rules, each `$F($X)` with the regex '': each gives 3,899
        # readings, under MAX_READINGS alone, and 38,990 together, over it:
        # refused (exit 2), as one rule over the cap is
        body = "".join(f"  - id: r{i}\n    languages: [php]\n    severity: INFO\n    message: m\n"
                       "    patterns:\n      - pattern: $F($X)\n"
                       "      - metavariable-regex: {metavariable: $F, regex: ''}\n" for i in range(10))
        r = check({A: "rules:\n" + body})
        self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr)
        self.assertIn("too many readings", r.stderr)

    @needs_yaml
    def test_PHP_P76_compiling_a_regex_is_inside_the_matching_budget(self):
        # a 70-byte case-insensitive class regex takes about 17 ms to compile.
        # With the budget at 2 ms, reading it over an empty set of names is
        # refused (Slow): the compile is timed, not only the matching. Each
        # regex is new, so re's compile cache cannot answer it
        cx = _module()
        ix = cx.Index(cx.load_surface(str(ROOT / SURFACE)))
        rx = "(?i)" + "[\u0000-\U0010ffff]" * 8 + f"z{os.getpid()}{time.monotonic_ns()}"
        values = ({"$F": [rx]}, {})
        with unittest.mock.patch.object(cx, "MAX_MATCH_SECONDS", 0.002):
            with self.assertRaises(cx.Slow):
                cx.expand("$F", cx.Universe(ix, [], "no name"), values, "w")

    def test_PHP_P76_metavariable_regexes_count_toward_the_rule_text_cap(self):
        # 300 regexes of 250 bytes on argument metavariables are 75,000 bytes
        # of rule text beside a 9-byte pattern: refused (exit 2)
        regexes = "".join(f"  - metavariable-regex: {{metavariable: $A{i}, regex: '{'a' * 250}'}}\n"
                          for i in range(300))
        r = check({A: rule("patterns:\n  - pattern: exec($X)\n" + regexes)})
        self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr)
        self.assertIn("over the 65536-byte cap", r.stderr)

    def test_PHP_P76_a_regex_that_backtracks_past_the_matching_budget_is_refused(self):
        # ([a-z_]+)+! backtracks for minutes over the surface's names. The
        # script runs in a child with MAX_MATCH_SECONDS set to 1: it exits 2
        # within seconds, with nothing on stdout (the child's own timeout, 60 s,
        # is the red's bound)
        with tempfile.TemporaryDirectory() as d:
            repo = Rules(d)
            sha = repo.commit({A: rule(
                "patterns:\n  - pattern: $F(...)\n"
                "  - metavariable-regex: {metavariable: $F, regex: '([a-z_]+)+!'}\n")})
            code = ("import importlib.util, sys\n"
                    f"spec = importlib.util.spec_from_file_location('cx', {str(SCRIPT)!r})\n"
                    "cx = importlib.util.module_from_spec(spec); spec.loader.exec_module(cx)\n"
                    "cx.MAX_MATCH_SECONDS = 1\n"
                    "sys.exit(cx.main(sys.argv[1:]))\n")
            start = time.monotonic()
            r = subprocess.run([PY, "-I", "-c", code, "--rules", str(repo.path), "--sha", sha, "--surface", SURFACE,
                                "--map", str(_MAP["path"])], capture_output=True, text=True, cwd=ROOT, timeout=60)
            took = time.monotonic() - start
        self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr)
        self.assertIn("over the 1-second regex matching budget", r.stderr)
        self.assertLess(took, 30)

    def test_PHP_P76_no_php_rule_no_name_read_and_a_regex_over_the_cap_are_refused(self):
        # a zero from no work is no measurement: a php/lang holding only a
        # python rule gives no PHP rule; PHP rules naming no surface-shaped name
        # give no name (exit 1 each, nothing on stdout). A name-position regex
        # over 256 bytes is refused unread (exit 2)
        got = {"python": check({A: rule("pattern: exec($X)\n", langs="[python]")}),
               "no name": check({A: rule("pattern-either:\n  - pattern: $X + $Y\n  - pattern: if ($X) { $Y; }\n")}),
               "long regex": check({A: rule(
                   "patterns:\n  - pattern: $F(...)\n"
                   f"  - metavariable-regex: {{metavariable: $F, regex: '{'a|' * 128}b'}}\n")})}
        for what in ("python", "no name"):
            self.assertEqual((got[what].returncode, got[what].stdout), (1, ""), f"{what}: {got[what].stderr}")
        self.assertIn("no PHP rule in php/lang", got["python"].stderr)
        self.assertIn("1 rules, but no PHP name read", got["no name"].stderr)
        self.assertEqual((got["long regex"].returncode, got["long regex"].stdout), (2, ""), got["long regex"].stderr)
        self.assertIn("over the 256-byte cap", got["long regex"].stderr)


if __name__ == "__main__":
    unittest.main()
