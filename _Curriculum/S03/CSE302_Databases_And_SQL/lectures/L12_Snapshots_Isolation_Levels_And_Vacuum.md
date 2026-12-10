> **Navigation**: [← B3-DB syllabus](../README.md) · Week 12 · Previous: [L11 Transactions I](L11_Transactions_Serialisability_And_Locking.md) · Lab: [Lab 7](../labs/LAB7_Transactions.md) · Exercises: [Sheet 5](../exercises/SHEET5_Transactions.md)

# L12 — Transactions II: Snapshots, Isolation Levels and Vacuum

| | |
| --- | --- |
| **Learning outcomes** | After this lecture you can (1) explain how keeping several versions of a row lets readers and writers work without waiting for each other; (2) apply the visibility rule by hand to a page and a snapshot; (3) predict what a transaction sees at each isolation level, and which anomalies can still happen there; (4) recognise write skew, explain why a snapshot cannot prevent it, and prevent it in three ways; (5) explain how PostgreSQL's serialisable mode finds dangerous patterns, and why it sometimes cancels an innocent transaction; (6) explain what vacuum does, and diagnose a table that grows although its data does not; (7) choose an isolation level for a given piece of work and write the retry loop it needs. |
| **Prerequisites** | [L11](L11_Transactions_Serialisability_And_Locking.md) (serialisability, conflict graph, locks), L07 (pages and row versions) |
| **Reading** | DSC Ch 18 *Concurrency Control*; PG Ch 13 *Concurrency Control* |
| **Time** | 2 hours lecture, 4 hours reading |
| **Verified on** | PostgreSQL 17.4 on Windows 11, Python 3.13, with automatic vacuum switched off by the course server so that you see every step. Every output below is printed by [`../labs/lab7/demo_l12.py`](../labs/lab7/demo_l12.py): run `python demo_l12.py <command>` with the command named above the output. |

---

## 1. The report that invents 400

It is the end of the month. A report walks through all accounts and adds up the balances. While it is running, somebody transfers 400 from account 1 to account 2. The report has already read account 1 and has not yet reached account 2. What total will it print?

Let us be the report. Account 1 had 1,000 when we looked. Then 400 moves. When we arrive at account 2, the 400 is there, and we count it a second time:

```text
$ python demo_l12.py report
read committed:  report reads account 1: 1000, a transfer of 400 commits, report reads account 2: 1400, total 2400
repeatable read: report reads account 1: 1000, a transfer of 400 commits, report reads account 2: 1000, total 2000
```

The first line is PostgreSQL's normal behaviour: the report announces 400 that never existed. Nobody lost an update, nobody read unfinished data; every single number was a correct, committed number *at the moment it was read*. They just do not belong to the same moment.

With L11 in your pocket you could repair this: let the report take shared locks on everything it reads. Then the transfer has to wait until the report is done, and so does every other payment in the bank, for as long as a month-end report takes. Correct, and useless.

Now look at the second line of the output. The total is right, and nobody waited. How is that possible? The report saw account 2 with 1,000, a value that at this moment was no longer the current one. That is the whole idea in one sentence: **instead of stopping the world, show the reader an older picture of it.**

## 2. Never overwrite: keep the old version too

Think of a photo of a street. The cars have long driven on, but in the photo everything fits together, because it was all taken at one moment. To hand out such photos, the database must not destroy the past while somebody may still want to look at it. So PostgreSQL does not overwrite a row when you update it. It writes a **new version** next to the old one, and puts two notes on every version: which transaction **created** it and which transaction **ended** it. This is called **multi-version concurrency control (MVCC)**.

You do not have to believe it; you can look at the page. The numbers are transaction numbers, counted from the inserting transaction, which we call x0:

