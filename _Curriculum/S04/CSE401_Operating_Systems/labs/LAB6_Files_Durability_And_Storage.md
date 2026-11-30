> **Navigation**: [← B3-OS syllabus](../README.md) · Weeks 9–11 · Lectures: [L09](../lectures/L09_Files_Descriptors_The_VFS_And_The_Page_Cache.md), [L10](../lectures/L10_File_System_Implementation_And_Crash_Consistency.md), [L11](../lectures/L11_IO_Devices_Interrupts_And_Storage.md) · Exercises: [Sheet 5](../exercises/SHEET5_Files_Storage_And_IO.md)

# Lab 6 — Files, Durability and Storage

| | |
| --- | --- |
| **Goal** | Watch the three tables behind a file descriptor, measure the page cache and the price of `fsync`, enumerate what a crash can leave behind, and then write three small pieces of storage code: a crash-safe file replace, a scanner for deleted-but-open files, and a RAID 5 rebuild. |
| **Outcomes tested** | B3-OS outcomes 8 and 9 |
| **Time** | about 5 hours |
| **Environment** | Linux or WSL2 Ubuntu 24.04, Python 3.12, `taskset`. Steps 4 and 7 also use `filefrag` and `mke2fs`/`dumpe2fs`/`debugfs` (package `e2fsprogs`, installed by default on Ubuntu); the steps that need them say so. Nothing to download. Work in a directory on a **real Linux file system** (your home directory in WSL, not `/mnt/c`): the file-system behaviour you measure is not the same on a Windows drive mounted into WSL. |
| **Files** | Everything is in [`lab6/`](lab6/): the demonstration scripts `fd_tables.py`, `links_demo.py`, `vfs_same_calls.py`, `pagecache.py`, `durability_cost.py`, `deleted_open.py`, `inode_math.py`, `alloc_demo.py`, `frag_real.py`, `ext4_layout.sh`, `crash_model.py`, `recipe_model.py`, `safe_update.py`, `io_model.py`, `irq_delta.py`, `hdd_access.py`, `seq_vs_random.py`, `ssd_model.py`, `raid5.py`, `latency_ladder.py`, your starter `lab6_student.py` and the checker `check_lab6.py` |
| **Graded by** | `python3 check_lab6.py lab6_student.py` must print `RESULT: ALL PASS` (exit code 0) |
| **Verified on** | WSL2 Ubuntu 24.04, kernel 6.6.87, Python 3.12.3, 12 logical CPUs, ext4 root on a virtual disk. Counts, file contents and offsets must match; timings on your machine will differ, sometimes by a factor of two between runs. Real power-loss behaviour, `mdadm` arrays and anything that needs root are **not verified here**. |

## Setup

From this course's `labs/` folder (in WSL the repository is under `/mnt/<drive>/...`):

```bash
cp -r lab6 ~/os-lab6 && cd ~/os-lab6
python3 --version        # expected: Python 3.12.x (3.10 or newer works; the reference uses str.removesuffix, which needs 3.9)
df -T .                  # expected: ext4 (or xfs, btrfs): NOT 9p or drvfs
```

## Step 1 — Predict, then run: offsets across `dup`, `fork` and a second `open`

A file holds `line1`, `line2`, `line3` (18 bytes). Descriptor A reads 3 bytes. Descriptor B is `dup(A)` and reads 3 bytes. Descriptor C is a second `open` of the same path and reads 3 bytes. **Write down** the three byte strings and the offset of A afterwards. Then a child process reads 2 bytes through the inherited descriptor A: what is the parent's offset now? Then run:

```bash
python3 fd_tables.py
```

**Expected shape:**

```text
-- dup shares the offset, a second open() does not
read 3 via fd :       b'lin'
read 3 via dup:       b'e1\n'
read 3 via 2nd open:  b'lin'
fdinfo fd       pos=6 ino=12081
fdinfo dup      pos=6 ino=12081
fdinfo 2nd open pos=3 ino=12081
-- fork shares the open file description too
parent offset before child read: 6, after child read 2 bytes: 8
-- two children each write the line hi once
inherited descriptor:       b'hi\nhi\n'
each opens the path itself: b'hi\n'
each opens with O_APPEND:   b'hi\nhi\n'
```

