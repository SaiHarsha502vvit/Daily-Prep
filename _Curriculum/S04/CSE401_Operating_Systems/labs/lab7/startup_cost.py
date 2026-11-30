"""How long does it take to start a program normally, inside fresh namespaces, and in the lab's mini container?"""
import os, subprocess, time, sys
N = 50
def bench(cmd):
    t0 = time.perf_counter()
    for _ in range(N):
        subprocess.run(cmd, check=True)
    return (time.perf_counter() - t0) / N * 1000
print(f"plain `true`:                                   {bench(['true']):6.2f} ms per start")
print(f"`true` in new user+pid+mount+uts+net namespaces: {bench(['unshare', '-rpfmun', '--mount-proc', 'true']):6.2f} ms per start")
IMPL = sys.argv[1] if len(sys.argv) > 1 else 'lab7_student.py'
print(f"`true` in the lab's Python mini container:       {bench([sys.executable, IMPL, 'true']):6.2f} ms per start")
print(f"Python interpreter start alone (for comparison): {bench([sys.executable, '-c', 'pass']):6.2f} ms per start")
