> [B1-ARCH syllabus](../README.md) · [Lesson 2](../lectures/L02_Gates_Adders_And_Registers.md)

# Lab 2. Trace a clocked counter

Allow 90 minutes. Use Python 3.10 or later. Run commands from `labs/`. Each call represents one active clock edge. The program computes a logical state transition without measuring gate delays.

1. Write the eight-row truth table for a one-bit full adder. Compare `0 + 0 + 1`, `0 + 1 + 1` and `1 + 1 + 1`. Each operand and the incoming carry is a bit. Return two integers `(sum_bit, carry_out)`.
2. Copy [circuit.py](lab2/circuit.py). Implement `full_adder` using logic operations. Implement `clock_edge` by composing four full adders for an increment from bit zero upward. Use an initial carry of one and a second operand of zero. Capture all result bits at the clock edge.
3. Define priority in the implementation. If reset is asserted, return `(0, 0)`. Otherwise an edge with enable clear holds the old four-bit word with carry zero. With enable set, return the incremented four-bit word and its unsigned carry. Inputs satisfy the four-bit or Boolean constraints.
4. Run `python lab2/check_lab.py PATH_TO_YOUR_COPY`. Expect three tests and `OK`. Submit your truth table, a trace starting at 14, and a new case that distinguishes reset priority from enable priority.

**Assessment, 10 points.** Three for derivation, four for matching the checked circuit model, and three for the trace and distinguishing case.

<details><summary>Reference and check</summary>

Run `python lab2/check_lab.py lab2/reference/circuit.py` for the [reference](lab2/reference/circuit.py). At state 15, enable and reset asserted together produce state 0 with carry zero. If enable took priority, the output would have state 0 with carry one. The complete observation reveals the defect even when both models leave the same four state bits.

</details>
