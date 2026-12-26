import subprocess
from typing import Any, Callable
def mine(*a: Any) -> None: ...
class P(subprocess.Popen):
    communicate: Callable[..., Any]
def make() -> P:
    p = P(["x"])
    p.communicate = mine
    return p
make().communicate(b"x")
