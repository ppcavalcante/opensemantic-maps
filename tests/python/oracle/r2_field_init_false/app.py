import subprocess, dataclasses
from typing import Any, Callable
@dataclasses.dataclass
class Q(subprocess.Popen):
    communicate: Callable[..., Any] = dataclasses.field(init=False)
def f(q: Q) -> None:
    q.communicate(b"x")
