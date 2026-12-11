#!/usr/bin/env python3
"""Demos of lecture L04 (entity-relationship design).  Usage: python demo_l04.py <command>
Commands: schema, ternary, inherit, limits, overlap, keys; for the step-by-step pages also: weak, ternary2, rows, manymany, overlap_unique, refusals."""
import sys

from demolib import fresh, load_basic, md, rows, sql, title, pg, Narrator


def schema():
    fresh("l4")
    title("constraints of the clinic schema, by kind")
    sql("l4", """
select case contype when 'p' then 'primary key' when 'u' then 'unique' when 'f' then 'foreign key'
                    when 'c' then 'check' when 'x' then 'exclusion' end as kind, count(*)
from pg_constraint where connamespace = 'public'::regnamespace and contype in ('p','u','f','c','x')
group by contype order by 2 desc;
select conrelid::regclass as tbl, conname, pg_get_constraintdef(oid) as definition
from pg_constraint where contype = 'x' order by 2;
""", echo=False)


def ternary():
    fresh("l4t", schema=False)
    title("one ternary relationship, three binary ones")
    sql("l4t", """
create table presc (doctor text, patient text, drug text, primary key (doctor, patient, drug));
insert into presc values ('Okafor', 'Ada', 'aspirin'), ('Okafor', 'Bo', 'statin'), ('Lindqvist', 'Ada', 'statin');
create table d_p as select distinct doctor, patient from presc;
create table d_x as select distinct doctor, drug from presc;
create table p_x as select distinct patient, drug from presc;
select * from presc order by 1, 2, 3;
select dp.doctor, dp.patient, dx.drug
from d_p dp join d_x dx on dx.doctor = dp.doctor join p_x px on px.patient = dp.patient and px.drug = dx.drug
order by 1, 2, 3;
""")
    sql("l4t", """
select count(*) as true_rows,
       (select count(*) from d_p dp join d_x dx using (doctor) join p_x px on px.patient = dp.patient and px.drug = dx.drug) as joined_rows
from presc;
""", echo=False)


def inherit():
    title("mapping 1: one table for the whole hierarchy")
    pg.ensure_started(); pg.recreate_db("l4i")
    sql("l4i", """
create table staff1 (staff_id int primary key, name text not null, kind text not null check (kind in ('doctor','nurse','admin')),
                     licence text, specialty text, grade int,
                     check ((kind = 'doctor') = (licence is not null and specialty is not null)),
                     check ((kind = 'nurse') = (grade is not null)),
                     check (kind = 'doctor' or (licence is null and specialty is null)),
                     check (kind = 'nurse' or grade is null));
insert into staff1 values (10, 'Okafor', 'doctor', 'L-1001', 'general', null), (20, 'Aziz', 'nurse', null, null, 3), (30, 'Clark', 'admin', null, null, null);
create table appt1 (appt_id int primary key, doctor_id int not null references staff1);
insert into appt1 values (1, 20);
select * from staff1 order by 1;
""")
    title("mapping 2: one table per concrete class, no table for staff")
    sql("l4i", """
create table doctor2 (staff_id int primary key, name text not null, licence text not null, specialty text not null);
create table nurse2  (staff_id int primary key, name text not null, grade int not null);
insert into doctor2 values (10, 'Okafor', 'L-1001', 'general');
insert into nurse2  values (10, 'Aziz', 3);
select staff_id, name from doctor2 union all select staff_id, name from nurse2;
""")
    title("mapping 3: base table plus one table per subclass (the clinic schema)")
    fresh("l4")
    sql("l4", """
begin; set constraints all deferred;
insert into site values (1, 'Harbour', 10);
insert into staff values (10, 'Okafor', '2015-03-01', 'doctor'), (20, 'Aziz', '2019-05-01', 'nurse');
insert into doctor values (10, 'doctor', 'L-1001', 'general', 1);
commit;
insert into doctor values (20, 'doctor', 'L-1009', 'general', 1);
insert into nurse values (10, 'nurse', 2);
insert into doctor (staff_id, licence, specialty, home_site) values (20, 'L-1009', 'general', 1);
""")


