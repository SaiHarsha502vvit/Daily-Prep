> **Navigation**: [← B3-DB syllabus](../README.md) · Week 8 · Lecture: [L08 Indexes](../lectures/L08_Indexes_B_Plus_Trees_And_Their_Use.md) · Exercises: [Sheet 3](../exercises/SHEET3_Storage_And_Indexes.md)

# Lab 5 — A B+ Tree on Pages, and Three Indexes Under a Page Budget

| | |
| --- | --- |
| **Goal** | Part A: build a B+ tree whose nodes are the pages of a counting page store (search, insert with splits, delete with borrowing and merging, range scan over the leaf chain). Part B: given a 300,000-row table and six queries, create at most three indexes so that every query stays under a page budget while 1,000 inserts stay under a write budget. |
| **Outcomes tested** | B3-DB outcome 7 (choose and build indexes: the B+ tree and its alternatives, when an index is used, what it costs on writes) and outcome 6 (compute the page reads of an operation) |
| **Time** | about 8 hours (Part A 5, Part B 3) |
| **Environment** | Python 3.10 or newer; Part B needs the course's private PostgreSQL server (`python ../pgcourse.py start`) with the contrib extensions `pageinspect` and `pgstattuple` for the demo steps |
| **Files** | Everything is in [`lab5/`](lab5/). Lecture demo: [`demo_l08.py`](lab5/demo_l08.py). Provided: [`lab5_support.py`](lab5/lab5_support.py) (the counting page store), [`lab5_data.py`](lab5/lab5_data.py) (data, queries, budgets), [`show_tree.py`](lab5/show_tree.py). You write: [`lab5_student.py`](lab5/lab5_student.py) and [`lab5_indexes.sql`](lab5/lab5_indexes.sql). Grader: [`check_lab5.py`](lab5/check_lab5.py); wrong solutions: [`mutants/`](lab5/mutants/) |
| **Graded by** | `python check_lab5.py lab5_student.py lab5_indexes.sql` must print `RESULT: ALL PASS` (exit code 0). `--only A` and `--only B` run one part |
| **Verified on** | Windows 11 Home (10.0.26200), PostgreSQL 17.4, Python 3.13.14 (Git Bash). Part A counts depend only on the code. Part B page counts depend on the generated data, which is fixed by a hash of the row number, so your numbers must match to within a page or two. |

## Setup

```bash
cp -r labs ~/db-labs && cd ~/db-labs/lab5
python ../pgcourse.py start
```

## Step 1 — Fan-out and height, on paper and in `pageinspect`

```bash
python demo_l08.py fanout
```

**Expected output:**

```text
-- one index entry of an int4 key: 8-byte header + 4-byte key, padded to 16, + 4-byte line pointer
bt_metap: version 4, level 2, root block 290
                   page | live_items | avg_item_size | free_size | type
------------------------+------------+---------------+-----------+-----
                   root |         10 |            15 |      7956 |    r
first child of the root |        285 |            15 |      2456 |    i
       a leaf (block 1) |        367 |            16 |       808 |    l
pgstatindex: tree_level 2, internal_pages 11, leaf_pages 2733, avg_leaf_density 90.06%
computed: usable bytes per page 8152; an entry takes 16 + 4 = 20 bytes
computed: leaves are filled to 90%: 366 entries; internal pages to 70%: 285 entries (fan-out)
computed: 1,000,000 / 366 = 2733 leaves (measured 2733); 2733 / 285 = 10 pages above them; then the root: 3 levels
computed: levels for N rows = 1 + ceil(log_285(N / 366)): N = 1e9 gives 4 levels
-- a point lookup reads one page per level plus the heap page:
Index Scan using f_id on f (actual rows=1 loops=1)
  Index Cond: (id = 777777)
  Buffers: pages=4
```

**Check.** Reproduce the three "computed" lines on paper from 8,152 usable bytes and a 20-byte entry, and say why the root shows 10 items and the first child 285. Then change the key to a `bigint` and to a 40-character `text` in your head: entry size, leaf entries, levels for 1,000,000 rows. (Sheet 3 asks for exactly this.)

## Step 2 — Predict, then run: what random keys do to leaf density

Before running, write down the leaf density you expect when 200,000 keys are inserted (a) in ascending order and (b) in random order, into an empty index. Then:

```bash
python demo_l08.py splits
```

**Expected output:**

