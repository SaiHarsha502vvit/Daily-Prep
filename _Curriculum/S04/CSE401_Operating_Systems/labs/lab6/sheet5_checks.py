"""Checks every computed or enumerated answer on Exercise Sheet 5. Run: python3 sheet5_checks.py
Each line prints the exercise, the quantity, and the value that the worked solution quotes."""
import itertools, math, os, tempfile

print("== Exercise 1: hard link, symbolic link, rm, write")
d = tempfile.mkdtemp(prefix="lab6_"); os.chdir(d)
open("f", "w").write("one\n"); os.link("f", "g"); os.symlink("f", "s")
print("  links of f after ln:", os.stat("f").st_nlink)
os.unlink("f")
print("  links of g after rm f:", os.stat("g").st_nlink, "| cat g:", repr(open("g").read()), "| symlink s works:", os.path.exists("s"))
open("g", "w").write("two\n")
open("f", "w").write("brand new\n")                     # the name f exists again, as a NEW inode
print("  after echo two > g, then creating a new f: s reads", repr(open("s").read()), "(follows the NAME f), g reads", repr(open("g").read()))

print("== Exercise 2: offsets")
open("data", "w").write("0123456789ABCDEFGHIJ")
a = os.open("data", os.O_RDONLY)
r1 = os.read(a, 4)
b = os.dup(a); r2 = os.read(b, 4)
c = os.open("data", os.O_RDONLY); r3 = os.read(c, 4)
pid = os.fork()
if pid == 0:
    os.write(1, b"")
    os._exit(0 if os.read(a, 4) == b"89AB" else 1)
_, status = os.waitpid(pid, 0)
r5 = os.read(a, 4)
print("  reads:", r1, r2, r3, "| child read ok:", os.WEXITSTATUS(status) == 0, "| parent next read via a:", r5,
      "| offsets a,b,c:", os.lseek(a, 0, 1), os.lseek(b, 0, 1), os.lseek(c, 0, 1))

print("== Exercise 3: commit rates")
print("  single thread, 4 ms per fsync:", 1000 / 4, "commits/s")
print("  batch of 16 per 4 ms flush:", 16 * 1000 / 4, "commits/s; latency worst case wait 1 ms + flush 4 ms =", 1 + 4, "ms")
print("  latency: idle log = 1 ms join + 4 ms flush =", 1 + 4, "ms; worst case = running flush 4 + join 1 + own flush 4 =", 4 + 1 + 4, "ms")
print("  batch size needed at 4 ms per flush for 10,000/s:", 10000 / (1000 / 4))
print("  commits needed per second for 10,000 txn/s with batches of 16: flushes/s =", 10000 / 16, "-> flush time budget per flush", 1000 / (10000 / 16), "ms")

