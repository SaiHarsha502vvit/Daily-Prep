"""Two CPU-bound processes pinned to ONE CPU, at different nice values: who gets how much CPU?
Usage: python3 nice_share.py [nice_a] [nice_b] [seconds] [cpu]      (defaults: 0 5 10 0)
Reads utime+stime of each child from /proc/PID/stat (clock ticks) after a fixed interval."""
import os, signal, sys, time

def cpu_ticks(pid):
    with open(f"/proc/{pid}/stat") as f:
        rest = f.read().rsplit(")", 1)[1].split()   # fields after "(comm)": state is rest[0]
    return int(rest[11]) + int(rest[12])            # utime (field 14) + stime (field 15)

def busy():
    x = 0
    while True:
        x += 1

def main():
    na = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    nb = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    secs = float(sys.argv[3]) if len(sys.argv) > 3 else 10.0
    cpu = int(sys.argv[4]) if len(sys.argv) > 4 else 0
    everyone = os.sched_getaffinity(0)
    os.sched_setaffinity(0, {cpu})          # children inherit: both share ONE cpu
    kids = []
    for nice in (na, nb):
        pid = os.fork()
        if pid == 0:
            os.nice(nice)                   # raise niceness (lower priority) in the child
            busy()
        kids.append(pid)
    os.sched_setaffinity(0, everyone)       # the parent itself must not compete
    time.sleep(secs)
    ticks = [cpu_ticks(p) for p in kids]
    for p in kids:
        os.kill(p, signal.SIGKILL); os.waitpid(p, 0)
    hz = os.sysconf("SC_CLK_TCK"); total = sum(ticks)
    for nice, t in zip((na, nb), ticks):
        print(f"nice {nice:>3}: {t / hz:6.2f} s of CPU   share {100 * t / total:5.1f}%")
    print(f"sum {total / hz:.2f} s of {secs:.0f} s interval on cpu {cpu}")
    print(f"ratio measured {ticks[0] / ticks[1]:.2f}")

if __name__ == "__main__":
    main()
