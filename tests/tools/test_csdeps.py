"""
tools/csdeps.py's packs half and launch.py verify-pack (csharp-map 03 `tools/csdeps.py`, Test
plan S7, S83a, S84, S92, S93, S97; C39, C82, C83, C97, C98, C100, C101, C105).

No test touches the network: fetch and pin run in-process against a local TLS server whose
test CA is passed as `context` (test_phpdeps' server), serving synthetic packs (S7, S83a, S97)
or the genuine ones `make csharp-packs` verified into .csharp-packs/ (S92, S93, S97). The pin's
signer runs are a stub except in S84, which runs `launch.py verify-pack` on the genuine 11.0.0
packs and on the committed fixtures under fixtures/csharp-map/signed/ (made by its
make-signed.sh). CSHARP_REQUIRED=1 (make csharp-test) makes a missing SDK or .csharp-packs/ an
error instead of a skip.
"""
import base64, contextlib, functools, hashlib, io, os, pathlib, re, shutil, ssl, stat, subprocess, sys, tempfile, threading, \
    unittest, unittest.mock, zipfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import csdeps  # noqa: E402
from test_phpdeps import Handler, Server, openssl  # noqa: E402  (the local TLS server)

PY = str(ROOT / ".venv/bin/python") if (ROOT / ".venv/bin/python").exists() else sys.executable
CS = ROOT / "tools" / "oracle" / "csharp"
SIGNERS = CS / "pack-signers.txt"
PACKS_LOCK = CS / "packs.lock"
PACKS = ROOT / ".csharp-packs"
FIX = ROOT / "tests" / "tools" / "fixtures" / "csharp-map" / "signed"
REQUIRED = bool(os.environ.get("CSHARP_REQUIRED"))


def dotnet_bin():
    """the Makefile's literal DOTNET_BIN (C74), or None"""
    m = re.search(r"^DOTNET_BIN := (\S+)$", (ROOT / "Makefile").read_text(), re.M)
    return m.group(1) if m else None


DOTNET = dotnet_bin()
SDK = lambda: DOTNET is not None and os.access(DOTNET, os.X_OK)                # noqa: E731
PACKS_ = lambda: PACKS.is_dir() and PACKS_LOCK.exists()                           # noqa: E731


def needs(**what):
    """a test that needs `what` ({name: predicate}), checked when it runs: a skip, or under
    CSHARP_REQUIRED=1 (make csharp-test) a failure"""
    def deco(fn):
        @functools.wraps(fn)
        def run(self, *a, **k):
            require(self, **what)
            return fn(self, *a, **k)
        return run
    return deco


def require(test, **what):
    missing = [n for n, ok in what.items() if not ok()]
    if missing:
        msg = "needs " + ", ".join(missing)
        if REQUIRED:
            test.fail(f"CSHARP_REQUIRED=1 and the test {msg}")
        test.skipTest(msg)


def cli_pe():
    """a PE32 image whose CLI header directory is set: what csdeps reads of a DLL"""
    data = bytearray(512)
    data[:2] = b"MZ"
    data[0x3C:0x40] = (0x80).to_bytes(4, "little")
    data[0x80:0x84] = b"PE\0\0"
    opt = 0x80 + 24
    data[opt:opt + 2] = (0x10B).to_bytes(2, "little")
    dirs = opt + 96
    data[dirs - 4:dirs] = (16).to_bytes(4, "little")
    data[dirs + 14 * 8:dirs + 14 * 8 + 8] = (0x2008).to_bytes(4, "little") + (72).to_bytes(4, "little")
    return bytes(data)


def nupkg(release, extra=None, names=None):
    """a synthetic pack: one ref DLL, the two data files, and entries csdeps must not keep"""
    members = {f"ref/{release}/System.Fixture.dll": cli_pe(),
               "data/FrameworkList.xml": b'<FileList><File Type="Managed" Path="ref/x/System.Fixture.dll" /></FileList>\n',
               "data/PackageOverrides.txt": b"System.Fixture|1.0.0\n",
               "data/PlatformManifest.txt": b"x\n", "analyzers/dotnet/cs/Gen.dll": cli_pe(),
               "build/x.targets": b"<Project />\n", "Fixture.nuspec": b"<package />\n", ".signature.p7s": b"sig"}
    members.update(extra or {})
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, spec in members.items():
            spec = spec if isinstance(spec, dict) else {"data": spec}
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = spec.get("mode", stat.S_IFREG | 0o644) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, spec["data"])
    return buf.getvalue()


KEPT = ("data/FrameworkList.xml", "data/PackageOverrides.txt")


def manifest_sha(body, release):
    """the lock's manifest sha256 of a synthetic pack, from its kept files"""
    with zipfile.ZipFile(io.BytesIO(body)) as z:
        rows = sorted(f"{n}\t{hashlib.sha256(z.read(n)).hexdigest()}\n" for n in z.namelist()
                      if n in KEPT or n.startswith(f"ref/{release}/"))
    return hashlib.sha256("".join(rows).encode()).hexdigest()


def sha512(body):
    return base64.b64encode(hashlib.sha512(body).digest()).decode()


