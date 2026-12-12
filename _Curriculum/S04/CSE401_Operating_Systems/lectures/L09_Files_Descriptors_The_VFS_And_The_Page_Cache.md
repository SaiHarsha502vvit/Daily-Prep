> **Navigation**: [← B3-OS syllabus](../README.md) · Week 9 · Previous: [L08](L08_Page_Faults_Copy_On_Write_And_Memory_Pressure.md) · Next: [L10 File-system implementation](L10_File_System_Implementation_And_Crash_Consistency.md) · Lab: [Lab 6](../labs/LAB6_Files_Durability_And_Storage.md) · Exercises: [Sheet 5](../exercises/SHEET5_Files_Storage_And_IO.md)

# L09 — Files, Descriptors, the VFS and the Page Cache

| | |
| --- | --- |
| **Learning outcomes** | After this lecture you can (1) explain why a name is not a file, and predict what `rm`, a hard link, a symbolic link and a rewrite-in-place each do to the inode; (2) draw the three tables between a descriptor number and a file's bytes, and say which one holds the offset; (3) predict the offsets that result from `dup`, `fork` and a second `open`; (4) explain how one `read` call works on ext4, tmpfs and `/proc` alike; (5) show from `/proc/PID/io` whether a read came from the page cache or the device; (6) state exactly what `write`, `fsync` and `fdatasync` promise, and what each costs. |
| **Prerequisites** | L01–L02 (system calls, `fork`, descriptors 0, 1, 2); L08 (the page cache is the same memory the VM system manages) |
| **Reading** | OSTEP Ch 39 *Files and Directories*; then the kernel chapter [I02](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md) section by section, as listed below |
| **Why this matters** | `write` returns in 1.5 microseconds, and the same write made durable takes 5,685.8 microseconds (section 5). A log file you deleted can still fill the disk (section 6). A config reload can keep reading an old file after a deploy replaced it (section 1). All three come from one idea: a name, a descriptor and the bytes are three different things. This lecture separates them and shows where the page cache sits between your program and the disk. |
| **Time and route** | 2 hours lecture, 3 hours reading. Core path: sections 1 to 5. Deep dive: section 6 and the I02 sections linked from each part. Practice: six challenges, the self-test, then [Lab 6](../labs/LAB6_Files_Durability_And_Storage.md). |
| **Verified on** | Every output below was produced on WSL2 Ubuntu 24.04 (kernel 6.6.87), Python 3.12.3, 12 logical CPUs, root file system ext4 on a virtual disk. The scripts are in [`../labs/lab6/`](../labs/lab6/). Counts, offsets and file contents are exact (inode numbers and the used-space figure change from run to run); times come from one recorded run and vary by a factor of two or three between runs on this virtual disk, so compare ratios, not microseconds. |

This is the *course* view of files: the model, the rules and the reasoning for the exam and for Lab 6. The kernel-level detail (the exact system calls, `debugfs` output, the kernel functions, many more measurements) is already written, with every output verified, in the repository's kernel chapter [I02](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md). This lecture does not repeat it. Each section below teaches the idea, runs one experiment I02 does not, and links the I02 section that goes deeper; read that section after ours, not instead of it.

