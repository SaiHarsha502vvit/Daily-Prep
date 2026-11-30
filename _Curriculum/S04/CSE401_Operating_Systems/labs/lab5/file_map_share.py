"""Shared vs private file mappings across fork: who sees whose writes."""
import mmap, os, tempfile, time
from memlib import rollup

SIZE = 8 * 1024 * 1024
f = tempfile.TemporaryFile(); f.truncate(SIZE); f.write(b"original"); f.flush()
shared = mmap.mmap(f.fileno(), SIZE, flags=mmap.MAP_SHARED)
private = mmap.mmap(f.fileno(), SIZE, flags=mmap.MAP_PRIVATE)
for off in range(0, SIZE, 4096):
    shared[off]; private[off]                              # fault every page of both mappings in
pid = os.fork()
if pid == 0:
    shared[0:5] = b"SHARE"                                 # child writes through the shared mapping, offset 0
    private[4096:4101] = b"PRIVA"                          # and through the private mapping, offset 4096
    os._exit(0)
os.waitpid(pid, 0)
f.seek(4096)
print("parent, MAP_SHARED  [0:8]      :", bytes(shared[0:8]), "<- the child's write is visible")
print("parent, MAP_PRIVATE [4096:4101]:", bytes(private[4096:4101]), "<- the child's write is NOT visible")
print("the file itself      [4096:4101]:", f.read(5))
