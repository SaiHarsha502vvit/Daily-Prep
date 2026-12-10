#!/usr/bin/env python3
"""Every number and every live run in lecture L12.

Usage:  python demo_l12.py <versions|rule|repeat|report|lostrr|skew|matrix|recheck|innocent|vacuum|readonly>
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import pgcourse as pg  # noqa: E402

DB = "l12"
RC, RR, SER = "read committed", "repeatable read", "serializable"


def fresh(sql):
    pg.ensure_started()
    pg.recreate_db(DB)
    pg.query(sql, db=DB)


ACCOUNTS = "create table account (id int primary key, owner text, balance int); insert into account values (1,'Asha',1000),(2,'Ben',1000)"
DOCTORS = "create table doctor (name text primary key, on_call boolean); insert into doctor values ('Mira', true), ('Noah', true)"


def say(who, what, result=""):
    print(("  %-2s %-66s%s" % (who, what, ("-> " + str(result)) if result != "" else "")).rstrip())


def begin(s, level):
    s.run("begin transaction isolation level " + level)


def attempt(f):
    """Run f(); return 'ok' or the error's code."""
    try:
        f()
        return "ok"
    except pg.PgError as e:
        return e.sqlstate


ITEMS = """select lp, t_xmin::text::bigint, t_xmax::text::bigint, t_ctid,
                  (heap_tuple_infomask_flags(t_infomask, t_infomask2)).raw_flags::text
           from heap_page_items(get_raw_page('account', 0)) where t_xmin is not null order by lp"""


def versions():
    fresh(ACCOUNTS + "; create extension pageinspect")
    a = pg.Session(DB, "A")
    base = int(pg.query("select min(xmin::text::bigint) from account", db=DB)[0][0])

    def rel(x):
        return "0" if x == "0" else "x%d" % (int(x) - base)

    def dump(title):
        print(title)
        for lp, xmin, xmax, ctid, _ in pg.query(ITEMS, db=DB):
            bal = a.run("select balance from account where ctid = '(0,%s)'" % lp)
            print("  slot %s  created by %-3s ended by %-3s next version %-6s  a new query %s"
                  % (lp, rel(xmin), rel(xmax), ctid, "sees it: %s" % bal[0][0] if bal else "does not see it"))
    dump("after the insert (transaction numbers shown relative to the inserting one, x0):")
    pg.query("update account set balance = 900 where id = 1", db=DB)
    dump("after a committed update of account 1 to 900:")
    b = pg.Session(DB, "B")
    b.run("begin"); b.run("update account set balance = 0 where id = 1"); b.run("rollback")
    dump("after another update to 0 that was rolled back:")
    a.close(); b.close()


def rule():
    """Evaluate the visibility rule by hand and compare with what the server shows."""
    fresh(ACCOUNTS + "; create extension pageinspect")
    r, w1, w2 = pg.Session(DB, "R"), pg.Session(DB, "W1"), pg.Session(DB, "W2")
    w1.run("begin"); w1.run("update account set balance = 900 where id = 1")                       # still running
    w2.run("begin"); w2.run("update account set balance = 1500 where id = 2"); w2.run("commit")    # finished
    begin(r, RR)
    snap = r.run("select pg_current_snapshot()")[0][0]
    xmin, xmax, running = snap.split(":")
    running = {int(x) for x in running.split(",") if x}
    print("snapshot: everything below %s is finished, %s and above has not started, still running: %s"
          % ("S", "S+%d" % (int(xmax) - int(xmin)), ["S+%d" % (x - int(xmin)) for x in sorted(running)]))
    status = {}

    def committed_before(x):
        if x >= int(xmax) or x in running:
            return False
        if x not in status:
            status[x] = pg.value("select pg_xact_status('%d'::xid8)" % x, db=DB) == "committed"
        return status[x]
    w1.run("commit")                                                                                # too late for R's snapshot
    seen = []
    for lp, t_xmin, t_xmax, ctid, _ in pg.query(ITEMS, db=DB):
        created = committed_before(int(t_xmin))
        ended = t_xmax != "0" and committed_before(int(t_xmax))
        visible = created and not ended
        if visible:
            seen.append("(0,%s)" % lp)
        print("  slot %s: created before the snapshot: %-5s  ended before the snapshot: %-5s  visible: %s" % (lp, created, ended, visible))
    real = [x[0] for x in r.run("select ctid from account order by ctid")]
    print("the server shows session R exactly slots %s; the rule gives %s: %s" % (real, seen, "equal" if real == seen else "DIFFERENT"))
    r.run("commit")
    for s in (r, w1, w2):
        s.close()


