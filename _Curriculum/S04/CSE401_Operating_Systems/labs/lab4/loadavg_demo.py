"""What does the load average count?  Runnable tasks (R) -- and, on Linux, uninterruptible (D) tasks.
Phase 1: N busy loops (R).  Phase 2: nothing.  Prints /proc/loadavg and the count of R tasks.
Usage: python3 loadavg_demo.py [n_busy] [seconds]"""
import os, signal, sys, time

def snap(label):
    la = open("/proc/loadavg").read().split()
    print(f"{label:28} loadavg(1,5,15 min) = {la[0]} {la[1]} {la[2]}   running/total = {la[3]}")

def main():
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    secs = float(sys.argv[2]) if len(sys.argv) > 2 else 60
    snap("before")
    kids = []
    for _ in range(n):
        pid = os.fork()
        if pid == 0:
            while True: pass
        kids.append(pid)
    for t in (10, 30, secs):
        time.sleep(t - (0 if t == 10 else (10 if t == 30 else 30)))
        snap(f"{n} busy loops, t={t:.0f} s")
    for p in kids:
        os.kill(p, signal.SIGKILL); os.waitpid(p, 0)

if __name__ == "__main__":
    main()
