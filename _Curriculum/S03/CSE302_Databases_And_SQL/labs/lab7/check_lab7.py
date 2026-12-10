#!/usr/bin/env python3
"""Grader for Lab 7 (B3-DB).  Usage:  python check_lab7.py [lab7_student.py]

Each check runs in its own process, so an endless loop or a crash in one task does not hide the others.  Parts A and B are
compared with an independent implementation and with brute force; Part C runs your functions on several live PostgreSQL
sessions at once.  To make overlaps certain instead of lucky, every session pauses briefly after each of your statements;
no verdict depends on how long anything takes.
"""
import importlib.util
import itertools
import os
import random
import subprocess
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import pgcourse as pg  # noqa: E402

TIMEOUT = 240
DB = "check_lab7"


class Wrong(Exception):
    pass


def need(ok, msg):
    if not ok:
        raise Wrong(msg)


def show(s):
    return " ".join("%s%s(%s)" % (op, t, x) for t, op, x in s)


# ------------------------------------------------------------------------------------------ Part A

def ref_edges(s):
    return {(s[i][0], s[j][0]) for i in range(len(s)) for j in range(i + 1, len(s))
            if s[i][0] != s[j][0] and s[i][2] == s[j][2] and (s[i][1] == "w" or s[j][1] == "w")}


def random_schedule(r, transactions, steps, items="XYZ"):
    return [(r.randint(1, transactions), r.choice("rw"), r.choice(items)) for _ in range(steps)]


HAND = [
    [(1, "r", "X"), (2, "r", "X")],
    [(1, "w", "X"), (2, "w", "X")],
    [(1, "r", "X"), (2, "r", "Y"), (2, "w", "X"), (3, "r", "X"), (1, "w", "Y"), (3, "w", "Z")],
    [(1, "r", "Q"), (2, "w", "Q"), (1, "w", "Q"), (3, "w", "Q")],
    [(1, "w", "X"), (1, "w", "X"), (1, "r", "X")],
    [],
]


def t1(st):
    r = random.Random(71)
    for s in HAND + [random_schedule(r, r.randint(1, 5), r.randint(1, 14)) for _ in range(1500)]:
        got = st.conflict_graph(list(s))
        need(got is not None and set(got) == ref_edges(s), "%s: got %s, expected %s" % (show(s), sorted(got or []), sorted(ref_edges(s))))
    return "6 hand-made and 1500 random schedules"


def t2(st):
    r = random.Random(72)
    cyclic = 0
    for s in HAND + [random_schedule(r, r.randint(1, 5), r.randint(1, 9), "XYZW") for _ in range(1500)]:
        ts, e = sorted({x[0] for x in s}), ref_edges(s)
        possible = any(all(p.index(a) < p.index(b) for a, b in e) for p in itertools.permutations(ts))
        got = st.serial_order(list(s))
        if not possible:
            cyclic += 1
            need(got is None, "%s: no serial order exists, but got %s" % (show(s), got))
            continue
        need(got is not None, "%s: got None, but a serial order exists" % show(s))
        got = list(got)
        need(sorted(got) == ts, "%s: %s does not hold every transaction exactly once (%s)" % (show(s), got, ts))
        for a, b in e:
            need(got.index(a) < got.index(b), "%s: in %s, %d comes after %d, but they conflict the other way" % (show(s), got, a, b))
    return "1506 schedules, %d without a serial order" % cyclic


def t3(st):
    n = 0
    low, high = 5, 9
    for running in (frozenset(), frozenset({5}), frozenset({6, 8}), frozenset({5, 6, 7, 8})):
        for me in (6, 8, 20):
            for now in itertools.product(("committed", "aborted", "running"), repeat=3):
                # fate of a finished-before-snapshot number, of a number running at the snapshot, of a later one
                def fate(x):
                    if x == me:
                        return "running"
                    if x < low or (x < high and x not in running):
                        return "aborted" if now[0] == "aborted" else "committed"
                    return now[1] if x < high else now[2]

                def done_then(x):
                    return x == me or (x < high and x not in running and fate(x) == "committed")
                for creator in (3, 5, 6, 7, 8, 9, 12, me):
                    for ender in (None, 3, 5, 6, 7, 8, 9, 12, me):
                        exp = done_then(creator) and not (ender is not None and done_then(ender))
                        got = st.is_visible((creator, ender), (low, high, set(running)), fate, me)
                        n += 1
                        need(bool(got) == exp, "version (created by %s, ended by %s), snapshot (low %d, high %d, running %s), me = %d, "
                             "status now: creator %s, ender %s: got %s, expected %s"
                             % (creator, ender, low, high, sorted(running), me, fate(creator), fate(ender) if ender else "-", got, exp))
    return "%d combinations" % n


