> **Navigation**: [← B3-DB syllabus](../README.md) · Week 11 · Lab: [Lab 7](../labs/LAB7_Transactions.md) · Exercises: [Sheet 5](../exercises/SHEET5_Transactions.md)

# L11 — Transactions I: Serialisability and Locking

| | |
| --- | --- |
| **Learning outcomes** | After this lecture you can (1) reproduce a lost update between two live sessions and repair it in two ways; (2) list the interleavings of two small transactions and decide which of them are correct; (3) build a conflict graph and prove that an acyclic one means "equivalent to a serial run"; (4) prove that two-phase locking allows only such runs, and say what its strict form adds; (5) read who waits for whom in a running PostgreSQL server; (6) explain a deadlock and design code that cannot have one; (7) explain why locking the rows you see does not protect you from rows you do not see. |
| **Prerequisites** | L02 (SQL), L06 (constraints); B2-ADS L11 (cycles in graphs, topological order); B3-OS L04–L05 (locks, deadlock) is helpful but not required |
| **Reading** | DSC Ch 17 *Transactions*, Ch 18 *Concurrency Control* |
| **Time** | 2 hours lecture, 4 hours reading |
| **Verified on** | PostgreSQL 17.4 on Windows 11, Python 3.13. Every output below is printed by [`../labs/lab7/demo_l11.py`](../labs/lab7/demo_l11.py): run `python demo_l11.py <command>` with the command named above the output. |

---

## 1. Two withdrawals, and 100 goes missing

Asha has 1,000 in her account. At the same moment two things happen: she takes 100 out of a cash machine, and a shop charges her card 200. Each of the two programs does something perfectly reasonable: read the balance, subtract, write the new balance back.

Before you read on, take a guess. Both programs are correct on their own, and the database is a serious one. What balance is left?

Most people say 700, because the database will surely "sort it out". Here is what really happens with two live connections:

```text
$ python demo_l11.py lost
Asha has 1000. Session A withdraws 100, session B withdraws 200, both by read, compute, write:
  A  begin; select balance                                         -> 1000
  B  begin; select balance                                         -> 1000
  A  update set balance = 900; commit
  B  update set balance = 800; commit
final balance 800, but 300 was paid out: it should be 700
```

Follow B's eyes for a moment. B read 1,000, and from then on B believed in 1,000. While B was computing, the world changed, and nobody told B. Its write of 800 quietly erased A's withdrawal. This is called a **lost update**. No error appeared, no constraint was violated, and the books of the bank are wrong by 100.

Notice that both sessions did use `begin` and `commit`. So here is the first honest lesson of this lecture: *putting statements into a transaction does not, by itself, protect you from other transactions.* (It protects you from half-finished work; more about that in a moment.)

What did we actually want? We wanted the result to be **as if** one withdrawal had happened completely before the other. Either order would do: 1,000 → 900 → 700, or 1,000 → 800 → 700. This modest wish, *as if one after the other*, is the idea the whole lecture is built on.

## 2. What a transaction promises

A **transaction** is a group of statements that belong together. Moving money is the standard example: take 100 from one account, add 100 to another. If only the first half happens, money disappears. You mark the group with `BEGIN` and end it with `COMMIT` ("keep it all") or `ROLLBACK` ("forget it all"). Databases promise four things about it, remembered by the letters **ACID**:

| Letter | In everyday words | Who keeps the promise |
| --- | --- | --- |
| **A**tomicity | All of it happens or none of it | The recovery system (L13) |
| **C**onsistency | If you found the data in order, you leave it in order | You, with correct code, and the constraints of L06 |
| **I**solation | You do not get confused by others working at the same time | Concurrency control: this lecture and L12 |
| **D**urability | Once it says "committed", a crash cannot undo it | The write-ahead log (L13) |

The *I* is the slippery one. "Not confused by others" is a feeling, not a definition. If you want to prove that a database gives it to you, you first need to say precisely what it means. Let us do that with a case small enough to check every possibility.

## 3. Seventy ways for two transactions to meet

Take two transactions on two accounts, A and B, with 1,000 each:

- **T1** moves 100 from A to B: read A, write A, read B, write B.
- **T2** adds 10 percent interest to both: read A, write A, read B, write B.

Run one after the other, they give one of two results, and both are fine. If T1 goes first, we end with (990, 1210); if T2 goes first, with (1000, 1200). The details differ by who got the interest on the moved 100, but the total is 2,200 in both cases, which is what 10 percent on 2,000 should give.

Now let them overlap. Each transaction keeps its own four steps in order, but the two lists can be shuffled into each other in C(8, 4) = 70 ways. How many of the 70 do you expect to end in one of the two good results? Half of them, perhaps?

```text
$ python demo_l11.py interleave
T1: move 100 from A to B.  T2: add 10 percent to A and to B.  Start: A = 1000, B = 1000
T1 then T2: A, B = (990, 1210)   sum 2200
T2 then T1: A, B = (1000, 1200)   sum 2200
70 interleavings; 12 end like one of the two serial runs, 58 do not
  A, B = (1100, 1100)  sum 2200  12 interleavings  e.g. r1(A) r2(A) w1(A) r1(B) w2(A) r2(B) w1(B) w2(B)
  A, B = (900, 1100)   sum 2000  12 interleavings  e.g. r1(A) r2(A) w2(A) w1(A) r1(B) r2(B) w1(B) w2(B)
  ...
```

Twelve out of seventy. Left to chance, this pair of harmless transactions goes wrong most of the time.

A word on the notation, because we will use it from here on: `r1(A)` means "transaction 1 reads item A", `w2(B)` means "transaction 2 writes item B". A list of such steps is called a **schedule**. A schedule that runs the transactions one after the other, with no overlap, is **serial**. And now we can write down our modest wish from section 1 as a definition:

> A schedule is **serialisable** if its effect is the same as that of *some* serial schedule of the same transactions.

Look again at the first wrong result, (1100, 1100). Its sum is 2,200, so a nightly check of "does the total add up?" would find nothing. Yet the transfer never happened: the interest overwrote it on both sides. **In short:** checking totals cannot replace preventing bad schedules.

## 4. Finding the bad ones without running them

Running all interleavings worked for two tiny transactions. For real ones it is hopeless, and a database cannot try a schedule and take it back. We need a test that looks only at the *shape* of a schedule.

Here is the question to ask: **when does the order of two steps matter?** Put two neighbouring steps of different transactions side by side and imagine swapping them.

- Two reads of the same item: swap them, nobody notices.
- Steps on different items: swap them, nobody notices.
- A read and a write of the same item: the read now sees a different value. It matters.
- Two writes of the same item: a different value survives. It matters.

So two steps **conflict** if they belong to different transactions, touch the same item, and at least one is a write. Every conflict fixes an order: if T1's step comes first, then T1 must come before T2 in any serial schedule that should have the same effect.

Collect these obligations in a picture: one node per transaction, and an arrow T1 → T2 whenever some step of T1 comes before a conflicting step of T2. This is the **conflict graph** (also called precedence graph). Two schedules as examples:

```text
$ python demo_l11.py conflicts
S1: r1(A) w1(A) r2(A) w2(A) r1(B) w1(B) r2(B) w2(B)
    edges ['T1->T2']  acyclic: True  result (990, 1210)
S2: r1(A) w1(A) r2(A) w2(A) r2(B) w2(B) r1(B) w1(B)
    edges ['T1->T2', 'T2->T1']  acyclic: False  result (990, 1200)
of 70 interleavings 12 have an acyclic conflict graph; all of those end like a serial run: True
```

```mermaid
flowchart LR
    subgraph S1["S1: overlapping, but fine"]
        a1(("T1")) -->|"A, then B"| a2(("T2"))
    end
    subgraph S2["S2: overlapping, and wrong"]
        b1(("T1")) -->|"on A, T1 came first"| b2(("T2"))
        b2 -->|"on B, T2 came first"| b1
    end
```

