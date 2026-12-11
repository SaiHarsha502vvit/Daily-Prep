#!/usr/bin/env python3
"""Reproduces every computed answer of Exercise Sheet 2.  Usage: python sheet2_check.py
Each line prints the exercise, the claim of the worked solution and what was computed; the last line is RESULT."""
import sys
from itertools import combinations

sys.dont_write_bytecode = True
from demolib import pg  # noqa: E402

ok_all = True


def check(label, claim, got):
    global ok_all
    good = claim == got
    ok_all &= good
    print("[%s] %s: %s" % ("PASS" if good else "FAIL", label, got if good else "claimed %r, computed %r" % (claim, got)))


# ------------------------------------------------------------------ a small independent FD toolkit (closed-set semantics)
def fdl(l, r):
    return (frozenset(l), frozenset(r))


def closure(x, fds):
    res = set(x)
    changed = True
    while changed:
        changed = False
        for l, r in fds:
            if l <= res and not r <= res:
                res |= r
                changed = True
    return frozenset(res)


def keys(schema, fds):
    out = []
    for k in range(len(schema) + 1):
        for c in combinations(sorted(schema), k):
            x = frozenset(c)
            if not any(q <= x for q in out) and schema <= closure(x, fds):
                out.append(x)
    return sorted("".join(sorted(k)) for k in out)


def preserved(frags, fds):
    for l, r in fds:
        z = set(l)
        changed = True
        while changed:
            changed = False
            for fr in frags:
                add = closure(z & fr, fds) & fr
                if not add <= z:
                    z |= add
                    changed = True
        if not r <= z:
            return False
    return True


def equivalent(f, g):
    return all(r <= closure(l, g) for l, r in f) and all(r <= closure(l, f) for l, r in g)


def chase(schema, frags, fds):
    attrs = sorted(schema)
    rows = [{a: ("a" if a in f else "b%d" % i) for a in attrs} for i, f in enumerate(frags)]
    changed = True
    while changed:
        changed = False
        for l, r in fds:
            for x in rows:
                for y in rows:
                    if all(x[a] == y[a] for a in l):
                        for a in r:
                            if x[a] != y[a]:
                                keep, drop = (x[a], y[a]) if x[a] == "a" else (y[a], x[a])
                                for t in rows:
                                    if t[a] == drop:
                                        t[a] = keep
                                changed = True
    return any(all(v == "a" for v in r.values()) for r in rows)


def attempt(db, sql):
    try:
        pg.query(sql, db)
        return "accepted"
    except pg.PgError as e:
        return "rejected " + (e.sqlstate or "?")


def fresh(db):
    pg.ensure_started()
    pg.recreate_db(db)


def ex1():
    fresh("s2e1")
    pg.query("""
create extension btree_gist;
create table member (card_no int primary key, name text not null, email text unique);
create table book (isbn text primary key, title text not null);
create table copy (isbn text not null references book on delete cascade, copy_no int not null check (copy_no > 0), shelf text not null, primary key (isbn, copy_no));
create table loan (loan_id int generated always as identity primary key, card_no int not null references member, isbn text not null, copy_no int not null,
    during daterange not null check (not lower_inf(during) and not upper_inf(during)),
    foreign key (isbn, copy_no) references copy,
    exclude using gist (isbn with =, copy_no with =, during with &&));
insert into member values (1, 'Ann', 'ann@example.org'), (2, 'Bo', null), (3, 'Cy', null);
insert into book values ('111', 'Databases');
insert into copy values ('111', 1, 'A1'), ('111', 2, 'A1');
insert into loan (card_no, isbn, copy_no, during) values (1, '111', 1, daterange('2027-03-01', '2027-03-15'));
""", "s2e1")
    check("ex1 duplicate e-mail", "rejected 23505", attempt("s2e1", "insert into member values (4, 'Di', 'ann@example.org')"))
    check("ex1 two members without e-mail", "accepted", attempt("s2e1", "insert into member values (5, 'Ed', null)"))
    check("ex1 copy of an unknown book", "rejected 23503", attempt("s2e1", "insert into copy values ('999', 1, 'B1')"))
    check("ex1 overlapping loan of one copy", "rejected 23P01", attempt("s2e1", "insert into loan (card_no, isbn, copy_no, during) values (2, '111', 1, daterange('2027-03-10', '2027-03-20'))"))
    check("ex1 loan starting the day the previous one ends", "accepted", attempt("s2e1", "insert into loan (card_no, isbn, copy_no, during) values (2, '111', 1, daterange('2027-03-15', '2027-03-20'))"))
    check("ex1 same copy number in another book", "accepted", attempt("s2e1", "insert into book values ('222', 'Algorithms'); insert into copy values ('222', 1, 'B1')"))
    pg.query("insert into book select i::text, 'T' || i from generate_series(300, 305) i; insert into copy select i::text, 1, 'C' from generate_series(300, 305) i", "s2e1")
    pg.query("insert into loan (card_no, isbn, copy_no, during) select 3, i::text, 1, daterange('2027-04-01', '2027-04-30') from generate_series(300, 304) i", "s2e1")
    check("ex1 a sixth loan for one member (the limit of 5 is not a key)", "accepted",
          attempt("s2e1", "insert into loan (card_no, isbn, copy_no, during) values (3, '305', 1, daterange('2027-04-01', '2027-04-30'))"))


