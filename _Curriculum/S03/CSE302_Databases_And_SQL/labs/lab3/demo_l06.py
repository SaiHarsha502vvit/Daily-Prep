#!/usr/bin/env python3
"""Demos of lecture L06 (integrity, views, triggers, privileges, application access, schema changes).
Usage: python demo_l06.py <command>
Commands: constraints, deferred, mincard, race, views, triggers, privileges, injection, alter, locks, expand;
for the step-by-step page also: fk_actions, injection_text, race_rollback, race_waitlist."""
import sys

from demolib import Narrator, fresh, load_basic, md, rows, sql, title, pg


def constraints():
    fresh("l6")
    load_basic("l6")
    title("CHECK: a rule about one row; NULL passes")
    sql("l6", """
insert into room values (1, 3, 0);
create table t_check (x int check (x > 0));
insert into t_check values (5), (null);
select * from t_check;
create table t_check2 (x int not null check (x > 0));
insert into t_check2 values (null);
insert into t_check2 values (-1);
insert into t_check2 values (5);
""")
    title("UNIQUE and NULL")
    sql("l6", """
insert into patient (name, born, email) values ('Fay', '1985-05-05', null);
select count(*) as patients_without_email from patient where email is null;
create table t_nn (email text unique nulls not distinct);
insert into t_nn values (null);
insert into t_nn values (null);
""")
    title("foreign key actions: what happens to the child when the parent row goes")
    sql("l6", """
create table parent (id int primary key);
create table c_cascade (id int primary key, p int references parent on delete cascade);
create table c_setnull (id int primary key, p int references parent on delete set null);
create table c_restrict (id int primary key, p int references parent on delete restrict);
insert into parent values (1), (2);
insert into c_cascade values (1, 1), (2, 1); insert into c_setnull values (1, 1), (2, 1); insert into c_restrict values (1, 2);
delete from parent where id = 1;
select 'cascade' as action, count(*) as children_left, count(p) as still_pointing from c_cascade
union all select 'set null', count(*), count(p) from c_setnull;
delete from parent where id = 2;
""")
    title("partial unique index: at most one open waiting-list entry per patient")
    sql("l6", """
create table waitlist (entry_id int generated always as identity primary key, patient_id int not null references patient, closed_at timestamptz);
create unique index one_open_entry on waitlist (patient_id) where closed_at is null;
insert into waitlist (patient_id) values (1);
insert into waitlist (patient_id) values (1);
update waitlist set closed_at = timestamptz '2027-03-01 10:00+00' where patient_id = 1;
insert into waitlist (patient_id) values (1);
select entry_id, patient_id, closed_at from waitlist order by 1;
""")


def deferred():
    fresh("l6d")
    title("circular foreign keys: a site needs its head, a doctor needs the site")
    sql("l6d", """
insert into site values (1, 'Harbour', 10);
begin;
insert into staff values (10, 'Dr Okafor', '2015-03-01', 'doctor');
insert into doctor values (10, 'doctor', 'L-1001', 'general', 1);
rollback;
""")
    sql("l6d", """
begin;
set constraints site_head_works_here deferred;
insert into site values (1, 'Harbour', 10);
insert into staff values (10, 'Dr Okafor', '2015-03-01', 'doctor');
insert into doctor values (10, 'doctor', 'L-1001', 'general', 1);
commit;
select s.name, d.licence from site s join doctor d on d.staff_id = s.head_doctor;
""")
    sql("l6d", """
begin;
set constraints site_head_works_here deferred;
insert into site values (2, 'Hill', 99);
select count(*) as sites_inside_the_transaction from site;
commit;
select count(*) as sites_after from site;
""")


def mincard():
    fresh("l6m", schema=False)
    title("rule 8 of L04: every site has at least one room, checked at COMMIT")
    sql("l6m", """
create table site (site_id int primary key, name text not null);
create table room (site_id int not null references site, room_no int not null, primary key (site_id, room_no));
create function site_needs_room() returns trigger language plpgsql as $$
begin
    if not exists (select 1 from room where site_id = new.site_id) then
        raise exception 'site % has no room', new.site_id using errcode = '23514';
    end if;
    return null;
end $$;
create constraint trigger site_has_room after insert on site deferrable initially deferred for each row execute function site_needs_room();
begin;
insert into site values (1, 'Harbour');
insert into room values (1, 1);
commit;
begin;
insert into site values (2, 'Hill');
commit;
select site_id, name from site order by 1;
""")


