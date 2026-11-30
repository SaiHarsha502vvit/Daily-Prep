"""One set of system calls, three different file systems. Run: python3 vfs_same_calls.py"""
import os, tempfile

def fstype(path):
    best = ("", "?")
    for line in open("/proc/self/mountinfo"):
        left, right = line.split(" - ")
        mnt = left.split()[4]
        if (path == mnt or path.startswith(mnt.rstrip("/") + "/")) and len(mnt) >= len(best[0]):
            best = (mnt, right.split()[0])
    return best[1]

targets = {"/proc/version": None}
for base in ("/dev/shm", "/tmp"):
    p = os.path.join(tempfile.mkdtemp(prefix="lab6_", dir=base), "f.txt")
    open(p, "w").write("hello vfs\n"); targets[p] = None
for path in targets:
    fd = os.open(path, os.O_RDONLY)                  # the same four calls on every file system
    st = os.fstat(fd); data = os.read(fd, 4096); end = os.read(fd, 4096); os.close(fd)
    print(f"{path[:34]:34} fs={fstype(path):7} st_size={st.st_size:4} read {len(data):3} bytes, then {len(end)} (end of file)")
