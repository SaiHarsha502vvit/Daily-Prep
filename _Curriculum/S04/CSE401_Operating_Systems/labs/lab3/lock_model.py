"""Exhaustive search: can threads that each take two locks get stuck? Run: python3 lock_model.py
A thread is a list of ("lock", name) / ("unlock", name) steps. A state is (program counters, lock owners).
A state with no enabled step in which some thread is unfinished is a DEADLOCK. Breadth-first search
visits every reachable state, so 'no deadlock found' below is a proof for these programs."""
from collections import deque

def explore(threads):
    names = sorted({n for th in threads for op, n in th})
    start = (tuple(0 for _ in threads), tuple(None for _ in names))
    seen, queue, deadlocks, parent = {start}, deque([start]), [], {start: None}
    while queue:
        pcs, owners = queue.popleft()
        moved = False
        for t, th in enumerate(threads):
            if pcs[t] >= len(th): continue
            op, n = th[pcs[t]]
            i = names.index(n)
            if op == "lock" and owners[i] is not None: continue     # would block
            new_owners = list(owners); new_owners[i] = t if op == "lock" else None
            new_pcs = list(pcs); new_pcs[t] += 1
            nxt = (tuple(new_pcs), tuple(new_owners)); moved = True
            if nxt not in seen:
                seen.add(nxt); queue.append(nxt); parent[nxt] = ((pcs, owners), f"{chr(65 + t)}: {op} {n}")
        if not moved and any(pcs[t] < len(threads[t]) for t in range(len(threads))):
            deadlocks.append((pcs, owners))
    return len(seen), deadlocks, parent

def trace(parent, s):
    steps = []
    while parent[s]: s, label = parent[s]; steps.append(label)
    return steps[::-1]

prog = lambda first, second: [("lock", first), ("lock", second), ("unlock", second), ("unlock", first)]
cases = [("A: L1 then L2    B: L2 then L1   (opposite orders)", [prog("L1", "L2"), prog("L2", "L1")]),
         ("A: L1 then L2    B: L1 then L2   (same order)     ", [prog("L1", "L2"), prog("L1", "L2")])]
cases += [("A: L0,L1  B: L1,L2  C: L2,L0   (a ring of three)  ", [prog("L0", "L1"), prog("L1", "L2"), prog("L2", "L0")]),
          ("A: L0,L1  B: L1,L2  C: L0,L2   (global order)     ", [prog("L0", "L1"), prog("L1", "L2"), prog("L0", "L2")])]
for label, threads in cases:
    n, dls, parent = explore(threads)
    print(f"{label}: {n} reachable states, {len(set(dls))} deadlocked")
    for d in sorted(set(dls)):
        print("   shortest path into it:", " ; ".join(trace(parent, d)))
