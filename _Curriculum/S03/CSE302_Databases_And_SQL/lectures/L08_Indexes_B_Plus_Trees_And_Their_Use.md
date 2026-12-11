> **Navigation**: [← B3-DB syllabus](../README.md) · Week 8 · Lab: [Lab 5](../labs/LAB5_B_Plus_Trees_And_Index_Choice.md) · Exercises: [Sheet 3](../exercises/SHEET3_Storage_And_Indexes.md) · Previous: [L07](L07_Storage_Pages_Rows_And_The_Buffer_Manager.md)

# L08 — Indexes: B+ Trees, Hash Indexes and When They Are Used

| | |
| --- | --- |
| **Why this matters** | Predict when an index saves reads and explain the write work it adds. |
| **What you can do afterwards** | (1) explain an index as a trade of write work for read work, and derive the B+ tree from the B-tree; (2) compute fan-out, height and size of an index from the key size, and check it with `pageinspect`; (3) draw a B+ tree before and after a leaf split and a root split; (4) say which of point, range, prefix and `ORDER BY` queries a B+ tree serves, and derive the leftmost-prefix rule from the sort order; (5) explain covering indexes, the visibility map and index-only scans; (6) read a plan and say why the planner ignores an index; (7) choose between B+ tree, hash, GIN and BRIN, and measure what one more index costs on every insert |
| **You need** | L07 (pages, the buffer pool); B2-ADS L10 ([B-trees as a data structure](../../../S02/CSE201_Data_Structures/lectures/L10_AB_Trees_B_Trees_And_Red_Black_Trees.md); this lecture builds on it and does not repeat it) |
| **Reading** | DSC Ch 14 *Indexing*; PG Ch 11 *Indexes* |
| **Time and route** | Three sittings of about 90 minutes: Part 1 is sections 1–9, Part 2 is sections 10–17, Part 3 is sections 18–22. Sections 1–9 build the tree. Sections 10–17 choose query indexes. Sections 18–22 compare trade-offs. Use Lab 5 to test plans. |
| **Verified on** | Windows 11 Home (10.0.26200), PostgreSQL 17.4 as started by `pgcourse.py` (8 kB pages, C locale, autovacuum off), Python 3.13.14. Every table and number below is printed by [`../labs/lab5/demo_l08.py`](../labs/lab5/demo_l08.py); the command that reproduces it is named in each section (run it in `labs/lab5`). In plans, a *page* means one shared hit or read: one page access. PostgreSQL 18 adds a skip scan for multicolumn indexes; it is **not verified here**, everything below is PostgreSQL 17. |

## Before you start

[L07](L07_Storage_Pages_Rows_And_The_Buffer_Manager.md) explains heap pages and shared buffers. Review binary search and sorted order before tracing the index.

## The big picture

**The whole lecture in four sentences.** An index is a second, sorted copy of some columns with the address of each row, kept in a tree whose nodes are pages, so that a lookup reads a handful of pages instead of the whole table. The tree is shallow because each page holds hundreds of entries, and it grows by splitting full pages. A query can use an index only when its condition asks a question about the sorted order, and the planner uses it only when that is cheaper than reading the table. An insert adds entries to indexes that cover the inserted row. The write cost can buy faster reads for queries that use those indexes.

```mermaid
flowchart LR
    A["Search keys"] --> B["Internal routing pages"]
    B --> C["Leaf entries"]
    C --> D["Heap or index result"]
```

**How to read this diagram.** Follow separators from the root to a leaf. Then decide whether the lookup also needs a heap page.

---

# Part 1 — The structure

## 1. The problem: one order among 200,000

**The situation.** A table `u` of 200,000 orders lies in 2,667 pages. You look for the order with `id = 4242`.

**Guess first.** How many pages must be read? Write your number down.

**Without help.** The rows are in no particular order for this question, so the database must read page after page until it has seen them all: **2,667 pages** for one row.

**With help.** An **index** is a separate, sorted structure of *(key, row address)* pairs, where the address is the *(page, slot)* of L07. It works like the index at the back of a book: you look the word up in a short sorted list and are sent to the page. With the index on `id` the same question costs **4 pages** (`python demo_l08.py uses`).

| | Pages read for `id = 4242` |
| --- | --- |
| No index: scan the table | 2,667 |
| With an index on `id` | **4** |

**What happened?** The index is much smaller than the table and it is sorted, so the database can *search* it instead of reading it. The rest of this lecture is about the structure that makes 4 possible, and about what it costs.

**What people mix up.** The index does not replace the table. It finds *where* the row is (one of the 4 pages is the table page); the row itself still lives in the table.

## 2. First try: a sorted list

**The situation.** How should the sorted list of *(key, address)* be stored?

**Idea.** A sorted list of pages with binary search: look at the middle, halve, repeat. For an index of 551 pages (the size we will meet in section 9) that is ceil(log₂ 551) = 10 pages. Good.

**The catch.** A new order arrives with `id = 4243`... and the list is already full around that position.

| Position | Before | After inserting 25 |
| --- | --- | --- |
| 1 | 10 | 10 |
| 2 | 20 | 20 |
| 3 | 30 | **25** |
| 4 | 40 | 30 |
| 5 | 50 | 40 |
| 6 | | 50 |

Everything behind the new entry moved by one place. In a file of pages that means rewriting every page behind it, for one insert.

**The actual problem** is not the search. It is that a *sorted array* cannot grow in the middle. We need a sorted structure where an insert touches only a few pages.

