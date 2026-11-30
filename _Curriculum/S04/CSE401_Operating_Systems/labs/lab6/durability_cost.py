"""What a write costs, and what durability costs. Run: python3 durability_cost.py   (files go to /tmp)"""
import os, tempfile, time

d = tempfile.mkdtemp(prefix="lab6_")
N = 200
payload = b"x" * 128

def per_call(label, op, prep=None):
    fd = os.open(os.path.join(d, label.replace(" ", "_")), os.O_WRONLY | os.O_CREAT | os.O_APPEND)
    t = time.perf_counter()
    for _ in range(N):
        op(fd)
    us = (time.perf_counter() - t) / N * 1e6
    os.close(fd)
    print(f"{label:34} {us:9.1f} us per call")
    return us

a = per_call("write only (128 B append)", lambda fd: os.write(fd, payload))
b = per_call("write + fsync", lambda fd: (os.write(fd, payload), os.fsync(fd)))
c = per_call("write + fdatasync", lambda fd: (os.write(fd, payload), os.fdatasync(fd)))
print(f"fsync is {b / a:,.0f}x the cost of the bare write")

# overwrite inside a preallocated file: the size never changes, so fdatasync can skip the inode update
fd = os.open(os.path.join(d, "prealloc"), os.O_WRONLY | os.O_CREAT)
os.posix_fallocate(fd, 0, 8 << 20); os.fsync(fd)
def overwrite(sync):
    t = time.perf_counter()
    for i in range(N):
        os.pwrite(fd, b"y" * 512, 4096 * 7); sync(fd)
    return (time.perf_counter() - t) / N * 1e6
for rnd in (1, 2):
    print(f"overwrite 512 B, round {rnd}: fsync {overwrite(os.fsync):7.1f} us   fdatasync {overwrite(os.fdatasync):7.1f} us")
os.close(fd)
