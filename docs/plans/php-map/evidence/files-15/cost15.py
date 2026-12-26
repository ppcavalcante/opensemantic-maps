#!/usr/bin/env python3
"""php-map slice 15 (judgement calls 4-8, measured before deciding): what group 15's labels, and the
alternatives not taken, change in tools/compose.py's queries, per corpus. The records are slice 14's
witness regress (the start commit's map, overlay included) plus one scan of a scratch map holding group 15's
mapped entries and the alternatives (scan-results/php-map/fix15/alt/, made by the slice's edit script from
files-15/alt15.py's list; map points only, no overlay). Sets, by role and api:
  coerce   group 15's sanitizer/type-coerce points (intval, floatval, doubleval, settype, hexdec, octdec,
           bindec, gmp_init, new GMP, new BcMath\\Number, NumberFormatter's parse)
  addsl    addslashes's sanitizer/escape-sql points
  san15    every group-15 sanitizer point as classified (coerce, addsl, mb_ereg*, isSuspicious)
  sink15   every group-15 sink point as classified
  typechk  alternative: is_numeric, is_int and the other is_* and ctype_* (and mb_check_encoding) as sanitizer/allowlist
  member   alternative: in_array, array_search, array_key_exists, key_exists, array_keys as sanitizer/allowlist
  cb       alternative: array_map, array_filter, array_walk(_recursive), array_reduce, usort, uasort, uksort,
           array_find(_key), array_any, array_all, iterator_apply and the callback filter iterators as sink/reflection
  boolval  alternative: boolval as sanitizer/type-coerce
Prints, +overlay and map alone: sink-sanitizer's and source-sink's function counts for each set added or removed,
and (+overlay) the functions each sanitizer set alone takes off sink-sanitizer and the functions cb alone adds
to source-sink.
Usage (from the repository root): python3 cost15.py <name> <base poi.jsonl> <alt poi.jsonl> [...]
Refuses a records file with no points."""
import sys, types
sys.path.insert(0, "tools")
import compose

ALT_TYPE = {f"standard.{f}" for f in "is_numeric is_int is_integer is_long is_float is_double is_string is_array is_bool is_null is_scalar".split()} \
    | {f"ctype.ctype_{f}" for f in "alnum alpha cntrl digit graph lower print punct space upper xdigit".split()} | {"mbstring.mb_check_encoding"}
ALT_MEM = {f"standard.{f}" for f in "in_array array_search array_key_exists key_exists array_keys".split()}
ALT_CB = {f"standard.{f}" for f in "array_map array_filter array_walk array_walk_recursive array_reduce usort uasort uksort array_find array_find_key array_any array_all".split()} \
    | {"SPL.iterator_apply", "SPL.CallbackFilterIterator", "SPL.RecursiveCallbackFilterIterator"}
COERCE = {f"standard.{f}" for f in "intval floatval doubleval settype hexdec octdec bindec".split()} \
    | {"gmp.gmp_init", "gmp.GMP", "bcmath.BcMath\\Number", "intl.NumberFormatter.parse", "intl.NumberFormatter.parseCurrency", "intl.numfmt_parse", "intl.numfmt_parse_currency"}


def cat(r):
    role, api = compose.role(r), r["labels"]["api"]
    if role == "sanitizer" and api in ALT_TYPE:
        return "typechk"
    if role == "sanitizer" and api in ALT_MEM:
        return "member"
    if role == "sink" and api in ALT_CB:
        return "cb"
    if api == "standard.boolval":
        return "boolval"
    if role == "sanitizer" and api in COERCE:
        return "coerce"
    if role == "sanitizer" and api == "standard.addslashes":
        return "addsl"
    if role == "sanitizer":
        return "san15"
    if role == "sink":
        return "sink15"
    return "other15"


def main():
    pairs = sys.argv[1:]
    if not pairs or len(pairs) % 3:
        sys.exit(__doc__)
    q = types.SimpleNamespace(facet=None, all_sources=False)
    key = lambda k: f"{k[0]}:{k[2]} {k[1]}"
    for i in range(0, len(pairs), 3):
        name, base_p, alt_p = pairs[i:i + 3]
        for map_only in (False, True):
            base = compose.load(base_p, False, map_only)
            alt = compose.load(alt_p, False, map_only)
            if not base or not alt:
                sys.exit(f"error: {base_p} or {alt_p}: no points")
            tag = f"{name} {'map' if map_only else '+overlay'}"
            c = {}
            for r in alt:
                c.setdefault(cat(r), []).append(r)
            counts = {k: len(v) for k, v in sorted(c.items())}
            dec = base + [r for k in ("coerce", "addsl", "san15", "sink15", "other15") for r in c.get(k, [])]
            ss = lambda pts: {k for k, _ in compose.q_source_sink(compose.by_function(pts), q)}
            sk = lambda pts: {k for k, _ in compose.q_sink_sanitizer(compose.by_function(pts), q)}
            drop = lambda pts, *ks: [r for r in pts if not (r in [x for k in ks for x in c.get(k, [])])]
            ids = lambda *ks: {id(x) for k in ks for x in c.get(k, [])}
            without = lambda pts, *ks: [r for r in pts if id(r) not in ids(*ks)]
            plus = lambda pts, *ks: pts + [x for k in ks for x in c.get(k, [])]
            print(f"{tag}: group-15 and alternative points by set {counts}")
            S = {
                "start map (slice 14)": sk(base),
                "as classified": sk(dec),
                "without coerce": sk(without(dec, "coerce")),
                "without addsl": sk(without(dec, "addsl")),
                "without any group-15 sanitizer": sk(without(dec, "coerce", "addsl", "san15")),
                "+typechk": sk(plus(dec, "typechk")),
                "+member": sk(plus(dec, "member")),
                "+typechk +member": sk(plus(dec, "typechk", "member")),
                "+boolval": sk(plus(dec, "boolval")),
            }
            print(f"  sink-sanitizer: " + "; ".join(f"{k} {len(v)}" for k, v in S.items()))
            T = {
                "start map (slice 14)": ss(base),
                "as classified": ss(dec),
                "without group-15 sinks": ss(without(dec, "sink15")),
                "+cb": ss(plus(dec, "cb")),
            }
            print(f"  source-sink: " + "; ".join(f"{k} {len(v)}" for k, v in T.items()))
            if not map_only:
                for k in sorted(S["without coerce"] - S["as classified"]):
                    print(f"  cleared by coerce alone: {key(k)}")
                for k in sorted(S["without addsl"] - S["as classified"]):
                    print(f"  cleared by addsl alone: {key(k)}")
                for k in sorted(S["as classified"] - S["+typechk"]):
                    print(f"  cleared by typechk alone: {key(k)}")
                for k in sorted(S["as classified"] - S["+member"]):
                    print(f"  cleared by member alone: {key(k)}")
                for k in sorted(T["+cb"] - T["as classified"]):
                    print(f"  added by cb: {key(k)}")
                for k in sorted(T["as classified"] - T["start map (slice 14)"]):
                    print(f"  added by group 15 as classified: {key(k)}")


if __name__ == "__main__":
    main()
