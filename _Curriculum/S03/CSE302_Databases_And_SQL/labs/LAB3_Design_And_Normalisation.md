> **Navigation**: [← B3-DB syllabus](../README.md) · Weeks 4-6 · Lectures: [L04](../lectures/L04_Entity_Relationship_Design.md), [L05](../lectures/L05_Functional_Dependencies_And_Normal_Forms.md), [L06](../lectures/L06_Integrity_Views_Triggers_And_Application_Access.md) · Exercises: [Sheet 2](../exercises/SHEET2_Design_And_Normalisation.md)

# Lab 3 — Design and Normalisation

| | |
| --- | --- |
| **Goal** | Part A: write the algorithms of L05 (closure, keys, minimal cover, BCNF test and decomposition, 3NF synthesis, lossless-join chase, dependency preservation) and watch a grader that never compares with a fixed answer accept every correct one. Part B: turn a requirement written in prose into DDL that refuses every wrong state, including a double booking made by two sessions at the same moment. |
| **Outcomes tested** | B3-DB outcomes 3 (design a schema from a requirement), 4 (normalise: closures, keys, BCNF and 3NF decomposition, lossless proof) and 5 (protect data with constraints) |
| **Time** | about 6 hours: 1 hour for the steps, 3 for Part A, 2 for Part B |
| **Environment** | PostgreSQL 15 or newer (verified on 17.4) with the contrib extension `btree_gist` (included in the standard installers and in the Ubuntu package `postgresql-contrib`), and Python 3.10 or newer. Nothing is downloaded. |
| **Files** | Everything is in [`lab3/`](lab3/). Lecture demos: [`demo_l04.py`](lab3/demo_l04.py), [`demo_l05.py`](lab3/demo_l05.py), [`demo_l06.py`](lab3/demo_l06.py) with [`demolib.py`](lab3/demolib.py) and [`clinic_schema.sql`](lab3/clinic_schema.sql). Your files: [`lab3_student.py`](lab3/lab3_student.py) (Part A) and [`lab3_schema.sql`](lab3/lab3_schema.sql) (Part B). Grader: [`check_lab3.py`](lab3/check_lab3.py). Wrong solutions: [`mutants/`](lab3/mutants/). Sheet answers: [`sheet2_check.py`](lab3/sheet2_check.py). |
| **Graded by** | `python check_lab3.py lab3_student.py lab3_schema.sql` must print `RESULT: ALL PASS` (exit code 0) |
| **Verified on** | Windows 11 Home (10.0.26200), PostgreSQL 17.4 (private server of `pgcourse.py`), Python 3.13. Counts and outputs below depend on fixed seeds and constants only, so yours must match exactly, except where a line says otherwise. |

## Setup

The demos and the grader import `pgcourse.py` from the folder above `lab3/`, so work **inside the course's `labs/` folder** (or copy the whole `labs/` folder, not just `lab3/`, to somewhere you like):

```bash
cp -r labs ~/db-labs && cd ~/db-labs
python check_setup.py            # must end with RESULT: ALL PASS
cd lab3
```

Your answers go into the two files `lab3_student.py` and `lab3_schema.sql` in this folder. The grader uses its own private database, created and dropped by itself.

## Step 1 — Closure by hand, then by machine

On paper, compute the closure of {D, T} for the clinic's flat table with the dependencies A → DPRT, P → E, E → P, D → KS, RST → A, DT → A (L05 section 8). Write down which rule fires in which pass. Then run:

```bash
python demo_l05.py closure
```

**Expected output:**

```text
dependencies: A->DPRT, P->E, E->P, D->KS, RST->A, DT->A
start: DT
pass 1: D -> KS fires (left side inside DT), add KS
pass 1: DT -> A fires (left side inside DKST), add A
pass 2: A -> DPRT fires (left side inside ADKST), add PR
pass 2: P -> E fires (left side inside ADKPRST), add E
no rule adds anything more: closure = ADEKPRST
```

**Check.** Your paper trace must fire D → KS first, then DT → A, and reach `ADEKPRST` in two passes. If your order of rules differs, the result must not: that is the point of a closure.

## Step 2 — Predict, then run: does the BCNF split keep the rule?

The postcode table has the rules CS → Z and Z → C. BCNF splits it into `zip_city (zip, city)` and `street_zip (street, zip)`, each with a primary key. **Predict first:** write down the two inserts of Main St with postcodes 10001 and 10002, both postcodes belonging to Springfield, and say which of them the server refuses. Then run:

```bash
python demo_l05.py cszloss
```

**Expected output** (first part):