```text
$ python demo_l12.py versions
after the insert (transaction numbers shown relative to the inserting one, x0):
  slot 1  created by x0  ended by 0   next version (0,1)   a new query sees it: 1000
  slot 2  created by x0  ended by 0   next version (0,2)   a new query sees it: 1000
after a committed update of account 1 to 900:
  slot 1  created by x0  ended by x2  next version (0,3)   a new query does not see it
  slot 2  created by x0  ended by 0   next version (0,2)   a new query sees it: 1000
  slot 3  created by x2  ended by 0   next version (0,3)   a new query sees it: 900
after another update to 0 that was rolled back:
  slot 1  created by x0  ended by x2  next version (0,3)   a new query does not see it
  slot 2  created by x0  ended by 0   next version (0,2)   a new query sees it: 1000
  slot 3  created by x2  ended by x3  next version (0,4)   a new query sees it: 900
  slot 4  created by x3  ended by 0   next version (0,4)   a new query does not see it
```

Walk through it with me.

- At first there are two versions, both created by x0 and ended by nobody.
- The update to 900 did two things. It put a note on slot 1, "ended by x2", and it wrote slot 3, "created by x2". The old 1,000 is still physically there.
- The last block is the beautiful one. Transaction x3 wrote a 0 and then rolled back. Look at what the rollback did to the page: *nothing*. Slot 3 still says "ended by x3" and slot 4 still says "created by x3". The server has simply noted in one place, the commit log, that x3 was aborted. Whoever meets "x3" on a page looks there and ignores the note. That is why undoing a million changed rows in PostgreSQL is instant.

In PostgreSQL's own words the two notes are called `xmin` and `xmax`, and you can ask for them in any query: `SELECT xmin, xmax, ctid, * FROM account`.

```mermaid
flowchart LR
    subgraph PAGE["page 0 of table account"]
        s1["slot 1: balance 1000, created x0, ended x2"]
        s3["slot 3: balance 900, created x2, ended x3"]
        s4["slot 4: balance 0, created x3"]
    end
    s1 -->|"newer version"| s3
    s3 -->|"newer version"| s4
    log["commit log: x0 committed, x2 committed, x3 aborted"]
    log -.->|"so this end does not count"| s3
    log -.->|"so this version never existed"| s4
```

**How to read this diagram.** Solid arrows lead from each version of Asha's account to the next one, oldest on the left. The dotted arrows show how the commit log gives the notes their meaning. x2 committed, so slot 1 is really over and slot 3 has really begun. x3 was aborted, so "ended by x3" is ignored and slot 3 is still alive. The thing to notice: the page alone does not tell you what is true. You need the page *and* the fate of the transactions named on it.

## 3. Which version is mine? The visibility rule

We have several versions, and the reader must get exactly one. Which?

When a photo is taken, the database writes down three facts: the lowest transaction number still running, the next number to be given out, and the list of those running in between. This little note is a **snapshot**. It costs almost nothing: no row is copied. And now the rule, first in everyday words: *you see what had been finished when the photo was taken, and nothing else.* Precisely:

> A version is **visible** to a snapshot if the transaction that created it had committed before the snapshot was taken, and the transaction that ended it, if any, had *not* committed before the snapshot was taken. (Your own transaction's changes are visible to you as well.)

Let us test the rule instead of trusting it. The next program prepares a page where three things have happened: an update of account 2 that committed before the photo, an update of account 1 that was still running when the photo was taken and committed afterwards, and a reader with that photo. It evaluates the rule for each version in Python and then asks the server what the reader really sees. Try it yourself before looking at the last column:

```text
$ python demo_l12.py rule
snapshot: everything below S is finished, S+2 and above has not started, still running: ['S+0']
  slot 1: created before the snapshot: True   ended before the snapshot: False  visible: True
  slot 2: created before the snapshot: True   ended before the snapshot: True   visible: False
  slot 3: created before the snapshot: False  ended before the snapshot: False  visible: False
  slot 4: created before the snapshot: True   ended before the snapshot: False  visible: True
the server shows session R exactly slots ['(0,1)', '(0,4)']; the rule gives ['(0,1)', '(0,4)']: equal
```

Slots 1 and 3 are the two versions of account 1. Its writer was still running when the photo was taken. The writer has committed *since then*, but that does not matter: it is not in the photo. So the reader keeps seeing slot 1. Slots 2 and 4 are account 2, whose writer was finished in time, so the reader sees the new version.

Most people's first wrong guess is that the reader sees "the newest committed version". It sees the newest version that was committed *when the photo was taken*.

And this is why nobody waits. A reader never needs the writer to finish, because the old version is still there:

```text
$ python demo_l12.py readonly
  A  update every row (not committed)
  B  read committed: select sum(balance)                               -> 2000
  B  repeatable read: select sum(balance)                              -> 2000
  B  serializable: select sum(balance)                                 -> 2000
```

**In short:** readers do not block writers, and writers do not block readers. Only two writers of the same row still have to wait for each other, as in L11.

🔬 **Section Challenge — Versions and snapshots**

**Challenge 1 (Apply the rule):** A row has two versions: the first created by 50 and ended by 70, the second created by 70. The snapshot says: lowest running 65, next number 80, running {65, 70}. Transaction 70 has committed in the meantime. Which version does the reader see? Which one would it see if 70 had been aborted?

<details><summary>Answer</summary>

Version 1: its creator 50 is below 65, so it was finished (and the row is there, so it committed): created before the snapshot. Its ender 70 is on the list of running transactions, so it was not finished when the photo was taken: not ended. **Version 1 is visible.** Version 2 was created by 70, which was still running: not visible. Exactly one version, as it should be. That 70 committed later changes nothing. If 70 had been aborted, version 1 is still the visible one, this time because an aborted end does not count. Same answer, two different reasons.

</details>

**Challenge 2 (Explain):** Why does PostgreSQL need the *list* of running transactions? Would "everything below number 80 is visible" not be enough?

<details><summary>Answer</summary>

Numbers are handed out at the start of a transaction's first change, but transactions do not finish in the order they began. Transaction 65 may be a long job that is still working while 66 to 69 are long finished. With "everything below 80" the reader would see 65's changes as soon as they were committed, in the middle of its own work, and the photo would no longer show one moment.

</details>

## 4. How long does the photo last? Isolation levels

Now a practical question: when should the photo be taken? There are two sensible answers, and they give PostgreSQL its first two levels.

- **READ COMMITTED** (the default): a new photo for **every statement**. Each statement is consistent in itself, but two statements in the same transaction may show different worlds.
- **REPEATABLE READ**: one photo at the transaction's **first statement**, kept to the end. The whole transaction sees one moment.

```text
$ python demo_l12.py repeat
read committed:
  A  select balance of account 1                                       -> 1000
  B  update it to 300; commit
  A  the same select again                                             -> 300
  A  commit; the same select in a new transaction                      -> 300
repeatable read:
  A  select balance of account 1                                       -> 1000
  B  update it to 300; commit
  A  the same select again                                             -> 1000
  A  commit; the same select in a new transaction                      -> 300
```

That explains the two totals in section 1. The report ran two statements. With a new photo for each, it mixed two moments; with one photo for both, it did not. The repair of the month-end report is a single line at its start: `BEGIN TRANSACTION ISOLATION LEVEL REPEATABLE READ;`.

So far, reading. What if a transaction with an old photo wants to **write**? Asha's two withdrawals again, this time at REPEATABLE READ. B's photo says 1,000, but the world has moved on to 900. What should the database do: let B write 800, or make B use 900?

```text
$ python demo_l12.py lostrr
  A  select balance                                                    -> 1000
  B  select balance                                                    -> 1000
  A  update to 900; commit
  B  update to 800                                                     -> ERROR 40001: could not serialize access due to concurrent update
  B  rollback; start again from the beginning: select balance          -> 900
  B  update to 700; commit
```

Neither. It refuses. B's calculation is based on a picture that is out of date exactly where B wants to write, so the server cannot repair it and says so honestly. The rule is called **first updater wins**. The error `40001` is not a malfunction. It means: "Your photo is too old. Take a new one and do your thinking again." That is why code at this level needs a **retry loop** around the *whole* transaction (section 8).

READ COMMITTED behaves differently in this spot, and it is worth knowing how. An update that had to wait does not fail. It looks at the new version of *the row it waited for*, checks the `WHERE` condition once more on that row, and goes on. Usually that is what you want. But the rest of the statement still uses the old photo, and this can produce results that make you rub your eyes. Two pages have 9 and 10 hits. A adds 1 to both. B deletes all pages with exactly 10 hits. Before A there is one such page, and after A there is one as well. How many rows does B delete?

```text
$ python demo_l12.py recheck
read committed: pages have 9 and 10 hits
  A  hits = hits + 1 for both pages (not committed): 10 and 11
  B  delete from page where hits = 10                                  -> waits
  A  commit
  B  rows deleted                                                      -> 0
repeatable read: pages have 9 and 10 hits
  A  hits = hits + 1 for both pages (not committed): 10 and 11
  B  delete from page where hits = 10                                  -> waits
  A  commit
  B  fails                                                             -> ERROR 40001: could not serialize access due to concurrent update
```

Zero! In B's photo, page 1 has 9 hits, so it is not a candidate. Page 2 has 10, so B waits for it, looks again, finds 11, and drops it. Page 1, which by now has 10, is never considered a second time. At every moment in history there was a page with 10 hits, and B found none. **In short:** READ COMMITTED is fine for statements that change rows picked by a key. Be careful when the condition is about a value that others are changing.

## 5. Write skew: everyone is right, and the result is wrong

We now have photos that show one moment, and a server that refuses to overwrite what you have not seen. Surely that is serialisable? For years, people thought so. Here is the case that shows it is not.

A hospital has a rule: at least one doctor must be on call. Tonight Mira and Noah are both on call. Both feel ill and, at the same minute, both open the app to sign off. The app is careful: it counts first, and lets you go only if there are at least two.

```text
$ python demo_l12.py skew
rule of the hospital: at least one doctor stays on call. repeatable read:
  A  how many are on call?                                             -> 2
  B  how many are on call?                                             -> 2
  A  at least 2, so Mira may leave; commit                             -> ok
  B  at least 2, so Noah may leave; commit                             -> ok
  doctors still on call: 0
```

No doctor is left. Go and look for the culprit: A changed only Mira's row, B changed only Noah's row. No row was written twice, so "first updater wins" never had a reason to step in. Both photos were perfectly consistent. Each transaction, alone, keeps the rule. Together they break it.

Put it into the conflict graph of L11. A read Noah's row ("he is on call") before B changed it, so A must come before B. B read Mira's row before A changed it, so B must come before A. A cycle. In one-after-the-other order the second doctor would have counted one and stayed.

```mermaid
flowchart LR
    A["Transaction A: reads both rows, writes Mira"] -->|"A read Noah's row before B changed it"| B["Transaction B: reads both rows, writes Noah"]
    B -->|"B read Mira's row before A changed it"| A
```

**How to read this diagram.** An arrow X → Y means: X read something that Y then changed, so X saw the world before Y, and in any serial story X must come first. Follow both arrows and you walk in a circle, so no serial story exists. The thing to notice is the kind of arrow: both are "read, then overwritten by somebody else". A snapshot hides exactly these, because the reader is never disturbed and never warned. Such arrows are called **rw-dependencies**.

This anomaly is called **write skew**. The pattern to watch for in your own code is: *read several rows, decide, write something that changes the answer for others, in a row the others do not write.* Two people booking the last meeting room, two withdrawals from two accounts that share one credit limit, two users claiming the same free username: all the same shape.

There are three ways to prevent it:

1. **SERIALIZABLE** (next section): the server watches for the pattern. One of the two gets `40001` and must retry.
2. **Lock what your decision depends on.** If both count with `FOR UPDATE`, the second waits, and then counts again:

```text
read committed with a row lock on everything the decision depends on:
  A  how many are on call? (for update)                                -> 2
  B  how many are on call? (for update)                                -> waits
  A  2, so Mira may leave; commit
  B  the count returns                                                 -> 1
  doctors still on call: 1
```

   This works when the rows exist. If the decision rests on rows that do *not* exist ("no booking at 10 o'clock yet"), there is nothing to lock; use a parent row or the next way.
3. **A constraint that makes the bad state impossible to store**, when the rule can be written as one: an exclusion constraint for overlapping bookings, a unique key for the username (L06). The strongest of the three, because nobody can forget it.

Now the full table. It is not copied from a book; each field is the outcome of running that anomaly at that level:

```text
$ python demo_l12.py matrix
anomaly                              read committed     repeatable read    serializable
dirty read                           prevented          prevented          prevented
non-repeatable read                  HAPPENS            prevented          prevented
phantom (same query, new row)        HAPPENS            prevented          prevented
lost update (read, compute, write)   HAPPENS            error 40001        error 40001
write skew                           HAPPENS            HAPPENS            error 40001
```

Two warnings before you pin it to your wall. First, this is **PostgreSQL**. The SQL standard defines the levels by three anomalies only and leaves the rest open, and the same name means different things elsewhere: the standard allows phantoms at REPEATABLE READ, PostgreSQL does not show them there; and the standard's READ UNCOMMITTED behaves exactly like READ COMMITTED here, because showing unfinished versions would take extra work (L11's program `demo_l11.py dirty` shows it). When you change databases, test again. Second, "prevented" and "error 40001" are not the same for you as a programmer: the second one asks you to write a retry.