## 3. Second try: a tree, and why it must be bushy

**The situation.** A tree can grow in the middle: a new entry is hung in where it belongs. The simplest is a binary tree: each node has one key and two children.

**Do it.** Count the levels: 200,000 keys in a binary tree that is well balanced need about log₂ 200,000 = 18 levels. If every node is a different page, a lookup reads 18 pages. Better than 2,667, but much worse than 4.

**The idea.** Make a node a **whole page** and put hundreds of keys into it. A node with 300 keys has 301 children. Then 300 × 300 = 90,000 and 300³ = 27 million: three levels are enough for millions of rows. The number of children of a node is its **fan-out**, and *a large fan-out is what makes a tree shallow*. This is the **B-tree** you met in B2-ADS L10.

| Tree | Keys per node | Levels for 200,000 keys |
| --- | --- | --- |
| Binary tree | 1 | 18 |
| Tree of pages | about 300 | 3 |

**What people mix up.** "Fewer levels means less data." The levels are fewer because each node is *wide*. The total number of keys is the same.

## 4. The B+ tree: keys to route, leaves to store

**The situation.** A database changes one thing in the B-tree. A B-tree stores a key *and its address* in every node. A database stores the addresses **only in the leaves**, and the nodes above the leaves hold keys for routing only. This is the **B+ tree**.

**Why?** Two reasons.

1. **A bigger fan-out.** An entry in an upper node is just a key and a child number. It does not need the address of a row, and so more of them fit on a page, and the tree gets shallower (section 5 computes it).
2. **Ranges.** The leaves are linked to their right neighbour. To read all keys from 25 to 65 you walk down once to the leaf where 25 belongs and then *along the leaves*, without climbing back up.

**Before.** A tiny tree with three leaves:

| Level | Content |
| --- | --- |
| Root | `[30 60]` |
| Leaves | `[10 20]` → `[30 40 50]` → `[60 70 80]` |

**Do it, search 45.** At the root: 45 is at least 30 and less than 60, so take the middle child. The middle leaf `[30 40 50]` contains 45? No: it holds 30, 40, 50. So there is no key 45: 2 pages.

**Do it, range 25 to 65.** Walk down for 25: root, then the first leaf `[10 20]`, whose keys are all below 25. Follow the link to `[30 40 50]`: take all (30, 40, 50). Follow the link to `[60 70 80]`: take 60; 70 is above 65, so stop. Pages read: root + 3 leaves = 4.

```mermaid
flowchart TD
    R["root<br/>30 | 60"] --> L1["leaf<br/>10 | 20"]
    R --> L2["leaf<br/>30 | 40 | 50"]
    R --> L3["leaf<br/>60 | 70 | 80"]
    L1 -. "next" .-> L2
    L2 -. "next" .-> L3
    L1 --- A1["row addresses"]
    L2 --- A2["row addresses"]
    L3 --- A3["row addresses"]
```

**How to read this diagram.** The root holds only separators: keys below 30 go left, 30 to 59 into the middle, 60 and above right. The leaves hold the keys with the addresses of their rows. The dotted arrows are the sibling links. The thing to notice is that every path from the root to a leaf has the same length, and that a range is one descent plus a walk to the right.

**Rule that the separators obey.** In a node with separators *s*₀, *s*₁, ..., child *i* holds the keys *s*ᵢ₋₁ ≤ key < *s*ᵢ. A key equal to a separator lives in the *right* child (30 is in the middle leaf).

**In short:** a B+ tree routes with keys in the upper pages, stores the addresses in the leaves, and links the leaves so that a range is a descent plus a walk.

## 5. How many entries fit on a page?

**The situation.** "Hundreds" is not a number. How many exactly?

**Before.** An index on an `int` column. One entry is made of an 8-byte header, the 4-byte key (padded to a multiple of 8: 16 bytes together), and a 4-byte slot in the page, the same slot idea as L07. A page has 8,192 bytes, minus 24 for the header and 16 for a trailer: 8,152 usable.

**Do it.** The database does not fill a page to the brim when it builds an index, so that later inserts do not split at once: leaves to 90 % and upper pages to 70 %.

| | Computation | Entries |
| --- | --- | --- |
| Size of one entry | 16 + 4 | 20 bytes |
| Per leaf | floor(0.9 × 8,152 / 20) = floor(7,336 / 20) | **366** |
| Per upper page (the fan-out) | floor(0.7 × 8,152 / 20) = floor(5,706 / 20) | **285** |

**What happened?** A leaf holds 366 keys and an upper page has 285 children, which are the "hundreds". A key of another size changes the numbers: with a 24-character text the entry is 44 bytes and the fan-out only 129 (Sheet 3, exercise 5).

## 6. How tall is the tree? Compute it, then check it

**The situation.** An index over 1,000,000 rows. How many levels, and how many pages does a lookup read?

**Do it, by computing.** Start from the leaves and go up:

| Level | How many pages | Computation |
| --- | --- | --- |
| Leaves | 2,733 | 1,000,000 / 366 = 2,732.2, rounded up |
| One level up | 10 | 2,733 / 285 = 9.6, rounded up |
| Root | 1 | 10 pages need one parent |

That is **3 levels**. A point lookup reads 3 index pages and 1 table page: 4 (the 4 of section 1).

**Check it.** `python demo_l08.py fanout` builds the index and asks PostgreSQL with `pageinspect` (page contents) and `pgstattuple` (statistics):

