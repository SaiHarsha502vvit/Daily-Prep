#!/usr/bin/env python3
"""Grader for Lab 4: python check_lab4.py lab4_student.py

Each check runs in its own Python process with a time limit, so an endless loop or a crash in your code is one FAIL line,
never a traceback. One [PASS]/[FAIL] line per check, then RESULT: ALL PASS or RESULT: SOME FAILED (exit code 0 or 1).
"""
import importlib.util
import os
import random
import struct
import subprocess
import sys

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TIMEOUT = 60
PAGE, HEADER, SLOT = 4096, 8, 4


class Fail(Exception):
    pass


def need(cond, msg):
    if not cond:
        raise Fail(msg)


def load(path):
    path = os.path.abspath(path)
    sys.path.insert(0, os.path.dirname(path))
    sys.path.insert(1, HERE)
    spec = importlib.util.spec_from_file_location("student_module", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ---------------------------------------------------------------- Part A: the slotted page

def parse(buf):
    """Independent reader of the page layout. Returns {slot: bytes} after validating every invariant of the layout."""
    count, free_end, zero = struct.unpack_from("<HHI", buf, 0)
    need(len(buf) == PAGE, "the page buffer changed its length to %d" % len(buf))
    need(HEADER + SLOT * count <= free_end <= PAGE, "header: slot_count=%d free_end=%d overlap or leave the page" % (count, free_end))
    live, spans = {}, []
    for i in range(count):
        off, length = struct.unpack_from("<HH", buf, HEADER + SLOT * i)
        if length == 0:
            need(off == 0, "slot %d is free but its offset is %d, not 0" % (i, off))
            continue
        need(free_end <= off and off + length <= PAGE, "slot %d: record [%d, %d) lies outside the record area [%d, %d)" % (i, off, off + length, free_end, PAGE))
        live[i] = bytes(buf[off:off + length])
        spans.append((off, off + length, i))
    spans.sort()
    for (a0, a1, i), (b0, b1, j) in zip(spans, spans[1:]):
        need(a1 <= b0, "records of slots %d and %d overlap" % (i, j))
    return live, count, free_end


class Model:
    """What a correct page must do, computed from the rules in the lab text."""

    def __init__(self):
        self.recs = {}      # slot -> bytes
        self.count = 0

    def total_free(self, extra_slot=0):
        return PAGE - HEADER - SLOT * (self.count + extra_slot) - sum(len(r) for r in self.recs.values())

    def free_slot(self):
        return next((i for i in range(self.count) if i not in self.recs), None)

    def insert(self, rec):
        f = self.free_slot()
        if len(rec) + (SLOT if f is None else 0) > self.total_free():
            return None
        if f is None:
            f = self.count
            self.count += 1
        self.recs[f] = rec
        return f

    def update(self, slot, rec):
        if slot not in self.recs:
            return False
        if len(rec) > len(self.recs[slot]) and len(rec) > self.total_free() + len(self.recs[slot]):
            return False
        self.recs[slot] = rec
        return True

    def delete(self, slot):
        return self.recs.pop(slot, None) is not None


def consistent(S, buf, model, where):
    live, count, free_end = parse(buf)
    need(count == model.count, "%s: slot_count is %d, expected %d" % (where, count, model.count))
    for i in sorted(set(live) | set(model.recs)):
        need(live.get(i) == model.recs.get(i), "%s: slot %d holds %s in the bytes, expected %s" % (where, i, "nothing" if i not in live else "%d bytes" % len(live[i]), "nothing" if i not in model.recs else "%d bytes" % len(model.recs[i])))
    fs = S(buf).free_space()
    need(fs == free_end - (HEADER + SLOT * count), "%s: free_space() returned %r, the header says %d" % (where, fs, free_end - (HEADER + SLOT * count)))
    for i, r in model.recs.items():
        need(S(buf).get(i) == r, "%s: get(%d) returned %r, expected %r" % (where, i, S(buf).get(i), r))
    for i in list(range(count, count + 2)) + [-1]:
        need(S(buf).get(i) is None, "%s: get(%d) of a slot that does not exist did not return None" % (where, i))
    for i in range(count):
        if i not in model.recs:
            need(S(buf).get(i) is None, "%s: get(%d) of a free slot did not return None" % (where, i))


def a_format(m):
    buf = bytearray(b"\xff" * PAGE)
    m.SlottedPage.format(buf)
    count, free_end, zero = struct.unpack_from("<HHI", buf, 0)
    need((count, free_end, zero) == (0, PAGE, 0), "format wrote slot_count=%d free_end=%d zero=%d, expected 0, 4096, 0" % (count, free_end, zero))
    need(m.SlottedPage(buf).free_space() == PAGE - HEADER, "free_space() of an empty page is %r, expected %d" % (m.SlottedPage(buf).free_space(), PAGE - HEADER))
    need(m.SlottedPage(buf).get(0) is None, "get(0) on an empty page did not return None")
    return "empty page: slot_count 0, free_end 4096, free_space %d" % (PAGE - HEADER)


def fresh(m):
    buf = bytearray(PAGE)
    m.SlottedPage.format(buf)
    return buf


def a_layout(m):
    buf = fresh(m)
    S = m.SlottedPage
    recs = [b"alpha", b"bravo-bravo", b"c" * 30]
    for k, r in enumerate(recs):
        got = S(buf).insert(r)
        need(got == k, "insert #%d returned slot %r, expected %d" % (k, got, k))
    count, free_end, _ = struct.unpack_from("<HHI", buf, 0)
    need(count == 3, "slot_count is %d after three inserts" % count)
    need(free_end == PAGE - sum(map(len, recs)), "free_end is %d, expected %d (records are placed directly below free_end)" % (free_end, PAGE - 46))
    expect = [(PAGE - 5, 5), (PAGE - 16, 11), (PAGE - 46, 30)]
    for k, (off, ln) in enumerate(expect):
        need(struct.unpack_from("<HH", buf, HEADER + SLOT * k) == (off, ln), "slot %d holds %r, expected %r" % (k, struct.unpack_from("<HH", buf, HEADER + SLOT * k), (off, ln)))
    need(S(buf).free_space() == PAGE - 46 - HEADER - 12, "free_space() is %r, expected %d" % (S(buf).free_space(), PAGE - 46 - HEADER - 12))
    return "three records: slots (4091,5) (4080,11) (4050,30), free_end 4050, free_space 4026"


def a_slots_stable(m):
    S = m.SlottedPage
    buf = fresh(m)
    for r in (b"one", b"two", b"three", b"four"):
        S(buf).insert(r)
    need(S(buf).delete(1) is True, "delete(1) of a live record did not return True")
    need(S(buf).delete(1) is False, "delete(1) a second time did not return False")
    need(S(buf).delete(9) is False, "delete(9) of a slot that does not exist did not return False")
    need(S(buf).get(1) is None, "get(1) after delete is not None")
    need(S(buf).get(2) == b"three" and S(buf).get(3) == b"four", "deleting slot 1 changed the records of slots 2 and 3 (slot numbers must be stable)")
    got = S(buf).insert(b"new")
    need(got == 1, "the next insert returned slot %r, expected 1 (the lowest free slot is reused)" % (got,))
    need(S(buf).get(1) == b"new" and S(buf).get(0) == b"one", "the records are wrong after reusing slot 1")
    need(struct.unpack_from("<H", buf, 0)[0] == 4, "slot_count changed to %d although a free slot was reused" % struct.unpack_from("<H", buf, 0)[0])
    parse(buf)
    return "slot 1 deleted, others unchanged, then reused by the next insert"


def a_update(m):
    S = m.SlottedPage
    buf = fresh(m)
    for r in (b"aaaa", b"bbbbbbbb", b"cccc"):
        S(buf).insert(r)
    off_b = struct.unpack_from("<HH", buf, HEADER + SLOT)[0]
    need(S(buf).update(1, b"BB") is True, "update to a shorter record returned False")
    need(struct.unpack_from("<HH", buf, HEADER + SLOT) == (off_b, 2), "a shorter record must stay at its offset %d with length 2, slot holds %r" % (off_b, struct.unpack_from("<HH", buf, HEADER + SLOT)))
    need(S(buf).get(1) == b"BB" and S(buf).get(0) == b"aaaa" and S(buf).get(2) == b"cccc", "update in place disturbed another record")
    need(S(buf).update(1, b"B" * 50) is True, "update to a longer record returned False although the page is nearly empty")
    need(S(buf).get(1) == b"B" * 50, "the relocated record reads back wrong")
    need(S(buf).get(0) == b"aaaa" and S(buf).get(2) == b"cccc", "relocation disturbed a neighbour")
    need(S(buf).update(7, b"x") is False, "update of a slot that does not exist did not return False")
    S(buf).delete(0)
    need(S(buf).update(0, b"x") is False, "update of a deleted slot did not return False")
    need(S(buf).get(0) is None, "update of a deleted slot revived it")
    parse(buf)
    return "shrink in place (same offset), grow by relocation, invalid slots refused"


def a_full_and_fragmented(m):
    S = m.SlottedPage
    buf = fresh(m)
    model = Model()
    n = 0
    while True:
        r = bytes([65 + n % 26]) * 90
        got = S(buf).insert(r)
        exp = model.insert(r)
        need(got == exp, "insert #%d returned %r, expected %r" % (n, got, exp))
        if exp is None:
            break
        n += 1
    consistent(S, buf, model, "after filling")
    need(n == 43, "the page took %d records of 90 bytes, expected 43 (4096 - 8 = 4088; each costs 90 + 4 = 94; 43 * 94 = 4042)" % n)
    for i in range(0, 43, 2):
        S(buf).delete(i)
        model.delete(i)
    big = b"Z" * 200
    exp = model.insert(big)
    need(exp == 0, "model error")
    got = S(buf).insert(big)
    need(got == 0, "after deleting every second record, a record of 200 bytes should fit once the page compacts itself; insert returned %r" % (got,))
    consistent(S, buf, model, "after the fragmented insert")
    return "43 records of 90 bytes fill the page; after deleting 22 of them a 200-byte record fits after compaction"


def a_update_fails_cleanly(m):
    S = m.SlottedPage
    buf = fresh(m)
    model = Model()
    for k in range(40):
        r = bytes([97 + k % 26]) * 90
        S(buf).insert(r)
        model.insert(r)
    big = b"Q" * 600
    need(model.update(5, big) is False, "model error")
    got = S(buf).update(5, big)
    need(got is False, "update that cannot fit returned %r, expected False" % (got,))
    consistent(S, buf, model, "after the refused update")
    ok = b"R" * 120
    model.update(5, ok)
    need(S(buf).update(5, ok) is True, "an update that does fit (120 bytes instead of 90, after the refusal) returned False")
    consistent(S, buf, model, "after the successful update")
    return "a refused update leaves the old record intact; a later fitting update works"


def a_compact(m):
    S = m.SlottedPage
    buf = fresh(m)
    model = Model()
    rnd = random.Random(5)
    for k in range(30):
        r = bytes([k + 1]) * rnd.randint(10, 80)
        S(buf).insert(r)
        model.insert(r)
    for i in (3, 4, 10, 11, 12, 20):
        S(buf).delete(i)
        model.delete(i)
    S(buf).compact()
    live, count, free_end = parse(buf)
    need(free_end == PAGE - sum(len(r) for r in model.recs.values()), "after compact free_end is %d, expected %d (records back to back at the end)" % (free_end, PAGE - sum(len(r) for r in model.recs.values())))
    consistent(S, buf, model, "after compact")
    snapshot = bytes(buf)
    S(buf).compact()
    need(bytes(buf) == snapshot, "a second compact() changed the page")
    copy = bytearray(buf)
    for i, r in model.recs.items():
        need(S(copy).get(i) == r, "a byte copy of the page does not read back the same records: the state is not all in the bytes")
    return "records packed to free_end %d; slot numbers and contents unchanged; compact twice = once" % free_end


def a_random(m):
    S = m.SlottedPage
    rounds = 0
    for seed in range(60):
        rnd = random.Random(seed)
        buf = fresh(m)
        model = Model()
        for step in range(250):
            op = rnd.random()
            where = "seed %d step %d" % (seed, step)
            if op < 0.40:
                r = bytes([rnd.randint(1, 255)]) * rnd.choice([1, 5, 30, 100, 300, 900])
                exp = model.insert(r)
                got = S(buf).insert(r)
                need(got == exp, "%s: insert of %d bytes returned %r, expected %r" % (where, len(r), got, exp))
            elif op < 0.60:
                slot = rnd.randint(0, model.count)
                exp = model.delete(slot)
                got = S(buf).delete(slot)
                need(got == exp, "%s: delete(%d) returned %r, expected %r" % (where, slot, got, exp))
            elif op < 0.90:
                slot = rnd.randint(0, model.count)
                r = bytes([rnd.randint(1, 255)]) * rnd.choice([1, 5, 30, 100, 300, 900])
                exp = model.update(slot, r)
                got = S(buf).update(slot, r)
                need(got == exp, "%s: update(%d, %d bytes) returned %r, expected %r" % (where, slot, len(r), got, exp))
            else:
                S(buf).compact()
            consistent(S, buf, model, where)
            rounds += 1
    return "60 random sequences of 250 operations (%d states) checked against the model, bytes parsed independently" % rounds


# ---------------------------------------------------------------- Part B: the buffer pool

class Spy:
    """Wraps a SimDisk from the student's support module, and records every write with the grader's own bookkeeping."""

    def __init__(self, support, n, owner):
        self.disk = support.SimDisk(n)
        self.owner = owner
        real = self.disk.write_page
        outer = self

        def write_page(pid, data):
            owner.on_write(pid, data)
            return real(pid, data)
        self.disk.write_page = write_page


class Harness:
    """Drives a BufferPool, keeps the pin counts and dirty marks a correct pool must agree with, and flags every violation."""

    def __init__(self, m, npages, cap):
        import lab4_support as support
        self.support = support
        self.spy = Spy(support, npages, self)
        self.disk = self.spy.disk
        self.pool = m.BufferPool(self.disk, cap)
        self.cap = cap
        self.pins = {}
        self.marked = set()      # pages unpinned dirty and not written since
        self.content = {}        # what each page must contain (latest committed value)
        self.violation = None
        self.m = m

    def on_write(self, pid, data):
        if pid not in self.marked and self.violation is None:
            self.violation = "page %d was written to disk although it was not dirty (nobody unpinned it dirty since its last write)" % pid
        self.marked.discard(pid)

    def fetch(self, pid):
        pinned = {p for p, c in self.pins.items() if c > 0}
        try:
            buf = self.pool.fetch(pid)
        except self.support.NoFreeFrame:
            need(len(pinned) >= self.cap and pid not in pinned, "fetch(%d) raised NoFreeFrame although %d of %d frames are pinned" % (pid, len(pinned), self.cap))
            return None
        need(len(pinned) < self.cap or pid in pinned, "fetch(%d) succeeded although all %d frames are pinned and the page is not among them" % (pid, self.cap))
        need(isinstance(buf, bytearray) and len(buf) == self.disk.page_size, "fetch returned %r, expected a bytearray of %d bytes" % (type(buf).__name__, self.disk.page_size))
        need(bytes(buf) == self.content.get(pid, bytes(self.disk.page_size)), "fetch(%d) returned %r, expected %r" % (pid, bytes(buf), self.content.get(pid, bytes(self.disk.page_size))))
        self.pins[pid] = self.pins.get(pid, 0) + 1
        self.check()
        return buf

    def unpin(self, pid, dirty=False, value=None):
        self.pool.unpin(pid, dirty)
        self.pins[pid] -= 1
        if dirty:
            self.marked.add(pid)
        self.check()

    def write(self, pid, buf, byte):
        buf[:] = bytes([byte]) * len(buf)
        self.content[pid] = bytes(buf)

    def check(self):
        if self.violation:
            raise Fail(self.violation)

    def finish(self):
        self.pool.flush_all()
        self.check()
        for pid, data in self.content.items():
            need(self.disk._pages[pid] == data, "after flush_all the disk holds %r for page %d, expected %r (an update was lost)" % (self.disk._pages[pid], pid, data))
        need(not self.marked, "after flush_all the pages %s were unpinned dirty but never written" % sorted(self.marked))


def b_basic(m):
    h = Harness(m, 8, 3)
    for pid in (0, 1, 2):
        buf = h.fetch(pid)
        h.write(pid, buf, 10 + pid)
        h.unpin(pid, dirty=True)
    need(h.disk.writes == 0, "%d disk writes before any page was evicted or flushed: the pool must write back lazily" % h.disk.writes)
    need(h.disk.reads == 3, "%d reads for three different pages, expected 3" % h.disk.reads)
    h.fetch(3)
    h.unpin(3)
    need(h.disk.writes == 1, "evicting one dirty page made %d writes, expected 1" % h.disk.writes)
    h.finish()
    need(h.disk.writes == 3, "after flush_all %d writes, expected 3 (pages 0, 1, 2 were dirty, page 3 clean)" % h.disk.writes)
    return "3 reads, no write until eviction, 1 write on eviction, 3 after flush_all"


def b_hits(m):
    h = Harness(m, 10, 4)
    for r in range(25):
        for pid in (0, 1, 2, 3):
            h.fetch(pid)
            h.unpin(pid)
    need(h.disk.reads == 4, "a loop over 4 pages in a pool of 4 frames made %d reads, expected 4" % h.disk.reads)
    for pid in (4, 5, 6, 7, 8, 9):
        h.fetch(pid)
        h.unpin(pid)
    need(h.disk.reads == 10, "a scan of 6 new pages made %d reads in total, expected 10" % h.disk.reads)
    need(h.disk.writes == 0, "%d writes although no page was ever dirty" % h.disk.writes)
    return "a loop over 4 pages costs 4 reads in total; 6 new pages cost 6 more; no writes for clean pages"


def b_writeback_exact(m):
    h = Harness(m, 6, 2)
    for k in range(100):
        buf = h.fetch(0)
        h.write(0, buf, k % 250 + 1)
        h.unpin(0, dirty=True)
    need(h.disk.writes == 0, "100 modifications of a resident page made %d disk writes, expected 0 (write-back, not write-through)" % h.disk.writes)
    h.fetch(1)
    h.unpin(1)
    h.fetch(2)
    h.unpin(2)
    need(h.disk.writes == 1, "evicting a page modified 100 times made %d writes, expected exactly 1" % h.disk.writes)
    h.fetch(3)
    h.unpin(3)
    h.fetch(4)
    h.unpin(4)
    need(h.disk.writes == 1, "evicting clean pages made writes: %d in total, expected still 1" % h.disk.writes)
    h.finish()
    return "100 changes -> 0 writes while resident, 1 write at eviction, 0 for clean victims"


def b_dirty_sticky(m):
    h = Harness(m, 6, 2)
    buf = h.fetch(0)
    h.write(0, buf, 77)
    h.unpin(0, dirty=True)
    h.fetch(0)
    h.unpin(0, dirty=False)
    for pid in (1, 2, 3):
        h.fetch(pid)
        h.unpin(pid)
    need(h.disk._pages[0] == bytes([77]) * 16, "page 0 was unpinned dirty and then clean; its change never reached the disk (the dirty flag was lost)")
    h.finish()
    return "unpin(dirty=True) followed by unpin(dirty=False) still writes the page back"


def b_flush(m):
    h = Harness(m, 6, 3)
    for pid in (0, 1, 2):
        buf = h.fetch(pid)
        h.write(pid, buf, pid + 1)
        h.unpin(pid, dirty=True)
    h.pool.flush(1)
    need(h.disk.writes == 1, "flush of one dirty page made %d writes, expected 1" % h.disk.writes)
    h.pool.flush(1)
    h.pool.flush(5)
    need(h.disk.writes == 1, "flush of a clean page or a page not in the pool wrote to disk (%d writes)" % h.disk.writes)
    h.fetch(3)
    h.unpin(3)
    h.fetch(4)
    h.unpin(4)
    h.fetch(5)
    h.unpin(5)
    h.finish()
    need(h.disk.writes == 3, "pages 0, 1, 2 were dirty once each: expected 3 writes in total, got %d" % h.disk.writes)
    return "flush writes a dirty page once, ignores clean pages and pages not in the pool; 3 writes in total"


def b_pinned(m):
    h = Harness(m, 12, 3)
    b0 = h.fetch(0)
    h.write(0, b0, 42)
    for r in range(3):
        for pid in range(1, 9):
            got = h.fetch(pid)
            if got is not None:
                h.unpin(pid)
    reads_before = h.disk.reads
    again = h.fetch(0)
    need(h.disk.reads == reads_before, "page 0 stayed pinned the whole time, yet fetching it again read the disk: it was evicted while pinned")
    need(bytes(again) == bytes([42]) * 16, "page 0 lost its (not yet unpinned) modification")
    h.unpin(0)
    h.unpin(0, dirty=True)
    h.finish()
    return "a pinned page survives 24 fetches of other pages with only 2 free frames; pin counts nest"


def b_nested_pins(m):
    h = Harness(m, 12, 3)
    h.fetch(0)
    h.fetch(0)
    h.unpin(0)
    for pid in range(1, 10):
        h.fetch(pid)
        h.unpin(pid)
    r = h.disk.reads
    h.fetch(0)
    need(h.disk.reads == r, "page 0 was fetched twice and unpinned once, so it is still pinned; it must not be evicted")
    h.unpin(0)
    h.unpin(0)
    return "two fetches and one unpin leave the page pinned"


def b_all_pinned(m):
    h = Harness(m, 10, 3)
    for pid in (0, 1, 2):
        h.fetch(pid)
    reads, writes = h.disk.reads, h.disk.writes
    for pid in (3, 4):
        try:
            h.pool.fetch(pid)
        except h.support.NoFreeFrame:
            continue
        except Exception as e:
            raise Fail("fetch with all frames pinned raised %s, expected NoFreeFrame" % type(e).__name__)
        raise Fail("fetch(%d) with all 3 frames pinned returned instead of raising NoFreeFrame" % pid)
    need((h.disk.reads, h.disk.writes) == (reads, writes), "a failed fetch changed the disk counters")
    again = h.fetch(1)
    need(again is not None and h.disk.reads == reads, "fetching a page that is in the pool must still work when all frames are pinned, without a read")
    h.unpin(1)
    h.unpin(1)
    got = h.fetch(3)
    need(got is not None, "after unpinning page 1 completely, fetch(3) should succeed")
    h.unpin(3)
    return "NoFreeFrame when every frame is pinned; nothing changed; recovers after unpin"


def b_bad_unpin(m):
    h = Harness(m, 6, 3)
    for what, args in (("a page that was never fetched", (4,)),):
        try:
            h.pool.unpin(*args)
        except ValueError:
            pass
        except Exception as e:
            raise Fail("unpin of %s raised %s, expected ValueError" % (what, type(e).__name__))
        else:
            raise Fail("unpin of %s did not raise ValueError" % what)
    h.fetch(0)
    h.unpin(0)
    for dirty in (False, True):
        try:
            h.pool.unpin(0, dirty)
        except ValueError:
            pass
        except Exception as e:
            raise Fail("a second unpin raised %s, expected ValueError" % type(e).__name__)
        else:
            raise Fail("a second unpin(0, dirty=%s) of a page with pin count 0 did not raise ValueError" % dirty)
    h.fetch(0)
    h.unpin(0)
    return "unpin of an unknown page or of a page with pin count 0 raises ValueError"


def b_random(m):
    steps = 0
    for seed in range(40):
        rnd = random.Random(seed)
        cap = rnd.choice([2, 3, 4, 6])
        h = Harness(m, 14, cap)
        held = []                                           # (pid, buf) pins we hold
        for step in range(300):
            r = rnd.random()
            if r < 0.5 or not held:
                pid = rnd.randrange(14)
                buf = h.fetch(pid)
                if buf is not None:
                    held.append((pid, buf))
            elif r < 0.9 or len(held) > cap + 2:
                k = rnd.randrange(len(held))
                pid, buf = held.pop(k)
                dirty = rnd.random() < 0.5
                if dirty:
                    h.write(pid, buf, rnd.randint(1, 250))
                h.unpin(pid, dirty)
            elif r < 0.95:
                h.pool.flush(rnd.randrange(14))
            else:
                h.pool.flush_all()
            h.check()
            steps += 1
        for pid, buf in held:
            h.unpin(pid)
        h.finish()
    return "40 random sequences of 300 operations against pin and dirty bookkeeping; the disk matches at the end (%d steps)" % steps


def b_hit_rate(m):
    rnd = random.Random(2024)
    cap, trace = 8, []
    for _ in range(3000):
        trace.append(rnd.randrange(6) if rnd.random() < 0.8 else rnd.randrange(6, 40))
    order, lru_reads = [], 0                                 # reference: exact LRU
    for p in trace:
        if p in order:
            order.remove(p)
        else:
            lru_reads += 1
            if len(order) == cap:
                order.pop(0)
        order.append(p)
    h = Harness(m, 40, cap)
    for p in trace:
        h.fetch(p)
        h.unpin(p)
    need(h.disk.reads <= lru_reads * 1.25, "%d reads on a workload where 80%% of accesses go to 6 hot pages; an LRU pool needs %d: the pool does not keep recently used pages" % (h.disk.reads, lru_reads))
    return "%d reads on a skewed workload of 3,000 accesses (exact LRU: %d)" % (h.disk.reads, lru_reads)


CHECKS = [
    ("A1 format and an empty page", a_format),
    ("A2 raw layout of three inserts", a_layout),
    ("A3 slot numbers are stable, free slots are reused", a_slots_stable),
    ("A4 update in place and by relocation", a_update),
    ("A5 a full page, then insert into a fragmented page", a_full_and_fragmented),
    ("A6 a refused update keeps the old record", a_update_fails_cleanly),
    ("A7 compact, and all state lives in the bytes", a_compact),
    ("A8 random operations against a model, layout parsed independently", a_random),
    ("B1 reads, lazy write-back, flush_all", b_basic),
    ("B2 hits: no read for a resident page", b_hits),
    ("B3 write-back exactness: one write per eviction of a dirty page", b_writeback_exact),
    ("B4 the dirty flag is never lost", b_dirty_sticky),
    ("B5 flush and flush_all", b_flush),
    ("B6 a pinned page is never evicted", b_pinned),
    ("B7 pin counts nest", b_nested_pins),
    ("B8 every frame pinned: NoFreeFrame", b_all_pinned),
    ("B9 unpin errors", b_bad_unpin),
    ("B10 random fetch/unpin/flush sequences, disk contents at the end", b_random),
    ("B11 the replacement policy keeps hot pages", b_hit_rate),
]


def worker(index, path):
    name, fn = CHECKS[index]
    try:
        detail = fn(load(path))
        print("OK\t" + str(detail))
    except Fail as e:
        print("FAIL\t" + str(e))
    except NotImplementedError as e:
        print("FAIL\t" + (str(e) or "not written yet"))
    except BaseException as e:
        print("FAIL\t%s: %s" % (type(e).__name__, str(e)[:200]))


def main():
    if len(sys.argv) == 4 and sys.argv[1] == "--one":
        worker(int(sys.argv[2]), sys.argv[3])
        return 0
    only = None
    if len(sys.argv) == 4 and sys.argv[2] == "--only" and sys.argv[3] in ("A", "B"):
        only = sys.argv[3]
        del sys.argv[2:]
    if len(sys.argv) != 2 or not os.path.isfile(sys.argv[1]):
        print("usage: python check_lab4.py lab4_student.py [--only A|B]")
        return 2
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    failed = 0
    for i, (name, _) in enumerate(CHECKS):
        if only and not name.startswith(only):
            continue
        try:
            r = subprocess.run([sys.executable, os.path.abspath(__file__), "--one", str(i), sys.argv[1]], capture_output=True, text=True,
                               timeout=TIMEOUT, env=env, cwd=HERE)
            lines = [l for l in r.stdout.splitlines() if l.startswith(("OK\t", "FAIL\t"))]
            status, _, detail = lines[-1].partition("\t") if lines else ("FAIL", "", "no result (the program ended with: %s)" % (r.stderr.strip().splitlines() or ["no output"])[-1][:200])
        except subprocess.TimeoutExpired:
            status, detail = "FAIL", "no answer after %d s: an endless loop?" % TIMEOUT
        ok = status == "OK"
        failed += not ok
        print("[%s] %s: %s" % ("PASS" if ok else "FAIL", name, detail.encode("ascii", "replace").decode()))
    print("RESULT: ALL PASS" if not failed else "RESULT: SOME FAILED")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
