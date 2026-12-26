# T41 (C70): subprocess.Popen.stdin via [ctor, typed]. Rules: `w` = a WRITE
# role (sink: the bare `$X.stdin`, read and assignment target), `r` = a
# non-WRITE role (source: reads only, through not_assigned).
import subprocess


def ctor_read(a, x):
    p = subprocess.Popen(a)
    p.stdin.write(x)  # MATCH w MATCH r


def ctor_assign(a, y):
    p = subprocess.Popen(a)
    p.stdin = y  # MATCH w NO-MATCH r


def typed_read(p: subprocess.Popen, x):
    p.stdin.write(x)  # MATCH w MATCH r


def chained(a, x):
    subprocess.Popen(a).stdin.write(x)  # MATCH w MATCH r


def untyped(q, x):
    q.stdin.write(x)  # NO-MATCH w NO-MATCH r
