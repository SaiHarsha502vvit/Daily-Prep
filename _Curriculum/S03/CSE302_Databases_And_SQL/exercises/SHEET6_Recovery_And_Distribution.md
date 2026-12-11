> **Navigation**: [← B3-DB syllabus](../README.md) · Weeks 13–14 · Lectures: [L13](../lectures/L13_Recovery_And_The_Write_Ahead_Log.md), [L14](../lectures/L14_Beyond_One_Machine.md) · Lab: [Lab 8](../labs/LAB8_Crash_Recovery.md)

# Exercise Sheet 6 — Recovery and Distribution

**How to use this sheet.** Work on paper first; a wrong answer you reasoned out yourself teaches more than a right one you read. Exercises 1, 3, 4, 8 and 9 test outcome 10 of the [syllabus](../README.md) (explain recovery after a crash) and 2, 5, 6, 7 and 10 its second half (what changes when data is spread over several machines). ★ is a warm-up, ★★ the core, ★★★ the level of the exam. The solutions are in the collapsed blocks, and the grading notes say what earns full, partial and no credit. Every computed answer is reproduced by [`sheet6_check.py`](../labs/lab8/sheet6_check.py) (`python sheet6_check.py`, in `labs/lab8/`; no server needed).

---

### Exercise 1 ★ — What does recovery have to do? (L13 §3-4)

Four engines differ in two choices: whether **commit writes the changed pages to disk** (force) and whether the buffer pool **may write pages of unfinished transactions** (steal). For each engine, say whether its recovery needs **redo**, **undo**, both or neither, and name one thing that goes wrong if you leave out a needed step.

(A) pages written at commit, unfinished pages never written
(B) no page written at commit, any page may be written
(C) pages written at commit, any page may be written
(D) no page written at commit, unfinished pages never written

<details><summary>Solution</summary>

Redo is needed when a committed change may be missing from the disk: that is when commit does *not* write the pages (no force). Undo is needed when an uncommitted change may be on the disk: that is when the pool may write unfinished pages (steal).

| Engine | Force? | Steal? | Recovery needs | What goes wrong without it |
| --- | --- | --- | --- | --- |
| A | yes | no | nothing | (but see below) |
| B | no | yes | redo and undo | a committed transfer is missing; an unfinished change is still on a page |
| C | yes | yes | undo | an unfinished change stays on disk |
| D | no | no | redo | a committed change that was only in memory is lost |

A needs "nothing" only if the commit writes of several pages are atomic, which a disk cannot promise (L13 §3 showed a transfer cut in half: A = 70, B = 50, the sum 120 instead of 150). B is the engine that real systems use, because it is fast; C and D each give up one of the two freedoms.

</details>

**Grading.** Full: all four rows and the reason (force gives redo, steal gives undo is the wrong way round). Partial: three rows. None: a table without a reason.

---

### Exercise 2 ★ — Quorum sizes (L14 §7)

(a) For N = 7, 8 and 9 voting boxes, give the size of a majority and how many boxes may fail while a majority is still possible. What do you notice about 7 and 8?
(b) A network cut splits seven boxes into 3 and 4, and eight boxes into 4 and 4. Who may decide in each case?
(c) Five replicas of a value, W boxes must acknowledge a write and R boxes are asked for a read. List all pairs (W, R) with W + R > 5 such that reads and writes still work when **one** box has failed (so W and R are at most 4). Which pair is left if **two** boxes have failed?

<details><summary>Solution</summary>

(a) Majority is N/2 rounded down, plus 1.

| N | majority | failures tolerated |
| --- | --- | --- |
| 7 | 4 | 3 |
| 8 | 5 | 3 |
| 9 | 5 | 4 |

The eighth box adds nothing: 8 boxes tolerate no more failures than 7, and a majority is bigger. That is why quorum groups have an odd size.

(b) 3 + 4 out of 7: the group of 4 has a majority and may decide; the group of 3 must wait. 4 + 4 out of 8: the majority is 5, so **neither** side may decide; the system stops, which is the safe choice.

(c) With one box failed (W, R both at most 4): (2, 4), (3, 3), (3, 4), (4, 2), (4, 3), (4, 4). With two boxes failed (both at most 3): only **(3, 3)**. A choice such as (5, 1) makes writes impossible after one failure; (1, 5) makes reads impossible.

</details>

**Grading.** Full: all three parts, with the remark on odd sizes and the empty decision in (b). Partial: (c) without the failure condition. None: "majority is half".

---

