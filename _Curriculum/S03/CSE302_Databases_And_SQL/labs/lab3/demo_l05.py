#!/usr/bin/env python3
"""Demos of lecture L05 (functional dependencies and normal forms).  Usage: python demo_l05.py <command>
Commands: anomalies, instance, closure, keys, cover, lossless, bcnf, synth, cszloss, mvd, denorm;
for the step-by-step page also: flat, pairs, closure_md, keys_md, witness, nf1, nf2, nf3, nfbcnf, nftest, joinback, split3, axioms, cover_order, preserve_trace."""
import sys
from itertools import combinations

from demolib import fresh, md as _md, rows, sql, title, pg


def md(db, text):
    _md(db, text, upper=True)   # psql folds the one-letter column aliases A, P, E ... to lower case; the page uses capitals


# The flat clinic table of L05.  A appointment, P patient, E patient e-mail, D doctor, S site of the doctor, K specialty,
# R room number, T start time.
NAMES = {"A": "appt_id", "P": "patient_id", "E": "email", "D": "doctor_id", "S": "site", "K": "specialty", "R": "room_no", "T": "start"}
SCHEMA = frozenset("APEDSKRT")
FDS = [("A", "PDRT"), ("P", "E"), ("E", "P"), ("D", "SK"), ("SRT", "A"), ("DT", "A")]


def fdset(pairs):
    return [(frozenset(l), frozenset(r)) for l, r in pairs]


def sh(x):
    return "".join(sorted(x)) if x else "{}"


def shf(fds):
    return ", ".join("%s->%s" % (sh(l), sh(r)) for l, r in fds)


def closure(x, fds, trace=False):
    res = set(x)
    n = 0
    changed = True
    if trace:
        print("start: %s" % sh(res))
    while changed:
        changed = False
        n += 1
        for l, r in fds:
            if l <= res and not r <= res:
                if trace:
                    print("pass %d: %s -> %s fires (left side inside %s), add %s" % (n, sh(l), sh(r), sh(res), sh(r - res)))
                res |= r
                changed = True
    if trace:
        print("no rule adds anything more: closure = %s" % sh(res))
    return frozenset(res)


def keys_of(schema, fds):
    keys = []
    for k in range(len(schema) + 1):
        for c in combinations(sorted(schema), k):
            x = frozenset(c)
            if not any(q <= x for q in keys) and schema <= closure(x, fds):
                keys.append(x)
    return keys


def violations(schema, fds):
    out = []
    for k in range(1, len(schema)):
        for c in combinations(sorted(schema), k):
            x = frozenset(c)
            cl = closure(x, fds) & schema
            if cl > x and cl != schema:
                out.append((x, cl - x))
    return out


def minimal_cover(fds, trace=False):
    work = []
    for l, r in fds:
        for a in sorted(r - l):
            if (l, frozenset(a)) not in work:
                work.append((l, frozenset(a)))
    if trace:
        print("1. single right sides, trivial parts dropped: " + shf(work))
    for i in range(len(work)):
        l, r = work[i]
        for a in sorted(l):
            smaller = l - {a}
            if smaller and r <= closure(smaller, work):
                if trace:
                    print("2. %s->%s: closure of %s under the current set contains %s, so %s is extraneous" % (sh(l), sh(r), sh(smaller), sh(r), a))
                l = smaller
        work[i] = (l, r)
    work = list(dict.fromkeys(work))
    if trace:
        print("   after left reduction: " + shf(work))
    i = 0
    while i < len(work):
        rest = work[:i] + work[i + 1:]
        if work[i][1] <= closure(work[i][0], rest):
            if trace:
                print("3. %s->%s follows from the others (closure of %s without it contains %s): remove it" % (sh(work[i][0]), sh(work[i][1]), sh(work[i][0]), sh(work[i][1])))
            work = rest
        else:
            i += 1
    if trace:
        print("minimal cover: " + shf(work))
    return work


def chase(schema, frags, fds, trace=False):
    attrs = sorted(schema)
    rows_ = []
    for i, f in enumerate(frags):
        rows_.append({a: ("a_" + a if a in f else "b%d%s" % (i + 1, a)) for a in attrs})

    def dump(label):
        if trace:
            print(label)
            print("      " + "  ".join("%-4s" % a for a in attrs))
            for i, r in enumerate(rows_):
                print("  R%d  " % (i + 1) + "  ".join("%-4s" % r[a] for a in attrs))
    dump("initial tableau (a_X = known value of X, bNX = unknown value in row N):")
    changed = True
    while changed:
        changed = False
        for l, r in fds:
            for x in rows_:
                for y in rows_:
                    if x is not y and all(x[a] == y[a] for a in l):
                        for a in sorted(r):
                            if x[a] != y[a]:
                                keep = x[a] if x[a].startswith("a_") else y[a]
                                drop = y[a] if keep == x[a] else x[a]
                                for t in rows_:
                                    if t[a] == drop:
                                        t[a] = keep
                                if trace:
                                    print("rows agree on %s, so %s -> %s forces %s = %s in column %s" % (sh(l), sh(l), a, drop, keep, a))
                                changed = True
    dump("final tableau:")
    ok = any(all(v.startswith("a_") for v in r.values()) for r in rows_)
    if trace:
        print("a row with only known values exists: %s  =>  %s" % (ok, "lossless" if ok else "lossy"))
    return ok


