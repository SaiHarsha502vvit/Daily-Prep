# Worked sheets. Object contracts and design

Allow 45 minutes per sheet. Each sheet is worth 20 points. Use the existing [OOP problem sets](../../../../06_OOP_Design/06b_PROBLEM_SETS.md) for further practice.

## Sheet 1. Choose a pattern from the contract

1. **Boundary conversion (10 points).** Clients call `quote(id)` and expect integer cents. A vendor feed gives a text price, and some values contain fractional cents. A product owner also wants a count of failed and successful quote attempts. Define the two responsibilities and the call sequence for `"6.275"` followed by `"6.27"`. State which tests could catch a silent round down.
2. **Behavioral substitution (10 points).** A mutable range promises `setStart(start)` changes only the start, and valid ranges always satisfy start ≤ end. A subtype preserves the length by shifting the end when the start changes. Show a valid call that violates the base contract. Sketch a pair of interfaces that lets the two types share a read-only view and makes the mutation promise explicit.

<details>
<summary>Worked answers</summary>

1. The adapter translates the request and converts the vendor text exactly (3). A decorator around the adapter counts attempts while preserving results and errors (3). The first quote increments the count to one and fails exact conversion. The second increments it to two and returns 627 (2). Assert the rejection and that the original failure reaches the caller. Also assert 627 for the valid input (2).
2. Start at [2, 8] and call `setStart(4)`. The base postcondition requires [4, 8], while the subtype produces [4, 10] (4). Both can implement a read-only range interface with start and end queries (2). The ordinary range can offer an independent-endpoint setter under its existing precondition. The fixed-length version can separately offer a move operation with a same-length postcondition (4).

</details>

## Sheet 2. Keep lifecycle transitions consistent

1. **Ownership and notification (10 points).** A library copy has two states, available and borrowed. It can be checked out once until returned. An optional analytics observer may fail. Give the valid transitions, say which state the observer should see after a checkout, and describe what happens when analytics fails and a second checkout arrives.
2. **Select and claim (10 points).** Two threads both read that the only resource is free. Each assigns it to a different student after reading. Write the shortest interleaving that violates the one-owner invariant. Give one in-memory fix and one database-backed fix suitable when requests come from two processes.

<details>
<summary>Worked answers</summary>

1. Checkout moves available → borrowed. Return moves borrowed → available. Invalid transitions leave the state unchanged (4). Publish after checkout succeeds, so the observer sees borrowed (2). If analytics fails, keep the checkout and report its delivery failure. The second checkout fails while borrowed and emits no accepted checkout event (4).
2. A reads free, B reads free, A claims and reports success, B overwrites the same slot and reports success. Two students now have success records for one slot (4). In memory, guard the read and state update in one critical section, with inspection using the same synchronization policy (3). Across processes, an atomic conditional database update can claim a row only while free. Check the affected-row count to decide whether the claim succeeded (3).

</details>
