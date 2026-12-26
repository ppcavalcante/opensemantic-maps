"""
tools/phpdeps.py (php-map 03 `tools/phpdeps.py`, Test plan P50-P54, P77, P84; C34, C35, C60, C78).

No test but P54 touches the network: fetch runs against a local TLS server whose test CA is
passed as `context`, and whose address is both the API origin (`api`, which the lock's URLs
are derived from) and the codeload origin (`codeload`, the one host the API's 302 may name).
P54 is a measured row (C113): it runs `make php-deps` on the reviewed Cacti lock, and skips
with `PHP_MEASURE unset` unless PHP_MEASURE=1 (make php-measure).
"""
import contextlib, hashlib, http.server, io, os, pathlib, re, shutil, socket, ssl, stat, subprocess, sys, \
    tempfile, threading, time, unittest, unittest.mock, zipfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
PHPDEPS = ROOT / "tools/phpdeps.py"
PY = str(ROOT / ".venv/bin/python") if (ROOT / ".venv/bin/python").exists() else sys.executable
MAKE_ENV = {k: v for k, v in os.environ.items() if k not in ("MAKEFLAGS", "MFLAGS", "MAKELEVEL")}
sys.path.insert(0, str(ROOT / "tools"))

API = "https://api.github.com/"
REF = "31ad66abc0fc9e1a1f2d9bc6a42668d2fbbcd6dd"
SHA = "ab" * 32


def link(owner="doctrine", repo="lexer", ref=REF, api=API):
    return f"{api}repos/{owner}/{repo}/zipball/{ref}"


def line(name="doctrine/lexer", version="3.0.1", url=None, sha=SHA):
    return "\t".join((name, version, url or link(), sha)) + "\n"


def phpdeps(*args):
    return subprocess.run([PY, "-I", str(PHPDEPS), *map(str, args)], capture_output=True, text=True)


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

    def refused(self, text, n):
        r = phpdeps("check-lock", self.lock(text))
        self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr)
        self.assertRegex(r.stderr, rf"\bline {n}\b")
        return r

    def test_PHP_P50_check_lock_refuses_a_bad_line_naming_its_number(self):
        good = (line() + line("firebase/php-jwt", "v7.2.1", link("googleapis", "php-jwt", "0501f5729b9e2448516674aff07c7d1727869b8e"))
                + line("psr/http-message", "2.0", link("php-fig", "http-message", "402d35bcb92c70c026d1a6a9883f06b2ead23d71"))
                + line("paragonie/constant_time_encoding", "v3.1.3", link("paragonie", "constant_time_encoding", "d5b01a39b3415c2cd581d3bd3a3575c1ebbd8e77"))
                + line("egulias/email-validator", "4.0.4-beta.1", link("egulias", "EmailValidator", "d42c8731f0624ad6bdc8d3e5e9a4524f68801cfa")))
        r = phpdeps("check-lock", self.lock(good))
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))
        bad = {
            "spaces, not tabs": line().replace("\t", " "),
            "nikic/php-parser": line("nikic/php-parser"),
            "phpstan/extension-installer": line("phpstan/extension-installer"),
            "phpstan/phpstan": line("phpstan/phpstan"),
            "phpstan/php-8-stubs": line("phpstan/php-8-stubs"),
            "jetbrains/phpstorm-stubs": line("jetbrains/phpstorm-stubs"),
            "ondrejmirtes/better-reflection": line("ondrejmirtes/better-reflection"),
            "roave/better-reflection": line("roave/better-reflection"),
            "an http URL": line(url=link(api="http://api.github.com/")),
            "another host": line(url=link(api="https://codeload.github.com/")),
            "a short ref": line(url=link(ref=REF[:7])),
            "an upper-case ref": line(url=link(ref=REF.upper())),
            "a tag, not a ref": line(url=link(ref="3.0.1")),
            "a query on the URL": line(url=link() + "?x=1"),
            "a path after the ref": line(url=link() + "/x"),
            "a dot-dot repo": line(url=link(repo="..")),
            "an upper-case sha256": line(sha=SHA.upper()),
            "a short sha256": line(sha=SHA[:62]),
            "an upper-case name": line("Doctrine/lexer"),
            "a name with no vendor": line("lexer"),
            "a name with two slashes": line("a/b/c"),
            "a range, not a version": line(version="^3.0"),
            "a branch version": line(version="dev-main"),
            "five numbers": line(version="1.2.3.4.5"),
            "a name given twice": line("x/y", "1.0.1", link("x", "y")),
            "three fields": "\t".join(("a/b", "1.0.0", link())) + "\n",
            "blank line": "\n",
            "esc byte": line("a/b\x1b[2J"),
        }
        for why, text in bad.items():
            with self.subTest(why):
                r = self.refused(line("x/y", "1.0.0") + text, 2)
                self.assertNotIn("\x1b", r.stderr)
        with self.subTest("empty lock"):
            r = phpdeps("check-lock", self.lock(""))
            self.assertEqual(r.returncode, 2)
            self.assertIn("empty", r.stderr)
        with self.subTest("no final newline"):
            self.refused(line().rstrip("\n"), 1)


