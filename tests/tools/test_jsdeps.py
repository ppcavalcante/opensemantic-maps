"""
tools/jsdeps.py (js-map T30-T33, T55, T57, T60a) and
tools/oracle/javascript/deps/make-lock.py (T34, T35, T54, T72).

No test touches the network: fetch runs against a local TLS server whose test
CA is passed as `context` and whose address is the `registry` (03 `fetch`
seam), and make-lock.py's npm-resolve runs against a recording stub in place of
npm. Nothing is written under the repository's tools/oracle/javascript/deps/.
"""
import base64, contextlib, hashlib, http.server, io, json, os, pathlib, re, shutil, ssl, stat, subprocess, sys, tarfile, tempfile, threading, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
JSDEPS = ROOT / "tools/jsdeps.py"
MAKE_LOCK = ROOT / "tools/oracle/javascript/deps/make-lock.py"
PY = str(ROOT / ".venv/bin/python") if (ROOT / ".venv/bin/python").exists() else sys.executable
sys.path.insert(0, str(ROOT / "tools"))

REGISTRY = "https://registry.npmjs.org/"
INTEGRITY = "sha512-" + base64.b64encode(b"\1" * 64).decode()


def url(name, version, registry=REGISTRY):
    return f"{registry}{name}/-/{name.rsplit('/', 1)[-1]}-{version}.tgz"


def line(name="ms", version="2.1.3", link=None, integrity=INTEGRITY):
    return "\t".join((name, version, link or url(name, version), integrity)) + "\n"


def jsdeps(*args):
    return subprocess.run([PY, str(JSDEPS), *map(str, args)], capture_output=True, text=True)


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

    def assertRefused(self, text, n):
        r = jsdeps("check-lock", self.lock(text))
        self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr)
        self.assertRegex(r.stderr, rf"\bline {n}\b")
        return r

    def test_JS_T30_check_lock_refuses_a_bad_line_naming_it(self):
        # an npm name from before 2017 may hold upper-case letters (verdaccio's proxy needs JSONStream)
        good = line() + line("@types/cors", "2.8.19") + line("debug", "4.4.3-beta.1") + line("JSONStream", "1.3.5")
        r = jsdeps("check-lock", self.lock(good))
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))
        bad = {
            "git URL": line(link="git+https://github.com/vercel/ms.git"),
            "http URL": line(link="http://registry.npmjs.org/ms/-/ms-2.1.3.tgz"),
            "sha1 integrity": line(integrity="sha1-" + base64.b64encode(b"\1" * 20).decode()),
            "short sha512": line(integrity="sha512-" + base64.b64encode(b"\1" * 63).decode()),
            "@types/node": line("@types/node", "26.6.4"),
            "typescript": line("typescript", "6.0.3"),
            "a tool package alias": line("types-node-22", "22.20.5"),
            "upper-case scope": line("@Types/x", "1.0.0"),
            "a name equal to an earlier one but for case": line("jsonstream", "1.3.5"),
            "dot-dot name": line("..", "1.0.0"),
            "path in name": line("a/b", "1.0.0"),
            "range, not a version": line("ms", "^2.1.3"),
            "leading zero": line("ms", "02.1.3"),
            "three fields": "\t".join(("ms", "2.1.3", url("ms", "2.1.3"))) + "\n",
            "blank line": "\n",
            "esc byte": line("a\x1b[2Jb", "1.0.0"),
        }
        for why, text in bad.items():
            with self.subTest(why):
                r = self.assertRefused(line("JSONStream", "1.3.5") + text, 2)
                self.assertNotIn("\x1b", r.stderr)
        with self.subTest("empty lock"):
            r = jsdeps("check-lock", self.lock(""))
            self.assertEqual(r.returncode, 2)
            self.assertIn("empty", r.stderr)
        with self.subTest("no final newline"):
            self.assertRefused(line().rstrip("\n"), 1)


# express-map C14, C40: the pinned Express typing closure, the names no corpus lock may hold
CLOSURE = {"@types/express", "@types/express-serve-static-core", "@types/serve-static", "@types/send",
           "@types/qs", "@types/range-parser", "@types/body-parser", "@types/connect", "@types/mime",
           "@types/http-errors"}


class ExpressClosure(Tmp):
    """express-map slice 1: the closure and the tool package's alias names in locks (C14, C48, C59)"""

    def test_EX_E40_closure_and_alias_names_refused_in_locks_naming_them(self):
        import jsdeps as jd
        self.assertEqual(set(jd.PINNED_CLOSURE), CLOSURE)
        aliases = set(json.loads((ROOT / "tools/oracle/javascript/package.json").read_text())["dependencies"])
        self.assertIn("types-express5-express", aliases)
        for name in sorted(CLOSURE | aliases):
            with self.subTest(name):
                r = jsdeps("check-lock", self.lock(line() + line(name, "5.0.6")))
                self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr)
                self.assertRegex(r.stderr, rf"\bline 2\b")
                self.assertIn(name, r.stderr)
                with self.assertRaises(jd.LockError):
                    jd.parse_lock(str(self.tmp / "c.lock"))

    @unittest.skipUnless((ROOT / "corpus/verdaccio/pnpm-lock.yaml").is_file(), "needs corpus/verdaccio")
    def test_EX_E41_make_lock_drops_the_closure_from_verdaccios_lock_and_keeps_every_other_line(self):
        # C61 (b): the reference is the js-map slice-3 reviewed blob, minus the closure's lines
        blob = subprocess.run(["git", "-C", str(ROOT), "show",
                               "12a76d6686fd43876b3022299e2c3de13d711f89:tools/oracle/javascript/deps/verdaccio.lock"],
                              capture_output=True, text=True, check=True).stdout
        lines = blob.splitlines(keepends=True)
        closure = [l.split("\t")[:2] for l in lines if l.split("\t")[0] in CLOSURE]
        self.assertEqual(len(closure), 9)
        r = make_lock("pnpm", ROOT / "corpus/verdaccio/pnpm-lock.yaml", "--scope", "packages/*")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, "".join(l for l in lines if l.split("\t")[0] not in CLOSURE))
        for name, version in closure:
            self.assertIn(f"dropped (C14) {name} {version}\n", r.stderr)
        self.assertEqual(r.stderr.count("dropped (C14) "), 9)
        # the committed lock is that output
        self.assertEqual((ROOT / "tools/oracle/javascript/deps/verdaccio.lock").read_text(), r.stdout)


