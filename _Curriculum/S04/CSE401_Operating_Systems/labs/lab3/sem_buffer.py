"""Bounded buffer from three semaphores, then the same code with two lines swapped (deadlock, detected by timeout).
Run: python3 sem_buffer.py"""
import threading, collections

class SemBuffer:
    def __init__(self, capacity, swapped=False):
        self.items = collections.deque()
        self.mutex = threading.Semaphore(1)          # binary semaphore used as a lock
        self.empty = threading.Semaphore(capacity)   # counts free slots
        self.full = threading.Semaphore(0)           # counts filled slots
        self.swapped = swapped
    def put(self, x, timeout=None):
        if self.swapped:                             # WRONG ORDER: take the mutex first, then wait for a free slot
            if not self.mutex.acquire(timeout=timeout): return False
            if not self.empty.acquire(timeout=timeout): return False   # sleeps while HOLDING the mutex
        else:
            if not self.empty.acquire(timeout=timeout): return False
            if not self.mutex.acquire(timeout=timeout): return False
        self.items.append(x)
        self.mutex.release()
        self.full.release()
        return True
    def get(self, timeout=None):
        if self.swapped:
            if not self.mutex.acquire(timeout=timeout): return None
            if not self.full.acquire(timeout=timeout): return None
        else:
            if not self.full.acquire(timeout=timeout): return None
            if not self.mutex.acquire(timeout=timeout): return None
        x = self.items.popleft()
        self.mutex.release()
        self.empty.release()
        return x

def run(swapped, items=2000):
    buf, got, stuck = SemBuffer(4, swapped), [], []
    def prod():
        for i in range(items):
            if not buf.put(i, timeout=1): stuck.append("producer"); return
    def cons():
        for _ in range(items):
            x = buf.get(timeout=1)
            if x is None: stuck.append("consumer"); return
            got.append(x)
    ts = [threading.Thread(target=f) for f in (prod, cons)]
    for t in ts: t.start()
    for t in ts: t.join()
    return got, stuck

got, stuck = run(False)
print(f"correct order: consumed {len(got)} of 2000 items, in order: {got == list(range(2000))}, stuck: {stuck}")
got, stuck = run(True)
print(f"swapped order: consumed {len(got)} of 2000 items, timed out in: {sorted(stuck)}")
