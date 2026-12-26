import subprocess
from typing import Any, Callable
class P(subprocess.Popen):
    communicate: Callable[..., Any]
def f(p: P, q: subprocess.Popen) -> None:
    p.communicate(b"x")
    q.communicate(b"x")
