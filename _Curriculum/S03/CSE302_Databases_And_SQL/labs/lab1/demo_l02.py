#!/usr/bin/env python3
"""Demo for lecture L02 (SQL queries, joins, grouping and NULL).  Usage:  python demo_l02.py <command>

Commands: order  joins  natural  tvl  nulls  fanout  setops  ties  paging          (the first demos of the lecture)
          stages  jointables  naturalsteps  onwhere  countjoin  worlds  nullsteps  fanoutsteps  setcounts  tiesteps  pagesteps
          (the step-by-step demos: they print every intermediate table of the lecture as a Markdown table)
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


# ---------------------------------------------------------------- step-by-step demos (every table of the lecture)
def md_rows(label, caption, header, rows):
    """Print one Markdown table.  The line [label] caption names it; the lecture copies these tables."""
    print("[%s] %s" % (label, caption))
    print("| " + " | ".join(header) + " |")
    print("| " + " | ".join("---" for _ in header) + " |")
    for r in rows:
        print("| " + " | ".join("NULL" if x is None else str(x) for x in r) + " |")
    print()
    return rows


def md(label, caption, sql, header):
    return md_rows(label, caption, header, pg.query(sql, DB))


def tv(cond):
    """SQL text that turns a condition into the words true / false / unknown."""
    return "case when (%s) then 'true' when not (%s) then 'false' else 'unknown' end" % (cond, cond)


def cmd_stages():
    setup()
    q = """select c.title, count(*) as passes from exam e join course c on c.cid = e.cid
