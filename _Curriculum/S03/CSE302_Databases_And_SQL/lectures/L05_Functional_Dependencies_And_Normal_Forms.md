> **Navigation**: [← B3-DB syllabus](../README.md) · Week 5 · Previous: [L04](L04_Entity_Relationship_Design.md) · Next: [L06](L06_Integrity_Views_Triggers_And_Application_Access.md) · Lab: [Lab 3](../labs/LAB3_Design_And_Normalisation.md) · Exercises: [Sheet 2](../exercises/SHEET2_Design_And_Normalisation.md)

# L05 — Functional Dependencies and Normal Forms

| | |
| --- | --- |
| **Why this matters** | Use the rules behind the data to split a table without losing facts or inventing rows. |
| **What you can do afterwards** | (1) say, for any two columns of a table, whether "if two rows agree here they must agree there" can be a rule, and test it on rows; (2) explain why rows can refute such a rule but never prove it; (3) compute what a set of columns determines (the closure), the candidate keys and a minimal cover, and prove that the closure algorithm is correct; (4) recognise the four normal forms from one violating table each, split the table, and show with the same insert that the problem is gone; (5) tell a lossless split from a lossy one by joining the parts back, prove the binary test, and decide with the chase; (6) decompose into BCNF, synthesise 3NF, and show with inserts a rule that BCNF loses; (7) split a table with two independent lists (4NF); (8) decide on denormalisation by measured pages read and rows written. |
| **You need** | [L01](L01_Relational_Model_And_Algebra.md) sections 1–7 (redundancy and the three anomalies, splitting a file into tables), sections 13–14 (projection, join); [L04](L04_Entity_Relationship_Design.md) (the clinic, keys, the three-way relationship that lost information) |
| **Reading** | DSC Ch 7 *Relational Database Design*; Watt Ch 11 *Functional Dependencies*, Ch 12 *Normalization* |
| **Time and route** | Two sittings of about 100 minutes: Part 1 is sections 1–11 (rules and what follows from them), Part 2 is sections 12–30 (normal forms, splitting, trade-offs). Trace sections 1–11 first. Sections 12–19 cover the core forms and a binary split. Sections 20–28 cover the chase, synthesis and trade-offs. Use Lab 3 and Sheet 2. |
| **Verified on** | PostgreSQL 17.4, Python 3.13. Every table and output below is printed by [`../labs/lab3/demo_l05.py`](../labs/lab3/demo_l05.py); run `python demo_l05.py <command>` from `labs/lab3/`, with the command named next to each result. The closure, key, cover, chase and decomposition traces come from the same script's own small implementations of the algorithms. |

## Before you start

[L04](L04_Entity_Relationship_Design.md) maps a brief to keys. Revisit why a candidate key is minimal as well as identifying.

## The big picture

**The whole lecture in five sentences.** In L01 you split a file by eye. Here you get a test that finds what to split, for any table, including one somebody else drew: a *functional dependency* is the sentence "if two rows agree here, they must agree there", and each such rule that is not a key is a repeated fact. From a few rules you can compute all the others (the closure), the keys, and the shortest list of rules. The normal forms are four levels of "how much of this is left", and every split must be checked twice: that joining the parts gives back exactly the old table, and that no rule was lost. The price of splitting is a join, and whether it is worth paying is a thing you measure.

```mermaid
flowchart LR
    A["Business rules"] --> B["Attribute closure"]
    B --> C["Candidate keys"]
    C --> D["Check decomposition"]
```

**How to read this diagram.** Compute what a determinant implies before choosing a split. Run separate checks for losslessness and dependency preservation.

---

# Part 1 — Rules that every row must obey

## 1. The previous developer's table

You join the clinic, and the previous developer left you one table that holds everything about appointments. Reception loves it: one table, no joins. It has 12 rows and eight columns. From here on we write one letter per column, because we will talk about columns a lot: **A** is `appt_id`, **P** `patient_id`, **E** `email`, **D** `doctor_id`, **S** `site`, **K** `specialty`, **R** `room_no`, **T** `start_ts` (the start time). Here are all 12 rows (`python demo_l05.py flat`):

| A | P | E | D | S | K | R | T |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 2 | patient2@example.org | 11 | Harbour | cardiology | 2 | 10:00 |
| 2 | 3 | patient3@example.org | 12 | Hill | general | 1 | 11:00 |
| 3 | 4 | patient4@example.org | 10 | Harbour | general | 2 | 12:00 |
| 4 | 5 | patient5@example.org | 11 | Harbour | cardiology | 1 | 13:00 |
| 5 | 1 | patient1@example.org | 12 | Hill | general | 2 | 14:00 |
| 6 | 2 | patient2@example.org | 10 | Harbour | general | 1 | 15:00 |
| 7 | 3 | patient3@example.org | 11 | Harbour | cardiology | 2 | 16:00 |
| 8 | 4 | patient4@example.org | 12 | Hill | general | 1 | 17:00 |
| 9 | 5 | patient5@example.org | 10 | Harbour | general | 2 | 18:00 |
| 10 | 1 | patient1@example.org | 11 | Harbour | cardiology | 1 | 19:00 |
| 11 | 2 | patient2@example.org | 12 | Hill | general | 2 | 20:00 |
| 12 | 3 | patient3@example.org | 10 | Harbour | general | 1 | 21:00 |

Look at it with the eyes of L01, sections 2 to 5. Patient 2's e-mail address stands in rows 1, 6 and 11; doctor 11's site and specialty in rows 1, 4, 7 and 10. That is the **redundancy** of L01, and the three anomalies follow from it. You do not need the whole story again, only the proof that it is the same here (`python demo_l05.py anomalies`). Patient 1 has two rows, 5 and 10. The reception form changes the address in the row she is looking at:

```text
$ python demo_l05.py anomalies
update visit_flat set email = 'ada@new.example.org' where appt_id = 5;
UPDATE 1
select patient_id, count(distinct email) as different_emails, array_agg(distinct email) as emails
from visit_flat group by patient_id having count(distinct email) > 1;
 patient_id | different_emails |                   emails                   
------------+------------------+--------------------------------------------
          1 |                2 | {ada@new.example.org,patient1@example.org}
```

The update anomaly: patient 1 has two e-mail addresses, and nothing says which is current. The insertion anomaly is as before: a new doctor with no appointment has nowhere to go, because every row needs an `appt_id`:

```text
$ python demo_l05.py anomalies
insert into visit_flat (doctor_id, site, specialty) values (13, 'Dunes', 'dermatology');
ERROR:  null value in column "appt_id" of relation "visit_flat" violates not-null constraint
```

(And the deletion anomaly: deleting the four appointments of doctor 12 makes the table forget that doctor 12 exists, at Hill, with specialty general.)

**What is new in this lecture.** In L01 we split by looking at the file and noticing four kinds of things. That does not scale: you cannot ask a manager to look at a table with 40 columns. We need a **test** that finds the repeated facts mechanically, and that can also say whether a proposed split is safe. The test is built from one sentence, which the next sections take apart.

## 2. Which facts are repeated, and why?

Look again at the 12 rows and ask: *when does a column repeat a fact?*

- Whenever two rows have the same patient (same P), they also have the same e-mail (same E). Rows 1, 6 and 11: patient 2, always `patient2@example.org`.
- Whenever two rows have the same doctor (same D), they have the same site (S) and the same specialty (K). Rows 1, 4, 7 and 10: doctor 11, Harbour, cardiology.
- Two rows with the same room (same R) do **not** always have the same doctor: rows 1, 5, 7 and 9 all have room 2, with doctors 11, 12, 11, 10.

So there is a pattern: *"if two rows agree on these columns, they also agree on those"* is true for some pairs of column groups and false for others, and the true ones are the repeated facts. That is the whole idea; the rest of the lecture makes it precise.

## 3. A rule that two rows must obey: the pair test

**The situation.** We want to test the sentence "if two rows agree on P, they agree on E" without staring at 12 rows. To keep every step visible we take **five rows** of the table (rows 1, 6, 7, 11 and 12; `python demo_l05.py pairs`):

| A | P | E | D | S | K | R | T |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 2 | patient2@example.org | 11 | Harbour | cardiology | 2 | 10:00 |
| 6 | 2 | patient2@example.org | 10 | Harbour | general | 1 | 15:00 |
| 7 | 3 | patient3@example.org | 11 | Harbour | cardiology | 2 | 16:00 |
| 11 | 2 | patient2@example.org | 12 | Hill | general | 2 | 20:00 |
| 12 | 3 | patient3@example.org | 10 | Harbour | general | 1 | 21:00 |

**Do it, one step at a time.** Take **every pair** of rows (five rows give ten pairs) and write down, for each column, whether the two rows have the same value:

| pair | P | E | D | S | K | R |
| --- | --- | --- | --- | --- | --- | --- |
| 1-6 | same | same |  | same |  |  |
| 1-7 |  |  | same | same | same | same |
| 1-11 | same | same |  |  |  | same |
| 1-12 |  |  |  | same |  |  |
| 6-7 |  |  |  | same |  |  |
| 6-11 | same | same |  |  | same |  |
| 6-12 |  |  | same | same | same | same |
| 7-11 |  |  |  |  |  | same |
| 7-12 | same | same |  | same |  |  |
| 11-12 |  |  |  |  | same |  |

**Read the P column and the E column side by side.** The pairs that agree on P are 1-6, 1-11, 6-11 and 7-12. In every one of them, E is "same" as well. The other six pairs do not agree on P, and the rule says nothing about them: they may agree on E or not, it does not matter. So the sentence "two rows that agree on P also agree on E" is **true for these rows**.

**Now the doctor.** Pairs that agree on D: 1-7 and 6-12. In both, S and K are "same". So "if two rows agree on D, they agree on S" and "... on K" are true here as well.

**And the room.** Pairs that agree on R: 1-7, 1-11, 6-12, 7-11. Look at the D column for them: 1-7 is "same", 6-12 is "same", but **1-11 and 7-11 are not**. Row 1 has doctor 11 and row 11 has doctor 12, and both are in room 2. So "if two rows agree on R, they agree on D" is **false** here. One pair is enough to say so.

Here is the whole test for five candidate rules at once. The count of pairs that agree on the left side, and of those, how many disagree on the right side (`python demo_l05.py pairs`):

