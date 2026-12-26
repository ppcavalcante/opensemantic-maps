"""probe-6: JSON size of a few matching bodies under the current PROBE6."""
import json, os, sys
sys.path.insert(0, "build")
import common  # noqa: E402
from lang import python as lp  # noqa: E402

S = common.load_surface("coverage/python-api-surface.txt")
I = lp.Index(S)
for api, role in [("builtins.str.format", "propagator"), ("io.IOBase.read", "source"),
                  ("typing.IO.write", "sink"), ("sqlite3.Cursor.execute", "sink")]:
    body = lp.matching(S[api], {"role": role, "facet": "x"}, I, ("ctor", "typed"))
    print(f"PROBE6={os.environ.get('PROBE6', '')!r:6} {api:28} {len(json.dumps(body)) // 1000:6} KB")
