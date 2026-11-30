"""What does this process think its memory is? /proc/meminfo, versus the cgroup files that enforce limits."""
import os

def rd(path):
    try:
        return open(path).read().strip()
    except OSError as e:
        return f"(unreadable: {e.strerror})"

mi = {l.split(":")[0]: int(l.split()[1]) for l in open("/proc/meminfo")}
cg = "/sys/fs/cgroup" + open("/proc/self/cgroup").read().strip().split(":", 2)[2]
print("cgroup of this process:", cg.removeprefix("/sys/fs/cgroup"))
print(f"/proc/meminfo  MemTotal  = {mi['MemTotal'] // 1024} MiB    SwapTotal = {mi['SwapTotal'] // 1024} MiB   (the whole machine, whatever the limit)")
cur, mx = rd(cg + "/memory.current"), rd(cg + "/memory.max")
print(f"cgroup memory.current = {int(cur) >> 20 if cur.isdigit() else cur} MiB    memory.max = {int(mx) >> 20 if mx.isdigit() else mx}{' MiB' if mx.isdigit() else ''}")
print("vm.swappiness =", rd("/proc/sys/vm/swappiness"), "  oom_score =", rd("/proc/self/oom_score"), "  oom_score_adj =", rd("/proc/self/oom_score_adj"))
