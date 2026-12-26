import http.server
import os
import pathlib
import sqlite3

import requests
from helper import get_conn


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        self.rfile.read(1)


def main(c: sqlite3.Connection, q: str) -> None:
    os.environ.get("A")
    pathlib.Path.home()
    sqlite3.connect("db").execute(q)
    x = sqlite3.connect("db")
    x.execute(q)
    y: sqlite3.Connection = get_conn()
    y.execute(q)
    c.execute(q)
    get_conn().execute(q)
    z = get_conn()
    z.execute(q)
    list(map(lambda k: k.execute(q), [c]))
    requests.get(q)
    with open("f") as f:
        f.read()
