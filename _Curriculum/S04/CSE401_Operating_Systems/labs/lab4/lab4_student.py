"""Lab 4 starter. Implement Task A (RoundRobin) and Task B (SJF, STCF); FIFO is the worked example.
Run:  python3 check_lab4.py lab4_student.py
Read sched_sim.py first (docstring at the top): it defines the policy interface and the order of events in a tick."""
from collections import deque
from sched_sim import Job, simulate, show   # noqa: F401  (Job and show are handy for your own experiments)

# ---------------------------------------------------------------- worked example: FIFO
class FIFO:
    """First in, first out: run each task until its CPU burst ends (no quantum, never preempted)."""
    def __init__(self):
        self.q = deque()
    def enqueue(self, task, now, reason):
        self.q.append(task)                       # newest at the back
    def pick(self, now):
        return self.q.popleft() if self.q else None   # oldest at the front
    def quantum(self, task):
        return None                               # no time limit: run until the burst ends

# ---------------------------------------------------------------- Task A
class RoundRobin:
    """Round robin with time slice `quantum` ticks.
    A task that uses up its slice is preempted and goes to the BACK of the ready queue."""
    def __init__(self, quantum):
        self.quantum_ticks = quantum
        raise NotImplementedError("Task A: set up your ready queue here")
    def enqueue(self, task, now, reason):
        raise NotImplementedError
    def pick(self, now):
        raise NotImplementedError
    def quantum(self, task):
        raise NotImplementedError

# ---------------------------------------------------------------- Task B
class SJF:
    """Shortest job first, NON-preemptive: when the CPU is free, run the ready task whose current CPU burst
    (task.remaining) is shortest. Ties: the task that has been ready longest (smaller ready_since), then
    smaller task.index. A running task is never preempted."""
    def __init__(self):
        raise NotImplementedError("Task B: set up your ready set here")
    def enqueue(self, task, now, reason):
        raise NotImplementedError
    def pick(self, now):
        raise NotImplementedError
    def quantum(self, task):
        return None

class STCF(SJF):
    """Shortest time to completion first = SJF that PREEMPTS: whenever a ready task has strictly fewer ticks
    left in its current CPU burst than the running task, the running task goes back to the ready set and the
    shorter one runs. Equal lengths never preempt. Override wants_preempt(running, now)."""
    def wants_preempt(self, running, now):
        raise NotImplementedError

# ---------------------------------------------------------------- entry points used by the grader (do not change)
def run_fifo(jobs):          return simulate(jobs, FIFO())
def run_round_robin(jobs, quantum): return simulate(jobs, RoundRobin(quantum))
def run_sjf(jobs):           return simulate(jobs, SJF())
def run_stcf(jobs):          return simulate(jobs, STCF())

if __name__ == "__main__":
    demo = [Job("A", 0, [5]), Job("B", 1, [3]), Job("C", 2, [1])]
    show(run_fifo(demo), "FIFO on A(0,5) B(1,3) C(2,1)")
