"""Build a wait-for graph from LIVE threads and find the cycle. Run: python3 waitfor_live.py
Each thread waits for at most one lock, and a lock has at most one owner, so every thread has at most ONE
outgoing edge ("I wait for the thread that holds the lock I want"). Following the edges either ends or loops."""
import threading, time

class TrackedLock:
    registry = {}                     # lock name -> owner thread name
    waiting = {}                      # thread name -> lock name it is blocked on
    guard = threading.Lock()
    def __init__(self, name): self.name, self.lock = name, threading.Lock()
    def acquire(self, who, timeout):
        with TrackedLock.guard: TrackedLock.waiting[who] = self.name
        ok = self.lock.acquire(timeout=timeout)
        with TrackedLock.guard:
            del TrackedLock.waiting[who]
            if ok: TrackedLock.registry[self.name] = who
        return ok
    def release(self):
        with TrackedLock.guard: del TrackedLock.registry[self.name]
        self.lock.release()

def wait_for_graph():
    with TrackedLock.guard:
        return {t: TrackedLock.registry[l] for t, l in TrackedLock.waiting.items() if l in TrackedLock.registry}

def find_cycle_one_edge(graph):
    """graph: node -> the single node it waits for. Returns a cycle as a list, or None."""
    for start in graph:
        path, node = [], start
        while node in graph and node not in path:
            path.append(node); node = graph[node]
        if node in path: return path[path.index(node):]
    return None

L = {n: TrackedLock(n) for n in "ABC"}
ring = threading.Barrier(3)
def worker(me, first, second):
    L[first].acquire(me, 5)
    ring.wait()                                   # everyone holds one lock before anyone asks for the second
    got = L[second].acquire(me, 2.0)              # blocks (the ring is stuck) and times out after 2 s
    if got: L[second].release()
    L[first].release()
ts = [threading.Thread(target=worker, args=a) for a in (("T1", "A", "B"), ("T2", "B", "C"), ("T3", "C", "A"))]
for t in ts: t.start()
def bystander():
    time.sleep(0.5); L["A"].acquire("T4", 1.0)    # T4 also waits for A, but is not part of any cycle
threading.Thread(target=bystander).start()
time.sleep(1.0)                                   # the ring has formed by now
g = wait_for_graph()
print("wait-for graph (thread -> thread it waits for):", dict(sorted(g.items())))
print("cycle found:", find_cycle_one_edge(g))
for t in ts: t.join()
time.sleep(1.2)
print("after the timeouts:", wait_for_graph())
