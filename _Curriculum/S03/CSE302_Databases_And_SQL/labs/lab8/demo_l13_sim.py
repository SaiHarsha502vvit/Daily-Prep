"""Simulated parts of lecture L13 (imported by demo_l13.py): force and steal, the write-ahead order, redo twice,
group commit and the ARIES trace.  Everything here is a SIMULATION on small made-up data; nothing is measured on PostgreSQL."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from disk import SimDisk, Page  # noqa: E402


def table(rows, head):
    rows = [[str(x) for x in r] for r in rows]
    widths = [max(len(c) for c in col) for col in zip(head, *rows)]
    line = lambda r: "| " + " | ".join(c.ljust(w) for c, w in zip(r, widths)) + " |"
    print(line(head))
    print("|" + "|".join("-" * (w + 2) for w in widths) + "|")
    for r in rows:
        print(line(r))


# ---------------------------------------------------------------------------------------------------- force and steal

START = {"A": 100, "B": 50, "C": 10}      # three accounts, each on its own page


def story(force, steal):
    """T1 moves 30 from A to B and commits.  T2 changes C to 99 and is still running.  The power fails.  No log yet."""
    disk = dict(START)                     # what is on the disk
    mem = dict(START)                      # what the buffer pool holds
    dirty = set()

    def change(key, value):
        mem[key] = value
        dirty.add(key)
    change("A", 70)
    change("B", 80)
    change("C", 99)                        # T2, not committed
    if steal:                              # the pool is small: it must write out some dirty page, and picks C
        disk["C"] = mem["C"]; dirty.discard("C")
    if force:                              # T1 commits: its pages are written, A first, then B
        disk["A"] = mem["A"]; dirty.discard("A")
        # (the power may fail right here: see story_cut)
        disk["B"] = mem["B"]; dirty.discard("B")
    return disk


def cmd_combos():
    want = {"A": 70, "B": 80, "C": 10}
    rows = []
    needs = {(True, False): "nothing", (True, True): "undo", (False, False): "redo", (False, True): "redo and undo"}
    for force in (True, False):
        for steal in (False, True):
            d = story(force, steal)
            wrong = [k for k in "ABC" if d[k] != want[k]]
            rows.append(["force" if force else "no force", "steal" if steal else "no steal",
                         "%d / %d / %d" % (d["A"], d["B"], d["C"]),
                         "correct" if not wrong else "wrong: " + ", ".join("%s is %d, must be %d" % (k, d[k], want[k]) for k in wrong),
                         needs[(force, steal)]])
    print("wanted after recovery: A / B / C = 70 / 80 / 10")
    table(rows, ["commit writes pages?", "pool may write uncommitted pages?", "disk after the crash (A / B / C)", "verdict", "recovery needs"])


def cmd_force():
    # 1. the cost: 100 small transactions, all on the same page
    for policy in ("force", "no force"):
        disk = SimDisk(npages=4)
        page = Page()
        for n in range(100):
            page.rows[0] = page.rows.get(0, 0) + 1
            if policy == "force":
                disk.write_page(0, page)
                disk.sync_pages()
        if policy == "no force":
            disk.write_page(0, page); disk.sync_pages()      # one write at the next checkpoint
        print("%-9s 100 commits on one page: %3d page writes" % (policy, disk.page_writes))
    # 2. the half transaction: force writes the pages of ONE transaction one after the other
    from disk import Crash
    disk = SimDisk(npages=4)
    disk.write_page(1, Page(0, {1: 100})); disk.write_page(2, Page(0, {2: 50})); disk.sync_pages()
    a, b = Page(0, {1: 70}), Page(0, {2: 80})
    disk.crash_after(3)
    try:
        disk.write_page(1, a)
        disk.sync_pages()                  # the first page is safe
        disk.write_page(2, b)              # the power fails before the second reaches the disk
        disk.sync_pages()
    except Crash:
        pass
    disk.power_cycle()
    x, y = disk.read_page(1).rows[1], disk.read_page(2).rows[2]
    print("transfer of 30 from A (page 1) to B (page 2), power fails between the two page writes")
    print("on disk afterwards: A = %d, B = %d, sum = %d (before: 150, after a correct transfer: 150)" % (x, y, x + y))
    # 3. a torn page
    disk = SimDisk(npages=2, torn=True, seed=5)
    disk.write_page(0, Page(5, {k: 1 for k in range(8)}))
    disk.sync_pages()
    disk.write_page(0, Page(9, {k: 2 for k in range(8)}))
    disk.power_cycle()
    try:
        disk.read_page(0)
        print("page was written completely or not at all")
    except Exception as e:
        print("a page write cut off in the middle: %s" % e)


# ---------------------------------------------------------------------------------------------------- write-ahead order

def cmd_walorder():
    print("T1 sets C from 10 to 99 and has not committed. The buffer pool must write the page of C to disk.")
    rows = []
    for order in ("page first, then the log record", "log record first, then the page"):
        disk_c, disk_log = 10, []
        if order.startswith("page"):
            disk_c = 99
            state_at_crash = "disk: C = 99, log: (empty)"
        else:
            disk_log.append(("T1", "C", 10, 99))                # before and after value
            disk_c = 99
            state_at_crash = "disk: C = 99, log: T1 C 10 -> 99"
        # recovery: T1 did not commit, so C must become 10 again; the old value is only known from the log
        before = {r[1]: r[2] for r in disk_log}
        fixed = before.get("C", disk_c) if disk_log else disk_c
        rows.append([order, state_at_crash, "C = %d" % fixed, "correct" if fixed == 10 else "wrong: the old value is nowhere"])
    table(rows, ["order", "state when the power fails right after the page write", "after recovery", "verdict"])


# ---------------------------------------------------------------------------------------------------- redo twice

def cmd_twice():
    print("page P holds A = 100 and has seen log record 5 (page LSN 5). The log holds three records for it:")
    log = [(6, +10), (7, -3), (8, +4)]                            # lsn, change of A
    table([[l, "A %+d" % d] for l, d in log], ["LSN", "record"])

    def redo(a, lsn_page, check):
        trace = []
        for l, d in log:
            if check and lsn_page >= l:
                trace.append("LSN %d skipped (page LSN %d)" % (l, lsn_page))
                continue
            a += d
            lsn_page = l
            trace.append("LSN %d applied" % l)
        return a, lsn_page, trace
    for check in (False, True):
        a, lsn = 100, 5
        a1, lsn1, t1 = redo(a, lsn, check)
        a2, lsn2, t2 = redo(a1, lsn1, check)
        print("\nrule: %s" % ("apply a record only if page LSN < record LSN" if check else "apply every record, whatever the page LSN"))
        print("  first run:  A = %d, page LSN = %d   (%s)" % (a1, lsn1, "; ".join(t1)))
        print("  second run: A = %d, page LSN = %d   (%s)" % (a2, lsn2, "; ".join(t2)))


# ---------------------------------------------------------------------------------------------------- group commit

def cmd_group():
    arrivals = [0, 0, 1, 1, 2, 4, 4, 5]         # the tick at which client i wants to commit
    FLUSH = 3                                    # a flush occupies the disk for 3 ticks
    print("8 clients ask to commit at ticks %s; one log flush takes %d ticks and makes durable everything appended before it starts" % (arrivals, FLUSH))
    # without grouping: every commit has its own flush, one after the other
    flushes_single = len(arrivals)
    # with grouping: when the disk is free, flush everybody who is waiting
    t, i, flushes, groups, waits = 0, 0, 0, [], []
    pending = list(enumerate(arrivals))
    free_at = 0
    while pending:
        now = max(free_at, min(a for _, a in pending))
        group = [(c, a) for c, a in pending if a <= now]
        pending = [(c, a) for c, a in pending if a > now]
        flushes += 1
        groups.append([c for c, _ in group])
        free_at = now + FLUSH
        waits += [free_at - a for _, a in group]
    table([["one flush per commit", flushes_single], ["group commit", flushes]], ["policy", "log flushes"])
    print("groups that were flushed together: %s" % groups)


# ---------------------------------------------------------------------------------------------------- ARIES

LOG = [  # lsn, type, txn, prev, page, change
    (10, "update", "T1", 0, "P1", +10), (20, "update", "T2", 0, "P2", -20), (30, "update", "T1", 10, "P3", +5),
    (40, "begin_checkpoint", None, None, None, None),
    (50, "end_checkpoint", None, None, None, None),
    (60, "update", "T2", 20, "P2", -5), (70, "update", "T3", 0, "P4", +1), (80, "commit", "T1", 30, None, None),
    (90, "update", "T3", 70, "P1", +2), (100, "end", "T1", 80, None, None), (110, "update", "T4", 0, "P5", +3),
    (120, "commit", "T4", 110, None, None),
]
CHECKPOINT_ATT = {"T1": 30, "T2": 20}
CHECKPOINT_DPT = {"P1": 10, "P3": 30}
START_VALUES = {"P1": 100, "P2": 100, "P3": 100, "P4": 100, "P5": 100}      # value of A..E on each page before the log starts
DISK_AT_CRASH = {"P1": (0, 100), "P2": (20, 80), "P3": (30, 105), "P4": (70, 101), "P5": (0, 100)}   # page: (page LSN, value)
NAME = {"P1": "A", "P2": "B", "P3": "C", "P4": "D", "P5": "E"}


def aries(log, disk, first_crash_after=None, verbose=True):
    """A small ARIES over `log`: returns (log, pages).  If first_crash_after is a number of undo steps, the power fails then."""
    log = list(log)
    pages = {p: list(v) for p, v in disk.items()}                 # in-memory copies [lsn, value]
    out = []

    def say(*a):
        if verbose:
            print(*a)
    # ---- analysis
    master = 40
    att, dpt, committed = {}, {}, set()
    steps = []
    start = [i for i, r in enumerate(log) if r[0] == master][0]
    att.update({})
    for lsn, typ, txn, prev, page, change, *_ in log[start:]:
        note = ""
        if typ in ("update", "clr"):
            att[txn] = lsn
            if page not in dpt:
                dpt[page] = lsn
                note = "page %s enters the dirty page table with %d" % (page, lsn)
            else:
                note = "page %s already dirty since %d" % (page, dpt[page])
        elif typ == "commit":
            att[txn] = lsn; committed.add(txn); note = "%s committed (no end record yet)" % txn
        elif typ == "end":
            att.pop(txn, None); committed.discard(txn); note = "%s is finished: removed" % txn
        elif typ == "end_checkpoint":
            for t, l in CHECKPOINT_ATT.items():
                att.setdefault(t, l)
            for p, l in CHECKPOINT_DPT.items():
                dpt[p] = min(dpt.get(p, l), l)
            note = "tables from the checkpoint record merged in"
        else:
            note = "the checkpoint starts here (master record points at it)"
        steps.append([lsn, "%s%s" % (typ, " " + txn if txn else ""),
                      ", ".join("%s:%d" % kv for kv in sorted(att.items())) or "-",
                      ", ".join("%s:%d" % kv for kv in sorted(dpt.items())) or "-", note])
    say("ANALYSIS: read the log from the checkpoint (LSN %d) to the end; the tables after each record" % master)
    if verbose:
        table(steps, ["LSN", "record", "transaction table (last LSN)", "dirty page table (first LSN)", "what happened"])
    winners = sorted(committed)
    losers = {t: l for t, l in att.items() if t not in committed}
    say("winners without end record: %s; losers: %s" % (winners or "none", ", ".join("%s (last LSN %d)" % kv for kv in sorted(losers.items()))))
    # ---- redo
    redo_from = min(dpt.values())
    rows = []
    for lsn, typ, txn, prev, page, change, *_ in log:
        if lsn < redo_from or typ not in ("update", "clr"):
            continue
        if page not in dpt or dpt[page] > lsn:
            rows.append([lsn, "%s %s %s %+d" % (typ, txn, page, change), "-", "skip: page %s is not dirty before %d" % (page, dpt.get(page, 0))])
        elif pages[page][0] >= lsn:
            rows.append([lsn, "%s %s %s %+d" % (typ, txn, page, change), pages[page][0], "skip: the page has seen this record"])
        else:
            before = pages[page][0]
            pages[page][0] = lsn
            pages[page][1] += change
            rows.append([lsn, "%s %s %s %+d" % (typ, txn, page, change), before, "APPLY: %s = %d, page LSN now %d" % (NAME[page], pages[page][1], lsn)])
    say("\nREDO: repeat history from the smallest first-LSN in the dirty page table (%d)" % redo_from)
    if verbose:
        table(rows, ["LSN", "record", "page LSN before", "decision"])
    # ---- undo
    new = max(r[0] for r in log) + 10
    for t in winners:
        log.append((new, "end", t, att[t], None, None)); new += 10
    todo = dict(losers)
    last = dict(att)
    rows, steps_done = [], 0
    while todo:
        t = max(todo, key=todo.get)
        lsn = todo[t]
        rec = next(r for r in log if r[0] == lsn)
        _, typ, _, prev, page, change = rec[:6]
        if typ == "update":
            log.append((new, "clr", t, last[t], page, -change))
            log[-1] = log[-1] + (prev,)
            pages[page][0] = new
            pages[page][1] -= change
            rows.append([lsn, "undo %s %s %+d" % (t, page, change), "CLR %d: %s %+d, undoNext %d" % (new, page, -change, prev), "%s = %d" % (NAME[page], pages[page][1])])
            last[t] = new
            new += 10
            nxt = prev
            steps_done += 1
        elif typ == "clr":
            nxt = rec[6]
            rows.append([lsn, "a CLR: nothing to undo, jump to undoNext", "-", "next: %d" % nxt])
        else:
            nxt = prev
            rows.append([lsn, "%s record: skip" % typ, "-", "next: %d" % nxt])
        if nxt:
            todo[t] = nxt
        else:
            log.append((new, "end", t, last[t], None, None))
            rows.append(["", "%s has nothing left" % t, "end record %d" % new, ""])
            new += 10
            del todo[t]
        if first_crash_after is not None and steps_done >= first_crash_after:
            say("\nUNDO until the power fails:")
            if verbose:
                table(rows, ["next record to undo", "what is done", "log record written", "page value"])
            return log, None
    say("\nUNDO: losers newest first; every step is logged as a compensation record (CLR)")
    if verbose:
        table(rows, ["next record to undo", "what is done", "log record written", "page value"])
    return log, pages


def expected_values(log):
    vals = dict(START_VALUES)
    fin = {r[2] for r in log if r[1] == "commit"}
    for lsn, typ, txn, prev, page, change, *_ in log:
        if typ == "update" and txn in fin:
            vals[page] += change
    return vals


def cmd_aries():
    print("THE LOG (the power failed after LSN 120). The checkpoint record holds: transactions T1:30, T2:20; dirty pages P1:10, P3:30")
    table([[l, t, x or "-", p or "-", "-" if c is None else "%+d" % c, pr if pr is not None else "-"] for l, t, x, pr, p, c in LOG],
          ["LSN", "record", "txn", "page", "change", "previous record of the txn"])
    print("\nTHE DISK at the moment of the crash")
    table([[p, NAME[p], v[0], v[1]] for p, v in sorted(DISK_AT_CRASH.items())], ["page", "holds", "page LSN", "value"])
    log, pages = aries(LOG, DISK_AT_CRASH)
    want = expected_values(LOG)
    print("\nafter recovery: " + ", ".join("%s = %d" % (NAME[p], pages[p][1]) for p in sorted(pages)))
    print("wanted (only the committed transactions T1 and T4): " + ", ".join("%s = %d" % (NAME[p], want[p]) for p in sorted(want)))
    print("equal: %s" % all(pages[p][1] == want[p] for p in want))


def cmd_aries2():
    print("A SECOND POWER FAILURE: during the undo of the first recovery, after one compensation record. What the first recovery left in the log:")
    log1, _ = aries(LOG, DISK_AT_CRASH, first_crash_after=1, verbose=False)
    keep = [r for r in log1 if r[0] > 120]
    table([[r[0], r[1] + (" " + r[2] if r[2] else ""), (r[4] or "-"), "%+d" % r[5] if r[5] is not None else "-", r[6] if len(r) > 6 else "-"] for r in keep],
          ["LSN", "record", "page", "change", "undoNext"])
    print("\nthe pages were not written; the disk is as before. Second recovery on the longer log:")
    log2, pages = aries([r for r in log1], DISK_AT_CRASH)
    want = expected_values(LOG)
    print("\nafter the second recovery: " + ", ".join("%s = %d" % (NAME[p], pages[p][1]) for p in sorted(pages)))
    print("equal to the wanted values: %s" % all(pages[p][1] == want[p] for p in want))
    print("compensation records in the log, all together: %d (updates of losers: %d)" % (
        sum(r[1] == "clr" for r in log2), sum(1 for r in LOG if r[1] == "update" and r[2] in ("T2", "T3"))))
