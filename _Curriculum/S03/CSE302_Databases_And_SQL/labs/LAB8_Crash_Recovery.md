> **Navigation**: [← B3-DB syllabus](../README.md) · Week 13 · Lecture: [L13](../lectures/L13_Recovery_And_The_Write_Ahead_Log.md) · Exercises: [Sheet 6](../exercises/SHEET6_Recovery_And_Distribution.md)

# Lab 8 — Crash Recovery: Build an Engine That Survives the Power Cut

| | |
| --- | --- |
| **Goal** | See what a power failure leaves on a disk. Then write a small storage engine on a simulated disk: write-ahead logging with steal and no force, commit and abort, a fuzzy checkpoint, and recovery with analysis, redo and undo. Finally crash the real PostgreSQL server on a scripted mixture of transactions and predict what survives. |
| **Outcomes tested** | B3-DB outcome 10 (explain recovery after a crash) |
| **Time** | about 10 hours (steps 1-2: 1, Part A: 7, Part B: 2) |
| **Environment** | Python 3.10 or newer for Part A (no server needed); the course server ([`pgcourse.py`](pgcourse.py)) for Part B |
| **Files** | [`lab8/`](lab8/): the simulated disk [`disk.py`](lab8/disk.py) (do not edit), **your file [`lab8_student.py`](lab8/lab8_student.py)**, graders `check_lab8.py` and `check_lab8b.py`, Part B scenario `partb.py`, **your file `lab8_prediction.txt`**, helper steps `step1_disk.py` and `step2_inspect.py`, wrong solutions in [`mutants/`](lab8/mutants/) |
| **Graded by** | Part A: `python check_lab8.py lab8_student.py` must print `RESULT: ALL PASS` (exit code 0; about 10 seconds). Part B: `python check_lab8b.py lab8_prediction.txt` must print `RESULT: ALL PASS` |
| **Verified on** | PostgreSQL 17.4 and Python 3.13 on Windows 11 |

## Setup

Work on a copy, so that the repository stays clean. From this course's `labs/` folder:

```bash
mkdir ~/db-lab8 && cp pgcourse.py check_setup.py ~/db-lab8/ && cp -r lab8 ~/db-lab8/ && cd ~/db-lab8
python check_setup.py | tail -1          # expected: RESULT: ALL PASS (only Part B needs the server)
cd lab8
```

## Step 1: What does a power failure leave? (predict, then run)

[`disk.py`](lab8/disk.py) is the disk you will work on. Read its docstring first: the **log** is append-only and has a volatile tail until `flush()`; the **pages** go into a volatile cache until `sync_pages()`; `power_cycle()` throws both caches away. Now open `step1_disk.py`. **Before you run it**, write down: how many log records exist after the power failure? Does page 0 hold its change? Page 2? Does writing a page with LSN 5 while the log is empty count as a violation?

```bash
python step1_disk.py
```

```text
$ python step1_disk.py
before the power failure: log has 2 records (1 flushed), 3 page writes, 1 log flushes
after:  log has 1 records
after:  page 0 = Page(lsn=1, rows={0: 5})
after:  page 2 = Page(lsn=0, rows={})
write-ahead violations after writing a page with LSN 5 while the log is empty: 1
```

**Check.** The commit record was appended but never flushed: it is gone, so a transaction whose commit call returned *before the flush* would be lost. Page 0 was synced and survives; page 2 was not synced and is empty again. The disk counts the violation of the write-ahead rule at the moment a page is written.

## Step 2: The rules of the game

Everything you write lives in [`lab8_student.py`](lab8/lab8_student.py), in the class `Engine(disk, frames)`. Whatever you keep in attributes is lost in a power failure; after one, the grader creates a **new** `Engine` on the same disk and calls `recover()`.

