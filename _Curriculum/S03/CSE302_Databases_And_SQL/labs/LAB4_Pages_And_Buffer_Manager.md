> **Navigation**: [← B3-DB syllabus](../README.md) · Week 7 · Lecture: [L07 Storage](../lectures/L07_Storage_Pages_Rows_And_The_Buffer_Manager.md) · Exercises: [Sheet 3](../exercises/SHEET3_Storage_And_Indexes.md)

# Lab 4 — A Slotted Page and a Buffer Pool

| | |
| --- | --- |
| **Goal** | Read a real PostgreSQL page, predict what a sequential flood does to LRU and clock, then build the two structures of L07 yourself: a **slotted page** in a 4,096-byte `bytearray` and a **buffer pool** over a simulated disk that counts reads and writes. |
| **Outcomes tested** | B3-DB outcome 6 (explain how rows lie on pages and how the buffer manager works, and compute the page reads of an operation): the page layout, stable slot numbers, compaction, pin counts, the dirty flag, write-back, replacement, and the failure modes |
| **Time** | about 6 hours |
| **Environment** | Python 3.10 or newer. The graded part needs no database. Steps 1 and 2 use the course's private PostgreSQL server (`python ../pgcourse.py start`; see the syllabus) |
| **Files** | Everything is in [`lab4/`](lab4/). Lecture demo: [`demo_l07.py`](lab4/demo_l07.py). Provided: [`lab4_support.py`](lab4/lab4_support.py) (the simulated disk, the constants, the exception), [`flood.py`](lab4/flood.py). You write: [`lab4_student.py`](lab4/lab4_student.py). Grader: [`check_lab4.py`](lab4/check_lab4.py); wrong solutions: [`mutants/`](lab4/mutants/) |
| **Graded by** | `python check_lab4.py lab4_student.py` must print `RESULT: ALL PASS` (exit code 0). `--only A` or `--only B` runs one part |
| **Verified on** | Windows 11 Home (10.0.26200), PostgreSQL 17.4, Python 3.13.14 (Git Bash). Every count below depends only on the code and on fixed seeds, so your numbers must match exactly unless the text says otherwise. |

## Setup