class Local(unittest.TestCase):
    """a local TLS server with a test CA as nuget.org's flat container"""

    @classmethod
    def setUpClass(cls):
        cls._pki = tempfile.TemporaryDirectory()
        d = cls._pki.name
        openssl("req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", "ca.key", "-out", "ca.pem",
                "-days", "2", "-subj", "/CN=csdeps test CA",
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
        cls.base = f"https://127.0.0.1:{cls.server.server_address[1]}/flat/"
        cls.context = ssl.create_default_context(cafile=os.path.join(d, "ca.pem"))

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls._pki.cleanup()

    def setUp(self):
        self._td = tempfile.TemporaryDirectory()
        self.tmp = pathlib.Path(self._td.name).resolve()
        Server.routes, Server.seen = {}, []

    def tearDown(self):
        for d, dirs, files in os.walk(self.tmp):
            os.chmod(d, 0o755)
        self._td.cleanup()

    def route(self, pid, version, body, status=200, headers=None):
        path = csdeps.pack_url(pid, version, self.base)[len(self.base) - len("/flat/"):]
        Server.routes[path] = {"status": status, "body": body, "headers": headers or {}}

    def call(self, fn, *args, **kw):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rc = fn(*args, **kw)
        return rc, err.getvalue()

    def synthetic(self, first=None, lie=False):
        """route all 16 synthetic packs, `first` replacing the first pack's body, whose lock line
        keeps the clean pack's sha512 when `lie` -> the lock"""
        lines = []
        for k, (pid, version) in enumerate(csdeps.PACKS):
            release = csdeps.release_of(version)
            body = first if (k == 0 and first is not None) else nupkg(release)
            self.route(pid, version, body)
            lines.append(f"{pid} {version} {sha512(nupkg(release)) if lie else sha512(body)} "
                         f"{manifest_sha(nupkg(release), release)}\n")
        lock = self.tmp / "packs.lock"
        lock.write_text("".join(lines))
        return lock

    def tree(self, dest):
        """every path under dest, relative, with each file's bytes and mode"""
        dest = pathlib.Path(dest)
        if not dest.exists():
            return None
        return sorted((str(p.relative_to(dest)), p.read_bytes() if p.is_file() else None, stat.S_IMODE(p.lstat().st_mode))
                      for p in dest.rglob("*"))


class Fetch(Local):
    """S7 (C39): fetch and extraction refusals, and what a clean pack keeps"""

    def test_CS_S7_fetch_refuses_hostile_packs_and_a_clean_pack_keeps_only_the_reference_files(self):
        dest = self.tmp / "packs"
        old = self.tmp / "packs" / "keep-me"
        old.parent.mkdir()
        old.write_text("the old tree\n")
        before = self.tree(dest)
        hostile = {
            "a sha512 that differs": nupkg("netcoreapp3.1", {"data/Extra.txt": b"x"}),
            "an entry with ..": nupkg("netcoreapp3.1", {"ref/../../evil.dll": cli_pe()}),
            "an absolute entry": nupkg("netcoreapp3.1", {"/tmp/evil.dll": cli_pe()}),
            "a symlink entry": nupkg("netcoreapp3.1", {"ref/netcoreapp3.1/L.dll": {"data": b"/etc/passwd",
                                                                                    "mode": stat.S_IFLNK | 0o777}}),
            "NFC duplicates": nupkg("netcoreapp3.1", {"ref/netcoreapp3.1/\u00e9.dll": cli_pe(),
                                                      "ref/netcoreapp3.1/e\u0301.dll": cli_pe()}),
            "a case-folded duplicate": nupkg("netcoreapp3.1", {"ref/netcoreapp3.1/SYSTEM.FIXTURE.DLL": cli_pe()}),
            "a DLL without CLI metadata": nupkg("netcoreapp3.1", {"ref/netcoreapp3.1/Native.dll": b"MZ" + bytes(200)}),
            "an entry over the size cap": nupkg("netcoreapp3.1", {"ref/netcoreapp3.1/Big.dll": cli_pe() + bytes(4096)}),
        }
        why = {"a sha512 that differs": "sha512", "an entry with ..": "..", "an absolute entry": "absolute",
               "a symlink entry": "symlink", "NFC duplicates": "NFC", "a case-folded duplicate": "case-folding",
               "a DLL without CLI metadata": "no CLI metadata", "an entry over the size cap": "per-entry cap"}
        for name, body in hostile.items():
            with self.subTest(name), unittest.mock.patch.object(csdeps, "MAX_FILE", 2048):
                lock = self.synthetic(first=body, lie=name == "a sha512 that differs")
                rc, err = self.call(csdeps.fetch, str(lock), str(dest), base=self.base, context=self.context)
                self.assertEqual(rc, 1, err)
                self.assertIn(f"error: {csdeps.NETCORE} 3.1.0: ", err)
                self.assertIn(why[name], err)
                self.assertEqual(self.tree(dest), before)
                self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), ["packs", "packs.lock"])
        lock = self.synthetic()
        Server.seen = []
        rc, err = self.call(csdeps.fetch, str(lock), str(dest), base=self.base, context=self.context)
        self.assertEqual(rc, 0, err)
        self.assertEqual([p for p, _, _ in self.tree(dest) if p.startswith(("keep-me",))], [])
        for pid, version in csdeps.PACKS:
            d = dest / pid.lower() / version
            release = csdeps.release_of(version)
            self.assertEqual(sorted(str(p.relative_to(d)) for p in d.rglob("*") if p.is_file()),
                             sorted([f"{pid.lower()}.{version}.nupkg", "manifest", *(f"pack/{k}" for k in KEPT),
                                     f"pack/ref/{release}/System.Fixture.dll"]))
            self.assertEqual(stat.S_IMODE((d / f"{pid.lower()}.{version}.nupkg").stat().st_mode), 0o444)
            self.assertEqual(stat.S_IMODE((d / "pack" / "data" / "FrameworkList.xml").stat().st_mode), 0o644)
        # nothing but GETs of the 16 flat-container paths, with no credential
        self.assertEqual(len(Server.seen), 16)
        for path, headers in Server.seen:
            self.assertTrue(path.startswith("/flat/microsoft."), path)
            self.assertEqual(path, path.lower())
            self.assertNotIn("Authorization", headers)