| rule | pairs agreeing on the left | of them disagreeing on the right | verdict |
| --- | --- | --- | --- |
| P -> E | 4 | 0 | no pair refutes it |
| D -> S | 2 | 0 | no pair refutes it |
| D -> K | 2 | 0 | no pair refutes it |
| R -> D | 4 | 2 | REFUTED |
| S -> D | 6 | 4 | REFUTED |

And the pairs that refute the last two:

| rule | pair | agree on | but differ |
| --- | --- | --- | --- |
| R -> D | 1-11 | room 2 | 11 versus 12 |
| R -> D | 7-11 | room 2 | 11 versus 12 |
| S -> D | 1-12 | Harbour | 11 versus 10 |
| S -> D | 1-6 | Harbour | 11 versus 10 |
| S -> D | 6-7 | Harbour | 10 versus 11 |
| S -> D | 7-12 | Harbour | 11 versus 10 |

**The name.** A sentence of the form "any two rows that agree on the columns X also agree on the columns Y" is a **functional dependency**, written X → Y, and we say "X **determines** Y". "Functional" because the value of X fixes the value of Y, as an argument fixes the result of a function: given P, there is only one E. X and Y can each be several columns: "any two rows that agree on D **and** T also agree on A" is written DT → A, and "agree on X" always means "agree on every column of X".

**What people mix up.** The arrow does not mean "causes" and it is not symmetric. P → E says nothing about E → P (it happens to hold here too, because e-mail addresses are unique, but that is another sentence). And it says nothing about pairs that disagree on the left side: they are free.

**In short:** X → Y holds when no pair of rows agrees on X and differs on Y; the pair test looks at every pair and a single bad pair settles it.

## 4. Rows can refute a rule, but they can never prove it

**The situation.** A table of three rows, and two candidate rules. **Guess first:** which of "room → doctor" and "patient → e-mail" is a rule of the clinic, and which is an accident of the three rows? (`python demo_l05.py instance`)

```text
$ python demo_l05.py instance
      dependency      | violating_groups 
----------------------+------------------
 room_no -> doctor_id |                0
 patient_id -> email  |                0
```

Both look fine on the three rows. Then a fourth row arrives: patient 3, doctor 11, room 1. Room 1 was used by doctor 10 in the first row:

```text
$ python demo_l05.py instance
insert into visit values (4, 3, 'cy@example.org', 11, 1);
INSERT 0 1
      dependency      | violating_groups 
----------------------+------------------
 room_no -> doctor_id |                1
 patient_id -> email  |                0
```

**What happened?** "Room determines doctor" was true of the three rows and is not a rule of the clinic: rooms are shared. "Patient determines e-mail" is a rule. The difference **cannot be seen in the data**. It lives in the real world: can two doctors use the same room? Does a patient have two e-mail addresses?

**Why it matters.** A functional dependency is a promise about **all legal states** of the table, now and in the future, and the promise comes from the domain or from a design decision. The current rows can **refute** it (one violating pair is enough) but never **prove** it. So you decide on dependencies by asking the domain expert ("can a room hold two doctors?"), and you use queries only to find rules that are false.

**What people mix up.** A query found no violations in the current sample. A future row can still refute the proposed dependency. The business rule tells you whether every valid row must obey it.

## 5. A key is the biggest dependency; normalisation means turning rules into keys

**The situation.** We want the server to **enforce** "a patient has one e-mail". What does enforcing a dependency look like?

A **key** is a dependency whose right side is every column: K → everything. If two rows agreed on the key they would agree on all columns, so they would be the same row. The server enforces exactly that (`python demo_l05.py instance`):

```text
$ python demo_l05.py instance
create table patient (patient_id int primary key, email text not null);
insert into patient values (1, 'ada@example.org');
insert into patient values (1, 'ada@new.example.org');
ERROR:  duplicate key value violates unique constraint "patient_pkey"
DETAIL:  Key (patient_id)=(1) already exists.
```

The table `patient(patient_id, email)` makes the rule "patient determines e-mail" impossible to break: the left side is the key. That is the whole goal of this lecture in one sentence:

> **Normalisation: turn each rule of the requirement into a key of some table, so that the server enforces it.** A rule whose left side is *not* a key of its table is a promise that nobody enforces, and is exactly the kind that produces redundancy.

In the flat table, P → E has the left side P, which is not a key (patients repeat). So E is repeated, and that is the redundancy. The cure is a table `patient(P, E)` in which P *is* the key.

To use this goal we need three skills, which are the rest of Part 1: **derive** the rules that follow from the rules we know (sections 6–9), **find the keys** of a table (section 10), and **write the rules in their shortest form** (section 11).

## 6. If you know some rules, you know others: a worked case

**The situation.** The domain expert gives us two rules about the visits of a small table. **A** is the doctor, **B** his site and **C** the telephone number of that site. A doctor works at one site, and a site has one number. Here are five visits (`python demo_l05.py axioms`):

| visit | A | B | C |
| --- | --- | --- | --- |
| 1 | Okafor | Harbour | 111 |
| 2 | Okafor | Harbour | 111 |
| 3 | Lindqvist | Harbour | 111 |
| 4 | Moreau | Hill | 222 |
| 5 | Moreau | Hill | 222 |

The rules: **A → B** and **B → C**. Nobody told us "a doctor determines the telephone number", but it must be true. **Why?** Take any two rows that agree on A. By the first rule they agree on B. By the second rule, two rows that agree on B agree on C. So they agree on C. That is A → C, derived in three lines without looking at any data.

The pair test confirms it on the five rows (`python demo_l05.py axioms`):

| dependency | pairs agreeing on the left | of them differing on the right |
| --- | --- | --- |
| A -> B | 2 | 0 |
| B -> C | 4 | 0 |
| A -> C | 2 | 0 |
| AB -> C | 2 | 0 |
| AB -> A | 2 | 0 |
| C -> A | 4 | 2 |
| B -> A | 4 | 2 |

The last two rows show a rule that does **not** follow: from "a site has one number" you cannot get "a number has one doctor"; indeed Okafor and Lindqvist share site Harbour. The derivation went one way only.

**Why this matters.** The expert will give us a handful of rules. The server must know **all** consequences of them, in order to find keys, to decide whether a split loses a rule, and to find redundancy nobody pointed out. We need a method that produces every consequence and nothing that is false.

## 7. Three rules that derive everything: Armstrong's axioms

The derivation of section 6 used one pattern twice. Write X, Y, Z for sets of columns, and XZ for "X together with Z". Three patterns are enough for everything.

**1. Reflexivity: if Y is part of X, then X → Y.** Two rows that agree on AB agree on A. In the table of section 6: AB → A has 2 pairs agreeing on AB and none differing on A (row 5 of the table above). This is a **trivial** dependency; it is always true and tells us nothing about the world.

**2. Augmentation: if X → Y, then XZ → YZ.** Agreeing on more columns cannot hurt. From A → B we get AC → BC. If two rows agree on A and C, they agree on A, so on B, and they agree on C already.

**3. Transitivity: if X → Y and Y → Z, then X → Z.** The pattern of section 6: A → B and B → C give A → C.

**The names.** These three are **Armstrong's axioms**. Write F for the set of rules the expert gave us and F⁺ for **everything that follows from F**: every dependency that holds in every table where all of F holds. Two properties matter:

- The axioms are **sound**: they only ever derive members of F⁺. Each proof is one line. For transitivity: rows that agree on X agree on Y by assumption, and then on Z by the second. Reflexivity and augmentation are as short.
- The axioms are **complete**: every member of F⁺ can be derived. This is the hard half, and section 9 proves it with the help of the closure algorithm.

Three shortcuts follow and make hand derivations short. **Union**: X → Y and X → Z give X → YZ (augment X → Y with X to get X → XY, augment X → Z with Y to get XY → YZ, apply transitivity). **Decomposition**: X → YZ gives X → Y and X → Z (reflexivity YZ → Y, then transitivity). **Pseudotransitivity**: X → Y and WY → Z give WX → Z.

**In short:** three rules, reflexivity, augmentation and transitivity, derive every consequence of a set of rules and nothing else.

## 8. The question that is actually asked: what does X determine?

Searching for derivations with the axioms is clumsy. The question that we really ask is narrower: *given the rules F and a set X of columns, which columns does X determine?* The answer is a set, the **closure** X⁺, and X → Y follows from F exactly when Y is inside X⁺.

**The situation.** We know the rules of the flat table. The domain expert says:

| Rule | In words |
| --- | --- |
| A → DPRT | an appointment determines its patient, doctor, room and start |
| P → E | a patient has one e-mail address |
| E → P | and an e-mail address identifies one patient |
| D → KS | a doctor has one site and one specialty |
| RST → A | a room at a site at a start time holds one appointment |
| DT → A | a doctor at a start time has one appointment |

(The listing `python demo_l05.py closure` prints is `A->DPRT, P->E, E->P, D->KS, RST->A, DT->A`.) Now somebody asks: *if I know a doctor and a start time, what else do I know?*

**Do it as a growing list.** Imagine you hold a list of columns whose values you know. Each rule is a little machine: "if you hold everything on my left, you also get everything on my right". Start with the list {D, T}, and apply any rule whose left side is inside your list and which would add something new. Write down every step (`python demo_l05.py closure_md`):

| step | rule that fires | held before | gained | held after |
| --- | --- | --- | --- | --- |
| 0 | (start) | | | DT |
| 1 | D -> KS | DT | KS | DKST |
| 2 | DT -> A | DKST | A | ADKST |
| 3 | A -> DPRT | ADKST | PR | ADKPRST |
| 4 | P -> E | ADKPRST | E | ADEKPRST |

Follow every row.

1. We hold D and T. The rule D → KS has its left side (D) inside our list, so we gain K and S.
2. Now the rule DT → A has D and T inside: we gain A. (This rule could have fired right at the start; the algorithm visits the rules in the order of the list.)
3. Now A → DPRT: its left side A is inside. We already hold D and T, so we gain only P and R.
4. P → E: P is now inside, so we gain E.
5. Nothing is left: E → P would add nothing (P is held), RST → A adds nothing (A is held).

All eight columns are held: **D and T together determine the whole row**. The computer's own trace says the same, one line per rule (`python demo_l05.py closure`):

```text
$ python demo_l05.py closure
dependencies: A->DPRT, P->E, E->P, D->KS, RST->A, DT->A
start: DT
pass 1: D -> KS fires (left side inside DT), add KS
pass 1: DT -> A fires (left side inside DKST), add A
pass 2: A -> DPRT fires (left side inside ADKST), add PR
pass 2: P -> E fires (left side inside ADKPRST), add E
no rule adds anything more: closure = ADEKPRST
```