```text
== addresses: C city, S street, Z zip.   CS -> Z and Z -> C
keys: CS, SZ
BCNF violation: Z->C
create table zip_city (zip text primary key, city text not null);
CREATE TABLE
create table street_zip (street text not null, zip text not null references zip_city, primary key (street, zip));
CREATE TABLE
insert into zip_city values ('10001', 'Springfield'), ('10002', 'Springfield');
INSERT 0 2
insert into street_zip values ('Main St', '10001');
INSERT 0 1
insert into street_zip values ('Main St', '10002');
INSERT 0 1
select z.city, s.street, s.zip from street_zip s join zip_city z using (zip) order by 3;
    city     | street  |  zip  
-------------+---------+-------
 Springfield | Main St | 10001
 Springfield | Main St | 10002
(2 rows)
select city, street, count(distinct zip) as zips from street_zip join zip_city using (zip) group by city, street having count(distinct zip) > 1;
    city     | street  | zips 
-------------+---------+------
 Springfield | Main St |    2
(1 row)
```

**Check.** Neither insert is refused. Explain in your notes which of the two rules the join violates, and why no key of the two tables could have prevented it. Then find, in the second half of the output, the two constraints of the 3NF design that refuse the same data.

## Step 3 — Predict, then run: two sessions, one slot

**Predict first:** two sessions check that a doctor is free at 09:00 and then insert a booking. With no constraint, how many rows are there afterwards? With an exclusion constraint, what does the second session experience, and when? Run:

```bash
python demo_l06.py race
```

**Expected output:**

```text
A> begin
B> begin
A> select count(*) from booking_app where doctor = 10 and during && tstzrange('2027-03-01 09:00+00', '2027-03-01 09:30+00')
   0
B> select count(*) from booking_app where doctor = 10 and during && tstzrange('2027-03-01 09:00+00', '2027-03-01 09:30+00')
   0
A> insert into booking_app (doctor, during) values (10, tstzrange('2027-03-01 09:00+00', '2027-03-01 09:30+00'))
B> insert into booking_app (doctor, during) values (10, tstzrange('2027-03-01 09:00+00', '2027-03-01 09:30+00'))
A> commit
B> commit
A> select id, doctor, during from booking_app order by id
   1 | 10 | ["2027-03-01 09:00:00+00","2027-03-01 09:30:00+00")
   2 | 10 | ["2027-03-01 09:00:00+00","2027-03-01 09:30:00+00")
== the same rule as an exclusion constraint
A> begin
A> insert into booking (doctor, during) values (10, tstzrange('2027-03-01 09:00+00', '2027-03-01 09:30+00'))
B> insert into booking (doctor, during) values (10, tstzrange('2027-03-01 09:00+00', '2027-03-01 09:30+00'))
   B is waiting for a lock held by A: True
A> commit
B  (its INSERT now returns)
   ERROR: conflicting key value violates exclusion constraint "booking_doctor_during_excl" (SQLSTATE 23P01)
A> select id, doctor, during from booking order by id
   1 | 10 | ["2027-03-01 09:00:00+00","2027-03-01 09:30:00+00")
```

**Check.** Without the constraint both rows exist. With it, session B waits (`True`) until A commits and then receives SQLSTATE 23P01. If A had rolled back instead, B would have succeeded: change the script to try it.

## Step 4 — The grader on the starter

```bash
python check_lab3.py lab3_student.py lab3_schema.sql
```

Every check must fail:

