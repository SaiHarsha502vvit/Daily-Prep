> [Syllabus](../README.md) · Lessons 1–3

# Sheet 1. Derive arithmetic, logic and instruction state

Allow 90 minutes. Each of the six problems is worth five points. Award three points for a derivation or trace and two for the correct result and assumptions.

1. Interpret `01 81` in increasing address order as a little-endian 16-bit unsigned word, then as a little-endian 16-bit two's-complement word. Repeat for big-endian.
2. Add `0xE` and `0xE` in four bits. Record the stored word and both overflow flags. Produce a nearby case that changes only one of the flags.
3. Write sum and carry expressions for a full adder. Evaluate them on `A=0, B=1, carry_in=1`. Explain why that input catches a carry expression that only uses `A & B`.
4. A four-bit synchronous counter starts at 13. The next three edges have enable asserted. Then reset and enable are both asserted at the fourth edge. Give all state and carry pairs using Lab 2 semantics.
5. Decode `0xFFF00293` into opcode, rd, funct3, rs1 and signed immediate. Give the written bits on RV32I. Then change its destination field to x0 and state the result.
6. A branch at PC `0x40` encodes displacement −8 and compares x1 with x2. Give the next PC when x1 and x2 are equal and when they differ. Give a test that distinguishes a controller using the current PC from one using PC + 4 to compute a taken target.

<details><summary>Worked solutions</summary>

1. Little-endian yields `0x8101`, or 33,025 unsigned and −32,511 signed. Big-endian yields `0x0181`, or 385 in both interpretations. The signed little-endian result subtracts 65,536.
2. Unsigned 14 + 14 = 28, so the low four bits give `C` and carry is true. Signed −2 + −2 = −4 fits, so signed overflow is false. For `E + 1`, −2 + 1 = −1 fits and 14 + 1 = 15 produces no unsigned carry. The signed flag stays false.
3. Let $p=A\mathbin{\mathrm{XOR}}B$. Sum is $p\mathbin{\mathrm{XOR}}c$ and carry is $(A\land B)\lor(p\land c)$. With the stated inputs $p=1$, sum is zero and carry is one. The $A\land B$ term alone is zero and misses the propagated carry.
4. The outputs are `(14,0)`, `(15,0)`, `(0,1)`, `(0,0)`. Reset chooses zero before the fourth edge and suppresses the increment flag.
5. Opcode 0x13, rd 5, funct3 0, rs1 0 and immediate −1 from twelve one bits. The destination word is `FFFFFFFF`. Writing to x0 discards the result and leaves x0 at zero.
6. Equal operands select `0x38`. Unequal operands fall through to `0x44`. The equal-operands fixture distinguishes a control calculation from PC + 4, which incorrectly selects `0x3C`.

</details>
