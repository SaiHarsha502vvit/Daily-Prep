#!/usr/bin/env python3
"""Every number and every live run in lecture L11.

Usage:  python demo_l11.py <lost|fixes|interleave|conflicts|twopl|blind|rowlock|deadlock|order|phantom|queue|dirty>

The first group of commands (interleave, conflicts, twopl, blind) only computes; the others run two or more live
PostgreSQL sessions on the course server.
"""
import itertools
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import pgcourse as pg  # noqa: E402

DB = "l11"


# ---------------------------------------------------------------------------------------------- live sessions

def setup():
    pg.ensure_started()
    pg.recreate_db(DB)
    pg.query("create table account (id int primary key, owner text, balance int not null); "
             "insert into account values (1, 'Asha', 1000), (2, 'Ben', 1000)", db=DB)


def balance(i):
    return int(pg.value("select balance from account where id = %d" % i, db=DB))


def say(who, what, result=""):
    print(("  %-2s %-62s%s" % (who, what, ("-> " + str(result)) if result != "" else "")).rstrip())


def lost():
    setup()
    a, b = pg.Session(DB, "A"), pg.Session(DB, "B")
    print("Asha has 1000. Session A withdraws 100, session B withdraws 200, both by read, compute, write:")
    a.run("begin"); b.run("begin")
    ra = int(a.run("select balance from account where id = 1")[0][0])
    say("A", "begin; select balance", ra)
    rb = int(b.run("select balance from account where id = 1")[0][0])
    say("B", "begin; select balance", rb)
    a.run("update account set balance = %d where id = 1" % (ra - 100)); a.run("commit")
    say("A", "update set balance = %d; commit" % (ra - 100))
    b.run("update account set balance = %d where id = 1" % (rb - 200)); b.run("commit")
    say("B", "update set balance = %d; commit" % (rb - 200))
    print("final balance %d, but 300 was paid out: it should be 700" % balance(1))
    a.close(); b.close()


def fixes():
    setup()
    a, b = pg.Session(DB, "A"), pg.Session(DB, "B")
    print("fix 1, let the database do the arithmetic:")
    a.run("begin"); b.run("begin")
    a.run("update account set balance = balance - 100 where id = 1")
    say("A", "update set balance = balance - 100")
    p = b.start("update account set balance = balance - 200 where id = 1")
    say("B", "update set balance = balance - 200", "waits" if p.blocked() else "runs")
    a.run("commit"); say("A", "commit")
    p.result(); b.run("commit"); say("B", "continues on the new value; commit")
    print("final balance %d" % balance(1))
    pg.query("update account set balance = 1000", db=DB)
    print("fix 2, lock the row when reading it:")
    a.run("begin"); b.run("begin")
    ra = int(a.run("select balance from account where id = 1 for update")[0][0])
    say("A", "select balance ... for update", ra)
    p = b.start("select balance from account where id = 1 for update")
    say("B", "select balance ... for update", "waits" if p.blocked() else "runs")
    a.run("update account set balance = %d where id = 1" % (ra - 100)); a.run("commit")
    say("A", "update set balance = %d; commit" % (ra - 100))
    rb = int(p.result()[0][0])
    say("B", "the waiting select returns", rb)
    b.run("update account set balance = %d where id = 1" % (rb - 200)); b.run("commit")
    say("B", "update set balance = %d; commit" % (rb - 200))
    print("final balance %d" % balance(1))
    a.close(); b.close()