**Another start.** A patient alone, {P}:

| step | rule that fires | held before | gained | held after |
| --- | --- | --- | --- | --- |
| 0 | (start) | | | P |
| 1 | P -> E | P | E | EP |

Then nothing more fires: **a patient determines only the e-mail**. And a room and a site, {R, S}: no rule has its left side inside RS (the only rule with R and S on the left needs T as well), so the list stays RS.

**The name.** The final list is the **closure** of the starting set, written X⁺: so DT⁺ is all eight columns, P⁺ = EP and RS⁺ = RS.

**The algorithm in a few lines:**

```text
closure(X, F):
    result := X
    repeat
        for each rule  L -> R  in F:
            if L is inside result and R is not inside result:  result := result + R
    until result does not change
    return result
```

```mermaid
flowchart TD
    S["start: result = X"] --> L{"is there a rule L -> R in F<br/>with L inside result<br/>and R not inside result?"}
    L -- "yes" --> A["add R to result"]
    A --> L
    L -- "no" --> D["done: result = X+"]
```

**How to read this diagram.** The algorithm is a loop with one question. Start with the columns you hold; if some rule would teach you something new, add its right side and ask again; if none would, stop. The thing to notice is that the loop only **grows** `result`, so with n columns it stops after at most n + 1 passes.

**What people mix up.** The order in which you try the rules does not matter for the final list (a rule that cannot fire now fires later), only for how many passes it takes.

## 9. Why the list is the right one: it contains only true things, and everything true

We must show two things: that every column the algorithm adds is really determined by X, and that nothing determined is left out.

**Claim 1: everything it adds is determined by X.** At every moment, X → result can be derived with the three axioms. At the start result = X, by reflexivity. Suppose a rule L → R fires, with L inside result.

1. We have X → result (the induction hypothesis).
2. L is inside result, so result → L by reflexivity.
3. From 1 and 2, X → L by transitivity.
4. With the rule L → R, X → R by transitivity again.
5. From 1 and 4, X → result + R by union.

So the claim survives every step; at the end X → X⁺ is derivable, and by soundness it is true.

**Claim 2: it finds everything that is determined.** Suppose a column A is **not** in X⁺ when the algorithm stops. We show that X → A does **not** follow from F, by building a table in which all of F holds and X → A fails. The table has two rows. Row t1 is all 0. Row t2 is 0 on the columns of X⁺ and 1 everywhere else. Here is the table for X = {P}, whose closure is EP (`python demo_l05.py witness`):

| row | A | D | E | K | P | R | S | T |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| t1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| t2 | 1 | 1 | 0 | 1 | 0 | 1 | 1 | 1 |

Do all six rules of F hold in it? Two rows violate a rule only if they agree on its left side and differ on its right side. Check each rule:

| rule | do t1 and t2 agree on the left side? | do they agree on the right side? | rule holds |
| --- | --- | --- | --- |
| A -> DPRT | no | no | yes |
| P -> E | yes | yes | yes |
| E -> P | yes | yes | yes |
| D -> KS | no | no | yes |
| RST -> A | no | no | yes |
| DT -> A | no | no | yes |

In the general proof the same two cases cover every rule L → R of F. If L is **not** inside X⁺, the rows differ on some column of L (they differ outside X⁺), so they do not agree on the left side and the rule cannot be violated. If L **is** inside X⁺, the algorithm has stopped, so it has already added R: R is inside X⁺, and the rows agree on R. In both cases the rule holds.

Now the end of the argument. The rows agree on every column of X, because X is inside X⁺. They differ on A, since A is outside X⁺. So X → A fails in a table where every rule of F holds: **X → A is not in F⁺**. (In the table above: P → A fails, rows agree on P and differ on A.)

**What this proves.** If X → A is in F⁺ then A is in X⁺ (Claim 2, contrapositive), and by Claim 1 it can be derived with the axioms. That is the **completeness** of Armstrong's axioms promised in section 7. The two-row table is a bonus: whenever the algorithm answers "no", it hands you a tiny table that satisfies F and violates the question. The grader of [Lab 3](../labs/LAB3_Design_And_Normalisation.md) uses this idea to check your answers independently of any algorithm.

**The cost.** At most n passes over |F| rules; with a counter per rule it can be made linear, but the plain version is what you implement in the lab.

**In short:** closure asks "what can I learn from what I hold?" until nothing new appears; the stopped state is a certificate of what cannot be learned.

## 10. Keys fall out of closures

**The situation.** The manager asks: *which columns of the flat table identify an appointment?* A set of columns identifies a row if it determines everything. That is a closure question.

**The names, one at a time.**

1. A **superkey** is a set X with X⁺ = all columns.
2. A **candidate key** is a superkey from which you cannot remove a column and still have a superkey.
3. A column that lies in some candidate key is **prime**; the others are **non-prime**.

(This is the key of L01, now computed from rules instead of declared.)

**Do it: try sets from small to large.** Skip every set that contains a key already found, since it is a superkey but not a candidate key. First the eight single columns (`python demo_l05.py keys_md`):

| set | closure | all eight? |
| --- | --- | --- |
| A | ADEKPRST | yes |
| D | DKS | no |
| E | EP | no |
| K | K | no |
| P | EP | no |
| R | R | no |
| S | S | no |
| T | T | no |

**A** is a key. Next the pairs that do not contain A: 21 of them, grouped by the closure they have:

| closure | the pairs that have it |
| --- | --- |
| ADEKPRST (all eight) | DT |
| DEKPS | DE, DP |
| DKRS | DR |
| DKS | DK, DS |
| EKP | EK, KP |
| EPR | ER, PR |
| EPS | ES, PS |
| EPT | ET, PT |
| EP | EP |
| KR | KR |
| KS | KS |
| KT | KT |
| RS | RS |
| RT | RT |
| ST | ST |

(How to read a row: for DE, D gives K and S, E gives P, and nothing gives more, so the closure is DEKPS.) Only **DT** gives everything. Now the triples that contain neither A nor DT: there are 30 of them, and exactly one gives everything, **RST**. Searching every size up to all eight columns (`python demo_l05.py keys_md`, last line) finds nothing new: a larger superkey always contains one of these three. The computer's own list (`python demo_l05.py keys`):

```text
$ python demo_l05.py keys
size 1: A has closure ADEKPRST = all attributes: a key
size 2: DT has closure ADEKPRST = all attributes: a key
size 3: RST has closure ADEKPRST = all attributes: a key
candidate keys: A, DT, RST
prime attributes: ADRST
non-prime attributes: EKP
```

**What happened?** There are **three** candidate keys: the appointment number; a doctor at a start time; a room at a site at a start time. The prime columns are A, D, R, S, T. The non-prime ones are E, K, P: knowing a patient or a specialty does not identify an appointment.

**A shortcut.** A column that is on **no right side** of any rule cannot be derived from anything, so it is in **every** key. In R(A, B, C, D) with A → B and B → C, the columns A and D are on no right side: so AD is in every key, and AD⁺ = ABCD, so **AD** is the only key (the last lines of `python demo_l05.py keys` run this example).

**What people mix up.** "Candidate key" is not "the key that was declared". A table can have several, and the one you declare as `PRIMARY KEY` is a choice among them (L01, section 8).

🔬 **Section Challenge — closure and keys**

**Challenge 1 (Compute):** R(A, B, C, D, E) has the dependencies AB → C, C → D, D → B, E → A. Find all candidate keys.

<details><summary>Answer</summary>

E is on no right side, so E is in every key; E⁺ = {E, A} is not everything. Add a second column. {E, B}: E gives A, then AB → C gives C, then C → D gives D: all five, so **EB is a key**. {E, C}: A from E, D from C, B from D: all five, so **EC is a key**. {E, D}: A from E, B from D, then C from AB: all five, so **ED is a key**. {E, A} adds nothing (E already gives A). The candidate keys are EB, EC and ED. B, C and D play the same role: B → C → D → B is a cycle once A is known.

</details>

## 11. A shorter list of rules: the minimal cover

**The situation.** An expert's list is often wasteful in two ways. A rule may follow from the others (redundant), or a left side may mention a column it does not need (loose). In section 26 we will build one table per rule, so we want the shortest list that says the same.

**Do it, on a small list** (`python demo_l05.py cover`). Start with five rules: A→BC, B→C, A→B, AB→C, AC→D. There are three steps, always in this order.

**Step 1. One column on every right side.** A→BC becomes A→B and A→C. Now the list is: A→B, A→C, B→C, AB→C, AC→D (A→B was there twice; we keep it once).

**Step 2. Remove columns from the left that are not needed.** For a rule X → A and each column B in X: if A is already in (X − B)⁺ under the current rules, then B is **extraneous** and can go.

- AB→C: is C in B⁺? B→C, yes. So A is extraneous, and the rule becomes B→C.
- AC→D: is D in A⁺? A→B, A→C give B and C; AC→D needs C and A, both held, so D comes: yes. So C is extraneous, and the rule becomes A→D.

After step 2: A→B, A→C, B→C, A→D.

**Step 3. Remove rules that follow from the others.** For each rule, compute the closure of its left side **without that rule**; if the right side is inside, the rule is redundant. A→C: without it, A⁺ = A, B (by A→B), C (by B→C), D (A→D). C is inside, so A→C is redundant and goes. The others are needed.

```text
$ python demo_l05.py cover
start: A->BC, B->C, A->B, AB->C, AC->D
1. single right sides, trivial parts dropped: A->B, A->C, B->C, AB->C, AC->D
2. AB->C: closure of B under the current set contains C, so A is extraneous
2. AC->D: closure of A under the current set contains D, so C is extraneous
   after left reduction: A->B, A->C, B->C, A->D
3. A->C follows from the others (closure of A without it contains C): remove it
minimal cover: A->B, B->C, A->D
```

**The name.** The result, A→B, B→C, A→D, is a **minimal cover**: a list with the same consequences as the original (the same F⁺), in which every right side is one column, no left side has an extra column, and no rule is redundant.

**Why the order matters.** Take three rules, C→BC, BC→D, D→BD (`python demo_l05.py cover_order`). In the order of the page the result is C→D, D→B. Now swap steps 2 and 3:

```text
$ python demo_l05.py cover_order
start: C->BC, BC->D, D->BD
step 1, single right sides: C->B, BC->D, D->B
order 1-2-3: step 2 (shorten left sides) gives C->B, C->D, D->B; step 3 (drop redundant) gives C->D, D->B
order 1-3-2: step 3 first gives C->B, BC->D, D->B; then step 2 gives C->B, C->D, D->B
in the second result, redundant rules left: C->B
```