```text
 insertion order | index_pages | leaf_pages | avg_leaf_density_% | leaf_fragmentation_%
-----------------+-------------+------------+--------------------+---------------------
       ascending |         551 |        547 |                 90 |                    0
          random |         659 |        654 |              75.32 |                49.69
built after load |         551 |        547 |                 90 |                    0
```

**Check.** Ascending: 90 % and 551 pages, the same as a bulk build. Random: 75 %, 659 pages. If you expected 100 % for ascending keys, reread L08 §9: PostgreSQL splits the rightmost leaf at the fillfactor, 90 %.

## Step 3 — Splits by hand

Capacity 3 means every node holds at most 3 keys. Insert `10 20 30 40 50 60 70 80` into an empty tree on paper, drawing the tree after every split, using the rules of L08 §§7–8 (a leaf split **copies** the first key of the right half into the parent, an internal split **moves** the middle key up, and the left half gets the larger half when the count is odd). Then compare with the reference tree, drawn by `show_tree.py` (you can run it on your own solution once Part A works; the output is the same):

```text
$ python show_tree.py lab5_student.py 3 10 20 30 40 50 60 70 80
after insert 10:
  level 1: p1 [10]
after insert 20:
  level 1: p1 [10, 20]
after insert 30:
  level 1: p1 [10, 20, 30]
after insert 40:
  level 1: p3* [30]
  level 2: p1 [10, 20] -> p2   p2 [30, 40]
after insert 50:
  level 1: p3* [30]
  level 2: p1 [10, 20] -> p2   p2 [30, 40, 50]
after insert 60:
  level 1: p3* [30, 50]
  level 2: p1 [10, 20] -> p2   p2 [30, 40] -> p4   p4 [50, 60]
after insert 70:
  level 1: p3* [30, 50]
  level 2: p1 [10, 20] -> p2   p2 [30, 40] -> p4   p4 [50, 60, 70]
after insert 80:
  level 1: p3* [30, 50, 70]
  level 2: p1 [10, 20] -> p2   p2 [30, 40] -> p4   p4 [50, 60] -> p5   p5 [70, 80]
```

In the output a star after the page number (`p3*`) marks an internal page, `p1 [10, 20] -> p2` is a leaf with a pointer to its right sibling. **Check.** Why did the tree become taller exactly when it did (after inserting 40 into a root leaf holding 10 20 30)? Which pages were written by the insert of 60?

## Step 4 — Part A: the B+ tree (graded)

Implement `BPlusTree` in `lab5_student.py`. The comments of the file are the specification; the rules the grader enforces on the **stored pages** are:

1. Keys are unique and sorted inside every node; an internal node with *k* keys has *k* + 1 children, and child *i* holds keys *s*[i−1] ≤ key < *s*[i].
2. Every leaf has the same depth.
3. Every node except the root holds at least `capacity // 2` keys; an internal root has at least one key.
4. The leaves form a chain: starting at the leftmost leaf and following `next` visits every leaf once, left to right.
5. No page is leaked: every page the store has allocated is part of the tree (`store.free` the pages you drop).
6. Page reads are counted: `search` and `insert` at most the height, `delete` at most three times the height, and `range(lo, hi)` at most the height plus the number of leaves the answer spans plus one.

The node formats are fixed in [`lab5_support.py`](lab5/lab5_support.py): a leaf is `{"leaf": True, "keys": [...], "vals": [...], "next": pid}`, an internal node `{"leaf": False, "keys": [...], "children": [...]}`. `read` returns a copy and every `read` and `write` is counted. Start from the helper `_descend` idea: return the path from the root to the leaf, so that a split or a merge can walk back up without reading again.

```bash
python check_lab5.py lab5_student.py lab5_indexes.sql --only A
```

## Step 5 — Part B: look at the table, then at the budgets

```bash
python lab5_data.py load
python ../pgcourse.py psql lab5
```

The table is `orders(id bigint primary key, customer_id int, status text, created_at timestamp, amount int, region int, email text, note text)` with 300,000 rows, 5,171 pages. 'open' orders are 0.3 % of the rows, there are 5,000 customers (about 60 orders each), `created_at` grows with `id`, e-mail addresses are mixed-case and nearly unique. The six queries (the parameters change with the dataset; the grader runs two datasets), with the pages each may read:

| Query | Budget (pages) |
| --- | --- |
| Q1 `select * from orders where customer_id = :c` (a customer with 60 orders) | 100 |
| Q2 the same customer, `order by created_at desc limit 3` | 12 |
| Q3 `select * from orders where status = 'open' order by created_at desc limit 20` | 40 |
| Q4 `select * from orders where lower(email) = lower(:email)` | 12 |
| Q5 `select count(*) from orders where status = 'open' and created_at >= :last - interval '3 days'` | 30 |
| Q6 `select region, count(*), sum(amount) from orders group by region` | table pages + 50 |

*Pages* means `Shared Hit Blocks + Shared Read Blocks` of the top plan node of `EXPLAIN (ANALYZE, BUFFERS)`. The insert test: after a `CHECKPOINT`, `insert ... select` of 1,000 new orders (ascending `created_at`, random customers and e-mails) may dirty at most **1,700** pages and write at most **13,000,000** bytes of WAL. You may create **at most three** indexes on `orders` (the primary key is free), with `CREATE INDEX` statements only.

**Predict.** Before writing any index, run the report on the starter file and say for each query which of the five facts of L08 §§10–17 it needs: a prefix of equalities, a range or sort column, a function of a column, a rare value, or nothing at all.

```bash
python lab5_data.py report lab5_indexes.sql
```

**Expected output** (no index yet):

```text
$ python lab5_data.py report lab5_indexes.sql
indexes created: 0 (at most 3 allowed)
Q1 all orders of one customer                      5171 pages (budget    100)  OVER
Q2 the 3 newest orders of that customer            5174 pages (budget     12)  OVER
Q3 the 20 newest open orders                       5174 pages (budget     40)  OVER
Q4 find an order by e-mail, any capitalisation     5171 pages (budget     12)  OVER
Q5 open orders in the last 3 days                  5171 pages (budget     30)  OVER
Q6 revenue per region (touches every row)          5171 pages (budget   5221)  ok
insert of 1,000 rows: pages dirtied                  25 pages (budget   1700)  ok
insert of 1,000 rows: WAL written                249220 bytes (budget 13000000)  ok
```

**Check.** Q6 is within budget with no index, and so are the inserts: the starter passes `B6` and `B7` trivially, which is why the empty starter does not fail *every* line of Part B. Q6 reads every row whatever you do; the lesson is that it does not deserve one of your three indexes. Now put `CREATE INDEX` statements into `lab5_indexes.sql` and run the report again after each change. Use `EXPLAIN (ANALYZE, BUFFERS)` in `psql` on a query that stays over its budget, and ask three questions: which node reads the pages, what is its `Index Cond` or `Filter`, and what would have to be sorted, to make the plan read fewer?

Hints that give away no answer: two of the queries can be served by one index if you write its columns in the right order; one query needs a computed value; one needs only a very small part of the table; and an index that "covers" everything makes every insert dirty more pages, which is what `B7` measures.

## Step 6 — The graded task, all together

```bash
python check_lab5.py lab5_student.py lab5_indexes.sql
```

First run, on the empty starters (Part A fails, `B1`–`B5` fail, `B6` and `B7` pass trivially):