# ------------------------------------------------------------------------------------------ Part B

class RefLocks:
    """Independent implementation of the rules on the lab page."""

    def __init__(self):
        self.h, self.q = {}, {}

    def fits(self, t, item, mode):
        return all(o == t or (m == "S" and mode == "S") for o, m in self.h.get(item, {}).items())

    def blockers(self, t, item, mode, ahead):
        b = {o for o, m in self.h.get(item, {}).items() if o != t and "X" in (m, mode)}
        return b | {o for o, m in ahead if o != t and "X" in (m, mode)}

    def graph(self):
        g = {}
        for item, q in self.q.items():
            for i, (t, m) in enumerate(q):
                g[t] = self.blockers(t, item, m, q[:i])
        return g

    def acquire(self, t, item, mode):
        held = self.h.setdefault(item, {})
        q = self.q.setdefault(item, [])
        if held.get(t) == "X" or held.get(t) == mode:
            return "granted"
        upgrade = t in held
        if self.fits(t, item, mode) and (upgrade or not q):
            held[t] = mode
            return "granted"
        at = 0 if upgrade else len(q)
        q.insert(at, (t, mode))
        g, seen, stack = self.graph(), set(), [t]
        while stack:
            for y in g.get(stack.pop(), ()):
                if y == t:
                    q.remove((t, mode))
                    return "deadlock"
                if y not in seen:
                    seen.add(y)
                    stack.append(y)
        return "wait"

    def release_all(self, t):
        out = []
        for item in sorted(set(self.h) | set(self.q)):
            self.h.get(item, {}).pop(t, None)
            q = self.q.setdefault(item, [])
            q[:] = [x for x in q if x[0] != t]
            while q and self.fits(q[0][0], item, q[0][1]):
                w, m = q.pop(0)
                self.h.setdefault(item, {})[w] = m
                out.append((w, item, m))
        return out


def drive(st, ops):
    """Run one sequence of operations on both lock managers and compare every answer."""
    mine, ref, log = st.LockManager(), RefLocks(), []
    for op in ops:
        if op[0] == "end":
            exp, got = ref.release_all(op[1]), mine.release_all(op[1])
            log.append("release_all(%d)" % op[1])
            got = [tuple(x) for x in (got or [])]
        else:
            exp, got = ref.acquire(*op), mine.acquire(*op)
            log.append("acquire(%d, '%s', '%s')" % op)
        need(got == exp, "%s: the last call returned %r, expected %r" % ("; ".join(log[-9:]) if len(log) < 10 else "... " + "; ".join(log[-9:]), got, exp))


def b_basic(st):
    cases = [
        [(1, "a", "S"), (2, "a", "S"), (3, "a", "X"), ("end", 1), ("end", 2)],
        [(1, "a", "X"), (1, "a", "S"), (1, "a", "X"), (2, "a", "S"), ("end", 1)],
        [(1, "a", "X"), (2, "a", "S"), (3, "a", "S"), (4, "a", "X"), ("end", 1), ("end", 2), ("end", 3)],
        [(1, "a", "S"), (2, "a", "X"), (3, "a", "S"), ("end", 1), ("end", 2)],
        [(1, "a", "S"), (1, "a", "X"), (2, "a", "S"), ("end", 1)],
        [(1, "a", "S"), (2, "a", "S"), (1, "a", "X"), ("end", 2)],
        [(1, "a", "S"), (2, "a", "S"), (3, "a", "X"), (1, "a", "X"), ("end", 2), ("end", 1)],
        [(1, "a", "X"), (1, "b", "X"), (2, "b", "S"), (3, "a", "S"), ("end", 1)],
        [(1, "a", "X"), (2, "a", "X"), ("end", 2), ("end", 1), (3, "a", "X")],
    ]
    for c in cases:
        drive(st, c)
    return "%d hand-made sequences: sharing, waiting in order, upgrades, leaving the queue" % len(cases)


