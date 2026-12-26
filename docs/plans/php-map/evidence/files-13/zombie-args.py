"""Slice 13 Deviation 6: what `ps -o args=` prints for an exited, unreaped child on this macOS, and
whether P37's sampler filter (tests/tools/test_oracle_php.py) counts it, before and after the fix."""
import subprocess, time
p = subprocess.Popen(["/bin/sleep", "0"])
time.sleep(0.5)                       # exited, not yet reaped: a zombie
args = subprocess.run(["ps", "-o", "args=", "-p", str(p.pid)], capture_output=True, text=True).stdout.split()
stat = subprocess.run(["ps", "-o", "stat=", "-p", str(p.pid)], capture_output=True, text=True).stdout.strip()
print("zombie args:", args, "stat:", stat)
old = bool(args and not args[0].startswith("(") and args[1:3] not in (["-n", "-r"], ["-n", "-m"]))
new = bool(args and not args[0].startswith("(") and args[0] != "<defunct>" and args[1:3] not in (["-n", "-r"], ["-n", "-m"]))
print("old filter counts it:", old, " new filter counts it:", new)
p.wait()