class Verify(Local):
    """S83a (C82): packs verify re-hashes each file, each manifest and each .nupkg"""

    def test_CS_S83a_packs_verify_refuses_a_changed_file_and_a_rewritten_manifest(self):
        lock = self.synthetic()
        dest = self.tmp / "packs"
        rc, err = self.call(csdeps.fetch, str(lock), str(dest), base=self.base, context=self.context)
        self.assertEqual(rc, 0, err)
        verify = lambda: subprocess.run([PY, "-I", str(ROOT / "tools/csdeps.py"), "packs", "verify", str(lock), str(dest)],  # noqa: E731
                                        capture_output=True, text=True)
        r = verify()
        self.assertEqual((r.returncode, r.stdout), (0, ""), r.stderr)
        d = dest / csdeps.NETCORE.lower() / "11.0.0"
        dll = d / "pack" / "ref" / "net11.0" / "System.Fixture.dll"
        good = dll.read_bytes()
        dll.write_bytes(good[:-1] + bytes([good[-1] ^ 1]))
        r = verify()
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn(f"{csdeps.NETCORE} 11.0.0: ref/net11.0/System.Fixture.dll has an exec bit or changed since fetch",
                      r.stderr)
        manifest = (d / "manifest").read_text()
        (d / "manifest").chmod(0o644)
        (d / "manifest").write_text(manifest.replace(hashlib.sha256(good).hexdigest(),
                                                     hashlib.sha256(dll.read_bytes()).hexdigest()))
        r = verify()
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn(f"{csdeps.NETCORE} 11.0.0: the manifest's sha256 differs from the lock's (C82)", r.stderr)
        dll.write_bytes(good)
        (d / "manifest").write_text(manifest)
        self.assertEqual(verify().returncode, 0)
        nupkg_path = d / f"{csdeps.NETCORE.lower()}.11.0.0.nupkg"
        nupkg_path.chmod(0o644)
        nupkg_path.write_bytes(nupkg_path.read_bytes() + b"x")
        r = verify()
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("the .nupkg's sha512 differs from the lock's", r.stderr)


def genuine(pid, version):
    return PACKS / pid.lower() / version / f"{pid.lower()}.{version}.nupkg"


def rezip(src, dst, drop=(), replace=None, add=None):
    """copy a zip entry by entry, leaving out `drop`, replacing {name: bytes}, adding {name: bytes}"""
    with zipfile.ZipFile(src) as a, zipfile.ZipFile(dst, "w") as b:
        for info in a.infolist():
            if info.filename in drop:
                continue
            data = (replace or {}).get(info.filename, a.read(info))
            b.writestr(info, data)
        for name, data in (add or {}).items():
            b.writestr(name, data)