Dropping redundant rules first finds nothing to drop: C→B does not yet follow from the others, because the rule that makes it follow, C→D, only appears when BC→D is shortened. If you shorten afterwards, C→D appears, and C→B (which C→D and D→B now give) stays in the list although it is redundant. Shortening first, and dropping second, finds it. That is why the order is split, shorten, drop.

**What people mix up.** A cover is not unique (another valid order gives another list), so the grader of Lab 3 checks properties of your cover (equivalent, nothing removable, nothing shortenable), not one fixed answer. The flat clinic table's list, A→D, A→P, A→R, A→T, P→E, E→P, D→S, D→K, RST→A, DT→A, is already minimal: its 10 rules have single right sides, and no rule can be dropped.

**Part 1 in short**

- A **functional dependency** X → Y says: any two rows that agree on X agree on Y. Rows can refute one, never prove it; it comes from the domain.
- A key is a dependency whose right side is everything. Normalisation turns each rule into a key of some table.
- Three axioms derive every consequence. The **closure** X⁺ is the growing list of what X determines; a two-row table proves it complete.
- Keys are the minimal sets whose closure is everything. A minimal cover is the shortest equivalent list of rules.

---

# Part 2 — Normal forms, splitting, and what splitting costs

## 12. Four levels of "how much is left": the plan for Part 2

Part 1 gave us the tools. Part 2 uses them in the order a designer meets them:

1. **Four normal forms**, each shown with one small violating table, the split, and **the same operation repeated after the split**, so that you see the difference (sections 13–16), and then a test for the flat table (section 17).
2. **When is a split allowed?** Joining the parts must give back the old table, and no rule may be lost (sections 18–21).
3. **Two algorithms** that produce a good split, and the case where one of them loses a rule (sections 22–26).
4. A different kind of repetition (two independent lists, section 27), and the question of whether to undo it all for speed (section 28).

## 13. First normal form: one value per cell

**The situation.** The clinic keeps the phone numbers of its doctors. Reception types them into one cell, separated by commas (`python demo_l05.py nf1`):

| doctor | phones |
| --- | --- |
| Lindqvist | 555-0201 |
| Moreau | 555-0301, 555-0302 |
| Okafor | 555-0101, 555-0102 |

**Do it: three things reception wants.**

1. *Whose number is 555-0102?* The obvious query compares the cell with the number:

```text
$ python demo_l05.py nf1
select doctor from doctor_phones where phones = '555-0102';
 doctor 
--------
(0 rows)
select doctor from doctor_phones where phones like '%555-0102%';
 doctor 
--------
 Okafor
(1 row)
```

The comparison finds **nobody**, because no cell equals the number: Okafor's cell holds two. Only a text search inside the cell works.

2. *Give the number 555-0102 to a new doctor, Haas.* The server cannot know that a number belongs to one doctor, because the table does not contain numbers, only texts:

```text
$ python demo_l05.py nf1
insert into doctor_phones values ('Haas', '555-0102');
INSERT 0 1
select doctor from doctor_phones where phones like '%555-0102%' order by 1;
 doctor 
--------
 Haas
 Okafor
(2 rows)
```

Two doctors with the same number, accepted.

**The name.** A table is in **first normal form (1NF)** when every cell holds **one value**, not a list. Packing a list into a cell (`phone1, phone2, phone3` columns count as the same mistake) hides the values from the server: it cannot search them with `=`, cannot put a key or a `UNIQUE` on them, and cannot count them.

**The split.** One row per number:

| doctor | phone |
| --- | --- |
| Lindqvist | 555-0201 |
| Moreau | 555-0301 |
| Moreau | 555-0302 |
| Okafor | 555-0101 |
| Okafor | 555-0102 |

**The same two operations, repeated.** (The table has `phone` declared `unique`, because a number belongs to one doctor.)

```text
$ python demo_l05.py nf1
select doctor from doctor_phone where phone = '555-0102';
 doctor 
--------
 Okafor
(1 row)
insert into doctor_phone values ('Haas', '555-0102');
ERROR:  duplicate key value violates unique constraint "doctor_phone_phone_key"
DETAIL:  Key (phone)=(555-0102) already exists.
```

The plain `=` now finds Okafor, and the duplicate is refused. 

**What people mix up.** 1NF does not forbid arrays or JSON. PostgreSQL has both, and each is a deliberate decision to break 1NF for that column; you accept that the server cannot enforce rules inside it. The mistake is to do it *by accident*, as a text with commas.

## 14. Second normal form: the whole key, not a part of it

**The situation.** A prescription line says which drugs were prescribed at which appointment and in what dose. The key is the pair (appointment, drug): the same drug may appear in many appointments, and one appointment has many drugs (`python demo_l05.py nf2`):

| appt_id | drug_code | drug_name | dose |
| --- | --- | --- | --- |
| 101 | ASP | Aspirin | 1 |
| 101 | STA | Statin | 1 |
| 102 | ASP | Aspirin | 2 |
| 103 | AMX | Amoxicillin | 3 |
| 103 | ASP | Aspirin | 1 |

**Look for the repeated fact.** The name "Aspirin" is written three times. Which columns decide it? Only `drug_code`: whatever the appointment, ASP is Aspirin. So we have the rule **drug_code → drug_name**. Its left side, `drug_code`, is **half of the key** (appt_id, drug_code). The dose, in contrast, needs both: a dose belongs to this drug *at this appointment*.

**Do it: two operations.** The pharmacy renames Aspirin, and the pharmacy adds a new drug that nobody has been prescribed yet:

```text
$ python demo_l05.py nf2
update appt_drug set drug_name = 'Acetylsalicylic acid' where appt_id = 101 and drug_code = 'ASP';
UPDATE 1
select drug_code, count(distinct drug_name) as names from appt_drug group by drug_code order by 1;
 drug_code | names 
-----------+-------
 AMX       |     1
 ASP       |     2
 STA       |     1
(3 rows)
insert into appt_drug (drug_code, drug_name, dose) values ('IBU', 'Ibuprofen', 1);
ERROR:  null value in column "appt_id" of relation "appt_drug" violates not-null constraint
```

Aspirin now has two names (the update touched one of three rows), and ibuprofen cannot be stored (the insertion anomaly of L01).

**The name.** A column that is not part of any key (a **non-prime** column) must depend on the **whole** of each candidate key. A dependency on **part** of a key, like `drug_code → drug_name`, is a **partial dependency**. A table without partial dependencies (and in 1NF) is in **second normal form (2NF)**. A table whose key has a single column cannot have a partial dependency.

**The split.** The partial dependency gets a table of its own, in which its left side is the whole key:

| drug_code | drug_name |
| --- | --- |
| AMX | Amoxicillin |
| ASP | Aspirin |
| STA | Statin |

| appt_id | drug_code | dose |
| --- | --- | --- |
| 101 | ASP | 1 |
| 101 | STA | 1 |
| 102 | ASP | 2 |
| 103 | AMX | 3 |
| 103 | ASP | 1 |

**The same two operations, repeated.**

```text
$ python demo_l05.py nf2
update drug set drug_name = 'Acetylsalicylic acid' where drug_code = 'ASP';
UPDATE 1
select a.appt_id, a.drug_code, d.drug_name from appt_drug2 a join drug d using (drug_code) where drug_code = 'ASP' order by 1;
 appt_id | drug_code |      drug_name       
---------+-----------+----------------------
     101 | ASP       | Acetylsalicylic acid
     102 | ASP       | Acetylsalicylic acid
     103 | ASP       | Acetylsalicylic acid
(3 rows)
insert into drug values ('IBU', 'Ibuprofen');
INSERT 0 1
```

One row changed, and all three prescription lines show the new name; ibuprofen has a home.

## 15. Third normal form: no non-key column may decide another

**The situation.** A table that lists appointments with the doctor and his specialty. The key is the appointment alone, so there is no partial dependency (`python demo_l05.py nf3`):

| appt_id | doctor_id | specialty |
| --- | --- | --- |
| 1 | 11 | cardiology |
| 2 | 12 | general |
| 4 | 11 | cardiology |
| 5 | 12 | general |
| 6 | 10 | general |
| 10 | 11 | cardiology |

**Look for the repeated fact.** "Doctor 11 is a cardiologist" is written three times. The rule is `doctor_id → specialty`, and now **neither side is part of a key**: the key is `appt_id`. The specialty depends on the appointment *through the doctor*: appointment → doctor → specialty. That chain is a **transitive dependency**.

**Do it: the same two operations.** Doctor 11 retrains; and a new doctor has not had an appointment yet:

```text
$ python demo_l05.py nf3
update appt3 set specialty = 'vascular surgery' where appt_id = 1;
UPDATE 1
select doctor_id, count(distinct specialty) as specialties from appt3 group by doctor_id order by 1;
 doctor_id | specialties 
-----------+-------------
        10 |           1
        11 |           2
        12 |           1
(3 rows)
insert into appt3 (doctor_id, specialty) values (13, 'dermatology');
ERROR:  null value in column "appt_id" of relation "appt3" violates not-null constraint
```

Doctor 11 has two specialties, and doctor 13 has no place.

**The name.** A table is in **third normal form (3NF)** when for every non-trivial rule X → A that holds, **X is a superkey, or A is prime** (part of some candidate key). The second half is an escape hatch that we explain in section 16. In the table above, `doctor_id → specialty` violates it: `doctor_id` is not a superkey, `specialty` is not prime.

**The split.** The transitive dependency gets a table where its left side is the key:

| doctor_id | specialty |
| --- | --- |
| 10 | general |
| 11 | cardiology |
| 12 | general |

| appt_id | doctor_id |
| --- | --- |
| 1 | 11 |
| 2 | 12 |
| 4 | 11 |
| 5 | 12 |
| 6 | 10 |
| 10 | 11 |

**The same two operations, repeated:**

```text
$ python demo_l05.py nf3
update doctor3 set specialty = 'vascular surgery' where doctor_id = 11;
UPDATE 1
select a.appt_id, a.doctor_id, d.specialty from appt3b a join doctor3 d using (doctor_id) where doctor_id = 11 order by 1;
 appt_id | doctor_id |    specialty     
---------+-----------+------------------
       1 |        11 | vascular surgery
       4 |        11 | vascular surgery
      10 |        11 | vascular surgery
(3 rows)
insert into doctor3 values (13, 'dermatology');
INSERT 0 1
```

