"""Measured costs on this machine, smallest to largest. Run: python3 latency_ladder.py
Files go in /tmp (ext4 on WSL2's virtual disk). Eviction = posix_fadvise(DONTNEED)."""
import mmap, os, tempfile, time


def per_op(fn, n):
    t = time.perf_counter()
    for i in range(n):
        fn(i)
    return (time.perf_counter() - t) / n


path = os.path.join(tempfile.mkdtemp(prefix="lab6_"), "f.bin")
with open(path, "wb") as f:
    f.write(os.urandom(64 << 20)); f.flush(); os.fsync(f.fileno())
fd = os.open(path, os.O_RDWR)
dfd = os.open(path, os.O_RDONLY | os.O_DIRECT)
buf = mmap.mmap(-1, 4096)                                          # page-aligned, as O_DIRECT requires
os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
os.pread(fd, 1 << 20, 0)                                           # warm the first MiB only


def cold_read(i):
    os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
    os.pread(fd, 4096, (i * 7919 % 16000) * 4096)


rows = [
    ("Python function call (no kernel)", per_op(lambda i: abs(i), 200000)),
    ("system call: os.getppid()", per_op(lambda i: os.getppid(), 200000)),
    ("4 KiB pread from the page cache", per_op(lambda i: os.pread(fd, 4096, (i % 256) * 4096), 100000)),
    ("4 KiB write into the page cache", per_op(lambda i: os.pwrite(fd, b"x" * 4096, (i % 256) * 4096), 100000)),
    ("4 KiB pread, page evicted first", per_op(cold_read, 3000)),
    ("4 KiB pread with O_DIRECT", per_op(lambda i: os.preadv(dfd, [buf], (i * 7919 % 16000) * 4096), 3000)),
    ("4 KiB write + fsync", per_op(lambda i: (os.pwrite(fd, b"y" * 4096, (i % 256) * 4096), os.fsync(fd)), 500)),
]
base = rows[0][1]
print(f"{'operation':36} {'time':>12}  {'vs a function call':>20}")
for name, t in rows:
    unit = f"{t * 1e9:8.0f} ns" if t < 1e-6 else f"{t * 1e6:8.1f} us"
    print(f"{name:36} {unit:>12}  {t / base:19,.0f}x")
