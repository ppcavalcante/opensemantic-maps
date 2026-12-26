import sys
import winreg

k, s = 0, "Software"
if sys.platform == "win32":
    winreg.OpenKey(k, s)