def race():
    pg.ensure_started()
    pg.recreate_db("l6r")
    pg.query("create extension btree_gist; create table booking_app (id int generated always as identity primary key, doctor int not null, during tstzrange not null)", "l6r")
    title("application-side check, no constraint: two sessions book the same doctor at the same time")
    a, b = Narrator("A", "l6r"), Narrator("B", "l6r")
    chk = "select count(*) from booking_app where doctor = 10 and during && tstzrange('2027-03-01 09:00+00', '2027-03-01 09:30+00')"
    ins = "insert into booking_app (doctor, during) values (10, tstzrange('2027-03-01 09:00+00', '2027-03-01 09:30+00'))"
    a.run("begin"); b.run("begin")
    a.run(chk); b.run(chk)
    a.run(ins); b.run(ins)
    a.run("commit"); b.run("commit")
    a.run("select id, doctor, during from booking_app order by id")
    title("the same rule as an exclusion constraint")
    pg.query("create table booking (id int generated always as identity primary key, doctor int not null, during tstzrange not null, "
             "exclude using gist (doctor with =, during with &&))", "l6r")
    ins2 = ins.replace("booking_app", "booking")
    a.run("begin")
    a.run(ins2)
    p = b.start(ins2)
    print("   B is waiting for a lock held by A: %s" % p.blocked())
    a.run("commit")
    print("B  (its INSERT now returns)")
    b.finish(p)
    a.run("select id, doctor, during from booking order by id")
    a.close(); b.close()


def views():
    fresh("l6v")
    load_basic("l6v")
    title("an updatable view")
    sql("l6v", """
create view v_patient_contact as select patient_id, name, email from patient;
update v_patient_contact set email = 'ada@new.example.org' where patient_id = 1;
select patient_id, email from patient where patient_id = 1;
create view v_appt_names as select a.appt_id, p.name as patient, a.during from appointment a join patient p using (patient_id);
update v_appt_names set patient = 'X' where appt_id = 1;
select table_name, is_updatable from information_schema.views where table_schema = 'public' order by 1;
""")
    title("WITH CHECK OPTION: the row that disappears")
    sql("l6v", """
create view v_adults as select patient_id, name, born from patient where born < date '2007-01-01';
insert into v_adults (name, born) values ('Gus', '2015-06-01');
select count(*) as visible_in_view from v_adults where name = 'Gus';
select count(*) as stored_in_table from patient where name = 'Gus';
create view v_adults_checked as select patient_id, name, born from patient where born < date '2007-01-01' with check option;
insert into v_adults_checked (name, born) values ('Hal', '2015-06-01');
update v_adults_checked set born = '2020-01-01' where name = 'Ada';
""")
    title("materialised view: a stored answer that goes stale")
    sql("l6v", """
create materialized view mv_patients_per_year as select extract(year from born)::int as yr, count(*) as patients from patient group by 1;
select * from mv_patients_per_year order by yr limit 3;
insert into patient (name, born) values ('Ivy', '1962-02-02');
select yr, patients from mv_patients_per_year where yr = 1962;
select count(*) as live_1962 from patient where born between '1962-01-01' and '1962-12-31';
refresh materialized view mv_patients_per_year;
select yr, patients from mv_patients_per_year where yr = 1962;
refresh materialized view concurrently mv_patients_per_year;
create unique index on mv_patients_per_year (yr);
refresh materialized view concurrently mv_patients_per_year;
""")