**Data.** Integer values; a key that was never written is 0. Key `k` lives on page `k % disk.npages`. A page is a `disk.Page` with `.lsn` and `.rows` (a dict key to value; a key with value 0 may be removed). The operation is **`add(t, key, delta)`**, not "set": additions are not idempotent, so a redo that ignores the page LSN gives wrong numbers, and an undo that is done twice does too. (`put` is given: it is an `add`.)

**The buffer pool.** At most `frames` pages may be in memory. When it is full and another page is needed, one page leaves: if it is dirty it must be written first. **Which pages may be written is not restricted:** pages of unfinished transactions leave too (steal). The pool must not make you write pages at commit (no force).

**Log records** are dicts that you design, with these names because the grader reads the log: `{"type": "update", "txn", "prev", "key", "delta"}`, `{"type": "clr", "txn", "prev", "key", "delta", "undo_next"}`, and `"commit"`, `"abort"`, `"end"` with `"txn"` and `"prev"` (the previous record of the same transaction, 0 if none), plus `"begin_checkpoint"` and `"end_checkpoint"` with whatever you need.

Run the grader on the untouched starter first. Every line must say FAIL:

```bash
python check_lab8.py lab8_student.py
```

```text
[FAIL] T1 basics: Task 1 (begin) is not written yet
...
RESULT: SOME FAILED
```

## Step 3: Part A, the four tasks

Do them in this order, running the grader after each. Use `python step2_inspect.py lab8_student.py` to print the log your engine wrote for three small transactions, together with the counters of the disk.

**Task 1: the pool, `begin`, `add`, `get`.** `add` writes the log record **first** (`disk.append`), then changes the page in memory and sets its LSN to the record's number. Remember for each dirty page the LSN of its **first** change since it was last written (the dirty page table of L13). When a dirty page leaves the pool, flush the log if `disk.flushed_lsn()` is smaller than the page LSN, then `disk.write_page`. (This is the line the grader watches: `wal_violations`.) `begin` returns a number that never appeared in the log, also after a crash.

**Task 2: `commit` and `abort`.** `commit` appends a commit record and flushes the log; it returns only then, and it writes **no data page**. `abort` undoes the transaction's records newest first; each undo step changes the page and appends a **compensation record** (`clr`) whose `undo_next` is the `prev` of the record it undid; then an `end` record.

**Task 3: `checkpoint(between=None)`.** Append `begin_checkpoint`, flush; write out the dirty pages one after the other (log first, as always); after each page call `between()` if it is given (the grader uses it to run another transaction in the middle of your checkpoint: that is what makes the checkpoint fuzzy); `sync_pages()`; append `end_checkpoint` holding the transaction table and the dirty page table as they are **then**; flush; and only now `disk.set_master(lsn of begin_checkpoint)`.

**Task 4: `recover()`.** Called on a new Engine, also on an empty disk. Three passes, as in L13: **analysis** from `disk.master()` (or the first record) to the end, building the transaction table and the dirty page table (merge the tables of the `end_checkpoint` record; a transaction that has a commit or end record is not a loser); **redo** from the smallest first LSN, applying an update or `clr` record only if the page LSN is smaller than the record's LSN; **undo** of the losers, newest record first among all of them, writing a `clr` for every step and an `end` when a transaction has nothing left; write `end` for committed transactions that have none; flush at the end.

Use `disk.read_log(lsn)` and `disk.last_lsn()` to read the log. The disk counts every read, which is how the grader sees whether you read the whole log.

**When everything is done** the grader prints (the numbers depend on how your records are laid out, for example in T8 and T9):

