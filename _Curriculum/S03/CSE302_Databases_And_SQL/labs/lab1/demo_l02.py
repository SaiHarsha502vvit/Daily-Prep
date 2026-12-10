#!/usr/bin/env python3
"""Demo for lecture L02 (SQL queries, joins, grouping and NULL).  Usage:  python demo_l02.py <command>

Commands: order  joins  natural  tvl  nulls  fanout  setops  ties  paging
Every command rebuilds database `l02` from data/university.sql.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import pgcourse as pg  # noqa: E402

DB = "l02"


def setup():
    pg.ensure_started()
    pg.recreate_db(DB)
    pg.run_file(os.path.join(HERE, "..", "data", "university.sql"), DB)


def table(sql, header=None):
    rows = pg.query(sql, DB)
    if header is None:
        header = pg.query("select * from (%s) t limit 0" % sql, DB) and None
    out = [["NULL" if x is None else x for x in r] for r in rows]
    if header:
        out.insert(0, header)
    w = [max(len(r[i]) for r in out) for i in range(len(out[0]))] if out else []
    for k, r in enumerate(out):
        print("  " + " | ".join(x.ljust(w[i]) for i, x in enumerate(r)))
        if header and k == 0:
            print("  " + "-+-".join("-" * x for x in w))
    print("  (%d row%s)" % (len(rows), "" if len(rows) == 1 else "s"))


def err(sql):
    try:
        pg.query(sql, DB)
        print("  no error")
    except pg.PgError as e:
        print("  ERROR:", e)


def show(sql):
    print("  " + sql.strip().replace("\n", "\n  "))


def cmd_order():
    setup()
    print("1. an alias defined in SELECT used in WHERE:")
    show("select credits * 2 as double from course where double > 8")
    err("select credits * 2 as double from course where double > 8")
    print("2. the same alias in ORDER BY:")
    show("select cid, credits * 2 as double from course order by double desc, cid limit 3")
    table("select cid, credits * 2 as double from course order by double desc, cid limit 3", ["cid", "double"])
    print("3. an aggregate in WHERE:")
    err("select cid from exam where count(*) > 1 group by cid")
    print("4. a column that is neither grouped nor aggregated:")
    err("select cid, grade from exam group by cid")
    print("5. a window function in WHERE:")
    err("select sid from exam where rank() over (order by grade) = 1")
    print("6. WHERE runs before grouping, HAVING after:")
    show("select cid, count(*) n from exam where grade <= 4.0 group by cid having count(*) >= 2 order by cid")
    table("select cid, count(*) n from exam where grade <= 4.0 group by cid having count(*) >= 2 order by cid", ["cid", "n"])


def cmd_joins():
    setup()
    print("inner, left and full join of course with professor (7 courses, 4 professors, C6 has pid NULL, Ilves teaches nothing):")
    for kind in ("join", "left join", "right join", "full join"):
        n = pg.value("select count(*) from course c %s professor p on p.pid = c.pid" % kind, DB)
        print("  course %-10s professor: %s rows" % (kind, n))
    print("\nstudents with their passing exams, two placements of the condition grade <= 4.0:")
    on = """select s.sid, e.cid from student s left join exam e on e.sid = s.sid and e.grade <= 4.0 order by 1, 2"""
    wh = """select s.sid, e.cid from student s left join exam e on e.sid = s.sid where e.grade <= 4.0 order by 1, 2"""
    print("  condition in ON   :", pg.value("select count(*) from (%s) t" % on, DB), "rows; students present:",
          pg.value("select count(distinct sid) from (%s) t" % on, DB))
    print("  condition in WHERE:", pg.value("select count(*) from (%s) t" % wh, DB), "rows; students present:",
          pg.value("select count(distinct sid) from (%s) t" % wh, DB))
    print("  students missing with WHERE:", [r[0] for r in pg.query(
        "select sid from student except select sid from (%s) t order by 1" % wh, DB)])
    print("\nfind the students WITHOUT a passing exam: the anti-join pattern")
    table("select s.sid from student s left join exam e on e.sid = s.sid and e.grade <= 4.0 where e.sid is null order by 1", ["sid"])
    print("  the same with not exists:")
    table("select s.sid from student s where not exists (select 1 from exam e where e.sid = s.sid and e.grade <= 4.0) order by 1", ["sid"])


def cmd_natural():
    setup()
    print("student natural join professor (both have a column `name`):")
    print("  rows:", pg.value("select count(*) from student natural join professor", DB))
    print("  it joined on:", [r[0] for r in pg.query(
        "select column_name from information_schema.columns where table_name = 'student' intersect "
        "select column_name from information_schema.columns where table_name = 'professor'", DB)])
    print("\ncourse natural join professor today:", pg.value("select count(*) from course natural join professor", DB), "rows (joins on pid)")
    pg.query("alter table course add column dept text; update course set dept = 'CS'", DB)
    print("somebody adds a column course.dept:  ", pg.value("select count(*) from course natural join professor", DB), "rows - now it also joins on dept")
    print("and the explicit join is unaffected:  ", pg.value("select count(*) from course c join professor p on p.pid = c.pid", DB), "rows")


def cmd_tvl():
    setup()
    print("truth tables, computed by the server (u = unknown = NULL):")
    q = """select coalesce(a::text,'u'), coalesce(b::text,'u'), coalesce((a and b)::text,'u'), coalesce((a or b)::text,'u')
           from (values (true),(false),(null::bool)) x(a), (values (true),(false),(null::bool)) y(b)
           order by a desc nulls last, b desc nulls last"""
    table(q, ["a", "b", "a AND b", "a OR b"])
    table("select coalesce(a::text,'u'), coalesce((not a)::text,'u') from (values (true),(false),(null::bool)) x(a) order by a desc nulls last", ["a", "NOT a"])
    print("comparisons: 1 = NULL, NULL = NULL, NULL is null, NULL is not distinct from NULL")
    table("select coalesce((1 = null)::text,'u'), coalesce((null = null)::text,'u'), (null is null)::text, (null is not distinct from null)::text",
          ["1 = NULL", "NULL = NULL", "IS NULL", "IS NOT DISTINCT"])


def cmd_nulls():
    setup()
    print("WHERE keeps only TRUE.  students: 8; CS: %s; not CS: %s; the missing one is Nils (major NULL)" % (
        pg.value("select count(*) from student where major = 'CS'", DB), pg.value("select count(*) from student where major <> 'CS'", DB)))
    print("  major = 'CS' or major <> 'CS' :", pg.value("select count(*) from student where major = 'CS' or major <> 'CS'", DB), "rows (not 8)")
    print("  major is distinct from 'CS'   :", pg.value("select count(*) from student where major is distinct from 'CS'", DB), "rows")
    print("\nCHECK passes on unknown:")
    pg.query("create table g (x int check (x <= 4))", DB)
    print("  insert x = 7:", end="")
    err("insert into g values (7)")
    print("  insert x = NULL:", end="")
    err("insert into g values (null)")
    print("\nNOT IN with a NULL in the list.  professors who teach no course:")
    print("  not in (select pid from course)  :", pg.query("select name from professor where pid not in (select pid from course) order by 1", DB), " <- Ilves is missing!")
    print("  not exists                       :", pg.query("select name from professor p where not exists (select 1 from course c where c.pid = p.pid) order by 1", DB))
    print("  not in with the NULL filtered    :", pg.query("select name from professor where pid not in (select pid from course where pid is not null) order by 1", DB))
    print("\naggregates skip NULL:")
    table("select count(*) as count_star, count(grade) as count_grade, round(avg(grade), 3) as avg_grade, sum(grade) as sum_grade from exam",
          ["count(*)", "count(grade)", "avg(grade)", "sum(grade)"])
    print("  on an empty set:")
    table("select count(*), count(grade), sum(grade), avg(grade) from exam where false", ["count(*)", "count(grade)", "sum(grade)", "avg(grade)"])
    print("\nUNIQUE and NULL:")
    pg.query("create table u (k int unique, m int)", DB)
    pg.query("insert into u values (1, 1), (null, 2), (null, 3)", DB)
    print("  unique (k) accepts rows with k = 1, NULL, NULL:", pg.query("select * from u order by m", DB))
    pg.query("create table u2 (k int unique nulls not distinct)", DB)
    print("  unique nulls not distinct (PostgreSQL 15+): insert NULL twice ->", end="")
    pg.query("insert into u2 values (null)", DB)
    err("insert into u2 values (null)")
    print("\nDISTINCT, GROUP BY and UNION treat NULLs as equal (although NULL = NULL is unknown):")
    print("  select distinct major from student:", pg.value("select count(*) from (select distinct major from student) t", DB), "rows,",
          "group by major:", pg.value("select count(*) from (select major from student group by major) t", DB), "groups")


def cmd_fanout():
    setup()
    print("Per student: how many enrolments and how many exams?  Truth: Ines 3 and 3, Jonas 3 and 3, Kira 3 and 3, Lukas 2 and 2, Mara 2 and 1, Nils 1 and 0.")
    wrong = """select s.sid, count(e.cid) as n_enrol, count(x.cid) as n_exam
               from student s left join enrolment e on e.sid = s.sid left join exam x on x.sid = s.sid
               where s.sid <= 6 group by s.sid order by 1"""
    print("  join both child tables to the parent (each pair of enrolment row and exam row of one student becomes a row):")
    table(wrong, ["sid", "n_enrol", "n_exam"])
    print("  why: Ines has 3 enrolment rows and 3 exam rows, and 3 x 3 = 9 pairs; count(e.cid) counts one per pair")
    print("\nA sum shows the same damage, and no DISTINCT trick repairs it.  Credits of the courses a student is enrolled in (Ines: 4+5+5 = 14):")
    s2 = """select s.sid, sum(c.credits) as credits, count(*) as joined_rows
            from student s join enrolment e on e.sid = s.sid join course c on c.cid = e.cid join exam x on x.sid = s.sid
            where s.sid in (1, 2, 4) group by s.sid order by 1"""
    table(s2, ["sid", "credits", "joined_rows"])
    print("  truth: Ines 14, Jonas 15, Lukas 10")
    print("\nFix 1: aggregate each child table BEFORE joining (one row per student on each side):")
    fix1 = """select s.sid, coalesce(e.n, 0) as n_enrol, coalesce(x.n, 0) as n_exam
              from student s
              left join (select sid, count(*) n from enrolment group by sid) e on e.sid = s.sid
              left join (select sid, count(*) n from exam group by sid) x on x.sid = s.sid
              where s.sid <= 6 order by 1"""
    table(fix1, ["sid", "n_enrol", "n_exam"])
    print("Fix 2: count(distinct <key of the child row>) repairs COUNTS only:")
    table("""select s.sid, count(distinct e.cid) n_enrol, count(distinct x.cid || '/' || x.attempt) n_exam
             from student s left join enrolment e on e.sid = s.sid left join exam x on x.sid = s.sid
             where s.sid <= 6 group by s.sid order by 1""", ["sid", "n_enrol", "n_exam"])
    print("Fix 3: one scalar subquery per child table, evaluated per parent row (correct for sums too):")
    table("""select s.sid, (select count(*) from enrolment e where e.sid = s.sid) n_enrol,
                    (select count(*) from exam x where x.sid = s.sid) n_exam,
                    (select coalesce(sum(c.credits), 0) from enrolment e join course c on c.cid = e.cid where e.sid = s.sid) credits
             from student s where s.sid in (1, 2, 4, 6) order by 1""", ["sid", "n_enrol", "n_exam", "credits"])
    print("Fix 4: do not join a table the question does not need (credits need only enrolment and course):")
    table("""select s.sid, sum(c.credits) credits
             from student s join enrolment e on e.sid = s.sid join course c on c.cid = e.cid
             where s.sid in (1, 2, 4, 6) group by s.sid order by 1""", ["sid", "credits"])


def cmd_setops():
    setup()
    print("majors of students (8 rows) and of professors' departments, as sets and as bags:")
    q = "select major from student"
    r = "select dept from professor"
    for op in ("union", "union all", "intersect", "intersect all", "except", "except all"):
        print("  %-14s %s" % (op, [x[0] if x[0] else "NULL" for x in pg.query("%s %s %s order by 1" % (q, op, r), DB)]))
    print("  precedence: select 1 union select 2 intersect select 2 ->", [r[0] for r in pg.query("select 1 union select 2 intersect select 2 order by 1", DB)],
          "(intersect binds tighter: 1 union (2 intersect 2));  select 1 union select 2 except select 2 ->",
          [r[0] for r in pg.query("select 1 union select 2 except select 2 order by 1", DB)], "(left to right)")
    print("  (professor departments: CS, CS, Math, Math; student majors: CS x4, Math x2, Physics, NULL)")


def cmd_ties():
    setup()
    print("the two best exam grades, with ties at 1.7 and 2.3:")
    q = "select sid, cid, grade from exam where grade is not null order by grade limit 2"
    print("  ", q)
    table(q, ["sid", "cid", "grade"])
    print("  tie broken explicitly (grade, sid, cid):")
    table("select sid, cid, grade from exam where grade is not null order by grade, sid, cid limit 2", ["sid", "cid", "grade"])
    pg.query("create table exam_copy as select * from exam order by sid desc", DB)
    q = q.replace("from exam", "from exam_copy")
    print("  the same rows stored in another physical order (a copy made with `order by sid desc`), the first query again:")
    table(q, ["sid", "cid", "grade"])
    print("  NULL sorts as larger than everything in ascending order:")
    table("select sid, cid, grade from exam order by grade desc, sid, cid limit 3", ["sid", "cid", "grade"])
    table("select sid, cid, grade from exam order by grade nulls first, sid, cid limit 3", ["sid", "cid", "grade"])


def cmd_paging():
    setup()
    pg.query("create table post (id serial primary key, title text); insert into post (title) select 'post ' || i from generate_series(1, 10) i", DB)
    print("a feed of posts, newest first, 3 per page.  A reader fetches page 1 and page 2 with OFFSET, while a new post arrives in between.")
    p1 = pg.query("select id from post order by id desc limit 3 offset 0", DB)
    pg.query("insert into post (title) values ('post 11')", DB)
    p2 = pg.query("select id from post order by id desc limit 3 offset 3", DB)
    print("  page 1 :", [r[0] for r in p1], " (before the insert)")
    print("  page 2 :", [r[0] for r in p2], " (after the insert of id 11)  -> id 8 is shown twice")
    pg.recreate_db(DB); pg.query("create table post (id serial primary key, title text); insert into post (title) select 'post ' || i from generate_series(1, 10) i", DB)
    p1 = pg.query("select id from post order by id desc limit 3 offset 0", DB)
    pg.query("delete from post where id = 9", DB)
    p2 = pg.query("select id from post order by id desc limit 3 offset 3", DB)
    print("  now with a delete of id 9 between the two requests:")
    print("  page 1 :", [r[0] for r in p1])
    print("  page 2 :", [r[0] for r in p2], " -> id 7 was never shown (skipped)")
    pg.recreate_db(DB); pg.query("create table post (id serial primary key, title text); insert into post (title) select 'post ' || i from generate_series(1, 10) i", DB)
    p1 = pg.query("select id from post order by id desc limit 3", DB)
    last = p1[-1][0]
    pg.query("insert into post (title) values ('post 11')", DB)
    pg.query("delete from post where id = 9", DB)
    p2 = pg.query("select id from post where id < %s order by id desc limit 3" % last, DB)
    print("\nkeyset pagination: remember the last id of page 1 and ask for id < last")
    print("  page 1 :", [r[0] for r in p1])
    print("  page 2 :", [r[0] for r in p2], " (an insert and a delete happened in between: nothing shown twice, nothing skipped, except the deleted row)")
    pg.recreate_db(DB)
    pg.query("create table post (id serial primary key, title text); insert into post (title) select 'post ' || i from generate_series(1, 10000) i; analyze post", DB)
    print("\ncost of page 2000 (3 rows per page) of a feed of 10,000 posts, rows the index scan hands to the Limit node:")
    for label, sql in (("offset 5997", "select id from post order by id desc limit 3 offset 5997"),
                       ("keyset id < 4003", "select id from post where id < 4003 order by id desc limit 3")):
        nodes = pg.plan_nodes(pg.explain(sql, DB))
        scan = [n for n in nodes if "Scan" in n["Node Type"]][0]
        print("  %-18s %-22s rows produced by the scan: %d" % (label, scan["Node Type"], scan["Actual Rows"]))


COMMANDS = {k[4:]: v for k, v in globals().items() if k.startswith("cmd_")}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        sys.exit(2)
    COMMANDS[sys.argv[1]]()