class Pin(Local):
    """S92, S93, S97 (C97, C100, C101, C105): the pin step against the genuine packs, with a stub
    for the signer runs (S84 runs the real ones)"""

    def setUp(self):
        super().setUp()
        self.pin_step = csdeps.pin

    def serve_genuine(self, override=None):
        for pid, version in csdeps.PACKS:
            body = (override or {}).get((pid, version)) or genuine(pid, version).read_bytes()
            self.route(pid, version, body)

    def signers(self, edit=None, first=None):
        """the committed pack-signers.txt, edited by edit(lines) and with the line for `first` moved first"""
        lines = SIGNERS.read_text().splitlines(keepends=True)
        if edit:
            lines = edit(lines)
        if first:
            lines.sort(key=lambda s: not s.startswith(first))
        path = self.tmp / "pack-signers.txt"
        path.write_text("".join(lines))
        return path

    def pin(self, signers):
        lock = self.tmp / "packs.lock"
        if not lock.exists():
            lock.write_text("the old lock\n")
        runs = []
        stub = lambda nupkg, role, fp, dotnet: runs.append((pathlib.Path(nupkg).name, role, fp)) or 0  # noqa: E731
        rc, err = self.call(self.pin_step, str(lock), str(self.tmp / "packs"), str(signers), base=self.base,
                            context=self.context, verify=stub)
        return rc, err, lock.read_text(), runs

    @needs(packs=PACKS_)
    def test_CS_S92_the_pin_refuses_an_11_0_0_nuspec_naming_another_commit_or_url(self):
        pid = csdeps.NETCORE
        src = genuine(pid, "11.0.0")
        with zipfile.ZipFile(src) as z:
            nuspec = z.read(f"{pid}.nuspec")
        commit = b"297acf930fb0f5c07fd4e51d78e521b4ad2e5d1f"
        for what, text, needle in (
                ("commit", nuspec.replace(commit, b"0" * 40), "commit '" + "0" * 40 + "'"),
                ("url", nuspec.replace(b"https://github.com/dotnet/dotnet", b"https://github.com/dotnet/runtime"),
                 "url 'https://github.com/dotnet/runtime'")):
            with self.subTest(what):
                bad = self.tmp / f"bad-{what}.nupkg"
                rezip(src, bad, replace={f"{pid}.nuspec": text})
                body = bad.read_bytes()
                self.serve_genuine({(pid, "11.0.0"): body})
                want = sha512(src.read_bytes())
                signers = self.signers(edit=lambda ls: [s.replace(want, sha512(body)) for s in ls],
                                       first=f"signed {pid} 11.0.0 ")
                rc, err, lock, runs = self.pin(signers)
                self.assertEqual(rc, 1, err)
                self.assertIn(f"error: {pid} 11.0.0: the nuspec repository {needle}", err)
                self.assertEqual(lock, "the old lock\n")
                self.assertEqual([r[1] for r in runs], ["author", "repository"])
        for v in ("11.0.0", "10.0.15"):
            url, commit_ = csdeps.nuspec_repository(genuine(csdeps.ASPNET, v))
            self.assertEqual(url, "https://github.com/dotnet/dotnet")
        self.assertEqual(csdeps.nuspec_repository(genuine(csdeps.ASPNET, "11.0.0"))[1], commit.decode())

    @needs(packs=PACKS_)
    def test_CS_S93_hash_only_is_accepted_for_c100s_four_packs_only_and_their_sha512_is_compared(self):
        self.serve_genuine()
        six = csdeps.NETCORE + " 6.0.36 "
        to_hash_only = lambda ls: [s if not s.startswith("signed " + six) else  # noqa: E731
                                   f"hash-only {six}symantec-timestamp-distrusted {s.split()[-1]}\n" for s in ls]
        rc, err, lock, runs = self.pin(self.signers(edit=to_hash_only, first="hash-only " + six))
        self.assertEqual(rc, 1, err)
        self.assertIn(f"error: {six.strip()}: a hash-only line outside C100's four packs", err)
        self.assertEqual((lock, runs), ("the old lock\n", []))
        three = csdeps.NETCORE + " 3.1.0 "
        other = sha512(b"another download")
        wrong = lambda ls: [s if not s.startswith("hash-only " + three) else s.rsplit(" ", 1)[0] + f" {other}\n"  # noqa: E731
                            for s in ls]
        rc, err, lock, runs = self.pin(self.signers(edit=wrong, first="hash-only " + three))
        self.assertEqual(rc, 1, err)
        self.assertIn(f"error: {three.strip()}: sha512 ", err)
        self.assertIn(f"differs from the recorded {other}", err)
        self.assertEqual((lock, runs), ("the old lock\n", []))
        # the committed signers pin all 16: the four C100 packs by sha512 only, the other 12 with
        # both signer runs, and the lock written equals the committed one
        rc, err, lock, runs = self.pin(self.signers())
        self.assertEqual(rc, 0, err)
        self.assertEqual(lock, PACKS_LOCK.read_text())
        self.assertEqual(len(runs), 24)
        hashed = {(i, v) for i, v in csdeps.PACKS if not any(r[0] == f"{i.lower()}.{v}.nupkg" for r in runs)}
        self.assertEqual(hashed, csdeps.HASH_ONLY)
        for pid, version in csdeps.HASH_ONLY:
            self.assertIn(f"{pid} {version}: pinned (hash-only)", err)

    @needs(packs=PACKS_)
    def test_CS_S97_the_pin_refuses_bad_signer_files_a_redirect_and_a_vmr_commit_leaving_the_lock(self):
        self.serve_genuine()
        nc11, nc10, ac11 = f"{csdeps.NETCORE} 11.0.0", f"{csdeps.NETCORE} 10.0.15", f"{csdeps.ASPNET} 11.0.0"
        grammar = {
            "a line outside the grammar": lambda ls: ls + ["signed Microsoft.NETCore.App.Ref 11.0.0 x y z\n"],
            "a pack listed twice": lambda ls: ls + [next(s for s in ls if s.startswith("signed " + nc10))],
            "15 packs": lambda ls: [s for s in ls if not s.startswith("signed " + nc10)],
            "17 packs": lambda ls: ls + [next(s for s in ls if s.startswith("signed " + nc10)).replace(" 10.0.15 ", " 10.0.14 ")],
            "a vmr line for 10.0.15": lambda ls: ls + [next(s for s in ls if s.startswith("vmr " + nc11)).replace(" 11.0.0 ", " 10.0.15 ")],
            "no vmr line for the AspNetCore 11.0.0 pack": lambda ls: [s for s in ls if not s.startswith("vmr " + ac11)],
            "two vmr lines for one pack": lambda ls: ls + [next(s for s in ls if s.startswith("vmr " + nc11))],
            "a lower-case fingerprint": lambda ls: [s.replace("9A1B131B", "9a1b131b") for s in ls],
        }
        for name, edit in grammar.items():
            with self.subTest(name):
                rc, err, lock, runs = self.pin(self.signers(edit=edit))
                self.assertEqual(rc, 2, err)
                self.assertEqual((lock, runs, Server.seen), ("the old lock\n", [], []))
        with self.subTest("a redirect"):
            self.route(csdeps.NETCORE, "11.0.0", b"", status=302, headers={"Location": self.base + "elsewhere"})
            rc, err, lock, runs = self.pin(self.signers(first="signed " + nc11))
            self.assertEqual(rc, 1, err)
            self.assertIn(f"error: {nc11}: HTTP 302 (a redirect is refused, C39)", err)
            self.assertEqual((lock, len(Server.seen)), ("the old lock\n", 1))
        with self.subTest("a vmr line naming another commit"):
            self.serve_genuine()
            other = "1" * 40
            rc, err, lock, runs = self.pin(self.signers(
                edit=lambda ls: [s.replace("dotnet/dotnet 297acf930fb0f5c07fd4e51d78e521b4ad2e5d1f",
                                           f"dotnet/dotnet {other}") if s.startswith("vmr " + nc11) else s for s in ls],
                first="signed " + nc11))
            self.assertEqual(rc, 1, err)
            self.assertIn(f"error: {nc11}: the nuspec repository commit '297acf930fb0f5c07fd4e51d78e521b4ad2e5d1f' "
                          f"is not {other} (C97)", err)
            self.assertEqual(lock, "the old lock\n")


