"""Checker for Lab 5. Usage: python3 check_lab5.py lab5_student.py"""
import importlib.util, os, random, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))      # vm_format.py lives next to this file
from vm_format import (PageFault, build_tables, make_entry, PAGE_SHIFT, VA_LIMIT)

results = []


def check(name, fn):
    """Run fn(); it returns (ok, detail). Any exception counts as a failure with its message."""
    try:
        ok, detail = fn()
    except Exception as e:
        ok, detail = False, f"{type(e).__name__}: {e}"
    results.append((name, ok, detail))


def expect_fault(m, vaddr, root, write, level, kind):
    try:
        got = m.translate(vaddr, root, write)
    except PageFault as f:
        good = (f.level, f.kind, f.vaddr) == (level, kind, vaddr)
        return good, (f"PageFault(level={f.level}, kind={f.kind!r}, vaddr={f.vaddr:#x}); "
                      f"wanted level={level}, kind={kind!r}, vaddr={vaddr:#x}")
    except NotImplementedError:
        return False, "NotImplementedError"
    except Exception as e:
        return False, f"raised {type(e).__name__} instead of PageFault: {e}"
    return False, f"returned {got:#x} instead of raising PageFault"


def fixture():
    """Pages 0, 1, 63 (end of the first second-level table), 64 (start of the second), 4095 (last page),
    130 (read-only) and 200 (second-level entry with the present bit CLEARED but a frame number still stored)."""
    maps = {0: (5, True), 1: (9, True), 63: (0x2A, True), 64: (0x4D, True), 4095: (0x3FF, True),
            130: (0x55, False), 200: (0x77, True)}
    root = build_tables(maps)
    top, low = 200 >> 6, 200 & 63
    second = root.mem.tables[root.frame][top] >> PAGE_SHIFT
    root.mem.tables[second][low] = make_entry(0x77, present=False)
    return root


def task_a(m):
    root = fixture()
    snapshot = {k: list(v) for k, v in root.mem.tables.items()}

    def basic():
        cases = [(0x000000, 5 << 12), (0x000FFF, (5 << 12) | 0xFFF), (0x001123, (9 << 12) | 0x123),
                 (0x03F000, 0x2A << 12), (0x03FABC, (0x2A << 12) | 0xABC), (0x040000, 0x4D << 12),
                 (0x040001, (0x4D << 12) | 1), (0xFFFFFF, (0x3FF << 12) | 0xFFF)]
        bad = []
        for v, want in cases:
            got = m.translate(v, root)
            if got != want:
                bad.append((hex(v), hex(got), hex(want)))
        return (not bad), ("all 8 hand-picked addresses correct" if not bad else f"(vaddr, got, wanted): {bad[:2]}")
    check("A translates mapped addresses (offsets 0 and 0xFFF, table boundary 63/64, last page)", basic)

    def randomised():
        rnd = random.Random(2024)
        pages = rnd.sample(range(4096), 300)
        maps = {p: (rnd.randrange(1 << 16), rnd.random() < 0.7) for p in pages}
        r = build_tables(maps)
        for _ in range(2000):
            p = rnd.choice(pages)
            off = rnd.randrange(4096)
            v = (p << PAGE_SHIFT) | off
            want = (maps[p][0] << PAGE_SHIFT) | off
            got = m.translate(v, r)
            if got != want:
                return False, f"vaddr {v:#x}: got {got:#x}, wanted {want:#x}"
        return True, "2000 random addresses in 300 random pages correct"
    check("A matches an independent model on random page tables", randomised)

    check("A level-2 fault: top-level entry present, page not mapped",
          lambda: expect_fault(m, 0x002000, root, False, 2, "not_present"))
    check("A level-1 fault: whole 256 KiB region unmapped",
          lambda: expect_fault(m, 0x800000, root, False, 1, "not_present"))
    check("A fault when the present bit is 0 even though the entry holds a frame number",
          lambda: expect_fault(m, (200 << 12) | 0x10, root, False, 2, "not_present"))
    check("A store to a read-only page raises a protection fault",
          lambda: expect_fault(m, (130 << 12) | 4, root, True, 2, "protection"))

    def readonly_read_ok():
        got = m.translate((130 << 12) | 4, root, False)
        want = (0x55 << 12) | 4
        store = m.translate((1 << 12) | 8, root, True)
        ok = got == want and store == (9 << 12) | 8
        return ok, f"read of read-only page gave {got:#x} (wanted {want:#x}); store to writable page gave {store:#x}"
    check("A reads of a read-only page and stores to a writable page succeed", readonly_read_ok)

    def out_of_range():
        for v in (VA_LIMIT, VA_LIMIT + 5, -1):
            try:
                m.translate(v, root)
            except ValueError:
                continue
            except Exception as e:
                return False, f"address {v}: raised {type(e).__name__}, wanted ValueError"
            return False, f"address {v}: no ValueError"
        return True, "ValueError for 2^24, 2^24+5 and -1"
    check("A addresses outside the 24-bit space raise ValueError", out_of_range)

    def no_side_effects():
        for v in (0x1000, 0x2000, 0x40000, 0x800000):
            try:
                m.translate(v, root)
            except PageFault:
                pass
        same = {k: list(v) for k, v in root.mem.tables.items()} == snapshot
        return same, "page tables unchanged after translations" if same else "translate modified the page tables"
    check("A translate does not modify the page tables", no_side_effects)


