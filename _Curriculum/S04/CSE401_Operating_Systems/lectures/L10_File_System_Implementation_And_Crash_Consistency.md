> **Navigation**: [← B3-OS syllabus](../README.md) · Week 10 · Previous: [L09](L09_Files_Descriptors_The_VFS_And_The_Page_Cache.md) · Next: [L11 I/O devices and storage](L11_IO_Devices_Interrupts_And_Storage.md) · Lab: [Lab 6](../labs/LAB6_Files_Durability_And_Storage.md) · Exercises: [Sheet 5](../exercises/SHEET5_Files_Storage_And_IO.md)

# L10 — File-System Implementation and Crash Consistency

| | |
| --- | --- |
| **Learning outcomes** | After this lecture you can (1) draw the on-disk layout (superblock, bitmaps, inode table, data blocks) and say which structure each system call changes; (2) compute the largest file a pointer scheme can address and the I/Os needed to open a path; (3) enumerate which partial writes of an append leave which inconsistency; (4) explain why `fsck` cannot fix every case and does not scale; (5) explain journaling (transaction order, recovery) and compare data, ordered and writeback modes; (6) describe how copy-on-write avoids the problem; (7) write the application-level safe-update recipe and justify each step by the crash it prevents. |
| **Prerequisites** | L09 (inodes, descriptors, the page cache, `fsync`); B2-ADS (bitmaps, trees) |
| **Reading** | OSTEP Ch 40 *File System Implementation* and Ch 42 *FSCK and Journaling*; kernel-level companion: [I02 sections 3.2, 3.6, 3.9 and 7.1–7.3](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#part-3-the-mechanism-at-kernel-level) |
| **Why this matters** | A power cut in the middle of one append can leave the disk in 8 possible states, and 5 of them are broken (section 3). In the scan model, reading a 10 TB volume's inode tables takes about nine minutes at 150 MB/s. A 128 MiB sequential log read takes about one second at that rate (sections 3 and 4). And the obvious code for replacing a config file gave 4,663 torn or empty reads in about 4,800, against none for the four-step recipe in one recorded run (section 6). This lecture shows what a file system must write, which partial writes are dangerous, and why the recipe has its order. |
| **Time and route** | 2 hours lecture, 3 hours reading. Core path: sections 1, 3, 4 and 6. Deep dive: sections 2 and 5. Practice: seven challenges, the self-test, then [Lab 6](../labs/LAB6_Files_Durability_And_Storage.md). |
| **Verified on** | Every output below was produced on WSL2 Ubuntu 24.04 (kernel 6.6.87), Python 3.12.3, e2fsprogs for `mke2fs`, `dumpe2fs`, `debugfs` and `filefrag`; the root file system is ext4 mounted `data=ordered`. The scripts are in [`../labs/lab6/`](../labs/lab6/). Crash behaviour itself (power loss, a failing device) is **not verified here**: the crash results come from models whose assumptions are stated, and the real layouts come from an ext4 image in a regular file. |

L09 treated the file system as something the kernel offers. This lecture opens it. Part of the ground is already covered, with measured output, in the kernel chapter [I02](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md): the real ext4 structures ([3.1](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#31-names-and-inodes--stat-hard-links-directories)), extents and delayed allocation ([3.2](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#32-from-an-inode-to-bytes--extents-sparse-files-and-delayed-allocation)), the journal's place in the write path ([3.6](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#36-the-write-path-writeback-and-fsync)), inode exhaustion ([7.1](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#71-full-disk-with-space-free-inode-exhaustion)), the `fsync` pitfalls ([7.2](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#72-fsync-surprises--the-list)) and the crash-safe update traced with real system calls ([7.3](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#73-the-crash-safe-update-traced)). What I02 does not have is the *derivation*: why the layout looks like this, exactly which writes can be lost and what each loss leaves behind, and why the recipe has the steps in its order. That is what is new here.

---

## Before you start

- **Inodes, link counts and `rename` (L09).** A name is a directory entry; the inode is the file; `rename` replaces a name in one step.
- **`fsync` and the page cache (L09).** `write` only dirties a cached page; `fsync` waits until the device has the data. After a crash, what was only in RAM is gone.
- **Blocks.** The device reads and writes whole blocks of fixed size (4 KiB here), each with a number.
- **Subsets.** A set of n independent writes has 2^n subsets, and a crash can leave any one of them on disk.

## The big picture

```mermaid
flowchart LR
    A["Blocks: superblock, bitmaps, inode table, data"] --> B["Allocation decides fragmentation"]
    A --> C["One append changes 3 structures: a crash leaves 8 states, 5 bad"]
    C --> D["Ordering the writes or fsck: not enough"]
    D --> E["Journal: log the change, commit, then update in place"]
    C --> F["Copy-on-write: switch one pointer"]
    E --> G["Your program needs its own recipe: temp file, fsync, rename, fsync directory"]
```

**How to read this diagram.** Start at the left box, the layout (section 1). The second box is section 2. The middle boxes are the crash problem and its repairs (sections 3 to 5), and the last box is section 6.

**Three questions lead through the lecture.** What does a file system write to disk for one append? Which of the half-finished states is dangerous, and why? Why does the safe update have its steps in that order?

**The whole lecture in a few sentences.** A file system keeps free-space bitmaps, an inode table and data blocks, and one operation changes several of them. A crash can leave any subset, and some subsets are broken in ways a scan cannot see. A journal logs the change before making it, so recovery looks only at the log. A program that replaces a file must add the same discipline itself: write a temporary file, flush it, rename it, flush the directory.

---

## 1. From a disk of blocks to a file system

A disk offers numbered blocks and nothing else (L11 shows why). To build files, directories and free-space tracking on it, you must decide **what to write where**. Work from what must be remembered:

| Need | Structure | Why this form |
| --- | --- | --- |
| What kind of file system is this, how big, where is everything? | **Superblock** (block 0 area) | read first, at mount time |
| Which blocks are free? | **Data bitmap**, one bit per block | finding a free block is a bit scan; freeing one clears a bit |
| Which inodes are free? | **Inode bitmap**, one bit per inode | same, for the inode table |
| What are the facts about each file, and where are its blocks? | **Inode table**: a fixed array of fixed-size inodes | inode number *n* is at a computable address: no search |
| The bytes themselves | **Data blocks**, and a directory is a data block holding (name, inode number) pairs | the rest of the disk |

Because the inode table is an array, **ext4 decides the number of inodes when the file system is made** (XFS and Btrfs allocate inodes as needed); in ext4 that is the cause of "disk full with space free" (I02 [7.1](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#71-full-disk-with-space-free-inode-exhaustion)). Look at a real one. [`ext4_layout.sh`](../labs/lab6/ext4_layout.sh) builds a 16 MiB ext4 image *in a regular file* (no root, nothing mounted) and reads it back:

```text
== superblock: the file system's own description
Filesystem features:      has_journal ext_attr resize_inode dir_index filetype extent 64bit flex_bg sparse_super large_file huge_file dir_nlink extra_isize metadata_csum
Inode count:              4096
Block count:              4096
Block size:               4096
Blocks per group:         32768
Inodes per group:         4096
Inode size:	          256
Journal inode:            8
== group 0: where each structure starts (block numbers)
Group 0: (Blocks 0-4095) csum 0x34d2
Primary superblock at 0, Group descriptors at 1-1
Block bitmap at 3 (+3), csum 0x5fc7cf7a
Inode bitmap at 19 (+19), csum 0x96e1ebd7
Inode table at 35-290 (+35)
2797 free blocks, 4081 free inodes, 4 directories, 4081 unused inodes
```

Every row of the table above is here. The **superblock** at block 0 describes the whole file system (4,096 blocks, 4,096 inodes, 256 bytes each). The block bitmap is at block 3, the inode bitmap at block 19 and the inode table spans blocks 35 to 290: 4,096 inodes × 256 bytes = 1 MiB = 256 blocks. After the tables come the data blocks. Real ext4 divides a large disk into **block groups**, each with its own bitmaps and inode table (and, in some groups, a backup superblock), so that a file's inode, bitmap bits and data can sit close together (less head movement on a hard disk); this image is one group. Two details are ext4's own: the **journal** is a file kept in a reserved inode (8), and new files map blocks with **extents** (a start block and a length), not pointer lists. The root directory is inode 2, and it is a file whose blocks hold names:

```text
== the root directory is a file: inode 2 and its entries (name -> inode number)
2   40755 (2)      0      0    4096 30-Nov-2026 01:02 .
2   40755 (2)      0      0    4096 30-Nov-2026 01:02 ..
11   40700 (2)      0      0   16384 30-Nov-2026 01:02 lost+found
12   40755 (2)   1000   1000    4096 30-Nov-2026 01:02 data
15   40755 (2)   1000   1000    4096 30-Nov-2026 01:02 etc
```

The first number on each line is the inode number: `.` and `..` of the root both point to inode 2 (the root is its own parent). `data` is inode 12 and `etc` inode 15. A hard link needs no new structure: the script's last step (`ncheck`, not shown) printed `/etc/motd` and `/data/motd.link` both as inode 14.

```mermaid
flowchart LR
    SB["superblock<br>sizes, counts, where things are"] --- DB["data bitmap<br>one bit per block"]
    DB --- IB["inode bitmap<br>one bit per inode"]
    IB --- IT["inode table<br>array of inodes: size, owner, block pointers"]
    IT --- DATA["data blocks<br>file contents and directory entries"]
    IT -. "inode n is at table start + n x inode size" .-> DATA
```

**How to read this diagram.** The boxes are regions of the disk in address order. Three of them are *metadata* (bitmaps and the inode table, plus the superblock) and one holds data. The dotted arrow is the one computed address: given an inode number, the file system calculates where the inode is and reads it, then follows the pointers in it to the data. The thing to notice is that **a single logical file operation will have to change several of these regions at once**, and Section 3 is about what happens when it is interrupted.

**How an inode finds its data.** The classic scheme (ext2, ext3, and the Unix file system before them) puts 12 direct block pointers in the inode, then one pointer to a block of pointers (single indirect), one to a block of pointers to blocks of pointers (double), and one more level (triple): small files are cheap, large files are reachable. Compute what it can address with [`inode_math.py`](../labs/lab6/inode_math.py) (4 KiB blocks, 4-byte pointers, so 1,024 pointers per indirect block; the output is abridged here, the script also prints a 48 KiB row and a third table on how many pointer blocks a read at a given offset must visit):

```text
range                 data blocks    bytes reachable  cumulative max file
direct                         12             49,152             0.000 GiB
single indirect             1,024          4,194,304             0.004 GiB
double indirect         1,048,576      4,294,967,296             4.004 GiB
triple indirect     1,073,741,824  4,398,046,511,104          4100.004 GiB

 file size  data blocks  pointer blocks  overhead   (an ext4 extent maps up to 128 MiB)
     4,096            1               0     0.00%   extents >= 1
 4,194,304        1,024               1     0.10%   extents >= 1
1,073,741,824      262,144             257     0.10%   extents >= 8
107,374,182,400   26,214,400          25,626     0.10%   extents >= 800

```

The scheme is skewed toward small files and still reaches 4 TiB by pointer arithmetic (real ext2 and ext3 on 4 KiB blocks stop at 2 TiB for other reasons). The overhead is about 0.1% (one pointer block per 1,024 data blocks), but a read deep in a big file may need *three extra block reads before the data block*. A 1 GiB file needs 257 pointer blocks; the same file in ext4 is described by **extents** (start block, length) and needs at least 8 extents, each up to 128 MiB: the inode holds four, and one extra tree block holds the rest, against 257 pointer blocks ([I02 3.2](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#32-from-an-inode-to-bytes--extents-sparse-files-and-delayed-allocation) shows `debugfs` printing a real extent).

**What does `open("/foo/bar")` cost?** Without a cache, every step is a disk read: the root inode (its location is known from the superblock), the root directory's data block to find `foo`, `foo`'s inode, `foo`'s directory block to find `bar`, then `bar`'s inode: **five reads** for two path components, and two more for each extra directory level. Only then does `read` fetch the first data block. This is why the VFS keeps a cache of directory entries and inodes ([I02 3.4](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#34-the-vfs--one-read-many-file-systems)): path lookup would otherwise dominate.

---

## 2. Allocation and fragmentation

When a file grows, the file system picks a free block from the bitmap. Which one? The choice decides how many separate pieces ("extents") a file ends up in, and on a spinning disk each piece boundary costs a seek (L11). [`alloc_demo.py`](../labs/lab6/alloc_demo.py) is a toy allocator in which two files grow alternately, one block per write:

```text
eager (first free block, per write):
  file A: blocks [0, 2, 4, 6, 8, 10, 12, 14]  -> 8 extent(s)
  file B: blocks [1, 3, 5, 7, 9, 11, 13, 15]  -> 8 extent(s)
delayed (contiguous run at flush):
  file A: blocks [0, 1, 2, 3, 4, 5, 6, 7]  -> 1 extent(s)
  file B: blocks [8, 9, 10, 11, 12, 13, 14, 15]  -> 1 extent(s)

cost of reading file A sequentially, counting head movements between non-adjacent blocks:
  eager    7 seek(s)
  delayed  0 seek(s)
```

Taking "the first free block" at each `write` interleaves the two files perfectly, and each is shattered into one extent per block. The remedy used by ext4 is **delayed allocation**: `write` only reserves space and dirties a cached page (L09), and the real blocks are chosen when the data are flushed, when the file system knows that eight blocks are coming and can take a contiguous run. Does the real file system behave like this? [`frag_real.py`](../labs/lab6/frag_real.py) runs the experiment on this machine's ext4 root, counting extents with `filefrag`:

```text
append 4 KiB to A, then to B, 64 times, fsync after every write:
    A has 18 extent(s), B has 18 extent(s) (256 KiB each)
the same writes, one fsync at the end (delayed allocation):
    A has 1 extent(s), B has 1 extent(s) (256 KiB each)
```

Forcing every write to disk (`fsync`) removes the file system's chance to wait, and each file ends in 17 to 18 pieces (another run gave 18 and 17); letting it wait gives one extent each. The toy exaggerates (8 extents for 8 blocks) because real ext4 also tries to place a file's new block near its previous one, but the direction is the same and the mechanism is the one you derived. Other remedies: **preallocation** (`fallocate`, reserving a run up front), allocating in **block groups** near the directory, and, on disks that suffer from it, **defragmentation**. Fragmentation matters less on SSDs (no seek) but still multiplies the number of requests (L11).

---

## 3. The crash-consistency problem

Now the central difficulty. Append one block to a file. The file system must change **three** structures: the data bitmap (mark a block allocated), the inode (record the new pointer and the new size), and the data block (the bytes). The cache holds all three as dirty pages, and the device can persist them **in any order**, or only some of them if the power fails. [`crash_model.py`](../labs/lab6/crash_model.py) models this: 8-byte blocks, a one-block file in block 4, an append into block 5, which previously belonged to a deleted file and still contains `OLDSECRT`. For every subset of the three writes that reached the disk, a small checker (a toy `fsck`, the repair program described below) classifies the result. **Predict before you read on.** Of the eight subsets, how many leave a file you could trust?

```text
=== 1. no journal: the three writes may reach the disk in any combination (2^3 = 8 crash states)
  written: (nothing)          -> old file (append lost)
  written: bitmap             -> LEAK: block marked used, no inode owns it
  written: inode              -> DANGLING: inode points at a block the bitmap says is free
  written: data               -> old file (append lost)
  written: bitmap+inode       -> GARBAGE: file reads stale bytes b'OLDSECRT'
  written: bitmap+data        -> LEAK: block marked used, no inode owns it
  written: inode+data         -> DANGLING: inode points at a block the bitmap says is free
  written: bitmap+inode+data  -> new file (append complete)
  summary: {'old file': 2, 'LEAK': 2, 'DANGLING': 2, 'GARBAGE': 1, 'new file': 1}
```

Only 3 of the 8 outcomes are acceptable: nothing written, data only (the append is lost, and the block is still free), and everything written. The other five are not acceptable (a LEAK wastes space but loses no data; the others damage the file):

| Outcome | What is on disk | Why it hurts | Can `fsck` repair it? |
| --- | --- | --- | --- |
| **LEAK** | bitmap says "used", no inode owns the block | space lost until repaired | Yes: compare all inodes with the bitmap, free the orphan |
| **DANGLING** | inode points at a block the bitmap calls free | the block can be given to a second file: two files share one block | The structure, yes: set the bit, or clear the pointer (if the data had not arrived, the file then reads stale bytes) |
| **GARBAGE** | bitmap and inode agree, the block holds stale bytes | structure consistent, **content wrong**, and the bytes belong to a deleted file (a security leak) | **No**: `fsck` checks structure, not meaning |

The first two are *metadata inconsistencies*; the third is the dangerous one, because nothing looks wrong. The rest of this section tries two ways of avoiding or repairing these states; Section 4 changes the problem.

**Fix attempt 1: order the writes.** If the file system issues the writes one at a time and waits for each, a crash can only happen between two of them. Try every order and look at the state after each prefix (the same script, part 6):

```text
  order data then bitmap then inode  after 1, 2, 3 writes: ['old file', 'LEAK', 'new file']
  order data then inode then bitmap  after 1, 2, 3 writes: ['old file', 'DANGLING', 'new file']
  order bitmap then inode then data  after 1, 2, 3 writes: ['LEAK', 'GARBAGE', 'new file']
  order inode then bitmap then data  after 1, 2, 3 writes: ['DANGLING', 'GARBAGE', 'new file']
  data first, then the bitmap, then the inode never shows DANGLING or GARBAGE: only a LEAK, which wastes a block but loses no data and which fsck can repair.
```

One order is safe up to a repairable leak: **data first, then the allocation record, then the thing that makes the data reachable (the inode)**. This is the dependency tracked by the toy soft-updates example. In ext4 ordered mode, file data covered by that mode are written before the associated metadata commit. The journal groups the metadata changes into a transaction. Waiting after every individual write is one way to impose the toy model’s order and costs batching opportunities. The toy no-journal model still needs a scan to find leaks after a crash. [Linux ext4 journal documentation](https://docs.kernel.org/filesystems/ext4/journal.html)

**Fix attempt 2: `fsck`.** Run a program after a crash that scans the whole file system and repairs what it finds: check that each inode's blocks are marked used, that no block belongs to two inodes, that link counts match the number of directory entries, and so on. It works, with two limits shown above (GARBAGE is invisible to it) and one of scale. It must read every **used** inode (ext4 marks unused parts of the inode table and skips them) and every directory, so the time grows with what the file system stores, not with the amount of damage ([`crash_model.py` part 4](../labs/lab6/crash_model.py); arithmetic using the Ubuntu e2fsprogs defaults. Below 4 TiB the ext4 profile uses one 256-byte inode per 16 KiB. From 4 TiB through just below 16 TiB the `big` profile uses 32 KiB per inode. [mke2fs(8)](https://www.man7.org/linux/man-pages/man8/mke2fs.8.html)):

```text
   1 TB:     61 M inodes, inode tables   15.6 GB; reading JUST those at  150 MB/s takes    104 s =   1.7 min   (replaying 128 MiB of log: 0.9 s)
  10 TB:    305 M inodes, inode tables   78.1 GB; reading JUST those at  150 MB/s takes    521 s =   8.7 min   (replaying 128 MiB of log: 0.9 s)
  10 TB:    305 M inodes, inode tables   78.1 GB; reading JUST those at 1000 MB/s takes     78 s =   1.3 min   (replaying 128 MiB of log: 0.1 s)
```

This estimate assumes all inode-table bytes are read at the stated rate. An actual check can skip unused inode-table areas and must also examine other metadata. The table is a transfer-cost model. Reading 128 MiB of log measures transfer time only. Replay also writes blocks to their final locations. The comparison shows why scanning all allocated structures can take much longer than recovering a bounded amount of recent work.

---

🔬 **Section Challenge — Layout and partial writes**

**Challenge 1 (Calculation):** A file system uses 8 KiB blocks, 4-byte pointers, 12 direct pointers and one single-indirect pointer, and nothing else. What is the largest file, and how many pointer blocks does a file of exactly that size use?

<details><summary>Answer</summary>

A pointer block holds 8,192 / 4 = 2,048 pointers, so the file can have 12 + 2,048 = 2,060 data blocks: 2,060 × 8,192 = **16,875,520 bytes** (about 16.1 MiB). It uses **1** pointer block. (Checked by running the same arithmetic as `inode_math.py` with an 8 KiB block.) Adding a double-indirect level raises the limit to about 32 GiB, which is the jump that made the third level in the classic design unnecessary for most users.

</details>

**Challenge 2 (Calculation):** An operation updates four structures (say, creating a file: inode bitmap, inode, directory block, directory inode). How many crash states exist if the device may persist any subset, and how many of them can an ordered scheme with one safe order reach?

<details><summary>Answer</summary>

2⁴ = **16** states if any subset may persist. If the writes are issued in one fixed order with a wait between them, only the **5 prefixes** (none, first, first two, first three, all four) are reachable. The difference between 16 and 5 is the benefit of ordering; whether those 5 are all acceptable depends on choosing the right order, as in the append example.

</details>

**Challenge 3 (Debug):** A file system's author writes the inode first "because it is the most important", then the bitmap, then the data. After a crash a user finds a file whose end contains another user's old password file. Explain the mechanism and name the line in the table.

<details><summary>Answer</summary>

Order inode, bitmap, data leaves the state `inode+bitmap` after two writes: **GARBAGE** (script part 6, order "inode then bitmap then data"). The inode and the bitmap agree that the new block belongs to the file, but the data write had not happened, so the block still holds whatever its previous owner left. A reader sees structurally valid, silently wrong content, and `fsck` cannot detect it. The cure is to write the data **before** the pointer that makes it reachable.

</details>

---

## 4. Journaling: write the intention first

The idea (from databases) is a **write-ahead log**. Before changing the structures in place, write a description of the whole change to a separate area, the **journal**, and write a **commit record** after it. Only after the commit is on disk are the real structures updated (**checkpointing**). Recovery after a crash reads the journal: a transaction that has a commit record is **replayed** (it may or may not have reached the real locations; replaying is **idempotent**: doing it twice gives the same result as once, because the log holds whole new block contents); one without a commit record is **ignored**. The in-flight operation is therefore all or nothing, and recovery reads only the journal (128 MiB in the model's arithmetic above, a fraction of a second) instead of the disk.

```mermaid
sequenceDiagram
    participant FS as file system
    participant J as journal (a file, inode 8)
    participant H as home locations (bitmap, inode, data)
    FS->>J: 1. write TxBegin and the new bitmap and inode blocks
    Note over FS,J: wait until these are durable
    FS->>J: 2. write the commit record TxEnd
    Note over FS,J: the transaction is now committed, so a crash after this point replays it
    FS->>H: 3. checkpoint: write the bitmap and inode blocks in place
    FS->>J: 4. later: free the journal space
```

**How to read this diagram.** Time runs downward; the two notes are the points where the file system *waits* for the device before continuing. Step 1 puts the intended changes in the log; step 2 commits; only then does step 3 touch the real structures. The thing to notice is that **each step starts only after the previous one is durable**: that ordering is the entire protocol. A crash before step 2 completes leaves no commit record and the transaction is discarded; a crash after it leaves a complete log record to replay, whatever state the home locations are in.

The model checks this by crashing at every point, then running recovery, then classifying the result (script part 2). Each count below is the number of distinct on-disk states that a crash at some point can leave; the modes have different numbers of writes, so compare the classes, not the totals. The three modes differ in **what goes through the journal**, and in what is allowed to race it:

```text
=== 2. journaling: crash at every point, then recovery replays committed transactions
  metadata journal, data written whenever (writeback mode)
      24 distinct crash states -> {'old file': 16, 'GARBAGE': 4, 'new file': 4}
  metadata journal, data first (ordered mode)
      13 distinct crash states -> {'old file': 9, 'new file': 4}
  data journal (data goes through the journal too)
      24 distinct crash states -> {'old file': 16, 'new file': 8}
```

| Mode | What is journaled | Rule | Crash outcomes in the model | Cost |
| --- | --- | --- | --- | --- |
| **Writeback** (ext4 `data=writeback`) | metadata only | no ordering between data and the journal | 4 of 24 states show **GARBAGE** (the commit record was written and the data block had not been; recovery replays the metadata onto an unwritten block) | cheapest; stale data can appear in files |
| **Ordered** (ext4 `data=ordered`, the default; this machine's root is mounted so) | metadata only | **data is written before the metadata transaction commits** | never inconsistent, never garbage for newly allocated blocks; the append is either lost or complete | one extra wait; data written once |
| **Data journaling** (`data=journal`) | metadata **and** data | everything goes through the log | never inconsistent; a block's content is logged with its metadata, so a replayed block is whole (a multi-block `write` is still not atomic; this mode disables delayed allocation and O_DIRECT, and the current kernel documentation marks it deprecated) | every data block is written **twice** (log, then home) |

Ordered mode applies exactly the lesson of Section 3 ("data first, then the structure that points to it") but only to the *metadata transaction*, so recovery needs no scan. Its guarantee is narrow and worth stating: after a crash the file system is **consistent** and no file shows another file's stale bytes, but the last data you wrote may be **lost**. It also does not make a data write atomic: an overwrite of blocks that already exist can be torn by a crash, because ordered mode only puts the data before the metadata commit. Journaling protects the file system's structure, not your application's expectations; that is the job of Section 6.

(The model assumes the log and commit record are separately flushed. Real ext4 can put a checksum in the commit block and so avoid one wait (the `journal_async_commit` option); the principle is unchanged. The crash models are not a measurement of any real crash: **power-loss behaviour is not verified here**.)

---

🔬 **Section Challenge — Journals**

**Challenge 4 (Reasoning):** In the ordered journal, a crash happens after the data block was written but before the transaction's commit record. What does recovery produce, and what was lost?

<details><summary>Answer</summary>

No commit record, so the transaction is **ignored**: the file system returns to the old file (`old file (append lost)`). The new data block is on disk but unreferenced (its bitmap bit never changed); it is free space with stale content, which a later allocation overwrites. What was lost is the append itself. That is the guarantee of ordered mode: consistent, no garbage, but not durable until the commit completes (and, as L09 showed, until the application asked for it with `fsync`).

</details>

**Challenge 5 (Compute):** Using the model's counts, in how many of the 24 writeback-mode crash states does the checker find GARBAGE after recovery, and which condition on the order of events produces exactly those states?

<details><summary>Answer</summary>

**4 of 24.** They are the states in which the transaction's commit record is on disk and the data write is not: recovery replays the inode and bitmap changes, so the inode points at block 5, but block 5 still holds `OLDSECRT`. Ordered mode forbids exactly this combination by writing the data first; data journaling forbids it by putting the data in the same committed transaction.

</details>

---

## 5. Copy-on-write file systems

Journaling writes the journaled blocks twice (log, then home). A different design avoids both the log and in-place updates: **never overwrite a live block**. Changing one data block writes the new block to free space, then writes a new copy of its parent (which now points to the new block), and so on up the tree to the root; finally one small pointer ("the current root") is switched to the new root. Btrfs, ZFS and APFS work this way in different forms; none of them is installed here, so their behaviour is **not verified here**. The model in `crash_model.py` (part 5) shows the idea for a tree of 64 leaves with fan-out 4:

```text
  a tree with 64 leaves and fan-out 4 has 3 levels above the leaves: changing one leaf writes 4 NEW blocks (the path to the root)
  crash after k of those writes, BEFORE the one-word 'current root' pointer is updated:
    after 0 new block(s) written: old tree, untouched (new blocks are unreferenced garbage, reclaimed later)
    after 1 new block(s) written: old tree, untouched (new blocks are unreferenced garbage, reclaimed later)
    after 2 new block(s) written: old tree, untouched (new blocks are unreferenced garbage, reclaimed later)
    after 3 new block(s) written: old tree, untouched (new blocks are unreferenced garbage, reclaimed later)
    after 4 new block(s) written: all new blocks written, pointer still old: old tree
  after the pointer update (a single aligned word): the new tree. Under the model's atomic root-update assumption, recovery can select a complete tree.
  the price: 4 block writes for a 1-block change (write amplification 4x here) and data that was contiguous is spread around.
```

In the model, the root update is atomic. A real implementation needs a recoverable commit record and must detect a torn root update. Retaining the old root also lets a snapshot share its unchanged blocks with the current tree. The costs are visible in the last line: a small change rewrites the path to the root (write amplification), contiguous data scatter over time (fragmentation, Section 2), and old blocks must be reclaimed later. A real implementation must also make the new blocks durable *before* the root pointer (it needs the same flush barrier the journal needed). L11's SSD model shows the same write-new-then-reclaim pattern inside the flash drive itself.

---

## 6. The application's side: the safe-update recipe

Everything above protects the **file system**. It says nothing about what your *application* finds after a crash. A program that wants to replace `config.json` with new content faces the same partial-write problem one level up: the new bytes, the file's size and the directory entry are separate things that become durable separately. The tempting code is `open(path, "w"); write; close`. What can a crash leave? Model the guarantees the system calls give (the script states its assumptions in its docstring: name operations persist in program order as a prefix; file data persist independently unless `fsync`ed; a name change is guaranteed durable only after `fsync` on the directory) and enumerate every crash point, for four variants ([`recipe_model.py`](../labs/lab6/recipe_model.py)):

```text
variant                            outcomes at any crash point    after it returns     atomic? durable?
A  open(target, 'w'); write        EMPTY,NEW,OLD,PARTIAL          EMPTY,NEW,OLD,PARTIAL NO      NO
B  write tmp; rename               EMPTY,NEW,OLD,PARTIAL          EMPTY,NEW,OLD,PARTIAL NO      NO
C  write tmp; fsync tmp; rename    NEW,OLD                        NEW,OLD              yes     NO
D  C, then fsync(directory)        NEW,OLD                        NEW                  yes     yes
```

Read the rows as a derivation of the recipe:

- **A, in place.** `open(..., "w")` truncates the file *first*, so the old content is destroyed before the new exists: after a crash the file may be **EMPTY** or **PARTIAL**. A concurrent reader sees the same states even without a crash. (Measured below.)
- **B, temp file and `rename` without `fsync`.** The rename is atomic for readers, so the old content survives until it happens. But the rename is a *name* operation and may reach the disk before the new file's *data* do: after the crash the name points at the new file and the file is **empty** (the classic "zero-length file after a crash"). Linux's ext4 has a heuristic that flushes data when a rename replaces an existing file, and when a file is truncated and rewritten as in variant A (the `auto_da_alloc` option; the kernel's ext4 documentation names both patterns), which hides this on ext4 by default (not tested here); other file systems and settings do not promise it, and a program must not rely on it.
- **C, add `fsync` of the temp file before the rename.** Now the data are durable *before* the name can point at them, so the only reachable states are **OLD or NEW**: atomic. But when the function returns, the rename may still be only in the journal's memory: after a crash the old file can reappear. Atomic, **not durable**.
- **D, add `fsync` on the directory.** The rename itself is made durable. Only now can the caller say "the new content is there for good".

Run [`safe_update.py trace`](../labs/lab6/safe_update.py) to see the call order. The script uses one writer in a private temporary directory. Use [the Lab 6 reference](../labs/LAB6_Files_Durability_And_Storage.md#step-8--graded-tasks-three-pieces-of-storage-code) for exclusive temporary creation, a short-write loop, and cleanup on pre-rename failure. If the directory `fsync` fails after the rename, report the error. The new name may already be visible even though its persistence is uncertain. [fsync(2)](https://man7.org/linux/man-pages/man2/fsync.2.html)

```text
open('config.json.tmp', flags=0o1101) = 3
write(fd 3, 9 bytes) = 9
fsync(fd 3)   <- config.json.tmp
close(fd 3)
rename('config.json.tmp', 'config.json')
open('lab6_b7uuk73k', flags=0o0) = 3
fsync(fd 3)   <- lab6_b7uuk73k
close(fd 3)
directory afterwards: ['config.json']
```

(The trace is produced by wrapping the `os` functions, because `strace` is not installed here; I02 [7.3](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#73-the-crash-safe-update-traced) shows the same sequence under `strace -T` with the time of each call, in which the two `fsync`s dominate at 4.3 ms and 2.2 ms against about 0.1 ms for every other call. The second `open` is the directory, `lab6_b7uuk73k`.) Why each detail matters:

| Step | What goes wrong if you skip or change it |
| --- | --- |
| Temp file in the **same directory** | `rename` across file systems fails (`EXDEV`), and a copy instead would not be atomic; the same directory also guarantees the same file system and lets the directory `fsync` cover both names |
| All bytes written, then `fsync` the **file** | without it, case B: the name can become durable before the data (an empty file) |
| `rename` over the target (not `unlink` then `rename`) | `rename` replaces atomically; with an `unlink` first there is a moment with no file at all |
| `fsync` the **directory** | without it, case C: the caller believes the update is durable, and a crash brings the old file back |
| Remove the temp file if anything fails (not in the sketch above; the Lab 6 reference adds it) | a failed `fsync` or `write` must leave the old file untouched and no debris; also do not retry a failed `fsync` (L09) |

Finally the concurrent-reader claim: **readers never see a partial file** because the name switches in one step. [`safe_update.py readers`](../labs/lab6/safe_update.py) has one process replace a 4 MiB file 40 times while another process reads it in a loop:

```text
in place (open 'wb')   reader saw old=  162 new=    4  torn or missing=4663
temp file + rename     reader saw old= 1186 new= 1039  torn or missing=0
```

With in-place writing, the reader got a torn or empty file **4,663 times** in about 4,800 reads in this recorded run (a rerun gave 2,517 in 2,711: the in-place count varies with timing, the recipe's count was 0 in both). With the recipe: **zero**, in over 2,200 reads. (This tests visibility to other processes, not crash safety; the crash states are the model above, and an actual power-loss test is **not verified here**.) The recipe has costs: two device round trips per update, the old inode is replaced (other hard links and other open descriptors keep the *old* file: L09 sections 1 and 2), and ownership and permissions of the new file must be copied from the old if they matter. For data that are too large to copy on every update, or updated in many places, the same ideas return as an **append-only log** with a checksum on each record (a journal for your own data), which is how databases do it.

```mermaid
flowchart TD
    S["old config.json is complete"] --> W["write config.json.tmp (any crash here: old file intact, a stray temp file)"]
    W --> F["fsync tmp (the data are durable)"]
    F --> R["rename tmp over config.json (readers: old or new, never a mix)"]
    R --> D["fsync directory (the rename is durable)"]
    D --> N["new config.json is complete and durable"]
    W -. "crash" .-> O1["old file"]
    F -. "crash" .-> O1
    R -. "crash before the directory is flushed" .-> O2["old OR new file, both complete"]
```

**How to read this diagram.** The solid path is the four steps of the recipe in order; the dotted arrows say what a crash leaves at each point. Before the rename, a crash leaves the old file (plus a temp file to clean up). Between the rename and the directory `fsync`, either complete file may be found, never a mix. The thing to notice is that **no dotted arrow leads to a partial or empty file**: the `fsync` before the rename is what removed that outcome, and the directory `fsync` is what turns "old or new" into "new".

---

🔬 **Section Challenge — The recipe**

**Challenge 6 (Order):** Put these calls in the correct order for a crash-safe replace and name the failure that each position prevents: `rename(tmp, path)`, `fsync(dirfd)`, `fsync(tmpfd)`, `write(tmpfd, new)`.

<details><summary>Answer</summary>

`write(tmpfd, new)` → `fsync(tmpfd)` → `rename(tmp, path)` → `fsync(dirfd)`. Writing to a temporary name preserves the old file through any crash; `fsync(tmpfd)` before the rename prevents the **empty or partial file** (variant B in the model); `rename` makes the switch atomic for readers; `fsync(dirfd)` after it prevents the **old file coming back** after the function returned (variant C).

</details>

**Challenge 7 (Debug):** A developer replaces `open(path, "w")` by `open(tmp, "w")` ... `os.rename(tmp, path)` and calls the bug fixed. Tests (with a reader process) now pass. Which two problems remain, and which test would find each?

<details><summary>Answer</summary>

(1) No `fsync` of the data before the rename: after a power loss the target may be **empty** (variant B). Only a crash test finds it (or checking the order of calls: Lab 6's grader records the `fsync` and the file size at that moment). (2) No `fsync` of the directory: the update is atomic but may not be **durable** when the function returns (variant C); again only a crash test or a call-order check sees it. Passing a reader test shows only that the switch is atomic, which is the one property that any `rename` gives.

</details>

---

## 7. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| Config or data file zero-length after a crash | Replace without `fsync` before the rename | `strace -f -e trace=openat,fsync,fdatasync,rename,renameat2` on the writer shows no `fsync` between write and rename | The safe-update recipe; Lab 6 Task A |
| An "acknowledged" update vanishes after a crash | No directory `fsync`, or the data only in the page cache | Same trace: no `fsync` of a directory fd after the rename | `fsync` the directory; the data file too |
| File shows another file's old contents after a crash | Data written after the metadata that points to it (writeback mode, or a file system without ordering) | Mount options (`grep ' / ' /proc/self/mountinfo` shows `data=ordered` here) | Use ordered or data journaling; sync before relying on it |
| Mount after a crash takes hours | Scan-based repair of a very large volume | `fsck` time grows with the number of used inodes | Journaling file system; keep volumes a manageable size |
| Deleted logs free no space | A process holds the deleted file open | `lsof +L1`; Lab 6 Task B | Truncate through `/proc/PID/fd/N`, or restart the holder |

## Common misconceptions

| Tempting idea | What is true |
| --- | --- |
| "Disk full means no free blocks are left." | In ext4 the inode count is fixed when the file system is made, so a disk can be full of inodes with space free (section 1). |
| "`fsck` can repair anything a crash breaks." | It compares structures. A block that holds the wrong bytes under a consistent inode and bitmap looks fine to it (section 3). |
| "A journal writes every block twice." | Only data journaling does. Ordered mode, the ext4 default, journals metadata and writes data once (section 4). |
| "Copy-on-write file systems need no ordering." | The new blocks must be durable before the root pointer changes, so they need the same flush barrier (section 5). |

## Key terms

| Term | Meaning |
| --- | --- |
| **Extent** | a run of consecutive blocks, stored as a start block and a length |
| **Delayed allocation** | choosing a file's blocks at flush time, not at each `write` |
| **Commit record** | the log entry whose presence makes a transaction count |
| **Checkpoint** | writing the logged changes to their real places |
| **`fsck`** | the program that scans a file system after a crash and repairs structure |
| **Write amplification** | blocks actually written for each block changed |

## 8. The lecture on one page

- The 16 MiB image had 4,096 inodes of 256 bytes in blocks 35 to 290; an `open("/foo/bar")` with no cache costs 5 reads.
- A 1 GiB file needed 257 pointer blocks, or at least 8 extents; fsync after each write gave 17 to 18 extents per file, one fsync at the end gave 1.
- Of 8 crash states of one append, 5 were bad; writing data, bitmap, inode in that order left only a leak.
- Writeback mode gave 4 garbage states of 24; ordered mode and data journaling gave none.
- Recipe variants A and B could leave an empty or partial file; only variant D was atomic and durable, and the reader saw 4,663 torn reads in place against 0 with the recipe.

## Self-test

Close the lecture. Do each task on paper, then open the answers. If one goes wrong, go back to the section in parentheses.

1. With no cache, a program opens `/a/b/c/d` and reads the byte at offset 6 MiB. The file system uses 12 direct pointers, 4 KiB blocks and 4-byte pointers. How many reads happen before the data block? (1)
2. Recovery may replay a committed transaction that was already written to its real places. Why is that safe when the log holds whole new block contents? What goes wrong if the log held the instruction "add one to the link count of inode 7"? (4)
3. A program overwrites 16 KiB (four blocks that already exist) in place on ext4 in `data=ordered` mode, and the power fails during the write. Can the file hold a mix of old and new blocks? What does the recipe of section 6 do differently? (4, 6)
4. A 4 TB volume has one 256-byte inode per 16 KiB, and its disk reads 200 MB/s. How long does it take to read all the inode tables, and how long to replay a 128 MiB journal? For a full volume, is the scan time a lower or an upper bound on the whole `fsck`? (3)

<details><summary>Answers with reasons</summary>

1. The path costs 9 reads: the root inode, then a directory block and an inode for each of the four names (1 + 2 x 4). Offset 6 MiB is block 1,536. The 12 direct pointers cover blocks 0 to 11 and the single-indirect block covers 12 to 1,035, so block 1,536 needs the double-indirect block and one second-level block: 2 more reads. That is 11 reads before the data block, which is the 12th.
2. Writing the same block image a second time leaves the disk as it was after the first, so replay is idempotent. An "add one" instruction run twice adds two, and the link count would be wrong; a log of instructions needs a way to know which ones were already done.
3. Yes. Ordered mode puts data before the metadata commit, but an overwrite of existing blocks changes no allocation metadata (only timestamps), so ordered mode has no data-before-commit ordering to apply and nothing makes the four block writes all-or-nothing, and a crash can leave any mix. The recipe writes the new content to a new file and switches the name in one atomic `rename`, so a reader or a crash sees the old file or the new one.
4. 4 x 10^12 / 16,384 = 244,140,625 inodes x 256 bytes = 62.5 GB, which takes 312.5 s (about 5.2 minutes) at 200 MB/s. The journal replay reads 128 MiB: 0.67 s. For a full volume it is a lower bound on the whole `fsck`: directories and bitmaps come on top. (For a mostly empty volume even the table scan is smaller, because ext4 skips unused parts of the inode table.)

</details>

If all four are right, do [Lab 6](../labs/LAB6_Files_Durability_And_Storage.md).

**Next:** L11 goes below the file system to the device: how the CPU talks to it, why a seek costs milliseconds, why an SSD must erase before it writes, and how RAID trades capacity for survival.

## Reading

- OSTEP Ch 40 *File System Implementation* (before Section 1 of this lecture) and Ch 42 *FSCK and Journaling* (before Section 4).
- [I02 7.2 and 7.3](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#72-fsync-surprises--the-list) for the `fsync` pitfalls and the traced recipe.

Chapter numbers and titles were checked against the OSTEP page (version 1.10); the contents summaries in this lecture are this course's own, not the book's.
