#!/usr/bin/env python3
"""
Bound a child's run: limit.py --seconds N [--mem-mb M] [--parent-watch] -- <cmd> <args...>

Exits with the child's status (128+signal if a signal ended it). The child
runs in a new session; when it exits, times out (exit 124) or limit.py gets
SIGINT/SIGTERM/SIGHUP, the child's process group is killed and waited for.
A descendant that calls setsid() leaves the group and escapes (accepted).
--mem-mb sets RLIMIT_AS in the child: Linux enforces it, macOS refuses to set
it and runs unbounded (accepted, C42).
--parent-watch also kills the child's group when limit.py's parent dies, and exits
129 (a hangup). It is for a limit.py its caller starts in its own session, under an
outer limit.py: the outer one's SIGKILL of its group then reaches the caller only,
and this one, orphaned, ends the child within 0.2 s (php-map slice 3).
"""
import argparse, math, os, resource, signal, subprocess, sys, time


def kill_group(pgid):
    """SIGKILL the process group until it is gone (bounded). Call after the
    leader is reaped: macOS answers EPERM while a member is a zombie."""
    for _ in range(500):
        try:
            os.killpg(pgid, signal.SIGKILL)
        except ProcessLookupError:
            return
        except PermissionError:
            pass
        time.sleep(0.01)
    print(f"limit: process group {pgid} still present after SIGKILL", file=sys.stderr)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    ap.add_argument("--seconds", type=float, required=True)
    ap.add_argument("--mem-mb", type=int)
    ap.add_argument("--parent-watch", action="store_true")
    ap.add_argument("cmd", nargs=argparse.REMAINDER)
    a = ap.parse_args(argv)
    cmd = a.cmd[1:] if a.cmd[:1] == ["--"] else a.cmd
    if not cmd:
        ap.error("need a command after --")
    if not (math.isfinite(a.seconds) and a.seconds > 0):
        ap.error("--seconds must be finite and > 0")
    if a.mem_mb is not None and a.mem_mb <= 0:
        ap.error("--mem-mb must be > 0")

    def cap():
        b = a.mem_mb << 20
        try:
            resource.setrlimit(resource.RLIMIT_AS, (b, b))
        except (ValueError, OSError):
            if sys.platform != "darwin":
                raise

    if a.mem_mb and sys.platform == "darwin":
        print("limit: --mem-mb is not enforced on macOS", file=sys.stderr)
    got, proc = [], []

    def kill_now():
        try:
            os.killpg(proc[0].pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass

    def stop(sig, _frame):
        # only signal here: reaping (p.wait) belongs to the main path
        got.append(sig)
        if proc:
            kill_now()
    for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(s, stop)

    try:
        p = subprocess.Popen(cmd, start_new_session=True, preexec_fn=cap if a.mem_mb else None)
    except OSError as e:
        print(f"limit: {cmd[0]}: {e.strerror}", file=sys.stderr)
        return 127
    proc.append(p)
    if got:
        kill_now()

    parent, deadline = os.getppid(), time.monotonic() + a.seconds
    try:
        if not a.parent_watch:
            rc = p.wait(timeout=a.seconds)
        else:
            while True:
                try:
                    rc = p.wait(timeout=max(0.0, min(0.2, deadline - time.monotonic())))
                    break
                except subprocess.TimeoutExpired:
                    if os.getppid() != parent:
                        got.append(signal.SIGHUP)
                        kill_now()
                        p.wait()
                        try:                         # the parent held our stderr's other end
                            print("limit: parent died; the child was ended", file=sys.stderr)
                        except OSError:
                            pass
                        rc = None
                        break
                    if time.monotonic() >= deadline:
                        raise
    except subprocess.TimeoutExpired:
        kill_now()
        p.wait()
        rc = None
    kill_group(p.pid)
    if got:
        return 128 + got[0]
    if rc is None:
        print(f"limit: {cmd[0]}: timed out after {a.seconds:g}s", file=sys.stderr)
        return 124
    return 128 - rc if rc < 0 else rc


if __name__ == "__main__":
    sys.exit(main())
