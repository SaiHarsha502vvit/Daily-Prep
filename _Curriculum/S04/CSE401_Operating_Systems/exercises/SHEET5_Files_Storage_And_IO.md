> **Navigation**: [← B3-OS syllabus](../README.md) · Weeks 9–11 · Lectures: [L09](../lectures/L09_Files_Descriptors_The_VFS_And_The_Page_Cache.md), [L10](../lectures/L10_File_System_Implementation_And_Crash_Consistency.md), [L11](../lectures/L11_IO_Devices_Interrupts_And_Storage.md) · Lab: [Lab 6](../labs/LAB6_Files_Durability_And_Storage.md)

# Exercise Sheet 5 — Files, Storage and I/O

**Verified on:** WSL2 Ubuntu 24.04 (kernel 6.6.87), Python 3.12.3.

**How to use this sheet.** Work on paper first. Each exercise names the learning outcome it tests (numbers refer to the [syllabus](../README.md): **8** = trace a `read` and `write` through descriptors, the VFS and the page cache and reason about durability and crash consistency; **9** = describe how devices, interrupts and storage work, and why I/O dominates latency) and its difficulty: ★ warm-up, ★★ core, ★★★ exam-level. Solutions are in the collapsed blocks; the grading notes say what earns full, partial and no credit, which is how the exam is marked. Every number and every enumerated answer below was checked by running [`sheet5_checks.py`](../labs/lab6/sheet5_checks.py) (and, for the models, `crash_model.py`, `recipe_model.py` and `inode_math.py`) on WSL2 Ubuntu 24.04, Python 3.12.3.

---

## Exercise 1 ★ — Names, links and `rm` (outcome 8)

Run, in an empty directory: `echo one > f` ; `ln f g` ; `ln -s f s` ; `rm f`. (a) What is the link count of the inode before and after the `rm`? (b) What do `cat g` and `cat s` print? (c) You then run `echo two > g` and `echo brand new > f` (a new file, created after the `rm`). What does `cat s` print now, and why?

<details><summary>Solution</summary>

(a) The inode has two names (`f`, `g`) after the `ln`, so its link count is **2**; after `rm f` it is **1**. (b) `cat g` prints `one`: the data live as long as one name remains. `cat s` fails: the symbolic link holds the *text* `f`, which names a path that no longer exists (a dangling link). (c) `cat s` prints **`brand new`**. A symbolic link stores a path and resolves it each time, so when a new file is created under the name `f`, the link works again and shows the *new* file; `echo two > g` wrote into the old inode through `g` and did not affect `s` or `f`. (Checked by running the sequence.)

**Grading.** Full: counts 2 then 1, `g` readable, `s` dangling, and the explanation that a symbolic link names a path (so it follows the *name* to the new inode). Partial: correct (a) and (b), but says `s` still shows `one` or does not explain (c). None: confuses hard and symbolic links.

</details>

## Exercise 2 ★ — Offsets (outcome 8)

A file `data` contains the 20 bytes `0123456789ABCDEFGHIJ`. A process runs: `a = open(data)`; `read(a, 4)`; `b = dup(a)`; `read(b, 4)`; `c = open(data)`; `read(c, 4)`; then `fork()`. The child runs `read(a, 4)` and exits; the parent waits for it and then runs `read(a, 4)`. List the six byte strings read, and the final offsets of `a`, `b` and `c`.

<details><summary>Solution</summary>

`read(a, 4)` → **`0123`** (offset of the description of `a`: 4). `read(b, 4)` → **`4567`**: `b` is a `dup`, the same open file description, so the offset continues (now 8). `read(c, 4)` → **`0123`**: `c` is a second `open`, a new description with its own offset (now 4). The child's `read(a, 4)` → **`89AB`**: the child's descriptor table is a copy but its slots point at the *same* description, so it continues from 8 (now 12), and the parent sees that. The parent's `read(a, 4)` → **`CDEF`** (now 16). Final offsets: `a` = 16, `b` = 16 (same description), `c` = 4. (Checked by running it.)