| Page | Items | Is it what we computed? |
| --- | --- | --- |
| Root | 10 | yes: 10 pages below it |
| First child of the root (an upper page) | 285 | yes: the fan-out |
| A leaf | 367 | 366 entries plus one *high key*, the upper bound of the page |
| Number of leaf pages | 2,733 | yes |
| Density of the leaves | 90.06 % | yes: built at 90 % |
| `tree_level` | 2 | levels counted from 0 at the leaves: 3 levels |

**What happened?** The theory and the machine agree. Applied to a billion rows, the same computation gives **4 levels**.

**What people mix up.** `tree_level` 2 means three levels, because the numbering starts at 0 at the leaves.

**In short:** an entry is about 20 bytes, a page holds a few hundred, so a million rows are three levels deep and a billion are four.

## 7. Insert, and the first split

**The situation.** The tree grows entry by entry. What happens when an entry arrives at a leaf that is full?

**Before.** To see every step, the demo uses a tiny tree with room for 3 keys per node. (This is the structure you build in Lab 5; the table is a **simulation**, `python demo_l08.py btree`.)

| Insert | Tree afterwards (root first) | What split |
| --- | --- | --- |
| 10 | `[10]` | no split |
| 20 | `[10 20]` | no split |
| 30 | `[10 20 30]` | no split |
| **40** | `[30]` over `[10 20] [30 40]` | the leaf `[10 20 30]` would hold 4 keys, so it splits into `[10 20]` and `[30 40]` |
| 50 | `[30]` over `[10 20] [30 40 50]` | no split |

**Follow insert 40.** The only leaf is full (10 20 30). With 40 it would hold four keys, more than a page allows. So:

1. A new page is allocated, the leaf's upper half moves there: `[10 20]` and `[30 40]`.
2. The sibling link is set from the left leaf to the new one.
3. The first key of the new leaf, 30, is **copied** into a new parent as a separator.

**What happened?** One insert wrote three pages: the old leaf, the new leaf and the new root. The tree has grown from one level to two. This is the **split**.

**Why 30 is copied and not moved.** The leaves must contain *all* keys (they are the data, and the range scan walks them), so a key that goes up into the routing layer also stays in the leaf.

## 8. A second split, and a split of the node above

**The situation.** More keys arrive. The root also has room for only 3 keys.

| Insert | Tree afterwards | What split |
| --- | --- | --- |
| 60 | `[30 50]` over `[10 20] [30 40] [50 60]` | leaf `[30 40 50]` → `[30 40]` and `[50 60]`; 50 copied up |
| 70 | `[30 50]` over `[10 20] [30 40] [50 60 70]` | no split |
| 80 | `[30 50 70]` over `[10 20] [30 40] [50 60] [70 80]` | leaf `[50 60 70]` → `[50 60]` and `[70 80]`; 70 copied up |
| 90 | `[30 50 70]` over `[10 20] [30 40] [50 60] [70 80 90]` | no split |
| **100** | `[70]` over `[30 50] [90]` over five leaves | leaf `[70 80 90]` → `[70 80]` and `[90 100]`; 90 copied up; the root would hold `[30 50 70 90]`: **it splits too** |

**Follow insert 100.** The last leaf splits and wants to hang its separator 90 in the root, which would then hold four keys. So the root splits. This time the middle key, 70, is **moved up** (not copied): internal nodes only route, so it does not need to stay below. The old root is cut into `[30 50]` and `[90]`, and a *new root* `[70]` is created above them.

| | Before insert 100 | After insert 100 |
| --- | --- | --- |
| Levels | 2 | **3** |
| Root | `[30 50 70]` | `[70]` |
| Middle level | (none: the leaves hang from the root) | `[30 50]` and `[90]` |
| Leaves | `[10 20] [30 40] [50 60] [70 80 90]` | `[10 20] [30 40] [50 60] [70 80] [90 100]` |

```mermaid
flowchart TB
    subgraph before["before: the root is full"]
        P1["root<br/>30 | 50 | 70"] --> A["leaf<br/>70 | 80 | 90"]
    end
    subgraph after["after inserting 100"]
        N["new root<br/>70"] --> P2["node<br/>30 | 50"]
        N --> P3["node<br/>90"]
        P3 --> B["leaf<br/>70 | 80"]
        P3 --> C["leaf<br/>90 | 100"]
    end
    before --> after
```

**How to read this diagram.** Left: the full leaf and the full root above it (other children not drawn). Right: the leaf is cut in two, its separator 90 goes into a node that has just been cut off the old root, and the key 70 has moved up into a new root. The thing to notice is that the tree grew at the *top*: that is why every leaf always has the same depth.

**What people mix up.** A leaf split *copies* the key up, an upper-node split *moves* it up. The difference is whether the key must also stay in the layer below: in a leaf it must, in a routing node it need not.

**In short:** a full page splits in two and sends one key to its parent; a split can run up to the root, and a root split is the only way the tree gets taller.

## 9. Which keys arrive decides how full the pages are

**The situation.** After a split both pages are half full. How full is an index after thousands of inserts?

**Guess first.** Ascending keys (1, 2, 3, ...) or random keys: which gives the fuller pages?

**Do it.** The same 200,000 keys, inserted into an empty index in three ways (`python demo_l08.py splits`):

| How the keys arrived | Index pages | Leaf pages | Leaf density |
| --- | --- | --- | --- |
| Ascending | 551 | 547 | 90 % |
| Random | **659** | 654 | **75 %** |
| Inserted first, indexed afterwards (bulk build) | 551 | 547 | 90 % |

