"""Lab 4: a slotted page and a buffer pool. Read LAB4_Pages_And_Buffer_Manager.md, then fill in the methods.

Check your work with:  python check_lab4.py lab4_student.py
"""
import struct

from lab4_support import PAGE_SIZE, HEADER, SLOT, NoFreeFrame, SimDisk


class SlottedPage:
    """A slotted page inside a bytearray of 4,096 bytes. ALL state lives in the bytes; the object may be thrown away
    and recreated with SlottedPage(buf) at any moment.

    Layout (little endian):
      bytes 0-1  slot_count   number of slots ever created (slots are never removed, so slot numbers are stable)
      bytes 2-3  free_end     offset where the record area starts; every record lies in [free_end, 4096)
      bytes 4-7  zero
      byte 8 on  slot array: slot i occupies bytes 8 + 4*i ... 8 + 4*i + 3 = (offset u16, length u16)
                 a free slot is (0, 0); a live record has length >= 1 and offset >= free_end
    A new record is placed immediately below free_end (offset = free_end - length). Records are never moved except by compact().
    """

    def __init__(self, buf):
        self.buf = buf

    @staticmethod
    def format(buf):
        """Write an empty page: slot_count 0, free_end = len(buf) (4096 for the grader; use len(buf) so that the 64-byte page
        of step 3 works too), the rest of the header zero."""
        raise NotImplementedError("SlottedPage.format is not written yet")

    def free_space(self):
        """Contiguous bytes between the end of the slot array and free_end: free_end - (8 + 4 * slot_count)."""
        raise NotImplementedError("SlottedPage.free_space is not written yet")

    def insert(self, record):
        """Store `record` (bytes, 1..4000 bytes) and return its slot number, or None if it does not fit.
        Slot choice: the lowest-numbered free slot, or a new slot at the end (which also costs 4 bytes of slot array).
        If the record fits only after compaction (the free bytes are scattered), compact first, then insert.
        It does not fit when len(record) (+ 4 for a new slot) exceeds the total free bytes of the page."""
        raise NotImplementedError("SlottedPage.insert is not written yet")

    def get(self, slot):
        """The record in `slot` as bytes, or None if the slot does not exist or is free."""
        raise NotImplementedError("SlottedPage.get is not written yet")

    def delete(self, slot):
        """Free the slot (set it to (0, 0)); the record bytes may stay where they are. True if a live record was deleted."""
        raise NotImplementedError("SlottedPage.delete is not written yet")

    def update(self, slot, record):
        """Replace the record in `slot`; the slot number never changes. Return True on success, False (page unchanged,
        the old record still readable) if the slot is not live or the new record cannot fit.
        If len(record) <= the old length: overwrite in place (same offset, new length).
        Otherwise relocate inside the page (compacting if needed); it fits when len(record) <= total free bytes + old length."""
        raise NotImplementedError("SlottedPage.update is not written yet")

    def compact(self):
        """Move all live records to the end of the page, back to back, so that free_end = 4096 - sum of live lengths.
        Slot numbers and record contents do not change."""
        raise NotImplementedError("SlottedPage.compact is not written yet")


class BufferPool:
    """A buffer pool of `capacity` frames over a SimDisk (see lab4_support.py).

    fetch(pid)        -> the frame's bytearray (a private copy of the page); pin count +1. Reads the disk only if the page is
                         not already in the pool. If the pool is full, evict an UNPINNED frame chosen by the clock algorithm
                         (or LRU); a dirty victim is written to disk first, a clean victim is simply dropped.
                         If every frame is pinned, raise NoFreeFrame and change nothing.
    unpin(pid, dirty) -> pin count -1; if dirty is True the page must be written back before its frame is reused. A dirty flag
                         is never cleared by a later clean unpin. Raise ValueError if the page is not in the pool or its pin
                         count is already 0.
    flush(pid)        -> write the page if it is in the pool and dirty (then it is clean); otherwise do nothing. A pinned page
                         may be flushed.
    flush_all()       -> flush every page in the pool.
    The disk must see a write only when a dirty page is evicted or flushed: not on unpin, not for clean pages.
    """

    def __init__(self, disk, capacity):
        self.disk = disk
        self.capacity = capacity

    def fetch(self, pid):
        raise NotImplementedError("BufferPool.fetch is not written yet")

    def unpin(self, pid, dirty=False):
        raise NotImplementedError("BufferPool.unpin is not written yet")

    def flush(self, pid):
        raise NotImplementedError("BufferPool.flush is not written yet")

    def flush_all(self):
        raise NotImplementedError("BufferPool.flush_all is not written yet")
