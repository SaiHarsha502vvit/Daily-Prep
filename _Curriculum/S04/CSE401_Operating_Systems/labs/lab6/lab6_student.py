"""Lab 6 starter: three small pieces of storage code. Implement all three, then run:
    python3 check_lab6.py lab6_student.py
Use only the Python standard library (os, stat).  Hints are in the lab page."""
import os, stat


def atomic_write(path, data):
    """Replace the file at `path` with `data` (bytes) so that, even if the machine crashes at any moment,
    the file holds either the complete old content or the complete new content, and a reader that opens
    the file concurrently never sees a partial file.  When the call returns, the new content (and the
    fact that it replaced the old) must be durable.  Leave no temporary file behind, also on failure."""
    raise NotImplementedError


def find_deleted_open_files():
    """Scan /proc/*/fd and return a list of (pid, fd, path, size) for every REGULAR file that has been
    deleted (no name left: link count 0) but is still held open by some process.  `path` is the name the
    file had, WITHOUT the ' (deleted)' suffix; `size` is its size in bytes.  Processes you may not inspect,
    and processes that exit while you scan, must be skipped silently, not raise."""
    raise NotImplementedError


def raid5_rebuild(blocks):
    """`blocks` is a list of equal-length bytes objects (the data and parity blocks of ONE RAID 5 stripe)
    with exactly ONE entry replaced by None (the failed disk).  Return the bytes of the missing block.
    Raise ValueError if the number of missing blocks is not exactly one, or the lengths differ."""
    raise NotImplementedError