**What happened?** Ascending keys always arrive at the right edge, so the same leaf is split again and again, and PostgreSQL splits it unevenly, leaving the left page 90 % full and never touching it again. Random keys fall into the middle of full pages, each split leaves two half-full pages, and later inserts fill them again only partly: 75 % at the end (an old analysis predicts about 70 %). The index is 20 % bigger. The cost goes beyond space; section 19 measures it.

**Duplicates.** If thousands of rows share one key, repeating the key in each entry wastes space. Since PostgreSQL 13 a leaf stores an equal key **once**, followed by a list of row addresses (a *posting list*). 500,000 rows with only 1,000 different values (`python demo_l08.py dedup`):

| Index | Pages |
| --- | --- |
| With deduplication | **450** |
| Without | 1,376 |
| For comparison: 500,000 different keys | 1,374 |

Without deduplication the index is as big as one over 500,000 different keys. Inside one leaf the items are posting lists of 132, 132 and 104 row addresses.

🔬 **Section Challenge — fan-out and height**

**Challenge 1 (Compute):** An index over an 8-character `text` column (stored as a 1-byte length plus 8 characters) on 100,000,000 rows. Compute the entry size, the entries per leaf and per upper page (90 % and 70 % fill) and the number of levels.

<details><summary>Answer</summary>

Key 1 + 8 = 9 bytes; entry = 8-byte header + 9 = 17, rounded up to 24; plus the 4-byte slot: **28 bytes**. Leaf: floor(7,336 / 28) = 262. Upper page: floor(5,706 / 28) = 203. Leaves: ceil(100,000,000 / 262) = 381,679; above them ceil(381,679 / 203) = 1,880; above that ceil(1,880 / 203) = 10; then the root: leaf level plus three levels = **4 levels**, so a point lookup costs 4 index pages and 1 table page. The arithmetic is reproduced by [`sheet3_check.py`](../labs/lab5/sheet3_check.py).

</details>

---

# Part 2 — Using an index

For every question in this part the same three lines are given: **the query**, **what must be read without the index**, **what is read with it**. All counts are pages.

## 10. A point query

**The query.** `select * from u where id = 4242` on the 200,000-row table (2,667 pages) with an index on `id` of 551 pages.

**Without the index.** Every page of the table: 2,667.

**With the index.** The descent goes root, one middle page, one leaf, and then the table page of the one row: 3 + 1 = **4 pages** (the plan says `Index Scan`, `Buffers: pages=4`).

**Why it is the same for 200,000 and for 100 million rows.** The height grows with the logarithm of the table, with base about 300 (section 6): 3 levels up to some tens of millions of rows. The cost of a point query is nearly constant.

## 11. A range, and a prefix

**The query.** (a) `where id between 4242 and 4341` (100 rows), (b) `where name like 'name0042%'` (100 rows, a text column with its own index; the database uses the C collation).

**Without the index.** 2,667 pages for each.

**With the index.**

| Query | Rows | Pages | How |
| --- | --- | --- | --- |
| (a) range on `id` | 100 | **5** | descent (3 pages), then along the leaf, 2 table pages |
| (b) prefix on `name` | 100 | **6** | the prefix is rewritten as a range: `name >= 'name0042' and name < 'name0043'` |

**What happened?** A range needs one descent and then reads neighbours. A prefix `'abc%'` is a range in disguise: everything from `abc` up to just below `abd`. (In other collations an ordinary index cannot do this and a special operator class, `text_pattern_ops`, is needed.) Run `python demo_l08.py uses`.

**What people mix up.** `like 'abc%'` can use the index, `like '%abc'` cannot: the second does not start at a fixed place in the order (section 16).

## 12. The newest rows: `ORDER BY ... LIMIT`

**The query.** `select * from u order by id desc limit 5`.

**Without an index.** All 200,000 rows must be read and sorted to find the largest five: **2,673 pages** in the top node of the plan (the plan shows a `Sort` node above a full `Seq Scan` of 2,667 pages).

**With the index.** The leaves are already sorted, and the largest key is at the right end of the tree. The scan starts at the right edge and walks left for five entries: **4 pages**, no sort (the plan says `Index Scan Backward`).

| | Without | With |
| --- | --- | --- |
| Pages | 2,673 | 4 |
| `Sort` node in the plan | yes | **no** |

**Why it matters.** "The newest ten rows" is the most common question of an application. Without a suitable index it reads the whole table, however small the answer.

## 13. Two columns in one index

**The situation.** A table `m(a, b)` of 500,000 rows, `a` from 0 to 99, `b` from 0 to 999. Should the index be on `(a, b)` or on `(b, a)`?

**Guess first.** "It makes no difference, both columns are in it." Write your guess down.

**Think about the order.** An index on `(a, b)` is sorted by `a`, and within equal `a` by `b`, like a telephone book sorted by last name and then first name. Its entries look like this:

| Position | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Entry (a, b) | 1,3 | 1,7 | 1,9 | 2,1 | 2,7 | 2,8 | 3,2 | 3,7 | 3,9 |

**Which sets of entries lie together?** All entries with `a = 2` (positions 4–6): together. All entries with `a = 2` and `b` between 1 and 7 (positions 4–5): together. All entries with `b = 7` (positions 2, 5, 8): **scattered**, one in every group.