def bcnf_decompose(schema, fds, trace=False, depth=0):
    v = violations(schema, fds)
    pad = "  " * depth
    if not v:
        if trace:
            print("%s%s is in BCNF (keys: %s)" % (pad, sh(schema), ", ".join(sh(k) for k in keys_of(schema, fds))))
        return [schema]
    x, y = v[0]
    y = (closure(x, fds) & schema) - x
    if trace:
        print("%s%s: %s -> %s violates BCNF (%s is not a key of %s); split into %s and %s" % (pad, sh(schema), sh(x), sh(y), sh(x), sh(schema), sh(x | y), sh(schema - y)))
    return bcnf_decompose(x | y, fds, trace, depth + 1) + bcnf_decompose(schema - y, fds, trace, depth + 1)


def preserved(frags, fds):
    lost = []
    for l, r in fds:
        z = set(l)
        changed = True
        while changed:
            changed = False
            for f in frags:
                add = closure(z & f, fds) & f
                if not add <= z:
                    z |= add
                    changed = True
        if not r <= z:
            lost.append((l, r))
    return lost


def anomalies():
    fresh("l5", schema=False)
    title("the flat table and its data")
    sql("l5", """
create table visit_flat (
    appt_id int primary key, patient_id int not null, email text not null, doctor_id int not null, site text not null,
    specialty text not null, room_no int not null, start_ts timestamp not null);
insert into visit_flat
select g, 1 + g % 5, 'patient' || (1 + g % 5) || '@example.org', 10 + g % 3,
       case g % 3 when 0 then 'Harbour' when 1 then 'Harbour' else 'Hill' end,
       case g % 3 when 0 then 'general' when 1 then 'cardiology' else 'general' end,
       1 + g % 2, timestamp '2027-03-01 09:00' + g * interval '1 hour'
from generate_series(1, 12) g;
select * from visit_flat order by appt_id limit 5;
select count(*) as rows, count(distinct email) as emails from visit_flat;
""")
    title("update anomaly: one patient changes address, the form updates one row")
    sql("l5", """
select patient_id, count(*) as rows_to_change from visit_flat where patient_id = 1 group by patient_id;
update visit_flat set email = 'ada@new.example.org' where appt_id = 5;
select patient_id, count(distinct email) as different_emails, array_agg(distinct email) as emails
from visit_flat group by patient_id having count(distinct email) > 1;
""")
    title("deletion anomaly: delete the only appointment of a doctor")
    sql("l5", """
select count(*) as doctor_12_rows from visit_flat where doctor_id = 12;
delete from visit_flat where doctor_id = 12;
select distinct doctor_id, site, specialty from visit_flat order by 1;
""")
    title("insertion anomaly: a new doctor without a first appointment")
    sql("l5", "insert into visit_flat (doctor_id, site, specialty) values (13, 'Dunes', 'dermatology');")


def instance():
    fresh("l5i", schema=False)
    title("what the rows say and what the rules say")
    sql("l5i", """
create table visit (appt_id int primary key, patient_id int, email text, doctor_id int, room_no int);
insert into visit values (1, 1, 'ada@example.org', 10, 1), (2, 2, 'bo@example.org', 11, 2), (3, 1, 'ada@example.org', 12, 3);
-- violations of  room_no -> doctor_id  and of  patient_id -> email  in the rows we have
select 'room_no -> doctor_id' as dependency, count(*) as violating_groups
from (select room_no from visit group by room_no having count(distinct doctor_id) > 1) v
union all
select 'patient_id -> email', count(*) from (select patient_id from visit group by patient_id having count(distinct email) > 1) v;
insert into visit values (4, 3, 'cy@example.org', 11, 1);
select 'room_no -> doctor_id' as dependency, count(*) as violating_groups
from (select room_no from visit group by room_no having count(distinct doctor_id) > 1) v
union all
select 'patient_id -> email', count(*) from (select patient_id from visit group by patient_id having count(distinct email) > 1) v;
""")
    title("a dependency that is a rule becomes a key, and the server enforces it")
    sql("l5i", """
create table patient (patient_id int primary key, email text not null);
create table visit2 (appt_id int primary key, patient_id int not null references patient, doctor_id int not null);
insert into patient values (1, 'ada@example.org');
insert into patient values (1, 'ada@new.example.org');
""")


def closure_demo():
    title("closure of {D,T} under the flat table's dependencies")
    fds = fdset(FDS)
    print("dependencies: " + shf(fds))
    closure(frozenset("DT"), fds, trace=True)
    title("closure of {P} (not a key)")
    closure(frozenset("P"), fds, trace=True)


def keys_demo():
    fds = fdset(FDS)
    title("candidate keys of the flat table, smallest sets first")
    found = []
    for k in range(0, 4):
        for c in combinations(sorted(SCHEMA), k):
            x = frozenset(c)
            if any(q <= x for q in found):
                continue
            cl = closure(x, fds)
            if SCHEMA <= cl:
                found.append(x)
                print("size %d: %s has closure %s = all attributes: a key" % (k, sh(x), sh(cl)))
    print("candidate keys: " + ", ".join(sh(k) for k in found))
    print("prime attributes: " + sh(frozenset().union(*found)))
    print("non-prime attributes: " + sh(SCHEMA - frozenset().union(*found)))
    title("candidate keys by the shortcut: attributes that appear on no right side must be in every key")
    for fds2, schema in [(fdset([("A", "B"), ("B", "C")]), frozenset("ABCD"))]:
        rhs = frozenset().union(*[r for _, r in fds2])
        must = schema - rhs
        print("R(ABCD), A->B, B->C: never on a right side: %s; closure of %s = %s" % (sh(must), sh(must), sh(closure(must, fds2))))
        print("keys: " + ", ".join(sh(k) for k in keys_of(schema, fds2)))


def cover_demo():
    title("a minimal cover, step by step")
    fds = fdset([("A", "BC"), ("B", "C"), ("A", "B"), ("AB", "C"), ("AC", "D")])
    print("start: " + shf(fds))
    minimal_cover(fds, trace=True)
    title("the flat clinic table")
    minimal_cover(fdset(FDS), trace=True)


