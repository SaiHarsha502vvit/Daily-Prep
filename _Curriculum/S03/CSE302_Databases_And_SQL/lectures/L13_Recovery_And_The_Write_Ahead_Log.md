> **Navigation**: [← B3-DB syllabus](../README.md) · Week 13 · Previous: [L12](L12_Snapshots_Isolation_Levels_And_Vacuum.md) · Lab: [Lab 8](../labs/LAB8_Crash_Recovery.md) · Exercises: [Sheet 6](../exercises/SHEET6_Recovery_And_Distribution.md) · Next: [L14](L14_Beyond_One_Machine.md)

# L13 — Recovery: the Write-Ahead Log

| | |
| --- | --- |
| **Why this matters** | Track which facts are durable and predict what a restart can recover. |
| **What you can do afterwards** | (1) say what is in memory, in the log and on disk at each moment of a transaction, and what a power failure leaves; (2) explain why "write the pages at commit" is too slow and not even safe, and why "never write unfinished pages" does not work; (3) state the write-ahead rule and the reason for it; (4) explain log records, LSNs and the page LSN, and why redo can be repeated without harm; (5) trace analysis, redo and undo on a small log by hand, including a second power failure during recovery; (6) explain what PostgreSQL does differently (no undo, full-page images) and show it with `pg_walinspect`; (7) say exactly what you can lose with `synchronous_commit = off`; (8) make a base backup, restore to a point in time, and compute RPO and RTO for a backup plan. |
| **You need** | [L07](L07_Storage_Pages_Rows_And_The_Buffer_Manager.md) (pages, the buffer pool, dirty pages), [L11](L11_Transactions_Serialisability_And_Locking.md) (what a transaction promises), [L12](L12_Snapshots_Isolation_Levels_And_Vacuum.md) (row versions). B3-OS [L10](../../../S04/CSE401_Operating_Systems/lectures/L10_File_System_Implementation_And_Crash_Consistency.md) (journaling, `fsync`) helps but is not required. |
| **Reading** | DSC Ch 19 *Recovery System*; PG Ch 28 *Reliability and the Write-Ahead Log* |
| **Time and route** | Three sittings of about 90 minutes: Part 1 is sections 1-8, Part 2 is sections 9-11, Part 3 is sections 12-17. Sections 1–8 derive write-ahead logging. Sections 9–11 trace ARIES. Sections 12–17 compare PostgreSQL and backups. Use Lab 8. |
| **Verified on** | PostgreSQL 17.4 on Windows 11, Python 3.13, started by `pgcourse.py` (8 kB pages, data checksums, autovacuum off). Every table and number below is printed by [`../labs/lab8/demo_l13.py`](../labs/lab8/demo_l13.py); the command is named in each section. Parts marked SIMULATION run on a small made-up disk, not on PostgreSQL. |

## Before you start

[L07](L07_Storage_Pages_Rows_And_The_Buffer_Manager.md) defines dirty pages. [L12](L12_Snapshots_Isolation_Levels_And_Vacuum.md) explains when row versions are visible.

## The big picture

**The whole lecture in five sentences.** A database keeps most of its work in memory, so a power failure destroys it; the only things that survive are what was written to disk. If we wrote every change to its page immediately we would be slow and could still be left with half a transaction, so we do not. Instead every change is first described in a **log** that is written ahead of the page, and the log is enough to redo what was lost and undo what must not stay. Recovery is three passes over that log (analysis, redo, undo) that can themselves be interrupted and repeated without harm. Backups are the same idea stretched over days: an old copy of the files plus all the log written since.

```mermaid
flowchart LR
    A["Dirty memory page"] --> B["Durable log record"]
    B --> C["Checkpoint and data files"]
    C --> D["Restart result"]
```

**How to read this diagram.** Follow the durable log and data pages separately. They may contain different amounts of recent work at the instant the process stops.

---

# Part 1 — Why a committed row survives a power cut

## 1. Pull the plug

You have written the row. The database said `COMMIT`. Then the power goes. Is the row still there tomorrow?

Let us not argue about it; let us do it. The course server has a command that stops it the way a power failure would: no goodbye, no last write. Before we use it, the program prepares a table `ledger` and runs a **checkpoint** (a moment when the server writes out everything it holds; the next sections explain it). Then three things happen:

1. row 1 is inserted and committed;
2. a second connection starts a transaction, inserts row 2, and **does not commit**;
3. row 3 is inserted and committed.

Before pulling the plug, the program looks at the page that holds these rows. Try to guess first: is the page, as changed, already in the table's file on disk?

```text
$ python demo_l13.py crash
page 0 of the ledger table is dirty in memory (not yet written to its file): yes
log is on disk up to the newest change of that page: t
the last checkpoint is older than that change: t
```

It is **not** on disk. The page lives only in memory ("dirty" means: changed since it was last written). Rows 1 and 3 are committed, and the only place they exist is a block of memory that is about to disappear. Now the plug is pulled and the server is started again:

| id | note |
| --- | --- |
| 1 | committed, alone |
| 3 | committed, after the open one started |

Both committed rows are back. Row 2, whose transaction never committed, is not. The same run printed what the server said while it started:

```text
LOG: database system was not properly shut down; automatic recovery in progress
LOG: redo starts at <position>
LOG: redo done at <position>
```

and two more facts: *redo starts at the redo point of the last checkpoint: yes*, and *redo ends where the log ends: yes*.

**This is a surprise.** The page with rows 1 and 3 was never written, yet the rows came back. Something else must have been on disk: a record of what had been done. That "something else" is the **write-ahead log** (WAL), and it is what this whole lecture is about. The server read it from the last checkpoint to its end ("redo starts ... redo done") and did the changes again.