```text
[FAIL] A1 empty tree, duplicates, constructor on an existing store: BPlusTree.__init__ is not written yet
[FAIL] A2 inserts with splits (ascending, descending, shuffled; capacities 3-7): every rule checked on the stored pages: BPlusTree.__init__ is not written yet
[FAIL] A3 page reads of search and insert are bounded by the height: BPlusTree.__init__ is not written yet
[FAIL] A4 range scans follow the leaf chain: BPlusTree.__init__ is not written yet
[FAIL] A5 deletes with borrowing and merging (four orders, capacities 3-7): BPlusTree.__init__ is not written yet
[FAIL] A6 page reads of delete are bounded by 3 x height: BPlusTree.__init__ is not written yet
[FAIL] A7 random mixed operations against a dict: BPlusTree.__init__ is not written yet
[FAIL] A8 30,000 keys, capacity 64: BPlusTree.__init__ is not written yet
[FAIL] B1 dataset 1: Q1 customer's orders within its page budget: Q1 all orders of one customer read 5171 pages, the budget is 100 (that is a full scan of the table)
[FAIL] B2 dataset 1: Q2 newest 3 of a customer within its page budget: Q2 the 3 newest orders of that customer read 5174 pages, the budget is 12 (that is a full scan of the table)
[FAIL] B3 dataset 1: Q3 newest 20 open orders within its page budget: Q3 the 20 newest open orders read 5174 pages, the budget is 40 (that is a full scan of the table)
[FAIL] B4 dataset 1: Q4 lookup by e-mail within its page budget: Q4 find an order by e-mail, any capitalisation read 5171 pages, the budget is 12 (that is a full scan of the table)
[FAIL] B5 dataset 1: Q5 open orders, last 3 days within its page budget: Q5 open orders in the last 3 days read 5171 pages, the budget is 30 (that is a full scan of the table)
[PASS] B6 dataset 1: Q6 revenue per region within its page budget: 5171 pages (budget 5221)
[PASS] B7 dataset 1: 1,000 inserts stay within the write budget: 1,000 inserts dirtied 25 pages (budget 1700) and wrote 249220 WAL bytes (budget 13000000)
[FAIL] B1 dataset 2: Q1 customer's orders within its page budget: Q1 all orders of one customer read 5171 pages, the budget is 100 (that is a full scan of the table)
[FAIL] B2 dataset 2: Q2 newest 3 of a customer within its page budget: Q2 the 3 newest orders of that customer read 5174 pages, the budget is 12 (that is a full scan of the table)
[FAIL] B3 dataset 2: Q3 newest 20 open orders within its page budget: Q3 the 20 newest open orders read 5174 pages, the budget is 40 (that is a full scan of the table)
[FAIL] B4 dataset 2: Q4 lookup by e-mail within its page budget: Q4 find an order by e-mail, any capitalisation read 5171 pages, the budget is 12 (that is a full scan of the table)
[FAIL] B5 dataset 2: Q5 open orders, last 3 days within its page budget: Q5 open orders in the last 3 days read 5171 pages, the budget is 30 (that is a full scan of the table)
[PASS] B6 dataset 2: Q6 revenue per region within its page budget: 5171 pages (budget 5221)
[PASS] B7 dataset 2: 1,000 inserts stay within the write budget: 1,000 inserts dirtied 25 pages (budget 1700) and wrote 249486 WAL bytes (budget 13000000)
RESULT: SOME FAILED
```

When your code is finished, the same command must print (page counts may differ by a page or two from yours, the budgets are the same):

```text
[PASS] A1 empty tree, duplicates, constructor on an existing store: empty tree, one key, duplicate insert replaces, constructor reuses the root
[PASS] A2 inserts with splits (ascending, descending, shuffled; capacities 3-7): every rule checked on the stored pages: 5 capacities x 3 orders, 60 keys each; the stored pages validated after each of 900 inserts
[PASS] A3 page reads of search and insert are bounded by the height: 3000 keys, capacity 8, height 5: search reads <= 5 pages (worst 5), insert worst 5
[PASS] A4 range scans follow the leaf chain: 306 ranges (empty, inverted, single key, whole tree, random) correct; page reads <= height + leaves + 1 (worst 282)
[PASS] A5 deletes with borrowing and merging (four orders, capacities 3-7): 5 capacities x 4 orders, 80 keys deleted one by one; the stored pages validated after each of 1600 deletes
[PASS] A6 page reads of delete are bounded by 3 x height: 1500 deletes from 2500 keys: every delete read <= 3 * height pages (worst 11)
[PASS] A7 random mixed operations against a dict: 40 random sequences of 400 inserts, deletes, searches and ranges against a dict (16000 steps), stored pages validated after each
[PASS] A8 30,000 keys, capacity 64: 30,000 random inserts (capacity 64): height 3, 669 leaves; after 15,000 deletes 377 leaves; 20,000 more inserts: all rules hold
[PASS] B1 dataset 1: Q1 customer's orders within its page budget: 63 pages (budget 100)
[PASS] B2 dataset 1: Q2 newest 3 of a customer within its page budget: 6 pages (budget 12)
[PASS] B3 dataset 1: Q3 newest 20 open orders within its page budget: 19 pages (budget 40)
[PASS] B4 dataset 1: Q4 lookup by e-mail within its page budget: 4 pages (budget 12)
[PASS] B5 dataset 1: Q5 open orders, last 3 days within its page budget: 13 pages (budget 30)
[PASS] B6 dataset 1: Q6 revenue per region within its page budget: 5171 pages (budget 5221)
[PASS] B7 dataset 1: 1,000 inserts stay within the write budget: 1,000 inserts dirtied 1432 pages (budget 1700) and wrote 10796103 WAL bytes (budget 13000000)
[PASS] B1 dataset 2: Q1 customer's orders within its page budget: 63 pages (budget 100)
[PASS] B2 dataset 2: Q2 newest 3 of a customer within its page budget: 6 pages (budget 12)
[PASS] B3 dataset 2: Q3 newest 20 open orders within its page budget: 21 pages (budget 40)
[PASS] B4 dataset 2: Q4 lookup by e-mail within its page budget: 4 pages (budget 12)
[PASS] B5 dataset 2: Q5 open orders, last 3 days within its page budget: 14 pages (budget 30)
[PASS] B6 dataset 2: Q6 revenue per region within its page budget: 5171 pages (budget 5221)
[PASS] B7 dataset 2: 1,000 inserts stay within the write budget: 1,000 inserts dirtied 1419 pages (budget 1700) and wrote 10700000 WAL bytes (budget 13000000)
RESULT: ALL PASS
```