def lossless_demo():
    fds = fdset(FDS)
    title("binary test on (P,E) and (A,P,D,S,K,R,T)")
    r1, r2 = frozenset("PE"), frozenset("APDSKRT")
    inter = r1 & r2
    print("intersection %s, closure %s; R1 = %s inside it: %s" % (sh(inter), sh(closure(inter, fds)), sh(r1), r1 <= closure(inter, fds)))
    title("chase: three fragments of the flat table")
    chase(SCHEMA, [frozenset("PE"), frozenset("DSK"), frozenset("APDRT")], fds, trace=True)
    title("chase: a lossy split of the same table")
    chase(SCHEMA, [frozenset("APERT"), frozenset("DSKRT")], fds, trace=True)


def bcnf_demo():
    fds = fdset(FDS)
    title("BCNF decomposition of the flat table")
    frags = bcnf_decompose(SCHEMA, fds, trace=True)
    print("fragments: " + ", ".join(sh(f) for f in frags))
    lost = preserved(frags, fds)
    print("dependencies not preserved: " + (shf(lost) if lost else "none"))


def synth_demo():
    fds = fdset(FDS)
    title("3NF synthesis for the flat table")
    cover = minimal_cover(fds)
    print("minimal cover: " + shf(cover))
    groups = {}
    for l, r in cover:
        groups.setdefault(l, set()).update(r)
    frags = []
    for l, r in groups.items():
        print("group %s -> %s gives the table %s" % (sh(l), sh(r), sh(l | r)))
        frags.append(frozenset(l | r))
    frags = list(dict.fromkeys(frags))
    keys = keys_of(SCHEMA, fds)
    print("candidate keys of the whole table: " + ", ".join(sh(k) for k in keys))
    holds = [sh(k) for k in keys if any(k <= f for f in frags)]
    print("a fragment contains a key (%s): no key table has to be added" % ", ".join(holds))
    final = [f for f in frags if not any(f < g for g in frags)]
    print("tables left after dropping contained ones: " + ", ".join(sh(f) for f in final))
    lost = preserved(final, fds)
    print("dependencies not preserved: " + (shf(lost) if lost else "none"))


def cszloss():
    fresh("l5c", schema=False)
    title("addresses: C city, S street, Z zip.   CS -> Z and Z -> C")
    print("keys: " + ", ".join(sh(k) for k in keys_of(frozenset("CSZ"), fdset([("CS", "Z"), ("Z", "C")]))))
    print("BCNF violation: " + shf(violations(frozenset("CSZ"), fdset([("CS", "Z"), ("Z", "C")]))))
    sql("l5c", """
create table zip_city (zip text primary key, city text not null);
create table street_zip (street text not null, zip text not null references zip_city, primary key (street, zip));
insert into zip_city values ('10001', 'Springfield'), ('10002', 'Springfield');
insert into street_zip values ('Main St', '10001');
insert into street_zip values ('Main St', '10002');
select z.city, s.street, s.zip from street_zip s join zip_city z using (zip) order by 3;
select city, street, count(distinct zip) as zips from street_zip join zip_city using (zip) group by city, street having count(distinct zip) > 1;
""")
    title("the 3NF design: one table keeps CS -> Z as a key, a reference table keeps Z -> C")
    sql("l5c", """
create table zip_city3 (zip text primary key, city text not null, unique (zip, city));
create table addr (street text not null, city text not null, zip text not null, primary key (city, street),
                   foreign key (zip, city) references zip_city3 (zip, city));
insert into zip_city3 values ('10001', 'Springfield'), ('10002', 'Springfield'), ('20001', 'Shelbyville');
""")
    sql("l5c", """
insert into addr (city, street, zip) values ('Springfield', 'Main St', '10001');
insert into addr (city, street, zip) values ('Springfield', 'Main St', '10002');
insert into addr (city, street, zip) values ('Springfield', 'Elm St', '20001');
insert into addr (city, street, zip) values ('Springfield', 'Elm St', '10002');
select * from addr order by street;
""")


def mvd():
    fresh("l5m", schema=False)
    title("a doctor speaks languages and works at sites; the two facts are independent")
    sql("l5m", """
create table doc_lang_site (doctor text, lang text, site text, primary key (doctor, lang, site));
insert into doc_lang_site values ('Okafor', 'English', 'Harbour'), ('Okafor', 'English', 'Hill'),
                                 ('Okafor', 'Yoruba', 'Harbour'), ('Okafor', 'Yoruba', 'Hill');
select * from doc_lang_site order by 2, 3;
-- Dr Okafor learns French: the one fact needs one row per site
insert into doc_lang_site values ('Okafor', 'French', 'Harbour');
-- the table now says: French is spoken at Harbour but not at Hill. Which rows would the rule  doctor ->> lang  demand?
select d1.doctor, d1.lang, d2.site as missing_site
from doc_lang_site d1 join doc_lang_site d2 on d1.doctor = d2.doctor
where not exists (select 1 from doc_lang_site d3 where d3.doctor = d1.doctor and d3.lang = d1.lang and d3.site = d2.site)
group by 1, 2, 3 order by 2, 3;
""")
    title("4NF: one table per independent fact")
    sql("l5m", """
create table doc_lang as select distinct doctor, lang from doc_lang_site;
create table doc_site as select distinct doctor, site from doc_lang_site;
select (select count(*) from doc_lang_site) as rows_before, (select count(*) from doc_lang) as lang_rows, (select count(*) from doc_site) as site_rows;
select count(*) as rows_of_the_join from doc_lang join doc_site using (doctor);
""")
    title("with the French row removed the original equals the join of its projections (the MVD holds)")
    sql("l5m", """
delete from doc_lang_site where lang = 'French';
create temp table back as select l.doctor, l.lang, s.site from (select distinct doctor, lang from doc_lang_site) l join (select distinct doctor, site from doc_lang_site) s using (doctor);
select (select count(*) from (select * from back except select * from doc_lang_site) x) as in_join_not_in_table,
       (select count(*) from (select * from doc_lang_site except select * from back) x) as in_table_not_in_join;
""", echo=False)


