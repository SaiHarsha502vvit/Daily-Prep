> **Navigation**: [← B3-DB syllabus](../README.md) · Weeks 11–12 · Lectures: [L11](../lectures/L11_Transactions_Serialisability_And_Locking.md), [L12](../lectures/L12_Snapshots_Isolation_Levels_And_Vacuum.md) · Exercises: [Sheet 5](../exercises/SHEET5_Transactions.md)

# Lab 7 — Transactions: Build the Lock Manager, Then Survive the Crowd

| | |
| --- | --- |
| **Goal** | Step two live sessions by hand until you can predict who waits and who fails. Then write the tools of the theory yourself (conflict graph, serial order, visibility rule, a lock manager with deadlock detection). Finally write three small pieces of application code that stay correct when many clients call them at once. |
| **Outcomes tested** | B3-DB outcome 9 (concurrent transactions: serialisability, locking, snapshots, anomalies, correct code) |
| **Time** | about 9 hours over two weeks (Part A 2, Part B 3, Part C 4) |
| **Environment** | The course server ([`pgcourse.py`](pgcourse.py); run [`check_setup.py`](check_setup.py) once) and Python 3.10 or newer |
| **Files** | [`lab7/`](lab7/): demos [`demo_l11.py`](lab7/demo_l11.py) and [`demo_l12.py`](lab7/demo_l12.py); **your file [`lab7_student.py`](lab7/lab7_student.py)**; grader `check_lab7.py`; wrong solutions to try it on in [`mutants/`](lab7/mutants/) |
| **Graded by** | `python check_lab7.py lab7_student.py` must print `RESULT: ALL PASS` (exit code 0); it takes about half a minute |
| **Verified on** | PostgreSQL 17.4 and Python 3.13 on Windows 11 |

## Setup

Work on a copy, so that the repository stays clean. From this course's `labs/` folder:

```bash
mkdir ~/db-lab7 && cp pgcourse.py check_setup.py ~/db-lab7/ && cp -r lab7 ~/db-lab7/ && cd ~/db-lab7
python check_setup.py | tail -1          # expected: RESULT: ALL PASS
cd lab7
```

## Step 1 — Two windows, one account (predict, then run)

This step you do by hand, with two terminals side by side. It is the best hour of the whole lab, because you will *feel* a session waiting. Prepare the table in the first terminal, then open the second one with the same command:

```bash
python ../pgcourse.py psql
```

```sql
create table account (id int primary key, balance int);
insert into account values (1, 1000), (2, 1000);
```

Now go down this list, one line at a time. **Before each line, say aloud what will happen: an answer, a wait, or an error?**

| # | Window 1 | Window 2 |
| --- | --- | --- |
| 1 | `begin;` | `begin;` |
| 2 | `update account set balance = 900 where id = 1;` | |
| 3 | | `select balance from account where id = 1;` |
| 4 | | `update account set balance = balance + 5 where id = 1;` |
| 5 | `select pid, pg_blocking_pids(pid), query from pg_stat_activity where wait_event_type = 'Lock';` | |
| 6 | `commit;` | |
| 7 | | `select balance from account where id = 1;` |
| 8 | | `commit;` |

**Check.** Line 3 answers 1000 at once (readers do not wait). Line 4 waits: the prompt does not come back. Line 5 shows window 2 waiting for window 1. At line 6, window 2 suddenly continues. Line 7 shows 905: window 2 computed with the new value. Now repeat everything with `begin isolation level repeatable read;` in line 1. At which line does it go differently, and what does the message tell you to do? (Line 6: window 2 gets `could not serialize access due to concurrent update`, and you have to roll back and start again.) Clean up with `drop table account;`.

## Step 2 — The whole table of anomalies

**Predict first.** Draw the table with the rows dirty read, non-repeatable read, phantom, lost update, write skew and the columns of the three levels. Fill in what you expect. Then:

```bash
python demo_l12.py matrix
```

```text
anomaly                              read committed     repeatable read    serializable
dirty read                           prevented          prevented          prevented
non-repeatable read                  HAPPENS            prevented          prevented
phantom (same query, new row)        HAPPENS            prevented          prevented
lost update (read, compute, write)   HAPPENS            error 40001        error 40001
write skew                           HAPPENS            HAPPENS            error 40001
```