## How the grader decides what is correct

- **Part A reads the stored pages.** After every operation of its random and systematic sequences the grader walks the tree *through the store's private page table* (not through counted reads) and checks the six rules of Step 4, and that the keys and values in the leaves equal a Python `dict` model. It tries capacities 3 to 8 and 64, ascending, descending, shuffled and alternating insert and delete orders, and 30,000 keys.
- **Page reads are bounded by the height**, which the grader computes itself from the stored pages. A search that scans the leaf chain, or a range scan that re-descends from the root, exceeds the bound on any tree of height 3 or more.
- **Part B grades plans and counts, not names.** The grader creates the database, runs your file (it rejects anything but `CREATE INDEX`), counts the indexes in the catalog, runs `ANALYZE`, and then runs each query with `EXPLAIN (ANALYZE, BUFFERS)` and adds shared hit and read blocks. It also checks that the query returns the same number of rows as a plan with all index scans disabled. It does this on **two datasets** that differ in the hash seed (different customers, e-mails, open orders and parameters), so an index that fits one dataset by accident is not enough.
- **Writes.** After a `CHECKPOINT`, `EXPLAIN (ANALYZE, BUFFERS, WAL)` of the 1,000-row insert gives pages dirtied and WAL bytes; both must stay below their budgets.

## How the grader was tested

It was run on the empty starters (output above), on the reference solution below (all pass, output above), and on twelve wrong B+ trees and eight wrong index sets kept in [`mutants/`](lab5/mutants/):