### Exercise 3 ★★ — How much log does a checkpoint interval cost? (L13 §12)

A table has 20,000 pages. The server does 200 single-row updates per second, each on a uniformly random page. PostgreSQL's log needs, for an update, 71 + 34 = 105 bytes (the change and the commit), except that the **first** update of a page after a checkpoint also carries a full-page image: 3,725 + 34 = 3,759 bytes (the numbers of L13 §12).

(a) With a checkpoint every 300 seconds, how many updates happen? How many *different* pages are touched (expected value: N · (1 - (1 - 1/N)^k) for k random updates on N pages)? How many MB of log are written per interval, and per second?
(b) Repeat for 150 s and for 60 s. How does the log per second change when you checkpoint more often?
(c) Without full-page images the same load would write the same 105 bytes per update. By what factor do the images enlarge the log at 300 s?
(d) Name the benefit and the price of a short checkpoint interval.

<details><summary>Solution</summary>

(a) k = 200 · 300 = 60,000 updates. Distinct pages: 20,000 · (1 - (1 - 1/20,000)^60,000) ≈ 20,000 · (1 - e^-3) ≈ **19,004**. Log: 19,004 · 3,759 + (60,000 - 19,004) · 105 = 71.4 + 4.3 ≈ **75.74 MB** per interval, **0.25 MB/s**.

(b)

| Interval | Updates | Distinct pages | Log per interval | Log per second |
| --- | --- | --- | --- | --- |
| 300 s | 60,000 | 19,004 | 75.74 MB | 0.25 MB |
| 150 s | 30,000 | 15,538 | 59.92 MB | 0.40 MB |
| 60 s | 12,000 | 9,024 | 34.23 MB | 0.57 MB |

The shorter the interval, the more updates are "first updates", and the log per second **grows**.

(c) Without images: 60,000 · 105 bytes = 6.30 MB. The ratio is 75.74 / 6.30 ≈ **12.0**.

(d) Benefit: less log to replay after a crash, so a faster restart (and less log to keep). Price: more log written per second (the images) and more page writes by the checkpointer.

</details>

**Grading.** Full: the counting argument for distinct pages (not "all 60,000 pages"), the table, the factor 12, both halves of (d). Partial: images ignored. None: log per second shrinking with a shorter interval.

---

### Exercise 4 ★★ — RPO and RTO of three backup plans (L13 §14)

The database is 600 GB. Restoring a base backup runs at 200 GB per hour. Replaying the log takes 20 minutes per hour of work that it contains. Compute the worst-case **RPO** (data lost) and **RTO** (time to be back) of each plan, assuming the machine and its disk are lost.

(A) a full copy every night at 02:00, no log archive
(B) a full copy every Sunday at 02:00, plus a log archive that ships every finished segment every 5 minutes
(C) a full copy every night at 02:00, plus the same log archive

Which plan(s) meet "RPO at most 15 minutes and RTO at most 12 hours"? What does the customer's requirement tell you about the *test* you must run?

<details><summary>Solution</summary>

Restoring the copy takes 600 / 200 = **3.0 hours**.

| Plan | Worst RPO | Worst RTO |
| --- | --- | --- |
| A | 24 hours (everything since the last copy) | 3.0 h |
| B | 5 minutes (the log not yet shipped) | 3.0 h + 7 days · 24 h · 20 min/h = 3.0 h + 56 h = **59 h** |
| C | 5 minutes | 3.0 h + 24 h · 20 min/h = 3.0 h + 8.0 h = **11 h** |

Only **C** meets both limits (B has the right RPO and an RTO of almost 60 hours; A has neither). The numbers are worst cases: the disk dies just before the next copy. The requirement says "RTO at most 12 hours", so the only honest evidence is a **restore test** that measures the real restore plus replay time, on a second machine, with the real log: a backup that was never restored is a hope.

</details>

**Grading.** Full: the six figures, plan C, the restore test. Partial: RTO without replay time. None: RPO measured from the restore time.

---

### Exercise 5 ★★ — Which shard key? (L14 §3)

An order table has 60,000 orders for 400 shops, spread over 4 shards. The biggest shop has more than half of all orders (shops are very different in size). The most frequent queries are (1) one order by its id, (2) all orders of one shop for one month, and (3) the daily report over all shops; new orders arrive all day, always with today's date. The program distributes the same synthetic orders as under four keys:

