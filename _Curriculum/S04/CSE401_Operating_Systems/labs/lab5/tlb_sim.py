"""A fully associative, LRU TLB simulator and the access patterns of Lecture 7.

This is a MODEL, not a measurement: it counts hits and misses for a given address trace.
It says nothing about how long a real CPU's TLB lookup takes.
"""
import random
import sys
from collections import OrderedDict

class TLB:
    def __init__(self, entries):
        self.entries, self.map = entries, OrderedDict()      # virtual page number -> True, oldest first
        self.hits = self.misses = 0

    def access(self, vpn):
        if vpn in self.map:
            self.map.move_to_end(vpn)                          # most recently used goes last
            self.hits += 1
        else:
            self.misses += 1
            if len(self.map) >= self.entries:
                self.map.popitem(last=False)                   # evict the least recently used
            self.map[vpn] = True

def trace(pattern, region_bytes, n, seed=1):
    """Yield n byte addresses inside a region of region_bytes, for 8-byte elements."""
    rnd = random.Random(seed)
    if pattern == "sequential":                  # a[0], a[1], a[2], ...   (stride 8 B)
        return [(i * 8) % region_bytes for i in range(n)]
    if pattern == "stride 64 B":                 # one access per cache line
        return [(i * 64) % region_bytes for i in range(n)]
    if pattern == "stride 4096 B":               # one access per 4 KiB page
        return [(i * 4096) % region_bytes for i in range(n)]
    if pattern == "random":                      # uniform over the region
        return [rnd.randrange(0, region_bytes, 8) for _ in range(n)]
    raise ValueError(pattern)

def hit_rate(addrs, entries, page_bytes):
    shift = page_bytes.bit_length() - 1
    t = TLB(entries)
    for a in addrs:
        t.access(a >> shift)
    return t.hits / (t.hits + t.misses)

def eat(h, t_mem=100.0, t_tlb=1.0, levels=4):
    """Effective access time in ns. A miss walks `levels` page-table entries in memory, then reads the data."""
    return h * (t_tlb + t_mem) + (1 - h) * (t_tlb + levels * t_mem + t_mem)

def hit_rate_random_replacement(addrs, entries, page_bytes, seed=1):
    """Same TLB, but the victim is chosen at random instead of least recently used."""
    shift, rnd, slots, resident, hits = page_bytes.bit_length() - 1, random.Random(seed), [], set(), 0
    for a in addrs:
        vpn = a >> shift
        if vpn in resident:
            hits += 1
            continue
        if len(slots) >= entries:
            i = rnd.randrange(len(slots))
            resident.discard(slots[i]); slots[i] = vpn
        else:
            slots.append(vpn)
        resident.add(vpn)
    return hits / len(addrs)

if __name__ == "__main__":
    if sys.argv[1:] == ["random-replacement"]:
        a = trace("stride 4096 B", 64 * 2 ** 20, 1_000_000)
        print(f"stride 4096 B, 2560 entries, random replacement: {hit_rate_random_replacement(a, 2560, 4096) * 100:.2f}% hits (LRU: 0.00%)")
        sys.exit(0)
    MiB = 2 ** 20
    region, n = 64 * MiB, 1_000_000
    patterns = ["sequential", "stride 64 B", "stride 4096 B", "random"]
    sizes = [(4096, 64), (4096, 2560), (2 * MiB, 64)]
    print(f"region {region // MiB} MiB, {n:,} accesses; hit rate in %")
    print(f"{'pattern':<15}" + "".join(f"{p // 1024:>6} KiB pages, {e:>4} entries |" for p, e in sizes))
    rates = {}
    for pat in patterns:
        addrs = trace(pat, region, n)
        row = []
        for p, e in sizes:
            h = hit_rate(addrs, e, p)
            rates[(pat, p, e)] = h
            row.append(f"{h * 100:>26.2f} |")
        print(f"{pat:<15}" + "".join(row))
    print("\nEffective access time (t_mem = 100 ns, t_TLB = 1 ns, 4-level walk), 4 KiB pages, 64 entries:")
    for pat in patterns:
        h = rates[(pat, 4096, 64)]
        print(f"  {pat:<15} h = {h:.4f}  EAT = {eat(h):7.1f} ns")
    print("\nTLB reach = entries x page size:")
    for p, e in [(4096, 64), (4096, 2560), (2 * MiB, 64), (2 * MiB, 1024), (1 << 30, 4)]:
        reach = e * p
        print(f"  {e:>5} entries x {p // 1024:>9,} KiB = {reach / MiB:>10,.2f} MiB")
