"""
tools/corpus.py (T19, T20, the corpus cases of T21).

Every test builds its own corpus.yaml and git repositories under a temporary
directory and passes them through --config and --corpus-dir: no network, and
git runs with GIT_CONFIG_GLOBAL=/dev/null so the user's config cannot leak in.
"""
import os, pathlib, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
try:
    import yaml  # noqa: F401
    HAVE_YAML = True
except ImportError:
    HAVE_YAML = False
# These tests import build/ or tools/ code that needs PyYAML; .venv-oracle (make oracle-test)
# has none and must not get it (C41). make unit runs them with the repo's .venv (release C74).
needs_yaml = unittest.skipUnless(HAVE_YAML, "needs PyYAML: runs under make unit (.venv)")
CORPUS = ROOT / "tools/corpus.py"
# corpus.py always runs with the repo's .venv (it needs PyYAML), even when the
# suite runs under .venv-oracle (make oracle-test).
PY = str(ROOT / ".venv/bin/python") if (ROOT / ".venv/bin/python").exists() else sys.executable
SHA = "0123456789abcdef0123456789abcdef01234567"

ENV = dict(os.environ, GIT_CONFIG_GLOBAL="/dev/null", GIT_CONFIG_NOSYSTEM="1",
           GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.invalid",
           GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.invalid")


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], env=ENV, check=True,
                          capture_output=True, text=True).stdout.strip()


class Tmp(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.tmp = pathlib.Path(self._td.name).resolve()
        self.cdir = self.tmp / "corpus"
        self.cdir.mkdir()
        self.config = self.tmp / "corpus.yaml"

    def tearDown(self):
        self._td.cleanup()

    def write_config(self, entries):
        lines = ["corpora:"]
        for e in entries:
            first = True
            for k, v in e.items():
                val = "[" + ", ".join(f'"{x}"' for x in v) + "]" if isinstance(v, list) else f'"{v}"'
                lines.append(f"  {'- ' if first else '  '}{k}: {val}")
                first = False
        self.config.write_text("\n".join(lines) + "\n")

    def corpus(self, *args):
        return subprocess.run([PY, str(CORPUS), "--config", str(self.config),
                               "--corpus-dir", str(self.cdir), *args],
                              env=ENV, capture_output=True)

    def repo(self, name, files):
        """a committed git repo at corpus/<name>; files: {relpath: text}"""
        r = self.cdir / name
        r.mkdir()
        git(r, "init", "--quiet")
        for rel, text in files.items():
            p = r / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)
        git(r, "add", "-A")
        git(r, "commit", "--quiet", "-m", "pin")
        return r, git(r, "rev-parse", "HEAD")


class Validation(Tmp):
    """T19: corpus.yaml fields are checked before anything touches git"""

    GOOD = {"name": "demo", "repo": "https://example.invalid/demo", "commit": SHA, "langs": ["python"]}

    def test_invalid_fields_exit_2_naming_the_field(self):
        cases = [("commit", dict(self.GOOD, commit="c18099a0")),
                 ("repo", dict(self.GOOD, repo="http://example.invalid/demo")),
                 ("name", dict(self.GOOD, name="../x"))]
        for field, entry in cases:
            with self.subTest(field=field):
                self.write_config([entry])
                r = self.corpus("verify", entry["name"])
                err = r.stderr.decode()
                self.assertEqual(r.returncode, 2, err)
                self.assertIn(f"field {field}", err)
                self.assertIn("corpus", err)


