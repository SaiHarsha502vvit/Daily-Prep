import java.util.ArrayList;
import java.util.List;

final class OrderPricingCheck {
    private static void check(boolean condition, String explanation) {
        if (!condition) {
            throw new AssertionError(explanation);
        }
    }

    private static void rejects(Class<? extends RuntimeException> expected, Runnable action) {
        try {
            action.run();
        } catch (RuntimeException error) {
            if (expected.isInstance(error)) {
                return;
            }
            throw new AssertionError("Unexpected rejection type", error);
        }
        throw new AssertionError("Expected " + expected.getSimpleName());
    }

    private static void adapterConvertsExactly() {
        var requested = new ArrayList<String>();
        OrderPricing.LegacyPriceFeed feed = sku -> {
            requested.add(sku);
            return switch (sku) {
                case "book" -> "12.50";
                case "token" -> "0.29";
                case "free" -> "0.00";
                case "overflow" -> "92233720368547758.08";
                case "fraction" -> "1.005";
                case "credit" -> "-0.50";
                default -> "unknown";
            };
        };
        OrderPricing.QuoteSource source = new OrderPricing.DecimalQuoteAdapter(feed);
        check(source.unitPriceCents("book") == 1250, "Convert dollars to cents");
        check(source.unitPriceCents("token") == 29, "Preserve cents exactly");
        check(source.unitPriceCents("free") == 0, "Accept zero price");
        rejects(ArithmeticException.class, () -> source.unitPriceCents("overflow"));
        rejects(ArithmeticException.class, () -> source.unitPriceCents("fraction"));
        rejects(IllegalArgumentException.class, () -> source.unitPriceCents("credit"));
        rejects(IllegalArgumentException.class, () -> source.unitPriceCents("missing"));
        check(requested.equals(List.of("book", "token", "free", "overflow",
                                       "fraction", "credit", "missing")), "Pass each SKU once");
    }

    private static void decoratorPreservesResultsAndFailures() {
        var seen = new ArrayList<String>();
        var failure = new IllegalStateException("offline");
        var counted = new OrderPricing.CountingQuoteSource(sku -> {
            seen.add(sku);
            if (sku.equals("fail")) {
                throw failure;
            }
            return (long) sku.length() * 10;
        });
        check(counted.attempts() == 0, "No calls yet");
        check(counted.unitPriceCents("book") == 40, "Preserve delegate result");
        try {
            counted.unitPriceCents("fail");
            throw new AssertionError("Preserve failed lookup");
        } catch (IllegalStateException received) {
            check(received == failure, "Propagate the original failure");
        }
        check(counted.attempts() == 2, "Include unsuccessful calls");
        check(seen.equals(List.of("book", "fail")), "Call the delegate once per request");
    }

    private static void orderRejectsInvalidChanges() {
        rejects(IllegalArgumentException.class, () -> new OrderPricing.Order(-1));
        var order = new OrderPricing.Order(3000);
        rejects(IllegalStateException.class, order::place);
        check(!order.isPlaced() && order.lines().isEmpty(), "Empty placement must leave the draft open");
        rejects(IllegalArgumentException.class, () -> order.addLine("book", 0, 1250));
        rejects(IllegalArgumentException.class, () -> order.addLine("book", -1, 1250));
        rejects(IllegalArgumentException.class, () -> order.addLine("book", 1, -5));
        rejects(IllegalArgumentException.class, () -> order.addLine(" ", 1, 299));

        order.addLine("book", 2, 1250);
        var snapshot = order.lines();
        rejects(IllegalStateException.class, () -> order.addLine("pen", 2, 300));
        check(order.lines().equals(snapshot) && order.totalCents() == 2500, "Over-limit add must preserve the draft");
        order.addLine("pen", 2, 250);
        check(snapshot.size() == 1 && order.lines().size() == 2, "Snapshots must not change with later additions");
        rejects(UnsupportedOperationException.class, () -> order.lines().clear());
        check(order.totalCents() == 3000, "Accept a total exactly at the limit");
        order.place();
        check(order.isPlaced(), "Mark the order placed");
        rejects(IllegalStateException.class, order::place);
        rejects(IllegalStateException.class, () -> order.addLine("free", 1, 0));
        check(order.lines().size() == 2 && order.totalCents() == 3000, "Preserve a placed order");
    }

    private static void overflowLeavesDraftUnchanged() {
        var order = new OrderPricing.Order(Long.MAX_VALUE);
        order.addLine("initial", 1, 50);
        var before = order.lines();
        rejects(ArithmeticException.class, () -> order.addLine("multiply", 2, Long.MAX_VALUE));
        rejects(ArithmeticException.class, () -> order.addLine("add", 1, Long.MAX_VALUE));
        check(order.lines().equals(before) && order.totalCents() == 50, "Overflow must preserve state");
    }

    private static void orderUsesTheAdaptedQuote() {
        var quotes = new OrderPricing.CountingQuoteSource(
            new OrderPricing.DecimalQuoteAdapter(sku -> sku.equals("book") ? "12.50" : "1.005"));
        var order = new OrderPricing.Order(2500);
        order.addLine("book", 2, quotes.unitPriceCents("book"));
        rejects(ArithmeticException.class,
                () -> order.addLine("fraction", 1, quotes.unitPriceCents("fraction")));
        check(quotes.attempts() == 2, "Observe the rejected quote as an attempt");
        check(order.totalCents() == 2500 && order.lines().size() == 1, "Invalid quote leaves order alone");
        order.place();
        check(order.isPlaced(), "Place a valid order");
    }

    public static void main(String[] args) {
        adapterConvertsExactly();
        decoratorPreservesResultsAndFailures();
        orderRejectsInvalidChanges();
        overflowLeavesDraftUnchanged();
        orderUsesTheAdaptedQuote();
        System.out.println("Adapter, decorator, and order checks passed.");
    }
}
