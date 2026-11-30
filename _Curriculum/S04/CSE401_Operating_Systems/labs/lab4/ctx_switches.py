"""Voluntary vs involuntary context switches, read from /proc/PID/status.
One process computes (CPU-bound), one sleeps in 10 ms naps (I/O-like), both pinned to the SAME cpu
together with a second competing busy loop so the CPU-bound one actually gets preempted.
Usage: python3 ctx_switches.py [seconds] [cpu]"""
import os, signal, sys, time

def ctx(pid):
    d = {}
    with open(f"/proc/{pid}/status") as f:
        for line in f:
            if "ctxt_switches" in line:
                k, v = line.split(":"); d[k] = int(v)
    return d["voluntary_ctxt_switches"], d["nonvoluntary_ctxt_switches"]

def state(pid):
    with open(f"/proc/{pid}/stat") as f:
        return f.read().rsplit(")", 1)[1].split()[0]      # R running/runnable, S sleeping, D uninterruptible, ...

def spin():
    while True: pass

def napper():
    while True: time.sleep(0.010)

def main():
    secs = float(sys.argv[1]) if len(sys.argv) > 1 else 5.0
    cpu = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    everyone = os.sched_getaffinity(0)
    os.sched_setaffinity(0, {cpu})
    kids = {}
    for name, fn in (("cpu-bound A", spin), ("cpu-bound B (competitor)", spin), ("sleeper", napper)):
        pid = os.fork()
        if pid == 0:
            fn()
        kids[name] = pid
    os.sched_setaffinity(0, everyone)
    time.sleep(secs)
    print(f"{'process':26} {'voluntary':>10} {'involuntary':>12} {'state':>6}   over {secs:.0f} s on cpu {cpu}")
    for name, pid in kids.items():
        v, n = ctx(pid)
        print(f"{name:26} {v:10d} {n:12d} {state(pid):>6}")
    for pid in kids.values():
        os.kill(pid, signal.SIGKILL); os.waitpid(pid, 0)

if __name__ == "__main__":
    main()
