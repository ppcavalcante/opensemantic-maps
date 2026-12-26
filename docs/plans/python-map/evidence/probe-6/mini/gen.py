"""probe-6: emit the matching bodies of a few member entries as one rules file."""
import json, sys
sys.path.insert(0, "build")
import common  # noqa: E402
from lang import python as lp  # noqa: E402

S = common.load_surface("coverage/python-api-surface.txt")
I = lp.Index(S)
via = tuple(sys.argv[1].split(",")) if len(sys.argv) > 1 else ("ctor",)
rules = []
for api, role in [("sqlite3.Cursor.execute", "sink"), ("pathlib.Path.exists", "source"), ("pathlib.Path.copy", "sink")]:
    rules.append({"id": api.replace(".", "-"), "languages": ["python"], "severity": "INFO",
                  "message": api, **lp.matching(S[api], {"role": role, "facet": "x"}, I, via)})
print(json.dumps({"rules": rules}))