def denorm():
    fresh("l5d", schema=False)
    sql("l5d", """
create table doctor (doctor_id int primary key, name text not null, specialty text not null);
insert into doctor select g, 'Dr ' || g, (array['general','cardiology','dermatology','oncology','pediatrics'])[1 + g % 5] from generate_series(1, 200) g;
create table appt (appt_id int primary key, patient_id int not null, doctor_id int not null references doctor, start_ts timestamp not null, note text not null);
insert into appt select g, 1 + (g::bigint * 7919) % 20000, 1 + (g::bigint * 104729) % 200, timestamp '2027-01-01' + g * interval '5 minutes', repeat('x', 40) from generate_series(1, 200000) g;
create index appt_patient on appt (patient_id);
create table appt_d as select a.*, d.name as doctor_name, d.specialty from appt a join doctor d using (doctor_id);
alter table appt_d add primary key (appt_id);
create index appt_d_patient on appt_d (patient_id);
create index appt_d_doctor on appt_d (doctor_id);
create index appt_doctor on appt (doctor_id);
vacuum analyze;
""", echo=False)
    title("table sizes in 8 KiB pages")
    sql("l5d", """
select relname, pg_relation_size(oid) / 8192 as pages, reltuples::bigint as rows
from pg_class where relname in ('doctor', 'appt', 'appt_d') order by 1;
""", echo=False)

    def buffers(q, label):
        p = pg.explain(q, "l5d")["Plan"]
        pages = p.get("Shared Hit Blocks", 0) + p.get("Shared Read Blocks", 0)
        print("%-58s pages touched %6d   rows %s" % (label, pages, p["Actual Rows"]))
    title("reads: pages touched by EXPLAIN (ANALYZE, BUFFERS)")
    buffers("select a.appt_id, a.start_ts, d.name from appt a join doctor d using (doctor_id) where a.patient_id = 4242", "one patient's appointments with doctor name, normalised")
    buffers("select appt_id, start_ts, doctor_name from appt_d where patient_id = 4242", "one patient's appointments with doctor name, denormalised")
    buffers("select d.specialty, count(*) from appt a join doctor d using (doctor_id) group by d.specialty", "appointments per specialty, normalised")
    buffers("select specialty, count(*) from appt_d group by specialty", "appointments per specialty, denormalised")
    buffers("select count(*) from appt where start_ts >= '2027-02-01' and start_ts < '2027-02-02'", "appointments of one day, narrow table")
    buffers("select count(*) from appt_d where start_ts >= '2027-02-01' and start_ts < '2027-02-02'", "appointments of one day, wide table")
    title("writes: Dr 7 changes specialty")
    sql("l5d", """
select count(*) as rows_to_rewrite, count(distinct (ctid::text::point)[0]) as heap_pages_to_rewrite from appt_d where doctor_id = 7;
select 1 as rows_to_rewrite, 1 as heap_pages_to_rewrite from doctor where doctor_id = 7;
begin;
update appt_d set specialty = 'oncology' where doctor_id = 7;
select count(*) as rows_rewritten from appt_d where xmin::text = txid_current()::text;
rollback;
""", echo=False)


FLAT_SQL = """
create table visit_flat (
    appt_id int primary key, patient_id int not null, email text not null, doctor_id int not null, site text not null,
    specialty text not null, room_no int not null, start_ts timestamp not null);
insert into visit_flat
select g, 1 + g % 5, 'patient' || (1 + g % 5) || '@example.org', 10 + g % 3,
       case g % 3 when 0 then 'Harbour' when 1 then 'Harbour' else 'Hill' end,
       case g % 3 when 0 then 'general' when 1 then 'cardiology' else 'general' end,
       1 + g % 2, timestamp '2027-03-01 09:00' + g * interval '1 hour'
from generate_series(1, 12) g;
"""
SHOW_FLAT = "select appt_id as A, patient_id as P, email as E, doctor_id as D, site as S, specialty as K, room_no as R, to_char(start_ts, 'HH24:MI') as T from "


def flat():
    fresh("l5f", schema=False)
    sql("l5f", FLAT_SQL, echo=False)
    title("the 12 rows of the flat table, one letter per column")
    md("l5f", SHOW_FLAT + "visit_flat order by appt_id")