class Verify(Tmp):
    """T20: verify refuses wrong or dirty trees; ignored files never enter scope (C40)"""

    def pinned(self, files=None):
        r, head = self.repo("demo", files or {"src/m.py": "x = 1\n"})
        self.write_config([{"name": "demo", "repo": "https://example.invalid/demo", "commit": head,
                            "langs": ["python"], "paths": ["src/"]}])
        return r, head

    def test_clean_tree_at_the_pin_passes(self):
        self.pinned()
        r = self.corpus("verify", "demo")
        self.assertEqual(r.returncode, 0, r.stderr.decode())

    def test_pin_mismatch_exits_1(self):
        r, head = self.pinned()
        (r / "src/m.py").write_text("x = 2\n")
        git(r, "commit", "--quiet", "-am", "moved")
        res = self.corpus("verify", "demo")
        self.assertEqual(res.returncode, 1)
        self.assertIn(f"corpus demo: HEAD {git(r, 'rev-parse', 'HEAD')} != pin {head}", res.stderr.decode())

    def test_modified_file_exits_1(self):
        r, _ = self.pinned()
        (r / "src/m.py").write_text("x = 2\n")
        res = self.corpus("verify", "demo")
        self.assertEqual(res.returncode, 1)
        self.assertIn("corpus demo: has local changes", res.stderr.decode())

    def test_untracked_file_exits_1(self):
        r, _ = self.pinned()
        (r / "src/deep").mkdir()
        (r / "src/deep/new.py").write_text("")
        res = self.corpus("verify", "demo")
        self.assertEqual(res.returncode, 1)
        self.assertIn("corpus demo: has local changes", res.stderr.decode())

    def hidden_change(self, flag):
        r, _ = self.pinned()
        git(r, "update-index", flag, "--", "src/m.py")
        (r / "src/m.py").write_text("x = 2\n")
        res = self.corpus("verify", "demo")
        self.assertEqual(res.returncode, 1, flag)
        self.assertIn("corpus demo: has local changes", res.stderr.decode())

    def test_change_hidden_by_skip_worktree_exits_1(self):
        self.hidden_change("--skip-worktree")

    def test_change_hidden_by_assume_unchanged_exits_1(self):
        self.hidden_change("--assume-unchanged")

    def test_edit_laundered_by_a_clean_filter_is_refused(self):
        r, _ = self.pinned({"src/m.py": "x=1\n", "src/ok.py": ""})
        (r / ".git/info").mkdir(exist_ok=True)
        (r / ".git/info/attributes").write_text("src/m.py filter=launder\n")
        git(r, "config", "filter.launder.clean", "sed s/y=/x=/")
        (r / "src/m.py").write_text("y=1\n")
        refused = self.tmp / "refused.tsv"
        res = self.corpus("files", "demo", "--refused", str(refused))
        self.assertEqual(res.stdout.decode().splitlines(), ["src/ok.py"])
        self.assertEqual(refused.read_text(), "#count\trefused-path\t-\t1\n")
        self.assertNotIn("m.py", res.stderr.decode())

    def test_quoted_names_are_hashed_literally(self):
        r, head = self.repo("demo", {'"b.py"z.py': "x=1\n", "b.py": "x=1\n", '"unbalanced.py': ""})
        self.write_config([{"name": "demo", "repo": "https://example.invalid/demo", "commit": head,
                            "langs": ["python"]}])
        refused = self.tmp / "refused.tsv"
        res = self.corpus("files", "demo", "--refused", str(refused))
        self.assertEqual(res.returncode, 0, res.stderr.decode())
        self.assertEqual(res.stdout.decode().splitlines(), ['"b.py"z.py', '"unbalanced.py', "b.py"])
        (r / ".git/info").mkdir(exist_ok=True)
        (r / ".git/info/attributes").write_text('"\\"b.py\\"z.py" filter=launder\n')
        git(r, "config", "filter.launder.clean", "sed s/y=/x=/")
        (r / '"b.py"z.py').write_text("y=1\n")
        res = self.corpus("files", "demo", "--refused", str(refused))
        self.assertEqual(res.stdout.decode().splitlines(), ['"unbalanced.py', "b.py"])
        self.assertEqual(refused.read_text(), "#count\trefused-path\t-\t1\n")

    def test_index_entry_that_is_not_a_regular_file_is_refused(self):
        r = self.cdir / "demo"
        r.mkdir()
        (r / "ok.py").write_text("")
        (r / "link2.py").symlink_to("ok.py")
        git(r, "init", "--quiet")
        git(r, "add", "-A")
        git(r, "commit", "--quiet", "-m", "pin")
        self.write_config([{"name": "demo", "repo": "https://example.invalid/demo",
                            "commit": git(r, "rev-parse", "HEAD"), "langs": ["python"]}])
        git(r, "config", "core.symlinks", "false")
        (r / "link2.py").unlink()
        git(r, "checkout", "--", "link2.py")
        self.assertFalse((r / "link2.py").is_symlink())
        refused = self.tmp / "refused.tsv"
        res = self.corpus("files", "demo", "--refused", str(refused))
        self.assertEqual(res.returncode, 0, res.stderr.decode())
        self.assertEqual(res.stdout.decode().splitlines(), ["ok.py"])
        self.assertEqual(refused.read_text(), "#count\trefused-path\t-\t1\n")

    def test_repo_local_fsmonitor_never_runs(self):
        r, _ = self.pinned()
        marker = self.tmp / "fsmonitor.marker"
        hook = self.tmp / "fsmonitor.sh"
        hook.write_text(f"#!/bin/sh\ntouch '{marker}'\nexit 1\n")
        hook.chmod(0o755)
        git(r, "config", "core.fsmonitor", str(hook))
        self.corpus("verify", "demo")
        self.corpus("files", "demo", "--refused", str(self.tmp / "refused.tsv"))
        self.assertFalse(marker.exists(), "verify ran the repo's core.fsmonitor command")

    def test_inherited_git_dir_is_ignored(self):
        self.pinned()
        other = self.tmp / "other"
        other.mkdir()
        git(other, "init", "--quiet")
        (other / "o.py").write_text("")
        git(other, "add", "-A")
        git(other, "commit", "--quiet", "-m", "other")
        res = subprocess.run([PY, str(CORPUS), "--config", str(self.config),
                              "--corpus-dir", str(self.cdir), "verify", "demo"],
                             env=dict(ENV, GIT_DIR=str(other / ".git"), GIT_WORK_TREE=str(other)),
                             capture_output=True)
        self.assertEqual(res.returncode, 0, res.stderr.decode())

    def test_symlinked_corpus_dir_is_refused(self):
        real = self.tmp / "elsewhere"
        real.mkdir()
        r, head = self.pinned()
        r.rename(real / "demo")
        r.symlink_to(real / "demo")
        for cmd in ("verify", "fetch"):
            with self.subTest(cmd=cmd):
                res = self.corpus(cmd, "demo")
                self.assertEqual(res.returncode, 1)
                self.assertIn("corpus demo: is a symlink", res.stderr.decode())

    def test_ignored_in_scope_file_never_listed(self):
        r, _ = self.pinned({"src/m.py": "", ".gitignore": "x.py\n"})
        (r / "src/x.py").write_text("import os\n")
        self.assertEqual(self.corpus("verify", "demo").returncode, 0)
        res = self.corpus("files", "demo", "--refused", str(self.tmp / "refused.tsv"))
        self.assertEqual(res.returncode, 0, res.stderr.decode())
        self.assertEqual(res.stdout.decode().splitlines(), ["src/m.py"])

    def test_zero_in_scope_files_is_an_error(self):
        self.pinned({"docs/m.py": "", "src/m.c": ""})
        res = self.corpus("files", "demo", "--refused", str(self.tmp / "refused.tsv"))
        self.assertEqual(res.returncode, 1)
        self.assertIn("no in-scope .py files", res.stderr.decode())