def rowlock():
    setup()
    a, b, c = pg.Session(DB, "A"), pg.Session(DB, "B"), pg.Session(DB, "C")
    a.run("begin"); a.run("update account set balance = 900 where id = 1")
    say("A", "begin; update account 1 to 900 (not committed)")
    say("B", "select balance of account 1", b.run("select balance from account where id = 1")[0][0])
    p = b.start("update account set balance = balance + 1 where id = 1")
    say("B", "update account 1", "waits" if p.blocked() else "runs")
    q = c.start("update account set balance = balance + 1 where id = 2")
    say("C", "update account 2", "waits" if q.blocked() else "runs")
    q.result()
    print("who waits for whom:")
    for r in pg.query("""select case w.pid when %d then 'B' end, l.locktype, l.mode,
                                (select string_agg(case x when %d then 'A' else x::text end, ',') from unnest(pg_blocking_pids(w.pid)) x)
                         from pg_stat_activity w join pg_locks l on l.pid = w.pid and not l.granted where w.datname = '%s'"""
                      % (b.pid, a.pid, DB), db=DB):
        print("  session %s waits for a %s lock (%s) held by %s" % tuple(r))
    print("locks on the table itself that A and B hold:")
    for r in pg.query("""select case pid when %d then 'A' when %d then 'B' end s, relation::regclass, mode from pg_locks
                         where pid in (%d, %d) and locktype = 'relation' and relation = 'account'::regclass order by 1, 3"""
                      % (a.pid, b.pid, a.pid, b.pid), db=DB):
        print("  %s  %-10s %s" % tuple(r))
    a.run("rollback"); p.result()
    say("A", "rollback")
    say("B", "its update runs on the old value", balance(1))
    for s in (a, b, c):
        s.close()


def deadlock():
    setup()
    a, b = pg.Session(DB, "A"), pg.Session(DB, "B")
    print("A moves 100 from account 1 to 2; B moves 50 from account 2 to 1:")
    a.run("begin"); b.run("begin")
    a.run("update account set balance = balance - 100 where id = 1"); say("A", "takes 100 from account 1 (locks row 1)")
    b.run("update account set balance = balance - 50 where id = 2"); say("B", "takes 50 from account 2 (locks row 2)")
    pa = a.start("update account set balance = balance + 100 where id = 2")
    say("A", "adds 100 to account 2", "waits for B" if pa.blocked() else "runs")
    pb = b.start("update account set balance = balance + 50 where id = 1")
    say("B", "adds 50 to account 1: now each waits for the other")
    outcome = {}
    for name, s, p in (("A", a, pa), ("B", b, pb)):
        try:
            p.result(30)
            outcome[name] = "ok"
        except pg.PgError as e:
            outcome[name] = "%s %s" % (e.sqlstate, e)
    errors = [v for v in outcome.values() if v != "ok"]
    print("after deadlock_timeout (%s) the server ends %d of the 2 transactions: %s" % (pg.value("show deadlock_timeout", db=DB), len(errors), errors[0]))
    a.run("commit"); b.run("commit")
    print("the other one committed; the sum of both balances is still %d" % (balance(1) + balance(2)))
    a.close(); b.close()


def order():
    setup()
    a, b = pg.Session(DB, "A"), pg.Session(DB, "B")
    print("the same two transfers, both touching the smaller id first:")
    a.run("begin"); b.run("begin")
    a.run("update account set balance = balance - 100 where id = 1"); say("A", "account 1")
    p = b.start("update account set balance = balance + 50 where id = 1")
    say("B", "account 1", "waits for A, holding nothing A needs" if p.blocked() else "runs")
    a.run("update account set balance = balance + 100 where id = 2"); a.run("commit"); say("A", "account 2; commit")
    p.result(); b.run("update account set balance = balance - 50 where id = 2"); b.run("commit"); say("B", "continues; account 2; commit")
    print("balances %d and %d, no deadlock" % (balance(1), balance(2)))
    a.close(); b.close()


def phantom():
    pg.ensure_started(); pg.recreate_db(DB)
    pg.query("create table seat (event int, holder text); insert into seat values (7, 'Asha'), (7, 'Ben')", db=DB)
    a, b = pg.Session(DB, "A"), pg.Session(DB, "B")
    print("an event has 3 seats, 2 are taken; both sessions lock all the rows they see:")
    for n, s in (("A", a), ("B", b)):
        s.run("begin")
    rows = a.run("select holder from seat where event = 7 for update")
    say("A", "select ... where event = 7 for update", "%d rows, so one seat is free" % len(rows))
    p = b.start("insert into seat values (7, 'Chen')")
    say("B", "insert a third holder", "waits" if p.blocked() else "runs: no existing row is touched")
    p.result(); b.run("commit"); say("B", "commit")
    a.run("insert into seat values (7, 'Dana')"); a.run("commit"); say("A", "insert its own holder; commit")
    print("seats sold: %s of 3" % pg.value("select count(*) from seat where event = 7", db=DB))
    a.close(); b.close()