def repeat():
    for level in (RC, RR):
        fresh(ACCOUNTS)
        a, b = pg.Session(DB, "A"), pg.Session(DB, "B")
        print(level + ":")
        begin(a, level)
        say("A", "select balance of account 1", a.run("select balance from account where id = 1")[0][0])
        b.run("update account set balance = 300 where id = 1"); say("B", "update it to 300; commit")
        say("A", "the same select again", a.run("select balance from account where id = 1")[0][0])
        a.run("commit")
        say("A", "commit; the same select in a new transaction", a.run("select balance from account where id = 1")[0][0])
        a.close(); b.close()


def report():
    for level in (RC, RR):
        fresh(ACCOUNTS)
        a, b = pg.Session(DB, "A"), pg.Session(DB, "B")
        begin(a, level)
        x = int(a.run("select balance from account where id = 1")[0][0])
        b.run("begin"); b.run("update account set balance = balance - 400 where id = 1")
        b.run("update account set balance = balance + 400 where id = 2"); b.run("commit")
        y = int(a.run("select balance from account where id = 2")[0][0])
        a.run("commit")
        print("%-16s report reads account 1: %d, a transfer of 400 commits, report reads account 2: %d, total %d" % (level + ":", x, y, x + y))
        a.close(); b.close()


def lostrr():
    fresh(ACCOUNTS)
    a, b = pg.Session(DB, "A"), pg.Session(DB, "B")
    begin(a, RR); begin(b, RR)
    ra = int(a.run("select balance from account where id = 1")[0][0]); say("A", "select balance", ra)
    rb = int(b.run("select balance from account where id = 1")[0][0]); say("B", "select balance", rb)
    a.run("update account set balance = %d where id = 1" % (ra - 100)); a.run("commit"); say("A", "update to %d; commit" % (ra - 100))
    try:
        b.run("update account set balance = %d where id = 1" % (rb - 200))
        say("B", "update to %d" % (rb - 200), "ok")
    except pg.PgError as e:
        say("B", "update to %d" % (rb - 200), "ERROR %s: %s" % (e.sqlstate, e))
    b.run("rollback")
    begin(b, RR); rb = int(b.run("select balance from account where id = 1")[0][0])
    say("B", "rollback; start again from the beginning: select balance", rb)
    b.run("update account set balance = %d where id = 1" % (rb - 200)); b.run("commit"); say("B", "update to %d; commit" % (rb - 200))
    a.close(); b.close()


def skew_run(level, lock="", narrate=True):
    fresh(DOCTORS)
    a, b = pg.Session(DB, "A"), pg.Session(DB, "B")
    out = []
    begin(a, level); begin(b, level)
    count = "select count(*) from (select * from doctor where on_call %s) d" % lock
    na = a.run(count)[0][0]
    p = b.start(count)
    if p.blocked():
        if narrate:
            say("A", "how many are on call? (%s)" % lock, na); say("B", "how many are on call? (%s)" % lock, "waits")
        a.run("update doctor set on_call = false where name = 'Mira'"); a.run("commit")
        if narrate:
            say("A", "2, so Mira may leave; commit")
        try:
            nb = p.result()[0][0]
            if narrate:
                say("B", "the count returns", nb)
            if int(nb) >= 2:
                b.run("update doctor set on_call = false where name = 'Noah'")
            b.run("commit")
        except pg.PgError as e:
            out.append(e.sqlstate); b.run("rollback")
    else:
        nb = p.result()[0][0]
        if narrate:
            say("A", "how many are on call?", na); say("B", "how many are on call?", nb)
        for name, s, who in (("A", a, "Mira"), ("B", b, "Noah")):
            def leave():
                s.run("update doctor set on_call = false where name = '%s'" % who)
            r = attempt(leave)
            if r != "ok":
                out.append(r)
        for name, s, who in (("A", a, "Mira"), ("B", b, "Noah")):
            try:
                s.run("commit")
                if narrate:
                    say(name, "at least 2, so %s may leave; commit" % who, "ok")
            except pg.PgError as e:
                out.append(e.sqlstate)
                if narrate:
                    say(name, "%s wants to leave; commit" % who, "ERROR %s: %s" % (e.sqlstate, e))
    left = int(pg.value("select count(*) from doctor where on_call", db=DB))
    a.close(); b.close()
    return left, out


