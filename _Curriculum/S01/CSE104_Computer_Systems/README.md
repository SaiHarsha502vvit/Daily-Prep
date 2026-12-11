# B1-ARCH. Introduction to Computer Architecture

> [Programme](../../PROGRAMME.md) · Term B1 · Course folder CSE104

The assessed path covers digital logic, assembly, control and memory using Python models of clocked behavior and an RV32I subset. The TUM reference offering also includes VHDL. Use Python 3.10 or later to run the labs. A first programming course is helpful for the assignments. [TUM IN0004 course description](https://www.ce.cit.tum.de/caps/lehre/wintersemester-25-26/vorlesungen/einfuehrung-in-die-rechnerarchitektur-era/)

**Status.** The assessed path is complete. The verification section records the scope of the checks. The earlier chapters remain available as additional reading.

## Learning outcomes

1. Interpret bits, arithmetic flags and byte order under stated representation rules.
2. Derive combinational outputs and trace the state of a clocked circuit.
3. Decode a subset of RV32I and connect its observable behavior to internal register transfers.
4. Predict pipeline and cache behavior under a stated model and explain the limits of the calculation.
5. Translate addresses, explain permission checks and trace the roles of the CPU, OS and device in I/O.

## Study sequence

| Weeks | Unit | Learner evidence |
| --- | --- | --- |
| 1–2 | Representation and arithmetic | Derive fixed-width results, carry, signed overflow and byte order. Use [Lesson 1](lectures/L01_Fixed_Width_Words.md) and [Lab 1](labs/LAB1_Check_Arithmetic_Boundaries.md). |
| 3–4 | Gates and registers | Derive a full adder and trace a register update across clock edges. Use [Lesson 2](lectures/L02_Gates_Adders_And_Registers.md) and [Lab 2](labs/LAB2_Trace_A_Clocked_Counter.md). |
| 5–7 | Instruction set and control | Trace an RV32I program and derive the register transfers for an instruction. Use [Lesson 3](lectures/L03_Decode_An_Instruction.md), [Lab 3](labs/LAB3_Execute_A_Short_Instruction_Trace.md) and [Sheet 1](exercises/SHEET1_Representation_And_Instruction_Decoding.md). |
| 8–10 | Pipelines and memory | Compare pipeline schedules and calculate cache hits. Use [Lesson 4](lectures/L04_Pipeline_And_Cache_Traces.md) and [Lab 4](labs/LAB4_Derive_Cache_Hits.md). |
| 11–12 | System interfaces | Trace address translation and device I/O. Use [Lesson 5](lectures/L05_Address_Translation_And_IO.md), [Lab 5](labs/LAB5_Translate_An_Address.md) and [Sheet 2](exercises/SHEET2_Timing_And_Memory.md). |
| 13–15 | Assessment | Submit the [processor-trace project](project/PROJECT_Trace_A_Program.md) and take the [written exam](exam/EXAM.md). |

Labs and homework account for 35%, the project for 25% and the written exam for 40%. Each assessment specifies its expected evidence and grading. Complete the hand traces before running the reference implementations.

## Verification

All five lab references and the project passed on CPython 3.13 on Windows. The graders rejected incomplete submissions and deliberate errors involving overflow flags, reset priority, branch targets, cache tags, page offsets and fetch order. The [homework and exam checker](exam/check_answers.py) reproduced the numerical examples. The week-by-week path states the hardware assumptions of its software models. Selected integer, floating-point and cache explanations in the older chapters were corrected. An independent simulation reproduced the 4,096 row-major and 65,536 column-major misses in the stated set-associative cache example, and 4,096 column-major misses when every block could occupy any line.

Use the reference RV32I register, integer arithmetic and control-transfer sections alongside Lesson 3. For the difference between Java integer and floating-point operations, read Java Language Specification §§4.2.2–4.2.4. [RISC-V RV32I specification](https://docs.riscv.org/reference/isa/v20260120/unpriv/rv32.html) · [JLS 21, chapter 4](https://docs.oracle.com/javase/specs/jls/se21/html/jls-4.html)

---

## What This Course Is

You write code in Python, Java, or TypeScript. But what does the computer actually DO with it? Where do bugs like integer overflow, segfaults, race conditions, and cache misses come from? Why does swapping two nested loops sometimes make code 10× faster?

This course answers those questions by peeling back every abstraction layer — from bits through transistors, logic gates, CPU pipelines, memory hierarchies, processes, and threads — until you understand what happens at the hardware level when your program runs.

**Inspired by:** CMU 15-213 (CS:APP), MIT 6.004 Computation Structures.

---

## Course Arc

```
Bits & Numbers → Machine Code → CPU → Memory → OS Abstractions → Concurrency
```

| Unit | Chapters | Topic |
|------|----------|-------|
| **Data** | 01-03 | How computers represent numbers, text, and real values |
| **Machine** | 04-05 | How instructions become computation; the CPU |
| **Memory** | 06-07 | Why memory hierarchy matters; caching and locality |
| **OS** | 08-10 | Processes, virtual memory, dynamic memory |
| **Concurrency** | 11-12 | Threads, race conditions, synchronization |

---

## Chapters

1. [Bits, Bytes & Data Representation](01_Bits_Bytes_Data_Representation.md)
2. [Integer Arithmetic & Two's Complement](02_Integer_Arithmetic_Twos_Complement.md)
3. [Floating-Point Numbers (IEEE 754)](03_Floating_Point_IEEE754.md)
4. [Machine Code & Assembly Basics](04_Machine_Code_Assembly.md)
5. [Processor Architecture & Pipelining](05_Processor_Architecture_Pipelining.md)
6. [Memory Hierarchy & Caching](06_Memory_Hierarchy_Caching.md)
7. [Linking, Loading & the Build Process](07_Linking_Loading_Build_Process.md)
8. [Processes & System Calls](08_Processes_System_Calls.md)
9. [Virtual Memory](09_Virtual_Memory.md)
10. [Dynamic Memory & the Heap](10_Dynamic_Memory_Heap.md)
11. [Threads & Synchronization](11_Threads_Synchronization.md)
12. [I/O, Files & the Unix Philosophy](12_IO_Files_Unix_Philosophy.md)

---

## Why This Matters for a Software Engineer

| System concept | Why it bites you |
|----------------|-----------------|
| Integer overflow | Silent data corruption; silent security bugs |
| Binary floating-point rounding | Under IEEE 754 binary64 round-to-nearest, the sum of the stored values for `0.1` and `0.2` differs from the stored `0.3`. Decimal arithmetic can represent these three values exactly. |
| Cache misses | Different access orders can change locality and execution time. |
| Virtual memory | Stack overflow, null pointer dereference, OOM kills |
| Race conditions | Non-deterministic bugs that vanish under debugger |
| Process isolation | Why your crashed service doesn't crash the kernel |

Understanding these from first principles makes you the engineer who can explain the unexplainable and fix what others can't.

---

> **Teaching standard:** derive-don't-state. Every mechanism is motivated by a real problem that forced its invention. Every concept gets a worked analogy, a traced example, and a Section Challenge with full solution.

---

## Linked Repo Content

The practical, tool-level companions to this course live in the main repo modules:

- [Git Version Control - Developer Essentials](../../../13_Developer_Essentials/01_Git_Version_Control.md)
- [Linux CLI and Shell - Developer Essentials](../../../13_Developer_Essentials/02_Linux_CLI_Shell.md)
- [Memory Foundations - Data Structures](../../../02_Data_Structures/01a_Memory_Foundations.md)
- [Concurrency Models and Coroutines - Developer Essentials](../../../13_Developer_Essentials/19_Concurrency_Models_Coroutines.md)

> Note: an earlier lightweight course shell (`CSE104_Introduction_To_Computer_Systems/`, README-only, a softer ~15h Linux/Git-flavoured design) was superseded by this full 12-chapter CS:APP-style build. The shell is preserved in `_archive/` for provenance.