**Grading.** Full: all six strings and offsets, with the reason (`dup` and `fork` share a description; `open` creates one). Partial: the first three strings correct, the child's effect missed (the typical error: answering `0123` for the child). None: treats each descriptor as having its own offset.

</details>

## Exercise 3 ★★ — What a commit costs (outcome 8)

A key-value service must make every acknowledged write durable. One `write` plus `fsync` on its log takes 4 ms. (a) What is the throughput of one thread that does `write` + `fsync` per request? (b) The service adopts group commit: it collects all requests that arrive while a flush runs, up to 16, and flushes them together; a request waits at most 1 ms to join a batch before its flush starts, and a flush still takes 4 ms. What is the throughput with full batches, and the worst-case latency of a request? (c) It must sustain 10,000 requests per second. How many flushes per second does that need, and what is the longest a flush may take?

<details><summary>Solution</summary>

(a) 1,000 ms / 4 ms = **250 requests per second**. (b) Each 4 ms flush now commits 16 requests: 16 × 250 = **4,000 requests per second**; a request that finds the log idle waits up to 1 ms to join and then 4 ms for its flush, **5 ms**; the worst case is a request that arrives just after a flush started: it waits for that flush (up to 4 ms), up to 1 ms to join, and then its own flush (4 ms), about **9 ms**, against 4 ms before. Batching trades latency for throughput. (c) With 16 per batch, 10,000 / 16 = **625 flushes per second**, so each flush, including its wait, can take at most 1,000 / 625 = **1.6 ms**: a 4 ms device cannot do it, and the service needs a faster log device, larger batches (about 40 per batch at 4 ms) or more parallel logs. Durability is not weakened at any step: each request is on the device before it is acknowledged.

**Grading.** Full: 250, 4,000, a latency of 5 ms for an idle log and about 9 ms worst case with the reasoning, and 625 flushes with a 1.6 ms budget. Partial: throughput correct, latency ignored. None: an answer that removes the flush ("use `O_DIRECT`") or calls batching unsafe.

</details>

## Exercise 4 ★★ — Layout arithmetic (outcome 8)

A 1 TiB (2⁴⁰ byte) ext4-style file system has 4 KiB blocks and 256-byte inodes, with one inode per 16 KiB of disk. (a) How many inodes does it have, and how much space do the inode tables take? (b) How big is the block bitmap? (c) With the classic pointer scheme (12 direct pointers, one single-indirect and one double-indirect pointer, 4-byte pointers), what is the largest file? (d) How many pointer blocks does a 100 MiB file need? (e) How many uncached disk reads does `open("/a/b/c/f")` take before any data is read?

<details><summary>Solution</summary>

(a) 2⁴⁰ / 2¹⁴ = 2²⁶ = **67,108,864 inodes**; 2²⁶ × 256 B = 2³⁴ B = **16 GiB**, which is 1.5625% of the disk. (b) The disk has 2⁴⁰ / 2¹² = 2²⁸ blocks, one bit each: 2²⁸ bits = 2²⁵ bytes = **32 MiB** = 8,192 blocks. (c) A pointer block holds 4,096 / 4 = 1,024 pointers: (12 + 1,024 + 1,024²) × 4,096 = **4,299,210,752 bytes** (about 4.004 GiB). (d) 100 MiB is 25,600 blocks: 12 direct; 1,024 through the single-indirect block (1 pointer block); the remaining 24,564 need the double-indirect top block plus ⌈24,564 / 1,024⌉ = 24 second-level blocks: 1 + 1 + 24 = **26 pointer blocks**. (e) Read the root inode (1); then, for each of the four path components `a`, `b`, `c`, `f`, read the data block of the directory that contains it to find its inode number, and then that inode (2 reads each = 8): 1 + 8 = **9 reads**. (All but (e) computed by `inode_math.py` and `sheet5_checks.py`; (e) is a count, 1 + 2 × 4.)

