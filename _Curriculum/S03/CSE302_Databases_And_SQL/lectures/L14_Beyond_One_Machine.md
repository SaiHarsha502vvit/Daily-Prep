> **Navigation**: [← B3-DB syllabus](../README.md) · Week 14 · Previous: [L13](L13_Recovery_And_The_Write_Ahead_Log.md) · Exercises: [Sheet 6](../exercises/SHEET6_Recovery_And_Distribution.md) (the lab of this week is [Lab 8](../labs/LAB8_Crash_Recovery.md), on L13)

# L14 — Beyond One Machine: Partitioning, Replication, Distributed Commit and Other Data Models

| | |
| --- | --- |
| **Why this matters** | Choose a design based on whether you need to divide data, serve reads, or coordinate writes. |
| **What you can do afterwards** | (1) name the three different reasons for leaving one machine and match each with its remedy; (2) partition a table by range, show pruning with `EXPLAIN`, and drop old data without a slow `DELETE`; (3) choose a shard key and explain hot keys; (4) compute how many keys move when a shard is added, with `mod N` and with consistent hashing; (5) run a standby, read the lag, explain a stale read, and say what synchronous and asynchronous replication can lose; (6) explain split brain and why a majority prevents it; (7) trace two-phase commit with a failure at every step and say which states block; (8) explain sagas and the outbox pattern; (9) state the CAP theorem correctly and name its common misreadings; (10) choose between a row store, a column store, a document model, a key-value store and a graph, and justify it with counted pages. |
| **You need** | [L13](L13_Recovery_And_The_Write_Ahead_Log.md) (the log, backups), [L11](L11_Transactions_Serialisability_And_Locking.md) and [L12](L12_Snapshots_Isolation_Levels_And_Vacuum.md) (transactions, isolation), [L07](L07_Storage_Pages_Rows_And_The_Buffer_Manager.md) (pages, rows against columns) |
| **Reading** | DSC Ch 20 *Database System Architectures*, Ch 21 *Parallel and Distributed Storage*, Ch 23 *Parallel and Distributed Transaction Processing*, Ch 10 *Big Data*; PG Ch 26 *High Availability, Load Balancing, and Replication* and Ch 5 *Data Definition* (partitioning) |
| **Time and route** | Three sittings of about 90 minutes: Part 1 is sections 1-7, Part 2 is sections 8-10, Part 3 is sections 11-16. Sections 1–7 cover distribution and replication. Sections 8–10 cover coordination. Sections 11–16 compare data models and finish with the project. |
| **Verified on** | PostgreSQL 17.4 on Windows 11, Python 3.13. Every table and number below is printed by [`../labs/lab8/demo_l14.py`](../labs/lab8/demo_l14.py); the command is named in each section. Parts marked SIMULATION run on made-up data in Python, not on a real cluster. The extra clusters (standby, restored copy) are created and deleted by the demos on your own course server's folder, with `pg_basebackup` over localhost without a password. |

## Before you start

[L11](L11_Transactions_Serialisability_And_Locking.md) covers local transactions. [L13](L13_Recovery_And_The_Write_Ahead_Log.md) distinguishes a durable decision from data page writes.

## The big picture

**The whole lecture in five sentences.** "One machine is not enough" can mean three different things (too much data, too many reads, a machine that may die), and each has its own answer: partitioning and sharding, read copies, replication with failover. Every answer costs something you can count: the choice of a key, a copy that is a little behind, a commit that may wait. When one transaction has to change data on two machines, the machines must agree, and the agreement protocol can get stuck. The famous CAP statement is narrower than its slogan: it speaks about what is possible *while the network is cut*. And not every question is best answered with rows: columns, documents, key-value pairs and graphs each make some questions cheap and others expensive.

```mermaid
flowchart LR
    A["One database"] --> B["Partitioning and replicas"]
    B --> C["Separate participants"]
    C --> D["Failure and recovery"]
```

**How to read this diagram.** Follow the steps across the diagram and name the operation's owner at each step. An operation that reaches several participants needs an explicit failure policy.

---

# Part 1 — One machine is not enough

## 1. Three problems that look like one

Your shop's database runs on one server and everybody says "we must scale". Before you buy anything, ask *what* is too small. There are three different answers, and mixing them up is the commonest mistake of this whole topic.

| The problem | What you see | The remedy | Section |
| --- | --- | --- | --- |
| **Too much data** | tables of billions of rows; the disk is full; the index no longer fits in memory; deleting old data takes hours | split the data: **partitioning** (inside one server), **sharding** (over several) | 2-4 |
| **Too many reads** | the server's CPU is busy with a flood of `SELECT`s; writes are fine | **copies** of the data that answer read queries: replicas | 5 |
| **A machine may fail** | the server dies, and with it the shop; or a data centre has a power cut | a copy that can **take over**: replication plus failover | 6-7 |

Adding a replica does not help against too much data (each copy holds *all* of it), and sharding does not help against a failing machine by itself (a shard that dies takes its part of the data with it). Keep these three apart in your head and the rest of the lecture is easy to place.

**In short:** first say which of the three is your problem; then choose the tool.

## 2. Too much data, step one: partition the table on one server

Think of a table `sale` that gets 60,000 rows (in a real shop: 60 million) for the first half of 2026, and the question *"what did we sell on 10 March?"*. Without any help the server reads the whole table or goes through an index of the whole table. Yet the rows of March are not related to the rows of June. Why not keep them in separate tables?

