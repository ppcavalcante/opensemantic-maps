"""
tools/javadeps.py (java-map T15-T18) and tools/oracle/java/deps/make-lock.sh (T38).

No test touches the network: fetch runs against a local TLS server whose test
CA is passed as `context` and whose address is in `hosts` (03 `fetch` seam),
and make-lock.sh runs against a stub `podman` on PATH. Nothing is written
under the repository's tools/oracle/java/deps/.
"""
import contextlib, hashlib, http.server, io, itertools, os, pathlib, re, shutil, ssl, struct, subprocess, sys, tempfile, threading, unittest, zipfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
JAVADEPS = ROOT / "tools/javadeps.py"
PY = str(ROOT / ".venv/bin/python") if (ROOT / ".venv/bin/python").exists() else sys.executable
sys.path.insert(0, str(ROOT / "tools"))

CENTRAL = "https://repo1.maven.org/maven2/"
JENKINS = "https://repo.jenkins-ci.org/public/"
SHA = "a" * 64


def line(group="org.example", artifact="lib", version="1.0", classifier="-", host=CENTRAL, sha=SHA):
    return "\t".join((group, artifact, version, classifier, host, sha)) + "\n"


def javadeps(*args):
    return subprocess.run([PY, str(JAVADEPS), *map(str, args)], capture_output=True, text=True)


class Tmp(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.tmp = pathlib.Path(self._td.name).resolve()

    def tearDown(self):
        self._td.cleanup()

    def lock(self, text, name="c.lock"):
        p = self.tmp / name
        p.write_bytes(text.encode() if isinstance(text, str) else text)
        return p


class CheckLock(Tmp):

    def test_T15_check_lock_refuses_a_bad_line_by_its_number_only(self):
        good = line() + line(artifact="other", host=JENKINS, classifier="tests")
        r = javadeps("check-lock", self.lock(good))
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))
        with self.subTest("the lock file is closed (no ResourceWarning)"):
            r = subprocess.run([PY, "-W", "error::ResourceWarning", str(JAVADEPS), "check-lock", self.lock(good)],
                               capture_output=True, text=True)
            self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))
        bad = {
            "dot-dot version": line(version=".."),
            "dot artifact": line(artifact="."),
            "dot-dot group part": line(group="org..x"),
            "host not allowed": line(host="https://evil.example/maven2/"),
            "http host": line(host="http://repo1.maven.org/maven2/"),
            "double underscore": line(artifact="a__b"),
            "slash in a segment": line(artifact="a/b"),
            "short sha": line(sha="a" * 63),
            "upper-case sha": line(sha="A" * 64),
            "five fields": "\t".join(("g", "a", "1", "-", CENTRAL)) + "\n",
            "blank line": "\n",
            "esc byte": line(artifact="a\x1b[2Jb"),
            "derived names collide case-insensitively": line(artifact="Lib"),
            "duplicate": line(),
        }
        for why, text in bad.items():
            with self.subTest(why):
                r = javadeps("check-lock", self.lock(line() + text))
                self.assertEqual(r.returncode, 2)
                self.assertEqual(r.stdout, "")
                self.assertRegex(r.stderr, r"\bline 2\b")
                self.assertNotIn("\x1b", r.stderr)
                for field in text.rstrip("\n").split("\t"):
                    if field not in ("", "-", "1", "1.0", "a", "g", ".") and field not in line():
                        self.assertNotIn(field, r.stderr)
        with self.subTest("empty lock"):
            r = javadeps("check-lock", self.lock(""))
            self.assertEqual(r.returncode, 2)
            self.assertIn("empty", r.stderr)
        with self.subTest("no final newline"):
            r = javadeps("check-lock", self.lock(line().rstrip("\n")))
            self.assertEqual(r.returncode, 2)
            self.assertRegex(r.stderr, r"\bline 1\b")


def make_jar(manifest_name="META-INF/MANIFEST.MF", manifest="Manifest-Version: 1.0\r\n\r\n"):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(manifest_name, manifest)
        z.writestr("org/example/A.class", b"\xca\xfe\xba\xbe")
    return buf.getvalue()


