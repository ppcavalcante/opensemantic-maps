import logging.handlers
import shlex as sh
from zipfile import ZipFile


def local() -> None:
    import sqlite3
    sqlite3.connect("db").execute("select 1")


logging.getLogger().info("x")
ZipFile("a.zip").namelist()
sh.shlex("x").get_token()
