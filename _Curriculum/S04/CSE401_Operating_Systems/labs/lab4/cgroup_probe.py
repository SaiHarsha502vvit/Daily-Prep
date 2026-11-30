"""Show which cgroup this process is in, which cgroup-v2 CPU files exist there, and the CPU it actually gets.
Run it plainly, then under:  systemd-run --user --scope -q -p CPUQuota=50% python3 cgroup_probe.py"""
import time
cg = open("/proc/self/cgroup").read().strip()
print("cgroup:", cg)
path = "/sys/fs/cgroup" + cg.split("::")[1]
for f in ("cgroup.controllers", "cpu.max", "cpu.weight", "cpu.stat"):
    try:
        print(f"{f} =", open(f"{path}/{f}").read().split("\n")[:3])
    except OSError as e:
        print(f"{f} -> {type(e).__name__}")
t0, c0 = time.time(), time.process_time()
while time.time() - t0 < 4:
    pass
print("cpu seconds / wall seconds = %.2f" % ((time.process_time() - c0) / (time.time() - t0)))
