from os import spawnl
import os


os.spawnv(os.P_WAIT, "/bin/sh", ["sh"])
spawnl(os.P_WAIT, "/bin/sh", "sh")