PROJECTS_TSV = ("#evaluated\tTargetFramework=net10.0\tConfiguration=Debug\n"
                "project\tApp/App.csproj\tMicrosoft.NET.Sdk.Web\n"
                "package\tApp/App.csproj\tFixture.Pkg\t1.0.0\n"
                "reference\tApp/App.csproj\tLib/Lib.csproj\n"
                "project\tLib/Lib.csproj\tMicrosoft.NET.Sdk\n"
                "package\tLib/Lib.csproj\tNewtonsoft.Json\t13.0.4\n")


def corpus_nupkg(pid, version, extra=None, types=()):
    """a synthetic corpus package: one compile DLL, a nuspec naming `types`, entries never kept"""
    kinds = "".join(f'<packageType name="{t}" />' for t in types)
    nuspec = (f'<?xml version="1.0"?><package><metadata><id>{pid}</id><version>{version}</version>'
              + (f"<packageTypes>{kinds}</packageTypes>" if kinds else "") + "</metadata></package>").encode()
    members = {f"{pid}.nuspec": nuspec, "lib/net10.0/Fixture.dll": cli_pe(), "lib/netstandard2.0/Fixture.dll": cli_pe(),
               "build/Fixture.props": b"<Project />\n", "analyzers/dotnet/cs/Gen.dll": cli_pe(), ".signature.p7s": b"sig"}
    members.update(extra or {})
    return _zip(members)


def _zip(members):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, spec in members.items():
            spec = spec if isinstance(spec, dict) else {"data": spec}
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = spec.get("mode", stat.S_IFREG | 0o644) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, spec["data"])
    return buf.getvalue()


def lock_line(pid, version, body, projects="App/App.csproj", paths=("lib/net10.0/Fixture.dll",)):
    return " ".join([pid, version, sha512(body), projects, *paths])


class CheckLock(Local):
    """S57 (C38, C39, C50): check-lock's line grammar, with no SDK and no network; fetch refuses a
    DotnetTool or MSBuildSdk package, which no lock line can name (its nuspec does)"""

    GOOD = [f"Fixture.Pkg 1.0.0 {'A' * 86}== App/App.csproj lib/net10.0/Fixture.dll",
            f"Newtonsoft.Json 13.0.4 {'B' * 86}== App/App.csproj,Lib/Lib.csproj lib/netstandard2.0/Newtonsoft.Json.dll"]

    def check(self, lines):
        with tempfile.TemporaryDirectory() as d:
            lock, tsv = pathlib.Path(d, "c.lock"), pathlib.Path(d, "c.projects")
            lock.write_text("".join(f"{s}\n" for s in lines))
            tsv.write_text(PROJECTS_TSV)
            p = subprocess.run([PY, "-I", str(ROOT / "tools/csdeps.py"), "check-lock", str(lock), str(tsv)],
                               capture_output=True, text=True)
            return p.returncode, p.stderr.replace(str(lock), "<lock>")

    def test_CS_S57_check_lock_refuses_a_range_a_dollar_id_and_a_build_path_naming_the_line(self):
        rc, err = self.check(self.GOOD)
        self.assertEqual(rc, 0, err)
        sha = "C" * 86 + "=="
        for name, line, why in (
                ("a range version", f"Polly [8.0.0,9.0.0) {sha} App/App.csproj lib/net8.0/Polly.dll", "version"),
                ("an id holding $", f"$(Evil) 1.0.0 {sha} App/App.csproj lib/net8.0/Evil.dll", "id"),
                ("a compile path under build/", f"Polly 8.9.1 {sha} App/App.csproj build/net8.0/Polly.dll", "compile path"),
                ("a float version", f"Polly 8.* {sha} App/App.csproj lib/net8.0/Polly.dll", "version")):
            with self.subTest(name):
                rc, err = self.check(self.GOOD + [line])
                self.assertEqual(rc, 1, err)
                self.assertEqual(err, f"error: <lock>: line 3: {why} outside the lock grammar (C38, C39)\n")
        dest = self.tmp / "deps"
        for kind in ("DotnetTool", "MSBuildSdk", "dotnettool", " DotnetTool", "DotnetTool ", "MSBu\u0131ldSdk",
                     "M\u017fBuildSdk", "D\u200botnetTool"):
            with self.subTest(repr(kind)):
                tool = corpus_nupkg("Fixture.Tool", "1.0.0", types=("Dependency", kind))
                self.route("Fixture.Tool", "1.0.0", tool)
                lock = self.tmp / "c.lock"
                lock.write_text(lock_line("Fixture.Tool", "1.0.0", tool) + "\n")
                rc, err = self.call(csdeps.fetch_deps, str(lock), str(dest), base=self.base, context=self.context)
                self.assertEqual(rc, 1, err)
                why = (f"a {kind.strip()} package" if kind.strip().isascii()
                       else f"a package type outside ASCII, {csdeps.shown(kind)!r}")
                self.assertIn(f"error: Fixture.Tool 1.0.0: {why} (C39)", err)
                self.assertFalse(dest.exists())