**How to read this diagram.** Each circle is a transaction, and an arrow means "must come before". In S1 the two transactions overlap in time, but T1 is ahead of T2 on both accounts, so all obligations point the same way and the serial order T1, T2 satisfies them. In S2, T1 was first on account A, but T2 was first on account B. No serial order can have T1 before T2 *and* T2 before T1. The thing to notice is that the trouble is not overlapping; it is overlapping **in two different directions**.

**Theorem.** If the conflict graph of a schedule has no cycle, the schedule is serialisable.

*Proof, in steps you can follow with your finger on S1.* A graph without cycles has a node with no incoming arrow (B2-ADS L11 proved this; it is the first step of every topological sort). Call that transaction T. No step of T comes after a conflicting step of another transaction. So take T's first step and swap it to the left, past one neighbour at a time, until it is at the very front. Each swap passes a step that does not conflict with it, so no swap changes what anybody reads or what is finally stored. Do the same with T's second step, and so on. Now all of T runs first, in one piece, and the effect is unchanged. Remove T and repeat with the remaining transactions; their graph still has no cycle. At the end the schedule is serial, and the effect never changed. ∎

Schedules that pass this test are called **conflict-serialisable**. The test is fast: one look at each pair of conflicting steps, and one search for a cycle.

Is the converse true? Must every schedule with a cycle be wrong? For our two transactions it happened to match exactly, 12 and 12. In general, no:

```text
$ python demo_l11.py blind
r1(Q) w2(Q) w1(Q) w3(Q)
edges ['T1->T2', 'T1->T3', 'T2->T1', 'T2->T3']  acyclic: False
but T1 reads the initial Q and T3 writes last, exactly as in the serial order T1, T2, T3
```

T2 writes Q without ever reading it, and T3 overwrites everything anyway, so nobody can tell that T1 and T2 were tangled. Databases reject such schedules all the same. The exact test for "same effect" (called view serialisability) is NP-complete, which is far too expensive to run on every statement, so practice accepts a few false alarms in exchange for a cheap, safe rule. **In short:** no cycle means certainly fine; a cycle means "I cannot promise it, so I will not allow it".

🔬 **Section Challenge — Schedules**

**Challenge 1 (Decide):** Draw the conflict graph of `r1(X) r2(Y) w2(X) r3(X) w1(Y) w3(Z)`. Is the schedule serialisable? If yes, give a serial order.

<details><summary>Answer</summary>

Go item by item. On X: r1 before w2 gives T1 → T2; w2 before r3 gives T2 → T3; r1 and r3 are both reads, so no arrow. On Y: r2 before w1 gives T2 → T1. On Z only T3 works. The arrows T1 → T2 and T2 → T1 form a cycle, so the schedule is **not** conflict-serialisable. The tempting mistake is to stop after item X, where everything looks ordered.

</details>

**Challenge 2 (Explain):** A colleague proposes: "We check every night that the sum of all balances is right. If it is, our transactions were isolated well enough." Use one line of the interleaving output to answer kindly but clearly.

<details><summary>Answer</summary>

Twelve of the 70 interleavings end with (1100, 1100). The sum is 2,200, exactly right, but the transfer of 100 is lost: the interest transaction overwrote it on both accounts. The sum is one property of a correct result, not a proof of it. Asha would notice; the nightly check would not.

</details>

## 5. Locks: polite waiting

Now we know what we want: schedules without cycles. How does the database get them, when it sees one step at a time and cannot look into the future?

Think of a fitting room in a shop. While somebody is inside, the door is locked and others wait. A database does the same with rows. Before a transaction writes a row, it takes an **exclusive** lock (X): nobody else may write it, or read it with a lock. Before it reads, it takes a **shared** lock (S): many readers may share the row, but no writer may enter. The rule "S goes with S, everything else waits" is exactly the conflict rule of section 4.

So far so good. Now the question where almost everyone goes wrong the first time: **when may I unlock?** The natural answer is "as soon as I am done with the row; why keep others waiting?". Let us test three answers on our 70 interleavings. Which of them could still happen under each rule?