def triggers():
    fresh("l6t")
    load_basic("l6t")
    title("an audit trail with a row-level trigger")
    sql("l6t", """
create table patient_audit (audit_id bigint generated always as identity primary key, at timestamptz not null default now(), who text not null default current_user,
                            patient_id int not null, old_email text, new_email text);
create function audit_patient_email() returns trigger language plpgsql as $$
begin
    insert into patient_audit (patient_id, old_email, new_email) values (new.patient_id, old.email, new.email);
    return new;
end $$;
create trigger patient_email_audit after update of email on patient for each row when (old.email is distinct from new.email) execute function audit_patient_email();
update patient set email = 'ada@new.example.org' where patient_id = 1;
update patient set name = 'Ada L.' where patient_id = 1;
update patient set email = lower(email);
select patient_id, old_email, new_email from patient_audit order by audit_id;
""")
    title("row trigger versus statement trigger with a transition table")
    sql("l6t", """
create table fire_log (kind text, n int);
create function log_row() returns trigger language plpgsql as $$ begin insert into fire_log values ('row', 1); return null; end $$;
create function log_stmt() returns trigger language plpgsql as $$ begin insert into fire_log select 'statement', count(*) from changed; return null; end $$;
create trigger t_row after update on drug for each row execute function log_row();
create trigger t_stmt after update on drug referencing new table as changed for each statement execute function log_stmt();
update drug set name = name || '!';
select kind, count(*) as firings, sum(n) as rows_seen from fire_log group by kind order by kind;
""")
    title("what triggers hide")
    sql("l6t", """
create function keep_asp() returns trigger language plpgsql as $$ begin if old.drug_code = 'ASP' then return null; end if; return new; end $$;
create trigger a_keep before update on drug for each row execute function keep_asp();
update drug set name = 'renamed';
select drug_code, name from drug order by 1;
select tgname, tgrelid::regclass as on_table, tgenabled from pg_trigger where not tgisinternal order by tgrelid::regclass::text, tgname;
""")


def privileges():
    fresh("l6p")
    load_basic("l6p")
    sql("l6p", """
insert into appointment (patient_id, doctor_id, site_id, room_no, during) values
 (1, 10, 1, 1, tstzrange('2027-03-01 09:00+00', '2027-03-01 09:30+00')), (2, 10, 1, 1, tstzrange('2027-03-01 10:00+00', '2027-03-01 10:30+00')),
 (3, 11, 1, 2, tstzrange('2027-03-01 09:00+00', '2027-03-01 09:30+00'));
drop role if exists desk_demo; drop role if exists doctor_demo;
""", echo=False)
    title("least privilege with column grants")
    sql("l6p", """
create role desk_demo;
grant select (patient_id, name) on patient to desk_demo;
grant update (email) on patient to desk_demo;
set role desk_demo;
select * from patient;
select patient_id, name from patient order by 1 limit 2;
update patient set email = 'ada@new.example.org' where patient_id = 1;
update patient set name = 'Ada X' where patient_id = 1;
delete from patient where patient_id = 5;
reset role;
""")
    title("row-level security: each doctor sees only their own appointments")
    sql("l6p", """
create role doctor_demo;
grant select on appointment to doctor_demo;
alter table appointment enable row level security;
create policy own_rows on appointment for select to doctor_demo using (doctor_id = current_setting('app.doctor_id')::int);
select count(*) as rows_for_the_owner from appointment;
set role doctor_demo;
set app.doctor_id = '10';
select appt_id, doctor_id from appointment order by 1;
set app.doctor_id = '11';
select appt_id, doctor_id from appointment order by 1;
reset role;
""")
    sql("l6p", """
reassign owned by desk_demo to student; drop owned by desk_demo; drop role desk_demo;
reassign owned by doctor_demo to student; drop owned by doctor_demo; drop role doctor_demo;
""", echo=False)


def injection():
    fresh("l6i")
    load_basic("l6i")
    sql("l6i", """
create table staff_login (staff_id int primary key, username text not null, pass_hash text not null);
insert into staff_login values (10, 'okafor', 'h$9f2a-secret'), (30, 'clark', 'h$77be-secret');
create function find_patients_unsafe(p_name text) returns table (patient_id int, name text) language plpgsql as $$
begin
    return query execute 'select patient_id, name from patient where name = ''' || p_name || '''';
end $$;
create function find_patients_safe(p_name text) returns table (patient_id int, name text) language plpgsql as $$
begin
    return query execute 'select patient_id, name from patient where name = $1' using p_name;
end $$;
""", echo=False)
    title("the deliberately vulnerable function")
    sql("l6i", """
select * from find_patients_unsafe('Ada');
select * from find_patients_unsafe($$' or '1'='1$$);
select * from find_patients_unsafe($$x' union select staff_id, pass_hash from staff_login --$$);
""")
    title("the same inputs through a parameter")
    sql("l6i", """
select * from find_patients_safe($$' or '1'='1$$);
select * from find_patients_safe($$x' union select staff_id, pass_hash from staff_login --$$);
select * from find_patients_safe('Ada');
""")
    title("an application that builds its statement as text (the simple protocol accepts several statements)")
    name = "x'; delete from patient; --"
    statement = "select patient_id, name from patient where name = '" + name + "'"
    print("the application builds:  " + statement)
    print("patients before: " + pg.value("select count(*) from patient", "l6i"))
    try:
        pg.query(statement, "l6i")
    except pg.PgError as e:
        print("error: %s" % e)
    print("patients after:  " + pg.value("select count(*) from patient", "l6i"))
    title("parse before bind: the parameter never becomes SQL")
    pg.query("insert into patient (name, born) values ('Ada', '1980-04-02'), ('Bo', '1975-11-30'), ('Cy', '1999-07-21'), ('Di', '1990-01-09'), ('Ed', '1962-12-25')", "l6i")
    s = Narrator("S", "l6i")
    s.run("select count(*) from patient")
    s.run("prepare find(text) as select patient_id, name from patient where name = $1")
    s.run("execute find('x''; delete from patient; --')")
    s.run("select count(*) from patient")
    s.run("prepare bad(text) as select count(*) from $1")
    s.close()
    title("what a parameter cannot be: an identifier")
    sql("l6i", """
create function rows_of(tbl text) returns bigint language plpgsql as $$
declare n bigint; begin execute format('select count(*) from %I', tbl) into n; return n; end $$;
select rows_of('patient');
select rows_of('patient; delete from patient');
select rows_of(tbl) from (values ('patient'), ('drug'), ('pg_shadow')) v(tbl) where to_regclass(tbl) is not null and tbl in ('patient', 'drug');
""")


