> [B2-SE syllabus](../README.md) · [Rubric](RUBRIC.md) · [Exam](../exam/EXAM.md)

# Project. Release a compatible JSON summary

Your CLI has a detailed report and a summary-only text report. An automation client wants a JSON summary it can parse. Define the change, implement it after the Lab 2 refactor, test the old and new boundaries, and verify the packaged application.

## Feature contract

Accept `BatchCli --summary-json CAPACITY FILE`. Preserve the detailed and summary-only invocations and their exact output and error handling. The new invocation uses the same booking decisions and counts. With readable input, print one JSON object on one stdout line, with exactly these integer fields: `remaining`, `accepted`, `refused`, `invalid`. Key order is optional. Exit 0 and leave stderr empty. For a missing file or invalid invocation, keep the old stderr, empty stdout and status 2.

Example for capacity four and lines `A,3`, `B,2`, `A,1`:

```json
{"remaining":1,"accepted":1,"refused":1,"invalid":1}
```

Avoid changing what the report counts. Choose the rendering mode once after computing the report. The JSON contract carries integers only, so you can write it without adding a dependency. If you extend it to arbitrary text later, use a JSON library to handle encoding and escaping.

## Milestones and deliverables

| Stage | Time | Deliverable |
| --- | --- | --- |
| Requirements and design | 3 hours | Contract table for all three modes and a trace for the example above. Describe the report and the renderer's responsibilities. |
| Implement | 4 hours | Source diff with one JSON output path. Leave existing calculations and boundary checks in place. |
| Verify | 4 hours | Evidence from the old and new checks. Add an independent fixture with at least one invalid line and one refused line. Check its exact counts. |
| Review and release | 3 hours | A short local review note, a named JAR verified from clean classes, and a recovery note naming the prior artifact and its smoke command. |

Put the final Java source into `submission/`. Run `python check_project.py submission` from `project/` with JDK 21 and Python 3.10 or later. The [checker](check_project.py) runs the old compatibility cases, builds a candidate JAR, checks its JSON output, and checks its failure path. The successful final line is `RESULT: ALL PASS`.

For your release note, include the command that builds the archive, the exact fixture, expected JSON values, and what passing compatibility means for the old callers. Keep the earlier Lab 5 JAR for a local recovery drill and demonstrate it with its original summary invocation. The candidate and the prior artifact must have distinct names.

<details><summary>Reference change</summary>

Apply the [reference diff](reference_solution/summary_json.patch) to the result of Lab 2. It recognizes `--summary-json`, derives the same `Report` as the text modes, and prints the four numeric fields for the new mode. Keep both text renderings as they were. The acceptance checker also rejects a candidate that claims a refusal in the JSON object's `invalid` field.

</details>