🔬 **Section Challenge — Anomalies**

**Challenge 3 (Diagnose):** A shop allows an order if the customer's open orders add up to less than 500. Two orders of 300 arrive at the same time, and both are accepted. Name the anomaly. Does REPEATABLE READ help? Does `SELECT … FROM orders WHERE customer = 7 FOR UPDATE` help if the customer has no open orders yet? Give a fix that always works.

<details><summary>Answer</summary>

Each transaction reads the customer's orders, decides, and inserts a *new* row: write skew. REPEATABLE READ does not help, since no existing row is written twice. `FOR UPDATE` on the orders does not help when there are none, because there is nothing to lock (the phantom of L11). Lock a row that always exists and stands for the question, the customer: `SELECT … FROM customer WHERE id = 7 FOR UPDATE`, then add up and insert. Or use SERIALIZABLE with a retry.

</details>

**Challenge 4 (Decide):** In the hospital, could a third transaction that only *reads* the list of doctors on call, at REPEATABLE READ, ever see zero doctors?

<details><summary>Answer</summary>

Yes. Once both sign-offs have committed, the state with zero doctors is the committed truth, and a photo taken afterwards shows it faithfully. A snapshot guarantees that you see one real moment; it does not guarantee that this moment obeys your rules. Keeping the rules is the job of the writers.