```text
$ python demo_l11.py twopl
which of the 70 interleavings can happen under each locking rule:
  lock each operation, unlock after it       70 allowed, 58 of them with a wrong result
  lock each item, unlock after its last use  14 allowed,  2 of them with a wrong result
      wrong: r1(A) w1(A) r2(A) w2(A) r2(B) w2(B) r1(B) w1(B)
  two-phase locking                          12 allowed,  0 of them with a wrong result
  strict two-phase locking                    2 allowed,  0 of them with a wrong result
allowed by two-phase but not by strict locking, for example:
      r1(A) w1(A) r1(B) r2(A) w1(B) w2(A) r2(B) w2(B)
```

Go through it slowly, because each line teaches something.

**Line 1.** Locking each single read and each single write protects nothing at all. All 70 still happen. The lost update of section 1 lives in the gap between the read and the write.

**Line 2.** Lock an item, do everything you need with it, unlock it. This is the tidy, natural rule, and it is *almost* right: only 2 bad schedules are left. Look at the one printed. It is S2 from section 4! T1 finished with A and let go; T2 took A, then also rushed ahead to B; T1 came to B second. Each account was handled cleanly. The *pair* was not.

**Line 3.** The repair is one sentence:

> **Two-phase locking (2PL):** once a transaction has released any lock, it may not take a new one.

So every transaction has a growing phase, in which it only collects locks, then a shrinking phase, in which it only gives them back. There is a moment in between at which it holds everything it will ever need: its **lock point**. The two bad schedules are gone, and only those two.

**Theorem.** If every transaction follows 2PL, every schedule that can happen is conflict-serialisable.

*Proof.* Suppose the conflict graph has an arrow T1 → T2. Then both used some item in conflicting ways, T1 first. The locks conflict, so T2 could lock the item only after T1 had released it. T1's lock point comes before its first release; T2's lock point comes at or after its last lock, so after this one. Therefore *T1's lock point is earlier than T2's*. Every arrow points from an earlier lock point to a later one. Following arrows around a cycle would bring you back to the start with a lock point earlier than itself, which is impossible. So there is no cycle, and section 4 does the rest. ∎

**In short:** the lock point is the moment a transaction "happens"; 2PL guarantees that all conflicts agree with the order of these moments.

**Line 4, strict 2PL.** Real systems are stricter still: they keep exclusive locks until commit or rollback. It looks like a waste, since only 2 of the 12 good schedules survive here. Why pay that price? Suppose T1 writes a balance, unlocks, T2 reads it and commits, and *then* T1 rolls back. T2 has already told a customer something based on a balance that never existed, and a commit cannot be taken back. Schedules that avoid this are called **recoverable**; if T2 had not committed yet, it would have to be rolled back as well, and so would anybody who read from T2: a **cascading abort**. Holding write locks to the end makes both impossible. There is also a practical reason: the database cannot know which lock is a transaction's last, because it has not seen the next statement yet. The end is the only moment it can be sure of.

```mermaid
sequenceDiagram
    participant A as "Session A"
    participant R as "Row 1 (balance 1000)"
    participant B as "Session B"
    A->>R: "select ... for update: takes the lock, reads 1000"
    B->>R: "select ... for update: asks for the lock"
    Note over B,R: "B waits. It has read nothing yet."
    A->>R: "update to 900, commit: releases the lock"
    R-->>B: "lock granted, B reads 900"
    B->>R: "update to 700, commit"
```

**How to read this diagram.** Time runs downwards. This is the withdrawal of section 1 with locks. Compare the second arrow with the old story: there, B read 1,000 at this point and carried the stale number around. Here B asks, and the answer is "wait". The thing to notice is *when* B finally learns a value: after A is completely finished. B never holds a number that can go stale.

## 6. What PostgreSQL really does

Let us repair Asha's account for real. There are two ways, and you should know both:

```text
$ python demo_l11.py fixes
fix 1, let the database do the arithmetic:
  A  update set balance = balance - 100
  B  update set balance = balance - 200                            -> waits
  A  commit
  B  continues on the new value; commit
final balance 700
fix 2, lock the row when reading it:
  A  select balance ... for update                                 -> 1000
  B  select balance ... for update                                 -> waits
  A  update set balance = 900; commit
  B  the waiting select returns                                    -> 900
  B  update set balance = 700; commit
final balance 700
```

