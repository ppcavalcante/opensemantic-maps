import subprocess, dataclasses
from typing import Any, Callable
def mine(*a: Any) -> None: ...
class P(subprocess.Popen):
    communicate: Callable[..., Any]
    def __init__(self) -> None:
        self.communicate = mine
@dataclasses.dataclass
class Q(subprocess.Popen):
    communicate: Callable[..., Any]
def f(p: P, q: Q) -> None:
    p.communicate(b"x")
    q.communicate(b"x")
