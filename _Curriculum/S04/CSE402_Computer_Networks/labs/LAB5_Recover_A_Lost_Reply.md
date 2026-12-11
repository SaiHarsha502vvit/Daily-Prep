> [B4-NET syllabus](../README.md) · [Lesson 5](../lectures/L05_Remote_Requests_And_Retries.md)

# Lab 5. Recover the receipt after a lost reply

Allow two hours. Use Python 3.10 or later with its standard sqlite3 module. Run commands from `labs/`. You are implementing the service boundary. The test harness models network loss by discarding a completed call's reply and opening a fresh connection to the same database.

1. Begin with five seats. Request R books three, its reply is lost, then S books one. Write down the remaining seats now and the remaining seats reported in the original R receipt. Explain why both numbers are meaningful.
2. Copy [receipts.py](lab5/receipts.py) to your workspace. Implement its one function using the two tables created by the [checker](lab5/check_lab.py). Each request ID is a nonempty string and each quantity is a positive integer. Treat those as input preconditions. The supplied database connection has no open transaction and uses Python's default sqlite3 transaction settings.
3. Return `("accepted", remaining)` for sufficient stock and `("refused", remaining)` otherwise. Remember both outcomes. A matching retry returns the first receipt. Reusing an ID with a different quantity raises `ValueError`. Two independent connections can call the function at once. A failed receipt write must roll back the stock change.
4. Run `python lab5/check_lab.py PATH_TO_YOUR_COPY`. Expect four tests and `OK`. Trace which test would fail if you committed the stock update before inserting the receipt.

**Assessment, 10 points.** Award two for the lost-reply trace, four for handling replays and conflicting payloads, two for reasoning about two writers and two for explaining rollback. Submit the implementation, test output and a timeline with a marked commit point.

<details><summary>Reference and interpretation</summary>

Run `python lab5/check_lab.py lab5/reference/receipts.py` to check the [reference](lab5/reference/receipts.py). A write transaction starts before the lookup. A second writer waits, then sees the first writer's receipt. Storing the receipt and stock update in the same transaction lets them survive or roll back together. R's receipt reports two remaining at its commit. The live stock after S is one. The harness tests local SQLite locking and restart by reconnecting. Multi-region replicas and loss of the database itself require additional assumptions.

</details>