Work on a copy, so that the repository stays clean (from this course's folder):

```bash
cp -r labs ~/db-labs && cd ~/db-labs/lab4
python --version            # expected: 3.10 or newer (python3 on Linux or macOS)
python ../pgcourse.py start # the private server of the course; needed for steps 1 and 2
```

## Step 1 — Read a real page

```bash
python demo_l07.py page
```

**Expected output:**

```text
-- page header of block 0 (lower = end of the line-pointer array, upper = start of the row area)
lower | upper | special | pagesize
------+-------+---------+---------
   44 |  7992 |    8192 |     8192
-- line pointers and tuple headers
lp | lp_off | lp_len | t_ctid | t_hoff |                     t_data
---+--------+--------+--------+--------+---------------------------
 1 |   8152 |     36 |  (0,1) |     24 | \x010000000b726f7731000100
 2 |   8112 |     36 |  (0,2) |     24 | \x020000000b726f7732000200
 3 |   8072 |     36 |  (0,3) |     24 | \x030000000b726f7733000300
 4 |   8032 |     36 |  (0,4) |     24 | \x040000000b726f7734000400
 5 |   7992 |     36 |  (0,5) |     24 | \x050000000b726f7735000500
-- the same row addressed by its physical address, one page read
Tid Scan on t (actual rows=1 loops=1)
  TID Cond: (ctid = '(0,3)'::tid)
  Buffers: shared hit=1
```

**Check.** On paper, derive `lower` = 44 and `upper` = 7,992 from the header size (24), the number of slots (5 × 4) and the row space (5 × 40, each row of 36 bytes rounded up to a multiple of 8). If you cannot, reread L07 §7 before going on: Part A uses the same arithmetic, with a simpler layout.

## Step 2 — Predict, then run: a loop one page too long

A pool has 100 frames. A program reads pages 0, 1, ..., 100 (101 pages) in order and starts over, 20 rounds in all. **Predict** the number of hits of an LRU pool and of a clock pool, and of a pool that evicts the *most* recently used page. Write the three numbers down. Then run:

```bash
python demo_l07.py lru
```

**Expected output:**

```text
SIMULATION (Python, seed 11): pool of 100 frames; hits out of the trace length
                                                                     trace | length | LRU hits | clock hits | MRU hits
---------------------------------------------------------------------------+--------+----------+------------+---------
                                   A: 80 hot pages, random, 5,000 accesses |   5000 |     4920 |       4920 |     4920
                                         B: loop over 101 pages, 20 rounds |   2020 |        0 |          0 |     1900
                                         C: loop over 100 pages, 20 rounds |   2000 |     1900 |       1900 |     1900
D: hot set (80 pages) then a scan of 300 cold pages then the hot set again |   4300 |     3840 |       3840 |     3920
  LRU with a ring for the scan: hits on the hot set after the scan = 2000 of 2000
  lru: hits on the hot set after the scan = 1920 of 2000
  clock: hits on the hot set after the scan = 1920 of 2000
```

**Check.** Row B is your prediction: 0, 0 and 1,900. If you guessed that LRU would keep "most of the loop", find the page that LRU evicts when it reads page 100 and say what the program reads next. The last three lines are the cure that Step 6 lets you measure on your own pool.

## Step 3 — A slotted page on paper

The page layout of Part A is fixed (the grader parses the raw bytes), so you can trace it by hand. Use a page of **64 bytes**: the header is 8 bytes (`slot_count` and `free_end`, 2 bytes each, little endian, then 4 zero bytes), the slot array starts at byte 8 with 4 bytes per slot (`offset`, `length`, 2 bytes each), a new record is placed directly below `free_end`, and `free_end` starts at 64. Apply, in order:

```text
insert 10 bytes "A"   insert 6 bytes "B"   insert 12 bytes "C"   delete slot 1
insert 5 bytes "D"    update slot 0 to 14 bytes "E"             free_space()
```

For each step write the slot number returned, the `free_end`, and the slot array. **Predict** the final slot array and the answer of `free_space()`; the update has to find room, and it is the interesting step.

**Check** (after Part A works, run this in `lab4/`; before that, compare with a classmate or your notes):

```python
from lab4_student import SlottedPage
buf = bytearray(64); SlottedPage.format(buf); p = SlottedPage(buf)
print(p.insert(b"A"*10), p.insert(b"B"*6), p.insert(b"C"*12), p.delete(1), p.insert(b"D"*5), p.update(0, b"E"*14), p.free_space())
```

```text
0 1 2 True 1 True 13
```

The slot numbers are 0, 1, 2; the delete frees slot 1; the next insert reuses it. The last update does not fit between the slot array and `free_end` (11 free bytes, 14 needed), but it fits once the page is compacted (the dead 10 bytes of the old record and the dead 6 of the deleted one), so the page compacts itself and then stores the record at offset 33. The final slot array is `(33, 14) (59, 5) (47, 12)`, and `free_end` is 33.

## Step 4 — Part A: the slotted page (graded)

Implement the five methods of `SlottedPage` in `lab4_student.py`. Their comments are the specification; the rules the grader enforces are:

- **All state lives in the bytes.** The grader creates a new `SlottedPage(buf)` for every call. A cache in the object, or in a global, is a bug.
- **Layout.** Header: `slot_count` (u16), `free_end` (u16), 4 zero bytes. Slot *i* at `8 + 4i`: `offset` (u16), `length` (u16); a free slot is `(0, 0)`. Records lie in `[free_end, len(buf))` and never overlap each other or the slot array.
- **Slot numbers never change** while a record lives; `delete` frees the slot; `insert` takes the lowest free slot, else appends a slot.
- **`insert(record)`** returns the slot or `None`. It needs `len(record)` bytes plus 4 for a new slot. If the free bytes of the page are enough in total but scattered, the page compacts itself first.
- **`update(slot, record)`**: shorter or equal: in place, same offset; longer: relocate within the page (compact if needed). When it cannot fit, return `False` and leave the old record readable.
- **`compact()`**: all live records back to back at the end of the page; slot numbers and contents unchanged.

Run the grader on the starter first; every check must fail:

```bash
python check_lab4.py lab4_student.py --only A
```

When your code is done, all of `A1`–`A8` must print `[PASS]`.

## Step 5 — Part B: the buffer pool (graded)

Implement `BufferPool` in `lab4_student.py` over the provided `SimDisk`:

- `fetch(pid)` returns the frame's `bytearray` (a private copy of the page) and adds 1 to the pin count. It reads the disk only if the page is not in the pool. A full pool evicts an **unpinned** frame; if there is none, it raises `NoFreeFrame` and changes nothing.
- `unpin(pid, dirty)` subtracts 1; `dirty=True` marks the page; a dirty mark is **never cleared by a later clean unpin**. Raise `ValueError` for a page that is not in the pool or has pin count 0.
- A dirty victim is written to disk before its frame is reused; a clean victim is dropped. Nothing else writes: **not** `unpin`, not clean pages.
- `flush(pid)` writes the page if it is dirty; `flush_all()` does so for the whole pool. A pinned page may be flushed.
- The replacement policy is yours (clock or LRU). The grader does not name a victim; it checks the *consequences*: hits on a loop that fits, a hit rate on a skewed workload close to exact LRU, and the failure modes.

```bash
python check_lab4.py lab4_student.py --only B
```

## Step 6 — Flood your own pool

When Part B passes, run the provided script. First **predict** its three lines, using what you know about your replacement policy and Step 2:

```bash
python flood.py lab4_student.py
```

**Expected output** (the same for clock and for LRU):

```text
loop over 5 pages, 4 frames, 20 rounds:     reads = 100 of 100 accesses
loop over 4 pages, 4 frames, 20 rounds:     reads =   4 of  80 accesses
3 hot pages, then a scan of 40 pages, then the hot pages again: 3 of 3 had to be read again
```

**Check.** The first line is Step 2's row B at a small scale (a loop one page longer than the pool: every access misses), the second shows that a loop that fits is free after the first round, and the third is the flood of L07 §22: all three hot pages were evicted by a scan that needed them for nothing. Optional, not graded: give `fetch` a parameter `scan=False`, make scan fetches use a private ring of 2 frames that is not part of the main pool (as PostgreSQL does), pass `scan=True` in the scan loop of `flood.py`, and make the last line print `0 of 3`. This is the reason a database does not run its table scans through the plain policy you have just written.

## The graded task, all together

```bash
python check_lab4.py lab4_student.py
```

First run, on the empty starter, every check must fail:

```text
[FAIL] A1 format and an empty page: SlottedPage.format is not written yet
[FAIL] A2 raw layout of three inserts: SlottedPage.format is not written yet
[FAIL] A3 slot numbers are stable, free slots are reused: SlottedPage.format is not written yet
[FAIL] A4 update in place and by relocation: SlottedPage.format is not written yet
[FAIL] A5 a full page, then insert into a fragmented page: SlottedPage.format is not written yet
[FAIL] A6 a refused update keeps the old record: SlottedPage.format is not written yet
[FAIL] A7 compact, and all state lives in the bytes: SlottedPage.format is not written yet
[FAIL] A8 random operations against a model, layout parsed independently: SlottedPage.format is not written yet
[FAIL] B1 reads, lazy write-back, flush_all: BufferPool.fetch is not written yet
[FAIL] B2 hits: no read for a resident page: BufferPool.fetch is not written yet
[FAIL] B3 write-back exactness: one write per eviction of a dirty page: BufferPool.fetch is not written yet
[FAIL] B4 the dirty flag is never lost: BufferPool.fetch is not written yet
[FAIL] B5 flush and flush_all: BufferPool.fetch is not written yet
[FAIL] B6 a pinned page is never evicted: BufferPool.fetch is not written yet
[FAIL] B7 pin counts nest: BufferPool.fetch is not written yet
[FAIL] B8 every frame pinned: NoFreeFrame: BufferPool.fetch is not written yet
[FAIL] B9 unpin errors: unpin of a page that was never fetched raised NotImplementedError, expected ValueError
[FAIL] B10 random fetch/unpin/flush sequences, disk contents at the end: BufferPool.fetch is not written yet
[FAIL] B11 the replacement policy keeps hot pages: BufferPool.fetch is not written yet
RESULT: SOME FAILED
```

When your code is finished, the same command must print (the details of your lines may differ in wording only where noted):

```text
[PASS] A1 format and an empty page: empty page: slot_count 0, free_end 4096, free_space 4088
[PASS] A2 raw layout of three inserts: three records: slots (4091,5) (4080,11) (4050,30), free_end 4050, free_space 4026
[PASS] A3 slot numbers are stable, free slots are reused: slot 1 deleted, others unchanged, then reused by the next insert
[PASS] A4 update in place and by relocation: shrink in place (same offset), grow by relocation, invalid slots refused
[PASS] A5 a full page, then insert into a fragmented page: 43 records of 90 bytes fill the page; after deleting 22 of them a 200-byte record fits after compaction
[PASS] A6 a refused update keeps the old record: a refused update leaves the old record intact; a later fitting update works
[PASS] A7 compact, and all state lives in the bytes: records packed to free_end 3183; slot numbers and contents unchanged; compact twice = once
[PASS] A8 random operations against a model, layout parsed independently: 60 random sequences of 250 operations (15000 states) checked against the model, bytes parsed independently
[PASS] B1 reads, lazy write-back, flush_all: 3 reads, no write until eviction, 1 write on eviction, 3 after flush_all
[PASS] B2 hits: no read for a resident page: a loop over 4 pages costs 4 reads in total; 6 new pages cost 6 more; no writes for clean pages
[PASS] B3 write-back exactness: one write per eviction of a dirty page: 100 changes -> 0 writes while resident, 1 write at eviction, 0 for clean victims
[PASS] B4 the dirty flag is never lost: unpin(dirty=True) followed by unpin(dirty=False) still writes the page back
[PASS] B5 flush and flush_all: flush writes a dirty page once, ignores clean pages and pages not in the pool; 3 writes in total
[PASS] B6 a pinned page is never evicted: a pinned page survives 24 fetches of other pages with only 2 free frames; pin counts nest
[PASS] B7 pin counts nest: two fetches and one unpin leave the page pinned
[PASS] B8 every frame pinned: NoFreeFrame: NoFreeFrame when every frame is pinned; nothing changed; recovers after unpin
[PASS] B9 unpin errors: unpin of an unknown page or of a page with pin count 0 raises ValueError
[PASS] B10 random fetch/unpin/flush sequences, disk contents at the end: 40 random sequences of 300 operations against pin and dirty bookkeeping; the disk matches at the end (12000 steps)
[PASS] B11 the replacement policy keeps hot pages: 1034 reads on a skewed workload of 3,000 accesses (exact LRU: 896)
RESULT: ALL PASS
```

## How the grader decides what is correct

- **Part A parses the bytes itself.** After every operation it reads the page with its own parser and checks every invariant: header fields, slot array, records inside `[free_end, 4096)`, no overlaps, free slots equal to `(0, 0)`. It compares the records with a **model** that applies the same rules in a Python dictionary and predicts the exact return value of each call (the slot, `None` or `False`). The model also decides whether an insert or an update fits, so a page that refuses too early or too late fails.
- **Random operation sequences** (60 seeds of 250 operations, with records of 1 to 900 bytes) catch interactions between delete, reuse, update and compaction that fixed examples miss.
- **Part B keeps its own books.** A wrapper around the disk records every write; the grader tracks each page's pin count and dirty mark from your calls. It fails the pool if it writes a page that was not marked dirty since its last write, if `flush_all` leaves a change off the disk, if `fetch` returns different bytes than the last write, if a pinned page is evicted (the frame would hold other bytes), or if `NoFreeFrame` is raised although a frame is free, or not raised although none is.
- **Policy-independent.** A loop over as many pages as the pool has frames must cost exactly one read per page. On a skewed workload (80 % of accesses to 6 pages, pool of 8) the pool may read at most 25 % more pages than exact LRU. Beyond that the grader does not look inside your pool.
- **Time limit.** Every check runs in its own process; a check that does not answer within 60 seconds fails.

## How the grader was tested

It was run on the empty starter (every check fails, output above), on the reference solution below (all pass, output above), and on seventeen plausible mistakes kept in [`mutants/`](lab4/mutants/). Each is the reference with one change, and each must fail:

| Mutant | The mistake | First FAIL line |
| --- | --- | --- |
| `m1_delete_shifts_slots.py` | delete closes the gap in the slot array (slot numbers shift) | `A3 slot numbers are stable, free slots are reused: delete(1) a second time did not return False` |
| `m2_insert_no_compaction.py` | insert refuses a record that fits only after compaction | `A5 a full page, then insert into a fragmented page: after deleting every second record, a record of 200 bytes should fit once the page compacts itself; insert returned None` |
| `m3_update_frees_before_checking.py` | update frees the old record before checking that the new one fits | `A6 a refused update keeps the old record: after the refused update: slot 5 holds nothing in the bytes, expected 90 bytes` |
| `m4_update_always_in_place.py` | update writes a longer record in place, over its neighbour | `A4 update in place and by relocation: relocation disturbed a neighbour` |
| `m5_free_slots_kept_outside_the_page.py` | the list of free slots is kept in a Python global, not in the bytes | `A8 random operations against a model, layout parsed independently: seed 0 step 30: insert of 30 bytes returned 6, expected 4` |
| `m6_compact_forgets_free_end.py` | compact moves the records but leaves free_end unchanged | `A5 a full page, then insert into a fragmented page: header: slot_count=43 free_end=26 overlap or leave the page` |
| `m7_slots_never_reused.py` | insert always appends a new slot | `A3 slot numbers are stable, free slots are reused: the next insert returned slot 4, expected 1 (the lowest free slot is reused)` |
| `m8_insert_forgets_slot_cost.py` | insert does not count the 4-byte slot in the space needed | `A8 random operations against a model, layout parsed independently: seed 4 step 243: insert of 100 bytes returned 50, expected None` |
| `p1_write_through.py` | unpin(dirty=True) writes the page at once | `B1 reads, lazy write-back, flush_all: page 0 was written to disk although it was not dirty (nobody unpinned it dirty since its last write)` |
| `p2_evict_always_writes.py` | a victim is written even when it is clean | `B2 hits: no read for a resident page: page 0 was written to disk although it was not dirty (nobody unpinned it dirty since its last write)` |
| `p3_clean_unpin_clears_dirty.py` | unpin(dirty=False) overwrites the dirty flag | `B4 the dirty flag is never lost: page 0 was unpinned dirty and then clean; its change never reached the disk (the dirty flag was lost)` |
| `p4_evicts_pinned_pages.py` | the clock ignores pin counts | `B6 a pinned page is never evicted: fetch(0) returned b'\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00', expected b'****************'` |
| `p5_full_pool_raises_runtime_error.py` | a full pool raises RuntimeError instead of NoFreeFrame | `B8 every frame pinned: NoFreeFrame: fetch with all frames pinned raised RuntimeError, expected NoFreeFrame` |
| `p6_double_unpin_allowed.py` | unpin of a page with pin count 0 is silently accepted | `B9 unpin errors: a second unpin(0, dirty=False) of a page with pin count 0 did not raise ValueError` |
| `p7_hit_does_not_pin.py` | a hit does not raise the pin count | `B6 a pinned page is never evicted: ValueError: page 0 is not pinned` |
| `p8_evicts_most_recently_used.py` | the victim is the most recently used frame (MRU) | `B3 write-back exactness: one write per eviction of a dirty page: evicting a page modified 100 times made 0 writes, expected exactly 1` |
| `p9_flush_writes_clean_pages.py` | flush writes a page even when it is clean | `B1 reads, lazy write-back, flush_all: page 3 was written to disk although it was not dirty (nobody unpinned it dirty since its last write)` |

One candidate was dropped while the grader was being written: a pool that always evicts the lowest-numbered unpinned frame passed the hit-rate check, because on a skewed workload it accidentally protects the pages sitting in the higher frames. It is a poor policy that happens to suit that workload, so it is not kept as a mutant; the most-recently-used mutant `p8` is the replacement.

## Reference solution

Read this only after your own attempt passes or after you have spent the lab time on it.

<details><summary>Reference solution and why it is correct</summary>

```python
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
        self._set_slot(slot, 0, 0)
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
```

**Why it is correct.** `SlottedPage` keeps nothing but the bytes: every method reads the header and the slots it needs with `struct`. `insert` computes the total free bytes of the page (`len - 8 - 4 * slots - live bytes`) independently of where the free bytes are, so a record fits exactly when the model says it does; if the gap between slot array and `free_end` is too small it calls `compact`, which rewrites the live records back to back and updates every slot. `update` handles the three cases (in place, relocation, refused) in that order; it checks the fit *before* it frees the old record, so a refusal leaves the page unchanged. `BufferPool` finds a victim by free frame first, then by the clock hand, which skips pinned frames, gives a second chance to frames whose reference bit is set, and gives up after two sweeps with `NoFreeFrame`. A victim is written only if its dirty flag is set; `unpin` ORs the flag in, never assigns it.

</details>

## Questions for your notes

1. In Step 3 the update needed a compaction. Which two dead byte ranges did it reclaim, and why could the page not simply have written the new record into the 11 free bytes?
2. Why does `delete` not need to touch the record bytes, and why must `insert` still be able to reuse the slot number?
3. The pool must raise `NoFreeFrame` when all frames are pinned. What would a caller do with that error, and what is the danger of a caller that holds a pin while it waits for another page?
4. Your pool writes a dirty page only at eviction or flush. State the crash-safety problem this creates and which part of the system (L13) removes it.
5. For the skewed workload of check `B11`, would a pool of the same size with a policy of *random* replacement pass the 25 % limit? Test it.

## Clean-up

```bash
python ~/db-labs/pgcourse.py stop    # stop the private server
rm -rf ~/db-labs                     # the copy; nothing in the repository was changed
```