def b_deadlock(st):
    cases = [
        [(1, "a", "X"), (2, "b", "X"), (1, "b", "X"), (2, "a", "X"), ("end", 2), ("end", 1)],
        [(1, "a", "S"), (2, "a", "S"), (1, "a", "X"), (2, "a", "X"), ("end", 2)],
        [(1, "a", "X"), (2, "b", "X"), (3, "c", "X"), (1, "b", "S"), (2, "c", "S"), (3, "a", "S"), ("end", 3)],
        [(1, "a", "S"), (2, "a", "X"), (3, "b", "X"), (3, "a", "S"), (1, "b", "S"), ("end", 1)],
        [(1, "a", "X"), (2, "a", "S"), (3, "b", "X"), (1, "b", "X")],
        [(1, "a", "X"), (2, "a", "X"), (3, "a", "X"), (4, "b", "X"), (1, "b", "S"), ("end", 4), ("end", 1)],
    ]
    for c in cases:
        drive(st, c)
    return "two, three and four transactions, upgrades, waiting behind a waiter; no false alarm on chains"


def b_random(st):
    r = random.Random(73)
    dead = 0
    for _ in range(1500):
        ref, ops, waiting = RefLocks(), [], set()
        n, items = r.randint(2, 6), "abcd"[:r.randint(1, 4)]
        for _ in range(r.randint(5, 40)):
            free = [t for t in range(1, n + 1) if t not in waiting]
            if free and r.random() < 0.8:
                op = (r.choice(free), r.choice(items), r.choice("SSX"))
                ops.append(op)
                a = ref.acquire(*op)
                if a == "wait":
                    waiting.add(op[0])
                elif a == "deadlock":
                    dead += 1
                    ops.append(("end", op[0]))
                    waiting -= {g[0] for g in ref.release_all(op[0])}
            else:
                t = r.randint(1, n)
                ops.append(("end", t))
                waiting -= {g[0] for g in ref.release_all(t)} | {t}
        drive(st, ops)
    return "1500 random runs with %d deadlocks" % dead


# ------------------------------------------------------------------------------------------ Part C

class Slow:
    """A session that pauses after each statement, so that functions running side by side really overlap."""

    def __init__(self, pause=0.02, seed=0):
        self._s, self._pause, self._r = pg.Session(DB), pause, random.Random(seed)
        self.retries = 0

    def run(self, sql, timeout=60.0):
        try:
            return self._s.run(sql, timeout)
        except pg.PgError as e:
            self.retries += e.sqlstate in ("40001", "40P01")
            raise
        finally:
            time.sleep(self._pause * self._r.uniform(0.5, 1.5))

    def state(self):
        return pg.value("select state from pg_stat_activity where pid = %d" % self._s.pid, db="postgres")

    def close(self):
        self._s.close()


def side_by_side(jobs, what):
    """Run jobs = [(session, function, [argument tuples])] at the same time; return their results."""
    out, errors = [[] for _ in jobs], []
    gate = threading.Barrier(len(jobs))

    def work(k):
        s, f, calls = jobs[k]
        gate.wait()
        for args in calls:
            try:
                out[k].append(f(s, *args))
            except NotImplementedError as e:
                errors.append(str(e))
                return
            except Exception as e:
                errors.append("%s%s raised %s%s" % (what, args, type(e).__name__, ": %s %s" % (getattr(e, "sqlstate", "") or "", e)))
                return
    ts = [threading.Thread(target=work, args=(k,), daemon=True) for k in range(len(jobs))]
    for t in ts:
        t.start()
    for t in ts:
        t.join(TIMEOUT - 30)
        need(not t.is_alive(), "a call of %s never returned" % what)
    need(not errors, errors[0] if errors else "")
    for s, _, _ in jobs:
        need(s.state() == "idle", "after %s returned, its session is '%s': a transaction was left open" % (what, s.state()))
    return out


def prepare(sql):
    pg.ensure_started()
    pg.recreate_db(DB)
    pg.query(sql, db=DB)


def balances():
    return {int(a): int(b) for a, b in pg.query("select id, balance from account", db=DB)}


ACC = "create table account (id int primary key, balance int not null); insert into account select g, 1000 from generate_series(1, 6) g"


def c5_alone(st):
    prepare(ACC)
    s = Slow(0)
    for args, exp, state in (((1, 2, 300), True, (700, 1300)), ((1, 2, 701), False, (700, 1300)), ((1, 2, 700), True, (0, 2000)),
                             ((2, 1, 2000), True, (2000, 0))):
        got = side_by_side([(s, st.transfer, [args])], "transfer")[0][0]
        b = balances()
        need(got is exp and (b[1], b[2]) == state, "transfer%s returned %r and left balances %s, expected %r and %s" % (args, got, (b[1], b[2]), exp, state))
    s.close()
    return "normal, too little money, down to zero"