def zipball(members, top=f"doctrine-lexer-{REF[:7]}", ref=None):
    """a zip archive; members: {path under `top` (or as given when top is None): bytes, or a
    dict {"data": bytes, "mode": the st_mode put in external_attr, "method": ZIP_STORED or
    ZIP_DEFLATED, "flag_bits" and "central_method" for the central directory only}}. A directory entry for `top` comes first, as GitHub's zipballs have"""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        if top is not None:
            info = zipfile.ZipInfo(top + "/")
            info.external_attr = (stat.S_IFDIR | 0o755) << 16
            info.create_system = 3
            z.writestr(info, b"")
        for rel, spec in members.items():
            spec = spec if isinstance(spec, dict) else {"data": spec}
            info = zipfile.ZipInfo(rel if top is None else f"{top}/{rel}")
            info.create_system = 3
            info.external_attr = spec.get("mode", stat.S_IFREG | 0o644) << 16
            info.compress_type = spec.get("method", zipfile.ZIP_DEFLATED)
            z.writestr(info, spec.get("data", b""))
            # written into the central directory only, which is what infolist() reads
            info.flag_bits |= spec.get("flag_bits", 0)
            info.compress_type = spec.get("central_method", info.compress_type)
    return buf.getvalue()


# seconds past a deadline a refusal may take: tolerant of a machine at load 30 and more; every
# case it bounds would run 3 s or more past it without the deadline
MARGIN = 3.0
LEXER = {"composer.json": b'{"name": "doctrine/lexer"}\n', "src/Lexer.php": b"<?php\nclass Lexer {}\n"}


def openssl(*args, cwd):
    subprocess.run(["openssl", *args], cwd=cwd, check=True, capture_output=True)


class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True
    routes = {}          # path -> {"status", "headers", "body", "chunked", "stall"}
    seen = []            # (path, {header: value}) per request, in order

    def handle_error(self, request, client_address):
        pass             # a client that hangs up on a refused answer is the expected case


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        Server.seen.append((self.path, dict(self.headers.items())))
        r = Server.routes.get(self.path, {"status": 404})
        if "raw" in r:
            # bytes as written, then `drip` every `every` s, `times` times: one line sent slowly
            self.close_connection = True
            try:
                self.wfile.write(r["raw"])
                self.wfile.flush()
                for _ in range(r.get("times", 40)):
                    time.sleep(r.get("every", 0.4))
                    self.wfile.write(r.get("drip", b"a"))
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, ssl.SSLError, OSError):
                pass
            return
        body = r.get("body", b"")
        self.send_response(r["status"])
        for k, v in r.get("headers", {}).items():
            self.send_header(k, v)
        try:
            if r.get("chunked"):
                self.send_header("Transfer-Encoding", "chunked")
                self.end_headers()
                k = r.get("parts", 2)                # the body in k chunks, `stall` s apart
                step = -(-len(body) // k)
                for i, part in enumerate(body[j:j + step] for j in range(0, len(body), step)):
                    if i and r.get("stall"):
                        time.sleep(r["stall"])
                    if part:
                        self.wfile.write(b"%x\r\n" % len(part) + part + b"\r\n")
                        self.wfile.flush()
                self.wfile.write(b"0\r\n\r\n")
            else:
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, ssl.SSLError, OSError):
            pass

    def log_message(self, *args):
        pass


