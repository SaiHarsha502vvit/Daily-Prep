"""Evidence that the kernel takes the CPU away: count involuntary context switches of a busy loop,
alone on a CPU and then sharing it with a second busy loop."""
import sys, time, subprocess
def busy(seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end: pass
def switches():
    d = {}
    for line in open("/proc/self/status"):
        if "ctxt_switches" in line:
            k, v = line.split(":"); d[k.strip()] = int(v)
    return d
mode = sys.argv[1]
rival = None
if mode == "shared":
    rival = subprocess.Popen(["taskset", "-c", "3", sys.executable, "-c",
                              "import time\nend=time.monotonic()+2.5\nwhile time.monotonic()<end: pass"])
before = switches(); busy(2.0); after = switches()
if rival: rival.wait()
print(f"{mode:>7}: voluntary {after['voluntary_ctxt_switches']-before['voluntary_ctxt_switches']:>4}, "
      f"involuntary {after['nonvoluntary_ctxt_switches']-before['nonvoluntary_ctxt_switches']:>4}  (2 s busy loop on CPU 3)")