One more line of the same run deserves a second look: *row versions physically on page 0 after the restart: 3, rows a query sees: 2*. Row 2 is on the page after recovery, but nobody sees it. We come back to this in section 12.

**The questions for the rest of Part 1.** Why was the page not written at commit? What exactly is in the log? Why is the log enough? We will build the answer in small steps, always with the same three places in mind.

## 2. Three places: memory, log, disk

Every change passes through three places, and a power failure treats them differently.

| Place | What it holds | After a power failure |
| --- | --- | --- |
| **Memory** (the buffer pool of L07) | the newest version of every page that was used lately | **gone** |
| **The log** (a file that is only ever appended to) | a description of every change | what was **flushed** to disk stays; the part still in memory is gone |
| **The data files** (the pages on disk) | the version of each page as of its last write | stays, but may be old |

Hold on to the word **flushed**. When a program writes to a file, the operating system usually keeps the bytes in its own cache first; they are on disk only after `fsync` (B3-OS L10). So "written" and "durable" are two different things, and the database must say which one it means each time.

Now the problem in one sentence: *after a power failure, memory is empty, the data files are old, and the transaction that the user was told about must still be there.*

**In short:** memory is fast and forgets; the disk is slow and remembers; recovery is the art of making the disk remember enough.

## 3. The first idea that does not work: write the pages when you commit

The most obvious rule: when a transaction commits, write all the pages it changed to disk, then answer "committed". If the answer comes after the pages are on disk, nothing is lost. This rule has a name, **force** (the pages are *forced* to disk at commit). Let us look at it twice, once for cost and once for safety. Both numbers come from a SIMULATION on the small disk that you also use in Lab 8 (`python demo_l13.py force`).

**Cost.** 100 small transactions each add 1 to a counter on the same page. With force, every commit writes the page:

| Policy | Page writes for 100 commits on one page |
| --- | --- |
| force | 100 |
| no force (write the page once, later) | 1 |

A busy table has hot pages that change thousands of times a second. Forcing means one slow disk write per commit instead of one per many commits. That alone is a reason to look for something better.

**Safety.** Now a transfer of 30 from account A (page 1) to account B (page 2). Before: A = 100, B = 50, the sum is 150. At commit, force writes page 1, then page 2. The power fails between the two writes:

```text
$ python demo_l13.py force
transfer of 30 from A (page 1) to B (page 2), power fails between the two page writes
on disk afterwards: A = 70, B = 50, sum = 120 (before: 150, after a correct transfer: 150)
```

Thirty units have vanished, and there is no way to see this from the disk alone. Atomicity ("all or nothing", L11) is broken because the disk cannot be changed in two places at the same instant.

It gets worse. Even **one** page can be cut in the middle: a database page is 8 kB, a disk may promise atomic writes only for 512 bytes or 4 kB. The simulated disk can show that too:

```text
a page write cut off in the middle: page 0 is torn: its checksum does not match
```

A page that is half old and half new is a **torn page**. Remember it; section 12 shows what PostgreSQL does about it.

**In short:** writing the data pages at commit is slow and cannot make a multi-page change atomic. Something that can be written in *one* step must describe the change.

## 4. The second idea that does not work: never write unfinished pages

There is also a rule for the other end. Suppose a page is changed by a transaction that has not committed yet, and the buffer pool is full and wants the frame back. If the pool writes the page to disk now, the disk holds a change that may never be committed. After a power failure, nobody knows that it is there. The rule "never write a page that contains uncommitted changes" avoids that, and is called **no steal** (the buffer pool may not *steal* a frame from an unfinished transaction).

Why would that be a problem? Think of a transaction that changes 10,000 pages (an import, a big `UPDATE`), and a buffer pool of 1,000 frames. With no steal, the pool cannot hold what the transaction has dirtied. The transaction would have to be refused, or all other work would stop.

So there are two yes/no questions, and four combinations. Let us walk through them as four little stories (`python demo_l13.py combos`). The setting is always the same: transaction T1 moves 30 from A to B and commits; transaction T2 changes C from 10 to 99 and is still running; the pool is small, so it would like to write C's page; then the power fails. After recovery we want **A = 70, B = 80, C = 10**.

- **Force, no steal.** At commit T1's pages are written; the unfinished page of C is never written. The disk is exactly right and recovery has **nothing** to do. (This is the safe and the slow corner. It still has the half-transaction problem of section 3, if the power fails during the commit writes.)
- **Force, steal.** T1's pages are written at commit; the pool also wrote C's page early. The disk shows C = 99, a change of a transaction that never committed. Recovery must **undo** it.
- **No force, no steal.** Nothing is written until later. After the crash the disk shows A = 100 and B = 50: the committed transfer is missing. Recovery must **redo** it.
- **No force, steal.** Both problems at once: the committed transfer is missing and an uncommitted change is present. Recovery must **redo and undo**.

| Commit writes the pages? | Pool may write unfinished pages? | Disk after the crash (A / B / C) | Verdict | Recovery needs |
| --- | --- | --- | --- | --- |
| force | no steal | 70 / 80 / 10 | correct | nothing |
| force | steal | 70 / 80 / 99 | C is 99, must be 10 | undo |
| no force | no steal | 100 / 50 / 10 | A and B are old | redo |
| no force | steal | 100 / 50 / 99 | A, B old and C wrong | redo and undo |

**Why the bottom-right corner anyway?** It is the only corner that is both fast (no force: pages are written when convenient) and flexible (steal: any page may leave the pool when the pool needs space). Nearly every serious database lives there, and pays with a recovery that can both redo and undo. The rest of the lecture is how to pay that price.

