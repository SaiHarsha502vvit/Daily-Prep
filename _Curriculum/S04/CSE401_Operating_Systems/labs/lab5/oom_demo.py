"""Run INSIDE a memory-limited cgroup scope: start a memory eater, report how it ended and the cgroup's counters.
   systemd-run --user --scope -p MemoryMax=64M -p MemorySwapMax=0 -p OOMPolicy=continue python3 oom_demo.py
"""
import subprocess, sys, functools
print = functools.partial(print, flush=True)

cg = "/sys/fs/cgroup" + open("/proc/self/cgroup").read().strip().split(":", 2)[2]
def rd(name):
    return open(f"{cg}/{name}").read().strip()

print("cgroup:", cg.removeprefix("/sys/fs/cgroup"))
print("memory.max =", rd("memory.max"), "  memory.swap.max =", rd("memory.swap.max"))
p = subprocess.run([sys.executable, "eat_memory.py", "200"], capture_output=True, text=True)
print("last line of the eater:", p.stdout.strip().splitlines()[-1])
print("eater returncode:", p.returncode, "(shell status", 128 - p.returncode if p.returncode < 0 else p.returncode, ")")
print("memory.events:", rd("memory.events").replace("\n", ", "))
print("memory.peak =", int(rd("memory.peak")) >> 20, "MiB")
try:
    print("memory.swap.peak =", int(rd("memory.swap.peak")) >> 20, "MiB")
except OSError as e:
    print("memory.swap.peak: not available:", e.strerror)
stat = dict(l.split() for l in rd("memory.stat").splitlines())
print("memory.stat pgmajfault =", stat.get("pgmajfault"))