```text
[FAIL] A1 closure: hand-made cases: closure is not written yet
[FAIL] A1 closure: random dependency sets: closure is not written yet
[FAIL] A2 candidate_keys: hand-made schemas: candidate_keys is not written yet
[FAIL] A2 candidate_keys and is_superkey: random schemas: candidate_keys is not written yet
[FAIL] A3 minimal_cover: hand-made sets: minimal_cover is not written yet
[FAIL] A3 minimal_cover: random sets, certificate: minimal_cover is not written yet
[FAIL] A4 bcnf_violations: random schemas and fragments: bcnf_violations is not written yet
[FAIL] A5 bcnf_decompose: BCNF, covering, lossless: bcnf_decompose is not written yet
[FAIL] A6 synthesize_3nf: 3NF, lossless, preserving: synthesize_3nf is not written yet
[FAIL] A7 is_lossless: hand-made cases: is_lossless is not written yet
[FAIL] A7 is_lossless: random decompositions: is_lossless is not written yet
[FAIL] A8 preserves_dependencies: hand-made cases: preserves_dependencies is not written yet
[FAIL] A8 preserves_dependencies: random decompositions: preserves_dependencies is not written yet
[FAIL] B1 a station with capacity 0: skipped: the ordinary test data was refused (42P01): check the table and column names in the task
[FAIL] B2 two stations with the same name: skipped: the ordinary test data was refused (42P01): check the table and column names in the task
[FAIL] B3 a dock of a station that does not exist: skipped: the ordinary test data was refused (42P01): check the table and column names in the task
[FAIL] B4 dock number 0: skipped: the ordinary test data was refused (42P01): check the table and column names in the task
[FAIL] B5 a bike parked in a dock that does not exist: skipped: the ordinary test data was refused (42P01): check the table and column names in the task
[FAIL] B6 two bikes in one dock: skipped: the ordinary test data was refused (42P01): check the table and column names in the task
[FAIL] B7 a bike with a station but no dock number: skipped: the ordinary test data was refused (42P01): check the table and column names in the task
[FAIL] B8 a bike parked in a free dock: skipped: the ordinary test data was refused (42P01): check the table and column names in the task
[FAIL] B9 an e-mail that differs only in capital letters: skipped: the ordinary test data was refused (42P01): check the table and column names in the task
[FAIL] B10 a member without e-mail: skipped: the ordinary test data was refused (42P01): check the table and column names in the task
[FAIL] B11 two members without a phone number: skipped: the ordinary test data was refused (42P01): check the table and column names in the task
[FAIL] B12 two members with the same phone number: skipped: the ordinary test data was refused (42P01): check the table and column names in the task
[FAIL] B13 a second active subscription for one member: skipped: the ordinary test data was refused (42P01): check the table and column names in the task
[FAIL] B14 an inactive subscription next to an active one: skipped: the ordinary test data was refused (42P01): check the table and column names in the task
[FAIL] B15 an active subscription of another member: skipped: the ordinary test data was refused (42P01): check the table and column names in the task
[FAIL] B16 a subscription plan that does not exist: skipped: the ordinary test data was refused (42P01): check the table and column names in the task
[FAIL] B17 overlapping rentals of the same bike: skipped: the ordinary test data was refused (42P01): check the table and column names in the task
[FAIL] B18 overlapping rentals of one member on two bikes: skipped: the ordinary test data was refused (42P01): check the table and column names in the task
[FAIL] B19 a rental that starts when the previous one of the bike ends: skipped: the ordinary test data was refused (42P01): check the table and column names in the task
[FAIL] B20 a rental without an end: skipped: the ordinary test data was refused (42P01): check the table and column names in the task
[FAIL] B21 a negative fare: skipped: the ordinary test data was refused (42P01): check the table and column names in the task
[FAIL] B22 a rental of a bike that does not exist: skipped: the ordinary test data was refused (42P01): check the table and column names in the task
[FAIL] B23 a repair closed before it was opened: skipped: the ordinary test data was refused (42P01): check the table and column names in the task
[FAIL] B24 deleting a bike that has a repair: skipped: the ordinary test data was refused (42P01): check the table and column names in the task
[FAIL] B25 deleting a bike that has rentals: skipped: the ordinary test data was refused (42P01): check the table and column names in the task
[FAIL] B26 deleting a bike with no history: skipped: the ordinary test data was refused (42P01): check the table and column names in the task
[FAIL] B27 deleting a station that still has a parked bike: skipped: the ordinary test data was refused (42P01): check the table and column names in the task
[FAIL] B28 deleting an empty station removes its docks: skipped: the ordinary test data was refused (42P01): check the table and column names in the task
[FAIL] B29 concurrent double booking of one bike: skipped: the ordinary test data was refused (42P01): check the table and column names in the task
[FAIL] B30 concurrent double active subscription: skipped: the ordinary test data was refused (42P01): check the table and column names in the task
RESULT: SOME FAILED
```

## Step 5 — The graded task, Part A: `lab3_student.py`

Implement the nine functions of [`lab3_student.py`](lab3/lab3_student.py); the docstrings are the specification. Attributes are one-character strings, sets are `frozenset`s, an FD is a pair of frozensets, and `fds` always lists the dependencies of the **whole** relation, even when `schema` is a fragment (L05 section 8 explains why this is enough). Hints, in the order that makes the later functions easy:

1. `closure` (L05 section 8): repeat until nothing changes.
2. `is_superkey`: one line using `closure`.
3. `candidate_keys`: sets by increasing size, skipping supersets of keys already found. Schemas have at most 8 attributes.
4. `minimal_cover`: split, left-reduce, remove redundant, in this order, and without changing the list you were given.
5. `bcnf_violations`: for each proper subset X of the schema, compare `closure(X, fds)` cut down to the schema with X and with the whole schema.
6. `bcnf_decompose`: split on a violation X → Y into X ∪ Y and the schema minus Y; recurse. A schema already in BCNF is returned whole, as `[schema]`.
7. `synthesize_3nf`: one table per left side of the minimal cover, add a key table if no table contains a key, drop tables contained in others.
8. `is_lossless`: the chase of L05 section 20.
9. `preserves_dependencies`: grow Z from each FD's left side, one fragment at a time.

Run the grader on Part A only (`-` stands for "no schema file yet"):

```bash
python check_lab3.py lab3_student.py -
```

## Step 6 — The graded task, Part B: `lab3_schema.sql`

