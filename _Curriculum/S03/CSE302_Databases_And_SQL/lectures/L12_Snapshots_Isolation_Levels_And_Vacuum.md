> **Navigation**: [← B3-DB syllabus](../README.md) · Week 12 · Previous: [L11](L11_Transactions_Serialisability_And_Locking.md) · Lab: [Lab 7](../labs/LAB7_Transactions.md) · Exercises: [Sheet 5](../exercises/SHEET5_Transactions.md)

# L12 — Transactions II: Snapshots, Isolation Levels and Vacuum

| | |
| --- | --- |
| **Why this matters** | Predict what each transaction can see and which wrong results a snapshot still permits. |
| **What you can do afterwards** | (1) explain how a database keeps several versions of a row, and read them from the page; (2) decide by hand which version a transaction sees; (3) predict what happens at each isolation level; (4) recognise write skew, the wrong result that snapshots cannot prevent, and prevent it in three ways; (5) explain what SERIALIZABLE does in PostgreSQL, and why it sometimes cancels an innocent transaction; (6) explain why a table can grow although its data does not, and find the culprit; (7) write a retry loop that is really correct. |
| **You need** | [L11](L11_Transactions_Serialisability_And_Locking.md) (serialisable, conflict graph, locks), L07 (pages) |
| **Reading** | DSC Ch 18 *Concurrency Control*; PG Ch 13 *Concurrency Control* |
| **Time and route** | Two sittings of about 90 minutes: Part 1 is sections 1–7, Part 2 is sections 8–16. Sections 1–7 trace visibility. Sections 8–13 cover anomalies and retries. Sections 14–18 cover vacuum and choices. Use Lab 7 and Sheet 5. |
| **Verified on** | PostgreSQL 17.4, Python 3.13. The course server has automatic vacuum switched off, so that you can watch every step yourself. All numbers come from [`../labs/lab7/demo_l12.py`](../labs/lab7/demo_l12.py); the command is given in each section. |

## Before you start

[L11](L11_Transactions_Serialisability_And_Locking.md) defines serialisability. [L07](L07_Storage_Pages_Rows_And_The_Buffer_Manager.md) explains a page and its row versions.

## The big picture

**The whole lecture in five sentences.** PostgreSQL does not overwrite a row; it writes a new version and keeps the old one. A reader gets a kind of photograph and sees the versions that belong to it, so an ordinary SELECT can read while another transaction updates the same row. Explicit row locks and conflicting table locks can still cause waits. How often a new photograph is taken is what you choose with the isolation level. Photographs prevent many wrong results but not all of them, and the most treacherous one is called write skew. The old versions have to be cleared away at some point, and one forgotten session can prevent that for the whole database.

```mermaid
flowchart LR
    A["Row versions"] --> B["Visibility snapshot"]
    B --> C["Concurrent writes"]
    C --> D["Retry or cleanup"]
```

**How to read this diagram.** Read visibility from the snapshot. Then check how writes interact and how long old versions must remain.

---

# Part 1 — Photographs instead of waiting

## 1. The report that invents 400

**The situation.** At the end of the month, a report adds up all balances. While it is running, somebody transfers 400 from account 1 to account 2.

**Before:**

| id | balance |
| --- | --- |
| 1 | 1000 |
| 2 | 1000 |

The total is 2,000, and a transfer does not change that. **Your guess:** what will the report print?

| Step | The report | The transfer | Account 1 | Account 2 |
| --- | --- | --- | --- | --- |
| 1 | reads account 1: **1000** | | 1000 | 1000 |
| 2 | | moves 400, commits | 600 | 1400 |
| 3 | reads account 2: **1400** | | 600 | 1400 |
| 4 | prints **2400** | | | |

(`python demo_l12.py report`)

**What happened?** The report saw the 400 twice: once on account 1, before they left, and once on account 2, after they had arrived. Each of the two numbers was a correct, committed number *when it was read*. They just do not belong to the same moment.

**Could we use locks?** Yes. With what you know from L11, the report could lock every account it reads. Then the total would be right. And every payment in the bank would have to wait until the month-end report is finished. Correct, but nobody would put up with it.

