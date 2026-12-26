"""Read the issuer fields of an ASCII-armored OpenPGP v4 signature, without gpg.

Usage: python3 -I sigpacket.py phpstan.phar.asc
This does NOT verify the signature; it only reports what the packet claims.
"""
import base64, sys, datetime
lines = open(sys.argv[1]).read().splitlines()
body = [l for l in lines[lines.index('') + 1:] if l and not l.startswith('=') and not l.startswith('-----')]
data = base64.b64decode(''.join(body))
tag = data[0]
assert tag & 0x80, 'not a packet'
if tag & 0x40:
    ptype = tag & 0x3f; off = 1
    l0 = data[off]
    if l0 < 192: plen = l0; off += 1
    elif l0 < 224: plen = ((l0 - 192) << 8) + data[off + 1] + 192; off += 2
    else: plen = int.from_bytes(data[off + 1:off + 5], 'big'); off += 5
else:
    ptype = (tag >> 2) & 0xf; lt = tag & 3
    n = [1, 2, 4][lt]; plen = int.from_bytes(data[1:1 + n], 'big'); off = 1 + n
p = data[off:off + plen]
print('packet type', ptype, '(2 = signature)')
ver, sigtype, pk, h = p[0], p[1], p[2], p[3]
print('version', ver, 'sigtype', hex(sigtype), 'pubkey-algo', pk, 'hash-algo', h)
hl = int.from_bytes(p[4:6], 'big'); hashed = p[6:6 + hl]
ul = int.from_bytes(p[6 + hl:8 + hl], 'big'); unhashed = p[8 + hl:8 + hl + ul]
def subs(b, where):
    i = 0
    while i < len(b):
        l = b[i]
        if l < 192: sl = l; i += 1
        elif l < 255: sl = ((l - 192) << 8) + b[i + 1] + 192; i += 2
        else: sl = int.from_bytes(b[i + 1:i + 5], 'big'); i += 5
        st = b[i] & 0x7f; v = b[i + 1:i + sl]; i += sl
        if st == 2: print(where, 'creation', datetime.datetime.fromtimestamp(int.from_bytes(v, 'big'), datetime.timezone.utc).isoformat())
        elif st == 16: print(where, 'issuer key id', v.hex().upper())
        elif st == 33: print(where, 'issuer fingerprint (v%d)' % v[0], v[1:].hex().upper())
        else: print(where, 'subpacket', st, v.hex())
subs(hashed, 'hashed'); subs(unhashed, 'unhashed')
