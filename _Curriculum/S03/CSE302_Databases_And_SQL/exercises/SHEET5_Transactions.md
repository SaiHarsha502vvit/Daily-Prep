> **Navigation**: [← B3-DB syllabus](../README.md) · Weeks 11–12 · Lectures: [L11](../lectures/L11_Transactions_Serialisability_And_Locking.md), [L12](../lectures/L12_Snapshots_Isolation_Levels_And_Vacuum.md) · Lab: [Lab 7](../labs/LAB7_Transactions.md)

# Exercise Sheet 5 — Transactions

**How to use this sheet.** Work on paper first; a wrong answer you reasoned out yourself teaches more than a right one you read. All exercises test outcome 9 of the [syllabus](../README.md) (reasoning about concurrent transactions). ★ is a warm-up, ★★ the core, ★★★ the level of the exam. The solutions are in the collapsed blocks, and the grading notes say what earns full, partial and no credit. Every computed or observed answer is reproduced by [`sheet5_check.py`](../labs/lab7/sheet5_check.py) (`python sheet5_check.py`, in `labs/lab7/`).

---

### Exercise 1 ★ — Two schedules that look alike (L11 §7)

Draw the conflict graph of each schedule. If it is serialisable, give **all** serial orders that fit.

(a) `r1(A) r2(B) w1(A) r3(A) w2(B) r3(B) w3(C) r1(C)`
(b) `r1(A) r2(B) w1(A) r3(A) w2(B) r3(B) r1(C) w3(C)`

<details><summary>Solution</summary>

The two differ only in the last two steps. On A: w1 before r3 gives 1 → 3. On B: w2 before r3 gives 2 → 3. Now C:

(a) w3(C) comes before r1(C): 3 → 1. Together with 1 → 3 this is a cycle. **Not conflict-serialisable.**

(b) r1(C) comes before w3(C): 1 → 3, which we already have. No cycle. Transactions 1 and 2 have no arrow between them, so both **1, 2, 3** and **2, 1, 3** fit.

It is worth pausing here: T1 in (a) is almost finished when it trips over C. A transaction is never "safe" before its last step.

</details>

**Grading.** Full: both graphs, the cycle named in (a), both orders in (b). Partial: only one order in (b). None: arrows drawn between two reads.

---

### Exercise 2 ★ — How many survive? (L11 §5–7)

T1 is `r1(A) w1(A)`; T2 is `r2(A) w2(A) w2(B)`. How many interleavings exist? Which of them are conflict-serialisable?

<details><summary>Solution</summary>

Choose the places of T1's two steps among five: C(5, 2) = **10**.

All conflicts are on A. To avoid a cycle, T1's read *and* write of A must both come before both of T2's steps on A, or both after. `w2(B)` conflicts with nothing and may stand anywhere its order inside T2 allows. If T1 is first: r1 w1 r2 w2(A) w2(B), one schedule. If T1 comes after T2's work on A: r2 w2(A) first, then T1's two steps and w2(B) in any order that keeps r1 before w1, which gives three. In total **4**:

- `r1(A) w1(A) r2(A) w2(A) w2(B)`
- `r2(A) w2(A) w2(B) r1(A) w1(A)`
- `r2(A) w2(A) r1(A) w2(B) w1(A)`
- `r2(A) w2(A) r1(A) w1(A) w2(B)`

</details>

**Grading.** Full: 10, and the four schedules with the argument about A. Partial: only the two serial ones. None: enumeration without a criterion.

---

### Exercise 3 ★ — Which rule is followed? (L11 §10–12)

For each transaction, say whether it follows two-phase locking, strict two-phase locking, or neither. `X(A)` locks A exclusively, `U(A)` unlocks it, `c` is commit.

(a) `X(A) w(A) X(B) w(B) c U(A) U(B)`
(b) `X(A) w(A) U(A) X(B) w(B) U(B) c`
(c) `X(A) w(A) X(B) U(A) w(B) c U(B)`

Which of them may lead to a cascading abort, and how?

<details><summary>Solution</summary>

(a) **Strict 2PL** (and therefore 2PL): nothing is released before the commit.
(b) **Neither**: after `U(A)` it takes a new lock, `X(B)`.
(c) **2PL, not strict**: `X(B)` is the last lock and comes before the first unlock, so there is a lock point. But A is released before the commit.

(b) and (c) may cascade. Another transaction can read A after `U(A)` and before the commit; if ours then rolls back, the other has read a value that never existed and must be rolled back too.

</details>

**Grading.** Full: all three with the reason (a new lock after an unlock; release before commit) and the cascade. Partial: (c) called "neither". None: "(b) is fine, because every item is locked while it is used".

---

### Exercise 4 ★★ — Play the server (L12 §4–5)

A snapshot says: lowest running transaction 101, next number 106, running {101, 104}. Now, some time later, these are the fates: 95 committed, 97 aborted, 101 committed, 103 committed, 104 aborted, 105 committed, 107 committed. For each version (creator, ender), decide whether it is visible:

(1) (95, –) (2) (95, 101) (3) (97, –) (4) (95, 103) (5) (103, 104) (6) (101, –) (7) (95, 97) (8) (107, –)

