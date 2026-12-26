# C59 case 2, T8: the engine's prefix rule. This file imports logging.handlers
# and never logging; `import logging.handlers` meets a logging.Logger entry's
# `import logging` guard, so its name shape fires.
#
# logging.Logger.info was the case's entry until slice 22 reduced it to
# `via: [ctor, typed]` (C48 precision floor), so the untyped `lg.info(m)` in g is
# now nobody's point: no rule fires on it, and it carries no annotation (the
# harness fails any rule that fires on a line not annotated with its id). The
# prefix rule is exercised in g2, by logging.Logger.critical
# (`via: [ctor, typed, import]`).
import logging.handlers


def g(lg, m):
    lg.info(m)


def g2(lg, m):
    # ruleid: poi-python-sink-log-write--logging-Logger-critical
    lg.critical(m)