def fake_eocd_jar(comment=5):
    """a jar Python's zipfile and the JDK's JarFile read differently (security F1).

    A jar whose manifest has `Class-Path: evil.jar`, then 16 junk bytes, then a
    benign jar with its offsets moved by those 16 bytes, whose end-of-central-
    directory record claims a 5-byte comment that is not there. Python's zipfile
    finds the benign jar's record; JarFile reads the Class-Path (checked with the
    pinned JDK, slice-3.md)."""
    evil = make_jar(manifest="Manifest-Version: 1.0\r\nClass-Path: evil.jar\r\n\r\n")
    benign = make_jar()
    at = benign.rfind(b"PK\x05\x06")
    end = bytearray(benign[at:])
    entries, cd_size, cd_off = struct.unpack("<HII", bytes(end[10:20]))
    local, cd = benign[:cd_off], bytearray(benign[cd_off:cd_off + cd_size])
    junk = b"J" * 16
    pos = 0
    for _ in range(entries):                      # every central header's local-header offset
        struct.pack_into("<I", cd, pos + 42, struct.unpack_from("<I", cd, pos + 42)[0] + len(junk))
        n, m, k = struct.unpack_from("<HHH", cd, pos + 28)
        pos += 46 + n + m + k
    struct.pack_into("<I", end, 16, cd_off + len(junk))
    struct.pack_into("<H", end, 20, comment)      # 5: a comment length with no comment after it
    return evil + junk + local + bytes(cd) + bytes(end)


CHUNKED = {"Transfer-Encoding": "chunked"}


def openssl(*args, cwd):
    subprocess.run(["openssl", *args], cwd=cwd, check=True, capture_output=True)


class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True
    routes = {}                       # path -> (status, headers, body bytes or a chunk generator)


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        status, headers, body = self.server.routes.get(self.path, (404, {}, b""))
        self.send_response(status)
        for k, v in headers.items():
            self.send_header(k, v)
        if isinstance(body, bytes):
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:                         # close-delimited, no Content-Length
            self.send_header("Connection", "close")
            self.end_headers()
            try:
                for chunk in body():
                    self.wfile.write(chunk)
            except (BrokenPipeError, ConnectionResetError, ssl.SSLError):
                pass
            self.close_connection = True

    def log_message(self, *args):
        pass


