# T35 (C62(1)): the builtin `open` is matched in and after a method named
# `open`, which does not shadow it. Rules: `open` = builtins.open,
# `read` = io.TextIOBase.read with via [ctor].
import os


def plain(p):
    open(p)  # MATCH open
    return open(p).read()  # MATCH open MATCH read


def with_read(p):
    with open(p) as fh:  # MATCH open
        return fh.read()  # MATCH read


class LegacyRepository:
    """borg src/borg/legacy/repository.py L428, L442, L506, L633, in their class context"""

    def open(self, path, exclusive, lock_wait=None, lock=True):
        self.path = path
        with open(os.path.join(self.path, "config")) as fd:  # MATCH open
            self.config = fd.read()  # MATCH read
        return open(path).read()  # MATCH open MATCH read

    def check_transaction(self, integrity_path):
        with open(integrity_path, "rb") as fd:  # MATCH open
            return fd.read()  # MATCH read

    def write_index(self, integrity_file):
        with open(integrity_file + ".tmp", "wb") as fd:  # MATCH open
            fd.write(b"")