def pairs():
    fresh("l5p", schema=False)
    sql("l5p", FLAT_SQL + "create table five as select * from visit_flat where appt_id in (1, 6, 7, 11, 12);", echo=False)
    title("the five rows")
    md("l5p", SHOW_FLAT + "five order by appt_id")
    title("all ten pairs of rows, and where each pair agrees")
    md("l5p", """select a.appt_id || '-' || b.appt_id as pair,
  case when a.patient_id = b.patient_id then 'same' else '' end as P,
  case when a.email = b.email then 'same' else '' end as E,
  case when a.doctor_id = b.doctor_id then 'same' else '' end as D,
  case when a.site = b.site then 'same' else '' end as S,
  case when a.specialty = b.specialty then 'same' else '' end as K,
  case when a.room_no = b.room_no then 'same' else '' end as R
from five a join five b on a.appt_id < b.appt_id order by a.appt_id, b.appt_id""")
    title("five dependencies tested on the ten pairs")
    md("l5p", """select dep, count(*) filter (where agree_left) as pairs_agreeing_on_left,
       count(*) filter (where agree_left and not agree_right) as of_them_disagreeing_on_right,
       case when count(*) filter (where agree_left and not agree_right) = 0 then 'no pair refutes it' else 'REFUTED' end as verdict
from (select d.dep, case d.dep when 'P -> E' then a.patient_id = b.patient_id when 'D -> S' then a.doctor_id = b.doctor_id
                      when 'D -> K' then a.doctor_id = b.doctor_id when 'R -> D' then a.room_no = b.room_no when 'S -> D' then a.site = b.site end as agree_left,
             case d.dep when 'P -> E' then a.email = b.email when 'D -> S' then a.site = b.site
                      when 'D -> K' then a.specialty = b.specialty when 'R -> D' then a.doctor_id = b.doctor_id when 'S -> D' then a.doctor_id = b.doctor_id end as agree_right
      from five a join five b on a.appt_id < b.appt_id, (values ('P -> E'), ('D -> S'), ('D -> K'), ('R -> D'), ('S -> D')) d(dep)) x
group by dep order by dep""")
    title("the pairs that refute R -> D and S -> D")
    md("l5p", """select 'R -> D' as dep, a.appt_id || '-' || b.appt_id as pair, 'room ' || a.room_no as agree_on, a.doctor_id || ' versus ' || b.doctor_id as but_differ
from five a join five b on a.appt_id < b.appt_id and a.room_no = b.room_no and a.doctor_id <> b.doctor_id
union all
select 'S -> D', a.appt_id || '-' || b.appt_id, a.site, a.doctor_id || ' versus ' || b.doctor_id
from five a join five b on a.appt_id < b.appt_id and a.site = b.site and a.doctor_id <> b.doctor_id order by 1, 2""")


def closure_steps(x, fds):
    res = set(x)
    out = []
    changed = True
    while changed:
        changed = False
        for l, r in fds:
            if l <= res and not r <= res:
                gained = r - res
                out.append((sh(l) + " -> " + sh(r), sh(res), sh(gained), sh(res | gained)))
                res |= r
                changed = True
    return out, frozenset(res)


def closure_md():
    fds = fdset(FDS)
    for x in ("DT", "P", "RS"):
        title("closure of %s" % x)
        steps, final = closure_steps(frozenset(x), fds)
        print("| step | rule that fires | held before | gained | held after |")
        print("| --- | --- | --- | --- | --- |")
        print("| 0 | (start) | | | %s |" % sh(frozenset(x)))
        for i, (rule, before, gained, after) in enumerate(steps, 1):
            print("| %d | %s | %s | %s | %s |" % (i, rule, before, gained, after))
        print()
        print("closure of %s = %s; all eight attributes: %s" % (x, sh(final), SCHEMA <= final))


def keys_md():
    fds = fdset(FDS)
    title("closures of all sets of size 1")
    print("| set | closure | all eight? |")
    print("| --- | --- | --- |")
    for c in sorted(SCHEMA):
        cl = closure(frozenset(c), fds)
        print("| %s | %s | %s |" % (c, sh(cl), "yes" if SCHEMA <= cl else "no"))
    print()
    title("sets of size 2 that do not contain the key A, grouped by closure")
    groups = {}
    for c in combinations(sorted(SCHEMA - {"A"}), 2):
        groups.setdefault(sh(closure(frozenset(c), fds)), []).append("".join(c))
    print("| closure | the pairs that have it |")
    print("| --- | --- |")
    for cl, ps in sorted(groups.items(), key=lambda kv: (-len(kv[0]), kv[0])):
        print("| %s%s | %s |" % (cl, " (all eight)" if len(cl) == 8 else "", ", ".join(ps)))
    print()
    print("pairs tried: %d" % sum(len(v) for v in groups.values()))
    title("sets of size 3 that contain no key found so far and whose closure is everything")
    found = [frozenset("A"), frozenset("DT")]
    for c in combinations(sorted(SCHEMA), 3):
        x = frozenset(c)
        if not any(q <= x for q in found) and SCHEMA <= closure(x, fds):
            print("%s -> all eight attributes: a key" % sh(x))
    print("size-3 sets tried that contain none of A, DT: %d" % sum(1 for c in combinations(sorted(SCHEMA), 3) if not any(q <= frozenset(c) for q in found)))
    print("searching every size up to eight columns finds the candidate keys: " + ", ".join(sh(k) for k in keys_of(SCHEMA, fds)))


def witness():
    fds = fdset(FDS)
    x = frozenset("P")
    cl = closure(x, fds)
    attrs = sorted(SCHEMA)
    title("the two-row relation for X = P: row 1 is all 0, row 2 is 0 inside the closure %s and 1 elsewhere" % sh(cl))
    print("| row | " + " | ".join(attrs) + " |")
    print("| --- | " + " | ".join("---" for _ in attrs) + " |")
    print("| t1 | " + " | ".join("0" for _ in attrs) + " |")
    print("| t2 | " + " | ".join("0" if a in cl else "1" for a in attrs) + " |")
    print()
    title("does every rule of F hold in it?")
    print("| rule | do t1 and t2 agree on the left side? | do they agree on the right side? | rule holds |")
    print("| --- | --- | --- | --- |")
    for l, r in fds:
        al, ar = l <= cl, r <= cl
        print("| %s -> %s | %s | %s | %s |" % (sh(l), sh(r), "yes" if al else "no", "yes" if ar else "no", "yes" if (not al or ar) else "NO"))
    print()
    print("P -> A in this relation: agree on P: yes; agree on A: no; so P -> A is refuted, and A is outside the closure %s" % sh(cl))