def skew():
    print("rule of the hospital: at least one doctor stays on call. " + RR + ":")
    print("  doctors still on call: %d" % skew_run(RR)[0])
    print(SER + ":")
    print("  doctors still on call: %d" % skew_run(SER)[0])
    print(RC + " with a row lock on everything the decision depends on:")
    print("  doctors still on call: %d" % skew_run(RC, "for update")[0])


# ------------------------------------------------------------------------------------- the anomaly table, by experiment

def verdict(bad, codes):
    return "HAPPENS" if bad else ("error " + codes[0] if codes else "prevented")


def a_dirty(level):
    fresh(ACCOUNTS)
    a, b = pg.Session(DB), pg.Session(DB)
    a.run("begin"); a.run("update account set balance = 0 where id = 1")
    begin(b, level); v = b.run("select balance from account where id = 1")[0][0]
    a.run("rollback"); b.run("commit"); a.close(); b.close()
    return verdict(v == "0", [])


def a_nonrepeatable(level):
    fresh(ACCOUNTS)
    a, b = pg.Session(DB), pg.Session(DB)
    begin(a, level); x = a.run("select balance from account where id = 1")
    b.run("update account set balance = 300 where id = 1")
    y = a.run("select balance from account where id = 1"); a.run("commit"); a.close(); b.close()
    return verdict(x != y, [])


def a_phantom(level):
    fresh(ACCOUNTS)
    a, b = pg.Session(DB), pg.Session(DB)
    begin(a, level); x = a.run("select count(*) from account where balance > 500")
    b.run("insert into account values (3, 'Chen', 800)")
    y = a.run("select count(*) from account where balance > 500"); a.run("commit"); a.close(); b.close()
    return verdict(x != y, [])


def a_lost(level):
    fresh(ACCOUNTS)
    a, b = pg.Session(DB), pg.Session(DB)
    codes = []
    begin(a, level); begin(b, level)
    x = int(a.run("select balance from account where id = 1")[0][0]); y = int(b.run("select balance from account where id = 1")[0][0])
    a.run("update account set balance = %d where id = 1" % (x - 100)); a.run("commit")
    for q in ("update account set balance = %d where id = 1" % (y - 200), "commit"):
        r = attempt(lambda: b.run(q))
        if r != "ok":
            codes.append(r)
    final = int(pg.value("select balance from account where id = 1", db=DB)); a.close(); b.close()
    return verdict(final == 800, codes)


def a_skew(level):
    left, codes = skew_run(level, narrate=False)
    return verdict(left == 0, codes)


def matrix():
    rows = [("dirty read", a_dirty), ("non-repeatable read", a_nonrepeatable), ("phantom (same query, new row)", a_phantom),
            ("lost update (read, compute, write)", a_lost), ("write skew", a_skew)]
    print("%-36s %-18s %-18s %s" % ("anomaly", RC, RR, SER))
    for name, f in rows:
        print("%-36s %-18s %-18s %s" % (name, f(RC), f(RR), f(SER)))


