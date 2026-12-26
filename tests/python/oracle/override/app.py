import subprocess
from typing import Any


class P(subprocess.Popen):
    def communicate(self, *a: Any, **k: Any) -> Any:
        return None


def f(p: P) -> None:
    p.communicate(b"x")