```text
[PASS] T1 basics: add, get, put, commit, abort, two transactions at once, more pages than frames
[PASS] T2 crash everywhere: 501 crash points in 14 random histories: every transaction whose commit returned is complete, every other one has left no trace
[PASS] T3 write-ahead rule: 193 crash points with a pool of 2 frames (many evictions): no page ever reached the disk before its log record
[PASS] T4 crash inside recovery: ... crash points in 8 histories, and for each of them a power failure after every operation of recover(), plus second failures
[PASS] T5 recovering twice: ... crash points: recovery twice, and recover() on an already recovered disk, give the same contents
[PASS] T6 rollback is logged: ... rolled back transactions: one compensation record per undone update, even after failed recoveries
[PASS] T7 checkpoint while others write: 217 crash points in checkpoints that run while transactions write, with open transactions across the checkpoint
[PASS] T8 checkpoint shortens recovery: recovery reads 967 log records without a checkpoint (the log has 486; it is read twice) and only 9 with one
[PASS] T9 no force at commit: 60 commits: 0 page writes, 62 log flushes, and everything is there after a crash
[PASS] T10 steal: big transaction, small pool: one transaction changes 6 pages with a pool of 2 frames: commit and abort both work (steal)
[PASS] T11 life after recovery: four crashes in a row with work in between, and a new transaction after recovery
RESULT: ALL PASS
```

## Step 4: Part B, the real server (predict first)

You have built the mechanism; now watch the real one. `python partb.py script` prints the scenario that the grader plays on the course server: a mixture of committed, rolled back and still open transactions, one `CHECKPOINT`, and then `pgcourse.py crash`. **Before you run anything else**, open `lab8_prediction.txt` and write down, for the moment after the restart:

- `survivors`: the ids of the rows that exist, in order, as `1,2,3`;
- `note_of_1`: the note of row 1;
- `versions_on_page`: how many row versions are **physically** on page 0 (the aborted and unfinished ones included: think of L12 and section 12 of L13);
- `first_update_page_image` and `second_update_page_image` (`yes` or `no`): after a checkpoint, does the WAL record of the first update of a page carry a full-page image, and the second update of the same page?

Then look at what really happens, and read the WAL of the two updates with `pg_walinspect`:

```bash
python partb.py run
python partb.py wal
```

```text
rows that survived the crash: ids 1,2,3,7,9
note of row 1: a
row versions physically on page 0 after the restart: 10
update 1:
   Heap/HOT_UPDATE: 3725 bytes, of which page image: 3660
   Transaction/COMMIT: 34 bytes, of which page image: 0
update 2:
   Heap/HOT_UPDATE: 71 bytes, of which page image: 0
   Transaction/COMMIT: 34 bytes, of which page image: 0
```

The grader makes its **own** run and compares it with your file, so copying these lines in only teaches you nothing; the point is to be right *before* you look. Grade yourself:

```bash
python check_lab8b.py lab8_prediction.txt
```

**Check.** For every line you got wrong, say in one sentence which part of the lecture you had mixed up (which transactions have a commit record in the flushed log; what redo does with the versions of the losers; why the first change after a checkpoint is expensive). Part B asks you to be right about the *reasons*; the grader only sees the answers.

## How the grader decides

Testing recovery by running a few crashes proves little: the dangerous moment is always one you did not try. So the grader tries them **all**.

1. It builds random **histories** of transactions (begin, add, commit, abort, checkpoint, and checkpoints during which another transaction writes). Transactions that are open at the same time never touch the same key.
2. It counts the operations the disk performs in a history (every `append`, `flush`, `write_page`, `sync_pages`, `set_master`, and one "tick" between any two calls of your code). Then for **every** number *i* it replays the history and cuts the power after operation *i*, creates a new `Engine` and calls `recover()`.
3. It checks what must hold, not how you did it: every transaction whose `commit` call **returned** is in the contents completely; every other transaction left no trace (a transaction whose `commit` was running when the power failed may be either there completely or not at all); the disk never saw a page before its log record; recovering twice, or calling `recover()` on an already recovered disk, gives the same contents.
4. For **crash inside recovery** it takes every crash state again and cuts the power after every operation of `recover()` itself, and in some cases a second time, before a clean recovery.
5. **Certificates** that only a correct engine has: after a rollback or a recovery, every transaction that ended without a commit has exactly one `clr` per `update` (T6); after a checkpoint, recovery reads at most an eighth of the log (T8); 60 commits on six hot pages cause at most 6 page writes (T9); a transaction that dirties 6 pages with a pool of 2 frames works, which a no-steal engine cannot do (T10).
6. Each check runs in its own process with a time limit, so an endless loop in one task does not hide the others. A failure of your code is always a `[FAIL]` line with the reason, never a traceback. The grader also checks that `disk.py` is unchanged.