where e.grade <= 4.0 group by c.title having count(*) >= 3 order by passes desc, c.title"""
    print("The query:\n" + q + "\n")
    r = md("from", "after FROM and JOIN", "select e.sid, e.cid, e.attempt, e.grade, c.title from exam e join course c on c.cid = e.cid order by e.sid, e.cid, e.attempt",
           ["sid", "cid", "attempt", "grade", "title"])
    print("rows after FROM:", len(r), "\n")
    md("removed", "the rows WHERE removes, with the value of its condition",
       "select e.sid, e.cid, e.attempt, e.grade, c.title, " + tv("e.grade <= 4.0") + " from exam e join course c on c.cid = e.cid where not coalesce(e.grade <= 4.0, false) order by e.sid, e.cid, e.attempt",
       ["sid", "cid", "attempt", "grade", "title", "grade <= 4.0"])
    r = md("where", "after WHERE grade <= 4.0", "select e.sid, e.cid, e.attempt, e.grade, c.title from exam e join course c on c.cid = e.cid where e.grade <= 4.0 order by e.sid, e.cid, e.attempt",
           ["sid", "cid", "attempt", "grade", "title"])
    print("rows after WHERE:", len(r), "\n")
    r = md("group", "after GROUP BY title: one row per group, the group's rows in the last column",
           """select c.title, string_agg('(' || e.sid || ', ' || e.grade || ')', ' ' order by e.sid, e.attempt), count(*)
              from exam e join course c on c.cid = e.cid where e.grade <= 4.0 group by c.title order by c.title""",
           ["title", "rows (sid, grade) in the group", "count(*)"])
    print("groups:", len(r), "\n")
    md("having", "HAVING count(*) >= 3 asked of every group",
       """select c.title, count(*), case when count(*) >= 3 then 'keep' else 'drop' end
          from exam e join course c on c.cid = e.cid where e.grade <= 4.0 group by c.title order by c.title""",
       ["title", "count(*)", "count(*) >= 3"])
    md("select", "after SELECT: the output columns of the surviving groups (no order is promised yet; shown by title)",
       """select c.title, count(*) as passes from exam e join course c on c.cid = e.cid where e.grade <= 4.0
          group by c.title having count(*) >= 3 order by c.title""", ["title", "passes"])
    r = md("final", "after ORDER BY passes desc, title (the whole query)", q, ["title", "passes"])
    print("same as the full query:", r == pg.query(q, DB), "\n")
    print("the alias passes is not known in WHERE or HAVING:")
    err("select c.title, count(*) as passes from exam e join course c on c.cid = e.cid group by c.title having passes >= 3")
    print("a row condition in HAVING, and a group condition in WHERE:")
    err("select cid, count(*) n from exam group by cid having grade <= 4.0")
    err("select cid, count(*) n from exam where count(*) >= 2 group by cid")
    md("c2", "the courses with at least two passing exams (WHERE for the rows, HAVING for the groups)",
       "select cid, count(*) n from exam where grade <= 4.0 group by cid having count(*) >= 2 order by cid", ["cid", "n"])
    md("c2_rows", "the exam rows of C2 and what WHERE does with each",
       "select sid, cid, attempt, grade, " + tv("grade <= 4.0") + " from exam where cid = 'C2' order by sid, attempt", ["sid", "cid", "attempt", "grade", "grade <= 4.0"])


def cmd_jointables():
    setup()
    print("course and professor joined on pid; C6 has pid NULL, Ilves teaches nothing\n")
    full = """select c.cid, c.title, c.pid, p.pid, p.name,
        case when c.pid is not null and p.pid is not null then 'yes' else 'no' end,
        case when c.cid is not null then 'yes' else 'no' end,
        case when p.pid is not null then 'yes' else 'no' end
        from course c full join professor p on p.pid = c.pid order by c.cid nulls last, p.pid"""
    r = md("full", "the full join, with the rows each kind of join keeps",
           full, ["cid", "title", "course.pid", "professor.pid", "name", "inner", "left", "right"])
    for kind in ("join", "left join", "right join", "full join"):
        print("  course %-10s professor: %s rows" % (kind, pg.value("select count(*) from course c %s professor p on p.pid = c.pid" % kind, DB)))
    print()


def cmd_onwhere():
    setup()
    md("all_pairs", "student left join exam on e.sid = s.sid, with no condition on the grade (16 rows), and the value of grade <= 4.0",
       "select s.sid, s.name, e.cid, e.attempt, e.grade, " + tv("e.grade <= 4.0") + " from student s left join exam e on e.sid = s.sid order by s.sid, e.cid, e.attempt",
       ["sid", "name", "cid", "attempt", "grade", "grade <= 4.0"])
    md("on_match", "condition in ON: which exam rows does each student match?",
       """select s.sid, s.name,
              coalesce(string_agg(e.cid || ' ' || e.grade, ', ' order by e.cid, e.attempt), '(none)'),
              greatest(count(e.sid), 1)
          from student s left join exam e on e.sid = s.sid and e.grade <= 4.0 group by s.sid, s.name order by s.sid""",
       ["sid", "name", "exams that satisfy the ON condition", "rows in the result"])
    on = "select s.sid, s.name, e.cid, e.grade from student s left join exam e on e.sid = s.sid and e.grade <= 4.0 order by s.sid, e.cid, e.attempt"
    wh = "select s.sid, s.name, e.cid, e.grade from student s left join exam e on e.sid = s.sid where e.grade <= 4.0 order by s.sid, e.cid, e.attempt"
    r = md("on_result", "result with the condition in ON", on, ["sid", "name", "cid", "grade"])
    print("rows:", len(r), "; students present:", len({x[0] for x in r}), "\n")
    md("where_dropped", "the five rows that WHERE drops from the 16-row table",
       "select s.sid, s.name, e.cid, e.attempt, e.grade, " + tv("e.grade <= 4.0") + " from student s left join exam e on e.sid = s.sid where not coalesce(e.grade <= 4.0, false) order by s.sid, e.cid, e.attempt",
       ["sid", "name", "cid", "attempt", "grade", "grade <= 4.0"])
    r = md("where_result", "result with the condition in WHERE", wh, ["sid", "name", "cid", "grade"])
    print("rows:", len(r), "; students present:", len({x[0] for x in r}), "\n")
    ion = pg.value("select count(*) from student s join exam e on e.sid = s.sid and e.grade <= 4.0", DB)
    iwh = pg.value("select count(*) from student s join exam e on e.sid = s.sid where e.grade <= 4.0", DB)
    print("the same two placements with an INNER join: %s rows and %s rows\n" % (ion, iwh))
    md("anti", "the anti-join: the ON version, with e.sid shown; keep the rows where e.sid is NULL",
       "select s.sid, s.name, e.sid, e.cid from student s left join exam e on e.sid = s.sid and e.grade <= 4.0 where s.sid in (3, 4, 6, 8) order by s.sid, e.cid",
       ["sid", "name", "e.sid", "e.cid"])
    md("anti_result", "after WHERE e.sid is null", "select s.sid, s.name from student s left join exam e on e.sid = s.sid and e.grade <= 4.0 where e.sid is null order by 1",
       ["sid", "name"])
    md("anti_exists", "the same with not exists", "select s.sid, s.name from student s where not exists (select 1 from exam e where e.sid = s.sid and e.grade <= 4.0) order by 1",
       ["sid", "name"])


def cmd_countjoin():
    setup()
    md("rows", "course left join exam on e.cid = c.cid and e.grade <= 4.0: the rows before grouping, courses C3, C6 and C7 padded",
       "select c.cid, e.sid, e.attempt, e.grade from course c left join exam e on e.cid = c.cid and e.grade <= 4.0 order by c.cid, e.sid, e.attempt",
       ["cid", "e.sid", "attempt", "grade"])
    md("counts", "count(*) and count(e.sid) per course",
       "select c.cid, count(*), count(e.sid) from course c left join exam e on e.cid = c.cid and e.grade <= 4.0 group by c.cid order by 1",
       ["cid", "count(*)", "count(e.sid)"])
    md("where_version", "the same with the condition in WHERE",
       "select c.cid, count(*) from course c left join exam e on e.cid = c.cid where e.grade <= 4.0 group by c.cid order by 1", ["cid", "count(*)"])


def cmd_worlds():
    setup()
    import itertools
    vals = [("true", True), ("false", False), ("u", None)]

    def ev(op, a, b):
        if op == "and":
            return False if (a is False or b is False) else (None if (a is None or b is None) else True)
        return True if (a is True or b is True) else (None if (a is None or b is None) else False)

    def name(x):
        return "u" if x is None else str(x).lower()
    rows = []
    for na, a in vals:
        w_true = a if a is not None else True       # the value of a if the unknown turns out true
        w_false = a if a is not None else False     # ... or false (a known value does not change)
        r1, r2 = not w_true, not w_false
        rows.append([na, name(r1), name(r2), "yes" if r1 == r2 else "no", name(r1) if r1 == r2 else "u"])
    md_rows("not", "NOT, derived: try both worlds", ["a", "NOT a if the unknown is true", "NOT a if the unknown is false", "same answer?", "NOT a"], rows)
    for op in ("and", "or"):
        rows = []
        for (na, a), (nb, b) in itertools.product(vals, vals):
            if a is None or b is None:
                worlds = [[x] if x is not None else [True, False] for x in (a, b)]
                results = sorted({ev(op, x, y) for x in worlds[0] for y in worlds[1]}, key=lambda z: str(z))
                text = " / ".join(name(z) for z in results)
                answer = name(results[0]) if len(results) == 1 else "u"
                rows.append([na, nb, text, answer])
        md_rows(op, op.upper() + " when one side is unknown: every possible world", ["a", "b", "results over all worlds", "answer"], rows)
    q = """select coalesce(a::text,'u'), coalesce(b::text,'u'), coalesce((a and b)::text,'u'), coalesce((a or b)::text,'u')
           from (values (true),(false),(null::bool)) x(a), (values (true),(false),(null::bool)) y(b)
           where a is null or b is null order by a desc nulls last, b desc nulls last"""
    got = pg.query(q, DB)
    # check the derived answers against the server
    srv = {(r[0], r[1]): (r[2], r[3]) for r in got}
    mine = {}
    for (na, a), (nb, b) in itertools.product(vals, vals):
        if a is None or b is None:
            def world(op):
                ws = [[x] if x is not None else [True, False] for x in (a, b)]
                res = {ev(op, x, y) for x in ws[0] for y in ws[1]}
                return name(next(iter(res))) if len(res) == 1 else "u"
            mine[(na, nb)] = (world("and"), world("or"))
    print("derived answers equal the server's:", mine == srv, "\n")
    q9 = q.replace("where a is null or b is null ", "")
    md("server", "the server's answers for all nine rows (u = unknown)", q9, ["a", "b", "a AND b", "a OR b"])
    md("server_not", "the server's NOT", "select coalesce(a::text,'u'), coalesce((not a)::text,'u') from (values (true),(false),(null::bool)) x(a) order by a desc nulls last", ["a", "NOT a"])
    md("compare", "comparisons with NULL", "select " + tv("1 = null") + ", " + tv("null = null") + ", " + tv("null <> 1") + ", (null is null)::text, (null is not distinct from null)::text",
       ["1 = NULL", "NULL = NULL", "NULL <> 1", "NULL IS NULL", "NULL IS NOT DISTINCT FROM NULL"])


def cmd_nullsteps():
    setup()
    md("where", "major = 'CS' or major <> 'CS', part by part",
       "select sid, name, major, " + tv("major = 'CS'") + ", " + tv("major <> 'CS'") + ", " + tv("major = 'CS' or major <> 'CS'") + " from student order by sid",
       ["sid", "name", "major", "major = 'CS'", "major <> 'CS'", "the OR"])
    print("rows kept:", pg.value("select count(*) from student where major = 'CS' or major <> 'CS'", DB),
          "; with is distinct from 'CS':", pg.value("select count(*) from student where major is distinct from 'CS'", DB), "\n")
    md("distinct_from", "major is distinct from 'CS'", "select sid, name, major from student where major is distinct from 'CS' order by sid", ["sid", "name", "major"])
    pg.query("create table g (x int check (x <= 4))", DB)
    for v in ("7", "3", "null"):
        print("insert into g values (%s):" % v, end="")
        err("insert into g values (%s)" % v)
    print()
    md("subq", "select cid, pid from course", "select cid, pid from course order by cid", ["cid", "pid"])
    md("chain", "4 not in (...) written as one comparison per row of the subquery",
       "select cid, pid, " + tv("4 <> pid") + " from course order by cid", ["cid", "pid", "4 <> pid"])
    md("profs", "pid not in (select pid from course) for every professor",
       """select p.pid, p.name, """ + tv("p.pid not in (select pid from course)") + """, """ + tv("p.pid not in (select pid from course where pid is not null)") + """,
          case when exists (select 1 from course c where c.pid = p.pid) then 'true' else 'false' end
          from professor p order by p.pid""",
       ["pid", "name", "NOT IN (with the NULL)", "NOT IN (NULL removed)", "EXISTS"])
    print("not in:", pg.query("select name from professor where pid not in (select pid from course) order by 1", DB),
          "not in without NULL:", pg.query("select name from professor where pid not in (select pid from course where pid is not null) order by 1", DB),
          "not exists:", pg.query("select name from professor p where not exists (select 1 from course c where c.pid = p.pid) order by 1", DB), "\n")
    md("grades", "the grade column of exam", "select sid, cid, attempt, grade from exam order by sid, cid, attempt", ["sid", "cid", "attempt", "grade"])
    md("agg", "aggregates over exam.grade", "select count(*), count(grade), sum(grade), round(avg(grade), 3), round(sum(grade) / count(*), 3) from exam",
       ["count(*)", "count(grade)", "sum(grade)", "avg(grade)", "sum / count(*)"])
    md("agg_empty", "the same aggregates over no rows", "select count(*), count(grade), sum(grade), avg(grade) from exam where false",
       ["count(*)", "count(grade)", "sum(grade)", "avg(grade)"])
    pg.query("create table u (k int unique, m int)", DB)
    pg.query("insert into u values (1, 1), (null, 2), (null, 3)", DB)
    md("unique", "table u (k int unique) after inserting k = 1, NULL, NULL", "select k, m from u order by m", ["k", "m"])
    pg.query("create table u2 (k int unique nulls not distinct)", DB)
    pg.query("insert into u2 values (null)", DB)
    print("second NULL into unique nulls not distinct:", end="")
    err("insert into u2 values (null)")
    print()
    md("groups", "group by major", "select major, count(*) from student group by major order by major nulls last", ["major", "count(*)"])


def cmd_fanoutsteps():
    setup()
    print("Truth per student: enrolments, exams, credits of the enrolled courses.\n")
    md("truth", "the true numbers", """select s.sid, s.name, (select count(*) from enrolment e where e.sid = s.sid),
        (select count(*) from exam x where x.sid = s.sid),
        (select coalesce(sum(c.credits), 0) from enrolment e join course c on c.cid = e.cid where e.sid = s.sid)
        from student s order by s.sid""", ["sid", "name", "enrolments", "exams", "credits"])
    md("ines_enrol", "Ines's enrolments", "select e.sid, e.cid, e.term, c.credits from enrolment e join course c on c.cid = e.cid where e.sid = 1 order by e.cid", ["sid", "cid", "term", "credits"])
    md("ines_exam", "Ines's exams", "select sid, cid, attempt, grade from exam where sid = 1 order by cid, attempt", ["sid", "cid", "attempt", "grade"])
    md("nine", "student join enrolment join exam, Ines only: 3 x 3 rows",
       """select s.sid, e.cid as enrolment_cid, c.credits, x.cid as exam_cid, x.grade
          from student s join enrolment e on e.sid = s.sid join course c on c.cid = e.cid join exam x on x.sid = s.sid
          where s.sid = 1 order by e.cid, x.cid""", ["sid", "enrolment cid", "credits", "exam cid", "grade"])
    wrong = """select s.sid, s.name, count(e.cid), count(x.cid)
               from student s left join enrolment e on e.sid = s.sid left join exam x on x.sid = s.sid
               group by s.sid, s.name order by s.sid"""
    md("rows_per", "rows per student after the join (enrolments, exams, rows = max(1, enrolments) * max(1, exams))",
       """select s.sid, s.name, (select count(*) from enrolment e where e.sid = s.sid), (select count(*) from exam x where x.sid = s.sid),
          (select count(*) from student s2 left join enrolment e on e.sid = s2.sid left join exam x on x.sid = s2.sid where s2.sid = s.sid)
          from student s order by s.sid""", ["sid", "name", "enrolments", "exams", "rows after the join"])
    md("wrong", "count(e.cid) and count(x.cid) after joining both child tables", wrong, ["sid", "name", "n_enrol", "n_exam"])
    md("wrong_sum", "sum of credits after joining the exams as well",
       """select s.sid, s.name, sum(c.credits), count(*) from student s join enrolment e on e.sid = s.sid join course c on c.cid = e.cid join exam x on x.sid = s.sid
          group by s.sid, s.name order by s.sid""", ["sid", "name", "credits (wrong)", "rows joined"])
    md("agg_enrol", "repair A, step 1: enrolments per student", "select sid, count(*) from enrolment group by sid order by sid", ["sid", "n"])
    md("agg_exam", "repair A, step 2: exams per student", "select sid, count(*) from exam group by sid order by sid", ["sid", "n"])
    md("fixA", "repair A, step 3: left join both one-row-per-student tables",
       """select s.sid, s.name, coalesce(e.n, 0), coalesce(x.n, 0), coalesce(e.credits, 0) from student s
          left join (select e.sid, count(*) n, sum(c.credits) credits from enrolment e join course c on c.cid = e.cid group by e.sid) e on e.sid = s.sid
          left join (select sid, count(*) n from exam group by sid) x on x.sid = s.sid order by s.sid""", ["sid", "name", "n_enrol", "n_exam", "credits"])
    md("fixB", "repair B: one scalar subquery per number", """select s.sid, s.name, (select count(*) from enrolment e where e.sid = s.sid),
        (select count(*) from exam x where x.sid = s.sid),
        (select coalesce(sum(c.credits), 0) from enrolment e join course c on c.cid = e.cid where e.sid = s.sid)
        from student s order by s.sid""", ["sid", "name", "n_enrol", "n_exam", "credits"])
    md("fixC", "repair C: credits without the exam table", """select s.sid, s.name, sum(c.credits) from student s join enrolment e on e.sid = s.sid join course c on c.cid = e.cid
        group by s.sid, s.name order by s.sid""", ["sid", "name", "credits"])
    md("fixD", "repair D: count(distinct key of the child row), counts only",
       """select s.sid, s.name, count(distinct e.cid), count(distinct x.cid || '/' || x.attempt) from student s
          left join enrolment e on e.sid = s.sid left join exam x on x.sid = s.sid group by s.sid, s.name order by s.sid""", ["sid", "name", "n_enrol", "n_exam"])
    md("sumdistinct", "sum(distinct credits) for Ines after the fan-out",
       """select sum(distinct c.credits), sum(c.credits) from student s join enrolment e on e.sid = s.sid join course c on c.cid = e.cid join exam x on x.sid = s.sid where s.sid = 1""",
       ["sum(distinct credits)", "sum(credits)"])


def cmd_setcounts():
    setup()
    md("sides", "how often each value occurs", """select coalesce(v, 'NULL'), sum(l), sum(r) from (
        select major v, 1 l, 0 r from student union all select dept, 0, 1 from professor) t group by v order by 1""", ["value", "in student.major", "in professor.dept"])
    rows = []
    for v in ("CS", "Math", "Physics", "NULL"):
        row = [v]
        for op in ("union", "union all", "intersect", "intersect all", "except", "except all"):
            n = pg.value("select count(*) from (select major from student %s select dept from professor) t where coalesce(major, 'NULL') = '%s'" % (op, v), DB)
            row.append(n)
        rows.append(row)
    md_rows("table", "how often each value occurs in the result of each operator", ["value", "union", "union all", "intersect", "intersect all", "except", "except all"], rows)
    print("precedence:")
    for q in ("select 1 union select 2 intersect select 2", "select 1 union select 2 except select 2", "(select 1 union select 2) intersect select 2"):
        print("  %-48s -> %s" % (q, [r[0] for r in pg.query(q + " order by 1", DB)]))


def cmd_tiesteps():
    setup()
    pg.query("create table exam_copy as select * from exam order by sid desc", DB)
    for t, label in (("exam", "stored"), ("exam_copy", "copy")):
        md(label, "rows of %s with grade <= 1.7, in the order they are stored" % t,
           "select sid, cid, grade from %s where grade <= 1.7 order by ctid" % t, ["sid", "cid", "grade"])
        md(label + "_top", "select sid, cid, grade from %s where grade is not null order by grade limit 2" % t,
           "select sid, cid, grade from %s where grade is not null order by grade limit 2" % t, ["sid", "cid", "grade"])
    md("fixed", "order by grade, sid, cid, attempt limit 2 (both tables give the same two rows)",
       "select sid, cid, grade from exam_copy where grade is not null order by grade, sid, cid, attempt limit 2", ["sid", "cid", "grade"])
    print("same for the other table:", pg.query("select sid, cid, grade from exam where grade is not null order by grade, sid, cid, attempt limit 2", DB) ==
          pg.query("select sid, cid, grade from exam_copy where grade is not null order by grade, sid, cid, attempt limit 2", DB), "\n")
    md("nulls_asc", "order by grade, sid, cid: the last 3 rows", "select sid, cid, grade from exam order by grade, sid, cid offset 11", ["sid", "cid", "grade"])
    md("nulls_desc", "order by grade desc, sid, cid limit 3", "select sid, cid, grade from exam order by grade desc, sid, cid limit 3", ["sid", "cid", "grade"])
    md("nulls_first", "order by grade nulls first, sid, cid limit 3", "select sid, cid, grade from exam order by grade nulls first, sid, cid limit 3", ["sid", "cid", "grade"])


def cmd_pagesteps():
    setup()
    mk = "create table post (id serial primary key, title text); insert into post (title) select 'post ' || i from generate_series(1, 10) i"
    pg.query(mk, DB)
    ids = lambda sql: [r[0] for r in pg.query(sql, DB)]
    p1 = ids("select id from post order by id desc limit 3 offset 0")
    before = ids("select id from post order by id desc")
    pg.query("insert into post (title) values ('post 11')", DB)
    after = ids("select id from post order by id desc")
    p2 = ids("select id from post order by id desc limit 3 offset 3")
    print("feed before:", before, " page 1:", p1)
    print("feed after the insert of 11:", after, " page 2 (offset 3):", p2, "\n")
    rows = []
    for i in range(11):
        rows.append([i + 1, before[i] if i < len(before) else "", after[i]])
    md_rows("insert", "positions in the feed before and after the insert (page 1 = positions 1-3, page 2 = positions 4-6)", ["position", "before: id", "after: id"], rows)
    pg.recreate_db(DB); pg.query(mk, DB)
    p1 = ids("select id from post order by id desc limit 3 offset 0")
    pg.query("delete from post where id = 9", DB)
    after = ids("select id from post order by id desc")
    p2 = ids("select id from post order by id desc limit 3 offset 3")
    print("after the delete of 9:", after, " page 2:", p2, "\n")
    before = [str(i) for i in range(10, 0, -1)]
    md_rows("delete", "positions before and after deleting post 9", ["position", "before: id", "after: id"],
            [[i + 1, before[i], after[i] if i < len(after) else ""] for i in range(10)])
    pg.recreate_db(DB); pg.query(mk, DB)
    p1 = ids("select id from post order by id desc limit 3")
    last = p1[-1]
    pg.query("insert into post (title) values ('post 11')", DB)
    pg.query("delete from post where id = 9", DB)
    print("keyset: page 1", p1, "last id", last, "; after the insert of 11 and the delete of 9:", ids("select id from post order by id desc"))
    print("  select id from post where id < %s order by id desc limit 3 ->" % last, ids("select id from post where id < %s order by id desc limit 3" % last), "\n")
    pg.recreate_db(DB); pg.query(mk, DB)
    pg.query("insert into post (title) select 'new ' || i from generate_series(1, 3) i", DB)
    print("three posts inserted after page 1; page 2 with offset 3:", ids("select id from post order by id desc limit 3 offset 3"), "(page 1 was [10, 9, 8])")


def cmd_naturalsteps():
    setup()
    md("shared", "columns that student and professor have in common", """select column_name from information_schema.columns where table_name = 'student' intersect
        select column_name from information_schema.columns where table_name = 'professor'""", ["shared column"])
    print("student natural join professor:", pg.value("select count(*) from student natural join professor", DB), "rows\n")
    md("before", "course natural join professor (shared column: pid)", "select cid, title, pid, name from course natural join professor order by cid", ["cid", "title", "pid", "name"])
    pg.query("alter table course add column dept text; update course set dept = 'CS'", DB)
    md("after", "after alter table course add column dept (every course stamped 'CS'): shared columns pid and dept",
       "select cid, title, pid, name, dept from course natural join professor order by cid", ["cid", "title", "pid", "name", "dept"])
    md("professors", "the professors", "select pid, name, dept from professor order by pid", ["pid", "name", "dept"])
    md("explicit", "course join professor on pid, unaffected", "select c.cid, c.title, p.name from course c join professor p on p.pid = c.pid order by c.cid", ["cid", "title", "name"])


COMMANDS = {k[4:]: v for k, v in globals().items() if k.startswith("cmd_")}

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDS:
        print(__doc__)
        sys.exit(2)
    COMMANDS[sys.argv[1]]()
