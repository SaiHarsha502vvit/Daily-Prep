> **Navigation**: [← B3-DB syllabus](../README.md) · Week 7 · Lab: [Lab 4](../labs/LAB4_Pages_And_Buffer_Manager.md) · Exercises: [Sheet 3](../exercises/SHEET3_Storage_And_Indexes.md)

# L07 — Storage: Pages, Rows and the Buffer Manager

| | |
| --- | --- |
| **Why this matters** | Explain the I/O behind one row lookup and predict which page a buffer will keep. |
| **What you can do afterwards** | (1) count the cost of an operation in pages; (2) draw a page with slots and rows and say what insert, delete and update do to it; (3) compute row sizes and rows per page, with padding, NULLs and large values; (4) say what `DELETE`, `UPDATE`, `VACUUM` and HOT leave behind; (5) compare heap, clustered and column layouts by counted pages; (6) trace a buffer pool by hand with LRU and clock, and explain pins, dirty pages and write-back; (7) explain sequential flooding and why a database keeps its own cache |
| **You need** | L01–L02 (tables and SQL); B2-ADS L04 (hash tables); B3-OS L09 (page cache) helps but is not required |
| **Reading** | DSC Ch 12 *Physical Storage Systems*, Ch 13 *Data Storage Structures*; PG Ch 65 *Database Physical Storage* |
| **Time and route** | Three sittings of about 90 minutes: Part 1 is sections 1–10, Part 2 is sections 11–16, Part 3 is the rest. Sections 1–10 follow rows into pages. Sections 11–16 cover changes to stored rows. Sections 17–27 cover the buffer pool. Trace pages in Lab 4. |
| **Verified on** | PostgreSQL 17.4 (8 kB pages, autovacuum off), Python 3.13. Every table and number is printed by [`../labs/lab4/demo_l07.py`](../labs/lab4/demo_l07.py); the command is named in each section. Tables marked *simulation* are computed, not measured |

## Before you start

[L01](L01_Relational_Model_And_Algebra.md) defines rows. A file contains bytes. A page gives database I/O a fixed-size unit to read and write.

## The big picture

**The whole lecture in three sentences.** Storage hands over whole pages, so every cost is counted in pages; a page keeps slots that point at its rows, so rows can move while their addresses stay the same; and a buffer pool keeps pages in memory, counting users, remembering changes and deciding which page leaves, which breaks on a sequential scan.

```mermaid
flowchart LR
    A["Row address"] --> B["Page and slot"]
    B --> C["Buffer pool"]
    C --> D["Storage read or write"]
```

**How to read this diagram.** An address tells the engine which page to bring into memory and which slot to follow. The buffer pool decides whether accessing the page needs storage I/O.

---

# Part 1 — Rows on a page

## 1. One row costs one page

**The situation.** A table is a 10 GB file. You want one row, 40 bytes long, and you know where it is. How much does the machine read?

**Guess first.** Most people say "40 bytes". Write your guess down.

**What really happens.** Storage devices, and the operating system in front of them, do not hand out single bytes. The smallest piece that can be fetched is a **block** of a few kilobytes. A database chooses its own block size and calls it a **page**: 8,192 bytes (8 kB) in PostgreSQL. A table is a file made of pages, and the database reads and writes **whole pages, never single rows**.

| What you wanted | What storage delivers |
| --- | --- |
| 1 row of 40 bytes | 1 page of 8,192 bytes |
| 100 rows that happen to lie on the same page | the same 1 page |
| 100 rows on 100 different pages | 100 pages |

The last two lines are the important ones: the cost does not depend on the number of rows but on **how many different pages they lie on**. Run `python demo_l07.py page` and look at its last lines: a row fetched by its physical address (`ctid`) reports `Buffers: shared hit=1`.

```text
Tid Scan on t (actual rows=1 loops=1)
  TID Cond: (ctid = '(0,3)'::tid)
  Buffers: shared hit=1
```

One row, one page. `shared hit` means that the page was already in memory, `shared read` that it had to be fetched; in both cases one page was *accessed*, and that is the number we count.

**In short:** storage delivers pages, so the cost of a query is the number of pages it touches.

## 2. A table is a file of pages, and a row has an address

**The situation.** You want to tell somebody where a row is. Which two numbers do you need?

**Do it.** The table is a file cut into pages, numbered from 0. Number the page, then the position of the row inside it. The pair is the row's address, in PostgreSQL the **ctid**: the five rows of our table `t`, all on page 0, have the addresses (0, 1), (0, 2), (0, 3), (0, 4) and (0, 5).

**What happened?** The first number says which page to fetch, and it is the one that costs. The second says where to look inside the page after it was fetched, and it costs nothing. Every index (L08) is a list of *(key, address)*, so if an address ever changed, all lists would have to change. The next sections ask how a page can keep addresses *stable* while rows come and go.

## 3. Two tries that fail

**The situation.** You have an empty page and rows of different lengths (a name can have 3 or 300 characters). Two simple designs come to mind. Judge each by two things: how much space it wastes, and what happens to a row's address when something is deleted.

**Try 1: equal boxes.** Cut the page into boxes as big as the longest allowed row (1,000 bytes), and put row *k* into box *k*. A page of 8,192 bytes has 8 boxes. Four rows of 60 bytes:

| Box | Content | Bytes used | Bytes wasted |
| --- | --- | --- | --- |
| 0–3 | a row of 60 bytes each | 60 | 940 |
| 4–7 | empty | 0 | 1,000 |

Addresses are stable, but the page holds 8 rows where a good layout holds 120 (60 rounded to 64, plus a 4-byte slot: floor(8,168 / 68) = 120). A table of 1,000,000 short rows needs 125,000 pages instead of about 8,300.

**Try 2: rows back to back,** addressed by the byte position. A page of 64 bytes with A (10 bytes), B (6 bytes), C (12 bytes), and an index that remembers positions:

| Row | Bytes before | Index remembers | Bytes after deleting B and sliding C down | Is the index right? |
| --- | --- | --- | --- | --- |
| A | 0–9 | 0 | 0–9 | yes |
| B | 10–15 | 10 | gone | |
| C | 16–27 | 16 | **10–21** | **no: position 16 is empty now** |

Deleting one row changed the address of another. Every index that remembers C's position would have to be found and rewritten, for one `DELETE`.

**The actual problem** is not the hole. It is that the *address* of a row was the same thing as its *place*. We want to move the place without changing the address.

## 4. The fix: one extra step between the address and the row