**A better idea.** Think of a photograph of a busy street. The cars have driven on long ago, but in the photo everything fits together, because it was all taken at one moment. If the report could work on such a *photograph* of the data, it would get a correct total, and the traffic could go on.

That is how PostgreSQL does it. Sections 2 to 5 show how.

## 2. Never overwrite: the old version stays

For a photograph of the past to be possible, the past must not be destroyed. So PostgreSQL follows a simple rule: **an update does not overwrite the row. It writes a new version and leaves the old one where it is.**

Let us watch that on the page itself (`python demo_l12.py versions`). Every version carries two notes: which transaction **created** it and which one **ended** it. We number the transactions x0, x1, x2, …

**After the insert by x0:**

| Slot | Balance | Created by | Ended by |
| --- | --- | --- | --- |
| 1 | Asha, 1000 | x0 | – |
| 2 | Ben, 1000 | x0 | – |

**Now transaction x2 sets Asha's balance to 900 and commits.** Guess how many slots there are afterwards.

| Slot | Balance | Created by | Ended by | |
| --- | --- | --- | --- | --- |
| 1 | Asha, 1000 | x0 | **x2** | the old version, now marked as ended |
| 2 | Ben, 1000 | x0 | – | |
| 3 | **Asha, 900** | **x2** | – | the new version |

Three. The update did two things: it put the note "ended by x2" on the old version, and it wrote a new one. The 1,000 is still there, physically, on the page.

**The name.** Working with several versions is called **multi-version concurrency control**, or **MVCC**.

You can ask for the two notes in any table; PostgreSQL calls them `xmin` (created) and `xmax` (ended):

```sql
select xmin, xmax, ctid, * from account;
```

## 3. Roll back without rewriting each row

**The situation.** Transaction x3 sets Asha's balance to 0. Then it changes its mind: `ROLLBACK`. What does the page look like now? Most people guess: slot 4 is removed and the note on slot 3 erased.

| Slot | Balance | Created by | Ended by |
| --- | --- | --- | --- |
| 1 | Asha, 1000 | x0 | x2 |
| 2 | Ben, 1000 | x0 | – |
| 3 | Asha, 900 | x2 | **x3** |
| 4 | **Asha, 0** | **x3** | – |

Nothing of the kind. Both are still there. So how does the database know that the 0 does not count?

It keeps a second, tiny list, the **commit log**: one entry per transaction.

| Transaction | Outcome |
| --- | --- |
| x0 | committed |
| x2 | committed |
| x3 | **aborted** |

Whoever finds "x3" on the page looks it up here, reads "aborted", and ignores the note:

- Slot 3 says "ended by x3". x3 was aborted, so the end does not count: **still alive**.
- Slot 4 says "created by x3". x3 was aborted, so this version **never really existed**.

So a rollback does not have to undo anything. It makes one entry in the list, whether one row was changed or a million.

**In short:** the page alone does not tell you what is true. You need the page *and* the fate of the transactions named on it.

## 4. What is in a photograph?

When a reader begins, the server would have to copy all the data to take a real photograph. It does something much cheaper: it writes down **which transactions were finished at this moment**. That is enough, because every version says who created it.

The note has three parts. An example:

| Part | Example | Meaning |
| --- | --- | --- |
| low | 101 | every number below 101 was finished; 101 is the lowest one still at work |
| high | 106 | 106 and above had not started yet |
| running | 101, 104 | in between, these two were still at work |

So 100, 102, 103 and 105 were finished, 101 and 104 were not.

**The name.** This little note is called a **snapshot**.

**Why the list "running"?** Would it not be enough to say "everything below 106 counts"? No, because transactions do not finish in the order in which they started. 101 may be a long job that is still writing while 102 to 105 are long done. Without the list, the reader would suddenly see 101's changes in the middle of its work, as soon as 101 commits.

## 5. Which version do I see?

Now we have everything we need. The rule, in everyday words:

> **You see what was finished when the photograph was taken. Nothing else.**

For a single version that means asking two questions:

| Was its creator finished and committed in the photo? | Was its ender finished and committed in the photo? | Do you see it? |
| --- | --- | --- |
| no | (does not matter) | no: it did not exist yet, or never did |
| yes | no, or nobody ended it | **yes** |
| yes | yes | no: it was already over |

(And of course you always see your own changes.)

**Let us test the rule instead of believing it.** `python demo_l12.py rule` sets up this story:

| Step | Writer 1 | Writer 2 | Reader |
| --- | --- | --- | --- |
| 1 | sets account 1 to 900, not finished | | |
| 2 | | sets account 2 to 1500, **commits** | |
| 3 | | | **takes its photograph** |
| 4 | **commits** | | |
| 5 | | | reads |

There are now two versions of each account. Decide for yourself before you look at the last column:

| Slot | Version | Created in the photo? | Ended in the photo? | Visible? |
| --- | --- | --- | --- | --- |
| 1 | account 1, old: 1000 | yes | **no**, writer 1 was still running | **yes** |
| 3 | account 1, new: 900 | **no** | – | no |
| 2 | account 2, old: 1000 | yes | yes | no |
| 4 | account 2, new: 1500 | yes | no | **yes** |

The program works this out with the rule and then asks the server what the reader really gets: slots 1 and 4. Both agree.

**What people mix up.** Writer 1 *has* committed by now, in step 4. The tempting answer is therefore: "The reader sees 900, it is the newest committed value." No. It is not in the photograph. The reader sees the newest version that was committed **when the photograph was taken**.

Back to the report of section 1: both reads use *one* photograph. The transfer is not in it. The report reads 1000 and 1000, total 2000, and the transfer did not have to wait.

## 6. Who still has to wait?

| | The other one is reading | The other one is writing the same row |
| --- | --- | --- |
| I want to **read** | no waiting | **no waiting**, I get the old version |
| I want to **write** | **no waiting**, I write a new version | waiting, as in L11 |

Compare this with L11, section 9: with simple locks, all fields except the first would mean waiting. Here only one is left, two writers on the same row. (`python demo_l12.py readonly` shows it: one session has changed every row and not committed, and others read the old sum of 2,000 at once.)

That is the great advantage of MVCC, and the reason why nearly all large databases use it in some form.

## 7. When is the photograph taken? The first two isolation levels

One question is still open: a transaction consists of several statements. One photograph for all of them, or a new one for each? PostgreSQL lets you choose. The choice is called the **isolation level**.

| Level | A new photograph… |
| --- | --- |
| **READ COMMITTED** (the default) | for **every statement** |
| **REPEATABLE READ** | once, at the **first statement**, kept until the end |

The same three steps at both levels (`python demo_l12.py repeat`):

| Step | What happens | READ COMMITTED | REPEATABLE READ |
| --- | --- | --- | --- |
| 1 | A reads account 1 | 1000 | 1000 |
| 2 | B sets it to 300 and commits | | |
| 3 | A reads account 1 again, in the same transaction | **300** | **1000** |
| 4 | A commits and reads in a new transaction | 300 | 300 |

Step 3 is the difference. If the same question gives two different answers within one transaction, that is called a **non-repeatable read**. Now the second level's name makes sense.

**And the report?** It ran two statements. At READ COMMITTED each got its own photograph, and the two did not fit together. The repair is one line at the beginning:

```sql
begin transaction isolation level repeatable read;
```

**Part 1 in short**

- An update writes a new version; the old one stays, marked as ended.
- A rollback only makes an entry in the commit log.
- A snapshot is a note of who was finished at a certain moment. You see a version if its creator was finished then and its ender was not.
- Readers and writers do not wait for each other.
- READ COMMITTED: a photo per statement. REPEATABLE READ: a photo per transaction.

🔬 **Section Challenge — Versions and photographs**

**Challenge 1 (Apply the rule):** A row has two versions: the first created by 50 and ended by 70, the second created by 70. The snapshot: low 65, high 80, running {65, 70}. By now, 70 has committed. Which version does the reader see? And if 70 had been aborted instead?

