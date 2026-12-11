> [Project brief](PROJECT_Ticket_Office.md) · [Course syllabus](../README.md)

# Ticket office project rubric

The project is worth 20% of the course grade. Award up to 100 project points. Run `python -B check_project.py submission` from `project/` before reviewing the report. Record the checks that pass and use the rows below to mark both the implementation and the evidence.

| Area | Points | Syllabus outcomes | Full credit | Partial credit |
| --- | --- | --- | --- | --- |
| Historical load and schema | 20 | 3, 4, 5 | 8 for keys and referential or check constraints, 6 for preserving historical rows and generated IDs, 6 for explaining dependencies and any deliberate repetition. | Grade each part against the corresponding evidence. Output without a key or dependency explanation earns at most 14. |
| Reservations, payments and release | 30 | 1, 5, 9 | 12 for all-or-nothing reservations, quota and frozen price, 8 for single booking of a receipt across sessions, 10 for correct expiry, refund and waiting order. | Award points for the invariants that hold under the relevant checks. A failing race earns no points for the invariant it breaks. |
| Reports and audit | 10 | 1, 2, 5 | 4 for accurate day and event totals, 3 for the price audit, 3 for queue positions and effective privileges. | Deduct the points for the missing or incorrect result. |
| Indexes and execution evidence | 15 | 6, 7, 8 | 4 for keeping within the index budget and naming write costs, 5 for reproducing both query results and plans, 6 for explaining changed nodes and page accesses. | A timing claim without plan or page evidence earns no plan-explanation points. Equal counts can earn credit when the explanation follows the evidence. |
| Migration and restart | 15 | 5, 9, 10 | 7 for correct backfill and compatible registration, 3 for a lock and restart plan for migration, 5 for correctly predicting and verifying the crash and receipt replay. | Mark the migration behaviour and the recovery explanation independently. A restart report must identify which writes committed. |
| Independent reasoning | 10 | 5, 8, 9, 10 | 4 for a before-and-after transaction trace that fits the code, 3 for an independent test, 3 for one justified trade-off and one observed limitation. | Award the points for each reproducible part. |

Give zero for an item where there is no runnable code or defensible evidence for that item. The checker samples behaviours. In the review, change one input and ask the student to predict the result before executing it. Good probes include a one-cent refund rounding case, the exact expiry minute, a receipt sent twice for different orders, or a filter that matches most of the ledger.
