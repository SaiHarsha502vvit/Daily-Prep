# Final exam. Object-oriented design

Allow 90 minutes. The exam is worth 100 points. State each contract and show one test or trace where requested. A design with equivalent behavior earns the same credit.

## Questions

1. **Substitution and capability (25 points).** An import interface promises `records()` can be iterated twice, yielding the same ordered values. A streaming implementation gives callers a view tied to a one-shot cursor. Write a three-step counterexample. Propose an API that can represent both kinds of import and give a test for the original promise.
2. **Structural patterns (25 points).** A scheduling client asks `durationSeconds(taskId)`. A legacy service returns minutes as decimal text. Another requirement measures the number of attempts, including failed lookups. Propose two components and specify where to handle error cases. For inputs `"1.25"` and `"0.001"`, give the result when the contract permits only nonnegative integral seconds. Compare the design with a high-level facade that reads a duration and checks it against a time budget.
3. **State and events (25 points).** A loan can be returned once. Successful return ends the loan and emits `LoanReturned` to two listeners, archive and metrics. Archive throws. Give the domain transition and notification result under the lab's best-effort contract. Trace a repeated return and explain one test for the event's boundary. Explain why ordering the calls in memory cannot ensure delivery across process failure.
4. **Low-level design and concurrency (25 points).** A workshop has one seat. Holding it creates a unique claim ID, and cancelling a hold requires the current ID. Trace the race when two threads check availability and then write separately. Give a synchronization boundary for one process, a design that rejects stale cancellation after the seat is reissued, and the change needed if there are two service processes.

## Model answers and marking

<details>
<summary>Open after attempting the exam</summary>

1. Load records, iterate once and obtain a nonempty sequence, then iterate again and receive empty or an error. This violates a repeated traversal postcondition (6). Separate a reusable iterable contract from a one-shot cursor contract. The reusable implementation can materialize an immutable sequence if the workload permits. The two APIs can share a record representation (11). The contract test uses at least two records and asserts equality of the ordered traversals, with an exact expected sequence for the first traversal (8).
2. Use an adapter behind the client's interface. Translate minutes by multiplying the exact decimal by 60. Reject malformed values, negative durations, or values that cannot be converted exactly to the selected seconds type (8). `1.25` converts to 75 seconds. `0.001` yields 0.06 seconds and fails the integral-seconds contract (5). A decorator surrounds the adapter and increments on every attempt while preserving the adapter's result or original exception (7). A facade offers a higher-level budget operation and can call the same duration component. Its role is workflow simplification (5).
3. Return changes active to ended before publication (5). Both listeners receive one immutable return event in order. Archive's failure is recorded and metrics is still attempted. The loan remains ended (7). Repeated return fails in the aggregate and does not publish again (4). Test that the state is ended on the first callback and that the notification count does not change on a second return (5). In-memory ordering cannot save an event if the process stops between accepting the change and delivering it. Persisting a pending event with the state change allows a later delivery attempt (4).
4. A and B both read free, then A claims and B claims. Both may report success while only B's assignment remains (5). The hold operation checks and sets state within one critical section. Cancellation and availability queries follow the same synchronization policy (7). Store the current claim ID and cancel only on exact match. A new hold gets a fresh ID, even if it claims the same seat (7). Coordinate via shared storage. A conditional row update or uniqueness constraint inside a transaction arbitrates between processes, and the update qualifies cancellation by the active claim ID (6).

</details>
