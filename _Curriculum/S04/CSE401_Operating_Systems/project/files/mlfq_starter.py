"""MLFQ project starter.  Put this file, sched_sim.py, workloads.py and check_project.py in one folder.
Run:   python3 mlfq_starter.py mixed            (writes mixed.trace and prints the metrics)
Check: python3 check_project.py mixed.trace
Your job: fill in the MLFQ class. Rules (OSTEP Ch 8 wording, but with this project's exact semantics):
  R1  the runnable task with the highest priority (lowest level number) runs;
  R2  tasks at the same level take turns (round robin, slice = quantum[level]);
  R3  a new task starts at level 0;
  R4  a task's CPU time is added up over ALL its slices since the last boost; when the total reaches the
      allotments of levels 0..L it lives at level L+1 (the bottom level has no allotment). Giving up the CPU
      early (I/O) does NOT reset the total -- that is what defeats gaming;
  R5  every `boost` ticks (S, 2S, ...) every task, including blocked ones, returns to level 0 with total 0.
A task that wakes from I/O re-enters at the BACK of the queue of its current level."""
import sys
from collections import deque
from sched_sim import Job, simulate, show, averages
from workloads import PARAMS, WORKLOADS

class MLFQ:
    def __init__(self, levels, quantum, allotment, boost):
        self.n, self.q, self.a, self.S = levels, quantum, allotment, boost
        self.queues = [deque() for _ in range(levels)]
        self.log = []                  # (tick, job name, level) for every tick that ran: used for the trace
        # TODO: whatever else you need (per-task totals, the level each running task was picked at, ...)

    def level(self, task):
        """Level of `task` from its total CPU ticks since the last boost (rule R4)."""
        raise NotImplementedError

    def enqueue(self, task, now, reason):
        raise NotImplementedError      # R2/R3: back of the queue of the task's level

    def pick(self, now):
        raise NotImplementedError      # R1 (and apply the boost first if now is a multiple of S: R5)

    def quantum(self, task):
        raise NotImplementedError      # slice of the task's current level

    def wants_preempt(self, running, now):
        raise NotImplementedError      # boost check (R5), demotion of the running task, or a higher level waiting (R1)

    def on_run(self, task, now):
        # called after `task` ran during tick `now`: add one to its total, then record the tick
        self.log.append((now, task.name, self.level(task)))   # NOTE: record the level it RAN at (before adding 1)
        raise NotImplementedError

def write_trace(path, workload, policy, params):
    segs = []
    for tick, name, lv in policy.log:
        if segs and segs[-1][2] == name and segs[-1][3] == lv and segs[-1][1] == tick:
            segs[-1][1] = tick + 1
        else:
            segs.append([tick, tick + 1, name, lv])
    al = ",".join("-" if a is None else str(a) for a in params["allotment"])
    with open(path, "w", encoding="utf8") as f:
        f.write("# mlfq-trace v1\n")
        f.write(f"# workload={workload} levels={params['levels']} quantum={','.join(map(str, params['quantum']))} "
                f"allotment={al} boost={params['boost']}\n")
        f.write("start,end,job,level\n")
        for s, e, n, lv in segs:
            f.write(f"{s},{e},{n},{lv}\n")

if __name__ == "__main__":
    wl = sys.argv[1] if len(sys.argv) > 1 else "mixed"
    p = dict(PARAMS)
    if len(sys.argv) > 2:
        p["boost"] = int(sys.argv[2])          # try other boost periods; 0 switches the boost off
    pol = MLFQ(p["levels"], p["quantum"], p["allotment"], p["boost"])
    res = simulate(WORKLOADS[wl], pol)
    write_trace(f"{wl}.trace", wl, pol, p)
    if wl != "starve":
        show(res, f"MLFQ on {wl}")
    else:
        print("starve: L finished at", res["L"]["completion"], "(turnaround", res["L"]["turnaround"], ")")