**The situation.** The same page, the same three rows. This time the address names a *slot*, and the slot says where the row is.

**The idea in everyday words.** A coat check: you get ticket number 7, and the attendant may move your coat to another rack as often as needed; the ticket names a *record* of the place, not the place. (The comparison stops fitting where many users change one page at once: L11.)

**Before.** Three rows, three slots. A slot holds two numbers: the offset where the row starts and its length. The slots live at the beginning of the page, and the rows start at the end and grow towards the front. This is the picture after inserting A, B and C into a page of 64 bytes (run `python demo_l07.py slotted`):

**insert 12 bytes 'CCCCCCCCCCCC'** returns 2, free_space() = 16

| bytes | what is there |
| --- | --- |
| 0-7 | header: slot_count = 3, free_end = 36 |
| 8-11 | slot 0: (offset 54, length 10) |
| 12-15 | slot 1: (offset 48, length 6) |
| 16-19 | slot 2: (offset 36, length 12) |
| 20-35 | free gap (16 bytes) |
| 36-47 | record in slot 2: CCCCCCCCCCCC |
| 48-53 | record in slot 1: BBBBBB |
| 54-63 | record in slot 0: AAAAAAAAAA |


**Do it.** Read the table from the top. Bytes 0–7 are the header, which stores how many slots exist (`slot_count`) and where the row area starts (`free_end`). Bytes 8–19 are three slots of 4 bytes. Then comes a gap of free space. Then the rows, with the first row at the very end of the page.

**What happened?** The address of C is *(page, slot 2)*. The bytes of C can be anywhere, as long as slot 2 says where.

**The name.** This is the **slotted page**. The array of slots is called the *slot array* (PostgreSQL: *line pointers*). The two growing zones leave one gap in the middle, which is the free space of the page.

```mermaid
flowchart LR
    subgraph page["one page, byte numbers grow to the right"]
        direction LR
        A["header<br/>slot_count, free_end"] --> B["slot 0, slot 1, ...<br/>grow to the right"] --> C["free gap"] --> D["... row 1, row 0<br/>grow to the left"]
    end
    B -. "slot k says where row k is" .-> D
```

**How to read this diagram.** Read the page from left to right. The header comes first, then the slots, then the free gap, then the rows. The slot array grows to the right and the rows grow to the left, so the gap is shared and neither zone needs a reserved size. The dotted arrow is the indirection: a slot (left) points to a row (right).

**Why it works.** The outside world remembers only *(page, slot number)*. Rows may slide anywhere inside the page, as long as the slot is updated at the same moment, and the slot number never changes. The price is 4 bytes per row for the slot and one more step to find the row.

**What people mix up.** The slot number and the offset. The slot number is a *name* (it never changes while the row lives); the offset is a *place* (it changes whenever the row moves).

**In short:** the address of a row names a slot, the slot says where the row is, and so the row can move without its address changing.

## 5. Delete a row, then insert another

**The situation.** Row B is no longer needed. A new row D of 5 bytes arrives.

**Before.** The page after A, B and C (the table of section 4).

**Do it, step 1: delete slot 1.** We do not touch the bytes of B. We only mark the slot as free by setting it to (0, 0).

**delete slot 1**, free_space() = 16

| bytes | what is there |
| --- | --- |
| 0-7 | header: slot_count = 3, free_end = 36 |
| 8-11 | slot 0: (offset 54, length 10) |
| 12-15 | slot 1: free (0, 0) |
| 16-19 | slot 2: (offset 36, length 12) |
| 20-35 | free gap (16 bytes) |
| 36-47 | record in slot 2: CCCCCCCCCCCC |
| 48-53 | dead bytes (6) |
| 54-63 | record in slot 0: AAAAAAAAAA |


**What happened?** B's six bytes (48–53) are still there but nobody points at them: they are **dead bytes**. The gap did not grow, so `free_space()` is still 16. The slot numbers of A and C did not change; this is exactly what section 3 could not do.

**Do it, step 2: insert D.** The page looks for the lowest free slot and finds slot 1. It places D directly below `free_end`, and the slot gets the new place.

**insert 5 bytes 'DDDDD'** returns 1, free_space() = 11

| bytes | what is there |
| --- | --- |
| 0-7 | header: slot_count = 3, free_end = 31 |
| 8-11 | slot 0: (offset 54, length 10) |
| 12-15 | slot 1: (offset 31, length 5) |
| 16-19 | slot 2: (offset 36, length 12) |
| 20-30 | free gap (11 bytes) |
| 31-35 | record in slot 1: DDDDD |
| 36-47 | record in slot 2: CCCCCCCCCCCC |
| 48-53 | dead bytes (6) |
| 54-63 | record in slot 0: AAAAAAAAAA |


**After.** D lives in slot 1 at bytes 31–35: the slot *number* was reused for a different row. That is only correct because nobody remembers the address (page, slot 1) for B any more (L12 explains what guarantees this).

**What people mix up.** "Delete frees the space." It frees the *slot* at once. The bytes of the row can be used again only after the page has been compacted (next section), and in PostgreSQL only after `VACUUM` has proved that nobody can still see the old row (section 12).

## 6. Update a row: in place, or by moving it inside the page

**The situation.** Row A (10 bytes) must become 14 bytes long.

**Before.** The page after inserting D: free gap of 11 bytes (bytes 20–30), and dead bytes of B at 48–53.

**What can happen?** Three cases, in this order:

| New length compared with the old | What the page does |
| --- | --- |
| Shorter or equal | Overwrite in place, keep the offset, store the new length |
| Longer, and it fits in the free space of the page | Write the row somewhere else *in the same page*, point the slot at the new place |
| Longer, and it does not fit | Refuse; the old row stays (a real database may move the row to another page; then the address changes, see section 14) |

**Do it.** The new row needs 14 bytes. The gap is only 11, but the page has more free bytes in total: the 11 of the gap, the 10 bytes of A's old copy, which become free the moment A moves, and the dead 6 bytes of B. The free bytes are **scattered**, so the page first **compacts**: it slides all live rows to the end of the page, back to back, and updates every slot. Then the gap is large enough.

**update slot 0 to 14 bytes 'EEEEEEEEEEEEEE'** returns True, free_space() = 13