**The rule.** An index can *search* (descend to a start and read one contiguous run) only for **equalities on a prefix of its columns, followed by at most one range on the next column**. Conditions on later columns can only be *checked entry by entry* inside the run. And the entries come out sorted by what follows the equality prefix, so `a = 2 order by b` needs no sort.

**Measure it.** 500,000 rows, both indexes built in turn (`python demo_l08.py multicol`; both indexes have 722 pages; the table has 5,155 pages):

| Query | Index `(a, b)` | Index `(b, a)` |
| --- | --- | --- |
| `a = 5 and b = 7` | 10 pages | 10 pages |
| `a = 5` (4,961 rows) | 3,221 pages | 5,155 pages: the planner gives up and scans the table |
| `b = 7` (528 rows) | **1,220 pages** | **505 pages** |
| `a = 5 and b between 100 and 110` | 59 pages | 67 pages |
| `a = 5 order by b limit 3` | 6 pages | 6 pages |

**What happened?**

- Both columns bound by equality: the order does not matter.
- `a = 5`: contiguous in `(a, b)`, scattered in `(b, a)`.
- `b = 7` on `(a, b)`: the sevens are scattered over all 100 groups, so the database reads the whole index (722 pages) and then about 498 table pages: 1,220. On `(b, a)` they are contiguous: 3 index pages and about 500 table pages.
- `a = 5 and b between ...`: an equality and then a range: `(a, b)` is best (59 against 67).

**How to choose.** Put the columns that queries bind by equality first, then the one used for a range or a sort. Of several equality columns, the one used *alone* by most queries goes first. One index `(a, b)` replaces an index on `a`, but not an index on `b`.

🔬 **Section Challenge — column order**

**Challenge 2 (Design):** A table `events(tenant, kind, created_at, payload)` is queried (i) `where tenant = ? and created_at > ?` very often, (ii) `where tenant = ? and kind = ? order by created_at desc limit 20`, (iii) `where kind = ?` rarely. Propose indexes.

<details><summary>Answer</summary>

Query (i): an equality on `tenant` and a range on `created_at`: `(tenant, created_at)`. Query (ii): two equalities and a sort: `(tenant, kind, created_at)` gives the rows already in order, so `limit 20` reads about 20 entries. Does the second index serve (i)? Not well: `created_at` stands behind `kind`, which (i) does not bind, so only the `tenant` prefix narrows the search. If (i) is much more frequent, keep both; if write cost matters, accept the first for (i) and let (ii) filter on `kind` inside the run of one tenant (Sheet 3, exercise 8 measures this trade). Query (iii) is rare: do not index it. The argument is the point: equalities first, then the range or sort column.

</details>

## 14. Covering indexes and the visibility map

**The query.** `select k, v from c where k between 100 and 119`: 600 rows of a table of 300,000 rows (4,616 pages), index on `k` (280 pages).

**Without any index.** 4,616 pages.

**With the index on `k`.** The index finds the 600 row addresses, and then the table pages must be visited to fetch `v`: **41 pages** (3 index pages and 38 table pages).

**Idea.** If the index contained `v` as well, the table would not be needed at all. You can add columns to the leaves without making them part of the search key: `create index ... on c (k) include (v)`. The query is then answered from the index alone, an **index-only scan**. This index has 826 pages (a price: it is 3 times as big).

**The catch.** A row version may be invisible to your transaction (L07 §11: stamped as deleted, or too new). The index does not know. To avoid visiting the table for every entry, PostgreSQL keeps a **visibility map**: one bit per table page, "every row on this page is visible to everyone". Only `VACUUM` sets a bit, and any change to the page clears it.

```mermaid
flowchart TD
    A["index entry found<br/>row address (page, slot)"] --> B{"visibility map bit<br/>of that table page set?"}
    B -->|yes| C["answer from the index<br/>no table access"]
    B -->|no| D["read the table page<br/>(a 'heap fetch')"]
    D --> E["check the row version<br/>and return it"]
```

**How to read this diagram.** Each entry the scan returns takes one of two paths. The left path costs nothing beyond the index page. The right path reads a table page and is counted as `Heap Fetches` in the plan. The thing to notice is that the choice is made per *table page*, not per query.

**Do it.** The same query with the covering index, in four states (`python demo_l08.py covering`; the first state is forced, because the planner prefers a bitmap scan while the map is empty):

| State | Heap fetches | Pages |
| --- | --- | --- |
| Index on `k` only (bitmap scan) | (table pages: 38) | 41 |
| Covering index, map empty (no `VACUUM` yet), index-only scan forced | 600 | **604** |
| After `VACUUM` (every page marked: 4,616 of 4,616) | **0** | **5** |
| After an `UPDATE` of those 600 rows, before the next `VACUUM` | 1,200 | 807 |

**What happened?** Before `VACUUM` no bit is set, so every one of the 600 entries needs its table page: 604 pages, no better than the plain index. After `VACUUM`, 5 pages. After the update the new versions sit on pages whose bit is cleared, and the scan finds 1,200 entries (old and new versions) to check: 807 pages. An index-only scan is a promise that depends on vacuum, not on the index alone.

**What people mix up.** "An index-only scan never touches the table." It does not touch the table *for pages whose bit is set*. Check `Heap Fetches` in the plan.

## 15. Why the planner ignores an index

**The situation.** An index exists on the column of the `WHERE`, and the plan scans the whole table anyway. Is the planner wrong?