def c5_race(st):
    for attempt in range(3):
        prepare(ACC)
        ss = [Slow(seed=i) for i in range(4)]
        res = side_by_side([(s, st.transfer, [(1, 2 + i, 400)]) for i, s in enumerate(ss)], "transfer")
        b, ok = balances(), sum(r[0] is True for r in res)
        need(sum(b.values()) == 6000, "4 clients each take 400 from account 1 (it has 1000): the total is now %d instead of 6000" % sum(b.values()))
        need(min(b.values()) >= 0, "4 clients each take 400 from account 1 (it has 1000): a balance is now %d" % min(b.values()))
        need(ok == 2 and b[1] == 200, "4 clients each take 400 from account 1 (it has 1000): %d calls returned True and %d is left; "
             "exactly 2 can succeed" % (ok, b[1]))
        for s in ss:
            s.close()
    return "4 clients withdraw from one account, 3 times: nothing lost, never negative"


def c5_cross(st):
    prepare(ACC)
    r = random.Random(75)
    ss = [Slow(0.01, seed=i) for i in range(6)]
    plan = [[(*r.sample(range(1, 4), 2), r.randint(1, 400)) for _ in range(8)] for _ in ss]
    res = side_by_side([(s, st.transfer, p) for s, p in zip(ss, plan)], "transfer")
    exp = {i: 1000 for i in range(1, 7)}
    for p, rs in zip(plan, res):
        for (a, b, amount), ok in zip(p, rs):
            need(ok is True or ok is False, "transfer returned %r; it must return True or False" % (ok,))
            if ok:
                exp[a] -= amount
                exp[b] += amount
    need(balances() == exp, "48 transfers in all directions between 3 accounts: balances are %s, but the transfers reported as done add up to %s"
         % (balances(), exp))
    need(min(exp.values()) >= 0, "a balance became negative: %s" % exp)
    for s in ss:
        s.close()
    return "6 clients, 48 transfers in all directions between 3 accounts: every True is in the books, every False is not"


def c5_free(st):
    prepare(ACC)
    holder, s = pg.Session(DB), Slow(0)
    holder.run("begin")
    holder.run("update account set balance = balance - 1 where id = 5")
    problem = []

    def work():
        try:
            side_by_side([(s, st.transfer, [(1, 2, 100)])], "transfer")
        except Wrong as e:
            problem.append(str(e))
    t = threading.Thread(target=work, daemon=True)
    t.start()
    end = time.time() + 20
    waits = False
    while t.is_alive() and time.time() < end and not waits:
        waits = pg.value("select count(*) from pg_stat_activity where datname = '%s' and wait_event_type = 'Lock'" % DB, db="postgres") != "0"
        time.sleep(0.05)
    holder.run("rollback")
    t.join(20)
    need(not waits, "while somebody works on account 5, a transfer from 1 to 2 has to wait: you lock more than you need")
    need(not problem, problem[0] if problem else "")
    need(balances()[2] == 1100, "the transfer was not done")
    holder.close(); s.close()
    return "a transfer does not wait for work on other accounts"


def c6_sign(st):
    for attempt in range(4):
        prepare("create table doctor (name text primary key, on_call boolean not null); "
                "insert into doctor values ('Mira', true), ('Noah', true), ('Olga', true), ('Pavel', false)")
        ss = [Slow(seed=10 + i + attempt) for i in range(3)]
        res = side_by_side([(s, st.sign_off, [(n,)]) for s, n in zip(ss, ("Mira", "Noah", "Olga"))], "sign_off")
        on = {r[0] for r in pg.query("select name from doctor where on_call", db=DB)}
        need(len(on) >= 1, "3 doctors sign off at the same time: nobody is left on call")
        need(len(on) == 1, "3 doctors sign off at the same time: %d are still on call, but only the last one has to stay" % len(on))
        off = {n for n, r in zip(("Mira", "Noah", "Olga"), res) if r[0] is True}
        need(off == {"Mira", "Noah", "Olga"} - on, "sign_off returned True for %s, but off call are %s" % (sorted(off), sorted({"Mira", "Noah", "Olga"} - on)))
        for s in ss:
            s.close()
    s = Slow(0)
    need(side_by_side([(s, st.sign_off, [("Pavel",)])], "sign_off")[0][0] is True, "Pavel is already off call; signing him off leaves one doctor on call, so the answer is True")
    last = on.pop()
    need(side_by_side([(s, st.sign_off, [(last,)])], "sign_off")[0][0] is False, "the last doctor on call was allowed to leave")
    s.close()
    return "3 doctors at once, 4 times: exactly one stays; already off call; the last one"


