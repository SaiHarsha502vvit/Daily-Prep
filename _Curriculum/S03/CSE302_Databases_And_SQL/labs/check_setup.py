#!/usr/bin/env python3
"""Checks that your machine can run the B3-DB labs.  Usage: python check_setup.py   (must end with RESULT: ALL PASS)"""
import sys

import pgcourse as pg

failed = 0


def check(title, ok, detail=""):
    global failed
    failed += not ok
    print("[%s] %s%s" % ("PASS" if ok else "FAIL", title, ": " + str(detail) if detail != "" else ""))


def main():
    check("Python 3.10 or newer", sys.version_info >= (3, 10), sys.version.split()[0])
    pg.ensure_started()
    major = int(pg.value("show server_version_num")) // 10000
    check("PostgreSQL 15 or newer", major >= 15, pg.value("show server_version"))
    pg.recreate_db("setup_check")
    rows = pg.query("select 1, null::int, 'a b', E'two\\nlines', 'Jörg' union all select 2, 5, '', 'x', '日本'", db="setup_check")
    check("values, NULL and empty string arrive unchanged",
          rows == [["1", None, "a b", "two\nlines", "Jörg"], ["2", "5", "", "x", "日本"]], rows if rows[0][1] is not None else "")
    try:
        pg.query("select 1/0", db="setup_check")
        check("errors carry their SQLSTATE", False, "no error raised")
    except pg.PgError as e:
        check("errors carry their SQLSTATE", e.sqlstate == "22012", "%s %s" % (e.sqlstate, e))
    pg.query("create table t (id int primary key, v int); insert into t values (1, 10), (2, 20)", db="setup_check")
    a, b = pg.Session("setup_check", "A"), pg.Session("setup_check", "B")
    a.run("begin")
    a.run("update t set v = v + 1 where id = 1")
    check("session B does not see A's uncommitted update", b.run("select v from t where id = 1") == [["10"]])
    waiting = b.start("update t set v = v * 2 where id = 1 returning v")
    check("session B blocks on the row A has locked", waiting.blocked())
    a.run("commit")
    check("after A commits, B continues on the new value", waiting.result() == [["22"]])
    try:
        b.run("insert into t values (1, 0)")
        check("a session survives an error", False)
    except pg.PgError as e:
        check("a session survives an error", e.sqlstate == "23505" and b.run("select count(*) from t") == [["2"]], e.sqlstate)
    a.close()
    b.close()
    nodes = [n["Node Type"] for n in pg.plan_nodes(pg.explain("select * from t where id = 1", db="setup_check"))]
    check("execution plans can be read", len(nodes) == 1, nodes)
    pg.query("create extension pageinspect; create extension pg_buffercache", db="setup_check")
    check("pages can be inspected", pg.value("select count(*) from heap_page_items(get_raw_page('t', 0))", db="setup_check") == "5",
          "5 row versions for 2 rows: 2 inserted, 2 written by updates, 1 left by the rejected insert")
    pg.query("drop database setup_check with (force)", db="postgres")
    print("RESULT: " + ("SOME FAILED" if failed else "ALL PASS"))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
