> [B4-NET syllabus](../README.md) · [Lab 5](../labs/LAB5_Recover_A_Lost_Reply.md)

# L05. The server booked the seat. Where is the reply?

| | |
| --- | --- |
| **Why this matters** | When an application times out, a second click can reserve the same seats twice. Recovering the result requires a contract between caller and service. |
| **Learning outcomes** | Construct two histories with the same client observation, derive a retry invariant and identify where a receipt must become durable. |
| **Time and route** | Core trace 30 minutes · concurrency and limits 25 minutes · independent practice 20 minutes. |
| **Tested with** | The Python and SQLite [lab checker](../labs/lab5/check_lab.py) checks the durable effects, including duplicates on two connections and rollback. The network timeline is a model. |

## Before you start

A TCP acknowledgement records progress at the transport layer. An HTTP message can carry an application result after the operation commits. Revisit [streams and acknowledgements](L03_Connections_Streams_And_Acknowledgements.md) if those two observations sound interchangeable.

## The big picture

```mermaid
sequenceDiagram
  participant C as Booking client
  participant S as Booking service
  participant D as Database
  C->>S: R requests three seats
  S->>D: Commit seat change and receipt for R
  S--xC: Reply lost
  C->>S: Retry R with the same quantity
  S->>D: Read receipt for R
  S-->>C: Original decision and remaining count
```

**How to read this diagram.** Follow request R through the commit, then cover the lost-reply arrow with your hand. The service has evidence that the client cannot see. A later request with the same identifier gives the service enough information to recover that evidence.

## Two possible histories

A client sends a request, waits two seconds and observes a timeout. Predict the remaining capacity given that the server began with five seats.

| History | What actually happened | What the caller observed | Remaining |
| --- | --- | --- | ---: |
| A | The server never received the request. | Timeout | 5 |
| B | The server accepted the request and the reply was lost. | Timeout | 2 |

<details><summary>What can the caller conclude?</summary>

Both values are compatible with the observation. Waiting longer can accommodate a slow reply but cannot reconstruct one that was lost. To recover, ask the server about the same logical operation. Give a fresh identifier only when the user intends a new booking.

</details>

## Derive the invariant

Choose a key stable across retries. Associate it with the original payload and outcome. For a given key, the service must commit at most one stock change. If it commits that change, the matching receipt must survive at the same point. A duplicate with the same payload can then return the original result. A duplicate with a conflicting payload cannot safely claim that result.

| Step | Stored receipts | Live seats | Result visible to caller |
| --- | --- | ---: | --- |
| R books 3 | R accepted, 2 remaining | 2 | First reply lost |
| S books 1 | R and S | 1 | S accepted, 1 remaining |
| Retry R | R and S | 1 | R accepted, 2 remaining |

Notice the difference between a historical outcome and a fresh stock query. If you recompute R's response from live stock after S, the first booking appears to have happened at a different moment. In Lab 5 an SQLite write transaction serializes the lookup and write. If the service committed stock first and crashed before writing the receipt, the retry would find an absent receipt alongside already reduced stock. A single transaction closes that gap for effects in that database.

## Shift one assumption

Suppose the service also sends a confirmation through another system. A local database rollback cannot retract a message that another system has already accepted. One design stores an intent to send in the same transaction as the booking, then a worker delivers it separately. A worker can lose the delivery acknowledgement, so the recipient also needs a way to recognise duplicate delivery if duplicates matter.

1. A request to reserve seven seats is refused when there are five. The service restocks and then sees the same ID. Which result belongs to this request?
2. Receipts expire after one day. A client retries on day three. Which assumption has the service lost?

<details><summary>Worked answers</summary>

1. Under this contract the original refusal belongs to that key. To try after restocking, the caller creates a new operation. 2. The service has lost the evidence distinguishing an old operation from an unseen one. The API needs a retry horizon, longer retention, or another authoritative record.

</details>

## Common misconceptions

A retry count bounds how often the client sends. It cannot establish how many effects were committed. Backoff spaces attempts to reduce load. It does not create a duplicate-detection record. HTTP idempotency concerns the intended effect of repeated identical requests. A service can make a booking POST replayable through an explicit application contract. [RFC 9110 §9.2.2](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2)

## Key terms

| Term | Meaning in the booking case |
| --- | --- |
| Timeout | Deadline passed before the caller received the required response. |
| Idempotency key | Identifier for one logical operation across attempts. |
| Atomic commit | All changes inside the transaction become durable together under the database's stated guarantees. |
| Replay | An additional delivery of a previously sent operation. |

## Self-test

1. Does TCP receipt prove a database commit? 2. Which two histories fit a timeout? 3. Which two writes belong together? 4. What if two workers both see an absent key? 5. What should changed quantity under the same key do? 6. What does the original receipt report after a later booking?

<details><summary>Answer key</summary>

1. It proves transport receipt of a byte range. A database commit needs application evidence. 2. No server execution, or a committed operation with a missing reply, among other possibilities. 3. The stock change and its matching receipt. 4. Without coordination both could act. Serialize the check and update or use transactional uniqueness and handle the conflict. 5. Reject the conflicting reuse. 6. The result at the original commit, including the original remaining count.

</details>

## On one page

Draw the client observation separately from the service state. A timeout may leave several service states possible. A stable key and a durable receipt let a caller recover a known outcome within the stated retry horizon.

**Next:** [Implement the booking receipt in Lab 5](../labs/LAB5_Recover_A_Lost_Reply.md).
