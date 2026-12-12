> [Syllabus](../README.md) · [Chapter 10 performance analysis](../10_Performance_Analysis.md)

# Project. Compare two architecture timing budgets

Reuse the existing CSE204 pipeline, prediction, cache, and translation models to compare two configurations. The B1 project follows register and PC state. Here the deliverable is a budget that explains where the cycles went. Allow six hours. Use Python 3.10 or later and its standard library.

## Interface

Copy [the starter](budget.py) and implement `evaluate(instructions, branches, data_accesses, page_accesses, resident_pages, config)`. The first five inputs follow the existing lab contracts. The branch, data, and translation inputs are observation streams for the same interval. Lengths can differ. A reported cycle total is the sum of modeled costs across those streams. The base schedule includes nominal access timing, and the event prices below add penalties. Assume no overlap between penalties. The result is a comparative estimate under these assumptions.

When run through the checker, these existing references are available as imports:

| Import | Contract |
| --- | --- |
| `pipeline.schedule` | [Lab 1](../labs/LAB1_Trace_Pipeline_Hazards.md) for base cycles, already including load-use stalls. |
| `policy_trace.predict` and `policy_trace.cache_trace` | [Lab 2](../labs/LAB2_Trace_Branch_And_Cache_Policies.md) for direction misses and transferred bytes. |
| `translation_trace.trace_translations` | [Lab 3](../labs/LAB3_Trace_TLB_Refills.md) for hits, successful walks, and faults. |

Use valid lab inputs. Preserve the inputs and configuration. Use only the public functions above so that the component checks still apply.

| Config keys | Meaning |
| --- | --- |
| `clock_ps` | Positive period in picoseconds. |
| `branch_initial`, `branch_penalty` | Initial counter state (0–3) and extra cycles per misprediction. |
| `line_bytes`, `sets`, `ways`, `write_back`, `write_allocate` | Cache geometry and policies, as in Lab 2. |
| `fill_cycles`, `write_byte_cycles` | Extra cycles per filled line and per byte written across the cache boundary. |
| `tlb_entries`, `tagged`, `walk_cycles`, `fault_cycles` | Lab 3 settings, extra cycles per successful walk, and extra cycles per fault. A fault price already includes its failed lookup path. |

Return a dictionary with exactly these fields. Each value is a Python `int`.

- `branch_misses`, `read_bytes`, `write_bytes`, `walks`, and `faults`.
- `pipeline_cycles`, `branch_cycles`, `cache_cycles`, and `translation_cycles`. Divide cache read bytes by line size to count fills. Charge hits no extra translation cycles.
- `total_cycles` as the sum of the four cycle contributions and `elapsed_ps` as their sum times the clock period.

From the CSE204 course root, run:

```text
python project/check_project.py PATH_TO_YOUR_COPY
```

Expect six tests, `OK`, and `Assessment checks passed.` The [reference](reference/budget.py) passes with `python project/check_project.py project/reference/budget.py`.

## Deliverables and grading

| Evidence | Points |
| --- | ---: |
| Runnable budget with the prescribed fields, units, and checker results. | 40 |
| Trace a fixture from [the checker](check_project.py). Predict each cost before running it and explain discrepancies. | 25 |
| Change one architectural parameter and one event price under a new workload. Compare event counts, cycles, and elapsed time. | 25 |
| Explain where this serial model would diverge from a real CPU. Give one observation that could check your explanation. | 10 |

Spend two hours on the interface and checks, two on the comparison, and two on the report. The checker includes a faster-clock configuration that takes more cycles. Compare total time before deciding which configuration wins.

<details><summary>Reference comparison</summary>

The baseline fixture takes 8 pipeline cycles, 8 branch cycles, 76 cache cycles, and 360 translation cycles. Total time is 452 × 250 = 113,000 ps. The alternative takes 472 cycles, but at 200 ps per cycle finishes in 94,400 ps. It is about 1.20 times as fast in this model. Its lower write traffic helps, while extra page walks and a higher branch penalty cost cycles.

</details>
