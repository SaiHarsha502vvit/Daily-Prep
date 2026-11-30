"""A major fault: evict a file's pages from the page cache, map it, touch it. Uses only posix_fadvise (no root)."""
import mmap, os, tempfile
from memlib import faults, PAGE

SIZE = 32 * 1024 * 1024
fd, path = tempfile.mkstemp(dir=os.environ.get("LAB_DIR", "/tmp"))
os.write(fd, os.urandom(SIZE)); os.fsync(fd)
os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)            # drop the clean cached pages
m = mmap.mmap(fd, SIZE, flags=mmap.MAP_SHARED, prot=mmap.PROT_READ)
mn0, mj0 = faults()
for off in range(0, SIZE, PAGE):
    m[off]
mn1, mj1 = faults()
print(f"first pass, cache dropped: minor +{mn1 - mn0}, major +{mj1 - mj0}  (of {SIZE // PAGE} pages)")
mn0, mj0 = faults()
m2 = mmap.mmap(fd, SIZE, flags=mmap.MAP_SHARED, prot=mmap.PROT_READ)    # a second mapping of the now-cached file
for off in range(0, SIZE, PAGE):
    m2[off]
mn1, mj1 = faults()
print(f"second mapping, cache warm: minor +{mn1 - mn0}, major +{mj1 - mj0}")
os.close(fd); os.unlink(path)