**Check.** For every field you got wrong, find the function in `demo_l12.py` (`a_phantom`, `a_skew`, …) and read what the two sessions do, step by step.

## Step 3 — Part A: the theory as code

Implement in [`lab7_student.py`](lab7/lab7_student.py):

1. **`conflict_graph(schedule)`** — the set of arrows `(a, b)`.
2. **`serial_order(schedule)`** — any order that respects the arrows, or `None`. Several orders can be right; the grader checks yours, it does not compare it with one answer.
3. **`is_visible(version, snapshot, status, me)`** — the rule of L12 sections 4 and 5. Careful with `status(x)`: it tells you what is true **now**. A transaction that was still running when the photo was taken may have committed since, and it must stay invisible.

## Step 4 — Part B: a lock manager

A real database has one of these at its heart. The rules, exactly:

- `acquire(t, item, mode)` with mode `'S'` or `'X'`.
  - If `t` already holds `item` in this mode or in `X`: `'granted'`.
  - If `t` holds `S` and asks for `X` (an **upgrade**): granted if `t` is the only holder; otherwise it waits **at the front** of the item's queue.
  - Otherwise: granted if the mode fits with all holders **and nobody is waiting** for the item; if not, it waits at the end. The second condition is fairness. Without it, a steady stream of readers would keep a writer waiting forever.
  - A waiting transaction **waits for** every holder with a conflicting lock, and for every conflicting request further ahead in the same queue. If the new request closes a circle of waiting, the request is not queued and the answer is `'deadlock'`. (The caller will then end `t` with `release_all`.)
- `release_all(t)`: `t` ends. Remove its locks and its waiting request. Then go through the items in sorted order; on each item grant requests from the front of the queue for as long as the first one fits, and stop at the first that does not. Return the granted requests in that order as tuples `(transaction, item, mode)`.

A transaction that waits never calls `acquire` again before it is granted. Items are strings.

**Tip.** Test yourself with the shortest interesting story first: 1 takes `a` in S, 2 takes `a` in S, 1 asks for X, 2 asks for X. Both hold what the other needs gone. Say what each call returns before you run it.

## Step 5 — Part C: code for a crowd

`session.run(sql)` runs one statement and returns rows as lists of text. A failed statement raises an exception with `.sqlstate`.

5. **`transfer(session, source, target, amount)`** — `account(id, balance)`. Return `True` if done, `False` if there is too little money. No balance may ever be negative, no money may appear or vanish, and transfers between other accounts must not be held up.
6. **`sign_off(session, doctor)`** — `doctor(name, on_call)`. At least one doctor stays on call, whatever happens at the same time. The last one gets `False`.
7. **`book_seat(session, event, holder)`** — `event(id, capacity)`, `seat(event_id, holder)`. Never more seats than capacity, and never fewer than possible: if two seats are free and five people ask, exactly two get one.

Three house rules: every function ends with **no transaction open**, also when it returns `False` and also after an error. Deadlocks and serialisation errors are your business; the caller must never see them. And a holder may be called O'Neil.

You choose the method: row locks, a higher isolation level with a retry loop, or a mixture. The lectures give you every piece. Run the checker on the untouched starter first (every line must say FAIL), then after each task:

```bash
python check_lab7.py lab7_student.py
```

When everything is done it prints:

```text
[PASS] A1 conflict_graph: 6 hand-made and 1500 random schedules
[PASS] A2 serial_order: 1506 schedules, 224 without a serial order
[PASS] A3 is_visible: 23328 combinations
[PASS] B4 LockManager: basics: 9 hand-made sequences: sharing, waiting in order, upgrades, leaving the queue
[PASS] B4 LockManager: deadlocks: two, three and four transactions, upgrades, waiting behind a waiter; no false alarm on chains
[PASS] B4 LockManager: random runs: 1500 random runs with 987 deadlocks
[PASS] C5 transfer: one client: normal, too little money, down to zero
[PASS] C5 transfer: one account, many clients: 4 clients withdraw from one account, 3 times: nothing lost, never negative
[PASS] C5 transfer: all directions: 6 clients, 48 transfers in all directions between 3 accounts: every True is in the books, every False is not
[PASS] C5 transfer: locks no more than needed: a transfer does not wait for work on other accounts
[PASS] C6 sign_off: write skew: 3 doctors at once, 4 times: exactly one stays; already off call; the last one
[PASS] C7 book_seat: rows that do not exist yet: 5 clients for 2 free seats, 3 times: exactly 2 get one; full event; a name with a quote
RESULT: ALL PASS
```