## How the grader was tested

It was run on the empty starter (11 of 11 checks fail), on the reference solution below (all pass), and on 13 plausible wrong engines, each of which fails. Part B was run on the reference prediction (all pass) and on three wrong predictions. The first failing line of each wrong engine:

| Wrong engine | The mistake | First line that fails |
| --- | --- | --- |
| `m01_force_at_commit` | commit also writes the transaction's pages (force) | `[FAIL] T9 no force at commit: 60 small transactions on 6 hot pages caused 120 page writes: commit must not force the pages to disk (the log is enough); at most 6 are fine` |
| `m02_no_steal` | a full pool of dirty pages is an error (no steal) | `[FAIL] T1 basics: your code raised RuntimeError: buffer full of dirty pages (line 33 of m02_no_steal.py)` |
| `m03_commit_without_flush` | commit returns before the commit record is on disk | `[FAIL] T2 crash everywhere: history [begin t0; begin t1; checkpoint[t0+4@9 during it]; checkpoint[t0+6@3 during it]; t1+3@7; checkpoint[t0-3@9 during it]; commit t0; commit t1; begin t2; commit t2; begin t3; checkpoint[t3+6@6 during it]], power fails after operation 34 of 51 (during or after 'commit'): after recovery the contents are {}, expected {9: 1, 3: 6}` |
| `m04_evict_without_log_flush` | a page is written without flushing the log up to its LSN first | `[FAIL] T2 crash everywhere: history [begin t0; t0+7@11; t0+2@4; begin t1; begin t2; t1+7@7; commit t2; t1-1@9; checkpoint], power fails after operation 18 of 26 (during or after 'checkpoint'): during recovery a page was written before its log record was on disk` |
| `m05_redo_ignores_page_lsn` | redo applies every record, without looking at the page LSN | `[FAIL] T2 crash everywhere: history [begin t0; commit t0; begin t1; abort t1; begin t2; begin t3; t3+2@6; abort t2; t3-5@9; checkpoint[t3+6@10 during it]; begin t4], power fails after operation 24 of 29 (during or after 'checkpoint_mid'): after recovery the contents are {6: 2, 9: -5}, expected {}` |
| `m06_undo_not_logged` | recovery undoes the losers but writes no compensation records | `[FAIL] T4 crash inside recovery: history [begin t0; commit t0; begin t1; abort t1; begin t2; begin t3; t3+2@6; abort t2; t3-5@9; checkpoint[t3+6@10 during it]; begin t4], power fails after operation 20 of 29 (during or after 'checkpoint_mid') (power failed again after operation 2 of recovery): after recovery the contents are {6: 2, 9: -5}, expected {}` |
| `m07_checkpoint_forgets_sync` | the checkpoint writes the pages but does not make them durable before it ends | `[FAIL] T2 crash everywhere: history [begin t0; commit t0; begin t1; abort t1; begin t2; begin t3; t3+2@6; abort t2; t3-5@9; checkpoint[t3+6@10 during it]; begin t4], power fails after operation 26 of 28 (during or after 'checkpoint_mid'): after recovery the contents are {6: -2, 9: 5}, expected {}` |
| `m08_checkpoint_forgets_transactions` | the checkpoint record lists no running transactions | `[FAIL] T2 crash everywhere: history [begin t0; t0+7@11; t0+2@4; begin t1; begin t2; t1+7@7; commit t2; t1-1@9; checkpoint], power fails after operation 25 of 26 (during or after 'checkpoint'): after recovery the contents are {4: 2, 7: 7, 9: -1, 11: 7}, expected {}` |
| `m09_walks_back_through_compensations` | undo follows `prev` of a compensation record instead of `undo_next` | `[FAIL] T4 crash inside recovery: history [begin t0; t0+7@11; t0+2@4; begin t1; begin t2; t1+7@7; commit t2; t1-1@9; checkpoint], power fails after operation 18 of 26 (during or after 'checkpoint') (power failed again after operation 7 of recovery): after recovery the contents are {4: -2, 11: -7}, expected {}` |
| `m10_committed_are_losers` | analysis ignores commit records: a commit without end record is rolled back | `[FAIL] T2 crash everywhere: history [begin t0; begin t1; checkpoint[t0+4@9 during it]; checkpoint[t0+6@3 during it]; t1+3@7; checkpoint[t0-3@9 during it]; commit t0; commit t1; begin t2; commit t2; begin t3; checkpoint[t3+6@6 during it]], power fails after operation 35 of 54 (during or after 'commit'): after recovery the contents are {}, expected {9: 1, 3: 6}` |
| `m11_ignores_checkpoint` | recovery always reads the log from the first record | `[FAIL] T8 checkpoint shortens recovery: after a checkpoint, recovery read 971 log records (the whole log has 488): it must not read the log from the beginning; at most 61 reads are needed` |
| `m12_abort_only_logs` | abort writes its record but does not change the pages back | `[FAIL] T1 basics: after an abort and a commit the contents are {1: 15, 2: 4}, expected {1: 5, 7: 3, 2: 4}` |
| `m13_begin_restarts_numbers` | after recovery transaction numbers start again at 1 | `[FAIL] T11 life after recovery: after recovery begin() returned 1, a number that already appears in the log` |