**Do not mix these up.** "Force" and "steal" say what the *buffer pool* may do. "Redo" and "undo" say what *recovery* must do afterwards. No force creates the need for redo; steal creates the need for undo.

**In short:** force makes commit slow, no steal makes big transactions impossible; give both up and recovery must be able to redo the committed and undo the unfinished.

## 5. The diary: write the log first

Redo needs to know what the committed transaction did. Undo needs to know what the unfinished one changed, including **what was there before**. Neither is on the disk pages. So we keep a diary, the **log**: a file in which we only ever append, one record for every change, written in one sequential stream. Appending to the end of a file is the cheapest thing a disk does, and one flush of the log can make many changes durable at once.

A record for "T1 sets C from 10 to 99" must hold the transaction, the page, and **both** values: the new one for redo, the old one for undo.

Now the question that matters: **in which order do the log record and the changed page reach the disk?** Take the unfinished T2 of the previous section. The buffer pool steals the frame and writes the page of C (C = 99) to disk. The power fails right after that. Compare two orders (SIMULATION, `python demo_l13.py walorder`):

| Order | On disk when the power fails | After recovery | Verdict |
| --- | --- | --- | --- |
| page first, then the log record | C = 99, log empty | C = 99 | wrong: the old value 10 is nowhere |
| log record first, then the page | C = 99, log: T1 C 10 -> 99 | C = 10 | correct: undo reads the old value from the log |

If the page gets to the disk first, there is a moment when the disk holds a change that nothing describes, and if the power fails then, nobody can undo it. The fix is a rule with a name, the **write-ahead rule**:

> **A changed page may be written to disk only after the log record that describes the change is on disk.**

(And, for durability: a transaction may be called committed only after its commit record is on disk.) The buffer manager of L07 enforces it: every page remembers the position in the log of its latest change; before writing the page the manager makes sure the log is flushed at least that far. In PostgreSQL you can check the rule on a real page, as the L07 demo `walrule` does; Lab 8 makes the simulated disk count every violation.

```mermaid
sequenceDiagram
    participant U as User
    participant M as Memory (buffer pool)
    participant L as Log on disk
    participant D as Data pages on disk
    U->>M: change C from 10 to 99
    M->>M: page changes, log record is in the log buffer
    Note over M,L: the write-ahead rule: log before page
    M->>L: flush the log up to this record
    M->>D: later: write the page (steal is now safe)
    U->>M: commit
    M->>L: flush the commit record
    L-->>U: committed (durable)
```

**How to read this diagram.** Time runs downwards. The user's change goes to memory only; at the same time its description enters the log buffer. When the pool wants to write the page, the log is flushed first (the note); the page may follow whenever it likes. At commit, only the log is flushed, never the data pages, and only then does the user hear "committed". The thing to notice: the data pages are written *late* and the log *early*, and the log is the only place where durability is decided.

**In short:** log first, page later; commit means "the log is on disk".

## 6. A record, a number, and why redo may be repeated

The log is a numbered list. The number of a record is its **log sequence number (LSN)**; it only grows, and it is the position in the stream. A record looks like this (this is the shape used in the lab):

| LSN | transaction | what | page | change | previous record of this transaction |
| --- | --- | --- | --- | --- | --- |
| 90 | T3 | update | P1 | A + 2 | 70 |

The last column links the records of one transaction into a chain from the newest to the oldest. Undo will walk this chain.

Now redo. After a crash we replay the log. But we do not know which of the logged changes already reached the disk before the crash (the pool may have written the page long ago). If we apply a change that the page already contains, we do it twice. Is that harmful?

Take a page with A = 100 that has already seen record 5, and three records that add 10, subtract 3 and add 4 to A. Guess: after redoing the three records, what is A? And after redoing **the same three records again**, as would happen if the power failed during recovery? (SIMULATION, `python demo_l13.py twice`.)

```text
$ python demo_l13.py twice
rule: apply every record, whatever the page LSN
  first run:  A = 111, page LSN = 8   (LSN 6 applied; LSN 7 applied; LSN 8 applied)
  second run: A = 122, page LSN = 8   (LSN 6 applied; LSN 7 applied; LSN 8 applied)
```

111 the first time, 122 the second: the same recovery, run twice, gives a different answer. The fix is cheap. Every **page** carries the LSN of the last record applied to it (the **page LSN**), and redo applies a record only if the page has *not yet* seen it:

```text
rule: apply a record only if page LSN < record LSN
  first run:  A = 111, page LSN = 8   (LSN 6 applied; LSN 7 applied; LSN 8 applied)
  second run: A = 111, page LSN = 8   (LSN 6 skipped (page LSN 8); LSN 7 skipped (page LSN 8); LSN 8 skipped (page LSN 8))
```

Now the second run does nothing, because the page itself says "I am up to date up to 8". That property is called **idempotence**: doing it once or many times gives the same result. It is what makes recovery safe to interrupt and run again, which section 10 needs.

**In short:** the page LSN lets redo ask each page "have you seen this?" and skip what it has.

## 7. Commit costs one log flush, and many commits can share it

Commit is now one operation: append a commit record, flush the log. The flush is the slow part (it waits for the disk). If every commit flushed alone, a server doing 1,000 commits a second would need 1,000 flushes a second.

But a flush makes durable *everything* that was appended before it. So a commit that arrives while a flush is already running can wait and ride along in the next one. Eight clients ask to commit at ticks 0, 0, 1, 1, 2, 4, 4 and 5; a flush takes three ticks (SIMULATION, `python demo_l13.py group`):

| Policy | Log flushes |
| --- | --- |
| one flush per commit | 8 |
| group commit | 3 |

