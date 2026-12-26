"""probe 1: build + walk the modules live at VERSION on PLATFORM; dump items as JSON.
usage: build_version.py 3.14 [linux]"""
import json, os, sys, time, traceback
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *[os.pardir] * 5))
sys.path.insert(0, os.path.join(REPO, "build"))
sys.path.insert(0, os.path.join(REPO, "tools", "oracle", "python"))
import surface_python as sp, resolve
from mypy.modulefinder import BuildSource

ver = tuple(int(x) for x in sys.argv[1].split("."))
plat = sys.argv[2] if len(sys.argv) > 2 else "linux"
out = {"version": sys.argv[1], "platform": plat}
versions = sp.read_versions()
governed = sp.stub_modules(versions)
live = sorted(m for m, e in governed.items()
              if versions[e][0] <= ver and (versions[e][1] is None or versions[e][1] >= ver))
out["live_modules"] = len(live)
t0 = time.time()
try:
    src = "".join(f"import {m}\n" for m in live)
    res = resolve.build([BuildSource(None, "__surface__", src)], plat, ver)
    t1 = time.time()
    r = resolve.Resolver(res.files)
    items = {i.id: {"kind": i.kind, "aliases": list(i.aliases), "deprecated": i.deprecated}
             for i in r.items(live)}
    t2 = time.time()
    out.update(ok=True, build_s=round(t1 - t0, 1), walk_s=round(t2 - t1, 1), total_s=round(t2 - t0, 1),
               n_items=len(items), missing=sorted(set(live) - res.files.keys()),
               n_errors=len(res.errors), errors_head=res.errors[:10], items=items,
               reachable=sorted(r.reachable))
except BaseException as e:
    out.update(ok=False, total_s=round(time.time() - t0, 1), error=f"{type(e).__name__}: {e}",
               messages=getattr(e, "messages", None), tb=traceback.format_exc()[-3000:])
json.dump(out, open(f"/tmp/sg-probe/items-{sys.argv[1]}-{plat}.json", "w"))
print({k: v for k, v in out.items() if k not in ("items", "reachable", "tb")})
