# Measured in slice 8 (borg src/borg/archiver/tar_cmds.py:11-13): a try/except
# fallback import rebinds the name, and the qualified pattern no longer matches.
# The NO-MATCH line records a known miss of the approved qualified shape.
try:
    from compression import zstd
except ImportError:
    from backports import zstd

import compression.zstd


def fallback(s):
    return zstd.ZstdFile(s, "rb")  # EXPECT compression.zstd.ZstdFile call main NO-MATCH


def plain(s):
    return compression.zstd.ZstdFile(s, "rb")  # EXPECT compression.zstd.ZstdFile call main MATCH