**Challenge 2 (Explain):** A colleague is worried: "I rolled back a transaction that had changed two million rows, and it took no time at all. Did it work?" Reassure them.

<details><summary>Answer</summary>

**1.** Version 1: its creator, 50, is below 65, so it was finished. Its ender, 70, is in the list "running", so it was not finished in the photo. Created yes, ended no: **visible**. Version 2: created by 70, not finished in the photo: not visible. That 70 has committed *since* makes no difference. Had 70 been aborted, the answer would be the same, version 1, but for another reason: then the end does not count at all.

**2.** It worked. The two million new versions are still on the pages, but each of them says "created by your transaction", and the commit log says "aborted". Everybody ignores them. Later, vacuum clears them away (section 14). Only one entry had to be written to undo two million changes.

</details>

---

# Part 2 — What photographs cannot do

## 8. An old photograph, and I want to write

**The situation.** Asha's two withdrawals from L11 once more, now at REPEATABLE READ. Both sessions have a photograph that says 1,000.

| Step | A (100) | B (200) | Really in the table |
| --- | --- | --- | --- |
| 1 | reads 1000 | reads 1000 | 1000 |
| 2 | writes 900, commits | | 900 |
| 3 | | wants to write 800 | 900 |

What should the database do in step 3? It could let B write 800: then we have a lost update. It could quietly use 900 instead: but B has calculated its 800 itself, and the database cannot know how.

So it does the only honest thing (`python demo_l12.py lostrr`):

```text
ERROR 40001: could not serialize access due to concurrent update
```

**What the message means.** "You want to change a row that has been changed since your photograph. Your photograph is too old. Take a new one and think again." The rule behind it is called **first updater wins**.

**This is not a malfunction.** It is the database telling you, in time, what it kept silent about in L11. And this is what B does:

| Step | B |
| --- | --- |
| 4 | `rollback` |
| 5 | begins again from the start: reads **900** |
| 6 | writes 700, commits ✓ |

So whoever uses REPEATABLE READ and writes must be prepared to repeat. How to do that properly is the subject of section 13.

## 9. A strange thing at READ COMMITTED

What does READ COMMITTED do in the same place? An `UPDATE` there does not fail. It waits, then looks at the *new* version of the row, checks its condition once more, and goes on. That is why `balance = balance - 200` gave the right result in L11.

Usually that is what you want. But look at this case (`python demo_l12.py recheck`). Two web pages have hits:

| page | hits |
| --- | --- |
| 1 | 9 |
| 2 | 10 |

A adds 1 to both and has not committed yet. B wants to delete *all pages with exactly 10 hits*. There is one such page before A's change (page 2), and one after it (page 1). **Your guess:** how many does B delete?

| Step | What B does | Page 1 | Page 2 |
| --- | --- | --- | --- |
| 1 | looks for 10 hits in its photograph | 9: **not a candidate** | 10: candidate |
| 2 | page 2 is locked by A, so B waits | | |
| 3 | A commits. Now the table holds | 10 | 11 |
| 4 | B looks again at the row it waited for | not looked at again! | 11: no longer fits |
| 5 | deleted: | | **0 rows** |

Zero! At every moment there was a page with 10 hits, and B did not find any.

**The actual problem:** B looked for its candidates with the old photograph and checked only the row *it had to wait for* against the new state. So one statement used two different moments.

At REPEATABLE READ, B gets error `40001` here instead, and after a retry it finds page 1.

**In short:** READ COMMITTED is fine when you pick rows by a key (`where id = 2`). Be careful when the condition is about a value that others are changing at the same time (`where hits = 10`).

## 10. Write skew: everybody is right, and the result is wrong

Now to the most treacherous of all.

**The situation.** A hospital has a rule: *at least one doctor must be on call.* Tonight there are two:

| name | on_call |
| --- | --- |
| Mira | yes |
| Noah | yes |

Both feel ill, and both open the app in the same minute to sign off. The app is careful. It first counts how many are on call, and lets you go only if there are at least two. Everything runs at REPEATABLE READ (`python demo_l12.py skew`).

