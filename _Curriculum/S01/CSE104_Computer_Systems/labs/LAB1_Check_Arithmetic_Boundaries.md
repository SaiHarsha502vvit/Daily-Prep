> [B1-ARCH syllabus](../README.md) · [Lesson 1](../lectures/L01_Fixed_Width_Words.md)

# Lab 1. Design checks for arithmetic at the storage boundary

Allow 90 minutes. Use Python 3.10 or later. Write your predictions first. Run commands from `labs/`.

1. Fill in a four-row table for `7F + 01`, `FF + 01`, `80 + FF`, and `40 + 3F` on eight-bit words. Give the stored byte and both overflow signals. Then interpret both operands as two's-complement values and check each prediction against the signed range.
2. Copy the [starter](lab1/words.py). Implement `decode_signed(bits, width)` and `add_words(left, right, width)`. The width is an integer from 1 through 32. Inputs are bit patterns in `[0, 2**width)`. Return `(result_bits, unsigned_carry, signed_overflow)`, with Booleans for the flags. You can assume the inputs meet the preconditions.
3. Run `python lab1/check_lab.py PATH_TO_YOUR_COPY`. Expect four tests and `OK`. The [checker](lab1/check_lab.py) compares all operand pairs for widths 1 through 6 against an exact-integer oracle, and checks named 8-bit and 32-bit boundaries.
4. Give a new four-bit vector where signed overflow is true and unsigned carry is false. Give another where signed overflow is false and unsigned carry is true. Explain how they would expose an implementation that reused one flag for both.

**Assessment, 10 points.** Three for the trace, four for the passing implementation, and three for the two new checks with a correct explanation.

<details><summary>Reference and expected results</summary>

Run `python lab1/check_lab.py lab1/reference/words.py` to check the [reference](lab1/reference/words.py). The eight-bit rows give `(80, false, true)`, `(00, true, false)`, `(7F, true, true)`, and `(7F, false, false)` in hexadecimal. In four bits, `7 + 1` stores `8` with no unsigned carry and a signed overflow. `F + 1` stores `0` with unsigned carry and no signed overflow.

</details>