def alter():
    fresh("l6a", schema=False)
    sql("l6a", """
create table big (id int primary key, code varchar(20) not null, pad text not null, amount numeric(10,2) not null);
insert into big select g, 'c' || g, repeat('x', 20), g from generate_series(1, 100000) g;
create table filenode_log (step text, before_node oid, after_node oid);
""", echo=False)
    steps = [
        ("add column z int", "alter table big add column z int"),
        ("add column c1 int default 7", "alter table big add column c1 int default 7"),
        ("add column created_at timestamptz default now()", "alter table big add column created_at timestamptz default now()"),
        ("add column c2 float default random()", "alter table big add column c2 float default random()"),
        ("alter column id type bigint", "alter table big alter column id type bigint"),
        ("alter column amount type numeric(12,2)", "alter table big alter column amount type numeric(12,2)"),
        ("alter column amount type numeric(12,3)", "alter table big alter column amount type numeric(12,3)"),
        ("alter column code type varchar(40)", "alter table big alter column code type varchar(40)"),
        ("alter column code type varchar(10)", "alter table big alter column code type varchar(10)"),
        ("alter column z set not null (after filling z)", "update big set z = 0; alter table big alter column z set not null"),
        ("add check (id > 0)", "alter table big add check (id > 0)"),
        ("add check (id < 10000000) not valid", "alter table big add constraint small_id check (id < 10000000) not valid"),
        ("validate constraint small_id", "alter table big validate constraint small_id"),
        ("add column g generated always as (id * 2) stored", "alter table big add column g int generated always as (id * 2) stored"),
        ("drop column pad", "alter table big drop column pad"),
        ("create index on big (code)", "create index on big (code)"),
    ]
    title("does the command write a new copy of the table?  (the table's file number before and after)")
    print("%-52s %s" % ("command", "table rewritten?"))
    for label, cmd in steps:
        before = pg.value("select pg_relation_filenode('big')", "l6a")
        try:
            pg.query(cmd, "l6a")
            after = pg.value("select pg_relation_filenode('big')", "l6a")
            print("%-52s %s" % (label, "yes (new file)" if before != after else "no"))
        except pg.PgError as e:
            print("%-52s error: %s" % (label, e))
    title("an UPDATE keeps the file number but writes a second copy of every row inside it")
    before, pages = pg.value("select pg_relation_filenode('big')", "l6a"), pg.value("select pg_relation_size('big') / 8192", "l6a")
    pg.query("update big set z = 1", "l6a")
    print("pages before: %s, pages after: %s" % (pages, pg.value("select pg_relation_size('big') / 8192", "l6a")))
    print("same file as before the update: %s" % (before == pg.value("select pg_relation_filenode('big')", "l6a")))