| Step | Mira's session | Noah's session |
| --- | --- | --- |
| 1 | counts: 2 on call | |
| 2 | | counts: 2 on call |
| 3 | 2 is enough. Sets **Mira** to "no", commits ✓ | |
| 4 | | 2 is enough. Sets **Noah** to "no", commits ✓ |

**After:**

| name | on_call |
| --- | --- |
| Mira | no |
| Noah | no |

Nobody is on call. And there was no error.

**Look for the culprit.**

- Was it a lost update? No. Mira's session changed Mira's row, Noah's session changed Noah's. *No row was written twice*, so "first updater wins" had no reason to step in.
- Was it a phantom? No. No row appeared or disappeared.
- Was a photograph wrong? No. Both were perfectly correct.
- Did one of the sessions break the rule? No. Each of them alone keeps it.

**Use the test from L11**, the conflict graph. Who must have been first?

| Mira's session… | …Noah's session | So, in a one-after-the-other story |
| --- | --- | --- |
| read "Noah is on call" | changed that afterwards | Mira must come before Noah |
| changed "Mira is on call" afterwards | read it | Noah must come before Mira |

```mermaid
flowchart LR
    M["Mira's session: counts both, changes her own row"] -->|"read Noah's row before it was changed"| N["Noah's session: counts both, changes his own row"]
    N -->|"read Mira's row before it was changed"| M
```

**How to read this diagram.** An arrow means "must come first". Here both arrows come from the same kind of event: one session *read* something that the other changed *afterwards*. Walk along them and you go round in a circle, so there is no one-after-the-other story. If the two had really signed off one after the other, the second would have counted 1 and stayed. The thing to notice: because of the photographs, neither of them noticed anything.

**The name.** This is **write skew**: two transactions read the same facts, decide, and write *different* rows, so that together they break a rule that each of them has kept.

An arrow of this kind, "I read it, you changed it afterwards", is called an **rw-dependency**. We will need the word in section 12.

**Where it hides.** The pattern is always: *read several rows, decide, write something else.*

| Where | What is read | What is written | The broken rule |
| --- | --- | --- | --- |
| booking a room | "no booking at 10 o'clock" | a new booking | one booking at a time |
| two accounts, one credit limit | both balances | one of the balances | the sum must not fall below zero |
| administrators | "there are two" | one loses the right | at least one must remain |

## 11. Three ways to prevent write skew

**Way 1: lock everything your decision depends on.** The decision depended on *both* rows, so both sessions read them with `for update`, this time even at READ COMMITTED:

| Step | Mira's session | Noah's session |
| --- | --- | --- |
| 1 | counts `for update`: 2, both rows locked | |
| 2 | | counts `for update` … **waits** |
| 3 | signs off, commits | |
| 4 | | the count comes back: **1**. Noah stays ✓ |

The wait in step 2 is exactly what was missing before. But remember the phantom from L11: this works only with rows that *exist*. If the decision rests on "there is no booking", there is nothing to lock. Then lock a row that stands for the question (the room), or use one of the other ways.

**Way 2: a constraint that makes the bad state impossible.** For the room there is an exclusion constraint against overlapping times, for a user name a unique key (L06). This is the strongest way, because no program can forget it. It is possible only if the rule can be written as a constraint.

**Way 3: isolation level SERIALIZABLE.** The same two sessions without any lock, only with the higher level:

| Step | Mira's session | Noah's session |
| --- | --- | --- |
| 1 | counts: 2 | counts: 2 |
| 2 | signs off, commits ✓ | |
| 3 | | signs off, wants to commit: **error 40001** |
| 4 | | repeats from the start: counts 1, stays ✓ |

The server has noticed that the two together do not work. How?

## 12. How SERIALIZABLE notices

One could lock everything that is read. Then readers and writers would wait for each other again, and the advantage of the photographs would be gone. PostgreSQL does something more relaxed.

**Think of a guest book.** Every transaction goes on working with its photograph, and nobody waits any longer than before. But it signs in: "I have read this." Such an entry is called a `SIReadLock`. In spite of its name it blocks nobody.

**When somebody writes something** that another transaction has signed for, the server draws an arrow: *reader must come before writer*, the rw-dependency from section 10.