def nf1():
    fresh("l5n1", schema=False)
    title("1NF violated: several phone numbers packed into one cell")
    sql("l5n1", """
create table doctor_phones (doctor text primary key, phones text not null);
insert into doctor_phones values ('Okafor', '555-0101, 555-0102'), ('Lindqvist', '555-0201'), ('Moreau', '555-0301, 555-0302');
""", echo=False)
    md("l5n1", "select * from doctor_phones order by 1")
    sql("l5n1", """
select doctor from doctor_phones where phones = '555-0102';
select doctor from doctor_phones where phones like '%555-0102%';
insert into doctor_phones values ('Haas', '555-0102');
select doctor from doctor_phones where phones like '%555-0102%' order by 1;
""")
    title("the split: one row per number")
    sql("l5n1", """
create table doctor_phone (doctor text not null, phone text not null unique, primary key (doctor, phone));
insert into doctor_phone select doctor, trim(p) from doctor_phones, unnest(string_to_array(phones, ',')) p where doctor <> 'Haas';
""", echo=False)
    md("l5n1", "select * from doctor_phone order by 1, 2")
    sql("l5n1", """
select doctor from doctor_phone where phone = '555-0102';
insert into doctor_phone values ('Haas', '555-0102');
""")


def nf2():
    fresh("l5n2", schema=False)
    title("2NF violated: drug_name depends on drug_code, which is only half of the key")
    sql("l5n2", """
create table appt_drug (appt_id int, drug_code text, drug_name text not null, dose int not null, primary key (appt_id, drug_code));
insert into appt_drug values (101, 'ASP', 'Aspirin', 1), (101, 'STA', 'Statin', 1), (102, 'ASP', 'Aspirin', 2), (103, 'ASP', 'Aspirin', 1), (103, 'AMX', 'Amoxicillin', 3);
""", echo=False)
    md("l5n2", "select * from appt_drug order by 1, 2")
    sql("l5n2", """
update appt_drug set drug_name = 'Acetylsalicylic acid' where appt_id = 101 and drug_code = 'ASP';
select drug_code, count(distinct drug_name) as names from appt_drug group by drug_code order by 1;
insert into appt_drug (drug_code, drug_name, dose) values ('IBU', 'Ibuprofen', 1);
""")
    title("the split")
    sql("l5n2", """
create table drug (drug_code text primary key, drug_name text not null);
create table appt_drug2 (appt_id int, drug_code text references drug, dose int not null, primary key (appt_id, drug_code));
insert into drug values ('ASP', 'Aspirin'), ('STA', 'Statin'), ('AMX', 'Amoxicillin');
insert into appt_drug2 values (101, 'ASP', 1), (101, 'STA', 1), (102, 'ASP', 2), (103, 'ASP', 1), (103, 'AMX', 3);
""", echo=False)
    md("l5n2", "select * from drug order by 1")
    md("l5n2", "select * from appt_drug2 order by 1, 2")
    sql("l5n2", """
update drug set drug_name = 'Acetylsalicylic acid' where drug_code = 'ASP';
select a.appt_id, a.drug_code, d.drug_name from appt_drug2 a join drug d using (drug_code) where drug_code = 'ASP' order by 1;
insert into drug values ('IBU', 'Ibuprofen');
""")


def nf3():
    fresh("l5n3", schema=False)
    title("3NF violated: specialty depends on doctor_id, which is not a key of the table")
    sql("l5n3", """
create table appt3 (appt_id int primary key, doctor_id int not null, specialty text not null);
insert into appt3 values (1, 11, 'cardiology'), (2, 12, 'general'), (4, 11, 'cardiology'), (5, 12, 'general'), (6, 10, 'general'), (10, 11, 'cardiology');
""", echo=False)
    md("l5n3", "select * from appt3 order by 1")
    sql("l5n3", """
update appt3 set specialty = 'vascular surgery' where appt_id = 1;
select doctor_id, count(distinct specialty) as specialties from appt3 group by doctor_id order by 1;
insert into appt3 (doctor_id, specialty) values (13, 'dermatology');
""")
    title("the split")
    sql("l5n3", """
create table doctor3 (doctor_id int primary key, specialty text not null);
create table appt3b (appt_id int primary key, doctor_id int not null references doctor3);
insert into doctor3 values (10, 'general'), (11, 'cardiology'), (12, 'general');
insert into appt3b values (1, 11), (2, 12), (4, 11), (5, 12), (6, 10), (10, 11);
""", echo=False)
    md("l5n3", "select * from doctor3 order by 1")
    md("l5n3", "select * from appt3b order by 1")
    sql("l5n3", """
update doctor3 set specialty = 'vascular surgery' where doctor_id = 11;
select a.appt_id, a.doctor_id, d.specialty from appt3b a join doctor3 d using (doctor_id) where doctor_id = 11 order by 1;
insert into doctor3 values (13, 'dermatology');
""")