That is the idea of **partitioning**: one logical table is stored as several physical tables, the **partitions**, and a rule says which row goes where. You write `sale` in your queries; the server uses the rule. In PostgreSQL the declaration is:

```sql
create table sale (id bigint, sold date not null, amount int) partition by range (sold);
create table sale_2026_03 partition of sale for values from ('2026-03-01') to ('2026-04-01');
```

Six monthly partitions, 60,000 rows (`python demo_l14.py partition`):

| partition | rows | pages |
| --- | --- | --- |
| sale_2026_01 | 10291 | 56 |
| sale_2026_02 | 9296 | 51 |
| sale_2026_03 | 10292 | 56 |
| sale_2026_04 | 9930 | 54 |
| sale_2026_05 | 10261 | 56 |
| sale_2026_06 | 9930 | 54 |

Now three questions. Which partitions does the server have to open? Guess before you read the answer:

```text
$ python demo_l14.py partition
one day                    scans 1 of 6 partitions: 2026_03
one month                  scans 1 of 6 partitions: 2026_03
no condition on the key    scans 6 of 6 partitions: 2026_01, 2026_02, 2026_03, 2026_04, 2026_05, 2026_06
```

When the condition mentions the partition key, the planner leaves the other partitions out of the plan: this is **partition pruning**. When it does not (`amount = 7`), all six are scanned: partitioning helps only for questions that name the key. Choosing the key is choosing which questions will be fast.

The second gain is for the people who clean up. Delete the oldest month the usual way, and the server has to find every row, mark it dead, write each deletion to the log (L13) and later vacuum the pages (L12). Or detach the whole partition:

```text
removing one month of data: DELETE of 10291 rows wrote 555748 bytes of WAL; DETACH and DROP of 10000 rows wrote 3093 bytes
DETACH writes less than a hundredth of the DELETE log: yes
```

Dropping a month is a change of a catalogue entry and a file, not of ten thousand rows. That is why "keep the last 13 months" in a big table is nearly always done with partitions.

**Do not mix these up.** Partitioning does not put data on other machines, and it does not make a query on the *whole* table faster. It lets the server ignore parts, and lets you drop parts.

**In short:** partition by the column your queries and your clean-up filter on.

## 3. Too much data, step two: shards on several machines

One server may still be too small. Then the partitions go to different machines; each machine with its part is a **shard**. The question is the same as before, with higher stakes: *what decides which machine holds a row?* The answer is the **shard key**, and there are two basic ways to use it.

- **Range**: shard 0 holds keys 0 to 24,999, shard 1 holds 25,000 to 49,999, and so on. Neighbouring keys are together, so a range query goes to one shard.
- **Hash**: compute a number from the key and take it modulo the number of shards. Keys are spread evenly, so no shard is overloaded by accident, but neighbouring keys are far apart.

Try to predict how 100,000 orders spread over 4 shards under four choices of key. The customer ids are skewed (a few customers order a lot, as in real life), the order IDs increase by one (SIMULATION, `python demo_l14.py shardkey`):

| key | shard 0 | shard 1 | shard 2 | shard 3 |
| --- | --- | --- | --- | --- |
| hash(customer) | 25248 | 5207 | 2164 | 67381 |
| hash(order id) | 25178 | 24957 | 24870 | 24995 |
| range(customer id) | 99981 | 9 | 7 | 3 |
| range(order id) | 25000 | 25000 | 25000 | 25000 |

Read the table with these lessons in mind.

- *hash(order id)* is perfectly even. But the question "all orders of customer 5" must ask every shard, because the orders of one customer are everywhere.
- *hash(customer)* keeps a customer's orders together, which is good for that question, but it is skewed: the busiest customer alone has 56,637 of the 100,000 orders (56.6%), and all of them sit on one shard. That is a **hot key**: a key that gets so much traffic that its shard is the bottleneck whatever you do.
- *range(order id)* is even in the table, but look at where *new* orders go: the 10,000 newest orders all land on the last shard (`[0, 0, 0, 10000]`). Counting keys go to the end of a range, so one shard takes all writes: a **hot shard**.
- *range(customer id)* with this skew puts nearly everything on shard 0.

There is no best key, only a key that fits your most frequent and most expensive queries and does not concentrate the writes. A sensible test before choosing: (1) which query must be answered by one shard? (2) which key values will get the most traffic? (3) can a very large customer be split further (a compound key, such as customer plus month)?

**In short:** the shard key decides which queries are cheap and which shard burns; check both with real-looking data.

## 4. Adding a shard: why `mod N` hurts

You chose hash with `key mod N`. The business grows and you add a fifth shard. A key that was on shard `h mod 4` now belongs to `h mod 5`. How many keys have to move? Fair share thinking says one fifth, 20%, because the new shard should get one fifth of the data. Guess, then look (SIMULATION, 100,000 keys, `python demo_l14.py reshard`):