<details><summary>Solution</summary>

Ask one question for each number: *was it finished and committed in the photo?* In the photo: 95 yes; 97 no (aborted); 101 no (still running then); 103 yes; 104 no; 107 no (not started).

| Version | Created in the photo? | Ended in the photo? | Visible? | In words |
| --- | --- | --- | --- | --- |
| 1 (95, –) | yes | no | **yes** | an ordinary, living row |
| 2 (95, 101) | yes | no | **yes** | deleted or replaced, but only after the photo |
| 3 (97, –) | no | no | **no** | its creator was rolled back |
| 4 (95, 103) | yes | yes | **no** | gone before the photo |
| 5 (103, 104) | yes | no | **yes** | the one who wanted to end it was rolled back |
| 6 (101, –) | no | no | **no** | committed, but too late for this photo |
| 7 (95, 97) | yes | no | **yes** | the end was rolled back |
| 8 (107, –) | no | no | **no** | from the future |

</details>

**Grading.** Full: all eight. Partial: 2 and 6 wrong, which means the status *now* was used instead of the photo (one mistake, counted once). None: guessing from "committed".

---

### Exercise 5 ★★ — One script, two levels (L12 §7–8)

Table `item` holds (1, stock 5) and (2, stock 0). Session A runs a transaction; between its statements, B runs one statement that commits at once:

```text
A: begin                       (level: see below)
A: S1 = select sum(stock) from item
B: update item set stock = stock + 10 where id = 2
A: S2 = select sum(stock) from item
A: update item set stock = stock + 1 where id = 2
A: S3 = select stock from item where id = 2
A: commit
```

Give S1, S2, S3 and the final stock of item 2 at READ COMMITTED and at REPEATABLE READ.

<details><summary>Solution</summary>

| Level | S1 | S2 | S3 | Final stock of item 2 |
| --- | --- | --- | --- | --- |
| READ COMMITTED | 5 | 15 | 11 | 11 |
| REPEATABLE READ | 5 | 5 | the `UPDATE` fails with `40001` | 10 |

At READ COMMITTED every statement gets a new photo, so S2 already contains B's 10, and the update computes 10 + 1. At REPEATABLE READ the photo is from S1 and stays. The update meets a row that was changed after the photo, and first updater wins: error. A has to roll back, so only B's change remains.

Tempting and wrong for REPEATABLE READ is S3 = 1 ("it sees stock 0 and adds 1"). That would erase B's delivery of 10 items, a lost update, and preventing that is the purpose of the error.

</details>

**Grading.** Full: both rows with the reason for the error. Partial: right numbers without the error. None: S3 = 1.

---

### Exercise 6 ★★ — Three in a circle (L11 §14–15)

Sessions 1, 2, 3 first update row 1, 2, 3 respectively, each in its own transaction. Then session 1 wants row 2, session 2 wants row 3, session 3 wants row 1. (a) Draw the wait-for graph after each request. (b) How many transactions does PostgreSQL have to end? What happens to the other two? (c) Each update adds 1. What is the sum over all three rows at the end, if nobody retries? (d) Change the programs so that this cannot happen, and say why.

<details><summary>Solution</summary>

(a) After the first request: 1 → 2. After the second: 1 → 2 → 3, a chain, no problem. After the third: 3 → 1 closes the circle.

(b) **One** is enough; a circle with one link removed is a chain. Say 3 is ended with `40P01`. Its lock on row 3 disappears, so 2 gets it, finishes, and then 1 gets row 2 and finishes.

(c) Two transactions succeed with two updates each: **4**.

(d) Lock in ascending order of the row number: session 3 would take row 1 first, then row 3. Whoever waits for row k holds only rows below k, so along the arrows the numbers grow and can never return to the start.

</details>

**Grading.** Full: all four, with "one victim is enough" justified. Partial: (b) says two. None: "the server ends all of them".

---

### Exercise 7 ★★ — What is the name of the disease? (L11, L12)

Name the anomaly in each report, say whether REPEATABLE READ in PostgreSQL would have prevented it, and give the simplest good repair.

(a) A web shop shows "12 in stock". Two orders of 10 and 5 are confirmed. The stock afterwards is 7.
(b) A nightly export writes the list of invoices, then their total. The total contains an invoice that is not on the list.
(c) Two administrators exist; each removes the admin right of the other in the same second. The system checks "at least one admin must remain" before each removal.
(d) A user name must be unique. The program checks that it does not exist, then inserts. Now `anna` exists twice.

<details><summary>Solution</summary>

(a) **Lost update.** Both read 12; one wrote 2, the other 7, and the last write won. REPEATABLE READ: the second one gets `40001`, so yes, with a retry. Simplest: `update … set stock = stock - 5 where id = … and stock >= 5`, and check how many rows were changed.

(b) **Two statements, two photos** (a phantom between them). REPEATABLE READ prevents it. That is also the simplest repair.

(c) **Write skew.** Each reads both rows and writes the other's. REPEATABLE READ does **not** prevent it. Lock all admin rows with `FOR UPDATE` before counting, or use SERIALIZABLE.

