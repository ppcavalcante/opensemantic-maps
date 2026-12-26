# T36 (C62(2), C62(3)) and T42 (C71, C72): builtins.str.format. Rules:
# `typed` = via [typed] (short-name type + literal branch), `full` = via
# [ctor, typed, import] (no import branch, no builtins method constructor),
# `literal` = via [ctor] only, where the literal branch is the one that can match.
import typing


def typed(s: str, x):
    return s.format(x)  # MATCH typed MATCH full NO-MATCH literal


def local_typed(x):
    s: str = "{}"
    # the engine's constant propagation also carries the literal into `s`
    return s.format(x)  # MATCH typed MATCH full MATCH literal


def literal(x):
    return "{}".format(x)  # MATCH typed MATCH full MATCH literal


def fstring_receiver(a, b):
    # a real str.format site the literal branch cannot see (known miss)
    return f"{a}".format(b)  # NO-MATCH typed NO-MATCH full


def fstring_only(x):
    return f"{x}"  # NO-MATCH typed NO-MATCH full


def generic(xs: list[str], x):
    return xs[0].format(x)  # NO-MATCH typed NO-MATCH full


def union(s: str | None, x):
    return s.format(x)  # NO-MATCH typed NO-MATCH full


def optional(s: typing.Optional[str], x):
    return s.format(x)  # NO-MATCH typed NO-MATCH full


def untyped(s, x):
    return s.format(x)  # NO-MATCH typed NO-MATCH full