def slow_faults(refs, frames, policy):
    """The checker's own simulator: a plain list whose front is the next victim."""
    mem, faults = [], 0
    for p in refs:
        if p in mem:
            if policy == "LRU":
                mem.remove(p)
                mem.append(p)
            continue
        faults += 1
        if len(mem) == frames:
            mem.pop(0)
        mem.append(p)
    return faults


def task_b(m):
    def known(name, refs, frames, policy, want):
        def run():
            got = m.count_faults(refs, frames, policy)
            return got == want, f"got {got}, expected {want}"
        check(f"B {name}", run)

    belady = [1, 2, 3, 4, 1, 2, 5, 1, 2, 3, 4, 5]
    known("FIFO, 3 frames, Belady string", belady, 3, "FIFO", 9)
    known("FIFO, 4 frames, Belady string (more frames, MORE faults)", belady, 4, "FIFO", 10)
    known("LRU, 3 frames, Belady string", belady, 3, "LRU", 10)
    known("LRU, 4 frames, Belady string", belady, 4, "LRU", 8)
    short = [0, 1, 2, 0, 1, 3, 0, 3, 1, 2, 1]
    known("FIFO, 3 frames, short string", short, 3, "FIFO", 7)
    known("LRU, 3 frames, short string (LRU differs from FIFO)", short, 3, "LRU", 5)
    known("empty reference string", [], 3, "LRU", 0)
    known("one frame: every change of page faults (LRU)", [1, 1, 2, 2, 1, 3], 1, "LRU", 4)
    known("enough frames: one fault per distinct page (FIFO)", [3, 1, 3, 2, 1, 2, 3], 3, "FIFO", 3)

    def randomised():
        rnd = random.Random(7)
        for _ in range(300):
            refs = [rnd.randrange(rnd.choice([3, 6, 12])) for _ in range(rnd.randrange(0, 60))]
            frames = rnd.randrange(1, 7)
            for policy in ("FIFO", "LRU"):
                got, want = m.count_faults(refs, frames, policy), slow_faults(refs, frames, policy)
                if got != want:
                    return False, f"{policy}, {frames} frames, refs {refs}: got {got}, wanted {want}"
        return True, "600 random (string, frames, policy) cases agree with the checker's simulator"
    check("B random reference strings agree with an independent simulator", randomised)

    def bad_policy():
        try:
            m.count_faults([1, 2], 2, "CLOCK")
        except ValueError:
            return True, "ValueError for an unknown policy"
        except Exception as e:
            return False, f"raised {type(e).__name__}, wanted ValueError"
        return False, "no exception for policy 'CLOCK'"
    check("B unknown policy raises ValueError", bad_policy)


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "lab5_student.py"
    sys.path.insert(0, os.path.dirname(os.path.abspath(path)))
    spec = importlib.util.spec_from_file_location("student", path)
    student = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(student)
    task_a(student)
    task_b(student)
    for name, ok, detail in results:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")
    passed = all(ok for _, ok, _ in results)
    print("RESULT:", "ALL PASS" if passed else "SOME FAILED")
    sys.exit(0 if passed else 1)