## How the grader decides

Testing concurrent code has a nasty problem: run it twice, and the dangerous overlap may simply not happen. "It passed" then means "we were lucky". The grader removes the luck: every session **pauses briefly after each of your statements**, so functions that run side by side really do get in each other's way. Pauses provoke the overlap; no verdict depends on how long anything took.

It then checks what must be true afterwards, not how you did it. The transfers that returned `True` are added up independently and must match the balances exactly. For doctors and seats, both directions count: never too many, and never fewer than possible. After each call it asks the server whether your session is `idle`.

## How the grader was tested

It was run on the starter (12 of 12 checks fail), on the reference solution below, and on a **second, quite different correct solution** that uses no explicit lock but `SERIALIZABLE` with retries everywhere; both pass. It was also run on sixteen plausible wrong solutions, which all fail:

| Wrong solution | The mistake | First line that fails |
| --- | --- | --- |
| `w01_reads_conflict` | Two reads count as a conflict | A1 conflict_graph: r1(X) r2(X): got [(1, 2)], expected [] |
| `w02_forgets_lonely_transactions` | A transaction without conflicts is missing from the serial order | A2 serial_order: r1(X) r2(X): [] does not hold every transaction exactly once ([1, 2]) |
| `w03_sees_late_commits` | A version counts as finished if its transaction has committed by now | A3 is_visible: version (created by 3, ended by 5), snapshot (low 5, high 9, running [5]), me = 6, status now: creator committed, ender committed: got False, expected True |
| `w04_ignores_aborted_end` | An ender below the snapshot always ends the version, even if it was aborted | A3 is_visible: version (created by 6, ended by 3), snapshot (low 5, high 9, running []), me = 6, status now: creator running, ender aborted: got False, expected True |
| `w05_readers_overtake` | A shared request is granted although a writer is already waiting | B4 LockManager: basics: acquire(1, 'a', 'S'); acquire(2, 'a', 'X'); acquire(3, 'a', 'S'): the last call returned 'granted', expected 'wait' |
| `w06_circle_of_two_only` | Looks for a deadlock between two transactions only | B4 LockManager: deadlocks: acquire(1, 'a', 'X'); acquire(2, 'b', 'X'); acquire(3, 'c', 'X'); acquire(1, 'b', 'S'); acquire(2, 'c', 'S'); acquire(3, 'a', 'S'): the last call returned 'wait', expected 'deadlock' |
| `w07_ignores_the_queue_ahead` | Thinks a request waits only for holders, not for requests ahead of it | B4 LockManager: deadlocks: acquire(1, 'a', 'S'); acquire(2, 'a', 'X'); acquire(3, 'b', 'X'); acquire(3, 'a', 'S'); acquire(1, 'b', 'S'): the last call returned 'wait', expected 'deadlock' |
| `w08_grants_one_only` | Release wakes up only the first waiting request | B4 LockManager: basics: acquire(1, 'a', 'X'); acquire(2, 'a', 'S'); acquire(3, 'a', 'S'); acquire(4, 'a', 'X'); release_all(1): the last call returned [(2, 'a', 'S')], expected [(2, 'a', 'S'), (3, 'a', 'S')] |
| `w09_lost_update` | Reads the balances without a lock and writes computed values | C5 transfer: one account, many clients: 4 clients each take 400 from account 1 (it has 1000): the total is now 7200 instead of 6000 |
| `w10_checks_before_locking` | Arithmetic in SQL, but the money is checked without a lock | C5 transfer: one account, many clients: 4 clients each take 400 from account 1 (it has 1000): a balance is now -600 |
| `w11_no_retry_after_deadlock` | Locks in the order of the arguments and lets the deadlock error escape | C5 transfer: all directions: transfer(2, 3, 96) raised PgError: 40P01 deadlock detected |
| `w12_locks_the_whole_table` | Correct results, but every transfer waits for every other | C5 transfer: locks no more than needed: while somebody works on account 5, a transfer from 1 to 2 has to wait: you lock more than you need |
| `w13_leaves_the_transaction_open` | Returns False without ending the transaction | C5 transfer: one client: after transfer returned, its session is 'idle in transaction': a transaction was left open |
| `w14_snapshot_is_enough` | Trusts REPEATABLE READ to prevent write skew | C6 sign_off: write skew: 3 doctors sign off at the same time: nobody is left on call |
| `w15_locks_the_seats` | Locks the seats that exist instead of the event | C7 book_seat: rows that do not exist yet: an event with 3 seats, 1 taken, 5 clients at once: 6 seats are sold |
| `w16_retry_keeps_old_reads` | Serialisable with retry, but the count is read only once, outside the retry | C7 book_seat: rows that do not exist yet: an event with 3 seats, 1 taken, 5 clients at once: 6 seats are sold |

