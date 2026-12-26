import subprocess
from typing import Any, Callable
def mine(*a: Any) -> None: ...
class P(subprocess.Popen):
    communicate: Callable[..., Any]
    def __init__(self) -> None:
        def inner() -> None:
            self.communicate = mine
        inner()
    def g(self) -> None:
        self.communicate(b"x")
