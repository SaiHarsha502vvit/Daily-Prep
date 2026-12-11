> [B1-ARCH syllabus](../README.md) · [Lesson 3](../lectures/L03_Decode_An_Instruction.md)

# Lab 3. Execute a short instruction trace

Allow two hours. Use Python 3.10 or later. Work from `labs/`. The model starts after a 32-bit instruction word has been fetched. Inputs are valid 32-bit words, a four-byte-aligned program counter and 32 unsigned 32-bit register values with `x0 = 0`.

1. Trace `FFF00293`, `00228313`, `006283B3`, `00038463` at byte addresses 0, 4, 8 and 12 respectively. Record which register or PC changes at each step.
2. Copy the [starter](lab3/cpu.py). Implement `step(pc, registers, instruction)` for `ADDI`, `ADD` and `BEQ`. Use the fields in Lesson 3. Modify the destination register in place for a supported addition except when it is register zero. Return the next PC after retaining its low 32 bits. Reject a taken branch to a non-four-byte-aligned address and unsupported encodings with `ValueError`. A rejected instruction changes no registers.
3. Run `python lab3/check_lab.py PATH_TO_YOUR_COPY`. Expect six tests and `OK`. Add a new test where an offset goes backwards and branch registers differ. Predict the result before running it.
4. Explain which instruction fields affect the PC during a taken branch and which state must stay unchanged.

**Assessment, 10 points.** Three for your trace, five for the checks, and two for the new case and reasoning about state.

<details><summary>Reference and check</summary>

Run `python lab3/check_lab.py lab3/reference/cpu.py` for the [reference](lab3/reference/cpu.py). The first three instructions produce `x5 = FFFFFFFF`, `x6 = 00000001`, and `x7 = 00000000`. The fourth is taken because x7 equals x0. It jumps from PC 12 to PC 20. The word `FE108EE3` encodes a negative branch offset of four bytes with both operands x1. A variant with differing registers falls through to PC + 4.

</details>
