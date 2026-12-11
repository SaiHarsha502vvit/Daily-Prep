> [B2-SE syllabus](../README.md) · [L01](../lectures/L01_Requirements_And_Compatibility.md)

# Lab 1. Change a CLI without breaking its callers

Allow two hours. Use JDK 21 and Python 3.10 or later. Create a working directory outside the curriculum and copy the [B1-PROG reference](../../../S01/CSE102_Programming_Fundamentals/project/reference_solution/BatchCli.java) as `BatchCli.java`. Leave the original course example in place. Run [the lab checker](check_lab1.py) from `labs/`, replacing `PATH_TO_WORK` with your working directory.

```bash
python check_lab1.py PATH_TO_WORK
```

## Acceptance contract

Support the new invocation `BatchCli --summary-only CAPACITY FILE`. It applies the existing booking and validation rules. When the file can be read, it prints exactly the summary line on stdout and exits 0. It suppresses all per-line decisions and errors, while retaining their counts. An unreadable file still prints `cannot read file` on stderr and exits 2. A missing argument gives the existing `usage: BatchCli CAPACITY FILE` message and exits 2. All prior invocations retain their observable behaviour.

1. Predict both reports for capacity four and lines `A,3`, `B,2`, `A,1`. Run the starter through the checker. The B1-PROG cases pass and the new functionality fails.
2. Add the option near the existing argument checks. Keep the same capacity and path parsing logic. Thread the mode into reporting. Keep the calculation of acceptances, refusals and invalid rows shared.
3. Run the checker again. The eight B1-PROG cases and all three new cases must pass. The final line is `RESULT: ALL PASS`.
4. Submit your change and a short review description. Include the caller problem, the one new option, the reproduced tests, and a prediction for an unsupported option.

<details><summary>Reference change</summary>

Check whether the first argument is `--summary-only`, then use an argument offset of one for that mode. Require exactly two positional arguments after taking the option into account. Reuse the original capacity parsing and file read with the new offset. Carry a `boolean summaryOnly` into the code that emits row messages. Conditionally skip those row writes while leaving the state updates and counter increments alone. Always emit the final summary. See the [reference diff](lab1/summary_only.patch).

</details>

For the independent exercise, change a copy so the new option suppresses detailed output but the default invocation suppresses it too. Predict which compatibility assertions fail, then run the checker on that copy to confirm. A quiet default would surprise existing callers even when the summary itself is correct.
