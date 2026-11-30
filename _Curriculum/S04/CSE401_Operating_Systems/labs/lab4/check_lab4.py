"""Checker for Lab 4. Usage: python3 check_lab4.py lab4_student.py
Exact integer expectations on fixed workloads; no timing. Each line is (workload, policy, quantum) ->
{job: (completion, turnaround, response)}. Uses the provided sched_sim.py from THIS folder."""
import importlib.util, os, signal, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sched_sim import Job

WORKLOADS = {
    "convoy":    [Job("A", 0, [24]), Job("B", 0, [3]), Job("C", 0, [3])],
    "staggered": [Job("A", 0, [8]), Job("B", 1, [4]), Job("C", 2, [9]), Job("D", 3, [5])],
    "ties":      [Job("A", 0, [4]), Job("B", 0, [4]), Job("C", 2, [2]), Job("D", 2, [2])],
    "idle_gap":  [Job("A", 0, [2]), Job("B", 10, [3]), Job("C", 10, [1]), Job("D", 11, [2])],
    "equal":     [Job("B", 1, [3]), Job("A", 0, [4])],
    "with_io":   [Job("A", 0, [3, 4, 3]), Job("B", 0, [6]), Job("C", 1, [2, 2, 2])],
}

EXPECTED = {
    ('convoy', 'fifo', None): {"A": (24, 24, 0), "B": (27, 27, 24), "C": (30, 30, 27)},
    ('convoy', 'rr', 1): {"A": (30, 30, 0), "B": (8, 8, 1), "C": (9, 9, 2)},
    ('convoy', 'rr', 2): {"A": (30, 30, 0), "B": (9, 9, 2), "C": (10, 10, 4)},
    ('convoy', 'rr', 4): {"A": (30, 30, 0), "B": (7, 7, 4), "C": (10, 10, 7)},
    ('convoy', 'sjf', None): {"A": (30, 30, 6), "B": (3, 3, 0), "C": (6, 6, 3)},
    ('convoy', 'stcf', None): {"A": (30, 30, 6), "B": (3, 3, 0), "C": (6, 6, 3)},
    ('staggered', 'fifo', None): {"A": (8, 8, 0), "B": (12, 11, 7), "C": (21, 19, 10), "D": (26, 23, 18)},
    ('staggered', 'rr', 1): {"A": (23, 23, 0), "B": (13, 12, 0), "C": (26, 24, 1), "D": (20, 17, 2)},
    ('staggered', 'rr', 2): {"A": (22, 22, 0), "B": (12, 11, 1), "C": (26, 24, 2), "D": (23, 20, 5)},
    ('staggered', 'rr', 4): {"A": (20, 20, 0), "B": (8, 7, 3), "C": (26, 24, 6), "D": (25, 22, 9)},
    ('staggered', 'sjf', None): {"A": (8, 8, 0), "B": (12, 11, 7), "C": (26, 24, 15), "D": (17, 14, 9)},
    ('staggered', 'stcf', None): {"A": (17, 17, 0), "B": (5, 4, 0), "C": (26, 24, 15), "D": (10, 7, 2)},
    ('ties', 'fifo', None): {"A": (4, 4, 0), "B": (8, 8, 4), "C": (10, 8, 6), "D": (12, 10, 8)},
    ('ties', 'rr', 1): {"A": (11, 11, 0), "B": (12, 12, 1), "C": (8, 6, 1), "D": (9, 7, 2)},
    ('ties', 'rr', 2): {"A": (10, 10, 0), "B": (12, 12, 2), "C": (6, 4, 2), "D": (8, 6, 4)},
    ('ties', 'rr', 4): {"A": (4, 4, 0), "B": (8, 8, 4), "C": (10, 8, 6), "D": (12, 10, 8)},
    ('ties', 'sjf', None): {"A": (4, 4, 0), "B": (12, 12, 8), "C": (6, 4, 2), "D": (8, 6, 4)},
    ('ties', 'stcf', None): {"A": (4, 4, 0), "B": (12, 12, 8), "C": (6, 4, 2), "D": (8, 6, 4)},
    ('idle_gap', 'fifo', None): {"A": (2, 2, 0), "B": (13, 3, 0), "C": (14, 4, 3), "D": (16, 5, 3)},
    ('idle_gap', 'rr', 1): {"A": (2, 2, 0), "B": (16, 6, 0), "C": (12, 2, 1), "D": (15, 4, 1)},
    ('idle_gap', 'rr', 2): {"A": (2, 2, 0), "B": (16, 6, 0), "C": (13, 3, 2), "D": (15, 4, 2)},
    ('idle_gap', 'rr', 4): {"A": (2, 2, 0), "B": (13, 3, 0), "C": (14, 4, 3), "D": (16, 5, 3)},
    ('idle_gap', 'sjf', None): {"A": (2, 2, 0), "B": (16, 6, 3), "C": (11, 1, 0), "D": (13, 2, 0)},
    ('idle_gap', 'stcf', None): {"A": (2, 2, 0), "B": (16, 6, 3), "C": (11, 1, 0), "D": (13, 2, 0)},
    ('equal', 'fifo', None): {"B": (7, 6, 3), "A": (4, 4, 0)},
    ('equal', 'rr', 1): {"B": (6, 5, 0), "A": (7, 7, 0)},
    ('equal', 'rr', 2): {"B": (7, 6, 1), "A": (6, 6, 0)},
    ('equal', 'rr', 4): {"B": (7, 6, 3), "A": (4, 4, 0)},
    ('equal', 'sjf', None): {"B": (7, 6, 3), "A": (4, 4, 0)},
    ('equal', 'stcf', None): {"B": (7, 6, 3), "A": (4, 4, 0)},
    ('with_io', 'fifo', None): {"A": (14, 14, 0), "B": (9, 9, 3), "C": (16, 15, 8)},
    ('with_io', 'rr', 1): {"A": (16, 16, 0), "B": (14, 14, 1), "C": (11, 10, 1)},
    ('with_io', 'rr', 2): {"A": (16, 16, 0), "B": (13, 13, 2), "C": (11, 10, 3)},
    ('with_io', 'rr', 4): {"A": (12, 12, 0), "B": (14, 14, 3), "C": (16, 15, 6)},
    ('with_io', 'sjf', None): {"A": (16, 16, 0), "B": (11, 11, 5), "C": (13, 12, 2)},
    ('with_io', 'stcf', None): {"A": (12, 12, 0), "B": (16, 16, 5), "C": (9, 8, 2)}
}

