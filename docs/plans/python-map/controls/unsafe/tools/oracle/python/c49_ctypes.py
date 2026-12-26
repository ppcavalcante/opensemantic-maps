import ctypes
from ctypes import CDLL


ctypes.CDLL("libc.dylib").system(b"id")
CDLL(None)
