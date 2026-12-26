# Measured in slice 8: borg src/borg/archiver/tar_cmds.py:10-13 binds `zstd` in a
# version-conditional import (if sys.version_info >= (3, 14): compression, else:
# backports); the qualified pattern does not match through it (known miss).
import sys

if sys.version_info >= (3, 14):
    from compression import zstd
else:
    from backports import zstd


def conditional(s):
    return zstd.ZstdFile(s, "rb")  # EXPECT compression.zstd.ZstdFile call main NO-MATCH