class JavaCorpus(Tmp):
    """java-map T32 (C52): `langs` from go/python/java; `files` takes its extension from it"""

    @needs_yaml
    def test_T32_java_corpus_files_and_langs(self):
        r, head = self.repo("demo", {"src/A.java": "class A {}\n", "src/b/B.java": "class B {}\n",
                                     "src/m.py": "x = 1\n", "src/C.class": "", "src/D.jav": ""})
        entry = {"name": "demo", "repo": "https://example.invalid/demo", "commit": head, "langs": ["java"]}
        self.write_config([entry])
        refused = self.tmp / "refused.tsv"
        res = self.corpus("files", "demo", "--refused", str(refused))
        self.assertEqual(res.returncode, 0, res.stderr.decode())
        self.assertEqual(res.stdout.decode().splitlines(), ["src/A.java", "src/b/B.java"])
        # zero in-scope files names the extension
        self.write_config([dict(entry, paths=["docs/"])])
        res = self.corpus("files", "demo", "--refused", str(refused))
        self.assertEqual(res.returncode, 1)
        self.assertIn("error: corpus demo: no in-scope .java files", res.stderr.decode())
        # files needs exactly one of python or java; a Go corpus has neither
        for langs in (["go"], ["python", "java"]):
            with self.subTest(langs=langs):
                self.write_config([dict(entry, langs=langs)])
                res = self.corpus("files", "demo", "--refused", str(refused))
                self.assertEqual((res.returncode, res.stdout), (2, b""))
                self.assertIn("corpus demo", res.stderr.decode())
                self.assertEqual(self.corpus("verify", "demo").returncode, 0)
        # an unknown or empty langs is refused by load, naming the field
        for langs in (["rust"], [], "java"):
            with self.subTest(langs=langs):
                self.write_config([dict(entry, langs=langs)])
                res = self.corpus("verify", "demo")
                self.assertEqual(res.returncode, 2, res.stderr.decode())
                self.assertIn("field langs", res.stderr.decode())
        # every entry of the real corpus.yaml loads, Go corpora included
        sys.path.insert(0, str(ROOT / "tools"))
        import corpus
        by_name = {c.name: c for c in corpus.load(ROOT / "corpus.yaml")}
        self.assertEqual(by_name["caddy"].langs, ["go"])
        self.assertEqual(by_name["pip"].langs, ["python"])
        self.assertEqual(by_name["remoting"][1:], (
            "https://github.com/jenkinsci/remoting", "a37faa305d6de11901911082432e6d72746eae20",
            ["java"], ["src/main/java/"], []))
        self.assertEqual(by_name["stapler"].paths, ["core/src/main/java/", "jelly/src/main/java/",
                                                    "groovy/src/main/java/", "jsp/src/main/java/"])