def tgz(members, top="package"):
    """a gzipped tarball; members: {path under `top` (or absolute when top is None):
    bytes, or a TarInfo-shaping dict {"type": ..., "linkname": ..., "mode": ..., "data": ...}}"""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as t:
        for rel, spec in members.items():
            spec = spec if isinstance(spec, dict) else {"data": spec}
            info = tarfile.TarInfo(rel if top is None else f"{top}/{rel}")
            info.type = spec.get("type", tarfile.REGTYPE)
            info.mode = spec.get("mode", 0o644)
            info.linkname = spec.get("linkname", "")
            data = spec.get("data", b"")
            info.size = spec.get("size", len(data)) if info.type == tarfile.REGTYPE else 0
            t.addfile(info, io.BytesIO(data) if info.type == tarfile.REGTYPE else None)
    return buf.getvalue()


def pkg(name="ms", version="2.1.3", extra=None, top="package", **json_extra):
    """a package tarball with a package.json naming name@version"""
    members = {"package.json": json.dumps({"name": name, "version": version, **json_extra}).encode(),
               "index.js": b"module.exports = 1;\n"}
    members.update(extra or {})
    return tgz(members, top)


def sri(body):
    return "sha512-" + base64.b64encode(hashlib.sha512(body).digest()).decode()


def openssl(*args, cwd):
    subprocess.run(["openssl", *args], cwd=cwd, check=True, capture_output=True)


class Server(http.server.ThreadingHTTPServer):
    daemon_threads = True
    routes = {}                       # path -> (status, headers, body bytes)


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        status, headers, body = self.server.routes.get(self.path, (404, {}, b""))
        self.send_response(status)
        for k, v in headers.items():
            self.send_header(k, v)
        if "Content-Length" not in headers:
            self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, ssl.SSLError):
            pass

    def log_message(self, *args):
        pass