**Check:** your prediction matched, and you can say in one sentence which of the three tables holds the offset. The inode number is the same in all three `fdinfo` lines: why? (Inode numbers differ on your machine.) Also run `python3 links_demo.py` and `python3 vfs_same_calls.py` and relate each line to L09 Sections 1 and 3.

## Step 2 — The page cache, cold and warm

**Predict:** reading a 256 MiB file twice, how many bytes will the *second* read take from the device? Run:

```bash
python3 pagecache.py 256
```

**Expected shape** (reference machine; your times differ):

```text
after write + fsync                resident  65536/65536 pages (100%)
after posix_fadvise(DONTNEED)      resident      0/65536 pages (  0%)
read #1 (cold):   227.7 ms =    1124 MiB/s   rchar +256 MiB, read_bytes +256 MiB
  after #1                         resident  65536/65536 pages (100%)
read #2 (warm):    50.9 ms =    5034 MiB/s   rchar +256 MiB, read_bytes +0 MiB
  after #2                         resident  65536/65536 pages (100%)
```

**Check:** `read_bytes` is about 256 MiB for read 1 and **0** for read 2. Why did the script call `fsync` before evicting? (Only clean pages can be dropped.)

## Step 3 — What durability costs

**Predict** the ratio between one `write` and one `write` followed by `fsync` of the same 128 bytes (order of magnitude: 10×, 100×, 1,000× or 10,000×?). Run:

```bash
python3 durability_cost.py
```

**Expected shape:**

```text
write only (128 B append)                1.5 us per call
write + fsync                         5685.8 us per call
write + fdatasync                     6224.8 us per call
fsync is 3,834x the cost of the bare write
overwrite 512 B, round 1: fsync  7257.2 us   fdatasync  3160.3 us
overwrite 512 B, round 2: fsync  7605.6 us   fdatasync  4016.8 us
```

**Check:** the ratio is in the thousands, and in the overwrite rows `fdatasync` is clearly cheaper than `fsync`, while in the append rows it is not. State why (L09 Section 5). Compute the commits per second a single thread can reach with your own `write + fsync` figure.

## Step 4 — Deleted, but still holding its space

**Predict:** a process holds a 64 MiB log open and you `rm` it. How much does the file system's *used* space change? Then you truncate it through `/proc`: how much does it change? Run:

```bash
python3 deleted_open.py
```

**Expected shape:**

```text
service has written the log        file system used =    4719.5 MiB   files in directory: ['app.log']
after rm app.log (and sync)        file system used =    4719.5 MiB   files in directory: []
/proc/PID/fd/5 -> app.log (deleted)   (inode 14324, links 0, size 64 MiB)
after truncating via /proc         file system used =    4655.5 MiB   files in directory: []
space returned to the file system: 64.0 MiB while the service keeps running
```

**Check:** the used space did not move after `rm` and fell by 64 MiB after the truncate. The "used" figure and descriptor number depend on your machine and its other files, but the 64.0 MiB must match. Task B below builds the scanner that finds such files in every process. Optional: run `bash ext4_layout.sh`, `python3 inode_math.py`, `python3 alloc_demo.py` and `python3 frag_real.py` (the last two need `filefrag`) and compare with L10 Sections 1 and 2.

## Step 5 — What can a crash leave? Predict, then enumerate

An append changes the bitmap, the inode and the data block. **Predict:** of the 8 subsets of those three writes that may reach the disk, how many leave a correct file system, and which writes made first would remove every bad state? Then:

```bash
python3 crash_model.py
```

