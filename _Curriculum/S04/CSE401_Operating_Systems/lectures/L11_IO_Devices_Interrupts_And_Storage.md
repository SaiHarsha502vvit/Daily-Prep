> **Navigation**: [← B3-OS syllabus](../README.md) · Week 11 · Previous: [L10](L10_File_System_Implementation_And_Crash_Consistency.md) · Next: [L12 Isolation](L12_Isolation_Virtual_Machines_And_Containers.md) · Lab: [Lab 6](../labs/LAB6_Files_Durability_And_Storage.md) · Exercises: [Sheet 5](../exercises/SHEET5_Files_Storage_And_IO.md)

# L11 — I/O Devices, Interrupts and Storage

| | |
| --- | --- |
| **Learning outcomes** | After this lecture you can (1) derive from a cost model when polling, interrupts or DMA is the right way to talk to a device; (2) trace a block read from the system call through the block layer and driver to the completion interrupt; (3) compute the access time of a hard disk from RPM, seek time and transfer rate, and compare scheduling orders; (4) explain erase-before-write, garbage collection, write amplification and wear levelling, and say why random writes hurt an SSD; (5) measure sequential and random reads with the page cache out of the way and interpret the result without over-claiming; (6) compute RAID 0, 1 and 5 capacity and fault tolerance, rebuild a lost block with XOR, and explain the small-write penalty; (7) place an I/O operation on the latency ladder using measured numbers. |
| **Prerequisites** | L01 (interrupts, system calls); L04 (spin versus block); L09 (page cache, `fsync`); L10 (write ordering) |
| **Reading** | OSTEP Ch 36 *I/O Devices*, Ch 37 *Hard Disk Drives*, Ch 38 *RAID* |
| **Time** | 2 hours lecture, 3 hours reading |
| **Verified on** | WSL2 Ubuntu 24.04 (kernel 6.6.87), Python 3.12.3, 12 logical CPUs. The scripts are in [`../labs/lab6/`](../labs/lab6/). **The "disk" here is a virtual disk** (`/sys/block/sdd/device/model` says `Virtual Disk`) stored in a file on the Windows host, which has its own caches, so every device timing below describes *this virtual machine*, not an SSD or a hard disk. Timings come from one recorded run and vary by a factor of two between runs; counts, ratios and the arithmetic models are exact. Anything that needs a real disk, a second disk or root (`blktrace`, RAID assembly with `mdadm`, SMART data) is **not verified here**. |

---

## 1. How the CPU talks to a device

A device is a small computer with a few **registers** the CPU can read and write: a status register ("busy", "done", "error"), a command register, and data registers or buffers. The CPU reaches them in one of two ways. **Port-mapped I/O** uses special instructions (`in` and `out` on x86) with a separate address space of "ports"; **memory-mapped I/O** maps the registers into the ordinary address space, and plain loads and stores reach them (the kernel does this with caching switched off for those pages, because reading a status register twice must really read it twice). You can see what the kernel has registered on this machine (the addresses are shown as zero to a non-root user, and these are the emulated devices of a virtual machine):

```text
0000-0000 : dma1
0000-0000 : pic1
0000-0000 : timer0
0000-0000 : timer1
0000-0000 : keyboard
```

Whichever way the registers are reached, one question remains: **how does the CPU find out that the device has finished?** Three answers, and the right one follows from a cost model.

**Polling.** The CPU reads the status register in a loop until it says "done". Cost per request: the whole wait, `L`, of CPU time. **Interrupts.** The CPU starts the request and does other work; when the device finishes it raises an interrupt, the CPU saves its state and runs a handler (L01). Cost per request: one interrupt, `C` (entry, handler, waking the waiting thread, switching back), during which the CPU does useful work for others in the meantime. Polling is cheaper exactly when `L < C`, which is L04's rule for spinning versus blocking again. **DMA** (direct memory access): moving the *data* is a separate cost. With **programmed I/O** the CPU copies every byte between the device and memory; with DMA the CPU writes a descriptor (address, length) to the device, the device moves the data into memory by itself, and one interrupt announces the end. Cost: a fixed setup plus one interrupt, independent of the size. [`io_model.py`](../labs/lab6/io_model.py) puts numbers on this, using **rough orders of magnitude that are model parameters, not measurements** (one interrupt `C` = 5 µs, programmed copy 1 ns per byte, DMA setup 2 µs):

