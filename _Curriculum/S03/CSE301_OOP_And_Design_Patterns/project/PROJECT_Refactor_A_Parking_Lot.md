# Capstone. Refactor a parking lot

Allow six to eight hours. Start from the parking-lot exercise in [OOP-PS3](../../../../06_OOP_Design/06b_PROBLEM_SETS.md#problem-set-oop-ps3--low-level-design-lld) and the [low-level design walkthrough](../../../../06_OOP_Design/07_LLD_Solved_Problems.md). The sample splits mutable spot occupancy from active tickets. Use the same domain and design a version in which those facts cannot come apart. You can reuse ideas from the sample or write your own representation.

## Milestone 1. Trace the design

Consider two threads asking for the last medium spot. Write an interleaving in which a separate availability check and claim would oversell the spot. Then trace an old ticket from issue to departure and spot reuse. State what a stale request to vacate should do to the newer ticket.

## Milestone 2. Implement the contract

Implement `ParkingLot.java` for one in-memory lot. Spot IDs and plate strings are case-sensitive. The checker supplies non-null values.

| API | Contract |
| --- | --- |
| `Size` enum | `SMALL`, `MEDIUM`, and `LARGE`. |
| `Spot(String id, Size size)` record | An immutable named spot. |
| `Ticket(long id, String spotId, String plate)` record | An immutable parking session. IDs are unique across successful placements in this lot, including sessions that have ended. |
| `ParkingLot(List<Spot> inventory)` | Keep your own inventory. Reject a blank or duplicate spot ID with `IllegalArgumentException`. |
| `Ticket park(String plate, Size vehicleSize)` | For a nonblank plate, choose the free spot of exactly that size whose ID comes first lexicographically. Record the placement atomically. Blank plates raise `IllegalArgumentException`. An already parked plate or no compatible spot raises `IllegalStateException`. |
| `void vacate(long ticketId)` | Free the spot associated with that active ticket. Use `IllegalArgumentException` for an unknown or stale ticket and leave current parking sessions intact. |
| `int available(Size size)` | Return the free spots of exactly that size at a consistent point during the call. |

The class owns its mutable state and supports concurrent calls within the same instance. Use one synchronization boundary for a change and the checks that authorize it. The project has no database, payment, or reservation expiry requirements.

## Milestone 3. Verify and defend

From the course directory, run these commands with JDK 21. Run the second after compilation succeeds.

```powershell
javac -d out project/ParkingLotCheck.java PATH_TO_YOUR_COPY/ParkingLot.java
java -cp out ParkingLotCheck
```

Expect `Parking lot checks passed.` Use the [reference](reference/ParkingLot.java) after attempting your design. The checker exercises exact fit, inventory ownership, stale and duplicate requests, and 40 contests for the final spot. Those runs can expose failures. The explanation of the synchronization boundary is also required.

Submit your implementation and a one-page design review. Show which operation owns the concurrency boundary and trace an unsuccessful request to show its state effects. Explain the cost of finding a spot and looking up a ticket. Then sketch what changes with two application processes and a shared database. For example, use the [database course project](../../CSE302_Databases_And_SQL/project/PROJECT_Ticket_Office.md) to compare the role of a database constraint and a transaction with the role of the local lock.

| Points | Evidence |
| ---: | --- |
| 25 | Traces describe both concurrent selection and stale-ticket behaviour. |
| 35 | The checker passes and the implementation keeps occupancy private and consistent. |
| 25 | The review explains the protected operations, data representation, and operation costs. |
| 15 | The database sketch identifies an invariant enforced across processes and links it to a constraint or atomic state change. |