class Fetch(Tmp):
    """a local TLS server with a test CA (03 `fetch` seam)"""

    @classmethod
    def setUpClass(cls):
        cls._pki = tempfile.TemporaryDirectory()
        d = cls._pki.name
        openssl("req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", "ca.key", "-out", "ca.pem",
                "-days", "2", "-subj", "/CN=javadeps test CA",
                "-addext", "basicConstraints=critical,CA:TRUE", "-addext", "keyUsage=critical,keyCertSign,cRLSign",
                # stated: LibreSSL (macOS /usr/bin/openssl) adds no SKI, and without it the
                # server certificate gets no AKI, which Python's strict X.509 check refuses
                "-addext", "subjectKeyIdentifier=hash", cwd=d)
        pathlib.Path(d, "ext").write_text(
            "subjectAltName=IP:127.0.0.1\nbasicConstraints=CA:FALSE\nkeyUsage=digitalSignature,keyEncipherment\n"
            "extendedKeyUsage=serverAuth\nsubjectKeyIdentifier=hash\nauthorityKeyIdentifier=keyid\n")
        openssl("req", "-newkey", "rsa:2048", "-nodes", "-keyout", "srv.key", "-out", "srv.csr",
                "-subj", "/CN=127.0.0.1", cwd=d)
        openssl("x509", "-req", "-in", "srv.csr", "-CA", "ca.pem", "-CAkey", "ca.key", "-CAcreateserial",
                "-out", "srv.pem", "-days", "2", "-extfile", "ext", cwd=d)
        cls.server = Server(("127.0.0.1", 0), Handler)
        sctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        sctx.load_cert_chain(os.path.join(d, "srv.pem"), os.path.join(d, "srv.key"))
        cls.server.socket = sctx.wrap_socket(cls.server.socket, server_side=True)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.host = f"https://127.0.0.1:{cls.server.server_address[1]}/maven2/"
        cls.context = ssl.create_default_context(cafile=os.path.join(d, "ca.pem"))

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls._pki.cleanup()

    def serve(self, jar, sha256=None, sha1=None, status=200, headers=None):
        """route org.example:lib:1.0 to `jar`; -> a one-line lock naming the test host"""
        path = "/maven2/org/example/lib/1.0/lib-1.0.jar"
        sha1 = hashlib.sha1(jar).hexdigest() if sha1 is None and isinstance(jar, bytes) else sha1
        Server.routes = {path: (status, headers or {}, jar),
                         path + ".sha1": (200, {}, (sha1 or "0" * 40).encode() + b"  lib-1.0.jar\n")}
        sha = sha256 or (hashlib.sha256(jar).hexdigest() if isinstance(jar, bytes) else "0" * 64)
        return self.lock(line(host=self.host, sha=sha))

    def fetch(self, lock, hosts=None, seed=None):
        """javadeps.fetch into a fresh deps dir, first given to `seed` -> (status, files left, stderr)"""
        import javadeps
        d = self.tmp / "deps"
        shutil.rmtree(d, ignore_errors=True)
        if seed:
            d.mkdir()
            seed(d)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rc = javadeps.fetch(lock, d, hosts=hosts or (self.host,), context=self.context)
        return rc, sorted(p.name for p in d.iterdir()) if d.exists() else [], err.getvalue()

    @staticmethod
    def chunked_minus_one(mib):
        """a chunked body whose first chunk size is -1, then `mib` MiB until close (adversarial D1)"""
        return lambda: itertools.chain([b"-1\r\n"], (b"\0" * (1 << 20) for _ in range(mib)))

    def fetch_in_subprocess(self, lock):
        """javadeps.fetch in a child Python -> (status, the child's peak RSS in bytes)"""
        d = self.tmp / "deps"
        shutil.rmtree(d, ignore_errors=True)
        code = ("import resource, ssl, sys; sys.path.insert(0, sys.argv[1]); import javadeps\n"
                "rc = javadeps.fetch(sys.argv[2], sys.argv[3], hosts=(sys.argv[4],),"
                " context=ssl.create_default_context(cafile=sys.argv[5]))\n"
                "rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss\n"
                "print(rc, rss if sys.platform == 'darwin' else rss * 1024)\n")
        r = subprocess.run([PY, "-c", code, str(ROOT / "tools"), str(lock), str(d), self.host,
                            os.path.join(self._pki.name, "ca.pem")], capture_output=True, text=True, timeout=600)
        rc, rss = r.stdout.split()
        return int(rc), int(rss)

    def test_T16_fetch_keeps_only_a_jar_matching_its_lock_and_host(self):
        jar = make_jar()
        rc, files, _ = self.fetch(self.serve(jar))
        self.assertEqual((rc, files), (0, ["org.example__lib__1.0.jar"]))
        self.assertEqual((self.tmp / "deps" / files[0]).read_bytes(), jar)
        port = self.server.server_address[1]
        big = lambda: (b"\0" * (1 << 20) for _ in range(65))            # 65 MiB
        bad = {
            "sha256 differs": (dict(jar=jar, sha256="b" * 64), r"SHA-256"),
            "host .sha1 differs": (dict(jar=jar, sha1="1" * 40), r"\.sha1"),
            "host .sha1 missing": (None, r"\.sha1"),
            "lowercase manifest with class-path": (dict(jar=make_jar(
                "meta-inf/manifest.mf", "Manifest-Version: 1.0\nclass-path: ../../outside.jar\n")), r"Class-Path"),
            "same-host https to http redirect": (dict(jar=b"", status=302, headers={
                "Location": f"http://127.0.0.1:{port}/maven2/org/example/lib/1.0/lib-1.0.jar"}), r"HTTP 302"),
            "same-host redirect": (dict(jar=b"", status=301, headers={"Location": "/maven2/x.jar"}), r"HTTP 301"),
            "oversize Content-Length": (dict(jar=big, headers={"Content-Length": str(65 << 20)}), r"64 MiB"),
            "close-delimited body, no Content-Length": (dict(jar=big), r"Content-Length"),
            "a superscript-two Content-Length": (dict(jar=lambda: iter([jar]), headers={"Content-Length": "\u00b2"}),
                                                 r"bad Content-Length"),
            "chunked with chunk size -1": (dict(jar=self.chunked_minus_one(65), headers=CHUNKED), r"Content-Length"),
            "chunked with chunk size -1 beside a small Content-Length": (dict(
                jar=self.chunked_minus_one(65), headers={**CHUNKED, "Content-Length": "10"}), r"Content-Length"),
            "not a zip": (dict(jar=b"not a jar"), r"not a zip"),
            "a fake end-of-central-directory record hiding a Class-Path": (
                dict(jar=fake_eocd_jar()), r"end-of-central-directory"),
        }
        for why, (kw, reason) in bad.items():
            with self.subTest(why):
                if kw is None:
                    lock = self.serve(jar)
                    del Server.routes["/maven2/org/example/lib/1.0/lib-1.0.jar.sha1"]
                else:
                    lock = self.serve(**kw)
                rc, files, err = self.fetch(lock)
                self.assertEqual((rc, files), (1, []))
                self.assertRegex(err, rf"line 1: .*{reason}")
        name = "org.example__lib__1.0.jar"
        other = make_jar(manifest="Manifest-Version: 1.0\r\nX-Other: 1\r\n\r\n")
        with self.subTest("a jar of the right name with other bytes is replaced"):
            rc, files, _ = self.fetch(self.serve(jar), seed=lambda d: (d / name).write_bytes(other))
            self.assertEqual((rc, files), (0, [name]))
            self.assertEqual((self.tmp / "deps" / name).read_bytes(), jar)
        with self.subTest("a symlink of the right name to the right bytes is replaced by a file"):
            (self.tmp / "good.jar").write_bytes(jar)
            rc, files, _ = self.fetch(self.serve(jar), seed=lambda d: (d / name).symlink_to(self.tmp / "good.jar"))
            self.assertEqual((rc, files), (0, [name]))
            self.assertFalse((self.tmp / "deps" / name).is_symlink())
            self.assertEqual((self.tmp / "deps" / name).read_bytes(), jar)
        with self.subTest("a jar already matching its lock is kept without a download"):
            lock = self.serve(jar)
            Server.routes = {}
            rc, files, _ = self.fetch(lock, seed=lambda d: (d / name).write_bytes(jar))
            self.assertEqual((rc, files), (0, [name]))
        with self.subTest("a jar of the right name with other bytes, and a failed download, leaves nothing"):
            rc, files, err = self.fetch(self.serve(jar, sha256="b" * 64), seed=lambda d: (d / name).write_bytes(other))
            self.assertEqual((rc, files), (1, []))
            self.assertRegex(err, r"line 1: .*SHA-256")
        with self.subTest("chunked with chunk size -1: memory stays bounded"):
            rc, rss = self.fetch_in_subprocess(self.serve(jar=self.chunked_minus_one(160), headers=CHUNKED))
            self.assertEqual(rc, 1)
            self.assertFalse(any((self.tmp / "deps").iterdir()))
            self.assertLess(rss, 100 << 20, f"peak RSS {rss >> 20} MiB while 160 MiB streamed")
        with self.subTest("a host outside `hosts`"):
            rc, files, err = self.fetch(self.serve(jar), hosts=("https://repo1.maven.org/maven2/",))
            self.assertEqual((rc, files), (1, []))
            self.assertRegex(err, r"line 1\b")