class JavaScriptCorpus(Tmp):
    """js-map T45 (C45): a `javascript` corpus lists its eight source extensions,
    never a declaration file; T49 (C7): the pm2 and verdaccio pins"""

    def test_JS_T45_javascript_corpus_lists_sources_never_declaration_files(self):
        r, head = self.repo("demo", {"a.js": "", "b.d.ts": "", "c.tsx": "", "d.mjs": "",
                                     "e.cjs": "", "f.jsx": "", "g.ts": "", "h.mts": "", "i.cts": "",
                                     "j.d.mts": "", "k.d.cts": "", "l.json": "", "m.py": ""})
        entry = {"name": "demo", "repo": "https://example.invalid/demo", "commit": head, "langs": ["javascript"]}
        self.write_config([entry])
        refused = self.tmp / "refused.tsv"
        res = self.corpus("files", "demo", "--refused", str(refused))
        self.assertEqual(res.returncode, 0, res.stderr.decode())
        self.assertEqual(res.stdout.decode().splitlines(),
                         ["a.js", "c.tsx", "d.mjs", "e.cjs", "f.jsx", "g.ts", "h.mts", "i.cts"])
        self.assertEqual(refused.read_text(), "")
        # zero in-scope files names every extension, formatted from the tuple
        self.write_config([dict(entry, paths=["docs/"])])
        res = self.corpus("files", "demo", "--refused", str(refused))
        self.assertEqual(res.returncode, 1)
        self.assertIn("error: corpus demo: no in-scope .js/.mjs/.cjs/.jsx/.ts/.mts/.cts/.tsx files",
                      res.stderr.decode())
        # still one lang per `files` run
        self.write_config([dict(entry, langs=["python", "javascript"])])
        res = self.corpus("files", "demo", "--refused", str(refused))
        self.assertEqual((res.returncode, res.stdout), (2, b""))

    @needs_yaml
    def test_JS_T49_pm2_and_verdaccio_pinned_and_verified(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import corpus
        by_name = {c.name: c for c in corpus.load(ROOT / "corpus.yaml")}
        # C7's pins, copied from 02-architecture.md
        self.assertEqual(by_name["pm2"][1:4], ("https://github.com/Unitech/pm2",
                                                "cd6b1b4c592117212d7349d6932288613f336c15", ["javascript"]))
        self.assertEqual(by_name["verdaccio"][1:4], ("https://github.com/verdaccio/verdaccio",
                                                      "8e9efd1a907706d6e67416f102cd33f54b6d6fb0", ["javascript"]))
        self.assertEqual(by_name["pm2"].paths, ["lib/", "bin/", "index.js"])
        self.assertEqual(by_name["verdaccio"].paths, ["packages/"])
        self.assertEqual(by_name["verdaccio"].exclude, ["*/test/*", "*/tests/*", "*/e2e/*", "*-test*/*",
                          "packages/ui-components/", "packages/plugins/ui-theme/"])
        for name in ("pm2", "verdaccio"):
            with self.subTest(name):
                if not (ROOT / "corpus" / name).is_dir():
                    if os.environ.get("JS_REQUIRED"):
                        self.fail(f"corpus/{name} missing (tools/fetch-corpus.sh {name})")
                    self.skipTest(f"corpus/{name} not fetched")
                r = subprocess.run([PY, str(CORPUS), "verify", name], capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr)


class PhpCorpus(Tmp):
    """php-map P67 (C28): a `php` corpus lists `.php` and `.phtml` only; P68 (C57): names the
    oracle's NEON emitter refuses are refused, counted and never named, for php only"""

    def test_PHP_P67_php_corpus_lists_php_and_phtml_only(self):
        r, head = self.repo("demo", {"a.php": "", "b.phtml": "", "c.inc": "", "d.tpl": "", "e.PHP": "",
                                     "f.php5": "", "g.py": "", "sub/h.php": ""})
        entry = {"name": "demo", "repo": "https://example.invalid/demo", "commit": head, "langs": ["php"]}
        self.write_config([entry])
        refused = self.tmp / "refused.tsv"
        res = self.corpus("files", "demo", "--refused", str(refused))
        self.assertEqual(res.returncode, 0, res.stderr.decode())
        self.assertEqual(res.stdout.decode().splitlines(), ["a.php", "b.phtml", "sub/h.php"])
        self.assertEqual(refused.read_text(), "")
        self.write_config([dict(entry, paths=["docs/"])])
        res = self.corpus("files", "demo", "--refused", str(refused))
        self.assertEqual(res.returncode, 1)
        self.assertIn("error: corpus demo: no in-scope .php/.phtml files", res.stderr.decode())
        self.write_config([dict(entry, langs=["php", "python"])])
        res = self.corpus("files", "demo", "--refused", str(refused))
        self.assertEqual((res.returncode, res.stdout), (2, b""))

    def test_PHP_P68_names_the_neon_emitter_refuses_are_counted_for_php_only(self):
        hostile = {"a%b.php": "", "a@b.php": "", "a'b.php": "", "-x/y.php": "", 'q"r.php': "", "d/-e.php": "",
                   "a\\b.php": ""}
        for lang, ext in (("php", ".php"), ("python", ".py")):
            with self.subTest(lang=lang):
                self.cdir = self.tmp / f"corpus-{lang}"
                self.cdir.mkdir()
                files = {k.replace(".php", ext): v for k, v in {**hostile, "ok.php": "", "ok-dash.php": ""}.items()}
                r, head = self.repo("demo", files)
                self.write_config([{"name": "demo", "repo": "https://example.invalid/demo", "commit": head,
                                    "langs": [lang]}])
                refused = self.tmp / f"refused-{lang}.tsv"
                res = self.corpus("files", "demo", "--refused", str(refused))
                self.assertEqual(res.returncode, 0, res.stderr.decode())
                listed = res.stdout.decode().splitlines()
                if lang == "php":
                    self.assertEqual(listed, ["ok-dash.php", "ok.php"])
                    self.assertEqual(refused.read_text().splitlines(),
                                     [f"#count\trefused-path\t-\t{n}" for n in range(1, 8)])
                    for name in hostile:
                        self.assertNotIn(name.encode(), res.stderr + res.stdout)
                else:
                    self.assertEqual(sorted(listed), sorted(files))
                    self.assertEqual(refused.read_text(), "")


class PhpCorpusPins(unittest.TestCase):
    """php-map P69 (C19, C113): a measured row; it reads the fetched corpora"""

    @unittest.skipUnless(os.environ.get("PHP_MEASURE") == "1", "PHP_MEASURE unset")
    def test_PHP_P69_freshrss_and_cacti_pinned_verified_and_their_file_counts_measured(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import corpus
        by_name = {c.name: c for c in corpus.load(ROOT / "corpus.yaml")}
        # C19's pins and probe-3's scope (03 corpus section)
        self.assertEqual(by_name["freshrss"][1:4], ("https://github.com/FreshRSS/FreshRSS",
                                                     "6af8ebcbff9f10ec8fc7573879aa6151bc68ac56", ["php"]))
        self.assertEqual(by_name["cacti"][1:4], ("https://github.com/Cacti/cacti",
                                                  "42a8591b78c588f9060c7f6a36e1101341665d65", ["php"]))
        self.assertEqual(by_name["freshrss"].exclude, [
            "lib/marienfressinaud/", "lib/phpgt/", "lib/phpmailer/", "lib/simplepie/", "extensions/node_modules/",
            "extensions/symbolic/", "extensions/vendor/", "node_modules/", "vendor/"])
        self.assertEqual(by_name["cacti"].exclude, ["include/vendor/", "plugins/", "rector.php", "tests/"])
        for name, count in (("freshrss", 641), ("cacti", 459)):
            with self.subTest(name):
                if not (ROOT / "corpus" / name).is_dir():
                    self.fail(f"corpus/{name} missing (tools/fetch-corpus.sh {name})")
                r = subprocess.run([PY, str(CORPUS), "verify", name], capture_output=True, text=True)
                self.assertEqual(r.returncode, 0, r.stderr)
                with tempfile.TemporaryDirectory() as d:
                    refused = pathlib.Path(d) / "refused.tsv"
                    r = subprocess.run([PY, str(CORPUS), "files", name, "--refused", str(refused)],
                                       capture_output=True, text=True)
                    self.assertEqual(r.returncode, 0, r.stderr)
                    self.assertEqual(len(r.stdout.splitlines()), count)
                    self.assertEqual(refused.read_text(), "")


class CsharpCorpus(Tmp):
    """csharp-map S64 (C33): a `csharp` corpus lists `.cs`, `.cshtml` and `.razor`, matched case-sensitively;
    S65 (C22, C74): the BTCPay and Jackett pins"""

    def test_CS_S64_csharp_corpus_lists_cs_cshtml_and_razor_only(self):
        r, head = self.repo("demo", {"a.cs": "", "b.cshtml": "", "c.razor": "", "d.CS": "", "e.vb": "",
                                     "f.csproj": "", "g.py": "", "sub/h.cs": ""})
        entry = {"name": "demo", "repo": "https://example.invalid/demo", "commit": head, "langs": ["csharp"]}
        self.write_config([entry])
        refused = self.tmp / "refused.tsv"
        res = self.corpus("files", "demo", "--refused", str(refused))
        self.assertEqual(res.returncode, 0, res.stderr.decode())
        self.assertEqual(res.stdout.decode().splitlines(), ["a.cs", "b.cshtml", "c.razor", "sub/h.cs"])
        self.assertEqual(refused.read_text(), "")
        self.write_config([dict(entry, paths=["docs/"])])
        res = self.corpus("files", "demo", "--refused", str(refused))
        self.assertEqual(res.returncode, 1)
        self.assertIn("error: corpus demo: no in-scope .cs/.cshtml/.razor files", res.stderr.decode())
        self.write_config([dict(entry, langs=["csharp", "python"])])
        res = self.corpus("files", "demo", "--refused", str(refused))
        self.assertEqual((res.returncode, res.stdout), (2, b""))
        self.assertIn("error: corpus demo: files needs exactly one of python, java, javascript, php or csharp in langs",
                      res.stderr.decode())

    def test_CS_S65_btcpay_and_jackett_pinned_and_every_other_entry_unchanged(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import corpus
        by_name = {c.name: c for c in corpus.load(ROOT / "corpus.yaml")}
        # C22's pins and C33's scopes, copied from 02-architecture.md
        self.assertEqual(by_name["btcpay"], corpus.Corpus(
            "btcpay", "https://github.com/btcpayserver/btcpayserver", "2868deedd9d911b715fec7306ea9cada36d86bff",
            ["csharp"], [], ["BTCPayServer.Tests/"]))
        self.assertEqual(by_name["jackett"], corpus.Corpus(
            "jackett", "https://github.com/Jackett/Jackett", "a575eecbf0fced7360dd113f28336342f3ab759e",
            ["csharp"], ["src/"], ["src/Jackett.Test/", "src/Jackett.IntegrationTests/", "src/Jackett.Tray/",
                                   "src/Jackett.Service/"]))
        # every other entry is main's (8e7c833), field by field
        main = subprocess.run(["git", "-C", str(ROOT), "show", "8e7c833:corpus.yaml"], env=ENV, check=True,
                              capture_output=True).stdout
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "corpus.yaml"
            p.write_bytes(main)
            before = corpus.load(p)
        self.assertEqual([c for c in by_name.values() if c.name not in ("btcpay", "jackett")], before)


EXPRESS_INTEGRITY = "sha512-" + "A" * 86 + "=="


class ExpressMajor(Tmp):
    """express-map slice 1: the committed Express major of a corpus, checked against the
    `express` line of its reviewed lock (C15, C54, C67, C68). growthbook is not pinned until
    slice 5: these are fixture corpora and locks"""

    def setUp(self):
        super().setUp()
        self.locks = self.tmp / "locks"
        self.locks.mkdir()

    def config_text(self, *entries):
        """corpus.yaml text; each entry (name, express value as YAML text or None)"""
        out = "corpora:\n"
        for name, express in entries:
            out += (f'  - name: "{name}"\n    repo: "https://example.invalid/{name}"\n'
                    f'    commit: "{SHA}"\n    langs: ["javascript"]\n')
            if express is not None:
                out += f"    express: {express}\n"
        self.config.write_text(out)

    def lock(self, name, version):
        link = f"https://registry.npmjs.org/express/-/express-{version}.tgz"
        (self.locks / f"{name}.lock").write_text(f"express\t{version}\t{link}\t{EXPRESS_INTEGRITY}\n")

    def express(self, name):
        return subprocess.run([PY, str(CORPUS), "--config", str(self.config), "--corpus-dir", str(self.cdir),
                               "--locks", str(self.locks), "express", name], env=ENV, capture_output=True, text=True)

    @needs_yaml
    def test_EX_E42b_a_major_the_lock_contradicts_or_a_malformed_one_is_refused(self):
        # growthbook's lock resolves express 4.21.2 (C44); a committed 5 contradicts it
        self.lock("growthbook", "4.21.2")
        self.config_text(("growthbook", "5"))
        r = self.express("growthbook")
        self.assertNotEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "")
        self.assertIn("growthbook", r.stderr)
        # the lock's major agrees: the major is printed
        self.config_text(("growthbook", "4"))
        r = self.express("growthbook")
        self.assertEqual((r.returncode, r.stdout), (0, "4\n"), r.stderr)
        # a value other than 4 or 5 is refused at load, for every command, naming the field
        sys.path.insert(0, str(ROOT / "tools"))
        import corpus
        for bad in ('"5;x"', '"5"', "6", "[5]", "true"):
            with self.subTest(bad):
                self.config_text(("growthbook", bad))
                with self.assertRaises(corpus.ConfigError) as e:
                    corpus.load(self.config)
                self.assertIn("field express", str(e.exception))
                for argv in (["express", "growthbook"], ["verify", "growthbook"]):
                    r = subprocess.run([PY, str(CORPUS), "--config", str(self.config), "--corpus-dir", str(self.cdir),
                                        "--locks", str(self.locks), *argv], env=ENV, capture_output=True, text=True)
                    self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr)
                    self.assertIn("field express", r.stderr)

    @needs_yaml
    def test_EX_E42c_no_field_exits_1_and_a_mismatch_exits_3_and_stops_the_regress(self):
        self.lock("growthbook", "4.21.2")
        self.config_text(("pm2", None), ("growthbook", "5"))
        sys.path.insert(0, str(ROOT / "tools"))
        import corpus
        self.assertIsNone(corpus.express_major("pm2", self.config))
        self.assertEqual(corpus.express_major("growthbook", self.config), 5)
        r = self.express("pm2")
        self.assertEqual((r.returncode, r.stdout), (1, ""), r.stderr)
        r = self.express("growthbook")
        self.assertEqual((r.returncode, r.stdout), (3, ""), r.stderr)
        # the regress stops at that corpus: no oracle, no TOTAL, a non-zero exit
        (self.cdir / "growthbook").mkdir()
        deps, scratch = self.tmp / "deps", self.tmp / "scratch"
        deps.mkdir()
        env = {k: v for k, v in ENV.items() if k not in ("NODE_OPTIONS", "MAKEFLAGS", "MFLAGS", "MAKELEVEL")}
        m = subprocess.run(["make", "-C", str(ROOT), "regress-javascript", f"CORPUS_YAML={self.config}",
                            f"CORPUS_DIR={self.cdir}", "JS_CORPORA=growthbook", f"JS_DEPS={deps}",
                            f"JS_LOCKS={self.locks}", f"JS_SCRATCH={scratch}"],
                           env=env, capture_output=True, text=True, timeout=300)
        self.assertNotEqual(m.returncode, 0, m.stdout + m.stderr)
        self.assertIn("error: growthbook: express major failed", m.stderr)
        self.assertNotIn("TOTAL", m.stdout)
        self.assertFalse((scratch / "growthbook/oracle.tsv").exists())
        self.assertFalse((scratch / "growthbook/files").exists())


class Growthbook(unittest.TestCase):
    """express-map slice 5: growthbook pinned and scoped (C44), its committed major read from
    the real corpus.yaml and checked against its reviewed lock (C15, C54, C68)"""

    @needs_yaml
    def test_EX_E42_growthbook_prints_4_and_a_corpus_without_express_exits_1(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import corpus
        by_name = {c.name: c for c in corpus.load(ROOT / "corpus.yaml")}
        # C44's pin and scope, copied from 03-program-design.md
        self.assertIn("growthbook", by_name)
        self.assertEqual(by_name["growthbook"][1:], (
            "https://github.com/growthbook/growthbook", "ddd1141a419f56441ea754c5aa42795e81080291",
            ["javascript"], ["packages/back-end/src/"], ["packages/back-end/src/enterprise/"]))
        self.assertEqual(corpus.lock_major("growthbook"), 4)
        r = subprocess.run([PY, str(CORPUS), "express", "growthbook"], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout), (0, "4\n"), r.stderr)
        # a corpus without `express` (the Node-only path) prints nothing and exits 1
        r = subprocess.run([PY, str(CORPUS), "express", "pm2"], capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout), (1, ""), r.stderr)


