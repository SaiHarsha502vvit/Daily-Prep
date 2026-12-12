> [CSE204 syllabus](../README.md) · [Pipeline timing](../03_Pipelining.md#section-challenge) · [Existing hazard challenge](../04_Pipeline_Hazards.md#section-challenge)

# Lab 1. Schedule the existing load-use trace

Allow 90 minutes. Use Python 3.10 or later with the standard library. In the [B1 CPU lab](../../../S01/CSE104_Computer_Systems/labs/LAB3_Execute_A_Short_Instruction_Trace.md), you traced which values change. This exercise adds the cycle when each instruction executes.

Use the single-issue, in-order IF–ID–EX–MEM–WB model from Chapters 03–04. Operands in this lab, including store data, must be available at the start of EX. ALU results can be forwarded at the start of the next cycle. A load result can be forwarded at the start of the cycle after MEM. A store takes a WB slot for timing purposes and writes no register. Register x0 is always zero. Assume one-cycle memory hits, separate instruction and data paths, and no branches or other stalls.

1. Take the five instructions in the [hazard challenge](../04_Pipeline_Hazards.md#section-challenge). Predict each EX cycle. Mark the bubble in EX and identify the register that caused it.
2. Copy [the starter](lab1/pipeline.py). Implement `schedule(instructions)`. Each input record is `(operation, destination, sources)`. The operation is `"alu"`, `"load"`, or `"store"`. The destination is a register number 0–31 or `None` for a store. Sources are a tuple of register numbers. The input is an ordered list or tuple of valid records. Preserve it.
3. Return `(total_cycles, ex_cycles, stall_cycles)` with an integer total and two tuples of one-based cycle numbers. Count through the final WB slot. Return `(0, (), ())` for an empty trace. Count a stall by the cycle in which EX has the bubble.
4. From `labs/` run `python lab1/check_lab.py PATH_TO_YOUR_COPY`. Expect five tests and `OK`. The checker uses register readiness to verify 1,555 generated traces in addition to the named cases.
5. Compare the original trace with the same trace containing the independent load from the chapter challenge. Explain why both take ten cycles even though one retires more instructions. Add a distinct case whose second stall occurs after the first.

**Assessment, 10 points.** Three for the hand trace, four for the implementation and checker, and three for the comparison and new case.

<details><summary>Reference and expected result</summary>

Run `python lab1/check_lab.py lab1/reference/pipeline.py` from `labs/` for the [reference](lab1/reference/pipeline.py). The original trace returns `(10, (3, 4, 6, 7, 8), (5,))`. The added independent load occupies cycle 5 in EX, so the longer trace also finishes in cycle 10.

</details>
