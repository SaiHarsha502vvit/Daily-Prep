#!/usr/bin/env python3
"""Lab 4, step 6: watch your own buffer pool under a sequential flood.   python flood.py [lab4_student.py]"""
import importlib.util
import os
import sys

sys.dont_write_bytecode = True
path = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "lab4_student.py")
sys.path.insert(0, os.path.dirname(path))
spec = importlib.util.spec_from_file_location("student", path)
student = importlib.util.module_from_spec(spec)
spec.loader.exec_module(student)
from lab4_support import SimDisk


def touch(pool, pid):
    pool.fetch(pid)
    pool.unpin(pid)


disk = SimDisk(100)
pool = student.BufferPool(disk, 4)
for _ in range(20):
    for pid in range(5):
        touch(pool, pid)
print("loop over 5 pages, 4 frames, 20 rounds:     reads = %3d of 100 accesses" % disk.reads)

disk = SimDisk(100)
pool = student.BufferPool(disk, 4)
for _ in range(20):
    for pid in range(4):
        touch(pool, pid)
print("loop over 4 pages, 4 frames, 20 rounds:     reads = %3d of  80 accesses" % disk.reads)

disk = SimDisk(100)
pool = student.BufferPool(disk, 8)
for _ in range(10):
    for pid in range(3):
        touch(pool, pid)
for pid in range(10, 50):
    touch(pool, pid)
before = disk.reads
for pid in range(3):
    touch(pool, pid)
print("3 hot pages, then a scan of 40 pages, then the hot pages again: %d of 3 had to be read again" % (disk.reads - before))
