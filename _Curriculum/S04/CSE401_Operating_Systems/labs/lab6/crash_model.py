"""An append touches three on-disk structures. Which partial writes are possible, and what does each leave?
A tiny model: 8-byte blocks, one file (inode) with one full block (block 4), appended with 8 bytes (block 5).
Run: python3 crash_model.py"""
from itertools import combinations
from collections import Counter

OLD = b"AAAAAAAA"; NEW = b"BBBBBBBB"; STALE = b"OLDSECRT"          # block 5 once belonged to a deleted file
START = {"bitmap": frozenset({4}), "inode": (8, (4,)), "data": {4: OLD, 5: STALE}, "jT": None}

def apply(disk, write):
    d = {"bitmap": disk["bitmap"], "inode": disk["inode"], "data": dict(disk["data"]), "jT": disk["jT"]}
    kind, val = write
    if kind == "B": d["bitmap"] = val
    elif kind == "I": d["inode"] = val
    elif kind == "D": d["data"][5] = val
    elif kind in ("jI", "jB", "jD", "jTxB", "jTxE"): d["jT"] = dict(d["jT"] or {}); d["jT"][kind] = val
    return d

W_B = ("B", frozenset({4, 5})); W_I = ("I", (16, (4, 5))); W_D = ("D", NEW)

def verdict(disk):
    size, ptrs = disk["inode"]
    if set(ptrs) - disk["bitmap"]: return "DANGLING: inode points at a block the bitmap says is free"
    if disk["bitmap"] - set(ptrs):  return "LEAK: block marked used, no inode owns it"
    if len(ptrs) == 2:
        return "new file (append complete)" if disk["data"][5] == NEW else "GARBAGE: file reads stale bytes " + repr(disk["data"][5])
    return "old file (append lost)"

def recover(disk):
    """Journal recovery: replay a transaction only if its commit record reached the disk."""
    j = disk["jT"]
    if j and "jTxE" in j and "jTxB" in j:
        for k in ("jI", "jB", "jD"):
            if k in j:
                disk = apply(disk, (k[1:], j[k]))
    d = dict(disk); d["jT"] = None
    return d

print("=== 1. no journal: the three writes may reach the disk in any combination (2^3 = 8 crash states)")
names = {"B": "bitmap", "I": "inode", "D": "data"}
writes = [W_B, W_I, W_D]
tally = Counter()
for r in range(4):
    for subset in combinations(writes, r):
        disk = START
        for w in subset: disk = apply(disk, w)
        v = verdict(disk); tally[v.split(":")[0].split(" (")[0]] += 1
        label = "+".join(names[w[0]] for w in subset) or "(nothing)"
        print(f"  written: {label:18} -> {v}")
print("  summary:", dict(tally))

def key(disk):
    return repr((sorted(disk["data"].items()), disk["inode"], sorted(disk["bitmap"]), sorted((disk["jT"] or {}).items(), key=str)))

def crash_states(phases, free=()):
    """Yield every disk a crash can leave. A crash inside phase k: all earlier phases complete, any subset
    of phase k's writes done. 'free' writes may additionally have reached the disk at any time."""
    for k in range(len(phases) + 1):
        base = START
        for ph in phases[:k]:
            for w in ph: base = apply(base, w)
        subsets = [()] if k == len(phases) else [s for r in range(len(phases[k]) + 1) for s in combinations(phases[k], r)]
        for s in subsets:
            for extra in ((), tuple(free)) if free else ((),):
                disk = base
                for w in tuple(s) + extra: disk = apply(disk, w)
                yield disk

