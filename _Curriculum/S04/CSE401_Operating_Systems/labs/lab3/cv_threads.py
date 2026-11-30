"""A bounded counter-buffer with `if` vs `while` around Condition.wait(), under real threads.
Run: python3 cv_threads.py   (prints how many of 20 runs hit an error or hang)"""
import sys, threading, collections, time

class Buf:
    def __init__(self, use_while):
        self.items, self.cv, self.use_while = collections.deque(), threading.Condition(), use_while
    def put(self, x):
        with self.cv:
            self.items.append(x)
            self.cv.notify()                   # wake ONE waiter
    def get(self):
        with self.cv:
            if self.use_while:
                while not self.items: self.cv.wait()
            else:
                if not self.items: self.cv.wait()
            return self.items.popleft()        # IndexError if the buffer is empty here

def run_once(use_while, consumers=8, per_consumer=250):
    buf, errors = Buf(use_while), []
    def consume():
        for _ in range(per_consumer):
            try: buf.get()
            except IndexError: errors.append("popleft from empty"); return
    def produce():
        for i in range(consumers * per_consumer): buf.put(i)
    cs = [threading.Thread(target=consume, daemon=True) for _ in range(consumers)]
    p = threading.Thread(target=produce, daemon=True)
    for c in cs: c.start()
    p.start()
    deadline = time.time() + 5
    for c in cs: c.join(max(0, deadline - time.time()))
    hung = any(c.is_alive() for c in cs)
    return bool(errors), hung

if __name__ == "__main__":
    sys.setswitchinterval(1e-5)               # let the interpreter switch threads very often
    for use_while in (False, True):
        results = [run_once(use_while) for _ in range(20)]
        print(f"{'while' if use_while else 'if   '}: {sum(e for e, h in results):2d} of 20 runs raised an error, "
              f"{sum(h for e, h in results):2d} of 20 hung")
