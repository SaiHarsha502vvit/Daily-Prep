"""Page cache: cold read, warm read, and who really touched the disk. Run: python3 pagecache.py [MiB]
Eviction uses posix_fadvise(DONTNEED), which needs no root and drops CLEAN pages only (so we fsync first)."""
import ctypes, mmap, os, sys, tempfile, time

libc = ctypes.CDLL("libc.so.6", use_errno=True)
libc.mmap.restype = ctypes.c_void_p
libc.mmap.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_long]
libc.mincore.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_char_p]

def resident(path):
    """(pages in the page cache, total pages) according to mincore(2)."""
    size = os.stat(path).st_size
    fd = os.open(path, os.O_RDONLY)
    try:
        addr = libc.mmap(None, size, mmap.PROT_READ, mmap.MAP_SHARED, fd, 0)   # mapping reads nothing
        pages = (size + 4095) // 4096
        vec = ctypes.create_string_buffer(pages)
        if libc.mincore(ctypes.c_void_p(addr), size, vec) != 0:
            raise OSError(ctypes.get_errno(), "mincore")
        libc.munmap(ctypes.c_void_p(addr), size)
        return sum(b & 1 for b in vec.raw), pages
    finally:
        os.close(fd)

def evict(path):
    fd = os.open(path, os.O_RDONLY)
    os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
    os.close(fd)

def io_counters():
    d = dict(l.split(": ") for l in open("/proc/self/io").read().splitlines())
    return int(d["rchar"]), int(d["read_bytes"])

def read_all(path):
    r0, b0 = io_counters(); t = time.perf_counter()
    fd = os.open(path, os.O_RDONLY)
    while os.read(fd, 1 << 20):
        pass
    os.close(fd)
    dt = time.perf_counter() - t; r1, b1 = io_counters()
    return dt, (r1 - r0) >> 20, (b1 - b0) >> 20

if __name__ == "__main__":
    mib = int(sys.argv[1]) if len(sys.argv) > 1 else 256
    path = os.path.join(tempfile.mkdtemp(prefix="lab6_"), "big.bin")
    with open(path, "wb") as f:
        for _ in range(mib):
            f.write(os.urandom(1 << 20))
        f.flush(); os.fsync(f.fileno())
    def line(label):
        n, t = resident(path); print(f"{label:34} resident {n:6}/{t} pages ({100 * n // t:3}%)")
    line("after write + fsync")
    evict(path); line("after posix_fadvise(DONTNEED)")
    for name in ("read #1 (cold)", "read #2 (warm)"):
        dt, rchar, rb = read_all(path)
        print(f"{name}: {dt * 1000:7.1f} ms = {mib / dt:7.0f} MiB/s   rchar +{rchar} MiB, read_bytes +{rb} MiB")
        line("  after " + name.split()[1])
    os.unlink(path)