The groups were `[0, 1]`, `[2, 3, 4]` and `[5, 6, 7]`: whoever arrives while the disk is busy joins the next group. Nobody is answered before their own commit record is durable, so no promise is weakened; the cost of one flush is shared. This is called **group commit**, and the more concurrent commits there are, the more it saves.

## 8. Checkpoints: do not read the whole log

The log grows forever. If recovery started at its first record, restarting a server after a year would take a year of redo. We need a point from which recovery can start, with the promise "everything older than this is on disk already".

The simple way: stop everything, write all dirty pages, write a note "checkpoint". Then recovery starts at the note. But look at the price: while all dirty pages are written (gigabytes), no transaction may change anything. The server **stops the world**.

The better way is a **fuzzy checkpoint**: transactions keep running while the dirty pages are written. The note is then not "everything is on disk" but a pair of **tables** saved in the log:

- the **transaction table**: which transactions are active, and the LSN of the latest record of each;
- the **dirty page table**: which pages were dirty, and for each the LSN of the **first** change since it was last written (call it its *first LSN*).

The smallest first LSN is a safe place to start redo, because every older change is on disk. Also, the **master record**, a small fixed place on disk, points to the latest finished checkpoint, so that recovery knows where to look.

PostgreSQL does exactly this, with one simplification: its checkpoint writes *all* pages that were dirty when it began (spreading the writes over several minutes), and recovery starts at the log position where the checkpoint began. That is the "redo starts at" line of section 1.

**In short:** a checkpoint does not make the log short; it tells recovery where to begin.

---

# Part 2 — Recovery in three passes

## 9. ARIES: analysis, redo, undo

The recovery method that almost every system builds on is called **ARIES**. Its idea is easy to say:

1. **Analysis.** Start at the last checkpoint and read forward to the end of the log. Rebuild the two tables: which transactions were active at the crash (the **losers** are the ones that had not committed) and which pages might be out of date.
2. **Redo.** Repeat history: from the smallest first LSN, apply every logged change that the page has not seen (page LSN test of section 6), including the changes of the losers.
3. **Undo.** Roll back the losers, newest record first. Every undo step is itself written to the log as a **compensation log record (CLR)**.

Why redo the losers' changes just to undo them? Because repeating history brings every page to exactly the state it had at the crash, whatever mixture of old and new pages the disk had. Only then is a plain "undo what the loser did" correct.

```mermaid
flowchart LR
    CP["checkpoint (master record)"] --> AN["1 Analysis: read forward, build the two tables"]
    AN --> RE["2 Redo: repeat history from the smallest first LSN"]
    RE --> UN["3 Undo: roll back the losers, write CLRs"]
    UN --> OK["database is consistent, new work may start"]
    AN -.->|"needs: log from checkpoint to end"| LOG[("the log")]
    RE -.->|"needs: log from smallest first LSN"| LOG
    UN -.->|"needs: the chains of the losers, backwards"| LOG
```

**How to read this diagram.** The solid line is the order of the three phases. The dotted lines show what each one reads from the log: analysis reads forward from the checkpoint, redo reads forward from the smallest first LSN (which can be older than the checkpoint), undo reads **backwards** along the chains of the losers. The thing to notice: nothing is read from the data pages except their page LSN.

## 10. One log, all three passes, by hand

Let us do it on paper, with a log small enough to follow. The program `python demo_l13.py aries` prints every table below; here is how to read them.

**The log.** Four transactions work on five pages P1 to P5, which hold the values A to E (each starts at 100). The change is an addition, the last column is the previous record of the same transaction:

| LSN | record | txn | page | change | previous record of the txn |
| --- | --- | --- | --- | --- | --- |
| 10 | update | T1 | P1 | +10 | 0 |
| 20 | update | T2 | P2 | -20 | 0 |
| 30 | update | T1 | P3 | +5 | 10 |
| 40 | begin_checkpoint | - | - | - | - |
| 50 | end_checkpoint | - | - | - | - |
| 60 | update | T2 | P2 | -5 | 20 |
| 70 | update | T3 | P4 | +1 | 0 |
| 80 | commit | T1 | - | - | 30 |
| 90 | update | T3 | P1 | +2 | 70 |
| 100 | end | T1 | - | - | 80 |
| 110 | update | T4 | P5 | +3 | 0 |
| 120 | commit | T4 | - | - | 110 |

The checkpoint record (LSN 50) holds: transactions T1 (last LSN 30) and T2 (20); dirty pages P1 (first LSN 10) and P3 (30). The power fails after LSN 120. Who are the winners? T1 committed and T4 committed. The losers are T2 and T3: they never committed.

**The disk at the crash.** Some pages were written, some not, and some written *after* the checkpoint:

| page | holds | page LSN | value |
| --- | --- | --- | --- |
| P1 | A | 0 | 100 |
| P2 | B | 20 | 80 |
| P3 | C | 30 | 105 |
| P4 | D | 70 | 101 |
| P5 | E | 0 | 100 |

Look at P4: its page LSN is 70, so the unfinished change of T3 is already on disk (steal). P3 holds change 30 although the checkpoint listed it as dirty. P1 and P5 are old.

**Phase 1, analysis.** Read from the checkpoint (LSN 40) to the end. After each record the tables change:

| LSN | record | transaction table (last LSN) | dirty page table (first LSN) | what happened |
| --- | --- | --- | --- | --- |
| 40 | begin_checkpoint | - | - | the checkpoint starts here (master record points at it) |
| 50 | end_checkpoint | T1:30, T2:20 | P1:10, P3:30 | tables from the checkpoint record merged in |
| 60 | update T2 | T1:30, T2:60 | P1:10, P2:60, P3:30 | page P2 enters the dirty page table with 60 |
| 70 | update T3 | T1:30, T2:60, T3:70 | P1:10, P2:60, P3:30, P4:70 | page P4 enters the dirty page table with 70 |
| 80 | commit T1 | T1:80, T2:60, T3:70 | P1:10, P2:60, P3:30, P4:70 | T1 committed (no end record yet) |
| 90 | update T3 | T1:80, T2:60, T3:90 | P1:10, P2:60, P3:30, P4:70 | page P1 already dirty since 10 |
| 100 | end T1 | T2:60, T3:90 | P1:10, P2:60, P3:30, P4:70 | T1 is finished: removed |
| 110 | update T4 | T2:60, T3:90, T4:110 | P1:10, P2:60, P3:30, P4:70, P5:110 | page P5 enters the dirty page table with 110 |
| 120 | commit T4 | T2:60, T3:90, T4:120 | P1:10, P2:60, P3:30, P4:70, P5:110 | T4 committed (no end record yet) |

Read two rows carefully. At LSN 60 page P2 enters the table with *first LSN 60*, although P2 was changed at LSN 20: the checkpoint's table did not list P2, which means P2 had been written (it is on the disk with page LSN 20), so only changes after that count. At LSN 100 T1 leaves the table because its end record says its work is completely finished.

The result of the phase: **T4 is a winner without an end record** (the recovery writes one), **T2 and T3 are losers**, with last LSNs 60 and 90. The smallest first LSN in the dirty page table is **10**: redo starts there.

**Phase 2, redo.** Read from LSN 10. For each record of a page: skip it if the page is not in the dirty page table or only became dirty later; otherwise compare the **page LSN** with the record's LSN:

| LSN | record | page LSN before | decision |
| --- | --- | --- | --- |
| 10 | update T1 P1 +10 | 0 | APPLY: A = 110, page LSN now 10 |
| 20 | update T2 P2 -20 | - | skip: page P2 is not dirty before 60 |
| 30 | update T1 P3 +5 | 30 | skip: the page has seen this record |
| 60 | update T2 P2 -5 | 20 | APPLY: B = 75, page LSN now 60 |
| 70 | update T3 P4 +1 | 70 | skip: the page has seen this record |
| 90 | update T3 P1 +2 | 10 | APPLY: A = 112, page LSN now 90 |
| 110 | update T4 P5 +3 | 0 | APPLY: E = 103, page LSN now 110 |

Four applied, three skipped, for two different reasons: P2 was written after its first change (LSN 20), and P3 and P4 were written *later than the checkpoint*, which the log never learned about; their page LSN tells it. Notice that redo applied the loser changes at 60 and 90 as well: history is repeated.

**Phase 3, undo.** Both losers have to go. Always undo the record with the **highest LSN** among the losers' next records, because that is the reverse of the order in which things happened. Undoing a record means: apply the opposite change to the page, and **write a CLR** that records it. The CLR carries a pointer `undoNext`, the previous record of the transaction, to say where to continue:

| next record to undo | what is done | log record written | page value |
| --- | --- | --- | --- |
| 90 | undo T3 P1 +2 | CLR 140: P1 -2, undoNext 70 | A = 110 |
| 70 | undo T3 P4 +1 | CLR 150: P4 -1, undoNext 0 | D = 100 |
|  | T3 has nothing left | end record 160 |  |
| 60 | undo T2 P2 -5 | CLR 170: P2 +5, undoNext 20 | B = 80 |
| 20 | undo T2 P2 -20 | CLR 180: P2 +20, undoNext 0 | B = 100 |
|  | T2 has nothing left | end record 190 |  |

(LSN 130 went to the end record of T4.) The end state: **A = 110, B = 100, C = 105, D = 100, E = 103**, which is exactly what you get if you apply only T1 and T4 to the start values. The program checks that equality.

**In short:** analysis finds who lost, redo repeats history under the control of the page LSN, undo rolls the losers back and logs each step.

## 11. A second power failure, in the middle of recovery

Recovery is a program, and the power can fail while it runs. What then? Ask yourself first: the undo of the previous section had written CLR 140 (undo of LSN 90) and the plug is pulled right then. What is in the log, what is on the disk, and what must the second recovery do?

Everything the first recovery did to pages was in memory, so the disk is as before. But the log has two new records, which were flushed at the end (`python demo_l13.py aries2`):

| LSN | record | page | change | undoNext |
| --- | --- | --- | --- | --- |
| 130 | end T4 | - | - | - |
| 140 | clr T3 | P1 | -2 | 70 |

The second recovery runs the same three phases on the longer log. Analysis now sees CLR 140 as the latest record of T3, so T3 is a loser with last LSN **140**, and T4 is finished. Redo repeats history, and this time that includes **the CLR**: at LSN 140 page P1 (page LSN 90) is brought to A = 110. Undo takes the highest next record, which is the CLR 140, and here is the point of the `undoNext` field:

| next record to undo | what is done | log record written | page value |
| --- | --- | --- | --- |
| 140 | a CLR: nothing to undo, jump to undoNext | - | next: 70 |
| 70 | undo T3 P4 +1 | CLR 150: P4 -1, undoNext 0 | D = 100 |
|  | T3 has nothing left | end record 160 |  |
| 60 | undo T2 P2 -5 | CLR 170: P2 +5, undoNext 20 | B = 80 |
| 20 | undo T2 P2 -20 | CLR 180: P2 +20, undoNext 0 | B = 100 |
|  | T2 has nothing left | end record 190 |  |

The CLR is **never undone**, it only says "continue at 70". The record at LSN 90 is not undone a second time. The result is again A = 110, B = 100, C = 105, D = 100, E = 103, and the log holds exactly 4 compensation records for the 4 updates of the losers, no matter how often the power fails in between.

