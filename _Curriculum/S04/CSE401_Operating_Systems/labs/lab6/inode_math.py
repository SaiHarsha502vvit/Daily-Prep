"""Inode addressing arithmetic (the classic ext2/ext3 pointer scheme): how big can a file be, and how many blocks does it cost? Run: python3 inode_math.py"""
BLOCK = 4096
PTR = 4                                   # bytes per block pointer (32-bit block numbers, as in ext2/ext3)
PER = BLOCK // PTR                        # pointers that fit in one indirect block
DIRECT = 12                               # direct pointers in the inode itself

print(f"block {BLOCK} bytes, pointer {PTR} bytes -> {PER} pointers per indirect block, {DIRECT} direct pointers in the inode")
levels = [("direct", DIRECT), ("single indirect", PER), ("double indirect", PER ** 2), ("triple indirect", PER ** 3)]
total = 0
print(f"{'range':18} {'data blocks':>14} {'bytes reachable':>18} {'cumulative max file':>20}")
for name, blocks in levels:
    total += blocks
    print(f"{name:18} {blocks:14,} {blocks * BLOCK:18,} {total * BLOCK / 2**30:17.3f} GiB")


def metadata_blocks(nblocks):
    """Indirect blocks needed to map a file of nblocks data blocks (classic pointer scheme)."""
    n, rest = 0, nblocks - min(nblocks, DIRECT)
    if rest > 0:                                                  # single indirect
        n += 1; rest -= min(rest, PER)
    if rest > 0:                                                  # double indirect: 1 top block + one block per PER data blocks
        chunk = min(rest, PER ** 2); n += 1 + -(-chunk // PER); rest -= chunk
    if rest > 0:                                                  # triple indirect
        n += 1 + -(-rest // PER ** 2) + -(-rest // PER)
    return n


print()
print(f"{'file size':>10} {'data blocks':>12} {'pointer blocks':>15} {'overhead':>9}   (an ext4 extent maps up to 128 MiB)")
for size in (4096, 48 * 1024, 4 << 20, 1 << 30, 100 << 30):
    data = -(-size // BLOCK)
    meta = metadata_blocks(data)
    print(f"{size:10,} {data:12,} {meta:15,} {meta / data * 100:8.2f}%   extents >= {-(-size // (128 << 20))}")

print()
print("reading ONE byte at offset X of a file, how many pointer blocks must be read before the data block?")
for off, label in ((0, "offset 0"), (12 * BLOCK, "first byte past the direct blocks"), ((12 + PER) * BLOCK, "first byte past single indirect"), ((12 + PER + PER ** 2) * BLOCK, "first byte past double indirect")):
    b = off // BLOCK
    hops = 0 if b < DIRECT else 1 if b < DIRECT + PER else 2 if b < DIRECT + PER + PER ** 2 else 3
    print(f"  {label:36} block {b:>10,} -> {hops} pointer block(s)")
