"""Run a multi-process CPU burst inside the current cgroup and report wall time and cpu.stat throttling.
Run:  systemd-run --user --scope -q -p CPUQuota=50% python3 throttle_measure.py 4 100
(arguments: processes, CPU milliseconds each)"""
import multiprocessing as mp, sys, time

def burn(ms):
    c0 = time.process_time()
    while (time.process_time() - c0) * 1000 < ms:
        pass

def stat():
    cg = open("/proc/self/cgroup").read().strip().split("::")[1]
    d = {}
    for line in open(f"/sys/fs/cgroup{cg}/cpu.stat"):
        k, v = line.split(); d[k] = int(v)
    return d

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    ms = float(sys.argv[2]) if len(sys.argv) > 2 else 100
    s0 = stat(); t0 = time.perf_counter()
    ps = [mp.Process(target=burn, args=(ms,)) for _ in range(n)]
    for p in ps: p.start()
    for p in ps: p.join()
    wall = (time.perf_counter() - t0) * 1000
    s1 = stat()
    print(f"{n} processes x {ms:g} ms CPU each: wall {wall:.0f} ms")
    for k in ("nr_periods", "nr_throttled", "throttled_usec"):
        print(f"  {k:15} +{s1.get(k, 0) - s0.get(k, 0)}")
