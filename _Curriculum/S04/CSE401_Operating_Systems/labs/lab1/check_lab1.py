"""Checker for Lab 1. Usage: python3 check_lab1.py lab1_student.py
Each check runs in a separate process with a time limit, so a hanging implementation FAILS instead of hanging."""
import multiprocessing as mp, importlib.util, os, subprocess, sys, tempfile

LIMIT = 5.0   # seconds per check

def _load(path):
    spec = importlib.util.spec_from_file_location("student", path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m

def _sh(cmd):
    return subprocess.run(["sh", "-c", cmd], capture_output=True, text=True).stdout

def _worker(path, name, q):
    try:
        m = _load(path); out = os.path.join(tempfile.mkdtemp(), "out.txt")
        if name == "run: exit codes":
            got = [m.run(["true"]), m.run(["false"]), m.run(["sh", "-c", "exit 7"])]
            q.put((got == [0, 1, 7], f"true/false/exit 7 gave {got}, expected [0, 1, 7]"))
        elif name == "run: killed by a signal":
            got = m.run(["sh", "-c", "kill -9 $$"])
            q.put((got == 137, f"got {got}, expected 137 (128 + SIGKILL)"))
        elif name == "run: command not found":
            got = m.run(["no-such-command-xyz"])
            q.put((got == 127, f"got {got}, expected 127"))
        elif name == "pipeline: two stages into a file":
            st = m.run_pipeline([["printf", "b\na\nc\n"], ["sort"]], out)
            data = open(out).read()
            q.put((data == "a\nb\nc\n" and st == 0, f"file {data!r}, status {st}"))
        elif name == "pipeline: three stages match sh":
            st = m.run_pipeline([["seq", "1", "2000"], ["grep", "7"], ["wc", "-l"]], out)
            want = _sh("seq 1 2000 | grep 7 | wc -l")
            data = open(out).read()
            q.put((data == want and st == 0, f"got {data.strip()!r}, sh gives {want.strip()!r}"))
        elif name == "pipeline: status is the last stage's":
            got = [m.run_pipeline([["true"], ["false"]], out), m.run_pipeline([["false"], ["true"]], out)]
            q.put((got == [1, 0], f"true|false and false|true gave {got}, expected [1, 0]"))
        elif name == "pipeline: early exit of the reader (yes | head)":
            st = m.run_pipeline([["yes"], ["head", "-n", "3"]], out)
            data = open(out).read()
            q.put((data == "y\ny\ny\n" and st == 0, f"file {data!r}, status {st}"))
    except Exception as e:
        q.put((False, f"raised {type(e).__name__}: {e}"))

CHECKS = ["run: exit codes", "run: killed by a signal", "run: command not found",
          "pipeline: two stages into a file", "pipeline: three stages match sh",
          "pipeline: status is the last stage's", "pipeline: early exit of the reader (yes | head)"]

if __name__ == "__main__":
    path = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "lab1_student.py")
    sys.path.insert(0, os.path.dirname(path))
    passed = True
    for name in CHECKS:
        q = mp.Queue(); p = mp.Process(target=_worker, args=(path, name, q)); p.start(); p.join(LIMIT)
        if p.is_alive():
            p.kill(); p.join(); good, detail = False, f"did not finish within {LIMIT:.0f} s (a pipe end left open, or the stages are not running at the same time?)"
        else:
            good, detail = q.get() if not q.empty() else (False, "no result")
        passed &= good
        print(f"[{'PASS' if good else 'FAIL'}] {name}: {detail}")
    print("RESULT:", "ALL PASS" if passed else "SOME FAILED")
    sys.exit(0 if passed else 1)