class Verify(Tmp):

    def corpus(self, name, artifacts, parent=None, jars=None):
        """a jar dir parent/<name>/ holding one fetched jar per artifact (its bytes
        from `jars` when given), and a lock whose SHA-256s match them"""
        d = (parent or self.tmp / ".java-deps") / name
        d.mkdir(parents=True)
        text = ""
        for a in artifacts:
            jar = (jars or {}).get(a) or make_jar(manifest=f"Manifest-Version: 1.0\r\nX-Name: {a}\r\n\r\n")
            (d / f"org.example__{a}__1.0.jar").write_bytes(jar)
            text += line(artifact=a, sha=hashlib.sha256(jar).hexdigest())
        return self.lock(text, f"{name}.lock"), d

    def test_T17_verify_prints_the_classpath_from_the_lock_only(self):
        la, da = self.corpus("a", ["z", "y"])
        lb, db = self.corpus("b", ["x"])
        for lock, d, names in ((la, da, ["z", "y"]), (lb, db, ["x"])):
            r = javadeps("verify", lock, d)
            want = ":".join(os.path.realpath(d / f"org.example__{n}__1.0.jar") for n in names)
            self.assertEqual((r.returncode, r.stdout, r.stderr), (0, want + "\n", ""))
            self.assertTrue(all(os.path.isabs(e) for e in r.stdout.strip().split(":")))
        cases = {
            "a stray jar": lambda: (da / "stray.jar").write_bytes(make_jar()),
            "a stray hidden temp file": lambda: (da / ".fetch-x.tmp").write_bytes(b""),
            "a subdirectory": lambda: (da / "sub").mkdir(),
            "a missing jar": lambda: (da / "org.example__y__1.0.jar").unlink(),
            "a jar whose SHA-256 differs": lambda: (da / "org.example__y__1.0.jar").write_bytes(make_jar()),
            "a jar that is a symlink": lambda: (
                (self.tmp / "y.jar").write_bytes((da / "org.example__y__1.0.jar").read_bytes()),
                (da / "org.example__y__1.0.jar").unlink(),
                (da / "org.example__y__1.0.jar").symlink_to(self.tmp / "y.jar")),
        }
        for why, change in cases.items():
            with self.subTest(why):
                shutil.rmtree(self.tmp / ".java-deps" / "a")
                la, da = self.corpus("a", ["z", "y"])
                change()
                r = javadeps("verify", la, da)
                self.assertEqual((r.returncode, r.stdout), (1, ""))
                self.assertIn("error:", r.stderr)
        lying = bytearray(make_jar())
        struct.pack_into("<H", lying, len(lying) - 2, 5)                  # one record, comment past EOF
        eocd = {"a fake end-of-central-directory record hides a Class-Path": fake_eocd_jar(),
                "two end-of-central-directory records, the last one exact": fake_eocd_jar(comment=0),
                "one end-of-central-directory record whose comment runs past EOF": bytes(lying)}
        for i, (why, jar) in enumerate(eocd.items()):
            with self.subTest(why):
                le, de = self.corpus(f"e{i}", ["z", "v"], jars={"v": jar})
                r = javadeps("verify", le, de)
                self.assertEqual((r.returncode, r.stdout), (1, ""))
                self.assertRegex(r.stderr, r"line 2: ")
        with self.subTest("a jar whose manifest has a Class-Path"):
            lk, dk = self.corpus("k", ["z", "v"], jars={"v": make_jar(
                manifest="Manifest-Version: 1.0\r\nClass-Path: ../../outside.jar\r\n\r\n")})
            r = javadeps("verify", lk, dk)
            self.assertEqual((r.returncode, r.stdout), (1, ""))
            self.assertRegex(r.stderr, r"line 2: ")
        ls_, ds = self.corpus("s", ["z"])
        (self.tmp / "link").symlink_to(ds, target_is_directory=True)
        for given in ("link", "link/", "link//", "link/."):
            with self.subTest(f"a jar dir given as a symlink: {given}"):
                r = javadeps("verify", ls_, f"{self.tmp}/{given}")
                self.assertEqual((r.returncode, r.stdout), (1, ""))
                self.assertIn("error:", r.stderr)
        with self.subTest("a real jar dir given with a trailing slash verifies"):
            r = javadeps("verify", ls_, f"{ds}/")
            self.assertEqual((r.returncode, r.stdout, r.stderr), (0, f"{ds}/org.example__z__1.0.jar\n", ""))
        with self.subTest("a jar dir reached through a symlinked parent prints real paths"):
            lp, dp = self.corpus("p", ["z"], parent=self.tmp / "realparent")
            (self.tmp / "parentlink").symlink_to(self.tmp / "realparent", target_is_directory=True)
            r = javadeps("verify", lp, self.tmp / "parentlink" / "p")
            self.assertEqual((r.returncode, r.stdout, r.stderr),
                             (0, f"{self.tmp}/realparent/p/org.example__z__1.0.jar\n", ""))
        with self.subTest("a jar dir whose path holds the path separator"):
            lc, dc = self.corpus("c", ["w"], parent=self.tmp / "x:y")
            r = javadeps("verify", lc, dc)
            self.assertEqual((r.returncode, r.stdout), (1, ""))


