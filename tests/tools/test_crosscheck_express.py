"""
docs/plans/express-map/evidence/crosscheck-express.py (express-map E46, E47;
C7, C20, C47, C60): the Express names Opengrep's bundled Express rules use,
read from the pinned rules commit as git blobs, with handler parameters bound
by arity, against the Express surface and map.

Each test builds a fixture rules repository in a temporary directory that
mirrors the real layout: an outer repository with the rules repository at
tests/semgrep-rules, a submodule whose `.git` is a file pointing into the outer
repository's .git/modules. The script runs through its command line, as the
witness runs it, with the committed Express surface and a fixed scratch map
(MAP_TEXT), so the expected states do not move with
maps/javascript-ext-express.yaml. Every expected id and state below was read
by hand from coverage/javascript-ext-express-api-surface.txt and MAP_TEXT;
every expected blob hash is git's object hash of the committed text, computed
here with hashlib, not by the script's git read.

The script needs neither node nor the engine; JS_REQUIRED=1 changes nothing here.
"""
import hashlib, importlib.util, os, pathlib, re, shutil, signal, subprocess, sys, tempfile, time, unittest
import unittest.mock, zlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
try:
    import yaml  # noqa: F401
    HAVE_YAML = True
except ImportError:
    HAVE_YAML = False
# These tests import build/ or tools/ code that needs PyYAML; .venv-oracle (make oracle-test)
# has none and must not get it (C41). make unit runs them with the repo's .venv (release C74).
needs_yaml = unittest.skipUnless(HAVE_YAML, "needs PyYAML: runs under make unit (.venv)")
SCRIPT = ROOT / "docs/plans/express-map/evidence/crosscheck-express.py"
PY = str(ROOT / ".venv/bin/python") if (ROOT / ".venv/bin/python").exists() else sys.executable
SURFACE = "coverage/javascript-ext-express-api-surface.txt"
GIT = shutil.which("git")
assert GIT, "git not on PATH"
# the two rule files outside javascript/express that the fixed list names (C7)
CSRF = "javascript/lang/security/detect-no-csrf-before-method-override.yaml"
SEQ = "javascript/sequelize/security/audit/sequelize-injection-express.yaml"

# mapped: express.Request.query; excluded: express.Response.redirect and
# express.csrf; everything else unreviewed
MAP_TEXT = """\
lang: javascript
surface: coverage/javascript-ext-express-api-surface.txt
entries:
  - {api: express.Request.query, role: source, facet: http-request}
exclusions:
  - {match: express.Response.redirect, reason: test}
  - {match: express.csrf, reason: test}
"""
_MAP: dict = {}


def setUpModule():
    _MAP["dir"] = tempfile.TemporaryDirectory()
    _MAP["path"] = pathlib.Path(_MAP["dir"].name) / "javascript-ext-express.yaml"
    _MAP["path"].write_text(MAP_TEXT)


def tearDownModule():
    _MAP.pop("dir").cleanup()


def rule(body, rid="r", langs="[javascript, typescript]"):
    """one rule file's text: `body` is the rule's pattern keys, indented under the rule"""
    head = (f"rules:\n  - id: {rid}\n    languages: {langs}\n    severity: INFO\n"
            "    message: express.json() is never read from a message\n")
    return head + "".join(f"    {l}\n" for l in body.splitlines())


def blob(text):
    """git's object hash of a blob holding `text`"""
    data = text.encode()
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


# the two named files in every fixture commit unless a test replaces them
NAMED = {CSRF: rule("pattern: express.csrf()\n"), SEQ: rule("pattern: express.urlencoded($O)\n")}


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
            if isinstance(text, bytes):
                (self.path / rel).write_bytes(text)
            else:
                (self.path / rel).write_text(text)

    def commit(self, files):
        """commit `files` (with the named files unless given) and return the commit's full SHA"""
        self.write({**NAMED, **files})
        self.git(self.path, "add", "-A")
        self.git(self.path, "commit", "-q", "-m", "fixture")
        return self.git(self.path, "rev-parse", "HEAD")


def _module():
    """the script, imported in process (for the tests that watch its git reads)"""
    spec = importlib.util.spec_from_file_location("crosscheck_express", SCRIPT)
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


def _commit_tree(repo, express):
    """a commit whose tree holds `express` at javascript/express; its full SHA"""
    top = _mktree(repo, [f"040000 tree {_mktree(repo, [f'040000 tree {express}' + chr(9) + 'express'])}\tjavascript"])
    return subprocess.run([GIT, "-c", "user.name=t", "-c", "user.email=t@example.invalid", "commit-tree", top,
                           "-m", "fixture"], cwd=repo.path, env=repo.env, capture_output=True,
                          check=True).stdout.decode().strip()