| bytes | what is there |
| --- | --- |
| 0-7 | header: slot_count = 3, free_end = 33 |
| 8-11 | slot 0: (offset 33, length 14) |
| 12-15 | slot 1: (offset 59, length 5) |
| 16-19 | slot 2: (offset 47, length 12) |
| 20-32 | free gap (13 bytes) |
| 33-46 | record in slot 0: EEEEEEEEEEEEEE |
| 47-58 | record in slot 2: CCCCCCCCCCCC |
| 59-63 | record in slot 1: DDDDD |

**After.** The row of slot 0 now has 14 bytes at offset 33; the rows of slots 1 and 2 moved to 59 and 47. All three slot *numbers* are unchanged, only the offsets changed, and the free gap is 13 bytes.

**What happened?** Compaction rewrote the offsets of three rows, and nobody outside the page noticed, because they all use slot numbers.

**In short:** an insert takes the lowest free slot, an update is in place when the row does not grow, a page compacts itself when the free bytes are scattered, and no slot number ever changes.

🔬 **Section Challenge — the slotted page**

**Challenge 1 (Compute):** On the 64-byte page after the last step (slots `(33, 14) (59, 5) (47, 12)`, `free_end` 33), (a) can you insert a record of 9 bytes? (b) of 14 bytes? (c) After deleting slot 2, can you then update slot 0 to 20 bytes?

<details><summary>Answer</summary>

(a) Free space in total: 64 − 8 − 12 − (14 + 5 + 12) = 13 bytes. A 9-byte record needs a new slot (all three slots are used): 9 + 4 = 13 ≤ 13, and the gap (`free_end` 33 − 20 = 13) holds it exactly: **yes**, `free_space()` becomes 0. (b) 14 + 4 = 18 > 13: **no**. (c) After the delete, live bytes are 14 + 5 = 19, total free = 64 − 8 − 12 − 19 = 25; the update needs 20 and gets back the 14 bytes of its old row: 20 ≤ 25 + 14: **yes**, after compaction.

</details>

## 7. The real page of PostgreSQL

**The situation.** Everything so far was a model with a 64-byte page. Does a real page look like this?

**Before.** A real table `t(id int, name text, n smallint)` with five rows `row1` ... `row5`. Run `python demo_l07.py pagemap`:

| bytes | what is there |
| --- | --- |
| 0-23 | page header (24 bytes): lower = 44, upper = 7992 |
| 24-27 | slot 1: row starts at 8152, is 36 bytes long (address (0,1)) |
| 28-31 | slot 2: row starts at 8112, is 36 bytes long (address (0,2)) |
| 32-35 | slot 3: row starts at 8072, is 36 bytes long (address (0,3)) |
| 36-39 | slot 4: row starts at 8032, is 36 bytes long (address (0,4)) |
| 40-43 | slot 5: row starts at 7992, is 36 bytes long (address (0,5)) |
| 44-7991 | free space (7948 bytes) |
| 7992-8027 | row of slot 5 (36 bytes) |
| 8028-8031 | padding to a multiple of 8 (4 bytes) |
| 8032-8067 | row of slot 4 (36 bytes) |
| 8068-8071 | padding to a multiple of 8 (4 bytes) |
| 8072-8107 | row of slot 3 (36 bytes) |
| 8108-8111 | padding to a multiple of 8 (4 bytes) |
| 8112-8147 | row of slot 2 (36 bytes) |
| 8148-8151 | padding to a multiple of 8 (4 bytes) |
| 8152-8187 | row of slot 1 (36 bytes) |
| 8188-8191 | padding to a multiple of 8 (4 bytes) |

**Do it.** Read it like the small page. A real page has a 24-byte header, and the slot array starts at byte 24 with 4 bytes per slot. The header stores two numbers, `lower` (end of the slot array: 24 + 5 × 4 = 44) and `upper` (start of the row area: 7,992), so the free space is `upper − lower` = 7,948 bytes. The first row is 36 bytes long and ends at the end of the page, but it starts at 8,152, not at 8,156: PostgreSQL gives every row a multiple of 8 bytes, so 4 padding bytes follow each row.

## 8. Inside one row: header and data

**The situation.** The row of `row1` is 36 bytes long. Where do they come from?

**Before.** The first 24 bytes are the **row header**: who created the row and who deleted it (two transaction numbers, explained in L12), the row's own address, a few flag bits and a column count. That leaves 12 bytes of data. Run `python demo_l07.py decode`:

| data bytes | hex | meaning |
| --- | --- | --- |
| 0-3 | 01 00 00 00 | id = 1 (4 bytes, little endian) |
| 4 | 0b | text length byte: 11 means a 5-byte value, counting this byte |
| 5-8 | 72 6f 77 31 | the characters row1 |
| 9 | 00 | padding: the next column needs an even address |
| 10-11 | 01 00 | n = 1 (2 bytes, little endian) |

**Do it.** Go through the table. The number `id = 1` takes 4 bytes. The text starts with a length byte (11, which means "5 bytes follow, counting this one"), then the four characters. Then the next column, the smallint, needs an even address; we are at 9, so one byte of **padding** fills the gap. Then the 2 bytes of `n`. Total: 4 + 5 + 1 + 2 = 12, and 24 + 12 = 36.

## 9. Padding: the order of the columns changes the size of the table

**The situation.** Two tables have the same six columns: three `boolean` (1 byte each) and three `bigint` (8 bytes each). They differ only in the order of the columns. Do they take the same space?

**Guess first.** The usual answer is "yes: 3 × 1 + 3 × 8 = 27 bytes". Write yours down.

**The rule.** The processor works fastest when an 8-byte number starts at an address divisible by 8, so PostgreSQL inserts padding before it. A `bigint` is aligned to 8 bytes, a `boolean` to 1.

**Before.** `a1(a bool, b bigint, c bool, d bigint, e bool, f bigint)` and `a2(b bigint, d bigint, f bigint, a bool, c bool, e bool)`.

**Do it.** Place the columns of `a1` one by one, counting from the first data byte:

| Column | Needs | Placed at | Padding before it |
| --- | --- | --- | --- |
| a (bool) | 1 byte | 0 | 0 |
| b (bigint) | multiple of 8 | 8–15 | 7 bytes (1–7) |
| c (bool) | 1 byte | 16 | 0 |
| d (bigint) | multiple of 8 | 24–31 | 7 bytes (17–23) |
| e (bool) | 1 byte | 32 | 0 |
| f (bigint) | multiple of 8 | 40–47 | 7 bytes (33–39) |

The data takes 48 bytes, 21 of them padding. In `a2` the three bigints sit together at 0–23 and the booleans at 24–26: 27 bytes, no padding between columns.

