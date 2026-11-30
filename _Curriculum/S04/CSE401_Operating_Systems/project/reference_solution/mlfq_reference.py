"""Reference MLFQ policy for the B3-OS project. Open only after your own mlfq.py passes check_project.py or after a real attempt.
Copy it next to sched_sim.py and workloads.py and run: python3 mlfq_reference.py mixed  (writes mixed.trace)."""
"""MLFQ policy (instructor reference) + trace writer."""
import sys
from collections import deque
from sched_sim import Job, simulate, show
from workloads import PARAMS, WORKLOADS

class MLFQ:
    def __init__(self, levels, quantum, allotment, boost, accounting="total"):
        self.n, self.q, self.a, self.S, self.acct = levels, quantum, allotment, boost, accounting
        self.queues = [deque() for _ in range(levels)]
        self.cum = {}          # task.name -> ticks run since the last boost (all levels together)
        self.slice_used = {}   # for the gameable variant: ticks run in the current slice
        self.demoted = {}      # gameable variant: level kept explicitly
        self.last_boost = 0
        self.log = []          # (tick, job, level)
        self.pick_level = {}
    def level(self, t):
        if self.acct == "gameable":
            return self.demoted.get(t.name, 0)
        c, L, edge = self.cum.get(t.name, 0), 0, 0
        while L < self.n - 1 and self.a[L] is not None and c >= edge + self.a[L]:
            edge += self.a[L]; L += 1
        return L
    def enqueue(self, t, now, reason):
        self.queues[self.level(t)].append(t)
    def _boost(self, now):
        if self.S and now > 0 and now % self.S == 0 and self.last_boost != now:
            self.last_boost = now
            moved = [t for q in self.queues for t in q]
            for q in self.queues: q.clear()
            self.cum.clear(); self.demoted.clear()
            self.queues[0].extend(moved)
    def pick(self, now):
        self._boost(now)
        for L, q in enumerate(self.queues):
            if q:
                t = q.popleft(); self.pick_level[t.name] = L; return t
        return None
    def quantum(self, t):
        return self.q[self.level(t)] if self.acct != "gameable" else self.q[self.demoted.get(t.name, 0)]
    def wants_preempt(self, running, now):
        self._boost(now)
        mine = self.level(running)
        if mine > self.pick_level[running.name]:
            return True
        return any(self.queues[L] for L in range(mine))
    def on_run(self, t, now):
        lv = self.level(t)
        self.log.append((now, t.name, lv if self.acct != "gameable" else self.demoted.get(t.name, 0)))
        self.cum[t.name] = self.cum.get(t.name, 0) + 1
        if self.acct == "gameable":
            self.slice_used[t.name] = self.slice_used.get(t.name, 0) + 1
            if t.remaining == 0 or self.slice_used[t.name] >= self.q[self.demoted.get(t.name, 0)]:
                if self.slice_used[t.name] >= self.q[self.demoted.get(t.name, 0)]:   # used the FULL slice -> demote
                    self.demoted[t.name] = min(self.n - 1, self.demoted.get(t.name, 0) + 1)
                self.slice_used[t.name] = 0

def write_trace(path, workload, policy, params):
    segs = []
    for tick, name, lv in policy.log:
        if segs and segs[-1][2] == name and segs[-1][3] == lv and segs[-1][1] == tick:
            segs[-1][1] = tick + 1
        else:
            segs.append([tick, tick + 1, name, lv])
    al = ",".join("-" if a is None else str(a) for a in params["allotment"])
    with open(path, "w") as f:
        f.write("# mlfq-trace v1\n")
        f.write(f"# workload={workload} levels={params['levels']} quantum={','.join(map(str, params['quantum']))} allotment={al} boost={params['boost']}\n")
        f.write("start,end,job,level\n")
        for s, e, n, lv in segs:
            f.write(f"{s},{e},{n},{lv}\n")

if __name__ == "__main__":
    wl = sys.argv[1]; acct = sys.argv[2] if len(sys.argv) > 2 else "total"
    boost = int(sys.argv[3]) if len(sys.argv) > 3 else PARAMS["boost"]
    p = dict(PARAMS, boost=boost)
    pol = MLFQ(p["levels"], p["quantum"], p["allotment"], p["boost"], acct)
    res = simulate(WORKLOADS[wl], pol)
    write_trace(sys.argv[4] if len(sys.argv) > 4 else f"{wl}.trace", wl, pol, p)
    if wl != "starve": show(res, f"MLFQ {wl} acct={acct} boost={boost}")
