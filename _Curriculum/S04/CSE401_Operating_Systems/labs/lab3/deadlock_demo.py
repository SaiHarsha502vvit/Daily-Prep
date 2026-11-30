"""Two threads, two locks, opposite order: a real deadlock, detected with acquire(timeout=...).
Then the same work with a global lock order. Run: python3 deadlock_demo.py"""
import threading, time

A, B = threading.Lock(), threading.Lock()

def worker(name, first, second, fname, sname, log, barriers):
    with first:
        if barriers: barriers[0].wait()         # both threads now hold their first lock (opposite orders only)
        if second.acquire(timeout=1.0):         # a plain `with second:` would hang forever here
            second.release(); log.append(f"{name}: got both locks")
        else:
            log.append(f"{name}: holds {fname}, gave up waiting for {sname} after 1.0 s -> DEADLOCK suspected")
        if barriers: barriers[1].wait()         # keep holding the first lock until the other has also timed out

def run(mode):
    log = []
    barriers = (threading.Barrier(2), threading.Barrier(2)) if mode == "opposite" else None
    if mode == "opposite": t2args = ("T2", B, A, "B", "A", log, barriers)
    else:                  t2args = ("T2", A, B, "A", "B", log, barriers)
    t1 = threading.Thread(target=worker, args=("T1", A, B, "A", "B", log, barriers))
    t2 = threading.Thread(target=worker, args=t2args)
    t0 = time.perf_counter()
    t1.start(); t2.start(); t1.join(); t2.join()
    return sorted(log), time.perf_counter() - t0

for mode in ("opposite", "same"):
    log, dt = run(mode)
    print(f"T1 takes A then B; T2 takes {'B then A' if mode == 'opposite' else 'A then B'}  ({dt:.2f} s)")
    for line in log: print("   ", line)
