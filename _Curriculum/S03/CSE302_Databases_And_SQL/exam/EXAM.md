> [Course syllabus](../README.md) · [Exercise sheets](../exercises/) · [Reproduce the computed answers](exam_check.py)

# B3-DB final exam

**Time and marks.** Allow 90 minutes and work closed book. This paper has 90 points. Use PostgreSQL syntax for SQL answers. Give intermediate calculations when you calculate page costs. The collapsed answers are for marking after you finish.

| Question | Topic | Syllabus outcomes | Points |
| --- | --- | --- | --- |
| 1 | Relational algebra, joins and `NULL` | 1 | 12 |
| 2 | Window functions and recursive queries | 2 | 12 |
| 3 | Model, dependencies and lossless decomposition | 3, 4 | 14 |
| 4 | Integrity and least privilege | 5 | 8 |
| 5 | Pages, buffers and indexes | 6, 7 | 12 |
| 6 | Join execution and estimates | 8 | 12 |
| 7 | Schedules, locking and retries | 9 | 12 |
| 8 | Recovery and distributed commit | 10 | 8 |

Run `python exam_check.py` from this directory to reproduce the SQL results, closure and page calculations, and schedule cycle. The SQL uses syntax shared by PostgreSQL and SQLite. The checker runs the examples with Python's `sqlite3` module and needs no server.

## Question 1. Find events with missing bookings (12 points)

`event(event_id)` contains `1`, `2`, and `3`. `booking(booking_id, event_id, amount)` contains these rows. A missing amount means the charge is unknown. A booking with a missing event is unassigned.

| `booking_id` | `event_id` | `amount` |
| --- | --- | --- |
| 10 | 1 | 90 |
| 11 | 1 | 120 |
| 12 | 2 | `NULL` |
| 13 | `NULL` | 60 |

1. **6 points.** Write a query returning one row per event, ordered by ID. Include the booking count, number of known amounts, and sum of known amounts. Give the exact result.
2. **3 points.** Write the relational algebra expression for the IDs with no bookings. For the algebra, use the relation `Assigned(booking_id, event_id)` after discarding unassigned bookings.
3. **3 points.** Write the SQL for part 2 and explain what would happen with `NOT IN (SELECT event_id FROM booking)`.

<details><summary>Model answer and grading</summary>

```sql
select e.event_id, count(b.booking_id) as bookings,
       count(b.amount) as known_amounts, sum(b.amount) as total
from event e left join booking b on b.event_id = e.event_id
group by e.event_id
order by e.event_id;
```

| `event_id` | `bookings` | `known_amounts` | `total` |
| --- | --- | --- | --- |
| 1 | 2 | 2 | 210 |
| 2 | 1 | 0 | `NULL` |
| 3 | 0 | 0 | `NULL` |

The left join preserves event 3. Its joined booking columns are all `NULL`, so `COUNT(b.booking_id)` returns zero. `SUM` has no non-null inputs for events 2 and 3.

The algebra is `π_event_id(Event) − π_event_id(Assigned)`. If referential integrity is not assumed for `Assigned`, the difference still works because values outside `Event` remove nothing.

```sql
select e.event_id
from event e
where not exists (select 1 from booking b where b.event_id = e.event_id);
```

The subquery finds no booking for event 3, so the SQL returns `3`. With `NOT IN`, events 1 and 2 have a match and yield false. Event 3 has no match, but comparing it with `NULL` is unknown. The filter accepts only true, so the `NOT IN` form returns no events.

**Grading.** Part 1 gives two points for the left join and grouping, two for the aggregates and two for the displayed rows. Part 2 gives one point for each projection and one for the difference. Part 3 gives one point for the query, one for the result, and one for distinguishing false and unknown.

</details>

## Question 2. Follow a window and a recursive query (12 points)

`payment(id, minute, cents)` contains `(1,20,40)`, `(2,20,60)`, `(3,30,50)`. `prereq(module, requires)` contains `(adv,db)`, `(adv,os)`, `(db,prog)`, `(os,prog)`.

