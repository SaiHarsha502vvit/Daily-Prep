"""RAID 0/1/5: capacity, fault tolerance, rotating-parity layout, XOR rebuild, and the small-write problem.
Run: python3 raid5.py"""
import os
from functools import reduce

def xor(blocks):
    return bytes(reduce(lambda a, b: a ^ b, col) for col in zip(*blocks))

print("capacity and survivability for n disks of C bytes each")
print(f"{'level':8} {'n':>2} {'usable':>8} {'any single failure':>20}   notes")
for level, n, usable, tol, note in (("RAID 0", 4, "4 C", "no", "striping only: speed, no redundancy"),
                                    ("RAID 1", 2, "1 C", "yes", "mirror: every block twice"),
                                    ("RAID 1", 4, "2 C", "yes", "two mirrored pairs: a second failure in the SAME pair loses data"),
                                    ("RAID 5", 4, "3 C", "yes", "one parity block per stripe, rotated; a second failure loses data"),
                                    ("RAID 5", 8, "7 C", "yes", "more disks: cheaper redundancy, longer rebuild")):
    print(f"{level:8} {n:>2} {usable:>8} {tol:>20}   {note}")

N = 4
print()
print(f"RAID 5 layout with {N} disks (D = data block, P = parity); the parity rotates so no disk is the bottleneck")
print("stripe " + " ".join(f"{'disk' + str(d):>5}" for d in range(N)))
for s in range(6):
    p = (N - 1 - s) % N
    cells, k = [], 0
    for d in range(N):
        if d == p: cells.append(f"{'P' + str(s):>5}")
        else: cells.append(f"{'D' + str(s * (N - 1) + k):>5}"); k += 1
    print(f"{s:>6} " + " ".join(cells))

print()
BLOCK = 8
stripe = [os.urandom(BLOCK) for _ in range(N - 1)]
parity = xor(stripe)
disks = stripe + [parity]
print("stripe data:", [b.hex() for b in stripe])
print("parity     :", parity.hex(), " = XOR of the data blocks")
for lost in range(N):
    survivors = [b for i, b in enumerate(disks) if i != lost]
    rebuilt = xor(survivors)
    print(f"disk {lost} lost -> XOR of the other {N - 1} blocks = {rebuilt.hex()}  {'matches' if rebuilt == disks[lost] else 'DIFFERENT'}")

print()
print("the small-write problem: overwrite one data block")
new = os.urandom(BLOCK)
new_parity = xor([parity, stripe[0], new])                  # P' = P xor old xor new : read 2 blocks, write 2 blocks
check = xor([new] + stripe[1:])
print(f"P xor old xor new == XOR of the new stripe: {new_parity == check}   -> 1 logical write = 2 reads + 2 writes = 4 disk I/Os")

print()
print("rebuild exposure (arithmetic on typical figures, NOT measurements)")
for tb, mbs, n in ((4, 150, 4), (16, 150, 4), (16, 150, 8)):
    hours = tb * 1e12 / (mbs * 1e6) / 3600
    bits = (n - 1) * tb * 1e12 * 8
    p_ure = 1 - (1 - 1e-14) ** bits                          # 1 unrecoverable read error per 1e14 bits: a common consumer-disk datasheet figure
    print(f"{n} disks of {tb:2} TB at {mbs} MB/s: rebuild at least {hours:5.1f} h, reads {bits / 8e12:5.1f} TB from the survivors; P(at least one unreadable sector) = {p_ure * 100:5.1f}% at 1 per 1e14 bits")