def limits():
    fresh("l4"); load_basic("l4")
    title("what the keys of the clinic schema cannot enforce")
    sql("l4", """
-- 1. minimum cardinality: a site with no room at all
begin; set constraints all deferred;
insert into site values (3, 'Dunes', 13);
insert into staff values (13, 'Dr Haas', '2022-01-10', 'doctor');
insert into doctor values (13, 'doctor', 'L-1004', 'dermatology', 3);
commit;
select s.name, count(r.room_no) as rooms from site s left join room r using (site_id) group by s.name order by 1;
-- 2. a staff row of kind nurse without its nurse row
insert into staff values (22, 'Nurse Cole', '2023-02-01', 'nurse');
select s.staff_id, s.name from staff s where s.kind = 'nurse' and not exists (select 1 from nurse n where n.staff_id = s.staff_id);
-- 3. a maximum above one: rule 9 allows at most 8 appointments per doctor per day
insert into appointment (patient_id, doctor_id, site_id, room_no, during)
select 1, 10, 1, 1, tstzrange(ts, ts + interval '30 minutes') from generate_series(timestamptz '2027-03-01 09:00+00', timestamptz '2027-03-01 13:00+00', interval '30 minutes') ts;
select doctor_id, count(*) as appointments_that_day from appointment group by doctor_id;
""")
    sql("l4", """
-- what the keys do enforce: a doctor only sees patients at the home site, and the staff kind must match
insert into appointment (patient_id, doctor_id, site_id, room_no, during) values (2, 12, 1, 1, tstzrange('2027-03-02 09:00+00', '2027-03-02 09:30+00'));
insert into doctor values (22, 'doctor', 'L-1010', 'general', 1);
""", echo=True)


def overlap():
    fresh("l4"); load_basic("l4")
    title("overlapping bookings")
    sql("l4", """
insert into appointment (patient_id, doctor_id, site_id, room_no, during)
values (1, 10, 1, 1, tstzrange('2027-03-01 09:00+00', '2027-03-01 09:30+00'));
-- same doctor, half an hour overlap, other room, other patient
insert into appointment (patient_id, doctor_id, site_id, room_no, during)
values (2, 10, 1, 2, tstzrange('2027-03-01 09:15+00', '2027-03-01 09:45+00'));
-- same room, other doctor, overlap
insert into appointment (patient_id, doctor_id, site_id, room_no, during)
values (3, 11, 1, 1, tstzrange('2027-03-01 09:29+00', '2027-03-01 10:00+00'));
-- adjacent: the first ends at 09:30 and this one starts at 09:30
insert into appointment (patient_id, doctor_id, site_id, room_no, during)
values (2, 10, 1, 1, tstzrange('2027-03-01 09:30+00', '2027-03-01 10:00+00'));
-- the same patient in two places at once
insert into appointment (patient_id, doctor_id, site_id, room_no, during)
values (1, 11, 1, 2, tstzrange('2027-03-01 09:10+00', '2027-03-01 09:20+00'));
select appt_id, patient_id, doctor_id, room_no, during from appointment order by appt_id;
""")
    title("the ranges that adjacent bookings rely on")
    sql("l4", """
select tstzrange('2027-03-01 09:00+00', '2027-03-01 09:30+00') && tstzrange('2027-03-01 09:30+00', '2027-03-01 10:00+00') as half_open_adjacent,
       tstzrange('2027-03-01 09:00+00', '2027-03-01 09:30+00', '[]') && tstzrange('2027-03-01 09:30+00', '2027-03-01 10:00+00', '[]') as closed_adjacent;
""", echo=False)
    title("the index behind the constraint")
    sql("l4", "select indexrelid::regclass as index, pg_get_indexdef(indexrelid) from pg_index where indrelid = 'appointment'::regclass and indisexclusion order by 1;", echo=False)