def locks():
    fresh("l6l", schema=False)
    sql("l6l", "create table big (id int primary key, v int); insert into big select g, g from generate_series(1, 1000) g;", echo=False)
    title("an ALTER TABLE waits for one reader, and then everybody waits behind the ALTER")
    a, b, c = Narrator("A", "l6l"), Narrator("B", "l6l"), Narrator("C", "l6l")
    for s in (a, b, c):
        s.run("set application_name = '%s'" % s.label, show=False)
    a.run("begin")
    a.run("select count(*) from big")
    pb = b.start("alter table big add column z int")
    print("   B waits for a lock: %s" % pb.blocked())
    pc = c.start("select count(*) from big")
    print("   C (a plain SELECT) waits for a lock: %s" % pc.blocked())
    a.run("select l.mode, l.granted, x.application_name as session from pg_locks l join pg_stat_activity x using (pid) where l.relation = 'big'::regclass and l.locktype = 'relation' order by l.granted desc, x.application_name")
    a.run("commit")
    print("B  (its ALTER now returns)")
    b.finish(pb)
    print("C  (its SELECT now returns)")
    c.finish(pc)
    title("the remedy: give up instead of queueing")
    a.run("begin")
    a.run("select count(*) from big")
    b.run("set lock_timeout = '300ms'")
    b.run("alter table big add column z2 int")
    c.run("select count(*) from big")
    a.run("commit")
    title("CREATE INDEX blocks writers; the lock that CREATE INDEX CONCURRENTLY holds does not")
    a.run("begin")
    a.run("create index big_v on big (v)")
    a.run("select mode from pg_locks where relation = 'big'::regclass and pid = pg_backend_pid()")
    pb = b.start("insert into big values (5000, 1)")
    print("   an INSERT waits while the index build runs: %s" % pb.blocked())
    a.run("commit")
    print("B  (its INSERT now returns)")
    b.finish(pb)
    a.run("begin")
    a.run("lock table big in share update exclusive mode")
    pb = b.start("insert into big values (5001, 1)")
    print("   an INSERT waits while a SHARE UPDATE EXCLUSIVE lock is held: %s" % pb.blocked())
    b.finish(pb)
    a.run("commit")
    for s in (a, b, c):
        s.close()


def expand():
    fresh("l6x")
    load_basic("l6x")
    title("rename patient.email to contact_email without stopping the clinic: expand, migrate, contract")
    sql("l6x", """
insert into patient (name, born, email) select 'P' || g, date '1970-01-01' + g, 'p' || g || '@example.org' from generate_series(1, 2500) g;
-- 1. expand: add the new column (instant), and keep both columns equal for new writes
alter table patient add column contact_email text;
create function sync_email() returns trigger language plpgsql as $$
begin
    if tg_op = 'INSERT' or new.email is distinct from old.email then new.contact_email := new.email;
    elsif new.contact_email is distinct from old.contact_email then new.email := new.contact_email; end if;
    return new;
end $$;
create trigger sync_email before insert or update on patient for each row execute function sync_email();
select count(*) as rows_to_copy from patient where contact_email is distinct from email;
""")
    sql("l6x", """
-- 2. migrate: copy old rows in batches, each batch its own short transaction
update patient set contact_email = email where patient_id in (select patient_id from patient where contact_email is distinct from email order by patient_id limit 1000);
update patient set contact_email = email where patient_id in (select patient_id from patient where contact_email is distinct from email order by patient_id limit 1000);
update patient set contact_email = email where patient_id in (select patient_id from patient where contact_email is distinct from email order by patient_id limit 1000);
select count(*) as rows_still_to_copy from patient where contact_email is distinct from email;
-- old code (writes email) and new code (writes contact_email) both keep working
update patient set email = 'old-code@example.org' where patient_id = 1;
update patient set contact_email = 'new-code@example.org' where patient_id = 2;
select patient_id, email, contact_email from patient where patient_id in (1, 2) order by 1;
""")
    sql("l6x", """
-- 3. contract, after every reader and writer uses contact_email
drop trigger sync_email on patient;
drop function sync_email();
alter table patient drop column email;
select column_name from information_schema.columns where table_name = 'patient' order by ordinal_position;
""")