def run(rules_repo, sha, env=None):
    return subprocess.run([PY, str(SCRIPT), "--map", str(_MAP["path"]), "--surface", SURFACE,
                           "--rules-repo", str(rules_repo), "--sha", sha],
                          capture_output=True, text=True, cwd=ROOT, timeout=300, env=env)


def lines(r, head):
    """the output lines that start with `head` and a tab"""
    return [l for l in r.stdout.splitlines() if l.startswith(head + "\t")]


class PinnedBlobs(unittest.TestCase):

    def ok(self, r):
        self.assertEqual(r.returncode, 0, r.stderr)
        return r

    def test_EX_E46_only_the_fixed_list_is_read_from_the_pinned_commit(self):
        # committed: two rule files under javascript/express (one nested, one
        # .yml), a .js fixture beside them, the two named files, and a rule in
        # another directory, outside the list. The working tree then gets a
        # planted untracked rule under javascript/express and a changed a.yaml:
        # neither is read, so express.text and express.Router are no names
        with tempfile.TemporaryDirectory() as d:
            repo = Rules(d)
            files = {"javascript/express/a.yaml": rule("pattern: express.static($P)\n"),
                     "javascript/express/sub/b.yml": rule("pattern: express.json()\n"),
                     "javascript/express/a.js": "express.static(p)\n",
                     "javascript/lang/other.yaml": rule("pattern: express.raw()\n")}
            sha = repo.commit(files)
            repo.write({"javascript/express/planted.yaml": rule("pattern: express.text()\n"),
                        "javascript/express/a.yaml": rule("pattern: express.Router()\n")})
            r = self.ok(run(repo.path, sha))
        self.assertIn(f"rules {sha}", r.stdout.splitlines())
        self.assertEqual(lines(r, "file"), [
            f"file\t{blob(files['javascript/express/a.yaml'])}\tjavascript/express/a.yaml",
            f"file\t{blob(files['javascript/express/sub/b.yml'])}\tjavascript/express/sub/b.yml",
            f"file\t{blob(NAMED[CSRF])}\t{CSRF}",
            f"file\t{blob(NAMED[SEQ])}\t{SEQ}",
        ])
        self.assertIn("files 4", r.stdout.splitlines())
        self.assertEqual(lines(r, "bound"), [
            f"bound\texpress.csrf\t{CSRF}\texcluded",
            "bound\texpress.json\tjavascript/express/sub/b.yml\tunreviewed",
            "bound\texpress.static\tjavascript/express/a.yaml\tunreviewed",
            f"bound\texpress.urlencoded\t{SEQ}\tunreviewed",
        ])
        self.assertEqual(r.stdout.splitlines()[-2:], [
            "counts bound 4 unread 0 ambiguous 0 absent 0",
            "in-scope names the map cannot classify: 3",
        ])

    def test_EX_E46_every_listed_entry_and_rule_is_read_or_counted(self):
        # the tree lists 6 entries: a.yaml, a.js (not .yaml), link.yaml (a
        # symlink, mode 120000), sub (a submodule, 160000) and the two named
        # files; 3 are read. a.yaml holds 3 rules: one JavaScript, one
        # `languages: [regex]` (a template rule) and one that is no mapping;
        # with the named files' 2 rules, 5 in all, 3 read
        with tempfile.TemporaryDirectory() as d:
            repo = Rules(d)
            repo.write({**NAMED, "javascript/express/a.js": "express.static(p)\n",
                        "javascript/express/a.yaml": rule("pattern: express.static($P)\n") + (
                            "  - id: t\n    languages: [regex]\n    severity: INFO\n    message: m\n"
                            "    pattern-regex: '<%-'\n  - 7\n")})
            (repo.path / "javascript/express/link.yaml").symlink_to("a.yaml")
            repo.git(repo.path, "add", "-A")
            repo.git(repo.path, "update-index", "--add", "--cacheinfo", f"160000,{'1' * 40},javascript/express/sub")
            repo.git(repo.path, "commit", "-q", "-m", "fixture")
            r = self.ok(run(repo.path, repo.git(repo.path, "rev-parse", "HEAD")))
        out = r.stdout.splitlines()
        self.assertIn("files 3", out)
        self.assertIn("entries skipped: link 1, submodule 1, other 1", out)
        self.assertIn("rules read 3, not JS/TS 1, not a mapping 1", out)
        def numbers(head):
            return [int(n) for l in out if l.startswith(head) for n in re.findall(r"\d+", l)]
        self.assertEqual(sum(numbers("files ")) + sum(numbers("entries skipped:")), 6)   # every entry read or skipped
        self.assertEqual(sum(numbers("rules read ")), 5)                                # every rule read or counted
        self.assertEqual(names(r), [
            f"bound\texpress.csrf\t{CSRF}\texcluded",
            "bound\texpress.static\tjavascript/express/a.yaml\tunreviewed",
            f"bound\texpress.urlencoded\t{SEQ}\tunreviewed",
        ])

    def test_EX_E46_an_alias_blob_and_a_blob_over_the_cap_are_refused(self):
        # four commits of one repository, each read by its SHA: the first reads;
        # the second adds a blob with a YAML alias (refused, exit 2); the third
        # makes that blob a rule of exactly 1,000,000 bytes (read), the fourth
        # one byte longer (refused before it is read)
        def padded(size):
            text = rule("pattern: express.json()\n")
            return text + "#" * (size - len(text.encode()) - 1) + "\n"
        with tempfile.TemporaryDirectory() as d:
            repo = Rules(d)
            shas = [repo.commit({"javascript/express/a.yaml": rule("pattern: express.static($P)\n")})]
            shas.append(repo.commit({"javascript/express/l.yaml": (
                "x: &x [express.json()]\nrules:\n  - id: l\n    languages: [javascript]\n    pattern-either: *x\n")}))
            shas.append(repo.commit({"javascript/express/l.yaml": padded(1_000_000)}))
            shas.append(repo.commit({"javascript/express/l.yaml": padded(1_000_001)}))
            first, alias, at_cap, over = (run(repo.path, s) for s in shas)
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual((alias.returncode, alias.stdout), (2, ""), alias.stderr)
        self.assertIn("javascript/express/l.yaml", alias.stderr)
        self.assertIn("a YAML alias is refused", alias.stderr)
        self.assertEqual(at_cap.returncode, 0, at_cap.stderr)
        self.assertIn("bound\texpress.json\tjavascript/express/l.yaml\tunreviewed", at_cap.stdout.splitlines())
        self.assertEqual((over.returncode, over.stdout), (2, ""), over.stderr)
        self.assertIn("javascript/express/l.yaml: 1000001 bytes, over the 1000000-byte cap", over.stderr)

    def test_EX_E46_a_promisor_remote_in_the_repo_config_runs_no_command(self):
        # the rules repository's own .git/config makes origin a promisor remote
        # whose url is an ext:: command: a missing object (a --sha the store
        # lacks) would make git lazily fetch it and run the command. The run is
        # refused and the marker file is never made
        with tempfile.TemporaryDirectory() as d:
            repo = Rules(d)
            repo.commit({"javascript/express/a.yaml": rule("pattern: express.static($P)\n")})
            marker = pathlib.Path(d) / "PWNED_LAZY"
            for k, v in (("core.repositoryformatversion", "1"), ("extensions.partialClone", "origin"),
                         ("remote.origin.promisor", "true"), ("remote.origin.url", f"ext::sh -c touch% {marker}"),
                         ("protocol.ext.allow", "always")):
                repo.git(repo.path, "config", k, v)
            r = run(repo.path, "ab" * 20)
            made = marker.exists()
        self.assertNotEqual(r.returncode, 0, r.stdout)
        self.assertEqual(r.stdout, "")
        self.assertFalse(made, "the promisor remote's command ran")

    def test_EX_E46_a_blob_whose_bytes_do_not_hash_to_its_id_is_refused(self):
        # a.yaml's loose object is rewritten in place with other content (a
        # rule naming express.Router): git hands it out under the old id, so
        # the read re-hashes every blob and refuses the mismatch
        with tempfile.TemporaryDirectory() as d:
            repo = Rules(d)
            text = rule("pattern: express.static($P)\n")
            sha = repo.commit({"javascript/express/a.yaml": text})
            oid = blob(text)
            obj = repo.outer / ".git/modules/tests/semgrep-rules/objects" / oid[:2] / oid[2:]
            other = rule("pattern: express.Router()\n").encode()
            obj.chmod(0o644)
            obj.write_bytes(zlib.compress(b"blob %d\0" % len(other) + other))
            r = run(repo.path, sha)
        self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr)
        self.assertIn(f"javascript/express/a.yaml: blob {oid} does not hash to its id", r.stderr)

    def test_EX_E46_a_blob_whose_header_misstates_its_size_is_refused(self):
        # a loose object whose header says 10 bytes holds 999,000, and the true
        # hash of the 999,000 bytes names it: `cat-file -s` says 10 and
        # `cat-file blob` streams all of it, so 11 names on it pass the total
        # cap at 110 bytes. The read stops at the header's size plus one byte
        # and refuses. A header that says more than the object holds (git
        # exits 0 on the short read) is refused too. Each exits 2
        small = rule("pattern: express.json()\n")
        big = (small + "#" * (999_000 - len(small.encode()) - 1) + "\n").encode()
        short = rule("pattern: express.static($P)\n").encode()
        got = {}
        for what, files, data, header in (
                ("long", {f"javascript/express/b{i:02}.yaml": big for i in range(11)}, big, 10),
                ("short", {"javascript/express/a.yaml": short}, short, len(short) + 1000)):
            with tempfile.TemporaryDirectory() as d:
                repo = Rules(d)
                sha = repo.commit(files)
                oid = hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()
                obj = repo.outer / ".git/modules/tests/semgrep-rules/objects" / oid[:2] / oid[2:]
                obj.chmod(0o644)
                obj.write_bytes(zlib.compress(b"blob %d\0" % header + data))
                got[what] = (oid, run(repo.path, sha))
        for what, (oid, r) in got.items():
            self.assertEqual((r.returncode, r.stdout), (2, ""), f"{what}: {r.stderr}")
        oid, r = got["long"]
        self.assertIn(f"javascript/express/b00.yaml: blob {oid} holds more than the 10 bytes its header gives",
                      r.stderr)
        oid, r = got["short"]
        self.assertIn(f"javascript/express/a.yaml: blob {oid} holds {len(short)} bytes, not the "
                      f"{len(short) + 1000} its header gives", r.stderr)

    @needs_yaml
    def test_EX_E46_a_tree_bomb_is_cut_at_the_entry_cap_and_a_long_record_is_refused(self):
        # four levels of 16 subtrees over one blob list 65,536 entries from
        # six objects. The listing is read through a pipe: at the 501st record
        # the read stops and git is killed, so git ends on SIGKILL and the
        # bytes read are a small part of the whole listing. An entry name of
        # 5,000 characters is over the record bound. Each exits 2. Run in
        # process, with Popen wrapped to count the bytes read from git's stdout
        cx = _module()
        with tempfile.TemporaryDirectory() as d:
            repo = Rules(d)
            oid = _hash(repo, rule("pattern: express.json()\n"))
            tree = _mktree(repo, [f"100644 blob {oid}\tf{i:x}.yaml" for i in range(16)])
            for _ in range(3):
                tree = _mktree(repo, [f"040000 tree {tree}\td{i:x}" for i in range(16)])
            sha = _commit_tree(repo, tree)
            full = subprocess.run([GIT, "ls-tree", "-r", "-z", "--full-tree", sha, "--", "javascript/express"],
                                  cwd=repo.path, env=repo.env, capture_output=True, check=True).stdout
            seen = []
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
            with unittest.mock.patch.object(cx.subprocess, "Popen", Counting):
                with self.assertRaises(cx.Unsafe) as bomb:
                    cx.pinned_blobs(repo.path, sha)
            long_sha = _commit_tree(repo, _mktree(repo, [f"100644 blob {oid}\t{'a' * 5000}.yaml"]))
            r = run(repo.path, long_sha)
        self.assertEqual(full.count(b"\0"), 65_536)
        self.assertIn(f"{sha}: 501 entries, over the 500-entry cap", str(bomb.exception))
        listing = [p for argv, p in seen if "ls-tree" in argv]
        self.assertEqual(len(listing), 1)
        self.assertEqual(listing[0].returncode, -signal.SIGKILL)
        self.assertLess(listing[0].read_bytes, len(full) // 10)
        self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr)
        self.assertIn(f"{long_sha}: a tree record over the 4096-byte bound", r.stderr)

    def test_EX_E46_repository_text_in_an_error_is_printed_escaped(self):
        # the rules repository's config can put a newline, a forged last line
        # and a terminal escape into an error: core.worktree into the top-level
        # check's message, and an include.path naming a broken file into git's
        # own stderr. Each exits non-zero with stderr holding no ESC byte and
        # no line equal to the forged one
        forged = "in-scope names the map cannot classify: 0"
        got = {}
        for what in ("worktree", "stderr"):
            with tempfile.TemporaryDirectory() as d:
                repo = Rules(d)
                sha = repo.commit({"javascript/express/a.yaml": rule("pattern: express.json()\n")})
                bad = f"/tmp/x\n{forged}\n\x1b]0;TITLE\x07"
                if what == "stderr":
                    bad = str(pathlib.Path(d) / f"bad\n{forged}\n\x1b]0;T\x07")
                    pathlib.Path(bad).write_text("[[[")
                repo.git(repo.path, "config", "core.worktree" if what == "worktree" else "include.path", bad)
                got[what] = run(repo.path, sha)
        for what, r in got.items():
            self.assertNotEqual(r.returncode, 0, f"{what}: {r.stdout}")
            self.assertEqual(r.stdout, "", what)
            self.assertNotIn("\x1b", r.stderr, what)
            self.assertNotIn(forged, r.stderr.splitlines(), what)
        self.assertIn("not the top level of its repository", got["worktree"].stderr)
        self.assertIn("bad config line 1", got["stderr"].stderr)

    def test_EX_E46_more_entries_or_bytes_than_the_caps_are_refused(self):
        # one small blob under 499 names (with the two named files, 501 entries
        # to read) is over the 500-entry cap; one 999,000-byte blob under 11
        # names is over the 10,000,000-byte total cap. Each exits 2
        small = rule("pattern: express.json()\n")
        big = small + "#" * (999_000 - len(small.encode()) - 1) + "\n"
        got = {}
        for what, files in (("count", {f"javascript/express/f{i:03}.yaml": small for i in range(499)}),
                            ("bytes", {f"javascript/express/b{i:02}.yaml": big for i in range(11)})):
            with tempfile.TemporaryDirectory() as d:
                repo = Rules(d)
                got[what] = run(repo.path, repo.commit(files))
        for what, r in got.items():
            self.assertEqual((r.returncode, r.stdout), (2, ""), f"{what}: {r.stderr}")
        self.assertIn("501 entries, over the 500-entry cap", got["count"].stderr)
        self.assertIn("over the 10000000-byte total cap", got["bytes"].stderr)

    def test_EX_E46_a_path_outside_the_plain_alphabet_is_refused_before_anything_prints(self):
        # a tree entry named with a newline and ESC could print a forged line
        # (`in-scope names the map cannot classify: 0`); one whose name is no
        # UTF-8 cannot be decoded. Each is refused, exit 2, nothing on stdout
        forged = b"javascript/express/x.yaml\n\x1b[2Kin-scope names the map cannot classify: 0\n.yaml"
        latin = b"javascript/express/\xff.yaml"
        got = {}
        for what, name in (("forged", forged), ("latin", latin)):
            with tempfile.TemporaryDirectory() as d:
                repo = Rules(d)
                text = rule("pattern: express.json()\n")
                (pathlib.Path(d) / "x.yaml").write_text(text)
                oid = repo.git(repo.path, "hash-object", "-w", str(pathlib.Path(d) / "x.yaml"))
                repo.write(NAMED)
                repo.git(repo.path, "add", "-A")
                subprocess.run([GIT, "update-index", "--add", "--cacheinfo", b"100644," + oid.encode() + b"," + name],
                               cwd=repo.path, env=repo.env, check=True, capture_output=True)
                repo.git(repo.path, "commit", "-q", "-m", "fixture")
                got[what] = run(repo.path, repo.git(repo.path, "rev-parse", "HEAD"))
        for what, r in got.items():
            self.assertEqual((r.returncode, r.stdout), (2, ""), f"{what}: {r.stderr}")
        self.assertIn("a tree path outside [A-Za-z0-9._/-]", got["forged"].stderr)
        self.assertIn("a tree path that is not UTF-8", got["latin"].stderr)

    def test_EX_E46_a_blob_not_utf8_or_without_a_rules_list_is_refused(self):
        # a fixed-list blob that does not read leaves a hole in the claim: a
        # byte that is no UTF-8, or a YAML document with no `rules` list, exits
        # 2 with nothing on stdout, not a skip
        with tempfile.TemporaryDirectory() as d:
            repo = Rules(d)
            bad = repo.commit({"javascript/express/b.yaml": rule("pattern: express.json()\n").encode() + b"# \xff\n"})
            repo.git(repo.path, "rm", "-q", "javascript/express/b.yaml")
            norules = repo.commit({"javascript/express/n.yaml": "foo: 1\n"})
            got = {"utf8": run(repo.path, bad), "no rules": run(repo.path, norules)}
        for what, r in got.items():
            self.assertEqual((r.returncode, r.stdout), (2, ""), f"{what}: {r.stderr}")
        self.assertIn("javascript/express/b.yaml: not UTF-8: refused", got["utf8"].stderr)
        self.assertIn("javascript/express/n.yaml: no `rules` list: refused", got["no rules"].stderr)

    def test_EX_E46_the_callers_git_environment_and_config_do_not_reach_the_read(self):
        # the caller's environment names a decoy repository (GIT_DIR), a global
        # config git cannot parse (GIT_CONFIG_GLOBAL, and HOME's .gitconfig) and
        # core.bare=true through GIT_CONFIG_COUNT: each would make git fail or
        # read elsewhere if it reached the git calls. The run equals the plain one
        with tempfile.TemporaryDirectory() as d:
            repo = Rules(d)
            sha = repo.commit({"javascript/express/a.yaml": rule("pattern: express.static($P)\n")})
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
        self.assertEqual(plain.returncode, 0, plain.stderr)
        self.assertEqual((hostile.returncode, hostile.stdout), (0, plain.stdout), hostile.stderr)

    def test_EX_E46_a_replace_ref_in_the_rules_repository_does_not_change_the_blob_read(self):
        # `git replace` makes git hand out another object for a.yaml's blob (a
        # rule naming express.Router) wherever it reads it, unless told not to:
        # the read is the committed blob, express.static
        with tempfile.TemporaryDirectory() as d:
            repo = Rules(d)
            text = rule("pattern: express.static($P)\n")
            sha = repo.commit({"javascript/express/a.yaml": text})
            (pathlib.Path(d) / "other.yaml").write_text(rule("pattern: express.Router()\n"))
            other = repo.git(repo.path, "hash-object", "-w", str(pathlib.Path(d) / "other.yaml"))
            repo.git(repo.path, "replace", blob(text), other)
            r = run(repo.path, sha)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"file\t{blob(text)}\tjavascript/express/a.yaml", r.stdout.splitlines())
        self.assertIn("bound\texpress.static\tjavascript/express/a.yaml\tunreviewed", r.stdout.splitlines())
        self.assertNotIn("express.Router", r.stdout)

    def test_EX_E46_a_directory_inside_another_repository_a_bad_sha_and_a_missing_named_file_are_refused(self):
        # rules/ is a plain directory committed in the outer repository: git
        # would resolve paths against the outer root, so it is refused. A SHA
        # cut to 12 digits, a 40-hex blob hash and a commit without one of the
        # two named files are refused too, each exit 1 with nothing on stdout
        with tempfile.TemporaryDirectory() as d:
            repo = Rules(d)
            files = {"javascript/express/a.yaml": rule("pattern: express.static($P)\n")}
            sha = repo.commit(files)
            plain = repo.outer / "rules"
            for rel, text in {**NAMED, **files}.items():
                (plain / rel).parent.mkdir(parents=True, exist_ok=True)
                (plain / rel).write_text(text)
            repo.git(repo.outer, "add", "rules")
            repo.git(repo.outer, "commit", "-q", "-m", "outer")
            outer_sha = repo.git(repo.outer, "rev-parse", "HEAD")
            repo.git(repo.path, "rm", "-q", SEQ)
            repo.git(repo.path, "commit", "-q", "-m", "no sequelize rule")
            no_named = repo.git(repo.path, "rev-parse", "HEAD")
            got = {"subdirectory": run(plain, outer_sha), "short": run(repo.path, sha[:12]),
                   "blob": run(repo.path, blob(NAMED[CSRF])), "no named": run(repo.path, no_named)}
            top = str(repo.outer.resolve())
        for what, r in got.items():
            self.assertEqual((r.returncode, r.stdout), (1, ""), f"{what}: {r.stderr}")
        self.assertIn(f"rules: not the top level of its repository ({top!r})", got["subdirectory"].stderr)
        self.assertIn(f"--sha '{sha[:12]}': not a full 40-hex commit SHA", got["short"].stderr)
        self.assertIn("rev-parse --verify", got["blob"].stderr)
        self.assertIn(f"{no_named}: no blob {SEQ}", got["no named"].stderr)


