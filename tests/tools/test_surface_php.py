"""
The PHP surface and its tool pins (php-map 03 Test plan P10-P20, P73, P81):
`make php-tool`, `tools/oracle/php/launch.py` (`check`, `stubs`), the stub reader
`stubs.php` and `build/surface_php.py`.

The tests need the pinned php and the phar `make php-tool` fetched; PHP_REQUIRED=1
(make php-test) makes their absence an error instead of a skip. Every scratch file is
under scan-results/php-map/.
"""
import hashlib, os, pathlib, re, shutil, stat, subprocess, sys, tempfile, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
try:
    import yaml  # noqa: F401
    HAVE_YAML = True
except ImportError:
    HAVE_YAML = False
# These tests import build/ or tools/ code that needs PyYAML; .venv-oracle (make oracle-test)
# has none and must not get it (C41). make unit runs them with the repo's .venv (release C74).
needs_yaml = unittest.skipUnless(HAVE_YAML, "needs PyYAML: runs under make unit (.venv)")
ORACLE = ROOT / "tools" / "oracle" / "php"
LOCK = ORACLE / "phar.lock"
TOOL = ROOT / ".php-tool"
PHAR = TOOL / "phpstan.phar"
SCRATCH = ROOT / "scan-results" / "php-map" / "test-surface-php"
# the nested make must not join an outer make's jobserver or inherit its flags
MAKE_ENV = {k: v for k, v in os.environ.items() if k not in ("MAKEFLAGS", "MFLAGS", "MAKELEVEL")}
REQUIRED = bool(os.environ.get("PHP_REQUIRED"))


def php_bin():
    """the Makefile's literal PHP_BIN (03 Makefile contract)"""
    m = re.search(r"^PHP_BIN := (\S+)$", (ROOT / "Makefile").read_text(), re.M)
    if not m:
        raise AssertionError("Makefile has no `PHP_BIN := <path>` line")
    return m.group(1)


def needs_tool(test):
    """skip without the pinned php and the fetched phar, or fail under PHP_REQUIRED=1"""
    def run(self):
        missing = [p for p in (PHAR, pathlib.Path(str(PHAR) + ".asc")) if not p.is_file()]
        if not os.access(php_bin(), os.X_OK):
            missing.append(php_bin())
        if missing:
            if REQUIRED:
                raise AssertionError(f"PHP_REQUIRED=1 and missing: {', '.join(map(str, missing))} (make php-tool)")
            self.skipTest(f"needs {', '.join(map(str, missing))}")
        return test(self)
    run.__name__ = test.__name__
    return run


def scratch():
    SCRATCH.mkdir(parents=True, exist_ok=True)
    return tempfile.TemporaryDirectory(dir=SCRATCH)


def make(target, **variables):
    return subprocess.run(["make", "-s", target, *(f"{k}={v}" for k, v in variables.items())], cwd=ROOT,
                          env=MAKE_ENV, capture_output=True, text=True, timeout=1800)


