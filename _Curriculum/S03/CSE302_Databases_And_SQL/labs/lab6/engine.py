"""A tiny disk that counts page transfers, and a memory of B frames.  Provided for Lab 6 and used by the demo of L09.  Do not edit.

The model, exactly:

* A **file** is a list of pages; a **page** holds at most `page_size` tuples (Python tuples).  Files live on the simulated disk.
* **Memory** is `memory` frames, one page each.  A page you hold (read from disk, or made with new_page()) occupies one
  frame until you give it back with release() or write().  Asking for a frame when all are taken raises OutOfMemory.
* Every read() and every write() moves one page and costs 1.  Nothing else costs anything: not comparing, not hashing,
  not sorting the tuples of pages you hold.
* The result of an operator is **handed over tuple by tuple** (a Python generator).  Handing over costs no frame and no
  page write: the consumer takes it.  Only what you put into a file with write() is written.
* The engine counts frames and pages; it cannot see a Python list you build from the tuples of a page.  Keeping tuples in
  lists that outlive release() is cheating, and the grader notices it through page transfers that are too low.

    eng = Engine(page_size=4, memory=5)
    eng.load("R", [(1, "a"), (2, "b"), ...])    # set the stage: free, not counted
    p = eng.read("R", 0)                         # 1 read, 1 frame
    eng.release(p)                               # frame free again
    out = eng.new_page(); out.append((1, "a")); eng.write("tmp", out)     # 1 write; the frame is released by write
"""
import zlib


class OutOfMemory(Exception):
    """More than `memory` pages were held at the same time."""


class Page(list):
    """The tuples of one page.  Behaves like a list; `eng.release(page)` or `eng.write(name, page)` gives its frame back."""
    __slots__ = ("live",)

    def full(self, page_size):
        return len(self) >= page_size


class Engine:
    def __init__(self, page_size, memory):
        if page_size < 1 or memory < 3:
            raise ValueError("page_size must be at least 1 and memory at least 3 frames")
        self.page_size = page_size
        self.memory = memory
        self.files = {}
        self.reads = 0
        self.writes = 0
        self.frames = 0                    # frames held right now
        self.peak = 0                      # most frames held at any time
        self._temp = 0
        self.trace = None                  # set to a list to record every transfer as text (used by the demos)

    # ---- the disk
    @property
    def transfers(self):
        return self.reads + self.writes

    def load(self, name, tuples):
        """Put tuples on disk as the file `name`, packed into full pages.  Free: this sets the stage, it is not part of any query."""
        t = list(tuples)
        self.files[name] = [t[i:i + self.page_size] for i in range(0, len(t), self.page_size)]

    def tuples(self, name):
        """All tuples of a file, for checking results.  Free."""
        return [t for page in self.files.get(name, []) for t in page]

    def num_pages(self, name):
        return len(self.files.get(name, []))

    def temp(self, prefix="tmp"):
        """A fresh file name that is not in use."""
        while True:
            self._temp += 1
            name = "%s%d" % (prefix, self._temp)
            if name not in self.files:
                return name

    def delete(self, name):
        self.files.pop(name, None)

    # ---- memory
    def _take(self):
        if self.frames >= self.memory:
            raise OutOfMemory("a frame was requested while all %d frames of memory are in use" % self.memory)
        self.frames += 1
        self.peak = max(self.peak, self.frames)

    def read(self, name, i):
        """Read page i of a file into a frame (cost 1).  The page is a copy: changing it changes nothing on disk."""
        pages = self.files.get(name)
        if pages is None or not 0 <= i < len(pages):
            raise IndexError("file %r has no page %r" % (name, i))
        self._take()
        self.reads += 1
        if self.trace is not None:
            self.trace.append("read  %s[%d]" % (name, i))
        p = Page(pages[i])
        p.live = True
        return p

    def new_page(self):
        """An empty page in a frame, to fill and then write() (cost 0 until written)."""
        self._take()
        p = Page()
        p.live = True
        return p

    def release(self, page):
        """Give the frame of a page back without writing it."""
        if not getattr(page, "live", False):
            raise ValueError("this page was already released or written")
        page.live = False
        self.frames -= 1

    def write(self, name, page):
        """Append the page to the file `name` (created if needed), cost 1; the page's frame is released."""
        if not getattr(page, "live", False):
            raise ValueError("this page was already released or written")
        if len(page) > self.page_size:
            raise ValueError("a page holds at most %d tuples, this one has %d" % (self.page_size, len(page)))
        self.files.setdefault(name, []).append(list(page))
        self.writes += 1
        if self.trace is not None:
            self.trace.append("write %s[%d]" % (name, len(self.files[name]) - 1))
        self.release(page)

    def sort_pages(self, pages, col):
        """Sort the tuples of the pages you hold by column `col`, in place across these pages (all full, the last one partly).
        Sorting what is already in memory is free."""
        allt = sorted((t for p in pages for t in p), key=lambda t: t[col])
        k = 0
        for p in pages:
            n = len(p)
            p[:] = allt[k:k + n]
            k += n

    # ---- hashing
    @staticmethod
    def h(key, level=0):
        """A hash function that gives the same answer in every run (Python's own hash() of a string changes between runs).
        A different `level` gives an independent-looking function: use level 0 for the first partitioning, 1 for the next."""
        x = zlib.crc32(("%d|%r" % (level, key)).encode("utf-8"))
        x ^= x >> 16                       # mix the bits: a bare crc32 is linear, so two levels would split alike
        x = (x * 0x85EBCA6B) & 0xFFFFFFFF
        x ^= x >> 13
        x = (x * 0xC2B2AE35) & 0xFFFFFFFF
        return x ^ (x >> 16)
