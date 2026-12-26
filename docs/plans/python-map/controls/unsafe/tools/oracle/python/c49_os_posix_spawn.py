from os import posix_spawnp
import os


os.posix_spawn("/bin/sh", ["sh"], {})
posix_spawnp("sh", ["sh"], {})