| method | keys that change shard (of 100000) | share |
| --- | --- | --- |
| hash(key) mod N, 4 -> 5 shards | 80010 | 80.0% |
| consistent hashing (64 points per shard), 4 -> 5 shards | 22202 | 22.2% |
| the least that is possible (the new shard's fair share) | 20000 | 20.0% |

With `mod N`, **80%** of the data changes machine, because the remainder of almost every number changes when the divisor changes. Moving 80% of a database over the network while it serves traffic is a project, not a button.

The remedy is **consistent hashing**. Put the hash values on a circle. Every shard gets many points on that circle (here 64). A key belongs to the first shard point that you meet when walking clockwise from the key's hash. Now add a shard: it inserts its own new points, and takes over only the keys that lie just before them; all other keys keep their owner.

```mermaid
flowchart LR
    subgraph before["circle with shards n0 to n3: key k belongs to the next point clockwise"]
        k1(("key k")) -->|"walk clockwise"| p1["point of n2"]
    end
    subgraph after["after adding n4: it has new points on the circle"]
        k2(("key k")) -->|"walk clockwise"| p2["new point of n4"]
        k3(("key j")) -->|"walk clockwise"| p3["point of n1, unchanged"]
    end
    before -->|"add shard n4"| after
```

**How to read this diagram.** The left box is the circle before: the key finds the point of shard n2. On the right, the new shard n4 has put a point just before n2's, and the key now finds n4. A key that was far from every new point (key j) still finds its old owner. The thing to notice: only the keys between a new point and the previous point move, and that is about the new shard's fair share.

The simulation shows 22.2% moved, close to the 20% minimum, at the cost of an uneven spread (the shards have 21,536, 17,277, 17,831, 21,154 and 22,202 keys; more points per shard make it smoother). Real systems use several variants of this idea, or a table that maps a fixed number of small buckets to machines and moves whole buckets. All of them avoid `mod N` for exactly the reason in the first row.

**In short:** `mod N` is fine until N changes; plan for N to change.

## 5. Too many reads: a copy that follows the original

Now the second problem. Writes are fine, but 20 clients per second run heavy reports. Put a **replica**: a second server that holds a copy of everything and applies every change of the first one. Reads can go to the copy.

How does the copy stay up to date? In L13 we built the answer without noticing: the **log** describes every change and a server can replay it (that is what recovery does). So a **physical standby** is a server that is in permanent recovery: it starts from a base backup of the primary and then receives the primary's log and replays it, all the time. The primary streams the log records over a connection as they are written. With the demo (`python demo_l14.py standby`), a standby is created from a base backup with `pg_basebackup -R`, which writes the instruction "be a standby of this primary", and started on its own port:

```text
$ python demo_l14.py standby
a physical standby was made with pg_basebackup -R and started on its own port
pg_stat_replication on the primary: state = streaming, sync_state = async
an INSERT on the standby: ERROR 25006: cannot execute INSERT in a read-only transaction
```

The standby is streaming, and it is read-only: a write has to go to the primary, otherwise the copies would differ. Now the important experiment. We **pause** the standby's replay (it still receives log, but does not apply it, which is what a busy or slow standby looks like), the primary commits a new row, and we ask both what they see:

| step | what happens | rows the primary sees | rows the standby sees |
| --- | --- | --- | --- |
| 1 | the primary commits row 4 (standby replay is paused) | 4 | 3 |
| 2 | replay resumes | 4 | 4 |

For a moment the two servers give different answers to the same question, and both are "right". The program also measures the **replication lag**, the distance in the log between what the primary has written and what the standby has applied. It is an LSN difference, in bytes (`pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn)`): *greater than 0 bytes: yes* while paused, and *0 bytes* after catching up.

**What this means for the application.** A user saves a change and the next page, served by a replica, still shows the old data. This is a **stale read**. It breaks the expectation "I read what I wrote". Typical repairs: read your own writes from the primary (for a short time after a write), or remember the log position of your write and read from a replica only once it has reached it, or accept staleness where nobody notices (a report of yesterday).

```mermaid
flowchart LR
    C["client"] -->|"writes"| P[("primary")]
    P -->|"log records streamed"| S1[("standby 1: read only")]
    P -->|"log records streamed"| S2[("standby 2: read only")]
    C -->|"reads that may be a little old"| S1
    C -->|"reads that may be a little old"| S2
```

**How to read this diagram.** All writes go to the primary. The primary sends its log to the standbys, which apply it. Reads may be sent to a standby, which is cheaper for the primary, but a standby is always some distance behind. The thing to notice: a replica makes reads scale and gives you a spare copy; it does not make writes scale, because every write is still applied by every copy.

**In short:** replicas scale reads and may be behind; the lag is a number you can look at.

## 6. When the primary dies: synchronous or asynchronous

The primary fails. A standby can **take over**: `pg_promote()` ends its recovery and makes it writable (that is **promotion**, and the whole procedure is called **failover**). The question is what the new primary knows. If a commit on the old primary had not yet reached the standby, the new primary does not have it, although the client was told "committed". This depends on a choice we have not made yet: when does the primary say "committed"?

- **Asynchronous replication** (the default): the primary answers as soon as its own log is flushed, and ships the log meanwhile. Fast, but a commit that has not been shipped is lost at failover.
- **Synchronous replication**: the primary answers only after the standby has confirmed that it has the log record. Nothing that was acknowledged is lost, but the primary now depends on the standby.

Let us see both with the same run (`python demo_l14.py failover`). First a synchronous standby (`synchronous_standby_names`), then the standby is stopped, then the clients keep committing, then the primary fails:

| step | what happens | observed |
| --- | --- | --- |
| 1 | synchronous standby attached | `sync_state = sync`; a commit returns |
| 2 | the standby is stopped; a client commits on the primary | the commit **waits**: `wait_event = SyncRep`, no answer |
| 3 | we remove the synchronous requirement (asynchronous) | the waiting commit returns |
| 4 | one more commit | answered at once; rows on the primary: 1, 2, 3, 4 |
| 5 | the primary fails (power cut) | |
| 6 | the standby (which has been away since step 2) is promoted | rows on the new primary: 1, 2; **commits the clients were told about and the new primary does not have: 3, 4** |
| 7 | the old primary comes back | it still holds 1, 2, 3, 4 |

(The standby was kept from catching up in step 6 on purpose: it stands for "a standby that was behind or unreachable when the primary died".)

Read the table as the two sides of one trade:

| | Can lose acknowledged commits at failover? | What happens if the standby is gone? |
| --- | --- | --- |
| **asynchronous** | yes (steps 4 to 6: rows 3 and 4) | the primary goes on, with no safety net |
| **synchronous** | no | the primary **stops committing** (step 2) until a standby returns or you change the setting |

So "no data loss" and "always available for writes" cannot both hold with one standby: synchronous gives the first, asynchronous the second. (With several standbys one can demand that *any one* of them confirm, which softens the choice. That is the idea of the next section applied to replication.)

Step 7 shows a second problem: the old primary and the new one now have *different* histories (the old one has rows 3 and 4, the new one will accept others). The standby demo already showed it: after promotion both machines accepted writes, and held `1, 2, 3, 4, 6` and `1, 2, 3, 4, 5`. Two machines both believing "I am the primary" is **split brain**.

## 7. Split brain and the majority argument

Why would two machines both think they are the primary? Because the standby cannot tell "the primary is dead" from "the network between us is cut". From the standby's side both look the same: silence. If it promotes itself on silence, then in the second case there are two primaries accepting writes on the two sides of the cut. When the cable is repaired, they have written different data to the same tables, and there is no automatic way to merge them.

The remedy is that a promotion must be **approved by a majority** of a fixed group of voters. Take five boxes A to E and a network cut that separates {A, B} from {C, D, E} (SIMULATION, `python demo_l14.py quorum`):

| failure | what each side may do (majority = 3) | sides that may decide |
| --- | --- | --- |
| cut 2 + 3 | 2 box(es): must wait; 3 box(es): may decide | 1 |
| cut 1 + 4 | 1 box(es): must wait; 4 box(es): may decide | 1 |
| three groups 2 + 2 + 1 | 2 box(es): must wait; 2 box(es): must wait; 1 box(es): must wait | 0 |

Why can there never be two deciding sides? **The argument:** a majority of five is at least 3. Two groups of at least 3 boxes among 5 must share a box (3 + 3 = 6 > 5). A box votes only once for a leader in a given period, so two different leaders cannot both get 3 votes. The same is true for every N: a majority is more than N/2, and any two majorities overlap.

| boxes N | majority | boxes that may fail while it still works | two majorities always share a box |
| --- | --- | --- | --- |
| 3 | 2 | 1 | yes |
| 4 | 3 | 1 | yes |
| 5 | 3 | 2 | yes |
| 6 | 4 | 2 | yes |
| 7 | 4 | 3 | yes |

Look at the third column: 4 boxes tolerate no more failures than 3, and 6 no more than 5. That is why quorum groups have an **odd** size. The price of safety is also visible in the last line of the first table: three groups with no majority, and nobody decides. The system stays safe by *stopping*.

The same overlap idea works for data. If a write must be acknowledged by W boxes and a read asks R boxes, then `W + R > N` guarantees that the readers' set contains at least one box that saw the latest write:

| write to W boxes | read from R boxes | W + R > 5 | meaning |
| --- | --- | --- | --- |
| 5 | 1 | yes | the 1 box(es) of a read always include one that saw the newest write |
| 3 | 3 | yes | the 3 box(es) of a read always include one that saw the newest write |
| 2 | 2 | no | a read may miss the newest write |
| 1 | 5 | yes | the 5 box(es) of a read always include one that saw the newest write |
| 4 | 2 | yes | the 2 box(es) of a read always include one that saw the newest write |
| 3 | 2 | no | a read may miss the newest write |

(The "meaning" column is the same sentence generated for each row; it is a claim about *sets of boxes*, not about timing. A real system also has to say which of the boxes in the read holds the newer value, which it does with a version number.)

🔬 **Section Challenge — Splitting data and copies**

**Challenge 1 (Decide):** A table of 2 billion log lines has a `created` timestamp. Queries almost always ask for one day, and every month the oldest month is thrown away. One server's disk is large enough. Do you shard, partition, or replicate?

<details><summary>Answer</summary>

Partition by range on `created`, one partition per day or per month. The data fits on one machine, so there is no reason for shards; most queries name the key, so pruning makes them fast; the monthly clean-up becomes `DETACH` and `DROP`, as in section 2. A replica would be added for failure or for reads, not for this.

</details>

**Challenge 2 (Compute):** You go from 5 shards to 6 with `key mod N`. Approximately what fraction of the keys moves? (Hint: a key stays if its remainder modulo 5 equals its remainder modulo 6.)

<details><summary>Answer</summary>

For large key ranges, the pairs (key mod 5, key mod 6) cycle with period 30; in that period the remainders agree for 5 values (0, 1, 2, 3, 4 each equal in both). So 5 of 30 keys stay and 25 of 30 move: about 83%. Consistent hashing would move about 1/6, 17%.

</details>

**Challenge 3 (Explain):** A system has 4 boxes and demands 3 votes for a decision. Is that safe against split brain? Is it better than 5 boxes with 3 votes?

<details><summary>Answer</summary>

It is safe: 3 + 3 > 4, so two groups of 3 overlap. But it tolerates only one failure (4 - 3 = 1), exactly like 3 boxes with 2 votes, and it needs one more machine to do so. Five boxes with 3 votes tolerate two failures. Hence odd sizes.

</details>

---

# Part 2 — One transaction on two machines

## 8. Two banks, one transfer: two-phase commit

So far each write went to *one* machine (the primary or one shard). What if a single transaction has to change data on two machines, for example 100 moved from an account in database A to an account in database B? Each machine commits independently. If A commits and B fails, 100 has vanished. We want **all or nothing across both**.

Think of a wedding. The registrar asks the first person "do you?", then the second "do you?", and only if both say yes does the registrar declare them married. If the registrar asked only the first and declared them married, the second might say no afterwards. The registrar's order is the whole idea:

1. **Phase 1, prepare (the vote).** The coordinator asks every participant: "can you commit?". A participant that says *yes* must make its changes durable and **promise** that it can still commit later, whatever happens (even after a crash). It keeps its locks.
2. **Phase 2, decide.** If *all* said yes, the coordinator writes "commit" in its own log (this is the decision) and tells everyone to commit. If any said no or did not answer, it tells everyone to abort.

This is **two-phase commit (2PC)**. PostgreSQL offers the participant side with `PREPARE TRANSACTION 'name'`, `COMMIT PREPARED 'name'` and `ROLLBACK PREPARED 'name'`. (It needs `max_prepared_transactions` above 0; the demo sets it on your own course server, restarts it, and resets it at the end.)

```mermaid
sequenceDiagram
    participant C as Coordinator
    participant A as Bank A
    participant B as Bank B
    C->>A: 1 PREPARE (subtract 100)
    A-->>C: 2 yes (changes durable, locks kept)
    C->>B: 3 PREPARE (add 100)
    B-->>C: 4 yes (changes durable, locks kept)
    Note over C: 5 write COMMIT in own log: the decision
    C->>A: 6 COMMIT PREPARED
    C->>B: 7 COMMIT PREPARED
```

**How to read this diagram.** Time runs downwards. Steps 1 to 4 are the vote: each bank says yes only after it has made its change durable. Step 5 is the **decision point**, the moment the transfer becomes certain; before it the coordinator may still abort, after it nobody may. Steps 6 and 7 carry out the decision. The thing to notice: between steps 2 and 6, bank A holds locks and has *promised*. It can neither commit nor abort on its own.

**What if the coordinator dies?** Take each possible moment and ask what bank A and bank B look like and what a new coordinator, reading its log, must do (`python demo_l14.py twopc`):

| the coordinator dies | bank_a is | bank_b is | decision logged | what the recovery does |
| --- | --- | --- | --- | --- |
| before step 1 | active | active | no | nobody is prepared: both just roll back |
| after step 1 | active | active | no | nobody is prepared: both just roll back |
| after step 2 | prepared | active | no | no decision logged: abort (rollback prepared where it is prepared) |
| after step 3 | prepared | active | no | no decision logged: abort (rollback prepared where it is prepared) |
| after step 4 | prepared | prepared | no | no decision logged: abort (rollback prepared where it is prepared) |
| after step 5 | prepared | prepared | yes | commit everywhere that is not yet committed |
| after step 6 | committed | prepared | yes | commit everywhere that is not yet committed |
| after step 7 | committed | committed | yes | commit everywhere that is not yet committed |

The rule that makes it work: **no decision logged means abort is allowed; a decision logged means it must be carried out.** Look at the middle rows (after step 4, before step 5): both banks are prepared and the answer exists nowhere. Both are **in doubt**, they hold their locks and wait. They cannot choose by themselves, because the other might have a different idea. That is the weak point of 2PC: it can **block** while the coordinator is away.

Let us see the blocking for real. The program prepares the transfer on both banks, then lets the coordinator "die" (its connections are closed):

```text
$ python demo_l14.py twopc
REAL RUN: both banks are prepared; the coordinator dies (its sessions are gone). pg_prepared_xacts:
```

| database | transaction |
| --- | --- |
| bank_a | transfer7_bank_a |
| bank_b | transfer7_bank_b |

A new session sees both balances as 1000, the old values: the prepared changes are neither visible nor undone. Another client that wants the same account in bank_a **waits**, because the prepared transaction still holds the row lock (*waits for the lock of the prepared transaction: yes*). And it does not go away with a crash of the server:

| database | transaction after the restart |
| --- | --- |
| bank_a | transfer7_bank_a |
| bank_b | transfer7_bank_b |

Both survive the restart, as they must: a promise that vanished in a crash would be no promise (this is the log of L13 at work). The new coordinator finds "commit" in its log, runs `COMMIT PREPARED` on both, and the balances become 900 and 1100; *pending prepared transactions: 0*.

Two consequences for practice. A prepared transaction that nobody ever finishes holds locks and also holds back vacuum (L12 listed it among the things that make tables grow). And the cost of 2PC is that every participant waits for the slowest one twice (prepare, then commit). That is why designers avoid distributed transactions where they can.

**In short:** 2PC makes "all or nothing" true across machines, and pays for it with locks held through two round trips and a stuck state when the coordinator dies at the wrong moment.

## 9. Without distributed transactions: sagas and the outbox

An online shop: order service, payment service, stock service, each with its own database. A distributed transaction over all three would lock them together for every order. The practical alternative is a **saga**: a sequence of ordinary local transactions, one per service, where each step has a **compensation**, an action that undoes its effect *in business terms*.

1. order service: create the order (compensation: cancel the order);
2. payment service: charge the card (compensation: refund);
3. stock service: reserve the goods (compensation: release them).

If step 3 fails (no stock), the saga runs the compensations of steps 2 and 1 in reverse order. Two warnings. First, **a saga is not isolated**: between steps 1 and 3, other clients can see an order that is not yet paid or an amount that is charged and will be refunded. The anomalies of L12 are back, now at the level of the business, and the design must allow for them (an order has a status "pending"). Second, a compensation is not a rollback: an e-mail that was sent cannot be unsent; a refund is a new event.

A saga needs a reliable way to start the next step after a local commit. If the service commits its change and then crashes before it sends the message "step 2 may start", the order stays half done forever. The usual fix is the **outbox pattern**: in the *same local transaction* that changes the data, insert a row into an `outbox` table that says "send this message". Because it is one local transaction, either both the data and the message row exist, or neither. A separate process reads the outbox and delivers the messages, and deletes the rows or marks them sent. If that process crashes after sending and before marking, it sends again: so messages are delivered **at least once**, and the receiver must recognise a duplicate (by a message id) and ignore it.

| Question | 2PC | Saga with outbox |
| --- | --- | --- |
| during the process, can others see an intermediate state? | no (locks are held) | **yes**, by design |
| what if a participant is slow or down? | everybody waits | the saga waits or compensates |
| how is "undo" done? | the database rolls back | you write the compensation |
| what do you give up? | availability and speed | isolation |

**In short:** if you cannot afford to lock two systems together, break the work into local transactions, undo by business actions, and make the message to the next step part of the local commit.

## 10. CAP, stated carefully, and two words that are not the same

You will hear: "CAP says you can have only two of consistency, availability and partition tolerance." That sentence is a slogan, and it is easy to misuse. The statement that was proved is narrower. Let us read it step by step with the vocabulary of this lecture.

- **Consistency** (in CAP): a **linearizable** read; every read returns the result of the latest completed write, as if there were only one copy. It is what a synchronous replica gives, and what the stale read of section 5 does not.
- **Availability**: every request that reaches a working node gets an answer (not an error, not an endless wait).
- **Partition**: the network loses messages between groups of nodes, as in section 7.

**The theorem:** *if a network partition happens, a system cannot be both consistent and available.* The argument fits in a sentence you have already seen: a client writes to the side of the cut that holds the primary; another client reads from the standby on the other side. Either the standby answers (and gives the old value: available, not consistent), or it refuses or waits (consistent, not available). Step 2 of the failover table was exactly the "wait" choice.

**What the theorem does not say.**

| Common misreading | Why it is wrong |
| --- | --- |
| "pick any two of three" | Partitions are not something you can decline; they happen. The real choice is only: *during a partition*, do you give up consistency or availability? |
| "a system is CP or AP, for ever" | The choice may differ per operation: the same database can be strict for payments and lenient for a view counter |
| "CAP says the database is slow or fast" | It says nothing about speed. The cost of staying consistent *without* a partition (waiting for the standby in every commit) is a different trade-off, between latency and consistency |
| "consistency" in CAP is the C of ACID | No. ACID's C means the data obeys its rules (constraints); CAP's C is about all copies agreeing |
| "no partition, so I can ignore CAP" | Slow networks, a crashed node and a long pause look like a partition to the others (section 7) |

**Isolation and consistency are different words.** *Isolation* (L11, L12) is about concurrent transactions *on the same data*: does a transaction see another's half-done work? *Consistency* in the distributed sense is about *copies of the same data*: does a reader see the newest write? A system can have strict isolation on one primary and stale replicas, or serializable transactions across copies only with a great deal of coordination. The names of the levels ("repeatable read", "serializable") say nothing about replicas, and a replica's "eventually consistent" says nothing about isolation.

🔬 **Section Challenge — Distributed transactions and CAP**

**Challenge 4 (Trace):** In the 2PC table, why may the recovery abort after step 4, although both banks voted yes, but must commit after step 5?

<details><summary>Answer</summary>

Before step 5 nobody has been told "commit": the coordinator has not yet made the decision, and a participant that votes yes only promises it *can* commit; the coordinator may still decide to abort (for example, because it crashed, or a third participant said no). After the decision is in the coordinator's log, the outcome is fixed, and some participant may already have committed; aborting would give a mixed result. So the decision record is the dividing line.

</details>

**Challenge 5 (Correct the misconception):** A colleague says: "Our store is available and partition tolerant, so by CAP it cannot be consistent; that is why customers sometimes see old prices." What is wrong with this?

<details><summary>Answer</summary>

CAP only forces the trade-off *while a partition is happening*. Old prices on a normal day come from asynchronous replication lag (section 5), not from CAP: with no partition, a system can be both available and consistent. The colleague would need to say which copy answers, how far behind it is, and whether the store would prefer to refuse requests during a real partition.

</details>

**Challenge 6 (Design):** An order shop wants to charge a card in a payment service and then record the order in its own database. Which two failures can leave the two inconsistent, and how does the outbox pattern help with one of them?

<details><summary>Answer</summary>

(1) The card is charged, then the shop crashes before it records the order: money without an order. (2) The order is recorded, then the message to charge the card is never sent: an order without a charge. The outbox helps with (2): the order row and the "please charge" message row are written in one local transaction, so the message exists whenever the order exists. For (1) the payment service must be idempotent (a retried request with the same id charges once) and the shop must be able to find and refund charges that have no order, which is a saga compensation.

</details>

---

# Part 3 — Other ways to store data

## 11. Columns: a store for questions about many rows

L07 compared a row layout with a column layout for one query (`sum` of one column of eight). Let us see what an analytical query needs. A warehouse table has 1,000,000 rows and 12 integer columns; the question is `sum(amount) group by region`, which uses 2 of the 12 columns. How many pages does each layout read? (SIMULATION, `python demo_l14.py colstore`; the row layout uses the row header and slot sizes of L07.)

| layout | pages read |
| --- | --- |
| row store: whole rows on every page | 9346 |
| column store: columns amount and region only (2 columns) | 978 |
| column store, region sorted and run-length coded, amount packed in 10 bits | 154 |

Three effects, one after another. (1) *Fewer columns read*: 9,346 pages down to 978, because the other ten columns are not touched. (2) *Similar values together*: a column holds values of one kind, so **compression** works well. If the table is sorted by region, the region column is 20 runs of equal values and shrinks to a handful of numbers (**run-length coding**), and an amount below 1,000 needs 10 bits instead of 32. (3) The result, 154 pages, is about 60 times fewer than the row layout.

The cost is on the other side: fetching **one whole row** needs one page from each column (12 pages against 1). Inserting one row touches 12 places, and updating in place is awkward. So column stores suit *analytics*: few queries that scan many rows and read few columns, loaded in batches. Row stores suit *transactions*: many small reads and writes of whole rows. PostgreSQL is a row store; a warehouse product (or an extension) is a column store. The reason for the 60 is the counted pages above, not the label on the product.

**Choose a column store when** your questions are aggregates over many rows and a few columns, the data is loaded in batches and rarely changed, and you can live with slow single-row lookups.

## 12. Documents: JSONB in PostgreSQL against a document store

An order has a customer, a date and a list of items. A **document model** stores the whole order as one nested document; a relational design splits it into `orders` and `order_item` tables. PostgreSQL can do both, because it has a document type (`jsonb`). Let us model one case both ways, with 20,000 orders of one to five items, and count what three questions read (`python demo_l14.py docs`):

| question | pages read, relational | pages read, document |
| --- | --- | --- |
| one order with its items | 6 | 3 |
| total quantity of product p07 over all orders | 326 | 625 |
| all orders of customer 5 (the relational side has an index) | 19 | 23 |

(The tables have 109 pages for `orders`, 326 for `order_item`, 625 for the documents.) Reading it:

- *One order with its items.* The document is in one place (3 pages: the index and the row), the relational version needs the order and its items from two tables (6 pages). This is the strength of the document model: **data that is read together is stored together**.
- *A question across all orders.* The relational `order_item` table holds only product and quantity (326 pages). The documents hold every field of every order, and the server must unpack each one: 625 pages. The document model is clumsy for questions that cut *across* documents.
- *Orders of one customer.* The relational table has an ordinary index; the document uses a GIN index on the JSON, which also works (23 pages against 19), the difference is small.

And the cost of changing one thing:

```text
$ python demo_l14.py docs
changing the quantity of one item: relational wrote 242 bytes of WAL, document wrote 599 bytes
```

Updating one number inside a document rewrites the whole document (jsonb values are replaced, not edited in place); the larger the document, the larger the log record and the bigger the new row version of L12.

So what does a dedicated document store (MongoDB, for example) add over `jsonb`? Mainly an *operational* model: documents are the unit of sharding and replication, and the system is built around them. It does not remove the problems above: relations between documents are still yours to keep, and a question across documents still reads many of them. What is lost compared to PostgreSQL is the planner's ability to join and the constraints of L06. **Choose documents when** the data is naturally a nested thing that is read and written as a whole, its shape changes often, and you rarely ask questions across documents. **Choose the relational form when** the same facts are used in many ways, or rules between them (keys, constraints) must hold.

## 13. Key-value stores and graphs, honestly

**Key-value store.** The interface is `get(key)`, `put(key, value)`, `delete(key)` and nothing more. In return you get what sections 3 and 4 need: a single key tells you which machine, so it scales out easily and answers in one round trip. What you give up: no query by anything but the key (you must maintain your own indexes), no joins, usually no multi-key transactions. **Choose it when** you only ever look up by a known id: a session store, a cache, a shopping cart, a counter, a feature flag.

**Graph database.** Relationships are the data: nodes and edges, with a query language for *paths* ("friends of friends who like X"). In SQL you can do it with the recursive queries of L03, and for a few hops on moderate data that is fine. A graph store keeps the edges next to the nodes so that following a link costs a pointer step instead of an index lookup, which pays off for long, unpredictable paths. What you give up: it is a niche tool for the rest, analytical aggregates are weaker, and sharding a graph (cutting the edges!) is hard. **Choose it when** your central question is about paths and neighbours of unknown depth: recommendations, fraud rings, network or dependency analysis.

| If your main need is… | Look at | Because |
| --- | --- | --- |
| transactions, rules, many ways of asking | a relational database | rows, constraints, joins, SQL |
| scans and aggregates over very many rows | a column store | counted pages: section 11 |
| whole nested objects read and written together | documents (`jsonb` first) | section 12 |
| lookup by one key, huge scale | key-value | sections 3 and 4 |
| paths of unknown length | a graph | section 13 |

## 14. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| One shard is at 100% and the others idle | a hot key or a counting shard key | rows and requests per shard | a key that spreads the writes; split hot customers; a hash on top of a range |
| Adding a machine moves most of the data | `key mod N` | simulate the move with the real keys | consistent hashing or a bucket table |
| "I saved it, and the page shows the old value" | a read from a replica that is behind | compare `replay_lsn` with the LSN of your write | read-your-writes from the primary, or wait for the position |
| The primary stops accepting commits | synchronous standby gone | `wait_event = SyncRep` in `pg_stat_activity` | restore the standby; a second standby with "any 1"; change the setting knowingly |
| Rows written on the old primary after failover are missing | asynchronous replication | compare the old primary's log with the new one | synchronous replication for important data; accept and document the loss window |
| Two primaries after a network problem | promotion without a majority | two machines that are not in recovery | a manager with a quorum; fence the old primary (stop it for sure) |
| Locks held and nobody working | an in-doubt prepared transaction | `pg_prepared_xacts` | commit or roll back by the coordinator's log; monitor their age |
| A query on a partitioned table scans all partitions | the condition does not name the key, or hides it in a function | `EXPLAIN` lists the partitions | filter on the partition column directly |
| A saga leaves orders half done | a crash between local commit and message | orders without a payment for a long time | outbox in the same local transaction; idempotent receivers |

## 15. The lecture on one page

- First say which problem you have: **too much data** (partition, shard), **too many reads** (replicas), **a machine may die** (replication, failover).
- **Partitioning** splits one table inside one server; pruning needs the key in the condition; `DETACH` drops old data cheaply.
- **Sharding** splits over machines by a key: range keeps neighbours together and can burn one shard; hash spreads evenly and scatters range queries; a hot key hurts either way. `mod N` moves about 80% of the keys when N goes from 4 to 5; consistent hashing about 1/(N+1).
- A **physical standby** replays the primary's log; its lag is an LSN difference; reads on it can be stale.
- **Asynchronous** replication can lose acknowledged commits at failover; **synchronous** loses none but stops the primary when the standby is gone.
- **Split brain** is two primaries; a **majority** prevents it because two majorities share a box. Odd sizes.
- **Two-phase commit**: vote, then decide. No decision logged: abort. Decision logged: carry it out. In-doubt participants block and keep locks, also across a crash.
- **Saga**: local transactions with compensations, no isolation; **outbox**: the message is a row in the same local transaction; receivers must ignore duplicates.
- **CAP:** during a partition you cannot have both linearizable reads and answers from every node. It is not "pick two", and its C is not the C of ACID.
- Columns win on scans of few columns (9,346 pages down to 154 in the simulation); documents win for data read together; key-value for lookup by key; graphs for paths.

## 16. Can you explain it?

1. Give an example for each of the three problems of section 1 and name the matching remedy. Why does a replica not help with too much data?
2. Why does a query that does not name the partition key scan every partition?
3. Why does the shard key `order id` by range put all new writes on one shard, and how does hashing change that, and what does it cost?
4. Why do 80% of the keys move when you go from 4 to 5 shards with `mod N`? Describe in words what consistent hashing does instead.
5. A user saves a profile and the next page shows the old one. Where was it read from, and name two ways to prevent that.
6. What exactly can be lost with asynchronous replication, and what exactly stops with synchronous replication?
7. Prove with five boxes that two groups cannot both have a majority.
8. In two-phase commit, which moments of a coordinator's death leave the participants stuck, and why can they not decide alone?
9. What does a saga give up compared with a distributed transaction?
10. State CAP correctly in two sentences and name two things people wrongly conclude from it.

**Next:** week 15 is review, presentations and the [final exam](../exam/EXAM.md). In the [ticket office project](../project/PROJECT_Ticket_Office.md), check what concurrent clients can do and what your service sees after a database restart.

## Common misconceptions

Replication makes copies. Sharding divides data into parts. They can be combined, and each changes which failures the application needs to handle.

## Key terms

A shard owns a subset of the data. A replica maintains a copy. A prepared participant has recorded that it can complete the final transaction decision.

## Self-test

Predict the result before opening the answers.

1. How does table partitioning on one server differ from sharding?
2. Can an asynchronous replica lag behind a successful write?
3. Why does a key that groups many orders for one customer change shard load?
4. A prepared participant cannot contact the coordinator. Can it assume the transaction aborted?
5. What can a compensation do after a service has committed?
6. Why include a message ID when delivering events from an outbox?

<details><summary>Worked answers</summary>

1. Partitioning reorganises rows locally. Sharding places subsets on separate servers.
2. Yes. The primary can acknowledge before the replica applies the change.
3. One active customer can send a disproportionate share of operations to one shard.
4. No. It must learn the decision or follow a protocol that can establish it.
5. Record a new business operation that counteracts the earlier effect where the domain allows it.
6. A retried delivery may reach the consumer more than once. A stable identity lets the consumer recognise a repeated event.

</details>

## Reading

- DSC Ch 20 *Database System Architectures*, Ch 21 *Parallel and Distributed Storage*, Ch 23 *Parallel and Distributed Transaction Processing*, Ch 10 *Big Data*.
- PG Ch 26 *High Availability, Load Balancing, and Replication*; PG Ch 5 *Data Definition* for partitioning.

Chapter numbers and titles were checked on 2026-12-10 against the book's own slide page and the PostgreSQL 17 manual; the explanations in this lecture are this course's own, not the books'.