| Mutant | The mistake | First FAIL line |
| --- | --- | --- |
| `s1_covering_everything.sql` | three wide covering indexes (INCLUDE every column) | `B7 dataset 1: 1,000 inserts stay within the write budget: inserting 1,000 rows dirtied 1835 pages, the budget is 1700: your indexes cost too much to maintain` |
| `s2_one_index_per_column.sql` | single-column indexes on customer_id, status, created_at | `B2 dataset 1: Q2 newest 3 of a customer within its page budget: Q2 the 3 newest orders of that customer read 65 pages, the budget is 12` |
| `s3_four_indexes.sql` | the right three plus a fourth | `B1 dataset 1: Q1 customer's orders within its page budget: 4 indexes were created on orders, at most 3 are allowed` |
| `s4_customer_only.sql` | (customer_id) instead of (customer_id, created_at) | `B2 dataset 1: Q2 newest 3 of a customer within its page budget: Q2 the 3 newest orders of that customer read 65 pages, the budget is 12` |
| `s5_email_not_lowercased.sql` | index on email, not on lower(email) | `B4 dataset 1: Q4 lookup by e-mail within its page budget: Q4 find an order by e-mail, any capitalisation read 5171 pages, the budget is 12 (that is a full scan of the table)` |
| `s6_time_first.sql` | created_at first in both multicolumn indexes | `B1 dataset 1: Q1 customer's orders within its page budget: Q1 all orders of one customer read 1212 pages, the budget is 100` |
| `s7_no_indexes.sql` | no index (the starter) | `B1 dataset 1: Q1 customer's orders within its page budget: Q1 all orders of one customer read 5171 pages, the budget is 100 (that is a full scan of the table)` |
| `s8_hash_and_brin.sql` | hash indexes and a BRIN index | `B2 dataset 1: Q2 newest 3 of a customer within its page budget: Q2 the 3 newest orders of that customer read 65 pages, the budget is 12` |
| `t1_search_scans_the_leaf_chain.py` | search walks the leaf chain from the leftmost leaf | `A3 page reads of search and insert are bounded by the height: search(60687) read 314 pages, the height is 5 (a search follows one path from the root to a leaf)` |
| `t2_range_rereads_the_path_for_every_leaf.py` | range scan re-reads the root-to-leaf path at every leaf | `A4 range scans follow the leaf chain: range(0, 1000000000) read 1667 pages; the tree has height 5 and the answer spans 278 leaves, so at most 284 reads are needed` |
| `t3_leaf_split_breaks_the_chain.py` | the new right leaf gets next = None | `A2 inserts with splits (ascending, descending, shuffled; capacities 3-7): every rule checked on the stored pages: capacity 3, descending, after inserting 55: the leaf chain [1, 4] does not visit the leaves left to right [1, 4, 2]` |
| `t4_leaf_split_leaves_one_key_on_the_right.py` | a leaf split leaves one key on the right half | `A2 inserts with splits (ascending, descending, shuffled; capacities 3-7): every rule checked on the stored pages: capacity 4, ascending, after inserting 5: page 2 holds 1 keys, fewer than the minimum 2` |
| `t5_delete_never_rebalances.py` | delete removes the key and does nothing else | `A5 deletes with borrowing and merging (four orders, capacities 3-7): capacity 3, ascending, after deleting 2: page 1 holds 0 keys, fewer than the minimum 1` |
| `t6_merge_leaks_the_page.py` | a merge does not free the emptied page | `A5 deletes with borrowing and merging (four orders, capacities 3-7): capacity 3, ascending, after deleting 3: pages [19] are allocated but not part of the tree (a leaked page: call store.free)` |
| `t7_descent_sends_equal_keys_left.py` | descent uses bisect_left: a key equal to a separator goes left | `A2 inserts with splits (ascending, descending, shuffled; capacities 3-7): every rule checked on the stored pages: capacity 3, ascending: search(3) returned None` |
| `t8_root_split_forgotten.py` | a root split creates the sibling but no new root | `A2 inserts with splits (ascending, descending, shuffled; capacities 3-7): every rule checked on the stored pages: capacity 3, ascending, after inserting 4: pages [2] are allocated but not part of the tree (a leaked page: call s...` |
| `t9_borrow_keeps_the_old_separator.py` | borrowing from the left leaf does not update the parent separator | `A5 deletes with borrowing and merging (four orders, capacities 3-7): capacity 3, descending, after deleting 78: key 77 on page 14 lies outside the range [78, None) its parent allows` |
| `t10_duplicate_insert_adds_a_second_entry.py` | an existing key is inserted a second time | `A1 empty tree, duplicates, constructor on an existing store: insert of an existing key did not return False` |
| `t11_internal_split_copies_the_key_up.py` | an internal split copies the middle key instead of moving it | `A2 inserts with splits (ascending, descending, shuffled; capacities 3-7): every rule checked on the stored pages: ValueError: an internal node with 2 keys needs 3 children, got 2` |
| `t12_root_never_shrinks.py` | an internal root with no key is kept | `A5 deletes with borrowing and merging (four orders, capacities 3-7): capacity 3, ascending, after deleting 54: the root is an internal node with no key (the tree should have shrunk)` |

The index mutants are not all caught by the same line on purpose: `s1` has the right *shape* and fails only the write budget, which is the check that stops "cover everything" from being the answer, and `s3` passes every query and fails only because it has four indexes.

## Reference solution

Read this only after your own attempt passes or after you have spent the lab time on it.

<details><summary>Reference solution and why it is correct</summary>

`lab5_student.py`:

```python
"""Lab 5, Part A reference solution."""
from bisect import bisect_left, bisect_right

from lab5_support import PageStore, PageOverflow


class BPlusTree:
    def __init__(self, store):
        self.store = store
        self.min = store.capacity // 2
        if store.get_root() is None:
            pid = store.alloc()
            store.write(pid, {"leaf": True, "keys": [], "vals": [], "next": None})
            store.set_root(pid)

    def _descend(self, key):
        """the path from the root to the leaf for `key`: a list of [pid, node, index of the child taken]"""
        path, pid = [], self.store.get_root()
        while True:
            node = self.store.read(pid)
            if node["leaf"]:
                path.append([pid, node, None])
                return path
            i = bisect_right(node["keys"], key)         # keys equal to a separator belong to the RIGHT child
            path.append([pid, node, i])
            pid = node["children"][i]

    def search(self, key):
        _, leaf, _ = self._descend(key)[-1]
        i = bisect_left(leaf["keys"], key)
        return leaf["vals"][i] if i < len(leaf["keys"]) and leaf["keys"][i] == key else None

    def insert(self, key, value):
        store, cap = self.store, self.store.capacity
        path = self._descend(key)
        pid, leaf, _ = path[-1]
        i = bisect_left(leaf["keys"], key)
        if i < len(leaf["keys"]) and leaf["keys"][i] == key:
            leaf["vals"][i] = value
            store.write(pid, leaf)
            return False
        leaf["keys"].insert(i, key)
        leaf["vals"].insert(i, value)
        if len(leaf["keys"]) <= cap:
            store.write(pid, leaf)
            return True
        # split the leaf: the right half gets a new page; the first key of the right half is COPIED up
        mid = (len(leaf["keys"]) + 1) // 2
        new = store.alloc()
        right = {"leaf": True, "keys": leaf["keys"][mid:], "vals": leaf["vals"][mid:], "next": leaf["next"]}
        leaf["keys"], leaf["vals"], leaf["next"] = leaf["keys"][:mid], leaf["vals"][:mid], new
        store.write(pid, leaf)
        store.write(new, right)
        sep, child = right["keys"][0], new
        for level in range(len(path) - 2, -2, -1):
            if level < 0:                                # the root split: the tree grows one level
                root = store.alloc()
                store.write(root, {"leaf": False, "keys": [sep], "children": [path[0][0], child]})
                store.set_root(root)
                return True
            ppid, parent, ci = path[level]
            parent["keys"].insert(ci, sep)
            parent["children"].insert(ci + 1, child)
            if len(parent["keys"]) <= cap:
                store.write(ppid, parent)
                return True
            m = len(parent["keys"]) // 2                 # split an internal node: the middle key MOVES up
            up = parent["keys"][m]
            new = store.alloc()
            right = {"leaf": False, "keys": parent["keys"][m + 1:], "children": parent["children"][m + 1:]}
            parent["keys"], parent["children"] = parent["keys"][:m], parent["children"][:m + 1]
            store.write(ppid, parent)
            store.write(new, right)
            sep, child = up, new
        return True

    def delete(self, key):
        store = self.store
        path = self._descend(key)
        pid, leaf, _ = path[-1]
        i = bisect_left(leaf["keys"], key)
        if i >= len(leaf["keys"]) or leaf["keys"][i] != key:
            return False
        del leaf["keys"][i]
        del leaf["vals"][i]
        store.write(pid, leaf)
        for level in range(len(path) - 1, 0, -1):
            pid, node, _ = path[level]
            if len(node["keys"]) >= self.min:
                break
            ppid, parent, ci = path[level - 1]
            kids = parent["children"]
            left = right = None
            if ci > 0:
                lpid = kids[ci - 1]
                left = store.read(lpid)
                if len(left["keys"]) > self.min:                       # borrow the last entry of the left sibling
                    if node["leaf"]:
                        node["keys"].insert(0, left["keys"].pop())
                        node["vals"].insert(0, left["vals"].pop())
                        parent["keys"][ci - 1] = node["keys"][0]
                    else:
                        node["keys"].insert(0, parent["keys"][ci - 1])
                        node["children"].insert(0, left["children"].pop())
                        parent["keys"][ci - 1] = left["keys"].pop()
                    store.write(lpid, left); store.write(pid, node); store.write(ppid, parent)
                    break
            if ci < len(kids) - 1:
                rpid = kids[ci + 1]
                right = store.read(rpid)
                if len(right["keys"]) > self.min:                      # borrow the first entry of the right sibling
                    if node["leaf"]:
                        node["keys"].append(right["keys"].pop(0))
                        node["vals"].append(right["vals"].pop(0))
                        parent["keys"][ci] = right["keys"][0]
                    else:
                        node["keys"].append(parent["keys"][ci])
                        node["children"].append(right["children"].pop(0))
                        parent["keys"][ci] = right["keys"].pop(0)
                    store.write(rpid, right); store.write(pid, node); store.write(ppid, parent)
                    break
            # merge with a sibling that has exactly the minimum: the right node of the pair is absorbed by the left one
            if left is not None:
                a_pid, a, b_pid, b, s = lpid, left, pid, node, ci - 1
            else:
                a_pid, a, b_pid, b, s = pid, node, rpid, right, ci
            if a["leaf"]:
                a["keys"] += b["keys"]
                a["vals"] += b["vals"]
                a["next"] = b["next"]
            else:
                a["keys"] += [parent["keys"][s]] + b["keys"]
                a["children"] += b["children"]
            del parent["keys"][s]
            del parent["children"][s + 1]
            store.write(a_pid, a)
            store.write(ppid, parent)
            store.free(b_pid)
        root_pid, root, _ = path[0]
        if not root["leaf"] and not root["keys"]:                      # the root has one child left: the tree shrinks
            store.set_root(root["children"][0])
            store.free(root_pid)
        return True

    def range(self, lo, hi):
        out = []
        _, node, _ = self._descend(lo)[-1]
        while True:
            for k, v in zip(node["keys"], node["vals"]):
                if k > hi:
                    return out
                if k >= lo:
                    out.append((k, v))
            if node["next"] is None:
                return out
            node = self.store.read(node["next"])
```