The three wrong predictions in [`mutants/`](lab8/mutants/) (`prediction_1_...` to `prediction_3_...`) fail at `survivors`, at `versions_on_page` and at `second_update_page_image`; `prediction_4_reference.txt` passes. Try one yourself: `python check_lab8.py mutants/m05_redo_ignores_page_lsn.py`.

## Reference solution

Look at it after your own version passes, or when you have honestly been stuck for an hour.

<details><summary>Reference solution and why it works</summary>

```python
"""Lab 8 reference solution: a small storage engine with write-ahead logging (steal, no-force), a fuzzy checkpoint and
ARIES-style recovery (analysis, redo, undo with compensation records)."""


class Engine:
    def __init__(self, disk, frames=4):
        self.disk = disk
        self.frames = frames
        self.pool = {}          # pid -> Page, least recently used first
        self.dirty = {}         # pid -> rec_lsn: the LSN of the first change since the page was last written
        self.att = {}           # transaction -> LSN of its latest record
        self.next_txn = 1

    # ---- the buffer pool: steal is allowed ------------------------------------------------------------------------
    def _page_of(self, key):
        return key % self.disk.npages

    def _write_back(self, pid):
        page = self.pool[pid]
        if self.disk.flushed_lsn() < page.lsn:          # the write-ahead rule
            self.disk.flush()
        self.disk.write_page(pid, page)
        self.dirty.pop(pid, None)

    def _fetch(self, pid):
        if pid in self.pool:
            self.pool[pid] = self.pool.pop(pid)         # most recently used goes last
            return self.pool[pid]
        if len(self.pool) >= self.frames:
            victim = next(iter(self.pool))
            if victim in self.dirty:
                self._write_back(victim)
            del self.pool[victim]
        self.pool[pid] = self.disk.read_page(pid)
        return self.pool[pid]

    def _apply(self, key, delta, lsn):
        pid = self._page_of(key)
        page = self._fetch(pid)
        value = page.rows.get(key, 0) + delta
        if value:
            page.rows[key] = value
        else:
            page.rows.pop(key, None)
        page.lsn = lsn
        self.dirty.setdefault(pid, lsn)

    # ---- transactions ---------------------------------------------------------------------------------------------
    def begin(self):
        t = self.next_txn
        self.next_txn += 1
        self.att[t] = 0
        return t

    def add(self, t, key, delta):
        lsn = self.disk.append({"type": "update", "txn": t, "prev": self.att[t], "key": key, "delta": delta})
        self.att[t] = lsn
        self._apply(key, delta, lsn)

    def get(self, t, key):
        return self._fetch(self._page_of(key)).rows.get(key, 0)

    def put(self, t, key, value):
        self.add(t, key, value - self.get(t, key))

    def commit(self, t):
        lsn = self.disk.append({"type": "commit", "txn": t, "prev": self.att[t]})
        self.disk.flush()                                # durable now: only then may we say "committed"
        self.disk.append({"type": "end", "txn": t, "prev": lsn})
        del self.att[t]

    def _undo(self, t, lsn):
        """Undo the chain of t from lsn backwards; every step is logged with a compensation record."""
        last = self.att[t]
        while lsn:
            r = self.disk.read_log(lsn)
            if r["type"] == "update":
                clr = self.disk.append({"type": "clr", "txn": t, "prev": last, "key": r["key"], "delta": -r["delta"],
                                        "undo_next": r["prev"]})
                self._apply(r["key"], -r["delta"], clr)
                last = clr
                lsn = r["prev"]
            elif r["type"] == "clr":
                lsn = r["undo_next"]
            else:
                lsn = r["prev"]
        self.att[t] = last

    def abort(self, t):
        self.att[t] = self.disk.append({"type": "abort", "txn": t, "prev": self.att[t]})
        self._undo(t, self.att[t])
        self.disk.append({"type": "end", "txn": t, "prev": self.att[t]})
        del self.att[t]

    # ---- checkpoint -----------------------------------------------------------------------------------------------
    def checkpoint(self, between=None):
        begin = self.disk.append({"type": "begin_checkpoint"})
        self.disk.flush()
        for pid in list(self.dirty):
            if pid in self.dirty:
                self._write_back(pid)
                if between:
                    between()
        self.disk.sync_pages()
        self.disk.append({"type": "end_checkpoint", "att": dict(self.att), "dpt": dict(self.dirty), "next_txn": self.next_txn})
        self.disk.flush()
        self.disk.set_master(begin)

    # ---- recovery -------------------------------------------------------------------------------------------------
    def recover(self):
        d = self.disk
        self.pool, self.dirty, self.att = {}, {}, {}
        last = d.last_lsn()
        # 1. analysis: from the checkpoint forwards, who was at work and which pages may be out of date
        att, dpt, status, finished = {}, {}, {}, set()
        biggest = 0
        for lsn in range(d.master() or 1, last + 1):
            r = d.read_log(lsn)
            t = r["type"]
            if t in ("update", "clr", "commit", "abort", "end"):
                biggest = max(biggest, r["txn"])
            if t in ("update", "clr"):
                att[r["txn"]] = lsn
                dpt.setdefault(self._page_of(r["key"]), lsn)
            elif t in ("abort",):
                att[r["txn"]] = lsn
            elif t == "commit":
                att[r["txn"]] = lsn
                status[r["txn"]] = "commit"
                finished.add(r["txn"])
            elif t == "end":
                att.pop(r["txn"], None)
                finished.add(r["txn"])
            elif t == "end_checkpoint":
                biggest = max([biggest, r["next_txn"] - 1] + list(r["att"]))
                for x, l in r["att"].items():
                    if x not in finished and l:
                        att[x] = max(att.get(x, 0), l)
                for pid, l in r["dpt"].items():
                    dpt[pid] = min(dpt.get(pid, l), l)
        # 2. redo: repeat history, but only where the page has not seen the record yet
        for lsn in range(min(dpt.values()) if dpt else last + 1, last + 1):
            r = d.read_log(lsn)
            if r["type"] in ("update", "clr"):
                pid = self._page_of(r["key"])
                if pid in dpt and dpt[pid] <= lsn:
                    page = self._fetch(pid)
                    if page.lsn < lsn:
                        self._apply(r["key"], r["delta"], lsn)
        # 3. undo: the losers, newest record first, every step logged
        self.att = {t: l for t, l in att.items() if l}
        for t in [t for t in att if status.get(t) == "commit"]:
            d.append({"type": "end", "txn": t, "prev": att[t]})
            del self.att[t]
        todo = dict(self.att)
        while todo:
            t = max(todo, key=todo.get)
            r = d.read_log(todo[t])
            if r["type"] == "update":
                clr = d.append({"type": "clr", "txn": t, "prev": self.att[t], "key": r["key"], "delta": -r["delta"],
                                "undo_next": r["prev"]})
                self.att[t] = clr
                self._apply(r["key"], -r["delta"], clr)
                nxt = r["prev"]
            elif r["type"] == "clr":
                nxt = r["undo_next"]
            else:
                nxt = r["prev"]
            if nxt:
                todo[t] = nxt
            else:
                d.append({"type": "end", "txn": t, "prev": self.att[t]})
                del self.att[t]
                del todo[t]
        d.flush()
        self.next_txn = biggest + 1
```

