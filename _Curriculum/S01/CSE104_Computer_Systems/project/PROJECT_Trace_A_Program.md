> [Syllabus](../README.md) · [Lab 3](../labs/LAB3_Execute_A_Short_Instruction_Trace.md) · [Lab 4](../labs/LAB4_Derive_Cache_Hits.md)

# Project. Produce a verified processor trace

Build a runner for the RV32I operations in Lab 3. Then use the sequence of instruction fetch addresses to explain cold and conflict misses in a small instruction cache. A review should be able to reproduce both the functional result and the cache explanation.

## Specification

Implement `run(program, step_limit, step, classify)` in a copy of the [starter](trace_runner.py). A program maps unique aligned 32-bit byte addresses to supported instruction words. Start at PC zero with all 32 registers zero. Work under a nonnegative instruction budget. For every fetched instruction, record its PC and call `step(pc, registers, word)`. Use the next address returned by that operation.

Return a dictionary with keys `pc`, `registers`, `visited`, `cache_hits` and `reason`. Keep all 32 final register words and the final PC. Supply one hit Boolean for each address in `visited` by calling `classify(visited, 8, 2)`. This is a cold two-set direct-mapped cache using eight-byte lines. If the final PC is absent from the program, set reason to `no_instruction`. Otherwise the budget has been exhausted and reason is `step_limit`. Do not invent a completion result for a failed step.

## Deliverables

1. Trace the countdown in [the checker](check_project.py) by hand. State what changes in x1 at each loop, which branch is taken, and where the first two cache misses occur.
2. Implement the runner. The checker injects the reference functions from Labs 3 and 4. Run `python check_project.py PATH_TO_YOUR_COPY` from `project/`. Expect four tests and `OK`.
3. Replace the reference functions with your own checked lab modules in an independent run. Supply one new program and predict its architectural and cache behaviour. Include the machine words or an encoding derivation so a peer can replay it.
4. Explain the distinction between one completed instruction and one clock cycle. Show why the project can report an instruction fetch sequence without deriving the exact execution time on a real processor.

## Rubric

| Criterion | Points |
| --- | ---: |
| Correct forward and backward PC trace with decoded operands and explicit final state | 25 |
| Correct stopping behaviour and reproducible cache trace | 25 |
| Passing integration and independently checked program | 30 |
| Explanation of the performance model and its scope | 20 |

<details><summary>Reference and expected results</summary>

Run `python check_project.py reference/trace_runner.py` to check the [reference](reference/trace_runner.py). The countdown fetches addresses `0, 4, 8, 12, 4, 8, 12, 4, 8`. The load of instruction block 0 misses at address 0 and the load of block 1 misses at address 8. All remaining fetches hit. The branch at the last address 8 is taken and execution reaches PC 16 with x1 equal to zero and no instruction at that address.

</details>
