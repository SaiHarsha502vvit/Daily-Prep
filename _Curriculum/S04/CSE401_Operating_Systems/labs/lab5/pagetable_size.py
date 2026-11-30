"""How big is a flat page table for a 48-bit address space, and how much does a 4-level tree save?"""
PAGE = 4096          # bytes per page
PTE = 8              # bytes per page-table entry
VA_BITS = 48
IDX_BITS = 9         # 512 entries per table = 4096 / 8

def gib(n): return n / 2**30

# 1. flat table: one entry for every possible virtual page
pages = 2 ** (VA_BITS - 12)
flat = pages * PTE
print(f"virtual pages in a {VA_BITS}-bit space: 2^{VA_BITS-12} = {pages:,}")
print(f"flat table: {pages:,} entries x {PTE} B = {flat:,} B = {gib(flat):.0f} GiB per process")

# 2. 4-level tree: count the tables a sparse process really needs
def tables_needed(regions):
    """regions = list of (start, length) in bytes. Returns tables per level (L4 root first)."""
    touched = [set() for _ in range(4)]           # touched[k] holds the prefixes of tables at depth k
    for start, length in regions:
        first, last = start >> 12, (start + length - 1) >> 12
        for vpn in range(first, last + 1):
            for depth in range(4):                # depth 0 = root table (always 1), depth 3 = leaf tables
                touched[depth].add(vpn >> (9 * (3 - depth) + 9) if depth else 0)
    return [len(t) for t in touched]

KiB, MiB = 1024, 1024 ** 2
process = [
    (0x0000_0040_0000, 256 * KiB),     # program text near 4 MiB
    (0x0000_1000_0000, 8 * MiB),       # heap
    (0x7FFF_FFE0_0000, 2 * MiB),       # stack just under the top of the user half
]
per_level = tables_needed(process)
total = sum(per_level)
print("\nsparse process: 256 KiB text + 8 MiB heap + 2 MiB stack")
print("tables per level (root, L3, L2, L1 leaf):", per_level)
print(f"tree size: {total} tables x 4096 B = {total*4096:,} B = {total*4} KiB")
print(f"flat/tree ratio: {flat/(total*4096):,.0f}x")

# 3. the tree is not free: a fully mapped 1 GiB region
dense = [(0x0000_4000_0000, 1024 * MiB)]
pl = tables_needed(dense)
print("\nfully mapped 1 GiB: tables per level:", pl, f"-> {sum(pl)*4} KiB of tables for {1024*1024} KiB of data"
      f" ({sum(pl)*4096/2**30*100:.2f}% overhead)")
