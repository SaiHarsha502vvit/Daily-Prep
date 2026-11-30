"""cgroup v2 cpu.max = "QUOTA PERIOD" (microseconds).  Predict the wall time of a multi-threaded burst.
Usage: python3 throttle_math.py [threads] [cpu_ms_per_thread] [quota_us] [period_us]"""
import math, sys

def wall_time_ms(threads, cpu_ms_each, quota_us, period_us):
    """All threads start together at the start of a period and run flat out on separate CPUs."""
    total_us = threads * cpu_ms_each * 1000            # CPU time the burst needs
    if quota_us >= period_us * threads:                 # quota never binds
        return cpu_ms_each
    per_period = quota_us                              # CPU time available per period
    full = math.ceil(total_us / per_period) - 1        # periods that are used up completely
    last = total_us - full * per_period                # CPU still needed in the final period
    # in each full period the quota is gone after quota/threads of wall time, then threads sit throttled
    return (full * period_us + last / threads) / 1000

if __name__ == "__main__":
    a = [float(x) for x in sys.argv[1:]]
    th, ms, q, p = (a + [4, 100, 50_000, 100_000][len(a):])[:4]
    print(f"{int(th)} threads x {ms:g} ms CPU each, cpu.max = {int(q)} {int(p)}")
    print(f"  CPU the burst needs  : {th * ms:g} ms")
    print(f"  quota per period     : {q / 1000:g} ms of CPU  = {q / p:g} CPUs on average")
    print(f"  without a quota      : {ms:g} ms wall (one CPU per thread)")
    print(f"  wall time with quota : {wall_time_ms(int(th), ms, int(q), int(p)):.1f} ms")
    print(f"  runs for {q / th / 1000:g} ms of each {p / 1000:g} ms period, then is throttled")