```text
1. waiting for a device that needs L microseconds: CPU time spent per request
    device latency L      polling    interrupt   winner
fast NVMe-class 1 us        1.0us        5.0us   polling
      NVMe SSD 10 us       10.0us        5.0us   interrupt
     SATA SSD 100 us      100.0us        5.0us   interrupt
     hard disk 10 ms    10000.0us        5.0us   interrupt
crossover at L = 5.0 us: wait shorter than the interrupt cost -> spin; longer -> sleep (the same rule as L04's spin-or-block)

2. moving N bytes: the CPU copies (programmed I/O) or the device writes memory itself (DMA)
         N   PIO CPU time   DMA CPU time
        64          0.1us          7.0us
       512          0.5us          7.0us
      4096          4.1us          7.0us
     65536         65.5us          7.0us
   1048576       1048.6us          7.0us
DMA wins above N = 7000 bytes with these parameters
```

Read the two tables as two independent decisions. For a hard disk (10 ms) a polling CPU would waste two thousand times what an interrupt costs, so disks always use interrupts. For a device that answers in about a microsecond, the interrupt costs more than the wait, so very fast storage and networking use polling or a hybrid: poll briefly, then fall back to interrupts. For the data itself, the programmed copy of one 64-byte message costs almost nothing but a 1 MiB block costs a millisecond of CPU, so bulk devices use DMA. The exact crossover (about 7 KB here) depends on the parameters; the shape does not.

There is a third effect that the single-request model hides. If events arrive very fast, the interrupt cost is paid for every one:

```text
3. interrupt storm: how many interrupts per second before interrupts alone eat one core?
200,000 interrupts per second at 5.0 us each
   1 Gb/s of minimum-size frames =   1.49 million packets/s -> one interrupt per packet would need     7.4 cores
  10 Gb/s of minimum-size frames =  14.88 million packets/s -> one interrupt per packet would need    74.4 cores
 100 Gb/s of minimum-size frames = 148.81 million packets/s -> one interrupt per packet would need   744.0 cores
so fast network cards interrupt once, then the driver POLLS until the queue is empty (Linux calls this NAPI).
```

So the answer is not "interrupts are better": at a low event rate they let the CPU do other work, and at a high rate they are the problem, which is why busy network cards switch to polling under load.

```mermaid
sequenceDiagram
    participant T as thread
    participant K as kernel driver
    participant D as device
    participant M as memory
    T->>K: read request (system call)
    K->>D: program registers: block number, memory address, length
    K->>T: block the thread, run another one
    D->>M: DMA: copy the data into memory (no CPU involved)
    D->>K: interrupt: request complete
    K->>T: wake the thread (it becomes runnable)
    T->>M: continue and use the data
```

**How to read this diagram.** Time runs downward. The kernel gives the device an address and a length, then does something else (the thread sleeps and another runs): that is the interrupt-driven half. The device then moves the bytes into memory without the CPU: that is the DMA half. The only CPU involvement after the setup is one interrupt at the end. The thing to notice is the **order of the last three arrows**: data first, interrupt second, wake-up third; a thread that was woken before the data arrived would read stale memory.

On the virtual disk this is measurable. [`irq_delta.py`](../labs/lab6/irq_delta.py) reads a cold 128 MiB file in two ways and compares the interrupt counters in `/proc/interrupts` with the block layer's request counter:

```text
sequential read, 1 MiB per call: 128 block-layer read requests; busiest interrupt lines:
    IRQ  HYP: +   133 interrupts  (Hypervisor callback interrupts)
    IRQ  CAL: +   105 interrupts  (Function call interrupts)
    IRQ  HVS: +    36 interrupts  (Hyper-V stimer0 interrupts)
5,000 random 4 KiB reads with O_DIRECT: 5000 block-layer read requests; busiest interrupt lines:
    IRQ  CAL: +  5039 interrupts  (Function call interrupts)
    IRQ  HYP: +  5001 interrupts  (Hypervisor callback interrupts)
    IRQ  HVS: +    95 interrupts  (Hyper-V stimer0 interrupts)
```

One hypervisor interrupt (`HYP`, how this virtual disk signals completion) per request: 128 requests, 133 interrupts; 5,000 requests, 5,001 interrupts. The `CAL` line counts inter-processor interrupts, the kernel poking another CPU, which here mirrors the request count in the random case (waking the thread that waits on another core); the timer line is background. The point to take away is **one interrupt per I/O completion**, and that the number of I/Os, not the number of bytes, decides how many interrupts you pay for.

---

## 2. Drivers and the block layer

Between the file system and the device sit two layers whose jobs you can now state. A **device driver** is the code that knows one device's registers and protocol: it turns a generic request ("read 8 sectors starting at sector S into this memory") into register writes, and runs the interrupt handler when the device answers. Because interrupt handlers must be short, the work is split: the **top half** runs at interrupt time and does the minimum (acknowledge the device, record the completion), the **bottom half** runs soon afterwards, with interrupts enabled, and does the rest (wake the thread, start the next request). The **block layer** sits above all drivers: it accepts requests from file systems, **merges** adjacent ones, orders them with an I/O scheduler, and hands them to the driver.