print("== Exercise 4: layout arithmetic")
TIB = 2 ** 40
inodes = TIB // 16384
table = inodes * 256
blocks = TIB // 4096
print("  inodes:", f"{inodes:,}", "inode table:", table / 2**30, "GiB =", f"{table / TIB * 100:.4f}% of the disk")
print("  data bitmap:", blocks, "bits =", blocks / 8 / 2**20, "MiB =", blocks // 8 // 4096, "blocks of 4 KiB")
per = 4096 // 4
print("  max file, 12 direct + single + double, 4-byte pointers:", (12 + per + per ** 2) * 4096, "bytes =", (12 + per + per ** 2) * 4096 / 2**30, "GiB")
data = -(-(100 << 20) // 4096); rest = data - 12
single = 1; rest -= per
double = 1 + -(-rest // per)
print("  100 MiB file: data blocks", data, "pointer blocks", single + double)
print("  open('/a/b/c/f') uncached reads: root inode + (dir data + inode) x 4 =", 1 + 2 * 4)

print("== Exercise 5: creating a file touches three structures")
W = {"I": "inode bitmap marks inode 7 used", "N": "inode 7 initialised", "D": "directory entry x -> 7"}
def verdict(done):
    bm, ini, ent = "I" in done, "N" in done, "D" in done
    if ent and not ini: return "BAD: entry points at an uninitialised (garbage) inode"
    if ent and not bm:  return "BAD: entry points at an inode the bitmap calls free (it may be given to someone else)"
    if bm and not ent:  return "LEAK: inode allocated, nobody names it (fsck can free it)"
    return "ok (nothing visible)" if not ent else "ok (file created)"
counts = {}
for r in range(4):
    for sub in itertools.combinations("INDX"[:3], r):
        v = verdict(sub); counts[v.split(":")[0].split(" (")[0]] = counts.get(v.split(":")[0].split(" (")[0], 0) + 1
        print(f"  {'+'.join(sub) or 'none':8} {v}")
print("  summary:", counts)
for order in ("NID", "NDI", "IND", "DNI"):
    row = [verdict(order[:k]).split(":")[0].split(" (")[0] for k in (1, 2, 3)]
    print("  order", order, "prefixes ->", row)

print("== Exercise 7: devices")
INT, POLL, PIO, SETUP = 8.0, 0.2, 2.0, 3.0
print("  polling beats interrupts when L <", INT, "us")
print("  DMA beats programmed I/O above N =", (SETUP + INT) * 1000 / PIO, "bytes")
print("  64 KiB transfer, CPU time: PIO", 65536 * PIO / 1000, "us, DMA", SETUP + INT, "us")
print("  interrupts per second at 20,000 requests/s x", INT, "us each ->", 20000 * INT / 1e6 * 100, "% of one core")

print("== Exercise 8: disks")
rpm, seek, mbs = 10000, 5.0, 125
rot = 60000 / rpm; t = seek + rot / 2 + 4096 / (mbs * 1e6) * 1000
print(f"  rotation {rot} ms, average latency {rot / 2} ms, 4 KiB access {t:.3f} ms, {1000 / t:.1f} IOPS, {4096 / (t / 1000) / 1e6:.3f} MB/s; 1 MiB: {seek + rot / 2 + (1 << 20) / (mbs * 1e6) * 1000:.3f} ms")
def travel(order, start):
    total, pos = 0, start
    for c in order: total += abs(c - pos); pos = c
    return total
queue, head = [82, 170, 43, 140, 24, 16, 190], 50
rest, pos, sstf = list(queue), head, []
while rest:
    n = min(rest, key=lambda c: abs(c - pos)); rest.remove(n); sstf.append(n); pos = n
up = sorted(c for c in queue if c >= head); down = sorted((c for c in queue if c < head), reverse=True)
look = up + down
print(f"  1 MiB random read: {seek + rot / 2 + (1 << 20) / (mbs * 1e6) * 1000:.3f} ms -> {(1 << 20) / ((seek + rot / 2 + (1 << 20) / (mbs * 1e6) * 1000) / 1000) / 1e6:.1f} MB/s; transfer alone {(1 << 20) / (mbs * 1e6) * 1000:.2f} ms")
print("  FCFS", travel(queue, head), "| SSTF", travel(sstf, head), sstf, "| LOOK up first", travel(look, head), look)

print("== Exercise 9: SSD endurance and RAID 5")
for wa in (4.0, 1.5):
    daily = 2.0 * wa
    print(f"  host writes 2 TB/day, WA {wa}: flash writes {daily} TB/day; 1 TB drive, 3,000 cycles = 3,000 TB -> {3000 / daily:.0f} days = {3000 / daily / 365:.2f} years")
data = [0xA5, 0x3C, 0x0F]
parity = data[0] ^ data[1] ^ data[2]
print("  parity", hex(parity), "| rebuild lost 0x3C:", hex(data[0] ^ data[2] ^ parity))
print("  5 disks of 10 TB RAID 5 usable:", 4 * 10, "TB; rebuild of one disk at 200 MB/s:", 10e12 / 200e6 / 3600, "h; reads from survivors:", 4 * 10, "TB")
print("  small write = 2 reads + 2 writes =", 4, "I/Os; array of 5 disks x 150 IOPS =", 5 * 150, "->", 5 * 150 / 4, "writes/s")
bits = 4 * 10e12 * 8
print("  P(at least one URE) over 40 TB at 1e-14 per bit:", f"{(1 - (1 - 1e-14) ** bits) * 100:.1f}%")
