"""Lab 5 starter. Implement both functions; run: python3 check_lab5.py lab5_student.py"""
from vm_format import PageFault, PAGE_SHIFT, INDEX_BITS, ENTRIES, VA_LIMIT, PRESENT, WRITABLE


def translate(vaddr, page_table_root, write=False):
    """Task A. Walk the two-level page table described in vm_format.py and return the physical address.

    - page_table_root.mem.tables[frame] is the list of 64 entries of the table stored in that frame;
      page_table_root.frame is the frame of the top-level table.
    - Raise ValueError if vaddr is not in range(0, VA_LIMIT).
    - Raise PageFault(vaddr, 1, "not_present") if the top-level entry is not present,
      PageFault(vaddr, 2, "not_present") if the second-level entry is not present.
    - If write is True and the second-level entry's W bit is 0, raise PageFault(vaddr, 2, "protection").
    """
    raise NotImplementedError


def count_faults(refs, frames, policy):
    """Task B. Simulate demand paging with `frames` physical frames and the given replacement policy.

    refs:   list of page numbers, in the order the program touches them
    frames: number of physical frames (>= 1); all frames start empty
    policy: "FIFO" (evict the page that has been resident longest) or "LRU" (evict the page used least recently)
    Return the number of page faults (a reference to a page that is not resident is a fault,
    including the first touch of every page). Raise ValueError for any other policy.
    """
    raise NotImplementedError
