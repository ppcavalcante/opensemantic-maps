"""probe-6: the hand-fixture changes the Fix 1 + Fix 2 variant needs (measured by
fixture_diff.py and the C44 shape unit test), applied in the worktree."""
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
p = ROOT / "tests/python/poi-source.py"
L = p.read_text().split("\n")
drop = {18: ["io-IOBase-read", "io-RawIOBase-read"], 24: ["io-IOBase-read", "io-RawIOBase-read"],
        30: ["io-IOBase-read", "io-RawIOBase-read"], 35: ["io-IOBase-read", "io-RawIOBase-read"],
        43: ["io-IOBase-read", "typing-IO-read"],
        51: ["io-FileIO-read", "io-IOBase-read", "io-RawIOBase-read", "io-TextIOBase-read", "typing-IO-read"]}
for n, ds in drop.items():
    pre, ids = L[n - 1].split("# ruleid: ")
    old = ids.split(", ")
    keep = [i for i in old if not any(i.endswith("--" + d) for d in ds)]
    assert len(keep) == len(old) - len(ds), n
    L[n - 1] = pre + "# ruleid: " + ", ".join(keep)
p.write_text("\n".join(L))
s = ROOT / "tests/python/shapes/method_ctor_guarded.py"
t = s.read_text()
t2 = t.replace("def local(db, q):", "def local(db: sqlite3.Connection, q):") \
      .replace("def chained(db, q):", "def chained(db: sqlite3.Connection, q):")
assert t2 != t
s.write_text(t2)
print("applied")