Why is this the whole point of CLRs? Without them, the second recovery would meet LSN 90 again and subtract 2 once more: A would be 108. The CLR is the diary entry "this undo has been done".

🔬 **Section Challenge — Recovery on paper**

**Challenge 1 (Apply):** A page has page LSN 100. Redo meets an update record with LSN 100 and one with LSN 120 for this page, and the page is in the dirty page table with first LSN 90. Which are applied?

<details><summary>Answer</summary>

LSN 100: the page LSN is not smaller than 100, so the page has seen it: skip. LSN 120: 100 < 120, apply, and the page LSN becomes 120. The rule is "apply only if page LSN < record LSN".

</details>

**Challenge 2 (Diagnose):** A programmer writes the pages first and the log afterwards "because the data is more important". Name the failure, and say which rule is broken.

<details><summary>Answer</summary>

If a page with an uncommitted change reaches the disk and the power fails before the log record, nothing can tell the recovery how to take the change out: the old value is nowhere. That is the write-ahead rule broken (log record before the page). Section 5 shows the table for exactly this order.

</details>

**Challenge 3 (Decide):** After analysis the losers' last LSNs are 60 and 90. In which order does undo process the records of the two transactions, and why not first all of one and then all of the other?

<details><summary>Answer</summary>

Highest LSN first: 90, then the next record of that transaction or 60, whichever is higher, and so on. This is the exact reverse of the order of history. With additions the final values would be the same either way, but in general the changes of the two transactions may touch the same page, and only the reverse order is right.

</details>

---

# Part 3 — PostgreSQL, giving up durability on purpose, and backups

## 12. What PostgreSQL does differently

PostgreSQL has a write-ahead log, a page LSN in every page header, checkpoints, and a redo pass that starts at the checkpoint's redo point. It does **two** things differently from the textbook, and both follow from things we have already seen.

**No undo pass.** In L12 an update does not overwrite a row: it writes a *new version* and leaves the old one. A transaction that aborts or is lost in a crash leaves its versions on the pages, marked by its transaction number, and the commit log says "this number did not commit", so nobody sees the versions. That is exactly what you saw in section 1: after the restart, three row versions sat on the page, and a query saw two. Row 2 was redone (history is repeated) and stays invisible; vacuum removes it later. PostgreSQL uses the checkpoint to find where WAL replay starts. It has no ARIES-style tuple undo pass. An abort leaves inserted row versions invisible, and later vacuum can reclaim their space.

**Full-page images.** Remember the torn page of section 3. If the power fails while the 8 kB page is being written and half of it is new, the page LSN cannot be trusted, and a redo that applies a small change to a half-new page produces garbage. PostgreSQL's answer: the **first change to a page after a checkpoint** writes the *whole page* into the log, a **full-page image**. If the page is later found torn, recovery restores the whole page from the log and then redoes the small changes. Let us look at the log itself with the extension `pg_walinspect`: after a checkpoint, we update three rows that all sit on the same page, and then, after a second checkpoint, one more (`python demo_l13.py walinfo`).

| Update | WAL bytes | Records |
| --- | --- | --- |
| first update after the checkpoint | 3759 | Heap/HOT_UPDATE 3725 bytes (3660 in page image); Transaction/COMMIT 34 bytes |
| second update, same page | 105 | Heap/HOT_UPDATE 71 bytes; Transaction/COMMIT 34 bytes |
| third update, same page | 105 | Heap/HOT_UPDATE 71 bytes; Transaction/COMMIT 34 bytes |
| first change after the next checkpoint | 3886 | XLOG/FPI_FOR_HINT 3781 bytes (3732 in page image); Heap/HOT_UPDATE 71; Transaction/COMMIT 34 |

(WAL bytes are the sum of the record lengths. The page image is smaller than 8,192 bytes because PostgreSQL leaves out the unused hole in the middle of the page.) The same change costs 3,759 bytes once and 105 bytes afterwards: the price of safety against torn pages is paid once per page per checkpoint. In the last row the first change after the checkpoint was not the update but a *hint-bit* change, which with data checksums also writes a page image; the update itself then needed no image. This is also why frequent checkpoints inflate the log: after each one, every page that is touched again pays for its image.

You can see the position in the log yourself with `pg_current_wal_lsn()`; `pg_walinspect` lists the records between two positions.

**In short:** PostgreSQL never has to undo, because row versions hide the losers; and it writes whole pages into the log once per checkpoint so that a torn page can be rebuilt.

## 13. Giving up durability on purpose

A commit waits for a log flush. That wait is the cost of the "D" in ACID, and there are two very different ways to avoid it.

**`synchronous_commit = off`.** The server answers "committed" *before* the commit record is flushed. A background process flushes the log every `wal_writer_delay` (the manual says a crash can lose the last transactions up to about three times that delay). What is lost? Only the **most recent commits**, and always whole transactions, never part of one, because the log is replayed in order and a transaction without its commit record is a loser. The database stays consistent. In the demo, two commits are made with the setting on, then two with it off, and then the plug is pulled (`python demo_l13.py syncoff`; the delay is set to 10 s so the background flush does not interfere):

| id | how |
| --- | --- |
| 1 | synchronous_commit = on |
| 2 | synchronous_commit = on |

The two asynchronous orders (3 and 4) are gone, although the client had been told "committed", and the table is consistent (*WAL flushed up to the end of the newest commit: f* before the crash). That is the **data loss window**, and nothing else is lost. Use it for data you could produce again (counters, sessions, caches). Never for payments.