class Digest(Tmp):

    def test_T18_digest_changes_when_anything_under_the_dir_changes(self):
        d = self.tmp / ".java-deps"
        (d / "a").mkdir(parents=True)
        (d / "b").mkdir()
        (d / "a" / "x.jar").write_bytes(b"one")
        (d / "b" / "y.jar").write_bytes(b"two")

        def digest():
            r = javadeps("digest", d)
            self.assertEqual((r.returncode, r.stderr), (0, ""))
            self.assertRegex(r.stdout, r"^[0-9a-f]{64}\n$")
            return r.stdout

        before = digest()
        self.assertEqual(digest(), before)
        changes = {
            "a byte of a file": lambda: (d / "a" / "x.jar").write_bytes(b"onf"),
            "a new empty file": lambda: (d / "a" / ".fetch-x.tmp").write_bytes(b""),
            "a new empty directory": lambda: (d / "a" / "sub").mkdir(),
            "a file renamed": lambda: (d / "b" / "y.jar").rename(d / "b" / "z.jar"),
            "a file moved between corpora": lambda: (d / "b" / "y.jar").rename(d / "a" / "y.jar"),
            "a file replaced by a symlink to the same bytes": lambda: (
                (self.tmp / "y.jar").write_bytes(b"two"), (d / "b" / "y.jar").unlink(),
                (d / "b" / "y.jar").symlink_to(self.tmp / "y.jar")),
        }
        for why, change in changes.items():
            with self.subTest(why):
                change()
                self.assertNotEqual(digest(), before)
                shutil.rmtree(d)
                (d / "a").mkdir(parents=True)
                (d / "b").mkdir()
                (d / "a" / "x.jar").write_bytes(b"one")
                (d / "b" / "y.jar").write_bytes(b"two")
                self.assertEqual(digest(), before)
        with self.subTest("a file holding a path string becomes a symlink to that string"):
            (d / "a" / "p.jar").write_bytes(b"../b/y.jar")
            with_file = digest()
            (d / "a" / "p.jar").unlink()
            (d / "a" / "p.jar").symlink_to("../b/y.jar")
            self.assertNotEqual(digest(), with_file)
            (d / "a" / "p.jar").unlink()
        for why, locked in (("an unreadable subdirectory", d / "a"), ("an unreadable DIR", d)):
            with self.subTest(why):
                locked.chmod(0)
                try:
                    r = javadeps("digest", d)
                finally:
                    locked.chmod(0o755)
                self.assertEqual((r.returncode, r.stdout), (1, ""))
                self.assertIn("error:", r.stderr)


