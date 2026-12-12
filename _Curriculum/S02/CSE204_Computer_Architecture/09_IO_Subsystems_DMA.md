# Chapter 09 — I/O Subsystems and DMA

> [← 08 Virtual Memory Quantitative](08_Virtual_Memory_Quantitative.md) | [Course Index](README.md) | [Next → 10 Performance Analysis](10_Performance_Analysis.md)

---

## The Problem: The CPU Should Not Play Doorbell

A disk read takes 10ms. A network packet arrives every 1μs under load. If the CPU checks ("polls") whether the disk is done or whether a packet has arrived — it wastes 30 million cycles per disk check and burns all throughput on packet polling.

**The challenge:** How do I/O devices talk to the CPU without the CPU wasting time watching them?

Two mechanisms solve this:
1. **Interrupts:** The device signals the CPU when it's done.
2. **DMA:** The device transfers data to memory by itself, without involving the CPU at all.

These two ideas are the foundation of all modern I/O — from USB to NVMe SSDs to network cards.

---

## I/O Device Interface

Every I/O device exposes a small set of registers to the CPU:

```
Typical device register set:
  Status register:    Is the device busy? Ready? Error?
  Command register:   Tell the device what to do (read, write, seek)
  Data register:      Transfer data one word at a time
  Address register:   Which memory location / disk sector?
```

**Two mapping styles:**

**Memory-mapped I/O (MMIO):**
Device registers appear at specific physical memory addresses. `lw t0, 0xFF000000` reads the device status register. Same load/store instructions used for memory work for I/O.

**Port-mapped I/O (PMIO, x86 only):**
Separate I/O address space accessed via special instructions (`IN`/`OUT` on x86). Not used in RISC architectures.

**Modern systems use MMIO exclusively.** The PCIe bus maps device BARs (Base Address Registers) into physical memory. The OS sets up these mappings; device drivers access device registers via the BAR addresses.

---

## Polling (Programmed I/O)

**The simplest approach:** The CPU writes a command to the device, then repeatedly reads the status register until it says "done."

```c
// Write command: transfer 512 bytes from disk sector 42 to buffer
write_register(DISK_ADDR_REG, 42);
write_register(DISK_COUNT_REG, 1);
write_register(DISK_CMD_REG, CMD_READ);

// Busy-wait (poll)
while (read_register(DISK_STATUS_REG) & STATUS_BUSY) {
    // spin...
}

// Now read data word by word from data register
for (int i = 0; i < 128; i++) {  // 128 words × 4 bytes = 512 bytes
    buffer[i] = read_register(DISK_DATA_REG);
}
```

**Problem:** Disk read takes 10ms = 30 million cycles. CPU spins in the while loop for 30 million cycles doing NOTHING else. 100% CPU utilization, 0% useful work.

**When polling is acceptable:**
- Ultra-low-latency cases where the device responds in < 100ns (modern NVMe SSD command submission)
- Simple embedded systems with no multitasking
- Kernel spin-locks waiting for very short operations

**When polling is catastrophically wasteful:**
- Any I/O with latency > 1μs (virtually all I/O from rotating disks to slow USB peripherals)

---

## Interrupts: Let the Device Call You

**The interrupt mechanism:**