def job_queue():
    pg.ensure_started(); pg.recreate_db(DB)
    pg.query("create table job (id int primary key, state text default 'new'); insert into job select g from generate_series(1, 6) g", db=DB)
    take = "update job set state = 'taken' where id in (select id from job where state = 'new' order by id limit 2 for update %s) returning id"
    for mode in ("", "skip locked"):
        pg.query("update job set state = 'new'", db=DB)
        a, b = pg.Session(DB, "A"), pg.Session(DB, "B")
        a.run("begin"); b.run("begin")
        ids = sorted(int(r[0]) for r in a.run(take % mode))
        say("A", ("takes 2 jobs (for update %s" % mode).strip() + ")", ids)
        p = b.start(take % mode)
        if p.blocked():
            say("B", ("takes 2 jobs (for update %s" % mode).strip() + ")", "waits")
            a.run("commit"); say("A", "commit")
            say("B", "gets", sorted(int(r[0]) for r in p.result()))
        else:
            say("B", ("takes 2 jobs (for update %s" % mode).strip() + ")", sorted(int(r[0]) for r in p.result()))
            a.run("commit")
        b.run("commit")
        a.close(); b.close()


def dirty():
    setup()
    a, b = pg.Session(DB, "A"), pg.Session(DB, "B")
    a.run("begin"); a.run("update account set balance = 0 where id = 1"); say("A", "begin; update account 1 to 0 (not committed)")
    b.run("begin transaction isolation level read uncommitted")
    say("B", "read uncommitted: select balance", b.run("select balance from account where id = 1")[0][0])
    a.run("rollback"); b.run("commit"); say("A", "rollback")
    a.close(); b.close()


# ---------------------------------------------------------------------------------------------- schedules on paper

def merges(a, b):
    """All interleavings of two lists that keep the order inside each list."""
    n, m = len(a), len(b)
    for pos in itertools.combinations(range(n + m), n):
        out, i, j = [], 0, 0
        for k in range(n + m):
            if i < n and pos[i] == k:
                out.append(a[i]); i += 1
            else:
                out.append(b[j]); j += 1
        yield out


