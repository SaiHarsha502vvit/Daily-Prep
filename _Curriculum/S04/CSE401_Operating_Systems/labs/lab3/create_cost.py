"""Cost of creating and joining N threads vs N processes. Run: python3 create_cost.py"""
import os, threading, time, multiprocessing as mp, statistics

N = 500
def noop(): pass

def threads():
    t0 = time.perf_counter()
    ts = [threading.Thread(target=noop) for _ in range(N)]
    for t in ts: t.start()
    for t in ts: t.join()
    return time.perf_counter() - t0

def forks():
    t0 = time.perf_counter()
    for _ in range(N):
        pid = os.fork()
        if pid == 0: os._exit(0)
    for _ in range(N): os.wait()
    return time.perf_counter() - t0

def mp_procs():
    ctx = mp.get_context("fork")
    t0 = time.perf_counter()
    ps = [ctx.Process(target=noop) for _ in range(N)]
    for p in ps: p.start()
    for p in ps: p.join()
    return time.perf_counter() - t0

print(f"creating and joining {N} do-nothing workers (best of 5, microseconds per worker)")
for name, fn in (("threading.Thread", threads), ("os.fork + _exit + wait", forks), ("multiprocessing (fork)", mp_procs)):
    best = min(fn() for _ in range(5))
    print(f"  {name:26s} {best*1e6/N:8.1f} us per worker   total {best*1000:7.1f} ms")

# the cost of fork grows with the size of the parent's memory (page tables are copied)
big = bytearray(400 * 1024 * 1024)
for i in range(0, len(big), 4096): big[i] = 1       # touch every page so it really is resident
best = min(forks() for _ in range(3))
print(f"  os.fork with 400 MiB resident {best*1e6/N:8.1f} us per worker")
tb = min(threads() for _ in range(3))
print(f"  threading.Thread, same parent {tb*1e6/N:8.1f} us per worker")
