"""Exhaustive model of one producer and two consumers sharing a counter protected by a lock and a
condition variable. Compares `if` against `while` around wait(). Run: python3 cv_model.py

The model is a state machine: every state is (items in buffer, lock owner, set of waiting threads,
program counters). From each state, every thread that can take a step yields a successor state; a
breadth-first search visits ALL reachable states, so the answers below are proofs, not samples.
Thread 0 is the producer (puts 2 items, signalling after each); threads 1 and 2 are consumers (take 1)."""
from collections import deque

FREE = -1

def successors(state, use_while, wake_all):
    count, owner, waiting, pcs, status = state
    out = []
    def make(count=count, owner=owner, waiting=waiting, pcs=pcs, status=status):
        return (count, owner, waiting, tuple(pcs), status)
    for t, pc in enumerate(pcs):
        pcl = list(pcs)
        if t == 0:                                    # producer: 2 rounds of lock / put / signal / unlock
            rnd, k = divmod(pc, 4)
            if rnd >= 2: continue
            if k == 0:
                if owner != FREE: continue
                pcl[0] += 1; out.append((f"P: lock", make(owner=0, pcs=pcl)))
            elif k == 1:
                pcl[0] += 1; out.append((f"P: put (count {count}->{count+1})", make(count=count+1, pcs=pcl)))
            elif k == 2:
                if not waiting:
                    pcl[0] += 1; out.append(("P: signal (nobody waiting)", make(pcs=pcl)))
                else:
                    victims = [tuple(sorted(waiting))] if wake_all else [(w,) for w in sorted(waiting)]
                    for vs in victims:
                        npcs = list(pcl); npcs[0] += 1
                        for v in vs: npcs[v] = 3        # woken: must re-acquire the lock before continuing
                        out.append((f"P: signal wakes C{','.join(map(str, vs))}",
                                    make(waiting=waiting - frozenset(vs), pcs=npcs)))
            else:
                pcl[0] += 1; out.append(("P: unlock", make(owner=FREE, pcs=pcl)))
        else:                                         # consumer
            if pc == 0:
                if owner != FREE: continue
                pcl[t] = 1; out.append((f"C{t}: lock", make(owner=t, pcs=pcl)))
            elif pc == 1:                              # test the condition
                if count == 0:
                    pcl[t] = 2                         # wait(): release lock and sleep, ATOMICALLY
                    out.append((f"C{t}: sees empty, wait() (unlocks, sleeps)",
                                make(owner=FREE, waiting=waiting | {t}, pcs=pcl)))
                else:
                    pcl[t] = 4; out.append((f"C{t}: sees count={count}, goes on", make(pcs=pcl)))
            elif pc == 3:                              # woken, re-acquire the lock
                if owner != FREE: continue
                pcl[t] = 1 if use_while else 4         # while: test again; if: assume it is still true
                out.append((f"C{t}: wakes, re-acquires lock", make(owner=t, pcs=pcl)))
            elif pc == 4:                              # take an item
                if count == 0:
                    pcl[t] = 9; out.append((f"C{t}: TAKES FROM EMPTY BUFFER", make(pcs=pcl, status="BUG")))
                else:
                    pcl[t] = 5; out.append((f"C{t}: take (count {count}->{count-1})", make(count=count-1, pcs=pcl)))
            elif pc == 5:
                pcl[t] = 6; out.append((f"C{t}: unlock", make(owner=FREE, pcs=pcl)))
    return out

def explore(use_while, wake_all=False):
    start = (0, FREE, frozenset(), (0, 0, 0), "ok")
    parent, queue, bug, stuck = {start: None}, deque([start]), None, None
    while queue:
        s = queue.popleft()
        succ = successors(s, use_while, wake_all)
        if s[4] == "BUG":
            bug = bug or s; continue
        if not succ and not (s[3][0] == 8 and s[3][1] == 6 and s[3][2] == 6):
            stuck = stuck or s
        for label, n in succ:
            if n not in parent:
                parent[n] = (s, label); queue.append(n)
    def trace(s):
        steps = []
        while parent[s]: s, label = parent[s]; steps.append(label)
        return steps[::-1]
    return len(parent), bug and trace(bug), stuck and trace(stuck)

for name, use_while in (("if    ", False), ("while ", True)):
    n, bug, stuck = explore(use_while)
    print(f"wait() inside `{name.strip()}`: {n} reachable states; "
          f"consume-from-empty reachable: {bool(bug)}; thread stuck forever reachable: {bool(stuck)}")
    if bug:
        print("  shortest trace to the bug:")
        for step in bug: print("    ", step)
