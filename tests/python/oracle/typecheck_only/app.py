import subprocess
from typing import TYPE_CHECKING, Any
class P(subprocess.Popen):
    if TYPE_CHECKING:
        def communicate(self, *a: Any, **k: Any) -> Any: ...
def f(p: P) -> None:
    p.communicate(b"x")