class Fetch(Tmp):
    """a local TLS server with a test CA as both GitHub hosts (03 `fetch` seam)"""

    @classmethod
    def setUpClass(cls):
        cls._pki = tempfile.TemporaryDirectory()
        d = cls._pki.name
        openssl("req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", "ca.key", "-out", "ca.pem",
                "-days", "2", "-subj", "/CN=phpdeps test CA",
                "-addext", "basicConstraints=critical,CA:TRUE", "-addext", "keyUsage=critical,keyCertSign,cRLSign",
                "-addext", "subjectKeyIdentifier=hash", cwd=d)
        pathlib.Path(d, "ext").write_text(
            "subjectAltName=IP:127.0.0.1,DNS:localhost\nbasicConstraints=CA:FALSE\n"
            "keyUsage=digitalSignature,keyEncipherment\n"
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
        cls.port = cls.server.server_address[1]
        cls.origin = f"https://127.0.0.1:{cls.port}"
        cls.context = ssl.create_default_context(cafile=os.path.join(d, "ca.pem"))

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls._pki.cleanup()

    def serve(self, packages, location=None, codeload=None, sha=None):
        """route each (name, owner, repo, ref, body) as GitHub does: the API path answers 302 to
        codeload's path, which answers a chunked 200; `location(owner, repo, ref)` replaces the
        Location, `codeload` the codeload route -> a lock naming them"""
        Server.routes, Server.seen = {}, []
        text = ""
        for name, owner, repo, ref, body in packages:
            api = f"/repos/{owner}/{repo}/zipball/{ref}"
            cl = f"/{owner}/{repo}/legacy.zip/{ref}"
            loc = location(owner, repo, ref) if location else self.origin + cl
            Server.routes[api] = {"status": 302, "headers": {"Location": loc}}
            Server.routes[cl] = dict(codeload or {"status": 200, "chunked": True}, body=body)
            text += line(name, "1.0.0", link(owner, repo, ref, self.origin + "/"), sha or hashlib.sha256(body).hexdigest())
        return self.lock(text)

    def fetch(self, lock, **kw):
        """phpdeps.fetch into DIR = <tmp>/deps -> (status, stderr)"""
        import phpdeps
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rc = phpdeps.fetch(lock, self.tmp / "deps", api=self.origin + "/", codeload=self.origin,
                               context=self.context, **kw)
        return rc, err.getvalue()

    def tree(self):
        """every path under <tmp> except the lock files, relative, sorted, with each file's bytes"""
        return sorted((str(p.relative_to(self.tmp)), p.read_bytes() if p.is_file() else None)
                      for p in self.tmp.rglob("*") if p.suffix != ".lock")

    def good(self):
        """a first, clean fetch of doctrine/lexer -> its lock"""
        lock = self.serve([("doctrine/lexer", "doctrine", "lexer", REF, zipball(LEXER))])
        rc, err = self.fetch(lock)
        self.assertEqual(rc, 0, err)
        return lock

    def test_PHP_P51_one_302_to_codeload_then_a_chunked_200_is_fetched_and_nothing_else(self):
        import phpdeps
        home = self.tmp / "home"
        home.mkdir()
        (home / ".netrc").write_text(f"machine 127.0.0.1 login u password p\n")
        with unittest.mock.patch.dict(os.environ, {"HOME": str(home)}):
            self.good()
        pkg = self.tmp / "deps/pkgs/doctrine/lexer"
        self.assertEqual((pkg / "src/Lexer.php").read_bytes(), b"<?php\nclass Lexer {}\n")
        self.assertEqual(stat.S_IMODE((pkg / "src/Lexer.php").stat().st_mode), 0o644)
        self.assertEqual(sorted(p.name for p in (self.tmp / "deps").iterdir()), [".manifest", "pkgs"])
        # two requests, both with phpdeps' User-Agent and never a credential
        self.assertEqual([p for p, _ in Server.seen], [f"/repos/doctrine/lexer/zipball/{REF}",
                                                       f"/doctrine/lexer/legacy.zip/{REF}"])
        for _, headers in Server.seen:
            self.assertEqual(headers.get("User-Agent"), "phpdeps")
            self.assertEqual([k for k in headers if k.lower() in ("authorization", "cookie")], [])
        before = self.tree()
        body = zipball(LEXER)
        cases = {
            "a 302 to another host": dict(location=lambda o, r, f: f"https://localhost:{self.port}/{o}/{r}/legacy.zip/{f}"),
            "two 302s": dict(codeload={"status": 302, "headers": {"Location": f"{self.origin}/elsewhere"}}),
            "a 301 from the API": None,
            "a 200 from the API": None,
            "a body over the cap": dict(cap=True),
            "a sha256 that differs": dict(sha="0" * 64),
            "a 404 from codeload": dict(codeload={"status": 404}),
        }
        for why, kw in cases.items():
            with self.subTest(why):
                kw = dict(kw or {})
                cap = kw.pop("cap", False)
                lock = self.serve([("doctrine/lexer", "doctrine", "lexer", REF, body)], **kw)
                api = f"/repos/doctrine/lexer/zipball/{REF}"
                if why == "a 301 from the API":
                    Server.routes[api]["status"] = 301
                if why == "a 200 from the API":
                    Server.routes[api] = {"status": 200, "body": body}
                # a different lock line (another version), so the kept tree no longer verifies
                lock.write_text(lock.read_text().replace("\t1.0.0\t", "\t1.0.1\t"))
                with unittest.mock.patch.object(phpdeps, "MAX_BODY", 100 if cap else phpdeps.MAX_BODY):
                    rc, err = self.fetch(lock)
                self.assertEqual(rc, 1, err)
                self.assertRegex(err, r"line 1: ")
                self.assertEqual(self.tree(), before)
                if why == "a 302 to another host":
                    self.assertEqual(len(Server.seen), 1, Server.seen)       # codeload never asked

    def test_PHP_P52_unsafe_zip_entries_are_refused_and_a_clean_zip_is_written_0644(self):
        import phpdeps
        top = f"doctrine-lexer-{REF[:7]}"
        ok = dict(LEXER)
        bomb = {"data": b"\0" * (2 << 20)}
        cases = {
            "a ../ path": zipball(dict(ok, **{"../x.php": b"x"})),
            "an absolute path": zipball({**{f"{top}/{k}": v for k, v in ok.items()}, "/x.php": b"x"}, top=None),
            "a backslash": zipball(dict(ok, **{"a\\b.php": b"x"})),
            "a symlink entry": zipball(dict(ok, **{"l.php": {"data": b"/etc/passwd", "mode": stat.S_IFLNK | 0o777}})),
            "a device entry": zipball(dict(ok, **{"d": {"data": b"", "mode": stat.S_IFCHR | 0o644}})),
            "A.php beside a.php": zipball(dict(ok, **{"A.php": b"1", "a.php": b"2"})),
            "one name in NFC and NFD": zipball(dict(ok, **{"é.php": b"1", "é.php": b"2"})),
            "a file and a directory of one name": zipball(dict(ok, **{"src": b"1"})),
            "a right-to-left override": zipball(dict(ok, **{"a‮.php": b"1"})),
            "an entry over the per-file cap": ("MAX_FILE", 10, zipball(dict(ok, **{"big.php": b"x" * 11}))),
            "entries over the total cap": ("MAX_TOTAL", 40, zipball(dict(ok, **{"a1.php": b"x" * 30}))),
            "a ratio bomb": zipball(dict(ok, **{"zeros.bin": bomb})),
            "a wrong top directory": zipball(ok, top="doctrine-lexer-0000000"),
            "two top directories": zipball({f"{top}/a.php": b"1", "other/b.php": b"2"}, top=None),
            "a file beside the top directory": zipball({f"{top}/a.php": b"1", "b.php": b"2"}, top=None),
            "an encrypted entry": zipball(dict(ok, **{"e.php": {"data": b"x", "flag_bits": 0x1}})),
            "an unsupported compression method": zipball(dict(ok, **{"m.php": {"data": b"x", "method": zipfile.ZIP_STORED,
                                                                               "central_method": 9}})),
        }
        # the refusal's own reason, where a case- and NFC-insensitive volume (APFS) would also
        # refuse the write, with another message, if the check were gone
        reasons = {
            "A.php beside a.php": "two entry paths equal after NFC and case-folding",
            "one name in NFC and NFD": "two entry paths equal after NFC and case-folding",
            "a file and a directory of one name": "a file and a directory equal after NFC and case-folding",
            "an encrypted entry": "an encrypted entry",
            "an unsupported compression method": "an entry with an unsupported compression method",
        }
        for why, body in cases.items():
            with self.subTest(why):
                cap, value = None, None
                if isinstance(body, tuple):
                    cap, value, body = body
                shutil.rmtree(self.tmp / "deps", ignore_errors=True)
                self.good()                        # each case starts from one clean tree
                before = self.tree()
                lock = self.serve([("doctrine/lexer", "doctrine", "lexer", REF, body)])
                lock.write_text(lock.read_text().replace("\t1.0.0\t", "\t1.0.1\t"))
                with contextlib.ExitStack() as s:
                    if cap:
                        s.enter_context(unittest.mock.patch.object(phpdeps, cap, value))
                    rc, err = self.fetch(lock)
                self.assertEqual(rc, 1, err)
                self.assertRegex(err, r"line 1: doctrine/lexer@1\.0\.1: ")
                if why in reasons:
                    self.assertIn(reasons[why], err)
                self.assertEqual(self.tree(), before)
        with self.subTest("a clean zip, an exec bit in it"):
            body = zipball(dict(ok, **{"bin/run": {"data": b"#!/bin/sh\n", "mode": stat.S_IFREG | 0o755},
                                       "big.txt": {"data": b"ab" * 4096, "method": zipfile.ZIP_STORED}}))
            lock = self.serve([("doctrine/lexer", "doctrine", "lexer", REF, body)])
            rc, err = self.fetch(lock)
            self.assertEqual(rc, 0, err)
            pkg = self.tmp / "deps/pkgs/doctrine/lexer"
            modes = {str(p.relative_to(pkg)): stat.S_IMODE(p.stat().st_mode) for p in pkg.rglob("*") if p.is_file()}
            self.assertEqual(modes, {"bin/run": 0o644, "big.txt": 0o644, "composer.json": 0o644, "src/Lexer.php": 0o644})
            self.assertEqual((pkg / "big.txt").read_bytes(), b"ab" * 4096)


    def test_PHP_P53_fetch_keeps_a_tree_that_verifies_without_a_request(self):
        lock = self.good()
        before = self.tree()
        Server.routes, Server.seen = {}, []
        rc, err = self.fetch(lock)
        self.assertEqual((rc, err), (0, ""))
        self.assertEqual(Server.seen, [])
        self.assertEqual(self.tree(), before)

    def test_PHP_P84_a_location_with_userinfo_a_port_or_http_and_a_stalled_body_are_refused(self):
        body = zipball(LEXER)
        P = self.port
        cases = {
            "userinfo": dict(location=lambda o, r, f: f"https://u:p@127.0.0.1:{P}/{o}/{r}/legacy.zip/{f}"),
            "a user alone": dict(location=lambda o, r, f: f"https://u@127.0.0.1:{P}/{o}/{r}/legacy.zip/{f}"),
            "another port": dict(location=lambda o, r, f: f"https://127.0.0.1:{P + 1 if P < 65535 else P - 1}/{o}/{r}/legacy.zip/{f}"),
            "no port": dict(location=lambda o, r, f: f"https://127.0.0.1/{o}/{r}/legacy.zip/{f}"),
            "http": dict(location=lambda o, r, f: f"http://127.0.0.1:{P}/{o}/{r}/legacy.zip/{f}"),
            "a relative Location": dict(location=lambda o, r, f: f"/{o}/{r}/legacy.zip/{f}"),
            "no Location": dict(location=lambda o, r, f: ""),
            "a stalled chunked body": dict(codeload={"status": 200, "chunked": True, "stall": 12}, deadline=1),
            # each chunk inside the socket timeout, the whole past the deadline (13.5 s): the
            # deadline holds across reads
            "a trickled chunked body": dict(codeload={"status": 200, "chunked": True, "stall": 1.5, "parts": 10},
                                            deadline=2),
        }
        for why, kw in cases.items():
            with self.subTest(why):
                shutil.rmtree(self.tmp / "deps", ignore_errors=True)
                self.good()
                before = self.tree()
                kw = dict(kw)
                deadline = kw.pop("deadline", None)
                lock = self.serve([("doctrine/lexer", "doctrine", "lexer", REF, body)], **kw)
                lock.write_text(lock.read_text().replace("\t1.0.0\t", "\t1.0.1\t"))
                t0 = time.monotonic()
                rc, err = self.fetch(lock, **({"deadline": deadline} if deadline else {}))
                self.assertEqual(rc, 1, err)
                self.assertRegex(err, r"line 1: doctrine/lexer@1\.0\.1: ")
                self.assertEqual(self.tree(), before)
                if deadline:
                    self.assertLess(time.monotonic() - t0, deadline + MARGIN)
                else:
                    self.assertEqual(len(Server.seen), 1, Server.seen)      # codeload never asked

    def test_PHP_P84_a_header_or_chunk_size_line_sent_slowly_ends_at_the_deadline(self):
        """C78 (1): one readline over many recvs, each inside the socket timeout, is cut by the
        package's wall-clock deadline (the server drips one byte every 0.4 s for 16 s)"""
        body = zipball(LEXER)
        cases = {
            "a 302 header line": "api",
            "a 200 header line": "codeload",
            "a chunk-size line": "chunk",
        }
        for why, where in cases.items():
            with self.subTest(why):
                shutil.rmtree(self.tmp / "deps", ignore_errors=True)
                self.good()
                before = self.tree()
                lock = self.serve([("doctrine/lexer", "doctrine", "lexer", REF, body)])
                api, cl = f"/repos/doctrine/lexer/zipball/{REF}", f"/doctrine/lexer/legacy.zip/{REF}"
                if where == "api":
                    Server.routes[api] = {"raw": b"HTTP/1.1 302 Found\r\nX-Slow: "}
                elif where == "codeload":
                    Server.routes[cl] = {"raw": b"HTTP/1.1 200 OK\r\nX-Slow: "}
                else:
                    Server.routes[cl] = {"raw": b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n1;"}
                lock.write_text(lock.read_text().replace("\t1.0.0\t", "\t1.0.1\t"))
                t0 = time.monotonic()
                rc, err = self.fetch(lock, deadline=2)
                took = time.monotonic() - t0
                self.assertEqual(rc, 1, err)
                self.assertRegex(err, r"line 1: doctrine/lexer@1\.0\.1: ")
                self.assertLess(took, 2 + MARGIN)
                self.assertEqual(self.tree(), before)

    def test_PHP_P84_the_production_location_check_takes_codeloads_exact_origin_only(self):
        import phpdeps
        good = f"https://codeload.github.com/doctrine/lexer/legacy.zip/{REF}"
        self.assertEqual(phpdeps.codeload_location(good), good)
        for bad in (f"https://codeload.github.com:443/x", "https://u@codeload.github.com/x",
                    "https://u:p@codeload.github.com/x", "http://codeload.github.com/x",
                    "https://codeload.github.com.example.org/x", "https://example.org/codeload.github.com/x",
                    "https://example.org\\@codeload.github.com/x", "https://codeload.github.com:x/x",
                    "https://codeload.github.com/a b", "https://CODELOAD.github.com/x",
                    "https://codeload.github.com", ""):
            with self.subTest(bad):
                with self.assertRaises(phpdeps.FetchError):
                    phpdeps.codeload_location(bad)

class VerifyDigest(Tmp):
    """a tree as fetch leaves it, made by hand with the module's own manifest writer"""

    def tree(self):
        import phpdeps
        lock = self.lock(line())
        d = self.tmp / "deps"
        for rel, data in LEXER.items():
            (d / "pkgs/doctrine/lexer" / rel).parent.mkdir(parents=True, exist_ok=True)
            (d / "pkgs/doctrine/lexer" / rel).write_bytes(data)
            (d / "pkgs/doctrine/lexer" / rel).chmod(0o644)
        phpdeps._write_manifest(str(d), phpdeps.parse_lock(str(lock)))
        return lock, d

    def test_PHP_P53_verify_refuses_a_changed_extra_or_executable_file_and_digest_moves_each_time(self):
        lock, d = self.tree()
        r = phpdeps("verify", lock, d)
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))
        r = phpdeps("digest", d)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertRegex(r.stdout, r"^[0-9a-f]{64}\n$")
        clean = r.stdout
        f = d / "pkgs/doctrine/lexer/src/Lexer.php"
        changes = {
            "one byte changed": lambda: f.write_bytes(b"<?php\nclass Lexer {}\r"),
            "an extra file": lambda: (d / "pkgs/doctrine/lexer/src/Extra.php").write_bytes(b"<?php\n"),
            "an exec bit": lambda: f.chmod(0o755),
            "a file removed": lambda: f.unlink(),
            "a symlink for a file": lambda: (f.unlink(), f.symlink_to(d / "pkgs/doctrine/lexer/composer.json")),
            "an extra top-level entry": lambda: (d / "x").write_bytes(b""),
            "a package the lock lacks": lambda: ((d / "pkgs/a/b").mkdir(parents=True), (d / "pkgs/a/b/c.php").write_bytes(b"")),
        }
        for why, change in changes.items():
            with self.subTest(why):
                shutil.rmtree(d)
                lock, d = self.tree()
                change()
                r = phpdeps("verify", lock, d)
                self.assertEqual((r.returncode, r.stdout), (1, ""), r.stderr)
                self.assertRegex(r.stderr, r"^error: ")
                r = phpdeps("digest", d)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertNotEqual(r.stdout, clean)
        with self.subTest("a lock whose sha256 differs from the manifest's"):
            shutil.rmtree(d)
            lock, d = self.tree()
            lock.write_text(line(sha="cd" * 32))
            r = phpdeps("verify", lock, d)
            self.assertEqual(r.returncode, 1, r.stderr)
        for what in ("pkgs", ".manifest"):
            with self.subTest(f"a symlinked DIR/{what}"):
                shutil.rmtree(d)
                lock, d = self.tree()
                elsewhere = self.tmp / f"elsewhere-{what.strip('.')}"
                shutil.rmtree(elsewhere, ignore_errors=True)
                (d / what).rename(elsewhere)
                (d / what).symlink_to(elsewhere, target_is_directory=what == "pkgs")
                r = phpdeps("verify", lock, d)
                self.assertEqual((r.returncode, r.stdout), (1, ""), r.stderr)
                self.assertRegex(r.stderr, r"^error: ")
        with self.subTest("a symlinked DIR"):
            shutil.rmtree(d)
            lock, d = self.tree()
            (self.tmp / "link").symlink_to(d)
            self.assertEqual(phpdeps("verify", lock, self.tmp / "link").returncode, 1)
            self.assertEqual(phpdeps("digest", self.tmp / "link").returncode, 1)

    def test_PHP_P53_digest_skip_leaves_out_one_top_level_entry(self):
        lock, d = self.tree()
        full = phpdeps("digest", d).stdout
        skipped = phpdeps("digest", d, "--skip", "pkgs").stdout
        self.assertNotEqual(full, skipped)
        (d / "pkgs/doctrine/lexer/new.php").write_bytes(b"x")
        self.assertEqual(phpdeps("digest", d, "--skip", "pkgs").stdout, skipped)
        self.assertNotEqual(phpdeps("digest", d).stdout, full)
        (d / ".manifest").write_text("changed\n")
        self.assertNotEqual(phpdeps("digest", d, "--skip", "pkgs").stdout, skipped)
        for bad in ("a/b", "..", ".", ""):
            with self.subTest(bad):
                self.assertNotEqual(phpdeps("digest", d, "--skip", bad).returncode, 0)



