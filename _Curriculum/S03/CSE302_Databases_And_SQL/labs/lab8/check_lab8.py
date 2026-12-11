#!/usr/bin/env python3
"""Grader for Lab 8 (B3-DB).  Usage:  python check_lab8.py [lab8_student.py]

Every check runs in its own process (an endless loop in one task does not hide the others).  The grader plays random
histories of transactions against your Engine on the simulated disk of disk.py and cuts the power after EVERY single
operation of the disk (and between any two calls), also in the middle of your recover(), also repeatedly.  What it checks
is what must be true afterwards, never how you did it.
"""
import copy
import importlib.util
import os
import random
import subprocess
import sys
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from disk import SimDisk, Crash  # noqa: E402

TIMEOUT = 300
KEYS = range(12)


class Wrong(Exception):
    pass


def need(ok, msg):
    if not ok:
        raise Wrong(msg)


# ------------------------------------------------------------------------------------------ histories

def make_history(seed, mid=True):
    """A script of steps. Transactions that are open at the same time never touch the same key."""
    r = random.Random(seed)
    steps, open_, owner, nxt = [], {}, {}, 0
    for _ in range(r.randint(9, 16)):
        c = r.random()
        if (c < 0.22 or not open_) and len(open_) < 3:
            steps.append(("begin", nxt)); open_[nxt] = []; nxt += 1
        elif c < 0.70:
            s = r.choice(sorted(open_))
            free = [k for k in KEYS if owner.get(k, s) == s]
            k = r.choice(free)
            owner[k] = s; open_[s].append(k)
            steps.append(("add", s, k, r.choice([-5, -2, -1, 1, 2, 3, 7])))
        elif c < 0.86:
            s = r.choice(sorted(open_))
            steps.append((r.choice(["commit", "commit", "abort"]), s))
            for k in open_.pop(s):
                owner.pop(k, None)
        elif mid and r.random() < 0.5 and open_:
            s = r.choice(sorted(open_))
            free = [k for k in KEYS if owner.get(k, s) == s]
            k = r.choice(free)
            owner[k] = s; open_[s].append(k)
            steps.append(("checkpoint_mid", s, k, r.choice([4, -3, 6])))
        else:
            steps.append(("checkpoint",))
    return steps


def show(steps):
    out = []
    for st in steps:
        if st[0] == "add":
            out.append("t%d%+d@%d" % (st[1], st[3], st[2]))
        elif st[0] == "checkpoint_mid":
            out.append("checkpoint[t%d%+d@%d during it]" % (st[1], st[3], st[2]))
        else:
            out.append(st[0] + ("" if len(st) == 1 else " t%d" % st[1]))
    return "; ".join(out)


class Info:
    def __init__(self):
        self.ids, self.writes, self.committed, self.committing, self.what = {}, {}, [], None, ""


def play(steps, eng, disk, info):
    for st in steps:
        k = st[0]
        info.what = k
        if k == "begin":
            info.ids[st[1]] = eng.begin()
        elif k == "add":
            eng.add(info.ids[st[1]], st[2], st[3])
            info.writes.setdefault(st[1], []).append((st[2], st[3]))
        elif k == "commit":
            info.committing = st[1]
            eng.commit(info.ids[st[1]])
            info.committed.append(st[1]); info.committing = None
        elif k == "abort":
            eng.abort(info.ids[st[1]])
        elif k == "checkpoint":
            eng.checkpoint()
        elif k == "checkpoint_mid":
            done = []

            def between():
                if not done:
                    done.append(1)
                    eng.add(info.ids[st[1]], st[2], st[3])
                    info.writes.setdefault(st[1], []).append((st[2], st[3]))
            eng.checkpoint(between=between)
            if not done:
                between()
        disk.tick()


def expected(info):
    def total(slots):
        d = {}
        for s in slots:
            for k, v in info.writes.get(s, []):
                d[k] = d.get(k, 0) + v
        return {k: v for k, v in d.items() if v}
    ok = [total(info.committed)]
    if info.committing is not None:
        ok.append(total(info.committed + [info.committing]))
    return ok


def contents(eng):
    return {k: v for k in KEYS for v in [eng.get(None, k)] if v}


