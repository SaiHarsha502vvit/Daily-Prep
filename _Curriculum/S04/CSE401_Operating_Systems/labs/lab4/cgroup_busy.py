"""Spin for N seconds, then print the CPU time charged to THIS process's cgroup (cpu.stat usage_usec)
and its cpu.weight / cpu.max. Usage (two competitors on one CPU, weights 300 and 100):
  taskset -c 0 systemd-run --user --scope -q -p CPUWeight=300 python3 cgroup_busy.py A 6 &
  taskset -c 0 systemd-run --user --scope -q -p CPUWeight=100 python3 cgroup_busy.py B 6 ; wait"""
import sys, time
label, secs = sys.argv[1], float(sys.argv[2])
cg = "/sys/fs/cgroup" + open("/proc/self/cgroup").read().strip().split("::")[1]
t0 = time.time()
while time.time() - t0 < secs:
    pass
usage = [l.split()[1] for l in open(cg + "/cpu.stat") if l.startswith("usage_usec")][0]
weight = open(cg + "/cpu.weight").read().strip()
quota = open(cg + "/cpu.max").read().strip()
print(f"{label}: cpu.weight={weight} cpu.max='{quota}' CPU charged to the cgroup = {int(usage) / 1e6:.2f} s of {secs:g} s")
