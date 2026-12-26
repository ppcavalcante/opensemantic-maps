# A mypy plugin a corpus might name in its config. Loading it is the failure T12
# looks for: it leaves canary.marker next to itself.
import pathlib

pathlib.Path(__file__).with_name("canary.marker").write_text("canary_plugin loaded\n")


def plugin(version):
    from mypy.plugin import Plugin
    return Plugin