**After.** Add the 24-byte header. With 200,000 rows in each table, `python demo_l07.py align` measures `lp_len` 72 and 51, 107 and 136 rows on page 0, 1,870 and 1,471 pages, which agree with the computation:

**What happened?** The same data takes 72 bytes in one table and 51 in the other. How many rows fit on a page follows from section 7: a row takes its length rounded up to a multiple of 8, plus a 4-byte slot, from the 8,168 bytes that remain after the 24-byte page header.

| Table | Length | Rounded + slot | Rows per page | Pages for 200,000 rows |
| --- | --- | --- | --- | --- |
| `a1` | 72 | 72 + 4 = 76 | floor(8,168 / 76) = 107 | ceil(200,000 / 107) = 1,870 |
| `a2` | 51 | 56 + 4 = 60 | floor(8,168 / 60) = 136 | ceil(200,000 / 136) = 1,471 |

Both columns agree with the measurement. The second table is 21 % smaller, and so is every scan of it.

**The rule that follows.** Put the wide columns first and the small ones last: it costs nothing at design time and cannot be repaired cheaply later.

## 10. NULL costs nothing, but its bookkeeping does, and big values move away

**The situation.** A table has nine integer columns and many rows with missing values. How much space does a NULL take?

**Guess first.** A NULL has no value, so no bytes. But the database must still *know* which columns are missing.

**The null bitmap.** A row that contains at least one NULL gets a **null bitmap** in its header: one bit per column, 1 for "present" and 0 for "NULL". A row without NULL has no bitmap. The bitmap is padded to the header's multiple of 8 bytes.

**Do it.** Four rows of the nine-column table; `python demo_l07.py nulls` measures their `lp_len` and agrees:

| Row | NULLs | Header | Data | Total |
| --- | --- | --- | --- | --- |
| 1 | none | 24, no bitmap | 9 × 4 = 36 | **60** |
| 2 | 4 | 9 bits → 2 bytes: 23 + 2 = 25 → 32 | 5 × 4 = 20 | **52** |
| 3 | all 9 | 32 | 0 | **32** |
| 4 | the last one | 32 | 8 × 4 = 32 | **64** |

**What happened?** A NULL costs no bytes, so a sparse row is small. But the *presence* of a bitmap can cost up to 8 bytes for the whole row: row 4, with a single NULL, is larger than row 1, with none.

**What about a value that does not fit on a page?** A page is 8 kB, and a document can be 100 kB. PostgreSQL does not let a row span pages. When a row would exceed about 2 kB, its big columns are first compressed. If that is not enough, they move to a second hidden table, the **TOAST table**, cut into chunks of about 2 kB, and the row keeps an 18-byte pointer.

Two tables with 1,000 rows each and a column `big` of about 10 kB: in `doc` the text repeats itself (it compresses), in `doc2` it is made of hashes (it does not). `python demo_l07.py toast` measures:

| | `doc` | `doc2` |
| --- | --- | --- |
| Stored bytes of `big` | 133 (compressed, stays in the row) | 10,240 (not compressible, moves out) |
| Pages of the main table | 22 | 7 |
| Pages of the TOAST table | 0 | 1,500 |
| Pages read by `sum(id)` | | 7 |
| Pages read by `sum(length(big))` | | 4,047 |

**What happened?** The main table of `doc2` is tiny (7 pages), and the big values live elsewhere: a query that does not touch `big` reads 7 pages, and one that does reads 4,047, because each value must be put together from about six chunks. The consequence is practical: `SELECT *` on a table with big columns pays for values you may never look at.

**In short:** a row is a 24-byte header, an optional null bitmap, and columns with padding; reorder columns widest first; very large values are moved to a TOAST table and read only when asked for.

---

# Part 2 — What changes leave behind, and other ways to lay out pages

## 11. Delete does not erase

**The situation.** You delete half of the rows of a table. Does the table get smaller? Does a scan get faster?

**Guess first.** Write down two answers, one for each question.

**Before.** A table `d` with 2,000 rows of about 133 bytes. It occupies 35 pages. Page 0 holds the rows with ids 1, 2, 3, 4, ...

**Do it.** Delete every second row (`delete from d where id % 2 = 0`) and look at page 0 *before anything reads it again* (a read could tidy the page). Run `python demo_l07.py dead`:

| Slot | State (`lp_flags`) | Row length | Marked as deleted (`xmax` set) |
| --- | --- | --- | --- |
| 1 | 1 = in use | 133 | no |
| 2 | 1 = in use | 133 | **yes** |
| 3 | 1 = in use | 133 | no |
| 4 | 1 = in use | 133 | **yes** |

**After.** The deleted rows are still on the page, with their full length. The only difference is one number in the row header, `xmax`: the identifier of the transaction that deleted it.

**What happened?** A delete *stamps* a row, it does not erase it. The reason comes from L12: a transaction that started before the delete must still see the row, so the old bytes must stay until no such transaction can exist. The deleted-but-still-present row is a **dead row** (a dead *version*).

## 12. `VACUUM`: the space becomes reusable

**The situation.** The dead rows take half of the page. How does the space come back?

**Before.** The state after the delete: 35 pages, 1,000 live rows and 1,000 dead ones.

**Do it.** Run `VACUUM d`. It looks at every page, removes the dead rows that nobody can see any more, and records how much free space each page has.

| | Before `VACUUM` | After `VACUUM` |
| --- | --- | --- |
| Slot 2 and 4 of page 0 | in use, 133 bytes (dead) | `lp_flags` 0 = **unused**, length 0 |
| Pages in the file | 35 | 35 |
| Free space in the table | not reusable yet | 49.5 % |

The free space of every page is written into the **free space map**, a small extra file with one entry per page. An `INSERT` asks it "which page has room for 133 bytes?". In the demo the map knows 35 pages with room, together 141,056 bytes, at most 6,144 bytes on one page.

**What happened?** `VACUUM` turned dead rows into *reusable space inside the file*. The next step shows that it is reused: insert 1,000 new rows.

| | Pages in the file |
| --- | --- |
| After loading 2,000 rows | 35 |
| After deleting 1,000 and `VACUUM` | 35 |
| After inserting 1,000 new rows | **35** |

**So the answers to your guesses:** the table did *not* get smaller after the delete (35 pages), nor after `VACUUM`, and a scan still reads 35 pages, half of them empty. `VACUUM` makes space reusable; it does not give it back.

## 13. When the file does shrink, and when it cannot

**The situation.** A file that never shrinks is a problem. Is there any way to make it smaller?