def ex3():
    schema = frozenset("ABCDEF")
    f = [fdl("A", "B"), fdl("B", "C"), fdl("CD", "E"), fdl("E", "A"), fdl("F", "D")]
    check("ex3 closure of AF", "ABCDEF", "".join(sorted(closure("AF", f))))
    check("ex3 closure of F", "DF", "".join(sorted(closure("F", f))))
    check("ex3 closure of CF", "ABCDEF", "".join(sorted(closure("CF", f))))
    check("ex3 closure of BD", "ABCDE", "".join(sorted(closure("BD", f))))
    check("ex3 candidate keys", ["AF", "BF", "CF", "EF"], keys(schema, f))
    check("ex3 prime attributes", "ABCEF", "".join(sorted(set("".join(keys(schema, f))))))


def ex4():
    g = [fdl("A", "BC"), fdl("B", "C"), fdl("AB", "D"), fdl("D", "A"), fdl("C", "D")]
    cover = [fdl("A", "B"), fdl("B", "C"), fdl("C", "D"), fdl("D", "A")]
    check("ex4 the cover is equivalent to the input", True, equivalent(g, cover))
    ok = all(not (r <= closure(l, cover[:i] + cover[i + 1:])) for i, (l, r) in enumerate(cover))
    check("ex4 no FD of the cover is redundant", True, ok)
    check("ex4 all left sides are single attributes (nothing extraneous)", True, all(len(l) == 1 for l, _ in cover))
    check("ex4 step 1 gives 6 single-attribute rules", 6, len({(l, frozenset(a)) for l, r in g for a in r - l}))
    f2 = [(l, r) for l, r in g if (l, r) != (frozenset("AB"), frozenset("D"))] + [fdl("B", "D")]
    check("ex4 AB->D can be replaced by B->D (A is extraneous)", True, equivalent(g, f2))


def ex5():
    fresh("s2e5")
    pg.query("""
create table doctor_spec (doctor text primary key, specialty text not null);
create table patient_doc (patient text not null, doctor text not null references doctor_spec, primary key (patient, doctor));
insert into doctor_spec values ('Ward', 'cardiology'), ('Hale', 'cardiology');
""", "s2e5")
    check("ex5 first insert", "accepted", attempt("s2e5", "insert into patient_doc values ('Pia', 'Ward')"))
    check("ex5 second insert, same patient, same specialty", "accepted", attempt("s2e5", "insert into patient_doc values ('Pia', 'Hale')"))
    check("ex5 doctors of Pia in cardiology after the join", "2", pg.value("select count(*) from patient_doc p join doctor_spec d using (doctor) where p.patient = 'Pia' and d.specialty = 'cardiology'", "s2e5"))
    f = [fdl("PS", "D"), fdl("D", "S")]
    check("ex5 keys of R(P,D,S)", ["DP", "PS"], keys(frozenset("PDS"), f))
    pg.query("""
create table doc_spec3 (doctor text primary key, specialty text not null, unique (doctor, specialty));
create table pat_doc3 (patient text not null, specialty text not null, doctor text not null, primary key (patient, specialty),
                       foreign key (doctor, specialty) references doc_spec3 (doctor, specialty));
insert into doc_spec3 values ('Ward', 'cardiology'), ('Hale', 'cardiology'), ('Roy', 'oncology');
""", "s2e5")
    check("ex5 3NF design: first insert", "accepted", attempt("s2e5", "insert into pat_doc3 values ('Pia', 'cardiology', 'Ward')"))
    check("ex5 3NF design: second doctor of Pia in cardiology", "rejected 23505", attempt("s2e5", "insert into pat_doc3 values ('Pia', 'cardiology', 'Hale')"))
    check("ex5 3NF design: doctor with the wrong specialty", "rejected 23503", attempt("s2e5", "insert into pat_doc3 values ('Pia', 'oncology', 'Ward')"))
    check("ex5 3NF design: another specialty, another doctor", "accepted", attempt("s2e5", "insert into pat_doc3 values ('Pia', 'oncology', 'Roy')"))
    check("ex5 BCNF fragments DS and DP preserve D->S", True, preserved([frozenset("DS"), frozenset("DP")], [fdl("D", "S")]))
    check("ex5 BCNF fragments DS and DP preserve PS->D", False, preserved([frozenset("DS"), frozenset("DP")], [fdl("PS", "D")]))