**Expected:** part 1 prints eight lines and the summary `{'old file': 2, 'LEAK': 2, 'DANGLING': 2, 'GARBAGE': 1, 'new file': 1}`; part 2 prints `{'old file': 16, 'GARBAGE': 4, 'new file': 4}` for writeback mode, `{'old file': 9, 'new file': 4}` for ordered mode and `{'old file': 16, 'new file': 8}` for data journaling; part 6 shows `['old file', 'LEAK', 'new file']` for the order data, bitmap, inode. Then the application-level version:

```bash
python3 recipe_model.py
```

**Expected:**

```text
variant                            outcomes at any crash point    after it returns     atomic? durable?
A  open(target, 'w'); write        EMPTY,NEW,OLD,PARTIAL          EMPTY,NEW,OLD,PARTIAL NO      NO
B  write tmp; rename               EMPTY,NEW,OLD,PARTIAL          EMPTY,NEW,OLD,PARTIAL NO      NO
C  write tmp; fsync tmp; rename    NEW,OLD                        NEW,OLD              yes     NO
D  C, then fsync(directory)        NEW,OLD                        NEW                  yes     yes
```

**Check:** you can say which single step turns B into C and which turns C into D, and what each prevents.

## Step 6 — The safe-update recipe, traced, and a concurrent reader

```bash
python3 safe_update.py trace
python3 safe_update.py readers
```

