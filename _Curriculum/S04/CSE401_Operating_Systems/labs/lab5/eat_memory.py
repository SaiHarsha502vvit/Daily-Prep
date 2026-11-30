"""Allocate and touch memory in 8 MiB steps up to a target. Used INSIDE a memory-limited cgroup only."""
import sys, time
target_mib = int(sys.argv[1])
chunks = []
for i in range(0, target_mib, 8):
    chunks.append(bytearray(8 * 1024 * 1024))           # bytearray zero-fills: every page is touched
    chunks[-1][::4096] = b"x" * len(chunks[-1][::4096])
    print(f"holding {i + 8} MiB", flush=True)
    time.sleep(0.02)
print("finished without being killed")
