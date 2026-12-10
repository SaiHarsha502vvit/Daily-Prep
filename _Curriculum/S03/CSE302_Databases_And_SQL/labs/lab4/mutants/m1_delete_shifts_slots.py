"""Lab 4 reference solution."""
import struct

from lab4_support import PAGE_SIZE, HEADER, SLOT, NoFreeFrame, SimDisk


class SlottedPage:
    def __init__(self, buf):
        self.buf = buf

    @staticmethod
    def format(buf):
        struct.pack_into("<HHI", buf, 0, 0, len(buf), 0)

    # --- raw accessors: everything is read from and written to the bytes
    def _count(self):
        return struct.unpack_from("<H", self.buf, 0)[0]

    def _free_end(self):
        return struct.unpack_from("<H", self.buf, 2)[0]

    def _set_header(self, count, free_end):
        struct.pack_into("<HH", self.buf, 0, count, free_end)

    def _slot(self, i):
        return struct.unpack_from("<HH", self.buf, HEADER + SLOT * i)

    def _set_slot(self, i, off, length):
        struct.pack_into("<HH", self.buf, HEADER + SLOT * i, off, length)

    def _live_bytes(self):
        return sum(self._slot(i)[1] for i in range(self._count()))

    def _total_free(self):
        """free bytes of the page once everything is compacted"""
        return len(self.buf) - HEADER - SLOT * self._count() - self._live_bytes()

    def free_space(self):
        return self._free_end() - (HEADER + SLOT * self._count())

    def get(self, slot):
        if not 0 <= slot < self._count():
            return None
        off, length = self._slot(slot)
        return bytes(self.buf[off:off + length]) if length else None

    def compact(self):
        count = self._count()
        records = [(i,) + self._slot(i) for i in range(count) if self._slot(i)[1]]
        copies = {i: bytes(self.buf[off:off + length]) for i, off, length in records}
        end = len(self.buf)
        for i, _, length in records:
            end -= length
            self.buf[end:end + length] = copies[i]
            self._set_slot(i, end, length)
        self._set_header(count, end)

    def insert(self, record):
        count = self._count()
        free = next((i for i in range(count) if self._slot(i)[1] == 0), None)
        need = len(record) + (SLOT if free is None else 0)
        if need > self._total_free():
            return None
        if need > self.free_space():
            self.compact()
        if free is None:
            free = count
            self._set_header(count + 1, self._free_end())
            self._set_slot(free, 0, 0)
        off = self._free_end() - len(record)
        self.buf[off:off + len(record)] = record
        self._set_slot(free, off, len(record))
        self._set_header(self._count(), off)
        return free

    def delete(self, slot):
        if not 0 <= slot < self._count() or self._slot(slot)[1] == 0:
            return False
        count = self._count()
        for i in range(slot, count - 1):
            self._set_slot(i, *self._slot(i + 1))
        self._set_slot(count - 1, 0, 0)
        self._set_header(count - 1, self._free_end())
        return True

    def update(self, slot, record):
        if not 0 <= slot < self._count():
            return False
        off, length = self._slot(slot)
        if length == 0:
            return False
        if len(record) <= length:
            self.buf[off:off + len(record)] = record
            self._set_slot(slot, off, len(record))
            return True
        if len(record) > self._total_free() + length:
            return False
        self._set_slot(slot, 0, 0)                      # the old bytes are dead from here on
        if len(record) > self.free_space():
            self.compact()
        new = self._free_end() - len(record)
        self.buf[new:new + len(record)] = record
        self._set_slot(slot, new, len(record))
        self._set_header(self._count(), new)
        return True


class _Frame:
    __slots__ = ("pid", "data", "pin", "dirty", "ref")

    def __init__(self, pid, data):
        self.pid, self.data, self.pin, self.dirty, self.ref = pid, data, 0, False, 1


class BufferPool:
    def __init__(self, disk, capacity):
        self.disk = disk
        self.capacity = capacity
        self.frames = [None] * capacity
        self.where = {}
        self.hand = 0

    def _victim(self):
        """index of a free frame, else an unpinned frame found by the clock hand (second chance); NoFreeFrame if none"""
        for i, f in enumerate(self.frames):
            if f is None:
                return i
        for _ in range(2 * self.capacity + 1):
            i = self.hand
            self.hand = (self.hand + 1) % self.capacity
            f = self.frames[i]
            if f.pin > 0:
                continue
            if f.ref:
                f.ref = 0
                continue
            return i
        raise NoFreeFrame("all %d frames are pinned" % self.capacity)

    def fetch(self, pid):
        i = self.where.get(pid)
        if i is None:
            i = self._victim()
            data = bytearray(self.disk.read_page(pid))
            old = self.frames[i]
            if old is not None:
                if old.dirty:
                    self.disk.write_page(old.pid, bytes(old.data))
                del self.where[old.pid]
            self.frames[i] = _Frame(pid, data)
            self.where[pid] = i
        f = self.frames[i]
        f.pin += 1
        f.ref = 1
        return f.data

    def unpin(self, pid, dirty=False):
        i = self.where.get(pid)
        if i is None:
            raise ValueError("page %r is not in the pool" % (pid,))
        f = self.frames[i]
        if f.pin == 0:
            raise ValueError("page %r is not pinned" % (pid,))
        f.pin -= 1
        f.dirty = f.dirty or dirty

    def flush(self, pid):
        i = self.where.get(pid)
        if i is not None and self.frames[i].dirty:
            self.disk.write_page(pid, bytes(self.frames[i].data))
            self.frames[i].dirty = False

    def flush_all(self):
        for pid in list(self.where):
            self.flush(pid)
