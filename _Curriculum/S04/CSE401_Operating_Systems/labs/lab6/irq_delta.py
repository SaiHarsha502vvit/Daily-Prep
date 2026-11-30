"""Which interrupts fire while a file is read from the device? Run: python3 irq_delta.py
Compares /proc/interrupts and the block layer's request counter before and after two cold reads of a 128 MiB file."""
import mmap, os, random, tempfile


def irq_totals():
    rows = {}
    for line in open("/proc/interrupts").read().splitlines()[1:]:
        parts = line.split()
        label = parts[0].rstrip(":")
        counts = [int(x) for x in parts[1:] if x.isdigit()]
        name = " ".join(x for x in parts[1 + len(counts):])
        rows[label] = (sum(counts), name)
    return rows


def block_reads(path):
    st = os.stat(path)
    return int(open(f"/sys/dev/block/{os.major(st.st_dev)}:{os.minor(st.st_dev)}/stat").read().split()[0])


def measure(label, path, fn):
    fd = os.open(path, os.O_RDONLY)
    os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
    a, ra = irq_totals(), block_reads(path)
    fn()
    b, rb = irq_totals(), block_reads(path)
    delta = sorted(((b[k][0] - a[k][0], k, b[k][1]) for k in b if k in a and b[k][0] > a[k][0]), reverse=True)[:3]
    print(f"{label}: {rb - ra} block-layer read requests; busiest interrupt lines:")
    for n, k, name in delta:
        print(f"    IRQ {k:>4}: +{n:6} interrupts  ({name[:48]})")
    os.close(fd)


path = os.path.join(tempfile.mkdtemp(prefix="lab6_"), "f.bin")
with open(path, "wb") as f:
    for _ in range(128):
        f.write(os.urandom(1 << 20))
    f.flush(); os.fsync(f.fileno())


def sequential():
    fd = os.open(path, os.O_RDONLY)
    while os.read(fd, 1 << 20):
        pass
    os.close(fd)


def random_direct():
    fd = os.open(path, os.O_RDONLY | os.O_DIRECT)
    buf = mmap.mmap(-1, 4096)
    rnd = random.Random(1)
    for _ in range(5000):
        os.preadv(fd, [buf], rnd.randrange(128 * 256) * 4096)
    os.close(fd)


measure("sequential read, 1 MiB per call", path, sequential)
measure("5,000 random 4 KiB reads with O_DIRECT", path, random_direct)