`w12` slipped through the first version of the grader. Its results are perfect; it is just slow for everybody. The test session held only a `FOR UPDATE` lock at that time, which that kind of table lock tolerates; now it does a real update. Try one yourself: `python check_lab7.py mutants/w14_snapshot_is_enough.py`.

## Reference solution

Look at it after your own version passes, or when you have honestly been stuck for an hour.

<details><summary>Reference solution and why it works</summary>

```python
"""Lab 7 reference solution."""
import random
import time


def conflict_graph(schedule):
    edges = set()
    for i, (a, op_a, x) in enumerate(schedule):
        for b, op_b, y in schedule[i + 1:]:
            if a != b and x == y and "w" in (op_a, op_b):
                edges.add((a, b))
    return edges


def serial_order(schedule):
    left = {t for t, _, _ in schedule}
    edges = conflict_graph(schedule)
    order = []
    while left:
        free = [t for t in sorted(left) if not any(b == t and a in left for a, b in edges)]
        if not free:
            return None                                   # everybody left has somebody before them: a cycle
        order.append(free[0])
        left.remove(free[0])
    return order


def is_visible(version, snapshot, status, me):
    low, high, running = snapshot

    def in_the_photo(x):
        if x == me:
            return True
        if x >= high or x in running:
            return False                                  # not finished at that moment, whatever happened later
        return status(x) == "committed"
    creator, ender = version
    return in_the_photo(creator) and not (ender is not None and in_the_photo(ender))


class LockManager:
    def __init__(self):
        self.holders = {}                                 # item -> {transaction: mode}
        self.queue = {}                                   # item -> [(transaction, mode), ...] in order of arrival

    @staticmethod
    def conflict(a, b):
        return "X" in (a, b)

    def _fits(self, t, item, mode):
        return not any(o != t and self.conflict(m, mode) for o, m in self.holders.get(item, {}).items())

    def _waits_for(self):
        """Who waits for whom: conflicting holders, and conflicting requests further ahead in the queue."""
        g = {}
        for item, q in self.queue.items():
            for i, (t, mode) in enumerate(q):
                ahead = list(self.holders.get(item, {}).items()) + q[:i]
                g[t] = {o for o, m in ahead if o != t and self.conflict(m, mode)}
        return g

    def _in_a_circle(self, t):
        g, stack, seen = self._waits_for(), [t], set()
        while stack:
            for o in g.get(stack.pop(), ()):
                if o == t:
                    return True
                if o not in seen:
                    seen.add(o)
                    stack.append(o)
        return False

    def acquire(self, t, item, mode):
        holders = self.holders.setdefault(item, {})
        queue = self.queue.setdefault(item, [])
        if holders.get(t) in ("X", mode):
            return "granted"
        upgrade = t in holders
        if self._fits(t, item, mode) and (upgrade or not queue):
            holders[t] = mode
            return "granted"
        queue.insert(0 if upgrade else len(queue), (t, mode))
        if self._in_a_circle(t):
            queue.remove((t, mode))
            return "deadlock"
        return "wait"

    def release_all(self, t):
        granted = []
        for item in sorted(self.queue):
            self.holders[item].pop(t, None)
            queue = self.queue[item]
            queue[:] = [w for w in queue if w[0] != t]
            while queue and self._fits(queue[0][0], item, queue[0][1]):
                w, mode = queue.pop(0)
                self.holders[item][w] = mode
                granted.append((w, item, mode))
        return granted


def in_transaction(session, level, work):
    """Run work() in a transaction and repeat all of it when the server asks for that."""
    for attempt in range(100):
        session.run("begin transaction isolation level " + level)
        try:
            result = work()
            session.run("commit")
            return result
        except Exception as e:
            session.run("rollback")
            if getattr(e, "sqlstate", None) not in ("40001", "40P01"):
                raise
            time.sleep(random.uniform(0, 0.02 * min(attempt + 1, 10)))
    raise RuntimeError("gave up")


def transfer(session, source, target, amount):
    def work():
        rows = session.run("select id, balance from account where id in (%d, %d) order by id for update" % (source, target))
        if int(dict(rows)[str(source)]) < amount:
            return False
        session.run("update account set balance = balance - %d where id = %d" % (amount, source))
        session.run("update account set balance = balance + %d where id = %d" % (amount, target))
        return True
    return in_transaction(session, "read committed", work)


def sign_off(session, doctor):
    def work():
        on_call = {r[0] for r in session.run("select name from doctor where on_call order by name for update")}
        if not on_call - {doctor}:
            return False
        session.run("update doctor set on_call = false where name = '%s'" % doctor.replace("'", "''"))
        return True
    return in_transaction(session, "read committed", work)


def book_seat(session, event, holder):
    def work():
        capacity = int(session.run("select capacity from event where id = %d for update" % event)[0][0])
        taken = int(session.run("select count(*) from seat where event_id = %d" % event)[0][0])
        if taken >= capacity:
            return False
        session.run("insert into seat values (%d, '%s')" % (event, holder.replace("'", "''")))
        return True
    return in_transaction(session, "read committed", work)
```