**`fsync = off`.** This tells the server not to wait for the operating system to put the bytes on disk, for *anything*, the data files too. Then the **order** guarantee of the write-ahead rule is gone: the operating system may write a data page to disk before the log record that describes it. A crash can then leave the database in a state that no recovery can repair, a real **corruption**, not just a lost window. The manual calls it safe only if you can recreate the whole database. The course does not demonstrate a corruption: **not verified here**, because a crash does not corrupt every time, and a demonstration that sometimes shows nothing proves nothing. The reasoning is enough: the write-ahead rule needs "durable" to mean durable.

| Setting | What can happen after a crash | Database consistent? |
| --- | --- | --- |
| `synchronous_commit = off` | the last few commits are lost | yes |
| `fsync = off` | anything, including an unusable database | no |

## 14. A backup is not a copy of the files

The log protects against a power failure. It does not protect against a disk that dies, a deleted table or a wrong `DELETE`. For that you need a **backup**, which is a copy that lives somewhere else.

Why is an ordinary file copy of a running server unsafe as a backup? Try to picture it: the copy takes minutes; during those minutes pages change and the log moves on. The copy then holds page 1 from 10:00, page 2 from 10:03, and some pages half-way written. There is no moment at which the database ever looked like that, and no log that says how to fix it. (A copy made while the server is **stopped**, or an atomic snapshot of the whole disk, is fine; a plain file copy of a running server is not.)

The solution is the log again. A **base backup** copies the files while the server runs, and it also records *where the log was* when the copy began (the file `backup_label`, which the demo shows) and keeps the log written during the copy. Restoring means: start from the files, replay the log from the recorded position until the files are consistent. That is the same redo as in a crash recovery, over a copy.