| key | shard 0 | shard 1 | shard 2 | shard 3 | largest shard |
| --- | --- | --- | --- | --- | --- |
| hash(shop) | 15772 | 3454 | 1559 | 39215 | 65.4% |
| hash(order id) | 15117 | 14939 | 14876 | 15068 | 25.2% |
| range(day) | 15189 | 14991 | 14882 | 14938 | 25.3% |
| hash(shop, day) | 14142 | 14617 | 16638 | 14603 | 27.7% |

(a) Name for each key the problem it has or the question it makes cheap. (b) Which key would you choose, and what do you accept in return?

<details><summary>Solution</summary>

(a)

| Key | Problem or advantage |
| --- | --- |
| hash(shop) | Query (2) goes to one shard, but the biggest shop (53.5% of the orders) puts 65.4% of all rows on one shard: a **hot key** |
| hash(order id) | Perfect balance, query (1) goes to one shard; queries (2) and (3) must ask all shards |
| range(day) | Balanced over the year, query (3) for a day is one shard; but all **new** orders have today's date, so one shard takes all writes (**hot shard**: the orders of the last week are all on shard 3) |
| hash(shop, day) | Nearly balanced (27.7%); the orders of the biggest shop are spread over all 4 shards, so the hot shop no longer burns one machine; query (2) for one month asks several shards |

(b) The honest answer depends on the weight of the queries. If (1) dominates and writes must be even: **hash(order id)**, accepting that (2) and (3) ask every shard (a scatter-gather that can be run in parallel). If (2) is the main query and shops are big: **hash(shop, day)**, accepting that a month is several shards. `range(day)` is wrong for the write load; `hash(shop)` is wrong for the skew. A solution that names the cost it accepts earns full credit.

</details>

**Grading.** Full: the hot key and the hot shard named with the numbers, a choice with its price. Partial: a choice without the price. None: choosing hash(shop) because "queries stay on one shard".

---

### Exercise 6 ★★ — The price of growing from 6 to 8 machines (L14 §4)

(a) With `key mod N`, what share of the keys changes machine when N goes from 6 to 8? Compute it exactly (hint: look at 24 consecutive keys). (b) The program also tries a ring with 64 points per machine for 60,000 keys: 14,714 move. How does this compare with the fair share of the two new machines? (c) A third design cuts the key space into 24 fixed **buckets** (4 per machine today) and keeps a table bucket to machine. Describe a move to 8 machines that touches the fewest buckets, and its cost. (d) Why is the table approach attractive to operators although consistent hashing is "automatic"?

<details><summary>Solution</summary>

(a) A key keeps its machine only if k mod 6 = k mod 8. Over 24 consecutive keys (the least common multiple of 6 and 8) this holds for k = 0, 1, 2, 3, 4, 5 and none of the others, so **6 of 24 stay and 18 of 24, 75%, move**. The simulation on 60,000 keys gives 44,992 = 75.0%.

(b) The fair share of the two new machines is 2/8 = **25%**. The ring moved 14,714 of 60,000 = **24.5%**: about the fair share (the exact value varies with the points).

(c) Each of the 8 machines should hold 3 buckets. Take 1 bucket from each of the 6 old machines (leaving them 3 each) and give 3 to each new machine: **6 buckets of 24 move = 25%**, and you choose which ones.

(d) The table is explicit: you can see and plan the move, move one bucket at a time, throttle it, and undo it; and you can place hot buckets on separate machines. A ring decides by arithmetic and is harder to steer. In return the table must itself be stored reliably and read by every client or router.

</details>

**Grading.** Full: 75% with the 24-key argument, about 25% for the ring and the buckets, one operational reason. Partial: the 75% without argument. None: "1/8".

---

### Exercise 7 ★★ — A participant fails in two-phase commit (L14 §8)

Coordinator C runs a transaction on participants A and B: C sends PREPARE to both, collects the votes, writes COMMIT in its log if both said yes, then sends COMMIT PREPARED to both. For each of the four moments, say what **B** has on disk after it restarts, what B asks or does, and how the transaction ends:

(a) B fails before it received PREPARE.
(b) B fails after it voted yes, before any decision.
(c) B fails after C wrote COMMIT, before B received it.
(d) B fails after it committed, before C learnt that.

<details><summary>Solution</summary>