**Now it would have to look for circles**, which is too much work. A theorem helps (Fekete and others, 2005; stated here without proof): in every circle that can arise with photographs, there is a transaction with *two* such arrows in a row, one coming in and one going out. In the hospital, each doctor has both. So the server watches only for that, and if it looks dangerous, it cancels one transaction with `40001`.

The method is called **serialisable snapshot isolation**, **SSI**.

**What it costs: false alarms.** Every circle contains the pattern, but not every pattern belongs to a circle. The watchdog sometimes barks at the postman. How often depends on how *precisely* the guest book is kept. Two sessions work on two completely different groups of notes; they have nothing to do with each other (`python demo_l12.py innocent`):

| Situation | What was written in the guest book | Session A | Session B |
| --- | --- | --- | --- |
| no index: the whole table is scanned | "I have read **the whole table**" | fine | **cancelled, though innocent** |
| index, but 200 rows per group | "I have read **the whole table**" | fine | **cancelled, though innocent** |
| index, 20 rows per group | "I have read **these few pages**" | fine | fine |

The second row surprises many people. The index was used! But the 200 rows are spread over many pages, and to save memory the server shortens a long list to "the whole table".

**In short:** SERIALIZABLE works well with short transactions that read few rows through an index, and badly with large scans. And *everybody* who touches the data must use it: a session at READ COMMITTED does not sign the guest book, and then the protection has a hole.

## 13. Which level prevents what? And how to repeat properly

This table is not copied from a book. For every field, two sessions really tried to produce the wrong result (`python demo_l12.py matrix`):

| What can go wrong | READ COMMITTED | REPEATABLE READ | SERIALIZABLE |
| --- | --- | --- | --- |
| **dirty read**: seeing something not yet committed | prevented | prevented | prevented |
| **non-repeatable read**: the same row, two answers | happens | prevented | prevented |
| **phantom**: the same question, a new row | happens | prevented | prevented |
| **lost update**: read, compute, write | happens | error 40001 | error 40001 |
| **write skew** | happens | **happens** | error 40001 |

**Two warnings.** This is PostgreSQL. The same names mean something a little different in other databases; the SQL standard, for example, allows phantoms at REPEATABLE READ. If you change databases, test again. And "error 40001" is not the same as "prevented": it is a request to *you* to repeat.

**The correct way to repeat:**

```python
import random, time
import pgcourse as pg

def in_transaction(session, level, work, attempts=8):
    """Run work(session) in a transaction; repeat all of it when the server asks for that."""
    for n in range(attempts):
        session.run("begin transaction isolation level " + level)
        try:
            result = work(session)            # reads, decides, writes: everything from the start
            session.run("commit")             # the error may come only here!
            return result
        except pg.PgError as e:
            session.run("rollback")
            if e.sqlstate not in ("40001", "40P01"):
                raise                         # a real error: do not hide it
            time.sleep(random.uniform(0, 0.01 * 2 ** n))
    raise RuntimeError("gave up after %d attempts" % attempts)
```

Four details, and for each the mistake that people make:

| Detail | The common mistake | What happens then |
| --- | --- | --- |
| `commit` is inside the `try` | it stands after it | at SERIALIZABLE the error often comes only at commit, and nobody catches it |
| `work` reads everything again | the values from the first attempt are kept | a lost update, with extra steps |
| only `40001` and `40P01` are repeated | every error is repeated | a violated constraint is violated again, eight times |
| nothing in `work` reaches the outside world | `work` sends an e-mail | the customer gets one for each attempt. Send it after the commit |

The short random pause keeps two transactions that have just collided from colliding again in step.

🔬 **Section Challenge — What can still go wrong?**

**Challenge 3 (Diagnose):** A shop accepts an order if the customer's open orders add up to less than 500. Two orders of 300 arrive at once, and both are accepted. Which anomaly is it? Does REPEATABLE READ help? Does `select … from orders where customer = 7 for update` help if the customer has no open orders?

