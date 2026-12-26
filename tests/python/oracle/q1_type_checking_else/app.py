import subprocess
from typing import TYPE_CHECKING, Any
def mine(*a: Any) -> Any: ...
class P(subprocess.Popen):
    if TYPE_CHECKING:
        def communicate(self, *a: Any, **k: Any) -> Any: ...
    else:
        def communicate(self, *a, **k): return mine(*a)
def f(p: P) -> None:
    p.communicate(b"x")
