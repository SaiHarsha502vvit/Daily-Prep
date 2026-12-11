> [B1-ARCH syllabus](../README.md) · [Lab 1](../labs/LAB1_Check_Arithmetic_Boundaries.md)

# L01. Which number did the machine store?

| | |
| --- | --- |
| **Why this matters** | A signed sensor byte can turn into a plausible positive value when decoded as unsigned. An arithmetic check can pass the unsigned range and exceed the signed range. |
| **Learning outcomes** | Decode a stored word, derive the modulo result of addition, distinguish two overflow conditions and reconstruct a word from bytes in address order. |
| **Time and route** | Introduction 15 minutes · Worked trace 25 minutes · Practice 20 minutes · Lab 90 minutes. |
| **Tested with** | The Python lab compares the signed decoding and flags to exact-integer arithmetic for small word widths and selected machine-width boundaries. |

## Before you start

A bit has value zero or one. The rightmost position in a binary number has weight one. The weights double as you move left. One hexadecimal digit represents four bits, so `0x7F` represents `0111 1111`. A byte has eight bits.

## The big picture

```mermaid
flowchart LR
  A["left and right words"] --> B["exact sum extends beyond width if needed"]
  B --> C["keep the low w bits"]
  B --> D["unsigned carry"]
  A --> E["interpret operand signs"]
  C --> F["interpret result sign"]
  E --> G["signed overflow"]
  F --> G
```

**How to read this diagram.** The middle branch selects the fixed width. The other branches ask whether the exact answer fit in a chosen numeric range. Both questions examine the same addition from different interpretations.

## From bits to values

For an unsigned word of width $w$, the weights are $1,2,4,\ldots,2^{w-1}$. In two's complement the top bit instead has weight $-2^{w-1}$. For a top bit of one, that change subtracts $2^w$ from the unsigned interpretation. For a top bit of zero, the value stays the same. An eight-bit pattern therefore has unsigned range 0 through 255 and signed range −128 through 127.

| Bits | Unsigned | Signed | Why |
| --- | ---: | ---: | --- |
| `0111 1111` | 127 | 127 | Top bit clear. |
| `1000 0000` | 128 | −128 | Subtract 256. |
| `1111 1111` | 255 | −1 | Subtract 256. |
| `0000 0000` | 0 | 0 | No bits set. |

For $5$ and $-5$ in eight bits, the encoding of $-5$ must add to $0$ modulo 256. The word $256-5=251$ does that. Keeping only the eight low bits of the sum removes the carry and produces one zero encoding.

## Predict the two flags

Add `0x7F` and `0x01`. Predict the low byte and whether the sum fits each range. Repeat for `0xFF + 0x01`.

<details><summary>Worked trace</summary>

| Input bytes | Exact unsigned sum | Exact signed sum | Low byte | Unsigned carry | Signed overflow |
| --- | ---: | ---: | --- | --- | --- |
| `7F + 01` | 128 | 128 | `80` | No | Yes |
| `FF + 01` | 256 | 0 | `00` | Yes | No |
| `80 + FF` | 383 | −129 | `7F` | Yes | Yes |

For addition, operands with different signs have a sum between the two operands, so they cannot overflow the signed range. For same-sign operands, a result whose sign differs indicates signed overflow. Derive that rule from the range, then see whether your implementation can express it with the sign bit alone.

</details>

## Keep byte order separate

The word `0x9C01` comprises the bytes `9C` and `01`. In increasing memory addresses, a little-endian representation stores `01` then `9C`. A big-endian representation stores `9C` then `01`. After reconstructing the same word, its unsigned value is 39,937 and its signed 16-bit value is 39,937 − 65,536 = −25,599. The byte order determines how to assemble the word. The sign rule determines what value the assembled word represents.

## Common misconceptions

An overflow check must name the type and operation. For example, Java's `int` adds in 32 bits and keeps the low bits. An abstract CPU model can compute carry and overflow even if its chosen instruction set exposes neither flag as a separate register. Language rules and machine operations are different contracts. [Java Language Specification §4.2.2](https://docs.oracle.com/javase/specs/jls/se21/html/jls-4.html#jls-4.2.2) · [RV32I integer computation](https://docs.riscv.org/reference/isa/v20260120/unpriv/rv32.html)

## Independent practice

Two consecutive bytes contain `80 FF`. Interpret them first as one little-endian signed word and then as one big-endian signed word. A reviewer suggests that changing endianness only changes the sign. Predict whether these two values support that rule.

<details><summary>Worked answer</summary>

Little-endian assembly gives `FF80`, or −128 signed. Big-endian assembly gives `80FF`, or −32,513 signed. Both top bits are one. Changing the byte order changes the positional weights of the bytes, which can change the magnitude while leaving the sign unchanged.

</details>

## Key terms

| Term | Meaning |
| --- | --- |
| Word width | Number of bits retained in this operation. |
| Carry | Extra bit produced by an addition of unsigned words. |
| Signed overflow | The exact signed sum falls outside the signed range. |
| Endianness | Order of the bytes of a multibyte value at successive addresses. |

## Self-test

1. Decode `0xF0` as an eight-bit signed word. 2. Find the four-bit result of `0x8 + 0x8` and both flags. 3. What width is required to represent +128 in signed two's complement? 4. Give the increasing-address bytes for big-endian `0x0123`. 5. Explain why a four-bit model can exhaustively test additions. 6. Which property makes two inputs with differing sign bits safe from signed addition overflow?

<details><summary>Worked answers</summary>

1. $240-256=-16$. 2. The bits store zero. Unsigned $8+8=16$ generates carry and signed $-8-8=-16$ overflows. 3. Nine bits, with maximum 255. 4. `01 23`. 5. There are $16^2=256$ ordered pairs. 6. Their sum is between the operands, so it stays in the range.

</details>

## On one page

Name the width. Assemble the bytes into a word. Select the numeric interpretation. Retain the low bits and compare the exact result with the range for that interpretation.

**Next:** [Test the boundary cases in Lab 1](../labs/LAB1_Check_Arithmetic_Boundaries.md).