TASK = {"fifo": "worked example", "rr": "Task A", "sjf": "Task B", "stcf": "Task B"}

def run(m, workload, policy, q):
    jobs = WORKLOADS[workload]
    if policy == "rr":
        return m.run_round_robin(jobs, q)
    return {"fifo": m.run_fifo, "sjf": m.run_sjf, "stcf": m.run_stcf}[policy](jobs)

def on_alarm(signum, frame):
    raise TimeoutError("took more than 10 s (infinite loop?)")

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "lab4_student.py"
    spec = importlib.util.spec_from_file_location("student", path)
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    signal.signal(signal.SIGALRM, on_alarm)
    ok_all = True
    for (w, p, q), want in EXPECTED.items():
        label = f"{TASK[p]}: {p}{'' if q is None else ' q=%d' % q} on {w}"
        signal.alarm(10)
        try:
            got = run(m, w, p, q)
            got = {n: (r["completion"], r["turnaround"], r["response"]) for n, r in got.items()}
            good = got == want
            detail = "" if good else next(f"job {n}: got {got.get(n)}, expected {want[n]} (completion, turnaround, response)"
                                          for n in want if got.get(n) != want[n])
        except Exception as e:                      # NotImplementedError from the empty starter lands here
            good, detail = False, f"{type(e).__name__}: {e}"
        finally:
            signal.alarm(0)
        ok_all &= good
        print(f"[{'PASS' if good else 'FAIL'}] {label}" + ("" if good else f"  <- {detail}"))
    print("RESULT:", "ALL PASS" if ok_all else "SOME FAILED")
    sys.exit(0 if ok_all else 1)