```mermaid
flowchart TD
    A["application: read(fd, buf, n)"] --> B["VFS and file system: which blocks? (L09, L10)"]
    B --> C["page cache: hit means done (L09)"]
    C -->|"miss"| D["block layer: build requests, merge neighbours, schedule"]
    D --> E["driver: write the device's registers or queues"]
    E --> F["device: DMA into memory, then interrupt"]
    F --> G["driver bottom half: complete the request, wake the thread"]
    G --> C
```

**How to read this diagram.** The path goes down on a cache miss and returns up when the interrupt arrives. The page cache is on both sides of the loop: requests from it go down, and the completed pages come back into it before the application's copy. The thing to notice is the box in the middle, the **block layer**: it is the only layer that sees all the requests, so it is the place where merging and ordering happen.

The merging is easy to see. The script `seq_vs_random.py` (Section 5) reads the same 256 MiB file twice from a cold cache in 4 KiB calls, once in order and once at random offsets, and counts how many requests the block layer sent (from `/sys/dev/block/.../stat`):

```text
sequential, 4 KiB reads, buffered    1084.5 ms     247.5 MB/s       16.5 us per 4 KiB  block-layer reads   2054  avg   127.6 KiB each
random 4 KiB reads, buffered         7559.7 ms      10.8 MB/s      378.0 us per 4 KiB  block-layer reads  17346  avg     4.2 KiB each
```

The sequential reader asked for 65,536 pages in 4 KiB calls, but the page cache's readahead (L09) and the block layer's merging turned them into **2,054 requests of about 128 KiB**, the device's `read_ahead_kb` of 128. The random reader got **17,346 requests of 4 KiB**. The device is the same; the *number of requests* differs by a factor of 8.4, and per 4 KiB the random reader paid 23 times more. The queue attributes show what the block layer is configured with on this virtual disk:

```text
device 8:48  rotational=1  scheduler=[none] mq-deadline kyber  read_ahead_kb=128  file 256 MiB
```

`scheduler=[none]` means no reordering: the virtual disk is left to the host. `rotational=1` is a flag the virtual device reports; do not read it as "this is a hard disk": the host stores the disk in a file, and the measurements in Section 5 do not show hard-disk behaviour.

---

## 3. Hard disks: seek, rotate, transfer

A hard disk is spinning platters with a head on an arm. To read a sector the drive must (1) **seek**: move the arm to the right track; (2) wait for **rotation**: the sector to come under the head; (3) **transfer**: read the bytes while the sector passes. The first two are mechanical and take milliseconds; the third is limited by the data rate. So

```text
access time = seek + rotational latency + transfer
rotational latency on average = half a rotation = 0.5 x 60,000 / RPM  (ms)
transfer = bytes / data rate
```

[`hdd_access.py`](../labs/lab6/hdd_access.py) computes this for two example drives (the parameters are chosen for illustration, not measured on any drive):

```text
disk                               request    seek  rotate    xfer  total ms     MB/s
7,200 rpm, 8 ms seek, 150 MB/s       4 KiB    8.00    4.17   0.027    12.194    0.336
7,200 rpm, 8 ms seek, 150 MB/s       1 MiB    8.00    4.17   6.991    19.157   54.735
7,200 rpm, 8 ms seek, 150 MB/s     100 MiB    8.00    4.17 699.051   711.217  147.434
15,000 rpm, 4 ms seek, 200 MB/s      4 KiB    4.00    2.00   0.020     6.020    0.680
15,000 rpm, 4 ms seek, 200 MB/s      1 MiB    4.00    2.00   5.243    11.243   93.266
15,000 rpm, 4 ms seek, 200 MB/s    100 MiB    4.00    2.00 524.288   530.288  197.737
random 4 KiB reads run 447x slower than sequential on the 7,200 rpm disk; 82 IOPS
```

