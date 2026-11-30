"""Overcommit: mmap succeeds without memory; a request far beyond RAM + swap is refused. Nothing here touches the pages."""
import mmap
from memlib import status

def read(path):
    with open(path) as f:
        return f.read().strip()

mode = read("/proc/sys/vm/overcommit_memory")
print("vm.overcommit_memory =", mode, "(0 heuristic, 1 always, 2 strict)   vm.overcommit_ratio =", read("/proc/sys/vm/overcommit_ratio"))
info = {l.split(":")[0]: int(l.split()[1]) for l in open("/proc/meminfo") if l.split()[0].rstrip(":") in ("MemTotal", "SwapTotal", "CommitLimit", "Committed_AS")}
print({k: f"{v // 1024} MiB" for k, v in info.items()})

for gib in (2, 64):
    try:
        m = mmap.mmap(-1, gib << 30, flags=mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS)
        s = status()
        print(f"mmap {gib:>2} GiB: succeeded, VmSize {s['VmSize'] // 1024:>6} MiB, VmRSS {s['VmRSS'] // 1024:>3} MiB (never touched)")
        m.close()
    except OSError as e:
        print(f"mmap {gib:>2} GiB: refused: {e}")
