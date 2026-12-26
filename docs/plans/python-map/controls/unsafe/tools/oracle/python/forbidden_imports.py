import subprocess
import pip._internal
import mypy.api
from mypy.main import main
from mypy import config_parser


def run():
    return subprocess.run(["mypy"])