**Grading.** Full: all five with the powers of two shown. Partial: (a), (b), (c) right, (d) or (e) off by the top-level block or an inode. None: confuses block count with inode count, or uses 1,024 pointers of 8 bytes without saying so.

</details>

## Exercise 5 ★★ — Creating a file, and the safe order (outcome 8)

Creating a file `x` in a directory makes three writes: **I** marks inode 7 as used in the inode bitmap; **N** initialises inode 7; **D** adds the entry `x → 7` to the directory block. Any subset may reach the disk before a crash. (a) Enumerate the eight subsets and classify each as *fine*, *leak* (space lost, repairable) or *bad* (the file system points at something wrong). (b) Which order of the three writes, issued one after another with a wait between them, never shows a *bad* state? (c) State the general rule.

<details><summary>Solution</summary>

(a) None: fine (nothing visible). **I** only: leak (inode marked used, no name). **N** only: fine (an initialised inode the bitmap still calls free; nothing points at it, and it will be overwritten). **D** only: **bad** (the entry points at an uninitialised inode, so it contains garbage). **I+N**: leak. **I+D**: **bad** (the entry points at an allocated but uninitialised inode: garbage). **N+D**: **bad** (the entry points at an initialised inode that the bitmap calls free, so it can be allocated to another file). **I+N+D**: fine. Summary: 3 fine, 2 leaks, 3 bad. (b) Any order in which **D comes last**: N, I, D (prefixes: fine, leak, fine) or I, N, D (leak, leak, fine). The orders N, D, I and D, N, I show a bad state after two writes. (c) **Write the thing that makes an object reachable last**: initialise the object, record its allocation, and only then add the name that points to it; a crash then leaves at worst unreferenced, repairable garbage. (Enumerated by `sheet5_checks.py`.)

**Grading.** Full: the 3/2/3 classification with the reasons for each bad case, and "name last" as the rule. Partial: correct classification of the bad cases but a wrong or missing order. None: answers that rely on `fsck` fixing the bad cases (a directory entry pointing at garbage cannot be told from a valid one).

</details>

## Exercise 6 ★★★ — Why the journal does not save this program (outcome 8)

A program replaces its state file with

```python
def save(path, data):
    with open(path + ".new", "w") as f:
        f.write(data)
    os.rename(path + ".new", path)
```

and runs on a file system mounted with `data=ordered`. After a power loss the state file is sometimes empty. (a) Explain, using the model of L10 Section 6, which outcomes are possible at any crash point. (b) The administrator proposes `data=journal` as the fix. Does it solve the problem in the portable sense? (c) Write the corrected function (all the calls, in order) and say what each added call prevents. (d) After the fix, a monitor has the old state file open and keeps reading from its descriptor. What does it see after `save`, and what should it do?

<details><summary>Solution</summary>

(a) This is variant B of the model: temp file and `rename` without `fsync`. The rename is atomic for readers, but the *name* change and the *data* of the new file reach the disk independently, so the possible outcomes are **OLD, NEW, EMPTY and PARTIAL** (`recipe_model.py` prints `EMPTY,NEW,OLD,PARTIAL` for it); the empty file is the case in which the rename committed and the data did not. Ordered mode protects the file system's *structure* (no stale bytes from another file, no corruption), not the application's expectation that "the data came first". (b) **No.** The journal modes decide what the *file system* writes in what order for operations it has *already received*; they do not tell the application's `write` and `rename` to commit together. Some file systems add heuristics for exactly this rename pattern, and some modes narrow the window, but the only portable promise is `fsync`. (c) `fd = open(new, O_WRONLY|O_CREAT|O_TRUNC)`; `write` all bytes; **`fsync(fd)`**; `close`; `rename(new, path)`; **`dfd = open(dir, O_RDONLY)`; `fsync(dfd)`**; `close(dfd)`. The first `fsync` makes the data durable before the name can point at them (prevents the empty or partial file); the directory `fsync` makes the rename durable (prevents the old file reappearing after the function returned). If a step fails, remove the temp file and re-raise. (d) The monitor's descriptor refers to the **old inode**, which the rename unlinked: it keeps reading the old content forever (until closed). It must **re-open the path** (for example on each check, or when it sees the inode number of the path change).