def keys():
    fresh("l4k", schema=False)
    title("a natural key referenced by many rows, then the number changes")
    sql("l4k", """
create table doctor_n (licence text primary key, name text not null);
create table appt_n (appt_id int primary key, licence text not null references doctor_n on update cascade, patient int not null);
insert into doctor_n values ('L-1001', 'Okafor');
insert into appt_n select g, 'L-1001', g from generate_series(1, 5000) g;
begin;
update doctor_n set licence = 'MED-77-1001' where licence = 'L-1001';
select count(*) as appt_rows_rewritten from appt_n where xmin::text = txid_current()::text;
rollback;
create table doctor_s (doctor_id int generated always as identity primary key, licence text not null unique, name text not null);
create table appt_s (appt_id int primary key, doctor_id int not null references doctor_s, patient int not null);
insert into doctor_s (licence, name) values ('L-1001', 'Okafor');
insert into appt_s select g, 1, g from generate_series(1, 5000) g;
begin;
update doctor_s set licence = 'MED-77-1001' where licence = 'L-1001';
select count(*) as appt_rows_rewritten from appt_s where xmin::text = txid_current()::text;
rollback;
""")


def weak():
    fresh("l4w", schema=False)
    title("room_no alone as the key: the second site cannot have a room 1")
    sql("l4w", """
create table room_bad (room_no int primary key, site text not null, seats int not null);
insert into room_bad values (1, 'Harbour', 2), (2, 'Harbour', 1);
insert into room_bad values (1, 'Hill', 1);
""")
    title("(site, room_no) together as the key; the rooms go when the site goes")
    sql("l4w", """
create table site_w (site_id int primary key, name text not null);
create table room_w (site_id int not null references site_w on delete cascade, room_no int not null, seats int not null, primary key (site_id, room_no));
insert into site_w values (1, 'Harbour'), (2, 'Hill');
insert into room_w values (1, 1, 2), (1, 2, 1), (2, 1, 1);
insert into room_w values (2, 1, 5);
delete from site_w where site_id = 2;
""")
    md("l4w", "select * from room_w order by 1, 2")


def ternary2():
    fresh("l4t", schema=False)
    sql("l4t", """
create table presc (doctor text, patient text, drug text, primary key (doctor, patient, drug));
insert into presc values ('Okafor', 'Ada', 'aspirin'), ('Okafor', 'Bo', 'statin'), ('Lindqvist', 'Ada', 'statin');
create table d_p as select distinct doctor, patient from presc;
create table d_x as select distinct doctor, drug from presc;
create table p_x as select distinct patient, drug from presc;
""", echo=False)
    title("the three projections")
    md("l4t", "select * from d_p order by 1, 2")
    md("l4t", "select * from d_x order by 1, 2")
    md("l4t", "select * from p_x order by 1, 2")
    title("step 1: put d_p and d_x together on the doctor; is the pair (patient, drug) known in p_x?")
    md("l4t", """select dp.doctor, dp.patient, dx.drug, (px.patient is not null) as in_p_x, (pr.doctor is not null) as really_prescribed
from d_p dp join d_x dx on dx.doctor = dp.doctor
left join p_x px on px.patient = dp.patient and px.drug = dx.drug
left join presc pr on pr.doctor = dp.doctor and pr.patient = dp.patient and pr.drug = dx.drug
order by 1, 2, 3""")