**Predict** before the second command: while a writer replaces a 4 MiB file 40 times, a reader process opens and reads it in a loop. How many torn or empty reads will it see with an in-place rewrite, and how many with the recipe? **Expected shape:**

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
in place (open 'wb')   reader saw old=  162 new=    4  torn or missing=4663
temp file + rename     reader saw old= 1186 new= 1039  torn or missing=0
```

**Check:** the recipe's torn count is exactly 0 and the in-place count is large (thousands here, hundreds or thousands on yours). The second `open` in the trace is the directory (its `fsync` is the last durable step).

## Step 7 — Storage: devices, disks, SSDs, RAID

Run each, and before each write down your prediction:

```bash
python3 io_model.py          # where does polling stop being worth it?
python3 hdd_access.py        # how much slower is a random 4 KiB read on a 7,200 rpm disk?
python3 ssd_model.py         # write amplification at 7% and 30% spare capacity (5 to 15 s)
python3 raid5.py             # parity, rebuild, small-write cost
```

**Check against L11:** `io_model.py` ends with the crossover at 5.0 µs and "DMA wins above N = 7000 bytes"; `hdd_access.py` prints 12.194 ms and 82 IOPS for 4 KiB on the 7,200 rpm disk and `447x`; `ssd_model.py` shows sequential 1.00 and, at 7% spare, random about 10.9; `raid5.py` prints `matches` for each of the four lost disks. Then measure *your* machine:

```bash
python3 seq_vs_random.py 256       # takes a minute or two
python3 irq_delta.py
python3 latency_ladder.py
```

**Expected shape** (reference machine, a virtual disk; yours will differ in absolute numbers):

```text
device 8:48  rotational=1  scheduler=[none] mq-deadline kyber  read_ahead_kb=128  file 256 MiB
sequential, 1 MiB reads, buffered     260.2 ms    1031.7 MB/s       4.0 us per 4 KiB  block-layer reads    256  avg  1024.0 KiB each
sequential, 4 KiB reads, buffered    1084.5 ms     247.5 MB/s      16.5 us per 4 KiB  block-layer reads   2054  avg   127.6 KiB each
random 4 KiB reads, buffered         7559.7 ms      10.8 MB/s     378.0 us per 4 KiB  block-layer reads  17346  avg     4.2 KiB each
random 4 KiB, readahead off          8341.9 ms       9.8 MB/s     417.1 us per 4 KiB  block-layer reads  17265  avg     4.0 KiB each
sequential 4 KiB, O_DIRECT           6727.2 ms      12.2 MB/s     336.4 us per 4 KiB  block-layer reads  20000  avg     4.0 KiB each
random 4 KiB, O_DIRECT               9213.4 ms       8.9 MB/s     460.7 us per 4 KiB  block-layer reads  20000  avg     4.0 KiB each
```

**Check:** the "block-layer reads" column rises from 256 to about 2,000 to about 17,000 as the access gets less friendly; the two `O_DIRECT` rows are within a small factor of each other on a virtual disk (and would differ by hundreds on a hard disk). On a physical disk the `rotational` flag, and the sequential/random gap, will tell a different story: write down what you see and **say what kind of device you measured**. In `irq_delta.py` the interrupt counter of the disk's completion interrupt should rise by about one per block-layer request.

## Step 8 — Graded tasks: three pieces of storage code

Open `lab6_student.py` and implement, using only the standard library (`os`, `stat`):

**Task A: `atomic_write(path, data)`.** Replace the file at `path` with the bytes `data` such that a crash at any moment leaves the old or the new content and never a mix, a reader that opens the file concurrently never sees a partial file, and when the function returns the new content is durable. No temporary file may remain, **also when something fails**. Hints, in the order you will need them: a temporary name in the **same directory** (`os.open` with `O_CREAT | O_EXCL`; why not `tempfile` in `/tmp`?); `os.write` may write less than you asked, so loop; `os.fsync(fd)` **before** you close and rename; `os.rename`; then open the directory and `os.fsync` it; wrap the first part in `try/except BaseException` that removes the temp file and re-raises. A relative `path` such as `"out.json"` has no directory part: use `os.path.abspath`. **Predict before you run:** the checker also wraps `os.fsync` and `os.rename` to record the order of calls, and checks the file's *size at the moment of the `fsync`*. What common bug does that last check catch? (A buffered `f.write(data)` followed by `os.fsync(f.fileno())` with no `f.flush()`: the bytes are still in Python's buffer.)

**Task B: `find_deleted_open_files()`.** Walk `/proc/<pid>/fd/<n>` and return a list of `(pid, fd, path, size)` for every regular file whose link count is 0 but that some process holds open. `path` is the name without the ` (deleted)` suffix. Hints: `os.listdir("/proc")` and keep the digits; `os.readlink` gives the target text; **`os.stat` on the `/proc/.../fd/N` path follows the link to the inode itself**, so `st_nlink` and `st_size` are the real ones; you will meet processes you may not inspect (`PermissionError`) and processes that exit during the scan (`FileNotFoundError`): skip them silently. Do not decide "deleted" from the text of the link alone: a file whose name happens to end in ` (deleted)` is not deleted.

**Task C: `raid5_rebuild(blocks)`.** `blocks` is the list of data and parity blocks (equal-length `bytes`) of one stripe with exactly one entry `None`. Return the missing block. Raise `ValueError` if the number of missing blocks is not one, or the lengths differ. Hint: XOR all the others; `int.from_bytes` and `int.to_bytes` let you XOR a whole block at once.

**Check:**

```bash
python3 check_lab6.py lab6_student.py ; echo "exit=$?"
```

**Expected when done** (the process IDs, descriptor numbers and temporary names differ):

```text
[PASS] atomic_write: new file has the right content: read back b'hello durable world'
[PASS] atomic_write: overwrite, and no temporary file left: content b'new content, longer than the old one', directory ['config.json']
[PASS] atomic_write: relative path in the current directory: content b'relative', directory ['rel.txt']
[PASS] atomic_write: data fsynced before the rename: fsync of config.json.tmp.775 before the rename; its size at that moment was 3000 of 3000 bytes
[PASS] atomic_write: renamed over the target in the same directory: rename calls: [('config.json.tmp.777', 'config.json')]
[PASS] atomic_write: directory fsynced after the rename: fsync of the directory after the rename
[PASS] atomic_write: a failure leaves the old content and no temporary file: error propagated: True, content b'old content', directory ['config.json']
[PASS] atomic_write: a concurrent reader never sees a partial file: reader saw 1625 complete files and 0 partial or missing ones
[PASS] deleted files: the deleted file is found: want (pid, fd 13, victim.log, 12345); entries of that pid: [(788, 13, '/tmp/lab6check__vjqs2_i/victim.log', 12345)]
[PASS] deleted files: live files are not reported: entries of the holder process: [(791, 13, '/tmp/lab6check_1tt0iugf/victim.log', 12345)]
[PASS] raid5_rebuild: every missing position, 3 to 7 blocks: all 25 cases rebuilt correctly
[PASS] raid5_rebuild: input unchanged, result is bytes: returned b'\x03\x04' of type bytes; input now [b'\x01\x02', None, b'\x02\x06']
[PASS] raid5_rebuild: a bad stripe raises ValueError: {'no block missing': 'ValueError', 'two blocks missing': 'ValueError', 'lengths differ': 'ValueError'}
RESULT: ALL PASS
exit=0
```

Each check runs in its own process with a 30-second limit, so a hanging implementation fails instead of hanging the checker. The checks for Task A run in a temporary directory under `/tmp`; the concurrent-reader check performs 40 durable replacements of a 2 MiB file while another process reads, so it takes a few seconds. How the checks see your code: before your module is imported, the checker replaces `os.fsync`, `os.fdatasync`, `os.rename` and `os.replace` by recording wrappers (`fdatasync` is accepted wherever `fsync` is required), and it makes the *first* `fsync` fail with an injected `EIO` in one check, to see whether your function leaves the old file and no debris.

### How the checker was tested

The grader counts only if the empty starter fails, plausible wrong implementations fail, and the reference passes. All three were run on the reference machine; the results:

| Implementation | Result | Failing checks |
| --- | --- | --- |
| The empty starter (`raise NotImplementedError`) | **13 of 13 fail** | all |
| `atomic_write` that **writes the target in place** (opens it with truncation, writes, `fsync`s) | fails 5 | data fsynced before the rename; renamed over the target; directory fsynced; failure leaves old content; **concurrent reader** (about 150 torn or empty reads in 1,600) |
| `atomic_write` that **skips the directory `fsync`** | fails 1 | directory fsynced after the rename |
| `atomic_write` that **skips the file `fsync`** | fails 2 | data fsynced before the rename; failure leaves old content (the injected error never fires) |
| `atomic_write` that uses **buffered `f.write` and `os.fsync(f.fileno())` without `flush`** | fails 1 | data fsynced before the rename (size at the `fsync` was 0 of 3000 bytes) |
| `atomic_write` that **leaves its temporary file when the write fails** | fails 1 | failure leaves old content and no temporary file |
| `atomic_write` that takes `os.path.dirname(path)` of a **relative** path | fails 1 | relative path (`FileNotFoundError: ''`) |
| A rebuild that **skips one block** (XORs all but the last) | fails 2 | every missing position; input unchanged, result is bytes |
| A rebuild that **does not validate** (no `ValueError`) | fails 1 | a bad stripe raises ValueError |
| A scanner that decides "deleted" from the **` (deleted)` suffix** instead of the link count | fails 1 | live files are not reported (a live file named `trap (deleted)` was returned) |
| A scanner that **does not skip unreadable processes** | fails 2 | both scanner checks (`PermissionError: /proc/1/fd`) |
| A scanner that reports the wrong **size** | fails 1 | the deleted file is found |
| The **reference solution** below | **13 of 13 pass**, exit code 0 | none |
| The reference under `taskset -c 0,1` (two CPUs) | **13 of 13 pass**, exit code 0 | none |
| The in-place writer under `taskset -c 0,1` | fails the same 5 | the concurrent reader saw about 180 torn or empty reads in 1,640 |

Note for Task B: the reference reports **every** regular file with link count 0 that a process holds open, including anonymous `memfd:` files (they show as `/memfd:name (deleted)`), so a machine running programs that use `memfd_create` may list extra rows. They are correct answers: the same space accounting applies.

<details><summary>Reference solution (open only after your checker passes or after a real attempt)</summary>

```python
import os, stat