def ex6():
    schema = frozenset("ABCDE")
    f = [fdl("A", "C"), fdl("B", "C"), fdl("C", "D"), fdl("DE", "C"), fdl("CE", "A")]
    check("ex6 decomposition AD, AB, BE, CDE, AE is lossless", True, chase(schema, [frozenset(x) for x in ["AD", "AB", "BE", "CDE", "AE"]], f))
    check("ex6 dropping the fragment AE makes it lossy", False, chase(schema, [frozenset(x) for x in ["AD", "AB", "BE", "CDE"]], f))


def ex7():
    fresh("s2e7")
    sql = """
create table ctb (course text, teacher text, book text, primary key (course, teacher, book));
insert into ctb values ('DB', 'Ng', 'Ullman'), ('DB', 'Ng', 'Garcia'), ('DB', 'Rao', 'Ullman'), ('DB', 'Rao', 'Garcia'), ('OS', 'Ng', 'Tanenbaum');
create table ct as select distinct course, teacher from ctb;
create table cb as select distinct course, book from ctb;
"""
    pg.query(sql, "s2e7")
    check("ex7 rows of the full table", "5", pg.value("select count(*) from ctb", "s2e7"))
    check("ex7 rows of the two projections", ["3", "3"], [pg.value("select count(*) from ct", "s2e7"), pg.value("select count(*) from cb", "s2e7")])
    check("ex7 rows of the join of the projections", "5", pg.value("select count(*) from ct join cb using (course)", "s2e7"))
    check("ex7 join minus original", "0", pg.value("select count(*) from (select course, teacher, book from ct join cb using (course) except select * from ctb) x", "s2e7"))
    pg.query("insert into ctb values ('DB', 'Ng', 'Silberschatz')", "s2e7")
    check("ex7 rows missing after adding only one book row", "1", pg.value(
        "select count(*) from (select t.course, t.teacher, b.book from (select distinct course, teacher from ctb) t join (select distinct course, book from ctb) b using (course) except select * from ctb) x", "s2e7"))


def ex8():
    fresh("s2e8")
    base = """
create table dept (dept_id int primary key, name text not null, manager_id int not null);
create table emp (emp_id int primary key, name text not null, dept_id int not null references dept);
alter table dept add constraint dept_manager foreign key (manager_id) references emp %s;
"""
    pg.query(base % "", "s2e8")
    check("ex8 plain foreign keys, dept first", "rejected 23503", attempt("s2e8", "insert into dept values (1, 'ER', 100)"))
    check("ex8 plain foreign keys, employee first", "rejected 23503", attempt("s2e8", "insert into emp values (100, 'Ann', 1)"))
    pg.recreate_db("s2e8")
    pg.query(base % "deferrable initially deferred", "s2e8")
    check("ex8 deferred, dept then employee in one transaction", "accepted", attempt("s2e8", "begin; insert into dept values (1, 'ER', 100); insert into emp values (100, 'Ann', 1); commit"))
    check("ex8 deferred, employee row missing at commit", "rejected 23503", attempt("s2e8", "begin; insert into dept values (2, 'Lab', 200); commit"))
    check("ex8 departments stored", "1", pg.value("select count(*) from dept", "s2e8"))


def ex9():
    fresh("s2e9")
    pg.query("""
create table orders (order_id int primary key, customer text not null, total int not null);
insert into orders values (1, 'ann', 50), (2, 'bo', 70), (3, 'cy', 20);
create table staff_login (username text, pass_hash text);
insert into staff_login values ('okafor', 'h$secret');
create function report_unsafe(p_customer text, p_min int, p_sort text) returns table (order_id int, customer text, total int) language plpgsql as $$
begin
    return query execute 'select order_id, customer, total from orders where customer = ''' || p_customer || ''' and total >= ' || p_min || ' order by ' || p_sort;
end $$;
create function report_safe(p_customer text, p_min int, p_sort text) returns table (order_id int, customer text, total int) language plpgsql as $$
declare col text := case p_sort when 'total' then 'total' when 'order_id' then 'order_id' when 'customer' then 'customer' end;
begin
    if col is null then raise exception 'invalid sort column' using errcode = '22023'; end if;
    return query execute format('select order_id, customer, total from orders where customer = $1 and total >= $2 order by %I', col) using p_customer, p_min;
end $$;
""", "s2e9")
    check("ex9 normal call returns the order of ann", "1", pg.value("select count(*) from report_unsafe('ann', 0, 'total')", "s2e9"))
    check("ex9 attack on p_customer returns all orders", "3", pg.value("select count(*) from report_unsafe($$x' or '1'='1$$, 0, 'total')", "s2e9"))
    check("ex9 the same input through the safe version", "0", pg.value("select count(*) from report_safe($$x' or '1'='1$$, 0, 'total')", "s2e9"))
    check("ex9 attack on p_sort runs a subquery on another table", "rejected 22012",
          attempt("s2e9", "select * from report_unsafe('ann', 0, '(select 1 / (count(*) - count(*)) from staff_login)')"))
    check("ex9 the same input to the safe version", "rejected 22023", attempt("s2e9", "select * from report_safe('ann', 0, '(select 1 / (count(*) - count(*)) from staff_login)')"))
    check("ex9 safe version, legal sort", "1", pg.value("select count(*) from report_safe('ann', 0, 'order_id')", "s2e9"))
    check("ex9 p_min is an int, so text cannot be injected through it", "rejected 22P02", attempt("s2e9", "select * from report_unsafe('ann', '0 or 1=1'::int, 'total')"))