class DepsFetch(Local):
    """S58-S61 (C39, C116 (8)): the corpus fetch, extraction, verify, digest and replace"""

    def fetch(self, lock, dest):
        return self.call(csdeps.fetch_deps, str(lock), str(dest), base=self.base, context=self.context)

    def old_tree(self):
        dest = self.tmp / "deps"
        dest.mkdir()
        (dest / "keep-me").write_text("the old tree\n")
        return dest, self.tree(dest)

    def test_CS_S58_the_url_is_lower_cased_and_a_redirect_is_refused(self):
        body = corpus_nupkg("Fixture.Pkg", "1.0.0-Beta")
        self.route("Fixture.Pkg", "1.0.0-Beta", body)
        lock = self.tmp / "c.lock"
        lock.write_text(lock_line("Fixture.Pkg", "1.0.0-Beta", body) + "\n")
        dest = self.tmp / "first"
        rc, err = self.fetch(lock, dest)
        self.assertEqual(rc, 0, err)
        self.assertEqual([p for p, _ in Server.seen], ["/flat/fixture.pkg/1.0.0-beta/fixture.pkg.1.0.0-beta.nupkg"])
        self.assertNotIn("Authorization", Server.seen[0][1])
        self.assertEqual(sorted(str(p.relative_to(dest)) for p in dest.rglob("*") if p.is_file()),
                         ["fixture.pkg/1.0.0-beta/fixture.pkg.1.0.0-beta.nupkg", "fixture.pkg/1.0.0-beta/manifest",
                          "fixture.pkg/1.0.0-beta/pack/lib/net10.0/Fixture.dll"])
        dest, before = self.old_tree()
        Server.seen = []
        self.route("Fixture.Pkg", "1.0.0-Beta", b"", status=302, headers={"Location": self.base + "elsewhere"})
        rc, err = self.fetch(lock, dest)
        self.assertEqual(rc, 1, err)
        self.assertIn("error: Fixture.Pkg 1.0.0-Beta: HTTP 302 (a redirect is refused, C39)", err)
        self.assertEqual((self.tree(dest), len(Server.seen)), (before, 1))

    def test_CS_S59_hostile_packages_are_refused_and_dest_is_unchanged(self):
        dest, before = self.old_tree()
        hostile = {
            "an entry with ..": ({"lib/../../evil.dll": cli_pe()}, None, ".."),
            "an absolute entry": ({"/tmp/evil.dll": cli_pe()}, None, "absolute"),
            "a symlink entry": ({"lib/net10.0/L.dll": {"data": b"/etc/passwd", "mode": stat.S_IFLNK | 0o777}},
                                "lib/net10.0/L.dll", "symlink"),
            "NFC duplicates": ({"lib/net10.0/\u00e9.dll": cli_pe(), "lib/net10.0/e\u0301.dll": cli_pe()}, None, "NFC"),
            "a case-folded duplicate": ({"lib/net10.0/FIXTURE.DLL": cli_pe()}, None, "case-folding"),
            "a DLL without CLI metadata": ({"lib/net10.0/Native.dll": b"MZ" + bytes(200)}, "lib/net10.0/Native.dll",
                                           "no CLI metadata"),
            "an entry over the size cap": ({"lib/net10.0/Big.dll": cli_pe() + bytes(4096)}, None, "per-entry cap"),
            "a listed path the package lacks": ({}, "lib/net10.0/Missing.dll", "not in the package"),
        }
        for name, (extra, listed, why) in hostile.items():
            with self.subTest(name), unittest.mock.patch.object(csdeps, "MAX_FILE", 2048):
                body = corpus_nupkg("Fixture.Pkg", "1.0.0", extra)
                self.route("Fixture.Pkg", "1.0.0", body)
                lock = self.tmp / "c.lock"
                paths = ("lib/net10.0/Fixture.dll",) + ((listed,) if listed else ())
                lock.write_text(lock_line("Fixture.Pkg", "1.0.0", body, paths=paths) + "\n")
                rc, err = self.fetch(lock, dest)
                self.assertEqual(rc, 1, err)
                self.assertIn("error: Fixture.Pkg 1.0.0: ", err)
                self.assertIn(why, err)
                self.assertEqual(self.tree(dest), before)
                self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), ["c.lock", "deps"])
        with self.subTest("an entry name that is not UTF-8"):
            body = corpus_nupkg("Fixture.Pkg", "1.0.0", {"lib/net10.0/X\u00e9.dll": cli_pe()})
            self.assertEqual(body.count("X\u00e9".encode()), 2)         # local header and central directory
            body = body.replace("X\u00e9".encode(), b"X\xff\xfe")      # the UTF-8 flag stays set
            self.route("Fixture.Pkg", "1.0.0", body)
            lock = self.tmp / "c.lock"
            lock.write_text(lock_line("Fixture.Pkg", "1.0.0", body) + "\n")
            rc, err = self.fetch(lock, dest)
            self.assertEqual(rc, 1, err)
            self.assertIn("error: Fixture.Pkg 1.0.0: an entry name that is not UTF-8 (C39)\n", err)
            self.assertNotIn("Traceback", err)
            self.assertEqual(self.tree(dest), before)
            self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), ["c.lock", "deps"])

    def test_CS_S60_a_file_changed_after_fetch_fails_verify_and_moves_the_digest(self):
        one, two = corpus_nupkg("Fixture.One", "1.0.0"), corpus_nupkg("Fixture.Two", "2.0.0")
        self.route("Fixture.One", "1.0.0", one)
        self.route("Fixture.Two", "2.0.0", two)
        lock = self.tmp / "c.lock"
        lock.write_text(lock_line("Fixture.One", "1.0.0", one) + "\n"
                        + lock_line("Fixture.Two", "2.0.0", two, paths=("lib/net10.0/Fixture.dll",
                                                                         "lib/netstandard2.0/Fixture.dll")) + "\n")
        dest = self.tmp / "btcpay"
        rc, err = self.fetch(lock, dest)
        self.assertEqual(rc, 0, err)
        cli = lambda *a: subprocess.run([PY, "-I", str(ROOT / "tools/csdeps.py"), *a], capture_output=True, text=True)  # noqa: E731
        r = cli("verify", str(lock), str(dest))
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", "btcpay: 2 packages verified\n"))
        r = cli("digest", str(dest))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertRegex(r.stdout, r"\A[0-9a-f]{64}\n\Z")
        before = r.stdout
        self.assertEqual(cli("digest", str(dest)).stdout, before)
        dll = dest / "fixture.two" / "2.0.0" / "pack" / "lib" / "netstandard2.0" / "Fixture.dll"
        good = dll.read_bytes()
        dll.write_bytes(good[:-1] + bytes([good[-1] ^ 1]))
        r = cli("verify", str(lock), str(dest))
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertEqual(r.stderr, "error: Fixture.Two 2.0.0: lib/netstandard2.0/Fixture.dll has an exec bit or changed "
                                   "since fetch\n")
        self.assertNotEqual(cli("digest", str(dest)).stdout, before)
        dll.write_bytes(good)
        self.assertEqual(cli("digest", str(dest)).stdout, before)
        # a manifest rewritten to match the changed file still fails: it is bound to the package
        manifest = dest / "fixture.two" / "2.0.0" / "manifest"
        text = manifest.read_text()
        dll.write_bytes(good + b"x")
        manifest.write_text(text.replace(hashlib.sha256(good).hexdigest(), hashlib.sha256(good + b"x").hexdigest()))
        r = cli("verify", str(lock), str(dest))
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("error: Fixture.Two 2.0.0: the manifest differs from the lock line and its package", r.stderr)

    def test_CS_S61_an_interrupted_or_failed_fetch_leaves_the_old_tree(self):
        one, two = corpus_nupkg("Fixture.One", "1.0.0"), corpus_nupkg("Fixture.Two", "2.0.0")
        self.route("Fixture.One", "1.0.0", one)
        lock = self.tmp / "c.lock"
        lock.write_text(lock_line("Fixture.One", "1.0.0", one) + "\n" + lock_line("Fixture.Two", "2.0.0", two) + "\n")
        dest, before = self.old_tree()
        rc, err = self.fetch(lock, dest)                        # the second package: HTTP 404
        self.assertEqual(rc, 1, err)
        self.assertIn("error: Fixture.Two 2.0.0: HTTP 404", err)
        self.assertEqual(self.tree(dest), before)
        self.route("Fixture.Two", "2.0.0", two)
        real, calls = csdeps._get, []

        def interrupted(*a, **k):
            calls.append(a[0])
            if len(calls) == 2:
                raise KeyboardInterrupt
            return real(*a, **k)
        with unittest.mock.patch.object(csdeps, "_get", interrupted), self.assertRaises(KeyboardInterrupt):
            self.fetch(lock, dest)
        self.assertEqual(len(calls), 2)
        self.assertEqual(self.tree(dest), before)
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), ["c.lock", "deps"])
        rc, err = self.fetch(lock, dest)
        self.assertEqual(rc, 0, err)
        self.assertEqual(sorted(p.name for p in dest.iterdir()), ["fixture.one", "fixture.two"])