def nfbcnf():
    fresh("l5nb", schema=False)
    title("3NF but not BCNF: a zip code determines the city, and the zip is not a key")
    sql("l5nb", """
create table addr_all (city text, street text, zip text, primary key (city, street), unique (street, zip));
insert into addr_all values ('Springfield', 'Main St', '10001'), ('Springfield', 'Elm St', '10001'), ('Springfield', 'Oak Ave', '10002'), ('Shelbyville', 'Main St', '20001');
""", echo=False)
    md("l5nb", "select * from addr_all order by 1, 2")
    sql("l5nb", """
update addr_all set city = 'Springtown' where city = 'Springfield' and street = 'Main St';
select zip, count(distinct city) as cities from addr_all group by zip order by 1;
-- the same new fact in both designs: zip 10003 belongs to Springfield, and no street has been recorded yet
insert into addr_all (city, zip) values ('Springfield', '10003');
""")
    title("the split")
    sql("l5nb", """
create table zip_city (zip text primary key, city text not null);
create table street_zip (street text not null, zip text not null references zip_city, primary key (street, zip));
insert into zip_city values ('10001', 'Springfield'), ('10002', 'Springfield'), ('20001', 'Shelbyville');
insert into street_zip values ('Main St', '10001'), ('Elm St', '10001'), ('Oak Ave', '10002'), ('Main St', '20001');
""", echo=False)
    md("l5nb", "select * from zip_city order by 1")
    md("l5nb", "select * from street_zip order by 2, 1")
    sql("l5nb", """
update zip_city set city = 'Springtown' where zip = '10001';
insert into zip_city values ('10003', 'Springfield');
select s.street, s.zip, z.city from street_zip s join zip_city z using (zip) where zip = '10001' order by 1;
""")


def nftest():
    fds = fdset(FDS)
    keys = keys_of(SCHEMA, fds)
    prime = frozenset().union(*keys)
    print("candidate keys: " + ", ".join(sh(k) for k in keys) + "; prime attributes: " + sh(prime))
    print("| rule | left side a superkey? | right side (without the left side) all prime? | part of a key on the left, non-prime on the right? | breaks BCNF | breaks 3NF | breaks 2NF |")
    print("| --- | --- | --- | --- | --- | --- | --- |")
    for l, r in [(l, r) for l, r in fds]:
        sup = SCHEMA <= closure(l, fds)
        rp = (r - l) <= prime
        partial = any(l < k for k in keys) and not (r - l) <= prime
        print("| %s -> %s | %s | %s | %s | %s | %s | %s |" % (sh(l), sh(r), "yes" if sup else "no", "yes" if rp else "no", "yes" if partial else "no",
              "no" if sup else "YES", "no" if (sup or rp) else "YES", "YES" if partial else "no"))


def joinback():
    fresh("l5j", schema=False)
    sql("l5j", FLAT_SQL + "create table five as select * from visit_flat where appt_id in (1, 6, 7, 11, 12);", echo=False)
    title("the original: five rows of (appt, doctor, site)")
    md("l5j", "select appt_id as A, doctor_id as D, site as S from five order by 1")
    sql("l5j", """
create table a_s as select distinct appt_id as A, site as S from five;
create table d_s as select distinct doctor_id as D, site as S from five;
create table a_d as select distinct appt_id as A, doctor_id as D from five;
""", echo=False)
    title("lossy split: (A, S) and (D, S), sharing S, which is a key of neither")
    md("l5j", "select * from a_s order by 1")
    md("l5j", "select * from d_s order by 1")
    md("l5j", """select a.a as A, d.d as D, a.s as S, case when exists (select 1 from five f where f.appt_id = a.a and f.doctor_id = d.d) then '' else 'INVENTED' end as check
from a_s a join d_s d on d.s = a.s order by 1, 2""")
    sql("l5j", """
select count(*) as rows_after_join, (select count(*) from five) as rows_before from a_s a join d_s d on d.s = a.s;
""", echo=False)
    title("lossless split: (A, D) and (D, S), sharing D, which is a key of (D, S)")
    md("l5j", "select * from a_d order by 1")
    md("l5j", "select * from d_s order by 1")
    md("l5j", "select a.a as A, a.d as D, d.s as S from a_d a join d_s d on d.d = a.d order by 1")
    sql("l5j", """
select count(*) as rows_after_join from a_d a join d_s d on d.d = a.d;
select count(*) as invented from (select a.a, a.d, d.s from a_d a join d_s d on d.d = a.d except select appt_id, doctor_id, site from five) x;
select count(*) as lost from (select appt_id, doctor_id, site from five except select a.a, a.d, d.s from a_d a join d_s d on d.d = a.d) x;
""")
    title("the lossy join in numbers")
    sql("l5j", """
select count(*) as invented from (select a.a, d.d, a.s from a_s a join d_s d on d.s = a.s except select appt_id, doctor_id, site from five) x;
select count(*) as lost from (select appt_id, doctor_id, site from five except select a.a, d.d, a.s from a_s a join d_s d on d.s = a.s) x;
""")


def split3():
    fresh("l5s", schema=False)
    sql("l5s", FLAT_SQL, echo=False)
    title("the design the split gives: three tables made from the 12 rows")
    sql("l5s", """
create table patient (patient_id int primary key, email text not null unique);
create table doctor (doctor_id int primary key, site text not null, specialty text not null);
create table appt (appt_id int primary key, patient_id int not null references patient, doctor_id int not null references doctor, room_no int not null, start_ts timestamp not null);
insert into patient select distinct patient_id, email from visit_flat;
insert into doctor select distinct doctor_id, site, specialty from visit_flat;
insert into appt select appt_id, patient_id, doctor_id, room_no, start_ts from visit_flat;
""", echo=False)
    md("l5s", "select * from patient order by 1")
    md("l5s", "select * from doctor order by 1")
    md("l5s", "select appt_id as A, patient_id as P, doctor_id as D, room_no as R, to_char(start_ts, 'HH24:MI') as T from appt order by 1")
    sql("l5s", """
select (select count(*) from appt) as appt_rows, (select count(*) from patient) as patient_rows, (select count(*) from doctor) as doctor_rows;
select count(*) as rows_of_the_join, count(*) filter (where (a.appt_id, p.email, d.site, d.specialty) is not null) as complete_rows
from appt a join patient p using (patient_id) join doctor d using (doctor_id);
""", echo=False)
    title("the same three changes that failed in the flat table")
    sql("l5s", """
update patient set email = 'ada@new.example.org' where patient_id = 1;
select count(*) as emails_of_patient_1 from (select distinct email from patient where patient_id = 1) x;
delete from appt where doctor_id = 12;
select doctor_id, site, specialty from doctor where doctor_id = 12;
insert into doctor values (13, 'Dunes', 'dermatology');
""")
    title("what the three tables cannot refuse: two appointments in one room at one time")
    sql("l5s", """
insert into appt values (13, 1, 10, 1, '2027-03-02 09:00'), (14, 2, 11, 1, '2027-03-02 09:00');
""")
    md("l5s", """select a.appt_id as A, d.site as S, a.room_no as R, to_char(a.start_ts, 'HH24:MI') as T, a.doctor_id as D
from appt a join doctor d using (doctor_id) where a.appt_id in (13, 14) order by 1""")