**Fix 1** hands the whole read-compute-write to one `UPDATE`. An `UPDATE` locks the row before it computes, so there is no gap. Use this whenever the calculation fits in SQL; it is shorter and holds the lock for less time. **Fix 2** is for the case where your program has to think between reading and writing: `SELECT … FOR UPDATE` says "I am reading this because I am going to change it, so hold it for me".

Now look inside while somebody waits:

```text
$ python demo_l11.py rowlock
  A  begin; update account 1 to 900 (not committed)
  B  select balance of account 1                                   -> 1000
  B  update account 1                                              -> waits
  C  update account 2                                              -> runs
who waits for whom:
  session B waits for a transactionid lock (ShareLock) held by A
locks on the table itself that A and B hold:
  A  account    RowExclusiveLock
  B  account    RowExclusiveLock
  A  rollback
  B  its update runs on the old value                              -> 1001
```

Three things deserve your attention.

1. **B's plain `SELECT` did not wait**, although A had the row locked. It got 1,000, the last committed value. So PostgreSQL does not take shared locks for ordinary reads. How it can then still be correct, and where it is *not* unless you ask, is the subject of L12.
2. **B waits for a transaction, not for a row.** PostgreSQL stores the mark "being changed by transaction so-and-so" inside the row itself, on the page. Whoever finds such a mark waits for that transaction to end. That is why locking a million rows needs no memory for a million locks, and why there is nothing to "escalate" to a table lock when you lock many rows.
3. **Both sessions hold a lock on the whole table**, and they do not disturb each other. This mode (the name `RowExclusiveLock` is unlucky; it is a table lock) announces "I am changing some rows in here". Its purpose is to conflict with commands that need the table to hold still, such as most forms of `ALTER TABLE`. Announcing at the coarse level what you do at the fine level is an old idea called **intention locking**: it lets the server answer "is anybody writing in this table?" without looking at every row.

When an application "hangs", this is the query to run. `pg_blocking_pids` tells you who is in the way:

```sql
select pid, pg_blocking_pids(pid) as blocked_by, state, left(query, 60) as query
from pg_stat_activity where wait_event_type = 'Lock';
```

Very often the answer is a session in state `idle in transaction`: a program that did `BEGIN`, changed something, and went to call a slow web service, or to lunch.

## 7. Deadlock: after you, no, after you

Waiting politely has a classic failure. Asha sends Ben 100 while Ben sends Asha 50:

```text
$ python demo_l11.py deadlock
A moves 100 from account 1 to 2; B moves 50 from account 2 to 1:
  A  takes 100 from account 1 (locks row 1)
  B  takes 50 from account 2 (locks row 2)
  A  adds 100 to account 2                                         -> waits for B
  B  adds 50 to account 1: now each waits for the other
after deadlock_timeout (1s) the server ends 1 of the 2 transactions: 40P01 deadlock detected
the other one committed; the sum of both balances is still 2000
```

Two people meet in a narrow corridor, and each waits for the other to step back. Neither will ever move. This is a **deadlock**. Draw who waits for whom and you get a circle: A → B → A. Such a drawing is a **wait-for graph**, and "deadlock" means "it has a cycle".

```mermaid
flowchart LR
    A["Session A, holds row 1"] -->|"wants row 2"| B["Session B, holds row 2"]
    B -->|"wants row 1"| A
    D["Deadlock detector, after 1 second of waiting"] -.->|"finds the cycle, ends one of the two"| B
```

**How to read this diagram.** A solid arrow means "waits for". Follow the arrows from A and you come back to A, so nobody in the circle can ever continue. PostgreSQL does not check for circles on every wait, because most waits end by themselves quickly. Only a session that has waited longer than `deadlock_timeout` (one second by default) starts looking for a cycle that includes itself, and if it finds one, it is ended with the error `40P01`. The thing to notice: the server chose a victim, rolled it back completely, and the total of both accounts is still 2,000. A deadlock is annoying, but it does not damage data.