**What people mix up.** 2NF and 3NF are about *where the left side sits*: in a part of the key (2NF), or outside the key altogether (3NF). A memory aid: "the whole key (2NF), and nothing but the key (3NF)".

## 16. Boyce-Codd normal form: no exceptions

**The situation.** 3NF has the escape hatch "or A is prime". Why would anybody want it? Because without it, some tables would have to be split in a way that destroys a rule (section 25). But the hatch lets a repetition through. A table of addresses: city (C), street (S), zip code (Z). Two rules: a street in a city has one zip (**CS → Z**), and a zip belongs to one city (**Z → C**). Both CS and SZ are keys (`python demo_l05.py nfbcnf`):

| city | street | zip |
| --- | --- | --- |
| Shelbyville | Main St | 20001 |
| Springfield | Elm St | 10001 |
| Springfield | Main St | 10001 |
| Springfield | Oak Ave | 10002 |

**Is it in 3NF?** The rule Z → C has a left side Z that is **not** a superkey (Z⁺ = ZC, not CSZ), but the right side C is prime (it is in the key CS). So the hatch applies and the table **is in 3NF**. Yet look: "zip 10001 is in Springfield" is written twice.

**Do it: the same two operations.** Zip 10001 is renamed Springtown, and a new zip, 10003 (Springfield), is created before any street has been recorded:

```text
$ python demo_l05.py nfbcnf
update addr_all set city = 'Springtown' where city = 'Springfield' and street = 'Main St';
UPDATE 1
select zip, count(distinct city) as cities from addr_all group by zip order by 1;
  zip  | cities 
-------+--------
 10001 |      2
 10002 |      1
 20001 |      1
(3 rows)
insert into addr_all (city, zip) values ('Springfield', '10003');
ERROR:  null value in column "street" of relation "addr_all" violates not-null constraint
```

The same two anomalies, in a table that is in 3NF.

**The name.** A table is in **Boyce-Codd normal form (BCNF)** when for **every** non-trivial rule X → A that holds, X is a superkey. No hatch.

**The split.** The rule that violates it gets its own table:

| zip | city |
| --- | --- |
| 10001 | Springfield |
| 10002 | Springfield |
| 20001 | Shelbyville |

| street | zip |
| --- | --- |
| Elm St | 10001 |
| Main St | 10001 |
| Oak Ave | 10002 |
| Main St | 20001 |

**The same two operations, repeated:**

```text
$ python demo_l05.py nfbcnf
update zip_city set city = 'Springtown' where zip = '10001';
UPDATE 1
insert into zip_city values ('10003', 'Springfield');
INSERT 0 1
select s.street, s.zip, z.city from street_zip s join zip_city z using (zip) where zip = '10001' order by 1;
 street  |  zip  |    city    
---------+-------+------------
 Elm St  | 10001 | Springtown
 Main St | 10001 | Springtown
(2 rows)
```

One row changed, both streets of zip 10001 now read Springtown, and the new zip is stored without a street. We will see in section 25 what this split costs.

## 17. Which form does the flat table violate?

**The situation.** Now we can say, for the 8-column table of section 1, exactly which promises it breaks. The test is the same for every rule X → A: ask three questions of the left side and the right side, using the keys A, DT and RST and the prime columns A, D, R, S, T from section 10. (`python demo_l05.py nftest`):

| rule | left side a superkey? | right side all prime? | left side inside a key, right side non-prime? | breaks BCNF | breaks 3NF | breaks 2NF |
| --- | --- | --- | --- | --- | --- | --- |
| A -> DPRT | yes | no | no | no | no | no |
| P -> E | no | no | no | YES | YES | no |
| E -> P | no | no | no | YES | YES | no |
| D -> KS | no | no | yes | YES | YES | YES |
| RST -> A | yes | yes | no | no | no | no |
| DT -> A | yes | yes | no | no | no | no |

**Read it row by row.**

- **A → DPRT.** A is a key. Fine for every form.
- **P → E.** P is not a key, E is not prime: it breaks 3NF and BCNF. It is not a partial dependency, because P is not even part of a key. That is the **update anomaly of section 1**.
- **E → P.** The same, with the roles swapped.
- **D → KS.** D is not a key and K is not prime, so it breaks 3NF and BCNF. And since D is *part* of the key DT while K is non-prime, it is also a **partial dependency**: the flat table is not even in 2NF. (S is prime, as it is part of RST; for 2NF only K matters.) This is the **deletion and insertion anomaly of section 1**.
- **RST → A and DT → A.** Their left sides are keys. Fine.

**The ladder.** Each form includes the next:

```mermaid
flowchart LR
    A["1NF: one value per cell"] --> B["2NF: no non-prime column<br/>depends on part of a key"]
    B --> C["3NF: left side a superkey<br/>or right side prime"]
    C --> D["BCNF: left side a superkey"]
    D --> E["4NF: also for the<br/>lists of section 27"]
```

**How to read this diagram.** Going right, the promise gets stronger: a table in BCNF is in 3NF, one in 3NF is in 2NF, and so on. The thing to notice is that the only difference between the third and fourth box is the words "or the right side is prime", the hatch that section 16 showed letting a repetition through and that section 25 shows to be useful.