def sha256(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


class ToolPins(unittest.TestCase):

    @needs_tool
    def test_PHP_P73_php_tool_refuses_a_tampered_phar_a_tampered_asc_and_a_php_with_another_module_list(self):
        asc = pathlib.Path(str(PHAR) + ".asc")
        with scratch() as d:
            d = pathlib.Path(d)
            # a tampered phar beside the genuine .asc
            t1 = d / "t1"
            t1.mkdir()
            (t1 / "phpstan.phar").write_bytes(b"<?php // tampered\n")
            shutil.copy(asc, t1 / "phpstan.phar.asc")
            p = make("php-tool", PHP_TOOL=t1)
            self.assertNotEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertRegex(p.stderr, r"phpstan\.phar sha256 [0-9a-f]{64} is not phar\.lock's", p.stderr)
            self.assertEqual((t1 / "phpstan.phar").read_bytes(), b"<?php // tampered\n")   # nothing replaced it
            # the genuine phar beside a tampered .asc
            t2 = d / "t2"
            t2.mkdir()
            shutil.copy(PHAR, t2 / "phpstan.phar")
            (t2 / "phpstan.phar.asc").write_text("tampered\n")
            p = make("php-tool", PHP_TOOL=t2)
            self.assertNotEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertRegex(p.stderr, r"phpstan\.phar\.asc sha256 [0-9a-f]{64} is not phar\.lock's", p.stderr)
            # a php whose `php -n -m` list differs, pinned by its own sha256 in a test lock,
            # beside the genuine phar and .asc: the module-list comparison names it
            t3 = d / "t3"
            t3.mkdir()
            shutil.copy(PHAR, t3 / "phpstan.phar")
            shutil.copy(asc, t3 / "phpstan.phar.asc")
            fake = d / "bin" / "php"
            fake.parent.mkdir()
            log = d / "fake.log"
            fake.write_text("#!/bin/bash\n"
                            f"printf '%s\\n' \"$*\" >> '{log}'\n"
                            "case \"$*\" in\n"
                            "  *' -m'*) printf '[PHP Modules]\\nCore\\nstandard\\n\\n[Zend Modules]\\n\\n' ;;\n"
                            "  *PHP_VERSION*) printf '8.5.12' ;;\n"
                            "esac\n")
            fake.chmod(0o755)
            lock = re.sub(r"^php-sha256 \S+$", f"php-sha256 {sha256(fake)}", LOCK.read_text(), flags=re.M)
            (d / "phar.lock").write_text(lock)
            p = make("php-tool", PHP_TOOL=t3, PHP_BIN=fake, PHP_LOCK=d / "phar.lock")
            self.assertNotEqual(p.returncode, 0, p.stdout + p.stderr)
            self.assertIn("php -n -m module list differs from phar.lock's", p.stderr)
            self.assertNotRegex(p.stderr, r"sha256 [0-9a-f]{64} is not phar\.lock's")
            self.assertIn("-n -m", log.read_text())
        # what each run checks is stated as sha256 pins, never a signature (C70, C77)
        text = LOCK.read_text()
        self.assertRegex(text, r"(?m)^phar-sha256 4b3ed7850a20b092331bd1040e4f54a1d3c0559b4cf006431073997ebcb4324b$")
        self.assertRegex(text, r"(?m)^asc-sha256 1de22125124bb7cf112beef3cec10807a69056deead440d6ffc7599d859bb77a$")
        self.assertRegex(text, r"(?m)^signing-key CA7C2C7A30C8E8E1274A847651C67305FFC2E5C0$")
        self.assertIn("the phpstan-bot key registered on GitHub and used by phpstan-src's phar.yml", text)


def launch(*args, env=None):
    return subprocess.run([sys.executable, "-I", str(ORACLE / "launch.py"), *map(str, args)], cwd=ROOT,
                          env=env if env is not None else MAKE_ENV, capture_output=True, text=True, timeout=600)


def fake_php(d):
    """a php stand-in that records each start in d/fake.log -> (path, log)"""
    fake, log = d / "bin" / "php", d / "fake.log"
    fake.parent.mkdir()
    fake.write_text(f"#!/bin/bash\nprintf '%s\\n' \"$*\" >> '{log}'\n")
    fake.chmod(0o755)
    return fake, log


class LauncherRefusals(unittest.TestCase):

    def test_PHP_P20_stubs_refuses_phprc_and_a_turbo_ext_beside_the_phar_before_php_starts(self):
        with scratch() as d:
            d = pathlib.Path(d)
            fake, log = fake_php(d)
            phar = d / "p" / "phpstan.phar"
            phar.parent.mkdir()
            phar.write_bytes(b"x")
            out = d / "stubs.tsv"
            p = launch("stubs", "--php", fake, "--phar", phar, "--out", out, env={**MAKE_ENV, "PHPRC": str(d)})
            self.assertEqual(p.returncode, 2, p.stderr)
            self.assertIn("PHPRC set", p.stderr)
            (phar.parent / "turbo-ext").mkdir()
            p = launch("stubs", "--php", fake, "--phar", phar, "--out", out)
            self.assertEqual(p.returncode, 2, p.stderr)
            self.assertIn("turbo-ext beside the phar", p.stderr)
            self.assertFalse(log.exists(), "php started")
            self.assertFalse(out.exists())

    def test_PHP_P20b_a_turbo_ext_beside_the_real_phar_is_refused_through_a_symlink_or_dotdot_path(self):
        # stubs() runs php on the phar's real path, so the beside-the-phar check walks its parents
        with scratch() as d:
            d = pathlib.Path(d)
            fake, log = fake_php(d)
            real = d / "real" / "phpstan.phar"
            real.parent.mkdir()
            real.write_bytes(b"x")
            (real.parent / "turbo-ext").mkdir()
            link = d / "clean" / "a" / "phpstan.phar"
            link.parent.mkdir(parents=True)
            link.symlink_to(real)
            out = d / "stubs.tsv"
            p = launch("stubs", "--php", fake, "--phar", link, "--out", out)
            self.assertEqual(p.returncode, 2, p.stderr)
            self.assertIn("turbo-ext beside the phar", p.stderr)
            (d / "g" / "x" / "y").mkdir(parents=True)
            (d / "g" / "x" / "q").mkdir()
            (d / "g" / "x" / "y" / "phpstan.phar").write_bytes(b"x")
            (d / "g" / "vendor").mkdir()
            p = launch("stubs", "--php", fake, "--phar", d / "g" / "x" / "q" / ".." / "y" / "phpstan.phar", "--out", out)
            self.assertEqual(p.returncode, 2, p.stderr)
            self.assertIn("vendor beside the phar", p.stderr)
            self.assertFalse(log.exists(), "php started")
            self.assertFalse(out.exists())


SURFACE =ROOT / "coverage" / "php-api-surface.txt"
TABLES = ("modules.tsv", "constructs.tsv", "streams.tsv", "removals.tsv", "paths.tsv")
SENTINEL = "# a committed surface stand-in\n"


def oracle_copy(d):
    """a copy of tools/oracle/php's data files under d/oracle, with launch.py linked (it
    resolves its own directory, so it still runs the committed stubs.php and limit.py)"""
    o = d / "oracle"
    o.mkdir()
    for f in ORACLE.iterdir():
        if f.name == "launch.py":
            (o / f.name).symlink_to(f)
        elif f.is_file():
            shutil.copy(f, o / f.name)
    return o


def pin_phar(oracle, phar):
    """point the copy's phar.lock at `phar` (and the genuine .asc beside it)"""
    shutil.copy(pathlib.Path(str(PHAR) + ".asc"), pathlib.Path(str(phar) + ".asc"))
    lock = oracle / "phar.lock"
    lock.write_text(re.sub(r"^phar-sha256 \S+$", f"phar-sha256 {sha256(phar)}", lock.read_text(), flags=re.M))


def surface_php(*args):
    return subprocess.run([sys.executable, str(ROOT / "build" / "surface_php.py"), *map(str, args)], cwd=ROOT,
                          env=MAKE_ENV, capture_output=True, text=True, timeout=1800)


def craft_phar(path, entries):
    """a phar archive (format of php-src ext/phar) holding `entries` [(name bytes, data bytes)]
    exactly as named, signed with SHA-256 so PHP opens it"""
    import struct, zlib
    manifest = b""
    for name, data in entries:
        manifest += (struct.pack("<I", len(name)) + name
                     + struct.pack("<IIIIII", len(data), 0, len(data), zlib.crc32(data), 0o644, 0))
    body = struct.pack("<I", len(entries)) + b"\x11\x00" + struct.pack("<II", 0x10000, 0) + struct.pack("<I", 0) + manifest
    text = b"<?php __HALT_COMPILER(); ?>\r\n" + struct.pack("<I", len(body)) + body + b"".join(d for _, d in entries)
    path.write_bytes(text + hashlib.sha256(text).digest() + struct.pack("<I", 3) + b"GBMB")


def phar_with_corrupt_entry(src, dst, entry):
    """a copy of the phar `src` at `dst` whose `entry` is flagged gzip-compressed over its stored
    (uncompressed) bytes, re-signed with its own signature hash: PHP opens and lists the archive,
    and a read of that entry fails ("actual filesize mismatch"). A wrong crc32 alone is not enough:
    php 8.5 read such an entry of a signed phar in full"""
    import struct
    b = bytearray(pathlib.Path(src).read_bytes())
    halt = b"__HALT_COMPILER(); ?>"
    p = b.index(halt) + len(halt)
    p += 2 if b[p:p + 2] == b"\r\n" else 1 if b[p:p + 1] == b"\n" else 0
    _, count = struct.unpack_from("<II", b, p)
    p += 8 + 2 + 4                                         # manifest length, count, api, global flags
    for _ in range(2):                                     # alias, metadata
        p += 4 + struct.unpack_from("<I", b, p)[0]
    for _ in range(count):
        n = struct.unpack_from("<I", b, p)[0]
        name, p = bytes(b[p + 4:p + 4 + n]), p + 4 + n
        if name == entry:
            struct.pack_into("<I", b, p + 16, struct.unpack_from("<I", b, p + 16)[0] | 0x1000)   # PHAR_ENT_COMPRESSED_GZ
            break
        p += 24 + struct.unpack_from("<I", b, p + 20)[0]
    else:
        raise AssertionError(f"{entry!r} is not in {src}")
    algo = {3: hashlib.sha256, 4: hashlib.sha512}[struct.unpack_from("<I", b, len(b) - 8)[0]]
    size = algo().digest_size
    b[-8 - size:-8] = algo(bytes(b[:-8 - size])).digest()
    pathlib.Path(dst).write_bytes(bytes(b))


class SurfaceRefusals(unittest.TestCase):
    """every refusal exits 3 and leaves --out (a stand-in for the committed surface) unchanged"""

    def setUp(self):
        self.committed = sha256(SURFACE) if SURFACE.exists() else None

    def tearDown(self):
        self.assertEqual(sha256(SURFACE) if SURFACE.exists() else None, self.committed, "the committed surface moved")

    def out(self, d):
        out = d / "php-api-surface.txt"
        out.write_text(SENTINEL)
        return out

    @needs_tool
    def test_PHP_P10_a_phar_whose_stubs_are_another_commit_is_refused(self):
        with scratch() as d:
            d = pathlib.Path(d)
            phar = d / "p" / "phpstan.phar"
            phar.parent.mkdir()
            shutil.copy(PHAR, phar)
            other = "0123456789abcdef0123456789abcdef01234567"
            p = subprocess.run([php_bin(), "-n", "-d", "phar.readonly=0", "-r",
                                '$p = new Phar($argv[1]); $f = "vendor/composer/installed.php";'
                                ' $p[$f] = str_replace($argv[2], $argv[3], file_get_contents($p[$f]->getPathname()));',
                                str(phar), "f690ff36686b88114a0192df2b08c74768b5eafb", other],
                               capture_output=True, text=True, timeout=300)
            self.assertEqual(p.returncode, 0, p.stderr)
            oracle = oracle_copy(d)
            pin_phar(oracle, phar)
            out = self.out(d)
            p = surface_php("--php", php_bin(), "--phar", phar, "--oracle", oracle, "--out", out)
            self.assertEqual(p.returncode, 3, p.stderr)
            self.assertIn(f"stubs commit {other} is not f690ff36686b88114a0192df2b08c74768b5eafb", p.stderr)
            self.assertEqual(out.read_text(), SENTINEL)
            self.assertFalse(pathlib.Path(str(out) + ".new").exists())

    @needs_tool
    def test_PHP_P11_a_table_changed_under_its_old_sha256_header_is_refused(self):
        for table in TABLES:
            with self.subTest(table=table), scratch() as d:
                d = pathlib.Path(d)
                oracle = oracle_copy(d)
                lines = (oracle / table).read_text().splitlines(keepends=True)
                i = next(n for n, line in enumerate(lines) if not line.startswith("#"))
                lines[i] = lines[i].replace("\t", "\tx", 1)          # one data line changed
                (oracle / table).write_text("".join(lines))
                out = self.out(d)
                p = surface_php("--php", php_bin(), "--phar", PHAR, "--oracle", oracle, "--out", out)
                self.assertEqual(p.returncode, 3, p.stderr)
                self.assertIn(f"{table}: sha256", p.stderr)
                self.assertEqual(out.read_text(), SENTINEL)

    @needs_tool
    def test_PHP_P12_a_phar_entry_name_with_dots_a_leading_slash_or_a_backslash_is_refused(self):
        canary = b"<?php function canary_stub_text_q7() {}\n"
        for name in (b"vendor/jetbrains/phpstorm-stubs/../x.stub", b"/abs.stub", b"vendor/jetbrains/phpstorm-stubs/a\\b.stub"):
            with self.subTest(name=name), scratch() as d:
                d = pathlib.Path(d)
                phar = d / "p" / "phpstan.phar"
                phar.parent.mkdir()
                craft_phar(phar, [(b"vendor/jetbrains/phpstorm-stubs/standard/ok.stub", canary), (name, canary)])
                oracle = oracle_copy(d)
                pin_phar(oracle, phar)
                tsv = d / "stubs.tsv"
                p = launch("stubs", "--php", php_bin(), "--phar", phar, "--out", tsv, "--lock", oracle / "phar.lock")
                self.assertEqual(p.returncode, 2, p.stderr)
                self.assertIn("phar entry names refused", p.stderr)
                self.assertFalse(tsv.exists())
                out = self.out(d)
                q = surface_php("--php", php_bin(), "--phar", phar, "--oracle", oracle, "--out", out)
                self.assertEqual(q.returncode, 3, q.stderr)
                self.assertEqual(out.read_text(), SENTINEL)
                for text in (p.stdout, p.stderr, q.stdout, q.stderr):
                    self.assertNotIn("canary", text)
                    self.assertNotIn(name.decode().rpartition("/")[2], text)

    @needs_tool
    def test_PHP_P12c_a_stub_field_holding_a_tab_is_refused_by_the_tsv_writer(self):
        # a name cannot carry a control character past PHP's lexer, an attribute string can:
        # exec's Deprecated since "8.0<TAB>1" reaches row() as the deprecated field
        with scratch() as d:
            d = pathlib.Path(d)
            phar = d / "p" / "phpstan.phar"
            phar.parent.mkdir()
            shutil.copy(PHAR, phar)
            p = subprocess.run([php_bin(), "-n", "-d", "phar.readonly=0", "-r",
                                '$p = new Phar($argv[1]); $f = "vendor/jetbrains/phpstorm-stubs/standard/standard_2.stub";'
                                ' $s = file_get_contents($p[$f]->getPathname()); $n = 0;'
                                ' $s = str_replace("\\nfunction exec(", "\\n#[\\\\JetBrains\\\\PhpStorm\\\\Deprecated(since: \\"8.0\\\\t1\\")]\\nfunction exec(", $s, $n);'
                                ' if ($n !== 1) { exit(9); } $p[$f] = $s;',
                                str(phar)], capture_output=True, text=True, timeout=300)
            self.assertEqual(p.returncode, 0, p.stderr)
            oracle = oracle_copy(d)
            pin_phar(oracle, phar)
            tsv = d / "stubs.tsv"
            p = launch("stubs", "--php", php_bin(), "--phar", phar, "--out", tsv, "--lock", oracle / "phar.lock")
            self.assertEqual(p.returncode, 2, p.stderr)
            self.assertIn("stubs.php: a field holds a tab, CR, LF or control character", p.stderr)
            self.assertFalse(tsv.exists())

    @needs_tool
    def test_PHP_P12b_a_stub_that_cannot_be_read_is_refused(self):
        # (PhpStormStubsMap.php is not a case: the phar's composer autoloader requires it, so an
        # unreadable map stops php there, exit 1, before stubs.php reads it)
        with scratch() as d:
            d = pathlib.Path(d)
            phar = d / "p" / "phpstan.phar"
            phar.parent.mkdir()
            phar_with_corrupt_entry(PHAR, phar, b"vendor/jetbrains/phpstorm-stubs/standard/standard_2.stub")
            oracle = oracle_copy(d)
            pin_phar(oracle, phar)
            tsv = d / "stubs.tsv"
            p = launch("stubs", "--php", php_bin(), "--phar", phar, "--out", tsv, "--lock", oracle / "phar.lock")
            self.assertEqual(p.returncode, 2, p.stderr)
            self.assertIn("stubs.php: a stub could not be read", p.stderr)
            self.assertFalse(tsv.exists())
            self.assertNotIn("standard_2", p.stdout + p.stderr)


    @needs_tool
    def test_PHP_P16_a_table_whose_source_sha256_differs_from_the_pin_is_refused(self):
        with scratch() as d:
            d = pathlib.Path(d)
            oracle = oracle_copy(d)
            t = oracle / "constructs.tsv"
            rest = t.read_bytes().partition(b"\n")[2]
            rest = re.sub(rb"^(# source \S+ )[0-9a-f]{64}$", rb"\g<1>" + b"0" * 64, rest, count=1, flags=re.M)
            t.write_bytes(b"# sha256 " + hashlib.sha256(rest).hexdigest().encode() + b"\n" + rest)   # self-hash still holds
            out = self.out(d)
            p = surface_php("--php", php_bin(), "--phar", PHAR, "--oracle", oracle, "--out", out)
            self.assertEqual(p.returncode, 3, p.stderr)
            self.assertIn("constructs.tsv: # source lines", p.stderr)
            self.assertEqual(out.read_text(), SENTINEL)

    @needs_tool
    def test_PHP_P16b_a_table_with_a_source_line_other_than_the_pin_is_refused_even_beside_the_pinned_one(self):
        with scratch() as d:
            d = pathlib.Path(d)
            oracle = oracle_copy(d)
            t = oracle / "constructs.tsv"
            rest = t.read_bytes().partition(b"\n")[2]
            src = re.search(rb"(?m)^# source \S+ [0-9a-f]{64}$", rest).group(0)
            rest = re.sub(rb"[0-9a-f]{64}$", b"0" * 64, src) + b"\n" + rest      # a zeroed line before the pinned one
            t.write_bytes(b"# sha256 " + hashlib.sha256(rest).hexdigest().encode() + b"\n" + rest)
            out = self.out(d)
            p = surface_php("--php", php_bin(), "--phar", PHAR, "--oracle", oracle, "--out", out)
            self.assertEqual(p.returncode, 3, p.stderr)
            self.assertIn("constructs.tsv: # source lines", p.stderr)
            self.assertEqual(out.read_text(), SENTINEL)

    @needs_tool
    def test_PHP_P18_keep_refuses_a_build_that_lacks_a_committed_id(self):
        with scratch() as d:
            d = pathlib.Path(d)
            out = self.out(d)
            kept = d / "kept.txt"
            kept.write_text("# split: module\n# package standard standard\n"
                            "standard.exec\tfunction\tphp7.4\t-\t-\nstandard.no_such_function_q7\tfunction\tphp7.4\t-\t-\n")
            p = surface_php("--php", php_bin(), "--phar", PHAR, "--oracle", ORACLE, "--out", out, "--keep", kept)
            self.assertEqual(p.returncode, 3, p.stderr)
            self.assertIn("standard.no_such_function_q7", p.stderr)
            self.assertNotIn("standard.exec,", p.stderr)
            self.assertEqual(out.read_text(), SENTINEL)

    @needs_tool
    def test_PHP_P81_a_stub_row_outside_the_name_grammar_or_with_a_returns_that_is_no_surface_id_is_refused(self):
        good = "standard\tfunction\t-\texec\t-\t-\t-\t-\t-\t-\t-\n"
        cases = {   # case -> (row, the builder's own message)
            "control": ("", None),
            "class Foo$X": ("standard\tclass\t-\tFoo$X\t-\t-\t-\t-\t-\t-\t-\n", "outside the PHP name grammar (C74)"),
            "A...B": ("standard\tfunction\t-\tA...B\t-\t-\t-\t-\t-\t-\t-\n", "outside the PHP name grammar (C74)"),
            # 12 fields: refused by the field count, not left to a later unpack's ValueError
            "a tab in @since": ("standard\tfunction\t-\tf_q7\t8.0\tx\t-\t-\t-\t-\t-\t-\n", "12 fields, not a stub row"),
            "returns=NoSuchClass": ("standard\tfunction\t-\tf_q7\t-\t-\t-\t-\t-\tNoSuchClass\t-\n",
                                    "a returns= class is not a surface id (C74)"),
        }
        for case, (bad, message) in cases.items():
            with self.subTest(case=case), scratch() as d:
                d = pathlib.Path(d)
                out = self.out(d)
                p = fixture_stub_run(d, good + bad, out)
                if case == "control":
                    self.assertEqual(p.returncode, 0, p.stderr)
                    self.assertIn("standard.exec\tfunction\tphp7.4\t-\t-\n", out.read_text())
                    continue
                self.assertEqual(p.returncode, 3, p.stderr)
                self.assertIn(message, p.stderr)
                self.assertEqual(out.read_text(), SENTINEL)

    @needs_tool
    def test_PHP_P81b_a_member_whose_class_like_is_not_in_the_stubs_is_refused_with_exit_3(self):
        with scratch() as d:
            d = pathlib.Path(d)
            out = self.out(d)
            p = fixture_stub_run(d, "standard\tmethod\tNoOwner_q7\tm\t-\t-\t-\t-\t-\t-\t-\n", out)
            self.assertEqual(p.returncode, 3, p.stderr)
            self.assertNotIn("Traceback", p.stderr)
            self.assertIn("whose class-like is not in", p.stderr)
            self.assertEqual(out.read_text(), SENTINEL)


def fixture_stub_run(d, rows, out):
    """run build/surface_php.py with --oracle a copy of the tables whose launch.py is a stand-in
    for the stub reader: it writes the stubs commit, every modules.tsv directory and `rows`"""
    dirs = [f[0] for f in (line.split("\t") for line in (ORACLE / "modules.tsv").read_text().splitlines())
            if f[0] and not f[0].startswith("#")]
    head = "#stubs-commit\tf690ff36686b88114a0192df2b08c74768b5eafb\n" + "".join(f"#dir\t{x}\n" for x in dirs)
    oracle = d / "oracle"
    oracle.mkdir()
    for t in TABLES + ("phar.lock",):
        shutil.copy(ORACLE / t, oracle / t)
    rest = b"# no path= rows: the fixture rows hold none of paths.tsv's ids\n"
    (oracle / "paths.tsv").write_bytes(b"# sha256 " + hashlib.sha256(rest).hexdigest().encode() + b"\n" + rest)
    (oracle / "rows.tsv").write_text(head + rows)
    (oracle / "launch.py").write_text(
        "import pathlib, sys\n"
        "out = sys.argv[sys.argv.index('--out') + 1]\n"
        "pathlib.Path(out).write_text(pathlib.Path(__file__).with_name('rows.tsv').read_text())\n")
    return surface_php("--php", php_bin(), "--phar", PHAR, "--oracle", oracle, "--out", out)


class StubRowMerges(unittest.TestCase):
    """C124: a method and a property of one name in one class-like are one `method` row"""

    @needs_tool
    def test_PHP_C124_a_merged_row_is_deprecated_from_the_later_of_the_two_and_only_when_both_are(self):
        cls = "standard\tclass\t-\tFoo_q7\t-\t-\t-\t-\t-\t-\t-\n"
        cases = {   # (method's deprecated, property's deprecated) -> the merged row's
            ("8.1", "8.4"): "php8.4",
            ("8.4", "8.1"): "php8.4",
            ("8.1", "-"): "-",
            ("-", "8.1"): "-",
        }
        for (mdep, pdep), want in cases.items():
            with self.subTest(method=mdep, property=pdep), scratch() as d:
                d = pathlib.Path(d)
                rows = (cls + f"standard\tmethod\tFoo_q7\tbar\t-\t-\t-\t{mdep}\t-\t-\t-\n"
                        f"standard\tproperty\tFoo_q7\tbar\t-\t-\t-\t{pdep}\t-\t-\t-\n")
                out = d / "php-api-surface.txt"
                p = fixture_stub_run(d, rows, out)
                self.assertEqual(p.returncode, 0, p.stderr)
                # slice 2: the merged row says so (`also=property`), so the generator gives it the
                # property form as well (C124)
                self.assertIn(f"\nstandard.Foo_q7.bar\tmethod\tphp7.4\t{want}\talso=property\n", out.read_text())

    @needs_tool
    def test_PHP_C124_a_merged_row_carries_the_methods_returns_and_the_propertys_type(self):
        # slice-1.md Limits 8: the property listed first, typed with a class, the method returning it
        rows = ("standard\tclass\t-\tBar_q7\t-\t-\t-\t-\t-\t-\t-\n"
                "standard\tproperty\tBar_q7\tbar\t-\t-\t-\t-\t-\t-\tBar_q7\n"
                "standard\tmethod\tBar_q7\tbar\t-\t-\t-\t-\t-\tBar_q7\t-\n")
        with scratch() as d:
            d = pathlib.Path(d)
            out = d / "php-api-surface.txt"
            p = fixture_stub_run(d, rows, out)
            self.assertEqual(p.returncode, 0, p.stderr)
            row = next(ln for ln in out.read_text().splitlines() if ln.startswith("standard.Bar_q7.bar\t"))
        self.assertEqual(row.split("\t")[1], "method")
        self.assertIn("returns=standard.Bar_q7;type=standard.Bar_q7", row.split("\t")[4])


def surface_rows(path=SURFACE):
    return {f[0]: f for f in (line.split("\t") for line in path.read_text().splitlines())
            if f[0] and not f[0].startswith("#")}


def scratch_surface(d):
    """a scratch PHP_SURFACE seeded with the committed bytes, so `make surface-php` passes it as --keep"""
    out = pathlib.Path(d) / "php-api-surface.txt"
    shutil.copyfile(SURFACE, out)
    return out


def detail(row):
    return dict(kv.partition("=")[::2] for kv in row[4].split(";")) if row[4] != "-" else {}


class Surface(unittest.TestCase):
    """the committed surface, rebuilt into a scratch PHP_SURFACE by `make surface-php` and compared
    with it (P13, P17), or read (P14, P15, P19); the committed file is never written"""

    def setUp(self):
        self.committed = (SURFACE.stat().st_mtime_ns, sha256(SURFACE)) if SURFACE.exists() else None

    def tearDown(self):
        self.assertEqual((SURFACE.stat().st_mtime_ns, sha256(SURFACE)) if SURFACE.exists() else None, self.committed,
                         "the committed surface was touched (mtime or bytes)")

    @needs_tool
    def test_PHP_P13_make_surface_php_gives_the_ids_and_kinds_of_each_source_once_and_every_phar_directory_is_in_the_table(self):
        with scratch() as d:
            out = scratch_surface(d)
            p = make("surface-php", PHP_SURFACE=out)
            self.assertEqual(p.returncode, 0, p.stderr)
            rows = surface_rows(out)
            ids = [line.split("\t", 1)[0] for line in out.read_text().splitlines() if line and not line.startswith("#")]
        for sid, kind in (("standard.exec", "function"), ("PDO.PDO", "class"), ("PDO.PDO.query", "method"),
                          ("random.Random\\Randomizer.getInt", "method"), ("superglobals.$_GET", "variable"),
                          ("language.include", "construct"), ("language.exit", "construct"),
                          ("stream.php://input", "stream"), ("stream.tcp://", "stream")):
            self.assertEqual(rows[sid][1], kind, sid)
        self.assertIn("Core.exit", rows)
        self.assertEqual(len(ids), len(set(ids)), "an id twice")
        with scratch() as d:
            tsv = pathlib.Path(d) / "stubs.tsv"
            q = launch("stubs", "--php", php_bin(), "--phar", PHAR, "--out", tsv)
            self.assertEqual(q.returncode, 0, q.stderr)
            dirs = {line.split("\t")[1] for line in tsv.read_text().splitlines() if line.startswith("#dir\t")}
        table = {line.split("\t")[0] for line in (ORACLE / "modules.tsv").read_text().splitlines()
                 if line and not line.startswith("#")}
        self.assertEqual(len(dirs), 199)
        self.assertEqual(dirs, table)

    @needs_tool
    def test_PHP_P17_make_surface_php_twice_gives_byte_identical_surfaces(self):
        with scratch() as d:
            out = scratch_surface(d)
            p = make("surface-php", PHP_SURFACE=out)
            self.assertEqual(p.returncode, 0, p.stderr)
            first = out.read_bytes()
            p = make("surface-php", PHP_SURFACE=out)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(out.read_bytes(), first)
            # a stale committed surface (one `make surface-php` would change) fails here
            self.assertEqual(first, SURFACE.read_bytes(), "the committed surface is not a fresh `make surface-php`")

    def test_PHP_P14_extension_removals_and_versions(self):
        rows = surface_rows()
        # every row of the extension is gone by its removal; a member the stubs mark removed
        # earlier keeps its own (imap_header and oci8's OCI_* classes, removed in 8.0)
        for ext, removed in (("xmlrpc", "8.0"), ("imap", "8.4"), ("oci8", "8.4"), ("pspell", "8.4")):
            ext_rows = [r for sid, r in rows.items() if sid.startswith(ext + ".")]
            self.assertTrue(ext_rows, ext)
            for r in ext_rows:
                self.assertIn("removed", detail(r), r[0])
                self.assertLessEqual(tuple(map(int, detail(r)["removed"].split("."))), tuple(map(int, removed.split("."))), r[0])
            self.assertGreater(sum(detail(r)["removed"] == removed for r in ext_rows), len(ext_rows) // 2, ext)
        self.assertEqual(detail(rows["imap.imap_open"]).get("removed"), "8.4")
        self.assertEqual(detail(rows["pspell.pspell_check"]).get("removed"), "8.4")
        self.assertEqual(detail(rows["xmlrpc.xmlrpc_decode"]).get("removed"), "8.0")
        self.assertEqual(rows["gmp.gmp_prevprime"][2], "php8.6")      # declared from 8.6 in the stubs
        self.assertEqual(detail(rows["gmp.gmp_prevprime"]).get("added"), "8.6")
        self.assertEqual(rows["Core.str_contains"][2], "php8.0")

    def test_PHP_P15_returns_bases_and_path_details(self):
        rows = surface_rows()
        self.assertEqual(detail(rows["PDO.PDO.query"]).get("returns"), "PDO.PDOStatement")
        self.assertEqual(detail(rows["SPL.SplTempFileObject"]).get("bases"), "SPL.SplFileObject")
        self.assertEqual(detail(rows["standard.file_get_contents"]).get("path"), "0")
        self.assertEqual(detail(rows["standard.fsockopen"]).get("path"), "0")

    @needs_yaml
    def test_PHP_P19_the_surface_loads_splits_by_module_and_binds_the_phar_and_stubs_commit(self):
        sys.path.insert(0, str(ROOT / "build"))
        import common
        syms = common.load_surface("coverage/php-api-surface.txt")
        self.assertEqual(syms["random.Random\\Randomizer.getInt"].pkg, "random")
        self.assertEqual(syms["stream.compress.zlib://"].pkg, "stream")
        split, packages = common.surface_header("coverage/php-api-surface.txt")
        self.assertEqual(split, "module")
        self.assertIn("superglobals", packages)
        pins = dict(line.split(" ", 1) for line in LOCK.read_text().splitlines() if line and not line.startswith("#"))
        self.assertIn(f"# phpstan-stubs: {pins['phar-sha256']} {pins['stubs-commit']}\n", SURFACE.read_text())


if __name__ == "__main__":
    unittest.main()
