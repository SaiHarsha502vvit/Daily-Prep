"""Sequential vs random reads with the page cache out of the way. Run: python3 seq_vs_random.py [MiB]
The file goes in /tmp (ext4 on a virtual disk under WSL2). Eviction = posix_fadvise(DONTNEED), no root needed.
Every figure is for THIS virtual disk, whose backing file the Windows host caches too: read the RATIOS."""
import mmap, os, random, sys, tempfile, time

MIB = int(sys.argv[1]) if len(sys.argv) > 1 else 256
PAGE = 4096

def sysfs(path):
    try: return open(path).read().strip()
    except OSError: return "?"

def queue_attr(base, name):
    for p in (f"{base}/queue/{name}", f"{base}/../queue/{name}"):      # a whole disk, or a partition of one
        v = sysfs(p)
        if v != "?": return v
    return "?"

def dev_stat(path):
    st = os.stat(path); base = f"/sys/dev/block/{os.major(st.st_dev)}:{os.minor(st.st_dev)}"
    return base, [int(x) for x in sysfs(base + "/stat").split()]

def evict(fd):
    os.fsync(fd); os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)

def timed(label, fd, path, fn):
    evict(fd)
    base, before = dev_stat(path); t = time.perf_counter()
    nbytes = fn(); dt = time.perf_counter() - t
    _, after = dev_stat(path)
    ios, sectors = after[0] - before[0], after[2] - before[2]
    print(f"{label:34} {dt * 1000:8.1f} ms  {nbytes / dt / 1e6:8.1f} MB/s  {dt / (nbytes / PAGE) * 1e6:8.1f} us per 4 KiB  "
          f"block-layer reads {ios:6}  avg {sectors * 512 / max(ios, 1) / 1024:7.1f} KiB each")

if __name__ == "__main__":
    path = os.path.join(tempfile.mkdtemp(prefix="lab6_"), "data.bin")
    with open(path, "wb") as f:
        for _ in range(MIB): f.write(os.urandom(1 << 20))
    fd = os.open(path, os.O_RDONLY)
    base, _ = dev_stat(path)
    print(f"device {base.split('/')[-1]}  rotational={queue_attr(base, 'rotational')}  "
          f"scheduler={queue_attr(base, 'scheduler')}  read_ahead_kb={queue_attr(base, 'read_ahead_kb')}  file {MIB} MiB")
    pages = MIB * 256
    n_random = 20000
    rnd = random.Random(42); offsets = [rnd.randrange(pages) * PAGE for _ in range(n_random)]

    def seq_buffered(chunk):
        def run():
            total = 0
            while True:
                b = os.read(fd, chunk)
                if not b: return total
                total += len(b)
        return run
    def rand_buffered():
        for o in offsets: os.pread(fd, PAGE, o)
        return n_random * PAGE
    def rand_buffered_nora():
        os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_RANDOM)
        for o in offsets: os.pread(fd, PAGE, o)
        os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_NORMAL)
        return n_random * PAGE
    dfd = os.open(path, os.O_RDONLY | os.O_DIRECT)
    buf = mmap.mmap(-1, PAGE)                                   # page-aligned buffer, required by O_DIRECT
    def direct_rand():
        for o in offsets: os.preadv(dfd, [buf], o)
        return n_random * PAGE
    def direct_seq():
        for i in range(n_random): os.preadv(dfd, [buf], i * PAGE)
        return n_random * PAGE

    os.lseek(fd, 0, 0); timed("sequential, 1 MiB reads, buffered", fd, path, seq_buffered(1 << 20))
    os.lseek(fd, 0, 0); timed("sequential, 4 KiB reads, buffered", fd, path, seq_buffered(PAGE))
    timed("random 4 KiB reads, buffered", fd, path, rand_buffered)
    timed("random 4 KiB, readahead off", fd, path, rand_buffered_nora)
    timed("sequential 4 KiB, O_DIRECT", fd, path, direct_seq)
    timed("random 4 KiB, O_DIRECT", fd, path, direct_rand)
    os.unlink(path)