1. **7 points.** Write a running-total query that processes each payment separately, breaking ties by `id`. Show the total after each payment. Explain what changes if you use `SUM(cents) OVER (ORDER BY minute)` with PostgreSQL's default frame.
2. **5 points.** Use a recursive CTE to find every direct and indirect prerequisite of `adv`, once per prerequisite. Show the result and explain how you handle the two paths to `prog`.

<details><summary>Model answer and grading</summary>

```sql
select id, sum(cents) over (
    order by minute, id rows between unbounded preceding and current row
) as running_cents
from payment order by minute, id;
```

The results are `(1,40)`, `(2,100)`, `(3,150)`. With only `minute` in the default window frame, the two rows with minute 20 are peers. The frame for either peer includes both, so their totals are 100 each. Row 3 still shows 150.

```sql
with recursive needed(name) as (
    select requires from prereq where module = 'adv'
    union
    select p.requires from prereq p join needed n on p.module = n.name
)
select name from needed order by name;
```

The base step produces `db` and `os`. The next step reaches `prog` by both paths. `UNION` keeps one `prog`. The final output is `db`, `os`, `prog`.

**Grading.** Part 1 gives three points for a deterministic window with the intended frame, two for the three values, and two for explaining the peer group with its two resulting values. Part 2 gives one point for the base, two for the recursive step, and two for duplicate handling and output.

</details>

## Question 3. Design and decompose a ticket relation (14 points)

The imported relation is `Sale(ticket, event, venue, seat, category)`. Each ticket names its event and seat. Each event occurs at one venue. Each seat number belongs to a venue, and the pair identifies the category. Use exactly these functional dependencies.

- `ticket → event, seat`
- `event → venue`
- `venue, seat → category`

1. **4 points.** Compute `ticket⁺`, find all candidate keys and explain why you have found them all.
2. **6 points.** Give a BCNF decomposition with the primary key and necessary foreign keys. State how the decomposed relations preserve the three dependencies. If a reference can't be expressed directly in these three relations, explain why.
3. **4 points.** Justify that your decomposition is lossless. Explain one choice you would make to enforce venue membership when loading a sale.

<details><summary>Model answer and grading</summary>

Start with `ticket`. The first dependency adds `event` and `seat`. The second adds `venue`. The third adds `category`. Thus `ticket⁺` contains all five attributes. `ticket` is absent from every right-hand side, so no key can omit it. It alone is the only candidate key.

| Relation | Primary key | Direct reference |
| --- | --- | --- |
| `VenueSeat(venue, seat, category)` | `(venue, seat)` | None in this schema |
| `EventVenue(event, venue)` | `event` | None in this schema |
| `Ticket(ticket, event, seat)` | `ticket` | `event → EventVenue(event)` |

Each original dependency can be checked in one table. Each determinant is a key of its table. `Ticket` contains no `venue`, and `VenueSeat` identifies a seat by both venue and seat number. A direct foreign key from `Ticket.seat` cannot express the expected venue.

For losslessness, split off `VenueSeat` first. The shared columns `(venue, seat)` determine every column in `VenueSeat`. Then split `(ticket, event, venue, seat)` into `EventVenue` and `Ticket`. Their shared column `event` determines every column in `EventVenue`. Each binary split is lossless by the intersection-key test.

One enforcement choice is to check `(EventVenue.venue, Ticket.seat)` against `VenueSeat` inside the transaction and keep the referenced event/seat facts stable with appropriate row locks. A schema can also store the venue on the ticket and use composite foreign keys, at the cost of repeating the venue from `EventVenue`.

**Grading.** Part 1 gives two points for the closure steps, one for the key and one for uniqueness. Part 2 gives three for the relations and keys, two for dependency preservation and one for the foreign-key limitation. Part 3 gives two for the two lossless splits and two for a workable validation mechanism and its trade-off.

