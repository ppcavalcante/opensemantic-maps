import dataclasses
import subprocess
from typing import Any, Callable, ClassVar
class P(subprocess.Popen):
    communicate: ClassVar[Callable[..., Any]]
def f(p: P) -> None:
    p.communicate(b"x")


@dataclasses.dataclass
class D(subprocess.Popen):
    communicate: ClassVar[Callable[..., Any]]


def g(d: D) -> None:
    d.communicate(b"x")
