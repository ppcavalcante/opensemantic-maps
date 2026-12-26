"""php-map slice 10: two facts about the generator's inputs this slice's notes rely on (run from the
repository root with .venv/bin/python). (1) whether any stream row's name is a prefix of another's,
which is when C90's negative lookahead is not empty; (2) the classes the generator's bases= walk
reaches for each mapped SplFileInfo member (build/lang/php.py Index.subclasses)."""
import sys
sys.path.insert(0, "build")
from common import load_surface
from lang.php import Index
surface = load_surface("coverage/php-api-surface.txt")
surface = surface[0] if isinstance(surface, tuple) else surface
idx = Index(surface)
names = idx.stream_names()
pairs = [(a, b) for a in names for b in names if a != b and b.lower().startswith(a.lower())]
print(f"(1) {len(names)} stream rows; rows that are a prefix of another: {pairs}")
for m in ("getRealPath", "getBasename", "getFilename", "getLinkTarget", "openFile"):
    print(f"(2) SPL.SplFileInfo.{m}: {idx.subclasses('SPL.SplFileInfo', m)}")
