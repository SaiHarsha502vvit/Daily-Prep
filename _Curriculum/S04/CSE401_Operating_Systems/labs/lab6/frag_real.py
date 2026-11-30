"""Fragmentation on the real file system: two files grow alternately, with and without a flush after every write.
Needs `filefrag` (e2fsprogs, installed by default on Ubuntu). Run: python3 frag_real.py"""
import os, subprocess, tempfile


def extents(path):
    out = subprocess.run(["filefrag", path], capture_output=True, text=True).stdout
    return int(out.split(":")[1].split()[0])


for label, flush in (("append 4 KiB to A, then to B, 64 times, fsync after every write", True),
                     ("the same writes, one fsync at the end (delayed allocation)", False)):
    d = tempfile.mkdtemp(prefix="lab6_", dir="/tmp")
    fa = os.open(os.path.join(d, "A"), os.O_WRONLY | os.O_CREAT)
    fb = os.open(os.path.join(d, "B"), os.O_WRONLY | os.O_CREAT)
    for _ in range(64):
        os.write(fa, b"a" * 4096)
        if flush: os.fsync(fa)
        os.write(fb, b"b" * 4096)
        if flush: os.fsync(fb)
    os.fsync(fa); os.fsync(fb)
    print(f"{label}:\n    A has {extents(os.path.join(d, 'A'))} extent(s), B has {extents(os.path.join(d, 'B'))} extent(s) (256 KiB each)")
