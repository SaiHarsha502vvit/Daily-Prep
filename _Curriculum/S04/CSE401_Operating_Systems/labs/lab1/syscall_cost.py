"""How much does crossing into the kernel cost? Compare a Python call that stays in user space
with one that makes a real system call, and with clock_gettime (served by the vDSO, no kernel entry)."""
import os, time
N = 1_000_000
def py_noop(): return 0
def bench(fn):
    t0 = time.perf_counter_ns()
    for _ in range(N): fn()
    return (time.perf_counter_ns() - t0) / N
base = bench(py_noop)
print(f"python function call (no kernel):         {base:6.1f} ns per call")
print(f"os.getppid()  (real system call):          {bench(os.getppid):6.1f} ns per call")
print(f"time.clock_gettime_ns (vDSO, user space):  {bench(lambda: time.clock_gettime_ns(time.CLOCK_MONOTONIC)):6.1f} ns per call")