def student_call(what, f, *a):
    try:
        return f(*a)
    except (Crash, Wrong, NotImplementedError):
        raise
    except Exception as e:
        raise Wrong("your code raised %s: %s (%s)" % (type(e).__name__, e, what))


def fresh(st, frames, npages=6):
    disk = SimDisk(npages=npages)
    eng = st.Engine(disk, frames)
    try:
        student_call("recover() on an empty disk", eng.recover)
    except NotImplementedError:
        pass                                            # not written yet: the tasks before it can still be checked
    return disk, eng


def count_ops(st, steps, frames):
    disk, eng = fresh(st, frames)
    info = Info()
    disk.crash_after(None)
    disk.ops = 0
    student_call("playing " + show(steps), play, steps, eng, disk, info)
    return disk.ops


def run_to_crash(st, steps, frames, i):
    disk, eng = fresh(st, frames)
    info = Info()
    disk.crash_after(i)
    try:
        student_call("playing the history", play, steps, eng, disk, info)
    except Crash:
        pass
    disk.crash_after(None)
    disk.power_cycle()
    return disk, info


def recovered(st, disk, frames, what="recover()"):
    eng = st.Engine(disk, frames)
    student_call(what, eng.recover)
    return eng


def where(steps, i, n, info):
    return "history [%s], power fails after operation %d of %d (during or after '%s')" % (show(steps), i, n, info.what)


def verify(st, disk, frames, steps, i, n, info, label=""):
    eng = recovered(st, disk, frames)
    got = student_call("get() after recovery", contents, eng)
    exp = expected(info)
    need(got in exp, "%s%s: after recovery the contents are %s, expected %s" % (where(steps, i, n, info), label, got, exp[0] if len(exp) == 1 else " or ".join(map(str, exp))))
    return eng, got


HISTORIES = [(seed, 3) for seed in range(1, 9)] + [(seed, 2) for seed in range(20, 26)]


def histories(count):
    return HISTORIES[:count]


# ------------------------------------------------------------------------------------------ checks

def t1(st):
    disk, eng = fresh(st, 4)
    t = eng.begin()
    eng.add(t, 1, 5); eng.add(t, 7, 3)
    need(eng.get(t, 1) == 5 and eng.get(t, 2) == 0, "a transaction must see its own change (key 1 is %r, key 2 is %r)" % (eng.get(t, 1), eng.get(t, 2)))
    eng.commit(t)
    u, v = eng.begin(), eng.begin()
    need(u != v, "begin() must return different numbers")
    eng.add(u, 1, 10); eng.add(v, 2, 4); eng.add(u, 7, -3)
    eng.abort(u)
    eng.commit(v)
    got = contents(eng)
    need(got == {1: 5, 7: 3, 2: 4}, "after an abort and a commit the contents are %s, expected {1: 5, 7: 3, 2: 4}" % got)
    w = eng.begin()
    eng.put(w, 1, 50)
    need(eng.get(w, 1) == 50, "put(w, 1, 50) must set the value to 50, got %r" % eng.get(w, 1))
    eng.commit(w)
    for k in range(12):
        x = eng.begin(); eng.add(x, k, 1); eng.commit(x)
    need(contents(eng) == {1: 51, 7: 4, 2: 5, **{k: 1 for k in range(12) if k not in (1, 7, 2)}},
         "12 small transactions on 12 keys with a pool of 4 pages: contents %s" % contents(eng))
    return "add, get, put, commit, abort, two transactions at once, more pages than frames"