Is 2PL to blame? Yes, in a sense: it makes transactions hold locks while asking for more, and that is the raw material of deadlocks. There are two things you should do about it.

**First, make the circle impossible.** Let every transaction take its locks in the same agreed order, for instance smaller account number first:

```text
$ python demo_l11.py order
the same two transfers, both touching the smaller id first:
  A  account 1
  B  account 1                                                     -> waits for A, holding nothing A needs
  A  account 2; commit
  B  continues; account 2; commit
balances 950 and 1050, no deadlock
```

Why does this always work? If everybody climbs the numbers upwards, then a transaction that waits for lock number k holds only locks smaller than k, and whoever holds k waits, if at all, for something larger. Follow the arrows and the numbers only grow. A circle would have to come back down. ∎

**Second, be ready anyway.** You will not control every lock: foreign keys, unique indexes and other people's code take locks too. So treat `40P01` as a normal answer that means "please try again": roll back, wait a small random time, and run the *whole* transaction again from its first read. The whole one, because the values you read before are stale now.

🔬 **Section Challenge — Locks**

**Challenge 3 (Find the flaw):** To be nice to others, a programmer writes: lock account 1, take the money, commit; lock account 2, add the money, commit. "No deadlock possible, since I never hold two locks!" Is that true, and what did it cost?

<details><summary>Answer</summary>

It is true: a session that never waits while holding a lock cannot be part of a circle. But the transfer is no longer one transaction. If the program stops between the two commits, 100 has left account 1 and arrived nowhere, and no rollback will bring it back. Between the commits, everybody else also sees the money missing. The programmer bought freedom from deadlock by giving up atomicity. Lock ordering gives you freedom from deadlock and keeps the transaction whole.

</details>

**Challenge 4 (Prove):** Someone suggests a third phase for 2PL: "After releasing some locks, a transaction may take new ones, as long as they are on items it has never touched." Use line 2 of the table in section 5 to show that this is unsafe.

<details><summary>Answer</summary>

The printed schedule `r1(A) w1(A) r2(A) w2(A) r2(B) w2(B) r1(B) w1(B)` follows the suggested rule. T1 locks A, releases it, and then takes a new lock on B, an item it has never touched before. The result is (990, 1200), which is no serial result. In the proof of section 5 the step that breaks is "T1's lock point comes before its first release": T1 now takes a lock after a release, so it has no moment at which it holds everything, and the two conflicts may point in opposite directions.

</details>

## 8. The row that was not there

You now have a strong tool: lock what you read, hold it to the end, take locks in order. Here is a small event with three seats. Two are taken. Both sessions are careful and lock every row they look at:

```text
$ python demo_l11.py phantom
an event has 3 seats, 2 are taken; both sessions lock all the rows they see:
  A  select ... where event = 7 for update                         -> 2 rows, so one seat is free
  B  insert a third holder                                         -> runs: no existing row is touched
  B  commit
  A  insert its own holder; commit
seats sold: 4 of 3
```

What went wrong? A locked the two rows that existed. But A's decision did not depend only on those two rows; it depended on *there being no third one*. You cannot lock a row that does not exist. A row that appears in this way is called a **phantom**.

Put more generally: A read the answer to the question "which rows have event = 7?", and B changed the answer. To be safe, the lock must cover the **question**, not just the rows. Theory calls that a **predicate lock**. Systems approximate it: some lock ranges in the index, including the gaps between keys, so that an insert into the gap has to wait. PostgreSQL's serialisable mode remembers which ranges were read and intervenes when that becomes dangerous (L12).

In daily work you often have a simpler way out: **find one existing row that stands for the question, and lock that.** Here it is the event. `SELECT … FROM event WHERE id = 7 FOR UPDATE` before counting the seats makes everyone who wants a seat at event 7 queue up, while other events are not affected. Even better is a constraint that makes the wrong state impossible to store, such as one row per numbered seat with a unique key on it (L06): then even a program that forgets the rule cannot sell seat 4 of 3.

## 9. A queue that does not queue