**Do it.** Three experiments on the same table (`python demo_l07.py dead`, last lines):

| What you do | Pages afterwards |
| --- | --- |
| Delete every row with `id > 1000`, then `VACUUM` | 35 → **18** |
| Then `VACUUM FULL` | **9** |
| Another table `e`: delete the *first* half of the rows, then `VACUUM` | 35 → **35** |

**What happened?** There are two ways, and one way where it does not work.

- A plain `VACUUM` can cut pages off **the end** of the file when they are completely empty (35 → 18).
- `VACUUM FULL` writes all live rows again into a new compact file (18 → 9). It needs an exclusive lock on the table and a full copy, so it is a maintenance job, not routine.
- A plain `VACUUM` cannot do anything when the live rows are at the end of the file, because it never moves rows between pages (`e`: 35 → 35).

**In short:** delete stamps, `VACUUM` makes the space reusable inside the file, only empty pages at the end are cut off, and `VACUUM FULL` rebuilds the table.

## 14. Update: a new version, and the shortcut called HOT

**The situation.** You change one column of one row. What does the database write?

**Before.** One row, version 1, on page 0, slot 1, with an index that points at (0, 1).

**Do it.** An update is a delete plus an insert: the old version is stamped with `xmax` and a **new version** is written. Two cases:

| Where the new version goes | What the indexes must do |
| --- | --- |
| On another page | every index of the table gets a new entry for the new address, even indexes on columns that did not change |
| On the same page, and no indexed column changed | nothing: the old slot becomes a **redirect** to the new version, and the index entry stays valid |

The second case is the shortcut, a **heap-only tuple (HOT) update**.

```mermaid
flowchart TB
    subgraph before["before the update"]
        I1["index entry<br/>(page 0, slot 1)"] --> S1["slot 1"] --> V1["version 1<br/>a = 10"]
    end
    subgraph after["after a HOT update of a"]
        I2["index entry<br/>(page 0, slot 1)<br/>unchanged"] --> S2["slot 1<br/>redirect"] --> S3["slot 5"] --> V3["version 2<br/>a = 11<br/>heap-only"]
    end
    before --> after
```

**How to read this diagram.** Top: the index points to slot 1, which points to the row. Bottom: after a HOT update the index entry is untouched, slot 1 redirects to slot 5, and slot 5 holds the new version. A reader coming through the index takes one extra hop inside the page. The thing to notice is that the index cannot tell that the row changed.

**Room for the new version.** A HOT update needs free space on the same page; a table can reserve it with **fillfactor**: 70 means that a load fills pages only to 70 %.

**Try it.** Two tables of 10,000 rows, one filled to 100 % and one to 70 %. First update a column `a` that has no index, then a column `b` that has one (`python demo_l07.py hot`):

| Table | Pages after loading | Pages after updating every `a` | HOT updates of `a` | Updates of `b` | HOT updates of `b` |
| --- | --- | --- | --- | --- | --- |
| `fillfactor` 100 | 134 | 267 | 0 | 10,000 | 0 |
| `fillfactor` 70 | 193 | 300 | 4,432 | 10,000 | 0 |

**What happened?** With `fillfactor` 100 every page is full, no new version has room on its page, no update is HOT, and the table doubles (134 → 267 pages). With 70 %, 4,432 of the 10,000 updates are HOT: the room runs out after a little under half of the rows of a page; page 0 shows 23 redirect pointers, each leading to a heap-only row. Updating the indexed column `b` is never HOT, because the index must learn the new value, so an index on a column that changes often takes away the shortcut for every update of that column.

🔬 **Section Challenge — what updates and deletes leave behind**

**Challenge 2 (Reason):** The table `orders` has an index on `status`, `fillfactor` 100, and a nightly job runs `UPDATE orders SET status = 'archived' WHERE ...` for millions of rows. Give two reasons why it is slower than the same job on a table where `status` has no index and `fillfactor` is 70.

<details><summary>Answer</summary>

(1) `status` is indexed, so no update can be HOT: every new version needs a new entry in the `status` index (and in every other index), which means more pages written and more log. (2) With `fillfactor` 100 every page is full, so most new versions land on other pages, which again forces new index entries and spreads the table over more pages. With no index and `fillfactor` 70 the new version would usually sit next to the old one and nothing else would be touched.

</details>

## 15. Sorted files and clustering

**The situation.** A heap puts rows wherever there is room. You want the rows with `k` between two values. What can the layout of the pages do for you?

**Idea: keep the file sorted by `k`.** A binary search over the *pages* finds one key in ceil(log₂ 2,858) = 12 reads for the table below instead of 2,858, and a range is one run of pages. But inserting into the middle of a sorted file moves everything behind it and changes every address, so the heap stays unsorted and a separate sorted structure (L08) finds rows. What is possible is to sort the heap *once*, to match an index: PostgreSQL's `CLUSTER` rewrites the table in the order of an index.

**Do it.** 200,000 rows with random `k`; the query reads the 408 rows with `k` between 500,000 and 501,999, through an index. Run `python demo_l07.py sorted`:

| Table state | Pages touched by the query |
| --- | --- |
| Heap, rows in random order (insertion order) | 411 |
| After `CLUSTER` (rows sorted by `k` on disk) | **11** |
| For comparison: a full scan of the table | 2,858 |

**What happened?** Before, the 408 matching rows were spread over almost as many pages (411 pages touched, index pages included): about one page per row. After the rewrite, neighbouring keys are on neighbouring pages: 408 rows at about 70 rows per page are 6 heap pages, plus the index pages, 11 in all.

**The catch.** `CLUSTER` is a one-time rearrangement. New rows go wherever there is room. After 100,000 more random inserts, the statistic that measures how well key order and page order agree (`correlation`) was about 0.4 again: the order has decayed. (InnoDB keeps the table itself as a tree on the primary key and pays for it on every insert; PostgreSQL keeps a heap.)

## 16. Rows or columns?

**The situation.** A table has 8 integer columns and 1,000,000 rows. A report only needs `sum(c3)`.

**Before.** In a **row store** a page holds whole rows. To sum one column the database reads *all* pages, so all 8 columns.

**Idea.** In a **column store** every column has its own pages: the report reads only the pages of `c3`, but a whole row needs one page per column.

**Do it (simulation).** Using the numbers of section 9 (row of 24 + 32 = 56 bytes, 136 rows per page; a column page holds 8,168 / 4 = 2,042 values), `python demo_l07.py layout` computes:

