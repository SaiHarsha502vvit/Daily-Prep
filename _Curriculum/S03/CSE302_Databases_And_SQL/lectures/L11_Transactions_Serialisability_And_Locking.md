> **Navigation**: [← B3-DB syllabus](../README.md) · Week 11 · Lab: [Lab 7](../labs/LAB7_Transactions.md) · Exercises: [Sheet 5](../exercises/SHEET5_Transactions.md) · Next: [L12](L12_Snapshots_Isolation_Levels_And_Vacuum.md)

# L11 — Transactions I: Serialisability and Locking

| | |
| --- | --- |
| **Why this matters** | Show whether an overlap can be explained by a serial order, then protect the shared invariant. |
| **What you can do afterwards** | (1) show step by step how a correct-looking program loses money when two copies run at once, and repair it in two ways; (2) explain what a transaction promises; (3) decide whether an interleaving of two transactions is acceptable, by drawing a conflict graph, and prove why that test works; (4) explain two-phase locking and prove that it is enough; (5) find out who blocks whom in a running PostgreSQL server; (6) explain a deadlock and write code that cannot have one; (7) explain why locking the rows you see does not protect you from rows that do not exist yet. |
| **You need** | L02 (SQL), L06 (constraints); B2-ADS L11 (cycles in graphs). Section 10 of [L01](L01_Relational_Model_And_Algebra.md#10-two-programs-at-the-same-moment) is a good warm-up. |
| **Reading** | DSC Ch 17 *Transactions*, Ch 18 *Concurrency Control* |
| **Time and route** | Two sittings of about 90 minutes: Part 1 is sections 1–8, Part 2 is sections 9–16. Sections 1–8 derive the graph test. Sections 9–17 connect it to locks and real sessions. Use Lab 7. |
| **Verified on** | PostgreSQL 17.4, Python 3.13. Every step table and number below comes from [`../labs/lab7/demo_l11.py`](../labs/lab7/demo_l11.py); the command to repeat it is given in each section. |

## Before you start

[L06](L06_Integrity_Views_Triggers_And_Application_Access.md) introduces simultaneous checks. [B2-ADS](../../../S02/CSE201_Data_Structures/README.md) introduces cycles in directed graphs.

## The big picture

**The whole lecture in five sentences.** Two programs that are correct alone can produce a wrong result together, because one decides on the basis of a value the other is changing. We call an overlap acceptable if its result is the same as running the programs one after the other. Whether that is so can be read from a small graph. Locks, held long enough, let only acceptable overlaps happen. The price is waiting, sometimes in a circle, and there are simple rules for living with that.

```mermaid
flowchart LR
    A["Reads and writes"] --> B["Conflict edges"]
    B --> C["Cycle or serial order"]
    C --> D["Lock and retry design"]
```

**How to read this diagram.** Follow conflicting operations on the same item. A cycle witnesses an impossible serial order for that schedule.

---

# Part 1 — What goes wrong, and what "right" means

## 1. Two withdrawals, and 100 goes missing

**The situation.** Asha has 1,000 in her account. At the same moment she takes 100 from a cash machine (session A), and a shop charges her card 200 (session B). Both programs do the same three things: **read** the balance, **subtract**, **write** the new balance.

**Before:**

| id | owner | balance |
| --- | --- | --- |
| 1 | Asha | 1000 |

**Your guess first.** 300 leaves the account. How much should be left? 700, of course. Now watch (`python demo_l11.py lost`):

| Step | Session A (100) | Session B (200) | Balance in the table |
| --- | --- | --- | --- |
| 1 | reads 1000 | | 1000 |
| 2 | | reads 1000 | 1000 |
| 3 | computes 1000 − 100, writes **900**, commits | | 900 |
| 4 | | computes 1000 − 200, writes **800**, commits | **800** |

**After:**

| id | owner | balance | should be |
| --- | --- | --- | --- |
| 1 | Asha | **800** | 700 |

Asha has received 300 and paid 200. The 100 from the cash machine has been forgotten.

**What happened?** Look at step 4 from B's point of view. B read 1,000 in step 2, and from then on B *believes* in 1,000. In step 3 the world changed, and nobody told B. When B writes 800, it wipes out A's 900 without ever having seen it.

**The name.** This is a **lost update**: one change is overwritten by somebody who did not know about it.

**The actual problem** is not that two programs ran at once. It is the *gap* between reading and writing. In that gap, the value in B's hand grows stale.

**What people mix up.** Both sessions did use `BEGIN` and `COMMIT`. Many people think that this alone prevents such accidents. It does not. Section 3 says what a transaction gives you, and what it does not.

## 2. First repair: let the database do the arithmetic

**The idea.** If the gap is the problem, remove the gap. Do not read the number into your program. Tell the database what to do with it:

```sql
update account set balance = balance - 100 where id = 1
```

An `UPDATE` holds the row firmly while it reads and writes it. Nobody can get in between. The same two withdrawals again (`python demo_l11.py fixes`):

| Step | Session A (100) | Session B (200) | Balance |
| --- | --- | --- | --- |
| 1 | `balance = balance - 100` | | 900, not committed yet |
| 2 | | `balance = balance - 200` … **waits** | |
| 3 | commits | | 900 |
| 4 | | continues, sees 900, computes 900 − 200 | 700 |
| 5 | | commits | **700** ✓ |

The decisive step is 2. In section 1, B went on with its old number at this point. Here it has to wait, and when it continues, it works with the new one.

**Second repair: "I am reading this because I will change it."** Sometimes your program has to think between reading and writing, perhaps to check a credit limit. Then read the row with `FOR UPDATE`:

```sql
select balance from account where id = 1 for update
```

| Step | Session A | Session B | Balance |
| --- | --- | --- | --- |
| 1 | reads with `for update`: 1000 | | 1000 |
| 2 | | reads with `for update` … **waits** | 1000 |
| 3 | writes 900, commits | | 900 |
| 4 | | only now gets its answer: **900** | 900 |
| 5 | | writes 700, commits | **700** ✓ |

**Which one should you use?** The first, whenever the calculation fits into SQL: it is shorter and holds the row for less time. The second, when your program must decide something in between.

## 3. What a transaction promises

**The situation.** Asha sends Ben 100. That takes two steps: 100 off her account, 100 onto his. Now the power fails between the two.

| | Asha | Ben | Sum |
| --- | --- | --- | --- |
| before | 1000 | 1000 | 2000 |
| after the first step, power failure | 900 | 1000 | **1900** |

100 has vanished. The two steps only make sense together.

**The name.** A **transaction** is a group of statements that belong together. You open it with `BEGIN`. With `COMMIT` you say "keep all of it", with `ROLLBACK` "forget all of it". If the power fails before the `COMMIT`, the database behaves as if you had said `ROLLBACK`.

A database makes four promises about transactions. Their first letters form the word **ACID**:

| Promise | In everyday words | What would happen without it |
| --- | --- | --- |
| **A**tomicity | all of it, or none of it | 100 leaves Asha and never reaches Ben |
| **C**onsistency | if the data obeyed the rules before, it does afterwards | an account with a balance that the rules forbid |
| **I**solation | others working at the same time do not confuse you | the lost update |
| **D**urability | "committed" means it stays, even after a power cut | you have the receipt, the bank has no record |

Who keeps these promises? Atomicity and durability are the work of the recovery system (L13). Consistency needs *you*: the database can check the constraints you have declared, but it cannot know that a transfer must not create money. Isolation is the subject of this lecture and the next.

**What people mix up.** "I used a transaction, so I am safe" is true for A and D. For I it depends on *how much* isolation you asked for. The default of most databases allows the lost update of section 1, as you have seen with your own eyes.

## 4. What does "right" even mean? The idea of "as if one after the other"

**The situation.** Two transactions, two accounts A and B with 1,000 each:

- **T1** moves 100 from A to B.
- **T2** pays 10 percent interest on both accounts.

Suppose they run neatly one after the other. There are two possible orders:

| Order | A | B | Sum |
| --- | --- | --- | --- |
| T1, then T2 | (1000 − 100) + 10 % = 990 | (1000 + 100) + 10 % = 1210 | 2200 |
| T2, then T1 | 1000 + 10 % − 100 = 1000 | 1000 + 10 % + 100 = 1200 | 2200 |

The results are different! Which one is right?

**Both.** In the first case the 100 earned its interest on Ben's account, in the second on Asha's. Nobody has promised in which order the bank works. What nobody would accept is a result that fits *neither* order, such as money that got interest twice or not at all.

That gives us a modest and very useful definition:

> **An overlap is acceptable if its result is the same as running the transactions one after the other, in *some* order.** This is called **serialisable**. Running them one after the other without any overlap is called **serial**.

Note the little word *some*. We do not ask for a particular order, only that there is one.

Asha's account in section 1: one after the other gives 700, in either order. We got 800. No order explains 800, so that overlap was not serialisable.

## 5. All seventy ways to overlap

**A way to write it down.** From here on we abbreviate. `r1(A)` means "transaction 1 reads A", and `w2(B)` means "transaction 2 writes B". A list of such steps, in the order in which they happen, is a **schedule**. Our two transactions are:

- T1: `r1(A) w1(A) r1(B) w1(B)`
- T2: `r2(A) w2(A) r2(B) w2(B)`

**How many overlaps are there?** Each transaction keeps its own four steps in order, but the two lists may be shuffled into each other. Eight places, choose four of them for T1: C(8, 4) = **70**.

**Your guess first.** How many of the 70 end in one of the two acceptable results? Half?

The program tries them all (`python demo_l11.py interleave`):

| A | B | Sum | Number of overlaps | Acceptable? |
| --- | --- | --- | --- | --- |
| 990 | 1210 | 2200 | 6 | **yes**, like T1, T2 |
| 1000 | 1200 | 2200 | 6 | **yes**, like T2, T1 |
| 1100 | 1100 | 2200 | 12 | no: the transfer is lost |
| 900 | 1100 | 2000 | 12 | no |
| 990 | 1100 | 2090 | 8 | no |
| 1000 | 1100 | 2100 | 8 | no |
| six other results | | | 18 | no |

Only **12 of 70** are acceptable. Two harmless little transactions, left to themselves, go wrong most of the time.

**Look at the third row.** The sum is 2,200, exactly as it should be. A nightly check "does the total add up?" would find nothing. And yet the transfer never happened: T2 wrote both accounts on the basis of old values and erased it. **In short:** checking the sum cannot replace preventing bad overlaps.

## 6. When does the order of two steps matter?

Trying all overlaps works for two tiny transactions. A real database cannot try things out and take them back. It needs a rule that looks only at the *shape* of a schedule. To find one, we ask a small question.

Take two neighbouring steps of *different* transactions. If we swapped them, would anybody notice?

| The two steps | Swap them… | Does the order matter? |
| --- | --- | --- |
| `r1(A)` `r2(A)` | both still read the same value | no |
| `w1(A)` `w2(B)` | they touch different things | no |
| `r1(A)` `w2(A)` | T1 would now read the *new* value | **yes** |
| `w1(A)` `r2(A)` | T2 would now read the *old* value | **yes** |
| `w1(A)` `w2(A)` | a different value survives | **yes** |

**The name.** Two steps are in **conflict** if they belong to different transactions, touch the same item, and at least one of them writes.

"Conflict" sounds like a quarrel, but it only means: *here the order counts.* Every conflict tells us something about the order as a whole. If T1's step came first, then T1 has to come before T2 in any one-after-the-other story that is supposed to have the same result.

## 7. Draw it: the conflict graph

**The recipe.** One circle for each transaction. Go through all conflicts. If Ti's step came before Tj's, draw an arrow Ti → Tj, "Ti must come first".

**First example, S1.** (`python demo_l11.py conflicts` prints both.)

`r1(A) w1(A) r2(A) w2(A) r1(B) w1(B) r2(B) w2(B)`

| Item | Who came first? | Arrow |
| --- | --- | --- |
| A | T1 (both its steps), then T2 | T1 → T2 |
| B | T1, then T2 | T1 → T2 |

Both arrows point the same way. The story "T1, then T2" satisfies them. And indeed, the result is (990, 1210), like T1, T2.

**Second example, S2.** Only the order on B is different:

`r1(A) w1(A) r2(A) w2(A) r2(B) w2(B) r1(B) w1(B)`

| Item | Who came first? | Arrow |
| --- | --- | --- |
| A | T1, then T2 | T1 → T2 |
| B | **T2**, then T1 | **T2 → T1** |

Now T1 must come before T2, *and* T2 before T1. No order can do both. The result is (990, 1200), and that fits neither of the two acceptable ones.

```mermaid
flowchart LR
    subgraph S1["S1: overlapping, and fine"]
        a1(("T1")) -->|"on A and on B"| a2(("T2"))
    end
    subgraph S2["S2: overlapping, and wrong"]
        b1(("T1")) -->|"on A"| b2(("T2"))
        b2 -->|"on B"| b1
    end
```

**How to read this diagram.** An arrow means "must come first". In S1 you can walk from T1 to T2 and then it ends: there is a first and a last. In S2 you can walk in a circle forever. The thing to notice: S1 overlaps just as much as S2 does. Overlapping is not the problem. Overlapping **in two different directions** is.

**The rule.** If the conflict graph has no cycle, the schedule is serialisable. Of our 70 schedules, exactly 12 have no cycle, and they are the 12 good ones.

## 8. Why the rule is true

**The idea in words.** If there is no cycle, then somebody has nobody before them. Let that transaction go to the very front. Nothing changes, because nobody needed to come before it. Then do the same with the rest.

**The proof, one step at a time.**

1. The graph has no cycle. Then there is a transaction T with no arrow coming in. (Otherwise you could walk backwards along arrows forever, and with finitely many transactions you would have to meet one again: a cycle.)
2. No arrow coming in means: no step of another transaction that conflicts with T comes before T's step.
3. So take T's first step and swap it with its left neighbour, again and again, until it stands at the front. Every neighbour it passes does *not* conflict with it. By section 6, nobody notices such a swap.
4. Do the same with T's second step, its third, and so on. Now all of T stands at the front in one piece.
5. What is left over is a shorter schedule with a graph that still has no cycle. Repeat from step 1.
6. In the end the transactions stand one after the other, and no swap has changed the result. So the original schedule had the same result as a serial one. ∎

**Try it on S1.** T1 has no incoming arrow. Its steps `r1(B) w1(B)` have to move left past `r2(A) w2(A)`. Different items, no conflict, fine. The result is `r1(A) w1(A) r1(B) w1(B) r2(A) …`, that is T1, then T2.

**Is it true the other way round? Is a schedule with a cycle always wrong?** Not always. Look at this one (`python demo_l11.py blind`):

`r1(Q) w2(Q) w1(Q) w3(Q)`

There are arrows T1 → T2 and T2 → T1, so there is a cycle. But T3 overwrites Q at the end anyway, and nobody reads what T2 wrote. The result is the same as T1, T2, T3. So the rule sometimes raises a false alarm.

Databases accept that. An exact test ("is the effect the same as some serial order?") is known to be NP-complete, which means far too slow to run for every statement. Our rule is quick, and it never lets a bad schedule through. (To be able to name the two: what the graph tests is called **conflict-serialisable**; the exact notion is called **view-serialisable**.)

**Part 1 in short**

| Idea | In one sentence |
| --- | --- |
| Lost update | between reading and writing, the value goes stale |
| Transaction | a group of statements, all or nothing |
| Serialisable | the result is as if one after the other, in some order |
| Conflict | two steps whose order counts: same item, one of them writes |
| Conflict graph | arrows "must come first"; no cycle means acceptable |

🔬 **Section Challenge — Schedules**

**Challenge 1 (Decide):** Draw the conflict graph of `r1(X) r2(Y) w2(X) r3(X) w1(Y) w3(Z)`. Is it serialisable?

**Challenge 2 (Explain):** A colleague says: "Every night we check that the sum of all balances is right. If it is, our transactions were isolated well enough." Answer kindly, with a row from section 5.

<details><summary>Answer</summary>

**1.** Item by item:

| Item | Steps | Arrow |
| --- | --- | --- |
| X | `r1`, then `w2` | T1 → T2 |
| X | `w2`, then `r3` | T2 → T3 |
| X | `r1` and `r3` | none, both only read |
| Y | `r2`, then `w1` | **T2 → T1** |
| Z | only T3 | none |

T1 → T2 and T2 → T1 form a cycle: not conflict-serialisable. The tempting mistake is to stop after X, where everything looks orderly.

**2.** In 12 of the 70 overlaps the result is (1100, 1100). The sum is 2,200, perfectly right, but the transfer of 100 has been lost. The sum is *one* property of a correct result. It is not a proof of it. The customer would notice; the nightly check would not.

</details>

---

# Part 2 — Locks: how a database gets only good overlaps

## 9. The idea of a lock

**The situation.** The database sees one step at a time and does not know what will come next. It cannot draw the finished graph and then decide. It has to prevent a cycle *while* things are happening.

**Everyday picture.** A fitting room in a shop. Whoever is inside has locked the door, and the next person waits. Nobody has to plan anything in advance, and yet there are never two people inside.

A database does the same with rows. There are two kinds of locks:

| Lock | Taken before… | Who may hold it at the same time? |
| --- | --- | --- |
| **shared** (S) | reading | any number of readers |
| **exclusive** (X) | writing | only one, and no reader beside it |

Why may readers share? Because two reads are not in conflict (section 6). The table of locks *is* the table of conflicts: exactly where the order counts, somebody has to wait.

(Here the fitting room stops being a good picture: in a fitting room there is no "just looking".)

## 10. When may I unlock? Three answers, only one of them right

This is the point where almost everybody goes wrong the first time. A transaction is finished with row A and still has work to do on row B. May it unlock A already? Others are waiting!

We let the program work out which of our 70 schedules could still happen under each rule (`python demo_l11.py twopl`).

**First answer: "Lock for each step, and unlock right after it."**

| Rule | Still possible | Of these wrong |
| --- | --- | --- |
| lock every read and every write separately | **70** | 58 |

That protects nothing at all. Between T1's read and T1's write the row is free, and that is exactly the gap of section 1.

**Second answer: "Lock a row, do everything with it, then unlock it."** Tidy and natural. Most people would choose this one.

| Rule | Still possible | Of these wrong |
| --- | --- | --- |
| lock each row from its first to its last use | **14** | **2** |

Almost! But two wrong ones are left. Here is one of them, and you know it already. It is S2:

| Step | T1 | T2 |
| --- | --- | --- |
| 1 | locks A, reads, writes, **unlocks A** | |
| 2 | | locks A, reads, writes, unlocks A |
| 3 | | locks B, reads, writes, unlocks B |
| 4 | locks B, reads, writes, unlocks B | |

Each row by itself was handled cleanly. But on A, T1 was first, and on B, T2 was. In step 1, T1 let go of A although it was not finished, and so T2 could overtake it on the way to B.

**Third answer: "Once you have released anything, you may not take anything new."**

| Rule | Still possible | Of these wrong |
| --- | --- | --- |
| **two-phase locking** | **12** | **0** |

Exactly the twelve good ones. In the bad schedule, step 4 is now forbidden: T1 has released A, so it may not lock B any more. It would have had to lock B *before* releasing A, and then T2 could not have overtaken it.

**The name.** **Two-phase locking (2PL)**: first a phase in which a transaction only *takes* locks, then a phase in which it only *releases* them. In between there is a moment at which it holds everything it will ever need. This moment is called its **lock point**.

## 11. Why two-phase locking is enough

**The idea in words.** Every transaction has one moment at which it holds all its locks. If two transactions are in conflict, the one that was first on the row also had this moment first. So all arrows point "forward in time", and something that only ever goes forward cannot run in a circle.

**The proof, step by step.**

1. Suppose there is an arrow T1 → T2. Both used the same item, in conflict, T1 first.
2. The two locks do not go together. So T2 got its lock only after T1 had released its own.
3. T1's lock point is *before* its first release (that is the two-phase rule).
4. T2's lock point is *at or after* its last lock, so after the lock of step 2.
5. Together: lock point of T1 < T1 releases ≤ T2 locks ≤ lock point of T2.
6. So along every arrow the lock point gets later. In a cycle you would come back to T1 with a lock point later than its own. Impossible.
7. No cycle, and by section 8 the schedule is serialisable. ∎

## 12. Strict locking: hold it to the very end

**The situation.** T1 follows the two-phase rule. It has all its locks, is finished with Asha's account, and releases that row early. Then something goes wrong:

| Step | T1 | T2 |
| --- | --- | --- |
| 1 | sets Asha's balance to 5000, releases the row | |
| 2 | | reads 5000, approves a loan, **commits** |
| 3 | notices an error: **rollback** | |

The 5,000 never officially existed. But T2 has approved a loan because of it, and T2 is committed. A commit cannot be taken back.

If T2 had not committed yet, it would have to be rolled back too, and so would everybody who has read something from T2 in the meantime. That is called a **cascading abort**.

**The rule.** Keep the exclusive locks until the transaction has *ended*, by commit or rollback. That is **strict two-phase locking**. Then nobody can ever read something that is not yet certain.

**The price.** Of our 12 good schedules only 2 are still possible, the two serial ones: our two transactions touch exactly the same rows, so one has to wait for the other completely. With transactions that touch different rows, nobody waits.

There is also a quite practical reason. The database does not know which lock was your last one, because it has not seen your next statement yet. Only at the end can it be sure.

| Rule | Good schedules allowed | Wrong ones allowed | Safe if somebody rolls back? |
| --- | --- | --- | --- |
| unlock each row after use | 12 | 2 | no |
| two-phase | 12 | 0 | no |
| strict two-phase | 2 | 0 | **yes** |

🔬 **Section Challenge — Locking rules**

**Challenge 3 (Improve?):** Somebody proposes: "After releasing some locks, a transaction may take new ones, as long as they are on rows it has never touched." Is that safe?

**Challenge 4 (Classify):** `X(A) w(A) X(B) U(A) w(B) commit U(B)`. (X = lock exclusively, U = unlock.) Is this two-phase? Strict? What could go wrong?

<details><summary>Answer</summary>

**3.** No. Look at the wrong schedule of section 10: T1 released A and then locked B, a row it had never touched before. That is exactly what the proposal allows, and the result is (990, 1200), which fits no order. In the proof it breaks at step 3: T1 no longer has a single moment at which it holds everything.

**4.** Two-phase: yes, the last lock, X(B), comes before the first unlock, U(A). Strict: no, A is released before the commit. So another transaction may read A and build on it, and if ours then rolls back, the other has used a value that never existed.

</details>

## 13. What PostgreSQL really does

Let us look into the running server. Session A changes row 1 and does not commit yet. Then others arrive (`python demo_l11.py rowlock`):

| Who | does | What happens |
| --- | --- | --- |
| A | `update` row 1 to 900, no commit | |
| B | `select` row 1 | answers at once: **1000** |
| B | `update` row 1 | **waits** |
| C | `update` row 2 | runs, it is another row |
| A | `rollback` | B continues on 1000 |

**Surprise 1: B's `select` did not wait.** By the theory of section 9, a reader needs a shared lock and would have to wait for A. PostgreSQL shows B the old, committed value instead. How it can do that, and where it is dangerous, is the whole subject of L12.

**Surprise 2: what B is waiting for.** Ask the server, and it says "a lock on *transaction* A", not "a lock on row 1". The reason is clever. PostgreSQL writes the note "being changed by transaction A" into the row itself, on the page. Whoever finds such a note waits until A has ended. So there is no big list of row locks anywhere, and locking a million rows needs no extra memory.

**Surprise 3: a lock on the table as well.** A and B both hold a lock called `RowExclusiveLock` on the *table*, and they do not disturb each other. (The name is unfortunate; it is a table lock.) It is an announcement: "I am changing some rows in here." Commands that need the whole table to hold still, such as most forms of `ALTER TABLE`, see the announcement and wait. Announcing at the large thing what you do inside it is called **intention locking**. Otherwise the server would have to look at every row to find out whether somebody is working in the table.

**When your application "hangs"**, run this:

```sql
select pid, pg_blocking_pids(pid) as blocked_by, state, left(query, 60) as query
from pg_stat_activity where wait_event_type = 'Lock';
```

Follow `blocked_by` until you reach somebody who is not waiting. Very often you will find a session in the state `idle in transaction`: a program that changed something and then, without a commit, called a slow web service, or whose user went to lunch.

## 14. Deadlock: after you; no, after you

**The situation.** Asha sends Ben 100. At the same moment Ben sends Asha 50. Two transfers, each takes first and gives afterwards (`python demo_l11.py deadlock`):

| Step | A: from account 1 to 2 | B: from account 2 to 1 |
| --- | --- | --- |
| 1 | takes 100 from account 1, **holds row 1** | |
| 2 | | takes 50 from account 2, **holds row 2** |
| 3 | wants row 2 … waits for B | |
| 4 | | wants row 1 … waits for A |

Stop here and think: how does this go on?

It does not. A waits for B, B waits for A, and neither will ever release anything, because both want to finish first. Two very polite people in a narrow corridor.

**The name.** This is a **deadlock**. Draw who waits for whom, and you see a circle: A → B → A. This drawing is called the **wait-for graph**.

```mermaid
flowchart LR
    A["A holds row 1"] -->|"waits for row 2"| B["B holds row 2"]
    B -->|"waits for row 1"| A
```

**How to read this diagram.** An arrow means "waits for". Start anywhere and follow the arrows: you never reach anybody who is able to go on. Compare this with an ordinary queue, where the arrows end at somebody who is working. The thing to notice: *waiting* is normal. Waiting *in a circle* never ends by itself.

**What does the database do?** A session that has waited for one second (`deadlock_timeout`) checks whether it is part of a circle. If it is, the server ends one of the transactions with error `40P01`, *deadlock detected*. Everything that one did is undone, its locks are free, and the other continues. In our run the sum of both accounts was still 2,000 afterwards.

So a deadlock is a nuisance, but not a catastrophe: no data is damaged. What you have to do is start the cancelled transaction again, **from its beginning**. Not just the last statement! The values you read before are stale by now.

## 15. Prevent a row-lock cycle with consistent ordering

**Look for the cause** in the table above. A went 1, then 2. B went 2, then 1. They went in opposite directions.

**The rule.** Everybody takes locks in the same order, for example the smaller account number first. The same two transfers again (`python demo_l11.py order`):

| Step | A: from 1 to 2 | B: from 2 to 1 |
| --- | --- | --- |
| 1 | row 1 | |
| 2 | | row 1 … waits. **It holds nothing that A needs** |
| 3 | row 2, commits | |
| 4 | | row 1, then row 2, commits |

Final balances: 950 and 1,050. Nobody was cancelled.

**Why does this always work?** Suppose everybody climbs upwards by number. If somebody waits for row 7, then they hold only rows with smaller numbers. Whoever holds row 7 waits, if at all, for a row above 7. So along the arrows of the wait-for graph, the numbers grow and grow. To close a circle, they would have to become smaller at some point. They never do. ∎

**Be ready all the same.** You do not see every lock: foreign keys, unique indexes and other people's programs take some as well. So:

1. Take your locks in one agreed order.
2. If `40P01` comes anyway, roll back, wait a short random time, and run the whole transaction again.

🔬 **Section Challenge — Deadlocks**

**Challenge 5 (Find the flaw):** "I avoid deadlocks like this: lock account 1, take the money, **commit**; lock account 2, add the money, **commit**. I never hold two locks at once!" Is it true that this cannot deadlock? What did it cost?

**Challenge 6 (Draw):** Session 1 waits for 2, session 2 waits for 3, session 4 waits for 2. Is that a deadlock? What has to happen so that it becomes one?

<details><summary>Answer</summary>

**5.** It is true: somebody who never waits while holding something cannot be part of a circle. But the transfer is no longer *one* transaction. If the program stops between the two commits, 100 has left account 1 and arrived nowhere, as in section 3. The programmer paid for freedom from deadlock with atomicity. The fixed order gives you both.

**6.** No. Follow the arrows: 1 → 2 → 3 and 4 → 2 → 3. They all end at session 3, which is working. When 3 is finished, 2 goes on, and so on. It becomes a deadlock if 3 asks for something that 1, 2 or 4 holds.

</details>

## 16. The row that is not there yet

**The situation.** An event has three seats. Two are taken:

| event | holder |
| --- | --- |
| 7 | Asha |
| 7 | Ben |

Sessions A and B each want the last seat. Both have read this lecture and are careful: before deciding, they lock *every row they look at* (`python demo_l11.py phantom`).

| Step | A | B |
| --- | --- | --- |
| 1 | reads the seats of event 7 `for update`: 2 rows, so one is free | |
| 2 | | inserts a seat for Chen |
| 3 | | commits |
| 4 | inserts a seat for Dana, commits | |

**After:**

| event | holder |
| --- | --- |
| 7 | Asha |
| 7 | Ben |
| 7 | Chen |
| 7 | Dana |

Four people on three seats. But A had locked everything!

**What happened?** A had locked the two rows *that existed*. Its decision, however, rested on something else: that there was **no third row**. You cannot lock a row that does not exist. When it appeared, nothing was in its way.

**The name.** A row that turns up in this way is called a **phantom**.

**The actual problem:** A did not read two rows. A asked a *question*, "who sits in event 7?", and B changed the answer. What would have to be locked is the question.

**Three ways out:**

| Way | Here | Good when |
| --- | --- | --- |
| Lock an existing row that stands for the question | `select … from event where id = 7 for update` before counting | there is such a row; nearly always the simplest |
| Make the wrong state impossible | one row per numbered seat, with a unique key | the rule can be written as a constraint (L06) |
| Let the database watch the question | isolation level SERIALIZABLE | the rule is complicated (L12) |

Try the first one in your head: B would also have to lock the event row before inserting. It would wait until A has finished, then count again, find three, and say "sorry, full". People who want another event are not held up at all.

## 17. A queue that does not queue

One more tool, for a case in which waiting is the wrong idea altogether.

**The situation.** Six jobs wait in a table. Two workers each take two of them. With `for update` the second worker waits, although there are free jobs behind the locked ones. With `for update skip locked` it does not (`python demo_l11.py queue`):

| | Worker A takes | Worker B | B gets |
| --- | --- | --- | --- |
| `for update` | 1, 2 | **waits** until A is finished | 3, 4 |
| `for update skip locked` | 1, 2 | takes at once | 3, 4 |

`SKIP LOCKED` says: "Leave out whatever others are holding." For adding up balances that would be a disaster, since you would silently leave rows out. For a work queue it is exactly right, because *any* free job will do. And if a worker crashes, its transaction is rolled back, the locks are gone, and the jobs are free again without any clean-up.

## 18. What goes wrong in practice

| What you notice | What is behind it | How to find it | What to do |
| --- | --- | --- | --- |
| Stock or balance drifts slowly, no errors | read, compute in the program, write back | Look for a `select` whose value ends up in an `update` | Section 2 |
| Everything hangs now and then, the CPU is idle | one session holds locks and does nothing | the query of section 13; look for `idle in transaction` | Short transactions; no web calls or user input inside; set `idle_in_transaction_session_timeout` |
| `40P01 deadlock detected` | two code paths lock in different orders | the server log shows both statements | One order for everybody, and a retry |
| Two bulk updates deadlock with each other | each locks the rows in the order in which its plan reads them | compare the two plans | Lock first: `select … order by id for update`, then update |
| More seats sold than exist | the decision rested on "no such row" | step two sessions through it by hand | Section 16 |
| After a retry the data is wrong | only the last statement was repeated, with values read earlier | does the retry start at `begin`? | Repeat all of it, including the reads |
| A quick `alter table` freezes the application | it waits for a long transaction, and everybody else queues up behind it | a waiting `AccessExclusiveLock` in `pg_locks` | Set `lock_timeout` and try again later |

## 19. The lecture on one page

- **The problem.** Between reading and writing, a value goes stale. Two correct programs together lose an update.
- **The goal.** The result should be as if the transactions had run one after the other, in some order. Of 70 ways to overlap a transfer and an interest payment, 12 reach it.
- **The test.** Two steps are in conflict if they touch the same item and one writes. Draw "must come first" arrows. No cycle means fine, because you can move the transactions to the front one by one without anybody noticing.
- **The tool.** Locks: readers share, writers are alone. Never take a lock after releasing one (two-phase). Keep write locks to the end (strict), so that nobody builds on something that may be taken back.
- **The price.** Waiting, and sometimes waiting in a circle. Take locks in one order, and repeat the whole transaction if the server has to cancel it.
- **The gap.** You cannot lock a row that does not exist. Lock one that stands for the question, or use a constraint.

**Can you explain it?** Without looking: why is the second rule in section 10 ("unlock a row when you are done with it") not enough? Tell the story with two accounts. Why does a fixed order prevent deadlocks? Why did four people get three seats although both sessions locked everything they saw?

**Next:** [L12](L12_Snapshots_Isolation_Levels_And_Vacuum.md). In section 13 PostgreSQL let B read while A was writing, and B was not confused. The trick behind it means that readers and writers never wait for each other. It also brings a new kind of wrong result that no lost update and no phantom explains.

## Common misconceptions

Keeping all updates in a transaction does not automatically make the transaction serialisable. The isolation level and concurrency rules matter.

## Key terms

A conflict involves different transactions, the same item, and at least one write. A lock wait indicates that the requested lock cannot yet be granted.

## Self-test

Predict the result before opening the answers.

1. Do two reads of the same row create a conflict edge?
2. T1 reads X before T2 writes X. Which edge follows?
3. What does a cycle in the conflict graph show?
4. A waits for B's lock and B waits for A's lock. What condition is this?
5. How does a consistent lock order help?
6. What must you rerun after a deadlock abort?

<details><summary>Worked answers</summary>

1. No. Neither is a write.
2. T1 to T2.
3. No serial order preserves all conflicts.
4. A deadlock.
5. It prevents cycles among those locks when every participant follows the same order.
6. The full transaction, including the reads and the decision computed from them.

</details>

## Reading

- DSC Ch 17 *Transactions* and Ch 18 *Concurrency Control* (before Lab 7).
- PG Ch 13 *Concurrency Control* (keep it open during Lab 7).

Chapter numbers and titles were checked on 2026-12-10 against the book's own slide page and the PostgreSQL 17 manual; the explanations here are this course's own.