**Grading.** Full: the four outcomes with the reason, "no" with the reason that only `fsync` is portable, the correct order with both `fsync`s, and the old-inode explanation. Partial: correct fix without the directory `fsync`, or without explaining why `data=journal` is not an answer. None: adds `fsync` after the `rename` of the file, or a `sleep`.

</details>

## Exercise 7 ★★ — Polling, interrupts and DMA (outcome 9)

On a device, one interrupt costs the CPU 8 µs, a status-register poll costs 0.2 µs, the CPU copies data at 2 ns per byte, and setting up a DMA transfer costs 3 µs (plus one interrupt at the end). (a) For which device latencies `L` is polling cheaper than an interrupt in CPU time? (b) For which transfer sizes is DMA cheaper than programmed copying, and what is the CPU time for each method at 64 KiB? (c) The device serves 20,000 requests per second, one interrupt per request: what fraction of a core is spent in interrupt handling? (d) Name one reason a real driver might poll even though (a) says interrupts are cheaper for a 50 µs device.

<details><summary>Solution</summary>

(a) Polling costs the whole wait `L` of CPU time (the checks run for the whole wait), an interrupt costs 8 µs: polling is cheaper for **L < 8 µs**. (b) Programmed copy costs 2 ns × N; DMA costs 3 + 8 = 11 µs: DMA wins for **N > 11,000 ns / 2 ns = 5,500 bytes**. At 64 KiB: programmed copy 65,536 × 2 ns = **131.1 µs**, DMA **11 µs**. (c) 20,000 × 8 µs = 160,000 µs per second = **16%** of one core. (d) For example: when the request rate is so high that the interrupt rate itself becomes the load (interrupt storm), or when latency matters more than CPU time (a thread that has nothing else to do and wants to see the completion without the wake-up delay); hybrid polling does both. (Arithmetic checked in `sheet5_checks.py`.)

**Grading.** Full: all four, with the model stated ("polling cost = L"). Partial: (a) to (c) right and (d) vague. None: claims interrupts are always better, or DMA removes all CPU cost.

</details>

## Exercise 8 ★★ — Access time and disk scheduling (outcome 9)

A disk spins at 10,000 rpm, has a 5 ms average seek and transfers 125 MB/s. (a) What is the average time for a random 4 KiB read, the IOPS and the throughput, and how long does a random 1 MiB read take? (b) The head is at cylinder 50 and the queue is 82, 170, 43, 140, 24, 16, 190. How many cylinders does the head travel with first-come-first-served, shortest-seek-first, and the elevator (sweeping upward first, then back, without going to the end of the disk)? (c) Which policy can starve a request, and why?

<details><summary>Solution</summary>

(a) One rotation is 60,000 / 10,000 = 6 ms, so the average rotational latency is **3 ms**; the transfer of 4 KiB is 4,096 / 125,000,000 s = 0.033 ms. Total **8.033 ms**, about **124.5 IOPS**, throughput 4,096 B / 8.033 ms ≈ **0.51 MB/s**. For 1 MiB the transfer is 8.39 ms: 5 + 3 + 8.39 = **16.39 ms**, and the throughput rises to about 64 MB/s because the seek and rotation are paid once. (b) FCFS: 50→82→170→43→140→24→16→190 = 32 + 88 + 127 + 97 + 116 + 8 + 174 = **642** cylinders. SSTF: 50→43→24→16→82→140→170→190 (order 43, 24, 16, 82, 140, 170, 190) = 7 + 19 + 8 + 66 + 58 + 30 + 20 = **208**. Elevator upward first: 82, 140, 170, 190 then 43, 24, 16: 32 + 58 + 30 + 20 + 147 + 19 + 8 = **314**. (c) **SSTF** can starve: if new requests keep arriving near the head, a request far away is never the nearest; the elevator bounds the wait to about two sweeps. (All numbers from `sheet5_checks.py`.)