def recheck():
    """READ COMMITTED: an update that waited re-checks only the row it waited for."""
    for level in (RC, RR):
        fresh("create table page (id int primary key, hits int); insert into page values (1, 9), (2, 10)")
        a, b = pg.Session(DB, "A"), pg.Session(DB, "B")
        print(level + ": pages have 9 and 10 hits")
        a.run("begin"); a.run("update page set hits = hits + 1"); say("A", "hits = hits + 1 for both pages (not committed): 10 and 11")
        begin(b, level)
        p = b.start("with d as (delete from page where hits = 10 returning id) select count(*) from d")
        say("B", "delete from page where hits = 10", "waits" if p.blocked() else "runs")
        a.run("commit"); say("A", "commit")
        try:
            say("B", "rows deleted", p.result()[0][0]); b.run("commit")
        except pg.PgError as e:
            say("B", "fails", "ERROR %s: %s" % (e.sqlstate, e)); b.run("rollback")
        a.close(); b.close()


def vacuum():
    def size():
        return int(pg.value("select pg_relation_size('counter') / 8192", db=DB))

    def rounds(k):
        for _ in range(k):
            pg.query("update counter set n = n + 1", db=DB)
            pg.query("vacuum counter", db=DB)
    for old_reader in (False, True):
        fresh("create table counter (id int primary key, n int); insert into counter select g, 0 from generate_series(1, 1000) g")
        pg.query("vacuum counter", db=DB)
        first = size()
        r = pg.Session(DB, "R")
        if old_reader:
            begin(r, RR); r.run("select count(*) from counter")
        rounds(50)
        print("%-58s %2d -> %3d pages" % ("50 rounds of update and vacuum, %s:" % ("one old open reader" if old_reader else "no old reader"), first, size()))
        if old_reader:
            r.run("commit")
            pg.query("vacuum counter", db=DB)
            print("%-58s       %3d pages" % ("  the reader ends, vacuum again:", size()))
            rounds(50)
            print("%-58s       %3d pages" % ("  50 more rounds use the freed space:", size()))
            pg.query("vacuum full counter", db=DB)
            print("%-58s       %3d pages" % ("  vacuum full (rewrites the table, locks everyone out):", size()))
        r.close()


def innocent():
    """SERIALIZABLE remembers what was read. If it has to remember coarsely, bystanders are cancelled."""
    for title, groups, index in (("no index", 1000, False), ("index, 200 rows per group", 100, True), ("index, 20 rows per group", 1000, True)):
        fresh("create table note (grp int, v int); insert into note select g %% %d, g from generate_series(1, 20000) g" % groups)
        if index:
            pg.query("create index on note (grp)", db=DB)
        pg.query("analyze note", db=DB)
        last = groups - 1
        a, b = pg.Session(DB, "A"), pg.Session(DB, "B")
        begin(a, SER); begin(b, SER)
        for s, g in ((a, 1), (b, last)):
            s.run("select sum(v) from note where grp = %d" % g)
        coarse = pg.value("select count(*) from pg_locks where mode = 'SIReadLock' and locktype = 'relation' and relation = 'note'::regclass", db=DB)
        codes = []
        for s, g in ((a, 1), (b, last)):
            codes.append(attempt(lambda: s.run("insert into note values (%d, 0)" % g)))
        for k, s in enumerate((a, b)):
            r = attempt(lambda: s.run("commit"))
            codes[k] = r if codes[k] == "ok" else codes[k]
        print("%-26s reads remembered as %-22s A: %s, B: %s" % (title + ":", "the whole table;" if coarse != "0" else "single pages or rows;", codes[0], codes[1]))
        a.close(); b.close()


def readonly():
    """Plain readers and a writer do not wait for each other, at any level."""
    fresh(ACCOUNTS)
    a, b = pg.Session(DB, "A"), pg.Session(DB, "B")
    a.run("begin"); a.run("update account set balance = balance + 1"); say("A", "update every row (not committed)")
    for level in (RC, RR, SER):
        begin(b, level)
        p = b.start("select sum(balance) from account")
        say("B", "%s: select sum(balance)" % level, "waits" if p.blocked() else p.result()[0][0])
        b.run("commit")
    a.run("commit"); a.close(); b.close()


COMMANDS = dict(versions=versions, rule=rule, repeat=repeat, report=report, lostrr=lostrr, skew=skew, matrix=matrix, recheck=recheck,
                innocent=innocent, vacuum=vacuum, readonly=readonly)

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        sys.exit(2)
    COMMANDS[sys.argv[1]]()
