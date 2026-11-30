"""Lecture 7: a 16-bit address space with 4 KiB pages translated by hand, and external fragmentation."""

# --- 1. paging by hand: 16-bit virtual addresses, 4 KiB pages -> 4-bit page number, 12-bit offset
page_table = {0: 3, 1: 7, 2: 5, 3: None, 4: 12}      # virtual page -> physical frame (None = not mapped)
for va in (0x2A7C, 0x1000, 0x0FFF, 0x3000, 0x4004):
    vpn, off = va >> 12, va & 0xFFF
    frame = page_table.get(vpn)
    if frame is None:
        print(f"va {va:#06x} = page {vpn}, offset {off:#05x} -> page {vpn} is not mapped: page fault")
    else:
        pa = (frame << 12) | off
        print(f"va {va:#06x} = page {vpn}, offset {off:#05x} -> frame {frame} -> pa {pa:#07x}")

# --- 2. external fragmentation with whole-process segments (first fit) in 64 KiB of memory
KiB = 1024
free = [(0, 64 * KiB)]                       # list of (start, size) holes
def alloc(size):
    for i, (s, n) in enumerate(free):
        if n >= size:
            free[i:i + 1] = [(s + size, n - size)] if n > size else []
            return s
    return None
def release(start, size):
    free.append((start, size)); free.sort()
    merged = []
    for s, n in free:
        if merged and merged[-1][0] + merged[-1][1] == s:
            merged[-1] = (merged[-1][0], merged[-1][1] + n)
        else:
            merged.append((s, n))
    free[:] = merged
a, b, c, d = (alloc(16 * KiB) for _ in range(4))      # four 16 KiB processes fill memory
release(a, 16 * KiB); release(c, 16 * KiB)            # A and C exit
total = sum(n for _, n in free)
print(f"\nfree after A and C exit: holes {[(s // KiB, n // KiB) for s, n in free]} (start KiB, size KiB), total {total // KiB} KiB")
print("new 24 KiB process, segments:", "placed" if alloc(24 * KiB) is not None else "FAILS although 32 KiB are free")
print("same memory as 4 KiB pages: 24 KiB needs", 24 // 4, "frames,", total // 4096, "frames are free -> fits")