| | Row layout | Column layout |
| --- | --- | --- |
| Pages for `sum(c3)` over 1,000,000 rows | 7,353 | 490 |
| Pages for the whole row of one person | 1 | 8 |

**Measure what can be measured.** A table that contains only the column `c3` is *still a row store*: it keeps the 24-byte header and the 4-byte slot for every 4-byte value (200,000 rows):

| Table | Pages |
| --- | --- |
| `wide` (8 columns) | 1,471 |
| `narrow` (only `c3`) | 896 |
| *simulation:* one column, no row header | 98 |

The narrow row store is only 1.6 times smaller. A real column store gains twice: it reads fewer columns, and it has no per-row header. PostgreSQL has no such layout; the point is to *count* the trade: 15 times fewer pages for the aggregate, 8 times more for a whole row.

**In short:** a heap is cheap to write and expensive to search; sorting it once helps until new rows arrive; splitting it by column helps scans of a few columns and hurts whole-row reads.

---

# Part 3 — The buffer manager

## 17. A cache between the queries and the storage

**The situation.** Ten queries in a row look at the same page. Should the machine fetch it from storage ten times?

**The idea.** Keep a number of pages in memory. The memory area is the **buffer pool**; it is an array of **frames**, and each frame can hold one page. The part of the database that runs it is the **buffer manager**. It offers one operation to everything else: *give me page p*. We call it `fetch(p)`.

**Before.** A pool with 3 frames, all empty. Requests: page 7, 8, 7, 9, 7.

**Do it.** For each request, first look whether the page is in a frame (a hash table from page number to frame answers that without searching).

| Request | Is the page in the pool? | What happens | Pages read from storage so far |
| --- | --- | --- | --- |
| 7 | no | **miss**: read it into a free frame | 1 |
| 8 | no | miss: read it into a free frame | 2 |
| 7 | yes | **hit**: nothing to read | 2 |
| 9 | no | miss: read it into the last free frame | 3 |
| 7 | yes | hit | 3 |

**What happened?** Five requests cost three reads. The number of reads is the number of *misses*; a hit costs nothing. The aim of everything that follows is to make hits as frequent as possible.

## 18. Pinning: a page in use must not leave

**The situation.** The pool is full, and a new request needs a frame. Some page has to be thrown out. What if that page is just being read by another query?

**Before.** Query Q1 has page 7 and is halfway through reading its rows. Query Q2 needs page 9; the pool is full; page 7 is the one chosen for eviction.

| Moment | Frame 0 holds | What Q1 sees |
| --- | --- | --- |
| Q1 starts reading | page 7 | rows of page 7 |
| Q2 evicts page 7 and loads page 9 into frame 0 | page 9 | **rows of page 9**, as if they belonged to page 7 |

**What happened?** Q1 reads bytes that now belong to another page, and nobody noticed. We need a way to say "I am using this page".

**The fix.** Every frame has a **pin count**. `fetch(p)` adds 1, and when the caller is done, `unpin(p)` subtracts 1. A frame with a pin count above zero is never chosen for eviction. It is a *count*, not a yes/no flag, because two queries can use one page at the same time: only after both have unpinned is the page free to leave.

**Repeat the experiment with the fix.** Q1 pins page 7 (count 1). Q2 needs a frame, sees that frame 0 is pinned, and takes another one. If *every* frame is pinned, there is nothing to take, and the request must wait or fail: this is the `NoFreeFrame` error of Lab 4.

## 19. The dirty flag and write-back

**The situation.** A query changes a row on page 7, in memory. When does the change go to storage?

**Idea 1: at once** (write-through). Simple and safe, but think of a hot page that is changed 100 times in one second: it would be written 100 times.

**Idea 2: later** (write-back). Mark the frame **dirty** ("this differs from storage") and write the page only when the frame is needed for another page, or at a checkpoint.

| Policy | Page 7 changed 100 times, then evicted: writes to storage |
| --- | --- |
| Write-through | 100 |
| Write-back with a dirty flag | **1** |

**Rules of write-back** (the grader of Lab 4 checks every one):

1. `unpin(p, dirty = true)` sets the flag; a later `unpin(p, dirty = false)` must *not* clear it. Otherwise a change is lost.
2. A **dirty** victim is written first, then its frame is reused.
3. A **clean** victim can leave the cache without a write.
4. Nothing else writes: not `unpin`, not a clean page.

```mermaid
flowchart TD
    A["fetch(p)"] --> B{"p in a frame?"}
    B -->|yes| C["pin count + 1<br/>mark recently used"]
    B -->|no| D{"a free frame<br/>or an unpinned one?"}
    D -->|"no: all pinned"| X["error: no free frame"]
    D -->|yes| E{"victim dirty?"}
    E -->|yes| F["write victim to storage"]
    E -->|no| G["drop victim"]
    F --> H["read p into the frame"]
    G --> H
    H --> C
    C --> R["return the frame"]
```

**How to read this diagram.** Follow `fetch(p)` from the top. The short path on the right of the first question is a hit: only counters change. The long path is a miss: find a frame (a pinned one is off limits), write the victim first if it is dirty, read `p`, and then finish like a hit. The thing to notice is that the only box that writes to storage lies on the *read* path: a read can cause a write, which is why a read-only query can be slow right after a write-heavy one.

**In short:** pin count says "in use now", dirty flag says "differs from storage", and write-back writes a dirty page only when its frame is needed.

## 20. Which page leaves? Least recently used

**The situation.** The pool is full, nothing is pinned, and a page has to go. Which one?

**The best choice** would be the page needed again furthest in the future. We cannot know the future, so we guess from the past: the page unused for the longest time goes. This is **LRU** (least recently used).

**Do it.** A pool of 3 frames, accesses `1 2 3 1 4 1 5 2 1 3`. After each request, the list shows the pages in the pool, the least recently used on the left (`python demo_l07.py frames`):

**LRU**, pool of 3 frames, accesses 1 2 3 1 4 1 5 2 1 3

| request | page | result | evicted | pages in the pool, least recently used first |
| --- | --- | --- | --- | --- |
| 1 | 1 | miss | - | 1 |
| 2 | 2 | miss | - | 1  2 |
| 3 | 3 | miss | - | 1  2  3 |
| 4 | 1 | hit | - | 2  3  1 |
| 5 | 4 | miss | 2 | 3  1  4 |
| 6 | 1 | hit | - | 3  4  1 |
| 7 | 5 | miss | 3 | 4  1  5 |
| 8 | 2 | miss | 4 | 1  5  2 |
| 9 | 1 | hit | - | 5  2  1 |
| 10 | 3 | miss | 5 | 2  1  3 |