def rows_demo():
    fresh("l4r"); load_basic("l4r")
    sql("l4r", """
insert into appointment (patient_id, doctor_id, site_id, room_no, during) values
 (1, 10, 1, 1, tstzrange('2027-03-01 09:00+00', '2027-03-01 09:30+00')), (2, 10, 1, 1, tstzrange('2027-03-01 09:30+00', '2027-03-01 10:00+00')),
 (3, 11, 1, 2, tstzrange('2027-03-01 09:00+00', '2027-03-01 09:30+00'));
insert into prescription values (10, 1, 'ASP', '2027-03-01', 30), (10, 1, 'ASP', '2027-04-01', 30), (11, 3, 'STA', '2027-03-01', 60);
create table doctor_language (staff_id int not null references doctor, language text not null, primary key (staff_id, language));
insert into doctor_language values (10, 'English'), (10, 'Yoruba'), (11, 'English'), (11, 'Swedish');
""", echo=False)
    for name, q in [("staff", "select * from staff order by 1"), ("doctor", "select staff_id, kind, licence, specialty, home_site from doctor order by 1"),
                    ("nurse", "select * from nurse order by 1"), ("site", "select * from site order by 1"), ("room", "select * from room order by 1, 2"),
                    ("patient", "select patient_id, name, born, email from patient order by 1"), ("drug", "select * from drug order by 1"),
                    ("appointment", "select appt_id, patient_id, doctor_id, site_id, room_no, during from appointment order by 1"),
                    ("prescription", "select * from prescription order by 1, 2, 3, 4"), ("doctor_language", "select * from doctor_language order by 1, 2")]:
        title(name)
        md("l4r", q)
    title("the same pair twice in doctor_language, and a prescription repeated on another date")
    sql("l4r", """
insert into doctor_language values (10, 'English');
insert into prescription values (10, 1, 'ASP', '2027-04-01', 30);
insert into prescription values (10, 1, 'ASP', '2027-05-01', 30);
""")


def manymany():
    rows_demo()


def overlap_unique():
    fresh("l4u", schema=False)
    title("a key that compares start times only")
    sql("l4u", """
create table appt_u (appt_id int generated always as identity primary key, doctor_id int not null, starts timestamptz not null, ends timestamptz not null,
                     unique (doctor_id, starts));
insert into appt_u (doctor_id, starts, ends) values (10, '2027-03-01 09:00+00', '2027-03-01 09:30+00');
insert into appt_u (doctor_id, starts, ends) values (10, '2027-03-01 09:15+00', '2027-03-01 09:45+00');
insert into appt_u (doctor_id, starts, ends) values (10, '2027-03-01 09:00+00', '2027-03-01 09:30+00');
""")
    md("l4u", "select appt_id, doctor_id, to_char(starts at time zone 'UTC', 'HH24:MI') as starts, to_char(ends at time zone 'UTC', 'HH24:MI') as ends from appt_u order by 1")
    md("l4u", """select a.appt_id as first, b.appt_id as second from appt_u a join appt_u b on a.doctor_id = b.doctor_id and a.appt_id < b.appt_id
where a.starts < b.ends and b.starts < a.ends""")


def refusals():
    fresh("l4x"); load_basic("l4x")
    sql("l4x", """
insert into appointment (patient_id, doctor_id, site_id, room_no, during) values (1, 10, 1, 1, tstzrange('2027-03-01 09:00+00', '2027-03-01 09:30+00'));
""", echo=False)
    title("patient e-mail: optional and unique")
    sql("l4x", """
insert into patient (name, born, email) values ('Fay', '1985-05-05', null);
insert into patient (name, born, email) values ('Gus', '1970-01-01', 'ada@example.org');
select count(*) as patients_without_email from patient where email is null;
""")
    title("one-to-many: the foreign key in the many table")
    sql("l4x", """
insert into appointment (patient_id, doctor_id, site_id, room_no, during) values (99, 10, 1, 1, tstzrange('2027-03-02 09:00+00', '2027-03-02 09:30+00'));
delete from patient where patient_id = 1;
""")
    title("one-to-one: a site has one head, and he works there")
    sql("l4x", """
insert into site values (3, 'Dunes', 10);
update site set head_doctor = 11 where site_id = 2;
""")


if __name__ == "__main__":
    cmds = {"schema": schema, "ternary": ternary, "inherit": inherit, "limits": limits, "overlap": overlap, "keys": keys,
            "weak": weak, "ternary2": ternary2, "rows": rows_demo, "manymany": manymany, "overlap_unique": overlap_unique, "refusals": refusals}
    if len(sys.argv) != 2 or sys.argv[1] not in cmds:
        print(__doc__); sys.exit(2)
    cmds[sys.argv[1]]()