| Outcome | Taught here | Deeper in I02 |
| --- | --- | --- |
| 1 Names, inodes, links | Section 1 | [3.1 Names and inodes](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#31-names-and-inodes--stat-hard-links-directories), [Part 1, the derivation](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#part-1-the-problem-derived--what-would-you-have-to-invent) |
| 2, 3 Descriptors, open file descriptions | Section 2 | [3.3 Three tables](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#33-descriptors-open-file-descriptions-and-inodes--three-tables) |
| 4 The VFS | Section 3 | [3.4 One `read()`, many file systems](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#34-the-vfs--one-read-many-file-systems) |
| 5 The page cache | Section 4 | [3.5 One measurement, three tools](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#35-the-page-cache--one-measurement-three-tools) |
| 6 Write path and durability | Sections 5 and 6 | [3.6 The write path, writeback and `fsync`](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#36-the-write-path-writeback-and-fsync), [7.2 `fsync` surprises](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#72-fsync-surprises--the-list), [3.9 Deleting does not free space](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#39-deleting-a-file-does-not-free-its-space--and-what-actually-does) |

---

## Before you start

- **Descriptors and `fork` (L01, L02).** Every process starts with descriptors 0, 1 and 2. `fork` copies the parent's table.
- **Pages (L08).** A page is 4 KiB; the page cache is made of the same pages.
- **Metadata.** The facts about a file (size, times, where its blocks are), not its bytes.
- **Journal.** A log the file system writes first so it can repair itself after a crash (L10).

## The big picture

```mermaid
flowchart LR
    A["A name is a directory entry; the inode is the file"] --> B["A descriptor leads to an open file description (the offset) and then the inode"]
    B --> C["The VFS gives every file system the same calls"]
    C --> D["Reads and writes go through the page cache"]
    D --> E["write is not durable; fsync waits for the device"]
    A --> F["Deleted but still open: the space stays"]
```

**How to read this diagram.** Start at the left box and follow the arrows to the right; the boxes are sections 1 to 5 in order. The lower box is section 6, which follows from sections 1 and 2.

**Three questions lead through the lecture.** What is a file, if its name is not it? Which table holds the offset? When does a `write` reach the disk?

**The whole lecture in a few sentences.** A name points to an inode; a descriptor points to an open file description, which holds the offset and points to the inode. The VFS gives many file systems the same calls. Reads and writes go through the page cache, so a `write` is only a dirty page until something flushes it. A file that is still open survives the removal of its last name.

---

## 1. A name is not a file

From L01 you know the operating system's job for storage: hide a device that can only "read block N, write block N" behind something a program can use. Start from what a user wants: *a named sequence of bytes that stays put*. Where do you record the facts about it: its size, its owner, which disk blocks hold its bytes?

Not in the name. Put the facts in a separate record, the **inode**, found by number, and let the name be an entry in a directory that maps *name → inode number*. The separation is forced by three requirements: one file should be reachable under two names; renaming should be one small edit that never touches the data; and a program holding the file open should survive its name being removed. I02 derives this step by step in [Part 1](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#part-1-the-problem-derived--what-would-you-have-to-invent) and shows the real inode, directory and extent structures of an ext4 image in [3.1](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#31-names-and-inodes--stat-hard-links-directories). The inode also keeps a **link count**: how many directory entries point to it.

Check what that predicts. [`links_demo.py`](../labs/lab6/links_demo.py) makes a file, adds a hard link and a symbolic link, removes the original name, and then updates a file two different ways:

```text
after ln a.txt b.txt ; ln -s a.txt c.sym
  a.txt   inode=14299 links=2 size=12 (file)
  b.txt   inode=14299 links=2 size=12 (file)
  c.sym   inode=14301 links=1 size=5 (symlink -> a.txt)
after rm a.txt
  a.txt   (no such name)
  b.txt   inode=14299 links=1 size=12 (file)
  c.sym   inode=14301 links=1 size=5 (symlink -> a.txt)
  cat b.txt -> hello inode
  cat c.sym -> FileNotFoundError (the symlink names a PATH, which is gone)
rewrite in place (open 'w' = O_TRUNC, same inode) versus replace (temp file + rename):
  in place: s.link reads 'two\n' inode 14302
  replace:  s.txt reads 'three\n' s.link still reads 'two\n'
  s.txt   inode=14303 links=1 size=6 (file)
  s.link  inode=14302 links=1 size=4 (file)
```

The first rewrite kept inode 14302 (and `s.link` saw it); the rename gave `s.txt` a new inode, 14303, while `s.link` stayed on 14302. Read the transcript as a set of rules:

| Operation | What it changes | Why |
| --- | --- | --- |
| `ln a b` (hard link) | adds a directory entry for the same inode; link count 1 → 2 | both names *are* the file (inode 14299 above) |
| `ln -s a c` (symbolic link) | creates a *new* inode whose content is the text `a` | it names a **path**, so it dangles when the path goes (`c.sym` after `rm a.txt`) |
| `rm a` (`unlink`) | removes one entry, decrements the count | data survive while the count is above zero (`b.txt` still reads) |
| `open(path, "w")` then write | writes into the **same inode** | every hard link sees the change (`s.link` read `two`), and readers can see a half-written file |
| write temp file, `rename` over the name | the name now points at a **new inode** | readers see old or new, never a mix; but other names and other open descriptors keep the *old* inode (`s.link` kept `two`) |

The last two rows are the whole subject of L10's crash-safe update. Hard links cannot cross file systems (an inode number means something only inside one); symbolic links can, because they are only text.

---

## 2. Three tables between a number and the bytes

`open` resolves the path once and returns a small integer, a **file descriptor**. After that the program never names the file again: `read(3, buf, n)`. What does the kernel have to remember behind the 3? The answer has three layers, and the questions in this section are all about which layer a fact lives in.

1. The **descriptor table**, one per process: an array indexed by the descriptor number. Each slot points to an open file description. (A slot also has the close-on-exec flag.)
2. The **open file description**, system-wide: the **current offset**, the access mode and flags (`O_APPEND`, `O_NONBLOCK`), and a reference to the inode. It is created by `open` (and by `pipe`, `socket`, ...), and *shared* by `dup` and `fork`.
3. The **inode**: size, owner, permissions, link count, and the map to the data. Shared by every open of the file and by every name.

The offset is in the middle layer, so "does this read move that read?" reduces to "do the two descriptors point at the same description?" Predict, then run [`fd_tables.py`](../labs/lab6/fd_tables.py). The file is `line1\nline2\nline3\n`; three descriptors read 3 bytes each: the original, a `dup` of it, and a second independent `open` of the same path.

```text
-- dup shares the offset, a second open() does not
read 3 via fd :       b'lin'
read 3 via dup:       b'e1\n'
read 3 via 2nd open:  b'lin'
fdinfo fd       pos=6 ino=12081
fdinfo dup      pos=6 ino=12081
fdinfo 2nd open pos=3 ino=12081
```

The `dup` read continued where the first stopped (`e1\n`), because both descriptors share one description whose offset is now 6. The second `open` made a *new* description, with its own offset (3), and read `lin` again. `/proc/self/fdinfo/N` shows the offset (`pos`) and the inode number (`ino`, identical for all three: one inode). Now `fork`, and then two children appending:

```text
-- fork shares the open file description too
parent offset before child read: 6, after child read 2 bytes: 8
-- two children each write the line hi once
inherited descriptor:       b'hi\nhi\n'
each opens the path itself: b'hi\n'
each opens with O_APPEND:   b'hi\nhi\n'
```

The child's 2-byte read moved the **parent's** offset from 6 to 8: after `fork` the child's descriptor table is a copy, but the slots point at the *same* descriptions. This is the mechanism behind L02's pipeline and redirection: a shell opens `out.txt` once, and every stage that inherits the descriptor shares one offset, so their output lands one after the other. When each child opens the path itself, each starts at offset 0 and the second `write` overwrites the first: one `hi`. `O_APPEND` fixes it by making every `write` seek to the current end atomically, so both lines survive (on a local file system; some network file systems cannot promise this).

```mermaid
flowchart LR
    subgraph PA["process A: descriptor table"]
        A3["fd 3"]
        A4["fd 4 (from dup)"]
    end
    subgraph PB["process B (child of A): descriptor table"]
        B3["fd 3 (copied by fork)"]
        B5["fd 5 (its own open call)"]
    end
    A3 --> F1
    A4 --> F1
    B3 --> F1
    B5 --> F2
    F1["open file description 1<br>offset 6, flags"] --> N
    F2["open file description 2<br>offset 3, flags"] --> N
    N["inode 12081<br>size, owner, link count, block map"] --> D["page cache pages,<br>and the disk below them"]
```

**How to read this diagram.** The left column is private to each process; the middle column is shared between processes only when a descriptor was copied by `dup` or `fork`; the right column is the file itself. Follow `fd 3` of A and B: both reach description 1, so a read through either moves one offset. Follow B's `fd 5`: a separate `open` gives a separate description (offset 3) but the same inode. The thing to notice is **where the offset lives**: not in the descriptor and not in the inode, but in the object created by `open`.

Each process has a limit on descriptors (`ulimit -n`); exceeding it fails with `EMFILE` ("Too many open files"). I02 [3.3](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#33-descriptors-open-file-descriptions-and-inodes--three-tables) measures the limit being hit and reads `/proc/PID/fd` of a live process.

---

🔬 **Section Challenge — Names and descriptors**

**Challenge 1 (Predict):** `a` and `b` are hard links to one file containing `one`. You run `echo two > a`. Then you run the equivalent of `sed -i 's/two/three/' a`. What does `cat b` print after each step?

<details><summary>Answer</summary>

After `echo two > a`: **`two`**. The shell opens the existing inode with `O_TRUNC` and writes into it; `b` is the same inode. After the `sed -i`: still **`two`**. `sed -i` writes a temporary file and renames it over `a`, so `a` now names a new inode containing `three` and `b` keeps the old inode, which still holds `two` (link count 1). Same outcome as `links_demo.py`: "write into the inode" versus "replace the name".

</details>

**Challenge 2 (Debug):** A program opens `config.json` at start-up and re-reads it from the same descriptor, after `lseek(fd, 0, SEEK_SET)`, whenever it gets `SIGHUP`. A deployment tool updates the file with temp-file-plus-rename; the program never sees the new settings. Why, and what are two fixes?

<details><summary>Answer</summary>

The descriptor points at the **old inode**; the rename gave the *name* a new inode, and nothing tells the old description about it. Fix 1 (the standard one): on `SIGHUP`, `open` the path again and read the new inode. Fix 2: have the deploy tool write in place, accepting that a reader can then see a half-written file. Prove the diagnosis by comparing `stat -c %i config.json` with `stat -L -c %i /proc/PID/fd/N`: the numbers differ. The same effect is why a log writer keeps writing into a *renamed* log file ([I02 3.1](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#31-names-and-inodes--stat-hard-links-directories)).

</details>

**Challenge 3 (Predict):** A parent opens `out.txt` with `O_WRONLY`, then forks two children. Child 1 writes `AAAA` and child 2 writes `BB`, with no synchronisation. What can the file contain, and what changes with `O_APPEND`?

<details><summary>Answer</summary>

All three processes share one description and so one offset. Each `write` reads the offset, copies the bytes at that position and advances it; the kernel takes a lock on the shared offset for the duration of one `write` on a regular file, so the two writes do not overlap: the file contains **`AAAABB` or `BBAAAA`**, depending on which child ran first. Without a shared description (each child opening the path itself) they would both write at 0 and one would be overwritten. With `O_APPEND` the position is "end of file at the moment of the write", so it stays correct even across independent opens, which is why log files are opened that way.

</details>

---

## 3. The VFS: one interface, many file systems

`read(3, buf, n)` must work on an ext4 file, a tmpfs file in memory, a kernel-generated `/proc` file, a file on a network mount. If every system call had to know every file system, adding a file system would mean editing every call. The solution is the pattern of every large system: define **one interface**, and let each implementation fill in a table of function pointers. In the kernel this layer is the **virtual file system (VFS)**. Each open file description carries a pointer to its `file_operations` table (`read_iter`, `write_iter`, `mmap`, `fsync`, `poll`, ...); each inode carries `inode_operations` (`lookup`, `create`, `unlink`, `rename`); `read` becomes "check the descriptor is readable, check the buffer, then call whatever the table says". If you know TypeScript, it is an `interface` that several classes implement, with the dispatch done at run time through the object, not through the type name.

See the uniformity. [`vfs_same_calls.py`](../labs/lab6/vfs_same_calls.py) runs the *same four calls* (`open`, `fstat`, `read`, `close`) on three files on three different file systems:

```text
/proc/version                      fs=proc    st_size=   0 read 166 bytes, then 0 (end of file)
/dev/shm/lab6_4wzrj7qv/f.txt       fs=tmpfs   st_size=  10 read  10 bytes, then 0 (end of file)
/tmp/lab6_5g6dnnyb/f.txt           fs=ext4    st_size=  10 read  10 bytes, then 0 (end of file)
```

The code is identical; the behaviour behind it is not, and one output line shows the limits of "everything is a file": `/proc/version` reports `st_size` 0 yet `read` returns 166 bytes, because its text is generated at the moment of the read and no stored size exists. The calls are uniform; the semantics are not (a socket `read` may return fewer bytes than asked and block; a regular file cannot be used with `epoll`, the call that waits for many descriptors to become ready). For the dispatch path in the kernel source, what each VFS object is (`super_block`, `inode`, `dentry`, `file`, `address_space`), and the same test under `strace`, read [I02 3.4](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#34-the-vfs--one-read-many-file-systems).

```mermaid
flowchart TD
    P["program: read(fd, buf, n)"] --> S["system call boundary (L01)"]
    S --> V["VFS: checks, then calls file_operations.read_iter"]
    V --> E["ext4: read through the page cache,<br>fetch missing pages from the disk"]
    V --> T["tmpfs: the pages in memory ARE the data"]
    V --> X["procfs: generate text on demand"]
    V --> N["network file system: ask the server"]
    E --> C["page cache"]
    C --> B["block layer and driver (L11)"]
```

**How to read this diagram.** Read from the top: the program's single call enters the kernel and the VFS makes the only decision it needs to make, which table to call. Below that line, each file system has its own way of finding bytes: ext4 and network file systems go through caches, tmpfs *is* memory, `/proc` computes. Only the ext4 branch continues down to the block layer and a device. The thing to notice is that **everything above the VFS line is shared by all file systems**, which is why tools such as `cat` and `strace` do not care what is underneath.

---

## 4. The page cache: memory is the real disk

A disk read costs tens of microseconds to milliseconds; a memory copy of the same 4 KiB costs under a microsecond (the warm read below averages 0.78 microseconds per page). So the kernel keeps file contents in spare memory, the **page cache**, shared by every process that reads the file. A read that finds its page in the cache copies it to your buffer and never touches the device; a miss fetches the page (and, guessing you will continue, the next several: **readahead**) and then copies. This is the memory L08 managed, now holding file data instead of anonymous pages.

You can watch it. [`pagecache.py`](../labs/lab6/pagecache.py) writes a 256 MiB file, forces it to disk with `fsync`, asks the kernel to discard its cached pages with `posix_fadvise(POSIX_FADV_DONTNEED)`. The prior `fsync` makes the pages clean and `mincore` checks whether eviction happened, and reads it twice. Three instruments report: `mincore` (which pages are resident), `/proc/self/io` field `rchar` (bytes its `read` calls returned) and field `read_bytes` (bytes the block layer fetched because of this process):

```text
after write + fsync                resident  65536/65536 pages (100%)
after posix_fadvise(DONTNEED)      resident      0/65536 pages (  0%)
read #1 (cold):   227.7 ms =    1124 MiB/s   rchar +256 MiB, read_bytes +256 MiB
  after #1                         resident  65536/65536 pages (100%)
read #2 (warm):    50.9 ms =    5034 MiB/s   rchar +256 MiB, read_bytes +0 MiB
  after #2                         resident  65536/65536 pages (100%)
```

Both reads returned 256 MiB (`rchar`), but only the first made the block layer fetch anything (`read_bytes +256 MiB`); the second fetched **zero** bytes and was 4.5 times faster. (`read_bytes` charges the process that caused the fetch. A read served from pages another process loaded also shows 0. A program that reads through `mmap` adds to `read_bytes` but not to `rchar`: a check here that touched every page of a 64 MiB mapping showed `rchar +0 MiB` and `read_bytes +64 MiB`.) The warm number, 50.9 ms for 256 MiB, is what *copying out of the cache* costs. The cold number is not a disk's speed: WSL2's virtual disk is a file on the Windows host, which caches it as well, so a real SSD would be slower and a spinning disk far slower. L11 returns to this.

Two consequences matter in practice. First, **`free` memory is the wrong alarm**: spare RAM is used as cache by design, clean pages are dropped instantly when a program needs memory, and `available` is the number that counts (I02 [3.5](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#35-the-page-cache--one-measurement-three-tools) measures `free` and the readahead window). Second, **a benchmark that reads a file twice measures memory the second time** whenever the file fits in the cache: to measure a device you must evict the cache first, as this script does, bypass it with `O_DIRECT` (L11), or use a file larger than RAM.

**One read, layer by layer.** Combine Sections 2 to 4: what happens between `read(3, buf, 4096)` returning and the disk, when the page is *not* cached?

```mermaid
sequenceDiagram
    participant P as process
    participant D as fd table and description (offset)
    participant V as VFS and ext4
    participant C as page cache
    participant B as block layer and device
    P->>D: read(3, buf, 4096)
    D->>V: file at offset 3 of inode 12081
    V->>C: look up page 0 of the inode
    alt page is cached
        C-->>P: copy 4096 bytes to buf
    else page missing
        C->>B: read the page and the readahead window
        B-->>C: pages filled
        C-->>P: copy 4096 bytes to buf
    end
    D->>D: advance the offset by the bytes returned
```

**How to read this diagram.** Time runs downward. The descriptor and description are consulted first because they supply *which file* and *which offset*; the page cache is consulted next because it supplies the bytes; the device is reached only on the "missing" branch, and then for a window of pages, not one. The offset moves only after the read has returned. The thing to notice is that **the device appears in one branch of one alternative**: many reads in a running system never reach it.

---

🔬 **Section Challenge — The cache**

**Challenge 4 (Reasoning):** Process A reads a 1 GiB file and then process B reads the same file. How much extra cache memory does B cause, and what do B's `rchar` and `read_bytes` show?

<details><summary>Answer</summary>

Essentially **none**, as long as the cache still holds the file when B starts: both processes read the pages of the same inode's cache, so B's `rchar` grows by 1 GiB while its `read_bytes` stays near 0 (if the pages were evicted in between, B fetches them again). This is the same sharing that lets a thousand processes use one in-memory copy of a library.

</details>

---

## 5. Durability: what `write` does not promise

`write(fd, buf, n)` returned `n`. Is the data on the disk? **No.** The kernel copied your bytes into pages of the page cache, marked those pages **dirty**, and returned; a *flusher* thread writes dirty pages back later (by default when they are about 30 seconds old or when too much memory is dirty: I02 [3.6](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#36-the-write-path-writeback-and-fsync) has the thresholds and the full dirty-page life cycle). If the machine loses power in between, the data are gone. That is why `write` is fast and why a program that needs a promise must ask for one: **`fsync(fd)`** blocks until the file's data, and the metadata needed to find them, have been handed to the device and acknowledged (this assumes the device keeps its promise to flush; the traps below return to that).

```mermaid
sequenceDiagram
    participant W as writer process
    participant C as page cache (RAM)
    participant F as flusher thread
    participant D as device
    W->>C: write(): copy bytes in, mark page dirty
    C-->>W: returns n at once (not durable)
    Note over C,D: crash here: the bytes are lost
    alt the process asks
        W->>C: fsync(fd)
        C->>D: write the dirty pages, then the metadata (journal commit, L10)
        D-->>C: acknowledged
        C-->>W: returns 0 (durable)
    else nobody asks
        F->>D: write back when pages are old or memory is dirty
    end
```

**How to read this diagram.** The first two arrows are everything `write` does: a memory copy and a flag. After that the bytes are visible to every reader (they read the same cached page) but exist only in RAM, which the note marks as the crash window. The `alt` shows the two ways out: the process insists with `fsync` and *waits*, or the flusher gets to it eventually. The thing to notice is that **visibility and durability are different properties**: another process sees the new bytes immediately; a power cut may still lose them.

What does insisting cost? [`durability_cost.py`](../labs/lab6/durability_cost.py) appends 128 bytes 200 times in three ways, then overwrites 512 bytes inside a preallocated file:

```text
write only (128 B append)                1.5 us per call
write + fsync                         5685.8 us per call
write + fdatasync                     6224.8 us per call
fsync is 3,834x the cost of the bare write
overwrite 512 B, round 1: fsync  7257.2 us   fdatasync  3160.3 us
overwrite 512 B, round 2: fsync  7605.6 us   fdatasync  4016.8 us
```

(An earlier run of the same script on the same machine gave 1.7 µs, 1,966 µs and 1,176 times; I02 measured 2.2 µs against 2,250 µs. The spread between runs is large because the virtual disk shares the host; the *ratio*, three orders of magnitude, is stable.) A bare `write` costs about a microsecond and a half. The same write made durable costs thousands of times more, because `fsync` is a round trip to a device, including a journal commit (L10). Two refinements follow from the numbers:

| Call | Flushes | Use it when |
| --- | --- | --- |
| `write` | nothing; data are in cache | the data can be regenerated, or loss of the last seconds is acceptable |
| `fsync(fd)` | the file's data **and** all its metadata | you must be able to read the file back after a crash |
| `fdatasync(fd)` | the data and only the metadata needed to read them back (for example the new size) | you overwrite already-allocated blocks: only timestamps change, so there is less to flush (3,160 and 4,017 µs against 7,257 and 7,606 µs above) |
| `fsync` on the **directory** | the directory's entries: the file's *name* | you created, renamed or removed a file and the name must survive |

The `append` rows show `fdatasync` buying nothing: an append changes the file size, and the size is metadata needed to read the data back. That is why write-ahead logs often **preallocate** their segments, fill them once, and then overwrite: the size never changes and `fdatasync` suffices (I02 measures the same effect in [3.6](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#36-the-write-path-writeback-and-fsync)). Challenge 5 shows the other standard remedy, batching commits.

Three traps, each detailed in I02 [7.2](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#72-fsync-surprises--the-list): `fsync` on a file does **not** make its *name* durable (the directory entry lives in the directory); a failed `fsync` is reported **once**, so retrying and getting 0 proves nothing (treat `EIO` as data loss); and `O_DIRECT` skips the *kernel's* cache but is not a flush (the device may have its own volatile cache). L10 uses all three to build a safe file update.

---

🔬 **Section Challenge — Durability**

**Challenge 5 (Calculation):** A service must make each of its transactions durable. One `fsync` takes 5,685.8 µs in the measurement above. (a) What is the ceiling for one thread, in transactions per second? (b) With group commit and 20 transactions per `fsync`, what is the ceiling, assuming the flush time does not change? (c) What did you give up?

<details><summary>Answer</summary>

(a) 1,000,000 / 5,685.8 ≈ **176 per second**. (b) 20 × 176 ≈ **3,500 per second**. (c) Nothing about durability: every transaction is still on the device when it is acknowledged. What grows is **latency** for an individual transaction (it waits for the batch to form and for the shared flush) and code complexity. Weaker settings (`O_DIRECT` alone, "async commit", skipping the flush) would raise the number by removing the promise, which is a different trade.

</details>

**Challenge 6 (Reasoning):** A program writes a file, calls `fsync(fd)`, closes it, and the machine crashes. After reboot the *file is missing* from its directory. How is that possible?

<details><summary>Answer</summary>

The file's **data and inode** were made durable, but the **directory entry** naming it is a change to a different object, the directory, and `fsync` on the file does not promise to flush it. The data may exist only as an inode that no directory entry names. The fix is to `fsync` the **directory** after creating or renaming the file. In practice some file systems flush a new file's entry with its data; the portable contract does not say so, and Lab 6's grader checks for the directory `fsync` for that reason.

</details>

---

## 6. Deleted, but still there

One more consequence of "names are not files". `rm` calls `unlink`, which removes a *name* and decrements the link count. The inode and its blocks are freed only when the count is zero **and nothing else refers to it**: no open file description, and no memory mapping of the file. A process that keeps a file open after it was deleted therefore keeps its space. [`deleted_open.py`](../labs/lab6/deleted_open.py) starts a "service" that writes a 64 MiB log and holds it open, deletes the file, and then recovers the space *through the service's own descriptor*:

```text
service has written the log        file system used =    4719.5 MiB   files in directory: ['app.log']
after rm app.log (and sync)        file system used =    4719.5 MiB   files in directory: []
/proc/PID/fd/5 -> app.log (deleted)   (inode 14324, links 0, size 64 MiB)
after truncating via /proc         file system used =    4655.5 MiB   files in directory: []
space returned to the file system: 64.0 MiB while the service keeps running
```

After `rm` the directory is empty but the used space did not move: this is the classic "`df` says full, `du` finds nothing" incident. The symbolic link `/proc/PID/fd/5` still reaches the inode, marked `(deleted)`, with link count 0. Opening it with `O_TRUNC` empties the inode (the descriptor of the service stays valid) and 64 MiB came back. Lab 6, Task B, builds the scanner that finds such files for every process. I02 [3.9](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#39-deleting-a-file-does-not-free-its-space--and-what-actually-does) measures the same with `lsof +L1` and shows the triage flowchart for full-disk alarms in [Part 7](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#part-7-how-it-fails--and-how-to-diagnose-each).

---

## 7. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| `df` full, `du` small, deleting a log freed nothing | Deleted file still open | `ls -l /proc/*/fd \| grep deleted`; `lsof +L1` | Truncate through `/proc/PID/fd/N`, restart the holder, fix rotation |
| Config reload ignores the new file | Descriptor still on the old inode after a rename-based update | Compare `stat -c %i path` with `stat -L -c %i /proc/PID/fd/N` | Re-`open` the path on reload |
| `Too many open files` | Descriptor leak or too low a limit | `ls /proc/PID/fd \| wc -l`; `grep files /proc/PID/limits` | Fix the leak; raise the limit for the service |
| File empty or old after a crash although `write` succeeded | No `fsync`, or `fsync` without the directory | Trace the calls (`strace -e trace=openat,fsync,rename`); Lab 6 Task A | Safe-update recipe (L10) |
| Benchmark "faster the second time" | Page cache | `read_bytes` in `/proc/PID/io` near 0 | Evict, `O_DIRECT`, or a file larger than RAM; say which you measured |


## Common misconceptions

| Tempting idea | What is true |
| --- | --- |
| "`rm` deletes the file's data." | `rm` removes one name. The data go when no name and nothing else refers to them (sections 1 and 6). |
| "The same calls mean the same behaviour." | `/proc/version` has `st_size` 0 and still reads 166 bytes (section 3). |
| "Little free memory means the machine is short of memory." | Spare RAM holds cached file pages, and clean ones are dropped when a program needs room. Read `available` (section 4). |
| "After `fsync` returns, the new file will be there after a crash." | Its data are safe, but its name lives in the directory, which the file's `fsync` does not promise to flush (section 5). |

## Key terms

| Term | Meaning |
| --- | --- |
| **Inode** | the record of one file: size, owner, link count, where its bytes are |
| **Open file description** | the object `open` creates; it holds the offset and flags |
| **VFS** | the kernel layer that gives every file system the same set of operations |
| **Page cache** | file contents kept in spare memory, shared by all processes |
| **Dirty page** | a cached page changed by `write` and not yet written to the device |
| **Readahead** | fetching the pages after the one asked for, in case they come next |

## 8. The lecture on one page

- Hard link `b.txt` shared inode 14299 with `a.txt`; after `rm a.txt` it still read `hello inode`, and the symbolic link dangled.
- After `dup` a 3-byte read continued (`e1\n`, offset 6); a second `open` read `lin` again; a child's 2-byte read moved its parent's offset from 6 to 8.
- A cold 256 MiB read fetched 256 MiB; the warm read fetched 0 and ran 4.5 times faster.
- `write` took 1.5 microseconds, `write` plus `fsync` 5,685.8.
- A deleted but open 64 MiB log kept its space until truncated through `/proc`.

## Self-test

Close the lecture. Do each task on paper, then open the answers. If one goes wrong, go back to the section in parentheses.

1. A shell runs `( echo one; echo two ) > a.txt`, then `echo one > b.txt; echo two > b.txt`. What do `a.txt` and `b.txt` contain, and why do they differ? (2)
2. `a` has a hard link `b` and a symbolic link `c` (`ln -s a c`). Both contain `old`. You run `rm a; echo new > a`. What do `cat b` and `cat c` print? What would `cat c` do if you had run `mv a x` instead? (1)
3. Three programs each read 100 MiB of one file. Their `/proc/PID/io` deltas are: P1 `rchar +100 MiB`, `read_bytes +100 MiB`; P2 `rchar +100 MiB`, `read_bytes +0`; P3 `rchar +0`, `read_bytes +100 MiB`. Say what each program most likely did. (4)
4. A program appends a record and calls `fdatasync`. A colleague says the record can vanish in a crash, because `fdatasync` skips metadata. Is that right? What does `fdatasync` save on an overwrite that `fsync` does not? (5)

<details><summary>Answers with reasons</summary>

1. `a.txt` holds `one\ntwo\n`: the shell opened the file once, both `echo` commands share that description, and its offset moves on from the first to the second. `b.txt` holds only `two\n`: each redirection is a new `open` with `O_TRUNC`, so a new offset 0 and an emptied file. (Run here: the same.)
2. `cat b` prints `old`: `rm a` leaves the inode alive through `b`, and `echo new > a` makes a new file. `cat c` prints `new`: a symbolic link holds the text `a` and looks the path up each time. After `mv a x`, `cat c` fails with "No such file or directory" and `b` still reads. (Run here: the same.)
3. P1 read from the device (cold cache). P2 read from the cache: the pages were loaded earlier, perhaps by another process. P3 did not use `read`: `rchar` counts only bytes `read` calls return, so it most likely touched a `mmap` mapping. A 64 MiB mapping with every page touched gave `rchar +0`, `read_bytes +64 MiB` here.
4. The colleague is wrong. An append changes the file size, which is needed to read the data back, so `fdatasync` flushes it and the record survives; it just costs about as much as `fsync`. The saving comes on an overwrite of existing blocks, where only timestamps change: 3,160 against 7,257 microseconds.

</details>

If all four are right, do [Lab 6](../labs/LAB6_Files_Durability_And_Storage.md).

**Next:** L10 opens the file system itself: how inodes, bitmaps and directories are laid out on a disk, why one append can be interrupted into an inconsistent state, how journaling prevents it, and the application-level recipe (temp file, `fsync`, `rename`, directory `fsync`) that builds on this lecture.

## Reading

- OSTEP Ch 39 *Files and Directories* (before Lab 6).
- [I02](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md) sections 3.1, 3.3, 3.4, 3.5 and 3.6, in that order, after this lecture.

Chapter numbers and titles were checked against the OSTEP page (version 1.10); the contents summaries in this lecture are this course's own, not the book's.