MAKE_LOCK = ROOT / "tools/oracle/java/deps/make-lock.sh"

# A stub podman: logs its argv one per line, records whether the -v source was an
# empty directory when it started, and plays a container writing /out/<corpus>.lock.
STUB_PODMAN = r"""#!/bin/bash
printf '%s\n' "$@" > "$STUB_DIR/argv"
src=
prev=
for a in "$@"; do [ "$prev" = -v ] && src=${a%%:/out:rw}; prev=$a; done
[ -n "$src" ] && [ -d "$src" ] && [ -z "$(ls -A "$src")" ] && echo empty > "$STUB_DIR/fresh"
printf '%s\n' "$src" > "$STUB_DIR/src"
echo "container log line with an ESC: $(printf '\033')[2J"
case $STUB_MODE in
  good) cat "$STUB_DIR/good.lock" > "$src/remoting.lock" ;;
  symlink) ln -s "$STUB_DIR/secret" "$src/remoting.lock" ;;
  big) head -c 2097152 /dev/zero | tr '\0' 'a' > "$src/remoting.lock" ;;
  esc) printf 'org.example\tlib\t1.0\t-\thttps://repo1.maven.org/maven2/\t%s\nSECRET-\033]52;c;aGk=\007\t\n' "$(printf 'a%.0s' {1..64})" > "$src/remoting.lock" ;;
  fail) exit 3 ;;
esac
"""