def sweep(st, check_id, plain=True, inside=False, repeat=False, count=8, limit=None):
    total_points = 0
    for seed, frames in histories(count):
        steps = make_history(seed)
        n = count_ops(st, steps, frames)
        for i in range(1, n + 1):
            total_points += 1
            disk, info = run_to_crash(st, steps, frames, i)
            need(disk.wal_violations == 0, "%s: a page was written before its log record was on disk (write-ahead rule), before the power failed" % where(steps, i, n, info))
            snap = copy.deepcopy(disk)
            eng, got = verify(st, disk, frames, steps, i, n, info)
            need(disk.wal_violations == 0, "%s: during recovery a page was written before its log record was on disk" % where(steps, i, n, info))
            if repeat:
                d2 = copy.deepcopy(disk)
                d2.power_cycle()
                eng2, got2 = verify(st, d2, frames, steps, i, n, info, " (second recovery)")
                need(got2 == got, "%s: recovering twice gives different contents: %s then %s" % (where(steps, i, n, info), got, got2))
                d3 = copy.deepcopy(disk)
                e3 = recovered(st, d3, frames, "recover() on an engine that has just recovered")
                got3 = contents(e3)
                need(got3 == got, "%s: running recover() again on the recovered disk changes the contents: %s then %s" % (where(steps, i, n, info), got, got3))
            if inside:
                d0 = copy.deepcopy(snap)
                e0 = st.Engine(d0, frames); d0.crash_after(None); d0.ops = 0
                student_call("recover()", e0.recover)
                m = d0.ops
                for j in range(1, m + 1):
                    d = copy.deepcopy(snap)
                    e = st.Engine(d, frames)
                    d.crash_after(j)
                    try:
                        student_call("recover()", e.recover)
                    except Crash:
                        pass
                    d.crash_after(None)
                    d.power_cycle()
                    need(d.wal_violations == 0, "%s: the power fails after operation %d of recovery; a page had been written before its log record" % (where(steps, i, n, info), j))
                    verify(st, d, frames, steps, i, n, info, " (power failed again after operation %d of recovery)" % j)
                    if j % 5 == 0:                      # and once more, in the middle of the second recovery
                        d.crash_after(None)
                        d4 = copy.deepcopy(snap)
                        e4 = st.Engine(d4, frames)
                        d4.crash_after(j)
                        try:
                            student_call("recover()", e4.recover)
                        except Crash:
                            pass
                        d4.power_cycle()
                        e5 = st.Engine(d4, frames)
                        d4.crash_after(max(1, j // 2))
                        try:
                            student_call("recover()", e5.recover)
                        except Crash:
                            pass
                        d4.crash_after(None)
                        d4.power_cycle()
                        verify(st, d4, frames, steps, i, n, info, " (power failed in recovery after operation %d, and again after %d)" % (j, max(1, j // 2)))
    return total_points


def t2(st):
    n = sweep(st, 2, count=14)
    return "%d crash points in 14 random histories: every transaction whose commit returned is complete, every other one has left no trace" % n


def t3(st):
    # the write-ahead rule is watched inside sweep(); this check runs the heavy-steal case: 1 frame per page pressure
    pts = 0
    for seed in range(30, 36):
        steps = make_history(seed)
        n = count_ops(st, steps, 2)
        for i in range(1, n + 1):
            disk, info = run_to_crash(st, steps, 2, i)
            need(disk.wal_violations == 0, "%s: a page was written to disk before its log record was on disk" % where(steps, i, n, info))
            pts += 1
    return "%d crash points with a pool of 2 frames (many evictions): no page ever reached the disk before its log record" % pts


def t4(st):
    n = sweep(st, 4, inside=True, count=8)
    return "%d crash points in 8 histories, and for each of them a power failure after every operation of recover(), plus second failures" % n


def t5(st):
    n = sweep(st, 5, repeat=True, count=8)
    return "%d crash points: recovery twice, and recover() on an already recovered disk, give the same contents" % n


def t6(st):
    checked = 0
    for seed, frames in histories(10):
        steps = make_history(seed + 100)
        n = count_ops(st, steps, frames)
        for i in range(1, n + 1, 2):
            disk, info = run_to_crash(st, steps, frames, i)
            for inner in (None, 3):
                d = copy.deepcopy(disk)
                if inner:                              # a failed first recovery
                    e = st.Engine(d, frames); d.crash_after(inner)
                    try:
                        student_call("recover()", e.recover)
                    except Crash:
                        pass
                    d.crash_after(None); d.power_cycle()
                eng = recovered(st, d, frames)
                d.flush()
                log = d.durable_log()
                per = {}
                for r in log:
                    per.setdefault(r.get("txn"), []).append(r["type"])
                for t, types in per.items():
                    if t is None or "commit" in types or "end" not in types:
                        continue
                    u, c = types.count("update"), types.count("clr")
                    need(c == u, "%s: transaction %s was rolled back with %d update records but %d compensation records (type 'clr'): every undo step must be logged exactly once" % (where(steps, i, n, info), t, u, c))
                    checked += 1
                need(log == [] or True, "")
    return "%d rolled back transactions: one compensation record per undone update, even after failed recoveries" % checked


def t7(st):
    """A checkpoint that is not quiet: another transaction writes while it runs; the power fails everywhere."""
    pts = 0
    scripts = [
        [("begin", 0), ("add", 0, 1, 5), ("add", 0, 2, 7), ("begin", 1), ("add", 1, 3, 4), ("checkpoint_mid", 1, 4, 9), ("commit", 1), ("add", 0, 5, 1), ("commit", 0)],
        [("begin", 0), ("add", 0, 0, 3), ("add", 0, 1, 3), ("add", 0, 2, 3), ("checkpoint",), ("begin", 1), ("add", 1, 6, 2), ("checkpoint_mid", 0, 3, 8), ("abort", 0), ("commit", 1)],
        [("begin", 0), ("add", 0, 0, 1), ("checkpoint",), ("add", 0, 6, 1), ("checkpoint",), ("commit", 0), ("begin", 1), ("add", 1, 0, 5), ("checkpoint_mid", 1, 1, 5)],
    ]
    for steps in scripts:
        for frames in (2, 6):
            n = count_ops(st, steps, frames)
            for i in range(1, n + 1):
                disk, info = run_to_crash(st, steps, frames, i)
                verify(st, disk, frames, steps, i, n, info)
                pts += 1
    return "%d crash points in checkpoints that run while transactions write, with open transactions across the checkpoint" % pts


def t8(st):
    def build(with_checkpoint):
        disk, eng = fresh(st, 6)
        for n in range(120):
            t = eng.begin()
            eng.add(t, n % 12, 1); eng.add(t, (n * 5 + 1) % 12, 2)
            eng.commit(t)
        if with_checkpoint:
            eng.checkpoint()
        a = eng.begin(); eng.add(a, 3, 100)
        b = eng.begin(); eng.add(b, 4, 7); eng.commit(b)
        disk.power_cycle()
        before = disk.log_reads
        e2 = recovered(st, disk, 6)
        reads = disk.log_reads - before
        return reads, disk.last_lsn(), contents(e2)
    r0, last0, c0 = build(False)
    r1, last1, c1 = build(True)
    need(c0 == c1, "with and without a checkpoint the recovered contents differ: %s and %s" % (c0, c1))
    need(c1.get(3, 0) == c0.get(3, 0), "the open transaction was not rolled back")
    need(r1 <= last1 // 8, "after a checkpoint, recovery read %d log records (the whole log has %d): it must not read the log from the beginning; at most %d reads are needed" % (r1, last1, last1 // 8))
    need(r0 > 4 * r1, "a checkpoint must make recovery read much less: %d reads without, %d with" % (r0, r1))
    return "recovery reads %d log records without a checkpoint (the log has %d; it is read twice) and only %d with one" % (r0, last0, r1)


def t9(st):
    disk, eng = fresh(st, 6)
    for n in range(60):
        t = eng.begin()
        eng.add(t, n % 6, 1); eng.add(t, (n + 3) % 6, 1)
        eng.commit(t)
    need(disk.page_writes <= 6, "60 small transactions on 6 hot pages caused %d page writes: commit must not force the pages to disk (the log is enough); at most 6 are fine" % disk.page_writes)
    need(disk.log_flushes <= 80, "60 transactions caused %d log flushes: one flush per commit is enough" % disk.log_flushes)
    disk.power_cycle()
    e2 = recovered(st, disk, 6)
    need(contents(e2) == {k: 20 for k in range(6)}, "after the power failure the 60 committed transactions are not all there: %s" % contents(e2))
    return "60 commits: %d page writes, %d log flushes, and everything is there after a crash" % (disk.page_writes, disk.log_flushes)


def t10(st):
    disk, eng = fresh(st, 2)
    t = eng.begin()
    for k in range(6):                                  # six pages, two frames: a no-steal engine has nowhere to put them
        eng.add(t, k, k + 1)
    other = eng.begin()
    eng.add(other, 7, 9)
    eng.commit(t)
    disk.power_cycle()
    e2 = recovered(st, disk, 2)
    need(contents(e2) == {k: k + 1 for k in range(6)}, "contents after crash: %s" % contents(e2))
    disk2, eng2 = fresh(st, 2)
    t = eng2.begin()
    for k in range(6):
        eng2.add(t, k, 1)
    eng2.abort(t)
    need(contents(eng2) == {}, "a big transaction that was aborted left %s" % contents(eng2))
    return "one transaction changes 6 pages with a pool of 2 frames: commit and abort both work (steal)"


def t11(st):
    disk, eng = fresh(st, 3)
    ids = set()
    for round_ in range(4):
        t = eng.begin(); ids.add(t)
        eng.add(t, round_, 10)
        eng.commit(t)
        u = eng.begin(); ids.add(u)
        eng.add(u, 8 + round_, 1)
        disk.power_cycle()
        eng = recovered(st, disk, 3)
    t = eng.begin()
    used = {r.get("txn") for r in disk.durable_log()}
    need(t not in used, "after recovery begin() returned %r, a number that already appears in the log" % t)
    eng.add(t, 11, 1); eng.commit(t)
    disk.power_cycle()
    eng = recovered(st, disk, 3)
    need(contents(eng) == {0: 10, 1: 10, 2: 10, 3: 10, 11: 1}, "contents after four crashes in a row: %s" % contents(eng))
    return "four crashes in a row with work in between, and a new transaction after recovery"


CHECKS = [
    ("T1 basics", t1), ("T2 crash everywhere", t2), ("T3 write-ahead rule", t3), ("T4 crash inside recovery", t4),
    ("T5 recovering twice", t5), ("T6 rollback is logged", t6), ("T7 checkpoint while others write", t7),
    ("T8 checkpoint shortens recovery", t8), ("T9 no force at commit", t9), ("T10 steal: big transaction, small pool", t10),
    ("T11 life after recovery", t11),
]


DISK_SHA256 = "d49363bded8ebb84d916544f0e976d8064c88052c1f2ed7828568a403a87ae4f"


def disk_unchanged():
    import hashlib
    return hashlib.sha256(open(os.path.join(HERE, "disk.py"), "rb").read().replace(b"\r\n", b"\n")).hexdigest() == DISK_SHA256


def load(path):
    spec = importlib.util.spec_from_file_location("student", path)
    mod = importlib.util.module_from_spec(spec)
    sys.path.insert(0, os.path.dirname(os.path.abspath(path)))
    spec.loader.exec_module(mod)
    return mod


def child(index, path):
    name, f = CHECKS[index]
    try:
        st = load(path)
        sys.setrecursionlimit(2000)
        msg = f(st)
        print("[PASS] %s: %s" % (name, msg))
        return 0
    except Wrong as e:
        print("[FAIL] %s: %s" % (name, e))
    except NotImplementedError as e:
        print("[FAIL] %s: %s" % (name, e))
    except Exception as e:
        tb = traceback.extract_tb(sys.exc_info()[2])[-1]
        print("[FAIL] %s: your code raised %s: %s (line %d of %s)" % (name, type(e).__name__, e, tb.lineno, os.path.basename(tb.filename)))
    except Crash:
        print("[FAIL] %s: a simulated power failure escaped from your code (do not catch BaseException)" % name)
    return 1


def main():
    if len(sys.argv) >= 4 and sys.argv[1] == "--child":
        return child(int(sys.argv[2]), sys.argv[3])
    path = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "lab8_student.py"))
    bad = 0
    if not disk_unchanged():
        print("[FAIL] T0 disk.py: the provided file was changed; use the original (the grader's rules are in it)")
        bad += 1
    for i, (name, _) in enumerate(CHECKS):
        try:
            r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--child", str(i), path], capture_output=True, text=True,
                               timeout=TIMEOUT, encoding="utf-8", errors="replace")
            out = r.stdout.strip() or "[FAIL] %s: no result (%s)" % (name, r.stderr.strip().splitlines()[-1] if r.stderr.strip() else "crashed")
        except subprocess.TimeoutExpired:
            out = "[FAIL] %s: did not finish within %d seconds (an endless loop?)" % (name, TIMEOUT)
        print(out.splitlines()[0])
        bad += not out.startswith("[PASS]")
    print("RESULT: " + ("SOME FAILED" if bad else "ALL PASS"))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