**Why it works.**

- *`serial_order`* is the proof of L11 section 8 turned into a loop: take somebody with nobody before them, write them down, remove them. If everybody who is left has somebody before them, there is a circle.
- *`is_visible`* asks one question twice: "was this transaction finished in the photo?". The check of the photo comes before the check of `status`, so a late commit cannot sneak in. An aborted ender gives `False` for "ended", so its mark is ignored without any special case.
- *`LockManager`* puts the request into the queue first and looks for a circle afterwards, because a request also waits for those ahead of it in the queue. Only the new request can close a circle (before it, there was none), so it is enough to search from `t`.
- *`transfer`* locks both rows in one statement, ordered by `id`. Everybody climbs the numbers upwards, so row locks alone cannot form a circle; the retry is there for anything unforeseen. The money is checked *after* the lock is held. Returning `False` still goes through `commit`.
- *`sign_off`* locks every row the decision depends on. The second doctor waits; when its `SELECT … FOR UPDATE` continues, PostgreSQL re-checks `on_call` on the new version of the row it waited for, so doctors who have just left are no longer in the list.
- *`book_seat`* locks the **event**, the row that stands for the question "how many seats are taken?". The count is a separate statement after the lock, so at READ COMMITTED it takes a new photo and sees the seat that was sold while we waited. Put the count into the same statement as the lock and you would count with the old photo.

</details>

## Questions for your lab notes

1. In `book_seat`, why must the count be a separate statement after the lock at READ COMMITTED? What would happen at REPEATABLE READ with the same two statements? (Try it, and look at which error you get, if any.)
2. Your lock manager grants in the order of arrival. Construct a short story in which strict fairness makes a reader wait although nothing would have gone wrong. What would you lose by letting it overtake?
3. Replace your Part C solution with the other approach (locks against SERIALIZABLE). Which version is shorter? Which one would you trust a tired colleague to maintain?
4. The grader pauses after each statement. Remove the pause (`Slow(0)` everywhere) and run `mutants/w10_checks_before_locking.py` ten times. How often does it fail now? What does that tell you about "we tested it and it works"?

## Clean-up

```bash
python ../pgcourse.py stop          # or: reset, to delete the server and all its data
cd ~ && rm -rf ~/db-lab7
```