class MakeDeps(unittest.TestCase):
    """make csharp-deps (C116 (8)): every corpus of CSHARP_CORPORA has its lock"""

    def test_CS_S60_make_csharp_deps_refuses_a_corpus_without_a_lock_before_any_fetch(self):
        with tempfile.TemporaryDirectory() as d:
            locks, deps = pathlib.Path(d, "locks"), pathlib.Path(d, "deps")
            locks.mkdir()
            for f in ("btcpay.lock", "btcpay.projects"):
                shutil.copyfile(ROOT / "tools/oracle/csharp/deps" / f, locks / f)
            # PYTHON: the .venv's own base interpreter, so the Makefile's version check (C53) keeps
            # .venv instead of refusing the bare PATH's python3
            r = subprocess.run(["make", "-C", str(ROOT), "csharp-deps", f"PYTHON={sys._base_executable}",
                                f"CSHARP_LOCKS={locks}", f"CSHARP_DEPS={deps}",
                                "CSHARP_CORPORA=btcpay ghost"], env={"PATH": "/usr/bin:/bin"}, capture_output=True,
                               text=True, timeout=600)
            self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn(f"error: corpus ghost has no lock {locks}/ghost.lock (CSHARP_CORPORA)\n", r.stderr)
            self.assertNotIn("packages verified", r.stdout + r.stderr)
            self.assertFalse(deps.exists())