def atomic_write(path, data):
    path = os.path.abspath(path)                       # a relative name such as "out.json" has no directory part
    directory = os.path.dirname(path)
    tmp = f"{path}.tmp.{os.getpid()}"                  # same directory => same file system => rename is atomic
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644)
    try:
        try:
            view = memoryview(data)
            while view:                                # os.write may write less than asked
                view = view[os.write(fd, view):]
            os.fsync(fd)                               # the bytes are durable BEFORE the name points at them
        finally:
            os.close(fd)
        os.rename(tmp, path)                           # atomic switch from the old file to the new one
    except BaseException:
        try:
            os.unlink(tmp)                             # failure: leave the old file, remove our temporary
        except FileNotFoundError:
            pass
        raise
    dfd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(dfd)                                  # the rename is a change to the DIRECTORY: make it durable
    finally:
        os.close(dfd)


def find_deleted_open_files():
    found = []
    for name in os.listdir("/proc"):
        if not name.isdigit():
            continue
        fd_dir = f"/proc/{name}/fd"
        try:
            fds = os.listdir(fd_dir)
        except OSError:                                # not ours to inspect, or the process just exited
            continue
        for fd in fds:
            link = f"{fd_dir}/{fd}"
            try:
                target = os.readlink(link)
                st = os.stat(link)                     # follows the magic link to the inode itself
            except OSError:
                continue
            if stat.S_ISREG(st.st_mode) and st.st_nlink == 0:
                found.append((int(name), int(fd), target.removesuffix(" (deleted)"), st.st_size))
    return found