**A mechanical test for BCNF.** *A table is in BCNF exactly when, for every set X of its columns, the closure X⁺ (cut down to the table's columns) is either X itself or all of the columns.* If some X has a closure strictly in between, X → (X⁺ − X) is a violation. The demo and the grader of Lab 3 use exactly this test, because it works without computing the projection of the rules onto a fragment.

**In short:** 1NF is about cells; 2NF is about a rule whose left side is part of a key; 3NF is about a rule whose left side is no key, unless the right side is prime; BCNF takes the exception away.

## 18. A split that invents rows

**The situation.** Splitting is the cure, but L04, section 8, already showed that splitting can go wrong: three small tables joined to a fourth, invented fact. Here is the same thing for a table with a rule. We take the columns A (appointment), D (doctor) and S (site) of the five rows of section 3 (`python demo_l05.py joinback`):

| A | D | S |
| --- | --- | --- |
| 1 | 11 | Harbour |
| 6 | 10 | Harbour |
| 7 | 11 | Harbour |
| 11 | 12 | Hill |
| 12 | 10 | Harbour |

**Before.** Somebody proposes to split it into "which appointments are at which site" and "which doctors are at which site", sharing the column S:

| A | S |
| --- | --- |
| 1 | Harbour |
| 6 | Harbour |
| 7 | Harbour |
| 11 | Hill |
| 12 | Harbour |

| D | S |
| --- | --- |
| 10 | Harbour |
| 11 | Harbour |
| 12 | Hill |

**Do it: join them back** (L01, section 14: put each row of the left beside each row of the right that has the same S):

| A | D | S | check |
| --- | --- | --- | --- |
| 1 | 10 | Harbour | INVENTED |
| 1 | 11 | Harbour |  |
| 6 | 10 | Harbour |  |
| 6 | 11 | Harbour | INVENTED |
| 7 | 10 | Harbour | INVENTED |
| 7 | 11 | Harbour |  |
| 11 | 12 | Hill |  |
| 12 | 10 | Harbour |  |
| 12 | 11 | Harbour | INVENTED |

```text
$ python demo_l05.py joinback
 rows_after_join | rows_before 
-----------------+-------------
               9 |           5
```

**After.** Five rows went in and nine came out. Four of the nine (marked) were never in the table: appointment 1 was with doctor 11, but the join also says it was with doctor 10. Each appointment at Harbour is paired with each doctor of Harbour, because S alone does not say which.

**Now the same with another split:** "which doctor does each appointment have" (A, D) and "which site does each doctor work at" (D, S), sharing D:

| A | D |
| --- | --- |
| 1 | 11 |
| 6 | 10 |
| 7 | 11 |
| 11 | 12 |
| 12 | 10 |

| D | S |
| --- | --- |
| 10 | Harbour |
| 11 | Harbour |
| 12 | Hill |

Joined back:

| A | D | S |
| --- | --- | --- |
| 1 | 11 | Harbour |
| 6 | 10 | Harbour |
| 7 | 11 | Harbour |
| 11 | 12 | Hill |
| 12 | 10 | Harbour |

```text
$ python demo_l05.py joinback
select count(*) as invented from (select a.a, a.d, d.s from a_d a join d_s d on d.d = a.d except select appt_id, doctor_id, site from five) x;
 invented 
----------
        0
```

Exactly the five original rows: nothing invented, nothing lost.

**The names.** A split whose join gives back exactly the original is a **lossless-join** split; the first one is **lossy**. (Here it did not drop rows, it added false ones; "lossy" means information was lost, because after the join you can no longer tell the true rows from the false.)

**The actual problem** is not that the join has more rows. It is that **the data no longer says what was true**: after the lossy split, nobody can recover that appointment 1 was with doctor 11 and not 10.

**What is different between the two splits?** The shared column. In the lossy split it was S: many doctors and many appointments share a site, so S points to many rows on each side. In the lossless split it was D, and **D identifies one row in (D, S)**, since every doctor has one site. The next section turns this into a rule.

## 19. The test: the shared columns must determine one of the parts

**The claim.** Splitting a table R into R₁ and R₂ is lossless **if and only if** the columns they share determine R₁ or determine R₂: (R₁ ∩ R₂) → R₁ or (R₁ ∩ R₂) → R₂ follows from the rules. In words: *the shared columns are a key of one of the two parts.*

**Check it on the two splits.** For the lossy split the shared set is S, and S⁺ = S, because no rule has S on the left. S determines neither (A, S) nor (D, S). **Lossy**. For the lossless split the shared set is D, and D⁺ = DKS contains (D, S). **Lossless**. On the clinic table: split into (P, E) and everything else (A, P, D, S, K, R, T); they share P, and P⁺ = EP contains (P, E), so the split is lossless:

```text
$ python demo_l05.py lossless
intersection P, closure EP; R1 = EP inside it: True
```

**The idea in words (the "if" half).** Take a row of the join. It is made of one row s₁ from R₁ and one row s₂ from R₂ that agree on the shared columns. If the shared columns determine R₁, then s₁ and s₂, which agree there, agree on **all** of R₁, so s₂ already contains the whole of s₁. The joined row is s₂ itself, a row of the original.

**The proof, "if".** Let r be a legal instance and t a row of the join r₁ ⋈ r₂ of its two projections.

1. Then t agrees on R₁ with some row s₁ of r, and on R₂ with some row s₂ of r.
2. s₁ and s₂ agree on R₁ ∩ R₂ (both agree with t there).
3. Assume R₁ ∩ R₂ → R₁. Then s₁ and s₂ agree on all of R₁.
4. So s₂ equals t on R₂ (by 1) and on R₁ (by 3 and 1): t = s₂, a row of r. (The other case is symmetric.)
5. A join never loses a row of r, so r = r₁ ⋈ r₂.

**The idea in words (the "only if" half).** If the shared columns determine neither part, we can build two rows that agree on the shared columns and differ on something in each part; then the join mixes them.

**The proof, "only if".** Let X = R₁ ∩ R₂. Suppose X → R₁ and X → R₂ both fail, which means that R₁ and R₂ each have a column outside X⁺: pick a in R₁ − X⁺ and b in R₂ − X⁺.

1. Take the two-row table of section 9: s₁ all 0; s₂ is 0 on the columns of X⁺ and 1 elsewhere. It satisfies all rules, so it is a legal instance.
2. The rows agree on X (inside X⁺), so the join of the projections contains the row t that takes R₁ from s₁ and R₂ from s₂.
3. t has 0 in a (from s₁) and 1 in b (from s₂).
4. t is not s₁, because s₁ has 0 in b. t is not s₂, because s₂ has 1 in a. So t is not in r.
5. The join has a row that r does not: the split is lossy. ∎

**What people mix up.** "The join happens to be right on today's rows." Section 4 told us that rows prove nothing. Two rows of different doctors at the same site are enough to break the lossy split, and a clinic gets them on day one. The test above is about every legal state.

## 20. More than two parts: the chase

**The situation.** The binary test handles two parts. With three or more, we use the **chase**, the two-row idea scaled up. We take the split of the flat table that we will build in section 23: (P, E), (D, K, S) and (A, D, P, R, T).

**Do it, step by step.** Build one row per part. In the row of a part, write a **known** symbol (a_X, "the real value of X") in each column the part has, and a **private unknown** (bNX, "some value, particular to row N") in every other column (`python demo_l05.py lossless`):

```text
$ python demo_l05.py lossless
initial tableau (a_X = known value of X, bNX = unknown value in row N):
      A     D     E     K     P     R     S     T   
  R1  b1A   b1D   a_E   b1K   a_P   b1R   b1S   b1T 
  R2  b2A   a_D   b2E   a_K   b2P   b2R   a_S   b2T 
  R3  a_A   a_D   b3E   b3K   a_P   a_R   b3S   a_T 
```

The idea: the join contains a row built from the real values of one original row, taken from each part. If we can show that the parts *must* fit together into one row where everything is known, then the join cannot invent anything.

Now apply the rules as rewriting steps. If two rows agree on the left side of X → A, then they must agree on A, so make the two A cells equal (the known symbol wins).

1. R1 and R3 both have a_P. The rule P → E says they agree on E. R1 has a_E, R3 has b3E: so b3E becomes a_E.
2. R2 and R3 both have a_D. D → K: b3K becomes a_K. D → S: b3S becomes a_S.

```text
$ python demo_l05.py lossless
rows agree on P, so P -> E forces b3E = a_E in column E
rows agree on D, so D -> K forces b3K = a_K in column K
rows agree on D, so D -> S forces b3S = a_S in column S
final tableau:
      A     D     E     K     P     R     S     T   
  R1  b1A   b1D   a_E   b1K   a_P   b1R   b1S   b1T 
  R2  b2A   a_D   b2E   a_K   b2P   b2R   a_S   b2T 
  R3  a_A   a_D   a_E   a_K   a_P   a_R   a_S   a_T 
a row with only known values exists: True  =>  lossless
```

**What happened?** Row R3 has become all known: every column holds the real value of one row of the original. That is a row of the join, and it must be in the original table. For any legal original table the same holds for each of its rows, so the join gives back exactly the original: **lossless**.

**The name and the rule.** This is the **chase**. Apply the rules as rewriting steps until nothing changes; the split is lossless exactly when some row is all known. It stops, because each step makes two symbols equal, so the number of different symbols only shrinks.

**A lossy split** of the same table, (A, E, P, R, T) and (D, K, R, S, T), sharing R and T: no rule has a left side inside RT, so no step fires, and no row is all known:

```text
$ python demo_l05.py lossless
a row with only known values exists: False  =>  lossy
```

**Why it is correct.** The final tableau satisfies all rules (nothing more can be rewritten). If it has no all-known row, read it as a table: it is a legal instance, and the join of its projections contains a row (known symbols taken from every part) that the table does not have. If it has one, every legal instance must contain that row.

## 21. A second check: was a rule lost?

**The situation.** After the flat table is split into three, the rule DT → A (a doctor at a start time has one appointment) has its columns D, T and A in one part, so a key of that part can enforce it. But what about RST → A, whose R and T are in one part and S in another? A key can only look inside one table. If a rule's columns are spread over several tables, no key enforces it.

**The test.** For each rule X → Y, start with Z = X. Repeat: for each part Rᵢ, take what you hold inside Rᵢ, close it under **all** the rules, keep what lands inside Rᵢ, and add it to Z. Stop when nothing new appears. The rule is **preserved** if Y is inside Z. (Each step uses only what is visible inside one part; it is the projection of the rules onto the part, without writing it out.) For the three parts (A, D, P, R, T), (E, P) and (D, K, S) (`python demo_l05.py preserve_trace`):

| rule | start Z | what each fragment adds | final Z | right side inside Z? |
| --- | --- | --- | --- | --- |
| A -> DPRT | A | ADPRT adds DPRT; EP adds E; DKS adds KS | ADEKPRST | yes |
| P -> E | P | EP adds E | EP | yes |
| E -> P | E | EP adds P | EP | yes |
| D -> KS | D | DKS adds KS | DKS | yes |
| RST -> A | RST | nothing | RST | NO: lost |
| DT -> A | DT | ADPRT adds APR; EP adds E; DKS adds KS | ADEKPRST | yes |

Look at the row **RST → A**. We hold R, S, T. Inside ADPRT we hold R and T, whose closure is just RT: nothing new. Inside DKS we hold S, whose closure is S. Inside EP we hold nothing. No part can add anything, so A never arrives. This rule can no longer be checked inside one table.

Two properties, then, and they are independent: **lossless** (the join gives back the old table) and **dependency preserving** (every rule can be checked inside one part). A split can have either without the other.

🔬 **Section Challenge — lossless and preserving**

**Challenge 2 (Prove):** R(A, B, C) with F = {A → B}. Is the split into (A, B) and (B, C) lossless? Is it dependency preserving? Give a two-row instance that shows the answer if it is not lossless.

<details><summary>Answer</summary>

The shared column is B, and B⁺ = {B} (no rule has B on the left), which contains neither (A, B) nor (B, C). By the test of section 19 the split is **lossy**. A witness: rows (a1, b, c1) and (a2, b, c2). Both satisfy A → B (the A values differ). The projections are {(a1, b), (a2, b)} and {(b, c1), (b, c2)}; the join has four rows, including (a1, b, c2) and (a2, b, c1), which were never stored. The split *preserves* the rule A → B, because A and B are both in the first part. So preservation and losslessness are independent: a split can have one without the other.

</details>

## 22. BCNF by repeated splitting

**The situation.** We now have what we need for an algorithm: find a violation, split on it in a way that is lossless, and repeat on the parts.

**The rule of the algorithm.** If a table R violates BCNF, pick a violating rule X → Y, with Y chosen as everything X determines (X⁺ − X, cut down to R). Split R into **R₁ = X ∪ Y** and **R₂ = R − Y**.

**Why it is lossless.** R₁ ∩ R₂ = X, and X → R₁ holds (R₁ is X and what X determines), so section 19's test says lossless. **Why it ends.** Each part is smaller than R. (`python demo_l05.py bcnf`)

```text
$ python demo_l05.py bcnf
ADEKPRST: D -> KS violates BCNF (D is not a key of ADEKPRST); split into DKS and ADEPRT
  DKS is in BCNF (keys: D)
  ADEPRT: E -> P violates BCNF (E is not a key of ADEPRT); split into EP and ADERT
    EP is in BCNF (keys: E, P)
    ADERT is in BCNF (keys: A, DT)
fragments: DKS, EP, ADERT
dependencies not preserved: RST->A
```

**Follow it.**

1. In the whole table, D → KS violates BCNF (D is not a key). X = D, Y = KS. R₁ = DKS, R₂ = ADEPRT (everything minus K and S).
2. DKS has the key D: it is in BCNF.
3. In ADEPRT, E → P violates BCNF: E is not a key there. R₁ = EP, R₂ = ADERT (minus P).
4. EP is in BCNF (keys E and P). ADERT has the keys A and DT: BCNF.

```mermaid
flowchart TD
    R["appointments: A D E K P R S T"] -->|"D -> KS"| R1["DKS: doctor, site, specialty"]
    R --> R2["ADEPRT"]
    R2 -->|"E -> P"| R21["EP: patient, e-mail"]
    R2 --> R22["ADERT: appointment, doctor, e-mail, room, start"]
```

**How to read this diagram.** Each split is labelled with the rule that caused it: first the doctor's facts leave, then the patient's. The leaves are the final tables. The thing to notice is that `ADERT` keeps the e-mail but not the patient number: splitting on E → P removed P from it. Choosing P → E first would keep P and drop E; both are correct, so the result is not unique.

**The last line** says something we deal with in section 24: *dependencies not preserved: RST → A*.

## 23. The design you get, and the same three changes

Section 22 kept the e-mail; the equally correct split on P → E instead keeps the patient number in the appointment table, which is the one used in section 20. We use it here, because appointments naturally refer to patients (`python demo_l05.py split3`). Two of the three tables:

| P | E |
| --- | --- |
| 1 | patient1@example.org |
| 2 | patient2@example.org |
| 3 | patient3@example.org |
| 4 | patient4@example.org |
| 5 | patient5@example.org |

| D | S | K |
| --- | --- | --- |
| 10 | Harbour | general |
| 11 | Harbour | cardiology |
| 12 | Hill | general |

and `appt (A, P, D, R, T)` with the 12 appointments, each now holding two **numbers** that refer to the other tables instead of the facts themselves:

| A | P | D | R | T |
| --- | --- | --- | --- | --- |
| 1 | 2 | 11 | 2 | 10:00 |
| 2 | 3 | 12 | 1 | 11:00 |
| 3 | 4 | 10 | 2 | 12:00 |
| 4 | 5 | 11 | 1 | 13:00 |
| 5 | 1 | 12 | 2 | 14:00 |
| 6 | 2 | 10 | 1 | 15:00 |
| 7 | 3 | 11 | 2 | 16:00 |
| 8 | 4 | 12 | 1 | 17:00 |
| 9 | 5 | 10 | 2 | 18:00 |
| 10 | 1 | 11 | 1 | 19:00 |
| 11 | 2 | 12 | 2 | 20:00 |
| 12 | 3 | 10 | 1 | 21:00 |

**Nothing is lost.** Joining the three tables gives 12 rows, each complete:

```text
$ python demo_l05.py split3
 appt_rows | patient_rows | doctor_rows 
-----------+--------------+-------------
        12 |            5 |           3
 rows_of_the_join | complete_rows 
------------------+---------------
               12 |            12
```

**The same three changes that failed in section 1**, one at a time:

```text
$ python demo_l05.py split3
update patient set email = 'ada@new.example.org' where patient_id = 1;
UPDATE 1
select count(*) as emails_of_patient_1 from (select distinct email from patient where patient_id = 1) x;
 emails_of_patient_1 
---------------------
                   1
delete from appt where doctor_id = 12;
DELETE 4
select doctor_id, site, specialty from doctor where doctor_id = 12;
 doctor_id | site | specialty 
-----------+------+-----------
        12 | Hill | general
insert into doctor values (13, 'Dunes', 'dermatology');
INSERT 0 1
```

| Change | Flat table (section 1) | Three tables |
| --- | --- | --- |
| Patient 1 changes address | patient 1 has two e-mail addresses | 1 row changed, 1 address |
| The four appointments of doctor 12 are deleted | the clinic forgets that doctor 12 exists | doctor 12 is still there, at Hill |
| A new doctor, no appointment yet | `ERROR: null value in column "appt_id"` | accepted |

## 24. What the split lost: two appointments in one room at one time

**The situation.** The flat table had the key RST: a room at a site at a start time holds one appointment, and the server enforced it. Section 21 said that the split cannot. Let us see what that means (`python demo_l05.py split3`). Two appointments in room 1 at 09:00 on the same day, with two doctors of the same site (Harbour):

```text
$ python demo_l05.py split3
insert into appt values (13, 1, 10, 1, '2027-03-02 09:00'), (14, 2, 11, 1, '2027-03-02 09:00');
INSERT 0 2
```

| A | S | R | T | D |
| --- | --- | --- | --- | --- |
| 13 | Harbour | 1 | 09:00 | 10 |
| 14 | Harbour | 1 | 09:00 | 11 |

Both inserts were accepted. The site (S) is in `doctor`, the room and time (R, T) are in `appt`, and no key sees all three. **The rule RST → A is broken, and nothing refused it.**

**What do we do about it?** Three possible answers: keep the rule in a table with its own key (3NF synthesis, section 26); enforce it with a trigger or a periodic check (L06); or, in the real clinic schema of L04, use an exclusion constraint on the room (L04, section 21). Which one is right depends on how important the rule is. The point is to **know** that the split lost it.

## 25. When BCNF loses a rule: the postcode

**The situation.** Section 24 showed a rule that a split lost. For the flat table the rule did not matter much. Here is the smallest case where BCNF *must* lose a rule, and where the lost rule is the important one. It is the address table of section 16: city C, street S, zip Z, with **CS → Z** (a street in a city has one zip) and **Z → C** (a zip belongs to one city). The keys are CS and SZ, and Z → C violates BCNF. The split of section 16 was (Z, C) and (S, Z):

```text
create table zip_city (zip text primary key, city text not null);
create table street_zip (street text not null, zip text not null references zip_city, primary key (street, zip));
```

**Guess first.** Both new tables have keys. Do they enforce both rules? (`python demo_l05.py cszloss`)

**Do it.** Springfield has zips 10001 and 10002. Main St is registered with zip 10001; then somebody registers Main St again with zip 10002:

```text
$ python demo_l05.py cszloss
insert into zip_city values ('10001', 'Springfield'), ('10002', 'Springfield');
INSERT 0 2
insert into street_zip values ('Main St', '10001');
INSERT 0 1
insert into street_zip values ('Main St', '10002');
INSERT 0 1
```

**Both accepted.** Join the tables to see what the clinic's address book now says:

```text
$ python demo_l05.py cszloss
select z.city, s.street, s.zip from street_zip s join zip_city z using (zip) order by 3;
    city     | street  |  zip  
-------------+---------+-------
 Springfield | Main St | 10001
 Springfield | Main St | 10002
```

| city | street | zip |
| --- | --- | --- |
| Springfield | Main St | 10001 |
| Springfield | Main St | 10002 |

**What happened?** Main St in Springfield has **two** zips: CS → Z is false in the joined data. No key could refuse it, because the rule needs C (which lives in `zip_city`) and S (which lives in `street_zip`) together. The rule was lost by the split, exactly as the test of section 21 would have said.

**The repair: keep a 3NF table and let a foreign key do the second half.** Instead of splitting, keep the single table `addr (city, street, zip)` with the key (city, street): that enforces CS → Z. And add a table of valid (zip, city) pairs, with a **composite foreign key** from `addr (zip, city)` to it: that enforces Z → C. Four inserts, in order:

| # | Statement | Result | Which part refused it |
| --- | --- | --- | --- |
| 1 | Springfield, Main St, 10001 | accepted | |
| 2 | Springfield, Main St, **10002** | refused | the key `(city, street)`: Main St already has a zip |
| 3 | Springfield, Elm St, **20001** | refused | the foreign key `(zip, city)`: 20001 belongs to Shelbyville |
| 4 | Springfield, Elm St, 10002 | accepted | |

```text
$ python demo_l05.py cszloss
insert into addr (city, street, zip) values ('Springfield', 'Main St', '10002');
ERROR:  duplicate key value violates unique constraint "addr_pkey"
DETAIL:  Key (city, street)=(Springfield, Main St) already exists.
insert into addr (city, street, zip) values ('Springfield', 'Elm St', '20001');
ERROR:  insert or update on table "addr" violates foreign key constraint "addr_zip_city_fkey"
DETAIL:  Key (zip, city)=(20001, Springfield) is not present in table "zip_city3".
insert into addr (city, street, zip) values ('Springfield', 'Elm St', '10002');
INSERT 0 1
```

**The idea.** The city is now stored in two places per address, but the foreign key guarantees that the copies agree, so this redundancy is **controlled**: it cannot produce an update anomaly. The lesson: **BCNF is not always the right target. When a split loses a rule, either keep the 3NF table and enforce the extra rule with a composite foreign key, or keep BCNF and enforce the rule with a trigger.**

🔬 **Section Challenge — what does the decomposition lose?**

**Challenge 3 (Design):** R(A, B, C) with F = {AB → C, C → B}. Find the candidate keys, decide whether R is in 3NF and in BCNF, and say what a BCNF decomposition loses.

<details><summary>Answer</summary>

{A, B}⁺ = ABC. {A, C}: C → B gives B, so AC → ABC. Both are keys: **AB and AC**; B and C are prime. BCNF: C → B has the left side C, which is not a superkey ({C}⁺ = {B, C}, no A), so **R is not in BCNF**. 3NF: for C → B the right side B is prime, so the hatch applies; AB → C has a key as left side. So **R is in 3NF**. The BCNF split on C → B gives (C, B) and (A, C): lossless (the shared C is a key of (C, B)). The preservation test of section 21 from AB: part (A, C) adds the closure of A, which is A; part (C, B) adds the closure of B, which is B; so Z stays AB and C never arrives: AB → C is **lost**. It is the postcode example in other letters.

</details>

## 26. 3NF by synthesis: build tables from the rules instead of splitting

**The situation.** Splitting (BCNF) can lose a rule. Is there a method that never does? Yes: do not start from the table and cut it; start from the **rules** and build one table per rule.

**The recipe.**

1. Compute a minimal cover G of the rules (section 11).
2. Group the rules of G by their left side. Each group X → A₁, ..., X → Aₖ gives a table with the columns X ∪ {A₁, ..., Aₖ}.
3. If no table contains a candidate key of the whole relation, add a table with a candidate key.
4. Remove any table whose columns are contained in another table.

**Do it on the flat table** (`python demo_l05.py synth`):

```text
$ python demo_l05.py synth
minimal cover: A->D, A->P, A->R, A->T, P->E, E->P, D->K, D->S, RST->A, DT->A
group A -> DPRT gives the table ADPRT
group P -> E gives the table EP
group E -> P gives the table EP
group D -> KS gives the table DKS
group RST -> A gives the table ARST
group DT -> A gives the table ADT
candidate keys of the whole table: A, DT, RST
a fragment contains a key (A, DT, RST): no key table has to be added
tables left after dropping contained ones: ADPRT, EP, DKS, ARST
dependencies not preserved: none
```

**Follow it.**

| Step | What happens | Result |
| --- | --- | --- |
| 1 | the minimal cover: ten single-column rules | A→D, A→P, A→R, A→T, P→E, E→P, D→K, D→S, RST→A, DT→A |
| 2 | group by left side | A (4 rules), P, E, D (2 rules), RST, DT: six groups, six tables |
| 3 | does a table contain a key? ADPRT contains the key A | no extra table |
| 4 | drop tables inside others | ADT is inside ADPRT; EP was produced twice and is kept once |

Four tables are left: **ADPRT** (the appointment), **EP** (patient and e-mail), **DKS** (doctor) and **ARST**, which carries the rule RST → A and has RST as its key. The last line says: *dependencies not preserved: none*. The rule that BCNF lost in section 24 has its own table with its own key.

**Why it works.**

- **Preserving.** Every rule of G has its columns in the table of its group, so a key of that table enforces it.
- **Lossless.** Some table contains a candidate key K, and K⁺ is everything. So there is a sequence of rules L₁ → A₁, L₂ → A₂, ... where each Lᵢ lies inside K ∪ {A₁, ..., Aᵢ₋₁}. Run the chase: the row of K's table is known on K; the row of rule 1's table is known on L₁, so it agrees with K's row there and the rule makes K's row known on A₁; by induction K's row becomes known everywhere. (The chase of section 20.)
- **3NF.** Each table has its group's left side as a key, and that every other rule inside it is harmless follows from the minimality of the cover (Bernstein's 1976 argument, not proved here).