class Fetch(Tmp):
    """a local TLS server with a test CA as the registry (03 `fetch` seam)"""

    @classmethod
    def setUpClass(cls):
        cls._pki = tempfile.TemporaryDirectory()
        d = cls._pki.name
        openssl("req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", "ca.key", "-out", "ca.pem",
                "-days", "2", "-subj", "/CN=jsdeps test CA",
                "-addext", "basicConstraints=critical,CA:TRUE", "-addext", "keyUsage=critical,keyCertSign,cRLSign",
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
        cls.registry = f"https://127.0.0.1:{cls.server.server_address[1]}/"
        cls.context = ssl.create_default_context(cafile=os.path.join(d, "ca.pem"))

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls._pki.cleanup()

    def serve(self, packages, integrity=None, status=200, headers=None):
        """route each (name, version, body) to its derived path; -> a lock naming them"""
        Server.routes = {}
        text = ""
        for name, version, body in packages:
            link = url(name, version, self.registry)
            Server.routes[urllib_path(link)] = (status, headers or {}, body)
            text += line(name, version, link, integrity or sri(body))
        return self.lock(text)

    def fetch(self, lock, seed=None):
        """jsdeps.fetch into DIR = <tmp>/deps, first given to `seed` -> (status, stderr)"""
        import jsdeps
        d = self.tmp / "deps"
        if seed:
            d.mkdir(exist_ok=True)
            seed(d)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rc = jsdeps.fetch(lock, d, registry=self.registry, context=self.context)
        return rc, err.getvalue()

    def tree(self):
        """every path under <tmp> except the lock files, relative, sorted"""
        return sorted(str(p.relative_to(self.tmp)) for p in self.tmp.rglob("*") if p.suffix != ".lock")

    def test_JS_T31_fetch_checks_the_sha512_and_renames_nothing_on_failure(self):
        body = pkg()
        rc, err = self.fetch(self.serve([("ms", "2.1.3", body)]))
        self.assertEqual(rc, 0, err)
        nm = self.tmp / "deps/node_modules/ms"
        self.assertEqual(json.loads((nm / "package.json").read_text())["version"], "2.1.3")
        self.assertEqual((nm / "index.js").read_bytes(), b"module.exports = 1;\n")
        before = self.tree()
        # a second lock whose integrity does not match the body: exit 1, the deps dir as it was
        rc, err = self.fetch(self.serve([("ms", "2.1.3", body), ("debug", "4.4.3", pkg("debug", "4.4.3"))],
                                        integrity=INTEGRITY))
        self.assertEqual(rc, 1)
        self.assertRegex(err, r"line 1: .*sha512")
        self.assertEqual(self.tree(), before)
        # a fresh dir: nothing left behind at all
        shutil.rmtree(self.tmp / "deps")
        rc, err = self.fetch(self.serve([("ms", "2.1.3", body)], integrity=INTEGRITY))
        self.assertEqual((rc, self.tree()), (1, []))
        with self.subTest("a swap that fails (a read-only DIR cannot be moved aside): exit 1, DIR as it was"):
            self.assertEqual(self.fetch(self.serve([("ms", "2.1.3", body)]))[0], 0)
            d = self.tmp / "deps"
            before = self.tree()
            os.chmod(d, 0o555)
            try:
                rc, err = self.fetch(self.serve([("ms", "2.1.3", body), ("debug", "4.4.3", pkg("debug", "4.4.3"))]))
            finally:
                os.chmod(d, 0o755)
            self.assertEqual(rc, 1, err)
            self.assertRegex(err, r"^error: .*(replace|swap)")
            self.assertNotIn("Traceback", err)
            self.assertEqual(self.tree(), before)


    def assertRefusedTarball(self, body, reason, name="ms", version="2.1.3"):
        """fetch of one line serving `body` exits 1 naming `reason`; nothing is left
        under <tmp> but the lock, and nothing outside it was written"""
        rc, err = self.fetch(self.serve([(name, version, body)]))
        self.assertEqual(rc, 1, err)
        self.assertRegex(err, rf"line 1: .*{reason}")
        self.assertEqual(self.tree(), [])
        self.assertFalse((self.tmp.parent / "x").exists())

    def test_JS_T32_extraction_refuses_escapes_links_and_oversize_and_strips_one_top(self):
        bad = {
            "dot-dot member": (pkg(extra={"../../x": b"x"}), r"\.\."),
            "absolute member": (tgz({"/tmp/x": b"x"}, top=None) , r"absolute"),
            "symlink": (pkg(extra={"link": {"type": tarfile.SYMTYPE, "linkname": "index.js"}}), r"link"),
            "hard link": (pkg(extra={"hard": {"type": tarfile.LNKTYPE, "linkname": "package/index.js"}}), r"link"),
            "device": (pkg(extra={"dev": {"type": tarfile.CHRTYPE}}), r"not a regular file"),
            "oversized member": (pkg(extra={"big": b"\0" * ((32 << 20) + 1)}), r"over"),
            "two top-level directories": (tgz({"package/package.json": b"{}", "other/x.js": b""}, top=None),
                                          r"top-level"),
            "a member beside the top directory": (tgz({"package/package.json": b"{}", "x.js": b""}, top=None),
                                                  r"top-level"),
        }
        for why, (body, reason) in bad.items():
            with self.subTest(why):
                self.assertRefusedTarball(body, reason)
        with self.subTest("one path given twice with different bytes"):
            self.assertRefusedTarball(pkg(extra={"dist/i.js": b"a", "./dist/i.js": b"b"}), r"twice")
        with self.subTest("one path given twice with the same bytes (agent-base 7.1.4 has package/./dist/index.js)"):
            rc, err = self.fetch(self.serve([("ms", "2.1.3", pkg(extra={"dist/i.js": b"a", "./dist/i.js": b"a"}))]))
            self.assertEqual(rc, 0, err)
            self.assertEqual((self.tmp / "deps/node_modules/ms/dist/i.js").read_bytes(), b"a")
            shutil.rmtree(self.tmp / "deps")
        with self.subTest("a tarball rooted at cors/ (as @types/cors) extracts to @types/cors"):
            body = pkg("@types/cors", "2.8.19", top="cors", extra={"index.d.ts": b"export {};\n"})
            rc, err = self.fetch(self.serve([("@types/cors", "2.8.19", body)]))
            self.assertEqual(rc, 0, err)
            d = self.tmp / "deps/node_modules/@types/cors"
            self.assertEqual(sorted(p.name for p in d.iterdir()), ["index.d.ts", "index.js", "package.json"])


    def test_JS_T57_a_member_name_with_a_control_bidi_or_tab_is_refused_before_any_write(self):
        for why, name in {"newline": "a\nb.js", "U+202E": "a\u202eb.js", "tab": "a\tb.js",
                          "C1 control": "a\x85b.js", "U+2066": "a\u2066b.js",
                          "not UTF-8 (a surrogate escape)": "a\udcffb.js"}.items():
            with self.subTest(why):
                # the bad member comes after a good one: nothing at all may be written
                self.assertRefusedTarball(pkg(extra={name: b"x"}), r"control")
        with self.subTest("the top-level directory's own name"):
            self.assertRefusedTarball(pkg(top="pack\u202eage"), r"control")

    def test_JS_T60a_redirects_and_oversize_bodies_refused_no_exec_bit_no_bin(self):
        body = pkg()
        with self.subTest("302"):
            rc, err = self.fetch(self.serve([("ms", "2.1.3", b"")], status=302,
                                            headers={"Location": "/ms/-/ms-2.1.3.tgz"}))
            self.assertEqual((rc, self.tree()), (1, []))
            self.assertRegex(err, r"line 1: .*HTTP 302")
        with self.subTest("a body over the cap"):
            rc, err = self.fetch(self.serve([("ms", "2.1.3", b"")], headers={"Content-Length": str((64 << 20) + 1)}))
            self.assertEqual((rc, self.tree()), (1, []))
            self.assertRegex(err, r"line 1: .*64 MiB")
        with self.subTest("a member with a .bin component"):
            self.assertRefusedTarball(pkg(extra={"node_modules/.bin/x": b"#!/bin/sh\n"}), r"\.bin")
        with self.subTest("exec bits cleared; a bin field gives no .bin"):
            body = pkg(extra={"cli.js": {"data": b"#!/usr/bin/env node\n", "mode": 0o755}}, bin={"ms": "cli.js"})
            rc, err = self.fetch(self.serve([("ms", "2.1.3", body)]))
            self.assertEqual(rc, 0, err)
            files = [p for p in (self.tmp / "deps").rglob("*") if p.is_file()]
            self.assertTrue(files)
            for p in files:
                self.assertEqual(p.stat().st_mode & 0o111, 0, p)
            self.assertEqual([p for p in (self.tmp / "deps").rglob(".bin")], [])


    def test_JS_T55_lock_lines_bound_to_their_tarball(self):
        bad = {
            "URL not derived from name and version": line("lodash", "4.17.21", link=url("evil", "1.0.0")),
            "duplicate name": line("ms", "2.1.2"),
            "an npm: alias (string-width-cjs served from string-width)":
                line("string-width-cjs", "4.2.3", link=url("string-width", "4.2.3")),
        }
        for why, text in bad.items():
            with self.subTest(why):
                r = jsdeps("check-lock", self.lock(line() + text))
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertRegex(r.stderr, r"\bline 2\b")
        for why, body in {"version differs": pkg("ms", "2.1.2"), "name differs": pkg("evil", "2.1.3"),
                          "no package.json": tgz({"index.js": b""}),
                          "package.json not an object": tgz({"package.json": b"[]"})}.items():
            with self.subTest(why):
                self.assertRefusedTarball(body, r"package\.json")


    def test_JS_T33_verify_and_digest_see_any_change_under_the_deps_dir(self):
        body_a, body_b = pkg(), pkg("@types/cors", "2.8.19", top="cors", extra={"index.d.ts": b"export {};\n"})
        served = self.serve([("ms", "2.1.3", body_a), ("@types/cors", "2.8.19", body_b)])
        d = self.tmp / "deps"

        def fresh():
            shutil.rmtree(d, ignore_errors=True)
            self.assertEqual(self.fetch(served)[0], 0)

        fresh()
        # verify reads no URL, so the same lines with the real registry's URLs verify the
        # tree fetched from the test registry, through the command line
        lock = self.lock(line("ms", "2.1.3", integrity=sri(body_a))
                         + line("@types/cors", "2.8.19", integrity=sri(body_b)), "real.lock")
        r = jsdeps("verify", lock, d)
        self.assertEqual((r.returncode, r.stderr), (0, ""))
        base = jsdeps("digest", d)
        self.assertEqual(base.returncode, 0)
        self.assertRegex(base.stdout, r"^[0-9a-f]{64}\n$")
        self.assertEqual(jsdeps("digest", d).stdout, base.stdout)
        changes = {
            "a stray file": lambda: (d / "node_modules/ms/stray.js").write_text(""),
            "a stray file beside node_modules": lambda: (d / "x").write_text(""),
            "a stray empty directory": lambda: (d / "node_modules/ms/empty").mkdir(),
            "a stray package": lambda: (d / "node_modules/evil").mkdir() or (d / "node_modules/evil/i.js").write_text(""),
            "a changed file": lambda: (d / "node_modules/ms/index.js").write_text("evil();\n"),
            "a missing file": lambda: (d / "node_modules/ms/index.js").unlink(),
            "a file replaced by a symlink to the same bytes": lambda: (
                (self.tmp / "same.js").write_bytes(b"module.exports = 1;\n"),
                (d / "node_modules/ms/index.js").unlink(),
                (d / "node_modules/ms/index.js").symlink_to(self.tmp / "same.js")),
            "an exec bit": lambda: os.chmod(d / "node_modules/ms/index.js", 0o755),
            "a changed manifest": lambda: (d / ".manifest").write_text(""),
        }
        for why, change in changes.items():
            with self.subTest(why):
                fresh()
                change()
                r = jsdeps("verify", lock, d)
                self.assertEqual(r.returncode, 1, why)
                self.assertTrue(r.stderr.startswith("error: "), r.stderr)
                self.assertNotEqual(jsdeps("digest", d).stdout, base.stdout)
        with self.subTest("fetch keeps a tree that already verifies, with no download"):
            fresh()
            routes, Server.routes = Server.routes, {}
            try:
                rc, err = self.fetch(served)
            finally:
                Server.routes = routes
            self.assertEqual(rc, 0, err)
            self.assertEqual(jsdeps("digest", d).stdout, base.stdout)
        with self.subTest("a lock with one more line"):
            fresh()
            more = self.lock(lock.read_text() + line("debug", "4.4.3"), "more.lock")
            self.assertEqual(jsdeps("verify", more, d).returncode, 1)
        with self.subTest("a DIR that is a symlink"):
            fresh()
            (self.tmp / "alias").symlink_to(d)
            self.assertEqual(jsdeps("verify", lock, self.tmp / "alias").returncode, 1)

        def locks(ms_integrity, name):
            """the lock verify reads (registry URLs) and the one fetch reads (test URLs)"""
            text = lambda reg: (line("ms", "2.1.3", url("ms", "2.1.3", reg), ms_integrity)
                                + line("@types/cors", "2.8.19", url("@types/cors", "2.8.19", reg), sri(body_b)))
            return self.lock(text(REGISTRY), f"{name}.lock"), self.lock(text(self.registry), f"{name}-test.lock")

        with self.subTest("a lock differing only in integrity no longer verifies, and fetch refetches"):
            # ms 2.1.3 served with other bytes: the lock's ms line differs in its integrity only
            fresh()
            body_a2 = pkg(extra={"other.js": b"module.exports = 2;\n"})
            routes = dict(Server.routes)
            Server.routes[urllib_path(url("ms", "2.1.3", self.registry))] = (200, {}, body_a2)
            try:
                changed, changed_test = locks(sri(body_a2), "changed")
                r = jsdeps("verify", changed, d)
                self.assertEqual(r.returncode, 1, r.stderr)
                self.assertRegex(r.stderr, r"^error: .*integrity")
                rc, err = self.fetch(changed_test)
                self.assertEqual(rc, 0, err)
                self.assertEqual((d / "node_modules/ms/other.js").read_bytes(), b"module.exports = 2;\n")
                self.assertEqual(jsdeps("verify", changed, d).returncode, 0)
                self.assertEqual(jsdeps("verify", lock, d).returncode, 1)
            finally:
                Server.routes = routes
        with self.subTest("a lock differing only in a wrong sha512: verify refuses, fetch refetches and fails"):
            fresh()
            wrong, wrong_test = locks(INTEGRITY, "wrong")
            self.assertEqual(jsdeps("verify", wrong, d).returncode, 1)
            before = jsdeps("digest", d).stdout
            rc, err = self.fetch(wrong_test)
            self.assertEqual(rc, 1, err)
            self.assertRegex(err, r"line 1: .*sha512")
            self.assertEqual(jsdeps("digest", d).stdout, before)


def sha512_of(text):
    return sri(text.encode())


def npm_lock(root_deps, packages, workspaces=None):
    """a package-lock.json v3 text: root `demo` with `root_deps`, then `packages`"""
    root = {"name": "demo", "version": "1.0.0", "dependencies": root_deps}
    if workspaces:
        root["workspaces"] = workspaces
    return json.dumps({"name": "demo", "version": "1.0.0", "lockfileVersion": 3, "requires": True,
                       "packages": {"": root, **packages}}, indent=2)


def npm_entry(name, version, **kw):
    return {"version": version, "resolved": url(name, version), "integrity": sha512_of(name + version), **kw}


def make_lock(*args, **kw):
    return subprocess.run([PY, str(MAKE_LOCK), *map(str, args)], capture_output=True, text=True, **kw)


class MakeLock(Tmp):

    def test_JS_T34_drops_types_node_and_refuses_git_workspace_links_and_yaml_tags(self):
        clean = npm_lock({"ms": "^2.1.3", "@types/node": "^24.0.0", "typescript": "^5.0.0"}, {
            "node_modules/ms": npm_entry("ms", "2.1.3"),
            "node_modules/@types/node": npm_entry("@types/node", "24.0.0", dependencies={"undici-types": "~7.0.0"}),
            "node_modules/undici-types": npm_entry("undici-types", "7.0.0"),
            "node_modules/typescript": npm_entry("typescript", "5.9.3"),
            "node_modules/dev-only": npm_entry("dev-only", "1.0.0", dev=True),
        })
        r = make_lock("npm", self.lock(clean, "package-lock.json"), "--scope", ".")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, line("ms", "2.1.3", integrity=sha512_of("ms2.1.3")))
        self.assertIn("dropped: @types/node\t24.0.0", r.stderr)
        self.assertIn("dropped: typescript\t5.9.3", r.stderr)
        check = self.lock(r.stdout, "out.lock")
        self.assertEqual(jsdeps("check-lock", check).returncode, 0)
        bad = {
            "git dependency": npm_lock({"ms": "github:vercel/ms"}, {"node_modules/ms": {
                "version": "2.1.3", "resolved": "git+ssh://git@github.com/vercel/ms.git#1c4c3e4", "integrity": sha512_of("x")}}),
            "a link outside the workspace": npm_lock({"ms": "file:../outside"}, {
                "node_modules/ms": {"resolved": "../outside", "link": True},
                "../outside": {"name": "ms", "version": "2.1.3"}}),
            "a non-registry tarball": npm_lock({"ms": "2.1.3"}, {"node_modules/ms": {
                "version": "2.1.3", "resolved": "https://evil.example/ms-2.1.3.tgz", "integrity": sha512_of("x")}}),
            "sha1 only": npm_lock({"ms": "2.1.3"}, {"node_modules/ms": npm_entry(
                "ms", "2.1.3", integrity="sha1-" + base64.b64encode(b"\1" * 20).decode())}),
            "an npm: alias": npm_lock({"ms-alias": "npm:ms@2.1.3"}, {"node_modules/ms-alias": dict(
                npm_entry("ms", "2.1.3"), name="ms")}),
        }
        for why, text in bad.items():
            with self.subTest(why):
                r = make_lock("npm", self.lock(text, "package-lock.json"), "--scope", ".")
                self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr)
                self.assertRegex(r.stderr, r"^error: ")
        with self.subTest("pnpm: @types/node dropped and listed"):
            r = make_lock("pnpm", self.lock(PNPM_HEAD + PNPM_IMPORTER.format(deps=(
                "      ms:\n        specifier: 2.1.3\n        version: 2.1.3\n"
                "      '@types/node':\n        specifier: 24.0.0\n        version: 24.0.0\n"))
                + pnpm_packages(("ms", "2.1.3"), ("@types/node", "24.0.0")), "pnpm-lock.yaml"), "--scope", "packages/a")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(r.stdout, line("ms", "2.1.3", integrity=sha512_of("ms2.1.3")))
            self.assertIn("dropped: @types/node\t24.0.0", r.stderr)
        with self.subTest("pnpm: a platform build (a `cpu` field) dropped and listed, required or optional"):
            # express-map slice 5: growthbook's `@swc/core-*` (optional) and `@sentry/cli-linux-x64`
            # (a dependency) are native binaries, one with a member over jsdeps' 32 MiB cap
            text = (PNPM_HEAD + PNPM_IMPORTER.format(deps=(
                "      ms:\n        specifier: 2.1.3\n        version: 2.1.3\n"
                "      cli-linux-x64:\n        specifier: 1.0.0\n        version: 1.0.0\n"
                "      core:\n        specifier: 1.3.4\n        version: 1.3.4\n"))
                + pnpm_packages(("ms", "2.1.3"), ("cli-linux-x64", "1.0.0"), ("core", "1.3.4"), ("core-darwin-arm64", "1.3.4"),
                                deps={("core", "1.3.4"): {"core-darwin-arm64": "1.3.4"}}))
            text = text.replace("'core@1.3.4':\n    dependencies:", "'core@1.3.4':\n    optionalDependencies:")
            for n, v, os_, cpu in (("cli-linux-x64", "1.0.0", "linux", "x64"), ("core-darwin-arm64", "1.3.4", "darwin", "arm64")):
                text = text.replace(f"  '{n}@{v}':\n    resolution: {{integrity: {sha512_of(n + v)}}}\n",
                                    f"  '{n}@{v}':\n    resolution: {{integrity: {sha512_of(n + v)}}}\n"
                                    f"    cpu: [{cpu}]\n    os: [{os_}]\n")
            r = make_lock("pnpm", self.lock(text, "pnpm-lock.yaml"), "--scope", "packages/a")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual([l.split("\t")[:2] for l in r.stdout.splitlines()], [["core", "1.3.4"], ["ms", "2.1.3"]])
            self.assertIn("dropped (platform) cli-linux-x64 1.0.0", r.stderr)
            self.assertIn("dropped (platform) core-darwin-arm64 1.3.4", r.stderr)
        with self.subTest("pnpm: a git resolution refused"):
            text = (PNPM_HEAD + PNPM_IMPORTER.format(deps="      ms:\n        specifier: github:vercel/ms\n"
                                                         "        version: https://codeload.github.com/vercel/ms/tar.gz/1c4c3e4\n")
                    + "packages:\n\n  ms@https://codeload.github.com/vercel/ms/tar.gz/1c4c3e4:\n"
                      "    resolution: {tarball: https://codeload.github.com/vercel/ms/tar.gz/1c4c3e4}\n    version: 2.1.3\n"
                      "\nsnapshots:\n\n  ms@https://codeload.github.com/vercel/ms/tar.gz/1c4c3e4: {}\n")
            r = make_lock("pnpm", self.lock(text, "pnpm-lock.yaml"), "--scope", "packages/a")
            self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr)
        with self.subTest("pnpm: a YAML !!python/object tag refused, never constructed"):
            marker = self.tmp / "marker"
            text = (PNPM_HEAD + f"evil: !!python/object/apply:os.system ['touch {marker}']\n"
                    + PNPM_IMPORTER.format(deps="") + "packages: {}\nsnapshots: {}\n")
            r = make_lock("pnpm", self.lock(text, "pnpm-lock.yaml"), "--scope", "packages/a")
            self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr)
            self.assertFalse(marker.exists())


    def test_JS_T72_workspace_packages_left_out_and_their_dependencies_followed(self):
        # packages/a -> workspace packages/b (link:) -> ms; a's devDependencies give only @types/*;
        # the root's @types/* are above both; dev-only is no production dependency
        text = (PNPM_HEAD + "importers:\n\n"
                "  .:\n    devDependencies:\n"
                "      '@types/debug':\n        specifier: 4.1.13\n        version: 4.1.13\n"
                "      dev-only:\n        specifier: 1.0.0\n        version: 1.0.0\n\n"
                "  packages/a:\n    dependencies:\n"
                "      '@scope/b':\n        specifier: workspace:*\n        version: link:../b\n"
                "    devDependencies:\n"
                "      '@types/cors':\n        specifier: 2.8.19\n        version: 2.8.19\n"
                "      vitest:\n        specifier: 4.1.11\n        version: 4.1.11\n\n"
                "  packages/b:\n    dependencies:\n"
                "      ms:\n        specifier: 2.1.3\n        version: 2.1.3\n\n"
                + pnpm_packages(("@types/debug", "4.1.13"), ("dev-only", "1.0.0"), ("@types/cors", "2.8.19"),
                                ("vitest", "4.1.11"), ("ms", "2.1.3"), ("@types/ms", "2.1.0"),
                                deps={("@types/debug", "4.1.13"): {"@types/ms": "2.1.0"}}))
        r = make_lock("pnpm", self.lock(text, "pnpm-lock.yaml"), "--scope", "packages/a")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual([l.split("\t")[:2] for l in r.stdout.splitlines()],
                         [["@types/cors", "2.8.19"], ["@types/debug", "4.1.13"], ["@types/ms", "2.1.0"], ["ms", "2.1.3"]])
        self.assertNotIn("@scope/b", r.stdout)
        self.assertIn("workspace: packages/b", r.stderr)
        self.assertEqual(jsdeps("check-lock", self.lock(r.stdout, "out.lock")).returncode, 0)
        with self.subTest("a link:../outside entry is refused, exit 2"):
            out = text.replace("  packages/b:\n    dependencies:\n",
                               "  packages/b:\n    dependencies:\n"
                               "      outside:\n        specifier: link:../../../outside\n        version: link:../../../outside\n")
            r = make_lock("pnpm", self.lock(out, "pnpm-lock.yaml"), "--scope", "packages/a")
            self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr)
            self.assertIn("outside the workspace", r.stderr)
        # express-map slice 5: a root `workspace:*` override turns a registry package's dependency
        # into a link, written relative to the lockfile root (growthbook's `@growthbook/proxy-eval`
        # -> `link:packages/sdk-js`); its importer is left out and followed like any other
        snap = text.replace("      ms:\n        specifier: 2.1.3\n        version: 2.1.3\n\n",
                            "      ms:\n        specifier: 2.1.3\n        version: 2.1.3\n"
                            "      proxy-eval:\n        specifier: 1.1.2\n        version: 1.1.2\n\n"
                            "  packages/c:\n    dependencies:\n"
                            "      '@types/ms':\n        specifier: 2.1.0\n        version: 2.1.0\n\n", 1)
        snap = snap.replace("\nsnapshots:\n", f"  'proxy-eval@1.1.2':\n    resolution: {{integrity: {sha512_of('proxy-eval1.1.2')}}}\n"
                            "\nsnapshots:\n\n  'proxy-eval@1.1.2':\n    dependencies:\n      '@scope/c': LINK\n", 1)
        with self.subTest("a registry snapshot's link from the lockfile root is followed"):
            r = make_lock("pnpm", self.lock(snap.replace("LINK", "link:packages/c"), "pnpm-lock.yaml"), "--scope", "packages/a")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual([l.split("\t")[:2] for l in r.stdout.splitlines()],
                             [["@types/cors", "2.8.19"], ["@types/debug", "4.1.13"], ["@types/ms", "2.1.0"],
                              ["ms", "2.1.3"], ["proxy-eval", "1.1.2"]])
            self.assertIn("workspace: packages/c", r.stderr)
            self.assertEqual(jsdeps("check-lock", self.lock(r.stdout, "out.lock")).returncode, 0)
        for bad in ("link:../outside", "link:packages/none"):
            with self.subTest(f"a registry snapshot's {bad} is refused, exit 2"):
                r = make_lock("pnpm", self.lock(snap.replace("LINK", bad), "pnpm-lock.yaml"), "--scope", "packages/a")
                self.assertEqual((r.returncode, r.stdout), (2, ""), r.stderr)
                self.assertIn("outside the workspace", r.stderr)

    def recorder(self):
        """a --node-bin directory whose `node` records each call (argv, environment,
        cwd, the two npm config files' sizes) in calls.jsonl, answers the version
        checks, and writes a package-lock.json for `install`"""
        d = self.tmp / "bin"
        d.mkdir()
        (d / "npm").write_text("npm stand-in: node runs it by path\n")
        (d / "node").write_text(f"""#!{sys.executable}
import json, os, sys
d = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
cfg = {{a: os.path.getsize(args[i + 1]) for i, a in enumerate(args) if a in ("--userconfig", "--globalconfig")}}
with open(os.path.join(d, "calls.jsonl"), "a") as f:
    f.write(json.dumps({{"argv": [sys.argv[0]] + args, "env": dict(os.environ), "cwd": os.getcwd(), "cfg": cfg}}) + "\\n")
if args == ["--version"]:
    print("v26.7.0")
elif args[1:] == ["--version"]:
    print("11.19.0")
elif "install" in args:
    open("package-lock.json", "w").write('{{"lockfileVersion": 3, "packages": {{}}}}')
    print("added 0 packages")
""")
        os.chmod(d / "node", 0o755)
        return d

    def calls(self, d):
        p = d / "calls.jsonl"
        return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []

    def test_JS_T54_npm_resolve_refuses_before_any_process_and_runs_npm_allowlisted(self):
        bin_ = self.recorder()
        marker = self.tmp / "marker"
        canary = {"name": "canary", "version": "1.0.0",
                  "dependencies": {"ms": "^2.1.3", "evil": "github:evil/evil", "local": "file:../local"},
                  "scripts": {"preinstall": f"touch {marker}"}}
        refused = {"a github: and a file: dependency": canary,
                   "a git URL": {"name": "c", "version": "1.0.0", "dependencies": {"x": "git+https://e.example/x.git"}},
                   "a tag, not a range": {"name": "c", "version": "1.0.0", "optionalDependencies": {"x": "latest"}},
                   "an npm: alias": {"name": "c", "version": "1.0.0", "dependencies": {"x": "npm:ms@2.1.3"}},
                   "an http tarball": {"name": "c", "version": "1.0.0", "dependencies": {"x": "http://e.example/x.tgz"}},
                   "a GitHub shorthand": {"name": "c", "version": "1.0.0", "dependencies": {"x": "evil/evil"}}}
        for why, doc in refused.items():
            with self.subTest(why):
                pj = self.lock(json.dumps(doc), "package.json")
                r = make_lock("npm-resolve", pj, self.tmp / f"out-{len(why)}", "--node-bin", bin_)
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertEqual(self.calls(bin_), [])
                self.assertFalse(marker.exists())
        pj = self.lock(json.dumps({"name": "c", "version": "1.0.0", "dependencies": {"ms": "^2.1.3"}}), "package.json")
        with self.subTest("an OUTDIR under corpus/ refused"):
            r = make_lock("npm-resolve", pj, ROOT / "corpus/pm2/scratch-lock", "--node-bin", bin_)
            self.assertEqual(r.returncode, 2, r.stderr)
            self.assertFalse((ROOT / "corpus/pm2/scratch-lock").exists())
            self.assertEqual(self.calls(bin_), [])
        with self.subTest("a non-empty OUTDIR refused"):
            (self.tmp / "full").mkdir()
            (self.tmp / "full/x").write_text("")
            r = make_lock("npm-resolve", pj, self.tmp / "full", "--node-bin", bin_)
            self.assertEqual(r.returncode, 2, r.stderr)
            self.assertEqual(self.calls(bin_), [])
        # a clean package.json: the reduced copy, npm by absolute path, the allowlist
        doc = {"name": "pm2", "version": "7.0.4", "dependencies": {"ms": "^2.1.3", "debug": "~4.4 || 5.x"},
               "optionalDependencies": {"x": ">=1.0.0 <2.0.0-0"}, "devDependencies": {"evil": "github:e/e"},
               "scripts": {"preinstall": f"touch {marker}"}, "overrides": {"ms": "github:e/ms"}}
        pj = self.lock(json.dumps(doc), "package.json")
        out = self.tmp / "scratch"
        r = make_lock("npm-resolve", pj, out, "--node-bin", bin_)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("added 0 packages", r.stdout)
        self.assertEqual(json.loads((out / "package.json").read_text()),
                         {k: doc[k] for k in ("name", "version", "dependencies", "optionalDependencies")})
        self.assertTrue((out / "package-lock.json").is_file())
        calls = self.calls(bin_)
        self.assertEqual([c["argv"][1:] for c in calls[:2]], [["--version"], [str(bin_ / "npm"), "--version"]])
        self.assertEqual(len(calls), 3)
        install = calls[2]
        argv = install["argv"]
        self.assertEqual(argv[0], str(bin_ / "node"))
        cfg = [argv[argv.index("--userconfig") + 1], argv[argv.index("--globalconfig") + 1]]
        self.assertEqual([a for a in argv[1:] if a not in cfg], [
            str(bin_ / "npm"), "install", "--package-lock-only", "--ignore-scripts", "--before=2026-08-24",
            "--no-audit", "--no-fund", "--no-update-notifier", "--registry=https://registry.npmjs.org/",
            # below the top level too, npm follows no git, URL, file or directory dependency
            "--allow-git=none", "--allow-remote=none", "--allow-file=none", "--allow-directory=none",
            "--userconfig", "--globalconfig"])
        self.assertEqual(install["cfg"], {"--userconfig": 0, "--globalconfig": 0})
        env = {k: v for k, v in install["env"].items() if k != "__CF_USER_TEXT_ENCODING"}
        self.assertEqual(sorted(env), ["HOME", "LANG", "PATH"])
        self.assertEqual((env["PATH"], env["LANG"]), (f"{bin_}:/usr/bin:/bin", "C.UTF-8"))
        self.assertNotEqual(env["HOME"], os.environ.get("HOME"))
        self.assertEqual(os.path.realpath(install["cwd"]), os.path.realpath(out))
        self.assertFalse(os.path.realpath(install["cwd"]).startswith(os.path.realpath(ROOT / "corpus") + "/"))
        self.assertFalse(marker.exists())



