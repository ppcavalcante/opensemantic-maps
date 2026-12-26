# control for version_import.py / fallback_import.py: one `from compression import zstd`
from compression import zstd


def single(s):
    return zstd.ZstdFile(s, "rb")  # EXPECT compression.zstd.ZstdFile call main MATCH
