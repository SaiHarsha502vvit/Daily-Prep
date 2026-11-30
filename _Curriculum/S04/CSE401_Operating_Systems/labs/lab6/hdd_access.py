"""Hard-disk access time from seek + rotation + transfer, and three ways to order a queue of requests.
Run: python3 hdd_access.py"""
def access(rpm, seek_ms, mb_s, size):
    rot_ms = 60_000 / rpm                       # one full rotation
    latency = rot_ms / 2                        # on average, half a rotation to bring the sector under the head
    xfer = size / (mb_s * 1e6) * 1000
    return seek_ms, latency, xfer, seek_ms + latency + xfer

print(f"{'disk':32} {'request':>9} {'seek':>7} {'rotate':>7} {'xfer':>7} {'total ms':>9} {'MB/s':>8}")
for name, rpm, seek, mb in (("7,200 rpm, 8 ms seek, 150 MB/s", 7200, 8.0, 150), ("15,000 rpm, 4 ms seek, 200 MB/s", 15000, 4.0, 200)):
    for label, size in (("4 KiB", 4096), ("1 MiB", 1 << 20), ("100 MiB", 100 << 20)):
        s, r, x, t = access(rpm, seek, mb, size)
        print(f"{name:32} {label:>9} {s:7.2f} {r:7.2f} {x:7.3f} {t:9.3f} {size / (t / 1000) / 1e6:8.3f}")
s, r, x, t = access(7200, 8.0, 150, 4096)
print(f"random 4 KiB reads run {150 / (4096 / (t / 1000) / 1e6):.0f}x slower than sequential on the 7,200 rpm disk; {1000 / t:.0f} IOPS")

print()
print("disk scheduling: cylinders of a queue served from head position 53 (cylinders 0-199)")
queue, head = [98, 183, 37, 122, 14, 124, 65, 67], 53
def travel(order, start):
    total, pos = 0, start
    for c in order: total += abs(c - pos); pos = c
    return total
fcfs = queue
rest, pos, sstf = list(queue), head, []
while rest:
    nxt = min(rest, key=lambda c: abs(c - pos)); rest.remove(nxt); sstf.append(nxt); pos = nxt
up = sorted(c for c in queue if c >= head); down = sorted((c for c in queue if c < head), reverse=True)
look = up + down
print(f"first come first served: {travel(fcfs, head):4} cylinders  order {fcfs}")
print(f"shortest seek first:     {travel(sstf, head):4} cylinders  order {sstf}")
print(f"elevator (LOOK, up first): {travel(look, head):4} cylinders  order {look}")
