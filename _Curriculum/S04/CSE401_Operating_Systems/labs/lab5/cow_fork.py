"""Predict, then run: fork a process that owns 64 MiB, let the child write some of it, count faults and memory."""
import mmap, os, time
from memlib import faults, rollup, PAGE

SIZE, N_WRITE = 64 * 1024 * 1024, 2048              # the child will write 2048 pages = 8 MiB
m = mmap.mmap(-1, SIZE, flags=mmap.MAP_PRIVATE | mmap.MAP_ANONYMOUS)
for off in range(0, SIZE, PAGE):
    m[off] = 1                                        # parent owns 16384 private pages

def line(tag):
    r = rollup()
    print(f"{tag:<34} Rss {r['Rss'] // 1024:>4} MiB  Pss {r['Pss'] // 1024:>4} MiB  "
          f"Private_Dirty {r['Private_Dirty'] // 1024:>4} MiB  Shared_Dirty {r['Shared_Dirty'] // 1024:>4} MiB", flush=True)

line("parent before fork")
print(f"prediction: child reads fault 0 times (PTEs copied); child writes {N_WRITE} pages -> about {N_WRITE} faults", flush=True)
r_pipe, w_pipe = os.pipe()
pid = os.fork()
if pid == 0:                                          # ---- child
    os.close(w_pipe)
    mn0, _ = faults()
    line("child just after fork")
    for off in range(0, SIZE, PAGE):
        m[off]                                        # read every page
    mn1, _ = faults()
    print(f"child: read all {SIZE // PAGE} pages: minor faults +{mn1 - mn0}", flush=True)
    for i in range(N_WRITE):
        m[i * PAGE] = 2                               # write 2048 pages
    mn2, _ = faults()
    print(f"child: wrote {N_WRITE} pages:  minor faults +{mn2 - mn1}", flush=True)
    line("child after writing")
    os.read(r_pipe, 1)                                # wait for the parent
    os._exit(0)
os.close(r_pipe)
time.sleep(1.0)                          # let the child finish its work
line("parent while child holds copies")
mn0, _ = faults()
os.write(w_pipe, b"x"); os.waitpid(pid, 0)
for off in range(0, SIZE, PAGE):
    m[off] = 3                                        # parent writes every page after the child exited
mn1, _ = faults()
print(f"parent: wrote all {SIZE // PAGE} pages after child exited: minor faults +{mn1 - mn0}")
line("parent at the end")