def recipes(makefile):
    """{target: [recipe lines, continuations joined]} of a Makefile's text"""
    out, target, cont = {}, None, ""
    for raw in makefile.splitlines():
        if raw.startswith("\t") and target:
            cont += raw[1:].rstrip("\\") + " "
            if not raw.endswith("\\"):
                out[target].append(cont.strip())
                cont = ""
            continue
        m = re.match(r"^([A-Za-z0-9_.-]+):(?!=)", raw)
        if m and not raw.startswith("."):
            target = m.group(1)
            out.setdefault(target, [])
    return out


EXEC_CALLS = {("subprocess", f) for f in ("run", "Popen", "call", "check_call", "check_output")} | {
    ("os", f) for f in ("system", "execv", "execve", "execvp", "execvpe", "execl", "execlp", "spawnv", "spawnve",
                        "spawnvp", "posix_spawn", "posix_spawnp", "popen")}


class NoPackageManager(unittest.TestCase):

    def test_JS_T35_no_package_manager_but_js_tool_and_npm_resolve(self):
        import ast
        r = recipes((ROOT / "Makefile").read_text())
        pm = re.compile(r"(/npm\b|\bnpm\s+(ci|install|i|exec|run|x)\b|\b(pnpm|yarn|corepack|npx)\b)")
        runs = {t for t, lines in r.items() for l in lines if pm.search(l)}
        self.assertEqual(runs, {"js-tool"})
        self.assertTrue(any("npm ci --ignore-scripts" in l for l in r["js-tool"]))
        # make js-deps installs through jsdeps.py alone
        self.assertTrue(r.get("js-deps"), "no js-deps recipe")
        deps = " ".join(r["js-deps"])
        for step in ("check-lock", "fetch", "verify"):
            self.assertIn(f"tools/jsdeps.py {step}", deps)
        # tools/: the package-manager words only in make-lock.py (npm-resolve, and the
        # names of its modes and inputs); nothing else names one
        word = re.compile(r"\b(npm|pnpm|yarn|corepack|npx)\b")
        hits = set()
        for p in (ROOT / "tools").rglob("*"):
            if "node_modules" in p.parts or not p.is_file() or p.name in ("package.json", "package-lock.json") \
                    or p.suffix in (".lock", ".jar", ".class", ".pyc"):
                continue
            if word.search(p.read_text(errors="replace")):
                hits.add(str(p.relative_to(ROOT)))
        self.assertEqual(hits, {"tools/oracle/javascript/deps/make-lock.py"})
        # make-lock.py starts processes only in npm_resolve, and never names pnpm, yarn,
        # corepack or npx there
        tree = ast.parse(MAKE_LOCK.read_text())
        spawning = set()
        for fn in ast.walk(tree):
            if not isinstance(fn, ast.FunctionDef):
                continue
            for n in ast.walk(fn):
                if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
                        and (n.func.value.id, n.func.attr) in EXEC_CALLS):
                    spawning.add(fn.name)
        self.assertEqual(spawning, {"npm_resolve"})
        fn = next(f for f in ast.walk(tree) if isinstance(f, ast.FunctionDef) and f.name == "npm_resolve")
        consts = [n.value for n in ast.walk(fn) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
        self.assertFalse([c for c in consts if re.search(r"\b(pnpm|yarn|corepack|npx)\b", c)])
        # the oracle starts no process
        self.assertNotRegex((ROOT / "tools/oracle/javascript/jsmap.js").read_text(), r"child_process")

PNPM_HEAD = "lockfileVersion: '9.0'\n\nsettings:\n  autoInstallPeers: true\n\n"
PNPM_IMPORTER = "importers:\n\n  .: {{}}\n\n  packages/a:\n    dependencies:\n{deps}\n"


def pnpm_packages(*pairs, deps=None):
    """the `packages:` and `snapshots:` sections for (name, version) pairs; deps:
    {(name, version): {dep name: dep version}}"""
    q = lambda n, v: f"'{n}@{v}'"
    out = "packages:\n\n"
    for n, v in pairs:
        out += f"  {q(n, v)}:\n    resolution: {{integrity: {sha512_of(n + v)}}}\n\n"
    out += "snapshots:\n\n"
    for n, v in pairs:
        d = (deps or {}).get((n, v))
        out += f"  {q(n, v)}:" + ("\n    dependencies:\n" + "".join(f"      '{k}': {x}\n" for k, x in d.items())
                                  if d else " {}\n") + "\n"
    return out


def urllib_path(link):
    import urllib.parse
    return urllib.parse.urlsplit(link).path


if __name__ == "__main__":
    unittest.main()