# An operation is (transaction, 'r' or 'w', item). A transaction's writes are computed from its own last read.
T1 = [(1, "r", "A"), (1, "w", "A"), (1, "r", "B"), (1, "w", "B")]      # move 100 from A to B
T2 = [(2, "r", "A"), (2, "w", "A"), (2, "r", "B"), (2, "w", "B")]      # add 10 percent to both
F = {(1, "A"): lambda v: v - 100, (1, "B"): lambda v: v + 100, (2, "A"): lambda v: v + v // 10, (2, "B"): lambda v: v + v // 10}


def execute(schedule, start=(1000, 1000)):
    db, local = {"A": start[0], "B": start[1]}, {}
    for t, op, x in schedule:
        if op == "r":
            local[t, x] = db[x]
        else:
            db[x] = F[t, x](local[t, x])
    return db["A"], db["B"]


def conflict_edges(schedule):
    return {(a[0], b[0]) for i, a in enumerate(schedule) for b in schedule[i + 1:]
            if a[0] != b[0] and a[2] == b[2] and "w" in (a[1], b[1])}


def acyclic(edges):
    edges = set(edges)
    while edges:
        free = {a for a, b in edges} - {b for a, b in edges}
        if not free:
            return False
        edges = {(a, b) for a, b in edges if a not in free}
    return True


def show(s):
    return " ".join("%s%d(%s)" % (op, t, x) for t, op, x in s)


def interleave():
    print("T1: move 100 from A to B.  T2: add 10 percent to A and to B.  Start: A = 1000, B = 1000")
    s12, s21 = execute(T1 + T2), execute(T2 + T1)
    print("T1 then T2: A, B = %s   sum %d" % (s12, sum(s12)))
    print("T2 then T1: A, B = %s   sum %d" % (s21, sum(s21)))
    results = {}
    for s in merges(T1, T2):
        results.setdefault(execute(s), []).append(s)
    total = sum(map(len, results.values()))
    good = sum(len(v) for k, v in results.items() if k in (s12, s21))
    print("%d interleavings; %d end like one of the two serial runs, %d do not" % (total, good, total - good))
    for k, v in sorted(results.items(), key=lambda kv: -len(kv[1])):
        print("  A, B = %-13s sum %4d  %2d interleavings%s  e.g. %s" % (k, sum(k), len(v), "  serial result" if k in (s12, s21) else "", show(v[0])))


def conflicts():
    s = [T1[0], T1[1], T2[0], T2[1], T1[2], T1[3], T2[2], T2[3]]
    bad = [T1[0], T1[1], T2[0], T2[1], T2[2], T2[3], T1[2], T1[3]]
    for name, x in (("S1", s), ("S2", bad)):
        e = conflict_edges(x)
        print("%s: %s" % (name, show(x)))
        print("    edges %s  acyclic: %s  result %s" % (sorted("T%d->T%d" % p for p in e), acyclic(e), execute(x)))
    all_s = list(merges(T1, T2))
    ser = {execute(T1 + T2), execute(T2 + T1)}
    cs = [x for x in all_s if acyclic(conflict_edges(x))]
    print("of %d interleavings %d have an acyclic conflict graph; all of those end like a serial run: %s"
          % (len(all_s), len(cs), all(execute(x) in ser for x in cs)))


def allowed(schedule, policy):
    """Could a lock manager have let this order happen?  Returns True if every lock can be held for as long as the policy
    demands without two transactions holding conflicting locks on one item at the same time.

    each   lock for one operation, unlock right after it
    item   lock an item from its first to its last use, then unlock it
    2pl    two-phase: there is one moment (the lock point) at which the transaction holds all its locks
    strict two-phase, and all locks are kept until the transaction's last operation
    Times are the gaps around the operations: operation i happens between gap i and gap i + 1.
    """
    uses, writes, end = {}, set(), {}
    for i, (t, op, x) in enumerate(schedule):
        uses.setdefault((t, x), []).append(i)
        end[t] = i
        if op == "w":
            writes.add((t, x))
    if policy == "each":
        return True                                              # one operation at a time: nothing ever overlaps
    trans = sorted(end)
    choices = itertools.product(range(len(schedule) + 1), repeat=len(trans)) if policy == "2pl" else [(None,) * len(trans)]
    for points in choices:
        point = dict(zip(trans, points))
        hold = {}
        for (t, x), u in uses.items():
            lo, hi = u[0], u[-1] + 1
            if policy == "2pl":
                lo, hi = min(lo, point[t]), max(hi, point[t])
            elif policy == "strict":
                hi = end[t] + 1
            hold[t, x] = (lo, hi)
        if not any(t < o and x == y and ((t, x) in writes or (o, y) in writes) and a < d and c < b
                   for (t, x), (a, b) in hold.items() for (o, y), (c, d) in hold.items()):
            return True
    return False


def twopl():
    all_s = list(merges(T1, T2))
    ser = {execute(T1 + T2), execute(T2 + T1)}
    print("which of the 70 interleavings can happen under each locking rule:")
    sets = {}
    for policy, text in (("each", "lock each operation, unlock after it"), ("item", "lock each item, unlock after its last use"),
                         ("2pl", "two-phase locking"), ("strict", "strict two-phase locking")):
        ok = sets[policy] = [s for s in all_s if allowed(s, policy)]
        wrong = [s for s in ok if execute(s) not in ser]
        print("  %-42s %2d allowed, %2d of them with a wrong result" % (text, len(ok), len(wrong)))
        for s in wrong[:1] if policy == "item" else []:
            print("      wrong: %s" % show(s))
        assert policy in ("each", "item") or all(acyclic(conflict_edges(s)) for s in ok)
    s = next(s for s in sets["2pl"] if s not in sets["strict"])
    print("allowed by two-phase but not by strict locking, for example:\n      %s" % show(s))


def blind():
    s = [(1, "r", "Q"), (2, "w", "Q"), (1, "w", "Q"), (3, "w", "Q")]
    e = conflict_edges(s)
    print("%s" % show(s))
    print("edges %s  acyclic: %s" % (sorted("T%d->T%d" % p for p in e), acyclic(e)))
    print("but T1 reads the initial Q and T3 writes last, exactly as in the serial order T1, T2, T3")


COMMANDS = dict(lost=lost, fixes=fixes, interleave=interleave, conflicts=conflicts, twopl=twopl, blind=blind, rowlock=rowlock,
                deadlock=deadlock, order=order, phantom=phantom, queue=job_queue, dirty=dirty)

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        sys.exit(2)
    COMMANDS[sys.argv[1]]()