JB = [("jTxB", 1), ("jI", W_I[1]), ("jB", W_B[1])]; JE = [("jTxE", 1)]
MODES = {
    "metadata journal, data written whenever (writeback mode)": ([JB, JE, [W_I, W_B]], [W_D]),
    "metadata journal, data first (ordered mode)":              ([[W_D], JB, JE, [W_I, W_B]], []),
    "data journal (data goes through the journal too)":         ([JB + [("jD", NEW)], JE, [W_I, W_B, W_D]], []),
}
print()
print("=== 2. journaling: crash at every point, then recovery replays committed transactions")
for mode, (phases, free) in MODES.items():
    seen, tally = set(), Counter()
    for disk in crash_states(phases, free):
        if key(disk) in seen: continue
        seen.add(key(disk)); tally[verdict(recover(disk)).split(":")[0].split(" (")[0]] += 1
    print(f"  {mode}" + chr(10) + f"      {sum(tally.values())} distinct crash states -> {dict(tally)}")

print()
print("=== 3. what fsck can and cannot repair (no journal)")
print("  LEAK and DANGLING are structural: fsck compares inodes with the bitmap and fixes the bitmap.")
print("  GARBAGE is consistent structure with wrong CONTENT: fsck cannot know the block should hold BBBBBBBB.")

print()
print("=== 4. why fsck does not scale: an inode-table scan grows with file-system size (illustrative)")
print("  ext4 defaults (/etc/mke2fs.conf, e2fsprogs 1.47): one 256-byte inode per 16 KiB below 4 TiB, per 32 KiB (\"big\") from 4 TiB, per 64 KiB (\"huge\") from 16 TiB")
def inode_ratio(size):
    return 16384 if size < 4 * 2**40 else 32768 if size < 16 * 2**40 else 65536
for tb, mbps in ((1, 150), (10, 150), (10, 1000)):
    inodes = tb * 10**12 // inode_ratio(tb * 10**12)
    table = inodes * 256
    secs = table / (mbps * 1e6)
    print(f"  {tb:2} TB: {inodes / 1e6:6.0f} M inodes, inode tables {table / 1e9:6.1f} GB; reading JUST those at {mbps:4} MB/s takes {secs:6,.0f} s = {secs / 60:5.1f} min"
          f"   (replaying 128 MiB of log: {128 * 2**20 / (mbps * 1e6):.1f} s)")
print("  reading 1 GiB sequentially at 150 MB/s takes about 7.2 s, before any journal replay writes.")
print("  a lower bound for a completely full file system: directories, extent trees and bitmaps come on top. Arithmetic, not measurement.")

print()
print("=== 5. copy-on-write: never overwrite a live block; write a new path to the changed leaf, then flip ONE root pointer")
FANOUT, LEAVES = 4, 64
depth = 0
n = LEAVES
while n > 1:
    n = -(-n // FANOUT); depth += 1                     # levels above the leaves
blocks_written = depth + 1                              # the new leaf plus a new copy of every ancestor, root included
print(f"  a tree with {LEAVES} leaves and fan-out {FANOUT} has {depth} levels above the leaves: changing one leaf writes {blocks_written} NEW blocks (the path to the root)")
print("  crash after k of those writes, BEFORE the one-word 'current root' pointer is updated:")
for k in range(blocks_written + 1):
    state = "old tree, untouched (new blocks are unreferenced garbage, reclaimed later)" if k < blocks_written else "all new blocks written, pointer still old: old tree"
    print(f"    after {k} new block(s) written: {state}")
print("  after the pointer update (a single aligned word): the new tree. Under the model's atomic root-update assumption, recovery can select a complete tree.")
print(f"  the price: {blocks_written} block writes for a 1-block change (write amplification {blocks_written}x here) and data that was contiguous is spread around.")

print()
print("=== 6. no journal, but the writes are ISSUED IN ORDER with a wait between them: crash after each prefix")
by_name = {"B": W_B, "I": W_I, "D": W_D}
for order in (("D", "B", "I"), ("D", "I", "B"), ("B", "I", "D"), ("I", "B", "D")):
    disk, row = START, []
    for k in order:
        disk = apply(disk, by_name[k])
        row.append(verdict(disk).split(":")[0].split(" (")[0])
    print(f"  order {'then '.join(names[k] + ' ' for k in order):26} after 1, 2, 3 writes: {row}")
print("  data first, then the bitmap, then the inode never shows DANGLING or GARBAGE: only a harmless LEAK that fsck can repair.")