**What happened?** Request 4 hits page 1, which moves to the right (most recent). Request 5 needs a frame for page 4 and evicts the leftmost page, 2. Request 6 hits page 1 again. Request 7 evicts 3, request 8 evicts 4, request 9 hits 1, request 10 evicts 5. Three hits (requests 4, 6, 9) and seven misses.

## 21. A cheaper guess: the clock

**The situation.** LRU has to reorder a list at every single hit, and a hit is the most frequent event of all. Can we approximate LRU without reordering?

**The idea.** Give every frame one **reference bit**. Set it to 1 when the page is loaded and at every hit. A **hand** moves over the frames in a circle. To find a victim, look at the frame the hand points to: if its bit is 1, set it to 0 (the frame gets a second chance) and move on; if the bit is 0, this is the victim. After a load the hand points at the next frame. This is the **clock** algorithm.

**Do it.** The same requests. Each frame shows `page:bit`; the last column says where the hand points afterwards:

**Clock**, pool of 3 frames (frame 0, 1, 2), the same accesses; each frame shows page:reference bit

| request | page | result | evicted | frame 0, frame 1, frame 2 | hand points to frame |
| --- | --- | --- | --- | --- | --- |
| 1 | 1 | miss | - | 1:1  -:0  -:0 | 1 |
| 2 | 2 | miss | - | 1:1  2:1  -:0 | 2 |
| 3 | 3 | miss | - | 1:1  2:1  3:1 | 0 |
| 4 | 1 | hit | - | 1:1  2:1  3:1 | 0 |
| 5 | 4 | miss | 1 | 4:1  2:0  3:0 | 1 |
| 6 | 1 | miss | 2 | 4:1  1:1  3:0 | 2 |
| 7 | 5 | miss | 3 | 4:1  1:1  5:1 | 0 |
| 8 | 2 | miss | 4 | 2:1  1:0  5:0 | 1 |
| 9 | 1 | hit | - | 2:1  1:1  5:0 | 1 |
| 10 | 3 | miss | 5 | 2:1  1:0  3:1 | 0 |

**Follow request 5** (page 4). The hand points at frame 0, bit 1: set it to 0 and move on; frame 1: 1 → 0; frame 2: 1 → 0; back at frame 0, bit 0: page 1 is the victim. Page 4 enters with bit 1, and the bits are `4:1 2:0 3:0`.

**What happened at request 6?** LRU still had page 1 (used at request 4); clock threw it out at request 5, because the sweep had cleared *all* bits and the hand stood at page 1. So request 6 is a hit for LRU and a miss for clock: over the ten requests LRU gets 3 hits and clock 2.

**Is clock worse?** Not in general: it only *approximates* LRU, the hand can favour either side, and it costs one bit per frame instead of a reordered list at every hit. PostgreSQL uses a clock (section 23).

🔬 **Section Challenge — replacement policies**

**Challenge 3 (Trace):** A pool of 3 frames, accesses `A B C A D A B E`, LRU. Which accesses miss? What would a pool of 4 frames give?

<details><summary>Answer</summary>

3 frames: A, B, C miss; A hits; D misses and evicts B; A hits; B misses and evicts C; E misses and evicts D. Misses: A, B, C, D, B, E = **6** of 8. 4 frames: A, B, C miss; A hits; D misses (no eviction); A and B hit; E misses and evicts C (the least recently used). Misses: A, B, C, D, E = **5** of 8.

</details>

## 22. The loop that is one page too long: sequential flooding

**The situation.** A program reads pages 0, 1, 2, ..., 100 in order, and then starts again. The pool has 100 frames: one frame too few for the loop.

**Guess first.** LRU is a good policy for most programs. How many hits does it get on this one? Write your number.

**Do it.** Think of the moment when the pool holds pages 0–99 and page 100 is requested. LRU evicts page 0, the least recently used. The next request is page 0 again: miss; it evicts page 1, which is the next request... Every request evicts exactly the page that will be asked for next. This table is a **simulation** (a small Python program in the demo, with a pool of 100 frames), `python demo_l07.py lru`:

| Access pattern | Accesses | LRU hits | Clock hits | MRU hits |
| --- | --- | --- | --- | --- |
| A: 80 hot pages in random order | 5,000 | 4,920 | 4,920 | 4,920 |
| B: loop over **101** pages, 20 rounds | 2,020 | **0** | **0** | 1,900 |
| C: loop over 100 pages, 20 rounds | 2,000 | 1,900 | 1,900 | 1,900 |
| D: hot set of 80 pages, then one scan of 300 pages, then the hot set again | 4,300 | 3,840 | 3,840 | 3,920 |

(MRU, "most recently used", evicts the newest page: a policy nobody uses for general work.)

**What happened?** In rows A and C the working set fits, so nothing useful is evicted. In row B the loop is one page too long, and LRU and clock get *no hits at all*. Row D is the realistic case: a hot set, one big scan whose pages are used once, then the hot set again.

**Look at row D more closely.**

| After the scan | Hits on the 2,000 accesses of the hot set |
| --- | --- |
| LRU, clock | 1,920 (80 misses: the scan pushed the whole hot set out) |
| LRU, but the scan uses a **private ring of 8 frames** | **2,000** |

**The name and the cure.** A scan that flushes the useful pages out of the pool is **sequential flooding**. The cure is to give the scan a small ring of frames of its own: its pages never enter the main pool, so the hot pages stay.

## 23. What PostgreSQL does: usage counts and a ring of 32

**The situation.** Does a real database do this? Run the experiment on PostgreSQL (`python demo_l07.py ring`). The server is restarted first so that the pool is empty; the pool has 16,384 buffers.

**The rule.** PostgreSQL's pool is a clock sweep over a **usage count** that every use raises (up to 5) and every pass of the hand lowers. A sequential scan of a table larger than a quarter of the pool does not use the pool freely but a **ring of 32 buffers** (256 kB).

**Do it.** Two tables: `small` with 770 pages (fits), `big` with 10,770 pages (84 MB, larger than a quarter of the pool).

| Step | `Buffers:` in the plan | Pages of that table in the pool afterwards |
| --- | --- | --- |
| Scan `small`, first time | read 770 | 770 |
| Scan `small`, second time | hit 770 | 770 |
| Scan `big`, first time | read 10,770 | **32** |
| Scan `big`, second time | hit 32, read 10,738 | 32 |
| Scan `small` again | hit 770 | 770 |