**Challenge 4 (Think):** Both doctors have signed off, at REPEATABLE READ. Now a third session at REPEATABLE READ asks who is on call. Can it see "nobody"?

<details><summary>Answer</summary>

**3.** Both read the orders, decide, and insert a *new* row: **write skew**. REPEATABLE READ does not help, since no row is written twice. The `for update` does not help if there are no orders, because then there is nothing to lock. Good ways: lock the customer's row (it always exists) and add up after that; or SERIALIZABLE with a retry.

**4.** Yes. Once both have committed, "nobody" is the truth, and a photograph shows it faithfully. A photograph guarantees that you see *one real moment*. It does not guarantee that the moment obeys your rules. That is the job of those who write.

</details>

## 14. Somebody has to clean up: vacuum

You may have been wondering since section 2: if every update writes a new version and nothing is overwritten, does the table not grow forever?

**The situation.** A table has 1,000 rows on 5 pages. We update all rows. Now there are 1,000 current versions and 1,000 dead ones. After the next update, 2,000 dead ones…

**The cleaner** is called `VACUUM`. It goes through the table and removes versions that *nobody can need any more*. Which are those? A version that was ended before the **oldest photograph still in use**. All photographs after that do not show it.

(In a normal server, a background process called autovacuum does this by itself. On the course server it is switched off.)

**An experiment.** We update all 1,000 rows fifty times, and vacuum after *every* round. Once without anybody else, and once while some session somewhere has an old transaction open and does nothing. Your guess? (`python demo_l12.py vacuum`)

| | Pages before | Pages after 50 rounds |
| --- | --- | --- |
| nobody else | 5 | **10** |
| one old, idle transaction | 5 | **226** |

**The first row is healthy.** Ten pages are room for the 1,000 current versions and for one round of dead ones. The space is used again and again.

**The second row is a disaster.** The table is 45 times as large, and the vacuum ran fifty times! It did not remove *anything*, because the old photograph might still need each of these versions. The idle session will probably never look at this table again. But vacuum cannot know that.

**In short:** one forgotten open transaction can make every table of the database grow.

## 15. And when the culprit is gone?

The idle session ends. What happens to the 226 pages?

| What we do | Pages | Explanation |
| --- | --- | --- |
| vacuum again | **226** | the dead versions are gone, but the file does not become shorter |
| 50 more rounds of updates | **226** | the free space inside is being used: it does not grow any more |
| `vacuum full` | **5** | writes the table anew, but **locks everybody out** while it does |

**What people mix up.** The file may remain large after `VACUUM` has reclaimed space for future rows. Ordinary vacuum can return pages to the operating system when it truncates empty pages at the end of the file.

**Why does it matter?** Every query that reads the whole table now reads 226 pages instead of 10. "The database gets slower every week, and we have not changed anything" is very often this.

**How to find the culprit:**

```sql
select pid, state, now() - xact_start as open_for, left(query, 50) as last_query
from pg_stat_activity where backend_xmin is not null order by xact_start;
```

The session at the top has the oldest photograph.

**One more job of vacuum.** Transaction numbers have 32 bits and are used in a circle. After about two billion transactions, an old number would suddenly look like one from the future, and its rows would become invisible. So vacuum marks very old rows as *frozen*, "visible to everybody, for ever". If vacuum is held up for too long, the database first warns and finally refuses to write, to protect your data. (Not tried here: it would take billions of transactions.)

## 16. Which level should I take?

| Your transaction… | Good choice | Why |
| --- | --- | --- |
| changes rows picked by key, with the arithmetic in SQL | READ COMMITTED | one statement, one photograph, and the row lock does the rest |
| reads, thinks, then writes the *same* row | READ COMMITTED with `for update`, or REPEATABLE READ with a retry | the gap is closed, or you are told about it |
| is a report made of several queries | REPEATABLE READ, `read only` | one moment for everything, and no retry needed, because it writes nothing |
| checks a rule across *several* rows, then writes | a constraint if possible; else lock what the decision depends on; else SERIALIZABLE with a retry | write skew |

**What people mix up.** Choose the isolation level for the invariant you need to protect. If you use serialisable transactions, plan for retryable errors. A lower isolation level can leave correctness to application logic.

