"""I/O-bound work: waiting overlaps across threads even under the GIL.
Two kinds of wait: time.sleep, and a blocking recv() on a socketpair that a timer thread feeds.
Run: python3 io_overlap.py"""
import socket, threading, time

WORKERS, WAIT = 8, 0.5

def sleeper():
    time.sleep(WAIT)

def make_waiter():
    a, b = socket.socketpair()
    threading.Timer(WAIT, lambda: b.send(b"x")).start()      # data arrives after WAIT seconds
    def waiter():
        a.recv(1)                                             # blocks in the kernel until data arrives
    return waiter

def run_seq(tasks):
    t0 = time.perf_counter()
    for f in tasks: f()
    return time.perf_counter() - t0

def run_threads(tasks):
    t0 = time.perf_counter()
    ts = [threading.Thread(target=f) for f in tasks]
    for t in ts: t.start()
    for t in ts: t.join()
    return time.perf_counter() - t0

print(f"{WORKERS} waits of {WAIT} s each")
print(f"  sleep, one after another : {run_seq([sleeper]*WORKERS):5.2f} s")
print(f"  sleep, {WORKERS} threads        : {run_threads([sleeper]*WORKERS):5.2f} s")
# For sockets, the timers start counting when each waiter is created, so create them just before running
print(f"  socket recv, {WORKERS} threads  : {run_threads([make_waiter() for _ in range(WORKERS)]):5.2f} s")
cpu0 = time.process_time()
run_threads([sleeper]*WORKERS)
print(f"  CPU used by the 8 sleeping threads: {time.process_time() - cpu0:.4f} s")
