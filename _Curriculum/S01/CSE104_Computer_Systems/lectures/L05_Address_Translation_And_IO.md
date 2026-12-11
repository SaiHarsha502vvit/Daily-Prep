> [B1-ARCH syllabus](../README.md) · [Lesson 4](L04_Pipeline_And_Cache_Traces.md) · [Lab 5](../labs/LAB5_Translate_An_Address.md)

# L05. Where can this load or store go?

| | |
| --- | --- |
| **Why this matters** | Two processes can use the same numeric address and reach different storage. A peripheral completion can also arrive while the CPU is doing unrelated work. |
| **Learning outcomes** | Translate a paged address, distinguish a translation-cache miss from an access fault, and trace an I/O request through device, hardware and operating system. |
| **Time and route** | Address trace 35 minutes · I/O and transfer 25 minutes · Lab 90 minutes. |
| **Tested with** | The Python model checks page offsets, absent pages, permissions and separate address spaces. The I/O walkthrough is an architectural model. |

## Before you start

A cache tags stored blocks to distinguish different memory ranges. A translation lookaside buffer (TLB) instead caches mappings and permissions. In the model below, an address space owns a page table. The current table maps virtual page numbers to physical frame numbers, with the same size on both sides.

## The big picture

```mermaid
flowchart LR
  A["CPU issues a virtual address"] --> T["look up translation and permissions"]
  T -->|permitted mapping| P["physical frame plus offset"]
  T -->|missing or denied mapping| E["processor raises an exception"]
  E --> K["OS examines why the access failed"]
```

**How to read this diagram.** A load or store begins with a requested virtual address and operation. A permitted translation gives a physical address. If the final mapping or its permissions cannot authorize that access, exception handling can involve the operating system.

## Derive the address

Take 256-byte pages. Divide `0x057A` by `0x100`. The quotient is virtual page 5, and the remainder is offset `0x7A`. If page 5 refers to frame 14, the physical address is `14 * 256 + 0x7A = 0x0E7A`. The offset survives because both page and frame start on a multiple of the same page size.

| Address and operation | Table entry | Outcome |
| --- | --- | --- |
| `0x057A`, load in process A | Page 5 → frame 14, writable | Read `0x0E7A`. |
| `0x057A`, load in process B | Page 5 → frame 2, writable | Read `0x027A`. |
| `0x0604`, store in process A | Page 6 → frame 4, read-only | Protection fault. |
| `0x0700`, load in process A | Page 7 absent | Missing translation in the page table. |

Predict what changes if process A loads from `0x0604` instead of storing there.

<details><summary>Worked answer</summary>

Reading is permitted. Page 6 maps to frame 4 and the offset is four, so the physical address is `0x0404`. The inputs to a permission check include the type of access and the processor's privilege level on real hardware.

</details>

## What a cache miss tells you

A TLB miss says that a cached translation was unavailable. A hardware page-table walk or a software refill handler can find an existing mapping, depending on the processor. If a valid page-table entry authorizes the access, execution can continue after refill. A page fault or protection exception signals a failure to complete the access with the available mapping and permissions. The OS may resolve a recoverable fault and retry the instruction. The [Operating Systems course](../../../S04/CSE401_Operating_Systems/README.md) develops those cases.

## Trace an I/O request

Suppose a driver asks a storage device to transfer data into a buffer. The CPU writes control information through the device interface. The device or DMA engine transfers bytes to memory. The CPU can execute other work while that transfer is in progress. An interrupt can tell the CPU to run a handler when the transfer completes. A polling driver instead reads the status repeatedly, which can be suitable for a short wait or a busy queue with many completions.

| Step | Owner | Work |
| --- | --- | --- |
| Submit | Driver on CPU | Establish buffer ownership and program the device. |
| Transfer | Device or DMA engine | Move bytes between device and memory. |
| Report | Device interface | Update completion status and optionally interrupt. |
| Finish | Driver on CPU | Check status and return the buffer to the next owner. |

A real driver must use its platform's synchronization and DMA interfaces before reading completed data. The example isolates ownership and notification. It assumes the platform supplies the required memory visibility when the driver follows that contract.

## Independent practice

Two processes have distinct page tables but both use virtual page 5. Predict what a translation cache keyed only by virtual page could return after a context switch. Then explain the trade-off between polling and interrupt notification in the I/O example.

<details><summary>Worked answer</summary>

The cache could supply process A's frame 14 for process B where frame 2 is required. Tag entries by address-space identity or invalidate entries that no longer apply when the context changes. Polling consumes CPU time when there is no completion and can notice work with little delay when the queue is busy. Interrupts reduce idle checking but cost notification and handler work.

</details>

## Common misconceptions

A TLB miss can result in a valid cached mapping after refill. A DMA transfer still needs setup and completion handling. Knowing the device can transfer bytes independently does not establish that every buffer, permission and completion protocol is correct.

## Key terms

| Term | Meaning |
| --- | --- |
| Virtual page | Region selected by the high part of a virtual byte address. |
| Physical frame | Same-sized region of physical memory. |
| Page offset | Byte position inside a page or frame. |
| DMA | Device or controller transfers data to or from memory. |

## Self-test

1. How many offset bits do 4 KiB pages use? 2. Which part of an address is replaced in translation? 3. Can a present page still fault on a write? 4. What does a TLB hit remember besides a frame? 5. Who observes or handles I/O completion in the example?

<details><summary>Worked answers</summary>

1. Twelve. 2. The virtual page number is replaced by a physical frame number. 3. Yes if write permission is absent. 4. Relevant mapping metadata, which can include permissions and address-space identity. 5. The device reports status or interrupts. The driver on the CPU handles the completion.

</details>

## On one page

Split the address into page and offset. Resolve the page in the right context and check permission. For I/O, name who owns the buffer, who performs the transfer and who observes completion.

**Next:** [Test the address-space boundary](../labs/LAB5_Translate_An_Address.md).
