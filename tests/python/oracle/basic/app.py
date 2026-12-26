import os
import sqlite3
import subprocess
from http.server import BaseHTTPRequestHandler

p = subprocess.Popen(["x"])
p.communicate()
os.path.join("a", "b")
data = open("f").read()
conn = sqlite3.connect("db")
conn.execute("select 1")
sqlite3.connect("db").execute("select 2")


class H(BaseHTTPRequestHandler):
    def do_GET(self):
        body = self.rfile.read(10)
        self.wfile.write(self.path.encode())


def untyped(req, cmd):
    subprocess.run(cmd, shell=True)
    return req.read()


try:
    pass
except ValueError, TypeError:
    pass
t = t"{p}"
import sys
import functools
sys.argv = ["x"]
x = sys.argv
f = os.system
os.environ["A"] = "b"
del sys.argv
(*sys.argv,) = []
with open("f") as sys.stdout:
    pass
sys.stderr.write("x")


@functools.cache
def cached():
    pass
sys.argv += ["x"]
for sys.argv in [[]]:
    pass
