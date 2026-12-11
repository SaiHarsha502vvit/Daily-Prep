> [B1-ARCH syllabus](../README.md) · [Lesson 2](L02_Gates_Adders_And_Registers.md) · [Lab 3](../labs/LAB3_Execute_A_Short_Instruction_Trace.md)

# L03. Turn a machine word into a state transition

| | |
| --- | --- |
| **Why this matters** | When a program takes an unexpected path, the instruction bytes and architectural state tell you which operation was requested and which value drove the branch. |
| **Learning outcomes** | Decode RV32I register and immediate fields, calculate a PC-relative target and trace the architectural effects of three instructions. |
| **Time and route** | Assembly 20 minutes · Bit fields and trace 45 minutes · Lab two hours. |
| **Tested with** | The lab runs a Python single-step model with fixed encodings and checks sign extension, zero-register writes, branch selection and alignment. |

## Before you start

Review [signed words](L01_Fixed_Width_Words.md) and [registers](L02_Gates_Adders_And_Registers.md). A register holds 32 bits in RV32I. Register x0 always reads as zero. The program counter (PC) is a byte address. This lab uses fixed 32-bit instruction words and four-byte instruction alignment.

## The big picture

```mermaid
flowchart LR
  PC["current PC"] --> F["fetch instruction word"]
  F --> D["decode fields"]
  D --> R["read operands"]
  R --> X["add or compare"]
  X --> W["commit destination or select next PC"]
  W --> PC
```

**How to read this diagram.** The ISA specifies the architectural result of an instruction. An implementation may overlap operations or schedule internal transfers differently. Follow one architectural step at a time to decide which state becomes visible.

## Separate format, operation and operands

| Field | Bit positions | Role in this subset |
| --- | --- | --- |
| Opcode | 6:0 | Selects integer immediate, register arithmetic, or branch. |
| rd | 11:7 | Destination for both additions. |
| funct3 | 14:12 | Equals zero for each operation studied here. |
| rs1 | 19:15 | First input register. |
| rs2 | 24:20 | Second input for ADD and BEQ. |
| I immediate | 31:20 | Signed 12-bit second operand for ADDI. |
| funct7 | 31:25 | Equals zero for ADD. |

For a branch, reconstruct a signed 13-bit displacement from instruction bit 31 for displacement bit 12, bit 7 for bit 11, bits 30:25 for bits 10:5, and bits 11:8 for bits 4:1. Displacement bit zero is zero. The offset is relative to the address of the branch itself. With four-byte instruction alignment, a taken branch must land on a multiple of four. [RISC-V International RV32I specification](https://docs.riscv.org/reference/isa/v20260120/unpriv/rv32.html)

Predict what the following words will do from an all-zero register file. Follow both register values and the address of the next instruction.

<details><summary>Worked trace</summary>

| PC | Word | Decoded operation | Commit | New PC |
| ---: | --- | --- | --- | ---: |
| 0 | `FFF00293` | `addi x5, x0, -1` | x5 = `FFFFFFFF` | 4 |
| 4 | `00228313` | `addi x6, x5, 2` | x6 = `00000001` | 8 |
| 8 | `006283B3` | `add x7, x5, x6` | x7 = `00000000` | 12 |
| 12 | `00038463` | `beq x7, x0, +8` | x7 equals x0. Write no registers. | 20 |

In the first word, the opcode is `0x13`, rd is 5, rs1 is 0, and the twelve immediate bits are all one. Sign extension preserves the numerical value −1. In the next step its stored encoding plus two is `0x100000001`. The low word is one. In the branch word, instruction bits 11:8 contain four. They supply displacement bits 4:1, so the byte displacement is eight.

</details>

## Controller view

One educational implementation could latch an instruction in fetch, latch its operands in decode, compute in execute, then update a register or PC in writeback. A microprogrammed controller can select a sequence of these internal actions through a control-state table or control store. The table drives enable signals and selects data paths. A hardwired controller can generate controls using logic driven by the current state and decoded instruction. The same architectural result can emerge from either mechanism. The single-step lab groups those transfers into one observable transition.

## Independent practice

Change x7 to one just before the branch at PC 12. Which address follows? Then consider a taken branch with displacement −4 at PC 20. Why would a decoder that forgets sign extension choose a different address?

<details><summary>Worked answer</summary>

With x7 equal to one, comparison with x0 fails and the PC advances to 16. The backward branch goes to 16 from PC 20. A 13-bit unsigned reading of the displacement bits gives 8188. That value represents −4 only after the sign rule subtracts 8192.

</details>

## Common misconceptions

Register names identify locations in the register file. The bit pattern in one location may be interpreted as signed, unsigned or an address by different instructions. A branch position measured in instructions must be converted to bytes before encoding a displacement. Register writeback must also observe the special rule for x0.

## Key terms

| Term | Meaning |
| --- | --- |
| ISA | Contract for instructions and architectural effects. |
| Immediate | Operand encoded inside the instruction. |
| Sign extension | Repeat a signed word's top bit to preserve value in a wider word. |
| PC-relative address | Address calculated by adding a displacement to the specified current instruction address. |

## Self-test

1. What field distinguishes a branch from integer-immediate arithmetic? 2. Which PC value is used as the origin for BEQ? 3. Do any registers change on a BEQ? 4. What is the value of x0 after an ADDI with rd zero? 5. Why does adding two to `FFFFFFFF` yield one in RV32I?

<details><summary>Worked answers</summary>

1. The opcode. 2. The address of that BEQ. 3. No register is written. 4. Zero. 5. Only the low 32 bits are retained, which implements addition modulo $2^{32}$.

</details>

## On one page

Start at the PC. Identify the instruction format from the encoding. Assemble and interpret immediate bits. Read the designated operands and commit the result or branch target within the specified architectural width.

**Next:** [Run the RV32I subset trace](../labs/LAB3_Execute_A_Short_Instruction_Trace.md).