Write the DDL for the **Tidewater Bikes** requirement. Your file must run on an empty database; it may start with `create extension if not exists btree_gist;`. The rules:

- **T1.** A **station** has an id, a name and a capacity. Names are unique. The capacity is greater than 0.
- **T2.** A station has **docks**, numbered 1, 2, 3, ... within the station (so two stations both have a dock 1; dock numbers start at 1). A dock belongs to one existing station. When a station is deleted its docks go with it, but a station cannot be deleted while a bike is parked in one of its docks.
- **T3.** A **bike** has an id and a model, both required. A bike is either on the street (no station, no dock number) or parked in exactly one existing dock (both set). A dock holds at most one bike.
- **T4.** A **member** has an id, an e-mail (required) and a phone number (optional). Two members cannot have e-mail addresses that differ only in capital letters. Two members cannot share a phone number, but any number of members may have none.
- **T5.** A **subscription** has an id, a member, a plan (`day`, `month` or `year`) and an `active` flag. A member may have many subscriptions over time, but at most one active.
- **T6.** A **rental** has an id, a member, a bike, a time range `during` (a `tstzrange`) and an optional fare in cents. The range must have both ends known and include its start but not its end. No bike can be rented twice at the same time and no member can have two rentals at the same time; a rental may start at the very moment another of the same bike (or member) ends. The fare is never negative.
- **T7.** A **repair** has an id, a bike, the date it was opened and an optional date it was closed, which is not before the opening date.
- **T8.** History is kept: a bike that has rentals or repairs cannot be deleted.
- **T9.** All of this must hold when two clients act at the same moment, not only one at a time.

Required table and column names (the grader uses only these; any extra column you add must allow NULL or have a default):

```text
station(station_id, name, capacity)             dock(station_id, dock_no)
bike(bike_id, model, station_id, dock_no)       member(member_id, email, phone)
subscription(sub_id, member_id, plan, active)   rental(rental_id, member_id, bike_id, during, fare_cents)
repair(repair_id, bike_id, opened, closed)
```

Test your file with your own `insert`s and with the grader:

```bash
python ../pgcourse.py run lab3_schema.sql        # loads it into the demo database `lab`
python check_lab3.py - lab3_schema.sql
```

When both parts are finished, the full command must print:

```text
[PASS] A1 closure: hand-made cases: 8 hand-made cases (chains, cycles, empty set, empty FD list, a 3-step chain)
[PASS] A1 closure: random dependency sets: 300 random dependency sets, 7 start sets each, equal to the closed-set definition
[PASS] A2 candidate_keys: hand-made schemas: 5 hand-made schemas (two keys, a key with an untouched attribute, three one-attribute keys, no FDs, four keys)
[PASS] A2 candidate_keys and is_superkey: random schemas: 300 random schemas: the key list equals the set of minimal superkeys, and 1,800 is_superkey answers
[PASS] A3 minimal_cover: hand-made sets: 3 hand-made sets (split right sides, an extraneous attribute, trivial FDs, no FDs)
[PASS] A3 minimal_cover: random sets, certificate: 300 random sets: equivalent to the input, nothing can be removed or shortened
[PASS] A4 bcnf_violations: random schemas and fragments: 300 random schemas and fragments (172 violate BCNF): empty exactly when in BCNF, every reported FD genuine
[PASS] A5 bcnf_decompose: BCNF, covering, lossless: 3 hand-made and 300 random schemas (246 need splitting): every fragment in BCNF, covering, lossless; BCNF input left whole
[PASS] A6 synthesize_3nf: 3NF, lossless, preserving: 3 hand-made and 300 random schemas: every fragment in 3NF, lossless and dependency preserving
[PASS] A7 is_lossless: hand-made cases: 7 hand-made cases (binary test both ways, a 3-way chase both ways, a single fragment, no FDs)
[PASS] A7 is_lossless: random decompositions: 400 random decompositions into 2 or 3 fragments (141 lossless, 259 lossy)
[PASS] A8 preserves_dependencies: hand-made cases: 6 hand-made cases (the postcode example, a dependency kept only through a chain of fragments)
[PASS] A8 preserves_dependencies: random decompositions: 400 random decompositions (172 preserving, 228 not), against the closure of the projected dependencies
[PASS] B1 a station with capacity 0: rejected (23514)
[PASS] B2 two stations with the same name: rejected (23505)
[PASS] B3 a dock of a station that does not exist: rejected (23503)
[PASS] B4 dock number 0: rejected (23514)
[PASS] B5 a bike parked in a dock that does not exist: rejected (23503)
[PASS] B6 two bikes in one dock: rejected (23505)
[PASS] B7 a bike with a station but no dock number: rejected (23514)
[PASS] B8 a bike parked in a free dock: accepted
[PASS] B9 an e-mail that differs only in capital letters: rejected (23505)
[PASS] B10 a member without e-mail: rejected (23502)
[PASS] B11 two members without a phone number: accepted
[PASS] B12 two members with the same phone number: rejected (23505)
[PASS] B13 a second active subscription for one member: rejected (23505)
[PASS] B14 an inactive subscription next to an active one: accepted
[PASS] B15 an active subscription of another member: accepted
[PASS] B16 a subscription plan that does not exist: rejected (23514)
[PASS] B17 overlapping rentals of the same bike: rejected (23P01)
[PASS] B18 overlapping rentals of one member on two bikes: rejected (23P01)
[PASS] B19 a rental that starts when the previous one of the bike ends: accepted
[PASS] B20 a rental without an end: rejected (23514)
[PASS] B21 a negative fare: rejected (23514)
[PASS] B22 a rental of a bike that does not exist: rejected (23503)
[PASS] B23 a repair closed before it was opened: rejected (23514)
[PASS] B24 deleting a bike that has a repair: rejected (23503)
[PASS] B25 deleting a bike that has rentals: rejected (23503)
[PASS] B26 deleting a bike with no history: accepted
[PASS] B27 deleting a station that still has a parked bike: rejected (23503)
[PASS] B28 deleting an empty station removes its docks: accepted
[PASS] B29 concurrent double booking of one bike: second session waited for the first, then was refused with 23P01
[PASS] B30 concurrent double active subscription: second session waited for the first, then was refused with 23505
RESULT: ALL PASS
```