**Think first.** An index lookup costs a few index pages plus **one table page for every matching row**, and the matching rows are in random table pages. A scan costs every page of the table once. So there is a number of matching rows beyond which the index is the dearer way.

**Do it.** 300,000 rows in 5,173 pages, an index on `k` (799 pages) that is uniform and unrelated to the physical order. Three ways to run `select sum(length(pad)) from x where k < ...`, for growing shares of the table (`python demo_l08.py crossover`):

| Share of rows | Rows | The planner picks | Index scan, pages | Bitmap scan, pages | Sequential scan, pages |
| --- | --- | --- | --- | --- | --- |
| 0.001 % | 1 | index scan | 4 | 4 | 5,173 |
| 0.01 % | 32 | bitmap scan | 35 | 34 | 5,173 |
| 0.1 % | 324 | bitmap scan | 327 | 320 | 5,173 |
| 1 % | 3,057 | bitmap scan | 3,068 | 2,356 | 5,173 |
| 3 % | 9,053 | bitmap scan | 9,079 | 4,371 | 5,173 |
| 10 % | 29,899 | bitmap scan | 29,978 | 5,235 | 5,173 |
| 30 % | 89,824 | bitmap scan | 90,049 | 5,413 | 5,173 |
| 60 % | 180,045 | sequential scan | 180,496 | 5,651 | 5,173 |
| 90 % | 269,691 | sequential scan | 270,362 | 5,888 | 5,173 |

**What happened?**

- An **index scan** visits the table once per row: its pages are about equal to the number of rows (3,068 for 3,057 rows). It passes the size of the table (5,173) at about 1.7 % (5,173 rows).
- A **bitmap scan** first collects all row addresses from the index, sorts them into table-page order, and then visits each table page *at most once*. It can never read much more than the table and beats the index scan from about 1 % on. By pages, it stops winning between 3 % (4,371 pages) and 10 % (5,235 pages).
- A **sequential scan** always reads 5,173.
- The planner picks the bitmap scan up to 30 % and the sequential scan from 60 %: its *estimate* counts the processing of rows as well as pages, so the switch is later than the page count alone suggests. The two agree on the shape, not on the exact point.

**The practical rule.** An index on a column with few different values, such as a status flag, helps only for the rare values.

## 16. A condition that hides the column

**The situation.** The index is sorted by the *value* of the column. A condition can use it only if it asks a question about that order. What about conditions that look similar?

**Do it.** A table of 200,000 rows (1,274 pages) with indexes on an integer `k`, a text `name` and a date `d`. Ten conditions (`python demo_l08.py cannot`):

| Condition | Plan | Pages | Why |
| --- | --- | --- | --- |
| `k = 4242` | index scan | **4** | a plain equality |
| `k + 0 = 4242` | sequential scan | 1,274 | the index is sorted by `k`, not by `k + 0`; the database does not solve the equation |
| `k = 4242.0` | sequential scan | 1,274 | the constant is `numeric`; the column is converted to `numeric` row by row: again a function on the column |
| `k::text = '4242'` | sequential scan | 1,274 | an explicit cast is a function |
| `name like 'name0042%'` | index scan | **5** | a prefix is a range |
| `name like '%0042'` | sequential scan | 1,274 | a suffix has no place in the order |
| `d = date '2021-01-01'` | bitmap scan | 202 | an equality; 202 pages for the matching rows |
| `extract(year from d) = 2021` | sequential scan | 1,274 | a function of the column |
| `d >= '2021-01-01' and d < '2022-01-01'` | bitmap scan | 726 | the same question as a range: the index is back |
| `k <> 4242` | sequential scan | 1,274 | all rows but one: a scan is the right plan |

**What happened?** Whenever the column is wrapped in a function or a cast, the index cannot be searched. There are two ways out: **move the function to the other side** (write the range of dates instead of the year), or build an index *on the expression* (next section).

**What people mix up.** `k = 4242.0` looks harmless. It is not: it compares different types, and the column is converted.

🔬 **Section Challenge — reading a plan**

**Challenge 3 (Diagnose):** There is an index on `orders (created_at)`, and `select * from orders where date_trunc('day', created_at) = date '2026-03-01'` scans the whole table. Why, and give two fixes.

<details><summary>Answer</summary>

The index is sorted by `created_at`, but the condition asks about `date_trunc('day', created_at)`, a function of the column, which has no position in that order. Fix 1: rewrite as a range on the column, `created_at >= date '2026-03-01' and created_at < date '2026-03-02'`. Fix 2: create an expression index on `date_trunc('day', created_at)` and leave the query as it is. The first costs nothing and keeps one index; the second costs an index to maintain.

</details>

## 17. Partial and expression indexes

**The situation 1: a rare value.** 300,000 orders, 1 % are `open`, and you only ever look for open orders by `id`.

**Idea.** Index only the rows that satisfy a condition: a **partial index**. A query must repeat the condition to use it.

| Index | Pages |
| --- | --- |
| On `(status, id)`, all 300,000 rows | 1,158 |
| On `(id) where status = 'open'` | **11** |

The query `where status = 'open' and id > 290000` (100 rows) runs on the partial index as an index-only scan in **4 pages**.

**The situation 2: a computed value.** Users type their e-mail address in any capitalisation, so you search `lower(email) = 'user4242@example.com'`. An ordinary index on `email` is sorted by `email`, not by `lower(email)`. Build an index on the expression:

| Query | Without the expression index | With `create index on o (lower(email))` |
| --- | --- | --- |
| `where lower(email) = 'user4242@example.com'` | 2,500 pages (sequential scan) | **4 pages** |
| `where email = 'User4242@Example.com'` | 2,500 pages | 2,500 pages |

**What happened?** The expression index answers exactly the expression it was built on. The second query does not match it and still scans the table (`python demo_l08.py partial`).

**What people mix up.** "An index on `lower(email)` also speeds up `email = ...`." It does not: the index is sorted by the lower-cased text, and the question is about the original.

---

# Part 3 — Other kinds of index, and the price of every index

## 18. Hash, GIN and BRIN: three questions a B+ tree answers badly

**The situation.** A B+ tree needs an *order*. Some questions have none.

**Three ideas, one at a time.**

- **Hash index.** A hash table on disk. It answers "equal to this value" and nothing else: no ranges, no order. Its entries hold only a hash of the key, not the key, so it can be much smaller for wide keys.
- **GIN** (generalised inverted index). For values that *contain* several things, such as an array or a document. It stores, for every element, the list of rows that contain it, like the index at the back of a book. It answers "which rows contain element x".
- **BRIN** (block range index). It stores only the smallest and the largest value for each run of 16 table pages. It is tiny, and it works only if the values *follow the physical order* of the table, such as an increasing timestamp.

**Do it.** 300,000 rows (`python demo_l08.py kinds`):

| Question | Index | Size of the index | Pages for the query |
| --- | --- | --- | --- |
| `token = md5('4242')`, key of 32 characters | B+ tree | 2,165 pages | not measured here |
| the same | hash | **1,026 pages** | 3 |
| `tags @> array[7]` (900 rows) | GIN | 393 pages | 645 (3 index pages and 642 table pages) |
| `ts between 100000 and 100999`, table in insertion order | BRIN | **3 pages** (a B+ tree on the same column: 825) | **40** |
| the same, table shuffled | BRIN | 3 pages | **4,633** of 4,672 |

**What happened?** The hash index is half the size for the 32-character key. GIN finds the 900 rows of one array element without looking at anything else. BRIN is three pages, and on the table in order it finds the 1,000 consecutive values in 40 pages. On the shuffled table every run of 16 pages contains every value, so BRIN sends the query to almost every page: no better than a scan. BRIN is a bet on the physical order.

| Workload | Index |
| --- | --- |
| Equality, range, prefix, `ORDER BY` on one column | B+ tree |
| Equality only, wide keys | hash |
| "Contains" (array, document, full text) | GIN |
| Huge append-only table, queries on a column that follows the insertion order | BRIN |

## 19. How indexes add write work

**The situation.** Everything so far was about reading. What does an index cost when you add rows?

**Think first.** An insert must put an entry into *every* index of the table. The entry goes to the leaf where its key belongs. For a *random* key that is a different leaf each time. And in PostgreSQL the first change of a page after a checkpoint writes a **full-page image** of 8 kB into the log (L13 explains why), so every different leaf touched costs 8 kB of log.