</details>

## Question 4. Enforce a rule at the database boundary (8 points)

An application records completed payments and displays a staff summary. It must prevent a duplicate payment reference, allow staff to see totals without customer emails, and prevent the application role from changing ledger rows. An incoming receipt reference is supplied as text.

1. **5 points.** Describe PostgreSQL constraints and grants that implement these rules. Name the object checked or granted on, and explain where uniqueness is enforced under concurrent inserts.
2. **3 points.** Describe how to bind the receipt text in an application query and why its static type does not validate it as a business reference.

<details><summary>Model answer and grading</summary>

Give the ledger `ref text NOT NULL UNIQUE`. The unique index used by the constraint mediates conflicting inserts. If two sessions try to commit the same `ref`, at most one row survives. Create a summary view that groups ledger entries and omits customer details. Grant `SELECT` on the view to the staff role and keep base-table reads out of its effective grants. Give the application the column privileges needed to insert the payment, and keep `UPDATE` and `DELETE` out of its effective grants. Neither role should own the ledger or inherit rights that bypass the design.

Use the driver's parameter interface. Pass SQL with a placeholder and the receipt string as a separate value, such as `$1` with a driver that supports PostgreSQL positional parameters. Check business rules, such as allowed format and length, on the supplied value. The fact that the value is a string does not establish those rules.

**Grading.** Part 1 gives two points for the constraint and concurrency explanation, one for the view, and two for grants and effective roles. Part 2 gives two points for actual separate binding and one for business validation.

</details>

## Question 5. Count page reads (12 points)

A teaching model has 4,096-byte pages, a 64-byte page header and 48 bytes per row including its slot. Assume no fragmentation. The table has 850 rows. An initially empty buffer holds three pages and uses LRU, where a hit makes the page most recent. A separate point-lookup example uses a B+ tree with three levels including its leaf, and a non-covering index entry that points to one heap page.

1. **4 points.** How many rows fit on a page? How many pages does a complete scan read from an empty buffer?
2. **5 points.** Trace requests `A, B, C, A, D, B, A`. Give the evictions and number of misses.
3. **3 points.** Count cold page reads for one successful point lookup in the second example. Then count reads when the root is already cached.

<details><summary>Model answer and grading</summary>

The usable 4,032 bytes fit `floor(4032 / 48) = 84` rows. Ten full pages contain 840 rows. The remaining ten rows occupy one page, so the scan reads 11.

| Request | Result | Least recent to most recent after the request |
| --- | --- | --- |
| A | Miss | A |
| B | Miss | A, B |
| C | Miss | A, B, C |
| A | Hit | B, C, A |
| D | Miss, evict B | C, A, D |
| B | Miss, evict C | A, D, B |
| A | Hit | D, B, A |

There are five misses. The lookup reads three index pages and the one heap page when cold, for four total. A cached root removes one read, so the result is three.

**Grading.** Part 1 gives two points per calculation. Part 2 gives one point per correct eviction, two for the ordering and one for the miss count. Part 3 gives two points for the cold count including the heap and one for the cached case.

</details>

## Question 6. Compare execution plans (12 points)

An equijoin reads relation `R` with 200 pages and relation `S` with 1,000 pages. The operator has 22 buffer pages. Assume one output buffer and one inner input buffer for block nested loops. Assume a two-pass hash join with balanced partitions and each build partition fitting in memory. Ignore output writes in both costs.

1. **6 points.** Calculate the page transfers for block nested loops with `R` as the outer and for the hash join. Explain each term.
2. **6 points.** The planner chooses an index nested-loop join after estimating one row from a filter `city = 'North' AND venue = 'Arena'`. The filter actually returns 1,000 rows. Explain one reason the estimate can be wrong, one way to verify your explanation, and why the join may have been a poor choice.

<details><summary>Model answer and grading</summary>

