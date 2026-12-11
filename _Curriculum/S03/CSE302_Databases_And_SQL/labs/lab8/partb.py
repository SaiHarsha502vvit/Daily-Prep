#!/usr/bin/env python3
"""Lab 8, Part B: crash the real server on a scripted mixture of transactions, and read the WAL of one update.

Usage:  python partb.py run      play the scenario, pull the plug, restart, print what survived (do this AFTER you wrote
                                 your prediction in lab8_prediction.txt)
        python partb.py wal      update two rows after a checkpoint and print the WAL records of each update
        python partb.py script   print the scenario step by step (what the grader plays; no server needed)
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import pgcourse as pg  # noqa: E402

DB = "lab8b"

SCRIPT = [
    "A  autocommit:                 insert (1, 'a')",
    "B  begin; insert (2, 'b'); insert (3, 'c'); commit",
    "C  begin; insert (4, 'd'); insert (5, 'e')                      (stays open)",
    "A  begin; insert (6, 'f'); rollback",
    "A  autocommit:                 insert (7, 'g')",
    "-  CHECKPOINT",
    "C  insert (8, 'h')                                              (C is still open)",
    "D  begin; update note = 'A2' where id = 1                       (stays open)",
    "A  autocommit:                 insert (9, 'i')",
    "-  power failure (pgcourse.py crash), then restart",
]


def scenario():
    """Play SCRIPT. Returns what is true after the restart."""
    pg.ensure_started()
    pg.recreate_db(DB)
    q = lambda sql: pg.query(sql, db=DB)
    q("create extension pageinspect")
    q("create table ledger (id int primary key, note text)")
    q("insert into ledger values (1, 'a')")
    b = pg.Session(DB, "B")
    b.run("begin"); b.run("insert into ledger values (2, 'b')"); b.run("insert into ledger values (3, 'c')"); b.run("commit")
    c = pg.Session(DB, "C")
    c.run("begin"); c.run("insert into ledger values (4, 'd')"); c.run("insert into ledger values (5, 'e')")
    a = pg.Session(DB, "A")
    a.run("begin"); a.run("insert into ledger values (6, 'f')"); a.run("rollback")
    q("insert into ledger values (7, 'g')")
    q("checkpoint")
    c.run("insert into ledger values (8, 'h')")
    d = pg.Session(DB, "D")
    d.run("begin"); d.run("update ledger set note = 'A2' where id = 1")
    q("insert into ledger values (9, 'i')")
    pg.crash()
    pg.start()
    rows = q("select id, note from ledger order by id")
    versions = q("select count(*) from heap_page_items(get_raw_page('ledger', 0)) where t_xmin is not null")[0][0]
    return {"survivors": ",".join(r[0] for r in rows), "note_of_1": dict(rows).get("1"), "versions_on_page": versions}


def wal_facts():
    """Two updates after a checkpoint: does the record of each carry a full-page image?"""
    pg.ensure_started()
    pg.recreate_db(DB + "w")
    db = DB + "w"
    q = lambda sql: pg.query(sql, db=db)
    q("create extension pg_walinspect")
    q("create table t (id int primary key, v int)")
    q("insert into t select g, 0 from generate_series(1, 100) g")
    q("vacuum t")
    q("checkpoint")
    out = []
    for i in (1, 2):
        a = pg.value("select pg_current_wal_insert_lsn()", db=db)
        q("update t set v = v + 1 where id = %d" % i)
        b = pg.value("select pg_current_wal_insert_lsn()", db=db)
        recs = q("select resource_manager, record_type, record_length, fpi_length from pg_get_wal_records_info('%s', '%s') order by start_lsn" % (a, b))
        out.append(recs)
    return out


def main(argv):
    cmd = argv[1] if len(argv) > 1 else ""
    if cmd == "script":
        print("\n".join(SCRIPT))
    elif cmd == "run":
        r = scenario()
        print("rows that survived the crash: ids %s" % r["survivors"])
        print("note of row 1: %s" % r["note_of_1"])
        print("row versions physically on page 0 after the restart: %s" % r["versions_on_page"])
    elif cmd == "wal":
        for n, recs in enumerate(wal_facts(), 1):
            print("update %d:" % n)
            for rm, rt, length, fpi in recs:
                print("   %s/%s: %s bytes, of which page image: %s" % (rm, rt, length, fpi))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
