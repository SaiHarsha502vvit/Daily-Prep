> [Course syllabus](../README.md) · [Project rubric](RUBRIC.md) · [Final exam](../exam/EXAM.md)

# Project. Build a ticket office that survives retries

Two customers ask for the same seat. Your service has to give one of them a reservation, even if the requests reach the database at the same time. Later a payment provider resends a receipt. The second receipt delivery must leave the order and ledger exactly as they were after the first. Build the database and a small Python service module that keep those promises when clients overlap and PostgreSQL restarts.

Use Python 3.10 or later and PostgreSQL 15 or later, as in the [lab setup](../README.md#lab-environment). The reference was checked with PostgreSQL 17.4 on Windows 11 and Python 3.13.14. The [checker](check_project.py) opens a separate loopback-only PostgreSQL cluster in a temporary directory. It creates the `ticket_app` role, loads your files and stops the cluster when it finishes. It does not use the ordinary course server or your own database.

## What to submit

Create `submission/` beside the checker. Put these five files there.

| File | Deliverable |
| --- | --- |
| `schema.sql` | Tables, constraints, views and effective application grants. Runs once on an empty database as owner. The `ticket_app` role already exists. |
| `load.sql` | Load from the `staging` schema provided by [the data generator](files/gen_data.py). Preserve historical booking IDs and reconcile every paid order with its receipts and seats. Advance generated IDs beyond imported IDs. |
| `ticket_office.py` | The functions in the contract below. Design transactions and implement the rules. |
| `indexes.sql` | Up to five indexes beyond those created by primary keys, unique constraints and exclusion constraints. Explain the purpose and write cost of each index in your report. |
| `migration.sql` | Add a customer segment to an already loaded database. Existing and newly registered customers must appear in `v_customer_segment`. |

Submit a report of up to 1,500 words with the five files. Include the keys and dependencies, a transaction trace for the reservation race, plan evidence, and your recovery prediction and observed result. The [rubric](RUBRIC.md) shows how to mark each part.

## Work in five sessions

| Session | Time | Work and check |
| --- | --- | --- |
| 1. Schema and import | 3 hours | Draw the facts and keys. Load the supplied fixture. The checker first compares the initial seats and ledger against the original sales. |
| 2. Reservation and payment | 4 hours | Trace two clients by hand. Implement registration, reserve and pay. Re-run the checker and predict which invariant each check probes. |
| 3. Release and reporting | 3 hours | Implement expiry, refunds, the waiting list, the price audit and the daily report. Check the exact expiry minute and repeated cancellation. |
| 4. Indexes and migration | 3 hours | Capture plans before and after indexing. Add the customer segment and verify the old client still registers new customers. |
| 5. Recovery and review | 2 hours | Predict the committed and uncommitted rows after restart. Run the checker and prepare to explain your result without reading the code aloud. |

## The database contract

Money uses whole cents. Time uses whole minutes in one common time base. Tests supply the time. A day `d` starts at minute `d × 1,440` and ends before minute `(d + 1) × 1,440`.

A physical seat belongs to one venue. An event uses one venue and sets a list price for each seat category. A seat can be free for one event and taken for another. An order can be `reserved`, `paid`, `cancelled` or `expired`. An order's held seats and prices are copied from the reservation. A later price change applies to new reservations. The receipt ledger records one entry per accepted payment or refund and keeps the amount even if the order is later cancelled.

Use these view names and columns. The checker reads business outcomes through these views. Your internal table layout may differ from the reference solution.

| View | Columns and meaning |
| --- | --- |
| `v_seat` | `event_id, seat_id, category, price_cents, state, order_id`. One row per seat the event offers. `state` is `free`, `reserved`, or `sold`. A free seat has its current list price and a null `order_id`. A held seat has its captured price and owning order. |
| `v_order` | `order_id, customer_id, event_id, state, expires_at, total_cents, created_at`. Keep a row after cancellation or expiry. |
| `v_money` | `order_id, kind, amount_cents, at, ref`. `kind` is `paid` or `refund`. Keep the amount nonnegative and store refunds as positive amounts. |
| `v_price_audit` | `event_id, category, old_cents, new_cents, changed_at, changed_by`. One row for each actual list-price change. |
| `v_waiting` | `event_id, category, customer_id, qty, position`. Start positions at 1 separately for each event and category. |
| `v_customer_segment` | `customer_id, segment`. Available after the migration. Classify a customer with an address ending in `@uni.example` as `student`. Use `standard` for other addresses. |

The application role can read the contract views. It inserts receipts and can execute the operations below with the privileges you grant. It cannot edit or delete an existing ledger entry or rewrite the price audit. The checker uses the reference names `payment`, `price_audit`, and `event_price(event_id, category, price_cents)` for privilege and restart probes. Keep those table names and probe columns if you want to run the supplied checker unchanged.

## The Python contract

The first argument `s` is an open [course session](../labs/pgcourse.py) set to `ticket_app`. `s.run(sql)` returns rows of strings with `None` for SQL `NULL`. On database errors it raises `PgError` with a `sqlstate`. Each function owns the transactions it opens. After success or an expected refusal, the caller can use the same session for another operation. The checker sends typed integer IDs, times and amounts, plus text for names, categories and receipts. The course session sends SQL text. Keep integer values numeric and quote text with PostgreSQL string-literal rules. In an application with a database driver, use its parameter binding interface.

| Function | Required behaviour |
| --- | --- |
| `register_customer(s, name, email)` | Return an integer ID. Repeating the same email returns the existing ID and preserves the existing name. |
| `reserve(s, customer_id, event_id, seat_ids, now)` | Return the new integer order ID or `None`. Accept one to four distinct seats that belong to the event's venue. Each seat must be free. A customer can hold at most four reserved or paid seats for one event. Set expiry to `now + 15`. A failed reservation makes no order or hold visible. |
| `pay(s, order_id, ref, amount_cents, now)` | Return `paid` on the first successful payment. A matching receipt replay or another payment attempt after payment returns `already_paid`. A receipt used for another order returns `reference_used`. Other refusals are `invalid_reference` for an empty receipt or one starting with `refund-`, `not_found` for a missing order, `closed` for a cancelled or swept order, `expired` at or beyond the reservation expiry, and `wrong_amount` for an amount different from the captured total. Record a receipt and mark the order paid in one transaction. |
| `cancel(s, order_id, now)` | Release the seats and return the refund in cents, or zero. Cancelling a paid order refunds everything at least 2,880 minutes before the event. Later it refunds half, rounded down. A refund of zero creates no ledger entry. Repeating cancellation creates no additional refund. |
| `expire(s, now)` | Release each expired reservation and return the number updated by this call. An order is eligible at the exact expiry minute. Leave paid orders alone. Re-running the sweep does not process the same order twice. |
| `join_waiting_list(s, customer_id, event_id, category, qty, now)` | Return the position or `None` if there are already enough free seats, the entry exists, or the customer, event, category or quantity is invalid. Quantity is 1 to 4. On cancellation or expiry, offer free seats of a released category to the queue head. If the head needs more seats than are available, wait. If the head would exceed the four-seat customer limit, remove that entry and try the next one. Promotion creates a reservation at the current price and removes the queue entry in the same transaction. |
| `daily_report(s, day)` | Return `(event_id, seats_paid, gross_cents, refund_cents)` tuples in ascending event order. Count sales at the receipt minute and refunds at the refund minute. Include each event with a ledger entry that day. |
| `change_price(s, event_id, category, new_cents, now, who)` | Update the list price without repricing holds. Record the old and new values, time, and operator once for an actual change. Running the same update twice with the same new price creates one audit entry. |

## Predict, implement, then check

Start with a fresh example. Suppose event 2 has seats 1 and 2 free at 8,200 cents each. Two customers both request `[1, 2]`. Sketch the two transactions before you run them. Point to the uniqueness constraint and mark where the second transaction learns it lost. Then predict what a later payment at 18,000 cents should do after a new list price of 9,000 cents. The original order captured 16,400 cents, so the larger amount is refused and the reservation remains available to pay at its captured total.

Run from the `project/` directory.

```bash
python -B check_project.py submission
python -B check_project.py submission --plans
```

The first command ends with `RESULT: ALL PASS` when the seven acceptance groups pass. If a check fails, use its first discrepancy to find the transaction boundary or SQL statement responsible. The checker covers overlapping seats, the per-customer cap, receipt races, price changes, refunds, waiting-list order, clean expiry, migration and restart. Add a case of your own for an input or schedule the checker does not cover.

The second command prints each plan's node types, returned row count and shared page accesses. Shared page accesses are hits plus reads counted at the root. In the reference run, customer history returned 20 rows and used 39 accesses before indexing and 22 after. The daily ledger returned 67 rows and used 32 before and 29 after. The same query must return the same rows between runs. Your page counts and plan shapes can differ. Use the observed plan to explain where the work changed and what extra work each index adds on writes.

## Migration and recovery review

Add the segment column, cover new inserts, backfill old rows and validate the finished data. Describe which steps may wait for locks and how you would limit disruption or resume an interrupted rollout. The checker tests historical and newly inserted customers. Report concurrent migration evidence separately if you run that experiment.

The recovery check saves a payment, starts an uncommitted price change and stops PostgreSQL with immediate shutdown. Predict the receipt and price after restart. Then verify that the payment survives, the uncommitted price does not, and replaying the same receipt adds no second entry. This checks database restart after abrupt shutdown. It does not reproduce loss of durable storage or an outage of a payment provider.

After passing the checks, compare your transaction boundaries with the [reference implementation](reference_solution/ticket_office.py), [schema](reference_solution/schema.sql), and [migration](reference_solution/migration.sql). A different implementation can earn full credit when it preserves the same observable rules and you can explain why.