class HostilePaths(Tmp):
    """T21 (corpus cases): names and links that must never reach the oracle or the scan"""

    def test_only_regular_py_files_are_listed_and_refusals_are_counted_not_named(self):
        r = self.cdir / "demo"
        (r / "pkg/real").mkdir(parents=True)
        (r / "pkg/real/inner.py").write_text("")
        (r / "pkg/ok.py").write_text("import os\n")
        (r / "pkg/a\tb.py").write_text("")
        (r / "pkg/c\nd.py").write_text("")
        (r / "#evil.py").write_text("")
        (r / "pkg/esc\x1b[31mred.py").write_text("")
        (r / "pkg/line\u2028sep.py").write_text("")
        (r / "pkg/etc.py").symlink_to("/etc")
        (r / "pkg/linkdir.py").symlink_to("real")
        (r / "pkg/fast.pyx").write_text("")
        (r / "pkg/ext.c").write_text("")
        git(r, "init", "--quiet")
        git(r, "add", "-A")
        git(r, "commit", "--quiet", "-m", "pin")
        self.write_config([{"name": "demo", "repo": "https://example.invalid/demo",
                            "commit": git(r, "rev-parse", "HEAD"), "langs": ["python"]}])
        refused = self.tmp / "refused.tsv"
        res = self.corpus("files", "demo", "--refused", str(refused))
        self.assertEqual(res.returncode, 0, res.stderr.decode())
        out = res.stdout.decode()
        self.assertEqual(out.splitlines(), ["pkg/ok.py", "pkg/real/inner.py"])
        self.assertFalse([l for l in out.splitlines() if l.startswith("#")])
        lines = refused.read_text().splitlines()
        self.assertEqual(len(lines), 7)
        self.assertEqual(len(set(lines)), 7)
        for l in lines:
            self.assertRegex(l, r"^#count\trefused-path\t-\t[0-9]+$")
        for leaked in ("a\tb", "c\nd", "etc", "linkdir", "evil", "\x1b", "\u2028"):
            self.assertNotIn(leaked, refused.read_text())
            self.assertNotIn(leaked, out + res.stderr.decode())

    @unittest.skipIf(sys.platform == "darwin", "APFS refuses file names that are not valid UTF-8")
    def test_name_that_is_not_utf8_is_refused(self):
        r = self.cdir / "demo"
        r.mkdir()
        (r / "ok.py").write_text("")
        with open(os.fsencode(r) + b"/bad\xff.py", "w"):
            pass
        git(r, "init", "--quiet")
        git(r, "add", "-A")
        git(r, "commit", "--quiet", "-m", "pin")
        self.write_config([{"name": "demo", "repo": "https://example.invalid/demo",
                            "commit": git(r, "rev-parse", "HEAD"), "langs": ["python"]}])
        refused = self.tmp / "refused.tsv"
        res = self.corpus("files", "demo", "--refused", str(refused))
        self.assertEqual(res.returncode, 0, res.stderr.decode())
        self.assertEqual(res.stdout, b"ok.py\n")
        self.assertEqual(refused.read_text(), "#count\trefused-path\t-\t1\n")


if __name__ == "__main__":
    unittest.main()