**What happened?** The scan of `small` leaves all its pages in the pool, so the second scan reads nothing. The scan of `big` goes through a ring: only 32 of its pages remain, the second scan gets just 32 hits, and the important thing: `small` was **not** pushed out.

**An index query is treated differently.** A query that fetches 365 pages of `big` through an index uses ordinary buffers: afterwards 437 buffers of `big` are in the pool (the 32 of the ring plus those pages). The usage counts after this experiment: the pages of `small`, scanned three times, have count 3; the pages of `big` have count 1.

## 24. Why not use the operating system's cache?

**The situation.** The operating system already keeps recently read file pages in memory (B3-OS L09). Why does a database build its own pool on top?

**Reason 1: the write-ahead rule.** Before a changed page may be written to storage, the log record that describes the change must already be on storage; otherwise a crash could leave a half-done change and no record of how to undo it (L13 tells the full story). The buffer manager can obey this rule because it owns the frames. Every page remembers the log position (LSN) of its last change, and before the manager writes the page, it makes sure the log has been written at least that far. An operating system that writes dirty file pages whenever it likes does not know the rule exists.

**Do it.** `python demo_l07.py walrule` updates one row and looks at its page in the pool:

| Moment | Page is dirty? | Page LSN | Log written up to |
| --- | --- | --- | --- |
| After a `CHECKPOINT` | no | old value | — |
| After the `UPDATE` (committed) | **yes** | moved forward (`t`) | at least the page's LSN (`t`) |
| After the next `CHECKPOINT` | no | unchanged | — |

**What happened?** The update made the page dirty and moved its LSN, and the log up to that LSN was already on storage, so the page may be written at any moment without breaking the rule. A checkpoint writes dirty pages and makes them clean again.

**Reason 2: control over eviction.** The database knows the access pattern: this is a scan, that is a lookup in the top of an index. It can ring-fence the scan (section 23), keep important pages and write pages in the order that the log needs; the operating system applies one policy to everyone.

## 25. The price: the same page twice

A page read through the pool may also sit in the operating system's cache, so 8 kB can occupy memory twice: **double caching**. PostgreSQL accepts it: it sets `shared_buffers` to a fraction of memory and tells its planner about the other cache with `effective_cache_size`; InnoDB and Oracle can bypass the operating system's cache with direct I/O. The pool is visible from SQL (`pg_buffercache`), the operating system's cache is not, so the size of the effect is **not verified here** (B3-OS L09 has the tools).

## 26. What goes wrong in practice

| What you notice | What is behind it | How to find it | What to do |
| --- | --- | --- | --- |
| A table is much bigger than its data | Padding from badly ordered columns, or dead rows that were not reused yet | `pg_relation_size`; `pgstattuple` (`free_percent`) | Widest columns first; vacuum regularly |
| The file stays big after a large `DELETE` | `VACUUM` reuses space but cuts off only empty pages at the end | Page count unchanged after `VACUUM` | `VACUUM FULL` in a maintenance window; delete by partition |
| `SELECT *` is slow on a table with documents | The big values live in the TOAST table | `BUFFERS` far above the pages of the main table | Select only the columns you need |

## 27. The lecture on one page

- **The unit.** Storage delivers whole pages; the cost of a query is the number of different pages it touches.
- **The page.** Header, slot array from the front, rows from the back, a gap between them. The address of a row is *(page, slot)*, and rows move inside the page without changing it. A page compacts itself when free bytes are scattered.
- **The row.** 24 bytes of header, an optional null bitmap, columns with padding, rounded to 8 bytes, plus a 4-byte slot. Column order changed 72 bytes to 51. Big values go to a TOAST table.
- **Changes.** A delete stamps the row; `VACUUM` makes the space reusable and cuts only empty pages at the end of the file; an update writes a new version, and a HOT update leaves the indexes alone.
- **The pool.** A hash table, pin counts, dirty flags, and a rule for who leaves. Write-back writes a dirty page only when its frame is needed. LRU and clock fail on a loop one page too long; PostgreSQL gives big scans a ring of 32 buffers. The database keeps its own pool for the write-ahead rule and eviction control, at the price of double caching.

**Can you explain it?** Close the page and tell somebody, or the wall: why does the address of a row name a slot and not a byte position? What does a `DELETE` do to a page, and why is the file as big as before? Why can two tables with the same columns have different sizes? A program reads 101 pages in a loop with a 100-page pool: how many hits, and what would help? What does a pin count protect against, and a dirty flag? If you get stuck on one, go back to that section.

**Next:** [L08 — Indexes: B+ trees, hash indexes and when they are used](L08_Indexes_B_Plus_Trees_And_Their_Use.md) builds the structure that finds a row without scanning the heap. **Lab:** [Lab 4](../labs/LAB4_Pages_And_Buffer_Manager.md) implements a slotted page and a buffer pool. **Exercises:** [Sheet 3](../exercises/SHEET3_Storage_And_Indexes.md). Related: [08_SQL/21_Database_Internals, Part 5](../../../../08_SQL/21_Database_Internals.md#part-5-buffer-pool--memory-management) restates the pool in interview form; [B3-OS L09](../../../S04/CSE401_Operating_Systems/lectures/L09_Files_Descriptors_The_VFS_And_The_Page_Cache.md) covers the page cache below the database.

## Common misconceptions

A dirty page has changed in memory since its durable copy. Pinning is separate. It keeps a frame available while an operation uses it.

## Key terms

A slot lets a row move within a page without changing its slot address. A frame is the memory location for a cached page.

## Self-test

Predict the result before opening the answers.

1. Why does a page have a slot directory?
2. What does vacuum make reusable in a heap, when visibility permits?
3. Can a pinned frame be selected as an eviction victim?
4. What must be durable first when flushing a changed page under write-ahead logging?
5. With two initially empty LRU frames, what happens for A, B, A, C?
6. Why can a hot page be displaced by a scan under naive LRU?

<details><summary>Worked answers</summary>

1. A slot can point to the row's new offset after compaction.
2. Space belonging to dead versions.
3. No. Its current users still need it.
4. The log through the page's change position.
5. Three misses. The third request is a hit and makes A recent, so C evicts B.
6. The scan touches many new pages. Each becomes more recent than the hot page.

</details>

## Reading

- DSC Ch 12 *Physical Storage Systems*; Ch 13 *Data Storage Structures*
- PG Ch 65 *Database Physical Storage*
