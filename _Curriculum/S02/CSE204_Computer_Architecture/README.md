# CSE204 — Computer Architecture

**Programme:** B2-ARCHLAB · **Prerequisite:** [B1-ARCH, Computer Systems](../../S01/CSE104_Computer_Systems/README.md) · **Status:** Assessed path complete · **Suggested study time:** about 36 hours

## Description

Computer Architecture explores the hardware-software interface: instruction set architectures (RISC vs CISC), datapath and control unit design, pipelining and hazards, memory hierarchy (cache, virtual memory, TLB), I/O subsystems, and performance measurement. The course builds a deep, quantitative understanding of where cycles go and how to write code that works with, not against, the hardware.

## Learning Outcomes

- Explain the fetch-decode-execute cycle and the role of registers, ALU, and control unit
- Write simple assembly programs for a RISC-style ISA
- Analyze pipelining speedup, identify hazards (structural, data, control), and explain forwarding
- Evaluate cache performance using hit rate, miss rate, and AMAT (average memory access time)
- Trace TLB hits, page walks, and page faults across address-space switches
- Apply knowledge to write cache-friendly, performance-conscious code

## Lab route

The ten chapters are the assigned reading. Start from the checked B1-ARCH traces, then change the architecture or the timing assumptions and measure the result. Use the existing chapter challenges for hand predictions.

| Route | Existing material | Work to check |
| --- | --- | --- |
| Pipeline timing | [B1 instruction trace](../../S01/CSE104_Computer_Systems/labs/LAB3_Execute_A_Short_Instruction_Trace.md) and [datapath](02_Single_Cycle_Datapath.md), [pipeline stages](03_Pipelining.md), and [hazards](04_Pipeline_Hazards.md) | Run the prerequisite trace, then work through the [pipeline timing challenge](03_Pipelining.md#section-challenge). Run [Lab 1](labs/LAB1_Trace_Pipeline_Hazards.md) to check cycle counts and load-use stalls on the existing Chapter 04 trace. |
| Branches and cache | [Branch prediction](05_Branch_Prediction.md), [cache design](06_Cache_Design_AMAT.md), [write policies](07_Cache_Replacement_Write_Policies.md), and the [B1 cache lab](../../S01/CSE104_Computer_Systems/labs/LAB4_Derive_Cache_Hits.md) | Run [Lab 2](labs/LAB2_Trace_Branch_And_Cache_Policies.md) to check the two-bit counter trace and compare LRU and write traffic. Use [Chapter 06](06_Cache_Design_AMAT.md#section-challenge) to work out AMAT under the stated stall model. |
| Address translation and performance | [Virtual memory](08_Virtual_Memory_Quantitative.md), [I/O](09_IO_Subsystems_DMA.md), [performance](10_Performance_Analysis.md), and the [B1 address lab](../../S01/CSE104_Computer_Systems/labs/LAB5_Translate_An_Address.md) | Run [Lab 3](labs/LAB3_Trace_TLB_Refills.md) to distinguish TLB hits, walks, and faults. Then solve the [DMA and I/O budget](09_IO_Subsystems_DMA.md#section-challenge) and [CPI and speedup budget](10_Performance_Analysis.md#section-challenge). |

## Assessment

| Work | Weight |
| --- | ---: |
| Three lab submissions | 30% |
| [Pipeline and cache sheet](exercises/SHEET1_Pipeline_And_Cache_Budgets.md) and [translation and I/O sheet](exercises/SHEET2_Translation_And_IO_Budgets.md) | 20% |
| [Architecture timing budget project](project/PROJECT_Compare_Architecture_Budgets.md) | 25% |
| [90-minute final exam](exam/EXAM.md) | 25% |

Weight the three labs equally and the two sheets equally. Run the checkers with Python 3.10 or later. The reference runs used Python 3.13 and the standard library.

## Study schedule

| Weeks | Work | Hours |
| --- | --- | ---: |
| 1–2 | Chapters 01–04 and Lab 1. Review the B1 CPU trace if needed. | 10 |
| 3–4 | Chapters 05–07, Lab 2, and Sheet 1. | 10 |
| 5 | Chapters 08–10, Lab 3, and Sheet 2. | 8 |
| 6 | Project, review, and final exam. | 8 |

## Syllabus Outline

- Instruction set architectures: RISC vs CISC, registers, addressing modes, instruction formats
- Datapath design: single-cycle vs multi-cycle implementation
- Pipelining: 5-stage pipeline, speedup analysis, pipeline registers
- Hazards: structural, data (RAW), control; forwarding, stalling, branch prediction
- Cache: direct-mapped, set-associative, fully associative; write policy, replacement policy
- Virtual memory: pages, page tables, TLB, page faults, segmentation
- I/O: polling, interrupts, DMA, bus architectures
- Performance: CPI, clock rate, Amdahl's law, benchmarks (SPEC, CoreMark)

## Chapters

| # | Chapter |
|---|---------|
| [01](01_ISA_RISC_vs_CISC.md) | Instruction Set Architecture: RISC vs CISC |
| [02](02_Single_Cycle_Datapath.md) | Single-Cycle Datapath |
| [03](03_Pipelining.md) | Pipelining: Overlapping Execution |
| [04](04_Pipeline_Hazards.md) | Pipeline Hazards and Solutions |
| [05](05_Branch_Prediction.md) | Branch Prediction |
| [06](06_Cache_Design_AMAT.md) | Cache Design and AMAT |
| [07](07_Cache_Replacement_Write_Policies.md) | Cache Replacement and Write Policies |
| [08](08_Virtual_Memory_Quantitative.md) | Virtual Memory: Quantitative Analysis |
| [09](09_IO_Subsystems_DMA.md) | I/O Subsystems and DMA |
| [10](10_Performance_Analysis.md) | Performance Analysis: CPI, Amdahl's Law, and Benchmarking |

## Verification

The three lab references passed 17 tests, including 13,269 generated trace and configuration cases. The project passed six tests, including 300 varied workloads and configurations. Its checker rejected missing branch costs, double-counted faults, a byte-to-line conversion error, and a missing clock conversion. The two sheet keys and the exam were recomputed. The teaching chapters remain the reading route, with executable verification scoped to the lab and project programs and the worked calculations named in the change journal.

## Linked Content

- [Developer Essentials — systems background](../../../13_Developer_Essentials/) (foundations)
- [CSE401 Operating Systems — hardware abstraction layer](../../S04/CSE401_Operating_Systems/README.md)