**Why it works.**

- *The pool.* `_write_back` flushes the log before the page if the log is behind the page LSN: that is the write-ahead rule in two lines, and it is the only place where a data page is written (the checkpoint calls it too). `dirty` remembers the first LSN of every dirty page.
- *`add`.* The log record gets its number first; the page then carries that number. The page LSN is what makes redo safe to repeat.
- *`commit`.* One flush and no page write: durability comes from the log. The `end` record does not need a flush; if it is lost, recovery sees a commit without end and writes the end itself.
- *`_undo`.* It follows the chain of the transaction, writes a compensation record for each update and continues at `prev`; at a compensation record it continues at `undo_next`, so work that was already undone is never undone again. The same loop is used by `abort`; recovery uses the same idea with a loop over several transactions.
- *`checkpoint`.* Pages are written with the same `_write_back` as everywhere. `sync_pages()` comes before `end_checkpoint`: only then the end record may say "the dirty page table is what is left". The master record is written last, so a power failure in the middle leaves the previous checkpoint in force.
- *`recover` analysis.* It starts at the master record and merges the tables of `end_checkpoint`; `finished` keeps transactions that committed or ended out of the merged table. The next transaction number comes from the log (and from the checkpoint record), so a new transaction never reuses a number that is in it.
- *`recover` redo.* It starts at the smallest first LSN and applies a record only if the page is in the dirty page table from that LSN on and its page LSN is smaller than the record's.
- *`recover` undo.* It always takes the transaction whose next record has the highest LSN, writes a compensation record for an update, jumps over a compensation record to `undo_next`, and ends the transaction at 0. A power failure in the middle leaves compensation records in the log, and the next recovery continues from them.

</details>

## Questions for your lab notes

1. Remove the `sync_pages()` from your checkpoint and run the grader. Which check fails, and what exactly was lost? What does that tell you about `fsync` in a real checkpoint?
2. Change `add` so that it writes the log record *after* it has changed the page, but still before any page leaves the pool. Does any check fail? Is the order still safe? (Think about what the disk sees.)
3. Your checkpoint writes all dirty pages. How would you change `recover()` if it wrote none (only the two tables)? Which number would then decide where redo starts?
4. Why does T8 allow reads of an eighth of the log and not zero? List the records your recovery has to read after a checkpoint.
5. In Part B, which of your five predictions was hardest, and which sentence of L13 would have answered it?

## Clean-up

```bash
python ../pgcourse.py stop          # or: reset, to delete the server and all its data
cd ~ && rm -rf ~/db-lab8
```