The edge-case counts in Part A lines (for example how many random sets needed splitting) come from the grader's fixed seeds; yours must match.

## How the grader decides what is correct

**Part A: no fixed answers.** Several answers are correct (a relation can have many minimal covers and many BCNF decompositions), so each check tests properties.

- **A1 closure.** Compared with an independent definition that does not use any algorithm of the lecture: an attribute set is *closed* if no FD has its left side inside it and its right side not; the closure of X is the intersection of all closed sets containing X (L05 section 4, Claim 2). 300 random dependency sets over 3 to 7 attributes, 7 start sets each, plus hand-made cases.
- **A2 keys.** The list of keys must equal the set of minimal superkeys computed the same way, with no duplicates; `is_superkey` is checked 1,800 times.
- **A3 minimal cover.** A certificate: every right side has one attribute; no trivial FD; the cover implies every input FD and every cover FD follows from the input; no FD can be removed; no left attribute can be removed.
- **A4 bcnf_violations.** Empty exactly when the schema (or fragment) is in BCNF; every reported FD is non-trivial, holds, and has a left side that is not a superkey.
- **A5 bcnf_decompose.** Every fragment is in BCNF under the projected dependencies; the fragments cover exactly the schema; the chase (the grader's own) says lossless; a schema already in BCNF comes back as `[schema]`.
- **A6 synthesize_3nf.** Every fragment is in 3NF (checked by brute force against the candidate keys of the fragment); lossless; every FD of the input preserved.
- **A7 is_lossless** and **A8 preserves_dependencies.** 400 random decompositions each, compared with the grader's own chase and its own preservation test, plus hand-made cases (the postcode example, a dependency preserved only through a chain of fragments). The counts of lossless and lossy cases are printed, so the test is not one-sided.
- **Arguments** are copied before each call; a function that changes its arguments fails. Each check runs in its own process with a 120-second limit, so an endless loop becomes a FAIL line.

**Part B: only accepted or rejected.** The grader builds your file in a fresh database, inserts ordinary data (stations, docks, bikes, members), then runs 28 statements one at a time: some must be accepted, some rejected. A rejection counts only if the SQLSTATE begins with `23` (an integrity violation): a statement refused because of a misspelt column name does not pass. The last two checks open two live sessions: A inserts and does not commit, B inserts a conflicting row, and the grader requires that B **waits** for A (it is blocked on a lock) and is then refused. A rule enforced by "look, then insert" in a trigger fails these two, as mutant `s2` below shows.

| Check | Rule | What is attacked |
| --- | --- | --- |
| B1, B2 | T1 | capacity 0; a duplicate station name |
| B3, B4 | T2 | a dock of a missing station; dock number 0 |
| B5-B8 | T3 | a bike in a missing dock; two bikes in one dock; a station without a dock number; a bike in a free dock (accepted) |
| B9-B12 | T4 | an e-mail differing only in capitals; no e-mail; two members without phone (accepted); the same phone twice |
| B13-B16 | T5 | a second active subscription; an inactive one (accepted); another member's active one (accepted); an unknown plan |
| B17-B22 | T6 | the same bike overlapping; the same member overlapping; a rental starting when another ends (accepted); no end; a negative fare; a missing bike |
| B23 | T7 | a repair closed before it opened |
| B24-B26 | T8 | deleting a bike with a repair; with rentals; with no history (accepted) |
| B27, B28 | T2 | deleting a station with a parked bike; an empty station, whose docks must vanish (accepted) |
| B29, B30 | T6, T5, T9 | two sessions book the same bike at overlapping times; two sessions add an active subscription for one member |

## How the grader was tested

The grader was run on the empty starter (every check fails, output in Step 4), on the reference solutions below (all pass), and on 12 plausible wrong implementations of Part A and 11 wrong schemas of Part B, kept in [`mutants/`](lab3/mutants/). Every mutant fails; the table gives the first `FAIL` line of each.

**Part A mutants** (run `python check_lab3.py mutants/<file> -`):

| Mutant | The mistake | First FAIL line |
| --- | --- | --- |
| `m1_closure_single_pass.py` | closure applies each rule once, without repeating until nothing changes | A1 closure: hand-made cases: closure of A under {A->BC, CD->E, B->D}: got ABCD, expected ABCDE |
| `m2_keys_not_minimal.py` | candidate_keys returns every superkey, not only the minimal ones | A2 candidate_keys: hand-made schemas: keys of ABC under {AB->C, C->A}: got ['AB', 'ABC', 'BC'], expected ['AB', 'BC'] |
| `m3_cover_no_left_reduction.py` | minimal_cover never removes an extraneous left attribute | A3 minimal_cover: hand-made sets: the cover {A->B, B->C, AC->D} has an extraneous attribute C in AC->D |
| `m4_cover_keeps_redundant.py` | minimal_cover never removes a redundant FD | A3 minimal_cover: hand-made sets: the cover {A->C, A->B, B->C, A->D} still has a redundant FD: A->C follows from the others |
| `m5_bcnf_only_given_lhs.py` | bcnf_violations only tries the left sides that appear in the input FDs | A4 bcnf_violations: random schemas and fragments: BCDE under {C->A, AB->D, CF->AD} violates BCNF but you reported no violation |
| `m6_bcnf_lossy_split.py` | bcnf_decompose splits into X+Y and R-Y-X, dropping the shared attributes from one side | A5 bcnf_decompose: BCNF, covering, lossless: decomposition ['S', 'CZ'] of CSZ under {CS->Z, Z->C} is not lossless |
| `m7_3nf_no_key_fragment.py` | synthesize_3nf never adds a table holding a key | A6 synthesize_3nf: 3NF, lossless, preserving: fragments ['AB', 'BC'] do not cover exactly the attributes ABCD |
| `m8_3nf_without_minimal_cover.py` | synthesize_3nf groups the input FDs instead of a minimal cover | A6 synthesize_3nf: 3NF, lossless, preserving: fragment ABD of ABCD under {BD->AD, CD->D, BC->CD, D->D, D->AC, CD->CD} is not in 3NF |
| `m9_lossless_one_pass.py` | is_lossless runs the chase for a single pass | A7 is_lossless: random decompositions: lossless? ['ACDEF', 'AC', 'BDF'] of ABCDEF under {CEF->D, ADE->CE, CF->AB, F->A, DF->E}: got False, expected True |
| `m10_preserves_fd_inside_one_fragment.py` | preserves_dependencies asks only whether each FD lies inside one fragment | A8 preserves_dependencies: hand-made cases: preserved? ['AB', 'BC', 'CD'] of ABCD under {A->B, B->C, C->D, D->A}: got False, expected True |
| `m11_superkey_contains_a_lhs.py` | is_superkey asks only whether the set contains some left side | A2 candidate_keys: hand-made schemas: keys of ABC under {AB->C, C->A}: got ['AB', 'C'], expected ['AB', 'BC'] |
| `m12_lossless_binary_test_only.py` | is_lossless applies the binary test to the first two fragments only | A7 is_lossless: hand-made cases: lossless? ['AB', 'BC', 'CD'] of ABCD under {A->B, B->C, C->D}: got False, expected True |

**Part B mutants** (run `python check_lab3.py - mutants/<file>`):

| Mutant | The mistake | First FAIL line |
| --- | --- | --- |
| `s1_no_exclusion_on_rental.sql` | no exclusion constraints on rental | B17 overlapping rentals of the same bike: should be rejected but was accepted |
| `s2_check_in_trigger_not_constraint.sql` | bike overlap checked by a trigger that looks for an existing row, no exclusion constraint on the bike | B29 concurrent double booking of one bike: the second session was not made to wait for the first (it checked, found nothing, and went on): 2 rows afterwards, expected 1 |
| `s3_email_case_sensitive.sql` | unique index on email instead of lower(email) | B9 an e-mail that differs only in capital letters: should be rejected but was accepted |
| `s4_one_subscription_ever.sql` | unique (member_id) instead of the partial index on active rows | B14 an inactive subscription next to an active one: should be accepted but was refused (23505) |
| `s5_no_phone_unique.sql` | no uniqueness on phone | B12 two members with the same phone number: should be rejected but was accepted |
| `s6_half_parked_bike_allowed.sql` | no check that station and dock number are both set or both null | B7 a bike with a station but no dock number: should be rejected but was accepted |
| `s7_repair_cascades_with_bike.sql` | repair refers to bike with ON DELETE CASCADE | B24 deleting a bike that has a repair: should be rejected but was accepted |
| `s8_open_ended_rental_allowed.sql` | the range check only requires an included start | B20 a rental without an end: should be rejected but was accepted |
| `s9_docks_do_not_cascade.sql` | dock refers to station without ON DELETE CASCADE | B28 deleting an empty station removes its docks: should be accepted but was refused (23503) |
| `s10_closed_interval_exclusion.sql` | the bike exclusion compares closed ranges [start, end] | B19 a rental that starts when the previous one of the bike ends: should be accepted but was refused (23P01) |
| `s11_two_bikes_per_dock.sql` | no unique (station_id, dock_no) on bike | B6 two bikes in one dock: should be rejected but was accepted |

The mutant `s2` is the one to remember: it enforces "no overlapping rentals of one bike" with a trigger that looks for an existing row, so every sequential test passes, and only the two-session test catches it.

## Reference solution

Read this only after your own attempt passes or after you have spent the lab time on it.

<details><summary>Reference solution and why it is correct</summary>

**Part A, `lab3_student.py`.** `closure` repeats until stable, as in L05; `is_superkey` and `candidate_keys` build on it; `minimal_cover` splits, left-reduces with the closure of the current set, then removes redundant FDs; `bcnf_violations` looks at every subset's closure cut down to the schema, which also handles fragments without ever computing a projection; `bcnf_decompose` splits on a violation into X ∪ Y and R − Y, which are lossless because X is shared and determines X ∪ Y; `synthesize_3nf` follows L05 section 9; `is_lossless` is the chase; `preserves_dependencies` grows Z fragment by fragment.

```python
"""Lab 3, Part A: reference solution."""
from itertools import combinations


def fd(lhs, rhs):
    return (frozenset(lhs), frozenset(rhs))


# L05 section 8: grow the result until no rule adds anything.
def closure(attrs, fds):
    result = set(attrs)
    changed = True
    while changed:
        changed = False
        for lhs, rhs in fds:
            if lhs <= result and not rhs <= result:
                result |= rhs
                changed = True
    return frozenset(result)


# X is a superkey when its closure covers the schema.
def is_superkey(attrs, schema, fds):
    return frozenset(schema) <= closure(attrs, fds)


# Sets by increasing size; a set containing a key already found cannot be minimal.
def candidate_keys(schema, fds):
    schema = frozenset(schema)
    keys = []
    for size in range(len(schema) + 1):
        for combo in combinations(sorted(schema), size):
            x = frozenset(combo)
            if any(k <= x for k in keys):
                continue
            if is_superkey(x, schema, fds):
                keys.append(x)
    return keys


# 1. split right sides  2. remove extraneous left attributes  3. remove redundant FDs (in this order).
def minimal_cover(fds):
    work = []
    for lhs, rhs in fds:
        for a in rhs - lhs:
            if (lhs, frozenset(a)) not in work:
                work.append((lhs, frozenset(a)))
    for i in range(len(work)):
        lhs, rhs = work[i]
        for a in sorted(lhs):
            smaller = lhs - {a}
            if rhs <= closure(smaller, work):
                lhs = smaller
        work[i] = (lhs, rhs)
    work = list(dict.fromkeys(work))
    i = 0
    while i < len(work):
        rest = work[:i] + work[i + 1:]
        if work[i][1] <= closure(work[i][0], rest):
            work = rest
        else:
            i += 1
    return work


# X violates BCNF when its closure inside the schema lies strictly between X and the whole schema.
def bcnf_violations(schema, fds):
    schema = frozenset(schema)
    out = []
    for size in range(1, len(schema)):
        for combo in combinations(sorted(schema), size):
            x = frozenset(combo)
            c = closure(x, fds) & schema
            if c > x and c != schema:
                out.append((x, c - x))
    return out


# Split on a violation X -> Y into X+Y and R-Y; the shared attributes X are a key of X+Y, so each split is lossless.
def bcnf_decompose(schema, fds):
    result, work = [], [frozenset(schema)]
    while work:
        r = work.pop()
        v = bcnf_violations(r, fds)
        if not v:
            result.append(r)
        else:
            x, y = v[0]
            work += [x | y, r - y]
    return result


# One table per left side of a minimal cover, a key table if none holds a key, drop contained tables.
def synthesize_3nf(schema, fds):
    schema = frozenset(schema)
    cover = minimal_cover(fds)
    groups = {}
    for lhs, rhs in cover:
        groups.setdefault(lhs, set()).update(rhs)
    frags = [frozenset(lhs | rhs) for lhs, rhs in groups.items()]
    keys = candidate_keys(schema, fds)
    if not any(k <= f for f in frags for k in keys):
        frags.append(keys[0])
    frags = [f for f in dict.fromkeys(frags) if not any(f < g for g in frags)]
    return frags


# The chase: one row per fragment, known symbols ('a', attribute), unknown ones ('b', row, attribute); apply the FDs.
def is_lossless(schema, fragments, fds):
    schema = sorted(schema)
    rows = [{a: ("a", a) if a in f else ("b", i, a) for a in schema} for i, f in enumerate(fragments)]
    changed = True
    while changed:
        changed = False
        for lhs, rhs in fds:
            for r in rows:
                for s in rows:
                    if all(r[a] == s[a] for a in lhs):
                        for a in rhs:
                            if r[a] != s[a]:
                                keep = r[a] if r[a][0] == "a" else s[a]
                                drop = s[a] if keep is r[a] else r[a]
                                for t in rows:
                                    if t[a] == drop:
                                        t[a] = keep
                                changed = True
    return any(all(r[a][0] == "a" for a in schema) for r in rows)


# Grow Z from the left side of each FD, one fragment at a time, using only what is visible inside that fragment.
def preserves_dependencies(schema, fragments, fds):
    for lhs, rhs in fds:
        z = set(lhs)
        changed = True
        while changed:
            changed = False
            for f in fragments:
                add = closure(z & f, fds) & f
                if not add <= z:
                    z |= add
                    changed = True
        if not rhs <= z:
            return False
    return True
```

**Part B, `lab3_schema.sql`.** The bike's two columns are both set or both null (a `CHECK`), refer to a dock with a composite foreign key and are `UNIQUE` together (NULL pairs never collide). The case-insensitive e-mail is a unique index on `lower(email)`; the optional phone is plain `UNIQUE`; at most one active subscription is a partial unique index. Rentals use two exclusion constraints over half-open ranges; the `CHECK` forces the `[)` shape and bounded ends. Deleting a bike with history is the default `NO ACTION`.

```sql
-- Lab 3, Part B: reference schema for the Tidewater Bikes requirement.
create extension if not exists btree_gist;

create table station (
    station_id int  primary key,
    name       text not null unique,
    capacity   int  not null check (capacity > 0)
);

create table dock (                                   -- weak entity: a dock is identified by its station and its number
    station_id int not null references station on delete cascade,
    dock_no    int not null check (dock_no >= 1),
    primary key (station_id, dock_no)
);

create table bike (
    bike_id    int  primary key,
    model      text not null,
    station_id int,
    dock_no    int,
    check ((station_id is null) = (dock_no is null)),             -- parked (both set) or on the street (both empty)
    foreign key (station_id, dock_no) references dock (station_id, dock_no),
    unique (station_id, dock_no)                                  -- a dock holds at most one bike; NULL pairs do not collide
);

create table member (
    member_id int  primary key,
    email     text not null,
    phone     text unique                                         -- several members may have no phone: NULLs are distinct
);
create unique index member_email_ci on member (lower(email));

create table subscription (
    sub_id    int  primary key,
    member_id int  not null references member,
    plan      text not null check (plan in ('day', 'month', 'year')),
    active    boolean not null default true
);
create unique index one_active_subscription on subscription (member_id) where active;

create table rental (
    rental_id  int primary key,
    member_id  int not null references member,
    bike_id    int not null references bike,
    during     tstzrange not null check (lower_inc(during) and not upper_inc(during) and not lower_inf(during) and not upper_inf(during)),
    fare_cents int check (fare_cents >= 0),
    exclude using gist (bike_id with =, during with &&),
    exclude using gist (member_id with =, during with &&)
);

create table repair (
    repair_id int  primary key,
    bike_id   int  not null references bike,
    opened    date not null,
    closed    date,
    check (closed is null or closed >= opened)
);
```

</details>

## Questions for your notes

1. Why does `bcnf_violations` take the dependencies of the whole relation, not a list projected on the fragment? What would go wrong if it received only the dependencies whose attributes lie inside the fragment?
2. For the postcode schema, state which rule the BCNF decomposition loses and which table and constraint of the 3NF design enforces it.
3. Part B, T6: why does the second exclusion constraint (member) matter to the clinic of L04 but the first (bike) needs a different data type than a plain `UNIQUE`?
4. Mutant `s2` passes 29 of 30 checks. Explain precisely, with the two-session picture of L06 section 8, which two statements of its trigger run before either row is visible.
5. Why does `candidate_keys` stay fast enough for 8 attributes, and what would make it too slow? (L05 section 10.)

## Clean-up

```bash
python ../pgcourse.py stop        # stop the private server when you are done for the day
```

The grader's database `lab3_grade` is dropped and re-created at each run; nothing else needs cleaning.
