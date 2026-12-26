"""
tools/limit.py (the limit.py cases of T22): a bounded child fails closed.
"""
import os, pathlib, random, signal, subprocess, sys, time, unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
LIMIT = ROOT / "tools/limit.py"


def limit(*args, timeout=20):
    return subprocess.run([sys.executable, str(LIMIT), *args], capture_output=True, timeout=timeout)


class Limit(unittest.TestCase):
    """T22 (limit.py cases)"""

    def test_timeout_exits_124(self):
        self.assertEqual(limit("--seconds", "1", "--", "sleep", "5").returncode, 124)

    def test_timeout_kills_the_whole_session(self):
        tag = f"30.{os.getpid()}{random.randrange(10**6):06d}"
        try:
            r = limit("--seconds", "1", "--", "sh", "-c", f"sleep {tag} & wait")
            self.assertEqual(r.returncode, 124)
            left = subprocess.run(["pgrep", "-f", f"^sleep {tag}"], capture_output=True, text=True)
            self.assertEqual(left.stdout, "", "a sleep from the session survived the timeout")
        finally:
            subprocess.run(["pkill", "-f", f"sleep {tag}"])

    def test_child_exit_status_passes_through(self):
        self.assertEqual(limit("--seconds", "5", "--", "sh", "-c", "exit 3").returncode, 3)
        self.assertEqual(limit("--seconds", "5", "--", "true").returncode, 0)

    def test_normal_exit_kills_background_children(self):
        tag = f"37.{os.getpid()}{random.randrange(10**6):06d}"
        try:
            r = limit("--seconds", "5", "--", "sh", "-c", f"sleep {tag} >/dev/null 2>&1 &")
            self.assertEqual(r.returncode, 0)
            left = subprocess.run(["pgrep", "-f", f"^sleep {tag}"], capture_output=True, text=True)
            self.assertEqual(left.stdout, "", "a background sleep outlived its parent's normal exit")
        finally:
            subprocess.run(["pkill", "-f", f"sleep {tag}"])

    def test_parent_watch_ends_the_child_when_the_parent_dies(self):
        # php-map slice 3: a limit.py its caller started in its own session, the caller then killed
        tag = f"41.{os.getpid()}{random.randrange(10**6):06d}"
        parent = ("import os, subprocess, sys, time\n"
                  "subprocess.Popen([sys.executable, sys.argv[1], '--parent-watch', '--seconds', '30', '--',"
                  " 'sleep', sys.argv[2]], start_new_session=True, stderr=subprocess.PIPE)\n"
                  "while subprocess.run(['pgrep', '-f', '^sleep ' + sys.argv[2]], capture_output=True).returncode:\n"
                  "    time.sleep(0.05)\n"
                  "os.kill(os.getpid(), 9)\n")
        try:
            subprocess.run([sys.executable, "-c", parent, str(LIMIT), tag], timeout=20)
            for _ in range(30):
                left = subprocess.run(["pgrep", "-f", f"^sleep {tag}"], capture_output=True, text=True).stdout
                if not left:
                    break
                time.sleep(0.1)
            self.assertEqual(left, "", "the child outlived limit.py's parent")
        finally:
            subprocess.run(["pkill", "-f", f"sleep {tag}"])

    def test_bad_limits_exit_2(self):
        for args in (["--seconds", "nan"], ["--seconds", "inf"], ["--seconds", "0"],
                     ["--seconds", "-1"], ["--seconds", "5", "--mem-mb", "0"],
                     ["--seconds", "5", "--mem-mb", "-5"]):
            with self.subTest(args=args):
                self.assertEqual(limit(*args, "--", "true").returncode, 2)

    def test_sigterm_kills_the_group_and_exits_143(self):
        tag = f"38.{os.getpid()}{random.randrange(10**6):06d}"
        try:
            p = subprocess.Popen([sys.executable, str(LIMIT), "--seconds", "30", "--",
                                  "sh", "-c", f"sleep {tag} & wait"],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            for _ in range(200):
                if subprocess.run(["pgrep", "-f", f"^sleep {tag}"], capture_output=True).returncode == 0:
                    break
                time.sleep(0.02)
            p.send_signal(signal.SIGTERM)
            self.assertEqual(p.wait(timeout=10), 128 + signal.SIGTERM)
            left = subprocess.run(["pgrep", "-f", f"^sleep {tag}"], capture_output=True, text=True)
            self.assertEqual(left.stdout, "", "a sleep survived SIGTERM to limit.py")
        finally:
            subprocess.run(["pkill", "-f", f"sleep {tag}"])


if __name__ == "__main__":
    unittest.main()