def fd_check_sql(table, left, right):
    """SQL that counts the pairs of rows of `table` that agree on `left`, and of those the pairs that differ on `right`."""
    eq = lambda cols: " and ".join("a.%s = b.%s" % (c, c) for c in cols)
    ne = " or ".join("a.%s <> b.%s" % (c, c) for c in right)
    return ("select '%s -> %s' as dependency, count(*) as pairs_agreeing_on_left, count(*) filter (where %s) as of_them_differing_on_right "
            "from %s a join %s b on a.rid < b.rid and %s" % ("".join(left).upper(), "".join(right).upper(), ne, table, table, eq(left)))


def axioms():
    fresh("l5a", schema=False)
    sql("l5a", """
create table r (rid int primary key, a text, b text, c text);
insert into r values (1, 'Okafor', 'Harbour', '111'), (2, 'Okafor', 'Harbour', '111'), (3, 'Lindqvist', 'Harbour', '111'),
                     (4, 'Moreau', 'Hill', '222'), (5, 'Moreau', 'Hill', '222');
""", echo=False)
    title("five visits: A = doctor, B = site, C = telephone number of the site")
    md("l5a", "select rid as visit, a as A, b as B, c as C from r order by rid")
    title("each dependency tested on all pairs of rows")
    deps = [("a", "b"), ("b", "c"), ("a", "c"), ("ab", "c"), ("ab", "a"), ("c", "a"), ("b", "a")]
    q = " union all ".join(fd_check_sql("r", l, rr) for l, rr in deps)
    md("l5a", q.replace("as dependency", "as dependency").replace("select 'a -> b'", "select 'A -> B'"))


def cover_order():
    fds = fdset([("C", "BC"), ("BC", "D"), ("D", "BD")])
    print("start: " + shf(fds))
    work = []
    for l, r in fds:
        for a in sorted(r - l):
            if (l, frozenset(a)) not in work:
                work.append((l, frozenset(a)))
    print("step 1, single right sides: " + shf(work))

    def reduce_left(w):
        w = list(w)
        for i in range(len(w)):
            l, r = w[i]
            for a in sorted(l):
                if len(l) > 1 and r <= closure(l - {a}, w):
                    l = l - {a}
            w[i] = (l, r)
        return list(dict.fromkeys(w))

    def drop_redundant(w):
        w = list(w)
        i = 0
        while i < len(w):
            rest = w[:i] + w[i + 1:]
            if w[i][1] <= closure(w[i][0], rest):
                w = rest
            else:
                i += 1
        return w
    a = reduce_left(work)
    print("order 1-2-3: step 2 (shorten left sides) gives %s; step 3 (drop redundant) gives %s" % (shf(a), shf(drop_redundant(a))))
    b = drop_redundant(work)
    print("order 1-3-2: step 3 first gives %s; then step 2 gives %s" % (shf(b), shf(reduce_left(b))))
    final = reduce_left(b)
    redundant = [(l, r) for i, (l, r) in enumerate(final) if r <= closure(l, final[:i] + final[i + 1:])]
    print("in the second result, redundant rules left: " + (shf(redundant) if redundant else "none"))


def preserve_trace():
    fds = fdset(FDS)
    frags = [frozenset("ADPRT"), frozenset("EP"), frozenset("DKS")]
    print("fragments: " + ", ".join(sh(f) for f in frags))
    print("| rule | start Z | what each fragment adds | final Z | right side inside Z? |")
    print("| --- | --- | --- | --- | --- |")
    for l, r in fds:
        z = set(l)
        notes = []
        changed = True
        while changed:
            changed = False
            for f in frags:
                add = closure(z & f, fds) & f
                if not add <= z:
                    notes.append("%s adds %s" % (sh(f), sh(add - z)))
                    z |= add
                    changed = True
        print("| %s -> %s | %s | %s | %s | %s |" % (sh(l), sh(r), sh(l), "; ".join(notes) if notes else "nothing", sh(z), "yes" if r <= z else "NO: lost"))


if __name__ == "__main__":
    cmds = {"anomalies": anomalies, "instance": instance, "closure": closure_demo, "keys": keys_demo, "cover": cover_demo,
            "lossless": lossless_demo, "bcnf": bcnf_demo, "synth": synth_demo, "cszloss": cszloss, "mvd": mvd, "denorm": denorm,
            "flat": flat, "pairs": pairs, "closure_md": closure_md, "keys_md": keys_md, "witness": witness, "nf1": nf1, "nf2": nf2, "nf3": nf3,
            "nfbcnf": nfbcnf, "nftest": nftest, "joinback": joinback, "split3": split3, "axioms": axioms, "cover_order": cover_order, "preserve_trace": preserve_trace}
    if len(sys.argv) != 2 or sys.argv[1] not in cmds:
        print(__doc__)
        sys.exit(2)
    cmds[sys.argv[1]]()
