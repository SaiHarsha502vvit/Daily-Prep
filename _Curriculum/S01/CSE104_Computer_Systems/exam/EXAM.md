> [B1-ARCH syllabus](../README.md)

# B1-ARCH written examination

Allow 120 minutes. There are six problems worth 20 points each. Show calculations and specify the moment when a signal or state is observed. Use the simplified models in the syllabus. After marking, run `python check_answers.py` to recompute the numerical results.

1. **Representation.** Three bytes in increasing address order contain `7F 80 01`. Decode the first two as big-endian and little-endian signed words. Then add the first and last byte as eight-bit operands, reporting exact unsigned sum, exact signed sum, stored byte and both flags. State how a programming language could expose a different arithmetic rule for the same type width.
2. **Digital logic.** Derive the full adder equations from the cases that generate or propagate carry. Then trace a four-bit enabled synchronous counter starting at 14 over four edges with `(enable, reset)` values `(1,0), (1,1), (0,0), (1,0)`. Give the new state and carry on each edge.
3. **Instruction set and controller.** At PC 32, execute `FFF00293` then `00228313`. x0 starts at zero. Decode each operation and show the result. A branch at PC 40 then compares x5 with x6 and encodes displacement +12. Give its destination under the current state and under a hypothetical equal pair. Describe one internal transfer before the architectural commit.
4. **Performance models.** Ten instructions enter a five-stage, one-cycle-per-stage pipeline. There are two isolated load-use bubbles and all other hazards are resolved. Compute cycles and elapsed time at 1.5 ns. A reference machine takes 4 ns per instruction for the same ten instructions. Compute the speedup. Explain why increasing pipeline depth can change both cycle time and the number of lost cycles.
5. **Cache behavior.** A cold direct-mapped cache has four sets and 16-byte lines. Read byte addresses `0, 8, 64, 68, 16, 0, 20`. Compute hit/miss outcomes and average access cost when a lookup costs two cycles and each miss adds 14 cycles. Explain how the first conflict arises.
6. **Translation and I/O.** With 4 KiB pages, process P maps virtual page two to frame nine. Process Q maps the same page to frame four. Both read virtual address `0x2345`. Find both physical addresses. For a failed write to a present but read-only page, explain how this differs from a TLB miss. Summarize how the operating system can use interrupts to observe completed I/O.

<details><summary>Model answers and point allocation</summary>

1. Big-endian `0x7F80` = 32,640. Little-endian `0x807F` = 32,895 unsigned and −32,641 signed (6). The eight-bit signed and unsigned exact sums are both 128. The stored value is `0x80`, unsigned carry is false, and signed overflow is true (10). For example, a language may raise on overflow or define modular arithmetic. Justify the distinction between the type's operator semantics and the stored bits (4).
2. Let $p=A$ XOR $B$. The sum is $p$ XOR $c$. The carry is $(A\land B)\lor(p\land c)$, where the first term generates and the second propagates (10). The pairs are `(15,0), (0,0), (0,0), (1,0)`. Reset beats enable and hold leaves the incoming state unchanged (10).
3. The first word is ADDI x5,x0,−1 and writes `FFFFFFFF`. The second is ADDI x6,x5,2 and writes `00000001` (10). Current operands differ, so fall through to 44. Equal operands select 40 + 12 = 52 (6). For example, decode causes the sign-extended immediate and source register to reach the ALU inputs before writeback (4).
4. Ideal count is $10+4=14$. Add two bubbles to get 16 cycles, or 24 ns (8). The reference takes 40 ns, so speedup is $40/24=5/3$ (6). More stages may shorten each cycle through smaller logic paths but can delay availability and increase control hazard penalties (6).
5. The blocks are 0, 0, 4, 4, 1, 0 and 1, giving miss, hit, miss, hit, miss, miss and hit (10). Mean = $2+(4/7)\times14=10$ cycles (6). Blocks 0 and 4 select set zero, so block 4 replaces block 0 (4).
6. The offset is `0x345`. The frame bases are `0x9000` and `0x4000`, giving `0x9345` and `0x4345` (8). A TLB miss can be resolved from an authorized mapping. The read-only write fails a permission check (6). A device can interrupt after reporting completion. The handler checks status, advances the request state and returns the buffer through the driver's completion path (6).

</details>