</details>

## 6. SERIALIZABLE: let them run, and watch for the pattern

How does the third level catch the doctors? The old way would be L11's: lock everything you read, and lock the question too. Readers and writers would be back to waiting. PostgreSQL does something more relaxed, called **serialisable snapshot isolation (SSI)**. Everyone works on a photo as before, and nobody waits more than before. In addition, the server *remembers* what each transaction has read. The notes are called `SIReadLock`, but they block nobody; think of them as a guest book.

Whenever somebody writes something that another running transaction has read, the server draws an arrow: reader → writer, an rw-dependency. Now it would have to search for cycles, which would be slow. But there is a helpful theorem, stated here and not proved: *in every cycle that can happen under snapshots, some transaction has two such arrows in a row, one coming in and one going out* (Fekete and others, 2005). So the server only watches for a transaction with both. When it sees one in a dangerous position, it cancels a participant, with `40001`. In our hospital both doctors have an arrow in and an arrow out.

The price is clear from the word "some": every cycle contains the pattern, but not every pattern is part of a cycle. The guard dog sometimes barks at the postman. How often depends on how *coarsely* the guest book is kept. Two transactions work on completely different groups of notes; neither has anything to do with the other:

```text
$ python demo_l12.py innocent
no index:                  reads remembered as the whole table;       A: ok, B: 40001
index, 200 rows per group: reads remembered as the whole table;       A: ok, B: 40001
index, 20 rows per group:  reads remembered as single pages or rows;  A: ok, B: ok
```

Without an index, "read group 1" means reading the whole table, so the whole table goes into the guest book, and any insert anywhere looks suspicious. B is cancelled although it did nothing wrong. A good index lets the server remember precisely. But see the middle line: the index is there, and it still did not help. The group's 200 rows lie on many different pages, and to save memory the server switches from "these pages" to "this table" when the list gets long. **In short:** SERIALIZABLE works well with short transactions that read few rows through an index, and badly with big scans.