**Grading.** Full: 8.033 ms (±0.05), 124–125 IOPS, 642 / 208 / 314, and SSTF starvation. Partial: correct method, an arithmetic slip in one distance. None: includes the transfer time as dominant, or says the elevator is always the best on distance.

</details>

## Exercise 9 ★★★ — SSD endurance and a RAID 5 failure (outcome 9)

(a) A 1 TB SSD is rated for 3,000 program/erase cycles per cell (so it can absorb about 3,000 TB of flash writes if wear is perfectly levelled). A workload writes 2 TB per day from the host. How long does the drive last if write amplification is 4, and if it is 1.5? What causes the difference? (b) Five disks of 10 TB form a RAID 5. What is the usable capacity, how much data must be read to rebuild one failed disk, and how long does that take at 200 MB/s per disk (disks read in parallel)? (c) A stripe holds the data bytes `0xA5`, `0x3C`, `0x0F` and their parity. Compute the parity and recover `0x3C`. (d) Each disk does 150 random I/Os per second. How many random 4 KiB writes per second can the array sustain, and how many reads?

<details><summary>Solution</summary>

(a) Flash writes per day = 2 TB × WA: **8 TB** at WA 4 and **3 TB** at WA 1.5. Lifetime = 3,000 TB / 8 = **375 days** (about 1.03 years) and 3,000 / 3 = **1,000 days** (about 2.7 years). The difference is garbage collection: random overwrites with little spare capacity make the drive copy many still-valid pages for each page the host writes (L11 measured 10.9 at 7% spare against 2.0 at 30%); more spare capacity, sequential writes and TRIM lower WA and so extend the life. (b) Usable capacity: 4 × 10 = **40 TB**. Rebuilding reads the other four disks completely: **40 TB** in total, **10 TB per disk**; at 200 MB/s each in parallel that is 10 × 10¹² / 200 × 10⁶ = 50,000 s ≈ **13.9 hours** at best (and normal service competes for the same disks). Over the 40 TB read, the chance of at least one unrecoverable read error at 1 in 10¹⁴ bits (a common datasheet figure, not a measurement) is about **96%**, the reason for RAID 6 or mirrors with large disks. (c) Parity = 0xA5 ⊕ 0x3C ⊕ 0x0F = **0x96**. Lost `0x3C` = 0xA5 ⊕ 0x0F ⊕ 0x96 = **0x3C** (the XOR of the other three, as the XOR of the whole stripe is zero). (d) A small write costs 2 reads + 2 writes = 4 disk I/Os, so 5 × 150 / 4 = **187.5 writes per second**; reads cost one I/O each: **750 reads per second**. (Checked by `sheet5_checks.py`.)

**Grading.** Full: 375 and 1,000 days with the cause, 40 TB / 40 TB read / about 14 hours, 0x96 and 0x3C, 187.5 and 750. Partial: capacity and parity right, the small-write cost missed (answering 750 for writes), or the rebuild read quoted as 10 TB. None: treats WA as a property of the host program only, or says RAID 5 protects against deleting a file.

</details>

---

## Mapping to the syllabus

| Exercise | Outcome | Lecture |
| --- | --- | --- |
| 1, 2 | 8 | L09 |
| 3 | 8 | L09 (durability) |
| 4, 5 | 8 | L10 |
| 6 | 8 | L10 (journaling, safe update) |
| 7, 8, 9 | 9 | L11 |
