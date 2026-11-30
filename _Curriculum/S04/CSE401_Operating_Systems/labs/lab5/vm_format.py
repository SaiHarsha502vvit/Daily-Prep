"""The toy two-level page-table format used by Lab 5. Read this file; do not edit it.

Virtual address: 24 bits
    bits 23..18  index into the top-level table  (6 bits, 64 entries)
    bits 17..12  index into the second-level table (6 bits, 64 entries)
    bits 11..0   offset inside the 4096-byte page (12 bits)

Page-table entry (an ordinary Python int, one per entry):
    bit 0        P  present: 1 = the entry is valid
    bit 1        W  writable: 1 = stores allowed (checked in the second-level entry only)
    bits 12 up   frame number of the next-level table (top level) or of the data page (second level)

Physical address = (frame number << 12) | offset.
"""

PAGE_SHIFT = 12
PAGE_SIZE = 1 << PAGE_SHIFT
INDEX_BITS = 6
ENTRIES = 1 << INDEX_BITS           # 64 entries per table
VA_BITS = PAGE_SHIFT + 2 * INDEX_BITS
VA_LIMIT = 1 << VA_BITS             # 16 MiB of virtual addresses
PRESENT, WRITABLE = 0x1, 0x2


class PageFault(Exception):
    """Raised by translate() when an access cannot be completed.

    vaddr: the faulting virtual address
    level: 1 if the top-level entry was not present, 2 if the second-level entry decided
    kind:  "not_present" or "protection" (a store to a page whose W bit is 0)
    """
    def __init__(self, vaddr, level, kind):
        super().__init__(f"page fault at {vaddr:#08x}: level {level}, {kind}")
        self.vaddr, self.level, self.kind = vaddr, level, kind


class PhysMem:
    """Physical memory as far as this lab cares: frame number -> a table of 64 entries."""
    def __init__(self):
        self.tables = {}


class PageTableRoot:
    """What the CPU's page-table base register points to: memory plus the frame of the top-level table."""
    def __init__(self, mem, frame):
        self.mem, self.frame = mem, frame


def make_entry(frame, present=True, writable=True):
    return (frame << PAGE_SHIFT) | (PRESENT if present else 0) | (WRITABLE if writable else 0)


def build_tables(mappings, first_table_frame=0x100):
    """Build tables for {virtual page number: (frame, writable)} and return a PageTableRoot.

    Tables are allocated from first_table_frame upwards; the top-level table is the first one.
    """
    mem, next_frame = PhysMem(), first_table_frame
    root_frame = next_frame
    mem.tables[root_frame] = [0] * ENTRIES
    next_frame += 1
    for vpn in sorted(mappings):
        frame, writable = mappings[vpn]
        top, low = vpn >> INDEX_BITS, vpn & (ENTRIES - 1)
        if not mem.tables[root_frame][top] & PRESENT:
            mem.tables[next_frame] = [0] * ENTRIES
            mem.tables[root_frame][top] = make_entry(next_frame)
            next_frame += 1
        second = mem.tables[root_frame][top] >> PAGE_SHIFT
        mem.tables[second][low] = make_entry(frame, True, writable)
    return PageTableRoot(mem, root_frame)