Use it when you have rules across several rows that are hard to lock by hand, and when all transactions that touch these data use the level too. A single colleague writing at READ COMMITTED writes no guest book entry, and the guarantee is gone.

## 7. Somebody has to clean up: vacuum

You may have been worrying since section 2: if nothing is ever overwritten, the table must grow forever. It would, if nobody cleaned up. The cleaner is `VACUUM`. It walks through the table and removes versions that *nobody can see any more*: versions that were ended before the oldest photo still in use. In a normal server a background process (autovacuum) does this by itself.

Now the question that separates people who have run a production database from people who have not. A table has 1,000 rows. We update all of them 50 times and vacuum after *every* round. How big is the table at the end? And does it matter if, somewhere, somebody has an old transaction open and has gone to lunch?

```text
$ python demo_l12.py vacuum
50 rounds of update and vacuum, no old reader:              5 ->  10 pages
50 rounds of update and vacuum, one old open reader:        5 -> 226 pages
  the reader ends, vacuum again:                                 226 pages
  50 more rounds use the freed space:                            226 pages
  vacuum full (rewrites the table, locks everyone out):            5 pages
```

Read it line by line.

1. Without an old reader the table settles at 10 pages, twice the minimum: room for the current versions and for one round of dead ones, reused again and again. This is healthy. Do not fight it.
2. With one old reader, 226 pages. Vacuum ran 50 times and removed *nothing*, because the old photo might still need every one of those versions. The reader does not even touch this table any more; vacuum cannot know that.
3. The reader is gone, vacuum runs, and the file is **still** 226 pages. Plain `VACUUM` makes space *reusable inside the file*. It gives pages back to the operating system only if the empty ones are at the very end.
4. That the space really is reusable you see here: 50 more rounds, and the file does not grow.
5. `VACUUM FULL` writes a fresh, compact copy, and locks everybody out while it works, readers included. On a large table in production that is an outage, so it is a last resort.

Every query that scans the table now reads 226 pages instead of 10. "The database gets slower every week, and we did not change anything" is very often this. **In short:** one forgotten open transaction can make every table in the database grow.

How to find the culprit:

```sql
select pid, state, now() - xact_start as open_for, left(query, 50) as last_query
from pg_stat_activity where backend_xmin is not null order by xact_start;
```

One more job of vacuum deserves a sentence. Transaction numbers have 32 bits and are compared as if arranged in a circle, so after about two billion transactions an old number would suddenly look like the future and its rows would vanish. Vacuum prevents that by marking old rows as *frozen*, "visible to everyone, forever". A database where vacuum is blocked for too long first warns and finally refuses new writes to protect your data. (Not reproduced here: it takes billions of transactions.)

## 8. The retry loop, done properly

At REPEATABLE READ and SERIALIZABLE, an error `40001`, and at any level a deadlock `40P01`, means "nothing is broken, please try again". This is the shape of correct code, here with the course library:

```python
import random, time

def in_transaction(session, level, work, attempts=8):
    """Run work(session) in a transaction; repeat the whole of it when the server asks us to."""
    for n in range(attempts):
        session.run("begin transaction isolation level " + level)
        try:
            result = work(session)                # reads, thinks and writes, starting from nothing
            session.run("commit")                 # at SERIALIZABLE the error may come only here
            return result
        except pg.PgError as e:
            session.run("rollback")
            if e.sqlstate not in ("40001", "40P01"):
                raise                             # a real error: do not hide it
            time.sleep(random.uniform(0, 0.01 * 2 ** n))
    raise RuntimeError("gave up after %d attempts" % attempts)
```

Four details decide whether it is right. `commit` is **inside** the `try`, because a serialisation error may first appear there. `work` starts from **nothing**: it must not reuse a value read in an earlier attempt, or you have built a lost update with extra steps. Only these two codes are retried; a violated constraint will be violated again. And `work` must have no effects outside the database: if it sends an e-mail, the customer gets one per attempt. Send it after the commit.