The grader of Lab 3 checks all three properties by brute force.

**What it costs.** ARST repeats S, which is also in DKS (through the doctor). That is a bit of redundancy that 3NF allows and BCNF does not. A composite foreign key can keep the copy honest, as in section 25.

**In short:** BCNF decomposition always gives a lossless split in BCNF and may lose a rule; 3NF synthesis always gives a lossless, rule-preserving split in 3NF and may keep a little redundancy.

## 27. Two independent lists in one table: multivalued dependencies

Everything so far was about rules of the form "this determines that". There is another kind of repetition that has no such rule.

**The situation.** Dr Okafor speaks English and Yoruba and works at Harbour and Hill. The languages have nothing to do with the sites. Stored in one table `(doctor, lang, site)`, the facts come as every combination (`python demo_l05.py mvd`):

| doctor | lang | site |
| --- | --- | --- |
| Okafor | English | Harbour |
| Okafor | English | Hill |
| Okafor | Yoruba | Harbour |
| Okafor | Yoruba | Hill |

**Is it in BCNF?** There is no rule here at all: no column is determined by other columns, so the only key is all three columns together, and the table is in BCNF. And still it misbehaves.

**Guess first.** Dr Okafor learns French. How many rows must reception insert? One is tempting:

```text
$ python demo_l05.py mvd
insert into doc_lang_site values ('Okafor', 'French', 'Harbour');
INSERT 0 1
 doctor |  lang  | missing_site 
--------+--------+--------------
 Okafor | French | Hill
```