Block nested loops keep 20 outer pages. Read `R` once and scan `S` for each of `ceil(200 / 20) = 10` groups. The cost is `200 + 10 × 1000 = 10,200`. The hash join reads and writes both inputs to partition them, then reads them again to join partitions. Its cost is `3 × (200 + 1000) = 3,600` page transfers under the stated partition assumptions.

`city` and `venue` can be correlated. If nearly every Arena row has city North, the actual frequency of the conjunction can exceed a product of individual selectivities. Compare estimated and actual rows at the filter node using `EXPLAIN (ANALYZE, BUFFERS, TIMING OFF)` on a representative copy. Count the joint and marginal frequencies to test the correlation explanation. Index nested loops may then execute many more inner probes than estimated. Compare actual buffer accesses and loops against a join strategy that reads the inner relation in bulk.

**Grading.** Part 1 gives three points for each cost and explanation. Part 2 gives two points each for a plausible cause, a way to test it and the effect on the chosen join.

</details>

## Question 7. Keep at least one technician on call (12 points)

The table has two technicians, `A` and `B`. Initially both are on call. Two transactions each read both rows and decide that their own technician can go off call. Use `r1(A)` for transaction 1 reading A and `w1(A)` for transaction 1 writing A. The schedule is:

`r1(A), r1(B), r2(A), r2(B), w1(A), w2(B), c1, c2`

1. **5 points.** Draw or describe the conflict graph. Name the operations that create each edge and decide whether the schedule is conflict serialisable.
2. **7 points.** Explain why separate-row writes can violate the invariant under snapshot isolation. Give one design that preserves the invariant. Describe what the caller does after a PostgreSQL serialisation failure.

<details><summary>Model answer and grading</summary>

`r1(B)` before `w2(B)` gives `T1 → T2`. `r2(A)` before `w1(A)` gives `T2 → T1`. The cycle means no conflict-equivalent serial order exists.

The transactions read snapshots with both technicians on call. Each changes a different row, so a write-write conflict on a single row does not force either write to fail. The combined commits leave zero technicians on call. This is write skew. One design uses serialisable transactions and rechecks the invariant within each transaction. On SQLSTATE `40001`, roll back and start a new transaction. Repeat the reads, decision and updates against the new view, then try to commit. Do not reuse the first transaction's decision or emit an external side effect before commit. Another design takes the same guard-row lock before reading the schedule and rechecks it under the lock.

**Grading.** Part 1 gives two points per edge with its evidence and one for the decision. Part 2 gives three points for the anomaly, two for a complete prevention design and two for rerunning the whole transaction.

</details>

## Question 8. Explain what a crash leaves behind (8 points)

Start with `stock = 10` on disk. Transaction T1 changes it to 8. Its log records and commit record reach durable storage, but the updated page does not. Then T2 changes the in-memory value from 8 to 3. T2 has no durable commit when the database stops. In the model, the durable log includes T2's change record and recovery redoes history, then undoes the transactions that did not commit.

1. **5 points.** Trace the value after redo and after undo. State the write-ahead rule for flushing a dirty page.
2. **3 points.** When stock and payment belong to databases controlled by independent participants, explain why committing stock locally cannot by itself prove payment committed. Explain what a prepared participant waits for in two-phase commit.

<details><summary>Model answer and grading</summary>

Replay T1's change to reach 8 and T2's change to reach 3. T1 is committed, so it keeps its effect. Undo T2 from 3 to 8. Before a dirty page reaches disk, the log records describing the changes on it must already be durable. In the page-LSN model, flush the log at least through the page's LSN before writing the page.

The stock commit is a decision in one database. Payment may independently abort or have no outcome yet. In two-phase commit, a participant that votes yes records enough information to finish either way after recovery. It waits for the coordinator's commit or abort decision. If it cannot learn the decision, it can remain prepared and retain resources such as locks.

**Grading.** Part 1 gives two points for redo, one for undo and two for the log-before-page rule. Part 2 gives one point for the independent outcomes and two for the prepared state and decision dependency.

</details>
