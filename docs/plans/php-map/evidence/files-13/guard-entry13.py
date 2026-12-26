#!/usr/bin/env python3
"""php-map slice 13 (judgement call 5): what group 13's guard points change in tools/compose.py's one
guard query, entrypoint-guard (q_entrypoint_guard), per corpus (guard-entry12.py, with group 13's
guard apis in place of the ldap binds).

Usage (from the repository root): python3 guard-entry13.py <name> <poi.jsonl> [...]
For each corpus: group 13's guard sites (guard points whose api is in GUARDS), the functions holding
them, the entrypoint functions holding one, and entrypoint-guard's function count as classified,
without group 13's guard points, and without only the password checks (+overlay, the regress's
default, and --map-only); fix round 1 adds the three whole-message verdicts, the count without them
(the first run's) and the count were the raw signature primitives guards too. Refuses a records file with no points."""
import argparse, sys, types
sys.path.insert(0, "tools")
import compose

GUARDS = {"hash.hash_equals", "sodium.sodium_memcmp", "standard.password_verify",
          "sodium.sodium_crypto_pwhash_str_verify", "sodium.sodium_crypto_pwhash_scryptsalsa208sha256_str_verify",
          "openssl.openssl_x509_checkpurpose",
          # fix round 1 (judgement call 5): the whole-message verdicts
          "openssl.openssl_pkcs7_verify", "openssl.openssl_cms_verify", "sodium.sodium_crypto_auth_verify"}
FIX1 = {"openssl.openssl_pkcs7_verify", "openssl.openssl_cms_verify", "sodium.sodium_crypto_auth_verify"}
# the alternative fix round 1 did not take: the raw signature primitives as guards too (their crypto points)
PRIMS = {"openssl.openssl_verify", "openssl.openssl_x509_verify", "openssl.openssl_spki_verify",
         "sodium.sodium_crypto_sign_open", "sodium.sodium_crypto_sign_verify_detached"}
PASSWORD = {"standard.password_verify", "sodium.sodium_crypto_pwhash_str_verify",
            "sodium.sodium_crypto_pwhash_scryptsalsa208sha256_str_verify"}
ap = argparse.ArgumentParser()
ap.add_argument("pairs", nargs="+")
a = ap.parse_args()
if len(a.pairs) % 2:
    sys.exit("error: give <name> <poi.jsonl> pairs")
q = types.SimpleNamespace(facet=None, all_sources=False)
for name, path in zip(a.pairs[::2], a.pairs[1::2]):
    for map_only in (False, True):
        pts = compose.load(path, False, map_only)
        if not pts:
            sys.exit(f"error: {path}: no points")
        tag = f"{name} {'map' if map_only else '+overlay'}"
        g = compose.by_function(pts)
        g13 = [r for r in pts if compose.role(r) == "guard" and r["labels"]["api"] in GUARDS]
        pw = [r for r in g13 if r["labels"]["api"] in PASSWORD]
        sites = sorted({(r["where"]["file"], r["where"]["line"], r["labels"]["api"]) for r in g13})
        fns = {k for k, rs in g.items() if any(r in g13 for r in rs)}
        ep_fns = {k: sorted({r["labels"]["api"] for r in rs if compose.role(r) == "entrypoint"}) for k, rs in g.items()}
        ep_fns = {k: v for k, v in ep_fns.items() if v}
        both = fns & set(ep_fns)
        with_ = len(compose.q_entrypoint_guard(g, q))
        without = len(compose.q_entrypoint_guard(compose.by_function([r for r in pts if r not in g13]), q))
        without_pw = len(compose.q_entrypoint_guard(compose.by_function([r for r in pts if r not in pw]), q))
        fx = [r for r in g13 if r["labels"]["api"] in FIX1]
        without_fix1 = len(compose.q_entrypoint_guard(compose.by_function([r for r in pts if r not in fx]), q))
        prim_fns = {k for k, rs in g.items() if any(compose.role(r) == "crypto" and r["labels"]["api"] in PRIMS for r in rs)}
        with_prims = len([k for k, _ in compose.q_entrypoint_guard(g, q) if k not in prim_fns])
        print(f"{tag}: group-13 guard points {len(sites)} in {len(fns)} functions; entrypoint functions {len(ep_fns)}; "
              f"holding both {len(both)}; entrypoint-guard {with_} as classified, {without} without group 13's guard points, "
              f"{without_pw} without the password checks only, {without_fix1} without fix round 1's three (the first run's); "
              f"functions holding a raw signature primitive {len(prim_fns)}, entrypoint-guard {with_prims} were they guards")
        for f, l, api in sites:
            print(f"  guard {f}:{l} {api}")
        for k in sorted(both):
            print(f"  entrypoint and guard {k[0]}:{k[2]} {k[1]}: {', '.join(ep_fns[k])}")
