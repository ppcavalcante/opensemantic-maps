import runpy
from runpy import run_module


runpy.run_path("corpus/setup.py")
run_module("setup")