def c7_book(st):
    for attempt in range(3):
        prepare("create table event (id int primary key, capacity int not null); create table seat (event_id int references event, holder text); "
                "insert into event values (1, 3), (2, 100), (3, 0); insert into seat values (1, 'Asha')")
        ss = [Slow(seed=20 + i + attempt) for i in range(5)]
        res = side_by_side([(s, st.book_seat, [(1, "guest%d" % i)]) for i, s in enumerate(ss)], "book_seat")
        sold = [r[0] for r in pg.query("select holder from seat where event_id = 1", db=DB)]
        need(len(sold) <= 3, "an event with 3 seats, 1 taken, 5 clients at once: %d seats are sold" % len(sold))
        need(len(sold) == 3, "an event with 3 seats, 1 taken, 5 clients at once: only %d seats are sold, 3 were possible" % len(sold))
        yes = {"guest%d" % i for i, r in enumerate(res) if r[0] is True}
        need(yes == set(sold) - {"Asha"}, "book_seat returned True for %s, but seats are held by %s" % (sorted(yes), sorted(set(sold) - {"Asha"})))
        for s in ss:
            s.close()
    s = Slow(0)
    need(side_by_side([(s, st.book_seat, [(3, "x")])], "book_seat")[0][0] is False, "an event with capacity 0 was booked")
    need(side_by_side([(s, st.book_seat, [(2, "O'Neil")])], "book_seat")[0][0] is True, "booking a seat for the holder O'Neil failed")
    need(pg.query("select holder from seat where event_id = 2", db=DB) == [["O'Neil"]], "the holder O'Neil was not stored correctly")
    s.close()
    return "5 clients for 2 free seats, 3 times: exactly 2 get one; full event; a name with a quote"


CHECKS = [
    ("t1", "A1 conflict_graph", t1), ("t2", "A2 serial_order", t2), ("t3", "A3 is_visible", t3),
    ("b1", "B4 LockManager: basics", b_basic), ("b2", "B4 LockManager: deadlocks", b_deadlock), ("b3", "B4 LockManager: random runs", b_random),
    ("c1", "C5 transfer: one client", c5_alone), ("c2", "C5 transfer: one account, many clients", c5_race),
    ("c3", "C5 transfer: all directions", c5_cross), ("c4", "C5 transfer: locks no more than needed", c5_free),
    ("c5", "C6 sign_off: write skew", c6_sign), ("c6", "C7 book_seat: rows that do not exist yet", c7_book),
]


def one(key, path):
    spec = importlib.util.spec_from_file_location("student", path)
    st = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(st)
        detail = next(f for k, _, f in CHECKS if k == key)(st)
        print("OK " + detail)
    except (Wrong, NotImplementedError) as e:
        print("FAIL " + " ".join(str(e).split()))
    except Exception as e:
        tb, where = e.__traceback__, ""
        while tb:
            if os.path.abspath(tb.tb_frame.f_code.co_filename) == os.path.abspath(path):
                where = " (line %d of your file)" % tb.tb_lineno
            tb = tb.tb_next
        print("FAIL %s: %s%s" % (type(e).__name__, " ".join(str(e).split()), where))
    sys.stdout.flush()
    os._exit(0)                                              # do not wait for sessions or threads that hang


def main():
    if len(sys.argv) > 3 and sys.argv[1] == "--one":
        one(sys.argv[2], sys.argv[3])
    path = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "lab7_student.py"))
    if not os.path.exists(path):
        print("no such file: " + path)
        return 2
    pg.ensure_started()
    failed = 0
    for key, title, _ in CHECKS:
        try:
            r = subprocess.run([sys.executable, "-B", os.path.abspath(__file__), "--one", key, path], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=TIMEOUT)
            lines = [x for x in r.stdout.splitlines() if x.startswith(("OK ", "FAIL "))]
            line = lines[-1] if lines else "FAIL the check crashed: " + (r.stderr.strip().splitlines() or ["?"])[-1]
        except subprocess.TimeoutExpired:
            line = "FAIL stopped after %d s: an endless loop, or a lock that is never released" % TIMEOUT
        ok = line.startswith("OK ")
        failed += not ok
        print(("[%s] %s: %s" % ("PASS" if ok else "FAIL", title, line.split(" ", 1)[1])).encode("ascii", "replace").decode(), flush=True)
    pg.query("drop database if exists %s with (force)" % DB, db="postgres")
    print("RESULT: " + ("SOME FAILED" if failed else "ALL PASS"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