**What happened?** The table now says that French is spoken at Harbour but **not** at Hill. The correct insert is **two** rows, the same fact once per site, and again everybody must remember to do it.

**The name.** The cause is a **multivalued dependency** (MVD), written doctor ↠ lang: for a given doctor, the set of languages does not depend on the other columns, so every language must appear with every site. Formally, X ↠ Y holds when for any rows t₁ and t₂ that agree on X there is a row t₃ with t₃[X] = t₁[X], t₃[Y] = t₁[Y] and t₃[everything else] = t₂[everything else]: all combinations are present.

**The cure and the theorem.** *R splits losslessly into X ∪ Y and X ∪ (everything else) exactly when X ↠ Y holds* (Fagin's theorem; every ordinary rule X → Y is an MVD, but not the other way round). **Fourth normal form (4NF)** repeats the BCNF rule for MVDs: in every non-trivial MVD X ↠ Y, X must be a superkey. The cure is the split that the MVD licenses, one table per independent fact:

```text
$ python demo_l05.py mvd
create table doc_lang as select distinct doctor, lang from doc_lang_site;
SELECT 3
create table doc_site as select distinct doctor, site from doc_lang_site;
SELECT 2
 rows_before | lang_rows | site_rows 
-------------+-----------+-----------
           5 |         3 |         2
```

| | doc_lang (facts about languages) | doc_site (facts about sites) |
| --- | --- | --- |
| rows | 3 | 2 |

Each fact is stored once: three language facts and two site facts, where the one table needed six rows if every combination were present (the join of the two small tables has 6 rows). With 10 languages and 5 sites, 15 facts against 50 rows.

**The check.** With the French row removed, the original equals the join of its projections, in both directions: nothing in the join is missing from the table, and nothing in the table is missing from the join (`in_join_not_in_table` 0, `in_table_not_in_join` 0 in the demo). As in section 4, an instance can only *refute* an MVD, not prove it.

## 28. Denormalisation is a measurement, not a sin

**The situation.** Every team asks: "Reports are slow; may we copy the doctor's name into the appointment table?" Copying a column back from a table you split off is **denormalisation**. It trades the cost of reads (a join) against the cost of writes (the copies must be kept equal) and of space (wider rows, fewer per page). A trade can be measured.

**Before.** Two designs of 200,000 appointments for 200 doctors: a narrow `appt` with a foreign key, and a wide `appt_d` with the doctor's name and specialty copied into every row. The unit is the 8 KiB **page** that a query touches (`Shared Hit Blocks` plus `Shared Read Blocks` in `EXPLAIN (ANALYZE, BUFFERS)`; never seconds) (`python demo_l05.py denorm`):

| table | pages | rows |
| --- | --- | --- |
| appt (narrow) | 2470 | 200000 |
| appt_d (wide) | 2816 | 200000 |
| doctor | 2 | 200 |

**Do it: four measurements.**

```text
$ python demo_l05.py denorm
one patient's appointments with doctor name, normalised    pages touched     14   rows 10
one patient's appointments with doctor name, denormalised  pages touched     12   rows 10
appointments per specialty, normalised                     pages touched    182   rows 5
appointments per specialty, denormalised                   pages touched   2816   rows 5
appointments of one day, narrow table                      pages touched   2470   rows 1
appointments of one day, wide table                        pages touched   2816   rows 1
```

| Question | Normalised | Denormalised | Who wins |
| --- | --- | --- | --- |
| one patient's appointments with the doctor's name | 14 pages | 12 pages | denormalised, by 2 |
| appointments per specialty (a report) | 182 pages | 2816 pages | normalised, about 15 times |
| one day of appointments, no index | 2470 pages | 2816 pages | normalised, 14 percent |

**Why the surprise in the report?** The normalised plan used an index-only scan of the narrow index on `doctor_id` and never read the table, because the report needs only `doctor_id`. The wide table has the column it needs in its wide rows and must read all of them.

**The write.** "Dr 7 changes specialty":

```text
$ python demo_l05.py denorm
 rows_to_rewrite | heap_pages_to_rewrite 
-----------------+-----------------------
            1000 |                  1000
               1 |                     1
```

| Change | Normalised | Denormalised |
| --- | --- | --- |
| Dr 7 changes specialty | 1 row on 1 page | 1,000 rows on 1,000 pages, each a new row version |

**What was decided?** The copy won two pages on one query and lost on the other three measurements. It could win if the join were to a *large* table and the lookup the only workload. The method is the lesson: measure pages for both designs on the queries your workload runs, count the rows written by each update of a copied fact, and decide on the numbers. If you keep the copy, **say where the truth lives**, enforce equality (a trigger, a composite foreign key as in section 25, or a refreshed materialised view, L06), and write the decision down.

**In short:** denormalise only after measuring both reads and writes, and keep the normalised table as the source of truth.

## 29. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| One patient, two addresses | A fact stored once per appointment; `patient_id -> email` enforced by no key | `group by patient_id having count(distinct email) > 1` | A table whose key is the rule's left side |
| A "verified" dependency breaks next month | Tested on current rows, which can only refute | Ask the domain expert | Enforce it with a key, composite foreign key or trigger |
| A split accepted both inserts and the join is wrong | A rule spans two parts | `preserve_trace` (section 21), the postcode demo | Keep a 3NF table plus a composite foreign key, or a trigger |
| A split makes reports return extra rows | The shared columns are a key of neither part | The chase, or compare row counts of the join and the original | Split on a violating rule, so that its left side is shared |
| One new fact needs several rows | A multivalued dependency | The row count equals a product | One table per independent fact (4NF) |
| A denormalised copy drifts | Updated in one place only | `select ... where copy <> original` after a join | A trigger or constraint, or drop the copy |
| A list of values in one cell | 1NF broken by accident | `where col like '%,%'` | One row per value |

## 30. The lecture on one page

- **The rule.** A functional dependency X → Y says: any two rows that agree on X agree on Y. Rows can refute it, never prove it. A key is the dependency whose right side is everything. Normalising means turning every rule into a key.
- **The tools.** Three axioms derive all consequences. The closure is the growing list of what X determines, with a two-row table as proof that nothing is missing. Keys are the minimal sets whose closure is everything. The minimal cover is the shortest list of rules, found in the order split, shorten, drop.
- **The forms.** 1NF: one value per cell. 2NF: no rule from part of a key. 3NF: no rule from a non-key, unless its right side is prime. BCNF: no rule from a non-key at all. 4NF: the same for independent lists.
- **The safe split.** Lossless: the shared columns determine one of the parts, or the chase ends with an all-known row. Preserving: every rule is visible inside one part. The flat table's split was lossless and lost RST → A.
- **The algorithms.** BCNF splitting is lossless and may lose a rule (the postcode). 3NF synthesis is lossless and preserving and may keep a little redundancy.
- **The price.** Splitting costs a join. Measure pages and rows written before undoing it.

**Can you explain it?** Close the page and tell somebody, or the wall: what does "X determines Y" mean in terms of two rows? Why can a query never prove it? Why does joining the parts of a split back give invented rows, and what do you check first? Take a table of your own with a repeated fact, find the rule, and say which form it breaks. If you get stuck on one, go back to that section. If not, do [Lab 3](../labs/LAB3_Design_And_Normalisation.md).

**Next:** [L06](L06_Integrity_Views_Triggers_And_Application_Access.md) turns the rules that keys could not carry into constraints, views, triggers and privileges, and shows what a program that checks a rule itself can still get wrong.

## Common misconceptions

A few rows can disprove a proposed dependency. They cannot establish that future rows will obey it. Read the business rule before accepting the dependency.

## Key terms

A determinant is the left-hand side of a dependency. Closure is every attribute you can derive from a set. A prime attribute belongs to at least one candidate key.

## Self-test

Predict the result before opening the answers.

1. With A ? B and B ? C, what is A? over A, B, C?
2. If the same A occurs with two different B values, does A ? B hold?
3. What makes a superkey a candidate key?
4. R(A,B,C) splits into AB and BC. What condition on B makes the split lossless?
5. How can a split be lossless and still lose a dependency?
6. A non-superkey determines a prime attribute. Does that fact alone violate 3NF?

<details><summary>Worked answers</summary>

1. A, B and C.
2. No. This pair refutes it.
3. No proper subset of it is a superkey.
4. B must determine either AB or BC under the dependencies.
5. The join can reconstruct the rows while checking a rule requires information from multiple fragments.
6. No. 3NF allows that dependency when the dependent attribute is prime. BCNF still requires a superkey determinant for a nontrivial dependency.

</details>

## Reading

- DSC Ch 7 *Relational Database Design*.
- Watt Ch 11 *Functional Dependencies*; Ch 12 *Normalization*.
- PG Ch 14 *Performance Tips* (for `EXPLAIN` and `BUFFERS`).
- Practice material in this repository: [BCNF in the 08_SQL normalisation chapter](../../../../08_SQL/10_Normalization.md#bcnf-boyce-codd-normal-form); its example is the postcode case of section 25 in other words, and the chapter now carries a caveat about the dependency its split loses.