The random pause keeps two transactions that just collided from colliding again in step. Lab 7 lets many clients loose on such a loop and counts the money afterwards.

## 9. Which level should I use?

| Your transaction… | Good choice | Why |
| --- | --- | --- |
| changes rows picked by key, with the arithmetic in SQL | READ COMMITTED (default) | One statement, one photo, the row lock does the rest |
| reads, thinks in the program, then writes the same row | READ COMMITTED with `FOR UPDATE`, or REPEATABLE READ with retry | Close the gap, or be told about it |
| is a report with several queries | REPEATABLE READ, `READ ONLY` | One moment, no waiting, and no retry is needed because it writes nothing |
| checks a rule across several rows, then writes | A constraint if possible; otherwise lock the deciding rows or a parent row; otherwise SERIALIZABLE with retry | Write skew |
| needs to be sure, and the rules are complicated | SERIALIZABLE for everyone who touches these tables, short transactions, good indexes, retry | The server proves what you cannot easily check by hand |

A higher level is not "safer" if the code around it has no retry loop: users simply see errors. A lower level is not "faster" in general either; a lost sale costs more than a retry.

## 10. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| Two figures in one report do not fit together | A new photo per statement | Run the report's queries with a commit in between | REPEATABLE READ for the report |
| Sporadic `could not serialize access` reaching the user | No retry loop | Search for `40001` in the application log | Section 8 |
| A rule across rows is broken about once a month | Write skew | Look for "read several, decide, write one" in the code; replay it with two sessions | Constraint, lock the deciding rows, or SERIALIZABLE |
| Tables and indexes grow, the data does not | An old open transaction holds back vacuum | `backend_xmin` query of section 7; also check forgotten replication slots and prepared transactions | End it; set `idle_in_transaction_session_timeout` |
| `VACUUM` ran, the file is as large as before | It frees space inside the file | `pg_relation_size` before and after the next updates | Usually nothing; `VACUUM FULL` only in a maintenance window |
| SERIALIZABLE cancels far more than expected | Reads remembered coarsely, or long transactions | `pg_locks` where mode is `SIReadLock`: table-level entries | Better indexes, shorter transactions, `READ ONLY` where true |
| The rule holds in tests and breaks in production | Tests run one client at a time | Two sessions, stepped by hand, as in the demos | Make concurrency part of the test suite |

## 11. Summary

- **MVCC** keeps old row versions. Each carries the transaction that created it and the one that ended it, and a rollback only marks the transaction as aborted.
- A **snapshot** is a short note: which transactions were finished at this moment. You see a version if its creator was finished then and its ender was not.
- **READ COMMITTED** takes a new photo per statement; **REPEATABLE READ** one per transaction, and refuses with `40001` to overwrite what is not in the photo.
- Snapshots do not give serialisability: in **write skew** two transactions read the same facts and write different rows. Prevent it with a constraint, by locking what the decision depends on, or with SERIALIZABLE.
- **SSI** lets everyone run, remembers reads, and cancels a transaction that sits between two rw-dependencies. False alarms happen, more of them without good indexes.
- **Vacuum** removes versions no photo can need. One old transaction stops it everywhere, and a bloated file does not shrink by itself.
- `40001` and `40P01` mean "again, from the beginning".

**Next:** L13. All this time we have trusted one sentence: "once it says committed, it stays". But the new row versions sit in memory, and memory forgets when the power fails. The next lecture pulls the plug, for real, and looks at what brings the data back.

## Reading

- PG Ch 13 *Concurrency Control* (read before Lab 7).
- DSC Ch 18 *Concurrency Control*.
- In this repository: [Advanced isolation anomalies](../../../../08_SQL/13_Transactions_ACID.md#part-2-advanced-isolation-anomalies), a compact reminder with the optimistic version-column technique. After Sheet 5, practise with the [production scenarios](../../../../08_SQL/38_RealWorld_Production_Scenarios_Part1.md).

Chapter numbers and titles were checked on 2026-12-10 against the book's own slide page and the PostgreSQL 17 manual; the explanations in this lecture are this course's own, not the books'.