The 4 KiB row is the one that matters: of 12.2 ms, **0.027 ms is transfer**. A random 4 KiB read delivers 0.34 MB/s from a drive that streams at 150 MB/s: **447 times slower**, about 82 reads per second. Make the request large and the fixed 12 ms is amortised (100 MiB reaches 147 MB/s). Every storage design that cares about hard disks follows from this: read and write in **large sequential runs**, keep related data together (L10's block groups and delayed allocation), and **reorder** the queue to cut the arm's travel. Disk scheduling is the same script's second part, for the classic queue of cylinders 98, 183, 37, 122, 14, 124, 65, 67 with the head at 53:

```text
first come first served:  640 cylinders  order [98, 183, 37, 122, 14, 124, 65, 67]
shortest seek first:      236 cylinders  order [65, 67, 37, 14, 98, 122, 124, 183]
elevator (LOOK, up first):  299 cylinders  order [65, 67, 98, 122, 124, 183, 37, 14]
```

Serving requests in arrival order moves the head 640 cylinders; always taking the nearest request cuts that to 236, but can **starve** a distant request if new nearby ones keep arriving; the elevator sweeps in one direction and then back, a little worse here (299) but bounded in waiting. This is the scheduling trade-off of L06 again, with the arm as the CPU: throughput against fairness.

---

🔬 **Section Challenge — Polling, interrupts and disks**

**Challenge 1 (Calculation):** With the model's parameters (interrupt 5 µs, copy 1 ns per byte, DMA setup 2 µs), a network card receives 1,500-byte packets. Does DMA beat programmed I/O per packet? At 100,000 packets per second, how much CPU does each approach take?

<details><summary>Answer</summary>

Per packet: programmed I/O copies 1,500 bytes = **1.5 µs**; DMA costs setup plus interrupt = **7 µs**. So for this small packet the programmed copy *wins* (the crossover is 7,000 bytes). At 100,000 packets per second that is 15% of a core for copying versus 70% for DMA with one interrupt per packet. Real hardware wins back with DMA anyway because it batches: one interrupt for many packets, and the copy cost per byte of a real CPU-and-bus is higher than this toy parameter. The lesson is to compute the crossover from the parameters rather than assume one approach is always better.

</details>

**Challenge 2 (Calculation):** A 5,400 rpm drive has a 12 ms average seek and a 100 MB/s data rate. How long does a random 4 KiB read take, and what is its throughput?

<details><summary>Answer</summary>

One rotation takes 60,000 / 5,400 = 11.11 ms, so the average rotational latency is **5.56 ms**. Transfer is 4,096 / 100,000,000 s = 0.041 ms. Total ≈ 12 + 5.56 + 0.04 = **17.6 ms** (checked by running the arithmetic), or about 57 reads per second, which is 4,096 B × 57 ≈ 0.23 MB/s. Seek and rotation are 99.8% of the time; a faster data rate would change almost nothing, while a smaller seek (SSD) changes everything.

</details>

**Challenge 3 (Design):** A database table scan must read 1 GiB stored in 4 KiB pages. On the 7,200 rpm drive of the table, compare reading the pages in random order with reading them in file order in 1 MiB requests.

<details><summary>Answer</summary>

Random order: 262,144 requests × 12.19 ms ≈ **3,196 s** (about 53 minutes). In 1 MiB requests: 1,024 requests × 19.16 ms ≈ **19.6 s** (and even that overstates it, because consecutive requests do not each pay a full seek). The ratio is about 160. This is why scans want contiguous layout and large requests, and why fragmentation (L10 Section 2) hurts disks so much.

</details>

---

## 4. Solid-state drives: pages, blocks, and erase-before-write

An SSD stores bits in flash cells and has no moving parts, so there is no seek and no rotation: a random read costs about the same as a sequential one. But flash has an unusual rule. The unit you **read and program** is a **page** (typically 4 to 16 KiB); a page can be written **only once**; the unit you **erase** is a **block** of many pages (hundreds, often 256 or more, so about a megabyte); and only an erased block can be programmed again. So overwriting a 4 KiB page in place would mean: read the whole block, erase it, write it back with the one change. For a 64-page block that is **64 pages written for 1 page of data**: write amplification of 64.

The drive's firmware, the **flash translation layer** (FTL), avoids that. It keeps a table from logical page to physical page, and on an overwrite it writes the new data to a *fresh* page elsewhere and marks the old page stale. Over time blocks fill up with stale pages; when free blocks run low, **garbage collection** picks a block, copies its still-valid pages to a fresh block, and erases it. Those copies are extra writes: the **write amplification** `WA = flash pages written / pages the host wrote`. [`ssd_model.py`](../labs/lab6/ssd_model.py) implements this in about 70 lines (64 blocks of 64 pages; fill the drive once; then 30 passes of writes; greedy garbage collection picks the block with the fewest valid pages) and measures WA for different workloads and amounts of spare capacity (the part of the flash the host cannot address, which gives garbage collection room to work):

```text
write amplification = flash pages programmed / pages the host wrote   (64 blocks x 64 pages, 30 passes of writes)
 spare capacity  sequential   random  hot/cold 90/10  hot/cold, streams separated
             7%        1.00    10.87           11.91                         9.90
            15%        1.00     4.07            4.94                         4.19
            30%        1.00     1.97            2.57                         2.21
            50%        1.00     1.27            1.64                         1.40
hot/cold is WORSE than uniform here because relocated (cold) pages share blocks with fresh (hot) ones; keeping them in separate blocks recovers most of the loss.
no flash translation layer at all (rewrite the whole 64-page block for one 4 KiB write): write amplification 64.00
```

Three results to read off:

1. **Sequential rewriting costs no extra** (WA 1.00): the whole of a block's pages become stale together, so the block can be erased without copying anything. **Random overwrites cost a lot**, and the cost depends sharply on **spare capacity**: 10.9 flash writes per host write at 7% spare, 2.0 at 30%. A full drive with little spare room is a slow drive, which is why enterprise drives reserve more and why "TRIM" (telling the drive which blocks the file system no longer uses) helps.
2. A **skewed** workload (90% of writes to 10% of the data) is *worse* in this model than uniform, which surprises most people. Garbage collection relocates still-valid cold pages and writes them next to fresh hot ones, so blocks hold a mixture and fewer become entirely stale. Writing the relocated pages to a separate block (the last column) recovers most of the loss; real drives separate hot and cold data for exactly this reason. (The model is a toy of 64 blocks and does not reproduce a real drive's numbers.)
3. Flash **wears out**: each block survives a limited number of erases. If a few blocks are erased far more often than the rest, the drive dies early. A second model run counts erases per block when 99% of writes hit 2% of the data:

```text
wear: erase count per block when 99% of writes hit 2% of the data (7% spare)
  greedy GC only               min  121  max  886  mean   385.5  max/mean 2.30  write amplification 13.82
  with static wear levelling   min  370  max  432  mean   383.2  max/mean 1.13  write amplification 13.74
```

Greedy collection alone erases the hot blocks 886 times and the coldest only 121, so the busiest block is 2.3 times the mean. **Wear levelling** occasionally recycles the *least-worn* block (the one holding cold data), forcing it into circulation: the spread falls to 370 to 432, the busiest block to 1.13 times the mean, at almost no extra write amplification (13.74 versus 13.82).

The consequences for software: sequential, large, aligned writes are cheap; random small overwrites are expensive and worsen as the drive fills; and **the drive can run out of fast erased blocks at any time**, which is why latency of an SSD has a long tail (a write that triggers garbage collection can take milliseconds). The same pattern as copy-on-write file systems in L10: write elsewhere, reclaim later.

---

## 5. Measuring: sequential versus random with the cache out of the way

Now measure it on this machine. [`seq_vs_random.py`](../labs/lab6/seq_vs_random.py) writes a 256 MiB file, forces it to disk, and for each run evicts it from the page cache with `posix_fadvise(DONTNEED)` first (L09), so every read must reach the device. It reads with 1 MiB calls, with 4 KiB calls in file order, and with 4 KiB calls at 20,000 random offsets; once with readahead switched off for the random case, and twice with `O_DIRECT`, which bypasses the page cache altogether (and therefore also readahead; the buffer must be page-aligned, so the script uses an anonymous `mmap`). The last two columns come from the block layer's own counters:

```text
device 8:48  rotational=1  scheduler=[none] mq-deadline kyber  read_ahead_kb=128  file 256 MiB
sequential, 1 MiB reads, buffered     260.2 ms    1031.7 MB/s       4.0 us per 4 KiB  block-layer reads    256  avg  1024.0 KiB each
sequential, 4 KiB reads, buffered    1084.5 ms     247.5 MB/s      16.5 us per 4 KiB  block-layer reads   2054  avg   127.6 KiB each
random 4 KiB reads, buffered         7559.7 ms      10.8 MB/s     378.0 us per 4 KiB  block-layer reads  17346  avg     4.2 KiB each
random 4 KiB, readahead off          8341.9 ms       9.8 MB/s     417.1 us per 4 KiB  block-layer reads  17265  avg     4.0 KiB each
sequential 4 KiB, O_DIRECT           6727.2 ms      12.2 MB/s     336.4 us per 4 KiB  block-layer reads  20000  avg     4.0 KiB each
random 4 KiB, O_DIRECT               9213.4 ms       8.9 MB/s     460.7 us per 4 KiB  block-layer reads  20000  avg     4.0 KiB each
```

(This run was about twice as slow as another run on the same machine a few minutes earlier, which gave 140 to 190 µs per 4 KiB request; the ratios between rows were the same. That is itself a finding: the "device" shares a host.) Read the table in three steps.

**What the numbers show.** Buffered sequential reading in 4 KiB calls is **23 times** cheaper per 4 KiB than random (16.5 versus 378.0 µs), and 1 MiB calls are cheaper still (4.0 µs): the cost tracks the **number of block-layer requests** (256, then 2,054, then 17,346), because each request pays a round trip. The two `O_DIRECT` rows prove the point from the other side: with every request forced to be 4 KiB and issued one at a time, sequential and random cost nearly the same (336 and 461 µs, a ratio of 1.4 rather than 23). **Position hardly matters; request count does.**

**What the numbers do not show.** There is no seek penalty comparable to Section 3: a 7,200 rpm disk would show the 447-fold gap, and this virtual disk shows 1.4-fold for equal request sizes. Do not conclude that "random reads are fine"; conclude that **this device behaves like flash behind a host cache**, with a per-request cost of a few hundred microseconds, and that the same program on a spinning disk would behave very differently. The `rotational=1` flag does not change that. Absolute throughput is unreliable here (the host caches the backing file; the same file read twice would be faster).

**A detail worth a calculation.** 20,000 random offsets were drawn from the file's 65,536 pages, but the block layer saw 17,346 reads, not 20,000, in the buffered random row. Random draws repeat: the expected number of *distinct* pages in 20,000 draws from 65,536 is 65,536 × (1 − (1 − 1/65,536)²⁰⁰⁰⁰) ≈ **17,236** (computed). The remaining difference is readahead of a few neighbours. A repeated page is already in the cache, so it costs no request: the `O_DIRECT` rows, which bypass the cache, show all 20,000.

Finally the **latency ladder**. [`latency_ladder.py`](../labs/lab6/latency_ladder.py) measures each operation on this machine in one run; the rows are therefore directly comparable with each other, though not with another machine:

```text
operation                                    time    vs a function call
Python function call (no kernel)            38 ns                    1x
system call: os.getppid()                  284 ns                    7x
4 KiB pread from the page cache            1.0 us                   26x
4 KiB write into the page cache            1.5 us                   40x
4 KiB pread, page evicted first          429.1 us               11,216x
4 KiB pread with O_DIRECT                325.1 us                8,499x
4 KiB write + fsync                     6213.1 us              162,420x
```

Each step up is a different mechanism: staying in user space; **crossing into the kernel** (L01); **copying from the page cache** (L09); **a round trip to the device**, hundreds of times more; and **making a write durable** (L10), a further factor of about 15 over a read, because it needs the data, the journal and flushes to reach the device in order. For orientation only, and clearly *not measured here*: a CPU cache hit is of the order of a nanosecond, main memory of the order of 100 ns, and, from the arithmetic of Section 3, a random read from a hard disk is of the order of 10 ms: another factor of about 30 above this virtual disk's 325 µs. The general rule is "each layer you leave is about 10 to 1,000 times slower", and **I/O dominates latency** because the device round trip is thousands of times the cost of everything the CPU does around it.

---

🔬 **Section Challenge — SSDs and measurement**

**Challenge 4 (Reasoning):** From the table, a drive is run at 93% full (7% spare) with a random-write workload. The vendor quotes 100,000 random write IOPS "fresh out of the box". Estimate the sustained rate if the flash itself can program 100,000 pages per second, and name what you would change.

<details><summary>Answer</summary>

The flash can program 100,000 pages/s; at WA ≈ 10.9 only 1 in 10.9 of those programs is host data, so the sustained random-write rate is about **100,000 / 10.9 ≈ 9,200 IOPS** (and erases consume time too, so this is an upper estimate). "Fresh out of the box" is the best case, because a fresh drive has plenty of erased blocks and no garbage to collect. Changes: leave more of the drive unused (30% spare would give WA 1.97, about 51,000 IOPS), issue writes sequentially (log-structured, WA 1.00), and enable `TRIM` so deleted data stop counting as valid.

</details>

**Challenge 5 (Reasoning):** A colleague runs the random-read benchmark above, sees 378 µs per 4 KiB buffered and 461 µs with `O_DIRECT`, and concludes: "the page cache made it faster, so on hard disks the cache will help a lot too." What is right and wrong in this?

<details><summary>Answer</summary>

Right: the buffered run did better, partly because repeated offsets (2,654 of 20,000, as computed) were served from memory, and readahead helped any neighbours. Wrong: the cache cannot help a **cold random** read of a page that has never been touched; the 378 µs is still a device round trip. And the conclusion about hard disks does not follow from a virtual disk with no seek penalty (1.4-fold between sequential and random `O_DIRECT`): on a spinning disk the random reads would cost milliseconds each, and the cache hit rate would decide everything. The measurement supports a statement about *this device and this workload* only.

</details>

---

## 6. RAID: capacity, speed and survival from many disks

One disk is slow, small and mortal. **RAID** (redundant array of independent disks) combines several. Three levels cover the ideas; the arithmetic is in [`raid5.py`](../labs/lab6/raid5.py).

```text
level     n   usable   any single failure   notes
RAID 0    4      4 C                   no   striping only: speed, no redundancy
RAID 1    2      1 C                  yes   mirror: every block twice
RAID 1    4      2 C                  yes   two mirrored pairs: a second failure in the SAME pair loses data
RAID 5    4      3 C                  yes   one parity block per stripe, rotated; a second failure loses data
RAID 5    8      7 C                  yes   more disks: cheaper redundancy, longer rebuild
```

**RAID 0** stripes blocks across disks: capacity and bandwidth add up, but any one failure loses everything (the chance of losing the array is higher than for one disk). **RAID 1** mirrors: reads can use either copy, writes go to both, half the capacity is spent, and one disk may fail. **RAID 5** stores, for each **stripe** (one block from each disk), the **XOR** of the data blocks as a **parity block**, and rotates which disk holds the parity so that no one disk takes all the parity writes:

```text
stripe disk0 disk1 disk2 disk3
     0    D0    D1    D2    P0
     1    D3    D4    P1    D5
     2    D6    P2    D7    D8
     3    P3    D9   D10   D11
     4   D12   D13   D14    P4
     5   D15   D16    P5   D17
```

```mermaid
flowchart LR
    subgraph S0["stripe 0"]
        a0["disk0: D0"]
        a1["disk1: D1"]
        a2["disk2: D2"]
        a3["disk3: P0 = D0 xor D1 xor D2"]
    end
    subgraph S1["stripe 1"]
        b0["disk0: D3"]
        b1["disk1: D4"]
        b2["disk2: P1 = D3 xor D4 xor D5"]
        b3["disk3: D5"]
    end
```

**How to read this diagram.** Each box is one block on one disk; each group is one stripe. In stripe 0 the parity is on disk 3, in stripe 1 on disk 2: the parity moves one disk to the left on each stripe. The thing to notice is that **every block of a stripe is the XOR of the other blocks**, data and parity alike, which is what makes any one of them recoverable.

Why does XOR work? Because `x XOR x = 0`: the XOR of all the blocks of a stripe, parity included, is zero, so any one block equals the XOR of all the others. The script builds a random stripe, loses each disk in turn and rebuilds it:

```text
stripe data: ['870c716200b9255d', '908027faa40cac5b', 'd5434ed2aa7b7af3']
parity     : c2cf184a0ecef3f5  = XOR of the data blocks
disk 0 lost -> XOR of the other 3 blocks = 870c716200b9255d  matches
disk 1 lost -> XOR of the other 3 blocks = 908027faa40cac5b  matches
disk 2 lost -> XOR of the other 3 blocks = d5434ed2aa7b7af3  matches
disk 3 lost -> XOR of the other 3 blocks = c2cf184a0ecef3f5  matches
```

(The hex values are random each run; the `matches` is the invariant.) This is Lab 6, Task C. Two costs follow. **The small-write penalty:** to overwrite one data block you must also update the parity, and you can do that without reading the whole stripe, because `P_new = P_old XOR D_old XOR D_new`; the script checks that identity (`True`). Still, one logical write becomes **two reads and two writes**: four disk I/Os. **The rebuild window:** after a failure the array runs without redundancy until a replacement has been rebuilt by reading every surviving disk completely. Arithmetic on typical datasheet figures (not measurements; an unrecoverable read error rate of 1 in 10¹⁴ bits is a common consumer-drive specification, and real drives are often better):

```text
rebuild exposure (arithmetic on typical figures, NOT measurements)
4 disks of  4 TB at 150 MB/s: rebuild at least   7.4 h, reads  12.0 TB from the survivors; P(at least one unreadable sector) =  61.7% at 1 per 1e14 bits
4 disks of 16 TB at 150 MB/s: rebuild at least  29.6 h, reads  48.0 TB from the survivors; P(at least one unreadable sector) =  97.8% at 1 per 1e14 bits
8 disks of 16 TB at 150 MB/s: rebuild at least  29.6 h, reads 112.0 TB from the survivors; P(at least one unreadable sector) = 100.0% at 1 per 1e14 bits
```

The qualitative conclusion is the useful one: with large disks, a rebuild takes a day or more and reads so much data that a second error during it is likely at that error rate, which is why larger arrays use two parity blocks (RAID 6) or mirrors, and why a RAID array is **not a backup**: it survives a failed disk, not a deleted file, a software bug or a fire. (Building a real array with `mdadm` needs root and block devices and is **not verified here**.)

---

🔬 **Section Challenge — RAID**

**Challenge 6 (Calculation):** Six disks of 8 TB: usable capacity and failure tolerance for RAID 0, for RAID 1 as three mirrored pairs, and for RAID 5.

<details><summary>Answer</summary>

RAID 0: **48 TB**, tolerates **no** failure. RAID 1 (three pairs): **24 TB**; survives one failure for certain, and up to three if each failure is in a different pair. RAID 5: **40 TB** (five disks of data, one disk's worth of parity), tolerates **exactly one** failure. Rebuilding a failed 8 TB disk at 150 MB/s takes at least 8 × 10¹² / 150 × 10⁶ ≈ 14.8 hours.

</details>

**Challenge 7 (Calculation):** A stripe holds the data bytes `0x0F`, `0x33`, `0x55` and a parity byte. What is the parity, and if the disk with `0x33` fails, how do you recover it?

<details><summary>Answer</summary>

Parity = `0x0F XOR 0x33 XOR 0x55` = **`0x69`** (checked by running it). Recover: `0x0F XOR 0x55 XOR 0x69` = **`0x33`**. Because the XOR of all four bytes is 0, the missing byte equals the XOR of the other three, whichever one is missing.

</details>

---

## 7. What goes wrong in practice

| Symptom | Cause | How to find it | Fix |
| --- | --- | --- | --- |
| "Fast the first time on a fresh SSD, slow after weeks" | Drive full, garbage collection and write amplification | Throughput drops as free space shrinks; check `fstrim` runs and free space | Leave spare capacity; enable periodic `TRIM`; avoid filling the drive |
| Random reads from a disk are 100 times slower than sequential | Seek and rotation per request (hard disk) | Compare requests per second with the drive's IOPS; `iostat` average request size | Larger requests, sort by location, SSD |
| Benchmark of "the disk" is as fast as memory | The page cache served it | `read_bytes` in `/proc/PID/io` near zero (L09) | Evict, `O_DIRECT`, or a file larger than RAM |
| Array "healthy" but data lost | RAID is not a backup: deletion, corruption, second failure during rebuild | Backup policy, not the array status | Backups on separate media; RAID 6 or mirrors for big disks |
| CPU high with a busy network card or NVMe, mostly in interrupt handling | Interrupt per event at a high rate | `/proc/interrupts` deltas per second; `%irq`/`%soft` in `top` | Interrupt coalescing, polling mode (NAPI), spreading interrupts across cores |

## 8. Summary

- A device is registers plus a controller. Wait for it by **polling** when the wait is shorter than an interrupt costs (`L < C`), by **interrupt** otherwise; move bulk data by **DMA**, whose cost does not grow with the size. At high event rates, interrupts become the load, so drivers poll.
- A block read goes **file system → page cache → block layer (merge, schedule) → driver → device → DMA → interrupt → wake**; measured: one interrupt per request, and the request count, not the byte count, drives the cost.
- **Hard disk:** `seek + half a rotation + transfer`; for 4 KiB the transfer is 0.2% of 12 ms, so random is 447 times slower than sequential; order requests to cut arm travel.
- **SSD:** no seek, but erase-before-write; the FTL writes elsewhere and garbage-collects, so random overwrites amplify (10.9 at 7% spare versus 2.0 at 30%), sequential does not, and wear levelling evens out erases.
- **Measure honestly:** evict or bypass the cache, report request counts, and say what the device is. On this virtual disk sequential and random 4 KiB requests cost nearly the same; a hard disk would differ by a factor of hundreds.
- **RAID 5** survives one failure at (n − 1)/n capacity using XOR parity; a small write costs 4 I/Os; a rebuild reads every surviving disk. RAID is not a backup.

**Next:** L12 uses what you now know about processes, memory and files to build isolation: namespaces and cgroups, and how a container differs from a virtual machine.

## Reading

- OSTEP Ch 36 *I/O Devices* (before Section 1), Ch 37 *Hard Disk Drives* (before Section 3), Ch 38 *RAID* (before Section 6).
- [I02](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#41-how-to-do-the-io-six-paths-into-the-same-file) section 4.1 for the six ways to do the I/O (including `O_DIRECT`, measured) and [3.5](../../../../22_DevOps/internals/I02_Files_The_VFS_And_The_Page_Cache.md#35-the-page-cache--one-measurement-three-tools) for the readahead window referred to in Section 2.

Chapter numbers and titles were checked against the OSTEP page (version 1.10); the contents summaries in this lecture are this course's own, not the book's.