class MakeLock(Tmp):

    def run_make_lock(self, mode, bash="bash"):
        stub = self.tmp / "stub"
        stub.mkdir(exist_ok=True)
        (stub / "podman").write_text(STUB_PODMAN)
        (stub / "podman").chmod(0o755)
        (stub / "secret").write_text("SECRET-token\n")
        (stub / "good.lock").write_text(line() + line(artifact="other", host=JENKINS))
        for f in ("argv", "fresh", "src"):
            (stub / f).unlink(missing_ok=True)
        locks = self.tmp / "locks"
        shutil.rmtree(locks, ignore_errors=True)
        locks.mkdir()
        scratch = self.tmp / "scratch"                                  # make-lock's TMPDIR
        scratch.mkdir(exist_ok=True)
        env = dict(os.environ, PATH=f"{stub}:{os.environ['PATH']}", STUB_DIR=str(stub), STUB_MODE=mode,
                   JAVA_LOCKS=str(locks), TMPDIR=str(scratch))
        r = subprocess.run([bash, str(MAKE_LOCK), "remoting"], env=env, capture_output=True, timeout=120)
        argv = (stub / "argv").read_text().splitlines() if (stub / "argv").exists() else []
        src = (stub / "src").read_text().strip() if (stub / "src").exists() else ""
        return r, argv, src, (stub / "fresh").exists(), sorted(locks.iterdir())

    def test_T38_make_lock_runs_one_pinned_container_and_checks_the_lock_before_reading_it(self):
        # every bash a caller may get: macOS's /bin/bash is 3.2, Homebrew's is 5.x
        bashes = dict.fromkeys(os.path.realpath(b) for b in ("/bin/bash", shutil.which("bash")) if b and os.path.exists(b))
        self.assertTrue(bashes)
        for bash in bashes:
            with self.subTest(bash=bash):
                self.check_make_lock(bash)

    def check_make_lock(self, bash):
        text = MAKE_LOCK.read_text()
        image = re.search(r"^IMAGE=(\S+)$", text, re.M).group(1)
        digest = re.search(r"^DIGEST=([0-9a-f]{64})$", text, re.M).group(1)
        r, argv, src, fresh, locks = self.run_make_lock("good", bash)
        self.assertEqual(r.returncode, 0, r.stderr.decode(errors="replace"))
        ref = f"{image}@sha256:{digest}"
        self.assertEqual(argv[:8], ["run", "--rm", "--pull=never", "--cap-drop=all",
                                    "--security-opt=no-new-privileges", "-v", f"{src}:/out:rw", ref])
        self.assertEqual(argv.count("-v"), 1)
        self.assertEqual([a for a in argv if a.startswith("-") and argv.index(a) < argv.index(ref)],
                         ["--rm", "--pull=never", "--cap-drop=all", "--security-opt=no-new-privileges", "-v"])
        for forbidden in ("--env-host", "--privileged", "--mount", "--volume", "-e", "--env", "--env-file",
                          "--network=host", "--userns=host", "--pid=host"):
            self.assertNotIn(forbidden, argv)
        self.assertFalse(any("SSH_AUTH_SOCK" in a for a in argv))
        self.assertTrue(fresh, "the -v source was not an empty directory when podman started")
        self.assertTrue(os.path.isabs(src))
        self.assertNotEqual(os.path.commonpath([os.path.realpath(src), str(ROOT)]), str(ROOT))
        self.assertFalse(os.path.exists(src), "the scratch directory outlived the intake")
        self.assertEqual([p.name for p in locks], ["remoting.lock"])
        self.assertEqual(locks[0].read_text(), line() + line(artifact="other", host=JENKINS))
        self.assertFalse(locks[0].is_symlink())
        self.assertNotIn(b"\x1b", r.stdout + r.stderr)          # container logs only through cat -v
        reasons = {"symlink": rb"remoting\.lock is not a regular file", "big": rb"remoting\.lock is over 1 MiB",
                   "esc": rb"remoting\.lock: line 2: ", "fail": rb"the container failed"}
        for mode, reason in reasons.items():
            with self.subTest(mode):
                r, argv, src, fresh, locks = self.run_make_lock(mode, bash)
                self.assertEqual(r.returncode, 1)
                self.assertRegex(r.stderr, reason)
                self.assertEqual(locks, [])
                out = r.stdout + r.stderr
                self.assertNotIn(b"SECRET", out)
                self.assertNotIn(b"\x1b", out)
                self.assertNotIn(b"\x07", out)
                self.assertFalse(os.path.exists(src))


if __name__ == "__main__":
    unittest.main()