1. CPU writes command to device, then continues executing other instructions (don't wait!)
2. Device performs the operation autonomously
3. When done, device asserts an **interrupt line** (a hardware wire to the CPU's interrupt controller)
4. CPU finishes its current instruction, then jumps to the **Interrupt Service Routine (ISR)**
5. ISR handles the completion (e.g., copies data, wakes up waiting process)
6. CPU resumes where it left off

```
CPU timeline:
    Issue disk read
    |──────── execute other processes ──────────|── ISR ──|── resume ──
                                                     ↑
                                              Interrupt fires
                                              (disk done, 10ms later)
```

**The interrupt controller (APIC on x86, PLIC on RISC-V):**
Collects interrupts from multiple devices, priorities them, delivers them to the right CPU core.

```
Devices → Interrupt controller → CPU interrupt pins → pipeline
(NIC, USB, SSD, keyboard, timer, ...)
```

**Interrupt vector table:** Maps interrupt number to ISR address. On x86: first 1MB of physical memory (or IDTR register) holds the IDT (Interrupt Descriptor Table).

---

## Interrupt Overhead

**Cost of one interrupt:**
```
1. Finish current instruction                           ~5 cycles
2. Save processor state (PC, EFLAGS, GPRs)            ~50-100 cycles (to stack)
3. Load ISR address from interrupt vector table        ~10 cycles
4. Execute ISR (acknowledge device, copy data, etc.)   ~500-5000 cycles
5. Restore processor state                             ~50-100 cycles
6. Resume prior instruction stream                     ~10 cycles

Total overhead: ~600-5000 cycles per interrupt
```

**At 1 interrupt per microsecond** (1M interrupts/second, e.g., a fast network at 1M packets/second):
```
Interrupt overhead: 1M × 600 cycles = 600M cycles/second
At 3 GHz: 600M / 3G = 20% of CPU time just handling interrupts!
```

This is why high-throughput network drivers use **interrupt coalescing** (batch multiple packets per interrupt) and **NAPI (New API polling)**: at very high packet rates, the NIC switches to polling mode to avoid interrupt overhead.

---

## DMA: The CPU Doesn't Move the Data

Even with interrupts, the CPU still has to copy data between the device's register and memory:

```c
// After disk interrupt:
for (int i = 0; i < 128; i++) {
    buffer[i] = read_register(DISK_DATA_REG);  // CPU copies each word
}
```

For 512 bytes: 128 memory reads + 128 device register reads = 256 CPU operations. For a 4KB disk block: 1024 CPU operations. For 100MB/s throughput: the CPU spends 25M operations/second just moving data!

**DMA (Direct Memory Access):**

The DMA controller is a separate hardware engine that performs memory-to-memory and device-to-memory transfers WITHOUT CPU involvement.

```
DMA transfer setup (by CPU):
  write DMA_SOURCE = device_data_register_address
  write DMA_DESTINATION = buffer_physical_address
  write DMA_COUNT = 512  (bytes)
  write DMA_CONTROL = START

DMA engine takes over:
  → Reads from device's data register
  → Writes directly to physical memory at buffer_physical_address
  → CPU is free to do other work!

When transfer complete:
  → DMA controller fires an interrupt (ONE interrupt for the whole transfer)
  → CPU ISR: buffer is ready, wake up the process
```

**The key insight:** DMA moves data via the system bus WITHOUT touching the CPU's pipeline. The CPU sets it up, then returns to executing instructions. One interrupt at the end signals completion.

---

## PCIe: The Modern I/O Bus

**PCIe (Peripheral Component Interconnect Express):** The standard high-speed I/O bus in all modern systems since 2004 (replaced PCI and AGP).

**Architecture:**
- Point-to-point connections (not shared bus like old PCI)
- Each device has dedicated lanes (×1, ×4, ×8, ×16 lanes)
- Each lane = 2 pairs of wires (1 pair for TX, 1 for RX = full duplex)

**Bandwidth per generation:**

| Generation | Width | Bandwidth (per direction) | Example Device |
|------------|-------|--------------------------|----------------|
| PCIe 3.0 | ×16 | 16 GB/s | GPU, old NVMe SSD |
| PCIe 4.0 | ×16 | 32 GB/s | High-end GPU, NVMe Gen 4 |
| PCIe 5.0 | ×16 | 64 GB/s | AMD Zen 4, Intel Raptor Lake |
| PCIe 6.0 | ×16 | 128 GB/s | Emerging (2024+) |

**NVMe SSD vs SATA SSD:**
- SATA III: 600 MB/s maximum (1970s protocol over modern SATA connector)
- NVMe Gen 3 ×4: 3.5 GB/s (PCIe 3.0 ×4 = 4 lanes) → 5.8× faster
- NVMe Gen 4 ×4: 7 GB/s → 11.7× faster than SATA

---

## I/O Performance: Latency and Bandwidth

**Two metrics matter for I/O:**

**Latency:** Time from issuing a request to getting the result.
- SSD (NVMe): 50-100 μs
- SSD (SATA): 100-500 μs
- HDD: 5-15 ms (seek time dominates)
- DRAM: 60-100 ns
- PCIe round trip: ~1 μs

**Bandwidth:** Maximum sustained data transfer rate.
- PCIe 4.0 ×16: 32 GB/s
- NVMe Gen 4: 7 GB/s
- DRAM (DDR5-5600): 89.6 GB/s (total, dual-channel)

**The latency-bandwidth tradeoff for I/O:**
```
Small I/O (1KB): latency dominates — use NVMe (50μs) not HDD (10ms)
Large I/O (1GB): bandwidth dominates — use NVMe Gen 4 (7 GB/s)

For sequential file reads:
  HDD: 100-200 MB/s (bandwidth) but first-access latency 10ms
  NVMe: 5,000+ MB/s bandwidth, 50μs latency
  
HDD still competitive for: large sequential cold-read (archive), cheap bulk storage.
NVMe wins for: databases, OS, anything with random access.
```

---

## Interrupt vs Polling vs DMA: When to Use Which

| Mechanism | Best for | When NOT to use |
|-----------|----------|-----------------|
| Polling | < 1μs devices, NVMe queue submit | Slow devices (disk, network at moderate load) |
| Interrupts | Slow devices, moderate load | > 100K events/second (interrupt overhead dominates) |
| DMA | Any bulk data transfer > 4KB | Tiny transfers (DMA setup overhead > transfer cost) |
| Interrupt coalescing | High-speed networks, NVMe | Low-latency applications (adds latency) |

**Modern NVMe uses a hybrid:** Polling for the submission queue (CPU writes command, device picks it up), interrupt for completion (device notifies CPU when done). At very high IOPS (> 1M/s), even the interrupt is dropped and the driver polls the completion queue.

---

## Section Challenge

> ### I/O Bandwidth and Interrupt Analysis
>
> Assume one 3 GHz core, payload transfer bandwidth of 3.5 GB/s (decimal), and a 1 Gbit/s packet stream. The following calculations use explicit service costs and omit protocol overhead.
>
> **Q1:** A programmed copy moves 1 MiB in eight-byte words, with one device read and one memory store per word. Assume each costs one CPU cycle. Compute the read count, CPU time per copy, and share of one core at 100 copies per second.
>
> **Q2:** With DMA transferring the same 1 MiB at 3.5 GB/s and configured for one interrupt per copy, compute the payload transfer time. Explain what work the CPU can do while the transfer runs.
>
> **Q3:** A 1 Gbps network card carries packets with 1,500 payload bytes. Ignoring headers and line overhead, how many packets per second arrive? If each packet generates one interrupt with 1000-cycle overhead at 3 GHz, what fraction of CPU time is consumed by interrupt handling?
>
> **Q4:** To address Q3's overhead, the driver switches to interrupt coalescing: batch 8 packets per interrupt. How does this change interrupt frequency and CPU overhead? What is the trade-off?
>
> **Q5 (Stretch):** A database targets 500,000 reads/s at a fixed 50 μs per request. The model allows eight outstanding requests. (a) Find the throughput bound and the outstanding count needed for the target. (b) At the bound, compute the core share for 600 interrupt cycles per completion. (c) Compare interrupt cost with polling that uses 30 million cycles/s. At what completion rate do the costs match?

<details>
<summary>Full answers</summary>

```
Q1: Programmed copy

1 MiB contains 1,048,576 bytes, or 131,072 eight-byte words. With one
device read and one memory store per word, the copying code uses
262,144 cycles. At 3 GHz that is about 87.38 microseconds of CPU time.
At 100 transfers per second it uses about 0.874% of one core.
Device wait time and loop overhead are outside this estimate.

Q2: DMA

At 3.5 × 10^9 bytes/s the payload transfer takes about 299.59
microseconds. The CPU can run other work during the transfer, subject
to contention for shared resources. The stated model generates one
completion interrupt and still requires setup and completion handling.

Q3: Interrupt overhead

With 1,500 payload bytes per packet and headers ignored, the model
delivers 10^9/(1,500 × 8) ≈ 83,333 packets/s. At 1,000 cycles per
interrupt, this is about 83.33 million cycles/s or 2.78% of one 3 GHz core.

Q4: Batching

Eight packets per interrupt gives about 10,417 interrupts/s and 0.347%
of the core. Under evenly spaced arrivals the first packet waits for
seven more packets. The packet interval is 12 microseconds, so the
extra batch wait is 84 microseconds. With irregular arrivals, a timeout
policy determines how long a partially filled batch can wait.

Q5: Outstanding requests and polling

At most eight requests are outstanding. With 50 microseconds of
service per request and perfect overlap across the eight slots, the
throughput bound is 8/(50 × 10^-6) = 160,000 completions/s. A target of
500,000/s would require 25 outstanding requests on average at that
latency. Having eight queues alone does not set the outstanding count.

At the modeled bound, 160,000 × 600 = 96 million interrupt cycles per
second, or 3.2% of one 3 GHz core. Polling costs the stated 30 million
cycles per second. Ignoring common completion work, costs cross at
30,000,000/600 = 50,000 completions/s. Real choices also depend on wait
latency, batching, and load fluctuations.
```

</details>

---

## Common Misconceptions

**"Interrupts are always better than polling"**
At very high I/O rates (> 1M events/second), interrupt overhead (save/restore state, context switch) exceeds the actual work being done. NVMe at 1M IOPS and 10Gbps NICs both use polling mode for this reason. The right choice depends on event rate.

**"DMA is free"**
DMA uses memory bus bandwidth. When the DMA controller writes to DRAM, it competes with the CPU for the memory bus. A 3.5 GB/s DMA transfer consumes 3.5 GB/s of DRAM bandwidth — which may significantly slow down CPU memory accesses. DMA and CPU memory accesses are NOT fully independent.

**"PCIe is the bottleneck for NVMe SSDs"**
PCIe 3.0 ×4 bandwidth = 3.5 GB/s. Fast NVMe Gen 4 SSDs achieve 7 GB/s → require PCIe 4.0 ×4. But NAND flash latency (50-100μs) means the IOPS bottleneck is usually the flash controller, not the PCIe bus.

---

## Connections

- **CSE104 Ch12 — I/O Files and Unix Philosophy:** Covered the software I/O stack (VFS, page cache, file descriptors). This chapter covers the HARDWARE I/O stack: DMA, interrupt controllers, PCIe.
- **Chapter 10 — Performance Analysis:** I/O stalls add to CPI when the CPU is stalled waiting for I/O. Modern CPUs with DMA minimize this, but cache miss stalls from I/O-induced working set eviction remain.
- **Chapter 06 — Cache Design:** DMA bypasses the cache hierarchy (it writes directly to DRAM, not through the CPU's cache). After a DMA transfer, the CPU must invalidate or flush cache lines that overlap with the DMA region to avoid reading stale data.

---

> [← 08 Virtual Memory Quantitative](08_Virtual_Memory_Quantitative.md) | [Course Index](README.md) | [Next → 10 Performance Analysis](10_Performance_Analysis.md)
