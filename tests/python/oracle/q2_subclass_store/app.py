import subprocess
from typing import Any, Callable
def mine(*a: Any) -> None: ...
class P(subprocess.Popen):
    communicate: Callable[..., Any]
class R(P):
    def __init__(self) -> None:
        self.communicate = mine
def f(r: R) -> None:
    r.communicate(b"x")
