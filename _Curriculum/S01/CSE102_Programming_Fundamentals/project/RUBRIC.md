> [Project brief](PROJECT_Booking_Batch_CLI.md) · [B1-PROG syllabus](../README.md)

# Booking batch project rubric

The project is worth 35% of the course grade. Grade each part out of its listed points, for 100 total. Run the supplied checker and read the student's own fixtures and reasoning.

| Area | Points | Outcomes | What earns credit |
| --- | --- | --- | --- |
| Command and parsing | 25 | 1, 5 | 9 for argument and I/O handling, 6 for correct physical line numbers and blank lines, and 10 for field and quantity validation. |
| Booking state | 25 | 1, 2, 3, 4 | 10 for preserving capacity and handling exact fits, 7 for continuing after refusals, and 8 for reporting repeated IDs regardless of their earlier decision. Trace one example to confirm the explanation. |
| Reproducible output | 15 | 5 | 9 for per-line results in input order and 6 for consistent summary counts and exit statuses. |
| Design | 15 | 2, 4, 5 | 5 for useful named methods, 5 for keeping I/O separate from the calculations where practical, and 5 for an explicit state invariant the code preserves. |
| Tests and review | 20 | 1, 6 | 8 for the supplied checks, 8 for two new fixtures that distinguish correct and wrong behaviour, and 4 for explaining the first differing state in one failure. |

Grade each sub-item independently. Award zero for a result the code cannot reproduce. A different design can receive full credit if it preserves the same contract and the learner can explain its behaviour on a fresh input.