Sometimes waiting is not what you want at all. Six jobs wait in a table, and several workers should take them. With plain `FOR UPDATE`, the second worker waits for rows the first one is holding, though there are free jobs right behind them:

```text
$ python demo_l11.py queue
  A  takes 2 jobs (for update)                                     -> [1, 2]
  B  takes 2 jobs (for update)                                     -> waits
  A  commit
  B  gets                                                          -> [3, 4]
  A  takes 2 jobs (for update skip locked)                         -> [1, 2]
  B  takes 2 jobs (for update skip locked)                         -> [3, 4]
```

`SKIP LOCKED` says "ignore what others are holding". That would be a terrible way to compute a sum, because you would silently leave rows out. For a work queue it is exactly right, since "some free job" is all you need. If a worker crashes, its transaction rolls back, its locks disappear, and the jobs are free again without any clean-up code. `NOWAIT` is the third option: do not wait and do not skip, but fail at once with an error, which suits a screen that should say "somebody else is editing this".

## 10. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| Stock, balance or counter drifts slowly, no errors | Read, compute in the program, write back | Search the code for a `SELECT` whose value ends up in a later `UPDATE` | Compute inside the `UPDATE`, or `SELECT … FOR UPDATE` |
| Everything hangs now and then, CPU idle | One session holds locks in `idle in transaction` | `pg_blocking_pids` query of section 6; look for the session that blocks but is not blocked | Keep transactions short; no network calls or user input inside; set `idle_in_transaction_session_timeout` |
| `40P01 deadlock detected` in the logs | Two code paths lock the same rows in different orders | The server log prints both queries | One agreed order; retry the whole transaction |
| Deadlocks in a single bulk `UPDATE` that two jobs run | Each job locks rows in whatever order its plan reads them | Compare the plans of both jobs | Lock first with `SELECT … ORDER BY id FOR UPDATE`, then update |
| More seats sold than exist | The check read "no such row", and a row appeared | Run the check in two sessions at once | Lock a parent row, or a unique constraint on numbered seats |
| Retry after an error gives wrong data | Only the failed statement was retried, with values read before | Read the retry code: does it start at `BEGIN`? | Repeat the whole transaction, including its reads |
| A quick `ALTER TABLE` freezes the application | It waits for a strong table lock behind a long transaction, and everyone else queues behind it | `pg_locks` shows a waiting `AccessExclusiveLock` | Set `lock_timeout`, try again later; see L06 |

## 11. Summary

- A **lost update** happens between a read and a write. `BEGIN … COMMIT` alone does not prevent it.
- The goal is **serialisability**: overlap as much as you like, as long as the effect equals some one-after-the-other order. Of 70 interleavings of a transfer and an interest payment, 12 were fine.
- Steps **conflict** if they touch the same item and one writes. If the **conflict graph** has no cycle, the schedule is serialisable; the proof moves transactions to the front one by one.
- **Two-phase locking**, "never lock after unlocking", allows only such schedules, because all conflicts follow the order of the lock points. Releasing each item early, though tidy, let 2 wrong schedules through. **Strict** 2PL keeps write locks to the end, so nobody builds on data that may be rolled back.
- PostgreSQL marks rows on the page itself; a waiter waits for a **transaction**. Plain reads take no row locks.
- **Deadlocks** are circles of waiting. Take locks in one global order to avoid them, and retry the whole transaction when one happens.
- Locking rows does not lock **absent rows**. Lock a row that stands for the question, or use a constraint.

**Next:** L12. PostgreSQL let B read while A was writing, and B was not confused. That trick, keeping several versions of every row, makes readers and writers stop waiting for each other. It also brings a new and sneaky kind of wrong result that no lost update and no phantom explains.

## Reading

- DSC Ch 17 *Transactions* and Ch 18 *Concurrency Control* (read before Lab 7).
- PG Ch 13 *Concurrency Control* (keep it open during Lab 7).

Chapter numbers and titles were checked on 2026-12-10 against the book's own slide page and the PostgreSQL 17 manual; the explanations in this lecture are this course's own, not the books'.
