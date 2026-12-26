import http.server
import os
import sys


def plain(a: int, b: str) -> str:
    return f"{a} {b!r}"


def nested_spec(x: int, w: int) -> str:
    return f"{x:>{w}}"


def multi(a: int, b: str, c: float) -> str:
    return f"""first {a}
second {b!s}
third {c:.2f} {a!a}"""


class Handler(http.server.BaseHTTPRequestHandler):
    def where(self) -> str:
        return f"a{self.path}b"


def inside() -> str:
    return f"{os.getcwd()} {sys.argv}"


def real_join_inside(sep: str, xs: list[str]) -> str:
    return f"a{sep.join(xs)}b"


def real_join_beside(a: int, xs: list[str]) -> tuple[str, str]:
    return f"x{a}y", ", ".join(xs)