def fk_actions():
    fresh("l6f", schema=False)
    sql("l6f", """
create table parent (id int primary key, label text);
create table c_cascade (id int primary key, p int references parent on delete cascade);
create table c_setnull (id int primary key, p int references parent on delete set null);
create table c_restrict (id int primary key, p int references parent on delete restrict);
insert into parent values (1, 'one'), (2, 'two');
insert into c_cascade values (1, 1), (2, 1); insert into c_setnull values (1, 1), (2, 1); insert into c_restrict values (1, 2);
""", echo=False)
    title("before")
    for t in ("parent", "c_cascade", "c_setnull", "c_restrict"):
        print(t)
        md("l6f", "select * from %s order by 1" % t)
    title("delete the parent row 1")
    sql("l6f", "delete from parent where id = 1;")
    for t in ("parent", "c_cascade", "c_setnull"):
        print(t)
        md("l6f", "select * from %s order by 1" % t)
    title("delete the parent row 2, which the restrict child still points to")
    sql("l6f", "delete from parent where id = 2;")
    print("c_restrict")
    md("l6f", "select * from c_restrict order by 1")


def injection_text():
    fresh("l6j")
    load_basic("l6j")
    title("the text of the statement that arrives at the server")
    sql("l6j", """
create table inputs (n int primary key, typed text);
insert into inputs values (1, 'Ada'), (2, $$' or '1'='1$$), (3, $$x' union select staff_id, pass_hash from staff_login --$$);
""", echo=False)
    md("l6j", """select n, typed, 'select patient_id, name from patient where name = ''' || typed || '''' as statement_built_by_concatenation from inputs order by n""")
    title("with a parameter: the statement is always the same text, and the value travels separately")
    md("l6j", """select n, 'select patient_id, name from patient where name = $1' as statement, typed as value_bound_to_1 from inputs order by n""")
    title("how many rows does each statement select?")
    sql("l6j", """
select count(*) as ada_only from patient where name = 'Ada';
select count(*) as or_1_equals_1 from patient where name = '' or '1'='1';
select count(*) as parameter_with_the_same_text from patient where name = $$' or '1'='1$$;
""")


def race_rollback():
    pg.ensure_started()
    pg.recreate_db("l6rb")
    pg.query("create extension btree_gist; create table booking (id int generated always as identity primary key, doctor int not null, during tstzrange not null, "
             "exclude using gist (doctor with =, during with &&))", "l6rb")
    title("the exclusion constraint again, but this time session A rolls back")
    a, b = Narrator("A", "l6rb"), Narrator("B", "l6rb")
    ins = "insert into booking (doctor, during) values (11, tstzrange('2027-03-01 09:00+00', '2027-03-01 09:30+00'))"
    a.run("begin")
    a.run(ins)
    p = b.start(ins)
    print("   B is waiting for a lock held by A: %s" % p.blocked())
    a.run("rollback")
    print("B  (its INSERT now returns)")
    b.finish(p)
    a.run("select id, doctor, during from booking order by id")
    a.close(); b.close()


def race_waitlist():
    fresh("l6w")
    load_basic("l6w")
    sql("l6w", "create table waitlist (entry_id int generated always as identity primary key, patient_id int not null references patient, closed_at timestamptz);", echo=False)
    title("one statement, no constraint: insert unless an open entry exists")
    a, b = Narrator("A", "l6w"), Narrator("B", "l6w")
    st = "insert into waitlist (patient_id) select 1 where not exists (select 1 from waitlist where patient_id = 1 and closed_at is null)"
    a.run("begin"); b.run("begin")
    a.run(st); b.run(st)
    a.run("commit"); b.run("commit")
    a.run("select entry_id, patient_id, closed_at from waitlist order by 1")
    title("the same with the partial unique index")
    sql("l6w", "truncate waitlist; create unique index one_open_entry on waitlist (patient_id) where closed_at is null;", echo=False)
    a.run("begin"); b.run("begin")
    a.run(st)
    p = b.start(st)
    print("   B is waiting for a lock held by A: %s" % p.blocked())
    a.run("commit")
    print("B  (its INSERT now returns)")
    b.finish(p)
    b.run("rollback")
    a.run("select entry_id, patient_id, closed_at from waitlist order by 1")
    a.close(); b.close()


if __name__ == "__main__":
    cmds = {"constraints": constraints, "deferred": deferred, "mincard": mincard, "race": race, "views": views, "triggers": triggers,
            "privileges": privileges, "injection": injection, "alter": alter, "locks": locks, "expand": expand,
            "fk_actions": fk_actions, "injection_text": injection_text,
            "race_rollback": race_rollback, "race_waitlist": race_waitlist}
    if len(sys.argv) != 2 or sys.argv[1] not in cmds:
        print(__doc__)
        sys.exit(2)
    cmds[sys.argv[1]]()