`lab5_indexes.sql`:

```sql
create index orders_cust_time on orders (customer_id, created_at);
create index orders_email_lower on orders (lower(email));
create index orders_open_time on orders (created_at) where status = 'open';
```

For these data the report of the reference indexes is:

```text
$ python lab5_data.py report reference_indexes.sql
indexes created: 3 (at most 3 allowed)
Q1 all orders of one customer                        63 pages (budget    100)  ok
Q2 the 3 newest orders of that customer               6 pages (budget     12)  ok
Q3 the 20 newest open orders                         19 pages (budget     40)  ok
Q4 find an order by e-mail, any capitalisation        4 pages (budget     12)  ok
Q5 open orders in the last 3 days                    13 pages (budget     30)  ok
Q6 revenue per region (touches every row)          5171 pages (budget   5221)  ok
insert of 1,000 rows: pages dirtied                1432 pages (budget   1700)  ok
insert of 1,000 rows: WAL written                10796103 bytes (budget 13000000)  ok
```

**Why the B+ tree is correct.** `_descend` returns the path with the child index taken at each level; keys equal to a separator belong to the *right* child (`bisect_right`), so every search, insert and delete walks one path of exactly the height. A leaf split makes the right half a new page, links it into the chain and **copies** its first key up; an internal split **moves** the middle key up; a root split creates a new root, the only way the height grows. `delete` removes from the leaf, then walks back up: below the minimum it borrows from a sibling that has more than the minimum (and fixes the separator in the parent) or merges with one that has exactly the minimum (pulling the separator down for internal nodes, unlinking and freeing the emptied page); a root with no keys is replaced by its only child. Each step touches at most two siblings, hence at most three times the height in reads.

**Why the indexes are right.** `(customer_id, created_at)` serves Q1 (equality prefix) and Q2 (equality prefix, then the rows come out in `created_at` order, so `limit 3` reads three entries). `lower(email)` is an expression index; Q4 repeats the expression. `(created_at) where status = 'open'` is a partial index of 0.3 % of the rows: it is small, the rows come out in time order for Q3, and Q5 is a range on it. The only index a random key touches on every insert is the first two (customer and e-mail); the partial index is written only for the 3 in 1,000 rows that are open.

</details>

## Questions for your notes

1. Your `delete` borrows before it merges. Construct a capacity-4 tree where merging first would be legal but wasteful, and say what the grader's fill rule says about it.
2. Why does the separator rule use `key < separator` for the left child and `>=` for the right? What would break if a key equal to a separator could live in the left child as well?
3. For Q3 the grader accepts either `(status, created_at)` or the partial index. Which one is smaller, which one serves more queries, and which would you pick if another query also filtered on `status = 'done'`?
4. A fourth index is not allowed. Name the first query you would give up (and its page count) if you had to drop one of your three, and compute what that does to the write budget.
5. The insert budget is in *pages dirtied*, not seconds. Why is the page count the right currency for write cost (L07 §§17–19 and L08 §19)?

## Clean-up

```bash
python ../pgcourse.py psql postgres     # then:  drop database lab5 with (force);   and  \q
python ../pgcourse.py stop
rm -rf ~/db-labs     # the copy; nothing in the repository was changed
```
