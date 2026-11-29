"""Exhaustively run every interleaving of two threads and report every possible outcome.
Each thread is a list of atomic steps; a step is a function(shared, local) -> None.
This is a tiny model checker: it proves, by enumeration, what CAN happen."""
from itertools import combinations

def run_all(thread_a, thread_b, init, check):
    n, m = len(thread_a), len(thread_b)
    outcomes = {}
    for a_slots in combinations(range(n + m), n):          # which global positions belong to thread A
        shared = dict(init); la, lb = {}, {}; ia = ib = 0; trace = []
        for pos in range(n + m):
            if pos in a_slots: thread_a[ia](shared, la); trace.append(f"A{ia}"); ia += 1
            else:              thread_b[ib](shared, lb); trace.append(f"B{ib}"); ib += 1
        key = check(shared)
        outcomes.setdefault(key, " ".join(trace))
    return outcomes, sum(1 for _ in combinations(range(n + m), n))

# 1. counter += 1 is three machine steps: load, add, store
def load(s, l):  l["r"] = s["x"]
def add(s, l):   l["r"] += 1
def store(s, l): s["x"] = l["r"]
inc = [load, add, store]
out, total = run_all(inc, inc, {"x": 0}, lambda s: s["x"])
print(f"1. two threads each do x += 1 (load/add/store), {total} interleavings:")
for k, tr in sorted(out.items()): print(f"   final x = {k}   e.g. {tr}")

# 2. a 'lock' made of a plain flag: check, then set (two separate steps)
def check_flag(s, l): l["free"] = (s["flag"] == 0)
def set_flag(s, l):   s["flag"] = 1 if l["free"] else s["flag"]; l["got"] = l["free"]
def enter(s, l):      s["inside"] += 1 if l["got"] else 0; s["max_inside"] = max(s["max_inside"], s["inside"])
def leave(s, l):      s["inside"] -= 1 if l["got"] else 0
naive = [check_flag, set_flag, enter, leave]
out, total = run_all(naive, naive, {"flag": 0, "inside": 0, "max_inside": 0}, lambda s: s["max_inside"])
print(f"\n2. naive flag lock (check, then set), {total} interleavings: max threads inside the critical section:")
for k, tr in sorted(out.items()): print(f"   {k} inside at once   e.g. {tr}")

# 3. test-and-set: check AND set in ONE atomic step (what the hardware instruction gives you)
def tas(s, l):  l["got"] = (s["flag"] == 0); s["flag"] = 1
tas_lock = [tas, enter, leave]
out, total = run_all(tas_lock, tas_lock, {"flag": 0, "inside": 0, "max_inside": 0}, lambda s: s["max_inside"])
print(f"\n3. test-and-set lock, {total} interleavings: max inside = {sorted(out)}  (1 means mutual exclusion holds)")