def ex10():
    fresh("s2e10")
    pg.query("drop role if exists teacher_x; drop role if exists counsellor_x; drop role if exists student_x", "s2e10")
    try:
        pg.query("""
create table grade (student_id int not null, class_id int not null, teacher_id int not null, score int check (score between 0 and 100), remark text, primary key (student_id, class_id));
insert into grade values (1, 10, 7, 80, 'good'), (2, 10, 7, 55, 'weak'), (1, 20, 8, 90, 'great'), (3, 20, 8, 40, 'fail');
create role teacher_x; create role counsellor_x; create role student_x;
grant select, update (score) on grade to teacher_x;
grant select (student_id, class_id) on grade to counsellor_x;
grant select on grade to student_x;
alter table grade enable row level security;
create policy t_rows on grade for all to teacher_x using (teacher_id = current_setting('app.uid')::int) with check (teacher_id = current_setting('app.uid')::int);
create policy s_rows on grade for select to student_x using (student_id = current_setting('app.uid')::int);
create policy c_rows on grade for select to counsellor_x using (true);
""", "s2e10")

        def as_role(role, user, stmt):
            try:
                return pg.query("set role %s; set app.uid = '%s'; %s" % (role, user, stmt), "s2e10")[0][0]
            except pg.PgError as e:
                return "rejected " + (e.sqlstate or "?")
        check("ex10 teacher 7 sees", "2", as_role("teacher_x", 7, "select count(*) from grade"))
        check("ex10 teacher 8 sees", "2", as_role("teacher_x", 8, "select count(*) from grade"))
        check("ex10 student 1 sees", "2", as_role("student_x", 1, "select count(*) from grade"))
        check("ex10 student 1 cannot update", "rejected 42501", as_role("student_x", 1, "update grade set score = 100 where student_id = 1"))
        check("ex10 counsellor reads student and class", "4", as_role("counsellor_x", 5, "select count(student_id) from grade"))
        check("ex10 counsellor cannot read scores", "rejected 42501", as_role("counsellor_x", 5, "select sum(score) from grade"))
        check("ex10 teacher 7 changes a score of own class (rows updated)", "1", as_role("teacher_x", 7, "with u as (update grade set score = 85 where student_id = 1 and class_id = 10 returning 1) select count(*) from u"))
        check("ex10 teacher 7 changes a score of another teacher's class (rows updated)", "0", as_role("teacher_x", 7, "with u as (update grade set score = 100 where class_id = 20 returning 1) select count(*) from u"))
        check("ex10 teacher cannot delete", "rejected 42501", as_role("teacher_x", 7, "delete from grade where student_id = 1"))
        check("ex10 teacher cannot change a remark", "rejected 42501", as_role("teacher_x", 7, "update grade set remark = 'x' where student_id = 1"))
    finally:
        pg.query("reassign owned by teacher_x to student; drop owned by teacher_x; drop role if exists teacher_x; "
                 "reassign owned by counsellor_x to student; drop owned by counsellor_x; drop role if exists counsellor_x; "
                 "reassign owned by student_x to student; drop owned by student_x; drop role if exists student_x", "s2e10")


if __name__ == "__main__":
    for f in (ex1, ex3, ex4, ex5, ex6, ex7, ex8, ex9, ex10):
        try:
            f()
        except Exception as e:  # noqa: BLE001
            ok_all = False
            print("[FAIL] %s raised %s: %s" % (f.__name__, type(e).__name__, e))
    print("RESULT: ALL PASS" if ok_all else "RESULT: SOME FAILED")
    sys.exit(0 if ok_all else 1)
