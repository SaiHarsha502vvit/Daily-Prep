# Lab 3. Publish a placed order

Allow 75 minutes. Use JDK 21 and the order from [Lab 2](LAB2_Adapt_Quotes_And_Protect_Orders.md). Start with the existing [Observer example](../../../../06_OOP_Design/08_Design_Patterns_Java/03_behavioral_patterns.md#9-observer--notify-when-state-changes). Here the audit and metrics listeners observe an accepted order. The order decides whether placement is valid.

## 1. Predict and implement

The audit listener succeeds, the notification listener throws, and the metrics listener succeeds. Predict the call order, the final order state, and what should happen if the caller repeats placement. Also predict what the listeners see when the order is empty.

Create `OrderPlacement.java` with the following API.

| Type or method | Responsibility |
| --- | --- |
| `OrderPlaced(List<OrderPricing.Line> lines, long totalCents)` | A record carrying the immutable line snapshot and total after placement. |
| `Listener` | An interface with `void onPlaced(OrderPlaced event)`. |
| `DeliveryFailure(int listenerIndex, RuntimeException error)` | A record with the failed listener's zero-based position and the thrown exception. |
| `OrderPlacement(List<Listener> listeners)` | Snapshot the listener list in the given order. |
| `List<DeliveryFailure> place(OrderPricing.Order order)` | Ask the order to place. If it rejects, let the exception propagate and call no listeners. Otherwise pass the event to each listener once in order. Collect runtime exceptions and keep notifying. Return an immutable list of failures. |

Run the checker from CSE301 after creating your file. It uses the previous lab's model.

```powershell
javac -d out labs/OrderPlacementCheck.java labs/reference/OrderPricing.java PATH_TO_YOUR_COPY/OrderPlacement.java
java -cp out OrderPlacementCheck
```

Expect `Order placement checks passed.` Consult the [reference](reference/OrderPlacement.java) after attempting the lab.

### Explain the failure boundary

In the trace above, audit, notification, and metrics run in that order. Placement succeeds and returns one delivery failure at index 1. Repeating placement is rejected by the order before any observer runs. The empty order is rejected before publication too.

This single-process exercise defines synchronous, best-effort delivery. If the process stops after placement, reporting a failure to the caller cannot recover the lost event. Explain how storing the order and an event together in the same database transaction, then delivering the recorded event separately, would address that failure. Identify where a receiver could deduplicate a retry.

| Points | Evidence |
| ---: | --- |
| 4 | Valid placement publishes immutable values. Rejected placement calls no listeners. |
| 3 | Listener order, independent delivery attempts, and failure reporting pass the checker. |
| 3 | The explanation distinguishes accepted domain state from delivery and identifies the retry boundary. |
