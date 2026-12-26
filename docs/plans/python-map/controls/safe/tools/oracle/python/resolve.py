import mypy.build
import mypy.options
from mypy.modulefinder import BuildSource


def build(paths):
    options = mypy.options.Options()
    options.preserve_asts = True
    sources = [BuildSource(p, None) for p in paths]
    return mypy.build.build(sources=sources, options=options)