**How many different leaves?** An index has *P* leaves, and *n* random keys are inserted. One key misses a given leaf with probability 1 − 1/*P*; all *n* miss it with probability (1 − 1/*P*)ⁿ. So a leaf is hit with probability 1 − (1 − 1/*P*)ⁿ, and the expected number of different leaves hit is

**P × (1 − (1 − 1/P)ⁿ)**.

For *P* = 547 (an index of 200,000 `int` keys) and *n* = 1,000: 547 × (1 − (1 − 1/547)¹⁰⁰⁰) = **459** leaves.

**Measure it.** Insert 1,000 rows into a table of 200,000 rows, after a `CHECKPOINT`, with 0 to 4 indexes on random columns (`python demo_l08.py writecost`):

| Random-key indexes | Pages dirtied | Full-page images | Log bytes | Log bytes per row |
| --- | --- | --- | --- | --- |
| 0 | 8 | 1 | 84,281 | 84 |
| 1 | **501** | 494 | 3,782,290 | **3,782** |
| 2 | 902 | 895 | 6,801,679 | 6,802 |
| 3 | 1,394 | 1,387 | 10,496,883 | 10,497 |
| 4 | 1,839 | 1,832 | 13,841,012 | 13,841 |

**What happened?** The first random index dirties 501 pages (the 8 of the table plus about 493 leaves: the formula said 459, and splits account for the rest) and writes 3.8 kB of log per row. Every further index adds about the same. **The cost of an index on writes is the number of different pages it touches**, not the number of rows.

## 20. Random keys and sequential keys

**The situation.** The same index, the same table, the same number of rows: only the order in which the keys arrive differs. Does it matter?

**Do it.** Three tables with 300,000 rows whose primary key is an ascending `bigint`, a **sequential** `uuid` (ascending, 16 bytes), and a **random** `uuid` (16 bytes). Then 2,000 more rows are inserted into each, after a `CHECKPOINT` (`python demo_l08.py uuid`):

| Key | Index pages | Leaf density | Pages dirtied by 2,000 inserts | Full-page images | Log bytes per row |
| --- | --- | --- | --- | --- | --- |
| `bigint`, ascending | 825 | 90 % | 20 | 3 | 139 |
| `uuid`, sequential | 1,158 | 90 % | 23 | 3 | 155 |
| `uuid`, random | **1,419** | **73 %** | **1,084** | **1,065** | **3,432** |

**What happened?** The ascending keys hit the right edge of the index again and again: 20 or 23 pages and about 150 bytes of log per row. The random uuid touches 1,084 different pages, writes 1,065 full-page images and 3,432 bytes of log per row, more than 22 times as much, and its index is bigger and less full.

**What to do.** If you need unguessable identifiers, keep a sequential key as the primary key and put the random one in a second column. If you need time-ordered unique identifiers, use ones that start with a timestamp.

## 21. What goes wrong in practice

| What you notice | What is behind it | How to find it | What to do |
| --- | --- | --- | --- |
| An index exists but the plan scans the table | A function or cast on the column, a numeric constant against an integer column, a leading wildcard | `Filter:` instead of `Index Cond:` in the plan | Rewrite the condition, or build an expression index |
| A multicolumn index is not used | The query does not bind the leading column | `Index Cond` lacks the first column, or the whole index is read | Reorder the columns, or add an index for the other query |
| Index-only scan with many `Heap Fetches` | The visibility map is not set (no recent `VACUUM`, or heavily updated pages) | `Heap Fetches` in `EXPLAIN (ANALYZE)` | Vacuum; accept that hot pages need the table |
| Inserts and updates got slower after "tuning" | Too many indexes, or a random key as primary key | `Shared Dirtied Blocks` and WAL bytes of an `EXPLAIN (ANALYZE, BUFFERS, WAL)` insert | Drop unused indexes (`pg_stat_user_indexes.idx_scan = 0`); sequential keys |
| An index is much bigger than expected | Random inserts (75 % full), or many equal keys without deduplication | `pgstatindex`: `avg_leaf_density` | `REINDEX`; check the arrival order of the keys |
| The planner scans on a status flag | The value matches a large share of the table | The crossover table of section 15 | A partial index for the rare value only |
| A BRIN index does not help | The column does not follow the physical order | `pg_stats.correlation` near 0 | B+ tree, or cluster the table |

## 22. The lecture on one page

- **The idea.** An index is a sorted structure of *(key, row address)*. It trades write work for read work. A point query on 200,000 rows costs 4 pages instead of 2,667.
- **The structure.** A B+ tree keeps only routing keys in the upper pages, all addresses in the leaves, and links the leaves. An entry is about 20 bytes, a page holds a few hundred, so a million rows are three levels deep and a billion four.
- **Growth.** A full page splits in two and sends a key up: copied from a leaf, moved from a routing page. Only a root split makes the tree taller. Ascending keys leave pages 90 % full, random keys 75 %. Equal keys are stored once with a list of addresses.
- **Use.** One tree serves point, range, prefix and `ORDER BY ... LIMIT`. A multicolumn index searches equalities on a prefix of its columns and at most one range after them; the rest can only be checked. A covering index can skip the table, but only for pages that `VACUUM` has marked.
- **Not used.** The planner skips an index when many rows match (by pages: between 3 % and 10 % here) or when the condition wraps the column in a function or a cast. Partial and expression indexes repair the rest.
- **Other kinds and the price.** Hash for equality, GIN for "contains", BRIN for columns that follow the physical order. Every index costs the pages it touches on every insert: 3.8 kB of log per row for a random-key index, and more than 22 times as much for a random uuid as for a sequential key.

**Can you explain it?** Close the page and tell somebody, or the wall: why is a tree of pages shallow where a binary tree is not? What is the difference between the key that moves up in a leaf split and in a node split? Why can an index on `(a, b)` not find `b = 7`? Why does `where k + 0 = 5` ignore the index? What does an index-only scan need from `VACUUM`? Why does a random key cost more than a sequential one although both have the same size? If you get stuck on one, go back to that section.

**Next:** L09 turns to the algorithms that run on top of pages and indexes: joins, sorting and aggregation. **Lab:** [Lab 5](../labs/LAB5_B_Plus_Trees_And_Index_Choice.md) builds a B+ tree on pages and chooses three indexes under page budgets. **Exercises:** [Sheet 3](../exercises/SHEET3_Storage_And_Indexes.md). Related: [08_SQL/21_Database_Internals, Part 2](../../../../08_SQL/21_Database_Internals.md#part-2-b-tree-deep-dive) and [08_SQL/11_Indexes_Performance, composite indexes](../../../../08_SQL/11_Indexes_Performance.md#composite-indexes--column-order-is-everything) restate indexes and the leftmost-prefix rule in short form.

## Common misconceptions

An index existing on the table does not guarantee a scan will use it. Fetching many matching heap pages can cost more than scanning the table.

## Key terms

Fan-out is the number of child routes from an internal page. A covering index supplies all query columns. Visibility can still require heap access.

## Self-test

Predict the result before opening the answers.

1. Where are row references held in the B+ tree model?
2. Why aim for many children per internal page?
3. A path has three index pages and needs one uncached heap page. How many cold reads?
4. Why does ordering by `(customer, created_at)` help a fixed customer's newest-order query?
5. Why might a matching covering index still fetch a PostgreSQL heap page?
6. Which inserted rows add entries to an index with predicate `state = 'open'`?

<details><summary>Worked answers</summary>

1. In leaf entries.
2. High fan-out reduces the number of levels to reach a leaf.
3. Four in the page model.
4. That customer's range is contiguous and the index already orders entries by its second key.
5. The relevant heap page may not be marked all-visible.
6. Only inserted rows that satisfy that predicate.

</details>

## Reading

- DSC Ch 14 *Indexing*
- PG Ch 11 *Indexes*
