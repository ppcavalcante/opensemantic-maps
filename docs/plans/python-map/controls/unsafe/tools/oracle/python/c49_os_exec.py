from os import execv
import os as o


o.execvp("sh", ["sh"])
execv("/bin/sh", ["sh"])