(d) A decision based on **a row that does not exist**, again write skew in form. REPEATABLE READ does not help. Simplest and strongest: a `UNIQUE` constraint; treat error `23505` as "name taken".

</details>

**Grading.** Full: four names, four verdicts, four repairs. Partial: (c) or (d) "solved" by REPEATABLE READ. None: "use transactions" as the only repair.

---

### Exercise 8 ★★★ — The meeting room (L12 §10–12)

Table `booking(room, during)` contains room 1 from 8 to 10. At the same time A books room 1 from 10 to 12 and B from 11 to 13. Each first counts the overlapping bookings and inserts only if there are none.

(a) Predict the outcome at REPEATABLE READ and at SERIALIZABLE.
(b) Would `SELECT … FOR UPDATE` on the overlapping bookings help?
(c) Write a constraint that makes the overlap impossible, and predict what B experiences with it, even at READ COMMITTED.
(d) Which of the three would you use in production? Give one argument for it and one against it.

<details><summary>Solution</summary>

(a) Both count 0 in both cases. REPEATABLE READ: both succeed, and **one overlapping pair is stored**. SERIALIZABLE: one succeeds, the other gets `40001`; nothing overlaps. (In a retry, B counts 1 and politely reports "room taken".)

(b) No. There are no overlapping rows, so there is nothing to lock.

(c) `exclude using gist (room with =, during with &&)` (the equality on an integer needs the extension `btree_gist`). B's insert **waits** until A has finished. If A commits, B gets `23P01`; if A rolls back, B's insert succeeds. The constraint looks at other transactions' *unfinished* rows, something a query can never do.

(d) The constraint. For: it holds for every program, also one written next year, at every isolation level, and no transaction is cancelled without reason. Against: it needs a rule that can be expressed this way; "at most three bookings per person and week" cannot. Then SERIALIZABLE or locking a parent row is the tool.

</details>

**Grading.** Full: (a) with the stored overlap, (b) with the reason, (c) with the waiting, (d) with both sides. Partial: (c) without saying that B waits. None: (b) answered "yes".

---

### Exercise 9 ★★★ — Commit order is serial order (L11 §12)

Prove: if all transactions follow **strict** two-phase locking (all locks, shared ones too, are kept until after the commit), then the order in which they commit is a serial order that fits the schedule. Then explain with one example why this is false for plain 2PL.

<details><summary>Solution</summary>

*Proof.* Take any arrow Tᵢ → Tⱼ of the conflict graph. Tᵢ used some item first, Tⱼ later, and their locks on it conflict. Tⱼ could get its lock only after Tᵢ had released its own, and Tᵢ releases only after its commit. So commit(Tᵢ) < lock by Tⱼ < commit(Tⱼ). Every arrow points from an earlier commit to a later one; hence the commit order respects all arrows and is a serial order that fits. ∎

*Plain 2PL.* T1 locks A, writes A, and, needing nothing more, releases A. T2 locks A, writes it, commits. T1 commits afterwards. The arrow is T1 → T2, so the only serial order is T1, T2; the commit order is T2, T1.

Why it matters: with the strict form, what the users see happening ("my payment went through before yours") agrees with the order the database can defend.

</details>

**Grading.** Full: the chain of inequalities and a correct counterexample. Partial: the proof without saying where strictness is used. None: an example in place of the proof.

---

### Exercise 10 ★★★ — The table that ate the disk (L12 §14–15)

A table has 2,000,000 rows, 80 per page. Each second, 400 rows are updated; assume that every update writes a new version onto a page and no old space is reused. At 9:00 somebody opens a transaction at REPEATABLE READ, runs one query, and goes into a meeting until 12:00.

(a) How large is the table at 9:00, and how much is added by 12:00? By what factor does a full scan become more expensive?
(b) Autovacuum ran many times that morning. Why did it not help?
(c) At 12:00 the transaction ends. Will the file shrink by itself? Will it keep growing?
(d) Name two settings or habits that prevent a repetition.

<details><summary>Solution</summary>

(a) 2,000,000 / 80 = 25,000 pages, 195 MB. Three hours are 10,800 seconds, so 4,320,000 dead versions, **54,000 more pages, 422 MB**. A full scan reads (25,000 + 54,000) / 25,000 ≈ **3.2 times** as many pages, and the answer has the same 2,000,000 rows.

(b) Vacuum may remove a version only if no open photo can still see it. The photo of 9:00 can see every version that was alive at 9:00, and PostgreSQL keeps everything that ended after the oldest photo. The person in the meeting will never look at this table again, but the server cannot know that.

(c) It will not shrink: vacuum makes the space reusable inside the file and cuts off only empty pages at the very end. It will not grow either for a long while: new versions now go into the freed space.

(d) `idle_in_transaction_session_timeout`, which ends such sessions; monitoring the age of the oldest transaction (the `backend_xmin` query); running reports on a replica; client tools that do not open a transaction without being asked.

</details>

**Grading.** Full: the numbers (a rounding error is fine), the reason in (b), both halves of (c), two items in (d). Partial: (c) says the file shrinks. None: "autovacuum was switched off", which contradicts the text.
