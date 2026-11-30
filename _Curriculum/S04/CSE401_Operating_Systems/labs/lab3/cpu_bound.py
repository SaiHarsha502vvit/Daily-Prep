"""CPU-bound work: one thread vs 4 threads vs 4 processes (CPython 3.12 has a GIL).
Run: python3 cpu_bound.py   (and: taskset -c 0,1 python3 cpu_bound.py)"""
import os, time, threading, multiprocessing as mp

WORK = 10_000_000          # loop iterations per task
TASKS = 4

def burn(n=WORK):
    s = 0
    for i in range(n): s += i * i
    return s

def timed(label, fn):
    t0 = time.perf_counter(); fn(); dt = time.perf_counter() - t0
    print(f"  {label:34s} {dt:6.2f} s")
    return dt

def sequential():
    for _ in range(TASKS): burn()

def with_threads():
    ts = [threading.Thread(target=burn) for _ in range(TASKS)]
    for t in ts: t.start()
    for t in ts: t.join()

def with_processes():
    ps = [mp.Process(target=burn) for _ in range(TASKS)]
    for p in ps: p.start()
    for p in ps: p.join()

if __name__ == "__main__":
    print(f"CPUs this process may use: {len(os.sched_getaffinity(0))}; {TASKS} tasks of {WORK:,} iterations")
    a = timed(f"1 thread, {TASKS} tasks in a row", sequential)
    b = timed(f"{TASKS} threads", with_threads)
    c = timed(f"{TASKS} processes", with_processes)
    print(f"  speed-up of threads vs sequential:   {a/b:.2f}x")
    print(f"  speed-up of processes vs sequential: {a/c:.2f}x")