## 17. What goes wrong in practice

| What you notice | What is behind it | How to find it | What to do |
| --- | --- | --- | --- |
| Two figures in one report do not fit together | a new photograph for each statement | commit something between the report's queries | REPEATABLE READ (section 7) |
| Users now and then see `could not serialize access` | nobody repeats | search the log for `40001` | section 13 |
| A rule is broken about once a month | write skew | look for "read several, decide, write one" and step it through with two sessions | section 11 |
| Tables grow, the data does not | an old open transaction | the query of section 15; also forgotten replication slots and prepared transactions | end it; set `idle_in_transaction_session_timeout` |
| `vacuum` ran and the file is as large as before | it makes space reusable, not smaller | watch the size during the next updates | usually nothing; `vacuum full` only in a maintenance window |
| SERIALIZABLE cancels far too much | the guest book is kept coarsely | `pg_locks` with mode `SIReadLock` on whole tables | better indexes, shorter transactions |
| In tests all is well, in production not | tests run one client at a time | two sessions, step by step, as in this lecture | make such tests part of your project (Lab 7 shows how) |

## 18. The lecture on one page

- **Versions.** An update writes a new version and marks the old one as ended. A rollback only notes "aborted".
- **Photograph.** A snapshot says who was finished at a certain moment. You see a version if its creator was finished then and its ender was not. So readers and writers do not wait for each other.
- **Levels.** READ COMMITTED takes a photo per statement, REPEATABLE READ one per transaction, and it refuses to overwrite what changed after the photo.
- **The hole.** Write skew: two read the same, decide, and write different rows. Lock what the decision depends on, use a constraint, or use SERIALIZABLE.
- **SERIALIZABLE** keeps a guest book of what was read and cancels suspicious transactions, sometimes innocent ones.
- **Repeat** after `40001` and `40P01`: all of it, from the first read, with the commit inside the `try`.
- **Clean-up.** Vacuum removes versions no photograph needs. One old transaction stops it everywhere.

**Can you explain it?** Why can PostgreSQL abort a transaction without rewriting each of the row versions it created? Why does the reader in section 5 not see the 900, although it has been committed? Tell the doctors' story and say why neither a lost update nor a phantom explains it. Why does a table stay large after vacuum, and why is that usually all right?

**Next:** L13. All the time we have trusted one sentence: "once it says committed, it stays". But the new versions are first of all in memory, and memory forgets everything when the power fails. In the next lecture we pull the plug.

## Common misconceptions

Snapshot isolation can permit write skew when writers touch different rows. A repeatable view is a property of each reader. The shared invariant is a property of the combined outcome.

## Key terms

MVCC stores multiple row versions. Write skew is an incompatible outcome from separate writes after overlapping reads. Vacuum reclaims versions that can no longer be seen.

## Self-test

Predict the result before opening the answers.

1. When does PostgreSQL READ COMMITTED take a new read snapshot?
2. Can two UPDATEs of the same row still wait with MVCC?
3. An old snapshot can still see a tuple version. May VACUUM remove it?
4. Why can two doctors both go off call under snapshot isolation?
5. What do you do after SQLSTATE `40001`?
6. Does ordinary vacuum always reduce the file's size?

<details><summary>Worked answers</summary>

1. At the start of each ordinary query.
2. Yes. Row versions for readers do not eliminate write conflicts.
3. No. It must remain until no relevant snapshot can see it.
4. Each sees the other as on call and updates only their own row.
5. Abort and retry the whole transaction with fresh reads.
6. No. It can make space reusable inside the file without shrinking it.

</details>

## Reading

- PG Ch 13 *Concurrency Control* (before Lab 7).
- DSC Ch 18 *Concurrency Control*.
- In this repository: [Advanced isolation anomalies](../../../../08_SQL/13_Transactions_ACID.md#part-2-advanced-isolation-anomalies), a short reminder, also with the technique of a version column.

Chapter numbers and titles were checked on 2026-12-10 against the book's own slide page and the PostgreSQL 17 manual; the explanations here are this course's own.
