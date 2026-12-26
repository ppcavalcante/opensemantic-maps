import shutil
import subprocess
from shutil import rmtree as rt

def f1(p):
    shutil.rmtree(p)            # L6 call via module
def f2(p):
    rt(p)                       # L8 call via from-import alias
def f3():
    g = shutil.rmtree           # L10 ref
def f4(v):
    shutil.rmtree = v           # L12 write
def f5(x):
    p = subprocess.Popen(["a"])
    p.stdin.write(x)            # L15 attribute read (WRITE-role attr)
def f6(y):
    p = subprocess.Popen(["a"])
    p.stdin = y                 # L18 attribute write
def f7():
    return shutil.rmtree_x      # L20 decoy (other name)
