# Lab 2. Adapt quotes and protect order invariants

Allow two hours. Use JDK 21. Read the existing [Adapter and Decorator examples](../../../../06_OOP_Design/08_Design_Patterns_Java/02_structural_patterns.md) and the [Order walkthrough](../../../../06_OOP_Design/09_Domain_Driven_Design_Essentials.md#4-walkthrough). This lab connects the two examples. A fictional price feed sends values such as `"12.50"`, and the order works in integer cents. The exercise models one currency and a single writer.

## Predict before you code

An order has a 3,000-cent limit. A caller requests `book` at `"12.50"` and adds two units. Then it requests `pen` at `"3.00"` and tries to add two units. Predict the number of quote attempts, which operation should fail, and the order total afterwards. Repeat the prediction with a price of `"1.005"` for the second request. Separately, decide what should happen when the caller requests placement twice.

## Implement the interfaces and aggregate

Save `OrderPricing.java`. Declare these types inside `OrderPricing`. The checker supplies non-null inputs and uses `long` cents.

| Type | Contract |
| --- | --- |
| `LegacyPriceFeed` | Declares `String decimalPrice(String sku)`. Its response uses decimal units of the order currency. |
| `QuoteSource` | Declares `long unitPriceCents(String sku)`. |
| `DecimalQuoteAdapter(LegacyPriceFeed feed)` | Implements `QuoteSource`. Forwards the SKU exactly once and converts the response to nonnegative cents. Malformed or negative decimal prices raise `IllegalArgumentException`. Fractional cents and a result outside `long` raise `ArithmeticException`. Use `BigDecimal` and exact conversion. |
| `CountingQuoteSource(QuoteSource delegate)` | Implements the same `QuoteSource`. `int attempts()` starts at zero. Each call adds one attempt and calls the delegate once. The delegate's result or original exception passes through. |
| `Line(String sku, int quantity, long unitPriceCents)` | An immutable record. Reject a blank SKU, nonpositive quantity, or negative price with `IllegalArgumentException`. |
| `Order(long limitCents)` | Reject a negative limit with `IllegalArgumentException`. An order starts in draft with zero lines. |

The order exposes `void addLine(String sku, int quantity, long unitPriceCents)`, `List<Line> lines()`, `long totalCents()`, `boolean isPlaced()`, and `void place()`.

- A draft can accept a line if the resulting total is at most its limit. Compute the line subtotal and candidate total exactly before changing the list. Arithmetic overflow raises `ArithmeticException`.
- An over-limit addition, placement of an empty or already placed order, or an addition to a placed order raises `IllegalStateException`. A rejected operation leaves the order as it was.
- Return an immutable snapshot from `lines()`. A snapshot must keep its contents when the order later accepts another line.

## Verify and explain

From CSE301, run the checker against your file. Run the second command after compilation succeeds.

```powershell
javac -d out labs/OrderPricingCheck.java PATH_TO_YOUR_COPY/OrderPricing.java
java -cp out OrderPricingCheck
```

Expect `Adapter, decorator, and order checks passed.` The [reference implementation](reference/OrderPricing.java) is available after your attempt.

Explain why the adapter translates provider data while the order owns validity. Then sketch a checkout facade for an application that needs one operation to request a quote, add a line, and report the result. Keep the invariant checks in the order. Name one rule that would still need to be enforced by the database if the application added concurrent writers.

<details>
<summary>Worked trace</summary>

After the book, the order holds one line and 2,500 cents. The second quote at 300 cents succeeds. Adding two pens would make 3,100 cents, so the order rejects the addition. The quote count is two and the total stays 2,500. With `"1.005"`, exact conversion fails before `addLine` runs, and the count still reaches two. A valid draft can be placed once. The second placement leaves it placed.

The adapter changes the interface and representation. The decorator preserves the interface and observes each call. A checkout facade could expose one application action while calling both the quote source and the order. With concurrent writers, an order version checked at update time can prevent two drafts loaded from the same version from overwriting each other's changes.

</details>

| Points | Evidence |
| ---: | --- |
| 3 | The adapter translates exactly and the decorator preserves results and failures. |
| 4 | Invalid lines, limit breaches, overflow, and repeated placement leave the order intact. Snapshots stay immutable. |
| 3 | The trace distinguishes quote failure from order rejection and explains the facade and concurrent-write boundary. |
