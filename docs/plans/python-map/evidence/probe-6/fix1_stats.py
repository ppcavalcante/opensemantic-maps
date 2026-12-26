"""probe-6: what FIX1 removes. For every mapped member entry of maps/python.yaml,
the public subclasses whose MRO resolves the member elsewhere (dropped from the
typed/ctor/holder receiver sets), and the C3 failures over every surface class.
Run with PROBE6=1."""
import sys
sys.path.insert(0, "build")
import common, yaml  # noqa: E402
from lang import python as lp  # noqa: E402

S = common.load_surface("coverage/python-api-surface.txt")
I = lp.Index(S)
classes = [s for s, v in S.items() if v.kind == "class"]
for c in classes:
    I.mro(c)
print(f"surface classes {len(classes)}; C3 failures {len(I.c3_failures)}: {sorted(I.c3_failures)}")
ents = yaml.safe_load(open("maps/python.yaml"))["entries"]
n = changed = 0
for e in ents:
    sym = S.get(e["api"])
    if not sym or sym.kind not in lp.MEMBER_KINDS:
        continue
    n += 1
    t = lp.owner_id(sym)
    full, kept = I.subclasses(t), I.subs_for(t, sym.member)
    drop = [s for s in full if s not in kept]
    cf, ck = I.ctors(t), I.ctors(t, sym.member)
    if drop:
        changed += 1
        print(f"{e['api']}: subclasses {len(full)}->{len(kept)}, ctors {len(cf)}->{len(ck)}; dropped {drop}")
print(f"member entries {n}; with a dropped subclass {changed}")
