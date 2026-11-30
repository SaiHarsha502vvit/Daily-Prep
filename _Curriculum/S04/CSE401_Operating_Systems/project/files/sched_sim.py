"""A tiny discrete-event CPU scheduler simulator (Lab 4). PROVIDED CODE: do not edit it; the grader uses its own copy.

Time is in integer ticks. A job is a name, an arrival tick and a list of bursts that alternate
CPU, I/O, CPU, I/O, ..., CPU (odd length). A job with bursts [5] is one CPU burst of 5 ticks.
Context switches cost nothing. The CPU is one core. I/O needs no device: it just takes that many ticks.

The engine calls a POLICY object. A policy is any class with:
    enqueue(task, now, reason)   task became ready; reason is "arrive", "io_done" or "preempted"
    pick(now)                    remove and return the task to run next, or None if none is ready
    quantum(task)                max ticks task may run before it is preempted (None = no limit)
    wants_preempt(running, now)  True if the running task must be replaced by a ready one (default False)
    on_run(task, now)            called after the task ran during tick `now` (default: nothing)

Order of events inside one tick `now` (this is the contract the grader's numbers rely on):
  1. jobs arriving at `now`, and jobs whose I/O ends at `now`, are enqueued, in that order of event type
     (arrivals first), and in input order within the same type;
  2. if the running task used up its quantum, it is enqueued with reason "preempted" (AFTER step 1);
  3. else if policy.wants_preempt(running) is True, the running task is enqueued with reason "preempted";
  4. if the CPU is free, policy.pick(now) chooses; the chosen task runs for one tick.
"""
from collections import namedtuple

Job = namedtuple("Job", "name arrival bursts")

class Task:
    """The engine's record of one job. Policies may read these fields; they must not change them."""
    def __init__(self, job, index):
        self.name, self.arrival, self.bursts = job.name, job.arrival, tuple(job.bursts)
        assert len(self.bursts) % 2 == 1, "bursts must alternate CPU, I/O, ..., CPU"
        self.index = index            # position in the input list
        self.burst_i = 0              # which burst we are in
        self.remaining = self.bursts[0]   # ticks left in the CURRENT CPU burst
        self.first_run = None         # first tick on which it ran
        self.completion = None
        self.ready_since = None       # tick of its latest enqueue
        self.total_cpu = sum(self.bursts[0::2])
    def __repr__(self):
        return f"Task({self.name})"

def simulate(jobs, policy, trace=False):
    """Run `jobs` under `policy`. Returns {name: {"completion","turnaround","response"}}
    (and, if trace=True, also the list of (start, end, name) run segments; idle time is not listed)."""
    tasks = [Task(j, i) for i, j in enumerate(jobs)]
    arrivals = {}; io_end = {}
    for t in tasks:
        arrivals.setdefault(t.arrival, []).append(t)
    now, running, used, done = 0, None, 0, 0
    segs = []
    wants = getattr(policy, "wants_preempt", lambda r, n: False)
    on_run = getattr(policy, "on_run", lambda t, n: None)
    while done < len(tasks):
        for t in arrivals.get(now, []) + io_end.pop(now, []):
            t.ready_since = now
            policy.enqueue(t, now, "arrive" if t.burst_i == 0 else "io_done")
        if running is not None:
            q = policy.quantum(running)
            if (q is not None and used >= q) or wants(running, now):
                running.ready_since = now
                policy.enqueue(running, now, "preempted")
                running = None
        if running is None:
            running = policy.pick(now)
            used = 0
        if running is None:
            now += 1
            assert now < 10**6, "simulation did not finish (policy lost a task?)"
            continue
        if running.first_run is None:
            running.first_run = now
        if trace:
            if segs and segs[-1][2] == running.name and segs[-1][1] == now:
                segs[-1] = (segs[-1][0], now + 1, running.name)
            else:
                segs.append((now, now + 1, running.name))
        running.remaining -= 1; used += 1
        on_run(running, now)
        now += 1
        if running.remaining == 0:
            if running.burst_i == len(running.bursts) - 1:
                running.completion = now; done += 1
            else:
                io = running.bursts[running.burst_i + 1]
                running.burst_i += 2
                running.remaining = running.bursts[running.burst_i]
                io_end.setdefault(now + io, []).append(running)
            running = None
    res = {t.name: {"completion": t.completion, "turnaround": t.completion - t.arrival,
                    "response": t.first_run - t.arrival} for t in tasks}
    return (res, segs) if trace else res

def averages(res):
    n = len(res)
    return (sum(r["turnaround"] for r in res.values()) / n, sum(r["response"] for r in res.values()) / n)

def show(res, title=""):
    if title: print(title)
    print(f"  {'job':6}{'completion':>11}{'turnaround':>11}{'response':>9}")
    for n, r in res.items():
        print(f"  {n:6}{r['completion']:>11}{r['turnaround']:>11}{r['response']:>9}")
    ta, rt = averages(res)
    print(f"  average turnaround {ta:.2f}, average response {rt:.2f}")
