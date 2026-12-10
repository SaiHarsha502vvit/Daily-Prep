"""Provided classes for Lab 4. Do not edit: the grader uses its own copy of the rules described here."""

PAGE_SIZE = 4096        # bytes of one slotted page (Part A)
HEADER = 8              # page header: u16 slot_count, u16 free_end, u32 zero (little endian)
SLOT = 4                # one slot: u16 offset, u16 length (little endian); a free slot is (0, 0)


class NoFreeFrame(Exception):
    """fetch() needs a frame but every frame is pinned."""


class SimDisk:
    """A simulated disk of `num_pages` pages of `page_size` bytes that counts every page read and write."""

    def __init__(self, num_pages, page_size=16):
        self.num_pages = num_pages
        self.page_size = page_size
        self._pages = [bytes(page_size) for _ in range(num_pages)]
        self.reads = 0
        self.writes = 0

    def read_page(self, pid):
        """Return a copy of page `pid` (bytes) and count one read."""
        if not 0 <= pid < self.num_pages:
            raise IndexError("no page %r" % (pid,))
        self.reads += 1
        return self._pages[pid]

    def write_page(self, pid, data):
        """Store a copy of `data` (exactly page_size bytes) as page `pid` and count one write."""
        if not 0 <= pid < self.num_pages:
            raise IndexError("no page %r" % (pid,))
        if len(data) != self.page_size:
            raise ValueError("a page has %d bytes, got %d" % (self.page_size, len(data)))
        self.writes += 1
        self._pages[pid] = bytes(data)