class Ignored(unittest.TestCase):

    def test_PHP_P77_the_deps_and_tool_trees_are_gitignored(self):
        r = subprocess.run(["git", "-C", str(ROOT), "check-ignore", ".php-deps/x", ".php-tool/phpstan.phar"],
                           capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout), (0, ".php-deps/x\n.php-tool/phpstan.phar\n"), r.stderr)


class MeasuredLock(unittest.TestCase):
    """php-map P54 (C113): a measured row, `make php-deps` on the reviewed Cacti lock (network)"""

    @unittest.skipUnless(os.environ.get("PHP_MEASURE") == "1", "PHP_MEASURE unset")
    def test_PHP_P54_make_php_deps_verifies_cactis_62_packages(self):
        lock = ROOT / "tools/oracle/php/deps/cacti.lock"
        import phpdeps as module      # the name `phpdeps` is this file's CLI helper
        self.assertEqual(len(module.parse_lock(str(lock))), 62)
        r = subprocess.run(["make", "-C", str(ROOT), "php-deps"], env=MAKE_ENV, capture_output=True, text=True,
                           timeout=3600)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("cacti: 62 packages verified\n", r.stdout)
        r = phpdeps("verify", lock, ROOT / ".php-deps/cacti")
        self.assertEqual((r.returncode, r.stderr), (0, ""))

if __name__ == "__main__":
    unittest.main()