def raid5_rebuild(blocks):
    missing = [i for i, b in enumerate(blocks) if b is None]
    present = [b for b in blocks if b is not None]
    if len(missing) != 1 or not present or len({len(b) for b in present}) != 1:
        raise ValueError("need exactly one missing block and equal block lengths")
    n = len(present[0])
    acc = 0
    for b in present:
        acc ^= int.from_bytes(b, "big")                # XOR whole blocks at once
    return acc.to_bytes(n, "big")
```

**Why it is correct.** *Task A:* the new bytes go to a fresh name in the same directory, so any crash before the `rename` leaves the old file whole. `fsync` on the temporary file comes **before** the `rename`, so the name never points at data that are not durable (no empty file after a crash). The `rename` replaces the target in one atomic step, so a concurrent reader opens either the old inode or the new one. The directory `fsync` after it makes the rename itself durable, so when the function returns the update cannot be undone by a crash. If anything fails before the rename, the handler removes the temporary file and re-raises, leaving the old file untouched; `O_EXCL` and the process ID in the name keep two writers from sharing a temporary. *Task B:* the link target text only *suggests* deletion; `os.stat` through the descriptor gives the inode's real `st_nlink`, which is 0 exactly when no name is left, and `st_size` is the size of the held inode. Errors from other users' processes and from processes that vanish are expected and skipped. *Task C:* XOR is its own inverse and the XOR of a whole stripe is zero, so the missing block is the XOR of all the others, whether it was data or parity.

</details>

## Questions for your lab notes

1. In Step 1 the second `open` showed the same inode number but a different offset. Which object was created by that `open` and not by `dup`?
2. In Step 3, how many commits per second can one thread on your machine do with `write` + `fsync`, and how would group commit change it without weakening the promise?
3. Remove the `os.fsync(fd)` before the `rename` from your Task A and run the checker. Which checks fail, and which still pass? What does that tell you about testing crash safety by running the program?
4. In Task B, change `st.st_nlink == 0` to a test on the ` (deleted)` text. Which check fails and why is the text not enough?
5. From Step 7: what kind of device did `seq_vs_random.py` measure on your machine, and what is your evidence (the `rotational` flag, the request counts, the sequential versus random ratio under `O_DIRECT`)?
6. RAID 5 with 4 disks loses one disk; a second disk fails during the rebuild. What is lost? Why would four disks arranged as two mirrored pairs have survived some second failures but not others?

## Clean-up

```bash
cd ~ && rm -rf ~/os-lab6
```

(The scripts write their temporary files under `/tmp` in directories named `lab6_*` and `lab6check_*`; remove any that remain with `rm -rf /tmp/lab6_* /tmp/lab6check_*`.)
