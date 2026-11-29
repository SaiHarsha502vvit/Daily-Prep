"""What a lock costs, and how to pay less: hold it less often."""
import multiprocessing as mp, time
N, W = 200_000, 4
def work(v, lock, batch):
    local = 0
    for i in range(1, N + 1):
        local += 1
        if i % batch == 0:
            with lock:
                v.value += local
            local = 0
    if local:
        with lock: v.value += local
def run(batch):
    v = mp.RawValue("q", 0); lock = mp.Lock()
    ps = [mp.Process(target=work, args=(v, lock, batch)) for _ in range(W)]
    t0 = time.perf_counter(); [p.start() for p in ps]; [p.join() for p in ps]
    return v.value, time.perf_counter() - t0
if __name__ == "__main__":
    print(f"{'lock taken every':>18} {'lock acquisitions':>18} {'result':>9} {'seconds':>8}")
    for b in (1, 10, 1000, N):
        got, dt = run(b)
        print(f"{b:>15,} adds {W*N//b:>18,} {got:>9,} {dt:>8.2f}")
