"""Recomputes every numeric answer of Exercise Sheet 4. Run: python3 sheet4_answers.py"""
from collections import OrderedDict
from tlb_sim import TLB, eat
from vm_format import build_tables

KiB, MiB, GiB = 2 ** 10, 2 ** 20, 2 ** 30

print("Ex 1: 0x12345678 with 4 KiB pages: page", hex(0x12345678 >> 12), "offset", hex(0x12345678 & 0xFFF),
      "| with 64 KiB pages: page", hex(0x12345678 >> 16), "offset", hex(0x12345678 & 0xFFFF))

table = {0: 2, 1: 7, 2: None, 3: 4}                       # Ex 2: 16-bit addresses, 1 KiB pages
for va in (0x0C05, 0x0805, 0x03FF):
    vpn, off = va >> 10, va & 0x3FF
    f = table.get(vpn)
    print(f"Ex 2: va {va:#06x}: page {vpn}, offset {off:#x} ->", "page fault" if f is None else f"pa {(f << 10) | off:#06x}")

flat = 2 ** (39 - 12) * 8                                 # Ex 4
print("Ex 4a: 39-bit space, flat table:", flat // GiB, "GiB")
def tables_needed(regions):
    touched = [set() for _ in range(4)]
    for start, length in regions:
        for vpn in range(start >> 12, ((start + length - 1) >> 12) + 1):
            for depth in range(4):
                touched[depth].add(vpn >> (9 * (3 - depth) + 9) if depth else 0)
    return [len(t) for t in touched]
pl = tables_needed([(0x400000, 1 * MiB), (0x10000000, 3 * MiB), (0x7FFFFFF80000, 512 * KiB)])
print("Ex 4b: tables per level", pl, "total", sum(pl), "=", sum(pl) * 4, "KiB; 48-bit flat table is", 2 ** 36 * 8 // GiB, "GiB")

print(f"Ex 5: EAT(h=0.95) = {eat(.95, 80, 2):.1f} ns; ideal {eat(1, 80, 2):.1f} ns; slowdown {eat(.95, 80, 2) / eat(1, 80, 2) - 1:.1%}")
print(f"Ex 5: hit rate needed for <= 10% slowdown: {(402 - 1.1 * 82) / 320:.4%}")

t = TLB(3)                                                # Ex 6
trace = [1, 2, 3, 1, 4, 1, 2, 3]
marks = []
for p in trace:
    before = t.hits
    t.access(p); marks.append("H" if t.hits > before else "M")
print("Ex 6: trace", trace, "->", " ".join(marks), f"hits {t.hits}, misses {t.misses}; reach 1536 x 4 KiB = {1536 * 4 * KiB // MiB} MiB, x 2 MiB = {1536 * 2} MiB")

def faults(refs, n, policy):
    mem, f = [], 0
    for i, p in enumerate(refs):
        if p in mem:
            if policy == "LRU": mem.remove(p); mem.append(p)
            continue
        f += 1
        if len(mem) == n:
            if policy == "OPT":
                nxt = {q: (refs.index(q, i + 1) if q in refs[i + 1:] else 10 ** 9) for q in mem}
                mem.remove(max(nxt, key=nxt.get))
            else:
                mem.pop(0)
        mem.append(p)
    return f
refs = [7, 0, 1, 2, 0, 3, 0, 4, 2, 3, 0, 3, 2, 1, 2, 0, 1, 7, 0, 1]      # Ex 7
print("Ex 7:", {pol: faults(refs, 3, pol) for pol in ("FIFO", "LRU", "OPT")}, "with 3 frames;", "distinct pages", len(set(refs)))
print("Ex 7 FIFO by frames:", [faults(refs, n, "FIFO") for n in range(1, 8)])

pages = 2 * GiB // 4096                                   # Ex 8
per_child = int(pages * 0.15)
print(f"Ex 8: {pages} pages; per child {per_child} writes -> {per_child} faults, {per_child * 4096 / MiB:.1f} MiB; 4 children {4 * per_child} faults,"
      f" {4 * per_child * 4096 / GiB:.2f} GiB extra; Pss right after the forks {2 * GiB / 5 / MiB:.1f} MiB each")

limit = 4 * GiB + 16 * GiB * 50 // 100                    # Ex 9
print(f"Ex 9: CommitLimit = swap 4 GiB + 50% of 16 GiB = {limit // GiB} GiB; process 9 GiB, with fork {2 * 9} GiB")
