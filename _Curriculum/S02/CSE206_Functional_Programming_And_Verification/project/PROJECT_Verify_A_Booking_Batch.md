> [Syllabus](../README.md) · [Lab 1](../labs/LAB1_Check_A_Pure_Transition.md) · [Lab 5](../labs/LAB5_Check_An_Untyped_Boundary.md)

# Project. Verify a booking batch

Implement `applyBatch(initial, raw)` using the [starter](batch.ts) and the Lab 1 and 5 modules. Assume a valid initial state and a finite dense array of ordinary JSON-like input values. Process items in order. For each input append one receipt. On decode error append `invalid` with the decoder's reason. On a domain refusal append `refused` with the transition's reason. In both cases retain the current state. On success adopt the new state and append `applied` with its available count. Return the final state and the ordered receipts. Leave input values untouched.

From the course root, check your candidate this way. Keep the support files named `booking.ts` and `commands.ts` to match the imports.

```text
python labs/grade.py PATH_TO_YOUR_COPY project/check.cjs --support labs/lab1/reference/booking.ts --support labs/lab5/reference/commands.ts
```

Use `project/reference/batch.ts` for the reference run. Expect `PASS: mixed batch, empty and invalid batches, and seven split points`.

## Deliverables and grading

| Work | Points |
| --- | ---: |
| Predict the full state and receipt sequence for the fixture in [the checker](check.cjs). Name the accumulator invariant in terms of processed prefixes. | 20 |
| Pass the checker through the provided CLI, run one independent adversarial fixture, and document the command and expected output. | 30 |
| Prove by induction on processed items that availability stays in range and there is exactly one receipt for each processed item. Cover invalid, refused and applied branches. | 30 |
| Prove that splitting a batch and resuming with its intermediate state gives the same final state and concatenated receipts. State the assumptions about purity and order. | 20 |

<details><summary>Proof outline</summary>

The empty prefix has a valid state and zero receipts. The next item appends one receipt in each branch. In the invalid and refusal branches, reuse the old state. In the applied branch, the transition preserves the invariant from Lesson 1. The induction proves the claim for every prefix. For any split, the first run reaches exactly that prefix state. Induction on the suffix proves both executions produce the same successive states and next receipts. Deterministic decoding and transition are the hypotheses that let each step agree.

</details>