| Moment | B after the restart | What happens | End |
| --- | --- | --- | --- |
| (a) before PREPARE | nothing durable, not prepared | C gets no vote (or an error) and decides to **abort**; A rolls back its prepared work | abort |
| (b) yes, no decision | **still prepared**: its promise is in its log, with its locks | B asks C. If C has decided nothing yet, B (and A) **wait**; C decides later (commit if all voted yes, abort if C never got A's vote) | decided by C |
| (c) COMMIT logged, B did not get it | still prepared | B asks C, learns COMMIT, runs `COMMIT PREPARED` | commit |
| (d) B committed, C did not learn | transaction already committed | C repeats COMMIT PREPARED when it reconnects; B answers "already done" (the repeat is harmless: commit messages must be **idempotent**) | commit |

The rule behind all four: *a prepared participant never decides alone; it asks the coordinator; the coordinator's log is the truth: no decision means abort is allowed, a logged decision must be carried out.* Case (b) is the only one in which something **waits**, and during that wait B keeps its locks.

</details>

**Grading.** Full: all four, with "still prepared" in (b) and the idempotent repeat in (d). Partial: three rows. None: B decides to commit by itself.

---

### Exercise 8 ★★★ — A recovery by hand (L13 §9-10)

Pages Q1 to Q4 hold the values 50 at the start. This is the log; a checkpoint began at 120 and its end record (LSN 140) lists transactions X (last LSN 130), Y (110) and dirty pages Q1 (first LSN 100), Q2 (110), Q3 (130):

| LSN | record | txn | page | change | previous record of the txn |
| --- | --- | --- | --- | --- | --- |
| 100 | update | X | Q1 | +4 | 0 |
| 110 | update | Y | Q2 | -3 | 0 |
| 120 | begin_checkpoint | | | | |
| 130 | update | X | Q3 | +1 | 100 |
| 140 | end_checkpoint | | | | |
| 150 | update | Z | Q1 | +2 | 0 |
| 160 | commit | Y | | | 110 |
| 170 | update | X | Q2 | -6 | 130 |
| 180 | end | Y | | | 160 |
| 190 | update | W | Q4 | +5 | 0 |
| 200 | commit | Z | | | 150 |
| 210 | update | X | Q1 | +7 | 170 |

The power fails after LSN 210. The disk holds (page LSN, value): Q1 (100, 54), Q2 (110, 47), Q3 (0, 50), Q4 (190, 55).

(a) Run the **analysis**: the transaction table and the dirty page table at the end, the winners and the losers.
(b) Where does **redo** start, and for each update record from there, what is the decision?
(c) Run **undo**: in which order are the records undone, and which compensation records (with `undoNext`) and end records are written, starting at LSN 220?
(d) Give the final values and check them against "start values plus only the committed transactions".

<details><summary>Solution</summary>

(a) Read from LSN 120. Update 130: X:130, Q3 enters with 130. At the end record the checkpoint tables are merged in: X:130, Y:110; Q1:100, Q2:110, Q3:130. Then 150 Z:150; 160 Y:160; 170 X:170; 180 Y ends (removed); 190 W:190 and Q4 enters with 190; 200 Z:200 (committed); 210 X:210. Result:

- transaction table: X:210, Z:200, W:190; dirty page table: Q1:100, Q2:110, Q3:130, Q4:190.
- **Winners:** Y (finished) and Z (committed, no end record: write one, LSN 220). **Losers:** X (last LSN 210) and W (190).

(b) Redo starts at the smallest first LSN: **100**.

| LSN | record | page LSN before | decision |
| --- | --- | --- | --- |
| 100 | X Q1 +4 | 100 | skip (page has seen it) |
| 110 | Y Q2 -3 | 110 | skip |
| 130 | X Q3 +1 | 0 | apply: Q3 = 51 |
| 150 | Z Q1 +2 | 100 | apply: Q1 = 56 |
| 170 | X Q2 -6 | 110 | apply: Q2 = 41 |
| 190 | W Q4 +5 | 190 | skip (stolen page already on disk) |
| 210 | X Q1 +7 | 150 | apply: Q1 = 63 |

(c) Undo takes the highest next LSN among the losers each time: X:210, W:190, X:170, X:130, X:100.

| Undo | Log record written | Value |
| --- | --- | --- |
| 210 (X) | CLR 230: Q1 -7, undoNext 170 | Q1 = 56 |
| 190 (W) | CLR 240: Q4 -5, undoNext 0; then end 250 | Q4 = 50 |
| 170 (X) | CLR 260: Q2 +6, undoNext 130 | Q2 = 47 |
| 130 (X) | CLR 270: Q3 -1, undoNext 100 | Q3 = 50 |
| 100 (X) | CLR 280: Q1 -4, undoNext 0; then end 290 | Q1 = 52 |

(d) Q1 = 52, Q2 = 47, Q3 = 50, Q4 = 50. Start values plus only Y (Q2 -3) and Z (Q1 +2): Q1 = 52, Q2 = 47, Q3 = 50, Q4 = 50. Equal. (The program `sheet6_check.py` computes all of this independently.)

</details>

**Grading.** Full: both tables of (a), redo start 100 with the seven decisions (including the two skips for different reasons), the five-step undo in the right order with `undoNext`, and the check. Partial: redo and undo right but analysis missing. None: undoing X completely before W, or undoing in LSN order from the oldest.

---

### Exercise 9 ★★★ — The power fails during the undo (L13 §11)

Take the log of exercise 8. The first recovery writes the end record of Z (220) and the compensation records 230 (X, Q1 -7, undoNext 170) and 240 (W, Q4 -5, undoNext 0), and the power fails right after 240 was flushed; no page was written.

(a) What is the state of the log, and who are the losers now, with which last LSNs? (b) What does redo do with the two compensation records? (c) What does undo do at the compensation records, and which records are written? (d) How many compensation records does the log contain at the end, and why is that the right number? (e) What would have gone wrong if undo had ignored `undoNext` and followed the `prev` of a compensation record?

<details><summary>Solution</summary>

(a) The log ends with 220 (end Z), 230 and 240. The losers are **X with last LSN 230** and **W with last LSN 240**.

(b) Redo repeats history, the compensation records included: after the other records, 230 is applied to Q1 (page LSN 210 < 230: Q1 = 56) and 240 to Q4 (page LSN 190 < 240: Q4 = 50).

(c) The highest next record is W's 240, a CLR whose `undoNext` is 0: nothing is left to undo, so only an **end record for W (250)** is written. Then X's 230, also a CLR: jump to its `undoNext` 170 (**no new CLR**: 210 is not undone twice). Then 170, 130, 100 as before: CLR 260 (Q2 +6, undoNext 130), CLR 270 (Q3 -1, undoNext 100), CLR 280 (Q1 -4, undoNext 0), end 290. Final values: Q1 = 52, Q2 = 47, Q3 = 50, Q4 = 50, the same as without the second failure.

(d) **5** compensation records (230, 240, 260, 270, 280) for the **5** updates of the losers (X: 100, 130, 170, 210; W: 190). Each update is compensated exactly once however often the power fails: the CLR is the log's way to remember "this undo is done".

(e) After 230 the recovery would go back to 210 (`prev` of the CLR is the previous record of X) and undo it again: Q1 would get -7 twice and end 7 too low (Q1 = 45 instead of 52), and in general each failure would add another wrong undo.

</details>

**Grading.** Full: the losers with 230 and 240, redo of the CLRs, "end only" for W, the jump over 230, the count 5 with the reason. Partial: the final values without the CLR mechanism. None: restarting the whole undo from scratch and undoing 210 again.

---

### Exercise 10 ★★★ — Correct the argument about CAP (L14 §10)

A colleague writes in a design document:

> "CAP says we can only have two of consistency, availability and partition tolerance. We run in one data centre with a reliable network, so we do not need partition tolerance, which lets us have both consistency and availability. Our replicas are asynchronous, but since we are 'CA', reads from them are consistent. If we ever want to be 'AP' we will switch the database."

Find at least four mistakes and say what is true.

<details><summary>Solution</summary>

1. **"Pick two of three" is a slogan.** The theorem says: *during a network partition* a system cannot be both consistent (linearizable reads) and available (every working node answers). Without a partition, a system can be both.
2. **Partition tolerance is not an option you can switch off.** Partitions are caused by cables, switches, overloaded or paused machines, slow networks and software bugs; a "reliable network" is a hope, not a design. A system without partition tolerance just fails badly (for example split brain) when one happens.
3. **Asynchronous replicas are not consistent in this sense.** The standby demo of L14 §5 shows a replica that does not see a committed write for a while (lag), and the failover demo of §6 shows acknowledged commits that a promoted standby does not have. That is a stale read even with no partition at all, caused by the choice "asynchronous", not by CAP.
4. **The choice is not once and for all.** A system can behave one way for some operations (payments: stop rather than answer wrongly) and another for others (view counters: answer with old data), and it can change during a failure.
5. **Consistency here is not ACID's C and not isolation.** CAP's C is that all copies agree on the latest write; isolation is about concurrent transactions on the same data (L11, L12).

</details>

**Grading.** Full: four mistakes, each with the correct statement, including "the trade-off exists only during a partition". Partial: two or three. None: only restating the slogan.
