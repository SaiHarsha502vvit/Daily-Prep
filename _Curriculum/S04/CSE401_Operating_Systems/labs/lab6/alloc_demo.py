"""Allocation and fragmentation in a toy bitmap allocator. Run: python3 alloc_demo.py
Two files grow alternately, one block at a time. Eager allocation takes the first free block each time;
delayed allocation (what ext4 does) waits until it knows how much to write and then takes a contiguous run."""


def extents(blocks):
    """Number of contiguous runs in a list of block numbers."""
    return sum(1 for i, b in enumerate(blocks) if i == 0 or b != blocks[i - 1] + 1)


def eager(n):
    bitmap, files = [0] * 64, {"A": [], "B": []}
    for _ in range(n):
        for name in "AB":                                        # alternate: A, B, A, B ...
            b = bitmap.index(0); bitmap[b] = 1; files[name].append(b)
    return files


def delayed(n):
    bitmap, files = [0] * 64, {"A": [], "B": []}
    for name in "AB":                                            # each file's n blocks are placed together at flush time
        start = next(i for i in range(64) if not any(bitmap[i:i + n]))
        for b in range(start, start + n): bitmap[b] = 1; files[name].append(b)
    return files


for label, fn in (("eager (first free block, per write)", eager), ("delayed (contiguous run at flush)", delayed)):
    f = fn(8)
    print(f"{label}:")
    for name, blocks in f.items():
        print(f"  file {name}: blocks {blocks}  -> {extents(blocks)} extent(s)")

print()
print("cost of reading file A sequentially, counting head movements between non-adjacent blocks:")
for label, fn in (("eager", eager), ("delayed", delayed)):
    blocks = fn(8)["A"]
    print(f"  {label:8} {extents(blocks) - 1} seek(s)")