And since redo can go on for as long as there is log, you can replay *more* log, up to the moment you choose. If you keep every finished log segment in an **archive** (a folder that is not on the server's disk), a base backup plus the archive gives you **point-in-time recovery (PITR)**: restore to any moment since the backup.

```mermaid
flowchart LR
    B["base backup (the files at day 0)"] --> R["restore the files, replay the log"]
    A["log archive: every segment since day 0"] --> R
    R --> T["stop at the chosen point, e.g. just before the wrong DELETE"]
    X["wrong DELETE"] -.->|"is in the archive too, so we stop before it"| A
```

**How to read this diagram.** Two things go into a recovery: the old files and the archived log. The recovery replays the log and stops where we tell it. The wrong `DELETE` is in the log, like everything else, so we choose a stopping point just before it. The thing to notice: the log does not forget a mistake, it only lets you pick the moment.

Let us do it for real. The program (`python demo_l13.py pitr`) switches on archiving on the course server, makes a base backup with `pg_basebackup` over localhost into a second folder, does work, creates a *named restore point* `before_delete`, runs a `DELETE` without `WHERE` and commits it, does more work, then starts a **second cluster** from the backup with the instruction to replay the archive and stop at that point. Afterwards it deletes the second cluster and the archive and switches archiving off again.

```text
$ python demo_l13.py pitr
1. base backup taken (pg_basebackup over localhost) into its own folder
   the copy contains a file backup_label; its lines start with: START WAL LOCATION, CHECKPOINT LOCATION, BACKUP METHOD, BACKUP FROM
2. work after the backup: account 5 added, Ben paid 100; rows now: 5
3. 'delete from account' (no WHERE) committed; rows now: 0
4. work after the mistake: account 6 added
```

The second cluster, queried after recovery:

| id | owner | balance |
| --- | --- | --- |
| 1 | Asha | 900 |
| 2 | Ben | 900 |
| 3 | Chen | 500 |
| 4 | Dara | 700 |
| 5 | Eli | 300 |

All five rows are back, including Eli (added after the backup) and Ben's payment (his balance is 900, not the 1,000 of the backup): the log replayed everything up to the restore point. Account 6, written after the mistake, is **not** there. That is the price: everything that happened after the stopping point is lost on the restored cluster, good or bad. The course server itself still shows the mistake (one row), because we did not touch it; in real life you would copy the lost rows from the restored cluster back, or switch to it. In practice you rarely have a named restore point; you know a time, and `recovery_target_time` works in the same way (not run here).

**Two questions to ask before choosing a backup plan.**

| Name | The question | Measured in |
| --- | --- | --- |
| **RPO**, recovery point objective | How much recent work may we lose? | time (or transactions) of lost work |
| **RTO**, recovery time objective | How long may we be down? | time until service is back |

A nightly base backup at 02:00 with no log archive has an RPO of up to 24 hours (everything since the last backup is lost) and an RTO of the time to copy back the files. A nightly base backup plus a continuous log archive has an RPO of a few seconds, but an RTO that grows with the amount of log to replay, up to a day of replay. A backup taken less often than once a day with a continuous archive has the same RPO and a longer RTO. These are the sums you will do on Sheet 6.

One last rule, and the most important of the section: **an untested backup is a hope.** The only way to know that a backup works is to restore it, regularly, on another machine, and to check that the restored data is what you expect and that the restore finishes within the RTO. Everything above is the demo of that test.

🔬 **Section Challenge — PostgreSQL and backups**

**Challenge 4 (Explain):** Why does the *second* update to a page in the same checkpoint interval write about 105 bytes while the first writes about 3,759?

<details><summary>Answer</summary>

The first change after a checkpoint writes a full-page image so that a torn page can be repaired; the following changes find the page already covered by an image since the checkpoint, so they only write the small change record. After the next checkpoint the first change pays for an image again (section 12).

</details>

**Challenge 5 (Decide):** A shop logs page views in a table and does not care about losing the last second of them; it also processes orders in the same database. Can it use `synchronous_commit = off`?

<details><summary>Answer</summary>

Yes, per session or per transaction: the page-view writer sets it to off for its own transactions; the order code keeps `on`. Because a later synchronous commit flushes everything before it, the log is also flushed for the earlier asynchronous ones, so the loss window is often shorter than the maximum.

</details>

**Challenge 6 (Compute):** The nightly base backup takes 30 minutes to restore, the log of the day takes about 1 minute of replay per hour of work. A disk fails at 17:00. What are RPO and RTO with (a) no archive, (b) an archive?

<details><summary>Answer</summary>

(a) RPO: everything since the backup at 02:00, so 15 hours; RTO: about 30 minutes of restore. (b) RPO: close to zero (the part of the log not yet archived at 17:00); RTO: 30 minutes plus 15 minutes of replay for the 15 hours since 02:00.

</details>

## 15. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| Restart after a crash takes many minutes | far apart checkpoints, a lot of log to redo | the log lines "redo starts" and "redo done" and the distance between them | shorter `checkpoint_timeout`, smaller `max_wal_size`, at the price of more full-page images |
| The disk fills up with log files | an unused replication slot or a failing `archive_command` keeps the log | `pg_replication_slots`, `pg_stat_archiver` | drop the slot, fix the command |
| Commits get slower when the disk is slow | every commit waits for a log flush | `pg_stat_wal`, wait events | put the log on fast storage; group commit helps under load; `synchronous_commit = off` only where loss is acceptable |
| A restored backup does not start | the log needed for consistency is missing | server log: "could not locate required checkpoint record" or a missing segment | keep the log from the backup start; test the restore |
| The backup restores, but the data is the wrong day | the restore was never tested or the recovery target was wrong | restore into a spare cluster and compare | a scheduled restore test |
| After a power failure the database is corrupt | `fsync = off`, or a disk that lies about flushing | server log at start | never `fsync = off` outside throwaway data; hardware with a power-loss protected cache |

## 16. The lecture on one page

- Memory forgets; the disk remembers. A commit is a promise about the disk.
- **Force** (write pages at commit) is slow and not atomic over several pages; **no steal** (never write unfinished pages) makes big transactions impossible. The usual choice, **no force + steal**, needs redo and undo.
- **Write-ahead rule:** the log record goes to disk before the page it describes; commit = the commit record is on disk. **Group commit** lets many commits share one flush.
- A log record has an LSN; every page has a **page LSN**. Redo applies a record only if page LSN < record LSN, so it is **idempotent**.
- A **fuzzy checkpoint** saves the transaction table and the dirty page table and writes pages while transactions run. The master record points to it.
- **ARIES:** analysis (find losers and dirty pages), redo (repeat history), undo (roll back losers, writing CLRs with `undoNext`). A CLR is never undone; that is why a crash during recovery is harmless.
- **PostgreSQL:** no undo (row versions), full-page images against torn pages (visible in `pg_walinspect`: 3,759 bytes against 105).
- `synchronous_commit = off` loses a window of whole recent transactions; `fsync = off` can destroy the database.
- A **base backup + log archive** gives PITR. **RPO** = work you may lose, **RTO** = time you may be down. An untested backup is a hope.

## 17. Can you explain it?

1. In one sentence each: what is in memory, in the log and on disk when a transaction has committed but its page has not been written?
2. Why is "no force" the reason for **redo** and "steal" the reason for **undo**?
3. Draw the write-ahead order on a page that a stolen frame writes out. What goes wrong if you swap two steps?
4. What does the page LSN give you that a bare log does not?
5. Why does the second recovery after an interrupted undo not undo the same record twice?
6. Why does PostgreSQL need no undo pass?
7. What is the difference between `synchronous_commit = off` and `fsync = off`, as a promise to the user?
8. Why is copying the data directory of a running server not a backup, and what does `pg_basebackup` add?

**Next:** [L14](L14_Beyond_One_Machine.md). Everything so far lived on one machine, which is also the weak point: when it is gone, so is the service. The next lecture splits data over several machines and shows what that costs, starting with the question that every growing system meets: what do we do when one computer is no longer enough?

## Common misconceptions

Durable commit does not require every changed data page to be on disk already. It requires enough durable log to recover the changes.

## Key terms

LSN identifies a position in the log. Redo reapplies logged change. Undo reverses a losing transaction in the ARIES model.

## Self-test

Predict the result before opening the answers.

1. What must reach durable storage before the changed page?
2. Commit is durable, but the page is old after restart. Which operation restores it?
3. A changed page already reflects the record's LSN. Does the model need to apply its redo again?
4. Is the ARIES undo pass the same as PostgreSQL's recovery?
5. Why keep a commit record separate from change records?
6. How can you check that a backup is usable?

<details><summary>Worked answers</summary>

1. The relevant log records through its page LSN.
2. Redo.
3. No. Comparing the LSN prevents duplicate application.
4. No. The lecture's PostgreSQL example keeps aborted tuple versions invisible and cleans them up later.
5. A durable change record alone does not establish that the transaction committed.
6. Restore it in an isolated environment, replay the required log and verify a known set of rows.

</details>

## Reading

- PG Ch 28 *Reliability and the Write-Ahead Log* (read before Lab 8).
- DSC Ch 19 *Recovery System*.
- In this repository: B3-OS [L10](../../../S04/CSE401_Operating_Systems/lectures/L10_File_System_Implementation_And_Crash_Consistency.md) on journaling and `fsync`, and [L07, section 8](L07_Storage_Pages_Rows_And_The_Buffer_Manager.md) for the write-ahead rule seen from the buffer manager.

Chapter numbers and titles were checked on 2026-12-10 against the book's own slide page and the PostgreSQL 17 manual; the explanations in this lecture are this course's own, not the books'.
