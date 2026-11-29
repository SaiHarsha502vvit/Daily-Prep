"""Real lost updates: 4 workers each add 1 to a shared counter N times."""
import threading, multiprocessing as mp, time
N, W = 200_000, 4

def threads_unlocked():
    box = [0]
    def work():
        for _ in range(N):
            box[0] += 1
    ts = [threading.Thread(target=work) for _ in range(W)]
    [t.start() for t in ts]; [t.join() for t in ts]
    return box[0]

def proc_work(v, n, lock):
    for _ in range(n):
        if lock is None:
            v.value += 1                       # load, add, store on shared memory: not atomic
        else:
            with lock:
                v.value += 1

def processes(use_lock):
    v = mp.RawValue("q", 0)
    lock = mp.Lock() if use_lock else None
    ps = [mp.Process(target=proc_work, args=(v, N, lock)) for _ in range(W)]
    t0 = time.perf_counter(); [p.start() for p in ps]; [p.join() for p in ps]
    return v.value, time.perf_counter() - t0

if __name__ == "__main__":
    exp = N * W
    for i in range(3):
        print(f"threads, no lock, run {i+1}: {threads_unlocked():>9,} of {exp:,}")
    for i in range(3):
        got, dt = processes(False); print(f"processes, no lock, run {i+1}: {got:>9,} of {exp:,}  lost {exp-got:,} ({(exp-got)/exp:.0%})  {dt:.2f}s")
    got, dt = processes(True); print(f"processes, with lock: {got:>9,} of {exp:,}  lost {exp-got:,}  {dt:.2f}s")