def names(r):
    """the per-name lines of the four classes"""
    return [l for l in r.stdout.splitlines() if l.split("\t")[0] in ("bound", "absent", "ambiguous", "unread")]


class Binding(unittest.TestCase):

    def check(self, files):
        with tempfile.TemporaryDirectory() as d:
            repo = Rules(d)
            r = run(repo.path, repo.commit(files))
        self.assertEqual(r.returncode, 0, r.stderr)
        return r

    def test_EX_E47_handler_parameters_are_bound_by_arity_and_the_counts_sum(self):
        # 2 parameters: $REQ is req; 4 (an error handler): $E is err, $Q req,
        # $S res, $N next; 3, an annotated arrow: $A req, $B res, $C next.
        # $E.message is no Express name, and $C has no member: neither is read.
        # A destructured first parameter takes its slot and binds nothing: in
        # `({ $DQ }: Request, $RS: Response, $NX) =>`, $RS is res, $NX next, $DQ
        # nothing (fresh names, since $REQ and $RES are bound above)
        h = "javascript/express/h.yaml"
        r = self.check({h: rule(
            "pattern-either:\n"
            "  - pattern-inside: function ($REQ,$RES) { ... $REQ.query ... }\n"
            "  - pattern: |\n"
            "      function $F($E, $Q, $S, $N) {\n"
            "        $S.status(500);\n"
            "        $S.redirect($Q.originalUrl, $E.message);\n"
            "      }\n"
            "  - pattern: |\n"
            "      ($A: Request, $B: Response, $C: NextFunction) => { $B.send($A.body); $C(); }\n"
            "  - pattern: |\n"
            "      ({ $DQ }: Request, $RS: Response, $NX) => { $RS.json($DQ); }\n")})
        self.assertEqual(lines(r, "binding"), [
            f"binding\t$A\texpress.Request\t{h}",
            f"binding\t$B\texpress.Response\t{h}",
            f"binding\t$C\texpress.NextFunction\t{h}",
            f"binding\t$E\t-\t{h}",
            f"binding\t$N\texpress.NextFunction\t{h}",
            f"binding\t$NX\texpress.NextFunction\t{h}",
            f"binding\t$Q\texpress.Request\t{h}",
            f"binding\t$REQ\texpress.Request\t{h}",
            f"binding\t$RES\texpress.Response\t{h}",
            f"binding\t$RS\texpress.Response\t{h}",
            f"binding\t$S\texpress.Response\t{h}",
        ])
        self.assertEqual(names(r), [
            f"bound\texpress.Request.body\t{h}\tunreviewed",
            f"bound\texpress.Request.originalUrl\t{h}\tunreviewed",
            f"bound\texpress.Request.query\t{h}\tmapped",
            f"bound\texpress.Response.json\t{h}\tunreviewed",
            f"bound\texpress.Response.redirect\t{h}\texcluded",
            f"bound\texpress.Response.send\t{h}\tunreviewed",
            f"bound\texpress.Response.status\t{h}\tunreviewed",
            f"bound\texpress.csrf\t{CSRF}\texcluded",
            f"bound\texpress.urlencoded\t{SEQ}\tunreviewed",
        ])
        self.assertNotIn("message", r.stdout)
        self.assertEqual(r.stdout.splitlines()[-2:], [
            "counts bound 9 unread 0 ambiguous 0 absent 0",
            "in-scope names the map cannot classify: 6",
        ])

    def test_EX_E47_a_long_parameter_reads_in_linear_time_and_a_rule_over_64_kb_is_refused(self):
        # a parameter of 40,000 spaces between a name and a stray `x` made the
        # parameter regex backtrack quadratically; the run finishes in under 2 s
        # with $B still bound as res. A rule whose pattern text is over 64 KB
        # is refused, exit 2
        slow = "javascript/express/s.yaml"
        r_text = rule("pattern: |\n  function ($A" + " " * 40_000 + "x, $B) { $B.send() }\n  function ($Q, $S) { $S.json() }\n")
        with tempfile.TemporaryDirectory() as d:
            repo = Rules(d)
            sha = repo.commit({slow: r_text})
            t0 = time.monotonic()
            r = run(repo.path, sha)
            seconds = time.monotonic() - t0
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertLess(seconds, 2.0)
        # the long first parameter is no name and binds nothing; $B is still res
        self.assertEqual(lines(r, "binding"), [f"binding\t$B\texpress.Response\t{slow}",
                                                f"binding\t$Q\texpress.Request\t{slow}",
                                                f"binding\t$S\texpress.Response\t{slow}"])
        big = rule("pattern-either:\n" + "".join(f"  - pattern: express.json($X{i})\n" for i in range(4_000)))
        with tempfile.TemporaryDirectory() as d:
            repo = Rules(d)
            r = run(repo.path, repo.commit({"javascript/express/big.yaml": big}))
        self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr)
        self.assertIn("javascript/express/big.yaml: rule r: pattern text over the 65536-byte cap", r.stderr)

    def test_EX_E47_rules_that_read_no_express_name_are_a_refusal(self):
        # a zero from no work is no measurement: named files holding only
        # python rules (and no other file) give no JavaScript or TypeScript
        # rule; JavaScript rules naming no Express root give no Express name.
        # Each exits 1 with nothing on stdout
        py = rule("pattern: express.csrf()\n", langs="[python]")
        # (eval and path.join are literal roots, $V is vm's: each outside; an
        # unbound $V would be an Express-rooted receiver, read as $ANY.<m>)
        none = rule("pattern-either:\n  - pattern: eval($X)\n  - pattern: path.join($A)\n"
                    "  - pattern: |\n      $V = require('vm')\n      ...\n      $V.runInContext($C)\n")
        got = {}
        for what, named in (("python", py), ("no express", none)):
            with tempfile.TemporaryDirectory() as d:
                repo = Rules(d)
                got[what] = run(repo.path, repo.commit({CSRF: named, SEQ: named}))
        for what, r in got.items():
            self.assertEqual((r.returncode, r.stdout), (1, ""), f"{what}: {r.stderr}")
        self.assertIn("no JavaScript or TypeScript rule in the fixed list", got["python"].stderr)
        self.assertIn("2 rules, but no Express name read", got["no express"].stderr)

    def test_EX_E47_unbound_receivers_are_ambiguous_or_unread_and_unknown_members_absent(self):
        # a parameter list ending in an ellipsis has no arity, so $IN stays
        # unbound: $IN.cookies is read
        # against every Express id ending in `cookies`, ambiguous even with one
        # candidate. $APP.$METHOD takes its regex values get and use; $R.redirect
        # has one excluded candidate; no Express id ends in `evaluate`: unread.
        # $Q is req (2 parameters) and Request has no `files`: absent. $X.$Y is
        # an open member of an unbound receiver (dropped); $V is vm's (outside).
        # $LIB takes its regex values: express is the module (express.static),
        # koa is another module (koa.static, outside)
        u = "javascript/express/u.yaml"
        r = self.check({u: rule(
            "pattern-either:\n"
            "  - patterns:\n"
            "    - pattern-inside: function ... ($IN, ...) { ... }\n"
            "    - pattern: $IN.cookies\n"
            "  - patterns:\n"
            "    - pattern: $APP.$METHOD(...)\n"
            "    - metavariable-regex: {metavariable: $METHOD, regex: ^(get|use)$}\n"
            "  - pattern: $R.redirect($U)\n"
            "  - pattern: $PAGE.evaluate($X)\n"
            "  - pattern: function ($Q, $S) { $Q.files.$F.data }\n"
            "  - pattern: $X.$Y\n"
            "  - pattern: |\n"
            "      $V = require('vm')\n"
            "      ...\n"
            "      $V.runInContext($C)\n"
            "  - patterns:\n"
            "    - pattern: $LIB.static($P)\n"
            "    - metavariable-regex: {metavariable: $LIB, regex: ^(express|koa)$}\n")})
        self.assertEqual(names(r), [
            f"bound\texpress.csrf\t{CSRF}\texcluded",
            f"bound\texpress.static\t{u}\tunreviewed",
            f"bound\texpress.urlencoded\t{SEQ}\tunreviewed",
            f"absent\texpress.Request.files\t{u}\tsurface type express.Request",
            f"ambiguous\t$ANY.cookies\t{u}\texpress.Request.cookies=unreviewed",
            f"ambiguous\t$ANY.get\t{u}\texpress.Application.get=unreviewed,express.IRoute.get=unreviewed,"
            "express.IRouter.get=unreviewed,express.Request.get=unreviewed,express.Response.get=unreviewed",
            f"ambiguous\t$ANY.redirect\t{u}\texpress.Response.redirect=excluded",
            f"ambiguous\t$ANY.use\t{u}\texpress.Application.use=unreviewed,express.IRouter.use=unreviewed",
            f"unread\t$ANY.evaluate\t{u}\tno Express id ends in it",
        ])
        out = r.stdout.splitlines()
        self.assertIn("outside: names on another module, a literal, a global or an err parameter\t2", out)
        self.assertIn("dropped: open members of an unbound receiver\t1", out)
        self.assertIn("dropped: members after a call result\t0", out)
        self.assertEqual(out[-2:], [
            "counts bound 3 unread 1 ambiguous 4 absent 1",
            "in-scope names the map cannot classify: 5",
        ])


if __name__ == "__main__":
    unittest.main()