class Hostile(unittest.TestCase):
    """adversarial QA of slice 1 (F2, F3): a kept DLL in any letter case, a DTD in any encoding"""

    def test_CS_S7_a_kept_dll_in_any_letter_case_needs_cli_metadata(self):
        for name in ("Evil.dll", "Evil.DLL", "Evil.Dll", "Evil.dLL"):
            with self.subTest(name), tempfile.TemporaryDirectory() as d:
                p = os.path.join(d, "x.nupkg")
                pathlib.Path(p).write_bytes(nupkg("net5.0", {f"ref/net5.0/{name}": b"not a PE image"}))
                with self.assertRaisesRegex(csdeps.FetchError, "no CLI metadata"):
                    csdeps.extract(p, os.path.join(d, "pack"), "net5.0")

    def test_CS_S92_a_nuspec_dtd_is_refused_in_any_encoding(self):
        doc = ('<?xml version="1.0" encoding="{enc}"?><!DOCTYPE package [<!ENTITY u "https://github.com/dotnet/dotnet">]>'
               '<package><metadata><repository url="&u;" commit="' + "a" * 40 + '"/></metadata></package>')
        for enc, codec in (("UTF-8", "utf-8"), ("UTF-16", "utf-16"), ("UTF-16LE", "utf-16-le"), ("UTF-16BE", "utf-16-be")):
            with self.subTest(enc), tempfile.TemporaryDirectory() as d:
                p = os.path.join(d, "x.nupkg")
                with zipfile.ZipFile(p, "w") as z:
                    body = doc.format(enc=enc).encode(codec)
                    z.writestr("X.nuspec", (b"\xff\xfe" if codec == "utf-16-le" else b"\xfe\xff" if codec == "utf-16-be" else b"") + body)
                with self.assertRaisesRegex(csdeps.FetchError, "DTD"):
                    csdeps.nuspec_repository(p)
        # a nuspec with no DTD still gives its repository
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x.nupkg")
            with zipfile.ZipFile(p, "w") as z:
                z.writestr("X.nuspec", '<?xml version="1.0" encoding="UTF-16"?><package><metadata><repository '
                                       'url="https://github.com/dotnet/dotnet" commit="{}"/></metadata></package>'
                           .format("a" * 40).encode("utf-16"))
            self.assertEqual(csdeps.nuspec_repository(p), ("https://github.com/dotnet/dotnet", "a" * 40))


class Signatures(unittest.TestCase):
    """S84 (C83, C98): `launch.py verify-pack`, one trusted signer per run, judged by exit status"""

    AUTHOR = "9A1B131BEE0605433056A4EA3815478A8E177961A968C6C0027C1093D1FEB630"
    REPO = "1F4B311D9ACC115C8DC8018B5A49E00FCE6DA8E2855F9F014CA6F34570BC482D"

    def verify(self, nupkg, role, fp):
        p = subprocess.run([PY, "-I", str(CS / "launch.py"), "verify-pack", "--dotnet", DOTNET, "--nupkg", str(nupkg),
                            "--role", role, "--fingerprint", fp], capture_output=True, text=True, timeout=600)
        return p.returncode, p.stderr

    def test_CS_S84_only_the_recorded_signers_verify_and_the_jail_has_no_network(self):
        require(self, sdk=SDK)
        # the jail: verify-pack's profile denies the network and adds the trust agent alone
        sys.path.insert(0, str(CS))
        import launch
        with tempfile.TemporaryDirectory() as d:
            text = launch.profile(pathlib.Path(d), mach=True).read_text()
            plain = launch.profile(pathlib.Path(d), mach=False).read_text()
        self.assertIn("(deny network*)", text)
        self.assertNotIn("(allow network", text)
        self.assertEqual([s for s in text.splitlines() if "mach-lookup" in s],
                         ['(allow mach-lookup (global-name "com.apple.trustd.agent"))'])
        self.assertNotIn("mach-lookup", plain)
        # packages no recorded signer signed (fixtures/csharp-map/signed/make-signed.sh)
        for name, path in (("re-signed with a self-made certificate", FIX / "self-signed.nupkg"),
                           ("a subject holding the recorded fingerprint's text", FIX / "subject-fingerprint.nupkg")):
            for role, fp in (("author", self.AUTHOR), ("repository", self.REPO)):
                with self.subTest(name, role=role):
                    rc, err = self.verify(path, role, fp)
                    self.assertEqual(rc, 1, err)
                    self.assertIn(f"launch.py: verify-pack: dotnet nuget verify exited", err)
        require(self, packs=PACKS_)
        for pid in (csdeps.NETCORE, csdeps.ASPNET):
            for role, fp in (("author", self.AUTHOR), ("repository", self.REPO)):
                with self.subTest(pid=pid, role=role):
                    rc, err = self.verify(genuine(pid, "11.0.0"), role, fp)
                    self.assertEqual((rc, err), (0, ""))
        nc = genuine(csdeps.NETCORE, "11.0.0")
        with tempfile.TemporaryDirectory() as d:
            d = pathlib.Path(d)
            rezip(nc, d / "added.nupkg", add={"ref/net11.0/Extra.txt": b"added after signing\n"})
            rezip(nc, d / "stripped.nupkg", drop={".signature.p7s"})
            for name, path, role, fp in (("swapped: the author run with the repository's fingerprint", nc, "author", self.REPO),
                                         ("swapped: the repository run with the author's fingerprint", nc, "repository", self.AUTHOR),
                                         ("one file added", d / "added.nupkg", "author", self.AUTHOR),
                                         ("one file added", d / "added.nupkg", "repository", self.REPO),
                                         ("the signature stripped", d / "stripped.nupkg", "author", self.AUTHOR),
                                         ("the signature stripped", d / "stripped.nupkg", "repository", self.REPO)):
                with self.subTest(name, role=role):
                    rc, err = self.verify(path, role, fp)
                    self.assertEqual(rc, 1, err)
                    self.assertIn(f"launch.py: verify-pack: dotnet nuget verify exited", err)


if __name__ == "__main__":
    unittest.main()
