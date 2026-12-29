#!/usr/bin/env bash
# Makes the two signed fixture packages of csharp-map S84 (tests/tools/test_csdeps.py), by hand,
# once; the outputs are committed and this is not run by any test:
#   self-signed.nupkg          a package signed with a self-made certificate
#   subject-fingerprint.nupkg  the same, its certificate's subject CN the recorded author
#                              fingerprint of pack-signers.txt (a signer whose subject holds a
#                              recorded fingerprint's text)
# Each key and certificate is made in a temporary directory and deleted; no timestamp server is
# used, so nothing reaches the network. Run from the repository root:
#   bash tests/tools/fixtures/csharp-map/signed/make-signed.sh /usr/local/share/dotnet/dotnet
set -euo pipefail
dotnet=${1:?usage: make-signed.sh <the pinned dotnet>}
out=$(cd "$(dirname "$0")" && pwd)
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
mkdir "$tmp/home"
cat > "$tmp/Csmap.Fixture.Signed.nuspec" <<'NUSPEC'
<?xml version="1.0" encoding="utf-8"?>
<package xmlns="http://schemas.microsoft.com/packaging/2013/05/nuspec.xsd">
  <metadata>
    <id>Csmap.Fixture.Signed</id>
    <version>1.0.0</version>
    <authors>csharp-map</authors>
    <description>csharp-map S84 fixture: a package no recorded signer signed</description>
  </metadata>
</package>
NUSPEC
python3 -I - "$tmp" <<'PY'
import sys, zipfile
d = sys.argv[1]
with zipfile.ZipFile(f"{d}/plain.nupkg", "w", zipfile.ZIP_DEFLATED) as z:
    for name, data in (("Csmap.Fixture.Signed.nuspec", open(f"{d}/Csmap.Fixture.Signed.nuspec", "rb").read()),
                       ("[Content_Types].xml", b'<?xml version="1.0" encoding="utf-8"?><Types xmlns="http://schemas.'
                        b'openxmlformats.org/package/2006/content-types"><Default Extension="nuspec" ContentType='
                        b'"application/octet" /><Default Extension="txt" ContentType="application/octet" /></Types>'),
                       ("readme.txt", b"csharp-map S84 fixture\n")):
        info = zipfile.ZipInfo(name, (2026, 12, 20, 0, 0, 0))
        info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, data)
PY
sign() {   # <subject CN> <output name>
  printf '[req]\ndistinguished_name=dn\nx509_extensions=ext\nprompt=no\n[dn]\nCN=%s\n[ext]\nkeyUsage=critical,digitalSignature\nextendedKeyUsage=codeSigning\nbasicConstraints=critical,CA:FALSE\n' "$1" > "$tmp/c.cnf"
  openssl req -x509 -newkey rsa:2048 -nodes -keyout "$tmp/k.pem" -out "$tmp/c.pem" -days 36500 -sha256 -config "$tmp/c.cnf" 2>/dev/null
  openssl pkcs12 -export -inkey "$tmp/k.pem" -in "$tmp/c.pem" -out "$tmp/c.pfx" -passout pass:fixture
  cp "$tmp/plain.nupkg" "$tmp/$2"
  env -i PATH=/usr/bin:/bin HOME="$tmp/home" DOTNET_CLI_HOME="$tmp/home" DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_NOLOGO=1 \
    DOTNET_SKIP_FIRST_TIME_EXPERIENCE=1 "$dotnet" nuget sign "$tmp/$2" --certificate-path "$tmp/c.pfx" \
    --certificate-password fixture --allow-untrusted-root --overwrite > "$tmp/sign.log" 2>&1 || { cat "$tmp/sign.log" >&2; exit 1; }
  unzip -l "$tmp/$2" | grep -q '\.signature\.p7s$' || { echo "error: $2 has no signature" >&2; exit 1; }
  cp "$tmp/$2" "$out/$2"
  rm -f "$tmp/k.pem" "$tmp/c.pfx"
}
sign "csharp-map fixture signer" self-signed.nupkg
sign "9A1B131BEE0605433056A4EA3815478A8E177961A968C6C0027C1093D1FEB630" subject-fingerprint.nupkg
shasum -a 256 "$out"/*.nupkg
